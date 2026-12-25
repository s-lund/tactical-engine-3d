# BM21 level-two import procedure, revision 2

Authorized by the user on 1 October 2026. The first revision's procedure,
packet, drivers and evidence stay unchanged and retained in
`imports/undercastle-l2`. This revision runs one new fresh-context candidate
(BM16 decision 3) in `imports/undercastle-l2-v2`. Its generator receives no
output, validation result or review from the first revision.

Only two packet files change. **Authoring guide revision 6** states in words
every semantic rule the v2 to v5 validators and composition enforce, written
from the validator code, including that prose about what a map shows is
presentation and that interior rooms are discovered on visit. This procedure
replaces the first. The content inputs, oracle, candidate contract v5, the
`@3` extension surface and every check driver are unchanged; the check drivers
are byte-identical copies.

## Generator packet

Supply exactly these sixteen files in one fresh context:

1. `docs/adventures/blackmarsh/UNDERCASTLE_L2.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_L2_CONTRACTS.md`
3. `content/text/blackmarsh_undercastle_l2.yaml`
4. `docs/adventure-candidates/v5.schema.json`
5. `docs/adventure-candidates-v2.md`
6. `docs/adventure-candidates-v3.md`
7. `docs/adventure-candidates-v4.md`
8. `docs/adventure-candidates-v5.md`
9. `docs/adventure-candidates/authoring-guide-v2.md`
10. `docs/adventure-candidates/authoring-guide-v3.md`
11. `docs/adventure-candidates/authoring-guide-v4.md`
12. `docs/adventure-candidates/authoring-guide-v5.md`
13. `docs/adventure-candidates/authoring-guide-v6.md`
14. `docs/adventures/blackmarsh/opening-extension-surface.json`
15. `docs/adventures/blackmarsh/undercastle-extension-surface.json`
16. This procedure.

The first three are the exact content inputs in `undercastle-l2-freeze.json`.
The contract freeze is `candidate-contract-v5-freeze.json`. Format documents v2
to v5 describe one chain: each later version extends the earlier one and wins
where they differ. The guides still explain unchanged slots, text kinds,
ownership and patterns; guide 6 lists every rule validation enforces and wins
where an older guide is less precise. Where a guide or a format document names the opening's
surface, read it as "the dependency's surface": this package extends
`blackmarsh_undercastle@3`, whose importable IDs are in the undercastle surface.
Guide 5's statue and needle examples are level-one history; the Poisoned Darts
follow the v5 format document and the level-two contracts. Where the level-two
contracts refer to level one's contract wording, that document is not an input:
apply the level-two text and report any gap.

Generator instruction: Produce one complete `adventure-candidate` v5 YAML for
the second level of the undercastle (package `blackmarsh_undercastle_l2`,
version 1, campaign `blackmarsh`, `schema_version: 5`, profile
`authored-district-v5`) extending `blackmarsh_undercastle@3` through its
published surface only. Use only the supplied sixteen-file packet. Follow the
complete v5 schema and all applicable semantic obligations in the format
documents and guides. Declare exactly the three content inputs in `sources`,
using manifest original paths and LF digests. Every identified entity needs
source evidence. Preserve the contracts' identities, graph, admission, quests,
facts, observations, encounters and positions, exact creatures, the dart
passage and its both-side access, containers, documents and their requests,
the conditional rest, the imported chapel description, the castellan's one-time
challenge, rewards, messages and revisits. Give the trap its own nonempty
adaptation declaration. Report unrepresentable requirements separately; do not
invent fields, prices, statistics or player-facing prose.

The generator may not read the oracle, implementation, tests, the development
fixture, prior candidates or evaluations, the campaign plan or parent history.
Packet links are provenance, not permission to follow them. No validator or
evaluator feedback enters generation. It writes only its raw candidate, its
report and an optional serialization helper in its own directory, and records
its actual model/settings and reads. A shared filesystem is not OS isolation.

## Evaluation and retention

Hash the raw candidate and report before validation; never repair or replace
them. Run the unchanged v5 CLI with both freezes; it composes the candidate
after the pinned opening and the registered `@3`. Map every oracle inventory
member, the seven edges, the machine-comparable fixed values and all 33 cases
to indexed paths (`map_evaluation.py`), then review complete guards, effects,
scenes and messages by hand; an ID or string match is not proof.

Behaviour checks, all frozen and preflighted before generation:

- `routes.py`: 45 route checks, each naming its oracle case.
- `fights.py`: 6 checks: a real seeded ring fight with persistent drains, Short
  Rest, healing cap and Long Rest; store resume and a true subprocess restart;
  a real castellan defeat conceded exactly; a defeat restoring an earlier drain;
  refusal to join a campaign on `@2`; the API resume that upgrades to `@3`, then
  joins the import, with a manual save keeping three pins.
- `negative_probes.py`: 20 mutations that validation or composition must refuse.

Policies fixed before any output is read:

- The raw candidate runs with empty integration bindings. Journal visibility and
  objectives are BM22 bindings, so checks assert quest status, not the journal.
- Player intents resolve by reviewed label at the current location. Two offered
  actions with one label is a failure. A label that is not offered falls back to
  the candidate's own declared actions with that label, so a rejection check
  really attempts them. Level-one steps use registered `@3` IDs.
- `win` is a labelled synthetic settlement; so are the labelled state edits
  (a full level-one status, a dead hero, an earlier drain, entry XP). Real fights
  scan a predeclared seed list for the first fight with the property under test.
- A negative probe whose anchor the candidate lacks is retained as not applicable;
  the missing anchor is a review finding. A rejection is isolated only when the
  raw baseline is valid.
- A check that cannot run because the raw output lacks something is a failure of
  that output, not an evaluator setup error.

The development fixture is used only for preflight before the seal. It is never
generator input and never a fresh-import pass.

## Review and gate

Record and hash the primary review (`evaluation.json`) before a fresh independent
reviewer sees only the packet, the oracle and the raw candidate and report.
Withhold primary findings and execution results from that review. Keep both
reports and reconcile differences afterwards.

The gate passes when the raw candidate passes CLI validation and composition,
every route and fight check, every negative probe as an isolated rejection, the
primary review, and the independent review raises no unreconciled material
source violation. On any failure, retain the output and evidence unrepaired,
record the cause and stop: a revision needs a separately versioned procedure and
the user's decision (1 October 2026). No reroll, no silent change of assertions.

Presentation, bindings, art, registration and player journeys remain BM22 and
BM23. A passing backend import is not those proofs. Run root Verify, commit and
push under the authorized workflow, and report hosted Verify for the exact commit.

Rules: `rules/SRD_CC_v5.2.pdf`. Rules attribution: [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
