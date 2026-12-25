# BM08 desktop presentation follow-up

## Request and brief

The player supplied a 3830x1974 screenshot and explained that this PC game looked
designed for a vertical device. Replace the narrow scrolling page with a desktop
play surface. Keep party status, scene, actions and a bounded map visible;
move secondary management into accessible overlays. Preserve the existing
campaign, source, approved prose, backend intent contracts and save identities.

## Writing and continuity review

Codex primary agent performed the writing pass and a separate same-agent
editorial/continuity review; no independent writer or reviewer was dispatched.
The text-authoring skill and writing guide were used. Existing visible labels
are reused: Commissions, Supplies & rest, Equipment & carried items, Close,
Resources and Progression. New accessibility labels are Expedition management,
Equipment hero and Scene description. These identify existing controls without
promising new gameplay. Repeated modal titles were removed. These frontend labels
remain outside the current catalog consumer; no legacy allowances or frozen
Blackmarsh catalogs were changed.

## Verification

Playwright MCP used disposable services on 3038/8038 and a copy of retained BM08
test saves. The player's live expedition was not used for mutations. Resumed
Lanis surveyors through Load game; traveled from the lower vestibule through
the stair/landing to the harbor and temple, talked to Mara, opened all management
dialogs, selected Ember's equipment, inspected carried items and completed a
Short Rest through normal controls. Expanded-map travel by keyboard reached the
temple. Escape restored focus to the management/map opener.

Inspected screenshots of the 1366x768 harbor/dialogue/equipment and expanded map,
1920x1080 exploration, and 3830x1814 harbor. At 1280x720, 1366x768, 1920x1080 and
3830x1814 the main play surface had no vertical or horizontal page overflow.
The 390x844 fallback scrolled to travel/map without horizontal overflow.
Loaded the retained Drowned Mill save to inspect the shared expanded-map change.
Screenshots are disposable files under `tmp/visual-checks/desktop-*`.

Root verification passed: 1,475 backend tests, 3 skipped, source/freeze checks,
text/assets, TypeScript, zero-warning lint and frontend assertions. Log:
`tmp/desktop-verify.log`. Publication and hosted CI for
this follow-up are separate from the previously green BM08 commit `f748e1b`.
