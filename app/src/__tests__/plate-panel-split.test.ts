// PlatePanel on a sheet with a margin band (John, 2026-12-03: "the legend is
// unreadable and shouldn't be on the map itself ... The two inset maps should
// be separate and next to it"). The map shows the face alone; the place key,
// symbol legend and scene key are HTML, verbatim from the sheet; the two
// citadel panels are their own maps. Real plate JSON and gazetteer; only the
// fetch is mocked. Expected text is read from the plate data and from an
// independent renderPlate of the same sheet, never from the component.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, waitFor } from '@testing-library/svelte';
import PlatePanel from '../components/maps/PlatePanel.svelte';
import { parsePlate, renderPlate, type PlatePlace } from '@shared/lib/plate';
import { renderShield, type ShieldPlate } from '@shared/lib/shield';
import { compile } from 'svelte/compiler';
import type { Window as HappyWindow } from 'happy-dom';

const mockFetchPlate = vi.fn();
vi.mock('@shared/lib/data', () => ({
  fetchPlate: (id: string) => mockFetchPlate(id),
}));

const readJson = (rel: string) => JSON.parse(readFileSync(path.resolve(process.cwd(), rel), 'utf-8'));
const PLAIN = '../apparatus/plates/trojan-plain-schematic.json';

type KeyItem = { placeId?: string; layerId?: string; label?: string };
type KeyGroup = { title: string; inset?: string; items: KeyItem[] };

async function renderPlain(focusIds: string[] = []) {
  const raw = readJson(PLAIN);
  const places: PlatePlace[] = readJson('../apparatus/places.json').places;
  mockFetchPlate.mockReset();
  mockFetchPlate.mockResolvedValue(raw);
  const view = render(PlatePanel, {
    props: { plateId: 'trojan-plain-schematic', places, title: 'The Trojan Plain', focusIds },
  });
  await waitFor(() => expect(view.container.querySelectorAll('.pp-inset-svg').length).toBe(2));
  // The sheet as the renderer draws it, for expected values.
  const scratch = document.createElement('div');
  scratch.innerHTML = renderPlate(parsePlate(raw), places, { showLayerGroups: [], cameraGroup: true }).svg;
  return { ...view, raw, sheet: scratch.querySelector('svg') as SVGSVGElement };
}

// One space between a wrapped row's lines (plate.ts wrapLegendText splits at spaces).
const svgText = (el: Element) => {
  const spans = el.querySelectorAll('tspan');
  return spans.length ? Array.from(spans, (t) => t.textContent).join(' ') : (el.textContent ?? '');
};

// The component's own stylesheet, unscoped, so getComputedStyle sees the
// highlight rules (the test build does not inject component CSS).
const injectPanelCss = () => {
  const src = readFileSync(path.resolve(process.cwd(), 'src/components/maps/PlatePanel.svelte'), 'utf-8');
  const css = compile(src, { filename: 'PlatePanel.svelte', css: 'external' }).css!.code;
  const style = document.createElement('style');
  style.textContent = css.replace(/:where\(\.svelte-[a-z0-9]+\)|\.svelte-[a-z0-9]+/g, '');
  document.head.appendChild(style);
  return () => style.remove();
};

describe('PlatePanel: a sheet with a margin band (the schematic plain)', () => {
  afterEach(() => {
    document.body.innerHTML = '';
  });

  it('sets the place key as HTML: same groups, numbering and wording as the plate', async () => {
    const { container, raw, sheet } = await renderPlain();
    const groups = raw.featureKey as KeyGroup[];
    const items = groups.flatMap((g) => g.items);
    // Every item on the real plate is keyed (none dropped), so n is its position.
    expect(items.length).toBe(42);
    const key = container.querySelector('.pp-placekey') as HTMLElement;
    expect(key.tagName).toBe('DETAILS');
    expect(key.hasAttribute('open')).toBe(true);
    expect(Array.from(key.querySelectorAll('.pp-key-heading'), (h) => h.textContent)).toEqual(groups.map((g) => g.title));
    expect(key.querySelectorAll('li.plate-key-row').length).toBe(42);
    for (const n of [1, 15, 42]) {
      const li = key.querySelector(`li.plate-key-row[data-key-n="${n}"]`)!;
      expect(li.querySelector('.pp-key-n')?.textContent).toBe(String(n));
      expect(li.querySelector('.pp-key-label')?.textContent).toBe(items[n - 1].label);
      // And the same as the sheet's own key row.
      const svgRow = Array.from(sheet.querySelectorAll(`.plate-feature-key .plate-key-row[data-key-n="${n}"]`)).find(
        (t) => t.getAttribute('text-anchor') !== 'end',
      )!;
      expect(li.querySelector('.pp-key-label')?.textContent).toBe(svgText(svgRow));
    }
    expect(key.querySelector('li[data-key-n="1"] .pp-key-label')?.textContent).toBe('The wall and ditch');
    expect(key.querySelector('li[data-key-n="42"] .pp-key-label')?.textContent).toBe('Callicolone');
  });

  it('sets the scene key A-G and the symbol legend as HTML, verbatim', async () => {
    const { container, raw, sheet } = await renderPlain();
    const scenes = Array.from(container.querySelectorAll('.pp-scene-list li'), (li) => li.textContent);
    const expected = (raw.sceneKey as { letter: string; title: string; ref: string }[]).map(
      (r) => `${r.letter} — ${r.title} — ${r.ref}`,
    );
    expect(scenes).toEqual(expected);
    expect(scenes[0]).toBe('A — The camp — Il. 8.220–226 · Il. 11.5–9 · Il. 14.30–36 · Il. 9.182–185 · Il. 23.1–261');
    // The sheet prints the same rows.
    expect(Array.from(sheet.querySelectorAll('.plate-scene-key-row'), svgText)).toEqual(expected);

    const legendText = Array.from(sheet.querySelectorAll('.plate-legend > text[fill="var(--text)"]'), svgText);
    expect(legendText.length).toBeGreaterThan(10);
    const rows = Array.from(container.querySelectorAll('.pp-symbol-list li'));
    expect(rows.map((li) => li.querySelector('span')?.textContent)).toEqual(legendText);
    for (const li of rows) {
      const swatch = li.querySelector('svg.pp-swatch')!;
      expect(swatch.getAttribute('aria-hidden')).toBe('true');
      // The sheet's own swatch marks, in the SVG namespace, none of them text.
      expect(swatch.children.length).toBeGreaterThan(0);
      for (const el of Array.from(swatch.children)) expect(el.namespaceURI).toBe('http://www.w3.org/2000/svg');
    }
    // A line swatch's own geometry falls inside its row's viewBox.
    const river = rows.find((li) => li.textContent?.trim() === 'River')!;
    const [vx, vy, vw, vh] = river.querySelector('svg')!.getAttribute('viewBox')!.split(' ').map(Number);
    const m = /^M\s*([\d.]+)\s+([\d.]+)/.exec(river.querySelector('path')!.getAttribute('d')!)!;
    expect(Number(m[1])).toBeGreaterThanOrEqual(vx);
    expect(Number(m[1])).toBeLessThanOrEqual(vx + vw);
    expect(Number(m[2])).toBeGreaterThanOrEqual(vy);
    expect(Number(m[2])).toBeLessThanOrEqual(vy + vh);
  });

  it('keeps the sheet margin in the SVG but hidden, out of view, and out of the tab order', async () => {
    const { container, raw } = await renderPlain();
    const svg = container.querySelector('.pp-map > svg') as SVGSVGElement;
    expect(svg.getAttribute('viewBox')).toBe(`0 0 ${raw.size[0] - raw.marginRight} ${raw.size[1]}`);
    for (const sel of ['.plate-legend', '.plate-scene-key', '.plate-feature-key']) {
      const g = svg.querySelector(sel) as SVGGElement;
      expect(g, sel).toBeTruthy();
      expect(g.getAttribute('aria-hidden')).toBe('true');
      expect(g.style.display).toBe('none');
      expect(g.querySelector('[tabindex]')).toBeNull();
    }
    // The panels left the map for their own inset maps.
    expect(svg.querySelector('rect.plate-layer-inset-panel')).toBeNull();
  });

  it('draws Pergamos and Ilios as two separate maps, each holding its own numerals, with its title and Enlarge button', async () => {
    const { container, raw, getByRole } = await renderPlain();
    const insets = Array.from(container.querySelectorAll('.pp-inset'));
    expect(insets.map((f) => f.querySelector('h2')?.textContent)).toEqual(['Pergamos', 'Ilios']);
    const groups = raw.featureKey as KeyGroup[];
    let n = 0;
    const numbersIn = new Map<string, string[]>();
    for (const g of groups) {
      for (const _ of g.items) {
        n += 1;
        if (g.inset) numbersIn.set(g.inset, [...(numbersIn.get(g.inset) ?? []), String(n)]);
      }
    }
    for (const [figure, layerId] of [
      [insets[0], 'citadel-city-panel'],
      [insets[1], 'citadel-inset-panel'],
    ] as const) {
      const svg = figure.querySelector('svg.pp-inset-svg')!;
      expect(svg.querySelector(`[data-layer-id="${layerId}"] > rect.plate-layer-inset-panel`)).toBeTruthy();
      // The viewBox is inside the panel's frame.
      const [fx, fy, fw, fh] = raw.layers.find((l: { id: string }) => l.id === layerId).frame;
      const [x, y, w, h] = svg.getAttribute('viewBox')!.split(' ').map(Number);
      expect(x).toBeGreaterThan(fx);
      expect(y).toBeGreaterThan(fy);
      expect(x + w).toBeLessThan(fx + fw);
      expect(y + h).toBeLessThan(fy + fh);
      const badges = Array.from(svg.querySelectorAll<SVGGElement>('.plate-key-badge'), (b) => b.dataset.keyN);
      expect(badges.sort()).toEqual([...numbersIn.get(layerId)!].sort());
      // Its numerals stay keyboard targets.
      expect(svg.querySelector('.plate-key-badge')?.getAttribute('tabindex')).toBe('0');
    }
    for (const name of ['Pergamos', 'Ilios']) {
      const btn = getByRole('button', { name: `Enlarge ${name}` });
      expect(btn.closest('.pp-inset')).toBeTruthy();
    }
  });

  it('has no duplicate ids, with or without the Enlarge dialog open', async () => {
    const { container, getByRole } = await renderPlain();
    const dupes = () => {
      const ids = Array.from(container.querySelectorAll('[id]'), (el) => el.id);
      return ids.filter((id, i) => ids.indexOf(id) !== i);
    };
    expect(dupes()).toEqual([]);
    (getByRole('button', { name: 'Enlarge Pergamos' }) as HTMLButtonElement).click();
    await waitFor(() => expect(container.querySelector('dialog[open] svg')).toBeTruthy());
    expect(dupes()).toEqual([]);
  });
});

// The other plates have no margin band: nothing about them changes.
describe('PlatePanel: plates without a margin band render as before', () => {
  afterEach(() => {
    document.body.innerHTML = '';
  });

  for (const id of ['troad', 'troy-citadel', 'shield-of-achilles']) {
    it(`${id}: whole sheet, no split layout, same drawn elements as the renderer's own output`, async () => {
      const raw = readJson(`../apparatus/plates/${id}.json`);
      mockFetchPlate.mockReset();
      mockFetchPlate.mockResolvedValue(raw);
      const { container } = render(PlatePanel, { props: { plateId: id, places: [], title: id } });
      await waitFor(() => expect(container.querySelector('.pp-map > svg')).toBeTruthy());
      const svg = container.querySelector('.pp-map > svg') as SVGSVGElement;
      expect(svg.getAttribute('viewBox')).toBe(`0 0 ${raw.size[0]} ${raw.size[1]}`);
      for (const sel of ['.pp-split', '.pp-placekey', '.pp-insets', '.pp-keys', '.pp-inset-svg']) {
        expect(container.querySelector(sel), sel).toBeNull();
      }
      const fresh = document.createElement('div');
      fresh.innerHTML = Array.isArray(raw.bands)
        ? renderShield(raw as ShieldPlate).svg
        : renderPlate(parsePlate(raw), [], { showLayerGroups: [], cameraGroup: true }).svg;
      const drawn = (root: Element) =>
        Array.from(root.querySelectorAll('[data-feature-id], [data-layer-id], [data-band-id], .plate-legend, [id]'), (el) =>
          [el.tagName, el.getAttribute('data-feature-id'), el.getAttribute('data-layer-id'), el.getAttribute('id')].join('|'),
        );
      expect(drawn(svg)).toEqual(drawn(fresh.querySelector('svg')!));
      // Its legend, if any, stays on the sheet and readable to assistive tech.
      const legend = svg.querySelector('.plate-legend');
      if (legend) expect(legend.getAttribute('aria-hidden')).toBeNull();
    });
  }
});

// GPT-6.2-Sol, 2026-12-05 review of ddf5c8ed4.
const IDENTITY = 'translate(0 0) scale(1)';

describe('PlatePanel: the furniture strip', () => {
  const viewport = (window as unknown as HappyWindow).happyDOM;
  const originalWidth = window.innerWidth;

  afterEach(() => {
    document.body.innerHTML = '';
    viewport.setViewport({ width: originalWidth });
    vi.unstubAllGlobals();
  });

  function stubLayout(initialWidth: number) {
    let width = initialWidth;
    let resize: ResizeObserverCallback;
    vi.stubGlobal('ResizeObserver', class {
      observe() {}
      disconnect() {}
      constructor(callback: ResizeObserverCallback) { resize = callback; }
    });
    vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(() =>
      new DOMRect(0, 0, width, width),
    );
    // happy-dom lacks SVGPoint.matrixTransform.
    vi.spyOn(SVGGraphicsElement.prototype, 'getScreenCTM').mockReturnValue(null);
    return (newWidth: number) => {
      width = newWidth;
      resize([], {} as ResizeObserver);
    };
  }

  it('places the plain’s scale, north arrow and elevation key directly below the map', async () => {
    stubLayout(620);
    const { container, sheet } = await renderPlain();
    const map = container.querySelector('.pp-map')!;
    const strip = container.querySelector('.pp-furniture')!;
    expect(strip).toBeTruthy();
    expect(map.closest('.pp-map-frame')!.nextElementSibling).toBe(strip);
    expect(map.querySelector('g.plate-scale, g.plate-north, g.plate-hypsometric-key')).toBeNull();
    expect(Array.from(strip.children, (el) => el.getAttribute('aria-label'))).toEqual([
      expect.stringMatching(/^Scale: [\d.]+ km; [\d.]+ stades$/),
      'True north',
      'Elevation, meters',
    ]);
    const [scale, north, elevation] = Array.from(strip.children);
    expect(scale.getAttribute('role')).toBe('img');
    expect(north.querySelector('g[transform]')?.getAttribute('transform')).toMatch(/^rotate\(-90(?:[ ,)]|$)/);
    expect(north.textContent).toContain(sheet.querySelector('.plate-north-caption')!.textContent);
    const cells = Array.from(elevation.querySelectorAll('rect[fill^="var("]'));
    expect(cells.map((cell) => cell.getAttribute('fill'))).toEqual(
      Array.from(sheet.querySelectorAll('.plate-hypsometric-key rect[width="14"]'), (cell) => cell.getAttribute('fill')),
    );
    for (const cell of cells) expect(Number(cell.getAttribute('width'))).toBeGreaterThanOrEqual(14);
    expect(Array.from(elevation.querySelectorAll('text'), (label) => label.textContent)).toEqual(
      Array.from(sheet.querySelectorAll('.plate-hypsometric-key text'), (label) => label.textContent),
    );
  });

  it.each([[1440, 11], [390, 10]])('letters every furniture label at %i viewport px in %i px type', async (width, fontSize) => {
    viewport.setViewport({ width });
    expect(window.innerWidth).toBe(width);
    stubLayout(width === 390 ? 340 : 620);
    const removeCss = injectPanelCss();
    try {
      const { container } = await renderPlain();
      const labels = Array.from(container.querySelectorAll('.pp-furniture text, .pp-north-caption'));
      expect(labels.length).toBeGreaterThan(6);
      for (const label of labels) expect(getComputedStyle(label).fontSize).toBe(fontSize + 'px');
    } finally {
      removeCss();
    }
  });

  it.each([
    ['trojan-plain-schematic', 1440, 620, 220],
    ['trojan-plain-schematic', 390, 340, 160],
    ['troad', 1440, 620, 220],
    ['troy-citadel', 390, 340, 160],
  ])('%s: keeps the CSS-pixel scale true at %i viewport px through zoom and resize', async (id, width, mapWidth, maxBarPx) => {
    viewport.setViewport({ width });
    const resizeMap = stubLayout(mapWidth);
    const raw = readJson('../apparatus/plates/' + id + '.json');
    const plate = parsePlate(raw);
    const { frame, viewport: projection } = renderPlate(plate, [], { showLayerGroups: [] });
    const sheetPxPerUnit = plate.bbox ? projection.scale / 110.574 : plate.pxPerMetre!;
    mockFetchPlate.mockReset();
    mockFetchPlate.mockResolvedValue(raw);
    const { container, getByRole } = render(PlatePanel, { props: { plateId: id, places: [], title: id } });
    const bar = () => container.querySelector('.pp-furniture svg[aria-label^="Scale:"]');
    const checkLengths = (zoom: number, renderedWidth: number) => {
      const scale = bar()!;
      const outlines = Array.from(scale.querySelectorAll('rect.pp-scale-outline'));
      const claims = Array.from(scale.getAttribute('aria-label')!.matchAll(/([\d.]+) (stades|km|m)/g));
      expect(claims.map((m) => m[2])).toEqual(plate.bbox ? ['km', 'stades'] : ['m']);
      expect(outlines).toHaveLength(claims.length);
      claims.forEach(([, length, unit], i) => {
        const drawn = Number(outlines[i].getAttribute('width'));
        const expected = Number(length) * (unit === 'stades' ? 0.185 : 1) *
          sheetPxPerUnit * (renderedWidth / frame[0]) * zoom;
        expect(Math.abs(drawn - expected)).toBeLessThan(0.5);
        expect(drawn).toBeLessThanOrEqual(maxBarPx);
        // Each length is lettered at its own bar's end, inside the strip's svg.
        const label = Array.from(scale.querySelectorAll('text')).find((t) => t.textContent === `${length} ${unit}`)!;
        const end = Number(outlines[i].getAttribute('x')) + drawn;
        expect(Number(label.getAttribute('x'))).toBeCloseTo(end + 4, 5);
        expect(Number(scale.getAttribute('width'))).toBeGreaterThan(end + 4 + 5 * label.textContent!.length);
        // Wider reader text spacing (WCAG 1.4.12) may run a label past the box: let it paint.
        expect(scale.getAttribute('overflow')).toBe('visible');
      });
    };
    await waitFor(() => expect(bar()).toBeTruthy());
    checkLengths(1, mapWidth);
    const zoomIn = getByRole('button', { name: /zoom in/i });
    zoomIn.click();
    zoomIn.click();
    await waitFor(() => expect(container.querySelector('.pp-camera')?.getAttribute('transform')).toMatch(/scale\(1\.5625\)/));
    checkLengths(1.5625, mapWidth);
    resizeMap(mapWidth - 60);
    await waitFor(() => checkLengths(1.5625, mapWidth - 60));
  });

  const noFurniturePlate = { id: 'no-furniture', title: 'No furniture', kind: 'schematic', status: 'draft', size: [200, 200], layers: [] };
  it.each([
    ['shield', readJson('../apparatus/plates/shield-of-achilles.json')],
    ['schematic without furniture', noFurniturePlate],
  ])('shows no strip after switching from the plain to a %s', async (_kind, raw) => {
    stubLayout(620);
    const { container, rerender } = await renderPlain();
    const hadFurniture = !!container.querySelector('.pp-furniture');
    mockFetchPlate.mockResolvedValue(raw);
    await rerender({ plateId: raw.id });
    await waitFor(() => expect(container.querySelector('.pp-map')?.getAttribute('aria-label')).toContain(raw.title));
    expect(container.querySelector('.pp-furniture')).toBeNull();
    expect(hadFurniture).toBe(true);
  });
});

describe('PlatePanel: ?focus on a place drawn only in a citadel inset', () => {
  afterEach(() => {
    document.body.innerHTML = '';
  });

  const scaeanBadge = (c: HTMLElement) =>
    Array.from(c.querySelectorAll<SVGGElement>('.pp-inset-svg .plate-key-badge')).find((b) => b.dataset.placeId === 'scaean-gate')!;

  it('scaean-gate: the main map stays unzoomed, the Pergamos inset scrolls into view and lights its numeral', async () => {
    const scrolled: Element[] = [];
    const proto = Element.prototype as unknown as { scrollIntoView?: (o?: unknown) => void };
    const original = proto.scrollIntoView;
    proto.scrollIntoView = function (this: Element) {
      scrolled.push(this);
    };
    try {
      const { container } = await renderPlain(['scaean-gate']);
      const badge = scaeanBadge(container);
      expect(badge.closest('.pp-inset')?.querySelector('h2')?.textContent).toBe('Pergamos');
      await waitFor(() => expect(badge).toHaveClass('pp-focus-hit'));
      expect(container.querySelector('.pp-camera')?.getAttribute('transform')).toBe(IDENTITY);
      expect(scrolled).toEqual([badge.closest('figure')]);
      // No focus stolen.
      expect(document.activeElement === document.body || document.activeElement === null).toBe(true);
      // Only that place is lit.
      expect(container.querySelectorAll('.plate-key-badge.pp-focus-hit').length).toBe(1);
    } finally {
      proto.scrollIntoView = original;
    }
  });

  it('mixed focus: frames the face id as before and lights the inset id too, without scrolling', async () => {
    const scrolled: Element[] = [];
    const proto = Element.prototype as unknown as { scrollIntoView?: (o?: unknown) => void };
    const original = proto.scrollIntoView;
    proto.scrollIntoView = function (this: Element) {
      scrolled.push(this);
    };
    try {
      const { container } = await renderPlain(['scaean-gate', 'tomb-of-ilos']);
      await waitFor(() => expect(scaeanBadge(container)).toHaveClass('pp-focus-hit'));
      const camera = container.querySelector('.pp-camera')!;
      await waitFor(() => expect(camera.getAttribute('transform')).not.toBe(IDENTITY));
      expect(scrolled).toEqual([]);
    } finally {
      proto.scrollIntoView = original;
    }
  });
});

describe('PlatePanel: the HTML place key is one tab stop', () => {
  afterEach(() => {
    document.body.innerHTML = '';
  });

  it('exactly one row is tabbable, and Down/Up/End/Home move it (and focus) across groups', async () => {
    const { container } = await renderPlain();
    const rows = () => Array.from(container.querySelectorAll<HTMLElement>('.pp-placekey li.plate-key-row'));
    const tabbable = () => rows().filter((r) => r.getAttribute('tabindex') === '0').map((r) => r.dataset.keyN);
    expect(rows().length).toBe(42);
    expect(tabbable()).toEqual(['1']);
    rows().slice(1).forEach((r) => expect(r.getAttribute('tabindex')).toBe('-1'));
    // Still a list.
    expect(rows().every((r) => r.parentElement?.tagName === 'OL')).toBe(true);

    const row = (n: string) => rows().find((r) => r.dataset.keyN === n)!;
    row('1').focus();
    await fireEvent.keyDown(row('1'), { key: 'ArrowDown' });
    await waitFor(() => expect(tabbable()).toEqual(['2']));
    expect(document.activeElement).toBe(row('2'));
    // Focusing a row still lights its numeral on the map.
    await waitFor(() => expect(container.querySelector('.plate-key-badge.plate-key-active')?.getAttribute('data-key-n')).toBe('2'));

    await fireEvent.keyDown(row('2'), { key: 'End' });
    await waitFor(() => expect(tabbable()).toEqual(['42']));
    expect(document.activeElement).toBe(row('42'));
    await fireEvent.keyDown(row('42'), { key: 'ArrowDown' });
    expect(tabbable()).toEqual(['42']);
    await fireEvent.keyDown(row('42'), { key: 'ArrowUp' });
    await waitFor(() => expect(tabbable()).toEqual(['41']));
    await fireEvent.keyDown(row('41'), { key: 'Home' });
    await waitFor(() => expect(tabbable()).toEqual(['1']));
    expect(document.activeElement).toBe(row('1'));
  });
});

// GPT-6.2-Sol, 2026-12-05 second review of f4b447491.
describe('PlatePanel: edge cases of the split sheet', () => {
  afterEach(() => {
    document.body.innerHTML = '';
  });

  const spyScroll = () => {
    const scrolled: Element[] = [];
    const proto = Element.prototype as unknown as { scrollIntoView?: (o?: unknown) => void };
    const original = proto.scrollIntoView;
    proto.scrollIntoView = function (this: Element) {
      scrolled.push(this);
    };
    return { scrolled, restore: () => (proto.scrollIntoView = original) };
  };

  it("scaean-gate: the gate's own mark (a dashed disc, the speculative glyph) takes the accent stroke", async () => {
    const { scrolled, restore } = spyScroll();
    const removeCss = injectPanelCss();
    try {
      const { container } = await renderPlain(['scaean-gate']);
      const pin = Array.from(container.querySelectorAll<SVGGElement>('.pp-inset-svg [data-place-id="scaean-gate"]')).find(
        (g) => !g.classList.contains('plate-key-badge'),
      )!;
      await waitFor(() => expect(pin).toHaveClass('pp-focus-hit'));
      const mark = pin.querySelector('circle')!;
      expect(mark.getAttribute('stroke-dasharray')).toBeTruthy();
      expect(pin.querySelector('rect')).toBeNull();
      expect(getComputedStyle(mark).strokeWidth).toBe('2');
      expect(scrolled.length).toBe(1);
    } finally {
      restore();
      removeCss();
    }
  });

  it('hovering a key row lights a diamond (mythical) mark on the map face too', async () => {
    const removeCss = injectPanelCss();
    const { container } = await renderPlain();
    const face = container.querySelector('.pp-map') as HTMLElement;
    const pin = Array.from(face.querySelectorAll<SVGGElement>('[data-place-id]')).find(
      (g) => !g.classList.contains('plate-key-badge') && g.querySelector(':scope > rect'),
    );
    expect(pin, 'the face draws at least one diamond mark').toBeTruthy();
    const badge = Array.from(face.querySelectorAll<SVGGElement>('.plate-key-badge')).find(
      (b) => b.dataset.placeId === pin!.dataset.placeId,
    )!;
    const row = container.querySelector(`.pp-placekey li[data-key-n="${badge.dataset.keyN}"]`)!;
    await fireEvent.mouseEnter(row);
    await waitFor(() => expect(pin).toHaveClass('plate-key-active'));
    expect(getComputedStyle(pin!.querySelector('rect')!).strokeWidth).toBe('2');
    removeCss();
  });

  it('focus=no-such-place,scaean-gate: the unknown id is ignored, so the inset still scrolls into view', async () => {
    const { scrolled, restore } = spyScroll();
    try {
      const { container } = await renderPlain(['no-such-place', 'scaean-gate']);
      const badge = Array.from(container.querySelectorAll<SVGGElement>('.pp-inset-svg .plate-key-badge')).find(
        (b) => b.dataset.placeId === 'scaean-gate',
      )!;
      await waitFor(() => expect(badge).toHaveClass('pp-focus-hit'));
      await waitFor(() => expect(scrolled).toEqual([badge.closest('figure')]));
      expect(container.querySelector('.pp-camera')?.getAttribute('transform')).toBe(IDENTITY);
    } finally {
      restore();
    }
  });

  it('scrollToFocusInset=false: the inset is lit but not scrolled to', async () => {
    const { scrolled, restore } = spyScroll();
    try {
      const raw = readJson(PLAIN);
      mockFetchPlate.mockReset();
      mockFetchPlate.mockResolvedValue(raw);
      const { container } = render(PlatePanel, {
        props: {
          plateId: 'trojan-plain-schematic',
          places: readJson('../apparatus/places.json').places,
          focusIds: ['scaean-gate'],
          scrollToFocusInset: false,
        },
      });
      await waitFor(() =>
        expect(container.querySelector('.pp-inset-svg .plate-key-badge[data-place-id="scaean-gate"]')).toHaveClass('pp-focus-hit'),
      );
      await new Promise((r) => setTimeout(r, 50));
      expect(scrolled).toEqual([]);
    } finally {
      restore();
    }
  });

  it('when the certainty filter hides the focused row, focus moves to the new tab-stop row', async () => {
    const { container } = await renderPlain();
    const rows = () => Array.from(container.querySelectorAll<HTMLElement>('.pp-placekey li.plate-key-row'));
    // Switch off whichever tier row 1's place has.
    const places: PlatePlace[] = readJson('../apparatus/places.json').places;
    const badge1 = container.querySelector<SVGGElement>('.plate-key-badge[data-key-n="1"]')!;
    const layerPlace = (readJson(PLAIN).layers as { id: string; placeId?: string }[]).find((l) => l.id === badge1.dataset.layerId)?.placeId;
    const tier = places.find((p) => p.id === (badge1.dataset.placeId ?? layerPlace))?.certainty ?? 'certain';
    const row1 = rows()[0];
    row1.focus();
    expect(document.activeElement).toBe(row1);
    const box = Array.from(container.querySelectorAll<HTMLInputElement>('.pp-certainty-filter input')).find(
      (i) => i.closest('label')?.textContent?.trim() === tier,
    )!;
    box.click();
    await waitFor(() => expect(row1.style.display).toBe('none'));
    const stop = rows().find((r) => r.getAttribute('tabindex') === '0')!;
    expect(stop).not.toBe(row1);
    expect(stop.style.display).toBe('');
    expect(document.activeElement).toBe(stop);
  });

  // Zoom far in with the + button (about the centre), then pick the face
  // numeral farthest from the centre: at that zoom it lies outside the view.
  async function zoomedPlain() {
    vi.spyOn(SVGGraphicsElement.prototype, 'getScreenCTM').mockReturnValue(null);
    const view = await renderPlain();
    const zoomIn = view.getByRole('button', { name: /zoom in/i });
    for (let i = 0; i < 8; i++) zoomIn.click();
    await waitFor(() => expect(cam(view.container).k).toBeGreaterThan(4));
    return view;
  }
  const cam = (c: HTMLElement) => {
    const t = c.querySelector('.pp-camera')!.getAttribute('transform')!;
    const [, tx, ty, k] = /translate\(([-\d.e]+) ([-\d.e]+)\) scale\(([-\d.e]+)\)/.exec(t)!.map(Number);
    return { tx, ty, k };
  };
  const centre = (b: SVGGElement) => {
    const circle = b.querySelector('circle')!;
    return [Number(circle.getAttribute('cx')), Number(circle.getAttribute('cy'))];
  };
  const viewSize = (c: HTMLElement) => c.querySelector('.pp-map > svg')!.getAttribute('viewBox')!.split(' ').map(Number).slice(2);
  const inView = (c: HTMLElement, b: SVGGElement) => {
    const { tx, ty, k } = cam(c);
    const [x, y] = centre(b);
    const [w, h] = viewSize(c);
    return tx + k * x >= 0 && tx + k * x <= w && ty + k * y >= 0 && ty + k * y <= h;
  };
  const farBadge = (c: HTMLElement) => {
    const [w, h] = viewSize(c);
    const face = Array.from(c.querySelectorAll<SVGGElement>('.pp-camera .plate-key-badge'));
    return face.sort((a, b) => {
      const d = (g: SVGGElement) => Math.hypot(centre(g)[0] - w / 2, centre(g)[1] - h / 2);
      return d(b) - d(a);
    })[0];
  };
  const rowFor = (c: HTMLElement, b: SVGGElement) =>
    c.querySelector<HTMLElement>(`.pp-placekey li[data-key-n="${b.dataset.keyN}"]`)!;

  it('a key row focused from the keyboard pans the zoomed map, same zoom, to show its numeral', async () => {
    const { container } = await zoomedPlain();
    const badge = farBadge(container);
    expect(inView(container, badge)).toBe(false);
    const { k } = cam(container);
    rowFor(container, badge).focus();
    await waitFor(() => expect(inView(container, badge)).toBe(true));
    expect(cam(container).k).toBe(k);
  });

  it('a key row pressed with the mouse does not pan', async () => {
    const { container } = await zoomedPlain();
    const badge = farBadge(container);
    const before = cam(container);
    const row = rowFor(container, badge);
    await fireEvent.pointerDown(row);
    row.focus();
    await new Promise((r) => setTimeout(r, 20));
    expect(cam(container)).toEqual(before);
  });

  // GPT-6.2-Sol, 2026-12-05: with one row focused, a press on another row
  // fired the first row's focusout between the press and the new focusin,
  // which cleared the mouse flag and panned.
  it('a mouse press moving from one focused key row to another does not pan', async () => {
    const { container } = await zoomedPlain();
    const inset = container.querySelector<SVGGElement>('.pp-inset-svg .plate-key-badge')!;
    rowFor(container, inset).focus();
    await new Promise((r) => setTimeout(r, 20));
    const badge = farBadge(container);
    const before = cam(container);
    const row = rowFor(container, badge);
    await fireEvent.pointerDown(row);
    row.focus();
    await new Promise((r) => setTimeout(r, 20));
    expect(cam(container)).toEqual(before);
  });

  it('no pan at zoom 1, and none for a numeral in an inset', async () => {
    const { container, getByRole } = await renderPlain();
    rowFor(container, farBadge(container)).focus();
    await new Promise((r) => setTimeout(r, 20));
    expect(container.querySelector('.pp-camera')?.getAttribute('transform')).toBe(IDENTITY);
    vi.spyOn(SVGGraphicsElement.prototype, 'getScreenCTM').mockReturnValue(null);
    const zoomIn = getByRole('button', { name: /zoom in/i });
    for (let i = 0; i < 8; i++) zoomIn.click();
    await waitFor(() => expect(cam(container).k).toBeGreaterThan(4));
    const before = cam(container);
    const inset = container.querySelector<SVGGElement>('.pp-inset-svg .plate-key-badge')!;
    rowFor(container, inset).focus();
    await new Promise((r) => setTimeout(r, 20));
    expect(cam(container)).toEqual(before);
  });
});

// Badge sizing: insets are sized by their own scale, discs stay clear of each
// other's centres, and the resize observer is released on unmount.
describe('PlatePanel: numbered badge sizing', () => {
  const observers: { observe: ReturnType<typeof vi.fn>; disconnect: ReturnType<typeof vi.fn> }[] = [];
  afterEach(() => {
    document.body.innerHTML = '';
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    observers.length = 0;
  });
  function stubLayout() {
    vi.stubGlobal(
      'ResizeObserver',
      class {
        observe = vi.fn();
        disconnect = vi.fn();
        constructor() {
          observers.push(this);
        }
      },
    );
    vi.spyOn(Element.prototype, 'getBoundingClientRect').mockImplementation(function (this: Element) {
      // A phone-width column: the face renders 340 px wide, an inset far narrower.
      const w = this.classList.contains('pp-inset-svg') ? 60 : 340;
      return { width: w, height: w, left: 0, top: 0, right: 340, bottom: 340, x: 0, y: 0, toJSON() {} } as DOMRect;
    });
  }
  const centre = (b: Element) => {
    const c = b.querySelector('circle')!;
    return { x: +c.getAttribute('cx')!, y: +c.getAttribute('cy')!, r: +c.getAttribute('r')! };
  };
  const scaleOf = (el: Element) => {
    const m = /scale\(([-\d.e]+)\)/.exec(el.getAttribute('transform') ?? '');
    return m ? parseFloat(m[1]) : 1;
  };

  it('sizes inset badges from their own scale and never over a neighbour centre', async () => {
    stubLayout();
    const { container } = await renderPlain();
    const insets = Array.from(container.querySelectorAll<SVGSVGElement>('.pp-inset-svg'));
    expect(insets.length).toBe(2);
    let boosted = 0;
    for (const svg of insets) {
      const badges = Array.from(svg.querySelectorAll<SVGGElement>('.plate-key-badge'));
      badges.forEach((b) => {
        const k = scaleOf(b);
        if (k > 1) boosted++;
        const me = centre(b);
        badges.forEach((o) => {
          if (o === b) return;
          const oc = centre(o);
          expect(me.r * k).toBeLessThan(Math.hypot(me.x - oc.x, me.y - oc.y));
        });
      });
    }
    expect(boosted).toBeGreaterThan(0);
  });

  it('keeps every face disc clear of every neighbour centre', async () => {
    stubLayout();
    const { container } = await renderPlain();
    const badges = Array.from(container.querySelectorAll<SVGGElement>('.pp-map .plate-key-badge'));
    expect(badges.length).toBeGreaterThan(2);
    for (const b of badges) {
      const k = scaleOf(b.parentElement!);
      const me = centre(b);
      for (const o of badges) {
        if (o === b) continue;
        const oc = centre(o);
        expect(me.r * k).toBeLessThan(Math.hypot(me.x - oc.x, me.y - oc.y));
      }
    }
  });

  it('disconnects the badge observer when the panel unmounts', async () => {
    stubLayout();
    const { unmount } = await renderPlain();
    expect(observers.length).toBeGreaterThan(0);
    unmount();
    for (const o of observers) expect(o.disconnect).toHaveBeenCalled();
  });
});
