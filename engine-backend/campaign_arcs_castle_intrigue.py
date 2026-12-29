"""Campaign integration adapter for Blackmarsh — Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10).

Implements ``CastleIntrigueArcAdapter`` (factory ``build_castle_intrigue_adapter()``)
conforming to ``campaign_arc_contract.RegionalArcAdapter`` with zero direct storage
commits and zero imports from ``campaign_arcs``.

Completes the explicitly deferred Slice 2 from ``docs/adventures/blackmarsh/legacy/PLAN.md``
(``fact.bm.0913.deep_vault_tally``), brings all six remaining Castle Blackmarsh establishments
and the sole remaining source faction (``faction.bm.honorable_men``) to life, and integrates
all three unkeyed Grey Sea geography hooks (Driftwood Isle, Thornbrush Island, Sandstone Island).

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
"""
from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.castle_intrigue_operations import (
    CASTLE_INTRIGUE_EXTRA_FACTIONS,
    CASTLE_INTRIGUE_FACTIONS,
    CASTLE_INTRIGUE_K3_CLOCKS,
    CASTLE_INTRIGUE_KNOWLEDGE,
    CASTLE_INTRIGUE_LARGE_FORCES,
    CASTLE_INTRIGUE_SUPPLY_CATALOG,
    GREY_SEA_LOCATIONS,
    LOCATIONS_HEX,
    LOCATIONS_NAME,
    SLICE2_LOCATIONS,
    TRAVEL_MATRIX,
    CastleIntrigueSession,
)
from adventure.k1_factions import (
    BLACKMARSH_ALL_FACTIONS,
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    STANDING_PRICE_MULTIPLIERS,
    FactionLedgerState,
    FactionStanding,
    KnowledgeEntry,
    initialize_faction_ledger,
    tier_for_reputation,
)
from adventure.k3_travel import (
    BLACKMARSH_ALL_CLOCKS,
    BLACKMARSH_ALL_LARGE_FORCES,
    BLACKMARSH_BORDERS_SIGNALS,
    ROUNDS_PER_HOUR,
    TravelLedgerState,
    initialize_travel_ledger,
)
from adventure.loader import load_catalog_fast as load_catalog
from adventure.viz_economy import VIZ_CLUB_ENTRY_FEE_GP
from campaign_arc_contract import (
    ArcAdapterDescriptor,
    ArcCastleIntriguePrepConfig,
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
    ArcSlice,
    ArcSliceSnapshot,
    ArcTransitionRejectedError,
    ArcUnknownCommandError,
    PosInt,
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)
from models import Unit, Vec3
from srd.creatures_castle_intrigue import (
    CASTLE_INTRIGUE_SPRITE_KINDS,
    CastleIntrigueBlock,
    apply_castle_intrigue_block,
    resolve_castle_intrigue_creature,
)
from srd.creatures_legacy import LegacyBlock, apply_legacy_block
from srd.creatures_southern_frontier import SouthernFrontierBlock, apply_southern_frontier_block
from srd.creatures_western_wilds import WesternWildsBlock, apply_western_wilds_block
from srd.monsters_v5 import DrainBlock, apply_v5_block

CASTLE_INTRIGUE_MAP_URL = "/assets/scenes/blackmarsh_castle_intrigue/castle_intrigue_map-v1.png"
CASTLE_INTRIGUE_SLICE2_MAP_URL = "/assets/scenes/blackmarsh_castle_intrigue/deep_vault_crucible-v1.png"

CASTLE_INTRIGUE_SCENES: dict[str, str] = {
    "loc.bmci.merry_legs_hall": "/assets/scenes/blackmarsh_castle_intrigue/merry_legs_hall-v1.png",
    "loc.bmci.temple_of_thoth": "/assets/scenes/blackmarsh_castle_intrigue/temple_of_thoth-v1.png",
    "loc.bmci.emporium_arcane": "/assets/scenes/blackmarsh_castle_intrigue/emporium_arcane-v1.png",
    "loc.bmci.abrams_caravan_quarter": "/assets/scenes/blackmarsh_castle_intrigue/abrams_caravan_quarter-v1.png",
    "loc.bmci.honorable_men_cellar": "/assets/scenes/blackmarsh_castle_intrigue/honorable_men_cellar-v1.png",
    "loc.bmci.driftwood_isle": "/assets/scenes/blackmarsh_castle_intrigue/driftwood_isle-v1.png",
    "loc.bmci.thornbrush_island": "/assets/scenes/blackmarsh_castle_intrigue/thornbrush_island-v1.png",
    "loc.bmci.sandstone_island": "/assets/scenes/blackmarsh_castle_intrigue/sandstone_island-v1.png",
    "loc.bmci.deep_vault_gallery": "/assets/scenes/blackmarsh_castle_intrigue/deep_vault_gallery-v1.png",
    "loc.bmci.deep_vault_scriptorium": "/assets/scenes/blackmarsh_castle_intrigue/deep_vault_gallery-v1.png",
    "loc.bmci.deep_vault_crucible": "/assets/scenes/blackmarsh_castle_intrigue/deep_vault_crucible-v1.png",
}

CASTLE_INTRIGUE_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "brenna_merrylegs": (
        "Brenna",
        "Proprietor of Merry Legs Banquet Hall",
        "/assets/sprites/portraits/brenna_merrylegs/brenna_merrylegs_portrait.png",
    ),
    "high_archivist_kestrel": (
        "High Archivist Kestrel",
        "Temple of Thoth Lorekeeper",
        "/assets/sprites/portraits/high_archivist_kestrel/high_archivist_kestrel_portrait.png",
    ),
    "thil_cowled": (
        "Thil the Cowled",
        "Master of the Emporium of the Strange & Arcane",
        "/assets/sprites/portraits/thil_cowled/thil_cowled_portrait.png",
    ),
    "john_abrams": (
        "John Abrams",
        "Grey Sea Ship Magnate",
        "/assets/sprites/portraits/john_abrams/john_abrams_portrait.png",
    ),
    "matthew_thanes": (
        "Captain General Matthew Thanes",
        "Blackmarsh Company of Adventurers",
        "/assets/sprites/portraits/matthew_thanes/matthew_thanes_portrait.png",
    ),
    "varek_vance": (
        "Varek Vance",
        "Boss of the Company of Honorable Men",
        "/assets/sprites/portraits/varek_vance/varek_vance_portrait.png",
    ),
    "governor_tyrilas": (
        "Governor Tyrilas",
        "Council Magistrate of Castle Blackmarsh",
        "/assets/sprites/portraits/governor_tyrilas/governor_tyrilas_portrait.png",
    ),
    "ilvaren": (
        "Warden Ilvaren Sael",
        "Castle Blackmarsh Gate Warden",
        "/assets/blackmarsh/undercastle/ilvaren.png",
    ),
    "honorable_assassin": (
        "Honorable Men Cutthroat",
        "Syndicate Venom-Blade",
        "/assets/sprites/portraits/honorable_assassin/honorable_assassin_portrait.png",
    ),
    "flesh_golem": (
        "Stitched Vault Golem",
        "Atacyl's Laboratory Construct",
        "/assets/sprites/portraits/flesh_golem/flesh_golem_portrait.png",
    ),
    "vault_mimic": (
        "Reliquary Chest Mimic",
        "Adhesive Vault Ambush",
        "/assets/sprites/portraits/vault_mimic/vault_mimic_portrait.png",
    ),
    "vampire_spawn": (
        "Entombed Vampire Spawn",
        "Century-Sealed Blood Thrall",
        "/assets/sprites/portraits/vampire_spawn/vampire_spawn_portrait.png",
    ),
    "clay_golem": (
        "Crucible Clay Golem",
        "Alchemical Acid Sentinel",
        "/assets/sprites/portraits/clay_golem/clay_golem_portrait.png",
    ),
}

ENCOUNTER_SPECS: dict[str, dict[str, Any]] = {
    "encounter.bmci.thornbrush_boars": {
        "title": "Thornbrush Island Wild-Boar Ambush",
        "location": "loc.bmci.thornbrush_island",
        "enemies": [
            ("bmci_gboar_1", "Thornbrush Tusk-Bull", "castle_intrigue:giant_boar"),
            ("bmci_gboar_2", "Thornbrush Tusk-Sow", "castle_intrigue:giant_boar"),
            ("bmci_boar_1", "Bramble Wild Boar", "castle_intrigue:ci_boar"),
            ("bmci_boar_2", "Bramble Wild Boar", "castle_intrigue:ci_boar"),
        ],
    },
    "encounter.bmci.sandstone_smugglers": {
        "title": "Sandstone Island Smuggler Chasms",
        "location": "loc.bmci.sandstone_island",
        "enemies": [
            ("bmci_pirate_cap", "Chasm Smuggler Captain", "castle_intrigue:pirate_captain"),
            ("bmci_smug_boss", "Honorable Men Bosun", "castle_intrigue:ci_tough_boss"),
            ("bmci_smug_spy_1", "Smuggler Cliff Lookout", "castle_intrigue:ci_spy"),
            ("bmci_smug_spy_2", "Smuggler Cliff Lookout", "castle_intrigue:ci_spy"),
        ],
    },
    "encounter.bmci.honorable_men_cellar": {
        "title": "Company of Honorable Men Cellar Raid",
        "location": "loc.bmci.honorable_men_cellar",
        "enemies": [
            ("bmci_varek", "Varek Vance (Syndicate Assassin)", "castle_intrigue:ci_assassin"),
            ("bmci_enforcer", "Honorable Men Heavy", "castle_intrigue:ci_tough_boss"),
            ("bmci_cutthroat_1", "Cellar Blade", "castle_intrigue:ci_spy"),
            ("bmci_cutthroat_2", "Cellar Blade", "castle_intrigue:ci_spy"),
        ],
    },
    "encounter.bmci.deep_vault_constructs": {
        "title": "Deeper Undercastle Construct Gallery",
        "location": "loc.bmci.deep_vault_gallery",
        "enemies": [
            ("bmci_flesh_golem", "Atacyl's Stitched Golem", "castle_intrigue:ci_flesh_golem"),
            ("bmci_mimic_1", "Reliquary Chest Mimic", "castle_intrigue:ci_vault_mimic"),
            ("bmci_mimic_2", "Reliquary Chest Mimic", "castle_intrigue:ci_vault_mimic"),
            ("bmci_specter_1", "Vault Ward Specter", "castle_intrigue:specter"),
            ("bmci_specter_2", "Vault Ward Specter", "castle_intrigue:specter"),
        ],
    },
    "encounter.bmci.deep_vault_scriptorium": {
        "title": "Sunken Blood-Scriptorium Entombed Thralls",
        "location": "loc.bmci.deep_vault_scriptorium",
        "enemies": [
            ("bmci_vamp_1", "Entombed Vampire Spawn", "castle_intrigue:ci_vampire_spawn"),
            ("bmci_vamp_2", "Entombed Vampire Spawn", "castle_intrigue:ci_vampire_spawn"),
            ("bmci_shadow_1", "Vault Shadow", "castle_intrigue:ci_shadow"),
            ("bmci_shadow_2", "Vault Shadow", "castle_intrigue:ci_shadow"),
        ],
    },
    "encounter.bmci.deep_vault_crucible": {
        "title": "Atacyl's Sealed Viz Crucible Sentinel",
        "location": "loc.bmci.deep_vault_crucible",
        "enemies": [
            ("bmci_clay_golem", "Crucible Clay Golem", "castle_intrigue:ci_clay_golem"),
            ("bmci_wraith", "Crucible Ward Wraith", "castle_intrigue:wraith"),
            ("bmci_crucible_vamp", "Crucible Vampire Spawn", "castle_intrigue:ci_vampire_spawn"),
        ],
    },
}

VALID_CASTLE_INTRIGUE_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})
CASTLE_INTRIGUE_SLICE1_METHODS: frozenset[str] = frozenset(
    {
        "travel_to",
        "rest",
        "buy_establishment_supply",
        "arm_tactical_prep",
        "hear_merry_legs_briefing",
        "eavesdrop_honorable_men_alcove",
        "decipher_deep_vault_tally_thoth",
        "authenticate_royal_seal_thoth",
        "consult_thil_emporium",
        "join_viz_club_at_emporium",
        "sell_viz_at_emporium",
        "audit_thanes_caravan_ledger",
        "charter_abrams_coaster",
        "parley_honorable_men_cellar",
        "search_driftwood_shipwreck",
        "calm_thornbrush_boar_trails",
        "infiltrate_sandstone_chasms",
        "start_tactical_combat",
    }
)
CASTLE_INTRIGUE_SLICE2_ONLY_METHODS: frozenset[str] = frozenset(
    {
        "unseal_deep_vault_stair",
        "bind_construct_gallery_passphrase",
        "survey_blood_scriptorium",
        "banish_scriptorium_mirror_daylight",
        "inspect_crucible_plinth",
        "stabilize_crucible_shutdown",
        "seal_civic_accord",
    }
)
CASTLE_INTRIGUE_ALLOWED_METHODS: frozenset[str] = (
    CASTLE_INTRIGUE_SLICE1_METHODS | CASTLE_INTRIGUE_SLICE2_ONLY_METHODS
)


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _EmptyParams(_StrictParams):
    pass


class _EntryParams(_StrictParams):
    slice: Literal["slice1", "slice2"] | None = None


class _TravelParams(_StrictParams):
    destination: StrictStr = Field(min_length=1)


class _RestParams(_StrictParams):
    kind: Literal["short", "long"] = "long"


class _ItemParams(_StrictParams):
    item_id: StrictStr = Field(min_length=1)


class _SellVizParams(_StrictParams):
    amount: PosInt = 1


class _AccordParams(_StrictParams):
    choice: Literal["council_and_thoth", "grand_kingdom_and_guilds", "civic_compact_amnesty"] = "council_and_thoth"


class _CombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


_COMMAND_SCHEMAS: dict[str, type[BaseModel]] = {
    "travel_to": _TravelParams,
    "rest": _RestParams,
    "buy_establishment_supply": _ItemParams,
    "arm_tactical_prep": _ItemParams,
    "hear_merry_legs_briefing": _EmptyParams,
    "eavesdrop_honorable_men_alcove": _EmptyParams,
    "decipher_deep_vault_tally_thoth": _EmptyParams,
    "authenticate_royal_seal_thoth": _EmptyParams,
    "consult_thil_emporium": _EmptyParams,
    "join_viz_club_at_emporium": _EmptyParams,
    "sell_viz_at_emporium": _SellVizParams,
    "audit_thanes_caravan_ledger": _EmptyParams,
    "charter_abrams_coaster": _EmptyParams,
    "parley_honorable_men_cellar": _EmptyParams,
    "search_driftwood_shipwreck": _EmptyParams,
    "calm_thornbrush_boar_trails": _EmptyParams,
    "infiltrate_sandstone_chasms": _EmptyParams,
    "unseal_deep_vault_stair": _EmptyParams,
    "bind_construct_gallery_passphrase": _EmptyParams,
    "survey_blood_scriptorium": _EmptyParams,
    "banish_scriptorium_mirror_daylight": _EmptyParams,
    "inspect_crucible_plinth": _EmptyParams,
    "stabilize_crucible_shutdown": _EmptyParams,
    "seal_civic_accord": _AccordParams,
    "start_tactical_combat": _CombatParams,
}


# ---------------------------------------------------------------------------
# Helpers & Enemy Spawning
# ---------------------------------------------------------------------------


def spawn_castle_intrigue_unit(actor_id: str, name: str, creature_id: str, x: int, y: int) -> Unit:
    """Spawn a live 3D tactical Unit for any Castle Blackmarsh Intrigue & Deeper Undercastle creature."""
    block = resolve_castle_intrigue_creature(creature_id)
    kind = CASTLE_INTRIGUE_SPRITE_KINDS[creature_id]
    unit = Unit(
        id=actor_id,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="S",
    )
    if isinstance(block, CastleIntrigueBlock):
        apply_castle_intrigue_block(unit, block)
    elif isinstance(block, WesternWildsBlock):
        apply_western_wilds_block(unit, block)
    elif isinstance(block, SouthernFrontierBlock):
        apply_southern_frontier_block(unit, block)
    elif isinstance(block, LegacyBlock):
        apply_legacy_block(unit, block)
    elif isinstance(block, DrainBlock):
        apply_v5_block(unit, block)
    return unit


def dump_castle_intrigue_session(sess: CastleIntrigueSession) -> str:
    return json.dumps(sess.state.model_dump(mode="python"), sort_keys=True)


def current_description(sess: CastleIntrigueSession) -> str:
    loc = sess.state.location_id
    if loc in SLICE2_LOCATIONS:
        cat2 = load_catalog("blackmarsh_castle_intrigue_slice2", approved=True)
        by_id2 = {a.id: a.text for a in cat2.assets}
        if loc == "loc.bmci.deep_vault_gallery":
            return (
                by_id2["bmci2.loc.deep_vault_gallery_cleared"]
                if sess.state.gallery_outcome != "unresolved"
                else by_id2["bmci2.loc.deep_vault_gallery"]
            )
        if loc == "loc.bmci.deep_vault_scriptorium":
            return (
                by_id2["bmci2.loc.deep_vault_scriptorium_cleared"]
                if sess.state.scriptorium_outcome != "unresolved"
                else by_id2["bmci2.loc.deep_vault_scriptorium"]
            )
        return (
            by_id2["bmci2.loc.deep_vault_crucible_cleared"]
            if sess.state.crucible_outcome != "unresolved"
            else by_id2["bmci2.loc.deep_vault_crucible"]
        )
    cat1 = load_catalog("blackmarsh_castle_intrigue_slice1", approved=True)
    by_id1 = {a.id: a.text for a in cat1.assets}
    loc_key = loc.removeprefix("loc.bmci.")
    return by_id1.get(f"bmci1.loc.{loc_key}", by_id1["bmci1.loc.merry_legs_hall"])


def current_scene_url(sess: CastleIntrigueSession) -> str:
    return CASTLE_INTRIGUE_SCENES.get(sess.state.location_id, CASTLE_INTRIGUE_MAP_URL)


def _portraits_for_location(sess: CastleIntrigueSession) -> list[dict[str, str]]:
    loc = sess.state.location_id
    if loc == "loc.bmci.merry_legs_hall":
        keys = ["brenna_merrylegs", "governor_tyrilas"] if sess.state.arc_debriefed else ["brenna_merrylegs"]
    elif loc == "loc.bmci.temple_of_thoth":
        keys = ["high_archivist_kestrel"]
    elif loc == "loc.bmci.emporium_arcane":
        keys = ["thil_cowled"]
    elif loc == "loc.bmci.abrams_caravan_quarter":
        keys = ["john_abrams", "matthew_thanes"]
    elif loc == "loc.bmci.honorable_men_cellar":
        # The raid breaks Varek and his blades; the truce leaves only him to deal with.
        keys = {"truce_pact": ["varek_vance"], "raided_combat": []}.get(
            sess.state.honorable_men_outcome, ["varek_vance", "honorable_assassin"]
        )
    elif loc in GREY_SEA_LOCATIONS:
        keys = ["john_abrams"]
    elif loc == "loc.bmci.deep_vault_gallery":
        keys = ["ilvaren"] if sess.state.gallery_outcome != "unresolved" else ["ilvaren", "flesh_golem", "vault_mimic"]
    elif loc == "loc.bmci.deep_vault_scriptorium":
        keys = ["ilvaren"] if sess.state.scriptorium_outcome != "unresolved" else ["vampire_spawn"]
    elif loc == "loc.bmci.deep_vault_crucible":
        keys = ["governor_tyrilas"] if sess.state.crucible_outcome != "unresolved" else ["governor_tyrilas", "clay_golem"]
    else:
        keys = ["brenna_merrylegs"]
    out: list[dict[str, str]] = []
    for k in keys:
        name, role, url = CASTLE_INTRIGUE_PORTRAITS[k]
        out.append({"id": k, "name": name, "role": role, "url": url})
    return out


def _sync_ledgers_into_ci(res: ArcSharedResources, sess: CastleIntrigueSession) -> None:
    """Pull authoritative gold, rounds, and shared cross-arc hints into Castle Intrigue without mixing K1/K3 scopes."""
    sess.state.party_gp = max(0, int(res.party_gp))
    sess.state.elapsed_rounds = max(0, int(res.elapsed_rounds))
    for fid, standing in res.k1_factions.standings.items():
        if fid in sess.state.k1_factions.standings:
            sess.state.k1_factions.standings[fid] = standing.model_copy(deep=True)
    for kid in CASTLE_INTRIGUE_KNOWLEDGE:
        entry = res.k1_factions.knowledge.get(kid)
        # The campaign ledger starts every entry as unheard. That is no news, and it must
        # not wipe what this arc's session already knows.
        if entry is not None and (entry.status != "unheard" or kid not in sess.state.k1_factions.knowledge):
            sess.state.k1_factions.knowledge[kid] = entry.model_copy(deep=True)
    for ev in res.k1_factions.applied_events:
        if ev not in sess.state.k1_factions.applied_events:
            sess.state.k1_factions.applied_events.append(ev)
    for cid in CASTLE_INTRIGUE_K3_CLOCKS:
        if cid in res.k3_travel.clocks:
            sess.state.k3_travel.clocks[cid] = res.k3_travel.clocks[cid].model_copy(deep=True)
    for fid in CASTLE_INTRIGUE_LARGE_FORCES:
        if fid in res.k3_travel.large_forces:
            sess.state.k3_travel.large_forces[fid] = res.k3_travel.large_forces[fid].model_copy(deep=True)

    # Cross-arc continuity hints (strictly transient on session!)
    tally = res.k1_factions.knowledge.get("fact.bm.0913.deep_vault_tally")
    darkheart = res.k1_factions.knowledge.get("fact.bm.0918.darkheart_broken")
    r13 = res.k1_factions.knowledge.get("rumor.bm.13")
    maracan = res.k1_factions.knowledge.get("fact.bm.1316.maracan_propaganda") or res.k1_factions.knowledge.get("fact.bmsf.1518_maracan_ulterior_agenda")
    sess._cross_arc_legacy_tally = bool(tally and tally.status in {"verified_true", "witnessed"})
    sess._cross_arc_darkheart_broken = bool(darkheart and darkheart.status in {"verified_true", "witnessed"})
    sess._cross_arc_rumor13_refuted = bool(r13 and r13.status == "refuted_false")
    sess._cross_arc_maracan_exposed = bool(maracan and maracan.status in {"verified_true", "witnessed"})


def _merged_castle_intrigue_ledgers(
    res: ArcSharedResources,
    sess: CastleIntrigueSession,
) -> tuple[FactionLedgerState, TravelLedgerState]:
    """Merge Castle Intrigue K1/K3 updates back onto full campaign ledgers without mixing foreign groups."""
    k1 = res.k1_factions.model_copy(deep=True)
    if not k1.standings:
        k1 = initialize_faction_ledger(
            BLACKMARSH_FACTIONS,
            BLACKMARSH_ALL_KNOWLEDGE,
            initially_known_factions={"faction.bm.greywood_court", "faction.bm.rangers", "faction.bm.temple_thor"},
        )
    for fid, fdef in CASTLE_INTRIGUE_EXTRA_FACTIONS.items():
        if fid not in k1.standings:
            k1.standings[fid] = FactionStanding(
                faction_id=fid,
                reputation=fdef.initial_reputation,
                tier=tier_for_reputation(fdef.initial_reputation),
                known_to_party=True,
            )
    for fid, standing in sess.state.k1_factions.standings.items():
        if fid in BLACKMARSH_ALL_FACTIONS:
            k1.standings[fid] = standing.model_copy(deep=True)
    for kid in CASTLE_INTRIGUE_KNOWLEDGE:
        if kid in sess.state.k1_factions.knowledge:
            k1.knowledge[kid] = sess.state.k1_factions.knowledge[kid].model_copy(deep=True)
        elif kid not in k1.knowledge:
            k1.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")
    for ev in sess.state.k1_factions.applied_events:
        if ev not in k1.applied_events:
            k1.applied_events.append(ev)

    k3 = res.k3_travel.model_copy(deep=True)
    if not k3.clocks:
        k3 = initialize_travel_ledger(
            clocks=BLACKMARSH_ALL_CLOCKS,
            signals=BLACKMARSH_BORDERS_SIGNALS,
            large_forces=BLACKMARSH_ALL_LARGE_FORCES,
            initial_rations_days=10,
            initial_water_days=10,
        )
    for cid, cstate in sess.state.k3_travel.clocks.items():
        if cid in CASTLE_INTRIGUE_K3_CLOCKS:
            k3.clocks[cid] = cstate.model_copy(deep=True)
    for fid, fstate in sess.state.k3_travel.large_forces.items():
        if fid in CASTLE_INTRIGUE_LARGE_FORCES:
            k3.large_forces[fid] = fstate.model_copy(deep=True)
    return k1, k3


def _load_ci_from_resources(
    snapshot: ArcSliceSnapshot,
    res: ArcSharedResources,
) -> CastleIntrigueSession | None:
    if not snapshot.snapshot_json:
        return None
    try:
        sess = CastleIntrigueSession.from_snapshot_json(snapshot.snapshot_json)
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_castle_intrigue_snapshot:{exc}",
            code="corrupt_castle_intrigue_snapshot",
            arc="castle_intrigue",
        ) from exc
    _sync_ledgers_into_ci(res, sess)
    return sess


def _create_fresh_ci_from_resources(
    res: ArcSharedResources,
    target_slice: ArcSlice,
) -> CastleIntrigueSession:
    if target_slice == "slice2":
        sess = CastleIntrigueSession.new_slice2(
            party_gp=res.party_gp,
            elapsed_rounds=res.elapsed_rounds,
        )
    else:
        sess = CastleIntrigueSession.new_slice1(
            party_gp=res.party_gp,
            elapsed_rounds=res.elapsed_rounds,
        )
    _sync_ledgers_into_ci(res, sess)
    return sess


def settle_castle_intrigue_victory(sess: CastleIntrigueSession, encounter_id: str) -> str:
    if encounter_id == "encounter.bmci.thornbrush_boars":
        return sess.record_thornbrush_combat_victory()
    if encounter_id == "encounter.bmci.sandstone_smugglers":
        return sess.record_sandstone_combat_victory()
    if encounter_id == "encounter.bmci.honorable_men_cellar":
        return sess.record_honorable_men_combat_victory()
    if encounter_id == "encounter.bmci.deep_vault_constructs":
        return sess.record_gallery_combat_victory()
    if encounter_id == "encounter.bmci.deep_vault_scriptorium":
        return sess.record_scriptorium_combat_victory()
    if encounter_id == "encounter.bmci.deep_vault_crucible":
        return sess.record_crucible_combat_victory()
    return f"Resolved tactical clash ({encounter_id})."


# ---------------------------------------------------------------------------
# View Projection (Actions, Routes, Establishments, Viz & Deep Vaults)
# ---------------------------------------------------------------------------


def _btn(
    aid: str,
    label: str,
    method: str,
    *,
    params: dict[str, Any] | None = None,
    detail: str | None = None,
    enabled: bool = True,
    reason: str | None = None,
    category: str = "action",
    variant: Literal["default", "combat", "travel", "primary", "warning"] = "default",
) -> dict[str, Any]:
    return {
        "id": aid,
        "label": label,
        "detail": detail,
        "arc": "castle_intrigue",
        "method": method,
        "params": params or {},
        "enabled": enabled,
        "reason": reason,
        "category": category,
        "variant": variant,
    }


def _build_actions_and_routes(sess: CastleIntrigueSession) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    st = sess.state
    loc = st.location_id
    actions: list[dict[str, Any]] = []
    routes: list[dict[str, Any]] = []

    # 1. Tactical preparation buttons
    for item_id, armed, label, detail in (
        (
            "antitoxin_tonic",
            st.antitoxin_armed,
            "Drink Thoth Antitoxin Draught",
            "Grants Poison Resistance and Advantage on saves vs. Poisoned in the next battle.",
        ),
        (
            "thoth_sun_lens",
            st.sun_lens_armed,
            "Ignite Temple of Thoth Solar-Prism Lantern",
            "Bathes the next battle in focused sunlight (triggers Vampire Weakness and Shadow/Wraith Disadvantage).",
        ),
        (
            "vault_anchor_ward",
            st.vault_anchor_armed,
            "Invoke Thil's Bright Empire Vault-Anchor Charm",
            "Shields maximum Hit Points from Necrotic/Acid drain and grants +1 weapon attack & damage in the next battle.",
        ),
        (
            "alchemist_tinder",
            st.alchemist_tinder_armed,
            "Ready Emporium Alchemical Fire-Flasks",
            "Grants +1d6 bonus Fire damage on weapon hits in the next battle (triggers Flesh Golem Aversion to Fire).",
        ),
    ):
        qty = int(st.supply_stock.get(item_id, 0))
        if qty > 0 and not armed:
            actions.append(
                _btn(
                    f"ci:prep:{item_id}",
                    f"{label} ({qty} left)",
                    "arm_tactical_prep",
                    params={"item_id": item_id},
                    detail=detail,
                    category="prep",
                    variant="primary",
                )
            )

    # 2. Location-specific actions
    if loc == "loc.bmci.merry_legs_hall":
        if not st.merry_legs_briefed:
            actions.append(
                _btn(
                    "ci:merry_legs:brief",
                    "Speak with Brenna at the Hearth & Watch the Sunset Floor Show",
                    "hear_merry_legs_briefing",
                    detail="Hear town leads on Matthew Thanes's caravans, John Abrams's missing packet & Honorable Men whisperers (+6,000 XP).",
                    variant="primary",
                )
            )
        elif not st.merry_legs_alcove_traced:
            actions.append(
                _btn(
                    "ci:merry_legs:eavesdrop",
                    "Trace the Honorable Men Whisperers in the East Booth",
                    "eavesdrop_honorable_men_alcove",
                    detail="Follow Varek Vance's couriers to unlock the hidden Company of Honorable Men Cellar (+8,000 XP).",
                    variant="primary",
                )
            )

    elif loc == "loc.bmci.temple_of_thoth":
        if not st.thoth_tally_deciphered:
            fee = sess.library_fee_gp()
            actions.append(
                _btn(
                    "ci:thoth:decipher",
                    f"Pay Library Charter ({fee} gp) & Decipher Deep-Vault Tallies",
                    "decipher_deep_vault_tally_thoth",
                    detail="High Archivist Kestrel translates Bright Empire vault blueprints and counter-passphrases (+8,000 XP).",
                    enabled=st.party_gp >= fee,
                    reason=None if st.party_gp >= fee else f"Requires {fee} gp.",
                    variant="primary",
                )
            )
        if st.royal_seal_recovered and not st.thoth_royal_seal_verified:
            actions.append(
                _btn(
                    "ci:thoth:seal",
                    "Authenticate the Driftwood Isle Royal Seal Necklace",
                    "authenticate_royal_seal_thoth",
                    detail="Verify the shipwrecked Grand Kingdom noble's heraldic stamp in Thoth's rolls (+6,000 XP).",
                    variant="primary",
                )
            )
        for item_id in ("antitoxin_tonic", "thoth_sun_lens"):
            meta = CASTLE_INTRIGUE_SUPPLY_CATALOG[item_id]
            price = sess.supply_price(item_id)
            actions.append(
                _btn(
                    f"ci:buy:{item_id}",
                    f"Buy {meta['label']} ({price} gp)",
                    "buy_establishment_supply",
                    params={"item_id": item_id},
                    detail=str(meta["summary"]),
                    enabled=st.party_gp >= price,
                    reason=None if st.party_gp >= price else f"Requires {price} gp.",
                    category="supply",
                )
            )

    elif loc == "loc.bmci.emporium_arcane":
        if not st.thil_consulted:
            actions.append(
                _btn(
                    "ci:emporium:thil",
                    "Negotiate with Thil the Cowled & Request Abrams Recommendation",
                    "consult_thil_emporium",
                    detail="Gain Thil's Bright Empire crucible shutdown sigil and a written harbor recommendation for John Abrams (+6,000 XP).",
                    variant="primary",
                )
            )
        if not st.viz_ledger.viz_club_member:
            fee = 0 if st.viz_ledger.viz_club_invited else VIZ_CLUB_ENTRY_FEE_GP
            actions.append(
                _btn(
                    "ci:emporium:viz_club",
                    "Claim Viz Club Membership (Invited — Free)" if fee == 0 else f"Enter Quarterly Viz Club Auction ({fee:,} gp)",
                    "join_viz_club_at_emporium",
                    detail="Unlock Castle Blackmarsh's exclusive Viz Club auction floor and rare archive lore.",
                    enabled=st.party_gp >= fee,
                    reason=None if st.party_gp >= fee else f"Requires {fee:,} gp.",
                    category="viz",
                )
            )
        if st.viz_ledger.total_viz > 0:
            actions.append(
                _btn(
                    "ci:emporium:sell_viz",
                    "Sell 1 Shared Viz via Thil's Factors (+200 gp)",
                    "sell_viz_at_emporium",
                    params={"amount": 1},
                    detail="Trade physical Viz through Castle Blackmarsh's arcane factors (synced with all regional Viz ledgers).",
                    category="viz",
                )
            )
        for item_id in ("alchemist_tinder", "vault_anchor_ward", "emporium_rare_signet"):
            if item_id == "emporium_rare_signet" and st.thil_rare_signet_owned:
                continue
            meta = CASTLE_INTRIGUE_SUPPLY_CATALOG[item_id]
            price = sess.supply_price(item_id)
            actions.append(
                _btn(
                    f"ci:buy:{item_id}",
                    f"Buy {meta['label']} ({price:,} gp)",
                    "buy_establishment_supply",
                    params={"item_id": item_id},
                    detail=str(meta["summary"]),
                    enabled=st.party_gp >= price,
                    reason=None if st.party_gp >= price else f"Requires {price:,} gp.",
                    category="supply",
                )
            )

    elif loc == "loc.bmci.abrams_caravan_quarter":
        if not st.thanes_ledger_audited:
            actions.append(
                _btn(
                    "ci:abrams:audit",
                    "Audit Captain General Matthew Thanes's Caravan Toll Ledgers",
                    "audit_thanes_caravan_ledger",
                    detail="Expose Honorable Men toll-skimming on overland routes and earn Matthew's recommendation to John Abrams (+8,000 XP, +150 gp).",
                    variant="primary",
                )
            )
        if not st.abrams_charter_active:
            fee = sess.charter_fee_gp()
            can_charter = st.abrams_recommendation_earned and st.party_gp >= fee
            reason = (
                None
                if can_charter
                else (
                    "Earn a recommendation from Matthew Thanes or Thil the Cowled first."
                    if not st.abrams_recommendation_earned
                    else f"Requires {fee} gp."
                )
            )
            actions.append(
                _btn(
                    "ci:abrams:charter",
                    f"Charter John Abrams's Grey Sea Coaster ({fee} gp)",
                    "charter_abrams_coaster",
                    detail="Unlock sea passages to Driftwood Isle, Thornbrush Island, and Sandstone Island.",
                    enabled=can_charter,
                    reason=reason,
                    variant="primary",
                )
            )

    elif loc == "loc.bmci.honorable_men_cellar":
        if st.honorable_men_outcome == "unresolved":
            actions.append(
                _btn(
                    "ci:cellar:parley",
                    "Broker Civic Truce & Deep-Vault Key Swap with Varek Vance (Noncombat)",
                    "parley_honorable_men_cellar",
                    detail="End caravan extortion, earn Honorable Men standing, and claim the wax deep-vault key (+14,000 XP, +350 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "ci:cellar:fight",
                    "Raid the Company of Honorable Men Cellar (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmci.honorable_men_cellar"},
                    detail="Tactical battle vs. Varek Vance (venom-bladed syndicate assassin), Tough Boss & 2× Cellar Blades (+14,000 XP, +425 gp).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmci.driftwood_isle":
        if not st.driftwood_wreck_searched:
            actions.append(
                _btn(
                    "ci:driftwood:search",
                    "Search the Southeast Shipwreck Beneath the Seaweed",
                    "search_driftwood_shipwreck",
                    detail="Recover the fallen Grand Kingdom noble's gold Royal Seal Necklace and salvage (+6,000 XP, +120 gp).",
                    variant="primary",
                )
            )

    elif loc == "loc.bmci.thornbrush_island":
        if st.thornbrush_outcome == "unresolved":
            actions.append(
                _btn(
                    "ci:thornbrush:calm",
                    "Thread the Thorn Game-Trails & Skirt the Wild Boars (Noncombat)",
                    "calm_thornbrush_boar_trails",
                    detail="Recover Abrams's storm-tossed freight coffer without slaughtering the sounder (+8,000 XP, +200 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "ci:thornbrush:fight",
                    "Clear the Thornbrush Wild-Boar Ambush (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmci.thornbrush_boars"},
                    detail="Tactical battle vs. 2× Giant Boars & 2× Wild Boars along the thorny trails (+8,000 XP, +225 gp).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmci.sandstone_island":
        if st.sandstone_outcome == "unresolved":
            actions.append(
                _btn(
                    "ci:sandstone:infiltrate",
                    "Slip Through the Sheltered Bay Chasms at Low Tide (Noncombat)",
                    "infiltrate_sandstone_chasms",
                    detail="Lift smugglers' Viz crates (+2 Shared Viz), cargo & deep-vault wax key without open battle (+10,000 XP, +300 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "ci:sandstone:fight",
                    "Storm the Sandstone Island Smuggler Hoard (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmci.sandstone_smugglers"},
                    detail="Tactical battle vs. Chasm Smuggler Captain, Tough Boss & 2× Cliff Lookouts (+10,000 XP, +375 gp, +2 Shared Viz).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmci.deep_vault_gallery":
        if not st.deep_vault_unsealed:
            actions.append(
                _btn(
                    "ci:vault:unseal",
                    "Present Warden Ilvaren's Seal & Clear the Rubble-Blocked Stair",
                    "unseal_deep_vault_stair",
                    detail="Open the sealed descent beyond the lower castle workroom into Atacyl's forgotten vaults (+12,000 XP).",
                    variant="primary",
                )
            )
        elif st.gallery_outcome == "unresolved":
            actions.append(
                _btn(
                    "ci:gallery:passphrase",
                    "Speak Thoth's Bright Empire Grounding Phrase (Noncombat)",
                    "bind_construct_gallery_passphrase",
                    detail="Discharge the lightning coils, lock the Flesh Golem dormant & wedge the Mimic chests (+30,000 XP, +400 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "ci:gallery:fight",
                    "Breach the Construct Gallery (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmci.deep_vault_constructs"},
                    detail="Tactical battle vs. Stitched Flesh Golem (Lightning Absorption / Aversion to Fire), 2× Mimics & 2× Specters (+30,000 XP, +450 gp).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmci.deep_vault_scriptorium":
        if not st.scriptorium_surveyed:
            actions.append(
                _btn(
                    "ci:scriptorium:survey",
                    "Survey the Century-Sealed Retorts & Courtyard Mirror-Shafts",
                    "survey_blood_scriptorium",
                    detail="Inspect the starved thralls' century-old seals and rusted overhead light-mirrors (+12,000 XP).",
                    variant="primary",
                )
            )
        elif st.scriptorium_outcome == "unresolved":
            actions.append(
                _btn(
                    "ci:scriptorium:mirrors",
                    "Crank Open Courtyard Mirror-Shafts for Daylight Banishment (Noncombat)",
                    "banish_scriptorium_mirror_daylight",
                    detail="Flood the chamber with midday sun to turn Vampire Spawn & Shadows to ash (+32,000 XP, +450 gp, +2 Shared Viz).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "ci:scriptorium:fight",
                    "Purge the Sunken Blood-Scriptorium (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmci.deep_vault_scriptorium"},
                    detail="Tactical battle vs. 2× Entombed Vampire Spawn & 2× Vault Shadows (+32,000 XP, +525 gp, +2 Shared Viz).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmci.deep_vault_crucible":
        if not st.crucible_plinth_inspected:
            actions.append(
                _btn(
                    "ci:crucible:inspect",
                    "Inspect the Empty Velvet Plinth & Atacyl's Trial Notes",
                    "inspect_crucible_plinth",
                    detail="Verify that the rumored mind-control helmet is absent and read Atacyl's final crucible tallies (+6,000 XP).",
                    variant="primary",
                )
            )
        elif st.crucible_outcome == "unresolved":
            actions.append(
                _btn(
                    "ci:crucible:stabilize",
                    "Invoke Thil's Bright Empire Crucible Shutdown Sigil (Noncombat)",
                    "stabilize_crucible_shutdown",
                    detail="Quiet the Clay Golem sentinel and decant the alembic pillars (+20,000 XP, +500 gp, +3 Shared Viz).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "ci:crucible:fight",
                    "Engage the Sealed Viz Crucible Sentinel (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmci.deep_vault_crucible"},
                    detail="Tactical climax vs. Large Clay Golem (Acid Absorption / Hasten), Wraith & Vampire Spawn (+20,000 XP, +600 gp, +3 Shared Viz).",
                    variant="combat",
                )
            )
        elif not st.arc_debriefed and sess.slice2_resolved_count() >= 3:
            for choice, label, detail in (
                (
                    "council_and_thoth",
                    "Seal Civic Accord — Entrust Archive to Governor Tyrilas & Temple of Thoth",
                    "Restores the Temple of Thoth library and strengthens Greywood Council & Viz Club standing (+8,000 XP, +400 gp).",
                ),
                (
                    "grand_kingdom_and_guilds",
                    "Seal Civic Accord — Return Royal Seal to Grand Kingdom & Merchant Guilds",
                    "Bolsters Grand Kingdom envoys, Blackmarsh Rangers, Abrams Wharves & Matthew Thanes (+8,000 XP, +400 gp).",
                ),
                (
                    "civic_compact_amnesty",
                    "Seal Civic Accord — Open Civic Compact with the Dispossessed Houses",
                    "Brings the Company of Honorable Men back under lawful council charter (+8,000 XP, +400 gp).",
                ),
            ):
                actions.append(
                    _btn(
                        f"ci:accord:{choice}",
                        label,
                        "seal_civic_accord",
                        params={"choice": choice},
                        detail=detail,
                        category="accord",
                        variant="primary",
                    )
                )

    # 3. Rest buttons
    if loc == "loc.bmci.merry_legs_hall":
        actions.append(
            _btn(
                "ci:rest:long",
                "Rent Four-Room Suite at Merry Legs — Long Rest (10 gp)",
                "rest",
                params={"kind": "long"},
                detail="Restores all Hit Points, Hit Point maximum, and spell slots above the banquet hall.",
                enabled=st.party_gp >= 10,
                reason=None if st.party_gp >= 10 else "Requires 10 gp.",
                category="rest",
            )
        )
    if not (loc in SLICE2_LOCATIONS and st.gallery_outcome == "unresolved"):
        actions.append(
            _btn(
                "ci:rest:short",
                "Take a Short Rest (1 hour)",
                "rest",
                params={"kind": "short"},
                detail="Recover Hit Dice and short-rest features before pressing deeper.",
                category="rest",
            )
        )

    # 4. Travel routes from current location
    for (orig, dest), (rounds, _) in TRAVEL_MATRIX.items():
        if orig != loc:
            continue
        enabled = True
        reason: str | None = None
        if dest == "loc.bmci.honorable_men_cellar" and not (
            st.merry_legs_alcove_traced or st.thanes_ledger_audited
        ):
            enabled = False
            reason = "Uncover the cellar entrance via Merry Legs Banquet Hall or Matthew Thanes's ledger audit."
        elif dest in GREY_SEA_LOCATIONS and not st.abrams_charter_active:
            enabled = False
            reason = "Charter John Abrams's Grey Sea coaster at Abrams Wharves first."
        elif dest in SLICE2_LOCATIONS and not st.slice2_unlocked:
            enabled = False
            reason = "Decipher the deep-vault tally at the Temple of Thoth and secure the wax vault key first."
        elif dest == "loc.bmci.deep_vault_scriptorium" and st.gallery_outcome == "unresolved":
            enabled = False
            reason = "Clear or bind the Construct Gallery first."
        elif dest == "loc.bmci.deep_vault_crucible" and st.scriptorium_outcome == "unresolved":
            enabled = False
            reason = "Purge or banish the Sunken Blood-Scriptorium first."
        dur_label = f"{rounds // ROUNDS_PER_HOUR} hr sail" if rounds >= ROUNDS_PER_HOUR else f"{rounds // 10} min walk"
        routes.append(
            _btn(
                f"ci:travel:{dest}",
                f"{LOCATIONS_NAME[dest]} ({dur_label})",
                "travel_to",
                params={"destination": dest},
                enabled=enabled,
                reason=reason,
                category="travel",
                variant="travel",
            )
        )

    return actions, routes


def _build_castle_intrigue_view_dict(
    res: ArcSharedResources,
    sess: CastleIntrigueSession,
    messages: list[str],
) -> dict[str, Any]:
    st = sess.state
    actions, routes = _build_actions_and_routes(sess)

    factions: list[dict[str, Any]] = []
    for fid, fdef in CASTLE_INTRIGUE_FACTIONS.items():
        standing = st.k1_factions.standings.get(fid)
        tier = standing.tier if standing is not None else "neutral"
        factions.append(
            {
                "faction_id": fid,
                "name": fdef.name,
                "leader": fdef.leader_name,
                "reputation": int(standing.reputation) if standing is not None else fdef.initial_reputation,
                "tier": tier,
                "known": bool(standing.known_to_party) if standing is not None else False,
                "price_multiplier": float(STANDING_PRICE_MULTIPLIERS[tier]),
            }
        )

    knowledge: list[dict[str, Any]] = []
    for kid, decl in CASTLE_INTRIGUE_KNOWLEDGE.items():
        entry = st.k1_factions.knowledge.get(kid)
        if entry is None or entry.status == "unheard":
            continue  # The party has not come across it, so its text would be a spoiler.
        knowledge.append(
            {
                "knowledge_id": kid,
                "status": entry.status,
                "canonical_truth": decl.canonical_truth,
                "summary": decl.summary,
                "evidence_note": entry.evidence_note,
            }
        )

    clocks: list[dict[str, Any]] = []
    for cid, cspec in CASTLE_INTRIGUE_K3_CLOCKS.items():
        cstate = st.k3_travel.clocks.get(cid)
        clocks.append(
            {
                "clock_id": cid,
                "label": cspec.label,
                "status": cstate.status if cstate is not None else "dormant",
                "elapsed_rounds": int(cstate.elapsed_rounds) if cstate is not None else 0,
                "deadline_rounds": int(cspec.deadline_rounds),
                "stage": int(cstate.stage) if cstate is not None else 0,
                "max_stages": int(cstate.max_stages) if cstate is not None else len(cspec.stage_ids),
                "stages_fired": list(cstate.stages_fired) if cstate is not None else [],
            }
        )

    ending_text: str | None = None
    if st.arc_debriefed:
        cat2 = load_catalog("blackmarsh_castle_intrigue_slice2", approved=True)
        ending_text = {a.id: a.text for a in cat2.assets}["bmci2.ending.council_accord"]

    title = (
        "Castle Blackmarsh Intrigue & Deeper Undercastle"
        if st.slice2_unlocked
        else "Castle Blackmarsh Quarters & the Grey Sea Isles"
    )
    return {
        "slice": "slice2" if st.slice2_unlocked else "slice1",
        "title": title,
        "location_id": st.location_id,
        "location_name": sess.current_location_name(),
        "hex_code": LOCATIONS_HEX[st.location_id],
        "description": current_description(sess),
        "scene_url": current_scene_url(sess),
        "map_url": CASTLE_INTRIGUE_MAP_URL,
        "portraits": _portraits_for_location(sess),
        "party_xp": int(st.party_xp),
        "party_gp": int(st.party_gp),
        "elapsed_rounds": int(st.elapsed_rounds),
        "viz_total": int(st.viz_ledger.total_viz),
        "viz_club_member": bool(st.viz_ledger.viz_club_member),
        "abrams_charter_active": bool(st.abrams_charter_active),
        "royal_seal_recovered": bool(st.royal_seal_recovered),
        "royal_seal_verified": bool(st.thoth_royal_seal_verified),
        "deep_vault_wax_key_owned": bool(st.deep_vault_wax_key_owned),
        "deep_vault_unsealed": bool(st.deep_vault_unsealed),
        "civic_accord_choice": st.civic_accord_choice,
        "supply_stock": {k: int(v) for k, v in sorted(st.supply_stock.items())},
        "antitoxin_armed": bool(st.antitoxin_armed),
        "sun_lens_armed": bool(st.sun_lens_armed),
        "vault_anchor_armed": bool(st.vault_anchor_armed),
        "alchemist_tinder_armed": bool(st.alchemist_tinder_armed),
        "site_status": sess.site_status_ledger(),
        "factions": factions,
        "knowledge": knowledge,
        "clocks": clocks,
        "travel_legs": routes,
        "actions": actions,
        "messages": list(messages),
        "ending_text": ending_text,
        "can_advance_slice2": not st.slice2_unlocked,
    }


# ---------------------------------------------------------------------------
# RegionalArcAdapter Implementation
# ---------------------------------------------------------------------------


class CastleIntrigueArcAdapter:
    """RegionalArcAdapter for Blackmarsh — Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10)."""

    descriptor = ArcAdapterDescriptor(
        arc="castle_intrigue",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_castle_intrigue", "advance_castle_intrigue_slice2"),
        slice2_advance_methods=("advance_castle_intrigue_slice2",),
        combat_launch_method="start_tactical_combat",
        allowed_methods_by_slice={
            "slice1": CASTLE_INTRIGUE_SLICE1_METHODS,
            "slice2": CASTLE_INTRIGUE_ALLOWED_METHODS,
        },
    )

    def enter(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcEntryRequest,
    ) -> ArcEntryOutcome:
        reject_destructive_params(request.params, arc="castle_intrigue", method=request.method)
        parsed = validate_typed_params(_EntryParams, request.params, arc="castle_intrigue", method=request.method)
        req_slice: ArcSlice = (
            "slice2"
            if request.advance_slice2 or request.method == "advance_castle_intrigue_slice2"
            else (parsed.slice or request.requested_slice or "slice1")
        )
        res = resources.clone()
        existing = _load_ci_from_resources(snapshot, res)

        transition: ArcEntryTransition
        if existing is None:
            sess = _create_fresh_ci_from_resources(res, req_slice)
            transition = "fresh"
        else:
            sess = existing
            if req_slice == "slice2" and not sess.state.slice2_unlocked:
                sess.state.slice2_unlocked = True
                sess.state.slice_id = "slice2"
                sess.state.thoth_tally_deciphered = True
                sess.state.deep_vault_wax_key_owned = True
                transition = "promoted_slice2"
            elif req_slice == "slice1" and sess.state.slice2_unlocked:
                transition = "preserved_slice2_over_slice1"
            else:
                transition = "resumed"

        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        note = current_description(sess)
        k1, k3 = _merged_castle_intrigue_ledgers(res, sess)
        staged = ArcSliceSnapshot(
            arc="castle_intrigue",
            slice=effective_slice,
            snapshot_json=dump_castle_intrigue_session(sess),
            messages=[note],
        )
        return ArcEntryOutcome(
            arc="castle_intrigue",
            effective_slice=effective_slice,
            transition=transition,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(k1_factions=k1, k3_travel=k3),
            messages=[note],
        )

    def resume(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcResumeRequest,
    ) -> ArcResumeOutcome:
        if not snapshot.snapshot_json:
            return ArcResumeOutcome(
                arc="castle_intrigue",
                present=False,
                effective_slice=None,
                staged_snapshot=snapshot.model_copy(deep=True),
                messages=[],
            )
        res = resources.clone()
        sess = _load_ci_from_resources(snapshot, res)
        assert sess is not None
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        k1, k3 = _merged_castle_intrigue_ledgers(res, sess)
        staged = ArcSliceSnapshot(
            arc="castle_intrigue",
            slice=effective_slice,
            snapshot_json=dump_castle_intrigue_session(sess),
            messages=list(snapshot.messages) or [current_description(sess)],
        )
        return ArcResumeOutcome(
            arc="castle_intrigue",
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
        reject_destructive_params(request.params, arc="castle_intrigue", method=request.method)
        method = request.method
        cur_slice = snapshot.slice or "slice1"
        allowed = (
            CASTLE_INTRIGUE_ALLOWED_METHODS
            if cur_slice == "slice2"
            else CASTLE_INTRIGUE_SLICE1_METHODS
        )
        if method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_castle_intrigue_command:{method}",
                code="unknown_castle_intrigue_command",
                arc="castle_intrigue",
                method=method,
            )
        schema = _COMMAND_SCHEMAS[method]
        parsed = validate_typed_params(schema, request.params, arc="castle_intrigue", method=method)
        return ValidatedArcCommand(
            arc="castle_intrigue",
            method=method,
            canonical_method=method,
            params=parsed.model_dump(mode="python"),
            hub_hook=request.hub_hook,
            is_combat_launch=(method == "start_tactical_combat"),
            is_slice_advance=False,
        )

    def apply_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ArcCommandOutcome:
        validated = self.validate_command(snapshot, resources, request)
        method = validated.canonical_method
        params = validated.params
        if method == "start_tactical_combat":
            setup_out = self.setup_combat(
                snapshot,
                resources,
                ArcCombatSetupRequest(encounter_id=str(params["encounter_id"]), params=params),
            )
            return ArcCommandOutcome(
                arc="castle_intrigue",
                method=request.method,
                activate_arc=True,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
            )

        res = resources.clone()
        sess = _load_ci_from_resources(snapshot, res)
        if sess is None:
            sess = _create_fresh_ci_from_resources(res, "slice1")

        xp_before = sess.state.party_xp
        gp_before = sess.state.party_gp
        rounds_before = sess.state.elapsed_rounds
        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        note = ""

        try:
            if method == "travel_to":
                note = sess.travel_to(str(params["destination"]))
            elif method == "rest":
                rkind: Literal["short", "long"] = params["kind"]
                note = sess.rest(rkind)
                rest_recovery = rkind
                update_last_rest_round = (rkind == "long")
            elif method == "buy_establishment_supply":
                note = sess.buy_establishment_supply(str(params["item_id"]))
            elif method == "arm_tactical_prep":
                note = sess.arm_tactical_prep(str(params["item_id"]))
            elif method == "hear_merry_legs_briefing":
                note = sess.hear_merry_legs_briefing()
            elif method == "eavesdrop_honorable_men_alcove":
                note = sess.eavesdrop_honorable_men_alcove()
            elif method == "decipher_deep_vault_tally_thoth":
                note = sess.decipher_deep_vault_tally_thoth()
            elif method == "authenticate_royal_seal_thoth":
                note = sess.authenticate_royal_seal_thoth()
            elif method == "consult_thil_emporium":
                note = sess.consult_thil_emporium()
            elif method == "join_viz_club_at_emporium":
                note = sess.join_viz_club_at_emporium()
            elif method == "sell_viz_at_emporium":
                note = sess.sell_viz_at_emporium(int(params["amount"]))
            elif method == "audit_thanes_caravan_ledger":
                note = sess.audit_thanes_caravan_ledger()
            elif method == "charter_abrams_coaster":
                note = sess.charter_abrams_coaster()
            elif method == "parley_honorable_men_cellar":
                note = sess.parley_honorable_men_cellar()
            elif method == "search_driftwood_shipwreck":
                note = sess.search_driftwood_shipwreck()
            elif method == "calm_thornbrush_boar_trails":
                note = sess.calm_thornbrush_boar_trails()
            elif method == "infiltrate_sandstone_chasms":
                note = sess.infiltrate_sandstone_chasms()
            elif method == "unseal_deep_vault_stair":
                note = sess.unseal_deep_vault_stair()
            elif method == "bind_construct_gallery_passphrase":
                note = sess.bind_construct_gallery_passphrase()
            elif method == "survey_blood_scriptorium":
                note = sess.survey_blood_scriptorium()
            elif method == "banish_scriptorium_mirror_daylight":
                note = sess.banish_scriptorium_mirror_daylight()
            elif method == "inspect_crucible_plinth":
                note = sess.inspect_crucible_plinth()
            elif method == "stabilize_crucible_shutdown":
                note = sess.stabilize_crucible_shutdown()
            elif method == "seal_civic_accord":
                note = sess.seal_civic_accord(params["choice"])
        except (ValueError, KeyError) as exc:
            raise ArcTransitionRejectedError(str(exc), arc="castle_intrigue", method=request.method) from exc

        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        messages = [note] if note else [current_description(sess)]
        xp_delta = max(0, int(sess.state.party_xp) - int(xp_before))
        gp_delta = int(sess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_castle_intrigue_ledgers(res, sess)

        staged = ArcSliceSnapshot(
            arc="castle_intrigue",
            slice=effective_slice,
            snapshot_json=dump_castle_intrigue_session(sess),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="castle_intrigue",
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
        res = resources.clone() if snapshot.snapshot_json else resources
        sess = _load_ci_from_resources(snapshot, res) if snapshot.snapshot_json else None
        in_slice2 = (
            snapshot.slice == "slice2" or (sess is not None and sess.state.slice2_unlocked)
        ) and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_castle_intrigue_slice1",
                    arc="castle_intrigue",
                    slice="slice1",
                    title="Castle Blackmarsh Quarters & the Grey Sea Isles",
                    subtitle="Merry Legs, Temple of Thoth, Thil's Emporium, Abrams Coasters, Matthew Thanes, Honorable Men & Outer Isles",
                    level_band=[6, 8],
                    map_url=CASTLE_INTRIGUE_MAP_URL,
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "castle_intrigue" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_castle_intrigue",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_castle_intrigue_slice2",
                arc="castle_intrigue",
                slice="slice2",
                title="Deeper Undercastle — Atacyl's Sealed Vaults",
                subtitle="Construct Gallery, Sunken Blood-Scriptorium, Sealed Viz Crucible & Governor Tyrilas's Civic Accord",
                level_band=[8, 10],
                map_url=CASTLE_INTRIGUE_SLICE2_MAP_URL,
                started=in_slice2,
                active=(request.active_arc == "castle_intrigue" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_castle_intrigue",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            ci_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_CASTLE_INTRIGUE_SLICES else "slice1"
            resume_part = "Town Quarters & Grey Sea" if ci_slice == "slice1" else "Deeper Undercastle Vaults"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:castle_intrigue:enter",
                    label=(
                        f"Castle Blackmarsh Intrigue & Deeper Undercastle (Resume — {resume_part})"
                        if snapshot.snapshot_json
                        else "Castle Blackmarsh Intrigue & Deeper Undercastle (Levels 6–10)"
                    ),
                    detail=(
                        "Visit Merry Legs, Temple of Thoth, Thil's Emporium, Abrams Wharves, Matthew Thanes & the Company of Honorable Men; "
                        "sail to Driftwood, Thornbrush & Sandstone Isles; and unseal Atacyl's deepest vaults beneath the castle."
                    ),
                    arc="hub",
                    method="enter_castle_intrigue",
                    params={"slice": ci_slice},
                    variant="travel",
                )
            )

        arc_view = _build_castle_intrigue_view_dict(res, sess, list(snapshot.messages)) if sess is not None else None
        return ArcProjectionOutcome(
            arc="castle_intrigue",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=(sess is not None and not sess.state.slice2_unlocked),
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        res = resources.clone()
        sess = _load_ci_from_resources(snapshot, res)
        if sess is None:
            sess = _create_fresh_ci_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"

        enc_id = request.encounter_id
        spec = ENCOUNTER_SPECS.get(enc_id)
        if spec is None:
            raise ArcTransitionRejectedError(
                f"unknown_castle_intrigue_encounter:{enc_id}",
                code="unknown_castle_intrigue_encounter",
                arc="castle_intrigue",
                method="start_tactical_combat",
            )
        if enc_id == "encounter.bmci.deep_vault_constructs" and not sess.state.deep_vault_unsealed:
            raise ArcTransitionRejectedError(
                "unseal_deep_vault_stair_first",
                code="deep_vault_stair_sealed",
                arc="castle_intrigue",
                method="start_tactical_combat",
            )

        combatant_specs = [
            ArcCombatantSpec(actor_id=eid, name=ename, creature_ref=cref)
            for eid, ename, cref in spec["enemies"]
        ]
        consumed = sess.consume_armed_preps()
        prep = ArcCastleIntriguePrepConfig(**consumed)
        extra_logs: list[tuple[str, str, str]] = []
        if consumed["antitoxin_active"]:
            extra_logs.append(
                ("buff", "Thoth Antitoxin Draught", "Herbal antitoxin grants Poison Resistance and Advantage vs. Poisoned!")
            )
        if consumed["sun_lens_active"]:
            extra_logs.append(
                ("buff", "Temple of Thoth Solar-Prism Lantern", "Focused sunlight triggers Vampire Weakness and Shadow/Wraith Disadvantage!")
            )
        if consumed["vault_anchor_active"]:
            extra_logs.append(
                ("buff", "Thil's Vault-Anchor Charm", "Bright Empire ward shields maximum Hit Points and adds +1 weapon attack & damage!")
            )
        if consumed["alchemist_tinder_active"]:
            extra_logs.append(
                ("buff", "Emporium Alchemical Fire-Flasks", "Volatile fire-flasks add +1d6 Fire damage on weapon hits!")
            )

        msg = f"Engaged {spec['title']}!"
        staged = ArcSliceSnapshot(
            arc="castle_intrigue",
            slice=effective_slice,
            snapshot_json=dump_castle_intrigue_session(sess),
            messages=[msg],
        )
        k1, k3 = _merged_castle_intrigue_ledgers(res, sess)
        return ArcCombatSetupOutcome(
            arc="castle_intrigue",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(sync_gold=True, k1_factions=k1, k3_travel=k3),
            combat_setup=ArcCombatSetup(
                arc="castle_intrigue",
                encounter_id=enc_id,
                title=str(spec["title"]),
                combatant_specs=combatant_specs,
                can_withdraw=True,
                sunlight_active=consumed["sun_lens_active"],
                castle_intrigue_prep=prep,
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
            note = f"Defeated in {result.title}. The party withdraws safely to regroup."
            staged = ArcSliceSnapshot(
                arc="castle_intrigue",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="castle_intrigue",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        res = resources.clone()
        sess = _load_ci_from_resources(snapshot, res)
        if sess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="castle_intrigue",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="castle_intrigue",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                ),
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        xp_before = sess.state.party_xp
        gp_before = sess.state.party_gp
        rounds_before = sess.state.elapsed_rounds
        ci_note = settle_castle_intrigue_victory(sess, result.encounter_id)
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        messages = [f"Victory in {result.title}!", ci_note]
        xp_delta = max(0, int(sess.state.party_xp) - int(xp_before))
        gp_delta = int(sess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_castle_intrigue_ledgers(res, sess)

        staged = ArcSliceSnapshot(
            arc="castle_intrigue",
            slice=effective_slice,
            snapshot_json=dump_castle_intrigue_session(sess),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="castle_intrigue",
            outcome_kind="victory",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                recover_all_downed_to_1hp=True,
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
                arc="castle_intrigue",
                method="retreat",
            )
        note = f"Withdrew from {result.title} to regroup."
        staged = ArcSliceSnapshot(
            arc="castle_intrigue",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="castle_intrigue",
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
                arc="castle_intrigue",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "party_still_standing",
                code="party_still_standing",
                arc="castle_intrigue",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party recovers safely to plan another approach."
        staged = ArcSliceSnapshot(
            arc="castle_intrigue",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="castle_intrigue",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_castle_intrigue_adapter() -> CastleIntrigueArcAdapter:
    return CastleIntrigueArcAdapter()
