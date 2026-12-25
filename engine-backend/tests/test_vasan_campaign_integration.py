"""Live integrated campaign tests for Blackmarsh — Vasan Succession & Coastal Conflict (L6–10).

Drives normal `PlayerCampaignSession` + `campaign_api.dispatch` through the Castle Blackmarsh
hub, Schema-13 K1/K3 ledgers, real d20 hero checks, live 3D `GameSession` battles (Giant Crab
Claw Grapple, holmgang yield), the additive 0913 jeweler signet hook, Slice 1 -> Slice 2
promotion, Thingstead settlement, and `manual.write` / `load_branch` persistence.
Rules: rules/SRD_CC_v5.2.pdf (attribution in NOTICE).
"""
from __future__ import annotations

import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
from campaign_arcs import project_regional_arcs, settle_active_arc_combat_if_done
from campaign_player import project
from tests.test_raven_integrated_api_and_combat import _confirm_and_clear_pending, _make_l6_campaign


def _send(session, arc: str, method: str, params: dict | None = None):
    req = m.IntentRequest(
        revision=session.state.revision,
        intent=m.RegionalArcIntent(type="regional_arc", arc=arc, method=method, params=params or {}),
    )
    manual.record_event(session, req, campaign_api.dispatch)
    return project(session)


def _vasan(session):
    return project_regional_arcs(session).vasan


def _retry(session, method: str, done, params: dict | None = None, tries: int = 25):
    for _ in range(tries):
        _send(session, "vasan", method, params)
        if done():
            return
    raise AssertionError(f"{method} never succeeded")


def _win_live(session, enc_id: str, mode: str = "combat", *, leader_yields: bool = False):
    _send(session, "vasan", "start_tactical_combat", {"encounter_id": enc_id, "mode": mode})
    ctx = session._arc_combat
    assert ctx is not None and ctx.arc == "vasan" and ctx.encounter_id == enc_id
    game = ctx.game
    _confirm_and_clear_pending(game)
    if leader_yields:
        leader = game.units[ctx.holmgang_leader_id]
        assert game.surrender_trigger == "holmgang_yield"
        leader.hp = max(1, leader.hp_max // 5)
        game._check_surrender()
        assert leader.surrendered
    else:
        for u in game.units.values():
            if u.controller == "ai":
                u.hp = 0
                u.dead = True
    game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True
    return game


def _travel(session, leg_id: str):
    _send(session, "vasan", "travel", {"leg_id": leg_id})


def test_vasan_full_campaign_slice1_to_thingstead(tmp_path):
    session, _store = _make_l6_campaign(tmp_path)
    hub = project_regional_arcs(session)
    assert any(h.method == "enter_vasan" for h in hub.hub_hooks)
    assert {"blackmarsh_vasan_slice1", "blackmarsh_vasan_slice2"} <= {o.id for o in hub.available_arcs}
    xp0 = sum(r.xp for r in session.state.party.records.values())
    gp0 = session.state.party.currency_gp
    rounds0 = session.state.elapsed_rounds

    v = _send(session, "hub", "enter_vasan", {"slice": "slice1"}).regional_arcs
    assert v.active_arc == "vasan" and v.vasan.location_id == "loc.bmv.ysby_harbor"
    assert session.state.party.currency_gp == gp0 - 15
    assert session.state.elapsed_rounds == rounds0 + 7_200
    assert session.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "dormant"
    assert all(b.enabled is not None for b in [*v.vasan.actions, *v.vasan.travel_legs])

    _send(session, "vasan", "talk_bjarni")
    assert session.state.k1_factions.knowledge["rumor.bm.08"].status == "rumor_heard"
    assert sum(r.xp for r in session.state.party.records.values()) == xp0 + 6_000

    # 2706 Giant-Crab shoals: live 3D fight with exact SRD 5.2 Giant Crabs
    _travel(session, "leg.bmv.2411_to_2706")
    _send(session, "vasan", "start_tactical_combat", {"encounter_id": "encounter.bmv.crab_shoals"})
    game = session._arc_combat.game
    crabs = [u for u in game.units.values() if u.stat_block == "giant_crab"]
    matriarch = [u for u in game.units.values() if u.stat_block == "reef_crab_matriarch"]
    assert len(crabs) == 4 and len(matriarch) == 1
    assert all(c.kind == "giant_crab" and c.hp_max == 13 and c.armor_class == 15 for c in crabs)
    assert matriarch[0].footprint_w == 2
    _send(session, "vasan", "retreat_active_combat")
    assert session._arc_combat is None
    _win_live(session, "encounter.bmv.crab_shoals")
    assert _vasan(session).quests["quest.bmv.crab_hunt"] == "completed"
    _send(session, "vasan", "search_cache", {"cache_id": "cache.bmv.crab_wreck"})

    # 2707 Kostbera omens (hook-triggered clocks begin), 1515 Tavis briefing
    _travel(session, "leg.bmv.2706_to_2411")
    _travel(session, "leg.bmv.2411_to_2707")
    _send(session, "vasan", "kostbera_omen", {"omen_kind": "red_tide_1406"})
    assert session.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "active"
    _travel(session, "leg.bmv.2707_to_2411")
    _send(session, "vasan", "buy_provisions")
    _travel(session, "leg.bmv.2411_to_1515")
    _send(session, "vasan", "tavis_briefing")
    assert session.state.k1_factions.knowledge["fact.bm.1406.egil_dawn_raid"].status in {"verified_true", "witnessed"}
    # Tavis's restoration (40 gp) and class-legal scroll stock (Lesser Restoration 100 gp)
    session._work.state.party.units["hero-fighter"].hp = 20
    session._work.state.party.units["hero-fighter"].hp_max_reduction = 8
    _send(session, "vasan", "tavis_restore")
    assert session.state.party.units["hero-fighter"].hp == session.state.party.units["hero-fighter"].hp_max
    assert session.state.party.units["hero-fighter"].hp_max_reduction == 0
    _send(session, "vasan", "tavis_buy_scroll", {"spell_id": "lesser_restoration", "buyer_class": "cleric"})
    assert any(b.id == "vs:tavis_scroll:lesser_restoration" and "(1 left)" in b.label for b in _vasan(session).actions)

    # 2015 supply cove: live 3D picket fight -> sunrise clock pauses (sabotage stall)
    _travel(session, "leg.bmv.1515_to_2015")
    _win_live(session, "encounter.bmv.supply_guards")
    assert session.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "paused"

    # 1406: vanguard (live), then Egil's holmgang (live, yields at 25%)
    _travel(session, "leg.bmv.2015_to_1406")
    _win_live(session, "encounter.bmv.egil_vanguard")
    _win_live(session, "encounter.bmv.egil_command", "holmgang", leader_yields=True)
    vv = _vasan(session)
    assert vv.quests["quest.bmv.coastal_raiders"] == "broken"
    assert vv.npc_status["Egil Longhair"] == "yielded"
    assert session.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "resolved"
    assert session.state.k3_travel.large_forces["force.bm.1406.egil_fleet"].resolved is True
    assert vv.can_advance_slice2 and vv.ending_text

    # Save / reload branch keeps the Vasan arc intact (Schema-13 sidecar copy)
    save = manual.write(session, manual.SaveRequest(name="Vasan Slice 1 Done", revision=session.state.revision), tmp_path)
    branched, bview = manual.load_branch(save.id, tmp_path, _store, campaign_api.dispatch)
    bv = project_regional_arcs(branched).vasan
    assert bv is not None and bv.quests["quest.bmv.coastal_raiders"] == "broken"
    assert bv.npc_status["Egil Longhair"] == "yielded"

    # Slice 2: promote, 0913 jeweler signet hook, Daretop, Taldane, Gamla, Thingstead
    _send(session, "hub", "advance_vasan_slice2")
    vv = _vasan(session)
    assert vv.slice == "slice2" and vv.location_id == "loc.bmv.taldane_hall"
    _send(session, "hub", "return_to_castle")
    assert session.state.location == "loc.bm.harbor"
    hooks = project_regional_arcs(session).hub_hooks
    assert any(h.method == "signet_inquire" for h in hooks)
    _send(session, "vasan", "signet_inquire", {"_hub_hook": True})
    hooks = project_regional_arcs(session).hub_hooks
    assert any(h.method == "signet_redeem" for h in hooks)
    session._work.state.party.currency_gp = max(session.state.party.currency_gp, 400)
    _send(session, "vasan", "signet_redeem", {"_hub_hook": True})
    assert project_regional_arcs(session).active_arc == "none"
    _send(session, "hub", "enter_vasan", {"slice": "slice2"})
    vv = _vasan(session)
    assert vv.signet_status == "recovered"
    _send(session, "vasan", "ragnar_deliver_signet")
    assert _vasan(session).npc_status["King Ragnar"] == "sober"

    _travel(session, "leg.bmv.2505_to_2704")
    _retry(session, "daretop_broker", lambda: _vasan(session).grain_pledge == "accord")
    _travel(session, "leg.bmv.2704_to_2509")
    _win_live(session, "encounter.bmv.gamla_yngvar", "holmgang", leader_yields=True)
    assert _vasan(session).npc_status["Chief Yngvar"] == "yielded"
    _travel(session, "leg.bmv.2509_to_moot")
    vv = _vasan(session)
    accord = next(b for b in vv.actions if b.id == "vs:settle:daretop_accord")
    assert accord.enabled
    _send(session, "vasan", "settle_succession", {"outcome": "daretop_accord", "report_to_rangers": True})
    vv = _vasan(session)
    assert vv.succession_outcome == "daretop_accord" and vv.ending_text
    assert session.state.k1_factions.knowledge["rumor.bm.08"].status in {"verified_true", "witnessed"}
    assert "report.bmv.vasan_succession_taldane" in session.state.k1_factions.witness_reports
    xp_gain = sum(r.xp for r in session.state.party.records.values()) - xp0
    assert xp_gain >= 150_000


def test_vasan_lethal_hamdir_and_contested_standoff(tmp_path):
    session, _store = _make_l6_campaign(tmp_path)
    _send(session, "hub", "enter_vasan", {"slice": "slice2"})
    vv = _vasan(session)
    assert vv.slice == "slice2" and vv.location_id == "loc.bmv.taldane_hall"
    _travel(session, "leg.bmv.2505_to_2704")
    game = _win_live(session, "encounter.bmv.daretop_hamdir", "combat")
    assert {u.stat_block for u in game.units.values() if u.controller == "ai"} >= {"hamdir", "berserker"}
    vv = _vasan(session)
    assert vv.npc_status["Hamdir"] == "slain"
    _travel(session, "leg.bmv.2704_to_moot")
    vv = _vasan(session)
    contested = next(b for b in vv.actions if b.id == "vs:settle:contested_standoff")
    assert contested.enabled
    _send(session, "vasan", "settle_succession", {"outcome": "contested_standoff"})
    assert _vasan(session).succession_outcome == "contested_standoff"


def test_giant_crab_claw_grapples_medium_target_in_live_arena(tmp_path):
    from srd.status import sync_status

    session, _store = _make_l6_campaign(tmp_path)
    _send(session, "hub", "enter_vasan", {"slice": "slice1"})
    _travel(session, "leg.bmv.2411_to_2706")
    _send(session, "vasan", "start_tactical_combat", {"encounter_id": "encounter.bmv.crab_shoals"})
    game = session._arc_combat.game
    _confirm_and_clear_pending(game)
    # AI crabs (including the DC 14 Matriarch) may win Initiative and land opening grapples;
    # clear prior holds so this test deterministically exercises a Medium Giant Crab's DC 11 claw.
    for unit in game.units.values():
        unit.status_sources = [e for e in unit.status_sources if e.get("spell") != "grapple"]
        sync_status(unit)
    crab = next(u for u in game.units.values() if u.stat_block == "giant_crab" and not u.dead)
    hero = game.units["hero-fighter"]
    hero.position = crab.position.model_copy(update={"x": crab.position.x, "y": crab.position.y + 1})
    game._use_block_attack(crab, "claw")
    game._vasan_on_hit(crab, hero)
    assert "grappled" in hero.conditions
    grip = next(e for e in hero.status_sources if e["spell"] == "grapple" and e["source"] == crab.id)
    assert grip["dc"] == 11
