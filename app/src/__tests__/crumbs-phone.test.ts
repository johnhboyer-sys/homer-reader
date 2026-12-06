// The "you are here" row on a phone: only a long group scrolls sideways, its
// focus ring stays visible, and the current page is brought into view again
// when the window narrows. Checked from source.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const css = readFileSync(path.resolve(process.cwd(), 'src/styles/edition-pages.css'), 'utf8');
const header = readFileSync(path.resolve(process.cwd(), 'src/components/SiteHeader.astro'), 'utf8');

describe('crumbs row on a phone', () => {
  it('stops wrapping only for a group of five or more pages', () => {
    expect(css).toMatch(/\.pg-crumbs:has\(> ul > li:nth-child\(5\)\) \{ flex-wrap: nowrap; \}/);
    expect(css).not.toMatch(/^\s*\.pg-crumbs \{ flex-wrap: nowrap; \}/m);
  });

  it('keeps a focused link visible inside the scrolling row', () => {
    expect(css).toMatch(/\.pg-crumbs ul:has\(> li:nth-child\(5\)\) a:focus-visible \{ outline-offset: -2px; \}/);
    expect(css).toMatch(/padding: 3px;/);
  });

  it('scrolls the current page into view when its row newly overflows, at any starting width', () => {
    expect(header).toMatch(/new ResizeObserver\(showCurrentCrumb\)\.observe\(ul\)/);
    // Scrolls whenever the current page is cut off, until the reader scrolls
    // the row themselves (Sol: a row already a few px over was missed).
    expect(header).toMatch(/if \(touched \|\| !cur \|\| ul\.contains\(document\.activeElement\)\) return;/);
    expect(header).toMatch(/cr\.left < ur\.left \|\| cr\.right > ur\.right/);
    expect(header).not.toMatch(/overflowed/);
  });

  it('uses no media-query listener, and starts the scroll hints before the crumb code', () => {
    expect(header).not.toMatch(/matchMedia/);
    expect(header.indexOf('initScrollHints(document')).toBeLessThan(header.indexOf('new ResizeObserver'));
  });
});
