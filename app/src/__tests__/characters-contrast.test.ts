// Codex review, 2026-12-05: the character graph's dialogue edges were
// --text-mid at 0.2 opacity, about 1.4:1 on the page in both themes. Graphics
// need 3:1 (WCAG 1.4.11). They stay dotted, so they are still told apart from
// the solid kinship rules by shape.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const src = (rel: string) => readFileSync(path.resolve(process.cwd(), rel), 'utf-8');
const css = src('../shared/styles/global.css');
const net = src('src/components/CharacterNetwork.astro');
const page = src('src/pages/characters/index.astro');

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

const rule = net.match(/\.cn-edge-speech \{([^}]*)\}/)![1];
const stroke = rule.match(/stroke:\s*var\((--[\w-]+)\)/)![1];
const opacity = Number(rule.match(/opacity:\s*([\d.]+)/)?.[1] ?? 1);

describe('character graph dialogue edges', () => {
  for (const theme of ['light', 'dark'] as const) {
    it(`${theme}: at least 3:1 against the page at rest`, () => {
      const bg = rgb(token('--page-bg', theme));
      expect(ratio(mix(rgb(token(stroke, theme)), bg, opacity), bg)).toBeGreaterThanOrEqual(3);
    });
  }

  it('no highlight or filter state fades a shown dialogue edge below its resting colour', () => {
    expect(net).not.toMatch(/\.cn-edge-speech\.is-(active|match)\s*\{[^}]*opacity/);
  });

  it('stay dotted, unlike the solid kinship rule', () => {
    expect(net).toMatch(/class="cn-edge cn-edge-speech"[\s\S]*?stroke-dasharray:0 /);
    expect(net.match(/\.cn-edge-kin \{([^}]*)\}/)![1]).not.toMatch(/dasharray/);
  });

  it('the legend swatch uses the same colour, dotted', () => {
    expect(page).toMatch(new RegExp(`\\.chars-legend-swatch\\.speech \\{[^}]*dotted var\\(${stroke}\\)`));
  });
});

// Codex review, 2026-12-06: hovering a node or focusing a roster name dimmed
// the other labels to 0.25 opacity (1.69:1 light / 2.04:1 dark), the roster
// filter to 0.2. Text needs 4.5:1; the active group is marked by weight and by
// the node and edge dimming instead.
describe('character graph labels when dimmed', () => {
  const dimmed = [
    ['hover or focus', /\.cn-svg\.is-highlighting \.cn-label:not\(\.is-active\) \{([^}]*)\}/],
    ['roster filter', /\.cn-svg\.is-filtered:not\(\.is-highlighting\) \.cn-label:not\(\.is-match\) \{([^}]*)\}/],
  ] as const;
  for (const [name, re] of dimmed) {
    for (const theme of ['light', 'dark'] as const) {
      it(`${name}, ${theme}: at least 4.5:1 against the page`, () => {
        const body = net.match(re)![1];
        expect(body).not.toMatch(/opacity/);
        const fill = body.match(/fill:\s*var\((--[\w-]+)\)/)?.[1] ?? '--text';
        const bg = rgb(token('--page-bg', theme));
        expect(ratio(rgb(token(fill, theme)), bg)).toBeGreaterThanOrEqual(4.5);
      });
    }
  }

  it('the active label is told apart by weight, not by its neighbours fading', () => {
    expect(net).toMatch(/\.cn-svg\.is-highlighting \.cn-label\.is-active \{[^}]*font-weight:\s*700/);
  });
});
