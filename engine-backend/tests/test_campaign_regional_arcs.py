"""Integration tests for normal Blackmarsh campaign registration of Borders (Slice 1+2) & Legacy (Slice 1).

Verifies:
- `campaign_packages.optional_arc_packages()` keeps frozen `registered_districts()` intact.
- Normal `PlayerCampaignSession` + `campaign_api.dispatch` executes Borders Slice 1 -> Slice 2
  and Atacyl's Legacy Slice 1 (including `loc.bm.temple` & `loc.bmu.gate` hub hooks).
- Live 3D tactical combat launch/settle/retreat (`start_tactical_combat`, `retreat_active_combat`)
  with unmodified SRD 5.2 Trolls, Darkheart, Wraiths, opened sun-shutters & Coven Marsh-Ward.
- Schema-13 `State9` + `ArcStore` persistence across true `PlayerCampaignSession.resume` AND
  `campaign_manual_saves.write` / `load_branch`.
"""
from __future__ import annotations

import campaign_api
import campaign_api_models as m
import campaign_manual_saves as manual
import campaign_packages
from adventure import district_state as d
from adventure.campaign_store import CampaignStore
from adventure.k1_factions import is_rumor_refuted
from campaign_arcs import project_regional_arcs, settle_active_arc_combat_if_done
from campaign_player import PlayerCampaignSession, project
from srd.character import unit_from_character
from test_district import heroes


def _make_l5_campaign(tmp_path):
    from models import CharacterDraft
    from srd.character import finalize_character
    from srd.magic_initiate import owned_spell_ids
    from srd.spell_access import recommended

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
        rec.class_level = 5
        rec.subclass = subclass
        rec.hp = rec.hp_max = max(rec.hp_max, 48 if cls_id == "fighter" else 38)
        rec.xp = 6500
        rec.gold_gp = 600 if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=hid)
            rec.spell_selection = recommended(
                cls_id,
                level=5,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = 5
        records[hid] = rec
        u = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        u.hp = u.hp_max = rec.hp_max
        units[hid] = u
    party = d.Party(records=records, units=units, currency_gp=600, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="L5 Blackmarsh Vanguard",
        districts=campaign_packages.registered_districts(),
    )
    return session, store


def _send_arc(session, arc: str, method: str, params: dict | None = None):
    req = m.IntentRequest(
        revision=session.state.revision,
        intent=m.RegionalArcIntent(type="regional_arc", arc=arc, method=method, params=params or {}),
    )
    manual.record_event(session, req, campaign_api.dispatch)
    return project(session)


def test_optional_arc_packages_preserve_frozen_districts():
    assert [p.id for p in campaign_packages.registered_districts()] == [
        "blackmarsh_undercastle",
        "blackmarsh_undercastle_l2",
        "blackmarsh_botanical",
    ]
    arcs = campaign_packages.optional_arc_packages()
    assert [a["id"] for a in arcs] == [
        "blackmarsh_borders_slice1",
        "blackmarsh_borders_slice2",
        "blackmarsh_legacy_slice1",
        "blackmarsh_raven_slice1",
        "blackmarsh_raven_slice2",
        "blackmarsh_vasan_slice1",
        "blackmarsh_vasan_slice2",
        "blackmarsh_smoking_bay_slice1",
        "blackmarsh_smoking_bay_slice2",
        "blackmarsh_ostrobard_slice1",
        "blackmarsh_ostrobard_slice2",
        "blackmarsh_dragon_mountain_slice1",
        "blackmarsh_dragon_mountain_slice2",
        "blackmarsh_western_wilds_slice1",
        "blackmarsh_western_wilds_slice2",
        "blackmarsh_southern_frontier_slice1",
        "blackmarsh_southern_frontier_slice2",
        "blackmarsh_greywoods_shire_slice1",
        "blackmarsh_greywoods_shire_slice2",
        "blackmarsh_northeast_wilds_slice1",
        "blackmarsh_northeast_wilds_slice2",
        "blackmarsh_castle_intrigue_slice1",
        "blackmarsh_castle_intrigue_slice2",
    ]
    assert all(a["optional_entry"] is True for a in arcs)


def test_borders_slice1_to_slice2_live_troll_combat_restart_and_manual_save(tmp_path):
    session, store = _make_l5_campaign(tmp_path)
    view0 = project(session)
    assert view0.regional_arcs is not None
    assert view0.regional_arcs.active_arc == "none"
    assert len(view0.regional_arcs.available_arcs) == 23

    # Enter Borders Slice 1 from Castle Blackmarsh hub.
    v = _send_arc(session, "hub", "enter_borders", {"slice": "slice1"})
    assert v.regional_arcs is not None
    assert v.regional_arcs.active_arc == "borders"
    assert v.regional_arcs.borders is not None
    assert v.regional_arcs.borders.location_id == "loc.bm.harbor"
    assert v.regional_arcs.borders.scene_url.startswith("/assets/scenes/blackmarsh_borders/")

    # 0912 Fishing Island: travel -> accept watch -> move to tower -> light & relay signal -> deter scouts -> settle.
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912"})
    _send_arc(session, "borders", "accept_signal_watch")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.signal_tower"})
    v_sig = _send_arc(session, "borders", "light_south_signal_tower", {"wait_for_relay": True})
    assert any(s.status == "relayed" for s in v_sig.regional_arcs.borders.signals)
    _send_arc(session, "borders", "resolve_shore_scouts", {"method": "deterred"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.fishing_dock"})
    _send_arc(session, "borders", "settle_signal_watch")
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912", "reverse": True})

    # 1113 Inuacus Keep: investigate & question Sir Causari, then return to Castle Blackmarsh Harbor to file witness report!
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_1113"})
    _send_arc(session, "borders", "hear_causari_rumor10")
    _send_arc(session, "borders", "inspect_inuacus_muster")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.inuacus_hall"})
    _send_arc(session, "borders", "question_sir_causari")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.inuacus_gate"})
    v_harbor = _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_1113", "reverse": True})
    assert any(a.id == "b1:report_truth" for a in v_harbor.regional_arcs.borders.actions)
    _send_arc(session, "borders", "file_causari_witness_report", {"stance": "truthful"})
    assert is_rumor_refuted(session.state.k1_factions, "rumor.bm.10")

    # 0407 Blackoak -> 0702 Troll Caravan -> launch REAL 3D Troll tactical combat!
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0407"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _send_arc(session, "borders", "accept_caravan_commission")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_gate"})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0702", "scouting_succeeded": True})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.caravan_wagons"})

    v_combat = _send_arc(session, "borders", "start_tactical_combat", {"encounter_id": "encounter.bmb1.troll_wagon_pack"})
    assert v_combat.combat is not None
    assert v_combat.regional_arcs.active_combat.can_withdraw is True
    assert v_combat.regional_arcs.active_combat.title == "Muncaester Caravan Trolls"
    trolls = [u for u in v_combat.combat.units if u.controller == "ai"]
    assert len(trolls) == 2
    assert all(u.kind == "troll" and u.hp_max == 94 and u.armor_class == 15 for u in trolls)

    # Verify Accept defeat projection & safe concession when all heroes drop to 0 HP (no softlock!).
    for u in session._arc_combat.game.units.values():
        if u.controller == "player":
            u.hp = 0
    v_down = project(session)
    assert v_down.view.accept_defeat is not None
    concede_req = m.IntentRequest(
        revision=session.state.revision,
        intent=m.Concede(type="accept_defeat", confirmed=True),
    )
    manual.record_event(session, concede_req, campaign_api.dispatch)
    assert session._arc_combat is None
    assert all(u.hp >= 1 for u in session.state.party.units.values())

    # Re-enter Troll battle cleanly, defeat both trolls (Fire/Acid finish), and settle aftermath!
    v_combat = _send_arc(session, "borders", "start_tactical_combat", {"encounter_id": "encounter.bmb1.troll_wagon_pack"})
    assert v_combat.combat is not None

    # Defeat both trolls in the live arena (simulating Fire/Acid finish) and settle aftermath.
    game = session._arc_combat.game
    game.deployment_pending = False
    for u in game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True
    assert session._arc_combat is None
    v_after = project(session)
    assert v_after.combat is None
    assert v_after.regional_arcs.borders.encounters["encounter.bmb1.troll_wagon_pack"] == "combat"

    # Wilderness rest -> Wizard L5 Memorize Spell opens & confirms cleanly -> advance to Slice 2 (0309 / 0107 / 1316).
    v_rest = _send_arc(session, "borders", "camp_rest", {"rest_kind": "short", "interrupt_chance_pct": 0})
    assert any(sc.unit_id == "hero-wizard" for sc in v_rest.spell_choices)
    wiz_choice = next(sc for sc in v_rest.spell_choices if sc.unit_id == "hero-wizard")
    from models import SpellChoicesAction
    spell_req = m.IntentRequest(
        revision=session.state.revision,
        intent=m.Spells(
            type="spell_choices",
            action=SpellChoicesAction(
                unit_id=wiz_choice.unit_id,
                revision=wiz_choice.revision,
                selection=wiz_choice.recommended,
            ),
        ),
    )
    manual.record_event(session, spell_req, campaign_api.dispatch)
    assert project(session).spell_choices == []

    v_s2 = _send_arc(session, "hub", "advance_borders_slice2")
    assert v_s2.regional_arcs.borders.slice == "slice2"
    assert v_s2.regional_arcs.borders.location_id == "loc.bmb1.blackoak_gate"
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_hall"})
    _send_arc(session, "borders", "accept_sigrun_dispatch")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb1.blackoak_gate"})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0309"})
    _send_arc(session, "borders", "inspect_keep_plaque")
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_alembic_wing"})
    _send_arc(session, "borders", "resolve_ochre_jelly_encounter", {"primary_damage_type": "bludgeoning"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_great_hall"})
    v_corr = _send_arc(
        session,
        "borders",
        "resolve_black_pudding_encounter",
        {"split_damage_type": "bludgeoning", "melee_nonmagical_hits": 1, "pseudopod_hits_on_armor": 1},
    )
    corr_ids = {a.id for a in v_corr.regional_arcs.borders.actions}
    assert "b2:mend_w:longsword" in corr_ids
    assert "b2:mend_a:chain_mail" in corr_ids
    _send_arc(session, "borders", "cast_mending_on_gear", {"weapon_id": "longsword"})
    v_mended = _send_arc(session, "borders", "cast_mending_on_gear", {"armor_id": "chain_mail"})
    assert not any(a.id.startswith("b2:mend_") for a in v_mended.regional_arcs.borders.actions)
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_alembic_wing"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.keep_portico"})

    # 0107 Sigrun's 3-Stage March via projected action button payloads (catches method/param drift!).
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0309", "reverse": True})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0107"})
    _send_arc(session, "borders", "resolve_sigrun_stage1_vanguard")
    v_s2_loc = _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.march_baggage"})
    btn_s2 = next(a for a in v_s2_loc.regional_arcs.borders.actions if a.id == "b2:sabotage_s2")
    assert btn_s2.enabled is True
    _send_arc(session, btn_s2.arc, btn_s2.method, btn_s2.params)
    v_s3_loc = _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.march_command"})
    btn_s3 = next(a for a in v_s3_loc.regional_arcs.borders.actions if a.id == "b2:parley_s3")
    assert btn_s3.enabled is True
    v_sig_done = _send_arc(session, btn_s3.arc, btn_s3.method, btn_s3.params)
    assert any(c.clock_id == "clock.bm.0107.sigrun_march" and c.status == "resolved" for c in v_sig_done.regional_arcs.borders.clocks)
    assert len(v_sig_done.regional_arcs.borders.large_forces[0].completed_stages) == 3
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.march_baggage"})
    _send_arc(session, "borders", "move_local", {"destination": "loc.bmb2.march_ridge"})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0107", "reverse": True})
    _send_arc(session, "borders", "travel_regional", {"leg_id": "leg.bm.0407_to_0309"})

    # Manual save + true backend resume + manual-save branch reload!
    save_summary = manual.write(
        session,
        manual.SaveRequest(name="Borders Slice 2 Keep Portico", revision=session.state.revision),
        tmp_path,
    )
    ir, catalog, bindings, _ = campaign_packages.package()
    resumed = PlayerCampaignSession.resume(
        store,
        session.instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.readable_districts(),
    )
    v_resumed = project(resumed)
    assert v_resumed.regional_arcs.active_arc == "borders"
    assert v_resumed.regional_arcs.borders.slice == "slice2"
    assert v_resumed.regional_arcs.borders.location_id == "loc.bmb2.keep_portico"
    assert is_rumor_refuted(resumed.state.k1_factions, "rumor.bm.10")

    branched, v_branch = manual.load_branch(save_summary.id, tmp_path, store, campaign_api.dispatch)
    assert branched.instance_id != session.instance_id
    assert v_branch.regional_arcs.active_arc == "borders"
    assert v_branch.regional_arcs.borders.slice == "slice2"
    assert v_branch.regional_arcs.borders.location_id == "loc.bmb2.keep_portico"


def test_legacy_slice1_hub_hooks_shutters_darkheart_retreat_restoration_and_manual_save(tmp_path):
    session, store = _make_l5_campaign(tmp_path)
    # Move campaign party to Temple of Thor (loc.bm.temple) to verify hub hook projection!
    session._work.state.location = "loc.bm.temple"
    session._work.state.known_locations.add("loc.bm.temple")
    session._work.state.visited_locations.add("loc.bm.temple")
    v_temple = project(session)
    assert any(h.id == "hub:legacy:offer" for h in v_temple.regional_arcs.hub_hooks)

    # Offer & accept Mara Venn's commission right from Temple hub hooks!
    _send_arc(session, "legacy", "offer_commission", {"_hub_hook": True})
    _send_arc(session, "legacy", "accept_commission", {"_hub_hook": True})
    v_leg = _send_arc(session, "hub", "enter_legacy")
    assert v_leg.regional_arcs.active_arc == "legacy"
    assert v_leg.regional_arcs.legacy.quests["quest.bml.conclave"] == "active"

    # 1214 Coven parley -> earns Marsh-Ward Charm!
    _send_arc(session, "legacy", "travel", {"destination": "loc.bml.coven_landing"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bml.coven_shrine"})
    v_coven = _send_arc(session, "legacy", "coven_parley_pact")
    assert v_coven.regional_arcs.legacy.coven_ward_boon is True
    assert v_coven.regional_arcs.legacy.quests["quest.bml.coven"] == "allied"

    # Return to Castle -> 0918 Bluff Overlook -> Gatehouse -> open sun-shutter -> launch tactical combat & retreat!
    _send_arc(session, "legacy", "travel", {"destination": "loc.bml.coven_landing"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bm.temple"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bmu.gate"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bml.bluff_overlook"})
    _send_arc(session, "legacy", "observe_location")
    _send_arc(session, "legacy", "travel", {"destination": "loc.bml.gatehouse"})

    lead_id = sorted(session.state.party.records)[0]
    _send_arc(session, "legacy", "operate_sun_shutter", {"shutter_id": "shutter.bml.gatehouse", "hero_id": lead_id, "method": "athletics"})
    # Launch live tactical combat in Gatehouse, simulate Wraith/Specter max-HP drain on lead hero, then RETREAT to Bluff Overlook!
    v_gh_combat = _send_arc(session, "legacy", "start_tactical_combat", {"encounter_id": "encounter.bml.gatehouse"})
    assert v_gh_combat.combat is not None
    assert v_gh_combat.regional_arcs.active_combat.can_retreat_bluff is True
    session._arc_combat.game.units[lead_id].hp_max_reduction = 12
    session._arc_combat.game.units[lead_id].hp_max -= 12
    session._arc_combat.game.units[lead_id].hp = min(session._arc_combat.game.units[lead_id].hp, session._arc_combat.game.units[lead_id].hp_max)

    v_ret = _send_arc(session, "legacy", "retreat_active_combat")
    assert v_ret.combat is None
    assert v_ret.regional_arcs.legacy.location_id == "loc.bml.bluff_overlook"
    assert session.state.party.units[lead_id].hp_max_reduction == 12

    # Short Rest at Bluff Overlook resets sun-shutter cooldowns, then travel back to Temple for 120 gp Greater Restoration!
    _send_arc(session, "legacy", "take_rest", {"kind": "short"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bmu.gate"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bm.temple"})
    v_restored = _send_arc(session, "legacy", "temple_restore_max_hp", {"hero_id": lead_id})
    assert session.state.party.units[lead_id].hp_max_reduction == 0
    assert v_restored.regional_arcs.legacy.restoration_needed_heroes == []

    # Fast-resolve 0918 -> Darkheart Sanctum with Coven Marsh-Ward -> recover orders -> Warden Ilvaren turn-in & Rumor 13 refutation!
    _send_arc(session, "legacy", "travel", {"destination": "loc.bmu.gate"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bml.bluff_overlook"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bml.gatehouse"})
    _send_arc(session, "legacy", "resolve_encounter", {"encounter_id": "encounter.bml.gatehouse"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bml.barracks"})
    _send_arc(session, "legacy", "resolve_encounter", {"encounter_id": "encounter.bml.barracks"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bml.sanctum"})
    _send_arc(session, "legacy", "activate_coven_ward_boon", {"encounter_id": "encounter.bml.darkheart"})
    v_dh = _send_arc(session, "legacy", "start_tactical_combat", {"encounter_id": "encounter.bml.darkheart"})
    assert v_dh.combat is not None
    assert v_dh.regional_arcs.active_combat.coven_ward_active is True
    assert any(u.kind == "darkheart_wraith" and u.hp_max == 127 for u in v_dh.combat.units)
    game = session._arc_combat.game
    game.deployment_pending = False
    # Verify Coven Marsh-Ward Charm actively shields heroes via live _aura_of_life_protects:
    # blocks Life Drain max-HP reduction AND grants Necrotic resistance (halving 20 -> 10).
    hero_u = game.units[lead_id]
    assert game._aura_of_life_protects(hero_u) is True
    assert game._native_reduce_hp_max(hero_u, 20) == 0
    assert hero_u.hp_max_reduction == 0
    hp_before_nec = hero_u.hp
    from srd.dice import Dice
    game._hurt(hero_u, 20, Dice(game.rng), damage_type="necrotic")
    assert hero_u.hp == hp_before_nec - 10
    hero_u.hp = hp_before_nec
    for u in game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    game._check_combat_over()
    assert settle_active_arc_combat_if_done(session) is True

    _send_arc(session, "legacy", "collect_document", {"item_id": "item.bml.darkheart_orders", "hero_id": lead_id})
    _send_arc(session, "legacy", "retreat_to_bluff_overlook")
    _send_arc(session, "legacy", "travel", {"destination": "loc.bmu.gate"})
    _send_arc(session, "legacy", "deliver_document", {"item_id": "item.bml.darkheart_orders"})
    _send_arc(session, "legacy", "travel", {"destination": "loc.bm.temple"})
    v_done = _send_arc(session, "legacy", "settle_commission", {"mode": "full"})
    assert v_done.regional_arcs.legacy.rumor13_status == "refuted_false"
    assert is_rumor_refuted(session.state.k1_factions, "rumor.bm.13")

    # Manual save & branch reload preserves Rumor 13 refutation & full Legacy completion!
    save_summary = manual.write(
        session,
        manual.SaveRequest(name="Legacy Cleared", revision=session.state.revision),
        tmp_path,
    )
    branched, v_branch = manual.load_branch(save_summary.id, tmp_path, store, campaign_api.dispatch)
    assert is_rumor_refuted(branched.state.k1_factions, "rumor.bm.13")
    assert v_branch.regional_arcs.legacy.quests["quest.bml.conclave"] == "full"


def test_session_middleware_settle_move_uses_arc_combat_game():
    from types import SimpleNamespace
    import session_runtime

    rt = session_runtime.Runtime()
    fake_arc_game = SimpleNamespace(_pending=SimpleNamespace(id="play-1"), _playback_epoch=3)
    fake_work_game = SimpleNamespace(_pending=SimpleNamespace(id="work-1"), _playback_epoch=1)
    rt.campaign_session = SimpleNamespace(
        _work=SimpleNamespace(game=None),
        _arc_combat=SimpleNamespace(game=fake_arc_game),
    )
    assert session_runtime._animation_game(rt, campaign_combat=True) is fake_arc_game

    rt.campaign_session = SimpleNamespace(
        _work=SimpleNamespace(game=fake_work_game),
        _arc_combat=None,
    )
    assert session_runtime._animation_game(rt, campaign_combat=True) is fake_work_game


def test_four_new_blackmarsh_combatants_spawn_native_unit_kinds_and_demos():
    from campaign_arcs import _spawn_enemy_unit
    from game import GameSession

    oj = _spawn_enemy_unit("oj-1", "Ochre Jelly", "ochre_jelly", 4, 4)
    bp = _spawn_enemy_unit("bp-1", "Black Pudding", "black_pudding", 6, 4)
    wr = _spawn_enemy_unit("wr-1", "Conclave Wraith", "wraith", 4, 6)
    cw = _spawn_enemy_unit("cw-1", "Elder Maren Vael", "coven_warlock", 6, 6)

    assert oj.kind == "ochre_jelly" and oj.hp_max == 52 and oj.size == "large"
    assert bp.kind == "black_pudding" and bp.hp_max == 68 and bp.size == "large"
    assert wr.kind == "wraith" and wr.hp_max == 67 and wr.size == "medium"
    assert cw.kind == "coven_warlock" and cw.hp_max == 65 and cw.size == "medium"

    for method, uid, kind, expected_size in (
        ("place_ochre_jelly_demo", "ochre-jelly-1", "ochre_jelly", "large"),
        ("place_black_pudding_demo", "black-pudding-1", "black_pudding", "large"),
        ("place_wraith_demo", "wraith-1", "wraith", "medium"),
        ("place_coven_warlock_demo", "coven-warlock-1", "coven_warlock", "medium"),
    ):
        g = GameSession()
        getattr(g, method)()
        assert uid in g.units
        u = g.units[uid]
        assert u.kind == kind and u.size == expected_size and u.facing == "S"


def test_five_raven_and_vasan_combatants_spawn_native_unit_kinds_and_demos():
    from campaign_arcs_vasan import VASAN_STANDIN_KINDS
    from game import GameSession
    from srd.creatures_raven import RAVEN_PHASE1_KINDS

    assert RAVEN_PHASE1_KINDS["autarch_elana"] == "autarch_elana"
    assert RAVEN_PHASE1_KINDS["kinkaris"] == "kinkaris"
    assert RAVEN_PHASE1_KINDS["king_suduk"] == "king_suduk"
    for orc_ref in ("orc_raider", "orc_berserker", "orc_guard_veteran", "orc_bruiser"):
        assert RAVEN_PHASE1_KINDS[orc_ref] == "orc_warrior"
    assert VASAN_STANDIN_KINDS["reef_crab_matriarch"] == "reef_crab_matriarch"

    for method, uid, kind, expected_size in (
        ("place_autarch_elana_demo", "autarch-elana-1", "autarch_elana", "medium"),
        ("place_kinkaris_demo", "kinkaris-1", "kinkaris", "medium"),
        ("place_king_suduk_demo", "king-suduk-1", "king_suduk", "medium"),
        ("place_orc_warrior_demo", "orc-warrior-1", "orc_warrior", "medium"),
        ("place_reef_crab_matriarch_demo", "reef-crab-matriarch-1", "reef_crab_matriarch", "large"),
    ):
        g = GameSession()
        getattr(g, method)()
        assert uid in g.units
        u = g.units[uid]
        assert u.kind == kind and u.size == expected_size and u.facing == "S"
