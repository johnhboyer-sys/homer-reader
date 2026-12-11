// The reader header "A2, Atlas left" (John, 2026-12-11): one line of plain
// words and icons, the picker for the Greek text and the translation, and
// Compare beside the views.
//   1. The header's markup: what left it, the crumbs, Aa, Atlas.
//   2. The picker's plain script, run against a stand-in of that markup.
import { describe, it, expect, beforeEach } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { render, waitFor } from '@testing-library/svelte';
import HelpButton from '../components/HelpButton.svelte';

const shell = readFileSync(path.resolve(process.cwd(), 'src/components/ReaderShell.astro'), 'utf8');
const header = (() => {
  const start = shell.indexOf('<header class="page-header rh">');
  return shell.slice(start, shell.indexOf('</header>', start));
})();
// The header's markup without comments or scripts: what a reader can see.
const markup = header
  .replace(/<!--[\s\S]*?-->/g, '')
  .replace(/<script[\s\S]*?<\/script>/g, '')
  .replace(/\{\/\*[\s\S]*?\*\/\}/g, '')
  .replace(/^\s*\/\/.*$/gm, '');
const element = (open: RegExp, tag: string) => {
  const m = open.exec(markup);
  expect(m, String(open)).not.toBeNull();
  return markup.slice(m!.index, markup.indexOf(`</${tag}>`, m!.index) + tag.length + 3);
};

describe('the reader header markup', () => {
  it('finds the header', () => expect(header.length).toBeGreaterThan(1000));

  it('Aa says "Aa", with no "Settings" word, and names itself', () => {
    expect(markup).not.toMatch(/>\s*Settings\s*</);
    const aa = element(/<button[^>]*class="settings-toggle"/, 'button');
    expect(aa).toContain('aria-label="Aa: text and display settings"');
    expect(aa.replace(/<[^>]+>/g, '').trim()).toBe('Aa');
  });

  it('has no Help button, Support link, Lexicon link, ⌘K hint or select', () => {
    expect(header).not.toMatch(/<HelpButton\b/);
    expect(header).not.toMatch(/SUPPORT_URL|header-support|Support the site/);
    expect(header).not.toMatch(/\/lemma\//);
    expect(header).not.toMatch(/⌘K|hs-kbd/);
    expect(header).not.toMatch(/<select\b/);
  });

  it('keeps the Help window on the page, opened from Contents', () => {
    expect(shell).toMatch(/<div class="reader-help"><HelpButton client:load \/><\/div>/);
    expect(shell).toMatch(/\.reader-help \.help-trigger\.help-trigger \{ display: none; \}/);
    expect(shell).toMatch(/class="toc-action toc-help"/);
  });

  it('the crumbs link home and to the poem page, and mark the book as the current page', () => {
    const crumbs = element(/<div class="header-title">/, 'div');
    expect(crumbs).toContain('href={`${base}/`}');
    expect(crumbs).toContain('href={`${base}${workLanding(workId)}/`}');
    expect(crumbs).toMatch(/<span class="crumb-book" aria-current="page">Book \{label\}<\/span>/);
  });

  it('Atlas is its icon alone, named by its label', () => {
    const atlas = element(/<button[^>]*class="nav-chart-room"/, 'button');
    expect(atlas).toContain('aria-label="Atlas: maps for this scene"');
    const visible = atlas.replace(/<span[^>]*aria-hidden="true"[^>]*>[\s\S]*?<\/span>/g, '').replace(/<[^>]+>/g, '').trim();
    expect(visible).toBe('');
  });

  it('Go to is its icon alone, named by its label', () => {
    const go = element(/<button[^>]*class="command-palette-trigger"/, 'button');
    expect(go).toContain('aria-label="Go to book, scene, or citation"');
    expect(go.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, '').trim()).toBe('');
  });
});

// ── The picker script ──────────────────────────────────────────────────────
const pickerScript = (() => {
  const found = Array.from(shell.matchAll(/<script is:inline>([\s\S]*?)<\/script>/g), (m) => m[1])
    .filter((s) => s.includes("getAttribute('data-picker')"));
  return found;
})();

const DATA = {
  work: 'iliad',
  editionsOn: true,
  ref: 'allen',
  eds: [{ id: 'allen', short: 'Allen 1931' }, { id: 'murray-loeb', short: 'Murray 1924–25' }],
  trs: [{ id: 'murray', short: 'Murray' }, { id: 'butler', short: 'Butler' }, { id: 'pope', short: 'Pope' }],
  fits: { murray: ['allen', 'murray-loeb'], butler: ['allen', 'murray-loeb'], pope: ['allen', 'murray-loeb'] },
};

const mount = (data: typeof DATA | Record<string, unknown> = DATA) => {
  // Each test's script stays listening on window and document; close any menu
  // an earlier one left open, so its Escape handler stands aside.
  window.dispatchEvent(new CustomEvent('settings-state', { detail: { open: true } }));
  const items = (attr: string, list: { id: string; short: string }[], pressed: string) =>
    list.map((x) => `<li><button type="button" ${attr}="${x.id}" aria-pressed="${x.id === pressed}">${x.short}</button></li>`).join('');
  const opts = (side: string) => `<p class="rh-opt" data-side="${side}">${DATA.trs.map((t) => `<button type="button" data-cmp="${t.id}" aria-pressed="false">${t.short}</button>`).join('')}</p>`;
  document.body.innerHTML = `
    <header class="page-header rh"><div class="rh-ctl nav-controls" data-work="iliad" data-picker='${JSON.stringify(data)}'>
      <span class="rh-pick" data-view="both">
        <button type="button" class="rh-pick-btn" aria-expanded="false" aria-controls="rh-texts"><span class="pk-ed">Murray 1924–25</span><span class="pk-sep"> · </span><span class="pk-tr">Murray</span></button>
        <div class="rh-menu" id="rh-texts" hidden>
          <ul>${items('data-ed', DATA.eds, 'murray-loeb')}</ul>
          <ul>${items('data-tr', DATA.trs, 'murray')}</ul>
          <p class="rh-cmp-on"><button type="button" data-compare="on">Compare two translations</button></p>
          <div class="rh-cmp" hidden>${opts('left')}${opts('right')}<p class="rh-cmp-off"><button type="button" data-compare="off">One translation</button></p></div>
        </div>
      </span>
      <div class="view-toggle nav-view-toggle" id="nav-view-toggle" role="group">
        <button type="button" data-view="greek" aria-pressed="false">Greek</button>
        <button type="button" data-view="both" aria-pressed="true">Both</button>
        <button type="button" data-view="english" aria-pressed="false">English</button>
        <button type="button" data-view-compare aria-pressed="false">Compare</button>
      </div>
    </div></header>
    <button type="button" id="elsewhere">elsewhere</button>`;
  if (pickerScript.length !== 1) throw new Error('picker script not found');
  new Function(pickerScript[0])();
};

const $ = <T extends Element = HTMLButtonElement>(sel: string) => document.querySelector<T>(sel)!;
const label = () => $('.rh-pick-btn').textContent;
const pressed = (sel: string) => $(sel).getAttribute('aria-pressed');
const record = () => {
  const seen: { name: string; detail: unknown }[] = [];
  for (const name of ['set-trans', 'set-edition', 'set-compare', 'set-view', 'close-settings']) {
    window.addEventListener(name, (e) => seen.push({ name, detail: (e as CustomEvent).detail }));
  }
  return seen;
};
const state = (name: string, detail: unknown) => window.dispatchEvent(new CustomEvent(name, { detail }));

describe('the picker script', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute('data-rview');
    delete (window as unknown as { __navPrehydrated?: unknown }).__navPrehydrated;
  });

  it('is one inline script', () => expect(pickerScript).toHaveLength(1));

  it('a translation item dispatches set-trans and records the pick for the reader island', () => {
    mount();
    const seen = record();
    $('button[data-tr="butler"]').click();
    expect(seen).toContainEqual({ name: 'set-trans', detail: { id: 'butler' } });
    expect((window as unknown as { __navPrehydrated: { trans?: string } }).__navPrehydrated.trans).toBe('butler');
    expect(localStorage.getItem('reader-trans-iliad')).toBe('butler');
    expect(pressed('button[data-tr="butler"]')).toBe('true');
    expect(pressed('button[data-tr="murray"]')).toBe('false');
  });

  it('an edition item dispatches set-edition; one the state does not allow does nothing', () => {
    mount();
    const seen = record();
    $('button[data-ed="allen"]').click();
    expect(seen).toContainEqual({ name: 'set-edition', detail: { id: 'allen' } });
    // In compare only the reference text is offered.
    state('compare-state', { on: true, left: 'murray', right: 'butler' });
    expect($('button[data-ed="murray-loeb"]').getAttribute('aria-disabled')).toBe('true');
    expect($('button[data-ed="allen"]').hasAttribute('aria-disabled')).toBe(false);
    seen.length = 0;
    $('button[data-ed="murray-loeb"]').click();
    expect(seen.filter((s) => s.name === 'set-edition')).toEqual([]);
    // The Greek view offers every text.
    state('view-state', { view: 'greek' });
    expect($('button[data-ed="murray-loeb"]').hasAttribute('aria-disabled')).toBe(false);
  });

  it('Compare turns compare on and opens the menu; from the Greek view it moves to Both', () => {
    document.documentElement.setAttribute('data-rview', 'greek');
    mount();
    const seen = record();
    $('[data-view-compare]').click();
    expect(seen.find((s) => s.name === 'set-compare')?.detail).toEqual({ on: true });
    expect(seen).toContainEqual({ name: 'set-view', detail: { view: 'both' } });
    expect($('#rh-texts').hidden).toBe(false);
    expect($('.rh-pick-btn').getAttribute('aria-expanded')).toBe('true');
    // Opening the picker closes the Aa panel without taking focus back to it.
    expect(seen).toContainEqual({ name: 'close-settings', detail: { focus: false } });
    // The click that opened it does not close it again on its way up.
    expect($('#rh-texts').hidden).toBe(false);
  });

  it('Compare pressed while comparing returns to one translation', () => {
    mount();
    state('compare-state', { on: true, left: 'murray', right: 'butler' });
    const seen = record();
    $('[data-view-compare]').click();
    expect(seen).toContainEqual({ name: 'set-compare', detail: { on: false } });
  });

  it('a view word while comparing leaves compare and sets that view', () => {
    mount();
    state('compare-state', { on: true, left: 'murray', right: 'butler' });
    const seen = record();
    $('button[data-view="english"]').click();
    expect(seen.map((s) => s.name)).toEqual(['set-compare', 'set-view']);
    expect(seen[0].detail).toEqual({ on: false });
    expect(seen[1].detail).toEqual({ view: 'english' });
    expect(localStorage.getItem('reader-view')).toBe('english');
  });

  it('a side cannot pick what the other side has', () => {
    mount();
    state('compare-state', { on: true, left: 'murray', right: 'butler' });
    const seen = record();
    const leftButler = $('.rh-opt[data-side="left"] button[data-cmp="butler"]');
    expect(leftButler.getAttribute('aria-disabled')).toBe('true');
    leftButler.click();
    expect(seen).toEqual([]);
    $('.rh-opt[data-side="left"] button[data-cmp="pope"]').click();
    expect(seen).toContainEqual({ name: 'set-compare', detail: { on: true, left: 'pope', right: 'butler' } });
  });

  it('Escape closes the menu and returns focus to its button; a click outside closes it', () => {
    mount();
    const btn = $('.rh-pick-btn');
    btn.click();
    expect($('#rh-texts').hidden).toBe(false);
    $('button[data-tr="pope"]').focus();
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    expect($('#rh-texts').hidden).toBe(true);
    expect(btn.getAttribute('aria-expanded')).toBe('false');
    expect(document.activeElement).toBe(btn);
    btn.click();
    $('#elsewhere').click();
    expect($('#rh-texts').hidden).toBe(true);
  });

  it('closes when the Aa panel opens', () => {
    mount();
    $('.rh-pick-btn').click();
    expect($('#rh-texts').hidden).toBe(false);
    state('settings-state', { open: true });
    expect($('#rh-texts').hidden).toBe(true);
  });

  it('aria-pressed and the label follow trans-state, edition-state, view-state and compare-state', () => {
    mount();
    expect(label()).toBe('Murray 1924–25 · Murray');
    state('trans-state', { id: 'butler' });
    state('edition-state', { id: 'allen' });
    expect(pressed('button[data-tr="butler"]')).toBe('true');
    expect(pressed('button[data-ed="allen"]')).toBe('true');
    expect(pressed('button[data-ed="murray-loeb"]')).toBe('false');
    expect(label()).toBe('Allen 1931 · Butler');
    state('view-state', { view: 'greek' });
    expect(label()).toBe('Allen 1931');
    expect(pressed('button[data-view="greek"]')).toBe('true');
    state('view-state', { view: 'both' });
    state('compare-state', { on: true, left: 'butler', right: 'pope' });
    expect(label()).toBe('Butler · Pope');
    expect(pressed('[data-view-compare]')).toBe('true');
    expect(pressed('button[data-view="both"]')).toBe('false');
    expect(pressed('button[data-tr="butler"]')).toBe('false');
    expect(pressed('.rh-opt[data-side="left"] button[data-cmp="butler"]')).toBe('true');
    expect(pressed('.rh-opt[data-side="right"] button[data-cmp="pope"]')).toBe('true');
    expect($('.rh-cmp').hidden).toBe(false);
    expect($('.rh-cmp-on').hidden).toBe(true);
    state('compare-state', { on: false, left: 'butler', right: 'pope' });
    expect(pressed('[data-view-compare]')).toBe('false');
    expect(pressed('button[data-view="both"]')).toBe('true');
    expect(label()).toBe('Allen 1931 · Butler');
  });

  it('a comparison the Greek view or the Reading posture hides is neither named nor pressed, and is kept', () => {
    mount();
    state('trans-state', { id: 'butler' });
    state('edition-state', { id: 'allen' });
    state('compare-state', { on: true, left: 'butler', right: 'pope' });
    state('view-state', { view: 'greek' });
    expect(label()).toBe('Allen 1931');
    expect(pressed('[data-view-compare]')).toBe('false');
    expect(pressed('button[data-view="greek"]')).toBe('true');
    expect($('.rh-cmp').hidden).toBe(true);
    // Reading shows the last single translation, without the Greek.
    state('view-state', { view: 'both' });
    state('reading-state', { reading: true });
    expect(label()).toBe('Butler');
    expect(pressed('button[data-tr="butler"]')).toBe('true');
    // Back in Scholar the saved comparison is on screen again.
    state('reading-state', { reading: false });
    expect(label()).toBe('Butler · Pope');
    expect(pressed('[data-view-compare]')).toBe('true');
  });

  it('picks before the island mounts go on one queue, in click order', () => {
    localStorage.setItem('reader-trans-iliad', 'butler');
    mount();
    const pre = () => (window as unknown as { __navPrehydrated: { actions?: unknown[]; trans?: string; view?: string } }).__navPrehydrated;
    $('button[data-ed="allen"]').click();
    $('[data-view-compare]').click();
    // Compare writes no translation key: the saved single one stays for
    // "One translation" to return to.
    expect(localStorage.getItem('reader-trans-iliad')).toBe('butler');
    $('.rh-opt[data-side="left"] button[data-cmp="pope"]').click();
    $('.rh-opt[data-side="right"] button[data-cmp="murray"]').click();
    $('button[data-compare="off"]').click();
    $('button[data-view="greek"]').click();
    $('button[data-tr="pope"]').click();
    expect(pre().actions).toEqual([
      { type: 'edition', id: 'allen' },
      { type: 'compare', on: true },
      { type: 'side', side: 0, id: 'pope' },
      { type: 'side', side: 1, id: 'murray' },
      { type: 'compare', on: false },
      { type: 'view', view: 'greek' },
      { type: 'trans', id: 'pope' },
    ]);
    // The translation and view fields and keys, as before.
    expect(pre().trans).toBe('pope');
    expect(pre().view).toBe('greek');
    expect(localStorage.getItem('reader-trans-iliad')).toBe('pope');
  });

  it('one click’s second action is marked as the same click', () => {
    document.documentElement.setAttribute('data-rview', 'greek');
    mount();
    const pre = () => (window as unknown as { __navPrehydrated: { actions?: unknown[] } }).__navPrehydrated;
    $('[data-view-compare]').click();
    $('button[data-view="english"]').click();
    expect(pre().actions).toEqual([
      { type: 'compare', on: true },
      { type: 'view', view: 'both', same: true },
      { type: 'compare', on: false },
      { type: 'view', view: 'english', same: true },
    ]);
  });

  it('a comparison started before mount names both sides, and each side pick keeps the other', () => {
    mount();
    $('[data-view-compare]').click();
    expect(label()).toBe('Murray · Butler');
    $('.rh-opt[data-side="left"] button[data-cmp="pope"]').click();
    expect(label()).toBe('Pope · Butler');
    $('.rh-opt[data-side="right"] button[data-cmp="murray"]').click();
    expect(label()).toBe('Pope · Murray');
    expect(pressed('.rh-opt[data-side="left"] button[data-cmp="pope"]')).toBe('true');
    expect(pressed('.rh-opt[data-side="right"] button[data-cmp="murray"]')).toBe('true');
  });

  it('a saved pair is the one shown before mount', () => {
    localStorage.setItem('reader-cmpl-iliad', 'pope');
    localStorage.setItem('reader-cmpr-iliad', 'murray');
    mount();
    $('[data-view-compare]').click();
    expect(label()).toBe('Pope · Murray');
  });

  it('Reading offers no Compare in the menu, and keeps a saved pair for Scholar', () => {
    mount();
    state('compare-state', { on: true, left: 'butler', right: 'pope' });
    state('reading-state', { reading: true });
    expect($('.rh-cmp-on').hidden).toBe(true);
    expect($('.rh-cmp').hidden).toBe(true);
    state('compare-state', { on: false, left: 'butler', right: 'pope' });
    expect($('.rh-cmp-on').hidden).toBe(true);
    state('reading-state', { reading: false });
    expect($('.rh-cmp-on').hidden).toBe(false);
    state('compare-state', { on: true, left: 'butler', right: 'pope' });
    expect(label()).toBe('Butler · Pope');
  });

  it('Compare from the keyboard focuses the Left side chosen, never an unavailable one', () => {
    mount();
    // Murray saved on the right: Murray is unavailable on the left.
    state('compare-state', { on: false, left: 'butler', right: 'murray' });
    const cmp = $('[data-view-compare]');
    cmp.focus();
    cmp.click();
    const f = document.activeElement as HTMLElement;
    expect(f).toBe($('.rh-opt[data-side="left"] button[data-cmp="butler"]'));
    expect(f.getAttribute('aria-disabled')).toBeNull();
  });

  it('Compare from the keyboard moves focus to the Left row; Escape returns it to Compare', () => {
    mount();
    const cmp = $('[data-view-compare]');
    cmp.focus();
    cmp.click();
    expect($('#rh-texts').hidden).toBe(false);
    expect(document.activeElement).toBe($('.rh-opt[data-side="left"] button[aria-pressed="true"]'));
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    expect($('#rh-texts').hidden).toBe(true);
    expect(document.activeElement).toBe(cmp);
    // Opened from its own button, Escape returns there.
    $('.rh-pick-btn').click();
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    expect(document.activeElement).toBe($('.rh-pick-btn'));
  });

  it('run twice on one header, it binds once: one click still opens the menu', () => {
    mount();
    new Function(pickerScript[0])();
    $('.rh-pick-btn').click();
    expect($('#rh-texts').hidden).toBe(false);
    expect($('.rh-pick-btn').getAttribute('aria-expanded')).toBe('true');
  });

  it('with editions off the label is the translation alone', () => {
    const off = { ...DATA, editionsOn: false, ref: '', eds: [{ id: '', short: 'Allen 1931' }], fits: {} };
    mount(off);
    expect(label()).toBe('Murray');
  });
});

// ── Help, at the foot of Contents ──────────────────────────────────────────
describe('Help in Contents', () => {
  it('is not hidden by the stylesheet at desktop width', () => {
    // happy-dom applies the real global.css, media queries included.
    const css = readFileSync(path.resolve(process.cwd(), '../shared/styles/global.css'), 'utf8');
    const happy = (window as unknown as { happyDOM: { setViewport: (v: { width: number; height: number }) => void } }).happyDOM;
    happy.setViewport({ width: 1440, height: 900 });
    const sheet = document.createElement('style');
    sheet.textContent = css;
    document.head.appendChild(sheet);
    try {
      document.body.innerHTML = `<div class="reader-page"><aside class="toc-sidebar">
        <div class="toc-actions toc-actions-top"><a class="toc-action" href="/search">Search</a></div>
        <div class="toc-actions toc-actions-bottom"><button type="button" class="toc-action toc-help">Help</button></div>
      </aside></div>`;
      // The sheet is live: its desktop rule hides the top band.
      expect(getComputedStyle($('.toc-actions-top')).display).toBe('none');
      expect(getComputedStyle($('.toc-actions-bottom')).display).not.toBe('none');
      expect(getComputedStyle($('.toc-help')).display).not.toBe('none');
    } finally {
      sheet.remove();
      happy.setViewport({ width: 1024, height: 768 });
    }
  });

  it('opens the Help window', async () => {
    // The drawer's handler sends open-help (ReaderShell.astro's module script).
    expect(shell).toMatch(/querySelector\('\.toc-help'\)\?\.addEventListener\('click'[\s\S]{0,240}new CustomEvent\('open-help'\)/);
    document.body.innerHTML = '';
    render(HelpButton);
    expect(document.querySelector('[role="dialog"]')).toBeNull();
    window.dispatchEvent(new CustomEvent('open-help'));
    await waitFor(() => expect(document.querySelector('[role="dialog"]')).not.toBeNull());
  });
});

// ── Atlas left of Aa (John, 2026-12-11 13:28) ──────────────────────────────
describe('Atlas', () => {
  it('opens the tools group, left of Aa, not with Contents and Scenes', () => {
    const tools = shell.slice(shell.indexOf('<div class="bar-actions">'));
    const at = (s: string) => tools.indexOf(s);
    expect(at('id="nav-chart-room"')).toBeGreaterThan(at('class="rh-rule rh-rule-tools"'));
    expect(at('class="settings-toggle"')).toBeGreaterThan(at('id="nav-chart-room"'));
    expect(at('class="command-palette-trigger"')).toBeGreaterThan(at('class="settings-toggle"'));
    const nav = shell.slice(shell.indexOf('<div class="rh-nav">'), shell.indexOf('<div class="bar-actions">'));
    expect(nav).not.toContain('nav-chart-room');
  });
});
