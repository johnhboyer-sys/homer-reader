"""The home page hero's two figure groups, cut from Flaxman's line plates.

The hero (app/src/pages/index.astro) stands a group from each poem on a ground
set in verse: the duel of Hector and Ajax (Iliad 7) on the plain, the Sirens
and Odysseus' ship (Odyssey 12) on the water. A line drawing is see-through,
so the verses would run across the figures. This writes, per plate:

  home-<poem>.webp            the engraved line (the plate's own ink)
  home-<poem>-fill.webp       the figures' bodies, to lay under the line
  home-odyssey-rock.webp      the Sirens' rock, whole, to lay under both
  home-odyssey-rock-top.webp  its top, the flowered meadow of Od. 12.159

each also at 480 px wide for phones. All are alpha masks; the page gives them
their colours.

Method for the bodies: thicken the ink a little to close hairline gaps, flood
the outside from the border, keep what the flood cannot reach. That also keeps
background the figures shut in between them, so each plate lists HOLES: a
point in such a gap, flooded out to the engraved lines, with an optional
outline the flood may not leave (the lines have breaks). HATCH outlines mark
Flaxman's ruled ground shading under the duel: inside them the ruled strokes
do not stop a flood, and whatever ink a hole swallows comes off the line too,
since the verses are the ground here. ERASE boxes and SHORE take off ink
outright: Flaxman's shore line runs on to the ship, and the rock has its own
edge. The rock is drawn here, not traced: MEADOW is its top, and the face
below is the same outline dropped by FACE pixels. It reaches past the plate's
left and bottom edges, so the Odyssey's masks are all padded by PAD.

Needs Pillow and numpy; neither is a build dependency, and the output is
committed. Run from the repo root:

    python3 scripts/hero-figures.py [--preview <dir>]
"""
import sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

OUT = 'app/public/art/hero'
RADIUS = 3

# Outlines are in the plate's own pixels (900 wide).
GAP = [(214, 203), (246, 203), (246, 177), (262, 177), (292, 180), (296, 240), (302, 262), (300, 272),
       (284, 278), (257, 303), (256, 326), (266, 331), (237, 398), (240, 407), (201, 409.5), (199, 388),
       (190, 330), (197, 300), (198, 262), (206, 247), (212, 225)]
STEP = [(266, 413), (316, 354), (340, 379), (366, 401), (349, 421), (341, 440), (335, 492), (333, 499),
        (323, 515), (186, 515), (184, 480), (172, 476), (200, 455.5), (232, 433), (240, 429), (261, 423)]
HEM = [(30, 515), (30, 482), (58, 452), (60, 459), (86, 471), (114, 470), (114, 481), (131, 482),
       (146, 489), (151, 494), (152, 515)]
UNDER_AJAX = [(511, 350), (540, 381), (569, 406), (555, 431), (553, 470), (548, 492), (544, 499), (540, 515),
              (375, 515), (369, 500), (371, 489), (397, 460), (410, 450), (420, 424), (427, 420), (450, 397),
              (475, 375), (500, 355)]
CROOK = [(483, 135), (506, 104), (512, 104), (552, 127), (538, 136), (532, 143), (531, 160), (533, 172),
         (521, 165), (507, 159), (499, 151)]

UNDER_SHIELDS = [(346, 284), (400, 316), (440, 298), (460, 326), (445, 344), (437, 355), (425, 372), (416, 392),
                 (413, 403), (403, 403), (397, 382), (389, 372), (377, 348), (362, 330), (360, 320), (338, 308), (338, 296)]
# The Sirens: between the first two; inside the piper's arm, under her flute; between her arm and the third.
BETWEEN = [(221, 152), (246, 146), (240, 250), (222, 250)]
PIPER = [(289, 116), (312, 113), (336, 134), (352, 150), (352, 170), (344, 182), (338, 200), (308, 204),
         (303, 190), (298, 162), (293, 144), (290, 130)]
LAP = [(338, 202), (356, 180), (364, 172), (398, 196), (408, 190), (402, 215), (404, 254), (380, 254),
       (350, 250), (322, 244), (312, 234)]

PLATES = {
    'iliad': {
        'src': 'app/public/art/flaxman/iliad-book-07.png',
        'erase': [(188, 497, 320, 515)],   # the last ruled lines, too close together to pick out
        'hatch': [GAP, STEP, HEM, UNDER_AJAX],
        'holes': [((400, 120), None),        # under the crossed staffs
                  ((225, 330), GAP),         # between the herald and Hector
                  ((290, 400), STEP), ((191, 495), STEP),
                  ((90, 497), HEM),
                  ((460, 440), UNDER_AJAX),
                  ((510, 130), CROOK),       # inside Ajax's raised arm
                  ((400, 340), UNDER_SHIELDS)],
    },
    'odyssey': {
        'src': 'app/public/art/hero/odyssey.webp',
        'hatch': [],
        'holes': [((232, 200), BETWEEN), ((325, 150), PIPER), ((370, 215), LAP)],
        # the far shore, a ruled line out to the ship; a skull the plate's edge cuts in half
        'erase': [(602, 349, 712, 358), (0, 392, 62, 470)],
        'shore': [(283, 470), (282, 455), (290, 442), (307, 445), (350, 455), (400, 465), (415, 462), (410, 448),
                  (420, 439), (440, 438), (473, 448), (517, 458), (540, 458), (565, 448), (562, 437), (583, 432),
                  (640, 438), (703, 435), (730, 427), (733, 419)],
        'meadow': [(-34, 336), (-26, 292), (-4, 262), (40, 252), (110, 246), (560, 332), (626, 350), (650, 368),
                   (644, 390), (618, 404), (606, 428), (584, 446), (552, 450), (520, 462), (478, 456), (452, 440),
                   (424, 446), (410, 466), (380, 470), (340, 458), (306, 452), (290, 462), (280, 482), (240, 494),
                   (190, 488), (150, 502), (80, 498), (30, 488), (-8, 492), (-30, 462), (-24, 420), (-38, 380)],
    },
}
PAD = (40, 44)     # left, bottom: room for the rock beyond the plate
FACE = 24          # height of the rock's face


def runs(mask: np.ndarray, length: int, axis: int) -> np.ndarray:
    """Pixels of `mask` that lie in a straight run of at least `length` along `axis`."""
    win = sliding_window_view(mask, length, axis=axis).all(axis=-1)
    out = np.zeros_like(mask)
    for k in range(length):
        if axis == 1:
            out[:, k:k + win.shape[1]] |= win
        else:
            out[k:k + win.shape[0], :] |= win
    return out


def as_img(mask: np.ndarray) -> Image.Image:
    return Image.fromarray((mask * 255).astype('uint8')).copy()   # a copy: fromarray's image cannot be drawn on


def grow(mask: np.ndarray, px: int) -> np.ndarray:
    return np.array(as_img(mask).filter(ImageFilter.MaxFilter(2 * px + 1))) > 0


def shrink(mask: np.ndarray, px: int) -> np.ndarray:
    return np.array(as_img(mask).filter(ImageFilter.MinFilter(2 * px + 1))) > 0


def outline(shape, poly) -> np.ndarray:
    im = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon(poly, fill=255)
    return np.array(im) > 0


def cut(alpha: np.ndarray, hatch, holes, erase, shore=()):
    """(line, fill): the plate's ink without the ground shading, and the figures' bodies."""
    h, w = alpha.shape
    ink = alpha > 40
    pad = 3 * RADIUS + 4
    rubbed = np.zeros_like(ink)
    for x0, y0, x1, y1 in erase:
        rubbed[y0:y1, x0:x1] = True
    if shore:
        band = Image.new('L', (w, h), 0)
        ImageDraw.Draw(band).line(list(shore), fill=255, width=13, joint='curve')
        rubbed |= np.array(band) > 0
    big = np.zeros((h + 2 * pad, w + 2 * pad), dtype=bool)
    big[pad:pad + h, pad:pad + w] = ink
    # Round dilation: blur, then keep anything the ink reached.
    wall = as_img(big).filter(ImageFilter.GaussianBlur(RADIUS / 2)).point(lambda v: 255 if v > 14 else 0)
    ImageDraw.floodfill(wall, (0, 0), 128)
    inside = np.array(wall) != 128
    # Round erosion, to take the dilation back off the outer edge.
    inside = np.array(as_img(inside).filter(ImageFilter.GaussianBlur(RADIUS / 2)).point(lambda v: 255 if v > 241 else 0)) > 0
    inside = inside[pad:pad + h, pad:pad + w]

    # Ruled strokes: long level runs of ink no more than a few pixels tall.
    ruled = np.zeros_like(ink)
    for poly in hatch:
        ruled |= outline(ink.shape, poly)
    stroke = runs(ink, 9, axis=1) & ~runs(ink, 5, axis=0) & ruled
    # Not the last few pixels of a stroke: where it runs into a contour, the contour must hold.
    core = np.zeros_like(stroke)
    core[:, 3:-3] = sliding_window_view(stroke, 7, axis=1).all(axis=-1)
    stroke = core
    thin = np.array(as_img(ink & ~stroke).filter(ImageFilter.GaussianBlur(1.2))) > 20

    gone = np.zeros_like(ink)
    for (x, y), poly in holes:
        stop = thin | ~outline(ink.shape, poly) if poly else thin
        if stop[y, x]:
            raise SystemExit(f'hole {x},{y} starts on a line')
        im = as_img(stop)
        ImageDraw.floodfill(im, (x, y), 128)
        gone |= np.array(im) == 128
    # A hole takes with it the ink it surrounds: shading, and the ends of ruled lines.
    swallowed = shrink(grow(gone, 4), 4) | rubbed
    line = alpha.copy()
    line[swallowed] = 0
    fill = (inside & ~grow(swallowed, 1)) | (line > 40)
    return line, fill


def rock(size, poly):
    """(whole, top): the rock and its top, as masks on the padded canvas."""
    def shape(dy):
        im = Image.new('L', size, 0)
        ImageDraw.Draw(im).polygon([(x + PAD[0], y + dy) for x, y in poly], fill=255)
        # Soften the hand-drawn corners into a shoreline.
        return np.array(im.filter(ImageFilter.GaussianBlur(3))) > 127
    top = shape(0)
    whole = top.copy()
    for dy in range(1, FACE + 1):
        whole[dy:] |= top[:-dy]
    soft = lambda m: as_img(m).filter(ImageFilter.GaussianBlur(1.0))
    return soft(whole), soft(top)


def padded(im: Image.Image) -> Image.Image:
    out = Image.new('L', (im.width + PAD[0], im.height + PAD[1]), 0)
    out.paste(im, (PAD[0], 0))
    return out


def save(mask: Image.Image, name: str, quality=62):
    full = mask
    for suffix, width in (('', full.width), ('-480', 480)):
        im = full if width == full.width else full.resize((width, round(full.height * width / full.width)), Image.LANCZOS)
        Image.merge('RGBA', (Image.new('L', im.size, 255),) * 3 + (im,)).save(
            f'{OUT}/{name}{suffix}.webp', quality=quality, alpha_quality=80, method=6)
        print(f'{OUT}/{name}{suffix}.webp', im.size)


preview = sys.argv[sys.argv.index('--preview') + 1] if '--preview' in sys.argv else None
for poem, cfg in PLATES.items():
    alpha = np.array(Image.open(cfg['src']).convert('RGBA'))[..., 3]
    ink, body = cut(alpha, cfg['hatch'], cfg['holes'], cfg['erase'], cfg.get('shore', ()))
    line = Image.fromarray(ink)
    fill = as_img(body).filter(ImageFilter.GaussianBlur(1.0))
    whole = top = None
    if 'meadow' in cfg:
        line, fill = padded(line), padded(fill)
        whole, top = rock(line.size, cfg['meadow'])
        save(whole, f'home-{poem}-rock')
        save(top, f'home-{poem}-rock-top')
    save(line, f'home-{poem}', quality=72)
    save(fill, f'home-{poem}-fill')
    if preview:
        w, h = line.size
        p = Image.new('RGB', (w, h), (70, 110, 190))
        if whole:
            p.paste((120, 104, 96), mask=whole)
            p.paste((214, 190, 150), mask=top)
        p.paste((12, 10, 18), mask=fill)
        p.paste((250, 240, 220), mask=line)
        p.save(f'{preview}/{poem}.png')
        p.resize((w * 2, h * 2), Image.LANCZOS).save(f'{preview}/{poem}-2x.png')
