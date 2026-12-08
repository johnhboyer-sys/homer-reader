// The poem page's GREEK row names the editions, editor and year, not the
// digital source (John, 2026-12-07: "Perseus??? This should be giving the
// actual editions ... and have years by the editors names").
import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { getWork, greekEditionNames, type Work } from '@shared/lib/works';

describe('greekEditionNames', () => {
  it('the Odyssey names Murray 1919, not Perseus', () => {
    expect(greekEditionNames(getWork('odyssey')!)).toEqual([{ name: 'Murray', year: '1919' }]);
  });
  it('the Iliad names Allen 1931, then Murray 1924–25 when it carries editions', () => {
    const iliad = getWork('iliad')!;
    expect(greekEditionNames({ ...iliad, greekEditions: undefined })).toEqual([{ name: 'Allen', year: '1931' }]);
    const withEds: Work = { ...iliad, greekEditions: [
      { id: 'allen', short: 'Allen 1931', full: '', path: '', editor: 'Allen', year: '1931' },
      { id: 'murray-loeb', short: 'Murray 1924–25', full: '', path: 'ed/murray-loeb/', editor: 'Murray', year: '1924–25' },
    ] };
    expect(greekEditionNames(withEds)).toEqual([{ name: 'Allen', year: '1931' }, { name: 'Murray', year: '1924–25' }]);
  });
});

describe('the poem page', () => {
  const src = readFileSync(path.resolve(process.cwd(), 'src/components/Landing.astro'), 'utf-8');
  it('renders the Greek row from greekEditionNames', () => {
    expect(src).toContain('greekEditionNames(work)');
  });
  it('sets the links just after the names on desktop, not at the far edge', () => {
    expect(src).toMatch(/\.lp-read \{[^}]*grid-template-columns: max-content minmax\(0, max-content\) max-content/);
  });
});

// John, 2026-12-07: "when two columns are visible, I want a light vertical rule
// between them and Left column: Books 1-12. Right column: Books 13-24."
describe('the poem page book list', () => {
  const src = readFileSync(path.resolve(process.cwd(), 'src/components/Landing.astro'), 'utf-8');
  const css = Array.from(src.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)).map((m) => m[1]).join('\n');
  it('fills column by column: the first half of the books on the left', () => {
    expect(src).toMatch(/grid-template-rows: repeat\(\$\{half\}, auto\)/);
    expect(css).toMatch(/\.book-list \{[^}]*grid-auto-flow: column/);
  });
  it('rules the right column off with a light line, only in two columns', () => {
    expect(src).toMatch(/class=\{i >= half \? 'bl-right' : undefined\}/);
    expect(css).toMatch(/\.book-list \.bl-right \{[^}]*border-left: 1px solid var\(--border\)/);
    expect(css).toMatch(/@media \(max-width: 900px\) \{[\s\S]*?\.book-list \.bl-right \{[^}]*border-left: 0/);
    // The inline grid-template-rows must lose to the one-column reset.
    expect(css).toMatch(/@media \(max-width: 900px\) \{[\s\S]*?grid-template-rows: none !important/);
  });
});
