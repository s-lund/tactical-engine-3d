"""Guards and Wards (Level 6 Abjuration, Bard/Wizard) — SRD 5.2 verification tests (TKT-103).

Source: Spell Descriptions → Guards and Wards, rules/SRD_CC_v5.2.pdf, pp. 137–138;
Longer Casting Times, p. 105. See NOTICE.
Adaptation contract: docs/c5-l4-l6-spell-adaptations.md (A1 + A4).
"""
from __future__ import annotations

import random
from typing import Any

import pytest

from adventure.resources import advance_level
from adventure.world import WorldSession
from adventure.world_spells_l4_l6.guards_and_wards import (
    add_silver_rod,
    carry_guards_and_wards_to_combat,
    cast_guards_and_wards_in_world,
    destroy_stairs_webs_in_world,
    dispel_guards_and_wards_in_world,
    disperse_stinking_cloud_in_world,
    handle_action,
    site_ward_status,
    speak_password_in_world,
    tick_effects,
    utility_actions,
)
from game import GameSession
from game_ability_dispatch import DEFAULT_ABILITY_REGISTRY
from game_spells_l4_l6.guards_and_wards import (
    corridor_obscured_tiles,
    destroy_stair_webs,
    dispel_guards_and_wards_layer,
    disperse_stinking_cloud,
    evaluate_extra_effect_on_entry,
    is_door_illusory,
    is_door_locked,
    is_stair_webbed,
    resolve_corridor_intersection,
    speak_password_in_combat,
    tick_combat_regrowth,
)
from models import (
    CastAction,
    CharacterDraft,
    Unit,
    Vec2,
    Vec3,
    WorldDoAction,
    WorldSnapshot,
)
from srd.abilities import ABILITIES
from srd.c5_l4_l6_spells import L4_L6_EXPLORATION_SPELLS, L4_L6_SPELLS
from srd.character import finalize_character
from srd.spell_matrix import load_facts, load_rows, validate_structure
from srd.spells_l4_l6.guards_and_wards import (
    CAST_DURATION_ROUNDS,
    CLASS_LIST_ENTRIES,
    PERMANENCE_DAYS,
    REGROW_ROUNDS,
    SPELL_ID,
    SPELL_SPEC,
    WARD_DURATION_ROUNDS,
)


class _SeqRng(random.Random):
    """Deterministic RNG returning a fixed sequence of integer rolls."""

    def __init__(self, seq: list[int]) -> None:
        super().__init__(0)
        self._seq = list(seq)

    def randint(self, a: int, b: int) -> int:
        if self._seq:
            val = self._seq.pop(0)
            return max(a, min(b, val))
        return a


def _wizard_world(level: int = 11) -> tuple[WorldSession, Unit, Any]:
    record = finalize_character(
        CharacterDraft(
            name="Elara",
            species_id="human",
            background_id="sage",
            class_id="wizard",
        )
    )
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    unit.subclass = "evoker"
    advance_level(unit, level)
    unit.spell_slots_6 = max(2, int(unit.spell_slots_6 or 0))
    unit.spell_slots_6_max = max(2, int(unit.spell_slots_6_max or 0))
    if SPELL_ID not in unit.granted_abilities:
        unit.granted_abilities = [*unit.granted_abilities, SPELL_ID]
    return world, unit, record


def _bare_combat(units: list[Unit], *, rolls: list[int] | None = None) -> GameSession:
    session = GameSession.__new__(GameSession)
    session.units = {u.id: u for u in units}
    session.turn_order = [u.id for u in units]
    session.turn_index = 0
    session.round_number = 1
    session.phase = "combat"
    session.log = []
    session.rng = _SeqRng(rolls or [10, 10, 10, 10])
    session.width = 20
    session.height = 20
    session.tiles = {}
    session.blocked = set()
    session.difficult = set()
    session.water = set()
    session.hazards = {}
    session.pending_interrupt = None
    session.pending_playback = []
    session.pending_cast = None
    session.pending_attack = None
    session.last_cast = None
    return session


def test_auto_discovery_spec_combat_fail_closed_and_matrix() -> None:
    """Verify auto-discovery, Bard+Wizard access, 1-hour combat fail-closed, and matrix row."""
    assert SPELL_ID in L4_L6_SPELLS
    assert SPELL_ID in L4_L6_EXPLORATION_SPELLS
    assert SPELL_ID in ABILITIES
    assert SPELL_SPEC.level == 6
    assert SPELL_SPEC.school == "abjuration"
    assert SPELL_SPEC.casting_time == "1 hour"
    assert set(CLASS_LIST_ENTRIES[SPELL_ID]["classes"]) == {"bard", "wizard"}
    assert ABILITIES[SPELL_ID].disabled_reason

    rows = load_rows()
    assert rows[SPELL_ID]["status"] == "implemented"
    assert validate_structure(load_facts(), rows) == []

    world, wizard, _ = _wizard_world()
    combat = _bare_combat([wizard])
    entry = DEFAULT_ABILITY_REGISTRY.lookup(ABILITIES[SPELL_ID], phase="mixin")
    assert entry is not None and not entry.is_batch and entry.name == f"c5_l4_l6:{SPELL_ID}"
    with pytest.raises(ValueError, match="1-hour casting time"):
        entry.resolve(combat, wizard, ABILITIES[SPELL_ID], ())


def test_shapes_exemptions_corridors_doors_stairs_and_all_five_extra_effects() -> None:
    """AC1: Legal shapes, exemptions, corridor/door/stair effects, and all 5 extra effects."""
    world, wizard, _ = _wizard_world()
    # Missing 10 GP silver rod rejects atomically with zero spend.
    with pytest.raises(ValueError, match="silver rod"):
        cast_guards_and_wards_in_world(world, wizard)
    assert wizard.spell_slots_6 == 2
    assert world.elapsed_rounds == 0

    add_silver_rod(world, wizard, 10)

    # Illegal shapes, height > 20 ft, >10 illusory doors, or bad extra effect reject atomically.
    with pytest.raises(ValueError, match="contiguous"):
        cast_guards_and_wards_in_world(
            world, wizard, shape="squares_5ft", tiles=[(0, 0), (5, 5)]
        )
    with pytest.raises(ValueError, match="20 feet"):
        cast_guards_and_wards_in_world(world, wizard, shape="square_50", height_feet=25)
    with pytest.raises(ValueError, match="at most 10 doors"):
        cast_guards_and_wards_in_world(
            world, wizard, shape="square_50", illusory_doors=[f"d{i}" for i in range(11)]
        )
    with pytest.raises(ValueError, match="extra effect"):
        cast_guards_and_wards_in_world(world, wizard, other_effect="fireball")
    assert wizard.spell_slots_6 == 2

    # 1) Contiguous 10-ft squares shape (2 blocks -> 8 5-ft tiles = 200 sq ft)
    ward_10 = cast_guards_and_wards_in_world(
        world,
        wizard,
        shape="squares_10ft",
        tiles=[(0, 0), (1, 0)],
        other_effect="dancing_lights",
        other_effect_locations=[(0, 0), (1, 0), (2, 0), (3, 0)],
    )
    assert ward_10["floor_sq_feet"] == 200
    assert wizard.spell_slots_6 == 1
    assert wizard.spell_modifiers["guards_and_wards_focus"]["value_gp"] == 10  # NOT consumed!
    assert world.elapsed_rounds == CAST_DURATION_ROUNDS

    # 2) Contiguous 5-ft squares shape + full traversable site test
    wizard.spell_slots_6 = 6
    tiles_5ft = [(x, 5) for x in range(1, 7)]  # 6 contiguous 5-ft squares
    ward = cast_guards_and_wards_in_world(
        world,
        wizard,
        shape="squares_5ft",
        tiles=tiles_5ft,
        height_feet=20,
        corridors=[(1, 5), (2, 5)],
        doors=["north_door", "vault_door"],
        illusory_doors=["vault_door"],
        stairs=[(3, 5)],
        other_effect="stinking_cloud",
        other_effect_locations=[(4, 5), (5, 5)],
        exempt_ids=["ally_1"],
        password="open sesame",
    )
    assert ward["active"] is True

    # Carry into combat to exercise every layer + exemptions + password range
    ally = Unit(id="ally_1", name="Ally", kind="goblin_spear", controller="player", position=Vec3(x=1, y=5, z=0), facing="E")
    intruder = Unit(id="bad_1", name="Intruder", kind="goblin_spear", controller="ai", position=Vec3(x=1, y=5, z=0), facing="E")
    speaker = Unit(id="bad_2", name="Speaker", kind="goblin_spear", controller="ai", position=Vec3(x=10, y=10, z=0), facing="E")

    # RNG: 1 triggers 50% corridor misdirection; 2 fails CON save vs DC 15
    combat = _bare_combat([wizard, ally, intruder, speaker], rolls=[1, 2, 2, 2])
    carry_guards_and_wards_to_combat(world, combat, wizard)

    # Corridors: Heavily Obscured + 50% opposite direction for intruder, NOT for caster or exempt ally
    assert (1, 5) in corridor_obscured_tiles(combat)
    assert resolve_corridor_intersection(combat, wizard, "E") == "E"
    assert resolve_corridor_intersection(combat, ally, "E") == "E"
    assert resolve_corridor_intersection(combat, intruder, "E") == "W"

    # Password spoken >5 ft away fails; spoken within 5 ft (x=0, y=5 adjacent to (1,5)) grants immunity!
    assert speak_password_in_combat(combat, speaker, "open sesame") is False
    speaker.position = Vec3(x=0, y=5, z=0)
    assert speak_password_in_combat(combat, speaker, "open sesame") is True
    assert is_door_locked(combat, "north_door", intruder) is True
    assert is_door_illusory(combat, "vault_door", intruder) is True
    assert is_door_locked(combat, "north_door", ally) is False
    assert is_door_locked(combat, "north_door", speaker) is False

    # Stairs: webbed, destroyed -> clears, regrows after 10 min (100 rounds)
    assert is_stair_webbed(combat, 3, 5) is True
    assert destroy_stair_webs(combat, current_round=10) is True
    assert is_stair_webbed(combat, 3, 5) is False
    assert tick_combat_regrowth(combat, current_round=109) == []
    assert tick_combat_regrowth(combat, current_round=110) == ["stairs"]
    assert is_stair_webbed(combat, 3, 5) is True

    # Extra effect #1: Stinking Cloud (save fail -> Poisoned, dispersal & 10-min return)
    res_sc = evaluate_extra_effect_on_entry(combat, intruder, x=4, y=5)
    assert res_sc["triggered"] is True and res_sc["effect"] == "stinking_cloud" and res_sc["save_failed"] is True
    assert "poisoned" in intruder.timed_conditions
    assert disperse_stinking_cloud(combat, current_round=20) is True
    assert evaluate_extra_effect_on_entry(combat, intruder, x=4, y=5)["reason"] == "dispersed"
    assert tick_combat_regrowth(combat, current_round=120) == ["stinking_cloud"]
    assert evaluate_extra_effect_on_entry(combat, intruder, x=4, y=5)["triggered"] is True
    assert evaluate_extra_effect_on_entry(combat, speaker, x=4, y=5)["reason"] == "exempt"

    # Exercise the remaining 4 selectable extra effects on the traversable site
    for eff, locs, expected_key in (
        ("dancing_lights", [(1, 5), (2, 5)], "illuminated"),
        ("magic_mouth", [(1, 5)], "message"),
        ("gust_of_wind", [(1, 5)], "pushed_feet"),
        ("suggestion", [(1, 5)], "save_failed"),
    ):
        cast_guards_and_wards_in_world(
            world,
            wizard,
            shape="square_50",
            other_effect=eff,
            other_effect_locations=locs,
        )
        c2 = _bare_combat([wizard, intruder], rolls=[2, 2])
        carry_guards_and_wards_to_combat(world, c2, wizard)
        ev = evaluate_extra_effect_on_entry(c2, intruder, x=1, y=5)
        assert ev["triggered"] is True and ev["effect"] == eff and expected_key in ev


def test_individual_dispel_regrowth_permanence_and_reload_reentry() -> None:
    """AC2: Dispel Magic rules, 24h duration, 365-day permanence, save/reload/re-enter agreement."""
    world, wizard, record = _wizard_world()
    add_silver_rod(world, wizard, 10)
    cast_guards_and_wards_in_world(
        world,
        wizard,
        shape="square_50",
        corridors=[(1, 1)],
        doors=["d1"],
        illusory_doors=["d1"],
        stairs=[(2, 2)],
        other_effect="stinking_cloud",
        other_effect_locations=[(3, 3)],
        password="ward",
    )

    # Dispel Magic on Guards and Wards itself MUST fail (SRD p. 138)
    with pytest.raises(ValueError, match="no effect on Guards and Wards itself"):
        dispel_guards_and_wards_in_world(world, "guards_and_wards")

    # Destroy stair webs & disperse stinking cloud -> visible protections & hazards agree
    assert destroy_stairs_webs_in_world(world) is True
    assert disperse_stinking_cloud_in_world(world) is True
    st_mid = site_ward_status(world, unit_id="intruder")
    assert st_mid["stairs_webbed"] is False
    assert st_mid["extra_effect"] is None
    assert "stair_webs" not in st_mid["visible_protections"]
    assert "extra:stinking_cloud" not in st_mid["visible_protections"]

    # After 10 minutes (100 rounds), webs and cloud return!
    tick_effects(world, REGROW_ROUNDS)
    world.elapsed_rounds += REGROW_ROUNDS
    st_regrown = site_ward_status(world, unit_id="intruder")
    assert st_regrown["stairs_webbed"] is True
    assert st_regrown["extra_effect"] == "stinking_cloud"
    assert "stair_webs" in st_regrown["visible_protections"]
    assert "extra:stinking_cloud" in st_regrown["visible_protections"]

    # Dispel one layer ("doors") -> save via WorldSnapshot -> reload -> re-enter site
    d_res = dispel_guards_and_wards_in_world(world, "doors")
    assert d_res["dispelled"] is True and d_res["ended"] is False
    assert speak_password_in_world(world, "scout_1", "ward", distance_feet=10.0) is False
    assert speak_password_in_world(world, "scout_1", "ward", distance_feet=5.0) is True

    saved = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    reloaded = WorldSession(party=[record], snapshot=saved)
    st_intruder = site_ward_status(reloaded, unit_id="intruder")
    st_scout = site_ward_status(reloaded, unit_id="scout_1")
    assert st_intruder["active"] is True
    assert st_intruder["doors_locked"] is False
    assert "locked_doors" not in st_intruder["visible_protections"]
    assert st_intruder["corridor_fog"] is True and "corridor_fog" in st_intruder["visible_protections"]
    assert st_scout["exempt"] is True and st_scout["corridor_fog"] is False

    # Dispelling the remaining 3 layers ends Guards and Wards completely
    for layer in ("corridors", "stairs"):
        assert dispel_guards_and_wards_in_world(reloaded, layer)["ended"] is False
    final_dispel = dispel_guards_and_wards_in_world(reloaded, "other_effect")
    assert final_dispel["ended"] is True
    assert site_ward_status(reloaded)["active"] is False

    # Also verify combat layer dispel contract
    world2, wiz2, _ = _wizard_world()
    add_silver_rod(world2, wiz2, 10)
    cast_guards_and_wards_in_world(world2, wiz2, shape="square_50")
    c = _bare_combat([wiz2])
    carry_guards_and_wards_to_combat(world2, c, wiz2)
    with pytest.raises(ValueError, match="no effect on Guards and Wards itself"):
        dispel_guards_and_wards_layer(c, "all")
    for layer in ("corridors", "doors", "stairs"):
        assert dispel_guards_and_wards_layer(c, layer)["ended"] is False
    assert dispel_guards_and_wards_layer(c, "other_effect")["ended"] is True
    assert wiz2.area_effects == []

    # 24-hour expiry on non-permanent ward
    world3, wiz3, _ = _wizard_world()
    add_silver_rod(world3, wiz3, 10)
    cast_guards_and_wards_in_world(world3, wiz3, shape="square_50")
    tick_effects(world3, WARD_DURATION_ROUNDS)
    assert site_ward_status(world3)["active"] is False

    # 365 consecutive daily casts -> permanent (does NOT expire after 24h; silver rod NOT consumed)
    world4, wiz4, _ = _wizard_world()
    add_silver_rod(world4, wiz4, 10)
    cast_guards_and_wards_in_world(world4, wiz4, shape="square_50")
    ward4 = world4.equipment_state["guards_and_wards"]["wards"][world4.location_id]
    ward4["consecutive_days"] = PERMANENCE_DAYS - 1
    wiz4.spell_slots_6 = 1
    perm = cast_guards_and_wards_in_world(world4, wiz4, shape="square_50")
    assert perm["permanent"] is True and perm["expires_at_round"] is None
    assert wiz4.spell_modifiers["guards_and_wards_focus"]["value_gp"] == 10
    tick_effects(world4, WARD_DURATION_ROUNDS * 5)
    assert site_ward_status(world4)["active"] is True
    assert site_ward_status(world4)["permanent"] is True


def test_world_session_utility_actions_cancel_and_slot_rejection() -> None:
    """AC3: Normal eligible Wizard selects & casts via utility_actions/handle_action, cancels, and hits slot rejection."""
    world, wizard, _ = _wizard_world()
    add_silver_rod(world, wizard, 10)
    units = world._resource_units()

    open_id = f"spell-w5:{SPELL_ID}:{wizard.id}:open"
    cancel_id = f"spell-w5:{SPELL_ID}:{wizard.id}:cancel"
    cast_id = f"spell-w5:{SPELL_ID}:{wizard.id}:cast"
    actions0 = utility_actions(world, units)
    assert any(a.id == open_id and a.verb == "utility_spell" and a.enabled for a in actions0)

    # Open -> Cancel spends no slot and advances no time
    assert handle_action(world, open_id, spell_id=SPELL_ID, caster=wizard, target=None, units=units) is True
    actions_open = utility_actions(world, units)
    assert any(a.id == cancel_id for a in actions_open)
    assert any(a.id == cast_id and a.enabled for a in actions_open)
    assert handle_action(world, cancel_id, spell_id=SPELL_ID, caster=wizard, target=None, units=units) is True
    assert wizard.spell_slots_6 == 2
    assert world.elapsed_rounds == 0

    # Open -> Confirm casts Guards and Wards
    assert handle_action(world, open_id, spell_id=SPELL_ID, caster=wizard, target=None, units=units) is True
    assert handle_action(world, cast_id, spell_id=SPELL_ID, caster=wizard, target=None, units=units) is True
    assert wizard.spell_slots_6 == 1
    assert world.elapsed_rounds == CAST_DURATION_ROUNDS
    assert site_ward_status(world)["active"] is True

    # Out of level 6+ slots -> disabled in UI & rejected atomically
    wizard.spell_slots_6 = 0
    actions_oos = utility_actions(world, units)
    assert any(a.id == open_id and not a.enabled for a in actions_oos)
    with pytest.raises(ValueError, match="no level 6\\+ spell slot"):
        handle_action(world, open_id, spell_id=SPELL_ID, caster=wizard, target=None, units=units)


def test_live_world_session_prepared_wizard_bard_gp_focus_extra_effects_elapse_and_start_combat(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """TKT-103 r3: Normal prepared L11 Wizard/Bard, GP focus & acquire_focus, 5 extra effects, _elapse, real DC, and _start_combat carryover."""
    from models import SpellSelection
    from srd.abilities import unit_spell_save_dc
    from srd.spells_l4_l6.guards_and_wards import EXTRA_EFFECT_LIMITS

    # 1. Normal L11 Wizard & L11 Bard with canonical spell_selection.prepared (NOT granted_abilities).
    wiz_rec = finalize_character(
        CharacterDraft(
            name="Morden",
            species_id="human",
            background_id="sage",
            class_id="wizard",
        )
    )
    bard_rec = finalize_character(
        CharacterDraft(
            name="Lyra",
            species_id="human",
            background_id="sage",
            class_id="bard",
        )
    )
    world = WorldSession(party=[wiz_rec, bard_rec])
    units = world._resource_units()
    wizard = units[wiz_rec.id]
    bard = units[bard_rec.id]
    wizard.subclass = "evoker"
    bard.subclass = "college_of_lore"
    for u, abil_attr in ((wizard, "intelligence"), (bard, "charisma")):
        advance_level(u, 11)
        setattr(u, abil_attr, 20)  # +5 mod, L11 prof +4 -> real spell save DC 17 (not hardcoded 15!)
        u.spell_slots_6 = max(2, int(u.spell_slots_6 or 0))
        u.spell_slots_6_max = max(2, int(u.spell_slots_6_max or 0))
        u.granted_abilities = [a for a in u.granted_abilities if a != SPELL_ID]
        u.spell_selection = SpellSelection(
            cantrips=list(u.spell_selection.cantrips) if u.spell_selection else [],
            prepared=[SPELL_ID],
            spellbook=[SPELL_ID] if u.class_kit == "wizard" else [],
        )

    wiz_open = f"spell-w5:{SPELL_ID}:{wizard.id}:open"
    bard_open = f"spell-w5:{SPELL_ID}:{bard.id}:open"
    bard_acquire = f"spell-w5:{SPELL_ID}:{bard.id}:acquire_focus"

    # 2. Poor party (<10 GP): both Wizard and Bard see Guards and Wards actions, disabled with clear reason.
    world.currency = 0
    poor_actions = {a.id: a for a in world.to_state().world.actions}
    assert wiz_open in poor_actions and poor_actions[wiz_open].enabled is False
    assert poor_actions[wiz_open].reason and "10+ GP" in poor_actions[wiz_open].reason
    assert bard_open in poor_actions and poor_actions[bard_open].enabled is False
    with pytest.raises(ValueError, match="not available|silver rod|10"):
        world.apply(WorldDoAction(action_id=wiz_open))

    # 3. Normal party with 500 GP (5,000 sp in Hollowbeck / 500 gp in Mill):
    #    - _w5_gp_afford(10, "focus") fallback immediately enables casting without test helpers!
    #    - acquire_focus also works to buy a permanent non-consumed 10 GP silver rod.
    cost_10gp, _ = world._w4_gp_cost_info(10)
    cost_500gp, _ = world._w4_gp_cost_info(500)
    world.currency = cost_500gp
    rich_actions = {a.id: a for a in world.to_state().world.actions}
    assert rich_actions[wiz_open].enabled is True and rich_actions[wiz_open].reason is None
    assert rich_actions[bard_open].enabled is True and rich_actions[bard_open].reason is None
    assert rich_actions[bard_acquire].enabled is True

    # Spy on session._elapse to prove real clock advancement ticks exploration state.
    elapse_calls: list[int] = []
    orig_elapse = world._elapse

    def _spy_elapse(rounds: int) -> None:
        elapse_calls.append(rounds)
        orig_elapse(rounds)

    monkeypatch.setattr(world, "_elapse", _spy_elapse)

    # 4. Wizard opens pending menu, sees all 5 SRD p. 138 extra effects, selects non-default 'stinking_cloud', and casts.
    world.apply(WorldDoAction(action_id=wiz_open))
    menu_actions = {a.id: a for a in world.to_state().world.actions}
    for eff in EXTRA_EFFECT_LIMITS:
        eff_id = f"spell-w5:{SPELL_ID}:{wizard.id}:effect:{eff}"
        assert eff_id in menu_actions and menu_actions[eff_id].enabled is True

    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wizard.id}:effect:stinking_cloud"))
    selected_menu = {a.id: a for a in world.to_state().world.actions}
    assert "[selected]" in selected_menu[f"spell-w5:{SPELL_ID}:{wizard.id}:effect:stinking_cloud"].label

    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{wizard.id}:cast"))
    assert CAST_DURATION_ROUNDS in elapse_calls
    assert world.elapsed_rounds == CAST_DURATION_ROUNDS
    assert world.currency == cost_500gp  # Non-consumed focus via _w5_gp_afford fallback!
    ward = world.equipment_state["guards_and_wards"]["wards"][world.location_id]
    assert ward["other_effect"] == "stinking_cloud"
    assert ward["spell_save_dc"] == unit_spell_save_dc(wizard, SPELL_ID) == 17

    # 5. Bard uses explicit acquire_focus (spends 10 GP once), then even with 0 GP remaining can cast with 'suggestion'.
    world.apply(WorldDoAction(action_id=bard_acquire))
    assert world.currency == cost_500gp - cost_10gp
    world.currency = 0
    # Move to an adjacent/second site ID so we keep the first site's ward for _start_combat below.
    enc = world.ir.encounters[0]
    world.location_id = enc.location
    world.apply(WorldDoAction(action_id=bard_open))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{bard.id}:effect:suggestion"))
    world.apply(WorldDoAction(action_id=f"spell-w5:{SPELL_ID}:{bard.id}:cast"))
    enc_ward = world.equipment_state["guards_and_wards"]["wards"][enc.location]
    assert enc_ward["caster_id"] == bard.id
    assert enc_ward["other_effect"] == "suggestion"
    assert enc_ward["spell_save_dc"] == unit_spell_save_dc(bard, SPELL_ID) == 17

    # 6. Trigger real WorldSession._start_combat(enc) -> active ward automatically carries over onto combat caster!
    world._start_combat(enc)
    assert world.mode == "combat"
    combat_bard = world.game.units[bard.id]
    carried = [a for a in combat_bard.area_effects if a.ability_id == SPELL_ID]
    assert len(carried) == 1
    assert carried[0].meta["other_effect"] == "suggestion"
    assert carried[0].meta["spell_save_dc"] == 17
    assert carried[0].meta["non_concentration"] is True
