// Which Greek edition the reader shows, as pure functions of the work, the
// translation and the view (John's rules, 2026-12-03):
//   1. A translation listed in an edition's `pairs` stands beside that
//      edition's Greek; every other translation stands beside the reference
//      (the first of work.greekEditions). The reference may stand beside any
//      translation when chosen, and so may an edition marked `besideAny`
//      (von der Mühll's Odyssey: John, 2026-12-07). Compare mode shows the
//      reference.
//   2. The Greek-only view takes any edition.
//   3. `?ed=` is left out at the default for the state (the translation's own
//      edition; the reference in compare), except in the Greek view, which
//      always names it, and except when the reader arrived by a link that
//      named the edition, in which case it stays (John, 2026-12-05). A
//      linked edition the translation cannot stand beside brings that
//      edition's first paired translation; a `besideAny` edition linked in
//      compare brings the work's first translation.
//   4. A reader's pick (Reader.svelte, localStorage reader-ed-<work>) holds
//      wherever it fits the state (fitsState); John, 2026-12-05: Murray's
//      English with Murray's Greek by default, with Allen's when chosen.
// A work without editions has ed null everywhere. Modelled on greek-plays'
// shared/lib/edition-state.ts, without its concordance or compare editions.
import type { Work } from './works';

export type ReaderView = 'both' | 'english' | 'greek';
export interface EditionState { ed: string | null; trans: string; view: ReaderView }

const editions = (work: Work | undefined) => work?.greekEditions ?? [];

export function referenceEdition(work: Work | undefined): string | null {
  return editions(work)[0]?.id ?? null;
}

/** The edition a translation stands beside by default. */
export function ownEdition(work: Work | undefined, trans: string): string | null {
  const eds = editions(work);
  if (!eds.length) return null;
  return eds.find((e) => e.pairs?.includes(trans))?.id ?? eds[0].id;
}

/** The edition a reader shows when the URL names none. */
export function defaultEdition(work: Work | undefined, trans: string): string | null {
  return trans === 'compare' ? referenceEdition(work) : ownEdition(work, trans);
}

const aligned = (work: Work | undefined, trans: string, ed: string | null) =>
  ed === referenceEdition(work) || ed === ownEdition(work, trans)
  || !!editions(work).find((e) => e.id === ed)?.besideAny;

/** Whether `ed` can be shown in this state without changing the translation:
 *  any edition in the Greek view, the reference in compare, otherwise the
 *  reference, the translation's own edition, or a `besideAny` edition. */
export function fitsState(work: Work | undefined, state: { trans: string; view: ReaderView }, ed: string | null): boolean {
  if (!ed || !editions(work).some((e) => e.id === ed)) return false;
  if (state.view === 'greek') return true;
  if (state.trans === 'compare') return ed === referenceEdition(work);
  return aligned(work, state.trans, ed);
}

/** The edition (and translation) a page opens with, given `?ed=`. */
export function loadEdition(
  work: Work | undefined,
  input: { trans: string; view: ReaderView; ed?: string | null },
): { ed: string | null; trans: string } {
  const eds = editions(work);
  let trans = input.trans;
  if (!eds.length) return { ed: null, trans };
  const linked = eds.find((e) => e.id === input.ed);
  if (!linked) return { ed: defaultEdition(work, trans), trans };
  if (input.view === 'greek') return { ed: linked.id, trans };
  if (trans === 'compare' ? linked.id === referenceEdition(work) : aligned(work, trans, linked.id))
    return { ed: linked.id, trans };
  // The link wins: it brings a translation that stands beside it. An edition
  // with none can only be read in the Greek view, so the link is ignored here.
  const first = linked.pairs?.[0] ?? (linked.besideAny ? work?.translations[0]?.id : undefined);
  if (!first) return { ed: defaultEdition(work, trans), trans };
  trans = first;
  return { ed: linked.id, trans };
}

/** The state after the reader changes translation, view, or picks an edition. */
export function changeEdition(
  work: Work | undefined,
  state: EditionState,
  change: { trans?: string; view?: ReaderView; ed?: string },
): EditionState {
  const trans = change.trans ?? state.trans;
  const view = change.view ?? state.view;
  const eds = editions(work);
  if (!eds.length) return { ed: null, trans, view };
  const picked = eds.some((e) => e.id === change.ed) ? change.ed! : null;
  if (view === 'greek') return { ed: picked ?? state.ed, trans, view };
  if (trans === 'compare') return { ed: referenceEdition(work), trans, view };
  if (picked && aligned(work, trans, picked)) return { ed: picked, trans, view };
  if (trans !== state.trans) return { ed: ownEdition(work, trans), trans, view };
  // Leaving the Greek view with an edition this translation cannot stand beside.
  if (!aligned(work, trans, state.ed)) return { ed: ownEdition(work, trans), trans, view };
  return { ed: state.ed, trans, view };
}

/** The `?ed=` value for a state, or null when it is the default. The Greek
 *  view always names its edition: it shows no translation, and drops a
 *  link's ?trans= (Reader.svelte dropLinkView), so no default is implied. */
export function editionParam(work: Work | undefined, state: EditionState): string | null {
  if (!editions(work).length || !state.ed) return null;
  if (state.view === 'greek') return state.ed;
  return state.ed === defaultEdition(work, state.trans) ? null : state.ed;
}
