"""Negative regressions for W7's independent salvage oracle.

Run with the backend venv Python: -m unittest discover -s scripts -p test_qa_w7_journeys.py
"""
from collections import Counter
from copy import deepcopy
import unittest
from unittest.mock import Mock

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from qa_w7_journeys import Journey, assert_salvage
from qa_canvas import settled_canvas


class SalvageOracleTests(unittest.TestCase):
    def setUp(self):
        self.expected = Counter(shortbow=2, shortsword=2)
        self.source = {'id': 'encounter.encounter.row_skeletons', 'items': [
            {'id': 'shortbow', 'qty': 2}, {'id': 'shortsword', 'qty': 2}]}

    def test_exact_authored_salvage_passes(self):
        assert_salvage([self.source], self.source['id'], self.expected)

    def test_incomplete_extra_and_wrong_source_rewards_fail(self):
        missing_item = deepcopy(self.source)
        missing_item['items'].pop()
        missing_copy = deepcopy(self.source)
        missing_copy['items'][0]['qty'] = 1
        extra_item = deepcopy(self.source)
        extra_item['items'].append({'id': 'leather', 'qty': 1})
        wrong_source = {**self.source, 'id': 'cache.unrelated'}
        for sources in ([], [missing_item], [missing_copy], [extra_item], [wrong_source],
                        [self.source, wrong_source]):
            with self.subTest(sources=sources), self.assertRaises(AssertionError):
                assert_salvage(sources, self.source['id'], self.expected)


class CanvasLayoutTests(unittest.TestCase):
    def test_stable_bounds_wait_for_delayed_camera_and_reject_stale_camera(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={'width': 1440, 'height': 1000})
                page.set_content('<canvas style="width:1440px;height:600px" '
                                 'data-scene-ready="true" data-zoom="12"></canvas>')
                # The layout has already resized, while the render thread still
                # exposes the previous zoom for longer than W7's old 250ms wait.
                page.evaluate('''() => setTimeout(() => {
                    document.querySelector('canvas').dataset.zoom = '18';
                    window.cameraUpdated = true;
                }, 600)''')
                box, zoom = settled_canvas(page)
                self.assertTrue(page.evaluate('window.cameraUpdated'))
                self.assertEqual(box['height'], 600)
                self.assertEqual(zoom, 18)
                page.locator('canvas').evaluate("canvas => canvas.dataset.zoom = '12'")
                with self.assertRaisesRegex(AssertionError, 'did not settle'):
                    settled_canvas(page, timeout=0.5)
            finally:
                browser.close()


class DecisionClickTests(unittest.TestCase):
    def test_missing_or_obscured_skip_fails_without_using_another_option(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            try:
                for skip in ('', '<button id="skip">Skip</button>'):
                    with self.subTest(skip=skip):
                        page = browser.new_page()
                        try:
                            page.set_default_timeout(300)
                            # Deliberately broken presentation: Skip is absent or
                            # covered, while Use remains available in the dialog.
                            page.set_content('<dialog aria-label="Test decision">'
                                '<button id="use">Use</button>' + skip + '</dialog>')
                            page.evaluate('''() => {
                                document.querySelector('dialog').showModal();
                                window.clicked = [];
                                document.querySelectorAll('button').forEach(button =>
                                    button.onclick = () => window.clicked.push(button.id));
                                const skip = document.querySelector('#skip');
                                if (skip) {
                                    const cover = document.createElement('div');
                                    const box = skip.getBoundingClientRect();
                                    cover.style.cssText = `position:fixed;left:${box.x}px;top:${box.y}px;width:${box.width}px;height:${box.height}px;z-index:100`;
                                    document.querySelector('dialog').appendChild(cover);
                                }
                            }''')
                            journey = Journey.__new__(Journey)
                            journey.page, journey.steps = page, []
                            journey.read = Mock(return_value={'pending_decision': {
                                'id': 1, 'label': 'Test decision', 'options': [
                                    {'id': 'use', 'label': 'Use'}, {'id': 'skip', 'label': 'Skip'}]}})
                            with self.assertRaises(PlaywrightTimeoutError):
                                journey.cancel_decision()
                            self.assertEqual(page.evaluate('window.clicked'), [])
                        finally:
                            page.close()
            finally:
                browser.close()


if __name__ == '__main__':
    unittest.main()
