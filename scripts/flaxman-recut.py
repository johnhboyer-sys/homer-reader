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
                     "from": "<key>", "box": [x0, y0, x1, y1] makes this a card
                     cropped from that plate's finished full-size file (box in
                     its pixels) and sized down here; nothing else is read.
                     "weight": {"full": w, "480": w, "320": w} sets the weight of
                     the thin cut lines in each file written: "s" brings the
                     faint ones up to full strength at the engraved width; "h",
                     "c" and "d" also widen them by a quarter, a half and one
                     old-plate pixel. A size left out stays as engraved.
                     John's picks are kept apart from these settings, in
                     scripts/flaxman-weights.json, and override them. A pick
                     there may also name a second file for one place that
                     loads the same size at another weight: "480-head" (head of
                     a book), "480-phone" (list of books on a phone),
                     "full-phone" (a large header on a phone).
  <key>.prior.webp  the cut as hero-figures.py last made it. It decides what is
                     figure and what is ground; the new scan decides where the
                     edges and lines run.

This runs scripts/flaxman-transfer.py on each and writes the same three files
hero-figures.py writes (app/public/art/solid/<key>.webp, -480, -320), plus any
second file a pick names; the full one is twice the old size. hero-figures.py
skips these plates.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
Image.MAX_IMAGE_PIXELS = None
CFG, OUT = f'{HERE}/flaxman-recut', f'{ROOT}/app/public/art/solid'


WEIGHT = {'s': 0, 'h': 0.5, 'c': 1, 'd': 2}    # px of the full-size mask added to every thin line; 's' adds none
with open(f'{HERE}/flaxman-weights.json') as f:
    PICKS = json.load(f)
EXTRA = {'480-head': ('-480-head', 480), '480-phone': ('-480-phone', 480), 'full-phone': ('-phone', None)}
LO, HI = 40, 130                               # line strength (0-255) mapped to none and to full


def widen(im, n):
    while n >= 2:
        im, n = im.filter(ImageFilter.MaxFilter(3)), n - 2
    if n:                                      # one pixel: the 2 by 2 square (a shift that does not wrap round the edge)
        for dx, dy in ((1, 0), (0, 1)):
            moved = Image.new('L', im.size, 0)
            moved.paste(im.crop((0, 0, im.width - dx, im.height - dy)), (dx, dy))
            im = ImageChops.lighter(im, moved)
    return im


def thicken(mask, n, maxw=9):
    """The mask with every cut line narrower than maxw px brought to full strength, then widened by n px."""
    if n == 0.5:                               # half a pixel: the mean of none and one
        return Image.blend(thicken(mask, 0, maxw), thicken(mask, 1, maxw), 0.5)
    field = ImageChops.invert(mask)
    opened = field.filter(ImageFilter.MinFilter(maxw)).filter(ImageFilter.MaxFilter(maxw))
    lines = ImageChops.subtract(field, opened).point(lambda v: max(0, min(255, (v - LO) * 255 // (HI - LO))))
    return ImageChops.invert(ImageChops.lighter(field, widen(lines, n)))


def save(mask, name, weight, fade=None, quality=62):   # as hero-figures.py's save(), with a line weight for each file
    weight = {**weight, **PICKS.get(name, {})}
    if set(weight) - {'full', '480', '320', *EXTRA} or set(weight.values()) - set(WEIGHT):
        sys.exit(f'{name}: weight must map a file to one of {"/".join(WEIGHT)}: {weight}')
    files = [('', mask.width, 'full'), ('-480', 480, '480'), ('-320', 320, '320')]
    files += [(suffix, width or mask.width, size) for size, (suffix, width) in EXTRA.items() if size in weight]
    for suffix, width, size in files:
        im =thicken(mask, WEIGHT[weight[size]]) if size in weight else mask
        if fade:                               # after the weight, so a line inside the fade fades with the figure
            im = ImageChops.multiply(im, fade)
        if width != mask.width:
            im = im.resize((width, round(mask.height * width / mask.width)), Image.LANCZOS)
        Image.merge('RGBA', (Image.new('L', im.size, 255),) * 3 + (im,)).save(
            f'{OUT}/{name}{suffix}.webp', quality=quality, alpha_quality=80, method=6)
        print(f'{OUT}/{name}{suffix}.webp', im.size)


only = sys.argv[1:]
for cfgp in sorted(sorted(glob.glob(f'{CFG}/*.json')), key=lambda p: 'from' in json.load(open(p))):   # crops after their plates
    key = os.path.basename(cfgp)[:-5]
    if only and key not in only:
        continue
    cfg = json.load(open(cfgp))
    if 'from' in cfg:
        save(Image.open(f'{OUT}/{cfg["from"]}.webp').getchannel('A').crop(cfg['box']), key, cfg.get('weight', {}))
        continue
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
            fade = row.resize(mask.size)
        else:
            fade = None
        save(mask, key, cfg.get('weight', {}), fade)
