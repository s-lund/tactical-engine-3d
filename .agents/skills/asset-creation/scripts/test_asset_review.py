"""Regression checks for seeded cleanup and preview output (standard unittest)."""
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from asset_review import clear_seeded_voids, load_void_seeds, save_contact_sheet
from build_sheet import fit_to_mage_cell, punch_background


class AssetReviewTests(unittest.TestCase):
    def setUp(self):
        self.source = Image.new("RGBA", (64, 64), (0, 0, 0, 255))
        draw = ImageDraw.Draw(self.source)
        draw.rectangle((8, 8, 55, 55), fill=(90, 65, 35, 255))
        draw.rectangle((12, 12, 24, 40), fill=(0, 0, 0, 255))  # bow gap
        draw.rectangle((32, 12, 48, 40), fill=(0, 0, 0, 255))  # dark armor

    def test_only_reviewed_region_cleared_and_source_unchanged(self):
        before = self.source.tobytes()
        cleaned = clear_seeded_voids(self.source, [[18/64, 20/64]])
        self.assertEqual(cleaned.getpixel((18, 20))[3], 0)
        self.assertEqual(cleaned.getpixel((38, 20))[3], 255)
        self.assertEqual(cleaned.getpixel((9, 9))[3], 255)
        self.assertEqual(self.source.tobytes(), before)
        self.assertEqual(punch_background(self.source).getpixel((18, 20))[3], 255)
        self.assertEqual(clear_seeded_voids(cleaned, [[18/64, 20/64]]).tobytes(), cleaned.tobytes())

    def test_foreground_seed_rejected(self):
        with self.assertRaisesRegex(ValueError, "not background"):
            clear_seeded_voids(self.source, [[9/64, 9/64]])

    def test_manifest_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "seeds.json"
            for data in ([], {"../x.png": []}, {"x.png": [[1, 0]]},
                         {"x.png": [[True, 0]]}, {"x.png": [[float('nan'), 0]]},
                         {"x.png": [[0]]}, {"x.png": "bad"}):
                path.write_text(json.dumps(data))
                with self.subTest(data=data), self.assertRaises(ValueError):
                    load_void_seeds(path)
            data = {"x.png": [[0.25, 0.5]]}
            path.write_text(json.dumps(data))
            self.assertEqual(load_void_seeds(path), data)

    def test_fitted_preview_preserves_contract(self):
        cell = fit_to_mage_cell(clear_seeded_voids(self.source, [[18/64, 20/64]]))
        self.assertEqual(cell.size, (256, 256))
        self.assertEqual(set(cell.getchannel("A").tobytes()), {0, 255})
        self.assertEqual(256 - cell.getchannel("A").getbbox()[3], 15)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "contact.png"
            save_contact_sheet([cell] * 8, list("ABCDEFGH"), path)
            with Image.open(path) as preview:
                self.assertEqual(preview.size, (1024, 1080))
                self.assertEqual(preview.mode, "RGB")


if __name__ == "__main__":
    unittest.main()
