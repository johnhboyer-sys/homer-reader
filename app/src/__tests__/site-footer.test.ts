import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const pages = [
  'pages/index.astro',
  'pages/404.astro',
  'pages/advanced.astro',
  'pages/phrases.astro',
  'pages/enjambment/index.astro',
  'pages/search.astro',
  'pages/attribution.astro',
  'pages/maps/index.astro',
  'pages/support.astro',
  'pages/repetitions/index.astro',
  'pages/places/index.astro',
  'pages/saved.astro',
  'pages/about/index.astro',
  'pages/art/index.astro',
  'pages/art/[plate].astro',
  'pages/start/index.astro',
  'pages/lemma/index.astro',
  'pages/characters/index.astro',
  'pages/timeline/index.astro',
  'pages/genealogies/index.astro',
  'pages/vocabulary/index.astro',
  'pages/vocabulary/iliad/index.astro',
  'pages/vocabulary/odyssey/index.astro',
  'pages/formulas/index.astro',
  'pages/formulas/iliad/index.astro',
  'pages/formulas/odyssey/index.astro',
  'components/SeoLanding.astro',
  'components/LemmaPage.astro',
  'components/Landing.astro',
];

describe('shared site footer', () => {
  it.each(pages)('%s imports and renders SiteFooter once', (page) => {
    const source = readFileSync(path.resolve(process.cwd(), 'src', page), 'utf8');
    expect(source).toMatch(/^import SiteFooter from ['"][^'"]*\/SiteFooter\.astro['"];/m);
    expect(source.match(/<SiteFooter(?=\s|\/>)/g)).toHaveLength(1);
  });

  it('keeps the reader footer separate', () => {
    const source = readFileSync(path.resolve(process.cwd(), 'src/components/ReaderShell.astro'), 'utf8');
    expect(source).not.toMatch(/\bSiteFooter\b/);
  });

  // CLS 0.10 on /maps/ and /search/ (2026-12-05): an island that fills in
  // after load left the footer in the first screen, then pushed it out.
  it.each([
    ['src/pages/maps/index.astro', 'maps-island'],
    ['src/pages/search.astro', 'search-island'],
  ])('%s holds a screen of height above the footer', (file, cls) => {
    const source = readFileSync(path.resolve(process.cwd(), file), 'utf8');
    // Screen only (print keeps its natural height), with a vh fallback for Safari < 15.4.
    expect(source).toContain(`@media screen { .${cls} { min-height: 100vh; min-height: 100svh; } }`);
    expect(source.indexOf(`class="${cls}"`)).toBeGreaterThan(-1);
    expect(source.indexOf(`class="${cls}"`)).toBeLessThan(source.indexOf('<SiteFooter'));
  });

  // The footer names each Greek text by its edition, not by where the copy came from.
  it('names both Greek editions by default', () => {
    const source = readFileSync(path.resolve(process.cwd(), 'src/components/SiteFooter.astro'), 'utf8');
    expect(source).toContain("'Greek text: Iliad, Allen (1931); Odyssey, Murray (1919, CC BY-SA)'");
  });
});
