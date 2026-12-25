---
name: visualizer-playwright
description: >-
  Default visual check for map-visualizer UI. After HUD, camera, billboard,
  explore, or combat-presentation changes, MUST screenshot via Playwright MCP
  (server playwright), Read the PNG, and fix obvious bugs before asking the
  user to look. Never cursor-ide-browser. Falls back to tactical_skills
  run_playwright_test or screenshot_map.py / screenshot_hud.py. Use whenever
  the player-visible UI or sprites change.
---

# Visualizer Playwright

**Default, not optional.** After any player-visible change, screenshot with Playwright MCP, **Read the PNG yourself**, and fix what you can see before handing the UI to the user. Do not stop at pytest or code reading. User attachments are extra evidence, not a substitute.

## Look-fix loop (required)

```
Probe :3000 / :8000 (5s HTTP)
→ screenshot the actual screen the player would see
→ Read the PNG
→ if the bug is visible, fix it
→ screenshot + Read again
→ stop only when the shot matches the claim
```

Examples of “visible without the player”: skeleton sheets on `scavenger_dog`, leftover empty 8×8 in explore, Just now missing, `encounter.dogs` dumped as HUD text, mill art still up in combat.

## Never

- **Never** call `cursor-ide-browser` (`browser_navigate` / `browser_snapshot` / `browser_take_screenshot` on that server). One shared IDE tab; agents hang on `localhost:3000`.
- Official Playwright MCP tools have **the same names**. Always pass **`server: "playwright"`** (GetMcpTools + CallMcpTool). If the server id differs, match `@playwright/mcp`, not Cursor’s IDE browser.
- Do not start a second Next (`:3000`) or a second uvicorn (`:8000`).
- At most **one** agent may edit `map-visualizer/` or screenshot the map at a time.

## Driver order (default first)

1. **Default: `playwright` MCP** (`@playwright/mcp`) — navigate, snapshot, click, screenshot, press `e`/`q`. This is the check, not a nice-to-have.
2. Else **`tactical_skills`** `run_playwright_test` → `tmp/visual-checks/latest_test_render.png`.
3. Else repo scripts (own Chromium, they time out):
   - Four yaws / `?pose=`: `.agents/skills/asset-creation/scripts/screenshot_map.py`
   - HUD / adventure clicks: `.agents/skills/visualizer-playwright/scripts/screenshot_hud.py`

If `playwright` is not in the session catalog, do not skip the screenshot — use step 2 or 3. Never skip the loop.

## Probe first (5s HTTP)

```text
GET http://localhost:3000          → 200
GET http://127.0.0.1:8000/game/state → 200
```

Restart **the one** bound process if a probe fails. Then wait ~2–4s after load for R3F.

Mill: `http://localhost:3000/?adventure=drowned_mill` (also accepts broken `?adventure%3Ddrowned_mill`). Visualizer POSTs `/game/init?adventure=drowned_mill`.

## Canvas vs HUD

| What | How |
|------|-----|
| WorldHUD text, Just now / Log, buttons, party portraits | Accessibility **snapshot** (`browser_snapshot`) *and* a screenshot |
| Grid, sprites, overlays, mill still | **Screenshot only**. The R3F/WebGL canvas is not in the a11y tree. Snapshot will not show dogs vs skeletons. |

After every screenshot: **Read the PNG**. Look for the thing the player would notice (wrong kind, leftover 8×8, unlabeled log blob).

Actions: snapshot → click by ref / getByRole. Do not click through pixels.

Yaw: press `e` (CW) or `q` (CCW), wait ~700ms, screenshot again.

## PC screen sizes

This is a PC game. For HUD, exploration or layout changes, first inspect 1280×720
or 1366×768, then 1920×1080 and a wide monitor (for example 3440×1440). Check that
the whole screen composition works: ordinary actions, long dialogue, maps and
overlays all fit and are readable. A 390px check without overflow only proves a
fallback. DOM overflow measurements do not replace reading the screenshots. See
`learnings/2026-09-26-blackmarsh-desktop-layout.md`.

## Default loops

**Explore HUD** (mill): open `?adventure=drowned_mill` → wait → screenshot. If the claim needs talk/travel, click those buttons, screenshot after each.

**Combat presentation**: enter the encounter (e.g. Grain Store) → screenshot default camera → optional three more yaws.

**New combatant / scenery**: follow asset-creation map-check (four idle yaws; combatants also `?pose=attack|defend|hit` default camera). Playwright MCP or `screenshot_map.py`.

Save under `tmp/visual-checks/` with an **overwrite** name (`hud.png`, `map_yaw0.png`, …). Do not write PNGs into `mcp-skills/`. Do not invent unique archives; look-fix overwrites. Scratch is gitignored and pruned (48h / last 40 files).

## MCP calls

Discover schemas first: `GetMcpTools` with `server: "playwright"`. Typical tools: `browser_navigate`, `browser_snapshot`, `browser_click`, `browser_press_key`, `browser_take_screenshot`, `browser_wait_for`, `browser_close`. Prefer a screenshot `filename` under `tmp/visual-checks/` (overwrite names, not a new file per shot).
