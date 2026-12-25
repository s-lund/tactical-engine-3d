# BM27 — Sorcerous Restoration controls and icon

Root implemented and reviewed this presentation step on
`codex/blackmarsh-restoration-visual-controls`, based on exact-green restoration
consumer `91d17aa8f26d83f4a581980099ddfd768acf915c`:
[Verify37139005561](https://github.com/s-lund/tactical-engine/actions/runs/37139005561).
It follows [the reviewed G0](C5_L5_CONTRACTS.md) and
[the actual consumer evidence](BM27_RESTORATION_CONSUMERS_VERIFICATION.md).
Sorcerous Restoration, p66, [rules/SRD_CC_v5.2.pdf](../../../rules/SRD_CC_v5.2.pdf),
is the mechanical source; see [NOTICE](../../../NOTICE).

The existing backend-projected one/two-point services now supply their dedicated
icon key. The frontend's strict intent union includes the actual restoration
intent, and the existing service button paints the supplied optional icon.
Eligibility, amounts, rest completion, capacity, once-per-Long-Rest use and all
spending remain in the already reviewed backend consumers. No displayed text
was changed or introduced. These controls reuse that consumer's reviewed labels.

## Art provenance and pixel review

Root used the image generation tool for one original painted rest-option icon:
a cupped hand and quiet violet reserve, with no combat blast or healing cue.
The exact tool prompt, returned source path, actual dimensions, source/derivative
hashes, copy hashes and truthful model-availability statement are retained in
`assets/sprites/abilities/icons/source_renders/bm31_restoration/generation_manifest.json`.
The original raster is retained beside that manifest. Uniform Lanczos reduction
produced the 256-pixel icon; no creative raster edit was performed. Source and
public 256-pixel files are byte-identical, and both rich asset indexes and the
generated frontend table were updated with the maintained synchronization tool.

Root personally read the original generated image and its 256/64/32-pixel
contact sheet. The quiet hand/gem silhouette remains legible at the actual
32-pixel button size. Native original SHA-256 is
`5915ae8ebef1045a568fa6b345269016cf3784150ba4bb7743087618be466079`;
256-pixel source and public-copy SHA-256 are both
`6ccb0a0da59bda896a752577e26549c42caacf36af60940f6719d3c05987b931`.
No independently generated model name is claimed: the tool did not expose one.

## Actual ordinary control checks

Root was the sole browser and visualizer operator. The maintained `scripts/qa.py`
harness owned one pair on 3042/8042, with a disposable store and copied frontend.
The new QA-only fixture creates a real stored campaign with a synthetic L5
Sorcerer and spent Sorcery Points. It creates no rest window, consumes no rest
time and selects no restoration. The player follows ordinary travel and rest
buttons. Production `main:app` never imports this QA entry point or fixture.
The fixture's pending historical spell-choice dialog was declined through its
ordinary Cancel button. This setup is diagnostic, not earned advancement.

Actual inspected UI checks on 3 October 2026:

- Travel from the harbor to the Temple of Thor advanced ten rounds; ordinary
  Short Rest advanced another 600 and opened the real rest options.
- At zero of five points, the backend offered exactly one and two points with
  the dedicated icon, plus Finish Short Rest.
- Finish changed no unit field or time and closed the rest window. A subsequent
  Short Rest advanced 600 rounds and offered restoration again.
- Choosing one point restored exactly one point at round1210 and marked the
  use spent. Slots remained 4/3/0; HP, Action, Bonus Action, Reaction and
  conditions remained equal to their pre-choice actual projections.
- A fresh diagnostic campaign's two-point choice restored exactly two points
  at round610, spent the use and preserved the same unrelated resources. A
  later Short Rest did not reoffer the spent use.
- At four of five points, only the one-point option existed. Clicking it
  restored five of five points and spent the use.

Root personally read the actual restoration dialog PNGs at 1366x900,
1920x1080 and 3440x1440. Labels, two amounts, 32-pixel icons and Finish remained
legible without clipping. Retained ignored files are `tmp/restoration-1366.png`,
`tmp/restoration-1920-rest.png` and `tmp/restoration-3440.png`. An earlier
1920-pixel capture showed the unrelated spell-choice dialog after an automation
locator timeout; it is retained as `tmp/restoration-1920.png` and is not cited
as restoration evidence. The actual browser assertions and failures remain in
the tool transcript. Both owned QA processes were gracefully stopped through
their exact harness stop files; no live player data or other servers were used.

## Verification and remaining gates

Existing real restoration consumer tests passed: 28 tests in48.51s. Asset
synchronization passed. Complete root verification passed: 2,763 tests/three
skips in535.28s, 908/908 full image decodes, and all source/schema/freeze/assets,
TypeScript, lint and frontend assertions. Its retained ignored log is
`tmp/restoration-visual-root-verify.log`, SHA-256
`fbae24bf8d4e9fbce72e7f55dee20af9f37184bb02f31052d39b3e5706592331`.
This final evidence edit changes no tested implementation. This publication's
exact-head hosted Verify is pending at the time of this record.

The fixture initially supplied readable districts, which include a retired
district version, to new-campaign composition. The real composer rejected its
duplicate defeat concession. The fixture now supplies registered districts;
no production validator was changed. See [the learning](../../../learnings/2026-10-03-blackmarsh-restoration-qa-current-packages.md).

This step does not certify earned L5, Fly/Fear, botanical registration or the
final combined player journey. Those runtime, restart/manual load and earned
acceptance obligations remain with the coordinator. Integration must retain
the native bindings and spell icons when merging the additive asset row.
