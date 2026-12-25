"""Private Sanctum (Level 4 Abjuration, Wizard) — SRD 5.2 verification tests.

Canonical source: Spell Descriptions → Private Sanctum (p. 156),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1, A4).
"""
from __future__ import annotations

import pytest

from adventure.resources import advance_level
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.private_sanctum import (
    active_sanctum,
    cast_private_sanctum,
    dispel_private_sanctum,
    handle_action,
    tick_effects,
)
from models import CharacterDraft, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import L4_L6_EXPLORATION_SPELLS, L4_L6_SPELLS
from srd.character import finalize_character
from srd.spells_l4_l6.private_sanctum import (
    ALL_PROTECTIONS,
    CLASS_LIST_ENTRIES,
    PRIVATE_SANCTUM_CASTING_ROUNDS,
    PRIVATE_SANCTUM_DURATION_ROUNDS,
    PRIVATE_SANCTUM_PERMANENCE_DAYS,
    SPELL_SPEC,
    blocks_boundary,
    max_sanctum_side_feet,
    validate_sanctum_cast,
)


def _wizard_world(level: int = 9):
    record = finalize_character(
        CharacterDraft(
            name="Maren",
            species_id="human",
            background_id="sage",
            class_id="wizard",
        )
    )
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    unit.subclass = "evoker"
    advance_level(unit, level)
    if "private_sanctum" not in unit.granted_abilities:
        unit.granted_abilities = [*unit.granted_abilities, "private_sanctum"]
    return world, unit, record


def test_private_sanctum_metadata_registration_and_matrix_structure():
    """Verify auto-discovered Spec, Wizard access, combat restriction, and matrix row."""
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "private_sanctum"
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.school == "abjuration"
    assert SPELL_SPEC.srd_page == 156
    assert SPELL_SPEC.range_feet == 120
    assert SPELL_SPEC.duration_rounds == PRIVATE_SANCTUM_DURATION_ROUNDS
    assert CLASS_LIST_ENTRIES["private_sanctum"]["classes"] == ["wizard"]
    assert "private_sanctum" in L4_L6_SPELLS
    assert "private_sanctum" in L4_L6_EXPLORATION_SPELLS
    assert "private_sanctum" in ABILITIES
    assert "10 minutes" in (ABILITIES["private_sanctum"].disabled_reason or "")
    rows = load_rows()
    assert rows["private_sanctum"]["status"] == "implemented"
    assert validate_structure(load_facts(), rows) == []


def test_selected_protections_block_only_chosen_paths():
    """TKT-76 AC1: selected protections block their exact path; unselected ones do not apply."""
    world, wizard, _record = _wizard_world(level=7)
    sanctum = cast_private_sanctum(
        world,
        wizard,
        protections=("sound_barrier", "block_teleportation"),
        side_feet=50,
        slot_level=4,
    )
    assert blocks_boundary(sanctum, "sound", crosses_boundary=True)
    assert not blocks_boundary(sanctum, "sound", crosses_boundary=False)
    assert blocks_boundary(sanctum, "teleportation", crosses_boundary=True)
    # Unselected protections must NOT apply.
    assert not blocks_boundary(sanctum, "vision", crosses_boundary=True)
    assert not blocks_boundary(sanctum, "darkvision", crosses_boundary=True)
    assert not blocks_boundary(sanctum, "divination_sensor", crosses_boundary=True)
    assert not blocks_boundary(sanctum, "divination_target", target_inside=True)
    assert not blocks_boundary(sanctum, "planar_travel", target_inside=True)

    # Vision barrier blocks both normal vision and Darkvision; divination & planar travel work individually.
    wizard.spell_slots_4 = 1
    sanctum_all = cast_private_sanctum(world, wizard, protections=ALL_PROTECTIONS, side_feet=100, slot_level=4)
    for query in ("sound", "vision", "darkvision", "divination_sensor", "divination_target", "teleportation", "planar_travel"):
        assert blocks_boundary(sanctum_all, query, crosses_boundary=True, target_inside=True)


def test_area_size_upcasting_expiry_and_365_day_permanence():
    """TKT-76 AC2: legal area bounds, L5/L6 upcasting (+100 ft/level), 24h expiry, 365-day permanence."""
    assert max_sanctum_side_feet(4) == 100
    assert max_sanctum_side_feet(5) == 200
    assert max_sanctum_side_feet(6) == 300

    # Illegal area sizes, range, or forged protection keys reject cleanly.
    with pytest.raises(ValueError, match="between 5 and 100"):
        validate_sanctum_cast(slot_level=4, side_feet=4, protections=("sound_barrier",))
    with pytest.raises(ValueError, match="between 5 and 100"):
        validate_sanctum_cast(slot_level=4, side_feet=150, protections=("sound_barrier",))
    with pytest.raises(ValueError, match="120 feet"):
        validate_sanctum_cast(slot_level=4, side_feet=50, protections=("sound_barrier",), distance_feet=125)
    with pytest.raises(ValueError, match="Unknown Private Sanctum protection"):
        validate_sanctum_cast(slot_level=4, side_feet=50, protections=("invulnerability",))

    # Upcast to Level 5 allows a 200-ft Cube.
    world, wizard, _record = _wizard_world(level=9)
    wizard.spell_slots_5 = 1
    upcast = cast_private_sanctum(world, wizard, protections=("vision_barrier",), side_feet=200, slot_level=5)
    assert upcast.slot_level == 5 and upcast.side_feet == 200
    assert wizard.spell_slots_5 == 0
    assert active_sanctum(world) is not None

    # 24-hour world-clock expiry clears non-permanent ward.
    world.elapsed_rounds += PRIVATE_SANCTUM_DURATION_ROUNDS
    tick_effects(world, PRIVATE_SANCTUM_DURATION_ROUNDS)
    assert active_sanctum(world) is None

    # 365 consecutive daily castings make the ward permanent until dispelled.
    wizard.spell_slots_4 = 2
    first = cast_private_sanctum(world, wizard, protections=("block_planar_travel",), side_feet=60, slot_level=4)
    assert first.consecutive_days == 1 and not first.permanent
    # Simulate day 364 already reached on the same spot, then cast on day 365.
    store = world.equipment_state["private_sanctums"]
    store[world.location_id]["consecutive_days"] = PRIVATE_SANCTUM_PERMANENCE_DAYS - 1
    store[world.location_id]["last_cast_day"] = (world.elapsed_rounds // PRIVATE_SANCTUM_DURATION_ROUNDS)
    world.elapsed_rounds += PRIVATE_SANCTUM_DURATION_ROUNDS
    perm = cast_private_sanctum(world, wizard, protections=("block_planar_travel",), side_feet=60, slot_level=4)
    assert perm.consecutive_days == PRIVATE_SANCTUM_PERMANENCE_DAYS
    assert perm.permanent and perm.expires_round is None

    # Advancing time past 24 hours does NOT expire a permanent sanctum; dispelling removes it.
    world.elapsed_rounds += PRIVATE_SANCTUM_DURATION_ROUNDS * 10
    tick_effects(world, PRIVATE_SANCTUM_DURATION_ROUNDS * 10)
    assert active_sanctum(world) is not None and active_sanctum(world).permanent
    assert dispel_private_sanctum(world) is True
    assert active_sanctum(world) is None


def test_private_sanctum_world_action_cancel_rejection_and_reload():
    """TKT-76 AC2 & AC3: no idle Cancel button, custom subsets/sizing/upcast, dispel, and reload persistence."""
    world, wizard, record = _wizard_world(level=9)
    wizard.spell_slots_4 = 1
    wizard.spell_slots_4_max = 1
    wizard.spell_slots_5 = 1
    wizard.spell_slots_5_max = 1
    before_round = world.elapsed_rounds

    # When idle, Cancel Private Sanctum must NOT appear in WorldHUD actions!
    idle_ids = {a.id for a in world.to_state().world.actions if "private_sanctum" in a.id}
    assert f"spell-w5:private_sanctum:{wizard.id}:open" in idle_ids
    assert f"spell-w5:private_sanctum:{wizard.id}:cancel" not in idle_ids
    assert f"spell-w5:private_sanctum:{wizard.id}:dispel" not in idle_ids

    # Open configuration -> Cancel appears -> Cancel spends nothing and closes prompt.
    world.apply(WorldDoAction(action_id=f"spell-w5:private_sanctum:{wizard.id}:open"))
    open_ids = {a.id for a in world.to_state().world.actions if "private_sanctum" in a.id}
    assert f"spell-w5:private_sanctum:{wizard.id}:cancel" in open_ids
    world.apply(WorldDoAction(action_id=f"spell-w5:private_sanctum:{wizard.id}:cancel"))
    assert wizard.spell_slots_4 == 1
    assert wizard.spell_slots_5 == 1
    assert world.elapsed_rounds == before_round
    assert active_sanctum(world) is None
    assert f"spell-w5:private_sanctum:{wizard.id}:cancel" not in {
        a.id for a in world.to_state().world.actions if "private_sanctum" in a.id
    }

    # Open configuration, pick custom subset (remove 4 protections, keep sound_barrier + block_planar_travel),
    # upcast to L5 and set custom 200-ft cube via real WorldDoAction!
    world.apply(WorldDoAction(action_id=f"spell-w5:private_sanctum:{wizard.id}:open"))
    for remove_key in ("vision_barrier", "block_divination_sensors", "block_divination_targeting", "block_teleportation"):
        world.apply(WorldDoAction(action_id=f"spell-w5:private_sanctum:{wizard.id}:toggle:{remove_key}"))
    world.apply(WorldDoAction(action_id=f"spell-w5:private_sanctum:{wizard.id}:slot:5"))
    world.apply(WorldDoAction(action_id=f"spell-w5:private_sanctum:{wizard.id}:size:200"))
    world.apply(WorldDoAction(action_id=f"spell-w5:private_sanctum:{wizard.id}:confirm"))

    assert wizard.spell_slots_5 == 0
    assert wizard.spell_slots_4 == 1
    assert world.elapsed_rounds == before_round + PRIVATE_SANCTUM_CASTING_ROUNDS
    ward = active_sanctum(world)
    assert ward is not None
    assert ward.slot_level == 5 and ward.side_feet == 200
    assert set(ward.protections) == {"sound_barrier", "block_planar_travel"}
    assert ward.expires_round == world.elapsed_rounds + PRIVATE_SANCTUM_DURATION_ROUNDS

    # Reload via WorldSnapshot preserves chosen protections, cube size, and remaining duration.
    saved = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[record], snapshot=saved)
    restored_ward = active_sanctum(restored)
    assert restored_ward is not None
    assert restored_ward.slot_level == 5 and restored_ward.side_feet == 200
    assert set(restored_ward.protections) == {"sound_barrier", "block_planar_travel"}
    assert restored_ward.expires_round == ward.expires_round
    assert restored.elapsed_rounds == world.elapsed_rounds
    assert restored._resource_units()[record.id].spell_slots_5 == 0

    # Active ward exposes Dispel via WorldDoAction (and still no idle Cancel).
    restored_ids = {a.id for a in restored.to_state().world.actions if "private_sanctum" in a.id}
    assert f"spell-w5:private_sanctum:{wizard.id}:dispel" in restored_ids
    assert f"spell-w5:private_sanctum:{wizard.id}:cancel" not in restored_ids
    restored.apply(WorldDoAction(action_id=f"spell-w5:private_sanctum:{wizard.id}:dispel"))
    assert active_sanctum(restored) is None

    # Exhausted slots reject cleanly without changing clock or ward.
    wizard.spell_slots_4 = 0
    with pytest.raises(ValueError, match="No level 4\\+ spell slots"):
        handle_action(
            world,
            f"spell-w5:private_sanctum:{wizard.id}:full",
            spell_id="private_sanctum",
            caster=wizard,
            target=None,
            units=world._resource_units(),
        )
    assert world.elapsed_rounds == before_round + PRIVATE_SANCTUM_CASTING_ROUNDS


def test_private_sanctum_combat_resolver_fails_closed():
    """TKT-76 rework: explicit fail-closed combat ResolverEntry rejects combat CastAction atomically."""
    from game import GameSession
    from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY
    from grid import Grid
    from models import CastAction, Unit, Vec3
    from srd.abilities import get_ability
    from srd.dice import ScriptedRng

    entry = DEFAULT_ABILITY_REGISTRY.lookup(get_ability("private_sanctum"), phase="mixin")
    assert entry is not None and not entry.is_batch
    assert entry.name == "c5_l4_l6:private_sanctum"
    assert entry.group == "c5_l4_l6"

    wiz = Unit(
        id="w1",
        name="Maren",
        kind="mage",
        team="party",
        controller="player",
        position=Vec3(x=2, y=2, z=0),
        hp=44,
        hp_max=44,
        ac=13,
        speed_feet=30,
        class_id="wizard",
        class_level=7,
        granted_abilities=["private_sanctum"],
        spell_slots_4=1,
        spell_slots_4_max=1,
    )
    g = GameSession(rng=ScriptedRng([10] * 10))
    g.grid = Grid(width=8, height=8)
    g.units = {wiz.id: wiz}
    g.initiative_order = [wiz.id]
    g.initiative_counts = {wiz.id: 20}
    g.initiative_rolls = {wiz.id: [15]}
    g.initiative_index = 0
    g.active_unit_id = wiz.id
    g.selected_unit_id = wiz.id
    with pytest.raises(ValueError, match="10 minutes|10-minute"):
        g.apply(CastAction(unit_id="w1", ability_id="private_sanctum"))
    with pytest.raises(ValueError, match="10-minute casting time"):
        entry.resolve(g, g.units["w1"], get_ability("private_sanctum"), ())
    assert g.units["w1"].spell_slots_4 == 1
    assert g.units["w1"].action_available is True


def test_private_sanctum_runtime_enforcement_blocks_only_selected_protections():
    """TKT-76 AC1 rework: real runtime consumers honor selected protections and ignore unselected ones."""
    from adventure.catalog import load_adventure
    from adventure.world_spells_l4_l6.locate_creature import LOCATE_ACTIVE_KEY
    from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks
    from adventure.world_spells_l4_l6.secret_chest import (
        cast_secret_chest,
        set_linked_components,
    )
    from srd.c5_l4_l6_spells import set_spell_slots
    from srd.dice import ScriptedRng
    from srd.spells_l4_l6.secret_chest import ChestComponentPair

    adv = load_adventure("hollowbeck")
    record = finalize_character(
        CharacterDraft(name="Maren", species_id="human", background_id="sage", class_id="wizard")
    )
    record.class_level = 9
    record.subclass = "evoker"
    record.hp = record.hp_max = 54
    world = WorldSession(adv, party=[record], rng=ScriptedRng([10] * 20))
    wiz = world._resource_units()[record.id]
    wiz.granted_abilities = list(dict.fromkeys([
        *wiz.granted_abilities,
        "private_sanctum",
        "locate_creature",
        "arcane_eye",
        "tree_stride",
        "secret_chest",
    ]))
    set_spell_slots(wiz, 4, 12)
    set_spell_slots(wiz, 5, 4)

    # 1. Locate Creature vs block_divination_targeting on loc.m5 (actor.tam):
    # Unselected protection (sound_barrier only) must NOT block Locate Creature.
    world.equipment_state["familiar_actors"] = ["actor.tam"]
    cast_private_sanctum(world, wiz, protections=("sound_barrier",), location_id="loc.m5")
    world.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wiz.id}:open"))
    world.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wiz.id}:track:actor.tam"))
    assert world.equipment_state[LOCATE_ACTIVE_KEY]["cue"]["found"] is True

    # Selecting block_divination_targeting on loc.m5 blocks Locate Creature!
    cast_private_sanctum(world, wiz, protections=("block_divination_targeting",), location_id="loc.m5")
    world.apply(WorldDoAction(action_id=f"spell-w5:locate_creature:{wiz.id}:refresh"))
    blocked_cue = world.equipment_state[LOCATE_ACTIVE_KEY]["cue"]
    assert blocked_cue["found"] is False and blocked_cue["reason"] == "blocked_by_private_sanctum"

    # 2. Arcane Eye vs block_divination_sensors on adjacent loc.street (and unselected does NOT block):
    cast_private_sanctum(world, wiz, protections=("block_planar_travel",), location_id="loc.street")
    world.apply(WorldDoAction(action_id=f"spell-w5:arcane_eye:{wiz.id}"))
    assert world.equipment_state["arcane_eye"]["blocked_exits"] == []
    cast_private_sanctum(world, wiz, protections=("block_divination_sensors",), location_id="loc.street")
    world.apply(WorldDoAction(action_id=f"spell-w5:arcane_eye:{wiz.id}"))
    assert "Hollowbeck Street" in world.equipment_state["arcane_eye"]["blocked_exits"]

    # 3. Tree Stride vs block_teleportation on adjacent loc.street:
    cast_private_sanctum(world, wiz, protections=("block_teleportation",), location_id="loc.street")
    world.apply(WorldDoAction(action_id=f"spell-w5:tree_stride:{wiz.id}"))
    assert "Hollowbeck Street" in world.equipment_state["tree_stride"]["blocked_exits"]
    assert "Hollowbeck Street" not in world.equipment_state["tree_stride"]["linked_exits"]

    # 4. Secret Chest (Ethereal Plane) vs block_planar_travel on current location (loc.tavern):
    set_linked_components(
        wiz,
        ChestComponentPair(chest_id="c1", replica_id="r1", chest_gp=5000, replica_gp=50),
    )
    cast_private_sanctum(world, wiz, protections=("block_planar_travel",), location_id=world.location_id)
    with pytest.raises(ValueError, match="Private Sanctum blocks planar travel"):
        cast_secret_chest(world, wiz)

    # 5. Sound barrier on current location suppresses cross-boundary sound while unselected does not:
    assert not sanctum_blocks(world, "sound", location_id=world.location_id, crosses_boundary=True)
    cast_private_sanctum(world, wiz, protections=("sound_barrier",), location_id=world.location_id)
    assert sanctum_blocks(world, "sound", location_id=world.location_id, crosses_boundary=True)
