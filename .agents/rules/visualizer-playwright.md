# Visualizer check (default)

After any change the player can see (HUD, explore/combat chrome, camera, billboards, overlays, mill stills, wrong `kind` art): **do not wait for the user to look.**

1. Follow `.agents/skills/visualizer-playwright/SKILL.md`.
2. Default driver: MCP server **`playwright`** (`@playwright/mcp`). Discover and call the tools exposed by that server through the current client's MCP interface.
3. **Never** `cursor-ide-browser` (same tool names; shared IDE tab hangs).
4. Probe `:3000` and `:8000` (5s HTTP). Screenshot into `tmp/visual-checks/` with an overwrite name (`hud.png`, `map_yaw0.png`). **Read the PNG yourself.** Never dump PNGs into `mcp-skills/`.
5. If you can see the bug (skeleton instead of dog, leftover 8×8, Just now missing, IR id in the HUD): **fix, screenshot again, read again.** Repeat until the shot matches the claim.
6. Fallback only if `playwright` is not in the catalog: `tactical_skills.run_playwright_test`, then `screenshot_hud.py` / `screenshot_map.py`.
7. Pytest-only is not a visual check. Canvas sprites are not in the a11y tree — snapshot ≠ screenshot.
