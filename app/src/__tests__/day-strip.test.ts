// The home page's calendar sample: the Iliad's days, read from each book's apparatus.
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { dayRange, dayStrip } from '../lib/day-strip';

const home = readFileSync(path.resolve(process.cwd(), 'src/pages/index.astro'), 'utf-8');

describe('dayRange', () => {
  it('reads a single day and a span', () => {
    expect(dayRange('22')).toEqual([22, 22]);
    expect(dayRange('1-21')).toEqual([1, 21]);
  });
  it('rejects what it cannot read', () => {
    for (const bad of [undefined, '', 'x', '5-3', '0', 22, '1-99999', '9'.repeat(400)]) expect(dayRange(bad)).toBeNull();
  });
});

describe('dayStrip', () => {
  it('marks Book 1, the told days, and the untold gap', () => {
    const s = dayStrip(['1-3', '3', ...Array(20).fill('4'), undefined, '7'])!;
    expect(s.total).toBe(7);
    expect(s.cells.map((c) => (c.book1 ? 'B' : c.told ? 't' : '.')).join('')).toBe('BBBt..t');
    expect(s.book1).toEqual([1, 3]);
    expect(s.middle).toEqual([3, 4]);
  });
  it('is null without Book 1 days', () => {
    expect(dayStrip([undefined, '2'])).toBeNull();
  });

  it('on the real Iliad: 51 days, Book 1 days 1-21, Books 2-22 days 21-26', (ctx) => {
    const dir = path.resolve(process.cwd(), 'public/data/iliad');
    if (!existsSync(path.join(dir, 'book-01.json'))) ctx.skip();
    const days = Array.from({ length: 24 }, (_, i) =>
      JSON.parse(readFileSync(path.join(dir, `book-${String(i + 1).padStart(2, '0')}.json`), 'utf-8')).apparatus?.day,
    );
    const s = dayStrip(days)!;
    expect(s.total).toBe(51);
    expect(s.book1).toEqual([1, 21]);
    expect(s.middle).toEqual([21, 26]);
    expect(s.cells.filter((c) => !c.told).length).toBeGreaterThan(0);
  });
});

describe('home page calendar sample', () => {
  it('draws the strip, not a lone day marker', () => {
    expect(home).toContain('dayStrip(');
    expect(home).toContain('class="mini-day-strip"');
    expect(home).not.toContain('mini-day-marker');
  });
});
