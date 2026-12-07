// Both view, tick-aligned rows (2026-12-05). The desktop Both view used to set
// the whole book's Greek in one column beside the whole English in another;
// nothing brought the two level again at a milestone tick, so with wider type
// the English ran ahead of the Greek (some 7 lines by Il. 1.120). It now cuts
// the book into the same alignment groups the phone stacks, one row per
// English tick, Greek and English side by side in each row. The phone keeps
// its stacking; each stacked group's first Greek line shows its number. The
// phone's speech snap is gone (John, 2026-12-06): it moved the Greek start to
// a speech (Il. 1.17) but left the English at its tick (1.15), so each Greek
// group sat over the wrong English. Phone groups break at the ticks too.
import { fireEvent, render, waitFor } from '@testing-library/svelte';
import { afterEach, describe, expect, it, vi } from 'vitest';
import Reader from '../components/Reader.svelte';
import { fetchSpeeches, type BookData, type Speech } from '../lib/data';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const root = path.resolve(process.cwd(), '..');
const css = readFileSync(path.join(root, 'shared/styles/global.css'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const reader = readFileSync(path.join(root, 'shared/components/Reader.svelte'), 'utf8');

/** Every rule whose selector passes `test`, with the @-rule preludes around it. */
function rulesMatching(source: string, test: (selector: string) => boolean) {
  const found: { selector: string; body: string; at: string[]; order: number }[] = [];
  const stack: string[] = [];
  let chunk = '';
  let order = 0;
  for (let i = 0; i < source.length; i++) {
    const ch = source[i];
    if (ch === '{') {
      const prelude = chunk.trim();
      chunk = '';
      if (prelude.startsWith('@')) { stack.push(prelude); continue; }
      const end = source.indexOf('}', i);
      if (test(prelude)) found.push({ selector: prelude, body: source.slice(i + 1, end), at: [...stack], order });
      order++;
      i = end;
    } else if (ch === '}') {
      stack.pop();
      chunk = '';
    } else {
      chunk += ch;
    }
  }
  return found;
}

/** The winning value of one property on `el` from global.css at a screen width. */
function cascade(el: Element, prop: string, width: number): string | null {
  const holds = (at: string) => {
    if (at.startsWith('@supports')) return true;
    if (!at.startsWith('@media')) return false;
    return at.replace(/^@media\s*/, '').split(',').some((alt) => alt.split(/\band\b/).map((c) => c.trim()).every((c) => {
      if (c === 'screen' || c === 'all' || c === '') return true;
      if (c === 'print') return false;
      const m = c.match(/^\((min|max)-width:\s*([\d.]+)px\)$/);
      if (m) return m[1] === 'min' ? width >= Number(m[2]) : width <= Number(m[2]);
      const r = c.match(/^\(width\s*(<=|>=|<|>)\s*([\d.]+)px\)$/);
      if (r) { const n = Number(r[2]); return r[1] === '<=' ? width <= n : r[1] === '>=' ? width >= n : r[1] === '<' ? width < n : width > n; }
      return false; // height, orientation, pointer, motion: not this check's business
    }));
  };
  const splitTop = (sel: string) => {
    const out: string[] = [];
    let depth = 0;
    let cur = '';
    for (const ch of sel) {
      if (ch === '(') depth++;
      if (ch === ')') depth--;
      if (ch === ',' && depth === 0) { out.push(cur.trim()); cur = ''; } else cur += ch;
    }
    if (cur.trim()) out.push(cur.trim());
    return out;
  };
  const specificity = (sel: string): number[] => {
    const sum = [0, 0, 0];
    const s = sel.replace(/:(not|is|has)\(((?:[^()]|\([^()]*\))*)\)/g, (_, _k, arg) => {
      const best = splitTop(arg).map(specificity).sort((a, b) => b[0] - a[0] || b[1] - a[1] || b[2] - a[2])[0];
      best.forEach((n, i) => { sum[i] += n; });
      return '';
    }).replace(/:where\((?:[^()]|\([^()]*\))*\)/g, '');
    sum[0] += (s.match(/#[\w-]+/g) ?? []).length;
    sum[1] += (s.match(/\.[\w-]+|\[[^\]]*\]|:(?!:)[\w-]+/g) ?? []).length;
    sum[2] += (s.match(/(^|[\s>+~])[a-z][\w-]*/gi) ?? []).length + (s.match(/::[\w-]+/g) ?? []).length;
    return sum;
  };
  const side = prop.replace(/^padding-/, '');
  const sides = ['top', 'right', 'bottom', 'left'];
  let best: { spec: number[]; order: number; value: string } | null = null;
  for (const r of rulesMatching(css, () => true)) {
    if (!r.at.every(holds)) continue;
    let value: string | null = null;
    for (const d of r.body.split(';')) {
      const [k, ...v] = d.split(':');
      const key = k?.trim();
      const val = v.join(':').trim();
      if (key === prop) value = val;
      else if (key === 'padding' && prop.startsWith('padding-')) {
        const p = val.split(/\s+/);
        const map = [[0, 0, 0, 0], [0, 1, 0, 1], [0, 1, 2, 1], [0, 1, 2, 3]][p.length - 1];
        if (map) value = p[map[sides.indexOf(side)]];
      }
    }
    if (value === null) continue;
    for (const raw of splitTop(r.selector)) {
      if (/::/.test(raw)) continue;
      let hit = false;
      try { hit = el.matches(raw); } catch { continue; }
      if (!hit) continue;
      const spec = specificity(raw);
      if (!best || (spec[0] - best.spec[0] || spec[1] - best.spec[1] || spec[2] - best.spec[2] || r.order - best.order) >= 0) {
        best = { spec, order: r.order, value };
      }
    }
  }
  return best?.value ?? null;
}

const { book, TICKS } = vi.hoisted(() => {
  const TICKS = [1, 5, 10, 15, 20, 25, 30];
  const lines = Array.from({ length: 32 }, (_, i) => i + 1);
  let text = '';
  const bekker: { n: number; offset: number; real: boolean }[] = [];
  for (const n of TICKS) {
    bekker.push({ n, offset: text.length, real: true });
    text += `Chunk${n} runs on here. `;
  }
  const book = {
    book: 1,
    segments: [{
      id: 'seg1',
      column: '1',
      greek: lines.map((n) => ({ n, text: `g${n}`, tokens: [{ t: `g${n}`, o: 0, k: `g${n}` }] })),
      english: { text, notes: [], markers: [], bekker },
    }],
  };
  return { book, TICKS };
});

vi.mock('../lib/data', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../lib/data')>();
  return {
    ...actual,
    loadRowTable: vi.fn(async () => { throw new Error('no table'); }),
    fetchBook: vi.fn(async () => book),
    fetchSpeeches: vi.fn(async () => []),
    fetchPlaces: vi.fn(async () => ({ places: [] })),
    fetchJourneys: vi.fn(async () => ({ journeys: [] })),
    fetchCoastline: vi.fn(async () => null),
    fetchPlate: vi.fn(async () => null),
  };
});

const speech = (id: string, a: number, b: number): Speech => ({
  id, book: 1, lines: [a, b], speaker: ['achilles'], addressee: ['agamemnon'],
  level: 0, cluster: 1, part: 1, type: 'speech',
});

const setWidth = (phone: boolean) => {
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: phone && query.includes('max-width: 680px'), media: query, onchange: null,
    addListener: vi.fn(), removeListener: vi.fn(),
    addEventListener: vi.fn(), removeEventListener: vi.fn(), dispatchEvent: vi.fn(),
  })) as unknown as typeof window.matchMedia;
};
const original = window.matchMedia;
afterEach(() => { window.matchMedia = original; });

const firstLineIds = (c: HTMLElement) =>
  Array.from(c.querySelectorAll('.align-group')).map((g) => g.querySelector('.greek-col .greek-line')?.id);

describe('Both view, desktop: one side-by-side row per English tick', () => {
  it('cuts the book into one .align-group per tick, Greek and English for each tick in the same row', async () => {
    setWidth(false);
    window.history.replaceState(null, '', '/iliad/book/1?view=both&trans=murray');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: book as unknown as BookData } });
    await waitFor(() => expect(container.querySelector('.seg-row.aligned-groups')).not.toBeNull());
    const row = container.querySelector('.seg-row.aligned-groups')!;
    expect(row.classList.contains('stacked-both')).toBe(false);
    const groups = Array.from(row.querySelectorAll(':scope > .align-group'));
    expect(groups).toHaveLength(TICKS.length);
    groups.forEach((g, i) => {
      const n = TICKS[i];
      const greek = Array.from(g.querySelectorAll('.greek-col .greek-line')).map((l) => l.id);
      const end = TICKS[i + 1] ?? 33;
      expect(greek).toEqual(Array.from({ length: end - n }, (_, k) => `L1-${n + k}`));
      const eng = g.querySelector('.english-col')!;
      expect(eng.getAttribute('data-trans')).toBe('murray');
      expect(eng.textContent).toContain(`Chunk${n} runs on here.`);
      for (const other of TICKS.filter((t) => t !== n)) expect(eng.textContent).not.toContain(`Chunk${other} `);
    });
    // No Greek or English left outside the rows.
    expect(container.querySelectorAll('.greek-line')).toHaveLength(32);
  });

  it('desktop never snaps a tick to a speech start', async () => {
    setWidth(false);
    vi.mocked(fetchSpeeches).mockResolvedValue([speech('s1', 17, 19), speech('s2', 26, 28)]);
    window.history.replaceState(null, '', '/iliad/book/1?view=both&trans=murray');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: book as unknown as BookData } });
    await waitFor(() => expect(container.querySelector('.seg-row.aligned-groups')).not.toBeNull());
    expect(firstLineIds(container)).toEqual(TICKS.map((n) => `L1-${n}`));
    vi.mocked(fetchSpeeches).mockResolvedValue([]);
  });

  it('keeps every Greek word a focusable token button, and arrow keys still cross from one row to the next', async () => {
    setWidth(false);
    window.history.replaceState(null, '', '/iliad/book/1?view=both&trans=murray');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: book as unknown as BookData } });
    await waitFor(() => expect(container.querySelector('.seg-row.aligned-groups')).not.toBeNull());
    const toks = Array.from(container.querySelectorAll<HTMLElement>('.tok'));
    expect(toks).toHaveLength(32);
    for (const t of toks) {
      expect(t.tagName).toBe('SPAN');
      expect(t.getAttribute('role')).toBe('button');
      expect(t.hasAttribute('tabindex')).toBe(true);
    }
    await waitFor(() => expect(toks.filter((t) => t.getAttribute('tabindex') === '0')).toHaveLength(1));
    // g4 is the last word of the first row, g5 the first of the second.
    const g4 = toks[3];
    toks.forEach((t) => t.setAttribute('tabindex', '-1'));
    g4.setAttribute('tabindex', '0');
    g4.focus();
    await fireEvent.keyDown(g4, { key: 'ArrowRight' });
    expect(document.activeElement).toBe(toks[4]);
    expect(toks[4].closest('.greek-line')?.id).toBe('L1-5');
  });
});

describe('Both view, phone: stacked groups number their first line', () => {
  it('with speech starts at 17 and 26, each Greek group still starts on its English tick', async () => {
    setWidth(true);
    vi.mocked(fetchSpeeches).mockResolvedValue([speech('s1', 17, 19), speech('s2', 26, 28)]);
    window.history.replaceState(null, '', '/iliad/book/1?view=both&trans=murray');
    const { container } = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: book as unknown as BookData } });
    await waitFor(() => expect(container.querySelector('.seg-row.stacked-both')).not.toBeNull());
    // Give a speeches fetch, if any, time to land and regroup, so the checks
    // below see the settled grouping and not the first paint.
    await new Promise((r) => setTimeout(r, 50));
    expect(firstLineIds(container)).toEqual(TICKS.map((n) => `L1-${n}`));
    const pairs = Array.from(container.querySelectorAll('.align-group')).map((g) => [
      g.querySelector('.greek-col .greek-line .line-num')?.textContent,
      g.querySelector('.english-col .bk-num')?.textContent,
    ]);
    expect(pairs).toEqual(TICKS.map((n) => [String(n), String(n)]));
    // Lines inside a group keep the every-fifth rule: 17 and 26 stay unnumbered.
    expect(container.querySelector('#L1-17 .line-num')?.textContent).toBe('');
    expect(container.querySelector('#L1-26 .line-num')?.textContent).toBe('');
    vi.mocked(fetchSpeeches).mockResolvedValue([]);
  });
});

// GPT-6.2-Sol review of the change above, 2026-12-05.
describe('Both view rows: review fixes', () => {
  const render1 = async () => {
    setWidth(false);
    window.history.replaceState(null, '', '/iliad/book/1?view=both&trans=murray');
    const r = render(Reader, { props: { work: 'iliad', bookNum: 1, bookData: book as unknown as BookData } });
    await waitFor(() => expect(r.container.querySelector('.seg-row.aligned-groups')).not.toBeNull());
    return r.container;
  };
  const copy = (target: Element) => {
    const data: Record<string, string> = {};
    const ev = new Event('copy', { bubbles: true, cancelable: true });
    Object.defineProperty(ev, 'clipboardData', { value: { setData: (t: string, v: string) => { data[t] = v; } } });
    target.dispatchEvent(ev);
    return { text: data['text/plain'], prevented: ev.defaultPrevented };
  };
  const select = (a: Node, ao: number, b: Node, bo: number) => {
    const range = document.createRange();
    range.setStart(a, ao);
    range.setEnd(b, bo);
    const sel = window.getSelection()!;
    sel.removeAllRanges();
    sel.addRange(range);
    return sel;
  };
  const textIn = (el: Element, needle: string) => {
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) if (n.textContent!.includes(needle)) return n;
    throw new Error(`no text "${needle}"`);
  };

  it('copying Greek line 4 into line 5 gives the Greek alone, with its citation, and keeps the selection', async () => {
    const c = await render1();
    const g4 = c.querySelector('#L1-4 .tok')!.firstChild!;
    const g5 = c.querySelector('#L1-5 .tok')!.firstChild!;
    const sel = select(g4, 0, g5, 2);
    // The raw selection runs through the first row's English.
    expect(sel.toString()).toContain('Chunk1');
    const { text, prevented } = copy(c.querySelector('#L1-5')!);
    expect(prevented).toBe(true);
    // jsdom keeps the unselectable line number (5); a browser drops it.
    expect(text).toMatch(/^g4\n(5\s*)?g5\n\(Il\. 1\.4–1\.5\)$/);
    expect(text).not.toContain('Chunk');
    expect(sel.getRangeAt(0).startContainer).toBe(g4);
    expect(sel.getRangeAt(0).endContainer).toBe(g5);
  });

  it('copying from one row’s English into the next gives the English alone', async () => {
    const c = await render1();
    const eng = Array.from(c.querySelectorAll('.english-col'));
    select(textIn(eng[0], 'Chunk1'), 0, textIn(eng[1], 'Chunk5'), 'Chunk5 runs'.length);
    const { text } = copy(eng[1]);
    // (jsdom keeps the unselectable tick numeral, 5.)
    expect(text).toMatch(/^Chunk1 runs on here\.\s+(5)?Chunk5 runs$/);
    expect(text).not.toMatch(/g\d/);
  });

  it('a verse translation: a line break that ends one row’s English is kept in the copy, not turned into a space (N4)', async () => {
    const eng = book.segments[0].english as { text: string; bekker: { n: number; offset: number; real: boolean }[] };
    const saved = { text: eng.text, bekker: eng.bekker };
    // Pope's Il. 1.7-8: a stanza ends the first row's English ("died.\n\n").
    const chunks = TICKS.map((n) => n === 1
      ? 'And for the king’s offence\nthe people died.\n\n'
      : n === 5 ? 'For Chryses sought\nwith costly gifts to gain\n' : `Chunk${n} runs on here.\n`);
    eng.bekker = [];
    eng.text = '';
    TICKS.forEach((n, i) => { eng.bekker.push({ n, offset: eng.text.length, real: true }); eng.text += chunks[i]; });
    try {
      const c = await render1();
      const cols = Array.from(c.querySelectorAll('.english-col'));
      select(textIn(cols[0], 'the people died.'), 0, textIn(cols[1], 'For Chryses sought'), 'For Chryses sought'.length);
      const { text } = copy(cols[1]);
      // (jsdom keeps the unselectable tick numeral, 5.)
      expect(text).toMatch(/^the people died\.\n\n(5)?For Chryses sought$/);
      // A chunk that ends on one line break: one newline.
      select(textIn(cols[1], 'with costly'), 0, textIn(cols[2], 'Chunk10'), 'Chunk10'.length);
      expect(copy(cols[2]).text).toMatch(/^with costly gifts to gain\n(10)?Chunk10$/);
    } finally {
      eng.text = saved.text;
      eng.bekker = saved.bekker;
    }
  });

  it('a selection of several ranges (Firefox, Ctrl-drag) is left to the browser: nothing rewritten, the selection untouched (N5)', async () => {
    const c = await render1();
    const g4 = c.querySelector('#L1-4 .tok')!.firstChild!;
    const g5 = c.querySelector('#L1-5 .tok')!.firstChild!;
    const sel = select(g4, 0, g5, 2);
    const raw = sel.toString();
    // jsdom holds one range at most; stand in for Firefox's second.
    Object.defineProperty(sel, 'rangeCount', { configurable: true, get: () => 2 });
    const remove = vi.spyOn(sel, 'removeAllRanges');
    const add = vi.spyOn(sel, 'addRange');
    try {
      const { text } = copy(c.querySelector('#L1-5')!);
      expect(remove).not.toHaveBeenCalled();
      expect(add).not.toHaveBeenCalled();
      // The handler steps aside: the browser copies all its ranges itself, with
      // no citation, which could name only the first range (Sol, confirmation
      // of db0f11d3d). Nothing is written to the clipboard here.
      expect(text).toBeUndefined();
      expect(raw).toContain('Chunk1');
    } finally {
      remove.mockRestore();
      add.mockRestore();
      delete (sel as unknown as Record<string, unknown>).rangeCount;
    }
  });

  it('a row whose tick opens a paragraph starts its English level with the Greek, indent kept', async () => {
    const eng = book.segments[0].english as { markers: { kind: string; offset: number }[]; bekker: { n: number; offset: number }[] };
    eng.markers = [{ kind: 'paragraph', offset: eng.bekker.find((b) => b.n === 10)!.offset }];
    try {
      const c = await render1();
      const group = c.querySelector('#L1-10')!.closest('.align-group')!;
      const br = group.querySelector('.ross-prose')!.firstElementChild!;
      expect(br.classList.contains('para-br')).toBe(true);
      const hide = rulesMatching(css, (s) => /\.para-br:first-child$/.test(s)).filter((r) => /display:\s*none/.test(r.body));
      expect(hide).toHaveLength(1);
      expect(br.matches(hide[0].selector)).toBe(true);
      // The indent rule still sees the hidden <br> before the opening words.
      expect(br.nextElementSibling!.matches('.para-br + .bk-seg')).toBe(true);
      expect(css).toMatch(/\.para-br \+ \.bk-seg::before\s*\{[^}]*width:\s*1\.4em/);
      // A pending single view joins the chunks into one prose: the break stays.
      // (jsdom caches a selector's match per string, attribute changes or
      // not; the trailing space makes it a new string.)
      document.documentElement.setAttribute('data-rposture', 'reading');
      expect(br.matches(`${hide[0].selector} `)).toBe(false);
    } finally {
      document.documentElement.removeAttribute('data-rposture');
      eng.markers = [];
    }
  });
});

describe('Both view rows: the stylesheet', () => {
  const phone = Number(reader.match(/phoneWidth\s*=[^;]*matchMedia\('\(max-width:\s*(\d+)px\)'\)/)?.[1]);
  const rows = rulesMatching(css, (s) => s === '.reader-body.view-both .aligned-groups .align-group');

  it('sets the rows side by side above the phone width with no gap at fractional widths', () => {
    const sub = rows.filter((r) => /grid-template-columns:\s*subgrid/.test(r.body));
    expect(sub).toHaveLength(1);
    expect(sub[0].at).toEqual([`@media not all and (max-width: ${phone}px)`]);
    expect(css).not.toMatch(/min-width:\s*681px\)\s*\{\s*\.reader-body\.view-both \.aligned-groups/);
  });

  it('falls back to the row’s own two columns and gutter where subgrid is missing', () => {
    const fb = rows.filter((r) => r.at.includes('@supports not (grid-template-columns: subgrid)'));
    expect(fb).toHaveLength(1);
    expect(fb[0].at).toContain(`@media not all and (max-width: ${phone}px)`);
    expect(fb[0].body).toMatch(/grid-template-columns:\s*inherit/);
    expect(fb[0].body).toMatch(/column-gap:\s*inherit/);
    // display:grid and grid-column come from the subgrid rule, which applies regardless.
    const sub = rows.find((r) => /subgrid/.test(r.body))!;
    expect(sub.body).toMatch(/display:\s*grid/);
    expect(sub.body).toMatch(/grid-column:\s*1 \/ -1/);
  });

  it('Reader mode pending over the rows: the English paints at Reader mode’s size and leading, not the Both strut (N6)', () => {
    document.documentElement.setAttribute('data-rposture', 'reading');
    document.body.innerHTML = '<div class="reader-page"><div class="reader-body view-both verse-line">'
      + '<div class="seg-row aligned-groups"><div class="align-group"><div class="greek-col"></div><div class="english-col" id="grouped"></div></div></div>'
      + '<div class="seg-row"><div class="greek-col"></div><div class="english-col" id="plain"></div></div></div></div>';
    try {
      const grouped = document.getElementById('grouped')!;
      const plain = document.getElementById('plain')!;
      for (const w of [390, 700, 1200]) {
        expect(cascade(grouped, 'line-height', w), `line-height @${w}`).toBe('var(--lh-english)');
        expect(cascade(grouped, 'font-size', w), `font-size @${w}`).toBe('var(--fs-english)');
        expect(cascade(grouped, 'line-height', w)).toBe(cascade(plain, 'line-height', w));
      }
      // The rule sets type only: the grouped column stays display: contents.
      expect(cascade(grouped, 'display', 700)).toBe('contents');
    } finally {
      document.documentElement.removeAttribute('data-rposture');
      document.body.innerHTML = '';
    }
  });

  it('saved English-only + Reader mode at 390px: the row paints with no English-only gutter', () => {
    document.documentElement.setAttribute('data-rview', 'english');
    document.documentElement.setAttribute('data-rposture', 'reading');
    document.body.innerHTML = '<div class="reader-page"><div class="reader-body view-both verse-line"><div class="seg-row aligned-groups"></div></div></div>';
    try {
      const row = document.querySelector('.seg-row')!;
      expect(cascade(row, 'padding-left', 390)).toMatch(/^0(rem|px)?$/);
    } finally {
      document.documentElement.removeAttribute('data-rview');
      document.documentElement.removeAttribute('data-rposture');
      document.body.innerHTML = '';
    }
  });
});
