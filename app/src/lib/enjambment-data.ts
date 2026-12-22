// The enjambment index over the built corpus, worked out once per site build
// for the page (its first screen) and the two data files it reads.
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { publicDir } from 'astro:config/server';
import { WORKS } from '@shared/lib/works';
import { buildEnjambment, type WorkText } from '@shared/lib/enjambment-build';

const dataDir = fileURLToPath(new URL('data/', publicDir));
const readJson = (path: string) => JSON.parse(readFileSync(`${dataDir}${path}`, 'utf-8'));
const filesIn = (path: string, name: RegExp) => readdirSync(`${dataDir}${path}`).filter((f) => name.test(f)).sort();

function* occurrences(): Generator<[string, Record<string, number[]>]> {
  for (const file of filesIn('ngrams/form/occ', /\.json$/)) yield* Object.entries<Record<string, number[]>>(readJson(`ngrams/form/occ/${file}`));
}

function make() {
  const texts: Record<string, WorkText> = {};
  for (const { id } of WORKS) {
    texts[id] = {
      offsets: readJson(`${id}/search/offsets.json`),
      books: filesIn(id, /^book-\d+\.json$/).flatMap((f) => readJson(`${id}/${f}`).segments.map((s: { greek: unknown }) => s.greek)),
    };
  }
  const built = buildEnjambment(occurrences(), texts);
  // A page with no rows would read as a finding about Homer: fail the build.
  if (!built.data.rows.length) throw new Error('enjambment: no phrase crosses a verse end; is the phrase index built?');
  return built;
}

let made: ReturnType<typeof make> | null = null;
/** Kept for a build; made afresh on the dev server, where the data may change. */
export const enjambment = () => (import.meta.env.DEV ? make() : (made ??= make()));
