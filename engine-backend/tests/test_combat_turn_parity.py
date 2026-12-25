"""R6 C4b parity and contract tests for ordered turn hooks, initiative, and encounter contexts.

Verifies:
1. `game_turn_effects.py` has zero top-level runtime imports of `game` or `game_*` mixins
   and imports cleanly in isolation and alongside `game.py`.
2. `GameSession` MRO keeps `InitiativeMixin`, `SmokingBayCombatMixin`, and `MonsterWebMixin`
   intact while delegating turn/initiative logic to `game_turn_effects.py`.
3. Every phase in `TURN_START_PHASES`, `TURN_END_PHASES`, `END_CONDITION_PHASES`, and
   `ROUND_WRAP_PHASES` executes in exact order and NEVER ticks twice when re-entered or
   when `native_phase_consumed` marks a phase already consumed.
4. Specialized underwater effects (`game_smoking_bay.py`) and monster web hooks
   (`game_monster_web.py`) route through explicit `UnderwaterEncounterContext` and
   `EncounterTurnContext` without global leaks.
5. Full C1 golden trace parity across all 8 scenarios (roll order, HP, durations, reactions,
   logs, death, aftermath, interrupted decisions, and multi-component damage).
6. Live multi-component Cold damage triggers Water Elemental Freeze once, and turn/round
   transitions tick concentration, Guiding Bolt, Whelm, and Suffocation exactly once.
"""
from __future__ import annotations

import ast
from pathlib import Path
import random
import subprocess
import sys
from types import SimpleNamespace

import pytest

from combat_trace import SCENARIOS, compare_traces, load_fixture, record_scenario
from game import GameSession, _hero
from game_initiative import InitiativeMixin
from game_monster_web import MonsterWebMixin, _WebContext
from game_smoking_bay import SmokingBayCombatMixin
from game_turn_effects import (
    END_CONDITION_PHASES,
    ROUND_WRAP_PHASES,
    TURN_END_PHASES,
    TURN_START_PHASES,
    EncounterTurnContext,
    EndTurnConditionHooks,
    InitiativeCallbacks,
    RoundWrapHooks,
    TurnEndHooks,
    TurnStartHooks,
    UnderwaterEncounterContext,
    apply_underwater_context_damage,
    apply_underwater_context_end_turn,
    apply_underwater_context_start_turn,
    attach_steeds_to_initiative,
    build_encounter_turn_context,
    roll_initiative,
    run_end_turn_conditions,
    run_round_wrap,
    run_turn_end,
    run_turn_start,
)
from models import Unit, Vec3
from srd.creatures_smoking_bay import WATER_ELEMENTAL, WHELM_META_KEY, apply_smoking_bay_block
from srd.dice import Dice
from srd.sheets import apply_sheet
from srd.underwater import set_underwater_meta


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _bare_unit(
    unit_id: str,
    *,
    name: str = "Hero",
    controller: str = "player",
    hp: int = 30,
    hp_max: int = 30,
    dex: int = 14,
    con: int = 12,
    speed_feet: int = 30,
    x: int = 2,
    y: int = 2,
) -> Unit:
    return Unit(
        id=unit_id,
        name=name,
        kind="fighter",
        controller=controller,
        position=Vec3(x=x, y=y, z=0),
        facing="N",
        hp=hp,
        hp_max=hp_max,
        armor_class=14,
        dexterity=dex,
        constitution=con,
        speed_feet=speed_feet,
        damage_dice=1,
        damage_die=8,
        damage_modifier=3,
    )


def test_zero_circular_runtime_imports_and_mro_preserved() -> None:
    tree = ast.parse((BACKEND_DIR / "game_turn_effects.py").read_text(encoding="utf-8"))
    top_level: set[str] = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            top_level.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            top_level.add(node.module)
    forbidden = {name for name in top_level if name == "game" or name.startswith("game_")}
    assert forbidden == set(), f"game_turn_effects.py unexpected top-level imports: {forbidden}"

    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import game_turn_effects, game_initiative, game_smoking_bay, game_monster_web, game; print('ok')",
        ],
        cwd=str(BACKEND_DIR),
        capture_output=True,
        text=True,
        check=True,
    )
    assert proc.stdout.strip() == "ok"

    mro = GameSession.__mro__
    assert InitiativeMixin in mro
    assert SmokingBayCombatMixin in mro
    assert MonsterWebMixin in mro


def test_turn_start_end_conditions_and_round_wrap_never_tick_twice() -> None:
    hero = _bare_unit("h1", name="Astrid", hp=25, hp_max=25)
    hero.conditions = ["vicious_mockery", "disengage", "quickened"]
    hero.guiding_bolt_source_id = "h1"
    hero.guiding_bolt_advantage_sides = 2
    hero.timed_conditions = {"disengage": 1}

    events: list[str] = []
    session = SimpleNamespace(
        rng=random.Random(17),
        units={hero.id: hero},
        active_unit_id=None,
        active_side="player",
        round_number=1,
        selected_unit_id=hero.id,
        _reachable={"x": 1},
        _death_save_callout=None,
    )
    ctx = EncounterTurnContext(
        encounter_id="enc.test",
        round_number=1,
        botanical_context=object(),
        underwater=UnderwaterEncounterContext(underwater=True, depth_feet=30),
    )

    def rec(label: str):
        def _fn(*args, **kwargs):
            events.append(label)
        return _fn

    start_hooks = TurnStartHooks(
        reset_spell_slot_turn=rec("reset_spell_slot_turn"),
        pop_attack_actions=rec("pop_attack_actions"),
        reset_aim=rec("reset_aim"),
        start_botanical_turn=rec("botanical_turn_start"),
        start_raven_turn=rec("raven_turn_start"),
        start_borders_turn=rec("borders_turn_start"),
        start_smoking_bay_turn=lambda u, uw: events.append(f"smoking_bay_start:{uw.underwater}:{uw.depth_feet}"),
        clear_per_turn_flags=rec("clear_per_turn_flags"),
        mastery_start=rec("mastery_turn_start"),
        is_phase_consumed=lambda phase, uid: False,
        barbarian_start_turn=rec("barbarian_turn_start"),
        effective_speed=lambda u: 6.0,
        measured_turn_start=rec("measured_turn_start"),
        project_measured_remaining=rec("measured_project_remaining"),
        reset_weapon_interaction=rec("reset_weapon_interaction"),
        tick_concentration=rec("tick_concentration"),
        tick_timed_conditions=rec("tick_timed_conditions"),
        status_tick=rec("status_tick_start"),
        native_death_save=lambda u, d: None,
        push_log=lambda *a, **k: events.append("log_turn_start"),
        c5_l3_turn_start=rec("c5_l3_turn_start"),
        c5_l3_rem_turn_start=rec("c5_l3_rem_turn_start"),
        c5_l4_l6_turn_start=rec("c5_l4_l6_turn_start"),
        l6_12_turn_start=rec("l6_12_turn_start"),
        warlock_tick_phantasmal_force=rec("warlock_tick_phantasmal_force"),
        species_cleanup_expired=rec("species_cleanup_expired"),
        start_fear_turn=rec("fear_turn_start"),
    )
    executed_start: set[tuple[str, str]] = set()
    ran_first = run_turn_start(session, hero, ctx, start_hooks, executed=executed_start)
    events_after_first = list(events)
    ran_second = run_turn_start(session, hero, ctx, start_hooks, executed=executed_start)

    assert tuple(ran_first) == TURN_START_PHASES
    assert ran_second == []
    assert events == events_after_first
    assert "smoking_bay_start:True:30" in events_after_first
    assert events_after_first.count("tick_concentration") == 1
    assert events_after_first.count("tick_timed_conditions") == 1
    assert events_after_first.count("status_tick_start") == 1

    # Turn end double-tick proof (including Guiding Bolt decrementing exactly once).
    end_events: list[str] = []
    end_hooks = TurnEndHooks(
        end_fear_turn=lambda u: end_events.append("fear_turn_end"),
        measured_shared_space_end=lambda u: end_events.append("measured_shared_space_end"),
        pop_attack_actions=lambda uid: end_events.append("pop_attack_actions"),
        reset_aim=lambda u: end_events.append("reset_aim"),
        restore_block_profile=lambda u: end_events.append("restore_block_profile"),
        mastery_end=lambda units, u: end_events.append("mastery_turn_end"),
        is_phase_consumed=lambda phase, uid: False,
        barbarian_end_turn=lambda u: end_events.append("barbarian_turn_end"),
        status_tick=lambda c, uid: end_events.append("status_tick_end"),
        end_turn_conditions=lambda u, c: end_events.append("end_turn_conditions"),
        end_raven_turn=lambda uid: end_events.append("raven_turn_end"),
        end_borders_turn=lambda: end_events.append("borders_turn_end"),
        end_smoking_bay_turn=lambda u, uw: end_events.append(f"smoking_bay_end:{uw.underwater}"),
        clear_selection_and_disarm=lambda: end_events.append("clear_selection_and_disarm"),
    )
    executed_end: set[tuple[str, str]] = set()
    ran_end_1 = run_turn_end(session, hero, ctx, end_hooks, executed=executed_end)
    count_after_end_1 = list(end_events)
    ran_end_2 = run_turn_end(session, hero, ctx, end_hooks, executed=executed_end)

    expected_end = tuple(p for p in TURN_END_PHASES if p != "restore_block_profile")
    assert tuple(ran_end_1) == expected_end
    assert ran_end_2 == []
    assert end_events == count_after_end_1
    assert hero.guiding_bolt_advantage_sides == 1
    assert "disengage" not in hero.conditions
    assert "smoking_bay_end:True" in count_after_end_1

    # End-turn conditions double-tick proof.
    cond_events: list[str] = []
    cond_hooks = EndTurnConditionHooks(
        is_phase_consumed=lambda phase, uid: False,
        acid_arrow_tick=lambda u, s: cond_events.append("acid_arrow"),
        wave_b_end_turn=lambda u: cond_events.append("wave_b"),
        wave_c_end_turn=lambda u: cond_events.append("wave_c"),
        c5_l3_turn_end=lambda u: cond_events.append("c5_l3"),
        c5_l3_rem_turn_end=lambda u: cond_events.append("c5_l3_rem"),
        c5_l4_l6_turn_end=lambda u: cond_events.append("c5_l4_l6"),
        l6_12_turn_end=lambda u: cond_events.append("l6_12"),
        monk_end_of_turn=lambda u: cond_events.append("monk"),
        species_cleanup_expired=lambda u: cond_events.append("species"),
    )
    hero.timed_conditions["acid_arrow"] = 1
    hero.conditions.append("acid_arrow")
    executed_cond: set[tuple[str, str]] = set()
    ran_cond_1 = run_end_turn_conditions(session, hero, ctx, cond_hooks, executed=executed_cond)
    cond_after_1 = list(cond_events)
    ran_cond_2 = run_end_turn_conditions(session, hero, ctx, cond_hooks, executed=executed_cond)

    assert tuple(ran_cond_1) == END_CONDITION_PHASES
    assert ran_cond_2 == []
    assert cond_events == cond_after_1
    assert cond_events.count("acid_arrow") == 1

    # Round wrap double-tick proof.
    wrap_events: list[str] = []
    wrap_hooks = RoundWrapHooks(
        aid_elapsed=lambda elapsed, now_round: wrap_events.append(f"aid:{elapsed}:{now_round}"),
        aid_now_round=lambda: 2,
        tick_orphan_poison_round=lambda: wrap_events.append("poison"),
        native_combat_round_wrap=lambda: wrap_events.append("native_wrap"),
    )
    executed_wrap: set[tuple[str, str]] = set()
    ran_wrap_1 = run_round_wrap(wrap_hooks, round_key="round-2", executed=executed_wrap)
    ran_wrap_2 = run_round_wrap(wrap_hooks, round_key="round-2", executed=executed_wrap)

    assert tuple(ran_wrap_1) == ROUND_WRAP_PHASES
    assert ran_wrap_2 == []
    assert wrap_events == ["aid:1:2", "poison", "native_wrap"]


def test_native_phase_consumed_prevents_double_ticking_reaction_and_barbarian() -> None:
    hero = _bare_unit("h1", name="Bjorn", hp=20, hp_max=20)
    hero.reaction_available = False
    barb_calls: list[str] = []

    session = SimpleNamespace(
        rng=random.Random(3),
        units={hero.id: hero},
        active_unit_id=None,
        active_side="player",
        round_number=1,
        selected_unit_id=None,
        _reachable={},
        _death_save_callout=None,
    )
    hooks = TurnStartHooks(
        is_phase_consumed=lambda phase, uid: phase in {"barbarian", "reaction_start"},
        barbarian_start_turn=lambda u: barb_calls.append("barb"),
        effective_speed=lambda u: 6.0,
    )
    ran = run_turn_start(session, hero, EncounterTurnContext(), hooks)
    assert "barbarian_turn_start" not in ran
    assert barb_calls == []
    assert hero.reaction_available is False


def test_underwater_encounter_context_isolated_and_live_smoking_bay_routing() -> None:
    # Pure isolated start/end/damage routing without GameSession.
    hero = _bare_unit("hero", name="Diver", hp=60, hp_max=60, speed_feet=30)
    set_underwater_meta(hero, submerged=True, breath_rounds_remaining=2, suffocation_exhaustion=0)
    we = apply_sheet(_bare_unit("we1", name="Water Elemental", controller="ai", hp=80, hp_max=80, x=3, y=2))
    apply_smoking_bay_block(we, WATER_ELEMENTAL)
    hero.spell_modifiers[WHELM_META_KEY] = {"source_id": we.id}

    logs: list[tuple[str, str]] = []
    hurts: list[tuple[str, int, str]] = []
    uw_ctx = UnderwaterEncounterContext(underwater=True, depth_feet=60, rough_water=True)

    # Non-swimmer gets half movement squares underwater (30 ft = 6 sq -> 3.0 sq).
    apply_underwater_context_start_turn(
        {hero.id: hero, we.id: we},
        hero,
        Dice(random.Random(9)),
        uw_ctx,
        hurt=lambda t, amt, d, damage_type="", source=None: hurts.append((t.id, amt, damage_type)),
        push_log=lambda kind, **kw: logs.append((kind, kw.get("text", ""))),
    )
    assert hero.movement_max == 3.0
    assert hero.movement_remaining == 3.0

    # Elemental start of turn crushes Whelmed victim once.
    apply_underwater_context_start_turn(
        {hero.id: hero, we.id: we},
        we,
        Dice(random.Random(9)),
        uw_ctx,
        hurt=lambda t, amt, d, damage_type="", source=None: hurts.append((t.id, amt, damage_type)),
        push_log=lambda kind, **kw: logs.append((kind, kw.get("text", ""))),
    )
    assert len(hurts) == 1
    assert hurts[0][0] == "hero" and hurts[0][2] == "bludgeoning"

    # When elemental dies, victim breaks free on next start of turn.
    we.dead = True
    we.hp = 0
    apply_underwater_context_start_turn(
        {hero.id: hero, we.id: we},
        hero,
        Dice(random.Random(9)),
        uw_ctx,
        hurt=lambda t, amt, d, damage_type="", source=None: hurts.append((t.id, amt, damage_type)),
        push_log=lambda kind, **kw: logs.append((kind, kw.get("text", ""))),
    )
    assert WHELM_META_KEY not in hero.spell_modifiers

    # Cold damage in multi-component payload triggers Freeze exactly once.
    we.dead = False
    we.hp = 50
    speed_before = we.speed_feet
    triggered = apply_underwater_context_damage(
        we,
        [(6, "cold"), (4, "cold"), (3, "bludgeoning")],
        uw_ctx,
        push_log=lambda kind, **kw: logs.append((kind, kw.get("text", ""))),
    )
    assert triggered is True
    assert we.speed_feet == speed_before - 20
    assert sum(1 for _, txt in logs if "Freeze (" in txt) == 1

    # End-of-turn expires Freeze and ticks Suffocation breath once.
    apply_underwater_context_end_turn(we, uw_ctx, push_log=lambda kind, **kw: logs.append((kind, kw.get("text", ""))))
    assert we.speed_feet == speed_before
    apply_underwater_context_end_turn(hero, uw_ctx, push_log=lambda kind, **kw: logs.append((kind, kw.get("text", ""))))
    assert hero.spell_modifiers["underwater"]["breath_rounds_remaining"] == 1

    # Live GameSession: explicit context override does not mutate session.underwater.
    game = GameSession(random.Random(21))
    g_hero = _bare_unit("gh1", name="Diver", x=2, y=2)
    g_hero.speed_feet = 30
    game.units = {g_hero.id: g_hero}
    assert game.underwater is False
    game._smoking_bay_start_turn(g_hero, context=UnderwaterEncounterContext(underwater=True, depth_feet=45))
    assert game.underwater is False
    assert g_hero.movement_max == 3.0

    configured = game.configure_underwater_arena(depth_feet=55, rough_water=True, pillar_blessing_active=True)
    assert configured == UnderwaterEncounterContext(
        underwater=True,
        depth_feet=55,
        rough_water=True,
        pillar_blessing_active=True,
        encounter_id=game.arena_encounter_id,
    )
    assert build_encounter_turn_context(game).underwater == configured


def test_monster_web_routes_through_explicit_encounter_context() -> None:
    game = GameSession(random.Random(5))
    with pytest.raises(ValueError, match="native_web_actual_transaction_binding_required"):
        game._native_web_context()

    fake_web = _WebContext(
        program=SimpleNamespace(id="pkg"),
        state=SimpleNamespace(monster_webs={}, web_aftermath_positions={}),
        encounter="encounter.bmb.alpha",
        elapsed=10,
        arena_round=2,
    )
    game.round_number = 5
    good_ctx = EncounterTurnContext(
        encounter_id="encounter.bmb.alpha",
        round_number=7,
        botanical_context=None,
        web_context=fake_web,
    )
    assert game._native_web_context(encounter_context=good_ctx) is fake_web
    # Explicit context round_number=7 minus arena_round=2 plus elapsed=10 -> 15
    assert game._native_web_clock(encounter_context=good_ctx) == 15

    wrong_enc_ctx = EncounterTurnContext(
        encounter_id="encounter.bmb.other",
        round_number=7,
        web_context=fake_web,
    )
    with pytest.raises(ValueError, match="native_web_actual_record_owner_required"):
        game._resolve_web_encounter_context(encounter_context=wrong_enc_ctx)


def test_initiative_grouping_ties_and_steed_attachment() -> None:
    h1 = _bare_unit("h1", name="Hero A", controller="player", dex=14)
    h2 = _bare_unit("h2", name="Hero B", controller="player", dex=14)
    g1 = _bare_unit("g1", name="Goblin 1", controller="ai", dex=14)
    g2 = _bare_unit("g2", name="Goblin 2", controller="ai", dex=14)
    steed = _bare_unit("st1", name="Steed", controller="player", dex=10)
    steed.summon_kind = "steed"
    steed.summon_owner_id = "h1"

    class _SeqRng:
        def __init__(self, vals: list[int]):
            self._vals = list(vals)

        def randint(self, a: int, b: int) -> int:
            return self._vals.pop(0)

    session = SimpleNamespace(
        rng=_SeqRng([12, 12, 12]),  # g1+g2 share 12, h1 gets 12, h2 gets 12
        units={u.id: u for u in (h1, h2, g1, g2, steed)},
        initiative_order=[],
        initiative_counts={},
        initiative_rolls={},
        initiative_ties=[],
        surprised_unit_ids=set(),
        botanical_context=None,
        selected_unit_id=None,
        _reachable={},
        _death_save_callout=None,
        _alert_actors=[],
        _advance_initiative=lambda: "advanced",
    )
    callbacks = InitiativeCallbacks(
        has_los=lambda *a, **k: True,
        occluder_cells=lambda *a, **k: set(),
        observer_can_see=lambda *a, **k: True,
        to_state=lambda: "tie_state",
    )
    result = roll_initiative(session, callbacks)
    assert result == "tie_state"
    # Identical monsters share one roll; mixed tie puts monsters before heroes.
    assert session.initiative_rolls["g1"] == session.initiative_rolls["g2"] == [12]
    assert session.initiative_order[:2] == ["g1", "g2"]
    assert session.initiative_ties == [["h1", "h2"]]

    attach_steeds_to_initiative(session)
    h1_idx = session.initiative_order.index("h1")
    assert session.initiative_order[h1_idx + 1] == "st1"
    assert session.initiative_counts["st1"] == session.initiative_counts["h1"]


def test_c1_golden_trace_parity_across_all_scenarios() -> None:
    assert len(SCENARIOS) == 8
    for spec in SCENARIOS:
        expected = load_fixture(spec.id)
        actual = record_scenario(spec.id)
        diffs = compare_traces(expected, actual)
        assert diffs == [], f"C1 trace drift in {spec.id}: {diffs[:5]}"


def test_live_multi_component_cold_damage_freezes_once() -> None:
    game = GameSession(random.Random(31))
    we = apply_sheet(
        Unit(
            id="we1",
            name="Water Elemental",
            kind="fighter",
            controller="ai",
            position=Vec3(x=4, y=2, z=0),
            facing="W",
        )
    )
    apply_smoking_bay_block(we, WATER_ELEMENTAL)
    we.kind = "ochre_jelly"
    game.units = {we.id: we}
    game.configure_underwater_arena(depth_feet=40)

    speed_before = we.speed_feet
    taken = game._hurt(
        we,
        0,
        Dice(random.Random(31)),
        components=[(5, "cold"), (5, "cold"), (4, "bludgeoning")],
    )
    assert taken > 0
    assert we.speed_feet == speed_before - 20
    freeze_logs = [e for e in game.combat_log if "Freeze (" in e.text]
    assert len(freeze_logs) == 1

    game._end_individual_turn(we)
    assert we.speed_feet == speed_before
    assert "frozen_slow" not in we.conditions
