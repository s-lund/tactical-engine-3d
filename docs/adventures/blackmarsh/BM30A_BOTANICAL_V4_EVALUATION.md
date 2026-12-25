# BM30a Botanical: immutable initial procedure-v4 evaluation

The initial procedure-v4 set fails the five-run gate: **two of five pass static authoring; three are rejected; zero candidates are accepted for runtime or shipping.** Runs 01 and 05 also compose through the actual production composer with the full accepted dependencies. Those two results support the diagnostic source review below; they do not rescue the failed set.

The [canonical parser](../../../.agents/skills/story-to-game/parser.md#five-run-agent-not-ci) requires all five to pass and says one failure means ingest is not ready. The approved [v4 release procedure](BM30A_PACKET_V4_RELEASE.md#generation-and-preservation) repeats that threshold. No candidate was repaired, replaced, selected for shipping or used to replace the runtime's hand-fed YAML. A successor requires a reviewed new source/guide/procedure version and **five entirely new contexts**, without feedback or old candidate/oracle inputs.

## Authority, isolation and preserved inputs

Evaluation date: 5 October 2026. Evaluator: the delegated Codex agent `/root/botanical_v4_evaluation`, in `tmp/blackmarsh-parallel/botanical-v4-evaluation`, branch `codex/blackmarsh-botanical-v4-evaluation`, base `6c7d1ddec93b2af0f2d3d02daf835d5f397dae31`. Root authorized the unchanged static checks with the access qualifications retained. This evaluator neither contacted a generator nor edited Root Main, any generator output, packet, expectation or validator.

The [independent access audit](https://github.com/s-lund/tactical-engine/blob/ae39183e467dcad7e608787b7edead0b9debe6ba/docs/adventures/blackmarsh/BM30A_BOTANICAL_V4_ACCESS_AUDIT.md) was read before evaluation (audit commit `b1fdf9384680dd0be8c835b36eeb829f588bac74`, integrated by Root at `ae39183e467dcad7e608787b7edead0b9debe6ba`). Five fresh `fork_turns: none` contexts and clean actual authoring tool reads were observed. **Automatic AGENTS/environment/app context was nevertheless injected outside the packet. Native dispatch plaintext is encrypted and cannot independently bind the prepared prompt to the actual message.** Run 03 read 31 of 33 supplied text paths; run 05 read 29, omitting older schema exports (and run 05's two older operation schemas). Tool transcripts are procedural access evidence, not an operating-system capability boundary. No unconditional packet-only, hard-isolation or exact-plaintext proof is claimed. Root's separate procedural disposition remains distinct from these results.

Root preserved all five complete native transcripts and literal initial candidate/report bytes before any candidate evaluation. The evaluator verified their SHA-256/length against each `preservation.json`, then copied literal binary bytes into each assigned `imports/botanical-v4/trials/procedure-v4/run-NN/` path in this checkout. Copies and originals matched before and after all five CLI checks. The complete stdout, stderr, exit codes, argv, working directory, times and raw/LF input hashes are retained under ignored `tmp/evaluation-v1/`; raw initial outputs remain untracked.

The [public receipt](imports/botanical-v4/freeze-receipt.json), [generation inputs](imports/botanical-v4/generation-inputs.json), [procedure](imports/botanical-v4/procedure-v4.json) and [validator contract](imports/botanical-v4/validator-contract.json) were checked without mutation. Receipt inventory: 38 rows, including 33 text inputs, the raw PDF and four controls; inventory digest `3d96f2fdfa0a9ddb4e07d151adcaf1015d044b3430f7e199a5ddf8915efa2655`. The actual executable minimum is commit `84c1776033e27f4564b8db5c4947d1f23edda8ec`, tree `a8383a4760f4091300ea657dff1158caf82cc0d7`. All 34 executable LF pins and 16 accepted dependency pins matched. The six private evaluator freeze-chain inputs also matched; their contents and identities remain outside public/generator scope.

An initial preparation preflight stopped before copying or invoking the CLI because ordinary CRLF checkout text differed from a raw LF receipt. The revised scratch receipt checked the literal published Git blobs and local LF equality, while preserving actual raw checkout hashes. No frozen file was rewritten or normalized. The unchanged CLI then ran on those exact checkout files. The CLI receipt records **122 enumerated input files unchanged before/after**; an earlier coordination message's count of 148 was corrected to 122.

### Literal artifact identities

All hashes below are raw SHA-256; lengths are bytes. Complete transcript identities and preservation files remain in the access audit and local evidence.

| Run | Initial candidate bytes | Initial candidate SHA-256 | Initial report bytes | Initial report SHA-256 |
|---|---:|---|---:|---|
| 01 | 271856 | `e8b50c244ac0bfccffadbd18f465d7c2583a9931f281d031f276661d2ae6ea7d` | 12126 | `6108f4432f87126214ef4f31af96d28a7bb9a864773b273d47740f2c9929fcf9` |
| 02 | 212876 | `2352c72566da79362ca088fca14abb74208e1a80ced7529a9046108b46c13fbd` | 10138 | `a02eb67a4b2d1ffe5f8147d68f5a531e926974ce77e82d0704cab329876cd777` |
| 03 | 375701 | `d626cdccdcc5af50c273d3a3efa513fd0bc78998317cf3a567275bffce1f96ae` | 9719 | `88bb2f866ee1d7f69e22f2e062fd7a210b912572d360b9a09578fdf2617d54a0` |
| 04 | 258806 | `9a78ab021b5dce446b19fbe15e882b620379338bcce2e7a3317406908e854f6f` | 11782 | `dbd2d113ac9d4661fb7dca9222963f3bfaf22b63a4f0d9c815692b999bb79967` |
| 05 | 267176 | `cc31328435177cd76110e8e673c9495a1bce77f8a79289275e204ff9b2c2723e` | 11691 | `de6a7474b955541dc49f11c99958ba80f40f0f85d9e6a3e4142465277d869936` |

## Exact unchanged CLI results

The schema command ran once, followed by one static command for each actual YAML, between `2026-10-05T17:16:16.592437Z` and `2026-10-05T17:16:34.606974Z`:

```text
uv run --project engine-backend python scripts/adventure_candidates_v8.py schema --check
uv run --project engine-backend python scripts/adventure_candidates_v8.py static-validate docs/adventures/blackmarsh/imports/botanical-v4/trials/procedure-v4/run-NN/candidate.yaml --text-root docs/adventures/blackmarsh/imports/botanical-v4/packet/content/text --input-freeze docs/adventures/blackmarsh/imports/botanical-v4/generation-inputs.json --contract-freeze docs/adventures/blackmarsh/imports/botanical-v4/validator-contract.json
```

`run-NN` above denotes the five literal paths recorded individually in the receipt. The schema check exited 0; its only stderr was uv's environment setup notice. No helper projected an older IR, filtered errors, neutralized failure, repaired output or substituted a verifier.

| Run | Static exit/result | Native composition | Evaluation disposition |
|---|---|---|---|
| 01 | 0, `valid_static_authoring_candidate` | Actual full packages compose | Diagnostic source review; not accepted |
| 02 | 1, eight required `facing` fields missing | Not run after schema rejection | Rejected initial artifact |
| 03 | 1, eight required `facing` fields missing | Not run after schema rejection | Rejected initial artifact |
| 04 | 1, two malformed confirmation TextRefs | Not run after schema rejection | Rejected initial artifact |
| 05 | 0, `valid_static_authoring_candidate` | Actual full packages compose | Diagnostic source review; not accepted |

Runs 02/03 fail at `encounters.0.combatants.0.facing`, `encounters.0.combatants.1.facing`, and the same two paths under encounters 1, 2 and 3: `Field required [type=missing]`. Their full 1,894-byte stderr files are identical, raw hash `b896dacd7584f0f8ccf45555c49cba9cd98a2374a2917bd19a1185f92ed8113f`. No claim is made that later static semantics or source fidelity passed after typed loading failed.

Run 04 fails at `actions.4.confirmation` and `actions.5.confirmation`: `Input should be a valid dictionary or instance of TextRef [type=model_type]`, for the strings `bmb.confirmation.report.partial` and `bmb.confirmation.report.abandon`. Its complete 564-byte stderr hash is `62c4b86728bcef6a1e835d737c76498d610e510f60bc10ff3595669f9788b263`.

The identical 313-byte run 01/05 stdout hash is `a2b08eabea1bdfb57c40d9f12e621c34748ebd98059751213a10fa15ab2e3857`. It expressly records `runtime_enabled: false`, `runtime_admission: not_performed`, `composition: not_performed` and the limit: “Not composition, operation support, solvability, G2 or runtime/player acceptance.” The later composition inspection is separate evidence.

## Actual composition and bounded source review of runs 01/05

The evaluator used the unchanged production `load_candidate_v8_static`, actual supplemented catalog and `Package.of`, then `adventure.composition_current.compose` with `primary_package()`, `undercastle_package()` and `level_two_package()`. These load the full accepted opening@1, undercastle@3 and lower-works@1 artifacts, catalogs and bindings, not helper-created summaries. Their native package fingerprints were respectively `1020bfba221677ff1d5b917548e04fb9f6e5ff0de95958276a0a8cce2e12a9c8`, `165e7fe53ffe9f8d2c44f7d3a34083dd8b790b4f3dfa5280a5ba3771a055b996` and `74b2f35853a4b9b4f92c2ae72e67baa4fd0a36f675472759f07f06f89f19ce75`.

Both compose. `site.bm.castle` remains opening-owned; `loc.bmu.gate` and `actor.bmu.ilvaren` remain undercastle-owned with their actual identities. The full lower-works dependency is retained although Botanical imports no entities from it. Imported catalogs/profiles pass the actual composition checks. The first composition attempt completed composition but its scratch reporting code accessed a nonexistent `connections` count. That reporting traceback and helper are retained; only the scratch counts were corrected to the real tables and composition was repeated. This was neither a candidate failure nor a candidate repair.

Each candidate has 8 locations, 10 routes, 5 quests, 4 encounters, 8 actors, 70 actions, 10 reward events, one cabinet object/container/cache, 3 documents, one object placement and one measured scene. Run 01 has 44 scenes; run 05 has 46. Native composition proves compatibility/ownership of declarations; it does not admit their operations or execute their clocks, state, resources or presentation.

Manual source review used the actual public manuscript, contracts, authoring revisions, support note and approved catalog, with the independently frozen private evaluator expectations as review evidence only. Eleven bounded source-value comparisons per passing run match: all ten route endpoints/clocks/bidirectionality; exact herbarium geometry; each encounter's exact origins, rules references, language and empty gear; all three flat outdoor arenas; and both measured rows. The receipt helper only compares these actual declarations to public source values and explicitly grants no validation or acceptance.

The herbarium preserves 216 surfaces, nine blocked cells, the 20-foot ceiling and all six exact one-/two-cell links. Each outdoor arena preserves all 441 flat cells without invented roofs or links. The cabinet row preserves `(5,10)`, 1×1, support/feet 0, body 5, `solid: true`, total cover category and target-sample offset 5. First entry preserves the existing southern formation origin `(6,12)`, support 0. [Source-v6](imports/botanical-v4/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V6.md#cabinet-declaration) and the [support note](imports/botanical-v4/packet/docs/adventures/blackmarsh/BOTANICAL_SUPPORT_V1.md) retain the distinction between these declarations and genuine current object/HP/support registration, full-footprint admission, charged movement, local descent and falling. No invented `top_support` authoring field or copied resource owner was used.

The inspected declarations retain survey, safety, both deliveries and annex ownership, terminal full/partial/abandon reporting and once-only core `15000XP/360gp` versus optional `900XP/40gp`. Safe Access uses its survey-owned null-status milestone without a duplicate claim; returned pickups preserve source and quest status. Original-room Read and portable ten-round Study share the actual ledger/source/document/fact identity; pickup/display/delivery do not teach. Open, first ten-round PerceptionDC14 equipment inspection, equipment collection and the atomic two-potion group remain distinct. Annex uses full survey plus actual confirmed level-five records and separate scene/report rewards. These are declaration findings, not executed transaction, balance, solvability or player-journey evidence.

## Defects and source/consumer limits retained

**Required enemy facing is a genuine Source gap.** The [G1 arena/creature source](imports/botanical-v4/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md#exact-rules-arenas-and-spider-aftermath) specifies exact origins, creatures and party approach, but no exact initial compass values for the eight enemies. The direct schema nevertheless requires `Combatant.facing`. Runs 02/03 omitted it and were correctly rejected. Runs 01/04/05 supplied `S` as their expressly unsourced presentation interpretation. That choice is not certified source fidelity merely because it type-checks. A successor needs reviewed source-owned orientation guidance; the unchanged required field must not be relaxed or silently supplied by an evaluator.

**An approved neutral guardian fallback is absent.** In both runs 01/05 the exact paths are:

| Candidate path, identified by location | Fallback TextRef | Immutable approved catalog anchor |
|---|---|---|
| `locations[3]`, `loc.bmb.glasshouse`, `.description.fallback.text_id` | `bmb.glasshouse.unresolved` | [Packet catalog](imports/botanical-v4/packet/content/text/blackmarsh_botanical.yaml), lines 740–744: unresolved with an actual alive guardian available; paragraph includes speaking bark. |
| `locations[5]`, `loc.bmb.court`, `.description.fallback.text_id` | `bmb.court.unresolved` | Same file, lines 785–789: unresolved with actual alive guardians; paragraph says guardians watch. |
| `locations[7]`, `loc.bmb.annex`, `.description.fallback.text_id` | `bmb.annex.unresolved` | Same file, lines 812–816: admitted unresolved encounter; paragraph says guardians hold approach. |

The manuscript's [fixed scenes](imports/botanical-v4/packet/docs/adventures/blackmarsh/BOTANICAL.md#four-dwellings-and-fixed-scene-writing), [reserve intervention](imports/botanical-v4/packet/docs/adventures/blackmarsh/BOTANICAL.md#one-time-reserve-intervention--locbmbannex) and G1's [outcome contract](imports/botanical-v4/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md#rests-light-clocks-and-outcomes) require actual actor/encounter states. Speaker-scene guards cannot suppress an unconditional location fallback. No separately approved neutral paragraph covers an unresolved retained state without an eligible living guardian; the existing resolved paragraphs have explicitly resolved/stage contexts and cannot be borrowed as neutral text. This is a Source/representation gap, not a generator overlooking an existing valid neutral alternative. No reachable incorrect HUD was demonstrated, and no replacement prose, actor resurrection or invented state was authored.

**Run 04's confirmation errors are authored omissions of existing guidance.** The [v8 authoring guide](imports/botanical-v4/packet/docs/adventure-candidates/authoring-guide-candidate-v8.md#required-values-and-explicit-nulls) already says TextRef fields contain `{text_id: ...}`; the exported schema types confirmation as TextRef. Missing neutral prose or facing values does not excuse these two incorrect scalar shapes. A successor can clarify inherited required fields without weakening schema or relabelling these errors.

Both passing reports also truthfully disclose still-unbound generic equipment collection and Short Rest labels, actual-return/defeat ending presentation, generic refusal/order/light/supply/advancement copy and pending art. Candidate8's cache/rest declarations and catalog retention are not those consumer bindings. No no-op collection/rest action, zero-time return, fake defeat predicate or invented sprite role was substituted. Actual selected-hero operations, full-duration owned light, original/portable study, repair revisions, one-round Attack/Magic/Extra Attack settlement, noise, Monster Web lifecycle, retained positions, saves and top-support movement/egress require their real consumers and independent journeys. These source-to-consumer limits prevent an unrestricted source-to-player acceptance claim; they are not additional schema errors manufactured after the fact.

## Verification and handoff

One agent wrote this internal evaluation record, then performed a separate continuity/evidence/link/diff review pass; no independent editorial model is claimed. Only this record and the [prompt log](../../../prompts/2026-10-05-blackmarsh-botanical-v4-evaluation.md) are committed. Frozen/raw input hashes are rechecked at closeout; full CLI errors, composition-reporting attempts, a retrospective preparation-stop note and private inputs stay in ignored evidence. The initial preflight stream was not separately saved as a raw file; its failure is recorded as preparation only. Local documentation review and `git diff --check` suffice for these two documentation-only changes. The user explicitly waived Actions; no hosted run, green result or CI URL is claimed.

Root review and incremental integration remain pending for this evaluation commit. BM30a's all-five source-only gate remains failed; G2, runtime admission, real earned progression, persistence, art/HUD and normal player journeys remain unperformed. Root's Main verification of other runtime changes does not certify these candidates. No runtime registration, full backend suite, browser/service run or player acceptance was performed by this evaluator.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
