"""Classes → Wizard / Evoker (L1–L4), rules/SRD_CC_v5.2.pdf; see NOTICE."""
from __future__ import annotations

import pytest

from adventure.resources import (
    arcane_recovery_options,
    recover,
    use_arcane_recovery,
)
from adventure.world import WorldSession
from models import (
    CastAction,
    CharacterDraft,
    LevelUpAction,
    SpellChoicesAction,
    SpellSelection,
    WorldSnapshot,
)
from srd.abilities import get_ability, unit_spell_attack_bonus, unit_spell_save_dc
from srd.character import finalize_character, unit_from_character
from srd.dice import ScriptedRng
from srd.feature_rules import potent_cantrip
from srd.spell_access import eligible, pending_view
from test_status_spells import battle


def _wizard_record():
    return finalize_character(
        CharacterDraft(
            name="Lyra",
            species_id="human",
            background_id="criminal",
            class_id="wizard",
            class_skills=["arcana", "history"],
            cantrips=["fire_bolt", "ray_of_frost", "acid_splash"],
            spellbook=[
                "magic_missile",
                "mage_armor",
                "shield",
                "sleep",
                "thunderwave",
                "burning_hands",
            ],
            prepared=["magic_missile", "mage_armor", "shield", "sleep"],
        )
    )


def test_wizard_l1_to_l4_progression_scholar_savant_and_slot_preservation():
    record = _wizard_record()
    world = WorldSession(party=[record])
    u1 = world._resource_units()[record.id]
    assert (u1.class_level, u1.spell_slots_1_max, u1.spell_slots_2_max) == (1, 2, 0)
    assert len(u1.spell_selection.cantrips) == 3
    assert len(u1.spell_selection.spellbook) == 6
    assert len(u1.spell_selection.prepared) == 4
    assert arcane_recovery_options(u1) == []  # No expended slots yet.

    # Spend 1 L1 slot — L1 Arcane Recovery budget is ceil(1/2) = 1.
    u1.spell_slots_1 = 1
    assert arcane_recovery_options(u1) == [(1, 0)]
    use_arcane_recovery(u1, 1, 0)
    assert u1.spell_slots_1 == 2
    assert arcane_recovery_options(u1) == []  # Once per Long Rest.

    # Spend 1 L1 slot before advancing L1→L2; must stay spent!
    u1.spell_slots_1 = 1
    world.hero_xp = {u1.id: 300}
    v2 = world.to_state().advancement[0]
    exp_group = next(g for g in v2.choices if g.id == "expertise")
    # Criminal gives stealth/sleight_of_hand (excluded from Scholar); Wizard gives arcana/history.
    assert set(exp_group.options) == {"arcana", "history"}
    sel2 = v2.spells.recommended.model_copy(deep=True)
    world.apply(
        LevelUpAction(
            unit_id=u1.id,
            target_level=2,
            revision=v2.revision,
            choices={"expertise": ["arcana"]},
            selection=sel2,
        )
    )
    u2 = world._resource_units()[record.id]
    assert (u2.class_level, u2.spell_slots_1, u2.spell_slots_1_max) == (2, 2, 3)
    assert u2.expertise_skills == ["arcana"]
    assert len(u2.spell_selection.spellbook) == 8
    assert len(u2.spell_selection.prepared) == 5

    # Advance L2→L3: Evoker subclass + Evocation Savant (2 free Evocation spells L1–L2) + L2 slots.
    world.hero_xp[u1.id] = 900
    v3 = world.to_state().advancement[0]
    assert not any("Subclass coverage is incomplete" in item for item in v3.limitations)
    assert any("Evocation Savant" in g for g in v3.gains)
    sel3 = v3.spells.recommended.model_copy(deep=True)
    assert len(sel3.spellbook) == 10
    assert len(sel3.savant) == 2
    assert not (set(sel3.savant) & set(sel3.spellbook))
    # Can prepare a Savant spell directly from the spellbook + Savant pool.
    sel3.prepared = sel3.prepared[:5] + [sel3.savant[0]]
    world.apply(
        LevelUpAction(
            unit_id=u1.id,
            target_level=3,
            revision=v3.revision,
            choices={},
            selection=sel3,
        )
    )
    u3 = world._resource_units()[record.id]
    assert u3.subclass == "evoker"
    assert (u3.spell_slots_1, u3.spell_slots_1_max, u3.spell_slots_2, u3.spell_slots_2_max) == (3, 4, 2, 2)
    assert sel3.savant[0] in u3.granted_abilities

    # Long Rest resets Arcane Recovery; at L3/L4 budget is ceil(level/2) = 2 (two L1 OR one L2).
    recover(u3, unit_from_character(world.party_slots[0].record, (0, 0), "N"))
    u3.spell_slots_1 = 2
    u3.spell_slots_2 = 1
    assert set(arcane_recovery_options(u3)) == {(1, 0), (2, 0), (0, 1)}
    use_arcane_recovery(u3, 0, 1)
    assert (u3.spell_slots_1, u3.spell_slots_2) == (2, 2)
    # Persists arcane_recovery_used across WorldSnapshot reload.
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    assert arcane_recovery_options(restored._resource_units()[record.id]) == []

    # Advance L3→L4: 4th cantrip, 12 book + 2 Savant, 7 prepared, 3 L2 slots, INT +2 ASI.
    world.hero_xp[u1.id] = 2700
    v4 = world.to_state().advancement[0]
    sel4 = v4.spells.recommended.model_copy(deep=True)
    assert len(sel4.cantrips) == 4
    assert len(sel4.spellbook) == 12
    assert len(sel4.savant) == 2
    assert len(sel4.prepared) == 7
    old_dc = unit_spell_save_dc(u3, "burning_hands")
    old_atk = unit_spell_attack_bonus(u3, "fire_bolt")
    world.apply(
        LevelUpAction(
            unit_id=u1.id,
            target_level=4,
            revision=v4.revision,
            choices={"ability_score_improvement": ["Intelligence +2"]},
            selection=sel4,
        )
    )
    u4 = world._resource_units()[record.id]
    assert u4.class_level == 4
    assert (u4.spell_slots_1, u4.spell_slots_1_max, u4.spell_slots_2, u4.spell_slots_2_max) == (2, 4, 3, 3)
    assert unit_spell_save_dc(u4, "burning_hands") == old_dc + 1
    assert unit_spell_attack_bonus(u4, "fire_bolt") == old_atk + 1
    assert pending_view(u4) is None

    # Long Rest lets Wizard replace 1 cantrip, but NOT Savant or spellbook spells.
    u4.spell_rest_pending = True
    rv = world.to_state().spell_choices[0]
    replacement_cantrip = next(c for c in eligible("wizard", 4, cantrip=True) if c not in u4.spell_selection.cantrips)
    rest_sel = u4.spell_selection.model_copy(deep=True)
    rest_sel.cantrips[0] = replacement_cantrip
    world.apply(SpellChoicesAction(unit_id=u4.id, revision=rv.revision, selection=rest_sel))
    assert replacement_cantrip in world._resource_units()[record.id].granted_abilities


def test_evoker_potent_cantrip_covers_attacks_saves_no_riders_downed_and_excludes_flame_blade():
    # 1) Ray of Frost miss: half damage, NO frost_slow rider, and logs downed if lethal.
    game, caster, enemy = battle([1, 1, 6])
    caster.class_kit, caster.class_level, caster.subclass = "wizard", 3, "evoker"
    caster.granted_abilities = ["ray_of_frost", "chill_touch", "shocking_grasp", "poison_spray", "acid_splash"]
    enemy.hp = 3
    game.apply(CastAction(unit_id=caster.id, ability_id="ray_of_frost", target_id=enemy.id))
    assert enemy.hp == 0
    assert "frost_slow" not in enemy.conditions
    assert any("Potent Cantrip" in line.text for line in game.combat_log)
    assert any(line.kind == "downed" for line in game.combat_log)

    # 2) Chill Touch miss: half damage, NO healing_blocked rider.
    game2, caster2, enemy2 = battle([1, 8])
    caster2.class_kit, caster2.class_level, caster2.subclass = "wizard", 3, "evoker"
    caster2.granted_abilities = ["chill_touch"]
    enemy2.position.x, enemy2.position.y = caster2.position.x + 1, caster2.position.y
    enemy2.hp = 20
    game2.apply(CastAction(unit_id=caster2.id, ability_id="chill_touch", target_id=enemy2.id))
    assert enemy2.hp == 16  # floor(8/2) = 4
    assert "healing_blocked" not in enemy2.conditions

    # 3) Acid Splash successful DEX save: half damage + Potent Cantrip log.
    game3, caster3, enemy3 = battle([6, 20, 20])
    caster3.class_kit, caster3.class_level, caster3.subclass = "wizard", 3, "evoker"
    caster3.granted_abilities = ["acid_splash"]
    enemy3.hp = 20
    game3.apply(
        CastAction(
            unit_id=caster3.id,
            ability_id="acid_splash",
            target={"x": enemy3.position.x, "y": enemy3.position.y},
            confirm=True,
        )
    )
    assert enemy3.hp == 17  # floor(6/2) = 3
    assert any("Potent Cantrip" in line.text for line in game3.combat_log)

    # 4) flame_blade_attack is a level-2 spell's melee attack, NOT a cantrip.
    assert not potent_cantrip(caster3, get_ability("flame_blade_attack"))
