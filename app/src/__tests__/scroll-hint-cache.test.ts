// Codex review, 2026-12-06: the scroll fades read every item's bounds on every
// scroll event. Bounds are now read when layout changes and cached; a scroll
// only moves the offset, and at most one fade update runs per frame.
import { describe, it, expect, afterEach, vi } from 'vitest';
import { initScrollHints } from '../lib/scroll-hint';

describe('scroll fades use cached bounds', () => {
  let teardown: (() => void) | undefined;
  afterEach(() => { teardown?.(); teardown = undefined; document.body.innerHTML = ''; vi.restoreAllMocks(); });

  it('a scroll burst reads no layout and updates edges and fades together in one frame', () => {
    const frames: FrameRequestCallback[] = [];
    vi.spyOn(window, 'requestAnimationFrame').mockImplementation((cb) => { frames.push(cb); return frames.length; });

    const row = document.createElement('div');
    row.className = 'pg-jump';
    let left = 0;
    let reads = 0;
    Object.defineProperty(row, 'scrollWidth', { get: () => { reads++; return 400; }, configurable: true });
    Object.defineProperty(row, 'clientWidth', { get: () => { reads++; return 100; }, configurable: true });
    Object.defineProperty(row, 'scrollLeft', { get: () => left, set: (v: number) => { left = v; }, configurable: true });
    const rect = (l: number, r: number) => () => { reads++; return { left: l, right: r } as DOMRect; };
    row.getBoundingClientRect = rect(0, 100);
    for (let i = 0; i < 4; i++) {
      const a = document.createElement('a');
      a.getBoundingClientRect = rect(i * 100 + 5, i * 100 + 95);
      row.appendChild(a);
    }
    document.body.appendChild(row);
    teardown = initScrollHints([row]);
    frames.splice(0).forEach((f) => f(0));
    reads = 0;
    const set = vi.spyOn(row.style, 'setProperty');

    for (const x of [10, 20, 30, 40, 50]) { left = x; row.dispatchEvent(new Event('scroll')); }
    expect(frames).toHaveLength(1);
    expect(set).not.toHaveBeenCalled();
    expect(row.dataset.more).toBe('end');
    frames.splice(0).forEach((f) => f(0));
    expect(reads).toBe(0);
    expect(set).toHaveBeenCalledTimes(2);
    expect(row.dataset.more).toBe('both');
    // At 50: item 0 (5-95) cut at the left edge, 45px of it in view; item 1 (105-195) cut at the right edge, 45px in view.
    expect(row.style.getPropertyValue('--fade-start')).toBe('24px');
    expect(row.style.getPropertyValue('--fade-end')).toBe('24px');
  });
});
