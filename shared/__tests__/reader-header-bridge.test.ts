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
import { readFileSync } from 'node:fs';
import path from 'node:path';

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
// global.css's gate for the desktop Aa popover (and the header's one line).
const POPOVER = '(min-width: 691px) and (height > 500px)';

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

// The header's picker script (ReaderShell.astro), run against a stand-in of
// its markup before the island mounts, as on a slow page.
const shellSrc = readFileSync(path.resolve(process.cwd(), '../app/src/components/ReaderShell.astro'), 'utf8');
const pickerScript = Array.from(shellSrc.matchAll(/<script is:inline>([\s\S]*?)<\/script>/g), (m) => m[1])
  .find((src) => src.includes("getAttribute('data-picker')"))!;
const headerStandIn = () => {
  const data = {
    work: 'iliad', editionsOn: true, ref: 'allen',
    eds: [{ id: 'allen', short: 'Allen 1931' }, { id: 'murray-loeb', short: 'Murray 1924–25' }],
    trs: [{ id: 'murray', short: 'Murray' }, { id: 'butler', short: 'Butler' }, { id: 'pope', short: 'Pope' }],
    fits: { murray: ['allen', 'murray-loeb'], butler: ['allen'], pope: ['allen'] },
    cmp: ['murray', 'butler'],
  };
  // An earlier test's header, gone from the page, still listens: close its
  // menu so its Escape handler stands aside.
  window.dispatchEvent(new CustomEvent('settings-state', { detail: { open: true } }));
  const header = document.createElement('header');
  header.className = 'page-header rh';
  header.innerHTML = `<div class="rh-ctl" data-picker='${JSON.stringify(data)}'>
    <span class="rh-pick"><button type="button" class="rh-pick-btn" aria-expanded="false"><span class="pk-ed"></span><span class="pk-sep"></span><span class="pk-tr"></span></button>
      <div class="rh-menu" id="rh-texts" hidden>
        <ul>${data.eds.map((e) => `<li><button type="button" data-ed="${e.id}" aria-pressed="${e.id === 'murray-loeb'}">${e.short}</button></li>`).join('')}</ul>
        <ul>${data.trs.map((t) => `<li><button type="button" data-tr="${t.id}" aria-pressed="${t.id === 'murray'}">${t.short}</button></li>`).join('')}</ul>
        <p class="rh-cmp-on"><button type="button" data-compare="on">Compare two translations</button></p>
        <div class="rh-cmp" hidden>${['left', 'right'].map((side) => `<p class="rh-opt" data-side="${side}">${data.trs.map((t) => `<button type="button" data-cmp="${t.id}" aria-pressed="false">${t.short}</button>`).join('')}</p>`).join('')}<p class="rh-cmp-off"><button type="button" data-compare="off">One translation</button></p></div>
      </div></span>
    <div id="nav-view-toggle"><button type="button" data-view="greek">Greek</button><button type="button" data-view="both">Both</button><button type="button" data-view="english">English</button><button type="button" data-view-compare aria-pressed="false">Compare</button></div>
  </div>`;
  document.body.appendChild(header);
  new Function(pickerScript)();
  return header;
};

describe('header picks made before the island mounts', () => {
  afterEach(() => {
    document.querySelectorAll('header.page-header').forEach((h) => h.remove());
    delete (window as unknown as { __navPrehydrated?: unknown }).__navPrehydrated;
  });

  it('Compare clicked before mount ends in compare, with the sides chosen', async () => {
    localStorage.setItem('reader-view', 'both');
    const header = headerStandIn();
    header.querySelector<HTMLButtonElement>('[data-view-compare]')!.click();
    header.querySelector<HTMLButtonElement>('.rh-opt[data-side="right"] button[data-cmp="pope"]')!.click();
    const { container } = render(Reader, { props: props() });
    await waitFor(() => expect(body(container)).toHaveClass('trans-compare'));
    expect(localStorage.getItem('reader-cmpr-iliad')).toBe('pope');
  });

  // Finding 1 (Codex re-check, 2026-12-11): Compare before mount must not
  // overwrite the single translation "One translation" returns to.
  it('Butler saved, Compare before mount: after mount, One translation returns to Butler', async () => {
    localStorage.setItem('reader-view', 'both');
    localStorage.setItem('reader-trans-iliad', 'butler');
    const header = headerStandIn();
    header.querySelector<HTMLButtonElement>('[data-view-compare]')!.click();
    expect(localStorage.getItem('reader-trans-iliad')).toBe('butler');
    const { container } = render(Reader, { props: props() });
    await waitFor(() => expect(body(container)).toHaveClass('trans-compare'));
    header.querySelector<HTMLButtonElement>('button[data-compare="off"]')!.click();
    await waitFor(() => expect(body(container)).toHaveClass('trans-butler'));
  });

  // Finding 7: open Compare from the keyboard before mount, choose both
  // sides, then mount: the pair on screen is the one chosen, and Escape
  // still returns focus to Compare.
  it('Compare from the keyboard before mount, both sides chosen: that pair after mount, Escape back to Compare', async () => {
    localStorage.setItem('reader-view', 'both');
    const header = headerStandIn();
    const cmp = header.querySelector<HTMLButtonElement>('[data-view-compare]')!;
    cmp.focus();
    cmp.click();
    const left = (id: string) => header.querySelector<HTMLButtonElement>(`.rh-opt[data-side="left"] button[data-cmp="${id}"]`)!;
    const right = (id: string) => header.querySelector<HTMLButtonElement>(`.rh-opt[data-side="right"] button[data-cmp="${id}"]`)!;
    // Focus is on the Left side chosen (Murray, the default).
    expect(document.activeElement).toBe(left('murray'));
    left('pope').click();
    right('murray').click();
    const { container } = render(Reader, { props: props() });
    await waitFor(() => expect(body(container)).toHaveClass('trans-compare'));
    const labels = () => Array.from(container.querySelectorAll('.col-label'), (e) => e.textContent ?? '');
    await waitFor(() => expect(labels().length).toBeGreaterThanOrEqual(2));
    expect(labels()[0]).toMatch(/^Pope/);
    expect(labels()[1]).toMatch(/^Murray/);
    expect(localStorage.getItem('reader-cmpl-iliad')).toBe('pope');
    expect(localStorage.getItem('reader-cmpr-iliad')).toBe('murray');
    right('murray').focus();
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    expect(header.querySelector<HTMLElement>('#rh-texts')!.hidden).toBe(true);
    expect(document.activeElement).toBe(cmp);
  });

  // Finding 2: picks replay in click order, through the pairing rules. With
  // ?view=greek&trans=butler&ed=allen, Murray's Greek then Both: what the
  // same two clicks give after mount is what they give before it.
  const greekThenBoth = async (beforeMount: boolean) => {
    window.history.replaceState(null, '', '/iliad/book/1?view=greek&trans=butler&ed=allen');
    const header = headerStandIn();
    const click = () => {
      header.querySelector<HTMLButtonElement>('button[data-ed="murray-loeb"]')!.click();
      header.querySelector<HTMLButtonElement>('button[data-view="both"]')!.click();
    };
    if (beforeMount) click();
    const r = render(Reader, { props: props() });
    if (!beforeMount) {
      await waitFor(() => expect(r.container.querySelector('.reader-body')).toHaveClass('view-greek'));
      await waitFor(() => expect(greek350(r.container)).toBe('ἐπ’ ἀπείρονα πόντον'));
      click();
    }
    await waitFor(() => expect(r.container.querySelector('.reader-body')).not.toHaveClass('view-greek'));
    await new Promise((res) => setTimeout(res, 20));
    await waitFor(() => expect(greek350(r.container)).not.toBeNull());
    const b = body(r.container);
    const out = {
      trans: Array.from(b.classList).find((c) => /^trans-/.test(c)),
      view: Array.from(b.classList).find((c) => /^view-/.test(c)),
      greek: greek350(r.container),
    };
    r.unmount();
    header.remove();
    delete (window as unknown as { __navPrehydrated?: unknown }).__navPrehydrated;
    localStorage.clear();
    return out;
  };
  it('a Greek text then a view, picked before mount, end as the same clicks after mount do', async () => {
    const after = await greekThenBoth(false);
    // After mount: Butler stays, and Both brings back Allen's Greek beside it.
    expect(after).toEqual({ trans: 'trans-butler', view: 'view-both', greek: 'ἐπ’ ἀπείρονα πόντον' });
    const before = await greekThenBoth(true);
    expect(before).toEqual(after);
  });

  it('a Greek text picked before mount is applied', async () => {
    localStorage.setItem('reader-view', 'both');
    const header = headerStandIn();
    header.querySelector<HTMLButtonElement>('button[data-ed="allen"]')!.click();
    const { container } = render(Reader, { props: props() });
    await waitFor(() => expect(greek350(container)).toBe('ἐπ’ ἀπείρονα πόντον'));
    expect(body(container)).toHaveClass('trans-murray');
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

  // The desktop panel is a popover, not a modal sheet (John, 2026-12-11).
  const openPanel = async () => {
    render(Reader, { props: props() });
    await waitFor(() => expect(row('Size')).not.toBeNull());
    send('toggle-settings', null);
    await waitFor(() => expect(document.querySelector('.settings-sidebar')).toHaveClass('open'));
    const last = Array.from(document.querySelectorAll<HTMLButtonElement>('.settings-sidebar button')).at(-1)!;
    last.focus();
    const tab = new KeyboardEvent('keydown', { key: 'Tab', bubbles: true, cancelable: true });
    last.dispatchEvent(tab);
    return tab;
  };
  const viewport = (sheet: boolean) => vi.spyOn(window, 'matchMedia').mockImplementation((q: string) => ({
    matches: q === POPOVER ? !sheet : false,
    media: q, onchange: null, addListener() {}, removeListener() {},
    addEventListener() {}, removeEventListener() {}, dispatchEvent: () => false,
  }) as MediaQueryList);

  it('on a desktop, Tab may leave the Aa panel', async () => {
    viewport(false);
    expect((await openPanel()).defaultPrevented).toBe(false);
  });

  it('on a phone the sheet keeps Tab inside', async () => {
    viewport(true);
    expect((await openPanel()).defaultPrevented).toBe(true);
  });

  // Finding 6: one boundary. The Tab rule asks the very query the stylesheet
  // gates the popover on, and the stylesheet's sheet rule is its complement,
  // so no fractional size (500.5px tall) is neither.
  it('the popover gate, its complement and the Tab rule share one query', () => {
    const reader = readFileSync(path.resolve(process.cwd(), 'components/Reader.svelte'), 'utf8');
    const css = readFileSync(path.resolve(process.cwd(), 'styles/global.css'), 'utf8');
    expect(reader).toContain(`const POPOVER_QUERY = '${POPOVER}';`);
    expect(css).toContain(`@media ${POPOVER} {\n  .page-header.rh { min-height: 3.4rem;`);
    expect(css).toContain(`@media not all and ${POPOVER} {\n  .reader-page .settings-body :is(.settings-trans, .settings-compact-only) { display: block; }`);
    expect(css).not.toMatch(/@media \(min-width: 691px\) and \(max-height: 500px\)/);
  });
});

// ── The strip above the columns, Both view, two Greek texts ────────────────
describe('the strip’s pair line at desktop width', () => {
  it('hides the dot with the Greek-text select, leaving no bare " · " (Reading posture keeps the strip)', async () => {
    const css = readFileSync(path.resolve(process.cwd(), 'styles/global.css'), 'utf8');
    const happy = (window as unknown as { happyDOM: { setViewport: (v: { width: number; height: number }) => void } }).happyDOM;
    happy.setViewport({ width: 1440, height: 900 });
    const sheet = document.createElement('style');
    sheet.textContent = css;
    document.head.appendChild(sheet);
    document.body.classList.add('reader-page');
    try {
      localStorage.setItem('reader-view', 'both');
      const { container } = render(Reader, { props: props() });
      const pair = await waitFor(() => {
        const el = container.querySelector<HTMLElement>('.rc-pair');
        expect(el?.querySelector('.rc-ed-select')).toBeTruthy();
        return el!;
      });
      // The select is hidden at this width (the header's picker replaces it).
      expect(getComputedStyle(pair.querySelector('.rc-ed-select')!).display).toBe('none');
      // The text a reader sees: every node not inside a hidden element.
      const shown = (n: Node): string => n.nodeType === Node.TEXT_NODE ? n.textContent ?? ''
        : n instanceof HTMLElement && getComputedStyle(n).display === 'none' ? ''
        : Array.from(n.childNodes).map(shown).join('');
      expect(shown(pair).trim()).not.toMatch(/^·/);
      expect(shown(pair)).toMatch(/Murray/);
    } finally {
      document.body.classList.remove('reader-page');
      sheet.remove();
      happy.setViewport({ width: 1024, height: 768 });
    }
  });
});
