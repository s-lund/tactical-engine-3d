# Frontend lint cleanup

## Causes and changes

Baseline: 32 errors and 3 warnings. Render-time ref assignments could expose uncommitted props to pointer handlers and animation frames. Page playback kind, ground-pointer handlers, camera, sprite props, and projectile callbacks now publish through layout effects before the next frame.

Debug pose derives from Next's search parameters instead of a mount effect. Inspection resets when the selected backend unit changes, and combat phase resets when playback ID changes, using guarded render-time state adjustments so stale presentation is discarded before painting. Combat timers and sound effects remain in the existing playback effect.

Camera animation uses the camera supplied by R3F's frame callback. The occlusion provider owns updates to its mutable ghosting ref through a setter. Sprite and projectile textures are independently created animation resources: their two frame callbacks retain bounded `react-hooks/immutability` exceptions with comments explaining UV mutation. No rule was disabled globally, and ref/lifecycle diagnostics were fixed rather than suppressed.

The fallback combat-action list is memoized; callback dependencies explicitly include the stable React setters required by the additional compiler diagnostics exposed after the original errors were removed. Adventure normalization uses `const`. Hop duration uses its endpoints to choose the existing equal orthogonal/diagonal timing constants.

## Verification

From `map-visualizer/`:

- `node_modules/.bin/eslint.cmd . --max-warnings 0`: passed, zero errors and warnings.
- `node_modules/.bin/tsc.cmd --noEmit --incremental false`: passed.
- Existing `api.test.ts`, `scores.test.ts`, and `occlusion.test.ts`: compiled with TypeScript to CommonJS in `tmp/lint-qa/assertions`, then each emitted test ran with Node and passed.

Official Playwright MCP checked a current frontend copy in `tmp/lint-qa/frontend-3017` at port 3017 against a dedicated backend on 8017 and disposable `tmp/lint-qa/data`. Dependency/public junctions avoid duplicating assets; webpack avoids the Turbopack junction restriction. Earlier port-3001/8002 evidence was discarded after another QA session reinitialized that backend. No live game or saved character was used for acceptance.

At 1400 x 900, the existing `?check=projectile` fixture completed its automated ranged playback. Screenshots were inspected for the map, rotated camera (E: yaw step 3), reachable overlays, hover, zoom, melee, and settled state. A ground-plane pointer click sent a move for Mage to (6,11); read-only backend state confirmed that position, movement 4, and no remaining playback. Fighter then moved to (5,11), Greatsword was armed through the HUD, and clicking the backend target tile sent an attack on `spear-1`; melee playback settled. Wheel zoom switched tree presentation and retained tile alignment. Screenshots are overwritten in `tmp/visual-checks/lint-*.png`.

No application console errors occurred on the dedicated session. Three.js emitted its existing Clock deprecation warning. The immediate melee screenshot caught a transient unloaded attack sheet; the settled screenshot restored the figure. These checks establish settlement and final presentation, not comprehensive animation-frame certification; asset readiness and the complete visual matrix remain later QA items in PLAN.md.

## Commit scope

The lint commit stages only this cleanup's hunks, leaving earlier mechanics and assets untouched. The separate creator type fix stays with the uncommitted Expertise UI that introduces the optional comparison. An exported index snapshot passes full ESLint with zero warnings. Its standalone TypeScript check reports the pre-existing missing `CreatureSize` export and absent generated `LayoutProps` declaration; the full working-tree TypeScript pass above includes the surrounding work and generated Next types.
