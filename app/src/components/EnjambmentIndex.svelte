<script lang="ts">
  import { onMount } from 'svelte';
  import { fetchEnjambment, fetchEnjambmentVerses } from '@shared/lib/data';
  import { formatCite, formatLocValue } from '@shared/lib/citation';
  import {
    DEFAULT_VIEW, acrossOf, placesOf, shareLabel, viewRows,
    type Ends, type EnjambmentRow, type EnjambmentVerses, type Place, type Sort,
  } from '@shared/lib/enjambment';
  import { WORKS, getWork, workPath } from '@shared/lib/works';

  /** The first rows of the default view, in the page before the full list loads. */
  export let initialRows: EnjambmentRow[];
  /** How many rows the default view has in all. */
  export let initialCount: number;
  export let base = '';

  const PAGE_SIZE = 50;
  const WITHIN_SHOWN = 40;
  const number = new Intl.NumberFormat('en-US');
  const ENDS: { value: Ends; label: string }[] = [
    { value: 'runs', label: 'Where the sentence runs on' },
    { value: 'any', label: 'At every verse end' },
  ];
  const SORTS: { value: Sort; label: string }[] = [
    { value: 'share', label: 'Share that cross' },
    { value: 'across', label: 'Times across' },
    { value: 'total', label: 'Times in all' },
    { value: 'alphabetical', label: 'Alphabetical' },
  ];
  const POEMS = [{ id: '', title: 'Both poems' }, ...WORKS.map(({ id, title }) => ({ id, title }))];

  let { poem, minimum, ends, sort, query } = DEFAULT_VIEW;
  let page = 0;
  let allRows: EnjambmentRow[] | null = null;
  let failed = false;
  let open = new Set<string>();
  let allWithin = new Set<string>();
  let verses: EnjambmentVerses | null = null;
  let versesFailed = false;

  async function load() {
    failed = false;
    try {
      allRows = (await fetchEnjambment()).rows;
    } catch {
      failed = true;
    }
  }
  onMount(load);

  $: view = { poem, minimum, ends, sort, query };
  // Until the full list is here, only the view the page came with can be shown.
  $: untouched = page === 0 && !query.trim() && (['poem', 'minimum', 'ends', 'sort'] as const).every((k) => view[k] === DEFAULT_VIEW[k]);
  $: ready = allRows !== null || untouched;
  $: rows = ready ? viewRows(allRows ?? initialRows, view) : [];
  $: count = allRows ? rows.length : initialCount;
  $: pageCount = Math.max(1, Math.ceil(count / PAGE_SIZE));
  $: shown = rows.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE);
  $: where = poem ? `the ${getWork(poem)?.title}` : 'the two poems';

  function setMinimum(input: HTMLInputElement) {
    minimum = Math.max(2, Math.floor(input.valueAsNumber) || DEFAULT_VIEW.minimum);
    page = 0;
  }

  async function toggle(key: string) {
    open = new Set(open.has(key) ? [...open].filter((k) => k !== key) : [...open, key]);
    if (!open.has(key) || verses) return;
    versesFailed = false;
    try {
      verses = await fetchEnjambmentVerses();
    } catch {
      versesFailed = true;
    }
  }

  const cite = (p: Place) =>
    `${getWork(p.work)?.abbr ?? p.work} ${formatCite(p.work, String(p.book), p.line)}${p.kind === 'within' ? '' : `–${p.next}`}`;
  const href = (p: Place) => `${base}${workPath(p.work, p.book)}?loc=${formatLocValue(p.work, String(p.book), p.line)}`;
  const verse = (all: EnjambmentVerses, p: Place, line: number) => all[p.work]?.[`${p.book}.${line}`] ?? '';

  /** What an opened row lists: every occurrence, under where it stands. */
  function groupsOf(row: EnjambmentRow, inPoem: string) {
    const places = placesOf(row, inPoem);
    return [
      { kind: 'runs', title: 'Across a verse end, the sentence running on', places: acrossOf(places, 'runs') },
      { kind: 'stops', title: 'Across a verse end where the sentence ends', places: places.filter((p) => p.kind === 'stops') },
      { kind: 'within', title: 'Inside one verse', places: places.filter((p) => p.kind === 'within') },
    ].filter((g) => g.places.length);
  }
</script>

<section class="enj" aria-label="Repeated phrases that cross a verse end">
  <div class="pg-bar enj-bar">
    <label class="enj-find" for="enj-find">
      <span class="enj-label">Find a phrase</span>
      <input id="enj-find" type="search" bind:value={query} on:input={() => page = 0} placeholder="Greek or plain letters" autocomplete="off" autocapitalize="none" spellcheck="false" />
    </label>
    <div class="enj-set" role="group" aria-label="Poem">
      <ul class="pg-chips">
        {#each POEMS as p}
          <li><button type="button" class="pg-chip" aria-pressed={poem === p.id} on:click={() => { poem = p.id; page = 0; }}>{p.title}</button></li>
        {/each}
      </ul>
    </div>
  </div>

  <div class="enj-options">
    <div class="enj-set" role="group" aria-labelledby="enj-ends-label">
      <span class="enj-label" id="enj-ends-label">Count a crossing</span>
      <ul class="pg-chips">
        {#each ENDS as e}
          <li><button type="button" class="pg-chip" aria-pressed={ends === e.value} on:click={() => { ends = e.value; page = 0; }}>{e.label}</button></li>
        {/each}
      </ul>
    </div>
    <label class="enj-set" for="enj-minimum">
      <span class="enj-label">Lowest count</span>
      <input id="enj-minimum" type="number" min="2" step="1" value={minimum} on:change={(e) => setMinimum(e.currentTarget)} />
    </label>
    <label class="enj-set" for="enj-sort">
      <span class="enj-label">Sort by</span>
      <select id="enj-sort" value={sort} on:change={(e) => { sort = e.currentTarget.value as Sort; page = 0; }}>
        {#each SORTS as s}<option value={s.value}>{s.label}</option>{/each}
      </select>
    </label>
  </div>

  {#if failed}
    <p class="enj-note" role="alert">
      The full list could not load.
      <button type="button" class="enj-text-button" on:click={load}>Try again</button>
    </p>
  {/if}
  <p class="enj-note" aria-live="polite">
    {#if ready}
      {number.format(count)} {count === 1 ? 'phrase crosses' : 'phrases cross'} a verse end, of those found {number.format(minimum)} or more times in {where}.{ends === 'runs' ? ' A crossing where the sentence ends is counted only under In all.' : ''}
    {:else if !failed}
      Loading the full list…
    {/if}
  </p>

  {#if shown.length}
    <div class="enj-cols enj-head" aria-hidden="true">
      <span>Phrase</span><span>In all</span><span>Inside</span><span>Across</span><span>Share</span>
    </div>
    <ol class="enj-list">
      {#each shown as item, i (item.row.k)}
        {@const key = item.row.k}
        <li>
          <button type="button" class="enj-cols enj-row" aria-expanded={open.has(key)} aria-controls={`enj-${page}-${i}`} on:click={() => toggle(key)}>
            <span class="enj-phrase" lang="grc">{item.row.t}</span>
            <span class="enj-n"><span class="enj-n-label">In all</span> {number.format(item.total)}</span>
            <span class="enj-n"><span class="enj-n-label">Inside</span> {number.format(item.within)}</span>
            <span class="enj-n"><span class="enj-n-label">Across</span> {number.format(item.across)}</span>
            <span class="enj-n enj-share"><span class="enj-n-label">Share</span> {shareLabel(item.share)}</span>
          </button>
          <div id={`enj-${page}-${i}`} class="enj-places" hidden={!open.has(key)}>
            {#if open.has(key)}
              {#if versesFailed}<p class="enj-note" role="alert">The verses could not load. The links still open them.</p>{/if}
              {#each groupsOf(item.row, poem) as group}
                {@const cut = group.kind === 'within' && !allWithin.has(key) ? WITHIN_SHOWN : group.places.length}
                <h3 class="enj-places-head">{group.title} <span>{number.format(group.places.length)}</span></h3>
                {#if group.kind === 'within'}
                  <ul class="pg-cites">
                    {#each group.places.slice(0, cut) as p}<li><a class="pg-cite" href={href(p)}>{cite(p)}</a></li>{/each}
                  </ul>
                  {#if cut < group.places.length}
                    <button type="button" class="enj-text-button" on:click={() => allWithin = new Set([...allWithin, key])}>Show all {number.format(group.places.length)}</button>
                  {/if}
                {:else}
                  <ul class="enj-crossings">
                    {#each group.places as p}
                      <li>
                        <a class="pg-cite" href={href(p)}>{cite(p)}</a>
                        {#if verses}
                          {@const first = verse(verses, p, p.line)}
                          {@const second = verse(verses, p, p.next ?? 0)}
                          <p class="enj-verses" lang="grc">
                            <span>{first.slice(0, p.from)}<b>{first.slice(p.from)}</b></span>
                            <span><b>{second.slice(0, p.to)}</b>{second.slice(p.to)}</span>
                          </p>
                        {/if}
                      </li>
                    {/each}
                  </ul>
                {/if}
              {/each}
            {/if}
          </div>
        </li>
      {/each}
    </ol>
    {#if pageCount > 1}
      <nav class="enj-pager" aria-label="Pages of phrases">
        <button type="button" class="pg-btn" disabled={page === 0} on:click={() => page -= 1}>Previous</button>
        <span>Page {page + 1} of {pageCount}</span>
        <button type="button" class="pg-btn" disabled={page >= pageCount - 1} on:click={() => page += 1}>Next</button>
      </nav>
    {/if}
  {:else if ready}
    <p class="pg-empty enj-empty">No phrase matches. Try a lower count or both poems.</p>
  {/if}
</section>

<style>
  /* The sticky bar, chips, citations and buttons are the reference pages' own
     (styles/edition-pages.css); the rows follow RepetitionsIndex. */
  .enj-find { display: flex; align-items: center; gap: 0.75rem; flex: 1 1 20rem; max-width: 34rem; min-width: 0; }
  .enj-label { flex: none; font: 600 var(--step--1)/1 var(--font-ui); color: var(--text-mid); }
  .enj input, .enj select { height: 2.5rem; border: 1px solid var(--edge-ui); border-radius: var(--radius-1); background: var(--page-bg); color: var(--text); }
  .enj-find input { flex: 1 1 auto; min-width: 0; padding: 0 1rem; font-family: var(--font-greek); font-size: 1.125rem; }
  .enj-find input::placeholder { font: 500 0.9375rem/1 var(--font-ui); color: var(--text-light); opacity: 1; }
  .enj-options { display: flex; flex-wrap: wrap; align-items: center; gap: 0.25rem var(--space-6); padding: var(--space-3) 0 0; }
  .enj-set { display: flex; flex-wrap: wrap; align-items: center; gap: 0.25rem 0.5rem; }
  .enj-set input { width: 4.5rem; padding: 0 0.625rem; font: 500 0.9375rem/1 var(--font-ui); font-variant-numeric: tabular-nums; }
  .enj-set select { padding: 0 0.625rem; font: 500 0.9375rem/1 var(--font-ui); }
  .enj input:focus-visible, .enj select:focus-visible { outline: 2px solid var(--accent); outline-offset: 0; }
  .enj-note { margin: var(--space-4) 0 var(--space-3); font: 500 var(--step--1)/1.4 var(--font-ui); color: var(--text-mid); }
  .enj-text-button { padding: 0.375rem 0; border: 0; background: none; font: 600 var(--step--1)/1.4 var(--font-ui); color: var(--accent); cursor: pointer; }
  .enj-text-button:hover { text-decoration: underline; text-underline-offset: 0.2em; }

  .enj-cols { display: grid; grid-template-columns: minmax(0, 34rem) repeat(4, 4.5rem); gap: 0 var(--space-3); align-items: baseline; }
  .enj-head { padding-bottom: 0.5rem; font: 600 var(--step--1)/1.2 var(--font-ui); color: var(--text-mid); }
  .enj-head span:not(:first-child) { text-align: right; }
  .enj-list { list-style: none; margin: 0; padding: 0; border-top: 2px solid var(--text); }
  .enj-list > li { border-bottom: 1px solid var(--border); }
  .enj-row { width: 100%; padding: 0.875rem 0; border: 0; background: none; color: var(--text); text-align: left; cursor: pointer; }
  .enj-row:hover .enj-phrase { color: var(--accent); }
  .enj-phrase { font-family: var(--font-greek); font-size: 1.3125rem; line-height: 1.4; overflow-wrap: anywhere; }
  .enj-phrase::before { content: '›'; display: inline-block; width: 1rem; line-height: 1; transform-origin: 0.1875rem 55%; font-family: var(--font-ui); color: var(--text-mid); }
  .enj-row[aria-expanded='true'] .enj-phrase::before { transform: rotate(90deg); }
  .enj-n { font: 500 0.9375rem/1.4 var(--font-ui); font-variant-numeric: tabular-nums; text-align: right; color: var(--text-mid); }
  .enj-share { font-weight: 600; color: var(--text); }
  .enj-n-label { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }

  .enj-places { padding: 0 0 var(--space-5) 1rem; }
  .enj-places-head { margin-top: var(--space-4); font: 600 var(--step--1)/1.4 var(--font-ui); color: var(--text); }
  .enj-places-head span { margin-left: 0.5rem; font-weight: 500; font-variant-numeric: tabular-nums; color: var(--text-mid); }
  .enj-crossings { list-style: none; margin: 0.5rem 0 0; padding: 0; }
  .enj-crossings > li { display: grid; grid-template-columns: 9rem minmax(0, 1fr); gap: 0 var(--space-4); padding: 0.375rem 0; align-items: baseline; }
  .enj-verses { font-family: var(--font-greek); font-size: 1.125rem; line-height: 1.5; color: var(--text-mid); }
  /* A verse too long for the measure turns with an indent, as in the reader. */
  .enj-verses span { display: block; padding-left: 1.5rem; text-indent: -1.5rem; }
  .enj-verses b { font-weight: 700; color: var(--text); }
  .enj-pager { display: flex; align-items: center; justify-content: center; gap: var(--space-4); margin-top: var(--space-5); font: 500 var(--step--1)/1 var(--font-ui); color: var(--text-mid); }
  .enj-pager .pg-btn { background: transparent; cursor: pointer; }
  .enj-pager .pg-btn:disabled { color: var(--text-mid); border-color: var(--border); cursor: default; }

  @media (max-width: 760px) {
    /* As on the repetitions page, the placeholder stands in for the label,
       which stays in the tree. */
    .enj-find .enj-label { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
    .enj-bar { flex-wrap: wrap; gap: 0 var(--space-3); }
    .enj-find { flex: 1 1 100%; max-width: none; }
    .enj-bar .pg-chips, .enj-options .pg-chips { margin-left: -0.5rem; }
    .enj-options { gap: var(--space-2) var(--space-4); }
    .enj-options .enj-set { gap: 0.25rem 0.375rem; }
    .enj-set input { width: 3.25rem; }
    .enj-set select { padding: 0 0.25rem; }
    /* The phrase on its own line, then its four numbers, each with its name. */
    .enj-head { display: none; }
    .enj-row { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 0.375rem 0; }
    .enj-phrase { grid-column: 1 / -1; font-size: 1.25rem; }
    .enj-n { text-align: left; }
    .enj-n:nth-child(2) { padding-left: 1rem; }
    .enj-n-label { position: static; display: block; width: auto; height: auto; clip-path: none; font: 500 var(--step--2)/1.3 var(--font-ui); color: var(--text-mid); }
    .enj-crossings > li { grid-template-columns: minmax(0, 1fr); }
    .enj-verses { font-size: 1.0625rem; }
  }
</style>
