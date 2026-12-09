// The Start Here page (John, 2026-12-08): four paths in, a seven-step tour,
// every page on the site. Checks that each link lands on a real page, that
// the texts table says what the registry says, and that the colour pairs the
// page sets text in read at AA (4.5:1) in both themes.
import { describe, it, expect } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { PATHS, NEW_EDITIONS, textsRow } from '../lib/start-guide';
import { getWork, workPath, type Work } from '@shared/lib/works';

const pages = path.resolve(process.cwd(), 'src/pages');
const page = readFileSync(path.join(pages, 'start/index.astro'), 'utf-8');

/** Whether a site path (no base) is served by a page in src/pages. */
function routeExists(p: string): boolean {
  const bare = p.split('?')[0].replace(/\/$/, '');
  for (const id of ['iliad', 'odyssey']) {
    for (let b = 1; b <= 24; b++) if (bare === workPath(id, b).replace(/\/$/, '')) return true;
  }
  return existsSync(path.join(pages, `${bare}.astro`)) || existsSync(path.join(pages, bare, 'index.astro'));
}

describe('the four paths', () => {
  it('are four, of four stops each', () => {
    expect(PATHS).toHaveLength(4);
    for (const p of PATHS) expect(p.stops, p.who).toHaveLength(4);
  });
  it.each(PATHS.flatMap((p) => p.stops.map((s) => [p.who, s.title, s.path])))('%s: "%s" (%s) is a real page', (_w, _t, p) => {
    expect(routeExists(p as string)).toBe(true);
  });
  it('the resolver is not vacuous', () => {
    expect(routeExists('/no-such-page/')).toBe(false);
    expect(routeExists('/iliad/book/25')).toBe(false);
  });
});

describe('the texts table', () => {
  const iliad = getWork('iliad')!;
  const odyssey = getWork('odyssey')!;
  const withEds = (w: Work, eds: [string, string][]): Work => ({
    ...w,
    greekEditions: eds.map(([id, short]) => ({ id, short, full: '', path: '', editor: '', year: '' })),
  });

  it('without editions, names the one Greek text and marks nothing new', () => {
    expect(textsRow({ ...iliad, greekEditions: undefined }).greek).toEqual([{ label: 'Allen 1931', isNew: false }]);
    expect(textsRow({ ...odyssey, greekEditions: undefined }).greek).toEqual([{ label: 'Murray 1919', isNew: false }]);
  });
  it('with editions, marks Murray’s Iliad and von der Mühll’s Odyssey new, and only them', () => {
    expect(textsRow(withEds(iliad, [['allen', 'Allen 1931'], ['murray-loeb', 'Murray 1924–25']])).greek)
      .toEqual([{ label: 'Allen 1931', isNew: false }, { label: 'Murray 1924–25', isNew: true }]);
    expect(textsRow(withEds(odyssey, [['murray-loeb', 'Murray 1919'], ['von-der-muehll', 'von der Mühll 1962']])).greek)
      .toEqual([{ label: 'Murray 1919', isNew: false }, { label: 'von der Mühll 1962', isNew: true }]);
    expect(NEW_EDITIONS).toEqual({ iliad: 'murray-loeb', odyssey: 'von-der-muehll' });
  });
  it('lists the four public translations with their registry years', () => {
    expect(textsRow(iliad).english).toEqual([
      { name: 'Murray', year: '1924–25' },
      { name: 'Butler', year: '1898' },
      { name: 'Pope', year: '1715–20' },
      { name: 'Kosmos Society revision of Butler', year: '2024' },
    ]);
    expect(textsRow(odyssey).english.map((e) => e.year)).toEqual(['1919', '1900', '1725–26', '2018']);
  });
});

describe('the page', () => {
  it('renders the paths, the texts from the registry, and the index from the site map', () => {
    expect(page).toContain('PATHS.map(');
    expect(page).toContain('WORKS.map(textsRow)');
    expect(page).toMatch(/\[\.\.\.POEMS, SEARCH\]/);
    expect(page).toContain('...GROUPS');
  });
  it('has seven tour steps, numbered in order', () => {
    const nums = [...page.matchAll(/<span class="st-num" aria-hidden="true">(\d+)<\/span>/g)].map((m) => Number(m[1]));
    expect(nums).toEqual([1, 2, 3, 4, 5, 6, 7]);
  });
  it('says BC/AD, never BCE/CE', () => {
    expect(page).not.toMatch(/\bB?CE\b/);
  });
});

describe('contrast, both themes', () => {
  const css = readFileSync(path.resolve(process.cwd(), '../shared/styles/global.css'), 'utf-8');
  function token(name: string, theme: 'light' | 'dark'): number[] {
    const defs = [...css.matchAll(new RegExp(`^\\s*${name}:\\s*(#[0-9A-Fa-f]{6})`, 'gm'))].map((m) => m[1]);
    expect(defs.length, `${name} definitions`).toBe(2);
    const h = theme === 'light' ? defs[0] : defs[1];
    return [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  }
  const lum = (c: number[]) => {
    const [r, g, b] = c.map((v) => v / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const ratio = (a: number[], b: number[]) => {
    const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
    return (x + 0.05) / (y + 0.05);
  };
  const mix = (a: number[], b: number[], t: number) => a.map((v, i) => v * t + b[i] * (1 - t));

  // [ink, ground] pairs the page sets text in.
  const PAIRS: [string, string][] = [
    ['--text', '--page-bg'], ['--text-mid', '--page-bg'], ['--accent', '--page-bg'],
    ['--text', '--col-bg'], ['--text-mid', '--col-bg'], ['--accent', '--col-bg'],
    ['--text', '--popup-bg'], ['--text-mid', '--popup-bg'],
    ['--text-mid', '--surface-sunk'], ['--text', '--input-bg'], ['--text-mid', '--input-bg'],
    ['--on-accent', '--accent'],
  ];
  for (const theme of ['light', 'dark'] as const) {
    it.each(PAIRS)(`${theme}: %s on %s`, (ink, ground) => {
      expect(ratio(token(ink, theme), token(ground, theme))).toBeGreaterThanOrEqual(4.5);
    });
    it(`${theme}: the chosen word on --greek-active (24% accent over the page)`, () => {
      const ground = mix(token('--accent', theme), token('--page-bg', theme), 0.24);
      expect(ratio(token('--text', theme), ground)).toBeGreaterThanOrEqual(4.5);
    });
  }
});
