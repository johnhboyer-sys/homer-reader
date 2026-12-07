// The Characters page on a phone: the roster leads, the network sits behind a
// closed-by-default disclosure, and an opened graph keeps a readable size
// inside a frame that scrolls sideways. Checked from source.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const page = readFileSync(path.resolve(process.cwd(), 'src/pages/characters/index.astro'), 'utf8');
const net = readFileSync(path.resolve(process.cwd(), 'src/components/CharacterNetwork.astro'), 'utf8');

describe('characters page on a phone', () => {
  it('wraps the network in a details disclosure labelled "Show the network"', () => {
    expect(page).toMatch(/<details class="chars-net"[^>]*>/);
    expect(page).toMatch(/<summary class="chars-net-toggle">[\s\S]*Show the network/);
    expect(page.indexOf('<details class="chars-net"')).toBeLessThan(page.indexOf('<section class="chars-network"'));
    expect(page.indexOf('</section>')).toBeLessThan(page.indexOf('</details>'));
  });

  it('closes the disclosure at the 680px phone breakpoint and leaves it open without script', () => {
    expect(page).toMatch(/matchMedia\('\(max-width: 680px\)'\)/);
    expect(page).toMatch(/d\.open = phone\.matches \? \(chosen && wanted\) : true;/);
    expect(page).toMatch(/<details class="chars-net" open>/);
  });

  it('shows only a one-line toggle above the roster on a phone, so the roster leads the page', () => {
    const phone = page.slice(page.indexOf('@media (max-width: 680px)'));
    expect(phone).toMatch(/\.chars-net-toggle \{ display: block;/);
    expect(page).toMatch(/\.chars-net-toggle \{ display: none; \}/);
    expect(page.indexOf('</details>')).toBeLessThan(page.indexOf('id="roster"'));
  });

  it('keeps the opened graph at full size in a sideways-scrolling frame', () => {
    expect(page).toMatch(/\.chars-figure \{ overflow-x: auto;/);
    expect(page).toMatch(/\.chars-figure :global\(\.cn-svg\) \{ width: 1000px; max-width: none; \}/);
    expect(page).toMatch(/setAttribute\('tabindex', '0'\)/);
  });

  it('keeps the full-size frame for every one-column width, not only phones', () => {
    const rule = page.indexOf(".chars-figure :global(.cn-svg) { width: 1000px");
    expect(page.lastIndexOf('@media', rule)).toBe(page.lastIndexOf('@media screen and (max-width: 1000px)', rule));
  });

  it('gives the frame its keyboard stop in the markup, so it works without script', () => {
    expect(page).toMatch(/<div class="chars-figure" id="chars-figure" tabindex="0" role="region" aria-label="[^"]+">/);
  });

  it('stops forcing the disclosure once the reader toggles it', () => {
    expect(page).toMatch(/summary'\)\.addEventListener\('click', function \(\) \{ chosen = true; wanted = !d\.open; \}\)/);
  });

  it('always shows the network above 680px, whatever the reader chose at phone width', () => {
    expect(page).toMatch(/phone\.matches \? \(chosen && wanted\) : true/);
  });

  it('fits the drawing to the page in print, with the disclosure open', () => {
    const print = page.slice(page.indexOf('@media print'));
    expect(print).toMatch(/\.cn-svg\) \{ width: 100%; max-width: 100%; height: auto; \}/);
    expect(print).toMatch(/\.chars-figure \{ overflow: visible; \}/);
    expect(page).toMatch(/addEventListener\('beforeprint', function \(\) \{ d\.open = true; \}\)/);
    expect(page).not.toMatch(/@media \(max-width: 1000px\) \{\s*\.chars-figure \{ overflow-x/);
  });

  it('opens the flyout left of the pointer when it would pass the frame edge', () => {
    expect(net).toMatch(/closest\('\.chars-figure'\)/);
    expect(net).toMatch(/clientX - 12 - flyout\.offsetWidth/);
  });

  it('no longer swaps in a shrunk portrait sheet', () => {
    expect(page).not.toMatch(/variant: 'tall'/);
    expect(net).not.toMatch(/\.cn-wide \{ display: none; \}/);
  });
});

// Sol, confirmation of 69c9aae0d: Safari 13.1 has no MediaQueryList.addEventListener.
import { describe as d2, it as i2, expect as e2 } from 'vitest';
import { readFileSync as rf2 } from 'node:fs';
import path2 from 'node:path';
d2('characters: media-query listeners on old Safari', () => {
  const src = rf2(path2.resolve(process.cwd(), 'src/pages/characters/index.astro'), 'utf8');
  i2('falls back to addListener where addEventListener is missing', () => {
    e2(src).toMatch(/m\.addEventListener \? m\.addEventListener\('change', f\) : m\.addListener\(f\)/);
    e2(src).not.toMatch(/phone\.addEventListener\('change'/);
    e2(src).not.toMatch(/scrolls\.addEventListener\('change'/);
  });
});
