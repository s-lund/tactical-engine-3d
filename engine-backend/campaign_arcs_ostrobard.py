"""Campaign integration adapter for Blackmarsh — Ostrobard Heartland & Dragonbane (L5–10).

Implements ``OstrobardArcAdapter`` (factory ``build_ostrobard_adapter()``) conforming to
``campaign_arc_contract.RegionalArcAdapter`` with zero direct storage commits and zero
imports from ``campaign_arcs``.

Covers all 7 Ostrobard Heartland & Dragonbane hexes from Robert S. Conley's *Blackmarsh*
(CC BY 4.0, ``Blackmarsh_Ver_11.rtf.txt``):
- Slice 1 (L5–L7): ``1305`` Muncaester & Duke Caedwine, ``1002`` Wedmor Cattle Settlement
  (Lord Octa), ``1103`` Centaur Cattle Rustlers, ``1503`` Hippogriffs at Egbert's Farm.
- Slice 2 (L7–L10): ``1302`` Camden Iron Mines (Lord Varxis), ``1506`` Ethanfeld & the
  Dragonbane Company (Lord Ingwold), ``1706`` Rocs & the Dead Young Dragon.

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
"""
from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.k1_factions import (
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    STANDING_PRICE_MULTIPLIERS,
    FactionLedgerState,
    FactionStanding,
    KnowledgeEntry,
    initialize_faction_ledger,
    is_factual_gate_satisfied,
    tier_for_reputation,
)
from adventure.k3_travel import (
    BLACKMARSH_ALL_CLOCKS,
    BLACKMARSH_ALL_LARGE_FORCES,
    BLACKMARSH_BORDERS_SIGNALS,
    ROUNDS_PER_HOUR,
    AwayClockState,
    TravelLedgerState,
    initialize_travel_ledger,
)
from adventure.ostrobard_operations import (
    LOCATIONS_HEX,
    OSTROBARD_K3_CLOCKS,
    OSTROBARD_KNOWLEDGE,
    OSTROBARD_SUPPLY_CATALOG,
    OstrobardSession,
)
from adventure.text_assets import load_catalog
from campaign_arc_contract import (
    ArcAdapterDescriptor,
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
    ArcEntryTransition,
    ArcHeroDelta,
    ArcInvalidParamsError,
    ArcLaunchIntentSpec,
    ArcOstrobardPrepConfig,
    ArcProjectedAction,
    ArcProjectedOption,
    ArcProjectionOutcome,
    ArcProjectionRequest,
    ArcResourceDelta,
    ArcRestRecoveryKind,
    ArcResumeOutcome,
    ArcResumeRequest,
    ArcSettlementOutcome,
    ArcSharedResources,
    ArcSlice,
    ArcSliceSnapshot,
    ArcTransitionRejectedError,
    ArcUnknownCommandError,
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)
from models import Unit, Vec3
from srd.creatures_ostrobard import (
    OSTROBARD_SPRITE_KINDS,
    apply_ostrobard_block,
    resolve_ostrobard_creature,
)
from srd.sheets import SHEETS, apply_sheet

OSTROBARD_MAP_URL = "/assets/scenes/blackmarsh_ostrobard/ostrobard_region_map-v1.png"
OSTROBARD_SLICE2_MAP_URL = "/assets/scenes/blackmarsh_ostrobard/roc_kill_1706-v1.png"

OSTROBARD_SCENES: dict[str, str] = {
    "loc.bmo.muncaester_1305": "/assets/scenes/blackmarsh_ostrobard/muncaester_1305-v1.png",
    "loc.bmo.wedmor_1002": "/assets/scenes/blackmarsh_ostrobard/wedmor_1002-v1.png",
    "loc.bmo.centaur_range_1103": "/assets/scenes/blackmarsh_ostrobard/centaur_range_1103-v1.png",
    "loc.bmo.egberts_farm_1503": "/assets/scenes/blackmarsh_ostrobard/egberts_farm_1503-v1.png",
    "loc.bmo.camden_1302": "/assets/scenes/blackmarsh_ostrobard/camden_1302-v1.png",
    "loc.bmo.ethanfeld_1506": "/assets/scenes/blackmarsh_ostrobard/ethanfeld_1506-v1.png",
    "loc.bmo.roc_kill_1706": "/assets/scenes/blackmarsh_ostrobard/roc_kill_1706-v1.png",
}

OSTROBARD_LOCATION_TITLES: dict[str, str] = {
    "loc.bmo.muncaester_1305": "1305 — Muncaester & Duke Caedwine's Hall",
    "loc.bmo.wedmor_1002": "1002 — Wedmor Cattle Settlement",
    "loc.bmo.centaur_range_1103": "1103 — Rednut Upland Pastures (Centaur Rustlers)",
    "loc.bmo.egberts_farm_1503": "1503 — Egbert's Farm (Hippogriff Flock)",
    "loc.bmo.camden_1302": "1302 — Camden Iron Mines",
    "loc.bmo.ethanfeld_1506": "1506 — Ethanfeld & Dragonbane Company",
    "loc.bmo.roc_kill_1706": "1706 — Dragonbone Foothills (Four Rocs & Fallen Dragon)",
}

OSTROBARD_LOCATION_TEXT: dict[str, tuple[str, str]] = {
    "loc.bmo.muncaester_1305": ("blackmarsh_ostrobard_slice1", "bmo1.loc.muncaester_1305"),
    "loc.bmo.wedmor_1002": ("blackmarsh_ostrobard_slice1", "bmo1.loc.wedmor_1002"),
    "loc.bmo.centaur_range_1103": ("blackmarsh_ostrobard_slice1", "bmo1.loc.centaur_range_1103"),
    "loc.bmo.egberts_farm_1503": ("blackmarsh_ostrobard_slice1", "bmo1.loc.egberts_farm_1503"),
    "loc.bmo.camden_1302": ("blackmarsh_ostrobard_slice2", "bmo2.loc.camden_1302"),
    "loc.bmo.ethanfeld_1506": ("blackmarsh_ostrobard_slice2", "bmo2.loc.ethanfeld_1506"),
    "loc.bmo.roc_kill_1706": ("blackmarsh_ostrobard_slice2", "bmo2.loc.roc_kill_1706"),
}

OSTROBARD_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "caedwine": (
        "Duke Caedwine",
        "1305 Muncaester — Ruler of the Ostrobards (Ftr4)",
        "/assets/sprites/portraits/duke_caedwine/duke_caedwine_portrait.png",
    ),
    "octa": (
        "Lord Octa",
        "1002 Wedmor Cattle Settlement (Ftr5)",
        "/assets/sprites/portraits/lord_octa/lord_octa_portrait.png",
    ),
    "centaur": (
        "Centaur Outrider",
        "1103 Upland Range (CR 2 / CR 4 Captain)",
        "/assets/sprites/portraits/centaur_trooper/centaur_trooper_portrait.png",
    ),
    "egbert": (
        "Farmer Egbert",
        "1503 Rednut River Smallholder",
        "/assets/sprites/portraits/farmer_egbert/farmer_egbert_portrait.png",
    ),
    "hippogriff": (
        "Ostrobard Hippogriff",
        "1503 Winged Flock (CR 1 · Flyby)",
        "/assets/sprites/portraits/hippogriff/hippogriff_portrait.png",
    ),
    "varxis": (
        "Lord Varxis",
        "1302 Camden Iron Mines (Ftr8)",
        "/assets/sprites/portraits/lord_varxis/lord_varxis_portrait.png",
    ),
    "griffon": (
        "Highland Griffon",
        "1302 Camden Crags (CR 2 · Rend Grapple)",
        "/assets/sprites/portraits/griffon/griffon_portrait.png",
    ),
    "ingwold": (
        "Lord Ingwold",
        "1506 Dragonbane Company Commander (Ftr6)",
        "/assets/sprites/portraits/lord_ingwold/lord_ingwold_portrait.png",
    ),
    "roc": (
        "Mountain That Fell Roc",
        "1706 Dragonbone Foothills (CR 11 · Gargantuan)",
        "/assets/sprites/portraits/roc/roc_portrait.png",
    ),
}

ENCOUNTER_SPECS: dict[str, dict[str, Any]] = {
    "encounter.bmo.1103_centaurs": {
        "title": "1103 — Centaur Cattle Rustler Vanguard",
        "location": "loc.bmo.centaur_range_1103",
        "enemies": [
            ("bmo_centaur_captain", "Centaur Outrider Captain", "centaur_outrider_captain"),
            ("bmo_centaur_1", "Centaur Trooper", "centaur_trooper"),
            ("bmo_centaur_2", "Centaur Trooper", "centaur_trooper"),
        ],
    },
    "encounter.bmo.1503_hippogriffs": {
        "title": "1503 — Hippogriff Flock at Egbert's Farm",
        "location": "loc.bmo.egberts_farm_1503",
        "enemies": [
            ("bmo_hippogriff_1", "Hippogriff", "hippogriff"),
            ("bmo_hippogriff_2", "Hippogriff", "hippogriff"),
            ("bmo_hippogriff_3", "Hippogriff", "hippogriff"),
            ("bmo_hippogriff_4", "Hippogriff", "hippogriff"),
        ],
    },
    "encounter.bmo.1302_camden_mines": {
        "title": "1302 — Camden Western Iron Adit Raiders & Griffons",
        "location": "loc.bmo.camden_1302",
        "enemies": [
            ("bmo_raider_boss", "Ironhills Raider Boss", "ironhills_raider_boss"),
            ("bmo_raider_1", "Camden Iron Raider", "camden_iron_raider"),
            ("bmo_griffon_1", "Highland Griffon", "griffon"),
            ("bmo_griffon_2", "Highland Griffon", "griffon"),
        ],
    },
    "encounter.bmo.1706_roc_isolated": {
        "title": "1706 — Isolated Mountain That Fell Roc (CR 11)",
        "location": "loc.bmo.roc_kill_1706",
        "enemies": [
            ("bmo_roc_1", "Mountain That Fell Roc", "roc"),
        ],
    },
    "encounter.bmo.1706_roc_unprepared": {
        "title": "1706 — Unprepared Clash with Two Rocs (EXTREME LETHALITY)",
        "location": "loc.bmo.roc_kill_1706",
        "enemies": [
            ("bmo_roc_1", "Mountain That Fell Roc", "roc"),
            ("bmo_roc_2", "Mountain That Fell Roc", "roc"),
        ],
    },
}

VALID_OSTROBARD_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})
OSTROBARD_PRESERVED_SLICE2_NOTE = (
    "Preserved active Ostrobard Slice 2 (Camden & Dragonbone Peaks) progress "
    "instead of resetting to Slice 1."
)

OSTROBARD_SLICE1_ALLOWED_METHODS: frozenset[str] = frozenset(
    {
        "travel_to",
        "unlock_slice2",
        "short_rest",
        "long_rest",
        "buy_supply",
        "arm_pyrocantha_salve",
        "attend_duke_banquet",
        "inquire_grand_tourney",
        "file_duke_debrief",
        "hear_wedmor_herders",
        "aid_wedmor_roundup",
        "resolve_centaurs_1103",
        "settle_wedmor_herd",
        "survey_egberts_farm",
        "resolve_egberts_farm_1503",
        "start_tactical_combat",
    }
)

OSTROBARD_SLICE2_ALLOWED_METHODS: frozenset[str] = OSTROBARD_SLICE1_ALLOWED_METHODS | frozenset(
    {
        "arm_feather_charm",
        "brief_camden_mines",
        "resolve_camden_mines_1302",
        "forge_camden_cold_iron",
        "consult_dragonbane_company",
        "enlist_dragonbane_volley",
        "recon_charred_roc_1706",
        "trigger_ridge_flare_1706",
        "resolve_roc_kill_1706",
    }
)


# ---------------------------------------------------------------------------
# Strict Command Parameter Schemas (Zero Implicit Coercion, Extra Forbidden)
# ---------------------------------------------------------------------------


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _EmptyParams(_StrictParams):
    pass


class _TravelParams(_StrictParams):
    destination: StrictStr = Field(min_length=1)


class _BuySupplyParams(_StrictParams):
    item_id: StrictStr = Field(min_length=1)


class _BanquetParams(_StrictParams):
    tale_style: Literal["heroic", "measured", "muncaester_ledger"] = "heroic"


class _Resolve1103Params(_StrictParams):
    mode: Literal["parley_grazing_accord", "cattle_scattered", "vanguard_defeated"]


class _Resolve1503Params(_StrictParams):
    mode: Literal["lured_with_rednuts", "flock_defeated"]


class _Resolve1302Params(_StrictParams):
    mode: Literal["patrol_accord", "mines_cleared_combat"]


class _Resolve1706Params(_StrictParams):
    mode: Literal["stealth_salvage", "lone_roc_slain", "unprepared_clash_won"]


class _StartCombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


_OSTROBARD_PARAM_SCHEMAS: dict[str, type[BaseModel]] = {
    "travel_to": _TravelParams,
    "unlock_slice2": _EmptyParams,
    "short_rest": _EmptyParams,
    "long_rest": _EmptyParams,
    "buy_supply": _BuySupplyParams,
    "arm_pyrocantha_salve": _EmptyParams,
    "arm_feather_charm": _EmptyParams,
    "attend_duke_banquet": _BanquetParams,
    "inquire_grand_tourney": _EmptyParams,
    "file_duke_debrief": _EmptyParams,
    "hear_wedmor_herders": _EmptyParams,
    "aid_wedmor_roundup": _EmptyParams,
    "resolve_centaurs_1103": _Resolve1103Params,
    "settle_wedmor_herd": _EmptyParams,
    "survey_egberts_farm": _EmptyParams,
    "resolve_egberts_farm_1503": _Resolve1503Params,
    "brief_camden_mines": _EmptyParams,
    "resolve_camden_mines_1302": _Resolve1302Params,
    "forge_camden_cold_iron": _EmptyParams,
    "consult_dragonbane_company": _EmptyParams,
    "enlist_dragonbane_volley": _EmptyParams,
    "recon_charred_roc_1706": _EmptyParams,
    "trigger_ridge_flare_1706": _EmptyParams,
    "resolve_roc_kill_1706": _Resolve1706Params,
    "start_tactical_combat": _StartCombatParams,
}


# ---------------------------------------------------------------------------
# Pure Helpers (Session Serialization, Text Lookup, Unit Spawn, Ledger Merge)
# ---------------------------------------------------------------------------


def dump_ostrobard_session(sess: OstrobardSession) -> str:
    return json.dumps(sess.export_schema13_payload(), sort_keys=True)


def current_description(sess: OstrobardSession) -> str:
    cat_name, asset_id = OSTROBARD_LOCATION_TEXT[sess.state.location_id]
    cat = load_catalog(cat_name, approved=True)
    by_id = {asset.id: asset.text for asset in cat.assets}
    return by_id[asset_id]


def spawn_ostrobard_unit(actor_id: str, name: str, creature_id: str, x: int, y: int) -> Unit:
    """Create a live 3D tactical Unit backed by exact SRD 5.2 / X1 Ostrobard stats."""
    block = resolve_ostrobard_creature(creature_id)
    kind = OSTROBARD_SPRITE_KINDS.get(creature_id, "centaur_trooper")
    base_kind = kind if kind in SHEETS else "fighter"
    unit = apply_sheet(
        Unit(
            id=actor_id,
            name=name,
            kind=base_kind,  # type: ignore[arg-type]
            controller="ai",
            position=Vec3(x=x, y=y, z=0),
            facing="S",
        )
    )
    apply_ostrobard_block(unit, block)
    unit.kind = kind  # type: ignore[assignment]
    return unit


def _resources_party_xp(resources: ArcSharedResources) -> int:
    return sum(int(getattr(r, "xp", 0)) for r in resources.party_records.values())


def _sync_resources_into_ostrobard(resources: ArcSharedResources, sess: OstrobardSession) -> None:
    sess.state.party_gp = max(0, int(resources.party_gp))
    sess.state.party_xp = _resources_party_xp(resources)
    sess.state.party_size = max(1, len(resources.party_records))
    sess.state.elapsed_rounds = max(sess.state.elapsed_rounds, int(resources.elapsed_rounds))


def _load_ostrobard_from_resources(
    snapshot: ArcSliceSnapshot,
    resources: ArcSharedResources,
) -> OstrobardSession | None:
    if not snapshot.snapshot_json:
        return None
    try:
        sess = OstrobardSession.from_payload(json.loads(snapshot.snapshot_json))
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_ostrobard_snapshot:{exc}",
            code="corrupt_ostrobard_snapshot",
            arc="ostrobard",
        ) from exc
    _sync_resources_into_ostrobard(resources, sess)
    return sess


def _create_fresh_ostrobard_from_resources(
    resources: ArcSharedResources,
    req_slice: ArcSlice = "slice1",
) -> OstrobardSession:
    sess = OstrobardSession(slice_unlocked=2 if req_slice == "slice2" else 1)
    _sync_resources_into_ostrobard(resources, sess)
    if req_slice == "slice2":
        sess.state.location_id = "loc.bmo.camden_1302"
        if "loc.bmo.camden_1302" not in sess.state.visited_locations:
            sess.state.visited_locations.append("loc.bmo.camden_1302")
    return sess


def _merged_ostrobard_ledgers(
    resources: ArcSharedResources,
    sess: OstrobardSession,
) -> tuple[FactionLedgerState, TravelLedgerState]:
    k1 = resources.k1_factions.model_copy(deep=True)
    if not k1.standings:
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
    else:
        for kid in BLACKMARSH_ALL_KNOWLEDGE:
            if kid not in k1.knowledge:
                k1.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")

    for fid, fstanding in sess.state.k1.standings.items():
        if fid in BLACKMARSH_FACTIONS:
            k1.standings[fid] = FactionStanding(
                faction_id=fid,
                reputation=fstanding.reputation,
                tier=tier_for_reputation(fstanding.reputation),
                known_to_party=fstanding.known_to_party,
                history=list(fstanding.history),
            )
    for kid, kentry in sess.state.k1.knowledge.items():
        if kid in BLACKMARSH_ALL_KNOWLEDGE:
            k1.knowledge[kid] = kentry.model_copy(deep=True)

    k3 = resources.k3_travel.model_copy(deep=True)
    if not k3.clocks:
        k3 = initialize_travel_ledger(
            clocks=BLACKMARSH_ALL_CLOCKS,
            signals=BLACKMARSH_BORDERS_SIGNALS,
            large_forces=BLACKMARSH_ALL_LARGE_FORCES,
            initial_rations_days=max(6, resources.k3_travel.supplies.rations_days),
            initial_water_days=max(6, resources.k3_travel.supplies.water_days),
        )
    else:
        for cid, cspec in BLACKMARSH_ALL_CLOCKS.items():
            if cid not in k3.clocks:
                k3.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
    for cid, cstate in sess.state.k3.clocks.items():
        if cid in OSTROBARD_K3_CLOCKS:
            k3.clocks[cid] = cstate.model_copy(deep=True)
    k3.supplies.rations_days = max(0, int(sess.state.k3.supplies.rations_days))
    return k1, k3


def settle_ostrobard_victory(sess: OstrobardSession, encounter_id: str) -> str:
    if encounter_id == "encounter.bmo.1103_centaurs":
        return sess.resolve_centaurs_1103(mode="vanguard_defeated")
    if encounter_id == "encounter.bmo.1503_hippogriffs":
        return sess.resolve_egberts_farm_1503(mode="flock_defeated")
    if encounter_id == "encounter.bmo.1302_camden_mines":
        return sess.resolve_camden_mines_1302(mode="mines_cleared_combat")
    if encounter_id == "encounter.bmo.1706_roc_isolated":
        return sess.resolve_roc_kill_1706(mode="lone_roc_slain")
    if encounter_id == "encounter.bmo.1706_roc_unprepared":
        return sess.resolve_roc_kill_1706(mode="unprepared_clash_won")
    return f"Victory in {encounter_id}."


def _build_ostrobard_view_dict(
    resources: ArcSharedResources,
    sess: OstrobardSession,
    stored_messages: list[str],
) -> dict[str, Any]:
    loc = sess.state.location_id
    has_0702_ledger = is_factual_gate_satisfied(resources.k1_factions, "fact.bm.0702.muncaester_ledger")

    def _act(
        aid: str,
        label: str,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        detail: str | None = None,
        enabled: bool = True,
        reason: str | None = None,
        category: str = "action",
        variant: str = "default",
    ) -> dict[str, Any]:
        return {
            "id": aid,
            "label": label,
            "detail": detail,
            "arc": "ostrobard",
            "method": method,
            "params": dict(params or {}),
            "enabled": enabled,
            "reason": reason,
            "category": category,
            "variant": variant,
        }

    travel_legs: list[dict[str, Any]] = []
    for dest, rounds, cost in sess.available_destinations():
        hrs = max(1, rounds // ROUNDS_PER_HOUR)
        cost_str = f" · {cost} gp charter" if cost > 0 else " · Overland"
        travel_legs.append(
            _act(
                f"bmo:travel:{dest}",
                f"Travel to {OSTROBARD_LOCATION_TITLES[dest]}",
                "travel_to",
                {"destination": dest},
                detail=f"{hrs} hr{cost_str}",
                enabled=sess.state.party_gp >= cost,
                reason=f"Requires {cost} gp charter." if sess.state.party_gp < cost else None,
                variant="travel",
            )
        )

    actions: list[dict[str, Any]] = []

    # Universal combat preparation toggles when items are held
    if sess.state.supply_stock.get("pyrocantha_salve", 0) > 0 and not sess.state.pyrocantha_armed:
        actions.append(
            _act(
                "bmo:prep:pyrocantha",
                "Apply Pyrocantha Armor Salve (+1 AC Next Battle)",
                "arm_pyrocantha_salve",
                detail="Blackmarsh RTF L74: grants +1 AC for one tactical battle (non-stacking).",
                category="prep",
                variant="primary",
            )
        )
    if sess.state.supply_stock.get("feather_fall_token", 0) > 0 and not sess.state.feather_charm_armed:
        actions.append(
            _act(
                "bmo:prep:feather",
                "Ready Ethanfeld Feather-Fall Charm (Mitigates Roc Swoop)",
                "arm_feather_charm",
                detail="SRD 5.2 Feather Fall p. 129: negates Roc Swoop drop damage for one battle.",
                category="prep",
                variant="primary",
            )
        )

    # Site-specific actions
    if loc == "loc.bmo.muncaester_1305":
        if sess.state.slice_unlocked < 2:
            actions.append(
                _act(
                    "bmo:unlock_slice2",
                    "Chart Camden Iron Hills & Dragonbone Trail (Unlock Slice 2: 1302 / 1506 / 1706)",
                    "unlock_slice2",
                    detail="Opens Camden Iron Mines (Lord Varxis), Ethanfeld (Dragonbane Company), and the 1706 Roc Basin.",
                    variant="primary",
                )
            )
        if not sess.state.banquet_attended:
            actions.append(
                _act(
                    "bmo:1305:banquet_heroic",
                    "Attend Duke Caedwine's Banquet — Share Heroic Road Tales (+150 gp, +4,000 XP)",
                    "attend_duke_banquet",
                    {"tale_style": "heroic"},
                    detail="Verifies Rumor 5 firsthand and wins Duke Caedwine's backing (+12 Ostrobard standing).",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmo:1305:banquet_measured",
                    "Attend Banquet — Deliver Measured Frontier Report (+150 gp, +4,000 XP)",
                    "attend_duke_banquet",
                    {"tale_style": "measured"},
                    detail="Verifies Rumor 5 with restrained counsel (+8 Ostrobard standing).",
                )
            )
        if has_0702_ledger and not sess.state.muncaester_ledger_presented:
            actions.append(
                _act(
                    "bmo:1305:present_0702_ledger",
                    "Present Recovered 0702 Muncaester Caravan Ledger (+250 gp, +3,000 XP)",
                    "attend_duke_banquet",
                    {"tale_style": "muncaester_ledger"},
                    detail="Cross-arc Borders proof: lets Duke Caedwine compensate slain merchants' families (+10 Ostrobard standing).",
                    variant="primary",
                )
            )
        if not sess.state.tourney_rumor_refuted:
            actions.append(
                _act(
                    "bmo:1305:refute_r20",
                    "Ask Duke Caedwine About the Rumored Grand Tourney (Refute Rumor 20, +2,000 XP)",
                    "inquire_grand_tourney",
                    detail="Tests Castle Blackmarsh tavern talk (Rumor 20 is FALSE — wild feasts, no grand tourney).",
                )
            )
        resolved_count = sum(
            [
                sess.state.centaurs_1103_outcome != "unresolved",
                sess.state.egbert_1503_outcome != "unresolved",
                sess.state.camden_1302_outcome != "unresolved",
                sess.state.roc_1706_outcome != "unresolved",
            ]
        )
        if not sess.state.duke_debrief_filed and resolved_count >= 2:
            actions.append(
                _act(
                    "bmo:1305:debrief",
                    f"File Ostrobard Heartland Warrant with Duke Caedwine ({resolved_count}/4 Crises Settled)",
                    "file_duke_debrief",
                    detail="Claims Muncaester's Heartland service bounty (+300–600 gp, +4,000–8,000 XP, Ostrobard & Ranger standing).",
                    variant="primary",
                )
            )
        for item_id in ("rednut_lure_basket", "pyrocantha_salve", "salted_rations_pack"):
            spec = OSTROBARD_SUPPLY_CATALOG[item_id]
            price = sess.supply_price_gp(item_id)
            actions.append(
                _act(
                    f"bmo:buy:{item_id}",
                    f"Buy {spec.name} ({price} gp)",
                    "buy_supply",
                    {"item_id": item_id},
                    detail=spec.summary,
                    enabled=sess.state.party_gp >= price,
                    reason=f"Requires {price} gp." if sess.state.party_gp < price else None,
                    category="supply",
                )
            )

    elif loc == "loc.bmo.wedmor_1002":
        if not sess.state.wedmor_herders_heard:
            actions.append(
                _act(
                    "bmo:1002:herders",
                    "Hear Wedmor Herders' Report on the 1103 Centaurs (+2,000 XP)",
                    "hear_wedmor_herders",
                    detail="Activates the 1103 Centaur Rustlers clock and verifies the raid on the eastern ridge.",
                    variant="primary",
                )
            )
        if not sess.state.wedmor_roundup_aided:
            actions.append(
                _act(
                    "bmo:1002:roundup",
                    "Aid Lord Octa's Autumn Cattle Roundup (+120 gp, +4 Rations, +4,000 XP)",
                    "aid_wedmor_roundup",
                    detail="Secures the Rednut salting barges and earns +8 Ostrobard standing (3 hr).",
                    variant="primary",
                )
            )
        if sess.state.centaurs_1103_outcome != "unresolved" and not sess.state.wedmor_herd_settled:
            actions.append(
                _act(
                    "bmo:1002:settle_herd",
                    "Claim Lord Octa's Recovered Herd Bounty (+250 gp, +4,000 XP)",
                    "settle_wedmor_herd",
                    detail="Tallies the saved cattle returned from hex 1103.",
                    variant="primary",
                )
            )
        spec = OSTROBARD_SUPPLY_CATALOG["salted_rations_pack"]
        price = sess.supply_price_gp("salted_rations_pack")
        actions.append(
            _act(
                "bmo:buy:salted_rations_pack",
                f"Buy {spec.name} ({price} gp)",
                "buy_supply",
                {"item_id": "salted_rations_pack"},
                detail=spec.summary,
                enabled=sess.state.party_gp >= price,
                reason=f"Requires {price} gp." if sess.state.party_gp < price else None,
                category="supply",
            )
        )

    elif loc == "loc.bmo.centaur_range_1103":
        if sess.state.centaurs_1103_outcome == "unresolved":
            actions.append(
                _act(
                    "bmo:1103:parley",
                    "Parley Grazing Accord with the Centaur Outrider Captain (+200 gp, +14,000 XP)",
                    "resolve_centaurs_1103",
                    {"mode": "parley_grazing_accord"},
                    detail="Peaceful resolution honoring the SRD Neutral Good Centaurs (+12 Ostrobard, +10 Ranger standing).",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmo:1103:scatter",
                    "Outflank the Ridge & Turn Wedmor's Herd Home (+200 gp, +14,000 XP)",
                    "resolve_centaurs_1103",
                    {"mode": "cattle_scattered"},
                    detail="Non-lethal flanking maneuver to recover the cattle without pitched battle.",
                )
            )
            actions.append(
                _act(
                    "bmo:1103:combat",
                    "Engage Centaur Outrider Vanguard (Live 3D Tactical Combat)",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmo.1103_centaurs"},
                    detail="SRD 5.2 Centaur Troopers (p. 269, Trampling Charge + 10 ft Pike) + Outrider Captain.",
                    variant="combat",
                )
            )

    elif loc == "loc.bmo.egberts_farm_1503":
        if not sess.state.egbert_surveyed:
            actions.append(
                _act(
                    "bmo:1503:survey",
                    "Survey Egbert's Farm & Count the Hippogriff Flock",
                    "survey_egberts_farm",
                    detail="Verifies Rumor 15 firsthand and inspects the nine-hippogriff siege.",
                    variant="primary",
                )
            )
        if sess.state.egbert_1503_outcome == "unresolved":
            has_lure = sess.state.supply_stock.get("rednut_lure_basket", 0) > 0
            actions.append(
                _act(
                    "bmo:1503:lure",
                    "Draw Flock Downriver with Rednut Lure Basket (+180 gp, +10,000 XP)",
                    "resolve_egberts_farm_1503",
                    {"mode": "lured_with_rednuts"},
                    detail="Uses autumn rednuts from Muncaester (RTF L89) to lure all nine hippogriffs away safely.",
                    enabled=has_lure,
                    reason="Buy a Rednut River-Lure Basket in Muncaester (1305) first." if not has_lure else None,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmo:1503:combat",
                    "Drive Off the Hippogriff Vanguard (Live 3D Tactical Combat)",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmo.1503_hippogriffs"},
                    detail="4 unmodified SRD 5.2 Hippogriffs (p. 295, Flyby — no OA on departure, 2x Rend).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmo.camden_1302":
        if not sess.state.camden_briefed:
            actions.append(
                _act(
                    "bmo:1302:brief",
                    "Meet Lord Varxis at Camden's Barricade",
                    "brief_camden_mines",
                    detail="Reviews the four western iron adits threatened by raiders and highland griffons.",
                    variant="primary",
                )
            )
        if sess.state.camden_1302_outcome == "unresolved":
            actions.append(
                _act(
                    "bmo:1302:patrol",
                    "Broker Rotating Ostrobard Patrol Accord (+450 gp, +26,000 XP)",
                    "resolve_camden_mines_1302",
                    {"mode": "patrol_accord"},
                    detail="Organizes Wedmor riders and Ethanfeld pickets to lock down the western shafts.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmo:1302:combat",
                    "Clear Western Adit Raiders & Highland Griffons (Live 3D Tactical Combat)",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmo.1302_camden_mines"},
                    detail="Ironhills Raider Boss, Camden Iron Raider & 2 SRD 5.2 Griffons (p. 292, Rend Grapple DC 14).",
                    variant="combat",
                )
            )
        elif not sess.state.camden_cold_iron_forged:
            actions.append(
                _act(
                    "bmo:1302:cold_iron",
                    "Forge Camden Cold-Iron Anti-Flyer Bolts & Harpoons (+4,000 XP)",
                    "forge_camden_cold_iron",
                    detail="Lord Varxis's smelter boon: grants +1 attack vs flyers in Ostrobard battles.",
                    variant="primary",
                )
            )

    elif loc == "loc.bmo.ethanfeld_1506":
        if not sess.state.ethanfeld_briefed:
            actions.append(
                _act(
                    "bmo:1506:brief",
                    "Consult Lord Ingwold & the Dragonbane Company (+6,000 XP)",
                    "consult_dragonbane_company",
                    detail="Charts the four rocs and fallen young red dragon at hex 1706 (activates 1706 clock).",
                    variant="primary",
                )
            )
        if not sess.state.dragonbane_volley_enlisted:
            actions.append(
                _act(
                    "bmo:1506:volley",
                    "Enlist Dragonbane Company Ridge-Volley Support (+6,000 XP)",
                    "enlist_dragonbane_volley",
                    detail="Stages 20 Ethanfeld scouts on the eastern ridge to draw 3 rocs aloft at hex 1706.",
                    variant="primary",
                )
            )
        for item_id in ("dragonbane_signal_flares", "feather_fall_token", "salted_rations_pack"):
            spec = OSTROBARD_SUPPLY_CATALOG[item_id]
            price = sess.supply_price_gp(item_id)
            actions.append(
                _act(
                    f"bmo:buy:{item_id}",
                    f"Buy {spec.name} ({price} gp)",
                    "buy_supply",
                    {"item_id": item_id},
                    detail=spec.summary,
                    enabled=sess.state.party_gp >= price,
                    reason=f"Requires {price} gp." if sess.state.party_gp < price else None,
                    category="supply",
                )
            )

    elif loc == "loc.bmo.roc_kill_1706":
        if not sess.state.charred_roc_recon_done:
            actions.append(
                _act(
                    "bmo:1706:recon",
                    "Inspect the Charred 5th Roc 300 yd East (+300 gp, +12,000 XP)",
                    "recon_charred_roc_1706",
                    detail="Safe eastern ridge survey proving the fallen dragon belongs to Scytheback's 2105 brood.",
                    variant="primary",
                )
            )
        if sess.state.roc_1706_outcome == "unresolved":
            if not sess.state.roc_distraction_active:
                can_flare = sess.state.dragonbane_volley_enlisted or sess.state.supply_stock.get("dragonbane_signal_flares", 0) > 0
                actions.append(
                    _act(
                        "bmo:1706:flare",
                        "Fire Dragonbane Ridge Signal Flare (Draw 3 Rocs Aloft — Isolate 1 Roc)",
                        "trigger_ridge_flare_1706",
                        detail="Coordinates Lord Ingwold's 20 scouts so only ONE unmodified CR 11 Roc remains by the dragon carcass.",
                        enabled=can_flare,
                        reason="Enlist the Dragonbane volley or buy Signal Flares in Ethanfeld (1506) first." if not can_flare else None,
                        variant="primary",
                    )
                )
            can_stealth = sess.state.roc_distraction_active or sess.state.charred_roc_recon_done
            actions.append(
                _act(
                    "bmo:1706:stealth",
                    "Slip Across Basin & Salvage Crimson Dragon Scales (+900 gp, +26,000 XP)",
                    "resolve_roc_kill_1706",
                    {"mode": "stealth_salvage"},
                    detail="Noncombat trophy salvage once recon or ridge flares create an opening.",
                    enabled=can_stealth,
                    reason="Survey the charred 5th roc or fire ridge flares first." if not can_stealth else None,
                    variant="primary",
                )
            )
            if sess.state.roc_distraction_active:
                actions.append(
                    _act(
                        "bmo:1706:fight_isolated",
                        "Battle Isolated CR 11 Roc (Live 3D Tactical Combat — Gargantuan 4×4)",
                        "start_tactical_combat",
                        {"encounter_id": "encounter.bmo.1706_roc_isolated"},
                        detail="Unmodified SRD 5.2 Roc (p. 317): 248 HP, AC 15, Talons DC 19 Grapple/Restrained + Swoop drop!",
                        variant="combat",
                    )
                )
            else:
                actions.append(
                    _act(
                        "bmo:1706:fight_unprepared",
                        "Rush the Basin Unprepared — Fight Two CR 11 Rocs (EXTREME LETHALITY)",
                        "start_tactical_combat",
                        {"encounter_id": "encounter.bmo.1706_roc_unprepared"},
                        detail="Zero downscaling: two CR 11 Rocs (248 HP each) — use Ethanfeld's ridge flare first to isolate one!",
                        variant="warning",
                    )
                )

    actions.append(_act("bmo:rest:short", "Short Rest (1 hr)", "short_rest", category="rest"))
    actions.append(_act("bmo:rest:long", "Long Rest (8 hr)", "long_rest", category="rest"))

    factions = [
        {
            "faction_id": fid,
            "name": BLACKMARSH_FACTIONS[fid].name,
            "leader": BLACKMARSH_FACTIONS[fid].leader_name,
            "reputation": fs.reputation,
            "tier": fs.tier,
            "price_multiplier": STANDING_PRICE_MULTIPLIERS.get(fs.tier, 1.0),
            "known": fs.known_to_party,
        }
        for fid, fs in sess.state.k1.standings.items()
        if fid in BLACKMARSH_FACTIONS
    ]
    knowledge = [
        {
            "knowledge_id": kid,
            "status": ke.status,
            "summary": OSTROBARD_KNOWLEDGE[kid].summary,
            "canonical_truth": OSTROBARD_KNOWLEDGE[kid].canonical_truth,
            "evidence_note": ke.evidence_note,
        }
        for kid, ke in sess.state.k1.knowledge.items()
        if kid in OSTROBARD_KNOWLEDGE
    ]
    clocks = [
        {
            "clock_id": cid,
            "label": OSTROBARD_K3_CLOCKS[cid].label,
            "status": cs.status,
            "elapsed_rounds": cs.elapsed_rounds,
            "deadline_rounds": cs.deadline_rounds,
            "stage": cs.stage,
            "max_stages": cs.max_stages,
            "stages_fired": list(cs.stages_fired),
        }
        for cid, cs in sess.state.k3.clocks.items()
        if cid in OSTROBARD_K3_CLOCKS
    ]
    portrait_keys = {
        "loc.bmo.muncaester_1305": ["caedwine"],
        "loc.bmo.wedmor_1002": ["octa"],
        "loc.bmo.centaur_range_1103": ["centaur"],
        "loc.bmo.egberts_farm_1503": ["egbert", "hippogriff"],
        "loc.bmo.camden_1302": ["varxis", "griffon"],
        "loc.bmo.ethanfeld_1506": ["ingwold"],
        "loc.bmo.roc_kill_1706": ["roc", "ingwold"],
    }.get(loc, [])
    portraits = [
        {
            "id": f"bmo:{k}",
            "name": OSTROBARD_PORTRAITS[k][0],
            "role": OSTROBARD_PORTRAITS[k][1],
            "url": OSTROBARD_PORTRAITS[k][2],
        }
        for k in portrait_keys
    ]

    ending_text: str | None = None
    if sess.state.duke_debrief_filed:
        cat2 = load_catalog("blackmarsh_ostrobard_slice2", approved=True)
        ending_text = next((a.text for a in cat2.assets if a.id == "bmo2.ending.heartland_secured"), None)

    return {
        "slice": "slice2" if sess.state.slice_unlocked >= 2 else "slice1",
        "title": "Ostrobard Heartland & Dragonbane (L5–10)",
        "location_id": loc,
        "location_name": OSTROBARD_LOCATION_TITLES[loc],
        "hex_code": LOCATIONS_HEX[loc],
        "description": current_description(sess),
        "scene_url": OSTROBARD_SCENES[loc],
        "map_url": OSTROBARD_MAP_URL,
        "portraits": portraits,
        "party_xp": sess.state.party_xp,
        "party_gp": sess.state.party_gp,
        "elapsed_rounds": sess.state.elapsed_rounds,
        "rations_days": sess.state.k3.supplies.rations_days,
        "supply_stock": dict(sorted(sess.state.supply_stock.items())),
        "pyrocantha_armed": sess.state.pyrocantha_armed,
        "feather_charm_armed": sess.state.feather_charm_armed,
        "camden_cold_iron_forged": sess.state.camden_cold_iron_forged,
        "dragonbane_volley_enlisted": sess.state.dragonbane_volley_enlisted,
        "roc_distraction_active": sess.state.roc_distraction_active,
        "tourney_rumor_refuted": sess.state.tourney_rumor_refuted,
        "muncaester_ledger_available": has_0702_ledger,
        "site_status": sess.site_status_summary(),
        "factions": factions,
        "knowledge": knowledge,
        "clocks": clocks,
        "travel_legs": travel_legs,
        "actions": actions,
        "messages": list(stored_messages or [current_description(sess)]),
        "ending_text": ending_text,
        "can_advance_slice2": sess.state.slice_unlocked < 2,
    }


class OstrobardArcAdapter:
    """Typed ``RegionalArcAdapter`` implementation for Blackmarsh Ostrobard (Slice 1 + 2)."""

    descriptor = ArcAdapterDescriptor(
        arc="ostrobard",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_ostrobard", "advance_ostrobard_slice2"),
        slice2_advance_methods=("advance_ostrobard_slice2",),
        combat_launch_method="start_tactical_combat",
        method_aliases={},
        allowed_methods_by_slice={
            "slice1": OSTROBARD_SLICE1_ALLOWED_METHODS,
            "slice2": OSTROBARD_SLICE2_ALLOWED_METHODS,
        },
    )

    def enter(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcEntryRequest,
    ) -> ArcEntryOutcome:
        reject_destructive_params(
            request.params,
            arc="ostrobard",
            method=request.method,
            code_prefix="destructive_ostrobard_transition_rejected",
        )
        is_advance = bool(request.advance_slice2 or request.method == "advance_ostrobard_slice2")
        allowed_keys = set() if is_advance else {"slice"}
        extra_keys = sorted(k for k in request.params if k not in allowed_keys)
        if extra_keys:
            raise ArcInvalidParamsError(
                f"unexpected_ostrobard_entry_params:{','.join(extra_keys)}",
                code="unexpected_ostrobard_entry_params",
                arc="ostrobard",
                method=request.method,
            )

        if is_advance:
            req_slice: str = "slice2"
        elif "slice" in request.params:
            raw_slice = request.params["slice"]
            if type(raw_slice) is not str or raw_slice not in VALID_OSTROBARD_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_ostrobard_slice:{raw_slice!r}",
                    code="invalid_ostrobard_slice",
                    arc="ostrobard",
                    method=request.method,
                )
            req_slice = raw_slice
        elif request.requested_slice is not None:
            if request.requested_slice not in VALID_OSTROBARD_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_ostrobard_slice:{request.requested_slice!r}",
                    code="invalid_ostrobard_slice",
                    arc="ostrobard",
                    method=request.method,
                )
            req_slice = request.requested_slice
        else:
            req_slice = snapshot.slice or "slice1"

        if snapshot.snapshot_json is None and snapshot.slice is not None:
            raise ArcCorruptStateError(
                f"missing_stored_ostrobard_snapshot:{snapshot.slice!r}",
                code="missing_stored_ostrobard_snapshot",
                arc="ostrobard",
            )

        res = resources.clone()
        notes: list[str] = []
        osess = _load_ostrobard_from_resources(snapshot, res)
        if osess is None:
            osess = _create_fresh_ostrobard_from_resources(res, req_slice)  # type: ignore[arg-type]
            transition: ArcEntryTransition = "fresh"
        elif osess.state.slice_unlocked >= 2 and req_slice == "slice1":
            transition = "preserved_slice2_over_slice1"
            notes.append(OSTROBARD_PRESERVED_SLICE2_NOTE)
        elif osess.state.slice_unlocked < 2 and req_slice == "slice2":
            osess.unlock_slice2()
            transition = "promoted_slice2"
        else:
            transition = "resumed"

        xp_before = _resources_party_xp(res)
        gp_before = res.party_gp
        rounds_before = res.elapsed_rounds
        effective_slice: ArcSlice = "slice2" if osess.state.slice_unlocked >= 2 else "slice1"
        messages = notes + [current_description(osess)]
        xp_delta = max(0, int(osess.state.party_xp) - xp_before)
        gp_delta = int(osess.state.party_gp) - gp_before
        rounds_delta = max(0, int(osess.state.elapsed_rounds) - rounds_before)
        k1, k3 = _merged_ostrobard_ledgers(res, osess)

        staged = ArcSliceSnapshot(
            arc="ostrobard",
            slice=effective_slice,
            snapshot_json=dump_ostrobard_session(osess),
            messages=messages,
        )
        return ArcEntryOutcome(
            arc="ostrobard",
            effective_slice=effective_slice,
            transition=transition,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=rounds_delta,
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=list(messages),
        )

    def resume(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcResumeRequest,
    ) -> ArcResumeOutcome:
        if snapshot.snapshot_json is None:
            if snapshot.slice is not None and request.strict:
                raise ArcCorruptStateError(
                    f"missing_stored_ostrobard_snapshot:{snapshot.slice!r}",
                    code="missing_stored_ostrobard_snapshot",
                    arc="ostrobard",
                )
            return ArcResumeOutcome(
                arc="ostrobard",
                present=False,
                staged_snapshot=snapshot.model_copy(deep=True),
            )
        res = resources.clone()
        osess = _load_ostrobard_from_resources(snapshot, res)
        assert osess is not None
        effective_slice: ArcSlice = "slice2" if osess.state.slice_unlocked >= 2 else "slice1"
        k1, k3 = _merged_ostrobard_ledgers(res, osess)
        staged = ArcSliceSnapshot(
            arc="ostrobard",
            slice=effective_slice,
            snapshot_json=dump_ostrobard_session(osess),
            messages=list(snapshot.messages),
        )
        return ArcResumeOutcome(
            arc="ostrobard",
            present=True,
            effective_slice=effective_slice,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(k1_factions=k1, k3_travel=k3),
            messages=list(staged.messages),
        )

    def validate_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ValidatedArcCommand:
        if request.method in self.descriptor.slice2_advance_methods:
            reject_destructive_params(
                request.params,
                arc="ostrobard",
                method=request.method,
                code_prefix="destructive_ostrobard_transition_rejected",
            )
            if request.params:
                extra = sorted(request.params)
                raise ArcInvalidParamsError(
                    f"unexpected_ostrobard_entry_params:{','.join(extra)}",
                    code="unexpected_ostrobard_entry_params",
                    arc="ostrobard",
                    method=request.method,
                )
            return ValidatedArcCommand(
                arc="ostrobard",
                method=request.method,
                canonical_method=request.method,
                params={},
                hub_hook=request.hub_hook,
                is_slice_advance=True,
            )

        effective_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_OSTROBARD_SLICES else "slice1"
        allowed = self.descriptor.allowed_methods_by_slice.get(effective_slice, frozenset())
        if request.method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_ostrobard_method:{request.method}",
                code="unknown_ostrobard_method",
                arc="ostrobard",
                method=request.method,
            )
        reject_destructive_params(
            request.params,
            arc="ostrobard",
            method=request.method,
            code_prefix="destructive_ostrobard_transition_rejected",
        )
        schema = _OSTROBARD_PARAM_SCHEMAS[request.method]
        validated = validate_typed_params(
            schema,
            request.params,
            arc="ostrobard",
            method=request.method,
            code_prefix="invalid_ostrobard_params",
        )
        return ValidatedArcCommand(
            arc="ostrobard",
            method=request.method,
            canonical_method=request.method,
            params=validated.model_dump(),
            hub_hook=request.hub_hook,
            is_combat_launch=(request.method == self.descriptor.combat_launch_method),
        )

    def apply_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ArcCommandOutcome:
        validated = self.validate_command(snapshot, resources, request)
        if validated.is_slice_advance:
            entry_out = self.enter(
                snapshot,
                resources,
                ArcEntryRequest(method=request.method, advance_slice2=True, params=dict(request.params)),
            )
            return ArcCommandOutcome(
                arc="ostrobard",
                method=request.method,
                activate_arc=entry_out.activate_arc,
                staged_snapshot=entry_out.staged_snapshot,
                resource_delta=entry_out.resource_delta,
                messages=entry_out.messages,
                rng_state=entry_out.rng_state,
            )

        if validated.is_combat_launch:
            setup_out = self.setup_combat(
                snapshot,
                resources,
                ArcCombatSetupRequest(encounter_id=validated.params["encounter_id"]),
            )
            return ArcCommandOutcome(
                arc="ostrobard",
                method=request.method,
                activate_arc=setup_out.activate_arc,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
                rng_state=setup_out.rng_state,
            )

        res = resources.clone()
        osess = _load_ostrobard_from_resources(snapshot, res)
        if osess is None:
            osess = _create_fresh_ostrobard_from_resources(res, "slice1")

        xp_before = osess.state.party_xp
        gp_before = osess.state.party_gp
        rounds_before = osess.state.elapsed_rounds
        method = validated.canonical_method
        params = validated.params
        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        hero_updates: dict[str, ArcHeroDelta] = {}
        note = ""
        has_0702_ledger = is_factual_gate_satisfied(res.k1_factions, "fact.bm.0702.muncaester_ledger")

        try:
            if method == "travel_to":
                note = osess.travel_to(str(params["destination"]))
            elif method == "unlock_slice2":
                note = osess.unlock_slice2()
            elif method == "short_rest":
                note = osess.short_rest()
                rest_recovery = "short"
            elif method == "long_rest":
                note = osess.long_rest()
                rest_recovery = "long"
                update_last_rest_round = True
                for hid, u in res.party_units.items():
                    if not u.dead and u.hp == 0:
                        hero_updates[hid] = ArcHeroDelta(hp=u.hp_max)
            elif method == "buy_supply":
                note = osess.buy_supply(str(params["item_id"]))
            elif method == "arm_pyrocantha_salve":
                note = osess.arm_pyrocantha_salve()
            elif method == "arm_feather_charm":
                note = osess.arm_feather_charm()
            elif method == "attend_duke_banquet":
                note = osess.attend_duke_banquet(
                    tale_style=params["tale_style"],
                    has_0702_ledger=has_0702_ledger,
                )
            elif method == "inquire_grand_tourney":
                note = osess.inquire_grand_tourney()
            elif method == "file_duke_debrief":
                note = osess.file_duke_debrief()
            elif method == "hear_wedmor_herders":
                note = osess.hear_wedmor_herders()
            elif method == "aid_wedmor_roundup":
                note = osess.aid_wedmor_roundup()
            elif method == "resolve_centaurs_1103":
                note = osess.resolve_centaurs_1103(mode=params["mode"])
            elif method == "settle_wedmor_herd":
                note = osess.settle_wedmor_herd()
            elif method == "survey_egberts_farm":
                note = osess.survey_egberts_farm()
            elif method == "resolve_egberts_farm_1503":
                note = osess.resolve_egberts_farm_1503(mode=params["mode"])
            elif method == "brief_camden_mines":
                note = osess.brief_camden_mines()
            elif method == "resolve_camden_mines_1302":
                note = osess.resolve_camden_mines_1302(mode=params["mode"])
            elif method == "forge_camden_cold_iron":
                note = osess.forge_camden_cold_iron()
            elif method == "consult_dragonbane_company":
                note = osess.consult_dragonbane_company()
            elif method == "enlist_dragonbane_volley":
                note = osess.enlist_dragonbane_volley()
            elif method == "recon_charred_roc_1706":
                note = osess.recon_charred_roc_1706()
            elif method == "trigger_ridge_flare_1706":
                note = osess.trigger_ridge_flare_1706()
            elif method == "resolve_roc_kill_1706":
                note = osess.resolve_roc_kill_1706(mode=params["mode"])
        except (ValueError, KeyError) as exc:
            raise ArcTransitionRejectedError(str(exc), arc="ostrobard", method=request.method) from exc

        effective_slice: ArcSlice = "slice2" if osess.state.slice_unlocked >= 2 else "slice1"
        messages = [note] if note else [current_description(osess)]
        xp_delta = max(0, int(osess.state.party_xp) - int(xp_before))
        gp_delta = int(osess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(osess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_ostrobard_ledgers(res, osess)

        staged = ArcSliceSnapshot(
            arc="ostrobard",
            slice=effective_slice,
            snapshot_json=dump_ostrobard_session(osess),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="ostrobard",
            method=request.method,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=rounds_delta,
                rest_recovery=rest_recovery,
                update_last_rest_round=update_last_rest_round,
                hero_updates=hero_updates,
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=list(messages),
        )

    def project_view(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcProjectionRequest,
    ) -> ArcProjectionOutcome:
        res = resources.clone()
        osess = _load_ostrobard_from_resources(snapshot, res) if snapshot.snapshot_json else None
        in_slice2 = (
            snapshot.slice == "slice2" or (osess is not None and osess.state.slice_unlocked >= 2)
        ) and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_ostrobard_slice1",
                    arc="ostrobard",
                    slice="slice1",
                    title="Ostrobard Heartland — Slice 1 (1305 / 1002 / 1103 / 1503)",
                    subtitle="Muncaester & Duke Caedwine, Wedmor Cattle Settlement, Centaur Rustlers & Egbert's Hippogriffs",
                    level_band=[5, 7],
                    map_url=OSTROBARD_MAP_URL,
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "ostrobard" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_ostrobard",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_ostrobard_slice2",
                arc="ostrobard",
                slice="slice2",
                title="Ostrobard & Dragonbane — Slice 2 (1302 / 1506 / 1706)",
                subtitle="Camden Iron Mines (Lord Varxis), Ethanfeld Dragonbane Company & Four Rocs Over a Fallen Red Dragon",
                level_band=[7, 10],
                map_url=OSTROBARD_SLICE2_MAP_URL,
                started=in_slice2,
                active=(request.active_arc == "ostrobard" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_ostrobard",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            ost_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_OSTROBARD_SLICES else "slice1"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:ostrobard:enter",
                    label=f"Ostrobard Heartland & Dragonbane ({'Resume ' + ost_slice.upper() if snapshot.snapshot_json else 'Optional L5–10 Frontier Arc'})",
                    detail=(
                        "1305 Muncaester & Duke Caedwine, 1002 Wedmor, 1103 Centaur Rustlers, "
                        "1503 Egbert's Hippogriffs, 1302 Camden Iron Mines, 1506 Ethanfeld & 1706 Rocs."
                    ),
                    arc="hub",
                    method="enter_ostrobard",
                    params={"slice": ost_slice},
                    variant="travel",
                )
            )

        arc_view = _build_ostrobard_view_dict(res, osess, list(snapshot.messages)) if osess is not None else None
        return ArcProjectionOutcome(
            arc="ostrobard",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=(osess is not None and osess.state.slice_unlocked < 2),
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        res = resources.clone()
        osess = _load_ostrobard_from_resources(snapshot, res)
        if osess is None:
            osess = _create_fresh_ostrobard_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if osess.state.slice_unlocked >= 2 else "slice1"

        enc_id = request.encounter_id
        spec = ENCOUNTER_SPECS.get(enc_id)
        if spec is None:
            raise ArcTransitionRejectedError(
                f"unknown_ostrobard_encounter:{enc_id}",
                code="unknown_ostrobard_encounter",
                arc="ostrobard",
                method="start_tactical_combat",
            )
        if enc_id == "encounter.bmo.1706_roc_isolated" and not osess.state.roc_distraction_active:
            raise ArcTransitionRejectedError(
                "roc_distraction_not_active",
                code="roc_distraction_not_active",
                arc="ostrobard",
                method="start_tactical_combat",
            )

        combatant_specs = [
            ArcCombatantSpec(
                actor_id=eid,
                name=ename,
                creature_ref=f"ostrobard:{cid}",
            )
            for eid, ename, cid in spec["enemies"]
        ]

        # Consume single-battle armed consumables cleanly on combat launch.
        pyro_active = bool(osess.state.pyrocantha_armed)
        feather_active = bool(osess.state.feather_charm_armed)
        osess.state.pyrocantha_armed = False
        osess.state.feather_charm_armed = False

        prep = ArcOstrobardPrepConfig(
            pyrocantha_salve_active=pyro_active,
            feather_charm_active=feather_active,
            camden_cold_iron_active=bool(osess.state.camden_cold_iron_forged),
            dragonbane_volley_active=bool(
                enc_id == "encounter.bmo.1706_roc_isolated" and osess.state.roc_distraction_active
            ),
        )
        extra_logs: list[tuple[str, str, str]] = []
        if pyro_active:
            extra_logs.append(("buff", "Pyrocantha Salve", "Pyrocantha Armor Salve coats the party's armor (+1 AC this battle)."))
        if feather_active:
            extra_logs.append(("buff", "Feather-Fall Charm", "Ethanfeld Feather-Fall Charm guards the party against Roc Swoop drops!"))
        if prep.camden_cold_iron_active:
            extra_logs.append(("buff", "Camden Cold Iron", "Lord Varxis's forged cold-iron tips grant +1 to attack rolls this battle."))
        if prep.dragonbane_volley_active:
            extra_logs.append(("buff", "Dragonbane Company", "Lord Ingwold's twenty scouts keep three rocs aloft — one Gargantuan Roc stands alone!"))

        msg = f"Engaged {spec['title']}!"
        staged = ArcSliceSnapshot(
            arc="ostrobard",
            slice=effective_slice,
            snapshot_json=dump_ostrobard_session(osess),
            messages=[msg],
        )
        k1, k3 = _merged_ostrobard_ledgers(res, osess)
        return ArcCombatSetupOutcome(
            arc="ostrobard",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                sync_gold=True,
                k1_factions=k1,
                k3_travel=k3,
            ),
            combat_setup=ArcCombatSetup(
                arc="ostrobard",
                encounter_id=enc_id,
                title=str(spec["title"]),
                combatant_specs=combatant_specs,
                can_withdraw=True,
                ostrobard_prep=prep,
                extra_logs=extra_logs,
            ),
            messages=[msg],
        )

    def settle_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        if not result.won:
            note = f"Defeated in {result.title}. The party falls back safely to regroup and prepare another approach."
            staged = ArcSliceSnapshot(
                arc="ostrobard",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="ostrobard",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        res = resources.clone()
        osess = _load_ostrobard_from_resources(snapshot, res)
        if osess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="ostrobard",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="ostrobard",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                ),
                messages=[note],
            )

        effective_slice: ArcSlice = "slice2" if osess.state.slice_unlocked >= 2 else "slice1"
        xp_before = osess.state.party_xp
        gp_before = osess.state.party_gp
        rounds_before = osess.state.elapsed_rounds
        ost_note = settle_ostrobard_victory(osess, result.encounter_id)
        messages = [f"Victory in {result.title}!", ost_note]
        xp_delta = max(0, int(osess.state.party_xp) - int(xp_before))
        gp_delta = int(osess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(osess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_ostrobard_ledgers(res, osess)

        staged = ArcSliceSnapshot(
            arc="ostrobard",
            slice=effective_slice,
            snapshot_json=dump_ostrobard_session(osess),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="ostrobard",
            outcome_kind="victory",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=rounds_delta,
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=messages,
        )

    def retreat_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        if not (result.can_retreat_bluff or result.can_withdraw):
            raise ArcTransitionRejectedError(
                "retreat_not_available",
                code="retreat_not_available",
                arc="ostrobard",
                method="retreat",
            )
        note = f"Withdrew from {result.title} back to the Ostrobard road."
        staged = ArcSliceSnapshot(
            arc="ostrobard",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="ostrobard",
            outcome_kind="retreat",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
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
            raise ArcTransitionRejectedError(
                "confirmation_required",
                code="confirmation_required",
                arc="ostrobard",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="ostrobard",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party regroups safely to rest and plan another approach."
        staged = ArcSliceSnapshot(
            arc="ostrobard",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="ostrobard",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_ostrobard_adapter() -> OstrobardArcAdapter:
    return OstrobardArcAdapter()
