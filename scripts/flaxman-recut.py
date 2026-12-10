"""Cuts that have moved to the larger scan.

    python3 scripts/flaxman-recut.py [key ...]        (from the repo root; no key = all)

scripts/hero-figures.py cuts Flaxman's plates from the small scans in
app/public/art/flaxman/ (900 px wide or so). For the plates listed in
scripts/flaxman-recut/ the cut is instead made from a scan about seven times
larger (sources/flaxman-ia/, see sources/INVENTORY.md), at twice the old
plate's size and with hard edges. Each plate there has:

  <key>.json         crop of the cut in the old plate, the scale range to search,
                     and the hand corrections (scripts/flaxman-transfer.py lists
                     the kinds). Every coordinate is in OLD-PLATE pixels.
  <key>.prior.webp   the cut as hero-figures.py last made it. It decides what is
                     figure and what is ground; the new scan decides where the
                     edges and lines run.

This runs scripts/flaxman-transfer.py on each and writes the same three files
hero-figures.py writes (app/public/art/solid/<key>.webp, -480, -320); the full
one is twice the old size. hero-figures.py skips these plates.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG, OUT = f'{HERE}/flaxman-recut', f'{ROOT}/app/public/art/solid'


def save(mask, name, quality=62):            # as hero-figures.py's save()
    for suffix, width in (('', mask.width), ('-480', 480), ('-320', 320)):
        im = mask if width == mask.width else mask.resize((width, round(mask.height * width / mask.width)), Image.LANCZOS)
        Image.merge('RGBA', (Image.new('L', im.size, 255),) * 3 + (im,)).save(
            f'{OUT}/{name}{suffix}.webp', quality=quality, alpha_quality=80, method=6)
        print(f'{OUT}/{name}{suffix}.webp', im.size)


only = sys.argv[1:]
for cfgp in sorted(glob.glob(f'{CFG}/*.json')):
    key = os.path.basename(cfgp)[:-5]
    if only and key not in only:
        continue
    cfg = json.load(open(cfgp))
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, '-P', f'{HERE}/flaxman-transfer.py', f'{ROOT}/app/public/art/flaxman/{key}.png',
                        f'{CFG}/{key}.prior.webp', f'{ROOT}/sources/flaxman-ia/{key}.tif', cfgp, tmp],
                       check=True, stdout=subprocess.DEVNULL)
        print(key, next(l for l in open(f'{tmp}/report.txt') if l.startswith('final warp')).strip())
        x0, y0, x1, y1 = cfg['crop']
        save(Image.open(f'{tmp}/new-cut-2x.png').convert('L').crop((2 * x0, 2 * y0, 2 * x1, 2 * y1)), key)
