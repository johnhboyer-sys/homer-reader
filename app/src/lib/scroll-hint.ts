// A row that scrolls sideways says so. Each scroller gets `data-more`:
// "end" when there is more to its right, "start" when there is more to its
// left, "both", or "" when it all fits. The stylesheet fades the edge that has
// more (edition-pages.css), so a row cut by the screen edge reads as a row
// that goes on, and stops doing so when the reader reaches its end.
//
// Without script there is no attribute and no fade: the row still scrolls.

export type More = '' | 'start' | 'end' | 'both';

/** Which edges of a sideways scroller have content beyond them. */
export function scrollEdges(el: Pick<HTMLElement, 'scrollLeft' | 'scrollWidth' | 'clientWidth'>): More {
  // A pixel of slack: fractional widths leave scrollWidth one over clientWidth
  // on rows that do not scroll at all.
  const start = el.scrollLeft > 1;
  const end = el.scrollLeft + el.clientWidth < el.scrollWidth - 1;
  return start && end ? 'both' : start ? 'start' : end ? 'end' : '';
}

/** How many rows of a downward-scrolling list are not fully in view below its fold. */
export function rowsBelow(el: { scrollTop: number; clientHeight: number; children: ArrayLike<{ offsetTop: number; offsetHeight: number }> }): number {
  const bottom = el.scrollTop + el.clientHeight + 1;
  let n = 0;
  for (let i = 0; i < el.children.length; i++) {
    const c = el.children[i];
    if (c.offsetTop + c.offsetHeight > bottom) n++;
  }
  return n;
}

/**
 * Where a sideways row should rest so its active item is whole. `items` are
 * [left, right] in the row's content coordinates, in order. Rules, in order:
 * (a) the active item shows whole whenever it fits the row (one wider than the
 * row starts at the row's left edge); (b) the row rests on an item's left edge,
 * not partway through a word; (c) clear of the edge fades if room allows,
 * otherwise the fades shrink.
 * Keeps the current position when it already meets all of this.
 */
export function settleLeft(
  items: [number, number][],
  active: number,
  row: { scrollLeft: number; clientWidth: number; scrollWidth: number; fade: number },
): number {
  const { scrollLeft, clientWidth, scrollWidth, fade } = row;
  const max = Math.max(0, scrollWidth - clientWidth);
  const [al, ar] = items[active];
  if (ar - al > clientWidth) return Math.min(max, al);
  const edges = items.slice(0, active + 1).map((it) => Math.min(max, it[0]));
  const whole = (s: number) => al >= s && ar <= s + clientWidth;
  const clear = (s: number) => al >= s + (s > 0 ? fade : 0) && ar <= s + clientWidth - (s < max ? fade : 0);
  const order = edges.includes(scrollLeft) ? [scrollLeft, ...edges] : edges;
  return order.find(clear) ?? order.find(whole) ?? Math.min(max, al);
}

/** Widest edge fade, in px. */
export const FADE_MAX = 24;

/**
 * Fade widths for a scroller along one axis. `items` are [start, end] in the
 * scroller's content coordinates. A fade exists only on an edge that cuts an
 * item off, and is as wide as the part of that item still in view (at most
 * `max`). An item wholly inside the scrollport, or wholly outside it, is
 * never under a fade; a scroller with nothing hidden has none.
 */
export function fadeWidths(
  items: [number, number][],
  scroll: number,
  size: number,
  max: number = FADE_MAX,
): { start: number; end: number } {
  const lo = scroll, hi = scroll + size;
  let start = 0, end = 0;
  for (const [a, b] of items) {
    if (b <= a) continue;
    if (a < lo - 0.5 && b > lo + 0.5) start = Math.max(start, b - lo);
    if (b > hi + 0.5 && a < hi - 0.5) end = Math.max(end, hi - a);
  }
  return { start: Math.min(max, start), end: Math.min(max, end) };
}

/** Item bounds in the row's content coordinates. */
function contentBoxes(row: HTMLElement, items: ArrayLike<Element>): [number, number][] {
  const offset = row.scrollLeft - row.getBoundingClientRect().left;
  return Array.from(items, (item) => {
    const { left, right } = item.getBoundingClientRect();
    return [left + offset, right + offset];
  });
}

// What a row's fades are computed from: item bounds in content coordinates and
// the row's widths, read when layout changes (applyFades) and reused while the
// reader scrolls, which moves only the offset.
const fadeCache = new WeakMap<HTMLElement, { boxes: [number, number][]; clientWidth: number; scrollWidth: number }>();

function paintFades(row: HTMLElement): void {
  const c = fadeCache.get(row);
  if (!c) return;
  const f = fadeWidths(c.boxes, row.scrollLeft, c.clientWidth);
  row.style.setProperty('--fade-start', `${f.start}px`);
  row.style.setProperty('--fade-end', `${f.end}px`);
}

/** Set the row's fade widths (--fade-start, --fade-end) from the items its edges cut. Reads layout. */
export function applyFades(row: HTMLElement): void {
  const items = row.matches('.day-strip-scroll')
    ? row.querySelectorAll('a.day-cell[href], a.span-cell[href]')
    : row.children;
  fadeCache.set(row, { boxes: contentBoxes(row, items), clientWidth: row.clientWidth, scrollWidth: row.scrollWidth });
  paintFades(row);
}

// Scrolls we caused ourselves: the range the row moved through, and when.
const own = new WeakMap<HTMLElement, { from: number; to: number; at: number }>();

/** True when a scroll event on `row` is the echo of our own settle, not the reader. */
function isOwnScroll(row: HTMLElement): boolean {
  const o = own.get(row);
  if (!o || Date.now() - o.at > 400) return false;
  const x = row.scrollLeft;
  return x >= Math.min(o.from, o.to) - 1 && x <= Math.max(o.from, o.to) + 1;
}

/** Settle a row so `active` shows whole; see settleLeft. Tells the hint to re-read the edges. */
export function settleRow(row: HTMLElement, active: HTMLElement): void {
  const items = Array.from(row.children) as HTMLElement[];
  const box = contentBoxes(row, items);
  const idx = items.findIndex((e) => e === active || e.contains(active));
  if (idx < 0) return;
  const fade = parseFloat(getComputedStyle(row).getPropertyValue('--more-fade')) * (parseFloat(getComputedStyle(document.documentElement).fontSize) || 16) || FADE_MAX;
  const to = settleLeft(box, idx, { scrollLeft: row.scrollLeft, clientWidth: row.clientWidth, scrollWidth: row.scrollWidth, fade });
  if (Math.abs(to - row.scrollLeft) > 0.5) {
    own.set(row, { from: row.scrollLeft, to, at: Date.now() });
    row.scrollLeft = to;
  }
  applyFades(row);
  row.dispatchEvent(new Event('scroll'));
}

/**
 * Tracks whether the reader has scrolled `row` by hand: a wheel, a touch drag,
 * or any scroll we did not cause ourselves (scrollbar, keyboard). A click or
 * tap that does not scroll leaves it untouched.
 */
export function trackHandScroll(row: HTMLElement): { touched: () => boolean; clear: () => void; stop: () => void } {
  let touched = false;
  const hand = () => { touched = true; };
  // settleRow fires a scroll event even when the row did not move (so the hint
  // re-reads its edges); only a scroll that moved the row can be the reader's.
  let last = row.scrollLeft;
  const onScroll = () => {
    const x = row.scrollLeft;
    if (Math.abs(x - last) < 0.5) return;
    last = x;
    if (!isOwnScroll(row)) touched = true;
  };
  const events = ['wheel', 'touchmove'];
  events.forEach((t) => row.addEventListener(t, hand, { passive: true }));
  row.addEventListener('scroll', onScroll, { passive: true });
  return {
    touched: () => touched,
    clear: () => { touched = false; },
    stop: () => { events.forEach((t) => row.removeEventListener(t, hand)); row.removeEventListener('scroll', onScroll); },
  };
}

/**
 * Keep a row settled on its active item as the row's width changes (the window
 * narrows, fonts arrive), until the reader scrolls it by hand. `reset()` marks a
 * new selection: it forgets the manual scroll and settles again.
 */
export function keepSettled(row: HTMLElement, active: () => HTMLElement | null): { reset: () => void; stop: () => void } {
  const hand = trackHandScroll(row);
  const settle = () => { const a = active(); if (a) settleRow(row, a); };
  const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(() => { if (!hand.touched()) settle(); }) : null;
  ro?.observe(row);
  return {
    reset: () => { hand.clear(); settle(); },
    stop: () => { hand.stop(); ro?.disconnect(); },
  };
}

/** True when a list row lies inside the list's scrollport. */
export function rowInView(
  list: { scrollTop: number; clientHeight: number },
  row: { offsetTop: number; offsetHeight: number },
): boolean {
  return row.offsetTop >= list.scrollTop && row.offsetTop + row.offsetHeight <= list.scrollTop + list.clientHeight;
}

/**
 * Where a downward list should rest so a focused row is clear of the bottom
 * fade (`fade` px). Rows at the end of the list need no move: the fade is off
 * there. Returns the current position when the row is already clear.
 */
export function scrollClearOfFade(
  list: { scrollTop: number; clientHeight: number; scrollHeight: number },
  row: { offsetTop: number; offsetHeight: number },
  fade: number,
): number {
  const max = Math.max(0, list.scrollHeight - list.clientHeight);
  const bottom = row.offsetTop + row.offsetHeight;
  if (row.offsetTop < list.scrollTop) return row.offsetTop;
  if (bottom <= list.scrollTop + list.clientHeight - (list.scrollTop < max ? fade : 0)) return list.scrollTop;
  return Math.min(max, bottom - list.clientHeight + fade);
}

/** Keep `data-more` current on each scroller. Returns the teardown. */
export function initScrollHints(els: Iterable<HTMLElement>): () => void {
  const off: (() => void)[] = [];
  const list = Array.from(els);
  const setMore = (el: HTMLElement) => {
    const widths = fadeCache.get(el);
    if (!widths) return;
    const more = scrollEdges({ clientWidth: widths.clientWidth, scrollWidth: widths.scrollWidth, scrollLeft: el.scrollLeft });
    if (el.dataset.more !== more) el.dataset.more = more;
  };
  // Layout changed: read the bounds again.
  const update = (el: HTMLElement) => { applyFades(el); setMore(el); };
  const all = () => list.forEach(update);
  for (const el of list) {
    // Scroll uses the cached layout and paints both hints in the same frame.
    let frame: number | null = null;
    const onScroll = () => {
      if (frame !== null) return;
      frame = requestAnimationFrame(() => {
        frame = null;
        setMore(el);
        paintFades(el);
      });
    };
    el.addEventListener('scroll', onScroll, { passive: true });
    off.push(() => {
      el.removeEventListener('scroll', onScroll);
      if (frame !== null) cancelAnimationFrame(frame);
    });
  }
  // A row's width changes with the window, with fonts arriving, and with
  // filters that hide its items.
  if (typeof ResizeObserver === 'function') {
    const ro = new ResizeObserver(all);
    list.forEach((el) => { ro.observe(el); if (el.firstElementChild) ro.observe(el.firstElementChild); });
    off.push(() => ro.disconnect());
  }
  window.addEventListener('resize', all, { passive: true });
  off.push(() => window.removeEventListener('resize', all));
  all();
  return () => off.forEach((fn) => fn());
}

/** The site's sideways scrollers: jump rows, the timeline strips, the two charts. */
export const SCROLLERS = '.pg-jump, .day-strip-scroll, .gen-scroll, .pg-crumbs ul';
