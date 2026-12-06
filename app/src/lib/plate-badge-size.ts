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
 */
export function badgeBoosts(
  spots: BadgeSpot[],
  fontUnits: number,
  pxPerUnit: number,
  viewportWidth: number,
  gap: number = BADGE_GAP,
  zoom: number = 1,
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
    return cap;
  });
}
