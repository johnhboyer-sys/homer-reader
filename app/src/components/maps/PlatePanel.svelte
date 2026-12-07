<script lang="ts">
  // Renders one illustrated "plate" (shared/lib/plate.ts's build-time SVG
  // renderer, or shared/lib/shield.ts for the one schematic exception) by id,
  // fetched at runtime through @shared/lib/data's fetchPlate (the data-root
  // override — CLAUDE.md "all data fetches go through the data.ts data-root
  // override"). Pure SVG: this file must never import Leaflet, directly or
  // transitively, so it can sit inside a tab (MapsPage.svelte's Troad/Plain/
  // Citadel/Shield tabs) without pulling the tile-map machinery along.
  //
  // Plate JSON has two shapes: a `layers` array is a plate.ts geographic/
  // schematic plate (parsePlate + renderPlate); a `bands` array is the one
  // schematic exception, shield.ts's Shield of Achilles (renderShield) --
  // see that module's own doc comment for why the shield gets a separate
  // renderer. `fetchPlate`'s declared PlateFile type assumes the `layers`
  // shape; the `bands` check below happens on the raw fetched value before
  // any PlateFile-typed field is touched, so the shield's actually-different
  // shape is never forced through the wrong type.
  //
  // A plate id with no apparatus/plates/<id>.json yet (the Troy citadel, as
  // of this writing) is NOT an error -- fetchPlate resolves to null on a 404
  // and this component shows an honest "not yet drawn" state instead of a
  // crash or an empty box.
  import { tick, onDestroy } from 'svelte';
  import { fetchPlate } from '@shared/lib/data';
  import {
    parsePlate,
    renderPlate,
    plateFurniture,
    scaleBarLengths,
    computeCamera,
    RELIEF_HALO_WIDTH,
    type PlatePlace,
    type PlateLayer,
    type Certainty,
    type Viewport,
    type Plate,
    type PlateFurniture,
    type PlateLayerGroup,
    type LabelBox,
    type PlateSceneKey,
  } from '@shared/lib/plate';
  import { renderShield, type ShieldPlate } from '@shared/lib/shield';
  import { badgeBoost, badgeBoosts, BADGE_STROKE, type BadgeObstacle, type BadgeSpot } from '../../lib/plate-badge-size';

  // Which apparatus/plates/<id>.json to fetch.
  export let plateId: string;
  // Gazetteer places to overlay (ignored for a schematic `bands` plate --
  // renderShield takes no places at all, see shared/lib/shield.ts). Honesty
  // resolution (which places get a pin vs land in the unlocated list) is
  // entirely renderPlate's job -- this component never decides placement.
  export let places: PlatePlace[] = [];
  // Human label used only in the "not yet drawn" message for a plate id with
  // no file -- never invented from the plate data (there isn't any yet).
  export let title = '';
  // Frame the camera on these ids (place or layer, per computeCamera) rather
  // than showing the whole sheet at load -- the Chart Room postcard's
  // click-through (Reader.svelte links here with `?focus=<ids>`). Empty
  // (the default) leaves the identity camera, exactly the old behaviour.
  // Only ever consulted for a plate.ts `layers` plate -- the shield takes no
  // camera at all.
  export let focusIds: string[] = [];
  // Whether a focus id drawn only in an inset scrolls that inset into view.
  // MapsPage turns it off once the reader has switched tabs, so showing a tab
  // again never scrolls the page away from the tabs.
  export let scrollToFocusInset = true;
  // The host page may already show a draft badge for everything on it (the
  // Maps page does): then the panel leaves its own out, so it is not shown twice.
  export let showDraftBadge = true;

  type Status = 'loading' | 'ready' | 'missing' | 'error';
  let status: Status = 'loading';
  let errorMessage = '';

  let svgMarkup = '';
  let plateTitle = '';
  let isDraft = false;
  let plateSize: [number, number] = [4, 3];
  let furniture: PlateFurniture = {};
  let scaleCssPxPerSheetUnit = 0;
  let scaleMaxPx = 220;
  const scaleStart = 5;
  const scaleHeight = 4;
  const elevationStart = 6;
  const elevationCell = 16;
  let unlocated: PlatePlace[] = [];
  // Places with a real, defensible position that simply falls outside this
  // plate's own frame (renderPlate's `offCanvas` bucket, 2026-07-28, finding
  // 1) -- a different claim from `unlocated` ("no defensible position at
  // all") and kept as a visibly distinct list, never merged into it.
  let offCanvas: PlatePlace[] = [];
  // Places with no pin position but visibly drawn anyway via a layer's own
  // geometry (renderPlate's `drawnByLayer` bucket, 2026-07-28, Problem 2 --
  // e.g. `wall-of-troy` carried by the citadel's wall-circuit layers,
  // `pergamos` carried by the summit region) -- a third distinct claim from
  // both `unlocated` and `offCanvas`, listed separately so "is X on this
  // map?" always has an honest answer.
  let drawnByLayer: PlatePlace[] = [];
  // Only ever true for a schematic plate.ts plate that resolved at least one
  // place via `plateAnchors` + `positionBasis: "conjectural"` (see plate.ts's
  // resolvePlacePosition) -- the shield itself takes no places, so this stays
  // false there.
  let hasConjectural = false;

  // ── Layer toggles: relief / rivers / shoreline ─────────────────────────
  // Replaces the old one-checkbox-per-layer debug panel (up to 28 boxes on
  // troad.json) with exactly three, grouped by `PlateLayer.kind` -- the
  // honest, renderer-defined category, not a guess from the id string (real
  // plates don't consistently prefix ids by kind: trojan-plain-schematic.json's own
  // river layers are just `scamander` / `simoeis`, no `river-` prefix).
  type LayerCategory = 'relief' | 'river' | 'coast';
  const CATEGORY_LABEL: Record<LayerCategory, string> = { relief: 'relief', river: 'rivers', coast: 'shoreline' };
  const CATEGORY_ORDER: LayerCategory[] = ['relief', 'river', 'coast'];
  function layerCategory(layer: PlateLayer): LayerCategory | null {
    if (layer.kind === 'relief') return 'relief';
    if (layer.kind === 'river') return 'river';
    if (layer.kind === 'coast') return 'coast';
    return null;
  }
  let plateLayers: PlateLayer[] = [];
  let layerCategories: LayerCategory[] = [];
  let categoryVisible: Record<LayerCategory, boolean> = { relief: true, river: true, coast: true };

  function applyLayerVisibility() {
    const root = sheetRoot();
    if (!root) return;
    const categoryById = new Map(plateLayers.map((l) => [l.id, layerCategory(l)]));
    // Finding 8 (2026-07-28): a layer id is validator-accepted apparatus
    // data, not a trusted literal -- an id like `x"]` interpolated straight
    // into a `[data-layer-id="..."]` selector breaks the attribute-value
    // quoting and throws a DOMException. Select every data-layer-id element
    // and compare the dataset value in JS instead of building a selector
    // string from the id at all.
    //
    // Match on data-layer-id, NOT data-feature-id (2026-07-29, two lanes'
    // bug report): several plate.ts registers emit auxiliary elements with
    // SUFFIXED feature ids for one logical layer -- `<id>-band` (the
    // reconstructed shore's blurred halo), `<id>-body` (filled coasts),
    // `<id>-waterline-N`. An exact data-feature-id match missed those, so
    // toggling the layer off left its auxiliaries on the sheet. data-layer-id
    // is plate.ts stamping the relationship explicitly on every element a
    // layer draws (see renderLayer's own comment) -- this component never
    // has to know the renderer's suffix vocabulary.
    root.querySelectorAll<SVGElement>('[data-layer-id]').forEach((el) => {
      const category = categoryById.get(el.dataset.layerId ?? '');
      // A layer outside the three toggle categories (wall/route/region/
      // shipRow/tumulus/band) has no checkbox and stays visible -- same as
      // before this change, when it never had a `default` field either.
      if (!category) return;
      el.style.display = categoryVisible[category] === false ? 'none' : '';
    });
  }

  function toggleCategory(category: LayerCategory, on: boolean) {
    categoryVisible = { ...categoryVisible, [category]: on };
    applyLayerVisibility();
    applyCertaintyVisibility();
    refreshBadgeObstacles();
  }

  // ── Certainty filter ────────────────────────────────────────────────────
  // Replaces the per-layer debug boxes' other half of the job: filtering by
  // the gazetteer's own certainty tier, read straight from the `places` prop
  // (every place already carries `.certainty`) rather than from anything
  // scraped off the rendered SVG.
  const CERTAINTY_TIERS: Certainty[] = ['certain', 'traditional', 'speculative', 'mythical'];
  let certaintyVisible: Record<Certainty, boolean> = {
    certain: true,
    traditional: true,
    speculative: true,
    mythical: true,
  };
  let currentPlaces: PlatePlace[] = [];

  function applyCertaintyVisibility() {
    const root = sheetRoot();
    if (!root) return;
    // Read before the rows are hidden: a browser drops focus from a hidden row.
    const focusedRow = placeKeyEl?.contains(document.activeElement) ? (document.activeElement as HTMLElement) : null;
    const hidden = new Set(
      currentPlaces.filter((p) => certaintyVisible[p.certainty ?? 'certain'] === false).map((p) => p.id),
    );
    root.querySelectorAll<SVGElement>('[data-place-id]').forEach((el) => {
      const id = el.dataset.placeId;
      el.style.display = id && hidden.has(id) ? 'none' : '';
    });
    // Layers carry their gazetteer place as `placeId` on the plate object,
    // not as `data-place-id` on the SVG (that attribute is pins/dots only).
    // Match `[data-layer-id]` via dataset — never interpolate an id into a
    // selector (plate.ts, data-layer-id stamp). This pass owns both
    // directions for layers with a placeId: hide when the tier is off;
    // otherwise leave applyLayerVisibility's decision on categorized
    // layers (a category that's off stays off) and restore uncategorized
    // ones (region/wall/route/shipRow/tumulus/band have no category pass).
    const hiddenLayers = new Set(
      plateLayers.filter((l) => l.placeId && hidden.has(l.placeId)).map((l) => l.id),
    );
    root.querySelectorAll<SVGElement>('[data-layer-id]').forEach((el) => {
      const id = el.dataset.layerId;
      if (!id) return;
      const layer = plateLayers.find((l) => l.id === id);
      if (!layer?.placeId) return;
      if (hiddenLayers.has(id)) el.style.display = 'none';
      else if (!layerCategory(layer)) el.style.display = '';
    });
    // A label carries `data-label-for` naming the place OR layer id it
    // letters (plate.ts, 2026-07-30) -- hide a place's name together with
    // its pin, and a layer's name together with its linework.
    root.querySelectorAll<SVGElement>('[data-label-for]').forEach((el) => {
      const id = el.dataset.labelFor;
      el.style.display = id && (hidden.has(id) || hiddenLayers.has(id)) ? 'none' : '';
    });
    // Numbered feature key (stage 5c): a badge already matches the
    // `[data-place-id]`/`[data-layer-id]` passes above (it carries exactly
    // one of those two attributes, same as a pin or a layer), so hiding a
    // tier already hides the badge itself. The key ROW is separate DOM (the
    // right-margin text list) named only by data-key-n -- find it by
    // matching that badge's own data-key-n, so the key never keeps
    // numbering a feature the certainty filter just hid.
    const hiddenKeyNs = new Set<string>();
    root.querySelectorAll<SVGElement>('.plate-key-badge').forEach((badge) => {
      const pid = badge.dataset.placeId;
      const lid = badge.dataset.layerId;
      const isHidden = (pid && hidden.has(pid)) || (lid && hiddenLayers.has(lid));
      if (isHidden && badge.dataset.keyN) hiddenKeyNs.add(badge.dataset.keyN);
    });
    root.querySelectorAll<HTMLElement | SVGElement>('.plate-key-row').forEach((row) => {
      const n = row.dataset.keyN;
      row.style.display = n && hiddenKeyNs.has(n) ? 'none' : '';
    });
    // The HTML place key's one tab stop must not be a row the filter hid.
    const shown = visibleKeyRows();
    if (shown.length && !shown.some((row) => row.dataset.keyN === keyTabN)) keyTabN = shown[0].dataset.keyN ?? '';
    // And if the filter hid the row holding focus, focus follows the tab stop.
    if (focusedRow?.style.display === 'none') {
      shown.find((row) => row.dataset.keyN === keyTabN)?.focus({ preventScroll: true });
    }
  }

  function toggleCertainty(tier: Certainty, on: boolean) {
    certaintyVisible = { ...certaintyVisible, [tier]: on };
    applyLayerVisibility();
    applyCertaintyVisibility();
    refreshBadgeObstacles();
  }

  // ── Layer groups (plate.ts Plate.layerGroups, 2026-09-15) ──────────────
  // An optional layer the reader switches on — the schematic plain's "Later
  // tradition and survey", off by default. Unlike the category and certainty
  // toggles, which hide already-drawn elements, a group changes what the
  // placer has to keep clear of (its names and dots are obstacles for the
  // numerals), so switching one RE-RENDERS the sheet and keeps the camera
  // where the reader left it. Its own state, apart from `certaintyVisible`:
  // the certainty filter still applies to the group's marks afterwards.
  let layerGroups: PlateLayerGroup[] = [];
  let groupVisible: Record<string, boolean> = {};
  let renderedPlate: Plate | undefined;

  function shownGroupIds(): string[] {
    return layerGroups.filter((g) => groupVisible[g.id]).map((g) => g.id);
  }

  async function toggleGroup(id: string, on: boolean) {
    groupVisible = { ...groupVisible, [id]: on };
    if (!renderedPlate) return;
    const [k, tx, ty] = [camK, camTx, camTy];
    paintPlate(renderedPlate, currentPlaces);
    await tick();
    applyLayerVisibility();
    applyCertaintyVisibility();
    setupCamera();
    scanPanels();
    await splitMargin();
    setCamera(k, tx, ty);
  }

  // ── Camera: pan/zoom ─────────────────────────────────────────────────────
  // A pure CSS-style transform (`translate(tx,ty) scale(k)`) on a `<g>`
  // wrapped around the rendered content, INSIDE the sheet's own clip-path
  // group but not carrying the clip-path itself -- clip-path and transform
  // on the SAME element would scale the clip window along with the content
  // (clip-path's userSpaceOnUse geometry is resolved in the element's own,
  // already-transformed, local space), which would defeat cropping to the
  // panel's frame entirely. The legend and neatline stay outside this group
  // so they stay in place while the map pans.
  const CAM_MIN_K = 1;
  const CAM_MAX_K = 8;
  const TIER_2_ZOOM = 2.5;
  // How far past the content's own edge a pan may go before it clamps --
  // enough slack to bring an edge feature to the panel's centre, not so much
  // that the map can be panned entirely out of view and "lost."
  const CAM_OVERPAN_FRACTION = 0.4;
  const ZOOM_STEP = 1.25;
  const PAN_STEP_SCREEN_PX = 60;

  let svgEl: SVGSVGElement | undefined;
  let clipG: SVGGElement | undefined;
  let cameraG: SVGGElement | undefined;
  let labelWrappers: (BadgeSpot & { el: SVGGElement; badge: boolean; boost: number })[] = [];
  let faceBadges: typeof labelWrappers = [];
  let faceBadgeSize = { fontUnits: 0, pxPerUnit: 0, viewportWidth: 0 };
  let badgeObstacles: { primary: BadgeObstacle[]; all: BadgeObstacle[] } | undefined;
  // Badges in the citadel insets (separate SVGs, outside the camera): each is
  // sized by its own inset's scale.
  let insetBadges: { svg: SVGSVGElement; vbWidth: number; els: { el: SVGGElement; x: number; y: number; r: number }[] }[] = [];
  // Each badge carries its own boost (see badgeBoosts) so its numeral stays
  // legible at the sheet's size on screen; 1 = as drawn.
  let badgeObserver: ResizeObserver | undefined;
  // The zoom the badge boosts were last worked out for.
  let boostK = NaN;
  let camK = 1;
  let camTx = 0;
  let camTy = 0;
  let dragPointerId: number | null = null;
  let dragStart = { x: 0, y: 0, tx: 0, ty: 0 };

  // ── Numbered feature key (stage 5c): badge <-> key-row hover/focus ──────
  // A `.plate-key-badge` (plate.ts's numeral disc) is a hover/focus target
  // the same as a Greek token elsewhere in the reader; the matching
  // `.plate-key-row` (the right-margin text list) lights up with it, and
  // the reverse (hovering the row lights the badge and its pin). Always
  // matched via `dataset.keyN`/`dataset.placeId`/`dataset.layerId`
  // comparisons, never a selector built from plate data (Finding 8,
  // 2026-07-28's rule applies to badges' ids exactly as it does to layer
  // ids).
  let mapFrameEl: HTMLDivElement | undefined;
  let tipVisible = false;
  let tipText = '';
  let tipLeft = 0;
  let tipTop = 0;
  let activeBadgeEl: SVGGElement | null = null;
  let activeRowEls: (HTMLElement | SVGElement)[] = [];
  let activePinEl: SVGGElement | null = null;

  function badgeCertainty(el: SVGGElement): Certainty | undefined {
    const placeId = el.dataset.placeId;
    if (placeId) return currentPlaces.find((p) => p.id === placeId)?.certainty;
    const layerId = el.dataset.layerId;
    if (layerId) {
      const layer = plateLayers.find((l) => l.id === layerId);
      if (layer?.placeId) return currentPlaces.find((p) => p.id === layer.placeId)?.certainty;
    }
    return undefined;
  }

  // The pin/dot a badge stands in for -- a separate element (dotMarkup)
  // carrying the SAME data-place-id/data-layer-id, but never the
  // plate-key-badge class, so `:not(.plate-key-badge)` alone tells the two
  // apart without re-deriving a selector from the id itself.
  function findPin(el: SVGGElement): SVGGElement | null {
    const root = sheetRoot();
    if (!root) return null;
    const placeId = el.dataset.placeId;
    const layerId = el.dataset.layerId;
    let found: SVGGElement | null = null;
    root.querySelectorAll<SVGGElement>('[data-place-id], [data-layer-id]').forEach((candidate) => {
      if (found || candidate.classList.contains('plate-key-badge')) return;
      if (placeId && candidate.dataset.placeId === placeId) found = candidate;
      else if (layerId && candidate.dataset.layerId === layerId) found = candidate;
    });
    return found;
  }

  function showTooltip(el: SVGElement) {
    const label = el.getAttribute('aria-label') ?? '';
    // A layer-group site's aria-label already names its tier (plate.ts
    // traditionHoverText); a numeral's does not.
    const tier = el.classList.contains('plate-tradition-target') ? undefined : badgeCertainty(el as SVGGElement);
    tipText = tier ? `${label} (${tier})` : label;
    // Relative to the panel body, not the map frame: a numeral in a citadel
    // inset, or a key row's badge, sits outside the map frame on a split sheet.
    const frameRect = (bodyEl ?? mapFrameEl)?.getBoundingClientRect();
    const badgeRect = el.getBoundingClientRect();
    if (frameRect) {
      tipLeft = badgeRect.left - frameRect.left + badgeRect.width / 2;
      tipTop = badgeRect.top - frameRect.top;
    }
    tipVisible = true;
  }

  function hideTooltip() {
    tipVisible = false;
  }

  function setActiveBadge(el: SVGGElement | null) {
    activeBadgeEl?.classList.remove('plate-key-active');
    for (const row of activeRowEls) row.classList.remove('plate-key-active');
    activePinEl?.classList.remove('plate-key-active');
    activeBadgeEl = el;
    activeRowEls = [];
    activePinEl = null;
    const root = sheetRoot();
    if (!el || !root) return;
    el.classList.add('plate-key-active');
    const n = el.dataset.keyN;
    if (n) {
      root.querySelectorAll<HTMLElement | SVGElement>('.plate-key-row').forEach((row) => {
        if (row.dataset.keyN === n) {
          row.classList.add('plate-key-active');
          activeRowEls.push(row);
        }
      });
    }
    activePinEl = findPin(el);
    activePinEl?.classList.add('plate-key-active');
  }

  function activateBadge(el: SVGGElement) {
    setActiveBadge(el);
    showTooltip(el);
  }

  function deactivateBadge() {
    setActiveBadge(null);
    hideTooltip();
  }

  function findBadgeByKeyN(n: string): SVGGElement | null {
    const root = sheetRoot();
    if (!root) return null;
    let found: SVGGElement | null = null;
    root.querySelectorAll<SVGGElement>('.plate-key-badge').forEach((b) => {
      if (!found && b.dataset.keyN === n) found = b;
    });
    return found;
  }

  // Bound directly in setupCamera (imperative addEventListener, same as
  // every other camera wiring here) rather than Svelte `on:` -- these
  // elements live inside the {@html}-injected SVG, recreated wholesale on
  // every load(), so there is nothing stale to clean up between loads.
  function wireFeatureKey() {
    if (!mapEl) return;
    mapEl.querySelectorAll<SVGGElement>('.plate-key-badge').forEach((badge) => {
      badge.setAttribute('tabindex', '0');
      badge.addEventListener('mouseenter', () => activateBadge(badge));
      badge.addEventListener('mouseleave', () => deactivateBadge());
      badge.addEventListener('focusin', () => activateBadge(badge));
      badge.addEventListener('focusout', () => deactivateBadge());
    });
    mapEl.querySelectorAll<SVGElement>('.plate-key-row').forEach((row) => {
      row.setAttribute('tabindex', '0');
      const light = () => {
        const n = row.dataset.keyN;
        const badge = n ? findBadgeByKeyN(n) : null;
        if (badge) activateBadge(badge);
      };
      row.addEventListener('mouseenter', light);
      row.addEventListener('mouseleave', () => deactivateBadge());
      row.addEventListener('focusin', light);
      row.addEventListener('focusout', () => deactivateBadge());
    });
    // Layer-group sites (a dot, or the name of a site with no dot): the same
    // hover/focus tooltip a numeral gets, carrying who identified the site
    // and when, as the gazetteer records it.
    mapEl.querySelectorAll<SVGElement>('.plate-tradition-target').forEach((site) => {
      site.setAttribute('tabindex', '0');
      site.addEventListener('mouseenter', () => showTooltip(site));
      site.addEventListener('mouseleave', () => hideTooltip());
      site.addEventListener('focusin', () => showTooltip(site));
      site.addEventListener('focusout', () => hideTooltip());
    });
  }

  onDestroy(() => {
    svgEl = undefined;
    badgeObserver?.disconnect();
    badgeObserver = undefined;
  });

  function teardownCamera() {
    svgEl = undefined;
    clipG = undefined;
    cameraG = undefined;
    labelWrappers = [];
    faceBadges = [];
    badgeObstacles = undefined;
    insetBadges = [];
    badgeObserver?.disconnect();
    badgeObserver = undefined;
    camK = 1;
    camTx = 0;
    camTy = 0;
    dragPointerId = null;
    activeBadgeEl = null;
    activeRowEls = [];
    activePinEl = null;
    tipVisible = false;
  }

  // Takes the sheet's `<g class="plate-camera">` as the pannable `pp-camera`
  // group (see the doc comment above for why it can't just be the clip-path
  // element's own transform; the legend, margin inset and keys stay fixed
  // outside it), and wraps every `.plate-label` text node in its own
  // counter-scale group so labels never magnify under zoom (part 3: ships,
  // waterlines and every other drawn feature DO magnify; only text does
  // not). Re-run after every load() -- {@html} recreates the whole SVG
  // subtree on each reactive re-render, so any previous wrapping is gone.
  function setupCamera() {
    teardownCamera();
    if (!mapEl) return;
    const svg = mapEl.querySelector('svg');
    if (!svg) return;
    svgEl = svg;
    const outerG = svg.querySelector(':scope > g[clip-path]') as SVGGElement | null;
    if (!outerG) return;
    clipG = outerG;

    // renderPlate's own `.plate-camera` group (cameraGroup: true) holds the
    // map face only; the margin inset, legend, scene key and feature key sit
    // beside it and stay fixed. A shield plate has no such group: its camera
    // takes everything but the legend.
    let camera = outerG.querySelector(':scope > g.plate-camera') as SVGGElement | null;
    if (!camera) {
      const legendEl = outerG.querySelector(':scope > g.plate-legend');
      camera = document.createElementNS('http://www.w3.org/2000/svg', 'g');
      for (const child of Array.from(outerG.children)) {
        if (child !== legendEl) camera.appendChild(child);
      }
      outerG.appendChild(camera);
      if (legendEl) outerG.appendChild(legendEl);
    }
    camera.classList.add('pp-camera');
    cameraG = camera;

    // A label's own x/y attribute is its exact anchor point (text-anchor
    // positions the glyphs relative to it); a textPath label (a river name
    // set along its channel) has no x/y at all, so its rendered bounding-box
    // centre is the next best pivot -- getBBox() is defined in the
    // element's own user space regardless of any ancestor transform, so
    // it's safe to read before or after the camera group exists.
    // Numbered badges are `<g>` discs (circle + text), not bare `<text>`:
    // wrap the GROUP, pivoted on the circle centre, so they counter-scale
    // under zoom the same way names do and stay seated on the same anchor.
    const wrappers: typeof labelWrappers = [];
    camera.querySelectorAll<SVGGraphicsElement>('.plate-label, .plate-key-badge').forEach((el) => {
      const isBadge = el.classList.contains('plate-key-badge');
      let x: number;
      let y: number;
      if (isBadge) {
        const circle = el.querySelector('circle');
        const cx = circle?.getAttribute('cx');
        const cy = circle?.getAttribute('cy');
        if (cx !== null && cy !== null && cx !== undefined && cy !== undefined) {
          x = parseFloat(cx);
          y = parseFloat(cy);
        } else {
          const bbox = el.getBBox();
          x = bbox.x + bbox.width / 2;
          y = bbox.y + bbox.height / 2;
        }
      } else {
        const xAttr = el.getAttribute('x');
        const yAttr = el.getAttribute('y');
        if (xAttr !== null && yAttr !== null) {
          x = parseFloat(xAttr);
          y = parseFloat(yAttr);
        } else {
          const bbox = el.getBBox();
          x = bbox.x + bbox.width / 2;
          y = bbox.y + bbox.height / 2;
        }
      }
      const wrapper = document.createElementNS('http://www.w3.org/2000/svg', 'g');
      wrapper.setAttribute('class', 'pp-label-descale');
      el.parentNode?.insertBefore(wrapper, el);
      wrapper.appendChild(el);
      const r = isBadge ? parseFloat(el.querySelector('circle')?.getAttribute('r') ?? '') : 0;
      wrappers.push({ el: wrapper, x, y, badge: isBadge, boost: 1, r: Number.isFinite(r) ? r : 0 });
    });
    labelWrappers = wrappers;
    faceBadges = wrappers.filter((w) => w.badge);

    refreshFaceBadges();
    measureFurnitureScale();
    if (typeof ResizeObserver !== 'undefined') {
      badgeObserver = new ResizeObserver(resizeMap);
      badgeObserver.observe(svg);
    }
    void document.fonts?.ready.then(() => {
      if (svgEl === svg && svg.isConnected) refreshBadgeObstacles();
    });

    wireFeatureKey();
    applyCamera();
  }

  // The sheet draws a numeral at 8.5 sheet units, which is a few CSS px once
  // the sheet is fitted to the column. Read the drawn size and the sheet's
  // scale off the DOM and size the badges to the minimum in plate-badge-size,
  // each capped so its disc stays clear of the nearest other badge's centre.
  function numeralUnits(badge: Element | null | undefined): number {
    const text = badge?.querySelector('text');
    if (!text) return 0;
    const px = parseFloat(getComputedStyle(text).fontSize);
    return px > 0 ? px : parseFloat(text.getAttribute('font-size') ?? '') || 0;
  }

  function refreshFaceBadges() {
    const svg = svgEl;
    if (!svg?.isConnected || !faceBadges.length) return;
    const width = svg.getBoundingClientRect().width;
    const fontUnits = numeralUnits(faceBadges[0].el);
    const pxPerUnit = plateSize[0] > 0 ? width / plateSize[0] : 0;
    const viewportWidth = window.innerWidth;
    faceBadgeSize = { fontUnits, pxPerUnit, viewportWidth };
    if (!badgeObstacles && badgeBoost(fontUnits, pxPerUnit, viewportWidth) > 1) {
      // Measure both label tiers together so crossing the zoom threshold needs no layout read.
      svg.classList.add('plate-zoomed');
      try {
        badgeObstacles = faceObstacles();
      } finally {
        svg.classList.toggle('plate-zoomed', camK >= TIER_2_ZOOM);
      }
    }
    updateBadgeScale();
    updateLabelDescale();
  }

  function refreshBadgeObstacles() {
    badgeObstacles = undefined;
    refreshFaceBadges();
  }

  function resizeMap() {
    refreshFaceBadges();
    updateInsetBadges();
    measureFurnitureScale();
  }

  function updateBadgeScale() {
    boostK = camK;
    const { fontUnits, pxPerUnit, viewportWidth } = faceBadgeSize;
    const boosts = badgeBoosts(
      faceBadges,
      fontUnits,
      pxPerUnit,
      viewportWidth,
      undefined,
      camK,
      camK >= TIER_2_ZOOM ? badgeObstacles?.all : badgeObstacles?.primary,
    );
    faceBadges.forEach((w, i) => (w.boost = boosts[i]));
  }

  // Client rects tell us which obstacles the filters show. Local boxes give
  // their bounds in sheet units, regardless of the current camera transform.
  function faceObstacles() {
    const primary: BadgeObstacle[] = [];
    const tier2: BadgeObstacle[] = [];
    const shown = (el: Element) => {
      const r = el.getBoundingClientRect();
      return r.width > 0 || r.height > 0;
    };
    for (const w of labelWrappers) {
      if (w.badge) continue;
      const text = w.el.firstElementChild as SVGGraphicsElement;
      if (typeof text.getBBox !== 'function' || !shown(text)) continue;
      const b = text.getBBox();
      if (b.width <= 0 || b.height <= 0) continue;
      if (!text.hasAttribute('x') || !text.hasAttribute('y')) {
        w.x = b.x + b.width / 2;
        w.y = b.y + b.height / 2;
      }
      const strokeWidth = parseFloat(text.getAttribute('stroke-width') ?? '');
      const halo = (Number.isFinite(strokeWidth) ? strokeWidth : RELIEF_HALO_WIDTH) / 2;
      const obstacles = text.classList.contains('plate-label-tier2') ? tier2 : primary;
      obstacles.push({ box: [b.x - halo, b.y - halo, b.x + b.width + halo, b.y + b.height + halo], pivot: [w.x, w.y] });
    }
    cameraG?.querySelectorAll<SVGGElement>('g.plate-zone-letter').forEach((g) => {
      if (typeof g.getBBox !== 'function' || !shown(g)) return;
      const b = g.getBBox();
      const stroke = 0.35; // half the disc's stroke width
      if (b.width > 0 && b.height > 0) {
        primary.push({ box: [b.x - stroke, b.y - stroke, b.x + b.width + stroke, b.y + b.height + stroke] });
      }
    });
    return { primary, all: [...primary, ...tier2] };
  }

  // Inset badges sit outside the camera and never counter-scale: scale each
  // on its own centre by its inset's scale (rendered width over viewBox width).
  function updateInsetBadges() {
    for (const inset of insetBadges) {
      const width = inset.svg.getBoundingClientRect().width;
      const boosts = badgeBoosts(
        inset.els,
        numeralUnits(inset.els[0]?.el),
        inset.vbWidth > 0 ? width / inset.vbWidth : 0,
        window.innerWidth,
      );
      inset.els.forEach(({ el, x, y }, i) => {
        const k = boosts[i];
        if (k === 1) el.removeAttribute('transform');
        else el.setAttribute('transform', `translate(${x} ${y}) scale(${k}) translate(${-x} ${-y})`);
      });
    }
  }

  function collectInsetBadges(svg: SVGSVGElement, vbWidth: number) {
    const els: (typeof insetBadges)[number]['els'] = [];
    svg.querySelectorAll<SVGGElement>('.plate-key-badge').forEach((el) => {
      const c = el.querySelector('circle');
      const x = parseFloat(c?.getAttribute('cx') ?? '');
      const y = parseFloat(c?.getAttribute('cy') ?? '');
      const r = parseFloat(c?.getAttribute('r') ?? '');
      if ([x, y, r].every(Number.isFinite)) els.push({ el, x, y, r });
    });
    insetBadges.push({ svg, vbWidth, els });
    badgeObserver?.observe(svg);
  }

  function updateLabelDescale() {
    for (const { el, x, y, badge, boost } of labelWrappers) {
      const k = (badge ? boost : 1) / camK;
      el.setAttribute('transform', k === 1 ? '' : `translate(${x} ${y}) scale(${k}) translate(${-x} ${-y})`);
    }
  }

  function measureFurnitureScale() {
    if (!svgEl || !furniture.scale) return;
    scaleCssPxPerSheetUnit = svgEl.getBoundingClientRect().width / plateSize[0];
    scaleMaxPx = window.innerWidth <= 700 ? 160 : 220;
  }

  // Use the same camera magnification as applyCamera, with the measured SVG width.
  $: scale = furniture.scale;
  $: scaleBars = scale && scaleCssPxPerSheetUnit > 0
    ? scaleBarLengths(
        (scale.kind === 'geo' ? scale.pxPerKm : scale.pxPerMetre) * scaleCssPxPerSheetUnit * camK,
        scaleMaxPx,
        scale.kind,
        { fit: true },
      )
    : [];

  function applyCamera() {
    if (!cameraG) return;
    cameraG.setAttribute('transform', `translate(${camTx} ${camTy}) scale(${camK})`);
    // Tier-2 labels hidden below a zoom threshold (stage 5a, 2026-09-02):
    // minor names (Plate/PlatePlace.labelTier 2) are clutter at this
    // panel's default view — shown only once the reader is actually
    // zoomed in close. `.plate-zoomed` on the SVG ROOT (not cameraG) gates
    // a CSS rule below; 2.5 matches Reader.svelte's Chart Room postcard
    // threshold, so the two surfaces read as one behaviour.
    svgEl?.classList.toggle('plate-zoomed', camK >= TIER_2_ZOOM);
    // Zooming in spreads crowded badges apart on screen: give them the room.
    // Only a zoom changes the caps; a pan at the same zoom does not.
    if (camK !== boostK) updateBadgeScale();
    updateLabelDescale();
  }

  function clampCamera(k: number, tx: number, ty: number): { k: number; tx: number; ty: number } {
    const [w, h] = plateSize;
    const kk = Math.min(CAM_MAX_K, Math.max(CAM_MIN_K, k));
    const overpanX = w * CAM_OVERPAN_FRACTION;
    const overpanY = h * CAM_OVERPAN_FRACTION;
    const minTx = w - kk * w - overpanX;
    const minTy = h - kk * h - overpanY;
    return {
      k: kk,
      tx: Math.min(overpanX, Math.max(minTx, tx)),
      ty: Math.min(overpanY, Math.max(minTy, ty)),
    };
  }

  function setCamera(k: number, tx: number, ty: number) {
    const clamped = clampCamera(k, tx, ty);
    camK = clamped.k;
    camTx = clamped.tx;
    camTy = clamped.ty;
    applyCamera();
  }

  function resetCamera() {
    setCamera(1, 0, 0);
  }

  // Client (screen) point -> the clip-path group's own local coordinate
  // space -- the space the camera's `translate/scale` is defined in, since
  // the clip-path group itself carries no transform of its own.
  function screenToWorld(clientX: number, clientY: number): { x: number; y: number } | null {
    if (!clipG || !svgEl) return null;
    const ctm = clipG.getScreenCTM();
    if (!ctm) return null;
    const pt = svgEl.createSVGPoint();
    pt.x = clientX;
    pt.y = clientY;
    const local = pt.matrixTransform(ctm.inverse());
    return { x: local.x, y: local.y };
  }

  // Cursor-anchored zoom: the world point under (clientX, clientY) stays
  // under the cursor after the zoom, rather than the view re-centring on the
  // plate's own centre.
  function zoomBy(factor: number, clientX?: number, clientY?: number) {
    if (!cameraG) return;
    const newK = Math.min(CAM_MAX_K, Math.max(CAM_MIN_K, camK * factor));
    let cx = clientX;
    let cy = clientY;
    if (cx === undefined || cy === undefined) {
      const rect = mapEl?.getBoundingClientRect();
      cx = rect ? rect.left + rect.width / 2 : 0;
      cy = rect ? rect.top + rect.height / 2 : 0;
    }
    const world = screenToWorld(cx, cy);
    if (!world) {
      setCamera(newK, camTx, camTy);
      return;
    }
    const localX = (world.x - camTx) / camK;
    const localY = (world.y - camTy) / camK;
    setCamera(newK, world.x - newK * localX, world.y - newK * localY);
  }

  function onWheel(e: WheelEvent) {
    if (!cameraG) return;
    e.preventDefault();
    zoomBy(Math.exp(-e.deltaY * 0.0015), e.clientX, e.clientY);
  }

  function onPointerDown(e: PointerEvent) {
    if (!cameraG || e.button !== 0) return;
    dragPointerId = e.pointerId;
    (e.currentTarget as Element).setPointerCapture(e.pointerId);
    dragStart = { x: e.clientX, y: e.clientY, tx: camTx, ty: camTy };
  }

  function onPointerMove(e: PointerEvent) {
    if (dragPointerId === null || e.pointerId !== dragPointerId || !clipG) return;
    const ctm = clipG.getScreenCTM();
    if (!ctm) return;
    const dx = (e.clientX - dragStart.x) / ctm.a;
    const dy = (e.clientY - dragStart.y) / ctm.d;
    setCamera(camK, dragStart.tx + dx, dragStart.ty + dy);
  }

  function onPointerUp(e: PointerEvent) {
    if (dragPointerId !== e.pointerId) return;
    dragPointerId = null;
  }

  function onMapKeydown(e: KeyboardEvent) {
    if (!cameraG) return;
    const step = PAN_STEP_SCREEN_PX / camK;
    switch (e.key) {
      case 'Escape':
        // Clears the numbered-key tooltip/highlight only -- never
        // preventDefault/stopPropagation, so Escape still does whatever a
        // browser or an ancestor widget expects of it (the panel's own pan/
        // zoom keys below are unaffected either way, since they're other
        // cases in this same switch).
        if (activeBadgeEl) deactivateBadge();
        break;
      case '+':
      case '=':
        e.preventDefault();
        zoomBy(ZOOM_STEP);
        break;
      case '-':
      case '_':
        e.preventDefault();
        zoomBy(1 / ZOOM_STEP);
        break;
      case '0':
      case 'Home':
        e.preventDefault();
        resetCamera();
        break;
      case 'ArrowUp':
        e.preventDefault();
        setCamera(camK, camTx, camTy + step);
        break;
      case 'ArrowDown':
        e.preventDefault();
        setCamera(camK, camTx, camTy - step);
        break;
      case 'ArrowLeft':
        e.preventDefault();
        setCamera(camK, camTx + step, camTy);
        break;
      case 'ArrowRight':
        e.preventDefault();
        setCamera(camK, camTx - step, camTy);
        break;
    }
  }

  // ── Citadel panels: Enlarge buttons and the full-size dialog ────────────
  // A framed `style: "inset"` panel in the sheet's right margin (the schematic
  // plain's Pergamos and Ilios) is sheet furniture: it sits outside the
  // pannable camera, so it never pans or zooms, and on a laptop it shows at
  // 100-240 px. Each gets one HTML button laid over its title strip (the
  // content below stays free for the numeral badges' hover and focus) and a
  // native <dialog> that shows the same drawing large. The dialog's drawing is
  // a CLONE of the panel's rendered SVG, not a second render: what the reader
  // sees enlarged is exactly what the sheet drew, filters and certainty tiers
  // included.
  type PanelHandle = {
    id: string;
    title: string;
    caption: string;
    // The frame in sheet (viewBox) units, and the title strip's share of the sheet.
    box: [number, number, number, number];
    // The title strip's own depth in sheet units (a split sheet's inset crops it
    // off and sets the panel's label as HTML instead).
    strip: number;
    // The panel label's lines, verbatim (title, then what follows it).
    lines: string[];
    left: number;
    top: number;
    width: number;
    height: number;
  };
  let panels: PanelHandle[] = [];
  // The share of the sheet's width the right margin band takes, so the zoom
  // controls can stop where the map face stops (see .pp-cam-controls).
  let faceInsetPct = 0;
  let dialogEl: HTMLDialogElement | undefined;
  let dialogBodyEl: HTMLDivElement | undefined;
  let dialogTitle = '';
  let dialogAspect = 1;
  let dialogOpener: HTMLElement | null = null;
  let cloneSeq = 0;

  const SVG_NS = 'http://www.w3.org/2000/svg';

  function scanPanels() {
    panels = [];
    if (!clipG || !svgEl) return;
    const vb = (svgEl.getAttribute('viewBox') ?? '').trim().split(/\s+/).map(Number);
    if (vb.length !== 4 || vb.some((n) => !Number.isFinite(n)) || vb[2] <= 0 || vb[3] <= 0) return;
    const found: PanelHandle[] = [];
    clipG.querySelectorAll<SVGGElement>(':scope > g[data-layer-id]').forEach((g) => {
      const rect = g.querySelector(':scope > rect.plate-layer-inset-panel');
      const id = g.dataset.layerId;
      if (!rect || !id) return;
      // The name comes from the plate data (the layer's `label`, first line),
      // never from the rendered, upper-cased title text.
      const label = plateLayers.find((l) => l.id === id)?.label ?? '';
      const lines = label.split('|').map((t) => t.trim()).filter(Boolean);
      if (!lines.length) return;
      const [x, y, w, h] = ['x', 'y', 'width', 'height'].map((a) => Number(rect.getAttribute(a)));
      if (![x, y, w, h].every(Number.isFinite) || w <= 0 || h <= 0) return;
      // The title strip runs from the panel's top to just under its lettering.
      let lastBaseline = y + 20;
      g.querySelectorAll('text.plate-inset-title').forEach((t) => {
        const ty = Number(t.getAttribute('y'));
        if (Number.isFinite(ty)) lastBaseline = Math.max(lastBaseline, ty);
      });
      const stripH = Math.min(h, lastBaseline + 5 - y);
      found.push({
        id,
        title: lines[0],
        caption: lines.join('. '),
        box: [x, y, w, h],
        strip: stripH,
        lines,
        left: ((x - vb[0]) / vb[2]) * 100,
        top: ((y - vb[1]) / vb[3]) * 100,
        width: (w / vb[2]) * 100,
        height: (stripH / vb[3]) * 100,
      });
    });
    panels = found;
  }

  // Where a sheet-level mark sits, read off its own geometry. plate.ts draws
  // a numeral disc as a circle, a leader as a path, and a pin as whichever
  // shape its certainty tier takes: a circle (dot), a rect (the speculative
  // open square) or a teardrop path whose last point is its tip. A pin's
  // anchor is the first of those shapes found, so none is skipped.
  function markAnchor(el: Element): [number, number] | null {
    const pt = (x: number, y: number): [number, number] | null => (Number.isFinite(x) && Number.isFinite(y) ? [x, y] : null);
    const num = (e: Element, a: string) => Number(e.getAttribute(a));
    const circle = el.tagName === 'circle' ? el : el.querySelector('circle');
    if (circle) return pt(num(circle, 'cx'), num(circle, 'cy'));
    const rect = el.tagName === 'rect' ? el : el.querySelector('rect');
    if (rect) return pt(num(rect, 'x') + num(rect, 'width') / 2, num(rect, 'y') + num(rect, 'height') / 2);
    const path = el.tagName === 'path' ? el : el.querySelector('path');
    const d = path?.getAttribute('d') ?? '';
    const m = /^M\s*(-?[\d.]+)[\s,]+(-?[\d.]+)/.exec(d);
    if (!m) return null;
    // A teardrop pin ends at its tip ("... L x y Z"); a leader has no L.
    const tip = el.tagName === 'path' ? null : /L\s*(-?[\d.]+)[\s,]+(-?[\d.]+)\s*Z/.exec(d);
    return tip ? pt(Number(tip[1]), Number(tip[2])) : pt(Number(m[1]), Number(m[2]));
  }

  function insideBox(pt: [number, number] | null, box: [number, number, number, number]): boolean {
    return !!pt && pt[0] >= box[0] && pt[0] <= box[0] + box[2] && pt[1] >= box[1] && pt[1] <= box[1] + box[3];
  }

  // Everything the sheet draws for one panel, in paint order: its frame group,
  // the clipped group of its window's ground, and the numerals, leaders and
  // pins seated inside it. They are separate children of the sheet's clip
  // group (plate.ts emits a panel in pieces so the ground paints over the
  // opaque frame), so they are found by where they sit.
  function panelMembers(panel: PanelHandle, byId: Map<string, Element>): Element[] {
    // On a split sheet the pieces already live in the panel's own inset map.
    const moved = insetBodies.get(panel.id);
    if (moved?.isConnected) return Array.from(moved.children);
    if (!clipG) return [];
    const out: Element[] = [];
    for (const child of Array.from(clipG.children)) {
      if (child.classList.contains('plate-camera') || child.classList.contains('pp-camera')) continue;
      if (child.matches('g[data-layer-id]') && child.querySelector(':scope > rect.plate-layer-inset-panel')) {
        if (child.getAttribute('data-layer-id') === panel.id) out.push(child);
        continue;
      }
      const clipRef = /^url\(#([^)]+)\)$/.exec(child.getAttribute('clip-path') ?? '');
      if (clipRef) {
        const r = byId.get(clipRef[1])?.querySelector('rect');
        const x = Number(r?.getAttribute('x'));
        const y = Number(r?.getAttribute('y'));
        const w = Number(r?.getAttribute('width'));
        const h = Number(r?.getAttribute('height'));
        if (r && [x, y, w, h].every(Number.isFinite) && insideBox([x + w / 2, y + h / 2], panel.box)) out.push(child);
        continue;
      }
      if (child.matches('.plate-key-badge, .plate-key-leader, g[data-place-id]') && insideBox(markAnchor(child), panel.box)) {
        out.push(child);
      }
    }
    return out;
  }

  // A reference to another element in the sheet's SVG: url(#id) in any
  // attribute, or href="#id".
  function referencedIds(el: Element): string[] {
    const ids: string[] = [];
    for (const attr of Array.from(el.attributes)) {
      for (const m of attr.value.matchAll(/url\(#([^)\s'"]+)\)/g)) ids.push(m[1]);
      if ((attr.name === 'href' || attr.name === 'xlink:href') && attr.value.startsWith('#')) ids.push(attr.value.slice(1));
    }
    return ids;
  }

  // Builds the dialog's SVG: the panel's pieces plus every def they reach
  // (clipPaths, filters, patterns, markers, text paths), viewBox set to the
  // panel frame. Every id in the clone is rewritten under a prefix unique to
  // this opening, and every reference with it, so nothing in the dialog
  // duplicates an id on the page.
  function buildPanelClone(panel: PanelHandle): SVGSVGElement | null {
    if (!svgEl) return null;
    const byId = new Map<string, Element>();
    // The panel body, not the sheet alone: a split sheet's inset maps hold the
    // panels' pieces, and they reach the sheet's defs by id.
    (bodyEl ?? svgEl).querySelectorAll('[id]').forEach((el) => byId.set(el.id, el));

    const prefix = `pp-enlarge-${++cloneSeq}-`;
    const [x, y, w, h] = panel.box;
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('xmlns', SVG_NS);
    svg.setAttribute('viewBox', `${x} ${y} ${w} ${h}`);
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', panel.caption);
    svg.setAttribute('class', 'pp-dialog-svg');
    const defs = document.createElementNS(SVG_NS, 'defs');
    const body = document.createElementNS(SVG_NS, 'g');
    svg.append(defs, body);
    for (const member of panelMembers(panel, byId)) body.append(member.cloneNode(true));

    // Pull in the defs the pieces reach, and the defs those reach in turn.
    const copied = new Set<string>();
    const inside = new Set<string>();
    body.querySelectorAll('[id]').forEach((el) => inside.add(el.id));
    const pending: Element[] = [body];
    while (pending.length) {
      const root = pending.pop()!;
      const all = [root, ...Array.from(root.querySelectorAll('*'))];
      for (const el of all) {
        for (const id of referencedIds(el)) {
          if (copied.has(id) || inside.has(id)) continue;
          const src = byId.get(id);
          if (!src) continue;
          copied.add(id);
          const copy = src.cloneNode(true) as Element;
          defs.append(copy);
          pending.push(copy);
        }
      }
    }

    // Rewrite ids, then references to them. A click, a tab stop or a hover
    // tip in the dialog would do nothing, so the clone is not focusable.
    const own = new Set<string>();
    svg.querySelectorAll('[id]').forEach((el) => own.add(el.id));
    svg.querySelectorAll('*').forEach((el) => {
      el.removeAttribute('tabindex');
      if (el.id) el.setAttribute('id', prefix + el.id);
      for (const attr of Array.from(el.attributes)) {
        if (attr.name === 'id') continue;
        let v = attr.value.replace(/url\(#([^)\s'"]+)\)/g, (m, id) => (own.has(id) ? `url(#${prefix}${id})` : m));
        if ((attr.name === 'href' || attr.name === 'xlink:href') && v.startsWith('#') && own.has(v.slice(1))) {
          v = `#${prefix}${v.slice(1)}`;
        }
        if (v !== attr.value) el.setAttribute(attr.name, v);
      }
    });
    return svg;
  }

  async function openPanel(panel: PanelHandle, opener: HTMLElement) {
    if (!dialogEl || !dialogBodyEl) return;
    const svg = buildPanelClone(panel);
    if (!svg) return;
    dialogOpener = opener;
    dialogTitle = panel.title;
    dialogAspect = panel.box[2] / panel.box[3];
    dialogBodyEl.replaceChildren(svg);
    // The title binds to aria-label through Svelte; wait for the DOM to take
    // it so the dialog has its name when it opens.
    await tick();
    if (!dialogEl) return;
    dialogEl.showModal();
    dialogEl.querySelector<HTMLElement>('.pp-dialog-close')?.focus();
  }

  function closePanel() {
    dialogEl?.close();
  }

  // Fires on Esc, the close button and any other close: drop the clone (its
  // ids leave the page) and hand focus back to the button that opened it.
  function onDialogClose() {
    dialogBodyEl?.replaceChildren();
    dialogOpener?.focus();
    dialogOpener = null;
  }

  // ── Split sheet: the margin band set as page content (John, 2026-12-03) ──
  // A plate with a `marginRight` band (the schematic plain) draws its legend,
  // scene key, numbered place key and two citadel insets in a margin that
  // prints at about 5px on screen. Here the map shows the map face alone. The
  // place key, symbol legend and scene key become HTML in body type, read off
  // the sheet's own rendered SVG (same wording, numbering and groups; the
  // legend's swatches are the sheet's own swatch marks). Each inset panel
  // becomes its own map below: its pieces are MOVED out of the sheet into an
  // <svg> whose viewBox is the panel's drawing area, so no id repeats and its
  // numerals keep their hover and focus. The sheet's margin groups stay in the
  // SVG, hidden and aria-hidden, since the HTML carries them. plate.ts and the
  // static renders are untouched.
  let splitSheet = false;
  let bodyEl: HTMLDivElement | undefined;
  type LegendRow = { swatch: string; viewBox: string; text: string };
  type KeyRow = { n: string; label: string; unplaced: boolean };
  type KeyGroup = { title: string; rows: KeyRow[] };
  let legendRows: LegendRow[] = [];
  let keyGroups: KeyGroup[] = [];
  let sceneRows: PlateSceneKey[] = [];
  let insetHosts: Record<string, HTMLDivElement | undefined> = {};
  // Not reactive: each panel's drawing group in its inset map, for the dialog.
  const insetBodies = new Map<string, SVGGElement>();
  // plate.ts's legend row geometry (LEGEND_SWATCH_W 22 plus the 7-unit gap
  // before the text; LEGEND_FONT 9.5 and its 0.35 baseline drop): where a
  // row's swatch sits relative to its text.
  const LEGEND_TEXT_OFFSET = 22 + 7;
  const LEGEND_BASELINE_DROP = 9.5 * 0.35;

  // Everything the panel draws: the sheet, and on a split sheet its inset maps
  // and HTML key rows too.
  function sheetRoot(): HTMLElement | undefined {
    return bodyEl ?? mapEl;
  }

  // A wrapped row is one <text> of <tspan> lines split at single spaces
  // (plate.ts wrapLegendText); one space between them restores the row.
  function textOf(el: Element): string {
    const spans = el.querySelectorAll('tspan');
    return spans.length ? Array.from(spans, (t) => t.textContent ?? '').join(' ') : (el.textContent ?? '');
  }

  function readLegend(g: Element): LegendRow[] {
    const rows: LegendRow[] = [];
    let swatch: Element[] = [];
    for (const child of Array.from(g.children)) {
      if (child.classList.contains('plate-legend-panel')) continue;
      // A row's label is the <text> filled with the text token; what comes
      // before it (an "Aa" sample included) is that row's swatch.
      if (child.tagName.toLowerCase() !== 'text' || child.getAttribute('fill') !== 'var(--text)') {
        swatch.push(child);
        continue;
      }
      const lines = Array.from(child.querySelectorAll('tspan'));
      const anchor = lines[0] ?? child;
      const ys = (lines.length ? lines : [child]).map((t) => Number(t.getAttribute('y')));
      const x = Number(anchor.getAttribute('x')) - LEGEND_TEXT_OFFSET;
      const cy = (Math.min(...ys) + Math.max(...ys)) / 2 - LEGEND_BASELINE_DROP;
      const markup = swatch
        .map((el) => {
          const copy = el.cloneNode(true) as Element;
          copy.removeAttribute('id');
          copy.querySelectorAll('[id]').forEach((e) => e.removeAttribute('id'));
          return copy.outerHTML;
        })
        .join('');
      rows.push({ swatch: markup, viewBox: `${x - 1} ${cy - 8} 24 16`, text: textOf(child) });
      swatch = [];
    }
    return rows;
  }

  function readFeatureKey(g: Element): KeyGroup[] {
    const groups: KeyGroup[] = [];
    for (const child of Array.from(g.children)) {
      if (child.classList.contains('plate-key-heading')) {
        groups.push({ title: child.textContent ?? '', rows: [] });
      } else if (child.classList.contains('plate-key-row') && child.getAttribute('text-anchor') !== 'end') {
        // A row is two <text>s: the right-aligned numeral, then the label.
        groups.at(-1)?.rows.push({
          n: child.getAttribute('data-key-n') ?? '',
          label: textOf(child),
          unplaced: child.hasAttribute('data-unplaced'),
        });
      }
    }
    return groups;
  }

  async function splitMargin() {
    insetBodies.clear();
    insetBadges = [];
    if (!splitSheet || !svgEl || !clipG) return;
    const svg = svgEl;
    const sheet = clipG;
    const legendG = sheet.querySelector(':scope > g.plate-legend');
    const sceneG = sheet.querySelector(':scope > g.plate-scene-key');
    const keyG = sheet.querySelector(':scope > g.plate-feature-key');
    legendRows = legendG ? readLegend(legendG) : [];
    sceneRows = sceneG ? (renderedPlate?.sceneKey ?? []) : [];
    keyGroups = keyG ? readFeatureKey(keyG) : [];
    if (!keyGroups.some((g) => g.rows.some((r) => r.n === keyTabN))) keyTabN = keyGroups[0]?.rows[0]?.n ?? '';
    for (const g of [legendG, sceneG, keyG]) {
      if (!g) continue;
      g.setAttribute('aria-hidden', 'true');
      (g as SVGGElement).style.display = 'none';
      g.querySelectorAll('[tabindex]').forEach((el) => el.removeAttribute('tabindex'));
    }
    // Gather every panel's pieces before any of them moves (panelMembers reads
    // the sheet's own children), then show the map face alone.
    const byId = new Map<string, Element>();
    svg.querySelectorAll('[id]').forEach((el) => byId.set(el.id, el));
    const pieces = panels.map((panel) => ({ panel, members: panelMembers(panel, byId) }));
    svg.setAttribute('viewBox', `0 0 ${plateSize[0]} ${plateSize[1]}`);
    await tick();
    if (svgEl !== svg) return;
    for (const { panel, members } of pieces) {
      const host = insetHosts[panel.id];
      if (!host) continue;
      const inset = document.createElementNS(SVG_NS, 'svg');
      inset.setAttribute('xmlns', SVG_NS);
      inset.setAttribute('viewBox', insetViewBox(panel).join(' '));
      inset.setAttribute('role', 'group');
      inset.setAttribute('aria-label', panel.title);
      inset.setAttribute('class', 'pp-inset-svg');
      const body = document.createElementNS(SVG_NS, 'g');
      body.append(...members);
      // The strip's lettering is cropped off; the HTML caption carries it.
      body.querySelectorAll('text.plate-inset-title').forEach((t) => t.setAttribute('aria-hidden', 'true'));
      inset.append(body);
      host.replaceChildren(inset);
      insetBodies.set(panel.id, body);
      collectInsetBadges(inset, insetViewBox(panel)[2]);
    }
    updateInsetBadges();
    markInsetFocus();
    applyLayerVisibility();
    applyCertaintyVisibility();
  }

  // The panel's drawing area: below its title strip and inside its drawn
  // double frame (4 sheet units in from the panel's edge).
  function insetViewBox(panel: PanelHandle): [number, number, number, number] {
    const [x, y, w, h] = panel.box;
    return [x + 4, y + panel.strip, w - 8, h - panel.strip - 4];
  }

  // Whether `root` draws the place or layer `id`, a layer standing for the
  // place included (dataset comparison, never a selector built from the id:
  // Finding 8).
  function drawsId(root: Element | undefined, id: string): boolean {
    if (!root) return false;
    const placeOf = new Map(plateLayers.map((l) => [l.id, l.placeId]));
    return [root, ...Array.from(root.querySelectorAll('[data-place-id], [data-layer-id]'))].some((el) => {
      const d = (el as SVGElement).dataset ?? {};
      return d.placeId === id || d.layerId === id || placeOf.get(d.layerId ?? '') === id;
    });
  }

  // The citadel panel whose pieces draw `id`, if any (read before the split
  // moves them, so the camera is set in the same tick as before).
  function panelDrawing(id: string): PanelHandle | undefined {
    if (!svgEl) return undefined;
    const byId = new Map<string, Element>();
    svgEl.querySelectorAll('[id]').forEach((el) => byId.set(el.id, el));
    return panels.find((panel) => panelMembers(panel, byId).some((m) => drawsId(m, id)));
  }

  // Focus ids drawn only in an inset: their badges and pins there carry
  // `pp-focus-hit` (kept apart from the hover class, which hover clears).
  let insetFocusIds: string[] = [];
  function markInsetFocus() {
    for (const body of insetBodies.values()) {
      body.querySelectorAll<SVGElement>('[data-place-id], [data-layer-id]').forEach((el) => {
        const hit = insetFocusIds.some((id) => el.dataset.placeId === id || el.dataset.layerId === id);
        el.classList.toggle('pp-focus-hit', hit);
      });
    }
  }

  // The place key is ONE tab stop (roving tabindex): the row numbered
  // `keyTabN` takes Tab, and Up/Down/Home/End move between the shown rows,
  // so a keyboard reader does not tab through 42 rows to reach Enlarge.
  let placeKeyEl: HTMLDetailsElement | undefined;
  let keyTabN = '';
  function visibleKeyRows(): HTMLElement[] {
    if (!placeKeyEl) return [];
    return Array.from(placeKeyEl.querySelectorAll<HTMLElement>('li.plate-key-row')).filter((r) => r.style.display !== 'none');
  }
  function onKeyRowKeydown(e: KeyboardEvent) {
    const rows = visibleKeyRows();
    const i = rows.indexOf(e.currentTarget as HTMLElement);
    let j: number;
    if (e.key === 'ArrowDown') j = Math.min(rows.length - 1, i + 1);
    else if (e.key === 'ArrowUp') j = Math.max(0, i - 1);
    else if (e.key === 'Home') j = 0;
    else if (e.key === 'End') j = rows.length - 1;
    else return;
    e.preventDefault();
    const target = rows[j];
    if (!target) return;
    keyRowPointerDown = false;
    keyTabN = target.dataset.keyN ?? keyTabN;
    target.focus();
  }

  function lightKeyRow(n: string) {
    const badge = findBadgeByKeyN(n);
    if (badge) activateBadge(badge);
  }

  // A key row focused from the keyboard, its numeral on the map face cut off
  // by the zoomed view: pan (same zoom, clamped as ever) to centre it. Not at
  // zoom 1, not for a mouse press or hover, not for an inset's numeral. The
  // pan is a jump, never animated.
  // The flag is cleared by the focus it caused, or by any key press (a Tab
  // into the key after a press that focused nothing), never by the previous
  // row's focusout, which fires between a press and the next row's focusin.
  let keyRowPointerDown = false;
  function revealKeyBadge(n: string) {
    if (camK <= 1 || !cameraG) return;
    const badge = findBadgeByKeyN(n);
    if (!badge || !cameraG.contains(badge)) return;
    const circle = badge.querySelector('circle');
    const [cx, cy, r] = ['cx', 'cy', 'r'].map((a) => parseFloat(circle?.getAttribute(a) ?? ''));
    if (!Number.isFinite(cx) || !Number.isFinite(cy)) return;
    // Badges keep their screen size under zoom, enlarged by their boost; pad by
    // the painted disc (radius plus the widest stroke, as plate-badge-size counts it).
    const boost = labelWrappers.find((w) => w.badge && w.el.contains(badge))?.boost ?? 1;
    const pad = Number.isFinite(r) ? (r + BADGE_STROKE / 2) * boost : 0;
    const [w, h] = plateSize;
    const [x, y] = [camTx + camK * cx, camTy + camK * cy];
    if (x - pad >= 0 && x + pad <= w && y - pad >= 0 && y + pad <= h) return;
    setCamera(camK, w / 2 - camK * cx, h / 2 - camK * cy);
  }

  let mapEl: HTMLDivElement | undefined;

  $: aspectRatio = `${plateSize[0]} / ${plateSize[1]}`;

  // Set only in the plate.ts (non-shield) branch of load() -- inputs
  // computeCamera needs to frame `focusIds` once the camera is set up.
  let focusPlate: Plate | undefined;
  let focusViewport: Viewport | undefined;
  let focusLabelBoxes: Record<string, LabelBox> = {};

  // 2026-09-03, stage 6 review (F3): `load` has no sequence check, so a
  // slower earlier fetch (kicked off before `plateId` changed) can resolve
  // AFTER the newer one and paint the wrong plate/camera. Not a current click
  // path (MapsPage mounts one instance per tab) but a trap for any future
  // caller that flips `plateId` on a live instance. Bump on every call;
  // ignore a completion whose generation has gone stale.
  let loadGeneration = 0;

  // One render of a parsed plate.ts plate into the panel's state — shared by
  // load() and toggleGroup(), which re-renders with a different set of layer
  // groups shown.
  function paintPlate(plate: Plate, placesForPlate: PlatePlace[]) {
    const result = renderPlate(plate, placesForPlate, {
      showLayerGroups: shownGroupIds(), cameraGroup: true, furniture: false,
    });
    renderedPlate = plate;
    svgMarkup = result.svg;
    plateTitle = plate.title;
    isDraft = plate.status === 'draft';
    // A margin band means a split sheet: the map shows the face alone.
    splitSheet = result.frame[0] < plate.size[0];
    plateSize = splitSheet ? result.frame : plate.size;
    faceInsetPct =
      !splitSheet && plate.size[0] > 0 ? Math.max(0, ((plate.size[0] - result.frame[0]) / plate.size[0]) * 100) : 0;
    furniture = plateFurniture(plate, result.viewport);
    unlocated = result.unlocated;
    offCanvas = result.offCanvas;
    drawnByLayer = result.drawnByLayer;
    plateLayers = plate.layers;
    // Pinned/located count only -- `drawnByLayer` places are visibly
    // drawn but never pinned, so they must not inflate this the way
    // they would if only unlocated/offCanvas were subtracted; nor must a
    // place behind a layer-group switch.
    const locatedCount =
      placesForPlate.length -
      result.unlocated.length -
      result.offCanvas.length -
      result.drawnByLayer.length -
      result.layerGroupHidden.length;
    hasConjectural = plate.kind === 'schematic' && locatedCount > 0;
    focusPlate = plate;
    focusViewport = result.viewport;
    focusLabelBoxes = result.labelBoxes;
  }

  async function load(id: string, placesForPlate: PlatePlace[], focusIdsForPlate: string[]) {
    const generation = ++loadGeneration;
    status = 'loading';
    errorMessage = '';
    svgMarkup = '';
    unlocated = [];
    offCanvas = [];
    drawnByLayer = [];
    plateLayers = [];
    panels = [];
    faceInsetPct = 0;
    splitSheet = false;
    legendRows = [];
    keyGroups = [];
    sceneRows = [];
    layerCategories = [];
    layerGroups = [];
    groupVisible = {};
    renderedPlate = undefined;
    hasConjectural = false;
    furniture = {};
    scaleCssPxPerSheetUnit = 0;
    currentPlaces = placesForPlate;
    focusPlate = undefined;
    focusViewport = undefined;
    focusLabelBoxes = {};
    insetFocusIds = [];

    try {
      const raw = await fetchPlate(id);
      // Stale completion: `plateId` moved on again while this fetch was in
      // flight, and a newer `load()` call already claimed the generation.
      // Drop this result rather than let it paint over the newer one.
      if (generation !== loadGeneration) return;
      if (!raw) {
        status = 'missing';
        return;
      }

      // Route on the raw shape (see module doc comment) before touching any
      // PlateFile-typed field.
      const rawRecord = raw as unknown as Record<string, unknown>;
      if (Array.isArray(rawRecord.bands)) {
        const shield = raw as unknown as ShieldPlate;
        const result = renderShield(shield);
        svgMarkup = result.svg;
        plateTitle = shield.title;
        isDraft = shield.status === 'draft';
        plateSize = shield.size;
        faceInsetPct = 0;
      } else {
        const plate = parsePlate(raw);
        layerGroups = plate.layerGroups ?? [];
        // A focus id inside a group switches that group on: the site would
        // otherwise be framed on a sheet that does not draw it.
        const focused = new Set(focusIdsForPlate);
        // The renderer hides a grouped layer's own `placeId` with the group too.
        const layerPlaceId = new Map(plate.layers.map((l) => [l.id, l.placeId]));
        groupVisible = Object.fromEntries(
          layerGroups.map((g) => [
            g.id,
            g.default !== 'off' ||
              [...g.placeIds, ...g.layerIds, ...g.layerIds.map((lid) => layerPlaceId.get(lid))].some(
                (pid) => pid !== undefined && focused.has(pid),
              ),
          ]),
        );
        paintPlate(plate, placesForPlate);
        const present = new Set(plate.layers.map((l) => layerCategory(l)).filter((c): c is LayerCategory => c !== null));
        layerCategories = CATEGORY_ORDER.filter((c) => present.has(c));
        categoryVisible = { relief: true, river: true, coast: true };
      }

      status = 'ready';
      await tick();
      if (generation !== loadGeneration) return;
      applyLayerVisibility();
      applyCertaintyVisibility();
      setupCamera();
      scanPanels();
      // A focus id drawn only in a citadel inset (the Scaean Gate) is not on
      // the map face: the camera frames the face ids alone, and the inset ids
      // are lit in their inset map, the first such map scrolled into view.
      const insetOf = new Map<string, PanelHandle>();
      for (const id of focusIdsForPlate) {
        const panel = splitSheet && !drawsId(cameraG, id) ? panelDrawing(id) : undefined;
        if (panel) insetOf.set(id, panel);
      }
      // On a split sheet an id drawn nowhere neither frames the face nor
      // blocks the inset scroll.
      const onFace = focusIdsForPlate.filter((id) => !insetOf.has(id) && (!splitSheet || drawsId(cameraG, id)));
      if (onFace.length && focusPlate && focusViewport) {
        const cam = computeCamera(focusPlate, focusViewport, onFace, {
          places: placesForPlate,
          labelBoxes: focusLabelBoxes,
          maxScale: CAM_MAX_K,
          showLayerGroups: shownGroupIds(),
        });
        setCamera(cam.scale, cam.tx, cam.ty);
      }
      // The camera only ever frames the map face, so the split can follow it.
      insetFocusIds = [...insetOf.keys()];
      await splitMargin();
      if (generation !== loadGeneration) return;
      const firstInset = insetOf.values().next().value;
      if (firstInset && !onFace.length && scrollToFocusInset) {
        const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
        insetHosts[firstInset.id]
          ?.closest('figure')
          ?.scrollIntoView?.({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' });
      }
    } catch (e) {
      // 2026-09-03, stage 6 verification: a stale REJECTION must be dropped
      // too, or an old fetch failing late paints an error over the newer load.
      if (generation !== loadGeneration) return;
      status = 'error';
      errorMessage = e instanceof Error ? e.message : String(e);
    }
  }

  // Re-fetches whenever the id, places, or focusIds changes (a mounted
  // instance switching plates, or MapsPage picking up a new `?focus=`) as
  // well as on first mount.
  $: load(plateId, places, focusIds);
</script>

<svelte:window on:keydown|capture={() => (keyRowPointerDown = false)} on:resize={resizeMap} />

<div class="pp-root">
  {#if status === 'ready' && isDraft && showDraftBadge}
    <span class="draft-badge" title="AI-drafted apparatus, pending review">Draft</span>
  {/if}

  {#if status === 'loading'}
    <p class="pp-status">Loading the plate…</p>
  {:else if status === 'missing'}
    <p class="pp-status pp-missing">{title ? `${title} hasn't` : "This plate hasn't"} been drawn yet.</p>
  {:else if status === 'error'}
    <p class="pp-status pp-error">Couldn't load this plate{errorMessage ? `: ${errorMessage}` : '.'}</p>
  {:else}
    <div class="pp-body" class:pp-split={splitSheet} bind:this={bodyEl}>
      <div class="pp-map-col">
        <div class="pp-map-frame" bind:this={mapFrameEl}>
          <!-- svelte-ignore a11y_no_noninteractive_tabindex -- role="application" is not in
               svelte's built-in "interactive roles" list (its ARIA superclass is `structure`,
               not `widget`), but this IS a custom keyboard-driven widget by design: drag to
               pan, wheel/+/- to zoom, arrow keys to pan, 0/Home to reset (see the camera
               section in the script). -->
          <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
          <div
            class="pp-map"
            style="aspect-ratio: {aspectRatio};"
            bind:this={mapEl}
            tabindex="0"
            role="application"
            aria-roledescription="Pannable, zoomable map"
            aria-label="{plateTitle || title || 'Plate'} map. Drag or use the arrow keys to pan; + and - (or the buttons below) to zoom; 0 to reset."
            on:wheel={onWheel}
            on:pointerdown={onPointerDown}
            on:pointermove={onPointerMove}
            on:pointerup={onPointerUp}
            on:pointercancel={onPointerUp}
            on:keydown={onMapKeydown}
          >
            <!-- eslint-disable-next-line svelte/no-at-html-tags -->
            {@html svgMarkup}
          </div>
          {#each splitSheet ? [] : panels as panel (panel.id)}
            <button
              type="button"
              class="pp-panel-enlarge"
              style="left: {panel.left}%; top: {panel.top}%; width: {panel.width}%; height: {panel.height}%;"
              aria-label="Enlarge {panel.title}"
              aria-haspopup="dialog"
              on:click={(e) => openPanel(panel, e.currentTarget)}
            >
              <svg class="pp-enlarge-glyph" viewBox="0 0 12 12" aria-hidden="true" focusable="false">
                <path d="M7 1h4v4M11 1 7 5M5 11H1V7M1 11l4-4" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </button>
          {/each}
          <div class="pp-cam-controls" style="--pp-face-inset: {faceInsetPct}%;" role="group" aria-label="Zoom controls">
            <button type="button" class="pp-cam-btn" on:click={() => zoomBy(1 / ZOOM_STEP)} aria-label="Zoom out">&minus;</button>
            <button type="button" class="pp-cam-btn" on:click={resetCamera} aria-label="Reset map view">Reset</button>
            <button type="button" class="pp-cam-btn" on:click={() => zoomBy(ZOOM_STEP)} aria-label="Zoom in">+</button>
          </div>
        </div>

        {#if scaleBars.length || furniture.north || furniture.elevation}
          <div class="pp-furniture">
            {#if scaleBars.length}
              <svg
                width={Math.max(90, ...scaleBars.map((bar) => Math.ceil(bar.px + scaleStart + 4 + 6.5 * `${bar.length} ${bar.unit}`.length)))}
                height="42"
                overflow="visible"
                role="img"
                aria-label="Scale: {scaleBars.map((bar) => `${bar.length} ${bar.unit}`).join('; ')}"
              >
                <text x={scaleStart} y="11" text-anchor="middle">0</text>
                {#each scaleBars as bar, i (bar.unit)}
                  {@const y = 17 + i * scaleHeight}
                  {#each [1, 3] as segment (segment)}
                    <rect x={scaleStart + segment * bar.px / 4} {y} width={bar.px / 4} height={scaleHeight} fill="var(--flaxman-ink)" />
                  {/each}
                  <rect class="pp-scale-outline" x={scaleStart} {y} width={bar.px} height={scaleHeight} fill="none" stroke="var(--flaxman-ink)" stroke-width="0.6" />
                  <path d="M {scaleStart} {y - 2} v 8 M {scaleStart + bar.px} {y - 2} v 8" fill="none" stroke="var(--flaxman-ink)" stroke-width="0.6" />
                  <text x={scaleStart + bar.px + 4} y={i === 0 ? 11 : 39}>{bar.length} {bar.unit}</text>
                {/each}
              </svg>
            {/if}
            {#if furniture.north}
              <div class="pp-north" role="img" aria-label={furniture.north.caption}>
                <svg width="28" height="25" aria-hidden="true">
                  <g transform="rotate({furniture.north.rotationDeg} 14 12)">
                    <path d="M 14 3 L 18 21 L 14 17 Z" fill="var(--flaxman-ink)" />
                    <path d="M 14 3 L 10 21 L 14 17 Z" fill="none" stroke="var(--flaxman-ink)" stroke-width="0.7" stroke-linejoin="round" />
                  </g>
                </svg>
                <span class="pp-north-caption">{furniture.north.caption}</span>
              </div>
            {/if}
            {#if furniture.elevation}
              {@const { title, levels, fills, ticks } = furniture.elevation}
              {@const rampWidth = fills.length * elevationCell}
              <svg width={Math.max(110, rampWidth + 2 * elevationStart)} height="42" role="group" aria-label={title}>
                <text x={elevationStart} y="11">{title}</text>
                {#each fills as fill, i (i)}
                  <rect x={elevationStart + i * elevationCell} y="17" width={elevationCell} height="8" {fill} />
                {/each}
                <rect x={elevationStart} y="17" width={rampWidth} height="8" fill="none" stroke="var(--plate-contour)" stroke-width="0.5" stroke-opacity="0.55" />
                <text x={elevationStart} y="39" text-anchor="middle">0</text>
                {#each ticks as i (i)}
                  <text x={elevationStart + (i + 1) * elevationCell} y="39" text-anchor="middle">{levels[i]}</text>
                {/each}
              </svg>
            {/if}
          </div>
        {/if}

        {#if layerCategories.length}
          <div class="pp-toggles" role="group" aria-label="Plate layers">
            {#each layerCategories as category (category)}
              <label class="pp-toggle">
                <input
                  type="checkbox"
                  checked={categoryVisible[category] !== false}
                  on:change={(e) => toggleCategory(category, (e.currentTarget as HTMLInputElement).checked)}
                />
                Show {CATEGORY_LABEL[category]}
              </label>
            {/each}
          </div>
        {/if}

        {#if currentPlaces.length}
          <div class="pp-toggles pp-certainty-filter" role="group" aria-label="Filter by certainty">
            {#each CERTAINTY_TIERS as tier (tier)}
              <label class="pp-toggle">
                <input
                  type="checkbox"
                  checked={certaintyVisible[tier] !== false}
                  on:change={(e) => toggleCertainty(tier, (e.currentTarget as HTMLInputElement).checked)}
                />
                {tier}
              </label>
            {/each}
          </div>
        {/if}

        {#if layerGroups.length}
          <div class="pp-toggles pp-layer-groups" role="group" aria-label="Optional layers">
            {#each layerGroups as group (group.id)}
              <label class="pp-toggle">
                <input
                  type="checkbox"
                  checked={groupVisible[group.id] === true}
                  on:change={(e) => toggleGroup(group.id, (e.currentTarget as HTMLInputElement).checked)}
                />
                Show {group.title.toLowerCase()}
              </label>
            {/each}
          </div>
        {/if}

        <div class="pp-legend" aria-label="Certainty legend">
          <span class="pp-legend-item"><span class="pp-mark certain" aria-hidden="true"></span>certain</span>
          <span class="pp-legend-item"><span class="pp-mark traditional" aria-hidden="true"></span>traditional</span>
          <span class="pp-legend-item"><span class="pp-mark speculative" aria-hidden="true"></span>speculative</span>
          <span class="pp-legend-item"><span class="pp-mark mythical" aria-hidden="true"></span>mythical</span>
          {#if hasConjectural}
            <span class="pp-legend-item"><span class="pp-mark conjectural" aria-hidden="true"></span>conjectural position</span>
          {/if}
        </div>
      </div>

      {#if splitSheet && keyGroups.length}
        <details class="pp-placekey" open bind:this={placeKeyEl}>
          <summary><h2>Place key</h2></summary>
          {#each keyGroups as group, gi (gi)}
            <h3 class="pp-key-heading">{group.title}</h3>
            <ol class="pp-key-list">
              {#each group.rows as row (row.n)}
                <!-- svelte-ignore a11y_no_noninteractive_tabindex a11y_no_noninteractive_element_interactions -- a
                     key row is a focus target by design, as the sheet's own key rows were:
                     focusing it lights the numeral it names on the map (lightKeyRow). The
                     key is one tab stop; arrows move between rows (onKeyRowKeydown). -->
                <li
                  class="plate-key-row"
                  class:pp-key-unplaced={row.unplaced}
                  data-key-n={row.n}
                  data-unplaced={row.unplaced ? '1' : undefined}
                  tabindex={row.n === keyTabN ? 0 : -1}
                  on:mouseenter={() => lightKeyRow(row.n)}
                  on:mouseleave={deactivateBadge}
                  on:pointerdown={() => (keyRowPointerDown = true)}
                  on:focusin={() => {
                    keyTabN = row.n;
                    if (!keyRowPointerDown) revealKeyBadge(row.n);
                    keyRowPointerDown = false;
                    lightKeyRow(row.n);
                  }}
                  on:focusout={deactivateBadge}
                  on:keydown={onKeyRowKeydown}
                ><span class="pp-key-n">{row.n}</span><span class="pp-key-label">{row.label}</span></li>
              {/each}
            </ol>
          {/each}
        </details>
      {/if}

      {#if splitSheet && panels.length}
        <div class="pp-insets">
          {#each panels as panel (panel.id)}
            {@const vb = insetViewBox(panel)}
            <figure class="pp-inset" style="flex: {vb[2] / vb[3]} 1 0;">
              <figcaption class="pp-inset-head">
                <div class="pp-inset-titles">
                  <h2 class="pp-inset-title">{panel.lines[0]}</h2>
                  {#each panel.lines.slice(1) as line, li (li)}
                    <p class="pp-inset-line">{line}</p>
                  {/each}
                </div>
                <button
                  type="button"
                  class="pp-panel-enlarge pp-inset-enlarge"
                  aria-label="Enlarge {panel.title}"
                  aria-haspopup="dialog"
                  on:click={(e) => openPanel(panel, e.currentTarget)}
                >
                  <svg class="pp-enlarge-glyph" viewBox="0 0 12 12" aria-hidden="true" focusable="false">
                    <path d="M7 1h4v4M11 1 7 5M5 11H1V7M1 11l4-4" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>
                  </svg>
                  Enlarge
                </button>
              </figcaption>
              <div class="pp-inset-map" style="aspect-ratio: {vb[2]} / {vb[3]};" bind:this={insetHosts[panel.id]}></div>
            </figure>
          {/each}
        </div>
      {/if}

      {#if splitSheet && (legendRows.length || sceneRows.length)}
        <div class="pp-keys">
          {#if legendRows.length}
            <section class="pp-symbols">
              <h2>Symbols</h2>
              <ul class="pp-symbol-list">
                {#each legendRows as row, ri (ri)}
                  <li>
                    <svg class="pp-swatch" viewBox={row.viewBox} aria-hidden="true" focusable="false">
                      <!-- eslint-disable-next-line svelte/no-at-html-tags -->
                      {@html row.swatch}
                    </svg>
                    <span>{row.text}</span>
                  </li>
                {/each}
              </ul>
            </section>
          {/if}
          {#if sceneRows.length}
            <section class="pp-scenes">
              <h2>Scenes</h2>
              <ul class="pp-scene-list">
                {#each sceneRows as row (row.letter)}
                  <li><b class="pp-scene-letter">{row.letter}</b> — {row.title} — <span class="pp-scene-ref">{row.ref}</span></li>
                {/each}
              </ul>
            </section>
          {/if}
        </div>
      {/if}

      {#if unlocated.length || offCanvas.length || drawnByLayer.length}
        <div class="pp-honesty-lists">
          {#if offCanvas.length}
            <div class="pp-unlocated pp-offcanvas">
              <h2>Off this sheet ({offCanvas.length})</h2>
              <p class="pp-unlocated-caption">
                A known place — just outside this sheet's frame. See another map for it.
              </p>
              <ul>
                {#each offCanvas as p (p.id)}
                  <li>{p.name}{#if p.certainty}{' '}<span class="pp-tier-word">({p.certainty})</span>{/if}</li>
                {/each}
              </ul>
            </div>
          {/if}

          {#if drawnByLayer.length}
            <div class="pp-unlocated pp-drawn-by-layer">
              <h2>Drawn as part of the map ({drawnByLayer.length})</h2>
              <p class="pp-unlocated-caption">
                Carried by the map's own linework — a wall, a region — rather than by its own pin.
              </p>
              <ul>
                {#each drawnByLayer as p (p.id)}
                  <li>{p.name}{#if p.certainty}{' '}<span class="pp-tier-word">({p.certainty})</span>{/if}</li>
                {/each}
              </ul>
            </div>
          {/if}

          {#if unlocated.length}
            <div class="pp-unlocated">
              <h2>Named, not drawn ({unlocated.length})</h2>
              <p class="pp-unlocated-caption">
                Named in the poem, but with no defensible position for this plate to draw.
              </p>
              <ul>
                {#each unlocated as p (p.id)}
                  <li>{p.name}{#if p.certainty}{' '}<span class="pp-tier-word">({p.certainty})</span>{/if}</li>
                {/each}
              </ul>
            </div>
          {/if}
        </div>
      {/if}
      {#if tipVisible}
        <div class="pp-tip" role="tooltip" style="left: {tipLeft}px; top: {tipTop}px;">{tipText}</div>
      {/if}
    </div>
  {/if}
  <!-- Full-size view of one citadel panel (see openPanel). Native <dialog>:
       showModal() makes the rest of the page inert, Esc closes it, and the
       close handler returns focus to the Enlarge button. -->
  <dialog
    class="pp-dialog"
    bind:this={dialogEl}
    aria-label={dialogTitle}
    style="--pp-dialog-aspect: {dialogAspect};"
    on:close={onDialogClose}
  >
    <div class="pp-dialog-head">
      <h2 class="pp-dialog-title">{dialogTitle}</h2>
      <button type="button" class="pp-dialog-close" on:click={closePanel}>Close</button>
    </div>
    <div class="pp-dialog-body" bind:this={dialogBodyEl}></div>
  </dialog>
</div>

<style>
  .pp-root { display: flex; flex-direction: column; gap: 0.6rem; }
  .pp-root > .draft-badge { align-self: flex-start; }

  .pp-status { margin: 0; font-family: var(--font-ui); font-size: 0.85rem; color: var(--text-mid); }
  .pp-status.pp-missing { font-style: italic; }
  .pp-status.pp-error { color: var(--error); }

  /* position: relative hosts the numeral tooltip (.pp-tip), which can point
     at a badge in the map or in a split sheet's inset maps. */
  .pp-body { position: relative; display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(200px, 1fr); gap: 1rem; align-items: start; }
  @media (max-width: 860px) { .pp-body { grid-template-columns: 1fr; } }

  /* Split sheet (a plate with a margin band): the map face beside the place
     key, the citadel insets as their own maps below, then symbols and scenes,
     then the place lists. One column on a phone, in that order. */
  .pp-body.pp-split {
    grid-template-columns: minmax(0, 1.7fr) minmax(15rem, 1fr);
    grid-template-areas: 'map key' 'insets insets' 'keys keys' 'lists lists';
    gap: 2rem 1.75rem;
  }
  .pp-split > .pp-map-col { grid-area: map; }
  .pp-split > .pp-placekey { grid-area: key; }
  .pp-split > .pp-insets { grid-area: insets; }
  .pp-split > .pp-keys { grid-area: keys; }
  .pp-split > .pp-honesty-lists {
    grid-area: lists;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr));
    gap: 1.5rem;
  }
  @media (max-width: 860px) {
    .pp-body.pp-split {
      grid-template-columns: minmax(0, 1fr);
      grid-template-areas: 'map' 'key' 'insets' 'keys' 'lists';
    }
  }

  .pp-placekey, .pp-keys { font-family: var(--font-ui); font-size: 0.875rem; line-height: 1.4; color: var(--text); min-width: 0; }
  .pp-placekey summary { cursor: pointer; }
  .pp-placekey summary:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .pp-placekey summary h2 { display: inline; }
  .pp-placekey h2, .pp-keys h2 { margin: 0 0 0.4rem; font-family: var(--font-display); font-size: 1.05rem; font-weight: 600; color: var(--text); }
  .pp-key-heading {
    margin: 0.85rem 0 0.2rem;
    font-size: 0.875rem;
    font-weight: 600;
    font-variant: small-caps;
    letter-spacing: 0.03em;
    color: var(--text-mid);
  }
  .pp-key-list { list-style: none; margin: 0; padding: 0; }
  .pp-key-list li {
    display: grid;
    grid-template-columns: 1.6rem minmax(0, 1fr);
    column-gap: 0.55rem;
    padding: 0.08rem 0.3rem;
    border-radius: var(--radius-1);
  }
  .pp-key-n { text-align: right; font-weight: 600; font-variant-numeric: tabular-nums; color: var(--text-mid); }
  .pp-key-list li.pp-key-unplaced { color: var(--text-mid); }
  .pp-key-list li:global(.plate-key-active),
  .pp-key-list li:global(.plate-key-active) .pp-key-n { color: var(--accent); }
  .pp-key-list li:global(.plate-key-active) { font-weight: 600; }
  .pp-key-list li:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }

  .pp-insets { display: flex; gap: 1.75rem; align-items: stretch; }
  @media (max-width: 860px) { .pp-insets { flex-direction: column; } }
  .pp-inset { margin: 0; min-width: 0; display: flex; flex-direction: column; gap: 0.6rem; }
  .pp-inset-head { flex: 1 0 auto; display: flex; align-items: flex-start; justify-content: space-between; gap: 0.75rem; }
  .pp-inset-titles { min-width: 0; }
  .pp-inset-title { margin: 0; font-family: var(--font-display); font-size: 1.05rem; font-weight: 600; color: var(--text); }
  .pp-inset-line { margin: 0.15rem 0 0; font-family: var(--font-ui); font-size: 0.875rem; line-height: 1.4; color: var(--text-mid); }
  .pp-panel-enlarge.pp-inset-enlarge {
    position: static;
    flex: none;
    align-items: center;
    gap: 0.35rem;
    padding: 0.3rem 0.6rem;
    font-family: var(--font-ui);
    font-size: 0.8rem;
    font-weight: 600;
    color: var(--text);
    border-color: var(--edge-ui);
    border-radius: var(--radius-1);
  }
  .pp-inset-map { border: 1px solid var(--border); border-radius: var(--radius-1); overflow: hidden; background: var(--page-bg); }
  .pp-inset-map :global(svg) { display: block; width: 100%; height: 100%; }

  .pp-keys { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 1.75rem; }
  @media (max-width: 860px) { .pp-keys { grid-template-columns: minmax(0, 1fr); } }
  .pp-symbol-list { list-style: none; margin: 0; padding: 0; columns: 3 13rem; column-gap: 1.25rem; }
  .pp-symbol-list li { display: flex; align-items: center; gap: 0.5rem; padding: 0.12rem 0; break-inside: avoid; }
  .pp-swatch { width: 2.25rem; height: 1.5rem; flex: none; overflow: visible; }
  .pp-scene-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.5rem; }
  .pp-scene-letter { font-weight: 700; }
  .pp-scene-ref { color: var(--text-mid); }

  .pp-map-col { display: flex; flex-direction: column; gap: 0.6rem; min-width: 0; }
  .pp-map-frame { position: relative; }
  .pp-map {
    overflow: hidden;
    border: 1px solid var(--border);
    border-radius: var(--radius-1);
    background: var(--page-bg);
    /* Pan/zoom target: wheel to zoom, drag to pan, arrow keys to pan,
       +/-/0 to zoom/reset (see the camera section in the script). touch-
       action: none stops the browser's own touch-scroll/pinch from
       fighting the pointer handlers that implement panning here. */
    touch-action: none;
    cursor: grab;
  }
  .pp-map:active { cursor: grabbing; }
  .pp-map:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
  .pp-map :global(svg) { display: block; width: 100%; height: 100%; }
  .pp-furniture {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 16px;
    margin-top: 2px;
  }
  .pp-furniture text, .pp-north-caption {
    font-family: var(--font-ui);
    font-size: 11px;
    fill: var(--text-mid);
    color: var(--text-mid);
  }
  .pp-north { display: grid; justify-items: center; }
  .pp-north-caption { letter-spacing: 0.6px; line-height: 1.3; text-align: center; }
  @media (max-width: 700px) {
    .pp-furniture text, .pp-north-caption { font-size: 10px; }
  }
  @media print {
    .pp-map-frame { break-after: avoid; }
    .pp-furniture { break-inside: avoid; print-color-adjust: exact; }
  }
  /* The camera group's own contents (ships, waterlines, relief, pins) are
     meant to magnify under zoom -- only .pp-label-descale (wrapped around
     every .plate-label and .plate-key-badge by setupCamera) is ever given a
     counter-transform. */
  .pp-map :global(.pp-camera) { will-change: transform; }
  /* Tier-2 labels (stage 5a, 2026-09-02): hidden until the panel is
     actually zoomed in (`.plate-zoomed`, toggled on the svg root by
     applyCamera at camK >= 2.5) -- a tier-2 label's own leader (plate.ts's
     leaderElement) hides with it, never left dangling. */
  .pp-map :global(svg .plate-label-tier2),
  .pp-map :global(svg .plate-leader-tier2),
  .pp-inset-map :global(svg .plate-label-tier2),
  .pp-inset-map :global(svg .plate-leader-tier2) { display: none; }
  .pp-map :global(svg.plate-zoomed .plate-label-tier2),
  .pp-map :global(svg.plate-zoomed .plate-leader-tier2) { display: inline; }

  .pp-cam-controls {
    position: absolute;
    /* Over the map face, not the sheet: --pp-face-inset is the right margin
       band's share of the sheet's width (set inline), so the controls end
       where the face ends and never cover a panel, key or legend. */
    right: calc(var(--pp-face-inset, 0%) + 0.5rem);
    bottom: 0.5rem;
    display: flex;
    gap: 0.3rem;
  }
  .pp-cam-btn {
    min-width: 1.9rem;
    padding: 0.25rem 0.5rem;
    font-family: var(--font-ui);
    font-size: 0.8rem;
    font-weight: 600;
    line-height: 1;
    background: var(--col-bg);
    color: var(--text);
    border: 1px solid var(--edge-ui);
    border-radius: var(--radius-1);
    cursor: pointer;
  }
  .pp-cam-btn:hover { border-color: var(--accent); color: var(--accent); }
  .pp-cam-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

  /* Enlarge button: laid over a citadel panel's title strip. Transparent, so
     the panel's own lettering shows; the glyph sits at the strip's right end,
     clear of the title. */
  .pp-panel-enlarge {
    position: absolute;
    display: flex;
    align-items: flex-start;
    justify-content: flex-end;
    padding: 0.3rem 0.35rem;
    margin: 0;
    background: transparent;
    color: var(--text-mid);
    border: 1px solid transparent;
    border-radius: 3px;
    cursor: pointer;
  }
  .pp-panel-enlarge:hover { border-color: var(--accent); color: var(--accent); }
  .pp-panel-enlarge:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; color: var(--accent); }
  .pp-enlarge-glyph { width: 0.8rem; height: 0.8rem; flex: none; }

  /* The dialog is as tall as the viewport allows and as wide as the panel's
     aspect asks (--pp-dialog-aspect is width / height), never wider than the
     viewport. The 6rem allowance is the head strip plus the dialog's margin. */
  .pp-dialog {
    /* The site's reset zeroes margins, which would pin a modal dialog to the
       top-left; auto centres it in the viewport again. */
    margin: auto;
    padding: 0;
    border: 1px solid var(--border);
    border-radius: var(--radius-2);
    background: var(--popup-bg);
    color: var(--text);
    font-family: var(--font-ui);
    max-width: none;
    max-height: none;
    width: min(96vw, calc((100vh - 6rem) * var(--pp-dialog-aspect, 1)));
    width: min(96vw, calc((100dvh - 6rem) * var(--pp-dialog-aspect, 1)));
    box-shadow: var(--popup-shadow);
  }
  .pp-dialog::backdrop { background: rgba(0, 0, 0, 0.4); }
  .pp-dialog-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding: 0.5rem 0.75rem;
  }
  .pp-dialog-title { margin: 0; font-size: 1.05rem; color: var(--text); }
  .pp-dialog-close {
    min-height: 2rem;
    padding: 0.25rem 0.7rem;
    font-family: var(--font-ui);
    font-size: 0.6875rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    background: transparent;
    color: var(--text);
    border: 1px solid var(--edge-ui);
    border-radius: var(--radius-1);
    cursor: pointer;
  }
  .pp-dialog-close:hover { border-color: var(--accent); color: var(--accent); }
  .pp-dialog-close:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .pp-dialog-body :global(svg) { display: block; width: 100%; height: auto; }

  /* Numbered feature key (stage 5c): tooltip is an HTML element positioned
     from the badge's own getBoundingClientRect() (see showTooltip) --
     never SVG <text>, so font/AA/tokens are the same as the rest of the
     chrome, not the map's own halo-stroked lettering. */
  .pp-tip {
    position: absolute;
    transform: translate(-50%, calc(-100% - 8px));
    max-width: 220px;
    padding: 0.3rem 0.5rem;
    font-family: var(--font-ui);
    font-size: 0.78rem;
    line-height: 1.3;
    color: var(--text);
    background: var(--col-bg);
    border: 1px solid var(--border);
    border-radius: var(--radius-1);
    box-shadow: var(--shadow-1);
    pointer-events: none;
    z-index: 1;
    white-space: normal;
  }
  /* Badge <-> key-row hover/focus (wireFeatureKey): a badge's own circle
     gets the accent stroke a Greek token's hover state already uses
     elsewhere in the reader; the matching key row and pin get the same
     accent, so all three read as one highlighted feature. */
  .pp-map :global(.plate-key-badge.plate-key-active circle),
  .pp-inset-map :global(.plate-key-badge.plate-key-active circle) {
    stroke: var(--accent);
    stroke-width: 1.6;
  }
  .pp-map :global(.plate-key-badge:focus-visible),
  .pp-inset-map :global(.plate-key-badge:focus-visible) { outline: 2px solid var(--accent); outline-offset: 1px; }
  .pp-map :global(.plate-key-row.plate-key-active) { fill: var(--accent); font-weight: 600; }
  .pp-map :global(.plate-key-row:focus-visible) { outline: 2px solid var(--accent); outline-offset: 1px; }
  .pp-map :global(.plate-tradition-target:focus-visible) { outline: 2px solid var(--accent); outline-offset: 1px; }
  /* A place's mark is a circle, an open square (speculative, conjectural),
     or a teardrop pin (a path); light whichever shape it is. A layer keeps
     the circle-only rule, so a wall or road is never stroked whole. */
  /* Never a numbered badge's disc: it keeps the 1.6 highlight stroke that
     plate-badge-size's overlap cap allows for (BADGE_STROKE). */
  .pp-map :global([data-place-id].plate-key-active:not(.plate-key-badge) :is(circle, rect, path):not(.plate-key-badge *)),
  .pp-map :global([data-layer-id].plate-key-active:not(.plate-key-badge) circle:not(.plate-key-badge *)),
  .pp-inset-map :global([data-place-id].plate-key-active:not(.plate-key-badge) :is(circle, rect, path):not(.plate-key-badge *)),
  .pp-inset-map :global([data-layer-id].plate-key-active:not(.plate-key-badge) circle:not(.plate-key-badge *)),
  .pp-inset-map :global([data-place-id].pp-focus-hit :is(circle, rect, path):not(.plate-key-badge *)),
  .pp-inset-map :global([data-layer-id].pp-focus-hit circle:not(.plate-key-badge *)) {
    stroke: var(--accent);
    stroke-width: 2;
  }

  .pp-toggles { display: flex; flex-wrap: wrap; gap: 0.8rem; font-family: var(--font-ui); font-size: 0.8rem; color: var(--text); }
  .pp-toggle { display: flex; align-items: center; gap: 0.4rem; cursor: pointer; }
  .pp-toggle input { cursor: pointer; }
  .pp-toggle input:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .pp-certainty-filter { text-transform: capitalize; }

  .pp-legend { display: flex; flex-wrap: wrap; gap: 0.9rem; font-family: var(--font-ui); font-size: 0.78rem; color: var(--text-mid); }
  .pp-legend-item { display: flex; align-items: center; gap: 0.35rem; }
  .pp-mark { width: 10px; height: 10px; flex: none; display: inline-block; }
  .pp-mark.certain { border-radius: 50%; background: var(--accent); }
  .pp-mark.traditional { border-radius: 50%; border: 1.4px solid var(--accent); background: transparent; }
  .pp-mark.speculative { border-radius: 50%; border: 1.4px dashed var(--text-mid); background: transparent; }
  .pp-mark.mythical { border: 1.4px solid var(--text-mid); transform: rotate(45deg); width: 8px; height: 8px; }
  .pp-mark.conjectural { border-radius: 50%; border: 1.4px dotted var(--accent); background: transparent; }

  .pp-honesty-lists { display: flex; flex-direction: column; gap: 0.9rem; }

  .pp-unlocated { font-family: var(--font-ui); font-size: 0.82rem; color: var(--text-mid); }
  .pp-unlocated h2 { margin: 0 0 0.2rem; font-size: 0.86rem; font-family: var(--font-display); font-weight: 600; color: var(--text); }
  .pp-unlocated-caption { margin: 0 0 0.5rem; font-style: italic; }
  .pp-unlocated ul { margin: 0; padding-left: 1.2rem; }
  .pp-unlocated li { margin-bottom: 0.15rem; }
  .pp-tier-word { color: var(--text-light); }
</style>
