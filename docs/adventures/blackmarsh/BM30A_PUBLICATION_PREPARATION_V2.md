# BM30a — source-only generation publication lifecycle, version 2

Prepared 3 October 2026 by `/root/g2_freeze`; independent reviewer: `/root`.
This preparation defines how each responsible raw-import worker verifies and
publishes its already-preserved output. It generates no candidate, reads no
evaluation authority and releases no source-acceptance or runtime gate.

## New files and immutable baseline

- [Procedure v2](imports/botanical-v1/procedure-v2.json) appends the publication
  lifecycle to the original source-only generation prompt. Trials use
  `trials/procedure-v2/run-NN`.
- This new evidence file and the [unique task prompt](../../../prompts/2026-10-03-blackmarsh-g2-publication-procedure-v2.md).

The [published v1 procedure](imports/botanical-v1/procedure.json) stays byte-identical
at raw SHA256 `c314db98183de2ab1dd7bb27e3fdf6d15809ea22d3d3ff4216308b957102875a`.
The 19 source rows/copies, packet metadata, generation-inputs and validator-contract
are unchanged from exact-green `9f9b673e6a1ec0a139196865029c3bfe4b31fa0b`
([Verify](https://github.com/s-lund/tactical-engine/actions/runs/37124325823)).
The executable authority remains full World3a
`3a5b6a222c1b0ada2df633291e43a6a5ebc124b7`.

Version 2 preserves the exact source-only prompt prefix, all 19 source IDs/paths/
hashes, five independent initial trials, no-feedback/retained-failure rules and
the actual static/composition/evaluation recipe. Only the version, new trial paths,
appended lifecycle/transcript metadata and appended prompt/hash change. The
coordinator's separate evaluation authority and its digest never enter these files.

## Generation, preservation and publication boundary

1. Each fresh `fork_turns:none` generator gets its own coordinator-supplied full
   clean worktree/branch from an exact green source-packet/preparation revision.
   Initial reads are the approved 19 files and task metadata. Initial writes are
   only its raw `candidate.yaml` and `generation-report.md`.
2. The worker sends the two paths and enters preservation wait. It runs no checks
   and changes neither file.
3. Root reads and preserves exact raw bytes, hashes, lengths and the complete
   initial source-only read/write transcript **before parsing or checks**. Root
   replies with only preservation acknowledgment and the two raw hashes/lengths.
   It sends no evaluation, error feedback or correction instructions.
4. The generation context closes permanently for generation. The responsible
   worker may continue in a labelled publication phase: fixed root verification,
   own raw files/diff, two-file Git commit/push and exact-head hosted Verify.
   It cannot rewrite either raw file or append publication facts to the raw report.
5. Root retains initial source-only and later verifier/Git/network transcripts
   separately. The deterministic verifier's internal fixture/dependency reads
   are execution inputs; they are not new model generation inputs. The worker
   cannot directly open tests, older imports, siblings or evaluation material.

This is a procedural phase/read/write boundary with separate clean checkouts.
It does not claim OS, filesystem or capability isolation. A publication turn
cannot reopen generation or certify source acceptance.

## Exact raw Git transport and checks

The existing `candidate.yaml` rule disables Git text conversion. The existing
`generation-report.md` rule preserves whitespace but does not disable text
conversion. Version 2 therefore specifies `git -c core.autocrlf=false add --`
with exactly the two assigned raw paths, followed by binary staged/committed blob
comparisons against the preservation acknowledgment. It changes no shared Git
configuration or attributes.

The worker compares both raw hashes/lengths before and after every publication
command, allows no extra staged/tracked file, and checks the published commit's
Git blob bytes too. Byte checks use binary subprocess output; a PowerShell text
pipeline or redirection cannot stand in for raw transport.

The local publication command is the real default root verifier:

```text
uv run --project engine-backend --locked --group qa python scripts/verify.py
```

Its optional browser flag exists; this raw-output publication definition uses
the default root check and leaves the existing hosted Verify browser/UI workflow
intact. Missing dependency setup stays inside the worker's isolated checkout.
No frontend/runtime/check source is edited or weakened.

If verification or CI fails because of the raw output, the worker retains it and
reports the exact failure. It does not repair or regenerate it. Infrastructure
reruns may retry the same unchanged pushed commit under existing authorization,
retaining every attempt. A failed trial cannot count as a green publication or
accepted import. The coordinator's unchanged five-trial/static/composition/source
evaluation and any later newly versioned five-trial decision remain separate.

## Preparation review and evidence

Local preparation checks passed for JSON shape and the precise allowed semantic diff,
all 19 rows, prompt prefix/hash, new trial paths, unchanged v1/packet/control raw
bytes, both actual freezer manifests, real root-verifier CLI, raw newline transport,
new document links and the bounded new-file diff. A controlled temporary Git
transport probe contains only sentinel report bytes, not an adventure candidate.

`/root` independently read the complete v2-versus-v1 diff and appended prompt/
lifecycle, then accepted this three-path preparation on 3 October 2026. The review
accepted the unchanged 19-row packet, v1 prompt prefix, five/no-feedback rules,
preservation before checks, separate transcripts/worktrees and unchanged raw
publication with per-command newline protection and binary blob equality.
All 27 published v1 files remain raw-byte-identical. The v2 procedure and complete
appended generation prompt remain unchanged after that review; this evidence
paragraph records the actual separate review.

Publication evidence returns its actual
full SHA and exact-head Verify run/conclusion; a previous SHA's green result
cannot certify version 2. No candidate generation, candidate validation/composition,
source evaluation, runtime admission, frontend/service or battle-map operation is
performed by this preparation.
