// The timeline's voyage table (John, 2026-12-03): one row per station of
// apparatus/voyage-chronology.json, each with a short "what happens" summary
// and the time the poem states, or a dash where it states none.
import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { voyageStationTime, voyageTimeText, voyageBarPct, type VoyageStationInput } from '@shared/lib/timeline';

const read = (rel: string) => readFileSync(path.resolve(process.cwd(), rel), 'utf-8');
const stations = JSON.parse(read('../apparatus/voyage-chronology.json')).stations as (VoyageStationInput & { summary?: string })[];
const page = read('src/pages/timeline/index.astro');

describe('voyage table data', () => {
  it('every station has a summary of 3 to 7 words', () => {
    expect(stations).toHaveLength(23);
    for (const s of stations) {
      const words = (s.summary ?? '').trim().split(/\s+/).filter(Boolean);
      expect(words.length, s.id).toBeGreaterThanOrEqual(3);
      expect(words.length, s.id).toBeLessThanOrEqual(7);
    }
  });

  it('a station with no stated duration shows a dash; a stated one shows its length', () => {
    for (const s of stations) {
      if (!s.duration && !s.stayDuration) expect(voyageTimeText(s), s.id).toBe('—');
      else expect(voyageTimeText(s), s.id).toMatch(/^(about )?\d+ \w+/);
    }
    expect(stations.filter((s) => voyageTimeText(s) === '—').map((s) => s.id)).toContain('cyclopes-land');
  });

  it('Ogygia reads seven years (Od. 7.259), not the nine days adrift', () => {
    const ogygia = stations.find((s) => s.id === 'ogygia')!;
    expect(voyageTimeText(ogygia)).toBe('7 years');
    expect(voyageStationTime(ogygia)!.cite).toBe('Od. 7.259');
  });

  // Codex review, 2026-12-05: the Ithaca crossing read "1 night" as if stated,
  // under an intro saying times are what the poem states.
  it('a length read off the narrative, not counted in the Greek, says "about"', () => {
    const approx = stations.filter((s) => voyageStationTime(s)?.approximate);
    expect(approx.map((s) => s.id)).toContain('ithaca');
    for (const s of approx) expect(voyageTimeText(s), s.id).toMatch(/^about \d+ \w+/);
    for (const s of stations.filter((x) => voyageStationTime(x) && !voyageStationTime(x)!.approximate)) {
      expect(voyageTimeText(s), s.id).not.toMatch(/^about/);
    }
  });

  it('the raft storm says both nights and days, as the Greek does', () => {
    expect(voyageTimeText(stations.find((s) => s.id === 'raft-storm')!)).toBe('2 nights, 2 days');
  });

  it('bars grow with length and the longest fills the track', () => {
    const night = { value: 1, unit: 'night' as const, greek: null, cite: '' };
    const year = { value: 1, unit: 'year' as const, greek: '', cite: '' };
    const seven = { value: 7, unit: 'years' as const, greek: '', cite: '' };
    expect(voyageBarPct(night, 2555)).toBeLessThan(voyageBarPct(year, 2555));
    expect(voyageBarPct(seven, 2555)).toBe(100);
  });
});

describe('voyage table markup', () => {
  it('renders one row per station with its summary and time', () => {
    expect(page).toMatch(/voyageStations\.map\(\(s\) =>/);
    expect(page).toMatch(/<tr id=\{`voyage-\$\{s\.id\}`\}/);
    expect(page).toMatch(/<summary>\{s\.summary\}<\/summary>/);
    expect(page.match(/voyageTimeText\(s\)/g)?.length).toBe(2);
  });

  // Codex review, 2026-12-05: display:none on the phone's thead took the
  // column names out of the accessibility tree ("7 years", no "Time").
  it('the phone layout hides the column headers from sight only', () => {
    expect(page).not.toMatch(/\.voyage-table thead\s*\{[^}]*display:\s*none/);
    expect(page).toMatch(/\.voyage-table thead\s*\{[^}]*clip-path:\s*inset\(50%\)/);
  });

  it('the old strip and list are gone', () => {
    for (const cls of ['voyage-strip', 'voyage-cell', 'voyage-gap', 'voyage-legend']) expect(page, cls).not.toContain(cls);
  });
});

// Codex review of 2a32f5a73: the intro and the honesty note still counted the
// Ithaca crossing, an approximate span, among the spans the poem states.
describe('voyage prose', () => {
  const text = (cls: string) => {
    const m = page.match(new RegExp(`<p class="[^"]*${cls}[^"]*">([\\s\\S]*?)</p>`));
    expect(m, cls).not.toBeNull();
    return m![1].replace(/\s+/g, ' ');
  };
  it('the intro says what "about" marks', () => {
    expect(text('voyage-intro')).toMatch(/“about” marks a time the story implies but does not count/);
  });
  it('the honesty note does not call the Ithaca crossing stated', () => {
    const note = text('voyage-honesty');
    expect(note).not.toMatch(/stated spans/);
    const stated = note.slice(0, note.indexOf('all stated'));
    expect(stated).not.toMatch(/Ithaca/);
    expect(note).toMatch(/the crossing to Ithaca, about one night/);
  });
});
