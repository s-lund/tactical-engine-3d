# Shared consumables and portable character stashes

## Root cause

WorldSession copied all party potions into every hero's feature_uses when loading
an arena. Combat deducted only the caster's copy. On exit, _sync_combat_items took
the maximum remaining copy, restoring stock when another hero had not consumed it.

## Ownership and fix

ConsumableStock holds the world inventory by reference and the current character
records. The existing potion resolver spends shared stock first, then exactly one
item from the caster's stash. Unit feature counts are refreshed projections for
enablement and display; they are never merged back into inventory. Spending happens
before healing so a failed personal-stash write cannot heal for free. The action
endpoint serializes competing actions. This does not implement the later roadmap's
session IDs, stale-action revisions, or general settlement-idempotence work.

CharacterRecord.stash contains at most four individual consumables with id, name,
and type. Legacy characters default to an empty stash. Editing a character preserves
it. The world emits stash contents and allowed transfer actions; the HUD only paints
them. Transfers are validated outside combat. Default demo heroes have no saved
character stash; saved characters retain theirs in adventures and combat sandbox.
Scrolls can be carried and transferred; no new scroll-casting rules are implemented.

Personal spending writes the character immediately. Transfers commit the character
and adventure checkpoint using a recoverable JSON journal, then materialize both
files. Reads/startup roll forward a committed but interrupted transfer. In-process
store operations are serialized; cross-process writers remain unsupported.

SaveRecord.stash_transfers records cumulative net exports separately from the world
checkpoint's transfer totals. Loading an older checkpoint reconciles the difference,
while loading personal stashes only from current character records. If the checkpoint
predates the exported loot, an internal negative balance offsets that loot when
reacquired; negative quantities are neither usable nor displayed. Personal imports
retain their names/types when transferred into a different adventure. This policy
does not change ordinary shared-inventory rollback when loading an adventure checkpoint.

## Verification (2026-09-06)

- Full backend suite: **312 passed**. Twelve new API tests cover competing heroes,
  shared-first/personal fallback, four individual items including a scroll, invalid
  transfers and casts, immediate persistence during playback, older checkpoints,
  cross-group movement, character edits, sandbox use, interrupted-write recovery,
  and encounter completion through attack/playback settlement followed by load.
- Full-suite first run: the existing `test_sneak_preview_demo_has_mixed_flags` failed
  once (only the true sneak target appeared). It passed on targeted rerun and the
  final full run. No sneak-demo behavior was changed in this work.
- `npx eslint components/WorldHUD.tsx lib/types.ts`: passes.
- `npx tsc --noEmit --incremental false`: blocked by the existing
  CharacterCreator.tsx:461 optional expertise_count comparison, tracked separately.
- Official Playwright MCP, isolated Next 3001 / backend 8001, disposable
  `tmp/consumables-qa/data`. Player services and saves were not reset. A copied
  frontend used NEXT_PUBLIC_API_BASE for the isolated API.
- Actual UI actions: load seeded save, open Personal stashes, move three potions
  into a stash containing one scroll, verify 4/4 disables taking, return one potion,
  travel to combat, verify transfer controls disappear. Read-only API checks matched
  saved character contents and party inventory. This is inventory UI evidence, not
  a complete adventure or combat acceptance journey.
- Screenshots inspected at 1400×900 and 1024×768, under
  `tmp/visual-checks/stashes-{explore,combat,small}.png`. The panel scrolls to expose
  both characters; no horizontal overflow at the smaller size. The isolated Next
  server used fallback fonts because Google font downloads were blocked. Browser
  console had no errors and the existing THREE.Clock deprecation warning. Both QA
  processes were stopped after verification.

The existing potion's healing/action rules are unchanged (Equipment → Potion of
Healing, rules/SRD_CC_v5.2.pdf; existing mechanical tests remain in test_l2_features).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
