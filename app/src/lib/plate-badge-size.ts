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
/** Stroke width of the badge disc (shared/lib/plate.ts badgeMarkup); it scales with the disc. */
export const BADGE_STROKE = 0.7;

/**
 * Per-badge scale factors. Each badge takes the boost the numeral needs, but
 * its painted radius (disc plus half the stroke) stays under half the distance
 * to the nearest other badge minus BADGE_GAP, so for every pair the two painted
 * radii plus the gap fit in the distance between centres. A badge the sheet
 * already placed closer than that keeps its drawn size (factor 1).
 */
export function badgeBoosts(
  spots: BadgeSpot[],
  fontUnits: number,
  pxPerUnit: number,
  viewportWidth: number,
  gap: number = BADGE_GAP,
): number[] {
  const want = badgeBoost(fontUnits, pxPerUnit, viewportWidth);
  return spots.map((s, i) => {
    if (want === 1 || !(s.r > 0)) return 1;
    let nearest = Infinity;
    spots.forEach((o, j) => {
      if (j !== i) nearest = Math.min(nearest, Math.hypot(o.x - s.x, o.y - s.y));
    });
    const painted = s.r + BADGE_STROKE / 2;
    const cap = Math.max(1, (nearest - gap) / 2 / painted);
    return Math.min(want, cap);
  });
}
