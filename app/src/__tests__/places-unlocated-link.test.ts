// Codex review, 2026-12-06: Schoenus has no coordinates, yet "On the map" on
// its gazetteer entry opened the Ships map, which cannot focus a pin, and the
// entry sat unmarked inside a closed "Not locatable" list. A place with no
// coordinates now links to its line in that list, and the Maps page opens the
// list and marks the line when it arrives that way.
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { render } from '@testing-library/svelte';
import MapsPage from '../components/MapsPage.svelte';

vi.mock('@shared/lib/data', () => ({ fetchPlate: async () => null }));

const readJson = (rel: string) => JSON.parse(readFileSync(path.resolve(process.cwd(), rel), 'utf-8'));
const page = readFileSync(path.resolve(process.cwd(), 'src/pages/places/index.astro'), 'utf-8');

describe('"On the map" for a place with no coordinates', () => {
  afterEach(() => { document.body.innerHTML = ''; window.history.replaceState(null, '', '/'); });

  const mount = () => {
    const cat = readJson('../apparatus/catalogue.json');
    return render(MapsPage, { props: { base: '', places: readJson('../apparatus/places.json').places, achaean: cat.achaean, trojan: cat.trojan, characters: [] } });
  };

  it('the gazetteer links an unlocated place to its line in the Not locatable list; located places keep the focus link (source)', () => {
    expect(page).toMatch(/place\.coords/);
    expect(page).toContain('#mp-unlocated-');
    expect(page).toMatch(/&focus=\$\{encodeURIComponent\(place\.id\)\}/);
  });

  it('opens the Ships "Not locatable" list and marks the focused place', () => {
    window.history.replaceState(null, '', '/maps/?map=ships&focus=schoenus');
    const { container } = mount();
    const details = container.querySelector('details.mp-unlocated') as HTMLDetailsElement;
    expect(details.open).toBe(true);
    const li = container.querySelector('#mp-unlocated-schoenus')!;
    expect(li).not.toBeNull();
    expect(li.classList.contains('mp-focus')).toBe(true);
  });

  it('leaves the list closed when no place in it is asked for', () => {
    window.history.replaceState(null, '', '/maps/?map=ships');
    const { container } = mount();
    expect((container.querySelector('details.mp-unlocated') as HTMLDetailsElement).open).toBe(false);
  });
});
