# BM30a final public packet and procedure review

Independent review, 5 October 2026. Reviewer: `/root/expectations_v4_review`,
separate from coordinator `/root` and ineligible for botanical generation.
Review checkout: `9ce8472c00b371fc397ee04f098949775f4ffd84`; inspected Main
HEAD: `b4066193f8adbbe496675188b0dc23f850380219`. The same worker wrote and
editorially reviewed this receipt in separate passes; no second editorial
model is claimed.

**Disposition: no defect found in the final public packet bytes or bounded
generation procedure.** This approves the reviewed source-only release scope
conditional on Root publishing these exact bytes and explicitly dispatching
the frozen procedure. It does not record that publication or dispatch, accept
any generated candidate, or certify runtime and player completion.

## Exact public inventory and provenance

The inspected directory is `docs/adventures/blackmarsh/imports/botanical-v4`.
Its closed inventory contains 38 files: 33 exact UTF-8 source texts, one raw
binary PDF and four controls. The separate `freeze-receipt.json` is the 39th
file and is excluded from its own inventory. Actual paths, raw byte lengths
and SHA-256 digests match every receipt row. The canonical inventory digest is:

`3d96f2fdfa0a9ddb4e07d151adcaf1015d044b3430f7e199a5ddf8915efa2655`

The four complete controls inspected were `generation-inputs.json`,
`validator-contract.json`, `procedure-v4.json` and
`packet/frozen-source-metadata.json`. Their ordered, unique 33 SourceRows
agree with the retained reviewed readlist and preparation plan. Every packet
text matches its named approved published Git bytes and normalized UTF-8 LF
pin. The original 25 source identities remain exact. The approved manuscript,
contracts, Source-v4/v5/v6 and [support source](BOTANICAL_SUPPORT_V1.md) retain
their authority; this release makes no gameplay source edits. The earlier
[source and inheritance review](BM30A_EXPECTATIONS_V4_REVIEW.md) remains bounded
to its own evidence and is not expanded into runtime acceptance here.

`packet/rules/SRD_CC_v5.2.pdf` matches the canonical raw binary and published
Git blob, including its 5,953,304-byte length. It is a separate raw reference,
excluded from UTF-8 `Candidate.sources`. The PDF is not decoded or substituted
with an extracted text source.

The retained `packet-v4-assembly-audit-v1.json`, `assembler-plan-v1.json`,
reviewed readlist, draft procedure, `packet_assembler.py` and Root's
`finalize_packet_v4.py` were inspected as provenance. Neither producer was
executed by this reviewer. Canonical before-control JSON was independently
reconstructed in memory from the retained inputs and explicit assembler
mapping; all four reconstructed raw hashes and lengths matched the retained
plan pins. The retained assembly inventory digest is
`2e7c54ca41c1f17515311309ba090992a506973f36466f85672bd1f520ec0c9e`.

Comparison against those exact before bytes found only these final changes:

- `status` in generation inputs, validator contract and source metadata.
- `generator_prompt_sha256_utf8`, `prerequisites`, `release_scope`, `remaining`
  and `status` in the procedure.

The generator prompt itself is unchanged; its final UTF-8 digest is correct.
All 34 non-control packet inputs retain their preparation raw bytes. Read/write
scope, validator arguments, source membership and gameplay remain unchanged.

## Actual executable and catalog boundary

| Check | Observed result |
| --- | --- |
| Executable identity | Published `84c1776033e27f4564b8db5c4947d1f23edda8ec`, tree `a8383a4760f4091300ea657dff1158caf82cc0d7`, agrees across the controls. |
| Current executable pins | All 34 public executable rows match actual Main LF bytes and exact required membership. |
| Accepted dependencies | All 16 coordinator dependency rows match actual Main LF bytes and their exact published raw Git pins. |
| Native schema | Packet [schema 8](../../adventure-candidates/v8.schema.json) matches actual Main schema bytes after LF normalization. |
| Text catalog | Actual base and two supplements contain 203 approved assets and eight unique profiles; catalog bytes and metadata remain exact. |

These are byte, identity and catalog checks. The previous source review supplies
the approved text/profile fingerprint and ownership findings; unchanged exact
bytes preserve that reviewed evidence. This final pass ran no backend schema,
static, composition or runtime command. Retained preparation check results are
provenance only and do not establish production consumers or candidate fidelity.

## Fresh generation and preservation procedure

The complete procedure requires five newly spawned contexts with
`fork_turns: none`; sequential dispatch is permitted within the available
slots. Each generator reads exactly the 33 released source texts, the separate
binary reference and the explicitly permitted task/output metadata. It writes
only its assigned `candidate.yaml` and `generation-report.md` once and stops.
Repository code, examples, dependency candidate prose, prior trial outputs,
evaluation feedback, sibling history and withheld evaluator material remain
outside its authorized reads. The packet uses a procedural read boundary and
actual access-transcript audit; it does not claim hard filesystem isolation.

Before any check, Root must preserve all five initial candidate/report raw
bytes and complete actual native JSONL/access transcripts, with observed
timestamps and provenance. Synthetic, truncated or reconstructed transcripts
cannot replace those records. A generator cannot parse, validate, repair or
replace its initial artifacts, inspect check results, or receive evaluator
feedback. Observed model/settings and unresolved source limits must be reported
truthfully; no unobserved settings may be invented.

Only after all five initial runs are preserved does coordinator evaluation use
the unchanged typed schema/static CLI, then dependency composition, independent
source comparison and runtime gates as distinct evidence. Static results retain
`runtime_admission=not_performed` and `composition=not_performed`. No filtering,
projection or event neutralization can convert a failed candidate into a pass.
A failed set requires a newly reviewed version and five entirely new initial
contexts; it cannot patch old candidates or weaken the frozen validator.

## Remaining gates and review limits

Root's exact publication and explicit dispatch remain prerequisites. No trial
was inspected or accepted in this review. G2 generation, candidate fidelity,
composition and executable runtime evidence remain pending. Production quiet
scenes, paid movement/clocks, genuine support/falls, persistence and consumer
joins retain their existing requirements. G3-G5, BM33 and the earned BM23
continuation still require the registered package, real route/restart/load
evidence, advancement choices and personally inspected normal player controls.
Independent development can continue while these gates are completed.

Only public packet/provenance inputs were read during this final pass. No
withheld expectation material or botanical trial/evaluation outputs were read;
no such paths, hashes or contents are published here. Detailed audit receipts
remain in ignored reviewer scratch files. Local document checks cover scoped
diff, links, whitespace and unchanged packet bytes. No browser, service,
backend verifier, Actions or PR was used. Actions is explicitly waived by the
user; no hosted CI result is claimed.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
