// The timeline's day cells darken (or lighten) toward their poem's colour on
// hover and keyboard focus. The small "day" label must still read at AA
// (4.5:1) on that tinted ground, in both themes and for both poems.
// Codex review, 2026-11-30: with the wine-dark tokens restored, --text-mid on
// the hovered Odyssey cell in dark mode measured 4.39:1.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const src = (rel: string) => readFileSync(path.resolve(process.cwd(), rel), 'utf-8');
const css = src('../shared/styles/global.css');
const page = src('src/pages/timeline/index.astro');

// Each token below is defined once for light (:root) and once for dark.
function token(name: string, theme: 'light' | 'dark'): string {
  const defs = [...css.matchAll(new RegExp(`^\\s*${name}:\\s*(#[0-9A-Fa-f]{6})`, 'gm'))].map((m) => m[1]);
  expect(defs.length, `${name} definitions`).toBe(2);
  return theme === 'light' ? defs[0] : defs[1];
}
const rgb = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const lum = (c: number[]) => {
  const [r, g, b] = c.map((v) => v / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a: number[], b: number[]) => {
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
};
const mix = (a: number[], b: number[], t: number) => a.map((v, i) => v * t + b[i] * (1 - t));

// The colour the label takes while its cell is hovered or focused: an explicit
// hover/focus rule if the page has one, else the label's resting colour.
function hoverLabelToken(): string {
  const hover = page.match(/\.day-cell:hover \.cell-label[^{]*\{[^}]*color:\s*var\((--[\w-]+)\)/);
  if (hover) return hover[1];
  return page.match(/\.day-cell \.cell-label \{[^}]*color:\s*var\((--[\w-]+)\)/)![1];
}

describe('timeline day cell label on hover and focus', () => {
  const mixPct = Number(page.match(/\.day-cell:hover, \.day-cell:focus-visible \{ background: color-mix\(in srgb, var\(--tl\) (\d+)%/)![1]) / 100;
  for (const theme of ['light', 'dark'] as const) {
    for (const poem of ['--iliad', '--odyssey']) {
      it(`${theme}, ${poem.slice(2)}: at least 4.5:1`, () => {
        const ground = mix(rgb(token(poem, theme)), rgb(token('--col-bg', theme)), mixPct);
        const label = rgb(token(hoverLabelToken(), theme));
        expect(ratio(label, ground)).toBeGreaterThanOrEqual(4.5);
      });
    }
  }
});
