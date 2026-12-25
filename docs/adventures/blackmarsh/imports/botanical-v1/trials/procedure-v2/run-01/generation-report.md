# Procedure v2 — run-01 initial generation report

This is the initial source-only generation report. It closes generation and enters preservation wait. It must remain byte-for-byte unchanged in any later publication phase.

## Supplied task metadata

- Trial: procedure-v2/run-01.
- Assigned worktree: `C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01`.
- Supplied branch: `codex/blackmarsh-botanical-import-v2-01`.
- Supplied publication base: `247c19bbde8aa02115d058cc563f10b4d19820b3`; supplied exact-head Verify `37127424980` success.
- Supplied inherited executable: `3a5b6a222c1b0ada2df633291e43a6a5ebc124b7`.
- Generator prompt UTF-8 SHA256 supplied by coordinator: `80da580c37f5757426dd502232f4b4cec7204630c96ed22f36bc54e691431183`.
- These are task metadata, not worker-verified Git, runtime or CI claims.

## Observed model and settings

Precise deployed model identifier, reasoning effort, temperature, seed and token configuration: unavailable. The session identifies the assistant generally as Codex based on GPT-6. This worker used its inherited default and requested no model override, subagent, external model or network call. No independent writer or reviewer is claimed for this import. The source catalog's existing writer/reviewer/profile/review metadata was not changed.

## Complete tool and file-access transcript

The only explicit filesystem reads were the 24 exact PowerShell reads below, covering the supplied 19 paths. Repeated reads/projections are included. All completed with exit 0; no failed call or retry was omitted. Some large displayed tool outputs were truncated; stored-output displays and the actual repeated source reads used to recover useful material are included. ConvertFrom-Json projected the supplied schema only; it did not parse or validate the generated candidate. No repository scan/search/glob, outside link, AGENTS/PLAN/extra skill, validator/runtime/test/oracle/candidate/sibling/history, service, network or model access occurred. The only filesystem writes were the two raw files recorded below. `store`/`load` use tool memory and performed no file access.

### read1

`functions.exec` submitted the following code. The exact shell arguments are also recorded below.

```javascript
const root = "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01";
const commands = [
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/writing/blackmarsh-botanical.md'"
];
const results = await Promise.allSettled(commands.map(cmd => tools.exec_command({cmd, workdir: root, max_output_tokens: 20000})));
for (let i = 0; i < results.length; i++) text({read: i + 1, command: commands[i], result: results[i]});
store("read1", {root, commands, results});
```

Read 1: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk e17535, original token count 4822.

Read 2: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk eefb7a, original token count 13381.

Read 3: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk ef357d, original token count 39197.

Read 4: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/writing/blackmarsh-botanical.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk 48ea3b, original token count 2340.

### Stored contract display

```javascript
// @exec: {"max_output_tokens": 20000}
text(load("read1").results[1]);
```

### read2

`functions.exec` submitted the following code. The exact shell arguments are also recorded below.

```javascript
// @exec: {"max_output_tokens": 22000}
const root = "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01";
const commands = [
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates-v6-bm26b.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-candidate-v6-bm26b.md'"
];
const results = await Promise.allSettled(commands.map(cmd => tools.exec_command({cmd, workdir: root, max_output_tokens: 20000})));
for (let i = 0; i < results.length; i++) text({read: i + 5, command: commands[i], result: results[i]});
store("read2", {root, commands, results});
```

Read 5: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk 7a809e, original token count 2808.

Read 6: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates-v6-bm26b.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk f49af9, original token count 2460.

Read 7: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-candidate-v6-bm26b.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk 403c8f, original token count 1065.

### read3

`functions.exec` submitted the following code. The exact shell arguments are also recorded below.

```javascript
// @exec: {"max_output_tokens": 22000}
const root = "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01";
const commands = [
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v2.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v3.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v4.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v5.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v6.md'"
];
const results = await Promise.allSettled(commands.map(cmd => tools.exec_command({cmd, workdir: root, max_output_tokens: 20000})));
for (let i = 0; i < results.length; i++) text({read: i + 8, command: commands[i], result: results[i]});
store("read3", {root, commands, results});
```

Read 8: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v2.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk b5b0c7, original token count 1492.

Read 9: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v3.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk fc67af, original token count 1002.

Read 10: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v4.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk 9f3fb5, original token count 794.

Read 11: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v5.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk 801821, original token count 599.

Read 12: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v6.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 20000
}
```

Result: fulfilled, exit 0, chunk d29fd4, original token count 2563.

### read4

`functions.exec` submitted the following code. The exact shell arguments are also recorded below.

```javascript
// @exec: {"max_output_tokens": 15000}
const root = "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01";
const commands = [
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/parser.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/settings.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/rules/README.md'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/NOTICE'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-hero-operation-intent.schema.json'",
  "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-operation-settlement.schema.json'"
];
const results = await Promise.allSettled(commands.map(cmd => tools.exec_command({cmd, workdir: root, max_output_tokens: 15000})));
for (let i = 0; i < results.length; i++) text({read: i + 13, command: commands[i], result: results[i]});
store("read4", {root, commands, results});
```

Read 13: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/parser.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 15000
}
```

Result: fulfilled, exit 0, chunk c3a02f, original token count 1089.

Read 14: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/settings.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 15000
}
```

Result: fulfilled, exit 0, chunk dad1e6, original token count 1822.

Read 15: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/rules/README.md'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 15000
}
```

Result: fulfilled, exit 0, chunk 5e83cf, original token count 878.

Read 16: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/NOTICE'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 15000
}
```

Result: fulfilled, exit 0, chunk 306126, original token count 300.

Read 17: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-hero-operation-intent.schema.json'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 15000
}
```

Result: fulfilled, exit 0, chunk a64942, original token count 965.

Read 18: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-operation-settlement.schema.json'",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 15000
}
```

Result: fulfilled, exit 0, chunk 5bc306, original token count 144.

### read5: schema source projection

```javascript
// @exec: {"max_output_tokens": 12000}
const root = "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01";
const cmd = "$schema = Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json' | ConvertFrom-Json; 'ROOT'; $schema.properties | ConvertTo-Json -Depth 100 -Compress; 'ROOT_REQUIRED'; $schema.required | ConvertTo-Json -Compress; 'DEFINITIONS'; foreach ($d in $schema.'$defs'.PSObject.Properties) { [ordered]@{definition=$d.Name;required=$d.Value.required;properties=@($d.Value.properties.PSObject.Properties.Name)} | ConvertTo-Json -Depth 10 -Compress }";
const result = await tools.exec_command({cmd, workdir: root, max_output_tokens: 12000});
text({read:19, command:cmd, result});
store("read5", {root, commands:[cmd], results:[{status:"fulfilled",value:result}]});
```

Exact `exec_command` arguments:

```json
{
  "cmd": "$schema = Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json' | ConvertFrom-Json; 'ROOT'; $schema.properties | ConvertTo-Json -Depth 100 -Compress; 'ROOT_REQUIRED'; $schema.required | ConvertTo-Json -Compress; 'DEFINITIONS'; foreach ($d in $schema.'$defs'.PSObject.Properties) { [ordered]@{definition=$d.Name;required=$d.Value.required;properties=@($d.Value.properties.PSObject.Properties.Name)} | ConvertTo-Json -Depth 10 -Compress }",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 12000
}
```

Result: fulfilled, exit 0, chunk 904c1b.

### read6

`functions.exec` submitted the following code. The exact shell arguments are also recorded below.

```javascript
// @exec: {"max_output_tokens": 22000}
const root = "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01";
const commands = [
  "$schema = Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json' | ConvertFrom-Json; $names = @('Action','All','AnyOf','ArenaGeometry','AssetRequest','AuthoredObject','AuthoredSpan','Cache','CampaignFactDefinition','ClimbLink','Combatant','Container','Contents','Display','DisplayVariant','Document','Encounter','Evidence','ExactCreature','Extension','Fact','Facts','Force','HeroOperation','ImportedActor','ImportedLocation','Item','ItemSource','Light','Location','Lock','Noise'); foreach ($name in $names) { $d = $schema.'$defs'.$name; $d | ConvertTo-Json -Depth 100 -Compress }",
  "Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml' | Where-Object { $_ -match '^(- id:|  id:|  kind:|  speaker:|  text:|  context:|catalog|profiles|assets)' }"
];
const results = await Promise.allSettled(commands.map(cmd => tools.exec_command({cmd, workdir: root, max_output_tokens: 22000})));
for (let i = 0; i < results.length; i++) text({read: i + 20, command: commands[i], result: results[i]});
store("read6", {root, commands, results});
```

Read 20: exact `exec_command` input:

```json
{
  "cmd": "$schema = Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json' | ConvertFrom-Json; $names = @('Action','All','AnyOf','ArenaGeometry','AssetRequest','AuthoredObject','AuthoredSpan','Cache','CampaignFactDefinition','ClimbLink','Combatant','Container','Contents','Display','DisplayVariant','Document','Encounter','Evidence','ExactCreature','Extension','Fact','Facts','Force','HeroOperation','ImportedActor','ImportedLocation','Item','ItemSource','Light','Location','Lock','Noise'); foreach ($name in $names) { $d = $schema.'$defs'.$name; $d | ConvertTo-Json -Depth 100 -Compress }",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 22000
}
```

Result: fulfilled, exit 0, chunk 6a1368, original token count 7359.

Read 21: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml' | Where-Object { $_ -match '^(- id:|  id:|  kind:|  speaker:|  text:|  context:|catalog|profiles|assets)' }",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 22000
}
```

Result: fulfilled, exit 0, chunk 09825b, original token count 13323.

### Stored source displays after output truncation

```javascript
// @exec: {"max_output_tokens": 18000}
const a = load("read6").results[0].value.output;
const b = load("read6").results[1].value.output;
text({stored: "read6.results[0]", output: a.slice(18000)});
text({stored: "read6.results[1]", output: b.slice(0, 30000)});
store("read6_display", {aStart:18000,bStart:0,bEnd:30000});
```

### read7

`functions.exec` submitted the following code. The exact shell arguments are also recorded below.

```javascript
// @exec: {"max_output_tokens": 16000}
const root = "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01";
const commands = [
  "$schema = Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json' | ConvertFrom-Json; $names = @('PersonalSupply','Quest','Rest','Result','RewardEvent','RewardVariant','Route','Scene','SkillCheck','SourceState','SpanPhase','Transition','EncounterStatus','ResolveEncounter','ConfirmedPartyLevel','SurveyDetour','AttemptRepair','ScoutSpan','UnlockContainer','DamageAuthoredObject','FreeRetainedWeb','ApproachRetainedWeb'); foreach ($name in $names) { $schema.'$defs'.$name | ConvertTo-Json -Depth 100 -Compress }",
  "Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md' | Select-Object -Skip 250 -First 85",
  "Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml' | Where-Object { $_ -match '(weight|lb|bmb\\.fact|bmb\\.observation|bmb\\.cabinet|bmb\\.choice\\.combat|bmb\\.choice\\.loss|bmb\\.choice\\.rest|bmb\\.choice\\.leave)' }"
];
const results = await Promise.allSettled(commands.map(cmd => tools.exec_command({cmd, workdir: root, max_output_tokens: 16000})));
for (let i = 0; i < results.length; i++) text({read: i + 22, command: commands[i], result: results[i]});
store("read7", {root, commands, results});
```

Read 22: exact `exec_command` input:

```json
{
  "cmd": "$schema = Get-Content -Raw -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json' | ConvertFrom-Json; $names = @('PersonalSupply','Quest','Rest','Result','RewardEvent','RewardVariant','Route','Scene','SkillCheck','SourceState','SpanPhase','Transition','EncounterStatus','ResolveEncounter','ConfirmedPartyLevel','SurveyDetour','AttemptRepair','ScoutSpan','UnlockContainer','DamageAuthoredObject','FreeRetainedWeb','ApproachRetainedWeb'); foreach ($name in $names) { $schema.'$defs'.$name | ConvertTo-Json -Depth 100 -Compress }",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 16000
}
```

Result: fulfilled, exit 0, chunk 132bbd, original token count 3964.

Read 23: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md' | Select-Object -Skip 250 -First 85",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 16000
}
```

Result: fulfilled, exit 0, chunk 63c616, original token count 1636.

Read 24: exact `exec_command` input:

```json
{
  "cmd": "Get-Content -LiteralPath 'docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml' | Where-Object { $_ -match '(weight|lb|bmb\\.fact|bmb\\.observation|bmb\\.cabinet|bmb\\.choice\\.combat|bmb\\.choice\\.loss|bmb\\.choice\\.rest|bmb\\.choice\\.leave)' }",
  "workdir": "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01",
  "max_output_tokens": 16000
}
```

Result: fulfilled, exit 0, chunk d39a88, original token count 242.

### Stored source ID/kind and contract displays

```javascript
// @exec: {"max_output_tokens": 8000}
const catalog = load("read6").results[1].value.output;
text(catalog.split(/\r?\n/).filter(line => line.startsWith("- id:") || line.startsWith("  kind:")).join("\n"));
text({stored:"read1.results[1]",output:load("read1").results[1].value.output.slice(20000, 28500)});
store("read_display2", {catalog:"ids/kinds",contractStart:20000,contractEnd:28500});
```

### In-memory authoring

The complete authoring function and YAML serializer submitted to `functions.exec` follow. This call read no filesystem and wrote no filesystem; it only stored the raw output and patch in memory.

```javascript
function authorCandidate() {
  const packet = "docs/adventures/blackmarsh/imports/botanical-v1/packet/";
  const sourceRows = [
    ["botanical_manuscript","docs/adventures/blackmarsh/BOTANICAL.md","c258110caa464fbbb58d954c1c201b19d8c1f16582e4fdcc65fd183d2e30c8a0"],
    ["botanical_contracts","docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md","3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e"],
    ["botanical_text_catalog","content/text/blackmarsh_botanical.yaml","615f67bfe9c1f9ae255a26d7de52423d191aa7674b74b7ae08eeed1a51968c57"],
    ["botanical_writing_brief","docs/writing/blackmarsh-botanical.md","e20209b54655014b25b688102765968ebc31b7ba6c0b425ff7f662f8f38ead09"],
    ["candidate_base_contract","docs/adventure-candidates.md","4c998a6aa70a1feecf52cd2a437aba5a744d94249faa54d8d8e109fb029c9009"],
    ["candidate_v2_authoring_guide","docs/adventure-candidates/authoring-guide-v2.md","c2251795ec29e0b5774fa65080d34e3d05c1aa01812375c8624026f749663c4b"],
    ["candidate_v3_authoring_guide","docs/adventure-candidates/authoring-guide-v3.md","7479e0f6dc20ee53cf6011ca9bf9affbce163f91485938023de1c29a34434a06"],
    ["candidate_v4_authoring_guide","docs/adventure-candidates/authoring-guide-v4.md","b273e0e0c66b6b6a0b6ee611422dca8b24ba8862aa7ad823d05b0d688875c0da"],
    ["candidate_v5_authoring_guide","docs/adventure-candidates/authoring-guide-v5.md","aba77d02a8dfa962a6e97c9976bbb1f9eb4fa6ca10c2699c950b5df5f79a7052"],
    ["candidate_semantic_authoring_guide","docs/adventure-candidates/authoring-guide-v6.md","aba074aabc0116480de417f55ea76648259c7a33ee728e75b2d06d672b41735b"],
    ["candidate_v6_contract","docs/adventure-candidates-v6-bm26b.md","8b18cd203a1c75a6e6d773800bcd92ee80926082b864352897fb085fd613dd7e"],
    ["candidate_v6_authoring_guide","docs/adventure-candidates/authoring-guide-candidate-v6-bm26b.md","24a23dbbae65eb0b75ba9a130248f06be5c914b776e2d00ef68ac67bde48ec2d"],
    ["candidate_v6_schema","docs/adventure-candidates/v6.schema.json","7a1934c5dd1f4527f40499cc8c3858b4eb4cec574fba9dafdeb619aecb5efb74"],
    ["hero_operation_intent_schema","docs/adventure-candidates/v6-hero-operation-intent.schema.json","f5de965b5d74af149d3f96058707ca52c450ac4641db6ffd2f5dad5f26c5fbf5"],
    ["operation_settlement_schema","docs/adventure-candidates/v6-operation-settlement.schema.json","d8eef556baaa7fb05fc1464d376d28513718afcf8f62d39e7fa52ee6554a1c0a"],
    ["canonical_parser_procedure",".agents/skills/story-to-game/parser.md","f13f66c3a8137e143d6d3994d96ce8ce01ed38362af7b2f6ab36427e1c97df1b"],
    ["canonical_setting_procedure",".agents/skills/story-to-game/settings.md","3ff544e0b05f44f658dfff3c03898bb9822bbfe54cf01df11cc089f26baf06bc"],
    ["rules_readme","rules/README.md","d9b16be4447dd0aa53e5a7e56b2a9b591c2b07868ac209bf2aa615c1af03d14d"],
    ["license_notice","NOTICE","cb3e26eba778b487b92d213a18c1474d98b72ad678c088d6633955a17621a4bf"]
  ];
  const t = id => ({text_id:id});
  const e = (anchor, source="botanical_contracts") => [{source,anchor,derivation:"authored"}];
  const always = {op:"always"};
  const all = (...conditions) => ({op:"all",conditions});
  const any = (...conditions) => ({op:"any",conditions});
  const flag = (suffix,value=true) => ({op:"flag",flag:"flag.bmb."+suffix,value});
  const cf = (suffix,value=true) => ({op:"campaign_fact",fact:"fact.bmb."+suffix,value});
  const qs = (suffix,...states) => ({op:"quest_status",quest:"quest.bmb."+suffix,states});
  const es = (suffix,state) => ({op:"encounter_status",encounter:"encounter.bmb."+suffix,state});
  const resolved = suffix => any(es(suffix,"peaceful"),es(suffix,"combat"));
  const light = rounds => ({op:"carried_light",active:true,minimum_rounds:rounds});
  const ss = (suffix,state) => ({op:"source_state",source:"source.bmb."+suffix,state});
  const fct = (ids,min,max=min) => ({op:"facts",facts:ids,minimum:min,maximum:max});
  const known = suffix => fct(["fact.bmb."+suffix],1);
  const unknown = suffix => fct(["fact.bmb."+suffix],0);
  const obs = ["herbarium","glasshouse","cistern","court"].map(x=>"observation.bmb."+x);
  const observations = (min,max=min) => fct(obs,min,max);
  const co = value => ({op:"container_open",container:"container.bmb.herbarium_cabinet",value});
  const phase = value => ({op:"span_phase",span:"span.bmb.west",phase:value});
  const transition = (quest,from_states,to_state) => ({op:"transition_quest",quest:"quest.bmb."+quest,from_states,to_state});
  const learn = fact => ({op:"learn",fact});
  const setFlag = suffix => ({op:"set_flag",flag:"flag.bmb."+suffix,value:true});
  const setCF = suffix => ({op:"set_campaign_fact",fact:"fact.bmb."+suffix});
  const claim = (event,variant) => ({op:"claim_reward",event:"reward.bmb."+event,variant});
  const resolve = (suffix,method) => ({op:"resolve_encounter",encounter:"encounter.bmb."+suffix,method});
  const msg = (text,when=always) => ({when,text:t(text)});
  const result = (effects=[],messages=[]) => ({effects,messages:messages.map(x=>typeof x==="string"?msg(x):x)});
  const ir = {
    format:"adventure-candidate",schema_version:6,profile:"authored-district-v6",
    id:"blackmarsh_botanical",campaign:"blackmarsh",package_version:1,
    title:t("bmb.title"),text_catalog:"blackmarsh_botanical",rules_pdf:"rules/SRD_CC_v5.2.pdf",
    sources:sourceRows.map(([id,path,sha256_lf])=>({id,path:packet+path,sha256_lf})),
    entry:"loc.bmu.gate",party_size:4,entry_level:4,
    reward_review:"Reviewed bm25c-g1-v1, ## Reward contract and paper invariants: core 400+900+900+2400+3200+2400+2000+2800 = 15000 party XP / 360 gp. Partial maximum 12600/240; herbarium+detour+ledger+partial 6000/100; abandoned maximum 11800/200. Annex is independent 900/0 scene plus 0/40 report. BM23 quartet starts 2775 each and reaches 6525 each; actual level-five confirmation and selections remain required. Safe-access owner cannot be represented faithfully under the supplied quest/encounter ownership rule; see generation-report.md.",
    extends:[
      {package:"blackmarsh_opening",package_version:1},
      {package:"blackmarsh_undercastle",package_version:3,sites:["site.bm.castle"],
       locations:[{id:"loc.bmu.gate",site:"site.bm.castle",name:t("bmb.route.town_apron.back")}],
       actors:[{id:"actor.bmu.ilvaren",location:"loc.bmu.gate"}]},
      {package:"blackmarsh_undercastle_l2",package_version:1}
    ],
    assets:[],sites:[],locations:[],routes:[],actors:[],flags:[],campaign_facts:[],facts:[],
    items:[],item_sources:[],documents:[],caches:[],containers:[],personal_supplies:[],
    authored_spans:[],authored_objects:[],quests:[],rewards:[],encounters:[],actions:[],scenes:[]
  };
  const asset = (suffix,role,subjects,visibility,anchor) => ir.assets.push({id:"asset.bmb."+suffix,evidence:e(anchor),role,status:"pending_visual_review",subjects,visibility});
  asset("map","site_map",["site.bmb.dwellings"],"exterior","## Individually releasable asset briefs / G1-ASSET-MAP");
  ir.sites.push({id:"site.bmb.dwellings",evidence:e("## Identity inventory / Site"),name:t("bmb.site.name"),source_key:"blackmarsh.hex.0814",map_asset:"asset.bmb.map"});
  const descriptions = {
    apron:{fallback:t("bmb.apron.description")},
    fork:{fallback:t("bmb.fork.unrepaired"),variants:[{when:phase("repaired"),text:t("bmb.fork.repaired")}]},
    herbarium:{fallback:t("bmb.herbarium.dark"),variants:[{when:light(1),text:t("bmb.herbarium.lit")}]},
    glasshouse:{fallback:t("bmb.glasshouse.unresolved"),variants:[{when:es("glasshouse","peaceful"),text:t("bmb.glasshouse.peaceful")},{when:es("glasshouse","combat"),text:t("bmb.glasshouse.combat_resolved")}]},
    cistern:{fallback:t("bmb.cistern.dark"),variants:[{when:light(1),text:t("bmb.cistern.lit")}]},
    court:{fallback:t("bmb.court.unresolved"),variants:[{when:all(flag("vents_closed"),flag("drain_open"),flag("frame_released"),cf("experiment_isolated")),text:t("bmb.court.isolated")},{when:resolved("court"),text:t("bmb.court.resolved")}]},
    east_walk:{fallback:t("bmb.east.description")},
    annex:{fallback:t("bmb.annex.unresolved"),variants:[{when:all(resolved("annex"),flag("annex_repaired")),text:t("bmb.annex.repaired")},{when:all(resolved("annex"),flag("annex_inspected"),flag("annex_repaired",false)),text:t("bmb.annex.inspected")},{when:all(resolved("annex"),flag("annex_inspected",false)),text:t("bmb.annex.resolved")}]}
  };
  for (const suffix of Object.keys(descriptions)) {
    const dark = suffix==="herbarium"||suffix==="cistern";
    const location={id:"loc.bmb."+suffix,evidence:e("## Identity inventory / Locations"),site:"site.bmb.dwellings",name:t("bmb.location."+suffix+".name"),description:descriptions[suffix],lighting:dark?"dark":"bright",map_layer:dark?"interior":"exterior",initially_known:false,map_reveal:"on_visit",kindling_fire:false};
    if(suffix==="apron") location.rest={profile:"existing_srd52_hub_rest",short_rest:true,long_rest_gp:null};
    ir.locations.push(location);
    asset(suffix,"background",[location.id],dark?"revealed_interior":"exterior","## Individually releasable asset briefs / "+({apron:"G1-ASSET-APRON",fork:"G1-ASSET-APRON",herbarium:"G1-ASSET-HERBARIUM",glasshouse:"G1-ASSET-GLASS",cistern:"G1-ASSET-CISTERN",court:"G1-ASSET-COURT",east_walk:"G1-ASSET-APRON",annex:"G1-ASSET-ANNEX"}[suffix]));
  }
  const routeRows=[
    ["town_apron","loc.bmu.gate","loc.bmb.apron",1800,cf("admitted"),"passage"],
    ["apron_fork","loc.bmb.apron","loc.bmb.fork",50,always,"local"],
    ["fork_herbarium","loc.bmb.fork","loc.bmb.herbarium",20,always,"local"],
    ["west_span","loc.bmb.fork","loc.bmb.glasshouse",20,phase("repaired"),"local"],
    ["fork_east","loc.bmb.fork","loc.bmb.east_walk",200,always,"local"],
    ["east_glasshouse","loc.bmb.east_walk","loc.bmb.glasshouse",30,always,"local"],
    ["glasshouse_cistern","loc.bmb.glasshouse","loc.bmb.cistern",30,resolved("glasshouse"),"local"],
    ["cistern_court","loc.bmb.cistern","loc.bmb.court",20,always,"local"],
    ["court_east","loc.bmb.court","loc.bmb.east_walk",80,always,"local"],
    ["east_annex","loc.bmb.east_walk","loc.bmb.annex",30,cf("annex_admitted"),"local"]
  ];
  for(const [suffix,start,end,duration_rounds,requires,kind] of routeRows) ir.routes.push({id:"route.bmb."+suffix,evidence:e("## Graph, measured geometry and time / "+suffix),start,end,outbound_label:t("bmb.route."+suffix+".out"),return_label:t("bmb.route."+suffix+".back"),kind,duration_rounds,requires,bidirectional:true});
  for(const suffix of ["samples_documented","herbarium_alerted","vents_closed","drain_open","frame_released","annex_inspected","annex_repaired","offer_refused"]) ir.flags.push({id:"flag.bmb."+suffix,evidence:e("## Identity inventory / Existing-semantic boolean flags"),initial:false});
  for(const suffix of ["admitted","safe_access","experiment_isolated","annex_admitted"]) ir.campaign_facts.push({id:"fact.bmb."+suffix,evidence:e("## Identity inventory / Campaign facts"),type:"boolean"});
  for(const [suffix,text] of [["east_plan","bmb.message.detour.surveyed"],["west_support","bmb.message.span.scouted"],["research_method","bmb.message.method.read"]]) ir.facts.push({id:"fact.bmb."+suffix,evidence:e("## Identity inventory / Ordinary knowledge facts"),text:t(text)});
  for(const suffix of ["herbarium","glasshouse","cistern","court"]) ir.facts.push({id:"observation.bmb."+suffix,evidence:e("### Existing actions expressed exactly / Chart each dwelling"),text:t("bmb.choice.chart."+suffix)});
  for(const suffix of ["spider_1","spider_2","glass_tree_1","glass_tree_2","court_tree_1","court_tree_2","annex_tree_1","annex_tree_2"]) {
    const location=suffix.startsWith("spider")?"herbarium":suffix.startsWith("glass")?"glasshouse":suffix.startsWith("court")?"court":"annex";
    ir.actors.push({id:"actor.bmb."+suffix,evidence:e("## Identity inventory / Creature actors"),location:"loc.bmb."+location,name:t("bmb.actor."+suffix+".name")});
  }
  asset("spider_portrait","portrait",["actor.bmb.spider_1","actor.bmb.spider_2"],"dialogue","## Individually releasable asset briefs / G1-ASSET-SPIDER");
  asset("tree_portrait","portrait",ir.actors.filter(a=>a.id.includes("tree")).map(a=>a.id),"dialogue","## Individually releasable asset briefs / G1-ASSET-TREE");
  for(const [suffix,location,weight] of [["ledger","herbarium",1],["sample_record","cistern",1],["cabinet_key","herbarium",0.1]]) {
    ir.items.push({id:"item.bmb."+suffix,evidence:e("### Existing actions expressed exactly / Item weights"),name:t("bmb.item."+suffix+".name"),weight_lb:weight,kind:"quest_bundle",sale_value_gp:0});
    ir.item_sources.push({id:"source.bmb."+suffix,evidence:e("## Identity inventory / Items/sources"),location:"loc.bmb."+location,item:"item.bmb."+suffix,visible_when:suffix==="sample_record"?all(light(1),flag("samples_documented")):light(1),initially_revealed:suffix!=="sample_record",quantity:1,transferable:true,leave_policy:"return_to_source"});
  }
  ir.documents.push(
    {id:"document.bmb.ledger",evidence:e("## Four dwellings and fixed scene writing / Herbarium house — loc.bmb.herbarium","botanical_manuscript"),location:"loc.bmb.herbarium",text:t("bmb.document.ledger"),available_when:ss("ledger","carried"),portable:true},
    {id:"document.bmb.sample_record",evidence:e("## Four dwellings and fixed scene writing / Cistern research dwelling — loc.bmb.cistern","botanical_manuscript"),location:"loc.bmb.cistern",text:t("bmb.document.sample_record"),available_when:ss("sample_record","carried"),portable:true},
    {id:"document.bmb.boundary",evidence:e("### Existing actions expressed exactly / Root controls inspection"),location:"loc.bmb.court",text:t("bmb.document.boundary"),available_when:qs("safety","active","reported"),portable:false}
  );
  ir.caches.push({id:"cache.bmb.herbarium_choice",evidence:e("## Reward contract and paper invariants / Cabinet contents"),location:"loc.bmb.herbarium",perception_dc:14,policy:"first_lit_inspection_each_living_member_no_retry",gear_pool:["shortbow","longbow","shortsword","leather","studded_leather","chain_shirt","thieves_tools"],selection:"one_missing_usable_or_none_frozen_on_discovery",reward_note:"Optional separate equipment source; no essential records/key, rapier, materials, gold or living-guardian loot. Capacity refusal leaves the source available."});
  ir.containers.push({id:"container.bmb.herbarium_cabinet",evidence:e("## Identity inventory / Cache/object/span"),location:"loc.bmb.herbarium",name:t("bmb.choice.cabinet.inspect"),lock:{tool:"thieves_tools",ability:"dexterity",skill:"sleight_of_hand",dc:15},requires_light:true,force:{method:"no_roll",adaptation:"Legacy definition only; v6 HP-owned cabinet refuses frozen force_container. Actual damage_authored_object uses AC15/HP10 and shared Attack round with delayed noise.",noise:{encounter:"encounter.bmb.herbarium",warning:t("bmb.confirmation.cabinet.noise")}},contents:{gp:0,items:["potion_of_healing","potion_of_healing"]},contents_policy:"take_action"});
  ir.authored_objects.push({id:"object.bmb.herbarium_cabinet",evidence:e("## Exact world actions and missing-operation boundary / damage_authored_object"),location:"loc.bmb.herbarium",container:"container.bmb.herbarium_cabinet",key_item:"item.bmb.cabinet_key",key_source:"source.bmb.cabinet_key",noise_encounter:"encounter.bmb.herbarium",material:"wood",armor_class:15,hp_max:10,immunities:["poison","psychic"],unlock_rounds:10});
  ir.personal_supplies.push({id:"supply.bmb.rope",evidence:e("## Exact world actions and missing-operation boundary / purchase_personal_supply"),location:"loc.bmu.gate",item:"rope",price_gp:1,quantity:1,weight_lb:5});
  ir.authored_spans.push({id:"span.bmb.west",evidence:e("## Graph, measured geometry and time"),endpoints:["loc.bmb.fork","loc.bmb.glasshouse"],detour_locations:["loc.bmb.fork","loc.bmb.east_walk"],gap_feet:5,runup_feet:10,drop_feet:2,scout_rounds:20,repair_rounds:100,preparation_rounds:100,detour_rounds:100,repair_dc:10,repair_ability:"dexterity",repair_skill:"sleight_of_hand",rope_item:"rope",spikes_item:"iron_spikes",spikes_consumed:2,initial_phase:"prepared"});
  const questRows=[
    ["survey",["unavailable","offered","active","full","partial","abandoned"],["full","partial","abandoned"],"full"],
    ["ledger",["unavailable","active","delivered"],["delivered"],"delivered"],
    ["samples",["unavailable","active","delivered"],["delivered"],"delivered"],
    ["safety",["unavailable","active","reported"],["reported"],"reported"],
    ["annex",["unavailable","offered","active","resolved","declined"],["resolved","declined"],"resolved"]
  ];
  for(const [suffix,states,terminal,success] of questRows) ir.quests.push({id:"quest.bmb."+suffix,evidence:e("## Identity inventory / Quest states"),title:t("bmb.quest."+suffix),objective:t("bmb.objective."+suffix),giver:"actor.bmu.ilvaren",states,initial:"unavailable",terminal,required_success:[success]});
  const rewardRows=[
    ["herbarium",null,[["resolved",400,0]]],["glasshouse",null,[["resolved",900,0]]],["court",null,[["resolved",900,0]]],
    ["safe_access",null,[["repair",2400,0],["detour",2400,0]]],
    ["survey","survey",[["full",3200,160],["partial",800,40],["abandoned",0,0]]],
    ["ledger","ledger",[["delivered",2400,60]]],["samples","samples",[["delivered",2000,60]]],
    ["safety","safety",[["reported",2800,80]]],["annex",null,[["resolved",900,0]]],["annex_report","annex",[["resolved",0,40]]]
  ];
  for(const [suffix,quest,variants] of rewardRows) {
    const r={id:"reward.bmb."+suffix,evidence:e("## Reward contract and paper invariants / "+suffix),policy:"once_per_campaign_instance",variants:variants.map(([id,party_xp,gp])=>quest?{id,party_xp,gp,quest_status:id}:{id,party_xp,gp})};
    if(quest) r.quest="quest.bmb."+quest;
    if(suffix==="ledger"||suffix==="samples") r.consumes_source="source.bmb."+(suffix==="samples"?"sample_record":"ledger");
    ir.rewards.push(r);
  }
  function geometry(width,herbarium=false) {
    const surfaces=[],blocked_cells=[],climb_links=[];
    for(let y=0;y<width;y++)for(let x=0;x<width;x++){
      if(herbarium&&y<=2&&(x===0||x===13||x===14)) blocked_cells.push({x,y});
      else surfaces.push({x,y,height_feet:herbarium&&y<=2?10:0});
    }
    if(herbarium) {
      for(const x of [3,4,9,10]) climb_links.push({id:"link.bmb.gallery.hero."+x,footprint:1,start:{x,y:3},end:{x,y:2},swept_columns:[x],vertical_feet:10,horizontal_feet:5,normal_cost_feet:25,climb_cost_feet:15,bidirectional:true});
      for(const x of [3,9]) climb_links.push({id:"link.bmb.gallery.spider."+x,footprint:2,start:{x,y:3},end:{x,y:1},swept_columns:[x,x+1],vertical_feet:10,horizontal_feet:10,normal_cost_feet:30,climb_cost_feet:20,bidirectional:true});
    }
    return {profile:"uniform-stand-surfaces-v1",surfaces,blocked_cells,ceiling_feet:herbarium?20:null,climb_links};
  }
  for(const suffix of ["herbarium","glasshouse","court","annex"]) {
    const spider=suffix==="herbarium",width=spider?15:21;
    const prefix=spider?"spider":suffix==="glasshouse"?"glass_tree":suffix+"_tree";
    const combatants=[1,2].map(n=>({actor:"actor.bmb."+prefix+"_"+n,creature:{kind:"srd",srd_ref:spider?"Giant Spider":"Awakened Tree"},x:n===1?3:spider?9:14,y:3,facing:"S",recoverable_gear:[],...(spider?{}:{second_language:"elvish"})}));
    ir.encounters.push({id:"encounter.bmb."+suffix,evidence:e(spider?"### Declared herbarium gallery and legal paths":"## Exact rules, arenas and spider aftermath"),location:"loc.bmb."+suffix,width,height:width,deployment:"attacking",approach:"S",combatants,trigger:"explicit_confirmed_action",salvage:"dead_actors_declared_gear_only",reward_event:"reward.bmb."+suffix,reward_variant:"resolved",recovery:"explicit_precombat_campaign_and_party_checkpoint",noise_locations:spider?["loc.bmb.herbarium"]:[],geometry:geometry(width,spider)});
  }
  function action(id,location,label,requires,duration,effects=[],messages=[],extra={}) {
    const a={id:"action.bmb."+id,evidence:e("### Existing actions expressed exactly"),location:location.startsWith("loc.")?location:"loc.bmb."+location,label:t("bmb."+label),requires,duration_rounds:duration,resolution:{kind:"fixed",result:result(effects,messages)},...extra};
    ir.actions.push(a);return a.id;
  }
  function operation(id,location,label,requires,op,success=result(),failure=result()) {
    return action(id,location,label,requires,0,[],[],{evidence:e("## Exact world actions and missing-operation boundary / "+op.op),resolution:{kind:"hero_operation",operation:op,success,failure}});
  }
  function scene(id,location,requires,paragraphs=[],actions=[],extra={}) {
    const s={id:"scene.bmb."+id,evidence:e("## Four dwellings and fixed scene writing","botanical_manuscript"),location:location.startsWith("loc.")?location:"loc.bmb."+location,requires,paragraphs:paragraphs.map(t),actions,...extra};ir.scenes.push(s);return s.id;
  }
  const leave=action("leave_dialogue","loc.bmu.gate","choice.leave_dialogue",always,0,[],[],{navigation:{kind:"dismiss"}});
  const accept=action("accept","loc.bmu.gate","choice.accept",qs("survey","offered"),0,[transition("survey",["offered"],"active"),setCF("admitted")],["bmb.accepted"],{speaker:"actor.bmu.ilvaren"});
  const refuse=action("refuse","loc.bmu.gate","choice.refuse",qs("survey","offered"),0,[setFlag("offer_refused")],["bmb.refused"],{speaker:"actor.bmu.ilvaren"});
  for(const [suffix,min,max] of [["full",4,4],["partial",1,3],["abandon",0,0]]) {
    const terminal=suffix==="abandon"?"abandoned":suffix;
    action("report."+suffix,"loc.bmu.gate","choice.report."+suffix,all(qs("survey","active"),observations(min,max)),0,[transition("survey",["active"],terminal),claim("survey",terminal)],["bmb.report."+terminal,"bmb.ending."+terminal],{speaker:"actor.bmu.ilvaren",...(suffix==="full"?{}:{confirmation:t("bmb.confirmation.report."+suffix)})});
  }
  for(const [quest,source] of [["ledger","ledger"],["samples","sample_record"]]) action(quest+".deliver","loc.bmu.gate","choice."+quest+".deliver",all(qs(quest,"active"),ss(source,"carried")),0,[{op:"consume_source",source:"source.bmb."+source},transition(quest,["active"],"delivered"),claim(quest,"delivered")],["bmb."+quest+".delivered"],{speaker:"actor.bmu.ilvaren"});
  action("safety.report","loc.bmu.gate","choice.safety.report",all(qs("safety","active"),cf("experiment_isolated")),0,[transition("safety",["active"],"reported"),claim("safety","reported")],["bmb.safety.reported"],{speaker:"actor.bmu.ilvaren"});
  operation("supply.rope","loc.bmu.gate","choice.supply.rope",always,{op:"purchase_personal_supply",supply:"supply.bmb.rope",hero:"selected_living_hero"});
  const confirmed={op:"confirmed_party_level",level:5};
  const annexAccept=action("annex.accept","loc.bmu.gate","choice.annex.accept",all(qs("annex","offered"),qs("survey","full"),confirmed),0,[transition("annex",["offered"],"active"),setCF("annex_admitted")],["bmb.annex.accepted"],{speaker:"actor.bmu.ilvaren"});
  const annexDefer=action("annex.defer","loc.bmu.gate","choice.annex.defer",qs("annex","offered"),0,[],["bmb.annex.deferred"],{speaker:"actor.bmu.ilvaren"});
  const annexDecline=action("annex.decline","loc.bmu.gate","choice.annex.decline",qs("annex","offered"),0,[transition("annex",["offered"],"declined")],["bmb.annex.declined"],{speaker:"actor.bmu.ilvaren",confirmation:t("bmb.confirmation.annex.decline")});
  action("annex.report","loc.bmu.gate","choice.annex.report",all(qs("annex","active"),resolved("annex"),flag("annex_inspected"),flag("annex_repaired")),0,[transition("annex",["active"],"resolved"),claim("annex_report","resolved")],["bmb.annex.reported","bmb.ending.annex"],{speaker:"actor.bmu.ilvaren"});
  scene("offer.initial","loc.bmu.gate",qs("survey","unavailable"),["bmb.offer","bmb.offer.partial_terms"],[accept,refuse,leave],{speaker:"actor.bmu.ilvaren",on_talk:[transition("survey",["unavailable"],"offered")]});
  scene("offer.reconsider","loc.bmu.gate",qs("survey","offered"),["bmb.offer","bmb.offer.partial_terms"],[accept,refuse,leave],{speaker:"actor.bmu.ilvaren"});
  scene("gate.active","loc.bmu.gate",qs("survey","active"),["bmb.active"],["action.bmb.report.full","action.bmb.report.partial","action.bmb.report.abandon",leave],{speaker:"actor.bmu.ilvaren"});
  scene("gate.independent","loc.bmu.gate",always,[],["action.bmb.ledger.deliver","action.bmb.samples.deliver","action.bmb.safety.report","action.bmb.supply.rope","action.bmb.annex.report",leave],{speaker:"actor.bmu.ilvaren"});
  scene("annex.offer.first","loc.bmu.gate",all(qs("survey","full"),confirmed,qs("annex","unavailable")),["bmb.annex.offer"],[annexAccept,annexDefer,annexDecline,leave],{speaker:"actor.bmu.ilvaren",on_talk:[transition("annex",["unavailable"],"offered")]});
  scene("annex.offer.open","loc.bmu.gate",qs("annex","offered"),["bmb.annex.offer"],[annexAccept,annexDefer,annexDecline,leave],{speaker:"actor.bmu.ilvaren"});
  scene("east.annex_disclosed","east_walk",qs("annex","offered","active","resolved","declined"),["bmb.east.annex_disclosed"]);
  for(const location of ["fork","glasshouse"]) {
    const stem=location==="fork"?"":".far_bank";
    const ids=[];
    for(const mode of ["running","standing"]) ids.push(operation("scout_span"+stem+"."+mode,location,"choice.span.scout",any(phase("prepared"),phase("needs_preparation")),{op:"scout_span",span:"span.bmb.west",hero:"selected_living_hero",jump_mode:mode},result([learn("fact.bmb.west_support")],["bmb.message.span.scouted"])));
    ids.push(operation("prepare_repair_retry"+stem,location,"choice.span.prepare",phase("needs_preparation"),{op:"prepare_repair_retry",span:"span.bmb.west",hero:"selected_living_hero"},result([],["bmb.message.span.prepared"])));
    for(const acquired of [false,true]) ids.push(operation("attempt_repair"+stem+(acquired?".access_known":""),location,"choice.span.repair",all(phase("prepared"),cf("safe_access",acquired)),{op:"attempt_repair",span:"span.bmb.west",hero:"selected_living_hero"},result(acquired?[]:[setCF("safe_access"),claim("safe_access","repair")],["bmb.message.span.success"]),result([],["bmb.message.span.failure"])));
    scene("span"+stem,location,always,[],ids);
  }
  for(const location of ["fork","east_walk"]) {
    const ids=[];
    for(const acquired of [false,true]) ids.push(operation("survey_detour."+location+(acquired?".access_known":""),location,"choice.detour.survey",cf("safe_access",acquired),{op:"survey_detour",span:"span.bmb.west"},result([learn("fact.bmb.east_plan"),...(acquired?[]:[setCF("safe_access"),claim("safe_access","detour")])],["bmb.message.detour.surveyed"])));
    scene("detour."+location,location,always,[],ids);
  }
  const isolate=action("herbarium.isolate","herbarium","choice.herbarium.isolate",all(es("herbarium","unresolved"),flag("herbarium_alerted",false),light(20)),20,[],[],{confirmation:t("bmb.confirmation.herbarium.risk"),resolution:{kind:"skill_check",attempt:"attempt.bmb.herbarium_isolate",ability:"dexterity",skill:"stealth",dc:14,policy:"selected_living_hero_once_per_party",success:result([resolve("herbarium","peaceful")],["bmb.message.herbarium.isolated"]),failure:result([setFlag("herbarium_alerted"),{op:"start_encounter",encounter:"encounter.bmb.herbarium"}],["bmb.message.herbarium.alerted"])}});
  const read=action("ledger.read","herbarium","choice.ledger.read",all(light(10),unknown("research_method"),any(ss("ledger","available"),ss("ledger","carried"))),10,[learn("fact.bmb.research_method")],["bmb.message.method.read","bmb.document.ledger"]);
  const takeLedger=action("ledger.take","herbarium","choice.ledger.take",all(light(1),ss("ledger","available"),qs("ledger","unavailable")),0,[{op:"take_source",source:"source.bmb.ledger"},transition("ledger",["unavailable"],"active")]);
  const takeLedgerAgain=action("ledger.take.returned","herbarium","choice.ledger.take",all(light(1),ss("ledger","available"),qs("ledger","active")),0,[{op:"take_source",source:"source.bmb.ledger"}]);
  const takeKey=action("key.take","herbarium","choice.key.take",all(light(1),ss("cabinet_key","available")),0,[{op:"take_source",source:"source.bmb.cabinet_key"}]);
  const inspectCache=action("cabinet.inspect","herbarium","choice.cabinet.inspect",all(light(1),co(true),resolved("herbarium")),1,[{op:"inspect_cache",cache:"cache.bmb.herbarium_choice"}],[],{once:true});
  const unlock=operation("cabinet.unlock","herbarium","choice.cabinet.unlock",all(light(10),co(false),ss("cabinet_key","carried")),{op:"unlock_container",container:"container.bmb.herbarium_cabinet",key_source:"source.bmb.cabinet_key",hero:"selected_living_hero"},result([],[msg("bmb.cabinet.open",co(true))]));
  const damage=operation("cabinet.attack","herbarium","choice.cabinet.attack",all(light(1),co(false)),{op:"damage_authored_object",object:"object.bmb.herbarium_cabinet",hero:"selected_living_hero"},result([],[msg("bmb.cabinet.open",co(true))]));
  const potions=action("cabinet.potions","herbarium","choice.cabinet.potions",all(light(1),co(true),{op:"container_taken",container:"container.bmb.herbarium_cabinet",value:false}),0,[{op:"take_container",container:"container.bmb.herbarium_cabinet"}]);
  const equipment=action("cabinet.equipment","herbarium","choice.cabinet.equipment",all(light(1),co(true),{op:"cache_revealed",cache:"cache.bmb.herbarium_choice",value:true}),0);
  const webAttack=operation("web.attack","herbarium","choice.web.attack",es("herbarium","combat"),{op:"free_retained_web",encounter:"encounter.bmb.herbarium",hero:"selected_living_hero"});
  const webApproach=operation("web.approach","herbarium","choice.web.approach",es("herbarium","combat"),{op:"approach_retained_web",encounter:"encounter.bmb.herbarium",hero:"selected_living_hero"});
  scene("herbarium.actions","herbarium",always,[],[isolate,read,takeLedger,takeLedgerAgain,takeKey,inspectCache,unlock,damage,potions,equipment,webAttack,webApproach]);
  scene("herbarium.ledger_available","herbarium",all(light(1),ss("ledger","available")),["bmb.herbarium.ledger_available"]);
  scene("herbarium.key_available","herbarium",all(light(1),ss("cabinet_key","available")),["bmb.herbarium.key_available"]);
  scene("herbarium.records_taken","herbarium",all(light(1),any(ss("ledger","carried"),ss("ledger","consumed")),any(ss("cabinet_key","carried"),ss("cabinet_key","consumed"))),["bmb.herbarium.records_taken"]);
  scene("herbarium.gallery","herbarium",light(1),["bmb.herbarium.gallery"]);
  scene("herbarium.guarded","herbarium",all(light(1),es("herbarium","unresolved")),["bmb.herbarium.guarded"]);
  scene("herbarium.peaceful","herbarium",all(light(1),es("herbarium","peaceful")),["bmb.herbarium.peaceful"]);
  scene("herbarium.combat_resolved","herbarium",all(light(1),es("herbarium","combat")),["bmb.herbarium.combat_resolved"]);
  scene("cabinet.open","herbarium",all(light(1),co(true)),["bmb.cabinet.open"]);
  const glassInspect=action("glasshouse.inspect","glasshouse","choice.glasshouse.inspect",es("glasshouse","unresolved"),10);
  scene("glasshouse.inspect","glasshouse",es("glasshouse","unresolved"),[],[glassInspect]);
  const courtInspect=action("court.inspect","court","choice.court.inspect",qs("safety","unavailable"),10,[transition("safety",["unavailable"],"active")]);
  scene("court.inspect","court",always,[],[courtInspect]);
  for(const suffix of ["glasshouse","court","annex"]) for(const n of [1,2]) {
    const actor="actor.bmb."+(suffix==="glasshouse"?"glass_tree":suffix+"_tree")+"_"+n;
    const before="bmb."+suffix+"."+(suffix==="court"?"requirements":"boundary")+"."+n;
    const req=suffix==="court"?all(es(suffix,"unresolved"),known("research_method"),flag("samples_documented")):es(suffix,"unresolved");
    const agree=action(suffix+".agree."+n,suffix,"choice."+suffix+".agree",req,20,[resolve(suffix,"peaceful")],["bmb."+suffix+".agreed."+n],{speaker:actor});
    scene(suffix+".speaker."+n,suffix,es(suffix,"unresolved"),[before],[agree],{speaker:actor});
    scene(suffix+".agreed."+n,suffix,es(suffix,"peaceful"),["bmb."+suffix+".agreed."+n],[],{speaker:actor});
  }
  for(const suffix of ["herbarium","glasshouse","court","annex"]) {
    const attack=action(suffix+".attack",suffix,"choice."+suffix+".attack",es(suffix,"unresolved"),0,[{op:"start_encounter",encounter:"encounter.bmb."+suffix}]);
    action(suffix+".combat_resolved",suffix,"choice."+suffix+".attack",es(suffix,"unresolved"),0,[resolve(suffix,"combat")],[],{trigger:"combat_resolved",encounter:"encounter.bmb."+suffix});
    scene(suffix+".combat_option",suffix,es(suffix,"unresolved"),[],[attack]);
  }
  const record=action("samples.record","cistern","choice.samples.record",all(light(100),flag("samples_documented",false)),100,[setFlag("samples_documented"),{op:"reveal_source",source:"source.bmb.sample_record"}],["bmb.message.samples.recorded"],{once:true});
  const takeSamples=action("samples.take","cistern","choice.samples.take",all(light(1),flag("samples_documented"),ss("sample_record","available"),qs("samples","unavailable")),0,[{op:"take_source",source:"source.bmb.sample_record"},transition("samples",["unavailable"],"active")]);
  const takeSamplesAgain=action("samples.take.returned","cistern","choice.samples.take",all(light(1),flag("samples_documented"),ss("sample_record","available"),qs("samples","active")),0,[{op:"take_source",source:"source.bmb.sample_record"}]);
  scene("cistern.actions","cistern",always,[],[record,takeSamples,takeSamplesAgain]);
  const vents=action("vents.close","court","choice.vents.close",all(resolved("court"),qs("safety","active"),flag("vents_closed",false),flag("drain_open",false),flag("frame_released",false)),30,[setFlag("vents_closed")],["bmb.message.vents.closed"]);
  const drain=action("drain.open","court","choice.drain.open",all(resolved("court"),qs("safety","active"),flag("vents_closed"),flag("drain_open",false),flag("frame_released",false)),30,[setFlag("drain_open")],["bmb.message.drain.open"]);
  const frame=action("frame.release","court","choice.frame.release",all(resolved("court"),qs("safety","active"),flag("vents_closed"),flag("drain_open"),flag("frame_released",false)),40,[setFlag("frame_released"),setCF("experiment_isolated")],["bmb.message.frame.released"]);
  scene("court.isolation","court",resolved("court"),[],[vents,drain,frame]);
  for(const suffix of ["herbarium","glasshouse","cistern","court"]) {
    const reqs=[fct(["observation.bmb."+suffix],0)];
    if(suffix==="herbarium"||suffix==="cistern") reqs.push(light(10));
    if(suffix!=="cistern") reqs.push(resolved(suffix));
    const chart=action("chart."+suffix,suffix,"choice.chart."+suffix,all(...reqs),10,[learn("observation.bmb."+suffix)],[],{once:true});
    scene("chart."+suffix,suffix,always,[],[chart]);
  }
  const annexInspect=action("annex.inspect","annex","choice.annex.inspect",all(qs("annex","active"),resolved("annex"),flag("annex_inspected",false)),20,[setFlag("annex_inspected")],["bmb.message.annex.inspected"]);
  const annexRepair=action("annex.repair","annex","choice.annex.repair",all(qs("annex","active"),resolved("annex"),flag("annex_inspected"),flag("annex_repaired",false)),100,[setFlag("annex_repaired")],["bmb.message.annex.repaired"]);
  scene("annex.intervention","annex",qs("annex","active"),[],[annexInspect,annexRepair]);
  action("document.ledger","herbarium","choice.ledger.read",ss("ledger","carried"),0,[],[],{navigation:{kind:"document",document:"document.bmb.ledger"}});
  return ir;
}
function yaml(value, indent=0) {
  const pad=" ".repeat(indent);
  if(Array.isArray(value)) {
    if(!value.length)return "[]";
    return value.map(v=>pad+"- "+(v!==null&&typeof v==="object"?"\n"+yaml(v,indent+2):JSON.stringify(v))).join("\n");
  }
  if(value!==null&&typeof value==="object") {
    if(!Object.keys(value).length)return "{}";
    return Object.entries(value).map(([k,v])=>pad+k+": "+(v!==null&&typeof v==="object"?(Array.isArray(v)&&!v.length?"[]":"\n"+yaml(v,indent+2)):JSON.stringify(v))).join("\n");
  }
  return JSON.stringify(value);
}
const notice = "This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.";
const candidateText = "# Raw independent source-only trial: procedure-v2/run-01.\n# Representation gaps are recorded in generation-report.md; no validation is claimed.\n# "+notice+"\n"+yaml(authorCandidate())+"\n";
const outputRoot = "C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01/docs/adventures/blackmarsh/imports/botanical-v1/trials/procedure-v2/run-01";
const candidatePatch = "*** Begin Patch\n*** Add File: "+outputRoot+"/candidate.yaml\n"+candidateText.split("\n").map(line=>"+"+line).join("\n")+"\n*** End Patch";
store("candidateText",candidateText);
store("candidatePatch",candidatePatch);
store("authoringCode",authorCandidate.toString()+"\n"+yaml.toString());
store("outputRoot",outputRoot);
store("notice",notice);
text("Candidate authored in memory; only the assigned raw-file writes remain.");
```

### Candidate write

Exact outer tool code:

```javascript
text(await tools.apply_patch(load("candidatePatch")));
```

The actual nested apply_patch argument was the following complete patch, including its one assigned absolute write path. It succeeded and returned `{}`. No generated-file read or check followed.

```patch
*** Begin Patch
*** Add File: C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01/docs/adventures/blackmarsh/imports/botanical-v1/trials/procedure-v2/run-01/candidate.yaml
+# Raw independent source-only trial: procedure-v2/run-01.
+# Representation gaps are recorded in generation-report.md; no validation is claimed.
+# This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
+format: "adventure-candidate"
+schema_version: 6
+profile: "authored-district-v6"
+id: "blackmarsh_botanical"
+campaign: "blackmarsh"
+package_version: 1
+title: 
+  text_id: "bmb.title"
+text_catalog: "blackmarsh_botanical"
+rules_pdf: "rules/SRD_CC_v5.2.pdf"
+sources: 
+  - 
+    id: "botanical_manuscript"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL.md"
+    sha256_lf: "c258110caa464fbbb58d954c1c201b19d8c1f16582e4fdcc65fd183d2e30c8a0"
+  - 
+    id: "botanical_contracts"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventures/blackmarsh/BOTANICAL_CONTRACTS.md"
+    sha256_lf: "3809b028e2cf43a65d17a0827d33c59c4caf7d5334b2a89974699c4a225a3c4e"
+  - 
+    id: "botanical_text_catalog"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/content/text/blackmarsh_botanical.yaml"
+    sha256_lf: "615f67bfe9c1f9ae255a26d7de52423d191aa7674b74b7ae08eeed1a51968c57"
+  - 
+    id: "botanical_writing_brief"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/writing/blackmarsh-botanical.md"
+    sha256_lf: "e20209b54655014b25b688102765968ebc31b7ba6c0b425ff7f662f8f38ead09"
+  - 
+    id: "candidate_base_contract"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates.md"
+    sha256_lf: "4c998a6aa70a1feecf52cd2a437aba5a744d94249faa54d8d8e109fb029c9009"
+  - 
+    id: "candidate_v2_authoring_guide"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v2.md"
+    sha256_lf: "c2251795ec29e0b5774fa65080d34e3d05c1aa01812375c8624026f749663c4b"
+  - 
+    id: "candidate_v3_authoring_guide"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v3.md"
+    sha256_lf: "7479e0f6dc20ee53cf6011ca9bf9affbce163f91485938023de1c29a34434a06"
+  - 
+    id: "candidate_v4_authoring_guide"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v4.md"
+    sha256_lf: "b273e0e0c66b6b6a0b6ee611422dca8b24ba8862aa7ad823d05b0d688875c0da"
+  - 
+    id: "candidate_v5_authoring_guide"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v5.md"
+    sha256_lf: "aba77d02a8dfa962a6e97c9976bbb1f9eb4fa6ca10c2699c950b5df5f79a7052"
+  - 
+    id: "candidate_semantic_authoring_guide"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-v6.md"
+    sha256_lf: "aba074aabc0116480de417f55ea76648259c7a33ee728e75b2d06d672b41735b"
+  - 
+    id: "candidate_v6_contract"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates-v6-bm26b.md"
+    sha256_lf: "8b18cd203a1c75a6e6d773800bcd92ee80926082b864352897fb085fd613dd7e"
+  - 
+    id: "candidate_v6_authoring_guide"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/authoring-guide-candidate-v6-bm26b.md"
+    sha256_lf: "24a23dbbae65eb0b75ba9a130248f06be5c914b776e2d00ef68ac67bde48ec2d"
+  - 
+    id: "candidate_v6_schema"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6.schema.json"
+    sha256_lf: "7a1934c5dd1f4527f40499cc8c3858b4eb4cec574fba9dafdeb619aecb5efb74"
+  - 
+    id: "hero_operation_intent_schema"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-hero-operation-intent.schema.json"
+    sha256_lf: "f5de965b5d74af149d3f96058707ca52c450ac4641db6ffd2f5dad5f26c5fbf5"
+  - 
+    id: "operation_settlement_schema"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/docs/adventure-candidates/v6-operation-settlement.schema.json"
+    sha256_lf: "d8eef556baaa7fb05fc1464d376d28513718afcf8f62d39e7fa52ee6554a1c0a"
+  - 
+    id: "canonical_parser_procedure"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/parser.md"
+    sha256_lf: "f13f66c3a8137e143d6d3994d96ce8ce01ed38362af7b2f6ab36427e1c97df1b"
+  - 
+    id: "canonical_setting_procedure"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/.agents/skills/story-to-game/settings.md"
+    sha256_lf: "3ff544e0b05f44f658dfff3c03898bb9822bbfe54cf01df11cc089f26baf06bc"
+  - 
+    id: "rules_readme"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/rules/README.md"
+    sha256_lf: "d9b16be4447dd0aa53e5a7e56b2a9b591c2b07868ac209bf2aa615c1af03d14d"
+  - 
+    id: "license_notice"
+    path: "docs/adventures/blackmarsh/imports/botanical-v1/packet/NOTICE"
+    sha256_lf: "cb3e26eba778b487b92d213a18c1474d98b72ad678c088d6633955a17621a4bf"
+entry: "loc.bmu.gate"
+party_size: 4
+entry_level: 4
+reward_review: "Reviewed bm25c-g1-v1, ## Reward contract and paper invariants: core 400+900+900+2400+3200+2400+2000+2800 = 15000 party XP / 360 gp. Partial maximum 12600/240; herbarium+detour+ledger+partial 6000/100; abandoned maximum 11800/200. Annex is independent 900/0 scene plus 0/40 report. BM23 quartet starts 2775 each and reaches 6525 each; actual level-five confirmation and selections remain required. Safe-access owner cannot be represented faithfully under the supplied quest/encounter ownership rule; see generation-report.md."
+extends: 
+  - 
+    package: "blackmarsh_opening"
+    package_version: 1
+  - 
+    package: "blackmarsh_undercastle"
+    package_version: 3
+    sites: 
+      - "site.bm.castle"
+    locations: 
+      - 
+        id: "loc.bmu.gate"
+        site: "site.bm.castle"
+        name: 
+          text_id: "bmb.route.town_apron.back"
+    actors: 
+      - 
+        id: "actor.bmu.ilvaren"
+        location: "loc.bmu.gate"
+  - 
+    package: "blackmarsh_undercastle_l2"
+    package_version: 1
+assets: 
+  - 
+    id: "asset.bmb.map"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-MAP"
+        derivation: "authored"
+    role: "site_map"
+    status: "pending_visual_review"
+    subjects: 
+      - "site.bmb.dwellings"
+    visibility: "exterior"
+  - 
+    id: "asset.bmb.apron"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-APRON"
+        derivation: "authored"
+    role: "background"
+    status: "pending_visual_review"
+    subjects: 
+      - "loc.bmb.apron"
+    visibility: "exterior"
+  - 
+    id: "asset.bmb.fork"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-APRON"
+        derivation: "authored"
+    role: "background"
+    status: "pending_visual_review"
+    subjects: 
+      - "loc.bmb.fork"
+    visibility: "exterior"
+  - 
+    id: "asset.bmb.herbarium"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-HERBARIUM"
+        derivation: "authored"
+    role: "background"
+    status: "pending_visual_review"
+    subjects: 
+      - "loc.bmb.herbarium"
+    visibility: "revealed_interior"
+  - 
+    id: "asset.bmb.glasshouse"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-GLASS"
+        derivation: "authored"
+    role: "background"
+    status: "pending_visual_review"
+    subjects: 
+      - "loc.bmb.glasshouse"
+    visibility: "exterior"
+  - 
+    id: "asset.bmb.cistern"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-CISTERN"
+        derivation: "authored"
+    role: "background"
+    status: "pending_visual_review"
+    subjects: 
+      - "loc.bmb.cistern"
+    visibility: "revealed_interior"
+  - 
+    id: "asset.bmb.court"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-COURT"
+        derivation: "authored"
+    role: "background"
+    status: "pending_visual_review"
+    subjects: 
+      - "loc.bmb.court"
+    visibility: "exterior"
+  - 
+    id: "asset.bmb.east_walk"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-APRON"
+        derivation: "authored"
+    role: "background"
+    status: "pending_visual_review"
+    subjects: 
+      - "loc.bmb.east_walk"
+    visibility: "exterior"
+  - 
+    id: "asset.bmb.annex"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-ANNEX"
+        derivation: "authored"
+    role: "background"
+    status: "pending_visual_review"
+    subjects: 
+      - "loc.bmb.annex"
+    visibility: "exterior"
+  - 
+    id: "asset.bmb.spider_portrait"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-SPIDER"
+        derivation: "authored"
+    role: "portrait"
+    status: "pending_visual_review"
+    subjects: 
+      - "actor.bmb.spider_1"
+      - "actor.bmb.spider_2"
+    visibility: "dialogue"
+  - 
+    id: "asset.bmb.tree_portrait"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Individually releasable asset briefs / G1-ASSET-TREE"
+        derivation: "authored"
+    role: "portrait"
+    status: "pending_visual_review"
+    subjects: 
+      - "actor.bmb.glass_tree_1"
+      - "actor.bmb.glass_tree_2"
+      - "actor.bmb.court_tree_1"
+      - "actor.bmb.court_tree_2"
+      - "actor.bmb.annex_tree_1"
+      - "actor.bmb.annex_tree_2"
+    visibility: "dialogue"
+sites: 
+  - 
+    id: "site.bmb.dwellings"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Site"
+        derivation: "authored"
+    name: 
+      text_id: "bmb.site.name"
+    source_key: "blackmarsh.hex.0814"
+    map_asset: "asset.bmb.map"
+locations: 
+  - 
+    id: "loc.bmb.apron"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Locations"
+        derivation: "authored"
+    site: "site.bmb.dwellings"
+    name: 
+      text_id: "bmb.location.apron.name"
+    description: 
+      fallback: 
+        text_id: "bmb.apron.description"
+    lighting: "bright"
+    map_layer: "exterior"
+    initially_known: false
+    map_reveal: "on_visit"
+    kindling_fire: false
+    rest: 
+      profile: "existing_srd52_hub_rest"
+      short_rest: true
+      long_rest_gp: null
+  - 
+    id: "loc.bmb.fork"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Locations"
+        derivation: "authored"
+    site: "site.bmb.dwellings"
+    name: 
+      text_id: "bmb.location.fork.name"
+    description: 
+      fallback: 
+        text_id: "bmb.fork.unrepaired"
+      variants: 
+        - 
+          when: 
+            op: "span_phase"
+            span: "span.bmb.west"
+            phase: "repaired"
+          text: 
+            text_id: "bmb.fork.repaired"
+    lighting: "bright"
+    map_layer: "exterior"
+    initially_known: false
+    map_reveal: "on_visit"
+    kindling_fire: false
+  - 
+    id: "loc.bmb.herbarium"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Locations"
+        derivation: "authored"
+    site: "site.bmb.dwellings"
+    name: 
+      text_id: "bmb.location.herbarium.name"
+    description: 
+      fallback: 
+        text_id: "bmb.herbarium.dark"
+      variants: 
+        - 
+          when: 
+            op: "carried_light"
+            active: true
+            minimum_rounds: 1
+          text: 
+            text_id: "bmb.herbarium.lit"
+    lighting: "dark"
+    map_layer: "interior"
+    initially_known: false
+    map_reveal: "on_visit"
+    kindling_fire: false
+  - 
+    id: "loc.bmb.glasshouse"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Locations"
+        derivation: "authored"
+    site: "site.bmb.dwellings"
+    name: 
+      text_id: "bmb.location.glasshouse.name"
+    description: 
+      fallback: 
+        text_id: "bmb.glasshouse.unresolved"
+      variants: 
+        - 
+          when: 
+            op: "encounter_status"
+            encounter: "encounter.bmb.glasshouse"
+            state: "peaceful"
+          text: 
+            text_id: "bmb.glasshouse.peaceful"
+        - 
+          when: 
+            op: "encounter_status"
+            encounter: "encounter.bmb.glasshouse"
+            state: "combat"
+          text: 
+            text_id: "bmb.glasshouse.combat_resolved"
+    lighting: "bright"
+    map_layer: "exterior"
+    initially_known: false
+    map_reveal: "on_visit"
+    kindling_fire: false
+  - 
+    id: "loc.bmb.cistern"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Locations"
+        derivation: "authored"
+    site: "site.bmb.dwellings"
+    name: 
+      text_id: "bmb.location.cistern.name"
+    description: 
+      fallback: 
+        text_id: "bmb.cistern.dark"
+      variants: 
+        - 
+          when: 
+            op: "carried_light"
+            active: true
+            minimum_rounds: 1
+          text: 
+            text_id: "bmb.cistern.lit"
+    lighting: "dark"
+    map_layer: "interior"
+    initially_known: false
+    map_reveal: "on_visit"
+    kindling_fire: false
+  - 
+    id: "loc.bmb.court"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Locations"
+        derivation: "authored"
+    site: "site.bmb.dwellings"
+    name: 
+      text_id: "bmb.location.court.name"
+    description: 
+      fallback: 
+        text_id: "bmb.court.unresolved"
+      variants: 
+        - 
+          when: 
+            op: "all"
+            conditions: 
+              - 
+                op: "flag"
+                flag: "flag.bmb.vents_closed"
+                value: true
+              - 
+                op: "flag"
+                flag: "flag.bmb.drain_open"
+                value: true
+              - 
+                op: "flag"
+                flag: "flag.bmb.frame_released"
+                value: true
+              - 
+                op: "campaign_fact"
+                fact: "fact.bmb.experiment_isolated"
+                value: true
+          text: 
+            text_id: "bmb.court.isolated"
+        - 
+          when: 
+            op: "any"
+            conditions: 
+              - 
+                op: "encounter_status"
+                encounter: "encounter.bmb.court"
+                state: "peaceful"
+              - 
+                op: "encounter_status"
+                encounter: "encounter.bmb.court"
+                state: "combat"
+          text: 
+            text_id: "bmb.court.resolved"
+    lighting: "bright"
+    map_layer: "exterior"
+    initially_known: false
+    map_reveal: "on_visit"
+    kindling_fire: false
+  - 
+    id: "loc.bmb.east_walk"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Locations"
+        derivation: "authored"
+    site: "site.bmb.dwellings"
+    name: 
+      text_id: "bmb.location.east_walk.name"
+    description: 
+      fallback: 
+        text_id: "bmb.east.description"
+    lighting: "bright"
+    map_layer: "exterior"
+    initially_known: false
+    map_reveal: "on_visit"
+    kindling_fire: false
+  - 
+    id: "loc.bmb.annex"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Locations"
+        derivation: "authored"
+    site: "site.bmb.dwellings"
+    name: 
+      text_id: "bmb.location.annex.name"
+    description: 
+      fallback: 
+        text_id: "bmb.annex.unresolved"
+      variants: 
+        - 
+          when: 
+            op: "all"
+            conditions: 
+              - 
+                op: "any"
+                conditions: 
+                  - 
+                    op: "encounter_status"
+                    encounter: "encounter.bmb.annex"
+                    state: "peaceful"
+                  - 
+                    op: "encounter_status"
+                    encounter: "encounter.bmb.annex"
+                    state: "combat"
+              - 
+                op: "flag"
+                flag: "flag.bmb.annex_repaired"
+                value: true
+          text: 
+            text_id: "bmb.annex.repaired"
+        - 
+          when: 
+            op: "all"
+            conditions: 
+              - 
+                op: "any"
+                conditions: 
+                  - 
+                    op: "encounter_status"
+                    encounter: "encounter.bmb.annex"
+                    state: "peaceful"
+                  - 
+                    op: "encounter_status"
+                    encounter: "encounter.bmb.annex"
+                    state: "combat"
+              - 
+                op: "flag"
+                flag: "flag.bmb.annex_inspected"
+                value: true
+              - 
+                op: "flag"
+                flag: "flag.bmb.annex_repaired"
+                value: false
+          text: 
+            text_id: "bmb.annex.inspected"
+        - 
+          when: 
+            op: "all"
+            conditions: 
+              - 
+                op: "any"
+                conditions: 
+                  - 
+                    op: "encounter_status"
+                    encounter: "encounter.bmb.annex"
+                    state: "peaceful"
+                  - 
+                    op: "encounter_status"
+                    encounter: "encounter.bmb.annex"
+                    state: "combat"
+              - 
+                op: "flag"
+                flag: "flag.bmb.annex_inspected"
+                value: false
+          text: 
+            text_id: "bmb.annex.resolved"
+    lighting: "bright"
+    map_layer: "exterior"
+    initially_known: false
+    map_reveal: "on_visit"
+    kindling_fire: false
+routes: 
+  - 
+    id: "route.bmb.town_apron"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / town_apron"
+        derivation: "authored"
+    start: "loc.bmu.gate"
+    end: "loc.bmb.apron"
+    outbound_label: 
+      text_id: "bmb.route.town_apron.out"
+    return_label: 
+      text_id: "bmb.route.town_apron.back"
+    kind: "passage"
+    duration_rounds: 1800
+    requires: 
+      op: "campaign_fact"
+      fact: "fact.bmb.admitted"
+      value: true
+    bidirectional: true
+  - 
+    id: "route.bmb.apron_fork"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / apron_fork"
+        derivation: "authored"
+    start: "loc.bmb.apron"
+    end: "loc.bmb.fork"
+    outbound_label: 
+      text_id: "bmb.route.apron_fork.out"
+    return_label: 
+      text_id: "bmb.route.apron_fork.back"
+    kind: "local"
+    duration_rounds: 50
+    requires: 
+      op: "always"
+    bidirectional: true
+  - 
+    id: "route.bmb.fork_herbarium"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / fork_herbarium"
+        derivation: "authored"
+    start: "loc.bmb.fork"
+    end: "loc.bmb.herbarium"
+    outbound_label: 
+      text_id: "bmb.route.fork_herbarium.out"
+    return_label: 
+      text_id: "bmb.route.fork_herbarium.back"
+    kind: "local"
+    duration_rounds: 20
+    requires: 
+      op: "always"
+    bidirectional: true
+  - 
+    id: "route.bmb.west_span"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / west_span"
+        derivation: "authored"
+    start: "loc.bmb.fork"
+    end: "loc.bmb.glasshouse"
+    outbound_label: 
+      text_id: "bmb.route.west_span.out"
+    return_label: 
+      text_id: "bmb.route.west_span.back"
+    kind: "local"
+    duration_rounds: 20
+    requires: 
+      op: "span_phase"
+      span: "span.bmb.west"
+      phase: "repaired"
+    bidirectional: true
+  - 
+    id: "route.bmb.fork_east"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / fork_east"
+        derivation: "authored"
+    start: "loc.bmb.fork"
+    end: "loc.bmb.east_walk"
+    outbound_label: 
+      text_id: "bmb.route.fork_east.out"
+    return_label: 
+      text_id: "bmb.route.fork_east.back"
+    kind: "local"
+    duration_rounds: 200
+    requires: 
+      op: "always"
+    bidirectional: true
+  - 
+    id: "route.bmb.east_glasshouse"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / east_glasshouse"
+        derivation: "authored"
+    start: "loc.bmb.east_walk"
+    end: "loc.bmb.glasshouse"
+    outbound_label: 
+      text_id: "bmb.route.east_glasshouse.out"
+    return_label: 
+      text_id: "bmb.route.east_glasshouse.back"
+    kind: "local"
+    duration_rounds: 30
+    requires: 
+      op: "always"
+    bidirectional: true
+  - 
+    id: "route.bmb.glasshouse_cistern"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / glasshouse_cistern"
+        derivation: "authored"
+    start: "loc.bmb.glasshouse"
+    end: "loc.bmb.cistern"
+    outbound_label: 
+      text_id: "bmb.route.glasshouse_cistern.out"
+    return_label: 
+      text_id: "bmb.route.glasshouse_cistern.back"
+    kind: "local"
+    duration_rounds: 30
+    requires: 
+      op: "any"
+      conditions: 
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.glasshouse"
+          state: "peaceful"
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.glasshouse"
+          state: "combat"
+    bidirectional: true
+  - 
+    id: "route.bmb.cistern_court"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / cistern_court"
+        derivation: "authored"
+    start: "loc.bmb.cistern"
+    end: "loc.bmb.court"
+    outbound_label: 
+      text_id: "bmb.route.cistern_court.out"
+    return_label: 
+      text_id: "bmb.route.cistern_court.back"
+    kind: "local"
+    duration_rounds: 20
+    requires: 
+      op: "always"
+    bidirectional: true
+  - 
+    id: "route.bmb.court_east"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / court_east"
+        derivation: "authored"
+    start: "loc.bmb.court"
+    end: "loc.bmb.east_walk"
+    outbound_label: 
+      text_id: "bmb.route.court_east.out"
+    return_label: 
+      text_id: "bmb.route.court_east.back"
+    kind: "local"
+    duration_rounds: 80
+    requires: 
+      op: "always"
+    bidirectional: true
+  - 
+    id: "route.bmb.east_annex"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time / east_annex"
+        derivation: "authored"
+    start: "loc.bmb.east_walk"
+    end: "loc.bmb.annex"
+    outbound_label: 
+      text_id: "bmb.route.east_annex.out"
+    return_label: 
+      text_id: "bmb.route.east_annex.back"
+    kind: "local"
+    duration_rounds: 30
+    requires: 
+      op: "campaign_fact"
+      fact: "fact.bmb.annex_admitted"
+      value: true
+    bidirectional: true
+actors: 
+  - 
+    id: "actor.bmb.spider_1"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Creature actors"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    name: 
+      text_id: "bmb.actor.spider_1.name"
+  - 
+    id: "actor.bmb.spider_2"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Creature actors"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    name: 
+      text_id: "bmb.actor.spider_2.name"
+  - 
+    id: "actor.bmb.glass_tree_1"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Creature actors"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    name: 
+      text_id: "bmb.actor.glass_tree_1.name"
+  - 
+    id: "actor.bmb.glass_tree_2"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Creature actors"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    name: 
+      text_id: "bmb.actor.glass_tree_2.name"
+  - 
+    id: "actor.bmb.court_tree_1"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Creature actors"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    name: 
+      text_id: "bmb.actor.court_tree_1.name"
+  - 
+    id: "actor.bmb.court_tree_2"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Creature actors"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    name: 
+      text_id: "bmb.actor.court_tree_2.name"
+  - 
+    id: "actor.bmb.annex_tree_1"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Creature actors"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    name: 
+      text_id: "bmb.actor.annex_tree_1.name"
+  - 
+    id: "actor.bmb.annex_tree_2"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Creature actors"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    name: 
+      text_id: "bmb.actor.annex_tree_2.name"
+flags: 
+  - 
+    id: "flag.bmb.samples_documented"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Existing-semantic boolean flags"
+        derivation: "authored"
+    initial: false
+  - 
+    id: "flag.bmb.herbarium_alerted"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Existing-semantic boolean flags"
+        derivation: "authored"
+    initial: false
+  - 
+    id: "flag.bmb.vents_closed"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Existing-semantic boolean flags"
+        derivation: "authored"
+    initial: false
+  - 
+    id: "flag.bmb.drain_open"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Existing-semantic boolean flags"
+        derivation: "authored"
+    initial: false
+  - 
+    id: "flag.bmb.frame_released"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Existing-semantic boolean flags"
+        derivation: "authored"
+    initial: false
+  - 
+    id: "flag.bmb.annex_inspected"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Existing-semantic boolean flags"
+        derivation: "authored"
+    initial: false
+  - 
+    id: "flag.bmb.annex_repaired"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Existing-semantic boolean flags"
+        derivation: "authored"
+    initial: false
+  - 
+    id: "flag.bmb.offer_refused"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Existing-semantic boolean flags"
+        derivation: "authored"
+    initial: false
+campaign_facts: 
+  - 
+    id: "fact.bmb.admitted"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Campaign facts"
+        derivation: "authored"
+    type: "boolean"
+  - 
+    id: "fact.bmb.safe_access"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Campaign facts"
+        derivation: "authored"
+    type: "boolean"
+  - 
+    id: "fact.bmb.experiment_isolated"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Campaign facts"
+        derivation: "authored"
+    type: "boolean"
+  - 
+    id: "fact.bmb.annex_admitted"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Campaign facts"
+        derivation: "authored"
+    type: "boolean"
+facts: 
+  - 
+    id: "fact.bmb.east_plan"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Ordinary knowledge facts"
+        derivation: "authored"
+    text: 
+      text_id: "bmb.message.detour.surveyed"
+  - 
+    id: "fact.bmb.west_support"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Ordinary knowledge facts"
+        derivation: "authored"
+    text: 
+      text_id: "bmb.message.span.scouted"
+  - 
+    id: "fact.bmb.research_method"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Ordinary knowledge facts"
+        derivation: "authored"
+    text: 
+      text_id: "bmb.message.method.read"
+  - 
+    id: "observation.bmb.herbarium"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly / Chart each dwelling"
+        derivation: "authored"
+    text: 
+      text_id: "bmb.choice.chart.herbarium"
+  - 
+    id: "observation.bmb.glasshouse"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly / Chart each dwelling"
+        derivation: "authored"
+    text: 
+      text_id: "bmb.choice.chart.glasshouse"
+  - 
+    id: "observation.bmb.cistern"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly / Chart each dwelling"
+        derivation: "authored"
+    text: 
+      text_id: "bmb.choice.chart.cistern"
+  - 
+    id: "observation.bmb.court"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly / Chart each dwelling"
+        derivation: "authored"
+    text: 
+      text_id: "bmb.choice.chart.court"
+items: 
+  - 
+    id: "item.bmb.ledger"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly / Item weights"
+        derivation: "authored"
+    name: 
+      text_id: "bmb.item.ledger.name"
+    weight_lb: 1
+    kind: "quest_bundle"
+    sale_value_gp: 0
+  - 
+    id: "item.bmb.sample_record"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly / Item weights"
+        derivation: "authored"
+    name: 
+      text_id: "bmb.item.sample_record.name"
+    weight_lb: 1
+    kind: "quest_bundle"
+    sale_value_gp: 0
+  - 
+    id: "item.bmb.cabinet_key"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly / Item weights"
+        derivation: "authored"
+    name: 
+      text_id: "bmb.item.cabinet_key.name"
+    weight_lb: 0.1
+    kind: "quest_bundle"
+    sale_value_gp: 0
+item_sources: 
+  - 
+    id: "source.bmb.ledger"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Items/sources"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    item: "item.bmb.ledger"
+    visible_when: 
+      op: "carried_light"
+      active: true
+      minimum_rounds: 1
+    initially_revealed: true
+    quantity: 1
+    transferable: true
+    leave_policy: "return_to_source"
+  - 
+    id: "source.bmb.sample_record"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Items/sources"
+        derivation: "authored"
+    location: "loc.bmb.cistern"
+    item: "item.bmb.sample_record"
+    visible_when: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "flag"
+          flag: "flag.bmb.samples_documented"
+          value: true
+    initially_revealed: false
+    quantity: 1
+    transferable: true
+    leave_policy: "return_to_source"
+  - 
+    id: "source.bmb.cabinet_key"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Items/sources"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    item: "item.bmb.cabinet_key"
+    visible_when: 
+      op: "carried_light"
+      active: true
+      minimum_rounds: 1
+    initially_revealed: true
+    quantity: 1
+    transferable: true
+    leave_policy: "return_to_source"
+documents: 
+  - 
+    id: "document.bmb.ledger"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing / Herbarium house — loc.bmb.herbarium"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    text: 
+      text_id: "bmb.document.ledger"
+    available_when: 
+      op: "source_state"
+      source: "source.bmb.ledger"
+      state: "carried"
+    portable: true
+  - 
+    id: "document.bmb.sample_record"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing / Cistern research dwelling — loc.bmb.cistern"
+        derivation: "authored"
+    location: "loc.bmb.cistern"
+    text: 
+      text_id: "bmb.document.sample_record"
+    available_when: 
+      op: "source_state"
+      source: "source.bmb.sample_record"
+      state: "carried"
+    portable: true
+  - 
+    id: "document.bmb.boundary"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly / Root controls inspection"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    text: 
+      text_id: "bmb.document.boundary"
+    available_when: 
+      op: "quest_status"
+      quest: "quest.bmb.safety"
+      states: 
+        - "active"
+        - "reported"
+    portable: false
+caches: 
+  - 
+    id: "cache.bmb.herbarium_choice"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / Cabinet contents"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    perception_dc: 14
+    policy: "first_lit_inspection_each_living_member_no_retry"
+    gear_pool: 
+      - "shortbow"
+      - "longbow"
+      - "shortsword"
+      - "leather"
+      - "studded_leather"
+      - "chain_shirt"
+      - "thieves_tools"
+    selection: "one_missing_usable_or_none_frozen_on_discovery"
+    reward_note: "Optional separate equipment source; no essential records/key, rapier, materials, gold or living-guardian loot. Capacity refusal leaves the source available."
+containers: 
+  - 
+    id: "container.bmb.herbarium_cabinet"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Cache/object/span"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    name: 
+      text_id: "bmb.choice.cabinet.inspect"
+    lock: 
+      tool: "thieves_tools"
+      ability: "dexterity"
+      skill: "sleight_of_hand"
+      dc: 15
+    requires_light: true
+    force: 
+      method: "no_roll"
+      adaptation: "Legacy definition only; v6 HP-owned cabinet refuses frozen force_container. Actual damage_authored_object uses AC15/HP10 and shared Attack round with delayed noise."
+      noise: 
+        encounter: "encounter.bmb.herbarium"
+        warning: 
+          text_id: "bmb.confirmation.cabinet.noise"
+    contents: 
+      gp: 0
+      items: 
+        - "potion_of_healing"
+        - "potion_of_healing"
+    contents_policy: "take_action"
+personal_supplies: 
+  - 
+    id: "supply.bmb.rope"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / purchase_personal_supply"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    item: "rope"
+    price_gp: 1
+    quantity: 1
+    weight_lb: 5
+authored_spans: 
+  - 
+    id: "span.bmb.west"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Graph, measured geometry and time"
+        derivation: "authored"
+    endpoints: 
+      - "loc.bmb.fork"
+      - "loc.bmb.glasshouse"
+    detour_locations: 
+      - "loc.bmb.fork"
+      - "loc.bmb.east_walk"
+    gap_feet: 5
+    runup_feet: 10
+    drop_feet: 2
+    scout_rounds: 20
+    repair_rounds: 100
+    preparation_rounds: 100
+    detour_rounds: 100
+    repair_dc: 10
+    repair_ability: "dexterity"
+    repair_skill: "sleight_of_hand"
+    rope_item: "rope"
+    spikes_item: "iron_spikes"
+    spikes_consumed: 2
+    initial_phase: "prepared"
+authored_objects: 
+  - 
+    id: "object.bmb.herbarium_cabinet"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / damage_authored_object"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    container: "container.bmb.herbarium_cabinet"
+    key_item: "item.bmb.cabinet_key"
+    key_source: "source.bmb.cabinet_key"
+    noise_encounter: "encounter.bmb.herbarium"
+    material: "wood"
+    armor_class: 15
+    hp_max: 10
+    immunities: 
+      - "poison"
+      - "psychic"
+    unlock_rounds: 10
+quests: 
+  - 
+    id: "quest.bmb.survey"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Quest states"
+        derivation: "authored"
+    title: 
+      text_id: "bmb.quest.survey"
+    objective: 
+      text_id: "bmb.objective.survey"
+    giver: "actor.bmu.ilvaren"
+    states: 
+      - "unavailable"
+      - "offered"
+      - "active"
+      - "full"
+      - "partial"
+      - "abandoned"
+    initial: "unavailable"
+    terminal: 
+      - "full"
+      - "partial"
+      - "abandoned"
+    required_success: 
+      - "full"
+  - 
+    id: "quest.bmb.ledger"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Quest states"
+        derivation: "authored"
+    title: 
+      text_id: "bmb.quest.ledger"
+    objective: 
+      text_id: "bmb.objective.ledger"
+    giver: "actor.bmu.ilvaren"
+    states: 
+      - "unavailable"
+      - "active"
+      - "delivered"
+    initial: "unavailable"
+    terminal: 
+      - "delivered"
+    required_success: 
+      - "delivered"
+  - 
+    id: "quest.bmb.samples"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Quest states"
+        derivation: "authored"
+    title: 
+      text_id: "bmb.quest.samples"
+    objective: 
+      text_id: "bmb.objective.samples"
+    giver: "actor.bmu.ilvaren"
+    states: 
+      - "unavailable"
+      - "active"
+      - "delivered"
+    initial: "unavailable"
+    terminal: 
+      - "delivered"
+    required_success: 
+      - "delivered"
+  - 
+    id: "quest.bmb.safety"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Quest states"
+        derivation: "authored"
+    title: 
+      text_id: "bmb.quest.safety"
+    objective: 
+      text_id: "bmb.objective.safety"
+    giver: "actor.bmu.ilvaren"
+    states: 
+      - "unavailable"
+      - "active"
+      - "reported"
+    initial: "unavailable"
+    terminal: 
+      - "reported"
+    required_success: 
+      - "reported"
+  - 
+    id: "quest.bmb.annex"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Identity inventory / Quest states"
+        derivation: "authored"
+    title: 
+      text_id: "bmb.quest.annex"
+    objective: 
+      text_id: "bmb.objective.annex"
+    giver: "actor.bmu.ilvaren"
+    states: 
+      - "unavailable"
+      - "offered"
+      - "active"
+      - "resolved"
+      - "declined"
+    initial: "unavailable"
+    terminal: 
+      - "resolved"
+      - "declined"
+    required_success: 
+      - "resolved"
+rewards: 
+  - 
+    id: "reward.bmb.herbarium"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / herbarium"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "resolved"
+        party_xp: 400
+        gp: 0
+  - 
+    id: "reward.bmb.glasshouse"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / glasshouse"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "resolved"
+        party_xp: 900
+        gp: 0
+  - 
+    id: "reward.bmb.court"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / court"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "resolved"
+        party_xp: 900
+        gp: 0
+  - 
+    id: "reward.bmb.safe_access"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / safe_access"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "repair"
+        party_xp: 2400
+        gp: 0
+      - 
+        id: "detour"
+        party_xp: 2400
+        gp: 0
+  - 
+    id: "reward.bmb.survey"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / survey"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "full"
+        party_xp: 3200
+        gp: 160
+        quest_status: "full"
+      - 
+        id: "partial"
+        party_xp: 800
+        gp: 40
+        quest_status: "partial"
+      - 
+        id: "abandoned"
+        party_xp: 0
+        gp: 0
+        quest_status: "abandoned"
+    quest: "quest.bmb.survey"
+  - 
+    id: "reward.bmb.ledger"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / ledger"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "delivered"
+        party_xp: 2400
+        gp: 60
+        quest_status: "delivered"
+    quest: "quest.bmb.ledger"
+    consumes_source: "source.bmb.ledger"
+  - 
+    id: "reward.bmb.samples"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / samples"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "delivered"
+        party_xp: 2000
+        gp: 60
+        quest_status: "delivered"
+    quest: "quest.bmb.samples"
+    consumes_source: "source.bmb.sample_record"
+  - 
+    id: "reward.bmb.safety"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / safety"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "reported"
+        party_xp: 2800
+        gp: 80
+        quest_status: "reported"
+    quest: "quest.bmb.safety"
+  - 
+    id: "reward.bmb.annex"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / annex"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "resolved"
+        party_xp: 900
+        gp: 0
+  - 
+    id: "reward.bmb.annex_report"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Reward contract and paper invariants / annex_report"
+        derivation: "authored"
+    policy: "once_per_campaign_instance"
+    variants: 
+      - 
+        id: "resolved"
+        party_xp: 0
+        gp: 40
+        quest_status: "resolved"
+    quest: "quest.bmb.annex"
+encounters: 
+  - 
+    id: "encounter.bmb.herbarium"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Declared herbarium gallery and legal paths"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    width: 15
+    height: 15
+    deployment: "attacking"
+    approach: "S"
+    combatants: 
+      - 
+        actor: "actor.bmb.spider_1"
+        creature: 
+          kind: "srd"
+          srd_ref: "Giant Spider"
+        x: 3
+        y: 3
+        facing: "S"
+        recoverable_gear: []
+      - 
+        actor: "actor.bmb.spider_2"
+        creature: 
+          kind: "srd"
+          srd_ref: "Giant Spider"
+        x: 9
+        y: 3
+        facing: "S"
+        recoverable_gear: []
+    trigger: "explicit_confirmed_action"
+    salvage: "dead_actors_declared_gear_only"
+    reward_event: "reward.bmb.herbarium"
+    reward_variant: "resolved"
+    recovery: "explicit_precombat_campaign_and_party_checkpoint"
+    noise_locations: 
+      - "loc.bmb.herbarium"
+    geometry: 
+      profile: "uniform-stand-surfaces-v1"
+      surfaces: 
+        - 
+          x: 1
+          y: 0
+          height_feet: 10
+        - 
+          x: 2
+          y: 0
+          height_feet: 10
+        - 
+          x: 3
+          y: 0
+          height_feet: 10
+        - 
+          x: 4
+          y: 0
+          height_feet: 10
+        - 
+          x: 5
+          y: 0
+          height_feet: 10
+        - 
+          x: 6
+          y: 0
+          height_feet: 10
+        - 
+          x: 7
+          y: 0
+          height_feet: 10
+        - 
+          x: 8
+          y: 0
+          height_feet: 10
+        - 
+          x: 9
+          y: 0
+          height_feet: 10
+        - 
+          x: 10
+          y: 0
+          height_feet: 10
+        - 
+          x: 11
+          y: 0
+          height_feet: 10
+        - 
+          x: 12
+          y: 0
+          height_feet: 10
+        - 
+          x: 1
+          y: 1
+          height_feet: 10
+        - 
+          x: 2
+          y: 1
+          height_feet: 10
+        - 
+          x: 3
+          y: 1
+          height_feet: 10
+        - 
+          x: 4
+          y: 1
+          height_feet: 10
+        - 
+          x: 5
+          y: 1
+          height_feet: 10
+        - 
+          x: 6
+          y: 1
+          height_feet: 10
+        - 
+          x: 7
+          y: 1
+          height_feet: 10
+        - 
+          x: 8
+          y: 1
+          height_feet: 10
+        - 
+          x: 9
+          y: 1
+          height_feet: 10
+        - 
+          x: 10
+          y: 1
+          height_feet: 10
+        - 
+          x: 11
+          y: 1
+          height_feet: 10
+        - 
+          x: 12
+          y: 1
+          height_feet: 10
+        - 
+          x: 1
+          y: 2
+          height_feet: 10
+        - 
+          x: 2
+          y: 2
+          height_feet: 10
+        - 
+          x: 3
+          y: 2
+          height_feet: 10
+        - 
+          x: 4
+          y: 2
+          height_feet: 10
+        - 
+          x: 5
+          y: 2
+          height_feet: 10
+        - 
+          x: 6
+          y: 2
+          height_feet: 10
+        - 
+          x: 7
+          y: 2
+          height_feet: 10
+        - 
+          x: 8
+          y: 2
+          height_feet: 10
+        - 
+          x: 9
+          y: 2
+          height_feet: 10
+        - 
+          x: 10
+          y: 2
+          height_feet: 10
+        - 
+          x: 11
+          y: 2
+          height_feet: 10
+        - 
+          x: 12
+          y: 2
+          height_feet: 10
+        - 
+          x: 0
+          y: 3
+          height_feet: 0
+        - 
+          x: 1
+          y: 3
+          height_feet: 0
+        - 
+          x: 2
+          y: 3
+          height_feet: 0
+        - 
+          x: 3
+          y: 3
+          height_feet: 0
+        - 
+          x: 4
+          y: 3
+          height_feet: 0
+        - 
+          x: 5
+          y: 3
+          height_feet: 0
+        - 
+          x: 6
+          y: 3
+          height_feet: 0
+        - 
+          x: 7
+          y: 3
+          height_feet: 0
+        - 
+          x: 8
+          y: 3
+          height_feet: 0
+        - 
+          x: 9
+          y: 3
+          height_feet: 0
+        - 
+          x: 10
+          y: 3
+          height_feet: 0
+        - 
+          x: 11
+          y: 3
+          height_feet: 0
+        - 
+          x: 12
+          y: 3
+          height_feet: 0
+        - 
+          x: 13
+          y: 3
+          height_feet: 0
+        - 
+          x: 14
+          y: 3
+          height_feet: 0
+        - 
+          x: 0
+          y: 4
+          height_feet: 0
+        - 
+          x: 1
+          y: 4
+          height_feet: 0
+        - 
+          x: 2
+          y: 4
+          height_feet: 0
+        - 
+          x: 3
+          y: 4
+          height_feet: 0
+        - 
+          x: 4
+          y: 4
+          height_feet: 0
+        - 
+          x: 5
+          y: 4
+          height_feet: 0
+        - 
+          x: 6
+          y: 4
+          height_feet: 0
+        - 
+          x: 7
+          y: 4
+          height_feet: 0
+        - 
+          x: 8
+          y: 4
+          height_feet: 0
+        - 
+          x: 9
+          y: 4
+          height_feet: 0
+        - 
+          x: 10
+          y: 4
+          height_feet: 0
+        - 
+          x: 11
+          y: 4
+          height_feet: 0
+        - 
+          x: 12
+          y: 4
+          height_feet: 0
+        - 
+          x: 13
+          y: 4
+          height_feet: 0
+        - 
+          x: 14
+          y: 4
+          height_feet: 0
+        - 
+          x: 0
+          y: 5
+          height_feet: 0
+        - 
+          x: 1
+          y: 5
+          height_feet: 0
+        - 
+          x: 2
+          y: 5
+          height_feet: 0
+        - 
+          x: 3
+          y: 5
+          height_feet: 0
+        - 
+          x: 4
+          y: 5
+          height_feet: 0
+        - 
+          x: 5
+          y: 5
+          height_feet: 0
+        - 
+          x: 6
+          y: 5
+          height_feet: 0
+        - 
+          x: 7
+          y: 5
+          height_feet: 0
+        - 
+          x: 8
+          y: 5
+          height_feet: 0
+        - 
+          x: 9
+          y: 5
+          height_feet: 0
+        - 
+          x: 10
+          y: 5
+          height_feet: 0
+        - 
+          x: 11
+          y: 5
+          height_feet: 0
+        - 
+          x: 12
+          y: 5
+          height_feet: 0
+        - 
+          x: 13
+          y: 5
+          height_feet: 0
+        - 
+          x: 14
+          y: 5
+          height_feet: 0
+        - 
+          x: 0
+          y: 6
+          height_feet: 0
+        - 
+          x: 1
+          y: 6
+          height_feet: 0
+        - 
+          x: 2
+          y: 6
+          height_feet: 0
+        - 
+          x: 3
+          y: 6
+          height_feet: 0
+        - 
+          x: 4
+          y: 6
+          height_feet: 0
+        - 
+          x: 5
+          y: 6
+          height_feet: 0
+        - 
+          x: 6
+          y: 6
+          height_feet: 0
+        - 
+          x: 7
+          y: 6
+          height_feet: 0
+        - 
+          x: 8
+          y: 6
+          height_feet: 0
+        - 
+          x: 9
+          y: 6
+          height_feet: 0
+        - 
+          x: 10
+          y: 6
+          height_feet: 0
+        - 
+          x: 11
+          y: 6
+          height_feet: 0
+        - 
+          x: 12
+          y: 6
+          height_feet: 0
+        - 
+          x: 13
+          y: 6
+          height_feet: 0
+        - 
+          x: 14
+          y: 6
+          height_feet: 0
+        - 
+          x: 0
+          y: 7
+          height_feet: 0
+        - 
+          x: 1
+          y: 7
+          height_feet: 0
+        - 
+          x: 2
+          y: 7
+          height_feet: 0
+        - 
+          x: 3
+          y: 7
+          height_feet: 0
+        - 
+          x: 4
+          y: 7
+          height_feet: 0
+        - 
+          x: 5
+          y: 7
+          height_feet: 0
+        - 
+          x: 6
+          y: 7
+          height_feet: 0
+        - 
+          x: 7
+          y: 7
+          height_feet: 0
+        - 
+          x: 8
+          y: 7
+          height_feet: 0
+        - 
+          x: 9
+          y: 7
+          height_feet: 0
+        - 
+          x: 10
+          y: 7
+          height_feet: 0
+        - 
+          x: 11
+          y: 7
+          height_feet: 0
+        - 
+          x: 12
+          y: 7
+          height_feet: 0
+        - 
+          x: 13
+          y: 7
+          height_feet: 0
+        - 
+          x: 14
+          y: 7
+          height_feet: 0
+        - 
+          x: 0
+          y: 8
+          height_feet: 0
+        - 
+          x: 1
+          y: 8
+          height_feet: 0
+        - 
+          x: 2
+          y: 8
+          height_feet: 0
+        - 
+          x: 3
+          y: 8
+          height_feet: 0
+        - 
+          x: 4
+          y: 8
+          height_feet: 0
+        - 
+          x: 5
+          y: 8
+          height_feet: 0
+        - 
+          x: 6
+          y: 8
+          height_feet: 0
+        - 
+          x: 7
+          y: 8
+          height_feet: 0
+        - 
+          x: 8
+          y: 8
+          height_feet: 0
+        - 
+          x: 9
+          y: 8
+          height_feet: 0
+        - 
+          x: 10
+          y: 8
+          height_feet: 0
+        - 
+          x: 11
+          y: 8
+          height_feet: 0
+        - 
+          x: 12
+          y: 8
+          height_feet: 0
+        - 
+          x: 13
+          y: 8
+          height_feet: 0
+        - 
+          x: 14
+          y: 8
+          height_feet: 0
+        - 
+          x: 0
+          y: 9
+          height_feet: 0
+        - 
+          x: 1
+          y: 9
+          height_feet: 0
+        - 
+          x: 2
+          y: 9
+          height_feet: 0
+        - 
+          x: 3
+          y: 9
+          height_feet: 0
+        - 
+          x: 4
+          y: 9
+          height_feet: 0
+        - 
+          x: 5
+          y: 9
+          height_feet: 0
+        - 
+          x: 6
+          y: 9
+          height_feet: 0
+        - 
+          x: 7
+          y: 9
+          height_feet: 0
+        - 
+          x: 8
+          y: 9
+          height_feet: 0
+        - 
+          x: 9
+          y: 9
+          height_feet: 0
+        - 
+          x: 10
+          y: 9
+          height_feet: 0
+        - 
+          x: 11
+          y: 9
+          height_feet: 0
+        - 
+          x: 12
+          y: 9
+          height_feet: 0
+        - 
+          x: 13
+          y: 9
+          height_feet: 0
+        - 
+          x: 14
+          y: 9
+          height_feet: 0
+        - 
+          x: 0
+          y: 10
+          height_feet: 0
+        - 
+          x: 1
+          y: 10
+          height_feet: 0
+        - 
+          x: 2
+          y: 10
+          height_feet: 0
+        - 
+          x: 3
+          y: 10
+          height_feet: 0
+        - 
+          x: 4
+          y: 10
+          height_feet: 0
+        - 
+          x: 5
+          y: 10
+          height_feet: 0
+        - 
+          x: 6
+          y: 10
+          height_feet: 0
+        - 
+          x: 7
+          y: 10
+          height_feet: 0
+        - 
+          x: 8
+          y: 10
+          height_feet: 0
+        - 
+          x: 9
+          y: 10
+          height_feet: 0
+        - 
+          x: 10
+          y: 10
+          height_feet: 0
+        - 
+          x: 11
+          y: 10
+          height_feet: 0
+        - 
+          x: 12
+          y: 10
+          height_feet: 0
+        - 
+          x: 13
+          y: 10
+          height_feet: 0
+        - 
+          x: 14
+          y: 10
+          height_feet: 0
+        - 
+          x: 0
+          y: 11
+          height_feet: 0
+        - 
+          x: 1
+          y: 11
+          height_feet: 0
+        - 
+          x: 2
+          y: 11
+          height_feet: 0
+        - 
+          x: 3
+          y: 11
+          height_feet: 0
+        - 
+          x: 4
+          y: 11
+          height_feet: 0
+        - 
+          x: 5
+          y: 11
+          height_feet: 0
+        - 
+          x: 6
+          y: 11
+          height_feet: 0
+        - 
+          x: 7
+          y: 11
+          height_feet: 0
+        - 
+          x: 8
+          y: 11
+          height_feet: 0
+        - 
+          x: 9
+          y: 11
+          height_feet: 0
+        - 
+          x: 10
+          y: 11
+          height_feet: 0
+        - 
+          x: 11
+          y: 11
+          height_feet: 0
+        - 
+          x: 12
+          y: 11
+          height_feet: 0
+        - 
+          x: 13
+          y: 11
+          height_feet: 0
+        - 
+          x: 14
+          y: 11
+          height_feet: 0
+        - 
+          x: 0
+          y: 12
+          height_feet: 0
+        - 
+          x: 1
+          y: 12
+          height_feet: 0
+        - 
+          x: 2
+          y: 12
+          height_feet: 0
+        - 
+          x: 3
+          y: 12
+          height_feet: 0
+        - 
+          x: 4
+          y: 12
+          height_feet: 0
+        - 
+          x: 5
+          y: 12
+          height_feet: 0
+        - 
+          x: 6
+          y: 12
+          height_feet: 0
+        - 
+          x: 7
+          y: 12
+          height_feet: 0
+        - 
+          x: 8
+          y: 12
+          height_feet: 0
+        - 
+          x: 9
+          y: 12
+          height_feet: 0
+        - 
+          x: 10
+          y: 12
+          height_feet: 0
+        - 
+          x: 11
+          y: 12
+          height_feet: 0
+        - 
+          x: 12
+          y: 12
+          height_feet: 0
+        - 
+          x: 13
+          y: 12
+          height_feet: 0
+        - 
+          x: 14
+          y: 12
+          height_feet: 0
+        - 
+          x: 0
+          y: 13
+          height_feet: 0
+        - 
+          x: 1
+          y: 13
+          height_feet: 0
+        - 
+          x: 2
+          y: 13
+          height_feet: 0
+        - 
+          x: 3
+          y: 13
+          height_feet: 0
+        - 
+          x: 4
+          y: 13
+          height_feet: 0
+        - 
+          x: 5
+          y: 13
+          height_feet: 0
+        - 
+          x: 6
+          y: 13
+          height_feet: 0
+        - 
+          x: 7
+          y: 13
+          height_feet: 0
+        - 
+          x: 8
+          y: 13
+          height_feet: 0
+        - 
+          x: 9
+          y: 13
+          height_feet: 0
+        - 
+          x: 10
+          y: 13
+          height_feet: 0
+        - 
+          x: 11
+          y: 13
+          height_feet: 0
+        - 
+          x: 12
+          y: 13
+          height_feet: 0
+        - 
+          x: 13
+          y: 13
+          height_feet: 0
+        - 
+          x: 14
+          y: 13
+          height_feet: 0
+        - 
+          x: 0
+          y: 14
+          height_feet: 0
+        - 
+          x: 1
+          y: 14
+          height_feet: 0
+        - 
+          x: 2
+          y: 14
+          height_feet: 0
+        - 
+          x: 3
+          y: 14
+          height_feet: 0
+        - 
+          x: 4
+          y: 14
+          height_feet: 0
+        - 
+          x: 5
+          y: 14
+          height_feet: 0
+        - 
+          x: 6
+          y: 14
+          height_feet: 0
+        - 
+          x: 7
+          y: 14
+          height_feet: 0
+        - 
+          x: 8
+          y: 14
+          height_feet: 0
+        - 
+          x: 9
+          y: 14
+          height_feet: 0
+        - 
+          x: 10
+          y: 14
+          height_feet: 0
+        - 
+          x: 11
+          y: 14
+          height_feet: 0
+        - 
+          x: 12
+          y: 14
+          height_feet: 0
+        - 
+          x: 13
+          y: 14
+          height_feet: 0
+        - 
+          x: 14
+          y: 14
+          height_feet: 0
+      blocked_cells: 
+        - 
+          x: 0
+          y: 0
+        - 
+          x: 13
+          y: 0
+        - 
+          x: 14
+          y: 0
+        - 
+          x: 0
+          y: 1
+        - 
+          x: 13
+          y: 1
+        - 
+          x: 14
+          y: 1
+        - 
+          x: 0
+          y: 2
+        - 
+          x: 13
+          y: 2
+        - 
+          x: 14
+          y: 2
+      ceiling_feet: 20
+      climb_links: 
+        - 
+          id: "link.bmb.gallery.hero.3"
+          footprint: 1
+          start: 
+            x: 3
+            y: 3
+          end: 
+            x: 3
+            y: 2
+          swept_columns: 
+            - 3
+          vertical_feet: 10
+          horizontal_feet: 5
+          normal_cost_feet: 25
+          climb_cost_feet: 15
+          bidirectional: true
+        - 
+          id: "link.bmb.gallery.hero.4"
+          footprint: 1
+          start: 
+            x: 4
+            y: 3
+          end: 
+            x: 4
+            y: 2
+          swept_columns: 
+            - 4
+          vertical_feet: 10
+          horizontal_feet: 5
+          normal_cost_feet: 25
+          climb_cost_feet: 15
+          bidirectional: true
+        - 
+          id: "link.bmb.gallery.hero.9"
+          footprint: 1
+          start: 
+            x: 9
+            y: 3
+          end: 
+            x: 9
+            y: 2
+          swept_columns: 
+            - 9
+          vertical_feet: 10
+          horizontal_feet: 5
+          normal_cost_feet: 25
+          climb_cost_feet: 15
+          bidirectional: true
+        - 
+          id: "link.bmb.gallery.hero.10"
+          footprint: 1
+          start: 
+            x: 10
+            y: 3
+          end: 
+            x: 10
+            y: 2
+          swept_columns: 
+            - 10
+          vertical_feet: 10
+          horizontal_feet: 5
+          normal_cost_feet: 25
+          climb_cost_feet: 15
+          bidirectional: true
+        - 
+          id: "link.bmb.gallery.spider.3"
+          footprint: 2
+          start: 
+            x: 3
+            y: 3
+          end: 
+            x: 3
+            y: 1
+          swept_columns: 
+            - 3
+            - 4
+          vertical_feet: 10
+          horizontal_feet: 10
+          normal_cost_feet: 30
+          climb_cost_feet: 20
+          bidirectional: true
+        - 
+          id: "link.bmb.gallery.spider.9"
+          footprint: 2
+          start: 
+            x: 9
+            y: 3
+          end: 
+            x: 9
+            y: 1
+          swept_columns: 
+            - 9
+            - 10
+          vertical_feet: 10
+          horizontal_feet: 10
+          normal_cost_feet: 30
+          climb_cost_feet: 20
+          bidirectional: true
+  - 
+    id: "encounter.bmb.glasshouse"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact rules, arenas and spider aftermath"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    width: 21
+    height: 21
+    deployment: "attacking"
+    approach: "S"
+    combatants: 
+      - 
+        actor: "actor.bmb.glass_tree_1"
+        creature: 
+          kind: "srd"
+          srd_ref: "Awakened Tree"
+        x: 3
+        y: 3
+        facing: "S"
+        recoverable_gear: []
+        second_language: "elvish"
+      - 
+        actor: "actor.bmb.glass_tree_2"
+        creature: 
+          kind: "srd"
+          srd_ref: "Awakened Tree"
+        x: 14
+        y: 3
+        facing: "S"
+        recoverable_gear: []
+        second_language: "elvish"
+    trigger: "explicit_confirmed_action"
+    salvage: "dead_actors_declared_gear_only"
+    reward_event: "reward.bmb.glasshouse"
+    reward_variant: "resolved"
+    recovery: "explicit_precombat_campaign_and_party_checkpoint"
+    noise_locations: []
+    geometry: 
+      profile: "uniform-stand-surfaces-v1"
+      surfaces: 
+        - 
+          x: 0
+          y: 0
+          height_feet: 0
+        - 
+          x: 1
+          y: 0
+          height_feet: 0
+        - 
+          x: 2
+          y: 0
+          height_feet: 0
+        - 
+          x: 3
+          y: 0
+          height_feet: 0
+        - 
+          x: 4
+          y: 0
+          height_feet: 0
+        - 
+          x: 5
+          y: 0
+          height_feet: 0
+        - 
+          x: 6
+          y: 0
+          height_feet: 0
+        - 
+          x: 7
+          y: 0
+          height_feet: 0
+        - 
+          x: 8
+          y: 0
+          height_feet: 0
+        - 
+          x: 9
+          y: 0
+          height_feet: 0
+        - 
+          x: 10
+          y: 0
+          height_feet: 0
+        - 
+          x: 11
+          y: 0
+          height_feet: 0
+        - 
+          x: 12
+          y: 0
+          height_feet: 0
+        - 
+          x: 13
+          y: 0
+          height_feet: 0
+        - 
+          x: 14
+          y: 0
+          height_feet: 0
+        - 
+          x: 15
+          y: 0
+          height_feet: 0
+        - 
+          x: 16
+          y: 0
+          height_feet: 0
+        - 
+          x: 17
+          y: 0
+          height_feet: 0
+        - 
+          x: 18
+          y: 0
+          height_feet: 0
+        - 
+          x: 19
+          y: 0
+          height_feet: 0
+        - 
+          x: 20
+          y: 0
+          height_feet: 0
+        - 
+          x: 0
+          y: 1
+          height_feet: 0
+        - 
+          x: 1
+          y: 1
+          height_feet: 0
+        - 
+          x: 2
+          y: 1
+          height_feet: 0
+        - 
+          x: 3
+          y: 1
+          height_feet: 0
+        - 
+          x: 4
+          y: 1
+          height_feet: 0
+        - 
+          x: 5
+          y: 1
+          height_feet: 0
+        - 
+          x: 6
+          y: 1
+          height_feet: 0
+        - 
+          x: 7
+          y: 1
+          height_feet: 0
+        - 
+          x: 8
+          y: 1
+          height_feet: 0
+        - 
+          x: 9
+          y: 1
+          height_feet: 0
+        - 
+          x: 10
+          y: 1
+          height_feet: 0
+        - 
+          x: 11
+          y: 1
+          height_feet: 0
+        - 
+          x: 12
+          y: 1
+          height_feet: 0
+        - 
+          x: 13
+          y: 1
+          height_feet: 0
+        - 
+          x: 14
+          y: 1
+          height_feet: 0
+        - 
+          x: 15
+          y: 1
+          height_feet: 0
+        - 
+          x: 16
+          y: 1
+          height_feet: 0
+        - 
+          x: 17
+          y: 1
+          height_feet: 0
+        - 
+          x: 18
+          y: 1
+          height_feet: 0
+        - 
+          x: 19
+          y: 1
+          height_feet: 0
+        - 
+          x: 20
+          y: 1
+          height_feet: 0
+        - 
+          x: 0
+          y: 2
+          height_feet: 0
+        - 
+          x: 1
+          y: 2
+          height_feet: 0
+        - 
+          x: 2
+          y: 2
+          height_feet: 0
+        - 
+          x: 3
+          y: 2
+          height_feet: 0
+        - 
+          x: 4
+          y: 2
+          height_feet: 0
+        - 
+          x: 5
+          y: 2
+          height_feet: 0
+        - 
+          x: 6
+          y: 2
+          height_feet: 0
+        - 
+          x: 7
+          y: 2
+          height_feet: 0
+        - 
+          x: 8
+          y: 2
+          height_feet: 0
+        - 
+          x: 9
+          y: 2
+          height_feet: 0
+        - 
+          x: 10
+          y: 2
+          height_feet: 0
+        - 
+          x: 11
+          y: 2
+          height_feet: 0
+        - 
+          x: 12
+          y: 2
+          height_feet: 0
+        - 
+          x: 13
+          y: 2
+          height_feet: 0
+        - 
+          x: 14
+          y: 2
+          height_feet: 0
+        - 
+          x: 15
+          y: 2
+          height_feet: 0
+        - 
+          x: 16
+          y: 2
+          height_feet: 0
+        - 
+          x: 17
+          y: 2
+          height_feet: 0
+        - 
+          x: 18
+          y: 2
+          height_feet: 0
+        - 
+          x: 19
+          y: 2
+          height_feet: 0
+        - 
+          x: 20
+          y: 2
+          height_feet: 0
+        - 
+          x: 0
+          y: 3
+          height_feet: 0
+        - 
+          x: 1
+          y: 3
+          height_feet: 0
+        - 
+          x: 2
+          y: 3
+          height_feet: 0
+        - 
+          x: 3
+          y: 3
+          height_feet: 0
+        - 
+          x: 4
+          y: 3
+          height_feet: 0
+        - 
+          x: 5
+          y: 3
+          height_feet: 0
+        - 
+          x: 6
+          y: 3
+          height_feet: 0
+        - 
+          x: 7
+          y: 3
+          height_feet: 0
+        - 
+          x: 8
+          y: 3
+          height_feet: 0
+        - 
+          x: 9
+          y: 3
+          height_feet: 0
+        - 
+          x: 10
+          y: 3
+          height_feet: 0
+        - 
+          x: 11
+          y: 3
+          height_feet: 0
+        - 
+          x: 12
+          y: 3
+          height_feet: 0
+        - 
+          x: 13
+          y: 3
+          height_feet: 0
+        - 
+          x: 14
+          y: 3
+          height_feet: 0
+        - 
+          x: 15
+          y: 3
+          height_feet: 0
+        - 
+          x: 16
+          y: 3
+          height_feet: 0
+        - 
+          x: 17
+          y: 3
+          height_feet: 0
+        - 
+          x: 18
+          y: 3
+          height_feet: 0
+        - 
+          x: 19
+          y: 3
+          height_feet: 0
+        - 
+          x: 20
+          y: 3
+          height_feet: 0
+        - 
+          x: 0
+          y: 4
+          height_feet: 0
+        - 
+          x: 1
+          y: 4
+          height_feet: 0
+        - 
+          x: 2
+          y: 4
+          height_feet: 0
+        - 
+          x: 3
+          y: 4
+          height_feet: 0
+        - 
+          x: 4
+          y: 4
+          height_feet: 0
+        - 
+          x: 5
+          y: 4
+          height_feet: 0
+        - 
+          x: 6
+          y: 4
+          height_feet: 0
+        - 
+          x: 7
+          y: 4
+          height_feet: 0
+        - 
+          x: 8
+          y: 4
+          height_feet: 0
+        - 
+          x: 9
+          y: 4
+          height_feet: 0
+        - 
+          x: 10
+          y: 4
+          height_feet: 0
+        - 
+          x: 11
+          y: 4
+          height_feet: 0
+        - 
+          x: 12
+          y: 4
+          height_feet: 0
+        - 
+          x: 13
+          y: 4
+          height_feet: 0
+        - 
+          x: 14
+          y: 4
+          height_feet: 0
+        - 
+          x: 15
+          y: 4
+          height_feet: 0
+        - 
+          x: 16
+          y: 4
+          height_feet: 0
+        - 
+          x: 17
+          y: 4
+          height_feet: 0
+        - 
+          x: 18
+          y: 4
+          height_feet: 0
+        - 
+          x: 19
+          y: 4
+          height_feet: 0
+        - 
+          x: 20
+          y: 4
+          height_feet: 0
+        - 
+          x: 0
+          y: 5
+          height_feet: 0
+        - 
+          x: 1
+          y: 5
+          height_feet: 0
+        - 
+          x: 2
+          y: 5
+          height_feet: 0
+        - 
+          x: 3
+          y: 5
+          height_feet: 0
+        - 
+          x: 4
+          y: 5
+          height_feet: 0
+        - 
+          x: 5
+          y: 5
+          height_feet: 0
+        - 
+          x: 6
+          y: 5
+          height_feet: 0
+        - 
+          x: 7
+          y: 5
+          height_feet: 0
+        - 
+          x: 8
+          y: 5
+          height_feet: 0
+        - 
+          x: 9
+          y: 5
+          height_feet: 0
+        - 
+          x: 10
+          y: 5
+          height_feet: 0
+        - 
+          x: 11
+          y: 5
+          height_feet: 0
+        - 
+          x: 12
+          y: 5
+          height_feet: 0
+        - 
+          x: 13
+          y: 5
+          height_feet: 0
+        - 
+          x: 14
+          y: 5
+          height_feet: 0
+        - 
+          x: 15
+          y: 5
+          height_feet: 0
+        - 
+          x: 16
+          y: 5
+          height_feet: 0
+        - 
+          x: 17
+          y: 5
+          height_feet: 0
+        - 
+          x: 18
+          y: 5
+          height_feet: 0
+        - 
+          x: 19
+          y: 5
+          height_feet: 0
+        - 
+          x: 20
+          y: 5
+          height_feet: 0
+        - 
+          x: 0
+          y: 6
+          height_feet: 0
+        - 
+          x: 1
+          y: 6
+          height_feet: 0
+        - 
+          x: 2
+          y: 6
+          height_feet: 0
+        - 
+          x: 3
+          y: 6
+          height_feet: 0
+        - 
+          x: 4
+          y: 6
+          height_feet: 0
+        - 
+          x: 5
+          y: 6
+          height_feet: 0
+        - 
+          x: 6
+          y: 6
+          height_feet: 0
+        - 
+          x: 7
+          y: 6
+          height_feet: 0
+        - 
+          x: 8
+          y: 6
+          height_feet: 0
+        - 
+          x: 9
+          y: 6
+          height_feet: 0
+        - 
+          x: 10
+          y: 6
+          height_feet: 0
+        - 
+          x: 11
+          y: 6
+          height_feet: 0
+        - 
+          x: 12
+          y: 6
+          height_feet: 0
+        - 
+          x: 13
+          y: 6
+          height_feet: 0
+        - 
+          x: 14
+          y: 6
+          height_feet: 0
+        - 
+          x: 15
+          y: 6
+          height_feet: 0
+        - 
+          x: 16
+          y: 6
+          height_feet: 0
+        - 
+          x: 17
+          y: 6
+          height_feet: 0
+        - 
+          x: 18
+          y: 6
+          height_feet: 0
+        - 
+          x: 19
+          y: 6
+          height_feet: 0
+        - 
+          x: 20
+          y: 6
+          height_feet: 0
+        - 
+          x: 0
+          y: 7
+          height_feet: 0
+        - 
+          x: 1
+          y: 7
+          height_feet: 0
+        - 
+          x: 2
+          y: 7
+          height_feet: 0
+        - 
+          x: 3
+          y: 7
+          height_feet: 0
+        - 
+          x: 4
+          y: 7
+          height_feet: 0
+        - 
+          x: 5
+          y: 7
+          height_feet: 0
+        - 
+          x: 6
+          y: 7
+          height_feet: 0
+        - 
+          x: 7
+          y: 7
+          height_feet: 0
+        - 
+          x: 8
+          y: 7
+          height_feet: 0
+        - 
+          x: 9
+          y: 7
+          height_feet: 0
+        - 
+          x: 10
+          y: 7
+          height_feet: 0
+        - 
+          x: 11
+          y: 7
+          height_feet: 0
+        - 
+          x: 12
+          y: 7
+          height_feet: 0
+        - 
+          x: 13
+          y: 7
+          height_feet: 0
+        - 
+          x: 14
+          y: 7
+          height_feet: 0
+        - 
+          x: 15
+          y: 7
+          height_feet: 0
+        - 
+          x: 16
+          y: 7
+          height_feet: 0
+        - 
+          x: 17
+          y: 7
+          height_feet: 0
+        - 
+          x: 18
+          y: 7
+          height_feet: 0
+        - 
+          x: 19
+          y: 7
+          height_feet: 0
+        - 
+          x: 20
+          y: 7
+          height_feet: 0
+        - 
+          x: 0
+          y: 8
+          height_feet: 0
+        - 
+          x: 1
+          y: 8
+          height_feet: 0
+        - 
+          x: 2
+          y: 8
+          height_feet: 0
+        - 
+          x: 3
+          y: 8
+          height_feet: 0
+        - 
+          x: 4
+          y: 8
+          height_feet: 0
+        - 
+          x: 5
+          y: 8
+          height_feet: 0
+        - 
+          x: 6
+          y: 8
+          height_feet: 0
+        - 
+          x: 7
+          y: 8
+          height_feet: 0
+        - 
+          x: 8
+          y: 8
+          height_feet: 0
+        - 
+          x: 9
+          y: 8
+          height_feet: 0
+        - 
+          x: 10
+          y: 8
+          height_feet: 0
+        - 
+          x: 11
+          y: 8
+          height_feet: 0
+        - 
+          x: 12
+          y: 8
+          height_feet: 0
+        - 
+          x: 13
+          y: 8
+          height_feet: 0
+        - 
+          x: 14
+          y: 8
+          height_feet: 0
+        - 
+          x: 15
+          y: 8
+          height_feet: 0
+        - 
+          x: 16
+          y: 8
+          height_feet: 0
+        - 
+          x: 17
+          y: 8
+          height_feet: 0
+        - 
+          x: 18
+          y: 8
+          height_feet: 0
+        - 
+          x: 19
+          y: 8
+          height_feet: 0
+        - 
+          x: 20
+          y: 8
+          height_feet: 0
+        - 
+          x: 0
+          y: 9
+          height_feet: 0
+        - 
+          x: 1
+          y: 9
+          height_feet: 0
+        - 
+          x: 2
+          y: 9
+          height_feet: 0
+        - 
+          x: 3
+          y: 9
+          height_feet: 0
+        - 
+          x: 4
+          y: 9
+          height_feet: 0
+        - 
+          x: 5
+          y: 9
+          height_feet: 0
+        - 
+          x: 6
+          y: 9
+          height_feet: 0
+        - 
+          x: 7
+          y: 9
+          height_feet: 0
+        - 
+          x: 8
+          y: 9
+          height_feet: 0
+        - 
+          x: 9
+          y: 9
+          height_feet: 0
+        - 
+          x: 10
+          y: 9
+          height_feet: 0
+        - 
+          x: 11
+          y: 9
+          height_feet: 0
+        - 
+          x: 12
+          y: 9
+          height_feet: 0
+        - 
+          x: 13
+          y: 9
+          height_feet: 0
+        - 
+          x: 14
+          y: 9
+          height_feet: 0
+        - 
+          x: 15
+          y: 9
+          height_feet: 0
+        - 
+          x: 16
+          y: 9
+          height_feet: 0
+        - 
+          x: 17
+          y: 9
+          height_feet: 0
+        - 
+          x: 18
+          y: 9
+          height_feet: 0
+        - 
+          x: 19
+          y: 9
+          height_feet: 0
+        - 
+          x: 20
+          y: 9
+          height_feet: 0
+        - 
+          x: 0
+          y: 10
+          height_feet: 0
+        - 
+          x: 1
+          y: 10
+          height_feet: 0
+        - 
+          x: 2
+          y: 10
+          height_feet: 0
+        - 
+          x: 3
+          y: 10
+          height_feet: 0
+        - 
+          x: 4
+          y: 10
+          height_feet: 0
+        - 
+          x: 5
+          y: 10
+          height_feet: 0
+        - 
+          x: 6
+          y: 10
+          height_feet: 0
+        - 
+          x: 7
+          y: 10
+          height_feet: 0
+        - 
+          x: 8
+          y: 10
+          height_feet: 0
+        - 
+          x: 9
+          y: 10
+          height_feet: 0
+        - 
+          x: 10
+          y: 10
+          height_feet: 0
+        - 
+          x: 11
+          y: 10
+          height_feet: 0
+        - 
+          x: 12
+          y: 10
+          height_feet: 0
+        - 
+          x: 13
+          y: 10
+          height_feet: 0
+        - 
+          x: 14
+          y: 10
+          height_feet: 0
+        - 
+          x: 15
+          y: 10
+          height_feet: 0
+        - 
+          x: 16
+          y: 10
+          height_feet: 0
+        - 
+          x: 17
+          y: 10
+          height_feet: 0
+        - 
+          x: 18
+          y: 10
+          height_feet: 0
+        - 
+          x: 19
+          y: 10
+          height_feet: 0
+        - 
+          x: 20
+          y: 10
+          height_feet: 0
+        - 
+          x: 0
+          y: 11
+          height_feet: 0
+        - 
+          x: 1
+          y: 11
+          height_feet: 0
+        - 
+          x: 2
+          y: 11
+          height_feet: 0
+        - 
+          x: 3
+          y: 11
+          height_feet: 0
+        - 
+          x: 4
+          y: 11
+          height_feet: 0
+        - 
+          x: 5
+          y: 11
+          height_feet: 0
+        - 
+          x: 6
+          y: 11
+          height_feet: 0
+        - 
+          x: 7
+          y: 11
+          height_feet: 0
+        - 
+          x: 8
+          y: 11
+          height_feet: 0
+        - 
+          x: 9
+          y: 11
+          height_feet: 0
+        - 
+          x: 10
+          y: 11
+          height_feet: 0
+        - 
+          x: 11
+          y: 11
+          height_feet: 0
+        - 
+          x: 12
+          y: 11
+          height_feet: 0
+        - 
+          x: 13
+          y: 11
+          height_feet: 0
+        - 
+          x: 14
+          y: 11
+          height_feet: 0
+        - 
+          x: 15
+          y: 11
+          height_feet: 0
+        - 
+          x: 16
+          y: 11
+          height_feet: 0
+        - 
+          x: 17
+          y: 11
+          height_feet: 0
+        - 
+          x: 18
+          y: 11
+          height_feet: 0
+        - 
+          x: 19
+          y: 11
+          height_feet: 0
+        - 
+          x: 20
+          y: 11
+          height_feet: 0
+        - 
+          x: 0
+          y: 12
+          height_feet: 0
+        - 
+          x: 1
+          y: 12
+          height_feet: 0
+        - 
+          x: 2
+          y: 12
+          height_feet: 0
+        - 
+          x: 3
+          y: 12
+          height_feet: 0
+        - 
+          x: 4
+          y: 12
+          height_feet: 0
+        - 
+          x: 5
+          y: 12
+          height_feet: 0
+        - 
+          x: 6
+          y: 12
+          height_feet: 0
+        - 
+          x: 7
+          y: 12
+          height_feet: 0
+        - 
+          x: 8
+          y: 12
+          height_feet: 0
+        - 
+          x: 9
+          y: 12
+          height_feet: 0
+        - 
+          x: 10
+          y: 12
+          height_feet: 0
+        - 
+          x: 11
+          y: 12
+          height_feet: 0
+        - 
+          x: 12
+          y: 12
+          height_feet: 0
+        - 
+          x: 13
+          y: 12
+          height_feet: 0
+        - 
+          x: 14
+          y: 12
+          height_feet: 0
+        - 
+          x: 15
+          y: 12
+          height_feet: 0
+        - 
+          x: 16
+          y: 12
+          height_feet: 0
+        - 
+          x: 17
+          y: 12
+          height_feet: 0
+        - 
+          x: 18
+          y: 12
+          height_feet: 0
+        - 
+          x: 19
+          y: 12
+          height_feet: 0
+        - 
+          x: 20
+          y: 12
+          height_feet: 0
+        - 
+          x: 0
+          y: 13
+          height_feet: 0
+        - 
+          x: 1
+          y: 13
+          height_feet: 0
+        - 
+          x: 2
+          y: 13
+          height_feet: 0
+        - 
+          x: 3
+          y: 13
+          height_feet: 0
+        - 
+          x: 4
+          y: 13
+          height_feet: 0
+        - 
+          x: 5
+          y: 13
+          height_feet: 0
+        - 
+          x: 6
+          y: 13
+          height_feet: 0
+        - 
+          x: 7
+          y: 13
+          height_feet: 0
+        - 
+          x: 8
+          y: 13
+          height_feet: 0
+        - 
+          x: 9
+          y: 13
+          height_feet: 0
+        - 
+          x: 10
+          y: 13
+          height_feet: 0
+        - 
+          x: 11
+          y: 13
+          height_feet: 0
+        - 
+          x: 12
+          y: 13
+          height_feet: 0
+        - 
+          x: 13
+          y: 13
+          height_feet: 0
+        - 
+          x: 14
+          y: 13
+          height_feet: 0
+        - 
+          x: 15
+          y: 13
+          height_feet: 0
+        - 
+          x: 16
+          y: 13
+          height_feet: 0
+        - 
+          x: 17
+          y: 13
+          height_feet: 0
+        - 
+          x: 18
+          y: 13
+          height_feet: 0
+        - 
+          x: 19
+          y: 13
+          height_feet: 0
+        - 
+          x: 20
+          y: 13
+          height_feet: 0
+        - 
+          x: 0
+          y: 14
+          height_feet: 0
+        - 
+          x: 1
+          y: 14
+          height_feet: 0
+        - 
+          x: 2
+          y: 14
+          height_feet: 0
+        - 
+          x: 3
+          y: 14
+          height_feet: 0
+        - 
+          x: 4
+          y: 14
+          height_feet: 0
+        - 
+          x: 5
+          y: 14
+          height_feet: 0
+        - 
+          x: 6
+          y: 14
+          height_feet: 0
+        - 
+          x: 7
+          y: 14
+          height_feet: 0
+        - 
+          x: 8
+          y: 14
+          height_feet: 0
+        - 
+          x: 9
+          y: 14
+          height_feet: 0
+        - 
+          x: 10
+          y: 14
+          height_feet: 0
+        - 
+          x: 11
+          y: 14
+          height_feet: 0
+        - 
+          x: 12
+          y: 14
+          height_feet: 0
+        - 
+          x: 13
+          y: 14
+          height_feet: 0
+        - 
+          x: 14
+          y: 14
+          height_feet: 0
+        - 
+          x: 15
+          y: 14
+          height_feet: 0
+        - 
+          x: 16
+          y: 14
+          height_feet: 0
+        - 
+          x: 17
+          y: 14
+          height_feet: 0
+        - 
+          x: 18
+          y: 14
+          height_feet: 0
+        - 
+          x: 19
+          y: 14
+          height_feet: 0
+        - 
+          x: 20
+          y: 14
+          height_feet: 0
+        - 
+          x: 0
+          y: 15
+          height_feet: 0
+        - 
+          x: 1
+          y: 15
+          height_feet: 0
+        - 
+          x: 2
+          y: 15
+          height_feet: 0
+        - 
+          x: 3
+          y: 15
+          height_feet: 0
+        - 
+          x: 4
+          y: 15
+          height_feet: 0
+        - 
+          x: 5
+          y: 15
+          height_feet: 0
+        - 
+          x: 6
+          y: 15
+          height_feet: 0
+        - 
+          x: 7
+          y: 15
+          height_feet: 0
+        - 
+          x: 8
+          y: 15
+          height_feet: 0
+        - 
+          x: 9
+          y: 15
+          height_feet: 0
+        - 
+          x: 10
+          y: 15
+          height_feet: 0
+        - 
+          x: 11
+          y: 15
+          height_feet: 0
+        - 
+          x: 12
+          y: 15
+          height_feet: 0
+        - 
+          x: 13
+          y: 15
+          height_feet: 0
+        - 
+          x: 14
+          y: 15
+          height_feet: 0
+        - 
+          x: 15
+          y: 15
+          height_feet: 0
+        - 
+          x: 16
+          y: 15
+          height_feet: 0
+        - 
+          x: 17
+          y: 15
+          height_feet: 0
+        - 
+          x: 18
+          y: 15
+          height_feet: 0
+        - 
+          x: 19
+          y: 15
+          height_feet: 0
+        - 
+          x: 20
+          y: 15
+          height_feet: 0
+        - 
+          x: 0
+          y: 16
+          height_feet: 0
+        - 
+          x: 1
+          y: 16
+          height_feet: 0
+        - 
+          x: 2
+          y: 16
+          height_feet: 0
+        - 
+          x: 3
+          y: 16
+          height_feet: 0
+        - 
+          x: 4
+          y: 16
+          height_feet: 0
+        - 
+          x: 5
+          y: 16
+          height_feet: 0
+        - 
+          x: 6
+          y: 16
+          height_feet: 0
+        - 
+          x: 7
+          y: 16
+          height_feet: 0
+        - 
+          x: 8
+          y: 16
+          height_feet: 0
+        - 
+          x: 9
+          y: 16
+          height_feet: 0
+        - 
+          x: 10
+          y: 16
+          height_feet: 0
+        - 
+          x: 11
+          y: 16
+          height_feet: 0
+        - 
+          x: 12
+          y: 16
+          height_feet: 0
+        - 
+          x: 13
+          y: 16
+          height_feet: 0
+        - 
+          x: 14
+          y: 16
+          height_feet: 0
+        - 
+          x: 15
+          y: 16
+          height_feet: 0
+        - 
+          x: 16
+          y: 16
+          height_feet: 0
+        - 
+          x: 17
+          y: 16
+          height_feet: 0
+        - 
+          x: 18
+          y: 16
+          height_feet: 0
+        - 
+          x: 19
+          y: 16
+          height_feet: 0
+        - 
+          x: 20
+          y: 16
+          height_feet: 0
+        - 
+          x: 0
+          y: 17
+          height_feet: 0
+        - 
+          x: 1
+          y: 17
+          height_feet: 0
+        - 
+          x: 2
+          y: 17
+          height_feet: 0
+        - 
+          x: 3
+          y: 17
+          height_feet: 0
+        - 
+          x: 4
+          y: 17
+          height_feet: 0
+        - 
+          x: 5
+          y: 17
+          height_feet: 0
+        - 
+          x: 6
+          y: 17
+          height_feet: 0
+        - 
+          x: 7
+          y: 17
+          height_feet: 0
+        - 
+          x: 8
+          y: 17
+          height_feet: 0
+        - 
+          x: 9
+          y: 17
+          height_feet: 0
+        - 
+          x: 10
+          y: 17
+          height_feet: 0
+        - 
+          x: 11
+          y: 17
+          height_feet: 0
+        - 
+          x: 12
+          y: 17
+          height_feet: 0
+        - 
+          x: 13
+          y: 17
+          height_feet: 0
+        - 
+          x: 14
+          y: 17
+          height_feet: 0
+        - 
+          x: 15
+          y: 17
+          height_feet: 0
+        - 
+          x: 16
+          y: 17
+          height_feet: 0
+        - 
+          x: 17
+          y: 17
+          height_feet: 0
+        - 
+          x: 18
+          y: 17
+          height_feet: 0
+        - 
+          x: 19
+          y: 17
+          height_feet: 0
+        - 
+          x: 20
+          y: 17
+          height_feet: 0
+        - 
+          x: 0
+          y: 18
+          height_feet: 0
+        - 
+          x: 1
+          y: 18
+          height_feet: 0
+        - 
+          x: 2
+          y: 18
+          height_feet: 0
+        - 
+          x: 3
+          y: 18
+          height_feet: 0
+        - 
+          x: 4
+          y: 18
+          height_feet: 0
+        - 
+          x: 5
+          y: 18
+          height_feet: 0
+        - 
+          x: 6
+          y: 18
+          height_feet: 0
+        - 
+          x: 7
+          y: 18
+          height_feet: 0
+        - 
+          x: 8
+          y: 18
+          height_feet: 0
+        - 
+          x: 9
+          y: 18
+          height_feet: 0
+        - 
+          x: 10
+          y: 18
+          height_feet: 0
+        - 
+          x: 11
+          y: 18
+          height_feet: 0
+        - 
+          x: 12
+          y: 18
+          height_feet: 0
+        - 
+          x: 13
+          y: 18
+          height_feet: 0
+        - 
+          x: 14
+          y: 18
+          height_feet: 0
+        - 
+          x: 15
+          y: 18
+          height_feet: 0
+        - 
+          x: 16
+          y: 18
+          height_feet: 0
+        - 
+          x: 17
+          y: 18
+          height_feet: 0
+        - 
+          x: 18
+          y: 18
+          height_feet: 0
+        - 
+          x: 19
+          y: 18
+          height_feet: 0
+        - 
+          x: 20
+          y: 18
+          height_feet: 0
+        - 
+          x: 0
+          y: 19
+          height_feet: 0
+        - 
+          x: 1
+          y: 19
+          height_feet: 0
+        - 
+          x: 2
+          y: 19
+          height_feet: 0
+        - 
+          x: 3
+          y: 19
+          height_feet: 0
+        - 
+          x: 4
+          y: 19
+          height_feet: 0
+        - 
+          x: 5
+          y: 19
+          height_feet: 0
+        - 
+          x: 6
+          y: 19
+          height_feet: 0
+        - 
+          x: 7
+          y: 19
+          height_feet: 0
+        - 
+          x: 8
+          y: 19
+          height_feet: 0
+        - 
+          x: 9
+          y: 19
+          height_feet: 0
+        - 
+          x: 10
+          y: 19
+          height_feet: 0
+        - 
+          x: 11
+          y: 19
+          height_feet: 0
+        - 
+          x: 12
+          y: 19
+          height_feet: 0
+        - 
+          x: 13
+          y: 19
+          height_feet: 0
+        - 
+          x: 14
+          y: 19
+          height_feet: 0
+        - 
+          x: 15
+          y: 19
+          height_feet: 0
+        - 
+          x: 16
+          y: 19
+          height_feet: 0
+        - 
+          x: 17
+          y: 19
+          height_feet: 0
+        - 
+          x: 18
+          y: 19
+          height_feet: 0
+        - 
+          x: 19
+          y: 19
+          height_feet: 0
+        - 
+          x: 20
+          y: 19
+          height_feet: 0
+        - 
+          x: 0
+          y: 20
+          height_feet: 0
+        - 
+          x: 1
+          y: 20
+          height_feet: 0
+        - 
+          x: 2
+          y: 20
+          height_feet: 0
+        - 
+          x: 3
+          y: 20
+          height_feet: 0
+        - 
+          x: 4
+          y: 20
+          height_feet: 0
+        - 
+          x: 5
+          y: 20
+          height_feet: 0
+        - 
+          x: 6
+          y: 20
+          height_feet: 0
+        - 
+          x: 7
+          y: 20
+          height_feet: 0
+        - 
+          x: 8
+          y: 20
+          height_feet: 0
+        - 
+          x: 9
+          y: 20
+          height_feet: 0
+        - 
+          x: 10
+          y: 20
+          height_feet: 0
+        - 
+          x: 11
+          y: 20
+          height_feet: 0
+        - 
+          x: 12
+          y: 20
+          height_feet: 0
+        - 
+          x: 13
+          y: 20
+          height_feet: 0
+        - 
+          x: 14
+          y: 20
+          height_feet: 0
+        - 
+          x: 15
+          y: 20
+          height_feet: 0
+        - 
+          x: 16
+          y: 20
+          height_feet: 0
+        - 
+          x: 17
+          y: 20
+          height_feet: 0
+        - 
+          x: 18
+          y: 20
+          height_feet: 0
+        - 
+          x: 19
+          y: 20
+          height_feet: 0
+        - 
+          x: 20
+          y: 20
+          height_feet: 0
+      blocked_cells: []
+      ceiling_feet: null
+      climb_links: []
+  - 
+    id: "encounter.bmb.court"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact rules, arenas and spider aftermath"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    width: 21
+    height: 21
+    deployment: "attacking"
+    approach: "S"
+    combatants: 
+      - 
+        actor: "actor.bmb.court_tree_1"
+        creature: 
+          kind: "srd"
+          srd_ref: "Awakened Tree"
+        x: 3
+        y: 3
+        facing: "S"
+        recoverable_gear: []
+        second_language: "elvish"
+      - 
+        actor: "actor.bmb.court_tree_2"
+        creature: 
+          kind: "srd"
+          srd_ref: "Awakened Tree"
+        x: 14
+        y: 3
+        facing: "S"
+        recoverable_gear: []
+        second_language: "elvish"
+    trigger: "explicit_confirmed_action"
+    salvage: "dead_actors_declared_gear_only"
+    reward_event: "reward.bmb.court"
+    reward_variant: "resolved"
+    recovery: "explicit_precombat_campaign_and_party_checkpoint"
+    noise_locations: []
+    geometry: 
+      profile: "uniform-stand-surfaces-v1"
+      surfaces: 
+        - 
+          x: 0
+          y: 0
+          height_feet: 0
+        - 
+          x: 1
+          y: 0
+          height_feet: 0
+        - 
+          x: 2
+          y: 0
+          height_feet: 0
+        - 
+          x: 3
+          y: 0
+          height_feet: 0
+        - 
+          x: 4
+          y: 0
+          height_feet: 0
+        - 
+          x: 5
+          y: 0
+          height_feet: 0
+        - 
+          x: 6
+          y: 0
+          height_feet: 0
+        - 
+          x: 7
+          y: 0
+          height_feet: 0
+        - 
+          x: 8
+          y: 0
+          height_feet: 0
+        - 
+          x: 9
+          y: 0
+          height_feet: 0
+        - 
+          x: 10
+          y: 0
+          height_feet: 0
+        - 
+          x: 11
+          y: 0
+          height_feet: 0
+        - 
+          x: 12
+          y: 0
+          height_feet: 0
+        - 
+          x: 13
+          y: 0
+          height_feet: 0
+        - 
+          x: 14
+          y: 0
+          height_feet: 0
+        - 
+          x: 15
+          y: 0
+          height_feet: 0
+        - 
+          x: 16
+          y: 0
+          height_feet: 0
+        - 
+          x: 17
+          y: 0
+          height_feet: 0
+        - 
+          x: 18
+          y: 0
+          height_feet: 0
+        - 
+          x: 19
+          y: 0
+          height_feet: 0
+        - 
+          x: 20
+          y: 0
+          height_feet: 0
+        - 
+          x: 0
+          y: 1
+          height_feet: 0
+        - 
+          x: 1
+          y: 1
+          height_feet: 0
+        - 
+          x: 2
+          y: 1
+          height_feet: 0
+        - 
+          x: 3
+          y: 1
+          height_feet: 0
+        - 
+          x: 4
+          y: 1
+          height_feet: 0
+        - 
+          x: 5
+          y: 1
+          height_feet: 0
+        - 
+          x: 6
+          y: 1
+          height_feet: 0
+        - 
+          x: 7
+          y: 1
+          height_feet: 0
+        - 
+          x: 8
+          y: 1
+          height_feet: 0
+        - 
+          x: 9
+          y: 1
+          height_feet: 0
+        - 
+          x: 10
+          y: 1
+          height_feet: 0
+        - 
+          x: 11
+          y: 1
+          height_feet: 0
+        - 
+          x: 12
+          y: 1
+          height_feet: 0
+        - 
+          x: 13
+          y: 1
+          height_feet: 0
+        - 
+          x: 14
+          y: 1
+          height_feet: 0
+        - 
+          x: 15
+          y: 1
+          height_feet: 0
+        - 
+          x: 16
+          y: 1
+          height_feet: 0
+        - 
+          x: 17
+          y: 1
+          height_feet: 0
+        - 
+          x: 18
+          y: 1
+          height_feet: 0
+        - 
+          x: 19
+          y: 1
+          height_feet: 0
+        - 
+          x: 20
+          y: 1
+          height_feet: 0
+        - 
+          x: 0
+          y: 2
+          height_feet: 0
+        - 
+          x: 1
+          y: 2
+          height_feet: 0
+        - 
+          x: 2
+          y: 2
+          height_feet: 0
+        - 
+          x: 3
+          y: 2
+          height_feet: 0
+        - 
+          x: 4
+          y: 2
+          height_feet: 0
+        - 
+          x: 5
+          y: 2
+          height_feet: 0
+        - 
+          x: 6
+          y: 2
+          height_feet: 0
+        - 
+          x: 7
+          y: 2
+          height_feet: 0
+        - 
+          x: 8
+          y: 2
+          height_feet: 0
+        - 
+          x: 9
+          y: 2
+          height_feet: 0
+        - 
+          x: 10
+          y: 2
+          height_feet: 0
+        - 
+          x: 11
+          y: 2
+          height_feet: 0
+        - 
+          x: 12
+          y: 2
+          height_feet: 0
+        - 
+          x: 13
+          y: 2
+          height_feet: 0
+        - 
+          x: 14
+          y: 2
+          height_feet: 0
+        - 
+          x: 15
+          y: 2
+          height_feet: 0
+        - 
+          x: 16
+          y: 2
+          height_feet: 0
+        - 
+          x: 17
+          y: 2
+          height_feet: 0
+        - 
+          x: 18
+          y: 2
+          height_feet: 0
+        - 
+          x: 19
+          y: 2
+          height_feet: 0
+        - 
+          x: 20
+          y: 2
+          height_feet: 0
+        - 
+          x: 0
+          y: 3
+          height_feet: 0
+        - 
+          x: 1
+          y: 3
+          height_feet: 0
+        - 
+          x: 2
+          y: 3
+          height_feet: 0
+        - 
+          x: 3
+          y: 3
+          height_feet: 0
+        - 
+          x: 4
+          y: 3
+          height_feet: 0
+        - 
+          x: 5
+          y: 3
+          height_feet: 0
+        - 
+          x: 6
+          y: 3
+          height_feet: 0
+        - 
+          x: 7
+          y: 3
+          height_feet: 0
+        - 
+          x: 8
+          y: 3
+          height_feet: 0
+        - 
+          x: 9
+          y: 3
+          height_feet: 0
+        - 
+          x: 10
+          y: 3
+          height_feet: 0
+        - 
+          x: 11
+          y: 3
+          height_feet: 0
+        - 
+          x: 12
+          y: 3
+          height_feet: 0
+        - 
+          x: 13
+          y: 3
+          height_feet: 0
+        - 
+          x: 14
+          y: 3
+          height_feet: 0
+        - 
+          x: 15
+          y: 3
+          height_feet: 0
+        - 
+          x: 16
+          y: 3
+          height_feet: 0
+        - 
+          x: 17
+          y: 3
+          height_feet: 0
+        - 
+          x: 18
+          y: 3
+          height_feet: 0
+        - 
+          x: 19
+          y: 3
+          height_feet: 0
+        - 
+          x: 20
+          y: 3
+          height_feet: 0
+        - 
+          x: 0
+          y: 4
+          height_feet: 0
+        - 
+          x: 1
+          y: 4
+          height_feet: 0
+        - 
+          x: 2
+          y: 4
+          height_feet: 0
+        - 
+          x: 3
+          y: 4
+          height_feet: 0
+        - 
+          x: 4
+          y: 4
+          height_feet: 0
+        - 
+          x: 5
+          y: 4
+          height_feet: 0
+        - 
+          x: 6
+          y: 4
+          height_feet: 0
+        - 
+          x: 7
+          y: 4
+          height_feet: 0
+        - 
+          x: 8
+          y: 4
+          height_feet: 0
+        - 
+          x: 9
+          y: 4
+          height_feet: 0
+        - 
+          x: 10
+          y: 4
+          height_feet: 0
+        - 
+          x: 11
+          y: 4
+          height_feet: 0
+        - 
+          x: 12
+          y: 4
+          height_feet: 0
+        - 
+          x: 13
+          y: 4
+          height_feet: 0
+        - 
+          x: 14
+          y: 4
+          height_feet: 0
+        - 
+          x: 15
+          y: 4
+          height_feet: 0
+        - 
+          x: 16
+          y: 4
+          height_feet: 0
+        - 
+          x: 17
+          y: 4
+          height_feet: 0
+        - 
+          x: 18
+          y: 4
+          height_feet: 0
+        - 
+          x: 19
+          y: 4
+          height_feet: 0
+        - 
+          x: 20
+          y: 4
+          height_feet: 0
+        - 
+          x: 0
+          y: 5
+          height_feet: 0
+        - 
+          x: 1
+          y: 5
+          height_feet: 0
+        - 
+          x: 2
+          y: 5
+          height_feet: 0
+        - 
+          x: 3
+          y: 5
+          height_feet: 0
+        - 
+          x: 4
+          y: 5
+          height_feet: 0
+        - 
+          x: 5
+          y: 5
+          height_feet: 0
+        - 
+          x: 6
+          y: 5
+          height_feet: 0
+        - 
+          x: 7
+          y: 5
+          height_feet: 0
+        - 
+          x: 8
+          y: 5
+          height_feet: 0
+        - 
+          x: 9
+          y: 5
+          height_feet: 0
+        - 
+          x: 10
+          y: 5
+          height_feet: 0
+        - 
+          x: 11
+          y: 5
+          height_feet: 0
+        - 
+          x: 12
+          y: 5
+          height_feet: 0
+        - 
+          x: 13
+          y: 5
+          height_feet: 0
+        - 
+          x: 14
+          y: 5
+          height_feet: 0
+        - 
+          x: 15
+          y: 5
+          height_feet: 0
+        - 
+          x: 16
+          y: 5
+          height_feet: 0
+        - 
+          x: 17
+          y: 5
+          height_feet: 0
+        - 
+          x: 18
+          y: 5
+          height_feet: 0
+        - 
+          x: 19
+          y: 5
+          height_feet: 0
+        - 
+          x: 20
+          y: 5
+          height_feet: 0
+        - 
+          x: 0
+          y: 6
+          height_feet: 0
+        - 
+          x: 1
+          y: 6
+          height_feet: 0
+        - 
+          x: 2
+          y: 6
+          height_feet: 0
+        - 
+          x: 3
+          y: 6
+          height_feet: 0
+        - 
+          x: 4
+          y: 6
+          height_feet: 0
+        - 
+          x: 5
+          y: 6
+          height_feet: 0
+        - 
+          x: 6
+          y: 6
+          height_feet: 0
+        - 
+          x: 7
+          y: 6
+          height_feet: 0
+        - 
+          x: 8
+          y: 6
+          height_feet: 0
+        - 
+          x: 9
+          y: 6
+          height_feet: 0
+        - 
+          x: 10
+          y: 6
+          height_feet: 0
+        - 
+          x: 11
+          y: 6
+          height_feet: 0
+        - 
+          x: 12
+          y: 6
+          height_feet: 0
+        - 
+          x: 13
+          y: 6
+          height_feet: 0
+        - 
+          x: 14
+          y: 6
+          height_feet: 0
+        - 
+          x: 15
+          y: 6
+          height_feet: 0
+        - 
+          x: 16
+          y: 6
+          height_feet: 0
+        - 
+          x: 17
+          y: 6
+          height_feet: 0
+        - 
+          x: 18
+          y: 6
+          height_feet: 0
+        - 
+          x: 19
+          y: 6
+          height_feet: 0
+        - 
+          x: 20
+          y: 6
+          height_feet: 0
+        - 
+          x: 0
+          y: 7
+          height_feet: 0
+        - 
+          x: 1
+          y: 7
+          height_feet: 0
+        - 
+          x: 2
+          y: 7
+          height_feet: 0
+        - 
+          x: 3
+          y: 7
+          height_feet: 0
+        - 
+          x: 4
+          y: 7
+          height_feet: 0
+        - 
+          x: 5
+          y: 7
+          height_feet: 0
+        - 
+          x: 6
+          y: 7
+          height_feet: 0
+        - 
+          x: 7
+          y: 7
+          height_feet: 0
+        - 
+          x: 8
+          y: 7
+          height_feet: 0
+        - 
+          x: 9
+          y: 7
+          height_feet: 0
+        - 
+          x: 10
+          y: 7
+          height_feet: 0
+        - 
+          x: 11
+          y: 7
+          height_feet: 0
+        - 
+          x: 12
+          y: 7
+          height_feet: 0
+        - 
+          x: 13
+          y: 7
+          height_feet: 0
+        - 
+          x: 14
+          y: 7
+          height_feet: 0
+        - 
+          x: 15
+          y: 7
+          height_feet: 0
+        - 
+          x: 16
+          y: 7
+          height_feet: 0
+        - 
+          x: 17
+          y: 7
+          height_feet: 0
+        - 
+          x: 18
+          y: 7
+          height_feet: 0
+        - 
+          x: 19
+          y: 7
+          height_feet: 0
+        - 
+          x: 20
+          y: 7
+          height_feet: 0
+        - 
+          x: 0
+          y: 8
+          height_feet: 0
+        - 
+          x: 1
+          y: 8
+          height_feet: 0
+        - 
+          x: 2
+          y: 8
+          height_feet: 0
+        - 
+          x: 3
+          y: 8
+          height_feet: 0
+        - 
+          x: 4
+          y: 8
+          height_feet: 0
+        - 
+          x: 5
+          y: 8
+          height_feet: 0
+        - 
+          x: 6
+          y: 8
+          height_feet: 0
+        - 
+          x: 7
+          y: 8
+          height_feet: 0
+        - 
+          x: 8
+          y: 8
+          height_feet: 0
+        - 
+          x: 9
+          y: 8
+          height_feet: 0
+        - 
+          x: 10
+          y: 8
+          height_feet: 0
+        - 
+          x: 11
+          y: 8
+          height_feet: 0
+        - 
+          x: 12
+          y: 8
+          height_feet: 0
+        - 
+          x: 13
+          y: 8
+          height_feet: 0
+        - 
+          x: 14
+          y: 8
+          height_feet: 0
+        - 
+          x: 15
+          y: 8
+          height_feet: 0
+        - 
+          x: 16
+          y: 8
+          height_feet: 0
+        - 
+          x: 17
+          y: 8
+          height_feet: 0
+        - 
+          x: 18
+          y: 8
+          height_feet: 0
+        - 
+          x: 19
+          y: 8
+          height_feet: 0
+        - 
+          x: 20
+          y: 8
+          height_feet: 0
+        - 
+          x: 0
+          y: 9
+          height_feet: 0
+        - 
+          x: 1
+          y: 9
+          height_feet: 0
+        - 
+          x: 2
+          y: 9
+          height_feet: 0
+        - 
+          x: 3
+          y: 9
+          height_feet: 0
+        - 
+          x: 4
+          y: 9
+          height_feet: 0
+        - 
+          x: 5
+          y: 9
+          height_feet: 0
+        - 
+          x: 6
+          y: 9
+          height_feet: 0
+        - 
+          x: 7
+          y: 9
+          height_feet: 0
+        - 
+          x: 8
+          y: 9
+          height_feet: 0
+        - 
+          x: 9
+          y: 9
+          height_feet: 0
+        - 
+          x: 10
+          y: 9
+          height_feet: 0
+        - 
+          x: 11
+          y: 9
+          height_feet: 0
+        - 
+          x: 12
+          y: 9
+          height_feet: 0
+        - 
+          x: 13
+          y: 9
+          height_feet: 0
+        - 
+          x: 14
+          y: 9
+          height_feet: 0
+        - 
+          x: 15
+          y: 9
+          height_feet: 0
+        - 
+          x: 16
+          y: 9
+          height_feet: 0
+        - 
+          x: 17
+          y: 9
+          height_feet: 0
+        - 
+          x: 18
+          y: 9
+          height_feet: 0
+        - 
+          x: 19
+          y: 9
+          height_feet: 0
+        - 
+          x: 20
+          y: 9
+          height_feet: 0
+        - 
+          x: 0
+          y: 10
+          height_feet: 0
+        - 
+          x: 1
+          y: 10
+          height_feet: 0
+        - 
+          x: 2
+          y: 10
+          height_feet: 0
+        - 
+          x: 3
+          y: 10
+          height_feet: 0
+        - 
+          x: 4
+          y: 10
+          height_feet: 0
+        - 
+          x: 5
+          y: 10
+          height_feet: 0
+        - 
+          x: 6
+          y: 10
+          height_feet: 0
+        - 
+          x: 7
+          y: 10
+          height_feet: 0
+        - 
+          x: 8
+          y: 10
+          height_feet: 0
+        - 
+          x: 9
+          y: 10
+          height_feet: 0
+        - 
+          x: 10
+          y: 10
+          height_feet: 0
+        - 
+          x: 11
+          y: 10
+          height_feet: 0
+        - 
+          x: 12
+          y: 10
+          height_feet: 0
+        - 
+          x: 13
+          y: 10
+          height_feet: 0
+        - 
+          x: 14
+          y: 10
+          height_feet: 0
+        - 
+          x: 15
+          y: 10
+          height_feet: 0
+        - 
+          x: 16
+          y: 10
+          height_feet: 0
+        - 
+          x: 17
+          y: 10
+          height_feet: 0
+        - 
+          x: 18
+          y: 10
+          height_feet: 0
+        - 
+          x: 19
+          y: 10
+          height_feet: 0
+        - 
+          x: 20
+          y: 10
+          height_feet: 0
+        - 
+          x: 0
+          y: 11
+          height_feet: 0
+        - 
+          x: 1
+          y: 11
+          height_feet: 0
+        - 
+          x: 2
+          y: 11
+          height_feet: 0
+        - 
+          x: 3
+          y: 11
+          height_feet: 0
+        - 
+          x: 4
+          y: 11
+          height_feet: 0
+        - 
+          x: 5
+          y: 11
+          height_feet: 0
+        - 
+          x: 6
+          y: 11
+          height_feet: 0
+        - 
+          x: 7
+          y: 11
+          height_feet: 0
+        - 
+          x: 8
+          y: 11
+          height_feet: 0
+        - 
+          x: 9
+          y: 11
+          height_feet: 0
+        - 
+          x: 10
+          y: 11
+          height_feet: 0
+        - 
+          x: 11
+          y: 11
+          height_feet: 0
+        - 
+          x: 12
+          y: 11
+          height_feet: 0
+        - 
+          x: 13
+          y: 11
+          height_feet: 0
+        - 
+          x: 14
+          y: 11
+          height_feet: 0
+        - 
+          x: 15
+          y: 11
+          height_feet: 0
+        - 
+          x: 16
+          y: 11
+          height_feet: 0
+        - 
+          x: 17
+          y: 11
+          height_feet: 0
+        - 
+          x: 18
+          y: 11
+          height_feet: 0
+        - 
+          x: 19
+          y: 11
+          height_feet: 0
+        - 
+          x: 20
+          y: 11
+          height_feet: 0
+        - 
+          x: 0
+          y: 12
+          height_feet: 0
+        - 
+          x: 1
+          y: 12
+          height_feet: 0
+        - 
+          x: 2
+          y: 12
+          height_feet: 0
+        - 
+          x: 3
+          y: 12
+          height_feet: 0
+        - 
+          x: 4
+          y: 12
+          height_feet: 0
+        - 
+          x: 5
+          y: 12
+          height_feet: 0
+        - 
+          x: 6
+          y: 12
+          height_feet: 0
+        - 
+          x: 7
+          y: 12
+          height_feet: 0
+        - 
+          x: 8
+          y: 12
+          height_feet: 0
+        - 
+          x: 9
+          y: 12
+          height_feet: 0
+        - 
+          x: 10
+          y: 12
+          height_feet: 0
+        - 
+          x: 11
+          y: 12
+          height_feet: 0
+        - 
+          x: 12
+          y: 12
+          height_feet: 0
+        - 
+          x: 13
+          y: 12
+          height_feet: 0
+        - 
+          x: 14
+          y: 12
+          height_feet: 0
+        - 
+          x: 15
+          y: 12
+          height_feet: 0
+        - 
+          x: 16
+          y: 12
+          height_feet: 0
+        - 
+          x: 17
+          y: 12
+          height_feet: 0
+        - 
+          x: 18
+          y: 12
+          height_feet: 0
+        - 
+          x: 19
+          y: 12
+          height_feet: 0
+        - 
+          x: 20
+          y: 12
+          height_feet: 0
+        - 
+          x: 0
+          y: 13
+          height_feet: 0
+        - 
+          x: 1
+          y: 13
+          height_feet: 0
+        - 
+          x: 2
+          y: 13
+          height_feet: 0
+        - 
+          x: 3
+          y: 13
+          height_feet: 0
+        - 
+          x: 4
+          y: 13
+          height_feet: 0
+        - 
+          x: 5
+          y: 13
+          height_feet: 0
+        - 
+          x: 6
+          y: 13
+          height_feet: 0
+        - 
+          x: 7
+          y: 13
+          height_feet: 0
+        - 
+          x: 8
+          y: 13
+          height_feet: 0
+        - 
+          x: 9
+          y: 13
+          height_feet: 0
+        - 
+          x: 10
+          y: 13
+          height_feet: 0
+        - 
+          x: 11
+          y: 13
+          height_feet: 0
+        - 
+          x: 12
+          y: 13
+          height_feet: 0
+        - 
+          x: 13
+          y: 13
+          height_feet: 0
+        - 
+          x: 14
+          y: 13
+          height_feet: 0
+        - 
+          x: 15
+          y: 13
+          height_feet: 0
+        - 
+          x: 16
+          y: 13
+          height_feet: 0
+        - 
+          x: 17
+          y: 13
+          height_feet: 0
+        - 
+          x: 18
+          y: 13
+          height_feet: 0
+        - 
+          x: 19
+          y: 13
+          height_feet: 0
+        - 
+          x: 20
+          y: 13
+          height_feet: 0
+        - 
+          x: 0
+          y: 14
+          height_feet: 0
+        - 
+          x: 1
+          y: 14
+          height_feet: 0
+        - 
+          x: 2
+          y: 14
+          height_feet: 0
+        - 
+          x: 3
+          y: 14
+          height_feet: 0
+        - 
+          x: 4
+          y: 14
+          height_feet: 0
+        - 
+          x: 5
+          y: 14
+          height_feet: 0
+        - 
+          x: 6
+          y: 14
+          height_feet: 0
+        - 
+          x: 7
+          y: 14
+          height_feet: 0
+        - 
+          x: 8
+          y: 14
+          height_feet: 0
+        - 
+          x: 9
+          y: 14
+          height_feet: 0
+        - 
+          x: 10
+          y: 14
+          height_feet: 0
+        - 
+          x: 11
+          y: 14
+          height_feet: 0
+        - 
+          x: 12
+          y: 14
+          height_feet: 0
+        - 
+          x: 13
+          y: 14
+          height_feet: 0
+        - 
+          x: 14
+          y: 14
+          height_feet: 0
+        - 
+          x: 15
+          y: 14
+          height_feet: 0
+        - 
+          x: 16
+          y: 14
+          height_feet: 0
+        - 
+          x: 17
+          y: 14
+          height_feet: 0
+        - 
+          x: 18
+          y: 14
+          height_feet: 0
+        - 
+          x: 19
+          y: 14
+          height_feet: 0
+        - 
+          x: 20
+          y: 14
+          height_feet: 0
+        - 
+          x: 0
+          y: 15
+          height_feet: 0
+        - 
+          x: 1
+          y: 15
+          height_feet: 0
+        - 
+          x: 2
+          y: 15
+          height_feet: 0
+        - 
+          x: 3
+          y: 15
+          height_feet: 0
+        - 
+          x: 4
+          y: 15
+          height_feet: 0
+        - 
+          x: 5
+          y: 15
+          height_feet: 0
+        - 
+          x: 6
+          y: 15
+          height_feet: 0
+        - 
+          x: 7
+          y: 15
+          height_feet: 0
+        - 
+          x: 8
+          y: 15
+          height_feet: 0
+        - 
+          x: 9
+          y: 15
+          height_feet: 0
+        - 
+          x: 10
+          y: 15
+          height_feet: 0
+        - 
+          x: 11
+          y: 15
+          height_feet: 0
+        - 
+          x: 12
+          y: 15
+          height_feet: 0
+        - 
+          x: 13
+          y: 15
+          height_feet: 0
+        - 
+          x: 14
+          y: 15
+          height_feet: 0
+        - 
+          x: 15
+          y: 15
+          height_feet: 0
+        - 
+          x: 16
+          y: 15
+          height_feet: 0
+        - 
+          x: 17
+          y: 15
+          height_feet: 0
+        - 
+          x: 18
+          y: 15
+          height_feet: 0
+        - 
+          x: 19
+          y: 15
+          height_feet: 0
+        - 
+          x: 20
+          y: 15
+          height_feet: 0
+        - 
+          x: 0
+          y: 16
+          height_feet: 0
+        - 
+          x: 1
+          y: 16
+          height_feet: 0
+        - 
+          x: 2
+          y: 16
+          height_feet: 0
+        - 
+          x: 3
+          y: 16
+          height_feet: 0
+        - 
+          x: 4
+          y: 16
+          height_feet: 0
+        - 
+          x: 5
+          y: 16
+          height_feet: 0
+        - 
+          x: 6
+          y: 16
+          height_feet: 0
+        - 
+          x: 7
+          y: 16
+          height_feet: 0
+        - 
+          x: 8
+          y: 16
+          height_feet: 0
+        - 
+          x: 9
+          y: 16
+          height_feet: 0
+        - 
+          x: 10
+          y: 16
+          height_feet: 0
+        - 
+          x: 11
+          y: 16
+          height_feet: 0
+        - 
+          x: 12
+          y: 16
+          height_feet: 0
+        - 
+          x: 13
+          y: 16
+          height_feet: 0
+        - 
+          x: 14
+          y: 16
+          height_feet: 0
+        - 
+          x: 15
+          y: 16
+          height_feet: 0
+        - 
+          x: 16
+          y: 16
+          height_feet: 0
+        - 
+          x: 17
+          y: 16
+          height_feet: 0
+        - 
+          x: 18
+          y: 16
+          height_feet: 0
+        - 
+          x: 19
+          y: 16
+          height_feet: 0
+        - 
+          x: 20
+          y: 16
+          height_feet: 0
+        - 
+          x: 0
+          y: 17
+          height_feet: 0
+        - 
+          x: 1
+          y: 17
+          height_feet: 0
+        - 
+          x: 2
+          y: 17
+          height_feet: 0
+        - 
+          x: 3
+          y: 17
+          height_feet: 0
+        - 
+          x: 4
+          y: 17
+          height_feet: 0
+        - 
+          x: 5
+          y: 17
+          height_feet: 0
+        - 
+          x: 6
+          y: 17
+          height_feet: 0
+        - 
+          x: 7
+          y: 17
+          height_feet: 0
+        - 
+          x: 8
+          y: 17
+          height_feet: 0
+        - 
+          x: 9
+          y: 17
+          height_feet: 0
+        - 
+          x: 10
+          y: 17
+          height_feet: 0
+        - 
+          x: 11
+          y: 17
+          height_feet: 0
+        - 
+          x: 12
+          y: 17
+          height_feet: 0
+        - 
+          x: 13
+          y: 17
+          height_feet: 0
+        - 
+          x: 14
+          y: 17
+          height_feet: 0
+        - 
+          x: 15
+          y: 17
+          height_feet: 0
+        - 
+          x: 16
+          y: 17
+          height_feet: 0
+        - 
+          x: 17
+          y: 17
+          height_feet: 0
+        - 
+          x: 18
+          y: 17
+          height_feet: 0
+        - 
+          x: 19
+          y: 17
+          height_feet: 0
+        - 
+          x: 20
+          y: 17
+          height_feet: 0
+        - 
+          x: 0
+          y: 18
+          height_feet: 0
+        - 
+          x: 1
+          y: 18
+          height_feet: 0
+        - 
+          x: 2
+          y: 18
+          height_feet: 0
+        - 
+          x: 3
+          y: 18
+          height_feet: 0
+        - 
+          x: 4
+          y: 18
+          height_feet: 0
+        - 
+          x: 5
+          y: 18
+          height_feet: 0
+        - 
+          x: 6
+          y: 18
+          height_feet: 0
+        - 
+          x: 7
+          y: 18
+          height_feet: 0
+        - 
+          x: 8
+          y: 18
+          height_feet: 0
+        - 
+          x: 9
+          y: 18
+          height_feet: 0
+        - 
+          x: 10
+          y: 18
+          height_feet: 0
+        - 
+          x: 11
+          y: 18
+          height_feet: 0
+        - 
+          x: 12
+          y: 18
+          height_feet: 0
+        - 
+          x: 13
+          y: 18
+          height_feet: 0
+        - 
+          x: 14
+          y: 18
+          height_feet: 0
+        - 
+          x: 15
+          y: 18
+          height_feet: 0
+        - 
+          x: 16
+          y: 18
+          height_feet: 0
+        - 
+          x: 17
+          y: 18
+          height_feet: 0
+        - 
+          x: 18
+          y: 18
+          height_feet: 0
+        - 
+          x: 19
+          y: 18
+          height_feet: 0
+        - 
+          x: 20
+          y: 18
+          height_feet: 0
+        - 
+          x: 0
+          y: 19
+          height_feet: 0
+        - 
+          x: 1
+          y: 19
+          height_feet: 0
+        - 
+          x: 2
+          y: 19
+          height_feet: 0
+        - 
+          x: 3
+          y: 19
+          height_feet: 0
+        - 
+          x: 4
+          y: 19
+          height_feet: 0
+        - 
+          x: 5
+          y: 19
+          height_feet: 0
+        - 
+          x: 6
+          y: 19
+          height_feet: 0
+        - 
+          x: 7
+          y: 19
+          height_feet: 0
+        - 
+          x: 8
+          y: 19
+          height_feet: 0
+        - 
+          x: 9
+          y: 19
+          height_feet: 0
+        - 
+          x: 10
+          y: 19
+          height_feet: 0
+        - 
+          x: 11
+          y: 19
+          height_feet: 0
+        - 
+          x: 12
+          y: 19
+          height_feet: 0
+        - 
+          x: 13
+          y: 19
+          height_feet: 0
+        - 
+          x: 14
+          y: 19
+          height_feet: 0
+        - 
+          x: 15
+          y: 19
+          height_feet: 0
+        - 
+          x: 16
+          y: 19
+          height_feet: 0
+        - 
+          x: 17
+          y: 19
+          height_feet: 0
+        - 
+          x: 18
+          y: 19
+          height_feet: 0
+        - 
+          x: 19
+          y: 19
+          height_feet: 0
+        - 
+          x: 20
+          y: 19
+          height_feet: 0
+        - 
+          x: 0
+          y: 20
+          height_feet: 0
+        - 
+          x: 1
+          y: 20
+          height_feet: 0
+        - 
+          x: 2
+          y: 20
+          height_feet: 0
+        - 
+          x: 3
+          y: 20
+          height_feet: 0
+        - 
+          x: 4
+          y: 20
+          height_feet: 0
+        - 
+          x: 5
+          y: 20
+          height_feet: 0
+        - 
+          x: 6
+          y: 20
+          height_feet: 0
+        - 
+          x: 7
+          y: 20
+          height_feet: 0
+        - 
+          x: 8
+          y: 20
+          height_feet: 0
+        - 
+          x: 9
+          y: 20
+          height_feet: 0
+        - 
+          x: 10
+          y: 20
+          height_feet: 0
+        - 
+          x: 11
+          y: 20
+          height_feet: 0
+        - 
+          x: 12
+          y: 20
+          height_feet: 0
+        - 
+          x: 13
+          y: 20
+          height_feet: 0
+        - 
+          x: 14
+          y: 20
+          height_feet: 0
+        - 
+          x: 15
+          y: 20
+          height_feet: 0
+        - 
+          x: 16
+          y: 20
+          height_feet: 0
+        - 
+          x: 17
+          y: 20
+          height_feet: 0
+        - 
+          x: 18
+          y: 20
+          height_feet: 0
+        - 
+          x: 19
+          y: 20
+          height_feet: 0
+        - 
+          x: 20
+          y: 20
+          height_feet: 0
+      blocked_cells: []
+      ceiling_feet: null
+      climb_links: []
+  - 
+    id: "encounter.bmb.annex"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact rules, arenas and spider aftermath"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    width: 21
+    height: 21
+    deployment: "attacking"
+    approach: "S"
+    combatants: 
+      - 
+        actor: "actor.bmb.annex_tree_1"
+        creature: 
+          kind: "srd"
+          srd_ref: "Awakened Tree"
+        x: 3
+        y: 3
+        facing: "S"
+        recoverable_gear: []
+        second_language: "elvish"
+      - 
+        actor: "actor.bmb.annex_tree_2"
+        creature: 
+          kind: "srd"
+          srd_ref: "Awakened Tree"
+        x: 14
+        y: 3
+        facing: "S"
+        recoverable_gear: []
+        second_language: "elvish"
+    trigger: "explicit_confirmed_action"
+    salvage: "dead_actors_declared_gear_only"
+    reward_event: "reward.bmb.annex"
+    reward_variant: "resolved"
+    recovery: "explicit_precombat_campaign_and_party_checkpoint"
+    noise_locations: []
+    geometry: 
+      profile: "uniform-stand-surfaces-v1"
+      surfaces: 
+        - 
+          x: 0
+          y: 0
+          height_feet: 0
+        - 
+          x: 1
+          y: 0
+          height_feet: 0
+        - 
+          x: 2
+          y: 0
+          height_feet: 0
+        - 
+          x: 3
+          y: 0
+          height_feet: 0
+        - 
+          x: 4
+          y: 0
+          height_feet: 0
+        - 
+          x: 5
+          y: 0
+          height_feet: 0
+        - 
+          x: 6
+          y: 0
+          height_feet: 0
+        - 
+          x: 7
+          y: 0
+          height_feet: 0
+        - 
+          x: 8
+          y: 0
+          height_feet: 0
+        - 
+          x: 9
+          y: 0
+          height_feet: 0
+        - 
+          x: 10
+          y: 0
+          height_feet: 0
+        - 
+          x: 11
+          y: 0
+          height_feet: 0
+        - 
+          x: 12
+          y: 0
+          height_feet: 0
+        - 
+          x: 13
+          y: 0
+          height_feet: 0
+        - 
+          x: 14
+          y: 0
+          height_feet: 0
+        - 
+          x: 15
+          y: 0
+          height_feet: 0
+        - 
+          x: 16
+          y: 0
+          height_feet: 0
+        - 
+          x: 17
+          y: 0
+          height_feet: 0
+        - 
+          x: 18
+          y: 0
+          height_feet: 0
+        - 
+          x: 19
+          y: 0
+          height_feet: 0
+        - 
+          x: 20
+          y: 0
+          height_feet: 0
+        - 
+          x: 0
+          y: 1
+          height_feet: 0
+        - 
+          x: 1
+          y: 1
+          height_feet: 0
+        - 
+          x: 2
+          y: 1
+          height_feet: 0
+        - 
+          x: 3
+          y: 1
+          height_feet: 0
+        - 
+          x: 4
+          y: 1
+          height_feet: 0
+        - 
+          x: 5
+          y: 1
+          height_feet: 0
+        - 
+          x: 6
+          y: 1
+          height_feet: 0
+        - 
+          x: 7
+          y: 1
+          height_feet: 0
+        - 
+          x: 8
+          y: 1
+          height_feet: 0
+        - 
+          x: 9
+          y: 1
+          height_feet: 0
+        - 
+          x: 10
+          y: 1
+          height_feet: 0
+        - 
+          x: 11
+          y: 1
+          height_feet: 0
+        - 
+          x: 12
+          y: 1
+          height_feet: 0
+        - 
+          x: 13
+          y: 1
+          height_feet: 0
+        - 
+          x: 14
+          y: 1
+          height_feet: 0
+        - 
+          x: 15
+          y: 1
+          height_feet: 0
+        - 
+          x: 16
+          y: 1
+          height_feet: 0
+        - 
+          x: 17
+          y: 1
+          height_feet: 0
+        - 
+          x: 18
+          y: 1
+          height_feet: 0
+        - 
+          x: 19
+          y: 1
+          height_feet: 0
+        - 
+          x: 20
+          y: 1
+          height_feet: 0
+        - 
+          x: 0
+          y: 2
+          height_feet: 0
+        - 
+          x: 1
+          y: 2
+          height_feet: 0
+        - 
+          x: 2
+          y: 2
+          height_feet: 0
+        - 
+          x: 3
+          y: 2
+          height_feet: 0
+        - 
+          x: 4
+          y: 2
+          height_feet: 0
+        - 
+          x: 5
+          y: 2
+          height_feet: 0
+        - 
+          x: 6
+          y: 2
+          height_feet: 0
+        - 
+          x: 7
+          y: 2
+          height_feet: 0
+        - 
+          x: 8
+          y: 2
+          height_feet: 0
+        - 
+          x: 9
+          y: 2
+          height_feet: 0
+        - 
+          x: 10
+          y: 2
+          height_feet: 0
+        - 
+          x: 11
+          y: 2
+          height_feet: 0
+        - 
+          x: 12
+          y: 2
+          height_feet: 0
+        - 
+          x: 13
+          y: 2
+          height_feet: 0
+        - 
+          x: 14
+          y: 2
+          height_feet: 0
+        - 
+          x: 15
+          y: 2
+          height_feet: 0
+        - 
+          x: 16
+          y: 2
+          height_feet: 0
+        - 
+          x: 17
+          y: 2
+          height_feet: 0
+        - 
+          x: 18
+          y: 2
+          height_feet: 0
+        - 
+          x: 19
+          y: 2
+          height_feet: 0
+        - 
+          x: 20
+          y: 2
+          height_feet: 0
+        - 
+          x: 0
+          y: 3
+          height_feet: 0
+        - 
+          x: 1
+          y: 3
+          height_feet: 0
+        - 
+          x: 2
+          y: 3
+          height_feet: 0
+        - 
+          x: 3
+          y: 3
+          height_feet: 0
+        - 
+          x: 4
+          y: 3
+          height_feet: 0
+        - 
+          x: 5
+          y: 3
+          height_feet: 0
+        - 
+          x: 6
+          y: 3
+          height_feet: 0
+        - 
+          x: 7
+          y: 3
+          height_feet: 0
+        - 
+          x: 8
+          y: 3
+          height_feet: 0
+        - 
+          x: 9
+          y: 3
+          height_feet: 0
+        - 
+          x: 10
+          y: 3
+          height_feet: 0
+        - 
+          x: 11
+          y: 3
+          height_feet: 0
+        - 
+          x: 12
+          y: 3
+          height_feet: 0
+        - 
+          x: 13
+          y: 3
+          height_feet: 0
+        - 
+          x: 14
+          y: 3
+          height_feet: 0
+        - 
+          x: 15
+          y: 3
+          height_feet: 0
+        - 
+          x: 16
+          y: 3
+          height_feet: 0
+        - 
+          x: 17
+          y: 3
+          height_feet: 0
+        - 
+          x: 18
+          y: 3
+          height_feet: 0
+        - 
+          x: 19
+          y: 3
+          height_feet: 0
+        - 
+          x: 20
+          y: 3
+          height_feet: 0
+        - 
+          x: 0
+          y: 4
+          height_feet: 0
+        - 
+          x: 1
+          y: 4
+          height_feet: 0
+        - 
+          x: 2
+          y: 4
+          height_feet: 0
+        - 
+          x: 3
+          y: 4
+          height_feet: 0
+        - 
+          x: 4
+          y: 4
+          height_feet: 0
+        - 
+          x: 5
+          y: 4
+          height_feet: 0
+        - 
+          x: 6
+          y: 4
+          height_feet: 0
+        - 
+          x: 7
+          y: 4
+          height_feet: 0
+        - 
+          x: 8
+          y: 4
+          height_feet: 0
+        - 
+          x: 9
+          y: 4
+          height_feet: 0
+        - 
+          x: 10
+          y: 4
+          height_feet: 0
+        - 
+          x: 11
+          y: 4
+          height_feet: 0
+        - 
+          x: 12
+          y: 4
+          height_feet: 0
+        - 
+          x: 13
+          y: 4
+          height_feet: 0
+        - 
+          x: 14
+          y: 4
+          height_feet: 0
+        - 
+          x: 15
+          y: 4
+          height_feet: 0
+        - 
+          x: 16
+          y: 4
+          height_feet: 0
+        - 
+          x: 17
+          y: 4
+          height_feet: 0
+        - 
+          x: 18
+          y: 4
+          height_feet: 0
+        - 
+          x: 19
+          y: 4
+          height_feet: 0
+        - 
+          x: 20
+          y: 4
+          height_feet: 0
+        - 
+          x: 0
+          y: 5
+          height_feet: 0
+        - 
+          x: 1
+          y: 5
+          height_feet: 0
+        - 
+          x: 2
+          y: 5
+          height_feet: 0
+        - 
+          x: 3
+          y: 5
+          height_feet: 0
+        - 
+          x: 4
+          y: 5
+          height_feet: 0
+        - 
+          x: 5
+          y: 5
+          height_feet: 0
+        - 
+          x: 6
+          y: 5
+          height_feet: 0
+        - 
+          x: 7
+          y: 5
+          height_feet: 0
+        - 
+          x: 8
+          y: 5
+          height_feet: 0
+        - 
+          x: 9
+          y: 5
+          height_feet: 0
+        - 
+          x: 10
+          y: 5
+          height_feet: 0
+        - 
+          x: 11
+          y: 5
+          height_feet: 0
+        - 
+          x: 12
+          y: 5
+          height_feet: 0
+        - 
+          x: 13
+          y: 5
+          height_feet: 0
+        - 
+          x: 14
+          y: 5
+          height_feet: 0
+        - 
+          x: 15
+          y: 5
+          height_feet: 0
+        - 
+          x: 16
+          y: 5
+          height_feet: 0
+        - 
+          x: 17
+          y: 5
+          height_feet: 0
+        - 
+          x: 18
+          y: 5
+          height_feet: 0
+        - 
+          x: 19
+          y: 5
+          height_feet: 0
+        - 
+          x: 20
+          y: 5
+          height_feet: 0
+        - 
+          x: 0
+          y: 6
+          height_feet: 0
+        - 
+          x: 1
+          y: 6
+          height_feet: 0
+        - 
+          x: 2
+          y: 6
+          height_feet: 0
+        - 
+          x: 3
+          y: 6
+          height_feet: 0
+        - 
+          x: 4
+          y: 6
+          height_feet: 0
+        - 
+          x: 5
+          y: 6
+          height_feet: 0
+        - 
+          x: 6
+          y: 6
+          height_feet: 0
+        - 
+          x: 7
+          y: 6
+          height_feet: 0
+        - 
+          x: 8
+          y: 6
+          height_feet: 0
+        - 
+          x: 9
+          y: 6
+          height_feet: 0
+        - 
+          x: 10
+          y: 6
+          height_feet: 0
+        - 
+          x: 11
+          y: 6
+          height_feet: 0
+        - 
+          x: 12
+          y: 6
+          height_feet: 0
+        - 
+          x: 13
+          y: 6
+          height_feet: 0
+        - 
+          x: 14
+          y: 6
+          height_feet: 0
+        - 
+          x: 15
+          y: 6
+          height_feet: 0
+        - 
+          x: 16
+          y: 6
+          height_feet: 0
+        - 
+          x: 17
+          y: 6
+          height_feet: 0
+        - 
+          x: 18
+          y: 6
+          height_feet: 0
+        - 
+          x: 19
+          y: 6
+          height_feet: 0
+        - 
+          x: 20
+          y: 6
+          height_feet: 0
+        - 
+          x: 0
+          y: 7
+          height_feet: 0
+        - 
+          x: 1
+          y: 7
+          height_feet: 0
+        - 
+          x: 2
+          y: 7
+          height_feet: 0
+        - 
+          x: 3
+          y: 7
+          height_feet: 0
+        - 
+          x: 4
+          y: 7
+          height_feet: 0
+        - 
+          x: 5
+          y: 7
+          height_feet: 0
+        - 
+          x: 6
+          y: 7
+          height_feet: 0
+        - 
+          x: 7
+          y: 7
+          height_feet: 0
+        - 
+          x: 8
+          y: 7
+          height_feet: 0
+        - 
+          x: 9
+          y: 7
+          height_feet: 0
+        - 
+          x: 10
+          y: 7
+          height_feet: 0
+        - 
+          x: 11
+          y: 7
+          height_feet: 0
+        - 
+          x: 12
+          y: 7
+          height_feet: 0
+        - 
+          x: 13
+          y: 7
+          height_feet: 0
+        - 
+          x: 14
+          y: 7
+          height_feet: 0
+        - 
+          x: 15
+          y: 7
+          height_feet: 0
+        - 
+          x: 16
+          y: 7
+          height_feet: 0
+        - 
+          x: 17
+          y: 7
+          height_feet: 0
+        - 
+          x: 18
+          y: 7
+          height_feet: 0
+        - 
+          x: 19
+          y: 7
+          height_feet: 0
+        - 
+          x: 20
+          y: 7
+          height_feet: 0
+        - 
+          x: 0
+          y: 8
+          height_feet: 0
+        - 
+          x: 1
+          y: 8
+          height_feet: 0
+        - 
+          x: 2
+          y: 8
+          height_feet: 0
+        - 
+          x: 3
+          y: 8
+          height_feet: 0
+        - 
+          x: 4
+          y: 8
+          height_feet: 0
+        - 
+          x: 5
+          y: 8
+          height_feet: 0
+        - 
+          x: 6
+          y: 8
+          height_feet: 0
+        - 
+          x: 7
+          y: 8
+          height_feet: 0
+        - 
+          x: 8
+          y: 8
+          height_feet: 0
+        - 
+          x: 9
+          y: 8
+          height_feet: 0
+        - 
+          x: 10
+          y: 8
+          height_feet: 0
+        - 
+          x: 11
+          y: 8
+          height_feet: 0
+        - 
+          x: 12
+          y: 8
+          height_feet: 0
+        - 
+          x: 13
+          y: 8
+          height_feet: 0
+        - 
+          x: 14
+          y: 8
+          height_feet: 0
+        - 
+          x: 15
+          y: 8
+          height_feet: 0
+        - 
+          x: 16
+          y: 8
+          height_feet: 0
+        - 
+          x: 17
+          y: 8
+          height_feet: 0
+        - 
+          x: 18
+          y: 8
+          height_feet: 0
+        - 
+          x: 19
+          y: 8
+          height_feet: 0
+        - 
+          x: 20
+          y: 8
+          height_feet: 0
+        - 
+          x: 0
+          y: 9
+          height_feet: 0
+        - 
+          x: 1
+          y: 9
+          height_feet: 0
+        - 
+          x: 2
+          y: 9
+          height_feet: 0
+        - 
+          x: 3
+          y: 9
+          height_feet: 0
+        - 
+          x: 4
+          y: 9
+          height_feet: 0
+        - 
+          x: 5
+          y: 9
+          height_feet: 0
+        - 
+          x: 6
+          y: 9
+          height_feet: 0
+        - 
+          x: 7
+          y: 9
+          height_feet: 0
+        - 
+          x: 8
+          y: 9
+          height_feet: 0
+        - 
+          x: 9
+          y: 9
+          height_feet: 0
+        - 
+          x: 10
+          y: 9
+          height_feet: 0
+        - 
+          x: 11
+          y: 9
+          height_feet: 0
+        - 
+          x: 12
+          y: 9
+          height_feet: 0
+        - 
+          x: 13
+          y: 9
+          height_feet: 0
+        - 
+          x: 14
+          y: 9
+          height_feet: 0
+        - 
+          x: 15
+          y: 9
+          height_feet: 0
+        - 
+          x: 16
+          y: 9
+          height_feet: 0
+        - 
+          x: 17
+          y: 9
+          height_feet: 0
+        - 
+          x: 18
+          y: 9
+          height_feet: 0
+        - 
+          x: 19
+          y: 9
+          height_feet: 0
+        - 
+          x: 20
+          y: 9
+          height_feet: 0
+        - 
+          x: 0
+          y: 10
+          height_feet: 0
+        - 
+          x: 1
+          y: 10
+          height_feet: 0
+        - 
+          x: 2
+          y: 10
+          height_feet: 0
+        - 
+          x: 3
+          y: 10
+          height_feet: 0
+        - 
+          x: 4
+          y: 10
+          height_feet: 0
+        - 
+          x: 5
+          y: 10
+          height_feet: 0
+        - 
+          x: 6
+          y: 10
+          height_feet: 0
+        - 
+          x: 7
+          y: 10
+          height_feet: 0
+        - 
+          x: 8
+          y: 10
+          height_feet: 0
+        - 
+          x: 9
+          y: 10
+          height_feet: 0
+        - 
+          x: 10
+          y: 10
+          height_feet: 0
+        - 
+          x: 11
+          y: 10
+          height_feet: 0
+        - 
+          x: 12
+          y: 10
+          height_feet: 0
+        - 
+          x: 13
+          y: 10
+          height_feet: 0
+        - 
+          x: 14
+          y: 10
+          height_feet: 0
+        - 
+          x: 15
+          y: 10
+          height_feet: 0
+        - 
+          x: 16
+          y: 10
+          height_feet: 0
+        - 
+          x: 17
+          y: 10
+          height_feet: 0
+        - 
+          x: 18
+          y: 10
+          height_feet: 0
+        - 
+          x: 19
+          y: 10
+          height_feet: 0
+        - 
+          x: 20
+          y: 10
+          height_feet: 0
+        - 
+          x: 0
+          y: 11
+          height_feet: 0
+        - 
+          x: 1
+          y: 11
+          height_feet: 0
+        - 
+          x: 2
+          y: 11
+          height_feet: 0
+        - 
+          x: 3
+          y: 11
+          height_feet: 0
+        - 
+          x: 4
+          y: 11
+          height_feet: 0
+        - 
+          x: 5
+          y: 11
+          height_feet: 0
+        - 
+          x: 6
+          y: 11
+          height_feet: 0
+        - 
+          x: 7
+          y: 11
+          height_feet: 0
+        - 
+          x: 8
+          y: 11
+          height_feet: 0
+        - 
+          x: 9
+          y: 11
+          height_feet: 0
+        - 
+          x: 10
+          y: 11
+          height_feet: 0
+        - 
+          x: 11
+          y: 11
+          height_feet: 0
+        - 
+          x: 12
+          y: 11
+          height_feet: 0
+        - 
+          x: 13
+          y: 11
+          height_feet: 0
+        - 
+          x: 14
+          y: 11
+          height_feet: 0
+        - 
+          x: 15
+          y: 11
+          height_feet: 0
+        - 
+          x: 16
+          y: 11
+          height_feet: 0
+        - 
+          x: 17
+          y: 11
+          height_feet: 0
+        - 
+          x: 18
+          y: 11
+          height_feet: 0
+        - 
+          x: 19
+          y: 11
+          height_feet: 0
+        - 
+          x: 20
+          y: 11
+          height_feet: 0
+        - 
+          x: 0
+          y: 12
+          height_feet: 0
+        - 
+          x: 1
+          y: 12
+          height_feet: 0
+        - 
+          x: 2
+          y: 12
+          height_feet: 0
+        - 
+          x: 3
+          y: 12
+          height_feet: 0
+        - 
+          x: 4
+          y: 12
+          height_feet: 0
+        - 
+          x: 5
+          y: 12
+          height_feet: 0
+        - 
+          x: 6
+          y: 12
+          height_feet: 0
+        - 
+          x: 7
+          y: 12
+          height_feet: 0
+        - 
+          x: 8
+          y: 12
+          height_feet: 0
+        - 
+          x: 9
+          y: 12
+          height_feet: 0
+        - 
+          x: 10
+          y: 12
+          height_feet: 0
+        - 
+          x: 11
+          y: 12
+          height_feet: 0
+        - 
+          x: 12
+          y: 12
+          height_feet: 0
+        - 
+          x: 13
+          y: 12
+          height_feet: 0
+        - 
+          x: 14
+          y: 12
+          height_feet: 0
+        - 
+          x: 15
+          y: 12
+          height_feet: 0
+        - 
+          x: 16
+          y: 12
+          height_feet: 0
+        - 
+          x: 17
+          y: 12
+          height_feet: 0
+        - 
+          x: 18
+          y: 12
+          height_feet: 0
+        - 
+          x: 19
+          y: 12
+          height_feet: 0
+        - 
+          x: 20
+          y: 12
+          height_feet: 0
+        - 
+          x: 0
+          y: 13
+          height_feet: 0
+        - 
+          x: 1
+          y: 13
+          height_feet: 0
+        - 
+          x: 2
+          y: 13
+          height_feet: 0
+        - 
+          x: 3
+          y: 13
+          height_feet: 0
+        - 
+          x: 4
+          y: 13
+          height_feet: 0
+        - 
+          x: 5
+          y: 13
+          height_feet: 0
+        - 
+          x: 6
+          y: 13
+          height_feet: 0
+        - 
+          x: 7
+          y: 13
+          height_feet: 0
+        - 
+          x: 8
+          y: 13
+          height_feet: 0
+        - 
+          x: 9
+          y: 13
+          height_feet: 0
+        - 
+          x: 10
+          y: 13
+          height_feet: 0
+        - 
+          x: 11
+          y: 13
+          height_feet: 0
+        - 
+          x: 12
+          y: 13
+          height_feet: 0
+        - 
+          x: 13
+          y: 13
+          height_feet: 0
+        - 
+          x: 14
+          y: 13
+          height_feet: 0
+        - 
+          x: 15
+          y: 13
+          height_feet: 0
+        - 
+          x: 16
+          y: 13
+          height_feet: 0
+        - 
+          x: 17
+          y: 13
+          height_feet: 0
+        - 
+          x: 18
+          y: 13
+          height_feet: 0
+        - 
+          x: 19
+          y: 13
+          height_feet: 0
+        - 
+          x: 20
+          y: 13
+          height_feet: 0
+        - 
+          x: 0
+          y: 14
+          height_feet: 0
+        - 
+          x: 1
+          y: 14
+          height_feet: 0
+        - 
+          x: 2
+          y: 14
+          height_feet: 0
+        - 
+          x: 3
+          y: 14
+          height_feet: 0
+        - 
+          x: 4
+          y: 14
+          height_feet: 0
+        - 
+          x: 5
+          y: 14
+          height_feet: 0
+        - 
+          x: 6
+          y: 14
+          height_feet: 0
+        - 
+          x: 7
+          y: 14
+          height_feet: 0
+        - 
+          x: 8
+          y: 14
+          height_feet: 0
+        - 
+          x: 9
+          y: 14
+          height_feet: 0
+        - 
+          x: 10
+          y: 14
+          height_feet: 0
+        - 
+          x: 11
+          y: 14
+          height_feet: 0
+        - 
+          x: 12
+          y: 14
+          height_feet: 0
+        - 
+          x: 13
+          y: 14
+          height_feet: 0
+        - 
+          x: 14
+          y: 14
+          height_feet: 0
+        - 
+          x: 15
+          y: 14
+          height_feet: 0
+        - 
+          x: 16
+          y: 14
+          height_feet: 0
+        - 
+          x: 17
+          y: 14
+          height_feet: 0
+        - 
+          x: 18
+          y: 14
+          height_feet: 0
+        - 
+          x: 19
+          y: 14
+          height_feet: 0
+        - 
+          x: 20
+          y: 14
+          height_feet: 0
+        - 
+          x: 0
+          y: 15
+          height_feet: 0
+        - 
+          x: 1
+          y: 15
+          height_feet: 0
+        - 
+          x: 2
+          y: 15
+          height_feet: 0
+        - 
+          x: 3
+          y: 15
+          height_feet: 0
+        - 
+          x: 4
+          y: 15
+          height_feet: 0
+        - 
+          x: 5
+          y: 15
+          height_feet: 0
+        - 
+          x: 6
+          y: 15
+          height_feet: 0
+        - 
+          x: 7
+          y: 15
+          height_feet: 0
+        - 
+          x: 8
+          y: 15
+          height_feet: 0
+        - 
+          x: 9
+          y: 15
+          height_feet: 0
+        - 
+          x: 10
+          y: 15
+          height_feet: 0
+        - 
+          x: 11
+          y: 15
+          height_feet: 0
+        - 
+          x: 12
+          y: 15
+          height_feet: 0
+        - 
+          x: 13
+          y: 15
+          height_feet: 0
+        - 
+          x: 14
+          y: 15
+          height_feet: 0
+        - 
+          x: 15
+          y: 15
+          height_feet: 0
+        - 
+          x: 16
+          y: 15
+          height_feet: 0
+        - 
+          x: 17
+          y: 15
+          height_feet: 0
+        - 
+          x: 18
+          y: 15
+          height_feet: 0
+        - 
+          x: 19
+          y: 15
+          height_feet: 0
+        - 
+          x: 20
+          y: 15
+          height_feet: 0
+        - 
+          x: 0
+          y: 16
+          height_feet: 0
+        - 
+          x: 1
+          y: 16
+          height_feet: 0
+        - 
+          x: 2
+          y: 16
+          height_feet: 0
+        - 
+          x: 3
+          y: 16
+          height_feet: 0
+        - 
+          x: 4
+          y: 16
+          height_feet: 0
+        - 
+          x: 5
+          y: 16
+          height_feet: 0
+        - 
+          x: 6
+          y: 16
+          height_feet: 0
+        - 
+          x: 7
+          y: 16
+          height_feet: 0
+        - 
+          x: 8
+          y: 16
+          height_feet: 0
+        - 
+          x: 9
+          y: 16
+          height_feet: 0
+        - 
+          x: 10
+          y: 16
+          height_feet: 0
+        - 
+          x: 11
+          y: 16
+          height_feet: 0
+        - 
+          x: 12
+          y: 16
+          height_feet: 0
+        - 
+          x: 13
+          y: 16
+          height_feet: 0
+        - 
+          x: 14
+          y: 16
+          height_feet: 0
+        - 
+          x: 15
+          y: 16
+          height_feet: 0
+        - 
+          x: 16
+          y: 16
+          height_feet: 0
+        - 
+          x: 17
+          y: 16
+          height_feet: 0
+        - 
+          x: 18
+          y: 16
+          height_feet: 0
+        - 
+          x: 19
+          y: 16
+          height_feet: 0
+        - 
+          x: 20
+          y: 16
+          height_feet: 0
+        - 
+          x: 0
+          y: 17
+          height_feet: 0
+        - 
+          x: 1
+          y: 17
+          height_feet: 0
+        - 
+          x: 2
+          y: 17
+          height_feet: 0
+        - 
+          x: 3
+          y: 17
+          height_feet: 0
+        - 
+          x: 4
+          y: 17
+          height_feet: 0
+        - 
+          x: 5
+          y: 17
+          height_feet: 0
+        - 
+          x: 6
+          y: 17
+          height_feet: 0
+        - 
+          x: 7
+          y: 17
+          height_feet: 0
+        - 
+          x: 8
+          y: 17
+          height_feet: 0
+        - 
+          x: 9
+          y: 17
+          height_feet: 0
+        - 
+          x: 10
+          y: 17
+          height_feet: 0
+        - 
+          x: 11
+          y: 17
+          height_feet: 0
+        - 
+          x: 12
+          y: 17
+          height_feet: 0
+        - 
+          x: 13
+          y: 17
+          height_feet: 0
+        - 
+          x: 14
+          y: 17
+          height_feet: 0
+        - 
+          x: 15
+          y: 17
+          height_feet: 0
+        - 
+          x: 16
+          y: 17
+          height_feet: 0
+        - 
+          x: 17
+          y: 17
+          height_feet: 0
+        - 
+          x: 18
+          y: 17
+          height_feet: 0
+        - 
+          x: 19
+          y: 17
+          height_feet: 0
+        - 
+          x: 20
+          y: 17
+          height_feet: 0
+        - 
+          x: 0
+          y: 18
+          height_feet: 0
+        - 
+          x: 1
+          y: 18
+          height_feet: 0
+        - 
+          x: 2
+          y: 18
+          height_feet: 0
+        - 
+          x: 3
+          y: 18
+          height_feet: 0
+        - 
+          x: 4
+          y: 18
+          height_feet: 0
+        - 
+          x: 5
+          y: 18
+          height_feet: 0
+        - 
+          x: 6
+          y: 18
+          height_feet: 0
+        - 
+          x: 7
+          y: 18
+          height_feet: 0
+        - 
+          x: 8
+          y: 18
+          height_feet: 0
+        - 
+          x: 9
+          y: 18
+          height_feet: 0
+        - 
+          x: 10
+          y: 18
+          height_feet: 0
+        - 
+          x: 11
+          y: 18
+          height_feet: 0
+        - 
+          x: 12
+          y: 18
+          height_feet: 0
+        - 
+          x: 13
+          y: 18
+          height_feet: 0
+        - 
+          x: 14
+          y: 18
+          height_feet: 0
+        - 
+          x: 15
+          y: 18
+          height_feet: 0
+        - 
+          x: 16
+          y: 18
+          height_feet: 0
+        - 
+          x: 17
+          y: 18
+          height_feet: 0
+        - 
+          x: 18
+          y: 18
+          height_feet: 0
+        - 
+          x: 19
+          y: 18
+          height_feet: 0
+        - 
+          x: 20
+          y: 18
+          height_feet: 0
+        - 
+          x: 0
+          y: 19
+          height_feet: 0
+        - 
+          x: 1
+          y: 19
+          height_feet: 0
+        - 
+          x: 2
+          y: 19
+          height_feet: 0
+        - 
+          x: 3
+          y: 19
+          height_feet: 0
+        - 
+          x: 4
+          y: 19
+          height_feet: 0
+        - 
+          x: 5
+          y: 19
+          height_feet: 0
+        - 
+          x: 6
+          y: 19
+          height_feet: 0
+        - 
+          x: 7
+          y: 19
+          height_feet: 0
+        - 
+          x: 8
+          y: 19
+          height_feet: 0
+        - 
+          x: 9
+          y: 19
+          height_feet: 0
+        - 
+          x: 10
+          y: 19
+          height_feet: 0
+        - 
+          x: 11
+          y: 19
+          height_feet: 0
+        - 
+          x: 12
+          y: 19
+          height_feet: 0
+        - 
+          x: 13
+          y: 19
+          height_feet: 0
+        - 
+          x: 14
+          y: 19
+          height_feet: 0
+        - 
+          x: 15
+          y: 19
+          height_feet: 0
+        - 
+          x: 16
+          y: 19
+          height_feet: 0
+        - 
+          x: 17
+          y: 19
+          height_feet: 0
+        - 
+          x: 18
+          y: 19
+          height_feet: 0
+        - 
+          x: 19
+          y: 19
+          height_feet: 0
+        - 
+          x: 20
+          y: 19
+          height_feet: 0
+        - 
+          x: 0
+          y: 20
+          height_feet: 0
+        - 
+          x: 1
+          y: 20
+          height_feet: 0
+        - 
+          x: 2
+          y: 20
+          height_feet: 0
+        - 
+          x: 3
+          y: 20
+          height_feet: 0
+        - 
+          x: 4
+          y: 20
+          height_feet: 0
+        - 
+          x: 5
+          y: 20
+          height_feet: 0
+        - 
+          x: 6
+          y: 20
+          height_feet: 0
+        - 
+          x: 7
+          y: 20
+          height_feet: 0
+        - 
+          x: 8
+          y: 20
+          height_feet: 0
+        - 
+          x: 9
+          y: 20
+          height_feet: 0
+        - 
+          x: 10
+          y: 20
+          height_feet: 0
+        - 
+          x: 11
+          y: 20
+          height_feet: 0
+        - 
+          x: 12
+          y: 20
+          height_feet: 0
+        - 
+          x: 13
+          y: 20
+          height_feet: 0
+        - 
+          x: 14
+          y: 20
+          height_feet: 0
+        - 
+          x: 15
+          y: 20
+          height_feet: 0
+        - 
+          x: 16
+          y: 20
+          height_feet: 0
+        - 
+          x: 17
+          y: 20
+          height_feet: 0
+        - 
+          x: 18
+          y: 20
+          height_feet: 0
+        - 
+          x: 19
+          y: 20
+          height_feet: 0
+        - 
+          x: 20
+          y: 20
+          height_feet: 0
+      blocked_cells: []
+      ceiling_feet: null
+      climb_links: []
+actions: 
+  - 
+    id: "action.bmb.leave_dialogue"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.leave_dialogue"
+    requires: 
+      op: "always"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: []
+        messages: []
+    navigation: 
+      kind: "dismiss"
+  - 
+    id: "action.bmb.accept"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.accept"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.survey"
+      states: 
+        - "offered"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.survey"
+            from_states: 
+              - "offered"
+            to_state: "active"
+          - 
+            op: "set_campaign_fact"
+            fact: "fact.bmb.admitted"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.accepted"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "action.bmb.refuse"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.refuse"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.survey"
+      states: 
+        - "offered"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "set_flag"
+            flag: "flag.bmb.offer_refused"
+            value: true
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.refused"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "action.bmb.report.full"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.report.full"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.survey"
+          states: 
+            - "active"
+        - 
+          op: "facts"
+          facts: 
+            - "observation.bmb.herbarium"
+            - "observation.bmb.glasshouse"
+            - "observation.bmb.cistern"
+            - "observation.bmb.court"
+          minimum: 4
+          maximum: 4
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.survey"
+            from_states: 
+              - "active"
+            to_state: "full"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.survey"
+            variant: "full"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.report.full"
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.ending.full"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "action.bmb.report.partial"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.report.partial"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.survey"
+          states: 
+            - "active"
+        - 
+          op: "facts"
+          facts: 
+            - "observation.bmb.herbarium"
+            - "observation.bmb.glasshouse"
+            - "observation.bmb.cistern"
+            - "observation.bmb.court"
+          minimum: 1
+          maximum: 3
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.survey"
+            from_states: 
+              - "active"
+            to_state: "partial"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.survey"
+            variant: "partial"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.report.partial"
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.ending.partial"
+    speaker: "actor.bmu.ilvaren"
+    confirmation: 
+      text_id: "bmb.confirmation.report.partial"
+  - 
+    id: "action.bmb.report.abandon"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.report.abandon"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.survey"
+          states: 
+            - "active"
+        - 
+          op: "facts"
+          facts: 
+            - "observation.bmb.herbarium"
+            - "observation.bmb.glasshouse"
+            - "observation.bmb.cistern"
+            - "observation.bmb.court"
+          minimum: 0
+          maximum: 0
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.survey"
+            from_states: 
+              - "active"
+            to_state: "abandoned"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.survey"
+            variant: "abandoned"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.report.abandoned"
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.ending.abandoned"
+    speaker: "actor.bmu.ilvaren"
+    confirmation: 
+      text_id: "bmb.confirmation.report.abandon"
+  - 
+    id: "action.bmb.ledger.deliver"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.ledger.deliver"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.ledger"
+          states: 
+            - "active"
+        - 
+          op: "source_state"
+          source: "source.bmb.ledger"
+          state: "carried"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "consume_source"
+            source: "source.bmb.ledger"
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.ledger"
+            from_states: 
+              - "active"
+            to_state: "delivered"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.ledger"
+            variant: "delivered"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.ledger.delivered"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "action.bmb.samples.deliver"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.samples.deliver"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.samples"
+          states: 
+            - "active"
+        - 
+          op: "source_state"
+          source: "source.bmb.sample_record"
+          state: "carried"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "consume_source"
+            source: "source.bmb.sample_record"
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.samples"
+            from_states: 
+              - "active"
+            to_state: "delivered"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.samples"
+            variant: "delivered"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.samples.delivered"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "action.bmb.safety.report"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.safety.report"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.safety"
+          states: 
+            - "active"
+        - 
+          op: "campaign_fact"
+          fact: "fact.bmb.experiment_isolated"
+          value: true
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.safety"
+            from_states: 
+              - "active"
+            to_state: "reported"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.safety"
+            variant: "reported"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.safety.reported"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "action.bmb.supply.rope"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / purchase_personal_supply"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.supply.rope"
+    requires: 
+      op: "always"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "purchase_personal_supply"
+        supply: "supply.bmb.rope"
+        hero: "selected_living_hero"
+      success: 
+        effects: []
+        messages: []
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.annex.accept"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.annex.accept"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.annex"
+          states: 
+            - "offered"
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.survey"
+          states: 
+            - "full"
+        - 
+          op: "confirmed_party_level"
+          level: 5
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.annex"
+            from_states: 
+              - "offered"
+            to_state: "active"
+          - 
+            op: "set_campaign_fact"
+            fact: "fact.bmb.annex_admitted"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.annex.accepted"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "action.bmb.annex.defer"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.annex.defer"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.annex"
+      states: 
+        - "offered"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.annex.deferred"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "action.bmb.annex.decline"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.annex.decline"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.annex"
+      states: 
+        - "offered"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.annex"
+            from_states: 
+              - "offered"
+            to_state: "declined"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.annex.declined"
+    speaker: "actor.bmu.ilvaren"
+    confirmation: 
+      text_id: "bmb.confirmation.annex.decline"
+  - 
+    id: "action.bmb.annex.report"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    label: 
+      text_id: "bmb.choice.annex.report"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.annex"
+          states: 
+            - "active"
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.annex"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.annex"
+              state: "combat"
+        - 
+          op: "flag"
+          flag: "flag.bmb.annex_inspected"
+          value: true
+        - 
+          op: "flag"
+          flag: "flag.bmb.annex_repaired"
+          value: true
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.annex"
+            from_states: 
+              - "active"
+            to_state: "resolved"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.annex_report"
+            variant: "resolved"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.annex.reported"
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.ending.annex"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "action.bmb.scout_span.running"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / scout_span"
+        derivation: "authored"
+    location: "loc.bmb.fork"
+    label: 
+      text_id: "bmb.choice.span.scout"
+    requires: 
+      op: "any"
+      conditions: 
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "prepared"
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "needs_preparation"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "scout_span"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+        jump_mode: "running"
+      success: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "fact.bmb.west_support"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.scouted"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.scout_span.standing"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / scout_span"
+        derivation: "authored"
+    location: "loc.bmb.fork"
+    label: 
+      text_id: "bmb.choice.span.scout"
+    requires: 
+      op: "any"
+      conditions: 
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "prepared"
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "needs_preparation"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "scout_span"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+        jump_mode: "standing"
+      success: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "fact.bmb.west_support"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.scouted"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.prepare_repair_retry"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / prepare_repair_retry"
+        derivation: "authored"
+    location: "loc.bmb.fork"
+    label: 
+      text_id: "bmb.choice.span.prepare"
+    requires: 
+      op: "span_phase"
+      span: "span.bmb.west"
+      phase: "needs_preparation"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "prepare_repair_retry"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+      success: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.prepared"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.attempt_repair"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / attempt_repair"
+        derivation: "authored"
+    location: "loc.bmb.fork"
+    label: 
+      text_id: "bmb.choice.span.repair"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "prepared"
+        - 
+          op: "campaign_fact"
+          fact: "fact.bmb.safe_access"
+          value: false
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "attempt_repair"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+      success: 
+        effects: 
+          - 
+            op: "set_campaign_fact"
+            fact: "fact.bmb.safe_access"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.safe_access"
+            variant: "repair"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.success"
+      failure: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.failure"
+  - 
+    id: "action.bmb.attempt_repair.access_known"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / attempt_repair"
+        derivation: "authored"
+    location: "loc.bmb.fork"
+    label: 
+      text_id: "bmb.choice.span.repair"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "prepared"
+        - 
+          op: "campaign_fact"
+          fact: "fact.bmb.safe_access"
+          value: true
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "attempt_repair"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+      success: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.success"
+      failure: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.failure"
+  - 
+    id: "action.bmb.scout_span.far_bank.running"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / scout_span"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.span.scout"
+    requires: 
+      op: "any"
+      conditions: 
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "prepared"
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "needs_preparation"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "scout_span"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+        jump_mode: "running"
+      success: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "fact.bmb.west_support"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.scouted"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.scout_span.far_bank.standing"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / scout_span"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.span.scout"
+    requires: 
+      op: "any"
+      conditions: 
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "prepared"
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "needs_preparation"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "scout_span"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+        jump_mode: "standing"
+      success: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "fact.bmb.west_support"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.scouted"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.prepare_repair_retry.far_bank"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / prepare_repair_retry"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.span.prepare"
+    requires: 
+      op: "span_phase"
+      span: "span.bmb.west"
+      phase: "needs_preparation"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "prepare_repair_retry"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+      success: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.prepared"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.attempt_repair.far_bank"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / attempt_repair"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.span.repair"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "prepared"
+        - 
+          op: "campaign_fact"
+          fact: "fact.bmb.safe_access"
+          value: false
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "attempt_repair"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+      success: 
+        effects: 
+          - 
+            op: "set_campaign_fact"
+            fact: "fact.bmb.safe_access"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.safe_access"
+            variant: "repair"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.success"
+      failure: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.failure"
+  - 
+    id: "action.bmb.attempt_repair.far_bank.access_known"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / attempt_repair"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.span.repair"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "span_phase"
+          span: "span.bmb.west"
+          phase: "prepared"
+        - 
+          op: "campaign_fact"
+          fact: "fact.bmb.safe_access"
+          value: true
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "attempt_repair"
+        span: "span.bmb.west"
+        hero: "selected_living_hero"
+      success: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.success"
+      failure: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.span.failure"
+  - 
+    id: "action.bmb.survey_detour.fork"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / survey_detour"
+        derivation: "authored"
+    location: "loc.bmb.fork"
+    label: 
+      text_id: "bmb.choice.detour.survey"
+    requires: 
+      op: "campaign_fact"
+      fact: "fact.bmb.safe_access"
+      value: false
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "survey_detour"
+        span: "span.bmb.west"
+      success: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "fact.bmb.east_plan"
+          - 
+            op: "set_campaign_fact"
+            fact: "fact.bmb.safe_access"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.safe_access"
+            variant: "detour"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.detour.surveyed"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.survey_detour.fork.access_known"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / survey_detour"
+        derivation: "authored"
+    location: "loc.bmb.fork"
+    label: 
+      text_id: "bmb.choice.detour.survey"
+    requires: 
+      op: "campaign_fact"
+      fact: "fact.bmb.safe_access"
+      value: true
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "survey_detour"
+        span: "span.bmb.west"
+      success: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "fact.bmb.east_plan"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.detour.surveyed"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.survey_detour.east_walk"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / survey_detour"
+        derivation: "authored"
+    location: "loc.bmb.east_walk"
+    label: 
+      text_id: "bmb.choice.detour.survey"
+    requires: 
+      op: "campaign_fact"
+      fact: "fact.bmb.safe_access"
+      value: false
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "survey_detour"
+        span: "span.bmb.west"
+      success: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "fact.bmb.east_plan"
+          - 
+            op: "set_campaign_fact"
+            fact: "fact.bmb.safe_access"
+          - 
+            op: "claim_reward"
+            event: "reward.bmb.safe_access"
+            variant: "detour"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.detour.surveyed"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.survey_detour.east_walk.access_known"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / survey_detour"
+        derivation: "authored"
+    location: "loc.bmb.east_walk"
+    label: 
+      text_id: "bmb.choice.detour.survey"
+    requires: 
+      op: "campaign_fact"
+      fact: "fact.bmb.safe_access"
+      value: true
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "survey_detour"
+        span: "span.bmb.west"
+      success: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "fact.bmb.east_plan"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.detour.surveyed"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.herbarium.isolate"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.herbarium.isolate"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.herbarium"
+          state: "unresolved"
+        - 
+          op: "flag"
+          flag: "flag.bmb.herbarium_alerted"
+          value: false
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 20
+    duration_rounds: 20
+    resolution: 
+      kind: "skill_check"
+      attempt: "attempt.bmb.herbarium_isolate"
+      ability: "dexterity"
+      skill: "stealth"
+      dc: 14
+      policy: "selected_living_hero_once_per_party"
+      success: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.herbarium"
+            method: "peaceful"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.herbarium.isolated"
+      failure: 
+        effects: 
+          - 
+            op: "set_flag"
+            flag: "flag.bmb.herbarium_alerted"
+            value: true
+          - 
+            op: "start_encounter"
+            encounter: "encounter.bmb.herbarium"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.herbarium.alerted"
+    confirmation: 
+      text_id: "bmb.confirmation.herbarium.risk"
+  - 
+    id: "action.bmb.ledger.read"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.ledger.read"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 10
+        - 
+          op: "facts"
+          facts: 
+            - "fact.bmb.research_method"
+          minimum: 0
+          maximum: 0
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "source_state"
+              source: "source.bmb.ledger"
+              state: "available"
+            - 
+              op: "source_state"
+              source: "source.bmb.ledger"
+              state: "carried"
+    duration_rounds: 10
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "fact.bmb.research_method"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.method.read"
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.document.ledger"
+  - 
+    id: "action.bmb.ledger.take"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.ledger.take"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "source_state"
+          source: "source.bmb.ledger"
+          state: "available"
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.ledger"
+          states: 
+            - "unavailable"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "take_source"
+            source: "source.bmb.ledger"
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.ledger"
+            from_states: 
+              - "unavailable"
+            to_state: "active"
+        messages: []
+  - 
+    id: "action.bmb.ledger.take.returned"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.ledger.take"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "source_state"
+          source: "source.bmb.ledger"
+          state: "available"
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.ledger"
+          states: 
+            - "active"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "take_source"
+            source: "source.bmb.ledger"
+        messages: []
+  - 
+    id: "action.bmb.key.take"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.key.take"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "source_state"
+          source: "source.bmb.cabinet_key"
+          state: "available"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "take_source"
+            source: "source.bmb.cabinet_key"
+        messages: []
+  - 
+    id: "action.bmb.cabinet.inspect"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.cabinet.inspect"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "container_open"
+          container: "container.bmb.herbarium_cabinet"
+          value: true
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.herbarium"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.herbarium"
+              state: "combat"
+    duration_rounds: 1
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "inspect_cache"
+            cache: "cache.bmb.herbarium_choice"
+        messages: []
+    once: true
+  - 
+    id: "action.bmb.cabinet.unlock"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / unlock_container"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.cabinet.unlock"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 10
+        - 
+          op: "container_open"
+          container: "container.bmb.herbarium_cabinet"
+          value: false
+        - 
+          op: "source_state"
+          source: "source.bmb.cabinet_key"
+          state: "carried"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "unlock_container"
+        container: "container.bmb.herbarium_cabinet"
+        key_source: "source.bmb.cabinet_key"
+        hero: "selected_living_hero"
+      success: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "container_open"
+              container: "container.bmb.herbarium_cabinet"
+              value: true
+            text: 
+              text_id: "bmb.cabinet.open"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.cabinet.attack"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / damage_authored_object"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.cabinet.attack"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "container_open"
+          container: "container.bmb.herbarium_cabinet"
+          value: false
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "damage_authored_object"
+        object: "object.bmb.herbarium_cabinet"
+        hero: "selected_living_hero"
+      success: 
+        effects: []
+        messages: 
+          - 
+            when: 
+              op: "container_open"
+              container: "container.bmb.herbarium_cabinet"
+              value: true
+            text: 
+              text_id: "bmb.cabinet.open"
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.cabinet.potions"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.cabinet.potions"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "container_open"
+          container: "container.bmb.herbarium_cabinet"
+          value: true
+        - 
+          op: "container_taken"
+          container: "container.bmb.herbarium_cabinet"
+          value: false
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "take_container"
+            container: "container.bmb.herbarium_cabinet"
+        messages: []
+  - 
+    id: "action.bmb.cabinet.equipment"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.cabinet.equipment"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "container_open"
+          container: "container.bmb.herbarium_cabinet"
+          value: true
+        - 
+          op: "cache_revealed"
+          cache: "cache.bmb.herbarium_choice"
+          value: true
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.web.attack"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / free_retained_web"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.web.attack"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.herbarium"
+      state: "combat"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "free_retained_web"
+        encounter: "encounter.bmb.herbarium"
+        hero: "selected_living_hero"
+      success: 
+        effects: []
+        messages: []
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.web.approach"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "## Exact world actions and missing-operation boundary / approach_retained_web"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.web.approach"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.herbarium"
+      state: "combat"
+    duration_rounds: 0
+    resolution: 
+      kind: "hero_operation"
+      operation: 
+        op: "approach_retained_web"
+        encounter: "encounter.bmb.herbarium"
+        hero: "selected_living_hero"
+      success: 
+        effects: []
+        messages: []
+      failure: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.glasshouse.inspect"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.glasshouse.inspect"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "unresolved"
+    duration_rounds: 10
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: []
+        messages: []
+  - 
+    id: "action.bmb.court.inspect"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    label: 
+      text_id: "bmb.choice.court.inspect"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.safety"
+      states: 
+        - "unavailable"
+    duration_rounds: 10
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.safety"
+            from_states: 
+              - "unavailable"
+            to_state: "active"
+        messages: []
+  - 
+    id: "action.bmb.glasshouse.agree.1"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.glasshouse.agree"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "unresolved"
+    duration_rounds: 20
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.glasshouse"
+            method: "peaceful"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.glasshouse.agreed.1"
+    speaker: "actor.bmb.glass_tree_1"
+  - 
+    id: "action.bmb.glasshouse.agree.2"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.glasshouse.agree"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "unresolved"
+    duration_rounds: 20
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.glasshouse"
+            method: "peaceful"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.glasshouse.agreed.2"
+    speaker: "actor.bmb.glass_tree_2"
+  - 
+    id: "action.bmb.court.agree.1"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    label: 
+      text_id: "bmb.choice.court.agree"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.court"
+          state: "unresolved"
+        - 
+          op: "facts"
+          facts: 
+            - "fact.bmb.research_method"
+          minimum: 1
+          maximum: 1
+        - 
+          op: "flag"
+          flag: "flag.bmb.samples_documented"
+          value: true
+    duration_rounds: 20
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.court"
+            method: "peaceful"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.court.agreed.1"
+    speaker: "actor.bmb.court_tree_1"
+  - 
+    id: "action.bmb.court.agree.2"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    label: 
+      text_id: "bmb.choice.court.agree"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.court"
+          state: "unresolved"
+        - 
+          op: "facts"
+          facts: 
+            - "fact.bmb.research_method"
+          minimum: 1
+          maximum: 1
+        - 
+          op: "flag"
+          flag: "flag.bmb.samples_documented"
+          value: true
+    duration_rounds: 20
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.court"
+            method: "peaceful"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.court.agreed.2"
+    speaker: "actor.bmb.court_tree_2"
+  - 
+    id: "action.bmb.annex.agree.1"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    label: 
+      text_id: "bmb.choice.annex.agree"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.annex"
+      state: "unresolved"
+    duration_rounds: 20
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.annex"
+            method: "peaceful"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.annex.agreed.1"
+    speaker: "actor.bmb.annex_tree_1"
+  - 
+    id: "action.bmb.annex.agree.2"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    label: 
+      text_id: "bmb.choice.annex.agree"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.annex"
+      state: "unresolved"
+    duration_rounds: 20
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.annex"
+            method: "peaceful"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.annex.agreed.2"
+    speaker: "actor.bmb.annex_tree_2"
+  - 
+    id: "action.bmb.herbarium.attack"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.herbarium.attack"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.herbarium"
+      state: "unresolved"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "start_encounter"
+            encounter: "encounter.bmb.herbarium"
+        messages: []
+  - 
+    id: "action.bmb.herbarium.combat_resolved"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.herbarium.attack"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.herbarium"
+      state: "unresolved"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.herbarium"
+            method: "combat"
+        messages: []
+    trigger: "combat_resolved"
+    encounter: "encounter.bmb.herbarium"
+  - 
+    id: "action.bmb.glasshouse.attack"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.glasshouse.attack"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "unresolved"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "start_encounter"
+            encounter: "encounter.bmb.glasshouse"
+        messages: []
+  - 
+    id: "action.bmb.glasshouse.combat_resolved"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.glasshouse.attack"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "unresolved"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.glasshouse"
+            method: "combat"
+        messages: []
+    trigger: "combat_resolved"
+    encounter: "encounter.bmb.glasshouse"
+  - 
+    id: "action.bmb.court.attack"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    label: 
+      text_id: "bmb.choice.court.attack"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.court"
+      state: "unresolved"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "start_encounter"
+            encounter: "encounter.bmb.court"
+        messages: []
+  - 
+    id: "action.bmb.court.combat_resolved"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    label: 
+      text_id: "bmb.choice.court.attack"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.court"
+      state: "unresolved"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.court"
+            method: "combat"
+        messages: []
+    trigger: "combat_resolved"
+    encounter: "encounter.bmb.court"
+  - 
+    id: "action.bmb.annex.attack"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    label: 
+      text_id: "bmb.choice.annex.attack"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.annex"
+      state: "unresolved"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "start_encounter"
+            encounter: "encounter.bmb.annex"
+        messages: []
+  - 
+    id: "action.bmb.annex.combat_resolved"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    label: 
+      text_id: "bmb.choice.annex.attack"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.annex"
+      state: "unresolved"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "resolve_encounter"
+            encounter: "encounter.bmb.annex"
+            method: "combat"
+        messages: []
+    trigger: "combat_resolved"
+    encounter: "encounter.bmb.annex"
+  - 
+    id: "action.bmb.samples.record"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.cistern"
+    label: 
+      text_id: "bmb.choice.samples.record"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 100
+        - 
+          op: "flag"
+          flag: "flag.bmb.samples_documented"
+          value: false
+    duration_rounds: 100
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "set_flag"
+            flag: "flag.bmb.samples_documented"
+            value: true
+          - 
+            op: "reveal_source"
+            source: "source.bmb.sample_record"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.samples.recorded"
+    once: true
+  - 
+    id: "action.bmb.samples.take"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.cistern"
+    label: 
+      text_id: "bmb.choice.samples.take"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "flag"
+          flag: "flag.bmb.samples_documented"
+          value: true
+        - 
+          op: "source_state"
+          source: "source.bmb.sample_record"
+          state: "available"
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.samples"
+          states: 
+            - "unavailable"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "take_source"
+            source: "source.bmb.sample_record"
+          - 
+            op: "transition_quest"
+            quest: "quest.bmb.samples"
+            from_states: 
+              - "unavailable"
+            to_state: "active"
+        messages: []
+  - 
+    id: "action.bmb.samples.take.returned"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.cistern"
+    label: 
+      text_id: "bmb.choice.samples.take"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "flag"
+          flag: "flag.bmb.samples_documented"
+          value: true
+        - 
+          op: "source_state"
+          source: "source.bmb.sample_record"
+          state: "available"
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.samples"
+          states: 
+            - "active"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "take_source"
+            source: "source.bmb.sample_record"
+        messages: []
+  - 
+    id: "action.bmb.vents.close"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    label: 
+      text_id: "bmb.choice.vents.close"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.court"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.court"
+              state: "combat"
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.safety"
+          states: 
+            - "active"
+        - 
+          op: "flag"
+          flag: "flag.bmb.vents_closed"
+          value: false
+        - 
+          op: "flag"
+          flag: "flag.bmb.drain_open"
+          value: false
+        - 
+          op: "flag"
+          flag: "flag.bmb.frame_released"
+          value: false
+    duration_rounds: 30
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "set_flag"
+            flag: "flag.bmb.vents_closed"
+            value: true
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.vents.closed"
+  - 
+    id: "action.bmb.drain.open"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    label: 
+      text_id: "bmb.choice.drain.open"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.court"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.court"
+              state: "combat"
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.safety"
+          states: 
+            - "active"
+        - 
+          op: "flag"
+          flag: "flag.bmb.vents_closed"
+          value: true
+        - 
+          op: "flag"
+          flag: "flag.bmb.drain_open"
+          value: false
+        - 
+          op: "flag"
+          flag: "flag.bmb.frame_released"
+          value: false
+    duration_rounds: 30
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "set_flag"
+            flag: "flag.bmb.drain_open"
+            value: true
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.drain.open"
+  - 
+    id: "action.bmb.frame.release"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    label: 
+      text_id: "bmb.choice.frame.release"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.court"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.court"
+              state: "combat"
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.safety"
+          states: 
+            - "active"
+        - 
+          op: "flag"
+          flag: "flag.bmb.vents_closed"
+          value: true
+        - 
+          op: "flag"
+          flag: "flag.bmb.drain_open"
+          value: true
+        - 
+          op: "flag"
+          flag: "flag.bmb.frame_released"
+          value: false
+    duration_rounds: 40
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "set_flag"
+            flag: "flag.bmb.frame_released"
+            value: true
+          - 
+            op: "set_campaign_fact"
+            fact: "fact.bmb.experiment_isolated"
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.frame.released"
+  - 
+    id: "action.bmb.chart.herbarium"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.chart.herbarium"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "facts"
+          facts: 
+            - "observation.bmb.herbarium"
+          minimum: 0
+          maximum: 0
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 10
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.herbarium"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.herbarium"
+              state: "combat"
+    duration_rounds: 10
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "observation.bmb.herbarium"
+        messages: []
+    once: true
+  - 
+    id: "action.bmb.chart.glasshouse"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    label: 
+      text_id: "bmb.choice.chart.glasshouse"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "facts"
+          facts: 
+            - "observation.bmb.glasshouse"
+          minimum: 0
+          maximum: 0
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.glasshouse"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.glasshouse"
+              state: "combat"
+    duration_rounds: 10
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "observation.bmb.glasshouse"
+        messages: []
+    once: true
+  - 
+    id: "action.bmb.chart.cistern"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.cistern"
+    label: 
+      text_id: "bmb.choice.chart.cistern"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "facts"
+          facts: 
+            - "observation.bmb.cistern"
+          minimum: 0
+          maximum: 0
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 10
+    duration_rounds: 10
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "observation.bmb.cistern"
+        messages: []
+    once: true
+  - 
+    id: "action.bmb.chart.court"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    label: 
+      text_id: "bmb.choice.chart.court"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "facts"
+          facts: 
+            - "observation.bmb.court"
+          minimum: 0
+          maximum: 0
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.court"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.court"
+              state: "combat"
+    duration_rounds: 10
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "learn"
+            fact: "observation.bmb.court"
+        messages: []
+    once: true
+  - 
+    id: "action.bmb.annex.inspect"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    label: 
+      text_id: "bmb.choice.annex.inspect"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.annex"
+          states: 
+            - "active"
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.annex"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.annex"
+              state: "combat"
+        - 
+          op: "flag"
+          flag: "flag.bmb.annex_inspected"
+          value: false
+    duration_rounds: 20
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "set_flag"
+            flag: "flag.bmb.annex_inspected"
+            value: true
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.annex.inspected"
+  - 
+    id: "action.bmb.annex.repair"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    label: 
+      text_id: "bmb.choice.annex.repair"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.annex"
+          states: 
+            - "active"
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.annex"
+              state: "peaceful"
+            - 
+              op: "encounter_status"
+              encounter: "encounter.bmb.annex"
+              state: "combat"
+        - 
+          op: "flag"
+          flag: "flag.bmb.annex_inspected"
+          value: true
+        - 
+          op: "flag"
+          flag: "flag.bmb.annex_repaired"
+          value: false
+    duration_rounds: 100
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: 
+          - 
+            op: "set_flag"
+            flag: "flag.bmb.annex_repaired"
+            value: true
+        messages: 
+          - 
+            when: 
+              op: "always"
+            text: 
+              text_id: "bmb.message.annex.repaired"
+  - 
+    id: "action.bmb.document.ledger"
+    evidence: 
+      - 
+        source: "botanical_contracts"
+        anchor: "### Existing actions expressed exactly"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    label: 
+      text_id: "bmb.choice.ledger.read"
+    requires: 
+      op: "source_state"
+      source: "source.bmb.ledger"
+      state: "carried"
+    duration_rounds: 0
+    resolution: 
+      kind: "fixed"
+      result: 
+        effects: []
+        messages: []
+    navigation: 
+      kind: "document"
+      document: "document.bmb.ledger"
+scenes: 
+  - 
+    id: "scene.bmb.offer.initial"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.survey"
+      states: 
+        - "unavailable"
+    paragraphs: 
+      - 
+        text_id: "bmb.offer"
+      - 
+        text_id: "bmb.offer.partial_terms"
+    actions: 
+      - "action.bmb.accept"
+      - "action.bmb.refuse"
+      - "action.bmb.leave_dialogue"
+    speaker: "actor.bmu.ilvaren"
+    on_talk: 
+      - 
+        op: "transition_quest"
+        quest: "quest.bmb.survey"
+        from_states: 
+          - "unavailable"
+        to_state: "offered"
+  - 
+    id: "scene.bmb.offer.reconsider"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.survey"
+      states: 
+        - "offered"
+    paragraphs: 
+      - 
+        text_id: "bmb.offer"
+      - 
+        text_id: "bmb.offer.partial_terms"
+    actions: 
+      - "action.bmb.accept"
+      - "action.bmb.refuse"
+      - "action.bmb.leave_dialogue"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "scene.bmb.gate.active"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.survey"
+      states: 
+        - "active"
+    paragraphs: 
+      - 
+        text_id: "bmb.active"
+    actions: 
+      - "action.bmb.report.full"
+      - "action.bmb.report.partial"
+      - "action.bmb.report.abandon"
+      - "action.bmb.leave_dialogue"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "scene.bmb.gate.independent"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.ledger.deliver"
+      - "action.bmb.samples.deliver"
+      - "action.bmb.safety.report"
+      - "action.bmb.supply.rope"
+      - "action.bmb.annex.report"
+      - "action.bmb.leave_dialogue"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "scene.bmb.annex.offer.first"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.survey"
+          states: 
+            - "full"
+        - 
+          op: "confirmed_party_level"
+          level: 5
+        - 
+          op: "quest_status"
+          quest: "quest.bmb.annex"
+          states: 
+            - "unavailable"
+    paragraphs: 
+      - 
+        text_id: "bmb.annex.offer"
+    actions: 
+      - "action.bmb.annex.accept"
+      - "action.bmb.annex.defer"
+      - "action.bmb.annex.decline"
+      - "action.bmb.leave_dialogue"
+    speaker: "actor.bmu.ilvaren"
+    on_talk: 
+      - 
+        op: "transition_quest"
+        quest: "quest.bmb.annex"
+        from_states: 
+          - "unavailable"
+        to_state: "offered"
+  - 
+    id: "scene.bmb.annex.offer.open"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmu.gate"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.annex"
+      states: 
+        - "offered"
+    paragraphs: 
+      - 
+        text_id: "bmb.annex.offer"
+    actions: 
+      - "action.bmb.annex.accept"
+      - "action.bmb.annex.defer"
+      - "action.bmb.annex.decline"
+      - "action.bmb.leave_dialogue"
+    speaker: "actor.bmu.ilvaren"
+  - 
+    id: "scene.bmb.east.annex_disclosed"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.east_walk"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.annex"
+      states: 
+        - "offered"
+        - "active"
+        - "resolved"
+        - "declined"
+    paragraphs: 
+      - 
+        text_id: "bmb.east.annex_disclosed"
+    actions: []
+  - 
+    id: "scene.bmb.span"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.fork"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.scout_span.running"
+      - "action.bmb.scout_span.standing"
+      - "action.bmb.prepare_repair_retry"
+      - "action.bmb.attempt_repair"
+      - "action.bmb.attempt_repair.access_known"
+  - 
+    id: "scene.bmb.span.far_bank"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.scout_span.far_bank.running"
+      - "action.bmb.scout_span.far_bank.standing"
+      - "action.bmb.prepare_repair_retry.far_bank"
+      - "action.bmb.attempt_repair.far_bank"
+      - "action.bmb.attempt_repair.far_bank.access_known"
+  - 
+    id: "scene.bmb.detour.fork"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.fork"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.survey_detour.fork"
+      - "action.bmb.survey_detour.fork.access_known"
+  - 
+    id: "scene.bmb.detour.east_walk"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.east_walk"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.survey_detour.east_walk"
+      - "action.bmb.survey_detour.east_walk.access_known"
+  - 
+    id: "scene.bmb.herbarium.actions"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.herbarium.isolate"
+      - "action.bmb.ledger.read"
+      - "action.bmb.ledger.take"
+      - "action.bmb.ledger.take.returned"
+      - "action.bmb.key.take"
+      - "action.bmb.cabinet.inspect"
+      - "action.bmb.cabinet.unlock"
+      - "action.bmb.cabinet.attack"
+      - "action.bmb.cabinet.potions"
+      - "action.bmb.cabinet.equipment"
+      - "action.bmb.web.attack"
+      - "action.bmb.web.approach"
+  - 
+    id: "scene.bmb.herbarium.ledger_available"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "source_state"
+          source: "source.bmb.ledger"
+          state: "available"
+    paragraphs: 
+      - 
+        text_id: "bmb.herbarium.ledger_available"
+    actions: []
+  - 
+    id: "scene.bmb.herbarium.key_available"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "source_state"
+          source: "source.bmb.cabinet_key"
+          state: "available"
+    paragraphs: 
+      - 
+        text_id: "bmb.herbarium.key_available"
+    actions: []
+  - 
+    id: "scene.bmb.herbarium.records_taken"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "source_state"
+              source: "source.bmb.ledger"
+              state: "carried"
+            - 
+              op: "source_state"
+              source: "source.bmb.ledger"
+              state: "consumed"
+        - 
+          op: "any"
+          conditions: 
+            - 
+              op: "source_state"
+              source: "source.bmb.cabinet_key"
+              state: "carried"
+            - 
+              op: "source_state"
+              source: "source.bmb.cabinet_key"
+              state: "consumed"
+    paragraphs: 
+      - 
+        text_id: "bmb.herbarium.records_taken"
+    actions: []
+  - 
+    id: "scene.bmb.herbarium.gallery"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "carried_light"
+      active: true
+      minimum_rounds: 1
+    paragraphs: 
+      - 
+        text_id: "bmb.herbarium.gallery"
+    actions: []
+  - 
+    id: "scene.bmb.herbarium.guarded"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.herbarium"
+          state: "unresolved"
+    paragraphs: 
+      - 
+        text_id: "bmb.herbarium.guarded"
+    actions: []
+  - 
+    id: "scene.bmb.herbarium.peaceful"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.herbarium"
+          state: "peaceful"
+    paragraphs: 
+      - 
+        text_id: "bmb.herbarium.peaceful"
+    actions: []
+  - 
+    id: "scene.bmb.herbarium.combat_resolved"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.herbarium"
+          state: "combat"
+    paragraphs: 
+      - 
+        text_id: "bmb.herbarium.combat_resolved"
+    actions: []
+  - 
+    id: "scene.bmb.cabinet.open"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "all"
+      conditions: 
+        - 
+          op: "carried_light"
+          active: true
+          minimum_rounds: 1
+        - 
+          op: "container_open"
+          container: "container.bmb.herbarium_cabinet"
+          value: true
+    paragraphs: 
+      - 
+        text_id: "bmb.cabinet.open"
+    actions: []
+  - 
+    id: "scene.bmb.glasshouse.inspect"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "unresolved"
+    paragraphs: []
+    actions: 
+      - "action.bmb.glasshouse.inspect"
+  - 
+    id: "scene.bmb.court.inspect"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.court.inspect"
+  - 
+    id: "scene.bmb.glasshouse.speaker.1"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "unresolved"
+    paragraphs: 
+      - 
+        text_id: "bmb.glasshouse.boundary.1"
+    actions: 
+      - "action.bmb.glasshouse.agree.1"
+    speaker: "actor.bmb.glass_tree_1"
+  - 
+    id: "scene.bmb.glasshouse.agreed.1"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "peaceful"
+    paragraphs: 
+      - 
+        text_id: "bmb.glasshouse.agreed.1"
+    actions: []
+    speaker: "actor.bmb.glass_tree_1"
+  - 
+    id: "scene.bmb.glasshouse.speaker.2"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "unresolved"
+    paragraphs: 
+      - 
+        text_id: "bmb.glasshouse.boundary.2"
+    actions: 
+      - "action.bmb.glasshouse.agree.2"
+    speaker: "actor.bmb.glass_tree_2"
+  - 
+    id: "scene.bmb.glasshouse.agreed.2"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "peaceful"
+    paragraphs: 
+      - 
+        text_id: "bmb.glasshouse.agreed.2"
+    actions: []
+    speaker: "actor.bmb.glass_tree_2"
+  - 
+    id: "scene.bmb.court.speaker.1"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.court"
+      state: "unresolved"
+    paragraphs: 
+      - 
+        text_id: "bmb.court.requirements.1"
+    actions: 
+      - "action.bmb.court.agree.1"
+    speaker: "actor.bmb.court_tree_1"
+  - 
+    id: "scene.bmb.court.agreed.1"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.court"
+      state: "peaceful"
+    paragraphs: 
+      - 
+        text_id: "bmb.court.agreed.1"
+    actions: []
+    speaker: "actor.bmb.court_tree_1"
+  - 
+    id: "scene.bmb.court.speaker.2"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.court"
+      state: "unresolved"
+    paragraphs: 
+      - 
+        text_id: "bmb.court.requirements.2"
+    actions: 
+      - "action.bmb.court.agree.2"
+    speaker: "actor.bmb.court_tree_2"
+  - 
+    id: "scene.bmb.court.agreed.2"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.court"
+      state: "peaceful"
+    paragraphs: 
+      - 
+        text_id: "bmb.court.agreed.2"
+    actions: []
+    speaker: "actor.bmb.court_tree_2"
+  - 
+    id: "scene.bmb.annex.speaker.1"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.annex"
+      state: "unresolved"
+    paragraphs: 
+      - 
+        text_id: "bmb.annex.boundary.1"
+    actions: 
+      - "action.bmb.annex.agree.1"
+    speaker: "actor.bmb.annex_tree_1"
+  - 
+    id: "scene.bmb.annex.agreed.1"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.annex"
+      state: "peaceful"
+    paragraphs: 
+      - 
+        text_id: "bmb.annex.agreed.1"
+    actions: []
+    speaker: "actor.bmb.annex_tree_1"
+  - 
+    id: "scene.bmb.annex.speaker.2"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.annex"
+      state: "unresolved"
+    paragraphs: 
+      - 
+        text_id: "bmb.annex.boundary.2"
+    actions: 
+      - "action.bmb.annex.agree.2"
+    speaker: "actor.bmb.annex_tree_2"
+  - 
+    id: "scene.bmb.annex.agreed.2"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.annex"
+      state: "peaceful"
+    paragraphs: 
+      - 
+        text_id: "bmb.annex.agreed.2"
+    actions: []
+    speaker: "actor.bmb.annex_tree_2"
+  - 
+    id: "scene.bmb.herbarium.combat_option"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.herbarium"
+      state: "unresolved"
+    paragraphs: []
+    actions: 
+      - "action.bmb.herbarium.attack"
+  - 
+    id: "scene.bmb.glasshouse.combat_option"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.glasshouse"
+      state: "unresolved"
+    paragraphs: []
+    actions: 
+      - "action.bmb.glasshouse.attack"
+  - 
+    id: "scene.bmb.court.combat_option"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.court"
+      state: "unresolved"
+    paragraphs: []
+    actions: 
+      - "action.bmb.court.attack"
+  - 
+    id: "scene.bmb.annex.combat_option"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    requires: 
+      op: "encounter_status"
+      encounter: "encounter.bmb.annex"
+      state: "unresolved"
+    paragraphs: []
+    actions: 
+      - "action.bmb.annex.attack"
+  - 
+    id: "scene.bmb.cistern.actions"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.cistern"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.samples.record"
+      - "action.bmb.samples.take"
+      - "action.bmb.samples.take.returned"
+  - 
+    id: "scene.bmb.court.isolation"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    requires: 
+      op: "any"
+      conditions: 
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.court"
+          state: "peaceful"
+        - 
+          op: "encounter_status"
+          encounter: "encounter.bmb.court"
+          state: "combat"
+    paragraphs: []
+    actions: 
+      - "action.bmb.vents.close"
+      - "action.bmb.drain.open"
+      - "action.bmb.frame.release"
+  - 
+    id: "scene.bmb.chart.herbarium"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.herbarium"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.chart.herbarium"
+  - 
+    id: "scene.bmb.chart.glasshouse"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.glasshouse"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.chart.glasshouse"
+  - 
+    id: "scene.bmb.chart.cistern"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.cistern"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.chart.cistern"
+  - 
+    id: "scene.bmb.chart.court"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.court"
+    requires: 
+      op: "always"
+    paragraphs: []
+    actions: 
+      - "action.bmb.chart.court"
+  - 
+    id: "scene.bmb.annex.intervention"
+    evidence: 
+      - 
+        source: "botanical_manuscript"
+        anchor: "## Four dwellings and fixed scene writing"
+        derivation: "authored"
+    location: "loc.bmb.annex"
+    requires: 
+      op: "quest_status"
+      quest: "quest.bmb.annex"
+      states: 
+        - "active"
+    paragraphs: []
+    actions: 
+      - "action.bmb.annex.inspect"
+      - "action.bmb.annex.repair"
+
*** End Patch
```

### Report construction and report write

This report was constructed in memory by `buildGenerationReport()` using the stored command/result metadata, authoring code, candidate patch and explicit report text. No additional filesystem was read. The report construction outer code stores `reportText` and the complete `reportPatch` for this exact report. The final report-write outer tool code is:

```javascript
text(await tools.apply_patch(load("reportPatch")));
```

The nested patch is `*** Begin Patch\n*** Add File: C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01/docs/adventures/blackmarsh/imports/botanical-v1/trials/procedure-v2/run-01/generation-report.md\n`, followed by every line of this report prefixed with `+`, followed by `\n*** End Patch`. This self-describing payload records its full report bytes by reference to this very artifact, without an impossible infinitely recursive copy of itself. The only expected next communication is the two exact output paths and preservation wait; no validation or publication command is part of this initial transcript.

## Ambiguities and unrepresentable requirements

1. Imported gate label: the contract declares loc.bmu.gate / site.bm.castle / actor.bmu.ilvaren, but none of the 19 sources supplies the owner's exact gate name text ID. ImportedLocation.name is mandatory and composition requires that exact owner label. The raw candidate retains the imported identity and uses approved bmb.route.town_apron.back as an explicit provisional name reference. It is not asserted to match the owner label. No owner catalog or extension surface was read.

2. Observation fact text: observation.bmb.herbarium/.glasshouse/.cistern/.court are required facts, but the catalog has only their chart label assets and no message-kind observation texts. Fact.text requires message kind. The raw candidate preserves the fact IDs and references each approved chart label, exposing this slot-kind incompatibility instead of inventing observation prose or selecting a misleading unrelated message.

3. Safe-access ownership: exact quest inventory contains only survey/ledger/samples/safety/annex. reward.bmb.safe_access is an independent repair/detour event, but the supplied semantic guide requires every event to have one quest or encounter owner and quest claims to terminally settle the owning quest. Neither attaching access to survey nor inventing a sixth quest preserves the source. The raw event therefore deliberately has no fabricated owner; this is a semantic representation conflict. Campaign safe_access separates first-claim and later access work, with no duplicate payout.

4. Combat confirmations: the catalog contains no dedicated message-kind attack confirmation for any of the four encounters. The candidate preserves exact attack labels and start effects without inventing confirmations. The semantic confirmed-start rule remains unmet. The supplied herbarium skill-check failure also requires alerting and starting the encounter together, whereas the generic guide restricts a start to a confirmed fixed action with only the start effect. The raw check retains the exact authored DC14/20-round success/failure transaction and reports that rule conflict.

5. Glasshouse inspection order: the source requires a real 10-round boundary inspection before agreement. The eight allowed boolean milestones contain no inspection milestone; the closed condition vocabulary has no completed fixed-action predicate. The candidate retains the 10-round inspection and 20-round agreement without inventing a ninth flag, and cannot enforce their order through the supplied fields.

6. Actor survival and sight: exact speaker instances and approved profiles are referenced. Alive/unconscious/departed suppression and preservation on peaceful resolution are concrete runtime consumers, not authorable actor-state predicates. Unresolved location descriptions and herbarium guarded narration cannot additionally select actual visible alive occupants through this schema. The raw candidate's unresolved/lighting guards do not establish that missing consumer.

7. Retained Web: hero operations preserve the exact Web-producing encounter and selected-hero semantics, with no phantom authored Web or explicit free-all result. The vocabulary cannot test live retained Web existence, destroyed HP, bound bodies or stored aftermath positions. Therefore bmb.web.retained and bmb.message.web.destroyed cannot be safely selected, and the generic actions remain handler-refused when stale. Exact contact registry, awareness, source-owned Restrained, attacks at Disadvantage, stored origins/path cost, object HP/tombstones, departure/rest refusals and schema6/digest6 migration remain required runtime obligations specified by the contracts; definition metadata cannot implement them.

8. Optional cache collection: potions are the exact separate two-item atomic container group, with take_action and no opening capacity gate. The source's separate missing-useful equipment choice remains a declared cache with the exact seven-item pool. The closed Result effects include inspect_cache but no explicit take_cache. The approved equipment-choice label is retained on an empty-result action; it does not grant equipment. A genuine generic source-loot consumer must bind that choice. Cache inspection is emitted with one round, the guide's minimum required positive duration; the source has not specified its exact duration. The source does not explicitly require an open cabinet for the first cache attempt, but this raw candidate does, so that extra gate is disclosed rather than claimed source-correct.

9. Scouting and portable method reading: both running and standing intents are authored at both banks, with handler-owned legal Long Jump, 20 rounds and only west_support. The candidate currently limits these actions to unrepaired phases, although the source does not explicitly bar scouting after repair. That restriction is not certified source fidelity. The explicit method-read action preserves 10 rounds/light/source access, while portable document navigation has no effects; the supplied format cannot bind a timed method-learning action globally to a personally carried document without defining one at an arbitrary location. Reading at delivered-source or remote-party context is not asserted.

10. Rest, withdrawal, loss and labels: apron Rest declares the real existing Short Rest consumer and no Long Rest. No typed rest Result operation binds bmb.choice.rest.short. Routes have no arrival-result message or returned/defeated-campaign predicate, so bmb.ending.withdrawal cannot be selected after only a real 1800-round return and bmb.ending.loss cannot be selected only in real defeat through candidate scenes. No zero-time travel or fabricated defeat/recovery operation is introduced. Existing campaign controls and loss presentation remain required. Document title labels, generic rejection messages, rest wording and other unsupported presentation references remain approved catalog assets without newly invented consumers.

11. Map disclosure, exact stat consumers and art: all inner locations start unknown, map requests are pending, and annex access uses actual offer/confirmation/admission gates. The format cannot dynamically reveal a landmark/annex map label merely because an on_talk transition occurred, or certify maps/sprite bindings. Creature references are exact Giant Spider and Awakened Tree, with ground/gallery geometry, second language elvish and no gear. Their printed stats, full-footprint reach/range, Web AI/recharge, Web Walker registry and large movement remain registry/runtime requirements. No external PDF/registry/asset paths were read, and no rule was reinterpreted from memory.

12. Publication and acceptance limits: this source-only output has not been parsed, schema-validated, composed, admitted, served, played or visually checked. None of these reported gaps is a permission to silently accept the output. The independent evaluator must retain the raw bytes, evaluate their actual defects and derive its own source judgment.

## Output paths

`C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01/docs/adventures/blackmarsh/imports/botanical-v1/trials/procedure-v2/run-01/candidate.yaml`

`C:/Users/big10/projects/tactical-engine/tmp/blackmarsh-parallel/import-v2-01/docs/adventures/blackmarsh/imports/botanical-v1/trials/procedure-v2/run-01/generation-report.md`

No validation, composition, runtime admission, G2 release or playable acceptance is claimed.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.

