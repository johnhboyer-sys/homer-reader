"""Figure silhouettes for the home page's hero, cut from Flaxman's line plates.

The hero stands the two plates on a ground set in verse (app/src/pages/
index.astro). A line drawing is see-through, so the verses would run across
the figures; this writes one filled shape per plate to lay under its lines,
which makes each group a solid thing standing in front of the ground.

Method: close the gaps in the outlines, flood the outside from the border,
keep what the flood cannot reach. One figure in the Iliad's plate (the
mourner at the right) has too broken an outline to hold the flood, so its
back is given by hand.

Needs Pillow and numpy; neither is a build dependency, and the output is
committed. Run from the repo root:

    python3 scripts/hero-figure-fills.py
"""
from PIL import Image, ImageDraw, ImageFilter
import numpy as np

ART = 'app/public/art/hero'
RADIUS = 16          # how wide a gap in an outline the fill may bridge, in px
MOURNER = [(628, 302), (634, 262), (652, 232), (682, 212), (716, 206), (742, 212),
           (752, 232), (748, 262), (736, 300), (700, 318), (660, 318)]
PLATES = {'iliad': [MOURNER], 'odyssey': []}


def fill_of(plate: Image.Image, patches: list) -> Image.Image:
    alpha = np.array(plate.convert('RGBA'))[..., 3]
    ink = Image.fromarray(((alpha > 40) * 255).astype('uint8'))
    pad = 3 * RADIUS + 4
    w, h = ink.size
    big = Image.new('L', (w + 2 * pad, h + 2 * pad), 0)
    big.paste(ink, (pad, pad))
    # Round dilation: blur, then keep anything the ink reached.
    wall = big.filter(ImageFilter.GaussianBlur(RADIUS / 2)).point(lambda v: 255 if v > 14 else 0)
    ImageDraw.floodfill(wall, (0, 0), 128)
    inside = Image.fromarray(((np.array(wall) != 128) * 255).astype('uint8'))
    # Round erosion, to take the dilation back off the outer edge.
    inside = inside.filter(ImageFilter.GaussianBlur(RADIUS / 2)).point(lambda v: 255 if v > 241 else 0)
    inside = Image.fromarray(np.maximum(np.array(inside), np.array(big)))  # never thinner than the ink
    for poly in patches:
        ImageDraw.Draw(inside).polygon([(x + pad, y + pad) for x, y in poly], fill=255)
    return inside.crop((pad, pad, pad + w, pad + h)).filter(ImageFilter.GaussianBlur(1.1))


for name, patches in PLATES.items():
    plate = Image.open(f'{ART}/{name}.webp')
    fill = fill_of(plate, patches)
    for suffix, width in (('', plate.width), ('-480', 480)):
        sized = fill if width == plate.width else fill.resize((width, round(plate.height * width / plate.width)), Image.LANCZOS)
        out = f'{ART}/{name}-fill{suffix}.webp'
        Image.merge('RGBA', (Image.new('L', sized.size, 255),) * 3 + (sized,)).save(out, quality=60, alpha_quality=70, method=6)
        print(out, sized.size)
