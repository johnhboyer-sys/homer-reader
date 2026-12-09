// The home page's ground is set in the poems' own verses (lib/verse-landscape).
// The claims that matter: the Greek is never altered, cut or reordered, and
// the rows recede the way the drawing says they do.
import { describe, it, expect } from 'vitest';
import { verseLandscape, horizonPath, landPath, shoreline, type LandscapeSpec } from '../lib/verse-landscape';

const WIDE: LandscapeSpec = { width: 1600, height: 640, horizon: 400, rows: 20, terrain: 'both', farSize: 3.8, nearSize: 12.5, bleed: 300 };
const iliad = Array.from({ length: 400 }, (_, i) => `μῆνιν ἄειδε θεὰ Πηληϊάδεω Ἀχιλῆος ${i}`);
const odyssey = Array.from({ length: 400 }, (_, i) => `ἄνδρα μοι ἔννεπε, μοῦσα, πολύτροπον ${i}`);
const EM = ' ';

describe('verseLandscape', () => {
  const rows = verseLandscape(WIDE, iliad, odyssey);

  it('makes the rows asked for, horizon first, growing toward the viewer', () => {
    expect(rows).toHaveLength(20);
    expect(rows[0].depth).toBe(0);
    expect(rows[19].depth).toBe(1);
    for (let i = 1; i < rows.length; i++) {
      expect(rows[i].depth).toBeGreaterThan(rows[i - 1].depth);
      expect(rows[i].fontSize).toBeGreaterThan(rows[i - 1].fontSize);
    }
    expect(rows[0].fontSize).toBeCloseTo(3.8, 1);
    expect(rows[19].fontSize).toBeCloseTo(12.5, 1);
  });

  it('sets whole verses, unaltered and in order, the nearest row first', () => {
    for (const [side, source] of [['land', iliad], ['sea', odyssey]] as const) {
      let next = 0;
      for (let i = rows.length - 1; i >= 0; i--) {
        const half = rows[i][side]!;
        expect(half.verses[0]).toBe(next);
        expect(half.text.split(EM)).toEqual(source.slice(half.verses[0], half.verses[1] + 1));
        next = half.verses[1] + 1;
      }
      expect(next).toBeLessThan(source.length);
    }
  });

  it('gives each row more text than its path can hold, so no row runs short', () => {
    for (const r of rows) {
      // 0.5 em is wider than the mean glyph: text this long overruns the path.
      const fits = (2200 / 2 / (r.fontSize * 0.5));
      expect(r.land!.text.length).toBeGreaterThan(fits);
      expect(r.sea!.text.length).toBeGreaterThan(fits);
    }
  });

  it('keeps the two poems apart at the shore in every row', () => {
    const xs = (d: string) => Array.from(d.matchAll(/(-?[\d.]+) (-?[\d.]+)/g)).map((m) => +m[1]);
    for (const r of rows) {
      const landEnd = Math.max(...xs(r.land!.d));
      const seaStart = Math.min(...xs(r.sea!.d));
      expect(seaStart - landEnd).toBeGreaterThanOrEqual(27);
      expect(Math.min(...xs(r.land!.d))).toBe(-300);
      expect(Math.max(...xs(r.sea!.d))).toBe(1900);
    }
  });

  it('keeps every row under the horizon on the sea side', () => {
    const ys = (d: string) => Array.from(d.matchAll(/(-?[\d.]+) (-?[\d.]+)/g)).map((m) => +m[2]);
    for (const r of rows) expect(Math.min(...ys(r.sea!.d))).toBeGreaterThan(400);
  });

  it('sets one poem alone when the terrain is one poem', () => {
    const land = verseLandscape({ ...WIDE, terrain: 'land' }, iliad, []);
    expect(land.every((r) => r.land && !r.sea)).toBe(true);
    const sea = verseLandscape({ ...WIDE, terrain: 'sea' }, [], odyssey);
    expect(sea.every((r) => r.sea && !r.land)).toBe(true);
  });

  it('stops at the end of the poem and does not invent text', () => {
    const short = verseLandscape(WIDE, iliad.slice(0, 3), odyssey.slice(0, 3));
    const used = short.flatMap((r) => (r.land!.text ? r.land!.text.split(EM) : []));
    expect(used).toEqual(iliad.slice(0, 3));
  });
});

describe('horizonPath', () => {
  it('runs the full drawn width and lifts into the hills at the left', () => {
    const pts = Array.from(horizonPath(WIDE).matchAll(/(-?[\d.]+) (-?[\d.]+)/g)).map((m) => [+m[1], +m[2]]);
    expect(pts[0][0]).toBe(-300);
    expect(pts[pts.length - 1][0]).toBe(1900);
    const top = pts.reduce((a, b) => (b[1] < a[1] ? b : a));
    expect(top[1]).toBeLessThan(330);
    expect(top[0]).toBeLessThan(200);
    expect(Math.abs(pts[pts.length - 1][1] - 400)).toBeLessThan(3);
  });
});

describe('the land under the verses', () => {
  const rows = verseLandscape(WIDE, iliad, odyssey);
  const nums = (d: string) => (d.match(/-?\d+(?:\.\d+)?/g) ?? []).map(Number);

  it('has its shore in the gap each row leaves between the poems', () => {
    const shore = shoreline(WIDE);
    expect(shore).toHaveLength(rows.length);
    rows.forEach((row, i) => {
      const land = nums(row.land!.d);
      const sea = nums(row.sea!.d);
      expect(shore[i][0]).toBeGreaterThan(land[land.length - 2]);
      expect(shore[i][0]).toBeLessThan(sea[0]);
    });
  });

  it('is one closed shape from the left edge to the shore, bottom edge to horizon', () => {
    const d = landPath(WIDE);
    expect(d.startsWith('M-300 640')).toBe(true);
    expect(d.endsWith('Z')).toBe(true);
    const n = nums(d);
    const xs = n.filter((_, i) => i % 2 === 0);
    const ys = n.filter((_, i) => i % 2 === 1);
    expect(Math.max(...xs)).toBeLessThan(900);          // stops at the shore
    expect(Math.max(...ys)).toBe(640);
    expect(Math.min(...ys)).toBeLessThan(330);          // over the ridge
  });

  it('runs the full width where there is no sea, over hills set by the spec', () => {
    const strip: LandscapeSpec = { width: 880, height: 96, horizon: 0, rows: 9, terrain: 'land', farSize: 3.4, nearSize: 8.6, bleed: 20, hills: [[300, 90, 0.25]] };
    const n = nums(landPath(strip));
    const pts = n.reduce<[number, number][]>((a, v, i) => (i % 2 ? (a[a.length - 1][1] = v, a) : [...a, [v, 0]]), []);
    expect(Math.max(...pts.map((q) => q[0]))).toBe(900);
    const top = pts.reduce((a, b) => (b[1] < a[1] ? b : a));
    expect(top[1]).toBeLessThan(-20);                   // a quarter of 96, less the fall-off
    expect(Math.abs(top[0] - 300)).toBeLessThanOrEqual(20);
  });
});

