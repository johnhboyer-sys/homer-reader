// The Start Here page: since 2026-12-11 a guide to the site, a section for
// each part of it, then every page on the site. The four paths in (John,
// 2026-12-08) now stand on the home page, from the same list. Checks that
// each link lands on a real page, that the texts table says what the registry
// says, and that the colour pairs the page sets text in read at AA (4.5:1) in
// both themes.
import { describe, it, expect } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { PATHS, NEW_EDITIONS, textsRow, clip, openingSample, splitFirstWord } from '../lib/start-guide';
import { getWork, workPath, type Work } from '@shared/lib/works';

const pages = path.resolve(process.cwd(), 'src/pages');
const page = readFileSync(path.join(pages, 'start/index.astro'), 'utf-8');
/** The page's template, comments removed, so a match is markup that renders. */
const template = page
  .slice(page.indexOf('---', 3) + 3)
  .replace(/<style[^>]*>[\s\S]*?<\/style>/g, '')
  .replace(/<!--[\s\S]*?-->/g, '')
  .replace(/\{\/\*[\s\S]*?\*\/\}/g, '');

// The reader route: one file whose getStaticPaths emits /<work>/book/1..books.
const bookRoute = path.join(pages, '[work]/book/[n].astro');
const bookRouteSrc = existsSync(bookRoute) ? readFileSync(bookRoute, 'utf-8') : '';
// The whole function, verbatim: nothing may filter or replace what it returns.
const bookRouteEmitsEveryBook = bookRouteSrc.includes(`export function getStaticPaths() {
  return WORKS.flatMap((w) =>
    Array.from({ length: w.books }, (_, i) => ({
      params: { work: w.id, n: String(i + 1) },
    })),
  );
}`);

/** Whether a site path (no base) is served by a page in src/pages. */
function routeExists(p: string): boolean {
  const bare = p.split('?')[0].replace(/\/$/, '');
  // A poem's own page: /<work>, from [work]/index.astro.
  if (getWork(bare.slice(1))) return existsSync(path.join(pages, '[work]/index.astro'));
  const book = bare.match(/^\/([a-z]+)\/book\/(\d+)$/);
  if (book) {
    const w = getWork(book[1]);
    const n = Number(book[2]);
    return bookRouteEmitsEveryBook && !!w && n >= 1 && n <= w.books && bare === workPath(w.id, n);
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
    expect(bookRouteEmitsEveryBook, 'the reader route still emits every book').toBe(true);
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
  // Source checks (the repo's pattern: no Astro renderer under vitest), on the
  // template with comments removed; the built page is checked by the build.
  it('renders the texts table and the site index in its markup', () => {
    expect(template).toMatch(/\{texts\.map\(\(r\) => \(/);
    expect(page).toMatch(/^const texts = WORKS\.map\(textsRow\);$/m);
    expect(template).toMatch(/\{sitemap\.map\(\(g\) => \(/);
    expect(page).toMatch(/^\s*\{ label: 'Read', items: \[\.\.\.POEMS, SEARCH\] \},\s*\n\s*\.\.\.GROUPS,/m);
  });
  it('has a section for each entry in its list of sections, in that order', () => {
    const listed = [...page.matchAll(/^  \{ id: '([a-z]+)', label: '[^']+' \},$/gm)].map((m) => m[1]);
    expect(listed.length).toBeGreaterThanOrEqual(5);
    const built = [...template.matchAll(/<section class="gd-sec" id="([a-z]+)" aria-labelledby="\1-h">\s*<h2 class="st-h2" id="\1-h">/g)].map((m) => m[1]);
    expect(built).toEqual(listed);
    expect(template).toContain('{SECTIONS.map((x) => <a href={`#${x.id}`}>{x.label}</a>)}');
  });
  it('links only to real pages', () => {
    const main = template.slice(template.indexOf('<main>'), template.indexOf('</main>'));
    const hrefs = [...main.matchAll(/href=\{`\$\{base\}(\/[^`$]*)`\}/g)].map((m) => m[1]);
    expect(hrefs.length).toBeGreaterThanOrEqual(5);
    for (const h of hrefs) expect(routeExists(h), h).toBe(true);
    // Every other link is one of these, each built from workPath, the
    // section list or the site index; anything else fails here.
    const rest = [...main.matchAll(/href=\{(`[^`]*`|[^}`]*)\}/g)].map((m) => m[1]).filter((h) => !/^`\$\{base\}\/[^`$]*`$/.test(h));
    const known = ['iliad1', 'iliad1Scholar', '`${iliad1Scholar}&loc=1.1`', 'odyssey9Reading', '`#${x.id}`', 'i.href'];
    expect(rest.length).toBeGreaterThanOrEqual(5);
    for (const h of rest) expect(known, h).toContain(h);
    expect(page).toContain("const iliad1 = `${base}${workPath('iliad', 1)}`;");
    expect(page).toContain("const odyssey9Reading = `${base}${workPath('odyssey', 9)}?mode=reading`;");
    expect(routeExists(workPath('iliad', 1))).toBe(true);
    expect(routeExists(workPath('odyssey', 9))).toBe(true);
  });
  it('has both themes of every screenshot it shows, with its size and a description', () => {
    const shots = [...template.matchAll(/<GuideShot (?:narrow )?name="([a-z-]+)" alt="([^"]*)" \/>/g)];
    expect(shots.length).toBe((template.match(/<GuideShot /g) ?? []).length);
    expect(shots.length).toBeGreaterThanOrEqual(8);
    const dir = path.resolve(process.cwd(), 'public/guide');
    const sizes = JSON.parse(readFileSync(path.join(dir, 'shots.json'), 'utf-8')) as Record<string, { w: number; h: number }>;
    for (const [, name, alt] of shots) {
      expect(alt.length, name).toBeGreaterThan(30);
      expect(sizes[name]?.w, name).toBeGreaterThan(300);
      expect(sizes[name]?.h, name).toBeGreaterThan(100);
      for (const theme of ['light', 'dark']) expect(existsSync(path.join(dir, `${name}-${theme}.webp`)), `${name}-${theme}`).toBe(true);
    }
    // No screenshot file is left over from an entry the page dropped.
    const named = new Set(shots.map((m) => m[1]));
    for (const name of Object.keys(sizes)) expect(named.has(name), name).toBe(true);
  });
  it('no longer carries the paths, which the home page shows from the same list', () => {
    expect(template).not.toContain('PATHS');
    const paths = readFileSync(path.resolve(process.cwd(), 'src/components/ReaderPaths.astro'), 'utf-8');
    expect(paths).toContain("import { PATHS } from '../lib/start-guide';");
    expect(paths).toMatch(/\{PATHS\.map\(\(p\) => \(/);
    expect(readFileSync(path.join(pages, 'index.astro'), 'utf-8')).toContain('<ReaderPaths />');
  });
  it('links Scholar view with the Greek on screen', () => {
    expect(page).toContain("const iliad1Scholar = `${iliad1}?mode=scholar&view=both`;");
    // The μῆνιν link opens Il. 1.1 in Scholar view with the Greek showing.
    expect(template).toContain('<a class="st-go" href={`${iliad1Scholar}&loc=1.1`}>Try it on <span lang="grc">μῆνιν</span> →</a>');
    const lookup = PATHS.flatMap((p) => p.stops).find((s) => s.title === 'Try word lookup in Iliad 1');
    expect(lookup?.path).toBe(`${workPath('iliad', 1)}?mode=scholar&view=both&loc=1.1`);
    for (const s of PATHS.flatMap((p) => p.stops)) {
      if (s.path.includes('mode=scholar')) expect(s.path, s.title).toContain('view=both');
    }
  });
  it('says BC/AD, never BCE/CE', () => {
    expect(page).not.toMatch(/\bB?CE\b/);
  });
});

describe('contrast, both themes', () => {
  const css = readFileSync(path.resolve(process.cwd(), '../shared/styles/global.css'), 'utf-8')
    .replace(/\/\*[\s\S]*?\*\//g, '');
  // Each theme's own block, found by its selector, not by declaration order.
  const block = (open: string) => {
    const at = css.indexOf(open);
    expect(at, `no ${open} block`).toBeGreaterThan(-1);
    return css.slice(at, css.indexOf('\n}', at));
  };
  const BLOCKS = { light: block(':root {'), dark: block(':root[data-theme="dark"] {') };
  // Exactly one declaration per token per block: a later one would win in the browser.
  const decl = (name: string, theme: 'light' | 'dark') => {
    const all = [...BLOCKS[theme].matchAll(new RegExp(`^\\s*${name}\\s*:\\s*([^;\\n]+);?`, 'gm'))];
    expect(all.length, `${name} declarations in the ${theme} block`).toBe(1);
    return all[0][1].trim();
  };
  function token(name: string, theme: 'light' | 'dark'): number[] {
    const h = decl(name, theme);
    expect(h, `${name} (${theme}) is a hex colour`).toMatch(/^#[0-9A-Fa-f]{6}$/);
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
    it(`${theme}: the chosen word on --greek-active, mixed as that theme declares it`, () => {
      const m = decl('--greek-active', theme).match(/^color-mix\(in srgb, var\(--accent\) (\d+)%, var\(--page-bg\)\)$/);
      expect(m, '--greek-active is accent over page').not.toBeNull();
      const ground = mix(token('--accent', theme), token('--page-bg', theme), Number(m![1]) / 100);
      expect(ratio(token('--text', theme), ground)).toBeGreaterThanOrEqual(4.5);
    });
  }
});

// The built page, when a build is present (CI's app job runs no build; the
// build job's link check covers it there). Skips loudly when there is none.
describe('the built page', () => {
  const built = path.resolve(process.cwd(), 'dist/start/index.html');
  it('has its sections, a filled texts table and the site index', (ctx) => {
    if (!existsSync(built)) { console.warn('start-page: no dist/start/index.html; built-page checks skipped'); ctx.skip(); }
    const html = readFileSync(built, 'utf-8');
    expect(html.match(/class="gd-sec"/g)?.length).toBe(6);
    expect(html.match(/class="gd-row"/g)?.length).toBeGreaterThanOrEqual(10);
    const rows = [...html.matchAll(/<tr[^>]*>\s*<th scope="row"[^>]*>(\w+)<\/th>\s*<td[^>]*><ul[^>]*>(<li[\s\S]*?)<\/ul><\/td>\s*<td[^>]*><ul[^>]*>(<li[\s\S]*?)<\/ul>/g)];
    expect(rows.map((m) => m[1])).toEqual(['Iliad', 'Odyssey']);
    for (const m of rows) expect((m[3].match(/<li/g) ?? []).length, `${m[1]} translations`).toBe(4);
    expect(html).toContain('aria-label="Site index"');
  });
});

describe('the opening sample', () => {
  const seg = (greek: [number, string][], english?: string) => ({ greek: greek.map(([n, text]) => ({ n, text })), english: english == null ? undefined : { text: english } });

  it('finds lines 1 and 2 across segments, with line 1’s English, footnote markers removed', () => {
    const got = openingSample({ segments: [seg([[1, 'Μῆνιν ἄειδε θεὰ']], 'Sing,[^1.1.1] goddess'), seg([[2, 'οὐλομένην']])] });
    expect(got).toEqual({ lines: [{ n: '1', text: 'Μῆνιν ἄειδε θεὰ' }, { n: '2', text: 'οὐλομένην' }], english: 'Sing, goddess' });
  });
  it('is null when a line is missing, so the page leaves the picture out', () => {
    expect(openingSample({ segments: [seg([[1, 'Μῆνιν']])] })).toBeNull();
    expect(openingSample({ segments: [seg([[1, 'a']]), seg([[1, 'a']])] })).toBeNull();
    expect(openingSample({ segments: [] })).toBeNull();
  });
  it('has no English when the segment has none', () => {
    expect(openingSample({ segments: [seg([[1, 'a'], [2, 'b']])] })?.english).toBeNull();
    expect(openingSample({ segments: [seg([[1, 'a'], [2, 'b']], '   ')] })?.english).toBeNull();
  });
  it('clips at a word boundary, or hard-cuts when there is none, never past the limit', () => {
    expect(clip('short', 120)).toBe('short');
    expect(clip('the wrath do thou sing, O goddess', 20)).toBe('the wrath do thou…');
    expect(clip('x'.repeat(200), 120)).toBe('x'.repeat(120) + '…');
    expect(clip('ab ' + 'x'.repeat(200), 120)).toBe('ab…');
  });
  it('splits a line’s first word without repeating a one-word line', () => {
    expect(splitFirstWord('Μῆνιν ἄειδε θεὰ')).toEqual(['Μῆνιν', ' ἄειδε θεὰ']);
    expect(splitFirstWord('Μῆνιν')).toEqual(['Μῆνιν', '']);
  });
});
