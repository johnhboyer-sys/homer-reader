// Codex review, 2026-12-06: the Ships list re-read every row's offsetTop on
// every scroll event. Row bounds are cached when layout changes; a scroll
// repaints the fade and the "below" count from the cache, once per frame.
import { describe, it, expect, afterEach, vi } from 'vitest';
import { render, cleanup } from '@testing-library/svelte';
import ContingentPanel from '../components/maps/ContingentPanel.svelte';

describe('Ships list scroll', () => {
  afterEach(() => {
    cleanup(); vi.restoreAllMocks();
    for (const k of ['offsetTop', 'offsetHeight', 'clientHeight']) delete (HTMLElement.prototype as any)[k];
  });

  it('a burst of scroll events reads no row bounds and repaints once per frame', () => {
    const frames: FrameRequestCallback[] = [];
    vi.spyOn(window, 'requestAnimationFrame').mockImplementation((cb) => { frames.push(cb); return frames.length; });
    let reads = 0;
    Object.defineProperty(HTMLElement.prototype, 'offsetTop', { configurable: true, get() { reads++; return (this as HTMLElement).dataset.i ? Number((this as HTMLElement).dataset.i) * 30 : 0; } });
    Object.defineProperty(HTMLElement.prototype, 'offsetHeight', { configurable: true, get() { reads++; return 30; } });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', { configurable: true, get() { return 90; } });
    const contingents = Array.from({ length: 10 }, (_, i) => ({ id: `c${i}`, name: `C${i}`, lines: [1, 2] as [number, number], leaders: [], ships: 1, places: [] }));
    const { container } = render(ContingentPanel, {
      base: '/', contingents, placesById: new Map(), charactersById: new Map(), selectedId: null, sort: 'catalogue',
      onSelect: () => {}, onSortChange: () => {},
    });
    container.querySelectorAll('.cp-row').forEach((el, i) => { (el as HTMLElement).dataset.i = String(i); });
    frames.splice(0).forEach((f) => f(0));
    const list = container.querySelector('.cp-list') as HTMLElement;
    reads = 0;
    for (const y of [5, 10, 15, 20]) { list.scrollTop = y; list.dispatchEvent(new Event('scroll')); }
    expect(frames.length).toBeLessThanOrEqual(1);
    frames.splice(0).forEach((f) => f(0));
    expect(reads).toBe(0);
  });
});
