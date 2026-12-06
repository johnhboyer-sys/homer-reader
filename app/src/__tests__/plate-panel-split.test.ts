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
import { render, waitFor } from '@testing-library/svelte';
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

async function renderPlain() {
  const raw = readJson(PLAIN);
  const places: PlatePlace[] = readJson('../apparatus/places.json').places;
  mockFetchPlate.mockReset();
  mockFetchPlate.mockResolvedValue(raw);
  const view = render(PlatePanel, { props: { plateId: 'trojan-plain-schematic', places, title: 'The Trojan Plain' } });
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
