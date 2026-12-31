# Visualizer Invariants (Locked)

These rendering, picking, and portrait invariants are locked across `map-visualizer/`. Do not work around them per asset or replace them with a different model unless explicitly requested.

## 1. Figure Placement on Tiles

Shipped in `map-visualizer/components/SpriteBillboard.tsx`, `LayeredRenderPass.tsx`, `map-visualizer/lib/occlusion.ts`, `map-visualizer/lib/gridCoords.ts` (re-exported by `GridTiles.tsx`), and `map-visualizer/lib/shaders/SpriteLitMaterial.ts`. Root cause: `learnings/2026-08-22-feet-camera-ward-nudge.md` (supersedes `2026-08-22-feet-midline-isometric.md`, `2026-08-22-billboard-feet-center.md`, and `2026-08-15-figure-tile-centering.md`).

- **World position:** `gridToWorld(x, y, width, height)` returns the ground-plane center of the tile (`[wx, 0, wz]`). Multi-tile footprints use the footprint center. Occupied-tile meshes and overlays live on world XZ; do not remap them in screen space.
- **Billboard plane:** standing figures use a vertical `THREE.Mesh` plane rotated yaw-only toward the camera (`yawTowardCamera`). Never use `THREE.Sprite`, `<sprite>`, or `camera.quaternion` on standing billboards (enforced by ESLint in `map-visualizer/eslint.config.mjs`). Do not lift the standing pivot on world Y (old `y = 0.85`).
- **Stand nudge (sprites only):** `standNudgeForYawSteps` shifts the mesh toward the camera by half the footprint's center→near half-diagonal (`STAND_NUDGE_SCALE = 0.5`, locked in `map-visualizer/lib/occlusion.ts` and `occlusion.test.ts`). Full scale (`1`) parks feet on the near vertex. Nudge is baked into mesh `position` as well as `useFrame`; path playback interpolates logical tiles first, then applies the same nudge.
- **Foot pivot:** quad geometry translates so the cell foot line (`FOOT_CENTER_V = 15 / 256`, locked in `occlusion.ts` and `occlusion.test.ts`) sits at local `y = 0`. `mesh.position.y` stays `0` (downed units sink via `look.units.downed.sinkTiles`).
- **In the air:** `unitLift` (`map-visualizer/lib/unitLift.ts`, `unitLift.test.ts`) turns `hover_z` and `flight_altitude_feet` into world height, with the same numbers as `game-godot/scripts/figure.gd`. It goes on a group around the mesh, never on the mesh. The blob shadow, the drop line's foot and every overlay stay on the ground; damage numbers, projectiles and the target card use `unitFootY`.
- **Overlays under sprites:** standing billboards render on `SPRITE_LAYER` (`1`) and ground tiles/markers/shadows render on `GROUND_LAYER` (`0`). `LayeredRenderPass` draws layer `0` before layer `1` so deploy/reach/select rings never slice through legs.
- **Lit sprite material pipeline:** textures pass through `punchBlackToAlpha` edge flood and `generateSpriteNormalMap`, then render via `createSpriteLitMaterial` (`CustomShaderMaterial` on `THREE.MeshStandardMaterial`, `transparent: true`, `depthTest: false`, `depthWrite: false`). New sprite sheets must survive `punchBlackToAlpha` cleanly rather than bypassing it.

## 2. Ground Picking & Tactical Overlays

Shipped in `map-visualizer/components/GridTiles.tsx`, `TerrainGround.tsx`, `TacticalMarkers.tsx`, and `map-visualizer/lib/look.config.ts`.

- **Backend authority:** paint only backend-supplied tile/target lists (`reachable_tiles`, `strike_tiles`, `attackable_unit_ids`, `deployment_tiles`, `cover_tiles`, `ability_tiles`, `visible_tiles`, `discovered_tiles`). Never compute reachability, occupancy, paths, or hit chances in the frontend.
- **Ground-plane raycast picking:** `GroundPointerTracker` in `GridTiles.tsx` intersects pointer coordinates against the ground plane (`Y = 0`, adjusted for `supportHeights`; a tile without an entry lies at 0; `lib/tilePick.ts`). Never use per-tile `onPointerOver` handlers—billboards exceed one cell and steal ray hits (enforced by ESLint in `map-visualizer/eslint.config.mjs`).
- **World-XZ stability:** every ground fill, rim, ring, and corner bracket lives in world XZ on `GROUND_LAYER`. A 90° Q/E camera yaw must never require a second screen-space mapping.
- **Visual restraint:** use palette and alpha tokens from `LOOK` (`map-visualizer/lib/look.config.ts`, e.g. `palette.movement`, `palette.selection`, `palette.threat`) with normal blending—do not stack additive fills and halos that blow hovered tiles out to white. Show `pointer` / `crosshair` cursors only on interactive/targetable tiles.

## 3. Keyboard Map Input

Shipped in `map-visualizer/lib/arena-focus.ts`, `arena-keyboard.ts`, `arena-pointer.ts` and `app/hooks/useArenaInput.ts`. Regression journey: `scripts/qa_keyboard_journey.py`.

- **Same intents as the pointer:** stops are projected from the backend lists only, and Enter calls the same tile handler as a click. Cycling, rotating and stale or empty focus never dispatch.
- **Focus is a world choice:** it holds a tile or unit ID, never a screen position, so Q/E keeps it. A multi-tile creature is one stop. Focus clears when its stop stops being legal, on Escape and when the pointer moves over the map.
- **Dialogs give focus back:** open modals through `lib/useModalDialog.ts`. Unmounting an open `<dialog>` without closing it strands keyboard focus on `<body>`. A combat decision opens with the dialog focused and no option preselected, so a leftover Enter cannot answer it.
- **What is drawn is ready:** a request stops blocking input in the same render that shows its result (`useCampaignOrchestration.ts`). Do not derive `pending` from `useTransition`; it clears later and drops keys on a map that looks ready.

## 4. Combatant Portraits

Shipped in `map-visualizer/components/PartyPortraitBar.tsx`, `CharacterPortrait.tsx`, and `portraitForKind` / `npcPortraitUrl` in `map-visualizer/lib/assets.ts`.

- **Asset contract:** painted 3:4 head-and-shoulders CRPG busts (`384×512`, `role: "portrait"`) stored at `assets/sprites/portraits/<kind>/{kind}_portrait.png`. Index metadata and `frontend_bindings` in root `assets_index.json`, then run `uv run --project engine-backend --locked python scripts/sync_assets.py --write`.
- **Strict separation from billboards:** portraits may only bind to `PORTRAITS` or `NPC_PORTRAITS`, never `IDLE`/`POSES`/`TRUNK` (enforced by `scripts/validate_assets.py` and `scripts/sync_assets.py`). Do not plant a portrait on the grid; a new combatant still requires 8-direction idle and combat pose sheets via `.agents/skills/asset-creation/SKILL.md`.
- **Backend roster & HUD behavior:** backend owns `GameState.party` (`PartyMemberView`: `id`, `name`, `kind`, `hp`). Clicking a party portrait sends backend `select` in sandbox/combat (never swaps deployment tiles). Downed members render grayscale. During exploration, party HP comes from the world bag and portraits remain non-selectable because grid units are cleared.
- **Inspect & dialogue:** inspected AI units resolve portraits through the same `kind` map (`portraitForKind`); dialogue uses `npcPortraitUrl(speaker_name)` or `dialoguePortraitKind` → `portraitForKind`.
- **Camera independence:** portraits live in HUD screen space; 90° camera yaw never remaps them.
