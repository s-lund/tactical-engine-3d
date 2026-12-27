"""Live integrated tests for Blackmarsh — Raven Pressure & Resistance (Slice 1 + Slice 2).

Exercises normal `PlayerCampaignSession`, `campaign_api.dispatch`, Schema-13 `k1_factions` &
`k3_travel`, Wessex Fire-gear shop -> shared 3D `GameSession` combat consumables, exact SRD 5.2
Hydra + X1 commanders, bounded large-force levers (1911/2109/2207/1807), button parameter audits,
and `manual.write` / `manual.load_branch` round-trip persistence.
"""
from __future__ import annotations

import inspect
import random

import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
import campaign_packages
from adventure import district_state as d
from adventure.campaign_store import CampaignStore
from adventure.raven_operations import RavenCampaignSession
from campaign_arcs import (
    _arc_store,
    concede_active_arc_combat,
    project_regional_arcs,
    settle_active_arc_combat_if_done,
)
from campaign_player import PlayerCampaignSession, project
from models import CharacterDraft, DecideAction, InitiativeOrderAction, SettleCombatAction, SettleMoveAction
from srd.character import finalize_character, unit_from_character
from srd.creatures_raven import get_hydra_state
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended


def _make_l6_campaign(tmp_path, *, seed: int = 616):
    store = CampaignStore(tmp_path)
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
        rec.class_level = 6
        rec.subclass = subclass
        rec.hp = rec.hp_max = 60 if cls_id == "fighter" else 48
        rec.xp = 14000
        rec.gold_gp = 650 if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=hid)
            rec.spell_selection = recommended(
                cls_id,
                level=6,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = 6
        records[hid] = rec
        u = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        u.hp = u.hp_max = rec.hp_max
        units[hid] = u
    party = d.Party(records=records, units=units, currency_gp=650, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="L6 Ostrobard Relief",
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )
    return session, store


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


def _send_arc(session, arc: str, method: str, params: dict | None = None):
    req = m.IntentRequest(
        revision=session.state.revision,
        intent=m.RegionalArcIntent(type="regional_arc", arc=arc, method=method, params=params or {}),
    )
    manual.record_event(session, req, campaign_api.dispatch)
    return project(session)


def _audit_raven_buttons(view) -> None:
    rv = view.regional_arcs.raven
    if rv is None:
        return
    for btn in [*rv.travel_legs, *rv.actions]:
        if btn.arc != "raven" or btn.method == "start_tactical_combat":
            continue
        fn = getattr(RavenCampaignSession, btn.method, None)
        assert fn is not None, f"Missing method on RavenCampaignSession: {btn.method}"
        sig = inspect.signature(fn)
        has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values())
        if not has_varkw:
            for pname in btn.params:
                assert pname in sig.parameters, f"Invalid param {pname} for {btn.method}"


def test_raven_slice1_hydra_crisis_fire_shop_3d_combat_and_withdrawal(tmp_path):
    session, store = _make_l6_campaign(tmp_path)

    # Castle Hub advertises Raven cleanly alongside Borders & Legacy
    hub_view = project_regional_arcs(session)
    assert any(h.method == "enter_raven" for h in hub_view.hub_hooks)
    assert "blackmarsh_raven_slice1" in {o.id for o in hub_view.available_arcs}
    assert "blackmarsh_raven_slice2" in {o.id for o in hub_view.available_arcs}

    # Enter Raven at 1602 Wessex Keep
    v = _send_arc(session, "hub", "enter_raven", {"slice": "slice1"})
    rv = v.regional_arcs.raven
    assert rv is not None and rv.location_id == "loc.bmr.wessex_keep"
    assert rv.hydra_drive_status == "dormant"
    assert session.state.k3_travel.clocks["clock.bmr.hydra_drive"].status == "dormant"
    _audit_raven_buttons(v)

    # Offer & accept Bedewald's charter, then buy exact SRD 5.2 Fire gear & healing supplies!
    v = _send_arc(session, "raven", "offer_slice1_commission")
    v = _send_arc(session, "raven", "accept_slice1_commission")
    v = _send_arc(session, "raven", "buy_wessex_supply", {"item_id": "oil_bundle_10", "hero_id": "hero-fighter"})
    v = _send_arc(session, "raven", "buy_wessex_supply", {"item_id": "torch_bundle_10", "hero_id": "hero-fighter"})
    v = _send_arc(session, "raven", "buy_wessex_supply", {"item_id": "alchemists_fire", "hero_id": "hero-fighter"})
    v = _send_arc(session, "raven", "buy_wessex_supply", {"item_id": "potion_of_healing", "hero_id": "hero-fighter"})
    rv = v.regional_arcs.raven
    assert rv.shared_consumables["item.oil_flask"] == 10
    assert rv.shared_consumables["item.torch"] == 10
    assert rv.shared_consumables["item.alchemists_fire"] == 1
    assert rv.shared_consumables["item.potion_healing"] == 1
    assert len(session.state.party.records["hero-fighter"].stash) <= 4

    # Travel to 1905 Ridge -> hook-triggered Hydra Drive clock begins ticking!
    v = _send_arc(session, "raven", "travel", {"destination": "loc.bmr.rinisar_ridge"})
    assert session.state.k3_travel.clocks["clock.bmr.hydra_drive"].status == "active"
    v = _send_arc(session, "raven", "observe_site")
    v = _send_arc(session, "raven", "travel", {"destination": "loc.bmr.rinisar_camp"})
    _audit_raven_buttons(v)

    # Live 3D battle at 1905 Rinisar's Camp -> Rinisar Anothil (CR 4, 58 HP) + Raven detachment!
    v = _send_arc(session, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.rinisar_camp"})
    game_1905 = session._arc_combat.game
    _confirm_and_clear_pending(game_1905)
    rinisar = next(u for u in game_1905.units.values() if u.stat_block == "rinisar_anothil")
    assert rinisar.name == "Rinisar Anothil"
    assert rinisar.hp_max == 58 and rinisar.species_id == "elf"
    for u in game_1905.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    game_1905._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True
    v_cleared_1905 = project(session)
    assert "rinisar" not in {p.id for p in v_cleared_1905.regional_arcs.raven.portraits}
    assert not any("mud-booted hirelings" in msg for msg in v_cleared_1905.regional_arcs.raven.messages)

    v = _send_arc(session, "raven", "collect_document", {"item_id": "item.bmr.rinisar_dispatch", "hero_id": "hero-fighter"})
    v = _send_arc(session, "raven", "travel", {"destination": "loc.bmr.rinisar_ridge"})
    v = _send_arc(session, "raven", "travel", {"destination": "loc.bmr.hydra_approach"})
    v = _send_arc(session, "raven", "travel", {"destination": "loc.bmr.hydra_cave"})
    assert session.state.k3_travel.clocks["clock.bmr.hydra_drive"].status == "resolved"

    # Launch live 3D 1701 Hydra Cave battle -> verify unmodified SRD 5.2 Hydra & Wessex Fire Gear!
    v = _send_arc(session, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.hydra_cave"})
    game_hydra = session._arc_combat.game
    _confirm_and_clear_pending(game_hydra)
    hydra = next(u for u in game_hydra.units.values() if u.stat_block == "hydra")
    assert hydra.hp_max == 184 and hydra.footprint_w == 3 and hydra.footprint_h == 3
    assert get_hydra_state(hydra).living_heads == 5
    fighter_arena = game_hydra.units["hero-fighter"]
    assert fighter_arena.feature_uses["oil_flask"] == 10
    assert fighter_arena.feature_uses["alchemists_fire"] == 1
    assert fighter_arena.carried_light.get("item") == "torch"

    # Exercise 1-round tactical withdrawal from Hydra Cave!
    _send_arc(session, "raven", "retreat_active_combat")
    assert session._arc_combat is None
    assert project_regional_arcs(session).raven.location_id == "loc.bmr.hydra_approach"

    # Re-enter cave, finish Hydra with Fire applied, return to Wessex Keep & settle Full Slice 1!
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.hydra_cave"})
    _send_arc(session, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.hydra_cave"})
    game_hydra2 = session._arc_combat.game
    _confirm_and_clear_pending(game_hydra2)
    hydra2 = next(u for u in game_hydra2.units.values() if u.stat_block == "hydra")
    game_hydra2._push_log("damage", actor="Bram", text="Torch & Fire Bolt sear the Marsh Hydra!")
    hydra2.hp = 0
    hydra2.dead = True
    game_hydra2._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True

    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.hydra_approach"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.wessex_keep"})
    _send_arc(session, "raven", "deliver_document", {"item_id": "item.bmr.rinisar_dispatch"})
    v = _send_arc(session, "raven", "settle_slice1_commission", {"mode": "full"})
    rv = v.regional_arcs.raven
    assert rv.quests["quest.bmr.hydra_crisis"] == "full"
    assert rv.rumor12_status == "verified_true"
    assert session.state.k1_factions.knowledge["rumor.bm.12"].status == "verified_true"
    assert session.state.k1_factions.knowledge["fact.bm.1905.hydra_plot_broken"].status == "verified_true"
    assert session.state.k1_factions.knowledge["rumor.bm.13"].status == "unheard"
    assert session.state.k1_factions.standings["faction.bm.raven"].tier == "hostile"
    assert session.state.k1_factions.standings["faction.bm.greywood_court"].reputation >= 0
    assert rv.can_advance_slice2 is True


def test_raven_slice2_three_lever_hq_bounded_forces_and_save_reload(tmp_path):
    session, store = _make_l6_campaign(tmp_path)
    for hid in session.state.party.records:
        session.state.party.records[hid].class_level = 9
        session.state.party.units[hid].class_level = 9
        session.state.party.units[hid].dexterity = 20
        session.state.party.units[hid].strength = 20
        session.state.party.units[hid].charisma = 20

    _send_arc(session, "hub", "enter_raven", {"slice": "slice2"})
    _send_arc(session, "raven", "offer_slice2_commission")
    _send_arc(session, "raven", "accept_slice2_commission")

    # 1911 Bateater Hollow: verify bounded 7-foe skirmish (NEVER 105 Orcs!)
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.bateater_hollow"})
    _send_arc(session, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.bateaters"})
    _confirm_and_clear_pending(session._arc_combat.game)
    enemies_1911 = [u for u in session._arc_combat.game.units.values() if u.controller == "ai"]
    assert len(enemies_1911) == 7
    assert session.state.k3_travel.large_forces["force.bmr.bateaters_1911"].nominal_force_size == 105
    for u in enemies_1911:
        u.hp = 0
        u.dead = True
    session._arc_combat.game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True

    # 2109 Tribute Place -> clear Kinkaris cleanly in live 3D arena + collect Double-Ledger!
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_hall"})
    _send_arc(session, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.tribute_place"})
    _confirm_and_clear_pending(session._arc_combat.game)
    enemies_2109 = [u for u in session._arc_combat.game.units.values() if u.controller == "ai"]
    kink = next(u for u in enemies_2109 if u.stat_block == "kinkaris")
    assert kink.species_id == "orc" and kink.feature_uses["parry_ac_bonus"] == 3
    for u in enemies_2109:
        u.hp = 0
        u.dead = True
    session._arc_combat.game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True
    _send_arc(session, "raven", "acquire_kinkaris_ledger", {"hero_id": "hero-rogue", "method": "claim_cleared"})
    assert session.state.k1_factions.knowledge["fact.bm.2109.kinkaris_skimming"].status == "verified_true"

    # 2207 Bloodcrushers -> Diplomatic Alliance via Kinkaris proof (NEVER 243 Orcs!)
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.bloodcrusher_ledge"})
    v = _send_arc(session, "raven", "resolve_2207_bloodcrushers", {"method": "alliance"})
    assert v.regional_arcs.raven.suduk_allied is True
    assert session.state.k3_travel.large_forces["force.bmr.bloodcrushers_2207"].outcome == "allied"

    # 1807 Raven Sanctuary -> Complete all 3 HQ levers deterministically via stockade!
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.raven_stockade"})
    for step_id in ("smuggle_iron", "cut_overseer_chains", "rig_watch_bell"):
        # Retry with seeded RNG if random check misses cleanly in isolated test
        for _ in range(15):
            cur = project_regional_arcs(session).raven
            if not any(b.id == f"rv:revolt:{step_id}" for b in cur.actions):
                break
            _send_arc(session, "raven", "advance_slave_uprising", {"step_id": step_id, "hero_id": "hero-fighter" if step_id == "cut_overseer_chains" else "hero-rogue"})
    _send_arc(session, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    for _ in range(15):
        cur = project_regional_arcs(session).raven
        if cur.raven_council_split:
            break
        _send_arc(session, "raven", "split_raven_commanders", {"hero_id": "hero-cleric"})

    # Reload via manual save & branch to guarantee full persistence BEFORE & AFTER Elana fight!
    save_summary = manual.write(session, manual.SaveRequest(name="Raven 3-Lever Ready", revision=session.state.revision), tmp_path)
    branched, bview = manual.load_branch(save_summary.id, tmp_path, store, campaign_api.dispatch)
    rv_branch = bview.regional_arcs.raven
    assert rv_branch is not None
    _audit_raven_buttons(bview)

    # Travel to Sanctum -> Launch bounded 3-Lever Elana fight (Elana + 1 Blade, never 158 Elves!)
    _send_arc(branched, "raven", "travel", {"destination": "loc.bmr.elana_sanctum"})
    _send_arc(branched, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.elana_sanctum"})
    _confirm_and_clear_pending(branched._arc_combat.game)
    enemies_1807 = [u for u in branched._arc_combat.game.units.values() if u.controller == "ai"]
    elana = next(u for u in enemies_1807 if u.stat_block == "autarch_elana")
    assert elana.hp_max == 142 and elana.species_id == "elf"
    assert len(enemies_1807) <= 5
    for u in enemies_1807:
        u.hp = 0
        u.dead = True
    branched._arc_combat.game._check_combat_over()
    assert settle_active_arc_combat_if_done(branched) is True

    _send_arc(branched, "raven", "collect_document", {"item_id": "item.bmr.scytheback_cipher", "hero_id": "hero-fighter"})
    _send_arc(branched, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    _send_arc(branched, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(branched, "raven", "travel", {"destination": "loc.bmr.bateater_hollow"})
    _send_arc(branched, "raven", "travel", {"destination": "loc.bmr.wessex_keep"})
    _send_arc(branched, "raven", "deliver_document", {"item_id": "item.bmr.scytheback_cipher"})
    final_v = _send_arc(branched, "raven", "settle_slice2_commission", {"mode": "full"})

    assert final_v.regional_arcs.raven.quests["quest.bmr.raven_resistance"] == "full_combat"
    assert branched.state.k1_factions.knowledge["fact.bm.1807.scytheback_cipher"].status == "verified_true"
    assert branched.state.k1_factions.knowledge["rumor.bm.13"].status == "unheard"

    # Also test defeat -> accept defeat concession path cleanly recovers without softlocking.
    concede_sess, _ = _make_l6_campaign(tmp_path / "concede")
    _send_arc(concede_sess, "hub", "enter_raven", {"slice": "slice1"})
    _send_arc(concede_sess, "raven", "offer_slice1_commission")
    _send_arc(concede_sess, "raven", "accept_slice1_commission")
    _send_arc(concede_sess, "raven", "travel", {"destination": "loc.bmr.hydra_approach"})
    _send_arc(concede_sess, "raven", "travel", {"destination": "loc.bmr.hydra_cave"})
    _send_arc(concede_sess, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.hydra_cave"})
    for u in concede_sess._arc_combat.game.units.values():
        if u.controller == "player":
            u.hp = 0
            u.dead = True
    concede_active_arc_combat(concede_sess, confirmed=True, expected_revision=concede_sess.state.revision)
    assert all(u.hp >= 1 and not u.dead for u in concede_sess.state.party.units.values())


def test_raven_bespoke_scenes_variants_and_portraits_wired(tmp_path):
    from campaign_arcs import RAVEN_HQ_MAP_URL, RAVEN_MAP_URL, RAVEN_PORTRAITS, RAVEN_SCENES

    assert all(url.startswith("/assets/scenes/blackmarsh_raven/") for url in RAVEN_SCENES.values())
    assert len(set(RAVEN_SCENES.values())) == len(RAVEN_SCENES)
    assert {
        "bedewald", "rinisar", "hydra", "bateater_elder",
        "kinkaris", "suduk", "gmung", "tarn", "elana",
    } <= set(RAVEN_PORTRAITS)

    sess, _ = _make_l6_campaign(tmp_path / "art")
    for hid in sess.state.party.records:
        sess.state.party.records[hid].class_level = 9
        sess.state.party.units[hid].class_level = 9
    v_hub = _send_arc(sess, "hub", "enter_raven", {"slice": "slice2"})
    assert v_hub.regional_arcs.raven.scene_url == "/assets/scenes/blackmarsh_raven/wessex_keep-v1.png"
    assert v_hub.regional_arcs.raven.map_url == RAVEN_MAP_URL
    assert any(p.url == "/assets/sprites/portraits/bedewald_atheling/bedewald_atheling_portrait.png" for p in v_hub.regional_arcs.raven.portraits)

    _send_arc(sess, "raven", "offer_slice2_commission")
    _send_arc(sess, "raven", "accept_slice2_commission")
    v_1911 = _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.bateater_hollow"})
    assert v_1911.regional_arcs.raven.scene_url == "/assets/scenes/blackmarsh_raven/bateater_hollow-v1.png"
    assert any(p.id == "bateater_elder" and p.url.endswith("bateater_elder_portrait.png") for p in v_1911.regional_arcs.raven.portraits)

    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    v_ravines = _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    assert v_ravines.regional_arcs.raven.scene_url == "/assets/scenes/blackmarsh_raven/raven_ravines-v1.png"
    assert v_ravines.regional_arcs.raven.map_url == RAVEN_HQ_MAP_URL

    v_stockade = _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.raven_stockade"})
    assert v_stockade.regional_arcs.raven.scene_url == "/assets/scenes/blackmarsh_raven/raven_stockade-v1.png"
    assert any(p.id == "tarn" and p.url.endswith("tarn_portrait.png") for p in v_stockade.regional_arcs.raven.portraits)


def test_raven_1905_sabotage_button_uses_party_oil_stores(tmp_path):
    """Regression: buying oil as lead_hero lets rogue execute rv:sabotage_split from shared Wessex stores."""
    sess, _ = _make_l6_campaign(tmp_path / "oil_sabotage", seed=6)
    _send_arc(sess, "hub", "enter_raven", {"slice": "slice1"})
    _send_arc(sess, "raven", "offer_slice1_commission")
    _send_arc(sess, "raven", "accept_slice1_commission")
    v_shop = _send_arc(sess, "raven", "buy_wessex_supply", {"item_id": "oil_bundle_10", "hero_id": "hero-fighter"})
    assert v_shop.regional_arcs.raven.shared_consumables["item.oil_flask"] == 10
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.rinisar_ridge"})
    v_camp = _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.rinisar_camp"})
    btn = next(a for a in v_camp.regional_arcs.raven.actions if a.id == "rv:sabotage_split")
    assert btn.params["method"] == "oil_fire"
    assert btn.params["hero_id"] == "hero-rogue"
    v_split = _send_arc(sess, btn.arc, btn.method, dict(btn.params))
    assert v_split.regional_arcs.raven.scene_url == "/assets/scenes/blackmarsh_raven/rinisar_camp_split-v1.png"
    assert v_split.regional_arcs.raven.shared_consumables["item.oil_flask"] == 9


def test_raven_1701_fire_seal_advances_rng_and_seals_hydra_cave(tmp_path):
    """Regression: Raven apply_command must use & return campaign rng_state so DC 15 Athletics retries advance RNG."""
    sess, _ = _make_l6_campaign(tmp_path / "fire_seal_rng", seed=6)
    _send_arc(sess, "hub", "enter_raven", {"slice": "slice1"})
    _send_arc(sess, "raven", "offer_slice1_commission")
    _send_arc(sess, "raven", "accept_slice1_commission")
    _send_arc(sess, "raven", "buy_wessex_supply", {"item_id": "oil_bundle_10", "hero_id": "hero-fighter"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.rinisar_ridge"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.rinisar_camp"})
    _send_arc(sess, "raven", "sabotage_1905_camp", {"hero_id": "hero-rogue", "method": "oil_fire", "mode": "full_rout"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.rinisar_ridge"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.wessex_keep"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.hydra_approach"})
    v_cave = _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.hydra_cave"})
    v_cur = v_cave
    for _ in range(10):
        seal_btn = next((a for a in v_cur.regional_arcs.raven.actions if a.id == "rv:seal_hydra"), None)
        if seal_btn is None:
            break
        v_cur = _send_arc(sess, seal_btn.arc, seal_btn.method, dict(seal_btn.params))
    assert v_cur.regional_arcs.raven.scene_url == "/assets/scenes/blackmarsh_raven/hydra_cave_sealed-v1.png"
    assert v_cur.regional_arcs.raven.shared_consumables["item.oil_flask"] < 9
    assert "hydra" not in {p.id for p in v_cur.regional_arcs.raven.portraits}


def test_raven_polish_faction_multiplier_portraits_post_victory_text_and_part2_dead_end(tmp_path):
    """Verify Raven server polish: Ostrobard vendor multiplier, cleared boss portraits, no pre-combat taunts, and Part 2 dead-end gate."""
    sess, _ = _make_l6_campaign(tmp_path / "raven_polish", seed=19)
    for hid in sess.state.party.records:
        sess.state.party.records[hid].class_level = 9
        sess.state.party.units[hid].class_level = 9

    # Standalone Slice 2 entry starts with Ostrobards at Cordial (+25) -> 0.90 Wessex vendor multiplier
    v = _send_arc(sess, "hub", "enter_raven", {"slice": "slice2"})
    rv = v.regional_arcs.raven
    ostro_row = next(f for f in rv.factions if f.faction_id == "faction.bm.ostrobards")
    assert ostro_row.tier == "cordial"
    assert ostro_row.price_multiplier == 0.90
    raven_row = next(f for f in rv.factions if f.faction_id == "faction.bm.raven")
    assert raven_row.price_multiplier == 1.30

    _send_arc(sess, "raven", "offer_slice2_commission")
    _send_arc(sess, "raven", "accept_slice2_commission")
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.bateater_hollow"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    v_ravines = _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    # Part-2-only party cannot enter dead-end rinisar_ridge whose other exits require s1!
    ridge_leg = next(leg for leg in v_ravines.regional_arcs.raven.travel_legs if leg.id == "rv_travel:loc.bmr.rinisar_ridge")
    assert ridge_leg.enabled is False
    assert "Wessex Hydra Charter" in (ridge_leg.reason or "")

    # Win Tribute Hall combat -> Kinkaris portrait drops & no pre-combat taunt prepended
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.tribute_hall"})
    _send_arc(sess, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.tribute_place"})
    _confirm_and_clear_pending(sess._arc_combat.game)
    for u in sess._arc_combat.game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    sess._arc_combat.game._check_combat_over()
    assert settle_active_arc_combat_if_done(sess) is True
    v_hall = project(sess)
    assert "kinkaris" not in {p.id for p in v_hall.regional_arcs.raven.portraits}
    assert not any("Put that red ledger shut" in msg for msg in v_hall.regional_arcs.raven.messages)

    # Claim ledger from cleared vault -> no pre-combat taunt from dead Kinkaris
    v_ledger = _send_arc(sess, "raven", "acquire_kinkaris_ledger", {"hero_id": "hero-rogue", "method": "claim_cleared"})
    assert not any("Put that red ledger shut" in msg for msg in v_ledger.regional_arcs.raven.messages)

    # Win Elana Sanctum combat -> Elana portrait drops & no pre-combat taunt prepended
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.elana_sanctum"})
    _send_arc(sess, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.elana_sanctum"})
    _confirm_and_clear_pending(sess._arc_combat.game)
    for u in sess._arc_combat.game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    sess._arc_combat.game._check_combat_over()
    assert settle_active_arc_combat_if_done(sess) is True
    v_sanctum = project(sess)
    assert "elana" not in {p.id for p in v_sanctum.regional_arcs.raven.portraits}
    assert not any("Two thousand years of Raven lineage" in msg for msg in v_sanctum.regional_arcs.raven.messages)

    # Return to Wessex Keep and settle Slice 2 Full -> Ostrobards reach Allied (+55) -> 0.85 multiplier!
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.raven_ravines"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.tribute_gate"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.bateater_hollow"})
    _send_arc(sess, "raven", "travel", {"destination": "loc.bmr.wessex_keep"})
    v_settled = _send_arc(sess, "raven", "settle_slice2_commission", {"mode": "full"})
    ostro_allied = next(f for f in v_settled.regional_arcs.raven.factions if f.faction_id == "faction.bm.ostrobards")
    assert ostro_allied.tier == "allied"
    assert ostro_allied.price_multiplier == 0.85


