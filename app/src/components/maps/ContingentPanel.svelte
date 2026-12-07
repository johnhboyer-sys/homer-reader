<script lang="ts">
  // The Ships/Catalogue explorer's side panel: sort toggles + a fully
  // keyboard-operable list of contingents, plus the detail block for whichever
  // contingent is selected (leaders, ship count, toponyms, reader deep link).
  // Independent of the map — every control here is a real <button>, so Tab +
  // Enter/Space (and ArrowUp/ArrowDown as a roving-focus convenience) work
  // with no mouse, satisfying "the contingent PANEL must be fully
  // keyboard-operable even if map pins are mouse-first" (CLAUDE.md brief).
  import {
    sortContingents,
    leaderDisplayName,
    contingentLocValue,
    type Contingent,
    type Place,
    type CharacterRef,
    type CatalogueSort,
  } from '@shared/lib/maps';
  import { workPath } from '@shared/lib/works';
  import { formatLocValue } from '@shared/lib/citation';
  import { onMount } from 'svelte';
  import { rowsBelow, rowInView, scrollClearOfFade, fadeWidths } from '../../lib/scroll-hint';

  export let base: string;
  export let contingents: Contingent[];
  export let placesById: Map<string, Place>;
  export let charactersById: Map<string, CharacterRef>;
  export let selectedId: string | null;
  export let sort: CatalogueSort;
  export let showShips = true;
  export let readerWork = 'iliad';
  export let readerBook = 2;
  export let onSelect: (id: string) => void;
  export let onSortChange: (mode: CatalogueSort) => void;

  const SORTS: { id: CatalogueSort; label: string }[] = [
    { id: 'catalogue', label: 'Catalogue order' },
    { id: 'ships-desc', label: 'Ships ↓' },
    { id: 'alpha', label: 'A–Z' },
  ];

  $: sorted = sortContingents(contingents, sort);
  $: selected = sorted.find((c) => c.id === selectedId) ?? null;
  $: readerHref = selected
    ? `${base}${workPath(readerWork, readerBook)}?loc=${formatLocValue(readerWork, String(readerBook), selected.lines[0])}`
    : null;

  let listEl: HTMLDivElement;
  // On desktop the list is as tall as the map and scrolls; say how many rows
  // lie below the fold (none on a phone, where the list shows every row).
  let below = 0;
  // The bottom fade covers only a row the fold cuts off, as wide as its visible part.
  let fadeEnd = 0;
  // Row bounds and the list's height are read when layout changes (measure);
  // a scroll moves only scrollTop, so it repaints from this cache (paint).
  let rowBoxes: { offsetTop: number; offsetHeight: number }[] = [];
  let listHeight = 0;
  function paint() {
    if (!listEl) { below = 0; fadeEnd = 0; return; }
    below = rowsBelow({ scrollTop: listEl.scrollTop, clientHeight: listHeight, children: rowBoxes });
    fadeEnd = fadeWidths(rowBoxes.map((c) => [c.offsetTop, c.offsetTop + c.offsetHeight] as [number, number]), listEl.scrollTop, listHeight).end;
  }
  function measure() {
    rowBoxes = listEl ? Array.from(listEl.children as HTMLCollectionOf<HTMLElement>, (c) => ({ offsetTop: c.offsetTop, offsetHeight: c.offsetHeight })) : [];
    listHeight = listEl ? listEl.clientHeight : 0;
    paint();
  }
  // At most one repaint per animation frame, however many scroll events arrive.
  let framePending = false;
  function onScroll() {
    if (framePending) return;
    framePending = true;
    requestAnimationFrame(() => { framePending = false; paint(); noteFocus(); });
  }
  // The list is as tall as the map, which changes with a pick; the focused row
  // must stay out of the fade band when it does. A focused row the reader has
  // scrolled out of view stays where it is. Whether it was in view is read
  // before the resize (on scroll and focus), since a shrink can clip it.
  let focusShown = false;
  function noteFocus() {
    const row = document.activeElement;
    focusShown = !!listEl && row instanceof HTMLElement && row.parentElement === listEl && rowInView(listEl, row);
  }
  function resized() { measure(); if (focusShown) clearFocused(); noteFocus(); }
  let resizeObserver: ResizeObserver | undefined;
  function observeSize(el: HTMLElement) {
    if (typeof ResizeObserver !== 'function') return;
    resizeObserver ??= new ResizeObserver(resized);
    resizeObserver.observe(el);
    return { destroy: () => resizeObserver?.unobserve(el) };
  }
  onMount(() => {
    measure();
    window.addEventListener('resize', measure, { passive: true });
    return () => { window.removeEventListener('resize', measure); };
  });
  $: if (listEl && sorted) void Promise.resolve().then(measure);
  // The bottom fade covers the row the fold cuts off, so a focused row (Tab or
  // arrow keys) is scrolled up out of it. At the end of the list the fade is
  // off and rows there stay where they are.
  function clearFocused() {
    const row = document.activeElement;
    if (!listEl || !(row instanceof HTMLElement) || row.parentElement !== listEl) return;
    measure();
    const to = scrollClearOfFade(listEl, row, fadeEnd);
    if (Math.abs(to - listEl.scrollTop) > 0.5) listEl.scrollTop = to;
  }
  function moveFocus(delta: number) {
    const buttons = Array.from(listEl.querySelectorAll<HTMLButtonElement>('button[role="option"]'));
    const i = buttons.findIndex((b) => b === document.activeElement);
    const next = buttons[Math.min(Math.max(i + delta, 0), buttons.length - 1)];
    next?.focus();
  }
  function onListKeydown(e: KeyboardEvent) {
    if (e.key === 'ArrowDown') { e.preventDefault(); moveFocus(1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); moveFocus(-1); }
    else if (e.key === 'Home') { e.preventDefault(); moveFocus(-Infinity); }
    else if (e.key === 'End') { e.preventDefault(); moveFocus(Infinity); }
  }
</script>

<div class="cp-panel">
  <div class="cp-sort" role="group" aria-label="Sort contingents">
    {#each SORTS as s}
      <button
        type="button"
        class="cp-sort-btn"
        aria-pressed={sort === s.id}
        on:click={() => onSortChange(s.id)}
      >{s.label}</button>
    {/each}
  </div>

  <div
    class="cp-list"
    role="listbox"
    aria-label="Contingents"
    bind:this={listEl}
    use:observeSize
    data-more={below > 0 ? 'end' : ''}
    style:--fade-end="{fadeEnd}px"
    on:scroll={onScroll}
    on:keydown={onListKeydown}
    on:focusin={() => { clearFocused(); noteFocus(); }}
    on:focusout={() => (focusShown = false)}
  >
    {#each sorted as c (c.id)}
      <button
        type="button"
        role="option"
        aria-selected={c.id === selectedId}
        class="cp-row"
        class:selected={c.id === selectedId}
        use:observeSize
        on:click={() => onSelect(c.id)}
      >
        <span class="cp-row-name">{c.name}</span>
        <span class="cp-row-ships">{showShips && c.ships != null ? `${c.ships} ships` : '—'}</span>
      </button>
    {/each}
  </div>

  <div class="cp-more" aria-hidden="true" data-show={below > 0}>{below} more below &darr;</div>

  <div class="cp-detail" aria-live="polite">
    {#if selected}
      <h3 class="cp-detail-name">{selected.name}</h3>
      <dl class="cp-detail-facts">
        <dt>Ships</dt>
        <dd>{selected.ships != null ? selected.ships : 'None counted (Homer gives no ship tally for this contingent)'}</dd>
        <dt>Leaders</dt>
        <dd>
          {#each selected.leaders as id, i}
            {@const ld = leaderDisplayName(id, charactersById)}<span class="cp-leader" class:unknown={!ld.known}>{ld.name}</span>{i < selected.leaders.length - 1 ? ', ' : ''}
          {/each}
        </dd>
        <dt>Toponyms</dt>
        <dd class="cp-toponyms">
          {#each selected.places as id, i}
            {@const p = placesById.get(id)}<span class="cp-toponym" class:no-coords={!p?.coords}>{p?.name ?? id}</span>{i < selected.places.length - 1 ? ', ' : ''}
          {/each}
        </dd>
      </dl>
      {#if selected.note}<p class="cp-detail-note">{selected.note}</p>{/if}
      {#if readerHref}
        <a class="cp-detail-link" href={readerHref}>Read this entry in the Catalogue &rarr;</a>
      {/if}
    {:else}
      <p class="cp-detail-empty">Select a contingent to see its leaders, ship count, and toponyms.</p>
    {/if}
  </div>
</div>

<style>
  .cp-panel {
    display: flex;
    flex-direction: column;
    gap: 0.75rem;
    font-family: var(--font-ui);
    color: var(--text);
  }

  /* Sort: words between thin rules; the chosen one in ink over garnet. */
  .cp-sort { display: flex; flex-wrap: wrap; align-items: center; gap: 0; }
  .cp-sort-btn {
    min-height: 2.25rem;
    padding: 0 0.625rem;
    font-family: var(--font-ui);
    font-size: 0.8125rem;
    font-weight: 500;
    background: none;
    color: var(--text-mid);
    border: 0;
    border-radius: 0;
    cursor: pointer;
  }
  .cp-sort-btn:first-child { padding-left: 0; }
  .cp-sort-btn + .cp-sort-btn { background: linear-gradient(var(--edge-ui), var(--edge-ui)) left center / 1px 0.875rem no-repeat; }
  .cp-sort-btn[aria-pressed="true"] { color: var(--text); font-weight: 600; text-decoration: underline 2px var(--accent); text-underline-offset: 0.45em; }
  .cp-sort-btn:hover:not([aria-pressed="true"]) { color: var(--text); }
  .cp-sort-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

  .cp-list {
    position: relative; /* rows' offsetTop is read from the list (rowsBelow) */
    max-height: 260px;
    overflow-y: auto;
    border-top: 1px solid var(--text);
    border-bottom: 1px solid var(--border);
  }
  /* The same fade as the sideways rows, turned downward. */
  .cp-list[data-more="end"] {
    -webkit-mask-image: linear-gradient(to bottom, #000 calc(100% - var(--fade-end, 0px)), transparent);
    mask-image: linear-gradient(to bottom, #000 calc(100% - var(--fade-end, 0px)), transparent);
  }
  /* While a row has keyboard focus the fade is off, so the row and its focus
     ring are never dimmed; the "N more below" cue stays. */
  .cp-list:has(:focus-visible) {
    -webkit-mask-image: none;
    mask-image: none;
  }
  /* The cue sits in its own solid strip below the list, outside the mask. */
  .cp-more { margin-top: 0.25rem; font-size: 0.78rem; font-weight: 600; color: var(--text-mid); text-align: center; visibility: hidden; }
  .cp-more[data-show="true"] { visibility: visible; }
  .cp-row {
    display: flex;
    justify-content: space-between;
    gap: 0.5rem;
    width: 100%;
    padding: 0.4rem 0.6rem;
    background: transparent;
    color: var(--text);
    border: none;
    border-bottom: 1px solid var(--border);
    font-family: var(--font-ui);
    font-size: 0.84rem;
    text-align: left;
    cursor: pointer;
  }
  .cp-list .cp-row:last-child { border-bottom: none; }
  .cp-row:hover { background: var(--greek-hover); }
  .cp-row.selected { background: transparent; color: var(--text); font-weight: 600; box-shadow: inset 3px 0 0 var(--accent); }
  .cp-row:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
  .cp-row-ships { color: var(--text-mid); white-space: nowrap; }
  .cp-row.selected .cp-row-ships { color: var(--text); }

  .cp-detail {
    border-top: 1px solid var(--text);
    padding: 0.7rem 0 0;
    min-height: 4rem;
  }
  .cp-detail-name { margin: 0 0 0.4rem; font-family: var(--font-display); font-size: 1.05rem; }
  .cp-detail-facts { margin: 0; font-size: 0.82rem; }
  .cp-detail-facts dt { color: var(--text-mid); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.06em; margin-top: 0.5rem; }
  .cp-detail-facts dd { margin: 0.1rem 0 0; }
  .cp-leader.unknown { color: var(--text-mid); font-style: italic; }
  .cp-toponym.no-coords { color: var(--text-mid); }
  .cp-detail-note { margin: 0.6rem 0 0; font-size: 0.8rem; color: var(--text-mid); font-style: italic; }
  .cp-detail-link {
    display: inline-block;
    margin-top: 0.6rem;
    font-size: 0.82rem;
    font-weight: 600;
    color: var(--accent);
    text-decoration: none;
  }
  .cp-detail-link:hover { text-decoration: underline; }
  .cp-detail-empty { margin: 0; font-size: 0.82rem; color: var(--text-mid); }
</style>
