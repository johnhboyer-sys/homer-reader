import { copyFileSync, existsSync, lstatSync, mkdirSync, readdirSync, rmSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const MANIFESTS = join(ROOT, 'manifests');

// uv is not installed on this machine (post-wipe); the pipeline runs from its
// checked-out venv. Override with HOMER_PY if the interpreter lives elsewhere.
const PY = process.env.HOMER_PY ?? join(dirname(fileURLToPath(import.meta.url)), '..', 'pipeline', '.venv', 'bin', 'python');

function run(command, args, options = {}) {
  const result = spawnSync(command, args, {
    cwd: options.cwd ?? ROOT,
    env: { ...process.env, ...(options.env ?? {}) },
    stdio: 'inherit',
  });
  if (result.error) throw result.error;
  if (result.status !== 0) {
    throw new Error(`${command} ${args.join(' ')} failed with status ${result.status}`);
  }
}

function dataDirProblem(path) {
  try {
    const stat = lstatSync(path);
    if (stat.isSymbolicLink()) {
      return existsSync(path) ? null : 'data not built yet: build/dist is a dangling symlink';
    }
    if (!stat.isDirectory()) {
      return 'data not built yet: build/dist exists but is not a directory';
    }
  } catch (error) {
    if (error?.code === 'ENOENT') {
      return 'data not built yet: build/dist does not exist';
    }
    throw error;
  }
  return null;
}

const works = readdirSync(MANIFESTS)
  .filter((name) => name.endsWith('.yaml') && !name.endsWith('-public.yaml'))
  .map((name) => name.slice(0, -'.yaml'.length))
  .sort((a, b) => a.localeCompare(b));

const publicWorks = new Set(
  readdirSync(MANIFESTS)
    .filter((name) => name.endsWith('-public.yaml'))
    .map((name) => name.slice(0, -'-public.yaml'.length)),
);

// The build's two inputs from outside the repo, checked once by checksum: a
// build made with another Morpheus table or another LSJ must not pass for this
// one. The Iliad's Greek is corpus/greek/Iliad.tsv and the Odyssey's is in
// sources/perseus/; stage 1 never runs Diogenes (HANDOFF-PORTABILITY.md).
// First, before anything is cleaned: a failed check leaves the last build.
console.log('Checking the Morpheus table and the LSJ against their pins');
run(PY, ['-m', 'homer_pipeline.inputs', 'check'], {
  cwd: join(ROOT, 'pipeline'),
});

console.log('\nCleaning generated public build output');
rmSync(join(ROOT, 'build', 'dist'), { recursive: true, force: true });
rmSync(join(ROOT, 'build', 'scene-pages'), { recursive: true, force: true });
rmSync(join(ROOT, 'app', 'dist'), { recursive: true, force: true });

for (const work of works) {
  const manifest = publicWorks.has(work) ? `${work}-public.yaml` : `${work}.yaml`;
  console.log(`\nBuilding ${work} from manifests/${manifest}`);
  run(PY, ['-m', 'homer_pipeline', 'all', '--work', work, '--public'], {
    cwd: join(ROOT, 'pipeline'),
  });
}

// The vocab lists' stoplist pools every work's books (apparatus_vocab.py),
// but each 'all' above ran its vocab stage before the later works existed in
// the freshly cleaned build/dist, so the first work's lists were pooled over
// itself alone. Re-run it for every work now that all are built; preflight
// checks the result (_validate_vocab_pooled).
console.log('\nRe-running the vocab lists over every built work');
for (const work of works) {
  run(PY, ['-m', 'homer_pipeline', 'vocab', '--work', work, '--public'], {
    cwd: join(ROOT, 'pipeline'),
  });
}

// Stage 8 is the one corpus-wide stage: it merges every work's token stream
// from build/ngrams into the shared phrase browser. It takes no --work and so
// is not part of 'all', and its output lives under build/dist, which this
// script just cleaned — without this call a full rebuild emits a site whose
// /phrases pages have no data behind them.
console.log('\nBuilding the corpus-wide phrase index');
run(PY, ['-m', 'homer_pipeline', 'stage8'], {
  cwd: join(ROOT, 'pipeline'),
});

const dataDir = join(ROOT, 'build', 'dist');
const dataProblem = dataDirProblem(dataDir);
if (dataProblem) {
  console.error(dataProblem);
  process.exit(1);
}

// DICES speech-span apparatus (docs/APPARATUS-SCHEMAS.md's speeches.json,
// computed by pipeline/homer_pipeline/apparatus_speeches.py into
// apparatus/speeches/<work>.json — a source-of-truth file, not a stage7 emit
// target) + the whole-corpus cast list it labels speakers/addressees against.
// Plain copies: shared/lib/speeches.ts does all classification/label logic
// client-side, so no transform is needed here. Lazily fetched by the reader
// only once a reader turns the Speeches toggle on (off by default).
console.log('\nCopying DICES speech-span apparatus into the public data root');
const APPARATUS = join(ROOT, 'apparatus');
for (const work of works) {
  // The manifest is Iliad.yaml; the apparatus file and the data folder are
  // iliad. A Mac's disk ignores the case; Linux does not, and the copy would
  // find nothing (CI's first full build, 2026-11-23).
  const id = work.toLowerCase();
  const src = join(APPARATUS, 'speeches', `${id}.json`);
  if (existsSync(src)) copyFileSync(src, join(dataDir, id, 'speeches.json'));
}
const charactersSrc = join(APPARATUS, 'characters.json');
if (existsSync(charactersSrc)) copyFileSync(charactersSrc, join(dataDir, 'characters.json'));

// Landmark-style scene-map apparatus: apparatus/places.json (the gazetteer)
// and apparatus/journeys.json (the nostoi legs), copied into the public data
// root so the reader can fetch them at runtime — same plain-copy,
// present-only treatment as characters.json above (see
// shared/lib/data.ts's fetchPlaces/fetchJourneys, consumed by
// shared/lib/scene-place.ts to resolve Reading Mode's per-scene figure
// plate). The vendored Mediterranean coastline SVG source
// (sources/naturalearth/mediterranean-coastline.json, ~35KB, used by the
// same plate's map) is copied alongside for the identical reason: it must
// reach the client via a runtime fetch through the data root, never a
// static import that would ship it in the page bundle for Scholar-only
// readers (see shared/lib/data.ts's fetchCoastline).
const placesSrc = join(APPARATUS, 'places.json');
if (existsSync(placesSrc)) copyFileSync(placesSrc, join(dataDir, 'places.json'));
const journeysSrc = join(APPARATUS, 'journeys.json');
if (existsSync(journeysSrc)) copyFileSync(journeysSrc, join(dataDir, 'journeys.json'));
const coastlineSrc = join(ROOT, 'sources', 'naturalearth', 'mediterranean-coastline.json');
if (existsSync(coastlineSrc)) copyFileSync(coastlineSrc, join(dataDir, 'coastline.json'));

// Illustrated map "plates" (apparatus/plates/<id>.json — hand-drawn Landmark-
// style geometry validated by pipeline/homer_pipeline/apparatus_places.py,
// e.g. the Trojan plain), copied whole into the public data root — same
// plain-copy, present-only treatment as places.json/journeys.json above (see
// shared/lib/data.ts's fetchPlate). Rendering the geometry into SVG is a
// later phase; this is only the data plumbing.
const platesSrcDir = join(APPARATUS, 'plates');
if (existsSync(platesSrcDir)) {
  const platesDistDir = join(dataDir, 'plates');
  mkdirSync(platesDistDir, { recursive: true });
  for (const file of readdirSync(platesSrcDir)) {
    if (file.endsWith('.json')) copyFileSync(join(platesSrcDir, file), join(platesDistDir, file));
  }
}

// David Chamberlain's recitation-audio coverage manifest (feature #19,
// "Hear this passage"): one whole-corpus file, same plain-copy treatment as
// characters.json above. Optional apparatus — copied only if present, and its
// absence never fails preflight (Odyssey 8-24 have no audio at all, which is
// normal, not a defect).
const audioSrc = join(APPARATUS, 'audio', 'manifest.json');
if (existsSync(audioSrc)) copyFileSync(audioSrc, join(dataDir, 'audio.json'));

// Turn-align each alternate public-domain translation onto its work's reference
// turnFlow, injecting alt[<id>] into the emitted book JSON (build/dist is what
// the app reads). Runs after every work is built so the reference exists. Each
// alternate translation declares itself with a sources/<dir>/align.json config.
const SOURCES = join(ROOT, 'sources');
const alignConfigs = existsSync(SOURCES)
  ? readdirSync(SOURCES)
      .map((dir) => join(SOURCES, dir, 'align.json'))
      .filter((p) => existsSync(p))
      .sort((a, b) => a.localeCompare(b))
  : [];
if (alignConfigs.length) {
  console.log('\nTurn-aligning alternate translations');
  for (const cfg of alignConfigs) {
    run(PY, ['-m', 'homer_pipeline.align_turns', '--config', cfg], {
      cwd: join(ROOT, 'pipeline'),
    });
  }
}

// The search counts English hits by scene, in the scene whose Reading Mode
// page shows the word (docs/search-port/PLAN.md). The pages come from the
// reader's own paging code, so they are worked out in Node, over the finished
// books and the speeches copied above; the pipeline then turns them into
// word numbers with the search index's own word split (eng-chapters.json).
console.log('\nPaging each translation by scene for the search');
const scenePages = join(ROOT, 'build', 'scene-pages');
run('node', ['--experimental-strip-types', join(ROOT, 'app', 'scripts', 'build-scene-pages.mjs'), dataDir, scenePages]);
run(PY, ['-m', 'homer_pipeline.search_scenes', dataDir, scenePages], {
  cwd: join(ROOT, 'pipeline'),
});

console.log('\nRunning corpus preflight validation');
run(PY, ['-m', 'homer_pipeline.preflight', dataDir, MANIFESTS], {
  cwd: join(ROOT, 'pipeline'),
});

// Safety gate for the shared (de-duplicated) LSJ dictionary: fail the build if
// any LSJ key referenced by any work's analyses.json is missing from the shared
// build/dist/lsj shards (which would make a word popup silently show no entry).
console.log('\nVerifying shared LSJ dictionary covers every referenced key');
run(PY, ['-m', 'homer_pipeline.verify_shared_lsj'], {
  cwd: join(ROOT, 'pipeline'),
});

// Same gate, Cunliffe's shared dictionary.
console.log('\nVerifying shared Cunliffe dictionary covers every referenced key');
run(PY, ['-m', 'homer_pipeline.verify_shared_cunliffe'], {
  cwd: join(ROOT, 'pipeline'),
});

if (!existsSync(join(ROOT, 'app', 'node_modules'))) {
  console.log('\nInstalling app dependencies');
  run('npm', ['ci'], { cwd: join(ROOT, 'app') });
}

// Private (copyright-encumbered) translations are hidden by default; a
// production build only carries them if PUBLIC_SHOW_PRIVATE=1. Force it off here
// so the public deploy can never leak them — even if the caller's shell happens
// to have that var set. (See SHOW_PRIVATE in app/src/lib/works.ts.)
console.log('\nBuilding Astro app (private translations hidden)');
run('npm', ['run', 'build'], {
  cwd: join(ROOT, 'app'),
  env: { PUBLIC_SHOW_PRIVATE: '0' },
});

// Deploy gate: every internal href, fragment anchor, Bekker deep link, and
// lemma page in the emitted site must resolve. CI's `site` job runs it too,
// on every pull request.
console.log('\nChecking link integrity of the built site');
run('node', [join(ROOT, 'scripts', 'check-links.mjs'), join(ROOT, 'app', 'dist')]);
