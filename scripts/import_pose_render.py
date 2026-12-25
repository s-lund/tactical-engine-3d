"""Split a reviewed generated directional panorama, then use the canonical stitcher."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('asset_dir', type=Path)
    p.add_argument('stem')
    p.add_argument('pose')
    p.add_argument('--target-height', type=int, default=210)
    args = p.parse_args()
    directory = args.asset_dir.resolve()
    if not directory.is_relative_to((ROOT / 'assets').resolve()):
        raise ValueError('Output must be inside assets')
    renders = directory / 'source_renders'
    renders.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.source, renders / f'{args.stem}_{args.pose}_directional_source.png')
    im = Image.open(args.source).convert('RGB')
    # Find empty separators near the eight equal cell boundaries, without clipping hands.
    lum = im.convert('L')
    energy = [sum(value > 24 for value in lum.crop((x, 0, x+1, im.height)).getdata()) for x in range(im.width)]
    cuts = [0]
    for n in range(1, 8):
        ideal = im.width * n / 8
        span = int(im.width / 32)
        cuts.append(min(range(int(ideal)-span, int(ideal)+span+1), key=lambda x: (energy[x], abs(x-ideal))))
    cuts.append(im.width)
    prefix = args.stem if args.pose == 'idle' else f'{args.stem}_{args.pose}'
    for i, direction in enumerate(['S', 'SW', 'W', 'NW', 'N', 'NE', 'E', 'SE']):
        im.crop((cuts[i], 0, cuts[i+1], im.height)).save(renders / f'{prefix}_{i}_{direction}.png')
    command = [sys.executable, str(ROOT / '.agents/skills/asset-creation/scripts/build_sheet.py'),
               '--stem', args.stem, '--asset-dir', str(directory), '--pose', args.pose,
               '--target-height', str(args.target_height)]
    subprocess.run(command, check=True)
    subprocess.run([sys.executable, str(ROOT / '.agents/skills/asset-creation/scripts/check_sheet.py'),
                    '--stem', args.stem, '--asset-dir', str(directory), '--pose', args.pose,
                    '--target-height', str(args.target_height)], check=True)


if __name__ == '__main__':
    main()
