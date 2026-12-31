"""Read-only camera/layout synchronization for fixed-camera browser QA."""
import math
import time
from urllib.parse import parse_qs, urlparse


# Hosted runners draw the 3D scene in software, seconds per frame, so an animation
# that takes a moment on a PC can outlast 15 seconds there. On a busy PC a screenshot
# can outlast Playwright's 30 seconds, so screenshots use this limit too. A passing
# check never waits this long; only a real failure does.
SETTLE_MS = 60_000


def settled_canvas(page, *, timeout=SETTLE_MS / 1000):
    canvas = page.locator('canvas')
    previous = None
    stable = 0
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        box = canvas.bounding_box()
        if box:
            # Independent projection scale for the configured fixed/default zoom and full-bleed viewport.
            viewport_height = page.viewport_size['height']
            scale = box['height'] / max(1, box['height'] + max(0, viewport_height - box['height'] - 200))
            url_zoom = parse_qs(urlparse(page.url).query).get('zoom', [None])[0]
            base_zoom = float(url_zoom) if url_zoom else float(canvas.get_attribute('data-default-zoom') or 24)
            zoom = base_zoom * scale
            rendered_zoom = float(canvas.get_attribute('data-zoom') or 0)
            ready = canvas.get_attribute('data-scene-ready') == 'true'
            stable = stable + 1 if ready and box == previous and math.isclose(rendered_zoom, zoom, abs_tol=0.001) else 0
            if stable >= 3:
                return box, zoom
        else:
            stable = 0
        previous = box
        page.wait_for_timeout(100)
    raise AssertionError('Target canvas bounds/camera did not settle after panel layout change')
