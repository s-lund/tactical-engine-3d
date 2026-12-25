"""End-to-end tests for Smoking Bay (L8–12) operations, Schema-13 campaign & live underwater combat."""
from __future__ import annotations

import pytest

from adventure import district_state as d
from adventure.campaign_store import CampaignStore
from adventure.progression import level_for_xp
from adventure.smoking_bay_operations import (
    SLICE1_XP_TARGET,
    TOTAL_XP_TARGET,
    SmokingBaySession,
)
import campaign_packages
from campaign_arcs import (
    execute_regional_arc_intent,
    project_regional_arcs,
    retreat_active_arc_combat,
    settle_active_arc_combat_if_done,
)
from campaign_player import PlayerCampaignSession
from models import CharacterDraft
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended


def _create_l8_campaign(tmp_path):
    store = CampaignStore(tmp_path)
    ir, catalog, bindings, _ = campaign_packages.package()
    specs = [
        ("h1", "Ada", "fighter", "champion", "soldier"),
        ("h2", "Ember", "sorcerer", "draconic_sorcery", "sage"),
        ("h3", "Dawn", "cleric", "life_domain", "acolyte"),
        ("h4", "Shade", "rogue", "thief", "criminal"),
    ]
    records = {}
    units = {}
    for idx, (hid, name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = 8
        rec.subclass = subclass
        rec.hp = rec.hp_max = 76 if cls_id == "fighter" else 62
        rec.xp = 34000
        rec.gold_gp = 1500 if idx == 0 else 0
        if cls_id in {"cleric", "sorcerer"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=hid)
            rec.spell_selection = recommended(
                cls_id,
                level=8,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = 8
        records[hid] = rec
        u = unit_from_character(rec, (0, 0), "N", unit_id=hid)
        u.hp = u.hp_max = rec.hp_max
        units[hid] = u
    party = d.Party(records=records, units=units, currency_gp=1500, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="Smoking Bay Proving Quartet",
        districts=campaign_packages.registered_districts(),
    )
    return store, session


def test_smoking_bay_all_10_hexes_full_l8_to_l12_route():
    sess = SmokingBaySession(slice_unlocked=1, seed=2026)
    assert sess.state.party_xp == 136_000  # L8 (34,000/hero)
    assert level_for_xp(sess.state.party_xp, 4) == 8

    # Slice 1: 1107 -> 0909 -> 1112 -> 1816 -> 2618 (L8 -> L10)
    sess.travel_to("loc.bmsb.neptar_grotto")
    sess.attend_neptar_funeral(pledge_vengeance=True)
    assert sess.state.viz.total_viz == 3
    assert sess.has_water_breathing_active()

    sess.travel_to("loc.bmsb.maelstrom_0909")
    sess.resolve_maelstrom_0909(outcome="defeated")
    assert sess.state.maelstrom_defeated and sess.state.viz.viz_club_invited

    sess.travel_to("loc.bmsb.imperial_fleet_1112")
    sess.salvage_imperial_fleet_1112(mode="cleared_combat")

    sess.travel_to("loc.bmsb.ochre_lagoon_1816")
    sess.salvage_ochre_lagoon_1816()
    assert sess.state.k1.knowledge["rumor.bm.17"].status == "refuted_false"

    sess.travel_to("loc.bmsb.ochre_ship_2618")
    sess.resolve_ochre_ship_2618(mode="diplomatic_accord")
    assert sess.state.slice_unlocked == 2
    assert sess.state.party_xp - 136_000 == SLICE1_XP_TARGET
    assert level_for_xp(sess.state.party_xp, 4) == 10

    # Slice 2: 2416 -> 2114 (Full Moon!) -> 2410 (6 Viz pillars) -> 2416 (Treaty) -> 2714 -> 1914 (Stealth Dragon Turtle)
    sess.travel_to("loc.bmsb.azure_grottos_2416")
    sess.travel_to("loc.bmsb.mermaid_isle_2114")
    if not sess.lunar().is_full_moon:
        with pytest.raises(ValueError, match="full_moon_required_at_2114"):
            sess.harvest_mermaid_full_moon_2114(mode="escort_pilgrimage")
        sess.wait_for_full_moon()
    assert sess.lunar().is_full_moon
    sess.harvest_mermaid_full_moon_2114(mode="escort_pilgrimage")
    assert sess.state.full_moon_pilgrimages_escorted == 1

    sess.travel_to("loc.bmsb.viz_pillars_2410")
    sess.infuse_pillars_2410(count=6)
    assert sess.has_pillar_tier(3)

    sess.travel_to("loc.bmsb.azure_grottos_2416")
    sess.resolve_azure_grottos_2416(mode="allied_treaty")
    assert sess.state.wizard_isle_intel_learned

    sess.travel_to("loc.bmsb.crystalline_2714")
    sess.survey_crystalline_2714()
    sess.resolve_crystalline_2714(outcome="sealed_with_pillars")
    assert sess.state.crystalline_resolved

    sess.travel_to("loc.bmsb.azure_grottos_2416")
    sess.travel_to("loc.bmsb.dragon_turtle_1914")
    sess.resolve_dragon_turtle_1914(mode="surveyed_harvested")

    # Full route hits exact Level 12 (400,000 party XP = 100,000/hero) without fighting CR 17 Dragon Turtle!
    assert sess.state.party_xp - 136_000 == TOTAL_XP_TARGET
    assert level_for_xp(sess.state.party_xp, 4) == 12

    # Schema-13 payload round-trip
    restored = SmokingBaySession.from_payload(sess.export_schema13_payload())
    assert restored.state == sess.state


def test_smoking_bay_registered_in_campaign_and_live_underwater_3d_combat(tmp_path):
    pkgs = campaign_packages.optional_arc_packages()
    ids = {p["id"] for p in pkgs}
    assert "blackmarsh_smoking_bay_slice1" in ids
    assert "blackmarsh_smoking_bay_slice2" in ids

    store, sess = _create_l8_campaign(tmp_path)
    view0 = project_regional_arcs(sess)
    assert any(h.method == "enter_smoking_bay" for h in view0.hub_hooks)

    # Enter Smoking Bay from Castle Blackmarsh
    execute_regional_arc_intent(sess, arc="hub", method="enter_smoking_bay", params={"slice": "slice1"}, expected_revision=sess.state.revision)
    view1 = project_regional_arcs(sess)
    assert view1.active_arc == "smoking_bay" and view1.smoking_bay is not None
    assert view1.smoking_bay.hex_code == "0913"

    # Sail to 1107 King Neptar -> attend funeral -> sail to 0909 -> launch live 3D underwater battle!
    execute_regional_arc_intent(sess, arc="smoking_bay", method="travel_to", params={"destination": "loc.bmsb.neptar_grotto"}, expected_revision=sess.state.revision)
    execute_regional_arc_intent(sess, arc="smoking_bay", method="attend_neptar_funeral", params={"pledge_vengeance": True}, expected_revision=sess.state.revision)
    execute_regional_arc_intent(sess, arc="smoking_bay", method="travel_to", params={"destination": "loc.bmsb.maelstrom_0909"}, expected_revision=sess.state.revision)
    execute_regional_arc_intent(sess, arc="smoking_bay", method="start_tactical_combat", params={"encounter_id": "encounter.bmsb.0909_maelstrom"}, expected_revision=sess.state.revision)

    ctx = getattr(sess, "_arc_combat", None)
    assert ctx is not None and ctx.arc == "smoking_bay"
    combat_state = ctx.game.to_state()
    assert combat_state.underwater is True
    assert combat_state.underwater_depth_feet == 50
    assert combat_state.arena_biome == "underwater"
    # Verify Maelstrom Elder Elemental & Water Elemental spawned with exact HP
    enemy_hps = sorted(u.hp_max for u in ctx.game.units.values() if u.controller == "ai")
    assert enemy_hps == [114, 184]

    # Test tactical withdrawal
    retreat_active_arc_combat(sess, expected_revision=sess.state.revision)
    assert getattr(sess, "_arc_combat", None) is None

    # Relaunch and settle victory cleanly
    execute_regional_arc_intent(sess, arc="smoking_bay", method="start_tactical_combat", params={"encounter_id": "encounter.bmsb.0909_maelstrom"}, expected_revision=sess.state.revision)
    ctx2 = getattr(sess, "_arc_combat")
    ctx2.game.deployment_pending = False
    for u in ctx2.game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    ctx2.game._check_combat_over()
    assert settle_active_arc_combat_if_done(sess) is True

    # True disk reload from SQLite preserves Viz, Azure standing, and 0909 victory!
    ir, catalog, bindings, _ = campaign_packages.package()
    reloaded = PlayerCampaignSession.resume(
        store,
        sess.instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.registered_districts(),
    )
    v_reload = project_regional_arcs(reloaded)
    assert v_reload.smoking_bay is not None
    assert v_reload.smoking_bay.viz_total == 9  # 3 from 1107 + 6 from 0909
    assert v_reload.smoking_bay.site_status["0909_maelstrom"] == "defeated"
    assert v_reload.smoking_bay.viz_club_invited is True


def test_smoking_bay_asset_urls_resolve_on_disk():
    from pathlib import Path
    from campaign_arcs_smoking_bay import (
        SMOKING_BAY_MAP_URL,
        SMOKING_BAY_PORTRAITS,
        SMOKING_BAY_SCENES,
        SMOKING_BAY_SLICE2_MAP_URL,
    )

    pub = Path(__file__).resolve().parents[2] / "map-visualizer" / "public"
    assert (pub / SMOKING_BAY_MAP_URL.lstrip("/")).is_file(), f"Missing map asset: {SMOKING_BAY_MAP_URL}"
    assert (pub / SMOKING_BAY_SLICE2_MAP_URL.lstrip("/")).is_file(), f"Missing slice2 map asset: {SMOKING_BAY_SLICE2_MAP_URL}"
    for loc_id, url in SMOKING_BAY_SCENES.items():
        assert (pub / url.lstrip("/")).is_file(), f"Missing scene asset for {loc_id}: {url}"
    for key, (_name, _role, url) in SMOKING_BAY_PORTRAITS.items():
        assert (pub / url.lstrip("/")).is_file(), f"Missing portrait asset for {key}: {url}"


def test_smoking_bay_package_and_projected_option_map_urls(tmp_path):
    from pathlib import Path
    from campaign_arcs_smoking_bay import SMOKING_BAY_MAP_URL, SMOKING_BAY_SLICE2_MAP_URL

    pub = Path(__file__).resolve().parents[2] / "map-visualizer" / "public"
    expected_urls = {
        "blackmarsh_smoking_bay_slice1": SMOKING_BAY_MAP_URL,
        "blackmarsh_smoking_bay_slice2": SMOKING_BAY_SLICE2_MAP_URL,
    }
    assert expected_urls["blackmarsh_smoking_bay_slice1"] == "/assets/scenes/blackmarsh_smoking_bay/smoking_bay_chart-v1.png"
    assert expected_urls["blackmarsh_smoking_bay_slice2"].startswith("/assets/scenes/blackmarsh_smoking_bay/")

    pkgs = {p["id"]: p for p in campaign_packages.optional_arc_packages()}
    for slice_id, expected_url in expected_urls.items():
        pkg_url = str(pkgs[slice_id]["map_url"])
        assert pkg_url == expected_url
        assert "blackmarsh_vasan" not in pkg_url
        assert "blackmarsh_raven" not in pkg_url
        assert (pub / pkg_url.lstrip("/")).is_file(), f"Missing package map asset: {pkg_url}"

    # Verify projected ArcOptionView and ArcProjectedOption values match optional_arc_packages()
    _store, sess = _create_l8_campaign(tmp_path)
    view = project_regional_arcs(sess)
    opts = {opt.id: opt for opt in view.available_arcs}
    for slice_id, expected_url in expected_urls.items():
        opt = opts[slice_id]
        assert opt.map_url == expected_url
        assert opt.map_url == pkgs[slice_id]["map_url"]
        assert "blackmarsh_vasan" not in opt.map_url
        assert "blackmarsh_raven" not in opt.map_url
        assert opt.level_band == pkgs[slice_id]["level_band"]
        assert opt.launch_intent.arc == "hub"
        assert opt.launch_intent.method == "enter_smoking_bay"
        assert opt.launch_intent.params == {"slice": pkgs[slice_id]["slice"]}

    # Also verify adapter.project_view() directly (ArcProjectedOption)
    import random
    from campaign_arc_contract import ArcProjectionRequest, ArcSharedResources, ArcSliceSnapshot
    from campaign_arcs_smoking_bay import build_smoking_bay_adapter

    adapter = build_smoking_bay_adapter()
    outcome = adapter.project_view(
        ArcSliceSnapshot(arc="smoking_bay", slice="slice1", snapshot_json=None, messages=[]),
        ArcSharedResources(
            campaign_id=sess.instance_id,
            revision=sess.state.revision,
            location=sess.state.location,
            mode="explore",
            elapsed_rounds=0,
            party_gp=1500,
            party_xp_remainder=0,
            party_units={},
            party_records={},
            k1_factions=sess.state.k1_factions,
            k3_travel=sess.state.k3_travel,
            rng=random.Random(0),
        ),
        ArcProjectionRequest(campaign_mode="explore", active_arc="none", at_castle_hub=True),
    )
    proj_opts = {opt.id: opt for opt in outcome.available_options}
    for slice_id, expected_url in expected_urls.items():
        popt = proj_opts[slice_id]
        assert popt.map_url == expected_url
        assert "blackmarsh_vasan" not in popt.map_url
        assert "blackmarsh_raven" not in popt.map_url
        assert popt.launch_intent.arc == "hub"
        assert popt.launch_intent.method == "enter_smoking_bay"
        assert popt.launch_intent.params == {"slice": pkgs[slice_id]["slice"]}

    # Other regional arcs remain unchanged
    assert pkgs["blackmarsh_vasan_slice1"]["map_url"] == "/assets/scenes/blackmarsh_vasan/vasan_coast_map-v1.png"
    assert pkgs["blackmarsh_raven_slice1"]["map_url"] == "/assets/scenes/blackmarsh_raven/raven_region_map-v1.png"


def test_water_elemental_demo_spawns_cleanly_in_game_session():
    from game import GameSession

    game = GameSession()
    game.place_water_elemental_demo()
    state = game.to_state()
    we = next((u for u in state.units if u.kind == "water_elemental"), None)
    assert we is not None
    assert we.hp_max == 114
    assert we.armor_class == 14
    assert we.footprint_w == 2 and we.footprint_h == 2


def test_dragon_turtle_demo_spawns_cleanly_in_game_session():
    from game import GameSession

    game = GameSession()
    game.place_dragon_turtle_demo()
    state = game.to_state()
    dt = next((u for u in state.units if u.kind == "dragon_turtle"), None)
    assert dt is not None
    assert dt.hp_max == 356
    assert dt.armor_class == 20
    assert dt.footprint_w >= 3 and dt.footprint_h >= 3



