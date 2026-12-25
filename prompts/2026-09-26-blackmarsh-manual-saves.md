# Blackmarsh named manual saves

## Request and accepted choices

Add Save game to Blackmarsh's Menu. The player chose separate checkpoints that
survive later autosaves, names entered by the player, and mid-combat saving.
Loading opens an independent expedition branch; the manual save remains immutable.
Repeated names create distinct timestamped saves rather than overwriting one.

## Implementation and limits

Menu → Save game accepts a name; Load game → Blackmarsh manual saves lists the
name, party, location, exploration/combat state and timestamp. Menu is also
available inside campaign combat decisions and during formation placement.
Pending choices are preserved without deciding them. Animations can be saved by
the API; the ordinary HUD still waits for active playback before opening Menu.

`campaign_manual_saves.sqlite3` under the configured engine data directory stores
typed, immutable records independently of the campaign autosave database. Each
record has an exploration/defeat baseline, the current encounter or pending-check
intent history, RNG, recorded non-mechanical identities and a verification digest.
Replay uses a memory-only store and validates the result before writing a new
campaign/party owner. It does not deserialize Python code or closures. It rebuilds
those through the deterministic engine. Restoring renews the playback epoch so
old animation acknowledgments cannot settle the new arena.

Combat and pending-decision saves pin the engine source fingerprint; changes
require explicit future migration or the original engine version. Compatible
exploration snapshots do not require replay. Existing package compatibility
checks still apply to every save. Autosaves retain BM06 precombat recovery;
this change does not make every combat action an automatic disk save. No generic
campaign migration, overwrite/delete UI, or Mill/Hollowbeck save changes are added.

## Writing and continuity review

Writer: Codex primary agent. Reviewer: the same agent, in a separate editorial
and continuity pass; no independent writer was dispatched. Followed the
text-authoring skill and writing guide. Brief: identify a named durable checkpoint,
explain autosave independence and branch-on-load, show success only after the
backend commit, and preserve pending decisions. Labels: Save game, Save name,
Save, Saving…, Blackmarsh manual saves, Load [name], Menu. The form, success text,
load explanation and compatibility errors were checked against implemented behavior.
These frontend/dynamic messages remain outside the current catalog consumer;
no frozen adventure prose, legacy allowances or gameplay mechanics changed.

## Verification

Seven focused regressions cover immutable exploration saves, independent branches,
combat reconstruction in a fresh Python process with a different hash seed, equal
next-action results, repeat saving after loading, deployment/Alert choices/queued
movement, pending exploration choices, name validation, stale revisions, damaged
replay and incompatible engine versions. Existing campaign API tests also passed.

Playwright MCP used disposable services at 3038/8038 with freshly created fixture
characters through the normal APIs. Through actual controls: resume at harbor;
Menu → Save game; save "Harbor before departure"; travel to temple (autosave);
load the manual save and return to harbor in a new branch. Accept the commission,
travel to the landing, attack through confirmation and confirm formation. Save
and load the pending Alert choice from the dialog Menu, then resolve it and the
next Alert normally. Save the resulting combat turn. Inspected Save/Load at
1400×900, the restored combat dialog and Save at 390×844 (no horizontal overflow).
Restored a normal combat turn at 1920×1080 and advanced to the next hero. After
the read-only digest correction, created a fresh API-driven combat fixture,
saved it, actually stopped/restarted the isolated backend, and loaded it through
the ordinary browser Load game control. Combat, party resources and campaign view
matched the pre-restart snapshot except the deliberately new branch/transport
identities (`tmp/manual-save-restart-evidence.json`). Inspected its restored PNG.
Screenshots: `tmp/visual-checks/blackmarsh-{save,load,combat-restored,save-narrow}.png`.
The live player's expedition was not used for these mutations.

Initial root Verify passed: 1,480 backend tests, 3 skips, plus all source/text,
asset, TypeScript/lint and frontend checks. The expanded run found the read-side
discovery bug recorded in `learnings/2026-09-26-manual-combat-save-replay.md`;
all seven focused save tests passed after its correction. The final full run is
recorded in `tmp/manual-save-verify-accepted.log`: **1,482 backend tests passed,
3 skipped**, plus all source/text, asset, TypeScript/lint and frontend assertions.
No push or hosted CI was claimed at writing; BM09 later recorded the published
commit `bbde172` and its [passed hosted Verify](https://github.com/s-lund/tactical-engine/actions/runs/36268823670).

Restarted the local backend on 8000 after verifying both live campaign records
were in exploration and backing up its SQLite database. The same configured
`engine-backend/data` directory is in use. Campaign IDs, party details, revisions
and exploration states matched before/after; `/campaign-saves` returned HTTP 200.
The browser must refresh and resume its saved expedition after this server restart.
