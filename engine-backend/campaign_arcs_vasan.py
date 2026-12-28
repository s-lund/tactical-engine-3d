"""Campaign integration for Blackmarsh — Vasan Succession & Coastal Conflict (L6–10).

Adapts the deterministic ``adventure.vasan_operations`` slices onto normal Blackmarsh
campaigns (``campaign_arcs.py``): real party XP / gold / elapsed rounds, Schema-13
``k1_factions`` / ``k3_travel`` ledgers, d20 skill checks rolled from the actual heroes,
and live 3D ``GameSession`` battles for 2706 / 2015 / 1406 / 2704 / 2505 / 2509.

A3 Adapter & A4 Registration / Legacy Retirement Notes:
- Implements ``VasanArcAdapter`` (factory ``build_vasan_adapter()``) conforming to
  ``campaign_arc_contract.RegionalArcAdapter`` with zero direct storage commits and
  zero imports from ``campaign_arcs``.
- A4 Registration (``engine-backend/campaign_arcs.py``):
    from campaign_arcs_vasan import build_vasan_adapter
    REGIONAL_ARC_REGISTRY.register(build_vasan_adapter())
- A4 Arena Wiring Note (``_build_arc_combat_context`` in ``campaign_arcs.py``):
  Consume ``setup.ragnar_sober`` (when not None, call
  ``apply_ragnar_stupor_state(ragnar, sober=setup.ragnar_sober)``) and
  ``setup.mode == "holmgang"`` / ``setup.holmgang_leader_id``
  (``game.surrender_trigger = "holmgang_yield"``) so adapter-launched Vasan
  combats apply King Ragnar's stupor state and holmgang surrender identically to
  ``build_vasan_arena``.
- A4 Legacy Retirement (after ``VasanArcAdapter`` is registered):
  Retire the transitional ``vasan`` branches in ``campaign_arcs.py``
  (``enter_vasan``, ``advance_vasan_slice2``, ``apply_vasan_intent``,
  ``settle_vasan_victory``, ``vasan_hub_hooks``, ``build_vasan_view``,
  and the ``ctx.arc == "vasan"`` defeat/retreat/concede blocks). Keep
  ``spawn_vasan_unit`` for ``_spawn_arc_unit`` (or route via ``vasan:``).

Design locks (docs/adventures/blackmarsh/vasan/GRILL_DECISIONS.md):
- No forced succession winner: all four Thingstead outcomes persist.
- No ship-to-ship combat engine, no 150/200-warrior spawns: bounded 3-stage 1406 force.
- Hook-triggered clocks (1406 sunrise raid, 2704 Daretop succession) tick only on
  committed campaign rounds.
- Honor holmgang: the duel leader yields at <= 25% HP (GameSession surrender trigger).

Rules authority: rules/SRD_CC_v5.2.pdf only (attribution in NOTICE). Blackmarsh setting
text: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

import json
import random
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure import district_services as services
from adventure.k1_factions import (
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    FactionLedgerState,
    FactionStanding,
    tier_for_reputation,
)
from adventure.k3_travel import TravelLedgerState, restock_supplies
from adventure.vasan_operations import (
    EGIL_THREE_STAGE_FORCE,
    TAVIS_RESTORE_GP,
    TAVIS_SCROLL_STOCK,
    succession_ending_id,
    VASAN_K3_CLOCKS,
    VASAN_K3_LEGS,
    VASAN_KNOWLEDGE,
    VASAN_WITNESS_REPORTS,
    VasanSlice1Session,
    VasanSlice2Session,
    _scroll_legal_for_class,
)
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
    StrictBool,
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)
from models import Unit, Vec3
from srd.checks import SKILL_ABILITY
from srd.creatures_vasan import (
    apply_ragnar_stupor_state,
    apply_vasan_block,
    compute_egil_raid_modifiers,
    resolve_vasan_creature,
)
from srd.dice import ability_modifier

VasanSession = VasanSlice1Session | VasanSlice2Session

VASAN_MAP_URL = "/assets/scenes/blackmarsh_vasan/vasan_coast_map-v1.png"

VASAN_SCENES: dict[str, str] = {
    "loc.bmv.ysby_harbor": "/assets/scenes/blackmarsh_vasan/ysby_harbor-v1.png",
    "loc.bmv.tavis_shrine": "/assets/scenes/blackmarsh_vasan/tavis_shrine-v1.png",
    "loc.bmv.kostbera_hut": "/assets/scenes/blackmarsh_vasan/kostbera_hut-v1.png",
    "loc.bmv.crab_shoals": "/assets/scenes/blackmarsh_vasan/crab_shoals-v1.png",
    "loc.bmv.supply_cove": "/assets/scenes/blackmarsh_vasan/supply_cove-v1.png",
    "loc.bmv.egil_anchorage": "/assets/scenes/blackmarsh_vasan/egil_anchorage-v1.png",
    "loc.bmv.taldane_hall": "/assets/scenes/blackmarsh_vasan/taldane_hall-v1.png",
    "loc.bmv.gamla_thingstead": "/assets/scenes/blackmarsh_vasan/gamla_thingstead-v1.png",
    "loc.bmv.daretop_hall": "/assets/scenes/blackmarsh_vasan/daretop_hall-v1.png",
    "loc.bmv.thingstead_council": VASAN_MAP_URL,
}

VASAN_HEX: dict[str, str] = {
    "loc.bmv.ysby_harbor": "2411",
    "loc.bmv.tavis_shrine": "1515",
    "loc.bmv.kostbera_hut": "2707",
    "loc.bmv.crab_shoals": "2706",
    "loc.bmv.supply_cove": "2015",
    "loc.bmv.egil_anchorage": "1406",
    "loc.bmv.taldane_hall": "2505",
    "loc.bmv.gamla_thingstead": "2509",
    "loc.bmv.daretop_hall": "2704",
    "loc.bmv.thingstead_council": "2505",
}

VASAN_LOCATION_TEXT: dict[str, str] = {
    "loc.bmv.ysby_harbor": "bmv1.loc.ysby_harbor",
    "loc.bmv.tavis_shrine": "bmv1.loc.tavis_shrine",
    "loc.bmv.kostbera_hut": "bmv1.loc.kostbera_hut",
    "loc.bmv.crab_shoals": "bmv1.loc.crab_shoals",
    "loc.bmv.supply_cove": "bmv1.loc.supply_cove",
    "loc.bmv.egil_anchorage": "bmv1.loc.egil_anchorage",
    "loc.bmv.taldane_hall": "bmv2.loc.taldane_hall",
    "loc.bmv.gamla_thingstead": "bmv2.loc.gamla_thingstead",
    "loc.bmv.daretop_hall": "bmv2.loc.daretop_hall",
    "loc.bmv.thingstead_council": "bmv2.loc.thingstead_council",
}

VASAN_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "bjarni": ("Chief Bjarni", "Ysby Harbor Chief", "/assets/sprites/portraits/chief_bjarni/chief_bjarni_portrait.png"),
    "tavis": ("Tavis of Mannann", "Sea-Priest of Mannann", "/assets/sprites/portraits/tavis_mannann/tavis_mannann_portrait.png"),
    "kostbera": ("Kostbera the Seeress", "Driftwood Hut Seeress", "/assets/sprites/portraits/kostbera_seeress/kostbera_seeress_portrait.png"),
    "giant_crab": ("Giant Crab", "Reef Shoals", "/assets/sprites/portraits/giant_crab/giant_crab_portrait.png"),
    "egil": ("Egil Longhair", "Vasan Raiding Captain", "/assets/sprites/portraits/egil_longhair/egil_longhair_portrait.png"),
    "ragnar": ("King Ragnar the Ringless", "King of Castle Taldane", "/assets/sprites/portraits/king_ragnar/king_ragnar_portrait.png"),
    "yngvar": ("Chief Yngvar", "Chief of Gamla", "/assets/sprites/portraits/chief_yngvar/chief_yngvar_portrait.png"),
    "kalfvald": ("Chief Kalfvald", "Chief of Daretop", "/assets/sprites/portraits/chief_kalfvald/chief_kalfvald_portrait.png"),
    "hamdir": ("Hamdir", "Daretop Heir", "/assets/sprites/portraits/hamdir/hamdir_portrait.png"),
}

# Native Vasan combatant sprites (giant_crab, vasan_berserker, vasan_huscarl);
# reef_crab_matriarch uses giant_crab (2x2 footprint) until its remaining poses complete.
VASAN_STANDIN_KINDS: dict[str, str] = {
    "giant_crab": "giant_crab",
    "reef_crab_matriarch": "reef_crab_matriarch",
    "berserker": "vasan_berserker",
    "warrior_infantry": "vasan_huscarl",
    "vasan_huscarl": "vasan_huscarl",
    "pirate": "bandit_short_sword",
    "pirate_captain": "river_bandit",
    "priest": "cleric",
    "druid": "cleric",
    "egil_longhair": "vasan_berserker",
    "hamdir": "vasan_huscarl",
    "chief_kalfvald": "vasan_huscarl",
    "king_ragnar": "vasan_huscarl",
    "chief_yngvar": "vasan_berserker",
    "chief_bjarni": "vasan_huscarl",
    "tavis_mannann": "cleric",
    "kostbera_seeress": "cleric",
}

LEADER_NAMES: dict[str, str] = {
    "reef_crab_matriarch": "Reef Crab Matriarch",
    "egil_longhair": "Egil Longhair",
    "hamdir": "Hamdir",
    "king_ragnar": "King Ragnar the Ringless",
    "chief_yngvar": "Chief Yngvar",
}

# Vasan names for blocks whose SRD chassis has another name ("Warrior Veteran").
RANK_NAMES: dict[str, str] = {
    "vasan_huscarl": "Vasan Huscarl",
}

ENCOUNTER_TITLES: dict[str, str] = {
    "encounter.bmv.crab_shoals": "Giant-Crab Reef Shoals",
    "encounter.bmv.supply_guards": "Vasan Supply-Cove Picket",
    "encounter.bmv.egil_vanguard": "Egil's Landing Vanguard",
    "encounter.bmv.egil_command": "Egil Longhair's Command Strand",
    "encounter.bmv.daretop_hamdir": "Daretop Yard (Hamdir)",
    "encounter.bmv.taldane_ragnar": "Castle Taldane High Seat (King Ragnar)",
    "encounter.bmv.gamla_yngvar": "Gamla Thingstead (Chief Yngvar)",
}

ENCOUNTER_LOCATIONS: dict[str, str] = {
    "encounter.bmv.crab_shoals": "loc.bmv.crab_shoals",
    "encounter.bmv.supply_guards": "loc.bmv.supply_cove",
    "encounter.bmv.egil_vanguard": "loc.bmv.egil_anchorage",
    "encounter.bmv.egil_command": "loc.bmv.egil_anchorage",
    "encounter.bmv.daretop_hamdir": "loc.bmv.daretop_hall",
    "encounter.bmv.taldane_ragnar": "loc.bmv.taldane_hall",
    "encounter.bmv.gamla_yngvar": "loc.bmv.gamla_thingstead",
}

HOLMGANG_LEADERS: dict[str, str] = {
    "encounter.bmv.egil_command": "egil_longhair",
    "encounter.bmv.daretop_hamdir": "hamdir",
    "encounter.bmv.taldane_ragnar": "king_ragnar",
    "encounter.bmv.gamla_yngvar": "chief_yngvar",
}

SETTLEMENT_LOCATIONS: frozenset[str] = frozenset({
    "loc.bmv.ysby_harbor",
    "loc.bmv.taldane_hall",
    "loc.bmv.gamla_thingstead",
    "loc.bmv.daretop_hall",
})
FORTIFIED_LOCATIONS: frozenset[str] = frozenset({
    "loc.bmv.ysby_harbor",
    "loc.bmv.tavis_shrine",
    "loc.bmv.taldane_hall",
    "loc.bmv.gamla_thingstead",
    "loc.bmv.daretop_hall",
})
PROVISION_GP_PER_DAY = 2  # SRD 5.2 Rations 5 SP/day x 4 heroes (Equipment -> Adventuring Gear)
PROVISION_DAYS = 4
SIGNET_HAGGLE_FAILED = "fact.bmv.signet_haggle_failed"
SIGNET_HOOK_LOCATION = "loc.bm.harbor"  # additive 0913 jeweler lead (CASTLE_BLACKMARSH_SIGNET_HOOK)
SLICE1_DONE = frozenset({"broken", "raid_weathered"})

OMEN_LABELS: dict[str, str] = {
    "red_tide_1406": "Red Tide over the Leeward Reefs",
    "failing_heart_2704": "Failing Heart at Daretop",
    "severed_seal_2505": "Severed Seal of Castle Taldane",
}

# ---------------------------------------------------------------------------
# Session load / create / persist
# ---------------------------------------------------------------------------


def dump_vasan_session(sess: VasanSession) -> str:
    return json.dumps(sess.export_schema13_payload(), sort_keys=True)


def is_slice2(sess: VasanSession) -> bool:
    return isinstance(sess, VasanSlice2Session)


def _hero_ids(state) -> list[str]:
    return sorted(state.party.records)[:4]


def _sync_session_from_state(sess: VasanSession, state) -> None:
    """Party gold/XP/size, K1 standings and K3 supplies come from the live campaign."""
    vs = sess.state
    vs.party_gp = max(0, int(state.party.currency_gp))
    vs.party_xp = max(0, sum(int(r.xp) for r in state.party.records.values()))
    hero_ids = _hero_ids(state)
    vs.party_size = max(1, min(4, len(hero_ids)))
    vs.hero_ids = hero_ids
    from adventure.vasan_operations import _UnitStub

    sess.units = {hid: _UnitStub() for hid in hero_ids}
    for fid, standing in state.k1_factions.standings.items():
        if fid in BLACKMARSH_FACTIONS:
            vs.k1_factions.standings[fid] = standing.model_copy(deep=True)
    vs.k3_travel.supplies = state.k3_travel.supplies.model_copy(deep=True)
    sess._catchup_xp = 0  # type: ignore[attr-defined]
    if state.elapsed_rounds > vs.elapsed_rounds:
        # Campaign time committed elsewhere still ticks Vasan hook-triggered clocks;
        # a fail-forward reward claimed during catch-up is paid on the next transaction.
        base_xp = vs.party_xp
        sess.elapse_committed_rounds(state.elapsed_rounds - vs.elapsed_rounds)
        sess._catchup_xp = vs.party_xp - base_xp  # type: ignore[attr-defined]


def sync_vasan_to_state(st, sess: VasanSession) -> None:
    """Propagate authoritative Vasan K1/K3 onto the Schema-13 campaign ledgers."""
    vs = sess.state
    for fid, standing in vs.k1_factions.standings.items():
        if fid in BLACKMARSH_FACTIONS:
            st.k1_factions.standings[fid] = standing.model_copy(deep=True)
    vasans = st.k1_factions.standings.get("faction.bm.vasans")
    if vasans is not None and not vasans.known_to_party:
        st.k1_factions.standings["faction.bm.vasans"] = vasans.model_copy(update={"known_to_party": True})
    for kid in VASAN_KNOWLEDGE:
        if kid in vs.k1_factions.knowledge:
            st.k1_factions.knowledge[kid] = vs.k1_factions.knowledge[kid].model_copy(deep=True)
    for rid, report in vs.k1_factions.witness_reports.items():
        if rid in VASAN_WITNESS_REPORTS:
            st.k1_factions.witness_reports[rid] = report.model_copy(deep=True)
    for cid in VASAN_K3_CLOCKS:
        if cid in vs.k3_travel.clocks:
            st.k3_travel.clocks[cid] = vs.k3_travel.clocks[cid].model_copy(deep=True)
    force = vs.k3_travel.large_forces.get("force.bm.1406.egil_fleet")
    if force is not None:
        st.k3_travel.large_forces["force.bm.1406.egil_fleet"] = force.model_copy(deep=True)
    st.k3_travel.supplies = vs.k3_travel.supplies.model_copy(deep=True)


def load_vasan_session(state, stored) -> VasanSession | None:
    if not stored.vasan_json:
        return None
    payload = json.loads(stored.vasan_json)
    if stored.vasan_slice == "slice2":
        sess: VasanSession = VasanSlice2Session.from_schema13_payload(payload)
    else:
        sess = VasanSlice1Session.from_schema13_payload(payload)
    _sync_session_from_state(sess, state)
    return sess


def _seed_new_session(sess: VasanSession, state) -> None:
    sess.state.elapsed_rounds = state.elapsed_rounds
    for fid, standing in state.k1_factions.standings.items():
        if fid in BLACKMARSH_FACTIONS:
            sess.state.k1_factions.standings[fid] = standing.model_copy(deep=True)
    if "faction.bm.vasans" not in state.k1_factions.standings:
        rep = BLACKMARSH_FACTIONS["faction.bm.vasans"].initial_reputation
        sess.state.k1_factions.standings["faction.bm.vasans"] = FactionStanding(
            faction_id="faction.bm.vasans", reputation=rep, tier=tier_for_reputation(rep), known_to_party=True
        )
    _sync_session_from_state(sess, state)


def create_fresh_vasan_session(state, slice_name: Literal["slice1", "slice2"]) -> VasanSession:
    if slice_name == "slice2":
        sess: VasanSession = VasanSlice2Session.create_standalone(
            party_xp=sum(int(r.xp) for r in state.party.records.values()),
            party_gp=state.party.currency_gp,
        )
    else:
        sess = VasanSlice1Session.create_new(
            party_xp=sum(int(r.xp) for r in state.party.records.values()),
            party_gp=state.party.currency_gp,
        )
    _seed_new_session(sess, state)
    return sess


def promote_to_slice2(state, sess: VasanSession) -> VasanSlice2Session:
    if isinstance(sess, VasanSlice2Session):
        return sess
    if sess.state.quests.get("quest.bmv.coastal_raiders") not in SLICE1_DONE:
        raise ValueError("vasan_slice1_coastal_raiders_unresolved")
    s2 = VasanSlice2Session.from_slice1_snapshot(sess.export_schema13_payload())
    _sync_session_from_state(s2, state)
    return s2


def can_advance_slice2(sess: VasanSession) -> bool:
    return not is_slice2(sess) and sess.state.quests.get("quest.bmv.coastal_raiders") in SLICE1_DONE


def location_name(sess: VasanSession, loc_id: str) -> str:
    if loc_id == "loc.bm.harbor":
        return "Castle Blackmarsh Harbor"
    tid = VASAN_LOCATION_TEXT.get(loc_id)
    if tid is not None:
        try:
            return sess.text(tid)
        except KeyError:
            pass
    return loc_id.split(".")[-1].replace("_", " ").title()


def current_description(sess: VasanSession) -> str:
    vs = sess.state
    loc = vs.location
    if loc == "loc.bm.harbor":
        return (
            "Tarred timber quays crowd Castle Blackmarsh's anchorage where coastal cogs unload salt fish "
            "and charter skiffs wait for fair wind toward the Vasan islands."
        )
    facts = vs.facts
    tid = {
        "loc.bmv.ysby_harbor": "bmv1.ysby.desc",
        "loc.bmv.tavis_shrine": "bmv1.tavis.desc",
        "loc.bmv.kostbera_hut": "bmv1.kostbera.desc",
        "loc.bmv.crab_shoals": "bmv1.crab_shoals.cleared" if vs.quests.get("quest.bmv.crab_hunt") == "completed" else "bmv1.crab_shoals.guarded",
        "loc.bmv.supply_cove": "bmv1.supply_cove.cleared" if "fact.bmv.supply_cove_resolved" in facts else "bmv1.supply_cove.guarded",
        "loc.bmv.egil_anchorage": (
            "bmv1.egil.raid_executed" if vs.quests.get("quest.bmv.coastal_raiders") == "raid_weathered"
            else "bmv1.egil.cleared" if "fact.bmv.egil_fleet_broken" in facts else "bmv1.egil.guarded"
        ),
        "loc.bmv.taldane_hall": (
            "bmv2.taldane.fallen" if not vs.ragnar_alive
            else "bmv2.taldane.sober" if vs.ragnar_sober else "bmv2.taldane.drunk"
        ),
        "loc.bmv.gamla_thingstead": "bmv2.gamla.resolved" if "fact.bmv.gamla_reckoned" in facts else "bmv2.gamla.guarded",
        "loc.bmv.daretop_hall": "bmv2.daretop.resolved" if "fact.bmv.daretop_settled" in facts else "bmv2.daretop.initial",
        "loc.bmv.thingstead_council": (
            succession_ending_id(vs) if vs.succession_outcome != "unresolved" else "bmv2.moot.desc"
        ),
    }.get(loc)
    if tid is None:
        return location_name(sess, loc)
    try:
        return sess.text(tid)
    except KeyError:
        return location_name(sess, loc)


# ---------------------------------------------------------------------------
# Real d20 skill checks from the campaign party
# ---------------------------------------------------------------------------


def skill_bonus(state, hero_id: str, skill: str) -> int:
    unit = state.party.units[hero_id]
    rec = state.party.records[hero_id]
    bonus = ability_modifier(getattr(unit, SKILL_ABILITY[skill]))
    if skill in rec.skills:
        bonus += unit.proficiency_bonus * (2 if skill in (unit.expertise_skills or []) else 1)
    return bonus


def living_hero_ids(state) -> list[str]:
    return [hid for hid in sorted(state.party.records) if not state.party.units[hid].dead and state.party.units[hid].hp > 0]


def best_hero(state, skills: tuple[str, ...]) -> tuple[str, str, int]:
    living = living_hero_ids(state) or sorted(state.party.records)
    best = max(
        ((hid, sk, skill_bonus(state, hid, sk)) for hid in living for sk in skills),
        key=lambda row: (row[2], row[0]),
    )
    return best


def roll_check(state, rng: random.Random, skills: tuple[str, ...]) -> tuple[int, str, str, int, int]:
    """Best-qualified living hero rolls a d20 + skill (Playing the Game -> Ability Checks, SRD 5.2)."""
    hid, sk, bonus = best_hero(state, skills)
    d20 = rng.randint(1, 20)
    return d20 + bonus, hid, sk, d20, bonus


def _check_note(state, total: int, hid: str, sk: str, d20: int, bonus: int, dc: int) -> str:
    name = state.party.records[hid].name
    verdict = "success" if total >= dc else "failure"
    return f"{name} rolls {sk.replace('_', ' ').title()} {d20}{bonus:+d} = {total} vs DC {dc}: {verdict}."


# ---------------------------------------------------------------------------
# Live combat specs, spawning & settlement
# ---------------------------------------------------------------------------


def spawn_vasan_unit(actor_id: str, name: str, creature_id: str, x: int, y: int) -> Unit:
    blk = resolve_vasan_creature(creature_id)
    kind = VASAN_STANDIN_KINDS.get(blk.id, "barbarian")
    # The stat block alone defines this creature; a class sheet under it would leak class features.
    unit = Unit(
        id=actor_id,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="S",
    )
    apply_vasan_block(unit, blk)
    return unit


def encounter_roster(sess: VasanSession, enc_id: str, mode: str) -> list[str]:
    vs = sess.state
    fixture = {e["id"]: e for e in sess.fixture.get("encounters", [])}
    if enc_id == "encounter.bmv.egil_vanguard":
        prof = compute_egil_raid_modifiers(
            supply_guards_broken=vs.supply_guards_broken,
            provisions_burned=vs.provisions_burned,
            signal_warned=vs.signal_warned,
        )
        return ["berserker"] * prof.vanguard_berserkers + ["warrior_infantry"] * prof.vanguard_infantry
    if enc_id == "encounter.bmv.egil_command":
        if mode == "holmgang":
            return ["egil_longhair"]
        prof = compute_egil_raid_modifiers(
            supply_guards_broken=vs.supply_guards_broken,
            provisions_burned=vs.provisions_burned,
            signal_warned=vs.signal_warned,
        )
        return ["egil_longhair"] + ["vasan_huscarl"] * min(3, prof.anchorage_huscarls)
    if mode == "holmgang" and enc_id in HOLMGANG_LEADERS:
        return [HOLMGANG_LEADERS[enc_id]]
    spec = fixture.get(enc_id)
    if spec is None:
        raise ValueError(f"unknown_vasan_encounter:{enc_id}")
    return [c["creature_id"] for c in spec["combatants"]]


def encounter_available(sess: VasanSession, enc_id: str, mode: str) -> str | None:
    """Return a refusal reason, or None when this live battle may start now."""
    vs = sess.state
    if ENCOUNTER_LOCATIONS.get(enc_id) != vs.location:
        return "not_at_encounter_location"
    if mode == "holmgang" and enc_id not in HOLMGANG_LEADERS:
        return "holmgang_not_offered"
    if enc_id == "encounter.bmv.crab_shoals":
        return "crab_trial_already_resolved" if vs.quests.get("quest.bmv.crab_hunt") == "completed" else None
    if enc_id == "encounter.bmv.supply_guards":
        return "supply_cove_already_resolved" if "fact.bmv.supply_cove_resolved" in vs.facts else None
    if enc_id in {"encounter.bmv.egil_vanguard", "encounter.bmv.egil_command"}:
        sunrise = vs.k3_travel.clocks.get("clock.bm.1406.sunrise_raid")
        if sunrise is not None and sunrise.status == "expired":
            return "egil_raid_already_executed_at_sunrise"
        force = vs.k3_travel.large_forces.get("force.bm.1406.egil_fleet")
        done = set(force.completed_stages) if force else set()
        if enc_id == "encounter.bmv.egil_vanguard":
            return "egil_vanguard_already_resolved" if EGIL_THREE_STAGE_FORCE[1].stage_id in done else None
        if EGIL_THREE_STAGE_FORCE[2].stage_id in done:
            return "egil_command_already_resolved"
        if EGIL_THREE_STAGE_FORCE[1].stage_id not in done:
            return "egil_vanguard_first"
        return None
    if enc_id == "encounter.bmv.daretop_hamdir":
        if "fact.bmv.daretop_settled" in vs.facts:
            return "daretop_crisis_already_settled"
        return None if vs.hamdir_alive else "hamdir_already_dead"
    if enc_id == "encounter.bmv.taldane_ragnar":
        if not vs.ragnar_alive or vs.ragnar_yielded:
            return "ragnar_already_resolved"
        return None
    if enc_id == "encounter.bmv.gamla_yngvar":
        if "fact.bmv.gamla_reckoned" in vs.facts or not vs.yngvar_alive:
            return "gamla_already_reckoned"
        return None
    return "unknown_vasan_encounter"


def build_vasan_arena(st, rng, sess: VasanSession, enc_id: str, mode: str, shared_consumables=None):
    from campaign_arcs import _build_arc_arena

    reason = encounter_available(sess, enc_id, mode)
    if reason is not None:
        raise ValueError(reason)
    roster = encounter_roster(sess, enc_id, mode)
    counts: dict[str, int] = {}
    specs: list[tuple[str, str, str]] = []
    for creature in roster:
        counts[creature] = counts.get(creature, 0) + 1
        blk = resolve_vasan_creature(creature)
        label = LEADER_NAMES.get(creature) or f"{RANK_NAMES.get(creature, blk.srd_ref)} {counts[creature]}"
        specs.append((f"bmv_{creature}_{counts[creature]}", label, f"vasan:{creature}"))
    title = ENCOUNTER_TITLES.get(enc_id, enc_id)
    if mode == "holmgang":
        title += " · Honor Holmgang"
    game = _build_arc_arena(
        st,
        rng,
        encounter_id=enc_id,
        title=title,
        combatant_specs=specs,
        shared_consumables=shared_consumables,
    )
    leader_id: str | None = None
    if enc_id in HOLMGANG_LEADERS:
        leader_id = f"bmv_{HOLMGANG_LEADERS[enc_id]}_1"
    ragnar = game.units.get("bmv_king_ragnar_1")
    if ragnar is not None:
        apply_ragnar_stupor_state(ragnar, sober=sess.state.ragnar_sober)
    if mode == "holmgang" and leader_id is not None:
        game.surrender_trigger = "holmgang_yield"
        game.holmgang_leader_id = leader_id
        game._push_log(
            "check",
            actor="Holmgang",
            text="Hazel stakes mark the holmgang circle: the challenger yields at a quarter of their Hit Points.",
        )
    return game, title, leader_id


def settle_vasan_victory(sess: VasanSession, enc_id: str, mode: str, game, leader_id: str | None) -> dict[str, Any]:
    leader = game.units.get(leader_id or "") if leader_id else None
    yielded = bool(leader is not None and leader.surrendered and leader.hp > 0)
    if enc_id == "encounter.bmv.crab_shoals":
        return sess.resolve_crab_island_trial(method="combat")
    if enc_id == "encounter.bmv.supply_guards":
        return sess.sabotage_or_clear_supply_cove(method="combat")
    if enc_id == "encounter.bmv.egil_vanguard":
        return sess.resolve_egil_fleet_stage("vanguard", method="combat")
    if enc_id == "encounter.bmv.egil_command":
        return sess.resolve_egil_fleet_stage("command", method="holmgang_yield" if yielded else "combat")
    if enc_id == "encounter.bmv.daretop_hamdir":
        return sess.resolve_daretop_crisis(action="duel_hamdir_yield" if yielded else "duel_hamdir_lethal")
    if enc_id == "encounter.bmv.taldane_ragnar":
        return sess.taldane_ragnar_audience(action="holmgang_yield" if yielded else "combat")
    if enc_id == "encounter.bmv.gamla_yngvar":
        return sess.resolve_gamla_reckoning(action="holmgang_yield" if yielded else "combat")
    raise ValueError(f"unknown_vasan_settlement:{enc_id}")


def result_messages(sess: VasanSession, result: Any, extra: list[str] | None = None) -> list[str]:
    msgs: list[str] = list(extra or [])
    if isinstance(result, dict):
        for key in ("dialogue", "ending_text"):
            if result.get(key):
                msgs.append(str(result[key]))
        if result.get("resolved") is False and result.get("reason"):
            msgs.append("The attempt fell short and cost 1 minute; you may try again or choose another approach.")
        if result.get("xp_awarded"):
            msgs.append(f"Awarded {int(result['xp_awarded']):,} party XP.")
    return msgs or [current_description(sess)]


# ---------------------------------------------------------------------------
# Intent dispatcher (inside the campaign transaction)
# ---------------------------------------------------------------------------


def apply_vasan_intent(session, work, stored, method: str, params: dict[str, Any], new_combat: list) -> None:
    from campaign_arcs import ArcCombatContext

    st = work.state
    hub_hook = bool(params.pop("_hub_hook", False))
    sess = load_vasan_session(st, stored)
    if sess is None:
        sess = create_fresh_vasan_session(st, "slice1")
        stored.vasan_slice = "slice1"
    if not hub_hook:
        stored.active_arc = "vasan"
    xp_before = sess.state.party_xp - int(getattr(sess, "_catchup_xp", 0))
    rounds_before = sess.state.elapsed_rounds
    rng = work.rng
    notes: list[str] = []
    result: Any = None

    if method == "start_tactical_combat":
        enc_id = str(params.get("encounter_id", ""))
        mode = str(params.get("mode", "combat"))
        if mode not in {"combat", "holmgang"}:
            raise ValueError(f"invalid_vasan_combat_mode:{mode}")
        game, title, leader_id = build_vasan_arena(st, rng, sess, enc_id, mode)
        finish_vasan_transaction(session, work, stored, sess, xp_before=xp_before, rounds_before=rounds_before)
        new_combat.append(
            ArcCombatContext(
                arc="vasan",
                encounter_id=enc_id,
                title=title,
                game=game,
                can_withdraw=True,
                mode=mode,
                holmgang_leader_id=leader_id,
            )
        )
        return

    if method == "travel":
        leg_id = str(params.get("leg_id", ""))
        spec = VASAN_K3_LEGS.get(leg_id)
        if spec is None or spec.origin != sess.state.location:
            raise ValueError(f"invalid_vasan_leg:{leg_id}")
        total, hid, sk, d20, bonus = roll_check(st, rng, ("perception", "survival"))
        receipt = sess.travel_to(leg_id, scouting_succeeded=total >= 13, seed=rng.randint(0, 10**6))
        notes.append(
            f"Sailed {receipt.hexes * 5} miles by {receipt.mode.replace('_', ' ')} to {location_name(sess, receipt.destination)}"
            f" ({receipt.rounds_elapsed // 600} hr, {receipt.charter_gp_spent} gp, provisions: {receipt.provision_source})."
        )
        if spec.distant_warning_note and total >= 13:
            notes.append(spec.distant_warning_note)
        for tr in receipt.clock_transitions:
            notes.append(_clock_transition_note(tr))
        notes.append(current_description(sess))
    elif method == "rest":
        kind = str(params.get("kind", "short"))
        if kind not in {"short", "long"}:
            raise ValueError(f"invalid_rest_kind:{kind}")
        total, *_ = roll_check(st, rng, ("perception",))
        outcome = sess.camp_rest(kind, watch_perception_succeeded=total >= 15, seed=rng.randint(0, 10**6))  # type: ignore[arg-type]
        result = outcome
        if outcome.completed_undisturbed:
            from adventure.resources import recover, recover_short_rest

            for hid, u in st.party.units.items():
                if u.hp > 0 and not u.dead:
                    if kind == "long":
                        recover(u, u.model_copy(deep=True))
                        st.party.records[hid].hp, st.party.records[hid].hp_max = u.hp, u.hp_max
                        st.party.records[hid].hp_max_reduction = u.hp_max_reduction
                    else:
                        recover_short_rest(u)
            if kind == "long":
                st.last_rest_round = st.elapsed_rounds + (sess.state.elapsed_rounds - rounds_before)
        notes.append(
            f"{kind.title()} rest ({outcome.shelter_kind.replace('_', ' ')}): "
            + ("completed undisturbed" if outcome.completed_undisturbed else "interrupted by a night disturbance")
            + (f", provisions: {outcome.provision_source}" if outcome.provision_source != "none" else "")
            + "."
        )
        for tr in outcome.clock_transitions:
            notes.append(_clock_transition_note(tr))
    elif method == "buy_provisions":
        if sess.state.location not in SETTLEMENT_LOCATIONS:
            raise ValueError("provisions_require_settlement")
        cost = PROVISION_GP_PER_DAY * PROVISION_DAYS
        if sess.state.party_gp < cost:
            raise ValueError(f"insufficient_gp:need={cost},have={sess.state.party_gp}")
        sess.state.party_gp -= cost
        restock_supplies(sess.state.k3_travel, rations_days=PROVISION_DAYS, water_days=PROVISION_DAYS)
        notes.append(f"Bought {PROVISION_DAYS} days of salted fish, flatbread and water casks ({cost} gp).")
    elif method == "talk_bjarni":
        result = sess.talk_bjarni_ysby()  # type: ignore[union-attr]
    elif method == "tavis_briefing":
        result = sess.tavis_shrine_service("briefing")  # type: ignore[union-attr]
    elif method == "tavis_restore":
        result = sess.tavis_shrine_service("restore")  # type: ignore[union-attr]
        for hid, u in st.party.units.items():
            if not u.dead:
                rec = st.party.records[hid]
                u.hp_max_reduction = 0
                rec.hp_max_reduction = 0
                u.hp = u.hp_max
                rec.hp = rec.hp_max
                u.conditions = [c for c in u.conditions if c not in {"poisoned", "blinded", "deafened", "paralyzed"}]
        notes.append(f"Tavis invokes Mannann's restoration over the party ({TAVIS_RESTORE_GP} gp): wounds mended and afflictions cleared.")
    elif method == "tavis_buy_scroll":
        spell_id = str(params.get("spell_id", ""))
        buyer_class = str(params.get("buyer_class", ""))
        if not buyer_class:
            eligible = [
                st.party.units[hid].class_kit
                for hid in living_hero_ids(st)
                if _scroll_legal_for_class(st.party.units[hid].class_kit, spell_id)
            ]
            buyer_class = eligible[0] if eligible else ""
        result = sess.tavis_shrine_service("buy_scroll", spell_id=spell_id, buyer_class=buyer_class)  # type: ignore[union-attr]
        notes.append(f"Purchased a Spell Scroll of {spell_id.replace('_', ' ').title()} ({result['gp_spent']} gp) from Tavis's shrine.")
    elif method == "kostbera_omen":
        omen = str(params.get("omen_kind", ""))
        pay = "rations" if sess.state.k3_travel.supplies.rations_days >= 2 else "gp"
        result = sess.consult_kostbera_omen(omen, pay_with=pay)  # type: ignore[union-attr,arg-type]
        notes.append(f"Paid Kostbera {'2 days of rations' if pay == 'rations' else '20 gp'} for the {OMEN_LABELS.get(omen, omen)} omen.")
    elif method == "crab_sport":
        total, hid, sk, d20, bonus = roll_check(st, rng, ("athletics",))
        notes.append(_check_note(st, total, hid, sk, d20, bonus, 14))
        result = sess.resolve_crab_island_trial(method="drive_off_sport", check_total=total)  # type: ignore[union-attr]
    elif method == "cove_sabotage":
        total, hid, sk, d20, bonus = roll_check(st, rng, ("stealth",))
        notes.append(_check_note(st, total, hid, sk, d20, bonus, 14))
        result = sess.sabotage_or_clear_supply_cove(method="stealth_sabotage", check_total=total)  # type: ignore[union-attr]
    elif method == "cove_bluff":
        total, hid, sk, d20, bonus = roll_check(st, rng, ("deception",))
        notes.append(_check_note(st, total, hid, sk, d20, bonus, 14))
        result = sess.sabotage_or_clear_supply_cove(method="bluff_deter", check_total=total)  # type: ignore[union-attr]
    elif method == "egil_evade":
        total, hid, sk, d20, bonus = roll_check(st, rng, ("stealth",))
        notes.append(_check_note(st, total, hid, sk, d20, bonus, 15))
        result = sess.resolve_egil_fleet_stage("vanguard", method="stealth_evade", check_total=total)  # type: ignore[union-attr]
    elif method == "egil_truce":
        result = sess.resolve_egil_fleet_stage("command", method="truce_withdrawal")  # type: ignore[union-attr]
    elif method == "search_cache":
        cache_id = str(params.get("cache_id", ""))
        rolls = []
        for hid in living_hero_ids(st):
            rolls.append(rng.randint(1, 20) + skill_bonus(st, hid, "perception"))
        entry = sess.search_cache(cache_id, perception_rolls=rolls)
        dc = next((int(c["perception_dc"]) for c in sess.fixture.get("caches", []) if c["id"] == cache_id), 0)
        if entry.revealed:
            notes.append(
                f"Perception rolls {rolls} vs DC {dc}: the cache is found — "
                f"{entry.selected_item.replace('_', ' ') if entry.selected_item else 'coin'} recovered and coin added to the party purse."
            )
        else:
            notes.append(f"Perception rolls {rolls} vs DC {dc}: nothing turns up, and the trail is lost.")
    elif method == "taldane_archive":
        result = sess.resolve_signet_ring_hook("skip_archive_inquiry")  # type: ignore[union-attr]
        notes.append("Taldane's skalds recount how the royal signet was lost; the hall accepts your counsel without it.")
    elif method == "ragnar_deliver_signet":
        result = sess.taldane_ragnar_audience(action="deliver_signet")  # type: ignore[union-attr]
    elif method == "ragnar_parley":
        result = sess.taldane_ragnar_audience(action="parley")  # type: ignore[union-attr]
    elif method == "daretop_stabilize":
        total, hid, sk, d20, bonus = roll_check(st, rng, ("medicine", "persuasion"))
        notes.append(_check_note(st, total, hid, sk, d20, bonus, 14))
        result = sess.resolve_daretop_crisis(action="stabilize_kalfvald", check_total=total)  # type: ignore[union-attr]
    elif method == "daretop_back_hamdir":
        result = sess.resolve_daretop_crisis(action="back_hamdir")  # type: ignore[union-attr]
    elif method == "daretop_broker":
        total, hid, sk, d20, bonus = roll_check(st, rng, ("persuasion",))
        notes.append(_check_note(st, total, hid, sk, d20, bonus, 14))
        result = sess.resolve_daretop_crisis(action="broker_daretop_compact", check_total=total)  # type: ignore[union-attr]
    elif method == "gamla_parley":
        total, hid, sk, d20, bonus = roll_check(st, rng, ("persuasion",))
        notes.append(_check_note(st, total, hid, sk, d20, bonus, 15))
        result = sess.resolve_gamla_reckoning(action="thingstead_parley", check_total=total)  # type: ignore[union-attr]
    elif method == "settle_succession":
        outcome = str(params.get("outcome", ""))
        result = sess.settle_vasan_succession(outcome, report_to_rangers=bool(params.get("report_to_rangers", False)))  # type: ignore[union-attr,arg-type]
    elif method in {"signet_inquire", "signet_redeem", "signet_haggle"}:
        if not isinstance(sess, VasanSlice2Session):
            raise ValueError("signet_hook_requires_vasan_slice2")
        if st.location != SIGNET_HOOK_LOCATION:
            raise ValueError("signet_hook_requires_castle_harbor")
        if method == "signet_inquire":
            result = sess.resolve_signet_ring_hook("inquire")
            notes.append("A Castle Blackmarsh jeweler admits a severed royal signet sits in his strongbox — for a price.")
        elif method == "signet_redeem":
            result = sess.resolve_signet_ring_hook("redeem")
            notes.append(f"Redeemed King Ragnar's signet ring for {result['gp_spent']} gp.")
        else:
            if SIGNET_HAGGLE_FAILED in sess.state.facts:
                raise ValueError("signet_haggle_already_failed")
            total, hid, sk, d20, bonus = roll_check(st, rng, ("persuasion",))
            notes.append(_check_note(st, total, hid, sk, d20, bonus, 15))
            if total >= 15:
                result = sess.resolve_signet_ring_hook("redeem", persuasion_total=total)
                notes.append(f"The jeweler relents: King Ragnar's signet ring for {result['gp_spent']} gp.")
            else:
                sess.state.facts.add(SIGNET_HAGGLE_FAILED)
                notes.append("The jeweler holds firm at 250 gp and will not haggle further.")
    else:
        raise ValueError(f"unknown_vasan_action:{method}")

    finish_vasan_transaction(session, work, stored, sess, xp_before=xp_before, rounds_before=rounds_before)
    stored.vasan_messages = result_messages(sess, result, notes) if result is not None else (notes or [current_description(sess)])
    if hub_hook:
        work.notes.extend(stored.vasan_messages)


def finish_vasan_transaction(session, work, stored, sess: VasanSession, *, xp_before: int, rounds_before: int) -> None:
    from campaign_arcs import _award_party_xp_to_state, _sync_gold_to_state

    st = work.state
    _award_party_xp_to_state(st, sess.state.party_xp - xp_before)
    _sync_gold_to_state(st, sess.state.party_gp)
    delta = max(0, sess.state.elapsed_rounds - rounds_before)
    if delta > 0:
        services.elapse(st, delta, work.rng, program=session.program, work=work, advance_k3=False)
    sync_vasan_to_state(st, sess)
    stored.vasan_slice = "slice2" if is_slice2(sess) else "slice1"
    stored.vasan_json = dump_vasan_session(sess)


def _clock_transition_note(transition: str) -> str:
    cid, _, event = transition.partition(":")
    label = VASAN_K3_CLOCKS[cid].label if cid in VASAN_K3_CLOCKS else cid
    if event == "expired":
        return f"Clock — {label}: the deadline has passed."
    return f"Clock — {label}: {event.replace('_', ' ')}."


# ---------------------------------------------------------------------------
# Backend-authoritative view (dumb frontend renders it directly)
# ---------------------------------------------------------------------------


def _btn(id_: str, label: str, method: str, params: dict[str, Any] | None = None, *, detail: str | None = None,
         enabled: bool = True, reason: str | None = None, category: str = "action",
         variant: str = "default", arc: str = "vasan"):
    from campaign_arcs import ArcActionButton

    return ArcActionButton(
        id=id_,
        label=label,
        detail=detail,
        arc=arc,  # type: ignore[arg-type]
        method=method,
        params=dict(params or {}),
        enabled=enabled,
        reason=reason,
        category=category,
        variant=variant,  # type: ignore[arg-type]
    )


def _text(sess: VasanSession, text_id: str, fallback: str) -> str:
    try:
        return sess.text(text_id)
    except KeyError:
        return fallback


def _bonus_label(state, skills: tuple[str, ...]) -> str:
    hid, sk, bonus = best_hero(state, skills)
    return f"{state.party.records[hid].name} {sk.replace('_', ' ').title()} {bonus:+d}"


def _combat_detail(sess: VasanSession, enc_id: str) -> str | None:
    fixture = {e["id"]: e for e in sess.fixture.get("encounters", [])}
    tid = fixture.get(enc_id, {}).get("warning_text_id")
    if enc_id == "encounter.bmv.egil_command" and sess.state.supply_guards_broken:
        tid = "bmv1.egil.warning_sabotaged"
    return _text(sess, tid, "") or None if tid else None


def _portrait_keys(vs) -> list[str]:
    """Who the party meets here. A foe who is dead, beaten or gone is no longer shown."""
    raided = vs.quests.get("quest.bmv.coastal_raiders") == "raid_weathered"
    egil_gone = not vs.egil_alive or vs.egil_truced or vs.egil_yielded or raided  # His fleet has sailed.
    return {
        "loc.bmv.ysby_harbor": ["bjarni"],
        "loc.bmv.tavis_shrine": ["tavis"],
        "loc.bmv.kostbera_hut": ["kostbera"],
        "loc.bmv.crab_shoals": ["giant_crab"] if vs.quests.get("quest.bmv.crab_hunt") != "completed" else [],
        "loc.bmv.supply_cove": [],
        "loc.bmv.egil_anchorage": [] if egil_gone else ["egil"],
        "loc.bmv.taldane_hall": ["ragnar"] if vs.ragnar_alive else [],
        "loc.bmv.gamla_thingstead": ["yngvar"] if vs.yngvar_alive else [],
        "loc.bmv.daretop_hall": [k for k, alive in (("kalfvald", vs.kalfvald_alive), ("hamdir", vs.hamdir_alive)) if alive],
        "loc.bmv.thingstead_council": [k for k, alive in (("ragnar", vs.ragnar_alive), ("yngvar", vs.yngvar_alive), ("bjarni", vs.bjarni_alive)) if alive],
    }.get(vs.location, [])


def vasan_portraits(sess: VasanSession):
    from campaign_arcs import ArcPortraitView

    keys = _portrait_keys(sess.state)
    return [ArcPortraitView(id=k, name=VASAN_PORTRAITS[k][0], role=VASAN_PORTRAITS[k][1], url=VASAN_PORTRAITS[k][2]) for k in keys]


def _combat_buttons(sess: VasanSession, enc_id: str, *, holmgang_label: str | None = None, combat_label: str | None = None):
    rows = []
    detail = _combat_detail(sess, enc_id)
    if combat_label and encounter_available(sess, enc_id, "combat") is None:
        rows.append(_btn(f"vs:combat:{enc_id}", combat_label, "start_tactical_combat",
                         {"encounter_id": enc_id, "mode": "combat"}, detail=detail, category="combat", variant="combat"))
    if holmgang_label and encounter_available(sess, enc_id, "holmgang") is None:
        rows.append(_btn(f"vs:holmgang:{enc_id}", holmgang_label, "start_tactical_combat",
                         {"encounter_id": enc_id, "mode": "holmgang"},
                         detail="Formal duel: the challenger yields at a quarter of their Hit Points.",
                         category="combat", variant="combat"))
    return rows


def vasan_actions(state, sess: VasanSession):
    vs = sess.state
    loc = vs.location
    s2 = is_slice2(sess)
    rows = []
    gp = vs.party_gp

    if loc in FORTIFIED_LOCATIONS:
        rows.append(_btn("vs:long_rest", "Long Rest in the hall (fortified, free)", "rest", {"kind": "long"}, category="rest", variant="primary"))
    else:
        rows.append(_btn("vs:long_rest", "Make camp for a Long Rest (exposed shore)", "rest", {"kind": "long"}, category="rest"))
    rows.append(_btn("vs:short_rest", "Take a 1-hour Short Rest", "rest", {"kind": "short"}, category="rest"))
    if loc in SETTLEMENT_LOCATIONS:
        cost = PROVISION_GP_PER_DAY * PROVISION_DAYS
        rows.append(_btn("vs:provisions", f"Buy {PROVISION_DAYS} days of provisions ({cost} gp)", "buy_provisions",
                         enabled=gp >= cost, reason=None if gp >= cost else f"Requires {cost} gp.", category="shop"))

    if not s2:
        if loc == "loc.bmv.ysby_harbor" and "reward.bmv.ysby_briefing" not in vs.claimed_rewards:
            rows.append(_btn("vs:bjarni", "Hear Chief Bjarni on the coast's troubles (Rumor 8)", "talk_bjarni", variant="primary"))
        if loc == "loc.bmv.tavis_shrine":
            if "reward.bmv.tavis_rescue_intel" not in vs.claimed_rewards:
                rows.append(_btn("vs:tavis", "Hear Tavis's account of the rescued reef fishers", "tavis_briefing", variant="primary"))
            rows.append(_btn(
                "vs:tavis_restore",
                _text(sess, "bmv1.choice.tavis_restore", f"Ask Tavis for Mannann's restoration ({TAVIS_RESTORE_GP} gp)"),
                "tavis_restore",
                detail="Restores party HP, clears Hit Point maximum reduction, and ends Poisoned/Blinded/Deafened/Paralyzed.",
                enabled=gp >= TAVIS_RESTORE_GP,
                reason=None if gp >= TAVIS_RESTORE_GP else f"Requires {TAVIS_RESTORE_GP} gp.",
                category="shop",
            ))
            for spell_id, (price, _max_stock) in TAVIS_SCROLL_STOCK.items():
                stock = vs.scroll_stock.get(spell_id, 0)
                if stock <= 0:
                    continue
                eligible = [
                    (hid, state.party.units[hid].class_kit)
                    for hid in living_hero_ids(state)
                    if _scroll_legal_for_class(state.party.units[hid].class_kit, spell_id)
                ]
                buyer_cls = eligible[0][1] if eligible else ""
                ok = bool(eligible) and gp >= price
                why = None if ok else ("No party hero can cast this spell from a scroll." if not eligible else f"Requires {price} gp.")
                rows.append(_btn(
                    f"vs:tavis_scroll:{spell_id}",
                    f"Buy Spell Scroll of {spell_id.replace('_', ' ').title()} — {price} gp ({stock} left)",
                    "tavis_buy_scroll",
                    {"spell_id": spell_id, "buyer_class": buyer_cls},
                    detail=f"Eligible: {', '.join(state.party.records[h].name for h, _ in eligible)}" if eligible else None,
                    enabled=ok,
                    reason=why,
                    category="shop",
                ))
        if loc == "loc.bmv.kostbera_hut":
            label = _text(sess, "bmv1.choice.read_omen", "Trade 2 rations (or 20 gp) for Kostbera's omen")
            can_pay = vs.k3_travel.supplies.rations_days >= 2 or gp >= 20
            for omen, name in OMEN_LABELS.items():
                if omen in vs.omens_read:
                    continue
                rows.append(_btn(f"vs:omen:{omen}", f"{label} — {name}", "kostbera_omen", {"omen_kind": omen},
                                 enabled=can_pay, reason=None if can_pay else "Requires 2 days of rations or 20 gp.", variant="primary"))
        if loc == "loc.bmv.crab_shoals":
            if vs.quests.get("quest.bmv.crab_hunt") != "completed":
                rows.extend(_combat_buttons(sess, "encounter.bmv.crab_shoals",
                                            combat_label="Fight the Crab Pack (Matriarch & Giant Crabs)"))
                rows.append(_btn("vs:crab_sport", _text(sess, "bmv1.choice.crab_sport", "Drive the crab pack seaward (Athletics DC 14)"),
                                 "crab_sport", detail=f"Best: {_bonus_label(state, ('athletics',))}", variant="primary"))
            else:
                rows.extend(_cache_buttons(state, sess, "cache.bmv.crab_wreck"))
        if loc == "loc.bmv.supply_cove" and "fact.bmv.supply_cove_resolved" not in vs.facts:
            rows.extend(_combat_buttons(sess, "encounter.bmv.supply_guards",
                                        combat_label="Storm the Supply Picket"))
            rows.append(_btn("vs:cove_sabotage", _text(sess, "bmv1.choice.sabotage_cove", "Sabotage the casks (Stealth DC 14)"),
                             "cove_sabotage", detail=f"Best: {_bonus_label(state, ('stealth',))}", variant="primary"))
            rows.append(_btn("vs:cove_bluff", _text(sess, "bmv1.choice.bluff_guards", "Bluff the shore picket (DC 14)"),
                             "cove_bluff", detail=f"Best: {_bonus_label(state, ('deception',))}", variant="primary"))
        if loc == "loc.bmv.egil_anchorage":
            if encounter_available(sess, "encounter.bmv.egil_vanguard", "combat") is None:
                rows.extend(_combat_buttons(sess, "encounter.bmv.egil_vanguard",
                                            combat_label="Break Egil's Landing Vanguard"))
                rows.append(_btn("vs:egil_evade", "Slip past the vanguard pickets (Stealth DC 15)", "egil_evade",
                                 detail=f"Best: {_bonus_label(state, ('stealth',))}", variant="primary"))
            elif encounter_available(sess, "encounter.bmv.egil_command", "combat") is None:
                rows.extend(_combat_buttons(
                    sess, "encounter.bmv.egil_command",
                    combat_label="Strike Egil Longhair's Command Strand",
                    holmgang_label=_text(sess, "bmv1.choice.egil_holmgang", "Challenge Egil Longhair to holmgang"),
                ))
                truce_ok = vs.supply_guards_broken and vs.signal_warned
                rows.append(_btn("vs:egil_truce", _text(sess, "bmv1.choice.egil_truce", "Demand Egil's truce"), "egil_truce",
                                 enabled=truce_ok, variant="primary",
                                 reason=None if truce_ok else "Requires the supply-cove stores ruined and Tavis's coastal warning."))
    else:
        if loc == "loc.bmv.taldane_hall":
            if "item.bmv.ragnar_signet_ring" in vs.items and not vs.signet_ring_delivered and vs.ragnar_alive:
                rows.append(_btn("vs:deliver_signet", _text(sess, "bmv2.choice.deliver_signet", "Present the signet ring"),
                                 "ragnar_deliver_signet", variant="primary"))
            if vs.ragnar_alive and "reward.bmv.taldane_audience" not in vs.claimed_rewards:
                rows.append(_btn("vs:ragnar_parley", "Seek an audience with King Ragnar", "ragnar_parley", variant="primary"))
            if vs.quests.get("quest.bmv.signet_ring") in {"rumored", "located_0913"} and "reward.bmv.signet_inquiry" not in vs.claimed_rewards:
                rows.append(_btn("vs:archive", "Hear the skalds on the lost signet instead of chasing it", "taldane_archive",
                                 detail="Optional: the jeweler lead stays open at Castle Blackmarsh Harbor."))
            rows.extend(_combat_buttons(sess, "encounter.bmv.taldane_ragnar",
                                        holmgang_label="Challenge King Ragnar to holmgang for the high seat",
                                        combat_label="Seize Castle Taldane's High Seat by Force"))
            rows.extend(_cache_buttons(state, sess, "cache.bmv.taldane_armory"))
        if loc == "loc.bmv.daretop_hall" and "fact.bmv.daretop_settled" not in vs.facts:
            if vs.kalfvald_alive:
                rows.append(_btn("vs:stabilize", _text(sess, "bmv2.choice.stabilize_kalfvald", "Tend Chief Kalfvald"), "daretop_stabilize",
                                 detail=f"Medicine / Persuasion DC 14 · Best: {_bonus_label(state, ('medicine', 'persuasion'))}", variant="primary"))
            rows.append(_btn("vs:broker", "Broker a Daretop grain compact for both claimants (Persuasion DC 14)", "daretop_broker",
                             detail=f"Best: {_bonus_label(state, ('persuasion',))}", variant="primary"))
            rows.append(_btn("vs:back_hamdir", _text(sess, "bmv2.choice.back_hamdir", "Back Hamdir"), "daretop_back_hamdir"))
            rows.extend(_combat_buttons(sess, "encounter.bmv.daretop_hamdir",
                                        holmgang_label=_text(sess, "bmv2.choice.duel_hamdir", "Challenge Hamdir in the Daretop yard"),
                                        combat_label="Fight Hamdir and His Berserkers"))
        if loc == "loc.bmv.gamla_thingstead" and "fact.bmv.gamla_reckoned" not in vs.facts and vs.yngvar_alive:
            leverage = vs.grain_pledge in {"taldane", "accord", "gamla"} or "fact.bmv.egil_fleet_broken" in vs.facts or vs.ragnar_sober
            rows.append(_btn("vs:gamla_parley", _text(sess, "bmv2.choice.yngvar_parley", "Negotiate with Chief Yngvar") + " (Persuasion DC 15)",
                             "gamla_parley", enabled=leverage, variant="primary",
                             detail=f"Best: {_bonus_label(state, ('persuasion',))}",
                             reason=None if leverage else "Requires Daretop's grain pledge, Egil's fleet broken, or a sober King Ragnar."))
            rows.extend(_combat_buttons(sess, "encounter.bmv.gamla_yngvar",
                                        holmgang_label=_text(sess, "bmv2.choice.yngvar_holmgang", "Challenge Chief Yngvar to formal Thingstead holmgang"),
                                        combat_label="Assault Gamla's Thingstead Guard"))
        if loc == "loc.bmv.thingstead_council" and vs.succession_outcome == "unresolved":
            for outcome, tid, ok, why in (
                ("ragnar_retained", "bmv2.choice.settle_ragnar", vs.ragnar_alive, "King Ragnar is dead."),
                ("yngvar_ascendant", "bmv2.choice.settle_yngvar", vs.yngvar_alive, "Chief Yngvar is dead."),
                ("daretop_accord", "bmv2.choice.settle_accord",
                 vs.ragnar_alive and vs.yngvar_alive and vs.grain_pledge in {"accord", "taldane", "neutral"},
                 "Requires both claimants alive and Daretop's grain not pledged to rebellion."),
                ("contested_standoff", "bmv2.choice.settle_contested", True, None),
            ):
                rows.append(_btn(f"vs:settle:{outcome}", _text(sess, tid, outcome.replace("_", " ").title()), "settle_succession",
                                 {"outcome": outcome, "report_to_rangers": True}, enabled=bool(ok),
                                 reason=None if ok else why, variant="primary"))
    if can_advance_slice2(sess):
        rows.append(_btn("vs:enter_s2", "Sail On: The Throne of Castle Taldane (Levels 8–10)", "advance_vasan_slice2",
                         arc="hub", variant="primary"))
    return rows


def _cache_buttons(state, sess: VasanSession, cache_id: str):
    entry = sess.state.caches.get(cache_id)
    if entry is not None and entry.attempted:
        return []
    decl = next((c for c in sess.fixture.get("caches", []) if c["id"] == cache_id), None)
    if decl is None or decl["location"] != sess.state.location:
        return []
    where = "Taldane's armory stores" if cache_id == "cache.bmv.taldane_armory" else "the wreck-strewn shoals"
    return [_btn(f"vs:cache:{cache_id}", f"Search {where} for a hidden cache (party Perception DC {decl['perception_dc']}, one attempt)",
                 "search_cache", {"cache_id": cache_id})]


def vasan_travel_legs(sess: VasanSession):
    vs = sess.state
    rows = []
    s2 = is_slice2(sess)
    slice2_locs = {"loc.bmv.taldane_hall", "loc.bmv.gamla_thingstead", "loc.bmv.daretop_hall", "loc.bmv.thingstead_council"}
    for leg_id, spec in VASAN_K3_LEGS.items():
        if spec.origin != vs.location:
            continue
        if not s2 and spec.destination in slice2_locs:
            continue
        if s2 and spec.destination not in slice2_locs:
            continue
        hrs = spec.duration_rounds / 600.0
        dur = f"{hrs:g} hr" if hrs >= 1 else f"{max(1, spec.duration_rounds // 10)} min"
        ok = vs.party_gp >= spec.charter_cost_gp
        cost = f", {spec.charter_cost_gp} gp" if spec.charter_cost_gp else ""
        rows.append(_btn(
            f"vs_travel:{leg_id}",
            f"{'Sail' if spec.mode == 'coastal_charter' else 'March'} to {location_name(sess, spec.destination)} ({dur}{cost})",
            "travel",
            {"leg_id": leg_id},
            enabled=ok,
            reason=None if ok else f"Requires {spec.charter_cost_gp} gp.",
            category="travel",
            variant="travel",
        ))
    return rows


def build_vasan_view(state, sess: VasanSession, stored):
    from campaign_arcs import ArcClockRow, ArcFactionRow, ArcKnowledgeRow, ArcLargeForceRow, VasanArcView
    from adventure.k1_factions import BLACKMARSH_ALL_KNOWLEDGE

    vs = sess.state
    factions = [
        ArcFactionRow(
            faction_id=fid,
            name=BLACKMARSH_FACTIONS[fid].name,
            leader=BLACKMARSH_FACTIONS[fid].leader_name,
            reputation=vs.k1_factions.standings[fid].reputation,
            tier=vs.k1_factions.standings[fid].tier,
            price_multiplier=1.0,
            known=vs.k1_factions.standings[fid].known_to_party,
        )
        for fid in ("faction.bm.vasans", "faction.bm.rangers", "faction.bm.greywood_court")
        if fid in vs.k1_factions.standings
    ]
    knowledge = [
        ArcKnowledgeRow(
            knowledge_id=kid,
            summary=BLACKMARSH_ALL_KNOWLEDGE[kid].summary,
            status=vs.k1_factions.knowledge[kid].status,
            canonical_truth=BLACKMARSH_ALL_KNOWLEDGE[kid].canonical_truth,
            evidence_note=vs.k1_factions.knowledge[kid].evidence_note,
        )
        for kid in VASAN_KNOWLEDGE
        if kid in vs.k1_factions.knowledge and vs.k1_factions.knowledge[kid].status != "unheard"
    ]
    clocks = []
    for cid, spec in VASAN_K3_CLOCKS.items():
        c = vs.k3_travel.clocks.get(cid)
        if c is None:
            continue
        clocks.append(ArcClockRow(
            clock_id=cid,
            label=spec.label,
            status=c.status,
            elapsed_rounds=c.elapsed_rounds,
            deadline_rounds=c.deadline_rounds,
            stage=c.stage,
            max_stages=c.max_stages,
            stages_fired=list(c.stages_fired),
        ))
    forces = []
    force = vs.k3_travel.large_forces.get("force.bm.1406.egil_fleet")
    if force is not None:
        forces.append(ArcLargeForceRow(
            force_id=force.force_id,
            nominal_force_size=force.nominal_force_size,
            completed_stages=list(force.completed_stages),
            morale_disruption=force.morale_disruption,
            signal_warned=force.signal_warned,
            resolved=force.resolved,
            outcome=force.outcome,
        ))
    ending = None
    if vs.succession_outcome != "unresolved":
        ending = _text(sess, succession_ending_id(vs), vs.succession_outcome)
    elif not is_slice2(sess) and vs.quests.get("quest.bmv.coastal_raiders") in SLICE1_DONE:
        key = "fleet_broken" if vs.quests.get("quest.bmv.coastal_raiders") == "broken" else "raid_weathered"
        ending = _text(sess, f"bmv1.ending.{key}", key)
    return VasanArcView(
        slice="slice2" if is_slice2(sess) else "slice1",
        title=_text(sess, "bmv2.title" if is_slice2(sess) else "bmv1.title", "Vasan Coast"),
        location_id=vs.location,
        location_name=location_name(sess, vs.location),
        description=current_description(sess),
        scene_url=VASAN_SCENES.get(vs.location, VASAN_MAP_URL),
        map_url=VASAN_MAP_URL,
        portraits=vasan_portraits(sess),
        party_xp=sum(int(r.xp) for r in state.party.records.values()),
        party_gp=vs.party_gp,
        elapsed_rounds=vs.elapsed_rounds,
        rations_days=vs.k3_travel.supplies.rations_days,
        quests=dict(vs.quests),
        succession_outcome=vs.succession_outcome,
        grain_pledge=vs.grain_pledge,
        npc_status={
            "King Ragnar": "slain" if not vs.ragnar_alive else ("yielded" if vs.ragnar_yielded else ("sober" if vs.ragnar_sober else "in his cups")),
            "Chief Yngvar": "slain" if not vs.yngvar_alive else ("yielded" if vs.yngvar_yielded else "defiant"),
            "Chief Kalfvald": "passed" if not vs.kalfvald_alive else ("stabilized" if vs.kalfvald_stabilized else "failing"),
            "Hamdir": "slain" if not vs.hamdir_alive else ("yielded" if vs.hamdir_yielded else "restless"),
            "Egil Longhair": "slain" if not vs.egil_alive else ("truced" if vs.egil_truced else ("yielded" if vs.egil_yielded else "at anchor")),
        },
        signet_status=vs.quests.get("quest.bmv.signet_ring", "unknown") if is_slice2(sess) else (
            "omen read" if vs.signet_ring_located else "unknown"),
        omens_read=list(vs.omens_read),
        factions=factions,
        knowledge=knowledge,
        clocks=clocks,
        large_forces=forces,
        travel_legs=vasan_travel_legs(sess),
        actions=vasan_actions(state, sess),
        messages=list(stored.vasan_messages[-4:]) or [current_description(sess)],
        ending_text=ending,
        can_advance_slice2=can_advance_slice2(sess),
    )


def vasan_hub_hooks(state, stored, at_hub: bool):
    """Castle Blackmarsh (0913) hooks: arc entry plus the additive jeweler signet lead."""
    rows = []
    if at_hub:
        v_slice = stored.vasan_slice or "slice1"
        resume_part = "Coastal Raiders" if v_slice == "slice1" else "Vasan Succession"
        rows.append(_btn(
            "hub:vasan:enter",
            f"Vasan Coast & Succession (Resume — {resume_part})" if stored.vasan_json else "Vasan Coast & Succession (Levels 6–10)",
            "enter_vasan",
            {"slice": v_slice},
            detail="Ysby Harbor, Tavis's Shrine, Kostbera's Hut, Giant-Crab Shoals, Egil's Fleet, Castle Taldane, Gamla & Daretop.",
            arc="hub",
            variant="travel",
        ))
    if state.location == SIGNET_HOOK_LOCATION and stored.vasan_slice == "slice2" and stored.vasan_json:
        sess = load_vasan_session(state, stored)
        if sess is not None and isinstance(sess, VasanSlice2Session) and not sess.state.signet_ring_recovered:
            vs = sess.state
            if not vs.signet_ring_located:
                rows.append(_btn("hub:vasan:signet_inquire", _text(sess, "bmv2.choice.inquire_signet", "Trace Ragnar's lost signet ring"),
                                 "signet_inquire", {"_hub_hook": True}, variant="primary"))
            else:
                gp = state.party.currency_gp
                rows.append(_btn("hub:vasan:signet_redeem", "Redeem King Ragnar's signet ring from the jeweler (250 gp)", "signet_redeem",
                                 {"_hub_hook": True}, enabled=gp >= 250, reason=None if gp >= 250 else "Requires 250 gp.", variant="primary"))
                if SIGNET_HAGGLE_FAILED not in vs.facts:
                    hid, sk, bonus = best_hero(state, ("persuasion",))
                    rows.append(_btn("hub:vasan:signet_haggle", "Haggle for the signet ring (Persuasion DC 15 → 125 gp)", "signet_haggle",
                                     {"_hub_hook": True}, enabled=gp >= 125, reason=None if gp >= 125 else "Requires 125 gp.",
                                     detail=f"One attempt · Best: {state.party.records[hid].name} Persuasion {bonus:+d}"))
    return rows


# ---------------------------------------------------------------------------
# VasanArcAdapter (R6 Task A3 — Conforms to `campaign_arc_contract.py`)
# ---------------------------------------------------------------------------

VALID_VASAN_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})

VASAN_PRESERVED_SLICE2_NOTE = (
    "Your Vasan expedition has already moved on to the Succession chapter; "
    "resumed your current campaign instead of restarting the coastal raids."
)

VASAN_COMMON_ALLOWED_METHODS: frozenset[str] = frozenset({
    "start_tactical_combat",
    "travel",
    "rest",
    "buy_provisions",
    "search_cache",
})

VASAN_SLICE1_ALLOWED_METHODS: frozenset[str] = VASAN_COMMON_ALLOWED_METHODS | frozenset({
    "talk_bjarni",
    "tavis_briefing",
    "tavis_restore",
    "tavis_buy_scroll",
    "kostbera_omen",
    "crab_sport",
    "cove_sabotage",
    "cove_bluff",
    "egil_evade",
    "egil_truce",
})

VASAN_SLICE2_ALLOWED_METHODS: frozenset[str] = VASAN_COMMON_ALLOWED_METHODS | frozenset({
    "taldane_archive",
    "ragnar_deliver_signet",
    "ragnar_parley",
    "daretop_stabilize",
    "daretop_back_hamdir",
    "daretop_broker",
    "gamla_parley",
    "settle_succession",
    "signet_inquire",
    "signet_redeem",
    "signet_haggle",
})


class _VasanStrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _VasanEmptyParams(_VasanStrictParams):
    pass


class _VasanStartCombatParams(_VasanStrictParams):
    encounter_id: StrictStr = Field(min_length=1)
    mode: Literal["combat", "holmgang"] = "combat"


class _VasanTravelParams(_VasanStrictParams):
    leg_id: StrictStr = Field(min_length=1)


class _VasanRestParams(_VasanStrictParams):
    kind: Literal["short", "long"] = "short"


class _VasanBuyScrollParams(_VasanStrictParams):
    spell_id: StrictStr = Field(min_length=1)
    buyer_class: StrictStr = ""


class _VasanKostberaOmenParams(_VasanStrictParams):
    omen_kind: Literal["red_tide_1406", "failing_heart_2704", "severed_seal_2505"]


class _VasanSearchCacheParams(_VasanStrictParams):
    cache_id: StrictStr = Field(min_length=1)


class _VasanSettleSuccessionParams(_VasanStrictParams):
    outcome: StrictStr = Field(min_length=1)
    report_to_rangers: StrictBool = False


class _VasanSignetHookParams(_VasanStrictParams):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    hub_hook: StrictBool = Field(default=False, alias="_hub_hook")


_VASAN_PARAM_SCHEMAS: dict[str, type[BaseModel]] = {
    "start_tactical_combat": _VasanStartCombatParams,
    "travel": _VasanTravelParams,
    "rest": _VasanRestParams,
    "buy_provisions": _VasanEmptyParams,
    "talk_bjarni": _VasanEmptyParams,
    "tavis_briefing": _VasanEmptyParams,
    "tavis_restore": _VasanEmptyParams,
    "tavis_buy_scroll": _VasanBuyScrollParams,
    "kostbera_omen": _VasanKostberaOmenParams,
    "crab_sport": _VasanEmptyParams,
    "cove_sabotage": _VasanEmptyParams,
    "cove_bluff": _VasanEmptyParams,
    "egil_evade": _VasanEmptyParams,
    "egil_truce": _VasanEmptyParams,
    "search_cache": _VasanSearchCacheParams,
    "taldane_archive": _VasanEmptyParams,
    "ragnar_deliver_signet": _VasanEmptyParams,
    "ragnar_parley": _VasanEmptyParams,
    "daretop_stabilize": _VasanEmptyParams,
    "daretop_back_hamdir": _VasanEmptyParams,
    "daretop_broker": _VasanEmptyParams,
    "gamla_parley": _VasanEmptyParams,
    "settle_succession": _VasanSettleSuccessionParams,
    "signet_inquire": _VasanSignetHookParams,
    "signet_redeem": _VasanSignetHookParams,
    "signet_haggle": _VasanSignetHookParams,
}


def _resources_party_xp(resources: ArcSharedResources) -> int:
    return max(0, sum(int(getattr(r, "xp", 0)) for r in resources.party_records.values()))


def _sync_session_from_resources(sess: VasanSession, resources: ArcSharedResources) -> None:
    """Sync live shared resources onto a cloned Vasan session without touching storage."""
    vs = sess.state
    vs.party_gp = max(0, int(resources.party_gp))
    vs.party_xp = _resources_party_xp(resources)
    hero_ids = sorted(resources.party_records)[:4]
    vs.party_size = max(1, min(4, len(hero_ids)))
    vs.hero_ids = hero_ids
    from adventure.vasan_operations import _UnitStub

    sess.units = {hid: _UnitStub() for hid in hero_ids}
    for fid, standing in resources.k1_factions.standings.items():
        if fid in BLACKMARSH_FACTIONS:
            vs.k1_factions.standings[fid] = standing.model_copy(deep=True)
    vs.k3_travel.supplies = resources.k3_travel.supplies.model_copy(deep=True)
    sess._catchup_xp = 0  # type: ignore[attr-defined]
    if resources.elapsed_rounds > vs.elapsed_rounds:
        base_xp = vs.party_xp
        sess.elapse_committed_rounds(resources.elapsed_rounds - vs.elapsed_rounds)
        sess._catchup_xp = vs.party_xp - base_xp  # type: ignore[attr-defined]


def _load_vasan_from_resources(
    snapshot: ArcSliceSnapshot,
    resources: ArcSharedResources,
) -> VasanSession | None:
    if snapshot.snapshot_json is None:
        return None
    if snapshot.slice is not None and snapshot.slice not in VALID_VASAN_SLICES:
        raise ArcCorruptStateError(
            f"invalid_stored_vasan_slice:{snapshot.slice!r}",
            code="invalid_stored_vasan_slice",
            arc="vasan",
        )
    try:
        payload = json.loads(snapshot.snapshot_json)
        if snapshot.slice == "slice2":
            sess: VasanSession = VasanSlice2Session.from_schema13_payload(payload)
        else:
            sess = VasanSlice1Session.from_schema13_payload(payload)
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_stored_vasan_snapshot:{exc}",
            code="corrupt_stored_vasan_snapshot",
            arc="vasan",
        ) from exc
    _sync_session_from_resources(sess, resources)
    return sess


def _create_fresh_vasan_from_resources(
    resources: ArcSharedResources,
    slice_name: Literal["slice1", "slice2"],
) -> VasanSession:
    xp = _resources_party_xp(resources)
    gp = max(0, int(resources.party_gp))
    if slice_name == "slice2":
        sess: VasanSession = VasanSlice2Session.create_standalone(party_xp=xp, party_gp=gp)
    else:
        sess = VasanSlice1Session.create_new(party_xp=xp, party_gp=gp)
    sess.state.elapsed_rounds = resources.elapsed_rounds
    for fid, standing in resources.k1_factions.standings.items():
        if fid in BLACKMARSH_FACTIONS:
            sess.state.k1_factions.standings[fid] = standing.model_copy(deep=True)
    if "faction.bm.vasans" not in resources.k1_factions.standings:
        rep = BLACKMARSH_FACTIONS["faction.bm.vasans"].initial_reputation
        sess.state.k1_factions.standings["faction.bm.vasans"] = FactionStanding(
            faction_id="faction.bm.vasans",
            reputation=rep,
            tier=tier_for_reputation(rep),
            known_to_party=True,
        )
    _sync_session_from_resources(sess, resources)
    return sess


def _merged_vasan_ledgers(
    resources: ArcSharedResources,
    sess: VasanSession,
) -> tuple[FactionLedgerState, TravelLedgerState]:
    """Merge Vasan K1/K3 changes onto cloned shared ledgers without dropping other arcs."""
    vs = sess.state
    k1 = resources.k1_factions.model_copy(deep=True)
    for fid, standing in vs.k1_factions.standings.items():
        if fid in BLACKMARSH_FACTIONS:
            k1.standings[fid] = standing.model_copy(deep=True)
    vasans = k1.standings.get("faction.bm.vasans")
    if vasans is not None and not vasans.known_to_party:
        k1.standings["faction.bm.vasans"] = vasans.model_copy(update={"known_to_party": True})
    for kid in VASAN_KNOWLEDGE:
        if kid in vs.k1_factions.knowledge:
            k1.knowledge[kid] = vs.k1_factions.knowledge[kid].model_copy(deep=True)
    for rid, report in vs.k1_factions.witness_reports.items():
        if rid in VASAN_WITNESS_REPORTS:
            k1.witness_reports[rid] = report.model_copy(deep=True)

    k3 = resources.k3_travel.model_copy(deep=True)
    for cid in VASAN_K3_CLOCKS:
        if cid in vs.k3_travel.clocks:
            k3.clocks[cid] = vs.k3_travel.clocks[cid].model_copy(deep=True)
    force = vs.k3_travel.large_forces.get("force.bm.1406.egil_fleet")
    if force is not None:
        k3.large_forces["force.bm.1406.egil_fleet"] = force.model_copy(deep=True)
    k3.supplies = vs.k3_travel.supplies.model_copy(deep=True)
    return k1, k3


class _ResourcesStateAdapter:
    """Minimal read-only state shim for `roll_check` / `best_hero` / view helpers."""

    class _PartyShim:
        def __init__(self, res: ArcSharedResources) -> None:
            self.units = res.party_units
            self.records = res.party_records
            self.currency_gp = res.party_gp

    def __init__(self, res: ArcSharedResources) -> None:
        self.party = self._PartyShim(res)
        self.location = res.location
        self.elapsed_rounds = res.elapsed_rounds
        self.k1_factions = res.k1_factions
        self.k3_travel = res.k3_travel


def _build_vasan_view_dict(
    resources: ArcSharedResources,
    sess: VasanSession,
    stored_messages: list[str],
) -> dict[str, Any]:
    vs = sess.state
    state_shim = _ResourcesStateAdapter(resources)
    factions = [
        {
            "faction_id": fid,
            "name": BLACKMARSH_FACTIONS[fid].name,
            "leader": BLACKMARSH_FACTIONS[fid].leader_name,
            "reputation": vs.k1_factions.standings[fid].reputation,
            "tier": vs.k1_factions.standings[fid].tier,
            "price_multiplier": 1.0,
            "known": vs.k1_factions.standings[fid].known_to_party,
        }
        for fid in ("faction.bm.vasans", "faction.bm.rangers", "faction.bm.greywood_court")
        if fid in vs.k1_factions.standings
    ]
    knowledge = [
        {
            "knowledge_id": kid,
            "summary": BLACKMARSH_ALL_KNOWLEDGE[kid].summary,
            "status": vs.k1_factions.knowledge[kid].status,
            "canonical_truth": BLACKMARSH_ALL_KNOWLEDGE[kid].canonical_truth,
            "evidence_note": vs.k1_factions.knowledge[kid].evidence_note,
        }
        for kid in VASAN_KNOWLEDGE
        if kid in vs.k1_factions.knowledge and vs.k1_factions.knowledge[kid].status != "unheard"
    ]
    clocks = []
    for cid, spec in VASAN_K3_CLOCKS.items():
        c = vs.k3_travel.clocks.get(cid)
        if c is None:
            continue
        clocks.append(
            {
                "clock_id": cid,
                "label": spec.label,
                "status": c.status,
                "elapsed_rounds": c.elapsed_rounds,
                "deadline_rounds": c.deadline_rounds,
                "stage": c.stage,
                "max_stages": c.max_stages,
                "stages_fired": list(c.stages_fired),
            }
        )
    forces = []
    force = vs.k3_travel.large_forces.get("force.bm.1406.egil_fleet")
    if force is not None:
        forces.append(
            {
                "force_id": force.force_id,
                "nominal_force_size": force.nominal_force_size,
                "completed_stages": list(force.completed_stages),
                "morale_disruption": force.morale_disruption,
                "signal_warned": force.signal_warned,
                "resolved": force.resolved,
                "outcome": force.outcome,
            }
        )
    ending = None
    if vs.succession_outcome != "unresolved":
        ending = _text(sess, succession_ending_id(vs), vs.succession_outcome)
    elif not is_slice2(sess) and vs.quests.get("quest.bmv.coastal_raiders") in SLICE1_DONE:
        key = "fleet_broken" if vs.quests.get("quest.bmv.coastal_raiders") == "broken" else "raid_weathered"
        ending = _text(sess, f"bmv1.ending.{key}", key)

    portrait_keys = _portrait_keys(vs)
    portraits = [
        {"id": k, "name": VASAN_PORTRAITS[k][0], "role": VASAN_PORTRAITS[k][1], "url": VASAN_PORTRAITS[k][2]}
        for k in portrait_keys
    ]

    travel_legs = [row.model_dump() for row in vasan_travel_legs(sess)]
    actions = [row.model_dump() for row in vasan_actions(state_shim, sess)]
    return {
        "slice": "slice2" if is_slice2(sess) else "slice1",
        "title": _text(sess, "bmv2.title" if is_slice2(sess) else "bmv1.title", "Vasan Coast"),
        "location_id": vs.location,
        "location_name": location_name(sess, vs.location),
        "description": current_description(sess),
        "scene_url": VASAN_SCENES.get(vs.location, VASAN_MAP_URL),
        "map_url": VASAN_MAP_URL,
        "portraits": portraits,
        "party_xp": _resources_party_xp(resources),
        "party_gp": vs.party_gp,
        "elapsed_rounds": vs.elapsed_rounds,
        "rations_days": vs.k3_travel.supplies.rations_days,
        "quests": dict(vs.quests),
        "succession_outcome": vs.succession_outcome,
        "grain_pledge": vs.grain_pledge,
        "npc_status": {
            "King Ragnar": "slain" if not vs.ragnar_alive else ("yielded" if vs.ragnar_yielded else ("sober" if vs.ragnar_sober else "in his cups")),
            "Chief Yngvar": "slain" if not vs.yngvar_alive else ("yielded" if vs.yngvar_yielded else "defiant"),
            "Chief Kalfvald": "passed" if not vs.kalfvald_alive else ("stabilized" if vs.kalfvald_stabilized else "failing"),
            "Hamdir": "slain" if not vs.hamdir_alive else ("yielded" if vs.hamdir_yielded else "restless"),
            "Egil Longhair": "slain" if not vs.egil_alive else ("truced" if vs.egil_truced else ("yielded" if vs.egil_yielded else "at anchor")),
        },
        "signet_status": (
            vs.quests.get("quest.bmv.signet_ring", "unknown")
            if is_slice2(sess)
            else ("omen read" if vs.signet_ring_located else "unknown")
        ),
        "omens_read": list(vs.omens_read),
        "factions": factions,
        "knowledge": knowledge,
        "clocks": clocks,
        "large_forces": forces,
        "travel_legs": travel_legs,
        "actions": actions,
        "messages": list(stored_messages[-4:]) or [current_description(sess)],
        "ending_text": ending,
        "can_advance_slice2": can_advance_slice2(sess),
    }


def _settle_vasan_victory_from_input(
    sess: VasanSession,
    enc_id: str,
    yielded: bool,
) -> dict[str, Any]:
    if enc_id == "encounter.bmv.crab_shoals":
        return sess.resolve_crab_island_trial(method="combat")
    if enc_id == "encounter.bmv.supply_guards":
        return sess.sabotage_or_clear_supply_cove(method="combat")
    if enc_id == "encounter.bmv.egil_vanguard":
        return sess.resolve_egil_fleet_stage("vanguard", method="combat")
    if enc_id == "encounter.bmv.egil_command":
        return sess.resolve_egil_fleet_stage("command", method="holmgang_yield" if yielded else "combat")
    if enc_id == "encounter.bmv.daretop_hamdir":
        return sess.resolve_daretop_crisis(action="duel_hamdir_yield" if yielded else "duel_hamdir_lethal")
    if enc_id == "encounter.bmv.taldane_ragnar":
        return sess.taldane_ragnar_audience(action="holmgang_yield" if yielded else "combat")
    if enc_id == "encounter.bmv.gamla_yngvar":
        return sess.resolve_gamla_reckoning(action="holmgang_yield" if yielded else "combat")
    raise ArcTransitionRejectedError(
        f"unknown_vasan_settlement:{enc_id}",
        code="unknown_vasan_settlement",
        arc="vasan",
        method="settle_combat",
    )


class VasanArcAdapter:
    """Typed `RegionalArcAdapter` implementation for Blackmarsh Vasan (Slice 1 + 2)."""

    descriptor = ArcAdapterDescriptor(
        arc="vasan",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_vasan", "advance_vasan_slice2"),
        slice2_advance_methods=("advance_vasan_slice2",),
        combat_launch_method="start_tactical_combat",
        method_aliases={},
        allowed_methods_by_slice={
            "slice1": VASAN_SLICE1_ALLOWED_METHODS,
            "slice2": VASAN_SLICE2_ALLOWED_METHODS,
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
            arc="vasan",
            method=request.method,
            code_prefix="destructive_vasan_transition_rejected",
        )
        is_advance = bool(request.advance_slice2 or request.method == "advance_vasan_slice2")
        allowed_keys = set() if is_advance else {"slice"}
        extra_keys = sorted(k for k in request.params if k not in allowed_keys)
        if extra_keys:
            raise ArcInvalidParamsError(
                f"unexpected_vasan_entry_params:{','.join(extra_keys)}",
                code="unexpected_vasan_entry_params",
                arc="vasan",
                method=request.method,
            )

        if is_advance:
            req_slice: str = "slice2"
        elif "slice" in request.params:
            raw_slice = request.params["slice"]
            if type(raw_slice) is not str or raw_slice not in VALID_VASAN_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_vasan_slice:{raw_slice!r}",
                    code="invalid_vasan_slice",
                    arc="vasan",
                    method=request.method,
                )
            req_slice = raw_slice
        elif request.requested_slice is not None:
            if request.requested_slice not in VALID_VASAN_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_vasan_slice:{request.requested_slice!r}",
                    code="invalid_vasan_slice",
                    arc="vasan",
                    method=request.method,
                )
            req_slice = request.requested_slice
        else:
            req_slice = snapshot.slice or "slice1"

        if snapshot.snapshot_json is None and snapshot.slice is not None:
            raise ArcCorruptStateError(
                f"missing_stored_vasan_snapshot:{snapshot.slice!r}",
                code="missing_stored_vasan_snapshot",
                arc="vasan",
            )

        res = resources.clone()
        notes: list[str] = []
        vsess = _load_vasan_from_resources(snapshot, res)
        if vsess is None:
            vsess = _create_fresh_vasan_from_resources(res, req_slice)  # type: ignore[arg-type]
            xp_before = vsess.state.party_xp
            gp_before = vsess.state.party_gp
            rounds_before = vsess.state.elapsed_rounds
            if req_slice == "slice1":
                receipt = vsess.travel_to("leg.bmv.0913_to_2411", seed=res.rng.randint(0, 10**6))
                notes.append(
                    f"Chartered a coastal skiff from Castle Blackmarsh Harbor to Ysby "
                    f"({receipt.rounds_elapsed // 600} hr, {receipt.charter_gp_spent} gp)."
                )
            transition: ArcEntryTransition = "fresh"
        else:
            xp_before = vsess.state.party_xp - int(getattr(vsess, "_catchup_xp", 0))
            gp_before = vsess.state.party_gp
            rounds_before = vsess.state.elapsed_rounds
            if is_slice2(vsess) and req_slice == "slice1":
                transition = "preserved_slice2_over_slice1"
                notes.append(VASAN_PRESERVED_SLICE2_NOTE)
            elif not is_slice2(vsess) and req_slice == "slice2":
                try:
                    vsess = promote_to_slice2(_ResourcesStateAdapter(res), vsess)
                except ValueError as exc:
                    raise ArcTransitionRejectedError(
                        str(exc),
                        arc="vasan",
                        method=request.method,
                    ) from exc
                transition = "promoted_slice2"
            else:
                transition = "resumed"

        effective_slice: ArcSlice = "slice2" if is_slice2(vsess) else "slice1"
        messages = notes + [current_description(vsess)]
        xp_delta = max(0, vsess.state.party_xp - xp_before)
        gp_delta = vsess.state.party_gp - gp_before
        rounds_delta = max(0, vsess.state.elapsed_rounds - rounds_before)
        k1, k3 = _merged_vasan_ledgers(res, vsess)

        staged = ArcSliceSnapshot(
            arc="vasan",
            slice=effective_slice,
            snapshot_json=dump_vasan_session(vsess),
            messages=messages,
        )
        return ArcEntryOutcome(
            arc="vasan",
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
            rng_state=res.rng.getstate(),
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
                    f"missing_stored_vasan_snapshot:{snapshot.slice!r}",
                    code="missing_stored_vasan_snapshot",
                    arc="vasan",
                )
            return ArcResumeOutcome(
                arc="vasan",
                present=False,
                staged_snapshot=snapshot.model_copy(deep=True),
            )
        res = resources.clone()
        vsess = _load_vasan_from_resources(snapshot, res)
        assert vsess is not None
        effective_slice: ArcSlice = "slice2" if is_slice2(vsess) else "slice1"
        xp_delta = max(0, int(getattr(vsess, "_catchup_xp", 0)))
        k1, k3 = _merged_vasan_ledgers(res, vsess)
        staged = ArcSliceSnapshot(
            arc="vasan",
            slice=effective_slice,
            snapshot_json=dump_vasan_session(vsess),
            messages=list(snapshot.messages),
        )
        return ArcResumeOutcome(
            arc="vasan",
            present=True,
            effective_slice=effective_slice,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_delta,
                k1_factions=k1,
                k3_travel=k3,
            ),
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
                arc="vasan",
                method=request.method,
                code_prefix="destructive_vasan_transition_rejected",
            )
            if request.params:
                extra = sorted(request.params)
                raise ArcInvalidParamsError(
                    f"unexpected_vasan_entry_params:{','.join(extra)}",
                    code="unexpected_vasan_entry_params",
                    arc="vasan",
                    method=request.method,
                )
            return ValidatedArcCommand(
                arc="vasan",
                method=request.method,
                canonical_method=request.method,
                params={},
                hub_hook=request.hub_hook,
                is_slice_advance=True,
            )

        effective_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_VASAN_SLICES else "slice1"
        allowed = self.descriptor.allowed_methods_by_slice.get(effective_slice, frozenset())
        if request.method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_vasan_action:{request.method}",
                code="unknown_vasan_action",
                arc="vasan",
                method=request.method,
            )
        reject_destructive_params(
            request.params,
            arc="vasan",
            method=request.method,
            code_prefix="destructive_vasan_transition_rejected",
        )
        schema = _VASAN_PARAM_SCHEMAS[request.method]
        validated = validate_typed_params(
            schema,
            request.params,
            arc="vasan",
            method=request.method,
            code_prefix="invalid_vasan_params",
        )
        return ValidatedArcCommand(
            arc="vasan",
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
                arc="vasan",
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
                ArcCombatSetupRequest(
                    encounter_id=validated.params["encounter_id"],
                    mode=validated.params["mode"],
                ),
            )
            return ArcCommandOutcome(
                arc="vasan",
                method=request.method,
                activate_arc=setup_out.activate_arc,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
                rng_state=setup_out.rng_state,
            )

        res = resources.clone()
        st_shim = _ResourcesStateAdapter(res)
        vsess = _load_vasan_from_resources(snapshot, res)
        if vsess is None:
            vsess = _create_fresh_vasan_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if is_slice2(vsess) else "slice1"

        xp_before = vsess.state.party_xp - int(getattr(vsess, "_catchup_xp", 0))
        gp_before = vsess.state.party_gp
        rounds_before = vsess.state.elapsed_rounds
        rng = res.rng
        notes: list[str] = []
        result: Any = None
        hero_updates: dict[str, ArcHeroDelta] = {}
        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        method = validated.canonical_method
        params = validated.params
        is_hub_hook = bool(validated.hub_hook or params.get("hub_hook", False))

        try:
            if method == "travel":
                leg_id = str(params["leg_id"])
                spec = VASAN_K3_LEGS.get(leg_id)
                if spec is None or spec.origin != vsess.state.location:
                    raise ValueError(f"invalid_vasan_leg:{leg_id}")
                total, _hid, _sk, _d20, _bonus = roll_check(st_shim, rng, ("perception", "survival"))
                receipt = vsess.travel_to(leg_id, scouting_succeeded=total >= 13, seed=rng.randint(0, 10**6))
                notes.append(
                    f"Sailed {receipt.hexes * 5} miles by {receipt.mode.replace('_', ' ')} to {location_name(vsess, receipt.destination)}"
                    f" ({receipt.rounds_elapsed // 600} hr, {receipt.charter_gp_spent} gp, provisions: {receipt.provision_source})."
                )
                if spec.distant_warning_note and total >= 13:
                    notes.append(spec.distant_warning_note)
                for tr in receipt.clock_transitions:
                    notes.append(_clock_transition_note(tr))
                notes.append(current_description(vsess))
            elif method == "rest":
                kind: Literal["short", "long"] = params["kind"]
                total, *_ = roll_check(st_shim, rng, ("perception",))
                outcome = vsess.camp_rest(kind, watch_perception_succeeded=total >= 15, seed=rng.randint(0, 10**6))
                result = outcome
                if outcome.completed_undisturbed:
                    rest_recovery = kind
                    if kind == "long":
                        update_last_rest_round = True
                notes.append(
                    f"{kind.title()} rest ({outcome.shelter_kind.replace('_', ' ')}): "
                    + ("completed undisturbed" if outcome.completed_undisturbed else "interrupted by a night disturbance")
                    + (f", provisions: {outcome.provision_source}" if outcome.provision_source != "none" else "")
                    + "."
                )
                for tr in outcome.clock_transitions:
                    notes.append(_clock_transition_note(tr))
            elif method == "buy_provisions":
                if vsess.state.location not in SETTLEMENT_LOCATIONS:
                    raise ValueError("provisions_require_settlement")
                cost = PROVISION_GP_PER_DAY * PROVISION_DAYS
                if vsess.state.party_gp < cost:
                    raise ValueError(f"insufficient_gp:need={cost},have={vsess.state.party_gp}")
                vsess.state.party_gp -= cost
                restock_supplies(vsess.state.k3_travel, rations_days=PROVISION_DAYS, water_days=PROVISION_DAYS)
                notes.append(f"Bought {PROVISION_DAYS} days of salted fish, flatbread and water casks ({cost} gp).")
            elif method == "talk_bjarni":
                result = vsess.talk_bjarni_ysby()  # type: ignore[union-attr]
            elif method == "tavis_briefing":
                result = vsess.tavis_shrine_service("briefing")  # type: ignore[union-attr]
            elif method == "tavis_restore":
                result = vsess.tavis_shrine_service("restore")  # type: ignore[union-attr]
                for hid, u in res.party_units.items():
                    if not u.dead:
                        hero_updates[hid] = ArcHeroDelta(hp=u.hp_max, hp_max_reduction=0)
                notes.append(f"Tavis invokes Mannann's restoration over the party ({TAVIS_RESTORE_GP} gp): wounds mended and afflictions cleared.")
            elif method == "tavis_buy_scroll":
                spell_id = str(params["spell_id"])
                buyer_class = str(params["buyer_class"])
                if not buyer_class:
                    eligible = [
                        res.party_units[hid].class_kit
                        for hid in living_hero_ids(st_shim)
                        if _scroll_legal_for_class(res.party_units[hid].class_kit, spell_id)
                    ]
                    buyer_class = eligible[0] if eligible else ""
                result = vsess.tavis_shrine_service("buy_scroll", spell_id=spell_id, buyer_class=buyer_class)  # type: ignore[union-attr]
                notes.append(f"Purchased a Spell Scroll of {spell_id.replace('_', ' ').title()} ({result['gp_spent']} gp) from Tavis's shrine.")
            elif method == "kostbera_omen":
                omen = str(params["omen_kind"])
                pay = "rations" if vsess.state.k3_travel.supplies.rations_days >= 2 else "gp"
                result = vsess.consult_kostbera_omen(omen, pay_with=pay)  # type: ignore[union-attr,arg-type]
                notes.append(f"Paid Kostbera {'2 days of rations' if pay == 'rations' else '20 gp'} for the {OMEN_LABELS.get(omen, omen)} omen.")
            elif method == "crab_sport":
                total, hid, sk, d20, bonus = roll_check(st_shim, rng, ("athletics",))
                notes.append(_check_note(st_shim, total, hid, sk, d20, bonus, 14))
                result = vsess.resolve_crab_island_trial(method="drive_off_sport", check_total=total)  # type: ignore[union-attr]
            elif method == "cove_sabotage":
                total, hid, sk, d20, bonus = roll_check(st_shim, rng, ("stealth",))
                notes.append(_check_note(st_shim, total, hid, sk, d20, bonus, 14))
                result = vsess.sabotage_or_clear_supply_cove(method="stealth_sabotage", check_total=total)  # type: ignore[union-attr]
            elif method == "cove_bluff":
                total, hid, sk, d20, bonus = roll_check(st_shim, rng, ("deception",))
                notes.append(_check_note(st_shim, total, hid, sk, d20, bonus, 14))
                result = vsess.sabotage_or_clear_supply_cove(method="bluff_deter", check_total=total)  # type: ignore[union-attr]
            elif method == "egil_evade":
                total, hid, sk, d20, bonus = roll_check(st_shim, rng, ("stealth",))
                notes.append(_check_note(st_shim, total, hid, sk, d20, bonus, 15))
                result = vsess.resolve_egil_fleet_stage("vanguard", method="stealth_evade", check_total=total)  # type: ignore[union-attr]
            elif method == "egil_truce":
                result = vsess.resolve_egil_fleet_stage("command", method="truce_withdrawal")  # type: ignore[union-attr]
            elif method == "search_cache":
                cache_id = str(params["cache_id"])
                rolls = [rng.randint(1, 20) + skill_bonus(st_shim, hid, "perception") for hid in living_hero_ids(st_shim)]
                entry = vsess.search_cache(cache_id, perception_rolls=rolls)
                dc = next((int(c["perception_dc"]) for c in vsess.fixture.get("caches", []) if c["id"] == cache_id), 0)
                if entry.revealed:
                    notes.append(
                        f"Perception rolls {rolls} vs DC {dc}: the cache is found — "
                        f"{entry.selected_item.replace('_', ' ') if entry.selected_item else 'coin'} recovered and coin added to the party purse."
                    )
                else:
                    notes.append(f"Perception rolls {rolls} vs DC {dc}: nothing turns up, and the trail is lost.")
            elif method == "taldane_archive":
                result = vsess.resolve_signet_ring_hook("skip_archive_inquiry")  # type: ignore[union-attr]
                notes.append("Taldane's skalds recount how the royal signet was lost; the hall accepts your counsel without it.")
            elif method == "ragnar_deliver_signet":
                result = vsess.taldane_ragnar_audience(action="deliver_signet")  # type: ignore[union-attr]
            elif method == "ragnar_parley":
                result = vsess.taldane_ragnar_audience(action="parley")  # type: ignore[union-attr]
            elif method == "daretop_stabilize":
                total, hid, sk, d20, bonus = roll_check(st_shim, rng, ("medicine", "persuasion"))
                notes.append(_check_note(st_shim, total, hid, sk, d20, bonus, 14))
                result = vsess.resolve_daretop_crisis(action="stabilize_kalfvald", check_total=total)  # type: ignore[union-attr]
            elif method == "daretop_back_hamdir":
                result = vsess.resolve_daretop_crisis(action="back_hamdir")  # type: ignore[union-attr]
            elif method == "daretop_broker":
                total, hid, sk, d20, bonus = roll_check(st_shim, rng, ("persuasion",))
                notes.append(_check_note(st_shim, total, hid, sk, d20, bonus, 14))
                result = vsess.resolve_daretop_crisis(action="broker_daretop_compact", check_total=total)  # type: ignore[union-attr]
            elif method == "gamla_parley":
                total, hid, sk, d20, bonus = roll_check(st_shim, rng, ("persuasion",))
                notes.append(_check_note(st_shim, total, hid, sk, d20, bonus, 15))
                result = vsess.resolve_gamla_reckoning(action="thingstead_parley", check_total=total)  # type: ignore[union-attr]
            elif method == "settle_succession":
                result = vsess.settle_vasan_succession(  # type: ignore[union-attr]
                    str(params["outcome"]),
                    report_to_rangers=bool(params["report_to_rangers"]),
                )
            elif method in {"signet_inquire", "signet_redeem", "signet_haggle"}:
                if not isinstance(vsess, VasanSlice2Session):
                    raise ValueError("signet_hook_requires_vasan_slice2")
                if res.location != SIGNET_HOOK_LOCATION:
                    raise ValueError("signet_hook_requires_castle_harbor")
                if method == "signet_inquire":
                    result = vsess.resolve_signet_ring_hook("inquire")
                    notes.append("A Castle Blackmarsh jeweler admits a severed royal signet sits in his strongbox — for a price.")
                elif method == "signet_redeem":
                    result = vsess.resolve_signet_ring_hook("redeem")
                    notes.append(f"Redeemed King Ragnar's signet ring for {result['gp_spent']} gp.")
                else:
                    if SIGNET_HAGGLE_FAILED in vsess.state.facts:
                        raise ValueError("signet_haggle_already_failed")
                    total, hid, sk, d20, bonus = roll_check(st_shim, rng, ("persuasion",))
                    notes.append(_check_note(st_shim, total, hid, sk, d20, bonus, 15))
                    if total >= 15:
                        result = vsess.resolve_signet_ring_hook("redeem", persuasion_total=total)
                        notes.append(f"The jeweler relents: King Ragnar's signet ring for {result['gp_spent']} gp.")
                    else:
                        vsess.state.facts.add(SIGNET_HAGGLE_FAILED)
                        notes.append("The jeweler holds firm at 250 gp and will not haggle further.")
        except (ValueError, KeyError) as exc:
            raise ArcTransitionRejectedError(str(exc), arc="vasan", method=request.method) from exc

        messages = result_messages(vsess, result, notes) if result is not None else (notes or [current_description(vsess)])
        xp_delta = max(0, vsess.state.party_xp - xp_before)
        gp_delta = vsess.state.party_gp - gp_before
        rounds_delta = max(0, vsess.state.elapsed_rounds - rounds_before)
        k1, k3 = _merged_vasan_ledgers(res, vsess)
        staged = ArcSliceSnapshot(
            arc="vasan",
            slice=effective_slice,
            snapshot_json=dump_vasan_session(vsess),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="vasan",
            method=request.method,
            activate_arc=(not is_hub_hook),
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
                work_notes=list(messages) if is_hub_hook else [],
            ),
            messages=list(messages),
            rng_state=res.rng.getstate(),
        )

    def project_view(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcProjectionRequest,
    ) -> ArcProjectionOutcome:
        res = resources.clone() if snapshot.snapshot_json else resources
        vsess = _load_vasan_from_resources(snapshot, res) if snapshot.snapshot_json else None
        vasan_in_slice2 = snapshot.slice == "slice2" and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not vasan_in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_vasan_slice1",
                    arc="vasan",
                    slice="slice1",
                    title="Vasan Coast — Coastal Raiders & Egil's Fleet",
                    subtitle="Ysby, Tavis's Shrine, Kostbera's Omens, the Giant-Crab Shoals & Egil Longhair's Sunrise Raid",
                    level_band=[6, 8],
                    map_url="/assets/scenes/blackmarsh_vasan/vasan_coast_map-v1.png",
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "vasan" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_vasan",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_vasan_slice2",
                arc="vasan",
                slice="slice2",
                title="Vasan Succession — The Throne of Castle Taldane",
                subtitle="King Ragnar's Lost Signet, Daretop's Failing Chief, Chief Yngvar's Holmgang & the Thingstead",
                level_band=[8, 10],
                map_url="/assets/scenes/blackmarsh_vasan/taldane_hall-v1.png",
                started=vasan_in_slice2,
                active=(request.active_arc == "vasan" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_vasan",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none":
            if request.at_castle_hub:
                v_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_VASAN_SLICES else "slice1"
                resume_part = "Coastal Raiders" if v_slice == "slice1" else "Vasan Succession"
                hub_hooks.append(
                    ArcProjectedAction(
                        id="hub:vasan:enter",
                        label=f"Vasan Coast & Succession (Resume — {resume_part})" if snapshot.snapshot_json else "Vasan Coast & Succession (Levels 6–10)",
                        detail="Ysby Harbor, Tavis's Shrine, Kostbera's Hut, Giant-Crab Shoals, Egil's Fleet, Castle Taldane, Gamla & Daretop.",
                        arc="hub",
                        method="enter_vasan",
                        params={"slice": v_slice},
                        variant="travel",
                    )
                )
            if (
                res.location == SIGNET_HOOK_LOCATION
                and snapshot.slice == "slice2"
                and isinstance(vsess, VasanSlice2Session)
                and not vsess.state.signet_ring_recovered
            ):
                vs = vsess.state
                if not vs.signet_ring_located:
                    hub_hooks.append(
                        ArcProjectedAction(
                            id="hub:vasan:signet_inquire",
                            label=_text(vsess, "bmv2.choice.inquire_signet", "Trace Ragnar's lost signet ring"),
                            arc="vasan",
                            method="signet_inquire",
                            params={"_hub_hook": True},
                            variant="primary",
                        )
                    )
                else:
                    gp = res.party_gp
                    hub_hooks.append(
                        ArcProjectedAction(
                            id="hub:vasan:signet_redeem",
                            label="Redeem King Ragnar's signet ring from the jeweler (250 gp)",
                            arc="vasan",
                            method="signet_redeem",
                            params={"_hub_hook": True},
                            enabled=gp >= 250,
                            reason=None if gp >= 250 else "Requires 250 gp.",
                            variant="primary",
                        )
                    )
                    if SIGNET_HAGGLE_FAILED not in vs.facts:
                        st_shim = _ResourcesStateAdapter(res)
                        hid, _sk, bonus = best_hero(st_shim, ("persuasion",))
                        hub_hooks.append(
                            ArcProjectedAction(
                                id="hub:vasan:signet_haggle",
                                label="Haggle for the signet ring (Persuasion DC 15 → 125 gp)",
                                arc="vasan",
                                method="signet_haggle",
                                params={"_hub_hook": True},
                                enabled=gp >= 125,
                                reason=None if gp >= 125 else "Requires 125 gp.",
                                detail=f"One attempt · Best: {res.party_records[hid].name} Persuasion {bonus:+d}",
                            )
                        )

        arc_view = _build_vasan_view_dict(res, vsess, list(snapshot.messages)) if vsess is not None else None
        return ArcProjectionOutcome(
            arc="vasan",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=can_advance_slice2(vsess) if vsess is not None else False,
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        res = resources.clone()
        vsess = _load_vasan_from_resources(snapshot, res)
        if vsess is None:
            vsess = _create_fresh_vasan_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if is_slice2(vsess) else "slice1"

        enc_id = request.encounter_id
        reason = encounter_available(vsess, enc_id, request.mode)
        if reason is not None:
            raise ArcTransitionRejectedError(
                reason,
                code=reason,
                arc="vasan",
                method="start_tactical_combat",
            )
        roster = encounter_roster(vsess, enc_id, request.mode)
        counts: dict[str, int] = {}
        combatant_specs: list[ArcCombatantSpec] = []
        for creature in roster:
            counts[creature] = counts.get(creature, 0) + 1
            blk = resolve_vasan_creature(creature)
            label = LEADER_NAMES.get(creature) or f"{RANK_NAMES.get(creature, blk.srd_ref)} {counts[creature]}"
            combatant_specs.append(
                ArcCombatantSpec(
                    actor_id=f"bmv_{creature}_{counts[creature]}",
                    name=label,
                    creature_ref=f"vasan:{creature}",
                )
            )
        title = ENCOUNTER_TITLES.get(enc_id, enc_id)
        if request.mode == "holmgang":
            title += " · Honor Holmgang"
        leader_id = f"bmv_{HOLMGANG_LEADERS[enc_id]}_1" if enc_id in HOLMGANG_LEADERS else None
        extra_logs: list[tuple[str, str, str]] = []
        if request.mode == "holmgang" and leader_id is not None:
            extra_logs.append(
                (
                    "check",
                    "Holmgang",
                    "Hazel stakes mark the holmgang circle: the challenger yields at a quarter of their Hit Points.",
                )
            )
        ragnar_sober = vsess.state.ragnar_sober if enc_id == "encounter.bmv.taldane_ragnar" else None
        k1, k3 = _merged_vasan_ledgers(res, vsess)
        xp_delta = max(0, int(getattr(vsess, "_catchup_xp", 0)))
        staged = ArcSliceSnapshot(
            arc="vasan",
            slice=effective_slice,
            snapshot_json=dump_vasan_session(vsess),
            messages=list(snapshot.messages),
        )
        return ArcCombatSetupOutcome(
            arc="vasan",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_delta,
                sync_gold=True,
                k1_factions=k1,
                k3_travel=k3,
            ),
            combat_setup=ArcCombatSetup(
                arc="vasan",
                encounter_id=enc_id,
                title=title,
                combatant_specs=combatant_specs,
                can_withdraw=True,
                mode=request.mode,
                holmgang_leader_id=leader_id,
                ragnar_sober=ragnar_sober,
                extra_logs=extra_logs,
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
                arc="vasan",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="vasan",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        res = resources.clone()
        vsess = _load_vasan_from_resources(snapshot, res)
        if vsess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="vasan",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="vasan",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                ),
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        xp_before = vsess.state.party_xp - int(getattr(vsess, "_catchup_xp", 0))
        gp_before = vsess.state.party_gp
        rounds_before = vsess.state.elapsed_rounds
        vres = _settle_vasan_victory_from_input(vsess, result.encounter_id, result.holmgang_leader_yielded)
        # Read after settlement: winning here may itself unlock Slice 2.
        effective_slice: ArcSlice = "slice2" if is_slice2(vsess) else "slice1"
        if result.holmgang_leader_yielded and result.holmgang_leader_id:
            creature_key = HOLMGANG_LEADERS.get(result.encounter_id, "")
            leader_name = LEADER_NAMES.get(creature_key, result.holmgang_leader_id)
            lead_note = [f"Victory in {result.title}: {leader_name} yields the holmgang and lives."]
        else:
            lead_note = [f"Victory in {result.title}!"]
        messages = result_messages(vsess, vres, lead_note)

        xp_delta = max(0, vsess.state.party_xp - xp_before)
        gp_delta = vsess.state.party_gp - gp_before
        rounds_delta = max(0, vsess.state.elapsed_rounds - rounds_before)
        k1, k3 = _merged_vasan_ledgers(res, vsess)
        staged = ArcSliceSnapshot(
            arc="vasan",
            slice=effective_slice,
            snapshot_json=dump_vasan_session(vsess),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="vasan",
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
            messages=list(messages),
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
                arc="vasan",
                method="retreat",
            )
        note = f"Withdrew from {result.title} back to the boats to regroup."
        staged = ArcSliceSnapshot(
            arc="vasan",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="vasan",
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
                arc="vasan",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="vasan",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party regroups safely to rest and prepare another approach."
        staged = ArcSliceSnapshot(
            arc="vasan",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="vasan",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_vasan_adapter() -> VasanArcAdapter:
    """Return a fresh `VasanArcAdapter` instance for registry registration."""
    return VasanArcAdapter()
