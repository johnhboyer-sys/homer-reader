// Makes the enjambment index at site build, from what the pipeline already
// ships: the phrase index's occurrences (ngrams/form/occ), each work's word
// numbers (search/offsets.json) and its verses (book-NN.json). The pages and
// data files that serve it are app/src/pages/enjambment/ and
// app/src/pages/data/enjambment*.json.ts.
import type { GreekLine } from './data';
import {
  kindCode, type EnjambmentData, type EnjambmentRow, type EnjambmentVerses, type PackedPlace,
} from './enjambment';
import { lineStarts, offsetRef, unitRange, type Offsets } from './search';

/** One work: its word numbers, and each book's verses in the same order. */
export interface WorkText { offsets: Offsets; books: GreekLine[][] }

// A full stop, a raised dot or a question mark, in either code point each has.
// A comma or a dash is a pause inside the sentence.
const STOP = /[.\u00b7\u0387;\u037e]/;

/** The verse a word stands in: its first word's number, the next verse's, and
 *  the verse itself. */
function verseFinder(work: string, { offsets, books }: WorkText) {
  const starts = lineStarts(offsets);
  const lines = books.flat();
  const counts = offsets.segments.flatMap((s) => s.line_runs.map(([n, count]) => `${n}:${count}`));
  if (counts.length !== lines.length || lines.some((l, i) => `${l.n}:${l.tokens.length}` !== counts[i])) {
    throw new Error(`enjambment: the books of ${work} do not fit its search/offsets.json`);
  }
  const byStart = new Map(starts.map((start, i) => [start, lines[i]]));
  return (at: number) => {
    const [start, end] = unitRange(starts, at, offsets.token_count);
    return { start, end, line: byStart.get(start)! };
  };
}

export function buildEnjambment(
  occurrences: Iterable<[phrase: string, byWork: Record<string, number[]>]>,
  texts: Record<string, WorkText>,
): { data: EnjambmentData; verses: EnjambmentVerses } {
  const finders = Object.fromEntries(Object.entries(texts).map(([w, t]) => [w, verseFinder(w, t)]));
  const verses: EnjambmentVerses = Object.fromEntries(Object.keys(texts).map((w) => [w, {}]));
  let phrases = 0;
  let crossing = 0;
  // Phrases that stand at the same places, gathered: `first` is where each
  // starts, to choose between two of one length.
  const byPlaces = new Map<string, { row: EnjambmentRow; length: number; first: number }>();

  for (const [phrase, byWork] of occurrences) {
    phrases++;
    const length = phrase.split(' ').length;
    const p: Record<string, PackedPlace[]> = {};
    const printed = new Map<string, number>();
    let first = -1;
    for (const work of Object.keys(texts)) {
      if (!byWork[work]) continue;
      let at = 0;
      p[work] = byWork[work].map((delta): PackedPlace => {
        at += delta;                       // delta-encoded after the first
        if (first < 0) first = at;
        const last = at + length - 1;
        const verse = finders[work](at);
        const { book, line } = offsetRef(texts[work].offsets, at)!;
        if (last < verse.end) return [book, line, kindCode('within')];
        const next = finders[work](last);
        if (next.start !== verse.end) throw new Error(`enjambment: "${phrase}" runs over two verse ends at ${work} ${book}.${line}`);
        const head = verse.line.tokens.slice(at - verse.start);
        const tail = next.line.tokens.slice(0, last - next.start + 1);
        const text = `${head.map((t) => t.t).join(' ')} / ${tail.map((t) => t.t).join(' ')}`;
        printed.set(text, (printed.get(text) ?? 0) + 1);
        const end = head[head.length - 1];
        const stops = STOP.test(verse.line.text.slice(end.o + end.t.length));
        const lastWord = tail[tail.length - 1];
        const place: PackedPlace = [book, line, kindCode(stops ? 'stops' : 'runs'), head[0].o, lastWord.o + lastWord.t.length];
        if (next.line.n !== line + 1) place.push(next.line.n);
        verses[work][`${book}.${line}`] = verse.line.text;
        verses[work][`${book}.${next.line.n}`] = next.line.text;
        return place;
      });
    }
    if (!printed.size) continue;
    crossing++;
    const t = [...printed].reduce((best, x) => (x[1] > best[1] ? x : best))[0];
    // One repeated passage gives several phrases that cross at the same verse
    // ends and stand nowhere else. The longest stands for them all, and of two
    // as long the one that starts sooner.
    const places = JSON.stringify(Object.entries(p).map(([w, list]) => [w, list.map((x) => x.slice(0, 3))]));
    const held = byPlaces.get(places);
    if (!held || length > held.length || (length === held.length && first < held.first)) {
      byPlaces.set(places, { row: { k: phrase, t, p }, length, first });
    }
  }
  const rows = [...byPlaces.values()].map((x) => x.row).sort((a, b) => (a.k < b.k ? -1 : 1));
  return { data: { totals: { phrases, crossing }, rows }, verses };
}
