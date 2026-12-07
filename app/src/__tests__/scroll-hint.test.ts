// Round-2 review finding M4: rows that scroll sideways on a phone were cut at
// the screen edge with nothing to say they scroll. lib/scroll-hint.ts marks
// the edges that have more beyond them; the stylesheet fades those edges.
import { describe, it, expect, afterEach } from 'vitest';
import { initScrollHints, scrollEdges, SCROLLERS } from '../lib/scroll-hint';

function scroller(scrollWidth: number, clientWidth: number, scrollLeft = 0) {
  const el = document.createElement('div');
  el.className = 'pg-jump';
  let left = scrollLeft;
  Object.defineProperty(el, 'scrollWidth', { get: () => scrollWidth, configurable: true });
  Object.defineProperty(el, 'clientWidth', { get: () => clientWidth, configurable: true });
  Object.defineProperty(el, 'scrollLeft', { get: () => left, set: (v: number) => { left = v; }, configurable: true });
  document.body.appendChild(el);
  return el;
}

describe('sideways-scroll hints', () => {
  let teardown: (() => void) | undefined;
  afterEach(() => { teardown?.(); teardown = undefined; document.body.innerHTML = ''; });

  it('reports the edges that have more beyond them', () => {
    expect(scrollEdges({ scrollLeft: 0, scrollWidth: 900, clientWidth: 358 })).toBe('end');
    expect(scrollEdges({ scrollLeft: 200, scrollWidth: 900, clientWidth: 358 })).toBe('both');
    expect(scrollEdges({ scrollLeft: 542, scrollWidth: 900, clientWidth: 358 })).toBe('start');
    expect(scrollEdges({ scrollLeft: 0, scrollWidth: 358, clientWidth: 358 })).toBe('');
  });

  it('does not call a row scrollable over a rounding pixel', () => {
    expect(scrollEdges({ scrollLeft: 0, scrollWidth: 359, clientWidth: 358 })).toBe('');
    expect(scrollEdges({ scrollLeft: 0.5, scrollWidth: 900, clientWidth: 358 })).toBe('end');
  });

  it('marks a cut row on load and follows it as the reader scrolls', async () => {
    const row = scroller(900, 358);
    const fits = scroller(300, 358);
    teardown = initScrollHints(document.querySelectorAll<HTMLElement>(SCROLLERS));
    expect(row.dataset.more).toBe('end');
    expect(fits.dataset.more).toBe('');
    row.scrollLeft = 300;
    row.dispatchEvent(new Event('scroll'));
    await new Promise(requestAnimationFrame);
    expect(row.dataset.more).toBe('both');
    row.scrollLeft = 542;
    row.dispatchEvent(new Event('scroll'));
    await new Promise(requestAnimationFrame);
    expect(row.dataset.more).toBe('start');
  });

  it('re-reads every row when the window changes size', () => {
    let width = 358;
    const row = scroller(900, 358);
    Object.defineProperty(row, 'clientWidth', { get: () => width, configurable: true });
    teardown = initScrollHints([row]);
    expect(row.dataset.more).toBe('end');
    width = 1200;
    window.dispatchEvent(new Event('resize'));
    expect(row.dataset.more).toBe('');
  });

  it('stops listening after teardown', async () => {
    const row = scroller(900, 358);
    initScrollHints([row])();
    row.scrollLeft = 542;
    row.dispatchEvent(new Event('scroll'));
    await new Promise(requestAnimationFrame);
    expect(row.dataset.more).toBe('end');
  });
});

// A list that scrolls down (the Ships contingent list beside the map) says how
// many rows are still below the fold.
import { rowsBelow } from '../lib/scroll-hint';

describe('rows below the fold', () => {
  const rows = (n: number, h = 30) => Array.from({ length: n }, (_, i) => ({ offsetTop: i * h, offsetHeight: h }));

  it('counts rows not fully in view', () => {
    expect(rowsBelow({ scrollTop: 0, clientHeight: 420, children: rows(29) })).toBe(15);
    expect(rowsBelow({ scrollTop: 0, clientHeight: 450, children: rows(29) })).toBe(14);
  });

  it('is zero when the list fits or the reader reaches the end', () => {
    expect(rowsBelow({ scrollTop: 0, clientHeight: 900, children: rows(29) })).toBe(0);
    expect(rowsBelow({ scrollTop: 450, clientHeight: 420, children: rows(29) })).toBe(0);
  });
});

// The active tab or sub-nav item opens fully visible, and the row rests on an
// item's edge, never partway through a word.
import { settleLeft, keepSettled, scrollClearOfFade, fadeWidths, rowInView, settleRow, applyFades } from '../lib/scroll-hint';
import { vi } from 'vitest';

describe('settling a sideways row on load', () => {
  // Crumb row at 390px: 226 wide, content 518. Items are [left, right] in content coordinates.
  const items = [[0, 87], [89, 162], [164, 251], [253, 319], [321, 385], [387, 512]] as [number, number][];
  const FADE = 40;

  it('leaves a row alone when the active item already sits clear of both fades', () => {
    expect(settleLeft(items, 1, { scrollLeft: 0, clientWidth: 226, scrollWidth: 518, fade: FADE })).toBe(0);
  });

  it('rests on the left edge of the earliest item that keeps the active one whole', () => {
    // Active is "Repetitions" (index 2, right edge 251): Formulas (left 89) fits, Vocabulary does not.
    expect(settleLeft(items, 2, { scrollLeft: 0, clientWidth: 226, scrollWidth: 518, fade: FADE })).toBe(89);
  });

  it('does not rest mid-word when the row was already scrolled to one', () => {
    expect(settleLeft(items, 2, { scrollLeft: 151, clientWidth: 226, scrollWidth: 518, fade: FADE })).toBe(89);
  });

  it('keeps the active item out of the end fade, and stops at the last edge for the last item', () => {
    expect(settleLeft(items, 5, { scrollLeft: 0, clientWidth: 226, scrollWidth: 518, fade: FADE })).toBe(292);
  });
});

describe('settling when the row is short', () => {
  const items = [[0, 87], [89, 162], [164, 251], [253, 319], [321, 385], [387, 512]] as [number, number][];
  const row = (clientWidth: number, scrollLeft = 0) => ({ scrollLeft, clientWidth, scrollWidth: 518, fade: 40 });

  it('shows the active item whole in a 120px row, letting the fades shrink', () => {
    const s = settleLeft(items, 2, row(120));
    expect(s).toBe(164);
    expect(items[2][0]).toBeGreaterThanOrEqual(s);
    expect(items[2][1]).toBeLessThanOrEqual(s + 120);
  });

  it('starts an item wider than the row at the row\'s left edge', () => {
    expect(settleLeft([[0, 50], [60, 400]], 1, { scrollLeft: 0, clientWidth: 200, scrollWidth: 500, fade: 40 })).toBe(60);
  });

  it('keeps a position that already rests on an item edge and clears the fades', () => {
    expect(settleLeft(items, 2, row(226, 89))).toBe(89);
  });
});

describe('keeping a row settled as it resizes', () => {
  let callback: () => void = () => {};
  const OriginalRO = globalThis.ResizeObserver;
  afterEach(() => { globalThis.ResizeObserver = OriginalRO; document.body.innerHTML = ''; });

  function setup() {
    globalThis.ResizeObserver = class { constructor(cb: () => void) { callback = cb; } observe() {} disconnect() {} } as any;
    const row = document.createElement('div');
    let width = 1000, left = 0;
    Object.defineProperty(row, 'clientWidth', { get: () => width, configurable: true });
    Object.defineProperty(row, 'scrollWidth', { get: () => 518, configurable: true });
    Object.defineProperty(row, 'scrollLeft', { get: () => left, set: (v: number) => { left = v; }, configurable: true });
    row.getBoundingClientRect = () => ({ left: 0, right: 0 } as DOMRect);
    const spans = [[0, 87], [89, 162], [164, 251], [253, 319], [321, 385], [387, 512]].map(([l, r]) => {
      const e = document.createElement('span');
      e.getBoundingClientRect = () => ({ left: l - left, right: r - left } as DOMRect);
      row.appendChild(e);
      return e;
    });
    document.body.appendChild(row);
    return { row, spans, resize: (w: number) => { width = w; callback(); }, left: () => left, setLeft: (v: number) => { left = v; } };
  }

  it('settles on the active item when the row narrows', () => {
    const t = setup();
    const k = keepSettled(t.row, () => t.spans[5]);
    t.resize(150);
    expect(t.left()).toBeGreaterThan(0);
    expect(t.left() + 150).toBeGreaterThanOrEqual(512);
    k.stop();
  });

  it('leaves a row the reader scrolled alone until the next selection', () => {
    const t = setup();
    const k = keepSettled(t.row, () => t.spans[5]);
    t.setLeft(30);
    t.row.dispatchEvent(new Event('scroll'));
    t.resize(150);
    expect(t.left()).toBe(30);
    k.reset();
    expect(t.left()).toBeGreaterThan(30);
    k.stop();
  });

  it('a click on the selected tab, with no scroll, keeps settling on resize', () => {
    const t = setup();
    const k = keepSettled(t.row, () => t.spans[5]);
    t.row.dispatchEvent(new Event('pointerdown'));
    t.row.dispatchEvent(new Event('touchstart'));
    t.row.dispatchEvent(new Event('click'));
    t.resize(150);
    expect(t.left()).toBeGreaterThan(0);
    k.stop();
  });

  it('a settle that does not move the row does not count as the reader scrolling', () => {
    // Journeys picked on a wide screen: the first settle has nothing to move,
    // but still fires a scroll event so the hint re-reads its edges.
    const t = setup();
    const k = keepSettled(t.row, () => t.spans[5]);
    settleRow(t.row, t.spans[5]);
    expect(t.left()).toBe(0);
    t.resize(150);
    expect(t.left() + 150).toBeGreaterThanOrEqual(512);
    k.stop();
  });

  it('the scroll events our own settle causes do not count as the reader scrolling', () => {
    const t = setup();
    const k = keepSettled(t.row, () => t.spans[5]);
    t.resize(150);
    const first = t.left();
    expect(first).toBeGreaterThan(0);
    t.row.dispatchEvent(new Event('scroll')); // the browser's own event after our scrollLeft write
    t.resize(130);
    expect(t.left() + 130).toBeGreaterThanOrEqual(512);
    k.stop();
  });
});

describe('a focused list row stays out of the bottom fade', () => {
  const list = (scrollTop: number) => ({ scrollTop, clientHeight: 260, scrollHeight: 870 });
  const row = (i: number) => ({ offsetTop: i * 30, offsetHeight: 30 });

  it('scrolls the 14th row up from the fade band', () => {
    // Row 14 (index 13) ends at 420; a 260px list at scrollTop 160 shows to 420: it sits in the band.
    const to = scrollClearOfFade(list(160), row(13), 40);
    expect(to).toBeGreaterThan(160);
    expect(row(13).offsetTop + 30).toBeLessThanOrEqual(to + 260 - 40);
  });

  it('does not move for a row already clear, or above the top', () => {
    expect(scrollClearOfFade(list(0), row(3), 40)).toBe(0);
    expect(scrollClearOfFade(list(300), row(5), 40)).toBe(150);
  });

  it('does not move for rows at the end, where the fade is off', () => {
    expect(scrollClearOfFade(list(610), row(28), 40)).toBe(610);
  });
});

describe('fades give way to the active item', () => {
  // Replaces the old 40px "room beside the active item" test: fades now come
  // from the items the edges cut, at most 24px, so a whole item is never dimmed.
  const L: [number, number][] = [[0, 87], [89, 162], [164, 251], [253, 319]];
  it('fadeWidths: a fully visible edge item gets no fade', () => {
    expect(fadeWidths(L, 0, 226)).toEqual({ start: 0, end: 24 }); // 164-251 cut at 226: visible 62, capped 24
    expect(fadeWidths(L, 89, 226)).toEqual({ start: 0, end: 24 });
    expect(fadeWidths([[0, 87], [89, 162]], 0, 226)).toEqual({ start: 0, end: 0 });
  });
  it('fadeWidths: no overflow, no fade', () => {
    expect(fadeWidths([[0, 100], [102, 200]], 0, 300)).toEqual({ start: 0, end: 0 });
  });
  it('fadeWidths: a partly hidden item fades by its visible width, at most 24', () => {
    expect(fadeWidths(L, 80, 226)).toEqual({ start: 7, end: 24 }); // item 0 shows 80..87
    expect(fadeWidths(L, 0, 170)).toEqual({ start: 0, end: 6 }); // item 2 shows 164..170
    expect(fadeWidths(L, 20, 226)).toEqual({ start: 24, end: 24 });
  });

  it('leaves the Timeline edge unfaded in the gap after a whole day link', () => {
    const row = scroller(170, 88);
    row.className = 'day-strip-scroll';
    row.innerHTML = `
      <div class="day-strip">
        <div class="day-col"><div class="book-marker">Bk 1</div><a class="day-cell" href="#day">Day 1</a></div>
        <div class="day-col"><a class="span-cell" href="#span">3 days</a></div>
      </div>`;
    row.getBoundingClientRect = () => new DOMRect(0, 0, 88, 40);
    const measure = (selector: string, left: number, width: number) => {
      row.querySelector(selector)!.getBoundingClientRect = () => new DOMRect(left - row.scrollLeft, 0, width, 40);
    };
    measure('.day-strip', 0, 170);
    measure('.book-marker', 0, 170);
    measure('.day-cell', 0, 87);
    measure('.span-cell', 90, 80);

    applyFades(row);
    expect(row.style.getPropertyValue('--fade-end')).toBe('0px');
    row.scrollLeft = 10;
    applyFades(row);
    expect(row.style.getPropertyValue('--fade-end')).toBe('8px');
    row.remove();
  });

  it('settleRow sets --fade-start / --fade-end so the active item is never under a fade', () => {
    const row = document.createElement('ul');
    Object.defineProperty(row, 'clientWidth', { get: () => 226, configurable: true });
    Object.defineProperty(row, 'scrollWidth', { get: () => 518, configurable: true });
    let left = 0;
    Object.defineProperty(row, 'scrollLeft', { get: () => left, set: (v: number) => { left = v; }, configurable: true });
    row.getBoundingClientRect = () => ({ left: 0, right: 226 } as DOMRect);
    const spans = [[0, 87], [89, 162], [164, 251], [253, 319], [321, 385], [387, 512]].map(([l, r]) => {
      const e = document.createElement('li');
      e.getBoundingClientRect = () => ({ left: l - left, right: r - left } as DOMRect);
      row.appendChild(e);
      return e;
    });
    document.body.appendChild(row);
    settleRow(row, spans[2]); // item 164-251, row settles at 89: item sits 75..162 of 226
    const start = parseFloat(row.style.getPropertyValue('--fade-start'));
    const end = parseFloat(row.style.getPropertyValue('--fade-end'));
    // Rests on item 1's left edge: nothing is cut at the start; item 3 is cut at the end.
    expect(start).toBe(0);
    expect(end).toBe(24);
    // Back at the start, the first item is whole: no start fade.
    left = 0;
    applyFades(row);
    expect(row.style.getPropertyValue('--fade-start')).toBe('0px');
    row.remove();
  });
});

describe('a focused row that the reader scrolled away', () => {
  const list = (scrollTop: number) => ({ scrollTop, clientHeight: 260 });
  it('rowInView: true only while the row is inside the scrollport', () => {
    expect(rowInView(list(0), { offsetTop: 60, offsetHeight: 30 })).toBe(true);
    expect(rowInView(list(300), { offsetTop: 60, offsetHeight: 30 })).toBe(false);
    expect(rowInView(list(0), { offsetTop: 400, offsetHeight: 30 })).toBe(false);
  });
});
