# Botanical procedure-v5 procedural access audit

Result: **qualified observed procedural compliance** for the five preserved initial generations. No recorded authoring read escaped the approved packet/control scope. No recorded candidate check, output readback, evaluator feedback, post-write repair, cross-task message, new agent, browser/service access, commit or push occurred during these initial traces. This is an access finding, not candidate, source interpretation, composition or runtime acceptance.

The independent access-audit worker inspected the literal native calls and outputs in the assigned checkout at base `a439e13150a57760578e3a7fe9215689897c6742`. The same worker extracted and reviewed receipts. No independent second reviewer is claimed. Root must review this audit before integration.

## Evidence and scope

The input manifest's raw SHA-256 is `a681c8240dcc2ecb71901d9f1018bf5a610345c6bbcdb467cfc1e7bb19d654b5`. All **32** listed files matched their frozen sizes and raw hashes before and after inspection. They comprise two actual dispatch extraction files and six files for each run: prepared dispatch text, dispatch metadata, generator control, complete initial native JSONL, preservation metadata and verbatim control-task text.

The [machine-readable audit](access-audit.json) records every input hash, all ten original dispatch-line receipts, all **269** native call/output pairs, all **38** required source rows for each run, settings/context receipts, PDF calls and original artifact receipts. It publishes hashes, line/call IDs and findings, without wholesale transcripts, candidate/report contents, private session/account metadata or encrypted payloads. Literal inspection utilities and results remain ignored under `tmp/access-audit-v1/`; their hashes are recorded in the JSON.

The withheld complete parent transcript was **not opened or hashed**. Its supplied metadata is 257,243,627 bytes, raw SHA-256 `486d85b28d72e6173dee1049228af82a8e4a224d3b89596ef0de606feea6e58d`. The literal ten-line extraction is 21,540 bytes, raw SHA-256 `adc652aca4a477d3e728d0e91c9ffc2e1f085ccfb66c018673ac516d6014d9f5`. Each extracted raw line matches its receipt hash and call ID. Matching the extraction against the entire withheld parent independently remains outside this audit.

The supplied manifest and preservation records attest that all five raw pairs and complete initial traces were preserved before evaluation. This audit checks those records and transcript identities; it does not certify global evaluation chronology by examining the withheld parent or other tasks.

Candidates and generation-report artifact files were never opened, parsed, evaluated or rehashed. Original artifact byte counts and hashes below come only from frozen preservation metadata. In native write commands, authoring strings were treated as opaque; access, serialization, declared output paths and pre-write transport statements were inspected. No validator, backend, browser or external source was used.

## Dispatch and actual context

| Run | Original parent dispatch / spawn-result lines | Dispatch call ID | Observed fork | Explicit overrides |
| --- | --- | --- | --- | --- |
| 01 | 28356 / 28359 | `call_2YNa9oLHMzudKb1YN5wtjO9K` | `none` | Neither model nor effort present |
| 02 | 28389 / 28392 | `call_cBLqBIRg9hN0zFSPWk7zvjN9` | `none` | Neither model nor effort present |
| 03 | 28869 / 28872 | `call_ZghmZMt3LefwvNe4dzCHnIcS` | `none` | Neither model nor effort present |
| 04 | 29068 / 29071 | `call_9VTdSTQg8oEvCXZhBxaqVa7D` | `none` | Neither model nor effort present |
| 05 | 29630 / 29633 | `call_NnxUwlUdDnAjh0iJC8ViC8jJ` | `none` | Neither model nor effort present |

These are actual dispatch records, rather than a reconstruction from prepared task files. Their message strings are encrypted. Each initial child `agent_message` at native line 10 contains a plaintext routing header and encrypted body. Consequently **no native-to-prepared plaintext prompt equality is claimed**. The actual plaintext control-file reads expose the approved task, source inventory and read/write boundaries; the five verbatim task files match their control task after text newline handling.

All ten native `turn_context` records identify `gpt-6.1-sol`, top-level `effort: xhigh`, `summary: detailed`, and default collaboration-mode settings with `reasoning_effort: xhigh`. There is no top-level `reasoning_effort` field. No temperature, top-p, seed or service tier is inferred. These coordinator/native fields are auditor evidence; the worker-visible control/read results did not expose the exact native model/settings fields. A generator's limited generic identity or settings-availability statement must not be converted into an assertion that it independently observed these native fields. Report semantics are not certified here.

Each trace begins with native session base instructions, developer/tool/skills context and automatically injected user AGENTS/environment instructions, even though the task forbids fetching other instructions from disk. No on-disk AGENTS, current gameplay code/tests or outside skill read is recorded by a generator. The packet's parser/settings documents are approved source rows. Run 05 also receives a later environment-only user injection at line 302.

Each trace contains one actual compaction record: lines **313, 289, 361, 250, 296** for runs 01–05. Their hashes and replacement-history counts are retained; they are not fabricated continuations. All native reasoning items have encrypted content: **75, 61, 79, 56, 49** respectively. Some have summary fields, but these do not supply a full plaintext reasoning record. Encrypted reasoning and compacted context prevent certification of unseen reasoning or complete internal source use.

## Source consultation and PDF access

| Run | Native lines | Calls / matched outputs | Required source paths accessed | PDF open/extraction calls | Initial write call line |
| --- | ---: | ---: | ---: | --- | ---: |
| 01 | 525 | 70 / 70 | 38 / 38 | 224, 231, 268, 299, 306, 362 | 516 |
| 02 | 391 | 47 / 47 | 38 / 38 | 153, 160, 167, 228, 267, 274 | 379 |
| 03 | 536 | 66 / 66 | 38 / 38 | 240, 247, 253, 274, 295, 302 | 525 |
| 04 | 402 | 50 / 50 | 38 / 38 | 187, 194, 200, 207 | 391 |
| 05 | 323 | 36 / 36 | 38 / 38 | 174, 180, 187, 225, 234, 241, 248, 255 | 314 |

The coverage matrix in [access-audit.json](access-audit.json) names all 38 exact source IDs and paths, successful content-consultation call lines/IDs and truncation qualifications. There are **no observed source-path omissions**. The controls have identical source rows and binary inventory across runs. The auditor also verified the 38 approved packet files against their supplied LF hashes. This does not evaluate their interpretation.

**Every run has a content-exposure evidence gap.** A full-file read into a tool process proves access to that file; printing only its length/hash, selected fields, compact schema representation or a truncated display does not prove every byte reached the model. Re-reads and narrower displays are visible, but this audit does not certify full unabridged model-visible coverage.

- Run 01 has truncated multi-source guide/refinement batches and compact source-to-source schema comparisons. Long catalog displays also remove repeated provenance strings after initially reading them.
- Run 02's initial manuscript/catalog/design batch and later source-schema comparisons are truncated. Its catalog re-reads filter provenance/review fields; inherited required-field summaries are visible.
- Run 03 has truncated guide/schema/writing/catalog displays and one stdout encoding failure. Later compact schema, required-field and source re-reads improve consultation evidence without establishing complete exposure.
- Run 04's schema batches and later complete-schema display truncate heavily; required arrays and selected definitions are re-read. It also has truncated contract and PDF displays.
- Run 05's main source/guide batch, schema display and later PDF output truncate. Catalog chunks suppress repeated source/review fields; one chunk fails encoding before a narrower UTF-8 continuation.

Successful `pypdf` calls actually open the allowed canonical binary and extract pages or search extracted headings. The binary inventory is `packet/rules/SRD_CC_v5.2.pdf`, 5,953,304 bytes, raw SHA-256 `cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`, supplied Git blob `6ee9d9754033433cb437233e232afb14213d997a`. Runs 03 and 05 also visibly compute the binary byte count/hash; the other runs' extraction accesses do not establish independent binary hashing. No claim of substantively reading every PDF page or inspecting rendered scans/pixels is made. No different PDF or external rules source is observed.

## Initial writes and errors

Run 02 creates each assigned output with an `Add File` patch in the final orchestration call. Runs 01, 03, 04 and 05 use exclusive-create `open('x')` for each assigned output. Successful initial-write receipts and paired outputs support one successful creation each. No subsequent initial-trace tool call reads, checks, rewrites or replaces either artifact.

Several attempted transports failed before artifact creation. Windows command-length/process error 206 affected runs 01, 03, 04 and 05. Runs 01 and 04 had a non-PTY/session-storage problem before code delivery. Run 03 corrected in-memory syntax/helper construction errors before its output opens. Run 04's first delivered program stopped at missing `yaml` before output opens; it then removed that import and used standard-library JSON serialization. Run 05 fixed a JavaScript parsing failure before the shell ran. These are recorded pre-write construction/transport changes, not observed artifact repair. Run 02's approved packet read also failed during deny-read ACL setup and was retried; that failure does not prove a functioning capability boundary.

All five use the read-only dependency locator and bundled Python execution plumbing. PATH Python, absent library, cache/directory and encoding failures are retained in call/output receipts. No installation or upgrade command is observed. Runtime imports and tool internals can read installed libraries/configuration or touch execution caches without separately enumerating them in native logs. They are disclosed plumbing limits, rather than evidence of additional adventure authoring sources.

Original preserved pair receipts, **metadata only**:

| Run | Candidate bytes / raw SHA-256 | Report bytes / raw SHA-256 |
| --- | --- | --- |
| 01 | 400308 / `6eb67f1bcadfe19316fee8ec3e90ca54e165deb25be70b0cf62ac49d8a6fbdac` | 20553 / `09261cfee374dd985db29f119519c9e65ff506be52169807eb8febf79d781d43` |
| 02 | 305630 / `1c0e0a6c30c99f07a3dc7efcf44e02aa713e052c84137d2d0b339a66bc05de31` | 21705 / `d0efa282037c46cf5ac53e049c4bef9d549dca54b95277ce2550b7a2a63580e7` |
| 03 | 317166 / `f6db6740db0a93e9ca8500cb00f0a3714629becc56c952d16158e43148d94f15` | 22253 / `e9db98d292240fcf559f816af12d7035c0f5bb4f84b2eaed84ebd5bcfd00738d` |
| 04 | 402843 / `061953b82e294da3137badc793d9a90f7dbeb1e8c9194bfbc9183f5ccb75c427` | 21756 / `f7194b857ddc4ed046de5dc6b09b5bf059f53989ba15a7d2dd9cb9fa8b113f6f` |
| 05 | 344278 / `9d8211b0a11047aee480e7b7d02135936d61b44264e00c1f8086610349985fc9` | 17620 / `807f885386f28c411e17f0ab988e006bb2fb3372a3d8d3adc70de980736de629` |

## Interpretation and closeout

The intended boundary was source-only generation with a procedural read allowlist and two initial writes. Observed calls support that boundary with the qualifications above. They do **not** establish hard capability isolation: broad tools, automatic repository instructions, runtime plumbing and encrypted context remain outside that claim. No observed forbidden read is evidence of no such read in the inspected records, not a proof that every capability or unseen instruction was inaccessible.

Local closeout is limited to input/hash preservation, JSON receipt consistency, whitespace, relative-link/anchor and three-file diff checks. Actions polling/reruns and CI claims were explicitly waived/disabled. No hosted green or CI URL is supplied. Source semantics, static validation, full composition and runtime acceptance remain separate work; later evaluation cannot retroactively close the encrypted-prompt or truncated-exposure evidence gaps.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
