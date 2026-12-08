// Greek search of a chosen edition. Indexes sit at <work>/<edition.path>search/
// (the reference path is ''), keyed <work>@<ed> so two editions never share a
// memo. Homer builds no search-shards; a search must not ask for one.
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { ComboOptions, ComboSlot } from '../lib/search';

vi.mock('../lib/works', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../lib/works')>();
  const iliad = actual.getWork('iliad');
  const withEds = iliad && {
    ...iliad,
    greekEditions: [
      { id: 'allen', short: 'Allen 1931', full: 'Allen.', path: '' },
      { id: 'murray-loeb', short: 'Murray 1924–25', full: 'Murray.', path: 'ed/murray-loeb/', pairs: ['murray'] },
    ],
  };
  return {
    ...actual,
    getWork: (id: string) => (id === 'iliad' ? withEds : actual.getWork(id)),
  };
});

const { edKey, greekEditionOf, greekHitForms, search, searchCombo, searchGrammar, searchPhraseVariants } = await import('../lib/search');

const meta = (id: string) => [{ id, book: 1, column: '1' }];
const offsets = (chapter: string) => ({
  token_count: 2,
  seg_base_offset: [0],
  segments: [{ book: 1, column: '1', line_runs: [[1, 2]] }],
  book_bounds: [{ book: 1, start: 0 }],
  chapter_bounds: [{ book: 1, chapter, start: 0, accuracy: 'exact' }],
});

const files: Record<string, unknown> = {
  'iliad/search/meta.json': meta('ref-1'),
  'iliad/search/greek_form.json': { allos: [[0, 0]] },
  'iliad/search/greek_lemma.json': {},
  'iliad/search/offsets.json': offsets('9-20'),
  'iliad/search/english.json': { justice: [[0, 0]] },
  'iliad/ed/murray-loeb/search/meta.json': meta('ed-1'),
  'iliad/ed/murray-loeb/search/greek_form.json': { zaza: [[0, 0]], allos: [[0, 1]] },
  'iliad/ed/murray-loeb/search/greek_lemma.json': { zaza: [[0, 0]], baba: [[0, 1]] },
  'iliad/ed/murray-loeb/search/offsets.json': offsets('1-5'),
  'odyssey/search/meta.json': meta('od-1'),
  'odyssey/search/greek_form.json': { zaza: [[0, 0]] },
  'odyssey/search/offsets.json': offsets('1-8'),
  // The lemma map: each word is its own headword (searchPhraseVariants).
  'lemma-map/z.json': { zaza: ['zaza'] },
  'lemma-map/b.json': { baba: ['baba'] },
};

const grammarDict = {
  token_count: 2,
  width: 2,
  categories: ['number'],
  reserved: { unkeyed: 0, unanalysed: 0 },
  sigs: [[{ number: ['dual'] }], []],
};
const grammarCol = Uint16Array.from([0, 1]);

const asked: string[] = [];
function stubFetch() {
  asked.length = 0;
  vi.stubGlobal('fetch', vi.fn(async (input: string) => {
    const path = String(input).replace(/^.*?\/data\//, '');
    asked.push(path);
    if (path.endsWith('/grammar-col.bin') && path.startsWith('iliad/ed/murray-loeb/')) {
      const buf = grammarCol.buffer.slice(grammarCol.byteOffset, grammarCol.byteOffset + grammarCol.byteLength);
      return { ok: true, status: 200, arrayBuffer: async () => buf } as Response;
    }
    if (path.endsWith('/grammar-dict.json') && path.startsWith('iliad/ed/murray-loeb/')) {
      return { ok: true, status: 200, json: async () => grammarDict } as Response;
    }
    return path in files
      ? { ok: true, status: 200, json: async () => files[path] } as Response
      : { ok: false, status: 404, json: async () => ({}) } as Response;
  }));
}
afterEach(() => vi.unstubAllGlobals());

const noShards = () => expect(asked.filter((p) => p.includes('search-shards'))).toEqual([]);

describe('edKey and greekEditionOf', () => {
  it('keys a non-reference edition and leaves the reference and a work without it bare', () => {
    expect(edKey('iliad', 'murray-loeb')).toBe('iliad@murray-loeb');
    expect(edKey('iliad', 'allen')).toBe('iliad');
    expect(edKey('iliad', null)).toBe('iliad');
    expect(edKey('odyssey', 'murray-loeb')).toBe('odyssey');
  });

  it('returns the edition only when the work holds it and the query has no English', () => {
    expect(greekEditionOf('iliad', 'murray-loeb', false)).toBe('murray-loeb');
    expect(greekEditionOf('iliad', 'allen', false)).toBeUndefined();
    expect(greekEditionOf('iliad', 'nobody', false)).toBeUndefined();
    expect(greekEditionOf('iliad', 'murray-loeb', true)).toBeUndefined();
    expect(greekEditionOf('odyssey', 'murray-loeb', false)).toBeUndefined();
    expect(greekEditionOf('iliad', null, false)).toBeUndefined();
  });
});

describe('search() on an edition', () => {
  it('finds a word only the edition indexes, tags it, and does not fetch search-shards', async () => {
    stubFetch();
    const out = await search('ζαζα', '', 'all', 'all', 'or', ['iliad', 'odyssey'], 'form', false, undefined, 'murray-loeb');
    const iliad = out.results.find((r) => r.work === 'iliad')!;
    expect(iliad).toMatchObject({ work: 'iliad', ed: 'murray-loeb', meta: { id: 'ed-1' }, grkPositions: [0] });
    const odyssey = out.results.find((r) => r.work === 'odyssey')!;
    expect(odyssey.ed).toBeUndefined();
    expect(odyssey.meta.id).toBe('od-1');
    expect(asked).toContain('iliad/ed/murray-loeb/search/greek_form.json');
    expect(asked).toContain('iliad/ed/murray-loeb/search/meta.json');
    expect(asked).not.toContain('iliad/search/greek_form.json');
    expect(asked).toContain('odyssey/search/greek_form.json');
    noShards();
  });

  it('finds nothing in the main text, and a search with English stays on the reference', async () => {
    stubFetch();
    const main = await search('ζαζα', '', 'all', 'all', 'or', ['iliad'], 'form', false, undefined, null);
    expect(main.results).toEqual([]);
    expect(asked.some((p) => p.includes('/ed/'))).toBe(false);
    noShards();

    stubFetch();
    const both = await search('ζαζα', 'justice', 'all', 'all', 'or', ['iliad'], 'form', false, undefined, 'murray-loeb');
    expect(both.results.every((r) => r.ed === undefined)).toBe(true);
    expect(both.mainText).toEqual(['iliad']);
    expect(asked.some((p) => p.includes('/ed/'))).toBe(false);
    expect(asked).toContain('iliad/search/english.json');
  });

  it('reads an edition hit’s form from the edition index', async () => {
    stubFetch();
    const out = await search('ζαζα', '', 'all', 'all', 'or', ['iliad'], 'form', false, undefined, 'murray-loeb');
    const forms = await greekHitForms(out.results, 'ζαζα', 'form');
    expect(forms.failedWorks).toEqual([]);
    expect(forms.byResult.get('iliad:ed-1')).toEqual(['zaza']);
  });
});

describe('Near on an edition', () => {
  const slots: ComboSlot[] = [
    { kind: 'form', terms: ['ζαζα'] },
    { kind: 'form', terms: ['ἄλλος'], relation: 'near' },
  ];
  const opts: ComboOptions = { window: 5, unit: 'words', ordered: false };

  it('reads the edition’s form index and offsets, and tags the hit', async () => {
    stubFetch();
    const out = await searchCombo(slots, opts, ['iliad'], 'murray-loeb');
    expect(out.failedWorks).toEqual([]);
    expect(out.results).toHaveLength(1);
    expect(out.results[0]).toMatchObject({
      work: 'iliad', ed: 'murray-loeb', meta: { id: 'ed-1' },
    });
    expect(out.results[0].grkPositions).toEqual(expect.arrayContaining([0, 1]));
    expect(asked).toContain('iliad/ed/murray-loeb/search/offsets.json');
    expect(asked).not.toContain('iliad/search/offsets.json');
    expect(asked).not.toContain('iliad/search/greek_form.json');
    noShards();
  });

  it('finds nothing when the main text is selected', async () => {
    stubFetch();
    const out = await searchCombo(slots, opts, ['iliad'], null);
    expect(out.results).toEqual([]);
    expect(asked.some((p) => p.includes('/ed/'))).toBe(false);
  });
});

describe('searchGrammar on an edition', () => {
  it('reads the edition’s grammar files and tags the hit', async () => {
    stubFetch();
    const out = await searchGrammar({ number: 'dual' }, ['iliad'], 'murray-loeb');
    expect(out.failedWorks).toEqual([]);
    expect(out.results[0]).toMatchObject({ work: 'iliad', ed: 'murray-loeb', meta: { id: 'ed-1' }, grkPositions: [0] });
    expect(asked).toContain('iliad/ed/murray-loeb/search/grammar-dict.json');
    expect(asked).toContain('iliad/ed/murray-loeb/search/grammar-col.bin');
    expect(asked.some((p) => p.startsWith('iliad/search/'))).toBe(false);
    noShards();
  });
});

describe('ed in the search URL', () => {
  it('round-trips with a Greek search, is dropped without one, and keeps two saved searches apart', async () => {
    const { decodeSearchUrl, encodeSearchUrl, emptyUrlSearch } = await import('../lib/search-url');
    const { canonicalUrl } = await import('../lib/saved-searches');
    const all = ['iliad', 'odyssey'];
    const s = { ...emptyUrlSearch(all), grk: 'ἄναξ', ed: 'murray-loeb' };
    const qs = encodeSearchUrl(s, all);
    expect(new URLSearchParams(qs).get('ed')).toBe('murray-loeb');
    expect(decodeSearchUrl(`?${qs}`, all).ed).toBe('murray-loeb');
    expect(decodeSearchUrl('?g=x', all).ed).toBeNull();
    expect(encodeSearchUrl({ ...emptyUrlSearch(all), eng: 'king', ed: 'murray-loeb' }, all)).not.toContain('ed=');
    expect(canonicalUrl(`/search?${qs}`)).not.toBe(canonicalUrl(`/search?${encodeSearchUrl({ ...s, ed: null }, all)}`));
  });
});

describe('widening a phrase on an edition', () => {
  // Sol, 2026-12-07: "any inflection" read the main text's lemma index
  // whatever text the search had read.
  it('reads the edition’s lemma index and tags the hit', async () => {
    stubFetch();
    const out = await searchPhraseVariants('ζαζα βαβα', ['iliad'], undefined, 'murray-loeb');
    expect(out.results).toHaveLength(1);
    expect(out.results[0]).toMatchObject({ work: 'iliad', ed: 'murray-loeb', meta: { id: 'ed-1' }, grkPositions: [0, 1] });
    expect(asked).toContain('iliad/ed/murray-loeb/search/greek_lemma.json');
    expect(asked).not.toContain('iliad/search/greek_lemma.json');

    stubFetch();
    const main = await searchPhraseVariants('ζαζα βαβα', ['iliad'], undefined, null);
    expect(main.results).toEqual([]);
    expect(asked.some((p) => p.includes('/ed/'))).toBe(false);
  });

  it('drops an ed= no work holds from the address', async () => {
    const { decodeSearchUrl } = await import('../lib/search-url');
    expect(decodeSearchUrl('?g=x&ed=..%2F..%2Fx', ['iliad', 'odyssey']).ed).toBeNull();
    expect(decodeSearchUrl('?g=x&ed=allen', ['iliad', 'odyssey']).ed).toBeNull();
    expect(decodeSearchUrl('?g=x&ed=murray-loeb', ['odyssey']).ed).toBeNull();
    expect(decodeSearchUrl('?g=x&ed=murray-loeb', ['iliad']).ed).toBe('murray-loeb');
  });

  // Sol, 2026-12-07 recheck: the check ran over the whole site, so a search
  // of the Odyssey alone kept Murray's Iliad and saved as a second search.
  it('keeps ed= only when a searched work holds it, in both directions', async () => {
    const { decodeSearchUrl, encodeSearchUrl, emptyUrlSearch } = await import('../lib/search-url');
    const all = ['iliad', 'odyssey'];
    const combo = 'c=f%3Alogos&c=f%3Aergon';
    expect(decodeSearchUrl(`?${combo}&w=odyssey&ed=murray-loeb`, all).ed).toBeNull();
    expect(decodeSearchUrl(`?g=x&w=-iliad&ed=murray-loeb`, all).ed).toBeNull();
    expect(decodeSearchUrl(`?${combo}&w=iliad&ed=murray-loeb`, all).ed).toBe('murray-loeb');
    expect(decodeSearchUrl(`?g=x&w=-odyssey&ed=murray-loeb`, all).ed).toBe('murray-loeb');
    expect(decodeSearchUrl(`?g=x&ed=murray-loeb`, all).ed).toBe('murray-loeb');

    const odyssey = { ...emptyUrlSearch(all), grk: 'x', works: ['odyssey'], ed: 'murray-loeb' };
    expect(encodeSearchUrl(odyssey, all)).not.toContain('ed=');
    expect(encodeSearchUrl({ ...odyssey, works: ['iliad'] }, all)).toContain('ed=murray-loeb');
  });
});
