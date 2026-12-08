import { afterEach, describe, expect, it, vi } from 'vitest';
import { changeEdition, fitsState, editionParam, loadEdition, ownEdition, referenceEdition, type EditionState } from '../lib/edition-state';
import type { Work } from '../lib/works';

// The Iliad as a PUBLIC_EDITIONS build carries it: Allen's text (reference)
// and Murray's readings, paired with Murray's English. A fixture, so these
// rules are tested apart from the build flag (tested at the bottom).
const iliad: Work = {
  id: 'iliad', title: 'Iliad', abbr: 'Il.', author: 'Homer', books: 24, bookLabels: [],
  greekEdition: 'Allen', greekSource: { short: 'Allen 1931', full: 'Allen full.', licence: 'TLG' },
  greekEditions: [
    { id: 'allen', short: 'Allen 1931', full: 'Allen full.', path: '', editor: 'Allen', year: '1931' },
    { id: 'murray-loeb', short: 'Murray 1924–25', full: 'Murray readings.', path: 'ed/murray-loeb/', pairs: ['murray'],
      cite: (b) => (b <= 12 ? 'Murray 1924' : 'Murray 1925'), editor: 'Murray', year: '1924–25' },
  ],
  translations: [
    { id: 'murray', name: 'Murray', short: 'Murray', slot: 'english' },
    { id: 'butler', name: 'Butler', short: 'Butler', slot: 'ross' },
    { id: 'pope', name: 'Pope', short: 'Pope', slot: 'third' },
    { id: 'kosmos', name: 'Kosmos', short: 'Kosmos', slot: 'overlay' },
  ],
  blurb: '',
};
const plain: Work = { ...iliad, id: 'odyssey', greekEditions: undefined };
// The Odyssey: Murray's text (reference) and von der Mühll's, which no
// translation follows but any may stand beside when chosen (John, 2026-12-07).
const odyssey: Work = {
  ...iliad, id: 'odyssey',
  greekEditions: [
    { id: 'murray-loeb', short: 'Murray 1919', full: 'Murray.', path: '', editor: 'Murray', year: '1919' },
    { id: 'von-der-muehll', short: 'von der Mühll 1962', full: 'vdM.', path: 'ed/von-der-muehll/',
      editor: 'von der Mühll', year: '1962', besideAny: true },
  ],
};

describe('ownEdition / referenceEdition', () => {
  it('pairs Murray with his readings and every other translation with Allen', () => {
    expect(referenceEdition(iliad)).toBe('allen');
    expect(ownEdition(iliad, 'murray')).toBe('murray-loeb');
    for (const t of ['butler', 'pope', 'kosmos']) expect(ownEdition(iliad, t)).toBe('allen');
  });
});

describe('loadEdition', () => {
  it('takes the translation’s own edition when the URL names none', () => {
    expect(loadEdition(iliad, { trans: 'murray', view: 'both' })).toEqual({ ed: 'murray-loeb', trans: 'murray' });
    expect(loadEdition(iliad, { trans: 'butler', view: 'both', ed: null })).toEqual({ ed: 'allen', trans: 'butler' });
  });
  it('lets the reference stand beside Murray when linked', () => {
    expect(loadEdition(iliad, { trans: 'murray', view: 'both', ed: 'allen' })).toEqual({ ed: 'allen', trans: 'murray' });
  });
  it('brings Murray’s English with a link to his readings (the link wins)', () => {
    expect(loadEdition(iliad, { trans: 'butler', view: 'both', ed: 'murray-loeb' })).toEqual({ ed: 'murray-loeb', trans: 'murray' });
    expect(loadEdition(iliad, { trans: 'pope', view: 'english', ed: 'murray-loeb' })).toEqual({ ed: 'murray-loeb', trans: 'murray' });
    expect(loadEdition(iliad, { trans: 'compare', view: 'both', ed: 'murray-loeb' })).toEqual({ ed: 'murray-loeb', trans: 'murray' });
  });
  it('gives the Greek view any valid edition, with the translation untouched', () => {
    expect(loadEdition(iliad, { trans: 'butler', view: 'greek', ed: 'murray-loeb' })).toEqual({ ed: 'murray-loeb', trans: 'butler' });
    expect(loadEdition(iliad, { trans: 'murray', view: 'greek', ed: 'allen' })).toEqual({ ed: 'allen', trans: 'murray' });
  });
  it('ignores an invalid edition', () => {
    expect(loadEdition(iliad, { trans: 'murray', view: 'both', ed: 'west' })).toEqual({ ed: 'murray-loeb', trans: 'murray' });
    expect(loadEdition(iliad, { trans: 'butler', view: 'greek', ed: 'west' })).toEqual({ ed: 'allen', trans: 'butler' });
  });
  it('shows the reference in compare', () => {
    expect(loadEdition(iliad, { trans: 'compare', view: 'both' })).toEqual({ ed: 'allen', trans: 'compare' });
    expect(loadEdition(iliad, { trans: 'compare', view: 'both', ed: 'allen' })).toEqual({ ed: 'allen', trans: 'compare' });
  });
});

describe('changeEdition', () => {
  const st = (ed: string | null, trans: string, view: EditionState['view'] = 'both'): EditionState => ({ ed, trans, view });
  it('moves the edition with the translation', () => {
    expect(changeEdition(iliad, st('murray-loeb', 'murray'), { trans: 'butler' })).toEqual(st('allen', 'butler'));
    expect(changeEdition(iliad, st('allen', 'butler'), { trans: 'murray' })).toEqual(st('murray-loeb', 'murray'));
    expect(changeEdition(iliad, st('allen', 'murray'), { trans: 'kosmos' })).toEqual(st('allen', 'kosmos'));
  });
  it('shows the reference in compare, and the own edition on leaving it', () => {
    expect(changeEdition(iliad, st('murray-loeb', 'murray'), { trans: 'compare' })).toEqual(st('allen', 'compare'));
    expect(changeEdition(iliad, st('allen', 'compare'), { trans: 'murray' })).toEqual(st('murray-loeb', 'murray'));
  });
  it('keeps the edition through the Greek view and its picks', () => {
    expect(changeEdition(iliad, st('murray-loeb', 'murray'), { view: 'greek' })).toEqual(st('murray-loeb', 'murray', 'greek'));
    expect(changeEdition(iliad, st('murray-loeb', 'murray', 'greek'), { ed: 'allen' })).toEqual(st('allen', 'murray', 'greek'));
    expect(changeEdition(iliad, st('allen', 'butler', 'greek'), { ed: 'murray-loeb' })).toEqual(st('murray-loeb', 'butler', 'greek'));
  });
  it('on leaving the Greek view, keeps an edition the translation can stand beside, else its own', () => {
    // Allen chosen beside Murray stays: the reference stands beside any translation.
    expect(changeEdition(iliad, st('allen', 'murray', 'greek'), { view: 'both' })).toEqual(st('allen', 'murray'));
    // Murray's readings beside Butler do not.
    expect(changeEdition(iliad, st('murray-loeb', 'butler', 'greek'), { view: 'english' })).toEqual(st('allen', 'butler', 'english'));
  });
  it('outside the Greek view, takes a pick the translation can stand beside and ignores one it cannot', () => {
    expect(changeEdition(iliad, st('allen', 'butler'), { ed: 'murray-loeb' })).toEqual(st('allen', 'butler'));
    expect(changeEdition(iliad, st('murray-loeb', 'murray'), { ed: 'allen' })).toEqual(st('allen', 'murray'));
  });
});

describe('editionParam', () => {
  it('is null at the default for the state', () => {
    expect(editionParam(iliad, { ed: 'murray-loeb', trans: 'murray', view: 'both' })).toBeNull();
    expect(editionParam(iliad, { ed: 'allen', trans: 'butler', view: 'both' })).toBeNull();
    expect(editionParam(iliad, { ed: 'allen', trans: 'compare', view: 'both' })).toBeNull();
  });
  it('always names the edition in the Greek view', () => {
    expect(editionParam(iliad, { ed: 'allen', trans: 'butler', view: 'greek' })).toBe('allen');
    expect(editionParam(iliad, { ed: 'murray-loeb', trans: 'murray', view: 'greek' })).toBe('murray-loeb');
  });
  it('names a non-default edition', () => {
    expect(editionParam(iliad, { ed: 'allen', trans: 'murray', view: 'both' })).toBe('allen');
    expect(editionParam(iliad, { ed: 'murray-loeb', trans: 'butler', view: 'greek' })).toBe('murray-loeb');
  });
});

describe('a work without editions', () => {
  it('has a null edition everywhere', () => {
    expect(referenceEdition(plain)).toBeNull();
    expect(ownEdition(plain, 'murray')).toBeNull();
    expect(loadEdition(plain, { trans: 'butler', view: 'both', ed: 'murray-loeb' })).toEqual({ ed: null, trans: 'butler' });
    expect(changeEdition(plain, { ed: null, trans: 'murray', view: 'both' }, { trans: 'butler' })).toEqual({ ed: null, trans: 'butler', view: 'both' });
    expect(editionParam(plain, { ed: null, trans: 'murray', view: 'both' })).toBeNull();
  });
});

// PUBLIC_EDITIONS is read into a module constant at build time, so each case
// stubs the env and imports a fresh registry (as data-root.test.ts does).
describe('PUBLIC_EDITIONS flag', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });
  it('off: the Iliad carries no greekEditions', async () => {
    vi.stubEnv('PUBLIC_EDITIONS', '');
    vi.resetModules();
    const { getWork } = await import('../lib/works');
    expect(getWork('iliad')?.greekEditions).toBeUndefined();
    expect('greekEditions' in getWork('iliad')!).toBe(false);
  });
  it('on: the Iliad carries Allen then Murray’s readings; the Odyssey Murray then von der Mühll', async () => {
    vi.stubEnv('PUBLIC_EDITIONS', '1');
    vi.resetModules();
    const { getWork } = await import('../lib/works');
    const eds = getWork('iliad')?.greekEditions ?? [];
    expect(eds.map((e) => e.id)).toEqual(['allen', 'murray-loeb']);
    expect(eds.map((e) => e.path)).toEqual(['', 'ed/murray-loeb/']);
    expect(eds[0].full).toBe(getWork('iliad')?.greekSource.full);
    expect(eds[1].short).toBe('Murray 1924–25');
    expect(eds[1].full).toMatch(/^A\. T\. Murray’s readings \(Loeb, 1924–25\) on Allen’s text/);
    expect(eds[1].cite?.(12)).toBe('Murray 1924');
    expect(eds[1].cite?.(13)).toBe('Murray 1925');
    const od = getWork('odyssey')?.greekEditions ?? [];
    expect(od.map((e) => e.id)).toEqual(['murray-loeb', 'von-der-muehll']);
    expect(od.map((e) => e.pairs ?? [])).toEqual([[], []]);
    expect(od.map((e) => !!e.besideAny)).toEqual([false, true]);
    expect(od[1].cite?.(1)).toBe('von der Mühll 1962');
  });
});

describe('fitsState', () => {
  it('the Greek view takes any edition; compare only the reference; else the reference or the own edition', () => {
    expect(fitsState(iliad, { trans: 'butler', view: 'greek' }, 'murray-loeb')).toBe(true);
    expect(fitsState(iliad, { trans: 'compare', view: 'both' }, 'murray-loeb')).toBe(false);
    expect(fitsState(iliad, { trans: 'compare', view: 'both' }, 'allen')).toBe(true);
    expect(fitsState(iliad, { trans: 'murray', view: 'both' }, 'allen')).toBe(true);
    expect(fitsState(iliad, { trans: 'murray', view: 'both' }, 'murray-loeb')).toBe(true);
    expect(fitsState(iliad, { trans: 'butler', view: 'both' }, 'murray-loeb')).toBe(false);
  });
  it('a besideAny edition fits beside every translation, but not in compare', () => {
    for (const t of ['murray', 'butler', 'pope', 'kosmos'])
      expect(fitsState(odyssey, { trans: t, view: 'both' }, 'von-der-muehll')).toBe(true);
    expect(fitsState(odyssey, { trans: 'compare', view: 'both' }, 'von-der-muehll')).toBe(false);
  });
  it('an unknown or missing edition fits nowhere', () => {
    expect(fitsState(iliad, { trans: 'murray', view: 'greek' }, 'nonsense')).toBe(false);
    expect(fitsState(iliad, { trans: 'murray', view: 'greek' }, null)).toBe(false);
  });
});

describe('a besideAny edition (von der Mühll’s Odyssey)', () => {
  const st = (ed: string, trans: string, view: EditionState['view'] = 'both'): EditionState => ({ ed, trans, view });
  it('is no translation’s default', () => {
    for (const t of ['murray', 'butler', 'pope', 'kosmos']) expect(ownEdition(odyssey, t)).toBe('murray-loeb');
    expect(loadEdition(odyssey, { trans: 'butler', view: 'both' })).toEqual({ ed: 'murray-loeb', trans: 'butler' });
  });
  it('a link opens it beside the translation already chosen', () => {
    expect(loadEdition(odyssey, { trans: 'butler', view: 'both', ed: 'von-der-muehll' })).toEqual({ ed: 'von-der-muehll', trans: 'butler' });
    // Sol, 2026-12-07: compare shows only the reference, so a link to von der
    // Mühll (a search hit on 10.456, a line Murray lacks) brings the work's
    // first translation, as a link to a paired edition brings its own.
    expect(loadEdition(odyssey, { trans: 'compare', view: 'both', ed: 'von-der-muehll' })).toEqual({ ed: 'von-der-muehll', trans: 'murray' });
  });
  it('a pick keeps it across translations, and compare shows the reference', () => {
    expect(changeEdition(odyssey, st('murray-loeb', 'butler'), { ed: 'von-der-muehll' })).toEqual(st('von-der-muehll', 'butler'));
    expect(changeEdition(odyssey, st('von-der-muehll', 'greek', 'greek'), { view: 'both' })).toEqual(st('von-der-muehll', 'greek'));
    expect(changeEdition(odyssey, st('von-der-muehll', 'butler'), { trans: 'compare' })).toEqual(st('murray-loeb', 'compare'));
  });
  it('is named in ?ed=, being no default', () => {
    expect(editionParam(odyssey, st('von-der-muehll', 'butler'))).toBe('von-der-muehll');
    expect(editionParam(odyssey, st('murray-loeb', 'butler'))).toBeNull();
  });
});
