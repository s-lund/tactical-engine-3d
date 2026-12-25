# Adventure integration planning

Create `docs/adventures/<id>/PLAN.md` for each new adventure or integration of
new source into an existing adventure. Update that file when scope changes. For
a multi-adventure integration, use a stable integration ID and list every affected
package. Resolve repository paths below from the repo root.

## Reconnaissance and decisions

Read root `PLAN.md` and `CAPABILITIES.md`, then the delivery ledgers, learnings
and runtime consumers relevant to this source. Historical learnings explain
failures; current code and accepted delivery contracts establish what exists now.
Do not reschedule shipped primitives or assume catalog presence proves access,
resolution, persistence or a playable route.

Record source identity, version/edition, license, file/hash and section/page anchors.
Keep extraction failures, ambiguous interpretation, inferred connective prose,
intentional adaptations and unsupported mechanics distinct. A PDF needs extraction
and inspection of tables/keyed maps/scans as well as prose; preserve unresolved
material. Source-only Markdown/PDF importing is still a proving task under I1–I4,
not a capability certified by the two hand-authored fixtures.

For each consequential source requirement, map its anchor to candidate IR IDs,
an existing executable consumer (and evidence), or a missing dependency. Identify
story keys, clues, gates, endings and intended party/entry levels before deciding
what to implement. New node types are not the only gaps: existing fields may have
no consumer or fixture-specific behavior. Extend reusable operations; do not add
new story-ID branches. Keep unimplemented requirements visible and blocking when
they are necessary for a required route.

When mixing content, specify whether this is a standalone revision, content reuse,
portable-party continuation or an actual shared campaign. Map stable IDs and
renames for locations, actors, factions, items, quests and flags; resolve source
precedence and contradictions without silently merging identities. Check entry,
exit, no-return rules, deadlines/away-time, repeat rewards, deaths/rescues,
aftermath and save compatibility. Separate portable character resources from
adventure-instance state. Shared geography, campaign ownership, travel and persistent
NPC consequences remain K-series dependencies unless implemented and verified;
do not assume Mill and Hollowbeck already share a region. Other-ruleset conversion
needs explicit source-to-target mappings and uncertainty, not arithmetic scaling.

## Assign work by capability

| Role | Suitable work | Required handoff / review |
| --- | --- | --- |
| **A — Strong reasoning model** | Source interpretation; ambiguity and rules review; dependency/solvability analysis; party/reward and resource pacing; integration architecture; complex runtime/persistence changes; final acceptance | Owns contracts, resolves cross-file behavior, reviews B outputs and accepts integrated C assets |
| **B — Smaller/less capable model** | Bounded extraction with source anchors; data entry into an established schema; catalog wiring; repetitive migration under an explicit mapping; focused tests from supplied independent expectations; docs and evidence collection | Receives exact inputs, allowed files, schema/contract, expected output and checks. Escalates ambiguous semantics, new mechanics, failed invariants or cross-system changes to A |
| **C — Image-capable model/tool** | Missing raster portraits, sprite poses/directions, backgrounds, item art or spell visuals needed by a consuming scene | Receives reviewed identity/style, dimensions, asset role, reuse decisions and references. Follow asset-creation / ability-creation as applicable; A/B integrates and inspects actual rendered use |

Writing is a distinct **A writing pass**: provide a complete scene brief, character
profiles, source facts and forbidden revelations. Apply the text-authoring skill,
then review continuity and prose separately from implementation. Record the actual
writer/reviewer and disclose when one model filled both roles. Voice/translation
metadata does not commission audio or localized content.

These are capability assignments, not guarantees about model quality or an
instruction to launch parallel agents. Use the user's available models/preferences
when execution is requested. A single model may execute several roles. Mark C
unneeded when indexed assets suffice. Image generation does not own gameplay stats,
blocking geometry, registration or visual acceptance. Describe displayed equipment
as appearance; do not infer mechanical gear from art.

Each B task needs a bounded contract first. Each C commission depends on a reviewed
asset manifest and identity; check `assets_index.json`, reuse keys,
`world_model: false` and actual consuming scenes before commissioning. Combatants need the
asset skill's full pose/direction set and portrait; NPCs shown only in dialogue
need no speculative grid model. A preview approval required by the asset skill
remains part of that task.

Parallel opportunities must name disjoint file ownership. At most one worker edits
`map-visualizer/` or screenshots the map at a time. Runtime and art can proceed in
parallel only after their common identity/contract dependencies are settled;
integration and journey acceptance wait for both.

## Plan template

Use the following shape, replacing examples with this adventure's actual tasks.
Do not leave empty placeholders or mark future checks as passed. Supporting ledgers
may be separate files linked from this plan when they would make it unwieldy.

```markdown
# <Adventure or integration name> — integration plan

## Scope and baseline

- Source files, hashes/versions, license, edition and anchors:
- Integration mode, affected existing packages and save compatibility:
- Intended party sizes/builds, entry levels and fresh/continuing-party assumptions:
- Required routes/endings and explicit exclusions:
- Current reusable capabilities/assets and evidence:

## Source coverage and decisions

| Source anchor / requirement | IR IDs / consumer | Supported, adapted, unsupported or narrative-only | Decision / task |
| --- | --- | --- | --- |

Track omissions and inferred prose separately. Record unresolved choices, the
question needed, who resolves it, and which tasks depend on it.

## Integration contracts

- Identity/source-precedence map and entry/exit/state ownership:
- Reward locations, regional pools, party fit and actual bearer/access paths:
- Resource/XP/rest/deadline pacing and reliable key/clue routes:
- Authored interactions, utility/NPC reactions and unsupported operations:
- Asset reuse/commissions and consuming scenes:

## Division of labor and dependencies

| ID / status | Concrete task and output / files | A, B or C / rationale | Depends on | Acceptance evidence | Reviewer |
| --- | --- | --- | --- | --- | --- |

Critical path: <task IDs in prerequisite order>.
Parallel opportunities: <tasks and disjoint files>.
Blocked/deferred: <reason, affected routes and next action>.

## Acceptance matrix

| Route / party / starting resources | Normal actions and expected outcome | Persistence / failure checks | Evidence path / revision | Status |
| --- | --- | --- | --- | --- |

Keep source-import runs, focused fixtures, normal-UI journeys and inspected visual
evidence distinct. Include affected existing-adventure regression routes.

## Delivery record

- Source → candidate → corrections → registered package versions:
- Checks actually run, exact local revision and hosted run if pushed:
- Retained limitations, blocked requirements and remaining tasks:
```

A typical dependency shape is A source/contract review → B candidate data and A
needed runtime consumers; reviewed manifest → C missing images; validated data +
consumers + assets → integration → normal-UI acceptance. Replace this shape when
the source needs something different. Link shared engine gaps to root roadmap
IDs and define the required slice; do not copy all W/C/I/K work into the plan.

During delivery, retain pending/blocked status until the specified evidence exists.
A plan, populated metadata or a generated image alone does not complete integration.
