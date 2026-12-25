"""Combat-presentation screenshots when Playwright MCP is missing.

Clicks occupied tiles via the same isometric projection as the visualizer.
Requires :3000 and :8000.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

_SCRATCH = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "visualizer-playwright" / "scripts"
if str(_SCRATCH) not in sys.path:
    sys.path.insert(0, str(_SCRATCH))
from visual_scratch import resolve_out_dir  # noqa: E402

DISTANCE = 22.0
ELEVATION = 18.0
ZOOM = 24.0
NEAR = 0.1
FAR = 200.0
TILE_SIZE = 1.5


def mat_mul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    out = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        for j in range(4):
            out[i][j] = sum(a[i][k] * b[k][j] for k in range(4))
    return out


def mat_vec(m: list[list[float]], v: list[float]) -> list[float]:
    return [sum(m[i][j] * v[j] for j in range(4)) for i in range(4)]


def look_at(eye: tuple[float, float, float]) -> list[list[float]]:
    """World-to-camera, matching THREE.Camera.lookAt(0,0,0) with up +Y."""
    ex, ey, ez = eye
    # z axis = normalized(eye - target)
    zx, zy, zz = ex, ey, ez
    zlen = math.sqrt(zx * zx + zy * zy + zz * zz)
    zx, zy, zz = zx / zlen, zy / zlen, zz / zlen
    # x = up × z
    ux, uy, uz = 0.0, 1.0, 0.0
    xx = uy * zz - uz * zy
    xy = uz * zx - ux * zz
    xz = ux * zy - uy * zx
    xlen = math.sqrt(xx * xx + xy * xy + xz * xz)
    xx, xy, xz = xx / xlen, xy / xlen, xz / xlen
    # y = z × x
    yx = zy * xz - zz * xy
    yy = zz * xx - zx * xz
    yz = zx * xy - zy * xx
    # view = [x y z].T  |  -dot(axis, eye)
    return [
        [xx, xy, xz, -(xx * ex + xy * ey + xz * ez)],
        [yx, yy, yz, -(yx * ex + yy * ey + yz * ez)],
        [zx, zy, zz, -(zx * ex + zy * ey + zz * ez)],
        [0.0, 0.0, 0.0, 1.0],
    ]


def ortho(width: float, height: float) -> list[list[float]]:
    dx = width / (2.0 * ZOOM)
    dy = height / (2.0 * ZOOM)
    left, right = -dx, dx
    top, bottom = dy, -dy
    w = 1.0 / (right - left)
    h = 1.0 / (top - bottom)
    p = 1.0 / (FAR - NEAR)
    x = (right + left) * w
    y = (top + bottom) * h
    z = (FAR + NEAR) * p
    return [
        [2 * w, 0.0, 0.0, -x],
        [0.0, 2 * h, 0.0, -y],
        [0.0, 0.0, -2 * p, -z],
        [0.0, 0.0, 0.0, 1.0],
    ]


def grid_to_world(
    x: int, y: int, width: int, height: int
) -> tuple[float, float, float]:
    return (
        (x - (width - 1) / 2) * TILE_SIZE,
        0.0,
        (y - (height - 1) / 2) * TILE_SIZE,
    )


def tile_to_screen(
    x: int,
    y: int,
    grid_w: int,
    grid_h: int,
    view_w: float,
    view_h: float,
    rotation_steps: int = 0,
) -> tuple[float, float]:
    yaw = ((rotation_steps % 4) * (math.pi / 2)) + (math.pi / 4)
    eye = (math.sin(yaw) * DISTANCE, ELEVATION, math.cos(yaw) * DISTANCE)
    wx, wy, wz = grid_to_world(x, y, grid_w, grid_h)
    clip = mat_vec(mat_mul(ortho(view_w, view_h), look_at(eye)), [wx, wy, wz, 1.0])
    ndc_x = clip[0] / clip[3] if abs(clip[3]) > 1e-9 else clip[0]
    ndc_y = clip[1] / clip[3] if abs(clip[3]) > 1e-9 else clip[1]
    sx = (ndc_x + 1.0) * 0.5 * view_w
    sy = (1.0 - ndc_y) * 0.5 * view_h
    return sx, sy


def shot(page, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(path))
    print(f"wrote {path}")


def click_tile(page, x: int, y: int, grid_w: int, grid_h: int) -> None:
    box = page.locator("canvas").bounding_box()
    if box is None:
        raise RuntimeError("no canvas")
    sx, sy = tile_to_screen(x, y, grid_w, grid_h, box["width"], box["height"])
    page.mouse.click(box["x"] + sx, box["y"] + sy)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Directory for PNG files (default: <repo>/tmp/visual-checks)",
    )
    args = parser.parse_args()
    out = resolve_out_dir(args.out_dir)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1400, "height": 900})

        page.goto("http://localhost:3000/", wait_until="load", timeout=30000)
        page.wait_for_timeout(3500)
        shot(page, out / "sandbox_idle.png")
        click_tile(page, 7, 13, 15, 15)  # elf rogue
        page.wait_for_timeout(800)
        shot(page, out / "sandbox_selected_bar.png")
        # Inspect-only: click a goblin without arming Attack.
        state = page.evaluate(
            """async () => {
              const r = await fetch('http://127.0.0.1:8000/game/state');
              return r.json();
            }"""
        )
        goblin = next(
            (u for u in state["units"] if u["controller"] == "ai"),
            None,
        )
        if goblin:
            click_tile(
                page,
                goblin["position"]["x"],
                goblin["position"]["y"],
                15,
                15,
            )
            page.wait_for_timeout(600)
            shot(page, out / "sandbox_inspect_enemy.png")
        page.get_by_role("button", name="Dagger").click()
        page.wait_for_timeout(600)
        shot(page, out / "sandbox_attack_armed.png")
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        click_tile(page, 9, 13, 15, 15)
        page.wait_for_timeout(1200)
        shot(page, out / "sandbox_straight_walk.png")
        # Ranged swing: mage Fire Bolt at an in-range goblin.
        click_tile(page, 7, 12, 15, 15)
        page.wait_for_timeout(800)
        page.get_by_role("button", name="Fire Bolt").click()
        page.wait_for_timeout(500)
        state = page.evaluate(
            """async () => {
              const r = await fetch('http://127.0.0.1:8000/game/state');
              return r.json();
            }"""
        )
        targets = {
            item["unit_id"]: item for item in state.get("attackable_unit_ids", [])
        }
        prey = next(
            (u for u in state["units"] if u["id"] in targets),
            None,
        )
        if prey:
            click_tile(
                page,
                prey["position"]["x"],
                prey["position"]["y"],
                15,
                15,
            )
            page.wait_for_timeout(1800)
            shot(page, out / "sandbox_fire_bolt_swing.png")
        for yaw in range(1, 4):
            page.keyboard.press("e")
            page.wait_for_timeout(700)
            shot(page, out / f"sandbox_yaw{yaw}.png")

        page.goto(
            "http://localhost:3000/?adventure=drowned_mill",
            wait_until="load",
            timeout=30000,
        )
        page.wait_for_timeout(2500)
        page.get_by_role("button", name="Go down to the Grain Store").click()
        page.wait_for_timeout(2500)
        shot(page, out / "mill_grain_idle.png")
        click_tile(page, 5, 7, 8, 8)  # elf rogue
        page.wait_for_timeout(800)
        shot(page, out / "mill_grain_selected_bar.png")
        page.get_by_role("button", name="Dagger").click()
        page.wait_for_timeout(600)
        shot(page, out / "mill_grain_attack_armed.png")
        click_tile(page, 4, 2, 8, 8)  # dog
        page.wait_for_timeout(1600)
        shot(page, out / "mill_grain_swing.png")
        page.goto(
            "http://localhost:3000/?adventure=drowned_mill",
            wait_until="load",
            timeout=30000,
        )
        page.wait_for_timeout(2000)
        page.get_by_role("button", name="Go down to the Grain Store").click()
        page.wait_for_timeout(2500)
        for yaw in range(4):
            shot(page, out / f"mill_dogs_yaw{yaw}.png")
            if yaw < 3:
                page.keyboard.press("e")
                page.wait_for_timeout(700)

        browser.close()


if __name__ == "__main__":
    main()
