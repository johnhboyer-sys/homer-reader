import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { badgeBoost, badgeBoosts, BADGE_GAP, BADGE_STROKE } from '../lib/plate-badge-size';

// The numeral is drawn at 8.5 sheet units (shared/lib/plate.ts NUMERAL_BADGE_FONT).
const FONT = 8.5;

describe('badgeBoost: numbered badges stay legible at the starting zoom', () => {
  it('desktop: a sheet fitted at 0.65 px/unit (numeral 5.5 px) is enlarged to render at >= 11 px', () => {
    const k = badgeBoost(FONT, 0.65, 1440);
    expect(FONT * 0.65 * k).toBeGreaterThanOrEqual(11 - 1e-9);
  });
  it('phone: a narrow sheet renders the numeral at >= 10 px', () => {
    const k = badgeBoost(FONT, 0.2, 390);
    expect(FONT * 0.2 * k).toBeGreaterThanOrEqual(10 - 1e-9);
    expect(FONT * 0.2 * k).toBeLessThan(11);
  });
  it('never shrinks a badge that is already large enough', () => {
    expect(badgeBoost(FONT, 2, 1440)).toBe(1);
  });
  it('leaves a badge alone when the sheet size is unknown', () => {
    expect(badgeBoost(FONT, 0, 1440)).toBe(1);
    expect(badgeBoost(0, 1, 1440)).toBe(1);
  });
});

describe('badgeBoosts: an enlarged disc never covers a neighbour centre', () => {
  const spots = [
    { x: 0, y: 0, r: 6 },
    { x: 20, y: 0, r: 6 }, // 20 units from the first
    { x: 200, y: 0, r: 6 }, // alone
  ];
  it('caps each radius below nearest distance minus the gap', () => {
    const k = badgeBoosts(spots, FONT, 0.3, 1440);
    expect(k).toHaveLength(3);
    spots.forEach((s, i) => {
      const d = Math.min(...spots.filter((_, j) => j !== i).map((o) => Math.hypot(o.x - s.x, o.y - s.y)));
      expect(s.r * k[i]).toBeLessThanOrEqual(d - BADGE_GAP + 1e-9);
    });
  });
  it('gives the isolated badge the full boost and the close pair less', () => {
    const k = badgeBoosts(spots, FONT, 0.3, 1440);
    expect(k[2]).toBeCloseTo(badgeBoost(FONT, 0.3, 1440));
    expect(k[0]).toBeLessThan(k[2]);
  });
  it('no pair of enlarged discs overlaps: painted r_i + r_j + gap <= distance', () => {
    // Trojan Plain badges 35/36 case: two close badges that would each grow toward the full distance.
    const pairs = [
      [{ x: 0, y: 0, r: 6 }, { x: 20, y: 0, r: 6 }],
      [{ x: 0, y: 0, r: 6 }, { x: 14, y: 9, r: 6 }, { x: 30, y: 4, r: 6 }],
    ];
    for (const sp of pairs) {
      const k = badgeBoosts(sp, FONT, 0.3, 1440);
      for (let i = 0; i < sp.length; i++) for (let j = i + 1; j < sp.length; j++) {
        const d = Math.hypot(sp[i].x - sp[j].x, sp[i].y - sp[j].y);
        const paint = (n: number) => (sp[n].r + BADGE_STROKE / 2) * k[n];
        expect(paint(i) + paint(j) + BADGE_GAP).toBeLessThanOrEqual(d + 1e-9);
      }
    }
  });
  it('keeps a badge already crowded at its drawn size, never shrinks it', () => {
    const k = badgeBoosts([{ x: 0, y: 0, r: 6 }, { x: 5, y: 0, r: 6 }], FONT, 0.3, 1440);
    expect(k).toEqual([1, 1]);
  });
  it('a lone badge takes the full boost', () => {
    expect(badgeBoosts([{ x: 0, y: 0, r: 6 }], FONT, 0.3, 1440)[0]).toBeCloseTo(badgeBoost(FONT, 0.3, 1440));
  });
  it('zooming in gives a crowded pair room to grow, still without touching', () => {
    // The camp badges: crowded at the starting view, apart once zoomed. The
    // camera scales the sheet by `zoom`; a badge's on-sheet scale is k / zoom.
    const pair = [{ x: 0, y: 0, r: 6 }, { x: 9, y: 0, r: 6 }];
    expect(badgeBoosts(pair, FONT, 0.3, 1440, BADGE_GAP, 1)).toEqual([1, 1]);
    for (const zoom of [2, 4, 8]) {
      const k = badgeBoosts(pair, FONT, 0.3, 1440, BADGE_GAP, zoom);
      const paint = (n: number) => ((pair[n].r + BADGE_STROKE / 2) * k[n]) / zoom;
      expect(paint(0) + paint(1) + BADGE_GAP).toBeLessThanOrEqual(9 + 1e-9);
      expect(k[0]).toBeGreaterThanOrEqual(1);
    }
    const at = (zoom: number) => badgeBoosts(pair, FONT, 0.3, 1440, BADGE_GAP, zoom)[0];
    expect(at(8)).toBeGreaterThan(at(4));
    expect(at(8)).toBeCloseTo(badgeBoost(FONT, 0.3, 1440)); // room enough for the full size
  });
  it('badges of different sizes never touch, at any zoom', () => {
    // Sol, pass 5: radii 6 and 9 at distance 16 and zoom 1.08 summed to 16.16.
    const pair = [{ x: 0, y: 0, r: 6 }, { x: 16, y: 0, r: 9 }];
    for (const zoom of [1, 1.08, 1.25, 2, 3, 8]) {
      const k = badgeBoosts(pair, FONT, 0.3, 1440, BADGE_GAP, zoom);
      const paint = (n: number) => ((pair[n].r + BADGE_STROKE / 2) * k[n]) / zoom;
      // A pair the sheet drew touching at this zoom stays as drawn; otherwise it stays apart.
      const drawn = (pair[0].r + pair[1].r + BADGE_STROKE) / zoom + BADGE_GAP;
      expect(paint(0) + paint(1) + BADGE_GAP).toBeLessThanOrEqual(Math.max(16, drawn) + 1e-9);
      k.forEach((v) => expect(v).toBeGreaterThanOrEqual(1));
    }
  });
  it('an inset at its own scale gets its own boost', () => {
    const face = badgeBoosts([{ x: 0, y: 0, r: 6 }], FONT, 0.65, 1440)[0];
    const inset = badgeBoosts([{ x: 0, y: 0, r: 6 }], FONT, 0.3, 1440)[0];
    expect(inset).toBeGreaterThan(face);
    expect(FONT * 0.3 * inset).toBeGreaterThanOrEqual(11 - 1e-9);
  });
});

// Dark-theme sea (shared/styles/global.css): sea reads as blue, and the
// lettering and coast over it clear WCAG AA.
describe('dark theme sea is blue', () => {
  const css = readFileSync(path.resolve(process.cwd(), '../shared/styles/global.css'), 'utf-8');
  const block = css.slice(css.indexOf(':root[data-theme="dark"] {'), css.indexOf(':root[data-theme="light"] {'));
  const token = (name: string) => new RegExp(`${name}:\\s*(#[0-9a-fA-F]{6})`).exec(block)![1];
  const rgb = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const lum = (h: string) => {
    const [r, g, b] = rgb(h).map((v) => {
      const c = v / 255;
      return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const ratio = (a: string, b: string) => {
    const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
    return (hi + 0.05) / (lo + 0.05);
  };
  const hueSat = (h: string) => {
    const [r, g, b] = rgb(h).map((v) => v / 255);
    const mx = Math.max(r, g, b);
    const mn = Math.min(r, g, b);
    const d = mx - mn;
    let hue = 0;
    if (d) hue = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return { hue: (hue * 60 + 360) % 360, sat: mx ? d / mx : 0 };
  };

  it('hue sits in the blue range with real saturation', () => {
    const { hue, sat } = hueSat(token('--scene-map-sea'));
    expect(hue).toBeGreaterThanOrEqual(200);
    expect(hue).toBeLessThanOrEqual(240);
    expect(sat).toBeGreaterThanOrEqual(0.7);
  });
  it('label text clears 4.5:1 over the sea', () => {
    const sea = token('--scene-map-sea');
    expect(ratio(token('--text'), sea)).toBeGreaterThanOrEqual(4.5);
    expect(ratio(token('--text-mid'), sea)).toBeGreaterThanOrEqual(4.5);
  });
});
