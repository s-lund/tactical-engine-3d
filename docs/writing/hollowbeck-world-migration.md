# Hollowbeck world, quest, and item text migration: context and review

Date: 20 December 2026. Scope: 51 non-actor inline presentation fields in
`engine-backend/adventure/fixtures/hollowbeck.yaml`, migrated into
`content/text/hollowbeck.yaml` alongside the 9 existing W4 reaction assets
(`docs/writing/w4-reactions-review.md`). All 62 `$.actors[...]` fields remain
untouched in `content/text/legacy-inline.json` for the subsequent actor/dialogue
migration (TKT-31).

Source: `story/fixture-hollowbeck.md`, existing authored runtime fixture
`engine-backend/adventure/fixtures/hollowbeck.yaml` (baseline `HEAD`), and
`docs/writing/w4-reactions-review.md`.

## Brief and migration constraints

This migration is a faithful extraction to reviewed text assets, not a creative
rewrite. Every migrated string preserves exact baseline wording, entity names,
numbers (eleven missing in five weeks, nine opened graves, eleven stone shelves
with eight empty, forty feet of standing water, four chained villagers, eleven
nights ago), clue discovery timing, branching outcomes, and save/log
compatibility.

- Adventure & sites: preserve `The Hollowbeck Digging`, `Hollowbeck`,
  `Hollowbeck Cemetery`, and `The Old Ridgewater Mine` (locked behind
  `gate.mine_located`).
- Quest & objectives: preserve `The missing`, the eleven-in-five-weeks hook,
  and all three required objective summaries (`obj.investigate`, `obj.rescue`,
  `obj.stop_dig`) without altering satisfaction flags or partial rescue credit.
- Clues: preserve all four clue texts (`clue.tailings`, `clue.journal`,
  `clue.name`, `clue.gorney_sighting`) and their exact discovery sources,
  prerequisites, and `gate.mine_located` aggregation behavior.
- Locations: preserve all 15 location names and `description_seed` narrations
  across the village (`loc.tavern`, `loc.chapel`, `loc.smithy`, `loc.street`),
  cemetery (`loc.grounds`, `loc.desecrated_row`, `loc.shed`, `loc.crypt`), and
  mine (`loc.m1` through `loc.m7`), maintaining revisit coherence.
- Items & document: preserve all 7 named items (`item.crypt_key`,
  `item.crowbar`, `item.lantern`, `item.burial_ledger`, `item.pen_key`,
  `item.holy_symbol`, `item.sphere`) and the full `Burial Ledger` document text
  (`hb.item.burial_ledger.document`), which grants `know.merle_fenn` when read.

## Review execution

Role disclosure: the current agent (`gemini-4-neon`, session
`swarm-hollowbeck-dev-01`) performed the extraction and the continuity/prose
review pass directly. No separate writer model was dispatched. Existing speaker
profiles (`narrator`, `actor.bettan`, `actor.ilve`, `actor.hallam`) and all 9
previously approved W4 reaction assets were left untouched.

## Prose and continuity review

| Group | Asset IDs | Continuity & prose check |
| --- | --- | --- |
| Adventure & sites | `hb.adventure.title`, `hb.site.village.name`, `hb.site.cemetery.name`, `hb.site.mine.name` (4) | Exact baseline names retained; `site.mine` remains gated by `gate.mine_located`. |
| Quest & objectives | `hb.quest.missing.title`, `hb.quest.missing.hook`, `hb.quest.missing.obj.*` (5) | Exact wording retained; eleven-people / five-week figures and all three objective summaries match Bettan's offer and rescue tracking. |
| Clues | `hb.clue.tailings`, `hb.clue.journal`, `hb.clue.name`, `hb.clue.gorney_sighting` (4) | Exact wording retained; `clue.journal` does not prematurely name Corrin Vale; `clue.name` stays gated on `clue.tailings` or `clue.journal`; `clue.gorney_sighting` preserves Merle Fenn and eleven nights ago. |
| Locations | `hb.location.*.name` (15), `hb.location.*.description` (15) | Spare, restrained present-tense prose; revisit-safe physical details across village, cemetery, and mine chambers (`loc.m1`–`loc.m7`). |
| Items & document | `hb.item.*.name` (7), `hb.item.burial_ledger.document` (1) | All seven item names unchanged; `Burial Ledger` preserves Merle Fenn's spring burial, two distinct hands, and `know.merle_fenn` discovery coherence. |

Editorial status: approved after verifying exact baseline parity, slot kinds,
and continuity across all 51 migrated assets. Digests in
`content/text/hollowbeck.yaml` are bound via
`uv run --project engine-backend --locked python scripts/text_assets.py --inspect hollowbeck`.
