// Reader.svelte's side of the reader header "A2, Atlas left" (John,
// 2026-12-11): the picker's set-edition and set-compare events, the
// compare-state broadcast, and the Aa panel's rows of words. The Iliad with
// its two Greek texts (PUBLIC_EDITIONS=1, stubbed before any module loads).
import { vi } from 'vitest';
vi.hoisted(() => { vi.stubEnv('PUBLIC_EDITIONS', '1'); });

import { fireEvent, render, waitFor } from '@testing-library/svelte';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import Reader from '../components/Reader.svelte';
import { invalidateBookCache, type BookData, type GreekLine } from '../lib/data';

const line = (n: number): GreekLine => ({ n, text: `Greek line ${n}`, tokens: [{ t: 'Greek', o: 0, k: `key${n}` }] });
// Line 350 tells the two Greek texts apart: Murray's οἴνοπα, Allen's ἀπείρονα.
const book = (b: number, murray: boolean): BookData => ({
  book: b,
  segments: [{
    id: 'seg1',
    column: String(b),
    greek: [line(9), murray
      ? { n: 350, text: 'ἐπὶ οἴνοπα πόντον', tokens: [{ t: 'οἴνοπα', o: 4, k: 'oinops' }] }
      : { n: 350, text: 'ἐπ’ ἀπείρονα πόντον', tokens: [{ t: 'ἀπείρονα', o: 4, k: 'apeiron' }] }],
    english: { text: 'English filler.', notes: [], markers: [] },
  }],
});
const bookUrl = /\/data\/iliad\/(ed\/murray-loeb\/)?book-(\d\d)\.json$/;
const serveBooks = async (url: string) => {
  const m = String(url).match(bookUrl);
  if (!m) return { ok: false, status: 404, json: async () => ({}) };
  return { ok: true, status: 200, json: async () => book(Number(m[2]), !!m[1]) };
};
const props = () => ({ work: 'iliad', bookNum: 1, bookData: book(1, true), edition: 'murray-loeb' });
const greek350 = (c: HTMLElement) => c.querySelector('#L1-350 .line-text')?.textContent ?? null;
const body = (c: HTMLElement) => c.querySelector('.reader-body')!;
const send = (name: string, detail: unknown) => window.dispatchEvent(new CustomEvent(name, { detail }));

beforeEach(() => {
  localStorage.clear();
  invalidateBookCache('iliad');
  window.history.replaceState(null, '', '/iliad/book/1');
  vi.stubGlobal('fetch', vi.fn(serveBooks));
});
afterEach(() => { vi.unstubAllGlobals(); });

describe('the picker’s set-edition event', () => {
  it('Murray’s Greek picked beside Butler brings Murray’s English', async () => {
    localStorage.setItem('reader-view', 'both');
    localStorage.setItem('reader-trans-iliad', 'butler');
    const { container } = render(Reader, { props: props() });
    await waitFor(() => expect(greek350(container)).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect(body(container)).toHaveClass('trans-butler');
    send('set-edition', { id: 'murray-loeb' });
    await waitFor(() => expect(body(container)).toHaveClass('trans-murray'));
    await waitFor(() => expect(greek350(container)).toBe('ἐπὶ οἴνοπα πόντον'));
  });

  it('Allen’s Greek picked beside Murray keeps Murray’s English, and edition-state follows', async () => {
    localStorage.setItem('reader-view', 'both');
    const states: string[] = [];
    const on = (e: Event) => states.push((e as CustomEvent<{ id: string }>).detail.id);
    window.addEventListener('edition-state', on);
    const { container } = render(Reader, { props: props() });
    await waitFor(() => expect(greek350(container)).toBe('ἐπὶ οἴνοπα πόντον'));
    send('set-edition', { id: 'allen' });
    await waitFor(() => expect(greek350(container)).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect(body(container)).toHaveClass('trans-murray');
    expect(states.at(-1)).toBe('allen');
    window.removeEventListener('edition-state', on);
  });

  it('an unknown edition is ignored', async () => {
    localStorage.setItem('reader-view', 'both');
    const { container } = render(Reader, { props: props() });
    await waitFor(() => expect(greek350(container)).toBe('ἐπὶ οἴνοπα πόντον'));
    send('set-edition', { id: 'nope' });
    await new Promise((r) => setTimeout(r, 0));
    expect(body(container)).toHaveClass('trans-murray');
    expect(greek350(container)).toBe('ἐπὶ οἴνοπα πόντον');
  });
});

describe('the picker’s set-compare event and the compare-state broadcast', () => {
  it('turns compare on with the sides named, keeps them apart, and turns it off', async () => {
    localStorage.setItem('reader-view', 'both');
    const states: { on: boolean; left: string; right: string }[] = [];
    const on = (e: Event) => states.push((e as CustomEvent).detail);
    window.addEventListener('compare-state', on);
    const { container } = render(Reader, { props: props() });
    await waitFor(() => expect(states.at(-1)).toEqual({ on: false, left: 'murray', right: 'butler' }));

    send('set-compare', { on: true, left: 'butler', right: 'pope' });
    await waitFor(() => expect(body(container)).toHaveClass('trans-compare'));
    expect(states.at(-1)).toEqual({ on: true, left: 'butler', right: 'pope' });
    expect(localStorage.getItem('reader-cmpl-iliad')).toBe('butler');
    expect(localStorage.getItem('reader-cmpr-iliad')).toBe('pope');

    // A side given what the other has: the other moves, as the selects did.
    send('set-compare', { on: true, left: 'pope' });
    await waitFor(() => expect(states.at(-1)).toEqual({ on: true, left: 'pope', right: 'murray' }));

    send('set-compare', { on: false });
    await waitFor(() => expect(body(container)).toHaveClass('trans-murray'));
    expect(states.at(-1)).toEqual({ on: false, left: 'pope', right: 'murray' });
    window.removeEventListener('compare-state', on);
  });

  it('set-compare off returns to the last single translation', async () => {
    localStorage.setItem('reader-view', 'both');
    localStorage.setItem('reader-trans-iliad', 'pope');
    const { container } = render(Reader, { props: props() });
    await waitFor(() => expect(body(container)).toHaveClass('trans-pope'));
    send('set-compare', { on: true });
    await waitFor(() => expect(body(container)).toHaveClass('trans-compare'));
    send('set-compare', { on: false });
    await waitFor(() => expect(body(container)).toHaveClass('trans-pope'));
  });
});

describe('the Aa panel’s rows', () => {
  const row = (label: string) => document.querySelector(`.settings-sidebar [role="group"][aria-label="${label}"]`) as HTMLElement;
  const choice = (label: string, name: string) =>
    Array.from(row(label).querySelectorAll('button')).find((b) => b.textContent === name) as HTMLButtonElement;
  const pressedIn = (label: string) =>
    Array.from(row(label).querySelectorAll('button')).filter((b) => b.getAttribute('aria-pressed') === 'true').map((b) => b.textContent);

  it('Larger stores 1.15 under the size key and is the one pressed', async () => {
    render(Reader, { props: props() });
    await waitFor(() => expect(row('Size')).not.toBeNull());
    expect(pressedIn('Size')).toEqual(['Normal']);
    await fireEvent.click(choice('Size', 'Larger'));
    expect(localStorage.getItem('reader-fs-iliad')).toBe('1.15');
    expect(pressedIn('Size')).toEqual(['Larger']);
  });

  it('values the old sliders saved load as the nearest step', async () => {
    localStorage.setItem('reader-fs-iliad', '1.3');
    localStorage.setItem('reader-lh-iliad', '0.8');
    localStorage.setItem('reader-colw-iliad', '1.05');
    render(Reader, { props: props() });
    await waitFor(() => expect(pressedIn('Size')).toEqual(['Larger']));
    expect(pressedIn('Spacing')).toEqual(['Tighter']);
    expect(pressedIn('Width')).toEqual(['Normal']);
  });

  it('every row has its label as a group name and exactly one choice pressed', async () => {
    render(Reader, { props: props() });
    await waitFor(() => expect(row('Copying')).not.toBeNull());
    const labels = Array.from(document.querySelectorAll('.settings-sidebar .settings-choices[role="group"]'), (g) => g.getAttribute('aria-label'));
    expect(labels).toEqual(expect.arrayContaining(['Size', 'Width', 'Spacing', 'Speech rails', 'Meter', 'Copying']));
    for (const l of labels) expect(pressedIn(l!), l!).toHaveLength(1);
    expect(pressedIn('Width')).toEqual(['Normal']);
    expect(pressedIn('Spacing')).toEqual(['Normal']);
    expect(pressedIn('Copying')).toEqual(['With citation']);
    await fireEvent.click(choice('Copying', 'Plain'));
    expect(pressedIn('Copying')).toEqual(['Plain']);
    expect(localStorage.getItem('reader-cite-copy')).toBe('false');
    await fireEvent.click(choice('Meter', 'Shown'));
    expect(pressedIn('Meter')).toEqual(['Shown']);
    await fireEvent.click(choice('Width', 'Narrow'));
    expect(localStorage.getItem('reader-colw-iliad')).toBe('0.85');
  });

  it('Reset returns the rows to Normal', async () => {
    localStorage.setItem('reader-fs-iliad', '0.9');
    render(Reader, { props: props() });
    await waitFor(() => expect(pressedIn('Size')).toEqual(['Smaller']));
    const reset = Array.from(document.querySelectorAll('.settings-sidebar button')).find((b) => b.textContent === 'Reset') as HTMLButtonElement;
    await fireEvent.click(reset);
    expect(pressedIn('Size')).toEqual(['Normal']);
    expect(localStorage.getItem('reader-fs-iliad')).toBeNull();
  });

  it('a click outside the panel closes it; a click on the Aa toggle or inside it does not', async () => {
    render(Reader, { props: props() });
    await waitFor(() => expect(row('Size')).not.toBeNull());
    const toggle = document.createElement('button');
    toggle.className = 'settings-toggle';
    document.body.appendChild(toggle);
    send('toggle-settings', null);
    await waitFor(() => expect(document.querySelector('.settings-sidebar')).toHaveClass('open'));
    await fireEvent.click(toggle);
    await fireEvent.click(choice('Size', 'Smaller'));
    expect(document.querySelector('.settings-sidebar')).toHaveClass('open');
    await fireEvent.click(document.body);
    await waitFor(() => expect(document.querySelector('.settings-sidebar')).not.toHaveClass('open'));
    toggle.remove();
  });
});
