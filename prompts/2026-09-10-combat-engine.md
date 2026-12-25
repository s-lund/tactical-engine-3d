# Combat engine request

User: Finish "E — Combat engine".

Accepted all five proposed defaults: continue while unconscious heroes can
recover; indefinite refresh-safe optional Use/Skip choices, automatic Opportunity
Attacks retained; shared tactical visibility and remembered terrain with new-enemy
movement interruption; authored elevation/water scope; Fog Cloud and Entangle as
playable general-area consumers, higher-level spells deferred.

Implementation/evidence ledger: `docs/combat-engine-work.md`.

Built-in ImageGen produced dedicated Fog Cloud and Entangle square HUD icons:
painted low-fantasy ability symbols on a plain black background, no text, no
border, no glow; gray-white billowing mist for Fog Cloud, thorny green/brown
grasping plants for Entangle. Final originals are 1254×1254. Files were copied
without image processing into `assets/sprites/abilities/icons/`, indexed in both
manifests and synchronized with `scripts/sync_assets.py --write`.

Generated sources in the task's ImageGen directory:
`exec-5bc12c59-73a4-4ff3-94a6-09c807aac132.png` (fog),
`exec-1a703847-9cbf-48af-9e3e-2078e24bf614.png` (plants).
Map VFX are procedural renderer code rather than modified icon bitmaps.
