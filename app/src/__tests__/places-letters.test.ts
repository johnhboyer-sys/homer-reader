import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const src = readFileSync(path.resolve(process.cwd(), 'src/pages/places/index.astro'), 'utf-8');
const places = JSON.parse(readFileSync(path.resolve(process.cwd(), '../apparatus/places.json'), 'utf-8'));
const list: { name: string }[] = Array.isArray(places) ? places : places.places;
const strip = (n: string) => n.normalize('NFD').replace(/[̀-ͯ]/g, '');

describe('places A-Z strip', () => {
  it('sorts and groups by NFD-stripped names (source)', () => {
    expect(src).toContain("normalize('NFD')");
    expect(src).toContain('\\u0300-\\u036f');
    expect(src).toMatch(/strip\(a\.name\)\.localeCompare\(strip\(b\.name\)/);
    expect(src).not.toMatch(/name\.charAt\(0\)/);
  });

  it('yields only plain A-Z letters from the data', () => {
    const letters = new Set(list.map((p) => strip(p.name).charAt(0).toUpperCase()));
    for (const l of letters) expect(l).toMatch(/^[A-Z]$/);
    expect(letters.has('Ü')).toBe(false);
  });

  it('keeps an alias anchor for each accented initial the data holds, not in the jump strip', () => {
    const aliases = new Set(list.map((p) => p.name.charAt(0).toUpperCase()).filter((c) => c !== strip(c)));
    expect(aliases.has('Ü')).toBe(true);
    expect(src).toContain('<span id={`letter-${a}`} class="pg-letter-alias" />');
    expect(src).toMatch(/<h2 id=\{`letter-\$\{row\.letter\}`\}>\{aliasesOf\(row\.letter\)/);
    expect(src).toMatch(/letters\.map\(\(letter\) => <a href=\{`#letter-\$\{letter\}`\}/);
  });
});
