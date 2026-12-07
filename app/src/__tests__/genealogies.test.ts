// Genealogies page, desktop trees (design review 2026-12-05): spouse cards are
// drawn beside their partner as on the phone outline, sibling roots are joined,
// and every connector is at least 3:1 against the page in both themes
// (WCAG 1.4.11), solid and dashed kept apart by shape and colour.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';

const src = (rel: string) => readFileSync(path.resolve(process.cwd(), rel), 'utf-8');
const css = src('../shared/styles/global.css');
const page = src('src/pages/genealogies/index.astro');
const node = src('src/components/GenNode.astro');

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

const edge = page.match(/\.gen-edge \{([^}]*)\}/)![1];
const dashed = page.match(/\.gen-edge\.dashed \{([^}]*)\}/)![1];
const tokenOf = (rule: string) => rule.match(/stroke:\s*var\((--[\w-]+)\)/)![1];

describe('genealogies desktop trees', () => {
  it('draw spouse cards with a "+" connector', () => {
    expect(page).toContain('data-spouse-of');
    expect(page).toContain('class="gen-tie"');
    expect(page).toMatch(/\.gen-spouse\.external \{[^}]*dotted/);
    expect(page).toContain('n.spouses.map');
    expect(page).toContain("(side === 'post' && i === 0) && <span class=\"gen-tie\"");
  });
  it('the legend line for linked cards is shown on desktop too', () => {
    expect(page).toMatch(/\.legend-mobile-only \{ display: flex; \}/);
  });
  it('join roots that share parents', () => {
    expect(page).toContain('gen-sib');
  });
  it('draws each person once, and a sibling bracket drops onto siblings only', () => {
    // A sibling who is also a sibling's spouse is one card beside him, not a second root.
    expect(page).toContain('absorbedBy');
    expect(page).toContain('data-person={sibling ? sp.id : `spouse:${sp.id}`}');
    // The bracket has one drop per sibling, from the same list that sets its span.
    expect(page).toContain("g.xs.map((x) => `M ${x} ${g.barY} V ${g.y}`)");
    expect(page).toContain('Math.min(...g.xs)');
    expect(page).toContain('Math.max(...g.xs)');
  });
  it('a "+" joins a person to one partner; further partners sit under a labelled bracket', () => {
    expect(page).toContain('const mainOf');
    expect(page).toContain('other partners of ${pn.name}');
    expect(page).toContain('gen-partner-label');
    // Zeus + Hera keeps the role tooltip Hera's standalone card had.
    expect(page).toContain('title={sibling ? n.sibRoles[sp.id]');
  });
  it('the phone outline puts "+" before one partner only; others sit under a label', () => {
    expect(node).toContain('const mainSpouse = node.spouses.find(');
    expect(node).toContain('node.spouses.filter((s) => s !== mainSpouse)');
    expect(node).toContain('other partners of {node.name}');
    expect(node).not.toContain('node.spouses.map');
  });
  it('the phone outline picks a sibling spouse (Hera) as the main partner, as desktop does', () => {
    expect(node).toMatch(/spouses\.find\(\(s\) => siblingIds\.includes\(s\.id\)\) \?\? node\.spouses\[0\]/);
    expect(node).toMatch(/<Astro\.self node=\{child\} variant="chart" siblingIds=\{node\.children\.map/);
    expect(page).toMatch(/<GenNode node=\{root\} variant="chart" siblingIds=\{t\.roots\.map/);
  });
  it('a row with a partner bracket gets extra gap so the bracket clears the children bar by 20px', () => {
    expect(page).toContain('const bracketRow');
    expect(page).toContain('gapAfter[d] / 2');
  });
  it('rows grow for long names', () => {
    expect(page).toContain('rowH[d] = Math.max');
  });
  it('whole-pixel, 2px, crisp connectors', () => {
    expect(edge).toMatch(/stroke-width:\s*2/);
    expect(edge).toContain('crispEdges');
  });
  for (const theme of ['light', 'dark'] as const) {
    for (const [label, rule] of [['solid', edge], ['dashed', dashed]] as const) {
      it(`${theme}: ${label} connector at least 3:1 on the page`, () => {
        const bg = rgb(token('--page-bg', theme));
        expect(ratio(rgb(token(tokenOf(rule), theme)), bg)).toBeGreaterThanOrEqual(3);
      });
    }
  }
  it('the phone outline component keeps its spouse markup', () => {
    expect(node).toContain('mtree-spouse-pair');
  });
  it('the phone chart skips absorbed roots (Hera), the list keeps every root', () => {
    expect(page).toContain('function absorbedRoots(');
    expect(page).toMatch(/absorbedBy = absorbedRoots\(allRoots\)/);
    expect(page).toMatch(/chartRoots\.map\(\(root\) => <GenNode node=\{root\} variant="chart"/);
    expect(page).toMatch(/gen-list-fallback[^>]*>\s*\{t\.roots\.map\(\(root\) => <GenNode node=\{root\} \/>\)\}/);
  });
  it('prints every tree: the sized-to-screen chart is hidden, the full indented chart shown', () => {
    const print = page.match(/@media print \{([\s\S]*?)\n    \}/)![1];
    expect(print).toMatch(/\.gen-scroll \{ display: none; \}/);
    expect(print).toMatch(/\.mtree \{\s*display: block;/);
    // Dark ink on white paper whatever the screen theme.
    expect(print).toMatch(/--text: #111;/);
    expect(print).toMatch(/--col-bg: #fff;/);
    // Set at the root, outranking :root[data-theme="dark"], so the title,
    // headings and legend print dark too, not only the chart.
    expect(print).toMatch(/:global\(html:root\[data-theme\]\) \{\s*--text: #111;/);
    expect(print).toMatch(/:global\(body\) \{ background: #fff;/);
    // .mtree is the element that holds the GenNode chart roots.
    expect(page).toMatch(/<div class="mtree" aria-hidden="true">\s*<ul class="mtree-roots">/);
  });
});

describe('genealogies: compact cards fit their longest names', () => {
  it('sets the compact name at 13px or less, and breaks a word that still overflows', () => {
    const rule = page.match(/\.gen-chart\.is-compact \.gen-name \{([^}]*)\}/)![1];
    expect(parseFloat(rule.match(/font-size:\s*([\d.]+)rem/)![1])).toBeLessThanOrEqual(0.8125);
    expect(rule).toContain('overflow-wrap: anywhere');
  });
});
