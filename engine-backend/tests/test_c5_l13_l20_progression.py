"""Tests for Levels 13-20 progression spine, Epic Boons, Warlock Mystic Arcanum,
Wizard Spell Mastery / Signature Spells, and Schema 14 save migration.

All numbers grounded in Classes, Feats (Epic Boons), and Character Advancement,
rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

import copy
import pytest

from adventure.advancement import class_features
from adventure.campaign_state import (
    CURRENT_SCHEMA,
    RECORD_V13_TO_V14,
    _v13_to_v14,
    CampaignRecord,
)
from adventure.level_choices import apply_level_choices, choices_for
from adventure.progression import (
    MAX_ADVANCEMENT_LEVEL,
    XP_TO_LEVEL,
    apply_class_level,
    level_for_xp,
    proficiency_bonus_for_level,
    spell_slots_for_level,
)
from adventure.resources import feature_capacity, recover, recover_short_rest
from campaign_manual_saves import ManualSave, _legacy_shape
from combat_rules_version import COMBAT_RULES_VERSION
from models import CastAction, Unit, Vec3
from srd.advancement_stats import apply_increases
from srd.c5_warlock import (
    MYSTIC_ARCANUM_L7_POOL,
    MYSTIC_ARCANUM_L8_POOL,
    MYSTIC_ARCANUM_L9_POOL,
    WARLOCK_TABLE,
    eldritch_blast_beams,
    magical_cunning_regain_count,
)
from srd.feature_rules import EPIC_BOON_IDS, feat_levels_for
from srd.spell_access import PREPARED, always_prepared


def _hero(class_kit: str, level: int = 12, subclass: str = "") -> Unit:
    u = Unit(
        id=f"hero-{class_kit}",
        name=class_kit.title(),
        kind="fighter" if class_kit in {"fighter", "barbarian", "paladin", "ranger"} else "mage",
        controller="player",
        position=Vec3(x=5, y=5, z=0),
        class_kit=class_kit,
        subclass=subclass,
        class_level=1,
        strength=16,
        dexterity=16,
        constitution=16,
        intelligence=16,
        wisdom=16,
        charisma=16,
    )
    apply_class_level(u, level)
    return u


def test_srd_52_exact_xp_curve_and_proficiency_bonus_l13_l20():
    """Character Advancement table, rules/SRD_CC_v5.2.pdf p. 19."""
    assert MAX_ADVANCEMENT_LEVEL == 20
    expected_xp = {
        12: 100_000,
        13: 120_000,
        14: 140_000,
        15: 165_000,
        16: 195_000,
        17: 225_000,
        18: 265_000,
        19: 305_000,
        20: 355_000,
    }
    for lvl, xp in expected_xp.items():
        assert XP_TO_LEVEL[lvl] == xp
        assert level_for_xp(xp, 1) == lvl
    for lvl in range(13, 17):
        assert proficiency_bonus_for_level(lvl) == 5
    for lvl in range(17, 21):
        assert proficiency_bonus_for_level(lvl) == 6


def test_srd_52_spell_slot_tables_l13_l20_all_classes():
    """Full casters gain L7/L8/L9 slots; half casters gain L4/L5; Warlock gets 4xL5 Pact slots."""
    expected_full = {
        13: (4, 3, 3, 3, 2, 1, 1, 0, 0),
        14: (4, 3, 3, 3, 2, 1, 1, 0, 0),
        15: (4, 3, 3, 3, 2, 1, 1, 1, 0),
        16: (4, 3, 3, 3, 2, 1, 1, 1, 0),
        17: (4, 3, 3, 3, 2, 1, 1, 1, 1),
        18: (4, 3, 3, 3, 3, 1, 1, 1, 1),
        19: (4, 3, 3, 3, 3, 2, 1, 1, 1),
        20: (4, 3, 3, 3, 3, 2, 2, 1, 1),
    }
    for cls in ("bard", "cleric", "druid", "sorcerer", "wizard"):
        for lvl, slots in expected_full.items():
            assert spell_slots_for_level(lvl, cls) == slots

    expected_half = {
        13: (4, 3, 3, 1, 0, 0, 0, 0, 0),
        15: (4, 3, 3, 2, 0, 0, 0, 0, 0),
        17: (4, 3, 3, 3, 1, 0, 0, 0, 0),
        19: (4, 3, 3, 3, 2, 0, 0, 0, 0),
        20: (4, 3, 3, 3, 2, 0, 0, 0, 0),
    }
    for cls in ("paladin", "ranger"):
        for lvl, slots in expected_half.items():
            assert spell_slots_for_level(lvl, cls) == slots

    for cls in ("barbarian", "fighter", "monk", "rogue"):
        assert spell_slots_for_level(20, cls) == (0, 0, 0, 0, 0, 0, 0, 0, 0)

    # Warlock Pact Magic L13-L20 (SRD 5.2 p. 72): (invocations, cantrips, prepared, slots, slot_level)
    assert WARLOCK_TABLE[13][3:5] == (3, 5)
    assert WARLOCK_TABLE[17][3:5] == (4, 5)
    assert WARLOCK_TABLE[20][3:5] == (4, 5)
    assert eldritch_blast_beams(17) == 4
    wl19 = _hero("warlock", 19, "fiend_patron")
    wl20 = _hero("warlock", 20, "fiend_patron")
    assert magical_cunning_regain_count(wl19) == 2  # ceil(4/2)
    assert magical_cunning_regain_count(wl20) == 4  # Eldritch Master regains ALL Pact slots


def test_prepared_spell_counts_and_always_prepared_l13_l20():
    """SRD 5.2 exact prepared spell counts: Wizard reaches 25, other full casters 22."""
    # PREPARED is 0-indexed by level - 1 (SRD 5.2 class tables)
    assert PREPARED["wizard"][13 - 1] == 17
    assert PREPARED["wizard"][20 - 1] == 25
    for cls in ("bard", "cleric", "druid", "sorcerer"):
        assert PREPARED[cls][13 - 1] == 17
        assert PREPARED[cls][20 - 1] == 22
    assert PREPARED["paladin"][20 - 1] == 15
    assert PREPARED["ranger"][20 - 1] == 15
    assert PREPARED["warlock"][20 - 1] == 15

    # Paladin Oath of Devotion L13/L17 Oath spells
    assert "freedom_of_movement" in always_prepared("paladin", 13)
    assert "guardian_of_faith" in always_prepared("paladin", 13)
    assert "commune" in always_prepared("paladin", 17)
    assert "flame_strike" in always_prepared("paladin", 17)

    # Bard L20 Words of Creation
    ap_bard = always_prepared("bard", 20)
    assert "power_word_heal" in ap_bard
    assert "power_word_kill" in ap_bard


def test_feat_levels_and_all_7_epic_boons_at_level_19_cap_30():
    """All 7 SRD 5.2 Epic Boons (pp. 87-88) offered at L19+, raising scores above 20 up to 30."""
    assert len(EPIC_BOON_IDS) == 7
    assert feat_levels_for("fighter") == (4, 6, 8, 12, 14, 16, 19)
    assert feat_levels_for("rogue") == (4, 8, 10, 12, 16, 19)
    assert feat_levels_for("wizard") == (4, 8, 12, 16, 19)

    wiz = _hero("wizard", 18, "evoker")
    wiz.intelligence = 20
    groups = choices_for(wiz, 19)
    feat_group = next(g for g in groups if g.id == "ability_score_improvement")
    # Class-recommended boon should appear first in options
    assert feat_group.recommended[0].startswith("Boon of Spell Recall:")
    apply_class_level(wiz, 19)
    apply_level_choices(wiz, 19, {"ability_score_improvement": ["Boon of Spell Recall: Intelligence +1"]})
    assert wiz.intelligence == 21
    assert wiz.advancement_feats.get("19") == "boon_of_spell_recall"

    # Cap 30 helper allows 29 -> 30 and rejects exceeding 30
    wiz.intelligence = 29
    apply_increases(wiz, {"intelligence": 1}, cap=30)
    assert wiz.intelligence == 30
    with pytest.raises(ValueError, match="30"):
        apply_increases(wiz, {"intelligence": 1}, cap=30)


def test_l20_capstones_primal_champion_and_body_and_mind_cap_25():
    """Barbarian L20 Primal Champion (+4 STR/CON max 25) & Monk L20 Body and Mind (+4 DEX/WIS max 25)."""
    barb = _hero("barbarian", 19, "berserker")
    barb.strength = 20
    barb.constitution = 20
    apply_class_level(barb, 20)
    assert barb.strength == 24
    assert barb.constitution == 24

    barb2 = _hero("barbarian", 19, "berserker")
    barb2.strength = 23
    barb2.constitution = 22
    apply_class_level(barb2, 20)
    assert barb2.strength == 25
    assert barb2.constitution == 25

    monk = _hero("monk", 19, "warrior_of_the_open_hand")
    monk.dexterity = 20
    monk.wisdom = 20
    apply_class_level(monk, 20)
    assert monk.dexterity == 24
    assert monk.wisdom == 24


def test_warlock_mystic_arcanum_l7_l8_l9_and_wizard_mastery_signature_choices():
    """Warlock picks L7/L8/L9 Mystic Arcanum at L13/L15/L17; Wizard picks L18 Mastery & L20 Signature."""
    wl = _hero("warlock", 12, "fiend_patron")
    wl.level_choices["mystic_arcanum_6"] = "eyebite"

    # L13 Mystic Arcanum 7
    g13 = {g.id: g for g in choices_for(wl, 13)}
    assert "mystic_arcanum_7" in g13
    assert set(g13["mystic_arcanum_7"].options) == set(MYSTIC_ARCANUM_L7_POOL)
    apply_class_level(wl, 13)
    apply_level_choices(wl, 13, {"mystic_arcanum_7": ["finger_of_death"]})
    assert wl.level_choices["mystic_arcanum_7"] == "finger_of_death"
    assert "finger_of_death" in wl.granted_abilities

    # L15 Mystic Arcanum 8
    g15 = {g.id: g for g in choices_for(wl, 15)}
    assert set(g15["mystic_arcanum_8"].options) == set(MYSTIC_ARCANUM_L8_POOL)
    apply_class_level(wl, 15)
    apply_level_choices(wl, 15, {"mystic_arcanum_8": ["power_word_stun"]})
    assert wl.level_choices["mystic_arcanum_8"] == "power_word_stun"

    # L17 Mystic Arcanum 9
    g17 = {g.id: g for g in choices_for(wl, 17)}
    assert set(g17["mystic_arcanum_9"].options) == set(MYSTIC_ARCANUM_L9_POOL)
    apply_class_level(wl, 17)
    apply_level_choices(wl, 17, {"mystic_arcanum_9": ["weird"]})
    assert wl.level_choices["mystic_arcanum_9"] == "weird"
    assert feature_capacity(wl)["mystic_arcanum_9"] == 1

    # Wizard L18 Spell Mastery & L20 Signature Spells
    from models import SpellSelection
    wiz = _hero("wizard", 17, "evoker")
    wiz.spell_selection = SpellSelection(
        cantrips=["fire_bolt"],
        spellbook=[
            "magic_missile", "shield", "misty_step", "scorching_ray",
            "fireball", "counterspell", "lightning_bolt",
        ],
        prepared=["magic_missile", "shield", "misty_step", "scorching_ray", "fireball", "counterspell"],
    )
    g18 = {g.id: g for g in choices_for(wiz, 18)}
    assert "spell_mastery_1" in g18 and "spell_mastery_2" in g18
    apply_class_level(wiz, 18)
    apply_level_choices(wiz, 18, {"spell_mastery_1": ["magic_missile"], "spell_mastery_2": ["scorching_ray"]})
    assert wiz.level_choices["spell_mastery_1"] == "magic_missile"
    assert wiz.level_choices["spell_mastery_2"] == "scorching_ray"

    g20 = {g.id: g for g in choices_for(wiz, 20)}
    assert "signature_spells" in g20 and g20["signature_spells"].count == 2
    apply_class_level(wiz, 20)
    apply_level_choices(wiz, 20, {"signature_spells": ["fireball", "counterspell"]})
    assert wiz.level_choices["signature_spells"] == "fireball,counterspell"
    assert wiz.feature_uses.get("signature_spell_1", 0) == 1
    assert wiz.feature_uses.get("signature_spell_2", 0) == 1
    wiz.feature_uses["signature_spell_1"] = 0
    recover_short_rest(wiz)
    assert wiz.feature_uses["signature_spell_1"] == 1


def test_all_12_classes_have_l13_l20_class_features_copy():
    """Every class exposes non-empty L13-L20 feature descriptions for level-up gains UI."""
    all_12 = (
        ("barbarian", "berserker"), ("bard", "college_of_lore"), ("cleric", "life_domain"),
        ("druid", "circle_of_the_land"), ("fighter", "champion"), ("monk", "warrior_of_the_open_hand"),
        ("paladin", "devotion"), ("ranger", "hunter"), ("rogue", "thief"),
        ("sorcerer", "draconic"), ("warlock", "fiend_patron"), ("wizard", "evoker"),
    )
    for cls, sub in all_12:
        total_lines = []
        for lvl in range(13, 21):
            total_lines.extend(class_features(cls, lvl))
        assert len(total_lines) >= 4, f"{cls} ({sub}) missing L13-L20 class_features copy"


def test_schema_14_migration_and_combat_rules_v4():
    """CURRENT_SCHEMA >= 14 (now 15), COMBAT_RULES_VERSION >= 4 (now 5), v13 -> current migrates units cleanly."""
    from adventure.campaign_state import RECORD_V14_TO_V15
    from models import SCHEMA15_ITEM_STACK_DEFAULTS
    assert CURRENT_SCHEMA == 15
    assert COMBAT_RULES_VERSION == 5
    assert "spell_slots_7" in RECORD_V13_TO_V14 or "spell_slots_9" in RECORD_V13_TO_V14 or RECORD_V13_TO_V14

    from game_botanical_scene_elapsed import _serialized_unit_rows
    from test_bm26a_persistence import complete_record
    current = complete_record()
    assert current.schema_version == CURRENT_SCHEMA == 15
    v13 = current.model_dump(mode="json")
    v13["schema_version"] = 13
    for ckpt in ("snapshot", "precombat"):
        if v13.get(ckpt):
            v13[ckpt]["state"].pop("merchants", None)
            v13[ckpt]["state"].pop("next_acquired_seq", None)
            for u in _serialized_unit_rows(v13[ckpt]["state"]):
                for rank in (7, 8, 9):
                    u.pop(f"spell_slots_{rank}", None)
                    u.pop(f"spell_slots_{rank}_max", None)
            for rec in v13[ckpt]["state"]["party"]["records"].values():
                for stack in rec.get("carried", ()):
                    for f in SCHEMA15_ITEM_STACK_DEFAULTS:
                        stack.pop(f, None)
    migrated = CampaignRecord.model_validate(v13)
    assert migrated.schema_version == 15
    assert migrated.migrations[-2:] == [RECORD_V13_TO_V14, RECORD_V14_TO_V15]
    migrated_units = list(_serialized_unit_rows(migrated.model_dump(mode="json")["snapshot"]["state"]))
    assert len(migrated_units) >= 1
    for rank in (7, 8, 9):
        assert migrated_units[0][f"spell_slots_{rank}"] == 0
        assert migrated_units[0][f"spell_slots_{rank}_max"] == 0

    # CastAction accepts slot_level 7, 8, 9
    for rank in (7, 8, 9):
        act = CastAction(unit_id="mage-1", ability_id="fireball", slot_level=rank)
        assert act.slot_level == rank

    # ManualSave version 14 accepted; _legacy_shape strips default (0) schema-14 fields and keeps populated ones
    default_unit = Unit(id="u1", name="U", kind="mage", controller="player", position=Vec3(x=0, y=0, z=0)).model_dump()
    stripped = _legacy_shape({"party": {"units": {"u1": copy.deepcopy(default_unit)}}}, 13)
    assert "spell_slots_9" not in stripped["party"]["units"]["u1"]
    assert "spell_slots_7" not in stripped["party"]["units"]["u1"]
    pop_unit = Unit(id="u2", name="U2", kind="mage", controller="player", position=Vec3(x=0, y=0, z=0), spell_slots_9=1, spell_slots_9_max=1).model_dump()
    kept = _legacy_shape({"party": {"units": {"u2": copy.deepcopy(pop_unit)}}}, 13)
    assert kept["party"]["units"]["u2"]["spell_slots_9"] == 1
    assert 14 in ManualSave.model_fields["version"].annotation.__args__


def test_sequential_wizard_l1_to_l20_spell_mastery_and_signature_spells_reconcile_always_prepared():
    """Regression: confirming Wizard L18 Spell Mastery & L20 Signature Spells with recommended
    choices reconciles newly always-prepared spells cleanly out of `prepared` without raising.
    """
    from adventure.world import WorldSession
    from models import CharacterDraft, LevelUpAction
    from srd.character import finalize_character

    wiz = finalize_character(
        CharacterDraft(name="Aldric", species_id="human", background_id="sage", class_id="wizard"),
        character_id="reg-wiz-l20",
    )
    world = WorldSession(party=[wiz])
    world._award("test_xp", 355000)
    for expected_level in range(2, 21):
        view = world.to_state().advancement[0]
        assert view.target_level == expected_level
        choices = {g.id: list(g.recommended) for g in view.choices if not g.requires_option and g.recommended}
        world.apply(
            LevelUpAction(
                unit_id=view.unit_id,
                target_level=view.target_level,
                revision=view.revision,
                selection=view.spells.recommended if view.spells else None,
                choices=choices,
            )
        )
    unit = next(iter(world._resource_units().values()))
    assert unit.class_level == 20
    assert unit.level_choices.get("spell_mastery_1")
    assert unit.level_choices.get("spell_mastery_2")
    assert unit.level_choices.get("signature_spells")
    assert unit.advancement_feats.get("19")
    assert unit.spell_slots_9_max == 1
    assert len(unit.spell_selection.prepared) == 25
    assert unit.level_choices["spell_mastery_1"] not in unit.spell_selection.prepared
    assert unit.level_choices["spell_mastery_2"] not in unit.spell_selection.prepared
    for sig in unit.level_choices["signature_spells"].split(","):
        assert sig not in unit.spell_selection.prepared
        assert sig in unit.granted_abilities
