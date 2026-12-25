# BM26b — botanical packet revision 7 preparation

Prepared at `c13890610bebfc864b95459889f035a550cd0605` on
`codex/blackmarsh-botanical-packet-v7`. This is a public source/control preparation
for Root's exact-byte review. Publication is held. It releases no G2 gate,
authorizes no trials and certifies no candidate, runtime or player journey.

The [v7 input manifest](imports/botanical-v7/generation-inputs.json) contains 40
text InputSource rows. The first 39 retain the
[v6 manifest's](imports/botanical-v6/generation-inputs.json) ordered IDs, LF digests
and raw Git content. Their literal paths name their new v7 packet copies. Source40
is `candidate8_botanical_procedure_v7_guide`, the exact published
[Guide7](../../adventure-candidates/authoring-guide-candidate-v8-botanical-v7.md#literal-frozen-inputsource-provenance),
copied as one additional source. Guide5 and Guide6 remain included unchanged.
Every released row in the manifest, procedure and generator read list uses its
whole repository-relative POSIX packet path.

Guide7 clarifies only literal `(id, path, sha256_lf)` provenance, including a
frozen-packet prefix; it distinguishes that value from an original authoring path,
basename and working-directory-relative location. LF normalization applies to the
UTF-8 digest, not path strings. The existing CLI compares the path/digest pair set
and row count; preserving released Source IDs is a separate authoring requirement.
The preparation worker inspected the approved public CLI scripts as text only.
No schema, validator, source fact, geometry, condition, clock, reward or gameplay
permission changes here.

The [v7 contract](imports/botanical-v7/validator-contract.json) preserves the
original 34 executable and 16 coordinator dependency rows, in order and with every
field unchanged. Executable commit
`84c1776033e27f4564b8db5c4947d1f23edda8ec` and tree
`a8383a4760f4091300ea657dff1158caf82cc0d7` remain the original declarations;
this task does not install or certify them. Dependency bodies were not read.

The [v7 procedure](imports/botanical-v7/procedure-v7.json) retains five new
`fork_turns:none` contexts, Root-controlled scheduling/model selection, initial
artifact/transcript retention, no output validation or feedback to generators,
and the existing assigned artifact scope. Only the version, paths, source count,
Guide7 description and narrow literal-triple instruction change. Technical
continuation policy and actual dispatch remain Root's release responsibility;
this preparation adds no continuation, permission or tool-availability claim.
All old packets, controls and rejected sets remain untouched.

The [freeze receipt](imports/botanical-v7/freeze-receipt.json) derives 45 inventory
rows: 40 text sources, one raw PDF, one coordinator-only frozen-source metadata
file and three other controls. The receipt is excluded from its own inventory,
giving 46 public packet/control files in total. The 42 files beneath `packet/`
include those 40 text sources, PDF and metadata. Raw-byte digests inventory every
file. Text LF digests are checked separately; source bytes are copied from Git
without rewriting newlines. The PDF retains raw SHA256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`,
5,953,304 bytes and Git blob `6ee9d9754033433cb437233e232afb14213d997a`.

Guide7 retains raw/LF SHA256
`f833099e0d3808ac9ebda5a6e383a187585db4e3a04d14296742dab572dada60`,
25,704 bytes and Git blob `ed4e9433da4c2186831e341f88c7732334a8d3a5`.
The receipt explicitly specifies its inventory serialization; the inventory
SHA256 is `eb9000efcd08c4dd789c4fdc861927b21121815a9a90e50ea6e93411ec82c9b8`.
Separate ignored preparation receipts record the exact readset and full control
diff for Root; they are preparation evidence outside generator scope.

Writer and same-agent editorial/contract reviewer: delegated Codex
`botanical_packet_v7`. Root's independent final-byte review remains pending.
The review covers source identity, literal paths, pin-array equality, five exact
run prompts and tool argument lists, noncircular inventory and withheld-material
boundaries. All 313 static preparation assertions passed, including 10 local
documentation links and the Guide7 heading anchor, unchanged inherited guide link
targets, and per-file Git whitespace checks for all 49 new files. No tracked
existing file changed; `git diff --check` passed. The ignored readset lists 62
approved public source/control/instruction/static-script paths with raw Git pins.
These results are source/control metadata checks. No project imports, validator
CLI, tests, generation, candidate review, browser, backend, commit, push, PR or
Actions run was performed. Hosted Actions remain waived/disabled under the
inherited controls; no hosted pass is claimed.

Before generation, Root must independently complete the actual public-byte
review, separately withheld expectation freeze and chronology, installed
source/schema/executable checks, exact publication and explicit dispatch.
Private evaluator material remains separate and withheld; this public packet
adds no private body, path or digest. Original runtime/player joins remain
pending and are outside this source preparation.

Reproduction brief: [prompt](../../../prompts/2026-10-16-blackmarsh-botanical-packet-v7.md).
Provenance lesson: [learning](../../../learnings/2026-10-16-blackmarsh-botanical-packet-v7.md).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
