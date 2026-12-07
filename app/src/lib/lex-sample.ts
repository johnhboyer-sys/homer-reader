// The home page's lexicon sample: the opening of a Cunliffe entry, as text.

const NAMED: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ' };

/** Entry HTML as plain text: block tags become spaces, other tags vanish, entities decode once. */
function htmlText(html: string): string {
  return html
    .replace(/<\/?(?:div|p|br|li|ul|ol|blockquote)\b[^>]*>/gi, ' ')
    .replace(/<[^>]*>/g, '')
    .replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (m, e: string) =>
      e[0] === '#'
        ? String.fromCodePoint(e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10))
        : NAMED[e.toLowerCase()] ?? m,
    )
    .replace(/\s+/g, ' ')
    .trim();
}

/**
 * A Cunliffe entry up to its first "Cf." (where the cross-references to the
 * first sense begin), verbatim apart from markup. Meant for an entry like
 * μῆνις whose first sense ends in one; for others it returns the whole text.
 */
export function excerptBeforeCf(html: string): string {
  const text = htmlText(html);
  const cut = text.search(/\sCf\.\s/);
  return (cut >= 0 ? text.slice(0, cut) : text).trim();
}

/** Runs of Greek and non-Greek text, so each Greek run can carry lang="grc". */
export function greekRuns(text: string): { greek: boolean; text: string }[] {
  const out: { greek: boolean; text: string }[] = [];
  // A Greek run: Greek letters (with combining marks), and spaces between them.
  for (const m of text.matchAll(/([Ͱ-Ͽἀ-῿][̀-ͯͰ-Ͽἀ-῿]*(?:\s+[Ͱ-Ͽἀ-῿][̀-ͯͰ-Ͽἀ-῿]*)*)|([^Ͱ-Ͽἀ-῿]+)/g)) {
    out.push({ greek: m[1] !== undefined, text: m[0] });
  }
  return out;
}
