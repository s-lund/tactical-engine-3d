"""Tests for Hallucinatory Terrain (TKT-74).

Grounded in:
  - Spell Descriptions -> Hallucinatory Terrain, rules/SRD_CC_v5.2.pdf, p. 139
  - Longer Casting Times, rules/SRD_CC_v5.2.pdf, p. 105
  - Illusion precedent in docs/c2-combat-spells.md
"""
from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adventure.world_spells_l4_l6.hallucinatory_terrain import (
    cast_hallucinatory_terrain_in_world,
    project_hallucinatory_terrain_to_combat,
    tick_hallucinatory_terrain_clock,
)
from game import GameSession
from game_movement import compute_move_layers
from game_spells_l4_l6.hallucinatory_terrain import (
    RESOLVERS,
    dispel_hallucinatory_terrain,
    observer_perception_in_combat,
    on_unit_moved,
    resolve_hallucinatory_terrain_combat,
    resolve_hallucinatory_terrain_study,
)
from models import Vec3
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import get_spell_slots, set_spell_slots
from srd.dice import Dice, ScriptedRng
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.hallucinatory_terrain import (
    CLASS_LIST_ENTRIES,
    HALLUCINATORY_TERRAIN_CAST_ROUNDS,
    HALLUCINATORY_TERRAIN_DURATION_ROUNDS,
    HALLUCINATORY_TERRAIN_ID,
    HALLUCINATORY_TERRAIN_STUDY_ID,
    HallucinatoryTerrainEffect,
    SPELL_SPEC,
    perceived_terrain_for,
)


def _setup_session(*, class_kit: str = "wizard", slots: dict[int, int] | None = None):
    session = GameSession()
    session.reset()
    session.deployment_pending = False
    session.show_deployment_zone = False
    players = [u for u in session.units.values() if u.controller == "player"]
    enemies = [u for u in session.units.values() if u.controller == "ai"]
    caster = players[0]
    observer_a = enemies[0]
    observer_b = enemies[1]
    caster.class_kit = class_kit
    caster.class_level = 9
    caster.intelligence = 18
    caster.proficiency_bonus = 4
    caster.hp = caster.hp_max = 50
    caster.position = Vec3(x=1, y=1, z=0)
    caster.area_effects = []
    slot_map = dict(slots if slots is not None else {4: 2, 5: 1})
    for lvl in (1, 2, 3, 4, 5, 6):
        set_spell_slots(caster, lvl, slot_map.get(lvl, 0))
    caster.granted_abilities = list({*caster.granted_abilities, HALLUCINATORY_TERRAIN_ID})

    for obs in (observer_a, observer_b):
        obs.hp = obs.hp_max = 40
        obs.intelligence = 10
        obs.action_available = True
        obs.skills = ["investigation"]
        obs.senses = []
    observer_a.position = Vec3(x=3, y=4, z=0)
    observer_b.position = Vec3(x=2, y=4, z=0)
    return session, caster, observer_a, observer_b


def test_metadata_auto_discovery_and_matrix_structure():
    """Auto-discovery registers combat-restricted Hallucinatory Terrain + Study and matrix passes."""
    assert SPELL_SPEC.id == HALLUCINATORY_TERRAIN_ID
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.srd_page == 139
    assert SPELL_SPEC.casting_time == "10 minutes"
    assert SPELL_SPEC.concentration is False
    assert SPELL_SPEC.duration_rounds == HALLUCINATORY_TERRAIN_DURATION_ROUNDS
    assert CLASS_LIST_ENTRIES[HALLUCINATORY_TERRAIN_ID]["classes"] == [
        "bard",
        "druid",
        "warlock",
        "wizard",
    ]
    assert HALLUCINATORY_TERRAIN_ID in ABILITIES
    assert ABILITIES[HALLUCINATORY_TERRAIN_ID].disabled_reason is not None
    assert HALLUCINATORY_TERRAIN_STUDY_ID in ABILITIES
    assert len(RESOLVERS) == 2

    facts = load_facts()
    rows = load_rows()
    problems = [p for p in validate_structure(facts, rows) if p.startswith(f"{HALLUCINATORY_TERRAIN_ID}:")]
    assert problems == []
    assert rows[HALLUCINATORY_TERRAIN_ID]["status"] == "implemented"


def test_natural_terrain_perception_and_unchanged_collision_and_movement():
    """AC1: natural terrain looks different to affected observers; physical collision & movement unchanged."""
    session, caster, obs_a, _obs_b = _setup_session(class_kit="druid")
    blocked_before, no_stand_before, diff_before = compute_move_layers(session, obs_a)

    elapsed: list[int] = []
    effect = cast_hallucinatory_terrain_in_world(
        caster,
        location_id="hollowbeck_marsh",
        real_terrain="open_field",
        illusory_preset="crevasse",
        cells=[(4, 4), (5, 4), (4, 5), (5, 5)],
        clock_advance_cb=elapsed.append,
    )
    assert elapsed == [HALLUCINATORY_TERRAIN_CAST_ROUNDS]
    assert get_spell_slots(caster, 4) == 1
    assert effect.rounds_left == 14400

    # Project into combat arena: physical collision, no_stand, and difficult terrain MUST NOT CHANGE!
    project_hallucinatory_terrain_to_combat(caster, effect)
    blocked_after, no_stand_after, diff_after = compute_move_layers(session, obs_a)
    assert blocked_after == blocked_before
    assert no_stand_after == no_stand_before
    assert diff_after == diff_before

    # Affected observer perceives the illusory crevasse; caster sees vague overlay on real open_field.
    assert observer_perception_in_combat(session, obs_a)["perceived"] == "crevasse"
    assert observer_perception_in_combat(session, obs_a)["discerned"] is False
    assert observer_perception_in_combat(session, caster)["perceived"] == "open_field"
    assert observer_perception_in_combat(session, caster)["vague_overlay"] == "crevasse"
    assert observer_perception_in_combat(session, caster)["discerned"] is True


def test_physical_interaction_study_discernment_and_observer_specific_presentation():
    """AC2: Study Investigation (fail vs pass), physical tactile interaction, and observer-specific views."""
    session, caster, obs_a, obs_b = _setup_session(class_kit="wizard")
    # Non-tactile-obvious pair (forest -> hill): Study action required to discern.
    effect = cast_hallucinatory_terrain_in_world(
        caster,
        location_id="pine_ridge",
        real_terrain="forest",
        illusory_preset="hill",
        cells=[(4, 4), (5, 4)],
    )
    assert effect.tactile_obvious is False
    project_hallucinatory_terrain_to_combat(caster, effect)

    # Observer A takes Study action and FAILS Investigation (roll 2) -> still sees hill.
    assert resolve_hallucinatory_terrain_study(session, obs_a, dice=Dice(ScriptedRng([2]))) is False
    assert obs_a.action_available is False
    assert observer_perception_in_combat(session, obs_a)["perceived"] == "hill"
    assert observer_perception_in_combat(session, obs_a)["discerned"] is False

    # Observer B takes Study action and SUCCEEDS Investigation (roll 20) -> discerns forest + vague overlay!
    assert resolve_hallucinatory_terrain_study(session, obs_b, dice=Dice(ScriptedRng([20]))) is True
    assert observer_perception_in_combat(session, obs_b)["perceived"] == "forest"
    assert observer_perception_in_combat(session, obs_b)["vague_overlay"] == "hill"
    assert observer_perception_in_combat(session, obs_b)["discerned"] is True
    # Observer A is STILL fooled (observer-specific presentation!).
    assert observer_perception_in_combat(session, obs_a)["discerned"] is False

    # Truesight immediately discerns without a Study action.
    obs_a.senses = ["truesight"]
    assert perceived_terrain_for(effect, obs_a)["discerned"] is True
    obs_a.senses = []

    # Tactile-obvious pair (pond -> grassy_meadow): physically entering reveals the illusion!
    dispel_hallucinatory_terrain(session)
    obvious_effect = cast_hallucinatory_terrain_in_world(
        caster,
        location_id="mill_pond",
        real_terrain="pond",
        illusory_preset="grassy_meadow",
        cells=[(4, 4), (5, 4)],
    )
    assert obvious_effect.tactile_obvious is True
    project_hallucinatory_terrain_to_combat(caster, obvious_effect)
    assert observer_perception_in_combat(session, obs_a)["discerned"] is False
    obs_a.position = Vec3(x=4, y=4, z=0)
    on_unit_moved(session, obs_a)
    assert observer_perception_in_combat(session, obs_a)["discerned"] is True
    assert observer_perception_in_combat(session, obs_a)["perceived"] == "pond"


def test_combat_restriction_cost_rejection_reload_and_expiry_after_reentry():
    """AC3 & AC2: combat cast rejected; non-natural/no-slot rejected atomically; reload & 24h expiry."""
    session, caster, _obs_a, _obs_b = _setup_session(class_kit="bard", slots={4: 1})

    # Combat cast is restricted (10-minute casting time, p. 105) without spending slot.
    with pytest.raises(ValueError, match="10-minute casting time"):
        resolve_hallucinatory_terrain_combat(session, caster, ABILITIES[HALLUCINATORY_TERRAIN_ID])
    assert get_spell_slots(caster, 4) == 1

    # Manufactured/indoor terrain rejected atomically before spending slot.
    with pytest.raises(ValueError, match="only affects natural terrain"):
        cast_hallucinatory_terrain_in_world(
            caster,
            location_id="tavern_interior",
            real_terrain="stone_building",
            illusory_preset="swamp",
        )
    assert get_spell_slots(caster, 4) == 1

    # Invalid preset rejected atomically.
    with pytest.raises(ValueError, match="Unknown Hallucinatory Terrain preset"):
        cast_hallucinatory_terrain_in_world(
            caster,
            location_id="roadside",
            real_terrain="road",
            illusory_preset="floating_castle",
        )
    assert get_spell_slots(caster, 4) == 1

    # Valid cast persists across save/reload (to_dict/from_dict) and re-entry, then expires at 24h.
    effect = cast_hallucinatory_terrain_in_world(
        caster,
        location_id="roadside",
        real_terrain="road",
        illusory_preset="swamp",
    )
    assert get_spell_slots(caster, 4) == 0
    reloaded = HallucinatoryTerrainEffect.from_dict(effect.to_dict())
    assert reloaded == effect

    # Advance 12 hours (7200 rounds): still active on re-entry!
    after_12h = tick_hallucinatory_terrain_clock(reloaded, 7200)
    assert after_12h is not None and after_12h.rounds_left == 7200
    project_hallucinatory_terrain_to_combat(caster, after_12h)
    assert observer_perception_in_combat(session, _obs_a)["perceived"] == "swamp"

    # Advance remaining 12 hours (7200 rounds): expires cleanly!
    expired = tick_hallucinatory_terrain_clock(after_12h, 7200)
    assert expired is None
    assert dispel_hallucinatory_terrain(session, "roadside") == 1
    assert observer_perception_in_combat(session, _obs_a) is None

    # No remaining L4+ slot rejects atomically.
    with pytest.raises(ValueError, match="no level 4\\+ spell slot"):
        cast_hallucinatory_terrain_in_world(
            caster, location_id="roadside", real_terrain="road", illusory_preset="swamp"
        )


def test_world_session_utility_actions_reload_expiry_and_combat_study_followup():
    """TKT-74 rework: real WorldSession utility_actions/WorldDoAction, equipment_state reload, and combat study followup."""
    from adventure.world import WorldSession
    from adventure.world_spells_l4_l6.hallucinatory_terrain import (
        persisted_effects,
        tick_effects,
    )
    from models import CastAction, CharacterDraft, WorldDoAction, WorldSnapshot
    from srd.abilities import granted_ability_ids_for
    from srd.character import finalize_character

    record = finalize_character(
        CharacterDraft(name="Sylva", species_id="human", background_id="sage", class_id="druid")
    )
    record.subclass = "circle_of_the_land"
    world = WorldSession(party=[record])
    druid = world._resource_units()[record.id]
    druid.subclass = "circle_of_the_land"
    druid.class_level = 7
    druid.spell_slots_4 = 1
    druid.spell_slots_4_max = 1
    druid.granted_abilities.append(HALLUCINATORY_TERRAIN_ID)

    # 1. WorldSession lists Hallucinatory Terrain with verb='utility_spell'
    state0 = world.to_state()
    open_action = next(
        a for a in state0.world.actions
        if a.id == f"spell-w5:{HALLUCINATORY_TERRAIN_ID}:{druid.id}:open"
    )
    assert open_action.verb == "utility_spell" and open_action.enabled is True

    # 2. Open -> Cancel leaves slot and clock untouched
    start_rounds = world.elapsed_rounds
    world.apply(WorldDoAction(action_id=open_action.id))
    state_menu = world.to_state()
    cancel_action = next(
        a for a in state_menu.world.actions
        if a.id == f"spell-w5:{HALLUCINATORY_TERRAIN_ID}:{druid.id}:cancel"
    )
    assert cancel_action.verb == "utility_spell"
    world.apply(WorldDoAction(action_id=cancel_action.id))
    assert druid.spell_slots_4 == 1 and world.elapsed_rounds == start_rounds
    assert persisted_effects(world) == {}

    # 3. Open -> Cast 'swamp' spends L4 slot, advances 10 min (100 rounds), persists in equipment_state
    world.apply(WorldDoAction(action_id=open_action.id))
    world.apply(WorldDoAction(action_id=f"spell-w5:{HALLUCINATORY_TERRAIN_ID}:{druid.id}:cast:swamp"))
    assert druid.spell_slots_4 == 0
    assert world.elapsed_rounds == start_rounds + 100
    loc_id = world.location_id
    assert loc_id in persisted_effects(world)
    assert persisted_effects(world)[loc_id].illusory_preset == "swamp"

    # 4. WorldSnapshot save/reload preserves the effect, and tick_effects expires it after 24h
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    assert loc_id in persisted_effects(restored)
    tick_effects(restored, 7200)
    assert persisted_effects(restored)[loc_id].rounds_left == 7200
    tick_effects(restored, 7200)
    assert loc_id not in persisted_effects(restored)

    # 5. Combat Study follow-up surfaced via granted_ability_ids_for and castable via GameSession.apply(CastAction)
    session, caster, obs_a, _obs_b = _setup_session()
    session.rng = ScriptedRng([20, 20])
    effect = HallucinatoryTerrainEffect(
        caster_id=caster.id,
        spell_save_dc=14,
        location_id=loc_id,
        real_terrain="open_field",
        illusory_preset="swamp",
        cells=[(5, 5)],
        rounds_left=100,
        disbelieved_by=[caster.id],
        tactile_obvious=True,
    )
    project_hallucinatory_terrain_to_combat(caster, effect, units=session.units.values())
    assert HALLUCINATORY_TERRAIN_STUDY_ID in granted_ability_ids_for(caster)
    assert HALLUCINATORY_TERRAIN_STUDY_ID in granted_ability_ids_for(obs_a)
    obs_a.controller = "player"
    obs_a.action_available = True
    session.active_unit_id = obs_a.id
    session.selected_unit_id = obs_a.id
    session.apply(CastAction(unit_id=obs_a.id, ability_id=HALLUCINATORY_TERRAIN_STUDY_ID))
    assert obs_a.action_available is False
    assert observer_perception_in_combat(session, obs_a)["discerned"] is True
    dispel_hallucinatory_terrain(session, loc_id)
    assert HALLUCINATORY_TERRAIN_STUDY_ID not in granted_ability_ids_for(obs_a)
