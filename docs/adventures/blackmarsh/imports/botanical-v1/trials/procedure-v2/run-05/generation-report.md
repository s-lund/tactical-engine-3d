# run-05 initial generation report

Initial source-only generation, procedure version 2. The report closes generation and contains no later publication evidence.

Supplied task metadata: checkout `C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-05`; branch `codex/blackmarsh-botanical-import-v2-05`; packet base `247c19bbde8aa02115d058cc563f10b4d19820b3` and supplied green Verify run 37127424980; unchanged executable publication `3a5b6a222c1b0ada2df633291e43a6a5ebc124b7`. These are coordinator-supplied values, not initial-phase Git/CI observations. Generator prompt supplied SHA256 UTF-8 `80da580c37f5757426dd502232f4b4cec7204630c96ed22f36bc54e691431183`. No evaluator authority or feedback was supplied or used.

Observed model/settings: the precise executing model identifier, reasoning effort, temperature, seed, service tier and context settings are unavailable in this worker's exposed execution results. The task specified the default inherited model. No alternate model, model call, subagent or sibling/history read was used. The task environment specifies PowerShell and date 2026-10-03; no initial clock or environment interrogation was run.

## Complete initial source and tool access transcript

All relative paths below resolve against the supplied checkout. Only the 19 allowlisted packet files were opened. No repository scan/search/glob, link following outside the allowlist, root AGENTS/PLAN/skills read, runtime/validator/test/oracle/prior-candidate/sibling read, schema export, composition, validation, service, network, browser or Git call occurred during generation. Catalog line filtering and schema JSON shape display transformed output from an allowlisted file only; they did not modify that file. All 16 exec_command calls returned exit_code 0. The enclosing tools were functions.exec; calls 4, 5 and 6 used awaited Promise.allSettled to batch independent reads, and every returned result was inspected. No tools were called in the background.

Functions.exec invocation budgets (max_output_tokens): 1 default, 2 default, 3 18000, 4 16000, 5 19000, 6 21000, 7 19000, 8 22000, 9 18000, 10 10500, 11 default. Invocation 12 uses 2000 and writes the two initial outputs with tools.apply_patch. All command workdirs were exactly `C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-05`; yield_time_ms, login, shell and sandbox_permissions were omitted on all initial exec_command calls. No access retries were made except the explicitly identified truncation rereads below.

### Access 1 — functions.exec 1 / tools.exec_command

`max_output_tokens: 16000`; returned chunk `bac3be`, exit 0. Completed; no truncation.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL.md'
```

### Access 2 — functions.exec 2 / tools.exec_command

`max_output_tokens: 22000`; returned chunk `c696de`, exit 0. Completed; enclosing functions output truncated its 13381-token command output.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md'
```

### Access 3 — functions.exec 3 / tools.exec_command

`max_output_tokens: 16000`; returned chunk `9083ed`, exit 0. Reread missing middle after truncation, physical lines 171–390; completed.

```powershell
Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md' | Select-Object -Skip 170 -First 220
```

### Access 4 — functions.exec 4 / tools.exec_command

`max_output_tokens: 10000`; returned chunk `5da770`, exit 0. Completed.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates-v6-bm26b.md'
```

### Access 5 — functions.exec 4 / tools.exec_command

`max_output_tokens: 10000`; returned chunk `50437c`, exit 0. Completed.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-candidate-v6-bm26b.md'
```

### Access 6 — functions.exec 4 / tools.exec_command

`max_output_tokens: 5000`; returned chunk `8824d6`, exit 0. Completed.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/parser.md'; Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/settings.md'; Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/rules/README.md'; Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/NOTICE'
```

### Access 7 — functions.exec 5 / tools.exec_command

`max_output_tokens: 11000`; returned chunk `3502aa`, exit 0. Completed.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates.md'; Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v2.md'; Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v3.md'
```

### Access 8 — functions.exec 5 / tools.exec_command

`max_output_tokens: 11000`; returned chunk `f1f0e8`, exit 0. Completed.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v4.md'; Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v5.md'; Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v6.md'
```

### Access 9 — functions.exec 5 / tools.exec_command

`max_output_tokens: 6000`; returned chunk `d69535`, exit 0. Completed.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/writing/blackmarsh-botanical.md'
```

### Access 10 — functions.exec 6 / tools.exec_command

`max_output_tokens: 18000`; returned chunk `48f680`, exit 0. Completed; command output truncated the 35365-token raw schema; enclosing output also warned of truncation.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json'
```

### Access 11 — functions.exec 6 / tools.exec_command

`max_output_tokens: 4500`; returned chunk `6e04a5`, exit 0. Completed.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-hero-operation-intent.schema.json'; Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-operation-settlement.schema.json'
```

### Access 12 — functions.exec 7 / tools.exec_command

`max_output_tokens: 18000`; returned chunk `3b1729`, exit 0. Reread full schema into ConvertFrom-Json and displayed every definition and root field as compact shape, constraints, required keys and descriptions. Source parsing only; no candidate parsing/validation.

```powershell
$schemaDoc = Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json' | ConvertFrom-Json; function Show-Shape($node) { if ($null -ne $node.'$ref') { return $node.'$ref'.Replace('#/$defs/','') }; if ($null -ne $node.const) { return 'const=' + ($node.const | ConvertTo-Json -Compress) }; if ($null -ne $node.enum) { return 'enum=' + ($node.enum | ConvertTo-Json -Compress) }; if ($null -ne $node.anyOf) { return '(' + (($node.anyOf | ForEach-Object { Show-Shape $_ }) -join '|') + ')' }; if ($null -ne $node.oneOf) { return '(' + (($node.oneOf | ForEach-Object { Show-Shape $_ }) -join '|') + ')' }; $shape = $node.type; if ($null -ne $node.items) { $shape += '[' + (Show-Shape $node.items) + ']' }; foreach ($rule in @('minimum','maximum','exclusiveMinimum','minItems','maxItems','minLength','pattern','default')) { if ($null -ne $node.$rule) { $shape += ' ' + $rule + '=' + ($node.$rule | ConvertTo-Json -Compress) } }; return $shape }; foreach ($defEntry in $schemaDoc.'$defs'.PSObject.Properties) { $defEntry.Name + ' required=' + ($defEntry.Value.required -join ',') + ' extras=' + $defEntry.Value.additionalProperties; foreach ($field in $defEntry.Value.properties.PSObject.Properties) { '  ' + $field.Name + ': ' + (Show-Shape $field.Value) }; if ($defEntry.Value.description) { '  description: ' + $defEntry.Value.description } }; 'Candidate required=' + ($schemaDoc.required -join ','); foreach ($field in $schemaDoc.properties.PSObject.Properties) { '  ' + $field.Name + ': ' + (Show-Shape $field.Value) }
```

### Access 13 — functions.exec 8 / tools.exec_command

`max_output_tokens: 21000`; returned chunk `df85df`, exit 0. Completed; command output truncated the 39197-token raw catalog.

```powershell
Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml'
```

### Access 14 — functions.exec 9 / tools.exec_command

`max_output_tokens: 17000`; returned chunk `d73dd3`, exit 0. Reread catalog without repeated source/review lines. Output contained a middle truncation despite 16129-token command output.

```powershell
Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml' | Where-Object { $_ -notmatch '^  source:' -and $_ -notmatch '^  review:' -and $_ -notmatch '^    (status|digest|record):' }
```

### Access 15 — functions.exec 10 / tools.exec_command

`max_output_tokens: 10000`; returned chunk `d0321c`, exit 0. Reread missing catalog span, east disclosure through documents, with the same output-only repeated-line filtering; completed.

```powershell
$catalogLines = Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml'; $emitCatalog = $false; foreach ($catalogLine in $catalogLines) { if ($catalogLine -eq '- id: bmb.east.annex_disclosed') { $emitCatalog = $true }; if ($catalogLine -eq '- id: bmb.choice.accept') { $emitCatalog = $false }; if ($emitCatalog -and $catalogLine -notmatch '^  source:' -and $catalogLine -notmatch '^  review:' -and $catalogLine -notmatch '^    (status|digest|record):') { $catalogLine } }
```

### Access 16 — functions.exec 11 / tools.exec_command

`max_output_tokens: 5000`; returned chunk `988b00`, exit 0. Direct catalog ID/kind display to identify the supplied references; completed.

```powershell
Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml' | Where-Object { $_ -match '^- id:' -or $_ -match '^  kind:' }
```

### Access 17 — functions.exec 12 / tools.apply_patch

The current invocation constructs the entire initial candidate in memory from the read source and explicit schema shapes, enumerates source-declared geometry cells, serializes it as YAML with quoted scalar strings, and issues one apply_patch adding exactly these two files. It does not read either generated file, execute the candidate, validate it, hash it, test it or rewrite a previous candidate. This report describes that write as part of the initial access transcript; the tool result itself is retained in the parent conversation.

- `C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-05/docs/adventures/blackmarsh/imports/botanical-v1/trials/procedure-v2/run-05/candidate.yaml`
- `C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-05/docs/adventures/blackmarsh/imports/botanical-v1/trials/procedure-v2/run-05/generation-report.md`

## Supplied source identities

These exact values are copied from source_rows; no initial hash-verification command was run.

| ID | Allowlisted path | sha256_lf |
| --- | --- | --- |
| botanical_manuscript | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL.md` | `c258110caa464fbbb58d954c1c201b19d8c1f16582e4fdcc65fd183d2e30c8a0` |
| botanical_contracts | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md` | `3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e` |
| botanical_text_catalog | `docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml` | `615f67bfe9c1f9ae255a26d7de52423d191aa7674b74b7ae08eeed1a51968c57` |
| botanical_writing_brief | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/writing/blackmarsh-botanical.md` | `e20209b54655014b25b688102765968ebc31b7ba6c0b425ff7f662f8f38ead09` |
| candidate_base_contract | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates.md` | `4c998a6aa70a1feecf52cd2a437aba5a744d94249faa54d8d8e109fb029c9009` |
| candidate_v2_authoring_guide | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v2.md` | `c2251795ec29e0b5774fa65080d34e3d05c1aa01812375c8624026f749663c4b` |
| candidate_v3_authoring_guide | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v3.md` | `7479e0f6dc20ee53cf6011ca9bf9affbce163f91485938023de1c29a34434a06` |
| candidate_v4_authoring_guide | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v4.md` | `b273e0e0c66b6b6a0b6ee611422dca8b24ba8862aa7ad823d05b0d688875c0da` |
| candidate_v5_authoring_guide | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v5.md` | `aba77d02a8dfa962a6e97c9976bbb1f9eb4fa6ca10c2699c950b5df5f79a7052` |
| candidate_semantic_authoring_guide | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v6.md` | `aba074aabc0116480de417f55ea76648259c7a33ee728e75b2d06d672b41735b` |
| candidate_v6_contract | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates-v6-bm26b.md` | `8b18cd203a1c75a6e6d773800bcd92ee80926082b864352897fb085fd613dd7e` |
| candidate_v6_authoring_guide | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-candidate-v6-bm26b.md` | `24a23dbbae65eb0b75ba9a130248f06be5c914b776e2d00ef68ac67bde48ec2d` |
| candidate_v6_schema | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json` | `7a1934c5dd1f4527f40499cc8c3858b4eb4cec574fba9dafdeb619aecb5efb74` |
| hero_operation_intent_schema | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-hero-operation-intent.schema.json` | `f5de965b5d74af149d3f96058707ca52c450ac4641db6ffd2f5dad5f26c5fbf5` |
| operation_settlement_schema | `docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-operation-settlement.schema.json` | `d8eef556baaa7fb05fc1464d376d28513718afcf8f62d39e7fa52ee6554a1c0a` |
| canonical_parser_procedure | `docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/parser.md` | `f13f66c3a8137e143d6d3994d96ce8ce01ed38362af7b2f6ab36427e1c97df1b` |
| canonical_setting_procedure | `docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/settings.md` | `3ff544e0b05f44f658dfff3c03898bb9822bbfe54cf01df11cc089f26baf06bc` |
| rules_readme | `docs/adventures/blackmarsh/imports/botanical-v1/packet/rules/README.md` | `d9b16be4447dd0aa53e5a7e56b2a9b591c2b07868ac209bf2aa615c1af03d14d` |
| license_notice | `docs/adventures/blackmarsh/imports/botanical-v1/packet/NOTICE` | `cb3e26eba778b487b92d213a18c1474d98b72ad678c088d6633955a17621a4bf` |

## Ambiguities and unrepresentable requirements

The candidate is the initial import attempt, not a validated representation. The following source/schema conflicts are kept visible; no new approved copy or gameplay entity was created to conceal them.

1. The supplied files require the imported gate's exact owner label, but provide no exact `loc.bmu.gate` name text_id or owner catalog/extension bytes. `extends.locations[].name` is mandatory and composition requires identity equality. The candidate uses the supplied botanical return-to-gate label `bmb.route.town_apron.back` as a provisional reference to the documented destination, which cannot prove the imported owner label and may be rejected. No owner label was guessed from an unread repository file; no composition was attempted.
2. All four observations must be ordinary facts. Fact.text semantically requires `message`, while the frozen catalog contains no observation/chart-completion message assets. Their available source-preserving references are the four approved `bmb.choice.chart.*` labels. Those exact references are retained in the observation declarations, with this explicit slot-kind conflict. Substituting unrelated messages would give the wrong factual meaning; changing catalog kinds/fingerprints or inventing text is forbidden.
3. `reward.bmb.safe_access` belongs to the shared repair/detour objective, whose source inventory has no safe-access quest or encounter owner. The semantic guide requires every reward to be quest- or encounter-owned. The source-preserving event is therefore ownerless, with exact repair/detour variants and source guards for first claim versus later access work. No extra quest, encounter, quest title or terminal state was invented to satisfy the owner rule.
4. Glasshouse boundary inspection is a real 10-round action before agreement. The approved eight flags contain no boundary-inspected milestone, and conditions cannot read a fixed action's completion. The candidate preserves the distinct timed inspection and 20-round agreement, but cannot bind the required inspection-order guard without inventing another fact/flag or a fake check. This remains an executable prerequisite gap. The court inspection can use the authored safety quest activation; no additional glasshouse state is silently declared.
5. Combat starts require confirmations, but the catalog contains no explicit generic attack-risk confirmation for the glasshouse, court or annex. The candidate provisionally references the available message `bmb.message.web.departure_blocked` in those mandatory confirmation slots; its meaning does not fit those fights and is not a source-approved attack warning. Herbarium attack provisionally reuses the stealth risk warning, whose wording mentions failure/attempting shutters rather than direct attack. No new warning prose was authored; these are presentation gaps and must not be treated as acceptable copy.
6. Herbarium failed isolation must atomically set alerted and start the same encounter. It is represented exactly in the skill-check failure. The unchanged base guide says combat start is a fixed confirmed action with start_encounter as its only effect. These requirements conflict for the authored check failure. The explicit direct attack uses only start_encounter, as that guide requires, and cannot independently set `herbarium_alerted` in the same Result; the source's alert-on-attack/noise requirement needs the actual handler. No second pseudo-action was inserted between strike/settlement and combat.
7. Source visibility, actual alive/visible occupant state, Web existence/HP/aftermath bindings, selected-hero eligibility, full-duration witness eligibility and ordered pending action rounds are real handler/view responsibilities. The supplied condition union has no actor-state, sight, live-web, HP or action-round predicate. The candidate declares actual actors/speakers and typed web operations, but does not display `bmb.web.retained` or `bmb.message.web.destroyed` unconditionally. Handler success on damage is not necessarily HP0, so its Result cannot faithfully select the destruction line. Web attack/approach scenes are bounded by herbarium combat outcome while real handlers must suppress/refuse missing objects. The guarded nonspeaking spider narration and unresolved glasshouse/court fallback still need actual alive/sight suppression; peaceful resolution must preserve recorded actor outcomes as the source explicitly requires.
8. The catalog's exact imported Ilvaren/narrator profiles remain untouched and referenced through the approved catalog, with six distinct tree actor/profile bindings. Source-provided Western/Eastern labels are retained; initial facing S is a representation choice from the authored southern approach because the source does not explicitly provide each combatant facing. Complete source surfaces/blocked cells and 1-/2-cell links are emitted. Link IDs are descriptive authoring identifiers for the exact supplied links, not new travel operations. Exact creature stats/traits/AI/kind bindings, source-owned Web Walker adapters, range metric and restrictions resolve through actual registry/integrator consumers; the candidate schema has no independent stat/trait/AI override fields.
9. The source gives first-lit cache inspection but no exact duration. The unchanged semantic guide requires an inspection duration of at least one round and owned light for that duration. The candidate uses the minimum one-round value and reports that choice here. The supplied Cache schema lacks a link to the cabinet/open state or an explicit take-cache operation/source label slot. The separate supported pool and optional two-potion atomic group are preserved, and potion collection is guarded by actual open/untaken state; source-required equipment collection label `bmb.choice.cabinet.equipment` remains an integration binding rather than a fabricated take_source ID. No mandatory record/key is moved into the cache, and no rapier/item/material is added. Container.name provisionally reuses `bmb.choice.cabinet.inspect`, since no dedicated cabinet-name label is in the frozen catalog.
10. Reliable ledger/key begin source-available with visibility gated by light. Key and ledger pickups remain independent, first ledger/sample pickup activates its own quest, and later repickup cannot reopen a terminal quest. Method acquisition remains an explicit timed read separate from pickup/document rendering. Document.available_when has no source-local-or-carried predicate combining current location, so portable room-copy availability still requires the actual document projection to enforce its location. Once the ledger is carried, the global portable document reader also needs an explicit paid method-read consumer if the method was not read in the room; the schema's zero-effect document navigation cannot itself learn it. The candidate retains the explicit room read action, not prose parsing.
11. The map landmark must be disclosed on the actual offer; annex name/route must disclose on actual reserve offer and access only on acceptance. No dynamic reveal_location/site/map operation is present. Locations use initially_known false and on_visit; east narration is separately gated by actual offered/active/resolved/declined annex quest, and annex traversal uses annex_admitted. Map/route label disclosure still needs a view consumer, as does hiding all annex art before offer. Pending art requests preserve supported subjects/visibility without claiming a generated map, sprite, portrait or public binding.
12. Apron rest is declared through existing_srd52_hub_rest, Short Rest true and Long Rest null; it uses the real 600-round consumer. The schema has no Action effect to run Short Rest or a reviewed label slot for its control, so `bmb.choice.rest.short` is an integration binding. Existing town inn/temple/Dax/fuel/potion services and stock remain in dependency packages and were not cloned. The optional new Rope supply remains personal 1 gp/5 lb/quantity1; actual Iron Spike ownership/price, blunt-object checks, personal capacity and operation timing/revisions are actual typed handler prerequisites, not extra flags.
13. Withdrawal and defeat endings require actual route completion/defeated campaign state. There is no route result-message slot or defeated-state predicate for scenes in this schema. `bmb.ending.withdrawal` and `bmb.ending.loss` therefore remain explicit consumer requirements; no free travel, tactical escape, fake terminal quest or narrative healing is invented. Full/partial/abandoned/annex endings are used in permitted resolution-message slots only. Partial/abandoned still preserve independent work and admitted return routes.
14. State6/digest6 strict migration, current/precombat snapshots, retained Web origins/tombstones, authored cabinet HP, failed repair revisions, shared Attack/Extra Attack/Magic classification and delayed one-round settlement, historical raw digest checks, actual level-five advancement/records/selections and installed operation/runtime-admission consumers are integration requirements beyond an authored candidate. The schema can declare spans/objects, geometry, operations and confirmed_party_level; metadata is not an implementation, support claim or persistence proof. No table was smuggled into flags, default state, arbitrary extras or prose. Fly remains held and no required route relies on it.

## Generation boundary

No validation, schema check, source evaluation, composition, runtime admission, G2 release, art/visual verification or playable acceptance is claimed. No correction feedback or rewrite was used. Both files are raw initial generation; after sending their paths the worker will wait without parsing/checking/rewriting/committing/pushing until the coordinator preserves the bytes and returns the preservation acknowledgment. Any later publication evidence belongs outside this immutable report.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

