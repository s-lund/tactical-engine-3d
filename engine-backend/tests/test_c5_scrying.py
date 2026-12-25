"""TKT-93: Spell Descriptions → Scrying, rules/SRD_CC_v5.2.pdf, p. 160; see NOTICE.

Adaptation: docs/c5-l4-l6-spell-adaptations.md (A1 + A2 + A4).
Covers:
- AC1: Same-plane eligibility, 1,000+ GP non-consumed focus, knowledge (+5/0/-5) & connection
  (0/-2/-4/-10) WIS save modifiers via resolve_save + unit_spell_save_dc, failed vs successful
  saves, and 24-hour repeat-target lock.
- AC2: Mobile creature sensor following target movement, fixed familiar-location sensor, ward
  respect (Nondetection / Private Sanctum), limited disclosure (no concealed ID leak), and
  ending the view when Concentration or 10-min duration ends.
- AC3: Eligible caster WorldSession utility_actions (`verb='utility_spell'`, real `ir.actors` +
  visited locations), fail-closed combat ResolverEntry, cost/cancel/reload, and matrix structure.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.scrying import (
    cast_scrying_creature,
    cast_scrying_location,
    end_scrying_concentration,
    move_scried_target,
    set_scrying_focus,
    tick_effects,
)
from game_spells_l4_l6.scrying import RESOLVERS, resolve_scrying_combat
from models import CharacterDraft, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spells_l4_l6.scrying import (
    CAST_TIME_ROUNDS,
    CLASS_LIST_ENTRIES,
    DURATION_ROUNDS,
    RETRY_LOCK_ROUNDS,
    SPELL_ID,
    SPELL_SPEC,
    scrying_save_modifier,
)


def _wizard_world():
    rec = finalize_character(
        CharacterDraft(name="Vesper", species_id="human", background_id="sage", class_id="wizard")
    )
    rec.subclass = "evoker"
    world = WorldSession(party=[rec])
    wiz = world._resource_units()[rec.id]
    wiz.subclass = "evoker"
    wiz.class_level = 9
    wiz.proficiency_bonus = 4
    wiz.intelligence = 18  # +4 -> DC 16
    wiz.spell_slots_5 = 3
    wiz.spell_slots_5_max = 3
    wiz.granted_abilities.append(SPELL_ID)
    return rec, world, wiz


def test_auto_discovery_spec_modifiers_combat_fail_closed_and_matrix() -> None:
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "scrying"
    assert SPELL_SPEC.level == 5
    assert SPELL_SPEC.school == "divination"
    assert SPELL_SPEC.srd_page == 160
    assert SPELL_SPEC.material_cost_gp == 1000 and SPELL_SPEC.material_consumed is False
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["bard", "cleric", "druid", "warlock", "wizard"]
    assert SPELL_ID in ABILITIES and ABILITIES[SPELL_ID].disabled_reason is not None
    assert len(RESOLVERS) == 1 and RESOLVERS[0].name == "c5_l4_l6:scrying"
    assert scrying_save_modifier("secondhand", "none") == 5
    assert scrying_save_modifier("firsthand", "likeness") == -2
    assert scrying_save_modifier("extensive", "possession") == -9
    assert scrying_save_modifier("extensive", "body_part") == -15
    with pytest.raises(ValueError, match="10-minute casting time"):
        resolve_scrying_combat(None, None, ABILITIES[SPELL_ID])  # type: ignore[arg-type]
    assert validate_structure(load_facts(), load_rows()) == []


def test_same_plane_focus_knowledge_connection_modifiers_and_24h_retry_lock() -> None:
    _, world, wiz = _wizard_world()

    # Missing or cheap (<1000 GP) focus rejects atomically
    set_scrying_focus(world, wiz, 500)
    with pytest.raises(ValueError, match="1,000"):
        cast_scrying_creature(
            world, wiz, target_id="v1", target_name="Rival", target_location_id="loc.loft"
        )
    assert wiz.spell_slots_5 == 3

    # Valid 1,000 GP non-consumed focus; different plane rejected atomically
    set_scrying_focus(world, wiz, 1000)
    with pytest.raises(ValueError, match="same plane"):
        cast_scrying_creature(
            world, wiz, target_id="v1", target_name="Rival", target_location_id="loc.loft",
            target_plane="feywild",
        )
    assert wiz.spell_slots_5 == 3

    # Secondhand (+5) helps target succeed: d20=12 + 0 + 5 = 17 >= DC 16 -> resists + 24h lock!
    res_save = cast_scrying_creature(
        world, wiz, target_id="v1", target_name="Rival", target_location_id="loc.loft",
        knowledge="secondhand", connection="none", rng=ScriptedRng([12]),
    )
    assert res_save["connected"] is False and res_save["reason"] == "saved" and res_save["modifier"] == 5
    assert wiz.spell_slots_5 == 2

    # Repeat attempt within 24 hours rejected atomically before spending slot!
    with pytest.raises(ValueError, match="24 hours"):
        cast_scrying_creature(
            world, wiz, target_id="v1", target_name="Rival", target_location_id="loc.loft",
            knowledge="extensive", connection="body_part", rng=ScriptedRng([1]),
        )
    assert wiz.spell_slots_5 == 2

    # After 24 hours, lock clears; Extensive + body_part (-15) makes d20=19 fail (19 - 15 = 4 < 16)!
    world.elapsed_rounds += RETRY_LOCK_ROUNDS
    tick_effects(world, RETRY_LOCK_ROUNDS)
    res_fail = cast_scrying_creature(
        world, wiz, target_id="v1", target_name="Rival", target_location_id="loc.loft",
        knowledge="extensive", connection="body_part", rng=ScriptedRng([19]),
    )
    assert res_fail["connected"] is True and res_fail["modifier"] == -15
    assert wiz.concentrating_ability == SPELL_ID


def test_mobile_creature_sensor_fixed_location_sensor_wards_disclosure_and_concentration() -> None:
    _, world, wiz = _wizard_world()
    set_scrying_focus(world, wiz, 1000)
    loc0 = world.location_id

    # 1. Mobile creature sensor follows target movement & never leaks concealed IDs
    res = cast_scrying_creature(
        world, wiz, target_id="v2", target_name="Courier", target_location_id="loc.mill",
        concealed_ids={"secret_spy"}, rng=ScriptedRng([3]),
    )
    assert res["connected"] is True and res["sensor"]["sensor_kind"] == "mobile"
    assert "secret_spy" not in str(res["sensor"]["view"])
    move_scried_target(world, "v2", "loc.bridge")
    assert world.equipment_state["scrying"]["sensors"][wiz.id]["location_id"] == "loc.bridge"

    # Ending Concentration terminates the sensor view
    assert end_scrying_concentration(world, wiz) is True
    assert wiz.concentrating_ability == ""
    assert wiz.id not in world.equipment_state["scrying"]["sensors"]

    # 2. Fixed familiar-location sensor does not move; unfamiliar location rejected atomically
    with pytest.raises(ValueError, match="unfamiliar"):
        cast_scrying_location(world, wiz, location_id="loc.unseen_vault")
    res_loc = cast_scrying_location(world, wiz, location_id=loc0)
    assert res_loc["connected"] is True and res_loc["sensor"]["sensor_kind"] == "fixed"
    move_scried_target(world, "v2", "loc.elsewhere")
    assert world.equipment_state["scrying"]["sensors"][wiz.id]["location_id"] == loc0

    # 10-minute duration expiry clears the sensor and Concentration
    world.elapsed_rounds += DURATION_ROUNDS
    tick_effects(world, DURATION_ROUNDS)
    assert wiz.id not in world.equipment_state["scrying"]["sensors"]
    assert wiz.concentrating_ability == ""

    # 3. Wards (Nondetection / Private Sanctum) block Scrying without disclosing target details
    world.equipment_state["private_sanctums"] = {loc0: {"protections": ["divination"]}}
    res_ward = cast_scrying_location(world, wiz, location_id=loc0)
    assert res_ward["connected"] is False and res_ward["reason"] == "warded" and res_ward["sensor"] is None


def test_world_session_utility_actions_ir_actors_cancel_and_reload() -> None:
    rec, world, wiz = _wizard_world()
    set_scrying_focus(world, wiz, 1000)

    # WorldSession exposes Cast Scrying with verb='utility_spell'
    s0 = world.to_state()
    open_act = next(a for a in s0.world.actions if a.id == f"spell-w5:{SPELL_ID}:{wiz.id}:open")
    assert open_act.verb == "utility_spell" and open_act.enabled is True

    # Open -> Cancel leaves slots and clock untouched
    start_rounds = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=open_act.id))
    menu = world.to_state().world.actions
    assert any(a.id.startswith(f"spell-w5:{SPELL_ID}:{wiz.id}:location:") and a.verb == "utility_spell" for a in menu)
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:cancel"))
    assert wiz.spell_slots_5 == 3 and world.elapsed_rounds == start_rounds

    # Open -> Scry visited location persists in equipment_state across WorldSnapshot reload
    world.apply(WorldDoAction(action_id=open_act.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:location:{world.location_id}"))
    assert wiz.spell_slots_5 == 2 and world.elapsed_rounds == start_rounds + CAST_TIME_ROUNDS

    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    assert wiz.id in restored.equipment_state["scrying"]["sensors"]
    assert restored.equipment_state["scrying"]["sensors"][wiz.id]["sensor_kind"] == "fixed"


def test_scrying_real_focus_private_sanctum_nondetection_modifiers_wisdom_and_elapse(monkeypatch) -> None:
    """TKT-93 r2: Live WorldSession focus via _w5_gp_afford, real Private Sanctum & Nondetection, modifier menu, real WIS/plane, and _elapse."""
    from adventure.world_spells_l4_l6.private_sanctum import cast_private_sanctum

    rec, world, wiz = _wizard_world()
    wiz.granted_abilities.append("private_sanctum")
    wiz.spell_slots_4 = 3
    wiz.spell_slots_4_max = 3
    wiz.spell_slots_5 = 6
    wiz.spell_slots_5_max = 6
    world.rng = ScriptedRng([15, 15, 15, 15, 15, 15])

    # 1. No test helper called: <1,000 gp (5,000 sp) disables open; >=1,000 gp (12,000 sp) enables it and is NOT consumed!
    world.currency = 5000
    s_poor = world.to_state()
    open_id = f"spell-w5:{SPELL_ID}:{wiz.id}:open"
    assert next(a for a in s_poor.world.actions if a.id == open_id).enabled is False
    with pytest.raises(ValueError, match="not available|1,000"):
        world.apply(WorldDoAction(action_id=open_id))

    world.currency = 12000  # 1,200 gp in sp
    s_rich = world.to_state()
    assert next(a for a in s_rich.world.actions if a.id == open_id).enabled is True

    # Track that real session._elapse(CAST_TIME_ROUNDS) is called instead of raw elapsed_rounds mutation.
    elapse_calls: list[int] = []
    orig_elapse = world._elapse

    def _spy_elapse(rounds: int) -> None:
        elapse_calls.append(rounds)
        orig_elapse(rounds)

    monkeypatch.setattr(world, "_elapse", _spy_elapse)

    # 2. Modifier menu via WorldDoAction (knowledge:extensive + connection:body_part -> -15) + real target WIS/plane.
    actor = world.ir.actors[0]
    world.equipment_state.setdefault("scrying", {}).setdefault("target_meta", {})[actor.id] = {
        "wisdom": 20,  # +5 WIS mod; with d20=15 +5 -15 = 5 < DC 16 -> fails save!
        "plane": "material",
    }
    world.apply(WorldDoAction(action_id=open_id))
    menu = world.to_state().world.actions
    assert any(a.id == f"spell-w5:{SPELL_ID}:{wiz.id}:knowledge:extensive" for a in menu)
    assert any(a.id == f"spell-w5:{SPELL_ID}:{wiz.id}:connection:body_part" for a in menu)
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:knowledge:extensive"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:connection:body_part"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:creature:{actor.id}"))
    assert CAST_TIME_ROUNDS in elapse_calls
    assert world.currency == 12000  # Non-consumed focus!
    assert world.equipment_state["scrying"]["sensors"][wiz.id]["active"] is True

    # Cross-plane target metadata is rejected atomically via live WorldDoAction!
    world.equipment_state["scrying"]["target_meta"][actor.id] = {"wisdom": 10, "plane": "astral"}
    world.apply(WorldDoAction(action_id=open_id))
    with pytest.raises(ValueError, match="same plane"):
        world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:creature:{actor.id}"))

    # 3. Real Private Sanctum (block_divination_sensors) blocks Scrying; sound_barrier alone does NOT!
    loc0 = world.location_id
    cast_private_sanctum(world, wiz, protections=("sound_barrier",), location_id=loc0)
    res_unblocked = cast_scrying_location(world, wiz, location_id=loc0)
    assert res_unblocked["connected"] is True

    cast_private_sanctum(world, wiz, protections=("block_divination_sensors",), location_id=loc0)
    res_ps = cast_scrying_location(world, wiz, location_id=loc0)
    assert res_ps["connected"] is False and res_ps["reason"] == "warded"

    # 4. Real Nondetection (_w5_nondetection_active_for) blocks Scrying on the warded target!
    world.equipment_state["nondetection"] = {
        "target_nd": {"expires_round": world.elapsed_rounds + 500}
    }
    res_nd = cast_scrying_creature(
        world, wiz, target_id="target_nd", target_name="Veiled Mage", target_location_id="loc.other"
    )
    assert res_nd["connected"] is False and res_nd["reason"] == "warded"
