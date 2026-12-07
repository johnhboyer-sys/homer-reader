<script lang="ts">
  // Top-level /maps/ island: four Landmark-style maps (Ships/Catalogue
  // explorer, Troad, Wanderings, Greece) behind a tablist, so Leaflet loads
  // exactly once per page visit and the four views share one legend/draft
  // badge/source note. Mounted client:only="svelte" by app/src/pages/maps/
  // index.astro — Leaflet needs `window`, so this island never runs during
  // SSR (see LandmarkMap.svelte).
  import { onMount, onDestroy, tick } from 'svelte';
  import { initScrollHints, keepSettled } from '../lib/scroll-hint';
  import {
    placesForMap,
    splitByCoords,
    sortContingents,
    shipCircleRadius,
    principalPlace,
    contingentPlaces,
    contingentNaming,
    placesById as buildPlacesById,
    wanderingsRoute,
    wanderingsStory,
    splitStoryByCoords,
    captionSummary,
    resolveLegs,
    resolveJourneyLegs,
    journeysPlaceSplit,
    wanderingsReturnTail,
    voyageDurationByPlaceId,
    JOURNEY_LEG_NOTES,
    WANDERINGS_STEP_MS,
    type Place,
    type Contingent,
    type CharacterRef,
    type CatalogueSort,
    type Journey,
    type VoyageStation,
  } from '@shared/lib/maps';
  import { workPath } from '@shared/lib/works';
  import { formatLocValue } from '@shared/lib/citation';
  import type { PlatePlace } from '@shared/lib/plate';
  import LandmarkMap from './maps/LandmarkMap.svelte';
  import ContingentPanel from './maps/ContingentPanel.svelte';
  // Illustrated plates (P4) -- pure SVG, no Leaflet import anywhere in its
  // module graph (see that file's own doc comment). Statically imported here
  // alongside LandmarkMap: both already live inside this same client:only
  // island, so this changes nothing about which pages ever load Leaflet --
  // see the bundle-boundary comment in app/src/pages/maps/index.astro.
  import PlatePanel from './maps/PlatePanel.svelte';
  // Vite/Astro JSON import (tsconfig resolveJsonModule: true) -- the same
  // "load the raw apparatus file at build time" posture as
  // places.json/catalogue.json/characters.json in
  // app/src/pages/maps/index.astro, just as a static import inside this
  // client:only island rather than an Astro-frontmatter prop, so the
  // journeys.json plumbing stays entirely within this file.
  import journeysFile from '../../../apparatus/journeys.json';
  // Same posture, for apparatus/voyage-chronology.json (John's directive,
  // 2026-07-18: journey timelines on the maps) -- read-only input, never
  // edited from this component.
  import voyageChronologyFile from '../../../apparatus/voyage-chronology.json';

  export let base: string;
  export let places: Place[];
  export let achaean: Contingent[];
  export let trojan: Contingent[];
  export let characters: CharacterRef[];
  export let placesDraft = false;
  export let catalogueDraft = false;

  const journeys = (journeysFile as { status: string; journeys: Journey[] }).journeys;
  const journeysDraft = (journeysFile as { status: string }).status === 'draft';

  // Poem-stated station durations (John's directive, 2026-07-18), looked up
  // by place id -- see shared/lib/maps voyageDurationByPlaceId. Handed down
  // to LandmarkMap for the Wanderings + Journeys tabs only (the two tabs
  // John named); the other tabs get the default empty Map (no chips/lines).
  const voyageChronology = voyageChronologyFile as { status: string; stations: VoyageStation[] };
  const voyageDraft = voyageChronology.status === 'draft';
  const durationsByPlaceId = voyageDurationByPlaceId(voyageChronology.stations);

  // Verified traveler-timing notes (Menelaus's eighth year, Nestor's
  // sailing rhythm, Telemachus's calendar line) as a plain, always-visible,
  // keyboard/screen-reader-accessible list -- the text-parity companion to
  // LandmarkMap's mouse-only note markers on the Journeys tab (that
  // component's `keyboard: false` posture for ordinary pins/markers, same
  // as every other place pin in this file's tabs).
  const journeyTimingNotes = Object.values(JOURNEY_LEG_NOTES);

  const pById = buildPlacesById(places);
  const charsById = new Map(characters.map((c) => [c.id, c]));

  const TABS = [
    { id: 'ships', label: 'Ships (Catalogue)' },
    { id: 'troad', label: 'Troad' },
    { id: 'plain', label: 'Trojan Plain' },
    { id: 'wanderings', label: 'Wanderings' },
    { id: 'greece', label: 'Greece' },
    { id: 'journeys', label: 'Journeys' },
  ] as const;
  type TabId = (typeof TABS)[number]['id'];

  // Restore the active tab from `?map=<id>`, so a shared/reloaded link (e.g.
  // /maps/?map=wanderings) lands on the right panel instead of always the
  // Ships default. An invalid/unknown value falls back to the default tab
  // silently (no error UI — this is a soft deep-link, not a form).
  function readMapParam(): TabId {
    const raw = new URLSearchParams(window.location.search).get('map');
    return TABS.some((t) => t.id === raw) ? (raw as TabId) : 'ships';
  }
  let activeTab: TabId = readMapParam();

  // Chart Room click-through (Reader.svelte's postcard links here with
  // `?focus=<comma-separated place ids>`) so the Troad/Trojan-plain panel
  // opens already framed on the scene the reader came from. `focus` is a
  // user-reachable query string -- CLAUDE.md treats those as hostile -- so
  // it's sanitized here (id charset only, capped at 8) rather than trusted
  // wholesale; PlatePanel's own computeCamera call additionally drops any id
  // that doesn't resolve to real geometry on that plate.
  const FOCUS_ID_RE = /^[A-Za-z0-9_-]+$/;
  const MAX_FOCUS_IDS = 8;
  function readFocusParam(): string[] {
    const raw = new URLSearchParams(window.location.search).get('focus');
    if (!raw) return [];
    return raw
      .split(',')
      .map((id) => id.trim())
      .filter((id) => FOCUS_ID_RE.test(id))
      .slice(0, MAX_FOCUS_IDS);
  }
  const focusIds: string[] = readFocusParam();
  // One place asked for by name ("On the map" from its gazetteer entry): the
  // Leaflet sheets move to its pin and open it, and a list of places with no
  // site marks it. The Catalogue sheet first chooses the contingent that
  // names it (below, once the contingents are read).
  const focusId: string | null = focusIds[0] ?? null;

  // Persist the active tab to `?map=` on every switch — same replaceState
  // idiom as setStoryMode below — so the URL a reader copies/reloads always
  // reflects what's on screen.
  // A plate scrolls to a focused inset on the page's first view only; a tab
  // shown again after a switch keeps the highlight and stays put.
  let tabSwitched = false;
  function setActiveTab(id: TabId) {
    const switched = id !== activeTab;
    if (switched) tabSwitched = true;
    activeTab = id;
    const url = new URL(window.location.href);
    url.searchParams.set('map', id);
    window.history.replaceState(window.history.state, '', url);
    if (switched && url.hash.startsWith('#mp-unlocated-')) void tick().then(() => {
      const current = new URL(window.location.href);
      if (!tabsEl || current.hash !== url.hash || document.getElementById(current.hash.slice(1))) return;
      current.hash = '';
      window.history.replaceState(window.history.state, '', current);
    });
  }

  const SHIP_SUBTABS = [
    { id: 'achaean', label: 'Achaeans' },
    { id: 'trojan', label: 'Trojans & allies' },
  ] as const;
  type ShipSubtab = (typeof SHIP_SUBTABS)[number]['id'];
  let shipSubtab: ShipSubtab = 'achaean';

  // Troad tab: illustrated plate by default (John's decision, P4), with a
  // Drawn/Tiles toggle to the existing Leaflet map for real-world
  // orientation. Same "Map/Story" toggle visual language as the Wanderings
  // tab below (.mp-story-toggle/.mp-story-btn) -- reused verbatim rather
  // than inventing a second toggle style.
  let troadView: 'drawn' | 'tiles' = 'drawn';

  let sort: CatalogueSort = 'catalogue';
  let selectedAchaean: string | null = null;
  let selectedTrojan: string | null = null;

  // The existing panel buttons and their matching map circles share one
  // selection state. Activating the selected contingent again restores the
  // complete Catalogue view.
  const focusContingent = activeTab === 'ships' ? contingentNaming(focusId, achaean, trojan) : null;
  if (focusContingent?.side === 'achaean') selectedAchaean = focusContingent.id;
  else if (focusContingent?.side === 'trojan') { shipSubtab = 'trojan'; selectedTrojan = focusContingent.id; }
  function toggleAchaean(id: string) { selectedAchaean = selectedAchaean === id ? null : id; }
  function toggleTrojan(id: string) { selectedTrojan = selectedTrojan === id ? null : id; }

  // On a phone the list runs full length, so the details sit more than a
  // screen below the first rows. After a pick from the list, bring them in
  // (nearest: no move if already visible).
  async function showDetailOnPhone() {
    if (typeof window === 'undefined' || !window.matchMedia('(max-width: 860px)').matches) return;
    await tick();
    const d = tabsEl?.closest('.mp-root')?.querySelector('.cp-detail .cp-detail-name')?.closest('.cp-detail');
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (!d) return;
    d.scrollIntoView({ block: 'nearest', behavior: calm ? 'auto' : 'smooth' });
    // Focus follows the scroll: the row that was activated is now off screen.
    if (!d.hasAttribute('tabindex')) d.setAttribute('tabindex', '-1');
    (d as HTMLElement).focus({ preventScroll: true });
  }
  function pickAchaean(id: string) { toggleAchaean(id); void showDetailOnPhone(); }
  function pickTrojan(id: string) { toggleTrojan(id); void showDetailOnPhone(); }

  // Scroll the selected tab into view inside the tab row only (scrollLeft,
  // so the page itself never moves).
  function revealActiveTab() {
    // Whole tab in view, row resting on a tab's edge (lib/scroll-hint.ts).
    // The row settles again when its width changes, unless the reader has
    // scrolled it since the last selection.
    if (!tabsEl) return;
    keeper ??= keepSettled(tabsEl, () => tabsEl.querySelector<HTMLElement>('[role=tab][aria-selected=true]'));
    keeper.reset();
  }
  let keeper: ReturnType<typeof keepSettled> | undefined;
  $: if (tabsEl && activeTab) void tick().then(revealActiveTab);

  // ContingentPanel owns roving focus for its list. Listen to its bubbling
  // navigation keys here so moving focus is also a direct section change:
  // A -> B replaces the highlighted towns in one state update, never
  // toggling through the full-catalogue view.
  function selectFromContingentList(
    e: KeyboardEvent,
    contingents: Contingent[],
    select: (id: string) => void,
  ) {
    if (!['ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) return;
    const target = e.target;
    if (!(target instanceof Element)) return;
    const current = target.closest('button[role="option"]') as HTMLButtonElement | null;
    if (!current) return;
    const options = Array.from(current.parentElement?.querySelectorAll<HTMLButtonElement>('button[role="option"]') ?? []);
    const index = options.indexOf(current);
    if (index < 0) return;
    const nextIndex = e.key === 'Home' ? 0
      : e.key === 'End' ? options.length - 1
      : Math.min(Math.max(index + (e.key === 'ArrowDown' ? 1 : -1), 0), options.length - 1);
    const next = sortContingents(contingents, sort)[nextIndex];
    if (next) select(next.id);
  }

  function onTabKeydown(e: KeyboardEvent, order: readonly string[], get: () => string, set: (v: any) => void) {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    e.preventDefault();
    const i = order.indexOf(get());
    const next = e.key === 'ArrowRight' ? order[(i + 1) % order.length] : order[(i - 1 + order.length) % order.length];
    set(next);
    (e.currentTarget as HTMLElement)?.querySelector<HTMLElement>(`[data-tabid="${next}"]`)?.focus();
  }

  const maxAchaeanShips = Math.max(...achaean.map((c) => c.ships ?? 0), 1);

  function contingentItems(list: Contingent[], withShips: boolean) {
    return list
      .map((c) => {
        const place = principalPlace(c, pById);
        if (!place) return null;
        const radius = withShips && c.ships != null ? shipCircleRadius(c.ships, maxAchaeanShips) : undefined;
        const extra = c.ships != null
          ? [{ label: 'Ships', value: String(c.ships) }]
          : [{ label: 'Ships', value: 'none counted' }];
        return { id: c.id, place, radius, extra };
      })
      .filter((x): x is { id: string; place: Place; radius: number | undefined; extra: { label: string; value: string }[] } => x !== null);
  }
  $: achaeanItems = contingentItems(achaean, true);
  $: trojanItems = contingentItems(trojan, false);
  $: selectedAchaeanContingent = achaean.find((c) => c.id === selectedAchaean) ?? null;
  $: selectedTrojanContingent = trojan.find((c) => c.id === selectedTrojan) ?? null;
  $: selectedAchaeanPlaces = selectedAchaeanContingent
    ? contingentPlaces(selectedAchaeanContingent, pById)
    : { located: [], unlocated: [], unresolved: [] };
  $: selectedTrojanPlaces = selectedTrojanContingent
    ? contingentPlaces(selectedTrojanContingent, pById)
    : { located: [], unlocated: [], unresolved: [] };
  $: selectedAchaeanUnlocatable = [...selectedAchaeanPlaces.unlocated.map((p) => p.name), ...selectedAchaeanPlaces.unresolved];
  $: selectedTrojanUnlocatable = [...selectedTrojanPlaces.unlocated.map((p) => p.name), ...selectedTrojanPlaces.unresolved];

  // Places without a fixed coordinate (any of the 274) — never force-pinned;
  // listed per map instead (CLAUDE.md apparatus honesty).
  function unlocatedFor(tag: string) {
    return splitByCoords(placesForMap(places, tag)).unlocated;
  }
  const troadPlaces = splitByCoords(placesForMap(places, 'troad'));
  // The Troad plates overlay Troad-tagged places as the Tiles view, trimmed
  // to the fields plate.ts's PlatePlace actually reads -- renderPlate does
  // its own honesty resolution (coords in/out of the plate's frame), so this
  // is deliberately the full tagged set, not pre-split by coords.
  //
  // `plateAnchors`/`positionBasis` are read off the raw apparatus record via
  // a cast, not added to maps.ts's Place interface (out of this task's
  // scope) -- they are real fields on the JSON (docs/APPARATUS-SCHEMAS.md),
  // just not ones the Ships/Wanderings/Greece tabs' own Place-typed code
  // needs to know about. Without them every schematic-plate pin (the
  // citadel's conjectural Scaean Gate etc.) resolved to undefined (2026-07-28
  // bug) -- resolvePlacePosition (shared/lib/plate.ts) needs both to place a
  // pin on a plate with no defensible real-world coordinate.
  function toPlatePlace(p: Place): PlatePlace {
    const raw = p as unknown as PlatePlace;
    return {
      id: p.id,
      name: p.name,
      coords: p.coords,
      certainty: p.certainty,
      plateAnchors: raw.plateAnchors,
      positionBasis: raw.positionBasis,
      // `kind`/`rank` (2026-08-10, landmark-label lane): real fields on the
      // apparatus JSON (apparatus/places.json), not on maps.ts's Place
      // interface, same posture as plateAnchors/positionBasis above -- they
      // drive the five geographic-plate label classes and settlement
      // hierarchy (shared/lib/plate.ts's placeLabelClass/SETTLEMENT_RANK_STYLE).
      kind: raw.kind,
      rank: raw.rank,
      // `labelTier`/`labelSize` (2026-09-02, stage 4b LOOK-gate fix): real
      // fields too (docs/APPARATUS-SCHEMAS.md), same posture -- without them
      // every place-anchored label on a schematic plate silently ignored its
      // JSON `labelSize: "small"` demotion and rendered at full settlement
      // size (13.5px/600), which is what made the Trojan-plain camp names
      // read as bold and oversized next to the sheet's conjectural labels.
      labelTier: raw.labelTier,
      labelSize: raw.labelSize,
      // `tradition` (2026-09-15): the hover/focus text of a site in the
      // schematic plain's "Later tradition and survey" layer group.
      tradition: raw.tradition,
    };
  }
  // Two distinct scales, two distinct place sets (2026-07-28 fix): the
  // regional Troad sheet (theatre-wide -- Ida, the islands, the Hellespont
  // towns, the towns Achilles sacked) and the Trojan-plain sheet (Troy and
  // its furniture, the camp, the promontories closing the bay, the
  // plain-scale rivers and landmarks) are tagged separately in
  // places.json's `maps` arrays (`troad` vs `troad-plain`) precisely so a
  // sheet only carries what reads at its own scale -- Troy and Scamander
  // legitimately carry both tags (Ida and the Hellespont read at both scales
  // too, but fall outside the Trojan-plain plate's small frame regardless,
  // so they stay troad-only -- see the places.json edit's own note).
  // Feeding one 44-place `troad` set to both plates crammed regional-scale
  // and plain-scale labels onto the same small Hisarlık-area frame; see the
  // Troad/Trojan-plain PlatePanel calls below.
  const troadRegionalPlatePlaces: PlatePlace[] = placesForMap(places, 'troad').map(toPlatePlace);
  const troadPlainPlatePlaces: PlatePlace[] = placesForMap(places, 'troad-plain').map(toPlatePlace);
  const wanderingsPlaces = splitByCoords(placesForMap(places, 'wanderings'));
  const greecePlaces = splitByCoords(placesForMap(places, 'greece'));
  const wanderingsRouteStations = wanderingsRoute(places);

  // Story mode: the ~17-station Troy-to-Ithaca telling order (see
  // shared/lib/maps wanderingsStory doc comment). `located` gets numbered
  // map badges + caption cards (LandmarkMap); `unlocated` is the "beyond the
  // map's edge" honesty strip below the map.
  const wanderingsStoryStations = wanderingsStory(places);
  const wanderingsStorySplit = splitStoryByCoords(wanderingsStoryStations);

  // The Wanderings route's extension past Thrinacia (John, 2026-07-17: the
  // drawn route must end at Ithaca) -- see shared/lib/maps
  // wanderingsReturnTail doc. Applies to BOTH Map and Story mode (the same
  // `wanderingsTail` prop below), since the badges for Ogygia/Scheria/Ithaca
  // already exist in Story mode's numbered stations; only the route LINE
  // reaching them was missing.
  const wanderingsTailLegs = resolveLegs(wanderingsReturnTail(journeys), pById);

  // ── Journeys tab: the four nostoi (Menelaus, Nestor, Telemachus, plus
  // Odysseus's own return again in its own color, for cross-reference) --
  // placement call (John's brief left this to the implementer): a dedicated
  // tab rather than toggle layers folded into Wanderings, so Wanderings /
  // Story mode stays Odysseus-focused and uncluttered, while this tab can be
  // as busy as four overlapping routes actually are. Each route is drawn as
  // several independent gently-curved LEG polylines (LandmarkMap
  // drawJourneyLegs), not one continuous path per journey, because several
  // legs fan out from a shared hub (Menelaus's five departures from Egypt)
  // rather than forming a simple chain.
  const JOURNEY_STYLE: Record<string, { colorClass: string; dashArray?: string }> = {
    'odysseus-return': { colorClass: 'lm-journey-odysseus' },
    'menelaus-nostos': { colorClass: 'lm-journey-menelaus', dashArray: '11,7' },
    'nestor-nostos': { colorClass: 'lm-journey-nestor', dashArray: '1,5' },
    'telemachus-journey': { colorClass: 'lm-journey-telemachus', dashArray: '10,4,2,4' },
  };
  const JOURNEY_LABELS: Record<string, string> = {
    odysseus: 'Odysseus',
    menelaus: 'Menelaus',
    nestor: 'Nestor',
    telemachus: 'Telemachus',
  };

  const allJourneyRoutes = journeys.map((j) => {
    const style = JOURNEY_STYLE[j.id] ?? { colorClass: 'lm-journey-odysseus' };
    return {
      id: j.id,
      traveler: j.traveler,
      colorClass: style.colorClass,
      dashArray: style.dashArray,
      arrivalLegIndex: j.id === 'odysseus-return' ? j.legs.length - 1 : undefined,
      legs: resolveJourneyLegs(j, pById),
    };
  });

  let journeysVisible: Record<string, boolean> = Object.fromEntries(journeys.map((j) => [j.id, true]));
  function toggleJourney(id: string, on: boolean) {
    journeysVisible = { ...journeysVisible, [id]: on };
  }
  $: visibleJourneyRoutes = allJourneyRoutes.filter((r) => journeysVisible[r.id]);

  const journeysSplit = journeysPlaceSplit(journeys, pById);
  const journeysItems = journeysSplit.located.map((p) => ({ id: p.id, place: p }));

  // "Story" / "Map" toggle on the Wanderings panel only. Persists via
  // `?story=1` so a shared/reloaded link keeps the mode (client:only island —
  // this always runs in the browser, never during SSR). Presence of the
  // param also opens the Wanderings tab directly, since that's the only
  // place the toggle has any effect.
  function readStoryParam(): boolean {
    return new URLSearchParams(window.location.search).get('story') === '1';
  }
  let storyMode = readStoryParam();
  if (storyMode) activeTab = 'wanderings';

  function setStoryMode(v: boolean) {
    storyMode = v;
    const url = new URL(window.location.href);
    if (v) url.searchParams.set('story', '1');
    else url.searchParams.delete('story');
    window.history.replaceState(window.history.state, '', url);
  }

  // ── Story-mode Play control (John's directive, 2026-07-18) ────────────────
  // State lives here (not in LandmarkMap) so the buttons can sit beside the
  // Map/Story toggle per John's brief, and so "exiting Story mode or
  // switching tabs tears the player down cleanly" is one reactive statement
  // away from the tab-switching state already on this page. LandmarkMap only
  // ever sees the resulting station NUMBER (`playbackStepProp` below);
  // it owns none of the play/pause/timer logic itself.
  const totalStations = wanderingsStoryStations.length; // 17
  let currentStep = 1;
  let playing = false;
  // Becomes true the first time Play/Next/Prev is pressed this Story-mode
  // session; while false, LandmarkMap gets `playbackStep=null` and renders
  // its ordinary, fully-drawn static route (unchanged default behavior for
  // anyone who never touches the player).
  let playbackEngaged = false;
  let playTimer: ReturnType<typeof setTimeout> | null = null;

  function clearPlayTimer() {
    if (playTimer != null) { clearTimeout(playTimer); playTimer = null; }
  }

  function scheduleAutoAdvance() {
    clearPlayTimer();
    playTimer = setTimeout(() => {
      if (currentStep >= totalStations) { playing = false; return; }
      currentStep += 1;
      if (playing) scheduleAutoAdvance();
    }, WANDERINGS_STEP_MS);
  }

  // User-initiated only (John's brief: "never autoplays") -- this function
  // only ever runs from a click/Enter/Space on the Play button.
  function play() {
    playbackEngaged = true;
    if (currentStep >= totalStations) currentStep = 1; // restart from Troy once the end is reached
    playing = true;
    scheduleAutoAdvance();
  }

  function pause() {
    playing = false;
    clearPlayTimer();
  }

  function togglePlay() {
    if (playing) pause();
    else play();
  }

  // Manual stepping always pauses autoplay first (media-player convention —
  // avoids a race between a timer-driven advance and a user click landing on
  // the same tick).
  function nextStep() {
    pause();
    playbackEngaged = true;
    if (currentStep < totalStations) currentStep += 1;
  }

  function prevStep() {
    pause();
    playbackEngaged = true;
    if (currentStep > 1) currentStep -= 1;
  }

  // Keyboard (John's brief): the buttons are real <button>s (Enter/Space
  // work natively); ArrowLeft/ArrowRight step when focus is anywhere in the
  // control group; Escape pauses.
  function onPlayerKeydown(e: KeyboardEvent) {
    if (e.key === 'Escape') { pause(); return; }
    if (e.key === 'ArrowRight') { e.preventDefault(); nextStep(); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); prevStep(); }
  }

  // Escape/blur pauses (John's brief) -- window-level so it fires even when
  // focus is on a caption card or the map itself, not just the control
  // group.
  function onWindowBlur() { pause(); }
  function onWindowKeydown(e: KeyboardEvent) {
    if (e.key !== 'Escape') return;
    pause();
    if (activeTab === 'ships') {
      selectedAchaean = null;
      selectedTrojan = null;
    }
  }

  // The tab row is one line that scrolls sideways on a phone; data-more drives
  // the edge fade already styled in edition-pages.css.
  let tabsEl: HTMLElement;
  let stopHints: (() => void) | undefined;
  onMount(() => {
    window.addEventListener('blur', onWindowBlur);
    window.addEventListener('keydown', onWindowKeydown);
    if (tabsEl) stopHints = initScrollHints([tabsEl]);
    if (focusId) void tick().then(() => {
      if (tabSwitched) return;
      const row = tabsEl?.closest('.mp-root')?.querySelector<HTMLElement>(`#mp-unlocated-${focusId}`);
      if (!row) return;
      row.scrollIntoView({ block: 'center' });
      row.focus({ preventScroll: true });
    });
  });
  onDestroy(() => {
    stopHints?.();
    keeper?.stop();
    clearPlayTimer();
    if (typeof window !== 'undefined') {
      window.removeEventListener('blur', onWindowBlur);
      window.removeEventListener('keydown', onWindowKeydown);
    }
  });

  // Teardown (John's brief: "exiting Story mode or switching tabs tears the
  // player down cleanly") -- leaving Story mode or switching away from the
  // Wanderings tab resets the player to its untouched starting state.
  $: if (!storyMode || activeTab !== 'wanderings') {
    if (playing || playbackEngaged) {
      pause();
      playbackEngaged = false;
      currentStep = 1;
    }
  }

  $: playbackStepProp = storyMode && playbackEngaged ? currentStep : null;

  function mentionHref(work: string, book: number, line: number): string {
    return `${base}${workPath(work, book)}?loc=${formatLocValue(work, String(book), line)}`;
  }

  // Ships-map "not locatable" is every place referenced by ANY contingent's
  // toponym list that itself has no coords (not just the 29+16 principal
  // pins) — the full honesty accounting for the Catalogue's ~230 named towns.
  const shipsUnlocated = unlocatedFor('ships');
  // "On the map" from a gazetteer entry with no coordinates lands here: the
  // list opens and the entry is marked and scrolled to (onMount).
  const shipsUnlocatedFocus = activeTab === 'ships' && shipsUnlocated.some((p) => p.id === focusId);

  const isDraft = placesDraft || catalogueDraft || journeysDraft || voyageDraft;
</script>

<div class="mp-root">
  <div class="mp-tabbar">
    <div class="mp-tabhead">
    {#if isDraft}
      <span class="draft-badge" title="AI-drafted apparatus, pending review">Draft</span>
    {/if}
    <div
      bind:this={tabsEl}
      class="mp-tabs"
      role="tablist"
      aria-label="Maps"
      on:keydown={(e) => onTabKeydown(e, TABS.map((t) => t.id), () => activeTab, setActiveTab)}
    >
      {#each TABS as t}
        <button
          type="button"
          role="tab"
          data-tabid={t.id}
          id="mp-tab-{t.id}"
          aria-selected={activeTab === t.id}
          aria-controls="mp-panel-{t.id}"
          tabindex={activeTab === t.id ? 0 : -1}
          class="mp-tab"
          on:click={() => setActiveTab(t.id)}
        >{t.label}</button>
      {/each}
    </div>
    </div>
    <div class="mp-legend" aria-label="Certainty legend">
      <span class="mp-legend-item"><span class="mp-mark certain" aria-hidden="true"></span>certain</span>
      <span class="mp-legend-item"><span class="mp-mark traditional" aria-hidden="true"></span>traditional</span>
      <span class="mp-legend-item"><span class="mp-mark speculative" aria-hidden="true"></span>speculative</span>
      <span class="mp-legend-item"><span class="mp-mark mythical" aria-hidden="true"></span>mythical</span>
    </div>
  </div>

  {#if activeTab === 'ships'}
    <div id="mp-panel-ships" role="tabpanel" aria-labelledby="mp-tab-ships" tabindex="0" class="mp-panel">
      <div
        class="mp-subtabs"
        role="tablist"
        aria-label="Catalogue side"
        on:keydown={(e) => onTabKeydown(e, SHIP_SUBTABS.map((t) => t.id), () => shipSubtab, (v) => (shipSubtab = v))}
      >
        {#each SHIP_SUBTABS as t}
          <button
            type="button"
            role="tab"
            data-tabid={t.id}
            id="mp-subtab-{t.id}"
            aria-selected={shipSubtab === t.id}
            aria-controls="mp-subpanel-{t.id}"
            tabindex={shipSubtab === t.id ? 0 : -1}
            class="mp-subtab"
            on:click={() => (shipSubtab = t.id)}
          >{t.label}</button>
        {/each}
      </div>

      {#if shipSubtab === 'achaean'}
        <div
          id="mp-subpanel-achaean"
          role="tabpanel"
          aria-labelledby="mp-subtab-achaean"
          tabindex="0"
          class="mp-explorer"
          on:keydown={(e) => selectFromContingentList(e, achaean, (id) => (selectedAchaean = id))}
        >
          <div class="mp-map-column">
            <LandmarkMap
              {base}
              {focusId}
              ariaLabel="Map of the Achaean Catalogue of Ships: one circle per contingent, sized by ship count"
              items={achaeanItems}
              selectedId={selectedAchaean}
              selectedCities={selectedAchaeanPlaces.located}
              excludeTroyFromBounds={true}
              onSelect={toggleAchaean}
            />
            {#if selectedAchaeanContingent}
              <p class="mp-selection-note">
                {selectedAchaeanContingent.name}: showing {selectedAchaeanPlaces.located.length} locatable named {selectedAchaeanPlaces.located.length === 1 ? 'place' : 'places'}.
                {#if selectedAchaeanUnlocatable.length}
                  Also names {selectedAchaeanUnlocatable.length} {selectedAchaeanUnlocatable.length === 1 ? 'place' : 'places'} with no fixed site: {selectedAchaeanUnlocatable.join(', ')}.
                {/if}
                <button type="button" class="mp-clear-selection" on:click={() => (selectedAchaean = null)}>Show full Catalogue</button>
              </p>
            {/if}
          </div>
          <ContingentPanel
            {base}
            contingents={achaean}
            placesById={pById}
            charactersById={charsById}
            selectedId={selectedAchaean}
            {sort}
            showShips={true}
            readerWork="iliad"
            readerBook={2}
            onSelect={pickAchaean}
            onSortChange={(m) => (sort = m)}
          />
        </div>
      {:else}
        <div
          id="mp-subpanel-trojan"
          role="tabpanel"
          aria-labelledby="mp-subtab-trojan"
          tabindex="0"
          class="mp-explorer"
          on:keydown={(e) => selectFromContingentList(e, trojan, (id) => (selectedTrojan = id))}
        >
          <div class="mp-map-column">
            <LandmarkMap
              {base}
              {focusId}
              ariaLabel="Map of the Trojan Catalogue: regions of Troy's allies (Homer gives no ship count for them)"
              items={trojanItems}
              selectedId={selectedTrojan}
              selectedCities={selectedTrojanPlaces.located}
              excludeTroyFromBounds={true}
              onSelect={toggleTrojan}
            />
            {#if selectedTrojanContingent}
              <p class="mp-selection-note">
                {selectedTrojanContingent.name}: showing {selectedTrojanPlaces.located.length} locatable named {selectedTrojanPlaces.located.length === 1 ? 'place' : 'places'}.
                {#if selectedTrojanUnlocatable.length}
                  Also names {selectedTrojanUnlocatable.length} {selectedTrojanUnlocatable.length === 1 ? 'place' : 'places'} with no fixed site: {selectedTrojanUnlocatable.join(', ')}.
                {/if}
                <button type="button" class="mp-clear-selection" on:click={() => (selectedTrojan = null)}>Show full Catalogue</button>
              </p>
            {/if}
          </div>
          <ContingentPanel
            {base}
            contingents={trojan}
            placesById={pById}
            charactersById={charsById}
            selectedId={selectedTrojan}
            {sort}
            showShips={false}
            readerWork="iliad"
            readerBook={2}
            onSelect={pickTrojan}
            onSortChange={(m) => (sort = m)}
          />
        </div>
      {/if}

      <details class="mp-unlocated" open={shipsUnlocatedFocus}>
        <summary>Not locatable ({shipsUnlocated.length} named places with no fixed site)</summary>
        <ul>
          {#each shipsUnlocated as p}
            <li id="mp-unlocated-{p.id}" tabindex="-1" class:mp-focus={p.id === focusId}><span lang="grc">{p.greek}</span> {p.name} <span class="mp-tier-word">({p.certainty})</span></li>
          {/each}
        </ul>
      </details>
    </div>
  {:else if activeTab === 'troad'}
    <div id="mp-panel-troad" role="tabpanel" aria-labelledby="mp-tab-troad" tabindex="0" class="mp-panel">
      <!-- "Users won't know what 'Troad' means" (John, 2026-07-18) — every
           tab whose name is a term of art opens with one plain sentence. -->
      <p class="mp-route-note">
        The Troad is the country around Troy — the walled city itself, the
        river plain of the Scamander where the fighting happens, the beach
        with the Achaean camp and ships, and Mount Ida rising to the
        southeast.
      </p>

      <div class="mp-story-toggle" role="group" aria-label="Troad view">
        <button type="button" class="mp-story-btn" aria-pressed={troadView === 'drawn'} on:click={() => (troadView = 'drawn')}>Drawn</button>
        <button type="button" class="mp-story-btn" aria-pressed={troadView === 'tiles'} on:click={() => (troadView = 'tiles')}>Tiles</button>
      </div>

      {#if troadView === 'drawn'}
        <PlatePanel plateId="troad" places={troadRegionalPlatePlaces} title="The Troad" {focusIds} showDraftBadge={!isDraft} />
      {:else}
        <LandmarkMap
          {base}
          {focusId}
          ariaLabel="Map of the Troad: places near Troy"
          items={troadPlaces.located.map((p) => ({ id: p.id, place: p }))}
        />
        <details class="mp-unlocated" open={troadPlaces.unlocated.length > 0}>
          <summary>Not locatable ({troadPlaces.unlocated.length})</summary>
          <ul>
            {#each troadPlaces.unlocated as p}
              <li class:mp-focus={p.id === focusId}><span lang="grc">{p.greek}</span> {p.name} <span class="mp-tier-word">({p.certainty})</span></li>
            {/each}
          </ul>
        </details>
      {/if}
    </div>
  {:else if activeTab === 'plain'}
    <div id="mp-panel-plain" role="tabpanel" aria-labelledby="mp-tab-plain" tabindex="0" class="mp-panel">
      <p class="mp-route-note">
        The Trojan plain: the open ground between the city and the sea where
        most of the Iliad's fighting happens, crossed by the Scamander and
        Simoeis rivers.
      </p>
      <!-- The schematic sheet (John, 2026-09-15): the geographic Trojan Plain
           sheet is retired; its tradition sites are this sheet's optional
           "Later tradition and survey" layer. The Chart Room postcard links
           here with `?map=plain&focus=<ids>`. -->
      <PlatePanel plateId="trojan-plain-schematic" places={troadPlainPlatePlaces} title="The Trojan Plain" {focusIds} scrollToFocusInset={!tabSwitched} showDraftBadge={!isDraft} />
    </div>
  {:else if activeTab === 'wanderings'}
    <div id="mp-panel-wanderings" role="tabpanel" aria-labelledby="mp-tab-wanderings" tabindex="0" class="mp-panel">
      <div class="mp-story-row">
        <div class="mp-story-toggle" role="group" aria-label="Wanderings view">
          <button
            type="button"
            class="mp-story-btn"
            aria-pressed={!storyMode}
            on:click={() => setStoryMode(false)}
          >Map</button>
          <button
            type="button"
            class="mp-story-btn"
            aria-pressed={storyMode}
            on:click={() => setStoryMode(true)}
          >Story</button>
        </div>

        {#if storyMode}
          <!-- Play control (John's directive, 2026-07-18): full step
               controls beside the Map/Story toggle. Buttons carry their own
               Enter/Space activation for free; ArrowLeft/ArrowRight step
               while focus is anywhere in this group (onPlayerKeydown);
               Escape/window-blur pause (module-level listeners above). -->
          <div class="mp-player" role="group" aria-label="Wanderings playthrough controls" on:keydown={onPlayerKeydown}>
            <button type="button" class="mp-player-btn" on:click={togglePlay} aria-label={playing ? 'Pause the playthrough' : 'Play the playthrough'}>
              {playing ? '⏸ Pause' : '▶ Play'}
            </button>
            <button type="button" class="mp-player-btn" on:click={prevStep} disabled={currentStep <= 1} aria-label="Previous station">◀ Prev</button>
            <button type="button" class="mp-player-btn" on:click={nextStep} disabled={currentStep >= totalStations} aria-label="Next station">Next ▶</button>
            <span class="mp-player-indicator" aria-live="polite">{currentStep} of {totalStations}</span>
          </div>
        {/if}
      </div>

      <LandmarkMap
        {base}
        {focusId}
        ariaLabel={storyMode
          ? "Map of Odysseus's wanderings in Story mode: the 17 numbered stations of his voyage, Troy to Ithaca, in telling order, with the sea-voyage route (Ismarus to Thrinacia) drawn as the hero route"
          : "Map of Odysseus's wanderings: stations of the Apologoi (Od. 9-12) connected by a dashed route, plus other travel/homecoming places named in the poem"}
        items={wanderingsPlaces.located.map((p) => ({ id: p.id, place: p }))}
        polyline={wanderingsRouteStations}
        wanderingsTail={wanderingsTailLegs}
        {storyMode}
        storyStations={wanderingsStoryStations}
        {durationsByPlaceId}
        playbackStep={playbackStepProp}
      />

      {#if storyMode}
        <p class="mp-route-note">
          Numbered stations follow Odysseus's own telling, Troy to Ithaca; the
          heavier route line is his sea voyage proper (Od. 9&ndash;12, Ismarus
          to Thrinacia), continuing on to Ithaca. The dashed, faded links to
          the Nekyia and Ogygia diamonds preserve route continuity without
          claiming a fixed geography for either station; solid route resumes
          at their located neighbors. A station's badge chip gives its
          poem-stated duration where one exists (e.g. &ldquo;7 years&rdquo; at
          Ogygia, Od. 7.259) &mdash; no chip where the poem is silent. Play
          unfolds the route leg by leg; Prev/Next step it manually.
        </p>
        <p class="mp-route-note mp-story-attribution">
          Route follows the traditional identifications recorded here;
          certainty marked per station.
        </p>

        <ol class="mp-story-mobile-list" aria-label="Wanderings stations">
          {#each wanderingsStorySplit.located as s}
            <li>
              <a href={s.place.mentions[0] ? mentionHref(s.place.mentions[0].work, s.place.mentions[0].book, s.place.mentions[0].lines[0]) : `#`}>
                <span class="mp-story-num" aria-hidden="true">{s.number}</span>
                <span class="mp-story-item-body">
                  <span class="mp-story-item-name"><span lang="grc">{s.place.greek}</span> {s.place.name}</span>
                  <span class="mp-story-item-note">{captionSummary(s.place.note)}</span>
                </span>
                <span class="mp-tier-word">({s.place.certainty})</span>
              </a>
            </li>
          {/each}
        </ol>

        <div class="mp-beyond-edge">
          <h2>Beyond the map's edge</h2>
          <p class="mp-beyond-edge-note">
            Stations Odysseus's own telling places in the voyage, but no
            tradition puts on a real map.
          </p>
          <ol>
            {#each wanderingsStorySplit.unlocated as s}
              <li>
                <a href={s.place.mentions[0] ? mentionHref(s.place.mentions[0].work, s.place.mentions[0].book, s.place.mentions[0].lines[0]) : `#`}>
                  <span class="mp-story-num" aria-hidden="true">{s.number}</span>
                  <span class="mp-beyond-edge-item">
                    <span lang="grc">{s.place.greek}</span> {s.place.name} &mdash; {captionSummary(s.place.note, 90)}
                  </span>
                </a>
              </li>
            {/each}
          </ol>
        </div>
      {:else}
        <p class="mp-route-note">
          The dashed line traces Odysseus's own sea voyage as he narrates it
          (Od. 9&ndash;12, Ismarus to Thrinacia), continuing on to Ithaca
          &mdash; broken through the Ogygia gap (no fixed position in this
          gazetteer), solid again from Scheria home; the other pins here are
          places named elsewhere in the poem's travel geography, not stops on
          that route.
        </p>
      {/if}

      <details class="mp-unlocated" open={wanderingsPlaces.unlocated.length > 0}>
        <summary>Not locatable ({wanderingsPlaces.unlocated.length})</summary>
        <ul>
          {#each wanderingsPlaces.unlocated as p}
            <li id="mp-unlocated-{p.id}" tabindex="-1" class:mp-focus={p.id === focusId}><span lang="grc">{p.greek}</span> {p.name} <span class="mp-tier-word">({p.certainty})</span></li>
          {/each}
        </ul>
      </details>
    </div>
  {:else if activeTab === 'greece'}
    <div id="mp-panel-greece" role="tabpanel" aria-labelledby="mp-tab-greece" tabindex="0" class="mp-panel">
      <p class="mp-route-note">
        The heroes' homeland: the kingdoms, palaces, and islands of the Greek
        mainland and the Aegean — where the fleet sailed from, and where the
        survivors come home to.
      </p>
      <LandmarkMap
        {base}
        {focusId}
        ariaLabel="Map of Greece: homes and homecomings named in the poems"
        items={greecePlaces.located.map((p) => ({ id: p.id, place: p }))}
      />
      <details class="mp-unlocated" open={greecePlaces.unlocated.length > 0}>
        <summary>Not locatable ({greecePlaces.unlocated.length})</summary>
        <ul>
          {#each greecePlaces.unlocated as p}
            <li id="mp-unlocated-{p.id}" tabindex="-1" class:mp-focus={p.id === focusId}><span lang="grc">{p.greek}</span> {p.name} <span class="mp-tier-word">({p.certainty})</span></li>
          {/each}
        </ul>
      </details>
    </div>
  {:else if activeTab === 'journeys'}
    <div id="mp-panel-journeys" role="tabpanel" aria-labelledby="mp-tab-journeys" tabindex="0" class="mp-panel">
      <p class="mp-route-note">
        The four homecomings (nostoi) Homer narrates. Odysseus's own route
        continues here from Thrinacia to Ithaca (see the Wanderings tab for
        his Apologoi voyage in full); Menelaus's, Nestor's, and Telemachus's
        are drawn for the first time, each its own color and dash pattern.
        Toggle a route off below to compare the others; a faded, finely
        dotted gap marks a leg whose far end has no fixed position in this
        gazetteer &mdash; a confident line was never drawn to a guessed spot
        &mdash; tap or click its small ringed marker for the note.
      </p>

      <div class="mp-journey-legend" role="group" aria-label="Journeys shown">
        {#each allJourneyRoutes as r (r.id)}
          <label class="mp-journey-legend-item">
            <input
              type="checkbox"
              checked={journeysVisible[r.id]}
              on:change={(e) => toggleJourney(r.id, (e.currentTarget as HTMLInputElement).checked)}
            />
            <svg class="mp-journey-swatch" viewBox="0 0 32 6" aria-hidden="true" focusable="false">
              <line
                x1="1" y1="3" x2="31" y2="3"
                class={r.colorClass}
                stroke-dasharray={r.dashArray ?? ''}
                stroke-width="3"
                stroke-linecap="round"
              />
            </svg>
            <span>{JOURNEY_LABELS[r.traveler] ?? r.traveler}</span>
          </label>
        {/each}
      </div>

      <LandmarkMap
        {base}
        {focusId}
        ariaLabel="Map of the four nostoi: the homecomings of Odysseus, Menelaus, Nestor, and Telemachus, each a distinct colored and patterned route"
        items={journeysItems}
        journeyRoutes={visibleJourneyRoutes}
        {durationsByPlaceId}
      />

      <!-- Text-parity companion to LandmarkMap's mouse-only note markers
           (John's directive, 2026-07-18: Menelaus's eighth year, Nestor's
           sailing rhythm, Telemachus's calendar line) -- always visible,
           keyboard/screen-reader accessible regardless of the map's own
           mouse-first pin posture (CLAUDE.md). -->
      <div class="mp-journey-timing">
        <h2>Verified durations</h2>
        <ul>
          {#each journeyTimingNotes as n (n.travelerId)}
            <li>
              <strong>{JOURNEY_LABELS[n.travelerId] ?? n.travelerId}:</strong>
              {n.gloss}
              {#if n.greek}<span lang="grc" class="mp-timing-greek">{n.greek}</span>{/if}
              {#if n.cite}<span class="mp-timing-cite">({n.cite})</span>{/if}
            </li>
          {/each}
        </ul>
      </div>

      <details class="mp-unlocated" open={journeysSplit.unlocated.length > 0}>
        <summary>Not locatable ({journeysSplit.unlocated.length})</summary>
        <ul>
          {#each journeysSplit.unlocated as p}
            <li class:mp-focus={p.id === focusId}><span lang="grc">{p.greek}</span> {p.name} <span class="mp-tier-word">({p.certainty})</span></li>
          {/each}
        </ul>
      </details>
    </div>
  {/if}

  <div class="mp-about">
    <details class="mp-source-details">
      <summary>About these maps</summary>
      <p class="mp-source-note">
        Identifications follow the recorded traditions (Strabo, Barrington Atlas,
        Simpson &amp; Lazenby's Catalogue survey); certainty is marked per pin, not
        asserted for the map as a whole.
      </p>
    </details>
  </div>
</div>

<style>
  .mp-root {
    display: flex;
    flex-direction: column;
    gap: 0.9rem;
    /* Journey route colors (John, 2026-07-17: "distinct route color derived
       from the site palette... no arbitrary hex"). Odysseus keeps the
       site's own primary wayfinding accent unchanged (journeys.json
       color_role: "primary"); the other three are CSS relative-color hue
       rotations of that SAME token -- a formula, not a literal color -- by a
       fixed, evenly-spread amount chosen to land clear of --draft's reserved
       slate-blue (~206deg hue, wired to the draft badge ONLY per this
       project's one-red-flag-only rule) and --error's reserved red
       (~0-4deg). Defined here (not in LandmarkMap.svelte) so both the map's
       Leaflet paths (a descendant of .mp-root) and this file's own legend
       swatches read the same custom properties via ordinary CSS
       inheritance -- one source of truth for the palette-derivation
       formula. Dash pattern (set in JOURNEY_STYLE above) is the second,
       color-vision-independent channel distinguishing the four routes. */
    --journey-odysseus: var(--accent);
    --journey-menelaus: hsl(from var(--accent) calc(h + 80) s l);
    --journey-nestor: hsl(from var(--accent) calc(h + 170) s l);
    --journey-telemachus: hsl(from var(--accent) calc(h - 60) s l);
  }
  /* .draft-badge (global.css) is display:inline-block, sized to its text —
     but as a direct flex item of .mp-root's column flex it stretched to the
     full row width by the default align-items:stretch, painting as an empty
     bordered bar instead of the compact chip every other surface uses
     (Wave A #9, 2026-07-17). Opt this one item out of stretch; markup and
     the shared .draft-badge rule are unchanged. */

  .mp-about { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 1rem; }
  .mp-source-details { flex: 1 1 100%; font-family: var(--font-ui); font-size: 0.9375rem; color: var(--text-mid); }
  .mp-source-details summary { cursor: pointer; font-weight: 600; color: var(--text); }
  .mp-source-details summary:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .mp-source-note { margin: 0.4rem 0 0; font-size: 1rem; line-height: 1.55; color: var(--text-mid); font-style: italic; max-width: 46rem; text-wrap: pretty; }

  .mp-legend { display: flex; flex-wrap: wrap; gap: 0.25rem 1.25rem; font: 600 var(--step--1)/1.2 var(--font-ui); color: var(--text); }
  .mp-legend-item { display: flex; align-items: center; gap: 0.5rem; }
  .mp-mark { width: 10px; height: 10px; flex: none; display: inline-block; }
  .mp-mark.certain { border-radius: 50%; background: var(--accent); }
  .mp-mark.traditional { border-radius: 50%; border: 1.4px solid var(--accent); background: transparent; }
  .mp-mark.speculative { border-radius: 50%; border: 1.4px dashed var(--text-mid); background: transparent; }
  .mp-mark.mythical { border: 1.4px solid var(--text-mid); transform: rotate(45deg); width: 8px; height: 8px; }

  /* One scrolling line of tabs, never a wrap (page chrome; the plates are untouched). */
  .mp-tabs, .mp-subtabs { display: flex; gap: 0.25rem; border-bottom: 1px solid var(--border); flex-wrap: nowrap; overflow-x: auto; scrollbar-width: none; }
  .mp-tabs::-webkit-scrollbar, .mp-subtabs::-webkit-scrollbar { display: none; }
  .mp-tabs { margin-top: 0; flex: 1 1 auto; min-width: 0; border-bottom: 0; }
  .mp-tabhead { display: flex; align-items: center; gap: 0.5rem; min-width: 0; border-bottom: 1px solid var(--border); }
  .mp-tabhead > .draft-badge { flex: none; align-self: center; }
  /* Sheet tabs and the certainty key share one band on a wide screen. */
  .mp-tabbar { display: flex; flex-direction: column; gap: 0.5rem; }
  @media (min-width: 1100px) {
    .mp-tabbar { flex-direction: row; align-items: flex-end; justify-content: space-between; gap: 1.5rem; border-bottom: 1px solid var(--border); }
    .mp-tabhead { border-bottom: 0; min-width: 0; }
    .mp-tabbar .mp-legend { padding-bottom: 0.85rem; flex: none; }
  }
  @media (max-width: 680px) { .mp-legend { gap: 0.25rem 0.75rem; font-size: 0.8125rem; } .mp-legend-item { gap: 0.35rem; } }
  .mp-tab, .mp-subtab {
    flex: none;
    min-height: 2.75rem;
    padding: 0 1rem;
    white-space: nowrap;
    font-family: var(--font-ui);
    font-size: 0.9375rem;
    font-weight: 600;
    background: none;
    border: none;
    border-bottom: 2px solid transparent;
    color: var(--text-mid);
    cursor: pointer;
  }
  .mp-tab[aria-selected="true"], .mp-subtab[aria-selected="true"] { color: var(--text); border-bottom-color: var(--accent); }
  .mp-tab:hover, .mp-subtab:hover { color: var(--accent); }
  .mp-tab:focus-visible, .mp-subtab:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

  /* Achaeans / Trojans & allies: a small two-way switch, a sub-choice under the
     sheet tabs, not a second row of tabs. */
  .mp-subtabs { display: inline-flex; align-self: flex-start; overflow: visible; gap: 0; border: 1px solid var(--edge-ui); border-radius: var(--radius-1); }
  .mp-subtab { min-height: 2.25rem; padding: 0 0.75rem; font-size: 0.8125rem; border-bottom: 0; border-radius: calc(var(--radius-1) - 1px); }
  .mp-subtab[aria-selected="true"] { background: var(--accent); color: var(--on-accent); }
  .mp-subtab[aria-selected="true"]:hover { color: var(--on-accent); }
  .mp-subtab:focus-visible { outline-offset: 0; }

  .mp-panel { display: flex; flex-direction: column; gap: 0.8rem; }
  .mp-explorer { display: grid; grid-template-columns: minmax(0, 1.5fr) minmax(260px, 1fr); gap: 1rem; align-items: start; }
  /* The contingent list runs the height of the map (the panel takes the row's
     height without adding to it); on a narrow screen it stacks and shows every row. */
  @media (min-width: 861px) {
    .mp-explorer { align-items: stretch; }
    .mp-explorer :global(.cp-panel) { height: 0; min-height: 100%; }
    .mp-explorer :global(.cp-panel .cp-list) { flex: 1 1 0; min-height: 10rem; max-height: none; }
  }
  @media (max-width: 860px) {
    .mp-explorer { grid-template-columns: 1fr; }
    .mp-explorer :global(.cp-panel .cp-list) { max-height: none; overflow-y: visible; }
  }
  .mp-map-column { display: flex; flex-direction: column; gap: 0.45rem; min-width: 0; }
  .mp-selection-note { margin: 0; font-family: var(--font-ui); font-size: 0.875rem; color: var(--text-mid); }
  .mp-clear-selection { margin-left: 0.35rem; padding: 0; color: var(--accent); background: none; border: 0; font: inherit; font-weight: 600; cursor: pointer; }
  .mp-clear-selection:hover { text-decoration: underline; }
  .mp-clear-selection:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

  .mp-route-note { margin: 0; font-size: 1rem; line-height: 1.55; color: var(--text-mid); max-width: 46rem; text-wrap: pretty; }

  .mp-story-row { display: flex; flex-wrap: wrap; align-items: center; gap: 0.7rem; }

  /* Map / Story: words between a thin rule; the chosen one in ink over garnet. */
  .mp-story-toggle { display: inline-flex; align-items: center; gap: 0; border: 0; border-radius: 0; padding: 0; width: fit-content; }
  .mp-story-btn {
    min-height: 2.25rem;
    padding: 0 0.625rem;
    font-family: var(--font-ui);
    font-size: 0.8125rem;
    font-weight: 500;
    background: none;
    color: var(--text-mid);
    border: none;
    border-radius: 0;
    cursor: pointer;
  }
  .mp-story-btn + .mp-story-btn { background: linear-gradient(var(--edge-ui), var(--edge-ui)) left center / 1px 0.875rem no-repeat; }
  .mp-story-btn[aria-pressed="true"] { color: var(--text); font-weight: 600; text-decoration: underline 2px var(--accent); text-underline-offset: 0.45em; }
  .mp-story-btn:hover:not([aria-pressed="true"]) { color: var(--text); }
  .mp-story-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

  /* Play control (John's directive, 2026-07-18): full step controls beside
     the Map/Story toggle. */
  .mp-player { display: inline-flex; align-items: center; gap: 0.4rem; font-family: var(--font-ui); }
  .mp-player-btn {
    min-height: 2rem;
    padding: 0 0.75rem;
    font-family: var(--font-ui);
    font-size: 0.6875rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    background: none;
    color: var(--text);
    border: 1px solid var(--edge-ui);
    border-radius: var(--radius-1);
    cursor: pointer;
  }
  .mp-player-btn:hover:not(:disabled) { border-color: var(--accent); color: var(--accent); }
  .mp-player-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  .mp-player-btn:disabled { opacity: 0.4; cursor: default; }
  .mp-player-indicator { font-size: 0.8125rem; color: var(--text-mid); font-variant-numeric: tabular-nums; }

  /* Mobile fallback for story-mode captions (LandmarkMap hides its
     always-visible caption cards below 480px — see that component's own
     media query) — a fully keyboard/tap-operable list of the same 15
     coord-bearing stations, in telling order. */
  .mp-story-mobile-list { display: none; list-style: none; margin: 0; padding: 0; font-family: var(--font-ui); }
  @media (max-width: 480px) {
    .mp-story-mobile-list { display: flex; flex-direction: column; gap: 0.4rem; }
  }
  .mp-story-mobile-list li { border-bottom: 1px solid var(--border); }
  .mp-story-mobile-list a {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.5rem 0.6rem;
    text-decoration: none;
    color: var(--text);
  }
  .mp-story-mobile-list a:hover,
  .mp-story-mobile-list a:focus-visible { background: var(--greek-hover); }
  .mp-story-mobile-list a:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
  .mp-story-item-body { flex: 1; min-width: 0; }
  .mp-story-item-name { display: block; font-weight: 700; font-size: 0.9375rem; }
  .mp-story-item-note { display: block; font-size: 0.8125rem; line-height: 1.4; color: var(--text-mid); }

  .mp-story-num {
    flex: none;
    display: flex;
    align-items: center;
    justify-content: center;
    width: 20px;
    height: 20px;
    border-radius: 50%;
    background: var(--accent);
    color: var(--on-accent);
    font-size: 0.68rem;
    font-weight: 700;
  }

  .mp-beyond-edge { border-top: 1px dashed var(--border); padding-top: 0.7rem; font-family: var(--font-ui); }
  .mp-beyond-edge h2 { margin: 0 0 0.25rem; font-size: var(--step-1); font-family: var(--font-display); font-weight: 400; line-height: 1.2; color: var(--text); }
  .mp-beyond-edge-note { margin: 0 0 0.75rem; font-size: 0.9375rem; line-height: 1.5; color: var(--text-mid); font-style: italic; max-width: 46rem; }
  .mp-beyond-edge ol { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.35rem; }
  .mp-beyond-edge li { border-bottom: 1px solid var(--border); }
  .mp-beyond-edge a {
    display: flex;
    align-items: flex-start;
    gap: 0.5rem;
    padding: 0.45rem 0.6rem;
    text-decoration: none;
    color: var(--text);
    font-size: 0.9375rem;
  }
  .mp-beyond-edge a:hover,
  .mp-beyond-edge a:focus-visible { background: var(--greek-hover); }
  .mp-beyond-edge a:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
  .mp-beyond-edge-item { color: var(--text-mid); }

  .mp-journey-legend { display: flex; flex-wrap: wrap; gap: 0.5rem 1.25rem; font-family: var(--font-ui); font-size: 0.875rem; font-weight: 600; color: var(--text); }
  .mp-journey-legend-item { display: flex; align-items: center; gap: 0.4rem; cursor: pointer; }
  .mp-journey-legend-item input { cursor: pointer; }
  .mp-journey-swatch { width: 32px; height: 6px; flex: none; }
  .mp-journey-swatch line { fill: none; }

  /* Verified traveler-timing notes (John, 2026-07-18) — text-parity
     companion to the map's own note markers; see the Journeys tab markup. */
  .mp-journey-timing { font-family: var(--font-ui); font-size: 0.9375rem; line-height: 1.5; color: var(--text-mid); }
  .mp-journey-timing h2 { margin: 0 0 0.5rem; font-size: var(--step-1); font-family: var(--font-display); font-weight: 400; line-height: 1.2; color: var(--text); }
  .mp-journey-timing ul { margin: 0; padding-left: 1.2rem; display: flex; flex-direction: column; gap: 0.3rem; }
  .mp-journey-timing strong { color: var(--text); }
  .mp-timing-greek { font-family: var(--font-greek); margin: 0 0.3rem; }
  .mp-timing-cite { color: var(--text-mid); }

  .mp-unlocated { font-family: var(--font-ui); font-size: 0.9375rem; line-height: 1.5; color: var(--text-mid); }
  .mp-unlocated summary { cursor: pointer; font-weight: 600; color: var(--text); }
  .mp-unlocated ul { margin: 0.5rem 0 0; padding-left: 1.2rem; columns: 2; column-gap: 1.5rem; }
  @media (max-width: 640px) { .mp-unlocated ul { columns: 1; } }
  .mp-unlocated li { margin-bottom: 0.15rem; break-inside: avoid; }
  /* The place a link opened the sheet for, when it has no site to draw. */
  .mp-unlocated li.mp-focus { margin-left: -0.5rem; padding: 0.125rem 0.5rem; border-radius: var(--radius-1); background: var(--accent-bg, color-mix(in srgb, var(--accent) 12%, transparent)); color: var(--text); font-weight: 600; }
  .mp-unlocated li:focus { outline: 2px solid var(--accent); outline-offset: -2px; }
  .mp-tier-word { color: var(--text-mid); }
</style>
