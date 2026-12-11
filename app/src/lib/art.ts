// The Flaxman plates, one to a book (apparatus/art.json), as the art pages
// (/art/) and the reader's book head read them. Build-time only: paths are
// from app/, where astro and vitest run.
import { existsSync, readFileSync } from 'node:fs';
import { formatLocValue } from '@shared/lib/citation';
import { workPath } from '@shared/lib/works';

export interface Plate {
  work: 'iliad' | 'odyssey';
  book: number;
  file: string;
  title: string;      // as printed on the 1805 sheet
  plateNo: number;
  engraver: string;
  caption: string;
  linesApprox: string; // "3.421–427", book.line
}

export interface ArtData {
  status: 'draft' | 'reviewed';
  edition: string;
  credit: string;
  plates: Plate[];
}

export const POEMS = { iliad: 'Iliad', odyssey: 'Odyssey' } as const;

export const readArt = (): ArtData => JSON.parse(readFileSync('../apparatus/art.json', 'utf-8')) as ArtData;

/** The file stem every image of a plate is named by: "iliad-book-01". */
export const plateStem = (plate: Plate) => plate.file.replace(/\.png$/, '');

export const artSlug = (work: string, book: number) => `${work}-${book}`;

/** Base-relative address of a plate's page (caller prepends BASE_URL). */
export const artPath = (work: string, book: number) => `/art/${artSlug(work, book)}/`;

/** The grid: each poem's plates, by book. */
export function artSections(art: ArtData) {
  return (['iliad', 'odyssey'] as const).map((work) => ({
    work,
    name: POEMS[work],
    plates: art.plates.filter((p) => p.work === work).sort((a, b) => a.book - b.book),
  }));
}

/** One page to a plate, each with its neighbours in the grid's order. */
export function platePages(art: ArtData) {
  const plates = artSections(art).flatMap((s) => s.plates);
  return plates.map((plate, i) => ({
    params: { plate: artSlug(plate.work, plate.book) },
    props: { plate, prev: plates[i - 1], next: plates[i + 1], status: art.status },
  }));
}

/** The reader at the first line the plate shows. The book is the line's own:
    two plates stand at one book and show a scene from the next one over. */
export function readerPath(plate: Plate): string {
  const [book, line] = plate.linesApprox.split('–')[0].split('.').map(Number);
  return `${workPath(plate.work, book)}?loc=${formatLocValue(plate.work, String(book), line)}`;
}

/** The images a plate page and the grid use, as paths under app/public. */
export function plateImages(plate: Plate) {
  const stem = plateStem(plate);
  const phone = `art/solid/${stem}-phone.webp`;
  return {
    sheet: `art/sheets/${stem}.webp`,
    full: `art/sheets/${stem}.png`,
    cut: `art/solid/${stem}.webp`,
    cutSmall: `art/solid/${stem}-480.webp`,
    // A few plates have their own line weight for phones.
    cutPhone: existsSync(`public/${phone}`) ? phone : undefined,
  };
}

/** Width and height of a lossy WebP file, from its header. */
export function webpSize(path: string): { width: number; height: number } {
  const head = readFileSync(path).subarray(0, 30);
  if (head.toString('ascii', 12, 16) !== 'VP8 ') throw new Error(`not a lossy WebP: ${path}`);
  return { width: head.readUInt16LE(26) & 0x3fff, height: head.readUInt16LE(28) & 0x3fff };
}
