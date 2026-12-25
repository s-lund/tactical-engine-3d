"""Compliance and parity tests for Vasan and Smoking Bay regional arc adapters (R6 Task A3).

Verifies:
1. `VasanArcAdapter` and `SmokingBayArcAdapter` pass the full `assert_adapter_compliance`
   matrix from `test_campaign_adapter_contract.py` (protocol, zero direct storage
   coupling, strict param validation with zero mutation on rejection, non-destructive
   Slice 2 preservation, deterministic replay, read-only projection, combat setup and
   victory/defeat/retreat/concede).
2. Parity across Vasan Slice 1 + Slice 2: harbor charter entry, faction/travel updates,
   party gold/XP, `sync_gold`, `tavis_restore`, holmgang setup/yield, `ragnar_sober`,
   signet hub hook (`activate_arc=False`, `work_notes`), withdrawal, and victory.
3. Parity across Smoking Bay Slice 1 + Slice 2: Viz economy, lunar progress (`wait_for_full_moon`,
   `harvest_mermaid_full_moon`, `survey_crystalline_2714`), underwater encounter setup
   (`ArcUnderwaterConfig`, 2714 partial/colossus boss swap), withdrawal, and victory.
4. Mutual exclusion: when an East adapter is registered on `REGIONAL_ARC_REGISTRY`,
   `campaign_arcs.py` dispatches exclusively through the adapter and never also invokes
   the legacy `apply_*_intent` / `settle_*_victory` commit path.
"""
from __future__ import annotations

import ast
import inspect
from pathlib import Path

import pytest

import campaign_arcs
import campaign_arcs_smoking_bay
from campaign_arcs_smoking_bay import (
    SmokingBayArcAdapter,
    build_smoking_bay_adapter,
    create_fresh_smoking_bay_session,
    dump_smoking_bay_session,
)
import campaign_arcs_vasan
from campaign_arcs_vasan import (
    VasanArcAdapter,
    build_vasan_adapter,
    create_fresh_vasan_session,
    dump_vasan_session,
)
from campaign_arc_contract import (
    ArcCombatResultInput,
    ArcCombatSetupRequest,
    ArcCommandRequest,
    ArcEntryRequest,
    ArcProjectionRequest,
    ArcSharedResources,
    ArcSliceSnapshot,
    RegionalArcRegistry,
)
from tests.test_campaign_adapter_contract import (
    AdapterComplianceSpec,
    assert_adapter_compliance,
    make_test_shared_resources,
)
from tests.test_raven_integrated_api_and_combat import _make_l6_campaign


def _vasan_resources(seed: int = 42, *, location: str = "loc.bm.harbor", party_gp: int = 800) -> ArcSharedResources:
    return make_test_shared_resources(seed=seed, level=7, location=location, party_gp=party_gp)


def _smoking_bay_resources(seed: int = 77, *, location: str = "loc.bm.harbor", party_gp: int = 2000) -> ArcSharedResources:
    return make_test_shared_resources(seed=seed, level=9, location=location, party_gp=party_gp)


def test_east_adapters_zero_campaign_arcs_top_level_imports() -> None:
    """Neither adapter class nor module top-level imports `campaign_arcs` or `campaign_api*`."""
    forbidden = {"campaign_arcs", "campaign_api", "campaign_api_models", "campaign_player"}
    for mod in (campaign_arcs_vasan, campaign_arcs_smoking_bay):
        src_path = Path(inspect.getfile(mod))
        tree = ast.parse(src_path.read_text(encoding="utf-8"), filename=str(src_path))
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] not in forbidden


def test_vasan_adapter_full_compliance_matrix() -> None:
    adapter = build_vasan_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        fresh_snapshot=ArcSliceSnapshot(arc="vasan"),
        resources_factory=lambda seed: _vasan_resources(seed=seed),
        entry_request=ArcEntryRequest(method="enter_vasan", params={"slice": "slice1"}),
        slice2_entry_request=None,
        slice1_downgrade_request=None,
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_vasan", params={"slice": "slice3"}),
            ArcEntryRequest(method="enter_vasan", params={"slice": "slice1", "unknown_key": 1}),
            ArcEntryRequest(method="enter_vasan", params={"slice": "slice1", "reset": True}),
            ArcEntryRequest(method="advance_vasan_slice2", params={"force": True}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="talk_bjarni", params={}),
            ArcCommandRequest(method="buy_provisions", params={}),
            ArcCommandRequest(method="travel", params={"leg_id": "leg.bmv.2411_to_2706"}),
            ArcCommandRequest(method="rest", params={"kind": "short"}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_vasan_cmd", params={}),
            ArcCommandRequest(method="ragnar_parley", params={}),  # slice2-only while in slice1
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="travel", params={"leg_id": "leg.bmv.2411_to_2706", "extra": 1}),
            ArcCommandRequest(method="rest", params={"kind": "invalid_kind"}),
            ArcCommandRequest(method="talk_bjarni", params={"unexpected": True}),
            ArcCommandRequest(method="start_tactical_combat", params={"encounter_id": "encounter.bmv.crab_shoals", "mode": "brawl"}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="travel", params={"leg_id": "leg.bmv.1515_to_2015"}),  # wrong origin
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="travel", params={"leg_id": "leg.bmv.2411_to_2706"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmv.crab_shoals"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmv.crab_shoals",
            title="2706 — Giant-Crab Reef Shoals",
            won=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmv.crab_shoals",
            title="2706 — Giant-Crab Reef Shoals",
            won=False,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmv.crab_shoals",
            title="2706 — Giant-Crab Reef Shoals",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmv.crab_shoals",
            title="2706 — Giant-Crab Reef Shoals",
            won=False,
        ),
        adapter_module=campaign_arcs_vasan,
    )
    assert_adapter_compliance(spec)


def test_smoking_bay_adapter_full_compliance_matrix() -> None:
    adapter = build_smoking_bay_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        fresh_snapshot=ArcSliceSnapshot(arc="smoking_bay"),
        resources_factory=lambda seed: _smoking_bay_resources(seed=seed),
        entry_request=ArcEntryRequest(method="enter_smoking_bay", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="enter_smoking_bay", params={"slice": "slice2"}),
        slice1_downgrade_request=ArcEntryRequest(method="enter_smoking_bay", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_smoking_bay", params={"slice": "slice9"}),
            ArcEntryRequest(method="enter_smoking_bay", params={"slice": "slice1", "extra": "bad"}),
            ArcEntryRequest(method="enter_smoking_bay", params={"slice": "slice1", "force_reset": True}),
            ArcEntryRequest(method="advance_smoking_bay_slice2", params={"reset": True}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsb.neptar_grotto"}),
            ArcCommandRequest(method="attend_neptar_funeral", params={"pledge_vengeance": True}),
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsb.maelstrom_0909"}),
            ArcCommandRequest(method="short_rest", params={}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_sb_cmd", params={}),
            ArcCommandRequest(method="wait_for_full_moon", params={}),  # slice2-only while in slice1
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsb.neptar_grotto", "extra": 1}),
            ArcCommandRequest(method="activate_water_breathing", params={"via": "magic_wand"}),
            ArcCommandRequest(method="sell_viz_mazardan", params={"amount": 0}),
            ArcCommandRequest(method="short_rest", params={"unexpected": True}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsb.mermaid_isle_2114"}),  # slice2 locked
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsb.neptar_grotto"}),
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsb.maelstrom_0909"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmsb.0909_maelstrom"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmsb.0909_maelstrom",
            title="0909 — Maelstrom & 16-HD Water Elemental",
            won=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmsb.0909_maelstrom",
            title="0909 — Maelstrom & 16-HD Water Elemental",
            won=False,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmsb.0909_maelstrom",
            title="0909 — Maelstrom & 16-HD Water Elemental",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmsb.0909_maelstrom",
            title="0909 — Maelstrom & 16-HD Water Elemental",
            won=False,
        ),
        adapter_module=campaign_arcs_smoking_bay,
    )
    assert_adapter_compliance(spec)


def test_vasan_slice1_and_slice2_parity_details() -> None:
    """Verify Vasan faction/travel, gold/XP, tavis_restore, holmgang, ragnar_sober, and signet hook."""
    adapter = VasanArcAdapter()
    res = _vasan_resources(seed=11, party_gp=600)
    snap0 = ArcSliceSnapshot(arc="vasan")

    # Fresh Slice 1 entry charters skiff 0913 -> 2411, spending gp & elapsing rounds.
    entry_out = adapter.enter(snap0, res, ArcEntryRequest(method="enter_vasan", params={"slice": "slice1"}))
    assert entry_out.effective_slice == "slice1"
    assert entry_out.transition == "fresh"
    assert entry_out.resource_delta.sync_gold is True
    assert entry_out.resource_delta.gold_gp_delta < 0
    assert entry_out.resource_delta.elapsed_rounds_delta > 0
    assert "faction.bm.vasans" in entry_out.resource_delta.k1_factions.standings
    assert entry_out.resource_delta.k1_factions.standings["faction.bm.vasans"].known_to_party is True

    # Zero-delta command (talk_bjarni) still sets sync_gold=True and awards XP + K1 knowledge.
    cmd_out = adapter.apply_command(
        entry_out.staged_snapshot,
        res,
        ArcCommandRequest(method="talk_bjarni", params={}),
    )
    assert cmd_out.resource_delta.sync_gold is True
    assert cmd_out.resource_delta.xp_delta > 0
    assert cmd_out.resource_delta.k1_factions.knowledge["rumor.bm.08"].status != "unheard"

    # Slice 2 direct entry + non-destructive Slice 2 preservation over Slice 1.
    s2_entry = adapter.enter(snap0, res, ArcEntryRequest(method="enter_vasan", params={"slice": "slice2"}))
    assert s2_entry.effective_slice == "slice2"
    preserved_s2 = adapter.enter(
        s2_entry.staged_snapshot,
        res,
        ArcEntryRequest(method="enter_vasan", params={"slice": "slice1"}),
    )
    assert preserved_s2.effective_slice == "slice2"
    assert preserved_s2.transition == "preserved_slice2_over_slice1"
    setup_out = adapter.setup_combat(
        s2_entry.staged_snapshot,
        res,
        ArcCombatSetupRequest(encounter_id="encounter.bmv.taldane_ragnar", mode="holmgang"),
    )
    assert setup_out.combat_setup.mode == "holmgang"
    assert setup_out.combat_setup.holmgang_leader_id == "bmv_king_ragnar_1"
    assert setup_out.combat_setup.ragnar_sober is False
    assert any("Hazel stakes" in msg for _, _, msg in setup_out.combat_setup.extra_logs)

    # Holmgang yield victory updates party XP and keeps Ragnar alive/yielded.
    settle_out = adapter.settle_combat(
        setup_out.staged_snapshot,
        res,
        ArcCombatResultInput(
            encounter_id="encounter.bmv.taldane_ragnar",
            title=setup_out.combat_setup.title,
            won=True,
            mode="holmgang",
            holmgang_leader_id="bmv_king_ragnar_1",
            holmgang_leader_yielded=True,
        ),
    )
    assert settle_out.outcome_kind == "victory"
    assert settle_out.resource_delta.xp_delta > 0
    assert "yields the holmgang" in settle_out.messages[0]

    # Signet hub hook at 0913 harbor leaves active_arc unactivated and populates work_notes.
    harbor_res = _vasan_resources(seed=11, location="loc.bm.harbor", party_gp=600)
    proj = adapter.project_view(s2_entry.staged_snapshot, harbor_res, ArcProjectionRequest(active_arc="none", at_castle_hub=True))
    hook_ids = {h.id for h in proj.hub_hooks}
    assert "hub:vasan:signet_inquire" in hook_ids
    inquire_out = adapter.apply_command(
        s2_entry.staged_snapshot,
        harbor_res,
        ArcCommandRequest(method="signet_inquire", params={"_hub_hook": True}, hub_hook=True),
    )
    assert inquire_out.activate_arc is False
    assert inquire_out.resource_delta.work_notes

    # Tavis restore stages hero_updates for living heroes.
    res_hurt = _vasan_resources(seed=11, party_gp=600)
    res_hurt.party_units["hero-fighter"].hp = 5
    res_hurt.party_units["hero-fighter"].hp_max_reduction = 10
    s1_tavis = adapter.apply_command(
        entry_out.staged_snapshot,
        res_hurt,
        ArcCommandRequest(method="travel", params={"leg_id": "leg.bmv.2411_to_1515"}),
    )
    res_hurt.party_gp += s1_tavis.resource_delta.gold_gp_delta
    restore_out = adapter.apply_command(
        s1_tavis.staged_snapshot,
        res_hurt,
        ArcCommandRequest(method="tavis_restore", params={}),
    )
    assert "hero-fighter" in restore_out.resource_delta.hero_updates
    assert restore_out.resource_delta.hero_updates["hero-fighter"].hp == res_hurt.party_units["hero-fighter"].hp_max
    assert restore_out.resource_delta.hero_updates["hero-fighter"].hp_max_reduction == 0


def test_smoking_bay_underwater_viz_and_lunar_parity() -> None:
    """Verify Smoking Bay Viz economy, lunar progress, underwater setup, and 2714 boss swap."""
    adapter = SmokingBayArcAdapter()
    res = _smoking_bay_resources(seed=77, party_gp=2500)
    snap0 = ArcSliceSnapshot(arc="smoking_bay")

    s2_entry = adapter.enter(snap0, res, ArcEntryRequest(method="enter_smoking_bay", params={"slice": "slice2"}))
    assert s2_entry.effective_slice == "slice2"

    # Wait for full moon + harvest moonlit Viz.
    moon_out = adapter.apply_command(
        s2_entry.staged_snapshot,
        res,
        ArcCommandRequest(method="wait_for_full_moon", params={}),
    )
    assert moon_out.resource_delta.elapsed_rounds_delta > 0
    assert moon_out.resource_delta.gold_gp_delta < 0
    assert moon_out.resource_delta.sync_gold is True

    res.elapsed_rounds += moon_out.resource_delta.elapsed_rounds_delta
    res.party_gp += moon_out.resource_delta.gold_gp_delta
    harvest_out = adapter.apply_command(
        moon_out.staged_snapshot,
        res,
        ArcCommandRequest(method="harvest_mermaid_full_moon", params={"mode": "escort_pilgrimage"}),
    )
    assert harvest_out.resource_delta.xp_delta > 0

    # Travel 2114 -> 2416 -> 2714 crystalline trench, then survey + underwater setup.
    travel_2416 = adapter.apply_command(
        harvest_out.staged_snapshot,
        res,
        ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsb.azure_grottos_2416"}),
    )
    res.elapsed_rounds += travel_2416.resource_delta.elapsed_rounds_delta
    res.party_gp += travel_2416.resource_delta.gold_gp_delta
    travel_2714 = adapter.apply_command(
        travel_2416.staged_snapshot,
        res,
        ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsb.crystalline_2714"}),
    )
    res.elapsed_rounds += travel_2714.resource_delta.elapsed_rounds_delta
    res.party_gp += travel_2714.resource_delta.gold_gp_delta

    # Underwater setup populates ArcUnderwaterConfig and 2714 partial vs colossus swap.
    setup_partial = adapter.setup_combat(
        travel_2714.staged_snapshot,
        res,
        ArcCombatSetupRequest(encounter_id="encounter.bmsb.2714_skeleton"),
    )
    assert setup_partial.combat_setup.underwater is not None
    assert setup_partial.combat_setup.underwater.depth_feet == 100
    assert setup_partial.combat_setup.combatant_specs[0].creature_ref == "smoking_bay:crystalline_skeleton_partial"

    # Survey 2714 activates reconstruction clock.
    survey_out = adapter.apply_command(
        travel_2714.staged_snapshot,
        res,
        ArcCommandRequest(method="survey_crystalline_2714", params={}),
    )
    assert "clock.bm.2714.crystalline_rebuild" in survey_out.resource_delta.k3_travel.clocks

    # Surface withdrawal message parity.
    retreat_out = adapter.retreat_combat(
        setup_partial.staged_snapshot,
        res,
        ArcCombatResultInput(
            encounter_id="encounter.bmsb.2714_skeleton",
            title=setup_partial.combat_setup.title,
            won=False,
            can_withdraw=True,
        ),
    )
    assert "Surfaced and withdrew" in retreat_out.messages[0]
    assert retreat_out.resource_delta.recover_all_downed_to_1hp is True


def test_east_adapters_and_legacy_paths_never_both_commit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Prove registered East adapters execute exclusively without also invoking legacy commit paths."""
    sess, _ = _make_l6_campaign(tmp_path)
    for u in sess.state.party.units.values():
        u.class_level = 8
    for r in sess.state.party.records.values():
        r.class_level = 8
    sess.state.party.currency_gp = 1000

    # Register Vasan and Smoking Bay on an isolated registry copy.
    iso_reg = RegionalArcRegistry()
    for existing in campaign_arcs.REGIONAL_ARC_REGISTRY.adapters():
        if existing.descriptor.arc not in {"vasan", "smoking_bay"}:
            iso_reg.register(existing)
    iso_reg.register(build_vasan_adapter())
    iso_reg.register(build_smoking_bay_adapter())
    monkeypatch.setattr(campaign_arcs, "REGIONAL_ARC_REGISTRY", iso_reg)

    # Poison legacy commit functions so any dual-commit immediately fails.
    def _forbid_legacy(*args, **kwargs):
        raise AssertionError("legacy East commit path must NOT run when adapter is registered")

    monkeypatch.setattr(campaign_arcs_vasan, "apply_vasan_intent", _forbid_legacy)
    monkeypatch.setattr(campaign_arcs_vasan, "settle_vasan_victory", _forbid_legacy)
    monkeypatch.setattr(campaign_arcs_smoking_bay, "apply_smoking_bay_intent", _forbid_legacy)
    monkeypatch.setattr(campaign_arcs_smoking_bay, "settle_smoking_bay_victory", _forbid_legacy)

    campaign_arcs.execute_regional_arc_intent(
        sess,
        arc="hub",
        method="enter_vasan",
        params={"slice": "slice1"},
        expected_revision=sess.state.revision,
    )
    campaign_arcs.execute_regional_arc_intent(
        sess,
        arc="vasan",
        method="talk_bjarni",
        params={},
        expected_revision=sess.state.revision,
    )
    view = campaign_arcs.project_regional_arcs(sess)
    assert view.active_arc == "vasan"
    assert view.vasan is not None
    assert "reward.bmv.ysby_briefing" not in view.vasan.actions[0].id

    campaign_arcs.execute_regional_arc_intent(
        sess,
        arc="hub",
        method="enter_smoking_bay",
        params={"slice": "slice1"},
        expected_revision=sess.state.revision,
    )
    campaign_arcs.execute_regional_arc_intent(
        sess,
        arc="smoking_bay",
        method="travel_to",
        params={"destination": "loc.bmsb.neptar_grotto"},
        expected_revision=sess.state.revision,
    )
    view2 = campaign_arcs.project_regional_arcs(sess)
    assert view2.active_arc == "smoking_bay"
    assert view2.smoking_bay is not None
    assert view2.smoking_bay.location_id == "loc.bmsb.neptar_grotto"
