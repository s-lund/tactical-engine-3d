# Drowned Mill full text migration: context and review

Date: 20 December 2026. Scope: remaining 35 inline presentation fields in
`engine-backend/adventure/fixtures/drowned_mill.yaml`, migrated into
`content/text/drowned_mill.yaml` alongside the 6 pilot assets (`docs/writing/mill-pilot.md`)
and 6 W4 reaction assets (`docs/writing/w4-reactions-review.md`).

Source: `story/fixture-drowned-mill.md`, existing authored runtime fixture
`engine-backend/adventure/fixtures/drowned_mill.yaml` (baseline `HEAD`), and
`docs/writing/mill-pilot.md`.

## Brief and migration constraints

This migration is a faithful extraction to reviewed text assets, not a creative
rewrite. Every migrated string preserves exact baseline wording, entity names,
numbers (five weeks, forty + forty = eighty silver, eleven barge crossings),
clue timing, branching outcomes, and save/log compatibility.

- Adventure & quest: keep the reeve's 40+40 silver commission, five-week
  silence, and three required objective summaries intact.
- Locations: preserve concrete physical descriptions for the Mill Loft, Grain
  Store, Sluice Gate, Miller's Room, Flooded Undercroft, and The Wheel Pit,
  including acoustic cues and revisit coherence.
- Actors & knowledge: preserve `Wren Halloway`, `The Miller`, and Wren's three
  separately displayed knowledge entries (`know.raiders`, `know.kessel`,
  `know.sluice`) without altering grant timing or flags.
- Items & document: preserve all six item names and the full `River-Pilot's Ledger`
  text, including all eleven landing names in exact order (`Reed Steps` through
  `Home Mooring`) so `res.ledger` remains coherent.
- Completion vignettes: preserve all three Wren outcome branches
  (`flag.promised_wren`, `flag.wren_fed` without promise, and unhelped) plus the
  unconditional reeve commission settlement.

## Review execution

Role disclosure: the current agent (`gemini-4-neon`, session `swarm-mill-text-dev-01`)
performed the extraction and the continuity/prose review pass directly. No
separate writer model was dispatched. Existing speaker profiles (`actor.wren`,
`narrator`) and all 12 previously approved assets were left untouched.

## Prose and continuity review

| Group | Asset IDs | Continuity & prose check |
| --- | --- | --- |
| Adventure & quest | `mill.adventure.title`, `mill.quest.restore_mill.title`, `mill.quest.restore_mill.hook`, `mill.quest.restore_mill.obj.*` (3) | Exact wording retained; five-week timeline and 40+40 silver payout match `mill.ending.reeve_commission`. |
| Locations | `mill.location.*.name` (7), `mill.location.*.description` (6) | Plain, restrained present-tense prose; loft stays deliberately bare; sluice chain, creaking boards, echoing vault, and Kessel's tally remain consistent with gameplay. |
| Actors & knowledge | `mill.actor.wren.name`, `mill.actor.dead_miller.name`, `mill.wren.knowledge.*` (3) | Knowledge messages stay concise and separate from Wren's dialogue nodes; no early leaks; `flag.knows_kessel` and `flag.knows_sluice_trick` semantics preserved. |
| Items & document | `mill.item.*.name` (6), `mill.item.ledger.document` | All six item names unchanged; ledger preserves stolen flour/fittings, `"all ashore"`, unpaid shares, and all eleven landing names in exact order. |
| Remaining endings | `mill.ending.wren_promised`, `mill.ending.wren_fed`, `mill.ending.wren_unhelped`, `mill.ending.reeve_commission` | Flag-selected Wren branches remain mutually consistent without healing her ankle; final vignette matches eighty-silver reward and five-week loss. |

Editorial status: approved after verifying exact baseline parity, slot kinds,
and continuity across all 35 migrated assets. Digests in
`content/text/drowned_mill.yaml` are bound via
`uv run --project engine-backend --locked python scripts/text_assets.py --inspect drowned_mill`.
