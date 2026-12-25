"""Remove only reviewed enclosed bow-background regions before the standard stitcher.

Original generated PNGs are retained in source_originals/. Re-running is safe.
Seeds are normalized source-image coordinates; clothing darkness is preserved.
"""
from pathlib import Path
import json
import shutil
from PIL import Image, ImageDraw, ImageChops

base = Path(__file__).resolve().parent
manifest = json.loads((base / 'void_seeds.json').read_text())
originals = base / 'source_originals'
originals.mkdir(exist_ok=True)
for name, seeds in manifest.items():
    source = base / 'source_renders' / name
    original = originals / name
    if not original.exists():
        shutil.copy2(source, original)
    im = Image.open(original).convert('RGBA')
    r,g,b,a = im.split()
    maximum = ImageChops.lighter(ImageChops.lighter(r,g),b)
    mask = maximum.point(lambda v: 255 if v <= 8 else 0)
    for u,v in seeds:
        point = (round(u*im.width), round(v*im.height))
        if mask.getpixel(point) == 255:
            ImageDraw.floodfill(mask, point, 128)
        elif mask.getpixel(point) != 128:
            raise ValueError(f'{name}: seed {point} is not background')
    keep = mask.point(lambda v: 0 if v == 128 else 255)
    im.putalpha(ImageChops.darker(a,keep))
    im.save(source)
    print(f'Prepared {name}')
