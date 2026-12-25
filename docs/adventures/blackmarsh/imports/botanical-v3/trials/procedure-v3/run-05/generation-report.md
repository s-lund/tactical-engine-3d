# Initial generation report — botanical v3, run-05

Responsible worker: `/root/botanical_import_v3_05`. Phase: source_only_generation.
Root explicitly released generation before the first read. This is one initial
source-only import of the reviewed authored adaptation, not an original
Blackmarsh extraction, runtime package, golden, evaluation or playable acceptance.

## Actual access and settings

The session identifies the assistant as Codex based on GPT-6. A more specific
model variant/API model ID, reasoning setting, temperature, seed and sampling
settings are unavailable to this worker; none is inferred. The exposed mode is
Default, host shell PowerShell, current working directory
`C:/Users/big10/projects/tactical-engine`, filesystem workspace-write, restricted
network. No additional model or subagent was called.

Actual input access used `functions.exec` to invoke `tools.exec_command` with
PowerShell `Get-Content -LiteralPath` on only the 25 assigned paths below. The
source paths were read relative to the current working directory, not through
their links. Complete v6/v7 schemas, operation-intent and settlement schemas,
both catalogs, manuscript, contracts, guides and review/procedure records were
read. Several large outputs were chunked with `Select-Object`; truncated combined
or large outputs were reread in bounded source-only chunks. Schema chunk display
removed indentation/newlines only with `Trim` and `-join`. Source line counts
were read to bound those chunks. No source parser, validator or schema command ran.

Generation used local JavaScript reasoning and in-memory data assembly within
`functions.exec`; a small YAML serializer emits the authored object and explicit
cells. Writing uses `tools.apply_patch` through `functions.exec` to add the two complete
UTF-8 initial files. No shell interpolation transports their content. The only output files written
are this report and the assigned candidate. No generated candidate was reread,
parsed, validated or regenerated before handoff. No Git, service, browser,
network, test, composition, oracle/hash-file, repository scan/search/glob,
runtime/validator/test/example, previous trial/candidate/import, sibling history,
coordinator answer or link outside the allowlist was accessed. Links in approved
sources remain unread references.

The source LF pins below are exactly the supplied declaration values. Generation
did not compute or certify those source hashes. Existing catalogs and their
approved review fingerprints/profiles remain external, unchanged authority:
`text_catalog: blackmarsh_botanical` and
`text_supplements: [blackmarsh_botanical_authoring_v3]`. The approved authorities
describe 194 historical assets/eight profiles and eight additive messages;
generation does not independently certify those review counts or fingerprints.

## Source access ledger

| Stable source ID | Exact assigned path | Supplied sha256_lf |
| --- | --- | --- |
| `botanical_manuscript` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventures/blackmarsh/BOTANICAL.md` | `c258110caa464fbbb58d954c1c201b19d8c1f16582e4fdcc65fd183d2e30c8a0` |
| `botanical_contracts` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md` | `3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e` |
| `botanical_text_catalog` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/content/text/blackmarsh_botanical.yaml` | `615f67bfe9c1f9ae255a26d7de52423d191aa7674b74b7ae08eeed1a51968c57` |
| `botanical_writing_brief` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/writing/blackmarsh-botanical.md` | `e20209b54655014b25b688102765968ebc31b7ba6c0b425ff7f662f8f38ead09` |
| `candidate_base_contract` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates.md` | `4c998a6aa70a1feecf52cd2a437aba5a744d94249faa54d8d8e109fb029c9009` |
| `candidate_v2_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/authoring-guide-v2.md` | `c2251795ec29e0b5774fa65080d34e3d05c1aa01812375c8624026f749663c4b` |
| `candidate_v3_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/authoring-guide-v3.md` | `7479e0f6dc20ee53cf6011ca9bf9affbce163f91485938023de1c29a34434a06` |
| `candidate_v4_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/authoring-guide-v4.md` | `b273e0e0c66b6b6a0b6ee611422dca8b24ba8862aa7ad823d05b0d688875c0da` |
| `candidate_v5_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/authoring-guide-v5.md` | `aba77d02a8dfa962a6e97c9976bbb1f9eb4fa6ca10c2699c950b5df5f79a7052` |
| `candidate_semantic_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/authoring-guide-v6.md` | `aba074aabc0116480de417f55ea76648259c7a33ee728e75b2d06d672b41735b` |
| `candidate_v6_contract` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates-v6-bm26b.md` | `8b18cd203a1c75a6e6d773800bcd92ee80926082b864352897fb085fd613dd7e` |
| `candidate_v6_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/authoring-guide-candidate-v6-bm26b.md` | `24a23dbbae65eb0b75ba9a130248f06be5c914b776e2d00ef68ac67bde48ec2d` |
| `candidate_v6_schema` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/v6.schema.json` | `7a1934c5dd1f4527f40499cc8c3858b4eb4cec574fba9dafdeb619aecb5efb74` |
| `hero_operation_intent_schema` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/v6-hero-operation-intent.schema.json` | `f5de965b5d74af149d3f96058707ca52c450ac4641db6ffd2f5dad5f26c5fbf5` |
| `operation_settlement_schema` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/v6-operation-settlement.schema.json` | `d8eef556baaa7fb05fc1464d376d28513718afcf8f62d39e7fa52ee6554a1c0a` |
| `canonical_parser_procedure` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/.agents/skills/story-to-game/parser.md` | `f13f66c3a8137e143d6d3994d96ce8ce01ed38362af7b2f6ab36427e1c97df1b` |
| `canonical_setting_procedure` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/.agents/skills/story-to-game/settings.md` | `3ff544e0b05f44f658dfff3c03898bb9822bbfe54cf01df11cc089f26baf06bc` |
| `rules_readme` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/rules/README.md` | `d9b16be4447dd0aa53e5a7e56b2a9b591c2b07868ac209bf2aa615c1af03d14d` |
| `license_notice` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/NOTICE` | `cb3e26eba778b487b92d213a18c1474d98b72ad678c088d6633955a17621a4bf` |
| `botanical_additive_authoring_mapping` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventures/blackmarsh/BOTANICAL_AUTHORING_V3.md` | `0f72443b21b2d4595af293649b347682e42af7a7f605fd2f4319a2ad32e344fc` |
| `botanical_additive_text_supplement` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/content/text/supplements/blackmarsh_botanical_authoring_v3.yaml` | `c18c7a42de3e712c4275ce1f1f40388dc836ecf6507e11cd5b60ac6a9bcf1258` |
| `botanical_additive_writing_record` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/writing/blackmarsh-botanical-authoring-v3.md` | `6adf6ba159dd5c1c1623de6a8caf282ce86ca80dc594ec8ba538f7f268ad1e23` |
| `candidate_v7_contract` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates-v7-bm30a.md` | `adab8efffc68839676bbd8c8ee5e0d911d173905b093d808eee6e7bdfabf6df5` |
| `candidate_v7_authoring_guide` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/authoring-guide-candidate-v7-bm30a.md` | `542da9d4155e60d47b6bf444871a31acbcfaf14706a6d80cfdfeb623cbef3fca` |
| `candidate_v7_schema` | `docs/adventures/blackmarsh/imports/botanical-v3/packet/docs/adventure-candidates/v7.schema.json` | `81462a5540d74c9794eec50b3df6ae6ff9edf2a94fd475204dc8865cd388d68e` |

## Representation and authority

The historical 19 sources retain their approved identities, wording and mechanics.
The additive mapping supplies the eight precise observation/ordinary-attack slots,
quest.bmb.survey ownership of reward.bmb.safe_access with null status in both
repair/detour variants, typed shutter failure and the engine-owned alert latch.
The candidate uses schema_version 7/profile authored-district-v7 and the declared
stable source IDs in evidence. New structural action/scene/asset/climb-link IDs
name containers for these source bindings; they add no prose, clue, reward or
new gameplay branch. Separate copies of the same existing action label at actual
endpoints and carried-document locations represent source locality.

Safe Access result variants are split by its existing campaign fact so later real
repair/detour work may update access without attempting a second claim. Neither
result transitions the survey owner. The shutter success contains only peaceful
resolution; failure effects are empty. Its target encounter owns the actual
initially-false herbarium_alerted flag. Ordinary attacks remain confirmed, fixed,
local, zero exploration time, with one sole start. Cabinet noise remains object/
container metadata and adds no authored start or latch write.

Complete 15×15 herbarium cells preserve the raised 10-foot gallery, blocked boundary
cells, ground surface, 20-foot ceiling and four one-cell/two two-cell handhold
links with exact 25/15 and 30/20 costs. Three 21×21 outdoor arenas have all cells
at ground height and open sky. Exact Giant Spider/Awakened Tree references,
unique actors, locations and initial postings are retained; there is no fallback
creature or invented statistic. Registry identity, actual footprints, kind/sheet
bindings, terrain runtime and operation installation are not certified.

## Ambiguities, shape gaps and remaining source requirements

1. **Core resolution variant identity.** The reviewed reward tables distinguish
   peaceful/combat alternatives; all six variants are retained. Encounter has
   only one fixed reward_variant field and ResolveEncounter has no variant field.
   Each core encounter therefore declares its combat variant for the automatic
   consumer, while peaceful actions keep method peaceful and no explicit claim.
   The shape cannot independently select peaceful as the recorded reward variant.
   This is a reported fidelity gap; no duplicate encounter or explicit second
   reward is invented. The separate annex event uses its reviewed scene variant.
2. **Prior glasshouse inspection.** A once-only, no-check, 10-round inspection
   is retained as a separate action. The schema has no action-completed predicate
   or authorized ninth milestone flag with which to gate the later 20-round
   agreement. The agreement retains unresolved-scene eligibility, without claiming
   that the inspection producer's prior-completion gate is represented. No fake
   check, ordinary fact/clue or new flag substitutes for that state.
3. **Cabinet name slot.** The supplied catalog has no dedicated standalone
   cabinet-name label. The required Container.name uses the exact reviewed
   bmb.choice.cabinet.inspect label (Inspect the cabinet); that action phrase is
   not a separately approved object name. Its slot appropriateness remains an
   explicit issue, with no new name or catalog edit. Force's required inherited
   no-roll metadata is retained solely to hold the source noise binding; no
   force_container action exists for this HP-owned cabinet.
4. **Optional cache association/collection.** The source cabinet's optional
   potion group and exact seven-item missing-useful cache pool remain separate.
   Cache has no container-owner field or take-cache effect. Its first lit
   inspection uses one round, the supplied base/semantic contract's minimum
   positive visual-inspection duration; G1/manuscript give no more precise
   inspection round count. This minimum and the cache's actual cabinet locality/
   optional collection consumer need review. Generic cache collection must still
   respect the actual open cabinet and owner capacity; neither opening nor
   inspection silently collects either source. The existing equipment-choice
   label has no authored collection-effect slot.
5. **Conditional discovery/art.** Location initially_known/on_visit cannot
   express offer-time exterior landmark or annex-name/route disclosure. All new
   rooms start unknown; offer scenes transition only their real quests, and the
   east-walk extra paragraph reads the actual annex status. An actual disclosure
   consumer is still required to expose only the approved site landmark and later
   reserve route without leaking inner rooms/annex art early. Pending assets
   are requests, not generated/rendered art. AssetRequest has no billboard-sheet
   role, pose/direction/size/portrait-pixel fields; exact natural sprite identity,
   four pose sheets and 3:4 portrait briefs remain in the anchored source contract.
6. **Actual actors, sight, language and witness.** The condition union has no
   alive/visible actor, visual-witness or language predicate. Unresolved location
   and guarded paragraphs must additionally be selected using actual alive/sighted
   occupants by the source's real consumer; unresolved status alone is insufficient
   after recorded losses. Each six tree dialogue instances binds its own actual
   actor/profile. Native speaker suppression and peaceful resolution must preserve
   dead/unconscious/departed outcomes and the explicit Common-language access.
   Light predicates cover full dark timed tasks, but actual eligible witness/
   hero ownership and capacity remain consumer obligations.
7. **Retained Web aftermath.** The closed free_retained_web and
   approach_retained_web operations are retained with the real source encounter;
   actual stable Web object, attack/path, hero and continuation arguments remain
   backend intent. There is no live-web/HP/contact/aftermath predicate, so the
   candidate's combat-state operation declarations cannot by themselves select
   the retained-web paragraph, filter actual offered targets, or select the
   HP0-only destroyed message. Those reviewed texts stay in the unchanged catalog,
   not on a false generic combat/attack-success selector. Actual consumers must
   preserve contacts, origins, tombstones, defenses, independent restraints,
   reachable self-web attacks at Restrained Disadvantage, shared strike budgets,
   one-round settlement and departure/body/rest/advancement refusals.
8. **Portable reads and UI slots.** Ledger/sample documents become globally
   available only while their real source is carried. Separate explicit method
   actions retain the 10-round/light/source requirement and learn only the method,
   including carried-source copies at declared locations; plain document rendering
   learns nothing. The document navigation/global reread consumer must preserve
   free rereading after acquisition without replaying a paid learning action.
   Document title, Short Rest label, generic refusal/advancement messages and
   actual withdrawal/loss endings have no corresponding field/result selector
   here. No zero-time physical return, fake defeat action, ending-kind scene
   paragraph or hidden UI rule is inserted to display them.
9. **Persistence, operations and shared safety.** Definitions do not install
   typed State6/digest6 tables, historical migration, prepared revision history,
   cabinet HP, actual personal supplies/currency/capacity, shared pending Attack/
   Magic transactions, optional checks/replay signatures, RNG/time/fuel/effects,
   delayed noise, Web registry, AI/traits or complete checkpoint/named-load
   restoration. Operation outer time is zero; actual handlers must own all source
   costs and refusal atomicity. Apron Rest has Short Rest/no Long Rest, with actual
   600-round/Hit Dice/Arcane Recovery and live-binding restrictions supplied by
   its real existing consumer. Confirmed L5 is its typed predicate, never XP-only.
   Entry level 4/party size 4 are advisory metadata; no extra admission guard,
   free XP, material, replacement member, rest or flight shortcut is authored.
10. **Composition/entry surface.** Three accepted dependency pins are declared;
    only the approved undercastle gate/site/Ilvaren surface is read. The source
    describes transitive site ownership and old gate menus/profiles. Actual
    dependency versions, owner labels/profile equality and append-only gate
    choices require separate composition against those real packages. The
    underlying dependency files and rules PDF are outside this 25-source
    allowlist and were not opened. Exact rules are imported only from the reviewed
    contract/reference declarations, not memory or a live rules page.

No validation, source/static/composition/runtime/player gate, visual inspection,
commit, push or hosted Verify result is claimed. The complete first files are
handed to Root for raw preservation before any parsing/check. Publication evidence
belongs in a separate later record and must never be appended here. Generation
will not reopen after Root acknowledges preservation.

Original Blackmarsh text/maps: Robert S. Conley / Bat in the Attic Games, 2011,
CC BY 4.0. The detailed botanical mechanics and prose are the reviewed authored
adaptation, not claims that the original 0814 paragraph contained them.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
