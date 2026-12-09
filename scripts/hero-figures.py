"""The hero figure groups, cut from Flaxman's line plates.

The poems' heroes (the home page, /start/, the poem indexes, the landing
pages, the poem cards) are fields of flat colour, wine for the Iliad and sea
for the Odyssey, with a group from each poem set on its field as a solid
shape: the duel of Hector and Ajax (Iliad 7), the Sirens
and Odysseus' ship (Odyssey 12). A line drawing has no body, so this writes,
per plate, <poem>-figure.webp: the figures as solid shapes, the engraved
lines inside them cut clean through so the field shows as the line, and every
loose line of the plate (staffs, the shore, flowers, the ship) kept as it is.
Each is also written 480 and 320 px wide for phones and the cards. They are alpha masks; the page
gives them their colour.

Method for the bodies: thicken the ink a little to close hairline gaps, flood
the outside from the border, keep what the flood cannot reach. That also keeps
background the figures shut in between them, so each plate lists HOLES: a
point in such a gap, flooded out to the engraved lines, with an optional
outline the flood may not leave (the lines have breaks). HATCH outlines mark
Flaxman's ruled ground shading under the duel: inside them the ruled strokes
do not stop a flood, and whatever ink a hole swallows comes off the plate too.
ERASE boxes and outlines take off ink outright; FAINT, OPEN, FILL and CLOSE
are the hand tools for a plate the flood cannot read (see cut()). Ink that touches no body is plate dirt and
is dropped, except below LOOSE, where the Sirens' flowers and bones lie apart
on the shore; there a mark goes only if it is smaller than SPECK pixels. FADE lets the Sirens' plate run out softly at its sides, where
the scan's frame cuts the shore and the ship.

Needs Pillow and numpy; neither is a build dependency, and the output is
committed. Run from the repo root:

    python3 scripts/hero-figures.py [--only <name>,<name>] [--preview <dir>] [--out <dir>]
"""
import sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

OUT = 'app/public/art/hero'
RADIUS = 3
SPECK = 30
FAINT = 165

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

# The chariot of Achilles (Iliad 22). The dust is ruled shading with a ragged edge.
DUST = [(184, 266), (250, 214), (335, 222), (400, 290), (372, 300), (350, 335), (332, 350), (250, 352),
        (205, 360), (150, 366), (112, 370), (102, 354), (124, 337), (144, 302)]
# The flying figure's torso, thigh and lifted leg: outlined in dashes.
FLYER = [(240, 213), (236, 188), (215, 192), (190, 200), (160, 212), (130, 226), (108, 244), (99, 276), (72, 266), (42, 257),
         (31, 252), (22, 252), (9, 263), (9, 268), (15, 270), (34, 268), (60, 282), (100, 300), (120, 292),
         (150, 272), (185, 249), (205, 237), (231, 220)]
# Her far leg, down to the foot.
FAR_LEG = [(178, 258), (150, 276), (122, 296), (103, 304), (112, 311), (100, 330), (88, 347), (73, 362), (64, 373),
           (70, 392), (79, 390), (98, 349), (117, 331), (137, 298), (178, 262)]
# Between the spokes, below the chariot's floor: the near wheel (three), the far wheel (two).
WHEELS = [[(553, 352), (586, 357), (583, 370), (577.5, 380), (569, 390), (563.5, 394), (561.5, 394.5), (552, 360)],
          [(541.5, 360), (552, 398.5), (546, 400), (540, 400.4), (528, 397.8), (519, 393), (515, 390), (513.7, 388.3),
           (541, 358.5)],
          [(533, 349), (497.5, 345.5), (497.8, 360), (501, 370), (505.5, 379), (506.3, 381.7), (534.5, 351)],
          [(421, 346), (449, 346), (447, 352), (439.5, 379), (438.5, 380), (430, 372), (423, 360), (420, 350)],
          [(459, 347), (446, 385), (455, 387), (465, 387.5), (475, 386), (481, 383.5), (463, 346.5)]]
# The shading under Hector's legs, behind the far wheel.
UNDER_HECTOR = [(356, 340), (396, 318), (399, 336), (398, 345), (401, 360), (408, 375), (418, 387), (424, 391),
                (376, 391), (372, 375), (366, 358)]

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
        'src': 'app/public/art/flaxman/odyssey-book-12.png',
        'hatch': [],
        'holes': [((232, 200), BETWEEN), ((325, 150), PIPER), ((370, 215), LAP)],
        # the far shore, a ruled line out to the ship; a skull the plate's edge cuts in half
        'erase': [(602, 349, 712, 358), (0, 392, 62, 470)],
        'loose': 150,
        'fade': (30, 20),
    },
    # The other heroes' plates, one each.
    'iliad-chariot': {
        'src': 'app/public/art/flaxman/iliad-book-22.png',
        'faint': [DUST, [(598, 330), (612, 300), (650, 300), (655, 380), (600, 386)]],   # and the shadow under the horses
        'fill': [FLYER, FAR_LEG],
        'open': WHEELS + [UNDER_HECTOR],
    },
    'iliad-patroclus': {'src': 'app/public/art/flaxman/iliad-book-17.png'},
    'iliad-ships': {'src': 'app/public/art/flaxman/iliad-book-11.png'},
    'iliad-achilles': {'src': 'app/public/art/flaxman/iliad-book-01.png'},
    'odyssey-bow': {'src': 'app/public/art/flaxman/odyssey-book-22.png'},
    'odyssey-argos': {
        'src': 'app/public/art/flaxman/odyssey-book-17.png',
        # the ruled floor: left of the cloak; between the legs and the staff; between the staff and the dog
        'faint': [[(0, 335), (224, 335), (224, 400), (232, 408), (250, 416), (281, 418), (285, 440), (0, 440)],
                  [(355, 352), (398, 352), (408, 432), (355, 432)],
                  [(414, 360), (552, 360), (552, 366), (515, 396), (494, 412), (470, 430), (420, 440)]],
        # the dark ruled strokes under the feet, the staff's tip and the dog
        'erase': [(130, 493, 289, 522),
                  [(352, 502.5), (398, 501.5), (399.5, 500), (400.5, 493.5), (419, 493.5), (422, 497.5), (432, 499.5),
                   (436, 493), (442, 486), (450, 484), (531, 484), (531, 502), (545, 504), (545, 522), (367, 522),
                   (367, 520), (369, 513), (368.5, 508.5), (360, 506.5), (352, 503.5)],
                  (376, 460, 408, 473),   # two strokes left of the staff, by the far hind paw
                  # a ruled stroke just under the dog's belly
                  [(505, 457.5), (530, 457.3), (538, 456.3), (546, 455.3), (552, 456.3), (560, 455.5), (566, 455.5),
                   (566, 463), (505, 463)],
                  # the fan of ruled strokes beyond the dog's head
                  [(801.5, 405.5), (830, 388), (885, 385), (885, 445), (845, 446), (839.5, 439.5), (833.5, 434), (828, 424),
                   (822, 416.5), (812, 409), (803, 408)]],
        'holes': [((380, 440), None)],   # between his legs and the staff
        'fill': [[(360, 42), (372, 33), (385, 31.5), (396, 34), (404, 41), (408.5, 50), (409.5, 60), (406, 70), (400, 77),
                  (392, 78.5), (385, 75), (375, 70), (362, 60)],   # Odysseus' head
                 [(312.5, 0), (319, 0), (321, 9), (323.5, 13), (324, 25), (329, 29), (331.5, 28.5), (332.5, 35), (331, 40),
                  (334, 55), (336.5, 61), (328, 62), (324.5, 50), (319.5, 31), (315.5, 15)]],   # the top of the staff
        'crop': (214, 0, 852, 522),
    },
    'odyssey-mentor': {
        'src': 'app/public/art/flaxman/odyssey-book-03.png',
        'holes': [((395, 420), [(372, 300), (425, 300), (430, 440), (445, 446), (430, 460), (366, 460)]),    # between Mentor's staff and his cloak
                  ((500, 450), None),    # between Mentor's legs
                  ((612, 420), None),    # between Telemachus' spear and his back leg
                  ((700, 440), None)],   # between Telemachus' legs
        'fill': [[(465.5, 30), (473, 30), (464, 73), (456.5, 73)]],   # Mentor's staff below the knob
        'open': [[(641.5, 123.5), (643.5, 123), (653.5, 135.5), (647.5, 146.5), (639.5, 146.5)],   # under Telemachus' chin
                 [(617, 320), (618.5, 320), (618.5, 346), (616.5, 346)]],   # his spear and the drapery
        'crop': (342, 0, 860, 485),   # the town and the empty left half go
    },
    'odyssey-bard': {'src': 'app/public/art/flaxman/odyssey-book-08.png'},
}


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


def strokes(ink: np.ndarray, where: np.ndarray, length: int) -> np.ndarray:
    """Ruled strokes inside `where`: level runs of ink at least `length` long and only a few pixels tall."""
    return runs(ink, length, axis=1) & ~runs(ink, 5, axis=0) & where


def cut(alpha: np.ndarray, hatch=(), holes=(), erase=(), faint=(), close=(), open=(), fill=()):
    """(line, body): the plate's ink without the ground shading, and the figures' bodies."""
    h, w = alpha.shape
    rubbed = np.zeros(alpha.shape, dtype=bool)
    for box in erase:
        if len(box) == 4 and not isinstance(box[0], tuple):
            x0, y0, x1, y1 = box
            rubbed[y0:y1, x0:x1] = True
        else:
            rubbed |= outline(alpha.shape, box)
    # FAINT outlines: ruled shading (dust, a floor, a sky) is engraved lighter
    # than the contours. Inside these, ink goes unless it is dark at its core.
    core = np.array(Image.fromarray(alpha).filter(ImageFilter.MaxFilter(3)))
    for poly in faint:
        rubbed |= (core < FAINT) & outline(alpha.shape, poly)
    # OPEN outlines: background by hand, where shading too dark to lift fills
    # a shut-in gap (between the spokes of a wheel).
    opened = np.zeros(alpha.shape, dtype=bool)
    for poly in open:
        opened |= outline(alpha.shape, poly)
    rubbed |= opened
    alpha = np.where(rubbed, 0, alpha).astype(alpha.dtype)
    ink = alpha > 40
    pad = 3 * RADIUS + 4
    big = np.zeros((h + 2 * pad, w + 2 * pad), dtype=bool)
    big[pad:pad + h, pad:pad + w] = ink
    if close:
        # CLOSE: strokes laid over breaks in a contour, for the flood only. Flaxman
        # lets a far limb's outline trail off into dashes; a body needs it shut.
        shut = as_img(big)
        for path in close:
            ImageDraw.Draw(shut).line([(x + pad, y + pad) for x, y in path], fill=255, width=2)
        big = np.array(shut) > 0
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
    stroke = strokes(ink, ruled, 9)
    # Not the last few pixels of a stroke: where it runs into a contour, the contour must hold.
    core = np.zeros_like(stroke)
    core[:, 3:-3] = sliding_window_view(stroke, 7, axis=1).all(axis=-1)
    stroke = core
    thin = np.array(as_img(ink & ~stroke).filter(ImageFilter.GaussianBlur(1.2))) > 20

    gone = np.zeros_like(ink)
    for (x, y), poly in holes:
        stop = thin | ~outline(ink.shape, poly) if poly else thin
        if stop[y, x]:
            # On a line: start from the nearest clear spot within a few pixels.
            near = [(abs(dx) + abs(dy), x + dx, y + dy) for dx in range(-6, 7) for dy in range(-6, 7)
                    if 0 <= y + dy < h and 0 <= x + dx < w and not stop[y + dy, x + dx]]
            if not near:
                raise SystemExit(f'hole {x},{y} starts on a line')
            _, x, y = min(near)
        im = as_img(stop)
        ImageDraw.floodfill(im, (x, y), 128)
        gone |= np.array(im) == 128
    # A hole takes with it the ink it surrounds: shading, and the ends of ruled lines.
    swallowed = shrink(grow(gone, 4), 4)
    line = alpha.copy()
    line[swallowed] = 0
    body = inside & ~grow(swallowed, 1) & ~opened
    # FILL outlines: a body by hand, drawn just inside its contour, where the
    # contour is too broken to hold a flood.
    for poly in fill:
        body |= outline(alpha.shape, poly)
    return line, body


def attached(ink: np.ndarray, seed: np.ndarray) -> np.ndarray:
    """The ink joined to `seed` through ink."""
    kept = seed & ink
    while True:
        more = grow(kept, 2) & ink
        if (more == kept).all():
            return kept
        kept = more


def marks(ink: np.ndarray, least: int) -> np.ndarray:
    """The ink in joined marks of at least `least` pixels."""
    h, w = ink.shape
    seen = np.zeros_like(ink)
    out = np.zeros_like(ink)
    for y0, x0 in zip(*np.nonzero(ink)):
        if seen[y0, x0]:
            continue
        seen[y0, x0] = True
        todo, mark = [(y0, x0)], []
        while todo:
            y, x = todo.pop()
            mark.append((y, x))
            for ny in range(max(y - 1, 0), min(y + 2, h)):
                for nx in range(max(x - 1, 0), min(x + 2, w)):
                    if ink[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        todo.append((ny, nx))
        if len(mark) >= least:
            ys, xs = zip(*mark)
            out[ys, xs] = True
    return out


def save(mask: Image.Image, name: str, quality=62):
    full = mask
    for suffix, width in (('', full.width), ('-480', 480), ('-320', 320)):
        im = full if width == full.width else full.resize((width, round(full.height * width / full.width)), Image.LANCZOS)
        Image.merge('RGBA', (Image.new('L', im.size, 255),) * 3 + (im,)).save(
            f'{OUT}/{name}{suffix}.webp', quality=quality, alpha_quality=80, method=6)
        print(f'{OUT}/{name}{suffix}.webp', im.size)


def regions(body: np.ndarray, ink: np.ndarray, least=350):
    """Shut-in areas of a cut, largest first, as (x, y, size): where to look for background kept by mistake."""
    free = as_img(body & ~grow(ink, 1)).point(lambda v: 255 if v else 0)
    found = []
    arr = np.array(free)
    for y in range(4, arr.shape[0], 6):
        for x in range(4, arr.shape[1], 6):
            if arr[y, x] == 255:
                ImageDraw.floodfill(free, (x, y), 100)
                now = np.array(free)
                area = (now == 100)
                if area.sum() >= least:
                    ys, xs = np.nonzero(area)
                    k = len(ys) // 2
                    found.append((int(xs[k]), int(ys[k]), int(area.sum())))
                now[area] = 0
                free = Image.fromarray(now).copy()
                arr = now
    return sorted(found, key=lambda r: -r[2])


args = sys.argv[1:]
preview = args[args.index('--preview') + 1] if '--preview' in args else None
only = args[args.index('--only') + 1].split(',') if '--only' in args else None
if '--out' in args:
    OUT = args[args.index('--out') + 1]
for name, cfg in PLATES.items():
    if only and name not in only:
        continue
    alpha = np.array(Image.open(cfg['src']).convert('RGBA'))[..., 3]
    line, body = cut(alpha, **{k: cfg[k] for k in ('hatch', 'holes', 'erase', 'faint', 'close', 'open', 'fill') if k in cfg})
    ink = line > 40
    solid = shrink(body, 3)                      # the bodies without the loose lines
    keep = attached(ink | body, solid)
    if 'loose' in cfg:
        below = np.zeros_like(ink)
        below[cfg['loose']:] = True
        keep |= marks(ink & below, SPECK)
    near = grow(solid, 4)                        # a body and the contour round it
    flesh = np.array(as_img(shrink(body, 1)).filter(ImageFilter.GaussianBlur(0.8)), dtype=float)
    figure = np.maximum(flesh * (1 - line / 255.0) * near, line * ~near) * grow(keep, 1)
    x0, y0, x1, y1 = cfg.get('crop', (0, 0, alpha.shape[1], alpha.shape[0]))
    figure = figure[y0:y1, x0:x1]
    if 'fade' in cfg:
        left, right = cfg['fade']
        ramp = np.ones(figure.shape[1])
        if left:
            ramp[:left] = np.linspace(0, 1, left)
        if right:
            ramp[-right:] = np.linspace(1, 0, right)
        figure = figure * ramp
    figure = Image.fromarray(figure.astype('uint8'))
    save(figure, f'{name}-figure', quality=74)
    if preview:
        # The cut on its field at twice the size, with the plate's own
        # coordinates along a grid and the shut-in areas numbered by size.
        field = (34, 86, 122) if 'odyssey' in cfg['src'] else (98, 28, 53)
        w, h = figure.size
        p = Image.new('RGB', (w, h), field)
        p.paste((246, 240, 228), mask=figure)
        p.save(f'{preview}/{name}.png')
        p = p.resize((w * 2, h * 2), Image.LANCZOS)
        d = ImageDraw.Draw(p)
        for gx in range((x0 // 50 + 1) * 50, x1, 50):
            d.line([((gx - x0) * 2, 0), ((gx - x0) * 2, h * 2)], fill=(255, 210, 0) if gx % 100 == 0 else (150, 130, 60), width=1)
            if gx % 100 == 0:
                d.text(((gx - x0) * 2 + 3, 2), str(gx), fill=(255, 230, 0))
        for gy in range((y0 // 50 + 1) * 50, y1, 50):
            d.line([(0, (gy - y0) * 2), (w * 2, (gy - y0) * 2)], fill=(255, 210, 0) if gy % 100 == 0 else (150, 130, 60), width=1)
            if gy % 100 == 0:
                d.text((3, (gy - y0) * 2 + 2), str(gy), fill=(255, 230, 0))
        for i, (rx, ry, size) in enumerate(regions(body, ink)[:40]):
            print(f'  {name} area {i}: ({rx}, {ry}) {size}px')
            d.text(((rx - x0) * 2 - 6, (ry - y0) * 2 - 6), str(i), fill=(230, 0, 60))
        p.save(f'{preview}/{name}-grid.png')
