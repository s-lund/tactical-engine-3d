# BM30a botanical procedure-v6 packet preparation

This is an additive, unexecuted public packet for a later five-context
source-only release. It preserves every procedure-v5 source byte and the
canonical raw PDF, adds the exact approved Guide6 as one InputSource, and updates
public control paths/prompts for five new initial procedure-v6 runs. No generator
has started, candidate has been written, or acceptance result has been produced.

## Assigned scope and provenance

- Exact base: `e536191f7758fdfd952b60e060c5dbd8d89b0a1a`.
- Branch: `codex/blackmarsh-botanical-packet-v6`.
- Assigned checkout reused: `tmp/blackmarsh-parallel/botanical-guidance-v6`.
- Writer: delegated Codex `botanical_guidance_v6` agent under the packet
  preparation assignment; no separate model identity was exposed.
- Static/editorial review: same worker, separate pass. Root independently
  reviews the exact packet and prepares withheld expectations; this record does
  not claim that review, freeze or publication has happened.
- Tracked writes: public `imports/botanical-v6/` packet/control files only,
  this record, and the unique
  [prompt](../../../prompts/2026-10-06-blackmarsh-botanical-packet-v6.md)/
  [learning](../../../learnings/2026-10-06-blackmarsh-botanical-packet-v6.md) records.
  No trial, candidate, report, result, private material or Main file was written.

Public inputs were the approved v5
[generation inputs](imports/botanical-v5/generation-inputs.json),
[validator contract](imports/botanical-v5/validator-contract.json),
[procedure](imports/botanical-v5/procedure-v5.json),
[freeze receipt](imports/botanical-v5/freeze-receipt.json) and their public packet,
plus the approved [Guide6](../../adventure-candidates/authoring-guide-candidate-v8-botanical-v6.md).
Referenced coordinator dependencies, runtime interfaces, historic helper
receipts, candidate prose and private expectations were not dereferenced.
Workflow rules/skill scope were already read for the preceding guidance task;
the public packet parser/settings procedure was inspected here. This work
authors no playable adventure or player-facing catalog text.

## Exact source-byte preservation

The prior raw freeze pins describe published Git bytes. Several Windows working
copies have CRLF and different raw hashes. The new packet selects exact blobs
from the assigned published base; it does not normalize or edit source content.
Before copying each of the 38 prior texts, the worker checked its blob bytes and
raw SHA-256 against the prior freeze receipt, and its LF SHA-256 against the v5
InputSource row. Every source passes both checks. Materialized CRLF hashes and
original Git producer/blob identities are retained separately in ignored
evidence. All historical files remain untouched.

The sole extra row is `candidate8_botanical_procedure_v6_guide`, copied from the
approved guidance commit. It has raw/LF SHA-256
`8d1d4294c5ba13500b36d63b06204771faf6f530f23a05b66f006c652b9b60c5`
and Git blob `78ef68d194cb0e1d9c92821d3d097adbb11f7283`.
Guide5 remains among the 38 inherited texts. Guide6 changes representation
guidance only; manuscripts, contracts, schema, catalog, facts, conditions,
geometry, clocks, rewards and dependencies are unchanged.

The separately pinned canonical PDF is exactly 5,953,304 bytes, raw SHA-256
`cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`,
Git blob `6ee9d9754033433cb437233e232afb14213d997a`. It is never an LF
InputSource member. The worker copied/hashed its raw bytes without parsing it.

## Public controls and activation boundary

The new [generation-inputs.json](imports/botanical-v6/generation-inputs.json)
declares exactly 39 text inputs and one raw PDF. The
[validator-contract.json](imports/botanical-v6/validator-contract.json) retains
the original 34 executable and 16 coordinator dependency pin rows exactly, with
the original executable commit `84c1776033e27f4564b8db5c4947d1f23edda8ec`
and tree `a8383a4760f4091300ea657dff1158caf82cc0d7`.
Those arrays are historical declarations, not current installed-check evidence.
Their referenced files were not read or checked in this preparation. Current
runtime/player joins are separately labelled pending.

The new [procedure-v6.json](imports/botanical-v6/procedure-v6.json) declares five
new no-history contexts, ten exact planned output paths, a truthful source-only
prompt and the inherited typed CLI template, all unexecuted. No model identity,
fresh outcome, success or capability isolation is fabricated. Guide examples
remain fictional wire illustrations; code/provenance links authorize no extra
generator reads. Public controls/coordinator metadata do not belong to the
generator's source allowlist beyond the exact source rows, binary reference,
verbatim task and its own output paths.

The file named [freeze-receipt.json](imports/botanical-v6/freeze-receipt.json) is a
prepared inventory, explicitly pending activation. Its 44 inventory entries
cover 39 texts, the PDF, coordinator packet metadata and three public controls;
the receipt itself is excluded to avoid a self-hash. There are 45 packet/control
files in the import directory in total. Catalog asset/profile counts are copied
from preserved public metadata (206/eight), not a new catalog-loader result.

Independent public final-byte review, the separately withheld expectation
freeze, installed source/schema/original-pin checks, exact publication and
explicit Root dispatch are all pending. No schema/validator/backend import,
test, root Verify, server, browser, Actions or PR was run. Actions remain waived.
Current-runtime composition, source fidelity, persistence, inspected presentation
and earned-player acceptance remain distinct later gates.

## Precise proposed generator read allowlist

The following 39 text paths, plus the one PDF path below, are the complete
proposed source allowlist. Their IDs and LF pins are verbatim new-generation
membership; no control JSON or coordinator packet metadata is added to it.

<!-- source-allowlist-start -->
| Source ID | Proposed exact read path | SHA-256 LF |
| --- | --- | --- |
| `botanical_manuscript` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventures/blackmarsh/BOTANICAL.md` | `c258110caa464fbbb58d954c1c201b19d8c1f16582e4fdcc65fd183d2e30c8a0` |
| `botanical_contracts` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md` | `3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e` |
| `botanical_text_catalog` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/content/text/blackmarsh_botanical.yaml` | `615f67bfe9c1f9ae255a26d7de52423d191aa7674b74b7ae08eeed1a51968c57` |
| `botanical_writing_brief` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/writing/blackmarsh-botanical.md` | `e20209b54655014b25b688102765968ebc31b7ba6c0b425ff7f662f8f38ead09` |
| `candidate_base_contract` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates.md` | `4c998a6aa70a1feecf52cd2a437aba5a744d94249faa54d8d8e109fb029c9009` |
| `candidate_v2_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-v2.md` | `c2251795ec29e0b5774fa65080d34e3d05c1aa01812375c8624026f749663c4b` |
| `candidate_v3_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-v3.md` | `7479e0f6dc20ee53cf6011ca9bf9affbce163f91485938023de1c29a34434a06` |
| `candidate_v4_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-v4.md` | `b273e0e0c66b6b6a0b6ee611422dca8b24ba8862aa7ad823d05b0d688875c0da` |
| `candidate_v5_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-v5.md` | `aba77d02a8dfa962a6e97c9976bbb1f9eb4fa6ca10c2699c950b5df5f79a7052` |
| `candidate_semantic_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-v6.md` | `aba074aabc0116480de417f55ea76648259c7a33ee728e75b2d06d672b41735b` |
| `candidate_v6_contract` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates-v6-bm26b.md` | `8b18cd203a1c75a6e6d773800bcd92ee80926082b864352897fb085fd613dd7e` |
| `candidate_v6_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-candidate-v6-bm26b.md` | `24a23dbbae65eb0b75ba9a130248f06be5c914b776e2d00ef68ac67bde48ec2d` |
| `candidate_v6_schema` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/v6.schema.json` | `7a1934c5dd1f4527f40499cc8c3858b4eb4cec574fba9dafdeb619aecb5efb74` |
| `hero_operation_intent_schema` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/v6-hero-operation-intent.schema.json` | `f5de965b5d74af149d3f96058707ca52c450ac4641db6ffd2f5dad5f26c5fbf5` |
| `operation_settlement_schema` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/v6-operation-settlement.schema.json` | `d8eef556baaa7fb05fc1464d376d28513718afcf8f62d39e7fa52ee6554a1c0a` |
| `canonical_parser_procedure` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/.agents/skills/story-to-game/parser.md` | `f13f66c3a8137e143d6d3994d96ce8ce01ed38362af7b2f6ab36427e1c97df1b` |
| `canonical_setting_procedure` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/.agents/skills/story-to-game/settings.md` | `3ff544e0b05f44f658dfff3c03898bb9822bbfe54cf01df11cc089f26baf06bc` |
| `rules_readme` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/rules/README.md` | `d9b16be4447dd0aa53e5a7e56b2a9b591c2b07868ac209bf2aa615c1af03d14d` |
| `license_notice` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/NOTICE` | `cb3e26eba778b487b92d213a18c1474d98b72ad678c088d6633955a17621a4bf` |
| `botanical_additive_authoring_mapping` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V3.md` | `0f72443b21b2d4595af293649b347682e42af7a7f605fd2f4319a2ad32e344fc` |
| `botanical_additive_text_supplement` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/content/text/supplements/blackmarsh_botanical_authoring_v3.yaml` | `c18c7a42de3e712c4275ce1f1f40388dc836ecf6507e11cd5b60ac6a9bcf1258` |
| `botanical_additive_writing_record` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/writing/blackmarsh-botanical-authoring-v3.md` | `6adf6ba159dd5c1c1623de6a8caf282ce86ca80dc594ec8ba538f7f268ad1e23` |
| `candidate_v7_contract` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates-v7-bm30a.md` | `adab8efffc68839676bbd8c8ee5e0d911d173905b093d808eee6e7bdfabf6df5` |
| `candidate_v7_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-candidate-v7-bm30a.md` | `542da9d4155e60d47b6bf444871a31acbcfaf14706a6d80cfdfeb623cbef3fca` |
| `candidate_v7_schema` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/v7.schema.json` | `81462a5540d74c9794eec50b3df6ae6ff9edf2a94fd475204dc8865cd388d68e` |
| `botanical_authoring_v4` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V4.md` | `a2b0928bdc3223b41dc3c059f35bdb1eaa6da841b2553b5f93cddf635aeeed11` |
| `botanical_text_supplement_v4` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/content/text/supplements/blackmarsh_botanical_authoring_v4.yaml` | `a9d4de5ddc6399f015b9526c7ddd52e8526de61664d160919e82ca090bbb17c3` |
| `botanical_writing_brief_v4` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/writing/blackmarsh-botanical-authoring-v4.md` | `ca44be0f605dac0730d9a7f49474ed640ee415d0987a192cdb45a36933319ac7` |
| `botanical_authoring_v5` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V5.md` | `fd136481a4df82844f632881bf7851eff8952b986fb58dffd28eb182e2956c9e` |
| `botanical_authoring_v6` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V6.md` | `63e22e7935a53f7a4b49e89e5038331e41fd2f06a3169e3ec39742b2faad05df` |
| `candidate8_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-candidate-v8.md` | `5292a53e92661afae4f07a6e10822ee29a790420483003d5db53720ec5a0105d` |
| `candidate8_schema` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/v8.schema.json` | `5bc703397123b58923b12eedaeaaad5dcb936cc8a5718bc3ea797533e04041ac` |
| `botanical_solid_top_support_v1` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventures/blackmarsh/BOTANICAL_SUPPORT_V1.md` | `22e874a83d3b7c4ec7dee6538d07c68bcce9f25a61336e5173f1cd0f89904748` |
| `botanical_authoring_v7` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V7.md` | `fd91b7b44dc6de6ee0cbe02cdf97e057c228145a4fe2b625face5feee9b91d6e` |
| `botanical_neutral_text_supplement` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/content/text/supplements/blackmarsh_botanical_neutral.yaml` | `a69cad2407a327ed016238f3b73b3faeff88672e623e5ec478d15a11b869cf7d` |
| `botanical_neutral_writing_review` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/writing/blackmarsh-botanical-neutral.md` | `6a65e2e0d4ad3914898051466a08e662c2b370e90c544b9e120b669475a5d5da` |
| `candidate8_botanical_procedure_v5_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v5.md` | `3aa36cc2eafab741f7e3177e9bc9cf6cb49a39b6e62996001ffdfed598a6207f` |
| `botanical_design` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventures/blackmarsh/BOTANICAL_DESIGN.md` | `75110db1e4e50a62f39384546dcd9d58e10f93da79c146ce1c1e49688cd2d72c` |
| `candidate8_botanical_procedure_v6_guide` | `docs/adventures/blackmarsh/imports/botanical-v6/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v6.md` | `8d1d4294c5ba13500b36d63b06204771faf6f530f23a05b66f006c652b9b60c5` |
<!-- source-allowlist-end -->

Binary-only read: `docs/adventures/blackmarsh/imports/botanical-v6/packet/rules/SRD_CC_v5.2.pdf`,
with the raw pin/bytes/blob above. Planned initial write paths are precisely
`imports/botanical-v6/trials/procedure-v6/run-01` through `run-05`, each with only
`candidate.yaml` and `generation-report.md`; the full repository-relative paths
are declared individually in procedure-v6.json. No trial directory exists yet.

## Review evidence

Ignored evidence lives in `tmp/blackmarsh-packet-v6-review/` in the assigned
checkout: `before.json`, `source-copy-receipt.json`, `binary-copy-receipt.json`,
`packet-inventory.json`, `after.json`, `static-checks.json`,
`link-review.json`, `review-manifest.json` and `whole-review.diff`.
The builder/check scripts are also ignored. They distinguish exact published
bytes from materialized CRLF and retain actual producer commits/blob IDs.

Static JSON/path/count/hash/scope checks compare 38 old plus one new source row,
the raw PDF, all original executable/dependency pin values, prompt UTF-8 digest,
planned run paths, pending statuses, inventory hashes and exact tracked ownership.
Local links in new preparation/log documents are checked. Links in immutable
packet sources are classified against the explicit read allowlist without
following outside targets; inherited provenance/code pointers do not extend
generator scope. Broken inherited source links, if present, remain recorded
without rewriting frozen source bytes.

<!-- controls-hashes-start -->
| Prepared control | Bytes | SHA-256 raw/LF |
| --- | --- | --- |
| `docs/adventures/blackmarsh/imports/botanical-v6/generation-inputs.json` | 14939 | `c37be1100ed379aca9f28baddacfc6a342503ccc08b08501fff434461033ef49` |
| `docs/adventures/blackmarsh/imports/botanical-v6/validator-contract.json` | 17228 | `e099037fb3e6bcc8633ece168f2bda758f791efc05b590b2bf89f17815e7cd59` |
| `docs/adventures/blackmarsh/imports/botanical-v6/procedure-v6.json` | 40855 | `c5d503161e7381e28d5cee82c7d43e91ff36ef9152d2e1f653c5db32ba3edab6` |
| `docs/adventures/blackmarsh/imports/botanical-v6/packet/frozen-source-metadata.json` | 70301 | `b83ac4a233da97b6652835c5a9b1adb3abfb51fb20e4b121586f9ae6354ac504` |
| `docs/adventures/blackmarsh/imports/botanical-v6/freeze-receipt.json` | 14935 | `b9c535fdfd77f70dcf7ed88d46c54ff42e25e72fbb844f7e516c28605e7dd2a7` |
<!-- controls-hashes-end -->

Root must review the exact bytes, independently freeze withheld expectations,
perform the separately authorized installed checks and publish/release the
packet before starting fresh generators. Earlier acceptance or this preparation
cannot release a current runtime/player gate. Historical artifacts stay intact.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
