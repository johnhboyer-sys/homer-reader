// Maps page layout: the map comes first, the tab row is one scrolling line,
// the sub-choice is a small switch, the contingent list is not a short scroll box.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { render } from '@testing-library/svelte';
import MapsPage from '../components/MapsPage.svelte';

vi.mock('@shared/lib/data', () => ({ fetchPlate: async () => null }));

const readJson = (rel: string) => JSON.parse(readFileSync(path.resolve(process.cwd(), rel), 'utf-8'));
const svelte = readFileSync(path.resolve(process.cwd(), 'src/components/MapsPage.svelte'), 'utf-8');

describe('MapsPage layout', () => {
  afterEach(() => { document.body.innerHTML = ''; });

  it('puts the tabs, draft badge and key before the map, and the note after it', () => {
    const cat = readJson('../apparatus/catalogue.json');
    const { container } = render(MapsPage, {
      props: {
        base: '', places: readJson('../apparatus/places.json').places,
        achaean: cat.achaean, trojan: cat.trojan, characters: [],
        placesDraft: true, catalogueDraft: true,
      },
    });
    const root = container.querySelector('.mp-root')!;
    const order = (sel: string) => {
      const el = root.querySelector(sel);
      expect(el, sel).not.toBeNull();
      return Array.from(root.querySelectorAll('*')).indexOf(el!);
    };
    const panel = order('.mp-panel');
    expect(order('.mp-tabs')).toBeLessThan(panel);
    expect(order('.mp-legend')).toBeLessThan(panel);
    expect(order('.mp-about')).toBeGreaterThan(panel);
    const about = root.querySelector('.mp-about')!;
    expect(about.querySelector('details.mp-source-details summary')!.textContent).toBe('About these maps');
    expect(about.querySelector('.mp-source-note')!.textContent).toContain('Strabo');
    expect(about.querySelector('.draft-badge')).toBeNull();
    const badge = root.querySelector('.mp-tabhead > .draft-badge')!;
    expect(badge).not.toBeNull();
    expect(order('.mp-tabhead > .draft-badge')).toBeLessThan(panel);
    expect(badge.nextElementSibling!.getAttribute('role')).toBe('tablist');
    expect(root.querySelectorAll('[role=tablist][aria-label="Maps"] [role=tab]').length).toBe(6);
  });

  it('keeps the six tabs on one scrolling row at every width', () => {
    expect(svelte).not.toMatch(/\.mp-tabs\s*\{[^}]*flex-wrap:\s*wrap/);
    expect(svelte).toMatch(/\.mp-tabs, \.mp-subtabs \{[^}]*flex-wrap: nowrap; overflow-x: auto/);
    expect(svelte).toContain('initScrollHints([tabsEl])');
  });

  it('styles Achaeans / Trojans as a compact switch, not a tab row', () => {
    expect(svelte).toMatch(/\.mp-subtabs \{[^}]*display: inline-flex[^}]*border: 1px solid var\(--edge-ui\)/);
  });

  it('lets the contingent list fill the map height on desktop and show every row on a phone', () => {
    expect(svelte).toMatch(/min-width: 861px\)[\s\S]*?:global\(\.cp-panel \.cp-list\) \{ flex: 1 1 0;[^}]*max-height: none/);
    expect(svelte).toMatch(/max-width: 860px\)[\s\S]*?:global\(\.cp-panel \.cp-list\) \{ max-height: none; overflow-y: visible/);
  });

  it('scrolls the selected tab into view inside the tab row, not the page', () => {
    expect(svelte).toContain('row.scrollLeft =');
    // Position comes from the row's own box, not offsetLeft (a different offset parent).
    expect(svelte).toContain('row.getBoundingClientRect()');
    expect(svelte).toContain('tab.getBoundingClientRect()');
    expect(svelte).not.toMatch(/tab\.offsetLeft/);
    expect(svelte).toMatch(/\$: if \(tabsEl && activeTab\) void tick\(\)\.then\(revealActiveTab\)/);
  });

  it('brings contingent details into view after a list pick on a phone', () => {
    expect(svelte).toContain("matchMedia('(max-width: 860px)')");
    expect(svelte).toContain("block: 'nearest'");
    // Focus follows the scroll, so a keyboard pick does not leave focus on an off-screen row.
    expect(svelte).toContain("d.setAttribute('tabindex', '-1')");
    expect(svelte).toContain('focus({ preventScroll: true })');
    expect(svelte).toContain('prefers-reduced-motion: reduce');
    expect(svelte).toMatch(/onSelect=\{pickAchaean\}/);
    expect(svelte).toMatch(/onSelect=\{pickTrojan\}/);
  });
});
