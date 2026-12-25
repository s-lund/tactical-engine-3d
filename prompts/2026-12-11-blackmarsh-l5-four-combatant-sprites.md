# Blackmarsh L5+ Four Combatant Sprite Packages (11 December 2026)

## Scope
Completed all four previously quota-paused Blackmarsh L5+ combatant sprite packages following `.agents/skills/asset-creation/SKILL.md` and `.agents/skills/visualizer-playwright/SKILL.md`:
1. **`ochre_jelly`** (Borders Slice 2, `0309`, Large 2×2, `--target-height 164`, SRD 5.2 p. 309)
2. **`black_pudding`** (Borders Slice 2, `0309`, Large 2×2, `--target-height 180`, SRD 5.2 pp. 262–263)
3. **`wraith`** (Atacyl's Legacy Slice 1, `0918`, Medium 1×1, default height `210`, SRD 5.2 pp. 339–340)
4. **`coven_warlock`** (Atacyl's Legacy Slice 1, `1214`, Elder Maren Vael, Medium 1×1, default height `210`, X1 CR 4 on SRD 5.2 Cultist Fanatic p. 275 / Mage p. 302)

## Reusable Generation Pattern (Quota-Safe Sequential 2×2 Quads)
- Always run **one `image-generator` stream at a time** on a pure `#000000` solid black void (no grid lines, borders, text, shadows, floor tiles, or magic VFX) with >=10% black margin per quadrant, then slice quadrants with 6px edge zeroing + 40px `#000000` padding (`592×592` PNGs) before `build_sheet.py` + `check_sheet.py` using `mcp-skills\.venv\Scripts\python.exe` (Pillow `12.3.0`).
- **Facing lock for `7_SE`:** omit `1_SW` from the prompt references when generating `7_SE` (pass only `0_S` and `6_E` or `5_NE`/`6_E`/`7_SE` masters) so the model does not mirror `7_SE` back toward SW.
- **Compact combat silhouettes:** keep elbows/limbs tucked vertically inside body width on `3_NW` / `5_NE` attacks and diagonal two-handed staves steeply angled so `check_sheet.py` bounding-box centering passes on the first stitch.
- **Right-hand weapon/staff handedness lock (`coven_warlock`):** explicitly state viewer-space side for every angle (`0_S`/`1_SW`: viewer's left; `4_N`/`5_NE`: viewer's right; `defend` diagonal top at her upper-right shoulder -> viewer's upper-left in front views and viewer's upper-right in back views).

## Verification
- **Check A:** `check_sheet.py` PASS + `read_file` visual inspection of all 16 gray/checker contact sheets (`tmp/visual-checks/*_contact.png`) and `1_SW`/`7_SE` raw frames.
- **Sync & Repo Gate:** `scripts/sync_assets.py --write`, `scripts/validate_assets.py`, `scripts/verify.py --without-backend` (`1,438/1,438` image decodes, `132` demo aliases, `17/17` freezes, strict TS, ESLint 0 warnings, invariants).
- **Live Playwright Check B & Check C:** Dedicated isolated servers (`127.0.0.1:8099` / `127.0.0.1:3099`, disposable `ENGINE_DATA_DIR`, QA-only CORS wrapper) verifying all 4 isometric camera yaws (`yaw0..yaw3`), 3 combat poses (`?pose=attack|defend|hit`), and live HUD right-click inspection cards (`Ochre Jelly 52/52`, `Black Pudding 68/68`, `Wraith 67/67`, `Elder Maren Vael 65/65`, `384×512` portraits, `0` broken images / `0` console / `0` HTTP errors), with all captured PNGs inspected via `read_file`.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
