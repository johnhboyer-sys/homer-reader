// The enjambment index (/enjambment/): repeated phrases that run across a
// verse end. This is the page's half, small enough to ship to the browser: the
// shape of data/enjambment.json and the list the page shows from it. The site
// build's half, which makes the file, is enjambment-build.ts.
import { greekFold } from './greek-fold';

/** Where one occurrence stands: inside one verse; across a verse end with the
 *  sentence running on; or across one where the sentence ends. */
export type PlaceKind = 'within' | 'runs' | 'stops';
const KINDS: PlaceKind[] = ['within', 'runs', 'stops'];
export const kindCode = (kind: PlaceKind): number => KINDS.indexOf(kind);

/** [book, line, kind] inside a verse. Across a verse end it goes on: where the
 *  phrase starts in its first verse, where it ends in the second (characters),
 *  and the second verse's number where that is not the next one up. */
export type PackedPlace =
  | [book: number, line: number, kind: number]
  | [book: number, line: number, kind: number, from: number, to: number, next?: number];

export interface EnjambmentRow {
  /** The phrase as the phrase index keys it: folded, accents dropped. */
  k: string;
  /** As most often printed where it crosses, " / " at the verse end. */
  t: string;
  /** Every occurrence, by work, in the order of the poem. */
  p: Record<string, PackedPlace[]>;
}

export interface EnjambmentTotals {
  /** Every repeated phrase the phrase index holds, as written. */
  phrases: number;
  /** Those that cross a verse end at least once. */
  crossing: number;
}

export interface EnjambmentData { totals: EnjambmentTotals; rows: EnjambmentRow[] }

/** The verses the crossings stand in: work → "book.line" → the printed verse. */
export type EnjambmentVerses = Record<string, Record<string, string>>;

export interface Place {
  work: string;
  book: number;
  line: number;
  kind: PlaceKind;
  /** Set only where the phrase crosses. */
  next?: number;
  from?: number;
  to?: number;
}

/** Which crossings count: those where the sentence runs on, or all. */
export type Ends = 'runs' | 'any';
export type Sort = 'share' | 'across' | 'total' | 'alphabetical';

export interface View {
  /** A work id, or '' for both poems. */
  poem: string;
  /** Lowest number of occurrences, in the poem chosen. */
  minimum: number;
  ends: Ends;
  sort: Sort;
  query: string;
}

export const DEFAULT_VIEW: View = { poem: '', minimum: 5, ends: 'runs', sort: 'share', query: '' };

export interface ViewRow {
  row: EnjambmentRow;
  total: number;
  within: number;
  /** Crossings of the kind the view counts. */
  across: number;
  share: number;
}

/** A row's occurrences, in one poem or both. */
export function placesOf(row: EnjambmentRow, poem: string): Place[] {
  return Object.entries(row.p)
    .filter(([work]) => !poem || work === poem)
    .flatMap(([work, places]) => places.map(([book, line, kind, from, to, next]): Place => {
      const place: Place = { work, book, line, kind: KINDS[kind] };
      return place.kind === 'within' ? place : { ...place, from, to, next: next ?? line + 1 };
    }));
}

export const acrossOf = (places: Place[], ends: Ends): Place[] =>
  places.filter((p) => p.kind === 'runs' || (ends === 'any' && p.kind === 'stops'));

/** The list for one view. Every number is counted from the places the row
 *  opens to, never carried beside them, so a count cannot say more than the
 *  page shows. */
export function viewRows(rows: EnjambmentRow[], view: View): ViewRow[] {
  const words = view.query.trim().split(/\s+/).map(greekFold).filter(Boolean).join(' ');
  const out: ViewRow[] = [];
  for (const row of rows) {
    // The query starts at a word's first letter: " te kai kwn" holds " te ka".
    if (words && !` ${row.k}`.includes(` ${words}`)) continue;
    const places = placesOf(row, view.poem);
    if (places.length < view.minimum) continue;
    const across = acrossOf(places, view.ends).length;
    if (!across) continue;
    out.push({
      row, across,
      total: places.length,
      within: places.filter((p) => p.kind === 'within').length,
      share: across / places.length,
    });
  }
  const byKey = (a: ViewRow, b: ViewRow) => (a.row.k < b.row.k ? -1 : a.row.k > b.row.k ? 1 : 0);
  const order: Record<Sort, (a: ViewRow, b: ViewRow) => number> = {
    share: (a, b) => b.share - a.share || b.across - a.across || byKey(a, b),
    across: (a, b) => b.across - a.across || b.share - a.share || byKey(a, b),
    total: (a, b) => b.total - a.total || b.share - a.share || byKey(a, b),
    alphabetical: byKey,
  };
  return out.sort(order[view.sort]);
}

/** A share as a whole percentage; 100% only where every one crosses. */
export function shareLabel(share: number): string {
  if (share === 1) return '100%';
  const n = Math.min(99, Math.round(share * 100));
  return n < 1 ? '<1%' : `${n}%`;
}
