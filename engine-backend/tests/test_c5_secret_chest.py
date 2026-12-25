"""TKT-77: Spell Descriptions → Secret Chest, rules/SRD_CC_v5.2.pdf, p. 160; see NOTICE.

Adaptation: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
Covers:
- AC1: Linked 5,000+ GP chest & 50+ GP Tiny replica validation, nonliving <=12 cu ft contents,
  recall/dismissal preserving item identity, capacity, and exclusive possession (no duplication).
- AC2: Deterministic 60-day cumulative 5%/day loss check, spell ending, replica destruction,
  recast stranding, and WorldSnapshot restart/reload with zero duplication.
- AC3: Eligible Wizard selection/casting, slot cost & atomic rejection, and matrix validation.
"""
from __future__ import annotations

import pytest

from adventure.world import WorldSession
from adventure.world_spells_l4_l6.secret_chest import (
    cast_secret_chest,
    check_elapsed_day_loss,
    deposit_item_into_chest,
    destroy_replica,
    dismiss_secret_chest,
    handle_action,
    handle_world_action,
    recall_secret_chest,
    register_inventory_item,
    set_linked_components,
    utility_actions,
    withdraw_item_from_chest,
)
from game import GameSession, _hero
from game_ability_dispatch import C5_L4_L6_ABILITY_REGISTRY, DEFAULT_ABILITY_REGISTRY
from models import CastAction, CharacterDraft, WorldDoAction, WorldSnapshot
from srd.abilities import ABILITIES, get_ability
from srd.character import finalize_character
from srd.dice import ScriptedRng
from srd.spells_l4_l6.secret_chest import (
    CLASS_LIST_ENTRIES,
    ROUNDS_PER_DAY,
    SPELL_ID,
    SPELL_SPEC,
    ChestComponentPair,
    ChestItem,
    cumulative_loss_chance_percent,
)


def _wizard_world():
    record = finalize_character(
        CharacterDraft(
            name="Morden",
            species_id="human",
            background_id="sage",
            class_id="wizard",
        )
    )
    world = WorldSession(party=[record])
    wiz = world._resource_units()[record.id]
    wiz.class_level = 7
    wiz.spell_slots_4 = 2
    wiz.spell_slots_4_max = 2
    wiz.granted_abilities.append(SPELL_ID)
    return record, world, wiz


def _valid_pair(chest_id: str = "chest-1", replica_id: str = "rep-1") -> ChestComponentPair:
    return ChestComponentPair(
        chest_id=chest_id,
        chest_gp=5000,
        replica_id=replica_id,
        replica_gp=50,
        linked=True,
        replica_intact=True,
    )


def test_auto_discovery_spec_and_matrix_structure() -> None:
    from srd.spell_matrix import load_facts, load_rows, validate_structure

    assert SPELL_SPEC.id == "secret_chest"
    assert SPELL_SPEC.level == 4
    assert SPELL_SPEC.school == "conjuration"
    assert SPELL_SPEC.srd_page == 160
    assert SPELL_SPEC.material_cost_gp == 5050
    assert SPELL_SPEC.material_consumed is False
    assert CLASS_LIST_ENTRIES[SPELL_ID]["classes"] == ["wizard"]
    assert SPELL_ID in ABILITIES
    assert cumulative_loss_chance_percent(60) == 0
    assert cumulative_loss_chance_percent(61) == 5
    assert cumulative_loss_chance_percent(62) == 10
    assert cumulative_loss_chance_percent(80) == 100
    assert validate_structure(load_facts(), load_rows()) == []


def test_linked_components_and_contents_validation_are_atomic() -> None:
    _, world, wiz = _wizard_world()
    register_inventory_item(wiz, ChestItem("frog-1", "Live Frog", 0.5, living=True))
    register_inventory_item(wiz, ChestItem("boulder-1", "Heavy Statue", 13.0, living=False))

    # Missing components, cheap chest, cheap replica, unlinked pair, destroyed replica -> all reject atomically
    for bad_pair, msg in (
        (ChestComponentPair("c", 4999, "r", 50, True, True), "5,000"),
        (ChestComponentPair("c", 5000, "r", 49, True, True), "50"),
        (ChestComponentPair("c", 5000, "r", 50, False, True), "linked"),
        (ChestComponentPair("c", 5000, "r", 50, True, False), "destroyed"),
    ):
        with pytest.raises(ValueError, match=msg):
            cast_secret_chest(world, wiz, components=bad_pair)
        assert wiz.spell_slots_4 == 2

    # Living creature rejected atomically
    with pytest.raises(ValueError, match="living"):
        cast_secret_chest(world, wiz, item_ids=["frog-1"], components=_valid_pair())
    assert wiz.spell_slots_4 == 2
    assert "frog-1" in wiz.spell_modifiers["secret_chest_inventory"]

    # Exceeding 12 cu ft rejected atomically
    with pytest.raises(ValueError, match="capacity"):
        cast_secret_chest(world, wiz, item_ids=["boulder-1"], components=_valid_pair())
    assert wiz.spell_slots_4 == 2
    assert "boulder-1" in wiz.spell_modifiers["secret_chest_inventory"]


def test_hide_recall_dismiss_and_exclusive_item_possession_across_reload() -> None:
    record, world, wiz = _wizard_world()
    register_inventory_item(wiz, ChestItem("tome-1", "Arcane Tome", 4.0))
    register_inventory_item(wiz, ChestItem("gold-1", "Bullion Crate", 6.0))
    register_inventory_item(wiz, ChestItem("extra-1", "Heavy Anvil", 5.0))

    # Cast hides chest (10/12 cu ft) and removes items from carried inventory (exclusive possession!)
    state = cast_secret_chest(world, wiz, item_ids=["tome-1", "gold-1"], components=_valid_pair())
    assert wiz.spell_slots_4 == 1
    assert state["state"] == "ethereal"
    assert state["volume_cubic_feet"] == 10.0
    assert "tome-1" not in wiz.spell_modifiers["secret_chest_inventory"]
    assert "gold-1" not in wiz.spell_modifiers["secret_chest_inventory"]

    # Cannot duplicate an already-stored item back into inventory
    with pytest.raises(ValueError, match="exclusively inside"):
        register_inventory_item(wiz, ChestItem("tome-1", "Arcane Tome", 4.0))

    # Reload WorldSnapshot while hidden on Ethereal Plane -> zero duplication!
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    rwiz = restored._resource_units()[record.id]
    assert rwiz.spell_modifiers[SPELL_ID]["state"] == "ethereal"
    assert [i["item_id"] for i in rwiz.spell_modifiers[SPELL_ID]["items"]] == ["tome-1", "gold-1"]
    assert "tome-1" not in rwiz.spell_modifiers["secret_chest_inventory"]

    # Recall via Magic action (0 slots) -> withdraw tome-1, attempt over-capacity deposit, dismiss
    recall_secret_chest(restored, rwiz)
    assert rwiz.spell_slots_4 == 1
    assert rwiz.spell_modifiers[SPELL_ID]["state"] == "recalled"
    with pytest.raises(ValueError, match="capacity"):
        deposit_item_into_chest(rwiz, "extra-1")  # 10 + 5 = 15 > 12 cu ft
    withdraw_item_from_chest(rwiz, "tome-1")
    assert "tome-1" in rwiz.spell_modifiers["secret_chest_inventory"]
    assert [i["item_id"] for i in rwiz.spell_modifiers[SPELL_ID]["items"]] == ["gold-1"]
    deposit_item_into_chest(rwiz, "extra-1")  # 6 + 5 = 11 <= 12 cu ft
    assert [i["item_id"] for i in rwiz.spell_modifiers[SPELL_ID]["items"]] == ["gold-1", "extra-1"]
    dismiss_secret_chest(restored, rwiz)
    assert rwiz.spell_modifiers[SPELL_ID]["state"] == "ethereal"


def test_60_day_cumulative_loss_probability_deterministic_and_stranding() -> None:
    _, world, wiz = _wizard_world()
    register_inventory_item(wiz, ChestItem("relic-1", "Silver Crown", 1.0))
    cast_secret_chest(world, wiz, item_ids=["relic-1"], components=_valid_pair())

    # Days 1..60: 0% chance -> never lost even with roll=1
    world.elapsed_rounds += 60 * ROUNDS_PER_DAY
    assert check_elapsed_day_loss(world, wiz, rng=ScriptedRng([1])) is False
    assert wiz.spell_modifiers[SPELL_ID]["active"] is True

    # Day 61 (5% chance): roll=6 survives; Day 62 (10% chance): roll=10 ends spell & strands chest!
    world.elapsed_rounds += 2 * ROUNDS_PER_DAY
    assert check_elapsed_day_loss(world, wiz, rng=ScriptedRng([6, 10])) is True
    assert wiz.spell_modifiers[SPELL_ID]["active"] is False
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "stranded_ethereal"
    assert wiz.spell_modifiers[SPELL_ID]["end_reason"] == "day_62_ethereal_loss"
    # Stranded item is NOT duplicated back into inventory, and recall is rejected
    assert "relic-1" not in wiz.spell_modifiers["secret_chest_inventory"]
    with pytest.raises(ValueError, match="No active Secret Chest"):
        recall_secret_chest(world, wiz)


def test_replica_destruction_and_recast_ending_without_duplication() -> None:
    _, world, wiz = _wizard_world()
    register_inventory_item(wiz, ChestItem("gem-1", "Ruby", 0.5))
    cast_secret_chest(world, wiz, item_ids=["gem-1"], components=_valid_pair("chest-A", "rep-A"))

    # Destroying Tiny replica while chest is on Ethereal Plane strands it
    destroy_replica(world, wiz)
    assert wiz.spell_modifiers[SPELL_ID]["active"] is False
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "stranded_ethereal"
    assert wiz.spell_modifiers[SPELL_ID]["replica_intact"] is False
    assert "gem-1" not in wiz.spell_modifiers["secret_chest_inventory"]

    # Recasting with a new linked pair while a chest is hidden strands the prior chest
    register_inventory_item(wiz, ChestItem("gem-2", "Sapphire", 0.5))
    cast_secret_chest(world, wiz, item_ids=["gem-2"], components=_valid_pair("chest-B", "rep-B"))
    wiz.spell_slots_4 = 1
    cast_secret_chest(world, wiz, item_ids=[], components=_valid_pair("chest-C", "rep-C"))
    stranded = wiz.spell_modifiers["secret_chest_stranded"]
    assert len(stranded) == 1 and stranded[0]["chest_id"] == "chest-B"
    assert [i["item_id"] for i in stranded[0]["items"]] == ["gem-2"]
    assert "gem-2" not in wiz.spell_modifiers["secret_chest_inventory"]


def test_world_utility_actions_and_slot_rejection() -> None:
    _, world, wiz = _wizard_world()
    set_linked_components(wiz, _valid_pair())
    actions = utility_actions(world, {wiz.id: wiz})
    assert any(a.id == f"spell-w5:{SPELL_ID}:{wiz.id}" and a.enabled for a in actions)

    # Cast via world loader handler, then recall & dismiss via handle_world_action
    assert handle_action(world, f"spell-w5:{SPELL_ID}:{wiz.id}", spell_id=SPELL_ID, caster=wiz, target=None, units={wiz.id: wiz}) is True
    assert handle_world_action(world, f"secret-chest:recall:{wiz.id}") is True
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "recalled"
    assert handle_world_action(world, f"secret-chest:dismiss:{wiz.id}") is True
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "ethereal"

    # Without L4+ slots, casting rejects cleanly
    wiz.spell_slots_4 = 0
    with pytest.raises(ValueError, match="no level 4\\+ spell slot"):
        cast_secret_chest(world, wiz)


def test_world_do_action_end_to_end_acquire_cast_recall_inventory_reload_and_verbs() -> None:
    """Real WorldSession.apply(WorldDoAction) flow: acquire components -> cast -> recall -> deposit/withdraw world.inventory -> dismiss -> reload -> end."""
    record, world, wiz = _wizard_world()
    world.inventory["silver_chalice"] = 2
    world.inventory["iron_key"] = 1

    # Every emitted Secret Chest action uses verb="utility_spell" so WorldHUD renders it in the Spells drawer.
    initial_rows = [r for r in world._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert initial_rows and all(r.verb == "utility_spell" for r in initial_rows)
    acq_row = next(r for r in initial_rows if r.id == f"spell-w5:{SPELL_ID}:{wiz.id}:acquire_components")
    cast_row = next(r for r in initial_rows if r.id == f"spell-w5:{SPELL_ID}:{wiz.id}")
    assert not acq_row.enabled  # Not enough currency yet
    assert not cast_row.enabled  # Linked components not yet acquired

    # Insufficient funds acquisition fails cleanly with zero currency spend
    world.currency = 100
    with pytest.raises(ValueError, match="Action is not available|5050|5,050|Requires"):
        world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:acquire_components"))
    assert world.currency == 100

    # Fund party and acquire linked chest + Tiny replica via WorldDoAction (5,050 GP)
    world.currency = 60000  # Sufficient in both GP and SP-scaled adventures
    currency_before = world.currency
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:acquire_components"))
    assert world.currency < currency_before
    assert "secret_chest_components" in wiz.spell_modifiers

    # Cast via real WorldDoAction -> spends 1 L4 slot, hides chest on Ethereal Plane
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}"))
    assert wiz.spell_slots_4 == 1
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "ethereal"

    # Recall via real WorldDoAction -> 0 slots spent, records real WorldSession.location_id
    ethereal_rows = [r for r in world._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert ethereal_rows and all(r.verb == "utility_spell" for r in ethereal_rows)
    assert any(r.id == f"spell-w5:{SPELL_ID}:{wiz.id}:recall" and r.enabled for r in ethereal_rows)
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:recall"))
    assert wiz.spell_slots_4 == 1
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "recalled"
    assert wiz.spell_modifiers[SPELL_ID]["location"] == world.location_id

    # Recalled utility actions expose deposit & dismiss, all with verb="utility_spell"
    recalled_rows = [r for r in world._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert recalled_rows and all(r.verb == "utility_spell" for r in recalled_rows)
    assert any(r.id == f"spell-w5:{SPELL_ID}:{wiz.id}:deposit:silver_chalice" and r.enabled for r in recalled_rows)
    assert any(r.id == f"spell-w5:{SPELL_ID}:{wiz.id}:deposit:iron_key" and r.enabled for r in recalled_rows)

    # Deposit real world.inventory items -> exclusive possession (decremented/removed from world.inventory)
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:deposit:silver_chalice"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:deposit:iron_key"))
    assert world.inventory.get("silver_chalice") == 1
    assert "iron_key" not in world.inventory
    stored_world_ids = [item["world_item_id"] for item in wiz.spell_modifiers[SPELL_ID]["items"]]
    assert stored_world_ids == ["silver_chalice", "iron_key"]

    # Dismiss chest back to Ethereal Plane via WorldDoAction
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wiz.id}:dismiss"))
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "ethereal"

    # Snapshot + reload preserves exclusive possession in both world.inventory and chest
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[world.party_slots[0].record], snapshot=snap)
    rwiz = restored._resource_units()[record.id]
    assert restored.inventory.get("silver_chalice") == 1
    assert "iron_key" not in restored.inventory
    assert [item["world_item_id"] for item in rwiz.spell_modifiers[SPELL_ID]["items"]] == ["silver_chalice", "iron_key"]
    iron_row_id = next(item["item_id"] for item in rwiz.spell_modifiers[SPELL_ID]["items"] if item["world_item_id"] == "iron_key")

    # Recall and withdraw iron_key back into real restored.inventory via WorldDoAction
    restored.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{rwiz.id}:recall"))
    withdraw_rows = [r for r in restored._w5_l4_l6_utility_actions() if r.id.startswith(f"spell-w5:{SPELL_ID}:")]
    assert withdraw_rows and all(r.verb == "utility_spell" for r in withdraw_rows)
    assert any(r.id == f"spell-w5:{SPELL_ID}:{rwiz.id}:withdraw:{iron_row_id}" and r.enabled for r in withdraw_rows)
    restored.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{rwiz.id}:withdraw:{iron_row_id}"))
    assert restored.inventory.get("iron_key") == 1
    assert [item["world_item_id"] for item in rwiz.spell_modifiers[SPELL_ID]["items"]] == ["silver_chalice"]

    # End spell cleanly via WorldDoAction (chest was recalled -> ended_material)
    restored.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{rwiz.id}:end"))
    assert rwiz.spell_modifiers[SPELL_ID]["active"] is False
    assert rwiz.spell_modifiers[SPELL_ID]["state"] == "ended_material"
    assert rwiz.spell_modifiers[SPELL_ID]["end_reason"] == "voluntary_end"


def test_combat_registry_parity_action_cast_recall_dismiss_and_component_gate() -> None:
    """TKT-147: Secret Chest is a 1-Action combat spell requiring linked components, with Recall & Dismiss follow-ups."""
    from models import ArmAction, SettleCombatAction, Vec2, Vec3
    from srd.spells_l4_l6.secret_chest import DISMISS_ACTION_ID, RECALL_ACTION_ID

    ability = get_ability(SPELL_ID)
    entry = DEFAULT_ABILITY_REGISTRY.lookup(ability, phase="mixin")
    sub_entry = C5_L4_L6_ABILITY_REGISTRY.lookup(ability, phase="mixin")
    assert entry is not None and not entry.is_batch
    assert entry.name == "c5_l4_l6:secret_chest"
    assert entry.group == "c5_l4_l6"
    assert sub_entry is not None and sub_entry.name == entry.name
    assert ability.disabled_reason is None

    session = GameSession()
    wiz = _hero("wiz-1", "Morden", "elf_mage", (2, 2), "E")
    wiz.class_kit = "wizard"
    wiz.class_level = 7
    wiz.spell_slots_4 = 2
    wiz.spell_slots_4_max = 2
    wiz.granted_abilities.append(SPELL_ID)
    gob = _hero("gob-1", "Goblin", "goblin_spear", (5, 2), "W")
    gob.controller = "ai"
    session.units = {wiz.id: wiz, gob.id: gob}
    session.initiative_order = [wiz.id, gob.id]
    session.initiative_counts = {wiz.id: 20, gob.id: 10}
    session.initiative_rolls = {wiz.id: [20], gob.id: [10]}
    session.turn_index = 0
    session.active_unit_id = wiz.id
    session.selected_unit_id = wiz.id
    session.deployment_pending = False
    session.show_deployment_zone = False

    # 1. Without linked 5,000 GP chest + 50 GP Tiny replica, combat refuses before spending Action or slot.
    row = next(a for a in session.to_state().combat_actions if a.id == SPELL_ID)
    assert not row.enabled and "5,000" in (row.reason or "")
    with pytest.raises(ValueError, match="5,000"):
        session.apply(CastAction(unit_id=wiz.id, ability_id=SPELL_ID, slot_level=4, confirm=True))
    assert wiz.spell_slots_4 == 2
    assert wiz.action_available is True

    # 2. With linked components, 1-Action Secret Chest casts cleanly and exposes Recall Secret Chest follow-up.
    set_linked_components(wiz, _valid_pair())
    row = next(a for a in session.to_state().combat_actions if a.id == SPELL_ID)
    assert row.enabled
    state = session.apply(CastAction(unit_id=wiz.id, ability_id=SPELL_ID, slot_level=4, confirm=True))
    if state.playback is not None:
        state = session.apply(SettleCombatAction())
    assert wiz.spell_slots_4 == 1
    assert wiz.action_available is False
    assert wiz.spell_modifiers[SPELL_ID]["active"] is True
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "ethereal"

    # 3. Next turn: Recall Secret Chest (Magic action, 0 slots) arms adjacent unoccupied ground tiles and recalls cleanly.
    wiz.action_available = True
    recall_row = next(a for a in session.to_state().combat_actions if a.id == RECALL_ACTION_ID)
    assert recall_row.enabled
    state = session.apply(ArmAction(unit_id=wiz.id, action_id=RECALL_ACTION_ID))
    assert state.area_aim_tiles
    aim = state.area_aim_tiles[0]
    assert max(abs(aim.x - wiz.position.x), abs(aim.y - wiz.position.y)) == 1
    state = session.apply(CastAction(unit_id=wiz.id, ability_id=RECALL_ACTION_ID, target=aim, confirm=True))
    if state.playback is not None:
        state = session.apply(SettleCombatAction())
    assert wiz.spell_slots_4 == 1  # 0 slots spent!
    assert wiz.action_available is False
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "recalled"
    assert wiz.spell_modifiers[SPELL_ID]["arena_spot"] == [aim.x, aim.y]

    # 4. Next turn: moving >5 ft away disables Dismiss Secret Chest; staying within 5 ft lets Dismiss return it.
    wiz.action_available = True
    saved_pos = wiz.position.model_copy()
    wiz.position = Vec3(x=aim.x + 3, y=aim.y + 3, z=0)
    far_row = next(a for a in session.to_state().combat_actions if a.id == DISMISS_ACTION_ID)
    assert not far_row.enabled and "5 feet" in (far_row.reason or "")
    wiz.position = saved_pos
    dismiss_row = next(a for a in session.to_state().combat_actions if a.id == DISMISS_ACTION_ID)
    assert dismiss_row.enabled
    state = session.apply(CastAction(unit_id=wiz.id, ability_id=DISMISS_ACTION_ID))
    if state.playback is not None:
        state = session.apply(SettleCombatAction())
    assert wiz.spell_slots_4 == 1  # 0 slots spent!
    assert wiz.action_available is False
    assert wiz.spell_modifiers[SPELL_ID]["state"] == "ethereal"
    assert "arena_spot" not in wiz.spell_modifiers[SPELL_ID]

    # 5. Reject recalling onto occupied or out-of-range tiles without spending Action.
    wiz.action_available = True
    with pytest.raises(ValueError, match="Choose a point in range"):
        session.apply(CastAction(unit_id=wiz.id, ability_id=RECALL_ACTION_ID, target=Vec2(x=gob.position.x, y=gob.position.y), confirm=True))
    assert wiz.action_available is True
