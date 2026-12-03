// Reader.svelte with the Iliad's two Greek texts (PUBLIC_EDITIONS=1): the
// difference marks in Murray's readings, the Greek-view edition picker, and
// ?ed=. The flag is a build-time constant in works.ts, so it is stubbed before
// any module of this file loads.
import { vi } from 'vitest';
vi.hoisted(() => { vi.stubEnv('PUBLIC_EDITIONS', '1'); });

import { fireEvent, render, waitFor } from '@testing-library/svelte';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import Reader from '../components/Reader.svelte';
import type { BookData, GreekLine } from '../lib/data';
import { getWork } from '../lib/works';

const line = (n: number, edition?: GreekLine['edition']): GreekLine => ({
  n,
  text: `Greek line ${n}`,
  tokens: [{ t: 'Greek', o: 0, k: `key${n}` }],
  ...(edition ? { edition } : {}),
});

// Murray's readings for book 1: a reading (10), a word division (8), an
// added line with a note (12), and an unbracketed line (14).
const murrayBook = (): BookData => ({
  book: 1,
  segments: [{
    id: 'seg1',
    column: '1',
    greek: [
      line(8, { difference: 'division', reference: 'Τίς τάρ σφωε' }),
      line(9),
      line(10, { difference: 'letters', reference: 'νοῦσον ἀνὰ στρατὸν ὄρσε', note: 'Some read ὄρσε.' }),
      line(12, { difference: 'added' }),
      line(14, { difference: 'unbracketed', reference: 'Greek line 14' }),
    ],
    english: { text: 'English filler.', notes: [], markers: [] },
  }],
});

let fetchMock: ReturnType<typeof vi.fn>;
beforeEach(() => {
  localStorage.clear();
  window.history.replaceState(null, '', '/iliad/book/1');
  fetchMock = vi.fn(async (url: string) => (String(url).endsWith('/iliad/book-01.json')
    ? { ok: true, status: 200, json: async () => murrayBook() }
    : { ok: false, status: 404, json: async () => ({}) }));
  vi.stubGlobal('fetch', fetchMock);
});
afterEach(() => {
  vi.unstubAllGlobals();
});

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
    // One legend line.
    const legend = container.querySelectorAll('.ed-legend');
    expect(legend).toHaveLength(1);
    expect(legend[0].textContent?.trim()).toBe('≠ Murray reads differently from Allen here; select it for Allen’s line.');
  });

  it('toggles the note with click, Enter (a native button) and Escape, tracking aria-expanded', async () => {
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    const mark10 = container.querySelector('#L1-10 .ed-mark') as HTMLButtonElement;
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
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'allen' } });
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(0);
    expect(container.querySelectorAll('.ed-legend')).toHaveLength(0);
  });

  it('names Murray’s readings in the bilingual strip', async () => {
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    expect(container.querySelector('.rc-pair')?.textContent).toContain('Murray 1924–25');
  });

  it('Greek view: a picker of both editions; picking Allen loads his book and writes ?ed=allen', async () => {
    localStorage.setItem('reader-view', 'greek');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    const select = await waitFor(() => {
      const el = container.querySelector('select.rc-ed-select') as HTMLSelectElement | null;
      expect(el).not.toBeNull();
      return el!;
    });
    expect(Array.from(select.options, (o) => o.textContent)).toEqual(['Allen 1931', 'Murray 1924–25']);
    expect(container.querySelector('.rc-greek')?.textContent).toMatch(/^A\. T\. Murray’s readings/);
    expect(fetchMock).not.toHaveBeenCalledWith(expect.stringMatching(/book-01\.json$/));

    select.value = 'allen';
    await fireEvent.change(select);
    await waitFor(() => expect(fetchMock).toHaveBeenCalledWith('/data/iliad/book-01.json'));
    expect(new URL(window.location.href).searchParams.get('ed')).toBe('allen');
    await waitFor(() => expect(container.querySelector('.rc-greek')?.textContent).toBe(getWork('iliad')?.greekSource.full));
    // Allen's text carries no marks.
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(0);
  });

  it('a link to Murray’s readings brings Murray’s English over a saved Butler, and drops the default ?ed=', async () => {
    localStorage.setItem('reader-trans-iliad', 'butler');
    window.history.replaceState(null, '', '/iliad/book/1?ed=murray-loeb#Il.1.10');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('trans-murray'));
    expect(new URL(window.location.href).searchParams.has('ed')).toBe(false);
    expect(window.location.hash).toBe('#Il.1.10');
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(2);
  });

  it('a saved Butler without a link brings Allen’s text', async () => {
    localStorage.setItem('reader-trans-iliad', 'butler');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: murrayBook(), edition: 'murray-loeb' } });
    // Allen's book replaces the SSR one (fetched, or from fetchBook's cache
    // when an earlier test here loaded it): his label, no marks.
    await waitFor(() => expect(container.querySelector('.rc-pair')?.textContent).toContain('Allen 1931'));
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(0);
    expect(container.querySelector('.reader-body')).toHaveClass('trans-butler');
    expect(new URL(window.location.href).searchParams.has('ed')).toBe(false);
  });
});
