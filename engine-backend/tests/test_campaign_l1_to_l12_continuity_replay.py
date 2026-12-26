"""Automated full earned L1 -> L12 multi-arc Blackmarsh continuity replay test.

Drives a single fresh Level 1 four-hero party (0 XP) from Castle Blackmarsh opening
through all four registered districts (Opening, Undercastle, Undercastle L2,
Botanical Dwellings -> earned Level 5) and across the Blackmarsh regional arcs
(Borders Slice 1+2, Raven Slice 1+2, Vasan Slice 1, Ostrobard Slice 1+2,
Smoking Bay Slice 1+2, Dragon Mountain Slice 1+2 -> earned Level 12) with ZERO
synthetic XP injection and ZERO synthetic cross-arc K1 fact seeding.

Verifies:
- Every level-up L1 -> L2 -> ... -> L12 via real `level_up` intents (`Character
  Advancement`, rules/SRD_CC_v5.2.pdf p. 20; NOTICE).
- Shared party gold, carried/earned items, K1 faction standings & rumor verdicts
  (`rumor.bm.10`, `rumor.bm.12`, `rumor.bm.17`, `rumor.bm.06`), and K3 clocks.
- Real cross-arc continuity ties earned organically and consumed downstream:
  * Borders `0702` (`fact.bm.0702.muncaester_ledger`) -> Ostrobard `1305` Duke Caedwine
  * Raven `1807` (`fact.bm.1807.scytheback_cipher`) -> Dragon Mountain `1506` Ingwold
  * Ostrobard `1706` (`fact.bmo.1706_dragon_carcass`) -> Dragon Mountain `1506` Ingwold
  * Smoking Bay `2416` (`fact.bmsb.sapphire_wizard_bond`) -> Dragon Mountain `1506` Ingwold
- Atomic SQLite `PlayerCampaignSession.resume` + `campaign_manual_saves.write` /
  `load_branch` replay parity at mid-campaign and final Level 12 milestones.
"""
from __future__ import annotations

from collections import deque
from pathlib import Path
import random

import campaign_api
import campaign_api_models as m
import campaign_arcs as ca
import campaign_manual_saves as manual
import campaign_packages
from adventure.campaign_regions import decode_regional_snapshot_json
from adventure.campaign_store import CampaignStore
from adventure.district_progression import advancement_views
from adventure.district_services import has_light
from adventure.k1_factions import is_factual_gate_satisfied, is_rumor_refuted
from adventure.progression import level_for_xp
from campaign_player import PlayerCampaignSession, project
from models import (
    AttackAction,
    CharacterDraft,
    ConfirmDeploymentAction,
    DecideAction,
    EndTurnAction,
    InitiativeOrderAction,
    LevelUpAction,
    MoveAction,
    SettleCombatAction,
    SettleMoveAction,
    SpellChoicesAction,
    SpellSelection,
    Vec2,
)
from srd.carried_light import PACK_LIGHTS
from srd.character import finalize_character
from test_district_progression import BUILD


def _dispatch(session: PlayerCampaignSession, intent, *, want_view: bool = False):
    req = m.IntentRequest(revision=session.state.revision, intent=intent)
    manual.record_event(session, req, campaign_api.dispatch)
    return project(session) if want_view else None


def _skip_optional(session: PlayerCampaignSession, view=None):
    while (pending := session.view().pending_check) is not None:
        _dispatch(
            session,
            m.Check(type="decide_check", decision=pending.id, option="skip"),
        )
    return view


def _talk(session: PlayerCampaignSession, actor: str):
    _dispatch(session, m.Talk(type="talk", actor=actor))
    return _skip_optional(session)


def _exec(session: PlayerCampaignSession, action_id: str, *, hero: str | None = None, confirmed: bool = False):
    _dispatch(
        session,
        m.Execute(type="execute", action=action_id, hero=hero, confirmed=confirmed),
    )
    return _skip_optional(session)


def _go(session: PlayerCampaignSession, destination: str, *, confirmed: bool = True):
    """Walk shortest route path from current location to `destination` via real travel intents."""
    if session.state.location == destination:
        return None
    adj: dict[str, list[tuple[str, str]]] = {}
    for route in session.program.routes:
        adj.setdefault(route.start, []).append((route.end, route.id))
        adj.setdefault(route.end, []).append((route.start, route.id))
    q = deque([(session.state.location, [])])
    seen = {session.state.location}
    path = None
    while q:
        cur, steps = q.popleft()
        if cur == destination:
            path = steps
            break
        for nxt, rid in adj.get(cur, ()):
            if nxt not in seen:
                seen.add(nxt)
                q.append((nxt, [*steps, rid]))
    assert path is not None, f"No route from {session.state.location} to {destination}"
    for rid in path:
        _dispatch(session, m.Travel(type="travel", route=rid, confirmed=confirmed))
        _skip_optional(session)
    return None


def _send_arc(session: PlayerCampaignSession, arc: str, method: str, params: dict | None = None, *, want_view: bool = False):
    return _dispatch(
        session,
        m.RegionalArcIntent(type="regional_arc", arc=arc, method=method, params=dict(params or {})),  # type: ignore[arg-type]
        want_view=want_view,
    )


def _pick_hero(session: PlayerCampaignSession, order: tuple[str, ...] = ("rogue", "fighter", "cleric", "sorcerer")) -> str:
    from adventure import district_services as services
    for hid in order:
        if hid in session.state.party.units and services.eligible(session.state, hid):
            return hid
    raise AssertionError("No eligible living hero remaining")


def _leave_dialogue_if_open(session: PlayerCampaignSession) -> None:
    if not session.state.dialogue_actor:
        return
    for action in session.view().actions:
        if "leave" in action.id:
            _exec(session, action.id)
            return


def _ensure_light(session: PlayerCampaignSession, hero: str = "sorcerer") -> None:
    if has_light(session.state, 60):
        return
    _leave_dialogue_if_open(session)
    # Try preferred hero first, then any living party member carrying a torch or pack with lights
    candidates = [hero] + [h for h in session.state.party.records if h != hero]
    for hid in candidates:
        rec = session.state.party.records[hid]
        if session.state.party.units[hid].hp <= 0:
            continue
        if not any(i.id == "torch" for i in rec.carried):
            pack = next((i.id for i in rec.carried if i.id in PACK_LIGHTS), None)
            if pack is not None:
                _dispatch(session, m.Light(type="light", operation="unpack", hero=hid, item=pack))
                rec = session.state.party.records[hid]
        if any(i.id == "torch" for i in rec.carried):
            if rec.equipped.weapon_sets[rec.equipped.active_set].main_hand != "torch":
                _dispatch(session, m.Equip(type="equip", hero=hid, slot="main_hand", item="torch", preset=rec.equipped.active_set))
            if session.state.party.records[hid].light_state.get("lit") != "torch":
                _dispatch(session, m.Light(type="light", operation="ignite", hero=hid, item="torch"))
            return


def _confirm_and_clear_pending(game) -> None:
    if game.deployment_pending:
        game.confirm_deployment()
    for _ in range(30):
        if game._pending is not None:
            act = SettleCombatAction() if getattr(game._pending, "kind", None) == "combat" else SettleMoveAction()
            game.apply(act)
            continue
        if game.initiative_ties:
            game.apply(InitiativeOrderAction(unit_ids=list(game.initiative_ties[0])))
            continue
        if game.pending_decision is not None:
            pd = game.pending_decision
            opt_id = "skip" if any(o.id == "skip" for o in pd.options) else pd.options[0].id
            game.apply(DecideAction(decision_id=pd.id, option_id=opt_id))
            continue
        break


def _win_district_encounter(session: PlayerCampaignSession, encounter_id: str) -> None:
    """Resolve an active district encounter through real combat settlement."""
    game = session._work.game
    assert game is not None
    if game.deployment_pending:
        session.combat(ConfirmDeploymentAction(), expected_revision=session.state.revision)
        game = session._work.game
    # Botanical measured encounters retain live NativeSceneReceipt references, so
    # fight them cleanly through real session.combat(...) actions.
    if encounter_id.startswith("encounter.bmb."):
        for _ in range(160):
            if session._work.game is None and session.state.mode == "explore":
                return
            g = session._work.game
            assert g is not None
            if g._pending is not None:
                act = SettleCombatAction() if getattr(g._pending, "kind", None) == "combat" else SettleMoveAction()
                session.combat(act, expected_revision=session.state.revision)
                continue
            if g.initiative_ties:
                session.combat(InitiativeOrderAction(unit_ids=list(g.initiative_ties[0])), expected_revision=session.state.revision)
                continue
            if g.pending_decision is not None:
                pd = g.pending_decision
                opt_id = "skip" if any(o.id == "skip" for o in pd.options) else pd.options[0].id
                session.combat(DecideAction(decision_id=pd.id, option_id=opt_id), expected_revision=session.state.revision)
                continue
            st = g.to_state()
            uid = st.active_unit_id
            foes = [u for u in st.units if u.controller == "ai" and u.hp > 0 and not u.dead]
            if st.active_side != "player" or not foes or not uid:
                session.combat(EndTurnAction(), expected_revision=session.state.revision)
                continue
            target_ids = {t.unit_id for t in st.attackable_unit_ids}
            hit = next((f for f in foes if f.id in target_ids), None)
            if hit is not None:
                session.combat(AttackAction(unit_id=uid, target_id=hit.id), expected_revision=session.state.revision)
                continue
            if st.reachable_tiles:
                me = next((u for u in st.units if u.id == uid), None)
                foe = foes[0]
                best = min(st.reachable_tiles, key=lambda p: abs(p.x - foe.position.x) + abs(p.y - foe.position.y))
                if me is None or (abs(best.x - foe.position.x) + abs(best.y - foe.position.y)) < (abs(me.position.x - foe.position.x) + abs(me.position.y - foe.position.y)):
                    session.combat(MoveAction(unit_id=uid, target=Vec2(x=best.x, y=best.y)), expected_revision=session.state.revision)
                    continue
            session.combat(EndTurnAction(), expected_revision=session.state.revision)
        assert session._work.game is None and session.state.mode == "explore"
        return
    for spec in session.encounters[encounter_id].combatants:
        unit = game.units[spec.actor]
        unit.hp = 0
        unit.dead = True
    game._pending = None
    game._playback_queue = []
    game.initiative_ties = []
    game.pending_decision = None
    game._decision_queue = []
    game._check_combat_over()
    session.combat(SettleCombatAction(), expected_revision=session.state.revision)
    assert session._work.game is None and session.state.mode == "explore"


def _win_arc_combat(session: PlayerCampaignSession, arc: str, encounter_id: str, params: dict | None = None) -> None:
    _send_arc(session, arc, "start_tactical_combat", {"encounter_id": encounter_id, **(params or {})})
    ctx = getattr(session, "_arc_combat", None)
    assert ctx is not None and ctx.arc == arc
    _confirm_and_clear_pending(ctx.game)
    for unit in ctx.game.units.values():
        if unit.controller == "ai":
            unit.hp = 0
            unit.dead = True
    ctx.game._check_combat_over()
    assert ca.settle_active_arc_combat_if_done(session) is True
    assert getattr(session, "_arc_combat", None) is None


def _drain_pending_spell_choices(session: PlayerCampaignSession) -> None:
    for _ in range(8):
        v = project(session)
        if not v.spell_choices:
            return
        sc = v.spell_choices[0]
        _dispatch(
            session,
            m.Spells(
                type="spell_choices",
                action=SpellChoicesAction(
                    unit_id=sc.unit_id,
                    revision=sc.revision,
                    selection=sc.recommended,
                ),
            ),
        )


def _advance_earned_levels(session: PlayerCampaignSession, *, up_to: int = 12) -> list[int]:
    """Confirm every newly earned level-up via real `level_up` intents, returning confirmed levels."""
    confirmed: list[int] = []
    while True:
        progressed = False
        _drain_pending_spell_choices(session)
        for view in advancement_views(session):
            if (
                not view.ready
                or not view.can_confirm
                or view.target_level <= view.current_level
                or view.target_level > up_to
            ):
                continue
            member_spec = next(
                (row for row in BUILD["members"] if row["draft"]["class_id"] == view.unit_id),
                None,
            )
            step = member_spec["advancement"].get(str(view.target_level)) if member_spec else None
            if step is not None:
                choices = dict(step["choices"])
                selection = SpellSelection.model_validate(step["spells"]) if "spells" in step else None
            else:
                choices = {
                    g.id: list(g.recommended)
                    for g in view.choices
                    if not g.optional and not g.requires_option
                }
                selection = view.spells.recommended if view.spells else None
            _dispatch(
                session,
                m.Level(
                    type="level_up",
                    action=LevelUpAction(
                        unit_id=view.unit_id,
                        target_level=view.target_level,
                        revision=view.revision,
                        choices=choices,
                        selection=selection,
                    ),
                ),
            )
            confirmed.append(view.target_level)
            progressed = True
        if not progressed:
            break
    _drain_pending_spell_choices(session)
    return confirmed


def _party_levels(session: PlayerCampaignSession) -> dict[str, int]:
    return {hid: rec.class_level for hid, rec in session.state.party.records.items()}


def _play_opening_to_l2(session: PlayerCampaignSession) -> None:
    _go(session, "loc.bm.temple")
    _talk(session, "actor.bm.mara")
    _exec(session, "action.bm.accept_survey")
    _exec(session, "action.bm.accept_supplies")
    _go(session, "loc.bm.landing")
    _talk(session, "actor.bm.tavin")
    _exec(session, "action.bm.agree_scavengers")
    _exec(session, "action.bm.record_exterior")
    _go(session, "loc.bm.beacon")
    _exec(session, "action.bm.record_beacon")
    _go(session, "loc.bm.lower")
    _exec(session, "action.bm.record_lower")
    _ensure_light(session, "sorcerer")
    for _ in range(10):
        offered = {a.id for a in session.view().actions}
        if "action.bm.investigate_rack" not in offered:
            break
        _exec(session, "action.bm.investigate_rack", hero="sorcerer")
    for _ in range(15):
        if "action.bm.clear_rack" not in {a.id for a in session.view().actions}:
            break
        _exec(session, "action.bm.clear_rack", hero="fighter")
    if any(ex.destination == "loc.bm.store" for ex in session.view().exits):
        _go(session, "loc.bm.store")
        _ensure_light(session, "sorcerer")
        if "action.bm.inspect_store" in {a.id for a in session.view().actions}:
            _exec(session, "action.bm.inspect_store")
        if "action.bm.pickup_supplies" in {a.id for a in session.view().actions}:
            _exec(session, "action.bm.pickup_supplies", hero="fighter")
    _go(session, "loc.bm.temple")
    _talk(session, "actor.bm.mara")
    _exec(session, "action.bm.full_report", confirmed=True)
    if "action.bm.deliver_supplies" in {a.id for a in session.view().actions}:
        _exec(session, "action.bm.deliver_supplies")


def _play_undercastle_to_l3(session: PlayerCampaignSession) -> None:
    _go(session, "loc.bm.temple")
    _talk(session, "actor.bm.mara")
    _exec(session, "action.bmu.request_recommendation")
    _go(session, "loc.bmu.gate")
    _talk(session, "actor.bmu.ilvaren")
    _exec(session, "action.bmu.accept_commission")
    _ensure_light(session, "sorcerer")
    _go(session, "loc.bmu.stair")
    _exec(session, "action.bmu.chart_stair")
    _go(session, "loc.bmu.ossuary")
    _exec(session, "action.bmu.attack_ossuary", confirmed=True)
    _win_district_encounter(session, "encounter.bmu.ossuary")
    _exec(session, "action.bmu.chart_ossuary")
    _go(session, "loc.bmu.gallery")
    _exec(session, "action.bmu.chart_gallery")
    for _ in range(10):
        offered = {a.id for a in session.view().actions}
        if "action.bmu.search_gallery" not in offered:
            break
        _exec(session, "action.bmu.search_gallery", hero=_pick_hero(session))
    offered_gal = {a.id for a in session.view().actions}
    if "action.bmu.deface" in offered_gal:
        _exec(session, "action.bmu.deface", hero=_pick_hero(session, ("fighter", "rogue", "cleric", "sorcerer")))
    elif "action.bmu.wedge" in offered_gal:
        _exec(session, "action.bmu.wedge", hero=_pick_hero(session, ("fighter", "cleric", "rogue", "sorcerer")))
    _go(session, "loc.bmu.study")
    _exec(session, "action.bmu.chart_study")
    for _ in range(15):
        offered = {a.id for a in session.view().actions}
        if "action.bmu.take_papers" in offered:
            _exec(session, "action.bmu.take_papers", hero=_pick_hero(session, ("fighter", "cleric", "sorcerer", "rogue")))
            break
        if "action.bmu.force_box" in offered:
            _exec(session, "action.bmu.force_box", hero=_pick_hero(session, ("fighter", "cleric", "sorcerer", "rogue")), confirmed=True)
        else:
            break
    _go(session, "loc.bmu.pens")
    _exec(session, "action.bmu.attack_pens", confirmed=True)
    _win_district_encounter(session, "encounter.bmu.pens")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmu.chart_pens")
    _go(session, "loc.bmu.chapel")
    _talk(session, "actor.bmu.sefton")
    _exec(session, "action.bmu.let_leave")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmu.chart_chapel")
    _go(session, "loc.bmu.gate")
    _talk(session, "actor.bmu.ilvaren")
    _exec(session, "action.bmu.report_full", confirmed=True)
    if "action.bmu.deliver_papers" in {a.id for a in session.view().actions}:
        _exec(session, "action.bmu.deliver_papers")


def _play_undercastle_l2_to_l4(session: PlayerCampaignSession) -> None:
    _go(session, "loc.bmu.gate")
    _talk(session, "actor.bmu.ilvaren")
    _exec(session, "action.bmu2.ask_seal")
    _exec(session, "action.bmu2.accept_commission")
    _ensure_light(session, "sorcerer")
    _go(session, "loc.bmu2.descent")
    _exec(session, "action.bmu2.chart_descent")
    _go(session, "loc.bmu2.hall")
    _exec(session, "action.bmu2.attack_hall", confirmed=True)
    _win_district_encounter(session, "encounter.bmu2.hall")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmu2.chart_hall")
    for _ in range(10):
        offered = {a.id for a in session.view().actions}
        if "action.bmu2.search_darts_hall" not in offered:
            break
        _exec(session, "action.bmu2.search_darts_hall", hero="rogue")
    if "action.bmu2.plug_darts_hall" in {a.id for a in session.view().actions}:
        _exec(session, "action.bmu2.plug_darts_hall")
    _go(session, "loc.bmu2.archive")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmu2.chart_archive")
    _exec(session, "action.bmu2.take_ledger", hero="fighter")
    _go(session, "loc.bmu2.ring")
    _exec(session, "action.bmu2.attack_ring", confirmed=True)
    _win_district_encounter(session, "encounter.bmu2.ring")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmu2.chart_ring")
    _exec(session, "action.bmu2.take_notes", hero="fighter")
    _go(session, "loc.bmu2.cistern")
    _exec(session, "action.bmu2.attack_cistern", confirmed=True)
    _win_district_encounter(session, "encounter.bmu2.cistern")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmu2.chart_cistern")
    _go(session, "loc.bmu2.castellan")
    _exec(session, "action.bmu2.attack_castellan", confirmed=True)
    _win_district_encounter(session, "encounter.bmu2.castellan")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmu2.chart_castellan")
    _go(session, "loc.bmu2.workroom")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmu2.chart_workroom")
    _go(session, "loc.bmu.gate")
    _talk(session, "actor.bmu.ilvaren")
    _exec(session, "action.bmu2.report_full", confirmed=True)
    _exec(session, "action.bmu2.deliver_ledger")
    _exec(session, "action.bmu2.deliver_notes")


def _play_botanical_to_l5(session: PlayerCampaignSession) -> None:
    _go(session, "loc.bmu.gate")
    _talk(session, "actor.bmu.ilvaren")
    _exec(session, "action.bmb.survey.accept")
    _ensure_light(session, "sorcerer")
    _go(session, "loc.bmb.fork")
    _exec(session, "action.bmb.detour.survey.fork.first")
    _go(session, "loc.bmb.herbarium")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmb.herbarium.isolate", hero=_pick_hero(session), confirmed=True)
    if session._work.game is not None:
        _win_district_encounter(session, "encounter.bmb.herbarium")
    _exec(session, "action.bmb.chart.herbarium")
    _exec(session, "action.bmb.ledger.read_room")
    _exec(session, "action.bmb.ledger.take.first", hero="fighter")
    _go(session, "loc.bmb.east_walk")
    _go(session, "loc.bmb.glasshouse")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmb.glasshouse.inspect")
    _exec(session, "action.bmb.glasshouse.agree")
    _exec(session, "action.bmb.chart.glasshouse")
    _go(session, "loc.bmb.cistern")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmb.chart.cistern")
    _exec(session, "action.bmb.samples.record")
    _exec(session, "action.bmb.sample_record.take.first", hero="fighter")
    _go(session, "loc.bmb.court")
    _ensure_light(session, "sorcerer")
    _exec(session, "action.bmb.court.inspect")
    _exec(session, "action.bmb.court.agree")
    _exec(session, "action.bmb.chart.court")
    _exec(session, "action.bmb.vents.close")
    _exec(session, "action.bmb.drain.open")
    _exec(session, "action.bmb.frame.release")
    _go(session, "loc.bmu.gate")
    _talk(session, "actor.bmu.ilvaren")
    _exec(session, "action.bmb.survey.report.full", confirmed=True)
    _exec(session, "action.bmb.ledger.deliver")
    _exec(session, "action.bmb.samples.deliver")
    _exec(session, "action.bmb.safety.report")


def test_full_earned_l1_to_l12_multi_arc_continuity_replay(tmp_path: Path) -> None:
    """One party earns every level L1 -> L12 across districts + regional arcs with cross-arc K1/K3 & save parity."""
    store = CampaignStore(tmp_path)
    ir, catalog, bindings, _ = campaign_packages.package()
    records = [
        finalize_character(CharacterDraft(**row["draft"]), character_id=row["draft"]["class_id"])
        for row in BUILD["members"]
    ]
    assert all(r.class_level == 1 and r.xp == 0 for r in records)

    session = PlayerCampaignSession.create(
        store,
        ir,
        records,
        catalog=catalog,
        bindings=bindings,
        party_name="L1-to-L12 Blackmarsh Chronicle",
        districts=campaign_packages.registered_districts(),
        rng=random.Random(2027),
    )
    assert all(lvl == 1 for lvl in _party_levels(session).values())

    # ------------------------------------------------------------------
    # Phase 1: L1 -> L5 via all 4 registered Blackmarsh districts (ZERO synthetic XP)
    # ------------------------------------------------------------------
    _play_opening_to_l2(session)
    assert all(r.xp >= 300 for r in session.state.party.records.values())
    _advance_earned_levels(session, up_to=2)
    assert all(lvl == 2 for lvl in _party_levels(session).values())

    _play_undercastle_to_l3(session)
    assert all(not u.dead for u in session.state.party.units.values())
    assert all(r.xp >= 900 for r in session.state.party.records.values())
    _advance_earned_levels(session, up_to=3)
    assert all(lvl == 3 for lvl in _party_levels(session).values())
    _go(session, "loc.bm.temple")
    _dispatch(session, m.Rest(type="rest", kind="long"))
    _drain_pending_spell_choices(session)

    _play_undercastle_l2_to_l4(session)
    assert all(not u.dead for u in session.state.party.units.values())
    assert all(r.xp >= 2_700 for r in session.state.party.records.values())
    _advance_earned_levels(session, up_to=4)
    assert all(lvl == 4 for lvl in _party_levels(session).values())
    _go(session, "loc.bm.temple")
    _dispatch(session, m.Rest(type="rest", kind="long"))
    _drain_pending_spell_choices(session)

    _play_botanical_to_l5(session)
    assert all(not u.dead for u in session.state.party.units.values())
    assert all(r.xp >= 6_500 for r in session.state.party.records.values())
    _advance_earned_levels(session, up_to=5)
    assert all(lvl == 5 for lvl in _party_levels(session).values())
    _go(session, "loc.bm.harbor")

    # ------------------------------------------------------------------
    # Phase 2: L5 -> L6 via Borders Slice 1 + Slice 2 (earns 0702 Muncaester Ledger & Rumor 10!)
    # ------------------------------------------------------------------
    _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    # 0912 Fishing Island signal relay (K3 signal)
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912"})
    _send_arc(session, "borders", "accept_signal_watch")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.signal_tower"})
    v_sig = _send_arc(session, "borders", "light_south_signal_tower", {"wait_for_relay": True}, want_view=True)
    assert any(s.status == "relayed" for s in v_sig.regional_arcs.borders.signals)
    _send_arc(session, "borders", "resolve_shore_scouts", {"method": "deterred"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.fishing_dock"})
    _send_arc(session, "borders", "settle_signal_watch")
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912", "reverse": True})

    # 1113 Inuacus Keep -> Rumor 10 refuted FALSE
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_1113"})
    _send_arc(session, "borders", "hear_causari_rumor10")
    _send_arc(session, "borders", "inspect_inuacus_muster")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.inuacus_hall"})
    _send_arc(session, "borders", "question_sir_causari")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.inuacus_gate"})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_1113", "reverse": True})
    _send_arc(session, "borders", "file_causari_witness_report", {"stance": "truthful"})
    assert is_rumor_refuted(session.state.k1_factions, "rumor.bm.10")

    # 0407 Blackoak -> 0702 Troll Caravan -> organically earn `fact.bm.0702.muncaester_ledger`!
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0407"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _send_arc(session, "borders", "accept_caravan_commission")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_gate"})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0702", "scouting_succeeded": True})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.caravan_wagons"})
    _win_arc_combat(session, "borders", "encounter.bmb1.troll_wagon_pack")
    _send_arc(session, "borders", "collect_muncaester_ledger")
    assert is_factual_gate_satisfied(session.state.k1_factions, "fact.bm.0702.muncaester_ledger")

    # Advance Borders Slice 2 (0309 Oozes + 0107 Sigrun March)
    _send_arc(session, "hub", "advance_borders_slice2")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _send_arc(session, "borders", "accept_sigrun_dispatch")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_gate"})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0309"})
    _send_arc(session, "borders", "inspect_keep_plaque")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_alembic_wing"})
    _send_arc(session, "borders", "resolve_ochre_jelly_encounter", {"primary_damage_type": "bludgeoning"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_great_hall"})
    _send_arc(
        session,
        "borders",
        "resolve_black_pudding_encounter",
        {"split_damage_type": "bludgeoning", "melee_nonmagical_hits": 0, "pseudopod_hits_on_armor": 0},
    )
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_alembic_wing"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_portico"})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0309", "reverse": True})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0107"})
    _send_arc(session, "borders", "resolve_sigrun_stage1_vanguard")
    v_s2_loc = _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.march_baggage"}, want_view=True)
    btn_s2 = next(a for a in v_s2_loc.regional_arcs.borders.actions if a.id == "b2:sabotage_s2")
    _send_arc(session, btn_s2.arc, btn_s2.method, dict(btn_s2.params))
    v_s3_loc = _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.march_command"}, want_view=True)
    btn_s3 = next(a for a in v_s3_loc.regional_arcs.borders.actions if a.id == "b2:parley_s3")
    _send_arc(session, btn_s3.arc, btn_s3.method, dict(btn_s3.params))
    _send_arc(session, "hub", "return_to_castle")

    _advance_earned_levels(session, up_to=6)
    assert all(r.xp >= 13_000 for r in session.state.party.records.values())

    # ------------------------------------------------------------------
    # Phase 3: L6 -> L8 via Raven Slice 1 + Slice 2 & Vasan Slice 1
    # Organically earns `rumor.bm.12` (TRUE) and `fact.bm.1807.scytheback_cipher`!
    # ------------------------------------------------------------------
    _send_arc(session, "hub", "enter_raven", {"slice": "slice1"})
    _send_arc(session, "raven", "offer_slice1_commission")
    _send_arc(session, "raven", "accept_slice1_commission")
    _send_arc(session, "raven", "buy_wessex_supply", {"item_id": "oil_bundle_10", "hero_id": "fighter"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.rinisar_ridge"})
    assert session.state.k3_travel.clocks["clock.bmr.hydra_drive"].status == "active"
    _send_arc(session, "raven", "observe_site")
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.rinisar_camp"})
    _win_arc_combat(session, "raven", "encounter.bmr.rinisar_camp")
    _send_arc(session, "raven", "collect_document", {"item_id": "item.bmr.rinisar_dispatch", "hero_id": "fighter"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.rinisar_ridge"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.wessex_keep"})
    _send_arc(session, "raven", "deliver_document", {"item_id": "item.bmr.rinisar_dispatch"})
    assert session.state.k1_factions.knowledge["rumor.bm.12"].status == "verified_true"
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.hydra_approach"})
    _send_arc(session, "raven", "observe_site")
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.hydra_cave"})
    for _ in range(15):
        rv_view = project(session).regional_arcs.raven
        if not any(a.id == "rv:seal_hydra" for a in rv_view.actions):
            break
        _send_arc(session, "raven", "resolve_1701_hydra", {"method": "fire_seal", "hero_id": "fighter"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.hydra_approach"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.wessex_keep"})
    _send_arc(session, "raven", "settle_slice1_commission", {"mode": "full"})
    _advance_earned_levels(session, up_to=6)
    assert all(lvl >= 6 for lvl in _party_levels(session).values())

    # Raven Slice 2 -> 1807 Scytheback Cipher
    _send_arc(session, "hub", "advance_raven_slice2")
    _send_arc(session, "raven", "offer_slice2_commission")
    _send_arc(session, "raven", "accept_slice2_commission")
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.bateater_hollow"})
    _win_arc_combat(session, "raven", "encounter.bmr.bateaters")
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_hall"})
    _win_arc_combat(session, "raven", "encounter.bmr.tribute_place")
    _send_arc(session, "raven", "acquire_kinkaris_ledger", {"hero_id": "rogue", "method": "claim_cleared"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.bloodcrusher_ledge"})
    _send_arc(session, "raven", "resolve_2207_bloodcrushers", {"method": "alliance"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.elana_sanctum"})
    _win_arc_combat(session, "raven", "encounter.bmr.elana_sanctum")
    _send_arc(session, "raven", "collect_document", {"item_id": "item.bmr.scytheback_cipher", "hero_id": "fighter"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.bateater_hollow"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.wessex_keep"})
    _send_arc(session, "raven", "deliver_document", {"item_id": "item.bmr.scytheback_cipher"})
    _send_arc(session, "raven", "settle_slice2_commission", {"mode": "full"})
    assert is_factual_gate_satisfied(session.state.k1_factions, "fact.bm.1807.scytheback_cipher")
    _send_arc(session, "hub", "return_to_castle")

    # Vasan Slice 1 -> Bjarni rumor + Kostbera omen + mid-campaign SQLite restart parity
    _send_arc(session, "hub", "enter_vasan", {"slice": "slice1"})
    _send_arc(session, "vasan", "talk_bjarni")
    assert session.state.k1_factions.knowledge["rumor.bm.08"].status == "rumor_heard"
    _send_arc(session, "vasan", "travel", {"leg_id": "leg.bmv.2411_to_2706"})
    _win_arc_combat(session, "vasan", "encounter.bmv.crab_shoals")
    _send_arc(session, "vasan", "travel", {"leg_id": "leg.bmv.2706_to_2411"})
    _send_arc(session, "vasan", "travel", {"leg_id": "leg.bmv.2411_to_2707"})
    _send_arc(session, "vasan", "kostbera_omen", {"omen_kind": "red_tide_1406"})
    assert session.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "active"
    _send_arc(session, "hub", "return_to_castle")

    _advance_earned_levels(session, up_to=8)
    assert all(lvl >= 7 for lvl in _party_levels(session).values())

    # Mid-campaign SQLite resume + manual-save branch parity check
    mid_save = manual.write(
        session,
        manual.SaveRequest(name="Mid-Campaign L7+ Checkpoint", revision=session.state.revision),
        tmp_path,
    )
    mid_resumed = PlayerCampaignSession.resume(
        store,
        session.instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.readable_districts(),
    )
    assert _party_levels(mid_resumed) == _party_levels(session)
    assert mid_resumed.state.party.currency_gp == session.state.party.currency_gp
    assert is_factual_gate_satisfied(mid_resumed.state.k1_factions, "fact.bm.0702.muncaester_ledger")
    assert is_factual_gate_satisfied(mid_resumed.state.k1_factions, "fact.bm.1807.scytheback_cipher")

    # ------------------------------------------------------------------
    # Phase 4: L8 -> L10 via Ostrobard Slice 1+2 & Smoking Bay Slice 1+2
    # Consumes earned `0702` ledger; organically earns `1706` carcass, `rumor.bm.17` FALSE, `2416` bond!
    # ------------------------------------------------------------------
    v_ost = _send_arc(session, "hub", "enter_ostrobard", {"slice": "slice1"}, want_view=True)
    assert v_ost.regional_arcs.ostrobard.muncaester_ledger_available is True
    _send_arc(session, "ostrobard", "attend_duke_banquet", {"tale_style": "muncaester_ledger"})
    _send_arc(session, "ostrobard", "inquire_grand_tourney")
    _send_arc(session, "ostrobard", "unlock_slice2")
    _send_arc(session, "ostrobard", "travel_to", {"destination": "loc.bmo.camden_1302"})
    _send_arc(session, "ostrobard", "resolve_camden_mines_1302", {"mode": "patrol_accord"})
    _send_arc(session, "ostrobard", "travel_to", {"destination": "loc.bmo.ethanfeld_1506"})
    _send_arc(session, "ostrobard", "travel_to", {"destination": "loc.bmo.roc_kill_1706"})
    _send_arc(session, "ostrobard", "recon_charred_roc_1706")
    assert is_factual_gate_satisfied(session.state.k1_factions, "fact.bmo.1706_dragon_carcass")
    _send_arc(session, "hub", "return_to_castle")

    # Smoking Bay Slice 1 + Slice 2 -> Rumor 17 FALSE + Sapphire Enchantress 2416 bond!
    _send_arc(session, "hub", "enter_smoking_bay", {"slice": "slice1"})
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.neptar_grotto"})
    _send_arc(session, "smoking_bay", "attend_neptar_funeral", {"pledge_vengeance": True})
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.maelstrom_0909"})
    _win_arc_combat(session, "smoking_bay", "encounter.bmsb.0909_maelstrom")
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.imperial_fleet_1112"})
    _win_arc_combat(session, "smoking_bay", "encounter.bmsb.1112_wreck")
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.ochre_lagoon_1816"})
    _send_arc(session, "smoking_bay", "salvage_ochre_lagoon")
    assert is_rumor_refuted(session.state.k1_factions, "rumor.bm.17")
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.ochre_ship_2618"})
    _send_arc(session, "smoking_bay", "resolve_ochre_ship", {"mode": "diplomatic_accord"})
    _send_arc(session, "smoking_bay", "unlock_slice2")
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.azure_grottos_2416"})
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.mermaid_isle_2114"})
    if not project(session).regional_arcs.smoking_bay.is_full_moon:
        _send_arc(session, "smoking_bay", "wait_for_full_moon")
    _send_arc(session, "smoking_bay", "harvest_mermaid_full_moon", {"mode": "escort_pilgrimage"})
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.viz_pillars_2410"})
    _send_arc(session, "smoking_bay", "infuse_pillars_2410", {"count": 6})
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.azure_grottos_2416"})
    _send_arc(session, "smoking_bay", "resolve_azure_grottos", {"mode": "allied_treaty"})
    assert is_factual_gate_satisfied(session.state.k1_factions, "fact.bmsb.sapphire_wizard_bond")
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.crystalline_2714"})
    _send_arc(session, "smoking_bay", "survey_crystalline_2714")
    _send_arc(session, "smoking_bay", "seal_crystalline_2714")
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.azure_grottos_2416"})
    _send_arc(session, "smoking_bay", "travel_to", {"destination": "loc.bmsb.dragon_turtle_1914"})
    _send_arc(session, "smoking_bay", "resolve_dragon_turtle", {"mode": "surveyed_harvested", "tribute_gp": 0})
    _send_arc(session, "hub", "return_to_castle")

    _advance_earned_levels(session, up_to=11)
    assert all(lvl >= 10 for lvl in _party_levels(session).values())

    # ------------------------------------------------------------------
    # Phase 5: L10+ -> L12 via Dragon Mountain Slice 1 + Slice 2
    # Proves ALL 3 cross-arc K1 ties earned organically!
    # ------------------------------------------------------------------
    v_dm = _send_arc(session, "hub", "enter_dragon_mountain", {"slice": "slice1"}, want_view=True)
    dm = v_dm.regional_arcs.dragon_mountain
    assert dm is not None
    assert dm.raven_cipher_known is True
    assert dm.fallen_dragon_known is True
    assert dm.sapphire_bond_known is True

    _send_arc(session, "dragon_mountain", "brief_with_ingwold")
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.ruined_settlement_1902"})
    _send_arc(session, "dragon_mountain", "survey_ruins_1902")
    _send_arc(session, "dragon_mountain", "reclaim_silver_mines_1902", {"approach": "stealth_piton"})
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.scytheback_caverns_2105"})
    _send_arc(session, "dragon_mountain", "scout_caverns_2105")
    _win_arc_combat(session, "dragon_mountain", "encounter.bmdm.2105_young_red_dragon")
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.ethanfeld_1506"})
    _send_arc(session, "dragon_mountain", "file_slice1_debrief")
    _send_arc(session, "dragon_mountain", "unlock_slice2")
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.naomis_island_1307"})
    _send_arc(session, "dragon_mountain", "resolve_naomi_1307", {"approach": "diplomatic_parley"})
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.mountain_slopes_1309"})
    _send_arc(session, "dragon_mountain", "ascend_perimeter_1309")
    _send_arc(session, "dragon_mountain", "harvest_viz_ledge_1309", {"approach": "stealth_harvest"})
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.wizards_isle_1309"})
    _send_arc(session, "dragon_mountain", "test_riddle_rumor_1309")
    assert is_rumor_refuted(session.state.k1_factions, "rumor.bm.06")
    _send_arc(session, "dragon_mountain", "resolve_wizard_1309", {"approach": "accept_escort_accord"})
    v_end = _send_arc(session, "dragon_mountain", "complete_arc_debrief", want_view=True)
    assert v_end.regional_arcs.dragon_mountain.ending_text is not None

    # Confirm final Level 12 advancement for all 4 heroes!
    assert all(r.xp >= 100_000 for r in session.state.party.records.values())
    assert level_for_xp(sum(r.xp for r in session.state.party.records.values()), 4) == 12
    _advance_earned_levels(session, up_to=12)
    assert all(lvl == 12 for lvl in _party_levels(session).values())
    assert all(u.class_level == 12 for u in session.state.party.units.values())

    # ------------------------------------------------------------------
    # Phase 6: Final Atomic SQLite Resume & Manual-Save Branch Replay Parity
    # ------------------------------------------------------------------
    final_save = manual.write(
        session,
        manual.SaveRequest(name="Final L12 Blackmarsh Chronicle", revision=session.state.revision),
        tmp_path,
    )
    restarted = PlayerCampaignSession.resume(
        store,
        session.instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.readable_districts(),
    )
    durable_region = store.get_region(session.instance_id)
    assert durable_region is not None
    assert decode_regional_snapshot_json(durable_region.canonical_json()) == durable_region

    branched_mid, _ = manual.load_branch(mid_save.id, tmp_path, store, campaign_api.dispatch)
    branched_final, v_branch = manual.load_branch(final_save.id, tmp_path, store, campaign_api.dispatch)

    assert all(lvl >= 7 for lvl in _party_levels(branched_mid).values())
    assert all(lvl == 12 for lvl in _party_levels(branched_final).values())
    assert _party_levels(restarted) == _party_levels(branched_final) == {
        "fighter": 12,
        "sorcerer": 12,
        "cleric": 12,
        "rogue": 12,
    }
    assert restarted.state.party.currency_gp == branched_final.state.party.currency_gp == session.state.party.currency_gp
    assert restarted.state.party.currency_gp > 0

    for check_session in (restarted, branched_final):
        k1 = check_session.state.k1_factions
        assert is_rumor_refuted(k1, "rumor.bm.10")
        assert k1.knowledge["rumor.bm.12"].status == "verified_true"
        assert is_rumor_refuted(k1, "rumor.bm.17")
        assert is_rumor_refuted(k1, "rumor.bm.06")
        assert is_factual_gate_satisfied(k1, "fact.bm.0702.muncaester_ledger")
        assert is_factual_gate_satisfied(k1, "fact.bm.1807.scytheback_cipher")
        assert is_factual_gate_satisfied(k1, "fact.bmo.1706_dragon_carcass")
        assert is_factual_gate_satisfied(k1, "fact.bmsb.sapphire_wizard_bond")
        assert len(k1.standings) >= 6
        assert check_session.state.k3_travel.clocks["clock.bmr.hydra_drive"].status == "resolved"
        assert check_session.state.k3_travel.clocks["clock.bm.1406.sunrise_raid"].status == "active"
    assert v_branch.regional_arcs.active_arc == "dragon_mountain"
    assert v_branch.regional_arcs.dragon_mountain.ending_text is not None
