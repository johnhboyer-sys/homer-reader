// John, 2026-12-11: the site names each text by its edition, never by where
// the digital copy came from. This reads the labels a reader can see (the
// Greek source and edition labels in works.ts, and the footer default).
import { describe, expect, it, vi } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

// The deploy build sets PUBLIC_EDITIONS=1, which adds the edition labels.
vi.stubEnv('PUBLIC_EDITIONS', '1');
const { WORKS } = await import('@shared/lib/works');

const BANNED = /TLG|Diogenes|Perseus|Scaife|Gutenberg|Wikisource/i;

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
});
