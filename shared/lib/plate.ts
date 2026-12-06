// Pure library for build-time illustrated SVG "plates" — larger, hand-drawn-
// looking Landmark-style panel maps (the Trojan plain, the Troad, the Troy
// citadel, Achilles' shield), as opposed to shared/lib/scenemap.ts's small
// per-scene context-panel maps. Plate *geometry* is authored in
// apparatus/plates/<id>.json (see docs/APPARATUS-SCHEMAS.md) either as real
// [lat, lon] pairs (`kind: "geographic"`, projected through the SAME
// equirectangular projection scenemap.ts and the gazetteer pins use — see
// shared/lib/geo.ts) or as unit [u, v] pairs in 0..1 (`kind: "schematic"`,
// for panels with no defensible real-world coordinates, e.g. a shield
// device). This module is the RENDERER only: given already-authored plate
// geometry and a set of gazetteer places, it projects and draws. The actual
// map geometry (real coastlines, real river courses) is a later phase — this
// module works against whatever geometry the plate JSON already contains,
// however provisional.
//
// No DOM, no file I/O, no Math.random()/clock reads — pure data-in,
// string-out transforms, same posture as scenemap.ts, maps.ts, genealogy.ts.
// Determinism is a hard requirement (rebuild diffs must not churn): every
// primitive with a stochastic "hand-drawn" look derives all randomness from
// the plate's own `seed` field via the small seeded PRNG below.
//
// Theming: every fill/stroke in the emitted SVG is a CSS custom-property
// reference (var(--...)), never a literal colour, so the plate recolors for
// free across the site's light/dark/Aegean-Wine-dark theme layers (see
// shared/styles/global.css). Reused existing tokens: --scene-map-land
// (parchment ground — now only the DEFAULT ground; see `ground` on Plate),
// --scene-map-sea / --scene-map-coast (water fill / coast linework — the same
// "water" concept as the scene-map inset; running water is --plate-river, NOT
// --scene-map-sea, which is a fill and is near-black in dark theme), --flaxman-ink
// (already named for exactly this "engraving ink, light ground" plate-art
// role — see global.css's .book-plate comment), --accent / --accent-light /
// --text-mid (certainty-tier pin styling, matching scenemap.ts's language).
// One genuinely new concept has no existing token: a translucent area tint
// for `region`/`band` layers (e.g. "the Achaean camp") — introduced here as
// --plate-tint; a later phase defines its value in global.css.
// --plate-lagoon / --plate-marsh / --plate-plain / --plate-upland (2026-07-28)
// are the TERRAIN tokens: --plate-tint resolves to var(--accent-light), the
// site's wine wayfinding accent, and a `region` layer used to default to it —
// so every landform on the geographic plate was painted in the UI highlight
// colour ("it's just shapes"). Landforms now default to --plate-plain and a
// layer opts IN to the accent with `fill: "tint"`, which is the only role that
// colour ever had.
// --flaxman-hachure (2026-07-28, contrast fix) is a SEPARATE token from
// --flaxman-ink, used only by the relief/hachure fill: --flaxman-ink is
// itself alpha-composited in dark theme (see its own global.css comment —
// "ink A: bone, subtle, not inverted"), so stacking a fixed fill-opacity on
// top of it (the old approach) multiplied two alphas together and produced
// nearly double the rendered contrast in light vs dark for the identical
// declaration. --flaxman-hachure bakes the intended ink shade in as an
// OPAQUE colour per theme instead, tuned so the two themes' rendered
// contrast against --scene-map-land is comparable (see global.css).
// Follow-up (2026-07-28, same day): matching raw WCAG contrast ratio turned
// out not to be the same as matching PERCEIVED strength — light ink on a
// dark ground reads bolder than dark ink on a light ground at an identical
// measured ratio (irradiation), and this token's dark value was in fact
// measurably HIGHER-contrast than light's against the surface it actually
// renders on (--plate-upland: 6.95:1 dark vs 6.59:1 light), compounding the
// effect rather than offsetting it. Dark's hex is now deliberately
// under-contrasted relative to light's (still well clear of the 4.5:1
// floor) to compensate — see global.css's per-theme comments and the
// comparability test in plate.test.ts. Density/weight for the relief fill
// itself is handled separately, geometrically, by reliefHachureParams below
// — this token change is colour-only.

import { project, viewportFromBBox } from './geo';
import type { LatLon, Viewport } from './geo';

export type { Viewport } from './geo';

export type Certainty = 'certain' | 'traditional' | 'speculative' | 'mythical';

// Mirrors apparatus_places.py's CERTAINTY_TIERS. Used to validate
// PlateLayer.certainty (2026-09-03, review finding 5) — PlatePlace.certainty
// is read straight off apparatus/places.json, already validated there by the
// Python gazetteer check, so this module has never needed its own copy of
// the set until a layer, not just a place, could carry a tier.
const CERTAINTY_TIERS: readonly Certainty[] = ['certain', 'traditional', 'speculative', 'mythical'];

export type PlateKind = 'geographic' | 'schematic';

export type LayerKind =
  | 'coast'
  | 'river'
  | 'relief'
  | 'shipRow'
  | 'wall'
  | 'route'
  | 'region'
  | 'band'
  | 'tumulus';

const LAYER_KINDS: readonly LayerKind[] = [
  'coast',
  'river',
  'relief',
  'shipRow',
  'wall',
  'route',
  'region',
  'band',
  'tumulus',
];

// The only fill tokens a `region`/`band` layer's `fill` field may resolve
// to (gap 3: the "is this a body of water" honesty mechanism). Kept as a
// closed whitelist mapping data -> a fixed var(--...) reference, never a
// pass-through of the JSON value itself, so a hostile/malformed apparatus
// file can never inject arbitrary CSS into the emitted SVG (same posture
// as every other colour in this module — see the file header).
//
// `tint` is the decorative UI-accent wash (an apparatus zone, e.g. "the
// Achaean camp"); everything else is TERRAIN. The default is `plain`, not
// `tint` (2026-07-28): a landform is not a highlight, and defaulting to the
// accent is what painted the whole geographic plate wine-pink.
//
// `none` draws nothing at all: a lettering zone for a named tract of country
// whose extent nobody surveyed (see the `region` case in renderLayer).
const REGION_FILL_TOKENS = {
  tint: 'var(--plate-tint)',
  // A scene-key zone (2026-09-02, stage 4b LOOK-gate fix): the apparatus's OWN
  // lettered scene band (the Iliad's camp/plain/citadel divisions, A-G), which
  // must read as a faint tint over the ground it sits on, not as a second
  // terrain. `tint` (above) is the sheet's one wash strong enough to READ as a
  // feature in its own right (a claimed camp zone); a scene zone exists only
  // to carry a letter and is drawn at a fraction of that strength, in the
  // sheet's own neutral ground token rather than the accent colour, so seven
  // stacked zones never outweigh the relief and coastline under them. See the
  // `region` case in renderLayer for the dashed edge this token gets.
  zone: 'var(--plate-plain)',
  // Surveyed masonry: a wall, a tower, a house block traced off an excavation
  // plan (2026-07-30, citadel plate). Its own register, not a decorative tint,
  // because on a plan of a dug site the difference between "these stones were
  // measured" and "this line is restored" is the whole content of the sheet.
  // Dörpfeld printed his own masonry in red — "bei der Festungsmauer ist der
  // Unterbau hellrot, die dünnere Obermauer dunkelrot getönt" (1902, 2:650) —
  // so the token stays in that family rather than inventing a colour for a
  // convention the source already fixed; what it adds is opacity and an INK
  // edge, so a wall band reads as built stone with a drawn face instead of a
  // wash. See the `region` case in renderLayer for the edge.
  masonry: 'var(--plate-masonry)',
  // The same surveyed masonry drawn as GROUND (2026-09-03, ruling 13): the
  // citadel panel's circuit, towers and houses at a lower opacity and a
  // lighter edge, so the poem's city drawn over them carries the weight.
  // Same token, same legend row as `masonry`.
  'masonry-ground': 'var(--plate-masonry)',
  // Roofed space in the poem's plan register (ruling 15, 2026-09-04): the
  // floor of a house the poem's city is drawn with, so a block of houses
  // reads as built mass against the open ground of its streets and courts.
  // Only `style: "plan"` draws it (see PlateLayer.open).
  built: 'var(--plate-built)',
  sea: 'var(--scene-map-sea)',
  lagoon: 'var(--plate-lagoon)',
  land: 'var(--scene-map-land)',
  marsh: 'var(--plate-marsh)',
  plain: 'var(--plate-plain)',
  none: 'none',
} as const;

type RegionFill = keyof typeof REGION_FILL_TOKENS;

const DEFAULT_REGION_FILL: RegionFill = 'plain';

// Terrain reads as ground, so it paints opaque; only the decorative `tint`
// wash stays translucent (it is meant to sit OVER terrain). `marsh` is a
// shade under opaque so a wetland reads as a damp overlay on the plain it
// covers rather than a hard-edged patch — the one place a partial alpha is
// the intended look rather than an accident (contrast is measured on the
// token itself, see shared/__tests__/plate-map-contrast.test.ts).
const REGION_FILL_OPACITY: Record<RegionFill, number> = {
  tint: 0.35,
  // 0.12 (stage 4b LOOK-gate fix): faint enough that the relief/coast under a
  // scene zone stays legible, strong enough that the zone's own dashed edge
  // still reads as an area, not just a line. See the token comment above.
  zone: 0.12,
  // Opaque: masonry is a body of stone, not a wash over ground.
  masonry: 1,
  'masonry-ground': 0.42,
  built: 1,
  sea: 1,
  lagoon: 1,
  land: 1,
  // Marsh lowered from 0.9 to 0.55 (2026-07-29): with the hypsometric ramp
  // under it there is real terrain to be a damp overlay ON, and at 0.9 the
  // delta swamp read as a flat green wedge laid over the plain instead of as
  // wet ground within it. Its own outline is unchanged and it is still
  // plainly the greenest thing on the sheet.
  marsh: 0.55,
  plain: 1,
  none: 0,
};

// Water fills get the coast token as their edge (a shoreline), land fills a
// faint version of the same ink so a terrain patch has definition without
// competing with the real coastline.
const WATER_FILLS: ReadonlySet<RegionFill> = new Set<RegionFill>(['sea', 'lagoon']);

// What the bare sheet is, under every layer. A plate whose subject is a
// coast with the sea at its edge declares `ground: "sea"` and draws its
// landmasses as `region` layers with `fill: "land"`; a plate whose subject
// is an inland/mostly-dry extent (the Trojan plain) leaves the default and
// draws its water bodies as `region` layers with `fill: "sea"`/`"lagoon"`.
// Default 'land' — every plate authored before this field existed drew onto
// a land ground, so the default preserves them exactly.
export type PlateGround = 'land' | 'sea';

const GROUND_FILL_TOKENS: Record<PlateGround, string> = {
  land: 'var(--scene-map-land)',
  sea: 'var(--scene-map-sea)',
};

// A flat [x, y] pair — [lat, lon] on a geographic plate, [u, v] (0..1) on a
// schematic one. Named distinctly from geo.ts's LatLon because on a
// schematic plate it is NOT a lat/lon.
export type PlatePoint = [number, number];

export interface PlateSource {
  cite: string;
  url?: string;
}

export interface PlateLayer {
  id: string;
  kind: LayerKind;
  placeId?: string;
  /**
   * Other places this one feature IS, for when the poem gives one ground
   * several names. Patroclus's pyre, his barrow and the games ring are the
   * case that forced it: 23.125-26 piles the wood where the mound is already
   * marked out, 23.255-57 heaps the barrow over the quenched pyre, and
   * 23.257-58 marks the games ring out αὐτοῦ — right there. They are
   * distinct THINGS, and the sheet names them, but they do not stand apart.
   *
   * A claimed place KEEPS its anchor, so a scene that turns on the pyre still
   * frames the right ground; but it is reported as `drawnByLayer` and draws
   * no second pin, because a pin would assert a separate site, which is what
   * the poem denies. The feature is lettered once, from this layer's `label`.
   */
  claims?: string[];
  /**
   * The name to letter onto the sheet for this feature. Optional: when it is
   * absent the renderer falls back to the gazetteer name of `placeId`, and
   * only when that place is not itself pinned on this plate (a feature is
   * lettered once, not twice — see renderPlate). Author it whenever the
   * gazetteer name is a catalogue entry rather than a map label ("The Bay of
   * Troy (the silted embayment)" is the former).
   */
  label?: string;
  /**
   * The words this layer's own key row is to read (2026-07-30, citadel plate).
   * The auto-derived rows name a REGISTER — "Fortification", "Dry plain" — which
   * is right for a sheet whose registers are self-explaining and wrong for one
   * where the same register carries two different claims: on the citadel plate
   * the tinted bands are surveyed masonry and the open bands are Dörpfeld's
   * restoration, and a key reading "Apparatus zone" against either of them tells
   * a reader nothing about which. Set it and the row keeps its swatch and takes
   * these words; leave it and nothing changes.
   */
  legend?: string;
  note?: string;
  sources?: PlateSource[];
  /**
   * A layer's own certainty tier (2026-09-03, review finding 5), mirroring
   * `PlatePlace.certainty`. Most layers are drawn geometry with no claim of
   * their own to tier; this exists for the ones that ARE a claim — the
   * citadel's poem-drawn buildings and streets carry no gazetteer place of
   * their own to tier them through, and are `speculative`: placed by the
   * poem's stated relations (beside, at the doors of, down to), not at a
   * measured position.
   */
  certainty?: Certainty;
  default?: 'on' | 'off';
  style?: string;
  width?: number;
  shading?: string;
  rows?: number;
  count?: number;
  /** `region`/`band` only (gap 3): which fixed fill token to use. Default 'tint'. See REGION_FILL_TOKENS. */
  fill?: RegionFill;
  /**
   * `relief` only (2026-07-29): the contour level, in metres above sea level,
   * this body was cut at. Its presence is what switches the layer from the
   * hand-authored hachure register to the hypsometric one — a band with an
   * elevation is filled in the ramp step that elevation earns among the
   * elevations present on the SAME plate (see hypsometricLevels), and edged
   * with a hairline instead of hachured. A relief layer without it (the
   * schematic plain, the citadel) draws exactly as it always did.
   */
  elevation?: number;
  rings?: PlatePoint[][];
  path?: PlatePoint[];
  polygon?: PlatePoint[];
  baseline?: PlatePoint[];
  trace?: PlatePoint[];
  /**
   * `style: "plan"` only (2026-09-03, ruling 13): a building drawn as an
   * engraved plan. `polygon` and `rings` are its main walls, `lines` its thin
   * partitions, `columns` its column rows (a dot every `columnM` metres),
   * `solids` its filled pieces (antae, a seat, an altar). Walls are `wallM`
   * metres thick and scale with the viewport, so one layer is a hairline on
   * the map face and a wall in the citadel panel.
   */
  lines?: PlatePoint[][];
  columns?: PlatePoint[][];
  solids?: PlatePoint[][];
  wallM?: number;
  columnM?: number;
  /**
   * `style: "inset"` only. Panel rectangle in SHEET PIXELS `[x, y, w, h]`.
   * When present, `polygon`/`path` are unit coordinates inside this frame
   * (0..1 across its width/height), so a panel can sit in the margin band
   * of a lat/lon sheet. Omit it and the panel is the bbox of the layer's
   * own projected points, exactly as before.
   */
  frame?: [number, number, number, number];
  /**
   * A framed `style: "inset"` panel that is a PROJECTED WINDOW rather than a
   * free drawing: `[minLat, minLon, maxLat, maxLon]`, the ground the panel
   * shows, at the sheet's own rotation. Sibling layers naming this panel in
   * `insetOf` are drawn from their ordinary lat/lon geometry through that
   * window, and a `featureKey` group naming it in `inset` puts its pins and
   * its numerals inside the panel instead of on the map face (ruling 10,
   * 2026-09-03: eleven poem features sit inside 25px at Ilios, and a ring of
   * eleven numerals round them reads as a spider).
   *
   * The panel's OWN `polygon` stays unit coordinates — it is the rectangle,
   * not a feature — so `insetBBox` changes nothing about how the panel is
   * drawn, only what its children mean.
   */
  insetBBox?: [number, number, number, number];
  /**
   * "Also draw me inside that inset panel." Names a layer with `insetBBox`,
   * or a list of them. The layer keeps its ordinary lat/lon geometry and its
   * ordinary place on the map face; a further copy is drawn through each
   * panel's window, with `--inset` appended to its feature id in the first
   * panel listed and `--inset-<panel id>` in any other (insetCopyId). No
   * geometry is duplicated in the plate file, so the drawings can never drift
   * apart. A list exists for the citadel (ruling 15, 2026-09-04): the same
   * houses are drawn at Pergamos scale and again, to scale, inside Ilios.
   * In the plate file a single id may be written as a bare string; parsed,
   * it is always a list.
   */
  insetOf?: string[];
  /**
   * With `insetOf`: drawn ONLY through its window(s), never on the map face.
   * For the ground a panel needs at its own scale (the elevation bands of the
   * Ilios window, the rock of the ditch) that the face already draws in its
   * own way: a second, finer drawing of the same ground under the face's
   * would contradict it. Such a layer adds no feature, label, pin or obstacle
   * to the face, and its relief elevations stay out of the face's ramp
   * (hypsometricLevels), so it can never re-tint the sheet.
   */
  insetOnly?: boolean;
  /**
   * `style: "plan"` with `fill: "built"`: indexes into `rings` of the open
   * courts (the αὐλή of Priam's house, 6.242-50, of Hector's and Paris's,
   * 6.316). The building's polygon and every other ring are roofed and take
   * the floor fill; a court is left as open ground.
   */
  open?: number[];
  /**
   * `kind: "wall"`, `style: "cut"`: the drawn width of a rock-cut ditch, in
   * metres on the ground, so the band keeps its proportion in every window
   * it is drawn through. A drawing width, which the layer's note squares
   * with the measured one.
   */
  widthM?: number;
  /** `style: "scrub"`: the spacing of the scrub marks, metres on the ground. */
  spacingM?: number;
  /** See PlatePlace.labelTier. Default 1. */
  labelTier?: 1 | 2;
  /** See PlatePlace.labelSize. */
  labelSize?: 'small' | 'base';
}

// A schematic plate's concentric band (the Shield of Achilles). Mirrors
// docs/APPARATUS-SCHEMAS.md's `{id, title, greek, lines: [from, to],
// summary, ring}` shape. The pipeline validator (validate_plate) only
// checks `id` (non-empty, unique) — it does not type-check the rest of a
// band's fields — so parsePlate mirrors that same leniency rather than
// inventing stricter checks the Python side doesn't enforce (see parseBands).
export interface PlateBand {
  id: string;
  title: string;
  greek: string;
  lines: [number, number];
  summary: string;
  ring: number;
}

export interface Plate {
  id: string;
  title: string;
  kind: PlateKind;
  status: string;
  seed?: number;
  // Required for a `geographic` plate (it projects lat/lon through this
  // extent); absent for a `schematic` plate with no defensible bbox — see
  // parsePlate and the module header. May still be present on a schematic
  // plate (not forbidden, just not required), mirroring apparatus_places.py.
  bbox?: [number, number, number, number]; // [minLat, minLon, maxLat, maxLon]
  size: [number, number]; // [widthPx, heightPx]
  /** What the bare sheet is under every layer. See PlateGround. Default 'land'. */
  ground?: PlateGround;
  /**
   * Plate pixels per metre of ground — a schematic plate's declaration that it
   * IS drawn to a true and constant scale (2026-07-30, citadel plate). A
   * schematic plate normally has none: the Trojan plain laid out as the poem
   * lays it out has no metre in it, and drawing a bar scale on such a sheet
   * would be a fabricated claim, which is why the bar is otherwise
   * geographic-only. The citadel plate is the other case — every vertex on it
   * is traced off Dörpfeld's 1:800 Tafel V, so there is a real metre on the
   * sheet and withholding the bar would be the dishonesty. Declare it only
   * where the whole sheet is one rectified survey; a plate that mixes a
   * measured plan with placed-by-eye material has no single figure to give.
   */
  pxPerMetre?: number;
  /**
   * The caption under this plate's north arrow (2026-07-30, citadel plate).
   * Its presence is what draws the arrow at all, and the words are the caveat:
   * a plan on an 1890s magnetic bearing is not on true north, and the sheet
   * should say which it is rather than leaving a reader to assume. Omit it and
   * no arrow is drawn — the honest default for a plate with no declared
   * orientation.
   */
  north?: string;
  /**
   * Compass bearing that points UP the sheet (0 = north-up). Fed to
   * viewportFromBBox / project(). Omit (or 0) and the sheet is north-up,
   * exactly today's behaviour.
   */
  rotationDeg?: number;
  /**
   * Empty right-hand band, in plate pixels, reserved for furniture (the
   * legend). The map frame is `[0, size[0] − marginRight] × [0, size[1]]`.
   * Omit (or 0) and the frame is the whole sheet.
   */
  marginRight?: number;
  /**
   * Opacity of region/band/relief fills, composited over the opaque ground
   * rect. Linework stays at full strength. Omit (or 1) and fills paint as
   * they always did.
   */
  groundOpacity?: number;
  layers: PlateLayer[];
  // Schematic-only: concentric bands (see PlateBand). A schematic plate
  // declares `bands` or `layers` (or both); geographic plates never carry
  // this field.
  bands?: PlateBand[];
  /**
   * Lettered scene key for the margin band: one row per named zone, each
   * lettered on the sheet at that layer's polygon centroid and listed
   * below the legend as `letter — title — ref`.
   */
  sceneKey?: PlateSceneKey[];
  /**
   * Numbered feature key for the margin band (stage 5c): groups of place or
   * layer ids, lettered on the sheet as numeral badges and listed below the
   * scene key. `n` is derived from position in this array (no stored field).
   */
  featureKey?: PlateFeatureKeyGroup[];
  /**
   * Layer ids whose fallback name (see PlateLayer.label: the gazetteer name
   * of `placeId`, drawn when the layer has no `label` of its own) must NOT
   * be lettered on THIS plate (2026-09-02, stage 4b LOOK-gate fix). Ground
   * layers synced verbatim from a geographic sheet (scripts/sync-schematic-
   * ground.py) carry a `placeId` that names the ridge/ground they ARE —
   * right on the geographic sheet, where that name is the only one a reader
   * gets, and wrong on a schematic sheet that already names the same place
   * through its own gazetteer pin or feature glyph: a ground name a reader
   * never gets to click floats free of everything drawn around it. Every id
   * listed must be a layer of this plate (enforced in parsePlate/
   * validate_plate, same posture as sceneKey's own layerId).
   */
  suppressLayerLabels?: string[];
  /**
   * Optional layers a reader switches on (2026-09-15, John: the geographic
   * Trojan Plain sheet retired, its tradition sites folded into the
   * schematic as "Later tradition and survey", off by default). A group
   * names gazetteer places, drawn at their own `coords` with the certainty
   * tier's dot and a small italic name and no numeral, and layers of this
   * plate, drawn only while the group is shown. A group that is not shown
   * draws nothing and reserves nothing. See PlateOptions.showLayerGroups.
   */
  layerGroups?: PlateLayerGroup[];
}

export interface PlateLayerGroup {
  id: string;
  title: string;
  /** Whether the group draws when the caller names no groups. Default 'on'. */
  default?: 'on' | 'off';
  placeIds: string[];
  layerIds: string[];
}

export interface PlateSceneKey {
  letter: string;
  title: string;
  ref: string;
  layerId: string;
}

/** One row of `Plate.featureKey`. Exactly one of `placeId` / `layerId`. */
export interface PlateFeatureKeyItem {
  placeId?: string;
  layerId?: string;
  /** Short form shown in the margin key. The gazetteer/layer name is the long form. */
  label?: string;
}

export interface PlateFeatureKeyGroup {
  title: string;
  items: PlateFeatureKeyItem[];
  /**
   * Ruling 10 (John, 2026-09-03). The id of a `style: "inset"` layer carrying
   * an `insetBBox`: this group's marks and numerals are drawn INSIDE that
   * panel, at the panel's own scale, and never on the map face. The key rows
   * are unchanged — the numerals stay dense and in group order across the
   * whole sheet, whichever surface each one is drawn on.
   */
  inset?: string;
}

// Mirrors the fields of apparatus/places.json this module needs, trimmed the
// same way scenemap.ts's ScenePlace is — deliberately NOT imported from
// maps.ts/places.json (a concurrent, unstable lane as of this writing).
// `plateAnchors`/`positionBasis` mirror the pairing documented in
// docs/APPARATUS-SCHEMAS.md: the honesty mechanism for placing a pin on a
// SCHEMATIC plate (unit space) that has no defensible real-world coords.
export interface PlatePlace {
  id: string;
  name: string;
  coords?: LatLon;
  certainty?: Certainty;
  plateAnchors?: Record<string, [number, number]>;
  positionBasis?: 'conjectural';
  /**
   * The gazetteer's own fine-grained category (`settlement`, `river`,
   * `mountain`, `island`, `strait`, `hill`, `plain`, ...) — see
   * apparatus/places.json. Used only on a GEOGRAPHIC plate (see
   * `placeLabelClass` below) to derive which of the five Landmark label
   * classes — region / water / river / settlement / feature — a place
   * prints as; a schematic plate ignores it entirely and keeps its existing
   * pin+label treatment, unchanged. Optional and best-effort: a place with
   * no `kind` (most of the gazetteer, as of this writing) defaults to
   * `settlement`, which is exactly today's behaviour for every such place.
   */
  kind?: string;
  /**
   * Editorial settlement hierarchy — 1 (Troy), 2 (often met in the poem), 3
   * (minor) — from docs/research/AUDIT-PLATE-LABELS.md's rank column. NOT a
   * certainty claim (that is `certainty`); only changes a settlement
   * label's type weight/size on a geographic plate. Undefined reads as
   * rank 2, the ordinary case.
   */
  rank?: 1 | 2 | 3;
  /**
   * Label visibility tier. 1 (default) is always shown; 2 is tagged so a
   * later Chart Room / plate-panel zoom threshold can hide it. The library
   * itself does not hide anything.
   */
  labelTier?: 1 | 2;
  /** "small" maps to LABEL_STYLES.minor; "base" (or omit) leaves the role's default. */
  labelSize?: 'small' | 'base';
  /**
   * The gazetteer's own `tradition` text (who identified the site, and when).
   * Read only for a place drawn by a shown layer group (see
   * Plate.layerGroups), where it becomes the mark's hover and focus text.
   */
  tradition?: string;
}

export interface PlateOptions {
  /** Prefix for internal element ids (clipPath). Set distinctly per instance when inlining more than one plate on the same page. */
  idPrefix?: string;
  /**
   * Wraps the PANNABLE content (ground + layers + pins + labels) in a
   * `<g class="plate-camera">` a caller can transform for pan/zoom, in the
   * markup itself rather than requiring the caller to splice the string
   * (2026-09-02, replacing a caller-side regex that silently corrupted the
   * furniture: it assumed the whole document ended `</g></svg>`, but the
   * legend/scale bar/north arrow/hypsometric key/neatline are deliberately
   * drawn OUTSIDE the clip group afterwards — see this function's own
   * comment on why — so the regex's closing tag never landed where intended
   * and that furniture ended up panning/scaling with the map instead of
   * staying fixed chrome). Off by default: PlatePanel.svelte builds its own
   * client-side camera wrapper via the DOM (setupCamera) and would
   * double-wrap if this were also on.
   */
  cameraGroup?: boolean;
  /** Draw the scale, north arrow and elevation key. Their layout reservations always apply. */
  furniture?: boolean;
  /**
   * Ids of `Plate.layerGroups` to draw. Omitted, each group follows its own
   * `default`; given (even empty), exactly these groups draw.
   */
  showLayerGroups?: string[];
}

const DEFAULT_PLATE_OPTIONS: Required<Omit<PlateOptions, 'showLayerGroups'>> = {
  idPrefix: 'plate',
  cameraGroup: false,
  furniture: true,
};

// A drawn layer or pin, in already-projected plate-pixel space — lets a
// caller (computeCamera, or a future component) reason about "where is
// feature X" without re-projecting or re-parsing the SVG string.
export interface RenderedFeature {
  id: string;
  type: 'layer' | 'place';
  kind: string; // layer.kind for a layer; place.certainty (default 'certain') for a place
  bbox: [number, number, number, number]; // [minX, minY, maxX, maxY] in plate-pixel space
}

export interface PlateResult {
  svg: string;
  viewport: Viewport;
  features: RenderedFeature[];
  // A place with NO defensible position at all on this plate (no coords /
  // no honest anchor — see resolvePlacePosition). Never pinned.
  unlocated: PlatePlace[];
  // A place WITH a defensible position, but one that projects outside this
  // plate's own canvas (0..width, 0..height) — it belongs on a different
  // sheet, not "nobody knows where it is." Deliberately a separate bucket
  // from `unlocated` (2026-07-28, finding 1): conflating "off this map"
  // with "no honest anchor" would itself be an apparatus-honesty bug — a
  // consuming component needs to say "not on this sheet" for one and
  // "not securely located" for the other. Never pinned.
  offCanvas: PlatePlace[];
  // A place with NO defensible pin position (same test as `unlocated`), but
  // that IS visibly drawn anyway because some rendered layer names it as
  // `placeId` — e.g. `wall-of-troy` is the placeId on every stretch of the
  // citadel's wall circuit, `pergamos` is the placeId on the summit region.
  // Kept OUT of `unlocated` and out of a fourth silent nowhere (2026-07-28):
  // "named, not drawn" is a specific, false claim about a place the map
  // plainly shows via its own linework, and a reader asking "is Pergamos on
  // this map?" deserves a yes, not an absence. Never pinned — this bucket
  // only ever holds places carried by geometry, not markers.
  drawnByLayer: PlatePlace[];
  // A place that belongs to a layer group (Plate.layerGroups) the caller did
  // not show, and that nothing else on the sheet draws. It has a position; it
  // is behind a switch. Kept apart from `unlocated`, whose claim ("no
  // defensible position") would be false for Sigeion or Kum Tepe.
  layerGroupHidden: PlatePlace[];
  // Ids (place or layer) whose label was DROPPED rather than printed
  // illegibly — only ever an id that opted into suppression via
  // LabelRequest.priority (geographic settlement rank 3 / feature, see
  // renderPlate), and only when its own best placement was still badly
  // overlapped (see SUPPRESS_OVERLAP_FRACTION). Reported, not silent: this
  // is the honesty mechanism item 7 asks for — a name that cannot be read is
  // worse than an absent one, but the absence itself is never quiet. Always
  // empty for a schematic plate, which suppresses nothing.
  suppressedLabels: string[];
  // Numbered-key numerals whose badge could NOT be seated clear of everything
  // ruling 9 names, and so was dropped from the map face rather than drawn on
  // top of something (2026-09-03 review, finding 6). The key row survives,
  // dimmed and carrying `data-unplaced="1"`, so the feature is still named;
  // this is the machine-readable half of that admission, the same honesty
  // channel `suppressedLabels` and `unlocated` already give the caller.
  // Empty on every sheet that ships — a non-empty list is a placer failure
  // reported rather than hidden, not a normal outcome.
  unplacedKeyNumerals: number[];
  // The actual rendered rect of each id's label, in plate-pixel space — the
  // only honest source of "how wide is this name on the sheet" (layoutLabels
  // runs clamp/suppress/textPath branches after placeLabelCandidates, so
  // that earlier candidate box can be wrong). Keyed by place/layer id; an id
  // with no label at all (never requested, or suppressed) has no entry. Used
  // by computeCamera so a framed focus's label — not just its pin — fits
  // inside the camera window.
  labelBoxes: Record<string, LabelBox>;
  // The MAP frame's own size in plate px — `[size[0] - marginRight, size[1]]`
  // — as opposed to `Plate.size`, which is the whole SHEET including the
  // margin band a schematic plate reserves for its legend/scene key (stage
  // 5a, 2026-09-02). A caller sizing a viewport/aspect-ratio box or deriving
  // a locator rect from `viewport`/`camera` wants THIS, not `plate.size`:
  // the margin band draws no map content, so reserving `plate.size`'s own
  // (wider) ratio leaves a blank band down one side. Equal to `plate.size`
  // whenever `marginRight` is unset (every geographic plate today).
  frame: [number, number];
}

export interface Camera {
  scale: number;
  tx: number;
  ty: number;
}

export interface CameraOptions {
  /** Extra room left around the focused features' bbox, as a fraction of that bbox's own width/height. */
  padFraction?: number;
  /** Upper bound on `scale`, so a focus set that resolves to a single point (or a tight cluster) doesn't zoom toward infinity. */
  maxScale?: number;
  /** Gazetteer places `focusIds` may also match, by place id — resolved through the same honesty rules as renderPlate (see resolvePlacePosition): a place with no defensible position on this plate contributes nothing. */
  places?: PlatePlace[];
  /**
   * Rendered label rects (PlateResult.labelBoxes) for the same plate, keyed
   * by place/layer id. For each focus id present here, its label's four
   * corners are added to the framed bbox alongside its pin — otherwise the
   * camera sizes itself on the pin alone and a long name slices mid-word at
   * the resulting zoom. Omitted (or an id with no entry) means "frame the
   * pin only," exactly the old behaviour.
   */
  labelBoxes?: Record<string, LabelBox>;
  /**
   * Ids of `Plate.layerGroups` drawn on the sheet being framed — pass the
   * same list given to renderPlate. A place of a SHOWN group is framed at its
   * surveyed `coords`, as renderPlate draws it; a place of a hidden group
   * resolves by the ordinary rule below. Omitted, each group follows its own `default`.
   */
  showLayerGroups?: string[];
}

const DEFAULT_CAMERA_OPTIONS: Required<Omit<CameraOptions, 'showLayerGroups'>> = {
  padFraction: 0.12,
  maxScale: 8,
  places: [],
  // Object.create(null), not {} -- same reasoning as renderPlate's own
  // labelBoxes construction (see its comment): a caller-supplied focus id is
  // never trusted to avoid real Object property names.
  labelBoxes: Object.create(null),
};

// ── parsePlate ───────────────────────────────────────────────────────────

function fail(msg: string): never {
  throw new Error(`plate: ${msg}`);
}

function isFiniteNumber(n: unknown): n is number {
  return typeof n === 'number' && Number.isFinite(n);
}

// Finding F5 (stage 6 review, 2026-09-03): String.localeCompare's collation
// order depends on the runtime locale, so a solver that breaks placement
// ties by sorting ids/text with it can order candidates differently on
// SSR (Node's default locale) versus a browser with a different one —
// the same plate, not byte-identical. A plain code-point comparator has
// no locale to disagree about.
function codePointCompare(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

function isPoint(p: unknown): p is PlatePoint {
  return Array.isArray(p) && p.length === 2 && isFiniteNumber(p[0]) && isFiniteNumber(p[1]);
}

// Checks every coordinate pair in every geometry field of `layer` lies
// within `bbox` (geographic plates only — on a schematic plate the bbox is
// documented as not a coordinate constraint, so this is skipped there).
function assertPointsInBBox(
  layer: PlateLayer,
  bbox: [number, number, number, number],
): void {
  const [minLat, minLon, maxLat, maxLon] = bbox;
  const eps = 1e-9;
  const check = (p: PlatePoint) => {
    const [lat, lon] = p;
    if (lat < minLat - eps || lat > maxLat + eps || lon < minLon - eps || lon > maxLon + eps) {
      fail(
        `coordinate [${lat}, ${lon}] in layer "${layer.id}" is outside the plate bbox [${bbox.join(', ')}]`,
      );
    }
  };
  // `lines`, `columns` and `solids` are the plan register's ring lists, held
  // to the same bounds as `rings` (apparatus_places.py's _RING_FIELDS).
  for (const list of [layer.rings, layer.lines, layer.columns, layer.solids]) {
    for (const ring of list ?? []) for (const p of ring) check(p);
  }
  for (const p of layer.path ?? []) check(p);
  for (const p of layer.polygon ?? []) check(p);
  for (const p of layer.baseline ?? []) check(p);
  for (const p of layer.trace ?? []) check(p);
}

// The schematic-plate mirror of assertPointsInBBox: every coordinate pair
// in every geometry field must be a unit [u, v] pair in 0..1 — mirrors
// apparatus_places.py's validate_plate exactly (`0 <= a <= 1 and 0 <= b <=
// 1`), which is how that validator catches a lat/lon pair (tens of
// degrees) mistakenly authored on a schematic plate, with no separate
// "looks like lat/lon" heuristic needed (see that function's own comment).
function assertPointsInUnitRange(layer: PlateLayer): void {
  const eps = 1e-9;
  const check = (p: PlatePoint) => {
    const [u, v] = p;
    if (u < -eps || u > 1 + eps || v < -eps || v > 1 + eps) {
      fail(
        `coordinate [${u}, ${v}] in layer "${layer.id}" must be a unit [u, v] pair in 0..1 (schematic plate)`,
      );
    }
  };
  // `lines`, `columns` and `solids` are the plan register's ring lists, held
  // to the same bounds as `rings` (apparatus_places.py's _RING_FIELDS).
  for (const list of [layer.rings, layer.lines, layer.columns, layer.solids]) {
    for (const ring of list ?? []) for (const p of ring) check(p);
  }
  for (const p of layer.path ?? []) check(p);
  for (const p of layer.polygon ?? []) check(p);
  for (const p of layer.baseline ?? []) check(p);
  for (const p of layer.trace ?? []) check(p);
}

// Finding 3 (schema drift, 2026-07-28): `sources` used to pass through
// unvalidated (any array, any shape) — CLAUDE.md's apparatus-sourcing rule
// requires every sourced claim to carry its citation, so a malformed
// source is a data bug worth failing on, not silently accepting. Mirrors
// apparatus_places.py's `_validate_sources` exactly: every entry needs a
// non-empty `cite`; a `url`, if present, must be http(s).
function parseSources(raw: unknown, layerId: string): PlateSource[] | undefined {
  if (raw === undefined) return undefined;
  if (!Array.isArray(raw)) fail(`layer "${layerId}" has a malformed "sources" field`);
  return (raw as unknown[]).map((s, i) => {
    if (!s || typeof s !== 'object') fail(`layer "${layerId}" sources[${i}] must be an object`);
    const src = s as Record<string, unknown>;
    if (typeof src.cite !== 'string' || !src.cite.trim()) {
      fail(`layer "${layerId}" sources[${i}].cite must be a non-empty string`);
    }
    if (src.url !== undefined && (typeof src.url !== 'string' || !/^https?:\/\//i.test(src.url))) {
      fail(`layer "${layerId}" sources[${i}].url must be http(s)`);
    }
    return { cite: src.cite as string, url: typeof src.url === 'string' ? src.url : undefined };
  });
}

function parseLayer(
  raw: unknown,
  plate: { kind: PlateKind; bbox?: [number, number, number, number]; size: [number, number] },
): PlateLayer {
  if (!raw || typeof raw !== 'object') fail('a layer must be an object');
  const l = raw as Record<string, unknown>;
  if (typeof l.id !== 'string' || !l.id) fail('a layer is missing its id');
  if (typeof l.kind !== 'string' || !LAYER_KINDS.includes(l.kind as LayerKind)) {
    fail(`unknown layer kind "${String(l.kind)}" in layer "${l.id}"`);
  }
  // Finding F1 (stage 6 review, 2026-09-03): `in` also matches inherited
  // Object.prototype names ("constructor", "toString", "valueOf",
  // "__proto__", ...), so `fill: "constructor"` passed this "whitelist" and
  // renderLayer's REGION_FILL_TOKENS[fill]/REGION_LEGEND_TEXT[fill] read the
  // native Function off the prototype instead of failing closed.
  // Object.hasOwn scopes the check to REGION_FILL_TOKENS's own keys.
  if (l.fill !== undefined && (typeof l.fill !== 'string' || !Object.hasOwn(REGION_FILL_TOKENS, l.fill))) {
    fail(`layer "${l.id}" has an unknown fill "${String(l.fill)}" (must be one of ${Object.keys(REGION_FILL_TOKENS).join(', ')})`);
  }
  // Finding 3 (schema drift, 2026-07-28): an invalid `default` used to be
  // silently dropped to undefined rather than rejected (the ternary below
  // only ever assigned 'on'/'off'/undefined — a typo like "true" vanished
  // with no error). Reject it, matching apparatus_places.py's
  // validate_plate ("default must be 'on' or 'off'").
  if (l.default !== undefined && l.default !== 'on' && l.default !== 'off') {
    fail(`layer "${l.id}" has an unknown default "${String(l.default)}" (must be "on" or "off")`);
  }
  // A legend override that is present but blank is an authoring slip, not an
  // instruction to key the row with an empty string — reject it rather than
  // silently falling back to the derived words (mirrors apparatus_places.py).
  if (l.legend !== undefined && (typeof l.legend !== 'string' || !l.legend.trim())) {
    fail(`layer "${l.id}" has a malformed "legend" (must be a non-empty string)`);
  }
  // Mirrors apparatus_places.py's validate_plate: an elevation is a real
  // measurement off the DEM, so a non-numeric or negative one is a data
  // error, not something to coerce away. (Sea level itself, 0, is legal.)
  if (l.elevation !== undefined && !(isFiniteNumber(l.elevation) && l.elevation >= 0)) {
    fail(`layer "${l.id}" has a malformed "elevation" (must be a number >= 0)`);
  }
  if (l.labelTier !== undefined && l.labelTier !== 1 && l.labelTier !== 2) {
    fail(`layer "${l.id}" has a malformed "labelTier" (must be 1 or 2)`);
  }
  if (l.labelSize !== undefined && l.labelSize !== 'small' && l.labelSize !== 'base') {
    fail(`layer "${l.id}" has a malformed "labelSize" (must be "small" or "base")`);
  }
  if (l.certainty !== undefined && !CERTAINTY_TIERS.includes(l.certainty as Certainty)) {
    fail(`layer "${l.id}" has an unknown certainty "${String(l.certainty)}" (must be one of ${CERTAINTY_TIERS.join(', ')})`);
  }

  const geometryArray = (key: string): PlatePoint[] | undefined => {
    if (l[key] === undefined) return undefined;
    if (!Array.isArray(l[key]) || !(l[key] as unknown[]).every(isPoint)) {
      fail(`layer "${l.id}" has a malformed "${key}" field`);
    }
    return l[key] as PlatePoint[];
  };
  const ringList = (key: string): PlatePoint[][] | undefined => {
    const raw = l[key];
    if (raw === undefined) return undefined;
    if (!Array.isArray(raw) || !raw.every((r) => Array.isArray(r) && r.every(isPoint))) {
      fail(`layer "${l.id}" has a malformed "${key}" field`);
    }
    return raw as PlatePoint[][];
  };
  const rings = ringList('rings');
  for (const key of ['wallM', 'columnM', 'widthM', 'spacingM'] as const) {
    if (l[key] !== undefined && !(isFiniteNumber(l[key]) && (l[key] as number) > 0)) {
      fail(`layer "${l.id}" has a malformed "${key}" (must be a number > 0)`);
    }
  }

  const layer: PlateLayer = {
    id: l.id,
    kind: l.kind as LayerKind,
    placeId: typeof l.placeId === 'string' ? l.placeId : undefined,
    claims: Array.isArray(l.claims)
      ? l.claims.filter((c: unknown): c is string => typeof c === 'string' && !!c.trim())
      : undefined,
    label: typeof l.label === 'string' && l.label.trim() ? l.label : undefined,
    legend: typeof l.legend === 'string' && l.legend.trim() ? l.legend : undefined,
    note: typeof l.note === 'string' ? l.note : undefined,
    sources: parseSources(l.sources, l.id),
    certainty: CERTAINTY_TIERS.includes(l.certainty as Certainty) ? (l.certainty as Certainty) : undefined,
    default: l.default === 'on' || l.default === 'off' ? l.default : undefined,
    style: typeof l.style === 'string' ? l.style : undefined,
    width: isFiniteNumber(l.width) ? l.width : undefined,
    shading: typeof l.shading === 'string' ? l.shading : undefined,
    rows: isFiniteNumber(l.rows) ? l.rows : undefined,
    count: isFiniteNumber(l.count) ? l.count : undefined,
    fill: typeof l.fill === 'string' && Object.hasOwn(REGION_FILL_TOKENS, l.fill) ? (l.fill as RegionFill) : undefined,
    elevation: isFiniteNumber(l.elevation) ? l.elevation : undefined,
    labelTier: l.labelTier === 1 || l.labelTier === 2 ? l.labelTier : undefined,
    labelSize: l.labelSize === 'small' || l.labelSize === 'base' ? l.labelSize : undefined,
    rings,
    path: geometryArray('path'),
    polygon: geometryArray('polygon'),
    baseline: geometryArray('baseline'),
    trace: geometryArray('trace'),
    lines: ringList('lines'),
    columns: ringList('columns'),
    solids: ringList('solids'),
    wallM: isFiniteNumber(l.wallM) ? l.wallM : undefined,
    columnM: isFiniteNumber(l.columnM) ? l.columnM : undefined,
    widthM: isFiniteNumber(l.widthM) ? l.widthM : undefined,
    spacingM: isFiniteNumber(l.spacingM) ? l.spacingM : undefined,
  };
  if (l.open !== undefined) {
    const n = rings?.length ?? 0;
    if (
      !Array.isArray(l.open) ||
      !l.open.every((i: unknown) => Number.isInteger(i) && (i as number) >= 0 && (i as number) < n)
    ) {
      fail(`layer "${l.id}" has a malformed "open" (must list indexes into its own "rings")`);
    }
    // A court is open ground INSIDE a house: every vertex within the polygon
    // or on its edge (a court often shares the house's outer wall).
    const onEdge = (p: PlatePoint, poly: PlatePoint[]) =>
      poly.some((a, k) => {
        const b = poly[(k + 1) % poly.length];
        const cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
        const within =
          Math.min(a[0], b[0]) - 1e-9 <= p[0] && p[0] <= Math.max(a[0], b[0]) + 1e-9 &&
          Math.min(a[1], b[1]) - 1e-9 <= p[1] && p[1] <= Math.max(a[1], b[1]) + 1e-9;
        return within && Math.abs(cross) <= 1e-12;
      });
    // ...and no court edge properly crossing a house edge (a concave house).
    const crosses = (a: PlatePoint, b: PlatePoint, c: PlatePoint, e: PlatePoint) => {
      const o = (p: PlatePoint, q: PlatePoint, r: PlatePoint) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
      return o(a, b, c) * o(a, b, e) < 0 && o(c, e, a) * o(c, e, b) < 0;
    };
    const edgesOf = (r: PlatePoint[]) => r.map((p, k) => [p, r[(k + 1) % r.length]] as const);
    for (const i of l.open as number[]) {
      const ring = rings![i];
      const poly = layer.polygon;
      if (
        !poly ||
        !ring.every((p) => pointInPolygon(p, poly) || onEdge(p, poly)) ||
        edgesOf(ring).some(([a, b]) => edgesOf(poly).some(([c, e]) => crosses(a, b, c, e)))
      ) {
        fail(`layer "${l.id}" open ring ${i} must lie inside the layer's own polygon`);
      }
    }
    layer.open = [...l.open];
  }

  if (l.frame !== undefined) {
    if (!Array.isArray(l.frame) || l.frame.length !== 4 || !l.frame.every(isFiniteNumber)) {
      fail(`layer "${l.id}" has a malformed "frame" (must be [x, y, w, h])`);
    }
    const frame = l.frame as [number, number, number, number];
    if (!(frame[2] > 0 && frame[3] > 0)) {
      fail(`layer "${l.id}" frame width and height must be > 0`);
    }
    const [sheetW, sheetH] = plate.size;
    if (frame[0] < 0 || frame[1] < 0 || frame[0] + frame[2] > sheetW || frame[1] + frame[3] > sheetH) {
      fail(`layer "${l.id}" frame lies outside the sheet`);
    }
    layer.frame = frame;
  }

  // A projected-window inset (see PlateLayer.insetBBox). Only meaningful on a
  // framed inset panel, and only on a sheet that has a bbox of its own to be
  // a window INTO — a window on a unit-space plate would be two coordinate
  // systems with no relation between them.
  if (l.insetBBox !== undefined) {
    if (!Array.isArray(l.insetBBox) || l.insetBBox.length !== 4 || !l.insetBBox.every(isFiniteNumber)) {
      fail(`layer "${l.id}" has a malformed "insetBBox" (must be [minLat, minLon, maxLat, maxLon])`);
    }
    if (layer.style !== 'inset' || !layer.frame) {
      fail(`layer "${l.id}" has an "insetBBox" but is not a framed inset panel`);
    }
    if (!plate.bbox) fail(`layer "${l.id}" has an "insetBBox" but the plate has no bbox`);
    const b = l.insetBBox as [number, number, number, number];
    if (!(b[2] > b[0] && b[3] > b[1])) {
      fail(`layer "${l.id}" insetBBox must have maxLat > minLat and maxLon > minLon`);
    }
    layer.insetBBox = b;
  }
  if (l.insetOf !== undefined) {
    const refs = typeof l.insetOf === 'string' ? [l.insetOf] : l.insetOf;
    if (
      !Array.isArray(refs) ||
      refs.length === 0 ||
      !refs.every((r: unknown) => typeof r === 'string' && r) ||
      new Set(refs).size !== refs.length
    ) {
      fail(`layer "${l.id}" has a malformed "insetOf" (must be a layer id or a list of distinct layer ids)`);
    }
    if (layer.frame) fail(`layer "${l.id}" cannot carry both "frame" and "insetOf"`);
    if (layer.style === 'inset') fail(`layer "${l.id}" cannot be both an inset panel and "insetOf" one`);
    layer.insetOf = [...refs];
  }
  if (l.insetOnly !== undefined) {
    if (l.insetOnly !== true) fail(`layer "${l.id}" has a malformed "insetOnly" (must be true or absent)`);
    if (!layer.insetOf) fail(`layer "${l.id}" is "insetOnly" but names no "insetOf" panel`);
    // Panel ground, not a place: a place drawn only in a panel is a key
    // group's job (featureKey[].inset), which marks it there and nowhere else.
    if (layer.placeId || layer.claims?.length) {
      fail(`layer "${l.id}" is "insetOnly" and cannot carry a "placeId" or "claims"`);
    }
    layer.insetOnly = true;
  }

  // Coordinate space is declared by the PRESENCE of a bbox, not by kind: a
  // plate that carries a bbox projects lat/lon; a plate with none stays 0..1.
  // A framed inset is the exception: its polygon/path are unit coordinates
  // inside the sheet-pixel frame, never lat/lon.
  if (layer.style === 'inset' && layer.frame) {
    assertPointsInUnitRange(layer);
  } else if (plate.bbox) {
    assertPointsInBBox(layer, plate.bbox);
  } else {
    assertPointsInUnitRange(layer);
  }
  return layer;
}

// Mirrors validate_plate's own leniency on a band: only `id` (non-empty,
// unique) is checked. The rest of a band's fields (title, greek, lines,
// summary, ring) are NOT type-validated by the Python validator either, so
// this deliberately doesn't invent stricter checks the pipeline side
// doesn't enforce — two implementations of one contract must not drift.
function parseBands(raw: unknown, plateLabel: string): PlateBand[] {
  if (!Array.isArray(raw) || raw.length === 0) fail(`${plateLabel}: bands must be a non-empty list`);
  const seen = new Set<string>();
  return (raw as unknown[]).map((b, i) => {
    if (!b || typeof b !== 'object') fail(`${plateLabel}: bands[${i}] must be an object`);
    const band = b as Record<string, unknown>;
    if (typeof band.id !== 'string' || !band.id) fail(`${plateLabel}: bands[${i}].id must be a non-empty string`);
    if (seen.has(band.id)) fail(`${plateLabel}: duplicate band id "${band.id}"`);
    seen.add(band.id);
    return band as unknown as PlateBand;
  });
}

// Validates + narrows an already-JSON.parsed plate payload (an
// apparatus/plates/<id>.json file). No file I/O — callers do the reading.
// Throws a distinct, named Error for each malformed-input class documented
// in docs/APPARATUS-SCHEMAS.md's plates/<id>.json section.
//
// Mirrors pipeline/homer_pipeline/apparatus_places.py's validate_plate
// exactly on the point that matters (gap 1, found by a cartography lane): a
// `geographic` plate must carry `bbox` and `layers` (it projects lat/lon
// through shared/lib/geo.ts, so it has to declare the extent it projects
// into); a `schematic` plate carries neither requirement — demanding a bbox
// of it would be demanding a coordinate for something that has none — but
// must declare at least one of `bands` (concentric rings, e.g. the Shield
// of Achilles) or `layers` (unit [u, v] coordinates, e.g. the Trojan plain
// as the poem lays it out). A schematic plate MAY still carry a `bbox`
// (not forbidden, just not required); when present it is validated like
// any other bbox.
export function parsePlate(data: unknown): Plate {
  if (!data || typeof data !== 'object') fail('plate data must be an object');
  const d = data as Record<string, unknown>;

  if (typeof d.id !== 'string' || !d.id) fail('missing id');
  if (typeof d.title !== 'string' || !d.title) fail('missing title');
  if (d.kind !== 'geographic' && d.kind !== 'schematic') fail(`unknown plate kind "${String(d.kind)}"`);
  // Finding 3 (schema drift, 2026-07-28): must be non-empty AFTER
  // trimming, matching apparatus_places.py's validate_plate
  // (`doc["status"].strip()`) — a whitespace-only status used to pass.
  if (typeof d.status !== 'string' || !d.status.trim()) fail('missing status');
  const kind = d.kind as PlateKind;

  let bbox: [number, number, number, number] | undefined;
  if (d.bbox !== undefined) {
    if (!Array.isArray(d.bbox) || d.bbox.length !== 4 || !d.bbox.every(isFiniteNumber)) {
      fail('malformed bbox');
    }
    bbox = d.bbox as [number, number, number, number];
    if (bbox[0] >= bbox[2] || bbox[1] >= bbox[3]) fail('bbox is degenerate (min >= max)');
  } else if (kind === 'geographic') {
    fail('missing bbox');
  }

  // Finding 3 (schema drift, 2026-07-28): must be two POSITIVE numbers,
  // matching apparatus_places.py's validate_plate (`v > 0 for v in size`)
  // — zero/negative used to pass here (a plate that draws onto a
  // zero-area or mirrored canvas).
  if (!Array.isArray(d.size) || d.size.length !== 2 || !d.size.every((n) => isFiniteNumber(n) && n > 0)) {
    fail('size must be two positive numbers');
  }
  const size = d.size as [number, number];

  if (d.ground !== undefined && d.ground !== 'land' && d.ground !== 'sea') {
    fail(`unknown ground "${String(d.ground)}" (must be "land" or "sea")`);
  }
  const ground = d.ground as PlateGround | undefined;

  // See Plate.pxPerMetre / Plate.north. Both are claims a reader will measure
  // the sheet against — a bar scale and a bearing — so a malformed one is
  // rejected rather than coerced away: a zero or negative scale would draw a
  // bar of nonsense, and a blank caption would draw an arrow that says nothing
  // about which north it points to.
  if (d.pxPerMetre !== undefined && !(isFiniteNumber(d.pxPerMetre) && d.pxPerMetre > 0)) {
    fail('pxPerMetre must be a number > 0');
  }
  if (d.north !== undefined && (typeof d.north !== 'string' || !d.north.trim())) {
    fail('north must be a non-empty string (the caption under the arrow)');
  }
  if (d.rotationDeg !== undefined && !isFiniteNumber(d.rotationDeg)) {
    fail('rotationDeg must be a finite number');
  }
  if (d.marginRight !== undefined && !(isFiniteNumber(d.marginRight) && d.marginRight >= 0)) {
    fail('marginRight must be a number >= 0');
  }
  // Finding F4 (stage 6 review, 2026-09-03): `frameWidth = width -
  // marginRight` (renderPlate) goes negative once marginRight reaches the
  // sheet's own width, and the map frame projects off-canvas. Reject at
  // parse rather than let it through to a negative viewport.
  if (d.marginRight !== undefined && (d.marginRight as number) >= size[0]) {
    fail('marginRight must be less than size[0] (it would leave no map frame)');
  }
  if (d.groundOpacity !== undefined && !(isFiniteNumber(d.groundOpacity) && d.groundOpacity > 0 && d.groundOpacity <= 1)) {
    fail('groundOpacity must be a number in (0, 1]');
  }

  if (kind === 'geographic' && d.layers === undefined) fail('missing layers');
  if (d.layers !== undefined && !Array.isArray(d.layers)) fail('layers must be an array');
  if (kind === 'schematic' && d.bands === undefined && d.layers === undefined) {
    fail('a schematic plate must declare bands or layers');
  }

  const layers = Array.isArray(d.layers)
    ? (d.layers as unknown[]).map((raw) => parseLayer(raw, { kind, bbox, size }))
    : [];

  // Finding 6 (2026-07-28): duplicate layer ids defeat seed isolation —
  // deriveSeed salts per-layer randomness solely by id (see its own
  // comment), so two layers sharing an id draw byte-identical
  // hachure. Message shape matches the Python validator's
  // (`plate <id>: duplicate layer id 'x'`) — a parallel lane adds the
  // same rule to apparatus_places.py's validate_plate.
  const seenLayerIds = new Set<string>();
  for (const layer of layers) {
    if (seenLayerIds.has(layer.id)) {
      throw new Error(`plate ${d.id}: duplicate layer id '${layer.id}'`);
    }
    seenLayerIds.add(layer.id);
  }
  // A panel copy's feature id (insetCopyId) must not be some other layer's
  // own id, or two drawings would answer to one id.
  const seenIds = new Set(seenLayerIds);
  for (const layer of layers) {
    for (const [i, panel] of (layer.insetOf ?? []).entries()) {
      const copyId = insetCopyId(layer.id, panel, i);
      if (seenIds.has(copyId)) {
        throw new Error(`plate ${d.id}: id '${copyId}' of the panel copy of layer '${layer.id}' is already taken`);
      }
      seenIds.add(copyId);
    }
  }

  // Finding 3 (schema drift, 2026-07-28): seed is required whenever any
  // layer's `style` selects a stochastic primitive — see STOCHASTIC_STYLES in
  // apparatus_places.py, which this mirrors: the check is on the `style`
  // field's value, not the layer `kind`. Without a seed, hachure() derives
  // from `plate.seed ?? 0` (see deriveSeed) — silently drawing from seed 0
  // rather than failing honestly. `stipple` is still listed on both sides
  // although the primitive is gone (2026-07-29, replaced by the blurred
  // `approximate` band): the rule is about a style value that once implied
  // randomness, and demanding a seed for it costs a plate nothing.
  const needsSeed = layers.some((l) => l.style === 'stipple' || l.style === 'hachure');
  if (needsSeed && !isFiniteNumber(d.seed)) {
    fail('seed is required when a layer uses a stochastic style (stipple/hachure)');
  }

  // The panels a projected-window inset can be hung off (PlateLayer.insetBBox).
  // Resolved once here because both `insetOf` and `featureKey[].inset` name one
  // and neither can be checked while a single layer is being parsed.
  const insetPanelIds = new Set(layers.filter((l) => l.insetBBox && l.frame).map((l) => l.id));
  for (const l of layers) {
    for (const ref of l.insetOf ?? []) {
      if (!insetPanelIds.has(ref)) {
        fail(`layer "${l.id}" insetOf '${ref}' is not a framed inset panel with an insetBBox`);
      }
    }
  }

  const bands = d.bands !== undefined ? parseBands(d.bands, d.id) : undefined;

  let sceneKey: PlateSceneKey[] | undefined;
  if (d.sceneKey !== undefined) {
    if (!Array.isArray(d.sceneKey)) fail('sceneKey must be an array');
    const layerIds = new Set(layers.map((l) => l.id));
    sceneKey = (d.sceneKey as unknown[]).map((raw, i) => {
      if (!raw || typeof raw !== 'object') fail(`sceneKey[${i}] must be an object`);
      const row = raw as Record<string, unknown>;
      if (typeof row.letter !== 'string' || row.letter.length < 1 || row.letter.length > 2) {
        fail(`sceneKey[${i}].letter must be 1 or 2 characters`);
      }
      if (typeof row.title !== 'string' || !row.title.trim()) {
        fail(`sceneKey[${i}].title must be a non-empty string`);
      }
      if (typeof row.ref !== 'string' || !row.ref.trim()) {
        fail(`sceneKey[${i}].ref must be a non-empty string`);
      }
      if (typeof row.layerId !== 'string' || !row.layerId) {
        fail(`sceneKey[${i}].layerId must be a non-empty string`);
      }
      if (!layerIds.has(row.layerId)) {
        fail(`sceneKey[${i}].layerId '${row.layerId}' is not a layer of this plate`);
      }
      return {
        letter: row.letter,
        title: row.title,
        ref: row.ref,
        layerId: row.layerId,
      };
    });
  }

  let featureKey: PlateFeatureKeyGroup[] | undefined;
  if (d.featureKey !== undefined) {
    if (!Array.isArray(d.featureKey)) fail('featureKey must be an array');
    const layerIds = new Set(layers.map((l) => l.id));
    const seenKeyIds = new Set<string>();
    featureKey = (d.featureKey as unknown[]).map((raw, gi) => {
      if (!raw || typeof raw !== 'object') fail(`featureKey[${gi}] must be an object`);
      const group = raw as Record<string, unknown>;
      if (typeof group.title !== 'string' || !group.title.trim()) {
        fail(`featureKey[${gi}].title must be a non-empty string`);
      }
      if (group.items !== undefined && !Array.isArray(group.items)) {
        fail(`featureKey[${gi}].items must be an array`);
      }
      const items = ((group.items as unknown[]) ?? []).map((itemRaw, ii) => {
        if (!itemRaw || typeof itemRaw !== 'object') fail(`featureKey[${gi}].items[${ii}] must be an object`);
        const item = itemRaw as Record<string, unknown>;
        const placeId = typeof item.placeId === 'string' && item.placeId ? item.placeId : undefined;
        const layerId = typeof item.layerId === 'string' && item.layerId ? item.layerId : undefined;
        if (!!placeId === !!layerId) {
          fail(`featureKey[${gi}].items[${ii}] must name exactly one of placeId/layerId`);
        }
        if (layerId && !layerIds.has(layerId)) {
          fail(`featureKey[${gi}].items[${ii}].layerId '${layerId}' is not a layer of this plate`);
        }
        const id = placeId ?? layerId!;
        if (seenKeyIds.has(id)) fail(`featureKey[${gi}].items[${ii}] id '${id}' appears twice`);
        seenKeyIds.add(id);
        if (item.label !== undefined && typeof item.label !== 'string') {
          fail(`featureKey[${gi}].items[${ii}].label must be a string`);
        }
        const parsed: PlateFeatureKeyItem = {};
        if (placeId) parsed.placeId = placeId;
        if (layerId) parsed.layerId = layerId;
        if (typeof item.label === 'string') parsed.label = item.label;
        return parsed;
      });
      const inset = typeof group.inset === 'string' && group.inset ? group.inset : undefined;
      if (group.inset !== undefined && !inset) {
        fail(`featureKey[${gi}].inset must be a layer id`);
      }
      if (inset && !insetPanelIds.has(inset)) {
        fail(`featureKey[${gi}].inset '${inset}' is not a framed inset panel with an insetBBox`);
      }
      return inset ? { title: group.title as string, items, inset } : { title: group.title as string, items };
    });
  }

  let suppressLayerLabels: string[] | undefined;
  if (d.suppressLayerLabels !== undefined) {
    if (!Array.isArray(d.suppressLayerLabels)) fail('suppressLayerLabels must be an array');
    const layerIds = new Set(layers.map((l) => l.id));
    suppressLayerLabels = (d.suppressLayerLabels as unknown[]).map((raw, i) => {
      if (typeof raw !== 'string' || !raw) {
        fail(`suppressLayerLabels[${i}] must be a non-empty string`);
      }
      if (!layerIds.has(raw as string)) {
        fail(`suppressLayerLabels[${i}] '${raw}' is not a layer of this plate`);
      }
      return raw as string;
    });
  }

  let layerGroups: PlateLayerGroup[] | undefined;
  if (d.layerGroups !== undefined) {
    if (!Array.isArray(d.layerGroups)) fail('layerGroups must be an array');
    const layerIds = new Set(layers.map((l) => l.id));
    const seenGroupIds = new Set<string>();
    const groupedLayerIds = new Set<string>();
    const idList = (raw: unknown, where: string): string[] => {
      if (!Array.isArray(raw)) fail(`${where} must be an array`);
      return (raw as unknown[]).map((v, i) => {
        if (typeof v !== 'string' || !v) fail(`${where}[${i}] must be a non-empty string`);
        return v as string;
      });
    };
    layerGroups = (d.layerGroups as unknown[]).map((raw, gi) => {
      if (!raw || typeof raw !== 'object') fail(`layerGroups[${gi}] must be an object`);
      const g = raw as Record<string, unknown>;
      if (typeof g.id !== 'string' || !g.id) fail(`layerGroups[${gi}].id must be a non-empty string`);
      if (seenGroupIds.has(g.id as string)) fail(`layerGroups[${gi}].id '${g.id}' appears twice`);
      seenGroupIds.add(g.id as string);
      if (typeof g.title !== 'string' || !g.title.trim()) fail(`layerGroups[${gi}].title must be a non-empty string`);
      if (g.default !== undefined && g.default !== 'on' && g.default !== 'off') {
        fail(`layerGroups[${gi}].default must be 'on' or 'off'`);
      }
      const placeIds = idList(g.placeIds ?? [], `layerGroups[${gi}].placeIds`);
      const groupLayerIds = idList(g.layerIds ?? [], `layerGroups[${gi}].layerIds`);
      for (const id of groupLayerIds) {
        if (!layerIds.has(id)) fail(`layerGroups[${gi}].layerIds '${id}' is not a layer of this plate`);
        if (groupedLayerIds.has(id)) fail(`layerGroups[${gi}].layerIds '${id}' is already in another group`);
        groupedLayerIds.add(id);
      }
      return {
        id: g.id as string,
        title: g.title as string,
        ...(g.default !== undefined ? { default: g.default as 'on' | 'off' } : {}),
        placeIds,
        layerIds: groupLayerIds,
      };
    });
  }

  return {
    id: d.id,
    title: d.title,
    kind,
    status: d.status,
    seed: isFiniteNumber(d.seed) ? d.seed : undefined,
    bbox,
    size,
    ground,
    pxPerMetre: isFiniteNumber(d.pxPerMetre) ? d.pxPerMetre : undefined,
    north: typeof d.north === 'string' && d.north.trim() ? d.north : undefined,
    rotationDeg: isFiniteNumber(d.rotationDeg) ? d.rotationDeg : undefined,
    marginRight: isFiniteNumber(d.marginRight) ? d.marginRight : undefined,
    groundOpacity: isFiniteNumber(d.groundOpacity) ? d.groundOpacity : undefined,
    layers,
    bands,
    sceneKey,
    featureKey,
    suppressLayerLabels,
    layerGroups,
  };
}

// ── Seeded PRNG (mulberry32) ────────────────────────────────────────────
// ~5 lines, no dependency, deterministic: same seed -> same stream, forever.
// Never Math.random(). Used ONLY by the stochastic "hand-drawn" primitives
// (hachure) — every other primitive is purely geometric.

function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return function next(): number {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Combines the plate's own seed with a per-layer salt (FNV-1a over the
// layer id) so different layers on the same plate don't draw identical
// hachure patterns, while staying fully deterministic.
function fnv1a(str: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

function deriveSeed(seed: number, salt: string): number {
  return (seed ^ fnv1a(salt)) >>> 0;
}

// ── Small helpers (own copies — see report: scenemap.ts's escapeXml/round1 are private) ──

function escapeXml(s: string): string {
  return s
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&apos;');
}

function round1(n: number): number {
  return Math.round(n * 10) / 10;
}

// Mirrors shield.ts's safeIdFragment exactly (own copy — same posture as
// escapeXml/round1 above): `idPrefix` is caller-supplied and interpolated
// directly into an SVG element id, which has no attribute-value quoting to
// escape into (escapeXml would not help), so it is sanitized to a safe
// character set instead (2026-07-28, finding 8).
function safeIdFragment(s: string): string {
  const safe = s.replace(/[^a-zA-Z0-9_-]/g, '-');
  return safe || 'plate';
}


// ── Draw primitives — the source of the "illustrated" look ─────────────
// Pure functions, pixel-space in, SVG path `d` string out. hachure
// take a `seed` and derive ALL randomness from it (mulberry32); the rest are
// purely geometric (no stochastic element, so no seed parameter).

export interface HachureOptions {
  seed: number;
  spacing?: number; // px between successive stroke lines, stepped along the ridge axis
  angleDeg?: number; // override for the downhill (stroke) direction; default: computed from the polygon's own shape (see below)
  weight?: number; // ink-stroke width at a stroke's fattest point, px
  jitter?: number; // px of positional wobble, for a hand-drawn feel
}

// The polygon's principal (long) axis angle, via a closed-form 2x2 PCA
// (eigen-decomposition of the vertex covariance matrix). Real cartographic
// hachures run DOWNHILL, perpendicular to the contour/ridge line; lacking
// real elevation data (a later, cartography-phase input), this module's
// standing assumption is that a hand-authored relief polygon's own long
// axis approximates its ridge line, so strokes are drawn perpendicular to
// it, spaced out along it — a reasonable placeholder reading, not a claimed
// survey. `angleDeg` lets a caller override this once real ridge data
// exists.
function principalAxisAngle(polygon: PlatePoint[]): number {
  const n = polygon.length;
  let cx = 0;
  let cy = 0;
  for (const [x, y] of polygon) {
    cx += x;
    cy += y;
  }
  cx /= n;
  cy /= n;
  let sxx = 0;
  let syy = 0;
  let sxy = 0;
  for (const [x, y] of polygon) {
    const dx = x - cx;
    const dy = y - cy;
    sxx += dx * dx;
    syy += dy * dy;
    sxy += dx * dy;
  }
  return 0.5 * Math.atan2(2 * sxy, sxx - syy);
}

// One tapered "ink stroke" — a thin filled lens, fat at the middle and
// pointed at both ends (the classic engraver's trick for a variable-weight
// line without CSS variable-width strokes) — running from parameter t0 to
// t1 along `dir` from `p0`, at most `halfWidth` px wide, with per-sample
// jitter for an organic edge.
function inkStrokePath(p0: PlatePoint, dir: PlatePoint, nrm: PlatePoint, t0: number, t1: number, halfWidth: number, rand: () => number): string {
  const samples = 4;
  const top: [number, number][] = [];
  const bot: [number, number][] = [];
  for (let i = 0; i <= samples; i++) {
    const u = i / samples;
    const t = t0 + (t1 - t0) * u;
    const w = halfWidth * Math.sin(Math.PI * u) * (0.85 + rand() * 0.3);
    const bx = p0[0] + dir[0] * t;
    const by = p0[1] + dir[1] * t;
    top.push([bx + nrm[0] * w, by + nrm[1] * w]);
    bot.push([bx - nrm[0] * w, by - nrm[1] * w]);
  }
  return pathD([...top, ...bot.reverse()], true);
}

// Cartographic hill-shading: strokes run downhill (perpendicular to the
// polygon's long/ridge axis), spaced out along that ridge, clipped to
// `polygon` (a simple, possibly non-convex, closed ring of pixel points —
// closing edge implied). Density and stroke weight both peak at the ridge
// (the polygon's own centre line) and fall off toward its flanks — "density
// carries steepness," standing in for real slope data per the module
// comment above. Each stroke is a tapered ink shape (see inkStrokePath),
// not a uniform-width line, so the shading reads as a landform rather than
// a texture swatch. Returns a single filled `d` string (fill-rule
// nonzero — every stroke is its own small closed lens).
export function hachure(polygon: PlatePoint[], opts: HachureOptions): string {
  if (polygon.length < 3) return '';
  const spacing = opts.spacing ?? 7;
  const angleRad = opts.angleDeg !== undefined ? (opts.angleDeg * Math.PI) / 180 : principalAxisAngle(polygon) + Math.PI / 2;
  const baseHalfWidth = (opts.weight ?? 1.6) / 2;
  const jitter = opts.jitter ?? 1.2;
  const rand = mulberry32(opts.seed);

  const dir: PlatePoint = [Math.cos(angleRad), Math.sin(angleRad)];
  const nrm: PlatePoint = [-Math.sin(angleRad), Math.cos(angleRad)];

  const cx = polygon.reduce((s, p) => s + p[0], 0) / polygon.length;
  const cy = polygon.reduce((s, p) => s + p[1], 0) / polygon.length;

  // Range of the polygon's projection onto the normal axis (the ridge
  // axis), so the family of parallel stroke-lines fully covers the shape.
  let minK = Infinity;
  let maxK = -Infinity;
  for (const [x, y] of polygon) {
    const k = (x - cx) * nrm[0] + (y - cy) * nrm[1];
    if (k < minK) minK = k;
    if (k > maxK) maxK = k;
  }
  const maxAbsK = Math.max(Math.abs(minK), Math.abs(maxK), 1e-6);

  const parts: string[] = [];
  const edges: [PlatePoint, PlatePoint][] = polygon.map((p, i) => [p, polygon[(i + 1) % polygon.length]]);

  for (let k = minK; k <= maxK; k += spacing) {
    const ridgeFactor = Math.abs(k) / maxAbsK; // 0 at the ridge, 1 at the flank
    if (rand() < ridgeFactor * 0.55) continue; // density falls off toward the flank

    const p0: PlatePoint = [cx + nrm[0] * k, cy + nrm[1] * k];
    const ts: number[] = [];
    for (const [a, b] of edges) {
      const ex = b[0] - a[0];
      const ey = b[1] - a[1];
      const denom = dir[0] * ey - dir[1] * ex;
      if (Math.abs(denom) < 1e-12) continue; // parallel to this edge
      const t = ((a[0] - p0[0]) * ey - (a[1] - p0[1]) * ex) / denom;
      const s = ((a[0] - p0[0]) * dir[1] - (a[1] - p0[1]) * dir[0]) / denom;
      if (s >= 0 && s <= 1) ts.push(t);
    }
    ts.sort((a, b) => a - b);
    for (let i = 0; i + 1 < ts.length; i += 2) {
      const spanLen = ts[i + 1] - ts[i];
      // Strokes fall short of the polygon boundary — more so toward the
      // flank — rather than running flush to the edge: "thin out toward
      // the edges of the polygon."
      const trim = spanLen * (0.08 + ridgeFactor * 0.24);
      const t0 = ts[i] + trim + (rand() - 0.5) * jitter * 0.4;
      const t1 = ts[i + 1] - trim + (rand() - 0.5) * jitter * 0.4;
      if (t1 - t0 < 1) continue;
      const halfWidth = baseHalfWidth * (1 - ridgeFactor * 0.65) * (0.7 + rand() * 0.6);
      parts.push(inkStrokePath(p0, dir, nrm, t0, t1, halfWidth, rand));
    }
  }
  return parts.join(' ');
}

export interface WaterlineOptions {
  seed: number;
  /** Cumulative px offsets from the shore, closest line first. Default: Huffman's growing-gap sequence (2 / 2.6 / 3.4 / 4.4 — each gap ~1.3x the last). */
  offsets?: number[];
  /** Per-line stroke weight, px, matching `offsets` by index (must be the same length). */
  weights?: number[];
  /** Per-line stroke opacity, matching `offsets` by index (must be the same length). */
  opacities?: number[];
  /** px of positional wobble per vertex, for a hand-drawn feel. Kept small: the growing gaps themselves read as organic (Huffman's point), jitter is a light finish, not the mechanism. */
  jitter?: number;
}

export interface WaterlineStroke {
  d: string;
  width: number;
  opacity: number;
}

// Huffman, "On Waterlines: Arguments for their Employment, Advice on their
// Generation," Cartographic Perspectives 66 (2010): 23-30. Each successive
// gap should grow by roughly 1.3x (monospaced gaps read as stylised;
// growing gaps read as waves compressing toward the shore); the shore-to-
// first-line gap is the variable that matters most; lines are confined to a
// narrow band near the coast, not filled across the whole basin.
const DEFAULT_WATERLINE_OFFSETS = [2, 2.6, 3.4, 4.4];
const DEFAULT_WATERLINE_WEIGHTS = [0.55, 0.42, 0.3, 0.2];
const DEFAULT_WATERLINE_OPACITIES = [0.85, 0.65, 0.48, 0.32];

// Whole-ring winding side, the same shoelace-style pseudo-area trick
// wallGlyph uses for its tick side (see that function's own comment): the
// open polyline is treated as if closed so ONE consistent side is chosen
// for the whole ring, rather than flipping per vertex. wallGlyph's ticks
// face the ring's enclosed (inland) side; waterlines face the opposite
// (seaward) side, so this is that same sign, negated.
function ringSeaSide(ring: [number, number][]): 1 | -1 {
  let signedArea = 0;
  for (let i = 0; i + 1 < ring.length; i++) {
    signedArea += ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1];
  }
  return signedArea >= 0 ? -1 : 1;
}

// Offsets one ring perpendicular to itself by `dist` px on `side`. Each
// vertex's normal is the (normalized) average of its two adjacent edge
// normals — a simple polyline offset, not a full polygon-offset algorithm,
// so tight concavities CAN self-intersect (accepted per this module's
// standing "hand-drawn, not survey-grade" posture — see the file header).
// Consecutive duplicate points are dropped first (degenerate edges); if
// fewer than 2 usable points remain, returns undefined rather than emitting
// a garbage/zero-length path.
function offsetRing(
  ring: [number, number][],
  dist: number,
  side: 1 | -1,
  rand: () => number,
  jitter: number,
): [number, number][] | undefined {
  const pts: [number, number][] = [];
  for (const p of ring) {
    const last = pts[pts.length - 1];
    if (!last || Math.hypot(p[0] - last[0], p[1] - last[1]) > 1e-6) pts.push(p);
  }
  if (pts.length < 2) return undefined;

  const edgeNormals: [number, number][] = [];
  for (let i = 0; i + 1 < pts.length; i++) {
    const [x1, y1] = pts[i];
    const [x2, y2] = pts[i + 1];
    const dx = x2 - x1;
    const dy = y2 - y1;
    const len = Math.hypot(dx, dy);
    edgeNormals.push([-dy / len, dx / len]);
  }

  const out: [number, number][] = [];
  for (let i = 0; i < pts.length; i++) {
    let nx: number;
    let ny: number;
    if (i === 0) {
      [nx, ny] = edgeNormals[0];
    } else if (i === pts.length - 1) {
      [nx, ny] = edgeNormals[edgeNormals.length - 1];
    } else {
      const [n1x, n1y] = edgeNormals[i - 1];
      const [n2x, n2y] = edgeNormals[i];
      let ax = n1x + n2x;
      let ay = n1y + n2y;
      const alen = Math.hypot(ax, ay);
      // Adjacent edges facing opposite ways (a sharp cusp) average to
      // ~[0,0] — fall back to the incoming edge's own normal rather than an
      // undefined direction.
      if (alen < 1e-9) {
        ax = n1x;
        ay = n1y;
      } else {
        ax /= alen;
        ay /= alen;
      }
      nx = ax;
      ny = ay;
    }
    const wobble = 1 + (rand() - 0.5) * jitter;
    out.push([pts[i][0] + nx * dist * side * wobble, pts[i][1] + ny * dist * side * wobble]);
  }
  return out;
}

// Concentric waterlines echoing `rings` (already-projected coast rings, same
// pixel-space convention as hachure's inputs), per Huffman 2010:
// several lines at growing cumulative offsets from the shore, each thinner
// and fainter than the last. A ring that degenerates at a given offset (see
// offsetRing) simply contributes nothing to that line; a line with no
// surviving ring contributes nothing to the result, rather than an
// empty/garbage stroke. NEVER call this for a river layer — waves do not
// start in midstream and push out (Huffman); renderLayer enforces this
// structurally by only reaching this function from the 'coast' case.
export function waterlines(rings: [number, number][][], opts: WaterlineOptions): WaterlineStroke[] {
  const offsets = opts.offsets ?? DEFAULT_WATERLINE_OFFSETS;
  const weights = opts.weights ?? DEFAULT_WATERLINE_WEIGHTS;
  const opacities = opts.opacities ?? DEFAULT_WATERLINE_OPACITIES;
  if (offsets.length !== weights.length || offsets.length !== opacities.length) {
    fail('waterlines: offsets/weights/opacities must have equal length');
  }
  const jitter = opts.jitter ?? 0.06;
  const rand = mulberry32(opts.seed);
  const sides = rings.map(ringSeaSide);

  const strokes: WaterlineStroke[] = [];
  for (let i = 0; i < offsets.length; i++) {
    const dParts: string[] = [];
    for (let r = 0; r < rings.length; r++) {
      const offset = offsetRing(rings[r], offsets[i], sides[r], rand, jitter);
      if (!offset) continue;
      dParts.push(pathD(offset, false));
    }
    if (dParts.length === 0) continue;
    strokes.push({ d: dParts.join(' '), width: weights[i], opacity: opacities[i] });
  }
  return strokes;
}

export interface ShipRowOptions {
  seed: number;
  /**
   * `'light'` draws each hull at SHIP_LIGHT_SCALE of the default length
   * (shipcomp option 1, 2026-09-02: "the ships are still too big and too
   * ugly and obtrusive"). Only the drawn hull shrinks — the per-ship slot
   * and the perpendicular rank spacing are computed from the UNSCALED
   * half-length, exactly as the default style, so a smaller glyph in the
   * same slot reads as an open texture rather than a denser one, and every
   * position/extent invariant (shore distance, wall-landward-of-ranks,
   * shipRowExtent's reserved box) holds unchanged for either style. The
   * renderer (case 'shipRow' in renderLayer) pairs this with an outline
   * instead of a solid fill.
   */
  style?: 'light';
}

// Hull length as a fraction of the default when `style: "light"` — see
// ShipRowOptions.style.
const SHIP_LIGHT_SCALE = 0.6;
// Hulls drawn per rank when `style: "light"` (down from the default 8) —
// see ShipRowOptions.style.
const SHIP_LIGHT_MAX_PER_RANK = 6;

// Small stylized beached-ship glyphs — a curved hull with a raised, kicked
// prow, plus a mast — spaced along `baseline`, stacked in `rows` ranks
// offset perpendicular to it. Returns a single filled `d` string (every
// hull/mast is its own small closed shape).
//
// RE-CUT 2026-08-13 (schematic-camp comp). The first version jittered each
// ship's position along the baseline by up to a third of its own slot, gave
// every rank its own randomised offset, and varied hull length by ±22%. At
// sheet size that read as "a uniform scribble in irregular rows" — the marks
// were too alike to tell apart and too unaligned to read as ranks, which is
// the worst of both. It also breaks docs/TROAD-CARTOGRAPHY.md's aesthetic
// rule outright ("no faux-antique effects, no hand-drawn wobble"). Three
// changes, and every one of them is a claim the poem makes:
//
//   - POSITION IS REGULAR. Ships sit on their slot centres. Nothing wobbles.
//   - RANKS ARE STAGGERED BY HALF A SLOT, alternating. That is προκρόσσας
//     (Il. 14.35) — drawn up in echelon, not in a grid — and it is what lets
//     three ranks 1.25 hull-lengths apart read as three ranks rather than as
//     one thicket.
//   - RANKS RECEDE. This sheet takes Pope's oblique viewpoint (sea at the
//     bottom, Troy at the top), so the rank furthest UP the sheet is the
//     furthest away; each successive rank draws ~9% larger toward the
//     viewer. Depth is drawn, not implied.
//
// The seed still varies hull length, by ±7% rather than ±22%: real ships
// differ, and a stamped repeat is its own kind of lie. It is the only
// randomness left in the glyph.
const SHIP_RANK_GAP = 1.55; // in hull half-lengths
const SHIP_RANK_DEPTH = 0.06; // per-rank size gain toward the viewer
export function shipRow(baseline: [PlatePoint, PlatePoint], rows: number, count: number, opts: ShipRowOptions): string {
  const [[x1, y1], [x2, y2]] = baseline;
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy);
  if (len < 1e-9 || rows < 1 || count < 1) return '';
  const ux = dx / len;
  const uy = dy / len;
  const nx = -uy;
  const ny = ux;
  const rand = mulberry32(opts.seed);

  const slotWidth = len / count;
  // The cap stops a sparse baseline (two ships across a legend swatch) drawing
  // absurdly long hulls. Raised 18 → 32 with the re-cut: at 18 it was BINDING
  // on the Trojan-plain camp rows, which meant a named inset drawing the same
  // ships at 1.55x got hulls of exactly the same size as the main sheet — an
  // enlargement that enlarged nothing. It now binds only where it was meant to.
  const baseHalfLen = Math.min(slotWidth, 32) * 0.46;
  const rankSpacing = baseHalfLen * SHIP_RANK_GAP;
  // `style: "light"` shrinks only the drawn hull (below), never slot
  // positions or rankSpacing — see ShipRowOptions.style.
  const isLight = opts.style === 'light';
  const hullHalfLen = isLight ? baseHalfLen * SHIP_LIGHT_SCALE : baseHalfLen;
  // Six per rank, not eight (shipcomp option 1): drawn as a THINNING of the
  // same `count`-slot grid, not a smaller `count` — reducing `count` itself
  // widens slotWidth, which widens baseHalfLen/rankSpacing above and pushes
  // the seaward rank toward (and in one station, into) the sea. Skipping
  // slots keeps every rank exactly where the default style puts it and
  // reads as WIDER along-baseline spacing purely because fewer hulls sit on
  // the same grid — which is the "texture, not objects" effect asked for.
  const drawCount = isLight ? Math.min(count, SHIP_LIGHT_MAX_PER_RANK) : count;

  // A hull is authored in local (u = along the ship, v = across it) space,
  // then mapped into world space via the same affine frame (dir, nrm) used
  // everywhere else in this module. Quadratic Bezier control points are
  // affine-invariant, so the curves stay exact after the transform.
  const toWorld = (bx: number, by: number, u: number, v: number): [number, number] => [
    round1(bx + ux * u + nx * v),
    round1(by + uy * u + ny * v),
  ];

  const parts: string[] = [];
  for (let r = 0; r < rows; r++) {
    // Rank 0 is the landward rank — the first hauled, τὰς γὰρ πρώτας πεδίον
    // δὲ εἴρυσαν (Il. 14.31-32) — and on this viewpoint it is the furthest
    // away, so it is also the smallest.
    const rankOffset = r * rankSpacing;
    const stagger = (r % 2) * slotWidth * 0.5;
    const rankScale = 1 + r * SHIP_RANK_DEPTH;
    for (let d = 0; d < drawCount; d++) {
      // Evenly-spaced slot indices out of the full `count`-slot grid
      // (identity when drawCount === count, the default-style case).
      const i = drawCount > 1 ? Math.round((d * (count - 1)) / (drawCount - 1)) : Math.floor((count - 1) / 2);
      const along = slotWidth * (i + 0.5) + stagger;
      if (along > len) continue; // the staggered rank's last slot falls off the end of the line
      const bx = x1 + ux * along + nx * rankOffset;
      const by = y1 + uy * along + ny * rankOffset;

      const L = hullHalfLen * rankScale * (0.93 + rand() * 0.14);
      // A long, shallow crescent: hull about four and a half times its own
      // depth, prow swept up, stern a little higher still — the aphlaston.
      // Tuned at 3x on a crop, twice: too fat and it is a leaf, too deep and
      // it is a hook.
      const W = L * 0.22;
      const prowLift = W * 1.36;
      const prowKick = L * 0.12;
      const sternRise = W * 1.64;

      const A = toWorld(bx, by, -L, 0); // stern base
      const Cctrl = toWorld(bx, by, 0, W * 1.36); // belly bulge control
      const C = toWorld(bx, by, L * 0.78, 0); // bow base
      const D = toWorld(bx, by, L + prowKick, -prowLift); // raised, kicked prow tip
      const Ectrl = toWorld(bx, by, 0, -W * 0.6); // sheer-line control
      const E = toWorld(bx, by, -L * 1.05, -sternRise); // stern top, the curled aphlaston

      parts.push(`M ${A[0]} ${A[1]} Q ${Cctrl[0]} ${Cctrl[1]} ${C[0]} ${C[1]} L ${D[0]} ${D[1]} Q ${Ectrl[0]} ${Ectrl[1]} ${E[0]} ${E[1]} Z`);

      // NO MAST (2026-08-13). The glyph carried a standing mast, and a beached
      // ship has none: coming into moorings they furl the sail, stow it, and
      // lower the mast into the mast-crutch — ἱστὸν δ' ἱστοδόκῃ πέλασαν
      // προτόνοισιν ὑφέντες (Il. 1.433-35), before the stern-cables go ashore
      // (1.436). It was also the mark that failed worst at magnification: a
      // filled needle a fifth of a hull-width across reads as a pin stuck
      // through a leaf. Dropping it is the accurate drawing AND the cleaner
      // one, which is usually the way round it goes.
    }
  }
  return parts.join(' ');
}

// The rectangle of sheet a shipRow() call covers: its four corners, in the
// same (dir, nrm) frame the glyphs are laid out in. Kept next to shipRow so
// the two cannot drift — every constant here is read from the block above.
// `up` is the prow-lift-and-mast side, `down` the direction the ranks recede.
export function shipRowExtent(baseline: [PlatePoint, PlatePoint], rows: number, count: number): [number, number][] {
  const [[x1, y1], [x2, y2]] = baseline;
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len = Math.hypot(dx, dy);
  if (len < 1e-9 || rows < 1 || count < 1) return [];
  const nx = -dy / len;
  const ny = dx / len;
  const half = Math.min(len / count, 32) * 0.46;
  const lastScale = 1 + (rows - 1) * SHIP_RANK_DEPTH;
  const up = half * 0.36; // the stern post, the tallest part of the hull
  const down = (rows - 1) * half * SHIP_RANK_GAP + half * lastScale * 0.3;
  const out: [number, number][] = [];
  for (const [ex, ey] of [[x1, y1], [x2, y2]]) {
    out.push([ex + nx * -up, ey + ny * -up]);
    out.push([ex + nx * down, ey + ny * down]);
  }
  return out;
}

// ── Reserving drawn linework (2026-08-14) ────────────────────────────────
// shipRowExtent above answers "what block of sheet does this drawing cover"
// for the one layer kind whose ink IS a block. The other kinds a name must
// not print through — a shoreline, a fortification — are BANDS along a line,
// and their bounding rectangle is the wrong answer by an order of magnitude:
// the beach on the schematic sheet is 770px wide and 16px tall, so reserving
// its bbox would forbid lettering across the entire foot of the plate.
//
// So the reservation is a CORRIDOR: a chain of small axis-aligned boxes that
// follows the run, each inflated by half the band's drawn width. Long
// segments are sub-divided (LINEWORK_RESERVE_STEP) so the chain hugs a
// diagonal run instead of degenerating back into its bounding rectangle —
// without that, one 200px segment at 45° reserves a 200px square.
const LINEWORK_RESERVE_STEP = 12;

export function lineworkExtent(run: [number, number][], halfWidth: number): Box[] {
  const out: Box[] = [];
  for (let i = 0; i + 1 < run.length; i++) {
    const [x1, y1] = run[i];
    const [x2, y2] = run[i + 1];
    const len = Math.hypot(x2 - x1, y2 - y1);
    const steps = Math.max(1, Math.ceil(len / LINEWORK_RESERVE_STEP));
    for (let s = 0; s < steps; s++) {
      const ax = x1 + ((x2 - x1) * s) / steps;
      const ay = y1 + ((y2 - y1) * s) / steps;
      const bx = x1 + ((x2 - x1) * (s + 1)) / steps;
      const by = y1 + ((y2 - y1) * (s + 1)) / steps;
      out.push([
        Math.min(ax, bx) - halfWidth,
        Math.min(ay, by) - halfWidth,
        Math.max(ax, bx) + halfWidth,
        Math.max(ay, by) + halfWidth,
      ]);
    }
  }
  return out;
}

export interface WallGlyphResult {
  line: string; // the trace itself
  ticks: string; // the perpendicular tick marks, on ONE consistent side — see below
}

// A fortification line with regular tick marks on its inner side (the
// standard convention), along `trace` — purely geometric, no randomness.
// Which side is "inner" is COMPUTED, not guessed: the sign of the trace's
// own shoelace-style pseudo-area (treating the open polyline as if it were
// closed) tells us which way it curls on the whole, and every segment's
// tick is drawn on that same side, consistently, rather than flipping
// per-segment or defaulting to an arbitrary left/right.
export function traceSide(trace: PlatePoint[]): 1 | -1 {
  let signedArea = 0;
  for (let i = 0; i + 1 < trace.length; i++) {
    signedArea += trace[i][0] * trace[i + 1][1] - trace[i + 1][0] * trace[i][1];
  }
  return signedArea >= 0 ? 1 : -1;
}

// One side of a polyline, offset by `dist` along the vertex normals. The
// normal at an interior vertex is the bisector of its two segment normals,
// lengthened by 1/cos(half-angle) — a plain average pinches the offset shut
// through a bend, which on a wall band shows up as the band narrowing at every
// one of Dörpfeld's offsets, i.e. exactly where a reader is looking. The miter
// is clamped so a near-reversal (a spur, a gate return) can't throw the offset
// vertex to infinity.
const MAX_MITER = 4;
export function offsetPolyline(pts: PlatePoint[], dist: number): [number, number][] {
  const n = pts.length;
  if (n < 2) return pts.map((p) => [p[0], p[1]]);
  const seg: [number, number][] = [];
  for (let i = 0; i + 1 < n; i++) {
    const dx = pts[i + 1][0] - pts[i][0];
    const dy = pts[i + 1][1] - pts[i][1];
    const len = Math.hypot(dx, dy) || 1;
    seg.push([-dy / len, dx / len]); // unit normal, left of travel
  }
  // A polyline that comes back to its own first point (the citadel's terrace
  // rings) is mitred across the seam too — otherwise the closing vertex takes a
  // one-sided normal and the band shows a notch at whichever arbitrary point
  // the author happened to start the ring.
  const closed =
    Math.hypot(pts[n - 1][0] - pts[0][0], pts[n - 1][1] - pts[0][1]) < 1e-6 && seg.length > 1;
  const out: [number, number][] = [];
  for (let i = 0; i < n; i++) {
    const a = seg[i === 0 ? (closed ? seg.length - 1 : 0) : i - 1];
    const b = seg[i === n - 1 ? (closed ? 0 : seg.length - 1) : i];
    let nx = a[0] + b[0];
    let ny = a[1] + b[1];
    const mag = Math.hypot(nx, ny);
    if (mag < 1e-9) {
      nx = b[0];
      ny = b[1];
    } else {
      nx /= mag;
      ny /= mag;
      const cos = nx * b[0] + ny * b[1];
      const miter = Math.min(MAX_MITER, cos > 1e-3 ? 1 / cos : MAX_MITER);
      nx *= miter;
      ny *= miter;
    }
    out.push([pts[i][0] + nx * dist, pts[i][1] + ny * dist]);
  }
  return out;
}

export interface WallBandGlyphResult {
  /** The two faces of the band, as one `d` of two open subpaths. */
  faces: string;
  /** Sparse slant strokes spanning the band, as one `d`. '' when there is no room. */
  hatch: string;
}

// A RESTORED length of wall: the same wall, drawn hollow. Two fine faces at the
// wall's own width with an open interior and a sparse slant hatch inside it —
// the archaeological plan's oldest distinction, solid for what was dug and
// outline for what was reasoned, and the reason this replaced a ticked hairline
// (2026-07-30): drawn as a line beside 5 m bands of surveyed masonry, a
// restored stretch did not read as the same wall continuing, it read as a
// different kind of object, and a reader's eye lost the circuit at the join.
// Width is the caller's, in plate pixels, because it is a DRAWING convention
// and not a measurement — nobody has measured the thickness of a wall nobody
// has seen; matching the surveyed band beside it is what says "this wall, here,
// restored", and the layer's own note says the rest.
export function wallBandGlyph(trace: PlatePoint[], width: number): WallBandGlyphResult {
  if (trace.length < 2 || !(width > 0)) return { faces: '', hatch: '' };
  const half = width / 2;
  const left = offsetPolyline(trace, half);
  const right = offsetPolyline(trace, -half);
  const faces = `${pathD(left, false)} ${pathD(right, false)}`;

  // Arc length along the centre line, so the hatch keeps an even rhythm
  // through the offsets rather than bunching where vertices crowd.
  const cum: number[] = [0];
  for (let i = 0; i + 1 < trace.length; i++) {
    cum.push(cum[i] + Math.hypot(trace[i + 1][0] - trace[i][0], trace[i + 1][1] - trace[i][1]));
  }
  const total = cum[cum.length - 1];
  const spacing = Math.max(width * 1.6, 14);
  if (!(total > spacing * 2)) return { faces, hatch: '' };
  const at = (pts: [number, number][], s: number): [number, number] => {
    const t = Math.min(Math.max(s, 0), total);
    let i = 1;
    while (i < cum.length - 1 && cum[i] < t) i++;
    const span = cum[i] - cum[i - 1] || 1;
    const f = (t - cum[i - 1]) / span;
    return [
      pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f,
      pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f,
    ];
  };
  const parts: string[] = [];
  // The slant: each stroke runs from one face to the other one band-width
  // further along, so it lies at about 45° to the wall all the way round and
  // stays a hatch rather than becoming a ladder of rungs.
  //
  // Starts at the trace's own beginning (s = 0), not one `spacing` in: the
  // faces above are drawn the FULL length of the trace, so stopping the hatch
  // short left a bare, unhatched run of open double-line at each end — read,
  // where it fell beside rather than under the surveyed masonry it meets, as
  // a stray mark rather than a restored wall (2026-09-03, citadel wall-fix,
  // the circuit-restored stub at the West Gate). A final stroke pinned to
  // `total` closes the far end the same way, so the hatch reaches exactly as
  // far as the faces do at both ends — centreline and hatch end together.
  let s = 0;
  for (; s < total; s += spacing) {
    const a = at(left, s);
    const b = at(right, s + width);
    parts.push(`M ${round1(a[0])} ${round1(a[1])} L ${round1(b[0])} ${round1(b[1])}`);
  }
  const aEnd = at(left, total);
  const bEnd = at(right, total);
  parts.push(`M ${round1(aEnd[0])} ${round1(aEnd[1])} L ${round1(bEnd[0])} ${round1(bEnd[1])}`);
  return { faces, hatch: parts.join(' ') };
}

export interface CutGlyphResult {
  /** The cutting's floor, a closed band between the two faces. */
  band: string;
  /** The two lips of the cut, as one `d` of two open subpaths. */
  faces: string;
  /** Short strokes from each lip toward the floor: the cut's two banks. */
  banks: string;
}

// A DITCH CUT IN THE ROCK (ruling 15, 2026-09-04: "the rock of the ditch").
// The engineer's and the excavator's sign for a cutting: two lips, the
// floor between them in the rock's own colour, and short strokes down each
// bank. A fortification's tick glyph said "a wall stands here", which the
// survey never found; what it found is a trench in the calcareous sandstone,
// up to 3 m wide and 1.5-2 m deep (Blindow, Hübner and Jansen 2014, 666-67,
// 687). Width is the caller's, in plate pixels — see PlateLayer.widthM.
export function cutGlyph(trace: PlatePoint[], width: number): CutGlyphResult {
  if (trace.length < 2 || !(width > 0)) return { band: '', faces: '', banks: '' };
  const half = width / 2;
  const left = offsetPolyline(trace, half);
  const right = offsetPolyline(trace, -half);
  const band = pathD([...left, ...[...right].reverse()], true);
  const faces = `${pathD(left, false)} ${pathD(right, false)}`;
  const cum: number[] = [0];
  for (let i = 0; i + 1 < trace.length; i++) {
    cum.push(cum[i] + Math.hypot(trace[i + 1][0] - trace[i][0], trace[i + 1][1] - trace[i][1]));
  }
  const total = cum[cum.length - 1];
  const at = (pts: [number, number][], t: number): [number, number] => {
    let i = 1;
    while (i < cum.length - 1 && cum[i] < t) i++;
    const f = (t - cum[i - 1]) / (cum[i] - cum[i - 1] || 1);
    return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f];
  };
  // Sparse: at the spacing of a ladder's rungs the cut reads as a railway.
  const step = Math.max(width * 1.5, 3);
  const parts: string[] = [];
  for (let t = step / 2; t < total; t += step) {
    const a = at(left, t);
    const b = at(right, t);
    // Each bank's stroke runs a third of the way to the other lip.
    for (const [p, q] of [
      [a, b],
      [b, a],
    ] as const) {
      const e: [number, number] = [p[0] + (q[0] - p[0]) * 0.3, p[1] + (q[1] - p[1]) * 0.3];
      parts.push(`M ${round1(p[0])} ${round1(p[1])} L ${round1(e[0])} ${round1(e[1])}`);
    }
  }
  return { band, faces, banks: parts.join(' ') };
}

/**
 * Scrub marks (ruling 15, `style: "scrub"`): small open rings on a jittered
 * grid `spacing` px apart, kept where they fall inside the rings (even-odd,
 * so a ring inside a ring is a clearing). Seeded, so a sheet draws the same
 * marks every time.
 */
export function scrubMarks(rings: [number, number][][], spacing: number, r: number, seed: number): string {
  const all = rings.flat();
  if (!all.length || !(spacing > 0)) return '';
  const xs = all.map((p) => p[0]);
  const ys = all.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const rand = mulberry32(seed);
  const out: string[] = [];
  let row = 0;
  for (let y = y0; y <= y1; y += spacing * 0.87, row++) {
    for (let x = x0 + (row % 2 ? spacing / 2 : 0); x <= x1; x += spacing) {
      const p: [number, number] = [x + (rand() - 0.5) * spacing * 0.7, y + (rand() - 0.5) * spacing * 0.7];
      let inside = false;
      for (const ring of rings) if (pointInPolygon(p, ring)) inside = !inside;
      if (inside) out.push(circlePath(p[0], p[1], r * (0.8 + rand() * 0.4)));
    }
  }
  return out.join(' ');
}

/**
 * A tree crown in plan (ruling 15, `style: "tree"`): the ring drawn with a
 * scalloped edge, each side bowed outward, which is how a site plan shows a
 * tree that stands on it.
 */
export function crownPath(ring: [number, number][]): string {
  if (ring.length < 3) return '';
  const cx = ring.reduce((a, p) => a + p[0], 0) / ring.length;
  const cy = ring.reduce((a, p) => a + p[1], 0) / ring.length;
  const parts = [`M ${round1(ring[0][0])} ${round1(ring[0][1])}`];
  for (let i = 0; i < ring.length; i++) {
    const a = ring[i];
    const b = ring[(i + 1) % ring.length];
    const mx = (a[0] + b[0]) / 2;
    const my = (a[1] + b[1]) / 2;
    const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const ox = mx - cx;
    const oy = my - cy;
    const on = Math.hypot(ox, oy) || 1;
    const k = len * 0.45;
    parts.push(`Q ${round1(mx + (ox / on) * k)} ${round1(my + (oy / on) * k)} ${round1(b[0])} ${round1(b[1])}`);
  }
  return `${parts.join(' ')} Z`;
}

/**
 * How far a fortification's tick marks stand off its trace. Module-level so
 * the reservation corridor (see lineworkReserveHalfWidth) measures the band
 * this function actually draws instead of re-guessing it.
 */
const WALL_TICK_LENGTH = 4;

export function wallGlyph(trace: PlatePoint[]): WallGlyphResult {
  if (trace.length < 2) return { line: '', ticks: '' };

  const side = traceSide(trace);

  const tickSpacing = 12;
  const tickLen = WALL_TICK_LENGTH;
  const lineParts: string[] = [`M ${round1(trace[0][0])} ${round1(trace[0][1])}`];
  const tickParts: string[] = [];
  let carry = 0;

  for (let i = 0; i + 1 < trace.length; i++) {
    const [x1, y1] = trace[i];
    const [x2, y2] = trace[i + 1];
    lineParts.push(`L ${round1(x2)} ${round1(y2)}`);
    const dx = x2 - x1;
    const dy = y2 - y1;
    const len = Math.hypot(dx, dy);
    if (len < 1e-9) continue;
    const ux = dx / len;
    const uy = dy / len;
    const nx = -uy * side;
    const ny = ux * side;
    let d = tickSpacing - carry;
    while (d < len) {
      const tx = x1 + ux * d;
      const ty = y1 + uy * d;
      const t1x = round1(tx + nx * tickLen);
      const t1y = round1(ty + ny * tickLen);
      tickParts.push(`M ${round1(tx)} ${round1(ty)} L ${t1x} ${t1y}`);
      d += tickSpacing;
    }
    carry = len - (d - tickSpacing);
  }
  return { line: lineParts.join(' '), ticks: tickParts.join(' ') };
}

export interface TumulusOptions {
  radius?: number;
}

// A burial-mound glyph: a low dome in section (a filled/stroked profile,
// not a circle) sitting on `point`, with two shorter nested arcs inside
// suggesting the dome's curvature — the standard engraved-contour shorthand
// for shading in a monochrome-ink plate (no second colour available or
// wanted, per the theming rule). Purely geometric, no randomness. Returns a
// single `d` string of open (stroked, not filled) subpaths.
export function tumulus(point: PlatePoint, opts: TumulusOptions = {}): string {
  const r = opts.radius ?? 7;
  const [x, y] = point;
  const domeHeight = r * 0.6;

  const outer = `M ${round1(x - r)} ${round1(y)} Q ${round1(x)} ${round1(y - domeHeight)} ${round1(x + r)} ${round1(y)}`;

  const y1 = y - domeHeight * 0.18;
  const r1 = r * 0.62;
  const h1 = domeHeight * 0.55;
  const inner1 = `M ${round1(x - r1)} ${round1(y1)} Q ${round1(x)} ${round1(y1 - h1)} ${round1(x + r1)} ${round1(y1)}`;

  const y2 = y - domeHeight * 0.38;
  const r2 = r * 0.32;
  const h2 = domeHeight * 0.4;
  const inner2 = `M ${round1(x - r2)} ${round1(y2)} Q ${round1(x)} ${round1(y2 - h2)} ${round1(x + r2)} ${round1(y2)}`;

  const base = `M ${round1(x - r)} ${round1(y)} L ${round1(x + r)} ${round1(y)}`;

  return `${outer} ${inner1} ${inner2} ${base}`;
}

/**
 * The rectangle a `tumulus()` glyph actually covers — the same relationship
 * shipRowExtent has to shipRow, and kept beside its drawing for the same
 * reason: every constant is read from the function above.
 *
 * Needed because a mound layer's `feature.bbox` is built from its anchor
 * POINTS, and a mound has exactly one, so the drawn dome (14px across, 4.2
 * tall) had no extent for anything to keep off — badge 32 was drawn across
 * Callicolone, the one feature on the sheet it exists to point at (2026-09-03
 * review, finding 3).
 */
export function tumulusExtent(point: PlatePoint, opts: TumulusOptions = {}): Box {
  const r = opts.radius ?? 7;
  const [x, y] = point;
  return [x - r, y - r * 0.6, x + r, y];
}

// ── Certainty pin styling ───────────────────────────────────────────────
// The four tiers keep the register they always had — certain solid,
// traditional ringed, speculative broken, mythical dashed — but a MAP SYMBOL
// IS NEVER TRANSPARENT TO ITS OWN BASEMAP (2026-07-29, John, zooming a pin
// over the hypsometric ramp: the contour lines ran straight through the
// middle of it). Three of the four tiers used to carry their meaning as a
// HOLE — `fill: none`, or a 0.16 wash — so the terrain under the pin was part
// of the symbol, and at 3.5x a pin over contoured relief read as a bracelet
// of bands rather than as a marker.
//
// So the body is opaque in every tier, and the tier is carried by an INNER
// MARK drawn in the sheet's label-halo colour (the same token the lettering
// haloes with, so it is the paper's own colour in both themes and needs no
// new token):
//
//   certain      solid, no inner mark
//   traditional  solid + a closed inner ring     (the old "ring" tier)
//   speculative  solid + a BROKEN inner ring     (the old "outline" tier)
//   mythical     solid + a broken OUTLINE        (unchanged, now over a body)
//
// Colour separates the two pairs as before: --accent for a location the
// gazetteer stands behind, --text-mid for one it does not. Shape alone still
// separates all four, which is what an inner mark buys over colour.
//
// This is now a deliberate DIVERGENCE from scenemap.ts's certaintyPinStyle
// and app/src/components/maps/LandmarkMap.svelte, which this used to mirror:
// those draw 6-8 px dots on a small inset over flat land, where a hole shows
// only the ground colour. A plate is a full-column engraving over contoured
// relief and gets read at 3x.

interface PinStyle {
  /** The pin body. Opaque, always — no fill-opacity is emitted anywhere. */
  fill: string;
  stroke: string;
  /** A broken outline: the mythical tier. */
  dasharray?: string;
  /** The tier's inner mark, or absent for a plain solid pin. */
  inner?: { dasharray?: string };
}

// Geometry of the pin: head radius r, head centre 1.7r above the tip, inner
// mark at 0.48r. The inner ring is broken with a dash pattern tuned to leave
// four visible arcs at 1:1 on a 5.5 px head (its circumference is ~16.6 px).
const PIN_HEAD_RISE = 1.7;
const PIN_INNER_RATIO = 0.48;
const PIN_INNER_WIDTH = 1.1;
const PIN_INNER_BROKEN = '2.1 2.1';

function certaintyPinStyle(certainty: Certainty | undefined): PinStyle {
  switch (certainty) {
    case 'traditional':
      return { fill: 'var(--accent)', stroke: 'var(--accent)', inner: {} };
    case 'speculative':
      return { fill: 'var(--text-mid)', stroke: 'var(--text-mid)', inner: { dasharray: PIN_INNER_BROKEN } };
    case 'mythical':
      // The broken outline is stroked in the halo colour, not in the body's
      // own: a dash the same colour as the fill it rims does not read as a
      // broken line at all, it reads as a bitten edge — the gaps notch the
      // silhouette and the pin turns ragged at zoom.
      return { fill: 'var(--text-mid)', stroke: 'var(--scene-map-label-halo)', dasharray: '2 2' };
    case 'certain':
    default:
      return { fill: 'var(--accent)', stroke: 'var(--accent)' };
  }
}

// `conjectural` marks a pin resolved via a schematic plate's `plateAnchors`
// (see resolvePlacePosition) rather than real coordinates — the honesty
// register from docs/APPARATUS-SCHEMAS.md. It renders in its own dashed
// stroke (distinct from the certainty-tier dash used for `mythical`) plus a
// `data-position-basis="conjectural"` attribute a consuming component can
// key off for e.g. an "approximate" label.
const CONJECTURAL_DASHARRAY = '1 3';

// The pin as ONE closed outline: the head circle and the point are a single
// path, joined along the two tangents from the tip. Drawn as a circle plus a
// separate triangle (which is what this was) an opaque body shows the seam
// where the two overlap — two stroked edges crossing the middle of the
// symbol, which is the same defect as a transparent one, arriving from the
// other side.
function pinBodyPath(x: number, y: number, r: number): string {
  const cy = y - r * PIN_HEAD_RISE;
  const cosA = 1 / PIN_HEAD_RISE; // = r / |tip - centre|
  const sinA = Math.sqrt(1 - cosA * cosA);
  const [tx, ty] = [r * sinA, r * cosA];
  return (
    `M ${round1(x - tx)} ${round1(cy + ty)} ` +
    `A ${round1(r)} ${round1(r)} 0 1 1 ${round1(x + tx)} ${round1(cy + ty)} ` +
    `L ${round1(x)} ${round1(y)} Z`
  );
}

function pinInnerMark(cx: number, cy: number, r: number, style: PinStyle): string {
  if (!style.inner) return '';
  const dash = style.inner.dasharray ? ` stroke-dasharray="${style.inner.dasharray}"` : '';
  return (
    `<circle cx="${round1(cx)}" cy="${round1(cy)}" r="${round1(r * PIN_INNER_RATIO)}" fill="none" ` +
    `stroke="var(--scene-map-label-halo)" stroke-width="${PIN_INNER_WIDTH}"${dash}/>`
  );
}

function pinSymbol(x: number, y: number, style: PinStyle, dasharray: string | undefined, r: number): string {
  const dash = dasharray ? ` stroke-dasharray="${dasharray}"` : '';
  return (
    `<path d="${pinBodyPath(x, y, r)}" fill="${style.fill}" stroke="${style.stroke}" ` +
    `stroke-width="1.25" stroke-linejoin="round"${dash}/>` +
    pinInnerMark(x, y - r * PIN_HEAD_RISE, r, style)
  );
}

function pinMarkup(id: string, name: string, x: number, y: number, style: PinStyle, conjectural: boolean, r = 5.5): string {
  const basisAttr = conjectural ? ' data-position-basis="conjectural"' : '';
  return (
    `<g data-place-id="${escapeXml(id)}"${basisAttr}>` +
    `<title>${escapeXml(name)}</title>` +
    pinSymbol(x, y, style, conjectural ? CONJECTURAL_DASHARRAY : style.dasharray, r) +
    `</g>`
  );
}

function pinBBox(x: number, y: number, r = 5.5): [number, number, number, number] {
  return [x - r, y - r * 2.7, x + r, y];
}

// ── Dot symbology (geographic plates only, 2026-08-10) ─────────────────────
// The Landmark-style comp's approved replacement for the teardrop pin above,
// which stays exactly as it was and stays in use on every SCHEMATIC plate
// (the citadel, the shield, the Trojan-plain schematic sheet — see the
// LabelRole/layerLabelRole comments for why the split is on plate.kind).
// A dot has no tip to anchor a leader to the way a pin's point does, so its
// box (see dotBBox) is centred on the coordinate, not tip-anchored — the
// honest shape for a symbol that MEANS "this point," not "this point is at
// my bottom corner."
//
// Certainty keeps the colour split the teardrop pins used (--accent for a
// tier the gazetteer stands behind, --text-mid for one it does not) and adds
// shape: solid disc / open disc / dashed open disc / open diamond — the same
// four glyphs as the site-wide certainty key on the Maps page (John,
// 2026-12-06: the site key is the standard).
// "Open" fills with --scene-map-label-halo rather than `none` — the same
// non-transparency argument certaintyPinStyle's own comment makes: a hollow
// marker over hachured relief must still read as ground covered by a symbol,
// not as the terrain simply continuing through it.
interface DotStyle {
  shape: 'circle' | 'diamond';
  fill: string;
  stroke: string;
  dasharray?: string;
}

function certaintyDotStyle(certainty: Certainty | undefined): DotStyle {
  switch (certainty) {
    case 'traditional':
      return { shape: 'circle', fill: 'var(--scene-map-label-halo)', stroke: 'var(--accent)' };
    case 'speculative':
      return { shape: 'circle', fill: 'var(--scene-map-label-halo)', stroke: 'var(--text-mid)', dasharray: '2 2' };
    case 'mythical':
      return { shape: 'diamond', fill: 'var(--scene-map-label-halo)', stroke: 'var(--text-mid)' };
    case 'certain':
    default:
      return { shape: 'circle', fill: 'var(--accent)', stroke: 'var(--accent)' };
  }
}

const DOT_STROKE_WIDTH = 1;

function dotSymbol(x: number, y: number, style: DotStyle, r: number): string {
  const dash = style.dasharray ? ` stroke-dasharray="${style.dasharray}"` : '';
  if (style.shape === 'diamond') {
    // A square turned 45 degrees about its own centre, so its tips reach about
    // the dot's own radius. It stays a <rect>: its centre is its anchor.
    const half = round1(r * 0.75);
    return (
      `<rect x="${round1(x - half)}" y="${round1(y - half)}" width="${round1(half * 2)}" height="${round1(half * 2)}" ` +
      `transform="rotate(45 ${round1(x)} ${round1(y)})" ` +
      `fill="${style.fill}" stroke="${style.stroke}" stroke-width="${DOT_STROKE_WIDTH}"${dash}/>`
    );
  }
  return `<circle cx="${round1(x)}" cy="${round1(y)}" r="${round1(r)}" fill="${style.fill}" stroke="${style.stroke}" stroke-width="${DOT_STROKE_WIDTH}"${dash}/>`;
}

function dotMarkup(id: string, name: string, x: number, y: number, style: DotStyle, r: number): string {
  return `<g data-place-id="${escapeXml(id)}"><title>${escapeXml(name)}</title>${dotSymbol(x, y, style, r)}</g>`;
}

function dotBBox(x: number, y: number, r: number): [number, number, number, number] {
  return [x - r, y - r, x + r, y + r];
}

// Small — 2.5-4px at 1x (the brief's own range) — and ranked: a settlement's
// dot grows with its rank the same way its label's weight does, so Troy
// reads as the biggest mark on the sheet by BOTH registers, not just one.
const SETTLEMENT_DOT_R: Record<1 | 2 | 3, number> = { 1: 4, 2: 3.2, 3: 2.6 };
const FEATURE_DOT_R = 2.6;

// ── Layer-group sites (Plate.layerGroups, 2026-09-15) ────────────────────
// Later tradition and survey on the schematic sheet: the certainty tier's own
// dot at a size below every poem mark, and a small italic name in the sheet's
// muted ink. Never a numeral — these are not in Pope's key, and the poem stays
// the subject.
const TRADITION_DOT_R = 2.2;
const TRADITION_LABEL_STYLE: LabelStyle = {
  size: 9.5,
  weight: 400,
  italic: true,
  caps: false,
  tracking: 0.02,
  fill: 'var(--text-mid)',
};

/** "Kum Tepe. Traditional identification: Schliemann attached …" — the data's own words, nothing added. */
function traditionHoverText(place: PlatePlace | undefined, fallback: string): string {
  if (!place) return fallback;
  const tier = CERTAINTY_LEGEND_TEXT[place.certainty ?? 'certain'];
  const tradition = place.tradition?.trim();
  const body = tradition ? `${tier}: ${tradition}` : tier;
  return `${place.name}. ${body}${/[.!?]$/.test(body) ? '' : '.'}`;
}

function traditionDotMarkup(id: string, groupId: string, hover: string, x: number, y: number, style: DotStyle): string {
  return (
    `<g class="plate-tradition-site plate-tradition-target" data-place-id="${escapeXml(id)}" ` +
    `data-layer-group="${escapeXml(groupId)}" role="img" aria-label="${escapeXml(hover)}">` +
    `<title>${escapeXml(hover)}</title>${dotSymbol(x, y, style, TRADITION_DOT_R)}</g>`
  );
}

function layerGroupLegendEntry(group: PlateLayerGroup): LegendEntry {
  return {
    key: `layer-group-${group.id}`,
    rank: 50,
    text: group.title,
    swatch: (x, y) =>
      `<text x="${round1(x + 3)}" y="${round1(y + 3.3)}" font-family="var(--font-ui)" font-size="9.5" ` +
      `font-style="italic" fill="var(--plate-schematic-ink)">Aa</text>`,
  };
}

// ── Label class (geographic places only) ────────────────────────────────
// Which of the five Landmark classes — region / water / river / settlement /
// feature — a place prints as. Derived from the gazetteer's own fine-grained
// `kind` (apparatus/places.json), which every place this renders already
// carries (docs/research/AUDIT-PLATE-LABELS.md spot-checked all 73 places on
// the two shipping sheets against it). A handful of ids read differently
// than their raw `kind` in context — Sigeion/Rhoiteion are inhabited
// headlands, not bare capes; Tenedos is a small island CITY, not a
// landmass; Dardania is a territory the gazetteer happens to type
// `settlement` — and those are the audit's own recommended overrides, not a
// re-reading of `kind` itself. A place with no `kind` at all (most of the
// gazetteer, as of this writing, and every synthetic test fixture) defaults
// to `settlement` — exactly today's pin+bold-label treatment.
const KIND_LABEL_CLASS: Record<string, LabelRole> = {
  settlement: 'settlement',
  river: 'river',
  mountain: 'feature',
  island: 'region',
  strait: 'water',
  hill: 'feature',
  plain: 'region',
  spring: 'feature',
  region: 'region',
  wall: 'feature',
  gate: 'feature',
  tower: 'feature',
  tree: 'feature',
  tomb: 'feature',
  ford: 'feature',
  harbour: 'water',
  camp: 'region',
  promontory: 'feature',
};

const LABEL_CLASS_OVERRIDE: Record<string, LabelRole> = {
  dardania: 'region', // a territory name, not the city of Dardanos
  sigeion: 'settlement', // inhabited headland city, not a bare cape
  rhoiteion: 'settlement', // inhabited headland city, not a bare cape
  tenedos: 'settlement', // a small island CITY (Landmark convention), unlike Lesbos/Imbros/Lemnos/Samothrace
};

// ── Label class on a SCHEMATIC plate (2026-08-13) ─────────────────────────
// Until this lane, every located place on a schematic plate lettered as
// `settlement` — one size, one weight, italic (because every schematic
// position is conjectural, see below). Thirty-five names in one register is
// no register at all: on the Trojan-plain schematic sheet, "Pyre of
// Patroclus" printed exactly as loudly as the city of Troy.
//
// So the five Landmark classes apply here too, but through their OWN table.
// The geographic map above (KIND_LABEL_CLASS) is not reusable, and the reason
// is worth stating: it is built for a survey sheet, where `camp` and `plain`
// are tracts of country and letter as regions. On this sheet a `camp` is a
// station of huts belonging to a named man — a BUILT thing, the exact
// register a settlement is in — and lettering the huts of Ajax in 15.5px
// tracked capitals would make five hut-clusters the loudest geography on the
// plain. The split follows the dossier's own five classes as the poem's
// content divides:
//
//   built and inhabited  → settlement   huts, gates, towers, walls, camps
//   tract of country     → region       a district, a plain, an island
//   water                → water        rivers, springs, fords, the strait
//   a mark on the ground → feature      tombs, trees, hills, headlands
//
// (`minor` stays what it was: the register a layer's own name takes.)
const SCHEMATIC_KIND_LABEL_CLASS: Record<string, LabelRole> = {
  settlement: 'settlement',
  camp: 'settlement',
  shrine: 'settlement',
  // A gate, a tower, a stretch of wall: marks ON a built place, not built
  // places in their own right. Set in the settlement register they made the
  // Scaean Gate shout as loudly as Troy, which is the exact defect the five
  // classes exist to prevent.
  gate: 'feature',
  tower: 'feature',
  wall: 'feature',
  region: 'feature',
  plain: 'region',
  island: 'region',
  river: 'water',
  spring: 'water',
  ford: 'water',
  harbour: 'water',
  strait: 'water',
  tomb: 'feature',
  tree: 'feature',
  hill: 'feature',
  mountain: 'feature',
  promontory: 'feature',
};

// No id overrides on a schematic sheet, and one was tried and withdrawn:
// `achaean-camp` as a `region` letters CENTRED over its own drawn extent,
// which on this plate is the middle of three ranks of ships — the name lands
// on the drawing it names. Its point anchor sits in the clear beach below the
// ships, so the settlement register its `kind` gives it is also the placement
// that reads. Kept as a record because the reasoning ("it is a tract, not a
// station") is right and the drawing still says otherwise.
const SCHEMATIC_LABEL_CLASS_OVERRIDE: Record<string, LabelRole> = {};

// Finding F2 (stage 6 review, 2026-09-03): `place.id`/`place.kind` are plain
// strings straight off apparatus data (see PlatePlace above), so a bracket
// lookup on an ordinary object resolves an inherited Object.prototype member
// for "constructor"/"toString"/"__proto__"/etc. instead of `undefined` — the
// same trap renderPlate's own `labelBoxes` already guards against with
// Object.create(null) (see its comment). The tables below keep their small,
// hand-authored key sets as plain literals; `ownLookup` scopes each READ to
// the table's own keys so an untrusted id or kind can never inherit a hit.
function ownLookup<T>(table: Record<string, T>, key: string | undefined): T | undefined {
  return key !== undefined && Object.hasOwn(table, key) ? table[key] : undefined;
}

function placeLabelClass(place: PlatePlace, plateKind: PlateKind = 'geographic'): LabelRole {
  if (plateKind === 'schematic') {
    return (
      ownLookup(SCHEMATIC_LABEL_CLASS_OVERRIDE, place.id) ??
      ownLookup(SCHEMATIC_KIND_LABEL_CLASS, place.kind) ??
      'settlement'
    );
  }
  return ownLookup(LABEL_CLASS_OVERRIDE, place.id) ?? ownLookup(KIND_LABEL_CLASS, place.kind) ?? 'settlement';
}

/** Classes that never carry a marker on a geographic plate (item 3: "Regions, water and rivers get NO marker"). */
const MARKERLESS_LABEL_CLASSES: ReadonlySet<LabelRole> = new Set<LabelRole>(['region', 'water', 'river']);

// A place whose `coords` are deliberately another place's own point (2026-09-02
// geo-enrich: tomb-of-ajax-in-tepe borrows Rhoiteion's, "not a survey of the
// mound" per its own note — no independent point for İn Tepe has been
// published). Drawing its dot too would put two discs on one pixel, the
// second entirely hidden under the first — a marker that is present in the
// DOM and invisible on the sheet is worse than none. It still prints its own
// label, in the feature register, as a name attached to Rhoiteion's mark —
// same idiom as a mountain's summit label carrying no dot (see `showDot`
// below).
const NO_OWN_MARKER_PLACE_IDS: ReadonlySet<string> = new Set<string>(['tomb-of-ajax-in-tepe']);

// ── Lettering ────────────────────────────────────────────────────────────
// A map with no names is not a map. This module emitted zero <text> elements
// until 2026-07-28. The approach mirrors scenemap.ts's placeLabel + its
// average-glyph-width estimator (both private there, so this is an own copy,
// same posture as escapeXml/round1 above) and adds the two things a plate
// needs that a 320px scene inset does not: Imhof's candidate ORDER, and
// collision rejection against already-placed labels.
//
// Typographic rules from docs/TROAD-CARTOGRAPHY.md §5 (Axis Maps / Imhof):
//   - four size steps, >= 2px apart, never below 9.5px;
//   - rank by WEIGHT, not size: the settlement is the heaviest mark though a
//     region name is the largest, because letterspacing and grey DEMOTE while
//     weight PROMOTES — so a big tracked grey capital reads as background
//     geography and a small bold roman reads as the town;
//   - area features in letterspaced caps, visually centred; water in italic;
//   - haloes via the `paint-order` ATTRIBUTE (not the CSS property), which has
//     shipped far longer;
//   - a conjectural position gets an italic name and a dashed leader.

// `river` and `feature` (2026-08-10, landmark-label lane) are ADDITIVE: the
// four original roles keep their exact styling and every existing call site
// (schematic plates, and any place/layer that never resolves to one of the
// two new roles) is byte-for-byte unchanged. The two new roles are assigned
// ONLY on a GEOGRAPHIC plate — see `layerLabelRole` and `placeLabelClass` —
// so a schematic sheet (the citadel, the shield, the Trojan-plain schematic)
// never emits them and never sees a pixel of difference from this lane.
type LabelRole = 'region' | 'settlement' | 'water' | 'minor' | 'river' | 'feature';

interface LabelStyle {
  size: number;
  weight: number;
  italic: boolean;
  caps: boolean;
  /** Letterspacing as a fraction of the font size (0 = none). */
  tracking: number;
  fill: string;
}

// Every label colour is --text or --text-mid over a --scene-map-label-halo
// halo, deliberately NOT a per-terrain colour: the halo IS the label's
// background, so contrast is a fixed pair per theme rather than a matrix of
// text-over-every-fill combinations that would have to be re-measured every
// time a terrain token is retuned.
const LABEL_STYLES: Record<LabelRole, LabelStyle> = {
  region: { size: 15.5, weight: 400, italic: false, caps: true, tracking: 0.16, fill: 'var(--text-mid)' },
  settlement: { size: 13.5, weight: 600, italic: false, caps: false, tracking: 0, fill: 'var(--text)' },
  water: { size: 11.5, weight: 400, italic: true, caps: false, tracking: 0.04, fill: 'var(--text-mid)' },
  minor: { size: 9.5, weight: 400, italic: false, caps: false, tracking: 0.02, fill: 'var(--text-mid)' },
  // Geographic-plate-only (see the LabelRole comment above). A river is
  // running water, the same claim `water` makes, so it takes the same
  // --plate-river ink (already 3:1-tested against every relief step) —
  // but set mixed-case, not letterspaced caps, because it is read ALONG a
  // line via textPath, not centred over an area: caps+tracking is the
  // area convention (region, water), and a channel name in that register
  // reads as a second bay, not a river.
  river: { size: 11.5, weight: 400, italic: true, caps: false, tracking: 0, fill: 'var(--plate-river)' },
  // A hill, tumulus, cape or spring is not a town: italic marks it as the
  // "not built" register `water`/`river` already use, caps keeps it in the
  // area-ish family (a feature is a spot on the ground, not an inhabited
  // place), and it sits at the type floor — smaller and muted, so it never
  // competes with a settlement pin's roman weight.
  feature: { size: 9.5, weight: 400, italic: true, caps: true, tracking: 0.08, fill: 'var(--text-mid)' },
};

// Settlement rank (docs/research/AUDIT-PLATE-LABELS.md's rank column, thread
// through PlatePlace.rank) overlays weight/size on the base `settlement`
// style rather than replacing it — rank 2 (the ordinary case, and every
// place with no rank set at all) is the base style, UNCHANGED. Weight leads
// the hierarchy, per the dossier's own "rank by weight, not size" rule; size
// moves too, but modestly, so Troy is unmistakably the heaviest mark on the
// sheet without a region name outsizing every settlement under it.
const SETTLEMENT_RANK_STYLE: Record<1 | 2 | 3, Partial<LabelStyle>> = {
  1: { weight: 700, size: 16 },
  2: {},
  3: { weight: 500, size: 11.5 },
};

export type LabelAnchor = 'start' | 'middle' | 'end';

export type LabelBox = [number, number, number, number]; // [x1, y1, x2, y2]

type Box = LabelBox;

// Same average-glyph-width heuristic as scenemap.ts's estimateTextWidth (no
// DOM measurement in a pure build-time module), widened for caps and for the
// tracking this module adds. It only has to keep a label inside the neatline
// and off its neighbours, not kern.
function estimateLabelWidth(text: string, style: LabelStyle): number {
  const perGlyph = style.size * (style.caps ? 0.64 : 0.56) + style.size * style.tracking;
  return text.length * perGlyph;
}

function labelText(text: string, style: LabelStyle): string {
  // Finding F5 (stage 6 review, 2026-09-03): toLocaleUpperCase() reads the
  // runtime locale ('Ilios'.toLocaleUpperCase('tr-TR') === 'ILİOS'), so the
  // same plate rendered SSR (Node's default locale) and in a tr-TR browser
  // disagreed byte-for-byte. toUpperCase() is locale-independent.
  return style.caps ? text.toUpperCase() : text;
}

// The gazetteer's `name` is a CATALOGUE entry — "Kesik Tepe (St. Demetrius'
// Tepe), the travelers' tomb of Antilochus", "Scamander (Xanthus)". Lettered onto
// the sheet verbatim it runs across half the plain and collides with its
// neighbours (measured, 2026-07-28: the first render of this lane). A map
// label is the short form: the head of the name, before the first
// parenthetical or appositive, without a leading article. Nothing is lost —
// the full catalogue name still rides on the pin's <title> (so it is what a
// hover and a screen reader get) and in the panel's own place list. Applied
// ONLY to gazetteer-derived names; a layer's explicit `label` is already
// authored as a map label and passes through untouched.
function mapLabelText(name: string): string {
  const head = name.split(/\s*[(,;—]/)[0].trim();
  const base = head || name.trim();
  const deArticled = base.replace(/^[Tt]he\s+/, '');
  if (!deArticled) return base;
  // "The wall of Troy" -> "Wall of Troy": dropping the article must not leave
  // a lowercase initial on a map label. toUpperCase(), not toLocaleUpperCase()
  // — see labelText's comment (finding F5, stage 6 review, 2026-09-03).
  return deArticled[0].toUpperCase() + deArticled.slice(1);
}

function boxesOverlap(a: Box, b: Box, pad = 1.5): boolean {
  return !(a[2] + pad < b[0] || b[2] + pad < a[0] || a[3] + pad < b[1] || b[3] + pad < a[1]);
}

function overlapArea(a: Box, b: Box): number {
  return Math.max(0, Math.min(a[2], b[2]) - Math.max(a[0], b[0])) * Math.max(0, Math.min(a[3], b[3]) - Math.max(a[1], b[1]));
}

export type LabelPosition = 'E' | 'W' | 'N' | 'S' | 'NE' | 'NW' | 'SE' | 'SW';

interface LabelPoint {
  x: number;
  y: number; // baseline
  anchor: LabelAnchor;
}

export interface LabelCandidate extends LabelPoint {
  position: LabelPosition;
}

function labelBox(c: LabelPoint, textWidth: number, style: Pick<LabelStyle, 'size'>): Box {
  const x1 = c.anchor === 'start' ? c.x : c.anchor === 'end' ? c.x - textWidth : c.x - textWidth / 2;
  return [x1, c.y - style.size * 0.8, x1 + textWidth, c.y + style.size * 0.25];
}

/**
 * The box a CENTRED name takes: an area name is set at its own shape's middle,
 * and that position is the name's meaning, so unlike every other label it
 * cannot be moved to dodge anything. Shared with the badge placer, which runs
 * before layoutLabels and has to know where these names are going to land in
 * order to yield to them (ruling 9, 2026-09-03) — one definition so the two
 * passes can never disagree about it.
 */
function centredLabelBox(req: Pick<LabelRequest, 'anchorBox' | 'text' | 'role' | 'labelSize' | 'styleOverride'>): Box {
  const roleStyle = req.labelSize === 'small' ? LABEL_STYLES.minor : LABEL_STYLES[req.role];
  const style = req.styleOverride ? { ...roleStyle, ...req.styleOverride } : roleStyle;
  const textWidth = estimateLabelWidth(labelText(req.text, style), style);
  const cx = (req.anchorBox[0] + req.anchorBox[2]) / 2;
  const cy = (req.anchorBox[1] + req.anchorBox[3]) / 2;
  return labelBox({ x: cx, y: cy + style.size * 0.3, anchor: 'middle' }, textWidth, style);
}

// Imhof's ranking, via the 2024 reassessment cited in the cartography
// dossier: top-right > right > top > bottom > left. His reason is that Latin
// ascenders outnumber descenders, so a name set above a point sits visually
// closer to it than the same name set below.
// The ring is tried twice, close then further out, before anything is given
// up on: on a crowded sheet a name pushed a few px clear is still attached to
// its own pin, whereas the clamped fallback is a last resort that can land on
// a neighbour. Measured on the Trojan plain (2026-07-28): with one ring, four
// of nine names fell through to the fallback and overprinted the region caps.
const LABEL_GAPS = [5, 14, 26];
/** Candidates from the first (closest) ring; beyond these a name reads as detached from its mark. */
const NEAR_CANDIDATE_COUNT = 8;

export function labelCandidates(anchorBox: LabelBox, fontSize: number): LabelCandidate[] {
  const [x1, y1, x2, y2] = anchorBox;
  const cx = (x1 + x2) / 2;
  const cy = (y1 + y2) / 2;
  const half = fontSize * 0.36; // roughly half a cap height, to centre a side-set name
  const out: LabelCandidate[] = [];
  for (const gap of LABEL_GAPS) {
    out.push(
      { position: 'NE', x: x2 + gap, y: y1 + half, anchor: 'start' },
      { position: 'E', x: x2 + gap, y: cy + half, anchor: 'start' },
      { position: 'N', x: cx, y: y1 - gap, anchor: 'middle' },
      { position: 'S', x: cx, y: y2 + gap + fontSize * 0.72, anchor: 'middle' },
      { position: 'W', x: x1 - gap, y: cy + half, anchor: 'end' },
      { position: 'NW', x: x1 - gap, y: y1 + half, anchor: 'end' },
      { position: 'SE', x: x2 + gap, y: y2 + gap + fontSize * 0.6, anchor: 'start' },
      { position: 'SW', x: x1 - gap, y: y2 + gap + fontSize * 0.6, anchor: 'end' },
    );
  }
  return out;
}

export interface LabelPlacementInput {
  id: string;
  anchorBox: LabelBox;
  textWidth: number;
  fontSize: number;
}

export interface LabelPlacement {
  id: string;
  candidate: LabelCandidate;
  candidateIndex: number;
  box: LabelBox;
  penalty: number;
}

export interface LabelPlacementOptions {
  width: number;
  height: number;
  margin: number;
  markerBoxes?: LabelBox[];
  placedBoxes?: LabelBox[];
  /**
   * Open water on a schematic sheet (2026-09-03, ruling 5 rescinded): a SOFT
   * avoidance, not a reservation — weighted like a marker box (see
   * WATER_OVERLAP_WEIGHT), so a name still lands on water rather than being
   * dropped or forced off its own feature when no land seat is available.
   */
  waterBoxes?: Box[];
}

// Same cost class as a marker box (WATER_OVERLAP_WEIGHT === the marker
// weight below, ten times cheaper than colliding with another name): water
// is a preference to avoid, not a forbidden zone (ruling 5 rescinded,
// 2026-09-03 — "a silly ruling... likely because of bad placement, instead
// of a better placer").
const WATER_OVERLAP_WEIGHT = 100;

function offViewBoxArea(box: Box, width: number, height: number, margin: number): number {
  const visibleWidth = Math.max(0, Math.min(box[2], width - margin) - Math.max(box[0], margin));
  const visibleHeight = Math.max(0, Math.min(box[3], height - margin) - Math.max(box[1], margin));
  return Math.max(0, (box[2] - box[0]) * (box[3] - box[1]) - visibleWidth * visibleHeight);
}

// Places pin labels from a fixed candidate set. Large multipliers make a
// visible collision more costly than a modestly longer leader, while the
// candidate index gives exact ties a stable, deliberate outcome.
export function placeLabelCandidates(
  inputs: LabelPlacementInput[],
  options: LabelPlacementOptions,
): LabelPlacement[] {
  const placed = [...(options.placedBoxes ?? [])];
  const markerBoxes = options.markerBoxes ?? [];
  const results: LabelPlacement[] = [];

  for (const input of [...inputs].sort((a, b) => codePointCompare(a.id, b.id))) {
    const candidates = labelCandidates(input.anchorBox, input.fontSize);
    let best: LabelPlacement | undefined;
    for (let index = 0; index < candidates.length; index++) {
      const candidate = candidates[index];
      const box = labelBox(candidate, input.textWidth, { size: input.fontSize });
      const labelOverlap = placed.reduce((total, other) => total + overlapArea(box, other), 0);
      const markerOverlap = markerBoxes.reduce((total, marker) => total + overlapArea(box, marker), 0);
      const waterOverlap = (options.waterBoxes ?? []).reduce((total, w) => total + overlapArea(box, w), 0);
      const offView = offViewBoxArea(box, options.width, options.height, options.margin);
      const penalty =
        offView * 10_000 + labelOverlap * 1_000 + markerOverlap * 100 + waterOverlap * WATER_OVERLAP_WEIGHT + index / 1_000;
      const placement = { id: input.id, candidate, candidateIndex: index, box, penalty };
      if (!best || placement.penalty < best.penalty) best = placement;
    }
    if (!best) continue;
    results.push(best);
    placed.push(best.box);
  }
  return results;
}

// Badge placement (stage 5c): the name solver treats overlap as a cost, which
// is right for lettering and wrong for numeral discs — two discs occupying
// the same pixels cannot be read. Same candidate rings as names, plus one
// farther ring, with overlap against already-placed badges forbidden when
// any clear candidate exists.
const BADGE_FAR_GAPS = [32, 48, 64];

// Ruling 9 (John, 2026-09-03, circling zone letter B with one numeral's leader
// driven through it and another's ending inside it: "let's not have things
// overlap"): where no ring above can seat a badge clear, it goes FURTHER OUT
// on a longer leader rather than overlapping. Radial, not compass: the eight
// points above give a numeral in the citadel cluster (eleven pins inside 25px)
// only eight corridors to escape through, and every one of them crosses
// something. Sixteen directions and six ladder rungs is what it takes for the
// hard checks below to stay satisfiable there.
// Short rungs, many directions — NOT the other way round. A long leader is
// not a safer leader: it crosses more of the sheet, so it meets more pins and
// more leaders, and measured here a 230px escape ring failed every one of its
// sixteen directions. What a numeral in a dense cluster actually needs is a
// narrow corridor a few px wide, which only angular resolution finds.
const BADGE_ESCAPE_GAPS = [26, 30, 34, 38, 43, 48, 54, 60, 68, 76, 86, 96, 108, 122, 138, 156, 175];
const BADGE_ESCAPE_DIRS = 36;
/**
 * Rungs past the ordinary ladder's reach, tried ONLY by the dense last-resort
 * pass — the one thing between a numeral and being dropped off the sheet
 * altogether (2026-09-03 review, finding 6). Bounded by BADGE_NEIGHBOURHOOD,
 * which is what the obstacle filter reaches.
 */
const BADGE_LAST_RESORT_GAPS = [196, 218, 240];
/** How close a drawn mark has to be to count toward a numeral's crowding. */
const BADGE_CROWDING_RADIUS = 60;
/**
 * Nothing beyond this from a numeral's mark can collide with it, so seatBadge
 * filters its obstacles to this neighbourhood. MUST stay comfortably above the
 * longest BADGE_ESCAPE_GAPS rung plus a disc radius, or a badge on the outer
 * ring would be checked against a set that does not reach it.
 */
const BADGE_NEIGHBOURHOOD = 260;
/** How much nearer its mark a re-seated badge must land for the move to be worth it, in px. */
const BADGE_TIGHTEN_MARGIN = 8;
/** How many times a still-colliding badge is re-seated against the finished sheet. */
const BADGE_REPAIR_ROUNDS = 4;
/**
 * Past this from its mark a numeral is clear but has stopped pointing, and the
 * dense last-resort ladder is worth spending on it even though nothing about
 * it overlaps — see denseRepair.
 */
const BADGE_STRANDED_REACH = 110;
/** Clearance past which a zone-letter seat counts as simply open; see the placer. */
const ZONE_LETTER_OPEN_ENOUGH = 30;
/** Interior-sample density for a zone letter that cannot take its own centroid. */
const ZONE_LETTER_SAMPLE_GRID = 24;
/** Ruling-9 clearance, in px. Bigger than the 0.1px the emitted path rounds to. */
const BADGE_CLEARANCE = 0.4;
/**
 * How far clear of open water a disc has to sit (schematic register, ruling 5
 * via the 2026-09-03 review's finding 2). Water reaches the placer as the
 * rasterized cells `waterReservationBoxes` already cuts for the name solver,
 * and a cell is kept only when its CENTRE tests inside the polygon — so the
 * true shoreline can run up to a cell short of the reservation. Half a cell of
 * margin is what makes the placer's answer agree with a check that tests the
 * drawn polygon exactly.
 */
const BADGE_WATER_CLEARANCE = LINEWORK_RESERVE_STEP / 2; // = WATER_RESERVE_CELL / 2, declared later

interface Disc {
  cx: number;
  cy: number;
  r: number;
}

interface Segment {
  ax: number;
  ay: number;
  bx: number;
  by: number;
}

function pointSegmentDistance(px: number, py: number, s: Segment): number {
  const dx = s.bx - s.ax;
  const dy = s.by - s.ay;
  const len2 = dx * dx + dy * dy;
  const t = len2 === 0 ? 0 : Math.max(0, Math.min(1, ((px - s.ax) * dx + (py - s.ay) * dy) / len2));
  return Math.hypot(px - (s.ax + t * dx), py - (s.ay + t * dy));
}

/**
 * Liang–Barsky: does the segment enter the axis-aligned box at all?
 *
 * Written out rather than looped over two four-element arrays it allocated
 * per call: the badge placer calls this several million times per sheet, and
 * an allocation-free inner loop is the right shape for that even though the
 * measured saving here was inside the noise (2026-09-03, finding 7).
 */
function segmentHitsBox(s: Segment, box: Box, pad: number): boolean {
  let t0 = 0;
  let t1 = 1;
  const dx = s.bx - s.ax;
  const dy = s.by - s.ay;
  // One clip per edge: p is the direction against the edge's outward normal,
  // q the signed distance from the origin to it.
  const clip = (p: number, q: number): boolean => {
    if (p === 0) return q >= 0;
    const t = q / p;
    if (p < 0) {
      if (t > t0) t0 = t;
    } else if (t < t1) {
      t1 = t;
    }
    return true;
  };
  return (
    clip(-dx, s.ax - (box[0] - pad)) &&
    clip(dx, box[2] + pad - s.ax) &&
    clip(-dy, s.ay - (box[1] - pad)) &&
    clip(dy, box[3] + pad - s.ay) &&
    t0 <= t1
  );
}

function segmentsCross(a: Segment, b: Segment): boolean {
  const side = (px: number, py: number, qx: number, qy: number, rx: number, ry: number) =>
    (qx - px) * (ry - py) - (qy - py) * (rx - px);
  const d1 = side(a.ax, a.ay, a.bx, a.by, b.ax, b.ay);
  const d2 = side(a.ax, a.ay, a.bx, a.by, b.bx, b.by);
  const d3 = side(b.ax, b.ay, b.bx, b.by, a.ax, a.ay);
  const d4 = side(b.ax, b.ay, b.bx, b.by, a.bx, a.by);
  return d1 > 0 !== d2 > 0 && d3 > 0 !== d4 > 0;
}

function boxesTouch(a: Box, b: Box, pad: number): boolean {
  return !(a[2] + pad < b[0] || b[2] + pad < a[0] || a[3] + pad < b[1] || b[3] + pad < a[1]);
}

/**
 * The leader a badge at `box` would draw from `anchorBox`, or undefined when
 * none is drawn. MUST agree with keyLeaderElement and with renderPlate's
 * `candidateIndex >= NEAR_CANDIDATE_COUNT` gate — the placer is checking the
 * line the sheet will actually carry, so a second formula here would gate on
 * a leader that does not exist (ruling 9, 2026-09-03).
 */
function badgeLeaderSegment(anchorBox: Box, box: Box, candidateIndex: number): Segment | undefined {
  if (candidateIndex < NEAR_CANDIDATE_COUNT) return undefined;
  const ax = (anchorBox[0] + anchorBox[2]) / 2;
  const ay = (anchorBox[1] + anchorBox[3]) / 2;
  const bx = box[0] < ax ? box[2] : box[0];
  const by = (box[1] + box[3]) / 2;
  if (Math.hypot(bx - ax, by - ay) < 12) return undefined;
  return { ax, ay, bx, by };
}

interface BadgeSeat {
  placement: LabelPlacement;
  violations: number;
  disc: Disc;
  leader?: Segment;
}

/** One leg of a wall's trace, with its own tight bbox — see WallObstacle. */
interface WallLeg {
  p1: [number, number];
  p2: [number, number];
  bbox: Box;
}

/**
 * A wall/ditch layer's drawn ink, as the DISC placer sees it (2026-09-03,
 * ruling 9 round 4) — `legs` the same pixel trace the renderer drew, cut into
 * its individual segments so a badge far down the coast doesn't pay for a
 * check against the whole curve (a first cut stored one bbox for the WHOLE
 * trace, and a long wall's bbox covers most of the camp, so nearly every
 * badge near it "matched" and the placer walked all ~30 segments for each —
 * measured: 480,000+ segment checks and +350ms on the cold render. Per-leg
 * boxes let the neighbourhood filter (see `near` in `seatBadge`) keep only
 * the few legs actually close to a given badge). `side`/`halfWidths` are
 * what `discClearsWallInk` needs to measure clearance on the correct side.
 * `ownerId` is the featureKey id (`placeId ?? layerId`) this wall's own
 * numeral is keyed under, when it has one — the one badge exempt from this
 * wall's own line.
 */
interface WallObstacle {
  legs: WallLeg[];
  side: 1 | -1;
  halfWidths: [number, number];
  ownerId?: string;
}

function placeKeyBadges(
  // `ownMarker` is the drawn dot this numeral belongs to, where one exists (a
  // layer-anchored item has none). It is the one mark the badge may sit on —
  // ruling 9, 2026-09-03.
  // `ownWalls` are the wall obstacles THIS numeral is keyed to (see
  // WallObstacle.ownerId) — exempt from its own drawn line, the same way
  // `ownMarker` exempts a badge from the dot it numbers.
  inputs: (LabelPlacementInput & { r: number; ownMarker?: Box; ownWalls?: WallObstacle[] })[],
  // `avoidDiscs` seeds the same hard non-overlap check a badge already gets
  // against every OTHER badge — used for zone letters (`plate-zone-letter`
  // discs), which share the badge's circular register but are placed
  // independently, at their zone's own centroid, before any numeral is laid.
  // Without this a zone letter is only a soft `placedBoxes` cost, the same as
  // any other reserved ink, and a numeral can still win a spot on top of it
  // when every clear candidate is worse on other grounds (stage 5c review fix,
  // 2026-09-02: badge 8 on zone A).
  // `avoidMarkers` is every drawn mark on the sheet: a hard obstacle for the
  // discs and the leaders both, where `markerBoxes` stays what it was, the
  // soft cost every label solver on this sheet already pays.
  // `avoidLabelBoxes` are the centred area names (see centredLabelBox): they
  // cannot move, and a numeral has three hundred seats to choose from, so the
  // numeral is the one that yields.
  // `avoidWater` is the schematic register's open water (ruling 5): a HARD
  // obstacle for a disc, and only for a disc. A numeral drawn on the bay
  // asserts a feature where the sheet draws sea, which is the same false claim
  // the name solver already refuses to make. A LEADER may cross water — it
  // makes no claim, it only points — and forbidding it would leave a numeral
  // whose mark stands on a spit with nowhere on the ladder to go.
  // `avoidWalls` is every fortification's own drawn ink (ruling 9 round 4,
  // 2026-09-03): a HARD obstacle for a disc, same as water — a numeral is
  // never checked against it on a candidate whose input names it as one of
  // `ownWalls`. A LEADER may cross a wall — ruling 9 forbids a leader crossing
  // a badge, a pin or another leader, never linework, and the citadel's gates
  // stand ON the wall ring their leaders must reach.
  options: LabelPlacementOptions & {
    avoidDiscs?: Disc[];
    avoidMarkers?: Box[];
    avoidLabelBoxes?: Box[];
    avoidWater?: Box[];
    avoidWalls?: WallObstacle[];
    /**
     * Lay the sheet ONCE, in the first order, and skip the search over the
     * rest. Used by the reservation pass (see renderPlate): its seats are
     * never drawn — they exist only so the name solver keeps clear of where
     * the numerals will go — and paying the full order search twice per render
     * cost the cold schematic sheet 960ms against 525 for a set of boxes
     * nothing reads back (measured, 2026-09-03).
     */
    firstOrderOnly?: boolean;
  },
): BadgeSeat[] {
  const markerBoxes = options.markerBoxes ?? [];
  const avoidMarkers = options.avoidMarkers ?? [];
  const avoidLabelBoxes = options.avoidLabelBoxes ?? [];
  const avoidWater = options.avoidWater ?? [];
  const avoidWalls = options.avoidWalls ?? [];
  const zoneDiscs = options.avoidDiscs ?? [];
  const reservedBoxes = options.placedBoxes ?? [];

  /**
   * The best seat for one numeral against a given obstacle set. `discs` and
   * `leaders` are what the REST of the sheet carries — never this badge's own
   * — so the same function serves the first pass and the repair pass below.
   */
  const seatBadge = (
    input: (typeof inputs)[number],
    discs: Disc[],
    leaders: Segment[],
    placed: Box[],
    // The last-resort ladder (2026-09-03 review, finding 6). Doubling the
    // angular resolution and halving the rung spacing is four times the
    // candidates, which is not worth paying for thirty-two badges that are
    // already clear — but a badge with nowhere to sit is about to come OFF the
    // sheet, and in a cluster the corridor that exists is a few px wide, which
    // is exactly what a coarse ladder steps over. Paid only for the failures.
    dense = false,
  ): BadgeSeat | undefined => {
    const [x1, y1, x2, y2] = input.anchorBox;
    const cx = (x1 + x2) / 2;
    const cy = (y1 + y2) / 2;
    const half = input.fontSize * 0.36;
    // Nothing further from the mark than the longest escape ring can bear on
    // this badge, so every obstacle list is filtered to a neighbourhood ONCE
    // per badge rather than re-scanned per candidate — three hundred
    // candidates against a whole sheet's reserved ink is otherwise the
    // difference between a 40ms render and a three-second one (measured,
    // 2026-09-03).
    const near = (box: Box) =>
      box[0] <= cx + BADGE_NEIGHBOURHOOD &&
      box[2] >= cx - BADGE_NEIGHBOURHOOD &&
      box[1] <= cy + BADGE_NEIGHBOURHOOD &&
      box[3] >= cy - BADGE_NEIGHBOURHOOD;
    const nearDiscs = discs.filter((d) => near([d.cx - d.r, d.cy - d.r, d.cx + d.r, d.cy + d.r]));
    const nearLeaders = leaders.filter((l) => pointSegmentDistance(cx, cy, l) <= BADGE_NEIGHBOURHOOD);
    const nearPlaced = placed.filter(near);
    const nearLabels = avoidLabelBoxes.filter(near);
    const nearWater = avoidWater.filter(near);
    // Flattened to LEGS, not walls (see WallObstacle's own comment): a badge
    // near one bend of a long wall must not pay for every OTHER leg of it.
    const nearWallLegs = avoidWalls.flatMap((w) =>
      input.ownWalls?.includes(w)
        ? []
        : w.legs.filter((l) => near(l.bbox)).map((l) => {
            // The leg's box grown by the widest it can be from a disc centre
            // and still touch: a centre outside it clears the leg without the
            // projection (the legs of a city plan are many and short).
            const pad = Math.max(w.halfWidths[0], w.halfWidths[1]) + input.r;
            const hit: Box = [l.bbox[0] - pad, l.bbox[1] - pad, l.bbox[2] + pad, l.bbox[3] + pad];
            return { p1: l.p1, p2: l.p2, side: w.side, halfWidths: w.halfWidths, hit };
          }),
    );
    const nearMarkerBoxes = markerBoxes.filter(near);
    const foreignMarkers = avoidMarkers.filter((m) => m !== input.ownMarker && near(m));
    // A leader BEGINS at its own mark, and on the schematic sheet eight pairs
    // of marks physically overlap — the citadel cluster puts eleven dots
    // inside 25px, closer together than their own 2.6px radius. A leader out
    // of one of those starts inside its neighbour whatever direction it takes,
    // so no placement could clear it, and counting it would only make the
    // solver give up and overlap something it COULD have avoided. Ruling 9
    // says a leader never CROSSES a pin; a line whose origin already lies
    // inside a mark is not crossing the sheet to reach it. Marks sitting on
    // each other is a fact about the poem's own positions, and this module
    // does not get to move them (2026-09-03).
    //
    // Tested against the box AS THE HIT TEST PADS IT. The two used to disagree
    // by BADGE_CLEARANCE, and 0.4px of disagreement cost the sheet a numeral:
    // the mid-plain fig tree stands 0.3px above the top edge of the tomb of
    // Ilos's mound, so every leader it drew "hit" the padded mound while the
    // unpadded exemption said the line had not started inside it. There was no
    // seat anywhere on the sheet, and badge 27 was dropped.
    const originInside = (b: Box) =>
      cx >= b[0] - BADGE_CLEARANCE &&
      cx <= b[2] + BADGE_CLEARANCE &&
      cy >= b[1] - BADGE_CLEARANCE &&
      cy <= b[3] + BADGE_CLEARANCE;
    const leaderMarkers = foreignMarkers.filter((m) => !originInside(m));
    const extra: LabelCandidate[] = [];
    for (const gap of BADGE_FAR_GAPS) {
      extra.push(
        { position: 'NE', x: x2 + gap, y: y1 + half, anchor: 'start' },
        { position: 'E', x: x2 + gap, y: cy + half, anchor: 'start' },
        { position: 'N', x: cx, y: y1 - gap, anchor: 'middle' },
        { position: 'S', x: cx, y: y2 + gap + input.fontSize * 0.72, anchor: 'middle' },
        { position: 'W', x: x1 - gap, y: cy + half, anchor: 'end' },
        { position: 'NW', x: x1 - gap, y: y1 + half, anchor: 'end' },
        { position: 'SE', x: x2 + gap, y: y2 + gap + input.fontSize * 0.6, anchor: 'start' },
        { position: 'SW', x: x1 - gap, y: y2 + gap + input.fontSize * 0.6, anchor: 'end' },
      );
    }
    // The escape ladder: a disc centred on a ring around the mark. Expressed
    // as a candidate whose labelBox IS the disc's bounding box, so everything
    // downstream (the leader's attachment edge, the reserved box) reads it
    // exactly as it reads a ring candidate.
    const escapes: LabelCandidate[] = [];
    const rungs = dense
      ? [
          ...BADGE_ESCAPE_GAPS.flatMap((gap, i) =>
            i === 0 ? [gap] : [(BADGE_ESCAPE_GAPS[i - 1] + gap) / 2, gap],
          ),
          // Past the ordinary ladder's reach. A leader this long is a bad
          // numeral; it is still a better numeral than an absent one, and only
          // a badge already facing the drop gets to try these rungs.
          ...BADGE_LAST_RESORT_GAPS,
        ]
      : BADGE_ESCAPE_GAPS;
    const dirs = dense ? BADGE_ESCAPE_DIRS * 2 : BADGE_ESCAPE_DIRS;
    for (const gap of rungs) {
      for (let k = 0; k < dirs; k++) {
        // From NE (Imhof's first choice) clockwise, so the ladder keeps the
        // ring order's own preference and stays deterministic.
        const theta = -Math.PI / 4 + (k * 2 * Math.PI) / dirs;
        escapes.push({
          position: 'E',
          x: cx + gap * Math.cos(theta) - input.textWidth / 2,
          y: cy + gap * Math.sin(theta) + input.fontSize * 0.275,
          anchor: 'start',
        });
      }
    }
    const candidates = [...labelCandidates(input.anchorBox, input.fontSize), ...extra, ...escapes];
    let best: BadgeSeat | undefined;
    // Lexicographic, in three tiers: collisions first, then STRAYNESS (see
    // below), then the old numeric penalty. It used to be one number with a
    // 1e9 weight on collisions; a third tier could not be wedged into that
    // without a weight big enough to swamp the penalty and small enough not to
    // reach the collision term, and the penalty is an unbounded area sum.
    let bestCollisions = Infinity;
    let bestStray = Infinity;
    let bestPenalty = Infinity;
    // Collisions only ever add up, and a candidate with more of them than the
    // incumbent is discarded below whatever else it scores, so the counting
    // stops as soon as that is certain. Same answer, fewer tests: inside the
    // Ilios panel a disc is checked against every wall leg of the city plan,
    // and most of six hundred escape rungs land on a wall (2026-10-09).
    candidates: for (let index = 0; index < candidates.length; index++) {
      const candidate = candidates[index];
      const box = labelBox(candidate, input.textWidth, { size: input.fontSize });
      const bcx = (box[0] + box[2]) / 2;
      const bcy = (box[1] + box[3]) / 2;
      const reach = Math.hypot(bcx - cx, bcy - cy);
      // Dominance, tested before anything is measured. `penalty` below is
      // `reach * 60` plus terms that are all non-negative, so a candidate
      // further from the mark than the incumbent's whole penalty allows cannot
      // win on penalty — and against an incumbent that is already clear and
      // not stray it has nothing else to win on. Most badges find a clean near
      // seat in the first eight candidates, so this skips most of a 600-rung
      // escape ladder without changing a single answer (2026-09-03 review,
      // finding 7 — the cold render was tripled by ruling 9's search).
      if (bestCollisions === 0 && bestStray === 0 && reach * 60 >= bestPenalty) continue;
      const circle: Box = [bcx - input.r, bcy - input.r, bcx + input.r, bcy + input.r];
      const leader = badgeLeaderSegment(input.anchorBox, box, index);
      // Ruling 9's claims, COUNTED rather than short-circuited: a sheet with
      // no clear seat anywhere still takes the least-bad candidate instead of
      // the first one tried, and the count is what the repair pass improves on.
      let violations = 0;
      // The nearest thing on the sheet that is NOT this numeral's own mark.
      // Tracked in the loops that already walk those obstacles, so it costs
      // nothing extra. See `stray` below.
      let nearestForeign = Infinity;
      for (const other of nearDiscs) {
        // Both tests, because they catch different failures: the box overlap
        // is what E4 has always asserted (two discs whose bounding squares
        // touch corner to corner read as crowded even where the circles
        // clear), the centre distance is ruling 9's own claim about the discs.
        const gap = Math.hypot(bcx - other.cx, bcy - other.cy);
        if (gap < nearestForeign) nearestForeign = gap;
        if (
          boxesOverlap(circle, [other.cx - other.r, other.cy - other.r, other.cx + other.r, other.cy + other.r], BADGE_CLEARANCE) ||
          gap < input.r + other.r + BADGE_CLEARANCE
        ) {
          violations++;
        }
        if (leader && pointSegmentDistance(other.cx, other.cy, leader) < other.r + BADGE_CLEARANCE) violations++;
      }
      for (const marker of foreignMarkers) {
        const mx = Math.max(marker[0], Math.min(bcx, marker[2]));
        const my = Math.max(marker[1], Math.min(bcy, marker[3]));
        const gap = Math.hypot(bcx - mx, bcy - my);
        if (gap < nearestForeign) nearestForeign = gap;
        if (boxesTouch(circle, marker, BADGE_CLEARANCE)) violations++;
      }
      for (const name of nearLabels) if (boxesTouch(circle, name, BADGE_CLEARANCE)) violations++;
      // Ruling 5's water rule, on the disc only (see `avoidWater`).
      for (const wet of nearWater) if (boxesTouch(circle, wet, BADGE_WATER_CLEARANCE)) violations++;
      // `nearestForeign` is complete by here (it is read only for a candidate
      // that survives), so an early exit cannot change the stray tier.
      if (violations > bestCollisions) continue;
      // Ruling 9 round 4's wall rule, on the disc only (see `avoidWalls`) — a
      // LEADER may still cross a wall, same as it crosses a route or a
      // contour.
      for (const leg of nearWallLegs) {
        if (bcx < leg.hit[0] || bcx > leg.hit[2] || bcy < leg.hit[1] || bcy > leg.hit[3]) continue;
        if (!wallLegClears(leg.p1[0], leg.p1[1], leg.p2[0], leg.p2[1], leg.side, leg.halfWidths, bcx, bcy, input.r)) {
          violations++;
          if (violations > bestCollisions) continue candidates;
        }
      }
      if (leader) {
        for (const marker of leaderMarkers) if (segmentHitsBox(leader, marker, BADGE_CLEARANCE)) violations++;
        // Leaders were never checked against the names (2026-09-03 review,
        // finding 4) — the discs yielded to them and the lines went straight
        // through, four of them through "Ilios". A leader whose mark is ALREADY
        // under a name is exempt, by the same argument the pins get: the line
        // starts inside, so no seat could keep it out, and the citadel's gates
        // all stand under that word.
        for (const name of nearLabels) {
          if (originInside(name)) continue;
          if (segmentHitsBox(leader, name, BADGE_CLEARANCE)) violations++;
        }
      }
      for (const other of nearLeaders) {
        // A disc dropped onto a leader already drawn is the same defect seen
        // from the other side, and the first pass only sees it here: the badge
        // that owns that leader was placed before this one existed.
        if (pointSegmentDistance(bcx, bcy, other) < input.r + BADGE_CLEARANCE) violations++;
        if (leader && segmentsCross(leader, other)) violations++;
      }
      // Finding 6 (2026-09-03 review): a badge's own radius is the padding it
      // needs from the frame, not a flat few px — a two-digit numeral's disc
      // is wider than INSET_BADGE_MARGIN, so the flat constant let one sit
      // tight to the panel edge (badge 29, Batieia). `options.margin` still
      // sets the floor (LABEL_MARGIN on the map face, already bigger than any
      // radius), so the face pass is unchanged.
      const offView = offViewBoxArea(box, options.width, options.height, Math.max(options.margin, input.r));
      const collisions = violations + (offView > 0 ? 1 : 0);
      // A candidate that already collides more than the incumbent cannot win
      // whatever its penalty is (the comparison is collisions-major), so the
      // cost of measuring the penalty — a scan of every reserved box near the
      // mark, three hundred times per badge — is simply not paid for it.
      if (collisions > bestCollisions) continue;
      // Strayness (2026-09-03 review, finding 5). A numeral that ends up
      // closer to somebody else's pin than to its own has stopped pointing at
      // its own feature and started pointing at a neighbour's — badge 21 flew
      // 173px off the tomb of Hector and landed in the ford cluster, where a
      // reader reads it as the ford's number. Ranked BELOW collisions (a
      // strayless seat that overlaps is still worse) and ABOVE every
      // distance/ink cost, so it only ever decides between clear seats.
      const stray = nearestForeign < reach ? 1 : 0;
      if (collisions === bestCollisions && stray > bestStray) continue;
      // The same dominance argument as above, now that the two tiers over the
      // penalty are actually known: a candidate that ties on both and is
      // already further from its mark than the incumbent's whole penalty
      // allows cannot win, so it never pays for the penalty — which is a scan
      // of five hundred reserved boxes, and by far the most expensive thing in
      // this loop (2026-09-03 review, finding 7).
      if (collisions === bestCollisions && stray === bestStray && reach * 60 >= bestPenalty) continue;
      const labelOverlap = nearPlaced.reduce((total, other) => total + overlapArea(box, other), 0);
      const markerOverlap = nearMarkerBoxes.reduce((total, marker) => total + overlapArea(box, marker), 0);
      // Distance from the mark is a cost, not just a tiebreak (ruling 9,
      // 2026-09-03). A numeral is a pointer: the further it sits from the pin
      // it numbers, the less it points, and every leader it needs to say so is
      // one more line the numerals after it have to dodge. Weighted so a badge
      // crosses a couple of px^2 of reserved ink rather than fly 50px further
      // (`reach`, measured above with the dominance test).
      // (A badge off the neatline is not clear either — flinging a numeral
      // past the frame to dodge a pin trades one defect for a worse one, so an
      // off-frame seat already counted as a collision of its own, above.)
      const penalty = offView * 10_000 + labelOverlap * 1_000 + markerOverlap * 100 + reach * 60 + index / 1_000;
      const wins =
        collisions < bestCollisions ||
        (collisions === bestCollisions && (stray < bestStray || (stray === bestStray && penalty < bestPenalty)));
      if (wins) {
        bestCollisions = collisions;
        bestStray = stray;
        bestPenalty = penalty;
        best = {
          placement: { id: input.id, candidate, candidateIndex: index, box, penalty },
          violations: collisions,
          disc: { cx: bcx, cy: bcy, r: input.r },
          leader,
        };
      }
    }
    return best;
  };

  // Ruling 9 (2026-09-03). Greedy placement is order-dependent, and no single
  // order clears every sheet: laid in numeral order the citadel leaves badges
  // 16 and 21 with crossing leaders, and neither can fix it alone — each one's
  // only clear seat is where the other is standing. So the sheet is laid three
  // times, in three orders, and the best result wins. Each order is a
  // different heuristic, and the comparison below is a machine count, so an
  // added order can only ever improve the answer — at the price of a whole
  // extra lay-out, which is why there are three and not six.
  const markerCentre = (m: Box) => [(m[0] + m[2]) / 2, (m[1] + m[3]) / 2] as const;
  const crowding = inputs.map((input) => {
    const cx = (input.anchorBox[0] + input.anchorBox[2]) / 2;
    const cy = (input.anchorBox[1] + input.anchorBox[3]) / 2;
    return avoidMarkers.filter((m) => {
      const [mx, my] = markerCentre(m);
      return Math.hypot(mx - cx, my - cy) < BADGE_CROWDING_RADIUS;
    }).length;
  });
  const numeralOrder = inputs.map((_, i) => i);
  const orders: number[][] = [
    // Right to left across the sheet. A sweep lets a whole cluster choose in
    // one direction, so each numeral's leader is drawn into ground its
    // neighbours have already left — which is what the citadel needs and what
    // the two scattered orders below never produce. Added when the 2026-09-03
    // review's fixes left the washing-troughs (badge 18) with no clear seat
    // and the drop rule about to take it off the sheet; on the live sheet this
    // is the order that wins.
    [...numeralOrder].sort((a, b) => inputs[b].anchorBox[0] - inputs[a].anchorBox[0] || a - b),
    // Most-crowded-first is the standard heuristic for a packing problem: the
    // numerals with the fewest options choose while there is still room.
    [...numeralOrder].sort((a, b) => crowding[b] - crowding[a] || a - b),
    // Numeral order: a third heuristic that is neither a sweep nor a crowding
    // rank. (A fourth, its reverse, and two more sweep directions were each
    // measured on 2026-09-03 to change nothing on the live sheet while costing
    // 100-350ms of the cold render, so they are not here.)
    numeralOrder,
  ];

  /** How far a seat's disc sits from the mark it numbers. */
  const reachOf = (seat: BadgeSeat, i: number) => {
    const b = inputs[i].anchorBox;
    return Math.hypot(seat.disc.cx - (b[0] + b[2]) / 2, seat.disc.cy - (b[1] + b[3]) / 2);
  };

  const layOut = (idxOrder: number[]): (BadgeSeat | undefined)[] => {
    const seats: (BadgeSeat | undefined)[] = new Array(inputs.length);
    const placed = [...reservedBoxes];
    const discs: Disc[] = [...zoneDiscs];
    const leaders: Segment[] = [];
    for (const i of idxOrder) {
      const seat = seatBadge(inputs[i], discs, leaders, placed);
      seats[i] = seat;
      if (!seat) continue;
      placed.push(seat.placement.box);
      discs.push(seat.disc);
      if (seat.leader) leaders.push(seat.leader);
    }

    // Repair. The pass above is half blind: badge 18 chooses against the
    // eleven discs and leaders laid before it and knows nothing of the
    // fourteen still to come, so it can be left with no clear seat where one
    // exists against the FINISHED sheet. Each still-colliding badge is
    // re-seated against every other badge's committed seat, and kept only when
    // its count of violations strictly falls — which both terminates the loop
    // and stops it trading one overlap for another.
    // Only badges whose neighbourhood has CHANGED are re-seated. A badge that
    // failed to improve against an arrangement will fail again against the
    // same arrangement, and re-deriving that answer for all thirty-two, four
    // rounds deep, was most of the search's cost (2026-09-03 review, finding
    // 7). A badge is dirtied when a seat within reach of it moves; the answer
    // is identical to re-seating everyone, because a badge whose obstacles are
    // unchanged has nothing new to find.
    const anchorCentre = (i: number) => {
      const b = inputs[i].anchorBox;
      return [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2] as const;
    };
    const dirty = inputs.map(() => true);
    for (let round = 0; round < BADGE_REPAIR_ROUNDS; round++) {
      let improved = false;
      for (let i = 0; i < inputs.length; i++) {
        const seat = seats[i];
        if (!dirty[i]) continue;
        dirty[i] = false;
        // A badge that is clear AND already sitting close to its mark has
        // nothing to gain from either rule below, and re-seating all thirty-two
        // every round is most of this pass's cost.
        if (!seat || (seat.violations === 0 && reachOf(seat, i) <= BADGE_TIGHTEN_MARGIN * 2)) continue;
        const otherDiscs = [...zoneDiscs];
        const otherLeaders: Segment[] = [];
        const otherBoxes = [...reservedBoxes];
        for (let j = 0; j < seats.length; j++) {
          const s = seats[j];
          if (!s || j === i) continue;
          otherDiscs.push(s.disc);
          otherBoxes.push(s.placement.box);
          if (s.leader) otherLeaders.push(s.leader);
        }
        const reseated = seatBadge(inputs[i], otherDiscs, otherLeaders, otherBoxes);
        if (!reseated) continue;
        // Two reasons to take the new seat. Fewer collisions, obviously. And
        // a materially SHORTER leader at no cost in collisions: the order
        // search below picks whichever pass leaves the sheet cleanest, and the
        // order that wins can perfectly well have sent a numeral that was
        // never in trouble sixty px out for nothing. A numeral far from its
        // pin is a numeral that has stopped pointing (ruling 9, 2026-09-03).
        // Distance is measured from the mark, not read off the score, so the
        // comparison is between two seats and not between two obstacle sets;
        // and it must IMPROVE by a real margin, which is what terminates the
        // loop.
        const closer = reachOf(reseated, i) < reachOf(seat, i) - BADGE_TIGHTEN_MARGIN;
        if (reseated.violations < seat.violations || (reseated.violations === seat.violations && closer)) {
          seats[i] = reseated;
          improved = true;
          const [ax, ay] = anchorCentre(i);
          for (let j = 0; j < inputs.length; j++) {
            if (j === i) continue;
            const [bx, by] = anchorCentre(j);
            // Two marks further apart than twice the neighbourhood cannot see
            // each other's seats, whatever ring either badge is sitting on.
            if (Math.hypot(bx - ax, by - ay) <= BADGE_NEIGHBOURHOOD * 2) dirty[j] = true;
          }
        }
      }
      if (!improved) break;
    }

    return denseRepair(seats);
  };

  /**
   * Last resort, for the badges every round above still leaves overlapping:
   * the same re-seat against the finished sheet, on the dense ladder. A badge
   * that fails here is dropped from the map face by renderPlate, so this is
   * the last thing between a numeral and not being drawn at all — worth four
   * times the candidates, for the one or two badges that get here (2026-09-03
   * review, finding 6).
   */
  const denseRepair = (seats: (BadgeSeat | undefined)[]): (BadgeSeat | undefined)[] => {
    for (let i = 0; i < inputs.length; i++) {
      const seat = seats[i];
      const stranded = seat && seat.violations === 0 && reachOf(seat, i) > BADGE_STRANDED_REACH;
      if (!seat || (seat.violations === 0 && !stranded)) continue;
      const otherDiscs = [...zoneDiscs];
      const otherLeaders: Segment[] = [];
      const otherBoxes = [...reservedBoxes];
      for (let j = 0; j < seats.length; j++) {
        const s = seats[j];
        if (!s || j === i) continue;
        otherDiscs.push(s.disc);
        otherBoxes.push(s.placement.box);
        if (s.leader) otherLeaders.push(s.leader);
      }
      const reseated = seatBadge(inputs[i], otherDiscs, otherLeaders, otherBoxes, true);
      if (!reseated) continue;
      if (reseated.violations < seat.violations) seats[i] = reseated;
      // A numeral out past BADGE_STRANDED_REACH is clear but barely pointing,
      // and it is worth the dense ladder to ask whether the coarse one stepped
      // over a corridor nearer its mark. Taken only when it is no worse.
      else if (stranded && reseated.violations === 0 && reachOf(reseated, i) < reachOf(seat, i) - BADGE_TIGHTEN_MARGIN) {
        seats[i] = reseated;
      }
    }
    return seats;
  };

  // A machine count, never a matter of taste: the collisions the sheet still
  // carries, and — between two orders that both leave none — how far the
  // numerals ended up from the marks they number. The second term was added on
  // 2026-09-03: with the review's constraints in, more than one order can
  // reach zero collisions, and "the first that did" sent the great tower of
  // Ilios 175px across the sheet when another order seats it at 45.
  const cost = (candidate: (BadgeSeat | undefined)[]) =>
    candidate.reduce((total, s, i) => total + (s ? s.violations * 1e6 + reachOf(s, i) : 0), 0);
  let seats = layOut(orders[0]);
  let seatsCost = cost(seats);
  for (let i = 1; i < orders.length && !options.firstOrderOnly; i++) {
    const alternative = layOut(orders[i]);
    const alternativeCost = cost(alternative);
    if (alternativeCost < seatsCost) {
      seats = alternative;
      seatsCost = alternativeCost;
    }
  }

  // Seats, not placements: a seat carries the count of collisions it still
  // has, and renderPlate needs that to drop a numeral it cannot place clear
  // rather than draw it on top of something (2026-09-03 review, finding 6).
  return seats.filter((s): s is BadgeSeat => !!s);
}

// ── The placement cache (2026-09-03 review, finding 7) ────────────────────
// Ruling 9's search is expensive: three deterministic orders, four repair
// rounds, six hundred candidates a badge, twice over (before and after the
// names) — measured at ~420ms for the Trojan-plain schematic sheet against
// ~50ms before ruling 9. The reader pays that per BOOK: Reader.svelte re-renders
// the schematic sheet for every Iliad book because `idPrefix` carries the
// book number, while the places are corpus-wide and the plate object is the
// one fetched once. Nothing about the seats depends on `idPrefix`, so the
// SOLUTION is cached and the SVG rebuilt from it.
//
// Keyed on the plate OBJECT (a WeakMap), not on `plate.id` as the review
// suggested: ids are not unique in practice — the test suite alone builds a
// dozen different sheets called `test-plate` — and a string key would hand one
// of them another's seats, silently. The object key cannot collide, releases
// with the plate, and hits exactly where it needs to (Reader.svelte holds one
// schematic plate for the session). The inner key covers the only other input
// that moves anything: which places resolve, and where.
interface BadgePlacementSolution {
  zoneLetters: { letter: string; x: number; y: number }[];
  pass1: LabelPlacement[];
  pass2: LabelPlacement[];
  /** The numerals seated inside a projected-window inset (ruling 10). */
  insets: LabelPlacement[];
}
const BADGE_SOLUTION_CACHE_LIMIT = 4;
const badgeSolutionCache = new WeakMap<Plate, Map<string, BadgePlacementSolution>>();

// The obstacle-bearing layers a moved anchor can silently stale the cache
// against (2026-09-03, ruling 9 round 3, Grok finding 4): a tumulus, a ship
// row and a wall are the three kinds `renderPlate` turns into glyph/wall
// obstacles for the badge placer (see `glyphBoxes`/`wallBoxes` above). Their
// OWN geometry — not just which places resolve where — decides whether a
// cached seat is still honest.
const BADGE_CACHE_LAYER_KINDS = new Set<LayerKind>(['tumulus', 'shipRow', 'wall']);

function badgeLayerSignature(plate: Plate): string {
  return plate.layers
    .filter((l) => BADGE_CACHE_LAYER_KINDS.has(l.kind))
    .map((l) => `${l.id}@${(l.path ?? l.baseline ?? l.trace ?? []).map((p) => p.join(',')).join(';')}`)
    .join('|');
}

function badgeSolutionKey(plate: Plate, places: PlatePlace[]): string {
  // Id AND anchor: two calls with the same id list but a moved anchor are two
  // different sheets, and a key that could not tell them apart would be a
  // wrong-drawing bug rather than a slow one.
  //
  // Widened (2026-09-03, ruling 9 round 3, Grok finding 4) with
  // `badgeLayerSignature`: the cache is keyed on the plate OBJECT (see above),
  // so mutating `plate.layers` in place — moving a tumulus, redrawing a ship
  // row, re-tracing a wall — on that SAME object left the inner key
  // unchanged (it only ever looked at `places`) and served a stale seat
  // computed against the OLD geometry. Measured: moving the Callicolone
  // mound and re-rendering kept badge 32 exactly where the first render put
  // it, still centred on where the mound used to be.
  return (
    places.map((p) => `${p.id}@${(p.plateAnchors?.[plate.id] ?? p.coords ?? []).join(',')}`).join('|') +
    '::' +
    badgeLayerSignature(plate)
  );
}

// A label eligible for suppression (LabelRequest.priority set) is dropped
// once its own box is covered this much by already-placed labels — a third
// or more of the name simply isn't there to read. Below this it keeps its
// placement, exactly like every label that never opted into suppression at
// all.
const SUPPRESS_OVERLAP_FRACTION = 0.4;

interface LabelRequest {
  id: string;
  text: string;
  role: LabelRole;
  /** The feature point a leader would run to, and the box a pin's label must clear. */
  anchorBox: Box;
  /** Area features are set at their own centre rather than beside a point (Axis Maps: "visually centred"). */
  centred?: boolean;
  /** A conjectural position: italic name plus a dashed leader (docs/TROAD-CARTOGRAPHY.md §6). */
  conjectural?: boolean;
  /**
   * A linear feature's own projected run. When the name fits along it, it is
   * set ON the line with <textPath> — a river is named along its channel, not
   * beside a dot in the middle of its bounding box.
   */
  path?: [number, number][];
  /** Stable element id for that path when it is emitted into <defs>. Required with `path`. */
  pathId?: string;
  /** Overlays onto `LABEL_STYLES[role]` — currently only settlement rank (see SETTLEMENT_RANK_STYLE). Absent for every existing caller: zero behaviour change unless set. */
  styleOverride?: Partial<LabelStyle>;
  /**
   * Opt-in suppression eligibility (item 7, 2026-08-10): a LOWER number is
   * higher priority. Absent (every existing caller — schematic-plate places,
   * every layer name) means what it always meant: this name is NEVER
   * dropped, however crowded the sheet — the file's own long-standing
   * anti-omission stance ("Silently deleting a place name... is exactly the
   * class of quiet omission CLAUDE.md's honesty rule exists to prevent").
   * Setting it makes a label ELIGIBLE to be dropped, and only when its own
   * best candidate is still badly overlapped (see SUPPRESS_OVERLAP_FRACTION)
   * — never merely for being present on a crowded sheet. A suppressed label
   * is reported, not silently vanished: see `suppressed` in layoutLabels's
   * return and `PlateResult.suppressedLabels`.
   */
  priority?: number;
  /** Default 1. Tier 2 is tagged on the emitted text; the library does not hide it. */
  labelTier?: 1 | 2;
  /** "small" uses LABEL_STYLES.minor; omit or "base" keeps the role default. */
  labelSize?: 'small' | 'base';
  /**
   * Projected polygon of an area feature (stage 5c). When `centred`, a
   * colliding centroid falls through interior samples of this polygon
   * rather than sitting on reserved ink.
   */
  area?: [number, number][];
  /**
   * A layer-group name's hover text (Plate.layerGroups): emitted as the
   * label's own <title>, with class `plate-label-tradition`.
   */
  hover?: string;
  /**
   * The name is itself the hover/focus target (a site with no dot of its
   * own): it carries `plate-tradition-target`, role="img" and `hover` as its
   * aria-label, which a viewer makes focusable.
   */
  hoverTarget?: boolean;
}

/**
 * A block of drawing the lettering must keep off. `layerId` names the layer it
 * came from, where one is known — see the owner exemption in layoutLabels.
 */
interface ReservedBox {
  box: Box;
  layerId?: string;
  /** When set, this reservation binds only centred area names (stage 5c). */
  areaOnly?: boolean;
}

function polylineLength(pts: [number, number][]): number {
  let total = 0;
  for (let i = 0; i + 1 < pts.length; i++) total += Math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]);
  return total;
}

// A name set along a path reads upside-down and backwards wherever the path
// runs right-to-left. The dossier's advice is explicit: never use
// `side="right"` — reverse the path instead. Direction is judged on the run's
// net displacement, so one wiggle mid-course doesn't flip the whole name.
export function orientPathForReading(pts: [number, number][]): [number, number][] {
  const dx = pts[pts.length - 1][0] - pts[0][0];
  return dx < 0 ? [...pts].reverse() : pts;
}

// A stored river is an OSM polyline sampled every ~10-20m, which on a river
// with a genuine tight meander can put a dozen vertices inside a single
// glyph's width. Fine for the drawn LINE — a viewer's eye integrates
// continuous curvature over a whole stroke — but ruinous for a name riding
// it: `method="align"` rotates every glyph to the path's LOCAL tangent, and
// that many almost-coincident vertices each contributing their own direction
// makes the letters flutter and overlap (2026-08-10, LOOK gate: "Scamander"
// scattered into "am / d / e / r" down the Trojan-plain sheet's river). Corner
// rounding (smoothPathD) does not fix this — it rounds the SAME noisy corners,
// it does not remove them. This drops any vertex closer than `minDist` to the
// last one KEPT, which is the textPath guide's own business, never the
// visible line's: the guide only has to carry a smoothly turning tangent
// under a dozen or so letters, not survey the river.
const TEXTPATH_GUIDE_MIN_SEGMENT = 10;

function thinForTextPathGuide(points: [number, number][], minDist = TEXTPATH_GUIDE_MIN_SEGMENT): [number, number][] {
  if (points.length <= 2) return points;
  const out: [number, number][] = [points[0]];
  for (let i = 1; i < points.length - 1; i++) {
    const last = out[out.length - 1];
    if (Math.hypot(points[i][0] - last[0], points[i][1] - last[1]) >= minDist) out.push(points[i]);
  }
  out.push(points[points.length - 1]);
  return out;
}

function cumulativeLengths(points: [number, number][]): number[] {
  const cum = [0];
  for (let i = 0; i + 1 < points.length; i++) {
    cum.push(cum[i] + Math.hypot(points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1]));
  }
  return cum;
}

function pointAtLength(points: [number, number][], cum: number[], len: number): [number, number] {
  const total = cum[cum.length - 1];
  const target = Math.max(0, Math.min(total, len));
  for (let i = 0; i + 1 < points.length; i++) {
    if (target <= cum[i + 1] || i === points.length - 2) {
      const segLen = cum[i + 1] - cum[i];
      const t = segLen > 0 ? (target - cum[i]) / segLen : 0;
      return [points[i][0] + (points[i + 1][0] - points[i][0]) * t, points[i][1] + (points[i + 1][1] - points[i][1]) * t];
    }
  }
  return points[points.length - 1];
}

// Where along a path a name reads most cleanly. Thinning the guide (above)
// fixes vertex-level noise; it does nothing for genuine curvature at the
// scale of the text itself — a river that bends through its own middle turns
// "Scamander" set dead-centre into a scattered, overlapping S (2026-08-10,
// LOOK gate). `method="align"` rotates every glyph to the LOCAL tangent, so
// what actually matters is not the path's overall length (the existing
// length check above) but how STRAIGHT the specific stretch under the text
// is. Candidates are tried centre-out, closest to 50% first, so a genuinely
// straight river keeps its name dead centre and only a bend gets nudged off
// it — never further than it has to be. `straightness` is chord/arc over the
// window the text would occupy; 1.0 is a straight line, lower means more bend.
const PATH_LABEL_OFFSET_CANDIDATES = [0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74];
const PATH_LABEL_STRAIGHT_ENOUGH = 0.97;

function bestPathLabelOffset(points: [number, number][], textWidth: number): { frac: number; point: [number, number] } {
  const cum = cumulativeLengths(points);
  const total = cum[cum.length - 1];
  const half = textWidth / 2;
  let bestFrac = 0.5;
  let bestPoint = pointAtLength(points, cum, total * 0.5);
  let bestStraightness = -1;
  for (const frac of PATH_LABEL_OFFSET_CANDIDATES) {
    const centreLen = total * frac;
    const lo = Math.max(0, centreLen - half);
    const hi = Math.min(total, centreLen + half);
    const arc = hi - lo;
    const p0 = pointAtLength(points, cum, lo);
    const p1 = pointAtLength(points, cum, hi);
    const chord = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
    const straightness = arc > 0 ? chord / arc : 0;
    if (straightness > bestStraightness) {
      bestFrac = frac;
      bestPoint = pointAtLength(points, cum, centreLen);
      bestStraightness = straightness;
    }
    if (straightness >= PATH_LABEL_STRAIGHT_ENOUGH) break;
  }
  return { frac: bestFrac, point: bestPoint };
}

// Knockout width for a label's halo — was 2.5px, an opaque stroke thick
// enough to read as its own shape rather than as a gap cut around the
// letterforms (2026-08-10, landmark-label lane, "kill the white halo").
// 0.65px keeps just enough of a knockout to hold a label legible where it
// crosses a coastline or a contour, tinted to --scene-map-label-halo (the
// map's own background token, not a literal colour) exactly as before.
// Kept as-is for SCHEMATIC plates, whose fills are flat tokens already
// paired against the label inks — see RELIEF_HALO_* for why a geographic
// sheet cannot live with it.
const LABEL_HALO_WIDTH = 0.65;

// Geographic plates only. On a schematic sheet a label sits on one flat
// token fill, so the ink/fill pair can be measured once and holds. On a
// geographic sheet it sits on the 12-step hypsometric relief ramp, and
// there the fixed --text-mid-over---scene-map-label-halo pair the LABEL_STYLES
// comment reasons about is simply not what a reader's eye compares: at
// 0.65px the halo covers about a third of a CSS pixel outside the glyph, far
// too little to BE the label's background, so the real surround is the ramp.
// Measured on rendered pixels (scripts/measure-label-contrast.mjs,
// 2026-08-14) that put 17 of 28 region/feature labels below the 4.5:1 AA
// floor — MOUNT IDA at 2.50:1 and CALLICOLONE at 2.06:1 in dark theme, and
// light no better (MOUNT IDA 4.10:1, THRACIAN SAMOS 4.18:1).
//
// No flat ink can fix it. The dark ramp's pale high steps sit at a relative
// luminance (#86734B, L=0.178) where even PURE WHITE reaches only 4.60:1 and
// pure black only 4.56:1 — the ceiling is below AA from both directions, so
// retuning the ink (or adding a map-only ink token) trades one failing set of
// steps for another. The label has to carry its own background instead.
//
// So the halo is restored to a width that actually covers the surround, and
// the objection that retired the 2.5px version is answered on the other axis:
// that halo was OPAQUE, and an opaque knockout is what reads as its own
// shape. At 0.72 the stroke dims the terrain around the letterforms instead
// of punching a hole in it — the contour hairlines and the ramp step still
// show through it — which is the effect a halo is supposed to have.
//
// Exported so shared/__tests__/plate-map-contrast.test.ts asserts the
// composite these actually produce against the real terrain tokens, rather
// than re-typing the opacity into the test and guarding a number this file
// no longer uses.
export const RELIEF_HALO_WIDTH = 2.6;
export const RELIEF_HALO_OPACITY = 0.72;

// `--plate-schematic-ink` (stage 5a, 2026-09-02): a schematic sheet washes
// every area/relief fill it draws to `Plate.groundOpacity` (renderPlate's
// `plate-ground-wash` group) — labels print over that SOFTENED colour, not
// the ramp step's own full-strength hex. `--text-mid` composited over the
// darkest washed relief step measured 4.36:1 in dark theme, under the AA
// 4.5:1 floor for text (CLAUDE.md's accessibility rule binds in both
// themes, no exception) — and the same compositing puts light theme just
// under it too at the ramp's own top step (4.27:1), a near-miss nobody had
// measured yet. `--plate-schematic-ink` replaces `--text-mid` on a
// schematic sheet's own labels ONLY (see shared/__tests__/plate-map-
// contrast.test.ts's ramp-under-wash suite for the derivation); a geographic
// sheet's `--text-mid` is untouched — its halo is wide/opaque enough to BE
// the background (RELIEF_HALO_WIDTH/OPACITY above), which is why it never
// had this problem.
function schematicInkFill(fill: string, geographic: boolean): string {
  return !geographic && fill === 'var(--text-mid)' ? 'var(--plate-schematic-ink)' : fill;
}

/** Halo paint attributes for a label, per plate kind (see the constants above). */
function haloAttrs(geographic: boolean): string {
  const width = geographic ? RELIEF_HALO_WIDTH : LABEL_HALO_WIDTH;
  const opacity = geographic ? ` stroke-opacity="${RELIEF_HALO_OPACITY}"` : '';
  return `stroke="var(--scene-map-label-halo)" stroke-width="${width}"${opacity} stroke-linejoin="round"`;
}

function textPathElement(
  text: string,
  pathId: string,
  style: LabelStyle,
  role: LabelRole,
  id: string,
  offsetPct: number,
  geographic: boolean,
  tier?: 1 | 2,
): string {
  const tracking = style.tracking ? ` letter-spacing="${round1(style.size * style.tracking)}"` : '';
  // `data-label-for` names the place/layer id this text belongs to (2026-
  // 07-30, plate UX): a viewer component uses it to (a) counter-scale the
  // label against its own anchor under camera zoom rather than the text's
  // rendered bbox, and (b) hide a place's label together with its pin when
  // the certainty filter hides that pin. Not a trusted selector fragment —
  // consumers must match it via dataset comparison (see the id-injection
  // finding on data-layer-id), never interpolate it into a CSS selector.
  const tierClass = tier === 2 ? ' plate-label-tier2' : '';
  const tierAttr = tier === 2 ? ' data-label-tier="2"' : '';
  return (
    `<text class="plate-label plate-label-${role} plate-label-along${tierClass}" data-label-for="${escapeXml(id)}"${tierAttr} ` +
    `font-family="var(--font-ui)" font-size="${style.size}" font-weight="${style.weight}"` +
    `${style.italic ? ' font-style="italic"' : ''}${tracking} fill="${schematicInkFill(style.fill, geographic)}" ` +
    `paint-order="stroke" ${haloAttrs(geographic)} ` +
    `dy="-3.5" style="font-variant-ligatures:none">` +
    // startOffset is normally the run's own straightest window (see
    // bestPathLabelOffset), NOT always dead centre — see that function's
    // comment for why 50% can print a name through a bend.
    `<textPath href="#${pathId}" startOffset="${round1(offsetPct)}%" text-anchor="middle" method="align" spacing="exact">` +
    `${escapeXml(labelText(text, style))}</textPath></text>`
  );
}

function labelElement(
  text: string,
  c: LabelPoint,
  style: LabelStyle,
  role: LabelRole,
  forceItalic: boolean,
  id: string,
  geographic: boolean,
  tier?: 1 | 2,
  hover?: string,
  hoverTarget?: boolean,
): string {
  const italic = style.italic || forceItalic;
  const tracking = style.tracking ? ` letter-spacing="${round1(style.size * style.tracking)}"` : '';
  const tierClass = tier === 2 ? ' plate-label-tier2' : '';
  const tierAttr = tier === 2 ? ' data-label-tier="2"' : '';
  // A layer-group name (see LabelRequest.hover): its own tooltip, and — when
  // no dot carries the site — the focus target too.
  const hoverClass = hover ? ` plate-label-tradition${hoverTarget ? ' plate-tradition-target' : ''}` : '';
  const hoverAttr = hover && hoverTarget ? ` role="img" aria-label="${escapeXml(hover)}"` : '';
  const hoverTitle = hover ? `<title>${escapeXml(hover)}</title>` : '';
  return (
    `<text class="plate-label plate-label-${role}${tierClass}${hoverClass}" data-label-for="${escapeXml(id)}"${tierAttr}${hoverAttr} x="${round1(c.x)}" y="${round1(c.y)}" ` +
    `text-anchor="${c.anchor}" font-family="var(--font-ui)" font-size="${style.size}" ` +
    `font-weight="${style.weight}"${italic ? ' font-style="italic"' : ''}${tracking} ` +
    `fill="${schematicInkFill(style.fill, geographic)}" paint-order="stroke" ${haloAttrs(geographic)}` +
    `>${hoverTitle}${escapeXml(labelText(text, style))}</text>`
  );
}

// A leader from the feature to a name that could not sit against it. Drawn in
// two cases, and the two are visually distinct because they claim different
// things:
//   - DASHED, for a conjectural position: the dash is the claim (this name is
//     attached to a guess), per docs/TROAD-CARTOGRAPHY.md §6;
//   - SOLID hairline, when a crowded sheet pushed the name clear of its own
//     pin: it says nothing about certainty, only "this name belongs to that
//     mark." On the Troad sheet ten places sit inside ~40px around Hisarlik,
//     and the alternative to a leader is dropping names, which the project
//     owner's calibration rules out ("omission is not honesty").
// Never drawn when the name is already touching its feature — a leader across
// 4px is clutter, not information.
// `data-label-for` (2026-09-02, Codex finding): stamped the same as the name
// it belongs to, so a consumer omitting a non-focus label (Reader.svelte's
// postcard `.plate-hidden` pass) can hide its leader in the same query
// instead of leaving a dangling dashed line pointing at nothing once the
// name it explains is gone.
function leaderElement(anchorBox: Box, box: Box, dashed: boolean, id: string, tier?: 1 | 2): string {
  const ax = (anchorBox[0] + anchorBox[2]) / 2;
  const ay = (anchorBox[1] + anchorBox[3]) / 2;
  const bx = box[0] < ax ? box[2] : box[0];
  const by = (box[1] + box[3]) / 2;
  if (Math.hypot(bx - ax, by - ay) < 12) return '';
  // Stamped from the label's OWN tier (stage 5a, 2026-09-02): a zoom-gated
  // consumer (PlatePanel/Reader's Chart Room postcard) hides a tier-2
  // label below its zoom threshold and must hide the dashed/hairline line
  // pointing at it in the same pass — the leader carries no tier of its
  // own otherwise, so without this a hidden tier-2 name would leave its
  // leader dangling on the sheet.
  const tierClass = tier === 2 ? ' plate-leader-tier2' : '';
  const tierAttr = tier === 2 ? ' data-label-tier="2"' : '';
  return (
    `<path class="plate-leader${tierClass}" data-label-for="${escapeXml(id)}"${tierAttr} d="M ${round1(ax)} ${round1(ay)} L ${round1(bx)} ${round1(by)}" ` +
    `fill="none" stroke="var(--text-mid)" stroke-width="0.6" stroke-opacity="${dashed ? 1 : 0.7}"` +
    `${dashed ? ' stroke-dasharray="2 2"' : ''}/>`
  );
}

// Lays out every requested label against the sheet, rejecting candidates that
// leave the neatline or collide with a label already placed. Area (`centred`)
// names are laid first — they are the sheet's background geography and their
// position is meaningful (the shape's own centre), so a point name yields to
// them rather than the other way round.
//
// A name whose candidates all cross the neatline is NOT dropped: it keeps the
// least-cost direction, then clamps it inside the frame. Silently deleting a
// place name off an apparatus map would be exactly the class of quiet omission
// CLAUDE.md's honesty rule exists to prevent — an overlap is visible and fixable,
// an absence is neither.
function layoutLabels(
  requests: LabelRequest[],
  width: number,
  height: number,
  margin: number,
  markerBoxes: LabelBox[],
  // Selects the halo weight the lettering needs: a geographic sheet letters
  // over the hypsometric relief ramp and needs a halo wide enough to be the
  // label's background, a schematic one does not. See RELIEF_HALO_WIDTH.
  geographic: boolean,
  // Geographic plates only (2026-08-10, LOOK-gate catch): a river's textPath
  // GUIDE — the invisible <path> a name rides along — used to be drawn from
  // the RAW stored polyline (`pathD`), while the river's own visible line
  // draws from the smoothed one (smoothPathD, see renderLayer's `lineD`).
  // A geographic river is an OSM polyline sampled every ~100m, noisy enough
  // at that resolution that the raw guide zigzags under a name set along it
  // — every glyph rotates to the local raw tangent (`method="align"`), and
  // the name reads as scattered, rotated fragments instead of a smooth
  // italic running along the visible curve beside it. Only surfaced once a
  // river actually GOT a textPath label rather than being pinned as a
  // settlement (see the settlement-role fix in renderPlate) — nothing on a
  // schematic plate is affected; its guide stays the raw polyline exactly as
  // before, matching every other schematic drawing convention in this file.
  smoothSize?: [number, number],
  // Blocks of drawing a name may not be laid across, carrying a LABEL's weight
  // in the cost function rather than a marker's (2026-08-13). A marker box is a
  // soft preference — ten times cheaper to overprint than another name — which
  // is right for a 5px dot and wrong for a 180 x 34px block of three ranks of
  // ships: "Hut and ship of Nestor" chose to print straight through the ships
  // rather than shift a few pixels away from its neighbour. Reserving them
  // fixes that without re-weighting the solver for every plate in the project.
  //
  // `layerId`, where present, is the layer whose own drawing this box came from
  // (2026-08-14). It buys exactly one exemption, in the textPath branch below:
  // a name set ALONG a line has to be allowed to ride the line it is naming.
  // Everywhere else the reservation binds, including for that layer's own POINT
  // label — which is the fix for "ACHAEAN WALL AND DITCH" printing straight
  // through the wall it names.
  reservedBoxes: ReservedBox[] = [],
  // Open water on a schematic sheet (2026-09-03, ruling 5 rescinded): a SOFT
  // cost for every name except the one lettering this exact body of water
  // (the owner exemption below, same pattern as `layerId` above) — never a
  // reservation, so a name with no clear land seat still gets placed rather
  // than pushed off its own feature. Empty on a geographic sheet, which
  // already draws coastal names over water with a leader by design.
  waterCost: ReservedBox[] = [],
): { markup: string; defs: string; placedBoxes: Box[]; boxes: { id: string; box: LabelBox }[]; suppressed: string[] } {
  const reservedAll = reservedBoxes.filter((r) => !r.areaOnly).map((r) => r.box);
  const reservedArea = reservedBoxes.map((r) => r.box);
  const placed: Box[] = [];
  // Mirrors `placed`, but keeps the request id each box belongs to — the
  // camera (computeCamera) needs "which box is achaean-assembly-place's
  // label" and `placed` alone can't answer that. Only ever gains an entry
  // where `placed` does (the two `placed.push(box)` sites below).
  const boxesById: { id: string; box: LabelBox }[] = [];
  const parts: string[] = [];
  const defs: string[] = [];
  const suppressed: string[] = [];
  const byId = (a: LabelRequest, b: LabelRequest) => codePointCompare(a.id, b.id);
  // Priority (see LabelRequest.priority) orders the non-centred group too, so
  // a high-priority name claims a clean candidate before a low-priority one
  // is even tried — the low-priority request is then the one left holding a
  // bad placement, which is exactly what makes it eligible for suppression
  // below. Every existing caller leaves `priority` unset on every request,
  // so `priorityRank` ties uniformly and this sort is byId, same as before.
  const priorityRank = (r: LabelRequest) => r.priority ?? -Infinity;
  const ordered = [
    ...requests.filter((r) => r.centred).sort(byId),
    ...requests.filter((r) => !r.centred).sort((a, b) => priorityRank(a) - priorityRank(b) || byId(a, b)),
  ];
  // One name, one place on the sheet. A layer and a pin can resolve to the
  // same gazetteer place (the shore layer named `bay-of-troy` and a pin for
  // the bay), and lettering it twice reads as two features.
  const lettered = new Set<string>();

  for (const req of ordered) {
    // Everything this name must clear: the names already laid, plus the drawn
    // linework reserved for it. Recomputed per request only because of the
    // owner exemption below — with no reservations it is `placed`, exactly as
    // before.
    const blocking = [...placed, ...(req.centred ? reservedArea : reservedAll)];
    // Water this name pays a soft cost to sit on — every body except its own
    // (a water body's own name owes nothing for sitting on the water it
    // names; see waterCost's own comment). `req.id` is the layer id for a
    // layer-driven request (the only kind a water body's name ever is), the
    // same id waterCostBoxes was tagged with above.
    const waterBoxesForReq = waterCost.filter((w) => w.layerId !== req.id).map((w) => w.box);
    if (!req.text.trim()) continue;
    const dedupeKey = req.text.trim().toLocaleLowerCase();
    if (lettered.has(dedupeKey)) continue;
    lettered.add(dedupeKey);
    const roleStyle = req.labelSize === 'small' ? LABEL_STYLES.minor : LABEL_STYLES[req.role];
    const style = req.styleOverride ? { ...roleStyle, ...req.styleOverride } : roleStyle;
    const textWidth = estimateLabelWidth(labelText(req.text, style), style);

    // A linear feature is named along its own run whenever the run is long
    // enough to carry the name; otherwise it falls through to point placement
    // below rather than being squeezed onto a stub.
    //
    // A run that CLOSES ON ITSELF is not a line to read a name along, however
    // long it measures. The Trojan-plain schematic's citadel wall is a ring
    // 18px across whose circuit measures 350: "Ilios" set on it came out as
    // single letters strewn round the circle, one of them upside down. Caught
    // by the LOOK gate on 2026-09-03 — the name had been sitting straight only
    // because a numeral badge happened to block this branch, and moving the
    // badges uncovered it. A city is named beside its walls, not around them.
    const closedRun =
      req.path !== undefined &&
      req.path.length > 2 &&
      Math.hypot(req.path[0][0] - req.path[req.path.length - 1][0], req.path[0][1] - req.path[req.path.length - 1][1]) <
        textWidth;
    if (!closedRun && req.path && req.pathId && req.path.length >= 2 && polylineLength(req.path) > textWidth * 1.15) {
      const oriented = orientPathForReading(req.path);
      // Reserve only the stretch the name actually occupies — its own
      // straightest window near the centre (see bestPathLabelOffset), not
      // the whole polyline's bounding box, which for a river crossing the
      // sheet would push every other name out of half the map.
      const { frac, point: mid } = bestPathLabelOffset(oriented, textWidth);
      const box: Box = [mid[0] - textWidth / 2, mid[1] - style.size, mid[0] + textWidth / 2, mid[1] + style.size * 0.3];
      // A name riding its own line is exempt from that line's own reservation
      // (see `layerId` on ReservedBox) — otherwise reserving a coast would
      // forbid the coast's name from being set along the coast.
      const alongOwnRun = [
        ...placed,
        ...reservedBoxes.filter((r) => r.layerId !== req.id && !r.areaOnly).map((r) => r.box),
      ];
      if (!alongOwnRun.some((p) => boxesOverlap(p, box))) {
        // Thinned for the guide only (see thinForTextPathGuide) — `oriented`
        // itself, used above for the reserved box and for reading direction,
        // is untouched.
        const guidePts = smoothSize ? thinForTextPathGuide(oriented) : oriented;
        const guideD = smoothSize ? smoothPathD(guidePts, false, smoothSize) : pathD(guidePts, false);
        defs.push(`<path id="${req.pathId}" d="${guideD}" fill="none" stroke="none"/>`);
        parts.push(textPathElement(req.text, req.pathId, style, req.role, req.id, frac * 100, geographic, req.labelTier));
        placed.push(box);
        boxesById.push({ id: req.id, box });
        continue;
      }
      // Too crowded along the line — fall through to point placement.
    }

    let chosen: LabelPoint;
    let box: Box;
    let detached = false;
    if (req.centred) {
      const cx = (req.anchorBox[0] + req.anchorBox[2]) / 2;
      const cy = (req.anchorBox[1] + req.anchorBox[3]) / 2;
      chosen = { x: cx, y: cy + style.size * 0.3, anchor: 'middle' };
      box = centredLabelBox(req);
      if (blocking.some((p) => boxesOverlap(p, box)) && req.area && req.area.length >= 3) {
        let found = false;
        for (const [px, py] of interiorSamplePoints(req.area, [cx, cy])) {
          const cand: LabelPoint = { x: px, y: py + style.size * 0.3, anchor: 'middle' };
          const candBox = labelBox(cand, textWidth, style);
          if (!blocking.some((p) => boxesOverlap(p, candBox))) {
            chosen = cand;
            box = candBox;
            found = true;
            break;
          }
        }
        if (!found) {
          const beside = placeLabelCandidates(
            [{ id: req.id, anchorBox: req.anchorBox, textWidth, fontSize: style.size }],
            { width, height, margin, markerBoxes, placedBoxes: blocking, waterBoxes: waterBoxesForReq },
          )[0];
          if (beside && !blocking.some((p) => boxesOverlap(p, beside.box))) {
            chosen = beside.candidate;
            box = beside.box;
            detached = true;
            found = true;
          } else {
            detached = true;
          }
        }
      }
    } else {
      const candidates = labelCandidates(req.anchorBox, style.size);
      const best = placeLabelCandidates(
        [{ id: req.id, anchorBox: req.anchorBox, textWidth, fontSize: style.size }],
        { width, height, margin, markerBoxes, placedBoxes: blocking, waterBoxes: waterBoxesForReq },
      )[0];
      // A name that had to travel to the outer candidate ring gets a hairline
      // leader back to its own mark.
      detached = !best || best.candidateIndex >= NEAR_CANDIDATE_COUNT;
      if (best) {
        chosen = best.candidate;
        box = best.box;
        // If every candidate crosses the neatline, retain the least-bad
        // direction but bring its box back into view. A map must not lose a
        // place name merely because a pin lies near its edge.
        if (offViewBoxArea(box, width, height, margin) > 0) {
          const dx = Math.min(0, width - margin - box[2]) + Math.max(0, margin - box[0]);
          const dy = Math.min(0, height - margin - box[3]) + Math.max(0, margin - box[1]);
          chosen = { ...chosen, x: chosen.x + dx, y: chosen.y + dy };
          box = labelBox(chosen, textWidth, style);
        }
      } else {
        // Every candidate rejected — keep the name, clamped into the frame.
        const c = candidates[0];
        const raw = labelBox(c, textWidth, style);
        const dx = Math.min(0, width - margin - raw[2]) + Math.max(0, margin - raw[0]);
        const dy = Math.min(0, height - margin - raw[3]) + Math.max(0, margin - raw[1]);
        chosen = { ...c, x: c.x + dx, y: c.y + dy };
        box = labelBox(chosen, textWidth, style);
      }
    }

    // Suppression (item 7): only for a request that opted in via `priority`
    // (every existing caller leaves it unset — unconditionally kept, as
    // before), and only when the placement THIS FUNCTION ACTUALLY FOUND is
    // still badly overlapped — never merely for sharing a busy sheet with
    // other names. `id` goes to `suppressed` so the caller can report it;
    // nothing about it is silent.
    if (!req.centred && req.priority !== undefined) {
      const boxArea = Math.max(1e-6, (box[2] - box[0]) * (box[3] - box[1]));
      const overlapFrac = blocking.reduce((sum, p) => sum + overlapArea(box, p), 0) / boxArea;
      if (overlapFrac > SUPPRESS_OVERLAP_FRACTION) {
        suppressed.push(req.id);
        continue;
      }
    }

    if (!req.centred && (req.conjectural || detached)) {
      parts.push(leaderElement(req.anchorBox, box, !!req.conjectural, req.id, req.labelTier));
    } else if (req.centred && detached) {
      parts.push(leaderElement(req.anchorBox, box, false, req.id, req.labelTier));
    }
    parts.push(
      labelElement(req.text, chosen, style, req.role, !!req.conjectural, req.id, geographic, req.labelTier, req.hover, req.hoverTarget),
    );
    placed.push(box);
    boxesById.push({ id: req.id, box });
  }
  // Reservations lead, exactly as when they were seeded into `placed`: the
  // caller feeds this straight to the legend's corner chooser, which must go
  // on treating drawn linework as occupied sheet.
  return {
    markup: parts.join(''),
    defs: defs.join(''),
    placedBoxes: [...reservedAll, ...placed],
    boxes: boxesById,
    suppressed,
  };
}

// ── Legend ───────────────────────────────────────────────────────────────
// Derived from what this sheet ACTUALLY drew — never a fixed list. A register
// that appears in the key is one the reader can find on the map, and every
// register on the map appears in the key. That is also where the uncertainty
// goes: the calibration for this lane is that caution belongs in the label,
// not in the line, so a reconstructed shoreline is drawn confidently and the
// key says "approximate extent" (the Landmark's own caveat, verbatim).

interface LegendEntry {
  /** Dedupe key: five river layers put ONE "River" row in the key, not five. */
  key: string;
  /** Sort key, so the key's order is stable regardless of layer order in the JSON. */
  rank: number;
  swatch: (x: number, y: number) => string;
  text: string;
}

const LEGEND_FONT = 9.5;
const LEGEND_ROW_H = 14;
const LEGEND_SWATCH_W = 22;
/** Gutter between the columns of a folded key. See legendMarkup. */
const LEGEND_COLUMN_GAP = 16;
/** Extra vertical space a wrapped legend entry's second (and later) line costs. See legendMarkup/wrapLegendText. */
const LEGEND_WRAP_LINE_H = LEGEND_FONT + 2;

/**
 * The furniture band's TEXT measure, in plate px — the width the legend, the
 * scene key and the feature key wrap to, however wide `marginRight` is.
 *
 * A margin only has to be as wide as its widest block, and once a sheet needs
 * a SECOND column of inset panels beside its keys (trojan-plain-schematic,
 * 2026-09-03: the citadel wants a panel of its own next to the one for the
 * ground before the walls) the margin doubles. Letting the text follow it
 * would stretch every key row to a 600px measure — unreadable, and nothing
 * about a line of type wants to be that long. A measure is a typographic
 * constant; the surplus margin is panel room, not text room. 340 is the
 * measure the sheet was designed at, so nothing rendered today moves.
 */
const MARGIN_TEXT_COLUMN = 340;
const bandTextWidth = (marginRight: number): number => Math.min(marginRight, MARGIN_TEXT_COLUMN);

// Wraps text at the last space that keeps a line under maxWidth px, using the
// same LEGEND_FONT*0.54-per-character estimate legendMarkup's own sizing
// already uses. `maxWidth = Infinity` (every caller except a right-margin
// band) is a no-op — a corner legend grows its own panel to fit its text
// rather than wrap it, so this only ever fires for a fixed-width band whose
// own entry text has grown past what marginRight was sized for. Never
// breaks a single unbreakable word; a line with no fitting break is
// returned as one (still too-long) line, same as marginRight sizing itself
// is the primary defense (see trojan-plain-schematic-v2, 2026-09-02, where
// "Sandy barrier, reconstructed — width not surveyed" ran past the band).
function wrapLegendText(text: string, maxWidth: number): string[] {
  if (!Number.isFinite(maxWidth) || text.length * LEGEND_FONT * 0.54 <= maxWidth) return [text];
  const words = text.split(' ');
  const lines: string[] = [];
  let line = '';
  for (const word of words) {
    const candidate = line ? `${line} ${word}` : word;
    if (line && candidate.length * LEGEND_FONT * 0.54 > maxWidth) {
      lines.push(line);
      line = word;
    } else {
      line = candidate;
    }
  }
  if (line) lines.push(line);
  return lines;
}

function legendLine(x: number, y: number, stroke: string, width: number, dash = '', opacity = 1): string {
  return (
    `<path d="M ${round1(x)} ${round1(y)} h ${LEGEND_SWATCH_W}" fill="none" stroke="${stroke}" ` +
    `stroke-width="${width}"${dash ? ` stroke-dasharray="${dash}"` : ''}` +
    `${opacity === 1 ? '' : ` stroke-opacity="${opacity}"`}/>`
  );
}

function legendSwatchRect(x: number, y: number, fill: string, fillOpacity: number, stroke: string): string {
  return (
    `<rect x="${round1(x)}" y="${round1(y - 4.5)}" width="${LEGEND_SWATCH_W}" height="9" ` +
    `fill="${fill}" fill-opacity="${fillOpacity}" stroke="${stroke}" stroke-width="0.5" stroke-opacity="0.6"/>`
  );
}

const CERTAINTY_LEGEND_TEXT: Record<Certainty, string> = {
  certain: 'Location secure',
  traditional: 'Traditional identification',
  speculative: 'Identification speculative',
  mythical: 'Mythical — no known site',
};

const REGION_LEGEND_TEXT: Record<RegionFill, string> = {
  sea: 'Open sea',
  lagoon: 'Lagoon and shallow water',
  marsh: 'Marsh and wet delta — margin indefinite',
  plain: 'Dry plain',
  land: 'Land',
  tint: 'Apparatus zone',
  zone: 'Scene zone (lettered)',
  masonry: 'Masonry, surveyed',
  'masonry-ground': 'Masonry, surveyed',
  built: 'Building drawn from the poem, not surveyed',
  none: '',
};

// One key row per drawn register. `undefined` means the layer needs no row
// (its meaning is carried by its own name on the sheet). A layer's own
// `legend` string, when it has one, replaces the derived words and re-keys the
// row on them, so two layers in the SAME register but making different claims
// (the citadel's restored circuit and its restored terrace lines) each get a
// row instead of the first one silently swallowing the second in
// legendMarkup's first-wins dedupe.
function layerLegendEntry(layer: PlateLayer): LegendEntry | undefined {
  const entry = derivedLegendEntry(layer);
  if (!entry || !layer.legend) return entry;
  return { ...entry, key: `${entry.key}:${layer.legend}`, text: layer.legend };
}

function derivedLegendEntry(layer: PlateLayer): LegendEntry | undefined {
  // An inset panel and a title block are sheet FURNITURE, not a register a
  // reader has to look up; keying them would say nothing and cost a row.
  if (layer.style === 'inset') return undefined;
  // A pictorial hill profile keys as what it is: a silhouette, drawn, not
  // measured. It must never inherit the hachure row's wording, which claims a
  // treatment this style exists to replace.
  if (layer.kind === 'relief' && layer.style === 'profile') {
    return {
      key: 'relief-profile',
      rank: 4,
      text: 'High ground, in profile',
      swatch: (x, y) =>
        `<path d="M ${round1(x + 1)} ${round1(y + 4)} L ${round1(x + 7)} ${round1(y - 4)} ` +
        `L ${round1(x + 12)} ${round1(y + 0.5)} L ${round1(x + 16)} ${round1(y - 3)} ` +
        `L ${round1(x + 21)} ${round1(y + 4)} Z" fill="var(--plate-upland)" ` +
        `stroke="var(--flaxman-ink)" stroke-width="${PROFILE_OUTLINE_WIDTH}" stroke-opacity="0.7" stroke-linejoin="round"/>`,
    };
  }
  // The poem's register keys once, whatever kind of thing carries it — a house,
  // a temple, a street. Wording mirrors the conjectural-pin row the schematic
  // sheets already use, because it is the same claim about the same kind of
  // knowledge; the swatch is a scrap of the drawing, an open dashed outline.
  // A building drawn as a plan from the poem's own description (ruling 13):
  // the swatch is a scrap of one — a wall bar with a column row beside it.
  if (layer.kind === 'wall' && layer.style === 'cut') {
    return {
      key: 'wall-cut',
      rank: 5.7,
      text: 'Ditch cut in the rock',
      swatch: (x, y) => {
        const { band, faces, banks } = cutGlyph([[x + 1, y], [x + LEGEND_SWATCH_W - 1, y]], 6);
        return (
          `<path d="${band}" fill="var(--plate-rock)" stroke="none"/>` +
          `<path d="${banks}" fill="none" stroke="var(--flaxman-ink)" stroke-width="0.5" stroke-opacity="0.55"/>` +
          `<path d="${faces}" fill="none" stroke="var(--flaxman-ink)" stroke-width="0.7"/>`
        );
      },
    };
  }
  if (layer.style === 'scrub') {
    return {
      key: 'scrub',
      rank: 21.5,
      text: 'Scrub on the open slopes — assumed, not recorded',
      swatch: (x, y) =>
        `<path d="${[3, 9, 15, 21, 6, 12, 18].map((o, i) => circlePath(x + o, y + (i < 4 ? -2 : 2.5), 1.4)).join(' ')}" ` +
        `fill="none" stroke="var(--plate-scrub)" stroke-width="0.7"/>`,
    };
  }
  if (layer.style === 'tree') {
    return {
      key: 'tree',
      rank: 21.6,
      text: 'A tree the poem names',
      swatch: (x, y) => {
        const ring: [number, number][] = Array.from({ length: 7 }, (_, i) => {
          const a = (i / 7) * 2 * Math.PI;
          return [x + LEGEND_SWATCH_W / 2 + 4.2 * Math.cos(a), y + 4.2 * Math.sin(a)];
        });
        return `<path d="${crownPath(ring)}" fill="var(--plate-scrub)" fill-opacity="0.45" stroke="var(--plate-scrub)" stroke-width="0.8"/>`;
      },
    };
  }
  if (layer.style === 'plan') {
    return {
      key: 'plan',
      rank: 8.9,
      text: 'Building drawn from the poem, not surveyed',
      swatch: (x, y) =>
        `<rect x="${round1(x + 1)}" y="${round1(y - 4)}" width="${LEGEND_SWATCH_W - 2}" height="8" ` +
        `fill="var(--plate-built)" stroke="var(--text-mid)" stroke-width="2"/>` +
        `<path d="${[6, 11, 16].map((o) => circlePath(x + o, y, 0.9)).join(' ')}" fill="var(--text-mid)" stroke="none"/>`,
    };
  }
  if (layer.style === 'poem') {
    return {
      key: 'poem',
      rank: 9,
      text: 'Set by the poem, not by survey',
      swatch: (x, y) =>
        `<rect x="${round1(x + 2)}" y="${round1(y - 4)}" width="${LEGEND_SWATCH_W - 4}" height="8" ` +
        `fill="none" stroke="var(--text-mid)" stroke-width="${POEM_STROKE_WIDTH}" ` +
        `stroke-dasharray="${POEM_DASHARRAY}"/>`,
    };
  }
  switch (layer.kind) {
    case 'coast': {
      // The soft-band register is this project's honest treatment of a
      // RECONSTRUCTED shoreline (see shore-bronze's own note); a plain
      // stroked coast is a surveyed one. Two different claims, two rows.
      // The swatch fakes the blur with three stacked strokes rather than
      // referencing the filter: at legend size the steps are invisible, and
      // it keeps the key independent of the sheet's element ids.
      // A barrier bar is not a shoreline at all — it is ground, and it keys
      // as ground: the swatch is a body of the lowest hypsometric step, the
      // same tint the sheet draws it in.
      if (layer.style === 'barrier') {
        return {
          key: 'coast-barrier',
          rank: 1.5,
          text: 'Sandy barrier, reconstructed — width not surveyed',
          swatch: (x, y) => legendSwatchRect(x, y, reliefRampToken(1), 1, 'var(--flaxman-ink)'),
        };
      }
      const reconstructed = layer.style === 'approximate';
      return {
        key: reconstructed ? 'coast-approximate' : 'coast-line',
        rank: reconstructed ? 1 : 2,
        text: reconstructed ? 'Shoreline, reconstructed — approximate extent' : 'Shoreline',
        swatch: (x, y) =>
          reconstructed
            ? legendLine(x, y, 'var(--scene-map-coast)', 7, undefined, 0.14) +
              legendLine(x, y, 'var(--scene-map-coast)', 4, undefined, 0.22) +
              legendLine(x, y, 'var(--scene-map-coast)', APPROX_CORE_WIDTH)
            : legendLine(x, y, 'var(--scene-map-coast)', STROKE_WEIGHT.coast),
      };
    }
    case 'river':
      return { key: 'river', rank: 3, text: 'River', swatch: (x, y) => legendLine(x, y, 'var(--plate-river)', STROKE_WEIGHT.river) };
    case 'relief':
      // A contoured band is keyed by the graduated elevation scale drawn in
      // the sheet's own margin (hypsometricKeyMarkup), which says what the
      // tints MEAN in metres — a one-line legend row saying "high ground"
      // would say less and crowd out the rows that carry real claims.
      if (layer.elevation !== undefined) return undefined;
      return {
        key: 'relief',
        rank: 4,
        text: 'High ground (hachured)',
        swatch: (x, y) =>
          legendSwatchRect(x, y, 'var(--plate-upland)', 1, 'var(--scene-map-coast)') +
          `<path d="${[4, 9, 14, 19].map((o) => `M ${round1(x + o)} ${round1(y - 3.5)} v 7`).join(' ')}" fill="none" stroke="var(--flaxman-hachure)" stroke-width="0.9"/>`,
      };
    case 'wall':
      // Restored and surveyed are two claims, so they are two rows. The swatch
      // is the drawing in miniature: two faces with the interior left open and
      // one slant stroke across it, which is the whole of what the register
      // means — this wall, at its width, not dug.
      if (layer.style === 'restored') {
        return {
          key: 'wall-restored',
          rank: 5.5,
          text: 'Wall restored — not surveyed',
          swatch: (x, y) =>
            `<path d="M ${round1(x)} ${round1(y - 3)} h ${LEGEND_SWATCH_W} M ${round1(x)} ${round1(y + 3)} h ${LEGEND_SWATCH_W}" ` +
            `fill="none" stroke="var(--flaxman-ink)" stroke-width="${STROKE_WEIGHT.restoredFace}"/>` +
            `<path d="M ${round1(x + 7)} ${round1(y - 3)} L ${round1(x + 13)} ${round1(y + 3)} ` +
            `M ${round1(x + 15)} ${round1(y - 3)} L ${round1(x + 21)} ${round1(y + 3)}" ` +
            `fill="none" stroke="var(--flaxman-ink)" stroke-width="${STROKE_WEIGHT.restoredHatch}" stroke-opacity="0.6"/>`,
        };
      }
      return { key: 'wall', rank: 5, text: 'Fortification', swatch: (x, y) => legendLine(x, y, 'var(--flaxman-ink)', STROKE_WEIGHT.wall) };
    case 'shipRow':
      return { key: 'shipRow', rank: 6, text: 'Beached ships', swatch: (x, y) => `<path d="${shipRow([[x + 2, y + 2], [x + 20, y + 2]], 1, 2, { seed: 7 })}" fill="var(--flaxman-ink)" stroke="none"/>` };
    case 'tumulus':
      return { key: 'tumulus', rank: 7, text: 'Tumulus', swatch: (x, y) => `<path d="${tumulus([x + LEGEND_SWATCH_W / 2, y + 3], { radius: 6 })}" fill="none" stroke="var(--flaxman-ink)" stroke-width="${STROKE_WEIGHT.tumulus}"/>` };
    case 'route':
      return { key: 'route', rank: 8, text: 'Route', swatch: (x, y) => legendLine(x, y, 'var(--accent-light)', STROKE_WEIGHT.route, '1 4') };
    case 'region':
    case 'band':
      return regionFillLegendEntry(layer.fill ?? DEFAULT_REGION_FILL);
    default:
      return undefined;
  }
}

function regionFillLegendEntry(fill: RegionFill): LegendEntry | undefined {
  // A `none` region draws nothing, so it keys nothing — its name on the sheet
  // is the whole of its claim.
  if (fill === 'none') return undefined;
  // `masonry-ground` is `masonry` at a quieter opacity, not a second claim:
  // one row keys both.
  const keyFill = fill === 'masonry-ground' ? 'masonry' : fill;
  return {
    key: `region-${keyFill}`,
    rank: 20 + Object.keys(REGION_FILL_TOKENS).indexOf(keyFill),
    text: REGION_LEGEND_TEXT[fill],
    swatch: (x, y) =>
      legendSwatchRect(
        x,
        y,
        REGION_FILL_TOKENS[fill],
        REGION_FILL_OPACITY[fill],
        WATER_FILLS.has(fill) ? 'var(--scene-map-coast)' : 'var(--flaxman-ink)',
      ),
  };
}

// A key row shows the SYMBOL, not an abstraction of it: the same pin the
// sheet draws, at legend size (r=4, so the whole 10.8 px pin sits inside a
// 14 px row), tip on the row's own baseline.
const LEGEND_PIN_R = 4;

function legendPin(x: number, y: number, style: PinStyle, dasharray?: string): string {
  return pinSymbol(x + LEGEND_SWATCH_W / 2, y + LEGEND_PIN_R * 1.35, style, dasharray, LEGEND_PIN_R);
}

function certaintyLegendEntry(certainty: Certainty): LegendEntry {
  const style = certaintyPinStyle(certainty);
  return {
    key: `certainty-${certainty}`,
    rank: 40 + ['certain', 'traditional', 'speculative', 'mythical'].indexOf(certainty),
    text: CERTAINTY_LEGEND_TEXT[certainty],
    swatch: (x, y) => legendPin(x, y, style, style.dasharray),
  };
}

// The dot-symbology counterpart, geographic plates only — same row text and
// dedupe key as certaintyLegendEntry (the two are never emitted for the same
// render, so there is no collision), swatched with the dot the sheet itself
// draws rather than the teardrop pin.
const LEGEND_DOT_R = 4;

function legendDot(x: number, y: number, style: DotStyle): string {
  return dotSymbol(x + LEGEND_SWATCH_W / 2, y, style, LEGEND_DOT_R);
}

function certaintyDotLegendEntry(certainty: Certainty): LegendEntry {
  const style = certaintyDotStyle(certainty);
  return {
    key: `certainty-${certainty}`,
    rank: 40 + ['certain', 'traditional', 'speculative', 'mythical'].indexOf(certainty),
    text: CERTAINTY_LEGEND_TEXT[certainty],
    swatch: (x, y) => legendDot(x, y, style),
  };
}

// The four corners a legend panel could sit in, nearest-to-farthest from the
// sheet's own bottom-right reading convention — a tie (nothing to avoid
// anywhere) keeps the original bottom-right placement.
const LEGEND_CORNERS = ['br', 'bl', 'tr', 'tl'] as const;
type LegendCorner = (typeof LEGEND_CORNERS)[number];

function legendCornerBox(corner: LegendCorner, panelW: number, panelH: number, width: number, height: number): Box {
  const margin = LABEL_MARGIN + 4;
  const left = corner === 'bl' || corner === 'tl' ? margin : width - margin - panelW;
  const top = corner === 'tl' || corner === 'tr' ? margin : height - margin - panelH;
  return [left, top, left + panelW, top + panelH];
}

// Renders the key into whichever corner of the sheet, inside the neatline,
// overlaps the FEWEST already-placed labels and pins — the same penalty
// spirit as placeLabelCandidates (2026-07-30, legend occlusion finding: on
// trojan-plain-schematic the hardcoded bottom-right corner sat directly on
// top of four Achilles'-end labels, because that sector is itself drawn in
// the sheet's bottom-right). `avoidBoxes` is the caller's placed label boxes
// plus pin marker boxes; an empty list (nothing on the sheet yet to avoid,
// or a caller that hasn't wired this up) keeps the original bottom-right
// corner exactly as before. On its own halo-coloured panel so it stays
// legible over whatever terrain falls under it. Returns '' when there is
// nothing to key.
//
// Also returns its own chosen `box` (2026-09-03, ruling 9 round 3, Grok
// finding 3): the badge placer had no obstacle for the legend/scale/
// hypsometric panels at all, so nothing kept a numeral off them except luck —
// E7's furniture check already did (see `markFurnitureBoxes` in
// plate.test.ts). `null` when there is nothing to key, same as an empty
// `markup`.
function legendMarkup(
  entries: LegendEntry[],
  width: number,
  height: number,
  avoidBoxes: Box[] = [],
  marginRight = 0,
): { markup: string; bottom: number; box: Box | null } {
  const emptyBottom = marginRight > 0 ? 12 : 0;
  const byKey = new Map<string, LegendEntry>();
  for (const e of entries) if (!byKey.has(e.key)) byKey.set(e.key, e);
  if (byKey.size === 0) return { markup: '', bottom: emptyBottom, box: null };
  const rows = [...byKey.values()].sort((a, b) => a.rank - b.rank || codePointCompare(a.text, b.text));
  const padX = 8;
  const padY = 8;
  // A right-margin band is a fixed-width strip the SHEET sized, not a panel
  // that grows to fit its own text the way a corner legend's does — so a
  // band's text has to fit THAT width instead. 12 mirrors the band's own x0
  // offset below; 8 is a small edge buffer against font-metric estimation
  // slop, so an estimate landing a little wide never itself clips the sheet
  // edge. Infinity for a corner legend (marginRight === 0) makes
  // wrapLegendText a no-op, leaving that path's output unchanged.
  const bandTextMaxW =
    marginRight > 0 ? bandTextWidth(marginRight) - 12 - 8 - padX * 2 - LEGEND_SWATCH_W - 7 : Infinity;
  const wrappedLines = rows.map((r) => wrapLegendText(r.text, bandTextMaxW));
  const textW = Math.min(Math.max(...rows.map((r) => r.text.length * LEGEND_FONT * 0.54)), bandTextMaxW);
  // Two columns once one column would run deeper than a quarter of the sheet
  // (2026-08-13). A thirteen-row key is 200px tall, and on a 780px plate there
  // is no corner that deep which is also empty — it simply moved from eating
  // the top-left quarter of the map face to eating the top-right. Folded in
  // two it is half as deep and fits the margin strip a plate is supposed to
  // keep its furniture in. The test is depth, not row count, so a key that
  // already fits a corner is laid out exactly as it always was.
  const colW = LEGEND_SWATCH_W + 7 + textW;
  const oneColumnH = padY * 2 + rows.length * LEGEND_ROW_H;
  const marginStrip = height * 0.115;
  const widthFor = (c: number) => padX * 2 + colW * c + (c - 1) * LEGEND_COLUMN_GAP;
  const heightFor = (c: number) => padY * 2 + Math.ceil(rows.length / c) * LEGEND_ROW_H;
  // Fold only as far as the sheet is actually wide enough to take. A small
  // plate whose key already fits one column keeps it, and a plate too narrow
  // for two columns is never folded into a panel that then overruns its own
  // frame and gets dropped entirely (which is what an unconditional fold did
  // to the 200px test fixtures — the key vanished rather than moved).
  //
  // A right-margin band never folds (2026-09-02, stage 4b LOOK-gate fix):
  // `widthFor` is bounded by the FULL SHEET width, which on a plate with a
  // narrow furniture band a two-column key comfortably clears even though
  // the band itself cannot — the panel then starts at the band's x0 and
  // runs past the sheet's own right edge. A band already wraps each row's
  // text to `bandTextMaxW` above, so stacking single-column is the fold: it
  // never needs the second dimension a corner legend does.
  let columns = 1;
  while (
    marginRight === 0 &&
    columns < 3 &&
    heightFor(columns) > marginStrip &&
    widthFor(columns + 1) <= width - LABEL_MARGIN * 2
  ) {
    columns++;
  }
  const perColumn = Math.ceil(rows.length / columns);
  const panelW = padX * 2 + colW * columns + (columns - 1) * LEGEND_COLUMN_GAP;
  // Per-row height, not the uniform LEGEND_ROW_H: a wrapped entry (see
  // wrappedLines above) needs its extra lines' worth of room too. Reduces to
  // exactly the old `perColumn * LEGEND_ROW_H` whenever nothing wraps (every
  // existing corner legend, and a band whose text still fits in one line),
  // since `perColumn` rows is always the size of at least one column.
  const rowHeights = rows.map((_, i) => LEGEND_ROW_H + Math.max(0, wrappedLines[i].length - 1) * LEGEND_WRAP_LINE_H);
  const columnHeight = (col: number) => {
    let h = 0;
    for (let i = col * perColumn; i < Math.min(rows.length, (col + 1) * perColumn); i++) h += rowHeights[i];
    return h;
  };
  const panelH = padY * 2 + Math.max(...Array.from({ length: columns }, (_, c) => columnHeight(c)));
  // A key that overruns its own sheet is worse than no key. Small schematic
  // devices (the Shield at 200px) have no room for one and no use for one —
  // they are not maps, and every band already carries its own label.
  if (panelW > width - LABEL_MARGIN * 2 || panelH > height - LABEL_MARGIN * 2) {
    return { markup: '', bottom: emptyBottom, box: null };
  }

  let x0: number;
  let y0: number;
  if (marginRight > 0) {
    // Right-hand furniture band: top of the margin, not a map-face corner.
    x0 = width - marginRight + 12;
    y0 = 12;
  } else {
    let bestBox = legendCornerBox('br', panelW, panelH, width, height);
    let bestPenalty = Infinity;
    for (const corner of LEGEND_CORNERS) {
      const box = legendCornerBox(corner, panelW, panelH, width, height);
      const penalty = avoidBoxes.reduce((total, b) => total + overlapArea(box, b), 0);
      if (penalty < bestPenalty) {
        bestPenalty = penalty;
        bestBox = box;
      }
    }
    [x0, y0] = bestBox;
  }

  const parts: string[] = [
    `<rect class="plate-legend-panel" x="${round1(x0)}" y="${round1(y0)}" width="${round1(panelW)}" ` +
      `height="${round1(panelH)}" rx="2" fill="var(--scene-map-label-halo)" fill-opacity="0.86" ` +
      `stroke="var(--flaxman-ink)" stroke-width="0.5" stroke-opacity="0.5"/>`,
  ];
  const colCursor: number[] = new Array(columns).fill(y0 + padY);
  rows.forEach((row, i) => {
    const col = Math.floor(i / perColumn);
    const colX = x0 + padX + col * (colW + LEGEND_COLUMN_GAP);
    const rowH = rowHeights[i];
    const rowTop = colCursor[col];
    colCursor[col] += rowH;
    const cy = rowTop + rowH / 2;
    parts.push(row.swatch(colX, cy));
    const lines = wrappedLines[i];
    const textX = colX + LEGEND_SWATCH_W + 7;
    if (lines.length <= 1) {
      parts.push(
        `<text x="${round1(textX)}" y="${round1(cy + LEGEND_FONT * 0.35)}" ` +
          `font-family="var(--font-ui)" font-size="${LEGEND_FONT}" fill="var(--text)">${escapeXml(row.text)}</text>`,
      );
    } else {
      // Wrapped: stack each line as its own tspan, the block centred on the
      // row exactly as the single-line case centres its one baseline.
      const blockH = (lines.length - 1) * LEGEND_WRAP_LINE_H;
      const firstY = cy - blockH / 2 + LEGEND_FONT * 0.35;
      const tspans = lines
        .map((line, li) => `<tspan x="${round1(textX)}" y="${round1(firstY + li * LEGEND_WRAP_LINE_H)}">${escapeXml(line)}</tspan>`)
        .join('');
      parts.push(
        `<text font-family="var(--font-ui)" font-size="${LEGEND_FONT}" fill="var(--text)">${tspans}</text>`,
      );
    }
  });
  return {
    markup: `<g class="plate-legend">${parts.join('')}</g>`,
    bottom: y0 + panelH,
    box: [x0, y0, x0 + panelW, y0 + panelH],
  };
}

function badgeMarkup(
  text: string,
  x: number,
  y: number,
  geographic: boolean,
  opts: { r: number; className: string; fontSize?: number; textClass?: string; attrs?: string; title?: string },
): string {
  const style = LABEL_STYLES.minor;
  const fontSize = opts.fontSize ?? style.size;
  const textClass = opts.textClass !== undefined ? opts.textClass : opts.className;
  const textClassAttr = textClass ? ` class="${textClass}"` : '';
  const title = opts.title ? `<title>${escapeXml(opts.title)}</title>` : '';
  const attrs = opts.attrs ?? '';
  return (
    `<g class="${opts.className}"${attrs}>` +
    title +
    `<circle cx="${round1(x)}" cy="${round1(y)}" r="${round1(opts.r)}" fill="var(--scene-map-label-halo)" ` +
      `fill-opacity="0.86" stroke="${style.fill}" stroke-width="0.7"/>` +
    `<text${textClassAttr} x="${round1(x)}" y="${round1(y)}" text-anchor="middle" ` +
      `dominant-baseline="central" font-family="var(--font-ui)" font-size="${fontSize}" ` +
      `font-weight="600" fill="${style.fill}" paint-order="stroke" ${haloAttrs(geographic)}` +
      `>${escapeXml(text)}</text>` +
    `</g>`
  );
}

function zoneLetterMarkup(letter: string, x: number, y: number, geographic: boolean): string {
  return badgeMarkup(letter, x, y, geographic, {
    r: LABEL_STYLES.minor.size * 0.8,
    className: 'plate-zone-letter',
  });
}

function sceneKeyMarkup(
  rows: PlateSceneKey[] | undefined,
  width: number,
  marginRight: number,
  legendBottom: number,
): { markup: string; bottom: number } {
  if (!rows?.length || marginRight <= 0) return { markup: '', bottom: legendBottom };
  const padX = 8;
  const padY = 8;
  const x0 = width - marginRight + 12;
  const textMaxW = bandTextWidth(marginRight) - 12 - 8 - padX * 2;
  const textX = x0 + padX;
  let y = legendBottom + 10 + padY;
  const parts: string[] = [];
  for (const row of rows) {
    const full = `${row.letter} — ${row.title} — ${row.ref}`;
    const lines = wrapLegendText(full, textMaxW);
    if (lines.length <= 1) {
      y += LEGEND_FONT;
      parts.push(
        `<text class="plate-scene-key-row" x="${round1(textX)}" y="${round1(y)}" ` +
          `font-family="var(--font-ui)" font-size="${LEGEND_FONT}" fill="var(--text)">${escapeXml(full)}</text>`,
      );
      y += 4;
    } else {
      const tspans = lines
        .map((line, li) => {
          const ly = y + LEGEND_FONT + li * LEGEND_WRAP_LINE_H;
          return `<tspan x="${round1(textX)}" y="${round1(ly)}">${escapeXml(line)}</tspan>`;
        })
        .join('');
      parts.push(
        `<text class="plate-scene-key-row" font-family="var(--font-ui)" font-size="${LEGEND_FONT}" fill="var(--text)">${tspans}</text>`,
      );
      y += LEGEND_FONT + (lines.length - 1) * LEGEND_WRAP_LINE_H + 4;
    }
  }
  return { markup: `<g class="plate-scene-key">${parts.join('')}</g>`, bottom: y };
}

const FEATURE_KEY_HEADING_PITCH = 16;
const FEATURE_KEY_ROW_PITCH = 12;
const FEATURE_KEY_N_COL = 16;
const FEATURE_KEY_LABEL_GAP = 22;
const NUMERAL_BADGE_FONT = 8.5;
/**
 * How far a numeral seated inside an inset must stay from that inset's own
 * drawing rectangle. Smaller than the sheet's LABEL_MARGIN because the
 * rectangle is already inset from the panel by INSET_PAD: this is the last
 * hairline of air inside the panel, not a page margin.
 */
const INSET_BADGE_MARGIN = 3;

function featureKeyMarkup(
  groups: PlateFeatureKeyGroup[] | undefined,
  width: number,
  marginRight: number,
  sceneKeyBottom: number,
  // Numerals whose badge could not be seated clear and so was dropped from the
  // map face (see the drop rule in renderPlate). The row STAYS — the feature is
  // real and the key is where it is named — but it is marked, dimmed and
  // machine-readable, rather than pointing at a badge that is not there.
  unplaced: ReadonlySet<number> = new Set(),
): { markup: string; bottom: number } {
  if (!groups?.length || marginRight <= 0) return { markup: '', bottom: sceneKeyBottom };
  const padX = 8;
  const x0 = width - marginRight + 12;
  const wrapW = bandTextWidth(marginRight) - 12 - 8 - padX * 2 - FEATURE_KEY_LABEL_GAP;
  const nX = x0 + padX + FEATURE_KEY_N_COL;
  const labelX = x0 + padX + FEATURE_KEY_LABEL_GAP;
  const headingX = x0 + padX;
  const headingTracking = round1(LEGEND_FONT * 0.08);
  let y = sceneKeyBottom + 10;
  const parts: string[] = [];
  let n = 0;
  for (const group of groups) {
    y += FEATURE_KEY_HEADING_PITCH;
    parts.push(
      `<text class="plate-key-heading" x="${round1(headingX)}" y="${round1(y)}" ` +
        `font-family="var(--font-ui)" font-size="${LEGEND_FONT}" font-variant="small-caps" ` +
        `letter-spacing="${headingTracking}" fill="var(--text-mid)">${escapeXml(group.title)}</text>`,
    );
    for (const item of group.items) {
      n += 1;
      const label = item.label ?? '';
      const lines = wrapLegendText(label, wrapW);
      const nAttr =
        ` class="plate-key-row" data-key-n="${n}"` +
        (unplaced.has(n) ? ` data-unplaced="1" fill-opacity="0.55"` : '');
      if (lines.length <= 1) {
        y += FEATURE_KEY_ROW_PITCH;
        parts.push(
          `<text${nAttr} x="${round1(nX)}" y="${round1(y)}" text-anchor="end" ` +
            `font-family="var(--font-ui)" font-size="${LEGEND_FONT}" fill="var(--text)">${n}</text>` +
          `<text${nAttr} x="${round1(labelX)}" y="${round1(y)}" ` +
            `font-family="var(--font-ui)" font-size="${LEGEND_FONT}" fill="var(--text)">${escapeXml(label)}</text>`,
        );
      } else {
        const tspans = lines
          .map((line, li) => {
            const ly = y + FEATURE_KEY_ROW_PITCH + li * LEGEND_WRAP_LINE_H;
            return `<tspan x="${round1(labelX)}" y="${round1(ly)}">${escapeXml(line)}</tspan>`;
          })
          .join('');
        y += FEATURE_KEY_ROW_PITCH;
        parts.push(
          `<text${nAttr} x="${round1(nX)}" y="${round1(y)}" text-anchor="end" ` +
            `font-family="var(--font-ui)" font-size="${LEGEND_FONT}" fill="var(--text)">${n}</text>` +
          `<text${nAttr} font-family="var(--font-ui)" font-size="${LEGEND_FONT}" fill="var(--text)">${tspans}</text>`,
        );
        y += (lines.length - 1) * LEGEND_WRAP_LINE_H;
      }
    }
  }
  return { markup: `<g class="plate-feature-key">${parts.join('')}</g>`, bottom: y };
}

function numeralBadgeRadius(n: number): number {
  const tw = estimateLabelWidth(String(n), {
    ...LABEL_STYLES.minor,
    size: NUMERAL_BADGE_FONT,
    tracking: 0,
    caps: false,
    italic: false,
    weight: 600,
  });
  return Math.max(6, tw / 2 + 2.4);
}

function keyLeaderElement(anchorBox: Box, box: Box, n: number): string {
  const ax = (anchorBox[0] + anchorBox[2]) / 2;
  const ay = (anchorBox[1] + anchorBox[3]) / 2;
  const bx = box[0] < ax ? box[2] : box[0];
  const by = (box[1] + box[3]) / 2;
  if (Math.hypot(bx - ax, by - ay) < 12) return '';
  return (
    `<path class="plate-key-leader" data-key-n="${n}" d="M ${round1(ax)} ${round1(ay)} L ${round1(bx)} ${round1(by)}" ` +
    `fill="none" stroke="var(--text-mid)" stroke-width="0.6" stroke-opacity="0.7"/>`
  );
}

// ── Frame and bar scale ──────────────────────────────────────────────────

// Double neatline: outer 1.2px, inner 0.4px, 3px apart — docs/TROAD-
// CARTOGRAPHY.md §5. No graticule across the face.
const FRAME_OUTER_WIDTH = 1.2;
const FRAME_INNER_WIDTH = 0.4;
const FRAME_GAP = 3;
const FRAME_OUTER_INSET = FRAME_OUTER_WIDTH / 2;
const FRAME_INNER_INSET = FRAME_OUTER_INSET + FRAME_GAP + FRAME_INNER_WIDTH / 2;
/** Keep lettering clear of the inner neatline. */
const LABEL_MARGIN = FRAME_INNER_INSET + 4;

function neatlineMarkup(width: number, height: number, frameWidth = width): string {
  const rect = (inset: number, strokeWidth: number) =>
    `<rect class="plate-neatline" x="${inset}" y="${inset}" width="${round1(width - inset * 2)}" ` +
    `height="${round1(height - inset * 2)}" fill="none" stroke="var(--flaxman-ink)" stroke-width="${strokeWidth}"/>`;
  const marginRule =
    frameWidth < width
      ? `<line class="plate-neatline" x1="${round1(frameWidth)}" y1="${FRAME_OUTER_INSET}" x2="${round1(frameWidth)}" ` +
        `y2="${round1(height - FRAME_OUTER_INSET)}" stroke="var(--flaxman-ink)" stroke-width="${FRAME_OUTER_WIDTH}"/>`
      : '';
  return rect(FRAME_OUTER_INSET, FRAME_OUTER_WIDTH) + rect(FRAME_INNER_INSET, FRAME_INNER_WIDTH) + marginRule;
}

// Mean km per degree of latitude (WGS84). The viewport's single `scale` is
// px per cos-corrected degree and is shared by both axes (see geo.ts), so one
// figure converts it for the whole sheet.
const KM_PER_DEG_LAT = 110.574;
/** The Attic stade, 600 Greek feet — the unit the sources this apparatus cites actually use. */
const KM_PER_STADE = 0.185;

// Bar-scale geometry, hoisted out of scaleBarMarkup so the hypsometric key
// below can sit directly on top of the scale panel without re-deriving (and
// drifting from) its arithmetic.
const SCALE_BAR_H = 4;
const SCALE_FONT = 9.5;
const SCALE_X0 = LABEL_MARGIN + 6;
function scalePanelTop(height: number): number {
  return height - LABEL_MARGIN - 16 - SCALE_BAR_H - SCALE_FONT - 8;
}

const NICE_KM = [0.25, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500];
const NICE_STADES = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000];
const NICE_METRES = [5, 10, 20, 25, 50, 100, 200, 500];

// Picks the largest value from `steps` whose bar fits `maxPx`, or the
// smallest step if even that overruns (a sheet too small for any honest bar).
function niceLength(steps: number[], pxPerUnit: number, maxPx: number): number {
  let chosen = steps[0];
  for (const s of steps) {
    if (s * pxPerUnit <= maxPx) chosen = s;
  }
  return chosen;
}

type ScaleKind = 'geo' | 'metres';

export interface ScaleBarLength {
  unit: 'km' | 'stades' | 'm';
  length: number;
  px: number;
}

/** Pick the engraved distances and their drawn lengths at the supplied scale. */
export function scaleBarLengths(
  pxPerUnit: number,
  maxPx: number,
  kind: ScaleKind = 'geo',
  { fit = false }: { fit?: boolean } = {},
): ScaleBarLength[] {
  if (!Number.isFinite(pxPerUnit) || pxPerUnit <= 0) return [];
  if (fit && !(maxPx > 0)) return [];
  const bar = (unit: ScaleBarLength['unit'], steps: number[], units = 1): ScaleBarLength => {
    let length = niceLength(steps, pxPerUnit * units, maxPx);
    let px = length * units * pxPerUnit;
    if (fit && px > maxPx) {
      // Continue the 1, 2, 5 progression below the sheet's smallest step.
      const step = 10 ** Math.floor(Math.log10(maxPx / (pxPerUnit * units)));
      length = niceLength([step / 2, step, 2 * step, 5 * step], pxPerUnit * units, maxPx);
      px = length * units * pxPerUnit;
    }
    return { unit, length, px };
  };
  return kind === 'metres'
    ? [bar('m', NICE_METRES)]
    : [bar('km', NICE_KM), bar('stades', NICE_STADES, KM_PER_STADE)];
}

function geographicPxPerKm(viewport: Viewport): number {
  return 1 / (KM_PER_DEG_LAT / viewport.scale);
}

function barSegments(x0: number, y: number, len: number, height: number, segments: number): string {
  const parts: string[] = [];
  const w = len / segments;
  for (let i = 0; i < segments; i++) {
    if (i % 2 === 0) continue; // alternating filled / open
    parts.push(
      `M ${round1(x0 + i * w)} ${round1(y)} h ${round1(w)} v ${round1(height)} h ${round1(-w)} Z`,
    );
  }
  return parts.join(' ');
}

function scaleLabel(x: number, y: number, s: string, anchor: LabelAnchor): string {
  return (
    `<text class="plate-scale-label" x="${round1(x)}" y="${round1(y)}" text-anchor="${anchor}" ` +
    `font-family="var(--font-ui)" font-size="${SCALE_FONT}" fill="var(--text-mid)" paint-order="stroke" ` +
    `stroke="var(--scene-map-label-halo)" stroke-width="2" stroke-linejoin="round">${escapeXml(s)}</text>`
  );
}

function scalePanelRect(x0: number, top: number, w: number, h: number): string {
  return (
    `<rect class="plate-scale-panel" x="${round1(x0 - 6)}" y="${round1(top)}" ` +
    `width="${round1(w)}" height="${round1(h)}" rx="2" ` +
    `fill="var(--scene-map-label-halo)" fill-opacity="0.72" stroke="none"/>`
  );
}

// The METRE bar, for a schematic plate that declares a true `pxPerMetre` (see
// Plate.pxPerMetre). One bar, not two: a stade is 185 m and the citadel of Troy
// is barely more than that across, so a stade bar here would run off its own
// panel and tell a reader nothing — the sheet's unit is the excavator's, and
// his own Fig. 470 carries a 0–200 m bar for exactly this reason. Same
// alternating filled/open engraving as the geographic bar, so the two read as
// one family of furniture.
function metreBarMarkup(pxPerMetre: number, width: number, height: number): string {
  const maxPx = Math.min(width * 0.34, 240);
  const [bar] = scaleBarLengths(pxPerMetre, maxPx, 'metres');
  if (!bar || !(bar.px > 2)) return '';
  const { length: metres, px: barPx } = bar;

  const x0 = SCALE_X0;
  const baseY = height - LABEL_MARGIN - 16;
  const barH = SCALE_BAR_H;
  const top = baseY - barH - SCALE_FONT - 9;
  return (
    `<g class="plate-scale">` +
    scalePanelRect(x0, top, barPx + 46, barH + SCALE_FONT + 17) +
    `<path class="plate-scale-bar" d="${barSegments(x0, baseY - barH, barPx, barH, 4)}" ` +
    `fill="var(--flaxman-ink)" stroke="none"/>` +
    `<path class="plate-scale-bar-outline" d="M ${round1(x0)} ${round1(baseY - barH)} h ${round1(barPx)} v ${barH} h ${round1(-barPx)} Z" ` +
    `fill="none" stroke="var(--flaxman-ink)" stroke-width="0.6"/>` +
    scaleLabel(x0, baseY - barH - 3, '0', 'middle') +
    scaleLabel(x0 + barPx + 3, baseY - barH - 3, `${metres} m`, 'start') +
    `</g>`
  );
}

export interface ScaleBarOptions {
  /**
   * Plate pixels per metre. Given, the bar is drawn in METRES off this figure
   * and the viewport is not consulted — the mode a schematic plate drawn to a
   * true scale takes (see Plate.pxPerMetre and metreBarMarkup). Omitted, the
   * bar is the geographic stades-over-kilometres pair computed from `viewport`.
   */
  pxPerMetre?: number;
}

// The geographic scale bar's own on-sheet box, mirroring the panel rect
// `scaleBarMarkup` actually draws (see scalePanelRect there) — so the
// legend's own corner-avoidance (legendMarkup's `avoidBoxes`) can steer clear
// of it too. A gap the 2026-07-30 occlusion fix never closed: the scale bar
// was never in that list, invisible only because the "least-occluded corner"
// score happened to keep landing on bottom-right anyway. Sized for the
// widest the panel can ever draw (`niceLength`'s own `maxPx` cap) rather than
// the actual computed bar width, which is cheap here and never wrong in the
// dangerous direction — it can only push the legend a few px further from a
// corner it did not strictly need to avoid.
function scaleBarBox(width: number, height: number): Box {
  const maxBarPx = Math.min(width * 0.34, 240);
  const x0 = SCALE_X0;
  const top = scalePanelTop(height);
  const w = maxBarPx + 46;
  const h = SCALE_BAR_H * 2 + SCALE_FONT * 2 + 16;
  return [x0 - 6, top, x0 - 6 + w, top + h];
}

export function scaleBarMarkup(
  viewport: Viewport,
  width: number,
  height: number,
  opts: ScaleBarOptions = {},
): string {
  if (opts.pxPerMetre !== undefined) return metreBarMarkup(opts.pxPerMetre, width, height);
  const maxPx = Math.min(width * 0.34, 240);
  const [kmLength, stadeLength] = scaleBarLengths(geographicPxPerKm(viewport), maxPx);
  if (!kmLength || !stadeLength || !(kmLength.px > 2) || !(stadeLength.px > 2)) return '';
  const { length: km, px: kmPx } = kmLength;
  const { length: stades, px: stadePx } = stadeLength;

  const barW = Math.max(kmPx, stadePx);
  const x0 = SCALE_X0;
  const baseY = height - LABEL_MARGIN - 16;
  const barH = SCALE_BAR_H;
  const font = SCALE_FONT;

  const panel = scalePanelRect(x0, scalePanelTop(height), barW + 46, barH * 2 + font * 2 + 16);

  const rule =
    `<path class="plate-scale-rule" d="M ${round1(x0)} ${round1(baseY)} H ${round1(x0 + barW)}" ` +
    `fill="none" stroke="var(--flaxman-ink)" stroke-width="0.6"/>`;

  const stadeBar =
    `<path class="plate-scale-bar" d="${barSegments(x0, baseY - barH, stadePx, barH, 4)}" ` +
    `fill="var(--flaxman-ink)" stroke="none"/>` +
    `<path class="plate-scale-bar-outline" d="M ${round1(x0)} ${round1(baseY - barH)} h ${round1(stadePx)} v ${barH} h ${round1(-stadePx)} Z" ` +
    `fill="none" stroke="var(--flaxman-ink)" stroke-width="0.6"/>`;

  const kmBar =
    `<path class="plate-scale-bar" d="${barSegments(x0, baseY, kmPx, barH, 4)}" ` +
    `fill="var(--flaxman-ink)" stroke="none"/>` +
    `<path class="plate-scale-bar-outline" d="M ${round1(x0)} ${round1(baseY)} h ${round1(kmPx)} v ${barH} h ${round1(-kmPx)} Z" ` +
    `fill="none" stroke="var(--flaxman-ink)" stroke-width="0.6"/>`;

  const text = scaleLabel;

  return (
    `<g class="plate-scale">` +
    panel +
    stadeBar +
    kmBar +
    rule +
    text(x0, baseY - barH - 3, '0', 'middle') +
    text(x0 + stadePx + 3, baseY - barH - 3, `${stades} stades`, 'start') +
    text(x0 + kmPx + 3, baseY + barH + font, `${km} km`, 'start') +
    `</g>`
  );
}

// ── North arrow ──────────────────────────────────────────────────────────
// A needle, half-filled, with N above it and the plate's own caption below —
// the engraved register the rest of the furniture is in, no compass rose and
// no ornament. Drawn only when the plate declares `north`, and the caption IS
// the caveat: a plan surveyed on an 1890s magnetic bearing is not on true
// north, and a bare arrow would quietly claim it was. Sits in the sheet's
// top-left, the corner the legend's own placement pass ranks last.
const NORTH_NEEDLE_H = 34;
const NORTH_HALF_W = 5;
const NORTH_FONT = 8.5;

const NORTH_TOP = LABEL_MARGIN + 16;

/** Half the caption's rendered width, so the arrow can sit far enough inboard for it. */
function northCaptionHalf(caption: string): number {
  return Math.max(NORTH_HALF_W + 4, (caption.length * (NORTH_FONT * 0.55 + 0.6)) / 2);
}

/**
 * The arrow's centre. Pushed inboard by whatever its caption needs, because the
 * caption is centred under the needle and a needle parked at the margin sends
 * half of it off the sheet (2026-07-30, LOOK gate: "...tic north, 1890s").
 */
function northArrowCx(caption: string): number {
  return LABEL_MARGIN + 6 + northCaptionHalf(caption);
}

/** The sheet bearing has the opposite sign to an SVG rotation. */
function northRotation(rotationDeg: number): number {
  return -rotationDeg;
}

function rotateAbout(x: number, y: number, cx: number, cy: number, deg: number): [number, number] {
  const a = (northRotation(deg) * Math.PI) / 180;
  const c = Math.cos(a);
  const s = Math.sin(a);
  const dx = x - cx;
  const dy = y - cy;
  return [cx + dx * c - dy * s, cy + dx * s + dy * c];
}

const NORTH_N_FONT = NORTH_FONT + 1.5;
const NORTH_N_GAP = 4;

/**
 * Where the needle, its "N" and its caption sit, for any rotation. The "N"
 * stands just beyond the needle's TIP, along the needle's own axis, and
 * anchors on the side facing away from it; the caption sits centred UNDER the
 * needle's drawn extent. For a north-up sheet this is exactly the old layout
 * (N 4px above the tip, caption under the base). It replaces rotating the two
 * text anchor points with the needle (2026-09-15): on the east-up Trojan
 * Plain sheet that put a centred caption straight across the now-horizontal
 * needle and the "N" against its point.
 */
function northArrowLayout(caption: string, rotationDeg: number) {
  const cx = northArrowCx(caption);
  const top = NORTH_TOP;
  const base = top + NORTH_NEEDLE_H;
  const cy = top + NORTH_NEEDLE_H / 2;
  const rot = (x: number, y: number): [number, number] => (rotationDeg ? rotateAbout(x, y, cx, cy, rotationDeg) : [x, y]);
  const tip = rot(cx, top);
  const needlePts = [tip, rot(cx - NORTH_HALF_W, base), rot(cx + NORTH_HALF_W, base)];
  const needleBox: Box = [
    Math.min(...needlePts.map((p) => p[0])),
    Math.min(...needlePts.map((p) => p[1])),
    Math.max(...needlePts.map((p) => p[0])),
    Math.max(...needlePts.map((p) => p[1])),
  ];
  const ux = (tip[0] - cx) / (NORTH_NEEDLE_H / 2);
  const uy = (tip[1] - cy) / (NORTH_NEEDLE_H / 2);
  const nAnchor: LabelAnchor = ux > 0.5 ? 'start' : ux < -0.5 ? 'end' : 'middle';
  const nW = NORTH_N_FONT * 0.72;
  let nX = tip[0] + ux * NORTH_N_GAP;
  let nY: number;
  if (nAnchor === 'middle') {
    nX = tip[0];
    nY = uy <= 0 ? tip[1] - NORTH_N_GAP : tip[1] + NORTH_N_GAP + NORTH_N_FONT * 0.72;
  } else {
    nY = tip[1] + NORTH_N_FONT * 0.36;
  }
  const nX0 = nAnchor === 'start' ? nX : nAnchor === 'end' ? nX - nW : nX - nW / 2;
  const nBox: Box = [nX0, nY - NORTH_N_FONT * 0.72, nX0 + nW, nY];
  const capX = cx;
  const capY = needleBox[3] + NORTH_FONT + 3;
  const half = northCaptionHalf(caption);
  const captionBox: Box = [capX - half, capY - NORTH_FONT * 0.8, capX + half, capY + NORTH_FONT * 0.25];
  return { cx, cy, needleBox, nX, nY, nAnchor, nBox, capX, capY, captionBox };
}

/** The sheet space the arrow and its caption occupy, for the legend to avoid. */
function northArrowBox(caption: string, rotationDeg = 0): Box {
  const cx = northArrowCx(caption);
  const half = northCaptionHalf(caption);
  if (!rotationDeg) {
    return [cx - half, NORTH_TOP - NORTH_FONT - 6, cx + half, NORTH_TOP + NORTH_NEEDLE_H + NORTH_FONT + 6];
  }
  const g = northArrowLayout(caption, rotationDeg);
  const boxes = [g.needleBox, g.nBox, g.captionBox];
  const pad = 3;
  return [
    Math.min(...boxes.map((b) => b[0])) - pad,
    Math.min(...boxes.map((b) => b[1])) - pad,
    Math.max(...boxes.map((b) => b[2])) + pad,
    Math.max(...boxes.map((b) => b[3])) + pad,
  ];
}

function northArrowMarkup(caption: string, rotationDeg = 0): string {
  if (!caption.trim()) return '';
  const cx = northArrowCx(caption);
  const top = NORTH_TOP;
  const base = top + NORTH_NEEDLE_H;
  const p = (x: number, y: number) => `${round1(x)} ${round1(y)}`;
  const needles =
    `<path class="plate-north-needle" d="M ${p(cx, top)} L ${p(cx + NORTH_HALF_W, base)} L ${p(cx, base - 7)} Z" ` +
    `fill="var(--flaxman-ink)" stroke="none"/>` +
    `<path class="plate-north-needle-open" d="M ${p(cx, top)} L ${p(cx - NORTH_HALF_W, base)} L ${p(cx, base - 7)} Z" ` +
    `fill="none" stroke="var(--flaxman-ink)" stroke-width="0.7" stroke-linejoin="round"/>`;
  const cy = top + NORTH_NEEDLE_H / 2;
  const needleGroup = rotationDeg
    ? `<g transform="rotate(${northRotation(rotationDeg)} ${round1(cx)} ${round1(cy)})">${needles}</g>`
    : needles;
  const layout = northArrowLayout(caption, rotationDeg);
  const [nX, nY] = [layout.nX, layout.nY];
  const [cX, cY] = [layout.capX, layout.capY];
  return (
    `<g class="plate-north">` +
    // The two halves of the needle: the leading one solid, the trailing one
    // open, which is how a plan's arrow is engraved and how it stays legible
    // at 34 px without a fill heavy enough to read as a blot. Rotated as a
    // group about the needle centre so the N glyph and caption can stay
    // upright at the rotated tip / base.
    needleGroup +
    `<text class="plate-north-label" x="${round1(nX)}" y="${round1(nY)}" text-anchor="${layout.nAnchor}" ` +
    `font-family="var(--font-ui)" font-size="${NORTH_N_FONT}" letter-spacing="1" ` +
    `fill="var(--text)" paint-order="stroke" stroke="var(--scene-map-label-halo)" stroke-width="2" ` +
    `stroke-linejoin="round">N</text>` +
    `<text class="plate-north-caption" x="${round1(cX)}" y="${round1(cY)}" text-anchor="middle" ` +
    `font-family="var(--font-ui)" font-size="${NORTH_FONT}" letter-spacing="0.6" ` +
    `fill="var(--text-mid)" paint-order="stroke" stroke="var(--scene-map-label-halo)" stroke-width="2" ` +
    `stroke-linejoin="round">${escapeXml(caption)}</text>` +
    `</g>`
  );
}

// ── Hypsometric key ──────────────────────────────────────────────────────
// A graduated elevation scale: the sheet's own ground colour, then one cell
// per contour band up the ramp, with the metres marked under the boundaries.
// It replaces the single "High ground (hachured)" legend row a contoured
// plate used to get, which told a reader the colour meant height but never
// which height. Drawn only where there are at least two bands to graduate
// between; a hand-authored relief plate carries no elevations and gets
// nothing here.
const HYPS_CELL_W = 14;
const HYPS_CELL_H = 7;
const HYPS_FONT = 8;
/** At most this many numerals under the bar, always including the summit. */
const HYPS_MAX_TICKS = 5;

function hypsometricKey(plate: Plate) {
  const levels = hypsometricLevels(plate);
  if (levels.length < 2) return undefined;
  // Leave room before the last tick for a four-digit elevation.
  const stride = Math.max(1, Math.ceil(levels.length / (HYPS_MAX_TICKS - 1)));
  const last = levels.length - 1;
  const ticks = [0];
  for (let i = stride; i < last - 1; i += stride) ticks.push(i);
  ticks.push(last);
  const fills = ['var(--scene-map-land)', ...levels.map((level) => reliefRampToken(hypsometricStep(levels, level)))];
  return { title: 'Elevation, meters', levels, ticks, fills };
}

export interface PlateFurniture {
  scale?: { kind: 'geo'; pxPerKm: number } | { kind: 'metres'; pxPerMetre: number };
  north?: { caption: string; rotationDeg: number };
  elevation?: ReturnType<typeof hypsometricKey>;
}

/** Furniture for a viewer outside the sheet. Scale factors are in sheet units. */
export function plateFurniture(plate: Plate, viewport: Viewport, rotationDeg = plate.rotationDeg ?? 0): PlateFurniture {
  const scale: PlateFurniture['scale'] = usesLatLon(plate)
    ? { kind: 'geo', pxPerKm: geographicPxPerKm(viewport) }
    : plate.pxPerMetre !== undefined
      ? { kind: 'metres', pxPerMetre: plate.pxPerMetre }
      : undefined;
  const north = plate.north?.trim() ? { caption: plate.north, rotationDeg: northRotation(rotationDeg) } : undefined;
  return { scale, north, elevation: hypsometricKey(plate) };
}

/**
 * Just the panel geometry `hypsometricKeyMarkup` below draws — extracted
 * (2026-09-03, ruling 9 round 3, Grok finding 3) so the badge placer can know
 * where this panel WILL sit before `hypsometricKeyMarkup` itself is called,
 * without duplicating the layout arithmetic (and risking the two drifting
 * apart). `null` under the exact conditions `hypsometricKeyMarkup` draws
 * nothing: fewer than two levels, too wide for the sheet, or no vertical room
 * above the scale-bar family.
 */
function hypsometricKeyBox(plate: Plate, width: number, height: number): Box | null {
  const levels = hypsometricLevels(plate);
  if (levels.length < 2) return null;
  const barW = (levels.length + 1) * HYPS_CELL_W;
  const padX = 6;
  const padY = 5;
  const titleH = HYPS_FONT + 3;
  const panelW = barW + padX * 2;
  const panelH = padY * 2 + titleH + HYPS_CELL_H + 3 + HYPS_FONT;
  // A key wider than the sheet can spare, or with no room above the bar
  // scale, is not drawn at all: a truncated scale is worse than none.
  if (panelW > width * 0.62) return null;
  const x0 = SCALE_X0 - padX;
  // Stack above the scale-bar-family panel whenever one is drawn at the sheet's
  // own bottom-left — a real bbox (the geographic stades/km bar, scaleBarMarkup)
  // or a declared pxPerMetre (the schematic metre bar, metreBarMarkup) — and
  // only fall back to the sheet's own bottom margin when neither draws one.
  // Gated on `kind` before this fix (2026-09-02): trojan-plain-schematic-v2 is
  // `kind: "schematic"` but DOES carry a real bbox (the register is about the
  // camp/road content, not the coordinate space — see usesLatLon's own
  // comment), so the `kind`-only test put the key at the sheet's bottom
  // margin, squarely on top of the geographic scale bar drawn there too.
  const hasScaleBar = usesLatLon(plate) || plate.pxPerMetre !== undefined;
  const bottom = hasScaleBar ? scalePanelTop(height) - 6 : height - LABEL_MARGIN - 4;
  const y0 = bottom - panelH;
  if (y0 < LABEL_MARGIN) return null;
  return [x0, y0, x0 + panelW, y0 + panelH];
}

function hypsometricKeyMarkup(plate: Plate, width: number, height: number): string {
  const box = hypsometricKeyBox(plate, width, height);
  if (!box) return '';
  const key = hypsometricKey(plate);
  if (!key) return '';
  const { title, levels, ticks, fills } = key;
  const padX = 6;
  const padY = 5;
  const titleH = HYPS_FONT + 3;
  const [x0, y0, x1, y1] = box;
  const panelW = x1 - x0;
  const panelH = y1 - y0;
  const barW = panelW - padX * 2;

  const barX = x0 + padX;
  const barY = y0 + padY + titleH;

  const cells = fills.map((fill, i) =>
    `<rect x="${round1(barX + i * HYPS_CELL_W)}" y="${round1(barY)}" width="${HYPS_CELL_W}" ` +
      `height="${HYPS_CELL_H}" fill="${fill}"/>`,
  );

  const label = (x: number, y: number, s: string, anchor: LabelAnchor) =>
    `<text x="${round1(x)}" y="${round1(y)}" text-anchor="${anchor}" font-family="var(--font-ui)" ` +
    `font-size="${HYPS_FONT}" fill="var(--text-mid)" paint-order="stroke" ` +
    `stroke="var(--scene-map-label-halo)" stroke-width="2" stroke-linejoin="round">${escapeXml(s)}</text>`;

  const numerals = ticks.map((i) =>
    label(barX + (i + 1) * HYPS_CELL_W, barY + HYPS_CELL_H + 3 + HYPS_FONT, String(levels[i]), 'middle'),
  );

  return (
    `<g class="plate-hypsometric-key">` +
    `<rect class="plate-hypsometric-panel" x="${round1(x0)}" y="${round1(y0)}" width="${round1(panelW)}" ` +
    `height="${round1(panelH)}" rx="2" fill="var(--scene-map-label-halo)" fill-opacity="0.72" stroke="none"/>` +
    label(barX, y0 + padY + HYPS_FONT, title, 'start') +
    cells.join('') +
    `<rect x="${round1(barX)}" y="${round1(barY)}" width="${round1(barW)}" height="${HYPS_CELL_H}" ` +
    `fill="none" stroke="var(--plate-contour)" stroke-width="0.5" stroke-opacity="0.55"/>` +
    label(barX, barY + HYPS_CELL_H + 3 + HYPS_FONT, '0', 'middle') +
    numerals.join('') +
    `</g>`
  );
}

// ── Projection ───────────────────────────────────────────────────────────

// Coordinate space is declared by the PRESENCE of a bbox, not by `kind` and
// not by the bbox's own extent: a plate that carries a bbox projects its
// points as lat/lon through geo.ts; a plate with no bbox treats them as unit
// [u, v]. A schematic plate that wants unit space simply omits bbox.
function usesLatLon(plate: { bbox?: [number, number, number, number] }): boolean {
  return plate.bbox !== undefined;
}

// Projects one plate point into plate-pixel space. A sheet with a bbox runs
// the point through geo.ts's project() — the same projection that places
// gazetteer pins. A sheet without one treats the point as a unit [u, v] pair
// (0..1, top-left origin, same sense as SVG y-down) scaled directly by
// plate.size.
function projectPoint(plate: Plate, p: PlatePoint, viewport: Viewport): [number, number] {
  if (!usesLatLon(plate)) {
    return [p[0] * plate.size[0], p[1] * plate.size[1]];
  }
  return project(p as LatLon, viewport);
}

function projectPoints(plate: Plate, pts: PlatePoint[], viewport: Viewport): [number, number][] {
  return pts.map((p) => projectPoint(plate, p, viewport));
}

function bboxOf(points: [number, number][]): [number, number, number, number] {
  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;
  for (const [x, y] of points) {
    if (x < minX) minX = x;
    if (y < minY) minY = y;
    if (x > maxX) maxX = x;
    if (y > maxY) maxY = y;
  }
  return [minX, minY, maxX, maxY];
}

function pathD(points: [number, number][], close: boolean): string {
  if (points.length === 0) return '';
  const d = points
    .map(([x, y], i) => `${i === 0 ? 'M' : 'L'}${round1(x)},${round1(y)}`)
    .join(' ');
  return close ? `${d} Z` : d;
}

// A vertex this close to the sheet edge is where the neatline cut the
// geometry, not a place where the ground turns: it is a clipping artefact and
// must stay exactly where it is. Without this, rounding the corners of
// `sea-modern` (a polygon that runs along two frame edges) pulled the water
// off the frame and left wedges of land colour in the corners of the sheet.
const FRAME_EPS = 0.5;

function onFrame([x, y]: [number, number], width: number, height: number): boolean {
  return (
    Math.abs(x) <= FRAME_EPS ||
    Math.abs(x - width) <= FRAME_EPS ||
    Math.abs(y) <= FRAME_EPS ||
    Math.abs(y - height) <= FRAME_EPS
  );
}

/**
 * A polyline or ring drawn as a smooth curve rather than as a polygon:
 * quadratic Béziers from edge midpoint to edge midpoint, each vertex used as
 * the control point. The classic polyline-rounding construction — C1
 * continuous, deterministic, no extra data, and every piece of it stays
 * inside the triangle (midpoint, vertex, midpoint) whose three corners all
 * lie ON the original line. That containment is the honesty guarantee: the
 * curve cannot wander outside the polygon it rounds, and its distance from
 * the original line is bounded by the corner it cuts.
 *
 * Why it exists (2026-07-29, "when you zoom in, it's just big old lines"): a
 * line cut from a DEM and simplified with Douglas-Peucker is smooth ground
 * drawn as a spiky polygon, because DP keeps outliers and drops everything
 * between them. Smoothing the GEOMETRY instead would multiply the vertex
 * count in a file a human has to review; rounding it at draw time costs
 * nothing and is what a contour looks like.
 *
 * Extended 2026-07-29 from relief bands to every measured line on a
 * GEOGRAPHIC sheet — coast, region, band and river. The argument that was
 * used to hold coastlines back ("a coastline is a surveyed line and keeps its
 * vertices") is exactly backwards for the reconstructed Bronze Age shore,
 * whose own note declares it accurate to about a kilometre and generalised to
 * 275 m: drawn as straight facets meeting at sharp corners it asserts a
 * precision the data does not have, and the facets are an artefact of
 * Douglas-Peucker, not a claim about the ground. Smoothing it is the more
 * honest drawing, and it provably does not move the line (see
 * shared/__tests__/plate.test.ts, which measures the deviation in metres
 * against the declared tolerance and re-checks the shore's own calibration
 * against Hisarlık). Schematic plates are exempt: they are not surveys of
 * anything, and their zones are authored shapes.
 *
 * Two kinds of vertex are never rounded: the endpoints of an open line, and
 * any vertex lying on the sheet's frame (see FRAME_EPS).
 */
// The construction shared by the two consumers of the smoothing below: which
// vertices are hard, and where each rounded corner enters and leaves. Factored
// so the curve that is DRAWN and the curve a river is clipped against cannot
// drift apart — they are the same curve, read out two ways.
interface SmoothFrame {
  hard: boolean[];
  entry: (i: number) => [number, number];
  exit: (i: number) => [number, number];
}

function smoothFrame(points: [number, number][], closed: boolean, size: [number, number]): SmoothFrame {
  const n = points.length;
  const [width, height] = size;
  const hard = points.map(
    (p, i) => (!closed && (i === 0 || i === n - 1)) || onFrame(p, width, height),
  );
  const mid = (i: number, j: number): [number, number] => [
    (points[i][0] + points[j][0]) / 2,
    (points[i][1] + points[j][1]) / 2,
  ];
  return {
    hard,
    entry: (i) => (hard[i] ? points[i] : mid((i - 1 + n) % n, i)),
    exit: (i) => (hard[i] ? points[i] : mid(i, (i + 1) % n)),
  };
}

// Samples per rounded corner when the smoothed curve is flattened back to a
// polyline (see smoothPolyline). Four segments hold a quadratic to well under
// a tenth of a pixel at the corner sizes these sheets carry.
const SMOOTH_SAMPLES = 4;

/**
 * The same curve smoothPathD draws, flattened to a polyline. Used to test
 * containment against a water body's DRAWN edge rather than against the
 * polygon it is stored as: at a sharp inlet — a river's own valley cutting
 * into the shore — the rounded curve pulls back from the stored corner by
 * more than the line weight, so a river cut at the stored edge visibly poked
 * out into the water it was supposed to end at.
 */
function smoothPolyline(points: [number, number][], closed: boolean, size: [number, number]): [number, number][] {
  const n = points.length;
  if (n < 3) return points;
  const { hard, entry, exit } = smoothFrame(points, closed, size);
  const out: [number, number][] = [];
  const push = (p: [number, number]) => {
    const last = out[out.length - 1];
    if (!last || last[0] !== p[0] || last[1] !== p[1]) out.push(p);
  };
  for (let i = 0; i < n; i++) {
    const e = entry(i);
    push(e);
    if (hard[i]) continue;
    const x = exit(i);
    for (let s = 1; s <= SMOOTH_SAMPLES; s++) {
      const t = s / SMOOTH_SAMPLES;
      const u = 1 - t;
      push([
        u * u * e[0] + 2 * u * t * points[i][0] + t * t * x[0],
        u * u * e[1] + 2 * u * t * points[i][1] + t * t * x[1],
      ]);
    }
  }
  return out;
}

function smoothPathD(points: [number, number][], closed: boolean, size: [number, number]): string {
  const n = points.length;
  if (n < 3) return pathD(points, closed);
  const { hard, entry, exit } = smoothFrame(points, closed, size);
  const fmt = (p: [number, number]) => `${round1(p[0])},${round1(p[1])}`;

  const parts: string[] = [];
  let last = '';
  const lineTo = (p: [number, number]) => {
    const s = fmt(p);
    if (s === last) return;
    parts.push(`${parts.length === 0 ? 'M' : 'L'}${s}`);
    last = s;
  };
  for (let i = 0; i < n; i++) {
    lineTo(entry(i));
    if (hard[i]) continue;
    const e = exit(i);
    parts.push(`Q${fmt(points[i])} ${fmt(e)}`);
    last = fmt(e);
  }
  // A closed ring needs no explicit return to its start: whatever is left
  // between the last exit point and the first entry point is a straight run
  // along an original edge, which is exactly what Z draws.
  return closed ? `${parts.join(' ')} Z` : parts.join(' ');
}

// Resolves a place's plate-pixel position, or undefined if it has no
// defensible location on THIS plate. Apparatus honesty (CLAUDE.md hard
// rule): never force-pin. Geographic plates need `coords`; schematic plates
// need a `plateAnchors[plate.id]` unit anchor keyed for THIS plate, AND
// `positionBasis: "conjectural"` — docs/APPARATUS-SCHEMAS.md documents the
// two as required together (the pipeline validator, apparatus_places.py,
// rejects one without the other). A `plateAnchors` entry present without the
// matching `positionBasis` is NOT quietly honoured here either — it renders
// as unlocated, same as having no anchor at all.
function resolvePlacePosition(plate: Plate, place: PlatePlace, viewport: Viewport): [number, number] | undefined {
  if (plate.kind === 'schematic') {
    if (place.positionBasis !== 'conjectural') return undefined;
    const anchor = place.plateAnchors?.[plate.id];
    return anchor ? projectPoint(plate, anchor, viewport) : undefined;
  }
  return place.coords ? projectPoint(plate, place.coords, viewport) : undefined;
}

// ── Line-weight hierarchy ────────────────────────────────────────────────
// A small, deliberately short list of stroke widths (px, not colours — the
// theming rule governs colour, not weight) so the plate reads with a clear
// visual hierarchy rather than many near-identical linework weights: the
// coastline is the heaviest mark on the sheet; rivers next; built features
// (walls, routes) lighter still; fine marks (wall tick shorthand) lightest.
// ── The soft register ────────────────────────────────────────────────────
// One Gaussian blur, shared by the two features on these sheets whose extent
// is genuinely indefinite: the reconstructed Bronze Age shoreline (accurate
// to about a kilometre by its own note) and the delta wetland (which has no
// boundary at all). A blur is the only softening that is the same drawing at
// every magnification — a fade built out of nested bands has visible steps,
// and a fade built out of marks has countable marks. It carries no colour, so
// it costs the theming contract nothing.
//
// Two strengths, because the two claims are not equally vague. The shoreline
// has a POSITION -- it was derived from the 10 m contour precisely because
// that level passes 1.2 km north of Hisarlık, where the geoarchaeology puts
// the bay head -- so its band is tight: 4 px, about 110 m of ground on these
// sheets, enough that the edge is a gradient and not a line. The wetland has
// no position to soften, only a margin that never existed as a line at all,
// so it fades over roughly twice that.
// A third strength for the sandy barrier (2026-07-29). It is a BODY of ground
// rather than a line, so what is soft is its WIDTH: the 5 m contour locates
// its axis, nothing surveys how wide the bar was, and 6 px of blur says that
// without a legend. See the `barrier` case in renderLayer.
const SOFT_BLUR = { coast: 4, marsh: 8, barrier: 6 } as const;
type SoftKind = keyof typeof SOFT_BLUR;
const APPROX_BAND_WIDTH = 9;
const APPROX_BAND_OPACITY = 0.4;
const APPROX_CORE_WIDTH = 0.9;
// The drawn width of a barrier bar. Not a measurement — see BARRIER above and
// the layer's own note; the blur is what says so.
const BARRIER_BAND_WIDTH = 11;

const STROKE_WEIGHT = {
  coast: 2,
  river: 1.4,
  wall: 1.15,
  route: 1,
  tick: 0.75,
  tumulus: 1,
  /** The two faces of a restored wall band (see wallBandGlyph). */
  restoredFace: 0.9,
  /** The slant strokes inside it: lighter than the faces, so the band reads open. */
  restoredHatch: 0.55,
} as const;

/** The drawn face of a surveyed masonry band. See the `region` case in renderLayer. */
const MASONRY_EDGE_WIDTH = 1;
/**
 * A `kind: "wall", style: "poem"` stretch (2026-09-03, citadel wall-fix): the
 * poem names a STRETCH of a real fortification, not a wall of its own, so it
 * is drawn as a highlight over that stretch rather than a second fortification
 * — one stroke, no ticks, slightly heavier than the surveyed masonry's own
 * edge (MASONRY_EDGE_WIDTH) so the highlighted run reads against it. See the
 * `wall` case in renderLayer.
 */
const POEM_WALL_HIGHLIGHT_WIDTH = 1.5;
/** The silhouette of a pictorial hill profile (`style: "profile"`). See the `relief` case. */
const PROFILE_OUTLINE_WIDTH = 0.9;
/** A `shipRow` hull's outline, `style: "light"` only (shipcomp option 1). At 1x sheet scale. */
const SHIP_LIGHT_STROKE_WIDTH = 0.6;

// ── The named inset (`region`/`band` with `style: "inset"`, 2026-08-13) ────
// The Landmark's third map tier — locator, main sheet, NAMED inset — and the
// device that fixes a crowded corner without moving anything on the sheet
// (docs/TROAD-CARTOGRAPHY.md §3: "Three tiers: locator map → main map →
// *named* (not numbered) inset").
//
// It is a `region` style rather than a new layer KIND on purpose: the layer
// kinds are a closed enum validated twice over, here and in
// pipeline/homer_pipeline/apparatus_places.py's LAYER_KIND_ENUM, and a new
// one drifts the two schemas apart for a panel that is geometrically just a
// filled rectangle. `style` is validated on neither side beyond the
// stochastic set, so this costs the schema nothing.
//
// The panel is OPAQUE and framed in the sheet's own double-neatline
// proportions, because that is what makes it read as a separate sheet-within-
// a-sheet rather than as another wash on the plain. Its contents are ordinary
// layers, authored in the same unit space at whatever scale the author draws
// them: the inset carries no transform, so there is no second coordinate
// system for anything to go wrong in.
//
// `label` is the panel's own head, split on "|" into lines: the first in
// letterspaced caps (the inset's NAME — the Landmark keys marginal references
// to it by name, never by number), the rest in a small roman for the scale
// statement and any caveat. It is lettered here, at a fixed position in the
// panel's head strip, and deliberately NOT handed to layoutLabels — a title
// block whose position a solver may move is not a title block.
const INSET_FRAME_OUTER = 1;
const INSET_FRAME_INNER = 0.4;
const INSET_FRAME_GAP = 2.5;
const INSET_PAD = 9;
const INSET_HEAD_SIZE = 11;
const INSET_SUB_SIZE = 8.6;
const INSET_LINE_GAP = 3;

function insetMarkup(
  id: string,
  px: [number, number][],
  label: string | undefined,
  panel?: [number, number, number, number],
): string {
  const [x0, y0, x1, y1] = panel
    ? [panel[0], panel[1], panel[0] + panel[2], panel[1] + panel[3]]
    : bboxOf(px);
  const frame = (inset: number, w: number) =>
    `<rect x="${round1(x0 + inset)}" y="${round1(y0 + inset)}" width="${round1(x1 - x0 - inset * 2)}" ` +
    `height="${round1(y1 - y0 - inset * 2)}" fill="none" stroke="var(--flaxman-ink)" stroke-width="${w}"/>`;
  const parts = [
    `<rect data-feature-id="${escapeXml(id)}" class="plate-layer plate-layer-inset-panel" ` +
      `x="${round1(x0)}" y="${round1(y0)}" width="${round1(x1 - x0)}" height="${round1(y1 - y0)}" ` +
      `fill="var(--scene-map-label-halo)" fill-opacity="0.97" stroke="none"/>`,
    frame(INSET_FRAME_OUTER / 2, INSET_FRAME_OUTER),
    frame(INSET_FRAME_OUTER + INSET_FRAME_GAP, INSET_FRAME_INNER),
  ];
  const lines = (label ?? '').split('|').map((s) => s.trim()).filter(Boolean);
  let baseline = y0 + INSET_PAD + INSET_HEAD_SIZE;
  lines.forEach((line, i) => {
    if (i > 0) baseline += INSET_SUB_SIZE + INSET_LINE_GAP;
    const head = i === 0;
    const size = head ? INSET_HEAD_SIZE : INSET_SUB_SIZE;
    parts.push(
      `<text class="plate-inset-title" x="${round1(x0 + INSET_PAD)}" y="${round1(baseline)}" ` +
        `font-family="var(--font-ui)" font-size="${size}" font-weight="${head ? 600 : 400}" ` +
        `letter-spacing="${head ? round1(size * 0.14) : 0}" fill="var(--text${head ? '' : '-mid'})" ` +
        `paint-order="stroke" stroke="var(--scene-map-label-halo)" stroke-width="2" ` +
        // toUpperCase(), not toLocaleUpperCase() -- finding F5 (stage 6
        // review, 2026-09-03): see labelText's comment above.
        `stroke-linejoin="round">${escapeXml(head ? line.toUpperCase() : line)}</text>`,
    );
  });
  if (lines.length) {
    const ruleY = baseline + (lines.length > 1 ? INSET_SUB_SIZE : INSET_HEAD_SIZE) * 0.55;
    parts.push(
      `<path d="M ${round1(x0 + INSET_PAD)} ${round1(ruleY)} H ${round1(x1 - INSET_PAD)}" fill="none" ` +
        `stroke="var(--flaxman-ink)" stroke-width="0.5" stroke-opacity="0.6"/>`,
    );
  }
  return parts.join('');
}

/**
 * The drawing rectangle inside a framed inset panel: the panel less its pad on
 * three sides and less the head strip its own title block occupies. Derived
 * from exactly the arithmetic insetMarkup letters the head with, so content
 * can never be drawn under the title — the author picks the WINDOW, never has
 * to leave room for the lettering by hand.
 */
function insetContentRect(
  frame: [number, number, number, number],
  label: string | undefined,
): [number, number, number, number] {
  const [x0, y0, w, h] = frame;
  const lines = (label ?? '').split('|').map((s) => s.trim()).filter(Boolean);
  let top = y0;
  if (lines.length) {
    let baseline = y0 + INSET_PAD + INSET_HEAD_SIZE;
    for (let i = 1; i < lines.length; i++) baseline += INSET_SUB_SIZE + INSET_LINE_GAP;
    top = baseline + (lines.length > 1 ? INSET_SUB_SIZE : INSET_HEAD_SIZE) * 0.55;
  }
  const x = x0 + INSET_PAD;
  const y = top + INSET_PAD;
  return [x, y, w - INSET_PAD * 2, y0 + h - INSET_PAD - y];
}

/**
 * A Viewport that projects lat/lon straight into an inset's drawing rectangle,
 * in the SHEET's own pixel space — so `project`, `projectPoints`,
 * `resolvePlacePosition` and `renderLayer` all work inside an inset with no
 * second code path and no per-call offset to forget.
 *
 * The translation rides on `width`/`height`, which `project` uses ONLY as the
 * centre of the frame it draws into (`x = width/2 + …`). Setting them to
 * `2·x0 + w` and `2·y0 + h` puts that centre at the rectangle's own centre,
 * which is the translation, exactly. `unproject` reads them the same way, so
 * the round trip still holds. Nothing else in this module reads a viewport's
 * width/height (the scale bar takes the frame size as its own argument).
 */
function insetWindowViewport(
  rect: [number, number, number, number],
  bbox: [number, number, number, number],
  rotationDeg: number,
): Viewport {
  const [x0, y0, w, h] = rect;
  const fitted = viewportFromBBox(bbox, [w, h], rotationDeg);
  return { ...fitted, width: 2 * x0 + w, height: 2 * y0 + h };
}

/** A framed inset panel that is a projected window (PlateLayer.insetBBox). */
interface InsetWindow {
  id: string;
  frame: [number, number, number, number];
  rect: [number, number, number, number];
  viewport: Viewport;
}

function insetWindows(plate: Plate): Map<string, InsetWindow> {
  const out = new Map<string, InsetWindow>();
  for (const layer of plate.layers) {
    if (layer.style !== 'inset' || !layer.frame || !layer.insetBBox) continue;
    const rect = insetContentRect(layer.frame, layer.label);
    out.set(layer.id, {
      id: layer.id,
      frame: layer.frame,
      rect,
      viewport: insetWindowViewport(rect, layer.insetBBox, plate.rotationDeg ?? 0),
    });
  }
  return out;
}

/** The dotted register a restored line takes when it has no width to be drawn at. */
const RESTORED_LINE_WIDTH = 0.85;
const RESTORED_LINE_DASH = '1 3.2';
/**
 * The poem's own register (`style: "poem"`): a longer, plainly OPEN dash, so it
 * cannot be mistaken for either evidential register beside it — Dörpfeld's
 * restoration is a tight dot in the sheet's ink, this is a stroke in the mid-ink
 * every conjectural position on a plate already uses.
 */
const POEM_STROKE_WIDTH = 0.95;
const POEM_DASHARRAY = '4 3';

// ── The plan register (`style: "plan"`, 2026-09-03, ruling 13) ───────────
// A building the poem describes, drawn the way an engraved city plan draws
// one: walls as solid bars at their thickness in metres, partitions at half
// that, a colonnade as a row of dots, an anta or a seat as a filled piece.
// Solid in the conjectural ink (`--text-mid`), never in the survey's masonry
// tone: the poem's walls are as solid as Dörpfeld's, and the ink says which is
// which. Everything is in metres and scales with the viewport, so the same
// layer drawn on the map face at 1/32 of the panel's scale is under
// PLAN_MIN_WALL_PX wide and draws nothing but its outline reservation.
const PLAN_WALL_M = 1.2;
/** A rock-cut ditch's default drawing width, metres (see PlateLayer.widthM). */
const CUT_DEFAULT_WIDTH_M = 3;
/** Scrub marks' default spacing on the ground, and the closest they may be drawn. */
const SCRUB_SPACING_M = 12;
const SCRUB_MIN_SPACING_PX = 3;
const PLAN_COLUMN_M = 2.4;
const PLAN_COLUMN_R_M = 0.45;
const PLAN_MIN_WALL_PX = 0.35;

function circlePath(cx: number, cy: number, r: number): string {
  return `M ${round1(cx - r)} ${round1(cy)} a ${round1(r)} ${round1(r)} 0 1 0 ${round1(2 * r)} 0 a ${round1(r)} ${round1(r)} 0 1 0 ${round1(-2 * r)} 0 Z`;
}

/**
 * Column centres along a run, one every `spacing` px, the row centred on the
 * run so the end columns stand clear of whatever the run ends at. A run
 * shorter than one spacing gets one column at its middle.
 */
export function columnDots(run: [number, number][], spacing: number): [number, number][] {
  if (run.length < 2 || !(spacing > 0)) return [];
  const seg: number[] = [];
  let total = 0;
  for (let i = 1; i < run.length; i++) {
    const d = Math.hypot(run[i][0] - run[i - 1][0], run[i][1] - run[i - 1][1]);
    seg.push(d);
    total += d;
  }
  // A run of exactly k spacings carries k + 1 columns: the epsilon keeps a
  // 2.4 m run at 2.4 m spacing from rounding down to one column.
  const n = Math.max(1, Math.floor(total / spacing + 1e-6) + 1);
  const pad = (total - (n - 1) * spacing) / 2;
  const out: [number, number][] = [];
  for (let k = 0; k < n; k++) {
    let t = pad + k * spacing;
    let i = 0;
    while (i < seg.length - 1 && t > seg[i]) {
      t -= seg[i];
      i++;
    }
    const f = seg[i] > 0 ? Math.min(1, t / seg[i]) : 0;
    out.push([run[i][0] + (run[i + 1][0] - run[i][0]) * f, run[i][1] + (run[i + 1][1] - run[i][1]) * f]);
  }
  return out;
}

/** Sheet pixels per metre of ground at `lat`, under this viewport; 0 on a plate with no bbox. */
function pxPerMetre(plate: Plate, viewport: Viewport, at: PlatePoint): number {
  if (!plate.bbox) return 0;
  const a = projectPoint(plate, at, viewport);
  const b = projectPoint(plate, [at[0] + 1 / 111320, at[1]], viewport);
  return Math.hypot(b[0] - a[0], b[1] - a[1]);
}

// ── Layer rendering ──────────────────────────────────────────────────────

// Which lettering register a layer's own name belongs to (see LABEL_STYLES).
const LAYER_LABEL_ROLE: Record<LayerKind, LabelRole> = {
  coast: 'water',
  river: 'water',
  relief: 'region',
  shipRow: 'minor',
  wall: 'minor',
  route: 'minor',
  region: 'region',
  band: 'region',
  tumulus: 'minor',
};

// A river layer's role on a GEOGRAPHIC plate only (2026-08-10, landmark-label
// lane): `river`, not `water` — set along the channel in mixed case, not
// letterspaced caps over an area (see the `river` LABEL_STYLES entry). Every
// other layer kind, and a river layer on a SCHEMATIC plate, keeps exactly
// LAYER_LABEL_ROLE's existing mapping — the citadel plate, the shield and the
// Trojan-plain schematic sheet author no `river` layers as of this writing,
// but the gate is on plate kind, not on absence, so a future one stays safe.
function layerLabelRole(kind: LayerKind, plateKind: PlateKind): LabelRole {
  if (plateKind === 'geographic' && kind === 'river') return 'river';
  return LAYER_LABEL_ROLE[kind];
}

// An area name is set at the shape's own centre; a linear feature's name is
// set beside the middle of its run, not beside the centre of its bounding box
// (which for a curving river is often not on the river at all).
const AREA_LAYER_KINDS: ReadonlySet<LayerKind> = new Set<LayerKind>(['region', 'band', 'relief']);

interface RenderedLayer {
  markup: string;
  feature: RenderedFeature;
  labelAnchor: Box;
  labelCentred: boolean;
  labelRole: LabelRole;
  /** The feature's own run, for a name set along the line (rivers, coasts, walls, routes). */
  labelPath?: [number, number][];
  /** Projected polygon of an area layer, for centred-label interior fallback (stage 5c). */
  labelArea?: [number, number][];
  /**
   * Markup this layer needs drawn UNDER another layer rather than in its own
   * paint slot — the drowned reaches of a river (see the water section
   * below). Keyed by the layer id it must precede.
   */
  submerged?: { layerId: string; markup: string }[];
}

// ── Water, and where a river stops ───────────────────────────────────────
// A river is painted BENEATH any water it crosses (2026-07-29). The defect
// this fixes was substantive, not cosmetic: our rivers are modern OSM
// watercourses, and their lower reaches cross ground that was under water in
// 1200 BC. Drawn over the reconstructed lagoon they asserted a Bronze Age
// river exactly where the plate's own evidence says there was sea.
//
// The mechanism is paint ORDER, not a cut, and that is the whole point of it:
// no geometry is discarded and none is invented — the union of everything
// drawn is still exactly the surveyed course. The renderer splits a river at
// the edge of every water body on the sheet and hands each submerged reach to
// that water layer's own paint slot, immediately under its fill. So:
//
//   - the water is drawn: its opaque fill covers the reach, and the river
//     visibly ends at that shoreline, exactly where the DRAWN edge falls
//     (which is why the split needs no sub-pixel accuracy — the cut is under
//     the fill, and the smoothed curve, not the split point, is what shows);
//   - the water is toggled off: the fill goes with it, the reach is revealed,
//     and the river runs on to the next shoreline it meets. A river's mouth
//     is a function of which shoreline you are drawing, so it follows the
//     layer toggles for free, with no state for the component to track — the
//     water itself is what hides the reach.
//
// A reach drowned by the sheet's own `ground: "sea"` (the Troad sheet) is
// simply not drawn: the ground is the bottom of the paint stack, so "beneath
// the sea" means invisible there, and the ground carries no toggle.
//
// No plate field configures any of this, deliberately. There is nothing to
// author, nothing to forget on the next river, and nothing for the two
// implementations of the plate schema to drift on — the rule is a property of
// the drawing, not a claim in the data. `marsh` is not water for this
// purpose: a channel through a wetland is a channel, and the Scamander
// crossing the delta swamp is drawn as it always was.
interface WaterBody {
  /** The layer whose fill paints this water; null for the sheet's sea ground. */
  layerId: string | null;
  contains(p: [number, number]): boolean;
  /** The rings whose crossing changes `contains` — see runsWhere. */
  edges: [number, number][][];
}

/** Even-odd across a body's rings — matches the `fill-rule="evenodd"` the coast body is painted with. */
function insideRings(rings: [number, number][][], p: [number, number]): boolean {
  let inside = false;
  for (const ring of rings) if (pointInPolygon(p, ring)) inside = !inside;
  return inside;
}

// A body's rings as they are DRAWN: smoothed on a geographic sheet, exactly
// as renderLayer's own `lineD` smooths them, so a river ends on the line the
// reader sees and not on the polyline behind it.
function bodyRings(plate: Plate, layer: PlateLayer, viewport: Viewport): [number, number][][] {
  const asDrawn = (pts: PlatePoint[]): [number, number][] => {
    const px = projectPoints(plate, pts, viewport);
    return plate.kind === 'geographic' ? smoothPolyline(px, true, plate.size) : px;
  };
  const rings: [number, number][][] = [];
  if (layer.polygon && layer.polygon.length >= 3) rings.push(asDrawn(layer.polygon));
  for (const ring of layer.rings ?? []) {
    if (ring.length >= 3) rings.push(asDrawn(ring));
  }
  return rings;
}

// Every body of water on the sheet, in paint order. A `land`-filled body is
// collected too, but only to define the sea ground's own extent: on a
// `ground: "sea"` plate the water is everything the land bodies do not cover.
function collectWaterBodies(plate: Plate, viewport: Viewport): WaterBody[] {
  const bodies: WaterBody[] = [];
  const landBodies: [number, number][][][] = [];
  for (const layer of plate.layers) {
    const fill =
      layer.fill ?? (layer.kind === 'region' || layer.kind === 'band' ? DEFAULT_REGION_FILL : undefined);
    if (fill === undefined || (!WATER_FILLS.has(fill) && fill !== 'land')) continue;
    const rings = bodyRings(plate, layer, viewport);
    if (rings.length === 0) continue;
    if (fill === 'land') landBodies.push(rings);
    else bodies.push({ layerId: layer.id, contains: (p) => insideRings(rings, p), edges: rings });
  }
  if ((plate.ground ?? 'land') === 'sea') {
    bodies.push({
      layerId: null,
      contains: (p) => !landBodies.some((rings) => insideRings(rings, p)),
      edges: landBodies.flat(),
    });
  }
  return bodies;
}

// ── Reserving open water by its SHAPE, not its box (2026-09-02) ──────────
// The label solver must keep names off open water (see the `denseBoxes`
// push for WATER_FILLS in renderPlate's layer loop) — but a water region's
// bounding BOX is the wrong reservation whenever the water isn't itself
// box-shaped. On the Trojan Plain sheet the `sea-modern` layer traces the
// Hellespont along one edge of the plate, so its bbox spans the sheet's
// FULL HEIGHT and reserved the entire width of the plain as "water,"
// burying four perfectly dry land labels (besik-sivritepe, kesik-tepe,
// kum-tepe, uvecik-tepe) under the open-water suppression rule.
//
// The fix rasterizes the polygon: walk a grid over its bbox at
// WATER_RESERVE_CELL spacing (the same subdivision lineworkExtent's
// corridor uses), keep the cells whose CENTRE tests inside the ring set
// (insideRings, the same even-odd test the coast itself is painted with),
// and merge kept cells into horizontal runs per row so the solver still
// sees a modest handful of boxes rather than one per cell. General to any
// plate, any water layer — nothing here names a sheet.
const WATER_RESERVE_CELL = LINEWORK_RESERVE_STEP;

function waterReservationBoxes(rings: [number, number][][], bbox: Box): Box[] {
  const [bx1, by1, bx2, by2] = bbox;
  const out: Box[] = [];
  for (let y = by1; y < by2; y += WATER_RESERVE_CELL) {
    let runStart: number | null = null;
    let x = bx1;
    for (; x < bx2; x += WATER_RESERVE_CELL) {
      const inside = insideRings(rings, [x + WATER_RESERVE_CELL / 2, y + WATER_RESERVE_CELL / 2]);
      if (inside && runStart === null) runStart = x;
      else if (!inside && runStart !== null) {
        out.push([runStart, y, x, y + WATER_RESERVE_CELL]);
        runStart = null;
      }
    }
    if (runStart !== null) out.push([runStart, y, x, y + WATER_RESERVE_CELL]);
  }
  return out;
}

// ── The paint stack (2026-07-29) ─────────────────────────────────────────
// The order layers are PAINTED in, which is deliberately not the order they
// are authored in.
//
// The defect: two independent derivations of "where the land ends" are on
// these sheets — the hypsometric bands are contour polygons cut from the SRTM
// terrain grid (`scripts/prep-terrain-contours.py`), the shorelines are traced
// from the Copernicus GLO-30 water-body mask (`scripts/prep-troad-basemap.py`)
// — and they were generalised with different tolerances. They cannot be made
// to agree to the metre, and on the Trojan-plain sheet the lowest band
// overshot the drawn coast by a pixel or two, leaving a pale cream fringe
// sitting on the water outboard of the coast stroke. `sea-modern` was
// authored FIRST, under everything, so every relief band painted on top of it.
//
// The fix is paint order, not a re-cut of geometry: a land band cannot render
// over sea if the water is painted after the relief, whatever the two
// derivations disagree about, and nothing has to be clipped, buffered or
// re-traced. Same principle as the submerged river reaches above — where two
// honest drawings collide, the one that is water wins, and it wins by being
// painted later.
//
// Four slots, STABLE within each, so authored order still decides everything
// else and a layer that does not move emits byte-identical markup:
//   0  land bodies      a `fill: "land"` body IS the ground the relief sits on
//                       (the Troad sheet's mainland and islands, on a
//                       `ground: "sea"` plate) — it must stay under the bands
//   1  relief           land only, and never over water
//   2  water bodies     open sea and lagoon
//   3  everything else  the marsh (a TRANSLUCENT wash over terrain, with
//                       contours reading through it — never swept into the
//                       water group), coasts, rivers, walls, ship rows,
//                       tumuli, lettering zones
function paintRank(layer: PlateLayer): number {
  const fill =
    layer.fill ?? (layer.kind === 'region' || layer.kind === 'band' ? DEFAULT_REGION_FILL : undefined);
  if (fill === 'land') return 0;
  if (layer.kind === 'relief') return 1;
  if (fill !== undefined && WATER_FILLS.has(fill)) return 2;
  // Restoration goes UNDER survey, always (2026-07-30, citadel plate). It is the
  // oldest rule on an excavation plan and it is a rule about paint order, not
  // about geometry: a restored line runs behind the stone that was actually
  // found, so where the two meet the survey is what a reader sees. It buys three
  // things at once here — the restored circuit slides under the broken wall face
  // at each end instead of floating past it, the terrace lines pass behind the
  // house blocks they cross rather than through them, and Dörpfeld's completed
  // building plans sit behind the fragments of them that survive.
  if (layer.kind === 'wall' && layer.style === 'restored') return 2.5;
  // And the poem goes under the restoration, for the same reason one step
  // further out: it is the least evidenced of the three registers, so where it
  // meets either of the others, the other is what a reader sees.
  if (layer.style === 'poem' || layer.style === 'plan') return 2.4;
  return 3;
}

// Where segment a→b crosses the edges of `rings`, as parameters in (0, 1),
// ascending. Exact, not searched: the boundary is a polygon, so the crossing
// is the intersection of two line segments and there is nothing to bisect
// toward.
function segmentCrossings(
  a: [number, number],
  b: [number, number],
  rings: [number, number][][],
): number[] {
  const dx = b[0] - a[0];
  const dy = b[1] - a[1];
  const ts: number[] = [];
  for (const ring of rings) {
    for (let i = 0; i < ring.length; i++) {
      const c = ring[i];
      const d = ring[(i + 1) % ring.length];
      const ex = d[0] - c[0];
      const ey = d[1] - c[1];
      const den = dx * ey - dy * ex;
      if (den === 0) continue; // parallel, including both degenerate cases
      const t = ((c[0] - a[0]) * ey - (c[1] - a[1]) * ex) / den;
      const u = ((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / den;
      if (t > 0 && t < 1 && u >= 0 && u <= 1) ts.push(t);
    }
  }
  return [...new Set(ts)].sort((p, q) => p - q);
}

// The maximal runs of `px` over which `inside` holds, cut at the exact
// crossings so that the runs on the two sides of a shoreline share a point:
// the line is split, never gapped.
//
// `boundaries` are the rings that can change `inside`'s answer, and passing
// them is not an optimisation — it is the whole correctness of this function
// (2026-07-29). Sampling `inside` at the polyline's own VERTICES misses any
// reach shorter than the gap between two of them: where two water bodies are
// separated by less ground than one segment of a river, both of that
// segment's ends are wet, no run opens on the dry reach between them, and
// that stretch of river is drawn by nobody. Measured on the plain sheet
// before this fix: 141 m of the Karamenderes, crossing the sandy bar between
// the Bronze Age lagoon and the modern sea inside a single 255 m segment.
// So each segment is split at every crossing first, and each piece is then
// decided by its MIDPOINT — a point that cannot sit on a boundary, where a
// containment test is ill-defined.
function runsWhere(
  px: [number, number][],
  inside: (p: [number, number]) => boolean,
  boundaries: [number, number][][] = [],
): [number, number][][] {
  const nodes: [number, number][] = [];
  for (let i = 0; i < px.length; i++) {
    nodes.push(px[i]);
    if (i + 1 === px.length) break;
    for (const t of segmentCrossings(px[i], px[i + 1], boundaries)) {
      nodes.push([px[i][0] + (px[i + 1][0] - px[i][0]) * t, px[i][1] + (px[i + 1][1] - px[i][1]) * t]);
    }
  }
  const out: [number, number][][] = [];
  let run: [number, number][] | null = null;
  for (let i = 0; i + 1 < nodes.length; i++) {
    const [a, b] = [nodes[i], nodes[i + 1]];
    if (a[0] === b[0] && a[1] === b[1]) continue; // a crossing that landed on a vertex
    if (inside([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2])) {
      if (!run) {
        run = [a];
        out.push(run);
      }
      run.push(b);
    } else {
      run = null;
    }
  }
  return out.filter((r) => r.length >= 2);
}

// The single run a linear layer's name is set along: its path/trace, or — for
// a coast, which may carry several rings — the longest one, since that is the
// stretch with room for the name.
function linearRun(plate: Plate, layer: PlateLayer, viewport: Viewport): [number, number][] | undefined {
  let pts: PlatePoint[] | undefined;
  if (layer.kind === 'river' || layer.kind === 'route') pts = layer.path;
  else if (layer.kind === 'wall') pts = layer.trace;
  else if (layer.kind === 'coast') {
    for (const ring of layer.rings ?? []) {
      if (!pts || ring.length > pts.length) pts = ring;
    }
  }
  if (!pts || pts.length < 2) return undefined;
  const px = projectPoints(plate, pts, viewport);
  // A restored wall is drawn as a BAND, not a line, so its name has to be set
  // clear of the band or the label's halo punches a hole through the masonry it
  // is naming. Offset to the band's outer side — the opposite of the side
  // wallGlyph ticks, which is the field side of a fortification — by half the
  // width plus the label's own baseline offset.
  if (layer.kind === 'wall' && layer.style === 'restored' && layer.width !== undefined) {
    return offsetPolyline(px as PlatePoint[], -traceSide(px as PlatePoint[]) * (layer.width / 2 + 4));
  }
  return px;
}

// ── Which drawn linework the lettering has to keep off ───────────────────
// A RULE, keyed on layer kind, not a list of layers or sheets: any plate that
// declares a coast or a wall gets its linework reserved, on every sheet, for
// free. Two kinds qualify, and the test for qualifying is the same one the
// ship-row block already passed — the ink is dense enough, and wide enough,
// that a name laid across it is unreadable and so is the feature underneath.
//
// Deliberately NOT in the table:
//   - `river`, because a river is named ALONG its own channel (see the
//     textPath branch in layoutLabels): reserving its corridor would forbid
//     the one placement its name actually wants.
//   - `route`, because a route is a dotted hairline. A name crossing it stays
//     legible and so does the route — reserving every road on a sheet would
//     spend the solver's freedom on a collision nobody can see.
// Adding a kind here is the whole extension mechanism; nothing below is
// aware of any particular plate.
//
// Exported (2026-09-03, ruling 9 round 3, Grok finding 1) so plate.test.ts's
// E7 check can measure a badge's clearance from a wall's corridor with the
// SAME half-width the renderer itself reserves, rather than importing or
// re-deriving STROKE_WEIGHT/WALL_TICK_LENGTH and risking the two drifting
// apart.
export function lineworkReserveHalfWidth(layer: PlateLayer): number | undefined {
  switch (layer.kind) {
    case 'coast':
      // The shoreline stroke, plus the outermost waterline running beside it.
      return (layer.width ?? STROKE_WEIGHT.coast) / 2 + DEFAULT_WATERLINE_OFFSETS[DEFAULT_WATERLINE_OFFSETS.length - 1];
    case 'wall':
      // A restored wall is a BAND of its own declared width; a plain one is a
      // line with ticks standing off one side; a poem-style highlight is a
      // single centred stroke with no ticks at all (see the `wall` case in
      // renderLayer). All three measured from the glyph/markup that actually
      // draws them, so this cannot drift from what is on the sheet.
      if (layer.style === 'poem') return POEM_WALL_HIGHLIGHT_WIDTH / 2;
      return layer.style === 'restored' && layer.width !== undefined
        ? layer.width / 2 + STROKE_WEIGHT.restoredFace
        : STROKE_WEIGHT.wall / 2 + WALL_TICK_LENGTH;
    default:
      return undefined;
  }
}

/**
 * The wall's own drawn INK, not the wider corridor `lineworkReserveHalfWidth`
 * reserves for a NAME (2026-09-03, ruling 9 round 4). A plain wall's ticks
 * stand off only ONE side of the trace (see wallGlyph/traceSide) — the tick
 * itself starts ON the centreline and reaches WALL_TICK_LENGTH plus its own
 * stroke's half-width, which is the wall's real extent on that side; the
 * OTHER side has nothing past the wall's own centred stroke. So this is a
 * PAIR, `[towardTickSide, awayFromTickSide]`, each with a 1px clearance so a
 * disc doesn't kiss the stroke — never a single symmetric number, which is
 * what let the previous guard (using `lineworkReserveHalfWidth` for both
 * sides) call a disc 9.19px from the centreline, on the side with NO tick,
 * an offender. A restored wall is a band, faced on both sides alike, so its
 * pair is symmetric. Returns undefined for anything that isn't a wall.
 */
export function wallInkHalfWidth(layer: PlateLayer): [number, number] | undefined {
  if (layer.kind !== 'wall') return undefined;
  const CLEARANCE = 1;
  if (layer.style === 'poem') {
    // A highlight, faced alike on both sides — no tick to stand off one of
    // them (see the `wall` case in renderLayer and POEM_WALL_HIGHLIGHT_WIDTH).
    const half = POEM_WALL_HIGHLIGHT_WIDTH / 2 + CLEARANCE;
    return [half, half];
  }
  if (layer.style === 'restored' && layer.width !== undefined) {
    const half = layer.width / 2 + STROKE_WEIGHT.restoredFace / 2 + CLEARANCE;
    return [half, half];
  }
  if (layer.style === 'restored') {
    // The dotted register (see the `restored`-without-`width` branch of
    // renderLayer): a fine line, no ticks, so both sides match.
    const half = RESTORED_LINE_WIDTH / 2 + CLEARANCE;
    return [half, half];
  }
  const tickSide = WALL_TICK_LENGTH + STROKE_WEIGHT.tick / 2 + CLEARANCE;
  const otherSide = STROKE_WEIGHT.wall / 2 + CLEARANCE;
  return [tickSide, otherSide];
}

/**
 * Whether a disc of radius `r` centred at `(px, py)` clears a wall's drawn
 * ink — a true point-to-segment distance against each leg of the wall's own
 * rendered trace, checked on the correct side (`halfWidths` is the pair
 * `wallInkHalfWidth` returns, `side` the same `traceSide` sign `wallGlyph`
 * draws its ticks with). NOT `lineworkExtent`'s axis-aligned boxes: those
 * inflate a segment's bounding box by the half-width on BOTH axes rather
 * than the true perpendicular offset, which over-reaches badly on a shallow
 * diagonal leg — measured on the live sheet, a disc 9.19px from the
 * achaean-wall centreline (comfortably clear of even the 4.375px tick band)
 * still landed inside that boxed corridor. This is what the placer uses to
 * make a wall a HARD obstacle (see renderPlate) and what plate.test.ts's E7
 * guard checks against, so the two cannot disagree by construction.
 */
/**
 * The single-LEG math `discClearsWallInk` walks the whole trace with — split
 * out so the badge placer's hot path (see `nearWallLegs` in `seatBadge`) can
 * call it directly on its own pre-filtered legs without wrapping each pair
 * back into a `points` array first. Same function either way, so the two
 * callers cannot drift apart; this exists for allocation, not for a second
 * definition of the geometry.
 */
function wallLegClears(
  x1: number,
  y1: number,
  x2: number,
  y2: number,
  side: 1 | -1,
  halfWidths: [number, number],
  px: number,
  py: number,
  r: number,
): boolean {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const len2 = dx * dx + dy * dy;
  if (len2 < 1e-9) return true;
  const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / len2));
  const nx = x1 + t * dx;
  const ny = y1 + t * dy;
  const dist = Math.hypot(px - nx, py - ny);
  // Which side of THIS leg the point falls on, by the same sign convention
  // wallGlyph's tick normal uses (nx = -uy*side, ny = ux*side): the dot of
  // (point - leg start) with that normal has the sign of `side * cross`,
  // where `cross` is the 2D cross product of the leg direction and the
  // vector to the point.
  const cross = dx * (py - y1) - dy * (px - x1);
  const towardTick = cross === 0 || Math.sign(cross) === side;
  const half = towardTick ? halfWidths[0] : halfWidths[1];
  return dist >= half + r;
}

export function discClearsWallInk(
  points: [number, number][],
  side: 1 | -1,
  halfWidths: [number, number],
  px: number,
  py: number,
  r: number,
): boolean {
  for (let i = 0; i + 1 < points.length; i++) {
    const [x1, y1] = points[i];
    const [x2, y2] = points[i + 1];
    if (!wallLegClears(x1, y1, x2, y2, side, halfWidths, px, py, r)) return false;
  }
  return true;
}

/**
 * Every run a reservable layer actually draws, projected. `linearRun` above
 * answers a different question — which single run should carry the NAME — so
 * for a coast it returns only the longest ring. A reservation has to cover all
 * of them, or a name walks over the rings that one skipped.
 */
function lineworkRuns(plate: Plate, layer: PlateLayer, viewport: Viewport): [number, number][][] {
  const runs: PlatePoint[][] =
    layer.kind === 'wall' ? (layer.trace ? [layer.trace] : []) : layer.kind === 'coast' ? (layer.rings ?? []) : [];
  return runs.map((run) => projectPoints(plate, run, viewport)).filter((px) => px.length >= 2);
}

// ── Relief steepness signal (2026-07-28, hachure lane) ──────────────────
// hachure() itself draws one polygon at one fixed density; a relief BODY cut
// by the terrain lane into nested contour bands (Ida at 200/400/600/800/
// 1200 m, the plain at 20-100 m) needs the density read back out of that
// nesting, because geometry alone can't hand "how steep" to the drawing
// routine — that has to happen here, at the renderer. Two signals, both
// already visible in the plate's own polygons (no slope invented, no
// elevation parsed out of a `note` string):
//   - nesting depth: how many OTHER relief polygons on this plate contain
//     this one's centroid. Bands stacked tightly over the same footprint
//     (Ida's 600/800/1200 m family) mean the ground climbs fast there.
//   - relative area: a polygon small next to the plate's biggest relief body
//     reads as a knob or a summit, not a plateau.
// The two average into one 0..1 "steepness" score; RELIEF_SPACING_*/
// RELIEF_WEIGHT_* interpolate against it below — a tightly nested, small
// polygon draws dense and a little heavier (a massif); a broad, unnested one
// draws sparse and light (open ground). A plate with only one relief layer
// (or a relief layer with no siblings surviving projection) has nothing to
// compare against and gets the gentle end outright, not a divide-by-zero.

/** Twice-halved shoelace sum, signed: its sign gives a ring's winding. */
function polygonSignedArea(pts: [number, number][]): number {
  let a = 0;
  for (let i = 0; i < pts.length; i++) {
    const [x1, y1] = pts[i];
    const [x2, y2] = pts[(i + 1) % pts.length];
    a += x1 * y2 - x2 * y1;
  }
  return a / 2;
}

function polygonArea(pts: [number, number][]): number {
  let a = 0;
  for (let i = 0; i < pts.length; i++) {
    const [x1, y1] = pts[i];
    const [x2, y2] = pts[(i + 1) % pts.length];
    a += x1 * y2 - x2 * y1;
  }
  return Math.abs(a) / 2;
}

// `n` is the sample grid's density; 8 is what the centred-name fallback has
// always used and stays the default. Zone letters pass a finer grid (ruling 9,
// 2026-09-03): a small zone drawn tight around the feature it names — "the
// walls of Troy" — has only a handful of 8×8 samples inside it at all, and
// every one of them can land on a pin.
function interiorSamplePoints(polygon: [number, number][], centroid: [number, number], n = 8): [number, number][] {
  if (polygon.length < 3) return [];
  const [minX, minY, maxX, maxY] = bboxOf(polygon);
  const out: [number, number][] = [];
  for (let i = 1; i < n; i++) {
    for (let j = 1; j < n; j++) {
      const p: [number, number] = [minX + ((maxX - minX) * i) / n, minY + ((maxY - minY) * j) / n];
      if (pointInPolygon(p, polygon)) out.push(p);
    }
  }
  const [cx, cy] = centroid;
  out.sort((a, b) => Math.hypot(a[0] - cx, a[1] - cy) - Math.hypot(b[0] - cx, b[1] - cy));
  return out;
}

function polygonCentroid(pts: [number, number][]): [number, number] {
  let cx = 0;
  let cy = 0;
  for (const [x, y] of pts) {
    cx += x;
    cy += y;
  }
  return [cx / pts.length, cy / pts.length];
}

// Standard ray-casting point-in-polygon test (even-odd rule) — purely
// geometric, same posture as wallGlyph's own shoelace-style side test.
function pointInPolygon(pt: [number, number], polygon: [number, number][]): boolean {
  const [px, py] = pt;
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [xi, yi] = polygon[i];
    const [xj, yj] = polygon[j];
    const crosses = yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi) + xi;
    if (crosses) inside = !inside;
  }
  return inside;
}

function clamp01(n: number): number {
  return Math.min(1, Math.max(0, n));
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t;
}

// Both ends are lighter than the module's old flat 7px spacing / 1.6px
// weight defaults (2026-07-28: "the eastern half of the plain reads as a
// broad tan field competing with the labels") — relief sits UNDER the map,
// so even the steep end is thinner than the old uniform weight; density,
// not ink weight, is what is meant to read as "massif."
const RELIEF_SPACING_GENTLE = 11;
const RELIEF_SPACING_STEEP = 4.5;
const RELIEF_WEIGHT_GENTLE = 0.9;
const RELIEF_WEIGHT_STEEP = 1.5;

export interface ReliefHachureParams {
  spacing: number;
  weight: number;
}

// ── Hypsometric tinting (2026-07-29) ─────────────────────────────────────
// The relief above is the HAND-AUTHORED register: one polygon, one flat
// fill, hachures on top, density read out of how the polygons nest. It is
// what you draw when you have no elevations. These two Troy sheets are cut
// from a real 30 m DEM, so they carry `elevation` on every relief layer and
// take the register a physical map has used since Sydow and Imhof instead:
// many graduated bands, coloured up a ramp, with a hairline contour between
// them. Depth comes from the ramp; the hairlines dissolve the polygon edge
// that a flat fill shows as a hard outline. Hachures survive only for the
// plates that genuinely have no elevation data (the schematic plain, the
// citadel), which is exactly the historical division of labour between the
// two techniques.
//
// The ramp is keyed to the SHEET's own elevations, not to an absolute
// height, because that is what a physical map does: the plain runs 0-300 m
// and the Troad 0-1750 m, and forcing one absolute scale on both would wash
// the plain into a single tint. The mapping is by rank among the distinct
// elevations present, so it is stable under any interval choice and needs no
// hard-coded table.
const RELIEF_RAMP_STEPS = 12;
/** Hairline between bands: structure, not an outline. */
const RELIEF_CONTOUR_WIDTH = 0.45;
const RELIEF_CONTOUR_OPACITY = 0.42;

/**
 * The feature id of a layer's drawing inside an inset window (see
 * PlateLayer.insetOf). The first panel a layer names keeps the plain
 * `--inset` suffix it has always had; any further panel is named in the id.
 */
export function insetCopyId(layerId: string, panelId: string, index: number): string {
  return index === 0 ? `${layerId}--inset` : `${layerId}--inset-${panelId}`;
}

/** Every distinct relief elevation on the map face, ascending (a panel-only band, `insetOnly`, is tinted against these but never adds one). Empty on a plate whose relief is hand-authored. */
export function hypsometricLevels(plate: Plate): number[] {
  const seen = new Set<number>();
  for (const l of plate.layers) {
    if (l.kind === 'relief' && l.elevation !== undefined && !l.insetOnly) seen.add(l.elevation);
  }
  return [...seen].sort((a, b) => a - b);
}

/**
 * Which ramp step (1..RELIEF_RAMP_STEPS) an elevation earns on a sheet whose
 * relief levels are `levels`. The lowest level takes step 1, which is tuned
 * to sit a hair off the sheet's own ground colour, and the highest takes the
 * summit tint, so every sheet uses the whole ramp. An elevation not in the
 * list (nothing produces one today) is placed by how many levels it clears,
 * rather than dropped.
 */
export function hypsometricStep(levels: number[], elevation: number): number {
  if (levels.length === 0) return RELIEF_RAMP_STEPS;
  if (levels.length === 1) return RELIEF_RAMP_STEPS;
  const exact = levels.indexOf(elevation);
  const rank = exact >= 0 ? exact : Math.max(0, levels.filter((l) => l <= elevation).length - 1);
  return 1 + Math.round(((RELIEF_RAMP_STEPS - 1) * rank) / (levels.length - 1));
}

function reliefRampToken(step: number): string {
  const clamped = Math.min(RELIEF_RAMP_STEPS, Math.max(1, Math.round(step)));
  return `var(--plate-relief-${clamped})`;
}

// Computes {spacing, weight} for ONE relief layer's hachure from the
// nesting/area of every relief layer on the SAME plate (siblings only —
// region/band layers aren't contour bands and don't participate). Exported
// so the steepness signal itself is unit-testable independent of the SVG it
// eventually feeds into (same posture as hachure/wallGlyph below).
export function reliefHachureParams(plate: Plate, layer: PlateLayer, viewport: Viewport): ReliefHachureParams {
  const gentle = { spacing: RELIEF_SPACING_GENTLE, weight: RELIEF_WEIGHT_GENTLE };
  const siblings = plate.layers.filter(
    (l): l is PlateLayer & { polygon: PlatePoint[] } => l.kind === 'relief' && !!l.polygon && l.polygon.length >= 3,
  );
  if (siblings.length <= 1) return gentle;

  const projected = siblings.map((l) => ({ id: l.id, px: projectPoints(plate, l.polygon, viewport) }));
  const areaById = new Map(projected.map((p) => [p.id, polygonArea(p.px)]));
  const maxArea = Math.max(...areaById.values(), 1e-6);

  const depthById = new Map(
    projected.map((p) => {
      const centroid = polygonCentroid(p.px);
      let depth = 0;
      for (const other of projected) {
        if (other.id === p.id) continue;
        if (pointInPolygon(centroid, other.px)) depth++;
      }
      return [p.id, depth] as const;
    }),
  );
  const maxDepth = Math.max(1, ...depthById.values());

  const area = areaById.get(layer.id);
  const depth = depthById.get(layer.id);
  if (area === undefined || depth === undefined) return gentle; // this layer's own polygon didn't survive projection

  const normArea = 1 - area / maxArea; // 0 = the plate's biggest relief body, ->1 a small one
  const normDepth = depth / maxDepth; // 0 = unnested (a lone band), 1 = the most deeply nested band on the plate
  const steepness = clamp01(0.5 * normArea + 0.5 * normDepth);

  return {
    spacing: lerp(RELIEF_SPACING_GENTLE, RELIEF_SPACING_STEEP, steepness),
    weight: lerp(RELIEF_WEIGHT_GENTLE, RELIEF_WEIGHT_STEEP, steepness),
  };
}

function renderLayer(
  plate: Plate,
  layer: PlateLayer,
  viewport: Viewport,
  softId: (kind: SoftKind) => string,
  waters: WaterBody[],
): RenderedLayer | undefined {
  const allPixelPoints: [number, number][] = [];
  const framedInset = layer.style === 'inset' && layer.frame !== undefined;
  const collect = (pts: PlatePoint[] | undefined) => {
    if (!pts) return [];
    const px = framedInset
      ? pts.map(([u, v]): [number, number] => [
          layer.frame![0] + u * layer.frame![2],
          layer.frame![1] + v * layer.frame![3],
        ])
      : projectPoints(plate, pts, viewport);
    allPixelPoints.push(...px);
    return px;
  };

  // Every measured line on a geographic sheet is drawn as a curve; a
  // schematic plate's authored zones stay the polygons they were drawn as.
  // See smoothPathD for why this is the honest drawing and not a cosmetic.
  const geographic = plate.kind === 'geographic';
  const lineD = (px: [number, number][], close: boolean) =>
    geographic ? smoothPathD(px, close, plate.size) : pathD(px, close);

  let markup = '';
  let submerged: { layerId: string; markup: string }[] | undefined;
  const seed = deriveSeed(plate.seed ?? 0, layer.id);

  switch (layer.kind) {
    case 'coast': {
      const rings = layer.rings;
      if (!rings?.length) return undefined;
      const ringsPx = rings.map((ring) => {
        const px = projectPoints(plate, ring, viewport);
        allPixelPoints.push(...px);
        return px;
      });
      // A coast layer whose rings are CLOSED landmasses (the Troad sheet's
      // mainland and its islands) may declare the terrain they enclose, and
      // the body is filled under the shoreline — the same evenodd
      // land-over-sea construction shared/lib/scenemap.ts already uses for
      // the Mediterranean coastline. This is what turns a `ground: "sea"`
      // plate from outlines on parchment into a coastal map, and it costs the
      // plate file two words. Omit `fill` and nothing changes: the layer is
      // pure linework, exactly as before.
      const body = layer.fill
        ? `<path data-feature-id="${escapeXml(layer.id)}-body" class="plate-layer plate-layer-coast-body" ` +
          `d="${ringsPx.map((px) => lineD(px, true)).join(' ')}" fill="${REGION_FILL_TOKENS[layer.fill]}" ` +
          `fill-opacity="${REGION_FILL_OPACITY[layer.fill]}" fill-rule="evenodd" stroke="none"/>`
        : '';
      if (layer.style === 'approximate') {
        // A RECONSTRUCTED shoreline. Drawn as a soft graded band — a wide,
        // blurred stroke with a hairline down its middle — rather than as the
        // scatter of dots this register used to be. Two reasons, one of each
        // kind. Perceptual: every treatment built out of discrete marks has a
        // magnification at which it stops being tone and becomes countable
        // marks, and this SVG renders at 100% of a browser column, so it
        // reaches 3x routinely; a blurred stroke is the same drawing at every
        // scale. Cartographic: a fuzzy edge IS the claim. This line's own note
        // puts it within about a kilometre, and a band that fades out says so
        // without a legend, where dots only said "special".
        //
        // The hairline down the middle stays fully opaque and is what carries
        // WCAG 1.4.11 (3:1 for graphical objects): the soft band is a wash and
        // may not be relied on for contrast. It also keeps the reconstructed
        // shore plainly distinct from the surveyed modern one, which is a
        // solid line at twice the weight and no glow at all.
        const d = ringsPx.map((px) => lineD(px, false)).join(' ');
        markup =
          body +
          `<path data-feature-id="${escapeXml(layer.id)}-band" class="plate-layer plate-layer-coast-band" ` +
          `d="${d}" fill="none" stroke="var(--scene-map-coast)" stroke-width="${APPROX_BAND_WIDTH}" ` +
          `stroke-opacity="${APPROX_BAND_OPACITY}" stroke-linecap="round" stroke-linejoin="round" filter="url(#${softId('coast')})"/>` +
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-coast" ` +
          `d="${d}" fill="none" stroke="var(--scene-map-coast)" stroke-width="${APPROX_CORE_WIDTH}" ` +
          `stroke-linecap="round" stroke-linejoin="round"/>`;
      } else if (layer.style === 'barrier') {
        // A SANDY BAR — a body of ground with water on both sides, not a
        // shoreline. Authored as a `coast` layer because its geometry is a
        // contour line (the 5 m level running east across the bay mouth), and
        // drawn as a line it read as a watercourse in the water: a dark
        // hairline with a glow, running out across the lagoon (2026-07-29,
        // John: "a river where it shouldn't be").
        //
        // So it draws as ground: a wide band filled in the sheet's own LOWEST
        // hypsometric step, which is what the bar is — the lowest land on the
        // plate. Using the ramp's first step rather than a new sand token is
        // the honest choice and the cheap one: it says "this is the lowest
        // ground here" in the same tint the contoured relief already uses for
        // that, and it inherits the ramp's contrast guards (the palest step is
        // already asserted 1.5:1 clear of sea and lagoon in every theme —
        // shared/__tests__/plate-map-contrast.test.ts).
        //
        // No hairline down its middle: that mark IS what made it read as a
        // river. The band's WIDTH is not surveyed — only its axis is — so the
        // edges are blurred rather than drawn, the same argument the marsh's
        // margin is made with. Three registers, three drawings: the modern
        // coast is a solid stroke, the reconstructed shore a soft grey band
        // with an opaque hairline, the barrier a soft pale body.
        markup =
          body +
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-barrier" ` +
          `d="${ringsPx.map((px) => lineD(px, false)).join(' ')}" fill="none" ` +
          `stroke="${reliefRampToken(1)}" stroke-width="${BARRIER_BAND_WIDTH}" ` +
          `stroke-linecap="round" stroke-linejoin="round" filter="url(#${softId('barrier')})"/>`;
      } else if (layer.style === 'waterline') {
        const coastD = ringsPx.map((px) => lineD(px, false)).join(' ');
        const strokes = waterlines(ringsPx, { seed });
        const strokeMarkup = strokes
          .map(
            (ln, i) =>
              `<path data-feature-id="${escapeXml(layer.id)}-waterline-${i}" class="plate-layer plate-layer-waterline" d="${ln.d}" fill="none" stroke="var(--plate-river)" stroke-width="${ln.width}" stroke-opacity="${ln.opacity}"/>`,
          )
          .join('');
        markup =
          body +
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-coast" d="${coastD}" fill="none" stroke="var(--scene-map-coast)" stroke-width="${layer.width ?? STROKE_WEIGHT.coast}"/>` +
          strokeMarkup;
      } else {
        const d = ringsPx.map((px) => lineD(px, false)).join(' ');
        markup = body + `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-coast" d="${d}" fill="none" stroke="var(--scene-map-coast)" stroke-width="${layer.width ?? STROKE_WEIGHT.coast}" stroke-linejoin="round"/>`;
      }
      break;
    }
    case 'river': {
      const px = collect(layer.path);
      if (px.length < 2) return undefined;
      // Rivers are OSM polylines sampled every hundred metres or so. Drawn as
      // segments they read as a chain of straight cuts at zoom; a watercourse
      // does not turn corners.
      const reach = (run: [number, number][]) =>
        `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-river" d="${lineD(run, false)}" fill="none" stroke="var(--plate-river)" stroke-width="${layer.width ?? STROKE_WEIGHT.river}" stroke-linecap="butt" stroke-linejoin="round"/>`;
      if (waters.length === 0) {
        markup = reach(px);
        break;
      }
      // Every reach that is not under water, drawn here; each drowned reach
      // handed to the water that drowns it, to be drawn beneath its fill.
      // See the WaterBody block above for why this is paint order and not a
      // cut of the data.
      const shorelines = waters.flatMap((w) => w.edges);
      markup = runsWhere(px, (p) => !waters.some((w) => w.contains(p)), shorelines).map(reach).join('');
      submerged = waters
        .filter((w): w is WaterBody & { layerId: string } => w.layerId !== null)
        .map((w) => ({ layerId: w.layerId, markup: runsWhere(px, (p) => w.contains(p), w.edges).map(reach).join('') }))
        .filter((s) => s.markup !== '');
      break;
    }
    case 'relief': {
      if (layer.elevation !== undefined) {
        // Hypsometric register. A band carries either one `polygon` (a named
        // landform — Ida, the Sigeion ridge) or `rings`, several disjoint
        // bodies at the same contour level sharing one layer so the plate
        // file does not need sixty layers with sixty notes to say one thing.
        const parts: [number, number][][] = [];
        const poly = collect(layer.polygon);
        if (poly.length >= 3) parts.push(poly);
        for (const ring of layer.rings ?? []) {
          const ringPx = projectPoints(plate, ring, viewport);
          if (ringPx.length < 3) continue;
          allPixelPoints.push(...ringPx);
          parts.push(ringPx);
        }
        if (parts.length === 0) return undefined;
        const step = hypsometricStep(hypsometricLevels(plate), layer.elevation);
        markup =
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-relief-band" ` +
          `d="${parts.map((p) => lineD(p, true)).join(' ')}" fill="${reliefRampToken(step)}" ` +
          `stroke="var(--plate-contour)" stroke-width="${RELIEF_CONTOUR_WIDTH}" ` +
          `stroke-opacity="${RELIEF_CONTOUR_OPACITY}" stroke-linejoin="round"/>`;
        break;
      }
      const px = collect(layer.polygon);
      if (px.length < 3) return undefined;
      // ── The pictorial hill profile (`style: "profile"`, 2026-08-13) ──────
      // Pope's own register, and the one docs/TROAD-CARTOGRAPHY.md settles the
      // question with: "Pictorial hill profiles ('molehills') are honest by
      // being obviously pictorial — and they are what Pope's plate uses, which
      // settles the register question."
      //
      // It exists because a SCHEMATIC sheet has no third option. The two Troy
      // geographic sheets answered the same problem with hypsometric bands cut
      // from a DEM; this sheet has no elevations and inventing one would be a
      // fabricated measurement. Hachure is the only other treatment the module
      // offers, and the same dossier retires it outright: "every treatment
      // built out of discrete marks has a magnification at which it stops being
      // tone," and a hachured ridge at 3x is a comb. A closed opaque body with
      // an ink outline is the same drawing at every magnification, asserts no
      // slope, no light source and no elevation, and reads at a glance as a
      // pictorial silhouette rather than as measured relief — which is exactly
      // the claim a schematic sheet is entitled to make.
      if (layer.style === 'profile') {
        markup =
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-relief-profile" ` +
          `d="${pathD(px, true)}" fill="var(--plate-upland)" stroke="var(--flaxman-ink)" ` +
          `stroke-width="${PROFILE_OUTLINE_WIDTH}" stroke-opacity="0.7" stroke-linejoin="round"/>`;
        break;
      }
      const { spacing, weight } = reliefHachureParams(plate, layer, viewport);
      const d = hachure(px, { seed, spacing, weight });
      // The hachure strokes used to be the ONLY thing drawn for a relief
      // layer, so they read as a free-floating comb with no ridge under
      // them (2026-07-28). The body goes down first, opaque — never a
      // fill-opacity on an already-composited ink token, which is the
      // double-alpha defect --flaxman-hachure exists to prevent.
      markup =
        `<path data-feature-id="${escapeXml(layer.id)}-body" class="plate-layer plate-layer-relief-body" d="${pathD(px, true)}" fill="var(--plate-upland)" stroke="var(--scene-map-coast)" stroke-width="0.5" stroke-opacity="0.45"/>` +
        `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-relief" d="${d}" fill="var(--flaxman-hachure)" stroke="none"/>`;
      break;
    }
    case 'shipRow': {
      const px = collect(layer.baseline);
      if (px.length < 2) return undefined;
      const rows = layer.rows ?? 1;
      const count = layer.count ?? 1;
      const light = layer.style === 'light';
      const d = shipRow([px[0], px[1]], rows, count, { seed, style: light ? 'light' : undefined });
      // The BLOCK of ink the ranks actually cover, pushed in as geometry
      // (2026-08-13). Before this a ship row's bbox was the bbox of its two
      // BASELINE points — a hairline — so both the feature box and the label
      // anchor knew nothing about the three ranks of hulls hanging off it, and
      // names were laid straight across them: "Assembly and law-place" and
      // "Hut of Agamemnon" each printed through the ships they were naming
      // beside. The corners come from shipRowExtent, which is computed in the
      // same frame shipRow() draws in, so this is the drawing's own box and not
      // an estimate of it. shipRowExtent is unaffected by `style` — see its
      // own comment — so this stays the drawing's reserved box for either.
      for (const corner of shipRowExtent([px[0], px[1]], rows, count)) allPixelPoints.push(corner);
      // `style: "light"` draws a thin ink OUTLINE, no fill (shipcomp option
      // 1, 2026-09-02: "too big and too ugly and obtrusive"). The default
      // stays the solid silhouette every other sheet/inset still draws.
      markup = light
        ? `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-shiprow-light" d="${d}" fill="none" stroke="var(--flaxman-ink)" stroke-width="${SHIP_LIGHT_STROKE_WIDTH}" stroke-linejoin="round"/>`
        : `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-shiprow" d="${d}" fill="var(--flaxman-ink)" stroke="none"/>`;
      break;
    }
    case 'wall': {
      const px = collect(layer.trace);
      if (px.length < 2) return undefined;
      // The poem's register (2026-09-03, citadel wall-fix): a `style: "poem"`
      // wall never invents a fortification of its own — every one so far
      // names a stretch of a wall that IS surveyed or restored elsewhere on
      // the sheet (e.g. citadel-weak-wall, Il. 6.433-39, over the surveyed
      // south curtain). Drawing it with the plain wall's tick glyph
      // (wallGlyph) treats it as a second fortification and the ticks flip
      // side at every jog in the trace, which reads as a scribble laid over
      // the real masonry. A highlight — one stroke, no ticks, the poem's
      // conjectural ink, slightly heavier than the masonry edge beside it —
      // says the true thing: this claim is about WHICH stretch, not a wall
      // of its own.
      if (layer.style === 'poem') {
        markup =
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-wall-poem" ` +
          `d="${pathD(px, false)}" fill="none" stroke="var(--text-mid)" ` +
          `stroke-width="${POEM_WALL_HIGHLIGHT_WIDTH}" stroke-linecap="round" stroke-linejoin="round"/>`;
        break;
      }
      if (layer.style === 'cut') {
        const widthPx = Math.max(0.8, (layer.widthM ?? CUT_DEFAULT_WIDTH_M) * pxPerMetre(plate, viewport, layer.trace![0]));
        const { band, faces, banks } = cutGlyph(px, widthPx);
        const id = escapeXml(layer.id);
        markup =
          `<path data-feature-id="${id}" class="plate-layer plate-layer-wall-cut" d="${band}" ` +
          `fill="var(--plate-rock)" stroke="none"/>` +
          `<path data-feature-id="${id}-banks" class="plate-layer plate-layer-wall-cut-banks" d="${banks}" ` +
          `fill="none" stroke="var(--flaxman-ink)" stroke-width="0.35" stroke-opacity="0.55" stroke-linecap="round"/>` +
          `<path data-feature-id="${id}-lips" class="plate-layer plate-layer-wall-cut-lips" d="${faces}" ` +
          `fill="none" stroke="var(--flaxman-ink)" stroke-width="0.55" stroke-opacity="0.85" stroke-linejoin="round"/>`;
        break;
      }
      if (layer.style === 'restored' && layer.width === undefined) {
        // The restoration register at its lightest: a fine dotted line, which is
        // what a restored feature gets when it HAS no width to be drawn at —
        // Dörpfeld's own terrace fronts and completed house plans are dotted on
        // Fig. 470 for exactly that reason. Drawn as a band they read as three
        // more walls and the sheet becomes a target (2026-07-30, LOOK gate).
        markup =
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-wall-restored-line" ` +
          `d="${pathD(px, false)}" fill="none" stroke="var(--flaxman-ink)" ` +
          `stroke-width="${RESTORED_LINE_WIDTH}" stroke-dasharray="${RESTORED_LINE_DASH}" ` +
          `stroke-opacity="0.75" stroke-linecap="round" stroke-linejoin="round"/>`;
        break;
      }
      if (layer.style === 'restored' && layer.width !== undefined) {
        const { faces, hatch } = wallBandGlyph(px, layer.width);
        markup =
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-wall-restored" ` +
          `d="${faces}" fill="none" stroke="var(--flaxman-ink)" stroke-width="${STROKE_WEIGHT.restoredFace}" ` +
          `stroke-linejoin="round" stroke-linecap="round"/>` +
          (hatch
            ? `<path data-feature-id="${escapeXml(layer.id)}-hatch" class="plate-layer plate-layer-wall-restored-hatch" ` +
              `d="${hatch}" fill="none" stroke="var(--flaxman-ink)" stroke-width="${STROKE_WEIGHT.restoredHatch}" ` +
              `stroke-opacity="0.6" stroke-linecap="round"/>`
            : '');
        break;
      }
      const { line, ticks } = wallGlyph(px);
      markup =
        `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-wall" d="${line}" fill="none" stroke="var(--flaxman-ink)" stroke-width="${STROKE_WEIGHT.wall}"/>` +
        (ticks
          ? `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-wall-ticks" d="${ticks}" fill="none" stroke="var(--flaxman-ink)" stroke-width="${STROKE_WEIGHT.tick}"/>`
          : '');
      break;
    }
    case 'route': {
      const px = collect(layer.path);
      if (px.length < 2) return undefined;
      // A street the poem walks and nobody has dug: same register as a poem
      // building above, so the way and the houses it runs between read as one
      // claim rather than as a road drawn to a house.
      if (layer.style === 'poem') {
        markup =
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-poem" ` +
          `d="${pathD(px, false)}" fill="none" stroke="var(--text-mid)" ` +
          `stroke-width="${POEM_STROKE_WIDTH}" stroke-dasharray="${POEM_DASHARRAY}" stroke-linecap="round"/>`;
        break;
      }
      markup = `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-route" d="${pathD(px, false)}" fill="none" stroke="var(--accent-light)" stroke-width="${STROKE_WEIGHT.route}" stroke-dasharray="1 4" stroke-linecap="round"/>`;
      break;
    }
    case 'region':
    case 'band': {
      const px = collect(layer.polygon);
      if (px.length < 3) return undefined;
      // ── The POEM's register ────────────────────────────────────────────
      // A third claim on this sheet, and the one that needs the plainest
      // marking: not surveyed masonry, not Dörpfeld's restoration of it, but a
      // building the Iliad says stood here, drawn where the poem's own
      // description puts it. Fine, openly dashed, no fill, in the mid-ink the
      // rest of this project already spends on a conjectural position — so it
      // cannot be read as either of the two evidential registers, and its name
      // is lettered in italic like every other conjectural thing on a plate.
      // `rings` is drawn with the polygon, which is how a court inside a range
      // of chambers gets onto the sheet as one building and one name.
      // A named inset panel, or the sheet's title block, which is the same
      // primitive: an opaque framed panel that letters its own head. See
      // insetMarkup.
      if (layer.style === 'inset') {
        if (layer.path) collect(layer.path);
        if (layer.frame) {
          const [fx, fy, fw, fh] = layer.frame;
          allPixelPoints.push([fx, fy], [fx + fw, fy], [fx + fw, fy + fh], [fx, fy + fh]);
        }
        // Wrapped in its own group carrying `data-layer-id`/`data-layer-style`
        // (2026-09-02, Reader.svelte postcard fix): insetMarkup's own parts —
        // the panel rect, its double frame, the title/rule lines — are sheet
        // FURNITURE (a title cartouche, a named side panel), not map content,
        // but only the panel rect carries `data-feature-id` and the frame/rule
        // elements carry no id at all, so a consumer could not previously
        // select "every element this inset drew" the way it can for an
        // ordinary layer (see withLayerId's own comment below). The postcard
        // camera (Reader.svelte's applyPlateCamera) hides every
        // `[data-layer-style="inset"]` group outright — it pans and crops
        // with the map like any other camera-group content, which a postcard
        // showing one subject and a locator must never do.
        markup = `<g data-layer-id="${escapeXml(layer.id)}" data-layer-style="inset">${insetMarkup(layer.id, px, layer.label, layer.frame)}</g>`;
        break;
      }
      if (layer.style === 'plan') {
        const ppm = pxPerMetre(plate, viewport, layer.polygon![0]);
        const wallPx = (layer.wallM ?? PLAN_WALL_M) * ppm;
        // Each ring keeps its index into `rings` (-1 for the polygon), which is
        // what `open` names, through the filter that drops degenerate rings.
        const indexed = [
          { p: px, ring: -1 },
          ...(layer.rings ?? []).map((r, ring) => ({ p: collect(r), ring })),
        ].filter(({ p }) => p.length >= 3);
        const walls = indexed.map(({ p }) => p);
        const thin = (layer.lines ?? []).map((r) => collect(r)).filter((p) => p.length >= 2);
        const solids = (layer.solids ?? []).map((r) => collect(r)).filter((p) => p.length >= 3);
        const dots = (layer.columns ?? [])
          .map((r) => collect(r))
          .flatMap((run) => columnDots(run, (layer.columnM ?? PLAN_COLUMN_M) * ppm));
        const ink = 'var(--text-mid)';
        const id = escapeXml(layer.id);
        if (wallPx < PLAN_MIN_WALL_PX) {
          // Too small to be a plan at this scale (the map face): the outline
          // holds the feature's place and draws nothing.
          markup = `<path data-feature-id="${id}" class="plate-layer plate-layer-plan" d="${pathD(px, true)}" fill="none" stroke="none"/>`;
          break;
        }
        // Roofed space (`fill: "built"`): the polygon and every ring not listed
        // in `open`, wound one way; the open courts wound the other, so the
        // nonzero fill leaves a court open inside the house round it.
        let floor = '';
        if (layer.fill === 'built') {
          const open = new Set(layer.open ?? []);
          // parsePlate guarantees a court lies inside the polygon, so winding it
          // against the house leaves exactly the court open.
          const wound = indexed.map(({ p, ring }) => {
            const cw = polygonSignedArea(p) > 0;
            const wantCw = !open.has(ring);
            return cw === wantCw ? p : [...p].reverse();
          });
          floor =
            `<path data-feature-id="${id}-floor" class="plate-layer plate-layer-plan-floor" ` +
            `d="${wound.map((p) => pathD(p, true)).join(' ')}" fill="var(--plate-built)" stroke="none"/>`;
        }
        markup =
          floor +
          `<path data-feature-id="${id}" class="plate-layer plate-layer-plan" ` +
          `d="${walls.map((p) => pathD(p, true)).join(' ')}" fill="none" stroke="${ink}" ` +
          `stroke-width="${round1(wallPx)}" stroke-linejoin="miter"/>` +
          (thin.length
            ? `<path data-feature-id="${id}-lines" class="plate-layer plate-layer-plan-lines" ` +
              `d="${thin.map((p) => pathD(p, false)).join(' ')}" fill="none" stroke="${ink}" ` +
              `stroke-width="${round1(wallPx * 0.5)}" stroke-linecap="butt"/>`
            : '') +
          (solids.length
            ? `<path data-feature-id="${id}-solids" class="plate-layer plate-layer-plan-solids" ` +
              `d="${solids.map((p) => pathD(p, true)).join(' ')}" fill="${ink}" stroke="none"/>`
            : '') +
          (dots.length
            ? `<path data-feature-id="${id}-columns" class="plate-layer plate-layer-plan-columns" ` +
              `d="${dots.map(([x, y]) => circlePath(x, y, Math.max(0.6, PLAN_COLUMN_R_M * ppm))).join(' ')}" fill="${ink}" stroke="none"/>`
            : '') ;
        break;
      }
      if (layer.style === 'scrub') {
        const ppm = pxPerMetre(plate, viewport, layer.polygon![0]);
        const spacing = (layer.spacingM ?? SCRUB_SPACING_M) * ppm;
        const rings = [px, ...(layer.rings ?? []).map((r) => collect(r))].filter((p) => p.length >= 3);
        const id = escapeXml(layer.id);
        // Below a few pixels apart the marks are a grey wash, not scrub:
        // the outline holds the place and nothing is drawn (the map face).
        const d = spacing >= SCRUB_MIN_SPACING_PX ? scrubMarks(rings, spacing, Math.max(0.55, spacing * 0.13), seed) : '';
        // A faint wash of the scrub's own colour under the marks, so the slope
        // reads as covered ground before the marks are made out one by one.
        const wash = rings.map((p) => lineD(p, true)).join(' ');
        markup = d
          ? `<path data-feature-id="${id}-wash" class="plate-layer plate-layer-scrub-wash" d="${wash}" ` +
            `fill="var(--plate-scrub)" fill-opacity="0.07" fill-rule="evenodd" stroke="none"/>` +
            `<path data-feature-id="${id}" class="plate-layer plate-layer-scrub" d="${d}" ` +
            `fill="none" stroke="var(--plate-scrub)" stroke-width="0.45" stroke-opacity="0.9"/>`
          : `<path data-feature-id="${id}" class="plate-layer plate-layer-scrub" d="${pathD(px, true)}" fill="none" stroke="none"/>`;
        break;
      }
      if (layer.style === 'tree') {
        const id = escapeXml(layer.id);
        markup =
          `<path data-feature-id="${id}" class="plate-layer plate-layer-tree" d="${crownPath(px)}" ` +
          `fill="var(--plate-scrub)" fill-opacity="0.45" stroke="var(--plate-scrub)" stroke-width="0.8" ` +
          `stroke-linejoin="round"/>`;
        break;
      }
      if (layer.style === 'poem') {
        const parts = [px, ...(layer.rings ?? []).map((r) => collect(r))].filter((p) => p.length >= 3);
        markup =
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-poem" ` +
          `d="${parts.map((p) => pathD(p, true)).join(' ')}" fill="none" stroke="var(--text-mid)" ` +
          `stroke-width="${POEM_STROKE_WIDTH}" stroke-dasharray="${POEM_DASHARRAY}" ` +
          `stroke-linejoin="round" stroke-linecap="round"/>`;
        break;
      }
      // A region/band layer names the TERRAIN it is (plain, marsh, lagoon,
      // sea, land) through the closed REGION_FILL_TOKENS whitelist — never a
      // pass-through of the JSON value, so a plate file can never inject CSS.
      // `tint` is now an explicit opt-in for the one thing that colour was
      // ever for, a decorative apparatus zone; it is no longer the default,
      // because defaulting a landform to the site's wine accent is what made
      // the geographic plate read as shapes rather than geography.
      const fill = layer.fill ?? DEFAULT_REGION_FILL;
      const d = lineD(px, true);
      // `none` is a region that carries a NAME and nothing else — the lettering
      // zone for a tract of country whose extent nobody surveyed. It exists
      // because the alternative on this sheet was worse: an eleven-vertex
      // hand-drawn wash with a ruler-straight edge, presented as a landform,
      // sitting on top of a hypsometric ramp cut from a DEM. The ramp already
      // draws the ground; the region only ever had to say where the name goes.
      if (fill === 'none') {
        markup =
          `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-${layer.kind}" ` +
          `d="${d}" fill="none" stroke="none"/>`;
        break;
      }
      // A wetland has no boundary. It is a gradient from open water through
      // reed and seasonal flood to dry ground, and it moves with the season
      // and the year, so a crisp vector edge round it asserts a precision that
      // exists nowhere in the evidence. The marsh register therefore draws
      // with NO outline and a blurred fill, so the wet ground dissolves into
      // the plain over a few hundred metres of sheet — which is what the note
      // on the layer says in words (2026-07-29, John: "that green area is too
      // sharp at the edges"). Smoothing alone would only have bought a curvy
      // hard edge.
      const soft = fill === 'marsh';
      const fillToken = REGION_FILL_TOKENS[fill];
      // Masonry is the one fill whose EDGE is a surveyed thing in its own
      // right — the face of a wall, drawn on the excavation plan to the
      // centimetre — so it gets the sheet's ink at a weight a reader can see
      // the offsets in, where a terrain patch only wants enough of a line to
      // hold its shape. Without it the wall bands read as a wash (2026-07-30).
      // A scene zone's edge is the sheet's own ink, not the fill colour: it
      // needs to read as a boundary drawn over the ground, the same register
      // a conjectural pin's dashed ring already uses, never as a second
      // terrain outline (2026-09-02, stage 4b LOOK-gate fix).
      const strokeToken = fill === 'zone'
        ? 'var(--text-mid)'
        : WATER_FILLS.has(fill)
          ? 'var(--scene-map-coast)'
          : fill === 'masonry' || fill === 'masonry-ground'
            ? 'var(--flaxman-ink)'
            : fillToken;
      const strokeWidth =
        fill === 'masonry' ? MASONRY_EDGE_WIDTH : fill === 'masonry-ground' ? 0.7 : fill === 'zone' ? 0.6 : 0.8;
      const strokeOpacity =
        fill === 'masonry'
          ? 0.85
          : fill === 'masonry-ground'
            ? 0.45
            : fill === 'zone'
              ? 0.5
              : fill === 'tint'
                ? 1
                : WATER_FILLS.has(fill)
                  ? 0.7
                  : 0.5;
      const strokeDasharray = fill === 'zone' ? ' stroke-dasharray="3 2"' : '';
      markup = soft
        ? `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-${layer.kind}" d="${d}" ` +
          `fill="${fillToken}" fill-opacity="${REGION_FILL_OPACITY[fill]}" stroke="none" filter="url(#${softId('marsh')})"/>`
        : `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-${layer.kind}" d="${d}" ` +
          `fill="${fillToken}" fill-opacity="${REGION_FILL_OPACITY[fill]}" stroke="${strokeToken}" stroke-width="${strokeWidth}" stroke-opacity="${strokeOpacity}"${strokeDasharray} stroke-linejoin="round"/>`;
      break;
    }
    case 'tumulus': {
      const px = collect(layer.path);
      if (px.length === 0) return undefined;
      const d = px.map((p) => tumulus(p)).join(' ');
      markup = `<path data-feature-id="${escapeXml(layer.id)}" class="plate-layer plate-layer-tumulus" d="${d}" fill="none" stroke="var(--flaxman-ink)" stroke-width="${layer.width ?? STROKE_WEIGHT.tumulus}"/>`;
      break;
    }
    default:
      return undefined;
  }

  // Every case above stamps `data-feature-id` on its own auxiliary elements
  // too (`<id>-body`, `<id>-band`, `<id>-waterline-N`, ...) — a coast's
  // reconstructed-shore halo and a relief's filled body are drawn as
  // distinct features so tests and CSS can target them individually. But a
  // consumer asking "does this element belong to LAYER X" (PlatePanel's
  // layer-visibility toggle) cannot recover that from the feature id alone:
  // several plates' layer ids collide by prefix (`relief-ida` is a prefix of
  // `relief-ida-north-spurs`; `lower-city` is a prefix of `lower-city-ditch`),
  // so a startsWith/prefix match would hide unrelated sibling layers. Rather
  // than have PlatePanel infer the relationship from string shape (and drift
  // from this module's suffix vocabulary the next time a new aux suffix is
  // added), stamp the relationship explicitly: every element this layer
  // emits — auxiliaries included — also gets `data-layer-id`, always the
  // bare, unsuffixed layer id. `data-feature-id` itself is untouched, both in
  // value AND in position — appended at the very END of the tag rather than
  // beside it, so it can't shift the `data-feature-id="…" class="…"`
  // adjacency several existing tests (and pathsFor's own regex) already rely
  // on. Every element carrying `data-feature-id` in this module is a
  // self-closing `<path … />`, so "find the tag, splice before its `/>`" is
  // exact, not a heuristic. Single injection point: `markup`/`submerged`
  // above only ever contain THIS layer's own already-built markup, so the
  // regex can't cross-contaminate another layer's ids.
  const layerIdAttr = ` data-layer-id="${escapeXml(layer.id)}"`;
  const withLayerId = (s: string) =>
    s.replace(/<path\b[^>]*\/>/g, (tag) =>
      tag.includes('data-feature-id="') ? `${tag.slice(0, -2)}${layerIdAttr}/>` : tag,
    );
  markup = withLayerId(markup);
  if (submerged) {
    submerged = submerged.map((s) => ({ ...s, markup: withLayerId(s.markup) }));
  }

  if (allPixelPoints.length === 0) return undefined;
  const bbox = bboxOf(allPixelPoints);
  const isArea = AREA_LAYER_KINDS.has(layer.kind);
  let labelAnchor: Box;
  if (isArea) {
    labelAnchor = bbox;
  } else {
    const mid = allPixelPoints[Math.floor(allPixelPoints.length / 2)];
    labelAnchor = [mid[0] - 1, mid[1] - 1, mid[0] + 1, mid[1] + 1];
  }
  return {
    markup,
    feature: { id: layer.id, type: 'layer', kind: layer.kind, bbox },
    labelAnchor,
    labelCentred: isArea,
    // A poem building is lettered as a NAMED PLACE, not as a tract of country:
    // the `region` role is 15.5px letterspaced caps, the register PERGAMOS is
    // set in, and "House of Priam" set that way would be both grander than the
    // claim and wider than the summit.
    labelRole: layer.style === 'poem' || layer.style === 'plan' ? 'settlement' : layerLabelRole(layer.kind, plate.kind),
    labelPath: isArea ? undefined : linearRun(plate, layer, viewport),
    labelArea: isArea && allPixelPoints.length >= 3 ? allPixelPoints : undefined,
    submerged,
  };
}

// ── Full render ──────────────────────────────────────────────────────────

// A bbox-less schematic plate has no geography to fit a geographic viewport
// around (gap 1's second half): projectPoint's schematic branch reads
// plate.size directly and never touches project()/the viewport's
// geographic fields (centerLat/centerLon/latSpan/lonSpan/scale), so this
// synthetic viewport exists only to give computeCamera and PlateResult's
// returned `viewport` a width/height to reason about — a unit-space plate
// maps its u,v in 0..1 across exactly that canvas. Its geographic fields
// are meaningless placeholders, never read on a bbox-less plate.
function unitViewport(size: [number, number]): Viewport {
  const [width, height] = size;
  return { width, height, centerLat: 0, centerLon: 0, latSpan: 1, lonSpan: 1, scale: 1 };
}

// Assembles a plate's layers + gazetteer pins into one self-contained SVG
// string. Pure and deterministic: identical inputs always produce an
// identical `svg` string (see hachure's seeded PRNG above).
export function renderPlate(plate: Plate, places: PlatePlace[], options: PlateOptions = {}): PlateResult {
  const opts = { ...DEFAULT_PLATE_OPTIONS, ...options };
  const [width, height] = plate.size;
  const marginRight = plate.marginRight ?? 0;
  const rotationDeg = plate.rotationDeg ?? 0;
  const frameWidth = width - marginRight;
  const viewport = plate.bbox
    ? viewportFromBBox(plate.bbox, [frameWidth, height], rotationDeg)
    : unitViewport(plate.size);

  // Layer groups (Plate.layerGroups): which of them draw on this render. A
  // group not shown draws nothing and reserves nothing, so the sheet lays out
  // exactly as if it did not exist.
  const layerGroups = plate.layerGroups ?? [];
  const shownGroupIds = new Set(
    options.showLayerGroups ?? layerGroups.filter((g) => g.default !== 'off').map((g) => g.id),
  );
  const shownGroups = layerGroups.filter((g) => shownGroupIds.has(g.id));
  const hiddenGroups = layerGroups.filter((g) => !shownGroupIds.has(g.id));
  const hiddenGroupLayerIds = new Set(hiddenGroups.flatMap((g) => g.layerIds));
  const groupOfLayer = new Map(shownGroups.flatMap((g) => g.layerIds.map((id) => [id, g] as const)));
  const groupOfPlace = new Map(shownGroups.flatMap((g) => g.placeIds.map((id) => [id, g] as const)));
  const hiddenGroupPlaceIds = new Set(
    hiddenGroups.flatMap((g) => [
      ...g.placeIds,
      ...g.layerIds
        .map((id) => plate.layers.find((l) => l.id === id)?.placeId)
        .filter((id): id is string => !!id),
    ]),
  );

  const features: RenderedFeature[] = [];
  // Each drawn layer's own markup, in paint order, plus the reaches of other
  // layers that must be drawn UNDER it (see WaterBody): a river's submerged
  // reach belongs to the water's paint slot, and the water is drawn before
  // the river, so the two are assembled after the whole pass rather than
  // pushed as they are rendered.
  const drawn: { layerId: string; markup: string; rank: number; kind: LayerKind; fill?: RegionFill }[] = [];
  // A `frame`d inset whose frame sits in the margin band (frame.x >=
  // frameWidth) is furniture, not map content — same tier as the legend,
  // scale bar and north arrow. Its markup is pulled out of `drawn` (which
  // paints inside the pannable camera group) and emitted alongside them
  // instead, or a margin postcard would pan and crop with the map, defeating
  // the whole point of giving it a fixed sheet-pixel frame.
  const marginInsetMarkup: string[] = [];
  // The projected-window insets of this sheet (PlateLayer.insetBBox), and the
  // marks/numerals that belong inside one instead of on the map face
  // (ruling 10, 2026-09-03). Everything drawn into a window is furniture in
  // exactly the sense marginInsetMarkup means: sheet pixels, never panned.
  const windows = insetWindows(plate);
  // Keyed by PLACE id only: a place id and a layer id can be the same string
  // on this sheet (`wagon-road` is both), and only the place is marked here —
  // a keyed LAYER is already drawn in the window by its own `insetOf`.
  const windowByKeyedPlaceId = new Map<string, InsetWindow>();
  for (const group of plate.featureKey ?? []) {
    const win = group.inset ? windows.get(group.inset) : undefined;
    if (!win) continue;
    for (const item of group.items) {
      if (item.placeId) windowByKeyedPlaceId.set(item.placeId, win);
    }
  }
  // A place a windowed layer DRAWS (its own placeId, or one it `claims`): the
  // numeral belongs on that drawing, not on a mark of its own.
  // Keyed by panel AND place: a place may be drawn by one layer in one panel
  // and by another in a second panel.
  const insetLayerByDrawnPlaceId = new Map<string, string>();
  const panelPlaceKey = (panelId: string, placeId: string) => `${panelId}\u0000${placeId}`;
  for (const layer of plate.layers) {
    for (const panelId of layer.insetOf ?? []) {
      for (const id of [layer.placeId, ...(layer.claims ?? [])]) {
        if (id) insetLayerByDrawnPlaceId.set(panelPlaceKey(panelId, id), layer.id);
      }
    }
  }
  // Marks drawn inside a window: their own dots, and the glyph boxes of the
  // layers redrawn in there. Both are obstacles for that window's numerals,
  // and neither is one for the face's.
  //
  // Finding 7 (2026-09-03 review): kept per-window rather than one flat
  // array, so each window's copies can be wrapped in that window's own
  // clip-path (see insetClipId below) — an `insetOf` layer's geometry is the
  // SAME lat/lon points reprojected through the window's own viewport, which
  // is fitted to that window's bbox but not clamped to it, so geometry that
  // runs past the bbox draws past the panel's frame with nothing to stop it.
  const insetContentByWindow = new Map<string, string[]>();
  const insetPinMarkup: string[] = [];
  const insetGlyphBoxes = new Map<string, Box[]>();
  // Plan ink drawn inside a window (2026-09-03, ruling 9 on the Ilios panel:
  // the lower city is a built fabric, and a numeral must not sit on a house).
  // Each wall ring and partition of a `style: "plan"` layer redrawn in a window
  // becomes a hard disc obstacle for THAT window's numerals, at its drawn
  // stroke width, the same WallObstacle a fortification's ink is on the face.
  // A numeral keyed to the building itself is exempt from its own walls
  // (ownerId), as a badge is from the wall it numbers. A leader may still
  // cross it: ruling 9 forbids a leader crossing a badge, a pin or another
  // leader, never linework. On the map face a plan layer draws nothing (its
  // walls are under PLAN_MIN_WALL_PX there), so it is no obstacle there.
  const insetWallObstacles = new Map<string, WallObstacle[]>();
  const insetPinAnchors = new Map<string, { win: InsetWindow; box: Box }>();
  const renderedInWindow = new Map<string, { win: InsetWindow; rendered: RenderedLayer }>();
  const submergedByWater = new Map<string, string[]>();
  const waters = collectWaterBodies(plate, viewport);
  // Every place id actually carried by a rendered layer (Problem 2, gap
  // fixed 2026-07-28): a layer that failed to render (renderLayer returned
  // undefined — e.g. its geometry field was empty) contributes nothing, so
  // this can never claim a place is "drawn" when its only layer silently
  // dropped out.
  const layerPlaceIds = new Set<string>();
  // Places a layer draws AS ITSELF (PlateLayer.claims): they keep their
  // anchor, so scenes still frame them, but they must not pin a second time.
  const claimedByLayer = new Set<string>();
  // Layers that could be lettered, paired with where their name would sit.
  // Resolved AFTER the pin pass, because a feature is lettered once: a layer
  // whose `placeId` is also pinned on this sheet takes its name from the pin.
  const layerLabelCandidates: { layer: PlateLayer; rendered: RenderedLayer }[] = [];
  // See Plate.suppressLayerLabels: a ground layer's own fallback name,
  // withheld on this plate.
  const suppressedLayerLabelIds = new Set(plate.suppressLayerLabels ?? []);
  const keyedIds = new Set<string>();
  for (const group of plate.featureKey ?? []) {
    for (const item of group.items) {
      const id = item.placeId ?? item.layerId;
      if (id) keyedIds.add(id);
    }
  }
  const silentIds = new Set(keyedIds);
  for (const id of plate.suppressLayerLabels ?? []) silentIds.add(id);
  const renderedById = new Map<string, RenderedLayer>();
  // Named-inset / title-block panels (see insetMarkup). Handed to the legend's
  // corner chooser so the key cannot land on top of one — the same occlusion
  // rule that already keeps it off pins and labels. NOT handed to the label
  // solver: an inset's own contents are ordinary layers whose names must be
  // free to sit INSIDE the panel, which is the whole point of the tier.
  const insetBoxes: Box[] = [];
  // Drawn ink a name must not be laid across: solid blocks (a ship row) and
  // band-along-a-line corridors (a shore, a fortification). See the loop below.
  const denseBoxes: ReservedBox[] = [];
  // Open water, rasterized (see the WATER_FILLS push below). Still a HARD
  // obstacle for badge discs and zone letters on a SCHEMATIC sheet only
  // (ruling 9's own "nothing overlaps" — a numeral asserts a feature, same as
  // a name, and cannot sit in the sea). Ruling 5, which used to justify this
  // for NAMES too, is rescinded (2026-09-03): a name's own relation to water
  // is now `waterCostBoxes` below, a soft cost, not a reservation.
  const waterBoxes: Box[] = [];
  // The same rasterized cells as `waterBoxes`, kept apart and WITH their
  // owning layer id (2026-09-03, ruling 5 rescinded — "a silly ruling...
  // instead of a better placer"): a name's own body of water costs it
  // nothing to sit on (see the owner exemption in layoutLabels), but any
  // other name pays a soft, avoidable cost for a candidate that overlaps
  // open water, the same cost class a marker box already gets (ten times
  // cheaper to overprint than another name) — never a hard ban, so a name
  // with no clear land seat still gets a place on the sheet rather than
  // being pushed off its own feature (the "Bay of Troy" defect this
  // replaces: reserved against its OWN water, the name was shoved onto the
  // ridge with a leader back into the bay it names).
  const waterCostBoxes: ReservedBox[] = [];
  // The painted extent of a layer-drawn GLYPH — a tumulus mound, a row of
  // beached ships. `drawnMarkBoxes` below holds place DOTS only, so a numeral
  // keyed to a layer (Callicolone, the mound of Patroclus) or to a place whose
  // mound is drawn as a layer (the tomb of Hector) had no obstacle at all and
  // was drawn straight across the mound it points at (2026-09-03 review,
  // finding 3). Only the compact kinds: a keyed wall or route is a corridor
  // running the length of the sheet, and its own numeral has to sit somewhere
  // along it. A glyph's own leader is exempt for free — it starts at the
  // glyph's own centre, and seatBadge already drops any marker the leader
  // begins inside.
  //
  // Widened (2026-09-03, ruling 9 round 3, Grok's independent collision count):
  // this used to collect a tumulus/shipRow's block ONLY when something on the
  // sheet keyed it, which is what a badge's own numeral needs to find its
  // exemption — but it is also the sheet's only record that the block is an
  // OBSTACLE at all, and an unkeyed one is still ink on the sheet. The Achaean
  // camp draws three shipRow ranks and keys none of them individually (the
  // whole camp is one heading), so their hulls were invisible to every OTHER
  // badge too: numerals 3, 6 and 7 were drawn straight across them, and a
  // leader crossed a fourth. Every shipRow/tumulus block is an obstacle now,
  // keyed or not — no exemption is added for the newly-unkeyed ones, because a
  // glyph's disc is never exempt from its own drawing anyway (only its
  // leader, purely geometrically, is — see above); an unkeyed block simply has
  // no badge that could ever have qualified for that exemption in the first
  // place.
  const glyphBoxes: Box[] = [];
  // A fortification's own drawn ink, as a HARD obstacle for badge discs and
  // zone letters (2026-09-03, ruling 9 round 4) — see WallObstacle and
  // discClearsWallInk. Built in the layer loop below, alongside the softer
  // `denseBoxes` corridor `lineworkReserveHalfWidth` still feeds the name
  // solver.
  const wallObstacles: WallObstacle[] = [];
  const legendEntries: LegendEntry[] = [];
  const sceneKeyByLayer = new Map((plate.sceneKey ?? []).map((row) => [row.layerId, row]));
  // `px` is the zone's own projected polygon, kept so a letter whose centroid
  // is already occupied can fall through its INTERIOR (ruling 9, 2026-09-03) —
  // a letter that leaves the tract it names would be worse than an overlap.
  const zoneLetters: { letter: string; x: number; y: number; px: [number, number][] }[] = [];
  // A zone letter for a margin inset's own polygon is furniture too (see
  // marginInsetMarkup above) — it must move with its panel, not with the map.
  const furnitureZoneLetters: { letter: string; x: number; y: number; px: [number, number][] }[] = [];
  // The blurred-edge filters (see SOFT_BLUR). Each is declared only when
  // something on the sheet actually uses it, so a plate with no indefinite
  // features emits exactly what it did before.
  const softId = (kind: SoftKind) => `${safeIdFragment(opts.idPrefix)}-soft-${kind}`;
  const needsSoft: Record<SoftKind, boolean> = {
    coast: plate.layers.some((l) => l.kind === 'coast' && l.style === 'approximate'),
    marsh: plate.layers.some((l) => l.fill === 'marsh'),
    barrier: plate.layers.some((l) => l.kind === 'coast' && l.style === 'barrier'),
  };
  const drawInWindows = (layer: PlateLayer) => {
    // "Also draw me inside that inset" (PlateLayer.insetOf). A SECOND render
    // of the same lat/lon geometry through the panel's window, emitted as
    // furniture. The copy takes a distinct feature id so nothing downstream
    // can confuse the two drawings of one feature, and it contributes no
    // label request, no legend row and no pin: it is the same feature, drawn
    // twice at two scales, named once.
    for (const [w, winId] of (layer.insetOf ?? []).entries()) {
      const win = windows.get(winId);
      if (!win) continue;
      const copyId = insetCopyId(layer.id, winId, w);
      const copy = renderLayer(plate, { ...layer, id: copyId, insetOf: undefined }, win.viewport, softId, []);
      if (copy) {
        // NOT into marginInsetMarkup: a panel is an OPAQUE rectangle, and the
        // layer this copy belongs to is authored wherever its own subject
        // belongs in the paint stack — which is above the panel for some and
        // below it for others. Held apart and emitted after every panel, so a
        // window's contents are always drawn ON its own panel (the first
        // render of this put the citadel's wall and wagon-road ring under a
        // 0.97-opaque rect and they came out as ghosts).
        const bucket = insetContentByWindow.get(win.id);
        if (bucket) bucket.push(copy.markup);
        else insetContentByWindow.set(win.id, [copy.markup]);
        renderedInWindow.set(`${win.id}\u0000${layer.id}`, { win, rendered: copy });
        if (layer.style === 'plan' && layer.polygon && layer.polygon.length >= 3) {
          const wallPx = (layer.wallM ?? PLAN_WALL_M) * pxPerMetre(plate, win.viewport, layer.polygon[0]);
          if (wallPx >= PLAN_MIN_WALL_PX) {
            const ownerId = [layer.id, layer.placeId, ...(layer.claims ?? [])].find(
              (id): id is string => !!id && keyedIds.has(id),
            );
            const runs: { pts: [number, number][]; half: number }[] = [];
            for (const ring of [layer.polygon, ...(layer.rings ?? [])]) {
              const pts = projectPoints(plate, ring, win.viewport);
              if (pts.length >= 3) runs.push({ pts: [...pts, pts[0]], half: wallPx / 2 });
            }
            for (const line of layer.lines ?? []) {
              const pts = projectPoints(plate, line, win.viewport);
              if (pts.length >= 2) runs.push({ pts, half: wallPx / 4 });
            }
            const bucket = insetWallObstacles.get(win.id) ?? [];
            for (const { pts, half } of runs) {
              const legs: WallLeg[] = [];
              for (let i = 0; i + 1 < pts.length; i++) {
                const [p1, p2] = [pts[i], pts[i + 1]];
                legs.push({
                  p1,
                  p2,
                  bbox: [Math.min(p1[0], p2[0]), Math.min(p1[1], p2[1]), Math.max(p1[0], p2[0]), Math.max(p1[1], p2[1])],
                });
              }
              bucket.push({ legs, side: 1, halfWidths: [half, half], ownerId });
            }
            insetWallObstacles.set(win.id, bucket);
          }
        }
        // A real drawn feature on this sheet, at its own id — so a consumer
        // (and E4) can find the mark a window's numeral actually points at.
        features.push(copy.feature);
        if (layer.kind === 'tumulus' || layer.kind === 'shipRow') {
          const boxes =
            layer.kind === 'tumulus'
              ? projectPoints(plate, layer.path ?? [], win.viewport).map((p) => tumulusExtent(p))
              : [copy.feature.bbox];
          insetGlyphBoxes.set(win.id, [...(insetGlyphBoxes.get(win.id) ?? []), ...boxes]);
        }
      }
    }
  };
  for (const layer of plate.layers) {
    if (hiddenGroupLayerIds.has(layer.id)) continue;
    // See PlateLayer.insetOnly: ground drawn in its panel(s) and nowhere else.
    if (layer.insetOnly) {
      drawInWindows(layer);
      // Its symbol is on the sheet, inside a panel, so it keys like any other.
      const legend = layerLegendEntry(layer);
      if (legend) legendEntries.push(legend);
      continue;
    }
    const rendered = renderLayer(plate, layer, viewport, softId, waters);
    if (!rendered) continue;
    renderedById.set(layer.id, rendered);
    const isMarginInset = layer.style === 'inset' && layer.frame !== undefined && layer.frame[0] >= frameWidth;
    // Ruling 11 (John, 2026-09-03, amended 15:54): "drop the zone outlines
    // from the map face" — a scene zone's own dashed polygon is never drawn.
    // Its LETTER stays, and so does the polygon, in the plate and in
    // PlateResult, because that is what the Chart Room camera frames a scene
    // on. Only the ink goes. Suppressed here rather than in renderLayer so
    // the zone keeps every other effect it has (its letter's seat, its
    // reservations, its feature record) exactly as before. Ported from
    // claude/citadel-inset's tip (2026-09-15).
    const isSceneZone = sceneKeyByLayer.has(layer.id);
    if (isMarginInset) marginInsetMarkup.push(rendered.markup);
    else if (!isSceneZone) {
      drawn.push({ layerId: layer.id, markup: rendered.markup, rank: paintRank(layer), kind: layer.kind, fill: layer.fill });
    }
    drawInWindows(layer);
    for (const under of rendered.submerged ?? []) {
      const bucket = submergedByWater.get(under.layerId);
      if (bucket) bucket.push(under.markup);
      else submergedByWater.set(under.layerId, [under.markup]);
    }
    features.push(rendered.feature);
    const keyRow = sceneKeyByLayer.get(layer.id);
    if (keyRow && layer.polygon && layer.polygon.length >= 3) {
      const px =
        layer.style === 'inset' && layer.frame
          ? layer.polygon.map(
              ([u, v]): [number, number] => [
                layer.frame![0] + u * layer.frame![2],
                layer.frame![1] + v * layer.frame![3],
              ],
            )
          : projectPoints(plate, layer.polygon, viewport);
      const [cx, cy] = polygonCentroid(px);
      (isMarginInset ? furnitureZoneLetters : zoneLetters).push({ letter: keyRow.letter, x: cx, y: cy, px });
    }
    if (layer.placeId) layerPlaceIds.add(layer.placeId);
    // One ground, several names — see PlateLayer.claims. Claimed places are
    // drawn by this feature, so they must not also pin.
    for (const id of layer.claims ?? []) { layerPlaceIds.add(id); claimedByLayer.add(id); }
    // An inset panel letters its own head at a fixed position inside its
    // frame (see insetMarkup) and is furniture the sheet's own lettering must
    // keep OFF, not lettering the solver may move.
    // The densest ink on a schematic sheet, and the only layer kind whose box
    // IS the drawing rather than a bounding rectangle around a thin line: a
    // block of beached ships. Handed to the label solver as furniture to keep
    // off, exactly like a pin marker.
    if (layer.kind === 'shipRow') denseBoxes.push({ box: rendered.feature.bbox, layerId: layer.id });
    if (plate.kind === 'schematic' && layer.kind === 'tumulus') {
      denseBoxes.push({ box: rendered.feature.bbox, layerId: layer.id, areaOnly: true });
    }
    // See glyphBoxes above. A shipRow's `feature.bbox` IS its drawn block
    // (renderLayer feeds it shipRowExtent's corners); a tumulus's is its
    // anchor point, so the dome is measured here with tumulusExtent. Every
    // layer of these two kinds is an obstacle now (2026-09-03, ruling 9 round
    // 3), not only a keyed one.
    if (layer.style !== 'inset' && (layer.kind === 'tumulus' || layer.kind === 'shipRow')) {
      if (layer.kind === 'tumulus') {
        for (const p of projectPoints(plate, layer.path ?? [], viewport)) glyphBoxes.push(tumulusExtent(p));
      } else {
        glyphBoxes.push(rendered.feature.bbox);
      }
    }
    if (plate.kind === 'schematic' && layer.kind === 'route' && layer.style !== 'inset' && layer.path) {
      const run = projectPoints(plate, layer.path, viewport);
      if (run.length >= 2) {
        for (const box of lineworkExtent(run, STROKE_WEIGHT.route / 2 + 1)) {
          denseBoxes.push({ box, layerId: layer.id, areaOnly: true });
        }
      }
    }
    // Open water on a SCHEMATIC SHEET (2026-09-02, originally fixing the
    // regression logged at d0c4e947d, REVISED 2026-09-03 when ruling 5 was
    // rescinded): a name asserting a place in open sea is still a false
    // claim, but the fix is a soft cost in the placer's own hand, not a
    // reservation the placer cannot see past — a reservation banned "Bay of
    // Troy" from the bay it names. Rasterized by SHAPE, not bounding box
    // (see waterReservationBoxes): a water region's bbox is the wrong
    // extent whenever the water isn't itself box-shaped — on the Trojan
    // Plain sheet `sea-modern` traces the Hellespont along one edge, so its
    // bbox ate the sheet's full height.
    //
    // Scoped to `plate.kind === 'schematic'`: a GEOGRAPHIC sheet already
    // draws coastal names over water with a leader line by design (Sigeion,
    // Kum Tepe, Kesik Tepe), so it gets no water cost at all here — see
    // shared/__tests__/plate.test.ts's parity test.
    const layerFill =
      layer.fill ?? (layer.kind === 'region' || layer.kind === 'band' ? DEFAULT_REGION_FILL : undefined);
    if (plate.kind === 'schematic' && layerFill !== undefined && WATER_FILLS.has(layerFill)) {
      const rings = bodyRings(plate, layer, viewport);
      const cells =
        rings.length > 0 ? waterReservationBoxes(rings, rendered.feature.bbox) : [rendered.feature.bbox];
      for (const box of cells) {
        // A NAME pays a soft cost (see waterCostBoxes above; zero for this
        // layer's own name, via the owner exemption in layoutLabels). A
        // numeral badge or zone letter still treats the same cells as a hard
        // obstacle (ruling 9's "nothing overlaps" — the 2026-09-03 review's
        // finding 2: zone letter D stood on the Bay of Troy, and E7 could not
        // see water at all).
        waterCostBoxes.push({ box, layerId: layer.id });
        waterBoxes.push(box);
      }
    }
    // The band kinds (see lineworkReserveHalfWidth): reserved as a corridor
    // following the run, never as a bounding rectangle. Purely rule-driven —
    // this loop names no layer and no sheet.
    const halfWidth = lineworkReserveHalfWidth(layer);
    if (halfWidth !== undefined) {
      for (const run of lineworkRuns(plate, layer, viewport)) {
        for (const box of lineworkExtent(run, halfWidth)) denseBoxes.push({ box, layerId: layer.id });
      }
    }
    // The wall's own drawn ink (2026-09-03, ruling 9 round 4): a HARD
    // obstacle for numeral badges and zone-letter discs, at the actual ink
    // extent (wallInkHalfWidth) rather than the wider `halfWidth` reserve
    // above — see WallObstacle/discClearsWallInk for why a true
    // point-to-segment check replaces lineworkExtent's boxes for this one.
    // An inset wall is furniture inside a panel, not ink on the map face, so
    // it is excluded, the same scope `markWallLines` (plate.test.ts) checks.
    if (layer.kind === 'wall' && layer.style !== 'inset') {
      const wallHalfWidths = wallInkHalfWidth(layer);
      const [wallRun] = lineworkRuns(plate, layer, viewport);
      if (wallHalfWidths && wallRun && wallRun.length >= 2) {
        const legs: WallLeg[] = [];
        for (let i = 0; i + 1 < wallRun.length; i++) {
          const [p1, p2] = [wallRun[i], wallRun[i + 1]];
          legs.push({
            p1,
            p2,
            bbox: [Math.min(p1[0], p2[0]), Math.min(p1[1], p2[1]), Math.max(p1[0], p2[0]), Math.max(p1[1], p2[1])],
          });
        }
        wallObstacles.push({
          legs,
          side: traceSide(wallRun),
          halfWidths: wallHalfWidths,
          ownerId: [layer.id, layer.placeId, ...(layer.claims ?? [])].find(
            (id): id is string => !!id && keyedIds.has(id),
          ),
        });
      }
    }
    if (layer.style === 'inset') insetBoxes.push(rendered.feature.bbox);
    else if (layer.label || layer.placeId) layerLabelCandidates.push({ layer, rendered });
    // A scene zone draws no ink now (ruling 11), so it keys none: a swatch
    // for a wash that appears nowhere on the sheet is a legend row that
    // teaches a reader something false. The letters are keyed by the scene
    // key below them, which is where they were always explained.
    const legend = isSceneZone ? undefined : layerLegendEntry(layer);
    if (legend) legendEntries.push(legend);
    const layerGroup = groupOfLayer.get(layer.id);
    if (layerGroup) legendEntries.push(layerGroupLegendEntry(layerGroup));
    // A coast layer that fills its rings also keys the terrain it encloses.
    if (layer.kind === 'coast' && layer.fill) {
      const fillEntry = regionFillLegendEntry(layer.fill);
      if (fillEntry) legendEntries.push(fillEntry);
    }
  }

  // Into the paint stack (see paintRank). Array#sort is stable in every
  // engine this ships to, so layers sharing a rank keep the order the plate
  // file authored them in. A water layer's submerged river reaches travel
  // with it, because they are keyed to its id and joined here, after the
  // sort — so moving the sea later moves the drowned reaches under it too.
  const sortedDrawn = [...drawn].sort((a, b) => a.rank - b.rank);
  const paintOf = (item: (typeof drawn)[number]) =>
    (submergedByWater.get(item.layerId) ?? []).join('') + item.markup;
  const groundOpacity = plate.groundOpacity ?? 1;
  const layerMarkup =
    groundOpacity < 1
      ? (() => {
          const fills: string[] = [];
          const rest: string[] = [];
          for (const item of sortedDrawn) {
            // A scene zone (fill: 'zone') is apparatus furniture over the
            // ground, not the ground itself — it stays OUT of the washed
            // group so its own (already low) opacity is the only dimming it
            // gets, and it paints after every terrain fill rather than
            // being flattened into the same dim layer as the relief under
            // it (2026-09-02, stage 4b LOOK-gate fix).
            (AREA_LAYER_KINDS.has(item.kind) && item.fill !== 'zone' ? fills : rest).push(paintOf(item));
          }
          return fills.length === 0
            ? rest
            : [`<g class="plate-ground-wash" opacity="${groundOpacity}">${fills.join('')}</g>`, ...rest];
        })()
      : sortedDrawn.map(paintOf);

  const placeById = new Map(places.map((p) => [p.id, p]));

  const located: PlatePlace[] = [];
  const offCanvas: PlatePlace[] = [];
  const unlocated: PlatePlace[] = [];
  const drawnByLayer: PlatePlace[] = [];
  const layerGroupHidden: PlatePlace[] = [];
  const pinMarkupParts: string[] = [];
  // The marks ACTUALLY DRAWN, by place id — not every label anchor. Ruling 9
  // (2026-09-03) makes "keep clear of a pin" a hard constraint on badges,
  // zone letters and leaders, and the thing to keep clear of is the dot on the
  // sheet: a markerless class (a region, a river carried by its own layer)
  // has a label anchor but no ink, and reserving a corridor around one would
  // push badges away from nothing at all.
  const drawnMarkBoxes = new Map<string, Box>();
  const pinLabelRequests: LabelRequest[] = [];
  for (const place of places) {
    // A place a layer claims IS that feature, however well anchored it is:
    // pinning it again would draw a second site on ground the poem gives as
    // one (see PlateLayer.claims). It keeps its anchor for scene framing.
    if (claimedByLayer.has(place.id)) {
      drawnByLayer.push(place);
      continue;
    }
    // A place of a layer group the caller did not show draws nothing — even
    // one with coords on a geographic sheet — unless a drawn layer carries
    // it anyway (Sigeion's ridge), in which case it reports as it always did.
    if (hiddenGroupPlaceIds.has(place.id) && !layerPlaceIds.has(place.id)) {
      layerGroupHidden.push(place);
      continue;
    }
    // Ruling 10 (2026-09-03): a place keyed into a group with an `inset` is
    // marked INSIDE that panel, at the panel's own scale, and not on the map
    // face at all — eleven marks inside 25px is not a drawing of eleven
    // places. It is the same anchor, projected through the window; nothing
    // about the poem's positions moves. The face keeps the citadel's own
    // wall and its zone letter, which is the one mark the ruling leaves there.
    const insetWin = windowByKeyedPlaceId.get(place.id);
    if (insetWin) {
      const insetPos = resolvePlacePosition(plate, place, insetWin.viewport);
      if (!insetPos) {
        (layerPlaceIds.has(place.id) ? drawnByLayer : unlocated).push(place);
        continue;
      }
      const [ix, iy] = insetPos;
      const [rx, ry, rw, rh] = insetWin.rect;
      if (ix < rx || ix > rx + rw || iy < ry || iy > ry + rh) {
        // The window is too tight to hold a mark the key still numbers. Same
        // honesty channel as a place off the sheet's own canvas.
        offCanvas.push(place);
        continue;
      }
      located.push(place);
      const insetCls = placeLabelClass(place, 'schematic');
      const insetR = insetCls === 'settlement' ? SETTLEMENT_DOT_R[place.rank ?? 2] : FEATURE_DOT_R;
      insetPinMarkup.push(
        dotMarkup(place.id, place.name, ix, iy, certaintyDotStyle(place.certainty), insetR).replace(
          '<g ',
          '<g data-position-basis="conjectural" ',
        ),
      );
      const insetBox = dotBBox(ix, iy, insetR);
      drawnMarkBoxes.set(place.id, insetBox);
      insetPinAnchors.set(place.id, { win: insetWin, box: insetBox });
      features.push({ id: place.id, type: 'place', kind: place.certainty ?? 'certain', bbox: insetBox });
      legendEntries.push(certaintyDotLegendEntry(place.certainty ?? 'certain'));
      continue;
    }

    // A shown layer-group place is drawn at its own surveyed `coords`, on a
    // schematic sheet too: the schematic's ground is the real ground in the
    // same projection (ruling 1, 2026-09-02), and these marks sit in their
    // own register, apart from the poem's conjectural anchors.
    const groupOf = groupOfPlace.get(place.id);
    const pos = groupOf
      ? place.coords
        ? projectPoint(plate, place.coords, viewport)
        : undefined
      : resolvePlacePosition(plate, place, viewport);
    if (!pos) {
      // A place with no defensible pin position may still be visibly drawn
      // via a layer's own geometry (see `drawnByLayer`'s doc comment above)
      // — that is a true, distinct claim from "named, not drawn," so it
      // gets its own bucket rather than landing in `unlocated`.
      if (layerPlaceIds.has(place.id)) {
        drawnByLayer.push(place);
      } else {
        unlocated.push(place);
      }
      continue;
    }
    const [x, y] = pos;
    // Finding 1 (2026-07-28, an apparatus-honesty bug): a defensible
    // position is not the same thing as a position ON THIS PLATE. Before
    // this check, every place resolvePlacePosition returned ANY [x, y]
    // for was bucketed as "located," even when that point fell outside
    // the plate's own canvas — the SVG clip-path then hid the pin, so the
    // place appeared neither on the map nor in the "named, not drawn"
    // list: silently dropped. A point exactly on the canvas edge counts
    // as located (inclusive bounds) — it is still honestly ON the sheet.
    if (x < 0 || x > frameWidth || y < 0 || y > height) {
      offCanvas.push(place);
      continue;
    }
    located.push(place);

    if (groupOf) {
      // Later tradition and survey (Plate.layerGroups). The dot follows the
      // geographic sheet's own rule for which classes carry one: a river
      // (the Thymbrios) is a name only. NO_OWN_MARKER_PLACE_IDS does not
      // apply here: on this sheet Rhoiteion is named by its ridge and draws
      // no dot, so the tomb of Ajax carries its own tier's mark at its own
      // recorded point instead of hanging its name on a "location secure"
      // dot it would then seem to share.
      const hover = traditionHoverText(place, place.name);
      const markerless = MARKERLESS_LABEL_CLASSES.has(placeLabelClass(place));
      let anchorBox: Box = [x, y, x, y];
      if (!markerless) {
        anchorBox = dotBBox(x, y, TRADITION_DOT_R);
        pinMarkupParts.push(traditionDotMarkup(place.id, groupOf.id, hover, x, y, certaintyDotStyle(place.certainty)));
        drawnMarkBoxes.set(place.id, anchorBox);
        features.push({ id: place.id, type: 'place', kind: place.certainty ?? 'certain', bbox: anchorBox });
        legendEntries.push(certaintyDotLegendEntry(place.certainty ?? 'certain'));
      }
      legendEntries.push(layerGroupLegendEntry(groupOf));
      // Lettered once: a place a drawn layer of this sheet already names
      // (Rhoiteion, lettered by its ridge) keeps that name and gets no
      // second one here.
      const letteredByLayer = layerLabelCandidates.some(
        ({ layer }) =>
          layer.placeId === place.id && !suppressedLayerLabelIds.has(layer.id) && !keyedIds.has(layer.id),
      );
      if (!letteredByLayer) {
        pinLabelRequests.push({
          id: place.id,
          text: mapLabelText(place.name),
          role: 'minor',
          anchorBox,
          styleOverride: TRADITION_LABEL_STYLE,
          hover,
          hoverTarget: markerless,
        });
      }
      continue;
    }

    if (plate.kind === 'geographic') {
      // Five Landmark classes, not one flat "settlement" for every located
      // place (the bug docs/research/AUDIT-PLATE-LABELS.md's §2.1 names: a
      // river or bay with a coordinate used to get a teardrop and lose its
      // own along-channel/area name to it). `region`/`water`/`river` never
      // get a marker at all (item 3); when the SAME place is also carried by
      // a rendered layer (a river's own channel, a bay's own polygon), it is
      // fully silent here and the layer's own fallback-name lookup below
      // (keyed off `labeledPointIds`) picks up its gazetteer name instead —
      // one name, one source, never a duplicate. When no layer carries it
      // (Hellespont, Thymbra, Dardania, Lesbos — a coordinate but no drawn
      // geometry of its own on this sheet), it still prints, in its class's
      // own register, just with no dot.
      const cls = placeLabelClass(place);
      if (MARKERLESS_LABEL_CLASSES.has(cls)) {
        if (!layerPlaceIds.has(place.id)) {
          pinLabelRequests.push({
            id: place.id,
            text: mapLabelText(place.name),
            role: cls,
            anchorBox: [x, y, x, y],
            labelTier: place.labelTier,
            labelSize: place.labelSize,
          });
        }
        continue;
      }
      // settlement or feature: the two classes that DO carry a small dot
      // (item 3 — solid/open/open-square by certainty tier, 2.5-4px at 1x)
      // — EXCEPT a mountain (AUDIT-PLATE-LABELS.md item 2, 2026-08-13): an
      // orographic mass has no point to mark, unlike a cape or hill's actual
      // summit-as-landmark reading, so it keeps the feature register's
      // italic caps label but never earns the settlement/cape dot. The
      // label's anchor box still reserves the same footprint a dot would
      // have, so its placement is byte-for-byte what it was before.
      const dotStyle = certaintyDotStyle(place.certainty);
      const r = cls === 'settlement' ? SETTLEMENT_DOT_R[place.rank ?? 2] : FEATURE_DOT_R;
      const showDot = place.kind !== 'mountain' && !NO_OWN_MARKER_PLACE_IDS.has(place.id);
      if (showDot) {
        pinMarkupParts.push(dotMarkup(place.id, place.name, x, y, dotStyle, r));
        drawnMarkBoxes.set(place.id, dotBBox(x, y, r));
        features.push({ id: place.id, type: 'place', kind: place.certainty ?? 'certain', bbox: dotBBox(x, y, r) });
      }
      pinLabelRequests.push({
        id: place.id,
        text: mapLabelText(place.name),
        role: cls,
        anchorBox: dotBBox(x, y, r),
        styleOverride: cls === 'settlement' ? SETTLEMENT_RANK_STYLE[place.rank ?? 2] : undefined,
        labelTier: place.labelTier,
        labelSize: place.labelSize,
        // Item 7's label budget: only the two least load-bearing prints on a
        // geographic sheet — a rank-3 settlement (the minor headlands and
        // allied towns) and a feature (a hill, tumulus, cape) — are eligible
        // to drop if their best placement is still badly overlapped. Troy,
        // every rank-1/2 settlement, and every region/water/river name is
        // never eligible (`priority` left unset), matching this file's own
        // long-standing "never silently omit" stance for anything load-
        // bearing enough to matter at a glance.
        priority: cls === 'settlement' ? (place.rank === 3 ? 1 : undefined) : cls === 'feature' ? 1 : undefined,
      });
      if (showDot) legendEntries.push(certaintyDotLegendEntry(place.certainty ?? 'certain'));
      continue;
    }

    // ── Schematic plate ──────────────────────────────────────────────────
    // The teardrop is gone (2026-08-13). It was the most amateur mark on the
    // sheet: a web-map pin has no place in an engraved plan, and this module
    // already carries the mark that does — the small ranked dot the
    // Landmark-label lane built and John approved for the geographic sheets
    // (see certaintyDotStyle). One symbology across both registers is also one
    // fewer thing for a reader to learn.
    //
    // The certainty tier survives intact, which is the point: solid disc,
    // open disc, dashed open disc, open diamond — four tiers, four shapes, each
    // an opaque closed body so no terrain reads through it.
    //
    // What DOES go is the per-mark conjectural dash and the dashed leader that
    // came with it. Not a softening: on a schematic plate `conjectural` is
    // provably CONSTANT — resolvePlacePosition has exactly one path to a
    // position here, through plateAnchors + positionBasis: "conjectural" — so
    // the dash distinguished nothing from nothing, on every mark, and the
    // leaders were thirty-odd dotted lines drawn across the plain to say a
    // single sheet-wide fact. That fact is now said once, where a reader can
    // actually read it: in the key, and in the sheet's own title block. The
    // per-place `data-position-basis="conjectural"` attribute is untouched, so
    // nothing downstream loses the claim.
    const cls = placeLabelClass(place, 'schematic');
    const conjectural = true;
    if (cls === 'region') {
      // A tract of country carries no mark, and — when a layer of this sheet
      // already draws its extent — no point name either: the layer letters it
      // centred over its own shape, which is where an area name belongs. Same
      // rule and same reason as the geographic branch above.
      if (!layerPlaceIds.has(place.id)) {
        pinLabelRequests.push({
          id: place.id,
          text: mapLabelText(place.name),
          role: cls,
          anchorBox: [x, y, x, y],
          labelTier: place.labelTier,
          labelSize: place.labelSize,
        });
      }
    } else {
      // Everything else carries a mark. Note that `water` does here where it
      // does not on a survey sheet: there a bay's name is set over its own
      // drawn body, but a spring or a ford on this plate IS a point the poem
      // names and nothing else draws, so it keeps its dot.
      const dotStyle = certaintyDotStyle(place.certainty);
      const r = cls === 'settlement' ? SETTLEMENT_DOT_R[place.rank ?? 2] : FEATURE_DOT_R;
      pinMarkupParts.push(
        dotMarkup(place.id, place.name, x, y, dotStyle, r).replace(
          '<g ',
          '<g data-position-basis="conjectural" ',
        ),
      );
      drawnMarkBoxes.set(place.id, dotBBox(x, y, r));
      features.push({ id: place.id, type: 'place', kind: place.certainty ?? 'certain', bbox: dotBBox(x, y, r) });
      pinLabelRequests.push({
        id: place.id,
        text: mapLabelText(place.name),
        role: cls,
        anchorBox: dotBBox(x, y, r),
        labelTier: place.labelTier,
        labelSize: place.labelSize,
      });
      legendEntries.push(certaintyDotLegendEntry(place.certainty ?? 'certain'));
    }
    // No "every position is conjectural" row. It is true of every mark on the
    // sheet without exception, which makes it a statement about the SHEET, not
    // a register to look up — and the title block states it in full. A key row
    // that repeats the title block costs a row and teaches nothing.
  }

  // A layer's own name: its explicit `label` if it has one, else the
  // gazetteer name of its `placeId` — and that fallback only when the place
  // has not already been given a point label above, so a feature is never
  // lettered twice. Sourced from the point-label requests actually built,
  // not from `located`: a geographic place in a markerless class that IS
  // carried by a layer never enters `pinLabelRequests` (see the loop above),
  // which is exactly what lets that layer's own fallback name fire instead.
  const labeledPointIds = new Set([...pinLabelRequests.map((r) => r.id), ...silentIds]);
  const layerLabelRequests: LabelRequest[] = [];
  for (const { layer, rendered } of layerLabelCandidates) {
    const gazName =
      layer.placeId && !labeledPointIds.has(layer.placeId) && !suppressedLayerLabelIds.has(layer.id)
        ? placeById.get(layer.placeId)?.name
        : undefined;
    const fallback = gazName ? mapLabelText(gazName) : undefined;
    const text = layer.label ?? fallback;
    if (!text) continue;
    layerLabelRequests.push({
      id: layer.id,
      text,
      role: rendered.labelRole,
      anchorBox: rendered.labelAnchor,
      centred: rendered.labelCentred,
      // A name the poem gives to a place the poem alone locates is lettered
      // italic, the same mark every conjectural pin's name already carries.
      conjectural: layer.style === 'poem',
      path: rendered.labelPath,
      pathId: `${safeIdFragment(opts.idPrefix)}-lp-${safeIdFragment(layer.id)}`,
      labelTier: layer.labelTier,
      labelSize: layer.labelSize,
      area: rendered.labelArea,
      // A layer-group layer (the Kesik cut) letters in the group's own small
      // italic register, and its name is its hover/focus target.
      ...(groupOfLayer.has(layer.id)
        ? {
            styleOverride: TRADITION_LABEL_STYLE,
            hover: traditionHoverText(layer.placeId ? placeById.get(layer.placeId) : undefined, text),
            hoverTarget: true,
          }
        : {}),
    });
  }

  const pinAnchors = new Map<string, Box>();
  for (const req of pinLabelRequests) pinAnchors.set(req.id, req.anchorBox);
  // A mark inside a window never entered pinLabelRequests (it letters nothing
  // — its name is in the key), so its anchor is joined here. This is what the
  // badge pass reads to find the mark a numeral belongs to.
  for (const [id, { box }] of insetPinAnchors) pinAnchors.set(id, box);

  // The placement solution, if this exact sheet has been laid before (see
  // badgeSolutionCache). Looked up HERE because the zone letters are the first
  // thing the search produces and everything after depends on them.
  // The shown layer groups are part of the sheet: their marks and names are
  // obstacles the badges were seated around.
  const solutionKey = `${badgeSolutionKey(plate, places)}::groups=${shownGroups.map((g) => g.id).join(',')}`;
  const cached = badgeSolutionCache.get(plate)?.get(solutionKey);

  // Zone letters (the lettered scene-zone discs, e.g. "A") share the numeral
  // badges' visual register (badgeMarkup) and sit at their zone polygon's own
  // centroid. Their boxes feed the name pass (layoutLabels, via denseBoxes
  // below) as a reservation, AND the numeral-badge placer (placeKeyBadges,
  // below) as a hard non-overlap (see its `avoidDiscs`) — so a numeral never
  // lands on a letter (stage 5c review fix, 2026-09-02: badge 8 was drawn on
  // top of zone A).
  //
  // Ruling 9 (2026-09-03) moved this pass down here, below the marks: a
  // centroid is not always free. Two zones can share one — on the Trojan-plain
  // schematic F ("the walls of Troy") and G ("the circuit of the chase") are
  // both centred on Ilios, and their discs coincided EXACTLY, so one letter
  // was simply invisible under the other — and a zone named for a feature has
  // its centroid on that feature's own pin more often than not (F sat on four
  // of them). A letter that cannot take its centroid falls through its own
  // polygon's interior samples, nearest first, exactly the way a centred area
  // name already does; it never leaves the tract it letters.
  const zoneLetterR = LABEL_STYLES.minor.size * 0.8;
  const zoneLetterDiscs: Disc[] = [];
  const placedZoneLetters: { letter: string; x: number; y: number }[] = [];
  // A zone letter is a disc in the badges' register and keeps off the same
  // things a numeral does — including, since the 2026-09-03 review, the drawn
  // glyphs (finding 3) and open water (finding 2: letter D stood on the Bay of
  // Troy). It has no leader, so nothing here is exempt.
  const zoneLetterMarks = [...drawnMarkBoxes.values(), ...glyphBoxes];
  for (const [zi, zone] of zoneLetters.entries()) {
    const hit = cached?.zoneLetters[zi];
    if (hit) {
      zoneLetterDiscs.push({ cx: hit.x, cy: hit.y, r: zoneLetterR });
      placedZoneLetters.push(hit);
      continue;
    }
    const clear = (x: number, y: number): boolean => {
      const box: Box = [x - zoneLetterR, y - zoneLetterR, x + zoneLetterR, y + zoneLetterR];
      return (
        zoneLetterDiscs.every((d) => Math.hypot(x - d.cx, y - d.cy) >= zoneLetterR + d.r + BADGE_CLEARANCE) &&
        zoneLetterMarks.every((m) => !boxesTouch(box, m, BADGE_CLEARANCE)) &&
        waterBoxes.every((w) => !boxesTouch(box, w, BADGE_WATER_CLEARANCE)) &&
        // Ruling 9 round 4: a wall's own ink is a hard obstacle for a zone
        // letter too — a lettered zone is never keyed to a single wall trace
        // the way a numeral is, so there is no owner exemption here.
        wallObstacles.every((w) =>
          w.legs.every((l) => discClearsWallInk([l.p1, l.p2], w.side, w.halfWidths, x, y, zoneLetterR)),
        )
      );
    };
    let { x, y } = zone;
    if (!clear(x, y) && zone.px.length >= 3) {
      // Not the first clear sample but the most OPEN one — the nearest clear
      // spot to a blocked centroid is, by construction, just outside the
      // crowd that blocked it, which is precisely where a numeral's leader
      // then has to get past it (ruling 9, 2026-09-03: zone F, shoved a few px
      // off the Ilios cluster, stood in the only westward corridor badge 22
      // had). Openness is capped, so any comfortably clear spot counts the
      // same and the tie goes to the sample nearest the centroid — the letter
      // still means the zone's middle, not its edge.
      let bestScore = -Infinity;
      for (const [sx, sy] of interiorSamplePoints(zone.px, [zone.x, zone.y], ZONE_LETTER_SAMPLE_GRID)) {
        if (!clear(sx, sy)) continue;
        let nearestMark = Infinity;
        for (const m of drawnMarkBoxes.values()) {
          const nx = Math.max(m[0], Math.min(sx, m[2]));
          const ny = Math.max(m[1], Math.min(sy, m[3]));
          nearestMark = Math.min(nearestMark, Math.hypot(sx - nx, sy - ny));
        }
        const score = Math.min(nearestMark, ZONE_LETTER_OPEN_ENOUGH) - Math.hypot(sx - zone.x, sy - zone.y) * 0.5;
        if (score > bestScore) {
          bestScore = score;
          x = sx;
          y = sy;
        }
      }
    }
    zoneLetterDiscs.push({ cx: x, cy: y, r: zoneLetterR });
    placedZoneLetters.push({ letter: zone.letter, x, y });
  }
  for (const d of zoneLetterDiscs) denseBoxes.push({ box: [d.cx - d.r, d.cy - d.r, d.cx + d.r, d.cy + d.r] });

  // The centred area names, as they will be laid (see centredLabelBox). Built
  // here because layoutLabels runs AFTER the badges and a name set at its
  // shape's own middle has nowhere else to go — ruling 9, 2026-09-03: badge 16
  // took a clear seat that "Wall of Troy" then had to print straight through.
  const centredNameBoxes: Box[] = [];
  for (const req of layerLabelRequests) {
    if (!req.centred || keyedIds.has(req.id) || !req.text.trim()) continue;
    centredNameBoxes.push(centredLabelBox(req));
  }

  const badgeMeta: {
    n: number;
    item: PlateFeatureKeyItem;
    id: string;
    r: number;
    anchorBox: Box;
    longName: string;
    // The window this numeral is drawn inside, where its group named one.
    win?: InsetWindow;
  }[] = [];
  // Finding F3 (stage 6 review, 2026-09-03): an unanchored featureKey item
  // used to keep its numeral (keyN incremented before the anchor check) and
  // its key row (featureKeyMarkup walked plate.featureKey directly, never
  // told which items the badge pass had dropped) — a ghost name in the
  // margin with no badge on the sheet, and every numeral after it off by
  // one from what actually got drawn. `keyedGroups` is built ONCE, from
  // only the items that resolve to a real anchor, and drives BOTH the
  // badges below and featureKeyMarkup, so a numeral is dense and a printed
  // key row always has a mark. A dropped placeId item is recorded in
  // `unlocated`, the same honesty channel every other unpositioned place
  // already reports through (a dropped layerId item has none — parsePlate
  // already requires layerId to name a real layer, see apparatus_places.py).
  const keyedGroups: PlateFeatureKeyGroup[] = [];
  let keyN = 0;
  for (const group of plate.featureKey ?? []) {
    const keptItems: PlateFeatureKeyItem[] = [];
    const groupWindow = group.inset ? windows.get(group.inset) : undefined;
    for (const item of group.items) {
      const id = item.placeId ?? item.layerId!;
      const rendered = renderedById.get(id);
      // Inside a window, the anchor is the mark drawn IN THERE: the pin
      // (joined into pinAnchors above) or, for a keyed layer, its own second
      // drawing. Never the face's copy — a numeral in the panel pointing at
      // the map face would be a leader across the whole sheet.
      const inWindow = groupWindow
        ? renderedInWindow.get(
            `${groupWindow.id}\u0000${insetLayerByDrawnPlaceId.get(panelPlaceKey(groupWindow.id, id)) ?? id}`,
          )
        : undefined;
      const anchorBox = groupWindow
        ? (insetPinAnchors.get(id)?.box ?? inWindow?.rendered.labelAnchor ?? inWindow?.rendered.feature.bbox)
        : (pinAnchors.get(id) ?? rendered?.labelAnchor ?? rendered?.feature.bbox);
      if (!anchorBox) {
        if (item.placeId) {
          const place = placeById.get(item.placeId);
          // The main location-resolution loop above already pushes this
          // same place into `unlocated` when it has no anchor at all — only
          // add it here when featureKey is the FIRST thing to notice
          // (e.g. `drawnByLayer` claimed it, so the main loop never
          // reached `unlocated` for it).
          if (place && !unlocated.includes(place)) unlocated.push(place);
        }
        continue;
      }
      keyN += 1;
      keptItems.push(item);
      const r = numeralBadgeRadius(keyN);
      const layer = item.layerId ? plate.layers.find((l) => l.id === item.layerId) : undefined;
      const longName = item.placeId
        ? (placeById.get(item.placeId)?.name ?? item.label ?? id)
        : (layer?.label ?? (layer?.placeId ? placeById.get(layer.placeId)?.name : undefined) ?? item.label ?? id);
      badgeMeta.push({ n: keyN, item, id, r, anchorBox, longName, win: groupWindow });
    }
    if (keptItems.length) keyedGroups.push({ title: group.title, items: keptItems });
  }
  const faceBadgeMeta = badgeMeta.filter((m) => !m.win);
  const badgeInputs = faceBadgeMeta.map((m) => ({
    id: String(m.n).padStart(3, '0'),
    anchorBox: m.anchorBox,
    textWidth: 2 * m.r,
    fontSize: 2 * m.r,
    r: m.r,
    ownMarker: drawnMarkBoxes.get(m.id),
    // The wall(s) this numeral is itself keyed to (see WallObstacle.ownerId)
    // — exempt from their own drawn line, ruling 9 round 4.
    ownWalls: wallObstacles.filter((w) => w.ownerId === m.id),
  }));
  const badgeOptions = {
    width: frameWidth,
    height,
    margin: LABEL_MARGIN,
    // The face's own marks. A mark drawn inside a window is not on the face
    // and cannot crowd anything there.
    markerBoxes: [...pinAnchors].filter(([id]) => !insetPinAnchors.has(id)).map(([, box]) => box),
    placedBoxes: denseBoxes.map((d) => d.box),
    avoidDiscs: zoneLetterDiscs,
    avoidMarkers: [...drawnMarkBoxes.values(), ...glyphBoxes],
    avoidWater: waterBoxes,
    avoidWalls: wallObstacles,
  };
  // Sheet furniture whose position is fixed BEFORE any label or badge is laid
  // — an inset's own frame, the north arrow, the geographic scale bar, the
  // hypsometric key — handed to the badge placer as a hard obstacle the same
  // way E7 already checks it (2026-09-03, ruling 9 round 3, Grok finding 3):
  // nothing previously stopped a numeral from landing on one of these panels
  // except that they and the badges happened not to collide. The legend is
  // NOT here: its own corner depends on where the labels land, so it joins
  // pass 2's furniture set once `labels` exists (see below) rather than this
  // static one both passes share.
  const staticFurnitureBoxes: Box[] = [
    ...insetBoxes,
    ...(plate.north ? [northArrowBox(plate.north, rotationDeg)] : []),
    ...(usesLatLon(plate) ? [scaleBarBox(frameWidth, height)] : []),
    ...(() => {
      const box = hypsometricKeyBox(plate, width, height);
      return box ? [box] : [];
    })(),
  ];
  // Pass 1, against the centred area names only — those are all the label
  // geometry that is knowable before layoutLabels runs. Its job is to reserve
  // honest room for the name pass; pass 2, below, is what gets drawn.
  const placementByN1 = new Map(
    (
      cached?.pass1 ??
      placeKeyBadges(badgeInputs, {
        ...badgeOptions,
        avoidLabelBoxes: [...centredNameBoxes, ...staticFurnitureBoxes],
        firstOrderOnly: true,
      }).map((s) => s.placement)
    ).map((p) => [Number(p.id), p]),
  );
  // Reserved so the names keep off the numerals — the placement they keep off
  // is the FIRST pass's, which is the one this reservation is honest about;
  // the second pass below can only move a badge somewhere the names then
  // vacated anyway (ruling 9, 2026-09-03).
  const badgePad = 4;
  for (const meta of faceBadgeMeta) {
    const box = placementByN1.get(meta.n)?.box ?? meta.anchorBox;
    const cx = (box[0] + box[2]) / 2;
    const cy = (box[1] + box[3]) / 2;
    denseBoxes.push({
      box: [cx - meta.r - badgePad, cy - meta.r - badgePad, cx + meta.r + badgePad, cy + meta.r + badgePad],
    });
  }

  const pinRequestsForLayout = pinLabelRequests.filter((r) => !silentIds.has(r.id));
  const layerRequestsForLayout = layerLabelRequests.filter((r) => !keyedIds.has(r.id));

  // When a layer and a pin would letter the same name, the PIN keeps it: the
  // pin is the thing a reader clicks and the thing the certainty tier is
  // attached to, so an unlabelled pin beside a named line is the worse of the
  // two failures. Filtered here rather than inside layoutLabels because only
  // this scope knows which request came from which source.
  const pinnedNames = new Set(pinRequestsForLayout.map((r) => r.text.trim().toLocaleLowerCase()));
  const labels = layoutLabels(
    [...layerRequestsForLayout.filter((r) => !pinnedNames.has(r.text.trim().toLocaleLowerCase())), ...pinRequestsForLayout],
    frameWidth,
    height,
    LABEL_MARGIN,
    // Furniture the lettering has to keep off: the pin markers, and the north
    // arrow, which is drawn after the labels and would otherwise be lettered over.
    [
      ...pinLabelRequests.map((request) => request.anchorBox),
      ...(plate.north ? [northArrowBox(plate.north, rotationDeg)] : []),
    ],
    plate.kind === 'geographic',
    // Thinning/smoothing the textPath GUIDE (see layoutLabels' own comment on
    // this parameter) has to fire for ANY plate whose linework is real,
    // densely-sampled survey/OSM data — that is what usesLatLon(plate) (bbox
    // presence) actually tests, not `kind`. trojan-plain-schematic-v2 is
    // `kind: "schematic"` (the register is about content, not coordinate
    // space) but its rivers are OSM polylines, first drawn for the
    // (since retired) geographic sheet — un-thinned, they hit
    // the exact "scattered fragments" failure the 2026-08-10 LOOK-gate fix
    // was written for (2026-09-02: "Scamander" as "Sca m ander").
    usesLatLon(plate) ? [frameWidth, height] : undefined,
    denseBoxes,
    // Open water (schematic sheets only; empty on a geographic one) — a soft
    // cost for every other name, zero for a water body's own (ruling 5
    // rescinded, 2026-09-03). See waterCostBoxes above.
    waterCostBoxes,
  );

  // Moved ahead of pass 2 (2026-09-03, ruling 9 round 3, Grok finding 3): the
  // legend's own corner depends only on the pins, the now-finished labels and
  // the static furniture above — nothing pass 2 computes — so it can be laid
  // out here and its box handed to the badge placer as one more hard
  // obstacle, closing the gap E7 already checked (a numeral could still land
  // on the legend panel; nothing in the placer knew the panel existed).
  // `sceneKeyMarkup` moves with it only because it reads `legend.bottom`.
  const legend = legendMarkup(
    legendEntries,
    width,
    height,
    [
      ...pinLabelRequests.map((request) => request.anchorBox),
      ...labels.placedBoxes,
      ...staticFurnitureBoxes,
    ],
    marginRight,
  );
  const sceneKey = sceneKeyMarkup(plate.sceneKey, width, marginRight, legend.bottom);

  // Pass 2 (ruling 9, 2026-09-03). A name's position carries meaning and, once
  // laid, cannot move; a numeral's position carries none and has three hundred
  // seats to pick from — so the numeral yields, and it can only do that once
  // the names are actually down. The same solver, re-run with the finished
  // label boxes added to its hard obstacle set. What made this necessary: badge
  // 16 took a seat "Ilios" then had to print 0.8px into (E4).
  const pass2 =
    cached?.pass2 ??
    placeKeyBadges(badgeInputs, {
      ...badgeOptions,
      avoidLabelBoxes: [
        ...centredNameBoxes,
        ...labels.boxes.map((b) => b.box),
        ...staticFurnitureBoxes,
        ...(legend.box ? [legend.box] : []),
      ],
    })
      // The drop rule (2026-09-03 review, finding 6). Everything above is a
      // search for a clear seat; where the search fails — every order tried,
      // every repair round spent, and the best seat still overlaps something —
      // the badge used to be drawn anyway, on top of whatever it collided with,
      // and E7 would have had to tolerate it for the sheet to pass. Ruling 9
      // says nothing overlaps, so an unplaceable numeral comes OFF the map
      // face. Its key row stays, marked (see `unplacedKeyNumerals`): a number
      // in the margin with nothing on the sheet is an honest absence, an
      // overlapping badge is a defect. renderPlate never throws over this.
      .filter((seat) => seat.violations === 0)
      .map((seat) => seat.placement);
  const placementByN = new Map(pass2.map((p) => [Number(p.id), p]));

  // The numerals that live inside a window (ruling 10). Solved by the SAME
  // placer, in the window's own rectangle translated to its origin — so
  // every rule the face's numerals obey (clear of its neighbours, clear of
  // every mark that is not its own, on a leader when it cannot sit close,
  // dropped rather than drawn overlapping) holds inside the panel too, and
  // the ladder can never walk a badge out through the frame. There is no
  // second pass: a window carries no laid names for a numeral to yield to.
  const insetPlacements = new Map<number, LabelPlacement>();
  const insetPass = cached?.insets ?? [];
  if (cached?.insets) {
    for (const p of cached.insets) insetPlacements.set(Number(p.id), p);
  } else {
    for (const win of windows.values()) {
      const mine = badgeMeta.filter((m) => m.win === win);
      if (!mine.length) continue;
      const [rx, ry, rw, rh] = win.rect;
      const shift = (b: Box): Box => [b[0] - rx, b[1] - ry, b[2] - rx, b[3] - ry];
      const marks = mine.map((m) => shift(m.anchorBox));
      // The window's plan ink (see insetWallObstacles), in the window's own
      // frame like every other obstacle handed to this call.
      const walls: WallObstacle[] = (insetWallObstacles.get(win.id) ?? []).map((w) => ({
        ...w,
        legs: w.legs.map((l) => ({
          p1: [l.p1[0] - rx, l.p1[1] - ry] as [number, number],
          p2: [l.p2[0] - rx, l.p2[1] - ry] as [number, number],
          bbox: shift(l.bbox),
        })),
      }));
      const seats = placeKeyBadges(
        mine.map((m) => ({
          id: String(m.n).padStart(3, '0'),
          anchorBox: shift(m.anchorBox),
          textWidth: 2 * m.r,
          fontSize: 2 * m.r,
          r: m.r,
          ownMarker: drawnMarkBoxes.has(m.id) ? shift(drawnMarkBoxes.get(m.id)!) : undefined,
          ownWalls: walls.filter((w) => w.ownerId === m.id),
        })),
        {
          width: rw,
          height: rh,
          margin: INSET_BADGE_MARGIN,
          markerBoxes: marks,
          placedBoxes: [],
          avoidDiscs: [],
          avoidMarkers: [...marks, ...(insetGlyphBoxes.get(win.id) ?? []).map(shift)],
          avoidWalls: walls,
          avoidWater: [],
          avoidLabelBoxes: [],
        },
      );
      for (const seat of seats) {
        if (seat.violations !== 0) continue;
        const p = seat.placement;
        const b = p.box;
        const placed: LabelPlacement = {
          ...p,
          box: [b[0] + rx, b[1] + ry, b[2] + rx, b[3] + ry],
        };
        insetPlacements.set(Number(p.id), placed);
        insetPass.push(placed);
      }
    }
  }
  for (const [n, p] of insetPlacements) placementByN.set(n, p);
  const unplacedKeyNumerals = badgeMeta.map((m) => m.n).filter((n) => !placementByN.has(n));
  if (!cached) {
    let bucket = badgeSolutionCache.get(plate);
    if (!bucket) {
      bucket = new Map();
      badgeSolutionCache.set(plate, bucket);
    }
    // Bounded, oldest out first (a Map iterates in insertion order). One plate
    // is only ever laid for a handful of distinct place sets.
    while (bucket.size >= BADGE_SOLUTION_CACHE_LIMIT) bucket.delete(bucket.keys().next().value!);
    bucket.set(solutionKey, {
      zoneLetters: placedZoneLetters,
      pass1: [...placementByN1.values()],
      pass2,
      insets: insetPass,
    });
  }
  const badgeParts: string[] = [];
  // A numeral seated inside a window is drawn with its panel, outside the
  // camera group — it is part of that panel, and a panel does not pan.
  const insetBadgeParts: string[] = [];
  const geographicHalo = plate.kind === 'geographic';
  for (const meta of badgeMeta) {
    const best = placementByN.get(meta.n);
    if (!best) continue;
    const into = meta.win ? insetBadgeParts : badgeParts;
    const box = best.box;
    const cx = (box[0] + box[2]) / 2;
    const cy = (box[1] + box[3]) / 2;
    if (best.candidateIndex >= NEAR_CANDIDATE_COUNT) {
      into.push(keyLeaderElement(meta.anchorBox, box, meta.n));
    }
    const aria = `${meta.n}. ${meta.longName}`;
    const idAttr = meta.item.placeId
      ? ` data-place-id="${escapeXml(meta.item.placeId)}"`
      : ` data-layer-id="${escapeXml(meta.item.layerId!)}"`;
    into.push(
      badgeMarkup(String(meta.n), cx, cy, geographicHalo, {
        r: meta.r,
        className: 'plate-key-badge',
        fontSize: NUMERAL_BADGE_FONT,
        textClass: '',
        attrs: `${idAttr} data-key-n="${meta.n}" role="img" aria-label="${escapeXml(aria)}"`,
        title: aria,
      }),
    );
  }

  // Finding 8 (2026-07-28): idPrefix is caller-supplied and lands directly
  // in an SVG element id — sanitize it the same way shield.ts does (see
  // safeIdFragment), rather than interpolating it raw.
  const clipId = `${safeIdFragment(opts.idPrefix)}-clip`;
  // Finding 7 (2026-09-03 review): an inset window's viewport is FITTED to
  // its `insetBBox`, not clamped to it — a layer whose lat/lon geometry runs
  // past that bbox (a wall trace, a route) draws past the panel's own frame,
  // with nothing upstream to stop it. Same id-safety posture as `clipId`
  // above: one clip-path per window, its rect the window's own drawing
  // rectangle, applied to that window's projected copies only.
  const insetClipId = (winId: string) => `${safeIdFragment(opts.idPrefix)}-inset-clip-${safeIdFragment(winId)}`;
  const insetClipDefs = [...windows.values()]
    .map((win) => {
      const [x, y, w, h] = win.rect;
      return `<clipPath id="${insetClipId(win.id)}"><rect x="${round1(x)}" y="${round1(y)}" width="${round1(w)}" height="${round1(h)}"/></clipPath>`;
    })
    .join('');
  const insetContentMarkup = [...windows.values()]
    .map((win) => {
      const parts = insetContentByWindow.get(win.id);
      if (!parts || !parts.length) return '';
      return `<g clip-path="url(#${insetClipId(win.id)})">${parts.join('')}</g>`;
    })
    .join('');
  const ariaLabel = escapeXml(plate.title);
  const featureKeyBlock = featureKeyMarkup(
    keyedGroups,
    width,
    marginRight,
    sceneKey.bottom,
    new Set(unplacedKeyNumerals),
  );

  const svg =
    `<svg viewBox="0 0 ${width} ${height}" width="100%" height="100%" role="img" aria-label="${ariaLabel}" xmlns="http://www.w3.org/2000/svg">` +
    `<defs><clipPath id="${clipId}"><rect x="0" y="0" width="${width}" height="${height}"/></clipPath>` +
    (Object.keys(SOFT_BLUR) as SoftKind[])
      .filter((k) => needsSoft[k])
      .map(
        (k) =>
          `<filter id="${softId(k)}" x="-25%" y="-25%" width="150%" height="150%" ` +
          `filterUnits="objectBoundingBox" color-interpolation-filters="sRGB">` +
          `<feGaussianBlur stdDeviation="${SOFT_BLUR[k]}"/></filter>`,
      )
      .join('') +
    insetClipDefs +
    `${labels.defs}</defs>` +
    `<g clip-path="url(#${clipId})">` +
    // The pannable content only — legend and (below, outside the clip
    // entirely) scale bar/north arrow/hypsometric key/neatline are fixed
    // chrome and must NOT sit inside this group (see PlateOptions.cameraGroup).
    (opts.cameraGroup ? '<g class="plate-camera">' : '') +
    `<rect class="plate-ground" x="0" y="0" width="${width}" height="${height}" fill="${GROUND_FILL_TOKENS[plate.ground ?? 'land']}"/>` +
    layerMarkup.join('') +
    pinMarkupParts.join('') +
    labels.markup +
    badgeParts.join('') +
    placedZoneLetters
      .map((z) => zoneLetterMarkup(z.letter, z.x, z.y, plate.kind === 'geographic'))
      .join('') +
    (opts.cameraGroup ? '</g>' : '') +
    // Margin insets (frame.x >= frameWidth) are furniture: fixed to the
    // sheet, never panned or cropped by the camera, exactly like the legend
    // below. See marginInsetMarkup above.
    marginInsetMarkup.join('') +
    insetContentMarkup +
    insetPinMarkup.join('') +
    insetBadgeParts.join('') +
    furnitureZoneLetters
      .map((z) => zoneLetterMarkup(z.letter, z.x, z.y, plate.kind === 'geographic'))
      .join('') +
    legend.markup +
    sceneKey.markup +
    featureKeyBlock.markup +
    `</g>` +
    // Furniture and frame sit outside the clip and camera. The switch only
    // affects paint. The label and legend passes always use the same boxes.
    (opts.furniture === false
      ? ''
      : (usesLatLon(plate)
          ? scaleBarMarkup(viewport, frameWidth, height)
          : plate.pxPerMetre !== undefined
            ? scaleBarMarkup(viewport, frameWidth, height, { pxPerMetre: plate.pxPerMetre })
            : '') +
        (plate.north ? northArrowMarkup(plate.north, rotationDeg) : '') +
        hypsometricKeyMarkup(plate, width, height)) +
    neatlineMarkup(width, height, frameWidth) +
    `</svg>`;

  // `Object.create(null)` (2026-09-02, Codex finding): a place/layer id is
  // apparatus data reachable from a user-facing query string (`/maps/
  // ?focus=constructor`, `?focus=__proto__` — MapsPage sanitizes to an id
  // charset but never rules out real JS Object property names). A plain
  // `{}` here would let `labelBoxes['constructor']` resolve to
  // Object.prototype.constructor instead of `undefined`, and computeCamera's
  // own `if (!box) continue` doesn't catch a truthy inherited function —
  // it destructures it as an array and throws. A null-prototype object has
  // no inherited properties at all, so every lookup by an unset id is
  // honestly `undefined` for every consumer (computeCamera and PlatePanel's
  // own focusLabelBoxes both read this same value).
  const labelBoxes: Record<string, LabelBox> = Object.create(null);
  for (const { id, box } of labels.boxes) labelBoxes[id] = box;

  return {
    svg,
    viewport,
    features,
    unlocated,
    offCanvas,
    drawnByLayer,
    layerGroupHidden,
    suppressedLabels: labels.suppressed,
    unplacedKeyNumerals,
    labelBoxes,
    frame: [frameWidth, height],
  };
}

// ── Camera ───────────────────────────────────────────────────────────────

// Computes a pure {scale, tx, ty} value that, applied as a CSS transform to
// a group already in plate-pixel space (out = in * scale + [tx, ty]), frames
// the geometry named in `focusIds` inside the canvas. The library never
// touches the DOM — a component applies this as `transform:
// translate(tx,ty) scale(scale)` (note CSS transform order: scale first
// then translate reads right-to-left in `transform`, i.e. the string is
// `translate(${tx}px, ${ty}px) scale(${scale})`).
//
// `focusIds` is matched against TWO id spaces: `plate.layers` (by layer id,
// as before) and `options.places` (by place id — pass the same PlatePlace[]
// given to renderPlate, or a relevant subset; the Chart Room's use case is
// framing an Iliad scene on ITS OWN gazetteer places, which are not layers).
// An id matching neither contributes nothing rather than throwing. A place
// resolves through the same `resolvePlacePosition` honesty rules renderPlate
// uses: no `coords` (geographic) or no `plateAnchors[plate.id]` +
// `positionBasis: "conjectural"` (schematic) means it contributes nothing —
// never an invented position. If NO id resolves to any geometry (including
// the all-ids-unlocated case), this returns the identity camera
// `{scale:1,tx:0,ty:0}`, showing the whole plate rather than a degenerate or
// NaN transform. A focus set that resolves to a single point (or several
// coincident points) is padded by a fixed pixel amount rather than
// `padFraction * 0`, and the final scale is clamped to `options.maxScale`,
// so a lone pin can't zoom toward infinity.
export function computeCamera(
  plate: Plate,
  viewport: Viewport,
  focusIds: string[],
  options: CameraOptions = {},
): Camera {
  const opts = { ...DEFAULT_CAMERA_OPTIONS, ...options };
  const idSet = new Set(focusIds);
  const points: [number, number][] = [];

  for (const layer of plate.layers) {
    if (!idSet.has(layer.id)) continue;
    const geometries: (PlatePoint[] | undefined)[] = [
      layer.path,
      layer.polygon,
      layer.baseline,
      layer.trace,
      ...(layer.rings ?? []),
    ];
    for (const geo of geometries) {
      if (!geo) continue;
      points.push(...projectPoints(plate, geo, viewport));
    }
  }

  // A shown layer-group place sits at its own surveyed coords, on a schematic
  // sheet too — the same rule renderPlate draws it by (see `groupOfPlace`).
  const shownGroupIds = new Set(
    options.showLayerGroups ?? (plate.layerGroups ?? []).filter((g) => g.default !== 'off').map((g) => g.id),
  );
  const groupPlaceIds = new Set(
    (plate.layerGroups ?? []).filter((g) => shownGroupIds.has(g.id)).flatMap((g) => g.placeIds),
  );
  for (const place of opts.places) {
    if (!idSet.has(place.id)) continue;
    const pos = groupPlaceIds.has(place.id)
      ? place.coords
        ? projectPoint(plate, place.coords, viewport)
        : undefined
      : resolvePlacePosition(plate, place, viewport);
    if (pos) points.push(pos);
  }

  // A focus id's rendered label rect, where one exists — its four corners
  // join the bbox so the camera frames the NAME, not just the pin (see
  // CameraOptions.labelBoxes).
  for (const id of focusIds) {
    const box = opts.labelBoxes[id];
    if (!box) continue;
    const [x1, y1, x2, y2] = box;
    points.push([x1, y1], [x2, y1], [x2, y2], [x1, y2]);
  }

  if (points.length === 0) return { scale: 1, tx: 0, ty: 0 };

  const [minX, minY, maxX, maxY] = bboxOf(points);
  const bboxW = Math.max(maxX - minX, 1e-6);
  const bboxH = Math.max(maxY - minY, 1e-6);
  // A focus bbox that collapsed to (near-)zero width/height — one point, or
  // several coincident ones — gets a fixed plate-pixel pad instead of
  // `span * padFraction` (which would itself be ~0): otherwise paddedW/H
  // stays microscopic and `scale` below explodes before the maxScale clamp
  // even has a normal-sized denominator to reason about.
  const DEGENERATE_PAD_PX = 24;
  const padW = bboxW <= 1e-6 ? DEGENERATE_PAD_PX : bboxW * opts.padFraction;
  const padH = bboxH <= 1e-6 ? DEGENERATE_PAD_PX : bboxH * opts.padFraction;
  const paddedW = bboxW + padW * 2;
  const paddedH = bboxH + padH * 2;

  // Never zoom OUT past the whole sheet: a focus bbox bigger than the
  // viewport (padded) would otherwise ask for scale < 1, which the clamp
  // below then cannot satisfy without leaving white on both edges at once.
  const scale = Math.max(1, Math.min(viewport.width / paddedW, viewport.height / paddedH, opts.maxScale));
  const centerX = (minX + maxX) / 2;
  const centerY = (minY + maxY) / 2;
  let tx = viewport.width / 2 - scale * centerX;
  let ty = viewport.height / 2 - scale * centerY;

  // Clamp translation so the camera never pans past the sheet's own edge —
  // the fix for the 45/163 white-overrun cases. At scale >= 1 the scaled
  // sheet is always >= the viewport, so this always has room: tx in
  // [viewport.width - scale*viewport.width, 0], same for ty.
  const minTx = viewport.width - scale * viewport.width;
  const minTy = viewport.height - scale * viewport.height;
  tx = Math.min(0, Math.max(tx, minTx));
  ty = Math.min(0, Math.max(ty, minTy));

  return { scale, tx, ty };
}
