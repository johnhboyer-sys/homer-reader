// Reader.svelte with the Odyssey's two Greek texts (PUBLIC_EDITIONS=1):
// Murray's 1919 text (the reference) and von der Mühll's (Basel, 1962), read
// whole from the CLLG file. Von der Mühll is no translation's default, but a
// reader may choose him beside any (John, 2026-12-07); his notes name Murray,
// and his brackets show.
import { vi } from 'vitest';
vi.hoisted(() => { vi.stubEnv('PUBLIC_EDITIONS', '1'); });

import { fireEvent, render, waitFor } from '@testing-library/svelte';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import Reader from '../components/Reader.svelte';
import { invalidateBookCache, type BookData } from '../lib/data';
import { getWork, greekEditionNames } from '../lib/works';
import { loadEdition, ownEdition } from '../lib/edition-state';

const tok = (t: string) => [{ t, o: 0, k: t }];
// Book 10 in von der Mühll: 390 differs in letters, 391 in elision only,
// 456 is a line Murray omits, 368-369 are bracketed.
const vdmBook = (): BookData => ({
  book: 10,
  segments: [{
    id: 'seg1',
    column: '10',
    greek: [
      { n: 368, text: 'χέρνιβα', tokens: tok('χέρνιβα'), bracketed: true },
      { n: 369, text: 'ἀργυρέοιο', tokens: tok('ἀργυρέοιο'), bracketed: true },
      { n: 390, text: 'ἴδεν', tokens: tok('ἴδεν'), edition: { difference: 'letters', reference: 'πίεν αἷμα' } },
      { n: 391, text: 'ἐμὲ', tokens: tok('ἐμὲ'), edition: { difference: 'division', reference: 'ἔμʼ ἐκεῖνος' } },
      { n: 455, text: 'φῶς', tokens: tok('φῶς') },
      { n: 456, text: 'διογενὲς', tokens: tok('διογενὲς'), bracketed: true, edition: { difference: 'added' } },
    ],
    english: { text: 'English filler.', notes: [], markers: [] },
  }],
});
const murrayBook = (): BookData => ({
  book: 10,
  segments: [{
    id: 'seg1',
    column: '10',
    greek: [
      { n: 368, text: 'χέρνιβα', tokens: tok('χέρνιβα') },
      { n: 369, text: 'ἀργυρέοιο', tokens: tok('ἀργυρέοιο') },
      { n: 390, text: 'πίεν αἷμα', tokens: tok('πίεν') },
      { n: 391, text: 'ἔμʼ ἐκεῖνος', tokens: tok('ἔμʼ') },
      { n: 455, text: 'φῶς', tokens: tok('φῶς') },
    ],
    english: { text: 'English filler.', notes: [], markers: [] },
  }],
});

const ok = (data: unknown) => ({ ok: true, status: 200, json: async () => data });
const bookUrl = /\/data\/odyssey\/(ed\/von-der-muehll\/)?book-(\d\d)\.json$/;
const serveBooks = async (url: string) => {
  const m = String(url).match(bookUrl);
  if (!m) return { ok: false, status: 404, json: async () => ({}) };
  return ok(m[1] ? vdmBook() : murrayBook());
};

beforeEach(() => {
  localStorage.clear();
  invalidateBookCache('odyssey');
  window.history.replaceState(null, '', '/odyssey/book/10');
  vi.stubGlobal('fetch', vi.fn(serveBooks));
});
afterEach(() => {
  vi.unstubAllGlobals();
});

const lineText = (container: HTMLElement, id: string) =>
  container.querySelector(`#${id} .line-text`)?.textContent ?? null;

describe('Odyssey Greek editions (PUBLIC_EDITIONS=1)', () => {
  const odyssey = getWork('odyssey');

  it('Murray 1919 is the reference; von der Mühll 1962 is the second text, under ed/von-der-muehll/', () => {
    expect(odyssey?.greekEditions?.map((e) => [e.id, e.short, e.path])).toEqual([
      ['murray-loeb', 'Murray 1919', ''],
      ['von-der-muehll', 'von der Mühll 1962', 'ed/von-der-muehll/'],
    ]);
    // The poem page's Greek row: "Murray 1919 · von der Mühll 1962".
    expect(greekEditionNames(odyssey!)).toEqual([{ name: 'Murray', year: '1919' }, { name: 'von der Mühll', year: '1962' }]);
  });

  it('every translation stands beside Murray’s Greek by default; a von der Mühll link opens beside it', () => {
    for (const t of ['murray', 'butler', 'pope', 'kosmos']) expect(ownEdition(odyssey, t)).toBe('murray-loeb');
    expect(loadEdition(odyssey, { trans: 'butler', view: 'both', ed: 'von-der-muehll' }))
      .toEqual({ ed: 'von-der-muehll', trans: 'butler' });
    expect(loadEdition(odyssey, { trans: 'butler', view: 'greek', ed: 'von-der-muehll' }))
      .toEqual({ ed: 'von-der-muehll', trans: 'butler' });
  });

  it('marks von der Mühll’s lines against Murray’s: letters and added, not division', async () => {
    const { container } = render(Reader, { props: { work: 'odyssey', bookNum: 10, bookData: vdmBook(), edition: 'von-der-muehll' } });
    expect(container.querySelectorAll('.ed-mark')).toHaveLength(2);
    expect(container.querySelector('#L10-390 .ed-mark')?.getAttribute('aria-label')).toBe('Murray reads: πίεν αἷμα');
    expect(container.querySelector('#L10-456 .ed-mark')?.getAttribute('aria-label')).toBe('Not in Murray’s text');
    expect(container.querySelector('#L10-391 .ed-mark')).toBeNull();
    expect(container.querySelector('.ed-legend')?.textContent?.trim())
      .toBe('≠ von der Mühll reads differently from Murray here; select it for Murray’s line.');

    await fireEvent.click(container.querySelector('#L10-390 .ed-mark') as HTMLButtonElement);
    expect(container.querySelector('#L10-390 .ed-note')?.textContent).toContain('Murray (1919): πίεν αἷμα');
  });

  it('shows his bracketed lines in brackets, the line text itself unchanged', () => {
    const { container } = render(Reader, { props: { work: 'odyssey', bookNum: 10, bookData: vdmBook(), edition: 'von-der-muehll' } });
    for (const id of ['L10-368', 'L10-369', 'L10-456']) {
      const el = container.querySelector(`#${id}`)!;
      expect(el).toHaveClass('bracketed');
      expect([...el.querySelectorAll('.line-bracket')].map((b) => b.textContent)).toEqual(['[', ']']);
    }
    expect(container.querySelector('#L10-455')).not.toHaveClass('bracketed');
    expect(container.querySelector('.verse-bracket-legend:not(.ed-legend)')).not.toBeNull();
  });

  it('the bilingual view’s picker puts von der Mühll beside the translation', async () => {
    const { container } = render(Reader, { props: { work: 'odyssey', bookNum: 10, bookData: murrayBook(), edition: 'murray-loeb' } });
    await waitFor(() => expect(container.querySelector('.reader-body')).toHaveClass('view-both'));
    const select = container.querySelector('select.rc-ed-select') as HTMLSelectElement;
    expect([...select.options].map((o) => o.textContent)).toEqual(['Murray 1919', 'von der Mühll 1962']);
    const trans = new URL(window.location.href).searchParams.get('trans');
    select.value = 'von-der-muehll';
    await fireEvent.change(select);
    await waitFor(() => expect(lineText(container, 'L10-390')).toBe('ἴδεν'));
    expect(container.querySelector('.reader-body')).toHaveClass('view-both');
    expect(new URL(window.location.href).searchParams.get('ed')).toBe('von-der-muehll');
    expect(new URL(window.location.href).searchParams.get('trans')).toBe(trans);
  });

  it('the Greek view’s picker switches between the two texts', async () => {
    window.history.replaceState(null, '', '/odyssey/book/10?view=greek');
    const { container } = render(Reader, { props: { work: 'odyssey', bookNum: 10, bookData: murrayBook(), edition: 'murray-loeb' } });
    const select = await waitFor(() => {
      const el = container.querySelector('select.rc-ed-select') as HTMLSelectElement | null;
      expect(el).not.toBeNull();
      return el!;
    });
    expect([...select.options].map((o) => o.textContent)).toEqual(['Murray 1919', 'von der Mühll 1962']);
    expect(container.querySelector('#L10-456')).toBeNull();
    select.value = 'von-der-muehll';
    await fireEvent.change(select);
    await waitFor(() => expect(lineText(container, 'L10-390')).toBe('ἴδεν'));
    expect(container.querySelector('#L10-456')).not.toBeNull();
    expect(new URL(window.location.href).searchParams.get('ed')).toBe('von-der-muehll');
  });
});
