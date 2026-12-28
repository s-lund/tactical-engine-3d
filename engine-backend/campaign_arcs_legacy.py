"""Atacyl's Legacy regional arc adapter conforming to `campaign_arc_contract.py` (R6 Task A2).

Adapts Blackmarsh — Atacyl's Legacy (Slice 1: 0918 Darkheart's Conclave & 1214 Coven)
onto the unified `RegionalArcAdapter` protocol with zero direct SQLite/storage coupling
and zero imports from `campaign_arcs`, `campaign_api_models`, `campaign_player`, or
`campaign_api`.

A4 Integration & Retirement Notes:
- Registry entry in `campaign_arcs.py`:
  `from campaign_arcs_legacy import build_legacy_adapter`
  `REGIONAL_ARC_REGISTRY.register(build_legacy_adapter())`
- Legacy branching blocks in `campaign_arcs.py` to retire in A4 once registered:
  1. `_settle_arc_combat_ctx` Legacy branch (defeat fallback + `else` `lsess.resolve_encounter` block)
  2. `concede_active_arc_combat` Legacy fallback branch
  3. `retreat_active_arc_combat` `elif ctx.arc == "legacy"` block
  4. `execute_regional_arc_intent` `if method == "enter_legacy":` hub branch and `if arc == "legacy":` command branch
  5. `project_regional_arcs` Legacy `hub_hooks` (`loc.bm.temple`, `loc.bmu.gate`) and `_build_legacy_view` fallback
  6. Legacy-only helper functions (`_build_legacy_heroes_from_state`, `_load_legacy_session`, `_create_fresh_legacy_session`, `_portraits_for_legacy`, `_build_legacy_view`)

Rules authority: `rules/SRD_CC_v5.2.pdf` only (attribution in `NOTICE`).
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.k1_factions import (
    BLACKMARSH_CORE_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    FactionStanding,
    KnowledgeEntry,
    initialize_faction_ledger,
    tier_for_reputation,
)
from adventure.k3_travel import (
    BLACKMARSH_BASELINE_LARGE_FORCES,
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_SIGNALS,
    BLACKMARSH_OSTROBARD_CLOCKS,
    BLACKMARSH_RAVEN_CLOCKS,
    BLACKMARSH_SMOKING_BAY_CLOCKS,
    BLACKMARSH_VASAN_CLOCKS,
    AwayClockState,
    LargeForceState,
    initialize_travel_ledger,
)
from adventure.legacy_balance import SLICE1_ENCOUNTERS, scroll_legal_for_class
from adventure.legacy_operations import (
    COVEN_RESTORATION_GP,
    ENCOUNTER_SPECS,
    INN_LONG_REST_GP,
    ROUTE_EDGES,
    SUN_SHUTTERS,
    TEMPLE_RESTORATION_GP,
    TEMPLE_SCROLL_STOCK,
    LegacyHeroState,
    LegacySlice1Session,
    sync_legacy_to_schema13_k1,
)
from srd.creatures_legacy import resolve_legacy_creature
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
    ArcHeroDelta,
    ArcInvalidParamsError,
    ArcLaunchIntentSpec,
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
    ArcSliceSnapshot,
    ArcTransitionRejectedError,
    ArcUnknownCommandError,
    NatInt,
    StrictBool,
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)

# ---------------------------------------------------------------------------
# Synced Legacy Scene, Portrait, Location & Command Constants
# ---------------------------------------------------------------------------

LEGACY_MAP_URL = "/assets/scenes/blackmarsh_legacy/conclave_map-v1.png"

LEGACY_SCENES: dict[str, str] = {
    "loc.bm.temple": "/assets/scenes/blackmarsh_legacy/conclave_map-v1.png",
    "loc.bmu.gate": "/assets/scenes/blackmarsh_legacy/conclave_map-v1.png",
    "loc.bm.inn": "/assets/scenes/blackmarsh_legacy/conclave_map-v1.png",
    "loc.bml.bluff_overlook": "/assets/scenes/blackmarsh_legacy/bluff_overlook-v1.png",
    "loc.bml.gatehouse": "/assets/scenes/blackmarsh_legacy/conclave_gatehouse-v1.png",
    "loc.bml.scriptorium": "/assets/scenes/blackmarsh_legacy/ruined_scriptorium-v1.png",
    "loc.bml.barracks": "/assets/scenes/blackmarsh_legacy/ruined_scriptorium-v1.png",
    "loc.bml.sanctum": "/assets/scenes/blackmarsh_legacy/darkheart_sanctum-v1.png",
    "loc.bml.coven_landing": "/assets/scenes/blackmarsh_legacy/coven_island_shrine-v1.png",
    "loc.bml.coven_shrine": "/assets/scenes/blackmarsh_legacy/coven_island_shrine-v1.png",
}

LEGACY_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "mara": ("Mara Venn", "Temple of Thor", "/assets/blackmarsh/mara.png"),
    "ilvaren": ("Warden Ilvaren Sael", "Castle Blackmarsh Gate", "/assets/blackmarsh/undercastle/ilvaren.png"),
    "maren": ("Elder Maren Vael", "Atacyl's Surviving Coven", "/assets/sprites/portraits/coven_warlock/coven_warlock_portrait.png"),
    "wraith": ("Conclave Wraith", "Conclave Undead Garrison", "/assets/sprites/portraits/wraith/wraith_portrait.png"),
    "darkheart": ("Sir Autse Darkheart", "Conclave Wraith Commander", "/assets/sprites/portraits/darkheart_wraith/darkheart_wraith_portrait.png"),
}

LEGACY_LOCATION_NAMES: dict[str, str] = {
    "loc.bm.temple": "Temple of Thor (Castle Blackmarsh)",
    "loc.bmu.gate": "Castle Blackmarsh Gate",
    "loc.bm.inn": "The Scholar's Inn (Castle Blackmarsh)",
    "loc.bml.bluff_overlook": "Bluff Overlook (Sunlit Retreat)",
    "loc.bml.gatehouse": "Conclave Gatehouse",
    "loc.bml.scriptorium": "Ruined Scriptorium",
    "loc.bml.barracks": "Vaulted Barracks",
    "loc.bml.sanctum": "Darkheart's War-Sanctum",
    "loc.bml.coven_landing": "Marsh Island Jetty",
    "loc.bml.coven_shrine": "Coven Reed-Sanctuary",
}

_PORTRAIT_KEYS_BY_LOC: dict[str, list[str]] = {
    "loc.bm.temple": ["mara"],
    "loc.bmu.gate": ["ilvaren"],
    "loc.bml.coven_landing": ["maren"],
    "loc.bml.coven_shrine": ["maren"],
    "loc.bml.scriptorium": ["wraith"],
    "loc.bml.barracks": ["wraith"],
    "loc.bml.sanctum": ["darkheart", "wraith"],
}

LEGACY_ENCOUNTER_TITLES: dict[str, str] = {
    "encounter.bml.gatehouse": "Conclave Gatehouse Watch",
    "encounter.bml.scriptorium": "Ruined Scriptorium Wraith Outpost",
    "encounter.bml.barracks": "Vaulted Barracks Honor Guard",
    "encounter.bml.darkheart": "Darkheart's War-Sanctum",
    "encounter.bml.coven_shrine": "Atacyl's Surviving Coven",
}

_SHUTTER_ENCOUNTERS: dict[str, str] = {
    "shutter.bml.gatehouse": "encounter.bml.gatehouse",
    "shutter.bml.scriptorium": "encounter.bml.scriptorium",
    "shutter.bml.sanctum": "encounter.bml.darkheart",
}

_INTERIOR_SCOUT_LABELS: dict[str, str] = {
    "loc.bml.gatehouse": "Scout the Conclave Gatehouse",
    "loc.bml.scriptorium": "Scout the Ruined Scriptorium",
    "loc.bml.barracks": "Scout the Vaulted Barracks",
    "loc.bml.sanctum": "Scout Darkheart's War-Sanctum",
}

_LEGACY_CACHE_OFFERS: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "loc.bml.scriptorium",
        "encounter.bml.scriptorium",
        "cache.bml.scriptorium",
        "l1:cache_scriptorium",
        "Claim Scriptorium Cache (140 gp, Potion of Greater Healing)",
    ),
    (
        "loc.bml.sanctum",
        "encounter.bml.darkheart",
        "cache.bml.sanctum",
        "l1:cache_sanctum",
        "Claim Darkheart's War-Chest (360 gp, Spell Scroll of Greater Restoration)",
    ),
    (
        "loc.bml.coven_shrine",
        "encounter.bml.coven_shrine",
        "cache.bml.coven_chest",
        "l1:cache_coven_chest",
        "Claim Coven Ward-Chest (180 gp, Daylight & Greater Restoration Scrolls)",
    ),
)

LEGACY_SLICE1_ALLOWED_METHODS: frozenset[str] = frozenset({
    "offer_commission",
    "accept_commission",
    "travel",
    "observe_location",
    "operate_sun_shutter",
    "retreat_to_bluff_overlook",
    "take_rest",
    "temple_restore_max_hp",
    "buy_temple_counter_scroll",
    "coven_parley_pact",
    "coven_marsh_restoration",
    "activate_coven_ward_boon",
    "resolve_encounter",
    "collect_document",
    "collect_cache",
    "deliver_document",
    "settle_commission",
})


# ---------------------------------------------------------------------------
# Strict Command Parameter Schemas (Extra Forbidden, Zero Coercion)
# ---------------------------------------------------------------------------


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _LegacyHookableParams(_StrictParams):
    hub_hook_flag: StrictBool = Field(default=False, alias="_hub_hook")

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class _StartCombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


class _TravelParams(_LegacyHookableParams):
    destination: StrictStr = Field(min_length=1)


class _OperateSunShutterParams(_LegacyHookableParams):
    shutter_id: StrictStr = Field(min_length=1)
    hero_id: StrictStr = Field(min_length=1)
    method: Literal["athletics", "thieves_tools"]


class _TakeRestParams(_LegacyHookableParams):
    kind: Literal["short", "long"]


class _HeroIdParams(_LegacyHookableParams):
    hero_id: StrictStr = Field(min_length=1)


class _BuyScrollParams(_LegacyHookableParams):
    spell_id: StrictStr = Field(min_length=1)
    buyer_hero_id: StrictStr = Field(min_length=1)


class _EncounterIdParams(_LegacyHookableParams):
    encounter_id: StrictStr = Field(min_length=1)


class _ResolveEncounterParams(_LegacyHookableParams):
    encounter_id: StrictStr = Field(min_length=1)
    drain_by_hero: dict[StrictStr, NatInt] | None = None


class _CollectDocumentParams(_LegacyHookableParams):
    item_id: StrictStr = Field(min_length=1)
    hero_id: StrictStr = Field(min_length=1)


class _CollectCacheParams(_LegacyHookableParams):
    cache_id: StrictStr = Field(min_length=1)
    hero_id: StrictStr = Field(min_length=1)


class _DeliverDocumentParams(_LegacyHookableParams):
    item_id: StrictStr = Field(min_length=1)


class _SettleCommissionParams(_LegacyHookableParams):
    mode: Literal["full", "partial", "abandon"]


_LEGACY_PARAM_SCHEMAS: dict[str, type[_StrictParams]] = {
    "start_tactical_combat": _StartCombatParams,
    "offer_commission": _LegacyHookableParams,
    "accept_commission": _LegacyHookableParams,
    "travel": _TravelParams,
    "observe_location": _LegacyHookableParams,
    "operate_sun_shutter": _OperateSunShutterParams,
    "retreat_to_bluff_overlook": _LegacyHookableParams,
    "take_rest": _TakeRestParams,
    "temple_restore_max_hp": _HeroIdParams,
    "buy_temple_counter_scroll": _BuyScrollParams,
    "coven_parley_pact": _LegacyHookableParams,
    "coven_marsh_restoration": _HeroIdParams,
    "activate_coven_ward_boon": _EncounterIdParams,
    "resolve_encounter": _ResolveEncounterParams,
    "collect_document": _CollectDocumentParams,
    "collect_cache": _CollectCacheParams,
    "deliver_document": _DeliverDocumentParams,
    "settle_commission": _SettleCommissionParams,
}


# ---------------------------------------------------------------------------
# Internal Helpers (Zero Storage Coupling, Cloned Inputs Only)
# ---------------------------------------------------------------------------


def _ensure_ledgers(resources: ArcSharedResources) -> tuple[Any, Any]:
    k1 = resources.k1_factions.model_copy(deep=True)
    if not k1.standings:
        k1 = initialize_faction_ledger(
            BLACKMARSH_FACTIONS,
            BLACKMARSH_CORE_KNOWLEDGE,
            initially_known_factions={
                "faction.bm.rangers",
                "faction.bm.greywood_court",
                "faction.bm.temple_thor",
                "faction.bm.ostrobards",
            },
        )
    else:
        for fid, fdef in BLACKMARSH_FACTIONS.items():
            if fid not in k1.standings:
                rep = fdef.initial_reputation
                k1.standings[fid] = FactionStanding(
                    faction_id=fid,
                    reputation=rep,
                    tier=tier_for_reputation(rep),
                    known_to_party=(fid == "faction.bm.ostrobards"),
                )
        for kid in BLACKMARSH_CORE_KNOWLEDGE:
            if kid not in k1.knowledge:
                k1.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")

    k3 = resources.k3_travel.model_copy(deep=True)
    if not k3.clocks:
        all_clocks = {
            **BLACKMARSH_BORDERS_CLOCKS,
            **BLACKMARSH_RAVEN_CLOCKS,
            **BLACKMARSH_VASAN_CLOCKS,
            **BLACKMARSH_SMOKING_BAY_CLOCKS,
            **BLACKMARSH_OSTROBARD_CLOCKS,
        }
        seeded = initialize_travel_ledger(
            clocks=all_clocks,
            signals=BLACKMARSH_BORDERS_SIGNALS,
            large_forces=BLACKMARSH_BASELINE_LARGE_FORCES,
            initial_rations_days=6,
            initial_water_days=6,
        )
        seeded.supplies.rations_days = max(seeded.supplies.rations_days, k3.supplies.rations_days)
        seeded.supplies.water_days = max(seeded.supplies.water_days, k3.supplies.water_days)
        if k3.supplies.conjured_food_until_round is not None:
            seeded.supplies.conjured_food_until_round = k3.supplies.conjured_food_until_round
        if k3.supplies.conjured_water_until_round is not None:
            seeded.supplies.conjured_water_until_round = k3.supplies.conjured_water_until_round
        seeded.travel_log = list(k3.travel_log)
        k3 = seeded
    else:
        for cid, cspec in {
            **BLACKMARSH_RAVEN_CLOCKS,
            **BLACKMARSH_VASAN_CLOCKS,
            **BLACKMARSH_SMOKING_BAY_CLOCKS,
            **BLACKMARSH_OSTROBARD_CLOCKS,
        }.items():
            if cid not in k3.clocks:
                k3.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
        for fid, size in (
            ("force.bmr.bateaters_1911", 105),
            ("force.bmr.bloodcrushers_2207", 243),
            ("force.bmr.slaves_1807", 200),
            ("force.bmr.raven_1807", 158),
        ):
            if fid not in k3.large_forces:
                k3.large_forces[fid] = LargeForceState(force_id=fid, nominal_force_size=size)
        if "force.bm.1406.egil_fleet" not in k3.large_forces:
            k3.large_forces["force.bm.1406.egil_fleet"] = LargeForceState(
                force_id="force.bm.1406.egil_fleet",
                nominal_force_size=150,
                clock_id="clock.bm.1406.sunrise_raid",
            )
    return k1, k3


def _build_legacy_heroes(resources: ArcSharedResources) -> list[LegacyHeroState]:
    heroes: list[LegacyHeroState] = []
    for hid in sorted(resources.party_records):
        rec = resources.party_records[hid]
        unit = resources.party_units[hid]
        carried_ids = [s.id for s in rec.carried]
        heroes.append(
            LegacyHeroState(
                id=hid,
                name=rec.name,
                class_kit=unit.class_kit,
                level=max(1, min(12, unit.class_level)),
                hp=max(0, unit.hp),
                hp_max=max(0, unit.hp_max),
                hp_max_reduction=max(0, unit.hp_max_reduction),
                dead=bool(unit.dead),
                strength=unit.strength,
                dexterity=unit.dexterity,
                proficiency_bonus=unit.proficiency_bonus,
                athletics_proficient=("athletics" in rec.skills),
                thieves_tools_carried=("thieves_tools" in carried_ids),
                thieves_tools_proficient=("thieves_tools" in rec.tools),
                carried_items=carried_ids,
                xp=rec.xp,
            )
        )
    return heroes


def _create_fresh_session(resources: ArcSharedResources) -> LegacySlice1Session:
    k1, k3 = _ensure_ledgers(resources)
    lvl = max(1, min(12, max((u.class_level for u in resources.party_units.values()), default=5)))
    no_cleric = all(u.class_kit != "cleric" for u in resources.party_units.values())
    sess = LegacySlice1Session(
        party_level=lvl,
        party_gp=resources.party_gp,
        no_cleric=no_cleric,
        seed=918,
    )
    sess.rng = resources.rng
    sess.state.heroes = _build_legacy_heroes(resources)
    sess.state.clock_rounds = resources.elapsed_rounds
    if resources.location in {"loc.bm.temple", "loc.bmu.gate", "loc.bm.inn"}:
        sess.state.location = resources.location
    if k1.standings:
        sess.k1_factions = k1
    if k3.clocks:
        sess.k3_travel = k3
    return sess


def _load_session(snapshot: ArcSliceSnapshot, resources: ArcSharedResources) -> LegacySlice1Session | None:
    if not snapshot.snapshot_json:
        return None
    try:
        sess = LegacySlice1Session.from_snapshot_json(snapshot.snapshot_json)
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_legacy_snapshot:{exc}",
            code="corrupt_legacy_snapshot",
            arc="legacy",
        ) from exc
    k1, k3 = _ensure_ledgers(resources)
    sess.rng = resources.rng
    prev_carried = {h.id: list(h.carried_items) for h in sess.state.heroes}
    sess.state.gold_gp = resources.party_gp
    sess.state.clock_rounds = max(sess.state.clock_rounds, resources.elapsed_rounds)
    synced_heroes = _build_legacy_heroes(resources)
    for h in synced_heroes:
        extra = [item for item in prev_carried.get(h.id, []) if item not in h.carried_items]
        if extra:
            h.carried_items.extend(extra)
    sess.state.heroes = synced_heroes
    if k1.standings:
        sess.k1_factions = k1
    if k3.clocks:
        sess.k3_travel = k3
    return sess


def _portraits_for_legacy(ls: Any) -> list[dict[str, str]]:
    loc_id = ls.location
    out: list[dict[str, str]] = []
    for key in _PORTRAIT_KEYS_BY_LOC.get(loc_id, []):
        if key == "maren" and (
            ls.quest_coven == "hostile_resolved"
            or "encounter.bml.coven_shrine" in ls.resolved_encounters
        ):
            continue
        if key == "wraith" and (
            (loc_id == "loc.bml.scriptorium" and "encounter.bml.scriptorium" in ls.resolved_encounters)
            or (loc_id == "loc.bml.barracks" and "encounter.bml.barracks" in ls.resolved_encounters)
            or (loc_id == "loc.bml.sanctum" and "encounter.bml.darkheart" in ls.resolved_encounters)
        ):
            continue
        if key == "darkheart" and "encounter.bml.darkheart" in ls.resolved_encounters:
            continue
        name, role, url = LEGACY_PORTRAITS[key]
        out.append({"id": key, "name": name, "role": role, "url": url})
    return out


def _encounter_title(enc_id: str) -> str:
    if enc_id in LEGACY_ENCOUNTER_TITLES:
        return LEGACY_ENCOUNTER_TITLES[enc_id]
    if enc_id in ENCOUNTER_SPECS:
        return ENCOUNTER_SPECS[enc_id][1].replace("_", " ").title()
    return enc_id.split(".")[-1].replace("_", " ").title()


def _format_legacy_item_name(item_id: str) -> str:
    if item_id.startswith("spell_scroll:"):
        spell = item_id.split(":", 1)[1].replace("_", " ").title()
        return f"Spell Scroll ({spell})"
    if item_id == "potion_greater_healing":
        return "Potion of Greater Healing"
    return item_id.replace("_", " ").title()


def _format_legacy_command_messages(
    lsess: LegacySlice1Session,
    method: str,
    params: dict[str, Any],
    res: Any,
) -> list[str]:
    hero_names = {h.id: h.name for h in lsess.state.heroes}
    if method == "operate_sun_shutter":
        d = res.details
        hero_name = d.get("hero_name") or hero_names.get(params.get("hero_id", ""), "Hero")
        method_label = "Thieves' Tools" if d.get("method", params.get("method")) == "thieves_tools" else "Athletics"
        roll = d.get("roll")
        bonus = int(d.get("bonus", 0))
        total = d.get("total")
        dc = d.get("dc")
        signed = f"+ {bonus}" if bonus >= 0 else f"- {abs(bonus)}"
        if d.get("succeeded"):
            return [
                f"{hero_name} wrenches open the sun-shutter ({method_label}: rolled {roll} {signed} = {total} vs DC {dc}). Daylight floods the room."
            ]
        return [
            f"{hero_name} fails to open the sun-shutter ({method_label}: rolled {roll} {signed} = {total} vs DC {dc}). Another hero may try, or take a Short Rest at Bluff Overlook before retrying."
        ]
    if method == "retreat_to_bluff_overlook":
        return ["The party withdraws safely to the sunlit Bluff Overlook.", lsess.current_description()]
    if method == "temple_restore_max_hp":
        hero_name = hero_names.get(res.details.get("hero_id", ""), "The hero")
        restored = res.details.get("hp_max_restored", 0)
        return [
            f"Temple priests cast Greater Restoration on {hero_name}, restoring {restored} maximum Hit Points for {TEMPLE_RESTORATION_GP} gp."
        ]
    if method == "coven_marsh_restoration":
        hero_name = hero_names.get(res.details.get("hero_id", ""), "The hero")
        restored = res.details.get("hp_max_restored", 0)
        return [
            f"Elder Maren performs Marsh Restoration on {hero_name}, restoring {restored} maximum Hit Points for {COVEN_RESTORATION_GP} gp."
        ]
    if method == "activate_coven_ward_boon":
        title = _encounter_title(str(res.details.get("ward_active_for", params.get("encounter_id", ""))))
        return [
            f"Elder Maren's Marsh-Ward Charm is active for {title}, shielding the party from Life Drain."
        ]
    if method == "collect_cache":
        hero_name = hero_names.get(params.get("hero_id", ""), "The party")
        items = [_format_legacy_item_name(it) for it in res.details.get("items", ())]
        loot = [f"{res.gold_delta} gp"] if res.gold_delta else []
        loot.extend(items)
        return [f"{hero_name} claims the hidden cache: {', '.join(loot)}."]
    if method == "take_rest":
        if params.get("kind") == "short":
            return ["The party takes a Short Rest, recovering Hit Points and resetting sun-shutter cooldowns."]
        restored_total = int(res.details.get("hp_max_restored", 0))
        extra = f" and restoring {restored_total} drained maximum Hit Points" if restored_total > 0 else ""
        return [
            f"The party completes a Long Rest at The Scholar's Inn ({INN_LONG_REST_GP} gp), restoring Hit Points and spell slots{extra}."
        ]
    if method == "buy_temple_counter_scroll":
        buyer_name = hero_names.get(res.details.get("buyer_hero_id", ""), "The party")
        spell_label = str(params.get("spell_id", "")).replace("_", " ").title()
        return [f"{buyer_name} buys a Spell Scroll ({spell_label}) for {abs(res.gold_delta)} gp."]
    if method == "resolve_encounter":
        enc_id = str(res.details.get("encounter_id", params.get("encounter_id", "")))
        title = _encounter_title(enc_id)
        summary = f"Victory in {title}! Earned {res.xp_awarded:,} party XP."
        if res.details.get("ward_protected"):
            summary += " Elder Maren's Marsh-Ward Charm shielded the party from Life Drain."
        return [summary, lsess.current_description()]
    return [row["text"] for row in lsess.resolve_texts(res.text_ids)] or [lsess.current_description()]


def _action_dict(
    *,
    id: str,
    label: str,
    arc: str,
    method: str,
    params: dict[str, Any] | None = None,
    detail: str | None = None,
    enabled: bool = True,
    reason: str | None = None,
    category: str = "action",
    variant: str = "default",
) -> dict[str, Any]:
    return {
        "id": id,
        "label": label,
        "detail": detail,
        "arc": arc,
        "method": method,
        "params": params or {},
        "enabled": enabled,
        "reason": reason,
        "category": category,
        "variant": variant,
    }


def _build_legacy_view_dict(lsess: LegacySlice1Session, messages: list[str]) -> dict[str, Any]:
    ls = lsess.state
    loc_id = ls.location
    living = [h for h in ls.heroes if h.is_living()]
    hero_ids = [h.id for h in living]
    lead_hero = hero_ids[0] if hero_ids else ls.heroes[0].id

    shutters: list[dict[str, Any]] = []
    for sid, (sloc, base_dc, intel_dc) in SUN_SHUTTERS.items():
        dc = intel_dc if ls.fact_coven_intel else base_dc
        on_cd = [h.name for h in ls.heroes if f"{sid}:{h.id}" in ls.shutter_cooldowns]
        shutters.append({
            "shutter_id": sid,
            "location": sloc,
            "opened": sid in ls.open_shutters,
            "dc": dc,
            "heroes_on_cooldown": on_cd,
        })

    scroll_shop: list[dict[str, Any]] = []
    for sp_id, (price, _) in TEMPLE_SCROLL_STOCK.items():
        stock = ls.temple_scroll_stock.get(sp_id, 0)
        eligible = [h.name for h in ls.heroes if h.is_living() and scroll_legal_for_class(h.class_kit, sp_id)]
        scroll_shop.append({
            "spell_id": sp_id,
            "label": sp_id.replace("_", " ").title(),
            "price_gp": price,
            "stock": stock,
            "eligible_heroes": eligible,
        })

    restoration_needed = [
        {
            "id": h.id,
            "name": h.name,
            "hp": h.hp,
            "hp_max": h.hp_max,
            "hp_max_reduction": h.hp_max_reduction,
        }
        for h in ls.heroes
        if h.is_living() and h.hp_max_reduction > 0
    ]

    local_exits: list[dict[str, Any]] = []
    for (a, b), (rounds, gtype, gid) in ROUTE_EDGES.items():
        dest = b if a == loc_id else a if b == loc_id else None
        if dest is None:
            continue
        enabled = True
        reason = None
        if gtype == "fact" and gid == "fact.bml.conclave_admitted" and not ls.fact_conclave_admitted:
            enabled = False
            reason = "Accept Mara Venn's commission at Temple of Thor first."
        elif gtype == "encounter" and gid and gid not in ls.resolved_encounters:
            enabled = False
            reason = f"Clear {gid.split('.')[-1].replace('_', ' ').title()} first."
        hrs = rounds / 600.0
        dur_label = f"{int(hrs)} hr" if hrs >= 1 else f"{rounds // 10} min"
        local_exits.append(
            _action_dict(
                id=f"leg_travel:{dest}",
                label=f"Travel to {LEGACY_LOCATION_NAMES.get(dest, dest)} ({dur_label})",
                arc="legacy",
                method="travel",
                params={"destination": dest},
                enabled=enabled,
                reason=reason,
                category="travel",
                variant="travel",
            )
        )

    actions: list[dict[str, Any]] = []
    if loc_id == "loc.bm.temple":
        if ls.quest_conclave == "unavailable":
            actions.append(_action_dict(id="l1:offer", label="Speak with Mara Venn about Darkheart's Conclave", arc="legacy", method="offer_commission", variant="primary"))
        elif ls.quest_conclave == "offered":
            actions.append(_action_dict(id="l1:accept", label="Accept Mara Venn's Bluff Conclave & Marsh Coven Commission", arc="legacy", method="accept_commission", variant="primary"))
        elif ls.quest_conclave == "active" and "encounter.bml.darkheart" in ls.resolved_encounters:
            actions.append(_action_dict(id="l1:settle_full", label="Settle Conclave Commission with Mara Venn (+4,000 XP, 450 gp)", arc="legacy", method="settle_commission", params={"mode": "full"}, variant="primary"))
        elif (
            ls.quest_conclave == "active"
            and "observation.bml.bluff_overlook" in ls.observations
            and (
                bool(
                    ls.observations
                    & {
                        "observation.bml.gatehouse",
                        "observation.bml.scriptorium",
                        "observation.bml.barracks",
                        "observation.bml.sanctum",
                    }
                )
                or ls.fact_coven_intel
            )
        ):
            actions.append(_action_dict(id="l1:settle_partial", label="File Partial Reconnaissance Report with Mara Venn", arc="legacy", method="settle_commission", params={"mode": "partial"}))
        for row in restoration_needed:
            actions.append(
                _action_dict(
                    id=f"l1:temple_restore:{row['id']}",
                    label=f"Temple Greater Restoration for {row['name']} (-{row['hp_max_reduction']} Max HP) — {TEMPLE_RESTORATION_GP} gp",
                    arc="legacy",
                    method="temple_restore_max_hp",
                    params={"hero_id": row["id"]},
                    enabled=ls.gold_gp >= TEMPLE_RESTORATION_GP,
                    reason=f"Requires {TEMPLE_RESTORATION_GP} gp." if ls.gold_gp < TEMPLE_RESTORATION_GP else None,
                    category="restoration",
                    variant="primary",
                )
            )
        for srow in scroll_shop:
            if srow["stock"] <= 0:
                continue
            legal_hero = next((h for h in ls.heroes if h.is_living() and scroll_legal_for_class(h.class_kit, srow["spell_id"])), None)
            buyer_id = legal_hero.id if legal_hero else lead_hero
            actions.append(
                _action_dict(
                    id=f"l1:scroll:{srow['spell_id']}",
                    label=f"Buy Spell Scroll ({srow['label']}) — {srow['price_gp']} gp ({srow['stock']} left)",
                    detail=(f"Eligible casters: {', '.join(srow['eligible_heroes'])}" if srow["eligible_heroes"] else "No party member can cast this spell from a scroll."),
                    arc="legacy",
                    method="buy_temple_counter_scroll",
                    params={"spell_id": srow["spell_id"], "buyer_hero_id": buyer_id},
                    enabled=ls.gold_gp >= srow["price_gp"],
                    reason=f"Requires {srow['price_gp']} gp." if ls.gold_gp < srow["price_gp"] else None,
                    category="scroll_shop",
                )
            )
    if loc_id == "loc.bm.inn":
        actions.append(
            _action_dict(
                id="l1:inn_long_rest",
                label=f"Long Rest at Scholar's Inn ({INN_LONG_REST_GP} gp · Restores Max HP & Slots)",
                arc="legacy",
                method="take_rest",
                params={"kind": "long"},
                enabled=ls.gold_gp >= INN_LONG_REST_GP,
                reason=f"Requires {INN_LONG_REST_GP} gp." if ls.gold_gp < INN_LONG_REST_GP else None,
                category="rest",
                variant="primary",
            )
        )
    if loc_id == "loc.bmu.gate":
        if (
            "item.bml.conclave_ledger" in ls.collected_items
            and ls.quest_ledger != "delivered"
            and any("item.bml.conclave_ledger" in h.carried_items for h in living)
        ):
            actions.append(_action_dict(id="l1:deliver_ledger", label="Deliver Bright Empire Ledger to Warden Ilvaren (+1,200 XP)", arc="legacy", method="deliver_document", params={"item_id": "item.bml.conclave_ledger"}, variant="primary"))
        if (
            "item.bml.darkheart_orders" in ls.collected_items
            and ls.quest_orders != "delivered"
            and any("item.bml.darkheart_orders" in h.carried_items for h in living)
        ):
            actions.append(_action_dict(id="l1:deliver_orders", label="Deliver Darkheart's War-Orders & Refute Rumor 13 (+1,600 XP)", arc="legacy", method="deliver_document", params={"item_id": "item.bml.darkheart_orders"}, variant="primary"))

    if loc_id == "loc.bml.bluff_overlook":
        if "observation.bml.bluff_overlook" not in ls.observations:
            actions.append(_action_dict(id="l1:observe", label="Scout the Conclave Bluff & Sun-Shutter Rooflines", arc="legacy", method="observe_location", variant="primary"))
        actions.append(_action_dict(id="l1:bluff_short_rest", label="Sunlit Short Rest at Bluff Overlook (Resets Sun-Shutter Cooldowns)", arc="legacy", method="take_rest", params={"kind": "short"}, category="rest", variant="primary"))

    if loc_id in _INTERIOR_SCOUT_LABELS:
        obs_id = f"observation.bml.{loc_id.split('.')[-1]}"
        if obs_id not in ls.observations:
            actions.append(
                _action_dict(
                    id=f"l1:observe:{loc_id.split('.')[-1]}",
                    label=_INTERIOR_SCOUT_LABELS[loc_id],
                    arc="legacy",
                    method="observe_location",
                    variant="primary",
                )
            )

    if loc_id == "loc.bml.coven_shrine":
        if ls.quest_coven not in {"allied", "hostile_resolved"}:
            actions.append(_action_dict(id="l1:parley", label="Parley with Elder Maren Vael — Coven Pact & Marsh-Ward Charm (+2,000 XP)", arc="legacy", method="coven_parley_pact", variant="primary"))
            actions.append(_action_dict(id="l1:combat_coven", label="Confront the Surviving Coven (2,000 XP)", arc="legacy", method="start_tactical_combat", params={"encounter_id": "encounter.bml.coven_shrine"}, variant="combat"))
        elif ls.quest_coven == "allied":
            for row in restoration_needed:
                actions.append(
                    _action_dict(
                        id=f"l1:coven_restore:{row['id']}",
                        label=f"Elder Maren's Marsh Restoration for {row['name']} — {COVEN_RESTORATION_GP} gp",
                        arc="legacy",
                        method="coven_marsh_restoration",
                        params={"hero_id": row["id"]},
                        enabled=ls.gold_gp >= COVEN_RESTORATION_GP,
                        reason=f"Requires {COVEN_RESTORATION_GP} gp." if ls.gold_gp < COVEN_RESTORATION_GP else None,
                        category="restoration",
                        variant="primary",
                    )
                )

    for sid, (sloc, base_dc, intel_dc) in SUN_SHUTTERS.items():
        if (
            sloc == loc_id
            and sid not in ls.open_shutters
            and _SHUTTER_ENCOUNTERS.get(sid) not in ls.resolved_encounters
        ):
            dc = intel_dc if ls.fact_coven_intel else base_dc
            for h in ls.heroes:
                if not h.is_living():
                    continue
                on_cd = f"{sid}:{h.id}" in ls.shutter_cooldowns
                method_choice = "thieves_tools" if h.thieves_tools_carried else "athletics"
                actions.append(
                    _action_dict(
                        id=f"l1:shutter:{sid}:{h.id}",
                        label=f"Open Sun-Shutter ({method_choice.replace('_', ' ').title()} DC {dc}) — {h.name}",
                        arc="legacy",
                        method="operate_sun_shutter",
                        params={"shutter_id": sid, "hero_id": h.id, "method": method_choice},
                        enabled=not on_cd,
                        reason="Attempted already — Short Rest at Bluff Overlook resets cooldown." if on_cd else None,
                        category="shutter",
                        variant="primary",
                    )
                )

    for eid, (eloc, bkey, _) in ENCOUNTER_SPECS.items():
        if eloc == loc_id and eid != "encounter.bml.coven_shrine" and eid not in ls.resolved_encounters:
            if (
                eid in {"encounter.bml.scriptorium", "encounter.bml.barracks", "encounter.bml.darkheart"}
                and ls.fact_coven_ward_boon
                and not ls.fact_coven_ward_consumed
                and ls.active_ward_encounter is None
            ):
                actions.append(
                    _action_dict(
                        id=f"l1:ward:{eid}",
                        label=f"Activate Coven Marsh-Ward Charm for {bkey.replace('_', ' ').title()} (Blocks Max-HP Drain)",
                        arc="legacy",
                        method="activate_coven_ward_boon",
                        params={"encounter_id": eid},
                        category="ward",
                        variant="primary",
                    )
                )
            actions.append(
                _action_dict(
                    id=f"l1:combat:{eid}",
                    label=f"Engage {bkey.replace('_', ' ').title()}",
                    detail="Life Drain reduces maximum Hit Points; open roof shutters or bring sunlight to weaken the undead.",
                    arc="legacy",
                    method="start_tactical_combat",
                    params={"encounter_id": eid},
                    category="combat",
                    variant="combat",
                )
            )
            actions.append(
                _action_dict(
                    id=f"l1:quick:{eid}",
                    label=f"Resolve {bkey.replace('_', ' ').title()} (Prepared Counterplay)",
                    arc="legacy",
                    method="resolve_encounter",
                    params={"encounter_id": eid},
                    category="combat",
                )
            )

    if loc_id == "loc.bml.scriptorium" and "encounter.bml.scriptorium" in ls.resolved_encounters and "item.bml.conclave_ledger" not in ls.collected_items:
        actions.append(_action_dict(id="l1:doc_ledger", label="Collect Bright Empire Ledger", arc="legacy", method="collect_document", params={"item_id": "item.bml.conclave_ledger", "hero_id": lead_hero}, variant="primary"))
    if loc_id == "loc.bml.sanctum" and "encounter.bml.darkheart" in ls.resolved_encounters and "item.bml.darkheart_orders" not in ls.collected_items:
        actions.append(_action_dict(id="l1:doc_orders", label="Recover Darkheart's War-Orders (Refutes Rumor 13)", arc="legacy", method="collect_document", params={"item_id": "item.bml.darkheart_orders", "hero_id": lead_hero}, variant="primary"))
    for cache_loc, req_enc, cache_id, act_id, label in _LEGACY_CACHE_OFFERS:
        if loc_id == cache_loc and req_enc in ls.resolved_encounters and cache_id not in ls.collected_caches:
            actions.append(
                _action_dict(
                    id=act_id,
                    label=label,
                    arc="legacy",
                    method="collect_cache",
                    params={"cache_id": cache_id, "hero_id": lead_hero},
                    variant="primary",
                )
            )
    if loc_id in {"loc.bml.gatehouse", "loc.bml.scriptorium", "loc.bml.barracks", "loc.bml.sanctum"}:
        actions.append(_action_dict(id="l1:retreat_bluff", label="Safe Sunlit Retreat to Bluff Overlook", arc="legacy", method="retreat_to_bluff_overlook", category="retreat", variant="warning"))

    r13_entry = lsess.k1_factions.knowledge.get("rumor.bm.13")
    r13_status = "refuted_false" if ls.fact_rumor13_refuted else (r13_entry.status if r13_entry else "unheard")

    return {
        "location_id": loc_id,
        "location_name": LEGACY_LOCATION_NAMES.get(loc_id, loc_id),
        "description": lsess.current_description(),
        "scene_url": LEGACY_SCENES.get(loc_id, LEGACY_MAP_URL),
        "map_url": LEGACY_MAP_URL,
        "portraits": _portraits_for_legacy(ls),
        "party_xp": ls.party_xp_earned,
        "party_gp": ls.gold_gp,
        "clock_rounds": ls.clock_rounds,
        "quests": {
            "quest.bml.conclave": ls.quest_conclave,
            "quest.bml.coven": ls.quest_coven,
            "quest.bml.ledger": ls.quest_ledger,
            "quest.bml.orders": ls.quest_orders,
        },
        "encounters": {eid: ("resolved" if eid in ls.resolved_encounters else "unresolved") for eid in ENCOUNTER_SPECS},
        "rumor13_status": r13_status,
        "coven_ward_boon": ls.fact_coven_ward_boon,
        "coven_ward_consumed": ls.fact_coven_ward_consumed,
        "active_ward_encounter": ls.active_ward_encounter,
        "shutters": shutters,
        "scroll_shop": scroll_shop,
        "restoration_needed_heroes": restoration_needed,
        "local_exits": local_exits,
        "actions": actions,
        "messages": list(messages[-4:]),
    }


# ---------------------------------------------------------------------------
# LegacyArcAdapter (Implements `RegionalArcAdapter`)
# ---------------------------------------------------------------------------


class LegacyArcAdapter:
    """Typed `RegionalArcAdapter` implementation for Atacyl's Legacy (Slice 1)."""

    descriptor = ArcAdapterDescriptor(
        arc="legacy",
        supported_slices=("slice1",),
        entry_methods=("enter_legacy",),
        slice2_advance_methods=(),
        combat_launch_method="start_tactical_combat",
        method_aliases={},
        allowed_methods_by_slice={
            "slice1": frozenset(LEGACY_SLICE1_ALLOWED_METHODS | {"start_tactical_combat"}),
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
            arc="legacy",
            method=request.method,
            code_prefix="destructive_legacy_transition_rejected",
        )
        if request.advance_slice2 or (request.requested_slice is not None and request.requested_slice != "slice1"):
            raise ArcInvalidParamsError(
                f"invalid_legacy_slice:{request.requested_slice!r}",
                code="invalid_legacy_slice",
                arc="legacy",
                method=request.method,
            )
        if request.params:
            extra = sorted(request.params)
            raise ArcInvalidParamsError(
                f"unexpected_legacy_entry_params:{','.join(extra)}",
                code="unexpected_legacy_entry_params",
                arc="legacy",
                method=request.method,
            )

        was_present = bool(snapshot.snapshot_json)
        lsess = _load_session(snapshot, resources) if was_present else _create_fresh_session(resources)
        assert lsess is not None
        sync_legacy_to_schema13_k1(lsess.state, lsess.k1_factions, current_round=resources.elapsed_rounds)
        messages = [lsess.current_description()]
        staged = ArcSliceSnapshot(
            arc="legacy",
            slice="slice1",
            snapshot_json=lsess.dump_snapshot_json(),
            messages=messages,
        )
        return ArcEntryOutcome(
            arc="legacy",
            effective_slice="slice1",
            transition="resumed" if was_present else "fresh",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                k1_factions=lsess.k1_factions.model_copy(deep=True),
                k3_travel=lsess.k3_travel.model_copy(deep=True),
            ),
            messages=list(messages),
            rng_state=lsess.rng.getstate(),
        )

    def resume(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcResumeRequest,
    ) -> ArcResumeOutcome:
        if request.requested_slice is not None and request.requested_slice != "slice1":
            raise ArcInvalidParamsError(
                f"invalid_legacy_slice:{request.requested_slice!r}",
                code="invalid_legacy_slice",
                arc="legacy",
                method="resume",
            )
        if snapshot.snapshot_json is None:
            if snapshot.slice is not None and request.strict:
                raise ArcCorruptStateError(
                    f"missing_stored_legacy_snapshot:{snapshot.slice!r}",
                    code="missing_stored_legacy_snapshot",
                    arc="legacy",
                )
            return ArcResumeOutcome(
                arc="legacy",
                present=False,
                staged_snapshot=snapshot.model_copy(deep=True),
            )
        lsess = _load_session(snapshot, resources)
        assert lsess is not None
        staged = ArcSliceSnapshot(
            arc="legacy",
            slice="slice1",
            snapshot_json=lsess.dump_snapshot_json(),
            messages=list(snapshot.messages),
        )
        return ArcResumeOutcome(
            arc="legacy",
            present=True,
            effective_slice="slice1",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                k1_factions=lsess.k1_factions.model_copy(deep=True),
                k3_travel=lsess.k3_travel.model_copy(deep=True),
            ),
            messages=list(staged.messages),
        )

    def validate_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ValidatedArcCommand:
        allowed = self.descriptor.allowed_methods_by_slice["slice1"]
        if request.method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_legacy_action:{request.method}",
                code="unknown_legacy_action",
                arc="legacy",
                method=request.method,
            )
        reject_destructive_params(
            request.params,
            arc="legacy",
            method=request.method,
            code_prefix="destructive_legacy_transition_rejected",
        )
        schema = _LEGACY_PARAM_SCHEMAS[request.method]
        validated = validate_typed_params(
            schema,
            request.params,
            arc="legacy",
            method=request.method,
            code_prefix="invalid_legacy_params",
        )
        normalized = validated.model_dump()
        hook_flag = bool(request.hub_hook or normalized.pop("hub_hook_flag", False))
        return ValidatedArcCommand(
            arc="legacy",
            method=request.method,
            canonical_method=request.method,
            params=normalized,
            hub_hook=hook_flag,
            is_combat_launch=(request.method == self.descriptor.combat_launch_method),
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
                arc="legacy",
                method=request.method,
                activate_arc=setup_out.activate_arc,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
                rng_state=setup_out.rng_state,
            )

        lsess = _load_session(snapshot, resources)
        if lsess is None:
            lsess = _create_fresh_session(resources)
        is_hub_hook = validated.hub_hook
        if is_hub_hook and resources.location in {"loc.bm.temple", "loc.bmu.gate", "loc.bm.inn"}:
            lsess.state.location = resources.location

        gp_before = lsess.state.gold_gp
        heroes_before = {
            lhero.id: (lhero.hp, lhero.hp_max, lhero.hp_max_reduction, lhero.dead)
            for lhero in lsess.state.heroes
        }
        try:
            res = getattr(lsess, validated.canonical_method)(**validated.params)
        except ValueError as exc:
            raise ArcTransitionRejectedError(
                str(exc),
                arc="legacy",
                method=request.method,
            ) from exc

        hero_updates: dict[str, ArcHeroDelta] = {}
        for lhero in lsess.state.heroes:
            if lhero.id not in resources.party_units or lhero.id not in resources.party_records:
                continue
            prev = heroes_before.get(lhero.id)
            after = (lhero.hp, lhero.hp_max, lhero.hp_max_reduction, lhero.dead)
            if prev != after:
                hero_updates[lhero.id] = ArcHeroDelta(
                    hp=lhero.hp if prev is None or lhero.hp != prev[0] else None,
                    hp_max=lhero.hp_max if prev is None or lhero.hp_max != prev[1] else None,
                    hp_max_reduction=(
                        lhero.hp_max_reduction if prev is None or lhero.hp_max_reduction != prev[2] else None
                    ),
                    dead=lhero.dead if prev is None or lhero.dead != prev[3] else None,
                )

        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        if validated.canonical_method == "take_rest":
            if validated.params.get("kind") == "long":
                rest_recovery = "long"
                update_last_rest_round = True
            elif validated.params.get("kind") == "short":
                rest_recovery = "short"

        messages = _format_legacy_command_messages(
            lsess,
            validated.canonical_method,
            validated.params,
            res,
        )
        activate_arc = (not is_hub_hook) or (
            validated.canonical_method == "travel" and lsess.state.location.startswith("loc.bml.")
        )
        staged = ArcSliceSnapshot(
            arc="legacy",
            slice="slice1",
            snapshot_json=lsess.dump_snapshot_json(),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="legacy",
            method=request.method,
            activate_arc=activate_arc,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=max(0, int(res.xp_awarded)),
                gold_gp_delta=lsess.state.gold_gp - gp_before,
                sync_gold=True,
                elapsed_rounds_delta=max(0, int(res.clock_delta)),
                rest_recovery=rest_recovery,
                update_last_rest_round=update_last_rest_round,
                hero_updates=hero_updates,
                k1_factions=lsess.k1_factions.model_copy(deep=True),
                k3_travel=lsess.k3_travel.model_copy(deep=True),
                work_notes=list(messages) if is_hub_hook else [],
            ),
            messages=list(messages),
            rng_state=lsess.rng.getstate(),
        )

    def project_view(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcProjectionRequest,
    ) -> ArcProjectionOutcome:
        lsess = _load_session(snapshot, resources) if snapshot.snapshot_json else None
        started = bool(snapshot.snapshot_json)
        available_options = [
            ArcProjectedOption(
                id="blackmarsh_legacy_slice1",
                arc="legacy",
                slice="slice1",
                title="Atacyl's Legacy — Darkheart's Conclave & Marsh Coven",
                subtitle="Sun-Shutter Tactics, Undead Garrison, Coven Pact & Rumor 13",
                level_band=[5, 8],
                map_url=LEGACY_MAP_URL,
                started=started,
                active=(request.active_arc == "legacy"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_legacy",
                    params={},
                ),
            )
        ]

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none":
            if resources.location == "loc.bm.temple":
                probe_leg = lsess or _create_fresh_session(resources)
                if probe_leg.state.quest_conclave == "unavailable":
                    hub_hooks.append(
                        ArcProjectedAction(
                            id="hub:legacy:offer",
                            label="Mara Venn — Atacyl's Legacy (Bluff Conclave Commission, Levels 5–8)",
                            detail="Investigate Sir Autse Darkheart's bluff conclave and the marsh island coven.",
                            arc="legacy",
                            method="offer_commission",
                            params={"_hub_hook": True},
                            variant="primary",
                        )
                    )
                elif probe_leg.state.quest_conclave == "offered":
                    hub_hooks.append(
                        ArcProjectedAction(
                            id="hub:legacy:accept",
                            label="Mara Venn — Accept Bluff Conclave & Marsh Coven Commission",
                            arc="legacy",
                            method="accept_commission",
                            params={"_hub_hook": True},
                            variant="primary",
                        )
                    )
                else:
                    hub_hooks.append(
                        ArcProjectedAction(
                            id="hub:legacy:open",
                            label="Open Atacyl's Legacy (Bluff Conclave, Marsh Coven & Temple Services)",
                            arc="hub",
                            method="enter_legacy",
                            variant="primary",
                        )
                    )
                for hid in sorted(resources.party_units):
                    u = resources.party_units[hid]
                    if not getattr(u, "dead", False) and getattr(u, "hp_max_reduction", 0) > 0:
                        rec_name = getattr(resources.party_records.get(hid), "name", hid)
                        hub_hooks.append(
                            ArcProjectedAction(
                                id=f"hub:legacy:restore:{hid}",
                                label=f"Mara Venn — Greater Restoration for {rec_name} ({TEMPLE_RESTORATION_GP} gp)",
                                arc="legacy",
                                method="temple_restore_max_hp",
                                params={"hero_id": hid, "_hub_hook": True},
                                enabled=resources.party_gp >= TEMPLE_RESTORATION_GP,
                                reason=(
                                    f"Requires {TEMPLE_RESTORATION_GP} gp."
                                    if resources.party_gp < TEMPLE_RESTORATION_GP
                                    else None
                                ),
                                category="restoration",
                            )
                        )
            if resources.location == "loc.bmu.gate":
                if lsess is not None:
                    hub_hooks.append(
                        ArcProjectedAction(
                            id="hub:legacy:ilvaren",
                            label="Warden Ilvaren — Atacyl's Legacy Debrief & Rumor 13 Refutation",
                            arc="hub",
                            method="enter_legacy",
                            variant="primary",
                        )
                    )
                else:
                    hub_hooks.append(
                        ArcProjectedAction(
                            id="hub:legacy:gate_enter",
                            label="Atacyl's Legacy (Bluff Conclave & Marsh Coven, Levels 5–8)",
                            arc="hub",
                            method="enter_legacy",
                        )
                    )

        arc_view = _build_legacy_view_dict(lsess, list(snapshot.messages)) if lsess is not None else None
        return ArcProjectionOutcome(
            arc="legacy",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=False,
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        lsess = _load_session(snapshot, resources)
        if lsess is None:
            lsess = _create_fresh_session(resources)

        enc_id = request.encounter_id
        if enc_id not in ENCOUNTER_SPECS:
            raise ArcTransitionRejectedError(
                f"unknown_legacy_encounter:{enc_id}",
                code="unknown_legacy_encounter",
                arc="legacy",
                method="start_tactical_combat",
            )
        if enc_id in lsess.state.resolved_encounters:
            raise ArcTransitionRejectedError(
                "encounter_already_resolved",
                code="encounter_already_resolved",
                arc="legacy",
                method="start_tactical_combat",
            )
        enc_loc, balance_key, _ = ENCOUNTER_SPECS[enc_id]
        if lsess.state.location != enc_loc:
            raise ArcTransitionRejectedError(
                f"not_at_encounter_location:{enc_loc}",
                code="not_at_encounter_location",
                arc="legacy",
                method="start_tactical_combat",
            )

        shutter_for_loc = next((sid for sid, (sloc, _, _) in SUN_SHUTTERS.items() if sloc == enc_loc), None)
        sunlight_on = bool(shutter_for_loc and shutter_for_loc in lsess.state.open_shutters)
        ward_on = lsess.state.active_ward_encounter == enc_id
        roster = SLICE1_ENCOUNTERS[balance_key]
        combatant_specs = [
            ArcCombatantSpec(
                actor_id=f"{balance_key}_{cid}_{i + 1}",
                name=resolve_legacy_creature(cid).srd_ref + (f" {i + 1}" if roster.count(cid) > 1 else ""),
                creature_ref=cid,
            )
            for i, cid in enumerate(roster)
        ]
        title = _encounter_title(enc_id)
        can_retreat_bluff = enc_loc.startswith("loc.bml.") and enc_loc != "loc.bml.coven_shrine"
        staged = ArcSliceSnapshot(
            arc="legacy",
            slice="slice1",
            snapshot_json=lsess.dump_snapshot_json(),
            messages=list(snapshot.messages),
        )
        return ArcCombatSetupOutcome(
            arc="legacy",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(),
            combat_setup=ArcCombatSetup(
                arc="legacy",
                encounter_id=enc_id,
                title=title,
                combatant_specs=combatant_specs,
                sunlight_active=sunlight_on,
                coven_ward_active=ward_on,
                can_retreat_bluff=can_retreat_bluff,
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
        if not result.won:
            note = f"Defeated in {result.title}. The party regroups safely to prepare another approach."
            staged = ArcSliceSnapshot(
                arc="legacy",
                slice=snapshot.slice or ("slice1" if snapshot.snapshot_json else None),
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="legacy",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        lsess = _load_session(snapshot, resources)
        if lsess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="legacy",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="legacy",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                ),
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        xp_before = lsess.state.party_xp_earned
        gp_before = lsess.state.gold_gp
        try:
            res = lsess.resolve_encounter(result.encounter_id)
        except ValueError as exc:
            raise ArcTransitionRejectedError(
                str(exc),
                arc="legacy",
                method="settle_combat",
            ) from exc

        xp_delta = max(0, lsess.state.party_xp_earned - xp_before)
        gp_delta = lsess.state.gold_gp - gp_before
        summary = f"Victory in {result.title}! Earned {res.xp_awarded:,} party XP."
        if res.details.get("ward_protected"):
            summary += " Elder Maren's Marsh-Ward Charm shielded the party from Life Drain."
        messages = [summary, lsess.current_description()]
        staged = ArcSliceSnapshot(
            arc="legacy",
            slice="slice1",
            snapshot_json=lsess.dump_snapshot_json(),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="legacy",
            outcome_kind="victory",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                recover_all_downed_to_1hp=True,
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=max(0, int(res.clock_delta)),
                k1_factions=lsess.k1_factions.model_copy(deep=True),
                k3_travel=lsess.k3_travel.model_copy(deep=True),
            ),
            messages=list(messages),
            rng_state=lsess.rng.getstate(),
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
                arc="legacy",
                method="retreat",
            )
        lsess = _load_session(snapshot, resources)
        if lsess is None:
            raise ArcTransitionRejectedError(
                "legacy_session_not_initialized",
                code="legacy_session_not_initialized",
                arc="legacy",
                method="retreat",
            )
        if result.can_retreat_bluff:
            try:
                res = lsess.retreat_to_bluff_overlook()
            except ValueError as exc:
                raise ArcTransitionRejectedError(
                    str(exc),
                    arc="legacy",
                    method="retreat",
                ) from exc
            messages = ["The party withdraws safely to the sunlit Bluff Overlook.", lsess.current_description()]
            clock_delta = max(0, int(res.clock_delta))
            recover_downed = False
        else:
            lsess.state.location = "loc.bml.coven_landing"
            lsess.state.clock_rounds += 10
            lsess.state.active_ward_encounter = None
            clock_delta = 10
            recover_downed = True
            messages = [
                f"Withdrew from {result.title} and regrouped at the Coven Landing.",
                lsess.current_description(),
            ]

        staged = ArcSliceSnapshot(
            arc="legacy",
            slice="slice1",
            snapshot_json=lsess.dump_snapshot_json(),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="legacy",
            outcome_kind="retreat",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                elapsed_rounds_delta=clock_delta,
                recover_all_downed_to_1hp=recover_downed,
            ),
            messages=list(messages),
            rng_state=lsess.rng.getstate(),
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
                arc="legacy",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="legacy",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party regroups safely to rest and prepare another approach."
        staged = ArcSliceSnapshot(
            arc="legacy",
            slice=snapshot.slice or ("slice1" if snapshot.snapshot_json else None),
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="legacy",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_legacy_adapter() -> LegacyArcAdapter:
    """Return a fresh `LegacyArcAdapter` instance for registry registration."""
    return LegacyArcAdapter()
