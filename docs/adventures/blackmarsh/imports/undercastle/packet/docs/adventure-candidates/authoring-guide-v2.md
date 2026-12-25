# Candidate v1 authoring guide, revision 2

This guide clarifies the existing `adventure-candidate` schema version 1 and
`authored-district-v1` semantics. It does not change the schema, validator,
reviewed source content or runtime support. Use it with
[v1.schema.json](v1.schema.json) and the [format contract](../adventure-candidates.md).
Freeze this revision as part of the next generation packet before using it in
an acceptance run. The original v1 trial packet remains immutable.

## Text references have slot-specific kinds

The JSON Schema describes the common `{text_id: ...}` shape. Semantic validation
also checks the referenced catalog asset's kind and dialogue speaker. A reviewed
asset is not automatically valid in every text slot.

| Candidate slot | Permitted catalog kinds |
| --- | --- |
| Package `title` | `label` |
| Site/location/actor/item `name` | `label` |
| Route `outbound_label`, `return_label` | `label` |
| Quest `title` | `label` |
| Quest `objective` | `label`, `message` |
| Fact `text` | `message` |
| Location description `fallback` and variant `text` | `narration` |
| Action `label` | `label` |
| Action `confirmation` | `message` |
| Fixed/check result `messages[].text` | `narration`, `message`, `ending`, `document`, `dialogue` |
| Scene `paragraphs[]` | `narration`, `dialogue`, `message` |
| Document `text` | `document` |

Dialogue references must match the containing action or scene's explicit
`speaker`, which must name an actor at that location. Labels used as quest
objectives cannot also be inserted as scene paragraphs. Objective/progress
presentation belongs to the quest consumer; choose an appropriate existing
narration/dialogue/message reference for a scene. Do not change an approved
asset's kind, invent prose or put a label into another slot to make it display.
If no permitted source-preserving representation exists, report that gap.

## Reference domains

An ID-shaped string still has to name the right kind of declared entity.

| Field | Reference domain |
| --- | --- |
| `assets[].subjects[]` | Sites, locations or actors only |
| `sites[].map_asset` | An asset whose role is `town_map` or `site_map` |
| Location `site` | Sites |
| Entry, route endpoints, entity `location` | Locations |
| Action/scene `speaker`, quest `giver`, combatant `actor` | Actors |
| Scene/obstacle `actions[]` | Actions at the same location; scene actions must be player-triggered |
| Item-source `item` | Items |
| Source condition/reveal/take/consume `source` | Item sources, not item definitions |
| Flag condition/write and obstacle `cleared_flag` | Flags |
| Fact condition/learn | Facts |
| Quest condition/transition | Quests and statuses declared by that quest |
| Reward claim | Reward event and a variant declared by that event |
| Encounter condition/start/resolve | Encounters |
| Cache condition/inspection | Caches |
| Attempt condition | A unique attempt ID owned by one skill-check action |
| Entity `evidence[].source` | Declared input sources |

Routes, quests, flags and other assets are not valid asset subjects. A region
map can declare its sites as subjects; route geometry and painted course
instructions remain separate visual integration work. Do not create a fake
location simply to give a route a permitted subject type.

## Encounter start and completion are different actions

A player action that starts combat uses `trigger: player`. Its top-level
`encounter` field must be absent or null. The target encounter belongs inside
its `start_encounter` effect. Starting combat requires a confirmation, a fixed
result and exactly that one effect. It cannot award or resolve the encounter.

An engine completion action uses `trigger: combat_resolved` and must set its
top-level `encounter` to the callback owner. It must resolve exactly that same
encounter with `method: combat`, at the encounter's location. Do not include
this callback in any player scene. Its required label does not make it a
player-selectable action.

Peaceful resolution uses a player action and `resolve_encounter` with
`method: peaceful`. Both outcomes use the encounter's declared reward event;
neither action separately claims that event or adds creature kill XP.

## Presentation paths must preserve state

A timed first-use action and a free reread are different paths. Where the
source requires rereading, author a separate zero-time, no-effect action
guarded by the known fact, or a known-fact scene that presents its message
without learning it again. Declaring a fact's text alone does not establish
when or where that separate presentation appears. Never replay the learning,
check, reward or source-discovery action to show its old text.

Scene conditions govern presentation; executable preconditions belong to the
action/route or the typed effect's intrinsic checks. Result message conditions
run after the atomic result commits. Presence/discovery messages must follow
the actual source or cache state, and location variants need a valid fallback.

The format has no typed close-dialogue, return-to-dialogue-root or open-document
UI operation. Zero-effect leave/history actions and document references can
preserve their state and copy requirements, but must be reported as needing a
presentation consumer. Do not simulate navigation by changing quest flags or
silently claim the UI exists. A gameplay interpreter, save migration, precise
party-creation restrictions and visual map geometry likewise cannot be supplied
through evidence anchors, reward notes or pending art metadata.

## Source fidelity remains a separate check

Before submitting, inspect each reference's domain/kind and each action's
trigger ownership against this guide. Check that the source's alternatives,
timings, independent quests, terminal results and revisit paths remain explicit.
Respect the run's rules about validator access. Format validity does not prove
source fidelity, complete solvability, presentation or persistence.
