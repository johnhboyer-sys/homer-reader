// The home page's landscape: the plain of Troy and the sea, drawn with the
// poems' own verses. Below a horizon, rows of text run along flowing lines in
// perspective: small and close-set at the horizon, larger and wider apart
// toward the viewer. The Iliad's rows lie nearly flat (the plain, rising to
// hills at the far left); the Odyssey's roll (the swell). On a wide canvas one
// row carries both: the Iliad ends at the shore, a line that wanders down the
// middle of the canvas, and the Odyssey begins there.
// Each poem starts in the nearest row and runs away to the horizon.
//
// Pure geometry and text-fitting, so it can be tested without a browser. The
// page (pages/index.astro) turns each row into an SVG <path> and <textPath>.

export type Terrain = 'both' | 'land' | 'sea';

export interface LandscapeSpec {
  /** viewBox width and height, in user units. */
  width: number;
  height: number;
  /** y of the horizon. Rows fall between it and the bottom edge. */
  horizon: number;
  rows: number;
  terrain: Terrain;
  /** Type size at the horizon and at the bottom edge, in user units. */
  farSize: number;
  nearSize: number;
  /** How far the rows run past each side of the viewBox. */
  bleed: number;
  /** The hills behind the plain, each [centre x, half-width, rise as a share
      of the height]. Left out: a ridge off the left edge and a foothill. */
  hills?: [number, number, number][];
}

export interface Half {
  /** SVG path data, left to right. */
  d: string;
  /** Whole verses, in order, joined by an em space. */
  text: string;
  /** Index of the first and last verse used (0-based, inclusive). */
  verses: [number, number];
}

export interface Row {
  /** 0 at the horizon, 1 at the bottom edge. */
  depth: number;
  fontSize: number;
  land?: Half;
  sea?: Half;
}

/** Half the gap left at the shore of a 'both' row, between the two poems. */
const SEAM = 14;
/** Mean advance of a Greek glyph in the reader's face, in ems. An estimate
    only: a row takes verses until it is surely past its path's end, and the
    browser drops what does not fit. */
const ADVANCE = 0.46;
const VERSE_GAP = ' ';

const smooth = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

/** Height and length of a row's swell at a depth, for type of a given size:
    a small drawing has small waves. */
const swellOf = (depth: number, nearSize: number) => {
  const k = nearSize / 12.5;
  return { amp: k * (1 + 11 * depth), wave: k * (120 + 270 * depth) };
};

/** Where the plain meets the water in a row, measured from the middle: a bay
    that bulges seaward in the distance and sweeps back toward the viewer. */
const shoreOf = (index: number, depth: number) =>
  70 * Math.sin(depth * 3.4 + 0.5) - 30 * depth + 7 * Math.sin(index * 12.9898);

const HILLS: [number, number, number][] = [[-60, 250, 0.135], [350, 120, 0.04]];
/** How far the hills behind the plain rise at x. */
const hill = (x: number, spec: LandscapeSpec) =>
  spec.height * (spec.hills ?? HILLS).reduce((sum, [at, half, rise]) => sum + rise * Math.exp(-(((x - at) / half) ** 2)), 0);

/** Baseline y and type size of each row, horizon first. Size grows by a fixed
    ratio from row to row, and each row sits one line of its own size below
    the last: the spacing a receding plane has. */
function ladder(spec: LandscapeSpec): { y: number; size: number }[] {
  const { height, horizon, rows, farSize, nearSize } = spec;
  const ratio = rows > 1 ? Math.pow(nearSize / farSize, 1 / (rows - 1)) : 1;
  const sizes = Array.from({ length: rows }, (_, i) => farSize * Math.pow(ratio, i));
  const top = horizon + farSize * 1.1;
  const bottom = height - nearSize * 0.9;
  const sum = sizes.slice(1).reduce((a, b) => a + b, 0);
  const lead = sum > 0 ? (bottom - top) / sum : 0;
  let y = top;
  return sizes.map((size, i) => {
    if (i > 0) y += lead * size;
    return { y, size };
  });
}

/** y of a row at x: flat-ish land to the left, swell to the right. */
function rowY(spec: LandscapeSpec, index: number, base: number, depth: number, x: number): number {
  const { width, terrain } = spec;
  const { amp, wave } = swellOf(depth, spec.nearSize);
  // Each row is a little out of step with the one behind it, so the crests
  // line up as fronts running slantwise over the water and no two rows cross.
  const phase = index * 0.55;
  // A wave with a sharp crest and a long trough; a slower wave bends its phase.
  const theta = (2 * Math.PI * x) / wave + phase + 0.9 * Math.sin((2 * Math.PI * x) / (wave * 3.1) + index * 0.4);
  const swell = -amp * (Math.cos(theta) + 0.3 * Math.cos(2 * theta)) + 0.3 * amp;
  const mid = width / 2 + (terrain === 'both' ? shoreOf(index, depth) : 0);
  const ground = 0.2 * amp * Math.sin((2 * Math.PI * x) / (wave * 2.6) + phase);
  const rise = -Math.pow(1 - depth, 2.4) * hill(x, spec);
  const sea = terrain === 'sea' ? 1 : terrain === 'land' ? 0 : smooth(mid - 60, mid + 150, x);
  return base + sea * swell + (1 - sea) * (ground + rise);
}

const f = (n: number) => String(Math.round(n * 10) / 10);

/** A smooth path through the row's samples from x0 to x1. */
function pathData(spec: LandscapeSpec, index: number, base: number, depth: number, x0: number, x1: number, step: number): string {
  const pts: [number, number][] = [];
  for (let x = x0; x < x1 - step / 2; x += step) pts.push([x, rowY(spec, index, base, depth, x)]);
  pts.push([x1, rowY(spec, index, base, depth, x1)]);
  let d = `M${f(pts[0][0])} ${f(pts[0][1])}`;
  for (let i = 1; i < pts.length - 1; i++) {
    const [x, y] = pts[i];
    d += `Q${f(x)} ${f(y)} ${f((x + pts[i + 1][0]) / 2)} ${f((y + pts[i + 1][1]) / 2)}`;
  }
  const last = pts[pts.length - 1];
  return `${d}L${f(last[0])} ${f(last[1])}`;
}

/** Where each row of a 'both' landscape meets the water, horizon first: the
    middle of the gap between the Iliad's last letter and the Odyssey's first. */
export function shoreline(spec: LandscapeSpec): [number, number][] {
  const steps = ladder(spec);
  const y0 = steps[0].y;
  const span = steps[spec.rows - 1].y - y0 || 1;
  return steps.map(({ y }, i) => {
    const depth = (y - y0) / span;
    const x = spec.width / 2 + shoreOf(i, depth);
    return [x, rowY(spec, i, y, depth, x)];
  });
}

/**
 * The land as a closed shape, to fill under the verses: along the horizon
 * from the left, over the hills, then down the shore to the bottom edge. A
 * 'land' landscape has no shore and runs the full width. ('sea' has no land.)
 */
export function landPath(spec: LandscapeSpec): string {
  const { width, height, horizon, bleed, terrain } = spec;
  const shore = terrain === 'both' ? shoreline(spec) : [];
  const end = shore.length ? shore[0][0] : width + bleed;
  let d = `M${f(-bleed)} ${f(height)}`;
  for (let x = -bleed; x < end; x += 20) d += `L${f(x)} ${f(rowY(spec, 0, horizon, 0, x))}`;
  d += `L${f(end)} ${f(rowY(spec, 0, horizon, 0, end))}`;
  for (const [x, y] of shore) d += `L${f(x)} ${f(y)}`;
  if (shore.length) d += `L${f(shore[shore.length - 1][0])} ${f(height)}`;
  else d += `L${f(end)} ${f(height)}`;
  return `${d}Z`;
}

/** Whole verses from `from` on, enough to overrun `length` at `fontSize`. */
function fill(verses: string[], from: number, length: number, fontSize: number): { text: string; next: number } {
  const want = (length / (fontSize * ADVANCE)) * 1.22;
  const out: string[] = [];
  let chars = 0;
  let i = from;
  while (chars < want && i < verses.length) {
    out.push(verses[i]);
    chars += verses[i].length + 1;
    i++;
  }
  return { text: out.join(VERSE_GAP), next: i };
}

/**
 * The rows of a landscape, horizon first. `iliad` and `odyssey` are the
 * verses to set, in order and exactly as the edition prints them; the nearest
 * row takes the first of them, and no verse is ever altered. The Iliad's text
 * is meant to be set flush to the END of its path (the middle of the canvas),
 * the Odyssey's to the start of its own, so a whole verse stands on each side
 * of the meeting point.
 */
export function verseLandscape(spec: LandscapeSpec, iliad: string[], odyssey: string[]): Row[] {
  const { width, rows, terrain, bleed } = spec;
  const steps = ladder(spec);
  const y0 = steps[0].y;
  const span = steps[rows - 1].y - y0 || 1;
  const out: Row[] = new Array(rows);
  let nextIliad = 0;
  let nextOdyssey = 0;
  for (let i = rows - 1; i >= 0; i--) {
    const { y, size } = steps[i];
    const depth = (y - y0) / span;
    const fontSize = Math.round(size * 100) / 100;
    const row: Row = { depth: Math.round(depth * 1000) / 1000, fontSize };
    const mid = width / 2 + shoreOf(i, depth);
    if (terrain !== 'sea') {
      const x1 = terrain === 'both' ? mid - SEAM : width + bleed;
      const got = fill(iliad, nextIliad, x1 + bleed, fontSize);
      row.land = { d: pathData(spec, i, y, depth, -bleed, x1, 48), text: got.text, verses: [nextIliad, got.next - 1] };
      nextIliad = got.next;
    }
    if (terrain !== 'land') {
      const x0 = terrain === 'both' ? mid + SEAM : -bleed;
      const got = fill(odyssey, nextOdyssey, width + bleed - x0, fontSize);
      // Sample the crest's sharpness only where it is tall enough to see.
      const { amp, wave } = swellOf(depth, spec.nearSize);
      const step = amp > 2.5 ? wave / 12 : wave / 7;
      row.sea = { d: pathData(spec, i, y, depth, x0, width + bleed, step), text: got.text, verses: [nextOdyssey, got.next - 1] };
      nextOdyssey = got.next;
    }
    out[i] = row;
  }
  return out;
}

/** The horizon: one line across, lifting into the far hills at the left. */
export function horizonPath(spec: LandscapeSpec): string {
  return pathData(spec, 0, spec.horizon, 0, -spec.bleed, spec.width + spec.bleed, 40);
}
