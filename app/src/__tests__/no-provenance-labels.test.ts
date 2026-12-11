// John, 2026-12-11: the site names each text by its edition, never by where
// the digital copy came from. This reads the labels a reader can see (the
// Greek source and edition labels in works.ts, and the footer default) and
// the pages that describe the texts. "Keep the one credit" (John, same day):
// Texts & Licences alone names the Perseus Digital Library, and only as the
// licensor in its Creative Commons credits.
import { describe, expect, it, vi } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

// The deploy build sets PUBLIC_EDITIONS=1, which adds the edition labels.
vi.stubEnv('PUBLIC_EDITIONS', '1');
const { WORKS } = await import('@shared/lib/works');

const BANNED = /TLG|Thesaurus Linguae|Diogenes|Perseus|Scaife|greekLit|Gutenberg|Wikisource/i;

describe('reader-visible labels name editions, not sources', () => {
  const labels: [string, string][] = [];
  for (const w of WORKS) {
    const { short, full, licence } = w.greekSource;
    labels.push([`${w.id} greekSource.short`, short], [`${w.id} greekSource.full`, full], [`${w.id} greekSource.licence`, licence]);
    labels.push([`${w.id} greekEdition`, w.greekEdition]);
    if (w.greekLabel) labels.push([`${w.id} greekLabel`, w.greekLabel]);
    for (const e of w.greekEditions ?? []) {
      labels.push([`${w.id}/${e.id} short`, e.short], [`${w.id}/${e.id} full`, e.full], [`${w.id}/${e.id} credit`, e.credit ?? '']);
    }
    for (const t of w.translations) labels.push([`${w.id}/${t.id} name`, t.name]);
  }

  it('collects labels to check', () => {
    expect(labels.length).toBeGreaterThan(25);
  });

  it.each(labels)('%s', (_name, text) => {
    expect(text).not.toMatch(BANNED);
  });

  it('the footer default names none', () => {
    const source = readFileSync(path.resolve(process.cwd(), 'src/components/SiteFooter.astro'), 'utf8');
    const m = source.match(/greek = '([^']*)'/);
    expect(m).not.toBeNull();
    expect(m![1]).not.toMatch(BANNED);
  });

  const src = (rel: string) => readFileSync(path.resolve(process.cwd(), 'src', rel), 'utf8');

  it.each([
    'pages/about/index.astro',
    'pages/the-iliad-in-greek-and-english/index.astro',
    'pages/the-odyssey-in-greek-and-english/index.astro',
    'components/Landing.astro',
    'components/ReaderShell.astro',
    'components/SiteFooter.astro',
  ])('%s names none', (rel) => {
    expect(src(rel)).not.toMatch(BANNED);
  });

  it('Texts & Licences names Perseus only as a licensor, and no other source', () => {
    const page = src('pages/attribution.astro');
    // Each paragraph, list item or quoted citation that names Perseus must
    // be a licence credit: it says "licensed by" and links a CC BY-SA deed.
    const blocks = page.split(/<(?:p|li|blockquote)\b[^>]*>/).filter((b) => /Perseus/i.test(b));
    expect(blocks.length).toBe(3);
    for (const b of blocks) {
      expect(b, b).toMatch(/[Ll]icensed by the/);
      expect(b, b).toContain('https://creativecommons.org/licenses/by-sa/');
    }
    // Outside the licensor's name and the two links those credits carry
    // (each to the licensed text itself), no source is named anywhere on
    // the page.
    const credits = /Perseus Digital Library|https:\/\/github\.com\/PerseusDL\/(?:lexica\/tree\/master\/CTS_XML_TEI\/perseus\/pdllex\/grc\/lsj|canonical-greekLit\/tree\/master\/data\/tlg0012)"/g;
    expect(page.match(credits)?.length).toBe(5);
    expect(page.replace(credits, '')).not.toMatch(BANNED);
    // The archive.org named on the page is where the recitation is hosted
    // (the audio credit), not where a text came from.
    const archive = page.split('\n').filter((l) => /archive\.org/.test(l));
    for (const l of archive) expect(l, l).toMatch(/his archive\.org uploads|archive\.org page for its exact version/);
  });
});
