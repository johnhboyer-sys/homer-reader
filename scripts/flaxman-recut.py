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
                     "fade": [left, right] lets the cut run out softly over that
                     many pixels at its sides, as hero-figures.py's FADE does,
                     where the plate's frame cuts through the picture.
                     "pad": [left, top, right, bottom] adds that much white paper
                     (scan pixels) round the scan before it is registered, for a
                     plate that reaches past the scan's edge.
                     "src": "<key of another plate>" makes this a cut from that
                     plate's files (a card: part of a plate, with its own crop
                     and corrections).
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

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
Image.MAX_IMAGE_PIXELS = None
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
        src = cfg.get('src', key)
        scan = f'{ROOT}/sources/flaxman-ia/{src}.tif'
        if 'pad' in cfg:
            left, top, right, bottom = cfg['pad']
            im = Image.open(scan)
            padded = Image.new('1', (im.width + left + right, im.height + top + bottom), 1)
            padded.paste(im, (left, top))
            scan = f'{tmp}/padded.tif'
            padded.save(scan, compression='group4')
        subprocess.run([sys.executable, '-P', f'{HERE}/flaxman-transfer.py', f'{ROOT}/app/public/art/flaxman/{src}.png',
                        f'{CFG}/{key}.prior.webp', scan, cfgp, tmp],
                       check=True, stdout=subprocess.DEVNULL)
        print(key, next(l for l in open(f'{tmp}/report.txt') if l.startswith('final warp')).strip())
        x0, y0, x1, y1 = cfg['crop']
        mask = Image.open(f'{tmp}/new-cut-2x.png').convert('L').crop((2 * x0, 2 * y0, 2 * x1, 2 * y1))
        if 'fade' in cfg:
            left, right = (2 * v for v in cfg['fade'])
            ramp = [min(1, x / left if left else 1, (mask.width - 1 - x) / right if right else 1) for x in range(mask.width)]
            row = Image.frombytes('L', (mask.width, 1), bytes(round(255 * v) for v in ramp))
            mask = ImageChops.multiply(mask, row.resize(mask.size))
        save(mask, key)
