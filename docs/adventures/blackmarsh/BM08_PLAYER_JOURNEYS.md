# BM08 — playable opening and journey acceptance

Status: bounded opening playable and locally accepted, 26 September 2026.
BM07 is published as
`d7e317eb17b7dcf677c2f3ac65d5f08c640bf313`; its
[Verify run passed](https://github.com/s-lund/tactical-engine/actions/runs/36251369247).
That result certifies BM07, not BM08. Initial BM08 publication is
`51c864e3739f6884517ca738afe2164c156d55d1`. Its
[Verify run](https://github.com/s-lund/tactical-engine/actions/runs/36257717686)
passed main verification and class-HUD checks, but failed W7 departure because
the menu exposed a stale party revision during refresh. The follow-up disables
actions while refreshing and adds a deterministic held-response W7 regression.
The successful exact-commit publication result is reported separately after rerun.
The follow-up also prevents Credits clicks before client setup, and increases
the full CI job allowance from 20 to 30 minutes: the previous successful run
already took almost 20 minutes. Test coverage and failure assertions are unchanged
apart from the added timing regressions.
Follow-up local evidence: root Verify passed again (`tmp/bm08-ci-fix-verify.log`,
1,475 passed / 3 skipped); all 16 cache/combat W7 cases passed
(`tmp/bm08-ci-w7-all-final.log`), including delayed party refresh. The added
held-script Credits case passed separately (`tmp/bm08-ci-w7-hydration.log`).
Final TypeScript/lint passed after the Credits guard. Official Playwright MCP
screenshots of pending/refreshed party controls and pre/post-hydration Credits
were personally inspected (`tmp/visual-checks/bm08-menu-*.png`,
`bm08-credits-*.png`).

## Playing the opening

At `http://localhost:3000`, choose **Start a new game → The Lanis survey**, then
select/create 1–4 heroes and name the party. The reviewed entry build is the
level-one Ada/Ember/Dawn/Shade quartet in [focused-party-builds.json](../../focused-party-builds.json).
An existing supported party can depart through **Saved parties**. This explicitly
creates a separate expedition copy; the original library party is unchanged.
Use **Load game → Blackmarsh expeditions → Resume expedition** for an existing
campaign. Exploration progress autosaves. Interrupted combat requires the labelled
precombat restoration, which discards that fight's progress.

The local backend was refreshed and its normal scenario catalog now advertises
`blackmarsh_opening`. `/dev/blackmarsh` remains a presentation preview, not this
normal player journey.

## Implementation and separation of work

The primary agent owns the scenario picker, campaign controls, shared tactical
presentation, browser acceptance and both plans. A backend agent owns campaign
REST/session integration, filtered projections, safe saved-party conversion and
API tests. A separate backend agent owns transactional advancement and spell
choices. Only the primary agent edits the frontend or operates the browser.
Agents use the available inherited model; no separate Luna run is claimed.

1. Expose a separate campaign owner and typed REST intents. Preserve HTTP and
   campaign revisions, duplicate protection, playback identity and atomic saves.
2. Register Blackmarsh in the normal picker. An explicitly new expedition copies
   a named saved party, preserving supported resources; Load game resumes the
   existing expedition. Reject unsupported migration without changing the source.
3. Render reviewed scenes/maps and backend-selected actions, quests, documents,
   checks, light, carrying, equipment, rest and progression. Reuse the ordinary
   tactical deployment, action and playback controls.
4. Add saved-expedition listing, explicit defeat/interrupted-combat recovery and
   restart handling. Never expose raw campaign snapshots or hidden discoveries.
5. Exercise the intended quartet through ordinary controls, record earned routes
   and restart evidence, run affected legacy checks and root verification.

The frozen opening/candidate/bindings and reviewed prose remain the source of
gameplay. This is the opening district of a campaign that continues beyond level
four. Broad roadmap items do not close merely because this district uses them.

## Recorded acceptance

The primary operated official Playwright MCP against disposable services on
3038/8038, with ordinary creator, picker, dialogue, equipment, deployment,
combat, progression and load controls. Read-only responses substantiate the
ledger. No state injections, enemy removal, victory/XP/resource grants or forced
clicks established these journeys. The [tracked evidence ledger](BM08_EVIDENCE.json)
retains campaign IDs, checkpoints, resource values and comparison results.

| Journey | Observed result |
| --- | --- |
| Fresh normal-created quartet, peaceful full route | Temple commission and separate supplies accepted; inn note read; Tavin agreement; all three observations. Ember's actual check failed; ten-minute manual clearance remained available. |
| Owned light and cargo | Dark store disclosed neither inspect action nor its contents. Ember unpacked her pack, equipped/lit her own torch, inspected the room, collected the repair bundle and the rolled Studded Leather cache. |
| Real restart while lit | At revision 33, stop/restart the actual QA backend and resume through Load game. Exact equality for IDs/revision/view/party/sources/cache/rest/equipment/advancement; Ember retained 589 fuel rounds. |
| Independent settlement, advancement, revisit | Survey paid 40 gp, then supplies 8 gp: initial 47 → 87 → 95 gp, 350 XP each. All four selected earned L2 through normal panels, including spell/Metamagic choices. Short Rest and revisit retained completion, collected cache and money without another reward. |
| Separate fresh quartet, combat and partial report | Attack confirmation cancellation left state unchanged; confirmation entered ordinary deployment. Four camera yaws inspected. Victory after five player turns spent one Ember slot/Innate Sorcery use and one Dawn slot. Two dead scavengers yielded exactly two Leather Armors and two Shortswords; one sword collected. |
| Real restart after combat | Exact party, conditions, equipment, salvage, clock, quests and advancement across restart. Exterior-only report paid 15 gp: 47 → 62, 125 XP each. Temple Long Rest restored spent slots/uses; Dawn confirmed preparation choices. |
| Early withdrawal and abandonment | Third fresh quartet returned without inspecting/resolving the approach, closed the survey without payment, retained 47 gp and zero XP. |
| Interrupted encounter | A real backend restart during deployment exposed an explicit restore control. Whole precombat party and clock matched; revision advanced to 16. |
| Terminal defeat | Separate **solo Dawn** case: eight passive End Turn actions led to death/defeated mode. Explicit recovery advanced revision 29 → 30 and exactly restored the precombat party and clock. This is not a quartet defeat claim. |
| Initial refusal | Separate solo Dawn expedition declined at the temple: terminal refused status, 7 gp unchanged, zero XP. |
| Useful cache and equipment | After the earned full route, transferred the collected Studded Leather from Ada to Shade, equipped it (AC 14 → 15), assigned the carried Longbow to set 2 and switched. Load game preserved the entire equipment/AC/currency/XP comparison at revision 60. |
| Affected legacy integration | Normal picker → fresh quartet → Mill dialogue/food → first combat victory → save/load at Grain Store, retaining spent caster resources. Separate Hollowbeck entry → Bettan dialogue/acceptance → street/discovery → save/load. Switching to legacy cleared the active campaign owner; previously saved Blackmarsh expeditions remained resumable. |

Legacy checks cover changed integration paths, not a repetition of every accepted
F5 ending or both full adventure orders. The original library party and new
expedition remain separate owners. API tests additionally cover rejection of
unsupported legacy shared stock/fractional gold without losing the source party.

## Verification and visual review

Root `scripts/verify.py` passed via uv: **1,475 backend tests, 3 skipped**;
reviewed text, schemas, source/procedure freezes, catalogs/inventories,
asset synchronization and **842/842 decodes**; fresh route types, strict
TypeScript, zero-warning lint and all frontend assertions. Local log:
`tmp/bm08-verify-final.log`. BM08 adds 22 API tests and 13 progression tests.
Delayed-null and retired-server response assertions protect frontend campaign
state. Invalid/stale/duplicate requests, rollback and light/resource ownership
are deterministic feature tests, separate from the normal journeys above.
Final TypeScript and changed-file lint were rerun after the small Load game and
combat-log presentation fixes and passed.

The primary personally inspected these PNGs in `tmp/visual-checks/`:

- `bm08-picker.png`, `bm08-harbor.png`, `bm08-store.png` — normal registration,
  party controls and scene/map rendering. Scene controls were moved above the map
  after the first image showed them unnecessarily far below the fold.
- `bm08-deployment.png`, `bm08-yaw1.png`, `bm08-yaw2.png`, `bm08-yaw3.png` —
  quartet/scavenger sprites and deployment at all four rotations.
- `bm08-recovery.png`, `bm08-load-final.png`, `bm08-defeat.png` — clear recovery
  consequences and named saved expeditions. Removed the misleading empty legacy
  save message beneath a populated expedition list.
- `bm08-combat-log.png` — campaign combat uses the ordinary log despite having
  no legacy WorldView; the stable-survivor state is visible and accurately labelled.
- `bm08-narrow.png` — 390×844 layout, accessible travel/map controls and no
  horizontal overflow (body/main width both 390); travel also clicked successfully.
- `bm08-mill.png`, `bm08-hollowbeck.png` — existing art, portraits, maps and
  discovery still render through their legacy consumers.

PNGs, full response captures (`tmp/bm08-browser-evidence.json`, 239 responses,
and `tmp/bm08-legacy-evidence.json`) and the retained save backup
`tmp/bm08-accepted-data/` are local ignored evidence, not committed fixtures.
The tracked ledger retains the key observations. Disposable QA services were
stopped after acceptance; the normal development servers remain available.

## Limits and next work

The quartet's observed fight was easy: all four retained full HP while casters
spent resources. Peaceful access also works without that expenditure. One victory
does not establish statistical balance, arbitrary builds or every party size.
Forty-eight gp is substantial beside the inn fee, and the temple offers free rest;
there is no shop or wider economy in this opening. No reward/enemy tuning was
silently added to the frozen contract. Full success earns L2; higher progression
and the later campaign are still planned, including levels beyond four.

The passive quartet test left Shade Stable at zero HP rather than reaching
terminal defeat. Existing combat waits for natural recovery, potentially requiring
hundreds of End Turn actions. Solo Ember/Shade/Ada probes likewise stabilized;
they are observations, not successful defeat tests. This is the already deferred
[F5 recovery UX limit](../../f5-journeys.md), not a newly changed death rule.
There is no new in-combat abandon or recovery fast-forward action.

Saved-party entry deliberately rejects silver/copper balances and legacy shared
inventory/wand ownership which this gp-only package cannot represent. It does
not discard them. General party migration, live-combat disk resume and later
package compatibility remain outside this district acceptance.

**Next: BM09.** Reconcile the source→candidate→runtime→player delivery workflow,
carry these limits into explicit dependencies, and choose/decompose the next
district. Useful workflow findings are recorded in the
[integration learning](../../../learnings/2026-09-26-blackmarsh-player-integration.md).
Backend route tests alone missed player projection, stale response, action
placement and combat-log issues; future packages need the same UI/restart gate.

## Writing brief and review

New interface wording explains actions, ownership and recovery in plain terms.
It must not add clues, rewards, dialogue or mechanical promises. Reuse the 83
frozen approved opening text assets. UI labels outside the text catalog consumer
received a dedicated writing pass followed by a separate continuity/editorial
pass by the primary Codex agent (same agent; no independent stronger writer is
claimed). Reviewed `CampaignHUD`, `CampaignSaves`, Saved parties/Load game,
scenario summary and campaign API messages against the frozen ownership/recovery
contracts. Checks covered source return to its original pickup, separate new
expedition ownership, rest waiting, explicit combat-progress loss, actual actor
names, and narrow wrapping. Backend implementation received separate inherited
agent review. No new clues, rewards or dialogue were added; no catalog fingerprints
or legacy-inline exemptions changed. UI/Python labels remain outside catalog
consumers; no localization or audio is claimed.

Required SRD attribution remains in [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
