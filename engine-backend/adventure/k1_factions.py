"""K1 Campaign Primitives — Factions, Standing, Epistemic Knowledge & Witness Reports.

Framework-independent Pydantic v2 models and pure deterministic state transitions
for Schema-13 campaign saves (reusable across Blackmarsh Borders, Atacyl's Legacy,
and later campaign arcs). Zero imports from `campaign_state.py`, `district.py`, or
any external client module.

Setting provenance: Blackmarsh by Robert S. Conley (CC BY 4.0), anchored to
`docs/adventures/blackmarsh/SOURCE_REVIEW.md` and `Blackmarsh_Ver_11.rtf.txt`.
Rules attribution: `rules/SRD_CC_v5.2.pdf`; see `NOTICE`.
"""
from __future__ import annotations

from typing import Annotated, Iterable, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

StandingTier = Literal["hostile", "wary", "neutral", "cordial", "allied"]
CanonicalTruth = Literal["true", "false", "partial", "uncertain"]
KnowledgeStatus = Literal["unheard", "rumor_heard", "verified_true", "refuted_false", "witnessed"]
ReportStance = Literal["truthful", "omitted", "slanted"]

STANDING_ORDER: tuple[StandingTier, ...] = ("hostile", "wary", "neutral", "cordial", "allied")
STANDING_RANK: dict[StandingTier, int] = {tier: idx for idx, tier in enumerate(STANDING_ORDER)}

# Non-blocking service pricing multipliers by standing tier (Grill Q3).
STANDING_PRICE_MULTIPLIERS: dict[StandingTier, float] = {
    "hostile": 1.30,
    "wary": 1.15,
    "neutral": 1.00,
    "cordial": 0.90,
    "allied": 0.80,
}

Nat = Annotated[int, Field(strict=True, ge=0)]
RepScore = Annotated[int, Field(strict=True, ge=-100, le=100)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


def clamp_reputation(score: int) -> int:
    return max(-100, min(100, int(score)))


def tier_for_reputation(score: int) -> StandingTier:
    """Map numeric standing (-100..+100) to an explicit, monotonic tier."""
    if score <= -50:
        return "hostile"
    if score <= -15:
        return "wary"
    if score < 15:
        return "neutral"
    if score < 50:
        return "cordial"
    return "allied"


# ---------------------------------------------------------------------------
# Immutable declarations (authoring / campaign registry metadata)
# ---------------------------------------------------------------------------


class FactionDefinition(StrictModel):
    """Canonical faction identity, preserving source separation across interests."""

    id: str = Field(pattern=r"^faction\.[a-z0-9_.-]+$")
    name: str = Field(min_length=1)
    source_anchor: str = Field(min_length=1)
    headquarters_hex: str | None = None
    leader_name: str | None = None
    initial_reputation: RepScore = 0
    allied_factions: tuple[str, ...] = ()
    opposed_factions: tuple[str, ...] = ()
    distinct_from: tuple[str, ...] = ()


class KnowledgeDeclaration(StrictModel):
    """Canonical rumor or factual proposition with immutable source truth."""

    id: str = Field(pattern=r"^(rumor|fact)\.[a-z0-9_.-]+$")
    source_anchor: str = Field(min_length=1)
    canonical_truth: CanonicalTruth
    summary: str = Field(min_length=1)
    related_factions: tuple[str, ...] = ()


class WitnessReportSpec(StrictModel):
    """Declared report hook: filing a report updates standing atomically once."""

    report_id: str = Field(pattern=r"^report\.[a-z0-9_.-]+$")
    subject_id: str = Field(pattern=r"^(rumor|fact)\.[a-z0-9_.-]+$")
    recipient_faction: str = Field(pattern=r"^faction\.[a-z0-9_.-]+$")
    stance: ReportStance
    standing_deltas: dict[str, int] = Field(default_factory=dict)
    requires_refuted: bool = False
    requires_verified_or_witnessed: bool = False
    witness_actors: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# Durable Schema-13 state models (strict, JSON-serializable, complete)
# ---------------------------------------------------------------------------


class ReputationChangeRecord(StrictModel):
    event_id: str = Field(min_length=1)
    delta: int = Field(strict=True)
    before: RepScore
    after: RepScore
    round_recorded: Nat
    reason: str = Field(min_length=1)
    witness_actors: list[str] = Field(default_factory=list)


class FactionStanding(StrictModel):
    faction_id: str = Field(pattern=r"^faction\.[a-z0-9_.-]+$")
    reputation: RepScore = 0
    tier: StandingTier = "neutral"
    known_to_party: bool = False
    history: list[ReputationChangeRecord] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent_tier(self) -> FactionStanding:
        expected = tier_for_reputation(self.reputation)
        if self.tier != expected:
            raise ValueError(
                f"faction_tier_mismatch:{self.faction_id}:reputation={self.reputation},tier={self.tier},expected={expected}"
            )
        return self


class KnowledgeEntry(StrictModel):
    knowledge_id: str = Field(pattern=r"^(rumor|fact)\.[a-z0-9_.-]+$")
    status: KnowledgeStatus = "unheard"
    heard_from: str | None = None
    evidence_note: str | None = None
    recorded_round: Nat = 0
    witnesses: list[str] = Field(default_factory=list)


class WitnessReport(StrictModel):
    report_id: str = Field(pattern=r"^report\.[a-z0-9_.-]+$")
    subject_id: str = Field(pattern=r"^(rumor|fact)\.[a-z0-9_.-]+$")
    recipient_faction: str = Field(pattern=r"^faction\.[a-z0-9_.-]+$")
    stance: ReportStance
    filed_round: Nat
    witness_actors: list[str] = Field(default_factory=list)
    applied_deltas: dict[str, int] = Field(default_factory=dict)


class FactionLedgerState(StrictModel):
    """Exact Schema-13 payload for `State.k1_factions`."""

    standings: dict[str, FactionStanding] = Field(default_factory=dict)
    knowledge: dict[str, KnowledgeEntry] = Field(default_factory=dict)
    witness_reports: dict[str, WitnessReport] = Field(default_factory=dict)
    applied_events: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique_applied_events_and_matching_keys(self) -> FactionLedgerState:
        if len(self.applied_events) != len(set(self.applied_events)):
            raise ValueError("duplicate_k1_applied_event")
        for key, standing in self.standings.items():
            if key != standing.faction_id:
                raise ValueError(f"k1_standing_key_mismatch:{key}")
        for key, entry in self.knowledge.items():
            if key != entry.knowledge_id:
                raise ValueError(f"k1_knowledge_key_mismatch:{key}")
        for key, report in self.witness_reports.items():
            if key != report.report_id:
                raise ValueError(f"k1_report_key_mismatch:{key}")
        return self


# ---------------------------------------------------------------------------
# Deterministic state operations (atomic, idempotent, epistemic-safe)
# ---------------------------------------------------------------------------


def initialize_faction_ledger(
    factions: dict[str, FactionDefinition],
    knowledge: dict[str, KnowledgeDeclaration] | None = None,
    *,
    initially_known_factions: set[str] | None = None,
) -> FactionLedgerState:
    """Create a fresh Schema-13 `FactionLedgerState` seeded from declared factions."""
    known = initially_known_factions or set()
    standings: dict[str, FactionStanding] = {}
    for fid, fdef in factions.items():
        rep = clamp_reputation(fdef.initial_reputation)
        standings[fid] = FactionStanding(
            faction_id=fid,
            reputation=rep,
            tier=tier_for_reputation(rep),
            known_to_party=fid in known,
        )
    k_entries: dict[str, KnowledgeEntry] = {}
    if knowledge:
        for kid in knowledge:
            k_entries[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")
    return FactionLedgerState(standings=standings, knowledge=k_entries)


def ensure_faction_registered(
    ledger: FactionLedgerState,
    faction_def: FactionDefinition,
    *,
    known_to_party: bool = False,
) -> FactionStanding:
    """Register a faction into an existing ledger without altering prior standing."""
    if faction_def.id not in ledger.standings:
        rep = clamp_reputation(faction_def.initial_reputation)
        ledger.standings[faction_def.id] = FactionStanding(
            faction_id=faction_def.id,
            reputation=rep,
            tier=tier_for_reputation(rep),
            known_to_party=known_to_party,
        )
    elif known_to_party:
        ledger.standings[faction_def.id].known_to_party = True
    return ledger.standings[faction_def.id]


def apply_standing_delta(
    ledger: FactionLedgerState,
    *,
    faction_id: str,
    delta: int,
    event_id: str,
    current_round: int,
    reason: str,
    factions: dict[str, FactionDefinition],
    witness_actors: list[str] | tuple[str, ...] = (),
) -> FactionStanding:
    """Apply a once-only reputation change to one faction, updating its tier."""
    if faction_id not in factions:
        raise ValueError(f"unknown_faction:{faction_id}")
    if current_round < 0:
        raise ValueError("invalid_round")
    if event_id in ledger.applied_events:
        raise ValueError(f"k1_event_already_applied:{event_id}")
    standing = ensure_faction_registered(ledger, factions[faction_id], known_to_party=True)
    before = standing.reputation
    after = clamp_reputation(before + int(delta))
    standing.reputation = after
    standing.tier = tier_for_reputation(after)
    standing.known_to_party = True
    standing.history.append(
        ReputationChangeRecord(
            event_id=event_id,
            delta=int(delta),
            before=before,
            after=after,
            round_recorded=current_round,
            reason=reason,
            witness_actors=list(witness_actors),
        )
    )
    ledger.applied_events.append(event_id)
    return standing


def hear_rumor(
    ledger: FactionLedgerState,
    *,
    knowledge_id: str,
    declarations: dict[str, KnowledgeDeclaration],
    heard_from: str,
    current_round: int,
) -> KnowledgeEntry:
    """Record that the party heard a rumor/claim without elevating it to fact."""
    if knowledge_id not in declarations:
        raise ValueError(f"unknown_knowledge:{knowledge_id}")
    entry = ledger.knowledge.get(knowledge_id)
    if entry is None:
        entry = KnowledgeEntry(knowledge_id=knowledge_id, status="unheard")
        ledger.knowledge[knowledge_id] = entry
    # Never downgrade an already verified, witnessed, or refuted proposition.
    if entry.status == "unheard":
        entry.status = "rumor_heard"
        entry.heard_from = heard_from
        entry.recorded_round = current_round
    return entry


def verify_knowledge(
    ledger: FactionLedgerState,
    *,
    knowledge_id: str,
    declarations: dict[str, KnowledgeDeclaration],
    evidence_note: str,
    current_round: int,
    witnessed: bool = False,
    witnesses: list[str] | tuple[str, ...] = (),
) -> KnowledgeEntry:
    """Elevate a true/partial/uncertain proposition to `verified_true` or `witnessed`.

    Strictly refuses to verify any rumor whose `canonical_truth == 'false'`
    (e.g. Rumor 10 or Rumor 13 per `SOURCE_REVIEW.md`).
    """
    if knowledge_id not in declarations:
        raise ValueError(f"unknown_knowledge:{knowledge_id}")
    decl = declarations[knowledge_id]
    if decl.canonical_truth == "false":
        raise ValueError(f"cannot_verify_false_rumor:{knowledge_id}")
    if decl.canonical_truth == "uncertain" and not witnessed:
        raise ValueError(f"uncertain_knowledge_requires_direct_witness:{knowledge_id}")
    entry = ledger.knowledge.get(knowledge_id)
    if entry is None:
        entry = KnowledgeEntry(knowledge_id=knowledge_id)
        ledger.knowledge[knowledge_id] = entry
    entry.status = "witnessed" if witnessed else "verified_true"
    entry.evidence_note = evidence_note
    entry.recorded_round = current_round
    if witnesses:
        entry.witnesses = list(witnesses)
    return entry


def refute_rumor(
    ledger: FactionLedgerState,
    *,
    knowledge_id: str,
    declarations: dict[str, KnowledgeDeclaration],
    evidence_note: str,
    current_round: int,
    witnesses: list[str] | tuple[str, ...] = (),
) -> KnowledgeEntry:
    """Mark a false or partial rumor as refuted by evidence without unlocking truth gates."""
    if knowledge_id not in declarations:
        raise ValueError(f"unknown_knowledge:{knowledge_id}")
    decl = declarations[knowledge_id]
    if decl.canonical_truth == "true":
        raise ValueError(f"cannot_refute_true_fact:{knowledge_id}")
    entry = ledger.knowledge.get(knowledge_id)
    if entry is None:
        entry = KnowledgeEntry(knowledge_id=knowledge_id)
        ledger.knowledge[knowledge_id] = entry
    entry.status = "refuted_false"
    entry.evidence_note = evidence_note
    entry.recorded_round = current_round
    if witnesses:
        entry.witnesses = list(witnesses)
    return entry


def is_factual_gate_satisfied(ledger: FactionLedgerState, knowledge_id: str) -> bool:
    """True ONLY when verified or directly witnessed — never from a heard or false rumor."""
    entry = ledger.knowledge.get(knowledge_id)
    return entry is not None and entry.status in {"verified_true", "witnessed"}


def is_rumor_refuted(ledger: FactionLedgerState, knowledge_id: str) -> bool:
    entry = ledger.knowledge.get(knowledge_id)
    return entry is not None and entry.status == "refuted_false"


def file_witness_report(
    ledger: FactionLedgerState,
    spec: WitnessReportSpec,
    *,
    factions: dict[str, FactionDefinition],
    declarations: dict[str, KnowledgeDeclaration],
    current_round: int,
) -> WitnessReport:
    """Atomically commit a witness report to a faction and apply standing deltas once."""
    if spec.report_id in ledger.witness_reports:
        raise ValueError(f"witness_report_already_filed:{spec.report_id}")
    if spec.recipient_faction not in factions:
        raise ValueError(f"unknown_faction:{spec.recipient_faction}")
    if spec.subject_id not in declarations:
        raise ValueError(f"unknown_knowledge:{spec.subject_id}")
    if spec.requires_verified_or_witnessed and not is_factual_gate_satisfied(ledger, spec.subject_id):
        raise ValueError(f"report_requires_verified_knowledge:{spec.subject_id}")
    if spec.requires_refuted and not is_rumor_refuted(ledger, spec.subject_id):
        raise ValueError(f"report_requires_refuted_rumor:{spec.subject_id}")
    for target_fid in spec.standing_deltas:
        if target_fid not in factions:
            raise ValueError(f"unknown_delta_faction:{target_fid}")
        event_key = f"{spec.report_id}:{target_fid}"
        if event_key in ledger.applied_events:
            raise ValueError(f"k1_event_already_applied:{event_key}")

    # Validate everything before mutating so failures remain atomic.
    applied: dict[str, int] = {}
    for target_fid, delta in spec.standing_deltas.items():
        apply_standing_delta(
            ledger,
            faction_id=target_fid,
            delta=delta,
            event_id=f"{spec.report_id}:{target_fid}",
            current_round=current_round,
            reason=f"Witness report {spec.report_id} ({spec.stance}) on {spec.subject_id}",
            factions=factions,
            witness_actors=spec.witness_actors,
        )
        applied[target_fid] = delta

    report = WitnessReport(
        report_id=spec.report_id,
        subject_id=spec.subject_id,
        recipient_faction=spec.recipient_faction,
        stance=spec.stance,
        filed_round=current_round,
        witness_actors=list(spec.witness_actors),
        applied_deltas=applied,
    )
    ledger.witness_reports[spec.report_id] = report
    return report


# ---------------------------------------------------------------------------
# Non-blocking standing queries & strict snapshot validation
# ---------------------------------------------------------------------------


def standing_tier(ledger: FactionLedgerState, faction_id: str) -> StandingTier:
    row = ledger.standings.get(faction_id)
    return row.tier if row is not None else "neutral"


def has_standing_at_least(
    ledger: FactionLedgerState,
    faction_id: str,
    minimum_tier: StandingTier,
) -> bool:
    """Predicate for non-blocking K1 benefits (intel, escorts, discounts, endings)."""
    return STANDING_RANK[standing_tier(ledger, faction_id)] >= STANDING_RANK[minimum_tier]


def standing_price_multiplier(ledger: FactionLedgerState, faction_id: str) -> float:
    return STANDING_PRICE_MULTIPLIERS[standing_tier(ledger, faction_id)]


faction_price_multiplier = standing_price_multiplier


def adjusted_service_cost_gp(ledger: FactionLedgerState, faction_id: str, base_gp: int) -> int:
    """Compute standing-adjusted gp cost (minimum 1 gp for any paid service)."""
    if base_gp <= 0:
        return 0
    return max(1, round(base_gp * standing_price_multiplier(ledger, faction_id)))


def validate_faction_ledger(
    ledger: FactionLedgerState,
    *,
    factions: dict[str, FactionDefinition],
    declarations: dict[str, KnowledgeDeclaration],
    required_factions: Iterable[str] | None = None,
    required_knowledge: Iterable[str] | None = None,
) -> None:
    """Validate a deserialized Schema-13 `k1_factions` ledger against canonical declarations."""
    for fid, standing in ledger.standings.items():
        if fid not in factions:
            raise ValueError(f"k1_unknown_faction_in_state:{fid}")
        if standing.tier != tier_for_reputation(standing.reputation):
            raise ValueError(f"k1_standing_tier_corrupt:{fid}")
    if required_factions is not None:
        missing_factions = sorted(set(required_factions) - set(ledger.standings.keys()))
        if missing_factions:
            raise ValueError(f"k1_missing_required_factions:{','.join(missing_factions)}")
    for kid, entry in ledger.knowledge.items():
        if kid not in declarations:
            raise ValueError(f"k1_unknown_knowledge_in_state:{kid}")
        truth = declarations[kid].canonical_truth
        if truth == "false" and entry.status in {"verified_true", "witnessed"}:
            raise ValueError(f"k1_false_rumor_verified_in_state:{kid}")
        if truth == "true" and entry.status == "refuted_false":
            raise ValueError(f"k1_true_fact_refuted_in_state:{kid}")
    if required_knowledge is not None:
        missing_knowledge = sorted(set(required_knowledge) - set(ledger.knowledge.keys()))
        if missing_knowledge:
            raise ValueError(f"k1_missing_required_knowledge:{','.join(missing_knowledge)}")
    for rid, report in ledger.witness_reports.items():
        if report.recipient_faction not in factions:
            raise ValueError(f"k1_report_unknown_faction:{rid}")
        if report.subject_id not in declarations:
            raise ValueError(f"k1_report_unknown_subject:{rid}")


# ---------------------------------------------------------------------------
# Canonical Blackmarsh K1 Registry (reusable by Borders + Atacyl's Legacy)
# ---------------------------------------------------------------------------


BLACKMARSH_FACTIONS: dict[str, FactionDefinition] = {
    f.id: f
    for f in (
        FactionDefinition(
            id="faction.bm.rangers",
            name="Blackmarsh Rangers",
            source_anchor="0407 Blackoak Castle (RTF L170–179); 0608 Ashdown (L194–197)",
            headquarters_hex="0407",
            leader_name="High Captain Sinerian",
            initial_reputation=0,
            allied_factions=("faction.bm.temple_thor",),
            opposed_factions=("faction.bm.jorvik",),
            distinct_from=("faction.bm.greywood_court",),
        ),
        FactionDefinition(
            id="faction.bm.greywood_court",
            name="Greywood Elven Court & Castle Blackmarsh Governors",
            source_anchor="0913 Castle Blackmarsh (RTF L220–237); 0804 Stardell Falls (L208–213)",
            headquarters_hex="0913",
            leader_name="Governor Tyrilas",
            initial_reputation=0,
            allied_factions=("faction.bm.temple_thor",),
            opposed_factions=("faction.bm.jorvik",),
            distinct_from=("faction.bm.rangers", "faction.bm.inuacus"),
        ),
        FactionDefinition(
            id="faction.bm.inuacus",
            name="Inuacus Keep & Sir Causari's Faction",
            source_anchor="1113 Inuacus Keep (RTF L288–290); Rumor 10 (L136, F)",
            headquarters_hex="1113",
            leader_name="Sir Causari",
            initial_reputation=0,
            allied_factions=(),
            opposed_factions=("faction.bm.jorvik",),
            distinct_from=("faction.bm.greywood_court", "faction.bm.jorvik"),
        ),
        FactionDefinition(
            id="faction.bm.jorvik",
            name="Jorvik & Lord Maracan",
            source_anchor="1316 Jorvik (RTF L318–323); Rumor 13 (L139, F)",
            headquarters_hex="1316",
            leader_name="Lord Maracan",
            initial_reputation=-10,
            allied_factions=(),
            opposed_factions=("faction.bm.greywood_court", "faction.bm.rangers", "faction.bm.inuacus"),
            distinct_from=("faction.bm.inuacus",),
        ),
        FactionDefinition(
            id="faction.bm.temple_thor",
            name="Temple of Thor (Castle Blackmarsh)",
            source_anchor="0913 Temple of Thor (RTF L241–243)",
            headquarters_hex="0913",
            leader_name=None,
            initial_reputation=5,
            allied_factions=("faction.bm.rangers", "faction.bm.greywood_court"),
            opposed_factions=(),
            distinct_from=("faction.bm.greywood_court",),
        ),
        FactionDefinition(
            id="faction.bm.grand_kingdom",
            name="Grand Kingdom Frontier Scouts",
            source_anchor="1316 Jorvik (RTF L322); Southland (L51–53, L62)",
            headquarters_hex=None,
            leader_name=None,
            initial_reputation=0,
            allied_factions=(),
            opposed_factions=(),
            distinct_from=("faction.bm.jorvik", "faction.bm.inuacus"),
        ),
        FactionDefinition(
            id="faction.bm.raven",
            name="Brotherhood of the Raven",
            source_anchor="1807 Brotherhood of the Raven (RTF L351–354); 1905 Rinisar (L359)",
            headquarters_hex="1807",
            leader_name="Autarch Elana",
            initial_reputation=-60,
            allied_factions=(),
            opposed_factions=("faction.bm.ostrobards", "faction.bm.greywood_court", "faction.bm.rangers"),
            distinct_from=("faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        FactionDefinition(
            id="faction.bm.ostrobards",
            name="Ostrobard Marches (Wessex Keep)",
            source_anchor="1602 Bedewald / Wessex Keep (RTF L340–343)",
            headquarters_hex="1602",
            leader_name="Bedewald the Atheling",
            initial_reputation=25,
            allied_factions=("faction.bm.greywood_court", "faction.bm.rangers"),
            opposed_factions=("faction.bm.raven",),
            distinct_from=("faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        FactionDefinition(
            id="faction.bm.vasans",
            name="Vasan Coastal Clans (Taldane, Gamla, Daretop & Ysby)",
            source_anchor="2505 Castle Taldane (RTF L394–399); 2509 Gamla (L400–403); 2704 Daretop (L406–409); 2411 Ysby (L388–391)",
            headquarters_hex="2505",
            leader_name="King Ragnar the Ringless / Contested Thingstead",
            initial_reputation=0,
            allied_factions=(),
            opposed_factions=("faction.bm.grand_kingdom",),
            distinct_from=("faction.bm.rangers", "faction.bm.greywood_court"),
        ),
        FactionDefinition(
            id="faction.bm.azure_court",
            name="Azure King's Merfolk Court",
            source_anchor="2416 Azure King's Grottos (RTF L392); 1107 King Neptar's Funeral (L284)",
            headquarters_hex="2416",
            leader_name="Azure King & Sapphire Enchantress",
            initial_reputation=0,
            allied_factions=("faction.bm.rangers",),
            opposed_factions=("faction.bm.ochre_empire",),
            distinct_from=("faction.bm.vasans", "faction.bm.greywood_court"),
        ),
        FactionDefinition(
            id="faction.bm.ochre_empire",
            name="Ochre Empire Expedition (Church of Sarrath)",
            source_anchor="2618 Search Ship (RTF L404); 1816 Lost Expedition (L355)",
            headquarters_hex="2618",
            leader_name="Lord Travvarn & Archon Devers",
            initial_reputation=-10,
            opposed_factions=("faction.bm.grand_kingdom", "faction.bm.jorvik"),
            distinct_from=("faction.bm.vasans", "faction.bm.raven", "faction.bm.grand_kingdom"),
        ),
        FactionDefinition(
            id="faction.bm.viz_club",
            name="The Viz Club & Northern Explorers",
            source_anchor="0913 The Viz Club & Emporium (RTF L250–259); Rumor 7 (L133)",
            headquarters_hex="0913",
            leader_name="Thil the Cowled & Lord Mazardan's Factor",
            initial_reputation=5,
            allied_factions=("faction.bm.rangers",),
            distinct_from=("faction.bm.greywood_court", "faction.bm.honorable_men"),
        ),
    )
}

# Western Wilds & Oldan Hold faction (L6–11; lazily seeded when entering western_wilds
# so baseline 12-faction SQLite saves remain byte-compatible).
BLACKMARSH_WESTERN_WILDS_FACTIONS: dict[str, FactionDefinition] = {
    f.id: f
    for f in (
        FactionDefinition(
            id="faction.bm.northern_company",
            name="Northern Company of Adventurers (Oldan Hold)",
            source_anchor="0217 Oldan Hold (RTF L158–163); Rumor 7 (L133); Rumor 16 (L142)",
            headquarters_hex="0217",
            leader_name="Lord Mazardan",
            initial_reputation=5,
            allied_factions=("faction.bm.rangers", "faction.bm.viz_club"),
            opposed_factions=(),
            distinct_from=("faction.bm.viz_club", "faction.bm.greywood_court"),
        ),
    )
}

# Greywoods, Stardell Falls & Halfling Shire faction (L5–9; lazily seeded when entering
# greywoods_shire so baseline 12-faction SQLite saves remain byte-compatible).
BLACKMARSH_GREYWOODS_SHIRE_FACTIONS: dict[str, FactionDefinition] = {
    f.id: f
    for f in (
        FactionDefinition(
            id="faction.bm.newcombe_shire",
            name="Newcombe Halfling Shire (Greenton & Strangeholms)",
            source_anchor="0610 Greenton & Sack (RTF L198–201); 0409 Strangeholms (L180–185)",
            headquarters_hex="0610",
            leader_name="Ealdorman Paddock Ryburn & Mayor Holbein Redleaf",
            initial_reputation=5,
            allied_factions=("faction.bm.rangers", "faction.bm.greywood_court"),
            opposed_factions=(),
            distinct_from=("faction.bm.rangers", "faction.bm.greywood_court"),
        ),
    )
}

# Castle Blackmarsh Intrigue & Deeper Undercastle faction (L6–10; lazily seeded when entering
# castle_intrigue so baseline 12-faction SQLite saves remain byte-compatible).
BLACKMARSH_CASTLE_INTRIGUE_FACTIONS: dict[str, FactionDefinition] = {
    f.id: f
    for f in (
        FactionDefinition(
            id="faction.bm.honorable_men",
            name="The Company of Honorable Men",
            source_anchor="0913 Castle Blackmarsh Establishment 11 (RTF L267–269); SOURCE_REVIEW.md L83",
            headquarters_hex="0913",
            leader_name="Varek Vance",
            initial_reputation=-10,
            allied_factions=(),
            opposed_factions=("faction.bm.greywood_court",),
            distinct_from=("faction.bm.inuacus", "faction.bm.jorvik", "faction.bm.viz_club"),
        ),
    )
}

BLACKMARSH_ALL_FACTIONS: dict[str, FactionDefinition] = {
    **BLACKMARSH_FACTIONS,
    **BLACKMARSH_WESTERN_WILDS_FACTIONS,
    **BLACKMARSH_GREYWOODS_SHIRE_FACTIONS,
    **BLACKMARSH_CASTLE_INTRIGUE_FACTIONS,
}

BLACKMARSH_BORDERS_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.09",
            source_anchor="Blackmarsh Rumor 9 (RTF L135, T)",
            canonical_truth="true",
            summary="The Blackmarsh Rangers are recruiting new members.",
            related_factions=("faction.bm.rangers",),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.10",
            source_anchor="Blackmarsh Rumor 10 (RTF L136, F)",
            canonical_truth="false",
            summary="Sir Causari of Inuacus Keep is gathering forces to overthrow the elves.",
            related_factions=("faction.bm.inuacus", "faction.bm.greywood_court"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.12",
            source_anchor="Blackmarsh Rumor 12 (RTF L138, T)",
            canonical_truth="true",
            summary="Beware of those who march underneath the Raven's wings.",
            related_factions=("faction.bm.rangers",),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.13",
            source_anchor="Blackmarsh Rumor 13 (RTF L139, F); SOURCE_REVIEW.md L76",
            canonical_truth="false",
            summary="Atacyl Oathbinder survived the clearing of the lighthouse and is in Jorvik raising an army.",
            related_factions=("faction.bm.jorvik", "faction.bm.greywood_court"),
        ),
        KnowledgeDeclaration(
            id="fact.bm.0702.troll_smoke",
            source_anchor="0702 Ruined Caravan (RTF L204–205)",
            canonical_truth="true",
            summary="Cooking smoke visible two miles off marks six trolls feasting on a slain Muncaester merchant caravan.",
            related_factions=("faction.bm.rangers",),
        ),
        KnowledgeDeclaration(
            id="fact.bm.0702.muncaester_ledger",
            source_anchor="0702 Ruined Caravan (RTF L204–205); 1305 Muncaester (L302–307)",
            canonical_truth="true",
            summary="Recovered Muncaester caravan seal and manifest proving the fallen train hailed from Duke Caedwine's port.",
            related_factions=("faction.bm.rangers",),
        ),
        KnowledgeDeclaration(
            id="fact.bm.0912.signal_chain_verified",
            source_anchor="0912 Fishing Island & Signal Towers (RTF L218–219)",
            canonical_truth="true",
            summary="The south-headland watchtower's fire relay reaches Castle Blackmarsh and warns the shore of raiders.",
            related_factions=("faction.bm.greywood_court", "faction.bm.inuacus"),
        ),
        KnowledgeDeclaration(
            id="fact.bm.1113.causari_lawful_advocacy",
            source_anchor="1113 Inuacus Keep (RTF L288–290)",
            canonical_truth="true",
            summary="Sir Causari holds Inuacus Keep loyally against marshes and Jorvik while advocating lawful political return to human rule, not armed revolt.",
            related_factions=("faction.bm.inuacus", "faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bm.0107.sigrun_march_spotted",
            source_anchor="0107 Sigrun's Brigands (RTF L152–153)",
            canonical_truth="true",
            summary="Sigrun the Boneless leads 115 brigands and five officers marching east toward Blackoak Castle for vengeance.",
            related_factions=("faction.bm.rangers",),
        ),
        KnowledgeDeclaration(
            id="fact.bm.0309.ooze_spillover",
            source_anchor="0309 Wizard's Keep (RTF L166–167); 0409 Strangeholms (L184)",
            canonical_truth="true",
            summary="Ochre jellies and a huge black pudding infest the ruined Bright Empire keep northwest of Strangeholms.",
            related_factions=("faction.bm.rangers",),
        ),
        KnowledgeDeclaration(
            id="fact.bm.0309.bright_empire_containment",
            source_anchor="0309 Wizard's Keep (RTF L166–167); SRD 5.2 Ochre Jelly p. 309 & Black Pudding pp. 262–263",
            canonical_truth="true",
            summary="Carved containment notes warn that Slashing or Lightning splits the keep's oozes, while Mending repairs corroded steel.",
            related_factions=("faction.bm.rangers",),
        ),
        KnowledgeDeclaration(
            id="fact.bm.0407.rangers_multiracial_accord",
            source_anchor="0407 Blackoak Castle (RTF L170–179)",
            canonical_truth="true",
            summary="Blackoak's garrison fields fifty elves, sixty humans, forty dwarves, and twenty halflings together, refuting Maracan's elven-lackey slur.",
            related_factions=("faction.bm.rangers", "faction.bm.grand_kingdom", "faction.bm.jorvik"),
        ),
        KnowledgeDeclaration(
            id="fact.bm.1316.maracan_propaganda",
            source_anchor="1316 Jorvik (RTF L318–323)",
            canonical_truth="true",
            summary="Lord Maracan poses as a regional authority to Grand Kingdom scouts while stoking resentment against the elves and Rangers.",
            related_factions=("faction.bm.jorvik", "faction.bm.grand_kingdom", "faction.bm.greywood_court"),
        ),
    )
}

BLACKMARSH_LEGACY_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="fact.bm.0918.conclave_scouted",
            source_anchor="0918 Sir Autse Darkheart's Conclave (RTF L274–275)",
            canonical_truth="true",
            summary="Sir Autse Darkheart, a wraith commander, holds the ruined Bright Empire bluff conclave with an undead garrison.",
            related_factions=("faction.bm.temple_thor", "faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bm.0918.darkheart_broken",
            source_anchor="0918 Sir Autse Darkheart's Conclave (RTF L274–275)",
            canonical_truth="true",
            summary="Sir Autse Darkheart was destroyed inside the ruined bluff conclave and his campaign orders were recovered.",
            related_factions=("faction.bm.temple_thor", "faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bm.1214.coven_testimony",
            source_anchor="1214 Atacyl's Surviving Coven (RTF L294–295)",
            canonical_truth="true",
            summary="Aging warlock elders on the marsh island witnessed Atacyl's madness a century ago and confirm he was destroyed forty years back.",
            related_factions=("faction.bm.greywood_court", "faction.bm.temple_thor"),
        ),
        KnowledgeDeclaration(
            id="fact.bm.0913.deep_vault_tally",
            source_anchor="0913 Castle Blackmarsh unexplored undercastle levels (RTF L228–237)",
            canonical_truth="true",
            summary="Darkheart's ciphered orders tally sealed lower masonry vaults beneath Castle Blackmarsh beyond the lower works.",
            related_factions=("faction.bm.greywood_court",),
        ),
    )
}

BLACKMARSH_RAVEN_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="fact.bm.1905.hydra_plot_broken",
            source_anchor="1905 Rinisar's Camp & 1701 Hydra Cave (RTF L345–346, L359–360)",
            canonical_truth="true",
            summary="Rinisar Anothil's Raven camp plotted to drive the coastal tide-hydra across Wessex steadings.",
            related_factions=("faction.bm.raven", "faction.bm.ostrobards"),
        ),
        KnowledgeDeclaration(
            id="fact.bm.2109.kinkaris_skimming",
            source_anchor="2109 Tribute Place (RTF L371–373, Grill Q2)",
            canonical_truth="true",
            summary="Tribute collector Kinkaris holds a Lawful Raven writ while covertly skimming a third of Orc tribute.",
            related_factions=("faction.bm.raven",),
        ),
        KnowledgeDeclaration(
            id="fact.bm.1807.scytheback_cipher",
            source_anchor="1807 / 2105 Scytheback Cipher (RTF L351–354, L367–370)",
            canonical_truth="true",
            summary="Red dragon Scytheback views the Brotherhood of the Raven enclave as expendable western vanguard pawns.",
            related_factions=("faction.bm.raven", "faction.bm.ostrobards", "faction.bm.greywood_court"),
        ),
    )
}

# Vasan Succession & Coastal Conflict (L6–10; docs/adventures/blackmarsh/vasan/CONTRACTS.md).
BLACKMARSH_VASAN_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.08",
            source_anchor="Blackmarsh Rumor 8 (RTF L134, T)",
            canonical_truth="true",
            summary="King Ragnar's grip on the throne of Castle Taldane is weak. Civil war is about to ensue.",
            related_factions=("faction.bm.vasans",),
        ),
        KnowledgeDeclaration(
            id="fact.bm.1406.egil_dawn_raid",
            source_anchor="1406 Egil Longhair's Raiding Fleet (RTF L324–325)",
            canonical_truth="true",
            summary="Two Vasan longships under Egil Longhair hold station off the leeward reefs with 150 warriors planning to raid at sunrise.",
            related_factions=("faction.bm.vasans",),
        ),
        KnowledgeDeclaration(
            id="fact.bm.2015.supply_cove",
            source_anchor="2015 Vasan Return-Voyage Supply Guards (RTF L365–366)",
            canonical_truth="true",
            summary="Ten Vasan guards watch Egil Longhair's return-voyage provisions stacked in the shingle supply cove.",
            related_factions=("faction.bm.vasans",),
        ),
        KnowledgeDeclaration(
            id="fact.bm.2505.signet_at_jeweler",
            source_anchor="2505 Castle Taldane Rumor (RTF L398); GRILL_DECISIONS.md Q2",
            canonical_truth="true",
            summary="King Ragnar's severed royal signet ring rests in a Castle Blackmarsh jeweler's keeping and can be redeemed or recovered.",
            related_factions=("faction.bm.vasans", "faction.bm.greywood_court"),
        ),
        KnowledgeDeclaration(
            id="fact.bm.2704.kalfvald_crisis",
            source_anchor="2704 Daretop Succession (RTF L406–409)",
            canonical_truth="true",
            summary="Chief Kalfvald of Daretop is failing in age while supplying Castle Taldane's grain; his son Hamdir does not share Ragnar's loyalty.",
            related_factions=("faction.bm.vasans",),
        ),
    )
}

# Smoking Bay Exploration & Viz (L8–12; docs/adventures/blackmarsh/smoking_bay/PLAN.md).
BLACKMARSH_SMOKING_BAY_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.07",
            source_anchor="Blackmarsh Rumor 7 (RTF L133, partially False)",
            canonical_truth="partial",
            summary="Lord Mazardan of Oldan Hold is rumored to pay 1,000 gp per Viz (actual offer: 200 gp).",
            related_factions=("faction.bm.viz_club",),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.14",
            source_anchor="Blackmarsh Rumor 14 (RTF L140, T)",
            canonical_truth="true",
            summary="A strange maelstrom churns in western Smoking Bay with sunken treasure on the seabed.",
            related_factions=("faction.bm.viz_club", "faction.bm.azure_court"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.17",
            source_anchor="Blackmarsh Rumor 17 (RTF L143, F)",
            canonical_truth="false",
            summary="False rumor claiming Myrmidons of Sarrath are leading an invasion force into Blackmarsh.",
            related_factions=("faction.bm.ochre_empire", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsb.neptar_son_slain",
            source_anchor="1107 King Neptar's Funeral (RTF L284)",
            canonical_truth="true",
            summary="King Neptar's son was slain by the great Water Elemental at the Western Bay Maelstrom.",
            related_factions=("faction.bm.azure_court",),
        ),
        KnowledgeDeclaration(
            id="fact.bmsb.ochre_single_search_ship",
            source_anchor="1816 / 2618 Ochre Expedition (RTF L355, L404)",
            canonical_truth="true",
            summary="Lord Travvarn commands a single Ochre Empire search vessel seeking the lost lagoon scout ship.",
            related_factions=("faction.bm.ochre_empire", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsb.sapphire_wizard_bond",
            source_anchor="2416 Azure King's Grottos (RTF L392)",
            canonical_truth="true",
            summary="The Sapphire Enchantress advises the Azure King and is the current lover of the Wizard of the Isle.",
            related_factions=("faction.bm.azure_court", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsb.skeleton_rebuilding",
            source_anchor="2714 Rebuilding Crystalline Skeleton (RTF L414)",
            canonical_truth="true",
            summary="A giant crystalline skeleton 100 ft beneath the foaming eastern trench is assembling itself more completely.",
            related_factions=("faction.bm.azure_court", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsb.dragon_turtle_sleeping",
            source_anchor="1914 Sleeping Dragon Turtle (RTF L363)",
            canonical_truth="true",
            summary="A colossal Dragon Turtle sleeps in Sheltered Bay.",
            related_factions=("faction.bm.azure_court", "faction.bm.viz_club"),
        ),
    )
}

# Ostrobard Heartland & Dragonbane (L5–10; docs/adventures/blackmarsh/ostrobard/PLAN.md).
BLACKMARSH_OSTROBARD_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.05",
            source_anchor="Blackmarsh Rumor 5 (RTF L131, T); 1305 Muncaester (L306)",
            canonical_truth="true",
            summary="The Duke of the Ostrobards is noted for his wild parties and demands tales from newcomers.",
            related_factions=("faction.bm.ostrobards",),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.15",
            source_anchor="Blackmarsh Rumor 15 (RTF L141, T); 1503 Egbert's Farm (L326)",
            canonical_truth="true",
            summary="The Ostrobards are having trouble with attacks by hippogriffs.",
            related_factions=("faction.bm.ostrobards", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.20",
            source_anchor="Blackmarsh Rumor 20 (RTF L146, F)",
            canonical_truth="false",
            summary="False rumor claiming the Duke of the Ostrobards is going to hold Blackmarsh's first grand tourney.",
            related_factions=("faction.bm.ostrobards",),
        ),
        KnowledgeDeclaration(
            id="fact.bmo.1103_centaur_rustlers",
            source_anchor="1103 Centaur Cattle Rustlers (RTF L282–283)",
            canonical_truth="true",
            summary="Sixteen centaurs are running down a Wedmor cattle herd east of the settlement.",
            related_factions=("faction.bm.ostrobards",),
        ),
        KnowledgeDeclaration(
            id="fact.bmo.1302_camden_iron_pressure",
            source_anchor="1302 Camden Iron Mines (RTF L298–301)",
            canonical_truth="true",
            summary="Lord Varxis's western iron shafts face raiders and highland griffons with stretched patrols.",
            related_factions=("faction.bm.ostrobards",),
        ),
        KnowledgeDeclaration(
            id="fact.bmo.1706_dragon_carcass",
            source_anchor="1706 Rocs & Dead Young Dragon (RTF L347–348); 1309 (L312); 2105 (L369)",
            canonical_truth="true",
            summary="Four rocs from the Mountain That Fell feast on Scytheback's missing young red dragon 300 yards west of a charred fifth roc.",
            related_factions=("faction.bm.ostrobards", "faction.bm.rangers"),
        ),
    )
}

# Dragon Alliances & the Mountain (L10–12; docs/adventures/blackmarsh/dragon_mountain/PLAN.md).
BLACKMARSH_DRAGON_MOUNTAIN_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.06",
            source_anchor="Blackmarsh Rumor 6 (RTF L132, F); 1309 Wizard of the Isle (L314–317)",
            canonical_truth="false",
            summary="False rumor claiming the Wizard of the Isle lets anyone who stumps him with a riddle stay on The Mountain That Fell.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmdm.1902_silver_veins",
            source_anchor="1902 Scytheback's Ruined Settlement (RTF L357–358); SOURCE_REVIEW.md L67",
            canonical_truth="true",
            summary="Scytheback burned out the northern Ostrobard silver settlement decades ago, leaving abandoned mines and a Raven courier drop.",
            related_factions=("faction.bm.ostrobards", "faction.bm.raven"),
        ),
        KnowledgeDeclaration(
            id="fact.bmdm.2105_brood_ledger",
            source_anchor="2105 Scytheback, Dakack & Their Young (RTF L367–370); 1807 (L351); 1706 (L347)",
            canonical_truth="true",
            summary="Ancient red dragon Scytheback, adult mate Dakack, and their remaining sub-adult young lair in Dragonbone Caverns, using the Brotherhood of the Raven as expendable pawns.",
            related_factions=("faction.bm.ostrobards", "faction.bm.raven", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmdm.1307_naomi_history",
            source_anchor="1307 Naomi's Island (RTF L310–311)",
            canonical_truth="true",
            summary="Sorceress Naomi guards an unspoiled Smoking Bay island with dryads after being spurned centuries ago by the Wizard of the Isle.",
            related_factions=("faction.bm.viz_club", "faction.bm.azure_court"),
        ),
        KnowledgeDeclaration(
            id="fact.bmdm.1309_mountain_viz_and_ward",
            source_anchor="1309 The Mountain That Fell & Wizard of the Isle (RTF L38–42, L312–317, L349)",
            canonical_truth="true",
            summary="The beachless viz-rich slopes of The Mountain That Fell teem with flyers and volcanic stone; the Wizard and his golden construct Cee-Three apprehend intruders and escort them off the isle.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers", "faction.bm.azure_court"),
        ),
    )
}

# Western Wilds & Oldan Hold (L6–11; docs/adventures/blackmarsh/western_wilds/PLAN.md).
BLACKMARSH_WESTERN_WILDS_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.01",
            source_anchor="Blackmarsh Rumor 1 (RTF L127, F); 0413 Cruk's Grove (L186–187)",
            canonical_truth="false",
            summary="False rumor claiming Strangeholms halflings uncovered a powerful sword of law.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.02",
            source_anchor="Blackmarsh Rumor 2 (RTF L128, T); 0211 King Graptar (L154–155)",
            canonical_truth="true",
            summary="Goblins roam the Pendar Mountains under King Graptar the Stupendous.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.11",
            source_anchor="Blackmarsh Rumor 11 (RTF L137, F); 0415 Three Sisters (L188–189)",
            canonical_truth="false",
            summary="False rumor claiming three beautiful maidens on the westernmost lake bestow treasure on those who please them.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.16",
            source_anchor="Blackmarsh Rumor 16 (RTF L142, T); 0217 Oldan Hold (L158–163)",
            canonical_truth="true",
            summary="Lord Mazardan hosts a lavish annual Explorers' Banquet at Oldan Hold for proven adventurers.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.19",
            source_anchor="Blackmarsh Rumor 19 (RTF L145, T); 0616 Ruchill Burn (L202–203)",
            canonical_truth="true",
            summary="Bright Empire magic-users built conclaves south of the Black Marshes; dangerous ruins remain untouched.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0217_mazardan_viz_rate",
            source_anchor="0217 Oldan Hold (RTF L158–163); Rumor 7 (L133, partially False)",
            canonical_truth="true",
            summary="Lord Mazardan pays 200 gp per Viz at Oldan Hold (not the rumored 1,000 gp) and commissions Bolzak Viz-alloy craft.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0211_graptar_base",
            source_anchor="0211 King Graptar (RTF L154–155)",
            canonical_truth="true",
            summary="King Graptar moved 150 goblins and twelve hobgoblin guards into the Pendar Mountains to raid Newcombe halflings.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0413_sword_of_law",
            source_anchor="0413 Cruk's Kobolds (RTF L186–187)",
            canonical_truth="true",
            summary="High Chief Cruk's 190 kobolds worship an untouched glowing Sword of Law in the central forest grove north of the lake.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0415_nixie_rivalry",
            source_anchor="0415 Three Sisters (RTF L188–189); 0515 Lake King (L190–191); SOURCE_REVIEW.md L73",
            canonical_truth="true",
            summary="Three rival nixie sisters on the Three Sisters islets are the Lake King's quarreling daughters competing over charmed captives.",
            related_factions=("faction.bm.northern_company",),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0105_viz_metal_vein",
            source_anchor="0105 Daur Anthar (RTF L150–151)",
            canonical_truth="true",
            summary="Gamli Norreshield's abandoned forge at Daur Anthar holds a Viz-rich metal vein guarded by an ancient Earth Elemental vulnerable to Thunder.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0616_ruchill_bridges",
            source_anchor="0616 Ruchill Burn Conclave (RTF L202–203)",
            canonical_truth="true",
            summary="Fifty-foot limestone cliffs along Ruchill Burn hide tiered Bright Empire Viz vaults linked by treacherous gorge bridges.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0214_black_dragons",
            source_anchor="0214 Black Dragon Mother & Child (RTF L156–157)",
            canonical_truth="true",
            summary="An old black dragon mother and her young child feed on a slaughtered deer herd in an acid-scarred western meadow fen.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
    )
}

BLACKMARSH_BASELINE_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    **BLACKMARSH_BORDERS_KNOWLEDGE,
    **BLACKMARSH_LEGACY_KNOWLEDGE,
    **BLACKMARSH_RAVEN_KNOWLEDGE,
    **BLACKMARSH_VASAN_KNOWLEDGE,
    **BLACKMARSH_SMOKING_BAY_KNOWLEDGE,
}

BLACKMARSH_CORE_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    **BLACKMARSH_BASELINE_KNOWLEDGE,
    **BLACKMARSH_OSTROBARD_KNOWLEDGE,
    **BLACKMARSH_DRAGON_MOUNTAIN_KNOWLEDGE,
}

BLACKMARSH_SOUTHERN_FRONTIER_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="fact.bmsf.1518_maracan_ulterior_agenda",
            source_anchor="1518 Norbury Castle (RTF L334–339); 1316 Jorvik (L318–323)",
            canonical_truth="true",
            summary="Audited Norbury dispatches confirm Lord Maracan of Jorvik feeds slanted intelligence to Grand Kingdom frontier scouts to inflame anti-elf and anti-Ranger hostility.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.jorvik", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1217_giant_steading",
            source_anchor="1217 Hill Giant Steading (RTF L296–297); Westwall (L123–125)",
            canonical_truth="true",
            summary="Eight hill giants hold a timber steading in the northern Westwall foothills, raiding farms around Jorvik and Norbury Castle.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.jorvik"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1306_smuggler_channels",
            source_anchor="1306 Smuggler Fishing Isles (RTF L308–309); 1305 Muncaester (L302–307)",
            canonical_truth="true",
            summary="Five fishing islets southwest of Muncaester harbor smuggler clans moving contraband past Duke Caedwine's taxmen and charting hidden coastal lanes.",
            related_factions=("faction.bm.ostrobards", "faction.bm.grand_kingdom"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1014_chimera_rookery",
            source_anchor="1014 Chimera Nesting Island (RTF L280–281)",
            canonical_truth="true",
            summary="A mist-ringed island in the central Black Marshes is a fiery nesting ground for a herd of winged chimerae.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1609_shelleater_feud",
            source_anchor="1609 Shelleater Kobold Clans (RTF L343–344)",
            canonical_truth="true",
            summary="Three hundred twenty-five Shelleater kobolds occupy the coast-swamp strip in six feuding clans that unite only when outsiders invade.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1709_mountain_stone_link",
            source_anchor="1709 Weretiger Monolith (RTF L349–350); 1309 Mountain That Fell (L312–313)",
            canonical_truth="true",
            summary="The matte-black monolith crowning the Tave Marshes outcrop is composed of the exact same star-fallen stone as The Mountain That Fell in Smoking Bay.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1709_all_races_weretigers",
            source_anchor="1709 Weretiger Monolith (RTF L349–350)",
            canonical_truth="true",
            summary="Under every Full Moon, weretigers of every race—elves, humans, halflings, dwarves, orcs, goblins, and kobolds—emerge from the Tave bogs for solemn rites at the black monolith.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.rangers", "faction.bm.viz_club"),
        ),
    )
}

BLACKMARSH_GREYWOODS_SHIRE_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.03",
            source_anchor="Blackmarsh Rumor 3 (RTF L129, T); 0605 Planar Fire Breach (L192–193)",
            canonical_truth="true",
            summary="The boundary between worlds runs thin inside the Greywoods, tearing open into a fiery planar breach.",
            related_factions=("faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.04",
            source_anchor="Blackmarsh Rumor 4 (RTF L130, F); 0804 Stardell Falls (L208–213)",
            canonical_truth="false",
            summary="False tavern slander claiming the Greywood elves hold wild parties of debauchery in Castle Blackmarsh.",
            related_factions=("faction.bm.greywood_court",),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0610_sack_market_accord",
            source_anchor="0610 Greenton & Sack Market (RTF L198–201)",
            canonical_truth="true",
            summary="Greenton leads the Newcombe Halfling farms while outside merchants bid atop stuffed woolsacks in Sack under Sheriff Barris Ironoak's twenty constables.",
            related_factions=("faction.bm.newcombe_shire",),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0409_holbein_keep_spillover",
            source_anchor="0409 Strangeholms (RTF L180–185); 0309 Wizard's Keep (L166–167)",
            canonical_truth="true",
            summary="Mayor Holbein Redleaf's Strangeholms farms supply Castle Blackoak while struggling against oozes creeping southeast from the ruined wizard's keep.",
            related_factions=("faction.bm.newcombe_shire", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0608_ashdown_ranger_kin",
            source_anchor="0608 Ashdown (RTF L194–197); 0407 Blackoak Castle (L170–179)",
            canonical_truth="true",
            summary="Retired Rangers and active patrol families across halflings, humans, dwarves, and elves hold Ashdown under Councilor Neera Dane and High Captain Sinerian.",
            related_factions=("faction.bm.rangers", "faction.bm.newcombe_shire"),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0804_stardell_viz_and_temple",
            source_anchor="0804 Stardell Falls (RTF L208–213); Greywoods (L109–111)",
            canonical_truth="true",
            summary="King Nilal and Lady Aerindel rule Stardell Falls from twin grey-stone towers straddling a forty-foot Viz waterfall that hides a rock-carved Temple of Silvanus behind the falls.",
            related_factions=("faction.bm.greywood_court", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0605_planar_fire_breach",
            source_anchor="0605 Planar Fire Breach (RTF L192–193); Rumor 03 (L129)",
            canonical_truth="true",
            summary="Forty-eight Greywood elves battle twelve flame elementals pouring from a torn planar wall while elven wardens ring the wildfire to save the Grey Ash canopy.",
            related_factions=("faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0302_rednut_snake_dens",
            source_anchor="0302 Rednut River Snake Dens (RTF L164–165); Rednut River (L88–90)",
            canonical_truth="true",
            summary="Honeycombed giant snake burrows line the inner Rednut River bend where floating autumn rednuts draw swooping griffons and hippogriffs.",
            related_factions=("faction.bm.rangers", "faction.bm.ostrobards", "faction.bm.newcombe_shire"),
        ),
    )
}

BLACKMARSH_NORTHEAST_WILDS_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.18",
            source_anchor="Blackmarsh Rumor 18 (RTF L144, F); Crimson Hills (L103–105); 2306 (L382–383)",
            canonical_truth="false",
            summary="False rumor claiming so many orcs died in the Crimson Hills that the hills are haunted by their spectres.",
            related_factions=("faction.bm.vasans", "faction.bm.rangers", "faction.bm.ostrobards"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2306_ravine_battle",
            source_anchor="2306 Berserkers Surrounded by Orcs (RTF L382–383); 2505 (L394); 2207 (L380)",
            canonical_truth="true",
            summary="Fifteen berserkers from Castle Taldane were pinned on a Crimson Hills ridge between two ravines by thirty Bloodcrusher orcs; the echoing cries were living war-horns, not orc spectres.",
            related_factions=("faction.bm.vasans", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2203_pixie_canopy",
            source_anchor="2203 Pixie Village (RTF L378–379)",
            canonical_truth="true",
            summary="Eighty-five forest pixies inhabit miniature wooden platforms suspended among the northeastern forest trees and gleefully torment intruders while remembering a century of local canopy lore.",
            related_factions=("faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2201_raven_reoccupation_fate",
            source_anchor="2201 Cursed Black-Stone Castle (RTF L376–377); 1807 (L351–354)",
            canonical_truth="true",
            summary="Every band that tried to reoccupy the ruined black-stone castle—most recently the Brotherhood of the Raven a century ago—perished in twisted skeletal agony after the Full Moon.",
            related_factions=("faction.bm.raven", "faction.bm.rangers", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2201_black_stone_provenance",
            source_anchor="2201 Cursed Black-Stone Castle (RTF L376–377); 1309 (L312); 1709 (L349)",
            canonical_truth="true",
            summary="The black-stone castle's ashlar masonry shares the same star-fallen mineral grain as The Mountain That Fell and the Tave Marshes monolith, resonating acutely under the Full Moon.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2401_ant_warrens_viz",
            source_anchor="2401 Giant Ant Warrens (RTF L384–385); Viz (L43–47)",
            canonical_truth="true",
            summary="Three hundred giant ants burrow along a half-mile northeastern river valley; exactly one in twenty of their pearlescent eggs holds pure physical Viz.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2401_cube_star_fallen_origin",
            source_anchor="2401 Buried 10'×10'×10' Cube (RTF L384–385); 1309 (L312); SOURCE_REVIEW.md L78",
            canonical_truth="true",
            summary="The giant ant Queen's Chamber encloses a buried 10'×10'×10' black cubical artifact with a flush door linked to star-fallen Viz craft; its deeper pre-Shattering function remains an open mystery.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers"),
        ),
    )
}

BLACKMARSH_CASTLE_INTRIGUE_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="fact.bmci.honorable_men_rackets",
            source_anchor="0913 Establishment 11 Company of Honorable Men (RTF L267–269)",
            canonical_truth="true",
            summary="Descendants of dispossessed Blackmarsh nobles run caravan extortion and harbor smuggling under Varek Vance while courting anti-elven discontent.",
            related_factions=("faction.bm.honorable_men", "faction.bm.greywood_court"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.thoth_vault_translation",
            source_anchor="0913 Establishment 02 Temple of Thoth (RTF L238–240); legacy/PLAN.md",
            canonical_truth="true",
            summary="Temple of Thoth archives map the rubble-blocked descent behind the lower castle workroom and record Bright Empire counter-passphrases for Atacyl's sealed vaults.",
            related_factions=("faction.bm.greywood_court", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.driftwood_royal_seal",
            source_anchor="Blackmarsh Geography Driftwood Isle (RTF L79–81)",
            canonical_truth="true",
            summary="A shipwrecked young Grand Kingdom high noble washed ashore on Driftwood Isle's southeast peninsula clutching an authentic gold royal seal necklace.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.greywood_court"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.sandstone_smuggler_vault_key",
            source_anchor="Blackmarsh Geography Sandstone Island (RTF L91–93); Town 11 (L267–269)",
            canonical_truth="true",
            summary="Smugglers hiding inside Sandstone Island's Sheltered Bay chasms cached stolen Abrams cargo, physical Viz, and a wax-impressed iron key to Castle Blackmarsh's deepest masonry.",
            related_factions=("faction.bm.honorable_men", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.deep_vault_cleared",
            source_anchor="0913 Castle Blackmarsh Deeper Undercastle (RTF L228–237); legacy/PLAN.md",
            canonical_truth="true",
            summary="All three sealed vaults beyond the castle lower workroom—Construct Gallery, Sunken Blood-Scriptorium, and Viz Crucible—have been cleared and charted, confirming Atacyl died forty years ago.",
            related_factions=("faction.bm.greywood_court", "faction.bm.rangers", "faction.bm.temple_thor"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.helmet_unconfirmed_empty_plinth",
            source_anchor="0913 Castle Blackmarsh (RTF L226); legacy/PLAN.md L103",
            canonical_truth="true",
            summary="Atacyl's Viz Crucible holds only an empty velvet plinth beneath a shattered glass bell and failed notes, leaving the old tale of a mind-control helmet permanently unproved.",
            related_factions=("faction.bm.greywood_court", "faction.bm.viz_club"),
        ),
    )
}

BLACKMARSH_ALL_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    **BLACKMARSH_CORE_KNOWLEDGE,
    **BLACKMARSH_WESTERN_WILDS_KNOWLEDGE,
    **BLACKMARSH_SOUTHERN_FRONTIER_KNOWLEDGE,
    **BLACKMARSH_GREYWOODS_SHIRE_KNOWLEDGE,
    **BLACKMARSH_NORTHEAST_WILDS_KNOWLEDGE,
    **BLACKMARSH_CASTLE_INTRIGUE_KNOWLEDGE,
}

VASAN_WITNESS_REPORTS: dict[str, WitnessReportSpec] = {
    r.report_id: r
    for r in (
        WitnessReportSpec(
            report_id="report.bmv.egil_raid_thwarted",
            subject_id="fact.bm.1406.egil_dawn_raid",
            recipient_faction="faction.bm.vasans",
            stance="truthful",
            standing_deltas={"faction.bm.vasans": 15, "faction.bm.rangers": 5},
            requires_verified_or_witnessed=True,
            witness_actors=("actor.bmv.bjarni", "actor.bmv.tavis"),
        ),
        WitnessReportSpec(
            report_id="report.bmv.vasan_succession_taldane",
            subject_id="rumor.bm.08",
            recipient_faction="faction.bm.vasans",
            stance="truthful",
            standing_deltas={"faction.bm.vasans": 20},
            requires_verified_or_witnessed=True,
            witness_actors=("actor.bmv.bjarni", "actor.bmv.ragnar"),
        ),
        WitnessReportSpec(
            report_id="report.bmv.vasan_succession_rangers",
            subject_id="rumor.bm.08",
            recipient_faction="faction.bm.rangers",
            stance="truthful",
            standing_deltas={"faction.bm.rangers": 10, "faction.bm.vasans": 10},
            requires_verified_or_witnessed=True,
            witness_actors=("actor.bmv.bjarni",),
        ),
    )
}

RAVEN_WITNESS_REPORTS: dict[str, WitnessReportSpec] = {
    r.report_id: r
    for r in (
        WitnessReportSpec(
            report_id="report.bmr.hydra_plot_bedewald",
            subject_id="fact.bm.1905.hydra_plot_broken",
            recipient_faction="faction.bm.ostrobards",
            stance="truthful",
            standing_deltas={
                "faction.bm.ostrobards": 25,
                "faction.bm.rangers": 10,
                "faction.bm.raven": -15,
            },
            requires_verified_or_witnessed=True,
            witness_actors=("actor.bmr.bedewald",),
        ),
        WitnessReportSpec(
            report_id="report.bmr.raven_hq_broken",
            subject_id="fact.bm.1807.scytheback_cipher",
            recipient_faction="faction.bm.ostrobards",
            stance="truthful",
            standing_deltas={
                "faction.bm.ostrobards": 30,
                "faction.bm.greywood_court": 20,
                "faction.bm.rangers": 15,
                "faction.bm.raven": -30,
            },
            requires_verified_or_witnessed=True,
            witness_actors=("actor.bmr.bedewald", "actor.bmr.elana"),
        ),
    )
}

LEGACY_WITNESS_REPORTS: dict[str, WitnessReportSpec] = {
    r.report_id: r
    for r in (
        WitnessReportSpec(
            report_id="report.bml.rumor13_refuted_ilvaren",
            subject_id="rumor.bm.13",
            recipient_faction="faction.bm.greywood_court",
            stance="truthful",
            standing_deltas={"faction.bm.greywood_court": 10, "faction.bm.temple_thor": 5},
            requires_refuted=True,
            witness_actors=("actor.bmu.ilvaren", "actor.bm.mara"),
        ),
        WitnessReportSpec(
            report_id="report.bml.conclave_broken_rangers",
            subject_id="fact.bm.0918.darkheart_broken",
            recipient_faction="faction.bm.rangers",
            stance="truthful",
            standing_deltas={
                "faction.bm.rangers": 15,
                "faction.bm.temple_thor": 10,
                "faction.bm.greywood_court": 10,
            },
            requires_verified_or_witnessed=True,
            witness_actors=("actor.bm.mara", "actor.bmu.ilvaren"),
        ),
    )
}
