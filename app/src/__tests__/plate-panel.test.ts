// PlatePanel.svelte (P4): fetches a plate by id through @shared/lib/data's
// fetchPlate (mocked here) and renders it via the REAL shared/lib/plate.ts /
// shared/lib/shield.ts renderers -- only the network boundary is mocked, so
// these tests exercise the actual rendering + layer-toggle + honesty-list
// wiring the component is responsible for.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, waitFor } from '@testing-library/svelte';
import PlatePanel from '../components/maps/PlatePanel.svelte';
import { parsePlate, renderPlate, type PlatePlace } from '@shared/lib/plate';

const mockFetchPlate = vi.fn();
vi.mock('@shared/lib/data', () => ({
  fetchPlate: (id: string) => mockFetchPlate(id),
}));

describe('PlatePanel', () => {
  beforeEach(() => {
    mockFetchPlate.mockReset();
  });
  afterEach(() => {
    document.body.innerHTML = '';
  });

  it('renders a geographic plate, its draft badge, a category layer toggle, and the unlocated list', async () => {
    mockFetchPlate.mockResolvedValue({
      id: 'test-plate',
      title: 'Test Plate',
      kind: 'geographic',
      status: 'draft',
      seed: 1,
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [
        {
          id: 'coast-a',
          kind: 'coast',
          default: 'on',
          rings: [[[0, 0], [1, 1]]],
        },
      ],
    });

    const places = [
      { id: 'located', name: 'Located Place', coords: [0.5, 0.5] as [number, number], certainty: 'certain' as const },
      { id: 'not-located', name: 'Unlocated Place', certainty: 'speculative' as const },
    ];

    const { container, getByText, getByRole } = render(PlatePanel, {
      props: { plateId: 'test-plate', places, title: 'Test Plate' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    expect(mockFetchPlate).toHaveBeenCalledWith('test-plate');
    expect(container.querySelector('svg')?.getAttribute('aria-label')).toBe('Test Plate');
    expect(container.querySelector('.draft-badge')?.getAttribute('title')).toMatch(/AI-drafted apparatus/i);
    expect(getByText('Unlocated Place')).toBeTruthy();
    expect(container.querySelector('[data-place-id="located"]')).toBeTruthy();

    // A `coast` layer is toggled by the "Show shoreline" category checkbox,
    // not by its own id -- the debug per-layer boxes (up to 28 on troad.json)
    // are gone, replaced by exactly three category toggles (relief, rivers,
    // shoreline; see layerCategory in the component).
    const toggle = getByRole('checkbox', { name: /show shoreline/i }) as HTMLInputElement;
    expect(toggle.checked).toBe(true);
    const coastEl = container.querySelector('[data-feature-id="coast-a"]') as SVGElement;
    expect(coastEl.style.display).not.toBe('none');

    toggle.click();
    await waitFor(() => expect(coastEl.style.display).toBe('none'));

    // Only the shoreline category exists on this plate -- no relief/rivers
    // checkboxes are rendered for layers that were never authored.
    expect(container.querySelectorAll('.pp-toggles .pp-toggle').length).toBe(1 + 4); // shoreline + 4 certainty tiers
  });

  // 2026-09-15: a plate's layer group ("Later tradition and survey" on the
  // schematic plain) is off by default, drawn by one keyboard-operable
  // checkbox, and its state is its own: the certainty filter still applies to
  // the group's marks once they are drawn.
  it('keeps a default-off layer group hidden until its checkbox is ticked, and keeps it apart from the certainty filter', async () => {
    mockFetchPlate.mockResolvedValue({
      id: 'group-plate',
      title: 'Group Plate',
      kind: 'geographic',
      status: 'draft',
      bbox: [0, 0, 1, 1],
      size: [200, 160],
      layers: [
        { id: 'cut', kind: 'region', placeId: 'cut', label: 'The cut', fill: 'none', polygon: [[0.1, 0.6], [0.1, 0.8], [0.2, 0.8], [0.2, 0.6]] },
      ],
      layerGroups: [{ id: 'later', title: 'Later tradition and survey', default: 'off', placeIds: ['mound'], layerIds: ['cut'] }],
    });
    const places = [
      { id: 'mound', name: 'Mound', coords: [0.5, 0.5] as [number, number], certainty: 'traditional' as const, tradition: 'Named so by a traveler in 1785' },
      { id: 'town', name: 'Town', coords: [0.3, 0.3] as [number, number], certainty: 'certain' as const },
    ];
    const { container, getByRole, queryByText } = render(PlatePanel, {
      props: { plateId: 'group-plate', places, title: 'Group Plate' },
    });
    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    const toggle = getByRole('checkbox', { name: 'Show later tradition and survey' }) as HTMLInputElement;
    expect(toggle.checked).toBe(false);
    expect(container.querySelector('[data-place-id="mound"]')).toBeNull();
    expect(container.querySelector('[data-label-for="cut"]')).toBeNull();
    expect(container.querySelector('[data-place-id="town"]')).toBeTruthy();
    // Behind the switch is not "named, not drawn".
    expect(queryByText('Mound')).toBeNull();

    toggle.focus();
    expect(document.activeElement).toBe(toggle);
    toggle.click();
    await waitFor(() => expect(container.querySelector('[data-place-id="mound"]')).toBeTruthy());
    expect(toggle.checked).toBe(true);
    const mound = container.querySelector('[data-place-id="mound"]') as SVGElement;
    expect(mound.getAttribute('tabindex')).toBe('0');
    expect(mound.getAttribute('aria-label')).toBe('Mound. Traditional identification: Named so by a traveler in 1785.');
    expect(container.querySelector('[data-label-for="cut"]')).toBeTruthy();

    // Focus shows the tradition as a tooltip.
    await fireEvent.focusIn(mound);
    await waitFor(() => expect(container.querySelector('.pp-tip')?.textContent).toContain('Named so by a traveler in 1785'));

    // The certainty filter is separate state: hiding "traditional" hides the
    // group's traditional mark and leaves the group switched on.
    const traditional = getByRole('checkbox', { name: 'traditional' }) as HTMLInputElement;
    traditional.click();
    await waitFor(() => expect((container.querySelector('[data-place-id="mound"]') as SVGElement).style.display).toBe('none'));
    expect(toggle.checked).toBe(true);
    toggle.click();
    await waitFor(() => expect(container.querySelector('[data-place-id="mound"]')).toBeNull());
    expect(traditional.checked).toBe(false);
  });

  it('filters pins (and their labels) by certainty tier, and leaves the certainty filter off a plate with no places', async () => {
    mockFetchPlate.mockResolvedValue({
      id: 'certainty-plate',
      title: 'Certainty Plate',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [],
    });

    const places = [
      { id: 'sure-thing', name: 'Sure Thing', coords: [0.2, 0.2] as [number, number], certainty: 'certain' as const },
      { id: 'iffy-thing', name: 'Iffy Thing', coords: [0.8, 0.8] as [number, number], certainty: 'speculative' as const },
    ];

    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'certainty-plate', places, title: 'Certainty Plate' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    const surePin = container.querySelector('[data-place-id="sure-thing"]') as SVGElement;
    const iffyPin = container.querySelector('[data-place-id="iffy-thing"]') as SVGElement;
    const iffyLabel = container.querySelector('[data-label-for="iffy-thing"]') as SVGElement;
    expect(surePin).toBeTruthy();
    expect(iffyPin).toBeTruthy();
    expect(iffyLabel).toBeTruthy();
    expect(iffyPin.style.display).not.toBe('none');

    const speculativeToggle = getByRole('checkbox', { name: 'speculative' }) as HTMLInputElement;
    expect(speculativeToggle.checked).toBe(true);
    speculativeToggle.click();

    await waitFor(() => expect(iffyPin.style.display).toBe('none'));
    // The label goes with its pin -- never left floating with nothing to
    // point to.
    expect(iffyLabel.style.display).toBe('none');
    // A tier that's still checked is untouched.
    expect(surePin.style.display).not.toBe('none');
  });

  it('filters layers (and their labels) by the placeId certainty, the same way pins are filtered', async () => {
    // A layer carries its place as `placeId` on the plate object, not as
    // `data-place-id` on the SVG (that attribute is pins/dots only). Unticking
    // the place's certainty tier must hide the layer group and its label the
    // same way it hides pins today (`style.display = 'none'`).
    mockFetchPlate.mockResolvedValue({
      id: 'layer-certainty-plate',
      title: 'Layer Certainty Plate',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [
        {
          id: 'river-satnioeis',
          kind: 'river',
          placeId: 'satnioeis',
          label: 'Satnioeis',
          path: [
            [0.2, 0.2],
            [0.8, 0.8],
          ],
        },
      ],
    });

    const places = [
      { id: 'satnioeis', name: 'Satnioeis', certainty: 'traditional' as const },
      { id: 'sure-thing', name: 'Sure Thing', coords: [0.5, 0.5] as [number, number], certainty: 'certain' as const },
    ];

    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'layer-certainty-plate', places, title: 'Layer Certainty Plate' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    const layerEl = container.querySelector('[data-layer-id="river-satnioeis"]') as SVGElement;
    const layerLabel = container.querySelector('[data-label-for="river-satnioeis"]') as SVGElement;
    const surePin = container.querySelector('[data-place-id="sure-thing"]') as SVGElement;
    expect(layerEl).toBeTruthy();
    expect(layerLabel).toBeTruthy();
    expect(layerEl.style.display).not.toBe('none');
    expect(layerLabel.style.display).not.toBe('none');

    const traditionalToggle = getByRole('checkbox', { name: 'traditional' }) as HTMLInputElement;
    expect(traditionalToggle.checked).toBe(true);
    traditionalToggle.click();

    await waitFor(() => expect(layerEl.style.display).toBe('none'));
    expect(layerLabel.style.display).toBe('none');
    expect(surePin.style.display).not.toBe('none');
  });

  it('re-showing a certainty tier restores an uncategorized layer, not a categorized layer still off', async () => {
    // applyLayerVisibility only resets display on relief/river/coast, so a
    // tumulus (or region/wall/…) hidden by certainty would stay display:none
    // forever unless the certainty pass itself restores it. A river hidden
    // by its category toggle must stay hidden even when certainty releases it.
    mockFetchPlate.mockResolvedValue({
      id: 'uncategorized-certainty-plate',
      title: 'Uncategorized Certainty Plate',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [
        {
          id: 'tomb-of-ilos',
          kind: 'tumulus',
          placeId: 'ilos',
          label: 'Tomb of Ilos',
          path: [[0.5, 0.5]],
        },
        {
          id: 'river-satnioeis',
          kind: 'river',
          placeId: 'satnioeis',
          label: 'Satnioeis',
          path: [
            [0.2, 0.2],
            [0.8, 0.8],
          ],
        },
      ],
    });

    const places = [
      { id: 'ilos', name: 'Tomb of Ilos', certainty: 'traditional' as const },
      { id: 'satnioeis', name: 'Satnioeis', certainty: 'traditional' as const },
    ];

    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'uncategorized-certainty-plate', places, title: 'Uncategorized Certainty Plate' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    const tumulusEl = container.querySelector('[data-layer-id="tomb-of-ilos"]') as SVGElement;
    const tumulusLabel = container.querySelector('[data-label-for="tomb-of-ilos"]') as SVGElement;
    const riverEl = container.querySelector('[data-layer-id="river-satnioeis"]') as SVGElement;
    expect(tumulusEl).toBeTruthy();
    expect(tumulusLabel).toBeTruthy();
    expect(riverEl).toBeTruthy();
    expect(tumulusEl.style.display).not.toBe('none');
    expect(tumulusLabel.style.display).not.toBe('none');
    expect(riverEl.style.display).not.toBe('none');

    const riversToggle = getByRole('checkbox', { name: /show rivers/i }) as HTMLInputElement;
    expect(riversToggle.checked).toBe(true);
    riversToggle.click();
    await waitFor(() => expect(riverEl.style.display).toBe('none'));
    expect(tumulusEl.style.display).not.toBe('none');

    const traditionalToggle = getByRole('checkbox', { name: 'traditional' }) as HTMLInputElement;
    expect(traditionalToggle.checked).toBe(true);
    traditionalToggle.click();

    await waitFor(() => expect(tumulusEl.style.display).toBe('none'));
    expect(tumulusLabel.style.display).toBe('none');
    expect(riverEl.style.display).toBe('none');

    traditionalToggle.click();

    await waitFor(() => expect(tumulusEl.style.display).toBe(''));
    expect(tumulusLabel.style.display).toBe('');
    expect(riverEl.style.display).toBe('none');
  });

  it('shows no certainty filter for the Shield of Achilles (it takes no places at all)', async () => {
    const shieldRaw = JSON.parse(
      readFileSync(path.resolve(process.cwd(), '../apparatus/plates/shield-of-achilles.json'), 'utf-8'),
    );
    mockFetchPlate.mockResolvedValue(shieldRaw);

    const { container } = render(PlatePanel, {
      props: { plateId: 'shield-of-achilles', title: 'The Shield of Achilles' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());
    expect(container.querySelector('.pp-certainty-filter')).toBeNull();
  });

  it('shows off-canvas places as a list distinct from unlocated ones (renderPlate\'s three buckets)', async () => {
    mockFetchPlate.mockResolvedValue({
      id: 'test-plate',
      title: 'Test Plate',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [],
    });

    const places = [
      // Projects to [50, 40] -- inside the 100x80 canvas.
      { id: 'located', name: 'Located Place', coords: [0.5, 0.5] as [number, number], certainty: 'certain' as const },
      // Projects to [410, 40] -- a real, defensible position, but off this
      // plate's own frame (renderPlate's `offCanvas` bucket).
      { id: 'off-canvas-place', name: 'Off-Canvas Place', coords: [0.5, 5] as [number, number], certainty: 'traditional' as const },
      // No coords at all -- no defensible position on any sheet.
      { id: 'no-position', name: 'No Position Place', certainty: 'speculative' as const },
    ];

    const { container, getByText } = render(PlatePanel, {
      props: { plateId: 'test-plate', places, title: 'Test Plate' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    // Located: a pin, not in either honesty list.
    expect(container.querySelector('[data-place-id="located"]')).toBeTruthy();

    // Off-canvas: its own list, worded as "look elsewhere," not "unknown."
    const offCanvasSection = container.querySelector('.pp-offcanvas');
    expect(offCanvasSection).toBeTruthy();
    expect(offCanvasSection?.querySelector('h2')?.textContent).toMatch(/Off this sheet \(1\)/);
    expect(getByText('Off-Canvas Place')).toBeTruthy();
    expect(offCanvasSection?.textContent).not.toMatch(/no defensible position/i);

    // Unlocated: the pre-existing "named, not drawn" list, captioned as
    // genuinely unknown -- and it must NOT contain the off-canvas place.
    const unlocatedSections = container.querySelectorAll('.pp-unlocated');
    const namedNotDrawn = Array.from(unlocatedSections).find((el) => /Named, not drawn/.test(el.querySelector('h2')?.textContent ?? ''));
    expect(namedNotDrawn).toBeTruthy();
    expect(namedNotDrawn?.textContent).toMatch(/no defensible position/i);
    expect(getByText('No Position Place')).toBeTruthy();
    expect(namedNotDrawn?.textContent).not.toMatch(/Off-Canvas Place/);
  });

  it('shows a place carried only by a layer\'s geometry as "drawn as part of the map," not "named, not drawn" (Problem 2)', async () => {
    mockFetchPlate.mockResolvedValue({
      id: 'citadel-like-plate',
      title: 'Citadel-Like Plate',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [
        {
          id: 'wall-circuit',
          kind: 'wall',
          placeId: 'wall-of-troy',
          trace: [[0.1, 0.1], [0.2, 0.2]],
        },
      ],
    });

    const places = [
      // No coords/plateAnchors of its own -- its only defensible position on
      // this plate is the wall-circuit layer's own geometry.
      { id: 'wall-of-troy', name: 'The wall of Troy', certainty: 'certain' as const },
      // No coords, and no layer names it either -- genuinely unlocated.
      { id: 'no-position', name: 'No Position Place', certainty: 'speculative' as const },
    ];

    const { container, getByText } = render(PlatePanel, {
      props: { plateId: 'citadel-like-plate', places, title: 'Citadel-Like Plate' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    // Never pinned.
    expect(container.querySelector('[data-place-id="wall-of-troy"]')).toBeNull();
    // Its own list, distinct from "named, not drawn."
    const drawnByLayerSection = container.querySelector('.pp-drawn-by-layer');
    expect(drawnByLayerSection).toBeTruthy();
    expect(drawnByLayerSection?.querySelector('h2')?.textContent).toMatch(/Drawn as part of the map \(1\)/);
    expect(getByText('The wall of Troy')).toBeTruthy();

    // "Named, not drawn" keeps only the genuinely unlocated place.
    const unlocatedSections = container.querySelectorAll('.pp-unlocated');
    const namedNotDrawn = Array.from(unlocatedSections).find((el) => /Named, not drawn/.test(el.querySelector('h2')?.textContent ?? ''));
    expect(namedNotDrawn).toBeTruthy();
    expect(getByText('No Position Place')).toBeTruthy();
    expect(namedNotDrawn?.textContent).not.toMatch(/wall of Troy/);
  });

  it('tolerates a hostile layer id (validator-accepted, selector-breaking) in the layer toggle', async () => {
    // A validator-accepted plate/layer id is not a trusted literal: `x"]`
    // interpolated straight into `[data-feature-id="x"]"]` breaks the
    // attribute-value quoting and used to throw a DOMException on toggle
    // (finding 8, 2026-07-28). This id is otherwise a completely ordinary
    // layer -- the fix must not just avoid a crash, it must still actually
    // toggle the right element.
    const hostileId = 'x"]';
    mockFetchPlate.mockResolvedValue({
      id: 'hostile-plate',
      title: 'Hostile Plate',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [
        {
          id: hostileId,
          kind: 'coast',
          default: 'on',
          rings: [[[0, 0], [1, 1]]],
        },
      ],
    });

    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'hostile-plate', places: [], title: 'Hostile Plate' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    const targetEl = container.querySelector(`[data-feature-id]`) as SVGElement;
    expect(targetEl.dataset.featureId).toBe(hostileId);
    expect(targetEl.style.display).not.toBe('none');

    const toggle = getByRole('checkbox') as HTMLInputElement;
    expect(() => toggle.click()).not.toThrow();
    await waitFor(() => expect(targetEl.style.display).toBe('none'));

    toggle.click();
    await waitFor(() => expect(targetEl.style.display).not.toBe('none'));
  });

  it('renders the Shield of Achilles (schematic bands) via the real apparatus file, all 10 bands', async () => {
    // import.meta.url resolves relative URLs against Vite's HTTP base under
    // vitest, not the filesystem (see CLAUDE.md's shared/ vitest gotcha,
    // 2026-07-27) -- process.cwd() is this package's own dir (app/) when run
    // via `npx vitest run` here, same fix as that gotcha describes.
    const shieldRaw = JSON.parse(
      readFileSync(path.resolve(process.cwd(), '../apparatus/plates/shield-of-achilles.json'), 'utf-8'),
    );
    mockFetchPlate.mockResolvedValue(shieldRaw);

    const { container } = render(PlatePanel, {
      props: { plateId: 'shield-of-achilles', title: 'The Shield of Achilles' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    expect(container.querySelectorAll('[data-band-id]').length).toBe(10);
    expect(container.querySelector('svg')?.getAttribute('aria-label')).toBe('The Shield of Achilles');
    // The shield renderer takes no places -- no layer toggles, no unlocated list.
    expect(container.querySelector('.pp-toggles')).toBeNull();
    expect(container.querySelector('.pp-unlocated')).toBeNull();
  });

  it('the "Show shoreline" category toggle hides a layer\'s auxiliaries too (real trojan-plain-schematic.json: shore-bronze -> shore-bronze-band)', async () => {
    // shore-bronze is a `coast` layer drawn `style: "approximate"` -- besides
    // its own `data-feature-id="shore-bronze"` line, plate.ts also emits a
    // separate `data-feature-id="shore-bronze-band"` element (the reconstructed
    // shore's blurred halo). Both must carry `data-layer-id="shore-bronze"`
    // (plate.ts, renderLayer) so the category toggle below -- which matches
    // on data-layer-id, not data-feature-id -- hides both together. Before
    // that fix (2026-07-28), an exact data-feature-id match left the band lit
    // on the sheet after its own layer was switched off; the debug per-layer
    // checkbox this test used to drive is gone (2026-07-30, replaced by
    // exactly three category toggles), but the underlying data-layer-id
    // matching this guards is unchanged and still worth pinning down.
    const raw = JSON.parse(
      readFileSync(path.resolve(process.cwd(), '../apparatus/plates/trojan-plain-schematic.json'), 'utf-8'),
    );
    mockFetchPlate.mockResolvedValue(raw);

    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'trojan-plain-schematic', title: 'The Trojan Plain' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    const baseEl = container.querySelector('[data-feature-id="shore-bronze"]') as SVGElement;
    const bandEl = container.querySelector('[data-feature-id="shore-bronze-band"]') as SVGElement;
    expect(baseEl).toBeTruthy();
    expect(bandEl).toBeTruthy();
    expect(baseEl.style.display).not.toBe('none');
    expect(bandEl.style.display).not.toBe('none');

    const toggle = getByRole('checkbox', { name: /show shoreline/i }) as HTMLInputElement;
    expect(toggle.checked).toBe(true);
    toggle.click();

    await waitFor(() => expect(baseEl.style.display).toBe('none'));
    expect(bandEl.style.display).toBe('none');
  });

  it('the "Show relief" category toggle hides every relief layer together (real troad.json), including ids that collide by prefix, and leaves rivers alone', async () => {
    // troad.json's own layer ids collide by prefix: "relief-ida" is a prefix
    // of "relief-ida-north-spurs", "relief-ida-800" and "relief-ida-1200" --
    // four DISTINCT authored layers, all `kind: "relief"`. Under the new
    // three-category toggle (2026-07-30) they share ONE checkbox and are
    // meant to hide together; what must NOT happen is a broken match (e.g. a
    // startsWith on the id, or a selector built from the raw id string)
    // catching some and missing others, or bleeding into a different
    // category (river-scamander, `kind: "river"`) that was never asked for.
    const raw = JSON.parse(readFileSync(path.resolve(process.cwd(), '../apparatus/plates/troad.json'), 'utf-8'));
    mockFetchPlate.mockResolvedValue(raw);

    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'troad', title: 'The Troad' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    const idaEl = container.querySelector('[data-feature-id="relief-ida"]') as SVGElement;
    const northSpursEl = container.querySelector('[data-feature-id="relief-ida-north-spurs"]') as SVGElement;
    const el800 = container.querySelector('[data-feature-id="relief-ida-800"]') as SVGElement;
    const el1200 = container.querySelector('[data-feature-id="relief-ida-1200"]') as SVGElement;
    const riverEl = container.querySelector('[data-feature-id="river-scamander"]') as SVGElement;
    expect(idaEl).toBeTruthy();
    expect(northSpursEl).toBeTruthy();
    expect(el800).toBeTruthy();
    expect(el1200).toBeTruthy();
    expect(riverEl).toBeTruthy();

    const toggle = getByRole('checkbox', { name: /show relief/i }) as HTMLInputElement;
    expect(toggle.checked).toBe(true);
    toggle.click();

    await waitFor(() => expect(idaEl.style.display).toBe('none'));
    expect(northSpursEl.style.display).toBe('none');
    expect(el800.style.display).toBe('none');
    expect(el1200.style.display).toBe('none');
    // A different category (rivers) is untouched by the relief toggle.
    expect(riverEl.style.display).not.toBe('none');
  });

  it('a layer outside the three toggle categories (region/wall) has no checkbox and is never hidden by one', async () => {
    // A synthetic fixture, not a real apparatus/plates/*.json file: the
    // citadel sheet this scenario originally exercised (troy-citadel.json)
    // is a live drawing target of a concurrent session as of this writing
    // (2026-07-30, CLAUDE.md's "two sessions, one checkout" gotcha -- its
    // layer set is being rewritten in place) and is unsafe ground for a test
    // to depend on. `region` and `wall` are neither relief, river, nor coast,
    // so neither gets a checkbox under the new three-category scheme; the
    // old debug panel's `default: "on"|"off"` field no longer drives
    // visibility at all.
    mockFetchPlate.mockResolvedValue({
      id: 'category-scope-plate',
      title: 'Category Scope Plate',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [
        { id: 'lower-city', kind: 'region', default: 'on', polygon: [[0.1, 0.1], [0.4, 0.1], [0.4, 0.4], [0.1, 0.4]] },
        { id: 'lower-city-ditch', kind: 'wall', default: 'on', trace: [[0.1, 0.1], [0.4, 0.4]] },
        { id: 'a-relief-layer', kind: 'relief', default: 'on', polygon: [[0.5, 0.5], [0.9, 0.5], [0.9, 0.9]] },
      ],
    });

    const { container, getByRole, queryByRole } = render(PlatePanel, {
      props: { plateId: 'category-scope-plate', title: 'Category Scope Plate' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

    const cityEl = container.querySelector('[data-layer-id="lower-city"]') as SVGElement;
    const ditchEl = container.querySelector('[data-layer-id="lower-city-ditch"]') as SVGElement;
    expect(cityEl).toBeTruthy();
    expect(ditchEl).toBeTruthy();

    // No per-layer checkbox for either -- and no "rivers" or "shoreline"
    // checkbox at all, since this plate authors neither kind.
    expect(queryByRole('checkbox', { name: /lower city/i })).toBeNull();
    expect(queryByRole('checkbox', { name: /show rivers/i })).toBeNull();
    expect(queryByRole('checkbox', { name: /show shoreline/i })).toBeNull();

    const reliefEl = container.querySelector('[data-layer-id="a-relief-layer"]') as SVGElement;
    expect(reliefEl).toBeTruthy();
    expect(reliefEl.style.display).not.toBe('none');

    const reliefToggle = getByRole('checkbox', { name: /show relief/i }) as HTMLInputElement;
    reliefToggle.click();

    await waitFor(() => expect(reliefEl.style.display).toBe('none'));
    expect(cityEl.style.display).not.toBe('none');
    expect(ditchEl.style.display).not.toBe('none');
  });

  it('focusIds (Chart Room postcard click-through, part F) frames the camera on a place, producing a non-identity transform clamped within the component\'s own CAM_MIN_K/CAM_MAX_K bounds', async () => {
    mockFetchPlate.mockResolvedValue({
      id: 'focus-plate',
      title: 'Focus Plate',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [39.86, 26.12, 40.02, 26.36],
      size: [400, 300],
      layers: [],
    });

    const places = [
      { id: 'a', name: 'Place A', coords: [39.9, 26.15] as [number, number], certainty: 'certain' as const },
      { id: 'b', name: 'Place B', coords: [39.98, 26.33] as [number, number], certainty: 'certain' as const },
    ];

    const { container } = render(PlatePanel, {
      props: { plateId: 'focus-plate', places, title: 'Focus Plate', focusIds: ['a'] },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());
    const cameraG = container.querySelector('.pp-camera') as SVGGElement;
    expect(cameraG).toBeTruthy();
    const transform = cameraG.getAttribute('transform') ?? '';
    expect(transform).not.toBe('translate(0 0) scale(1)');
    const match = transform.match(/translate\(([-\d.]+) ([-\d.]+)\) scale\(([\d.]+)\)/);
    expect(match).not.toBeNull();
    const k = Number(match![3]);
    // clampCamera's own bounds (PlatePanel.svelte: CAM_MIN_K..CAM_MAX_K, 1..8).
    expect(k).toBeGreaterThanOrEqual(1);
    expect(k).toBeLessThanOrEqual(8);
  });

  // GPT-6-Sol review finding 1: setupCamera moved every child of the sheet's
  // clip group into the pannable camera except the legend, so a margin inset,
  // the scene key and the feature key (sheet furniture, drawn in the margin)
  // panned and zoomed with the map. They must stay fixed beside the legend.
  it('keeps the margin inset, scene key and feature key outside the pannable camera group', async () => {
    mockFetchPlate.mockResolvedValue({
      id: 'furniture-plate',
      title: 'Furniture Plate',
      kind: 'schematic',
      status: 'draft',
      bbox: [0, 0, 1, 1],
      size: [500, 300],
      marginRight: 200,
      layers: [
        {
          id: 'locator',
          kind: 'region',
          style: 'inset',
          label: 'Locator',
          frame: [320, 20, 160, 120],
          polygon: [[0.25, 0.25], [0.75, 0.25], [0.75, 0.75], [0.25, 0.75]],
        },
        { id: 'ridge', kind: 'region', label: 'Ridge', polygon: [[0.1, 0.1], [0.4, 0.1], [0.4, 0.4], [0.1, 0.4]] },
      ],
      sceneKey: [{ letter: 'A', title: 'Inner box', ref: 'Il. 1.1', layerId: 'locator' }],
    });
    const { container } = render(PlatePanel, {
      props: { plateId: 'furniture-plate', places: [], title: 'Furniture Plate' },
    });
    await waitFor(() => expect(container.querySelector('.pp-camera')).toBeTruthy());
    const camera = container.querySelector('.pp-camera') as SVGGElement;

    // Map content is inside the camera...
    expect(camera.querySelector('[data-layer-id="ridge"]')).not.toBeNull();
    // ...the sheet's margin furniture is not, but is still on the sheet.
    for (const selector of ['[data-layer-id="locator"]', '.plate-scene-key', '.plate-feature-key', '.plate-legend']) {
      expect(camera.querySelector(selector), `${selector} must not pan with the map`).toBeNull();
    }
    expect(container.querySelector('[data-layer-id="locator"]')).not.toBeNull();
    expect(container.querySelector('.plate-scene-key')).not.toBeNull();
    expect(container.querySelector('.plate-legend')).not.toBeNull();
  });

  // GPT-6-Sol review finding 2: a focus id naming a "Later tradition and
  // survey" site left the camera on the whole sheet, because computeCamera
  // knew nothing of layer groups. Loading with such a focus now switches the
  // group on (the site would otherwise be framed but not drawn) and frames it.
  it('a focus id inside a default-off layer group switches the group on and frames the site', async () => {
    mockFetchPlate.mockResolvedValue(
      JSON.parse(readFileSync(path.resolve(process.cwd(), '../apparatus/plates/trojan-plain-schematic.json'), 'utf-8')),
    );
    const places = JSON.parse(
      readFileSync(path.resolve(process.cwd(), '../apparatus/places.json'), 'utf-8'),
    ).places;
    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'trojan-plain-schematic', places, title: 'Plain', focusIds: ['kum-tepe'] },
    });
    await waitFor(() => expect(container.querySelector('.pp-camera')).toBeTruthy());
    const toggle = getByRole('checkbox', { name: 'Show later tradition and survey' }) as HTMLInputElement;
    await waitFor(() => expect(toggle.checked).toBe(true));
    await waitFor(() => expect(container.querySelector('[data-place-id="kum-tepe"]')).toBeTruthy());
    const camera = container.querySelector('.pp-camera') as SVGGElement;
    await waitFor(() => expect(camera.getAttribute('transform')).not.toBe('translate(0 0) scale(1)'));
  });

  // GPT-6-Sol review: the switch-on matched only a group's placeIds and layerIds,
  // but the renderer also hides the `placeId` a grouped LAYER carries.
  it('a focus id that is the placeId of a grouped layer switches the default-off group on', async () => {
    mockFetchPlate.mockResolvedValue({
      id: 'group-layer-place',
      title: 'Group Layer Place',
      kind: 'geographic',
      status: 'draft',
      bbox: [0, 0, 1, 1],
      size: [200, 160],
      layers: [
        { id: 'cut', kind: 'region', placeId: 'cut-place', label: 'The cut', fill: 'none', polygon: [[0.1, 0.6], [0.1, 0.8], [0.2, 0.8], [0.2, 0.6]] },
      ],
      layerGroups: [{ id: 'later', title: 'Later tradition and survey', default: 'off', placeIds: [], layerIds: ['cut'] }],
    });
    const places = [
      { id: 'cut-place', name: 'Cut', coords: [0.15, 0.7] as [number, number], certainty: 'traditional' as const, tradition: 'Named so by a traveler' },
    ];
    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'group-layer-place', places, title: 'Group Layer Place', focusIds: ['cut-place'] },
    });
    await waitFor(() => expect(container.querySelector('.pp-camera')).toBeTruthy());
    const toggle = getByRole('checkbox', { name: 'Show later tradition and survey' }) as HTMLInputElement;
    await waitFor(() => expect(toggle.checked).toBe(true));
  });

  it('an empty focusIds (the default) leaves the identity camera', async () => {
    mockFetchPlate.mockResolvedValue({
      id: 'focus-plate-2',
      title: 'Focus Plate 2',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [],
    });

    const places = [{ id: 'a', name: 'Place A', coords: [0.5, 0.5] as [number, number], certainty: 'certain' as const }];

    const { container } = render(PlatePanel, {
      // focusIds omitted -- exercises the `export let focusIds: string[] = []` default.
      props: { plateId: 'focus-plate-2', places, title: 'Focus Plate 2' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());
    const cameraG = container.querySelector('.pp-camera') as SVGGElement;
    expect(cameraG.getAttribute('transform')).toBe('translate(0 0) scale(1)');
  });

  it('degrades gracefully, not a crash or an empty box, when the plate file does not exist yet', async () => {
    mockFetchPlate.mockResolvedValue(null);

    const { getByText, container } = render(PlatePanel, {
      props: { plateId: 'troy-citadel', title: 'The Troy Citadel' },
    });

    await waitFor(() => expect(getByText(/hasn't been drawn yet/i)).toBeTruthy());
    expect(container.querySelector('svg')).toBeNull();
  });

  // Tier-2 labels (stage 5a, 2026-09-02): a schematic sheet's minor names
  // (Plate/PlatePlace.labelTier 2, plate.ts's plate-label-tier2/plate-
  // leader-tier2 classes) are clutter at the panel's default zoom and only
  // earn their place once the reader is actually zoomed in close. setupCamera
  // toggles `.plate-zoomed` on the injected <svg> itself, gating a CSS rule
  // (component style block) — same threshold (camK >= 2.5) and same
  // mechanism (a class on the SVG root) as Reader.svelte's Chart Room
  // postcard, so the two surfaces read as one behaviour, not two.
  it('toggles .plate-zoomed on the svg root at camK >= 2.5, tracking the zoom-in button', async () => {
    // happy-dom implements SVGGraphicsElement.getScreenCTM but not the
    // SVGPoint.matrixTransform the click handler's cursor-anchored zoom math
    // (zoomBy -> screenToWorld) needs — stubbed to null so screenToWorld
    // takes its own "no real geometry yet" fallback (zoom factor applied,
    // pan unchanged), the same degraded path a real browser takes on an
    // SVG that hasn't been laid out. restoreMocks (vitest.config.ts) undoes
    // this after the test.
    vi.spyOn(SVGGraphicsElement.prototype, 'getScreenCTM').mockReturnValue(null);
    mockFetchPlate.mockResolvedValue({
      id: 'tier-plate',
      title: 'Tier Plate',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [],
    });

    const places = [
      { id: 'major', name: 'Major Place', coords: [0.3, 0.3] as [number, number], certainty: 'certain' as const },
      { id: 'minor', name: 'Minor Place', coords: [0.7, 0.7] as [number, number], certainty: 'certain' as const, labelTier: 2 as const },
    ];

    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'tier-plate', places, title: 'Tier Plate' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());
    const svg = container.querySelector('svg') as SVGSVGElement;

    // Precondition: the fixture actually drew a tier-2 label — a fixture
    // that drew nothing would make the rest of this test meaningless.
    const tier2Label = container.querySelector('[data-label-for="minor"].plate-label') as SVGElement;
    expect(tier2Label).toBeTruthy();
    expect(tier2Label).toHaveClass('plate-label-tier2');

    expect(svg).not.toHaveClass('plate-zoomed');

    const zoomIn = getByRole('button', { name: /zoom in/i });
    // ZOOM_STEP is 1.25 (component const); 1.25^5 ≈ 3.05 clears the 2.5
    // threshold from CAM_MIN_K (1).
    for (let i = 0; i < 5; i++) zoomIn.click();

    await waitFor(() => expect(svg).toHaveClass('plate-zoomed'));
  });

  it('zooms back out below 2.5 and drops .plate-zoomed again', async () => {
    vi.spyOn(SVGGraphicsElement.prototype, 'getScreenCTM').mockReturnValue(null);
    mockFetchPlate.mockResolvedValue({
      id: 'tier-plate-2',
      title: 'Tier Plate 2',
      kind: 'geographic',
      status: 'reviewed',
      bbox: [0, 0, 1, 1],
      size: [100, 80],
      layers: [],
    });

    const { container, getByRole } = render(PlatePanel, {
      props: { plateId: 'tier-plate-2', title: 'Tier Plate 2' },
    });

    await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());
    const svg = container.querySelector('svg') as SVGSVGElement;

    const zoomIn = getByRole('button', { name: /zoom in/i });
    for (let i = 0; i < 5; i++) zoomIn.click();
    await waitFor(() => expect(svg).toHaveClass('plate-zoomed'));

    const zoomOut = getByRole('button', { name: /zoom out/i });
    for (let i = 0; i < 5; i++) zoomOut.click();
    await waitFor(() => expect(svg).not.toHaveClass('plate-zoomed'));
  });

  // Numbered feature key (stage 5c, part 2): the badge <-> key-row hover/
  // focus wiring added to setupCamera/applyCertaintyVisibility. A minimal
  // geographic fixture (marginRight > 0, one featureKey group of two
  // coords-anchored places) is enough to exercise it -- the renderer's own
  // badge placement/collision logic is shared/lib/plate.ts's job and is
  // covered there (plate.test.ts's E1-E6, E9).
  describe('featureKey: badge <-> key-row hover/focus', () => {
    const featureKeyPlate = {
      id: 'feature-key-plate',
      title: 'Feature Key Plate',
      kind: 'geographic' as const,
      status: 'reviewed' as const,
      bbox: [0, 0, 1, 1] as [number, number, number, number],
      size: [200, 150] as [number, number],
      marginRight: 60,
      featureKey: [
        {
          title: 'Group One',
          items: [
            { placeId: 'alpha', label: 'Alpha place' },
            { placeId: 'beta', label: 'Beta place' },
          ],
        },
      ],
      layers: [],
    };
    const places = [
      { id: 'alpha', name: 'Alpha Place Full Name', coords: [0.2, 0.2] as [number, number], certainty: 'certain' as const },
      { id: 'beta', name: 'Beta Place Full Name', coords: [0.8, 0.8] as [number, number], certainty: 'speculative' as const },
    ];

    it('badge DOM order equals key order, and every badge is a tab stop', async () => {
      mockFetchPlate.mockResolvedValue(featureKeyPlate);
      const { container } = render(PlatePanel, {
        props: { plateId: 'feature-key-plate', places, title: 'Feature Key Plate' },
      });
      await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

      const badges = Array.from(container.querySelectorAll<SVGGElement>('.plate-key-badge'));
      expect(badges.length).toBe(2);
      expect(badges.map((b) => b.dataset.keyN)).toEqual(['1', '2']);
      expect(badges.every((b) => b.getAttribute('tabindex') === '0')).toBe(true);
    });

    it('shows a tooltip with the full name + certainty tier on mouseenter and on focus, and Escape hides it', async () => {
      mockFetchPlate.mockResolvedValue(featureKeyPlate);
      const { container } = render(PlatePanel, {
        props: { plateId: 'feature-key-plate', places, title: 'Feature Key Plate' },
      });
      await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

      const badge1 = container.querySelector<SVGGElement>('.plate-key-badge[data-key-n="1"]');
      expect(badge1).toBeTruthy();
      expect(container.querySelector('.pp-tip')).toBeNull();

      await fireEvent.mouseEnter(badge1!);
      await waitFor(() => expect(container.querySelector('.pp-tip')).toBeTruthy());
      const tipText = container.querySelector('.pp-tip')?.textContent ?? '';
      expect(tipText).toContain('Alpha Place Full Name');
      expect(tipText).toContain('certain');

      await fireEvent.mouseLeave(badge1!);
      await waitFor(() => expect(container.querySelector('.pp-tip')).toBeNull());

      await fireEvent.focusIn(badge1!);
      await waitFor(() => expect(container.querySelector('.pp-tip')).toBeTruthy());

      const mapDiv = container.querySelector('.pp-map') as Element;
      await fireEvent.keyDown(mapDiv, { key: 'Escape' });
      await waitFor(() => expect(container.querySelector('.pp-tip')).toBeNull());
    });

    it('counter-scales numbered badges under zoom the same way labels are counter-scaled', async () => {
      vi.spyOn(SVGGraphicsElement.prototype, 'getScreenCTM').mockReturnValue(null);
      mockFetchPlate.mockResolvedValue(featureKeyPlate);
      const { container, getByRole } = render(PlatePanel, {
        props: { plateId: 'feature-key-plate', places, title: 'Feature Key Plate' },
      });
      await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

      const badge = container.querySelector('.plate-key-badge');
      expect(badge).toBeTruthy();
      const badgeWrapper = badge!.parentElement;
      expect(badgeWrapper).toBeTruthy();
      expect(badgeWrapper).toHaveClass('pp-label-descale');
      // Identity camera: no counter-scale yet.
      expect(badgeWrapper!.getAttribute('transform') ?? '').toBe('');

      const zoomIn = getByRole('button', { name: /zoom in/i });
      zoomIn.click(); // ZOOM_STEP 1.25 → inv = 0.8

      // Pivot-then-scale-then-unpivot keeps the disc seated on the same
      // anchor while undoing the camera scale, matching .plate-label.
      await waitFor(() =>
        expect(badgeWrapper!.getAttribute('transform') ?? '')
          .toMatch(/translate\([^)]+\) scale\(0\.8\) translate\([^)]+\)/),
      );
      const labelWrapper = Array.from(container.querySelectorAll<SVGGElement>('.pp-label-descale'))
        .find((el) => !el.querySelector('.plate-key-badge'));
      if (labelWrapper) {
        expect(labelWrapper.getAttribute('transform') ?? '').toMatch(/scale\(0\.8\)/);
      }
    });

    it('key rows are keyboard-focusable and focusing one highlights the matching badge the same way hover does', async () => {
      mockFetchPlate.mockResolvedValue(featureKeyPlate);
      const { container } = render(PlatePanel, {
        props: { plateId: 'feature-key-plate', places, title: 'Feature Key Plate' },
      });
      // A plate with a margin band sets its key as HTML beside the map.
      await waitFor(() => expect(container.querySelector('.pp-placekey .plate-key-row')).toBeTruthy());

      const row = container.querySelector<HTMLElement>('.pp-placekey .plate-key-row[data-key-n="1"]');
      const badge1 = container.querySelector<SVGGElement>('.plate-key-badge[data-key-n="1"]');
      expect(row).toBeTruthy();
      expect(badge1).toBeTruthy();
      expect(row?.getAttribute('tabindex')).toBe('0');
      expect(badge1).not.toHaveClass('plate-key-active');

      await fireEvent.focusIn(row!);
      await waitFor(() => expect(badge1).toHaveClass('plate-key-active'));
      expect(row).toHaveClass('plate-key-active');

      await fireEvent.focusOut(row!);
      await waitFor(() => expect(badge1).not.toHaveClass('plate-key-active'));
      expect(row).not.toHaveClass('plate-key-active');
    });

    it('hovering a key row highlights the matching badge (reverse direction)', async () => {
      mockFetchPlate.mockResolvedValue(featureKeyPlate);
      const { container } = render(PlatePanel, {
        props: { plateId: 'feature-key-plate', places, title: 'Feature Key Plate' },
      });
      await waitFor(() => expect(container.querySelector('.pp-placekey .plate-key-row')).toBeTruthy());

      const row = container.querySelector<HTMLElement>('.pp-placekey .plate-key-row[data-key-n="1"]');
      const badge1 = container.querySelector<SVGGElement>('.plate-key-badge[data-key-n="1"]');
      expect(row).toBeTruthy();
      expect(badge1).toBeTruthy();
      expect(badge1).not.toHaveClass('plate-key-active');

      await fireEvent.mouseEnter(row!);
      await waitFor(() => expect(badge1).toHaveClass('plate-key-active'));
      expect(container.querySelector('.pp-tip')?.textContent).toContain('Alpha Place Full Name');

      await fireEvent.mouseLeave(row!);
      await waitFor(() => expect(badge1).not.toHaveClass('plate-key-active'));
    });

    it('a hidden certainty tier hides its key row too, leaving a visible tier\'s row alone', async () => {
      mockFetchPlate.mockResolvedValue(featureKeyPlate);
      const { container, getByRole } = render(PlatePanel, {
        props: { plateId: 'feature-key-plate', places, title: 'Feature Key Plate' },
      });
      await waitFor(() => expect(container.querySelector('svg')).toBeTruthy());

      await waitFor(() => expect(container.querySelector('.pp-placekey .plate-key-row')).toBeTruthy());
      const betaRows = () => Array.from(container.querySelectorAll<HTMLElement | SVGElement>('.plate-key-row[data-key-n="2"]'));
      const alphaRows = () => Array.from(container.querySelectorAll<HTMLElement | SVGElement>('.plate-key-row[data-key-n="1"]'));
      expect(betaRows().length).toBeGreaterThan(0);
      betaRows().forEach((r) => expect(r.style.display).not.toBe('none'));

      const speculativeToggle = getByRole('checkbox', { name: 'speculative' }) as HTMLInputElement;
      expect(speculativeToggle.checked).toBe(true);
      speculativeToggle.click();

      await waitFor(() => betaRows().forEach((r) => expect(r.style.display).toBe('none')));
      alphaRows().forEach((r) => expect(r.style.display).not.toBe('none'));
    });
  });

  // 2026-09-03, stage 6 review (F3, MINOR): `$: load(plateId, places,
  // focusIds)` (~line 733) had no sequence check, so a slower earlier fetch
  // can still complete AFTER a newer one and paint the wrong plate. Not a
  // current click path (MapsPage mounts one instance per tab), but a trap
  // for any future caller that flips `plateId` on a live instance -- this
  // pins the fix (a generation counter bumped in `load`, stale completions
  // ignored). Plate A's fetch is deliberately resolved LAST, after B's.
  it('ignores a stale fetch completion: plateId moves on before the slower earlier fetch resolves', async () => {
    let resolveA: (value: unknown) => void = () => {};
    let resolveB: (value: unknown) => void = () => {};
    const pendingA = new Promise((resolve) => { resolveA = resolve; });
    const pendingB = new Promise((resolve) => { resolveB = resolve; });
    mockFetchPlate.mockImplementation((id: string) => (id === 'plate-a' ? pendingA : pendingB));

    const plateA = {
      id: 'plate-a', title: 'Plate A', kind: 'geographic', status: 'reviewed',
      bbox: [0, 0, 1, 1], size: [100, 80], layers: [],
    };
    const plateB = {
      id: 'plate-b', title: 'Plate B', kind: 'geographic', status: 'reviewed',
      bbox: [0, 0, 1, 1], size: [100, 80], layers: [],
    };

    const { container, rerender } = render(PlatePanel, {
      props: { plateId: 'plate-a', places: [], title: 'Plate A' },
    });

    // plateId moves to B while A's fetch is still in flight.
    await rerender({ plateId: 'plate-b', places: [], title: 'Plate B' });

    // B (the newer id) resolves first; assert it painted.
    resolveB(plateB);
    await waitFor(() => expect(container.querySelector('svg')?.getAttribute('aria-label')).toBe('Plate B'));

    // A (the older, slower id) resolves last. Its own generation is stale by
    // now -- give its .then() continuation a turn to run, then confirm it
    // did NOT overwrite B's render.
    resolveA(plateA);
    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(container.querySelector('svg')?.getAttribute('aria-label')).toBe('Plate B');
  });

  it('ignores a stale fetch REJECTION: the older fetch failing late must not paint an error over the newer plate', async () => {
    let rejectA: (reason: unknown) => void = () => {};
    let resolveB: (value: unknown) => void = () => {};
    const pendingA = new Promise((_resolve, reject) => { rejectA = reject; });
    const pendingB = new Promise((resolve) => { resolveB = resolve; });
    mockFetchPlate.mockImplementation((id: string) => (id === 'plate-a' ? pendingA : pendingB));

    const plateB = {
      id: 'plate-b', title: 'Plate B', kind: 'geographic', status: 'reviewed',
      bbox: [0, 0, 1, 1], size: [100, 80], layers: [],
    };

    const { container, rerender } = render(PlatePanel, {
      props: { plateId: 'plate-a', places: [], title: 'Plate A' },
    });
    await rerender({ plateId: 'plate-b', places: [], title: 'Plate B' });

    resolveB(plateB);
    await waitFor(() => expect(container.querySelector('svg')?.getAttribute('aria-label')).toBe('Plate B'));

    rejectA(new Error('plate-a fell over'));
    await new Promise((resolve) => setTimeout(resolve, 0));

    expect(container.querySelector('.pp-error')).toBeNull();
    expect(container.querySelector('svg')?.getAttribute('aria-label')).toBe('Plate B');
  });
});

// 2026-10-10: the schematic plain's two citadel panels (Pergamos, Ilios) are
// sheet furniture in the right margin -- about 100-240 px wide on a laptop,
// too small to read. Each gets an Enlarge button and a modal view built from
// the same rendered SVG. The zoom controls used to sit on the sheet's
// bottom-right corner, which is the Ilios panel's lower edge.
describe('PlatePanel: the schematic plain\'s citadel panels', () => {
  const PANELS = [
    { layerId: 'citadel-city-panel', name: 'Pergamos', featurePrefix: 'citadel-', speculativePin: 'great-tower-of-ilios' },
    { layerId: 'citadel-inset-panel', name: 'Ilios', featurePrefix: 'ilios-ground-', speculativePin: 'oak-of-zeus' },
  ];

  async function renderPlain(waitForEnlarge = true) {
    const raw = JSON.parse(
      readFileSync(path.resolve(process.cwd(), '../apparatus/plates/trojan-plain-schematic.json'), 'utf-8'),
    );
    mockFetchPlate.mockReset();
    mockFetchPlate.mockResolvedValue(raw);
    // The real gazetteer, so the sheet draws its pins, numeral badges and
    // leaders inside the panels, as it does on the live page.
    const places = JSON.parse(
      readFileSync(path.resolve(process.cwd(), '../apparatus/places.json'), 'utf-8'),
    ).places;
    const view = render(PlatePanel, {
      props: { plateId: 'trojan-plain-schematic', places, title: 'The Trojan Plain' },
    });
    await waitFor(() => expect(view.container.querySelector('svg')).toBeTruthy());
    // The inset maps are filled once the sheet is split.
    if (waitForEnlarge) await waitFor(() => expect(view.container.querySelectorAll('.pp-inset-svg').length).toBe(2));
    return { ...view, raw, places };
  }

  afterEach(() => {
    document.body.innerHTML = '';
  });

  // John, 2026-12-03: the margin band came off the map. The map shows the
  // face alone, so the zoom controls sit at the map's own corner.
  it('the map shows the map face alone, and the zoom controls sit over it', async () => {
    const { container, raw } = await renderPlain();
    const controls = container.querySelector('.pp-cam-controls') as HTMLElement;
    expect(controls).toBeTruthy();
    // HTML, outside the sheet's SVG and so outside every panel group.
    expect(controls.closest('svg')).toBeNull();
    expect(controls.closest('[data-layer-id]')).toBeNull();
    const vb = (container.querySelector('.pp-map > svg') as SVGSVGElement).getAttribute('viewBox')!.split(/\s+/).map(Number);
    expect(vb).toEqual([0, 0, raw.size[0] - raw.marginRight, raw.size[1]]);
    expect(parseFloat(controls.style.getPropertyValue('--pp-face-inset'))).toBe(0);
    // Keeps its accessible names.
    for (const name of ['Zoom out', 'Reset map view', 'Zoom in']) {
      expect(controls.querySelector(`button[aria-label="${name}"]`)).toBeTruthy();
    }
  });

  it('each panel has an Enlarge button named from its title in the plate data', async () => {
    const { getByRole, container } = await renderPlain();
    for (const p of PANELS) {
      const btn = getByRole('button', { name: `Enlarge ${p.name}` });
      expect(btn.tagName).toBe('BUTTON');
      // HTML control beside the map, not inside the sheet SVG: a click on it
      // must not start a map pan.
      expect(btn.closest('.pp-map')).toBeNull();
    }
    expect(container.querySelectorAll('.pp-panel-enlarge').length).toBe(2);
  });

  for (const p of PANELS) {
    it(`Enlarge ${p.name} opens a dialog named for the panel, with a clone of its ground and no duplicate ids`, async () => {
      const { getByRole, container } = await renderPlain();
      const btn = getByRole('button', { name: `Enlarge ${p.name}` }) as HTMLButtonElement;
      btn.focus();
      btn.click();

      const dialog = (await waitFor(() => {
        const d = container.querySelector('dialog[open]');
        expect(d).toBeTruthy();
        return d;
      })) as HTMLDialogElement;
      expect(dialog.getAttribute('aria-label')).toBe(p.name);
      expect(dialog.querySelector('svg')).toBeTruthy();
      // The panel's own frame and its ground are in the clone.
      expect(dialog.querySelector(`[data-layer-id="${p.layerId}"]`)).toBeTruthy();
      expect(dialog.querySelector(`[data-feature-id^="${p.featurePrefix}"]`)).toBeTruthy();
      // The clone is the panel alone: not the other panel, not the map face.
      const other = PANELS.find((q) => q !== p)!;
      expect(dialog.querySelector(`[data-layer-id="${other.layerId}"]`)).toBeNull();
      expect(dialog.querySelector('.plate-camera, .pp-camera')).toBeNull();

      // No id in the dialog repeats one outside it (or inside it), and every
      // reference in the clone resolves to an id inside the dialog.
      const outside = new Set<string>();
      container.querySelectorAll('[id]').forEach((el) => {
        if (!dialog.contains(el)) outside.add(el.id);
      });
      const inside = Array.from(dialog.querySelectorAll('[id]')).map((el) => el.id);
      expect(new Set(inside).size).toBe(inside.length);
      for (const id of inside) expect(outside.has(id)).toBe(false);
      const insideSet = new Set(inside);
      dialog.querySelectorAll('*').forEach((el) => {
        for (const attr of Array.from(el.attributes)) {
          for (const m of attr.value.matchAll(/url\(#([^)]+)\)/g)) expect(insideSet.has(m[1])).toBe(true);
          if ((attr.name === 'href' || attr.name === 'xlink:href') && attr.value.startsWith('#')) {
            expect(insideSet.has(attr.value.slice(1))).toBe(true);
          }
        }
      });
      // The panel's clipped ground kept its clip, now pointing at the copy.
      expect(dialog.querySelector('g[clip-path^="url(#"]')).toBeTruthy();

      // Close button closes it and focus goes back to the opener.
      const close = getByRole('button', { name: /close/i });
      expect(dialog.contains(close)).toBe(true);
      close.click();
      await waitFor(() => expect(container.querySelector('dialog[open]')).toBeNull());
      expect(document.activeElement).toBe(btn);
    });
  }

  // GPT-6-Sol review finding 1: the clone found a pin only through a <circle>,
  // so a speculative pin (an open square, a <rect>) was left out of the dialog
  // while its numeral badge stayed. Expected marks are read off the SHEET, by
  // where each sits relative to the panel frame, independent of the component.
  // The component moves each panel's pieces into its own inset map, so the
  // sheet is rendered here independently with the same renderer and options.
  function sheetMarksIn(raw: unknown, places: PlatePlace[], layerId: string) {
    const scratch = document.createElement('div');
    scratch.innerHTML = renderPlate(parsePlate(raw), places, { showLayerGroups: [], cameraGroup: true }).svg;
    const svg = scratch.querySelector('svg') as SVGSVGElement;
    const frame = svg.querySelector(`g[data-layer-id="${layerId}"] > rect.plate-layer-inset-panel`)!;
    const [fx, fy, fw, fh] = ['x', 'y', 'width', 'height'].map((a) => Number(frame.getAttribute(a)));
    const centre = (el: Element): [number, number] | null => {
      const c = el.querySelector('circle');
      if (c) return [Number(c.getAttribute('cx')), Number(c.getAttribute('cy'))];
      const r = el.querySelector('rect');
      if (r) return [Number(r.getAttribute('x')) + Number(r.getAttribute('width')) / 2, Number(r.getAttribute('y')) + Number(r.getAttribute('height')) / 2];
      return null;
    };
    const inside = (pt: [number, number] | null) =>
      !!pt && pt[0] >= fx && pt[0] <= fx + fw && pt[1] >= fy && pt[1] <= fy + fh;
    const camera = svg.querySelector('.pp-camera, .plate-camera')!;
    const sheet = Array.from(camera.parentElement!.children).filter((c) => c !== camera);
    const pins: string[] = [];
    const badges: string[] = [];
    for (const el of sheet) {
      if (el.matches('.plate-key-badge')) {
        if (inside(centre(el))) badges.push(el.getAttribute('data-place-id') ?? el.textContent ?? '');
      } else if (el.matches('g[data-place-id]') && inside(centre(el))) {
        pins.push(el.getAttribute('data-place-id')!);
      }
    }
    return { pins, badges };
  }

  // Mythical pins the sheet draws inside a panel's frame (diamonds, <rect>).
  function sheetDiamonds(raw: unknown, places: PlatePlace[], layerId: string): number {
    const { pins } = sheetMarksIn(raw, places, layerId);
    const scratch = document.createElement('div');
    scratch.innerHTML = renderPlate(parsePlate(raw), places, { showLayerGroups: [], cameraGroup: true }).svg;
    return pins.filter((id) => scratch.querySelector(`g[data-place-id="${id}"]:not(.plate-key-badge) > rect[transform^="rotate(45"]`)).length;
  }

  for (const p of PANELS) {
    it(`Enlarge ${p.name} keeps every pin and badge the sheet draws inside the panel, speculative and mythical pins too`, async () => {
      const { getByRole, container, raw, places } = await renderPlain();
      const expected = sheetMarksIn(raw, places, p.layerId);
      expect(expected.pins).toContain(p.speculativePin);
      expect(expected.badges.length).toBeGreaterThan(0);

      (getByRole('button', { name: `Enlarge ${p.name}` }) as HTMLButtonElement).click();
      const dialog = (await waitFor(() => {
        const d = container.querySelector('dialog[open]');
        expect(d).toBeTruthy();
        return d;
      })) as HTMLDialogElement;

      // The named speculative pin is a dashed disc (<circle>).
      const named = dialog.querySelector(`g[data-place-id="${p.speculativePin}"]:not(.plate-key-badge)`);
      expect(named?.querySelector('circle')?.getAttribute('stroke-dasharray')).toBeTruthy();
      // A mythical pin is a diamond (<rect>), which the clone must keep too.
      const diamonds = dialog.querySelectorAll('g[data-place-id]:not(.plate-key-badge) > rect[transform^="rotate(45"]');
      expect(diamonds.length).toBe(sheetDiamonds(raw, places, p.layerId));
      for (const id of expected.pins) {
        expect(dialog.querySelector(`g[data-place-id="${id}"]:not(.plate-key-badge)`)).toBeTruthy();
      }
      const cloneBadges = Array.from(dialog.querySelectorAll('.plate-key-badge')).map((b) => b.getAttribute('data-place-id') ?? b.textContent ?? '');
      expect(cloneBadges.sort()).toEqual(expected.badges.sort());
    }, 20_000); // renders the plain and its enlarged clone: ~6 s on a CI runner
  }

  it('the dialog has its accessible name by the time it is open', async () => {
    const { getByRole, container } = await renderPlain();
    let nameAtOpen: string | null | undefined;
    const orig = HTMLDialogElement.prototype.showModal;
    HTMLDialogElement.prototype.showModal = function (this: HTMLDialogElement) {
      nameAtOpen = this.getAttribute('aria-label');
      return orig.call(this);
    };
    try {
      (getByRole('button', { name: 'Enlarge Pergamos' }) as HTMLButtonElement).click();
      await waitFor(() => expect(container.querySelector('dialog[open]')).toBeTruthy());
      expect(nameAtOpen).toBe('Pergamos');
    } finally {
      HTMLDialogElement.prototype.showModal = orig;
    }
  });

  it('a native close (what Esc does) returns focus to the Enlarge button too', async () => {
    const { getByRole, container } = await renderPlain();
    const btn = getByRole('button', { name: 'Enlarge Ilios' }) as HTMLButtonElement;
    btn.focus();
    btn.click();
    const dialog = (await waitFor(() => {
      const d = container.querySelector('dialog[open]');
      expect(d).toBeTruthy();
      return d;
    })) as HTMLDialogElement;
    dialog.close();
    await waitFor(() => expect(container.querySelector('dialog[open]')).toBeNull());
    expect(document.activeElement).toBe(btn);
  });
});
