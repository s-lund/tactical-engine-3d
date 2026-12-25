"""Run with Pillow from the repository root to check the reviewed sprite openings."""
from pathlib import Path

from PIL import Image

# Frame suffix, review rectangle (right and bottom excluded), minimum clear pixels.
# Sample the openings, not dark fabric. The one-pixel silhouette rim stays opaque.
OPENINGS = {
    "sorcerer": [
        ("0_S", (100, 101, 107, 125), 55),
        ("0_S", (152, 99, 159, 124), 55),
    ],
    "monk": [
        ("attack_1_SW", (60, 109, 76, 129), 150),
        ("4_N", (153, 114, 165, 131), 100),
        ("attack_0_S", (102, 110, 117, 127), 120),
        ("attack_5_NE", (123, 89, 130, 110), 90),
        ("attack_4_N", (143, 122, 156, 136), 80),
        ("attack_2_W", (99, 107, 105, 126), 60),
        ("defend_0_S", (70, 109, 77, 115), 25),
        ("defend_1_SW", (68, 96, 76, 100), 20),
    ],
}


def check_openings():
    for kind, samples in OPENINGS.items():
        folder = Path("assets/sprites/characters/player") / kind
        for suffix, box, minimum in samples:
            pose, index, _ = ("_" + suffix).rsplit("_", 2)
            frame = folder / "raw_frames" / f"{kind}_{suffix}.png"
            sheet = folder / f"{kind}{pose}_spritesheet_2048x256.png"
            x = int(index) * 256
            with Image.open(frame) as image:
                region = image.crop(box)
                clear = region.getchannel("A").histogram()[0]
                assert clear >= minimum, f"{frame}: only {clear} clear pixels in {box}"
                colors = region.getcolors(region.width * region.height)
                black = sum(count for count, (r, g, b, a) in colors if a and max(r, g, b) <= 8)
                assert black <= 1, f"{frame}: {black} opaque black pixels in {box}"
                for path in (sheet, Path("map-visualizer/public") / sheet):
                    with Image.open(path) as atlas:
                        cell = atlas.crop((x, 0, x + 256, 256))
                        assert cell.tobytes() == image.tobytes(), f"{path}: stale {suffix}"
        print(f"{kind}: {len(samples)} openings passed in frames and both atlases")


if __name__ == "__main__":
    check_openings()
