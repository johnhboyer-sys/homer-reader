// The enjambment index: repeated phrases that run across a verse end. The two
// tests the page stands on come first: a phrase inside one verse is never
// counted as crossing, and a real crossing (Il. 2.676/677) is never missed.
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { buildEnjambment, type WorkText } from '../lib/enjambment-build';
import { acrossOf, placesOf, shareLabel, viewRows, type View } from '../lib/enjambment';
import type { Offsets } from '../lib/search';

// A work from its verses, by book: tokens at their places in the line.
function work(...books: [number, [number, string][]][]): WorkText {
  const texts = books.map(([, verses]) => verses.map(([n, text]) => ({
    n, text,
    tokens: [...text.matchAll(/[\p{L}\p{M}'’ʼ]+/gu)].map((m) => ({ t: m[0], o: m.index!, k: '' })),
  })));
  const runs = texts.map((lines) => lines.map((l) => [l.n, l.tokens.length] as [number, number]));
  const sizes = runs.map((r) => r.reduce((n, [, count]) => n + count, 0));
  const base = sizes.map((_, i) => sizes.slice(0, i).reduce((n, x) => n + x, 0));
  const offsets: Offsets = {
    token_count: base[base.length - 1] + sizes[sizes.length - 1],
    seg_base_offset: base,
    segments: books.map(([book], i) => ({ book, column: String(book), line_runs: runs[i] })),
    book_bounds: books.map(([book], i) => ({ book, start: base[i] })),
  };
  return { offsets, books: texts };
}

// Five verses of the Iliad as printed. Word numbers: 2.1 is 0-7, 2.676 is 8-17,
// 2.677 is 18-24, 9.498 is 25-33, 9.499 is 34-40.
const ILIAD = work(
  [2, [
    [1, 'Ἄλλοι μέν ῥα θεοί τε καὶ ἀνέρες ἱπποκορυσταὶ'],
    [676, "Οἳ δ' ἄρα Νίσυρόν τ' εἶχον Κράπαθόν τε Κάσον τε"],
    [677, 'καὶ Κῶν Εὐρυπύλοιο πόλιν νήσους τε Καλύδνας,'],
  ]],
  [9, [
    [498, 'τῶν περ καὶ μείζων ἀρετὴ τιμή τε βίη τε.'],
    [499, 'καὶ μὲν τοὺς θυέεσσι καὶ εὐχωλῇς ἀγανῇσι'],
  ]],
);
const TE_KAI = 4;           // 2.1, inside the verse
const KASON_TE_KAI = 17;    // 2.676/677, across the verse end
const TE_STOP_KAI = 33;     // 9.498/499, across, but the sentence ends there
const build = (occ: Record<string, Record<string, number[]>>, texts: Record<string, WorkText> = { iliad: ILIAD }) =>
  buildEnjambment(Object.entries(occ), texts);

const ANY: View = { poem: '', minimum: 1, ends: 'any', sort: 'share', query: '' };

describe('what counts as crossing', () => {
  it('a phrase inside a single verse does not cross', () => {
    const { data } = build({ 'te kai': { iliad: [TE_KAI] } });
    expect(data.rows).toEqual([]);
    expect(data.totals.crossing).toBe(0);
  });

  it('a real crossing is found: Il. 2.676/677, Κάσον τε / καὶ Κῶν', () => {
    const { data, verses } = build({ 'te kai': { iliad: [TE_KAI, KASON_TE_KAI - TE_KAI] } });
    const [row] = viewRows(data.rows, ANY);
    expect(row).toMatchObject({ total: 2, within: 1, across: 1, share: 0.5 });
    const crossing = placesOf(row.row, '').find((p) => p.kind === 'runs')!;
    expect(crossing).toMatchObject({ work: 'iliad', book: 2, line: 676, next: 677 });
    // The words the page marks are the phrase and nothing else.
    expect(verses.iliad['2.676'].slice(crossing.from)).toBe('τε');
    expect(verses.iliad['2.677'].slice(0, crossing.to)).toBe('καὶ');
    expect(row.row.t).toBe('τε / καὶ');
  });

  it('a phrase that fills its verse to the last word, or starts on the first, stays inside', () => {
    // εἶχον Κράπαθόν τε Κάσον τε ends 2.676; καὶ Κῶν opens 2.677.
    const { data } = build({ 'eixon krapaqon te kason te': { iliad: [13] }, 'kai kwn': { iliad: [18] } });
    expect(data.rows).toEqual([]);
  });

  it('a phrase of several words crosses wherever in it the verse ends', () => {
    const { data } = build({ 'kason te kai': { iliad: [16] }, 'te kai kwn eurupuloio': { iliad: [17] } });
    // Both cross at the same verse end and nowhere else: one place, one row,
    // the longer phrase standing for it.
    expect(data.rows.map((r) => r.t)).toEqual(['τε / καὶ Κῶν Εὐρυπύλοιο']);
    expect(data.totals).toMatchObject({ phrases: 2, crossing: 2 });
  });

  it('keeps a shorter phrase that also stands somewhere the longer does not', () => {
    const { data } = build({ 'kason te kai': { iliad: [16] }, 'te kai': { iliad: [TE_KAI, KASON_TE_KAI - TE_KAI] } });
    expect(data.rows.map((r) => r.k).sort()).toEqual(['kason te kai', 'te kai']);
  });

  it('cites the verses by their own numbers across a gap in the numbering', () => {
    // The Odyssey has no 10.456.
    const odyssey = work([10, [
      [455, 'ἡ δέ μευ ἄγχι στᾶσα προσηύδα δῖα θεάων·'],
      [457, 'μηκέτι νῦν θαλερὸν γόον ὄρνυτε· οἶδα καὶ αὐτὴ'],
    ]]);
    const { data } = build({ 'qeawn mhketi': { odyssey: [7] } }, { odyssey });
    expect(placesOf(data.rows[0], '')[0]).toMatchObject({ line: 455, next: 457 });
  });

  it('refuses books that do not fit the word numbers', () => {
    const wrong = { ...ILIAD, books: [ILIAD.books[0].slice(1), ILIAD.books[1]] };
    expect(() => build({ 'te kai': { iliad: [TE_KAI] } }, { iliad: wrong })).toThrow(/iliad/);
  });
});

describe('where the sentence ends at the verse end', () => {
  const { data } = build({ 'te kai': { iliad: [TE_KAI, KASON_TE_KAI - TE_KAI, TE_STOP_KAI - KASON_TE_KAI] } });

  it('is kept apart from a sentence that runs on', () => {
    expect(placesOf(data.rows[0], '').map((p) => p.kind)).toEqual(['within', 'runs', 'stops']);
  });
  it('is left out of the crossings unless the reader asks for every verse end', () => {
    expect(viewRows(data.rows, { ...ANY, ends: 'runs' })[0]).toMatchObject({ total: 3, across: 1 });
    expect(viewRows(data.rows, { ...ANY, ends: 'any' })[0]).toMatchObject({ total: 3, across: 2 });
  });
  it('reads a full stop, a raised dot and a question mark as stops; a comma, a dash and nothing as none', () => {
    const kindAfter = (mark: string) => {
      const w = work([1, [[1, `θεοί τε${mark}`], [2, 'καὶ θεοί']]]);
      return placesOf(build({ 'te kai': { iliad: [1] } }, { iliad: w }).data.rows[0], '')[0].kind;
    };
    expect(['.', '·', '\u0387', ';', '\u037e'].map(kindAfter)).toEqual(Array(5).fill('stops'));
    expect(['', ',', '—'].map(kindAfter)).toEqual(Array(3).fill('runs'));
  });
});

describe('the list the page shows', () => {
  // The second work is made up, not the Odyssey: only its line breaks matter.
  const texts = { iliad: ILIAD, odyssey: work([1, [[1, 'θεοί τε'], [2, 'καὶ θεοί τε καὶ'], [3, 'ἄνδρες']]]) };
  // τε καὶ: Il. once inside, once running on; Od. once running on, once inside.
  const { data } = build({
    'te kai': { iliad: [TE_KAI, KASON_TE_KAI - TE_KAI], odyssey: [1, 3] },
    'kai andres': { odyssey: [5] },
    'qeoi te kai': { odyssey: [0, 3] },
  }, texts);

  it('counts one poem alone when one is chosen, the lowest count with it', () => {
    const both = viewRows(data.rows, { ...ANY, query: 'te kai' }).find((r) => r.row.k === 'te kai')!;
    expect(both).toMatchObject({ total: 4, within: 2, across: 2 });
    const il = viewRows(data.rows, { ...ANY, poem: 'iliad' });
    expect(il.map((r) => [r.row.k, r.total, r.across])).toEqual([['te kai', 2, 1]]);
    expect(viewRows(data.rows, { ...ANY, poem: 'iliad', minimum: 3 })).toEqual([]);
  });
  it('puts the highest share first, and the commoner of two equal ones', () => {
    expect(viewRows(data.rows, ANY).map((r) => r.row.k)).toEqual(['kai andres', 'te kai', 'qeoi te kai']);
  });
  it('sorts by crossings, by count and by the alphabet', () => {
    const order = (sort: View['sort']) => viewRows(data.rows, { ...ANY, sort }).map((r) => r.row.k);
    expect(order('across')[0]).toBe('te kai');
    expect(order('total')).toEqual(['te kai', 'qeoi te kai', 'kai andres']);
    expect(order('alphabetical')).toEqual(['kai andres', 'qeoi te kai', 'te kai']);
  });
  it('finds whole or half-typed words, Greek or Latin, anywhere in the phrase', () => {
    const keys = (query: string) => viewRows(data.rows, { ...ANY, query }).map((r) => r.row.k);
    expect(keys('τε καί')).toEqual(['te kai', 'qeoi te kai']);
    expect(keys('te ka')).toEqual(['te kai', 'qeoi te kai']);
    expect(keys('e kai')).toEqual([]);
  });
  it('every number is the length of a list the row can open', () => {
    for (const v of viewRows(data.rows, ANY)) {
      const places = placesOf(v.row, '');
      expect(places).toHaveLength(v.total);
      expect(places.filter((p) => p.kind === 'within')).toHaveLength(v.within);
      expect(acrossOf(places, 'any')).toHaveLength(v.across);
    }
  });
  it('never rounds a share up to all or down to none', () => {
    expect([1, 0.999, 0.89, 15 / 526, 0.001].map(shareLabel)).toEqual(['100%', '99%', '89%', '3%', '<1%']);
  });
});

// The built corpus, where there is one (shared CI has none).
const DATA = path.resolve(process.cwd(), '../app/public/data');
const built = existsSync(path.join(DATA, 'ngrams/form/occ'));
if (!built) console.warn('enjambment.test: no built corpus at app/public/data; the whole-corpus counts were NOT checked');

describe.skipIf(!built)('the built corpus', () => {
  const json = (p: string) => JSON.parse(readFileSync(path.join(DATA, p), 'utf-8'));
  const texts: Record<string, WorkText> = {};
  const occ: [string, Record<string, number[]>][] = [];
  if (built) {
    for (const w of ['iliad', 'odyssey']) {
      texts[w] = {
        offsets: json(`${w}/search/offsets.json`),
        books: readdirSync(path.join(DATA, w)).filter((f) => /^book-\d+\.json$/.test(f)).sort()
          .flatMap((f) => json(`${w}/${f}`).segments.map((s: any) => s.greek)),
      };
    }
    for (const f of readdirSync(path.join(DATA, 'ngrams/form/occ'))) occ.push(...Object.entries(json(`ngrams/form/occ/${f}`)) as any);
  }

  it('τε καί: 526 in all, 511 inside a verse, 15 across a verse end, Il. 2.676/677 among them', () => {
    const { data } = buildEnjambment(occ, texts);
    const te = viewRows(data.rows, { ...ANY, query: 'te kai' }).find((r) => r.row.k === 'te kai')!;
    expect(te).toMatchObject({ total: 526, within: 511, across: 15 });
    const at = placesOf(te.row, '').filter((p) => p.kind !== 'within').map((p) => `${p.work} ${p.book}.${p.line}`);
    expect(at).toContain('iliad 2.676');
  }, 30_000);
});
