// The search page's Greek-text picker, scene placement, heading and reader
// link. Fixtures stand in for the edition data the pipeline writes.
import { fireEvent, render, waitFor } from '@testing-library/svelte';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { BookData, GreekLine } from '../lib/data';

vi.mock('../lib/works', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../lib/works')>();
  const base = actual.WORKS.find((w) => w.id === 'iliad')!;
  const iliad = {
    ...base,
    greekEditions: [
      { id: 'allen', short: 'Allen 1931', full: 'Allen.', path: '' },
      { id: 'murray-loeb', short: 'Murray 1924–25', full: 'Murray.', path: 'ed/murray-loeb/', pairs: ['murray'] },
      { id: 'pairless-ed', short: 'Pairless text', full: 'A text with no paired translation.', path: 'ed/pairless/' },
      // As von der Mühll's Odyssey: no translation's default, but chosen
      // beside any (John, 2026-12-07). Its data is the pairless text's.
      { id: 'beside-any-ed', short: 'Beside-any text', full: 'A text any translation may stand beside.', path: 'ed/pairless/', besideAny: true },
    ],
  };
  const WORKS = actual.WORKS.map((w) => (w.id === 'iliad' ? iliad : w));
  return { ...actual, WORKS, getWork: (id: string) => WORKS.find((w) => w.id === id) };
});

const { default: Search } = await import('../components/Search.svelte');

const line = (n: number, text: string): GreekLine => ({
  n, text,
  tokens: [...text.matchAll(/\S+/g)].map((m) => ({ t: m[0], o: m.index!, k: m[0] })),
});
const book = (greek: string): BookData => ({
  book: 1,
  segments: [{
    id: '1', column: '1', greek: [line(1, greek)],
    english: { text: 'A line.', notes: [], markers: [], bekker: [{ n: 1, offset: 0, real: true }] },
  }],
});
const offsets = (chapter: string) => ({
  token_count: 2,
  seg_base_offset: [0],
  segments: [{ book: 1, column: '1', line_runs: [[1, 2]] }],
  book_bounds: [{ book: 1, start: 0 }],
  chapter_bounds: [{ book: 1, chapter, start: 0, accuracy: 'exact' }],
});
const meta = [{ id: '1', book: 1, column: '1' }];

const files: Record<string, unknown> = {
  'iliad/chapters.json': {},
  'iliad/search/meta.json': meta,
  'iliad/search/greek_form.json': { entauqa: [[0, 1]] },
  'iliad/search/offsets.json': offsets('9-20'),
  'iliad/search/greek_lemma.json': { zaza: [[0, 0]], baba: [[0, 1]] },
  'iliad/search/english.json': { line: [[0, 0]] },
  'iliad/ed/murray-loeb/search/greek_lemma.json': { zaza: [[0, 0]], baba: [[0, 1]] },
  'lemma-map/z.json': { zaza: ['zaza'] },
  'lemma-map/b.json': { baba: ['baba'] },
  'iliad/book-01.json': book('οὐκ ἐνταῦθα'),
  'iliad/ed/murray-loeb/search/meta.json': meta,
  'iliad/ed/murray-loeb/search/greek_form.json': { zaza: [[0, 0]], monon: [[0, 1]] },
  'iliad/ed/murray-loeb/search/offsets.json': offsets('1-5'),
  'iliad/ed/murray-loeb/book-01.json': book('ζαζα μόνον'),
  'iliad/ed/pairless/search/meta.json': meta,
  'iliad/ed/pairless/search/greek_form.json': { zaza: [[0, 0]] },
  'iliad/ed/pairless/search/offsets.json': offsets('1-5'),
  'iliad/ed/pairless/book-01.json': book('ζαζα ξένον'),
};

const asked: string[] = [];
function stubFetch() {
  asked.length = 0;
  vi.stubGlobal('fetch', vi.fn(async (input: string) => {
    const path = String(input).replace(/^.*?\/data\//, '');
    asked.push(path);
    return path in files
      ? { ok: true, status: 200, json: async () => files[path] } as Response
      : { ok: false, status: 404, json: async () => ({}), text: async () => '' } as Response;
  }));
}

const query = `g=${encodeURIComponent('ζαζα')}&m=form&w=iliad`;
afterEach(() => {
  vi.unstubAllGlobals();
  window.history.replaceState(null, '', '/');
});

function open(search: string) {
  stubFetch();
  window.history.replaceState(null, '', `/search/?${search}`);
  return render(Search);
}

const text = (el: Element | null) => el?.textContent?.replace(/\s+/g, ' ').trim() ?? '';

describe('Greek text to search', () => {
  it('lists each poem’s main text and every other edition, and round-trips ed in the URL', async () => {
    const page = open(`${query}&ed=murray-loeb`);
    const picker = await page.findByLabelText('Greek text to search') as HTMLSelectElement;
    expect([...picker.options].map((o) => o.textContent)).toEqual([
      "Each poem's main text",
      'Iliad · Murray 1924–25',
      'Iliad · Pairless text',
      'Iliad · Beside-any text',
    ]);
    await waitFor(() => expect(picker.value).toBe('murray-loeb'));
    await waitFor(() => expect(page.container.querySelector('mark')?.textContent).toBe('ζαζα'));
    expect(text(page.container.querySelector('.sx-chap-n'))).toBe('Lines 1\u20135');
    expect(text(page.container.querySelector('.work-name'))).toBe('Iliad · Murray 1924–25');
    expect(asked.some((p) => p.includes('search-shards'))).toBe(false);
    expect(asked).toContain('iliad/ed/murray-loeb/book-01.json');
    expect(asked).not.toContain('iliad/book-01.json');
    expect(asked).not.toContain('iliad/search/offsets.json');

    await fireEvent.change(picker, { target: { value: '' } });
    await fireEvent.submit(page.container.querySelector('form.search-form')!);
    await waitFor(() => expect(window.location.search).not.toContain('ed='));
    await waitFor(() => expect(page.container.textContent).toMatch(/No scenes found/));

    await fireEvent.change(picker, { target: { value: 'pairless-ed' } });
    await fireEvent.submit(page.container.querySelector('form.search-form')!);
    await waitFor(() => expect(new URLSearchParams(window.location.search).get('ed')).toBe('pairless-ed'));
    page.unmount();

    const again = open(window.location.search.replace(/^\?/, ''));
    const picker2 = await again.findByLabelText('Greek text to search') as HTMLSelectElement;
    await waitFor(() => expect(picker2.value).toBe('pairless-ed'));
    await waitFor(() => expect(again.container.querySelector('mark')?.textContent).toBe('ζαζα'));
  });

  it('links a paired or besideAny edition with ed=, and a pairless one with ed= and view=greek', async () => {
    const paired = open(`${query}&ed=murray-loeb`);
    await waitFor(() => expect(paired.container.querySelector('a.inst-ref')).not.toBeNull());
    const href = paired.container.querySelector('a.inst-ref')!.getAttribute('href')!;
    const url = new URL(href, 'https://reader.invalid');
    expect(url.searchParams.get('ed')).toBe('murray-loeb');
    expect(url.searchParams.get('view')).toBeNull();
    expect(url.searchParams.get('loc')).toBeTruthy();
    paired.unmount();

    const bare = open(`${query}&ed=pairless-ed`);
    await waitFor(() => expect(bare.container.querySelector('a.inst-ref')).not.toBeNull());
    const bareUrl = new URL(bare.container.querySelector('a.inst-ref')!.getAttribute('href')!, 'https://reader.invalid');
    expect(bareUrl.searchParams.get('ed')).toBe('pairless-ed');
    expect(bareUrl.searchParams.get('view')).toBe('greek');
    bare.unmount();

    // An edition any translation may stand beside opens in the reader's
    // two-column view, as the reference does.
    const any = open(`${query}&ed=beside-any-ed`);
    await waitFor(() => expect(any.container.querySelector('a.inst-ref')).not.toBeNull());
    const anyUrl = new URL(any.container.querySelector('a.inst-ref')!.getAttribute('href')!, 'https://reader.invalid');
    expect(anyUrl.searchParams.get('ed')).toBe('beside-any-ed');
    expect(anyUrl.searchParams.get('view')).toBeNull();
    any.unmount();

    // Sol, 2026-12-07: a main-text hit names the reference, or the reader
    // opens the translation's own edition and shows other words.
    const main = open(`g=${encodeURIComponent('ἐνταῦθα')}&m=form&w=iliad`);
    await waitFor(() => expect(main.container.querySelector('a.inst-ref')).not.toBeNull());
    const mainUrl = new URL(main.container.querySelector('a.inst-ref')!.getAttribute('href')!, 'https://reader.invalid');
    expect(mainUrl.searchParams.get('ed')).toBe('allen');
    expect(mainUrl.searchParams.get('view')).toBeNull();
  });

  // Sol, 2026-12-07 recheck and second pass: the picker was tested only on a
  // typed word, and then only for being there.
  it('searches the chosen edition by lemma and by proximity, and English alone names none', async () => {
    for (const search of ['l=zaza&w=iliad&ed=murray-loeb', 'c=f%3Azaza&c=f%3Amonon&w=iliad&ed=murray-loeb']) {
      const page = open(search);
      const picker = await page.findByLabelText('Greek text to search') as HTMLSelectElement;
      await waitFor(() => expect(picker.value).toBe('murray-loeb'));
      await waitFor(() => expect(page.container.querySelector('.work-name')).not.toBeNull());
      expect(text(page.container.querySelector('.work-name'))).toBe('Iliad · Murray 1924–25');
      expect(page.container.querySelector('mark')?.textContent).toBe('ζαζα');
      page.unmount();
    }

    // English alone, with an edition carried in the address: no picker, and
    // the link names no edition, so the reader picks the one its translation
    // pairs with (edition-state.ts loadEdition).
    const eng = open('e=line&w=iliad&ed=murray-loeb');
    await waitFor(() => expect(eng.container.querySelector('a.inst-ref')).not.toBeNull());
    expect(eng.queryByLabelText('Greek text to search')).toBeNull();
    const url = new URL(eng.container.querySelector('a.inst-ref')!.getAttribute('href')!, 'https://reader.invalid');
    expect(url.searchParams.get('ed')).toBeNull();
  });

  // Sol, 2026-12-07 recheck: widening must read the Greek text the search
  // read. English units send the search to the main text; English input with
  // no units (punctuation alone) does not.
  async function widened(search: string) {
    const page = open(search);
    const widen = await page.findByText('Find this phrase in any inflection');
    asked.length = 0;
    await fireEvent.click(widen);
    await waitFor(() => expect(page.container.querySelector('a.inst-ref[href*="ed="]')).not.toBeNull(), { timeout: 3000 });
    const href = page.container.querySelector('a.inst-ref[href*="ed="]')!.getAttribute('href')!;
    const ed = new URL(href, 'https://reader.invalid').searchParams.get('ed');
    const head = text(page.container.querySelector('.work-name'));
    page.unmount();
    return { ed, head };
  }
  const phrase = `g=${encodeURIComponent('ζαζα βαβα')}&gm=phrase&m=form&op=or&w=iliad&ed=murray-loeb`;

  it('widens a phrase in the main text after a search with English', async () => {
    const out = await widened(`${phrase}&e=line`);
    expect(out).toEqual({ ed: 'allen', head: 'Iliad' });
    expect(asked.some((p) => p.includes('/ed/'))).toBe(false);
  });

  it('widens a phrase in the edition when the English held no words', async () => {
    expect(await widened(`${phrase}&e=--`)).toEqual({ ed: 'murray-loeb', head: 'Iliad · Murray 1924–25' });
  });
});
