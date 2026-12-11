// Codex review, 2026-12-05: two of ReaderShell's inline scripts, run against
// a stand-in DOM.
//   - The footer credited Allen as the Greek text even with Murray's readings
//     on screen. It now names the SSR edition and follows edition-state.
//   - The phone dock's posture button waited for the reader island's
//     reading-state event to relabel, so a tap before hydration left it
//     naming the wrong view. It now relabels when a tap switches the view
//     (toggle-reading), not on a tap the header control has not wired.
import { describe, it, expect, beforeEach } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const shell = readFileSync(path.resolve(process.cwd(), 'src/components/ReaderShell.astro'), 'utf8');
const inlineScript = (marker: string) => {
  const found = Array.from(shell.matchAll(/<script is:inline>([\s\S]*?)<\/script>/g), (m) => m[1]).filter((s) => s.includes(marker));
  expect(found, marker).toHaveLength(1);
  return found[0];
};
const run = (code: string) => new Function(code)();

beforeEach(() => {
  document.body.innerHTML = '';
  document.documentElement.removeAttribute('data-rposture');
});

describe('footer Greek credit', () => {
  it('the static credit is the SSR edition, not always the work\'s main Greek source', () => {
    expect(shell).toMatch(/Greek text: <span id="footer-greek"[^>]*>\{footerGreek\}<\/span>/);
    expect(shell).toMatch(/const footerGreek = \(ssrEdition && greekCredits\[ssrEdition\]\) \|\| `\$\{work\.greekSource\.short\}\$\{work\.greekSource\.licence \? ` \(\$\{work\.greekSource\.licence\}\)` : ''\}`;/);
  });

  it('each credit carries its own licence: an edition with a credit of its own (von der Mühll) is not under the work\'s', () => {
    expect(shell).toMatch(/\[e\.id, e\.credit \?\? `\$\{i === 0 \? e\.short : `\$\{e\.short\}, on \$\{all\[0\]\.short\}`\}\$\{work\.greekSource\.licence \? ` \(\$\{work\.greekSource\.licence\}\)` : ''\}`\]/);
    // The licence is inside the swapped span, so it changes with the edition.
    expect(shell).not.toMatch(/\{footerGreek\}<\/span> \(\{work\.greekSource\.licence\}\)/);
  });

  it('follows edition-state, and ignores an edition it has no credit for', () => {
    document.body.innerHTML = `<span id="footer-greek" data-credits='{"allen":"Allen 1931","murray-loeb":"Murray 1924–25, on Allen 1931"}'>Murray 1924–25, on Allen 1931</span>`;
    run(inlineScript("getElementById('footer-greek')"));
    const el = document.getElementById('footer-greek')!;
    window.dispatchEvent(new CustomEvent('edition-state', { detail: { id: 'allen' } }));
    expect(el.textContent).toBe('Allen 1931');
    window.dispatchEvent(new CustomEvent('edition-state', { detail: { id: 'nope' } }));
    expect(el.textContent).toBe('Allen 1931');
    window.dispatchEvent(new CustomEvent('edition-state', { detail: { id: 'murray-loeb' } }));
    expect(el.textContent).toBe('Murray 1924–25, on Allen 1931');
  });
});

describe('phone dock posture button', () => {
  const mount = () => {
    document.body.innerHTML = `
      <header class="page-header"><button id="nav-posture-action" type="button">Reader ⇄</button></header>
      <nav class="reader-dock"><button type="button" class="dock-btn" data-dock="posture" aria-label="Switch to Reader view"><span>Reader</span></button></nav>`;
    run(inlineScript('.reader-dock'));
    return document.querySelector('[data-dock="posture"]') as HTMLButtonElement;
  };

  // The header control's own module script, reduced to what the dock relies
  // on: a click that will switch the view dispatches toggle-reading.
  const wire = () => {
    let clicks = 0;
    document.getElementById('nav-posture-action')!.addEventListener('click', () => {
      clicks++;
      window.dispatchEvent(new CustomEvent('toggle-reading'));
    });
    return () => clicks;
  };

  it('relabels when its tap switches the view, before any reading-state event', () => {
    const btn = mount();
    const clicks = wire();
    btn.click();
    expect(clicks()).toBe(1);
    expect(btn.textContent).toBe('Scholar');
    expect(btn.getAttribute('aria-label')).toBe('Switch to Scholar view');
    btn.click();
    expect(btn.textContent).toBe('Reader');
  });

  // Codex review of 2a32f5a73: on a slow connection the header control's
  // module script may not have run, so the tap switches nothing; the label
  // must not say it did.
  it('keeps its label when the header control is not wired yet', () => {
    const btn = mount();
    btn.click();
    expect(btn.textContent).toBe('Reader');
    expect(btn.getAttribute('aria-label')).toBe('Switch to Reader view');
  });

  it('still follows reading-state, and a click after it flips from there', () => {
    const btn = mount();
    wire();
    window.dispatchEvent(new CustomEvent('reading-state', { detail: { reading: true } }));
    expect(btn.textContent).toBe('Scholar');
    btn.click();
    expect(btn.textContent).toBe('Reader');
  });
});

// Codex review of 2a32f5a73: a #book.line citation over a saved English-only
// view opens bilingual, as Reader.svelte now does, so the pre-paint layout
// matches the hydrated one.
describe('pre-paint view for a #book.line citation', () => {
  const paint = (url: string, saved: string) => {
    localStorage.setItem('reader-view', saved);
    window.history.replaceState(null, '', url);
    document.documentElement.removeAttribute('data-rview');
    run(inlineScript("setAttribute('data-rview', v)"));
    return document.documentElement.getAttribute('data-rview');
  };
  it('shows both columns for a line of this book over a saved English-only view', () => {
    expect(paint('/odyssey/book/9#9.458', 'english')).toBeNull();
  });
  it('keeps the saved view for a line 0, another book, a bare book, or Greek-only', () => {
    expect(paint('/odyssey/book/9#9.0', 'english')).toBe('english');
    expect(paint('/odyssey/book/9#3.10', 'english')).toBe('english');
    expect(paint('/odyssey/book/9#9', 'english')).toBe('english');
    expect(paint('/odyssey/book/9#9.458', 'greek')).toBe('greek');
  });
});

// Codex check of 3f4e2186d: with Reading Mode saved, a #book.line link left
// scene 1's words showing until hydration picked the cited scene. The card
// now hides its words for a hash, as it does for ?loc= and ?scene=.
// John, 2026-12-05: a line now opens in Scholar view unless ?mode=reading
// says otherwise, so the card's cases carry ?mode=reading.
describe('pre-paint Reading Mode card for a #book.line citation', () => {
  const paint = (url: string) => {
    localStorage.setItem('reader-posture', 'reading');
    const [path, hash = ''] = url.split('#');
    window.history.replaceState(null, '', `${path}${path.includes('?') ? '&' : '?'}mode=reading${hash ? '#' + hash : ''}`);
    document.documentElement.removeAttribute('data-rscene');
    run(inlineScript("setAttribute('data-rscene', '')"));
    return document.documentElement.hasAttribute('data-rscene');
  };
  it('hides scene 1\'s words for a line of this book', () => {
    expect(paint('/odyssey/book/9#9.458')).toBe(true);
    expect(paint('/odyssey/book/9#9:458')).toBe(true);
  });
  it('leaves them for a line 0, another book, a bare book, or no hash', () => {
    expect(paint('/odyssey/book/9#9.0')).toBe(false);
    expect(paint('/odyssey/book/9#3.10')).toBe(false);
    expect(paint('/odyssey/book/9#9')).toBe(false);
    expect(paint('/odyssey/book/9')).toBe(false);
  });
  // Grok review of bf7811d51: Reader.svelte lets a numeric ?scene= decide
  // alone, so ?scene=1 with a line hash or ?loc= stays on scene 1.
  it('follows a numeric ?scene= over a line, and ignores a non-numeric one', () => {
    expect(paint('/odyssey/book/9?scene=1#9.458')).toBe(false);
    expect(paint('/odyssey/book/9?scene=1&loc=9.458')).toBe(false);
    expect(paint('/odyssey/book/9?scene=3')).toBe(true);
    expect(paint('/odyssey/book/9?scene=x#9.458')).toBe(true);
    expect(paint('/odyssey/book/9?scene=x')).toBe(false);
  });
  // Grok recheck of 0a3c6e356: a ?loc= naming only the book opens scene 1.
  it('hides for a ?loc= line, not for a ?loc= book', () => {
    expect(paint('/odyssey/book/9?loc=9.458')).toBe(true);
    expect(paint('/odyssey/book/9?loc=9')).toBe(false);
    // Sol review: a ?loc= book hides the hash from the reader, so scene 1 opens.
    expect(paint('/odyssey/book/9?loc=9#9.458')).toBe(false);
  });
});

it('hides the book opening on first paint for a later Reading Mode scene', () => {
  const style = document.createElement('style');
  style.textContent = readFileSync(path.resolve(process.cwd(), '../shared/styles/global.css'), 'utf8');
  document.head.appendChild(style);
  document.body.innerHTML = `
    <main class="reader-page"><div class="reader-body view-both">
      <div class="seg-row aligned-groups"><div class="align-group">
        <div class="english-col"><p class="ross-prose">Tell me, Muse, of the man of many devices.</p></div>
      </div></div>
    </div></main>`;
  const opening = document.querySelector('.ross-prose')!;
  try {
    window.history.replaceState(null, '', '/odyssey/book/9?mode=reading&scene=3');
    run(inlineScript("setAttribute('data-rscene', '')"));
    expect(opening).toHaveTextContent('Tell me, Muse, of the man of many devices.');
    expect(opening).not.toBeVisible();
    expect(getComputedStyle(opening.closest('.seg-row')!).animation).toBe('show-pending-prose 0s 3s forwards');
  } finally {
    style.remove();
    document.documentElement.removeAttribute('data-rscene');
  }
});

// John, 2026-12-05: "line link should open in scholar view". Before
// hydration, a line paints Scholar over a saved Reading Mode.
describe('pre-paint posture for a line link', () => {
  const posture = (url: string) => {
    localStorage.setItem('reader-posture', 'reading');
    window.history.replaceState(null, '', url);
    document.documentElement.removeAttribute('data-rposture');
    run(inlineScript("setAttribute('data-rposture', 'reading')"));
    const r = document.documentElement.getAttribute('data-rposture');
    document.documentElement.removeAttribute('data-rposture');
    return r;
  };
  it('paints Scholar for a line of this book', () => {
    expect(posture('/odyssey/book/9#9.458')).toBeNull();
    expect(posture('/odyssey/book/9?loc=9.458')).toBeNull();
    // Sol review: the reader counts a ?loc= line 0 as a line.
    expect(posture('/odyssey/book/9?loc=9.0')).toBeNull();
  });
  // Sol review: the reader ignores the hash whenever ?loc= is given.
  it('ignores a line hash when ?loc= is given', () => {
    expect(posture('/odyssey/book/9?loc=9#9.458')).toBe('reading');
  });
  it('keeps Reading Mode for ?mode=reading, a bare book, a line 0, or another book', () => {
    expect(posture('/odyssey/book/9?mode=reading#9.458')).toBe('reading');
    expect(posture('/odyssey/book/9?mode=reading&loc=9.458')).toBe('reading');
    expect(posture('/odyssey/book/9')).toBe('reading');
    expect(posture('/odyssey/book/9?loc=9')).toBe('reading');
    expect(posture('/odyssey/book/9#9.0')).toBe('reading');
    expect(posture('/odyssey/book/9#3.10')).toBe('reading');
  });
});
