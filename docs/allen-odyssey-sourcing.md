# Allen's Odyssey: sources and plan (research, 2026-12-07)

John, 2026-12-07: "let's source allen's odyssey". Research only: nothing was
downloaded and nothing in the pipeline was changed. Downloads, the copyright
judgment, and any build or deploy wait for John.

## The edition

T. W. Allen, *Homeri Opera*, Oxford Classical Texts (Oxford: Clarendon Press).
Tomus III, *Odysseae libros I–XII continens*; Tomus IV, *Odysseae libros
XIII–XXIV continens*. First edition 1908 (vol. IV reprinted 1913). Second
edition (*editio altera*): vol. III 1917, vol. IV 1919. The title-page versos
of the scans below list the later printings:

- vol. III: "Second edition 1917. Reprinted 1925, 1930, 1939, 1950, 1954, 1957, 1962"
- vol. IV: "Second edition 1919. Reprinted 1927, 1931, 1939, 1951, 1955, 1958"

Both say only "Reprinted". Vol. V in the same set says "1946 (with
corrections)", so the press did mark corrected printings; vols. III–IV carry
no such mark.

## Page images found

| Volume | Printing | Where | Images | US status |
|---|---|---|---|---|
| III (Od. 1–12) | 2nd ed. 1917, **1957 printing** | [archive.org homerioperarecog03homeuoft](https://archive.org/details/homerioperarecog03homeuoft) (Univ. of Toronto, 400 ppi; catalogued as "1908", wrongly) | 254 | see below |
| IV (Od. 13–24) | 2nd ed. 1919, **1958 printing** | [archive.org homerioperarecog04homeuoft](https://archive.org/details/homerioperarecog04homeuoft) (Univ. of Toronto, 400 ppi; catalogued as "1908", wrongly) | 240 | see below |
| III | 2nd ed. 1917, 1962 printing | [archive.org homeriopera03home](https://archive.org/details/homeriopera03home) (Univ. of Connecticut, 500 ppi; catalogued as "1912") | 254 | see below |
| IV | 2nd ed. 1919, 1958 printing | [archive.org homeriopera04home](https://archive.org/details/homeriopera04home) (Univ. of Connecticut, 500 ppi; catalogued as "1912") | 238 | see below |
| III | printing not checked | HathiTrust [uc1.aa0013658349](https://babel.hathitrust.org/cgi/pt?id=uc1.aa0013658349) (Univ. of California), record [001844796](https://catalog.hathitrust.org/Record/001844796) | ? | HathiTrust: pdus, full view |
| IV | printing not checked | HathiTrust [uc1.31158001293322](https://babel.hathitrust.org/cgi/pt?id=uc1.31158001293322) (Univ. of California), same record | ? | HathiTrust: pdus, full view |
| III, IV | catalogued 1962, 1958 | SLUB Dresden [id416762328](http://digital.slub-dresden.de/id416762328), [id416763472](http://digital.slub-dresden.de/id416763472) (listed by the [Perseus catalog](https://catalog.perseus.org/catalog/urn:cts:greekLit:tlg0012.tlg002.opp-grc2)) | ? | not checked |

Not found: any scan of a printing before 1931 (1917, 1919, 1925, 1927, 1930).
Google Books lists the 1919 vol. IV with no preview; its API refused further
queries (daily quota). HathiTrust and SLUB block automated readers with a bot
check, so the two UC copies and the SLUB copies need a person to open them and
read the verso. If either UC copy is a printing before 1931, it is the cleanest
source.

Also not found: any free digital text of Allen's Odyssey. Perseus's
canonical-greekLit has only the Murray Greek (grc2). TLG 0012.002 is von der
Mühll (1962). The Chicago Homer uses the Perseus (Loeb) text.

The archive.org "1908" label on the Toronto scans is wrong: their title pages
read *editio altera*. `manifests/Odyssey.yaml` (`greek_line_number_fixes`,
the 23.48 note) cites leaf n190 of homerioperarecog04homeuoft as "Allen,
Homeri Opera IV, 1908"; it is the 1958 printing of the 1919 second edition.
The reading it reports (48 printed, margin 50 at ἀθρόοι) still stands.

### US status: the facts for John's judgment

- The text was first published in 1917 (vol. III) and 1919 (vol. IV), before
  1931, so it is in the US public domain as of 2026.
- Every open scan is a later printing (1957, 1958, 1962) marked "Reprinted",
  without "with corrections". A reprint of unchanged text creates no new US
  copyright. The risk is silent plate corrections in later printings; a
  corrected misprint is not new authorship, but the edition's label should
  name the printing read, as the Murray Iliad's does ("a 1928 reprint of the
  1924 plates").
- Toronto's "NOT_IN_COPYRIGHT" flag is the Canadian rule (Allen died 1950;
  life + 50). It says nothing about US status. The US case rests on the
  1917/1919 dates above.
- HathiTrust marks all ten copies on record 001844796, UConn's 1958 and 1962
  printings included, "pdus" (public domain in the US) with full view.

## OCR or transcription?

The Toronto scans carry Tesseract OCR with Greek. A sample, Od. 13.1–200
(vol. IV), matched against the site's Murray Greek:

- The OCR is good enough to find differences, not good enough to publish. It
  drops breathings on capitals, splits ψιλή from the letter, and falls into
  Latin letters on some lines ("terpdopor" for τετράοροι, "ein" for εἴη).
- Ignoring accents, breathings and punctuation (the rule the Murray Iliad
  edition used), 57 of 178 matched lines differ. About 20 are Latin-letter
  noise and about 20 are split breathings, both easy to filter. About 12 are
  real readings: 13.48 ἔειπε, 13.105 ἔασι, 13.125 αὖ, 13.129 τίουσι, 13.163
  θῆκε, 13.170 οὐ, 13.173 φάσκε and ἀγάσεσθαι, 13.196 τηλεθάοντα, 13.197
  ἔσιδε, and others. That is about 7% of lines.
- Allen's apparatus also shows a reading the OCR lost in the text: at 13.4 he
  prints ἵκεο where Murray has ἵκευ. Lines the OCR garbles must go to the
  page images, not be dropped.

**Recommendation: transcribe only the lines where Allen differs from the
site's Murray text, as was done for the Murray Iliad.** Use the OCR to choose
the lines; read every chosen line on the page image twice (two model
families); audit a random sample of unchosen lines on the images to measure
what the OCR filter misses. A full transcription of 12,110 lines would repeat
the 93% that is the same.

Expected size: about 750–850 readings (the Murray Iliad has 836 for 15,693
lines), plus the three added verses below. `corpus/editions/murray-iliad.jsonl`
is 400 KB for 836 readings, so expect `corpus/editions/allen-odyssey.jsonl`
at 350–450 KB.

## Lineation against manifests/Odyssey.yaml

The site's Odyssey has 12,107 lines; the vulgate has 12,110. The manifest's
three expected gaps are lines Murray omits. Allen prints all three, as OCR read
from the scans:

| Line | Murray (site) | Allen | Where |
|---|---|---|---|
| 10.456 διογενὲς Λαερτιάδη, πολυμήχαν᾽ Ὀδυσσεῦ | omitted | printed (margin 455 on the line before) | vol. III |
| 16.101 ἔλθοι ἀλητεύων· ἔτι γὰρ καὶ ἐλπίδος αἶσα | omitted | printed (margin 100 on the line before) | vol. IV |
| 23.48 αἵματι καὶ λύθρῳ πεπαλαγμένον ὥς τε λέοντα | omitted, and 49 numbered 48 (fixed by `greek_line_number_fixes`) | printed | vol. IV leaf n190 |

So an Allen edition adds three verses to the site's spine, the way the Murray
Iliad adds 9.458–461 and 14.269. The OCR cannot show square brackets
reliably; whether Allen brackets any of these, or any other line, needs the
page images. No other numbering difference turned up in the sample, but only
a full pass can show that.

## What the build already has

The Iliad's Murray edition is the model (`manifests/Iliad.yaml`
`greek_editions`, `pipeline/homer_pipeline/editions.py`,
`shared/lib/works.ts` `ILIAD_EDITIONS`). Code changes for the Odyssey:

- `editions.py` names the added-verse kind `murray-adds` (lines 97, 123); it
  needs a general name, or an `allen-adds` beside it.
- If Allen brackets lines Murray does not, the build needs a `bracket`
  counterpart to `unbracket`.
- `works.ts`: an `ODYSSEY_EDITIONS` list behind `PUBLIC_EDITIONS`, with Allen
  paired to no translation (or to Butler, whose 1900 text predates both).
- `manifests/Odyssey.yaml`: a `greek_editions` block with `adds` for 10.456,
  16.101 and 23.48.

## Plan and cost

1. **Downloads (John's go-ahead).** Toronto scans: processed page images
   `homerioperarecog03homeuoft_jp2.zip` (88.8 MB) and
   `homerioperarecog04homeuoft_jp2.zip` (83.7 MB), plus the hOCR with line
   positions (12.4 MB, 12.1 MB). About 197 MB, kept out of git like the other
   scans. Before that, John opens the two HathiTrust UC copies to see if
   either is a printing before 1931; if so, use it instead.
2. **Aligner (local script, no model cost).** Match OCR lines to the site's
   lines by book and margin number; compare letters only; filter the known
   noise. Expected output: 2,000–3,000 lines to check, about 20–25% of the
   poem.
3. **Reading pass 1 (Codex).** Page images of the flagged lines, about 420
   text pages. Writes candidate readings in the `murray-iliad.jsonl` shape,
   with scan, leaf and printed page. Roughly 1.5–2 M tokens.
4. **Reading pass 2 (Grok or Claude, the other family).** Rereads every
   candidate on the image, plus a random audit of 300 unflagged lines.
   Roughly 1–1.5 M tokens.
5. **Build (Codex implements, Claude checks).** The four code changes above,
   tests, preflight. About a day's lane.
6. **John's gates:** copyright judgment on the printing; edition label (for
   example "Allen 1917–19, printing of 1957–58"); whether Allen stays a second
   edition beside Murray or becomes the Odyssey's main Greek, to match the
   Iliad. Deploy is his call.

Budget (board at session start): Claude/Opus 93% used, Codex 78%, Grok 78%
(Grok resets 2026-12-08, Codex 2026-12-12). Steps 3–4 fit best after the Grok
reset.
