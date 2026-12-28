"""Regional combat downed-hero recovery and SRD 5.2 victory/rest rules.

Citations:
- Playing the Game -> Damage and Healing -> Dropping to 0 Hit Points
  (Falling Unconscious, Death Saving Throws, Stabilizing a Character;
  pp. 17-18, rules/SRD_CC_v5.2.pdf).
- Rules Glossary -> Long Rest (p. 185), Prone (p. 186), Short Rest (p. 187),
  Unconscious (p. 191), rules/SRD_CC_v5.2.pdf.
- Exploration standing boundary: learnings/2026-09-30-prone-after-recovery.md.
See repo-root NOTICE.
"""
from __future__ import annotations

from pathlib import Path
import random

import pytest

from adventure import district_services as services
from adventure import district_state as ds
from adventure.campaign_store import CampaignStore
import campaign_api
import campaign_api_models as m
import campaign_arcs as ca
from campaign_arcs import (
    concede_active_arc_combat,
    execute_regional_arc_intent,
    retreat_active_arc_combat,
    settle_active_arc_combat_if_done,
    stage_and_commit_arc_combat_action,
)
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession, project
from models import (
    CharacterDraft,
    ConfirmDeploymentAction,
    DecideAction,
    DodgeAction,
    EndTurnAction,
    InitiativeOrderAction,
    MoveAction,
    SettleCombatAction,
    SettleMoveAction,
)
from srd.character import finalize_character, unit_from_character
from srd.dice import Dice
from srd.drain import reduce_hp_max
from srd.dying import mark_zero_hp, stabilize
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended

DOWNED_CONDITIONS = {"downed", "incapacitated", "prone", "unconscious"}


def _make_campaign(
    root: Path,
    *,
    level: int = 8,
    seed: int = 802,
    gp: int = 1_200,
) -> tuple[PlayerCampaignSession, CampaignStore]:
    store = CampaignStore(root)
    ir, catalog, bindings, _ = campaign_packages.package()
    specs = [
        ("hero-fighter", "Bram", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    records = {}
    units = {}
    for idx, (hid, name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = level
        rec.subclass = subclass
        rec.hp = rec.hp_max = 76 if cls_id == "fighter" else 58
        rec.xp = 34_000 if level >= 8 else 6_500
        rec.gold_gp = gp if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=hid)
            rec.spell_selection = recommended(
                cls_id,
                level=level,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = level
        records[hid] = rec
        unit = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        unit.hp = unit.hp_max = rec.hp_max
        units[hid] = unit
    party = ds.Party(records=records, units=units, currency_gp=gp, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="Downed Recovery Vanguard",
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )
    return session, store


def _send_arc(session: PlayerCampaignSession, arc: str, method: str, params: dict | None = None):
    execute_regional_arc_intent(
        session,
        arc=arc,  # type: ignore[arg-type]
        method=method,
        params=dict(params or {}),
        expected_revision=session.state.revision,
    )
    return project(session)


def _down_unit(unit, *, dead: bool = False, stable: bool = False, failures: int = 0) -> None:
    unit.hp = 0
    mark_zero_hp(unit)
    assert DOWNED_CONDITIONS <= set(unit.conditions)
    assert any(src.get("spell") == "zero_hp" for src in unit.status_sources)
    unit.death_failures = failures
    if stable:
        stabilize(unit, Dice(random.Random(7)))
    if dead:
        unit.dead = True


def _seed_stable_zero_hp(session: PlayerCampaignSession, hero_id: str, *, rounds: int) -> None:
    """Put a hero at 0 HP and Stable outside combat, as a trap or an older save can."""
    unit = session._work.state.party.units[hero_id]
    _down_unit(unit, stable=True)
    unit.recovery_rounds = rounds
    session._work.state.party.records[hero_id].hp = 0


def _assert_awake_and_standing(session: PlayerCampaignSession, hero_ids: list[str] | None = None) -> None:
    ids = hero_ids if hero_ids is not None else sorted(session.state.party.units)
    for hid in ids:
        u = session.state.party.units[hid]
        rec = session.state.party.records[hid]
        assert u.hp >= 1, f"{hid} expected hp >= 1, got {u.hp}"
        assert rec.hp == u.hp
        assert u.hp <= u.hp_max
        assert not u.dead
        assert not u.stable
        assert u.death_successes == 0
        assert u.death_failures == 0
        assert u.recovery_rounds == 0
        assert not (DOWNED_CONDITIONS & set(u.conditions)), f"{hid} still has {u.conditions}"
        assert not (DOWNED_CONDITIONS & set(u.managed_conditions)), f"{hid} still has managed {u.managed_conditions}"
        assert all(src.get("spell") != "zero_hp" for src in u.status_sources)
        assert services.eligible(session.state, hid) is True


def _castle_long_rest(session: PlayerCampaignSession) -> None:
    _send_arc(session, "hub", "return_to_castle")
    if session.state.location == "loc.bm.harbor":
        session.travel("route.bm.harbor_inn", expected_revision=session.state.revision)
    assert session.state.location == "loc.bm.inn"
    session.rest("long", expected_revision=session.state.revision)
    assert session.state.mode == "explore"
    for hid, u in session.state.party.units.items():
        assert u.hp == u.hp_max
        assert u.hp_max_reduction == 0
        assert session.state.party.records[hid].hp == u.hp_max
    _assert_awake_and_standing(session)


def _drain_combat_gates(session: PlayerCampaignSession, view):
    """Resolve playback, pending decisions, and initiative ties via real combat actions."""
    for _ in range(30):
        c = view.combat
        if c is None:
            return view, True
        if c.playback is not None:
            ack = SettleMoveAction() if c.playback.kind == "move" else SettleCombatAction()
            view, settled = stage_and_commit_arc_combat_action(
                session,
                ack,
                expected_revision=session.state.revision,
                playback_id=c.playback.id,
                playback_epoch=c.playback_epoch,
            )
            if settled:
                return view, True
            continue
        if c.pending_decision is not None:
            dec = c.pending_decision
            opt_id = next(
                (o.id for o in dec.options if o.id in {"skip", "decline", "keep", "none"}),
                dec.options[-1].id,
            )
            view, settled = stage_and_commit_arc_combat_action(
                session,
                DecideAction(decision_id=dec.id, option_id=opt_id),
                expected_revision=session.state.revision,
            )
            if settled:
                return view, True
            continue
        if c.initiative_ties:
            tie = c.initiative_ties[0]
            view, settled = stage_and_commit_arc_combat_action(
                session,
                InitiativeOrderAction(unit_ids=list(tie)),
                expected_revision=session.state.revision,
            )
            if settled:
                return view, True
            continue
        return view, False
    raise AssertionError("Combat gates did not drain within 30 steps")


def _assert_every_hero_can_act_in_next_fight(
    session: PlayerCampaignSession,
    expected_heroes: list[str] | None = None,
) -> None:
    """Confirm deployment and verify every expected hero can move and take actions on their turn."""
    ctx = session._arc_combat
    assert ctx is not None
    expected = set(expected_heroes if expected_heroes is not None else session.state.party.units)
    # Keep enemies passive while cycling initiative so a 1-HP hero gets their turn to prove playability.
    for u in ctx.game.units.values():
        if u.controller == "ai":
            u.conditions = list(set(u.conditions) | {"stunned", "incapacitated"})

    view, settled = stage_and_commit_arc_combat_action(
        session,
        ConfirmDeploymentAction(),
        expected_revision=session.state.revision,
    )
    assert not settled
    view, settled = _drain_combat_gates(session, view)
    assert not settled
    acted: set[str] = set()
    for _ in range(40):
        view, settled = _drain_combat_gates(session, view)
        assert not settled
        combat_state = view.combat
        assert combat_state is not None
        active_id = combat_state.active_unit_id
        if active_id in expected and active_id not in acted:
            hero = next(u for u in combat_state.units if u.id == active_id)
            assert not (DOWNED_CONDITIONS & set(hero.conditions)), f"{active_id} entered fight with {hero.conditions}"
            assert combat_state.reachable_tiles, f"{active_id} has no reachable tiles"
            enabled_actions = {a.id for a in combat_state.combat_actions if a.enabled}
            assert {"dash", "dodge"} <= enabled_actions, f"{active_id} missing actions: {enabled_actions}"
            # Execute a real move + Dodge action to prove the hero is fully playable.
            step = combat_state.reachable_tiles[0]
            view, settled = stage_and_commit_arc_combat_action(
                session,
                MoveAction(unit_id=active_id, target=step),
                expected_revision=session.state.revision,
            )
            assert not settled
            view, settled = _drain_combat_gates(session, view)
            assert not settled
            view, settled = stage_and_commit_arc_combat_action(
                session,
                DodgeAction(unit_id=active_id),
                expected_revision=session.state.revision,
            )
            assert not settled
            view, settled = _drain_combat_gates(session, view)
            assert not settled
            acted.add(active_id)
            if acted == expected:
                break
        view, settled = stage_and_commit_arc_combat_action(
            session,
            EndTurnAction(),
            expected_revision=session.state.revision,
        )
        assert not settled
    assert acted == expected, f"Expected all heroes to act, only verified {acted} of {expected}"


def _enter_borders_shore_scouts(session: PlayerCampaignSession) -> None:
    _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.signal_tower"})
    _send_arc(session, "borders", "start_tactical_combat", {"encounter_id": "encounter.bmb1.shore_scouts"})


def _enter_ostrobard_centaurs(session: PlayerCampaignSession) -> None:
    _send_arc(session, "hub", "enter_ostrobard", {"slice": "slice1"})
    _send_arc(session, "ostrobard", "travel_to", {"destination": "loc.bmo.centaur_range_1103"})
    _send_arc(session, "ostrobard", "start_tactical_combat", {"encounter_id": "encounter.bmo.1103_centaurs"})


# ---------------------------------------------------------------------------
# 1. Borders: Concede, Withdraw, Castle Long Rest & Acting in Next Fight
# ---------------------------------------------------------------------------


def test_borders_concede_all_down_castle_long_rest_and_act_in_next_fight(tmp_path: Path) -> None:
    session, _ = _make_campaign(tmp_path, level=5, seed=810)
    _enter_borders_shore_scouts(session)
    ctx = session._arc_combat
    assert ctx is not None

    # Drop every hero through real zero-HP rules: dead (with corpse stamp), stable, failing death saves, and max-HP drained.
    _down_unit(ctx.game.units["hero-fighter"], dead=True)
    ctx.game.units["hero-fighter"].death_round = session.state.elapsed_rounds
    ctx.game.units["hero-fighter"].death_cause = "combat"
    from game_c5_revivify import NativeCorpseStamp

    session._work.state.native_corpse_stamps["hero-fighter"] = NativeCorpseStamp(
        record_id="hero-fighter",
        unit_id="hero-fighter",
        death_round=session.state.elapsed_rounds,
        death_cause="combat",
        death_event_id="00000000-0000-4000-8000-000000000001",
    )
    _down_unit(ctx.game.units["hero-cleric"], stable=True)
    _down_unit(ctx.game.units["hero-wizard"], failures=2)
    reduce_hp_max(ctx.game.units["hero-rogue"], ctx.game.units["hero-rogue"].hp_max)
    assert ctx.game.units["hero-rogue"].dead and ctx.game.units["hero-rogue"].hp_max == 0

    concede_active_arc_combat(session, confirmed=True, expected_revision=session.state.revision)
    assert session._arc_combat is None
    assert "hero-fighter" not in session.state.native_corpse_stamps
    assert session.state.party.units["hero-fighter"].death_round is None
    assert session.state.party.units["hero-fighter"].death_cause == "unknown"
    _assert_awake_and_standing(session)

    # Castle Blackmarsh Long Rest must succeed (never eligible_exploration_party_required).
    _castle_long_rest(session)

    # Re-enter Borders and fight again: every hero can move and act!
    _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    _send_arc(session, "borders", "start_tactical_combat", {"encounter_id": "encounter.bmb1.shore_scouts"})
    _assert_every_hero_can_act_in_next_fight(session)


def test_borders_withdraw_with_downed_hero_castle_long_rest_and_act_in_next_fight(tmp_path: Path) -> None:
    session, _ = _make_campaign(tmp_path, level=7, seed=811)
    _enter_borders_shore_scouts(session)
    ctx = session._arc_combat
    assert ctx is not None

    # One hero downed and unconscious, one hero dead, two still standing.
    _down_unit(ctx.game.units["hero-fighter"], failures=1)
    _down_unit(ctx.game.units["hero-rogue"], dead=True)

    retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert session._arc_combat is None
    _assert_awake_and_standing(session)

    # Even before resting, the previously downed hero can immediately act in the next fight at 1 HP.
    _send_arc(session, "borders", "start_tactical_combat", {"encounter_id": "encounter.bmb1.shore_scouts"})
    _assert_every_hero_can_act_in_next_fight(session, expected_heroes=["hero-fighter", "hero-rogue"])

    # Withdraw again with a downed hero, then take a Castle Long Rest and act in the next fight.
    assert session._arc_combat is not None
    _down_unit(session._arc_combat.game.units["hero-cleric"], stable=True)
    retreat_active_arc_combat(session, expected_revision=session.state.revision)
    _assert_awake_and_standing(session)
    _castle_long_rest(session)

    _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    _send_arc(session, "borders", "start_tactical_combat", {"encounter_id": "encounter.bmb1.shore_scouts"})
    _assert_every_hero_can_act_in_next_fight(session)


# ---------------------------------------------------------------------------
# 2. Ostrobard (second region): Concede, Withdraw, Castle Long Rest & Next Fight
# ---------------------------------------------------------------------------


def test_ostrobard_concede_all_down_castle_long_rest_and_act_in_next_fight(tmp_path: Path) -> None:
    session, _ = _make_campaign(tmp_path, level=8, seed=820)
    _enter_ostrobard_centaurs(session)
    ctx = session._arc_combat
    assert ctx is not None

    for hid in ("hero-fighter", "hero-cleric", "hero-wizard", "hero-rogue"):
        _down_unit(ctx.game.units[hid], stable=(hid == "hero-cleric"), dead=(hid == "hero-wizard"))

    concede_active_arc_combat(session, confirmed=True, expected_revision=session.state.revision)
    assert session._arc_combat is None
    _assert_awake_and_standing(session)

    _castle_long_rest(session)

    _send_arc(session, "hub", "enter_ostrobard", {"slice": "slice1"})
    _send_arc(session, "ostrobard", "start_tactical_combat", {"encounter_id": "encounter.bmo.1103_centaurs"})
    _assert_every_hero_can_act_in_next_fight(session)


def test_ostrobard_withdraw_with_downed_hero_castle_long_rest_and_act_in_next_fight(tmp_path: Path) -> None:
    session, _ = _make_campaign(tmp_path, level=8, seed=821)
    _enter_ostrobard_centaurs(session)
    ctx = session._arc_combat
    assert ctx is not None

    _down_unit(ctx.game.units["hero-fighter"], failures=2)
    _down_unit(ctx.game.units["hero-cleric"], dead=True)

    retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert session._arc_combat is None
    _assert_awake_and_standing(session)

    _castle_long_rest(session)

    _send_arc(session, "hub", "enter_ostrobard", {"slice": "slice1"})
    _send_arc(session, "ostrobard", "start_tactical_combat", {"encounter_id": "encounter.bmo.1103_centaurs"})
    _assert_every_hero_can_act_in_next_fight(session)


def test_borders_natural_defeat_recovers_consciousness_and_allows_castle_long_rest(tmp_path: Path) -> None:
    session, _ = _make_campaign(tmp_path, level=5, seed=822)
    _enter_borders_shore_scouts(session)
    ctx = session._arc_combat
    assert ctx is not None
    ctx.game.deployment_pending = False
    for u in ctx.game.units.values():
        if u.controller == "player":
            _down_unit(u, dead=True)
    ctx.game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True
    assert session._arc_combat is None
    _assert_awake_and_standing(session)
    _castle_long_rest(session)


# ---------------------------------------------------------------------------
# 3. Raven Hydra Cave 1-Round Retreat & Vasan Shrine Restoration (`hero_updates`)
# ---------------------------------------------------------------------------


def test_raven_hydra_cave_retreat_recovers_downed_before_one_round_elapse(tmp_path: Path) -> None:
    session, _ = _make_campaign(tmp_path, level=8, seed=830)
    _send_arc(session, "hub", "enter_raven", {"slice": "slice1"})
    _send_arc(session, "raven", "offer_slice1_commission")
    _send_arc(session, "raven", "accept_slice1_commission")
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.hydra_approach"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.hydra_cave"})
    _send_arc(session, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.hydra_cave"})
    ctx = session._arc_combat
    assert ctx is not None
    # One hero downed unstable, three standing -> 1-round retreat must wake cleanly without death saves.
    _down_unit(ctx.game.units["hero-fighter"], failures=2)

    retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert session._arc_combat is None
    assert session.state.mode == "explore"
    _assert_awake_and_standing(session)


def test_vasan_tavis_restore_hero_updates_clears_zero_hp_conditions(tmp_path: Path) -> None:
    session, _ = _make_campaign(tmp_path, level=8, seed=831)
    _send_arc(session, "hub", "enter_vasan", {"slice": "slice1"})
    _send_arc(session, "vasan", "travel", {"leg_id": "leg.bmv.2411_to_1515"})
    # Place fighter at 0 HP Stable as after a won fight.
    _down_unit(session._work.state.party.units["hero-fighter"], stable=True)
    session._work.state.party.records["hero-fighter"].hp = 0

    _send_arc(session, "vasan", "tavis_restore")
    fighter = session.state.party.units["hero-fighter"]
    assert fighter.hp == fighter.hp_max
    _assert_awake_and_standing(session, ["hero-fighter"])


# ---------------------------------------------------------------------------
# 4. Won Fight: Fallen Heroes Wake at 1 HP & SRD 5.2 Camp Rest Eligibility
# ---------------------------------------------------------------------------


def test_borders_won_fight_wakes_fallen_and_camp_rest_follows_srd_5_2(tmp_path: Path) -> None:
    """SRD 5.2 Dropping to 0 Hit Points (pp. 17-18) & Short/Long Rest (pp. 185, 187).

    - Winning wakes every fallen hero at 1 HP: the standing heroes hold the field and
      have the time to help (adaptation of 28 December 2026, learnings/
      2026-12-28-regional-server-fixes.md).
    - A truly dead hero stays dead on victory.
    - Starting a Short or Long Rest requires >= 1 HP: a Stable 0-HP hero is
      skipped for that rest's recovery, wakes naturally to 1 HP & standing after
      1d4 hours during elapsed time, and can then act in the next fight or take
      the next rest.
    """
    session, _ = _make_campaign(tmp_path, level=7, seed=840)
    _enter_borders_shore_scouts(session)
    ctx = session._arc_combat
    assert ctx is not None
    ctx.game.deployment_pending = False

    # Fighter drops to 0 HP unstable (2 failures); Rogue already stabilized (1200 rounds left);
    # Wizard dies outright; Cleric finishes wounded with spent slot and wins the fight.
    fighter = ctx.game.units["hero-fighter"]
    rogue = ctx.game.units["hero-rogue"]
    wizard = ctx.game.units["hero-wizard"]
    cleric = ctx.game.units["hero-cleric"]

    _down_unit(fighter, failures=2)
    fighter.feature_uses["second_wind"] = 0
    _down_unit(rogue, stable=True)
    rogue.recovery_rounds = 1_200
    _down_unit(wizard, dead=True)
    cleric.hp = 12
    cleric.spell_slots_1 = 0

    for u in ctx.game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    ctx.game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True
    assert session._arc_combat is None

    # Right after victory: Fighter and the already-Stable Rogue are awake and standing at 1 HP.
    _assert_awake_and_standing(session, ["hero-fighter", "hero-cleric", "hero-rogue"])
    assert session.state.party.units["hero-fighter"].hp == 1
    assert session.state.party.units["hero-rogue"].hp == 1
    # Truly dead Wizard stays dead (victory is not resurrection).
    w_after = session.state.party.units["hero-wizard"]
    assert w_after.dead is True and w_after.hp == 0

    # The rest rules below need Stable heroes at 0 HP: Fighter for 3 hours, Rogue for 2.
    _seed_stable_zero_hp(session, "hero-fighter", rounds=1_800)
    _seed_stable_zero_hp(session, "hero-rogue", rounds=1_200)
    # Camp Short Rest (1 hour = 600 rounds): neither 0-HP hero dies; Rogue drops to 600, Fighter to 1200.
    _send_arc(session, "borders", "camp_rest", {"rest_kind": "short", "interrupt_chance_pct": 0})
    f_short = session.state.party.units["hero-fighter"]
    r_short = session.state.party.units["hero-rogue"]
    assert f_short.hp == 0 and not f_short.dead and f_short.stable is True and f_short.recovery_rounds == 1_200
    assert f_short.feature_uses["second_wind"] == 0
    assert r_short.hp == 0 and not r_short.dead and r_short.stable is True and r_short.recovery_rounds == 600

    # Second Short Rest (600 rounds): Rogue wakes at 1 HP & standing at hour 2, still skipped from Short Rest recovery.
    session._work.state.party.units["hero-cleric"].feature_uses["channel_divinity"] = 0
    _send_arc(session, "borders", "camp_rest", {"rest_kind": "short", "interrupt_chance_pct": 0})
    r_woke = session.state.party.units["hero-rogue"]
    assert r_woke.hp == 1 and not r_woke.dead and not r_woke.stable
    _assert_awake_and_standing(session, ["hero-rogue"])
    assert session.state.party.units["hero-cleric"].feature_uses["channel_divinity"] >= 1

    # Camp Long Rest (8 hours = 4800 rounds):
    # - Cleric & Rogue started at >= 1 HP -> full HP & spell slots restored.
    # - Fighter started at 0 HP Stable (600 rounds left) -> wakes at 1 HP & standing during elapse,
    #   but is skipped from Long Rest full HP/feature recovery (SRD 5.2 p. 185).
    # - Dead Wizard stays dead at 0 HP.
    _send_arc(session, "borders", "camp_rest", {"rest_kind": "long", "interrupt_chance_pct": 0})
    c_long = session.state.party.units["hero-cleric"]
    r_long = session.state.party.units["hero-rogue"]
    f_long = session.state.party.units["hero-fighter"]
    w_long = session.state.party.units["hero-wizard"]
    assert c_long.hp == c_long.hp_max and c_long.spell_slots_1 == c_long.spell_slots_1_max
    assert r_long.hp == r_long.hp_max
    assert f_long.hp == 1 and session.state.party.records["hero-fighter"].hp == 1
    assert f_long.feature_uses["second_wind"] == 0
    _assert_awake_and_standing(session, ["hero-fighter", "hero-cleric", "hero-rogue"])
    assert w_long.dead is True and w_long.hp == 0

    # Now Fighter is >= 1 HP -> a subsequent Long Rest DOES restore Fighter's full HP and Second Wind!
    _send_arc(session, "borders", "camp_rest", {"rest_kind": "long", "interrupt_chance_pct": 0})
    f_second_long = session.state.party.units["hero-fighter"]
    assert f_second_long.hp == f_second_long.hp_max
    assert f_second_long.feature_uses["second_wind"] >= 2
    assert session.state.party.units["hero-wizard"].dead is True


@pytest.mark.parametrize(
    ("arc", "entry_method", "entry_params", "prep_cmds", "rest_method", "rest_params"),
    [
        (
            "ostrobard",
            "enter_ostrobard",
            {"slice": "slice1"},
            [],
            "long_rest",
            {},
        ),
        (
            "smoking_bay",
            "enter_smoking_bay",
            {"slice": "slice1"},
            [],
            "long_rest",
            {},
        ),
        (
            "dragon_mountain",
            "enter_dragon_mountain",
            {"slice": "slice1"},
            [],
            "long_rest",
            {},
        ),
        (
            "legacy",
            "enter_legacy",
            {},
            [("legacy", "travel", {"destination": "loc.bm.inn"})],
            "take_rest",
            {"kind": "long"},
        ),
    ],
)
def test_other_regions_long_rest_respects_srd_1hp_requirement_and_wakes_stable_hero(
    tmp_path: Path,
    arc: str,
    entry_method: str,
    entry_params: dict,
    prep_cmds: list[tuple[str, str, dict]],
    rest_method: str,
    rest_params: dict,
) -> None:
    """Ostrobard, Smoking Bay, Dragon Mountain, and Legacy no longer force-heal 0-HP heroes on Long Rest."""
    session, _ = _make_campaign(tmp_path, level=10, seed=850)
    if arc == "legacy":
        session._work.state.location = "loc.bm.temple"
        session._work.state.known_locations.add("loc.bm.temple")
        session._work.state.visited_locations.add("loc.bm.temple")
    _send_arc(session, "hub", entry_method, entry_params)
    for c_arc, c_method, c_params in prep_cmds:
        _send_arc(session, c_arc, c_method, c_params)

    # Seed Fighter at 0 HP Stable (as after a won fight) and Cleric wounded at 10 HP.
    fighter = session._work.state.party.units["hero-fighter"]
    _down_unit(fighter, stable=True)
    fighter.recovery_rounds = 1_200
    fighter.feature_uses["second_wind"] = 0
    session._work.state.party.records["hero-fighter"].hp = 0

    cleric = session._work.state.party.units["hero-cleric"]
    cleric.hp = 10
    cleric.spell_slots_1 = 0
    session._work.state.party.records["hero-cleric"].hp = 10

    _send_arc(session, arc, rest_method, rest_params)

    f_after = session.state.party.units["hero-fighter"]
    c_after = session.state.party.units["hero-cleric"]
    assert c_after.hp == c_after.hp_max
    assert c_after.spell_slots_1 == c_after.spell_slots_1_max
    # Stable 0-HP hero woke naturally to 1 HP & standing during the 8-hour elapse,
    # was NOT overwritten back to 0 HP (Legacy) and was NOT given unearned Long Rest full HP/features.
    assert f_after.hp == 1
    assert session.state.party.records["hero-fighter"].hp == 1
    assert f_after.feature_uses["second_wind"] == 0
    _assert_awake_and_standing(session, ["hero-fighter", "hero-cleric"])


def test_ostrobard_won_fight_then_long_rest_lets_recovered_hero_act_in_next_fight(tmp_path: Path) -> None:
    session, _ = _make_campaign(tmp_path, level=8, seed=860)
    _enter_ostrobard_centaurs(session)
    ctx = session._arc_combat
    assert ctx is not None
    ctx.game.deployment_pending = False

    _down_unit(ctx.game.units["hero-fighter"], failures=1)
    for u in ctx.game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    ctx.game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True

    f_won = session.state.party.units["hero-fighter"]
    assert f_won.hp == 1 and not f_won.dead
    _assert_awake_and_standing(session, ["hero-fighter"])

    # Awake at 1 HP, the Fighter gets the full benefit of the upland Long Rest (p. 185).
    _send_arc(session, "ostrobard", "long_rest")
    rested = session.state.party.units["hero-fighter"]
    assert rested.hp == rested.hp_max
    _assert_awake_and_standing(session, ["hero-fighter"])

    # Travel to 1503 Hippogriffs and verify Fighter can move and act in the next fight!
    _send_arc(session, "ostrobard", "travel_to", {"destination": "loc.bmo.egberts_farm_1503"})
    _send_arc(session, "ostrobard", "start_tactical_combat", {"encounter_id": "encounter.bmo.1503_hippogriffs"})
    _assert_every_hero_can_act_in_next_fight(session, expected_heroes=["hero-fighter"])


def test_unrelated_magical_sleep_survives_zero_hp_recovery(tmp_path: Path) -> None:
    """recover_consciousness removes only the zero_hp source, never unrelated Sleep."""
    session, _ = _make_campaign(tmp_path, level=5, seed=870)
    _enter_borders_shore_scouts(session)
    ctx = session._arc_combat
    assert ctx is not None

    fighter = ctx.game.units["hero-fighter"]
    _down_unit(fighter)
    fighter.status_sources.append(
        {"spell": "sleep", "source": "enemy-caster", "conditions": ["unconscious"], "side": "ai", "rounds": 10}
    )

    retreat_active_arc_combat(session, expected_revision=session.state.revision)
    f_after = session.state.party.units["hero-fighter"]
    assert f_after.hp == 1 and not f_after.dead
    assert "downed" not in f_after.conditions
    assert all(src.get("spell") != "zero_hp" for src in f_after.status_sources)
    # Unrelated magical sleep still holds Unconscious/Incapacitated/Prone.
    assert any(src.get("spell") == "sleep" for src in f_after.status_sources)
    assert {"unconscious", "incapacitated", "prone"} <= set(f_after.conditions)
