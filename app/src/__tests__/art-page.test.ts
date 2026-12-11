// The art pages (John, 2026-12-11): every Flaxman plate the site uses, at full
// size, with its title and attribution. Checks that every plate in
// apparatus/art.json is on the grid and has a page, that each link lands on a
// real page and a real line, and that every image is there.
import { describe, it, expect } from 'vitest';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import {
  artPath, artSections, plateImages, platePages, plateStem, readArt, readerPath, webpSize, type Plate,
} from '../lib/art';

const art = readArt();
const named = art.plates.map((p) => [`${p.work} ${p.book}`, p] as const);
const BOOKS = (['iliad', 'odyssey'] as const).flatMap((w) => Array.from({ length: 24 }, (_, i) => `${w} ${i + 1}`));
const source = (file: string) => readFileSync(path.resolve(process.cwd(), 'src', file), 'utf-8');
const hasPage = (p: string) => existsSync(path.resolve(process.cwd(), 'src/pages', `.${p}`, 'index.astro'));

// The lines of each poem, as "book.line".
const iliad = new Set(
  readFileSync('../corpus/greek/Iliad.tsv', 'utf-8').split('\n').map((row) => row.split('\t', 2).join('.')),
);
const odyssey = new Set<string>();
// split() with a group gives [before, "1", book 1, "2", book 2, ...].
const parts = readFileSync('../sources/perseus/tlg0012.tlg002.perseus-grc2.xml', 'utf-8')
  .split(/<div n="(\d+)" type="textpart" subtype="book">/);
for (let i = 1; i < parts.length; i += 2) {
  for (const line of parts[i + 1].matchAll(/<l n="(\d+)"/g)) odyssey.add(`${parts[i]}.${line[1]}`);
}
const LINES = { iliad, odyssey };

describe('the plates', () => {
  it('are one to each of the 48 books', () => {
    expect(art.plates.map((p) => `${p.work} ${p.book}`).sort()).toEqual([...BOOKS].sort());
  });

  it.each(named)('%s has its printed title, plate number and engraver', (_n, plate) => {
    expect(plate.title.length).toBeGreaterThan(5);
    expect(plate.plateNo).toBeGreaterThan(0);
    expect(plate.work === 'iliad' ? ['Tommaso Piroli'] : ['James Parker', 'James Neagle']).toContain(plate.engraver);
  });

  it('give no title and no plate number twice in a poem', () => {
    for (const key of ['title', 'plateNo'] as const) {
      const seen = art.plates.map((p) => `${p.work} ${p[key]}`);
      expect(new Set(seen).size, key).toBe(seen.length);
    }
  });

  it('are credited without naming where the scans were downloaded (2026-12-11)', () => {
    expect(art.credit).toContain('London edition of 1805');
    expect(art.credit).not.toMatch(/Wikimedia|Commons|Internet Archive|archive\.org/i);
  });
});

describe('the grid and the plate pages', () => {
  it('the grid shows every plate once, by book', () => {
    const shown = artSections(art).flatMap((s) => s.plates.map((p) => `${s.work} ${p.book}`));
    expect(shown).toEqual(BOOKS);
    const index = source('pages/art/index.astro');
    expect(index).toContain('const sections = artSections(art);');
    expect(index).toContain('{sections.map(');
    expect(index).toContain('{plates.map(');
    expect(index).toContain('<a href={`${base}${artPath(plate.work, plate.book)}`}>');
  });

  it('every plate has a page, and prev and next walk through all of them', () => {
    expect(source('pages/art/[plate].astro')).toContain('return platePages(readArt());');
    const pages = platePages(art);
    expect(pages.map((p) => `/art/${p.params.plate}/`)).toEqual(
      BOOKS.map((b) => artPath(b.split(' ')[0], Number(b.split(' ')[1]))),
    );
    expect(pages[0].props.prev).toBeUndefined();
    expect(pages.at(-1)!.props.next).toBeUndefined();
    pages.slice(1).forEach((page, i) => {
      expect(page.props.prev).toBe(pages[i].props.plate);
      expect(pages[i].props.next).toBe(page.props.plate);
    });
  });

  it.each(named)('%s: "Read" lands on a line of that book, and the range is real', (_n, plate: Plate) => {
    const [, book, from, to] = plate.linesApprox.match(/^(\d+)\.(\d+)–(\d+)$/)!;
    // Two plates stand at one book and show a scene from another.
    const elsewhere: Record<string, number> = { 'iliad 22': 24, 'odyssey 7': 6 };
    expect(Number(book)).toBe(elsewhere[`${plate.work} ${plate.book}`] ?? plate.book);
    expect(Number(to)).toBeGreaterThanOrEqual(Number(from));
    expect(LINES[plate.work].has(`${book}.${from}`), `${book}.${from}`).toBe(true);
    expect(LINES[plate.work].has(`${book}.${to}`), `${book}.${to}`).toBe(true);
    expect(readerPath(plate)).toBe(`/${plate.work}/book/${book}?loc=${book}.${from}`);
  });

  it('the links to the pages go to pages that exist', () => {
    expect(hasPage('/art/')).toBe(true);
    expect(hasPage('/no-such-page/')).toBe(false);
    expect(source('components/SiteFooter.astro')).toContain('const artHref = `${base}/art/`;');
    expect(source('components/SiteFooter.astro')).toContain('<a href={artHref}>');
    expect(source('components/ReaderShell.astro')).toContain('<a class="bh-art-link" href={`${base}${artPath(workId, n)}`}');
    expect(existsSync(path.resolve(process.cwd(), 'src/pages/[work]/book/[n].astro'))).toBe(true);
  });

  // John, 2026-12-11: also from each poem's page, Go to, Texts & Licences
  // and Start Here's index; not from under the home heroes.
  it('is linked from the poem pages, Texts & Licences and Start Here', () => {
    // The poem page's link lands on that poem's heading in the grid.
    expect(source('components/Landing.astro')).toContain('href={`${base}/art/#art-${workId}`}');
    expect(source('pages/art/index.astro')).toContain('id={`art-${work}`}');
    expect(source('pages/attribution.astro')).toContain('<a href={`${base}/art/`}>');
    expect(source('pages/attribution.astro')).toContain('{readArt().credit}');
    expect(source('pages/start/index.astro')).toContain("{ label: 'Flaxman’s plates', path: '/art/' }");
    // The home page names /art/solid/ for its images and links no art page.
    expect(source('pages/index.astro')).not.toMatch(/\/art(?!\/solid\/)/);
    expect(source('pages/index.astro')).toMatch(/\/art\/solid\//);
  });

  it('is not linked from the header', () => {
    for (const file of ['lib/site-nav.ts', 'components/SiteHeader.astro']) {
      expect(source(file), file).not.toMatch(/['"`}]\/art\b|artPath/);
    }
  });
});

describe('the images', () => {
  const file = (p: string) => path.resolve(process.cwd(), 'public', p);

  it.each(named)('%s: sheet, full scan and solid cuts are there', (_n, plate) => {
    const images = plateImages(plate);
    for (const image of [images.sheet, images.full, images.cut, images.cutSmall]) {
      expect(existsSync(file(image)), image).toBe(true);
    }
    expect(webpSize(file(images.sheet)).width).toBe(2600);
    // PNG: width and height stand at bytes 16 and 20. One sheet is upright.
    const png = readFileSync(file(images.full));
    expect([png.readUInt32BE(16), png.readUInt32BE(20)].sort()).toEqual([5100, 7014]);
  });

  it('a plate with a line weight for phones has that file', () => {
    const weights = JSON.parse(readFileSync('../scripts/flaxman-weights.json', 'utf-8')) as Record<string, Record<string, string>>;
    const picked = art.plates.filter((p) => weights[plateStem(p)]?.['full-phone']);
    expect(picked.length).toBeGreaterThan(0);
    for (const plate of picked) expect(plateImages(plate).cutPhone).toBe(`art/solid/${plateStem(plate)}-phone.webp`);
  });
});
