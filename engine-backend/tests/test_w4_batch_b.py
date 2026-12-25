"""W4 Batch B — Survival, Rest, Light & Logistics (7 SRD 5.2 spells).

Canonical rules: Spell Descriptions (Continual Flame p. 119, Create or Destroy
Water p. 121, Floating Disk p. 133, Gentle Repose p. 135, Mending p. 148,
Purify Food and Drink p. 157, Rope Trick p. 159), Darkness (p. 122),
Spellcasting → Rituals (p. 104), and Wizard → Ritual Adept (p. 78),
rules/SRD_CC_v5.2.pdf; attribution in NOTICE.
"""

from __future__ import annotations

import random

import pytest

from adventure.catalog import load_adventure
from adventure.world import PartySlot, WorldSession
from combat import apply_kind_stats
from game import GameSession
from models import (
    AreaEffect,
    CastAction,
    CharacterDraft,
    CharacterRecord,
    DecideAction,
    ItemStack,
    SelectAction,
    Unit,
    Vec2,
    Vec3,
)
from srd.abilities import ABILITIES
from srd.character import finalize_character
from srd.components import COSTLY_OR_CONSUMED_M_SPELLS
from srd.hunter_devotion import light_cells
from srd.spell_access import SPELLS, eligible, recommended
from srd.w4_survival import (
    CONTINUAL_FLAME_LIT_REASON,
    CREATE_DESTROY_WATER_EMPTY_REASON,
    FLOATING_DISK_COMBAT_REASON,
    GENTLE_REPOSE_EMPTY_REASON,
    MENDING_COMBAT_REASON,
    PURIFY_FOOD_COMBAT_REASON,
    ROPE_TRICK_COMBAT_REASON,
    TEN_DAYS_ROUNDS,
    W4_BATCH_B_RITUALS,
    W4_BATCH_B_SPELLS,
    is_continual_flame_active,
    is_continual_flame_covered,
    is_continual_flame_lit,
    is_floating_disk_active,
    is_gentle_repose_active,
)
from srd.w4_utility import RITUAL_SPELLS


def _make_record(
    char_id: str,
    name: str,
    class_id: str,
    *,
    level: int = 3,
    cantrips: list[str] | None = None,
    prepared: list[str] | None = None,
    spellbook: list[str] | None = None,
    strength: int | None = None,
) -> CharacterRecord:
    draft = CharacterDraft(
        name=name,
        class_id=class_id,
        species_id="human",
        background_id="soldier",
        divine_order="thaumaturge" if class_id == "cleric" else "",
        primal_order="magician" if class_id == "druid" else "",
    )
    rec = finalize_character(draft)
    rec.id = char_id
    rec.class_level = level
    rec.spell_selection_level = level
    if strength is not None:
        rec.strength = strength
    sel = rec.spell_selection or recommended(
        class_id,
        level,
        divine_order=rec.divine_order,
        primal_order=rec.primal_order,
    )
    updates = {}
    if cantrips is not None:
        updates["cantrips"] = cantrips
    if prepared is not None:
        updates["prepared"] = prepared
    if spellbook is not None:
        updates["spellbook"] = spellbook
    if updates:
        sel = sel.model_copy(update=updates)
    rec.spell_selection = sel
    return rec


def _world_with(slug: str, records: list[CharacterRecord], *, seed: int = 17) -> WorldSession:
    ir = load_adventure(slug)
    return WorldSession(ir, rng=random.Random(seed), party=records)


def _combat_unit(
    uid: str,
    name: str,
    kind: str,
    class_kit: str,
    x: int,
    y: int,
    *,
    controller: str = "player",
    granted: list[str] | None = None,
    slot1: int = 4,
    slot2: int = 2,
    dead: bool = False,
) -> Unit:
    u = apply_kind_stats(
        Unit(
            id=uid,
            name=name,
            kind=kind,
            class_kit=class_kit,
            class_level=3,
            controller=controller,
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )
    if granted is not None:
        u.granted_abilities = list(granted)
    u.spell_slots_1 = u.spell_slots_1_max = slot1
    u.spell_slots_2 = u.spell_slots_2_max = slot2
    u.free_hands = 2
    if dead:
        u.hp = 0
        u.dead = True
    return u


def _bare_combat(units: list[Unit], *, dark: bool = False, seed: int = 7) -> GameSession:
    game = GameSession(rng=random.Random(seed))
    game.reset_arena(12, 12)
    game.arena_dark = dark
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.deployment_zone = frozenset()
    game._pending = None
    game._playback_queue = []
    for u in units:
        game.units[u.id] = u
    game.initiative_order = []
    game.active_unit_id = None
    game.active_side = "player"
    game._refresh_area_projection()
    return game


def _actions_for(game: GameSession, unit_id: str) -> dict:
    st = game.apply(SelectAction(unit_id=unit_id))
    return {a.id: a for a in st.combat_actions}


# ---------------------------------------------------------------------------
# 1. Catalog & SRD 5.2 Ritual / Component / Class Eligibility alignment
# ---------------------------------------------------------------------------


def test_batch_b_catalog_rituals_and_costly_components():
    for sid in W4_BATCH_B_SPELLS:
        assert sid in ABILITIES
        ab = ABILITIES[sid]
        assert ab.disabled_reason is None
        assert ab.icon == sid
    for sid in W4_BATCH_B_RITUALS:
        assert sid in RITUAL_SPELLS
    for non_ritual in ("mending", "create_or_destroy_water", "continual_flame", "rope_trick"):
        assert non_ritual not in RITUAL_SPELLS
    assert "continual_flame" in COSTLY_OR_CONSUMED_M_SPELLS
    assert "gentle_repose" in COSTLY_OR_CONSUMED_M_SPELLS

    # Class eligibility checks (SRD 5.2 pp. 119–159)
    assert {"bard", "cleric", "druid", "sorcerer", "wizard"} <= set(SPELLS["mending"]["classes"])
    assert "create_or_destroy_water" in eligible("cleric", 1)
    assert "create_or_destroy_water" in eligible("druid", 1)
    assert "purify_food_and_drink" in eligible("paladin", 1)
    assert "floating_disk" in eligible("wizard", 1)
    assert "continual_flame" in eligible("druid", 3)
    assert "gentle_repose" in eligible("cleric", 3)
    assert "rope_trick" in eligible("wizard", 3)


# ---------------------------------------------------------------------------
# 2. Continual Flame — Exploration (50 gp / 500 sp, Cover/Uncover, Persistence)
# ---------------------------------------------------------------------------


def test_continual_flame_currency_cover_uncover_long_rest_and_snapshot():
    cleric = _make_record("hero-cleric", "Sera", "cleric", prepared=["continual_flame"])
    world = _world_with("hollowbeck", [cleric])
    # Hollowbeck starts at 5 gp → cannot afford 50 gp ruby dust.
    state = world.to_state()
    cf_btn = next(a for a in state.world.actions if a.id == "spell-continual-flame:cast:hero-cleric")
    assert not cf_btn.enabled
    assert "50 gp" in (cf_btn.reason or "")

    # Give 60 gp → cast Continual Flame consumes 50 gp + L2 slot.
    world.currency = 60
    unit = world._resource_units()["hero-cleric"]
    l2_before = unit.spell_slots_2
    world.do("spell-continual-flame:cast:hero-cleric")
    assert world.currency == 10
    assert unit.spell_slots_2 == l2_before - 1
    assert is_continual_flame_active(unit)
    assert is_continual_flame_lit(unit)
    assert any("Continual Flame" in b for b in world._active_light_bearers())

    # Cover hides light without spending a slot or extinguishing; Uncover restores it.
    world.do("spell-continual-flame:cover:hero-cleric")
    assert is_continual_flame_active(unit)
    assert is_continual_flame_covered(unit)
    assert not is_continual_flame_lit(unit)
    assert not any("Continual Flame" in b for b in world._active_light_bearers())

    world.do("spell-continual-flame:uncover:hero-cleric")
    assert is_continual_flame_lit(unit)
    assert any("Continual Flame" in b for b in world._active_light_bearers())

    # Persists through Long Rest AND WorldSnapshot save/reload!
    rest_id = next(a.id for a in world.to_state().world.actions if "long rest" in a.label.lower())
    world.do(rest_id)
    unit_after_rest = world._resource_units()["hero-cleric"]
    assert is_continual_flame_lit(unit_after_rest)

    snap = world.snapshot()
    reloaded = _world_with("hollowbeck", [cleric])
    reloaded._restore(snap)
    assert is_continual_flame_lit(reloaded._resource_units()["hero-cleric"])

    # Drowned Mill uses Silver (1 gp = 10 sp → 500 sp required).
    mill = _world_with("drowned_mill", [cleric])
    mill.currency = 499
    btn_mill = next(a for a in mill.to_state().world.actions if a.id == "spell-continual-flame:cast:hero-cleric")
    assert not btn_mill.enabled
    assert "500 sp" in (btn_mill.reason or "")
    mill.currency = 520
    mill.do("spell-continual-flame:cast:hero-cleric")
    assert mill.currency == 20


# ---------------------------------------------------------------------------
# 3. Continual Flame & Create/Destroy Water in Combat (Light, Darkness, Fog, Fire)
# ---------------------------------------------------------------------------


def test_continual_flame_combat_darkness_dispel_and_water_rain_immunity():
    cleric = _combat_unit("c1", "Sera", "cleric", "cleric", 3, 3, granted=["continual_flame", "create_or_destroy_water"])
    wiz = _combat_unit("w1", "Eldon", "mage", "wizard", 5, 3, controller="ai", granted=["darkness"])
    torch_ally = _combat_unit("f1", "Bram", "fighter", "fighter", 4, 3, granted=[])
    torch_ally.carried_light = {"item": "torch", "bright": 4, "total": 8}

    # Well-lit arena: Continual Flame is truthfully disabled.
    lit_game = _bare_combat([cleric, wiz], dark=False)
    avail = _actions_for(lit_game, "c1")
    assert not avail["continual_flame"].enabled
    assert avail["continual_flame"].reason == CONTINUAL_FLAME_LIT_REASON

    # Dark arena: Continual Flame casts and illuminates 20/20 ft!
    game = _bare_combat([cleric, torch_ally, wiz], dark=True)
    game.apply(SelectAction(unit_id="c1"))
    game.apply(CastAction(unit_id="c1", ability_id="continual_flame", target_ids=["c1"]))
    assert is_continual_flame_lit(cleric)
    assert game.w4_continual_flame_casts == 1
    bright, dim = light_cells(game)
    assert (3, 3) in bright and (7, 3) in bright and (10, 3) in dim

    # Next turn: Create or Destroy Water (Create Rain) extinguishes Bram's mundane torch, NEVER Continual Flame!
    game._pending = None
    game._playback_queue = []
    game._spell_slot_turn.paid_casts.clear()
    cleric.action_available = True
    game.apply(SelectAction(unit_id="c1"))
    game.apply(CastAction(unit_id="c1", ability_id="create_or_destroy_water", target_ids=["c1"]))
    assert torch_ally.carried_light == {}
    assert ("f1", "snuff") in game.w4_torch_events
    assert is_continual_flame_lit(cleric)  # SRD 5.2 p. 119: cannot be quenched!

    # Darkness dispels L2 Continual Flame (SRD 5.2 p. 122).
    game._dispel_light_in_darkness({(4, 3)})
    assert not is_continual_flame_active(cleric)


def test_create_or_destroy_water_combat_fog_dispel_and_choice_and_exploration():
    druid = _combat_unit("d1", "Lyra", "cleric", "druid", 2, 2, granted=["create_or_destroy_water"])
    enemy_wiz = _combat_unit("e1", "Mage", "mage", "wizard", 6, 2, controller="ai", granted=["fog_cloud"])
    game = _bare_combat([druid, enemy_wiz], dark=False)

    # Empty arena → disabled truthfully.
    avail = _actions_for(game, "d1")
    assert not avail["create_or_destroy_water"].enabled
    assert avail["create_or_destroy_water"].reason == CREATE_DESTROY_WATER_EMPTY_REASON

    # Place a Fog Cloud within 30 ft + cube → Destroy Water disperses it and ends concentration.
    enemy_wiz.concentrating_ability = "fog_cloud"
    enemy_wiz.concentration_rounds_left = 600
    enemy_wiz.area_effects.append(
        AreaEffect(
            id="fog-1",
            ability_id="fog_cloud",
            source_id="e1",
            origin=Vec2(x=6, y=2),
            tiles=[Vec2(x=6, y=2), Vec2(x=5, y=2)],
            slot_level=1,
            rounds=600,
        )
    )
    game._refresh_area_projection()
    assert _actions_for(game, "d1")["create_or_destroy_water"].enabled
    game.apply(CastAction(unit_id="d1", ability_id="create_or_destroy_water", target_ids=["d1"]))
    assert not any(a.ability_id == "fog_cloud" for a in enemy_wiz.area_effects)
    assert not enemy_wiz.concentrating_ability

    # Next turn: when BOTH Fog Cloud and burning scenery exist, player chooses via DecideAction.
    game._pending = None
    game._playback_queue = []
    game._spell_slot_turn.paid_casts.clear()
    enemy_wiz.area_effects.append(
        AreaEffect(
            id="fog-2",
            ability_id="fog_cloud",
            source_id="e1",
            origin=Vec2(x=6, y=2),
            tiles=[Vec2(x=6, y=2)],
            slot_level=1,
            rounds=600,
        )
    )
    crate = Unit(
        id="crate-1",
        name="Burning Crate",
        kind="authored_object",
        controller="scenery",
        position=Vec3(x=4, y=2, z=0),
        object_flammable=True,
        object_burning=True,
    )
    game.units["crate-1"] = crate
    druid.action_available = True
    state = game.apply(CastAction(unit_id="d1", ability_id="create_or_destroy_water", target_ids=["d1"]))
    assert state.pending_decision is not None
    opt_ids = {o.id for o in state.pending_decision.options}
    assert {"destroy_fog", "extinguish_flames"} <= opt_ids
    game.apply(DecideAction(decision_id=state.pending_decision.id, option_id="extinguish_flames"))
    assert game.units["crate-1"].object_burning is False
    assert any(a.ability_id == "fog_cloud" for a in game.units["e1"].area_effects)

    # Exploration two-step prompt + Cancel spends nothing + Create Water containers.
    druid_rec = _make_record("hero-druid", "Lyra", "druid", prepared=["create_or_destroy_water"])
    world = _world_with("drowned_mill", [druid_rec])
    slots_before = world._resource_units()["hero-druid"].spell_slots_1
    st_prompt = world.do("spell-water:prompt:hero-druid")
    assert st_prompt.world.utility_prompt is not None
    assert len(st_prompt.world.utility_prompt.options) == 4
    world.do("spell-prompt:cancel")
    assert world.to_state().world.utility_prompt is None
    assert world._resource_units()["hero-druid"].spell_slots_1 == slots_before

    world.do("spell-water:prompt:hero-druid")
    world.do("spell-water-pick:hero-druid:create_containers")
    assert world._resource_units()["hero-druid"].spell_slots_1 == slots_before - 1
    assert world.equipment_state.get("water_gallons", 0) >= 10


# ---------------------------------------------------------------------------
# 4. Mending & Purify Food and Drink — Exploration & Combat Disabled Reasons
# ---------------------------------------------------------------------------


def test_mending_repairs_container_durability_and_broken_objects():
    wiz_rec = _make_record("hero-wiz", "Eldon", "wizard", cantrips=["mending"])
    world = _world_with("drowned_mill", [wiz_rec])

    # Combat disabled truthfully (1-minute casting time).
    wiz_u = _combat_unit("w1", "Eldon", "mage", "wizard", 2, 2, granted=["mending"])
    g = _bare_combat([wiz_u])
    avail = _actions_for(g, "w1")
    assert not avail["mending"].enabled
    assert avail["mending"].reason == MENDING_COMBAT_REASON

    # Move to Miller's Room (has container.strongbox) and damage its durability.
    world.location_id = "loc.millers_room"
    sb = world.ir.container("container.strongbox")
    world.equipment_state["durability"][sb.id] = max(1, sb.object_hp - 5)
    world.equipment_state.setdefault("broken_objects", {})["loc.millers_room"] = {"key_half": "broken brass latch"}

    st = world.do("spell-mending:cast:hero-wiz")
    assert st.world.utility_prompt is not None
    opt_ids = [o.id for o in st.world.utility_prompt.options]
    assert f"spell-mending-pick:hero-wiz:container:{sb.id}" in opt_ids
    assert "spell-mending-pick:hero-wiz:object:key_half" in opt_ids

    rounds_before = world.elapsed_rounds
    world.do(f"spell-mending-pick:hero-wiz:container:{sb.id}")
    assert world.equipment_state["durability"][sb.id] == sb.object_hp
    assert world.elapsed_rounds == rounds_before + 10

    world.do("spell-mending:cast:hero-wiz")
    world.do("spell-mending-pick:hero-wiz:object:key_half")
    assert world.equipment_state["mended_objects"].get("loc.millers_room:key_half") is True


def test_purify_food_and_drink_ritual_and_tainted_hook():
    pal_rec = _make_record("hero-pal", "Alden", "paladin", prepared=["purify_food_and_drink"])
    world = _world_with("hollowbeck", [pal_rec])
    world.equipment_state["tainted_food"] = {world.location_id: "spoiled tavern stew"}

    # Combat disabled truthfully.
    pal_u = _combat_unit("p1", "Alden", "fighter", "paladin", 2, 2, granted=["purify_food_and_drink"])
    g = _bare_combat([pal_u])
    avail = _actions_for(g, "p1")
    assert not avail["purify_food_and_drink"].enabled
    assert avail["purify_food_and_drink"].reason == PURIFY_FOOD_COMBAT_REASON

    # Ritual casts in 10 minutes without spending a slot and clears tainted_food hook.
    slots_before = world._resource_units()["hero-pal"].spell_slots_1
    rounds_before = world.elapsed_rounds
    world.do("spell-purify-food:ritual:hero-pal")
    assert world._resource_units()["hero-pal"].spell_slots_1 == slots_before
    assert world.elapsed_rounds == rounds_before + 100
    assert world.location_id not in world.equipment_state["tainted_food"]
    assert any("spoiled tavern stew" in line for line in world.log[-3:])


# ---------------------------------------------------------------------------
# 5. Floating Disk — Ritual Adept + Real +500 lb Carrying Capacity & Travel
# ---------------------------------------------------------------------------


def test_floating_disk_ritual_adept_lifts_overload_and_unblocks_travel():
    # Wizard has floating_disk ONLY in spellbook (NOT prepared!) → Ritual Adept works.
    wiz_rec = _make_record(
        "hero-wiz",
        "Eldon",
        "wizard",
        prepared=["magic_missile"],
        spellbook=["magic_missile", "floating_disk"],
        strength=8,  # 120 lb carrying capacity
    )
    # Overload Eldon with heavy loot (150 lb of rope bundles).
    wiz_rec.carried.append(ItemStack(id="rope", name="Rope", qty=30))  # 30 * 5 = 150 lb
    world = _world_with("hollowbeck", [wiz_rec])

    # Combat disabled truthfully.
    wiz_u = _combat_unit("w1", "Eldon", "mage", "wizard", 2, 2, granted=["floating_disk"])
    g = _bare_combat([wiz_u])
    avail = _actions_for(g, "w1")
    assert not avail["floating_disk"].enabled
    assert avail["floating_disk"].reason == FLOATING_DISK_COMBAT_REASON

    # Overloaded → travel is blocked before Floating Disk.
    assert world._overloaded()
    with pytest.raises(ValueError, match="carrying capacity"):
        world._travel("loc.street")

    # Ritual Adept action is offered even though floating_disk is unprepared!
    actions = {a.id: a for a in world.to_state().world.actions}
    assert "spell-floating-disk:ritual:hero-wiz" in actions
    assert "Ritual Adept" in actions["spell-floating-disk:ritual:hero-wiz"].label

    slots_before = world._resource_units()["hero-wiz"].spell_slots_1
    world.do("spell-floating-disk:ritual:hero-wiz")
    assert world._resource_units()["hero-wiz"].spell_slots_1 == slots_before
    assert is_floating_disk_active(world._resource_units()["hero-wiz"])
    assert not world._overloaded()

    # Now travel succeeds!
    world._travel("loc.street")
    assert world.location_id == "loc.street"

    # Snapshot round-trip preserves active Floating Disk.
    snap = world.snapshot()
    reloaded = _world_with("hollowbeck", [wiz_rec])
    reloaded._restore(snap)
    assert is_floating_disk_active(reloaded._resource_units()["hero-wiz"])
    assert not reloaded._overloaded()

    # Dismissing Floating Disk restores overload warning.
    world.do("spell-floating-disk:dismiss:hero-wiz")
    assert not is_floating_disk_active(world._resource_units()["hero-wiz"])
    assert world._overloaded()


# ---------------------------------------------------------------------------
# 6. Gentle Repose — Combat Touch + Exploration Ritual Adept + 2 cp + 10-Day Persistence
# ---------------------------------------------------------------------------


def test_gentle_repose_combat_and_exploration_ritual_adept_and_long_rest():
    cleric = _combat_unit("c1", "Sera", "cleric", "cleric", 3, 3, granted=["gentle_repose"])
    dead_ally = _combat_unit("f1", "Bram", "fighter", "fighter", 4, 3, dead=True)
    far_dead = _combat_unit("r1", "Lia", "elf_rogue", "rogue", 9, 9, dead=True)

    # No adjacent corpse → disabled truthfully.
    g_empty = _bare_combat([cleric, far_dead])
    avail = _actions_for(g_empty, "c1")
    assert not avail["gentle_repose"].enabled
    assert avail["gentle_repose"].reason == GENTLE_REPOSE_EMPTY_REASON

    # Adjacent dead ally → Gentle Repose preserves remains for 10 days.
    g = _bare_combat([cleric, dead_ally])
    g.apply(SelectAction(unit_id="c1"))
    g.apply(CastAction(unit_id="c1", ability_id="gentle_repose", target_ids=["c1"]))
    assert is_gentle_repose_active(dead_ally)
    eff = next(e for e in dead_ally.status_sources if e["spell"] == "gentle_repose")
    assert eff["rounds"] == TEN_DAYS_ROUNDS

    # Exploration: Wizard with gentle_repose only in spellbook (Ritual Adept).
    wiz_rec = _make_record(
        "hero-wiz",
        "Eldon",
        "wizard",
        prepared=["magic_missile"],
        spellbook=["magic_missile", "gentle_repose"],
    )
    world = _world_with("hollowbeck", [wiz_rec])
    # Tavern has no corpses → truthfully disabled.
    st_tavern = world.to_state()
    gr_btn = next(a for a in st_tavern.world.actions if a.id == "spell-gentle-repose:ritual:hero-wiz")
    assert not gr_btn.enabled
    assert "corpses" in (gr_btn.reason or "").lower()

    # Desecrated Row has disturbed graves → Ritual Adept casts cleanly and deducts 2 cp.
    world.location_id = "loc.desecrated_row"
    world.currency = 5  # 500 cp
    world.currency_remainder_cp = 0
    world.do("spell-gentle-repose:ritual:hero-wiz")
    assert world.currency == 4 and world.currency_remainder_cp == 98  # 498 cp left
    assert world.equipment_state["gentle_repose_remains"]["graves:loc.desecrated_row"] > world.elapsed_rounds

    # Persists through Long Rest (4800 rounds) and pocket change works at 0 cp (B1).
    world.location_id = "loc.crypt"
    world.currency = 0
    world.currency_remainder_cp = 0
    world.do("spell-gentle-repose:ritual:hero-wiz")
    assert "graves:loc.crypt" in world.equipment_state["gentle_repose_remains"]

    world.location_id = "loc.tavern"
    world.currency = 5
    rest_id = next(a.id for a in world.to_state().world.actions if "long rest" in a.label.lower())
    world.do(rest_id)
    assert "graves:loc.crypt" in world.equipment_state["gentle_repose_remains"]


# ---------------------------------------------------------------------------
# 7. Rope Trick — Unlocks 1-Hour Safe Short Rest in Dungeon Rooms (rest_allowed=False)
# ---------------------------------------------------------------------------


def test_rope_trick_enables_short_rest_in_dungeon_room_and_clears_on_travel():
    # Combat disabled truthfully.
    wiz_u = _combat_unit("w1", "Eldon", "mage", "wizard", 2, 2, granted=["rope_trick"])
    g = _bare_combat([wiz_u])
    avail = _actions_for(g, "w1")
    assert not avail["rope_trick"].enabled
    assert avail["rope_trick"].reason == ROPE_TRICK_COMBAT_REASON

    wiz_rec = _make_record("hero-wiz", "Eldon", "wizard", prepared=["rope_trick"])
    world = _world_with("hollowbeck", [wiz_rec])
    # Move to The Adit (loc.m1, rest_allowed=False). While encounter.adit is uncleared, Rope Trick refuses!
    world.location_id = "loc.m1"
    assert not world._location().rest_allowed
    rt_blocked = next(a for a in world.to_state().world.actions if a.id == "spell-rope-trick:cast:hero-wiz")
    assert not rt_blocked.enabled
    assert "Clear threats" in (rt_blocked.reason or "")

    # Once the room is cleared, Rope Trick unlocks "Short rest inside Rope Trick (1 hour)".
    world.cleared_encounters.add("encounter.adit")
    assert not any(a.id == "short-rest:start" for a in world.to_state().world.actions)

    # Hurt Eldon & spend a level-1 slot so we can verify Hit Point Die + Arcane Recovery!
    unit = world._resource_units()["hero-wiz"]
    unit.hp = max(1, unit.hp_max - 6)
    world.party_hp["hero-wiz"] = (unit.hp, unit.hp_max)
    unit.spell_slots_1 = max(0, unit.spell_slots_1 - 1)
    l2_before = unit.spell_slots_2

    # Cast Rope Trick → unlocks "Short rest inside Rope Trick (1 hour)".
    world.do("spell-rope-trick:cast:hero-wiz")
    assert unit.spell_slots_2 == l2_before - 1
    actions = {a.id: a for a in world.to_state().world.actions}
    assert "short-rest:start" in actions
    assert "Rope Trick" in actions["short-rest:start"].label
    assert actions["short-rest:start"].enabled

    # Taking the Short Rest advances 1 hour (600 rounds), clears the pocket, and opens HD/Arcane Recovery!
    rounds_before = world.elapsed_rounds
    world.do("short-rest:start")
    assert world.elapsed_rounds == rounds_before + 600
    assert world._w4_rope_trick_active_here() is None
    rest_actions = {a.id: a for a in world.to_state().world.actions}
    assert "short-rest:die:hero-wiz" in rest_actions
    assert any(aid.startswith("short-rest:arcane:hero-wiz:") for aid in rest_actions)
    assert "short-rest:finish" in rest_actions

    world.do("short-rest:die:hero-wiz")
    assert world._resource_units()["hero-wiz"].hp > unit.hp_max - 6
    world.do("short-rest:finish")
    assert not any(a.id == "short-rest:start" for a in world.to_state().world.actions)

    # Casting Rope Trick then traveling to another room clears the old pocket.
    unit.spell_slots_2 = 1
    world.do("spell-rope-trick:cast:hero-wiz")
    assert world._w4_rope_trick_active_here() is not None
    world._travel("loc.street")
    assert world._w4_rope_trick_active_here() is None
