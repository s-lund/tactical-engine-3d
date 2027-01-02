"""Reusable typed regional arc-adapter compliance test matrix (R6 Task A1a).

Exports `AdapterComplianceSpec` and `assert_adapter_compliance(...)` so `A1b`
(Borders), `A2` (Legacy & Raven), `A3` (Vasan & Smoking Bay), and `A4`
(integrated registry) can verify their adapters against the shared contract
without registry edits.

Verifies:
1. Protocol conformance, registry uniqueness, and zero direct SQLite/storage writes.
2. Typed entry & resume semantics (non-destructive re-entry, Slice 2 preservation).
3. Unknown commands and invalid typed parameters reject cleanly (HTTP 400) with
   zero mutation to staged arc state or shared campaign resources/RNG.
4. Deterministic replay from identical initial state, resources, and RNG seed.
5. Read-only view projection leaves state, resources, and RNG untouched.
6. Combat setup and staged victory/defeat/retreat/concede outcomes.
7. HTTP error semantics (`400`, `404`, `409`, `422`) and `campaign_api_models`
   REST wire-shape & backward-compatible import preservation.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
import inspect
import json
from pathlib import Path
import random
from typing import Annotated, Any, Callable, Literal

from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field, ValidationError
import pytest

from adventure import district_state as d
from adventure.campaign_regions import ArcName, ArcSlice
from adventure.k1_factions import BLACKMARSH_ALL_KNOWLEDGE, BLACKMARSH_FACTIONS, initialize_faction_ledger
from adventure.k3_travel import (
    BLACKMARSH_ALL_LARGE_FORCES,
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_SIGNALS,
    BLACKMARSH_RAVEN_CLOCKS,
    BLACKMARSH_SMOKING_BAY_CLOCKS,
    BLACKMARSH_VASAN_CLOCKS,
    initialize_travel_ledger,
)
import campaign_api
import campaign_api_models as m
import campaign_arc_contract as c
from campaign_arc_contract import (
    ArcAdapterDescriptor,
    ArcAdapterError,
    ArcCombatResultInput,
    ArcCombatSetup,
    ArcCombatSetupOutcome,
    ArcCombatSetupRequest,
    ArcCombatantSpec,
    ArcCommandOutcome,
    ArcCommandRequest,
    ArcCorruptStateError,
    ArcEntryOutcome,
    ArcEntryRequest,
    ArcInvalidParamsError,
    ArcLaunchIntentSpec,
    ArcProjectedAction,
    ArcProjectedOption,
    ArcProjectionOutcome,
    ArcProjectionRequest,
    ArcResourceDelta,
    ArcResumeOutcome,
    ArcResumeRequest,
    ArcSettlementOutcome,
    ArcSharedResources,
    ArcSliceSnapshot,
    ArcStateConflictError,
    ArcTransitionRejectedError,
    ArcUnknownCommandError,
    RegionalArcAdapter,
    RegionalArcRegistry,
    StrictInt,
    StrictStr,
    ValidatedArcCommand,
    clone_rng,
    reject_destructive_params,
    validate_typed_params,
)
import campaign_packages
from campaign_player import PlayerCampaignSession, project
from models import CharacterDraft
from persist import JsonStore, set_store
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from test_session_runtime import Tab


# ---------------------------------------------------------------------------
# Reusable Shared-Resource Factory & State Fingerprinting Helpers
# ---------------------------------------------------------------------------


def make_test_shared_resources(
    seed: int = 42,
    *,
    level: int = 5,
    location: str = "loc.bm.harbor",
    party_gp: int = 600,
    elapsed_rounds: int = 0,
    campaign_id: str = "00000000-0000-4000-8000-000000000001",
    revision: int = 1,
) -> ArcSharedResources:
    """Build deterministic, storage-free `ArcSharedResources` for adapter compliance tests."""
    specs = [
        ("hero-fighter", "Bram", "fighter", "champion", "soldier"),
        ("hero-cleric", "Sera", "cleric", "life_domain", "acolyte"),
        ("hero-wizard", "Tamsin", "wizard", "evoker", "sage"),
        ("hero-rogue", "Corin", "rogue", "thief", "criminal"),
    ]
    records: dict[str, Any] = {}
    units: dict[str, Any] = {}
    for idx, (hid, name, cls_id, subclass, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=hid,
        )
        rec.class_level = level
        rec.subclass = subclass
        rec.hp = rec.hp_max = 48 if cls_id == "fighter" else 38
        rec.xp = 6500
        rec.gold_gp = party_gp if idx == 0 else 0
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

    k1 = initialize_faction_ledger(
        BLACKMARSH_FACTIONS,
        BLACKMARSH_ALL_KNOWLEDGE,
        initially_known_factions={
            "faction.bm.rangers",
            "faction.bm.greywood_court",
            "faction.bm.temple_thor",
            "faction.bm.ostrobards",
        },
    )
    k3 = initialize_travel_ledger(
        clocks={
            **BLACKMARSH_BORDERS_CLOCKS,
            **BLACKMARSH_RAVEN_CLOCKS,
            **BLACKMARSH_VASAN_CLOCKS,
            **BLACKMARSH_SMOKING_BAY_CLOCKS,
        },
        signals=BLACKMARSH_BORDERS_SIGNALS,
        large_forces=BLACKMARSH_ALL_LARGE_FORCES,
        initial_rations_days=6,
        initial_water_days=6,
    )
    return ArcSharedResources(
        campaign_id=campaign_id,
        revision=revision,
        location=location,
        mode="explore",
        elapsed_rounds=elapsed_rounds,
        party_gp=party_gp,
        party_xp_remainder=0,
        party_units=units,
        party_records=records,
        k1_factions=k1,
        k3_travel=k3,
        rng=random.Random(seed),
        hub_locations=frozenset({"loc.bm.harbor", "loc.bm.temple", "loc.bm.inn", "loc.bmu.gate"}),
        harbor_text=("Castle Blackmarsh Harbor", "Coastal dockyard."),
    )


def snapshot_fingerprint(snapshot: ArcSliceSnapshot) -> str:
    """Canonical JSON fingerprint for an `ArcSliceSnapshot`."""
    return json.dumps(snapshot.model_dump(mode="json"), sort_keys=True)


def resources_fingerprint(resources: ArcSharedResources) -> dict[str, Any]:
    """Canonical deep snapshot of `ArcSharedResources` including PRNG state."""
    return {
        "campaign_id": resources.campaign_id,
        "revision": resources.revision,
        "location": resources.location,
        "mode": resources.mode,
        "elapsed_rounds": resources.elapsed_rounds,
        "party_gp": resources.party_gp,
        "party_xp_remainder": resources.party_xp_remainder,
        "party_units": {k: u.model_dump(mode="json") for k, u in sorted(resources.party_units.items())},
        "party_records": {k: r.model_dump(mode="json") for k, r in sorted(resources.party_records.items())},
        "k1_factions": resources.k1_factions.model_dump(mode="json"),
        "k3_travel": resources.k3_travel.model_dump(mode="json"),
        "rng_state": resources.rng.getstate(),
        "last_rest_round": resources.last_rest_round,
    }


def _apply_delta_to_resources_for_replay(
    resources: ArcSharedResources,
    delta: ArcResourceDelta,
    rng_state: Any = None,
) -> ArcSharedResources:
    """In-memory helper mirroring coordinator application of staged resource deltas."""
    updated = resources.clone()
    for hid, spent in delta.goodberries_consumed.items():
        if hid in updated.party_units:
            mods = getattr(updated.party_units[hid], "spell_modifiers", None)
            if isinstance(mods, dict) and isinstance(mods.get("goodberries"), dict):
                rem = max(0, int(mods["goodberries"].get("count", 0)) - spent)
                if rem > 0:
                    mods["goodberries"]["count"] = rem
                else:
                    mods.pop("goodberries", None)
    updated.party_gp = max(0, updated.party_gp + delta.gold_gp_delta)
    if (delta.gold_gp_delta != 0 or delta.sync_gold) and updated.party_records:
        first_hid = sorted(updated.party_records)[0]
        for hid, rec in updated.party_records.items():
            rec.gold_gp = updated.party_gp if hid == first_hid else 0
    updated.elapsed_rounds += delta.elapsed_rounds_delta
    if delta.k1_factions is not None:
        updated.k1_factions = delta.k1_factions.model_copy(deep=True)
    if delta.k3_travel is not None:
        updated.k3_travel = delta.k3_travel.model_copy(deep=True)
    for hid, hdelta in delta.hero_updates.items():
        if hid in updated.party_units:
            u = updated.party_units[hid]
            r = updated.party_records[hid]
            if hdelta.hp is not None:
                u.hp = hdelta.hp
                r.hp = hdelta.hp
            if hdelta.hp_max is not None:
                u.hp_max = hdelta.hp_max
                r.hp_max = hdelta.hp_max
            if hdelta.hp_max_reduction is not None:
                u.hp_max_reduction = hdelta.hp_max_reduction
                r.hp_max_reduction = hdelta.hp_max_reduction
            if hdelta.dead is not None:
                u.dead = hdelta.dead
    if delta.recover_all_downed_to_1hp:
        for hid, u in updated.party_units.items():
            if u.dead or u.hp <= 0:
                u.dead = False
                u.hp = max(1, min(u.hp_max, 1))
                updated.party_records[hid].hp = u.hp
    if rng_state is not None:
        updated.rng.setstate(rng_state)
    return updated


# ---------------------------------------------------------------------------
# Reusable Adapter Compliance Specification & Assertion Matrix
# ---------------------------------------------------------------------------


@dataclass
class AdapterComplianceSpec:
    """Reusable compliance matrix specification for any `RegionalArcAdapter`."""

    adapter: RegionalArcAdapter
    fresh_snapshot: ArcSliceSnapshot
    resources_factory: Callable[[int], ArcSharedResources]
    entry_request: ArcEntryRequest
    slice2_entry_request: ArcEntryRequest | None = None
    slice1_downgrade_request: ArcEntryRequest | None = None
    invalid_entry_requests: list[ArcEntryRequest] = field(default_factory=list)
    valid_command_sequence: list[ArcCommandRequest] = field(default_factory=list)
    unknown_commands: list[ArcCommandRequest] = field(default_factory=list)
    invalid_param_commands: list[ArcCommandRequest] = field(default_factory=list)
    rejected_commands: list[ArcCommandRequest] = field(default_factory=list)
    pre_combat_commands: list[ArcCommandRequest] = field(default_factory=list)
    combat_setup_request: ArcCombatSetupRequest | None = None
    victory_result: ArcCombatResultInput | None = None
    defeat_result: ArcCombatResultInput | None = None
    retreat_result: ArcCombatResultInput | None = None
    concede_result: ArcCombatResultInput | None = None
    adapter_module: Any | None = None


_FORBIDDEN_STORAGE_IMPORTS = frozenset({"sqlite3", "persist"})
_FORBIDDEN_STORAGE_SYMBOLS = frozenset({"CampaignStore", "ArcStore", "JsonStore"})


def assert_zero_direct_storage_coupling(module: Any) -> None:
    """Verify an adapter module has zero direct SQLite/storage writer imports."""
    src_path = Path(inspect.getfile(module))
    tree = ast.parse(src_path.read_text(encoding="utf-8"), filename=str(src_path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_pkg = alias.name.split(".")[0]
                assert root_pkg not in _FORBIDDEN_STORAGE_IMPORTS, (
                    f"{src_path.name} imports forbidden storage module {alias.name!r}"
                )
        elif isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[0]
            assert mod not in _FORBIDDEN_STORAGE_IMPORTS, (
                f"{src_path.name} imports from forbidden storage module {node.module!r}"
            )
            for alias in node.names:
                assert alias.name not in _FORBIDDEN_STORAGE_SYMBOLS, (
                    f"{src_path.name} imports forbidden storage symbol {alias.name!r}"
                )


def assert_adapter_protocol_and_registry(adapter: RegionalArcAdapter) -> None:
    """Verify protocol conformance, valid descriptor, and duplicate-registration guards."""
    assert isinstance(adapter, RegionalArcAdapter)
    desc = adapter.descriptor
    assert isinstance(desc, ArcAdapterDescriptor)
    assert desc.arc in {"borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"}
    assert desc.supported_slices
    assert desc.entry_methods

    reg = RegionalArcRegistry()
    reg.register(adapter)
    assert reg.get(desc.arc) is adapter
    for em in desc.entry_methods:
        assert reg.resolve_entry_method(em) is adapter
    with pytest.raises(ValueError, match="duplicate_arc_adapter_registration"):
        reg.register(adapter)


def assert_entry_and_resume_contract(spec: AdapterComplianceSpec) -> ArcSliceSnapshot:
    """Verify entry, resume, non-destructive Slice 2 preservation, and input immutability."""
    adapter = spec.adapter
    snap0 = spec.fresh_snapshot.model_copy(deep=True)
    res0 = spec.resources_factory(101)
    snap0_fp = snapshot_fingerprint(snap0)
    res0_fp = resources_fingerprint(res0)

    # Resuming an unstarted snapshot must report present=False without mutating inputs.
    unstarted = adapter.resume(snap0, res0, ArcResumeRequest())
    assert isinstance(unstarted, ArcResumeOutcome)
    assert unstarted.present is False
    assert snapshot_fingerprint(snap0) == snap0_fp
    assert resources_fingerprint(res0) == res0_fp

    # Invalid/destructive entry requests must fail with HTTP-400-mapped ValueError and zero mutation.
    for bad_entry in spec.invalid_entry_requests:
        with pytest.raises(ArcAdapterError) as exc_info:
            adapter.enter(snap0, res0, bad_entry)
        assert campaign_api.failure(exc_info.value).status_code == 400
        assert snapshot_fingerprint(snap0) == snap0_fp
        assert resources_fingerprint(res0) == res0_fp

    # Valid entry returns staged outcome without mutating caller inputs.
    entry_out = adapter.enter(snap0, res0, spec.entry_request)
    assert isinstance(entry_out, ArcEntryOutcome)
    assert entry_out.arc == adapter.descriptor.arc
    assert entry_out.staged_snapshot.snapshot_json is not None
    assert snapshot_fingerprint(snap0) == snap0_fp
    assert resources_fingerprint(res0) == res0_fp

    # Resume on entered snapshot returns present=True and preserves snapshot without reset.
    entered_res = _apply_delta_to_resources_for_replay(res0, entry_out.resource_delta, entry_out.rng_state)
    entered_snap = entry_out.staged_snapshot.model_copy(deep=True)
    entered_fp = snapshot_fingerprint(entered_snap)
    resumed = adapter.resume(entered_snap, entered_res, ArcResumeRequest())
    assert resumed.present is True
    assert snapshot_fingerprint(entered_snap) == entered_fp

    if spec.slice2_entry_request is not None:
        s2_out = adapter.enter(entered_snap, entered_res, spec.slice2_entry_request)
        assert s2_out.effective_slice == "slice2"
        s2_snap = s2_out.staged_snapshot.model_copy(deep=True)
        s2_res = _apply_delta_to_resources_for_replay(entered_res, s2_out.resource_delta, s2_out.rng_state)

        # Repeating Slice 2 entry must stay idempotent in Slice 2.
        repeat_s2 = adapter.enter(s2_snap, s2_res, spec.slice2_entry_request)
        assert repeat_s2.effective_slice == "slice2"
        assert repeat_s2.staged_snapshot.slice == "slice2"

        # Requesting Slice 1 while in Slice 2 must preserve Slice 2 (never downgrade).
        if spec.slice1_downgrade_request is not None:
            preserved = adapter.enter(s2_snap, s2_res, spec.slice1_downgrade_request)
            assert preserved.effective_slice == "slice2"
            assert preserved.staged_snapshot.slice == "slice2"
            assert preserved.transition == "preserved_slice2_over_slice1"

    return entry_out.staged_snapshot


def assert_unknown_and_invalid_commands_leave_state_unchanged(spec: AdapterComplianceSpec) -> None:
    """Verify unknown commands and invalid typed parameters reject with HTTP 400 and zero mutation."""
    adapter = spec.adapter
    res0 = spec.resources_factory(202)
    entry_out = adapter.enter(spec.fresh_snapshot.model_copy(deep=True), res0, spec.entry_request)
    snap = entry_out.staged_snapshot
    res = _apply_delta_to_resources_for_replay(res0, entry_out.resource_delta, entry_out.rng_state)

    # Advance once through valid commands if available so rejection is tested on progressed state too.
    if spec.valid_command_sequence:
        cmd_out = adapter.apply_command(snap, res, spec.valid_command_sequence[0])
        snap = cmd_out.staged_snapshot
        res = _apply_delta_to_resources_for_replay(res, cmd_out.resource_delta, cmd_out.rng_state)

    snap_before = snapshot_fingerprint(snap)
    res_before = resources_fingerprint(res)

    for bad_cmd in spec.unknown_commands:
        with pytest.raises(ArcUnknownCommandError) as exc_info:
            adapter.validate_command(snap, res, bad_cmd)
        assert campaign_api.failure(exc_info.value).status_code == 400
        with pytest.raises(ArcUnknownCommandError) as exc_info2:
            adapter.apply_command(snap, res, bad_cmd)
        assert campaign_api.failure(exc_info2.value).status_code == 400
        assert snapshot_fingerprint(snap) == snap_before
        assert resources_fingerprint(res) == res_before

    for invalid_cmd in spec.invalid_param_commands:
        with pytest.raises(ArcAdapterError) as exc_info:
            adapter.validate_command(snap, res, invalid_cmd)
        assert campaign_api.failure(exc_info.value).status_code == 400
        with pytest.raises(ArcAdapterError) as exc_info2:
            adapter.apply_command(snap, res, invalid_cmd)
        assert campaign_api.failure(exc_info2.value).status_code == 400
        assert snapshot_fingerprint(snap) == snap_before
        assert resources_fingerprint(res) == res_before

    for rejected_cmd in spec.rejected_commands:
        with pytest.raises(ArcAdapterError) as exc_info:
            adapter.apply_command(snap, res, rejected_cmd)
        assert campaign_api.failure(exc_info.value).status_code == 400
        assert snapshot_fingerprint(snap) == snap_before
        assert resources_fingerprint(res) == res_before


def assert_deterministic_replay(spec: AdapterComplianceSpec) -> None:
    """Verify two runs from identical seed/inputs produce identical staged state, deltas, and RNG."""
    adapter = spec.adapter

    def _run_sequence() -> list[tuple[str, dict[str, Any], Any, dict[str, Any]]]:
        res = spec.resources_factory(303)
        entry_out = adapter.enter(spec.fresh_snapshot.model_copy(deep=True), res, spec.entry_request)
        snap = entry_out.staged_snapshot
        res = _apply_delta_to_resources_for_replay(res, entry_out.resource_delta, entry_out.rng_state)
        trace: list[tuple[str, dict[str, Any], Any, dict[str, Any]]] = [
            (
                snapshot_fingerprint(snap),
                entry_out.resource_delta.model_dump(mode="json"),
                entry_out.rng_state,
                adapter.project_view(
                    snap,
                    res,
                    ArcProjectionRequest(active_arc=adapter.descriptor.arc, at_castle_hub=False),
                ).model_dump(mode="json"),
            )
        ]
        for cmd in spec.valid_command_sequence:
            validated = adapter.validate_command(snap, res, cmd)
            assert isinstance(validated, ValidatedArcCommand)
            out = adapter.apply_command(snap, res, cmd)
            snap = out.staged_snapshot
            res = _apply_delta_to_resources_for_replay(res, out.resource_delta, out.rng_state)
            proj = adapter.project_view(
                snap,
                res,
                ArcProjectionRequest(active_arc=adapter.descriptor.arc, at_castle_hub=False),
            )
            trace.append(
                (
                    snapshot_fingerprint(snap),
                    out.resource_delta.model_dump(mode="json"),
                    out.rng_state,
                    proj.model_dump(mode="json"),
                )
            )
        return trace

    assert _run_sequence() == _run_sequence()


def assert_projection_is_readonly(spec: AdapterComplianceSpec) -> None:
    """Verify `project_view` never mutates snapshot, resources, or RNG across states."""
    adapter = spec.adapter
    res0 = spec.resources_factory(404)
    snap0 = spec.fresh_snapshot.model_copy(deep=True)
    snap0_fp = snapshot_fingerprint(snap0)
    res0_fp = resources_fingerprint(res0)

    proj0 = adapter.project_view(snap0, res0, ArcProjectionRequest(active_arc="none", at_castle_hub=True))
    assert isinstance(proj0, ArcProjectionOutcome)
    assert snapshot_fingerprint(snap0) == snap0_fp
    assert resources_fingerprint(res0) == res0_fp

    entry_out = adapter.enter(snap0, res0, spec.entry_request)
    snap1 = entry_out.staged_snapshot
    res1 = _apply_delta_to_resources_for_replay(res0, entry_out.resource_delta, entry_out.rng_state)
    snap1_fp = snapshot_fingerprint(snap1)
    res1_fp = resources_fingerprint(res1)

    proj1_a = adapter.project_view(snap1, res1, ArcProjectionRequest(active_arc=adapter.descriptor.arc))
    proj1_b = adapter.project_view(snap1, res1, ArcProjectionRequest(active_arc=adapter.descriptor.arc))
    assert proj1_a.model_dump(mode="json") == proj1_b.model_dump(mode="json")
    assert snapshot_fingerprint(snap1) == snap1_fp
    assert resources_fingerprint(res1) == res1_fp


def assert_combat_setup_and_staged_outcomes(spec: AdapterComplianceSpec) -> None:
    """Verify combat setup plus staged victory, defeat, retreat, and concede outcomes."""
    if spec.combat_setup_request is None:
        return
    adapter = spec.adapter
    res = spec.resources_factory(505)
    entry_out = adapter.enter(spec.fresh_snapshot.model_copy(deep=True), res, spec.entry_request)
    snap = entry_out.staged_snapshot
    res = _apply_delta_to_resources_for_replay(res, entry_out.resource_delta, entry_out.rng_state)
    for cmd in spec.pre_combat_commands:
        out = adapter.apply_command(snap, res, cmd)
        snap = out.staged_snapshot
        res = _apply_delta_to_resources_for_replay(res, out.resource_delta, out.rng_state)

    snap_before = snapshot_fingerprint(snap)
    res_before = resources_fingerprint(res)
    setup_out = adapter.setup_combat(snap, res, spec.combat_setup_request)
    assert isinstance(setup_out, ArcCombatSetupOutcome)
    assert setup_out.combat_setup.arc == adapter.descriptor.arc
    assert setup_out.combat_setup.combatant_specs
    assert snapshot_fingerprint(snap) == snap_before
    assert resources_fingerprint(res) == res_before

    combat_snap = setup_out.staged_snapshot
    combat_res = _apply_delta_to_resources_for_replay(res, setup_out.resource_delta, setup_out.rng_state)

    if spec.defeat_result is not None:
        defeat_out = adapter.settle_combat(combat_snap, combat_res, spec.defeat_result)
        assert isinstance(defeat_out, ArcSettlementOutcome)
        assert defeat_out.outcome_kind == "defeat"
        assert defeat_out.resource_delta.recover_all_downed_to_1hp is True
        assert snapshot_fingerprint(combat_snap) == snapshot_fingerprint(setup_out.staged_snapshot)

    if spec.retreat_result is not None:
        retreat_out = adapter.retreat_combat(combat_snap, combat_res, spec.retreat_result)
        assert isinstance(retreat_out, ArcSettlementOutcome)
        assert retreat_out.outcome_kind == "retreat"

    if spec.concede_result is not None:
        # Unconfirmed concession and non-wiped concession must reject (HTTP 400) with zero mutation.
        for bad_kwargs in (
            {"confirmed": False, "all_players_downed": True},
            {"confirmed": True, "all_players_downed": False},
        ):
            with pytest.raises(ArcTransitionRejectedError) as exc_info:
                adapter.concede_combat(combat_snap, combat_res, spec.concede_result, **bad_kwargs)
            assert campaign_api.failure(exc_info.value).status_code == 400
            assert snapshot_fingerprint(combat_snap) == snapshot_fingerprint(setup_out.staged_snapshot)

        concede_out = adapter.concede_combat(
            combat_snap,
            combat_res,
            spec.concede_result,
            confirmed=True,
            all_players_downed=True,
        )
        assert concede_out.outcome_kind == "concede"
        assert concede_out.resource_delta.recover_all_downed_to_1hp is True

    if spec.victory_result is not None:
        victory_out = adapter.settle_combat(combat_snap, combat_res, spec.victory_result)
        assert isinstance(victory_out, ArcSettlementOutcome)
        assert victory_out.outcome_kind == "victory"


def assert_adapter_compliance(spec: AdapterComplianceSpec) -> None:
    """Run the full contract compliance matrix against a regional arc adapter."""
    if spec.adapter_module is not None:
        assert_zero_direct_storage_coupling(spec.adapter_module)
    assert_adapter_protocol_and_registry(spec.adapter)
    assert_entry_and_resume_contract(spec)
    assert_unknown_and_invalid_commands_leave_state_unchanged(spec)
    assert_deterministic_replay(spec)
    assert_projection_is_readonly(spec)
    assert_combat_setup_and_staged_outcomes(spec)


# ---------------------------------------------------------------------------
# Reference Pilot Adapter (Exercises the Reusable Matrix in TKT-4)
# ---------------------------------------------------------------------------


class _PilotState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    slice: ArcSlice = "slice1"
    location: str = "loc.bm.harbor"
    patrols_scouted: int = 0
    encounter_resolved: bool = False
    party_xp: int = 0
    party_gp: int = 0


class _ScoutParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sector: StrictStr = Field(min_length=1)
    rations_spent: Annotated[int, Field(strict=True, ge=0, le=5)] = 0


class _StartCombatParams(BaseModel):
    model_config = ConfigDict(extra="forbid")
    encounter_id: StrictStr = Field(min_length=1)


class _ReferencePilotAdapter:
    """In-memory reference implementation proving the `RegionalArcAdapter` contract."""

    descriptor = ArcAdapterDescriptor(
        arc="borders",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_borders", "advance_borders_slice2"),
        slice2_advance_methods=("advance_borders_slice2",),
        allowed_methods_by_slice={
            "slice1": frozenset({"scout_sector", "start_tactical_combat"}),
            "slice2": frozenset({"scout_sector", "start_tactical_combat"}),
        },
    )

    def _decode(self, snapshot: ArcSliceSnapshot) -> _PilotState | None:
        if snapshot.snapshot_json is None:
            return None
        try:
            return _PilotState.model_validate_json(snapshot.snapshot_json)
        except ValidationError as exc:
            raise ArcCorruptStateError(f"corrupt_pilot_snapshot:{exc}", arc="borders") from exc

    def enter(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcEntryRequest,
    ) -> ArcEntryOutcome:
        reject_destructive_params(request.params, arc="borders", method=request.method)
        allowed_keys = {"slice"} if not request.advance_slice2 else set()
        extra = sorted(k for k in request.params if k not in allowed_keys)
        if extra:
            raise ArcInvalidParamsError(
                f"unexpected_borders_entry_params:{','.join(extra)}",
                code="unexpected_borders_entry_params",
                arc="borders",
                method=request.method,
            )
        req_slice: str | None = "slice2" if request.advance_slice2 else request.params.get("slice", request.requested_slice)
        if req_slice is None:
            req_slice = snapshot.slice or "slice1"
        if type(req_slice) is not str or req_slice not in {"slice1", "slice2"}:
            raise ArcInvalidParamsError(
                f"invalid_borders_slice:{req_slice!r}",
                code="invalid_borders_slice",
                arc="borders",
                method=request.method,
            )
        existing = self._decode(snapshot)
        if existing is not None:
            if existing.slice == "slice2" and req_slice == "slice1":
                transition: Literal["fresh", "resumed", "promoted_slice2", "preserved_slice2_over_slice1"] = (
                    "preserved_slice2_over_slice1"
                )
                effective: ArcSlice = "slice2"
            elif existing.slice == "slice1" and req_slice == "slice2":
                existing.slice = "slice2"
                transition = "promoted_slice2"
                effective = "slice2"
            else:
                transition = "resumed"
                effective = existing.slice
            state_obj = existing
        else:
            effective = req_slice  # type: ignore[assignment]
            transition = "fresh"
            state_obj = _PilotState(slice=effective, party_gp=resources.party_gp)
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=effective,
            snapshot_json=state_obj.model_dump_json(),
            messages=[f"Borders ({effective}) active."],
        )
        return ArcEntryOutcome(
            arc="borders",
            effective_slice=effective,
            transition=transition,
            staged_snapshot=staged,
            messages=list(staged.messages),
        )

    def resume(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcResumeRequest,
    ) -> ArcResumeOutcome:
        existing = self._decode(snapshot)
        if existing is None:
            return ArcResumeOutcome(arc="borders", present=False, staged_snapshot=snapshot.model_copy(deep=True))
        existing.party_gp = resources.party_gp
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=existing.slice,
            snapshot_json=existing.model_dump_json(),
            messages=list(snapshot.messages),
        )
        return ArcResumeOutcome(
            arc="borders",
            present=True,
            effective_slice=existing.slice,
            staged_snapshot=staged,
            messages=list(staged.messages),
        )

    def validate_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ValidatedArcCommand:
        state_obj = self._decode(snapshot)
        sl = state_obj.slice if state_obj is not None else (snapshot.slice or "slice1")
        allowed = self.descriptor.allowed_methods_by_slice.get(sl, frozenset())
        if request.method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_borders_action:{request.method}",
                code="unknown_borders_action",
                arc="borders",
                method=request.method,
            )
        reject_destructive_params(request.params, arc="borders", method=request.method)
        if request.method == "scout_sector":
            validated = validate_typed_params(_ScoutParams, request.params, arc="borders", method=request.method)
            return ValidatedArcCommand(
                arc="borders",
                method=request.method,
                canonical_method=request.method,
                params=validated.model_dump(),
                hub_hook=request.hub_hook,
            )
        validated_combat = validate_typed_params(
            _StartCombatParams, request.params, arc="borders", method=request.method
        )
        return ValidatedArcCommand(
            arc="borders",
            method=request.method,
            canonical_method=request.method,
            params=validated_combat.model_dump(),
            hub_hook=request.hub_hook,
            is_combat_launch=True,
        )

    def apply_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ArcCommandOutcome:
        validated = self.validate_command(snapshot, resources, request)
        if validated.is_combat_launch:
            setup_out = self.setup_combat(
                snapshot,
                resources,
                ArcCombatSetupRequest(encounter_id=validated.params["encounter_id"]),
            )
            return ArcCommandOutcome(
                arc="borders",
                method=request.method,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
                rng_state=setup_out.rng_state,
            )
        state_obj = self._decode(snapshot) or _PilotState(party_gp=resources.party_gp)
        staged_rng = clone_rng(resources.rng)
        roll = staged_rng.randint(1, 20)
        state_obj.patrols_scouted += 1
        xp_gain = 100 if roll >= 10 else 50
        state_obj.party_xp += xp_gain
        gp_delta = -int(validated.params["rations_spent"])
        state_obj.party_gp = max(0, resources.party_gp + gp_delta)
        msg = f"Scouted {validated.params['sector']} (d20={roll})."
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=state_obj.slice,
            snapshot_json=state_obj.model_dump_json(),
            messages=[msg],
        )
        return ArcCommandOutcome(
            arc="borders",
            method=request.method,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_gain,
                gold_gp_delta=gp_delta,
                elapsed_rounds_delta=10,
            ),
            messages=[msg],
            rng_state=staged_rng.getstate(),
        )

    def project_view(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcProjectionRequest,
    ) -> ArcProjectionOutcome:
        state_obj = self._decode(snapshot)
        started = state_obj is not None
        sl = state_obj.slice if state_obj is not None else "slice1"
        options = [
            ArcProjectedOption(
                id="blackmarsh_borders_slice1",
                arc="borders",
                slice="slice1",
                title="Rangers & Disputed Borders — Slice 1",
                subtitle="Pilot contract option",
                level_band=[5, 7],
                map_url="/assets/scenes/blackmarsh_borders/borders_region_map-v1.png",
                started=started and sl == "slice1",
                active=request.active_arc == "borders" and sl == "slice1",
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_borders",
                    params={"slice": "slice1"},
                ),
            )
        ]
        hooks = (
            [
                ArcProjectedAction(
                    id="hub:borders:enter",
                    label="Enter Borders",
                    arc="hub",
                    method="enter_borders",
                    params={"slice": sl},
                    variant="travel",
                )
            ]
            if request.at_castle_hub and request.active_arc == "none"
            else []
        )
        return ArcProjectionOutcome(
            arc="borders",
            available_options=options,
            hub_hooks=hooks,
            arc_view=state_obj.model_dump() if state_obj is not None else None,
            can_advance_slice2=started and sl == "slice1",
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        state_obj = self._decode(snapshot) or _PilotState(party_gp=resources.party_gp)
        if request.encounter_id != "encounter.bmb1.shore_scouts":
            raise ArcTransitionRejectedError(
                f"unknown_borders_encounter:{request.encounter_id}",
                code="unknown_borders_encounter",
                arc="borders",
                method="start_tactical_combat",
            )
        if state_obj.encounter_resolved:
            raise ArcTransitionRejectedError(
                "encounter_already_resolved",
                code="encounter_already_resolved",
                arc="borders",
                method="start_tactical_combat",
            )
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=state_obj.slice,
            snapshot_json=state_obj.model_dump_json(),
            messages=["Engaged Shore Scouts."],
        )
        return ArcCombatSetupOutcome(
            arc="borders",
            staged_snapshot=staged,
            combat_setup=ArcCombatSetup(
                arc="borders",
                encounter_id=request.encounter_id,
                title="0912 — Raider Shore Scouts",
                combatant_specs=[
                    ArcCombatantSpec(actor_id="scout_1", name="Bandit 1", creature_ref="bandit"),
                ],
                can_withdraw=True,
            ),
            messages=list(staged.messages),
        )

    def settle_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        state_obj = self._decode(snapshot) or _PilotState(party_gp=resources.party_gp)
        if not result.won:
            msg = f"Defeated in {result.title}."
            staged = ArcSliceSnapshot(
                arc="borders",
                slice=state_obj.slice,
                snapshot_json=state_obj.model_dump_json(),
                messages=[msg],
            )
            return ArcSettlementOutcome(
                arc="borders",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[msg],
            )
        state_obj.encounter_resolved = True
        state_obj.party_xp += 250
        msg = f"Victory in {result.title}!"
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=state_obj.slice,
            snapshot_json=state_obj.model_dump_json(),
            messages=[msg],
        )
        return ArcSettlementOutcome(
            arc="borders",
            outcome_kind="victory",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(xp_delta=250),
            messages=[msg],
        )

    def retreat_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        if not (result.can_retreat_bluff or result.can_withdraw):
            raise ArcTransitionRejectedError("retreat_not_available", arc="borders", method="retreat")
        state_obj = self._decode(snapshot) or _PilotState(party_gp=resources.party_gp)
        msg = f"Withdrew tactically from {result.title}."
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=state_obj.slice,
            snapshot_json=state_obj.model_dump_json(),
            messages=[msg],
        )
        return ArcSettlementOutcome(
            arc="borders",
            outcome_kind="retreat",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[msg],
        )

    def concede_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
        *,
        confirmed: bool,
        all_players_downed: bool,
    ) -> ArcSettlementOutcome:
        if confirmed is not True:
            raise ArcTransitionRejectedError("confirmation_required", arc="borders", method="accept_defeat")
        if not all_players_downed:
            raise ArcTransitionRejectedError("accept_defeat_unavailable", arc="borders", method="accept_defeat")
        state_obj = self._decode(snapshot) or _PilotState(party_gp=resources.party_gp)
        msg = f"Conceded {result.title}."
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=state_obj.slice,
            snapshot_json=state_obj.model_dump_json(),
            messages=[msg],
        )
        return ArcSettlementOutcome(
            arc="borders",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[msg],
        )


# ---------------------------------------------------------------------------
# Compliance Test Suite for TKT-4 Contract & Models
# ---------------------------------------------------------------------------


def test_reference_adapter_passes_full_compliance_matrix() -> None:
    adapter = _ReferencePilotAdapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        fresh_snapshot=ArcSliceSnapshot(arc="borders"),
        resources_factory=make_test_shared_resources,
        entry_request=ArcEntryRequest(method="enter_borders", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="advance_borders_slice2", advance_slice2=True, params={}),
        slice1_downgrade_request=ArcEntryRequest(method="enter_borders", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_borders", params={"slice": "slice3"}),
            ArcEntryRequest(method="enter_borders", params={"slice": True}),
            ArcEntryRequest(method="enter_borders", params={"slice": "slice1", "reset": True}),
            ArcEntryRequest(method="enter_borders", params={"slice": "slice2", "extra_flag": 1}),
            ArcEntryRequest(method="advance_borders_slice2", advance_slice2=True, params={"slice": "slice1"}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="scout_sector", params={"sector": "0912", "rations_spent": 1}),
            ArcCommandRequest(method="scout_sector", params={"sector": "1113", "rations_spent": 2}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="__init__", params={}),
            ArcCommandRequest(method="from_snapshot_json", params={"raw": "{}"}),
            ArcCommandRequest(method="_claim_reward_once", params={}),
            ArcCommandRequest(method="nonexistent_method", params={}),
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="scout_sector", params={}),
            ArcCommandRequest(method="scout_sector", params={"sector": 123}),
            ArcCommandRequest(method="scout_sector", params={"sector": "0912", "rations_spent": True}),
            ArcCommandRequest(method="scout_sector", params={"sector": "0912", "unknown_arg": "x"}),
            ArcCommandRequest(method="scout_sector", params={"sector": "0912", "reset": True}),
            ArcCommandRequest(method="start_tactical_combat", params={"encounter_id": ""}),
            ArcCommandRequest(method="start_tactical_combat", params={"encounter_id": 123}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="start_tactical_combat", params={"encounter_id": "encounter.unknown"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmb1.shore_scouts"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmb1.shore_scouts",
            title="0912 — Raider Shore Scouts",
            won=True,
            can_withdraw=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmb1.shore_scouts",
            title="0912 — Raider Shore Scouts",
            won=False,
            can_withdraw=True,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmb1.shore_scouts",
            title="0912 — Raider Shore Scouts",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmb1.shore_scouts",
            title="0912 — Raider Shore Scouts",
            won=False,
            can_withdraw=True,
        ),
    )
    assert_adapter_compliance(spec)


def test_zero_direct_storage_coupling_on_contract_module() -> None:
    """`campaign_arc_contract.py` itself has zero storage writers, SQLite, or visualizer coupling."""
    assert_zero_direct_storage_coupling(c)
    src = Path(inspect.getfile(c)).read_text(encoding="utf-8")
    assert "map-visualizer" not in src
    assert "put_with_region" not in src
    assert "campaign_arcs.sqlite3" not in src


def test_registry_rejects_duplicates_and_non_adapters() -> None:
    reg = RegionalArcRegistry()
    pilot = _ReferencePilotAdapter()
    reg.register(pilot)

    with pytest.raises(ValueError, match="duplicate_arc_adapter_registration:borders"):
        reg.register(pilot)

    class _ConflictingEntryAdapter(_ReferencePilotAdapter):
        descriptor = ArcAdapterDescriptor(
            arc="legacy",
            supported_slices=("slice1",),
            entry_methods=("enter_borders",),
        )

    with pytest.raises(ValueError, match="duplicate_arc_entry_method:enter_borders:borders->legacy"):
        reg.register(_ConflictingEntryAdapter())

    with pytest.raises(TypeError, match="invalid_arc_adapter_protocol"):
        reg.register(object())  # type: ignore[arg-type]

    with pytest.raises(ArcUnknownCommandError) as exc_info:
        reg.get("vasan")
    assert campaign_api.failure(exc_info.value).status_code == 400


def test_contract_error_hierarchy_matches_http_semantics() -> None:
    """Typed adapter exceptions map deterministically to existing `campaign_api.failure` HTTP codes."""
    cases: list[tuple[Exception, int]] = [
        (ArcUnknownCommandError("unknown_borders_action:foo", arc="borders", method="foo"), 400),
        (ArcInvalidParamsError("invalid_borders_slice:'slice9'", arc="borders", method="enter_borders"), 400),
        (ArcTransitionRejectedError("destructive_borders_transition_rejected:reset", arc="borders", method="enter_borders"), 400),
        (ArcStateConflictError("Campaign revision changed; reload before retrying.", arc="borders"), 409),
        (ArcCorruptStateError("corrupt_borders_snapshot", arc="borders"), 409),
        (KeyError("missing"), 404),
    ]
    for exc, expected_status in cases:
        http_exc = campaign_api.failure(exc)
        assert http_exc.status_code == expected_status


def test_shared_resources_isolation_prevents_live_mutation() -> None:
    res1 = make_test_shared_resources(77)
    res2 = res1.clone()
    before = resources_fingerprint(res1)

    res2.party_gp = 0
    res2.elapsed_rounds += 500
    first_hid = next(iter(res2.party_units))
    res2.party_units[first_hid].hp = 1
    res2.k1_factions.standings["faction.bm.rangers"].reputation += 10
    res2.rng.randint(1, 100)

    assert resources_fingerprint(res1) == before


def test_campaign_api_models_preserve_rest_shapes_and_imports() -> None:
    """Verify new typed contract models coexist with unchanged REST shapes & backward imports."""
    # Backward-compatible core exports remain present and unchanged.
    assert set(m.CreateRequest.model_fields) == {"scenario_id", "party_id", "party_revision", "handover"}
    # TKT-124 added the optional recovery choice; an empty or legacy body still validates.
    assert set(m.ResumeRequest.model_fields) == {"recover_interrupted", "recovery", "revision", "checkpoint_id"}
    assert m.ResumeRequest().resume_path() == "default"
    assert set(m.IntentRequest.model_fields) == {"revision", "intent"}
    assert set(m.CombatRequest.model_fields) == {"revision", "action", "playback_id", "playback_epoch"}
    assert set(m.RegionalArcIntent.model_fields) == {"type", "arc", "method", "params"}
    assert set(m.CampaignSummary.model_fields) == {
        "id",
        "party_id",
        "party_name",
        "hero_names",
        "revision",
        "mode",
        "interrupted_combat",
        "unavailable_reason",
        "live_combat_autosave",
        "recovery_options",
    }
    assert set(m.CampaignView.model_fields) == {
        "id",
        "party_id",
        "party_name",
        "scenario_id",
        "revision",
        "state_revision",
        "session_instance",
        "view",
        "maps",
        "scene",
        "party",
        "eligible_heroes",
        "equipment",
        "sources",
        "caches",
        "salvage",
        "services",
        "rest",
        "advancement",
        "spell_choices",
        "combat",
        "object_round",
        "quiet_cast",
        "quiet_movement",
        "regional_arcs",
        "room_map_available",
        "can_recover",
        "notice",
        "keepsakes",
        "road_arrival",
        "road_remarks",
        "merchant",
        "available_merchants",
    }

    # New typed adapter contract models validate strictly (extra='forbid', strict bool/int separation).
    launch = m.ArcLaunchIntent(arc="hub", method="enter_borders", params={"slice": "slice1"})
    assert launch.model_dump() == {
        "type": "regional_arc",
        "arc": "hub",
        "method": "enter_borders",
        "params": {"slice": "slice1"},
    }
    # Compatible directly with RegionalArcIntent.
    wire_intent = m.RegionalArcIntent.model_validate(launch.model_dump())
    assert wire_intent.arc == "hub" and wire_intent.method == "enter_borders"

    entry_cmd = m.ArcEntryCommand(arc="borders", slice="slice2", advance_slice2=True)
    assert entry_cmd.slice == "slice2" and entry_cmd.advance_slice2 is True
    with pytest.raises(ValidationError):
        m.ArcEntryCommand(arc="borders", slice="slice2", advance_slice2=1)  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        m.ArcEntryCommand(arc="borders", slice="slice3")  # type: ignore[arg-type]

    combat_params = m.ArcStartCombatParams(encounter_id="encounter.bmv.egil_command", mode="holmgang")
    assert combat_params.mode == "holmgang"
    with pytest.raises(ValidationError):
        m.ArcStartCombatParams(encounter_id="", extra_field=True)  # type: ignore[call-arg]

    err = m.ArcAdapterErrorDetail(
        code="unknown_borders_action",
        message="unknown_borders_action:bad",
        http_status=400,
        arc="borders",
        method="bad",
    )
    assert err.http_status == 400


@pytest.mark.api
def test_http_regional_arc_error_semantics_preserve_state_and_contracts(tmp_path: Path) -> None:
    """HTTP 400/409/422 errors for unknown commands, invalid params, and stale revisions leave state unchanged."""
    import main

    set_store(JsonStore(tmp_path))
    try:
        with TestClient(main.app) as client:
            tab = Tab(client)
            # Create L5 party & campaign via direct session on isolated store root, then resume via HTTP.
            res = make_test_shared_resources(909)
            ir, catalog, bindings, _ = campaign_packages.package()
            party = d.Party(
                records=res.party_records,
                units=res.party_units,
                currency_gp=res.party_gp,
                xp_remainder=0,
            )
            from adventure.campaign_store import CampaignStore

            cstore = CampaignStore(tmp_path)
            session = PlayerCampaignSession.create(
                cstore,
                ir,
                party,
                catalog=catalog,
                bindings=bindings,
                party_name="Contract Matrix Party",
                districts=campaign_packages.registered_districts(),
                rng=random.Random(909),
            )
            resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
            assert resumed.status_code == 200, resumed.text
            rev0 = resumed.json()["revision"]

            # 422: schema-level invalid RegionalArcIntent (unknown arc / empty method / extra field).
            bad_schema_resp = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": rev0,
                    "intent": {"type": "regional_arc", "arc": "invalid_arc", "method": "enter", "params": {}},
                },
            )
            assert bad_schema_resp.status_code == 422

            # 400: unknown hub command, destructive Borders param, invalid slice.
            for method, params in (
                ("unknown_hub_method", {}),
                ("enter_borders", {"slice": "slice3"}),
                ("enter_borders", {"slice": "slice1", "reset": True}),
            ):
                bad_resp = tab.post(
                    f"/campaigns/{session.instance_id}/intent",
                    {
                        "revision": rev0,
                        "intent": {"type": "regional_arc", "arc": "hub", "method": method, "params": params},
                    },
                )
                assert bad_resp.status_code == 400, bad_resp.text

            # 409: stale revision rejected before touching arc state.
            stale_resp = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": rev0 + 99,
                    "intent": {"type": "regional_arc", "arc": "hub", "method": "enter_borders", "params": {"slice": "slice1"}},
                },
            )
            assert stale_resp.status_code == 409, stale_resp.text

            # Active campaign revision and regional state stayed completely unchanged.
            active_view = client.get("/campaigns/active", headers={"X-Game-Session": tab.session_id})
            assert active_view.status_code == 200
            payload = active_view.json()
            assert payload["revision"] == rev0
            assert payload["regional_arcs"]["active_arc"] == "none"
    finally:
        set_store(None)


# ---------------------------------------------------------------------------
# Borders Arc Adapter Compliance Suite (R6 Task A1b)
# ---------------------------------------------------------------------------


def test_borders_adapter_slice1_passes_full_compliance_matrix() -> None:
    """Verify real `BordersArcAdapter` (Slice 1 + promotion + combat) against the A1 matrix."""
    import campaign_arcs_borders as cab

    adapter = cab.build_borders_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        adapter_module=cab,
        fresh_snapshot=ArcSliceSnapshot(arc="borders"),
        resources_factory=make_test_shared_resources,
        entry_request=ArcEntryRequest(method="enter_borders", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="advance_borders_slice2", advance_slice2=True, params={}),
        slice1_downgrade_request=ArcEntryRequest(method="enter_borders", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_borders", params={"slice": "slice3"}),
            ArcEntryRequest(method="enter_borders", params={"slice": ""}),
            ArcEntryRequest(method="enter_borders", params={"slice": True}),
            ArcEntryRequest(method="enter_borders", params={"slice": 2}),
            ArcEntryRequest(method="enter_borders", params={"slice": "slice1", "reset": True}),
            ArcEntryRequest(method="enter_borders", params={"slice": "slice2", "force_downgrade": True}),
            ArcEntryRequest(method="enter_borders", params={"slice": "slice2", "extra_flag": 1}),
            ArcEntryRequest(method="advance_borders_slice2", advance_slice2=True, params={"slice": "slice1"}),
            ArcEntryRequest(method="advance_borders_slice2", advance_slice2=True, params={"reset": True}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="travel_regional", params={"leg_id": "leg.bm.0913_to_0912"}),
            ArcCommandRequest(method="accept_signal_watch", params={}),
            ArcCommandRequest(method="move_local", params={"destination": "loc.bmb1.signal_tower"}),
            ArcCommandRequest(method="light_south_signal_tower", params={"wait_for_relay": True}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="__init__", params={}),
            ArcCommandRequest(method="from_snapshot_json", params={"raw_json": "{}"}),
            ArcCommandRequest(method="from_slice1_snapshot", params={"slice1_snapshot_json": "{}"}),
            ArcCommandRequest(method="_claim_reward_once", params={}),
            ArcCommandRequest(method="accept_sigrun_dispatch", params={}),
            ArcCommandRequest(method="nonexistent_borders_method", params={}),
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="move_local", params={}),
            ArcCommandRequest(method="move_local", params={"destination": ""}),
            ArcCommandRequest(method="move_local", params={"destination": 123}),
            ArcCommandRequest(method="travel_regional", params={"leg_id": "leg.bm.0913_to_0912", "reverse": "yes"}),
            ArcCommandRequest(method="camp_rest", params={"rest_kind": "short", "interrupt_chance_pct": True}),
            ArcCommandRequest(method="camp_rest", params={"rest_kind": "nap"}),
            ArcCommandRequest(method="resolve_shore_scouts", params={"method": "bribe"}),
            ArcCommandRequest(method="accept_signal_watch", params={"unexpected": 1}),
            ArcCommandRequest(method="accept_signal_watch", params={"reset": True}),
            ArcCommandRequest(method="start_tactical_combat", params={"encounter_id": ""}),
            ArcCommandRequest(method="start_tactical_combat", params={"encounter_id": 42}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="start_tactical_combat", params={"encounter_id": "encounter.unknown"}),
            ArcCommandRequest(method="start_tactical_combat", params={"encounter_id": "encounter.bmb1.shore_scouts"}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="travel_regional", params={"leg_id": "leg.bm.0913_to_0912"}),
            ArcCommandRequest(method="accept_signal_watch", params={}),
            ArcCommandRequest(method="move_local", params={"destination": "loc.bmb1.signal_tower"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmb1.shore_scouts"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmb1.shore_scouts",
            title="0912 — Raider Shore Scouts",
            won=True,
            can_withdraw=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmb1.shore_scouts",
            title="0912 — Raider Shore Scouts",
            won=False,
            can_withdraw=True,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmb1.shore_scouts",
            title="0912 — Raider Shore Scouts",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmb1.shore_scouts",
            title="0912 — Raider Shore Scouts",
            won=False,
            can_withdraw=True,
        ),
    )
    assert_adapter_compliance(spec)


def test_borders_adapter_slice2_passes_full_compliance_matrix() -> None:
    """Verify real `BordersArcAdapter` (Slice 2 direct entry, commands, combat & settlement)."""
    import campaign_arcs_borders as cab

    adapter = cab.build_borders_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        adapter_module=cab,
        fresh_snapshot=ArcSliceSnapshot(arc="borders"),
        resources_factory=make_test_shared_resources,
        entry_request=ArcEntryRequest(method="enter_borders", params={"slice": "slice2"}),
        slice2_entry_request=ArcEntryRequest(method="enter_borders", params={"slice": "slice2"}),
        slice1_downgrade_request=ArcEntryRequest(method="enter_borders", params={"slice": "slice1"}),
        valid_command_sequence=[
            ArcCommandRequest(method="move_local", params={"destination": "loc.bmb1.blackoak_hall"}),
            ArcCommandRequest(method="accept_sigrun_dispatch", params={}),
            ArcCommandRequest(method="move_local", params={"target_location": "loc.bmb1.blackoak_gate"}),
            ArcCommandRequest(method="travel_regional", params={"leg_id": "leg.bm.0407_to_0309"}),
            ArcCommandRequest(method="inspect_keep_plaque", params={}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="accept_signal_watch", params={}),
            ArcCommandRequest(method="from_snapshot_json", params={"raw_json": "{}"}),
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="move_local", params={}),
            ArcCommandRequest(
                method="move_local",
                params={"destination": "loc.bmb1.blackoak_hall", "target_location": "loc.bmb1.blackoak_hall"},
            ),
            ArcCommandRequest(method="advance_time", params={"delta_rounds": True}),
            ArcCommandRequest(method="advance_time", params={"delta_rounds": -5}),
            ArcCommandRequest(method="resolve_sigrun_stage2_baggage", params={"method": "bribe"}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="travel_regional", params={"leg_id": "leg.bm.0407_to_0309"}),
            ArcCommandRequest(method="move_local", params={"target_location": "loc.bmb2.keep_alembic_wing"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmb2.ochre_jellies"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmb2.ochre_jellies",
            title="0309 — Alembic Wing Ochre Jellies",
            won=True,
            can_withdraw=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmb2.ochre_jellies",
            title="0309 — Alembic Wing Ochre Jellies",
            won=False,
            can_withdraw=True,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmb2.ochre_jellies",
            title="0309 — Alembic Wing Ochre Jellies",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmb2.ochre_jellies",
            title="0309 — Alembic Wing Ochre Jellies",
            won=False,
            can_withdraw=True,
        ),
    )
    assert_adapter_compliance(spec)


def test_borders_pilot_registry_boundary_and_a2_a3_zero_edit_extensibility() -> None:
    """Confirm all five regional adapters are registered with zero circular imports or duplicate entries."""
    import campaign_arcs as ca
    import campaign_arcs_borders as cab
    import campaign_arcs_legacy as cal
    import campaign_arcs_raven as car
    import campaign_arcs_smoking_bay as casb
    import campaign_arcs_vasan as cav
    import campaign_arcs_ostrobard as cao
    import campaign_arcs_dragon_mountain as cadm
    import campaign_arcs_western_wilds as caww
    import campaign_arcs_southern_frontier as casf
    import campaign_arcs_greywoods_shire as cagw
    import campaign_arcs_northeast_wilds as canw
    import campaign_arcs_castle_intrigue as caci

    # Adapter modules have zero top-level imports from coordinator/API/visualizer.
    forbidden_roots = {"campaign_arcs", "campaign_api", "campaign_api_models", "campaign_player"}
    for mod in (cab, cal, car, cav, casb, cao, cadm, caww, casf, cagw, canw, caci):
        src_path = Path(inspect.getfile(mod))
        tree = ast.parse(src_path.read_text(encoding="utf-8"), filename=str(src_path))
        for node in tree.body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.split(".")[0] not in forbidden_roots
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] not in forbidden_roots
        assert "map-visualizer" not in src_path.read_text(encoding="utf-8")

    # All eight regional arcs are registered on the authoritative registry.
    live_reg = ca.get_regional_arc_registry()
    assert live_reg.registered_arcs() == (
        "borders",
        "legacy",
        "raven",
        "vasan",
        "smoking_bay",
        "ostrobard",
        "dragon_mountain",
        "western_wilds",
        "southern_frontier",
        "greywoods_shire",
        "northeast_wilds",
        "castle_intrigue",
    )
    assert isinstance(live_reg.get("borders"), cab.BordersArcAdapter)
    assert isinstance(live_reg.get("legacy"), cal.LegacyArcAdapter)
    assert isinstance(live_reg.get("raven"), car.RavenArcAdapter)
    assert isinstance(live_reg.get("vasan"), cav.VasanArcAdapter)
    assert isinstance(live_reg.get("smoking_bay"), casb.SmokingBayArcAdapter)
    assert isinstance(live_reg.get("ostrobard"), cao.OstrobardArcAdapter)
    assert isinstance(live_reg.get("dragon_mountain"), cadm.DragonMountainArcAdapter)
    assert isinstance(live_reg.get("western_wilds"), caww.WesternWildsArcAdapter)
    assert isinstance(live_reg.get("southern_frontier"), casf.SouthernFrontierArcAdapter)
    assert isinstance(live_reg.get("greywoods_shire"), cagw.GreywoodsShireArcAdapter)
    assert isinstance(live_reg.get("northeast_wilds"), canw.NortheastWildsArcAdapter)
    assert isinstance(live_reg.get("castle_intrigue"), caci.CastleIntrigueArcAdapter)
    for em, expected_arc in (
        ("enter_borders", "borders"),
        ("advance_borders_slice2", "borders"),
        ("enter_legacy", "legacy"),
        ("enter_raven", "raven"),
        ("advance_raven_slice2", "raven"),
        ("enter_vasan", "vasan"),
        ("advance_vasan_slice2", "vasan"),
        ("enter_smoking_bay", "smoking_bay"),
        ("advance_smoking_bay_slice2", "smoking_bay"),
        ("enter_ostrobard", "ostrobard"),
        ("advance_ostrobard_slice2", "ostrobard"),
        ("enter_dragon_mountain", "dragon_mountain"),
        ("advance_dragon_mountain_slice2", "dragon_mountain"),
        ("enter_western_wilds", "western_wilds"),
        ("advance_western_wilds_slice2", "western_wilds"),
        ("enter_southern_frontier", "southern_frontier"),
        ("advance_southern_frontier_slice2", "southern_frontier"),
        ("enter_greywoods_shire", "greywoods_shire"),
        ("advance_greywoods_shire_slice2", "greywoods_shire"),
        ("enter_northeast_wilds", "northeast_wilds"),
        ("advance_northeast_wilds_slice2", "northeast_wilds"),
        ("enter_castle_intrigue", "castle_intrigue"),
        ("advance_castle_intrigue_slice2", "castle_intrigue"),
    ):
        assert live_reg.resolve_entry_method(em) is live_reg.get(expected_arc)

    # Fresh registry supports zero-edit registration across all 7 arcs and rejects duplicates.
    fresh_reg = RegionalArcRegistry()
    fresh_reg.register(cab.build_borders_adapter())
    for arc_name, entry_methods in (
        ("legacy", ("enter_legacy",)),
        ("raven", ("enter_raven", "advance_raven_slice2")),
        ("vasan", ("enter_vasan", "advance_vasan_slice2")),
        ("smoking_bay", ("enter_smoking_bay", "advance_smoking_bay_slice2")),
        ("ostrobard", ("enter_ostrobard", "advance_ostrobard_slice2")),
        ("dragon_mountain", ("enter_dragon_mountain", "advance_dragon_mountain_slice2")),
    ):
        class _StubAdapter(_ReferencePilotAdapter):
            descriptor = ArcAdapterDescriptor(
                arc=arc_name,  # type: ignore[arg-type]
                supported_slices=("slice1",) if arc_name == "legacy" else ("slice1", "slice2"),
                entry_methods=entry_methods,
            )

        stub = _StubAdapter()
        fresh_reg.register(stub)
        assert fresh_reg.get(arc_name) is stub
        for em in entry_methods:
            assert fresh_reg.resolve_entry_method(em) is stub

    assert set(fresh_reg.registered_arcs()) == {
        "borders",
        "legacy",
        "raven",
        "vasan",
        "smoking_bay",
        "ostrobard",
        "dragon_mountain",
    }


@pytest.mark.api
def test_http_borders_rejects_hub_hook_and_extra_params_on_both_routes_without_mutation(tmp_path: Path) -> None:
    """Reproduce & guard TKT-5 rework: `_hub_hook` is never stripped/coerced before strict validation."""
    import main
    from adventure.campaign_store import CampaignStore
    from test_campaign_api import current

    set_store(JsonStore(tmp_path))
    try:
        with TestClient(main.app) as client:
            tab = Tab(client)
            res = make_test_shared_resources(911)
            ir, catalog, bindings, _ = campaign_packages.package()
            party = d.Party(
                records=res.party_records,
                units=res.party_units,
                currency_gp=res.party_gp,
                xp_remainder=0,
            )
            cstore = CampaignStore(tmp_path)
            session = PlayerCampaignSession.create(
                cstore,
                ir,
                party,
                catalog=catalog,
                bindings=bindings,
                party_name="Hub Hook Guard Party",
                districts=campaign_packages.registered_districts(),
                rng=random.Random(911),
            )
            resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
            assert resumed.status_code == 200, resumed.text
            rev0 = resumed.json()["revision"]

            # Enter Borders Slice 1 -> revision advances to rev1, slice="slice1".
            entered = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": rev0,
                    "intent": {
                        "type": "regional_arc",
                        "arc": "hub",
                        "method": "enter_borders",
                        "params": {"slice": "slice1"},
                    },
                },
            )
            assert entered.status_code == 200, entered.text
            live_before = current(tab)
            rev1 = live_before["revision"]
            assert live_before["regional_arcs"]["active_arc"] == "borders"
            assert live_before["regional_arcs"]["borders"]["slice"] == "slice1"
            disk_rec_before, disk_region_before = cstore.get_with_region(session.instance_id)
            assert disk_rec_before.revision == rev1
            assert disk_region_before is not None and disk_region_before.borders is not None
            assert disk_region_before.borders.slice == "slice1"
            disk_dump_before = disk_region_before.canonical_dump()

            # Both `arc="borders"` and `arc="hub"` routes must reject `_hub_hook` (bool or non-bool)
            # with HTTP 400 and leave both live view and durable CampaignStore completely unchanged.
            rejected_cases = [
                ("borders", "advance_borders_slice2", {"_hub_hook": "no"}),
                ("borders", "advance_borders_slice2", {"_hub_hook": True}),
                ("hub", "advance_borders_slice2", {"_hub_hook": "no"}),
                ("hub", "advance_borders_slice2", {"_hub_hook": True}),
                ("hub", "enter_borders", {"slice": "slice2", "_hub_hook": "no"}),
                ("borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912", "_hub_hook": "no"}),
            ]
            for arc_target, method_name, bad_params in rejected_cases:
                resp = tab.post(
                    f"/campaigns/{session.instance_id}/intent",
                    {
                        "revision": rev1,
                        "intent": {
                            "type": "regional_arc",
                            "arc": arc_target,
                            "method": method_name,
                            "params": bad_params,
                        },
                    },
                )
                assert resp.status_code == 400, f"{arc_target}.{method_name}({bad_params}) -> {resp.status_code}: {resp.text}"

                live_after = current(tab)
                assert live_after["revision"] == rev1
                assert live_after["regional_arcs"]["active_arc"] == "borders"
                assert live_after["regional_arcs"]["borders"]["slice"] == "slice1"
                assert live_after["regional_arcs"]["borders"]["location_id"] == "loc.bm.harbor"

                disk_rec_after, disk_region_after = cstore.get_with_region(session.instance_id)
                assert disk_rec_after.revision == rev1
                assert disk_region_after is not None and disk_region_after.borders is not None
                assert disk_region_after.borders.slice == "slice1"
                assert disk_region_after.canonical_dump() == disk_dump_before
    finally:
        set_store(None)


def test_borders_adapter_emits_typed_goodberries_consumed_without_mutating_caller_units() -> None:
    """Adapter returns typed per-hero Goodberry consumption without mutating caller `resources.party_units`."""
    import campaign_arcs_borders as cab

    # Strict PosInt validation rejects zero, negative, and bool values.
    with pytest.raises(ValidationError):
        ArcResourceDelta(goodberries_consumed={"hero-cleric": 0})
    with pytest.raises(ValidationError):
        ArcResourceDelta(goodberries_consumed={"hero-cleric": -2})
    with pytest.raises(ValidationError):
        ArcResourceDelta(goodberries_consumed={"hero-cleric": True})  # type: ignore[dict-item]

    adapter = cab.build_borders_adapter()
    res = make_test_shared_resources(912)
    # Split pool across two heroes: 2 on fighter + 6 on cleric (total 8, party size 4).
    res.party_units["hero-fighter"].spell_modifiers["goodberries"] = {"count": 2, "expires_round": 14400}
    res.party_units["hero-cleric"].spell_modifiers["goodberries"] = {"count": 6, "expires_round": 14400}

    entered = adapter.enter(
        ArcSliceSnapshot(arc="borders"),
        res,
        ArcEntryRequest(method="enter_borders", params={"slice": "slice1"}),
    )
    snap = entered.staged_snapshot
    res = _apply_delta_to_resources_for_replay(res, entered.resource_delta, entered.rng_state)

    before_fp = resources_fingerprint(res)
    out = adapter.apply_command(
        snap,
        res,
        ArcCommandRequest(method="travel_regional", params={"leg_id": "leg.bm.0913_to_1113", "reverse": False}),
    )
    # Caller inputs remain strictly immutable!
    assert resources_fingerprint(res) == before_fp
    assert out.resource_delta.goodberries_consumed == {"hero-fighter": 2, "hero-cleric": 2}


@pytest.mark.api
def test_http_borders_goodberry_travel_and_camp_rest_parity_across_restart(tmp_path: Path) -> None:
    """Reproduce & verify TKT-5 rework #2: Goodberry debit, removal, rations fallback & restart parity."""
    import main
    from adventure.campaign_store import CampaignStore
    from test_campaign_api import current

    def _create_seeded_session(root: Path, *, berries_count: int, seed: int) -> tuple[PlayerCampaignSession, CampaignStore]:
        res = make_test_shared_resources(seed)
        res.party_units["hero-cleric"].spell_modifiers["goodberries"] = {
            "count": berries_count,
            "expires_round": 14400,
        }
        ir, catalog, bindings, _ = campaign_packages.package()
        party = d.Party(
            records=res.party_records,
            units=res.party_units,
            currency_gp=res.party_gp,
            xp_remainder=0,
        )
        cstore = CampaignStore(root)
        session = PlayerCampaignSession.create(
            cstore,
            ir,
            party,
            catalog=catalog,
            bindings=bindings,
            party_name="Goodberry Parity Party",
            districts=campaign_packages.registered_districts(),
            rng=random.Random(seed),
        )
        return session, cstore

    def _resume_from_disk(root: Path, instance_id: str) -> PlayerCampaignSession:
        ir, catalog, bindings, _ = campaign_packages.package()
        return PlayerCampaignSession.resume(
            CampaignStore(root),
            instance_id,
            ir,
            catalog=catalog,
            bindings=bindings,
            districts=campaign_packages.readable_districts(),
        )

    # Case A: 10 goodberries across 3 travel legs -> counts 6/2/2, rations 6/6/5, 3rd source rations.
    travel_root = tmp_path / "travel"
    travel_root.mkdir()
    set_store(JsonStore(travel_root))
    try:
        with TestClient(main.app) as client:
            tab = Tab(client)
            session, _ = _create_seeded_session(travel_root, berries_count=10, seed=913)
            resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
            assert resumed.status_code == 200, resumed.text
            rev = resumed.json()["revision"]

            enter_resp = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": rev,
                    "intent": {"type": "regional_arc", "arc": "hub", "method": "enter_borders", "params": {"slice": "slice1"}},
                },
            )
            assert enter_resp.status_code == 200, enter_resp.text

            observed_berries: list[int] = []
            observed_rations: list[int] = []
            observed_sources: list[str] = []
            for reverse_flag in (False, True, False):
                st_cur = current(tab)
                resp = tab.post(
                    f"/campaigns/{session.instance_id}/intent",
                    {
                        "revision": st_cur["revision"],
                        "intent": {
                            "type": "regional_arc",
                            "arc": "borders",
                            "method": "travel_regional",
                            "params": {"leg_id": "leg.bm.0913_to_1113", "reverse": reverse_flag},
                        },
                    },
                )
                assert resp.status_code == 200, resp.text
                payload = resp.json()
                camp = payload["regional_arcs"]["borders"]["camp"]
                observed_berries.append(camp["goodberries_available"])
                observed_rations.append(camp["rations_days"])
                msg0 = payload["regional_arcs"]["borders"]["messages"][0]
                if "provisions: goodberry" in msg0:
                    observed_sources.append("goodberry")
                elif "provisions: rations" in msg0:
                    observed_sources.append("rations")
                else:
                    observed_sources.append(msg0)

            assert observed_berries == [6, 2, 2]
            assert observed_rations == [6, 6, 5]
            assert observed_sources == ["goodberry", "goodberry", "rations"]

            restarted = _resume_from_disk(travel_root, session.instance_id)
            cleric_berries = restarted.state.party.units["hero-cleric"].spell_modifiers.get("goodberries")
            assert cleric_berries is not None and cleric_berries["count"] == 2
            assert restarted.state.k3_travel.supplies.rations_days == 5
    finally:
        set_store(None)

    # Case B: 8 goodberries across 2 long camp rests -> 4 after 1st rest, removed after 2nd rest (live + restarted).
    camp_root = tmp_path / "camp"
    camp_root.mkdir()
    set_store(JsonStore(camp_root))
    try:
        with TestClient(main.app) as client:
            tab = Tab(client)
            session, _ = _create_seeded_session(camp_root, berries_count=8, seed=914)
            resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
            assert resumed.status_code == 200, resumed.text
            rev = resumed.json()["revision"]

            enter_resp = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": rev,
                    "intent": {"type": "regional_arc", "arc": "hub", "method": "enter_borders", "params": {"slice": "slice1"}},
                },
            )
            assert enter_resp.status_code == 200, enter_resp.text

            # Long rest #1: 8 -> 4 berries.
            st1 = current(tab)
            r1 = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": st1["revision"],
                    "intent": {
                        "type": "regional_arc",
                        "arc": "borders",
                        "method": "camp_rest",
                        "params": {"rest_kind": "long", "interrupt_chance_pct": 0},
                    },
                },
            )
            assert r1.status_code == 200, r1.text
            assert r1.json()["regional_arcs"]["borders"]["camp"]["goodberries_available"] == 4
            disk1 = _resume_from_disk(camp_root, session.instance_id)
            assert disk1.state.party.units["hero-cleric"].spell_modifiers["goodberries"]["count"] == 4

            # Long rest #2: 4 -> 0 -> key removed from spell_modifiers!
            st2 = current(tab)
            r2 = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": st2["revision"],
                    "intent": {
                        "type": "regional_arc",
                        "arc": "borders",
                        "method": "camp_rest",
                        "params": {"rest_kind": "long", "interrupt_chance_pct": 0},
                    },
                },
            )
            assert r2.status_code == 200, r2.text
            assert r2.json()["regional_arcs"]["borders"]["camp"]["goodberries_available"] == 0
            cleric_view = next(h for h in r2.json()["party"] if h["unit"]["id"] == "hero-cleric")
            assert "goodberries" not in cleric_view["unit"]["spell_modifiers"]

            disk2 = _resume_from_disk(camp_root, session.instance_id)
            assert "goodberries" not in disk2.state.party.units["hero-cleric"].spell_modifiers
            assert disk2.state.k3_travel.supplies.rations_days == 6
    finally:
        set_store(None)


def test_borders_adapter_sync_gold_signal_matches_legacy_sync_points() -> None:
    """`sync_gold` is True ONLY on ordinary Borders commands and victories, never on entry/advance/setup/retreat/defeat/concede."""
    import campaign_arcs_borders as cab

    # Strict bool check on ArcResourceDelta.sync_gold.
    with pytest.raises(ValidationError):
        ArcResourceDelta(sync_gold=1)  # type: ignore[arg-type]

    adapter = cab.build_borders_adapter()
    res = make_test_shared_resources(915, party_gp=5000)

    # Entry & Slice 2 advance must NOT normalize zero-delta gold.
    entered = adapter.enter(
        ArcSliceSnapshot(arc="borders"),
        res,
        ArcEntryRequest(method="enter_borders", params={"slice": "slice1"}),
    )
    assert entered.resource_delta.sync_gold is False

    advanced = adapter.enter(
        entered.staged_snapshot,
        res,
        ArcEntryRequest(method="advance_borders_slice2", advance_slice2=True, params={}),
    )
    assert advanced.resource_delta.sync_gold is False

    # Ordinary Borders command sets sync_gold=True even when gold_gp_delta == 0.
    short_rest = adapter.apply_command(
        entered.staged_snapshot,
        res,
        ArcCommandRequest(method="camp_rest", params={"rest_kind": "short", "interrupt_chance_pct": 0}),
    )
    assert short_rest.resource_delta.gold_gp_delta == 0
    assert short_rest.resource_delta.sync_gold is True

    # Move to 0912 signal tower to test combat setup, defeat, retreat, concede, and victory.
    snap = entered.staged_snapshot
    cur_res = _apply_delta_to_resources_for_replay(res, entered.resource_delta, entered.rng_state)
    for cmd in (
        ArcCommandRequest(method="travel_regional", params={"leg_id": "leg.bm.0913_to_0912"}),
        ArcCommandRequest(method="accept_signal_watch", params={}),
        ArcCommandRequest(method="move_local", params={"destination": "loc.bmb1.signal_tower"}),
    ):
        step = adapter.apply_command(snap, cur_res, cmd)
        assert step.resource_delta.sync_gold is True
        snap = step.staged_snapshot
        cur_res = _apply_delta_to_resources_for_replay(cur_res, step.resource_delta, step.rng_state)

    setup = adapter.setup_combat(snap, cur_res, ArcCombatSetupRequest(encounter_id="encounter.bmb1.shore_scouts"))
    assert setup.resource_delta.sync_gold is False

    shore_res = ArcCombatResultInput(
        encounter_id="encounter.bmb1.shore_scouts",
        title="0912 — Raider Shore Scouts",
        won=False,
        can_withdraw=True,
    )
    defeat = adapter.settle_combat(setup.staged_snapshot, cur_res, shore_res)
    assert defeat.resource_delta.sync_gold is False

    retreat = adapter.retreat_combat(setup.staged_snapshot, cur_res, shore_res)
    assert retreat.resource_delta.sync_gold is False

    concede = adapter.concede_combat(
        setup.staged_snapshot,
        cur_res,
        shore_res,
        confirmed=True,
        all_players_downed=True,
    )
    assert concede.resource_delta.sync_gold is False

    # Victory on Shore Scouts has 0 GP delta and MUST set sync_gold=True!
    victory = adapter.settle_combat(
        setup.staged_snapshot,
        cur_res,
        shore_res.model_copy(update={"won": True}),
    )
    assert victory.resource_delta.gold_gp_delta == 0
    assert victory.resource_delta.sync_gold is True


@pytest.mark.api
def test_http_borders_5000gp_zero_delta_gold_sync_weight_transfer_and_victory_parity(tmp_path: Path) -> None:
    """Reproduce & verify TKT-5 rework #3: 5000 gp coin weight, transfer_gear capacity, entry non-sync & victory sync."""
    import main
    from adventure.campaign_store import CampaignStore
    import campaign_arcs as ca
    from test_campaign_api import current

    def _create_5000gp_session(root: Path, *, seed: int) -> tuple[PlayerCampaignSession, CampaignStore]:
        res = make_test_shared_resources(seed, party_gp=5000)
        # Put all 5000 gp on hero-fighter (matching _make_l5_campaign where idx==0 is hero-fighter).
        for hid, rec in res.party_records.items():
            rec.gold_gp = 5000 if hid == "hero-fighter" else 0
        ir, catalog, bindings, _ = campaign_packages.package()
        party = d.Party(
            records=res.party_records,
            units=res.party_units,
            currency_gp=5000,
            xp_remainder=0,
        )
        cstore = CampaignStore(root)
        session = PlayerCampaignSession.create(
            cstore,
            ir,
            party,
            catalog=catalog,
            bindings=bindings,
            party_name="5000gp Parity Party",
            districts=campaign_packages.registered_districts(),
            rng=random.Random(seed),
        )
        return session, cstore

    def _resume_from_disk(root: Path, instance_id: str) -> PlayerCampaignSession:
        ir, catalog, bindings, _ = campaign_packages.package()
        return PlayerCampaignSession.resume(
            CampaignStore(root),
            instance_id,
            ir,
            catalog=catalog,
            bindings=bindings,
            districts=campaign_packages.readable_districts(),
        )

    def _gold_map(view_payload: dict[str, Any]) -> dict[str, int]:
        return {h["record"]["id"]: int(h["record"]["gold_gp"]) for h in view_payload["party"]}

    def _weight_of(view_payload: dict[str, Any], hero_id: str) -> float:
        row = next(e for e in view_payload["equipment"] if e["id"] == hero_id)
        return float(row["weight"])

    # 1. Exact QA Repro: 5000 gp on hero-fighter -> enter_borders (no gold sync) -> camp_rest short (syncs to hero-cleric!)
    #    -> return_to_castle -> transfer_gear priests_pack to hero-fighter succeeds (HTTP 200, rev 4) & survives restart!
    repro_root = tmp_path / "repro_5000gp"
    repro_root.mkdir()
    set_store(JsonStore(repro_root))
    try:
        with TestClient(main.app) as client:
            tab = Tab(client)
            session, _ = _create_5000gp_session(repro_root, seed=916)
            resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
            assert resumed.status_code == 200, resumed.text
            v0 = resumed.json()
            assert v0["revision"] == 0
            assert _gold_map(v0)["hero-fighter"] == 5000
            assert _gold_map(v0)["hero-cleric"] == 0
            fighter_weight_with_gold = _weight_of(v0, "hero-fighter")

            # rev 0 -> 1: enter_borders {"slice": "slice1"} MUST NOT spuriously normalize zero-delta gold.
            r1 = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": 0,
                    "intent": {"type": "regional_arc", "arc": "hub", "method": "enter_borders", "params": {"slice": "slice1"}},
                },
            )
            assert r1.status_code == 200, r1.text
            v1 = r1.json()
            assert v1["revision"] == 1
            assert _gold_map(v1)["hero-fighter"] == 5000
            assert _gold_map(v1)["hero-cleric"] == 0
            assert _weight_of(v1, "hero-fighter") == pytest.approx(fighter_weight_with_gold)

            # rev 1 -> 2: camp_rest short (0 gp delta) MUST sync gold pool to hero-cleric, dropping fighter weight by 100 lb!
            r2 = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": 1,
                    "intent": {
                        "type": "regional_arc",
                        "arc": "borders",
                        "method": "camp_rest",
                        "params": {"rest_kind": "short", "interrupt_chance_pct": 0},
                    },
                },
            )
            assert r2.status_code == 200, r2.text
            v2 = r2.json()
            assert v2["revision"] == 2
            assert _gold_map(v2)["hero-cleric"] == 5000
            assert _gold_map(v2)["hero-fighter"] == 0
            assert _weight_of(v2, "hero-fighter") == pytest.approx(fighter_weight_with_gold - 100.0)

            # rev 2 -> 3: return_to_castle
            r3 = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": 2,
                    "intent": {"type": "regional_arc", "arc": "hub", "method": "return_to_castle", "params": {}},
                },
            )
            assert r3.status_code == 200, r3.text
            assert r3.json()["revision"] == 3

            # rev 3 -> 4: transfer_gear priests_pack from hero-cleric to hero-fighter MUST succeed (HTTP 200)!
            r4 = tab.post(
                f"/campaigns/{session.instance_id}/intent",
                {
                    "revision": 3,
                    "intent": {
                        "type": "transfer_gear",
                        "sender": "hero-cleric",
                        "recipient": "hero-fighter",
                        "item": "priests_pack",
                    },
                },
            )
            assert r4.status_code == 200, r4.text
            v4 = r4.json()
            assert v4["revision"] == 4
            assert current(tab)["revision"] == 4

            # Verify durable disk state after fresh restart.
            restarted = _resume_from_disk(repro_root, session.instance_id)
            assert restarted.state.revision == 4
            assert restarted.state.party.records["hero-cleric"].gold_gp == 5000
            assert restarted.state.party.records["hero-fighter"].gold_gp == 0
            assert any(item.id == "priests_pack" for item in restarted.state.party.records["hero-fighter"].carried)
    finally:
        set_store(None)

    # 2. Verify Slice 2 entry/advance do NOT normalize gold, while combat victory (0 gp delta) DOES normalize gold.
    vic_root = tmp_path / "victory_5000gp"
    vic_root.mkdir()
    session, _ = _create_5000gp_session(vic_root, seed=917)
    ca.execute_regional_arc_intent(
        session, arc="hub", method="enter_borders", params={"slice": "slice1"}, expected_revision=session.state.revision
    )
    assert session.state.party.records["hero-fighter"].gold_gp == 5000
    assert session.state.party.records["hero-cleric"].gold_gp == 0

    ca.execute_regional_arc_intent(
        session, arc="hub", method="advance_borders_slice2", params={}, expected_revision=session.state.revision
    )
    assert session.state.party.records["hero-fighter"].gold_gp == 5000
    assert session.state.party.records["hero-cleric"].gold_gp == 0

    # Set up a real Slice 1 combat at Signal Tower, restore fighter's 5000 gp before start_tactical_combat,
    # confirm start_tactical_combat & retreat keep fighter's 5000 gp, and victory normalizes 5000 gp to hero-cleric!
    vic_s1_root = tmp_path / "victory_s1_5000gp"
    vic_s1_root.mkdir()
    s1_sess, _ = _create_5000gp_session(vic_s1_root, seed=918)
    for arc_t, meth, prm in (
        ("hub", "enter_borders", {"slice": "slice1"}),
        ("borders", "travel_regional", {"leg_id": "leg.bm.0913_to_0912"}),
        ("borders", "accept_signal_watch", {}),
        ("borders", "move_local", {"destination": "loc.bmb1.signal_tower"}),
    ):
        ca.execute_regional_arc_intent(
            s1_sess, arc=arc_t, method=meth, params=prm, expected_revision=s1_sess.state.revision
        )
    # Re-assign current party gp onto hero-fighter inside a clean revision-checked transaction so we isolate combat paths.
    current_gp = s1_sess.state.party.currency_gp
    assert current_gp > 0

    def _place_gold_on_fighter(work):
        for hid, rec in work.state.party.records.items():
            rec.gold_gp = current_gp if hid == "hero-fighter" else 0

    s1_sess._transaction_with_region(s1_sess.state.revision, _place_gold_on_fighter)
    assert s1_sess.state.party.records["hero-fighter"].gold_gp == current_gp
    assert s1_sess.state.party.records["hero-cleric"].gold_gp == 0

    # start_tactical_combat + retreat MUST NOT normalize gold.
    ca.execute_regional_arc_intent(
        s1_sess,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=s1_sess.state.revision,
    )
    assert s1_sess.state.party.records["hero-fighter"].gold_gp == current_gp
    assert s1_sess.state.party.records["hero-cleric"].gold_gp == 0

    ca.retreat_active_arc_combat(s1_sess, expected_revision=s1_sess.state.revision)
    assert s1_sess.state.party.records["hero-fighter"].gold_gp == current_gp
    assert s1_sess.state.party.records["hero-cleric"].gold_gp == 0

    # Re-enter combat and settle victory (Shore Scouts awards XP with 0 gp delta) -> MUST normalize gold to hero-cleric!
    ca.execute_regional_arc_intent(
        s1_sess,
        arc="borders",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmb1.shore_scouts"},
        expected_revision=s1_sess.state.revision,
    )
    ctx = s1_sess._arc_combat
    assert ctx is not None
    ctx.game.deployment_pending = False
    for u in ctx.game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    ctx.game._check_combat_over()
    assert ca.settle_active_arc_combat_if_done(s1_sess, expected_revision=s1_sess.state.revision) is True
    assert s1_sess.state.party.records["hero-cleric"].gold_gp == current_gp
    assert s1_sess.state.party.records["hero-fighter"].gold_gp == 0

    restarted_vic = _resume_from_disk(vic_s1_root, s1_sess.instance_id)
    assert restarted_vic.state.party.records["hero-cleric"].gold_gp == current_gp
    assert restarted_vic.state.party.records["hero-fighter"].gold_gp == 0


def test_a4a_registry_rejects_duplicates_and_retires_5way_branching(tmp_path: Path) -> None:
    """Verify A4a centralized 5-arc registration, duplicate rejection, and retired legacy switches."""
    import campaign_arcs as ca
    import campaign_arcs_borders as cab
    import campaign_arcs_legacy as cal
    import campaign_arcs_raven as car
    import campaign_arcs_ostrobard as cao
    import campaign_arcs_dragon_mountain as cadm
    import campaign_arcs_western_wilds as caww
    import campaign_arcs_southern_frontier as casf
    import campaign_arcs_greywoods_shire as cagw
    import campaign_arcs_northeast_wilds as canw
    import campaign_arcs_castle_intrigue as caci
    import campaign_arcs_smoking_bay as casb
    import campaign_arcs_vasan as cav
    from adventure.campaign_store import CampaignStore

    reg = ca.get_regional_arc_registry()
    assert reg.registered_arcs() == (
        "borders",
        "legacy",
        "raven",
        "vasan",
        "smoking_bay",
        "ostrobard",
        "dragon_mountain",
        "western_wilds",
        "southern_frontier",
        "greywoods_shire",
        "northeast_wilds",
        "castle_intrigue",
    )
    for builder, arc_name in (
        (cab.build_borders_adapter, "borders"),
        (cal.build_legacy_adapter, "legacy"),
        (car.build_raven_adapter, "raven"),
        (casb.build_smoking_bay_adapter, "smoking_bay"),
        (cav.build_vasan_adapter, "vasan"),
        (cao.build_ostrobard_adapter, "ostrobard"),
        (cadm.build_dragon_mountain_adapter, "dragon_mountain"),
        (caww.build_western_wilds_adapter, "western_wilds"),
        (casf.build_southern_frontier_adapter, "southern_frontier"),
        (cagw.build_greywoods_shire_adapter, "greywoods_shire"),
        (canw.build_northeast_wilds_adapter, "northeast_wilds"),
        (caci.build_castle_intrigue_adapter, "castle_intrigue"),
    ):
        with pytest.raises(ValueError, match=f"duplicate_arc_adapter_registration:{arc_name}"):
            reg.register(builder())

    # Superseded Legacy/Raven helpers were retired from campaign_arcs.py while public imports stay intact.
    for retired_name in (
        "_build_legacy_heroes_from_state",
        "_load_legacy_session",
        "_create_fresh_legacy_session",
        "_build_legacy_view",
        "_build_raven_heroes_from_state",
        "_sync_raven_to_k1_k3",
        "_load_raven_session",
        "_create_fresh_raven_session",
        "_build_raven_view",
    ):
        assert not hasattr(ca, retired_name)
    for public_name in (
        "BORDERS_MAP_URL",
        "BORDERS_SCENES",
        "BORDERS_PORTRAITS",
        "LEGACY_MAP_URL",
        "LEGACY_SCENES",
        "LEGACY_PORTRAITS",
        "LEGACY_LOCATION_NAMES",
        "RAVEN_MAP_URL",
        "RAVEN_HQ_MAP_URL",
        "RAVEN_SCENES",
        "RAVEN_PORTRAITS",
        "RAVEN_LOCATION_NAMES",
        "VASAN_MAP_URL",
        "VASAN_SCENES",
        "VASAN_PORTRAITS",
        "SMOKING_BAY_MAP_URL",
        "SMOKING_BAY_SCENES",
        "SMOKING_BAY_PORTRAITS",
        "execute_regional_arc_intent",
        "project_regional_arcs",
        "retreat_active_arc_combat",
        "concede_active_arc_combat",
        "settle_active_arc_combat_if_done",
        "stage_and_commit_arc_combat_action",
    ):
        assert hasattr(ca, public_name), f"Missing preserved public export: {public_name}"

    # Verify optional_arc_packages and fresh projection agree across all 9 arc slices.
    res = make_test_shared_resources(940, party_gp=1500)
    ir, catalog, bindings, _ = campaign_packages.package()
    party = d.Party(records=res.party_records, units=res.party_units, currency_gp=1500, xp_remainder=0)
    session = PlayerCampaignSession.create(
        CampaignStore(tmp_path),
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="A4a Registry Parity",
        districts=campaign_packages.registered_districts(),
    )
    proj = ca.project_regional_arcs(session)
    pkg_ids = [str(pkg["id"]) for pkg in campaign_packages.optional_arc_packages()]
    assert [opt.id for opt in proj.available_arcs] == pkg_ids


def test_a4a_generic_arena_builder_wires_vasan_holmgang_ragnar_and_smoking_bay_underwater(
    tmp_path: Path,
) -> None:
    """Verify `_build_arc_combat_context` applies Vasan holmgang/Ragnar stupor & Smoking Bay underwater flags."""
    import campaign_arcs as ca
    from adventure.campaign_store import CampaignStore
    from campaign_arcs_smoking_bay import dump_smoking_bay_session, load_smoking_bay_session

    def _make_l8(subdir: str) -> PlayerCampaignSession:
        res = make_test_shared_resources(941, level=8, location="loc.bm.harbor", party_gp=2500)
        ir, catalog, bindings, _ = campaign_packages.package()
        party = d.Party(records=res.party_records, units=res.party_units, currency_gp=2500, xp_remainder=0)
        return PlayerCampaignSession.create(
            CampaignStore(tmp_path / subdir),
            ir,
            party,
            catalog=catalog,
            bindings=bindings,
            party_name=f"A4a {subdir}",
            districts=campaign_packages.registered_districts(),
        )

    # 1. Vasan: Ragnar stupor + holmgang surrender trigger & yield settlement through registered adapter.
    vsess = _make_l8("vasan")
    ca.execute_regional_arc_intent(
        vsess, arc="hub", method="enter_vasan", params={"slice": "slice2"}, expected_revision=vsess.state.revision
    )
    ca.execute_regional_arc_intent(
        vsess,
        arc="vasan",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmv.taldane_ragnar", "mode": "holmgang"},
        expected_revision=vsess.state.revision,
    )
    ctx_v = vsess._arc_combat
    assert ctx_v is not None and ctx_v.arc == "vasan"
    assert ctx_v.mode == "holmgang"
    assert ctx_v.holmgang_leader_id == "bmv_king_ragnar_1"
    assert ctx_v.game.surrender_trigger == "holmgang_yield"
    assert ctx_v.game.holmgang_leader_id == "bmv_king_ragnar_1"
    ragnar = ctx_v.game.units["bmv_king_ragnar_1"]
    assert "ragnar_drunken_stupor" in ragnar.spell_modifiers
    assert ragnar.feature_uses.get("ragnar_sober") == 0
    assert ragnar.feature_uses.get("indomitable") == 0
    assert any("holmgang" in entry.text.lower() for entry in ctx_v.game.combat_log)

    ctx_v.game.deployment_pending = False
    ragnar.hp = max(1, ragnar.hp_max // 5)
    ctx_v.game._check_surrender()
    assert ragnar.surrendered is True
    ctx_v.game._check_combat_over()
    assert ca.settle_active_arc_combat_if_done(vsess) is True
    v_after = ca.project_regional_arcs(vsess)
    assert v_after.vasan is not None
    assert v_after.vasan.npc_status["King Ragnar"] == "yielded"

    # 2. Smoking Bay: underwater config + Water Breathing + Cloak of the Tides + Trident of the Reef.
    sb_sess = _make_l8("smoking_bay")
    ca.execute_regional_arc_intent(
        sb_sess, arc="hub", method="enter_smoking_bay", params={"slice": "slice1"}, expected_revision=sb_sess.state.revision
    )
    ca.execute_regional_arc_intent(
        sb_sess,
        arc="smoking_bay",
        method="travel_to",
        params={"destination": "loc.bmsb.neptar_grotto"},
        expected_revision=sb_sess.state.revision,
    )
    ca.execute_regional_arc_intent(
        sb_sess,
        arc="smoking_bay",
        method="attend_neptar_funeral",
        params={"pledge_vengeance": True},
        expected_revision=sb_sess.state.revision,
    )

    staged_reef: list[ca.RegionalSnapshot | None] = [None]

    def _grant_reef_gear(work):
        stored, prov = ca._load_working_arc_record(sb_sess)
        sbs = load_smoking_bay_session(work.state, stored)
        assert sbs is not None
        sbs.state.viz.permanent_items.extend(["cloak_of_the_tides", "trident_of_the_reef_plus1"])
        stored.smoking_bay_json = dump_smoking_bay_session(sbs)
        staged_reef[0] = ca.RegionalSnapshot.from_stored_arc(
            stored, campaign_id=sb_sess.instance_id, revision=work.state.revision, provenance=prov
        )

    sb_sess._transaction_with_region(
        sb_sess.state.revision,
        _grant_reef_gear,
        region=lambda work: staged_reef[0].model_copy(update={"revision": work.state.revision}),  # type: ignore[union-attr]
    )
    ca.execute_regional_arc_intent(
        sb_sess,
        arc="smoking_bay",
        method="travel_to",
        params={"destination": "loc.bmsb.maelstrom_0909"},
        expected_revision=sb_sess.state.revision,
    )
    ca.execute_regional_arc_intent(
        sb_sess,
        arc="smoking_bay",
        method="start_tactical_combat",
        params={"encounter_id": "encounter.bmsb.0909_maelstrom"},
        expected_revision=sb_sess.state.revision,
    )
    ctx_sb = sb_sess._arc_combat
    assert ctx_sb is not None and ctx_sb.arc == "smoking_bay"
    sb_state = ctx_sb.game.to_state()
    assert sb_state.underwater is True
    assert sb_state.underwater_depth_feet == 50
    fighter = ctx_sb.game.units["hero-fighter"]
    assert "water_breathing" in fighter.conditions
    assert "cloak_of_the_tides" in fighter.conditions
    assert "magic_weapon" in fighter.conditions
    assert fighter.damage_type == "piercing"

    # Unknown parameter must fail strict validation without mutating live or disk state.
    rev_before = sb_sess.state.revision
    ca.retreat_active_arc_combat(sb_sess, expected_revision=rev_before)
    rev_after_retreat = sb_sess.state.revision
    with pytest.raises(ArcInvalidParamsError):
        ca.execute_regional_arc_intent(
            sb_sess,
            arc="smoking_bay",
            method="travel_to",
            params={"destination": "loc.bmsb.neptar_grotto", "unexpected_key": 1},
            expected_revision=rev_after_retreat,
        )
    assert sb_sess.state.revision == rev_after_retreat


def test_a4b_openapi_and_campaign_view_expose_launch_intents_backward_compatibly() -> None:
    """Verify A4b additive launch_intent exposure on ArcOptionView, CampaignView, and OpenAPI schema."""
    import main
    from campaign_player import _ensure_regional_launch_intents

    schema = main.app.openapi()
    schemas = schema["components"]["schemas"]
    assert "ArcOptionView" in schemas
    assert "launch_intent" in schemas["ArcOptionView"]["properties"]
    assert "ArcLaunchIntentSpec" in schemas
    assert "RegionalArcIntent" in schemas

    cv_schema = m.CampaignView.model_json_schema()
    cv_defs = cv_schema["$defs"]
    assert "ArcOptionView" in cv_defs
    assert "launch_intent" in cv_defs["ArcOptionView"]["properties"]
    assert "ArcLaunchIntentSpec" in cv_defs

    # Legacy ArcOptionView construction without launch_intent remains valid.
    legacy_opt = m.ArcOptionView(
        id="borders_slice1",
        arc="borders",
        slice="slice1",
        title="The Borders",
        subtitle="Slice 1",
        level_band=[5, 7],
        map_url="/maps/borders.webp",
    )
    assert legacy_opt.launch_intent is None

    # Helper populates missing launch_intent while preserving existing ones.
    existing_intent = ArcLaunchIntentSpec(
        type="regional_arc",
        arc="hub",
        method="enter_smoking_bay",
        params={"slice": "slice2"},
    )
    populated_opt = m.ArcOptionView(
        id="smoking_bay_slice2",
        arc="smoking_bay",
        slice="slice2",
        title="Smoking Bay",
        subtitle="Slice 2",
        level_band=[8, 12],
        map_url="/maps/smoking_bay.webp",
        launch_intent=existing_intent,
    )
    view = m.RegionalArcsView(
        active_arc="none",
        party_min_level=5,
        party_max_level=5,
        at_castle_hub=True,
        castle_location="loc.bm.harbor",
        available_arcs=[legacy_opt, populated_opt],
        hub_hooks=[],
    )
    ensured = _ensure_regional_launch_intents(view)
    assert ensured is view
    assert legacy_opt.launch_intent is not None
    assert legacy_opt.launch_intent.model_dump() == {
        "type": "regional_arc",
        "arc": "hub",
        "method": "enter_borders",
        "params": {"slice": "slice1"},
    }
    assert populated_opt.launch_intent == existing_intent

    # Legacy RegionalArcIntent request shapes remain 100% compatible.
    for raw in (
        {"type": "regional_arc", "arc": "hub", "method": "enter_borders", "params": {"slice": "slice1"}},
        {"type": "regional_arc", "arc": "hub", "method": "enter_legacy", "params": {}},
        {"type": "regional_arc", "arc": "hub", "method": "return_to_castle", "params": {}},
    ):
        req = m.IntentRequest(revision=1, intent=raw)  # type: ignore[arg-type]
        assert isinstance(req.intent, m.RegionalArcIntent)


@pytest.mark.api
def test_a4b_every_registered_launch_option_and_5arc_save_load_roundtrip_and_arc_switching(
    tmp_path: Path,
) -> None:
    """Exercise all 9 registered launch intents, manual/auto save round-trips for all 5 arcs, and arc switching."""
    import main
    from adventure.campaign_store import CampaignStore

    root = tmp_path / "a4b_roundtrip"
    root.mkdir()
    set_store(JsonStore(root))

    def _create_l8_campaign() -> PlayerCampaignSession:
        res = make_test_shared_resources(942, level=8, location="loc.bm.harbor", party_gp=2500)
        ir, catalog, bindings, _ = campaign_packages.package()
        party = d.Party(
            records=res.party_records,
            units=res.party_units,
            currency_gp=2500,
            xp_remainder=0,
        )
        return PlayerCampaignSession.create(
            CampaignStore(root),
            ir,
            party,
            catalog=catalog,
            bindings=bindings,
            party_name="A4b 5-Arc Parity",
            districts=campaign_packages.registered_districts(),
            rng=random.Random(942),
        )

    try:
        session = _create_l8_campaign()
        with TestClient(main.app) as client:
            tab = Tab(client)
            resumed = tab.post(f"/campaigns/{session.instance_id}/resume", {})
            assert resumed.status_code == 200, resumed.text
            view = resumed.json()
            rev = view["revision"]
            available = view["regional_arcs"]["available_arcs"]
            expected_ids = [str(pkg["id"]) for pkg in campaign_packages.optional_arc_packages()]
            assert [opt["id"] for opt in available] == expected_ids
            assert len(available) == 23

            # 1. Every registered launch option carries a valid backend launch_intent and launches cleanly.
            for opt in available:
                li = opt["launch_intent"]
                assert li is not None, f"Missing launch_intent on {opt['id']}"
                validated_intent = m.RegionalArcIntent.model_validate(li)
                assert validated_intent.arc == "hub"

                entered = tab.post(
                    f"/campaigns/{session.instance_id}/intent",
                    {"revision": rev, "intent": li},
                )
                if opt["id"] == "blackmarsh_vasan_slice2":
                    # Vasan Slice 1 was just started above with coastal raiders unresolved, so
                    # launching Slice 2 on the same campaign cleanly rejects with 400 while
                    # launching Slice 2 on a fresh L8 campaign succeeds with 200.
                    assert entered.status_code == 400, entered.text
                    assert entered.json()["detail"] == "vasan_slice1_coastal_raiders_unresolved"
                    fresh_vasan = _create_l8_campaign()
                    fresh_resumed = tab.post(f"/campaigns/{fresh_vasan.instance_id}/resume", {})
                    assert fresh_resumed.status_code == 200, fresh_resumed.text
                    fresh_rev = fresh_resumed.json()["revision"]
                    fresh_entered = tab.post(
                        f"/campaigns/{fresh_vasan.instance_id}/intent",
                        {"revision": fresh_rev, "intent": li},
                    )
                    assert fresh_entered.status_code == 200, fresh_entered.text
                    assert fresh_entered.json()["regional_arcs"]["active_arc"] == "vasan"
                    assert fresh_entered.json()["regional_arcs"]["vasan"]["slice"] == "slice2"
                    resumed_primary = tab.post(f"/campaigns/{session.instance_id}/resume", {})
                    assert resumed_primary.status_code == 200, resumed_primary.text
                    rev = resumed_primary.json()["revision"]
                    continue

                assert entered.status_code == 200, f"{opt['id']}: {entered.text}"
                entered_view = entered.json()
                rev = entered_view["revision"]
                assert entered_view["regional_arcs"]["active_arc"] == opt["arc"]
                arc_panel = entered_view["regional_arcs"][opt["arc"]]
                assert arc_panel is not None
                if "slice" in arc_panel:
                    assert arc_panel["slice"] == opt["slice"]

                returned = tab.post(
                    f"/campaigns/{session.instance_id}/intent",
                    {
                        "revision": rev,
                        "intent": {
                            "type": "regional_arc",
                            "arc": "hub",
                            "method": "return_to_castle",
                            "params": {},
                        },
                    },
                )
                assert returned.status_code == 200, returned.text
                returned_view = returned.json()
                rev = returned_view["revision"]
                assert returned_view["regional_arcs"]["active_arc"] == "none"

            # 2. Progress each of the 5 arcs, manual-save + load round-trip, auto-save resume, and switch arcs.
            first_option_by_arc: dict[str, dict[str, Any]] = {}
            for opt in available:
                first_option_by_arc.setdefault(opt["arc"], opt)

            progressed_state: dict[str, tuple[str, list[str]]] = {}
            for arc_name in ("borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "castle_intrigue"):
                opt = first_option_by_arc[arc_name]
                enter_resp = tab.post(
                    f"/campaigns/{session.instance_id}/intent",
                    {"revision": rev, "intent": opt["launch_intent"]},
                )
                assert enter_resp.status_code == 200, enter_resp.text
                enter_view = enter_resp.json()
                rev = enter_view["revision"]
                arc_view = enter_view["regional_arcs"][arc_name]
                initial_loc = arc_view["location_id"]
                initial_msgs = list(arc_view["messages"])

                candidates = [*arc_view.get("travel_legs", []), *arc_view.get("actions", [])]
                action_btn = next(
                    (
                        btn
                        for btn in candidates
                        if btn["enabled"]
                        and (btn["category"] == "travel" or btn["method"] in {"travel_to", "travel_leg"})
                    ),
                    None,
                ) or next((btn for btn in candidates if btn["enabled"]), None)
                assert action_btn is not None, f"No enabled action in {arc_name}"
                moved_resp = tab.post(
                    f"/campaigns/{session.instance_id}/intent",
                    {
                        "revision": rev,
                        "intent": {
                            "type": "regional_arc",
                            "arc": action_btn["arc"],
                            "method": action_btn["method"],
                            "params": action_btn["params"],
                        },
                    },
                )
                assert moved_resp.status_code == 200, f"{arc_name} action failed: {moved_resp.text}"
                moved_view = moved_resp.json()
                rev = moved_view["revision"]
                new_arc_view = moved_view["regional_arcs"][arc_name]
                new_loc = new_arc_view["location_id"]
                new_msgs = list(new_arc_view["messages"])
                assert new_loc != initial_loc or new_msgs != initial_msgs
                progressed_state[arc_name] = (new_loc, new_msgs)

                # Manual save from inside the active arc.
                save_resp = tab.post(
                    f"/campaigns/{session.instance_id}/saves",
                    {"name": f"Manual {arc_name}", "revision": rev},
                )
                assert save_resp.status_code == 200, save_resp.text
                save_id = save_resp.json()["id"]

                # Load manual save into a branched campaign and verify arc + progress parity.
                loaded_resp = tab.post(f"/campaign-saves/{save_id}/load", {})
                assert loaded_resp.status_code == 200, loaded_resp.text
                loaded_view = loaded_resp.json()
                branch_id = loaded_view["id"]
                assert loaded_view["regional_arcs"]["active_arc"] == arc_name
                assert loaded_view["regional_arcs"][arc_name]["location_id"] == new_loc
                assert loaded_view["regional_arcs"][arc_name]["messages"] == new_msgs

                # Auto-save / resume round-trip on the branched campaign.
                resumed_branch = tab.post(
                    f"/campaigns/{branch_id}/resume",
                    {"recover_interrupted": False},
                )
                assert resumed_branch.status_code == 200, resumed_branch.text
                resumed_branch_view = resumed_branch.json()
                assert resumed_branch_view["regional_arcs"]["active_arc"] == arc_name
                assert resumed_branch_view["regional_arcs"][arc_name]["location_id"] == new_loc
                assert resumed_branch_view["regional_arcs"][arc_name]["messages"] == new_msgs

                # Resume the primary expedition and return to castle hub before entering the next arc.
                resumed_main = tab.post(
                    f"/campaigns/{session.instance_id}/resume",
                    {"recover_interrupted": False},
                )
                assert resumed_main.status_code == 200, resumed_main.text
                rev = resumed_main.json()["revision"]

                hub_resp = tab.post(
                    f"/campaigns/{session.instance_id}/intent",
                    {
                        "revision": rev,
                        "intent": {
                            "type": "regional_arc",
                            "arc": "hub",
                            "method": "return_to_castle",
                            "params": {},
                        },
                    },
                )
                assert hub_resp.status_code == 200, hub_resp.text
                rev = hub_resp.json()["revision"]
                assert hub_resp.json()["regional_arcs"]["active_arc"] == "none"

            # 3. Switch back through all 5 arcs and verify prior progress was preserved without loss.
            for arc_name, (expected_loc, expected_msgs) in progressed_state.items():
                opt = first_option_by_arc[arc_name]
                reenter = tab.post(
                    f"/campaigns/{session.instance_id}/intent",
                    {"revision": rev, "intent": opt["launch_intent"]},
                )
                assert reenter.status_code == 200, reenter.text
                reenter_view = reenter.json()
                rev = reenter_view["revision"]
                assert reenter_view["regional_arcs"]["active_arc"] == arc_name
                assert reenter_view["regional_arcs"][arc_name]["location_id"] == expected_loc
                assert any(
                    o["arc"] == arc_name and o["started"] is True
                    for o in reenter_view["regional_arcs"]["available_arcs"]
                )
    finally:
        set_store(None)

