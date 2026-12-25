# Strict adventure candidates, version 1

BM05a supplies a format for reviewable generated adventure data, its semantic
loader, exported JSON Schema and a validation CLI. It implements **no candidate
gameplay consumer**. `load_ir` explicitly refuses a versioned candidate; existing
Mill/Hollowbeck fixtures keep their current loader. No picker entry is added.

The schema is [v1.schema.json](adventure-candidates/v1.schema.json); executable
type definitions are [candidate.py](../engine-backend/adventure/candidate.py).
All models forbid extra fields and reject scalar coercion, including booleans
used as integer versions. Conditions and effects are discriminated by `op`;
resolution is discriminated by `kind`. Unknown operations cannot hide as notes.
Authoring evidence is typed metadata and is never interpreted as behavior.

## What is described

| Part | Contract |
| --- | --- |
| Envelope | `format: adventure-candidate`, `schema_version: 1`, `profile: authored-district-v1`; package/campaign IDs, reviewed catalog, pinned SRD path and exact source identities. Entry level 1–4 describes this profile's current scope, not the Blackmarsh campaign ceiling. |
| Evidence | Every identified entity declares source ID, anchor and extracted/authored/adapted provenance. Input paths are repository-relative evidence only; the loader never opens arbitrary source links. The CLI can require exact membership/digests from the frozen input manifest. Metadata cannot certify fidelity by itself. |
| World | Sites, locations, explicit bidirectional local/charter edges, integer round costs, known exterior/visit-revealed interior, declared ambient light and existing hub-rest policy. Maps are typed pending art requests, not certified/generated images. |
| Conditions | `always`, `all`, `any`, typed flags, quest states, bounded fact counts, item-source state, encounter state, carried light, persisted check attempt and cache revelation. No arbitrary expression strings, code, script hooks or runtime model calls. |
| Results | Typed flag writes, fact learning, quest transition, reward claim, reveal/take/consume a specific source instance, cache inspection, encounter start/resolution. Results are atomic. Conditions/messages never execute effects. |
| Checks | Selected living hero; supported ability/skill pairing and DC; one durable attempt per party. Success and failure are separate complete results. Check time is action time on either result. This profile has no retry revision. |
| Quests/rewards | Per-quest initial/terminal/success states; explicit transition preconditions; quest-owned payout variants. A payout must transition that quest to its variant's terminal status in the same result. A delivery reward also consumes its declared source. Separate quests never share a global completion flag. |
| Items/caches | One persistent weighted quest-bundle instance per source; reveal is not pickup. Hidden equipment caches are separate from required quest items. Known regional equipment IDs, one useful missing choice or none, once-only lit Perception attempt and frozen selection. |
| Encounters | Explicit confirmed start, engine-only combat-completion callback, persistent actor references, bounded clear grid, reviewed creature references, deployment exclusion and declared recoverable gear. Peace/combat resolution share one encounter-owned reward; callers cannot award it separately. |
| Text | All display copy is a reviewed catalog reference. Location variants use ordered first-match plus required fallback. Result messages use post-commit conditions. Scenes group paragraphs/options; backend action preconditions remain authoritative even if a scene hides an option. |

The full field set and enum values live in the exported schema, not this table.
No default stock grant, entry recovery, encounter respawn, deadline, free hex
movement, merchant, trap, arbitrary item power or magic utility is implied.
Unsupported requirements must be reported and the schema deliberately extended;
they cannot be entered as inert extra fields and called implemented.

## Intended execution semantics for BM05b

This section fixes interpretation of the authored data; no interpreter is
implemented in BM05a. The opening's accepted behavior remains in its frozen
[contracts](adventures/blackmarsh/CONTRACTS.md).

1. Player actions require exploration, current location, eligible living party,
   their condition, any confirmation, and unused action/check identity. A scene
   only presents choices; it does not bypass these checks. Reread/revisit uses
   a separate no-effect presentation path, not replaying a paid/timed action.
2. Validate the entire result against the same pre-action snapshot: quest
   `from_states`, reward unclaimed, source available for pickup or carried for
   consumption, unresolved encounter, capacity and sufficient light/fuel.
   Reject/cancel/stale requests change no state, time, RNG or messages.
3. Commit selected check attempt, time, effects, source ownership and reward
   identity together, then select result messages against committed state. A
   check's success/failure is selected by the existing skill resolver, never by
   a message or generation model. Plain action `once` uses its stable action ID;
   skill-check attempts are once-only independently of that flag.
4. Learning a fact is idempotent. Quest terminal states cannot transition again.
   Reward events are once per campaign instance; variants are alternatives of
   the same event. Use portable gp and the existing party-XP splitter/remainder.
   Neither rewards nor party resources are cloned into site snapshots.
5. Item-source states are hidden, available, carried or consumed. Reveal may
   only make hidden stock available, never recreate carried/consumed stock.
   Pickup uses the one source instance; overflow leaves it available. Transfers
   preserve identity. Leaving it returns it to its source under the existing
   source-local collection/leave flow; it does not create a new instance.
6. Cache inspection is visual and requires carried light for its whole timed
   action. Its persisted attempt covers each eligible living member at that
   first inspection, even if all fail. Subsequent inspections, roster changes
   and new light cannot reroll it. Cache loot remains a normal optional source.
7. Starting combat grants no rewards. It records a consistent precombat
   campaign/party checkpoint and uses existing deployment. Only the engine can
   invoke the matching combat-resolved action. `resolve_encounter` atomically
   records peaceful/combat state and claims the encounter's reward; peace keeps
   actors and gear alive. Combat aftermath uses actual actor outcomes. Do not
   add creature base XP on top of the declared resolution event.
8. Routes preserve one campaign clock and portable party. Departure costs no
   resources beyond declared time; active fuel elapses normally. Existing hub
   rests/ignition and owned equipment controls retain their existing rules.
   Recovery is explicit restoration of the whole matching checkpoint, not
   narrative rescue, resurrection or a free rest.

## Validation and its limits

The semantic loader rejects duplicate/missing IDs, unknown quest statuses,
terminal reopening, inconsistent payout/delivery transactions, duplicate writes,
invalid equipment, mismatched dialogue speakers/text kinds, unreviewed catalog
assets, directly contradictory conjunctions, bad scene/route ownership, false creature aliases, premature encounter
resolution, bad deployment positions and light-free visual discovery.

It also runs a **conservative prerequisite relaxation**. Beginning at the entry,
it accumulates potentially reachable locations, flag values, statuses, facts,
item-source states and encounter outcomes. Missing producers and simple circular
locks that still prevent a declared required success are errors. This prevents
claiming a chest's only key is reachable when it is locked behind that chest.

The relaxation combines mutually exclusive branches and ignores resource
exhaustion, count upper bounds and consumed-item exclusivity. It assumes checks,
combat and external carried light can succeed. Passing it is **not** full
solvability, balance, failure-route or persistence proof. It can accept two quests
whose success routes separately require consuming the same unique item; focused
tests preserve this limit so the filter is not mistaken for an exhaustive solver.
BM04 still compares every candidate against independent expectations; BM05b
and BM08 still require real state-transition and player-journey evidence.

The loader validates approved text but does not render it. Pending maps/portraits
are requests only. Source annotations, package title and candidate agreement
are not proof that an import preserved the source. A valid candidate never
appears in the picker simply because its YAML loaded successfully.

## Creature provenance

The reviewed `bandit_shortsword_v1` reference uses the existing
`bandit_short_sword` sheet: it substitutes a Shortsword for the PDF Bandit's
Scimitar and omits the Light Crossbow/ranged attack. Recoverable gear must match
the variant's leather armor and shortsword. The candidate cannot override its
stats or smuggle in undeclared powers. `kind: srd, srd_ref: Bandit` still fails
the exact resolver; the variant does not create that alias.

Rules read: Monsters → Bandits → Bandit (PDF page 258), Equipment → Weapons;
existing ability/skill and deployment consumers reused without rule changes.
Canonical source: `rules/SRD_CC_v5.2.pdf`. The validation registry is in
[candidate_validation.py](../engine-backend/adventure/candidate_validation.py).

## Commands and integration

Run using the project's locked uv environment from repository root:

```text
uv run --project engine-backend --locked python scripts/adventure_candidates.py schema --check
uv run --project engine-backend --locked python scripts/adventure_candidates.py validate path/to/candidate.yaml --input-freeze docs/adventures/blackmarsh/opening-freeze.json --contract-freeze docs/adventures/blackmarsh/candidate-contract-freeze.json
uv run --project engine-backend --locked python scripts/adventure_candidates.py check-freeze docs/adventures/blackmarsh/candidate-contract-freeze.json
```

`schema --write` explicitly regenerates the export after a deliberate schema
change. Root Verify checks export freshness and all retained authoring freeze
manifests. Hashes use UTF-8 text with LF normalization. The CLI returns nonzero
and reports paths for rejection. A success says `valid_authoring_candidate`,
`runtime_enabled: false`, and discloses the prerequisite-check limit.

Tests use hand-authored synthetic probes with ephemeral text catalogs. They are
not Blackmarsh import runs or a source-matched golden. Generation/evaluation
instructions are [the BM04 procedure](adventures/blackmarsh/IMPORT_PROCEDURE.md).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
