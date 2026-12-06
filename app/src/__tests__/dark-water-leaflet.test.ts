// Dark theme: lagoon reads as blue water; Leaflet's attribution box takes the dark surface.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const css = readFileSync(path.resolve(process.cwd(), '../shared/styles/global.css'), 'utf-8');
const dark = css.slice(css.indexOf(':root[data-theme="dark"] {'), css.indexOf(':root[data-theme="light"] {'));
const token = (name: string) => new RegExp(`${name}:\\s*(#[0-9a-fA-F]{6})`).exec(dark)![1];
const rgb = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const lum = (h: string) => {
  const [r, g, b] = rgb(h).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a: string, b: string) => {
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

describe('dark theme lagoon is blue water', () => {
  const lagoon = token('--plate-lagoon');
  it('hue 195-225, saturation >= 40%', () => {
    const [r, g, b] = rgb(lagoon).map((v) => v / 255);
    const mx = Math.max(r, g, b);
    const d = mx - Math.min(r, g, b);
    const h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
    const hue = (h * 60 + 360) % 360;
    expect(hue).toBeGreaterThanOrEqual(195);
    expect(hue).toBeLessThanOrEqual(225);
    expect(d / mx).toBeGreaterThanOrEqual(0.4);
  });
  it('is vivid blue, not slate: blue channel >= 90 and saturation >= 80%', () => {
    const [r, g, b] = rgb(lagoon);
    expect(b).toBeGreaterThanOrEqual(90);
    expect((Math.max(r, g, b) - Math.min(r, g, b)) / Math.max(r, g, b)).toBeGreaterThanOrEqual(0.8);
  });
  it('is lighter than the sea', () => {
    expect(lum(lagoon)).toBeGreaterThan(lum(token('--scene-map-sea')));
  });
  it('labels over it clear 4.5:1', () => {
    expect(ratio(token('--text'), lagoon)).toBeGreaterThanOrEqual(4.5);
    expect(ratio(token('--text-mid'), lagoon)).toBeGreaterThanOrEqual(4.5);
  });
});

describe('dark theme Leaflet controls', () => {
  const svelte = readFileSync(path.resolve(process.cwd(), 'src/components/maps/LandmarkMap.svelte'), 'utf-8');
  const rule = (sel: string) => new RegExp(`:global\\(:root\\[data-theme="dark"\\] ${sel}\\)\\s*\\{([^}]*)\\}`).exec(svelte)?.[1] ?? '';
  const surface = token('--col-bg');
  it('attribution box has a dark surface, light text, link colour', () => {
    const r = rule('\\.leaflet-container \\.leaflet-control-attribution');
    expect(r).toContain('background: var(--col-bg)');
    expect(r).toContain('color: var(--text-mid)');
    expect(rule('\\.leaflet-container \\.leaflet-control-attribution a')).toContain('color: var(--accent)');
    expect(ratio(token('--text-mid'), surface)).toBeGreaterThanOrEqual(4.5);
    expect(ratio(token('--accent'), surface)).toBeGreaterThanOrEqual(4.5);
  });
  it('zoom buttons have a dark surface and light text', () => {
    const r = rule('\\.leaflet-container \\.leaflet-bar a');
    expect(r).toContain('background-color: var(--col-bg)');
    expect(ratio(token('--text'), surface)).toBeGreaterThanOrEqual(4.5);
  });
  it('dark zoom buttons show hover, keyboard focus, and disabled states', () => {
    const button = '\\.leaflet-container \\.leaflet-bar a';
    expect({
      hover: rule(`${button}:hover`),
      focus: rule(`${button}:focus-visible`),
      disabled: rule(`${button}\\.leaflet-disabled`),
    }).toEqual({
      hover: expect.stringContaining('color: var(--accent)'),
      focus: expect.stringContaining('outline: 2px solid var(--accent)'),
      disabled: expect.stringContaining('color: color-mix(in srgb, var(--text) 45%, var(--col-bg))'),
    });
    expect(ratio(token('--accent'), surface)).toBeGreaterThanOrEqual(4.5);
  });
});
