# BM28-D Fear consumer preparation

Preparation owner: Codex worker `fear_consumer_preparation`. Independent reviewer
and integration owner: Codex Root. Root retains every shared hook, registry,
frontend, browser and service. This deliverable is an explicit server mixin with
real engine consumers and retained integration patches; it does not install the
spell in production or certify visual or earned-player acceptance.

Publication base: `d3738a71e6ebe6d0e835a5a5ebc53eb256f3995f`,
[Verify passed](https://github.com/s-lund/tactical-engine/actions/runs/37135609895).
Branch: `codex/blackmarsh-fear-consumer-preparation`.
The four [BM24 decisions](BM24_RECONCILIATION.md) remain unchanged.
Contracts: reviewed [G0 mechanics](C5_L5_CONTRACTS.md) and
[G0 interfaces](C5_L5_INTERFACES.md), especially the Fear source/holding/turn rows.

## Source and reviewed adaptations

Read the actual pinned `rules/SRD_CC_v5.2.pdf`: Fear p130; Combining Spell Effects
p106; Concentration p178; Dash p180; Frightened p182. Fear uses one caster-owned
Concentration clock, Wisdom saves, every creature intersecting its 30-foot Cone,
held-item drops on failed saves, compelled Dash and movement, and an end-turn
repeat save when the caster is out of line of sight. Condition immunity does not
prevent the separate held-item drop. Incapacitation does not cancel a permitted
Wisdom save. Damage does not invoke Turn Undead's separate cleanup rule.

During this assignment the user expressly chose the least dangerous legal escape
route when every away route risks Opportunity Attacks or authored hazards,
preferring a hazard-free route. Root reviewed the deterministic adaptation:
fewest distinct observed live risk events, then greatest full-footprint distance,
then real movement cost, destination coordinates and path order. Equal-cost
labels retain the deterministic first discovered path. Legal risky routes are
not treated as nowhere; unknown traps are not an omniscient routing input.
Only actual observed hostile reactions and visible live Web first-entry saves
currently contribute danger events. Unavailable reactions and immune/already
triggered Web saves contribute none. Unsupported footprints and void remain
illegal; difficult ground and declared measured links are not blanket exclusions.

Fear has no higher-rank strengthening. Root reviewed p106's application: select
the latest live Fear provider independently of paid rank, retain older independent
rows for cleanup and resumption, and use the same selection for condition
projection and compelled movement. Turn Undead remains a distinct provider.
Root also approved reusing the existing grounded botanical full-footprint/support
height distance for closer restrictions and farthest-route ranking. Ordinary
grid behavior stays unchanged; this does not create a flight graph.

## Actual consumers

[game_c5_fear.py](../../../engine-backend/game_c5_fear.py) supplies the exact
ability definition without registering or granting it; strict existing-row
`FearSource` validation; actual personal active equipment validation/drop;
source selection; a finite grounded route search; ordinary paid movement through
the actual OA/Web/discovery/playback hooks; once-per-boundary compelled turn
continuation and repeat saves; and explicit equipment reconciliation callbacks.

Pre-roll validation rejects malformed choices, a wholly unaffected Cone and
missing/duplicate/already-dropped personal holdings before resources, RNG or old
Concentration change. Confirmation re-evaluates actual occupants; allies and
living downed creatures cannot be silently excluded. Paid casting, common saves,
Metamagic and Concentration use existing server primitives. Compulsion uses
ordinary movement and its real Action cost, not Push's physical forced-movement
exemption. Queued paths are noncancellable, source-checked and revalidated after
interruptions. Discovery stops can resume without granting a second Dash.

Drops clear only represented active hand slots and immediately reproject weapons,
shield AC and carried light. Personal carried quantity is retained once, and typed
obligations preserve original ownership and drop tile. Inventory stash, inactive
presets and merely carried focus props are not invented holdings. Arena-local
equipment changes need reconciliation before campaign refresh and aftermath;
expiry, rest and durable conversion never retrieve an item automatically.

## Verification and retained integration packet

[Focused tests](../../../engine-backend/tests/test_bm28_fear_consumers.py):
**50 passed** (`focused-attempt4.log`, 1.12s). These expose the explicit preparation
mixin and register only its reviewed definition in the test scope; production
admission is not claimed. The tests exercise actual casting/spending, strict rows,
Concentration replacement/cleanup, provider resumption, owned held quantities,
shield/light projection, route costs/full footprints, actual OA/Web events,
resource/RNG refusals, repeated boundaries, queue occupancy, source loss, rest,
and real SavedParty disk persistence read by a fresh interpreter.

Ignored packet: `tmp/fear-consumer-v1/` in the assigned checkout. All first attempts
and logs are retained. Initial focused failures were invalid fixture kind/build
and clear-path assertions. Initial API failures were an external-test import path,
incorrect state-field assertions and a round-zero fixture; corrections retained
the intended mechanical assertions.

`review-snapshot-v3` installs proposed hooks against the publication base only in
that ignored directory: **63 passed** (50 owned tests plus 13 ordinary API/shared
source/movement checks). `review-snapshot-v4` uses Root's exact-green integrated
grounded-navigation/caster revision
`fa9c6a905917702c514bb55c4be15bb48f7e1f29`
([Verify](https://github.com/s-lund/tactical-engine/actions/runs/37142877249)).
It adds proposed Fear hooks without changing any tracked shared file:
**78 passed** (`snapshot-v4-focused-api-attempt2.log`, 10.22s: 50 owned tests,
16 staged API/boundary checks, 12 existing measured-navigation consumer checks).
The staged suite uses the real FastAPI action dispatcher, session middleware,
revision/incarnation/request acknowledgements and actual GameSession MRO. It
checks ordinary paid casting/free preview, six refusals, duplicate settlement,
automatic enemy Dash/run and next round, actual held record drop, repeat save,
strict Unit loading, closer-move refusal even without LOS, latest-provider attack
and skill consumers, gallery-link playback cost, Huge-reach OA danger, and actual
district refresh/aftermath retention. Synthetic fixtures are labelled and are
not the retained earned BM23 party.

`shared-hooks-v4.patch` contains twelve shared-file proposals; its manifest records
the exact review base and before/after SHA256 for each file. Patch SHA256:
`60fb880a92057d6f6233dc57b5cd3ce29e0832569797b3e5f2e70f0aa77d472f`.
Manifest SHA256:
`3965cb5b82fa1577f790fd52da13e4b1962e6e119167bf74c9c69feb1f7bfdf2`.
This local ignored packet is a coordinator handoff, not a tracked shared edit.

Root `scripts/verify.py` **passed** (`root-verify-attempt1.log`): 2,835 backend tests
passed, three existing skips, 906 image decodes, reviewed text, schemas, imports,
coverage/frozen packets, manifest/mapping checks, TypeScript, zero-warning lint and
frontend assertions. Pinned `npm ci` passed. No local browser was operated: Root
owns visualizer checks, and production spell admission is still absent here.
Five documentation links and whitespace checks passed. The exact final commit
and hosted Verify result will be returned in the worker handoff after its run
concludes. No earlier green run certifies this new deliverable.

## Remaining integration and acceptance

Root must review/install catalogue and dispatch/MRO hooks, source parser and
same-spell projection, start/end/queue continuation, ordinary/feature/replayed
closer restrictions and backend reachability, arena resets, Distant Self-range
refusal and campaign equipment reconciliation. The v4 packet targets fa9c6a9;
it must be reviewed against any newer integration revision rather than applied
blindly. Final combined checks and exact integration-commit CI remain required.

Airborne Fear deliberately refuses until Root supplies the actual measured flight
graph. Gallery sight/clear-path height consumers are separately owned; the current
LOS predicate preserves the accepted visibility/Sneak behavior. Concealment is
not treated as a wall for Fear's out-of-LOS repeat-save rule. Pickup/don, weapon-set
availability against dropped quantities, floor light presentation/fuel, represented
focus holdings and managed NPC personal ownership still require reviewed real
consumers. Source loss releases actual remaining resources; an affected AI's
remaining-turn replanning must be handled by shared integration. Diagnostic
side-turn fixtures do not certify the normal individual Initiative consumer.

Root alone performs icon/binding/HUD changes and personally inspected visual
checks. Required normal UI spell use, true campaign restart/manual load, earned
level-five continuation and final BM32/BM33 acceptance remain open. This preparation
does not close those gates or register a candidate.

New Python descriptions/errors were written and separately edited by this worker
using the repository writing guide. Root completed separate source/runtime and
editorial review of the owned module, v4 packet and new explanations/labels/log
copy before publication, accepting the preparation with the listed integration
needs. No independent writing model, new text catalogue, new art or screenshot
is claimed.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
