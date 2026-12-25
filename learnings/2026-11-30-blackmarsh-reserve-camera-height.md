# Reserve camera clearance

The earned Fear Dash sent the western alder to (0, 0). At 1366 × 768,
the large-arena fit included the last ground tile but clipped the top
of the alder. The ground diamond stops below the top of a tall sprite
at the far corner.

The automatic large-board fit now leaves vertical clearance for
billboards while keeping the same camera center and yaw. When the fit is
below the usual manual zoom minimum, the first wheel-down event keeps
that fit instead of zooming in. Explicit zoom preferences use their
existing bounds.

Playwright projected the real 21 × 21 Reserve and its actual alder asset
with the western alder at the earned corner for a visual diagnostic.
The before image reproduced the clipping. The after images showed the
entire tree and all ground tiles at 1366 × 768, 1920 × 1080 and
3440 × 1440. The compact automatic zoom changed from 20.986 to 17.305.
Both wider displays retained 24. At 1280 × 720, a wheel-down event at
the 15.902 automatic fit kept that value.
