# Greek editions: plan

Plan, 2026-12-03. Nothing is built. John asked that the Homer reader offer Greek editions the way the Greek Drama Reader does. This doc sets out what that site does, what Homer has, what licensing allows, and a build plan. Scope, copyright and lineation calls are John's. He answered the questions in §8 on 2026-12-03; §9 records the answers and what they change. No code is written until he approves the plan.

Background: `docs/translator-greek-texts.md` on branch `claude/translator-greek` (the research on which Greek each translator used), and `research-cache/loeb-murray-greek/README.md` (gitignored; the method behind the Murray readings).

## 1. What the Greek Drama Reader does

Paths are in `~/Developer/greek-plays` (read-only from here).

**Data.** Each extra Greek edition is a complete second set of books, not a layer over the main text.

- Each play's manifest lists its editions twice: a short `registry.greekEditions` list (id, names, editor, year, kind, licence, `pairs`) and a full `greek_editions:` block (source file, header check, licence and credit, `pairs`, its own lacunae, transpositions and line fingerprint, speaker sigla, alignment fixes per paired translation). Example: `manifests/agamemnon.yaml:362-364` and `:379-439`. Translations name their edition (`edition: smyth-loeb`, `:366`). The first registry entry, `tlg`, is the reference text.
- The pipeline builds each edition as its own run (`all --work W --edition E`, `pipeline/drama_pipeline/__main__.py:379-390`), through a one-edition view of the manifest that keeps only the paired translations (`config.py:122-158`). Stage 1 checks the source header, file hash and line fingerprint (`stage1_tei_greek.py:64-74`, `:173-175`) and applies `text_fixes` by line ref (`:228-247`); each manifest entry's `note` names the scan page, e.g. `manifests/ajax.yaml:333`.
- Emit copies the edition's finished books to `<work>/ed/<id>/book-NN.json`, writes `edition.json` and a `concordance.json` mapping edition lines to reference lines (`stage7_emit.py:2120-2163`; schema `schemas/concordance.v1.json`). Only lines of 12 or more letters get a mapping (`concordance.py:6-7`). An edition keeps its own Greek search files (`stage7_emit.py:2051-2055`) but has no English search, footnote store or lexicon of its own (`:2059-2062`, `:2136-2143`); the reader uses the reference's.
- The concordance matches lines by text, exact or at least 85% alike, within 50 lines, in printed order, joining up to three lines where the colometry differs (`concordance.py:1-26`). The plays need this because editors number lyric lines differently.

**Reader.**

- A "texts" popover in the header has two lists, "Greek text" and "Translation" (`app/src/components/ReaderHead.astro:38-100`). Its note: "Each translation comes with the Greek its translator used. The Greek view can show any edition." (`:90`).
- The rule is John's of 2026-09-28 (`ReaderHead.astro:88`; `docs/redesign/HANDOFF-ui-pass2-build.md:370-375`): in the Greek-and-English and English views, each translation stands beside its own edition. Only the Greek-only view lets the reader pick any edition. Code: `shared/lib/edition-state.ts` (`ownEdition`, `aligned`; a translation with no edition gets the reference). In compare mode the Greek is an edition both translations share, else the reference (`:14-24`).
- A plain `<select>` picks the edition in the Greek-only view, when there is more than one (`shared/lib/edition-picker.ts`; `Reader.svelte:560-567`).
- The choice lives in the URL as `?ed=`, left out when it is the default; beside a `?loc=` or a hash it is left out only when both the shown and the default edition are the reference, since a bare `?loc=` reads as reference numbering (`shared/components/ReaderHost.svelte:36-56`). On a switch the reader keeps its place through the concordance, then the same number, then the nearest lower (`shared/lib/edition-place.ts:71-90`).
- The edition's short name shows in the controls strip (`shared/components/Reader.svelte:640-665`), on the play's title plate (`shared/components/ReaderHost.svelte:122-133`) and in the copy citation, e.g. "(Aesch. Ag. 1203, Smyth 1926)" (`shared/lib/edition-citation.ts:24-31`).
- A lacuna renders as "⁂ lacuna ⁂" (`Reader.svelte:5280-5286`).
- **Differences between editions are not shown.** The reader swaps whole texts. The only edition-difference mark is a tooltip when a translation's speaker differs from its Greek (`Reader.svelte:4732`).
- The feature sits behind two flags: `PUBLIC_EDITIONS=1` in the app (`app/src/components/ReaderShell.astro:203`) and `DRAMA_EDITIONS=1` for the edition runs in the ship build (`scripts/build-public.mjs:112-118`); the ship command sets both (`app/wrangler.jsonc:7`).

**Licensing and gates.**

- Each edition records its licence in the manifest: the text's status (`public-domain-us`) apart from the encoding's (`cc-by-sa-4.0`), with credit and source URL (`agamemnon.yaml:390-394`).
- A fail-closed allowlist, `greek_editions:` in `pipeline/drama_pipeline/public_domain_translations.yaml:242+`, holds entries by edition id, editor, year and status, each listing the source files it covers (e.g. `:320-324`; Smyth's Loeb has one entry per play file). Preflight requires exactly one matching entry, a fingerprint, valid pairs, and a valid concordance for every built edition (`preflight.py:2848-2945`).
- The attribution page lists each play's Greek editions and the Perseus licence (`app/src/pages/attribution.astro:104`, `:203-213`). Perseus editions carry "· Perseus Digital Library, CC BY-SA 4.0" in the reader.
- The drama CLAUDE.md rule "Greek editions match the scan" (John, 2026-10-01): every reading that differs from the printed page is corrected, with the page named.

## 2. Homer's Greek today

- **Iliad:** Allen's editio maior (Oxford, 1931), from the TLG, committed as `corpus/greek/Iliad.tsv` (CC0 for our encoding, `sources/INVENTORY.md:13`). Il. 8.548 and 550–52, which Allen omits, are supplied from the Perseus OCT and bracketed (`stage1_tlg_iliad.py`). Gaps kept: 9.458–61, 11.543, 14.269 (`manifests/Iliad.yaml`, `expected_line_gaps`).
- **Odyssey:** the Perseus file `tlg0012.tlg002.perseus-grc2.xml`, the Perseus encoding (CC BY-SA 4.0) of Murray's Loeb Greek (1919).
- **Book JSON:** `<work>/book-NN.json` holds one segment per book: `greek[]` lines (`n`, `text`, `tokens[]` with beta-code keys, optional `bracketed` and `sigla`), then `english`, `ross`, `third` and `overlays` for the four translations, then `apparatus`. Il. 9 is 513 KB.
- **Reader:** one Greek text per work. The translation picker and compare mode are in `shared/components/Reader.svelte` (`:139-157`, `:305-320`); the work registry is `shared/lib/works.ts:184-211`, where `greekEdition` and `greekSource` are single values.
- **Murray's readings:** `research-cache/loeb-murray-greek/murray-readings.jsonl`, gitignored. 869 records, one per verse: Iliad 838 lines whose words differ from Allen, plus 5 verses Murray prints that Allen lacks (9.458–61, 14.269); Odyssey 25 lines where the Perseus file departs from Murray's page, plus the 23.48/49 numbering record. Every reading is transcribed from the 1919 or 1924–25 page images (vol. 1 of the Iliad in a 1928 reprint from the 1924 plates, per the translator report), read twice (Opus, then Codex), with the scan, leaf, page and Murray's footnote (87 rows carry one, counted 2026-12-03). 0 word differences on recheck; 5 accents corrected.

**What the readings do not cover (measured today).** The collation counted words only. Against the Digital Loeb text (Wyatt's 1999 revision, used only as a finder), Allen's Iliad differs in a further 3,019 lines in accents or case, and 2,978 in punctuation alone. None of those has been read on Murray's page, and many will be Wyatt's changes or DLCL typos rather than Murray's. Example: at 1.1 Murray prints ἄειδε, θεά, and Allen ἄειδε θεὰ. For the Odyssey the same count gives 612 and 1,412, against a text that is meant to be Murray's already. So the data can build Murray's *words* exactly, but not his accents and punctuation.

**One thing a reader sees now.** At Il. 9.458–61 the site's Murray English translates the four lines Murray prints ("…that I should not be called a father-slayer amid the Achaeans"), while the Allen Greek beside it jumps from 457 to 462. At 1.350 the English says "wine-dark", translating Murray's οἴνοπα, beside Allen's ἀπείρονα.

## 3. Candidate editions and US licensing

US rules: published before 1931 is public domain as of 2026. A transcription we make from public-domain page images is our own. Perseus encodings are CC BY-SA 4.0.

| Edition | Pairs with | Digital text | US status | Verdict |
|---|---|---|---|---|
| Allen, *Homeri Ilias* (1931) | Butler, Pope, Kosmos (reference) | TLG, committed | 1931: enters the US public domain on 1 Jan 2027. In use now by John's 2026-07-17 decision (the manifest comment's "pre-1931 cutoff met by one year" has the year wrong) | Stays the reference |
| **Murray, Loeb *Iliad* (1924–25)** | Murray's English | None free. Built from Allen plus the 843 page-read readings | PD | **Recommended: the first edition** |
| Murray, Loeb *Odyssey* (1919) | Murray's English | It is the site's Odyssey Greek already (Perseus) | Text PD; encoding CC BY-SA 4.0, credited | No second edition. Correct the 25 lines in place instead |
| Dindorf–Hentze, Teubner *Odyssey* (1891/1900) | Butler's *Odyssey* | Scans only; Greek OCR unusable | PD | Later, if at all: a full transcription. The Od. 9 sample found 12 readings in 566 lines, none clearly changing Butler's English |
| Monro–Allen OCT *Iliad* (1908–20) | Nothing | Perseus `tlg0012.tlg001.perseus-grc2` | Text PD; encoding CC BY-SA 4.0 | No. It is not Murray's text, and it differs from Allen in only 19 lines' letters |
| Leaf (1900), Ludwich (1902–07), Barnes (1711) | Nothing established | Scans only | PD | No. No translation is known to rest on them |
| Wyatt 1999, Dimock 1995 (Digital Loeb) | n/a | Subscription | In copyright | Never ships. Used only as a finder |
| West, van Thiel, any print Landmark text | n/a | n/a | In copyright, or excluded by rule | Never |

Butler's *Iliad*, Pope and the Kosmos revision name no Greek text, so they stand beside the reference, as untied translations do on the plays site.

Before anything ships, the Murray readings must move into the repo, since the build reads only committed files (`corpus/greek/` is the model). They hold no DLCL text: every `murray` string is from the PD pages, and the `site` field is Allen's line, already committed.

## 4. How it maps onto Homer's data and lineation

Homer is simpler than the plays in the way that matters: **every candidate keeps the vulgate numbering.** Murray's line set is Allen's with three declared exceptions. So Homer needs no concordance and no text matching. Line *n* in one edition is line *n* in the other.

The exceptions, each declared in the manifest and checked by preflight. Nothing is renumbered:

- **Il. 9.458–61, 14.269.** Murray prints them, unbracketed, with footnotes ("not found in the mss. of the Iliad, are given by Plutarch"; "omitted in most MSS."). In Murray's edition they are lines with those numbers. Allen's `expected_line_gaps` stay as they are for the reference.
- **Il. 8.548, 550–52.** Allen omits them; the site supplies them bracketed. Murray prints them as text, unbracketed, with a footnote. In Murray's edition they lose the brackets.
- **Od. 23.48/49.** Murray has no 48 and numbers the next verse 49; the site calls it 48. This is a vulgate lineation question for John (check the OCT page first). It does not touch the Iliad plan.
- **Od. 9.483.** Murray prints it in a footnote, not the text. Odyssey only.

**Recommended data shape: whole books, as on the plays site.** `iliad/ed/murray/book-NN.json` in the reference's exact segment shape, plus `iliad/ed/murray/edition.json`. The reader swaps the whole book in, as the plays reader does. Why whole books and not a line overlay:

- Many consumers read `greek[]` and its tokens directly: the word popup, the SSR token rebuild (`tokenFromEl`), scansion and the copy citation. A swapped book needs no change to any of them. An overlay would need every one taught to merge.
- The cost is storage: about 12 MB more on R2 for the Iliad, inside the free tier.

As on the plays site, the edition's books carry the Greek and Murray's English only. Search, lemma pages, repetitions, epithets, scenes and the maps stay on the reference text. The reader would note this where it matters: a search hit opens in the reference.

**Two ways to build Murray's text.** John chooses (question 2).

- **(A) Murray's words now.** Take Allen's line and replace the 838 lines with Murray's page reading; add the five verses; drop the brackets at 8.548–52. Every word is Murray's. The other lines keep Allen's accents and punctuation, so the edition must not be called Murray's text outright. Label: "Murray's readings (Loeb, 1924–25) on Allen's text".
- **(B) Murray's text, to the scan.** First read the remaining flagged lines (about 3,000 accent, 3,000 punctuation) on Murray's page, by the method that checked the 869: Codex on crops, cross-checked. At ~10k tokens a row that is ~60M Codex tokens for the Iliad alone, spread over many five-hour Codex windows. Then the edition meets the plays rule, "the scan is our ground truth". A cheaper middle path: check only the 3,019 accent flags and take punctuation as is.

A ships first and B can upgrade it later without a change to the data shape. The label changes when B is done.

## 5. What to port from the plays site

Port, with Homer's own code paths:

1. `edition-state.ts` logic: each translation's `edition`, the matched-pairs rule, the compare rule. In Homer only Murray (Iliad) has an edition. Butler, Pope and Kosmos get the reference.
2. A Greek-text list in the translation picker, and the Greek-only `<select>` when a work has more than one edition.
3. `?ed=` in the URL, left out at the default. Place-keeping needs no concordance: the same line number, always.
4. The edition's short name in the controls strip, on the book's title area and in the copy citation ("Il. 1.350, Murray 1924").
5. Attribution: one line per edition, with its source and licence (the readings' scans; Allen; Perseus for the Odyssey).
6. A preflight block on the plays' model: an allowlist entry per edition, a line-set check (reference set ± declared exceptions), a check that every replaced line has page evidence, and a check that each built edition is declared.
7. The `PUBLIC_EDITIONS` flag, so the build can ship dark first.

**Homer adds what the plays lack: the differences shown.** The plays swap texts silently. For Homer the differences are the point (1.350, 9.458–61), and we know each one exactly. Proposal (question 4): in Murray's edition, a small gutter mark on each line that differs from Allen. Clicking it shows Allen's reading and Murray's footnote, if he has one. In the reference, the same mark at those lines shows Murray's. Option: mark only the 340 lines whose letters differ, which is where the English can differ, and leave the 498 word-division and elision lines unmarked.

Do not port: the concordance, `anchor_map`, `edition_only` speakers and the lacuna placeholder. Homer has none of those problems. The header popover belongs to the plays' redesign. Homer's redesign is on hold (`claude/redesign-hillclimb`), so this work extends the current picker in `Reader.svelte` and avoids those branches.

## 6. What the pipeline needs

1. `corpus/greek/murray-iliad-readings.jsonl` (name to settle): the Iliad rows of `murray-readings.jsonl`, committed, with a README stating the method and licence (question 5).
2. A `greek_editions:` block in `manifests/Iliad.yaml`: id `murray-loeb`, label, editor, years, licence (`public-domain-us`; source: archive.org page images, transcribed), `pairs: [murray]`, declared exceptions (adds 9.458–61 and 14.269; unbrackets 8.548, 550–52).
3. A stage-1 step that builds the edition's Greek lines: the reference lines with the readings applied. It asserts each reading's `site` string equals Allen's line before replacing it, so a later change to `Iliad.tsv` fails loudly instead of being overwritten.
4. Stages 3–4 (tokenize, morphology) on the edition's lines. Murray's forms that Allen lacks (ἔδδεισεν, ὑπέδδεισαν, σόον, ἑοῖο) may have no Morpheus analysis. Gate: list every token with no analysis, so each gets an entry in `morphology_overrides.json` or a recorded "none" (no silent blanks).
5. Stage 7 emits `iliad/ed/murray/book-NN.json` and `edition.json`; `manifest.json` gains a `greekEditions` list.
6. `build:public` and the R2 upload include `ed/`. Remember the CLAUDE.md gotchas: a re-emit must be followed by the apparatus re-merge and the 48/48 scenes check, and `speeches.json` must be restored.
7. Preflight as in §5.6.
8. Scansion: the edition's changed lines (ἔδδεισεν scans differently, which is the point of the δδ) are re-scanned from the edition's tokens or left without a scansion mark, never shown with Allen's.

## 7. Phases

- **P0. Decisions.** John answers §8.
- **P1. Odyssey corrections (separate PR, small).** Fix the 25 Perseus lines from Murray's page, each a recorded fix naming the page. Decide 23.48/49. No editions feature needed.
- **P2. Pipeline.** §6, behind the edition block. Gate: line-set check, readings applied 843/843, the unanalysed-token list empty or recorded, pytest, preflight 0 errors, 48/48 scenes.
- **P3. Reader.** §5, behind `PUBLIC_EDITIONS`. Gates: vitest in `shared/` and `app/`; a functional check that 1.350 shows οἴνοπα in Murray's edition and ἀπείρονα in Allen's, that 9.458–61 appear in Murray's and not in Allen's, that `?ed=` round-trips, and that keyboard access to the tokens still works in both.
- **P4. Review.** A cross-family review (Codex on the code, Grok on a data sample against the page images), then John's look in both themes.
- **P5 (optional).** Option B: the accent and punctuation pass that lets the label say "Murray's text".

## 8. Questions for John (answered 2026-12-03; see §9)

1. **Scope.** Is Murray's Iliad as a switchable Greek edition, plays-style, what you want? Or only the earlier proposal, marks on Allen's text showing Murray's readings? Or both?
2. **Accuracy bar.** Ship (A), Murray's words on Allen's accents and punctuation, labelled so? Or first do (B), the page check of about 6,000 more flagged lines, so it is Murray's text to the scan as on the plays site?
3. **Default Greek.** Murray is the Iliad's default translation. Under the plays rule a reader who opens the Iliad sees Murray's Greek, not Allen's. Is that right? Or does Allen stay the default, with Murray's Greek a choice?
4. **Showing differences.** Mark the lines that differ (all 838, or only the 340 where letters differ)? Or swap texts silently, as the plays site does?
5. **Committing the readings.** May the Murray readings, transcribed from archive.org scans of public-domain pages, go into the repo, and under what licence (CC0, like `corpus/greek/`)?
6. **Odyssey.** Correct the 25 Perseus lines in place from Murray's page, as P1 above? And Od. 23.48/49: check the OCT page and then decide the number?
7. **Butler's Odyssey Greek (Hentze).** Leave it as a credit line, or plan a full transcription later?

## 9. Decisions (John, 2026-12-03)

1. **Scope: a switchable edition.** Murray's Iliad Greek as a second edition, plays-style, paired with Murray's English.
2. **Accuracy bar: (A), Murray's words now, labelled.** Murray's 843 page-read lines on Allen's text, labelled "Murray's readings (Loeb, 1924–25) on Allen's text". The accent and punctuation pass (B, P5) stays optional for later.
3. **Default Greek: Murray's, by matched pairs.** Murray's English comes with Murray's Greek; Butler, Pope and Kosmos come with Allen. A reader opening the Iliad sees Murray's edition.
4. **Differences: mark the 340 lines whose letters differ.** The 498 word-division and elision lines are not marked.
5. **Readings: commit them, CC0.** Beside `corpus/greek/Iliad.tsv`, with a README giving the method and scans.
6. **Odyssey: fix the 25 lines; check 23.48.** A separate small PR corrects the 25 Perseus lines from Murray's page, each fix naming the page. For 23.48/49, check the OCT page first, then bring John the lineation call.
7. **Hentze: a credit line only.** No second Odyssey edition.

What decision 3 changes in the plan. Because Murray's edition is the Iliad's default view, it cannot be a thin side copy as on the plays site:

- The edition's books carry the full apparatus (scenes, places, speeches, the map data), the same as the reference's. This works because the line numbers are the same.
- The pre-rendered Iliad pages (SSR, and the SEO pages that quote the Greek) render Murray's edition by default. Choosing Butler, Pope or Kosmos swaps in Allen's book.
- Search, lemma pages, repetitions and epithets stay on Allen's text. A hit opens at the same line number in whichever edition the reader is in. The search page says which text it searched.
- The default label, in the controls strip and the copy citation, names Murray's readings, so no one takes them for Allen's text.
