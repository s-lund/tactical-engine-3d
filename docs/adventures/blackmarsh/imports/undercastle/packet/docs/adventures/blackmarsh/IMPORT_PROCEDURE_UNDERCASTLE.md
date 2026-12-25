# BM13 generation/evaluation procedure: undercastle, candidate v2

Frozen at the end of BM12 (27 September 2026) for **five independent imports**
of the frozen BM10 undercastle inputs, as chosen by the user. It revises the
[BM04 procedure](IMPORT_PROCEDURE_V2.md) for candidate version 2. The BM10
content freeze and its withheld oracle are unchanged. The procedure freeze
lives under `imports/undercastle/`; execution status is recorded outside this
immutable procedure.

## Generator packet

Supply exactly these nine files in five fresh contexts:

1. `docs/adventures/blackmarsh/UNDERCASTLE.md`
2. `docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md`
3. `content/text/blackmarsh_undercastle.yaml`
4. `docs/adventure-candidates/v2.schema.json`
5. `docs/adventure-candidates-v2.md`
6. `docs/adventure-candidates/authoring-guide-v2.md`
7. `docs/adventure-candidates/authoring-guide-v3.md`
8. `docs/adventures/blackmarsh/opening-extension-surface.json`
9. This procedure.

The first three must match `undercastle-freeze.json`. Files 4–8 and the engine
files named in `candidate-contract-v2-freeze.json` must match that freeze.

Generator instruction: Produce one complete `adventure-candidate` v2 YAML for
the undercastle district (package `blackmarsh_undercastle`, version 1, campaign
`blackmarsh`) that extends the pinned opening only through the published
extension surface. Use only the supplied packet. Follow the schema, the
revision-2 guide and the revision-3 additions: slot kinds, reference domains,
ownership, engine-owned values and callback ownership. Declare the three content
inputs in `sources`; every identified entity needs evidence. Preserve the
contracts' graph, gates, quests and facts, encounters and outcomes, traps and
strongbox, shop and temple service, rests, rewards, messages and revisit
behavior. Report requirements that cannot be represented separately; do not
invent fields, prices, stats or display prose.

No generator may read the withheld oracle (`undercastle-expectations.json`),
the implementation, tests, the development fixture
(`engine-backend/adventure/fixtures/development/`), prior candidates,
evaluations or the parent conversation. Packet links are provenance, not
permission to follow them. No validator feedback or evaluator correction may be
fed into a retained generation. Each writes only its own candidate and report.
Record the actual model/settings and fresh-context isolation.

## Retention and independent evaluation

Retain prompts, packet hashes, launch metadata, raw output and generation report
before evaluation. Hash raw candidates and never repair them in place. Record
`scripts/adventure_candidates_v2.py validate` output (with `--input-freeze` and
`--contract-freeze`) and composition with the registered opening. The evaluator
alone reads the 27-case oracle and maps every case, inventory item, edge and
fixed value to exact candidate paths, then runs seeded backend routes for all
five candidates: the BM12 route checks, driven through each candidate's own IDs.

Review source fidelity independently of CLI validity: the recommendation gate
and refusal, level-1 warning, partial/abandon exclusivity, papers independence,
charting light and fight rules, departure versus combat, trap discovery tiers
and both disarms, needle-first picking, noise preview and the fight in the
study, shop prices and exclusions, and Accept defeat. Separate authored policy
from unimplemented presentation (BM14) and player journeys (BM15).

All five must pass. Preserve every failure; another substantive procedure or
schema revision requires another independent set. Never combine passing runs
from different procedures. Acceptance covers this reviewed adaptation only.
