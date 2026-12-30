"""Strictly typed, revision-bound regional arc snapshots for single-owner campaign storage.

Part of R6 Task P1 (`docs/restructuring/save-compatibility.md` Section 4.1).
Regional arc state belongs to the same SQLite database (`campaigns.sqlite3`) and
atomic transaction as its owning `CampaignRecord`.

Every snapshot is bound to:
- `campaign_id`: the owning `CampaignRecord.id` UUID (never `CampaignRecord.campaign_id`),
- `revision`: the exact matching `CampaignRecord.revision`.

All models enforce `ConfigDict(extra="forbid")`, strict integer/boolean separation,
and full inner arc payload + K1/K3 ledger validation. Existing SRD 5.2 rules consumers
are referenced unchanged; see repository `NOTICE`.
"""
from __future__ import annotations

from collections.abc import Iterable
from contextlib import closing
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import sqlite3
from typing import TYPE_CHECKING, Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationError, ValidationInfo, field_validator, model_validator

from adventure.borders_operations import (
    BORDERS_SLICE2_P5_CARRYOVER_FIELDS,
    BordersSlice1State,
    Slice2State,
    slice2_lossless_baseline_19d20985_dict,
)
from adventure.dragon_mountain_operations import (
    DRAGON_MOUNTAIN_FACTIONS,
    DRAGON_MOUNTAIN_K3_CLOCKS,
    DRAGON_MOUNTAIN_KNOWLEDGE,
    LOCATIONS_HEX as DRAGON_MOUNTAIN_LOCATIONS_HEX,
    DragonMountainState,
)
from adventure.k1_factions import (
    BLACKMARSH_ALL_FACTIONS,
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_BASELINE_KNOWLEDGE,
    BLACKMARSH_BORDERS_KNOWLEDGE,
    BLACKMARSH_CASTLE_INTRIGUE_FACTIONS,
    BLACKMARSH_CASTLE_INTRIGUE_KNOWLEDGE,
    BLACKMARSH_DRAGON_MOUNTAIN_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    BLACKMARSH_GREYWOODS_SHIRE_FACTIONS,
    BLACKMARSH_GREYWOODS_SHIRE_KNOWLEDGE,
    BLACKMARSH_NORTHEAST_WILDS_KNOWLEDGE,
    BLACKMARSH_LEGACY_KNOWLEDGE,
    BLACKMARSH_OSTROBARD_KNOWLEDGE,
    BLACKMARSH_RAVEN_KNOWLEDGE,
    BLACKMARSH_SMOKING_BAY_KNOWLEDGE,
    BLACKMARSH_SOUTHERN_FRONTIER_KNOWLEDGE,
    BLACKMARSH_VASAN_KNOWLEDGE,
    BLACKMARSH_WESTERN_WILDS_FACTIONS,
    BLACKMARSH_WESTERN_WILDS_KNOWLEDGE,
    FactionLedgerState,
    validate_faction_ledger,
)
from adventure.k3_travel import (
    BLACKMARSH_ALL_CLOCKS,
    BLACKMARSH_ALL_LARGE_FORCES,
    BLACKMARSH_BASELINE_CLOCKS,
    BLACKMARSH_BASELINE_LARGE_FORCES,
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_LARGE_FORCES,
    BLACKMARSH_BORDERS_SIGNALS,
    BLACKMARSH_CASTLE_INTRIGUE_CLOCKS,
    BLACKMARSH_CASTLE_INTRIGUE_LARGE_FORCES,
    BLACKMARSH_DRAGON_MOUNTAIN_CLOCKS,
    BLACKMARSH_GREYWOODS_SHIRE_CLOCKS,
    BLACKMARSH_GREYWOODS_SHIRE_LARGE_FORCES,
    BLACKMARSH_NORTHEAST_WILDS_CLOCKS,
    BLACKMARSH_NORTHEAST_WILDS_LARGE_FORCES,
    BLACKMARSH_OSTROBARD_CLOCKS,
    BLACKMARSH_RAVEN_CLOCKS,
    BLACKMARSH_RAVEN_LARGE_FORCES,
    BLACKMARSH_SMOKING_BAY_CLOCKS,
    BLACKMARSH_SOUTHERN_FRONTIER_CLOCKS,
    BLACKMARSH_SOUTHERN_FRONTIER_LARGE_FORCES,
    BLACKMARSH_VASAN_CLOCKS,
    BLACKMARSH_VASAN_LARGE_FORCES,
    BLACKMARSH_WESTERN_WILDS_CLOCKS,
    BLACKMARSH_WESTERN_WILDS_LARGE_FORCES,
    TravelLedgerState,
    validate_travel_ledger,
)
from adventure.legacy_operations import LEGACY_SCHEMA_VERSION, TEMPLE_SCROLL_STOCK, LegacySlice1State
from adventure.ostrobard_operations import (
    LOCATIONS_HEX as OSTROBARD_LOCATIONS_HEX,
    OSTROBARD_FACTIONS,
    OSTROBARD_K3_CLOCKS,
    OSTROBARD_KNOWLEDGE,
    OstrobardState,
)
from adventure.raven_operations import (
    RAVEN_SCHEMA_VERSION,
    WESSEX_SHOP_CATALOG,
    RavenSlice1State,
    RavenSlice2State,
)
from adventure.smoking_bay_operations import (
    LOCATIONS_HEX as SMOKING_BAY_LOCATIONS_HEX,
    SMOKING_BAY_FACTIONS,
    SMOKING_BAY_K3_CLOCKS,
    SMOKING_BAY_KNOWLEDGE,
    SmokingBayState,
)
from adventure.vasan_operations import (
    TAVIS_SCROLL_STOCK,
    VASAN_FACTIONS,
    VASAN_K3_CLOCKS,
    VASAN_KNOWLEDGE,
    VasanSchema13Envelope,
)
from adventure.western_wilds_operations import (
    LOCATIONS_HEX as WESTERN_WILDS_LOCATIONS_HEX,
    WESTERN_WILDS_FACTIONS,
    WESTERN_WILDS_K3_CLOCKS,
    WESTERN_WILDS_KNOWLEDGE,
    WESTERN_WILDS_LARGE_FORCES,
    WesternWildsState,
)
from adventure.southern_frontier_operations import (
    LOCATIONS_HEX as SOUTHERN_FRONTIER_LOCATIONS_HEX,
    SOUTHERN_FRONTIER_FACTIONS,
    SOUTHERN_FRONTIER_K3_CLOCKS,
    SOUTHERN_FRONTIER_KNOWLEDGE,
    SOUTHERN_FRONTIER_LARGE_FORCES,
    SouthernFrontierState,
)
from adventure.greywoods_shire_operations import (
    GREYWOODS_SHIRE_FACTIONS,
    GREYWOODS_SHIRE_K3_CLOCKS,
    GREYWOODS_SHIRE_KNOWLEDGE,
    GREYWOODS_SHIRE_LARGE_FORCES,
    LOCATIONS_HEX as GREYWOODS_SHIRE_LOCATIONS_HEX,
    GreywoodsShireState,
)
from adventure.northeast_wilds_operations import (
    LOCATIONS_HEX as NORTHEAST_WILDS_LOCATIONS_HEX,
    NORTHEAST_WILDS_FACTIONS,
    NORTHEAST_WILDS_K3_CLOCKS,
    NORTHEAST_WILDS_KNOWLEDGE,
    NORTHEAST_WILDS_LARGE_FORCES,
    NortheastWildsState,
)
from adventure.castle_intrigue_operations import (
    CASTLE_INTRIGUE_FACTIONS,
    CASTLE_INTRIGUE_K3_CLOCKS,
    CASTLE_INTRIGUE_KNOWLEDGE,
    CASTLE_INTRIGUE_LARGE_FORCES,
    LOCATIONS_HEX as CASTLE_INTRIGUE_LOCATIONS_HEX,
    CastleIntrigueState,
)
from fast_copy import FastCopyModel
from storage_records import RecordUnavailable

if TYPE_CHECKING:
    from adventure.campaign_state import CampaignRecord
    from adventure.district_state import State

CURRENT_REGION_SCHEMA = 1
READABLE_REGION_SCHEMAS: tuple[int, ...] = (1,)
REGION_FORMAT = "campaign-regional-snapshot"
LEGACY_ARC_SIDECAR_FILENAME = "campaign_arcs.sqlite3"
LEGACY_ARC_SIDECAR_DB_VERSION = 0

ArcName = Literal["borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"]
ActiveArc = Literal["none", "borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"]
ArcSlice = Literal["slice1", "slice2"]
RegionDigestShape = Literal["v8", "v7", "v6", "v5", "v4", "v3", "v2", "v1"]

Nat = Annotated[int, Field(strict=True, ge=0)]
StrictInt = Annotated[int, Field(strict=True)]
StrictStr = Annotated[str, Field(strict=True)]

_REQUIRED_SNAPSHOT_KEYS_V1 = frozenset(
    {
        "schema_version",
        "format",
        "campaign_id",
        "revision",
        "active_arc",
        "borders",
        "legacy",
        "raven",
        "vasan",
        "smoking_bay",
        "raven_shared_consumables",
        "messages",
        "provenance",
    }
)
_REQUIRED_SNAPSHOT_KEYS_V2 = _REQUIRED_SNAPSHOT_KEYS_V1 | frozenset({"ostrobard"})
_REQUIRED_SNAPSHOT_KEYS_V3 = _REQUIRED_SNAPSHOT_KEYS_V2 | frozenset({"dragon_mountain"})
_REQUIRED_SNAPSHOT_KEYS_V4 = _REQUIRED_SNAPSHOT_KEYS_V3 | frozenset({"western_wilds"})
_REQUIRED_SNAPSHOT_KEYS_V5 = _REQUIRED_SNAPSHOT_KEYS_V4 | frozenset({"southern_frontier"})
_REQUIRED_SNAPSHOT_KEYS_V6 = _REQUIRED_SNAPSHOT_KEYS_V5 | frozenset({"greywoods_shire"})
_REQUIRED_SNAPSHOT_KEYS_V7 = _REQUIRED_SNAPSHOT_KEYS_V6 | frozenset({"northeast_wilds"})
_REQUIRED_SNAPSHOT_KEYS_V8 = _REQUIRED_SNAPSHOT_KEYS_V7 | frozenset({"castle_intrigue"})
_REQUIRED_SNAPSHOT_KEYS = _REQUIRED_SNAPSHOT_KEYS_V8

_REGIONAL_MESSAGES_KEYS_V1 = frozenset({"borders", "legacy", "raven", "vasan", "smoking_bay"})
_REGIONAL_MESSAGES_KEYS_V2 = _REGIONAL_MESSAGES_KEYS_V1 | frozenset({"ostrobard"})
_REGIONAL_MESSAGES_KEYS_V3 = _REGIONAL_MESSAGES_KEYS_V2 | frozenset({"dragon_mountain"})
_REGIONAL_MESSAGES_KEYS_V4 = _REGIONAL_MESSAGES_KEYS_V3 | frozenset({"western_wilds"})
_REGIONAL_MESSAGES_KEYS_V5 = _REGIONAL_MESSAGES_KEYS_V4 | frozenset({"southern_frontier"})
_REGIONAL_MESSAGES_KEYS_V6 = _REGIONAL_MESSAGES_KEYS_V5 | frozenset({"greywoods_shire"})
_REGIONAL_MESSAGES_KEYS_V7 = _REGIONAL_MESSAGES_KEYS_V6 | frozenset({"northeast_wilds"})
_REGIONAL_MESSAGES_KEYS_V8 = _REGIONAL_MESSAGES_KEYS_V7 | frozenset({"castle_intrigue"})


def _reject_json_constant(token: str) -> Any:
    raise ValueError(f"invalid_json_constant:{token}")


def _reject_duplicate_json_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate_json_key:{key}")
        out[key] = value
    return out


def _strict_json_loads(raw: str) -> Any:
    if not isinstance(raw, str):
        raise ValueError("json_payload_must_be_string")
    return json.loads(
        raw,
        parse_constant=_reject_json_constant,
        object_pairs_hook=_reject_duplicate_json_pairs,
    )


_BORDERS_SLICE1_KEYS: frozenset[str] = frozenset(BordersSlice1State.model_fields.keys())
_BORDERS_SLICE2_FULL_KEYS: frozenset[str] = frozenset(Slice2State.model_fields.keys())
_BORDERS_SLICE2_BASELINE_KEYS: frozenset[str] = _BORDERS_SLICE2_FULL_KEYS - frozenset(
    BORDERS_SLICE2_P5_CARRYOVER_FIELDS
)

# Fixed initialized map key sets per arc (legitimately sparse maps like flags/caches stay unconstrained).
_BORDERS_SLICE1_QUEST_KEYS: frozenset[str] = frozenset(
    {
        "quest.bmb1.caravan_smoke",
        "quest.bmb1.signal_watch",
        "quest.bmb1.causari_inquiry",
    }
)
_BORDERS_SLICE1_ENCOUNTER_KEYS: frozenset[str] = frozenset(
    {
        "encounter.bmb1.troll_wagon_pack",
        "encounter.bmb1.troll_prowlers",
        "encounter.bmb1.troll_carrion_pair",
        "encounter.bmb1.shore_scouts",
    }
)
_BORDERS_SLICE2_ENCOUNTER_KEYS: frozenset[str] = frozenset(
    {
        "encounter.bmb2.ochre_jellies",
        "encounter.bmb2.black_pudding",
        "encounter.bm.0107.vanguard",
        "encounter.bm.0107.supply_train",
        "encounter.bm.0107.sigrun_command",
        "encounter.bmb2.maracan_court",
    }
)
_LEGACY_SCROLL_STOCK_KEYS: frozenset[str] = frozenset(TEMPLE_SCROLL_STOCK.keys())
_RAVEN_SHOP_STOCK_KEYS: frozenset[str] = frozenset(WESSEX_SHOP_CATALOG.keys())
_VASAN_SLICE1_QUEST_KEYS: frozenset[str] = frozenset(
    {
        "quest.bmv.coastal_raiders",
        "quest.bmv.crab_hunt",
    }
)
_VASAN_SLICE2_QUEST_KEYS: frozenset[str] = frozenset(
    {
        "quest.bmv.signet_ring",
        "quest.bmv.vasan_succession",
    }
)
_VASAN_SCROLL_STOCK_KEYS: frozenset[str] = frozenset(TAVIS_SCROLL_STOCK.keys())

_STORED_ARC_KEYS_V1: frozenset[str] = frozenset(
    {
        "active_arc",
        "borders_slice",
        "borders_json",
        "borders_messages",
        "legacy_json",
        "legacy_messages",
    }
)
_STORED_ARC_KEYS_V2: frozenset[str] = _STORED_ARC_KEYS_V1 | frozenset(
    {
        "raven_slice",
        "raven_json",
        "raven_messages",
        "raven_shared_consumables",
    }
)
_STORED_ARC_KEYS_V3: frozenset[str] = _STORED_ARC_KEYS_V2 | frozenset(
    {
        "vasan_slice",
        "vasan_json",
        "vasan_messages",
    }
)
_STORED_ARC_KEYS_V4: frozenset[str] = _STORED_ARC_KEYS_V3 | frozenset(
    {
        "smoking_bay_slice",
        "smoking_bay_json",
        "smoking_bay_messages",
    }
)
_STORED_ARC_KEYS_V5: frozenset[str] = _STORED_ARC_KEYS_V4 | frozenset(
    {
        "ostrobard_slice",
        "ostrobard_json",
        "ostrobard_messages",
    }
)
_STORED_ARC_KEYS_V6: frozenset[str] = _STORED_ARC_KEYS_V5 | frozenset(
    {
        "dragon_mountain_slice",
        "dragon_mountain_json",
        "dragon_mountain_messages",
    }
)
_STORED_ARC_KEYS_V7: frozenset[str] = _STORED_ARC_KEYS_V6 | frozenset(
    {
        "western_wilds_slice",
        "western_wilds_json",
        "western_wilds_messages",
    }
)
_STORED_ARC_KEYS_V8: frozenset[str] = _STORED_ARC_KEYS_V7 | frozenset(
    {
        "southern_frontier_slice",
        "southern_frontier_json",
        "southern_frontier_messages",
    }
)
_STORED_ARC_KEYS_V9: frozenset[str] = _STORED_ARC_KEYS_V8 | frozenset(
    {
        "greywoods_shire_slice",
        "greywoods_shire_json",
        "greywoods_shire_messages",
    }
)
_STORED_ARC_KEYS_V10: frozenset[str] = _STORED_ARC_KEYS_V9 | frozenset(
    {
        "northeast_wilds_slice",
        "northeast_wilds_json",
        "northeast_wilds_messages",
    }
)
_STORED_ARC_KEYS_V11: frozenset[str] = _STORED_ARC_KEYS_V10 | frozenset(
    {
        "castle_intrigue_slice",
        "castle_intrigue_json",
        "castle_intrigue_messages",
    }
)
_STORED_ARC_HISTORICAL_KEY_SETS: tuple[frozenset[str], ...] = (
    _STORED_ARC_KEYS_V1,
    _STORED_ARC_KEYS_V2,
    _STORED_ARC_KEYS_V3,
    _STORED_ARC_KEYS_V4,
    _STORED_ARC_KEYS_V5,
    _STORED_ARC_KEYS_V6,
    _STORED_ARC_KEYS_V7,
    _STORED_ARC_KEYS_V8,
    _STORED_ARC_KEYS_V9,
    _STORED_ARC_KEYS_V10,
    _STORED_ARC_KEYS_V11,
)

_LEGACY_PAYLOAD_MIN_KEYS: frozenset[str] = frozenset(
    {"schema_version", "package_id", "legacy_state", "seed"}
)
_LEGACY_PAYLOAD_FULL_KEYS: frozenset[str] = _LEGACY_PAYLOAD_MIN_KEYS | frozenset(
    {"k1_factions", "k3_travel"}
)
_RAVEN_PAYLOAD_MIN_KEYS: frozenset[str] = frozenset({"schema_version", "slice_id", "raven_state"})
_RAVEN_PAYLOAD_FULL_KEYS: frozenset[str] = _RAVEN_PAYLOAD_MIN_KEYS | frozenset({"k1_hooks"})


def _allowed_key_sets_for_model(
    model_cls: type[BaseModel],
    *,
    allow_historical_sidecar: bool = False,
) -> tuple[frozenset[str], ...]:
    if model_cls.__name__ == "RegionalSnapshot":
        return (_REQUIRED_SNAPSHOT_KEYS_V8, _REQUIRED_SNAPSHOT_KEYS_V7, _REQUIRED_SNAPSHOT_KEYS_V6, _REQUIRED_SNAPSHOT_KEYS_V5, _REQUIRED_SNAPSHOT_KEYS_V4, _REQUIRED_SNAPSHOT_KEYS_V3, _REQUIRED_SNAPSHOT_KEYS_V2, _REQUIRED_SNAPSHOT_KEYS_V1)
    if model_cls.__name__ == "RegionalMessages":
        return (_REGIONAL_MESSAGES_KEYS_V8, _REGIONAL_MESSAGES_KEYS_V7, _REGIONAL_MESSAGES_KEYS_V6, _REGIONAL_MESSAGES_KEYS_V5, _REGIONAL_MESSAGES_KEYS_V4, _REGIONAL_MESSAGES_KEYS_V3, _REGIONAL_MESSAGES_KEYS_V2, _REGIONAL_MESSAGES_KEYS_V1)
    if allow_historical_sidecar:
        if model_cls is Slice2State:
            return (_BORDERS_SLICE2_FULL_KEYS, _BORDERS_SLICE2_BASELINE_KEYS)
        if model_cls.__name__ == "LegacyArcPayload":
            return (_LEGACY_PAYLOAD_FULL_KEYS, _LEGACY_PAYLOAD_MIN_KEYS)
        if model_cls.__name__ == "RavenArcPayload":
            return (_RAVEN_PAYLOAD_FULL_KEYS, _RAVEN_PAYLOAD_MIN_KEYS)
    return (frozenset(model_cls.model_fields.keys()),)


def _check_persisted_model_keys(
    raw: Any,
    model_cls: type[BaseModel],
    *,
    context: str,
    allow_historical_sidecar: bool = False,
) -> None:
    if not isinstance(raw, dict):
        raise ValueError(f"{context}_must_be_object")
    actual = frozenset(raw.keys())
    if actual not in _allowed_key_sets_for_model(model_cls, allow_historical_sidecar=allow_historical_sidecar):
        raise ValueError(f"{context}_missing_or_unknown_fields")


def _validate_persisted_tree(
    raw: Any,
    parsed: Any,
    *,
    context: str,
    allow_historical_sidecar: bool = False,
) -> None:
    """Recursively verify persisted dicts supply every required field with strict scalar types.

    Prevents Pydantic default factories from silently inventing missing quests, flags,
    encounters, ledgers, or nested submodel fields, and blocks bool/int/str coercions.
    """
    if parsed is None:
        if raw is not None:
            raise ValueError(f"{context}_expected_null")
        return
    tp = type(parsed)
    if tp is str:
        if type(raw) is not str:
            raise ValueError(f"{context}_expected_str")
        return
    if tp is int:
        if type(raw) is not int:
            raise ValueError(f"{context}_expected_int")
        return
    if tp is bool:
        if type(raw) is not bool:
            raise ValueError(f"{context}_expected_bool")
        return
    if tp is float:
        if type(raw) not in (int, float) or not math.isfinite(raw):
            raise ValueError(f"{context}_expected_finite_number")
        return
    if tp is dict:
        if not isinstance(raw, dict) or raw.keys() != parsed.keys():
            raise ValueError(f"{context}_dict_shape_mismatch")
        for key, parsed_val in parsed.items():
            _validate_persisted_tree(
                raw[key],
                parsed_val,
                context=f"{context}[{key}]",
                allow_historical_sidecar=allow_historical_sidecar,
            )
        return
    if tp is list or tp is tuple:
        if not isinstance(raw, (list, tuple)) or len(raw) != len(parsed):
            raise ValueError(f"{context}_sequence_shape_mismatch")
        for idx, (raw_item, parsed_item) in enumerate(zip(raw, parsed)):
            _validate_persisted_tree(
                raw_item,
                parsed_item,
                context=f"{context}[{idx}]",
                allow_historical_sidecar=allow_historical_sidecar,
            )
        return
    if isinstance(parsed, BaseModel):
        if isinstance(raw, BaseModel):
            return
        _check_persisted_model_keys(
            raw,
            tp,
            context=context,
            allow_historical_sidecar=allow_historical_sidecar,
        )
        for key in raw:
            _validate_persisted_tree(
                raw[key],
                getattr(parsed, key),
                context=f"{context}.{key}",
                allow_historical_sidecar=allow_historical_sidecar,
            )
        return
    if isinstance(parsed, dict):
        if not isinstance(raw, dict) or raw.keys() != parsed.keys():
            raise ValueError(f"{context}_dict_shape_mismatch")
        for key, parsed_val in parsed.items():
            _validate_persisted_tree(
                raw[key],
                parsed_val,
                context=f"{context}[{key}]",
                allow_historical_sidecar=allow_historical_sidecar,
            )
        return
    if isinstance(parsed, (list, tuple)):
        if not isinstance(raw, (list, tuple)) or len(raw) != len(parsed):
            raise ValueError(f"{context}_sequence_shape_mismatch")
        for idx, (raw_item, parsed_item) in enumerate(zip(raw, parsed)):
            _validate_persisted_tree(
                raw_item,
                parsed_item,
                context=f"{context}[{idx}]",
                allow_historical_sidecar=allow_historical_sidecar,
            )
        return
    if isinstance(parsed, (set, frozenset)):
        if not isinstance(raw, (list, tuple, set, frozenset)):
            raise ValueError(f"{context}_set_shape_mismatch")
        if parsed:
            elem_types = {type(item) for item in parsed}
            for item in raw:
                if type(item) not in elem_types:
                    raise ValueError(f"{context}_set_element_type_mismatch")
        return


def _validate_persisted_model(
    raw: Any,
    model_cls: type[BaseModel],
    *,
    context: str,
    allow_historical_sidecar: bool = False,
) -> Any:
    """Validate required keys BEFORE Pydantic defaults run, then verify nested shape and scalar types."""
    _check_persisted_model_keys(
        raw,
        model_cls,
        context=context,
        allow_historical_sidecar=allow_historical_sidecar,
    )
    parsed = model_cls.model_validate(
        raw,
        context={"allow_historical_sidecar": allow_historical_sidecar},
    )
    _validate_persisted_tree(
        raw,
        parsed,
        context=context,
        allow_historical_sidecar=allow_historical_sidecar,
    )
    return parsed


def _canonicalize(value: Any) -> Any:
    """Produce a JSON-safe, hash-seed-independent canonical Python structure."""
    t = type(value)
    if t is str or t is int or t is bool or value is None or t is float:
        return value
    if t is dict:
        if not value:
            return {}
        all_str = True
        for k in value:
            if type(k) is not str:
                all_str = False
                break
        if all_str:
            return {key: _canonicalize(value[key]) for key in sorted(value)}
        return {str(key): _canonicalize(val) for key, val in sorted(value.items(), key=lambda item: str(item[0]))}
    if t is list or t is tuple:
        return [_canonicalize(item) for item in value]
    if t is set or t is frozenset:
        items = [_canonicalize(item) for item in value]
        return sorted(items, key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False, allow_nan=False))
    if isinstance(value, dict):
        return {str(key): _canonicalize(val) for key, val in sorted(value.items(), key=lambda item: str(item[0]))}
    if isinstance(value, (set, frozenset)):
        items = [_canonicalize(item) for item in value]
        return sorted(items, key=lambda item: json.dumps(item, sort_keys=True, ensure_ascii=False, allow_nan=False))
    if isinstance(value, (list, tuple)):
        return [_canonicalize(item) for item in value]
    return value


def _validate_campaign_k3_group_completeness(ledger: TravelLedgerState) -> None:
    """Enforce per-arc K3 clock and large-force group completeness when integrated entries exist."""
    clock_keys = frozenset(ledger.clocks.keys())
    force_keys = frozenset(ledger.large_forces.keys())
    raven_clocks = frozenset(BLACKMARSH_RAVEN_CLOCKS.keys())
    raven_forces = frozenset(BLACKMARSH_RAVEN_LARGE_FORCES.keys())
    if (clock_keys & raven_clocks) or (force_keys & raven_forces):
        if not (raven_clocks <= clock_keys):
            raise ValueError("k3_raven_clocks_incomplete")
        if not (raven_forces <= force_keys):
            raise ValueError("k3_raven_large_forces_incomplete")
    vasan_clocks = frozenset(BLACKMARSH_VASAN_CLOCKS.keys())
    vasan_forces = frozenset(BLACKMARSH_VASAN_LARGE_FORCES.keys())
    if (clock_keys & vasan_clocks) or (force_keys & vasan_forces):
        if not (vasan_clocks <= clock_keys):
            raise ValueError("k3_vasan_clocks_incomplete")
        if not (vasan_forces <= force_keys):
            raise ValueError("k3_vasan_large_forces_incomplete")
    sb_clocks = frozenset(BLACKMARSH_SMOKING_BAY_CLOCKS.keys())
    if (clock_keys & sb_clocks) and not (sb_clocks <= clock_keys):
        raise ValueError("k3_smoking_bay_clocks_incomplete")
    ost_clocks = frozenset(BLACKMARSH_OSTROBARD_CLOCKS.keys())
    if (clock_keys & ost_clocks) and not (ost_clocks <= clock_keys):
        raise ValueError("k3_ostrobard_clocks_incomplete")
    dm_clocks = frozenset(BLACKMARSH_DRAGON_MOUNTAIN_CLOCKS.keys())
    if (clock_keys & dm_clocks) and not (dm_clocks <= clock_keys):
        raise ValueError("k3_dragon_mountain_clocks_incomplete")
    ww_clocks = frozenset(BLACKMARSH_WESTERN_WILDS_CLOCKS.keys())
    ww_forces = frozenset(BLACKMARSH_WESTERN_WILDS_LARGE_FORCES.keys())
    if (clock_keys & ww_clocks) or (force_keys & ww_forces):
        if not (ww_clocks <= clock_keys):
            raise ValueError("k3_western_wilds_clocks_incomplete")
        if not (ww_forces <= force_keys):
            raise ValueError("k3_western_wilds_large_forces_incomplete")
    sf_clocks = frozenset(BLACKMARSH_SOUTHERN_FRONTIER_CLOCKS.keys())
    sf_forces = frozenset(BLACKMARSH_SOUTHERN_FRONTIER_LARGE_FORCES.keys())
    if (clock_keys & sf_clocks) or (force_keys & sf_forces):
        if not (sf_clocks <= clock_keys):
            raise ValueError("k3_southern_frontier_clocks_incomplete")
        if not (sf_forces <= force_keys):
            raise ValueError("k3_southern_frontier_large_forces_incomplete")
    gw_clocks = frozenset(BLACKMARSH_GREYWOODS_SHIRE_CLOCKS.keys())
    gw_forces = frozenset(BLACKMARSH_GREYWOODS_SHIRE_LARGE_FORCES.keys())
    if (clock_keys & gw_clocks) or (force_keys & gw_forces):
        if not (gw_clocks <= clock_keys):
            raise ValueError("k3_greywoods_shire_clocks_incomplete")
        if not (gw_forces <= force_keys):
            raise ValueError("k3_greywoods_shire_large_forces_incomplete")
    nw_clocks = frozenset(BLACKMARSH_NORTHEAST_WILDS_CLOCKS.keys())
    nw_forces = frozenset(BLACKMARSH_NORTHEAST_WILDS_LARGE_FORCES.keys())
    if (clock_keys & nw_clocks) or (force_keys & nw_forces):
        if not (nw_clocks <= clock_keys):
            raise ValueError("k3_northeast_wilds_clocks_incomplete")
        if not (nw_forces <= force_keys):
            raise ValueError("k3_northeast_wilds_large_forces_incomplete")
    ci_clocks = frozenset(BLACKMARSH_CASTLE_INTRIGUE_CLOCKS.keys())
    ci_forces = frozenset(BLACKMARSH_CASTLE_INTRIGUE_LARGE_FORCES.keys())
    if (clock_keys & ci_clocks) or (force_keys & ci_forces):
        if not (ci_clocks <= clock_keys):
            raise ValueError("k3_castle_intrigue_clocks_incomplete")
        if not (ci_forces <= force_keys):
            raise ValueError("k3_castle_intrigue_large_forces_incomplete")


def _validate_borders_k1_knowledge_groups(ledger: FactionLedgerState) -> None:
    """Enforce per-arc K1 knowledge group completeness when campaign-wide entries are seeded."""
    knowledge_keys = frozenset(ledger.knowledge.keys())
    for group_name, group in (
        ("legacy", BLACKMARSH_LEGACY_KNOWLEDGE),
        ("raven", BLACKMARSH_RAVEN_KNOWLEDGE),
        ("vasan", BLACKMARSH_VASAN_KNOWLEDGE),
        ("smoking_bay", BLACKMARSH_SMOKING_BAY_KNOWLEDGE),
        ("ostrobard", BLACKMARSH_OSTROBARD_KNOWLEDGE),
        ("dragon_mountain", BLACKMARSH_DRAGON_MOUNTAIN_KNOWLEDGE),
        ("western_wilds", BLACKMARSH_WESTERN_WILDS_KNOWLEDGE),
        ("southern_frontier", BLACKMARSH_SOUTHERN_FRONTIER_KNOWLEDGE),
        ("greywoods_shire", BLACKMARSH_GREYWOODS_SHIRE_KNOWLEDGE),
        ("northeast_wilds", BLACKMARSH_NORTHEAST_WILDS_KNOWLEDGE),
        ("castle_intrigue", BLACKMARSH_CASTLE_INTRIGUE_KNOWLEDGE),
    ):
        gkeys = frozenset(group.keys())
        if (knowledge_keys & gkeys) and not (gkeys <= knowledge_keys):
            raise ValueError(f"k1_{group_name}_knowledge_incomplete")


def _require_strict_int(value: Any, *, field_name: str, minimum: int | None = None) -> int:
    if type(value) is not int:
        raise ValueError(f"invalid_{field_name}_not_int")
    if minimum is not None and value < minimum:
        raise ValueError(f"invalid_{field_name}_below_minimum")
    return value


class _Strict(FastCopyModel):
    model_config = ConfigDict(extra="forbid")


class RegionMigrationProvenance(_Strict):
    """Audit metadata recorded when a regional snapshot is imported or forked."""

    source: Literal["legacy_arc_sidecar", "manual_save_branch"]
    source_owner_id: StrictStr = Field(min_length=1)
    source_file: StrictStr | None = None
    source_sha256: StrictStr | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    imported_at_revision: Nat | None = None

    @field_validator("imported_at_revision", mode="before")
    @classmethod
    def _validate_imported_revision(cls, value: Any) -> Any:
        if value is not None:
            _require_strict_int(value, field_name="imported_at_revision", minimum=0)
        return value


class RegionalMessages(_Strict):
    """Display message queues preserved per regional arc."""

    borders: list[StrictStr] = Field(default_factory=list)
    legacy: list[StrictStr] = Field(default_factory=list)
    raven: list[StrictStr] = Field(default_factory=list)
    vasan: list[StrictStr] = Field(default_factory=list)
    smoking_bay: list[StrictStr] = Field(default_factory=list)
    ostrobard: list[StrictStr] = Field(default_factory=list)
    dragon_mountain: list[StrictStr] = Field(default_factory=list)
    western_wilds: list[StrictStr] = Field(default_factory=list)
    southern_frontier: list[StrictStr] = Field(default_factory=list)
    greywoods_shire: list[StrictStr] = Field(default_factory=list)
    northeast_wilds: list[StrictStr] = Field(default_factory=list)
    castle_intrigue: list[StrictStr] = Field(default_factory=list)

    def has_any(self) -> bool:
        return bool(
            self.borders
            or self.legacy
            or self.raven
            or self.vasan
            or self.smoking_bay
            or self.ostrobard
            or self.dragon_mountain
            or self.western_wilds
            or self.southern_frontier
            or self.greywoods_shire
            or self.northeast_wilds
            or self.castle_intrigue
        )


class BordersArcSnapshot(_Strict):
    """Typed Borders (Slice 1 or Slice 2) state snapshot with K1/K3 validation."""

    slice: ArcSlice
    state: BordersSlice1State | Slice2State

    @model_validator(mode="before")
    @classmethod
    def _parse_slice_state(cls, value: Any, info: ValidationInfo) -> Any:
        if not isinstance(value, dict):
            return value
        allow_hist = bool(info.context and info.context.get("allow_historical_sidecar"))
        slice_name = value.get("slice")
        raw_state = value.get("state")
        if slice_name == "slice1":
            if type(raw_state) is BordersSlice1State:
                parsed = BordersSlice1State.model_validate(raw_state.model_dump(mode="json"))
            elif isinstance(raw_state, dict):
                parsed = _validate_persisted_model(
                    raw_state,
                    BordersSlice1State,
                    context="borders_slice1",
                    allow_historical_sidecar=allow_hist,
                )
            else:
                raise ValueError("borders_slice1_state_required")
            return {**value, "state": parsed}
        if slice_name == "slice2":
            if type(raw_state) is Slice2State:
                parsed = Slice2State.model_validate(raw_state.model_dump(mode="json"))
            elif isinstance(raw_state, dict):
                parsed = _validate_persisted_model(
                    raw_state,
                    Slice2State,
                    context="borders_slice2",
                    allow_historical_sidecar=allow_hist,
                )
            else:
                raise ValueError("borders_slice2_state_required")
            return {**value, "state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> BordersArcSnapshot:
        expected_cls = BordersSlice1State if self.slice == "slice1" else Slice2State
        if type(self.state) is not expected_cls:
            raise ValueError(f"borders_slice_state_mismatch:{self.slice}")
        if (
            type(self.state.elapsed_rounds) is not int
            or self.state.elapsed_rounds < 0
            or type(self.state.party_gp) is not int
            or self.state.party_gp < 0
            or type(self.state.party_xp) is not int
            or self.state.party_xp < 0
        ):
            raise ValueError("borders_negative_or_invalid_counters")
        if self.slice == "slice1":
            assert isinstance(self.state, BordersSlice1State)
            if frozenset(self.state.quests.keys()) != _BORDERS_SLICE1_QUEST_KEYS:
                raise ValueError("borders_slice1_quests_incomplete_or_unknown")
            if frozenset(self.state.encounters.keys()) != _BORDERS_SLICE1_ENCOUNTER_KEYS:
                raise ValueError("borders_slice1_encounters_incomplete_or_unknown")
        else:
            assert isinstance(self.state, Slice2State)
            if frozenset(self.state.encounters.keys()) != _BORDERS_SLICE2_ENCOUNTER_KEYS:
                raise ValueError("borders_slice2_encounters_incomplete_or_unknown")
            if self.state.slice1_quests and frozenset(self.state.slice1_quests.keys()) != _BORDERS_SLICE1_QUEST_KEYS:
                raise ValueError("borders_slice2_slice1_quests_incomplete_or_unknown")
        validate_faction_ledger(
            self.state.k1_factions,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            required_factions=BLACKMARSH_FACTIONS.keys(),
            required_knowledge=BLACKMARSH_BORDERS_KNOWLEDGE.keys() if self.slice == "slice1" else None,
        )
        if self.slice == "slice1":
            _validate_borders_k1_knowledge_groups(self.state.k1_factions)
        validate_travel_ledger(
            self.state.k3_travel,
            clock_specs=BLACKMARSH_ALL_CLOCKS,
            signal_specs=BLACKMARSH_BORDERS_SIGNALS,
            force_specs=BLACKMARSH_ALL_LARGE_FORCES,
            required_clocks=BLACKMARSH_BORDERS_CLOCKS.keys(),
            required_signals=BLACKMARSH_BORDERS_SIGNALS.keys(),
            required_forces=BLACKMARSH_BORDERS_LARGE_FORCES.keys(),
        )
        _validate_campaign_k3_group_completeness(self.state.k3_travel)
        return self

    def to_legacy_json(self) -> str:
        return json.dumps(_canonicalize(self.state.model_dump(mode="python")), sort_keys=True, allow_nan=False)

    def to_baseline_v1_json(self) -> str:
        """Serialize to genuine baseline `19d20985`-compatible JSON, refusing lossy downgrades."""
        if self.slice == "slice2":
            assert isinstance(self.state, Slice2State)
            return json.dumps(
                _canonicalize(slice2_lossless_baseline_19d20985_dict(self.state)),
                sort_keys=True,
                allow_nan=False,
            )
        return self.to_legacy_json()


class LegacyArcPayload(_Strict):
    """Typed payload matching `LegacySlice1Session.dump_snapshot_json()`."""

    schema_version: Literal[13] = LEGACY_SCHEMA_VERSION
    package_id: Literal["blackmarsh_legacy_slice1"] = "blackmarsh_legacy_slice1"
    legacy_state: LegacySlice1State
    seed: StrictInt = 918
    k1_factions: FactionLedgerState | None = None
    k3_travel: TravelLedgerState | None = None

    @field_validator("schema_version", mode="before")
    @classmethod
    def _validate_schema_version(cls, value: Any) -> int:
        version = _require_strict_int(value, field_name="legacy_schema_version")
        if version != LEGACY_SCHEMA_VERSION:
            raise ValueError(f"unsupported_legacy_schema_version:{version}")
        return version

    @field_validator("seed", mode="before")
    @classmethod
    def _validate_seed(cls, value: Any) -> int:
        return _require_strict_int(value, field_name="legacy_seed")

    @model_validator(mode="after")
    def _validate_ledgers(self) -> LegacyArcPayload:
        if frozenset(self.legacy_state.temple_scroll_stock.keys()) != _LEGACY_SCROLL_STOCK_KEYS:
            raise ValueError("legacy_temple_scroll_stock_incomplete_or_unknown")
        if self.k1_factions is not None:
            validate_faction_ledger(
                self.k1_factions,
                factions=BLACKMARSH_ALL_FACTIONS,
                declarations=BLACKMARSH_ALL_KNOWLEDGE,
                required_factions=BLACKMARSH_FACTIONS.keys(),
            )
        if self.k3_travel is not None:
            k3_initialized = bool(
                self.k3_travel.clocks or self.k3_travel.signals or self.k3_travel.large_forces
            )
            validate_travel_ledger(
                self.k3_travel,
                clock_specs=BLACKMARSH_ALL_CLOCKS,
                signal_specs=BLACKMARSH_BORDERS_SIGNALS,
                force_specs=BLACKMARSH_ALL_LARGE_FORCES,
                required_clocks=BLACKMARSH_BORDERS_CLOCKS.keys() if k3_initialized else None,
                required_signals=BLACKMARSH_BORDERS_SIGNALS.keys() if k3_initialized else None,
                required_forces=BLACKMARSH_BORDERS_LARGE_FORCES.keys() if k3_initialized else None,
            )
            if k3_initialized:
                _validate_campaign_k3_group_completeness(self.k3_travel)
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.model_dump(mode="python"))
        if self.k1_factions is None:
            data.pop("k1_factions", None)
        if self.k3_travel is None:
            data.pop("k3_travel", None)
        return json.dumps(data, sort_keys=True, allow_nan=False)


class LegacyArcSnapshot(_Strict):
    """Typed Atacyl's Legacy Slice 1 arc snapshot."""

    payload: LegacyArcPayload

    @model_validator(mode="before")
    @classmethod
    def _validate_persisted_payload(cls, value: Any, info: ValidationInfo) -> Any:
        if isinstance(value, dict) and isinstance(value.get("payload"), dict):
            allow_hist = bool(info.context and info.context.get("allow_historical_sidecar"))
            parsed = _validate_persisted_model(
                value["payload"],
                LegacyArcPayload,
                context="legacy_payload",
                allow_historical_sidecar=allow_hist,
            )
            return {**value, "payload": parsed}
        return value

    def to_legacy_json(self) -> str:
        return self.payload.to_legacy_json()


class RavenK1Hooks(_Strict):
    """Strict model for `export_raven_save_payload()["k1_hooks"]`."""

    ostrobards_standing: StrictInt
    raven_standing: StrictInt
    verified_knowledge: list[StrictStr] = Field(default_factory=list)
    rumor_13_untouched_false: Literal[True] = True
    greywood_distinct_from_raven: Literal[True] = True
    witness_reports: list[StrictStr] = Field(default_factory=list)

    @field_validator("ostrobards_standing", "raven_standing", mode="before")
    @classmethod
    def _validate_standing_int(cls, value: Any) -> int:
        return _require_strict_int(value, field_name="raven_standing")


class RavenArcPayload(_Strict):
    """Typed payload matching `RavenCampaignSession.dump_snapshot_json()`."""

    schema_version: Literal[13] = RAVEN_SCHEMA_VERSION
    slice_id: ArcSlice
    # Keep subclass `RavenSlice2State` first so Pydantic union serialization never drops Slice 2 fields.
    raven_state: RavenSlice2State | RavenSlice1State
    k1_hooks: RavenK1Hooks | None = None

    @field_validator("schema_version", mode="before")
    @classmethod
    def _validate_schema_version(cls, value: Any) -> int:
        version = _require_strict_int(value, field_name="raven_schema_version")
        if version != RAVEN_SCHEMA_VERSION:
            raise ValueError(f"unsupported_raven_schema_version:{version}")
        return version

    @model_validator(mode="before")
    @classmethod
    def _parse_raven_state(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        slice_id = value.get("slice_id")
        raw_state = value.get("raven_state")
        if slice_id == "slice1":
            if type(raw_state) is RavenSlice1State:
                raw_dict = raw_state.model_dump(mode="json")
                _require_strict_int(raw_dict.get("schema_version"), field_name="raven_state_schema_version")
                parsed: RavenSlice1State | RavenSlice2State = RavenSlice1State.model_validate(raw_dict)
            elif isinstance(raw_state, dict):
                if "schema_version" in raw_state:
                    _require_strict_int(raw_state.get("schema_version"), field_name="raven_state_schema_version")
                parsed = _validate_persisted_model(raw_state, RavenSlice1State, context="raven_slice1")
            else:
                raise ValueError("raven_slice1_state_required")
            return {**value, "raven_state": parsed}
        if slice_id == "slice2":
            if type(raw_state) is RavenSlice2State:
                raw_dict = raw_state.model_dump(mode="json")
                _require_strict_int(raw_dict.get("schema_version"), field_name="raven_state_schema_version")
                parsed = RavenSlice2State.model_validate(raw_dict)
            elif isinstance(raw_state, dict):
                if "schema_version" in raw_state:
                    _require_strict_int(raw_state.get("schema_version"), field_name="raven_state_schema_version")
                parsed = _validate_persisted_model(raw_state, RavenSlice2State, context="raven_slice2")
            else:
                raise ValueError("raven_slice2_state_required")
            return {**value, "raven_state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> RavenArcPayload:
        expected_cls = RavenSlice1State if self.slice_id == "slice1" else RavenSlice2State
        if type(self.raven_state) is not expected_cls:
            raise ValueError(f"raven_slice_state_mismatch:{self.slice_id}")
        if self.raven_state.slice_id != self.slice_id:
            raise ValueError(
                f"raven_slice_id_mismatch:envelope={self.slice_id},state={self.raven_state.slice_id}"
            )
        if type(self.raven_state.schema_version) is not int or self.raven_state.schema_version != RAVEN_SCHEMA_VERSION:
            raise ValueError(f"unsupported_raven_state_schema_version:{self.raven_state.schema_version}")
        if frozenset(self.raven_state.shop_stock.keys()) != _RAVEN_SHOP_STOCK_KEYS:
            raise ValueError("raven_shop_stock_incomplete_or_unknown")
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.model_dump(mode="python"))
        if self.k1_hooks is None:
            data.pop("k1_hooks", None)
        return json.dumps(data, sort_keys=True, allow_nan=False)


class RavenArcSnapshot(_Strict):
    """Typed Raven Pressure & Resistance (Slice 1 or Slice 2) arc snapshot."""

    slice: ArcSlice
    payload: RavenArcPayload

    @model_validator(mode="before")
    @classmethod
    def _validate_persisted_payload(cls, value: Any, info: ValidationInfo) -> Any:
        if isinstance(value, dict) and isinstance(value.get("payload"), dict):
            allow_hist = bool(info.context and info.context.get("allow_historical_sidecar"))
            parsed = _validate_persisted_model(
                value["payload"],
                RavenArcPayload,
                context="raven_payload",
                allow_historical_sidecar=allow_hist,
            )
            return {**value, "payload": parsed}
        return value

    @model_validator(mode="after")
    def _validate_slice_match(self) -> RavenArcSnapshot:
        if self.payload.slice_id != self.slice:
            raise ValueError(f"raven_snapshot_slice_mismatch:{self.slice}!={self.payload.slice_id}")
        return self

    def to_legacy_json(self) -> str:
        return self.payload.to_legacy_json()


class VasanArcSnapshot(_Strict):
    """Typed Vasan (Slice 1 or Slice 2) arc snapshot backed by `VasanSchema13Envelope`."""

    slice: ArcSlice
    payload: VasanSchema13Envelope

    @model_validator(mode="before")
    @classmethod
    def _check_raw_schema_version(cls, value: Any) -> Any:
        if isinstance(value, dict):
            raw_payload = value.get("payload")
            if isinstance(raw_payload, dict):
                if "schema_version" in raw_payload:
                    _require_strict_int(raw_payload["schema_version"], field_name="vasan_schema_version")
                parsed = _validate_persisted_model(raw_payload, VasanSchema13Envelope, context="vasan_payload")
                return {**value, "payload": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> VasanArcSnapshot:
        _require_strict_int(self.payload.schema_version, field_name="vasan_schema_version")
        expected_slice_id = "blackmarsh_vasan_slice1" if self.slice == "slice1" else "blackmarsh_vasan_slice2"
        if self.payload.vasan_state.slice_id != expected_slice_id:
            raise ValueError(
                f"vasan_slice_mismatch:expected={expected_slice_id},actual={self.payload.vasan_state.slice_id}"
            )
        qkeys = frozenset(self.payload.vasan_state.quests.keys())
        if self.slice == "slice1":
            if qkeys != _VASAN_SLICE1_QUEST_KEYS:
                raise ValueError("vasan_slice1_quests_incomplete_or_unknown")
        elif qkeys not in (_VASAN_SLICE2_QUEST_KEYS, _VASAN_SLICE1_QUEST_KEYS | _VASAN_SLICE2_QUEST_KEYS):
            raise ValueError("vasan_slice2_quests_incomplete_or_unknown")
        if frozenset(self.payload.vasan_state.scroll_stock.keys()) != _VASAN_SCROLL_STOCK_KEYS:
            raise ValueError("vasan_scroll_stock_incomplete_or_unknown")
        req_factions = frozenset(VASAN_FACTIONS.keys())
        req_knowledge = frozenset(VASAN_KNOWLEDGE.keys())
        req_clocks = frozenset(VASAN_K3_CLOCKS.keys())
        force_required = (
            self.slice == "slice1"
            or (_VASAN_SLICE1_QUEST_KEYS <= qkeys)
            or bool(self.payload.k3_travel.large_forces)
            or bool(self.payload.vasan_state.k3_travel.large_forces)
        )
        req_forces = frozenset(BLACKMARSH_VASAN_LARGE_FORCES.keys()) if force_required else None
        validate_faction_ledger(
            self.payload.k1_factions,
            factions=VASAN_FACTIONS,
            declarations=VASAN_KNOWLEDGE,
            required_factions=req_factions,
            required_knowledge=req_knowledge,
        )
        validate_travel_ledger(
            self.payload.k3_travel,
            clock_specs=VASAN_K3_CLOCKS,
            force_specs=BLACKMARSH_VASAN_LARGE_FORCES,
            required_clocks=req_clocks,
            required_forces=req_forces,
        )
        validate_faction_ledger(
            self.payload.vasan_state.k1_factions,
            factions=VASAN_FACTIONS,
            declarations=VASAN_KNOWLEDGE,
            required_factions=req_factions,
            required_knowledge=req_knowledge,
        )
        validate_travel_ledger(
            self.payload.vasan_state.k3_travel,
            clock_specs=VASAN_K3_CLOCKS,
            force_specs=BLACKMARSH_VASAN_LARGE_FORCES,
            required_clocks=req_clocks,
            required_forces=req_forces,
        )
        if self.payload.k1_factions != self.payload.vasan_state.k1_factions:
            raise ValueError("vasan_outer_nested_k1_mismatch")
        if self.payload.k3_travel != self.payload.vasan_state.k3_travel:
            raise ValueError("vasan_outer_nested_k3_mismatch")
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.payload.model_dump(mode="python"))
        return json.dumps(data, sort_keys=True, allow_nan=False)


class SmokingBayArcSnapshot(_Strict):
    """Typed Smoking Bay & Viz (Slice 1 or Slice 2) arc snapshot."""

    slice: ArcSlice
    state: SmokingBayState

    @model_validator(mode="before")
    @classmethod
    def _check_raw_slice_unlocked(cls, value: Any) -> Any:
        if isinstance(value, dict):
            raw_state = value.get("state")
            if isinstance(raw_state, dict):
                if "slice_unlocked" in raw_state:
                    _require_strict_int(raw_state["slice_unlocked"], field_name="smoking_bay_slice_unlocked")
                parsed = _validate_persisted_model(raw_state, SmokingBayState, context="smoking_bay_state")
                return {**value, "state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> SmokingBayArcSnapshot:
        _require_strict_int(self.state.slice_unlocked, field_name="smoking_bay_slice_unlocked")
        expected_unlocked = 2 if self.slice == "slice2" else 1
        if self.state.slice_unlocked != expected_unlocked:
            raise ValueError(
                f"smoking_bay_slice_mismatch:slice={self.slice},slice_unlocked={self.state.slice_unlocked}"
            )
        if self.state.location_id not in SMOKING_BAY_LOCATIONS_HEX:
            raise ValueError(f"unknown_smoking_bay_location:{self.state.location_id}")
        if any(loc not in SMOKING_BAY_LOCATIONS_HEX for loc in self.state.visited_locations):
            raise ValueError("unknown_smoking_bay_visited_location")
        if (
            type(self.state.elapsed_rounds) is not int
            or self.state.elapsed_rounds < 0
            or type(self.state.party_gp) is not int
            or self.state.party_gp < 0
            or type(self.state.party_xp) is not int
            or self.state.party_xp < 0
            or type(self.state.party_size) is not int
            or self.state.party_size < 1
        ):
            raise ValueError("smoking_bay_invalid_counters")
        validate_faction_ledger(
            self.state.k1,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            required_factions=SMOKING_BAY_FACTIONS.keys(),
            required_knowledge=SMOKING_BAY_KNOWLEDGE.keys(),
        )
        validate_travel_ledger(
            self.state.k3,
            clock_specs=SMOKING_BAY_K3_CLOCKS,
            required_clocks=SMOKING_BAY_K3_CLOCKS.keys(),
        )
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.state.model_dump(mode="python"))
        return json.dumps(data, sort_keys=True, allow_nan=False)


class OstrobardArcSnapshot(_Strict):
    """Typed Ostrobard Heartland & Dragonbane (Slice 1 or Slice 2) arc snapshot."""

    slice: ArcSlice
    state: OstrobardState

    @model_validator(mode="before")
    @classmethod
    def _check_raw_slice_unlocked(cls, value: Any) -> Any:
        if isinstance(value, dict):
            raw_state = value.get("state")
            if isinstance(raw_state, dict):
                if "slice_unlocked" in raw_state:
                    _require_strict_int(raw_state["slice_unlocked"], field_name="ostrobard_slice_unlocked")
                parsed = _validate_persisted_model(raw_state, OstrobardState, context="ostrobard_state")
                return {**value, "state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> OstrobardArcSnapshot:
        _require_strict_int(self.state.slice_unlocked, field_name="ostrobard_slice_unlocked")
        expected_unlocked = 2 if self.slice == "slice2" else 1
        if self.state.slice_unlocked != expected_unlocked:
            raise ValueError(
                f"ostrobard_slice_mismatch:slice={self.slice},slice_unlocked={self.state.slice_unlocked}"
            )
        if self.state.location_id not in OSTROBARD_LOCATIONS_HEX:
            raise ValueError(f"unknown_ostrobard_location:{self.state.location_id}")
        if any(loc not in OSTROBARD_LOCATIONS_HEX for loc in self.state.visited_locations):
            raise ValueError("unknown_ostrobard_visited_location")
        if (
            type(self.state.elapsed_rounds) is not int
            or self.state.elapsed_rounds < 0
            or type(self.state.party_gp) is not int
            or self.state.party_gp < 0
            or type(self.state.party_xp) is not int
            or self.state.party_xp < 0
            or type(self.state.party_size) is not int
            or self.state.party_size < 1
        ):
            raise ValueError("ostrobard_invalid_counters")
        validate_faction_ledger(
            self.state.k1,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            required_factions=OSTROBARD_FACTIONS.keys(),
            required_knowledge=OSTROBARD_KNOWLEDGE.keys(),
        )
        validate_travel_ledger(
            self.state.k3,
            clock_specs=OSTROBARD_K3_CLOCKS,
            required_clocks=OSTROBARD_K3_CLOCKS.keys(),
        )
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.state.model_dump(mode="python"))
        return json.dumps(data, sort_keys=True, allow_nan=False)


class DragonMountainArcSnapshot(_Strict):
    """Typed Dragon Alliances & the Mountain (Slice 1 or Slice 2) arc snapshot."""

    slice: ArcSlice
    state: DragonMountainState

    @model_validator(mode="before")
    @classmethod
    def _check_raw_state(cls, value: Any) -> Any:
        if isinstance(value, dict):
            raw_state = value.get("state")
            if isinstance(raw_state, dict):
                if "schema_version" in raw_state:
                    _require_strict_int(raw_state["schema_version"], field_name="dragon_mountain_schema_version")
                parsed = _validate_persisted_model(raw_state, DragonMountainState, context="dragon_mountain_state")
                return {**value, "state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> DragonMountainArcSnapshot:
        expected_unlocked = self.slice == "slice2"
        if self.state.slice_id != self.slice or self.state.slice2_unlocked != expected_unlocked:
            raise ValueError(
                f"dragon_mountain_slice_mismatch:slice={self.slice},slice_id={self.state.slice_id},unlocked={self.state.slice2_unlocked}"
            )
        if self.state.location_id not in DRAGON_MOUNTAIN_LOCATIONS_HEX:
            raise ValueError(f"unknown_dragon_mountain_location:{self.state.location_id}")
        if (
            type(self.state.elapsed_rounds) is not int
            or self.state.elapsed_rounds < 0
            or type(self.state.party_gp) is not int
            or self.state.party_gp < 0
            or type(self.state.party_xp) is not int
            or self.state.party_xp < 0
        ):
            raise ValueError("dragon_mountain_invalid_counters")
        validate_faction_ledger(
            self.state.k1_factions,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            required_factions=DRAGON_MOUNTAIN_FACTIONS.keys(),
            required_knowledge=DRAGON_MOUNTAIN_KNOWLEDGE.keys(),
        )
        validate_travel_ledger(
            self.state.k3_travel,
            clock_specs=DRAGON_MOUNTAIN_K3_CLOCKS,
            required_clocks=DRAGON_MOUNTAIN_K3_CLOCKS.keys(),
        )
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.state.model_dump(mode="python"))
        return json.dumps(data, sort_keys=True, allow_nan=False)


class WesternWildsArcSnapshot(_Strict):
    """Typed Western Wilds & Oldan Hold (Slice 1 or Slice 2) arc snapshot."""

    slice: ArcSlice
    state: WesternWildsState

    @model_validator(mode="before")
    @classmethod
    def _check_raw_state(cls, value: Any) -> Any:
        if isinstance(value, dict):
            raw_state = value.get("state")
            if isinstance(raw_state, dict):
                if "schema_version" in raw_state:
                    _require_strict_int(raw_state["schema_version"], field_name="western_wilds_schema_version")
                parsed = _validate_persisted_model(raw_state, WesternWildsState, context="western_wilds_state")
                return {**value, "state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> WesternWildsArcSnapshot:
        expected_unlocked = self.slice == "slice2"
        if self.state.slice_id != self.slice or self.state.slice2_unlocked != expected_unlocked:
            raise ValueError(
                f"western_wilds_slice_mismatch:slice={self.slice},slice_id={self.state.slice_id},unlocked={self.state.slice2_unlocked}"
            )
        if self.state.location_id not in WESTERN_WILDS_LOCATIONS_HEX:
            raise ValueError(f"unknown_western_wilds_location:{self.state.location_id}")
        if (
            type(self.state.elapsed_rounds) is not int
            or self.state.elapsed_rounds < 0
            or type(self.state.party_gp) is not int
            or self.state.party_gp < 0
            or type(self.state.party_xp) is not int
            or self.state.party_xp < 0
        ):
            raise ValueError("western_wilds_invalid_counters")
        validate_faction_ledger(
            self.state.k1_factions,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            required_factions=WESTERN_WILDS_FACTIONS.keys(),
            required_knowledge=WESTERN_WILDS_KNOWLEDGE.keys(),
        )
        validate_travel_ledger(
            self.state.k3_travel,
            clock_specs=WESTERN_WILDS_K3_CLOCKS,
            force_specs=WESTERN_WILDS_LARGE_FORCES,
            required_clocks=WESTERN_WILDS_K3_CLOCKS.keys(),
            required_forces=WESTERN_WILDS_LARGE_FORCES.keys(),
        )
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.state.model_dump(mode="python"))
        return json.dumps(data, sort_keys=True, allow_nan=False)


class SouthernFrontierArcSnapshot(_Strict):
    """Typed Southern Frontier & Swamp Monolith (L6–10) arc snapshot."""

    slice: ArcSlice
    state: SouthernFrontierState

    @model_validator(mode="before")
    @classmethod
    def _check_raw_state(cls, value: Any) -> Any:
        if isinstance(value, dict):
            raw_state = value.get("state")
            if isinstance(raw_state, dict):
                if "schema_version" in raw_state:
                    _require_strict_int(raw_state["schema_version"], field_name="southern_frontier_schema_version")
                parsed = _validate_persisted_model(raw_state, SouthernFrontierState, context="southern_frontier_state")
                return {**value, "state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> SouthernFrontierArcSnapshot:
        expected_unlocked = self.slice == "slice2"
        if self.state.slice_id != self.slice or self.state.slice2_unlocked != expected_unlocked:
            raise ValueError(
                f"southern_frontier_slice_mismatch:slice={self.slice},slice_id={self.state.slice_id},unlocked={self.state.slice2_unlocked}"
            )
        if self.state.location_id not in SOUTHERN_FRONTIER_LOCATIONS_HEX:
            raise ValueError(f"unknown_southern_frontier_location:{self.state.location_id}")
        if (
            type(self.state.elapsed_rounds) is not int
            or self.state.elapsed_rounds < 0
            or type(self.state.party_gp) is not int
            or self.state.party_gp < 0
            or type(self.state.party_xp) is not int
            or self.state.party_xp < 0
        ):
            raise ValueError("southern_frontier_invalid_counters")
        validate_faction_ledger(
            self.state.k1_factions,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            required_factions=SOUTHERN_FRONTIER_FACTIONS.keys(),
            required_knowledge=SOUTHERN_FRONTIER_KNOWLEDGE.keys(),
        )
        validate_travel_ledger(
            self.state.k3_travel,
            clock_specs=SOUTHERN_FRONTIER_K3_CLOCKS,
            force_specs=SOUTHERN_FRONTIER_LARGE_FORCES,
            required_clocks=SOUTHERN_FRONTIER_K3_CLOCKS.keys(),
            required_forces=SOUTHERN_FRONTIER_LARGE_FORCES.keys(),
        )
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.state.model_dump(mode="python"))
        return json.dumps(data, sort_keys=True, allow_nan=False)


class GreywoodsShireArcSnapshot(_Strict):
    """Typed Greywoods, Stardell Falls & the Halfling Shire (L5–9) arc snapshot."""

    slice: ArcSlice
    state: GreywoodsShireState

    @model_validator(mode="before")
    @classmethod
    def _check_raw_state(cls, value: Any) -> Any:
        if isinstance(value, dict):
            raw_state = value.get("state")
            if isinstance(raw_state, dict):
                if "schema_version" in raw_state:
                    _require_strict_int(raw_state["schema_version"], field_name="greywoods_shire_schema_version")
                parsed = _validate_persisted_model(raw_state, GreywoodsShireState, context="greywoods_shire_state")
                return {**value, "state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> GreywoodsShireArcSnapshot:
        expected_unlocked = self.slice == "slice2"
        if self.state.slice_id != self.slice or self.state.slice2_unlocked != expected_unlocked:
            raise ValueError(
                f"greywoods_shire_slice_mismatch:slice={self.slice},slice_id={self.state.slice_id},unlocked={self.state.slice2_unlocked}"
            )
        if self.state.location_id not in GREYWOODS_SHIRE_LOCATIONS_HEX:
            raise ValueError(f"unknown_greywoods_shire_location:{self.state.location_id}")
        if (
            type(self.state.elapsed_rounds) is not int
            or self.state.elapsed_rounds < 0
            or type(self.state.party_gp) is not int
            or self.state.party_gp < 0
            or type(self.state.party_xp) is not int
            or self.state.party_xp < 0
        ):
            raise ValueError("greywoods_shire_invalid_counters")
        validate_faction_ledger(
            self.state.k1_factions,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            required_factions=GREYWOODS_SHIRE_FACTIONS.keys(),
            required_knowledge=GREYWOODS_SHIRE_KNOWLEDGE.keys(),
        )
        validate_travel_ledger(
            self.state.k3_travel,
            clock_specs=GREYWOODS_SHIRE_K3_CLOCKS,
            force_specs=GREYWOODS_SHIRE_LARGE_FORCES,
            required_clocks=GREYWOODS_SHIRE_K3_CLOCKS.keys(),
            required_forces=GREYWOODS_SHIRE_LARGE_FORCES.keys(),
        )
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.state.model_dump(mode="python"))
        return json.dumps(data, sort_keys=True, allow_nan=False)


class NortheastWildsArcSnapshot(_Strict):
    """Typed Northeast Wilds & Crimson Hills (L7–11) arc snapshot."""

    slice: ArcSlice
    state: NortheastWildsState

    @model_validator(mode="before")
    @classmethod
    def _check_raw_state(cls, value: Any) -> Any:
        if isinstance(value, dict):
            raw_state = value.get("state")
            if isinstance(raw_state, dict):
                if "schema_version" in raw_state:
                    _require_strict_int(raw_state["schema_version"], field_name="northeast_wilds_schema_version")
                parsed = _validate_persisted_model(raw_state, NortheastWildsState, context="northeast_wilds_state")
                return {**value, "state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> NortheastWildsArcSnapshot:
        expected_unlocked = self.slice == "slice2"
        if self.state.slice_id != self.slice or self.state.slice2_unlocked != expected_unlocked:
            raise ValueError(
                f"northeast_wilds_slice_mismatch:slice={self.slice},slice_id={self.state.slice_id},unlocked={self.state.slice2_unlocked}"
            )
        if self.state.location_id not in NORTHEAST_WILDS_LOCATIONS_HEX:
            raise ValueError(f"unknown_northeast_wilds_location:{self.state.location_id}")
        if (
            type(self.state.elapsed_rounds) is not int
            or self.state.elapsed_rounds < 0
            or type(self.state.party_gp) is not int
            or self.state.party_gp < 0
            or type(self.state.party_xp) is not int
            or self.state.party_xp < 0
        ):
            raise ValueError("northeast_wilds_invalid_counters")
        validate_faction_ledger(
            self.state.k1_factions,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            required_factions=NORTHEAST_WILDS_FACTIONS.keys(),
            required_knowledge=NORTHEAST_WILDS_KNOWLEDGE.keys(),
        )
        validate_travel_ledger(
            self.state.k3_travel,
            clock_specs=NORTHEAST_WILDS_K3_CLOCKS,
            force_specs=NORTHEAST_WILDS_LARGE_FORCES,
            required_clocks=NORTHEAST_WILDS_K3_CLOCKS.keys(),
            required_forces=NORTHEAST_WILDS_LARGE_FORCES.keys(),
        )
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.state.model_dump(mode="python"))
        return json.dumps(data, sort_keys=True, allow_nan=False)


class CastleIntrigueArcSnapshot(_Strict):
    """Typed Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10) arc snapshot."""

    slice: ArcSlice
    state: CastleIntrigueState

    @model_validator(mode="before")
    @classmethod
    def _check_raw_state(cls, value: Any) -> Any:
        if isinstance(value, dict):
            raw_state = value.get("state")
            if isinstance(raw_state, dict):
                if "schema_version" in raw_state:
                    _require_strict_int(raw_state["schema_version"], field_name="castle_intrigue_schema_version")
                parsed = _validate_persisted_model(raw_state, CastleIntrigueState, context="castle_intrigue_state")
                return {**value, "state": parsed}
        return value

    @model_validator(mode="after")
    def _validate_consistency(self) -> CastleIntrigueArcSnapshot:
        expected_unlocked = self.slice == "slice2"
        if self.state.slice_id != self.slice or self.state.slice2_unlocked != expected_unlocked:
            raise ValueError(
                f"castle_intrigue_slice_mismatch:slice={self.slice},slice_id={self.state.slice_id},unlocked={self.state.slice2_unlocked}"
            )
        if self.state.location_id not in CASTLE_INTRIGUE_LOCATIONS_HEX:
            raise ValueError(f"unknown_castle_intrigue_location:{self.state.location_id}")
        if (
            type(self.state.elapsed_rounds) is not int
            or self.state.elapsed_rounds < 0
            or type(self.state.party_gp) is not int
            or self.state.party_gp < 0
            or type(self.state.party_xp) is not int
            or self.state.party_xp < 0
        ):
            raise ValueError("castle_intrigue_invalid_counters")
        validate_faction_ledger(
            self.state.k1_factions,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            required_factions=CASTLE_INTRIGUE_FACTIONS.keys(),
            required_knowledge=CASTLE_INTRIGUE_KNOWLEDGE.keys(),
        )
        validate_travel_ledger(
            self.state.k3_travel,
            clock_specs=CASTLE_INTRIGUE_K3_CLOCKS,
            force_specs=CASTLE_INTRIGUE_LARGE_FORCES,
            required_clocks=CASTLE_INTRIGUE_K3_CLOCKS.keys(),
            required_forces=CASTLE_INTRIGUE_LARGE_FORCES.keys(),
        )
        return self

    def to_legacy_json(self) -> str:
        data = _canonicalize(self.state.model_dump(mode="python"))
        return json.dumps(data, sort_keys=True, allow_nan=False)


class LegacyArcRecordFields(_Strict):
    """Strict mirror of legacy `campaign_arcs.StoredArcRecord` for decoupled conversion."""

    active_arc: ActiveArc = "none"
    borders_slice: ArcSlice | None = None
    borders_json: StrictStr | None = None
    borders_messages: list[StrictStr] = Field(default_factory=list)
    legacy_json: StrictStr | None = None
    legacy_messages: list[StrictStr] = Field(default_factory=list)
    raven_slice: ArcSlice | None = None
    raven_json: StrictStr | None = None
    raven_messages: list[StrictStr] = Field(default_factory=list)
    raven_shared_consumables: dict[StrictStr, Nat] = Field(default_factory=dict)
    vasan_slice: ArcSlice | None = None
    vasan_json: StrictStr | None = None
    vasan_messages: list[StrictStr] = Field(default_factory=list)
    smoking_bay_slice: ArcSlice | None = None
    smoking_bay_json: StrictStr | None = None
    smoking_bay_messages: list[StrictStr] = Field(default_factory=list)
    ostrobard_slice: ArcSlice | None = None
    ostrobard_json: StrictStr | None = None
    ostrobard_messages: list[StrictStr] = Field(default_factory=list)
    dragon_mountain_slice: ArcSlice | None = None
    dragon_mountain_json: StrictStr | None = None
    dragon_mountain_messages: list[StrictStr] = Field(default_factory=list)
    western_wilds_slice: ArcSlice | None = None
    western_wilds_json: StrictStr | None = None
    western_wilds_messages: list[StrictStr] = Field(default_factory=list)
    southern_frontier_slice: ArcSlice | None = None
    southern_frontier_json: StrictStr | None = None
    southern_frontier_messages: list[StrictStr] = Field(default_factory=list)
    greywoods_shire_slice: ArcSlice | None = None
    greywoods_shire_json: StrictStr | None = None
    greywoods_shire_messages: list[StrictStr] = Field(default_factory=list)
    northeast_wilds_slice: ArcSlice | None = None
    northeast_wilds_json: StrictStr | None = None
    northeast_wilds_messages: list[StrictStr] = Field(default_factory=list)
    castle_intrigue_slice: ArcSlice | None = None
    castle_intrigue_json: StrictStr | None = None
    castle_intrigue_messages: list[StrictStr] = Field(default_factory=list)

    @field_validator("raven_shared_consumables", mode="before")
    @classmethod
    def _validate_consumables(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            raise ValueError("invalid_raven_shared_consumables")
        for key, qty in value.items():
            if type(key) is not str or not key:
                raise ValueError("invalid_consumable_key")
            _require_strict_int(qty, field_name="consumable_qty", minimum=0)
        return value


def _parse_legacy_arc_components(
    legacy: LegacyArcRecordFields,
) -> tuple[
    BordersArcSnapshot | None,
    LegacyArcSnapshot | None,
    RavenArcSnapshot | None,
    VasanArcSnapshot | None,
    SmokingBayArcSnapshot | None,
    OstrobardArcSnapshot | None,
    DragonMountainArcSnapshot | None,
    WesternWildsArcSnapshot | None,
    SouthernFrontierArcSnapshot | None,
    GreywoodsShireArcSnapshot | None,
    NortheastWildsArcSnapshot | None,
    CastleIntrigueArcSnapshot | None,
]:
    """Strictly parse and validate every populated inner arc JSON string."""
    legacy_ctx = {"allow_historical_sidecar": True}
    borders: BordersArcSnapshot | None = None
    if (legacy.borders_slice is None) != (legacy.borders_json is None):
        raise ValueError("borders_slice_and_json_must_both_be_present_or_absent")
    if legacy.borders_json is not None and legacy.borders_slice is not None:
        raw_borders = _strict_json_loads(legacy.borders_json)
        if not isinstance(raw_borders, dict):
            raise ValueError("borders_json_must_be_object")
        borders = BordersArcSnapshot.model_validate(
            {"slice": legacy.borders_slice, "state": raw_borders},
            context=legacy_ctx,
        )

    legacy_snap: LegacyArcSnapshot | None = None
    if legacy.legacy_json is not None:
        raw_legacy = _strict_json_loads(legacy.legacy_json)
        if not isinstance(raw_legacy, dict):
            raise ValueError("legacy_json_must_be_object")
        legacy_snap = LegacyArcSnapshot.model_validate({"payload": raw_legacy}, context=legacy_ctx)

    raven: RavenArcSnapshot | None = None
    if (legacy.raven_slice is None) != (legacy.raven_json is None):
        raise ValueError("raven_slice_and_json_must_both_be_present_or_absent")
    if legacy.raven_json is not None and legacy.raven_slice is not None:
        raw_raven = _strict_json_loads(legacy.raven_json)
        if not isinstance(raw_raven, dict):
            raise ValueError("raven_json_must_be_object")
        raven = RavenArcSnapshot.model_validate(
            {"slice": legacy.raven_slice, "payload": raw_raven},
            context=legacy_ctx,
        )

    vasan: VasanArcSnapshot | None = None
    if (legacy.vasan_slice is None) != (legacy.vasan_json is None):
        raise ValueError("vasan_slice_and_json_must_both_be_present_or_absent")
    if legacy.vasan_json is not None and legacy.vasan_slice is not None:
        raw_vasan = _strict_json_loads(legacy.vasan_json)
        if not isinstance(raw_vasan, dict):
            raise ValueError("vasan_json_must_be_object")
        vasan = VasanArcSnapshot.model_validate({"slice": legacy.vasan_slice, "payload": raw_vasan})

    smoking_bay: SmokingBayArcSnapshot | None = None
    if (legacy.smoking_bay_slice is None) != (legacy.smoking_bay_json is None):
        raise ValueError("smoking_bay_slice_and_json_must_both_be_present_or_absent")
    if legacy.smoking_bay_json is not None and legacy.smoking_bay_slice is not None:
        raw_sb = _strict_json_loads(legacy.smoking_bay_json)
        if not isinstance(raw_sb, dict):
            raise ValueError("smoking_bay_json_must_be_object")
        smoking_bay = SmokingBayArcSnapshot.model_validate({"slice": legacy.smoking_bay_slice, "state": raw_sb})

    ostrobard: OstrobardArcSnapshot | None = None
    if (legacy.ostrobard_slice is None) != (legacy.ostrobard_json is None):
        raise ValueError("ostrobard_slice_and_json_must_both_be_present_or_absent")
    if legacy.ostrobard_json is not None and legacy.ostrobard_slice is not None:
        raw_ost = _strict_json_loads(legacy.ostrobard_json)
        if not isinstance(raw_ost, dict):
            raise ValueError("ostrobard_json_must_be_object")
        ostrobard = OstrobardArcSnapshot.model_validate({"slice": legacy.ostrobard_slice, "state": raw_ost})

    dragon_mountain: DragonMountainArcSnapshot | None = None
    if (legacy.dragon_mountain_slice is None) != (legacy.dragon_mountain_json is None):
        raise ValueError("dragon_mountain_slice_and_json_must_both_be_present_or_absent")
    if legacy.dragon_mountain_json is not None and legacy.dragon_mountain_slice is not None:
        raw_dm = _strict_json_loads(legacy.dragon_mountain_json)
        if not isinstance(raw_dm, dict):
            raise ValueError("dragon_mountain_json_must_be_object")
        dragon_mountain = DragonMountainArcSnapshot.model_validate(
            {"slice": legacy.dragon_mountain_slice, "state": raw_dm}
        )

    western_wilds: WesternWildsArcSnapshot | None = None
    if (legacy.western_wilds_slice is None) != (legacy.western_wilds_json is None):
        raise ValueError("western_wilds_slice_and_json_must_both_be_present_or_absent")
    if legacy.western_wilds_json is not None and legacy.western_wilds_slice is not None:
        raw_ww = _strict_json_loads(legacy.western_wilds_json)
        if not isinstance(raw_ww, dict):
            raise ValueError("western_wilds_json_must_be_object")
        western_wilds = WesternWildsArcSnapshot.model_validate(
            {"slice": legacy.western_wilds_slice, "state": raw_ww}
        )

    southern_frontier: SouthernFrontierArcSnapshot | None = None
    if (legacy.southern_frontier_slice is None) != (legacy.southern_frontier_json is None):
        raise ValueError("southern_frontier_slice_and_json_must_both_be_present_or_absent")
    if legacy.southern_frontier_json is not None and legacy.southern_frontier_slice is not None:
        raw_sf = _strict_json_loads(legacy.southern_frontier_json)
        if not isinstance(raw_sf, dict):
            raise ValueError("southern_frontier_json_must_be_object")
        southern_frontier = SouthernFrontierArcSnapshot.model_validate(
            {"slice": legacy.southern_frontier_slice, "state": raw_sf}
        )

    greywoods_shire: GreywoodsShireArcSnapshot | None = None
    if (legacy.greywoods_shire_slice is None) != (legacy.greywoods_shire_json is None):
        raise ValueError("greywoods_shire_slice_and_json_must_both_be_present_or_absent")
    if legacy.greywoods_shire_json is not None and legacy.greywoods_shire_slice is not None:
        raw_gw = _strict_json_loads(legacy.greywoods_shire_json)
        if not isinstance(raw_gw, dict):
            raise ValueError("greywoods_shire_json_must_be_object")
        greywoods_shire = GreywoodsShireArcSnapshot.model_validate(
            {"slice": legacy.greywoods_shire_slice, "state": raw_gw}
        )

    northeast_wilds: NortheastWildsArcSnapshot | None = None
    if (legacy.northeast_wilds_slice is None) != (legacy.northeast_wilds_json is None):
        raise ValueError("northeast_wilds_slice_and_json_must_both_be_present_or_absent")
    if legacy.northeast_wilds_json is not None and legacy.northeast_wilds_slice is not None:
        raw_nw = _strict_json_loads(legacy.northeast_wilds_json)
        if not isinstance(raw_nw, dict):
            raise ValueError("northeast_wilds_json_must_be_object")
        northeast_wilds = NortheastWildsArcSnapshot.model_validate(
            {"slice": legacy.northeast_wilds_slice, "state": raw_nw}
        )

    castle_intrigue: CastleIntrigueArcSnapshot | None = None
    if (legacy.castle_intrigue_slice is None) != (legacy.castle_intrigue_json is None):
        raise ValueError("castle_intrigue_slice_and_json_must_both_be_present_or_absent")
    if legacy.castle_intrigue_json is not None and legacy.castle_intrigue_slice is not None:
        raw_ci = _strict_json_loads(legacy.castle_intrigue_json)
        if not isinstance(raw_ci, dict):
            raise ValueError("castle_intrigue_json_must_be_object")
        castle_intrigue = CastleIntrigueArcSnapshot.model_validate(
            {"slice": legacy.castle_intrigue_slice, "state": raw_ci}
        )

    return borders, legacy_snap, raven, vasan, smoking_bay, ostrobard, dragon_mountain, western_wilds, southern_frontier, greywoods_shire, northeast_wilds, castle_intrigue


class RegionalSnapshot(_Strict):
    """Authoritative, revision-bound regional arc snapshot owned by one `CampaignRecord`.

    `campaign_id` matches `CampaignRecord.id` (the campaign instance UUID, stored in
    `campaigns.id` and `campaign_regions.campaign_id`), and `revision` matches
    `CampaignRecord.revision`.
    """

    schema_version: Literal[1] = CURRENT_REGION_SCHEMA
    format: Literal["campaign-regional-snapshot"] = REGION_FORMAT
    campaign_id: StrictStr
    revision: Nat = 0
    active_arc: ActiveArc = "none"
    borders: BordersArcSnapshot | None = None
    legacy: LegacyArcSnapshot | None = None
    raven: RavenArcSnapshot | None = None
    vasan: VasanArcSnapshot | None = None
    smoking_bay: SmokingBayArcSnapshot | None = None
    ostrobard: OstrobardArcSnapshot | None = None
    dragon_mountain: DragonMountainArcSnapshot | None = None
    western_wilds: WesternWildsArcSnapshot | None = None
    southern_frontier: SouthernFrontierArcSnapshot | None = None
    greywoods_shire: GreywoodsShireArcSnapshot | None = None
    northeast_wilds: NortheastWildsArcSnapshot | None = None
    castle_intrigue: CastleIntrigueArcSnapshot | None = None
    raven_shared_consumables: dict[StrictStr, Nat] = Field(default_factory=dict)
    messages: RegionalMessages = Field(default_factory=RegionalMessages)
    provenance: RegionMigrationProvenance | None = None

    @field_validator("schema_version", mode="before")
    @classmethod
    def _validate_schema_version(cls, value: Any) -> int:
        version = _require_strict_int(value, field_name="region_schema_version")
        if version not in READABLE_REGION_SCHEMAS:
            raise ValueError(f"unsupported_region_schema_version:{version}")
        return version

    @field_validator("campaign_id")
    @classmethod
    def _validate_campaign_uuid(cls, value: str) -> str:
        if str(UUID(value)) != value:
            raise ValueError("invalid_region_campaign_id")
        return value

    @field_validator("revision", mode="before")
    @classmethod
    def _validate_revision(cls, value: Any) -> int:
        return _require_strict_int(value, field_name="region_revision", minimum=0)

    @field_validator("raven_shared_consumables", mode="before")
    @classmethod
    def _validate_consumables(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            raise ValueError("invalid_raven_shared_consumables")
        for key, qty in value.items():
            if type(key) is not str or not key:
                raise ValueError("invalid_consumable_key")
            _require_strict_int(qty, field_name="consumable_qty", minimum=0)
        return value

    @model_validator(mode="after")
    def _validate_active_arc(self) -> RegionalSnapshot:
        if self.active_arc != "none" and getattr(self, self.active_arc) is None:
            raise ValueError(f"active_arc_missing_state:{self.active_arc}")
        return self

    def has_progress(self) -> bool:
        """Return True when this snapshot carries any active arc, arc state, consumables, or messages."""
        return (
            self.active_arc != "none"
            or self.borders is not None
            or self.legacy is not None
            or self.raven is not None
            or self.vasan is not None
            or self.smoking_bay is not None
            or self.ostrobard is not None
            or self.dragon_mountain is not None
            or self.western_wilds is not None
            or self.southern_frontier is not None
            or self.greywoods_shire is not None
            or self.northeast_wilds is not None
            or self.castle_intrigue is not None
            or bool(self.raven_shared_consumables)
            or self.messages.has_any()
        )

    def with_revision(self, revision: int) -> RegionalSnapshot:
        """Return a validated deep copy aligned to `revision` while preserving all regional progress."""
        _require_strict_int(revision, field_name="region_revision", minimum=0)
        data = self.canonical_dump()
        data["revision"] = revision
        return RegionalSnapshot.model_validate(data)

    def rebind(
        self,
        *,
        campaign_id: str,
        revision: int,
        provenance: RegionMigrationProvenance | None = None,
    ) -> RegionalSnapshot:
        """Return a validated deep copy rebound to a new campaign owner (for manual-save branching)."""
        _require_strict_int(revision, field_name="region_revision", minimum=0)
        data = self.canonical_dump()
        data["campaign_id"] = campaign_id
        data["revision"] = revision
        if provenance is not None:
            data["provenance"] = provenance.model_dump(mode="json")
        return RegionalSnapshot.model_validate(data)

    def canonical_dump(self) -> dict[str, Any]:
        """Return a deterministic, JSON-safe dict (sets sorted, keys ordered)."""
        return _canonicalize(self.model_dump(mode="python"))

    def historical_digest_shapes(self) -> tuple[RegionDigestShape, ...]:
        """Return older canonical snapshot shapes eligible for verifying quiet saves & checkpoints.

        An older shape may only be accepted when every arc omitted by that shape is
        strictly empty (`active_arc` not set to it, arc snapshot `None`, and no messages).
        """
        shapes: list[RegionDigestShape] = []
        ci_empty = (
            self.active_arc != "castle_intrigue"
            and self.castle_intrigue is None
            and not self.messages.castle_intrigue
        )
        if ci_empty:
            shapes.append("v7")
            nw_empty = (
                self.active_arc != "northeast_wilds"
                and self.northeast_wilds is None
                and not self.messages.northeast_wilds
            )
            if nw_empty:
                shapes.append("v6")
                gw_empty = (
                    self.active_arc != "greywoods_shire"
                    and self.greywoods_shire is None
                    and not self.messages.greywoods_shire
                )
                if gw_empty:
                    shapes.append("v5")
                    sf_empty = (
                        self.active_arc != "southern_frontier"
                        and self.southern_frontier is None
                        and not self.messages.southern_frontier
                    )
                    if sf_empty:
                        shapes.append("v4")
                        ww_empty = (
                            self.active_arc != "western_wilds"
                            and self.western_wilds is None
                            and not self.messages.western_wilds
                        )
                        if ww_empty:
                            shapes.append("v3")
                            dm_empty = (
                                self.active_arc != "dragon_mountain"
                                and self.dragon_mountain is None
                                and not self.messages.dragon_mountain
                            )
                            if dm_empty:
                                shapes.append("v2")
                                ost_empty = (
                                    self.active_arc != "ostrobard"
                                    and self.ostrobard is None
                                    and not self.messages.ostrobard
                                )
                                if ost_empty:
                                    shapes.append("v1")
        return tuple(shapes)

    def canonical_dump_for_shape(self, shape: RegionDigestShape = "v8") -> dict[str, Any]:
        """Return a deterministic canonical dict in the requested historical or current shape."""
        data = self.canonical_dump()
        if shape == "v8":
            return data
        _drop_by_shape: dict[str, tuple[str, ...]] = {
            "v7": ("castle_intrigue",),
            "v6": ("northeast_wilds", "castle_intrigue"),
            "v5": ("greywoods_shire", "northeast_wilds", "castle_intrigue"),
            "v4": ("southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"),
            "v3": ("western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"),
            "v2": ("dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"),
            "v1": ("ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"),
        }
        to_drop = _drop_by_shape.get(shape)
        if to_drop is None:
            raise ValueError(f"unknown_region_digest_shape:{shape}")
        if (
            self.active_arc in to_drop
            or any(getattr(self, k) is not None or getattr(self.messages, k) for k in to_drop)
        ):
            raise ValueError(f"region_shape_{shape}_requires_empty_later_arcs")
        for k in to_drop:
            data.pop(k, None)
            data["messages"].pop(k, None)
        return data

    def canonical_json_for_shape(self, shape: RegionDigestShape = "v8") -> str:
        """Return deterministic canonical JSON in the requested historical or current shape."""
        return json.dumps(
            self.canonical_dump_for_shape(shape),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )

    def canonical_json(self) -> str:
        """Return deterministic canonical JSON suitable for storage and digest hashing."""
        return self.canonical_json_for_shape("v8")

    def to_stored_arc_dict(self) -> dict[str, Any]:
        """Convert back to the `campaign_arcs.StoredArcRecord` dictionary shape."""
        return {
            "active_arc": self.active_arc,
            "borders_slice": self.borders.slice if self.borders is not None else None,
            "borders_json": self.borders.to_legacy_json() if self.borders is not None else None,
            "borders_messages": list(self.messages.borders),
            "legacy_json": self.legacy.to_legacy_json() if self.legacy is not None else None,
            "legacy_messages": list(self.messages.legacy),
            "raven_slice": self.raven.slice if self.raven is not None else None,
            "raven_json": self.raven.to_legacy_json() if self.raven is not None else None,
            "raven_messages": list(self.messages.raven),
            "raven_shared_consumables": dict(sorted(self.raven_shared_consumables.items())),
            "vasan_slice": self.vasan.slice if self.vasan is not None else None,
            "vasan_json": self.vasan.to_legacy_json() if self.vasan is not None else None,
            "vasan_messages": list(self.messages.vasan),
            "smoking_bay_slice": self.smoking_bay.slice if self.smoking_bay is not None else None,
            "smoking_bay_json": self.smoking_bay.to_legacy_json() if self.smoking_bay is not None else None,
            "smoking_bay_messages": list(self.messages.smoking_bay),
            "ostrobard_slice": self.ostrobard.slice if self.ostrobard is not None else None,
            "ostrobard_json": self.ostrobard.to_legacy_json() if self.ostrobard is not None else None,
            "ostrobard_messages": list(self.messages.ostrobard),
            "dragon_mountain_slice": self.dragon_mountain.slice if self.dragon_mountain is not None else None,
            "dragon_mountain_json": self.dragon_mountain.to_legacy_json() if self.dragon_mountain is not None else None,
            "dragon_mountain_messages": list(self.messages.dragon_mountain),
            "western_wilds_slice": self.western_wilds.slice if self.western_wilds is not None else None,
            "western_wilds_json": self.western_wilds.to_legacy_json() if self.western_wilds is not None else None,
            "western_wilds_messages": list(self.messages.western_wilds),
            "southern_frontier_slice": self.southern_frontier.slice if self.southern_frontier is not None else None,
            "southern_frontier_json": self.southern_frontier.to_legacy_json() if self.southern_frontier is not None else None,
            "southern_frontier_messages": list(self.messages.southern_frontier),
            "greywoods_shire_slice": self.greywoods_shire.slice if self.greywoods_shire is not None else None,
            "greywoods_shire_json": self.greywoods_shire.to_legacy_json() if self.greywoods_shire is not None else None,
            "greywoods_shire_messages": list(self.messages.greywoods_shire),
            "northeast_wilds_slice": self.northeast_wilds.slice if self.northeast_wilds is not None else None,
            "northeast_wilds_json": self.northeast_wilds.to_legacy_json() if self.northeast_wilds is not None else None,
            "northeast_wilds_messages": list(self.messages.northeast_wilds),
            "castle_intrigue_slice": self.castle_intrigue.slice if self.castle_intrigue is not None else None,
            "castle_intrigue_json": self.castle_intrigue.to_legacy_json() if self.castle_intrigue is not None else None,
            "castle_intrigue_messages": list(self.messages.castle_intrigue),
        }

    def to_stored_arc_json(self) -> str:
        """Serialize to legacy `StoredArcRecord` JSON text for compatibility bridges."""
        return json.dumps(self.to_stored_arc_dict(), sort_keys=True, allow_nan=False)

    def to_baseline_v1_stored_arc_dict(self) -> dict[str, Any]:
        """Convert to a baseline `19d20985`-compatible 16-key `StoredArcRecord` dict iff lossless."""
        if self.active_arc == "ostrobard" or self.ostrobard is not None or self.messages.ostrobard:
            raise ValueError("ostrobard_cannot_downgrade_to_baseline_v1")
        if self.active_arc == "dragon_mountain" or self.dragon_mountain is not None or self.messages.dragon_mountain:
            raise ValueError("dragon_mountain_cannot_downgrade_to_baseline_v1")
        if self.active_arc == "western_wilds" or self.western_wilds is not None or self.messages.western_wilds:
            raise ValueError("western_wilds_cannot_downgrade_to_baseline_v1")
        if self.active_arc == "southern_frontier" or self.southern_frontier is not None or self.messages.southern_frontier:
            raise ValueError("southern_frontier_cannot_downgrade_to_baseline_v1")
        if self.active_arc == "greywoods_shire" or self.greywoods_shire is not None or self.messages.greywoods_shire:
            raise ValueError("greywoods_shire_cannot_downgrade_to_baseline_v1")
        if self.active_arc == "northeast_wilds" or self.northeast_wilds is not None or self.messages.northeast_wilds:
            raise ValueError("northeast_wilds_cannot_downgrade_to_baseline_v1")
        if self.active_arc == "castle_intrigue" or self.castle_intrigue is not None or self.messages.castle_intrigue:
            raise ValueError("castle_intrigue_cannot_downgrade_to_baseline_v1")
        out = {
            **self.to_stored_arc_dict(),
            "borders_json": self.borders.to_baseline_v1_json() if self.borders is not None else None,
        }
        for key in (
            "ostrobard_slice",
            "ostrobard_json",
            "ostrobard_messages",
            "dragon_mountain_slice",
            "dragon_mountain_json",
            "dragon_mountain_messages",
            "western_wilds_slice",
            "western_wilds_json",
            "western_wilds_messages",
            "southern_frontier_slice",
            "southern_frontier_json",
            "southern_frontier_messages",
            "greywoods_shire_slice",
            "greywoods_shire_json",
            "greywoods_shire_messages",
            "northeast_wilds_slice",
            "northeast_wilds_json",
            "northeast_wilds_messages",
            "castle_intrigue_slice",
            "castle_intrigue_json",
            "castle_intrigue_messages",
        ):
            out.pop(key, None)
        return out

    def to_baseline_v1_stored_arc_json(self) -> str:
        """Serialize to baseline `19d20985`-compatible `StoredArcRecord` JSON, refusing lossy downgrades."""
        return json.dumps(self.to_baseline_v1_stored_arc_dict(), sort_keys=True, allow_nan=False)

    @classmethod
    def from_stored_arc(
        cls,
        stored: Any,
        *,
        campaign_id: str,
        revision: int,
        provenance: RegionMigrationProvenance | None = None,
    ) -> RegionalSnapshot:
        """Convert and strictly validate a legacy `StoredArcRecord` (or dict) into a `RegionalSnapshot`."""
        legacy = validate_stored_arc_payload(stored)
        borders, legacy_snap, raven, vasan, smoking_bay, ostrobard, dragon_mountain, western_wilds, southern_frontier, greywoods_shire, northeast_wilds, castle_intrigue = (
            _parse_legacy_arc_components(legacy)
        )
        return cls(
            campaign_id=campaign_id,
            revision=revision,
            active_arc=legacy.active_arc,
            borders=borders,
            legacy=legacy_snap,
            raven=raven,
            vasan=vasan,
            smoking_bay=smoking_bay,
            ostrobard=ostrobard,
            dragon_mountain=dragon_mountain,
            western_wilds=western_wilds,
            southern_frontier=southern_frontier,
            greywoods_shire=greywoods_shire,
            northeast_wilds=northeast_wilds,
            castle_intrigue=castle_intrigue,
            raven_shared_consumables=dict(legacy.raven_shared_consumables),
            messages=RegionalMessages(
                borders=list(legacy.borders_messages),
                legacy=list(legacy.legacy_messages),
                raven=list(legacy.raven_messages),
                vasan=list(legacy.vasan_messages),
                smoking_bay=list(legacy.smoking_bay_messages),
                ostrobard=list(legacy.ostrobard_messages),
                dragon_mountain=list(legacy.dragon_mountain_messages),
                western_wilds=list(legacy.western_wilds_messages),
                southern_frontier=list(legacy.southern_frontier_messages),
                greywoods_shire=list(legacy.greywoods_shire_messages),
                northeast_wilds=list(legacy.northeast_wilds_messages),
                castle_intrigue=list(legacy.castle_intrigue_messages),
            ),
            provenance=provenance,
        )

    @classmethod
    def from_stored_arc_json(
        cls,
        raw_json: str,
        *,
        campaign_id: str,
        revision: int,
        provenance: RegionMigrationProvenance | None = None,
    ) -> RegionalSnapshot:
        """Parse and strictly validate raw legacy `arc_states.payload` JSON into a `RegionalSnapshot`."""
        data = _strict_json_loads(raw_json)
        if not isinstance(data, dict):
            raise ValueError("stored_arc_json_must_be_object")
        if frozenset(data.keys()) not in _STORED_ARC_HISTORICAL_KEY_SETS:
            raise ValueError("stored_arc_missing_or_unknown_fields")
        return cls.from_stored_arc(data, campaign_id=campaign_id, revision=revision, provenance=provenance)


def validate_stored_arc_payload(data: Any) -> LegacyArcRecordFields:
    """Strictly validate a legacy `StoredArcRecord` object or dict AND every populated inner arc JSON."""
    if isinstance(data, LegacyArcRecordFields):
        raw_dict = data.model_dump(mode="json")
    elif hasattr(data, "model_dump") and callable(data.model_dump):
        raw_dict = data.model_dump(mode="json")
    elif isinstance(data, dict):
        raw_dict = data
    else:
        raise ValueError("stored_arc_must_be_mapping_or_model")
    legacy = LegacyArcRecordFields.model_validate(raw_dict)
    borders, legacy_snap, raven, vasan, smoking_bay, ostrobard, dragon_mountain, western_wilds, southern_frontier, greywoods_shire, northeast_wilds, castle_intrigue = (
        _parse_legacy_arc_components(legacy)
    )
    by_arc = {
        "borders": borders,
        "legacy": legacy_snap,
        "raven": raven,
        "vasan": vasan,
        "smoking_bay": smoking_bay,
        "ostrobard": ostrobard,
        "dragon_mountain": dragon_mountain,
        "western_wilds": western_wilds,
        "southern_frontier": southern_frontier,
        "greywoods_shire": greywoods_shire,
        "northeast_wilds": northeast_wilds,
        "castle_intrigue": castle_intrigue,
    }
    if legacy.active_arc != "none" and by_arc[legacy.active_arc] is None:
        raise ValueError(f"active_arc_missing_state:{legacy.active_arc}")
    return legacy


def validate_regional_snapshot(snapshot: RegionalSnapshot) -> RegionalSnapshot:
    """Revalidate a `RegionalSnapshot` completely (including `model_copy`/`model_construct` inputs)."""
    if not isinstance(snapshot, RegionalSnapshot):
        raise TypeError("region must be a RegionalSnapshot")
    data = snapshot.canonical_dump()
    if type(data.get("schema_version")) is not int or data["schema_version"] != CURRENT_REGION_SCHEMA:
        raise ValueError("Unsupported regional snapshot version")
    if type(data.get("revision")) is not int or data["revision"] < 0:
        raise ValueError("Invalid regional snapshot revision")
    if data.get("format") != REGION_FORMAT:
        raise ValueError("Unsupported regional snapshot format")
    return decode_regional_snapshot_json(snapshot.canonical_json())


def decode_regional_snapshot_json(raw: str) -> RegionalSnapshot:
    """Strictly decode a stored `campaign_regions.payload` JSON string without filling missing keys."""
    data = _strict_json_loads(raw)
    return decode_regional_snapshot_dict(data)


def decode_regional_snapshot_dict(data: Any) -> RegionalSnapshot:
    """Strictly decode an already-parsed regional snapshot dict without filling missing keys."""
    if not isinstance(data, dict):
        raise ValueError("Expected a regional snapshot object")
    if frozenset(data.keys()) not in (
        _REQUIRED_SNAPSHOT_KEYS_V1,
        _REQUIRED_SNAPSHOT_KEYS_V2,
        _REQUIRED_SNAPSHOT_KEYS_V3,
        _REQUIRED_SNAPSHOT_KEYS_V4,
        _REQUIRED_SNAPSHOT_KEYS_V5,
        _REQUIRED_SNAPSHOT_KEYS_V6,
        _REQUIRED_SNAPSHOT_KEYS_V7,
        _REQUIRED_SNAPSHOT_KEYS_V8,
    ):
        raise ValueError("Regional snapshot payload has missing or unknown top-level fields")
    if type(data["schema_version"]) is not int or data["schema_version"] not in READABLE_REGION_SCHEMAS:
        raise ValueError("Unsupported regional snapshot version")
    if data["format"] != REGION_FORMAT:
        raise ValueError("Unsupported regional snapshot format")
    if type(data["revision"]) is not int or data["revision"] < 0:
        raise ValueError("Invalid regional snapshot revision")
    parsed = RegionalSnapshot.model_validate(data, context={"allow_historical_sidecar": False})
    _validate_persisted_tree(data, parsed, context="regional_snapshot", allow_historical_sidecar=False)
    return parsed


def read_legacy_arc_sidecar_raw(root: Path, owner_id: str) -> tuple[str | None, str | None]:
    """Read one legacy `campaign_arcs.sqlite3` row strictly read-only (`?mode=ro`).

    Part of R6 Task P3 (`docs/restructuring/save-compatibility.md` Section 4.3):
    - Absent `campaign_arcs.sqlite3` -> `(None, None)`.
    - Present valid DB with valid `arc_states` table and no row for `owner_id` -> `(None, None)`.
    - Corrupt / truncated / non-SQLite DB, unsupported `user_version`, missing or damaged
      `arc_states` table, or non-string payload -> fail closed with `RecordUnavailable`
      without modifying a single byte on disk.
    """
    sidecar_path = Path(root) / LEGACY_ARC_SIDECAR_FILENAME
    if not sidecar_path.exists():
        return None, None
    if not sidecar_path.is_file():
        raise RecordUnavailable(
            f"{sidecar_path.name}: legacy regional database path is unavailable; records were preserved."
        )
    uri = f"{sidecar_path.resolve().as_uri()}?mode=ro"
    try:
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.row_factory = sqlite3.Row
            db_version = db.execute("PRAGMA user_version").fetchone()[0]
            if type(db_version) is not int or db_version != LEGACY_ARC_SIDECAR_DB_VERSION:
                raise RecordUnavailable(
                    f"{sidecar_path.name}: unsupported legacy regional database version; records were preserved."
                )
            table_row = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='arc_states'"
            ).fetchone()
            if table_row is None:
                raise RecordUnavailable(
                    f"{sidecar_path.name}: legacy regional database is missing arc_states table; records were preserved."
                )
            columns = {
                col["name"]: (str(col["type"]).upper(), int(col["notnull"]), int(col["pk"]))
                for col in db.execute("PRAGMA table_info(arc_states)").fetchall()
            }
            if (
                set(columns.keys()) != {"owner_id", "payload"}
                or columns["owner_id"][0] != "TEXT"
                or columns["owner_id"][2] != 1
                or columns["payload"][0] != "TEXT"
            ):
                raise RecordUnavailable(
                    f"{sidecar_path.name}: legacy regional database schema is damaged or incompatible; records were preserved."
                )
            row = db.execute(
                "SELECT payload FROM arc_states WHERE owner_id=?",
                (owner_id,),
            ).fetchone()
    except RecordUnavailable:
        raise
    except sqlite3.DatabaseError as exc:
        raise RecordUnavailable(
            f"{sidecar_path.name}: legacy regional database is damaged or unavailable; records were preserved."
        ) from exc
    if row is None:
        return None, None
    raw_payload = row["payload"]
    if not isinstance(raw_payload, str):
        raise RecordUnavailable(
            f"{sidecar_path.name}: legacy regional payload is damaged or non-text; records were preserved."
        )
    sha256 = hashlib.sha256(sidecar_path.read_bytes()).hexdigest()
    return raw_payload, sha256


def read_legacy_arc_sidecar_snapshot(
    root: Path,
    owner_id: str,
    *,
    campaign_id: str,
    revision: int,
    source: Literal["legacy_arc_sidecar", "manual_save_branch"] = "legacy_arc_sidecar",
) -> RegionalSnapshot | None:
    """Strictly parse and validate one legacy `campaign_arcs.sqlite3` row into a `RegionalSnapshot`.

    Never creates, modifies, or deletes `campaign_arcs.sqlite3`. Raises `RecordUnavailable`
    on corrupt DB, missing `arc_states` table, invalid JSON, extra/unknown fields,
    malformed inner arc JSON, unsupported future schema versions, or slice/arc mismatches.
    """
    raw, sha256 = read_legacy_arc_sidecar_raw(root, owner_id)
    if raw is None:
        return None
    try:
        provenance = RegionMigrationProvenance(
            source=source,
            source_owner_id=owner_id,
            source_file=LEGACY_ARC_SIDECAR_FILENAME,
            source_sha256=sha256,
            imported_at_revision=revision,
        )
        return RegionalSnapshot.from_stored_arc_json(
            raw,
            campaign_id=campaign_id,
            revision=revision,
            provenance=provenance,
        )
    except (ValueError, TypeError, UnicodeError, ValidationError) as exc:
        raise RecordUnavailable(
            f"{LEGACY_ARC_SIDECAR_FILENAME}: legacy regional record is damaged or incompatible; records were preserved."
        ) from exc


_RAVEN_CLOCK_STATUS_TO_K3: dict[str, str] = {
    "dormant": "dormant",
    "ticking": "active",
    "escalated": "expired",
    "defused": "resolved",
}

_K3_TO_RAVEN_CLOCK_STATUS: dict[str, str] = {v: k for k, v in _RAVEN_CLOCK_STATUS_TO_K3.items()}


def active_regional_location(region: RegionalSnapshot | None) -> str | None:
    """Return the active regional location id for `region`, or None when at Castle Blackmarsh."""
    if region is None or region.active_arc == "none":
        return None
    arc = region.active_arc
    if arc == "borders" and region.borders is not None:
        return region.borders.state.location
    if arc == "legacy" and region.legacy is not None:
        return region.legacy.payload.legacy_state.location
    if arc == "raven" and region.raven is not None:
        return region.raven.payload.raven_state.location
    if arc == "vasan" and region.vasan is not None:
        return region.vasan.payload.vasan_state.location
    if arc == "smoking_bay" and region.smoking_bay is not None:
        return region.smoking_bay.state.location_id
    if arc == "ostrobard" and region.ostrobard is not None:
        return region.ostrobard.state.location_id
    if arc == "dragon_mountain" and region.dragon_mountain is not None:
        return region.dragon_mountain.state.location_id
    if arc == "western_wilds" and region.western_wilds is not None:
        return region.western_wilds.state.location_id
    if arc == "southern_frontier" and region.southern_frontier is not None:
        return region.southern_frontier.state.location_id
    if arc == "greywoods_shire" and region.greywoods_shire is not None:
        return region.greywoods_shire.state.location_id
    if arc == "northeast_wilds" and region.northeast_wilds is not None:
        return region.northeast_wilds.state.location_id
    if arc == "castle_intrigue" and region.castle_intrigue is not None:
        return region.castle_intrigue.state.location_id
    return None


def _sync_local_clocks_and_supplies(
    state: State,
    target_travel: dict[str, Any],
    clock_keys: Iterable[str],
) -> None:
    """Mirror owning campaign K3 clocks (for `clock_keys`) and supplies into a regional K3 dict."""
    if state.k3_travel is None:
        return
    owner_travel = _canonicalize(state.k3_travel.model_dump(mode="python"))
    target_travel["supplies"] = owner_travel["supplies"]
    target_clocks = target_travel.setdefault("clocks", {})
    owner_clocks = owner_travel.get("clocks", {})
    for key in clock_keys:
        if key in owner_clocks:
            target_clocks[key] = owner_clocks[key]


def _max_party_spell_rounds(state: State, spell_id: str) -> int:
    best = 0
    for unit in state.party.units.values():
        if unit.dead:
            continue
        for eff in unit.status_sources:
            if eff.get("spell") == spell_id:
                best = max(best, int(eff.get("rounds", 0)))
    return best


def sync_active_region_from_state(state: State, region: RegionalSnapshot) -> RegionalSnapshot:
    """Synchronize the active regional arc snapshot from an updated campaign `State`.

    Used when an approved in-region field service (mundane light, exploration healing,
    or a region-compatible party/camp utility spell) advances `elapsed_rounds`, spends
    `currency_gp`, updates `k3_travel` clocks/supplies, or changes hero vitality.
    """
    data = region.canonical_dump()
    data["revision"] = state.revision
    arc = region.active_arc
    if arc == "none":
        return validate_regional_snapshot(RegionalSnapshot.model_validate(data))

    owner_k1 = (
        _canonicalize(state.k1_factions.model_dump(mode="python"))
        if state.k1_factions is not None
        else None
    )
    owner_k3 = (
        _canonicalize(state.k3_travel.model_dump(mode="python"))
        if state.k3_travel is not None
        else None
    )

    if arc == "borders" and isinstance(data.get("borders"), dict):
        bstate = data["borders"]["state"]
        bstate["elapsed_rounds"] = state.elapsed_rounds
        bstate["party_gp"] = state.party.currency_gp
        if owner_k1 is not None:
            bstate["k1_factions"] = owner_k1
        if owner_k3 is not None:
            bstate["k3_travel"] = owner_k3
    elif arc == "legacy" and isinstance(data.get("legacy"), dict):
        payload = data["legacy"]["payload"]
        lstate = payload["legacy_state"]
        lstate["clock_rounds"] = state.elapsed_rounds
        lstate["gold_gp"] = state.party.currency_gp
        for hero in lstate.get("heroes", []):
            unit = state.party.units.get(hero.get("id"))
            if unit is not None:
                hero["hp"] = unit.hp
                hero["hp_max"] = unit.hp_max
                hero["hp_max_reduction"] = unit.hp_max_reduction
                hero["dead"] = unit.dead
        if owner_k1 is not None:
            payload["k1_factions"] = owner_k1
        if owner_k3 is not None:
            payload["k3_travel"] = owner_k3
    elif arc == "raven" and isinstance(data.get("raven"), dict):
        rstate = data["raven"]["payload"]["raven_state"]
        rstate["clock_rounds"] = state.elapsed_rounds
        rstate["gold_gp"] = state.party.currency_gp
        for hero in rstate.get("heroes", []):
            unit = state.party.units.get(hero.get("id"))
            if unit is not None:
                hero["hp"] = unit.hp
                hero["hp_max"] = unit.hp_max
        if state.k3_travel is not None and "clock.bmr.hydra_drive" in state.k3_travel.clocks:
            hydra_status = state.k3_travel.clocks["clock.bmr.hydra_drive"].status
            mapped = _K3_TO_RAVEN_CLOCK_STATUS.get(hydra_status)
            if mapped is not None:
                rstate["hydra_drive_clock_status"] = mapped
    elif arc == "vasan" and isinstance(data.get("vasan"), dict):
        payload = data["vasan"]["payload"]
        vstate = payload["vasan_state"]
        vstate["elapsed_rounds"] = state.elapsed_rounds
        vstate["party_gp"] = state.party.currency_gp
        _sync_local_clocks_and_supplies(state, vstate["k3_travel"], VASAN_K3_CLOCKS)
        daretop = (
            state.k3_travel.clocks.get("clock.bm.2704.daretop_succession")
            if state.k3_travel is not None
            else None
        )
        if daretop is not None and daretop.status == "expired":
            if vstate.get("kalfvald_alive") and not vstate.get("kalfvald_stabilized"):
                vstate["kalfvald_alive"] = False
                vstate["hamdir_loyal_to_ragnar"] = False
                if vstate.get("grain_pledge") == "undecided":
                    vstate["grain_pledge"] = "neutral"
                facts = list(vstate.get("facts") or [])
                if "fact.bmv.kalfvald_passed" not in facts:
                    facts.append("fact.bmv.kalfvald_passed")
                    vstate["facts"] = sorted(facts)
        # The Schema 13 envelope carries both ledgers twice (outer payload and nested
        # `vasan_state`) and `VasanArcSnapshot` rejects any difference between the copies.
        payload["k1_factions"] = deepcopy(vstate["k1_factions"])
        payload["k3_travel"] = deepcopy(vstate["k3_travel"])
    elif arc == "smoking_bay" and isinstance(data.get("smoking_bay"), dict):
        sbstate = data["smoking_bay"]["state"]
        sbstate["elapsed_rounds"] = state.elapsed_rounds
        sbstate["party_gp"] = state.party.currency_gp
        _sync_local_clocks_and_supplies(state, sbstate["k3"], SMOKING_BAY_K3_CLOCKS)
        for spell_id, field_name in (
            ("water_breathing", "water_breathing_until_round"),
            ("water_walk", "water_walk_until_round"),
            ("freedom_of_movement", "freedom_of_movement_until_round"),
        ):
            rem = _max_party_spell_rounds(state, spell_id)
            if rem > 0:
                sbstate[field_name] = max(int(sbstate.get(field_name, 0)), state.elapsed_rounds + rem)
    elif arc == "ostrobard" and isinstance(data.get("ostrobard"), dict):
        ostate = data["ostrobard"]["state"]
        ostate["elapsed_rounds"] = state.elapsed_rounds
        ostate["party_gp"] = state.party.currency_gp
        _sync_local_clocks_and_supplies(state, ostate["k3"], OSTROBARD_K3_CLOCKS)
    elif arc == "dragon_mountain" and isinstance(data.get("dragon_mountain"), dict):
        dmstate = data["dragon_mountain"]["state"]
        dmstate["elapsed_rounds"] = state.elapsed_rounds
        dmstate["party_gp"] = state.party.currency_gp
        _sync_local_clocks_and_supplies(state, dmstate["k3_travel"], DRAGON_MOUNTAIN_K3_CLOCKS)
    elif arc == "western_wilds" and isinstance(data.get("western_wilds"), dict):
        wwstate = data["western_wilds"]["state"]
        wwstate["elapsed_rounds"] = state.elapsed_rounds
        wwstate["party_gp"] = state.party.currency_gp
        _sync_local_clocks_and_supplies(state, wwstate["k3_travel"], WESTERN_WILDS_K3_CLOCKS)
    elif arc == "southern_frontier" and isinstance(data.get("southern_frontier"), dict):
        sfstate = data["southern_frontier"]["state"]
        sfstate["elapsed_rounds"] = state.elapsed_rounds
        sfstate["party_gp"] = state.party.currency_gp
        _sync_local_clocks_and_supplies(state, sfstate["k3_travel"], SOUTHERN_FRONTIER_K3_CLOCKS)
    elif arc == "greywoods_shire" and isinstance(data.get("greywoods_shire"), dict):
        gwstate = data["greywoods_shire"]["state"]
        gwstate["elapsed_rounds"] = state.elapsed_rounds
        gwstate["party_gp"] = state.party.currency_gp
        _sync_local_clocks_and_supplies(state, gwstate["k3_travel"], GREYWOODS_SHIRE_K3_CLOCKS)
    elif arc == "northeast_wilds" and isinstance(data.get("northeast_wilds"), dict):
        nwstate = data["northeast_wilds"]["state"]
        nwstate["elapsed_rounds"] = state.elapsed_rounds
        nwstate["party_gp"] = state.party.currency_gp
        _sync_local_clocks_and_supplies(state, nwstate["k3_travel"], NORTHEAST_WILDS_K3_CLOCKS)
    elif arc == "castle_intrigue" and isinstance(data.get("castle_intrigue"), dict):
        cistate = data["castle_intrigue"]["state"]
        cistate["elapsed_rounds"] = state.elapsed_rounds
        cistate["party_gp"] = state.party.currency_gp
        _sync_local_clocks_and_supplies(state, cistate["k3_travel"], CASTLE_INTRIGUE_K3_CLOCKS)

    synced = validate_regional_snapshot(RegionalSnapshot.model_validate(data))
    validate_shared_ledgers(state, synced)
    return synced


def _require_campaign_ledgers(
    factions: FactionLedgerState | None,
    travel: TravelLedgerState | None,
    *,
    require_ostrobard: bool = False,
    require_dragon_mountain: bool = False,
    require_western_wilds: bool = False,
    require_southern_frontier: bool = False,
    require_greywoods_shire: bool = False,
    require_northeast_wilds: bool = False,
    require_castle_intrigue: bool = False,
) -> None:
    """Check the complete registries seeded together by _ensure_k1_k3_initialized."""
    if factions is None or travel is None:
        raise ValueError("missing_campaign_ledgers")
    req_factions = dict(BLACKMARSH_FACTIONS)
    req_knowledge = dict(BLACKMARSH_BASELINE_KNOWLEDGE)
    req_clocks = dict(BLACKMARSH_BASELINE_CLOCKS)
    req_forces = dict(BLACKMARSH_BASELINE_LARGE_FORCES)
    if require_ostrobard:
        req_knowledge.update(BLACKMARSH_OSTROBARD_KNOWLEDGE)
        req_clocks.update(BLACKMARSH_OSTROBARD_CLOCKS)
    if require_dragon_mountain:
        req_knowledge.update(BLACKMARSH_DRAGON_MOUNTAIN_KNOWLEDGE)
        req_clocks.update(BLACKMARSH_DRAGON_MOUNTAIN_CLOCKS)
    if require_western_wilds:
        req_factions.update(BLACKMARSH_WESTERN_WILDS_FACTIONS)
        req_knowledge.update(BLACKMARSH_WESTERN_WILDS_KNOWLEDGE)
        req_clocks.update(BLACKMARSH_WESTERN_WILDS_CLOCKS)
        req_forces.update(BLACKMARSH_WESTERN_WILDS_LARGE_FORCES)
    if require_southern_frontier:
        req_knowledge.update(BLACKMARSH_SOUTHERN_FRONTIER_KNOWLEDGE)
        req_clocks.update(BLACKMARSH_SOUTHERN_FRONTIER_CLOCKS)
        req_forces.update(BLACKMARSH_SOUTHERN_FRONTIER_LARGE_FORCES)
    if require_greywoods_shire:
        req_factions.update(BLACKMARSH_GREYWOODS_SHIRE_FACTIONS)
        req_knowledge.update(BLACKMARSH_GREYWOODS_SHIRE_KNOWLEDGE)
        req_clocks.update(BLACKMARSH_GREYWOODS_SHIRE_CLOCKS)
        req_forces.update(BLACKMARSH_GREYWOODS_SHIRE_LARGE_FORCES)
    if require_northeast_wilds:
        req_knowledge.update(BLACKMARSH_NORTHEAST_WILDS_KNOWLEDGE)
        req_clocks.update(BLACKMARSH_NORTHEAST_WILDS_CLOCKS)
        req_forces.update(BLACKMARSH_NORTHEAST_WILDS_LARGE_FORCES)
    if require_castle_intrigue:
        req_factions.update(BLACKMARSH_CASTLE_INTRIGUE_FACTIONS)
        req_knowledge.update(BLACKMARSH_CASTLE_INTRIGUE_KNOWLEDGE)
        req_clocks.update(BLACKMARSH_CASTLE_INTRIGUE_CLOCKS)
        req_forces.update(BLACKMARSH_CASTLE_INTRIGUE_LARGE_FORCES)
    validate_faction_ledger(
        factions,
        factions=BLACKMARSH_ALL_FACTIONS,
        declarations=BLACKMARSH_ALL_KNOWLEDGE,
        required_factions=req_factions,
        required_knowledge=req_knowledge,
    )
    _validate_borders_k1_knowledge_groups(factions)
    validate_travel_ledger(
        travel,
        clock_specs=BLACKMARSH_ALL_CLOCKS,
        signal_specs=BLACKMARSH_BORDERS_SIGNALS,
        force_specs=BLACKMARSH_ALL_LARGE_FORCES,
        required_clocks=req_clocks,
        required_signals=BLACKMARSH_BORDERS_SIGNALS,
        required_forces=req_forces,
    )
    _validate_campaign_k3_group_completeness(travel)


def validate_owner_region_ledger_completeness(
    record: CampaignRecord,
    region: RegionalSnapshot,
) -> None:
    validate_shared_ledgers(record.snapshot.state, region)


def _validate_shared_copy(
    state: State,
    arc: BordersSlice1State | Slice2State | LegacyArcPayload,
    *,
    active: bool,
) -> None:
    """Borders and Legacy copy both ledgers in full at each regional commit."""
    _require_campaign_ledgers(arc.k1_factions, arc.k3_travel)
    if active:
        if state.k1_factions != arc.k1_factions:
            raise ValueError("active_region_k1_drift")
        if state.k3_travel != arc.k3_travel:
            raise ValueError("active_region_k3_drift")
        return

    # A parked arc can lag travel and newly acquired knowledge. Re-entry copies
    # the owner over it, so the owner must still carry previously witnessed facts.
    assert arc.k1_factions is not None
    for key, parked in arc.k1_factions.knowledge.items():
        if parked.status != "witnessed":
            continue
        current = state.k1_factions.knowledge[key]
        if (
            current.status != "witnessed"
            or current.recorded_round < parked.recorded_round
            or (parked.evidence_note and not current.evidence_note)
        ):
            raise ValueError(f"parked_witness_lost:{key}")


def validate_shared_ledgers(state: State, region: RegionalSnapshot) -> None:
    """Check a decoded campaign pair before reads, explicit writes or live synchronization.

    Every campaign arc is entered through _ensure_k1_k3_initialized. The presence
    of the arc, even when parked, establishes that those registries were seeded.
    Standalone arc decoders have no owner and keep their local, sparse contracts.
    """
    if not any(
        (
            region.borders,
            region.legacy,
            region.raven,
            region.vasan,
            region.smoking_bay,
            region.ostrobard,
            region.dragon_mountain,
            region.western_wilds,
            region.southern_frontier,
            region.greywoods_shire,
            region.northeast_wilds,
            region.castle_intrigue,
        )
    ):
        return
    _require_campaign_ledgers(
        state.k1_factions,
        state.k3_travel,
        require_ostrobard=(region.ostrobard is not None),
        require_dragon_mountain=(region.dragon_mountain is not None),
        require_western_wilds=(region.western_wilds is not None),
        require_southern_frontier=(region.southern_frontier is not None),
        require_greywoods_shire=(region.greywoods_shire is not None),
        require_northeast_wilds=(region.northeast_wilds is not None),
        require_castle_intrigue=(region.castle_intrigue is not None),
    )

    def check_counters(name: ArcName, elapsed: int, gold: int) -> None:
        if elapsed > state.elapsed_rounds:
            raise ValueError(f"{name}_elapsed_ahead_of_campaign")
        if region.active_arc == name:
            if elapsed != state.elapsed_rounds:
                raise ValueError(f"{name}_elapsed_rounds_drift")
            if gold != state.party.currency_gp:
                raise ValueError(f"{name}_party_gp_drift")

    if region.borders is not None:
        borders = region.borders.state
        check_counters("borders", borders.elapsed_rounds, borders.party_gp)
        _validate_shared_copy(state, borders, active=region.active_arc == "borders")
    if region.legacy is not None:
        legacy = region.legacy.payload.legacy_state
        check_counters("legacy", legacy.clock_rounds, legacy.gold_gp)
        _validate_shared_copy(state, region.legacy.payload, active=region.active_arc == "legacy")

    # The other arcs synchronize only their own clocks. Their local ledgers
    # must not be required to contain another arc's entries.
    if region.smoking_bay is not None:
        bay = region.smoking_bay.state
        check_counters("smoking_bay", bay.elapsed_rounds, bay.party_gp)
        if region.active_arc == "smoking_bay":
            _check_local_clocks(state, bay.k3, SMOKING_BAY_K3_CLOCKS)
    if region.ostrobard is not None:
        ost = region.ostrobard.state
        check_counters("ostrobard", ost.elapsed_rounds, ost.party_gp)
        if region.active_arc == "ostrobard":
            _check_local_clocks(state, ost.k3, OSTROBARD_K3_CLOCKS)
    if region.dragon_mountain is not None:
        dm = region.dragon_mountain.state
        check_counters("dragon_mountain", dm.elapsed_rounds, dm.party_gp)
        if region.active_arc == "dragon_mountain":
            _check_local_clocks(state, dm.k3_travel, DRAGON_MOUNTAIN_K3_CLOCKS)
    if region.western_wilds is not None:
        ww = region.western_wilds.state
        check_counters("western_wilds", ww.elapsed_rounds, ww.party_gp)
        if region.active_arc == "western_wilds":
            _check_local_clocks(state, ww.k3_travel, WESTERN_WILDS_K3_CLOCKS)
    if region.southern_frontier is not None:
        sf = region.southern_frontier.state
        check_counters("southern_frontier", sf.elapsed_rounds, sf.party_gp)
        if region.active_arc == "southern_frontier":
            _check_local_clocks(state, sf.k3_travel, SOUTHERN_FRONTIER_K3_CLOCKS)
    if region.greywoods_shire is not None:
        gw = region.greywoods_shire.state
        check_counters("greywoods_shire", gw.elapsed_rounds, gw.party_gp)
        if region.active_arc == "greywoods_shire":
            _check_local_clocks(state, gw.k3_travel, GREYWOODS_SHIRE_K3_CLOCKS)
    if region.northeast_wilds is not None:
        nw = region.northeast_wilds.state
        check_counters("northeast_wilds", nw.elapsed_rounds, nw.party_gp)
        if region.active_arc == "northeast_wilds":
            _check_local_clocks(state, nw.k3_travel, NORTHEAST_WILDS_K3_CLOCKS)
    if region.castle_intrigue is not None:
        ci = region.castle_intrigue.state
        check_counters("castle_intrigue", ci.elapsed_rounds, ci.party_gp)
        if region.active_arc == "castle_intrigue":
            _check_local_clocks(state, ci.k3_travel, CASTLE_INTRIGUE_K3_CLOCKS)
    if region.vasan is not None:
        vasan = region.vasan.payload.vasan_state
        check_counters("vasan", vasan.elapsed_rounds, vasan.party_gp)
        if region.active_arc == "vasan":
            _check_local_clocks(state, vasan.k3_travel, VASAN_K3_CLOCKS)
    if region.raven is not None:
        raven = region.raven.payload.raven_state
        check_counters("raven", raven.clock_rounds, raven.gold_gp)
        if region.active_arc == "raven":
            hydra = state.k3_travel.clocks["clock.bmr.hydra_drive"]
            if hydra.status != _RAVEN_CLOCK_STATUS_TO_K3[raven.hydra_drive_clock_status]:
                raise ValueError("raven_hydra_clock_drift")


def _check_local_clocks(state: State, travel: TravelLedgerState, keys: Iterable[str]) -> None:
    for key in keys:
        local = travel.clocks.get(key)
        owner = state.k3_travel.clocks[key]
        if local is None or local.status != owner.status or local.elapsed_rounds != owner.elapsed_rounds:
            raise ValueError(f"regional_clock_drift:{key}")


def validate_legacy_sidecar_consistency(
    record: CampaignRecord,
    region: RegionalSnapshot,
) -> None:
    """Fail closed if a legacy sidecar snapshot disagrees with its owning `CampaignRecord`.

    Detects pre-P2 split-store crashes where `campaigns.sqlite3` committed elapsed rounds,
    gold, or K3 travel/clock/signal changes while `campaign_arcs.sqlite3` failed to write,
    or where a sidecar contradicts the campaign owner/revision/state. Never guesses or repairs.
    """
    try:
        validated = validate_regional_snapshot(region)
    except (TypeError, ValueError, ValidationError) as exc:
        raise RecordUnavailable(
            f"{LEGACY_ARC_SIDECAR_FILENAME}: legacy regional record is damaged or incompatible; records were preserved."
        ) from exc

    def _mismatch(reason: str) -> RecordUnavailable:
        return RecordUnavailable(
            f"{LEGACY_ARC_SIDECAR_FILENAME}: legacy regional sidecar disagrees with campaign record "
            f"({reason}); records were preserved."
        )

    if validated.campaign_id != record.id:
        raise _mismatch("campaign_id_mismatch")
    if validated.revision != record.revision:
        raise _mismatch("revision_mismatch")
    try:
        validate_owner_region_ledger_completeness(record, validated)
    except ValueError as exc:
        raise _mismatch(str(exc)) from exc


# Public alias for clarity across P1/P2/P3 consumers.
CampaignRegionRecord = RegionalSnapshot
