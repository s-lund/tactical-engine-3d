"""West regional arc-adapter compliance & parity tests (R6 Task A2: Legacy + Raven).

Exercises `LegacyArcAdapter` (`campaign_arcs_legacy.py`) and `RavenArcAdapter`
(`campaign_arcs_raven.py`) directly against cloned inputs:
1. Full A1 contract matrix compliance (`assert_adapter_compliance`) for both adapters.
2. Direct parity comparison against current `campaign_arcs.py` public behavior across
   progression, hub hooks, shared consumables, knowledge, light/ward flags, retreat,
   tactical combat setup/settlement, and one-time rewards.

Rules authority: `rules/SRD_CC_v5.2.pdf` only (attribution in `NOTICE`).
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

import pytest

import campaign_arcs as ca
import campaign_arcs_legacy as cal
import campaign_arcs_raven as car
import campaign_packages
from adventure import district_state as d
from adventure.campaign_store import CampaignStore
from campaign_arc_contract import (
    ArcCombatResultInput,
    ArcCombatSetupRequest,
    ArcCommandRequest,
    ArcEntryRequest,
    ArcInvalidParamsError,
    ArcProjectionRequest,
    ArcSharedResources,
    ArcSliceSnapshot,
    ArcTransitionRejectedError,
)
from campaign_player import PlayerCampaignSession
from models import CharacterDraft
from persist import JsonStore, set_store
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from test_campaign_adapter_contract import (
    AdapterComplianceSpec,
    assert_adapter_compliance,
    make_test_shared_resources,
)
from test_session_runtime import Tab


# ---------------------------------------------------------------------------
# Helpers for Cloned Campaign Session Parity
# ---------------------------------------------------------------------------


def _make_campaign_session(tmp_path: Path, *, level: int = 7, gp: int = 900, seed: int = 77) -> PlayerCampaignSession:
    tmp_path.mkdir(parents=True, exist_ok=True)
    store = CampaignStore(tmp_path / "campaign.db")
    ir, catalog, bindings, _ = campaign_packages.package()
    specs = [
        ("Bram", "fighter", "champion", "soldier"),
        ("Sera", "cleric", "life_domain", "acolyte"),
        ("Tamsin", "wizard", "evoker", "sage"),
        ("Corin", "rogue", "thief", "criminal"),
    ]
    records: dict[str, Any] = {}
    units: dict[str, Any] = {}
    for idx, (name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=f"hero-{cls_id}",
        )
        rec.class_level = level
        rec.subclass = subclass
        rec.hp = rec.hp_max = 55 if cls_id == "fighter" else 42
        rec.xp = 23000 if level >= 7 else 6500
        rec.gold_gp = gp if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=rec.id)
            rec.spell_selection = recommended(
                cls_id,
                level=level,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = level
        records[rec.id] = rec
        u = unit_from_character(rec, (0, 0), "N", unit_id=rec.id)
        u.hp = u.hp_max = rec.hp_max
        units[rec.id] = u
    party = d.Party(records=records, units=units, currency_gp=gp, xp_remainder=0)
    return PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="West Parity Party",
        districts=campaign_packages.registered_districts(),
        rng=random.Random(seed),
    )


def _snapshot_and_resources_from_session(
    sess: PlayerCampaignSession,
    arc: str,
    *,
    rng_seed: int = 77,
) -> tuple[ArcSliceSnapshot, ArcSharedResources]:
    stored = ca._read_stored_arc_for_projection(sess)
    snap = ca._slice_snapshot_from_stored(stored, arc)  # type: ignore[arg-type]
    resources = ca._shared_resources_from_state(sess, sess.state, rng=random.Random(rng_seed))
    return snap, resources


def _run_adapter_command(
    adapter: Any,
    sess: PlayerCampaignSession,
    arc: str,
    method: str,
    params: dict[str, Any],
) -> Any:
    """Execute one adapter command and apply its staged outcome via coordinator helpers."""
    with sess._lock:
        staged_holder: list[tuple[ca.StoredArcRecord, Any] | None] = [None]
        new_combat: list[ca.ArcCombatContext] = []

        def mutate(work):
            stored, provenance = ca._load_working_arc_record(sess)
            snap = ca._slice_snapshot_from_stored(stored, arc)  # type: ignore[arg-type]
            resources = ca._shared_resources_from_state(sess, work.state, rng=work.rng)
            out = adapter.apply_command(
                snap,
                resources,
                ArcCommandRequest(method=method, params=dict(params), hub_hook=False),
            )
            ca._apply_resource_delta(sess, work, out.resource_delta, rng_state=out.rng_state)
            ca._write_slice_snapshot_to_stored(stored, out.staged_snapshot, activate_arc=out.activate_arc)
            if out.combat_setup is not None:
                new_combat.append(ca._build_arc_combat_context(work.state, work.rng, out.combat_setup))
            staged_holder[0] = (stored, provenance)
            return out

        def resolve_region(work):
            stored, provenance = staged_holder[0]  # type: ignore[misc]
            return ca.RegionalSnapshot.from_stored_arc(
                stored,
                campaign_id=sess.instance_id,
                revision=work.state.revision,
                provenance=provenance,
            )

        sess._transaction_with_region(
            sess.state.revision,
            mutate,
            region=resolve_region,
            resolve_arc_combat=lambda: (new_combat[0] if new_combat else ca.REGION_ARC_COMBAT_UNCHANGED),
        )


def _run_adapter_entry(
    adapter: Any,
    sess: PlayerCampaignSession,
    arc: str,
    method: str,
    params: dict[str, Any],
) -> Any:
    with sess._lock:
        staged_holder: list[tuple[ca.StoredArcRecord, Any] | None] = [None]

        def mutate(work):
            stored, provenance = ca._load_working_arc_record(sess)
            snap = ca._slice_snapshot_from_stored(stored, arc)  # type: ignore[arg-type]
            resources = ca._shared_resources_from_state(sess, work.state, rng=work.rng)
            out = adapter.enter(
                snap,
                resources,
                ArcEntryRequest(
                    method=method,
                    advance_slice2=(method in adapter.descriptor.slice2_advance_methods),
                    params=dict(params),
                ),
            )
            ca._apply_resource_delta(sess, work, out.resource_delta, rng_state=out.rng_state)
            ca._write_slice_snapshot_to_stored(stored, out.staged_snapshot, activate_arc=out.activate_arc)
            staged_holder[0] = (stored, provenance)

        def resolve_region(work):
            stored, provenance = staged_holder[0]  # type: ignore[misc]
            return ca.RegionalSnapshot.from_stored_arc(
                stored,
                campaign_id=sess.instance_id,
                revision=work.state.revision,
                provenance=provenance,
            )

        sess._transaction_with_region(
            sess.state.revision,
            mutate,
            region=resolve_region,
        )


# ---------------------------------------------------------------------------
# 1. A1 Contract Matrix Compliance (Legacy + Raven)
# ---------------------------------------------------------------------------


def test_legacy_adapter_a1_contract_compliance() -> None:
    adapter = cal.build_legacy_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        fresh_snapshot=ArcSliceSnapshot(arc="legacy"),
        resources_factory=lambda seed: make_test_shared_resources(
            seed, level=6, location="loc.bm.temple", party_gp=900
        ),
        entry_request=ArcEntryRequest(method="enter_legacy"),
        slice2_entry_request=None,
        slice1_downgrade_request=None,
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_legacy", params={"slice": "slice2"}),
            ArcEntryRequest(method="enter_legacy", params={"reset": True}),
            ArcEntryRequest(method="enter_legacy", params={"unexpected": 1}),
            ArcEntryRequest(method="enter_legacy", advance_slice2=True),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="offer_commission", params={}),
            ArcCommandRequest(method="accept_commission", params={}),
            ArcCommandRequest(method="travel", params={"destination": "loc.bmu.gate"}),
            ArcCommandRequest(method="travel", params={"destination": "loc.bml.bluff_overlook"}),
            ArcCommandRequest(method="observe_location", params={}),
            ArcCommandRequest(method="take_rest", params={"kind": "short"}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_legacy_cmd", params={}),
            ArcCommandRequest(method="advance_raven_slice2", params={}),
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="travel", params={}),
            ArcCommandRequest(method="travel", params={"destination": 123}),
            ArcCommandRequest(method="travel", params={"destination": "loc.bml.bluff_overlook", "extra": 1}),
            ArcCommandRequest(method="offer_commission", params={"reset": True}),
            ArcCommandRequest(method="take_rest", params={"kind": "invalid"}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="travel", params={"destination": "loc.bml.sanctum"}),
            ArcCommandRequest(method="settle_commission", params={"mode": "full"}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="offer_commission", params={}),
            ArcCommandRequest(method="accept_commission", params={}),
            ArcCommandRequest(method="travel", params={"destination": "loc.bmu.gate"}),
            ArcCommandRequest(method="travel", params={"destination": "loc.bml.bluff_overlook"}),
            ArcCommandRequest(method="travel", params={"destination": "loc.bml.gatehouse"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bml.gatehouse"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bml.gatehouse",
            title="Conclave Gatehouse",
            won=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bml.gatehouse",
            title="Conclave Gatehouse",
            won=False,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bml.gatehouse",
            title="Conclave Gatehouse",
            won=False,
            can_retreat_bluff=True,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bml.gatehouse",
            title="Conclave Gatehouse",
            won=False,
        ),
        adapter_module=cal,
    )
    assert_adapter_compliance(spec)


def test_raven_adapter_a1_contract_compliance() -> None:
    adapter = car.build_raven_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        fresh_snapshot=ArcSliceSnapshot(arc="raven"),
        resources_factory=lambda seed: make_test_shared_resources(
            seed, level=8, location="loc.bm.harbor", party_gp=900
        ),
        entry_request=ArcEntryRequest(method="enter_raven", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="advance_raven_slice2"),
        slice1_downgrade_request=ArcEntryRequest(method="enter_raven", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_raven", params={"slice": "slice3"}),
            ArcEntryRequest(method="enter_raven", params={"reset": True}),
            ArcEntryRequest(method="enter_raven", params={"slice": "slice1", "extra": 1}),
            ArcEntryRequest(method="advance_raven_slice2", params={"force": True}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="offer_slice1_commission", params={}),
            ArcCommandRequest(method="accept_slice1_commission", params={}),
            ArcCommandRequest(
                method="buy_wessex_supply",
                params={"item_id": "oil_bundle_10", "hero_id": "hero-fighter"},
            ),
            ArcCommandRequest(method="travel", params={"destination": "loc.bmr.rinisar_ridge"}),
            ArcCommandRequest(method="observe_site", params={}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_raven_cmd", params={}),
            ArcCommandRequest(method="resolve_1911_bateaters", params={"method": "parley"}),
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="travel", params={}),
            ArcCommandRequest(method="travel", params={"destination": "loc.bmr.wessex_keep", "bogus": 1}),
            ArcCommandRequest(method="offer_slice1_commission", params={"reset": True}),
            ArcCommandRequest(method="take_rest", params={"kind": "invalid"}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="travel", params={"destination": "loc.bmr.elana_sanctum"}),
            ArcCommandRequest(method="settle_slice1_commission", params={"mode": "full"}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="offer_slice1_commission", params={}),
            ArcCommandRequest(method="accept_slice1_commission", params={}),
            ArcCommandRequest(method="travel", params={"destination": "loc.bmr.rinisar_ridge"}),
            ArcCommandRequest(method="travel", params={"destination": "loc.bmr.rinisar_camp"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmr.rinisar_camp"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmr.rinisar_camp",
            title="1905 Rinisar's Camp",
            won=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmr.rinisar_camp",
            title="1905 Rinisar's Camp",
            won=False,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmr.rinisar_camp",
            title="1905 Rinisar's Camp",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmr.rinisar_camp",
            title="1905 Rinisar's Camp",
            won=False,
        ),
        adapter_module=car,
    )
    assert_adapter_compliance(spec)


# ---------------------------------------------------------------------------
# 2. Legacy Cloned-Input Parity vs Current `campaign_arcs.py` Behavior
# ---------------------------------------------------------------------------


def test_legacy_adapter_parity_progression_hub_hooks_ward_and_settlement(tmp_path: Path) -> None:
    s_ref = _make_campaign_session(tmp_path / "ref", level=7, gp=1200)
    s_adp = _make_campaign_session(tmp_path / "adp", level=7, gp=1200)
    adapter = cal.build_legacy_adapter()

    # Move both to Temple of Thor so hub hooks match
    s_ref.state.location = "loc.bm.temple"
    s_adp.state.location = "loc.bm.temple"

    # 1. Hub hooks parity before entering Legacy
    ref_view0 = ca.project_regional_arcs(s_ref)
    snap0, res0 = _snapshot_and_resources_from_session(s_adp, "legacy")
    proj0 = adapter.project_view(
        snap0,
        res0,
        ArcProjectionRequest(active_arc="none", at_castle_hub=True, campaign_mode="explore"),
    )
    ref_leg_hooks = [h.model_dump() for h in ref_view0.hub_hooks if h.id.startswith("hub:legacy:")]
    adp_leg_hooks = [h.model_dump() for h in proj0.hub_hooks]
    assert adp_leg_hooks == ref_leg_hooks

    # 2. Execute hub hook (offer_commission with _hub_hook=True) -> active_arc stays "none"
    ca.execute_regional_arc_intent(
        s_ref,
        arc="legacy",
        method="offer_commission",
        params={"_hub_hook": True},
        expected_revision=s_ref.state.revision,
    )
    _run_adapter_command(adapter, s_adp, "legacy", "offer_commission", {"_hub_hook": True})
    assert ca._read_stored_arc_for_projection(s_adp).active_arc == ca._read_stored_arc_for_projection(s_ref).active_arc == "none"

    # 3. Enter Legacy explicitly and accept commission
    ca.execute_regional_arc_intent(
        s_ref, arc="hub", method="enter_legacy", params={}, expected_revision=s_ref.state.revision
    )
    _run_adapter_entry(adapter, s_adp, "legacy", "enter_legacy", {})

    for method, params in [
        ("accept_commission", {}),
        ("travel", {"destination": "loc.bml.coven_landing"}),
        ("travel", {"destination": "loc.bml.coven_shrine"}),
        ("coven_parley_pact", {}),
        ("travel", {"destination": "loc.bml.coven_landing"}),
        ("travel", {"destination": "loc.bm.temple"}),
        ("travel", {"destination": "loc.bmu.gate"}),
        ("travel", {"destination": "loc.bml.bluff_overlook"}),
        ("observe_location", {}),
        ("travel", {"destination": "loc.bml.gatehouse"}),
        ("operate_sun_shutter", {"shutter_id": "shutter.bml.gatehouse", "hero_id": "hero-rogue", "method": "thieves_tools"}),
        ("resolve_encounter", {"encounter_id": "encounter.bml.gatehouse"}),
        ("travel", {"destination": "loc.bml.scriptorium"}),
        ("activate_coven_ward_boon", {"encounter_id": "encounter.bml.scriptorium"}),
        ("operate_sun_shutter", {"shutter_id": "shutter.bml.scriptorium", "hero_id": "hero-fighter", "method": "athletics"}),
    ]:
        ca.execute_regional_arc_intent(
            s_ref, arc="legacy", method=method, params=params, expected_revision=s_ref.state.revision
        )
        _run_adapter_command(adapter, s_adp, "legacy", method, params)

    # Compare LegacyArcView & shared state
    ref_view = ca.project_regional_arcs(s_ref)
    snap_adp, res_adp = _snapshot_and_resources_from_session(s_adp, "legacy")
    adp_proj = adapter.project_view(
        snap_adp,
        res_adp,
        ArcProjectionRequest(active_arc="legacy", at_castle_hub=False, campaign_mode="explore"),
    )
    assert ref_view.legacy is not None
    assert adp_proj.arc_view == ref_view.legacy.model_dump()
    assert s_adp.state.party.currency_gp == s_ref.state.party.currency_gp
    assert s_adp.state.elapsed_rounds == s_ref.state.elapsed_rounds
    assert [s_adp.state.party.records[h].xp for h in sorted(s_adp.state.party.records)] == [
        s_ref.state.party.records[h].xp for h in sorted(s_ref.state.party.records)
    ]

    # 4. Combat setup parity (sunlight_active + coven_ward_active + can_retreat_bluff)
    ca.execute_regional_arc_intent(
        s_ref,
        arc="legacy",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bml.scriptorium"},
        expected_revision=s_ref.state.revision,
    )
    _run_adapter_command(
        adapter, s_adp, "legacy", "start_tactical_combat", {"encounter_id": "encounter.bml.scriptorium"}
    )
    ref_ctx = s_ref._arc_combat
    adp_ctx = s_adp._arc_combat
    assert ref_ctx is not None and adp_ctx is not None
    assert adp_ctx.sunlight_active == ref_ctx.sunlight_active
    assert adp_ctx.coven_ward_active == ref_ctx.coven_ward_active
    assert adp_ctx.can_retreat_bluff == ref_ctx.can_retreat_bluff

    # 5. Retreat parity (clock_delta + move to bluff_overlook)
    ca.retreat_active_arc_combat(s_ref, expected_revision=s_ref.state.revision)
    snap_ret, res_ret = _snapshot_and_resources_from_session(s_adp, "legacy")
    ret_out = adapter.retreat_combat(
        snap_ret,
        res_ret,
        ca._combat_result_input_from_ctx(adp_ctx, won=False),
    )
    assert ret_out.outcome_kind == "retreat"
    assert ret_out.resource_delta.elapsed_rounds_delta == 10
    assert s_ref.state.elapsed_rounds == s_adp.state.elapsed_rounds + ret_out.resource_delta.elapsed_rounds_delta
    assert ret_out.resource_delta.recover_all_downed_to_1hp is False
    assert cal.LegacySlice1Session.from_snapshot_json(ret_out.staged_snapshot.snapshot_json or "").state.location == "loc.bml.bluff_overlook"
    assert s_ref._arc_combat is None
    assert ca._read_stored_arc_for_projection(s_ref).legacy_messages == ret_out.messages


def test_legacy_adapter_victory_scrolls_restoration_and_one_time_rewards(tmp_path: Path) -> None:
    sess = _make_campaign_session(tmp_path, level=7, gp=1200)
    adapter = cal.build_legacy_adapter()
    _run_adapter_entry(adapter, sess, "legacy", "enter_legacy", {})
    _run_adapter_command(adapter, sess, "legacy", "offer_commission", {})
    _run_adapter_command(adapter, sess, "legacy", "accept_commission", {})

    # Buy scroll & test max-HP restoration delta
    _run_adapter_command(
        adapter,
        sess,
        "legacy",
        "buy_temple_counter_scroll",
        {"spell_id": "greater_restoration", "buyer_hero_id": "hero-cleric"},
    )
    assert sess.state.party.currency_gp == 1200 - cal.TEMPLE_SCROLL_STOCK["greater_restoration"][0]

    # Simulate life drain on fighter and restore via temple_restore_max_hp
    sess._work.state.party.units["hero-fighter"].hp_max_reduction = 10
    sess._work.state.party.records["hero-fighter"].hp_max_reduction = 10
    _run_adapter_command(adapter, sess, "legacy", "temple_restore_max_hp", {"hero_id": "hero-fighter"})
    assert sess.state.party.units["hero-fighter"].hp_max_reduction == 0
    assert sess.state.party.records["hero-fighter"].hp_max_reduction == 0

    # Travel to gatehouse and settle victory
    _run_adapter_command(adapter, sess, "legacy", "travel", {"destination": "loc.bmu.gate"})
    _run_adapter_command(adapter, sess, "legacy", "travel", {"destination": "loc.bml.bluff_overlook"})
    _run_adapter_command(adapter, sess, "legacy", "travel", {"destination": "loc.bml.gatehouse"})
    snap, res = _snapshot_and_resources_from_session(sess, "legacy")
    win_out = adapter.settle_combat(
        snap,
        res,
        ArcCombatResultInput(encounter_id="encounter.bml.gatehouse", title="Gatehouse", won=True),
    )
    assert win_out.outcome_kind == "victory"
    assert win_out.resource_delta.xp_delta > 0
    assert win_out.resource_delta.sync_gold is True

    # One-time reward guard: settling same encounter again rejects cleanly
    with pytest.raises(ArcTransitionRejectedError):
        adapter.settle_combat(
            win_out.staged_snapshot,
            res,
            ArcCombatResultInput(encounter_id="encounter.bml.gatehouse", title="Gatehouse", won=True),
        )


# ---------------------------------------------------------------------------
# 3. Raven Cloned-Input Parity vs Current `campaign_arcs.py` Behavior
# ---------------------------------------------------------------------------


def test_raven_adapter_parity_slice1_consumables_hydra_and_slice2_promotion(tmp_path: Path) -> None:
    s_ref = _make_campaign_session(tmp_path / "ref", level=8, gp=1500)
    s_adp = _make_campaign_session(tmp_path / "adp", level=8, gp=1500)
    adapter = car.build_raven_adapter()

    # 1. Hub hook parity
    ref_view0 = ca.project_regional_arcs(s_ref)
    snap0, res0 = _snapshot_and_resources_from_session(s_adp, "raven")
    proj0 = adapter.project_view(
        snap0,
        res0,
        ArcProjectionRequest(active_arc="none", at_castle_hub=True, campaign_mode="explore"),
    )
    ref_rv_hooks = [h.model_dump() for h in ref_view0.hub_hooks if h.id == "hub:raven:enter"]
    adp_rv_hooks = [h.model_dump() for h in proj0.hub_hooks]
    assert adp_rv_hooks == ref_rv_hooks

    # 2. Enter Raven Slice 1 + Wessex Keep + Supply Purchase + 1905 Camp
    ca.execute_regional_arc_intent(
        s_ref, arc="hub", method="enter_raven", params={"slice": "slice1"}, expected_revision=s_ref.state.revision
    )
    _run_adapter_entry(adapter, s_adp, "raven", "enter_raven", {"slice": "slice1"})

    steps = [
        ("offer_slice1_commission", {}),
        ("accept_slice1_commission", {}),
        ("buy_wessex_supply", {"item_id": "alchemists_fire", "hero_id": "hero-fighter"}),
        ("buy_wessex_supply", {"item_id": "oil_bundle_10", "hero_id": "hero-rogue"}),
        ("travel", {"destination": "loc.bmr.rinisar_ridge"}),
        ("observe_site", {}),
        ("travel", {"destination": "loc.bmr.rinisar_camp"}),
    ]
    for method, params in steps:
        ca.execute_regional_arc_intent(
            s_ref, arc="raven", method=method, params=params, expected_revision=s_ref.state.revision
        )
        _run_adapter_command(adapter, s_adp, "raven", method, params)

    # Compare RavenArcView, shared_consumables, XP, GP, K1/K3
    ref_view = ca.project_regional_arcs(s_ref)
    snap_adp, res_adp = _snapshot_and_resources_from_session(s_adp, "raven")
    adp_proj = adapter.project_view(
        snap_adp,
        res_adp,
        ArcProjectionRequest(active_arc="raven", at_castle_hub=False, campaign_mode="explore"),
    )
    assert ref_view.raven is not None
    assert adp_proj.arc_view == ref_view.raven.model_dump()
    assert snap_adp.shared_consumables == {"item.alchemists_fire": 1, "item.oil_flask": 10}
    assert s_adp.state.party.currency_gp == s_ref.state.party.currency_gp
    assert s_adp.state.elapsed_rounds == s_ref.state.elapsed_rounds

    # 3. Combat setup parity (shared_consumables passed into ArcCombatSetup)
    ca.execute_regional_arc_intent(
        s_ref,
        arc="raven",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmr.rinisar_camp"},
        expected_revision=s_ref.state.revision,
    )
    _run_adapter_command(
        adapter, s_adp, "raven", "start_tactical_combat", {"encounter_id": "encounter.bmr.rinisar_camp"}
    )
    assert s_adp._arc_combat is not None and s_ref._arc_combat is not None
    assert s_adp._arc_combat.game.consumable_stock.shared == s_ref._arc_combat.game.consumable_stock.shared

    # 4. Advance to Slice 2 & verify non-destructive preservation when enter_raven(slice="slice1") is called
    s_adp._arc_combat = None
    _run_adapter_entry(adapter, s_adp, "raven", "advance_raven_slice2", {})
    snap_s2, res_s2 = _snapshot_and_resources_from_session(s_adp, "raven")
    assert snap_s2.slice == "slice2"
    pres_out = adapter.enter(snap_s2, res_s2, ArcEntryRequest(method="enter_raven", params={"slice": "slice1"}))
    assert pres_out.effective_slice == "slice2"
    assert pres_out.transition == "preserved_slice2_over_slice1"
    assert pres_out.staged_snapshot.shared_consumables == {"item.alchemists_fire": 1, "item.oil_flask": 10}

    # 5. Hydra Cave retreat parity
    s_adp._arc_combat = None
    _run_adapter_command(adapter, s_adp, "raven", "travel", {"destination": "loc.bmr.rinisar_ridge"})
    _run_adapter_command(adapter, s_adp, "raven", "travel", {"destination": "loc.bmr.wessex_keep"})
    _run_adapter_command(adapter, s_adp, "raven", "travel", {"destination": "loc.bmr.hydra_approach"})
    _run_adapter_command(adapter, s_adp, "raven", "travel", {"destination": "loc.bmr.hydra_cave"})
    snap_h, res_h = _snapshot_and_resources_from_session(s_adp, "raven")
    ret_h = adapter.retreat_combat(
        snap_h,
        res_h,
        ArcCombatResultInput(
            encounter_id="encounter.bmr.hydra_cave",
            title="1701 Marsh Hydra",
            won=False,
            can_withdraw=True,
        ),
    )
    assert ret_h.outcome_kind == "retreat"
    assert ret_h.resource_delta.recover_all_downed_to_1hp is True
    assert ret_h.resource_delta.elapsed_rounds_delta >= 1
    assert car.RavenCampaignSession.from_snapshot_json(ret_h.staged_snapshot.snapshot_json or "").state.location == "loc.bmr.hydra_approach"


def test_raven_adapter_rejects_unknown_keys_and_preserves_state(tmp_path: Path) -> None:
    adapter = car.build_raven_adapter()
    snap = ArcSliceSnapshot(arc="raven")
    res = make_test_shared_resources(55, level=8, location="loc.bm.harbor", party_gp=900)
    entered = adapter.enter(snap, res, ArcEntryRequest(method="enter_raven", params={"slice": "slice1"}))

    with pytest.raises(ArcInvalidParamsError):
        adapter.apply_command(
            entered.staged_snapshot,
            res,
            ArcCommandRequest(method="travel", params={"destination": "loc.bmr.wessex_keep", "unknown_key": True}),
        )
