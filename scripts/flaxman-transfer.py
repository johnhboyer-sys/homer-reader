"""Move a finished cut onto a better scan of the same design.

    python3 -P transfer.py PLATE CUT SCAN CONFIG OUTDIR [--reuse]

PLATE   the current plate (RGBA, alpha = ink), the frame every coordinate is in
CUT     the current cut (RGBA, mask = alpha), a crop of PLATE given in CONFIG
SCAN    the new scan (any mode; dark = ink)
CONFIG  JSON, all coordinates in PLATE px:
          crop     x0,y0,x1,y1 of CUT in PLATE
          scales   lo,hi,step to search
          gap      2x px the new lines are thickened by when splitting the paper (default 0; 1 for a
                   1-bit scan whose fine lines break up)
          scratch  [{box, sides, close}]: areas the cut never covered, cut from nothing (see scratch())
          solid    [polygon]: figure. The new lines inside still show as cut lines.
          ground   [polygon]: the PAPER inside is ground; lines are left to the composition, so the
                   polygon need only reach the middle of a bounding line, and a contour keeps its edge.
          open     [polygon]: nothing cream inside; the polygon's own straight edge is the edge.
          strap    [{pts, w, round?}]: a solid strap w wide along the polyline pts, straight-edged,
                   antialiased by supersampling only. It paints the field and thin things, never over the
                   cut lines of a wide body, so its ends may run into the figure that holds it.
          lines    [polygon]: ground, the engraved lines inside it drawn as cream lines (a thing held out
                   into the field and drawn in outline, which the old cut kept as lines).
          plain    [polygon]: flat cream, painted over everything, cut lines included (a broken faint line
                   that reads as holes in a figure).
        Polygons are lists of [x, y]. Order: solid, ground, open (before composing), then open again,
        lines, strap and plain on the composed cut. Any other key (a "note") is ignored.
OUTDIR  plate-2x.png, new-cut-2x.png, field.json, report.txt (its first line is the command)
--reuse take the registration from OUTDIR's field.npy/field.json (to try corrections quickly)

Steps: register (scale+shift search, affine fit, smooth warp from a grid of
local shifts), resample the scan at twice PLATE's size, split its paper into
the areas its lines enclose, give each area the cut's answer, compose the mask
as scripts/hero-figures.py does (radii doubled) but with hard edges, cut the
scratch boxes by the plain rule, apply the hand corrections. Only numpy and PIL.
"""
import json
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

Image.MAX_IMAGE_PIXELS = None
F = 2            # output scale against PLATE
INK = 0.5        # new-scan ink threshold (antialiased alpha)
WALL = 0.3       # a line, for splitting the paper into areas: lower than INK, as a 1-bit scan's fine lines break up
SCRAP = 80       # a piece of figure under this many 2x px cut out of an open area by the old edge alone is ground
SPECK = 60       # an enclosed paper area under this many 2x px, with figure all round it, is figure (between fingers)
HATCH = 2        # 2x px: paper between strokes closer than twice this, solid in the old cut, is figure (hatched edges)
INLET = 3        # PLATE px: notches in a figure's edge narrower than twice this, solid in the old cut, are figure
SPOT = 200       # an area is clear when its minority, away from the lines, is under this many 2x px
POCKET = 400     # paper areas smaller than this (2x px) are pockets: see vote()
BAND = 2         # PLATE px either side of the old edge where the old cut is not trusted (the misfit)
LEAN = 0.4       # a closed area is figure from this share up: a near tie goes to the figure (limbs are never lost)


# ---------------------------------------------------------------- helpers
def as_img(m):
    return Image.fromarray((m * 255).astype('uint8'))


def grow(m, px):
    return np.array(as_img(m).filter(ImageFilter.MaxFilter(2 * px + 1))) > 0


def shrink(m, px):
    return np.array(as_img(m).filter(ImageFilter.MinFilter(2 * px + 1))) > 0


def blur(x, r):
    return np.array(Image.fromarray(np.clip(x * 255, 0, 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)), float) / 255


def label(mask, eight=False):
    """Connected components of True pixels (4- or 8-connected). Returns (labels, count); 0 = background."""
    h, w = mask.shape
    m = np.zeros((h, w + 2), np.int8)
    m[:, 1:-1] = mask
    d = np.diff(m, axis=1)
    rs, s = np.nonzero(d == 1)
    _, e = np.nonzero(d == -1)
    n = len(rs)
    ptr = np.searchsorted(rs, np.arange(h + 1))
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    k = 1 if eight else 0
    for y in range(h - 1):
        a0, a1, b0, b1 = ptr[y], ptr[y + 1], ptr[y + 1], ptr[y + 2]
        if a0 == a1 or b0 == b1:
            continue
        sb, eb = s[b0:b1], e[b0:b1]
        lo = np.searchsorted(eb + k, s[a0:a1], side='right')      # first b with e_b + k > s_a
        hi = np.searchsorted(sb - k, e[a0:a1], side='left')       # b with s_b - k < e_a
        for i in np.nonzero(hi > lo)[0]:
            ra = find(a0 + i)
            for j in range(b0 + lo[i], b0 + hi[i]):
                rb = find(j)
                if ra != rb:
                    parent[rb] = ra
    roots = np.array([find(i) for i in range(n)])
    _, comp = np.unique(roots, return_inverse=True)
    comp = comp + 1
    delta = np.zeros(h * w + 1, np.int64)
    flat = rs * w
    np.add.at(delta, flat + s, comp)
    np.add.at(delta, flat + e, -comp)
    return np.cumsum(delta[:-1]).reshape(h, w), int(comp.max()) if n else 0


def spread(lab, free, steps):
    """Labels carried into the unlabelled `free` pixels a 4-step at a time (the first to arrive keeps it)."""
    lab = lab.copy()
    for _ in range(steps):
        todo = free & (lab == 0)
        if not todo.any():
            break
        got = np.zeros_like(lab)
        for a, b in (((slice(1, None),), (slice(None, -1),)), ((slice(None, -1),), (slice(1, None),)),
                     ((slice(None), slice(1, None)), (slice(None), slice(None, -1))),
                     ((slice(None), slice(None, -1)), (slice(None), slice(1, None)))):
            g = got[a]
            np.copyto(g, lab[b], where=(g == 0))
        lab[todo] = got[todo]
    return lab


def areas(P, gap):
    """The paper of P split into the areas its lines enclose. Lines are taken at WALL and thickened by `gap`
    2x px so the breaks of a 1-bit scan's fine lines hold; the paper under that thickening then goes to the
    area that reaches it first. Returns (labels, count) on the paper (P <= INK); 0 elsewhere."""
    wall = P > WALL
    if gap:
        wall = grow(wall, gap)
    lab, n = label(~wall)
    paper = P <= INK
    lab = spread(lab * paper, paper, 3 * gap + 3)
    if gap:     # paper specks the thickening shut in completely: the nearest area across the ink
        near = spread(lab, np.ones_like(paper), 4 * gap + 4)
        lab = np.where(paper & (lab == 0), near, lab)
    return lab, n


def sides(fig, gnd, ink, steps=8):
    """Each ink pixel goes to the figure or the ground paper, whichever reaches it first through the ink (ties to
    the figure). Returns the figure paper with its share of the ink."""
    f, g = fig.copy(), gnd.copy()
    for _ in range(steps):
        nf = cross(f) & ink & ~f & ~g
        ng = cross(g) & ink & ~f & ~g & ~nf
        if not nf.any() and not ng.any():
            break
        f |= nf
        g |= ng
    return f


def shapes(size, items, kind):
    """Coverage (0..1) at 2x of polygons or strap polylines given in PLATE px, drawn at 4x and boxed down, so
    an edge is straight and antialiased by supersampling only. kind 'poly': items are point lists;
    'strap': items are {pts, w}, w the strap's full width in PLATE px."""
    W, H = size
    S = 4 * F
    out = np.zeros((H, W))
    for it in items:
        pts = it['pts'] if kind == 'strap' else it
        pad = (it['w'] if kind == 'strap' else 0) + 2
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        bx0, by0 = max(int(min(xs) - pad), 0), max(int(min(ys) - pad), 0)
        bx1, by1 = min(int(max(xs) + pad) + 1, W // F), min(int(max(ys) + pad) + 1, H // F)
        if bx1 <= bx0 or by1 <= by0:
            continue
        im = Image.new('L', ((bx1 - bx0) * S, (by1 - by0) * S), 0)
        d = ImageDraw.Draw(im)
        big = [((x - bx0) * S, (y - by0) * S) for x, y in pts]
        if kind == 'strap':
            w = it['w'] * S
            d.line(big, fill=255, width=max(int(round(w)), 1), joint='curve')
            for x, y in (big[0], big[-1]) if it.get('round') else ():
                d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=255)
        else:
            d.polygon(big, fill=255)
        c = np.array(im.reduce(4), float) / 255
        sl = (slice(by0 * F, by1 * F), slice(bx0 * F, bx1 * F))
        out[sl] = np.maximum(out[sl], c[:out[sl].shape[0], :out[sl].shape[1]])
    return out


def attached(ink, seed):
    """Ink joined to `seed` through ink (8-connected)."""
    lab, _ = label(ink, eight=True)
    hit = np.unique(lab[seed & ink])
    hit = hit[hit > 0]
    return np.isin(lab, hit)


# ---------------------------------------------------------------- registration
def render(inv, M, D, step, size, f):
    """Scan resampled into PLATE's frame at scale f: scan = M @ (p + D(p)), D on a grid of `step` px."""
    W, H = size
    g = 2 * f
    cell = 8                                     # mesh cell, PLATE px
    gy, gx = D.shape[:2]

    def src(x, y):
        fx, fy = min(max(x / step, 0), gx - 1.001), min(max(y / step, 0), gy - 1.001)
        i, j = int(fx), int(fy)
        u, v = fx - i, fy - j
        d = (D[j, i] * (1 - u) * (1 - v) + D[j, i + 1] * u * (1 - v) + D[j + 1, i] * (1 - u) * v + D[j + 1, i + 1] * u * v)
        q = M @ np.array([x + d[0], y + d[1], 1.0])
        return float(q[0]), float(q[1])
    mesh = []
    for y in range(0, H, cell):
        for x in range(0, W, cell):
            x1, y1 = min(x + cell, W), min(y + cell, H)
            ul, ll, lr, ur = src(x, y), src(x, y1), src(x1, y1), src(x1, y)
            mesh.append(((x * g, y * g, x1 * g, y1 * g), ul + ll + lr + ur))
    im = inv.transform((W * g, H * g), Image.MESH, mesh, resample=Image.BICUBIC)
    return np.array(im.reduce(2), float) / 255


def shifts(old, new, pts, half=64, srch=20):
    """Local shift (dx, dy, ncc) in PLATE px of `new` against `old` (both blurred, at scale F) at each point."""
    out = []
    m = half + srch                  # blank margin, so points near the plate's edge are measured too
    old, new = np.pad(old, m), np.pad(new, m)
    H, W = old.shape
    n = 2 * half
    for x, y in pts:
        cx, cy = int(round(x * F)) + m, int(round(y * F)) + m
        if cx - half - srch < 0 or cy - half - srch < 0 or cx + half + srch > W or cy + half + srch > H:
            out.append(None)
            continue
        o = old[cy - half:cy + half, cx - half:cx + half]
        o = o - o.mean()
        if (o ** 2).sum() < 1.0:
            out.append(None)
            continue
        s = new[cy - half - srch:cy + half + srch, cx - half - srch:cx + half + srch]
        c = np.fft.irfft2(np.fft.rfft2(s) * np.conj(np.fft.rfft2(o, s.shape)), s.shape)[:2 * srch + 1, :2 * srch + 1]
        i1 = np.pad(np.cumsum(np.cumsum(s, 0), 1), ((1, 0), (1, 0)))
        i2 = np.pad(np.cumsum(np.cumsum(s * s, 0), 1), ((1, 0), (1, 0)))
        box = lambda ii: ii[n:, n:] - ii[:-n, n:] - ii[n:, :-n] + ii[:-n, :-n]
        var = (box(i2) - box(i1) ** 2 / (n * n))[:2 * srch + 1, :2 * srch + 1]
        ncc = c / np.sqrt(np.maximum(var, 1e-9) * (o ** 2).sum())
        j, i = divmod(int(np.argmax(ncc)), ncc.shape[1])

        def sub(v0, v1, v2):
            d = v0 - 2 * v1 + v2
            return 0.0 if d >= 0 else 0.5 * (v0 - v2) / d
        dx = i - srch + (sub(ncc[j, i - 1], ncc[j, i], ncc[j, i + 1]) if 0 < i < 2 * srch else 0)
        dy = j - srch + (sub(ncc[j - 1, i], ncc[j, i], ncc[j + 1, i]) if 0 < j < 2 * srch else 0)
        # margins over the next-best shift, along each axis (a patch of upright lines fixes x, not y)
        far = ncc.copy()
        far[max(j - 4, 0):j + 5, max(i - 4, 0):i + 5] = -1
        row, col = ncc[j].copy(), ncc[:, i].copy()
        row[max(i - 4, 0):i + 5] = -1
        col[max(j - 4, 0):j + 5] = -1
        out.append((dx / F, dy / F, float(ncc[j, i]), float(ncc[j, i] - row.max()), float(ncc[j, i] - col.max()),
                    float(ncc[j, i] - far.max())))
    return out


def coarse(inv, oldA, crop, scales):
    """Scale and shift of the scan against PLATE's crop, by FFT correlation over a range of scales."""
    x0, y0, x1, y1 = crop
    ob = blur(oldA[y0:y1, x0:x1], 2)
    ob -= ob.mean()
    best = None
    for s in np.arange(*scales):
        sm = np.array(inv.resize((round(inv.width / s), round(inv.height / s)), Image.BOX), float) / 255
        sb = blur(sm, 2)
        sb -= sb.mean()
        P = 1 << int(np.ceil(np.log2(max(sb.shape) + ob.shape[1])))
        c = np.fft.irfft2(np.fft.rfft2(sb, (P, P)) * np.conj(np.fft.rfft2(ob, (P, P))), (P, P))
        k = int(np.argmax(c))
        if best is None or c.flat[k] > best[0]:
            dy, dx = divmod(k, P)
            best = (c.flat[k], s, dx - x0, dy - y0)
    _, s, tx, ty = best
    return np.array([[s, 0, s * tx], [0, s, s * ty]])


def fit(src, dst, kind):
    src, dst = np.asarray(src), np.asarray(dst)
    if kind == 'xy':
        sx, tx = np.linalg.lstsq(np.c_[src[:, 0], np.ones(len(src))], dst[:, 0], rcond=None)[0]
        sy, ty = np.linalg.lstsq(np.c_[src[:, 1], np.ones(len(src))], dst[:, 1], rcond=None)[0]
        return np.array([[sx, 0, tx], [0, sy, ty]])
    return np.linalg.lstsq(np.c_[src, np.ones(len(src))], dst, rcond=None)[0].T


def smooth_field(pts, d, w, shape, step, sigma=1.5, prior=0.05):
    """Grid of shifts from scattered measures: drop outliers against their neighbours, then a weighted Gaussian.
    `w` holds a weight per axis, so a measure that fixes only x says nothing about y."""
    gy, gx = shape
    D = np.zeros((gy, gx, 2))
    Wa = np.zeros((gy, gx, 2))
    for (x, y), v, wt in zip(pts, d, w):
        j, i = int(round(y / step)), int(round(x / step))
        D[j, i] = v
        Wa[j, i] = wt
    # outliers: more than 2 px from the weighted median of the 5x5 neighbours
    # outliers, per axis: more than 2 px from the median of the measured 5x5 neighbours
    dropped = 0
    Wk = Wa.copy()
    for c in (0, 1):
        for j, i in zip(*np.nonzero(Wa[..., c])):
            sl = (slice(max(j - 2, 0), j + 3), slice(max(i - 2, 0), i + 3))
            nb = Wa[sl][..., c] > 0
            if nb.sum() >= 4 and abs(D[j, i, c] - np.median(D[sl][..., c][nb])) > 2.0:
                Wk[j, i, c] = 0
                dropped += 1
    r = int(3 * sigma) + 1
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)

    def conv(a):
        a = np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 0, a)
        return np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 1, a)
    out = np.stack([conv(D[..., c] * Wk[..., c]) / (conv(Wk[..., c]) + prior) for c in (0, 1)], -1)
    return out, dropped


def register(inv, oldA, body, crop, scales, log, step=16):
    H, W = oldA.shape
    M = coarse(inv, oldA, crop, scales)
    log(f'coarse: scale {M[0, 0]:.3f} shift {M[0, 2]:.1f},{M[1, 2]:.1f}')
    x0, y0, x1, y1 = crop
    old2 = blur(np.array(as_img(oldA).resize((W * F, H * F), Image.BICUBIC), float) / 255, 2.0)
    pts = [(x, y) for y in range(y0 + 8, y1 - 7, step) for x in range(x0 + 8, x1 - 7, step)]
    near = lambda a, p, r: a[max(p[1] - r, 0):p[1] + r, max(p[0] - r, 0):p[0] + r]
    pts = [p for p in pts if near(oldA, p, 20).mean() > 0.02          # ink nearby
           and near(body, p, 10).any()]                                # on or by a figure
    gshape = (H // step + 2, W // step + 2)
    zero = np.zeros(gshape + (2,))

    def misfit(M, D, label):
        r = shifts(old2, blur(render(inv, M, D, step, (W, H), F), 2.0), pts)
        good = [(p, v) for p, v in zip(pts, r) if v and v[2] > 0.5 and v[5] > 0.05]   # sure, and not a repeat pattern
        mag = np.array([np.hypot(v[0], v[1]) for _, v in good])
        log(f'{label}: {len(good)} points, misfit PLATE px median {np.median(mag):.2f} p90 {np.percentile(mag, 90):.2f} '
            f'max {mag.max():.2f} at {good[int(np.argmax(mag))][0]}')
        return good
    for kind in ('xy', 'xy', 'affine', 'affine'):
        good = misfit(M, zero, f'before {kind} fit')
        src = [p for p, _ in good]
        dst = [M @ np.array([p[0] + v[0], p[1] + v[1], 1.0]) for p, v in good]
        Mn = fit(src, dst, kind)
        res = np.array([np.hypot(*(Mn @ np.array([*s, 1.0]) - t)) for s, t in zip(src, dst)])
        ok = res < np.percentile(res, 85)
        M = fit([s for s, k in zip(src, ok) if k], [t for t, k in zip(dst, ok) if k], kind)
    D = zero
    for it in range(3):
        good = misfit(M, D, f'warp pass {it}' if it else 'affine')
        wts = [(v[2] ** 2 * (v[3] > 0.05), v[2] ** 2 * (v[4] > 0.05)) for _, v in good]
        Dn, dropped = smooth_field([p for p, _ in good], [v[:2] for _, v in good], wts, gshape, step)
        D = D + Dn
        log(f'  field update {it + 1}: {dropped} outliers dropped, largest shift {np.abs(D).max():.2f}')
    misfit(M, D, 'final warp')
    return M, D, step, pts, old2


# ---------------------------------------------------------------- the cut
def compose(P, body, allowed):
    """hero-figures.py's composition at scale F, with hard edges (the owner: "CRISP EDGES IS WHAT WE WANT").
    Wide bodies: cream, every line on them cut out at the scan's own sharpness, so where a contour bounds a
    body its visible edge is that line's inner edge. Each line is split down its middle between the figure and
    the ground paper either side, so nothing pale is left outside a contour. Thin bodies (straps, reins, shafts,
    spokes: nothing wider than 6 PLATE px, away from a wide body) are solid for their whole width, their two
    engraved lines included, with the outer edge of each line as their edge. Lone lines (ground on both sides)
    stay cream lines where `allowed`. Where the figure meets the ground with no line between (a gap in the new
    contour, taken from the old cut), the outline is smoothed and given one pixel of antialiasing, no more."""
    ink = P > INK
    paper = ~ink
    fp = body & paper
    side = sides(fp, paper & ~body, ink)
    solid = shrink(side, 3 * F)
    keep = attached(ink | side, solid)
    near = grow(solid, 4 * F)
    wide = side & near
    thin = side & ~near
    rim = grow(thin, F) & ink & ~side                # the outer halves of a thin body's lines
    fig = np.where(wide, 1 - P, 0.0)
    fig = np.maximum(fig, thin)
    fig = np.maximum(fig, np.where(rim, P, 0))
    # lone strokes (ground on both sides): each is kept or dropped whole, by where most of it lies
    lone = ink & ~side & ~near & ~rim & grow(keep, F)
    lab, n = label(lone, eight=True)
    inside = np.bincount(lab.ravel(), weights=allowed.ravel(), minlength=n + 1)
    total = np.bincount(lab.ravel(), minlength=n + 1)
    chosen = inside >= 0.5 * total
    chosen[0] = False
    fig = np.maximum(fig, np.where(grow(chosen[lab], 1) & ~side, P, 0))
    # figure against ground with no line between: the outline smoothed, one pixel of ramp
    zone = paper & grow(fp, 1) & grow(paper & ~body, 1)
    soft = np.clip((blur(side.astype(float), 0.7) - 0.5) * 2.0 + 0.5, 0, 1)
    fig = np.where(zone, soft * np.where(thin, 1, 1 - P), fig)
    fig = fig * grow(keep, F)
    return np.clip(fig * 255, 0, 255), wide & grow(keep, F)


def cross(m):
    g = m.copy()
    g[1:] |= m[:-1]
    g[:-1] |= m[1:]
    g[:, 1:] |= m[:, :-1]
    g[:, :-1] |= m[:, 1:]
    return g


def settle(area, body_old, band, steps):
    """Split paper areas the new lines leave open (or where the two engravings differ by more than the
    misfit). Away from the old cut's edge (outside `band`) the old cut decides. Inside the band a pixel
    takes the side it can reach within `steps` px through new paper, never crossing a new line; if both
    sides reach it, it sits in a gap of the new lines and the old edge decides there. Returns (figure, gap)."""
    cf = area & body_old & ~band
    cg = area & ~body_old & ~band
    unc = area & band
    rf, rg = cf.copy(), cg.copy()
    for _ in range(steps):
        rf = rf | (cross(rf) & unc)
        rg = rg | (cross(rg) & unc)
    rf &= unc
    rg &= unc
    gap = rf & rg
    fig = cf | (rf & ~rg) | ((gap | (unc & ~rf & ~rg)) & body_old)
    return fig, gap


def vote(P, oldcut, crop, log, gap=0):
    """Figure/ground for each paper area of the new scan, by the old cut."""
    H, W = P.shape
    x0, y0, x1, y1 = [v * F for v in crop]
    known = np.zeros((H, W), bool)
    known[y0:y1, x0:x1] = True
    O = np.zeros((H, W))
    O[y0:y1, x0:x1] = np.array(Image.fromarray(oldcut).resize((x1 - x0, y1 - y0), Image.BICUBIC), float) / 255
    cream = O > 0.5
    body_old = shrink(grow(cream, 3), 3)          # the old cut with its cut lines filled
    ink = P > INK
    paper = ~ink
    lab, n = areas(P, gap)
    interior = shrink(paper, 2 * F)                # away from the lines: where misfit cannot reach
    idx = lab.ravel()
    area = np.bincount(idx, minlength=n + 1)
    kn = np.bincount(idx, weights=known.ravel(), minlength=n + 1)
    fg = np.bincount(idx, weights=(body_old & known).ravel(), minlength=n + 1)
    fin = np.bincount(idx, weights=(body_old & known & interior).ravel(), minlength=n + 1)
    gin = np.bincount(idx, weights=(~body_old & known & interior).ravel(), minlength=n + 1)
    share = np.where(kn > 0, fg / np.maximum(kn, 1), 0)
    # small pockets: the old cut's open ground counts only where it is wider than a cut line (2 PLATE px)
    deep = ~shrink(~body_old, F)
    fs = np.bincount(idx, weights=(deep & known).ravel(), minlength=n + 1)
    pocket = area < POCKET
    share = np.where(pocket & (kn > 0), fs / np.maximum(kn, 1), share)
    minority = np.where(share >= LEAN, gin, fin)
    seen = kn > 0
    seen[0] = False
    clear = seen & (minority < SPOT)
    mixed = seen & ~clear
    figure = seen & clear & (share >= LEAN)
    fig_paper = figure[lab] & paper
    mix_px = mixed[lab] & paper
    edge = body_old & ~shrink(body_old, 1) & known
    split, seam = settle(mix_px & known, body_old, grow(edge, BAND * F), 2 * BAND * F)
    # scraps: a small or thin piece of figure the old edge cut out of an open area, against a new contour, is the
    # old cut drawn a little wide (the corner under a jaw, a fringe along a back); it goes back to the ground
    sl, sn = label(split)
    ssz = np.bincount(sl.ravel(), minlength=sn + 1)
    core = np.bincount(sl.ravel(), weights=shrink(split, 2 * F).ravel(), minlength=sn + 1)
    scrap = (ssz < SCRAP) | (core == 0)      # small, or a sliver nowhere 5 PLATE px thick (an edge drawn wide)
    # ... but only where it faces the open area: a piece walled in by lines (between two toes of a fringe,
    # open only through a break in a line) stays figure
    rl = sl.copy()
    for ax in (0, 1):
        for d in (1, -1):
            rl = np.maximum(rl, np.roll(sl, d, ax))
    ring = (rl > 0) & (sl == 0)
    rtot = np.bincount(rl[ring], minlength=sn + 1)
    ropen = np.bincount(rl[ring & mix_px & ~split], minlength=sn + 1)
    scrap &= ropen >= 0.25 * np.maximum(rtot, 1)
    scrap[0] = False
    split &= ~scrap[sl]
    fig_paper |= split
    # specks: a small enclosed area with figure all round it is figure (the paper between fingers, a fold's eye)
    cand = seen & ~figure & ~mixed & (area < SPECK)
    ys, xs = np.nonzero(cand[lab] & paper)
    nspeck = 0
    if len(ys):
        ls = lab[ys, xs]
        o = np.argsort(ls, kind='stable')
        ys, xs, ls = ys[o], xs[o], ls[o]
        cut_at = np.nonzero(np.diff(ls))[0] + 1
        r = 3 * F
        for yy, xx, ll in zip(np.split(ys, cut_at), np.split(xs, cut_at), np.split(ls, cut_at)):
            a0, b0 = max(xx.min() - r, 0), max(yy.min() - r, 0)
            a1, b1 = min(xx.max() + r + 1, W), min(yy.max() + r + 1, H)
            win = lab[b0:b1, a0:a1]
            me = win == ll[0]
            ring = grow(me, r) & ~me & paper[b0:b1, a0:a1] & (win > 0)
            if ring.sum() >= 4 and fig_paper[b0:b1, a0:a1][ring].mean() >= 0.85:
                fig_paper[b0:b1, a0:a1] |= me
                nspeck += 1
    # inlets: narrow notches of ground in a figure's edge (between locks of hair) that the old cut holds solid
    body0 = fig_paper | (ink & grow(fig_paper, 6 * F))       # strokes reaching out from the figure (a mane, locks)
    R = INLET * F
    notch = shrink(grow(body0, R), R) & ~body0 & paper & known
    nl, nn = label(notch)
    deep_old = shrink(body_old, F)
    hit = np.bincount(nl.ravel(), weights=deep_old.ravel(), minlength=nn + 1)
    tot = np.bincount(nl.ravel(), minlength=nn + 1)
    # a slot, not a corner: most of its rim is figure (a concave corner's filled triangle is a third open)
    ring = spread(nl, grow(notch, 1) & ~notch, 1)
    rb = np.bincount(ring.ravel(), weights=body0.ravel(), minlength=nn + 1)
    rt = np.bincount(ring.ravel(), minlength=nn + 1)
    fill = (hit >= 0.6 * tot) & (tot > 0) & (rb >= 0.75 * np.maximum(rt, 1))
    fill[0] = False
    inlet = fill[nl]
    # hatched edges: paper between close strokes (a mane, the tips of locks) where the old cut is solid is figure
    hatch = shrink(grow(ink, HATCH), HATCH) & paper & body_old & known & ~fig_paper
    hatch &= attached(ink | hatch | fig_paper, fig_paper) & ~ink
    fig_paper |= hatch
    fig_paper |= inlet
    log(f'      scraps of old edge sent back to ground: {int(scrap.sum())}')
    log(f'      specks made figure: {nspeck}; inlets made figure: {int(fill.sum())} ({inlet.sum() / F ** 2:.0f} PLATE px²); '
        f'between hatching strokes: {hatch.sum() / F ** 2:.0f} PLATE px²')
    pic = known.sum()
    log(f'vote: {int(seen.sum())} areas, {int(clear.sum())} clear ({int((figure).sum())} figure, '
        f'{int((clear & ~figure & seen).sum())} ground), {int(mixed.sum())} mixed covering '
        f'{100 * (mix_px & known).sum() / pic:.2f}% of the cut\'s area')
    small = seen & (area < 30)
    log(f'      of which {int(small.sum())} are specks under 30 px')
    log(f'      figure taken out of mixed areas: {100 * split.sum() / pic:.2f}% of the cut\'s area; '
        f'{seam.sum() / F ** 2:.0f} PLATE px² of gap decided by the old edge')
    body = fig_paper | (ink & grow(fig_paper, 2 * F))
    # lone lines (ground on both sides) stay cream only where the old cut has cream within 2 PLATE px
    allowed = grow(O > 0.2, 2 * F) & known      # 0.2: a thin cream line in the old cut peaks well under half
    return body, allowed, known, lab, mixed, share, body_old, seam


def straight(ink, length, axis):
    """Ink in straight runs of at least `length` along `axis` (0 = vertical)."""
    a = ink if axis == 1 else ink.T
    h, w = a.shape
    m = np.zeros((h, w + 2), np.int8)
    m[:, 1:-1] = a
    d = np.diff(m, axis=1)
    rs, s = np.nonzero(d == 1)
    _, e = np.nonzero(d == -1)
    long = (e - s) >= length
    delta = np.zeros(h * w + 1, np.int64)
    np.add.at(delta, rs[long] * w + s[long], 1)
    np.add.at(delta, rs[long] * w + e[long], -1)
    out = np.cumsum(delta[:-1]).reshape(h, w) > 0
    return out if axis == 1 else out.T


def scratch(P, box, log, sides='ltrb', close=0, rule_len=60):
    """A cut from nothing inside `box` (PLATE px). Ruling and frame lines go (long level or upright runs, thin
    across). The lines are thickened by `close` PLATE px so small breaks in a contour hold; paper reaching
    the box's `sides` (l, t, r, b) is ground; everything else, taken back to the lines, is figure."""
    H, W = P.shape
    x0, y0, x1, y1 = [v * F for v in box]
    x1, y1 = min(x1, W), min(y1, H)
    ink = P[y0:y1, x0:x1] > INK
    rule = (straight(ink, rule_len * F, 1) & ~straight(ink, 4 * F, 0)) | (straight(ink, rule_len * F, 0) & ~straight(ink, 4 * F, 1))
    rule = grow(rule, 1) & ink
    lines = ink & ~rule
    r = close * F
    if r:   # round dilation, as hero-figures.py does it: blur, keep anything the ink reached
        wall = np.array(as_img(lines).filter(ImageFilter.GaussianBlur(r / 2))) > 14
    else:
        wall = lines
    lab, n = label(~wall)
    rim = {'l': lab[:, 0], 't': lab[0], 'r': lab[:, -1], 'b': lab[-1]}
    edge = np.unique(np.concatenate([rim[k] for k in sides]))
    inside = ~np.isin(lab, edge[edge > 0])
    if r:   # round erosion, to take the dilation back off the outer edge
        inside = np.array(as_img(inside).filter(ImageFilter.GaussianBlur(r / 2))) > 241
    body = inside & ~rule
    log(f'scratch {box} close {close}: {n} paper areas, {len(edge)} reach the open sides; '
        f'{int(rule.sum())} px of ruling taken out; figure {100 * body.mean():.1f}% of the box')
    sub = P[y0:y1, x0:x1] * lines
    allowed = np.zeros_like(lines)                  # no prior: lone lines are not kept
    out = np.zeros((H, W))
    out[y0:y1, x0:x1] = compose(sub, body, allowed)[0]
    return out, (x0, y0, x1, y1)


def main():
    t0 = time.time()
    plate, cutp, scan, cfgp, outdir = sys.argv[1:6]
    cfg = json.load(open(cfgp))
    lines = ['python3 -P ' + ' '.join(sys.argv), '']

    def log(s):
        print(s, flush=True)
        lines.append(s)
    oldA = np.array(Image.open(plate).convert('RGBA').getchannel('A'), float) / 255
    H, W = oldA.shape
    oldcut = np.array(Image.open(cutp).convert('RGBA').getchannel('A'))
    inv = Image.fromarray(255 - np.array(Image.open(scan).convert('L')))
    crop = cfg['crop']
    body = np.zeros(oldA.shape, bool)               # the old cut's figures, in PLATE's frame
    x0, y0, x1, y1 = crop
    body[y0:y1, x0:x1] = oldcut > 127
    if '--reuse' in sys.argv:                       # a field from an earlier run into OUTDIR (for trying corrections)
        D = np.load(f'{outdir}/field.npy')
        fj = json.load(open(f'{outdir}/field.json'))
        M, step = np.array(fj['M']), fj['step']
        log('registration: reused from OUTDIR (--reuse)')
    else:
        M, D, step, pts, _ = register(inv, oldA, body, crop, cfg['scales'], log)
        np.save(f'{outdir}/field.npy', D)
        json.dump({'M': M.tolist(), 'step': step}, open(f'{outdir}/field.json', 'w'))
    log(f'affine: {np.round(M, 5).tolist()}   ({time.time() - t0:.0f}s)')
    P = render(inv, M, D, step, (W, H), F)
    alpha = Image.fromarray((P.clip(0, 1) * 255).round().astype('uint8'))
    Image.merge('RGBA', (Image.new('L', alpha.size, 0),) * 3 + (alpha,)).save(f'{outdir}/plate-2x.png')
    log(f'plate-2x.png {W * F}x{H * F}   ({time.time() - t0:.0f}s)')
    body, allowed, known, lab, mixed, share, body_old, seam = vote(P, oldcut, crop, log, cfg.get('gap', 0))
    np.save(f'{outdir}/seam.npy', seam)
    # hand corrections, in PLATE px (see the docstring): solid, ground, open, strap
    size = (W * F, H * F)
    fix = {k: cfg.get(k, []) for k in ('solid', 'ground', 'open', 'lines', 'strap', 'plain')}
    paper = P <= INK
    if fix['solid']:
        s = shapes(size, fix['solid'], 'poly') > 0.5
        body = body | (s & known)
    if fix['ground']:
        g = shapes(size, fix['ground'], 'poly') > 0.5
        body = body & ~(g & paper)
        allowed = allowed & ~g
    if fix['open']:
        opened = shapes(size, fix['open'], 'poly')
        body = body & ~(opened > 0.5)
        allowed = allowed & ~(opened > 0)
    cut, wide = compose(P, body, allowed)
    cut = cut * known
    for sc in cfg.get('scratch', []):
        part, (a0, b0, a1, b1) = scratch(P, sc['box'], log, sc.get('sides', 'ltrb'), sc.get('close', 0))
        free = ~known[b0:b1, a0:a1]
        cut[b0:b1, a0:a1] = np.where(free, part[b0:b1, a0:a1], cut[b0:b1, a0:a1])
    if fix['open']:
        cut = cut * (1 - opened)
    if fix['lines']:     # ground, with the engraved lines inside drawn cream at the scan's sharpness
        m = shapes(size, fix['lines'], 'poly')
        cut = cut * (1 - m) + 255 * P * m
    if fix['strap']:     # a strap paints the field and thin things, never over a wide body's cut lines
        cut = np.where(wide, cut, np.maximum(cut, 255 * shapes(size, fix['strap'], 'strap')))
    if fix['plain']:     # flat cream, cut lines and all painted over
        cut = np.maximum(cut, 255 * shapes(size, fix['plain'], 'poly'))
    log('corrections: ' + ', '.join(f'{len(v)} {k}' for k, v in fix.items()))
    Image.fromarray(cut.round().astype('uint8')).save(f'{outdir}/new-cut-2x.png')
    np.save(f'{outdir}/mixed-labels.npy', np.isin(lab, np.nonzero(mixed)[0]))
    log(f'new-cut-2x.png   ({time.time() - t0:.0f}s total)')
    open(f'{outdir}/report.txt', 'w').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
