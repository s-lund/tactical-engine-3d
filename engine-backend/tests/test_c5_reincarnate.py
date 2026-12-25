"""Tests for Level 5 Necromancy: Reincarnate (`reincarnate`, TKT-92).

Canonical SRD 5.2 citations (`rules/SRD_CC_v5.2.pdf`; attribution in NOTICE):
- Spell Descriptions -> Reincarnate, `rules/SRD_CC_v5.2.pdf`, p. 158
- Spellcasting -> Casting a Spell -> Longer Casting Times, `rules/SRD_CC_v5.2.pdf`, p. 105
- Character Origins -> Character Species, `rules/SRD_CC_v5.2.pdf`, pp. 83-86
- Classes -> Druid -> Druid Spell List, `rules/SRD_CC_v5.2.pdf`, p. 45
- User-approved gameplay adaptations A3 + A4 (`docs/c5-l4-l6-spell-adaptations.md`)
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import random
from typing import Any

import pytest

from adventure.catalog import load_adventure
from adventure.progression import LEVEL_FIVE_SUBCLASSES, apply_class_level
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.reincarnate import (
    PROMPT_STATE_KEY,
    build_world_actions,
    handle_world_action,
    install_reincarnate_runtime,
    resolve_district_reincarnate,
)
from game import GameSession
from models import (
    CastAction,
    CharacterDraft,
    ItemStack,
    MagicInitiateGrant,
    SpellSelection,
    WorldDoAction,
    WorldSnapshot,
)
import parties
from persist import JsonStore
from srd import spell_access
from srd.abilities import ABILITIES
from srd.c5_species import unit_species_id, unit_species_lineage
from srd.character import finalize_character, unit_from_character
from srd.feature_rules import has_feat
from srd.spell_matrix import EngineView, live_engine, load_facts, load_rows, validate_engine, validate_structure, validate_test_refs
from srd.spells_l4_l6.reincarnate import (
    ABILITY_DEF,
    CLASS_LIST_ENTRIES,
    REINCARNATE_CAST_ROUNDS,
    REINCARNATE_COST_GP,
    REINCARNATE_DISABLED_REASON,
    REINCARNATE_MAX_DEATH_ROUNDS,
    REINCARNATE_SPECIES_TABLE,
    SPELL_ID,
    SPELL_LIST_ENTRY,
    SPELL_SPEC,
    apply_reincarnate_species,
    next_required_reincarnate_choice,
    roll_reincarnate_species,
    validate_reincarnate_choices,
    validate_reincarnate_target,
)


class _FixedD10Rng(random.Random):
    """Deterministic RNG yielding a scripted sequence of 1d10 faces, then seeded fallback."""

    def __init__(self, scripted_d10: list[int] | None = None, seed: int = 12345):
        super().__init__(seed)
        self._scripted = list(scripted_d10 or ())

    def __deepcopy__(self, memo: dict[int, Any]) -> _FixedD10Rng:
        clone = _FixedD10Rng(list(self._scripted))
        clone.setstate(self.getstate())
        memo[id(self)] = clone
        return clone

    def randint(self, a: int, b: int) -> int:
        if a == 1 and b == 10 and self._scripted:
            return self._scripted.pop(0)
        return super().randint(a, b)


def _make_leveled_record(
    *,
    name: str,
    species_id: str,
    class_id: str,
    background_id: str,
    level: int = 9,
    lineage: str | None = None,
    size: str = "medium",
    extra_prepared: tuple[str, ...] = (),
) -> tuple[ Any, Any ]:
    install_reincarnate_runtime()
    draft = CharacterDraft(
        name=name,
        species_id=species_id,
        lineage=lineage,
        size=size,  # type: ignore[arg-type]
        background_id=background_id,
        class_id=class_id,
    )
    rec = finalize_character(draft)
    if level >= 3 and class_id in LEVEL_FIVE_SUBCLASSES:
        rec.subclass = LEVEL_FIVE_SUBCLASSES[class_id]
    unit = unit_from_character(rec, (0, 0), "S")
    if level > 1:
        apply_class_level(unit, level)
    rec.class_level = unit.class_level
    rec.hp_max = unit.hp_max
    rec.hp = unit.hp
    rec.subclass = unit.subclass
    if extra_prepared and unit.spell_selection is not None:
        merged = list(dict.fromkeys([*unit.spell_selection.prepared, *extra_prepared]))
        unit.spell_selection = unit.spell_selection.model_copy(update={"prepared": merged})
        spell_access.grant_selection(unit)
    rec.spell_selection = unit.spell_selection.model_copy(deep=True) if unit.spell_selection else None
    rec.spell_selection_level = level
    rec.granted_abilities = list(unit.granted_abilities)
    rec.level_choices = dict(unit.level_choices)
    return rec, unit


def _make_hollowbeck_party_world(tmp_path: Path, *, seed: int = 902) -> tuple[JsonStore, parties.SavedParty, WorldSession]:
    install_reincarnate_runtime()
    druid_rec, _ = _make_leveled_record(
        name="Rowan",
        species_id="wood_elf" if False else "elf",
        lineage="wood_elf",
        class_id="druid",
        background_id="acolyte",
        level=9,
        extra_prepared=("reincarnate",),
    )
    dwarf_rec, _ = _make_leveled_record(
        name="Borin",
        species_id="dwarf",
        class_id="fighter",
        background_id="soldier",
        level=9,
    )
    elf_wiz_rec, _ = _make_leveled_record(
        name="Lyra",
        species_id="elf",
        lineage="high_elf",
        class_id="wizard",
        background_id="sage",
        level=9,
        extra_prepared=("detect_magic",),
    )
    human_rog_rec, _ = _make_leveled_record(
        name="Kestrel",
        species_id="human",
        class_id="rogue",
        background_id="criminal",
        level=9,
    )
    store = JsonStore(tmp_path)
    for r in (druid_rec, dwarf_rec, elf_wiz_rec, human_rog_rec):
        store.put_character(r)
    saved_party = parties.new_party("Ashwood Circle", [druid_rec, dwarf_rec, elf_wiz_rec, human_rog_rec])
    saved_party.money_cp = 2500 * 100  # 2,500 gp
    store.put_party(saved_party)
    world = parties.begin_adventure(saved_party, "hollowbeck")
    world.rng = random.Random(seed)
    return store, saved_party, world


# ---------------------------------------------------------------------------
# Metadata, Matrix Validation, Normal Character Selection & Combat Restriction
# ---------------------------------------------------------------------------


def test_reincarnate_metadata_matrix_and_combat_restriction():
    install_reincarnate_runtime()
    assert SPELL_SPEC.id == "reincarnate"
    assert SPELL_SPEC.level == 5 and SPELL_SPEC.school == "necromancy" and SPELL_SPEC.srd_page == 158
    assert SPELL_SPEC.casting_time == "1 hour" and SPELL_SPEC.range_feet == 5
    assert SPELL_SPEC.material_cost_gp == 1000 and SPELL_SPEC.material_consumed is True
    assert CLASS_LIST_ENTRIES == {"reincarnate": SPELL_LIST_ENTRY}
    assert SPELL_LIST_ENTRY["classes"] == ["druid"]
    assert ABILITY_DEF.slot_level == 5 and ABILITY_DEF.disabled_reason == REINCARNATE_DISABLED_REASON

    # Normal eligible character selection: Druid unlocks L5 spells at class level 9.
    assert "reincarnate" not in spell_access.eligible("druid", 8)
    assert "reincarnate" in spell_access.eligible("druid", 9)
    assert "reincarnate" not in spell_access.eligible("cleric", 9)
    rec = spell_access.recommended("druid", level=9)
    chosen = rec.model_copy(update={"prepared": [*rec.prepared[:-1], "reincarnate"]})
    validated = spell_access.validate("druid", 9, chosen)
    assert "reincarnate" in validated.prepared

    # Matrix validation: structure, test refs, and engine view with central icon stubbed.
    facts, rows = load_facts(), load_rows()
    assert "reincarnate" in rows and rows["reincarnate"]["status"] == "implemented"
    assert validate_structure(facts, rows) == []
    assert validate_test_refs({"reincarnate": rows["reincarnate"]}) == []
    eng = live_engine()
    view = EngineView(
        spell_lists={**eng.spell_lists, "reincarnate": SPELL_LIST_ENTRY},
        abilities={**eng.abilities, "reincarnate": ABILITY_DEF},
        duplicate_spell_list_keys=eng.duplicate_spell_list_keys,
        icon_exists=lambda icon: True if icon == "reincarnate" else eng.icon_exists(icon),
        ref_exists=eng.ref_exists,
        eligible=eng.eligible,
        mystic_pool=eng.mystic_pool,
        engine_grants=eng.engine_grants,
        module_specs={**eng.module_specs, "reincarnate": SPELL_SPEC},
        module_lists={**eng.module_lists, "reincarnate": SPELL_LIST_ENTRY},
    )
    row_problems = [
        p for p in validate_engine(facts, rows, view)
        if p.startswith("reincarnate:") or "reincarnate" in p
    ]
    assert row_problems == []

    # Combat restriction: 1-hour casting time is disabled in combat and spends neither Action nor slot.
    _, druid = _make_leveled_record(
        name="Rowan", species_id="elf", lineage="wood_elf", class_id="druid", background_id="acolyte",
        level=9, extra_prepared=("reincarnate",),
    )
    _, ally = _make_leveled_record(
        name="Borin", species_id="dwarf", class_id="fighter", background_id="soldier", level=9,
    )
    game = GameSession(random.Random(7))
    game.clear_arena()
    druid.position.x, druid.position.y = 2, 2
    ally.position.x, ally.position.y = 3, 2
    ally.dead = True
    ally.hp = 0
    game.units = {druid.id: druid, ally.id: ally}
    game.active_unit_id = druid.id
    game.selected_unit_id = druid.id
    state = game.to_state()
    btn = next(a for a in state.combat_actions if a.id == "reincarnate")
    assert btn.enabled is False and btn.reason == REINCARNATE_DISABLED_REASON
    slots_before = druid.spell_slots_5
    with pytest.raises(ValueError, match="1-hour casting time"):
        game.apply(CastAction(type="cast", unit_id=druid.id, ability_id="reincarnate", target_id=ally.id))
    assert druid.spell_slots_5 == slots_before and druid.action_available is True


# ---------------------------------------------------------------------------
# AC1: Remains, Humanoid Eligibility, Time Since Death, Consumed Oils, 1d10 Table & Choices
# ---------------------------------------------------------------------------


def test_reincarnate_target_validation_remains_humanoid_10_days_and_consumed_oils(tmp_path: Path):
    _, _, world = _make_hollowbeck_party_world(tmp_path)
    units = world._resource_units()
    druid, borin = units[world.party_slots[0].id], units[world.party_slots[1].id]
    borin_rec = world.party_slots[1].record

    # 1. Living target is rejected.
    assert "not dead" in (validate_reincarnate_target(borin, elapsed_rounds=100, record=borin_rec) or "")

    # 2. Remains check: disintegrated / no_remains fails, while partial piece_of_body / missing_body_parts succeeds!
    borin.dead = True
    borin.hp = 0
    borin.death_round = 100
    borin.conditions.append("disintegrated")
    assert "piece of its remains" in (validate_reincarnate_target(borin, elapsed_rounds=200, record=borin_rec) or "")
    borin.conditions.remove("disintegrated")

    borin.spell_modifiers["remains_state"] = "no_remains"
    assert "piece of its remains" in (validate_reincarnate_target(borin, elapsed_rounds=200, record=borin_rec) or "")
    borin.spell_modifiers.pop("remains_state", None)

    for partial_tag in ("piece_of_body", "missing_body_parts", "severed_limb"):
        borin.conditions.append(partial_tag)
        assert validate_reincarnate_target(borin, elapsed_rounds=200, record=borin_rec) is None
        borin.conditions.remove(partial_tag)

    # 3. Humanoid check: Undead, Beast, Construct, Fiend fail; Humanoid succeeds.
    for non_humanoid in ("undead", "beast", "construct", "fiend"):
        borin.creature_type = non_humanoid
        assert "Humanoid" in (validate_reincarnate_target(borin, elapsed_rounds=200, record=borin_rec) or "")
    borin.creature_type = ""
    borin.conditions.append("undead")
    assert "Humanoid" in (validate_reincarnate_target(borin, elapsed_rounds=200, record=borin_rec) or "")
    borin.conditions.remove("undead")
    assert validate_reincarnate_target(borin, elapsed_rounds=200, record=borin_rec) is None

    # 4. Time since death: <= 10 days (144,000 rounds) succeeds; 144,001 fails; Gentle Repose extends.
    assert validate_reincarnate_target(borin, elapsed_rounds=100 + REINCARNATE_MAX_DEATH_ROUNDS, record=borin_rec) is None
    assert "more than 10 days" in (
        validate_reincarnate_target(borin, elapsed_rounds=100 + REINCARNATE_MAX_DEATH_ROUNDS + 1, record=borin_rec) or ""
    )
    borin.feature_uses["gentle_repose_protected_rounds"] = 5000
    assert validate_reincarnate_target(
        borin, elapsed_rounds=100 + REINCARNATE_MAX_DEATH_ROUNDS + 4000, record=borin_rec
    ) is None
    borin.feature_uses.pop("gentle_repose_protected_rounds", None)

    # 5. Physical consumed oils stack vs 1,000 gp currency consumption.
    world.rng = _FixedD10Rng([9])  # 9 = Orc (no sub-choices)
    world.party_slots[0].record.carried.append(ItemStack(id="rare_oils_1000gp", name="Rare Oils (1,000 gp)", qty=1))
    gp_before = world.currency
    assert handle_world_action(world, f"spell-w5:reincarnate:{druid.id}:{borin.id}")
    assert handle_world_action(world, f"spell-w5:reincarnate:{druid.id}:confirm:{borin.id}")
    assert world.currency == gp_before  # Physical oils consumed instead of coin!
    assert all(s.id != "rare_oils_1000gp" for s in world.party_slots[0].record.carried)
    assert not borin.dead and unit_species_id(borin) == "orc"


def test_reincarnate_species_table_rerolls_and_all_nine_species_required_choices_fixed_seed():
    # Exact PDF p. 158 1d10 table mapping (2..10) + reroll on 1.
    assert REINCARNATE_SPECIES_TABLE == {
        2: "dragonborn",
        3: "dwarf",
        4: "elf",
        5: "gnome",
        6: "goliath",
        7: "halfling",
        8: "human",
        9: "orc",
        10: "tiefling",
    }
    sp, chain = roll_reincarnate_species(_FixedD10Rng([1, 1, 6]))
    assert sp == "goliath" and chain == (1, 1, 6)

    # Real stdlib seed rolling a natural 1 first, then rerolling deterministically:
    reroll_seed = next(
        s for s in range(500)
        if random.Random(s).randint(1, 10) == 1
    )
    sp_a, chain_a = roll_reincarnate_species(random.Random(reroll_seed))
    sp_b, chain_b = roll_reincarnate_species(random.Random(reroll_seed))
    assert chain_a[0] == 1 and len(chain_a) >= 2
    assert (sp_a, chain_a) == (sp_b, chain_b)

    # Exercise all 9 species and their required choices + invalid-choice rejections.
    base_rec, base_unit = _make_leveled_record(
        name="Tester", species_id="dwarf", class_id="fighter", background_id="soldier", level=6,
    )

    def _fresh():
        r = deepcopy(base_rec)
        u = deepcopy(base_unit)
        u.dead = True
        u.hp = 0
        return r, u

    # Choice-free species: Dwarf (3), Halfling (7), Orc (9)
    for sp_id, expected_size, expected_dv in (("dwarf", "medium", 120), ("halfling", "small", 0), ("orc", "medium", 120)):
        r, u = _fresh()
        assert next_required_reincarnate_choice(sp_id, u, r, {}) is None
        with pytest.raises(ValueError):
            validate_reincarnate_choices(sp_id, u, r, {"lineage": "red"})
        out = apply_reincarnate_species(u, r, new_species_id=sp_id, choices={})
        assert out.new_species_id == sp_id and u.size == expected_size and u.darkvision_feet == expected_dv

    # Dragonborn (2): requires Draconic Ancestry
    r, u = _fresh()
    p = next_required_reincarnate_choice("dragonborn", u, r, {})
    assert p is not None and p.key == "lineage" and len(p.options) == 10
    with pytest.raises(ValueError):
        apply_reincarnate_species(u, r, new_species_id="dragonborn", choices={})
    assert u.dead is True  # Atomic rejection!
    apply_reincarnate_species(u, r, new_species_id="dragonborn", choices={"lineage": "silver"})
    assert "cold" in u.damage_resistances and "breath_weapon" in u.granted_abilities and "draconic_flight" in u.granted_abilities

    # Elf (4): requires Elven Lineage + Spell Ability + Keen Senses (plus optional High Elf cantrip)
    r, u = _fresh()
    assert next_required_reincarnate_choice("elf", u, r, {}).key == "lineage"
    assert next_required_reincarnate_choice("elf", u, r, {"lineage": "high_elf"}).key == "species_spell_ability"
    assert next_required_reincarnate_choice(
        "elf", u, r, {"lineage": "high_elf", "species_spell_ability": "intelligence"}
    ).key == "keen_senses_skill"
    apply_reincarnate_species(
        u, r, new_species_id="elf",
        choices={
            "lineage": "high_elf",
            "species_spell_ability": "intelligence",
            "keen_senses_skill": "perception",
            "high_elf_cantrip": "ray_of_frost",
        },
    )
    assert u.sleeps is False and u.save_advantages == ["charmed"]
    assert "perception" in u.skills and r.keen_senses_skill == "perception"
    assert {"ray_of_frost", "detect_magic", "misty_step"} <= set(u.granted_abilities)

    # Gnome (5): requires Gnomish Lineage + Spell Ability (Small)
    r, u = _fresh()
    apply_reincarnate_species(
        u, r, new_species_id="gnome",
        choices={"lineage": "forest_gnome", "species_spell_ability": "wisdom"},
    )
    assert u.size == "small" and set(u.save_advantages) == {"INT", "WIS", "CHA"}
    assert {"minor_illusion", "speak_with_animals"} <= set(u.granted_abilities)

    # Goliath (6): requires Giant Ancestry (Speed 35, Large Form at L5+)
    r, u = _fresh()
    apply_reincarnate_species(u, r, new_species_id="goliath", choices={"lineage": "cloud"})
    assert u.speed_feet == 35 and {"clouds_jaunt", "large_form"} <= set(u.granted_abilities)

    # Human (8): requires Size + Skillful + Versatile (test both Skilled and Magic Initiate)
    r, u = _fresh()
    # Soldier background already owns savage_attacker -> savage_attacker must be excluded from Versatile options!
    feat_prompt = next_required_reincarnate_choice(
        "human", u, r, {"size": "small", "human_skill": "stealth"}
    )
    assert feat_prompt is not None and feat_prompt.key == "human_versatile_feat"
    assert "savage_attacker" not in {o.id for o in feat_prompt.options}
    with pytest.raises(ValueError, match="already owned"):
        apply_reincarnate_species(
            u, r, new_species_id="human",
            choices={"size": "small", "human_skill": "stealth", "human_versatile_feat": "savage_attacker"},
        )
    apply_reincarnate_species(
        u, r, new_species_id="human",
        choices={
            "size": "small",
            "human_skill": "stealth",
            "human_versatile_feat": "skilled",
            "human_skilled_picks": ["arcana", "alchemists_supplies", "flute"],
        },
    )
    assert u.size == "small" and has_feat(u, "skilled") and has_feat(u, "savage_attacker")
    assert {"stealth", "arcana"} <= set(u.skills) and {"alchemists_supplies", "flute"} <= set(u.tools)
    assert u.feature_uses["heroic_inspiration"] == 1

    # Tiefling (10): requires Size + Fiendish Legacy + Spell Ability
    r, u = _fresh()
    apply_reincarnate_species(
        u, r, new_species_id="tiefling",
        choices={"size": "small", "lineage": "infernal", "species_spell_ability": "charisma"},
    )
    assert u.size == "small" and "fire" in u.damage_resistances
    assert {"thaumaturgy", "fire_bolt", "hellish_rebuke", "darkness"} <= set(u.granted_abilities)


# ---------------------------------------------------------------------------
# AC2: Replace ONLY Old Species Traits & Preserve Identity/Ownership Across Reload
# ---------------------------------------------------------------------------


def test_reincarnate_replaces_only_old_species_traits_and_preserves_identity_across_reload(tmp_path: Path):
    store, saved_party, world = _make_hollowbeck_party_world(tmp_path, seed=404)
    units = world._resource_units()
    borin_id = world.party_slots[1].id
    lyra_id = world.party_slots[2].id
    borin = units[borin_id]
    borin_rec = world.party_slots[1].record
    lyra = units[lyra_id]
    lyra_rec = world.party_slots[2].record

    # Capture Borin's non-species baseline before death (L9 Dwarf Champion Fighter).
    orig_party_id = saved_party.id
    orig_member_ids = [m.id for m in saved_party.members]
    borin_hp_max_dwarf = borin.hp_max
    borin_class_abilities = [a for a in borin.granted_abilities if a != "stonecunning"]
    borin_scores = (borin.strength, borin.dexterity, borin.constitution, borin.intelligence, borin.wisdom, borin.charisma)
    borin_equipped = borin_rec.equipped.model_copy(deep=True)
    borin_xp = borin_rec.xp

    # 1. Dwarf -> Halfling: loses Dwarven Toughness (-9 HP at L9), Poison Res, Stonecunning, Darkvision 120;
    #    gains Small size & Brave (frightened save advantage); keeps ID, class, level, subclass, gear, XP!
    borin.dead = True
    borin.hp = 0
    borin.hp_max_reduction = 5  # Life Drain suffered before death is cleared on the newly formed body!
    borin.hp_max -= 5
    apply_reincarnate_species(borin, borin_rec, new_species_id="halfling", choices={})
    world.party_hp[borin_id] = (borin.hp, borin.hp_max)
    assert borin.id == borin_rec.id == orig_member_ids[1]
    assert borin.hp_max == borin_hp_max_dwarf - 9 and borin.hp == borin.hp_max
    assert borin_rec.hp_max == borin.hp_max and borin.hp_max_reduction == 0
    assert "poison" not in borin.damage_resistances
    assert "stonecunning" not in borin.granted_abilities and "stonecunning" not in borin.feature_uses
    assert borin.size == "small" and borin.darkvision_feet == 0 and borin.save_advantages == ["frightened"]
    assert all(a in borin.granted_abilities for a in borin_class_abilities)
    assert (borin.strength, borin.dexterity, borin.constitution, borin.intelligence, borin.wisdom, borin.charisma) == borin_scores
    assert borin_rec.equipped == borin_equipped and borin_rec.xp == borin_xp

    # 2. High Elf Wizard (owns `prestidigitation` + `misty_step` via Elf, AND `detect_magic` via Wizard prepared!)
    #    -> Blue Dragonborn: loses Elf `prestidigitation`, `misty_step`, Keen Senses `perception`, `sleeps=False`;
    #    KEEPS Wizard-prepared `detect_magic` and background Magic Initiate (`magic_initiate_wizard`)!
    assert "prestidigitation" in lyra.granted_abilities and "detect_magic" in lyra.granted_abilities
    lyra.dead = True
    lyra.hp = 0
    apply_reincarnate_species(lyra, lyra_rec, new_species_id="dragonborn", choices={"lineage": "blue"})
    world.party_hp[lyra_id] = (lyra.hp, lyra.hp_max)
    assert "prestidigitation" not in lyra.granted_abilities
    assert "misty_step" not in lyra.granted_abilities
    assert "detect_magic" in lyra.granted_abilities  # Preserved from Wizard spell_selection!
    assert "perception" not in lyra.skills and lyra_rec.keen_senses_skill is None
    assert lyra.sleeps is True and "lightning" in lyra.damage_resistances
    assert {"breath_weapon", "draconic_flight"} <= set(lyra.granted_abilities)

    # 3. Save WorldSession + SavedParty to JsonStore, reload both ways, verify zero duplicate heroes!
    save_record = parties.save_world(store, world, "save-reincarnate-1", "hollowbeck")
    reloaded_party = store.get_party(orig_party_id)
    assert reloaded_party.id == orig_party_id
    assert [m.id for m in reloaded_party.members] == orig_member_ids
    assert len(store.list_parties()) == 1  # No duplicate party!

    borin_saved = reloaded_party.members[1]
    lyra_saved = reloaded_party.members[2]
    assert borin_saved.species_id == "halfling" and borin_saved.lineage is None and borin_saved.size == "small"
    assert borin_saved.hp_max == borin_hp_max_dwarf - 9 and borin_saved.class_level == 9
    assert lyra_saved.species_id == "dragonborn" and lyra_saved.lineage == "blue"
    assert "detect_magic" in lyra_saved.granted_abilities and "prestidigitation" not in lyra_saved.granted_abilities

    # Reload via WorldSnapshot AND via parties.begin_adventure on the saved party:
    snap = WorldSnapshot.model_validate_json(save_record.world.model_dump_json())
    restored_world = WorldSession(
        ir=load_adventure("hollowbeck"),
        party=[m.model_copy(deep=True) for m in reloaded_party.members],
        snapshot=snap,
    )
    r_units = restored_world._resource_units()
    assert list(r_units) == orig_member_ids
    assert unit_species_id(r_units[borin_id]) == "halfling" and r_units[borin_id].hp_max == borin_hp_max_dwarf - 9
    assert unit_species_id(r_units[lyra_id]) == "dragonborn" and unit_species_lineage(r_units[lyra_id]) == "blue"

    next_world = parties.begin_adventure(reloaded_party, "drowned_mill")
    n_units = next_world._resource_units()
    assert [s.id for s in next_world.party_slots] == orig_member_ids
    assert unit_species_id(n_units[borin_id]) == "halfling"
    assert "lightning" in n_units[lyra_id].damage_resistances


# ---------------------------------------------------------------------------
# AC3: Playable Route Cast, Cost, Rejection, Zero-Spend Cancellation & District Parity
# ---------------------------------------------------------------------------


def test_playable_route_cast_cost_rejection_and_zero_spend_cancellation(tmp_path: Path):
    _, _, world = _make_hollowbeck_party_world(tmp_path, seed=313)
    units = world._resource_units()
    druid_id = world.party_slots[0].id
    kestrel_id = world.party_slots[3].id
    druid = units[druid_id]
    kestrel = units[kestrel_id]

    def _world_actions() -> list[Any]:
        wview = world.to_state().world
        assert wview is not None
        return list(wview.actions)

    def _act(aid: str) -> None:
        world.apply(WorldDoAction(action_id=aid))

    # Advance along playable Hollowbeck route (talk/explore at hub) before a party death.
    travel_actions = [a.id for a in _world_actions() if a.id.startswith("travel:") and a.enabled]
    assert travel_actions
    _act(travel_actions[0])

    # Kestrel (L9 Human Rogue) falls; verify Reincarnate appears in world.to_state().world.actions.
    kestrel.dead = True
    kestrel.hp = 0
    kestrel.death_round = world.elapsed_rounds
    world.party_hp[kestrel_id] = (0, kestrel.hp_max)

    open_id = f"spell-w5:reincarnate:{druid_id}:{kestrel_id}"
    confirm_id = f"spell-w5:reincarnate:{druid_id}:confirm:{kestrel_id}"
    cancel_id = f"spell-w5:reincarnate:{druid_id}:cancel"
    action_map = {a.id: a for a in _world_actions()}
    assert open_id in action_map and action_map[open_id].enabled is True

    # 1. Zero-spend cancellation via real `world.apply(WorldDoAction(...))` flow!
    gp_before = world.currency
    slots_5_before = druid.spell_slots_5
    rounds_before = world.elapsed_rounds
    rng_before = world.rng.getstate()

    _act(open_id)
    assert PROMPT_STATE_KEY in world.equipment_state
    cancel_actions = {a.id: a for a in _world_actions()}
    assert cancel_id in cancel_actions
    _act(cancel_id)

    assert PROMPT_STATE_KEY not in world.equipment_state
    assert world.currency == gp_before
    assert druid.spell_slots_5 == slots_5_before
    assert world.elapsed_rounds == rounds_before
    assert world.rng.getstate() == rng_before
    assert kestrel.dead is True

    # 2. Rejection when gold < 1,000 gp (disabled in action list & refused before spend).
    world.currency = 999
    disabled_row = next(a for a in build_world_actions(world) if a.id == open_id)
    assert disabled_row.enabled is False and "1000 gp" in (disabled_row.reason or "")
    with pytest.raises(ValueError, match="Action is not available"):
        world.apply(WorldDoAction(action_id=confirm_id))
    with pytest.raises(ValueError, match="1000 gp"):
        handle_world_action(world, confirm_id)
    assert druid.spell_slots_5 == slots_5_before and world.elapsed_rounds == rounds_before

    # 3. Full playable cast with fixed seed rolling `1 -> 10` (reroll 1 into Tiefling!),
    #    driving every required species choice through `world.apply(WorldDoAction(...))`!
    world.currency = 2500
    world.rng = _FixedD10Rng([1, 10], seed=888)  # 1 = Roll again, 10 = Tiefling
    _act(open_id)
    _act(confirm_id)

    # Cost and 1-hour clock spent once upon confirming ritual; cancel is no longer allowed mid-choice.
    assert world.currency == 2500 - REINCARNATE_COST_GP
    assert world._resource_units()[druid_id].spell_slots_5 == slots_5_before - 1
    assert world.elapsed_rounds == rounds_before + REINCARNATE_CAST_ROUNDS
    with pytest.raises(ValueError, match="Action is not available"):
        world.apply(WorldDoAction(action_id=cancel_id))
    with pytest.raises(ValueError, match="no unconfirmed"):
        handle_world_action(world, cancel_id)

    # Forged / invalid choice option is rejected without corrupting pending prompt!
    with pytest.raises(ValueError, match="Action is not available"):
        world.apply(WorldDoAction(action_id=f"spell-w5:reincarnate:{druid_id}:pick:size:gargantuan"))
    with pytest.raises(ValueError, match="Invalid option"):
        handle_world_action(world, f"spell-w5:reincarnate:{druid_id}:pick:size:gargantuan")

    # Pick required Tiefling choices through real `world.apply(WorldDoAction(...))` buttons:
    _act(f"spell-w5:reincarnate:{druid_id}:pick:size:small")
    _act(f"spell-w5:reincarnate:{druid_id}:pick:lineage:chthonic")
    _act(f"spell-w5:reincarnate:{druid_id}:pick:species_spell_ability:charisma")

    kestrel = world._resource_units()[kestrel_id]
    assert PROMPT_STATE_KEY not in world.equipment_state
    assert kestrel.dead is False and kestrel.hp == kestrel.hp_max
    assert unit_species_id(kestrel) == "tiefling" and unit_species_lineage(kestrel) == "chthonic"
    assert kestrel.size == "small" and "necrotic" in kestrel.damage_resistances
    assert {"thaumaturgy", "chill_touch", "false_life", "ray_of_enfeeblement"} <= set(kestrel.granted_abilities)
    # Continues playing normally on the Hollowbeck route after revival:
    back_actions = [a.id for a in _world_actions() if a.id.startswith("travel:") and a.enabled]
    assert back_actions
    _act(back_actions[0])

    # 4. District campaign consumer parity + CampaignRecord validate_snapshot compliance!
    from adventure.campaign_state import Snapshot, RandomState, validate_snapshot
    from adventure.campaign_store import CampaignStore
    import campaign_packages
    from campaign_packages import package
    from campaign_player import PlayerCampaignSession, portable_party

    ir, catalog, bindings, _ = package()
    c_store = CampaignStore(tmp_path / "campaign")
    p_party = portable_party(parties.new_party(
        "Blackmarsh Circle",
        [
            world.party_slots[0].record.model_copy(deep=True),
            world.party_slots[1].record.model_copy(deep=True),
        ],
    ))
    # Fund expedition with 1,500 gp and kill member 1 for district Reincarnate.
    first_id, second_id = list(p_party.records)[0], list(p_party.records)[1]
    p_party.currency_gp = 1500
    p_party.records[first_id].gold_gp = 1500
    session = PlayerCampaignSession.create(
        c_store, ir, p_party, catalog=catalog, bindings=bindings,
        party_name="Blackmarsh Circle", districts=campaign_packages.registered_districts(),
    )
    st = session._work.state
    st.party.units[first_id].spell_slots_5 = 1
    st.party.units[second_id].dead = True
    st.party.units[second_id].hp = 0
    st.party.units[second_id].death_round = st.elapsed_rounds
    st.party.records[second_id].hp = 0

    # Rejected choice in district consumer preserves RNG, gold, and slot!
    d_rng = _FixedD10Rng([2], seed=55)  # 2 = Dragonborn (requires lineage)
    rng_snap = d_rng.getstate()
    with pytest.raises(ValueError, match="Draconic Ancestry"):
        resolve_district_reincarnate(
            st, session.program, d_rng, caster_id=first_id, target_id=second_id, choices={},
        )
    assert d_rng.getstate() == rng_snap and st.party.currency_gp == 1500

    msg, out, rolls = resolve_district_reincarnate(
        st, session.program, _FixedD10Rng([1, 3], seed=55),
        caster_id=first_id, target_id=second_id, choices={}, work=session._work,
    )
    assert rolls == (1, 3) and out is not None and out.new_species_id == "dwarf"
    assert "Dwarf" in msg and st.party.currency_gp == 500
    assert not st.party.units[second_id].dead
    validate_snapshot(Snapshot(state=st, rng=RandomState.capture(session._work.rng.getstate())), session)
