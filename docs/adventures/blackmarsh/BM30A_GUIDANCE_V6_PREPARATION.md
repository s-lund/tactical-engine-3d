# BM30a guidance revision 6 preparation

This record prepares an additive generic [Candidate8 strict wire guide](../../adventure-candidates/authoring-guide-candidate-v8-botanical-v6.md)
for a later source-only generation release. The guide describes representation
and public semantic constraints; frozen botanical manuscripts, contracts and text
remain the source authority. No source-specific selectors, expected results,
candidate fields, repaired YAML or new source semantics are supplied here.

## Scope, checkout and authorship

- Assigned base: `f8b56f407d45d430270c3a174cbee03ce51996e1`.
- Assigned branch: `codex/blackmarsh-botanical-guidance-v6`.
- Assigned checkout: `tmp/blackmarsh-parallel/botanical-guidance-v6`.
- Writer: delegated Codex agent `botanical_guidance_v6`; no different model
  identity was exposed to this worker.
- Editorial/field review: a separate pass by the same worker. This is not
  described as independent review. Root is the independent integration reviewer;
  final-byte approval is required before the worker commits or pushes.
- Tracked write ownership: this record, the linked guide, its
  [prompt record](../../../prompts/2026-10-06-blackmarsh-botanical-guidance-v6.md)
  and [learning record](../../../learnings/2026-10-06-blackmarsh-botanical-guidance-v6.md).
  All earlier guides, packet bytes, source catalogs, schemas, validators and
  freezes remain unchanged.

The task explicitly authorizes commits and a push after Root's review, and
waives/disables Actions. It grants no backend-test lease or frontend/browser
ownership. No candidate generation, repair, backend imports/tests, server,
browser, root Verify, hosted Actions or PR creation belongs to this work.

## Public inputs actually inspected

Workflow instructions were read first: AGENTS.md, the root PLAN workflow/current
snapshot, and applicable story/text workflow rules and skill scope. The story
and text skills were inspected for applicability; this internal guide authors
neither a playable adventure nor player-facing catalog prose. Their gameplay,
golden-ingest and visual workflows were not executed. The task's read boundary
supersedes any broader workflow suggestion to consult prior results or goldens.

The permitted packet is
`docs/adventures/blackmarsh/imports/botanical-v5/packet`, plus its public
`generation-inputs.json`. The prior procedure-v5 guide and inherited generic
guides used below were read only from that packet. Actual public model/schema
and semantic-validator declarations were inspected as text; no backend module
was imported. Inspection of a path does not imply that every line or every
source fact in that file was read. Some model/validator reads were targeted
ranges or declarations needed for the exact wire contract.

No candidate, trial output, report, result, evaluation/source-review document,
private helper, expectation file, oracle, transcript or other worker artifact
was inspected. In particular no `botanical-expectations*.json` was opened.
The packet's separately present coordinator metadata was not opened. The
public generation-input inventory necessarily exposes source IDs/pins and its
coordinator metadata, as authorized; it was not used as outcome guidance.

The table pins exact inspected files. `sha256_lf` means UTF-8 text with CRLF
normalized to LF, without trimming, BOM removal or trailing-newline rewriting.
`sha256_raw` hashes the actual working-tree bytes. The local and packet v8
schema text matched exactly after LF normalization. The binary PDF was not
opened or parsed; this guide introduces no new rule implementation and copies
the required attribution from the public guide.

<!-- inspected-inputs-start -->
| Inspected public path | SHA-256 LF | SHA-256 raw |
| --- | --- | --- |
| `AGENTS.md` | `ac92fb71800c59ff2d8cff8e9726f7a3dff1e5980fa15139b0d8bff1942b4851` | `5baf392d9f43d99fbff111ad23f0f3d350f787e10902a55feaffcd6f0512f262` |
| `PLAN.md` | `82f71959025f90f7d6b69ae7f1786000b8501e5b157effd22522fa78bec0c159` | `f8b297ad61a29bac985b2b74e8f66ee4f561c9b96bd077b0ad60f020ccaec190` |
| `.agents/rules/story-to-game.md` | `afac06403c8cd485a13ae2f95c903b45af42d37d6fa85eaf476daac091e5f604` | `e5f8baaf68a6f0ea8a5b8f6b26a47e556477c3e133ebb5eca0d43366fd53cbf8` |
| `.agents/skills/story-to-game/SKILL.md` | `1a09a84a0289beec107b1e517373222cdd3ed3476cf16d270e3d46eab48355b3` | `ba96d990a87eeecf512dafe0ed49aab3b18d8bd6dfbaa65fb3d93839942ff899` |
| `.agents/rules/text-authoring.md` | `3ba62eb538e5cf78b1aab5567d26c7e87573735de0edf29062c6124ddb1ad028` | `80ee90d3d4e0ce53897f59a50259257a85a8d095a93221ab56a5023fd2aec8ef` |
| `.agents/skills/text-authoring/SKILL.md` | `af1c259dd687b6f68d87fc2d1e973f30cc394a06e4a45ffc74ea01bc253d69d3` | `ef3c37f2ad663cd71267504754ecb5c8105159ec829eb7f2a51f8051ee085f41` |
| `docs/adventures/blackmarsh/imports/botanical-v5/generation-inputs.json` | `90a0cbaf200fa474533e7e5115ce496fd95d646e8967a7f9596c023812ee2414` | `4185bc8ea9870fa6a4928ff55d2535788ebb4dca65d955573755f3c2440bdf68` |
| `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v5.md` | `3aa36cc2eafab741f7e3177e9bc9cf6cb49a39b6e62996001ffdfed598a6207f` | `4a29345dc80d241eafb70d38ce2cef9e04031be4a8e5165e87543ee717f6339b` |
| `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-candidate-v8.md` | `5292a53e92661afae4f07a6e10822ee29a790420483003d5db53720ec5a0105d` | `6f7bea8a57b787379019fe6743c87106875f0539da815dd3122028b8a2c3f055` |
| `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/v8.schema.json` | `5bc703397123b58923b12eedaeaaad5dcb936cc8a5718bc3ea797533e04041ac` | `c8fd7430a96456ac60739d34ff58d79b49aa4fa3359fd6821c62fc8c80ed87b1` |
| `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-v6.md` | `aba074aabc0116480de417f55ea76648259c7a33ee728e75b2d06d672b41735b` | `24d9a4996f5b70460391ab70e75c81564ba2d6abaabaea434670030a88f57564` |
| `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates-v7-bm30a.md` | `adab8efffc68839676bbd8c8ee5e0d911d173905b093d808eee6e7bdfabf6df5` | `3d4d17f3ddd90790d7a8ff872f99f200091a08717f214ce57306ccaf9e44eccc` |
| `docs/adventure-candidates/v8.schema.json` | `5bc703397123b58923b12eedaeaaad5dcb936cc8a5718bc3ea797533e04041ac` | `c8fd7430a96456ac60739d34ff58d79b49aa4fa3359fd6821c62fc8c80ed87b1` |
| `engine-backend/adventure/candidate.py` | `0a669b95c0b5c43859a0b515cd88289a32e4b93d3818e97b1554f7ca26b88caa` | `6e4b80f22e699c2a9628a1d6a984f4a4a1577c97ac318161ac63adc9e0be6dfd` |
| `engine-backend/adventure/candidate_v2.py` | `d4c80bfd47807ce499ccf5cef7502af8b66b4edaa81bc8b6f05c86439c186ec0` | `725b888a39132068cd7f5005e6e9189107de43e77641f4a45f3c8bbd164e42f3` |
| `engine-backend/adventure/candidate_v3.py` | `43142a609db40a8af8536ff5ff57883ec2ffa5c37abc1c26412a0575719c3376` | `7599f6ba07c02235cbc7acec8ecfb9b61ee32ef5809f771c74acdb0cf93c4580` |
| `engine-backend/adventure/candidate_v4.py` | `f091d7f3fdec675b698a400a329892b83dce4d03a95f66f3b426eeb91310e5b4` | `02bb952269d6ae3557927bbb52cd606fe2df9586ce33b0f8cbbcd64716c012ad` |
| `engine-backend/adventure/candidate_v5.py` | `3d786348613bfb751a41f70d590a99cd1633244a946ea66be87cc85bd9bca732` | `6f9a8a916019cd3d672e894bf8478ecf7d387671a109355666851911589f7017` |
| `engine-backend/adventure/candidate_v6.py` | `610f0cf7fef6a2247d15069102641d0a979fd3ab22b58858a718e7f40cc62b1f` | `9b8d6b68c1d43599b5bcbcde651bd5c5cd06ef195cff571688500b4a4a19499d` |
| `engine-backend/adventure/candidate_v7.py` | `120a8aa6f706bf48ea327fa7e94a7615c637a338a47209baf9d7b8d0a0a2069f` | `4153b9f1d32bb47bdd46b4650cc5b8d995176c460348e9f0f75f9631d9bf64c7` |
| `engine-backend/adventure/candidate_v8.py` | `896f536a9817f83dbe883d7c85c08eb27cdb31af8c0e688820fdbce6d54c7207` | `c3dd43a57d11663c18d33aef51c3e77d283c9de453b5e680b4a9590261d1c2c8` |
| `engine-backend/adventure/botanical_scene_declarations.py` | `35610dd8721add7f8a80ea1c30bb5651ebb985dfea68b5fbf7ee886a640c298f` | `e24e6722d918eccf9e552a8e09f76579af90e8bf81069a224a0b3d04579ea443` |
| `engine-backend/adventure/candidate_v8_validation.py` | `851bf616b6f95feec021f5ff8d898237487725c9c025e95c9c4edb06b14778b5` | `8424fba66d87163298b66a95d75032834aa20271d5f79b7b2523c49f59729f20` |
| `engine-backend/adventure/candidate_v5_validation.py` | `0a4b0fe460ac482f70847c1ed934a01f176b9e03aee91aa42cd93048f0f52906` | `92294fcb56db59f660fe2b639958d616916798dc5068cb795bbb5df7b2565bd9` |
| `engine-backend/adventure/candidate_v6_validation.py` | `8af1e86375fc0727210fb953226a2ab18a70ab0e9ecaecf1ca3639d200b87124` | `8b74e557b8b5b94715a539129a1e5735366f149a64bc5bd14cbf9bec810cc45d` |
| `engine-backend/adventure/candidate_v4_validation.py` | `cc765d431d0967dc97831f04da4eeffefd13288c08988c0d4673eb7f7ff1b87d` | `9c6aa8c0cbbb97aaa4ea88dd19047216262b9bd977e09ea7875ead45426267ef` |
<!-- inspected-inputs-end -->

## Delivered public clarification

The public guide uses focused tables alongside the complete frozen schema;
it does not duplicate every schema definition. An ignored static audit covers
all 45 root properties, all 131 exported definitions and all 594 properties
across the root and definitions, including requiredness and selected model
inheritance. A declaration parser checked each field set against its actual
public model and inherited bases without imports. The focused guide keeps the
v8 Effect union's selected `v1.ResolveEncounter` distinct from the wider
read/map domains of encounter status and resolution variants.

The explanatory pass covers Scene paragraph/action/talk shapes; local flags,
ordinary facts and monotone campaign facts; available predicate contexts;
authored noise and own-location restrictions; declared reward-variant lookups;
terminal settlement versus milestone shape; and entity/source/text/document
reference closure. Small invented examples demonstrate wire shape without
revealing a particular adventure's answers. Source fact/reward decisions still
belong to the released frozen inputs.

## Local review evidence and limits

Review evidence is ignored under
`tmp/blackmarsh-guidance-v6-review/` in the assigned checkout:

- `field-check.json`: static public-schema/model field and requiredness closure.
- `build-wire-inventory.ps1`: reproducible documentation-only inventory builder.
- `wire-inventory.md` and `model-origins.md`: exhaustive ignored audit tables;
  the public guide deliberately retains only useful focused shapes/pointers.
- `manifest.json`: checkout/base, exact public input pins, final owned output
  pins and local check results.
- `whole-review.diff`: the complete four-file additive diff for Root.
- `check-docs.ps1` and `docs-check.json`: link, anchor, whitespace and scope
  verification using only the owned documentation and explicit public targets.

The worker checks audit coverage, required/omissible property sets, declared
public model origins, local Markdown links/anchors, LF/no-BOM output, no trailing
whitespace, final newline and exact four-file scope. No candidate validity,
source fidelity, gameplay, persistence, inspected pixels or earned progression
is certified. This record is a preparation deliverable, not a procedure freeze.

## Root integration still required

Root must review and approve the exact final bytes, then separately prepare and
review a new public generation procedure/input set and withheld expectations
before dispatching fresh generators. Preserve all historical packets, guides,
sources and raw trial evidence. If the new guide becomes a generation input,
Root must assign and freeze its membership/path/digest; the guide writer does
not mutate historical membership or release generation. Subsequent candidate
static/composition/source/runtime/persistence/visual/player gates need their own
authorized execution and evidence. No old green commit or this document's
checks substitutes for them. Actions remain explicitly waived for this work.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
