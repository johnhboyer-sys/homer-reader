// Codex review, 2026-12-06: the Ships list re-read every row's offsetTop on
// every scroll event. Row bounds are cached when layout changes; a scroll
// repaints the fade and the "below" count from the cache, once per frame.
import { describe, it, expect, afterEach, vi } from 'vitest';
import { render, cleanup } from '@testing-library/svelte';
import { tick } from 'svelte';
import ContingentPanel from '../components/maps/ContingentPanel.svelte';

describe('Ships list scroll', () => {
  afterEach(() => {
    cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals();
    for (const k of ['offsetTop', 'offsetHeight', 'clientHeight']) delete (HTMLElement.prototype as any)[k];
  });

  function mountList() {
    const frames: FrameRequestCallback[] = [];
    vi.spyOn(window, 'requestAnimationFrame').mockImplementation((cb) => { frames.push(cb); return frames.length; });
    const resizeCallbacks = new Map<Element, () => void>();
    vi.stubGlobal('ResizeObserver', class {
      constructor(private callback: () => void) {}
      observe(el: Element) { resizeCallbacks.set(el, this.callback); }
      unobserve(el: Element) { resizeCallbacks.delete(el); }
    });
    let reads = 0;
    let firstHeight = 30;
    Object.defineProperty(HTMLElement.prototype, 'offsetTop', { configurable: true, get(this: HTMLElement) {
      reads++;
      const i = Array.from(this.parentElement?.children ?? []).indexOf(this);
      return i > 0 ? firstHeight + (i - 1) * 30 : 0;
    } });
    Object.defineProperty(HTMLElement.prototype, 'offsetHeight', { configurable: true, get(this: HTMLElement) {
      reads++;
      return this.previousElementSibling ? 30 : firstHeight;
    } });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', { configurable: true, get() { return 90; } });
    const contingents = Array.from({ length: 10 }, (_, i) => ({ id: `c${i}`, name: `C${i}`, lines: [1, 2] as [number, number], leaders: [], ships: 1, places: [] }));
    const { container } = render(ContingentPanel, {
      base: '/', contingents, placesById: new Map(), charactersById: new Map(), selectedId: null, sort: 'catalogue',
      onSelect: () => {}, onSortChange: () => {},
    });
    const list = container.querySelector('.cp-list') as HTMLElement;
    const more = container.querySelector('.cp-more')!;
    const scroll = (y: number) => { list.scrollTop = y; list.dispatchEvent(new Event('scroll')); };
    const flushFrame = async () => { frames.splice(0).forEach((f) => f(0)); await tick(); };
    const wrapFirstRow = () => {
      firstHeight = 55;
      resizeCallbacks.get(list.firstElementChild!)?.();
    };
    return { list, more, scroll, flushFrame, frames, reads: () => reads, wrapFirstRow };
  }

  it('paints the scrolled fade and count once per frame without reading row bounds', async () => {
    const { list, more, scroll, flushFrame, frames, reads } = mountList();
    await flushFrame();
    expect(list.style.getPropertyValue('--fade-end')).toBe('0px');
    expect(more).toHaveTextContent('7 more below');
    const before = reads();
    for (const y of [5, 10, 15, 35]) scroll(y);
    await flushFrame();
    expect(list.style.getPropertyValue('--fade-end')).toBe('5px');
    expect(more).toHaveTextContent('6 more below');
    expect(reads()).toBe(before);
    for (const y of [40, 45, 50]) scroll(y);
    expect(frames).toHaveLength(1);
    await flushFrame();
  });

  it('uses new row bounds after a row wraps at the same list height', async () => {
    const { list, more, scroll, flushFrame, wrapFirstRow } = mountList();
    await flushFrame();
    wrapFirstRow();
    scroll(35);
    await flushFrame();
    expect(list.clientHeight).toBe(90);
    expect(list.style.getPropertyValue('--fade-end')).toBe('10px');
    expect(more).toHaveTextContent('7 more below');
  });
});
