# Hero Deployment Zone Contract (Locked)

Shipped in `engine-backend/deployment.py`, `engine-backend/game_deployment.py`, and `engine-backend/game.py`. Verified by `engine-backend/tests/test_player_deployment.py` and `engine-backend/tests/test_deployment_scatter.py`. See also `docs/presentation-work.md` (Formation acceptance).

## Zone & Encounter Geometry

- **Backend ownership:** backend owns `deployment_tiles`, `deployment_targets`, `deployment_pending`, and `show_deployment_zone`. The visualizer only paints those backend lists and sends `deploy` / `confirm_deployment` intents—never invent a frontend-only spawn square.
- **Shape:** 9 tiles (`3×3` square, `ZONE_SIZE = 3`).
- **Encounter & approach placement:**
  - `encounter="defended"` → centered on the grid (`approach` is ignored).
  - `encounter="attacking"` or `"stumble"` → flush on the `approach` edge (`N` / `S` / `E` / `W`), centered along that edge.
  - Sandbox default (until a strategic/campaign map supplies approach): `encounter="attacking"`, `approach="S"` (on a 15×15 grid: `x = 6..8, y = 12..14`). Override via `POST /game/init?encounter=&approach=`.
- **Initial formation:** party starts on the inward-most rank facing inward (`fighter → mage → cleric` west-to-east on a row, or north-to-south on a column; 4th hero centered on the rank behind the mage). `defended` places the front rank on the middle row facing `S`, with the 4th hero on the north row behind them.
- **Init-only exclusion:** scenery and enemies must never spawn inside the 9 reserved deployment tiles. Any conflicting authored nonplayer relocates to the nearest unoccupied in-bounds tile outside the zone while keeping identity, facing, and resources. In sandbox init, enemies scatter across walkable unoccupied tiles on the opposite half of the map from the party (generalized for all `encounter`/`approach` combinations, not hardcoded to north/south). After init, units may walk through those tiles freely.

## Pre-Combat Player Phase

- Normal sandbox and authored adventure encounters open with `deployment_pending = True` before individual Initiative / combat turns begin. Diagnostic fixtures (`?check=...`) may skip setup and retain init-only tint behavior.
- During pending deployment, the player selects a hero or party portrait and clicks a tile in `deployment_targets` to place or swap heroes within the zone:
  - Full footprints must fit inside the zone.
  - Clicking a party portrait changes selection without swapping tiles.
  - Placement and swaps spend zero movement, Action, Bonus Action, spell slots, or other resources; downed heroes remain downed.
- Confirmation (`confirm_deployment`) succeeds once, clears `deployment_pending` and `show_deployment_zone`, and unlocks normal combat actions.
- The deployment overlay renders on world XZ (`GROUND_LAYER`); a 90° camera yaw must never remap it.
