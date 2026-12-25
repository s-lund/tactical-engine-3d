# BM13 undercastle correction-and-retest procedure, revision 3

Authorized after the revision-2 result. This is a new five-run set, retaining the
same candidate v3 schema/validator/runtime, source-contract version2 and oracle.
Only authoring guidance and evaluator assumptions change. Both previous trials
and all earlier freezes remain unchanged. New evidence: `imports/undercastle-v3`.

## Generator packet

Supply exactly these eleven files in five fresh contexts:

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS_V2.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v3.schema.json`
5. `docs/adventure-candidates-v3.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventure-candidates/authoring-guide-v4.md`
9. `docs/adventure-candidates/authoring-guide-v5.md`
10. `docs/adventures/blackmarsh/opening-extension-surface.json`
11. This procedure.

The first three remain the exact declared content inputs in
`undercastle-v2-freeze.json`. Version2 source contracts override older context;
guides4/5 override superseded older guide patterns. The unchanged contract freeze
is `candidate-contract-v3-freeze.json`. This procedure's own freeze also covers
guide5 and every predeclared evaluator driver.

Generator instruction: Produce one complete `adventure-candidate` v3 YAML for
the undercastle district (package `blackmarsh_undercastle`, version2, campaign
`blackmarsh`) extending the pinned opening through the published surface only.
Use only the supplied eleven-file packet. Follow the complete v3 schema and all
applicable semantic authoring obligations in guides2–5. Declare exactly the three
content inputs in `sources`, using manifest original paths and LF digests. Every
identified entity needs source evidence. Preserve the version2 source contracts'
graph, entry, gates, quests, encounters, devices, optional loot, acquired portable
document, first-conversation greeting, services, rewards, messages and revisits.
Give each supported trap its own required nonempty adaptation declaration.
Report unrepresentable requirements separately; do not invent fields, prices,
statistics or player-facing prose.

No generator may read the oracle, implementation, tests, development fixture,
prior candidates/evaluations or parent history. Packet links are provenance, not
permission to follow them. No validator/evaluator feedback enters generation.
Each writes only raw candidate, report and optional serialization helper in its
own directory. Record actual exposed model/settings and reads; shared filesystem
scope is not OS isolation. A supplied Python executable path is runtime metadata,
not an additional adventure input.

## Evaluation and retention

Hash every raw candidate/report before validation; never repair or replace it.
Run unchanged v3 CLI with both original freezes and compose with the opening.
Map all 27 oracle cases, inventory, eight edges, fixed values and revision fields
to actual indexed paths. Review full guards/effects/scenes, not ID presence.

Run 50 route checks, eight supplemental checks and 14 revision checks per raw
candidate. Original trial drivers remain untouched. This cycle corrects only:
dark disarming must reject with unchanged state/RNG, without requiring the word
`light`; abandonment must preserve party resources/rewards, without dictating a
zero-valued event's ledger representation. Deface, wedge and needle are tested
separately. Existing real-versus-synthetic fight distinctions remain explicit.

Run 15 negative mutations per candidate: the previous nine plus missing/null/
empty adaptation for each of the two traps. A rejected mutation counts as
isolated only if its raw baseline is valid. Attempt and retain checks for invalid
baselines too; setup errors are not distinct gameplay failures.

Freeze all drivers before generation. Only a separate development fixture may be
used for preflight; it is never generator input or a fresh-import pass. Driver
action mapping uses reviewed label/location identity and native reward variants,
without injecting content, navigation or missing behavior.

Record and hash primary review before a fresh independent reviewer sees packet,
oracle and raw candidates/reports. Withhold primary findings and execution
results from that review. Preserve both reports and reconcile differences later.
**All five must pass** the declared bounded authoring/backend gate. No mixing
old/new passes, rerolling a failed candidate or silently changing assertions.

Normal UI journeys, literal single-click withdrawal, art, public-map masking,
player registration and broader source-conversion claims remain BM14/BM15 or
later work. Backend tests and an accepted bounded import are not those proofs.
Run root Verify, commit/push under the authorized workflow and report hosted
Verify for the exact commit. Further substantive corrections require a separately
versioned trial; these outputs and failures remain visible.
