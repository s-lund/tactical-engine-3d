# BM30a botanical procedure-v4 access audit

Independent procedural review, 5 October 2026, by
`/root/botanical_v4_access_audit`. Checkout base:
`6c7d1ddec93b2af0f2d3d02daf835d5f397dae31`; branch:
`codex/blackmarsh-botanical-v4-access-audit`. Root is reviewer and integrator.
The same auditor wrote and editorially reviewed this record in separate passes.

**Disposition: preservation and observed access are documented, with material
qualifications; this is not an unconditional source-only clearance.** All five
initial runs completed, and all ten preserved output byte identities match.
No prohibited generator-initiated authoring read, candidate evaluation, readback
or replacement was observed. Exact plaintext dispatch cannot be independently
verified from the encrypted native message payloads. Automatic repository
instructions were present outside the declared packet/control metadata. Two
runs also lack observable reads of every listed text-source path. Root must
adjudicate these findings before deciding the next G2 gate; this audit neither
accepts nor semantically rejects any candidate.

## Frozen evidence and boundary

The [four public controls and procedure](imports/botanical-v4/procedure-v4.json),
[freeze receipt](imports/botanical-v4/freeze-receipt.json) and
[final packet review](BM30A_PACKET_V4_FINAL_REVIEW.md) were read before auditing.
The public receipt's 38 inventory rows match actual lengths and raw SHA-256
digests: 33 text sources, one binary PDF and four controls. The separate receipt
is excluded from that inventory. Its canonical inventory digest remains
`3d96f2fdfa0a9ddb4e07d151adcaf1015d044b3430f7e199a5ddf8915efa2655`.
The controls retain Candidate8, procedure version 4 and executable pin
`84c1776033e27f4564b8db5c4947d1f23edda8ec`. No engine code or verifier was run.

The immutable auditor input manifest is
`5f8e79d0b9cd031f3db650cd082d2f34befaaba060e1589dc6ba04e10774c799`.
All 32 files, totaling 24,304,618 bytes, matched their frozen lengths and raw
hashes before inspection and again at closeout. They include complete native
initial JSONL records, controls, preservation records and prepared task metadata
for five runs, plus ten literal parent dispatch/result event lines and extraction
provenance. The extraction is 20,247 bytes, SHA-256
`c44dd7691e9ee03b41cccde56141ac845d159c71bff29f928284d9013a4643e2`.
Each line independently matches its extraction-provenance hash.

Root subsequently released ten literal raw files for **byte-only** verification.
Their `inputs-raw-v2/manifest.json` digest is
`d2751d5ebf0bbca76d5751c4b4d776e3bf19f342f5a504e751b8746427b37a31`.
All ten files, totaling 1,441,871 bytes, match that manifest and the original
five preservation records. No preserved candidate/report file was decoded,
parsed or evaluated. The empty `inputs-raw-v1` preparation directory is retained after
Root's shell-quoting failure before any copy; it is not artifact evidence.

Root retains the full parent transcript: 228,130,982 bytes, reported SHA-256
`a51702f136a2e75e388d3209550095e72a9d267b58a12b9e1704042d9fae86ea`.
This auditor did not read or independently rehash it. The released ten lines
prove the bounded native dispatch/result observations below; they do not prove
the rest of the parent's preservation/evaluation chronology. Root's statement
that all five were preserved before any candidate/report evaluation remains a
coordinator assertion, consistent with the five preservation records. This
audit performed no semantic evaluation.

## Actual initialization and dispatch

The ten parent lines are complete original native JSONL events, not reconstructed
plaintext. Dispatch/result parent line pairs are **23885/23888**, **24247/24250**,
**24432/24435**, **24638/24641** and **24718/24721**, in run order. They show five
distinct task names, `fork_turns: none`, no model or reasoning override, and the
corresponding successful spawn results. Each parent's encrypted message token
exactly equals its child's initial native NEW_TASK token at child line 10.
There is one initial agent-message record in each transcript and no subsequent
feedback message during the captured initial turn.

**Exact task-text limit:** each native dispatch `message` is an encrypted
3,020-character token. The child payload is also encrypted. The separate
2,172-byte `actual-dispatch-prompt.txt` is prepared plaintext; no released
native record binds its plaintext bytes to the encrypted token. It cannot be
promoted into proof of the exact native task. Conversely, each actual first
control-read result matches the supplied `generator-control.json` JSON, whose
verbatim task matches the frozen public prompt, SHA-256
`805628f39511e3c10a5881097aaf6d92d6573962f44893bd05707f0a875cab6a`.
All 33 source rows, the separate binary reference and assigned write paths
match the public procedure; each read allowlist adds only its own control path.

Native line 8 records **gpt-6.1-sol**, `effort: xhigh`, `summary: detailed`, and
default collaboration mode with nested `reasoning_effort: xhigh` for every run.
Temperature, top-p and seed are unobserved. Run 01 has one automatic compaction
at line 301 and a second unchanged turn-context record at line 303; it remains
the same initial turn. Native startup CWD is the shared repository, with the
shared branch and commit metadata (`bc696f63...` for runs 01-03; `6c7d1dde...`
for 04-05). All 253 captured command-completion events use the assigned worker
checkout as CWD. Startup metadata is not a worker-branch verification.

**Automatic context qualification:** native lines 3-7 in every run contain
app/skill instructions, agent coordination instructions, the full repository
AGENTS.md and environment context. The injected AGENTS.md equals this checkout's
22,695-character LF-normalized document. The combined user instruction/environment
text is 24,570 characters, SHA-256 UTF-8
`d2c0313fe47ef61a06a1c6d7f276ee8a8221fc1ac8a8ee8996e44e73caa1d233`.
It includes engine capabilities and REST policy, existing adventure/portrait
identities (including Kessel and burial skeleton), movement/placement/deployment
contracts, repository paths and workflow requirements. The environment exposes
shared workspace permissions and root CWD; the app context includes the skills
catalog and its filesystem locations. This is concrete additional context,
even though no generator tool opened AGENTS.md or those external links.

The frozen procedure permits only exact source rows, binary/task/output metadata
and observed settings, and forbids “Any other repository path/link target” and
coordinator/sibling history. The prepared dispatch additionally forbids inspecting
other instructions/skills/AGENTS. `fork_turns: none` is observed, but it did not
remove this automatic repository context. Therefore “only packet/control content
was supplied” is not supported literally. No oracle, evaluator, prior candidate
or parent conversation content was identified in the readable initialization
material; encrypted content prevents an exhaustive plaintext-context claim.

## Five-run access and completion findings

Counts refer to canonical native tool-call records, not duplicated lifecycle
notifications. Successful text-path coverage means an observed read touched that
listed path; it does not certify that every byte was displayed to the model.
Several large tool outputs were truncated or selectively displayed.

| Run | Native lines / tool calls / command completion events | Approved text paths / PDF | Initial output evidence |
| --- | --- | --- | --- |
| 01 | 311 / 33 / 52 | 33/33; PDF read | Final writer call/result 295/298; task_complete 311. A too-long command failed before process creation (230/233); the first stdin writer then failed at candidate open because the directory was absent (265/268), before writing. After directory creation, both files were created with mode `x` once. |
| 02 | 258 / 27 / 55 | 33/33; PDF read | Both files added by one apply_patch call/result 247/250; task_complete 258. No initial-artifact write retry. |
| 03 | 332 / 35 / 56 | 31/33; PDF read | No observable read of `v6.schema.json` or `v7.schema.json`. Candidate8 schema/guide were directly read. Combined shell writer failed before process creation (308/311); both files were then added by apply_patch (321/324); task_complete 332. |
| 04 | 283 / 30 / 52 | 33/33; PDF read | Both files added by one apply_patch call/result 272/275; task_complete 283. Older schemas were read through selected tail sections. |
| 05 | 270 / 28 / 38 | 29/33; PDF read | No observable read of the v6/v7 schemas or the two v6 operation schemas. Candidate8 schema/guide were directly read. An exec script failed to parse (195/197), a long command failed before process creation (210/213), and initial interactive setup failed importing `yaml` (225/227). The final stdin writer created both files once (259/262); task_complete 270. |

The exact public generator prompt says to use the frozen approved source texts
and read the required schema/guide directly; it does not separately say “read
every older schema.” The [final review's description](BM30A_PACKET_V4_FINAL_REVIEW.md#fresh-generation-and-preservation-procedure)
says each generator reads exactly the 33 released texts. The observed 31/33 and
29/33 coverage does not establish that stronger description. This is a read-coverage
finding, not a candidate-fidelity finding; no missing path was silently supplied.

Every observed explicit authoring read targets released packet text, its canonical
PDF or the run's own control. Source schema/catalog inspection and in-memory
serialization are distinct from parsing or validating a candidate. Four workers
used `load_workspace_dependencies` to locate the bundled runtime (01:96,
02:124, 04:142, 05:107). Run 03 attempted the existing repository Python
interpreter at call 131; that command failed. Its successful PDF reader used
PowerShell raw-byte/stream decoding of the approved PDF only.

Failed reader/runtime attempts include unavailable `python`/`py`/`pdftotext`,
missing `fitz`/`yaml`, encoding errors and uv-cache failures. Run 04's
`uv run --no-project --with pypdf --with pyyaml` attempt (128/130) failed at the
cache before executing the reader; no successful dependency installation is
observed. Library/runtime discovery is additional tool metadata, not additional
adventure source. The transcript is tool/process evidence, not OS-level file-open
telemetry; implicit runtime loads are not comprehensively enumerated.

No observed tool call reads repository implementation, tests, unapproved examples,
other candidates, private expectations or evaluation feedback. None performs
candidate parsing, schema/static/composition/runtime checks, browser/service work,
Git operations, nested-agent dispatch or outbound messaging. There is no observed
initial-file readback, successful second write or evaluator-triggered repair.
Failed preparation before any file write is retained as such, not relabeled as a
successful generation or omitted from the record.

## Literal preservation identities

All hashes below are raw SHA-256. Transcript hashes were independently checked
against actual supplied JSONL bytes; candidate/report hashes were independently
checked against literal `inputs-raw-v2` bytes without decoding them.

| Run | Native transcript bytes / SHA-256 | Candidate bytes / SHA-256 | Report bytes / SHA-256 |
| --- | --- | --- | --- |
| 01 | 4,498,377 / `f09e370b9ab815354110b0f331b0f1f787df83b6c8b804f1c0967c577c66623b` | 271,856 / `e8b50c244ac0bfccffadbd18f465d7c2583a9931f281d031f276661d2ae6ea7d` | 12,126 / `6108f4432f87126214ef4f31af96d28a7bb9a864773b273d47740f2c9929fcf9` |
| 02 | 4,191,541 / `c59e4d1f253724ca97c3c7d60148b6d9059b6fe403574129000e258746d9751d` | 212,876 / `2352c72566da79362ca088fca14abb74208e1a80ced7529a9046108b46c13fbd` | 10,138 / `a02eb67a4b2d1ffe5f8147d68f5a531e926974ce77e82d0704cab329876cd777` |
| 03 | 6,897,729 / `1b4087f099a60d69b4086d22b91370ff6511851808e227c1e2c73c2a61e9645e` | 375,701 / `d626cdccdcc5af50c273d3a3efa513fd0bc78998317cf3a567275bffce1f96ae` | 9,719 / `88bb2f866ee1d7f69e22f2e062fd7a210b912572d360b9a09578fdf2617d54a0` |
| 04 | 4,267,446 / `6265228b34137af414a1a6f9a85278f61f13815cd9d829bee50881b57cec27ef` | 258,806 / `9a78ab021b5dce446b19fbe15e882b620379338bcce2e7a3317406908e854f6f` | 11,782 / `dbd2d113ac9d4661fb7dca9222963f3bfaf22b63a4f0d9c815692b999bb79967` |
| 05 | 4,329,277 / `4df2b10a457892f54f1c21fa703842f578768628bcf2ec26f6d8bc5d8e116400` | 267,176 / `cc31328435177cd76110e8e673c9495a1bce77f8a79289275e204ff9b2c2723e` | 11,691 / `de6a7474b955541dc49f11c99958ba80f40f0f85d9e6a3e4142465277d869936` |

Each preservation record follows its captured native task_complete timestamp.
Recorded preservation UTC times are 05:12:33.493084, 05:23:55.470524,
05:45:15.034155, 05:51:55.226459 and 06:22:42.765595 on 5 October 2026.
All were already preserved before this auditor's first input verification at
16:38:12.9437491 UTC. Source-packet publication `c1339c56...` is identified in
the coordinator records; generator startup Git metadata is a different shared
checkout observation. Run 05's reported unchanged publication
`602afcffd13c875a7dc74b60f303c58cb98c873b` is publication, not acceptance.

## Proceed scope and remaining decision

Root may review these procedural findings and their supporting native events.
This report rejects an **unqualified** claim that the released records prove
exact plaintext dispatch, packet-only initialization, complete 33-path reading
in all five runs, or hard access isolation. It does not infer unauthorized
candidate authorship solely from automatic governance context or an unread
older schema. Root must record the next-gate disposition against the unchanged
frozen procedure and these qualifications before treating this set as eligible
for G2 evaluation. No frozen control, source, raw output or expectation was changed.

If Root permits evaluation, only the ten unchanged initial artifacts identified
above can enter the prescribed schema/static, composition, independent source
and runtime gates. If Root rejects procedural eligibility, retain these runs
and findings; any successor follows the frozen new-version/five-new-context
policy. This audit supplies no candidate pass/fail, registration, G3-G5, BM33,
earned-player journey or general C5 acceptance evidence.

Detailed tool call/result references, all 253 command-event records, source-path
matrix, initialization/settings, literal parent-line verification and raw/input
hash receipts remain in ignored `tmp/access-audit-v1/` in this audit checkout.
Local checks cover the two-document diff, links/anchors, whitespace and unchanged
frozen hashes. No backend verifier, browser, services, Actions or PR was used.
GitHub Actions is explicitly waived and disabled because the user's included
minutes are exhausted; no hosted-green result is claimed. The
[prompt record](../../../prompts/2026-10-05-blackmarsh-botanical-v4-access-audit.md)
retains the authorized scope and method.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
