# BM17 — undercastle revision 3 and the district upgrade migration

Status: complete locally, 29 September 2026. Author and reviewer: Claude
(Opus 5.5), primary agent, with a separate same-agent review pass; no
independent reviewer or model is claimed. The exact-commit hosted Verify result
is reported in the publication handoff.

## Decisions (grill, answered by the user on 29 September 2026)

BM16 had already fixed the statue response (study-side search, deface and wedge,
unchanged SRD numbers and reset, a recorded erratum rather than a new import
trial, migration at a quiet checkpoint). BM17 asked four follow-up questions.
The user chose the recommended option each time:

1. **Frozen files.** The own-location trap rule lives in the v2 validator (v2 and v3
   freezes) and the runtime (v3 freeze); the migration touches v3-frozen campaign
   files. Answer: a small **candidate contract v4** with its own module, validator,
   schema and freeze, plus a **recorded BM17 release** of the v3 freeze naming the
   exact runtime files. The v1–v3 validators stay byte-identical.
2. **When to upgrade.** On Resume, Load game and backend restart, only at a quiet
   exploration checkpoint, like the BM11 join. Combat, defeat and interrupted
   records stay on @2 and upgrade at the next quiet resume.
3. **Notice.** A one-time interface line after the upgrade.
4. **Text.** Three new study-side labels; the result messages are reused.

## What shipped

| Area | Delivery |
| --- | --- |
| Package | `blackmarsh_undercastle@3` = run-01 plus the [recorded erratum](undercastle-r3/ERRATUM.md): `access: route_ends` on `trap.bmu.statue`, three mirror actions and three mirror scenes in the study, and a text supplement. The [patch](undercastle-r3/run-01-to-r3.patch) is the complete difference, and Verify checks it ([checker](../../../scripts/check_undercastle_erratum.py)). run-01 and its BM13 evidence are byte-identical. |
| Contract v4 | [Format](../../adventure-candidates-v4.md): route-end trap access; `mirror_of` actions/scenes that must repeat an own-location trap action exactly except ID, evidence, location and label; reviewed text supplements. Validation = the complete unchanged v3 validation of the projection without mirrors, plus exact-mirror checks. |
| Text | [Supplement](../../../content/text/supplements/blackmarsh_undercastle-r3.yaml) extending the frozen catalog (additions only, reviewed as members of `blackmarsh_undercastle`). [Brief and review](../../writing/blackmarsh-undercastle-r3.md). |
| Runtime | `district_devices.trap_accessible`: own location, or either route end for a v4 `route_ends` trap. v2/v3 traps keep the own-location rule. |
| Migration | `upgrade-district-v1:<id>@<from>-><to>` in `adventure/campaign.py:upgrade_districts`. It runs only at a quiet exploration checkpoint (`UpgradeDeferred` otherwise). Every stored package-owned entity must exist in the successor under the same ID and keeps its state; successor-only entities start from their initial entries. It validates the whole candidate record against the composed successor and commits once by compare-and-swap. `CampaignStore.migrate` allows a pin to change only to a later version of the same package, in the commit that appends its own marker. |
| Registration | `registered_districts()` = @3 (new expeditions, joins). `district_upgrades()` = (@2 → @3). `readable_districts()` adds the retired @2, so deferred records and BM15 manual saves can resume or replay before upgrading. `pinned_districts` matches exact pins because both versions share an ID. `join_districts` resolves existing pins against readable packages but joins only registered ones. |
| Player layer | Resume, Load game and restart run the upgrade, then the join. The upgrade commit shows: "This expedition now uses the corrected undercastle. Your progress is unchanged." Only a party that has found the trap or been caught by it also reads: "The statue passage can now also be searched and disarmed from the study." BM14 art applies to both exact pins. |
| Freezes | [v4 contract](candidate-contract-v4-freeze.json), [package @3](undercastle-r3-freeze.json) (including the shared player bindings that both fingerprints cover), and the [BM17 release](candidate-contract-v3-bm17-release.json) of the v3 freeze. The release supersedes BM15's and must include every path BM15 released ([checker](../../../scripts/check_freeze_release.py)). Verify applies the latest release that names each exact freeze. |

## Evidence

**Genuine BM15-engine saves.** The BM15 QA data directory had been cleaned up.
[`record_bm15_saves.py`](../../../engine-backend/tests/fixtures/record_bm15_saves.py)
therefore drove the unchanged engine (`5be6bd2`, engine files identical to
`4bcc54f`) through the public REST API and kept the stored rows exactly
([fixtures](../../../engine-backend/tests/fixtures/bm15_saves.json)). The only
synthetic step, labelled there, seeds the ossuary outcome. The recorded saves:
glyph found in the gallery, statue armed; the BM15 dead end (unsearched crossing,
stranded in the study, Ember the torch-bearer at 0 HP); plate wedged; the pens
fight interrupted; and manual saves of the stranded, wedged and pens-fight states.

**Backend** ([tests](../../../engine-backend/tests/test_bm17_upgrade.py), 34):

- @3 is exactly run-01 plus the patch; the @2 fingerprint still equals every BM15 pin.
- Contract v4 refuses mirrors that differ in duration, stand at the trap, mirror
  a non-trap action, target a local-only trap or a container trap, appear in no
  mirror scene or in an own scene, carry unknown labels, or omit `mirror_of`. The
  last case still fails the frozen v3 "must be local" rule.
- Supplements cannot replace base text, even with a correct digest, and stale
  reviews fail.
- Stranded party: upgrade keeps the trap record byte-for-byte (revision +1 only).
  The dark study offers nothing until a conscious hero lights a pack light.
  Study-side search then wedge; the return crossing does not fire and HP is
  unchanged. Glyph found from the study, defaced from the study, safe return,
  and the gallery then offers no disarm. Glyph found in the gallery and defaced
  there: the study offers only the search. A wedged statue stays disarmed. A
  plate found from the study still requires the crossing confirmation.
- Interrupted combat defers, recovers at @2, then upgrades. Other packages and
  already-upgraded records are untouched.
- Refused (missing stored ID, no later version), stale-writer, storage-fault and
  corrupt-row upgrades leave the stored row byte-identical. The store refuses pin
  changes without their own marker, with the wrong target version, or on the primary.
- A true subprocess restart reproduces the upgraded record and continues it; the
  pre-restart owner is stale.
- API: Resume upgrades and shows the notice once. Load game upgrades a BM15
  manual save as a new branch and leaves the save unchanged. The combat manual
  save stays engine-bound and preserved. New expeditions pin @3 without migrations.
- The BM15 registration test now asserts the retired run-01 is unchanged and
  @3 is registered.

**Normal UI** (Playwright MCP, disposable `qa.py --serve --seed-data` services on
3047/8047 with a copy of the recorded saves; ordinary clicks and selects only;
screenshots `tmp/visual-checks/bm17-*.png`, read after capture):

- Load game → "BM15 stranded in the study": new branch, @3 with one upgrade
  marker, notice with the statue sentence. The study was dark because Ember was
  down. Ada unpacked her Dungeoneer's Pack, equipped a torch and lit it. Then
  "Search the passage to the gallery (1 minute)" found glyph and plate in one
  search, the Gallery exit showed its warning ellipsis, and "Wedge the passage
  plate with an iron spike (1 minute)" disarmed the statue. Crossing to the
  gallery: no flame, HP 5/0/3/3 unchanged, and no disarm choices in the gallery.
  The labels wrap cleanly at 1366×768.
- Resume of the glyph-found autosave: upgraded, notice, "Deface the glyph" in the
  gallery; after defacing, the crossing was safe and the study offered only the
  passage search.
- Load of "BM15 pens fight": "This combat or pending-decision save needs the
  engine version that created it. The original save was preserved."
- The interrupted pens record: Restore precombat checkpoint kept @2. The next
  Resume upgraded it with the short notice only, because that party never met the
  trap. The notice layout was checked at 1920×1080.

## Findings and retained limits

- **A stranded party can also be dark.** In the recorded dead end, the torch-bearer
  dropped on the crossing, so the study showed no actions until another hero lit
  a light. The engine behaves correctly (light needs a conscious bearer); the
  study-side response needs light, as the gallery's does.
- **An unsearched crossing kills a level-1 party.** In the glyph-found fixture the
  crossing reduced all four level-1 heroes to 0 HP (mode `defeated`). The
  undercastle is tuned for level 2 and warns novices; BM17 changes no numbers.
- The saved "just now" line (for example the flame line) still shows after a
  load, beside the notice. It is the save's own last message, carried unchanged.
- Upgrades do not happen mid-session; a live @2 session upgrades at its next
  Resume, Load or restart, as decided. A refused upgrade blocks Resume with the
  save preserved, as a refused join does.
- Combat and pending-decision manual saves stay engine-version-bound (unchanged).
- The v4 freeze covers only the v4 contract files. The runtime consumers are
  covered by the BM17 release of the v3 freeze.

## Verification

Local root Verify (`uv run --project engine-backend --locked --group qa python
scripts/verify.py`, log `tmp/bm17-verify.log`) passed: **1,687 backend tests,
3 skipped** (34 new), 864/864 image decodes, the v4 schema and erratum checks,
every authoring freeze (v3 with its BM17 release, v4, @3, all earlier ones
unchanged), import procedure freezes, text/asset/source checks, agent adapters,
TypeScript, zero-warning lint and frontend assertions. The eight legacy browser
regressions (`--browser`) were not run locally; hosted Verify runs them. The
normal-UI evidence above is separate. The exact-commit hosted result is reported
in the publication handoff.

Rules: SRD 5.2 Gameplay Toolbox → Traps → Fire-Casting Statue,
`rules/SRD_CC_v5.2.pdf`; the per-crossing reset is the contract-v2 adaptation.
Source credit: Blackmarsh text and cartography by Robert S. Conley (CC BY 4.0);
see [SOURCE_REVIEW.md](SOURCE_REVIEW.md). Rules attribution: [NOTICE](../../../NOTICE).

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
