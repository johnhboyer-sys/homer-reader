<script lang="ts">
  // A small "?" button for the reader header that opens a Help modal explaining
  // the reader's features.
  //
  // The button renders inline in the header; the modal is a position:fixed
  // overlay, so where this component sits in the DOM doesn't affect layout.
  import { onMount, onDestroy, tick } from 'svelte';

  let showHelp = false;
  let helpModal: HTMLDivElement;
  let helpTrigger: HTMLElement | null = null;

  async function openHelp(e?: Event) {
    helpTrigger = e?.currentTarget instanceof HTMLElement
      ? e.currentTarget
      : document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    showHelp = true;
    (window as unknown as { __arHelpPending?: boolean }).__arHelpPending = false;
    await tick();
    helpModal?.focus();
  }
  function closeHelp() {
    showHelp = false;
    helpTrigger?.focus();
    helpTrigger = null;
  }

  function onKeydown(e: KeyboardEvent) {
    if (!showHelp) return;
    if (e.key === 'Escape') {
      closeHelp();
      return;
    }
    if (e.key !== 'Tab') return;
    const els = helpModal
      ? Array.from(helpModal.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
        )).filter((el) => !el.hasAttribute('disabled') && el.tabIndex !== -1)
      : [];
    if (els.length === 0) {
      e.preventDefault();
      helpModal?.focus();
      return;
    }
    const first = els[0];
    const last = els[els.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  }

  onMount(() => {
    window.addEventListener('keydown', onKeydown);
    // The Contents sidebar (mobile) opens this same modal via a custom event,
    // since its own "?" trigger is hidden on mobile.
    window.addEventListener('open-help', openHelp);
    // Help in Contents may have been pressed before this island mounted
    // (ReaderShell.astro sets the flag); open now rather than lose it.
    if ((window as unknown as { __arHelpPending?: boolean }).__arHelpPending) openHelp();
  });
  onDestroy(() => {
    if (typeof window !== 'undefined') {
      window.removeEventListener('keydown', onKeydown);
      window.removeEventListener('open-help', openHelp);
    }
  });
</script>

<button
  type="button"
  class="help-trigger"
  on:click={openHelp}
  aria-haspopup="dialog"
  aria-label="How to use this reader"
  title="How to use this reader"
>?</button>

{#if showHelp}
  <!-- svelte-ignore a11y-click-events-have-key-events a11y-no-static-element-interactions -->
  <div class="help-backdrop" on:click={closeHelp}>
    <div
      class="help-modal"
      bind:this={helpModal}
      role="dialog"
      aria-modal="true"
      aria-label="How to use this reader"
      tabindex="-1"
      on:click|stopPropagation
      on:keydown={onKeydown}
    >
      <div class="help-head">
        <h2>Getting the most out of the reader</h2>
        <button type="button" class="help-close" on:click={closeHelp} aria-label="Close">×</button>
      </div>

      <p class="help-intro">
        The Greek beside an English translation, with grammar and dictionary
        entries for the words. Some things that are easy to miss:
      </p>

      <ul class="help-feature">
        <li>
          <span class="feat-name">Look up a word</span>
          <span class="feat-desc">Click a Greek word for its dictionary form and grammar. The <strong>LSJ</strong> and <strong>Cunliffe</strong> buttons open the dictionary entries; Cunliffe does not have every word.</span>
        </li>
        <li>
          <span class="feat-name">Views &amp; translations</span>
          <span class="feat-desc">Choose <strong>Greek</strong>, <strong>Both</strong> or <strong>English</strong> in the bar, and pick Murray, Butler, Pope or the Kosmos revision of Butler from the menu beside them. <strong>Compare</strong> shows two at once. On a phone the view, the translation and <strong>Compare two translations</strong> are in <strong>Settings</strong>.</span>
        </li>
        <li>
          <span class="feat-name">Greek text</span>
          <span class="feat-desc">Where there is a choice of Greek text, the same menu picks it. On a phone, switch to the <strong>Greek</strong> view and use the menu above the lines.</span>
        </li>
        <li>
          <span class="feat-name">Reader mode</span>
          <span class="feat-desc">One translation in a single column, a scene at a time where the translation allows. Press <strong>r</strong> to switch, and the left and right arrow keys to change scenes.</span>
        </li>
        <li>
          <span class="feat-name">Scenes &amp; Atlas</span>
          <span class="feat-desc"><strong>Scenes</strong> lists the book’s scenes and takes you to one. In Scholar view, <strong>Atlas</strong> shows the place of the scene you are on, with a map where there is one.</span>
        </li>
        <li>
          <span class="feat-name">Go to</span>
          <span class="feat-desc">Press <strong>⌘K</strong> (or <strong>Ctrl-K</strong>) and type a line such as <span class="feat-grk">Il. 1.1</span> or <span class="feat-grk">Od. 9.366</span>, a book, a person, a place or a Greek word.</span>
        </li>
        <li>
          <span class="feat-name">Contents &amp; search</span>
          <span class="feat-desc"><strong>Contents</strong> lists every book and links to <strong>Search</strong>, the <strong>Lexicon</strong> and the rest of the site.</span>
        </li>
        <li>
          <span class="feat-name">Cite &amp; share a line</span>
          <span class="feat-desc">Copy some Greek and its line reference comes with it (to turn this off, choose <strong>Plain</strong> for <strong>Copying</strong> under <strong>Aa</strong>, or <strong>Settings</strong> on a phone). With the Greek showing in Scholar view, the address bar follows the line you are at, so you can copy it to link there.</span>
        </li>
        <li>
          <span class="feat-name">Notes</span>
          <span class="feat-desc">A small number in a translation opens a note.</span>
        </li>
        <li>
          <span class="feat-name">Aa (Settings on a phone)</span>
          <span class="feat-desc">Size, Spacing, Width (not on a phone), Meter, Speech rails, Recitation where there is a recording, Copying, and printing.</span>
        </li>
        <li>
          <span class="feat-name">Night mode</span>
          <span class="feat-desc">The <strong>☾</strong> button switches to a dark theme.</span>
        </li>
      </ul>
    </div>
  </div>
{/if}

<style>
  /* Trigger button — mirrors .theme-toggle so it sits naturally beside it. */
  .help-trigger {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 2rem;
    height: 2rem;
    flex-shrink: 0;
    font-family: var(--font-ui);
    font-size: 1.05rem;
    font-weight: 600;
    line-height: 1;
    cursor: pointer;
    border: 1px solid transparent;
    border-radius: var(--radius-1);
    background: none;
    color: var(--text-mid);
  }
  .help-trigger:hover {
    color: var(--accent);
  }
  /* The compact header (title + Contents/Menu) is already tight; the "?" is
     desktop-only. Compact-width discovery is carried by the first-visit tip
     below. Raised from 680px to 1099px (Codex adversarial review, 2026-07-24),
     then 899px, then 959px, then 1023px, all on 2026-07-25 (see global.css's
     .nav-scenes-label note for the full crossover measurement — the binding
     constraint turned out to be .header-search's own "Go to" label
     text-wrapping below ~1023px, not the control row) — the header's
     icon-only squeeze now runs through 1023px, full labels/Help at 1024px,
     to match the rest of the header's compact-arrangement breakpoint (see
     global.css's ReaderShell-adjacent split) — left at 680px, this button
     was the one desktop-only leftover in an otherwise-compact header,
     silently eating ~32px and forcing extra work-title truncation. */
  @media (max-width: 1023px) {
    .help-trigger { display: none; }
  }

  /* Modal — adapted from the "How to type Greek" modal in Search.svelte so the
     two help surfaces look identical (those styles are component-scoped there). */
  .help-backdrop {
    position: fixed;
    inset: 0;
    background: rgba(0, 0, 0, 0.4);
    display: flex;
    align-items: flex-start;
    justify-content: center;
    padding: 2rem 1rem;
    overflow-y: auto;
    z-index: 50;
    animation: backdrop-in 0.18s ease-out;
  }
  .help-modal {
    background: var(--popup-bg);
    border: 1px solid var(--border);
    border-radius: var(--radius-1);
    max-width: 540px;
    width: 100%;
    padding: 1.25rem 1.5rem 1.75rem;
    box-shadow: var(--popup-shadow);
    font-family: var(--font-ui);
    color: var(--text);
    /* Soft rise + fade as it opens (one-shot ⇒ keyframe). */
    animation: modal-in 0.2s cubic-bezier(0.2, 0, 0, 1);
  }
  @keyframes backdrop-in {
    from { opacity: 0; }
    to   { opacity: 1; }
  }
  @keyframes modal-in {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
  }
  @media (prefers-reduced-motion: reduce) {
    .help-backdrop, .help-modal { animation: none; }
  }
  .help-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 0.5rem;
  }
  .help-head h2 {
    font-size: 1.1rem;
    margin: 0;
    color: var(--text);
  }
  .help-close {
    background: none;
    border: none;
    font-size: 1.6rem;
    line-height: 1;
    color: var(--text-light);
    cursor: pointer;
    padding: 0 0.25rem;
  }
  .help-close:hover { color: var(--text); }
  .help-intro {
    font-size: 0.85rem;
    color: var(--text-mid);
    line-height: 1.5;
    margin: 0 0 0.9rem;
    text-wrap: pretty;
  }

  .help-feature {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 0.85rem;
  }
  .help-feature li {
    display: flex;
    flex-direction: column;
    gap: 0.15rem;
  }
  .feat-name {
    font-size: 0.9rem;
    font-weight: 700;
    color: var(--accent);
  }
  .feat-desc {
    font-size: 0.85rem;
    color: var(--text-mid);
    line-height: 1.5;
    text-wrap: pretty;
  }
  .feat-desc strong { color: var(--text); font-weight: 600; }
  .feat-grk { font-family: var(--font-english); color: var(--text); }
</style>
