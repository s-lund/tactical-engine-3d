# Botanical guidance revision 7: documentation prompt record

Date: 16 October 2026. Role: technical documentation author only.
Base: `14d22ca80be98f080a68d31d6a93bc0cda80a9d1`.
Branch: `codex/blackmarsh-botanical-guidance-v7`.

Core task: copy the complete reviewed guidance revision 6 into an additive
[revision 7](../docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v7.md).
Clarify the generic InputSource wire contract using only fictional non-adventure
paths, IDs and digests. A repository-relative POSIX source path is the literal
released manifest path, including its versioned frozen-packet prefix when present.
Preserve every released ID/path/digest triple and source count; distinguish the
CLI's exact path/digest set-plus-count comparison from the separate ID-preservation
and evidence-reference requirements. LF digest normalization is not path
normalization. Keep root sources, evidence references and gameplay item-source
references distinct. Retain all existing field tables, examples, rules and consumer
guidance.

Approved read scope: root instructions and story-to-game skill/parser/rule; the
existing revision-6 guide, prior v8 guide/schema; the four released botanical-v6
control manifests; `scripts/adventure_candidates_v8.py`,
`scripts/adventure_candidates.py`, and the approved public candidate v1/v8 model
and direct v8 validator. Root additionally approved `.gitignore`, `.gitattributes`
and `docs/adventure-candidates-v8.md` for technical ignore/link checks. The last
path is absent from the pinned base and was not substituted with another file.
The worktree materializes only the approved sparse paths. The initial
`--no-checkout` status exposed repository-wide deleted-path names; no contents
were read from that listing. Git sparse setup required the approved baseline
index/materialization operation; no authored content was staged.

Write scope: the new guide, this prompt record, and the linked
[learning record](../learnings/2026-10-16-blackmarsh-botanical-guidance-v7.md).
Ignored `tmp/guidance-v7/` holds documentation diff/audit receipts. Do not edit
old guides, frozen packets, schemas, validators, procedures, PLAN, runtime or UI;
do not generate or validate candidates, inspect candidates/trials/evaluations,
private expectations, raw/native/golden/history artifacts, import backend code,
run tests, stage or publish. Actions remain disabled under the user's waiver;
no PR is requested. This documentation creates no generation/trial/release
permission and does not change the existing 39-input procedure.

Writer: delegated Codex botanical_guidance_v7. A separate editorial/contract
review was performed by that same agent. Root's independent review is pending;
no independent reviewer/model result is claimed here. Documentation checks cover
exact inherited-text preservation, relevant schema/CLI comparison, links,
headings/anchors, whitespace, approved-input hashes and the exact three-file
write scope. They certify no candidate, runtime or player behavior.
