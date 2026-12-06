// Numbered key badges on a plate are drawn in sheet units, so their rendered
// size follows the sheet's width on screen. This sets the smallest size a
// numeral may render at: the text box (its font size in CSS px) is at least
// 11 px on a desktop viewport and 10 px on a phone.
export const BADGE_MIN_PX_DESKTOP = 11;
export const BADGE_MIN_PX_PHONE = 10;
export const BADGE_PHONE_MAX_WIDTH = 700;

/** Factor to scale a badge by (1 = leave as drawn) so its numeral meets the minimum. */
export function badgeBoost(fontUnits: number, pxPerUnit: number, viewportWidth: number): number {
  if (!(fontUnits > 0) || !(pxPerUnit > 0)) return 1;
  const min = viewportWidth > BADGE_PHONE_MAX_WIDTH ? BADGE_MIN_PX_DESKTOP : BADGE_MIN_PX_PHONE;
  return Math.max(1, min / (fontUnits * pxPerUnit));
}

export interface BadgeSpot {
  x: number;
  y: number;
  /** Disc radius as drawn, in sheet units. */
  r: number;
}

/**
 * Something on the face a badge may grow up to but never into: a place name or
 * a scene letter. `box` is [x0, y0, x1, y1] in sheet units as drawn. A name
 * keeps its screen size under zoom (PlatePanel counter-scales it about its
 * anchor): give that anchor as `pivot`. A scene letter zooms with the map:
 * leave `pivot` out.
 */
export interface BadgeObstacle {
  box: [number, number, number, number];
  pivot?: [number, number];
}

/** Smallest gap (sheet units) left between an enlarged disc and the next badge's centre. */
export const BADGE_GAP = 1;
/**
 * Widest stroke a badge disc draws: 0.7 at rest (shared/lib/plate.ts
 * badgeMarkup), 1.6 when highlighted (PlatePanel's .plate-key-active). It
 * scales with the disc; the cap allows for the wider one.
 */
export const BADGE_STROKE = 1.6;

/**
 * Per-badge scale factors. Each badge takes the boost the numeral needs,
 * capped pair by pair: two badges share equally the room left between their
 * painted discs (disc plus half the stroke) at drawn size, less BADGE_GAP, so
 * the two painted radii plus the gap never exceed the distance between
 * centres, whatever their sizes. A pair with no room keeps its drawn size
 * (factor 1); badges are never shrunk.
 *
 * `zoom` is the camera's scale. Badges keep their screen size as the map
 * zooms (each is drawn at k / zoom on the sheet), so zooming in by z spreads
 * them z times further apart on screen and the cap grows z-fold: a cluster
 * too crowded to enlarge at the starting view reaches full size once zoomed.
 *
 * `obstacles` (names, scene letters) cap a badge too: its painted disc plus
 * `gap` stops at the nearest edge of each box. One already under the drawn
 * disc leaves the badge at its drawn size.
 */
export function badgeBoosts(
  spots: BadgeSpot[],
  fontUnits: number,
  pxPerUnit: number,
  viewportWidth: number,
  gap: number = BADGE_GAP,
  zoom: number = 1,
  obstacles: BadgeObstacle[] = [],
): number[] {
  const want = badgeBoost(fontUnits, pxPerUnit, viewportWidth);
  // In zoomed terms a badge at factor k paints p·k/zoom on the sheet, so a pair
  // fits when p_i·k_i + p_j·k_j <= zoom·(d − gap). At k = 1 the pair uses
  // p_i + p_j; each may take half of what is left.
  const paint = spots.map((s) => s.r + BADGE_STROKE / 2);
  return spots.map((s, i) => {
    if (want === 1 || !(s.r > 0)) return 1;
    let cap = want;
    spots.forEach((o, j) => {
      if (j === i) return;
      const room = zoom * (Math.hypot(o.x - s.x, o.y - s.y) - gap) - paint[i] - paint[j];
      cap = Math.min(cap, 1 + Math.max(0, room) / 2 / paint[i]);
    });
    // In zoomed terms the badge centre sits at zoom·(x, y); a name's box keeps
    // its drawn size about zoom·pivot; a scene letter's box scales by zoom.
    const cx = zoom * s.x;
    const cy = zoom * s.y;
    for (const { box, pivot } of obstacles) {
      const [x0, y0, x1, y1] = pivot
        ? box.map((v, n) => v + (zoom - 1) * pivot[n % 2])
        : box.map((v) => v * zoom);
      const d = Math.hypot(Math.max(x0 - cx, 0, cx - x1), Math.max(y0 - cy, 0, cy - y1));
      cap = Math.min(cap, Math.max(1, (d - zoom * gap) / paint[i]));
    }
    return cap;
  });
}
