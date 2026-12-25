# Mage slice: sprite keying & orthographic camera

## Black sprite-sheet backgrounds
The mage atlas (`mage_spritesheet_2048x256.png`) is composited on solid black, not alpha. Rendering it as a transparent billboard without processing produces a black rectangle / silhouette.

**Wrong fix:** zeroing alpha for *every* near-black pixel also deletes dark robe/hair pixels → see-through mage.

**Fix:** `punchBlackToAlpha` flood-fills near-black only from the image edges (connected background), then clears those alphas. Interior dark clothing stays opaque.

## Orthographic camera fights R3F sizing
Manually rewriting `left` / `right` / `top` / `bottom` every frame against React Three Fiber’s orthographic resize path can collapse the view to a black clear. Orbit yaw only; keep R3F’s size+`zoom` projection (`IsometricCamera` position/lookAt only).

## Browser screenshot timing
With default WebGL (`preserveDrawingBuffer: false`), immediate `readPixels` / some capture paths can look empty even when the scene is fine. Prefer compositor screenshots after a frame, or enable `preserveDrawingBuffer` while debugging.
