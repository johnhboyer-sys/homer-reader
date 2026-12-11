// Reader.svelte with the Iliad's two Greek texts (PUBLIC_EDITIONS=1): the
// difference marks in Murray's readings, the Greek-view edition picker, and
// ?ed=. The flag is a build-time constant in works.ts, so it is stubbed before
// any module of this file loads.
import { vi } from 'vitest';
vi.hoisted(() => { vi.stubEnv('PUBLIC_EDITIONS', '1'); });

import { fireEvent, render, waitFor } from '@testing-library/svelte';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import Reader from '../components/Reader.svelte';
import { invalidateBookCache, type BookData, type GreekLine } from '../lib/data';
import { getWork } from '../lib/works';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const line = (n: number, edition?: GreekLine['edition']): GreekLine => ({
  n,
  text: `Greek line ${n}`,
  tokens: [{ t: 'Greek', o: 0, k: `key${n}` }],
  ...(edition ? { edition } : {}),
});

// Murray's readings for a book: a reading (10), a word division (8), an
// added line with a note (12), an unbracketed line (14), and a line whose
// words differ from Allen's (350: οἴνοπα, where Allen reads ἀπείρονα).
const murrayBook = (b = 1): BookData => ({
  book: b,
  segments: [{
    id: 'seg1',
    column: String(b),
    greek: [
      line(8, { difference: 'division', reference: 'Τίς τάρ σφωε' }),
      line(9),
      line(10, { difference: 'letters', reference: 'νοῦσον ἀνὰ στρατὸν ὄρσε', note: 'Some read ὄρσε.' }),
      line(12, { difference: 'added' }),
      line(14, { difference: 'unbracketed', reference: 'Greek line 14' }),
      { n: 350, text: 'ἐπὶ οἴνοπα πόντον', tokens: [{ t: 'οἴνοπα', o: 4, k: 'oinops' }] },
    ],
    english: { text: 'English filler.', notes: [], markers: [] },
  }],
});
// Allen's book: the same verses less Murray's added line 12, his own 350.
const allenBook = (b = 1): BookData => ({
  book: b,
  segments: [{
    id: 'seg1',
    column: String(b),
    greek: [
      line(8), line(9), line(10), line(14),
      { n: 350, text: 'ἐπ’ ἀπείρονα πόντον', tokens: [{ t: 'ἀπείρονα', o: 4, k: 'apeiron' }] },
    ],
    english: { text: 'English filler.', notes: [], markers: [] },
  }],
});

const ok = (data: unknown) => ({ ok: true, status: 200, json: async () => data });
const missing = () => ({ ok: false, status: 404, json: async () => ({}) });
// Allen's book (the reference path) and Murray's (ed/murray-loeb/), by URL.
const bookUrl = /\/data\/iliad\/(ed\/murray-loeb\/)?book-(\d\d)\.json$/;
const serveBooks = async (url: string) => {
  const m = String(url).match(bookUrl);
  if (!m) return missing();
  return ok(m[1] ? murrayBook(Number(m[2])) : allenBook(Number(m[2])));
};

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  localStorage.clear();
  invalidateBookCache('iliad');
  window.history.replaceState(null, '', '/iliad/book/1');
  fetchMock = vi.fn(serveBooks);
  vi.stubGlobal('fetch', fetchMock);
});
afterEach(() => {
  vi.unstubAllGlobals();
});

const lineText = (container: HTMLElement, id: string) =>
  container.querySelector(`#${id} .line-text`)?.textContent ?? null;
const pickEdition = async (container: HTMLElement, id: string) => {
  const select = await waitFor(() => {
    const el = container.querySelector('select.settings-ed-select') as HTMLSelectElement | null;
    expect(el).not.toBeNull();
    return el!;
  });
  select.value = id;
  await fireEvent.change(select);
  return select;
};
// A fetch held open until the test lets it go.
const deferred = () => {
  let resolve!: (v: unknown) => void;
  const promise = new Promise((r) => { resolve = r; });
  return { promise, resolve };
};

describe('Reader.svelte — Greek editions (PUBLIC_EDITIONS=1)', () => {
  it('the flag is on for this file', () => {
    expect(getWork('iliad')?.greekEditions?.map((e) => e.id)).toEqual(['allen', 'murray-loeb']);
  });

  it('marks a differing reading and an added line, outside .line-text, and not division or unbracketed lines', async () => {
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });

    const marks = container.querySelectorAll('.ed-mark');
    expect(marks).toHaveLength(2);
    const mark10 = container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement;
    expect(mark10).not.toBeNull();
    expect(mark10.tagName).toBe('BUTTON');
    expect(mark10.textContent).toBe('≠');
    expect(mark10.closest('.line-text')).toBeNull();
    expect(mark10.parentElement?.id).toBe('L1-10');
    // Right after the line number.
    expect(mark10.previousElementSibling).toHaveClass('line-num');
    expect(mark10.getAttribute('aria-label')).toBe('Allen reads: νοῦσον ἀνὰ στρατὸν ὄρσε');
    expect(mark10.getAttribute('title')).toBe('Allen reads: νοῦσον ἀνὰ στρατὸν ὄρσε');
    expect(container.querySelector('#L1-12 .ed-mark')?.getAttribute('aria-label')).toBe('Not in Allen’s text');
    expect(container.querySelector('#L1-8 .ed-mark')).toBeNull();
    expect(container.querySelector('#L1-14 .ed-mark')).toBeNull();
    expect(container.querySelector('#L1-9 .ed-mark')).toBeNull();
    // The tokens are untouched: still one .tok per line, inside .line-text.
    expect(container.querySelectorAll('#L1-10 .line-text .tok')).toHaveLength(1);
    // The marks explain themselves; no legend line (John, 2026-12-09).
    expect(container.querySelectorAll('.ed-legend')).toHaveLength(0);
  });

  // happy-dom does not turn Enter or Space on a button into a click, as a
  // browser does; the mark is a native <button type="button"> with no key
  // handler of its own, so the click below is what Enter and Space send.
  it('toggles the note with a click (what Enter and Space fire on a native button) and closes it with Escape, tracking aria-expanded', async () => {
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    const mark10 = container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement;
    expect(mark10.tagName).toBe('BUTTON');
    expect(mark10.getAttribute('type')).toBe('button');
    expect(mark10.getAttribute('aria-expanded')).toBe('false');
    expect(container.querySelector('#L1-10 .ed-note')).toBeNull();

    await fireEvent.click(mark10);
    expect(mark10.getAttribute('aria-expanded')).toBe('true');
    const note = container.querySelector('#L1-10 .ed-note');
    expect(note).not.toBeNull();
    expect(note?.closest('.line-text')).toBeNull();
    expect(note?.textContent).toContain('Allen (1931): νοῦσον ἀνὰ στρατὸν ὄρσε');
    expect(note?.textContent).toContain('Murray’s note: Some read ὄρσε.');
    expect(mark10.getAttribute('aria-controls')).toBe(note?.id);

    await fireEvent.keyDown(mark10, { key: 'Escape' });
    expect(mark10.getAttribute('aria-expanded')).toBe('false');
    expect(container.querySelector('#L1-10 .ed-note')).toBeNull();

    await fireEvent.click(container.querySelector('#L1-12 .ed-mark') as HTMLButtonElement);
    const added = container.querySelector('#L1-12 .ed-note');
    expect(added?.textContent?.trim()).toBe('Not in Allen’s text.');
  });

  it('shows no marks in Allen’s text', async () => {
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: allenBook(), edition: 'allen' } });
    expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον');
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(0);
    expect(container.querySelectorAll('.ed-legend')).toHaveLength(0);
  });

  it('marks follow the edition shown, not the line data', async () => {
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'allen' } });
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(0);
  });

  it('names Murray’s readings in the bilingual strip', async () => {
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    expect((container.querySelector('select.settings-ed-select') as HTMLSelectElement).value).toBe('murray-loeb');
    const sel = container.querySelector('select.settings-ed-select') as HTMLSelectElement;
    expect(sel.options[sel.selectedIndex].textContent).toBe('Murray 1924–25');
  });

  it('Greek view: a picker of both editions; picking Allen loads his book and writes ?ed=allen', async () => {
    localStorage.setItem('reader-view', 'greek');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    const select = await waitFor(() => {
      const el = container.querySelector('select.settings-ed-select') as HTMLSelectElement | null;
      expect(el).not.toBeNull();
      return el!;
    });
    expect(Array.from(select.options, (o) => o.textContent)).toEqual(['Allen 1931', 'Murray 1924–25']);
    expect(container.querySelector('.rc-greek')?.textContent).toMatch(/^A\. T\. Murray’s readings/);
    expect(fetchMock).not.toHaveBeenCalledWith(expect.stringMatching(/book-01\.json$/));

    expect(lineText(container, 'L1-350')).toBe('ἐπὶ οἴνοπα πόντον');
    expect(container.querySelector('#L1-350 .tok')?.textContent).toBe('οἴνοπα');

    select.value = 'allen';
    await fireEvent.change(select);
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith('/data/iliad/book-01.json'));
    expect(new URL(window.location.href).searchParams.get('ed')).toBe('allen');
    await waitFor(() => expect(container.querySelector('.rc-greek')?.textContent).toBe(getWork('iliad')?.greekSource.full));
    // Allen's Greek is on screen: his words and tokens, his lines, no marks.
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect(container.querySelector('#L1-350 .tok')?.textContent).toBe('ἀπείρονα');
    expect(container.querySelector('#L1-12')).toBeNull();
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(0);
  });

  it('a link to Murray’s readings brings Murray’s English over a saved Butler, and keeps the linked ?ed=', async () => {
    localStorage.setItem('reader-trans-iliad', 'butler');
    window.history.replaceState(null, '', '/iliad/book/1?ed=murray-loeb#Il.1.10');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    expect(new URL(window.location.href).searchParams.get('ed')).toBe('murray-loeb');
    expect(window.location.hash).toBe('#Il.1.10');
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(2);
  });

  it('a saved Butler without a link brings Allen’s text', async () => {
    localStorage.setItem('reader-trans-iliad', 'butler');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    // Allen's book replaces the SSR one (fetched, or from fetchBook's cache
    // when an earlier test here loaded it): his label, no marks.
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect((container.querySelector('select.settings-ed-select') as HTMLSelectElement).value).toBe('allen');
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(0);
    expect(container.querySelector('.reader-body')).toHaveClass('trans-butler');
    expect(new URL(window.location.href).searchParams.has('ed')).toBe(false);
  });
});

// Fixes from the cross-family review of 00a82f4a8 (findings 1-7).
describe('Reader.svelte — Greek editions, review fixes', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });
  const settle = () => new Promise((r) => setTimeout(r, 0));

  it('1. a link whose ?ed= overrides ?trans= rewrites ?trans=, so a reload shows the same text', async () => {
    window.history.replaceState(null, '', '/iliad/book/1?view=both&trans=butler&ed=murray-loeb');
    const first = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(first.container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    const params = new URL(window.location.href).searchParams;
    expect(params.get('trans')).toBe('murray');
    expect(params.get('ed')).toBe('murray-loeb');
    expect(params.get('view')).toBe('both');
    first.unmount();
    // Reload: the rewritten URL opens on what the link showed.
    const again = render(Reader, { props: murrayProps(1) });
    await settle();
    await waitFor(() => expect(again.container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    expect((again.container.querySelector('select.settings-ed-select') as HTMLSelectElement).value).toBe('murray-loeb');
    expect(again.container.querySelectorAll('.ed-mark')).toHaveLength(2);
    expect(fetchMock).not.toHaveBeenCalledWith('/data/iliad/book-01.json');
  });

  it('1. the same when the overridden translation was the saved one: ?trans= names the shown one', async () => {
    localStorage.setItem('reader-trans-iliad', 'butler');
    window.history.replaceState(null, '', '/iliad/book/1?ed=murray-loeb');
    const first = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(first.container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    expect(new URL(window.location.href).searchParams.get('trans')).toBe('murray');
    first.unmount();
    const again = render(Reader, { props: murrayProps(1) });
    await settle();
    await waitFor(() => expect(again.container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    expect(again.container.querySelectorAll('.ed-mark')).toHaveLength(2);
  });

  it('2. a response for an edition the reader has left is dropped', async () => {
    localStorage.setItem('reader-view', 'greek');
    const allen = deferred();
    fetchMock.mockImplementation(async (url: string) => {
      if (String(url).endsWith('/data/iliad/book-04.json')) { await allen.promise; return ok(allenBook(4)); }
      // Murray's book is the one on screen; a refetch of it would hang here.
      if (String(url).endsWith('/murray-loeb/book-04.json')) return new Promise(() => {});
      return serveBooks(url);
    });
    const { container } = render(Reader, { props: murrayProps(4) });
    await pickEdition(container, 'allen');
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith('/data/iliad/book-04.json'));
    // Back to Murray while Allen's book is still loading; then it arrives.
    await pickEdition(container, 'murray-loeb');
    allen.resolve(undefined);
    await settle();
    await settle();
    expect(lineText(container, 'L4-350')).toBe('ἐπὶ οἴνοπα πόντον');
    expect(container.querySelector('#L4-12')).not.toBeNull();
    expect(container.querySelector('.rc-greek')?.textContent).toMatch(/^A\. T\. Murray’s readings/);
    // The Greek view always names its edition (4527cb5e2 follow-up).
    expect(new URL(window.location.href).searchParams.get('ed')).toBe('murray-loeb');
  });

  it('3. a failed edition fetch offers Retry, which loads it', async () => {
    localStorage.setItem('reader-view', 'greek');
    let fail = true;
    fetchMock.mockImplementation(async (url: string) =>
      (fail && String(url).endsWith('/data/iliad/book-05.json') ? missing() : serveBooks(url)));
    const { container } = render(Reader, { props: murrayProps(5) });
    await pickEdition(container, 'allen');
    const alert = await waitFor(() => {
      const el = container.querySelector('.translation-load-error');
      expect(el).not.toBeNull();
      return el!;
    });
    expect(alert.getAttribute('role')).toBe('alert');
    fail = false;
    await fireEvent.click(alert.querySelector('button') as HTMLButtonElement);
    await waitFor(() => expect(lineText(container, 'L5-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect(container.querySelector('.translation-load-error')).toBeNull();
  });

  it('3. after a failed edition fetch, picking an edition again fetches it', async () => {
    localStorage.setItem('reader-view', 'greek');
    let fail = true;
    fetchMock.mockImplementation(async (url: string) =>
      (fail && String(url).endsWith('/data/iliad/book-06.json') ? missing() : serveBooks(url)));
    const { container } = render(Reader, { props: murrayProps(6) });
    await pickEdition(container, 'allen');
    await waitFor(() => expect(container.querySelector('.translation-load-error')).not.toBeNull());
    fail = false;
    await pickEdition(container, 'murray-loeb');
    await waitFor(() => expect(container.querySelector('.translation-load-error')).toBeNull());
    await pickEdition(container, 'allen');
    await waitFor(() => expect(lineText(container, 'L6-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
  });

  it('4. a Greek-view pick holds on the next book; picking the default forgets it', async () => {
    localStorage.setItem('reader-view', 'greek');
    localStorage.setItem('reader-trans-iliad', 'butler');
    window.history.replaceState(null, '', '/iliad/book/8');
    const first = render(Reader, { props: murrayProps(8) });
    // Butler stands beside Allen, so the Greek view opens on him.
    await waitFor(() => expect(lineText(first.container, 'L8-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect(localStorage.getItem('reader-ed-iliad')).toBeNull();
    await pickEdition(first.container, 'murray-loeb');
    await waitFor(() => expect(lineText(first.container, 'L8-350')).toBe('ἐπὶ οἴνοπα πόντον'));
    expect(localStorage.getItem('reader-ed-iliad')).toBe('murray-loeb');
    first.unmount();

    // Next book: the nav link carries no ?ed=.
    window.history.replaceState(null, '', '/iliad/book/9');
    const second = render(Reader, { props: murrayProps(9) });
    await waitFor(() => expect(new URL(window.location.href).searchParams.get('ed')).toBe('murray-loeb'));
    await settle();
    expect(lineText(second.container, 'L9-350')).toBe('ἐπὶ οἴνοπα πόντον');
    expect(fetchMock).not.toHaveBeenCalledWith('/data/iliad/book-09.json');
    expect(second.container.querySelector('.rc-greek')?.textContent).toMatch(/^A\. T\. Murray’s readings/);

    // Allen is Butler's own edition: picking him clears the stored pick.
    await pickEdition(second.container, 'allen');
    expect(localStorage.getItem('reader-ed-iliad')).toBeNull();
    await waitFor(() => expect(lineText(second.container, 'L9-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
  });

  it('4. outside the Greek view the stored pick is ignored, and kept', async () => {
    localStorage.setItem('reader-view', 'both');
    localStorage.setItem('reader-trans-iliad', 'butler');
    localStorage.setItem('reader-ed-iliad', 'murray-loeb');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect(container.querySelector('.reader-body')).toHaveClass('trans-butler');
    expect(new URL(window.location.href).searchParams.has('ed')).toBe(false);
    expect(localStorage.getItem('reader-ed-iliad')).toBe('murray-loeb');
  });

  it('5. ?ed=allen&loc= on a line only Murray has lands on Allen’s nearest line once his book arrives', async () => {
    const scroll = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    window.history.replaceState(null, '', '/iliad/book/7?ed=allen&loc=7.12');
    const allen = deferred();
    fetchMock.mockImplementation(async (url: string) => {
      if (String(url).endsWith('/data/iliad/book-07.json')) { await allen.promise; return ok(allenBook(7)); }
      return serveBooks(url);
    });
    const { container } = render(Reader, { props: murrayProps(7) });
    // The first jump lands on Murray's 7.12 in the static page.
    await waitFor(() => expect(scroll.mock.contexts.some((el) => (el as Element).id === 'L7-12')).toBe(true));
    allen.resolve(undefined);
    // Allen lacks 7.12: the jump moves to the nearest line he has (7.10).
    await waitFor(() => expect(container.querySelector('#L7-12')).toBeNull());
    await waitFor(() => expect(container.querySelector('.greek-line.target')?.id).toBe('L7-10'));
    expect(scroll.mock.contexts.at(-1)).toBe(container.querySelector('#L7-10'));
  });

  it('6. copying from the open note cites the reference, not Murray', async () => {
    const { container } = render(Reader, { props: murrayProps(1) });
    const copyFrom = (node: Node) => {
      const range = document.createRange();
      range.selectNodeContents(node);
      const sel = window.getSelection()!;
      sel.removeAllRanges();
      sel.addRange(range);
      const setData = vi.fn();
      const ev = new Event('copy', { bubbles: true, cancelable: true });
      Object.defineProperty(ev, 'clipboardData', { value: { setData } });
      node.dispatchEvent(ev);
      return setData.mock.calls[0]?.[1];
    };
    // Murray's own line cites his edition.
    expect(copyFrom(container.querySelector('#L1-10 .line-text')!)).toBe('Greek line 10\n(Il. 1.10, Murray 1924)');
    await fireEvent.click(container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement);
    const allenLine = container.querySelector('#L1-10 .ed-note [lang="grc"]')!;
    expect(copyFrom(allenLine)).toBe('νοῦσον ἀνὰ στρατὸν ὄρσε\n(Il. 1.10)');
  });

  it('7. Escape from anywhere in the reader closes an open note and returns focus to its mark', async () => {
    const { container } = render(Reader, { props: murrayProps(1) });
    const mark10 = container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement;
    await fireEvent.click(mark10);
    expect(container.querySelector('#L1-10 .ed-note')).not.toBeNull();
    // Focus on a word of the same line, as the arrow keys put it there.
    const tok = container.querySelector('#L1-10 .tok') as HTMLElement;
    tok.setAttribute('tabindex', '-1');
    tok.focus();
    await fireEvent.keyDown(tok, { key: 'Escape' });
    expect(container.querySelector('#L1-10 .ed-note')).toBeNull();
    expect(mark10.getAttribute('aria-expanded')).toBe('false');
    expect(document.activeElement).toBe(mark10);

    // With nothing focused, too.
    await fireEvent.click(mark10);
    mark10.blur();
    await fireEvent.keyDown(document.body, { key: 'Escape' });
    expect(container.querySelector('#L1-10 .ed-note')).toBeNull();
  });

  it('7. Escape closes the word lookup first, and the note only on the next press', async () => {
    const { container } = render(Reader, { props: murrayProps(1) });
    await fireEvent.click(container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement);
    await fireEvent.click(container.querySelector('#L1-9 .tok') as HTMLElement);
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('word-open'));
    await fireEvent.keyDown(document.body, { key: 'Escape' });
    await waitFor(() => expect(container.querySelector('.reader-body')).not.toHaveClass('word-open'));
    expect(container.querySelector('#L1-10 .ed-note')).not.toBeNull();
    await fireEvent.keyDown(document.body, { key: 'Escape' });
    expect(container.querySelector('#L1-10 .ed-note')).toBeNull();
  });
});

describe('Reader.svelte — Greek editions, second review (Grok, a264bbaad)', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });

  it('a. a page moved during the opening ?loc= jump cancels the jump again when the edition arrives', async () => {
    const scroll = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    window.history.replaceState(null, '', '/iliad/book/7?ed=allen&loc=7.12');
    const allen = deferred();
    fetchMock.mockImplementation(async (url: string) => {
      if (String(url).endsWith('/data/iliad/book-07.json')) { await allen.promise; return ok(allenBook(7)); }
      return serveBooks(url);
    });
    const { container } = render(Reader, { props: murrayProps(7) });
    await waitFor(() => expect(scroll.mock.contexts.some((el) => (el as Element).id === 'L7-12')).toBe(true));
    // The reader scrolls on, inside the window that ignores our own scrolls.
    const own = Object.getOwnPropertyDescriptor(window, 'scrollY');
    Object.defineProperty(window, 'scrollY', { value: 400, configurable: true });
    try {
      const calls = scroll.mock.calls.length;
      allen.resolve(undefined);
      await waitFor(() => expect(container.querySelector('#L7-12')).toBeNull());
      await new Promise((r) => setTimeout(r, 0));
      expect(scroll.mock.calls.length).toBe(calls);
    } finally {
      if (own) Object.defineProperty(window, 'scrollY', own);
      else delete (window as { scrollY?: number }).scrollY;
    }
  });

  it('b. a translation picked after a link wrote ?trans= replaces it, so a reload keeps the pick', async () => {
    window.history.replaceState(null, '', '/iliad/book/1?view=both&trans=butler&ed=murray-loeb');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    expect(new URL(window.location.href).searchParams.get('trans')).toBe('murray');
    window.dispatchEvent(new CustomEvent('set-trans', { detail: { id: 'butler' } }));
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-butler'));
    const t = new URL(window.location.href).searchParams.get('trans');
    expect(t === null || t === 'butler').toBe(true);
  });

  // The select moved from the strip into the Settings sheet (John,
  // 2026-12-11), outside the reader body: the notes' Escape handler leaves a
  // key from the sheet to the sheet.
  it('c. Escape on the sheet’s edition select is left to the sheet: not cancelled, the note stays', async () => {
    localStorage.setItem('reader-view', 'greek');
    const { container } = render(Reader, { props: murrayProps(1) });
    const select = await waitFor(() => {
      const el = container.querySelector('select.settings-ed-select') as HTMLSelectElement | null;
      expect(el).not.toBeNull();
      return el!;
    });
    expect(select.closest('.reader-body')).toBeNull();
    await fireEvent.click(container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement);
    await waitFor(() => expect(container.querySelector('#L1-10 .ed-note')).not.toBeNull());
    const ev = new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true });
    select.dispatchEvent(ev);
    expect(ev.defaultPrevented).toBe(false);
    await new Promise((r) => setTimeout(r, 20));
    expect(container.querySelector('#L1-10 .ed-note')).not.toBeNull();
  });

  it('e. a click or an arrow key on a word during the fetch does not cancel the jump', async () => {
    const scroll = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    window.history.replaceState(null, '', '/iliad/book/7?ed=allen&loc=7.12');
    const allen = deferred();
    fetchMock.mockImplementation(async (url: string) => {
      if (String(url).endsWith('/data/iliad/book-07.json')) { await allen.promise; return ok(allenBook(7)); }
      return serveBooks(url);
    });
    const { container } = render(Reader, { props: murrayProps(7) });
    await waitFor(() => expect(scroll.mock.contexts.some((el) => (el as Element).id === 'L7-12')).toBe(true));
    const tok = container.querySelector('.greek-line .tok') as HTMLElement;
    await fireEvent.mouseDown(tok);
    await fireEvent.keyDown(tok, { key: 'ArrowRight' });
    allen.resolve(undefined);
    await waitFor(() => expect(container.querySelector('.greek-line.target')?.id).toBe('L7-10'));
  });

  it('d. a copy from Murray’s line that ends in the note still cites Murray', async () => {
    const { container } = render(Reader, { props: murrayProps(1) });
    await fireEvent.click(container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement);
    const range = document.createRange();
    range.setStart(container.querySelector('#L1-10 .line-text')!, 0);
    range.setEnd(container.querySelector('#L1-10 .ed-note [lang="grc"]')!, 0);
    const sel = window.getSelection()!;
    sel.removeAllRanges();
    sel.addRange(range);
    const setData = vi.fn();
    const ev = new Event('copy', { bubbles: true, cancelable: true });
    Object.defineProperty(ev, 'clipboardData', { value: { setData } });
    container.querySelector('#L1-10 .line-text')!.dispatchEvent(ev);
    expect(String(setData.mock.calls[0]?.[1])).toMatch(/\(Il\. 1\.10, Murray 1924\)$/);
  });
});

describe('Reader.svelte — Greek editions, third review (Grok, 8530117bf)', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });

  it('f. Space, Home or End on a word during the fetch does not cancel the jump', async () => {
    const scroll = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    window.history.replaceState(null, '', '/iliad/book/7?ed=allen&loc=7.12');
    const allen = deferred();
    fetchMock.mockImplementation(async (url: string) => {
      if (String(url).endsWith('/data/iliad/book-07.json')) { await allen.promise; return ok(allenBook(7)); }
      return serveBooks(url);
    });
    const { container } = render(Reader, { props: murrayProps(7) });
    await waitFor(() => expect(scroll.mock.contexts.some((el) => (el as Element).id === 'L7-12')).toBe(true));
    const tok = container.querySelector('.greek-line .tok') as HTMLElement;
    for (const key of [' ', 'Home', 'End']) await fireEvent.keyDown(tok, { key });
    allen.resolve(undefined);
    await waitFor(() => expect(container.querySelector('.greek-line.target')?.id).toBe('L7-10'));
  });

  it('g. another edition after the opening jump landed does not jump again', async () => {
    const scroll = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    window.history.replaceState(null, '', '/iliad/book/7?loc=7.12');
    const { container } = render(Reader, { props: murrayProps(7) });
    await waitFor(() => expect(scroll.mock.contexts.some((el) => (el as Element).id === 'L7-12')).toBe(true));
    await new Promise((r) => setTimeout(r, 0));
    const calls = scroll.mock.calls.length;
    // ?loc= opens the bilingual view, where Butler brings Allen's text.
    window.dispatchEvent(new CustomEvent('set-trans', { detail: { id: 'butler' } }));
    await waitFor(() => expect(container.querySelector('#L7-12')).toBeNull());
    await new Promise((r) => setTimeout(r, 0));
    expect(scroll.mock.calls.length).toBe(calls);
  });

  it('h. a scroll event that leaves the page where the jump put it does not cancel the jump', async () => {
    const scroll = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    window.history.replaceState(null, '', '/iliad/book/7?ed=allen&loc=7.12');
    const allen = deferred();
    fetchMock.mockImplementation(async (url: string) => {
      if (String(url).endsWith('/data/iliad/book-07.json')) { await allen.promise; return ok(allenBook(7)); }
      return serveBooks(url);
    });
    const { container } = render(Reader, { props: murrayProps(7) });
    await waitFor(() => expect(scroll.mock.contexts.some((el) => (el as Element).id === 'L7-12')).toBe(true));
    await new Promise((r) => setTimeout(r, 0));
    // A scroll event past the window that ignores our own jumps, with no net move.
    const later = Date.now() + 5000;
    const now = vi.spyOn(Date, 'now').mockReturnValue(later);
    window.dispatchEvent(new Event('scroll'));
    now.mockRestore();
    allen.resolve(undefined);
    await waitFor(() => expect(container.querySelector('.greek-line.target')?.id).toBe('L7-10'));
  });
});

// Codex review of claude/redesign-edition, 2026-12-05.
describe('Reader.svelte — Greek editions, Codex review (2026-12-05)', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });

  it('2. a linked ?ed= that is the default for the saved translation stays in the URL', async () => {
    localStorage.setItem('reader-trans-iliad', 'murray');
    window.history.replaceState(null, '', '/iliad/book/1?ed=murray-loeb');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    await new Promise((r) => setTimeout(r, 0));
    expect(new URL(window.location.href).searchParams.get('ed')).toBe('murray-loeb');
  });

  it('2. without a linked ?ed=, the default is still left out', async () => {
    localStorage.setItem('reader-trans-iliad', 'murray');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    await new Promise((r) => setTimeout(r, 0));
    expect(new URL(window.location.href).searchParams.has('ed')).toBe(false);
  });

  it('3. a #book.line citation on a line only Murray has lands on Allen’s nearest line once his book arrives', async () => {
    const scroll = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    window.history.replaceState(null, '', '/iliad/book/7?ed=allen#7.12');
    const allen = deferred();
    fetchMock.mockImplementation(async (url: string) => {
      if (String(url).endsWith('/data/iliad/book-07.json')) { await allen.promise; return ok(allenBook(7)); }
      return serveBooks(url);
    });
    const { container } = render(Reader, { props: murrayProps(7) });
    await waitFor(() => expect(container.querySelector('.greek-line.target')?.id).toBe('L7-12'));
    allen.resolve(undefined);
    await waitFor(() => expect(container.querySelector('#L7-12')).toBeNull());
    await waitFor(() => expect(container.querySelector('.greek-line.target')?.id).toBe('L7-10'));
    expect(scroll.mock.contexts.at(-1)).toBe(container.querySelector('#L7-10'));
  });

  it('5. reports the Greek on screen (edition-state) for the page footer', async () => {
    localStorage.setItem('reader-view', 'greek');
    const seen: string[] = [];
    const on = (e: Event) => seen.push((e as CustomEvent<{ id: string }>).detail.id);
    window.addEventListener('edition-state', on);
    try {
      const { container } = render(Reader, { props: murrayProps(1) });
      await waitFor(() => expect(seen.at(-1)).toBe('murray-loeb'));
      await pickEdition(container, 'allen');
      await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
      expect(seen.at(-1)).toBe('allen');
    } finally {
      window.removeEventListener('edition-state', on);
    }
  });
});

// Codex review of 2a32f5a73, 2026-12-05: the #book.line hash path.
describe('Reader.svelte — #book.line citations, Codex second review (2026-12-05)', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });
  const settle = () => new Promise((r) => setTimeout(r, 20));
  // A fresh spy's record: spyOn on an already-spied method hands back the
  // spy with the calls of the tests above it.
  const spyScroll = () => {
    const s = vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    s.mockClear();
    return s;
  };

  it('2. in a saved English-only view, lands on the cited line, shown bilingual as ?loc= does, without overwriting the saved view', async () => {
    const scroll = spyScroll();
    localStorage.setItem('reader-view', 'english');
    window.history.replaceState(null, '', '/iliad/book/1#1.10');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('.greek-line.target')?.id).toBe('L1-10'));
    expect(container.querySelector('.reader-body')).toHaveClass('view-both');
    await waitFor(() => expect(scroll.mock.contexts.at(-1)).toBe(container.querySelector('#L1-10')));
    expect(localStorage.getItem('reader-view')).toBe('english');
  });

  it('2. a cited line the text on screen lacks lands on the nearest line, not the top of the book', async () => {
    const scroll = spyScroll();
    window.history.replaceState(null, '', '/iliad/book/1#1.11');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('.greek-line.target')?.id).toBe('L1-10'));
    expect(scroll.mock.contexts.at(-1)).toBe(container.querySelector('#L1-10'));
  });

  // Codex check of 04e485c32: a line too long for a number (Infinity) was
  // followed, switching the view with no line to land on.
  for (const hash of ['#1.0', '#3.10', '#1.x', `#1.${'9'.repeat(400)}`]) {
    it(`3. an invalid citation (${hash.slice(0, 12)}) does nothing`, async () => {
      const scroll = spyScroll();
      localStorage.setItem('reader-view', 'english');
      window.history.replaceState(null, '', `/iliad/book/1${hash}`);
      const { container } = render(Reader, { props: murrayProps(1) });
      await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
      await settle();
      expect(scroll).not.toHaveBeenCalled();
      expect(container.querySelector('.greek-line.target')).toBeNull();
      expect(container.querySelector('.reader-body')).toHaveClass('view-english');
    });
  }
});

// Codex check of 04e485c32: ReaderShell's pre-paint script and the hydrated
// reader must agree on which hashes open bilingual over a saved English-only
// view, or first paint and hydration show different layouts.
describe('Reader.svelte and the pre-paint script accept the same #book.line hashes', () => {
  const shell = readFileSync(path.resolve(process.cwd(), '../app/src/components/ReaderShell.astro'), 'utf8');
  const prePaint = Array.from(shell.matchAll(/<script is:inline>([\s\S]*?)<\/script>/g), (m) => m[1])
    .filter((s) => s.includes("setAttribute('data-rview', v)"));
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });
  const hashes = ['#1.10', '#1:10', '#1.010', '#01.10', '#1.0', '#3.10', '#1', '#1.x', '#1.10.2', '#L1-10',
    '#1.9007199254740993', `#1.${'9'.repeat(400)}`];

  it('finds the one pre-paint script', () => expect(prePaint).toHaveLength(1));

  for (const hash of hashes) {
    it(`agree on ${hash.slice(0, 24)}`, async () => {
      vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
      localStorage.setItem('reader-view', 'english');
      window.history.replaceState(null, '', `/iliad/book/1${hash}`);
      document.documentElement.removeAttribute('data-rview');
      new Function(prePaint[0])();
      const painted = document.documentElement.getAttribute('data-rview') ?? 'both';
      document.documentElement.removeAttribute('data-rview');
      const { container } = render(Reader, { props: murrayProps(1) });
      await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
      expect(container.querySelector('.reader-body')).toHaveClass(`view-${painted}`);
    });
  }

  const englishLinks = [
    ...hashes.map((hash) => ({
      name: hash.slice(0, 24),
      suffix: hash,
      line: ['#1.10', '#1:10', '#1.010'].includes(hash),
    })),
    { name: 'loc=1.10', suffix: '&loc=1.10', line: true },
    { name: 'loc=1.0', suffix: '&loc=1.0', line: false },
    { name: 'loc=3.10', suffix: '&loc=3.10', line: false },
    { name: 'loc=1 with a line hash', suffix: '&loc=1#1.10', line: false },
  ];
  it.each(englishLinks)('agree on ?view=english with $name', async ({ suffix, line }) => {
    vi.spyOn(Element.prototype, 'scrollIntoView').mockImplementation(() => {});
    localStorage.setItem('reader-view', 'greek');
    window.history.replaceState(null, '', `/iliad/book/1?view=english${suffix}`);
    document.documentElement.removeAttribute('data-rview');
    new Function(prePaint[0])();
    const painted = document.documentElement.getAttribute('data-rview') ?? 'both';
    document.documentElement.removeAttribute('data-rview');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    expect.soft(painted).toBe(line ? 'both' : 'english');
    expect(container.querySelector('.reader-body')).toHaveClass(`view-${painted}`);
    expect(container.querySelector('.reader-body')).toHaveClass(line ? 'view-both' : 'view-english');
    if (line) expect(container.querySelector('.greek-line.target')?.id).toBe('L1-10');
    expect(localStorage.getItem('reader-view')).toBe('greek');
  });
});

// Codex check of 04e485c32: on a phone the strip now shows in Greek-only view,
// but on reader pages it is static, not pinned chrome; the scroll tracker took
// its bottom (measured once, near the top of the page) as the reading area's
// top, and so wrote the hash for a verse well below the first one on screen.
describe('Reader.svelte — scroll tracker top inset', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });
  const margins: string[] = [];
  class CapturingObserver {
    constructor(_cb: unknown, opts?: IntersectionObserverInit) { margins.push(opts?.rootMargin ?? ''); }
    observe() {} unobserve() {} disconnect() {} takeRecords() { return []; }
  }
  const armedMargin = async (sticky: boolean) => {
    margins.length = 0;
    vi.stubGlobal('IntersectionObserver', CapturingObserver);
    const style = document.createElement('style');
    if (sticky) style.textContent = '.reader-controls { position: sticky; }';
    document.head.appendChild(style);
    try {
      localStorage.setItem('reader-view', 'greek');
      const { container } = render(Reader, { props: murrayProps(1) });
      const strip = await waitFor(() => {
        const el = container.querySelector('.reader-controls');
        expect(el).not.toBeNull();
        return el!;
      });
      vi.spyOn(strip, 'getBoundingClientRect').mockReturnValue({ top: 560, bottom: 600, left: 0, right: 390, width: 390, height: 40, x: 0, y: 560, toJSON() {} } as DOMRect);
      await new Promise((r) => setTimeout(r, 20));
      margins.length = 0;
      window.dispatchEvent(new Event('scroll'));
      return margins.find((m) => m.endsWith('-82% 0px'));
    } finally {
      style.remove();
    }
  };

  it('a strip that scrolls with the page does not push the reading area down', async () => {
    // No .page-header in the test DOM: its height falls back to 60px.
    expect(await armedMargin(false)).toBe('-68px 0px -82% 0px');
  });

  it('a pinned (sticky) strip still does', async () => {
    expect(await armedMargin(true)).toBe('-608px 0px -82% 0px');
  });
});

describe('Reader.svelte — Greek editions, Codex review of PR #87', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });

  it('5. ?ed= that differs from the saved Greek-view pick stays in the URL, so a reload shows it', async () => {
    localStorage.setItem('reader-view', 'greek');
    localStorage.setItem('reader-ed-iliad', 'allen');
    window.history.replaceState(null, '', '/iliad/book/1?ed=murray-loeb');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('select.settings-ed-select')).not.toBeNull());
    expect(lineText(container, 'L1-350')).toBe('ἐπὶ οἴνοπα πόντον');
    expect(new URL(window.location.href).searchParams.get('ed')).toBe('murray-loeb');
  });

  it('4. switching into the Greek view brings the saved Greek-view pick', async () => {
    localStorage.setItem('reader-view', 'both');
    localStorage.setItem('reader-ed-iliad', 'allen');
    const { container } = render(Reader, { props: murrayProps(1) });
    expect(lineText(container, 'L1-350')).toBe('ἐπὶ οἴνοπα πόντον');
    window.dispatchEvent(new CustomEvent('set-view', { detail: { view: 'greek' } }));
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
  });

  it('8. a note open when its mark goes away is closed, and Escape is left alone', async () => {
    const { container } = render(Reader, { props: murrayProps(1) });
    await fireEvent.click(container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement);
    expect(container.querySelector('#L1-10 .ed-note')).not.toBeNull();
    window.dispatchEvent(new CustomEvent('set-trans', { detail: { id: 'butler' } }));
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    const ev = new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true });
    container.querySelector('#L1-10')!.dispatchEvent(ev);
    expect(ev.defaultPrevented).toBe(false);
    window.dispatchEvent(new CustomEvent('set-trans', { detail: { id: 'murray' } }));
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπὶ οἴνοπα πόντον'));
    expect(container.querySelector('#L1-10 .ed-note')).toBeNull();
  });
});

describe('Reader.svelte — Greek editions, the picker in the bilingual view (John, 2026-12-05)', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });
  const select = (container: HTMLElement) => container.querySelector('select.settings-ed-select') as HTMLSelectElement | null;

  it('beside Murray’s English, picking Allen loads his Greek, keeps Murray’s English, and is remembered', async () => {
    localStorage.setItem('reader-view', 'both');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(select(container)).not.toBeNull());
    expect(select(container)!.value).toBe('murray-loeb');
    select(container)!.value = 'allen';
    await fireEvent.change(select(container)!);
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect(container.querySelector('.reader-body')).toHaveClass('trans-murray');
    expect(localStorage.getItem('reader-ed-iliad')).toBe('allen');
    expect(new URL(window.location.href).searchParams.get('ed')).toBe('allen');
  });

  it('the remembered pick holds on the next book beside Murray’s English', async () => {
    localStorage.setItem('reader-view', 'both');
    localStorage.setItem('reader-ed-iliad', 'allen');
    window.history.replaceState(null, '', '/iliad/book/2');
    const { container } = render(Reader, { props: murrayProps(2) });
    await waitFor(() => expect(lineText(container, 'L2-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect(container.querySelector('.reader-body')).toHaveClass('trans-murray');
    expect(select(container)!.value).toBe('allen');
  });

  it('and holds through a change of translation and back', async () => {
    localStorage.setItem('reader-view', 'both');
    localStorage.setItem('reader-ed-iliad', 'allen');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    window.dispatchEvent(new CustomEvent('set-trans', { detail: { id: 'butler' } }));
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-butler'));
    window.dispatchEvent(new CustomEvent('set-trans', { detail: { id: 'murray' } }));
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    await new Promise((r) => setTimeout(r, 0));
    expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον');
  });

  it('beside Butler, picking Murray’s Greek brings Murray’s English with it', async () => {
    localStorage.setItem('reader-view', 'both');
    localStorage.setItem('reader-trans-iliad', 'butler');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    select(container)!.value = 'murray-loeb';
    await fireEvent.change(select(container)!);
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    await waitFor(() => expect(lineText(container, 'L1-350')).toBe('ἐπὶ οἴνοπα πόντον'));
    expect(localStorage.getItem('reader-ed-iliad')).toBeNull();
    expect(new URL(window.location.href).searchParams.has('ed')).toBe(false);
  });

  it('no picker in the English-only view', async () => {
    localStorage.setItem('reader-view', 'english');
    const { container } = render(Reader, { props: murrayProps(1) });
    expect(container.querySelector('select.settings-ed-select')).toBeNull();
  });

  it('no picker beside the translations in compare', async () => {
    localStorage.setItem('reader-view', 'both');
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('select.settings-ed-select')).not.toBeNull());
    window.dispatchEvent(new CustomEvent('set-trans', { detail: { id: 'compare' } }));
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-compare'));
    expect(container.querySelector('select.settings-ed-select')).toBeNull();
  });
});

describe('Reader.svelte — Greek editions, Grok read of 504dc6be5', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });

  it('1. leaving the view a ?view= link opened drops ?view=, so a reload keeps the reader’s view', async () => {
    localStorage.setItem('reader-trans-iliad', 'butler');
    window.history.replaceState(null, '', '/iliad/book/1?view=greek');
    const { container } = render(Reader, { props: murrayProps(1) });
    await pickEdition(container, 'murray-loeb');
    window.dispatchEvent(new CustomEvent('set-view', { detail: { view: 'both' } }));
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('view-both'));
    expect(new URL(window.location.href).searchParams.has('view')).toBe(false);
  });

  it('4. in the English-only view, Escape is not taken for a note no one can see', async () => {
    const { container } = render(Reader, { props: murrayProps(1) });
    await fireEvent.click(container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement);
    window.dispatchEvent(new CustomEvent('set-view', { detail: { view: 'english' } }));
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('view-english'));
    const ev = new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true });
    container.querySelector('.reader-body')!.dispatchEvent(ev);
    expect(ev.defaultPrevented).toBe(false);
  });
});

describe('Reader.svelte — Greek editions, Grok read of cf9fa1094', () => {
  const murrayProps = (b: number) => ({ work: 'iliad', bookNum: b, bookData: murrayBook(b), edition: 'murray-loeb' });
  afterEach(() => { delete (window as { __navPrehydrated?: unknown }).__navPrehydrated; });

  // A reload is the URL alone: unmount, render again on the same URL.
  const reload = (first: { unmount: () => void }, b = 1) => { first.unmount(); return render(Reader, { props: murrayProps(b) }); };

  it('1. a ?trans= link, then the Greek view and a pick: a reload opens the Greek view on that pick', async () => {
    window.history.replaceState(null, '', '/iliad/book/1?trans=butler');
    const first = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(first.container.querySelector('.reader-body')).toHaveClass('trans-butler'));
    window.dispatchEvent(new CustomEvent('set-view', { detail: { view: 'greek' } }));
    await pickEdition(first.container, 'murray-loeb');
    const again = reload(first);
    await waitFor(() => expect(again.container.querySelector('.reader-body')).toHaveClass('view-greek'));
    await waitFor(() => expect(lineText(again.container, 'L1-350')).toBe('ἐπὶ οἴνοπα πόντον'));
  });

  it('1b. a ?trans= link through the Greek view and back: a reload shows the link’s pair', async () => {
    localStorage.setItem('reader-trans-iliad', 'murray');
    window.history.replaceState(null, '', '/iliad/book/1?trans=butler');
    const first = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(lineText(first.container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    window.dispatchEvent(new CustomEvent('set-view', { detail: { view: 'greek' } }));
    await waitFor(() => expect(first.container.querySelector('.reader-body')).toHaveClass('view-greek'));
    const mid = reload(first);
    await waitFor(() => expect(mid.container.querySelector('.reader-body')).toHaveClass('view-greek'));
    await waitFor(() => expect(lineText(mid.container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
    window.dispatchEvent(new CustomEvent('set-view', { detail: { view: 'both' } }));
    await waitFor(() => expect(mid.container.querySelector('.reader-body')).toHaveClass('view-both'));
    const last = reload(mid);
    await waitFor(() => expect(last.container.querySelector('.reader-body')).toHaveClass('trans-butler'));
    await waitFor(() => expect(lineText(last.container, 'L1-350')).toBe('ἐπ’ ἀπείρονα πόντον'));
  });

  it('1c. an ?ed= link that brought Murray’s English, through the Greek view and back: a reload keeps Murray', async () => {
    localStorage.setItem('reader-trans-iliad', 'butler');
    window.history.replaceState(null, '', '/iliad/book/1?ed=murray-loeb');
    const first = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(first.container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    window.dispatchEvent(new CustomEvent('set-view', { detail: { view: 'greek' } }));
    await waitFor(() => expect(first.container.querySelector('.reader-body')).toHaveClass('view-greek'));
    window.dispatchEvent(new CustomEvent('set-view', { detail: { view: 'both' } }));
    await waitFor(() => expect(first.container.querySelector('.reader-body')).toHaveClass('view-both'));
    const again = reload(first);
    await waitFor(() => expect(again.container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    expect(lineText(again.container, 'L1-350')).toBe('ἐπὶ οἴνοπα πόντον');
  });

  it('1d. a translation picked before hydration replaces a link’s ?trans=', async () => {
    window.history.replaceState(null, '', '/iliad/book/1?trans=butler');
    (window as { __navPrehydrated?: unknown }).__navPrehydrated = { trans: 'murray' };
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    const t = new URL(window.location.href).searchParams.get('trans');
    expect(t === null || t === 'murray').toBe(true);
  });

  it('2. a view clicked before hydration drops ?view= too', async () => {
    localStorage.setItem('reader-trans-iliad', 'butler');
    window.history.replaceState(null, '', '/iliad/book/1?view=greek');
    (window as { __navPrehydrated?: unknown }).__navPrehydrated = { view: 'both' };
    const { container } = render(Reader, { props: murrayProps(1) });
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('view-both'));
    expect(new URL(window.location.href).searchParams.has('view')).toBe(false);
  });
});

