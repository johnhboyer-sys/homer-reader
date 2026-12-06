import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const pages = [
  'pages/index.astro',
  'pages/404.astro',
  'pages/advanced.astro',
  'pages/phrases.astro',
  'pages/search.astro',
  'pages/attribution.astro',
  'pages/maps/index.astro',
  'pages/support.astro',
  'pages/repetitions/index.astro',
  'pages/places/index.astro',
  'pages/saved.astro',
  'pages/about/index.astro',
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
});
