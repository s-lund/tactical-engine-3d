# Browser QA must project a map click from a settled viewport

**Context:** hosted Verify run 36466252057 attempt 1 (commit `4bcc54f`) failed
only "Shared potion browser regression" (`scripts/qa.py --case
reliability-supplies`) with `Timeout 30000ms exceeded while waiting for event
"response"`. Attempt 2 and local runs passed.

**Symptom:** the CI request log showed confirm, turn order and all three `arm`
intents answered, then no request at all for the map click. The exact-cast
`expect_response` waited 30 s for a request that was never sent. Under the
final layout, the computed click point lay on Supplies 1.

**Root cause:** the case closed the Abilities panel, slept 250 ms, then read
the canvas box and `data-zoom` to project the hero tile. Collapsing the panel
sets off a chain: the HUD's ResizeObserver fires, React commits `controlsHeight`,
the map container resizes, R3F re-measures and `IsometricCamera` rescales zoom
via `layoutScale`. A local probe under 4× CPU throttling saw intermediate sizes
(655 → 604 → 761 px) and lagging zoom for about 1 s. `GroundHoverTracker` raycasts
with the canvas's current layout rect but R3F's camera. A click only fires when
pointerdown and pointerup resolve to the same tile. Mid-transition, the click
resolved to another tile or was dropped. With a potion armed, clicking a reachable
tile only shows a local "Choose a target" error, so no intent was sent. The
earlier fix (`2026-09-14-potion-qa-response-race.md`) addressed a different
race, so this one stayed latent. Locally the chain settles within a frame or two,
so the old test never failed there, even with no sleep or with CPU throttling.

**Fix:**
- `SceneReadiness` publishes R3F's measured `data-viewport` next to `data-zoom`
  as read-only QA evidence. The controls node carries
  `data-testid="combat-controls"`.
- Before projecting, the case waits until two things hold: the map container's
  bottom inset equals the controls height plus 24, and the rendered viewport
  equals the container.
- Arming, cancelling, formation and the cast now wait for applied backend state
  whose revision the canvas has rendered, not for a response event.
- The case still checks that exactly one exact `cast` intent was sent, and keeps
  the HP, Bonus Action, inventory and second-hero assertions.

**Rule:** before a coordinate click on the map, wait for rendered state and
layout to settle. Don't rely on a fixed sleep after a HUD change. Wait on the
consequence (applied state) rather than on a single response event that a
missed click never produces.
