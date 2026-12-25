# BM15: what the normal-UI journeys found that the backend routes did not

All five BM13 imports passed 360 frozen backend checks, and BM14 inspected every
room. Normal play still exposed nine presentation defects within the first hour:
unoffered commissions listed as "Unavailable", no room progress, a combat overlay
over the log, an opened document scrolled past its start, silent trap damage,
mangled item names, an empty cache with no explanation, a repeated bundle count
and an overlapping defeat panel. None changed gameplay; all were invisible to
route tests because they concern what a player can read, not what state holds.

Root causes and fixes:

- A registered candidate without player bindings shows every quest, including
  ones not yet offered, and no objectives. Give each registered package reviewed
  bindings (quest visibility + objectives) beside the immutable import; they are
  pinned with it.
- Engine outcomes without a reviewed message (trap damage, "or none" caches)
  need an interface line that reports state only. Derive it from the committed
  before/after states in the player layer, once, for that revision.
- A freeze that hashes the player layer blocks the planned registration. Record
  a user-approved release naming the exact files and their frozen hashes, keep
  the freeze byte-identical and still check every other path.

Journey tooling:

- Borrowed tile projections encode one camera. Project through the actual
  `IsometricCamera` (azimuth steps·90°+45°, elevation atan(18/22), zoom
  24·layoutScale). A mis-projected click safely cancelled an armed attack.
- A persistent driver process (one Chromium page, commands over localhost) made
  the multi-hour journey tractable: two tool calls per click in a screenshot
  pane is too slow for three fights and a restart.
- True restart evidence: stop only the QA backend process and start a new one
  on the same disposable data; resume through Load game and compare the whole
  projection.

Balance observation retained for BM16: the statue's reset-per-crossing
adaptation plus the dead-end study turns one careless crossing into two.
