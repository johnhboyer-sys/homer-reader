# Sources inventory — provenance and licenses

All fetched 2026-07-17. US copyright rules apply (PD = pre-1931 as of 2026).
The TLG's own files, its beta code, and the Diogenes export are **never**
committed here; the Iliad's Greek is committed as a line file,
`corpus/greek/Iliad.tsv` (decision 1, CLAUDE.md).

## Licences in this repository (John, 2026-11-23)

| Part | Licence |
|---|---|
| The code (pipeline, app, shared, scripts) | MIT, in `LICENSE` |
| `corpus/greek/` (the Iliad's Greek, Allen 1931, one printed line per row) | CC0 1.0 |
| John's own apparatus and derived data (`apparatus/`: scenes, speeches, places, plates, notes) | CC BY 4.0, except the plates' river layers, which are OpenStreetMap data under ODbL 1.0 (below) |
| Everything under `sources/`, and site data built from it | Its own terms, below. Not covered by `LICENSE` |

The exceptions that bind most:

- **The Kosmos Society revision of Butler** (`kosmos/`), CC BY-NC-ND 3.0:
  non-commercial, no derivatives, attribution. It is shown verbatim, and it
  is in each book's built data beside public-domain texts, so a built data
  file can hold more than one licence.
- **Perseus TEI** (`perseus/`), CC BY-SA 4.0 for the encoding: the six files
  listed below (the Odyssey's Greek, the Monro-Allen Iliad, Murray's English,
  the Power-Nagy Butler kept for line markers). Data built from them stays
  CC BY-SA 4.0.
- **The LSJ** (`grc.lsj.xml`, Perseus's, from Diogenes 4.7.2; pinned, not
  vendored): CC BY-SA. The site's lexicon data built from it stays CC BY-SA.
- **OpenStreetMap river courses** (`openstreetmap/`), ODbL 1.0: the plates'
  river geometry is offered under ODbL.
- **DICES speech data** (`dices/`), CC BY 4.0; **Copernicus DEM**
  (`copernicus-dem/`), attribution.

The site's built bundle, which each deploy attaches to a public GitHub
release, carries all of these; the Kosmos text goes out in it as the live
site serves it (John, 2026-11-23). Zenodo and the Internet Archive get no
copy until John says.

## perseus/ — PerseusDL/canonical-greekLit @ master (CC-BY-SA 4.0 encoding)

| File | Content | Underlying edition | US status |
|---|---|---|---|
| tlg0012.tlg001.perseus-grc2.xml | Iliad, Greek | Monro–Allen OCT, Editio Tertia, 1908–1920 | PD |
| tlg0012.tlg002.perseus-grc2.xml | Odyssey, Greek | Murray Loeb Greek text, 1919 (per sourceDesc) | PD |
| tlg0012.tlg001.perseus-eng3.xml | Iliad, English | A. T. Murray (Loeb), 1924–25 | PD |
| tlg0012.tlg002.perseus-eng3.xml | Odyssey, English | A. T. Murray (Loeb), 1919 | PD |
| tlg0012.tlg001.perseus-eng4.xml | Iliad, English | Samuel Butler, 1898 ("Revised edition") | PD |
| tlg0012.tlg002.perseus-eng4.xml | Odyssey, English | Samuel Butler, 1900 | PD |

Note: catalog UI labels the English editions eng1/eng2; the canonical filenames
are eng3/eng4 (verified via __cts__.xml). Attribute Perseus on the About page.

**Except Iliad Book 1.** The eng3 Iliad's Book 1 is not Murray's 1924 text: it
is a light modernisation of it ("The wrath sing, goddess", "you" for "thou",
"angered" for "wroth"), and it is not Wyatt's 1999 revision either. Books 2-24
match the 1924-25 printing (90-95% of five-word runs found in the scan's OCR;
Book 1, 40%). The header names no reviser. Upstream canonical-greekLit @ master
(checked 2026-12-02) has the same Book 1. The site's Book 1 comes from
`murray/` below (manifest `english.primary.book_sources`).

## murray/ — Murray's Iliad Book 1 from the 1924 page images (PD)

Added 2026-12-02 (John chose to replace the modernised Book 1, same day).

| File | Content | Source |
|---|---|---|
| iliad-01-1924.xml | Iliad Book 1, English, A. T. Murray, with his English-page notes (10) | Homer, *The Iliad*, trans. A. T. Murray, vol. 1, Loeb Classical Library (London: Heinemann; New York: Putnam, 1924), pp. 3-49, odd pages; page images of the first printing, [archive.org in.ernet.dli.2015.12689](https://archive.org/details/in.ernet.dli.2015.12689) (title page MCMXXIV) |

How it was made:
- Transcribed from the page images, with that scan's OCR as a starting
  point. Where the 1924 scan has lost a fine mark (full stops, colon dots,
  diaereses), the reading comes from the 1928 reprint from the same plates
  ([archive.org iliadmurray01homeuoft](https://archive.org/details/iliadmurray01homeuoft));
  no word differs between the two.
- Kept as printed: spelling, punctuation, capitals, paragraphs. Joined:
  line-end hyphens. Dropped: the print's space before ; : ? !. The opening
  "THE" is set "The".
- Notes: the ten notes on the English, each where its mark is printed, in
  full (some are printed under the facing Greek page). The notes on the
  Greek text ("Line 63 was rejected by Zenodotus") are left out, as for the
  other books.
- Line milestones: Perseus's 123 Book 1 milestones, moved onto this text by
  word alignment. 32 that fell in reworded places were checked by hand and
  kept; 13 were moved to the start of the matching clause.
- Checked against the page images by Codex (GPT-6.1-Sol, 2026-12-02): 139
  findings, no word, spelling, Greek, note-mark or paragraph difference.
  134 were punctuation the 1924 scan has lost; all 134 match the 1928
  reprint (130 read by a second Codex pass, 4 note endings on the Greek
  pages read by hand). 5 were the notes on the Greek text, left out on
  purpose. No change to the transcription.

The `loeb-notes/notes-iliad.json` records for Book 1 belong to the Perseus
markers and are no longer used (the stage 1 report lists them under
`loeb_notes_superseded_by_book_source`).

## cllg/ — CLLG FREED corpus @ 9fbca76 (text CC0; citation structure CC BY 4.0)

| File | Content | Underlying edition | Status |
|---|---|---|---|
| tlg0012.tlg002.cllg-grc1.xml | Odyssey, Greek | P. von der Mühll, *Homeri Odyssea* (Basel: Helbing & Lichtenhahn, 1962); TLG 0012.002 | Greek text only, no apparatus criticus (John, 2026-12-07) |

Source: https://gitlab.inria.fr/almanach/cllg/freed-corpus, commit
`9fbca76986b2167246e4cb2e050c930108ae2c91`, path
`data/tlg0012/tlg002/tlg0012.tlg002.cllg-grc1.xml`; sha256
`8e92e38b66070eed09be3c4065f608d4cbe5fc8e1624a902d72a3b645d1001d4`
(`pipeline/tests/test_cllg_odyssey.py` checks it). Vendored unchanged.

Provenance: the Corpus Liberatum Linguae Graecae (CLLG; dir. Thibault
Clérice; Inria, ALMAnaCH; funded by the Agence Nationale de la Recherche,
ANR-24-RRII-0002) took the TLG E CD-ROM text through Diogenes (Peter Heslin)
to TEI and cleaned it. CLLG distributes it under French law: the text of a
critical edition is not protected by copyright (CA Paris, Pôle 5, 2e ch.,
9 June 2017, no. 16/00005). The GitLab project carries no licence field; the
file's own header releases the text under CC0 1.0 and its citation structure
and metadata under CC BY 4.0. Credited on the Texts & Licences page and in
the reader footer.

John's rulings (2026-12-07): TLG provenance is not a copyright question for
a Greek edition, and a Greek text served bare, without the editor's critical
apparatus, is licit. Ship the text only; never an apparatus criticus.

Checked against our own Diogenes export of TLG 0012.002 (2026-12-07): all
12,110 verse lines of the 24 books, the same numbers, the same text after NFC
and whitespace normalisation; CLLG writes the 24 book titles as `<head>`
(the export: `<l n="t">`) and adds 456 bare `<pb/>` page breaks.
`test_cllg_odyssey.py` re-runs the comparison wherever a local export exists
(`build/export/`, never committed). Von der Mühll's square brackets (96 lines
carry one; 12 runs span several lines) are in the text as characters; the
build turns them into the reader's bracketed-line mark
(`homer_pipeline/editions.py`, `whole_spine`).

The build reads it as the Odyssey's second Greek edition (`manifests/Odyssey.yaml`,
`greek_editions`, id `von-der-muehll`), beside Murray's 1919 text. Search and
the indexes stay on Murray's text.

## dices/ — cwf2/dices @ main (code MIT; data CC-BY 4.0 via Borealis doi:10.5683/SP3/N8LS2Y)

- speechdb.json — Django fixture dump, 4689 speeches, both epics, speaker/
  addressee/line-range/cluster/`level` (nesting depth). v1.1 per metadata row.

## cunliffe/ — scaife-viewer/atlas-data-prep @ main (repo license MIT, Perseus Digital Library 2024)

- cunliffe-1-lex.jsonl — R. J. Cunliffe, A Lexicon of the Homeric Dialect
  (1924, PD-US). 9,825 entries; citations carry CTS URNs onto perseus-grc2.
- cunliffe-2-hompers.jsonl — Cunliffe, Homeric Proper and Place Names (1931;
  US PD from 2027). **Included at launch by John's explicit decision,
  2026-07-17** ("I'm not worried about cunliffe being half a year out").
  1,591 entries.

## pope/ — Project Gutenberg (PD)

- pope-iliad.txt — PG #6130, "The Iliad", Translator: Alexander Pope (1715–20).
- pope-odyssey.txt — PG #3160, "The Odyssey", Translator: Alexander Pope
  (1725–26; Odyssey co-authored with Broome/Fenton — translation note must
  disclose, per PROMPT.md).

## butler/ — Samuel Butler's own translations, unrevised (PD)

Added 2026-10-26. The `perseus/*-eng4.xml` files the site has shown as "Butler"
are NOT Butler's text: their TEI headers read "Revised edition… Revised by
Timothy Power, Gregory Nagy" (Latin names → Greek, ~500 bracketed Greek glosses
per work). Reader report on X, same day: Od. 1.1 should read "that ingenious
hero", not "that many-sided hero". These files are the replacement source.

| File | Content | Source | SHA-256 |
|---|---|---|---|
| butler-iliad.txt | Iliad, Samuel Butler (1898), PG #2199, verbatim incl. PG header/licence | GITenberg/the-iliad_2199 @ f12180f6 (2018-10-21), `2199.txt` | 5d38105365b7c13918244b52d067e06ebd095c74eb18f6fcf99abb16748cbe33 |
| wikisource/iliad/page-NNN.wiki | Iliad, Butler (1898), raw wikitext of the scan-backed Page: transcriptions, scan pp. 21-256 = Books I-XIII complete, XIV to l. 486 | https://en.wikisource.org/wiki/Index:The_Iliad_of_Homer_(Butler).djvu, fetched 2026-10-26 via `index.php?action=raw` | per file in `wikisource/iliad/MANIFEST.tsv` |
| wikisource/odyssey/page-NNN.wiki + book-NN.wiki | Odyssey, Butler (1900), raw wikitext of scan pp. 25-359 (all 24 books; 230 proofread, 99 validated, 6 blank plates) + each book's `<pages>` wrapper (page ranges, excluded plates, `fromsection`/`tosection` splits) | https://en.wikisource.org/wiki/Index:The_Odyssey_(Butler).djvu, fetched 2026-10-26 via `index.php?action=raw` | per file in `wikisource/odyssey/MANIFEST.tsv` |

Checks on butler-iliad.txt: "Ulysses" 128, "Jove" 475, "Minerva" 162, "Juno"
124, "Odysseus" 0 (the Power–Nagy file: 0 / 0 / 0 / 0 / 124). One "Zeus" (Il.
18, "Now, however, Zeus") is Butler's own and stays. The GITenberg copy dates
from 2018; cross-check it against current PG #2199 or Wikisource *The Iliad
(Butler)* once either host is reachable.

Wikisource (2026-10-26). Both scans carry Butler's own MARGINAL GREEK LINE
NUMBERS (`{{pline|N|l}}`, one per paragraph), so the English aligns to the
Greek from Butler's own numbers, not borrowed Perseus milestones; misprints in
them are listed in `pline-errata.yaml`. Footnotes are `<ref>` (Iliad: 16 in
Books I-XIV; Odyssey: 207). Each page's header (`<noinclude>`) records its
proofreading level (3 proofread, 4 validated, 1 not proofread) and last
proofreader; MANIFEST.tsv lists both with each file's SHA-256. Revision ids
are NOT recorded: the Wikimedia API answers 429 from the cloud session's
shared egress, and action=raw carries none — the checksum + fetch date pin
the text instead. Iliad coverage gap: scan pp. 257-440 (Books XIV l. 486 to
XXIV) have no transcription on Wikisource; its main-namespace Iliad text is
NOT scan-backed and is edited (Il. 1.1 "rage" for Butler's "anger"), so it
is not a source. Scan pp. 247-254 (Book XIV) are level 1, not proofread.

Odyssey checks (2026-10-26): assembling the raw pages through the book
wrappers reproduces the assembled Wikisource book pages' line numbers
exactly, all 24 books (1,028). Footnotes reconcile: raw `<ref follow=…>` is
the continuation of a note across a page break (same note); the assembled
pages' extra list items are Wikisource's corrigenda, not Butler's notes.

Corrections in the wikitext — John, 2026-10-26: apply the corrected reading
for BOTH `{{errata}}` and `{{SIC}}`, and list every change applied:
- `{{errata|printed|corrected|…#Corrigenda}}` (Odyssey 8): from the 1900
  book's OWN corrigenda list — Butler's intended text.
- `{{SIC|printed|correct}}` (25 across both works): typos flagged by
  Wikisource transcribers, printed text left showing ("glitering", Greek
  accents in notes, a cross-reference "225" for 325).
  One exception (pending John's confirmation, 2026-10-26): Od. 9.408,
  "Noman is killing me by fraud; no man is killing me by force", keeps
  Butler's lowercase "no man", which renders the pun in οὐδὲ βίηφιν
  (`SIC_KEEP_PRINTED` in `stage1_butler_wikisource.py`).
- `{{Tooltip|…|This sentence continues in Book N.}}`: Butler's book divisions
  split a few sentences from the Greek's; alignment must expect it.

Power–Nagy revision (Perseus `*-eng4.xml`) — John, 2026-10-26: dropped from
the site once real Butler is in. Measured on Book 1: it keeps 81% (Od.) of
Butler's words in order, Kosmos 76%, and the two revisions share 83-86% of
their wording; Kosmos is the finished form of the same work. The files stay
here as the source of Perseus line markers for Iliad XIV.486-XXIV only.

Iliad decisions (John, 2026-10-28): the rule's "paragraph start" is one of
Butler's own paragraphs (Gutenberg pairs 1:1 with the scan's in I-XIII);
fixes read off the page image stand even against a proofread page
(`SCAN_FIXES`: Diocles p. 100, Idæus ×2 p. 133, Curetes p. 165 added; p. 114
"fresh ones" is the print, Gutenberg's "vines" is not Butler); Butler's
printed spellings restored in the Gutenberg books (`PRINT_SPELLINGS`, 42
words, 411 places, each attested in his print).

To do (John, 2026-10-28): Iliad XIV.486-XXIV is Gutenberg's text, not the
scan. Measured against the scan for I-XIV.485, Gutenberg agrees on 99.81% of
words (153 differences, mostly dropped words), so expect about that many
unchecked slips in XV-XXIV, and Butler's footnotes for those books are
missing. The fix is a transcription of scan pp. 257-440
(Index:The Iliad of Homer (Butler).djvu, Wikisource) — ideally contributed
back there — then switching those books to the scan path.

Notes: John, 2026-10-26 — keep Butler's own footnotes. butler-iliad.txt has
NONE (no markers or note blocks in the .txt; the PG HTML has only an unused
`P.footnote` style), so if the 1898 printing carried notes, this transcription
dropped them. Check Wikisource (scan-backed) for both works before the
pipeline lane treats this file as complete. (Checked: the 1898 printing has
notes, 16 of them in Books I-XIV; see below.)

Iliad as shipped (2026-10-28, `stage1_butler_iliad`; manifest
`english.secondary.model: wikisource+gutenberg`):
- Books I-XIII and XIV.1-485: the scan pages above, aligned by Butler's
  printed numbers (636 distinct; the Book 2 misprint 811 -> 807 from
  `pline-errata.yaml`), his 16 footnotes kept, 8 `{{SIC}}` corrections applied;
  `{{SIC|'}}` (p. 122, a stray printed quote, no reading offered) stands and
  is listed. One misprint no transcriber flagged is corrected by ruling (John,
  2026-12-11, `PRINT_MISPRINTS` in the stage): p. 250 (Il. 14, Hera to Sleep,
  14.224-241), "hold him' clasped", a stray quote mark the page image shows
  in the print, removed; applied as `{{SIC|'|}}` and listed with the 8. The
  p. 122 mark is the same kind of thing and still stands, pending John.
  The 1898 printing also sets numbers beside the first and last line of a
  page; Book XIV's transcribers keep them (Books I-XIII's do not), so XIV has
  mid-paragraph ticks, and page-foot numbers put after a page's last word are
  dropped (14.67, 146, 221, 296, 486; 14.445 is the
  page-break duplicate).
- Scan pp. 247-254 (level 1, raw OCR) are read through `SCAN_FIXES` in the
  stage: 35 listed fixes (5 of them on level-3 pages: "cry of the battle"
  and "seeps" on p. 244, a doubled page number on p. 245, "therefore." on
  p. 246, "Satniödeis" on p. 256), each checked against the page image on
  Wikimedia Commons (pp. 244-256 viewed), Gutenberg as second witness. The
  OCR's running head and bare marginal digits on p. 254 are removed or read
  as numbers; invented and lost paragraph breaks are corrected (14.183,
  259, 277; pp. 247/249 end a paragraph).
- The join is 14.486: the scan's last paragraph ("...to avenge his fall.")
  is Gutenberg's paragraph 37 of Book XIV word for word, and Gutenberg's
  paragraphs from "His taunts infuriated the Argives" on follow.
- XIV.486-XXIV: butler-iliad.txt's words (PG `--` set as `—`, the capitals
  PG uses for each book's small-capital opening word set in ordinary case,
  ae/oe and straight quotes left as PG has them). Line numbers: the
  Perseus eng4 milestones that open a Perseus `<p>` and fall, under a word
  alignment, on a Gutenberg paragraph start. Measured on Books III-XIII
  against Butler's printed numbers: 447 of his 453 reproduced at the same
  paragraphs, 447 of the rule's 455 his (recall 0.987, precision 0.982);
  Perseus's own extra `<p>` breaks (95 there) never carry one of his numbers.
  458 ticks come from the rule (Book XIV: 3).
- Gutenberg's fidelity, measured on I-XIV.485 against the scan: 99.81% of
  the scan's 85,335 words in order; 153 differences, mostly words PG drops
  (79 words, e.g. "the tops of [the oaks]", Il. 14.398) and
  compound/spelling variants. Expect a similar rate of silent slips in
  XV-XXIV, which no scan yet checks.
- Butler's footnotes for XIV.486-XXIV are missing (11 books in the stage
  report), stated on the attribution page.

## kosmos/ — Kosmos Society (Center for Hellenic Studies), fetched 2026-09-12 (CC BY-NC-ND 3.0)

Samuel Butler's translation revised by Soo-Young Kim, Kelly McCray, Gregory
Nagy and Timothy Power. Not public domain: carried under John's CC exception
(CLAUDE.md, 2026-09-12) and listed on
`pipeline/homer_pipeline/cc_translations.yaml`, never on the public-domain
list. Licence per https://kosmossociety.org/text-library/ :
https://creativecommons.org/licenses/by-nc-nd/3.0/ (NoDerivs: shown verbatim,
brackets and notes included).

| File | Source URL | Content | SHA-256 |
|---|---|---|---|
| homeric-iliad.html | https://kosmossociety.org/homeric-iliad/ | Iliad, Rhapsodies 1–24, saved page | 31b7f7ba0274c670f10b758d89399088dbdfedffe01d39439d207122e51164b7 |
| homeric-odyssey.html | https://kosmossociety.org/homeric-odyssey/ | Odyssey, Rhapsodies 1–24, saved page | d7b08f0b30bfbb185ed24184552cc81c08b9d388a7375d1b2a3ebb2fed4ee60f |

## naturalearth/ — Natural Earth 1:50m land polygons (public domain)

- mediterranean-coastline.json — Mediterranean-basin coastline, clipped +
  simplified from `ne_50m_land` for the context-panel scene-maps
  (`shared/lib/scenemap.ts`). Fetched 2026-07-18 from
  `nvkelso/natural-earth-vector` (Natural Earth's own GitHub mirror). Public
  domain per Natural Earth's terms of use — not a US-copyright judgment call.
  See `sources/naturalearth/README.md` for full provenance + the derivation
  pipeline (`scripts/prep-naturalearth-coastline.py`).

## copernicus-dem/ — coastlines and islands of the two Troad plates (attribution licence)

- trojan-plain-coastline.json, trojan-plain-sea.json, troad-coastline.json —
  contoured from the **Water Body Mask** of the Copernicus DEM GLO-30 (30 m),
  fetched 2026-07-28 from the AWS Open Data registry. Licence: free worldwide
  use, reproduction, modification and distribution **conditional on the
  attribution** "© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH
  2014–2018 provided under COPERNICUS by the European Union and ESA" —
  **not** share-alike. See `sources/copernicus-dem/README.md` for full
  provenance and the derivation (`scripts/prep-troad-basemap.py`).

## terrain-tiles/ — relief contours of the two Troad plates (public domain)

- troad-contours.json, trojan-plain-contours.json — contour lines at 200 m
  (Troad) and 20/50 m (plain), traced from the **Terrain Tiles** terrarium
  DEM on AWS Open Data (Tilezen `elevation-tiles-prod`), fetched 2026-07-28.
  Over Turkey the underlying data is **SRTM**, a US-government work with no
  domestic copyright asserted; the only obligation is the credit line
  **"SRTM data courtesy of the U.S. Geological Survey"**, which is carried in
  the JSON and on every plate layer derived from it. Not share-alike. See
  `sources/terrain-tiles/README.md` for provenance, the zoom/interval
  reasoning, the elevation sanity check against Kaz Dağı, Hisarlık and sea
  level, and the derivation (`scripts/prep-terrain-contours.py`).

## openstreetmap/ — river courses of the two Troad plates (⚠ ODbL 1.0)

- trojan-plain-rivers.json, troad-rivers.json — Scamander, Simoeis, Granicus,
  Aesepus, Satnioeis, from OSM `waterway` ways via Overpass, 2026-07-28.
  **ODbL 1.0: attribution required, and share-alike applies to derivative
  databases — which these files and the plates' river layers are.** No
  public-domain substitute exists (measured: Natural Earth 1:10m has no
  watercourse inside the Troad sheet). `sources/openstreetmap/README.md`
  states it in full and gives the alternative.

## autenrieth/ — Autenrieth, A Homeric Dictionary (partial)

The 1891 English translation is public domain in the US; Perseus's TEI
encoding is CC BY-SA (attribute Perseus Digital Library, Tufts University).
Provenance and the partial state are in `autenrieth/PROVENANCE.md`.

## loeb-notes/ — the Loeb Iliad and Odyssey notes

Public domain in the US (Odyssey 1919; Iliad 1924 and 1925). Provenance in
`loeb-notes/README.md`.

## flaxman-ia/ — Flaxman's Homer plates, London 1805, large scans (public domain)

One page scan per plate, for the plates whose solid cut is made from it
(`scripts/flaxman-recut.py`; the others are still cut from the smaller scans in
`app/public/art/flaxman/`, which came from Wikimedia Commons). Fetched
2026-12-09 from the Internet Archive item
[`classical-illustrations-john-flaxman-iliad-and-odyssey`](https://archive.org/details/classical-illustrations-john-flaxman-iliad-and-odyssey)
(folder "Flaxman Iliad & Odyssey": 40 Iliad and 35 Odyssey pages, each
7,014 x 5,100 px, as 1-bit LZW TIFF). The files here are those TIFFs
unaltered, renamed to the plate's key.

| File | Internet Archive file |
|---|---|
| iliad-book-01.tif | Flaxman Iliad Image0416.TIF |
| iliad-book-02.tif | Flaxman Iliad Image0413.TIF |
| iliad-book-03.tif | Flaxman Iliad Image0411.TIF |
| iliad-book-04.tif | Flaxman Iliad Image0410.TIF |
| iliad-book-05.tif | Flaxman Iliad Image0409.TIF |
| iliad-book-06.tif | Flaxman Iliad Image0406.TIF |
| iliad-book-07.tif | Flaxman Iliad Image0404.TIF |
| iliad-book-08.tif | Flaxman Iliad Image0403.TIF |
| iliad-book-09.tif | Flaxman Iliad Image0401.TIF |
| iliad-book-10.tif | Flaxman Iliad Image0400.TIF |
| iliad-book-11.tif | Flaxman Iliad Image0399.TIF |
| iliad-book-12.tif | Flaxman Iliad Image0398.TIF |
| iliad-book-13.tif | Flaxman Iliad Image0397.TIF |
| iliad-book-14.tif | Flaxman Iliad Image0396.TIF |
| iliad-book-15.tif | Flaxman Iliad Image0395.TIF |
| iliad-book-16.tif | Flaxman Iliad Image0394.TIF |
| iliad-book-17.tif | Flaxman Iliad Image0393.TIF |
| iliad-book-18.tif | Flaxman Iliad Image0392.TIF |
| iliad-book-19.tif | Flaxman Iliad Image0388.TIF |
| iliad-book-20.tif | Flaxman Iliad Image0387.TIF |
| iliad-book-21.tif | Flaxman Iliad Image0386.TIF |
| iliad-book-22.tif | Flaxman Iliad Image0383.TIF |
| iliad-book-23.tif | Flaxman Iliad Image0384.TIF |
| iliad-book-24.tif | Flaxman Iliad Image0380.TIF |
| odyssey-book-01.tif | Flaxman Odyssey Image0378.TIF |
| odyssey-book-02.tif | Flaxman Odyssey Image0375.TIF |
| odyssey-book-03.tif | Flaxman Odyssey Image0374.TIF |
| odyssey-book-04.tif | Flaxman Odyssey Image0372.TIF |
| odyssey-book-05.tif | Flaxman Odyssey Image0371.TIF |
| odyssey-book-06.tif | Flaxman Odyssey Image0369.TIF |
| odyssey-book-07.tif | Flaxman Odyssey Image0368.TIF |
| odyssey-book-08.tif | Flaxman Odyssey Image0366.TIF |
| odyssey-book-09.tif | Flaxman Odyssey Image0364.TIF |
| odyssey-book-10.tif | Flaxman Odyssey Image0362.TIF |
| odyssey-book-11.tif | Flaxman Odyssey Image0361.TIF |
| odyssey-book-12.tif | Flaxman Odyssey Image0359.TIF |
| odyssey-book-13.tif | Flaxman Odyssey Image0356.TIF |
| odyssey-book-14.tif | Flaxman Odyssey Image0355.TIF |
| odyssey-book-15.tif | Flaxman Odyssey Image0354.TIF |
| odyssey-book-16.tif | Flaxman Odyssey Image0353.TIF |
| odyssey-book-17.tif | Flaxman Odyssey Image0352.TIF |
| odyssey-book-18.tif | Flaxman Odyssey Image0351.TIF |
| odyssey-book-19.tif | Flaxman Odyssey Image0350.TIF |
| odyssey-book-20.tif | Flaxman Odyssey Image0349.TIF |
| odyssey-book-21.tif | Flaxman Odyssey Image0348.TIF |
| odyssey-book-22.tif | Flaxman Odyssey Image0347.TIF |
| odyssey-book-23.tif | Flaxman Odyssey Image0346.TIF |
| odyssey-book-24.tif | Flaxman Odyssey Image0345.TIF |

Rights: Flaxman died in 1826 and the plates are the London 1805 edition, so
the engravings are in the public domain in the US. The item carries the
Public Domain Mark 1.0, set by the person who uploaded it; it names no source
book. John approved it for the site on 2026-12-09. These are a different
engraving of each design from the Commons files for most Odyssey plates
(another engraver's copy of the same drawing), which is why a cut is carried
over by registration and not pixel for pixel.

## Still to vendor (later phases)

- CAWM map tiles are hotlinked (CC BY 4.0), not vendored.
