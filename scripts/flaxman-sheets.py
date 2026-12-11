"""The engraved sheets for the plate pages (/art/).

    python3 scripts/flaxman-sheets.py [key ...]     (from the repo root; no key = all)

For every plate in apparatus/art.json this reads its page of the London 1805
edition (sources/flaxman-ia/<key>.tif, see sources/INVENTORY.md) and writes

  app/public/art/sheets/<key>.png    the whole scan, pixel for pixel (1-bit)
  app/public/art/sheets/<key>.webp   2,600 px wide, trimmed to the printed sheet,
                                     with the scanner's black edge whitened

Needs Pillow and numpy; neither is a build dependency, and the output is
committed.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f'{ROOT}/app/public/art/sheets'
WIDTH, MARGIN, BLOCK = 2600, 160, 16


def clean(page):
    """White out the black the scanner left along some page edges: solid dark
    16 px blocks that run in from the edge of the page. The engraving and its
    lettering stand in a white margin, so none of them is reached."""
    a = np.array(page)
    rows, cols = a.shape
    pad = np.pad(a, ((0, -rows % BLOCK), (0, -cols % BLOCK)), mode='edge')
    h, w = pad.shape[0] // BLOCK, pad.shape[1] // BLOCK
    dark = (pad < 128).reshape(h, BLOCK, w, BLOCK).mean((1, 3)) > 0.5
    todo = [(y, x) for y, x in zip(*np.nonzero(dark)) if y in (0, h - 1) or x in (0, w - 1)]
    seen = set(todo)
    while todo:
        y, x = todo.pop()
        a[max(0, (y - 2) * BLOCK):(y + 3) * BLOCK, max(0, (x - 2) * BLOCK):(x + 3) * BLOCK] = 255
        for ny in range(max(0, y - 1), min(h, y + 2)):
            for nx in range(max(0, x - 1), min(w, x + 2)):
                if dark[ny, nx] and (ny, nx) not in seen:
                    seen.add((ny, nx))
                    todo.append((ny, nx))
    return a


def sheet(key):
    page = Image.open(f'{ROOT}/sources/flaxman-ia/{key}.tif')
    page.convert('1').save(f'{OUT}/{key}.png', optimize=True)
    a = clean(page.convert('L'))
    ink = a < 160
    ink[:, -300:] = False          # the facing page's gutter shows on some scans
    ink[:, :120] = False
    ys = np.where(ink.sum(1) > 3)[0]
    xs = np.where(ink.sum(0) > 3)[0]
    box = (max(0, xs[0] - MARGIN), max(0, ys[0] - MARGIN),
           min(a.shape[1], xs[-1] + MARGIN), min(a.shape[0], ys[-1] + MARGIN))
    crop = Image.fromarray(a).crop(box)
    crop.resize((WIDTH, round(crop.height * WIDTH / crop.width)), Image.LANCZOS).save(
        f'{OUT}/{key}.webp', 'WEBP', quality=80, method=6)


def main():
    with open(f'{ROOT}/apparatus/art.json') as f:
        keys = [p['file'].removesuffix('.png') for p in json.load(f)['plates']]
    os.makedirs(OUT, exist_ok=True)
    for key in sys.argv[1:] or keys:
        sheet(key)
        print(key)


if __name__ == '__main__':
    main()
