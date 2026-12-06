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
    expect(insets.map((f) => f.querySelector('h3')?.textContent)).toEqual(['Pergamos', 'Ilios']);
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

// What the bar claims: for each labelled unit, ground distance per sheet unit
// of bar, read off the drawn bar (outline `h <len>`) and its label.
function scaleClaims(svg: SVGSVGElement): number[] {
  const g = svg.querySelector(':scope > g.plate-scale')!;
  const lens = Array.from(g.querySelectorAll('.plate-scale-bar-outline'), (p) => Number(/ h ([\d.]+)/.exec(p.getAttribute('d')!)![1]));
  const labels = Array.from(g.querySelectorAll('.plate-scale-label'), (t) => t.textContent!).filter((t) => t !== '0');
  // Bars and labels come in the same order (stades then km; or metres alone).
  expect(lens.length).toBe(labels.length);
  return labels.map((t, i) => {
    const [, n, unit] = /^([\d.]+) (stades|km|m)$/.exec(t)!;
    const metres = Number(n) * (unit === 'km' ? 1000 : unit === 'm' ? 1 : 185);
    return metres / lens[i];
  });
}

describe('PlatePanel: the scale bar stays true under zoom', () => {
  afterEach(() => {
    document.body.innerHTML = '';
  });

  for (const id of ['trojan-plain-schematic', 'troad', 'troy-citadel']) {
    it(`${id}: two presses of + make every sheet unit of bar stand for 1/1.5625 the ground`, async () => {
      // happy-dom lacks SVGPoint.matrixTransform: zoomBy's no-geometry path.
      vi.spyOn(SVGGraphicsElement.prototype, 'getScreenCTM').mockReturnValue(null);
      const raw = readJson(`../apparatus/plates/${id}.json`);
      mockFetchPlate.mockReset();
      mockFetchPlate.mockResolvedValue(raw);
      const { container, getByRole } = render(PlatePanel, { props: { plateId: id, places: [], title: id } });
      await waitFor(() => expect(container.querySelector('.pp-map > svg > g.plate-scale')).toBeTruthy());
      const svg = container.querySelector('.pp-map > svg') as SVGSVGElement;
      const before = scaleClaims(svg);
      const zoomIn = getByRole('button', { name: /zoom in/i });
      zoomIn.click();
      zoomIn.click();
      await waitFor(() => expect(container.querySelector('.pp-camera')?.getAttribute('transform')).toMatch(/scale\(1\.5625\)/));
      const after = scaleClaims(svg);
      expect(after.length).toBe(before.length);
      // The bar's stated distance per sheet unit, times the zoom, is unchanged
      // (to the renderer's 0.1-unit rounding of the bar; a stale bar is off 56%).
      after.forEach((v, i) => expect(Math.abs((v * 1.5625) / before[i] - 1)).toBeLessThan(0.005));
    });
  }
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
      expect(badge.closest('.pp-inset')?.querySelector('h3')?.textContent).toBe('Pergamos');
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
