# Feet north of diamond midline + yellow staging rims through heroes

Sandbox `http://localhost:3000` after Credits. User annotated: red/green horizontal lines through occupied-diamond midlines; every base still north of the line (far vertex). Green arrows: yellow 3×3 deploy rims cut through hero shins.

Do not treat “vertical billboard at gridToWorld already is the midline” as done — that screenshot matched the old lock and the player saw no change.

Fix in the visualizer only: camera-ward XZ stand nudge on sprites (`STAND_NUDGE_SCALE`), overlays stay on world XZ; second render pass so sprites paint after ground rims. Playwright MCP was missing; `screenshot_map.py` / `screenshot_hud.py`.
