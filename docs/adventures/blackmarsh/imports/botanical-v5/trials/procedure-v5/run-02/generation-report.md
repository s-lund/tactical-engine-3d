# Botanical procedure-v5 run-02: initial generation report

This report accompanies one initial source-only Candidate8. The candidate and this report were authored in this task and each is being written once. They have not been read back, parsed, loaded into a candidate consumer, tested, evaluated or repaired. No commit or push was performed. Preservation of the original bytes and the actual native access transcript belongs to the coordinator.

## Assignment and visible settings

Assigned checkout: `C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v5-02`.

The task metadata supplied branch `codex/blackmarsh-botanical-import-v5-02` and published base `a439e13150a57760578e3a7fe9215689897c6742`. I did not inspect Git state or history to verify these supplied values.

The automatic instructions identify this assistant as Codex, based on GPT-6. No exact served model identifier, sampling temperature, seed, token budget, reasoning-effort setting or deployment configuration was visible to me. I did not select an override and cannot certify an unexposed setting. This was one authoring agent; no subagents or independent generation reviewer were used. No evaluator feedback was requested or received.

This context began with the coordinator's task metadata rather than a fork of parent conversation history. A task-local compaction summary was subsequently supplied by the environment, and the in-memory draft continued across that compaction. This report is a disclosure of access and limits, not a reconstructed transcript or a substitute for the actual native JSONL.

## Automatic instructions and access boundary

The environment automatically supplied system/API-assistant instructions; developer instructions identifying Codex and describing available tools, tool discovery, skills, Windows command safety, editing, collaboration and reporting; desktop-app context; permission/sandbox metadata; and the user-provided repository AGENTS instructions and environment information. The latter includes instructions normally to read PLAN, applicable rules and skills, use repository workflows and checks, and perform runtime/browser verification. Those were visible automatically, but I did not open repository AGENTS, PLAN, rules, skills or linked instructions outside the approved source packet. The narrower source-only assignment governed this generation and expressly forbade those reads and candidate checks.

The visible tool catalog included broad shell, browser, web, collaboration and other capabilities. I did not establish hard technical capability isolation and make no claim that the tool catalog or shell could access only the approved packet. I followed a procedural read allowlist. No browser, web, external service, sibling task, evaluator, dependency candidate, implementation code, example, test, previous trial or Git history was accessed for authoring.

The approved packet itself includes parser/settings procedure documents and JSON schemas. They were read as sources; their links were not followed outside the allowlist, and no checker or implementation referenced by them was loaded or run.

## Actual tool and source access

I read `tmp/source-only-generator-control/run-02.json` in the assigned checkout with literal PowerShell file access and deserialized that task metadata. Source authoring reads were limited to the 38 rows below and the separately supplied canonical PDF. Their paths and LF digests in Candidate.sources are the supplied frozen metadata values; I did not independently recompute all source hashes.

`functions.exec` orchestrated tool calls and retained the authored draft in memory. `exec_command` performed literal PowerShell `Get-Content`, line/chunk reads, `Select-String`, and a source-only `rg` search of approved catalogs. All shell operations used the assigned checkout. Source JSON schemas were deserialized with PowerShell `ConvertFrom-Json` and shown with `ConvertTo-Json`, including their inherited definitions and required-field arrays. That activity inspected source contracts, not a candidate. Some broad displays were truncated; source chunks, catalog identities and schema inventories were reread in smaller or compact displays. Redundant catalog review/provenance display lines were sometimes filtered. I do not claim that every byte appeared untruncated in a single tool result.

An attempted default `python` command failed because the command was unavailable. An attempted `uv run --no-project --no-sync python` command failed while creating its default cache directory, before PDF access; no dependency was installed. I called `mcp__codex_app__load_workspace_dependencies` only to locate an existing bundled tool runtime, which reported bundle `26.909.11814`. The reported Python executable was `C:/Users/big10/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`. Its existing pypdf library read only the approved canonical PDF. An initial PDF print encountered a CP1252 Unicode-output error and was retried using UTF-8 output. An attempted optional source-catalog YAML rendering failed with `ModuleNotFoundError: yaml` before opening the catalog; no library was installed. One shell launch failed in the sandbox helper while applying deny-read ACLs; the literal source-read retry succeeded.

The PDF was read by text extraction, not by raster rendering. Its reported page count was 361. Extracted PDF pages read during this task were 14, 16, 22, 23, 29, 48, 51, 55, 59, 64, 94, 95, 97, 98, 99, 100, 177, 178, 179, 180, 181, 182, 184, 185, 187, 189, 190, 202, 203, 254, 257, 350 and 351; some surrounding extracted material was incidental. Relevant named sections directly inspected included Creature Size and Space, Attack, Unarmed Strike, Breaking Objects, Climbing, Long Jump, Falling, Flying, Restrained, Rope, Spikes (Iron), Lock, Short Rest, Long Rest, Experience Points and Character Advancement, Thief/Second-Story Work, combat encounter difficulty, recharge notation, Awakened Tree and Giant Spider/Web. The source's Creature Size and Space page pointer did not match the actual PDF page containing that section; the section was inspected on actual PDF page 14.

The canonical binary reference was supplied separately:
- Path: `docs/adventures/blackmarsh/imports/botanical-v5/packet/rules/SRD_CC_v5.2.pdf`
- Size: `5953304` bytes
- Raw SHA256: `cf18e1f88a360646940b6fada63fd1bd04c1c02581ca668a9115c2f4577bf8aa`
- Git blob: `6ee9d9754033433cb437233e232afb14213d997a`

I directly opened that binary for rules extraction. I did not independently verify its raw digest, size or Git blob against these supplied pins. It is not a Candidate.sources LF text member.

The final tool operation serializes the in-memory authored data to YAML and uses `apply_patch` to add only the two assigned output files. It does not parse or validate the serialized candidate and is followed by no output readback, check, repair or replacement.

## Complete approved text membership

Every row was read from its literal approved path. This table records the supplied frozen source identity and digest; it does not claim independent hash verification.

| Source ID | Approved path | Supplied SHA256 LF |
| --- | --- | --- |
| `botanical_manuscript` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventures/blackmarsh/BOTANICAL.md` | `c258110caa464fbbb58d954c1c201b19d8c1f16582e4fdcc65fd183d2e30c8a0` |
| `botanical_contracts` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md` | `3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e` |
| `botanical_text_catalog` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/content/text/blackmarsh_botanical.yaml` | `615f67bfe9c1f9ae255a26d7de52423d191aa7674b74b7ae08eeed1a51968c57` |
| `botanical_writing_brief` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/writing/blackmarsh-botanical.md` | `e20209b54655014b25b688102765968ebc31b7ba6c0b425ff7f662f8f38ead09` |
| `candidate_base_contract` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates.md` | `4c998a6aa70a1feecf52cd2a437aba5a744d94249faa54d8d8e109fb029c9009` |
| `candidate_v2_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-v2.md` | `c2251795ec29e0b5774fa65080d34e3d05c1aa01812375c8624026f749663c4b` |
| `candidate_v3_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-v3.md` | `7479e0f6dc20ee53cf6011ca9bf9affbce163f91485938023de1c29a34434a06` |
| `candidate_v4_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-v4.md` | `b273e0e0c66b6b6a0b6ee611422dca8b24ba8862aa7ad823d05b0d688875c0da` |
| `candidate_v5_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-v5.md` | `aba77d02a8dfa962a6e97c9976bbb1f9eb4fa6ca10c2699c950b5df5f79a7052` |
| `candidate_semantic_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-v6.md` | `aba074aabc0116480de417f55ea76648259c7a33ee728e75b2d06d672b41735b` |
| `candidate_v6_contract` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates-v6-bm26b.md` | `8b18cd203a1c75a6e6d773800bcd92ee80926082b864352897fb085fd613dd7e` |
| `candidate_v6_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-candidate-v6-bm26b.md` | `24a23dbbae65eb0b75ba9a130248f06be5c914b776e2d00ef68ac67bde48ec2d` |
| `candidate_v6_schema` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/v6.schema.json` | `7a1934c5dd1f4527f40499cc8c3858b4eb4cec574fba9dafdeb619aecb5efb74` |
| `hero_operation_intent_schema` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/v6-hero-operation-intent.schema.json` | `f5de965b5d74af149d3f96058707ca52c450ac4641db6ffd2f5dad5f26c5fbf5` |
| `operation_settlement_schema` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/v6-operation-settlement.schema.json` | `d8eef556baaa7fb05fc1464d376d28513718afcf8f62d39e7fa52ee6554a1c0a` |
| `canonical_parser_procedure` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/.agents/skills/story-to-game/parser.md` | `f13f66c3a8137e143d6d3994d96ce8ce01ed38362af7b2f6ab36427e1c97df1b` |
| `canonical_setting_procedure` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/.agents/skills/story-to-game/settings.md` | `3ff544e0b05f44f658dfff3c03898bb9822bbfe54cf01df11cc089f26baf06bc` |
| `rules_readme` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/rules/README.md` | `d9b16be4447dd0aa53e5a7e56b2a9b591c2b07868ac209bf2aa615c1af03d14d` |
| `license_notice` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/NOTICE` | `cb3e26eba778b487b92d213a18c1474d98b72ad678c088d6633955a17621a4bf` |
| `botanical_additive_authoring_mapping` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V3.md` | `0f72443b21b2d4595af293649b347682e42af7a7f605fd2f4319a2ad32e344fc` |
| `botanical_additive_text_supplement` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/content/text/supplements/blackmarsh_botanical_authoring_v3.yaml` | `c18c7a42de3e712c4275ce1f1f40388dc836ecf6507e11cd5b60ac6a9bcf1258` |
| `botanical_additive_writing_record` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/writing/blackmarsh-botanical-authoring-v3.md` | `6adf6ba159dd5c1c1623de6a8caf282ce86ca80dc594ec8ba538f7f268ad1e23` |
| `candidate_v7_contract` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates-v7-bm30a.md` | `adab8efffc68839676bbd8c8ee5e0d911d173905b093d808eee6e7bdfabf6df5` |
| `candidate_v7_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-candidate-v7-bm30a.md` | `542da9d4155e60d47b6bf444871a31acbcfaf14706a6d80cfdfeb623cbef3fca` |
| `candidate_v7_schema` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/v7.schema.json` | `81462a5540d74c9794eec50b3df6ae6ff9edf2a94fd475204dc8865cd388d68e` |
| `botanical_authoring_v4` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V4.md` | `a2b0928bdc3223b41dc3c059f35bdb1eaa6da841b2553b5f93cddf635aeeed11` |
| `botanical_text_supplement_v4` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/content/text/supplements/blackmarsh_botanical_authoring_v4.yaml` | `a9d4de5ddc6399f015b9526c7ddd52e8526de61664d160919e82ca090bbb17c3` |
| `botanical_writing_brief_v4` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/writing/blackmarsh-botanical-authoring-v4.md` | `ca44be0f605dac0730d9a7f49474ed640ee415d0987a192cdb45a36933319ac7` |
| `botanical_authoring_v5` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V5.md` | `fd136481a4df82844f632881bf7851eff8952b986fb58dffd28eb182e2956c9e` |
| `botanical_authoring_v6` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V6.md` | `63e22e7935a53f7a4b49e89e5038331e41fd2f06a3169e3ec39742b2faad05df` |
| `candidate8_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-candidate-v8.md` | `5292a53e92661afae4f07a6e10822ee29a790420483003d5db53720ec5a0105d` |
| `candidate8_schema` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/v8.schema.json` | `5bc703397123b58923b12eedaeaaad5dcb936cc8a5718bc3ea797533e04041ac` |
| `botanical_solid_top_support_v1` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventures/blackmarsh/BOTANICAL_SUPPORT_V1.md` | `22e874a83d3b7c4ec7dee6538d07c68bcce9f25a61336e5173f1cd0f89904748` |
| `botanical_authoring_v7` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V7.md` | `fd91b7b44dc6de6ee0cbe02cdf97e057c228145a4fe2b625face5feee9b91d6e` |
| `botanical_neutral_text_supplement` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/content/text/supplements/blackmarsh_botanical_neutral.yaml` | `a69cad2407a327ed016238f3b73b3faeff88672e623e5ec478d15a11b869cf7d` |
| `botanical_neutral_writing_review` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/writing/blackmarsh-botanical-neutral.md` | `6a65e2e0d4ad3914898051466a08e662c2b370e90c544b9e120b669475a5d5da` |
| `candidate8_botanical_procedure_v5_guide` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventure-candidates/authoring-guide-candidate-v8-botanical-v5.md` | `3aa36cc2eafab741f7e3177e9bc9cf6cb49a39b6e62996001ffdfed598a6207f` |
| `botanical_design` | `docs/adventures/blackmarsh/imports/botanical-v5/packet/docs/adventures/blackmarsh/BOTANICAL_DESIGN.md` | `75110db1e4e50a62f39384546dcd9d58e10f93da79c146ce1c1e49688cd2d72c` |

## Authoring disposition

BOTANICAL_DESIGN.md remains preserved paper context. Current gameplay follows BOTANICAL.md, BOTANICAL_CONTRACTS.md and their released V3–V7/support refinements. The paper annex key/climb, roof/cache shortcut and Fly gate have no current action or route producer. Required structural lock/force fields do not create an unapproved lock-pick or force action.

The authored package retains the base catalog identity and all three additive supplement memberships, including Source-v7 neutral narration. The supplied TextRef identities are reused without prose rewriting, profile creation or fingerprint changes. Dynamic location paragraphs use actual actor, method, stage, light and admission conditions; neutral physical fallbacks supply no gameplay effects. All eight initial enemies declare source-authored facing S. Initial enemy placement does not authorize resetting a retained actor after movement or loading.

Source-owned geometry, four observation facts, literal route clocks, personal supplies, selected-hero operations, original carried sources, peaceful/combat resolution ownership and independent report claims are authored separately. The full core ledger remains 15,000 party XP/360 gp; the separately admitted annex remains 900 party XP/40 gp. Earned XP does not substitute for real level-five confirmations. Terminal survey partial/abandoned outcomes do not reopen, and independent work remains available. Scene settlement has its single automatic claim owner; report/intervention actions do not repeat scene XP.

The approved sources also preserve the four BM24 decisions, connected optional arcs, the BM23 risk and selected spell contracts. This candidate is the botanical district package; it does not recreate those accepted dependency implementations or infer mechanics from their prose.

## Unresolved source and consumer limits

No schema, static, text, composition, runtime, persistence, browser, pixel, acceptance or hosted-CI result is claimed. A source-faithful authoring intent does not certify consumer implementation or successful integration.

- Accepted dependency ownership and versions are declared from the supplied correction. Their actual packages, imported gate/site/actor definitions, prior campaign state, party records, chosen spells and advancement consumers were not inspected. Composition and genuine earned entry remain unverified.
- The measured quiet Herbarium declaration and cabinet placement rely on consumers to retain real positions, charge actual approach/walking by legal path and effective speed, enforce use reach, and resolve object-top support from the actual solid positive-HP object. Candidate8 provides no approved general approach-authored-object operation or free object-top/climb authoring field; none was invented.
- Shared attack/Extra Attack settlement, pre-operation cabinet-noise preview, post-settlement encounter start, personal operation eligibility/revision, supply ownership, light fuel, clock/effects, source transfer/return, capacity, once claims, first cache inspection, quiet carried-ledger study and migration/save persistence all require their actual consumers. Their success is unverified here. No guessed timing, RNG, retry, supply or serializer default is presented as a new mechanic.
- The same-container cache association is declared. Actual optional equipment selection/untaken/capacity and open/light eligibility must be honored by the existing cache collection consumer; the closed Candidate8 effect vocabulary supplies no separate take-cache action. The approved equipment collection label therefore needs its consumer binding. Potion collection remains an independent atomic container operation.
- The apron declares the existing SRD Short Rest profile. The approved short-rest label must bind to genuine existing recovery/Hit Point Dice controls; a fixed-duration no-effect action would not represent that rest and was not invented. Bound living members must continue to block rest and advancement in the real consumer.
- Current-source carried study is represented by the source-bound DocumentStudy contract, with room first study represented separately. Actual original-carrier eligibility, quiet context and full owned light must be enforced by the study consumer; pickup, rendering and delivery do not teach the method, and consumed originals cannot be studied.
- Current quiet combat/retained-web controls must operate on actual web objects and actor outcomes. They must not clear all webs, release a bound body on spider death or arena cleanup, revive a speaker, restore a lost actor, reset movement/facing, or grant a repeated resolution claim. The web presentation requires a genuinely ended fight/quiet aftermath even when the recorded encounter status alone does not express that context.
- Neutral and dynamic location prose is for actual admitted entry. A known map label or annex offer does not authorize showing the annex location description or entering it. Generic retained actor visibility and witness predicates must preserve their existing meanings; no replacement sight rule was authored.
- Withdrawal and loss ending assets remain approved catalog members, but the Candidate8 route/result model supplies no invented actual-return callback or defeat predicate here. Correct display after a genuine return or recorded campaign defeat belongs to existing campaign controls. No fake zero-time escape or extra campaign-defeat concession was authored.
- Asset requests remain pending visual review. The typed asset roles cover the site map, backgrounds and actual actor portraits. Combatant directional idle/attack/defend/hit sheets, exact sprite kind/body/footprint bindings and measured map/HUD pixel inspection still require the asset workflow and runtime; no public art or visual evidence was created in this source-only task.
- Historical source writing/review records are preserved as source evidence. I performed no new independent model review, text fingerprint validation or prose approval, and no claim of inherited release status certifies the candidate.

## Attribution

Original Blackmarsh text/maps: Robert S. Conley / Bat in the Attic Games, 2011, CC BY 4.0, as recorded by the approved botanical sources.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
