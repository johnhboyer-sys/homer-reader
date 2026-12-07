// The home page's calendar sample: the Iliad's days as a strip of cells, read
// from each book's own `apparatus.day` ("1-21", "22", ...).

/** No reckoning of either poem runs past this; a longer range is bad data. */
const MAX_DAY = 1000;

/** Days a book's `day` field covers, e.g. "22-23" -> [22, 23]; none if it does not parse. */
export function dayRange(day: unknown): [number, number] | null {
  if (typeof day !== 'string') return null;
  const m = /^(\d{1,4})(?:-(\d{1,4}))?$/.exec(day.trim());
  if (!m) return null;
  const a = Number(m[1]);
  const b = m[2] ? Number(m[2]) : a;
  return a >= 1 && b >= a && b <= MAX_DAY ? [a, b] : null;
}

export interface DayStrip {
  /** Days in the poem: the last day any book reaches. */
  total: number;
  /** One cell per day, 1..total: set in Book 1, or narrated in some book at all. */
  cells: { book1: boolean; told: boolean }[];
  /** Book 1's first and last day. */
  book1: [number, number];
  /** First and last day of Books 2-22. */
  middle: [number, number];
}

/** `days[i]` is Book i+1's `apparatus.day`. Null if Book 1 or Books 2-22 have no days. */
export function dayStrip(days: unknown[]): DayStrip | null {
  const ranges = days.map(dayRange);
  const total = Math.max(0, ...ranges.map((r) => (r ? r[1] : 0)));
  const b1 = ranges[0];
  const middle = ranges.slice(1, 22).filter((r): r is [number, number] => r !== null);
  if (!b1 || !middle.length || !total) return null;
  const cells = Array.from({ length: total }, (_, i) => {
    const d = i + 1;
    return { book1: d >= b1[0] && d <= b1[1], told: ranges.some((r) => r !== null && d >= r[0] && d <= r[1]) };
  });
  const first = Math.min(...middle.map((r) => r[0]));
  const last = Math.max(...middle.map((r) => r[1]));
  return { total, cells, book1: b1, middle: [first, last] };
}
