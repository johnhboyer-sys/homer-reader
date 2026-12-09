// The Start Here page's content that is data rather than prose: the four
// paths in (John, 2026-12-08: layout A with B's paths) and the table of the
// texts. Paths are site-relative, without the base; the page adds it.
import { workPath, searchableTranslations, type Work } from '@shared/lib/works';

export interface Stop { title: string; gloss: string; path: string }
export interface ReaderPath { who: string; why: string; stops: Stop[] }

export const PATHS: ReaderPath[] = [
  {
    who: 'New to Homer',
    why: 'You want the story first.',
    stops: [
      { title: 'Odysseus and the Cyclops', gloss: 'Odyssey 9 in Reading Mode: one column, scene by scene', path: `${workPath('odyssey', 9)}?mode=reading` },
      { title: 'Meet the people', gloss: 'Characters: who is who, and on which side', path: '/characters/' },
      { title: 'See where it happens', gloss: 'The maps of the voyage and the plain of Troy', path: '/maps/' },
      { title: 'Then begin the Iliad', gloss: 'Book 1: the quarrel of Achilles and Agamemnon', path: `${workPath('iliad', 1)}?mode=reading` },
    ],
  },
  {
    who: 'Reading the Greek',
    why: 'You have some Greek, or are learning it.',
    stops: [
      { title: 'Iliad 1 in Scholar view', gloss: 'The Greek beside the English', path: `${workPath('iliad', 1)}?mode=scholar&view=both` },
      { title: 'Try word lookup in Iliad 1', gloss: 'Click a Greek word for its grammar, then LSJ or Cunliffe', path: `${workPath('iliad', 1)}?mode=scholar&view=both&loc=1.1` },
      { title: 'Learn a book’s words first', gloss: 'Vocabulary lists by book and frequency', path: '/vocabulary/' },
      { title: 'Learn the formulas', gloss: 'Epithets and set phrases, with every place they stand', path: '/formulas/' },
    ],
  },
  {
    who: 'Teaching or studying',
    why: 'You need to cite, compare and find.',
    stops: [
      { title: 'Search both poems', gloss: 'Greek and English, counted by scene', path: '/search' },
      { title: 'The Advanced search guide', gloss: 'How to find every form of a word, wildcards, grammar, speeches', path: '/advanced' },
      { title: 'Trace the repetitions', gloss: 'Lines and passages that recur, side by side', path: '/repetitions/' },
      { title: 'Check the texts', gloss: 'Every edition and translation, with its licence', path: '/attribution' },
    ],
  },
  {
    who: 'Maps and history',
    why: 'You want the world of the poems.',
    stops: [
      { title: 'Open the Atlas', gloss: 'The places of the poems, graded by certainty', path: '/maps/' },
      { title: 'The Catalogue of Ships', gloss: 'Iliad 2’s roll of the Greek forces, on the map', path: '/maps/?map=ships' },
      { title: 'The timeline', gloss: 'Each poem’s days, counted book by book', path: '/timeline/' },
      { title: 'The genealogies', gloss: 'The houses of Troy and of the Greek kings', path: '/genealogies/' },
    ],
  },
];

/** The Greek editions new in the 2026-12-08 release, marked on the page. */
export const NEW_EDITIONS: Record<string, string> = { iliad: 'murray-loeb', odyssey: 'von-der-muehll' };

export interface TextsRow {
  work: string;
  greek: { label: string; isNew: boolean }[];
  english: { name: string; year: string }[];
}

/** One row of the texts table: the work's Greek editions and its public translations. */
export function textsRow(work: Work): TextsRow {
  const greek = work.greekEditions?.length
    ? work.greekEditions.map((e) => ({ label: e.short, isNew: NEW_EDITIONS[work.id] === e.id }))
    : [{ label: work.greekLabel ?? work.greekSource.short, isNew: false }];
  const english = searchableTranslations(work).map((t) => ({
    name: t.id === 'kosmos' ? 'Kosmos Society revision of Butler' : t.short,
    year: t.year ?? '',
  }));
  return { work: work.title, greek, english };
}

// ── The tour's first picture: Il. 1.1-2 and the start of the English ──

interface SampleBook { segments: { greek: { n: number | string; text: string }[]; english?: { text?: string } }[] }

/** Cut text at a word boundary at or before `max` characters, with an ellipsis; a hard cut when no space falls before it. */
export function clip(text: string, max: number): string {
  if (text.length <= max) return text;
  const at = text.lastIndexOf(' ', max);
  return (at > 0 ? text.slice(0, at) : text.slice(0, max)).replace(/[,;:\s]+$/, '') + '…';
}

/**
 * Lines 1 and 2 of a book wherever they fall among its segments, and the
 * English of the segment that holds line 1 (footnote markers removed,
 * clipped). Null when either line is missing, so the page leaves the
 * picture out rather than failing the build.
 */
export function openingSample(book: SampleBook, max = 120): { lines: { n: string; text: string }[]; english: string | null } | null {
  const lines: { n: string; text: string }[] = [];
  let english: string | null = null;
  for (const seg of book.segments ?? []) {
    for (const g of seg.greek ?? []) {
      if (String(g.n) === '1' || String(g.n) === '2') {
        if (String(g.n) === '1') {
          const en = (seg.english?.text ?? '').replace(/\[\^[^\]]*\]/g, '').trim();
          english = en ? clip(en, max) : null;
        }
        lines.push({ n: String(g.n), text: g.text });
      }
    }
  }
  lines.sort((a, b) => Number(a.n) - Number(b.n));
  return lines.length === 2 && lines[0].n === '1' ? { lines, english } : null;
}

/** A line's first word and the rest of it (the rest empty for a one-word line). */
export function splitFirstWord(text: string): [string, string] {
  const at = text.indexOf(' ');
  return at < 0 ? [text, ''] : [text.slice(0, at), text.slice(at)];
}
