# F6 — Focused quartet release evidence

26 September 2026. The supported release boundary is the exact
[F1 quartet](focused-party-readiness.md), with [F2 rewards](f2-adventure-rewards.md),
[F3 spells](f3-class-spell-paths.md), [F4 world limits](f4-adventure-limitations.md)
and the completed [F5 normal-UI routes](f5-journeys.md). This is bounded acceptance
of the two existing adventures, not full class, species or SRD coverage.

## Revision and journey provenance

Gameplay baseline: `122a7515ee4c12cb8ee1af108c29b9596c6d2a3a`.
Its [hosted Verify run](https://github.com/s-lund/tactical-engine/actions/runs/36194599197)
completed successfully. F6 changes release documentation and the F2/W7 QA harnesses; runtime, assets,
build choices and journey evidence remain byte-for-byte the F5 revision.
The first F6 push, `d19da382f13b8e165cf1cff8ccb0c5d9778200d0`, failed
[Verify run 36216383239](https://github.com/s-lund/tactical-engine/actions/runs/36216383239)
in the wand browser check: the projected click raced the canvas/camera resize
after closing the abilities panel. Charges stayed at four and targeting remained
open. The other seven root browser checks passed; later W7/C1 suites were skipped.
The correction waits for stable bounds and matching rendered camera zoom, records
the projection and requires a game/action response. Resource assertions are
unchanged. See [root cause](../learnings/2026-09-26-f6-wand-qa-layout.md).

The next push, `7eb11a0faf6093315f24c855102346db157a9da6`, passed root Verify
(including the wand case), W7 acceptance regressions and C1 class HUD checks in
[run 36217219486](https://github.com/s-lund/tactical-engine/actions/runs/36217219486).
Its W7 journey stage passed all eight cache cases, then timed out waiting for the
first combat target click. W7 used a fixed 250 ms delay before projecting through
the changing camera. F2 and W7 now share a bounded stable-layout/rendered-zoom
check, and both wait for the closed panel to disappear. A browser regression
simulates a camera update delayed 600 ms and rejects a camera that never matches.

The corrected F6 pushed revision needs its own Verify result; the baseline result alone
does not certify this documentation revision. The task handoff records the final
commit and its exact run URL, after inspecting the run's `headSha` and conclusion.

The tracked [route/state ledger](f5-journey-evidence.json) was regenerated from
both original raw exports with `scripts/summarize_f5_evidence.py` and compared
byte-for-byte. Both SHA-256 values were
`a2c94c66eb106fd73ee88462cf042e9559cbff9e692f1606f07c70b3eaf0a33f`.
The ledger retains source hashes, checkpoint identities, resources, comparisons,
actions and rejected requests. F5's route matrix documents both fresh adventure
orders, earned continuations and alternative-ending checkpoint provenance.
Its excluded wrong-draft checkpoint and failed load comparison remain excluded.

Reproduce journeys by creating the four exact drafts through the normal UI and
following F5's route matrix. Use the F5 helpers only for ordinary UI turns and
read-only state capture; they do not award resources or certify completion.
Raw exports and earned saves remain local scratch, not shipped save fixtures.
Random rolls can change tactics. No fresh end-to-end journey is claimed for F6:
the accepted F5 runtime is unchanged. Seeded checks below only supplement it.

## F5 defect disposition and remaining limits

| Finding | Release disposition |
| --- | --- |
| Missing standard-language controls | Fixed in F5; creator exposes Common plus two distinct standard-language choices. Reinspected for F6. |
| Kessel Undertow survives encounter exit | Fixed in F5; victory/wipe regressions preserve independent restraint while clearing encounter effects. |
| Ilve treatment leaves zero-HP unconsciousness | Fixed in F5; source-aware recovery preserves unrelated magical sleep. |
| Dropped weapon coordinate survives its arena | Fixed in F5; stale coordinate cleared, retrieval obligation retained. |
| Vex effect keys collide across targets | Fixed in F5; target identity is included. |
| All-down stable survivors cannot load a checkpoint during combat | Retained known limitation: restart the backend, then Load the last exploration checkpoint. A fast-forward/abandon flow remains deferred as stated in F5; no death-rule change is implied. |

Additional release limits remain explicit:

- Mill awards zero XP. Both observed orders reached subclasses only after
  Hollowbeck settlement. No reward, deadline, rest price or balance change was
  made. F5's day-five and day-three finishes are observations, not statistical
  difficulty guarantees.
- Level four and all offered feature combinations are not normal-journey
  certified. Contract/feature tests cover the declared advancement choices.
  Dawn's fourth cantrip, Thaumaturgy, remains presentation-only with no authored
  story effects. General loot-source overflow permutations are supplemental QA.
- Full Human traits, other species/builds, Magic Initiate, Subtle components,
  additional class features and arbitrary utility-spell story interactions remain
  outside this boundary. All four listed Draconic grants now have consumers;
  Alter Self appearance is descriptive and swimming requires authored terrain.
- Directional Sneak Attack, authored traversal and owned lighting retain their
  stated engine boundaries. General draw/stow, armor timing, heights/falling and
  unconstrained story adjudication are not promised.
- Refresh preserves a live session; disk recovery uses an exploration checkpoint.
  Live combat persistence and campaign ownership are not delivered.

Readiness disclosures were reviewed against `SpellPicker`, backend spell-access
metadata and the F1/F3/F4 contracts: unavailable/context-limited choices remain
distinct from supported casts. The detailed F1 species and presentation limits
remain authoritative where generic creator labels are less specific. An enabled
catalog row is not a promise of every story effect.

## Reproduction and validation

Run from the repository root with installed locked dependencies:

```powershell
.\engine-backend\.venv\Scripts\python.exe scripts/verify.py --browser
.\engine-backend\.venv\Scripts\python.exe scripts/summarize_f5_evidence.py tmp/visual-checks/f5-expanded-evidence.json tmp/visual-checks/f5-final-evidence.json --output tmp/f6-regenerated-journeys.json
Get-FileHash docs/f5-journey-evidence.json,tmp/f6-regenerated-journeys.json -Algorithm SHA256
```

The first verification attempt could not launch the installed Python through the
filesystem sandbox; no tests ran in that attempt. Verification was restarted
with access to the installed runtime and **passed**: 1,140 backend tests, three
platform skips, 818 image decodes, repository/asset/inventory/skill checks, fresh
frontend types, zero-warning lint, frontend assertions and all eight isolated
browser checks. Every browser report had zero console errors. Log:
`tmp/f6-verify.log`. This initial local pass preceded the hosted layout-race
failure above. After the correction, root `scripts/verify.py` passed again with
1,140 tests and three skips, and `scripts/qa.py --case f2-rewards` passed with
zero console errors. Its screenshot was reopened: two charges remained, Shade's
Bonus Action was spent and Action remained ready. The calculated and rendered
zoom both read 22.83 after layout settled. Logs: `tmp/f6-final-verify.log` and
`tmp/f6-wand-recheck.log`. The tracked [validation ledger](f6-validation.json) retains
commands, seeds, viewports, steps and hashes of reports, screenshots and the log.
Documentation links and `git diff --check` also passed.

After sharing the layout check with W7, root verification passed again (1,140
backend tests, three skips; frontend and repository checks), and all four W7
acceptance regressions passed, including the delayed/stale-camera regression.
All 16 W7 browser journeys passed: both adventures, party sizes one through four,
cache and combat rewards, collection/equipment, checkpoint reload and departure.
The final shared-helper wand check also passed with no console errors and its
PNG was reopened. Logs: `tmp/f6-final2-verify.log`, `tmp/f6-w7-recheck.log`,
`tmp/f6-final2-wand.log`.
Opened `w7-combat-handoff.png` and `w7-combat-loaded.png`: optional grouped salvage
and collection controls appear over the cemetery still; reloaded equipment and
carried-item controls remain readable in the scrollable sidebar. These seeded
journeys remain supplemental to F5's exact-quartet normal-UI journeys.

Manual creator check used official Playwright MCP on disposable services
3041/8041, 1440×1000 viewport: Credits → Continue → Create character → Name →
Species. The PNG was opened and inspected: labels, both language selects and
navigation fit without overlap; the semantic snapshot showed reciprocal duplicate
options disabled. Screenshot: `tmp/visual-checks/f6-creator.png`. This is creator
presentation evidence, not combat/pointer or full-journey acceptance.
No browser console errors were reported in the manual creator check.

The isolated browser PNGs are separately inspected local evidence, produced by
the repository's Playwright Python harness. They do not become official MCP
journeys merely because the screenshots were opened. The overwrite paths are
`tmp/visual-checks/qa-3031-<case>.png`; reports share the basename with `.json`.

| Case | Concrete visual inspection |
| --- | --- |
| `f4-lighting` | Held-light fuel/action reason and dark-room description are readable; figures and cyan tile overlays remain visible beside the HUD. |
| `smoke` | Mill Loft still, location map, return control, party portraits and quest text are visible; no combat grid leaks into exploration. |
| `move-and-settle` | Fighter, scenery, selection and cyan movement rims sit on the grid; movement reads 5/6 and bottom controls remain unobscured. |
| `initiative-ties` | Selected Fighter matches the gold Initiative entry; figures, movement rims, turn log and End Turn control are visible after resume. |
| `reliability-supplies` | Depleted potion shows zero vials and a disabled card; the other hero's turn and healing log remain readable. |
| `f2-rewards` | Shade's Bonus Action is spent while Action remains ready; wand bearer and 2/7 charges are visible, with a downed dog on the map. |
| `f3-spells` | Command outcome and Alter Self claws are readable in the log/effects panel; spell cards show slot counts and spent-Action reasons. |
| `reliability-capacity` | Mill Floor still and travel/rest controls remain visible; collection feedback explains that items too heavy remain at the source. |

The existing [R4 audit](r4-status-audit.md) and
[P1 matrix](presentation-work.md#acceptance-8-september-2026) retain their dated
scope. This record supplies current verification and affected presentation checks;
it does not claim to rerun every historical pose/viewport case.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
