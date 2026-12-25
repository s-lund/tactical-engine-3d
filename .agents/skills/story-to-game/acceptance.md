# Adventure acceptance and evidence

Define checks for the adventure's declared scope in its integration plan. Read
current `docs/equipment-rewards.md`, relevant W7/F2–F4 contracts and the affected
runtime tests. Use `docs/f5-journeys.md` and `docs/r3-acceptance.md` as evidence
methodology, not as certification of a new adventure or every possible roster.

## Distinct claims

- **Import fidelity:** source anchors, independent expected structure, omissions,
  adaptations and five retained source-only runs under `parser.md`. A working
  hand-authored fixture does not prove source-only ingestion.
- **Executable package:** structure, references, pinned `srd_ref`, reward validation
  and actual consumers. Unknown executable operations must fail visibly; permissive
  schema loading or stored metadata is insufficient. Identify validation gaps
  under W1/W2 rather than claiming the current validator catches all semantics.
- **Solvability:** prove prerequisite/effect chains through keys, consumed items,
  clue thresholds, currency costs, quests and outcomes. Graph reachability alone
  misses circular gates and one-shot locks. Valid authored failure endings are
  allowed; unintended dead ends on required success routes are defects.
- **Feature correctness:** targeted deterministic backend/API cases for mechanics,
  invalid/stale inputs, cancellation, retries, once-only rewards and persistence.
  Diagnostic seeds or grants prove only the named feature.
- **Playable journey:** normal creator/saved-party → picker → exploration →
  deployment/Initiative → combat → aftermath → earned progression → ending, with
  real resource spending, available rests and recovery. One arena smoke is insufficient.

## Campaign districts need a player gate

In Blackmarsh, backend route tests passed for all five imports. They still
missed player projection errors, stale responses, action placement, the combat
log and a menu refresh race. A new or extended campaign district is therefore
accepted only after:

- normal-UI journeys through its actual controls;
- a true backend restart;
- manual save/load where the campaign offers it;
- inspection at PC screen sizes.

This includes entry from an existing expedition, not only from a fresh party.
See `learnings/2026-09-26-blackmarsh-player-integration.md`.

A registered import also needs reviewed player bindings beside it (quest
visibility until offered, objectives), and engine outcomes without reviewed
messages (trap damage, an empty useful choice) need a state-only interface line.
BM15 found nine such presentation defects only in play; see
`learnings/2026-09-28-bm15-player-integration.md`.

## Required scope of route evidence

Cover the declared success route, material alternatives and source-required failure
endings. Record intended roster/build/entry-level coverage rather than borrowing the
demo party; use representative caster, melee, ranged and mixed parties for reward
fit and supported sizes 1–4 when claiming that breadth. Exercise level-dependent
tools/features at the level actually earned. Assess difficulty, rest/consumable
pressure, money uses and deadlines before proposing balance/reward changes.

For loot, derive expected salvage independently from defeated actors' recoverable
gear before arena cleanup. Living/fleeing/surrendering actors retain gear; verify
exact source/quantities, optional collection, carrier capacity/overflow, transfers,
equip/preset switching, useful cache choice or no useful choice, and once-only
collection. Check item power acquisition, eligible bearer, targeting cancellation,
charges/destruction/reacquisition only where the authored item uses them. Include
quiet/key/tool and noisy/trap/failure routes and previewed consequences.

Compare durable state across UI save/reload and a real isolated backend restart:
HP, conditions, slots/uses/points, Hit Dice, charges/fuel, ownership/equipment,
currency, XP/advancement choices, flags, quests, clock and outcomes as applicable.
When integrating portable-party continuity, include departure and next-adventure
entry with spent resources, plus both supported orders. Preserve no-return rules;
do not invent travel or allow a closed adventure to reopen merely for testing.
Test old saves when changing package identities/schema. A shared campaign additionally
needs evidence for the newly implemented shared identities and consequences.

## Evidence discipline

Use ordinary UI actions; forced/JavaScript click fallbacks, direct enemy removal,
forced victories or XP/resource grants cannot certify a journey. Seeded tests remain
useful separately. Read-only state exports may substantiate comparisons. Alternative
endings may branch from earned checkpoints: record provenance, actual resources,
and outcome; an edited save is a fixture. Record recovery limitations honestly,
including whether restoration needs a restart instead of an in-combat Load.

Run targeted checks during development, then root `scripts/verify.py` and relevant
isolated browser checks for implementation. Follow `visualizer-playwright` for
screenshots and personally inspect PNGs of affected picker/HUD/scenes, sprites,
portraits and yaws. Preserve affected Mill/Hollowbeck routes. Distinguish local
results, inspected visual evidence, full journeys and hosted Verify for the exact
pushed commit. Do not push solely because the plan contains a hosted-CI row.

Keep the plan's evidence paths/revision, pending checks, defects and limitations
current. Documentation-only skill changes need diff/link/skill validation, not a
new game playthrough. Existing accepted limitations remain visible; required
unsupported source behavior prevents claiming that route playable until resolved.
