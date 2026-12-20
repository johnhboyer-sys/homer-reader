# Word-hover pilot for Homer: the fair test of prompt v7 (2026-12-19)

This folder holds the test harness for word-hover alignment in Homer. It copies the Plato pilot's fair test (plato-reader, branch `claude/aligner-guide-1797349471`, `docs/mockups/2026-12-12-word-hover-pilot/`, `GUIDE-TEST-cr43.md`): we run prompt v7 on passages the prompt has never seen and score where the English links fall against Ugarit's expert alignments. The gold has no Literal, Loose or Supplied, so the test scores link placement only. No aligner has been run yet.

## Files

- `prep.py` cuts the passages from the live book files into the Plato cut format. Token ids are `<book>.<line>.<token>` (`1.1.0`), the token number being its index in the live line.
- `il1a.json` … `il1f.json` are Iliad 1.1–268 in six parts; `il1a` is also the single Iliad test cut. `od1a.json` is Odyssey 1.1–50. They are committed and never re-cut, because every alignment points at their word numbers.
- `prompt_v7.py` writes the prompts to `prompts/<cut>.txt` (kept out of git by the folder's `.gitignore`). It is Plato's v7 with only the framing changed: Homer's Greek, Murray named as translator, ids by book, line and token, and LSJ, Autenrieth and Cunliffe as the lexicons. The Apology example and the construction table are unchanged. It prints the batch form, with no tool lines, because the grammar and lexicon packs are not on this machine. With the Plato framing put back, it gives Plato's `prompt_v7.py ap17 --batch` byte for byte.
- `table.py` and `construction-table.json` are copied unchanged from the Plato pilot.
- `ugarit_gold.py` maps Ugarit's links onto our ids and word numbers and writes `ugarit-<cut>.json` (`{"S", "P", "greek", "english"}`, ids and indices only) and `ugarit-od-annotators.json` (each Odyssey annotator's links). It prints the coverage and the annotators' agreement.
- `score_links.py` scores a run against the gold: precision against S ∪ P, recall against S, and alignment error rate (AER, lower is better), for Literal links, Literal + Loose, and all three lists.
- `check_align.py` and `test_check_align.py` are the Plato checker and its tests, copied unchanged except for usage lines.
- `verify.py` checks the cuts, the gold and the scorer (below).

## Commands

```
python3 -I prep.py iliad iliad-01.json          # writes il1a.json ... il1f.json
python3 -I prep.py odyssey odyssey-01.json      # writes od1a.json
python3 -I prompt_v7.py --all                   # writes prompts/<cut>.txt
python3 -I ugarit_gold.py <Alignment-Gold-Standards> <manual-alignments>
python3 -I verify.py iliad-01.json odyssey-01.json
python3 -I test_check_align.py
python3 -I check_align.py il1a <run.json>
python3 -I score_links.py il1a <run.json> ...
```

The book files come from `https://homer-data.johnhboyer.com/{iliad,odyssey}/book-01.json`.

## The cuts

Each part ends at a Greek full stop or question mark at the end of a line, at or under about 370 tokens. The English runs from the end of the part before to a sentence end checked by hand against the Greek. The only thing taken out of Murray's English is the footnote markers (`[^1.1.1]` and the like); the book file carries the markers but not the notes. The edition's bracketed lines are kept and listed in each cut's `bracketed` field.

| cut | lines | Greek tokens | English words | markers stripped | bracketed lines |
|---|---|---|---|---|---|
| il1a | Il. 1.1–52 | 366 | 595 | 3 | 1.29–31 |
| il1b | Il. 1.53–100 | 361 | 545 | 0 | 1.96 |
| il1c | Il. 1.101–147 | 348 | 543 | 1 | 1.110, 1.133, 1.139 |
| il1d | Il. 1.148–192 | 346 | 506 | 0 | 1.192 |
| il1e | Il. 1.193–232 | 299 | 479 | 1 | 1.195–96 |
| il1f | Il. 1.233–268 | 267 | 428 | 0 | none |
| od1a | Od. 1.1–50 | 354 | 549 | 1 | none |

## The gold

For the Iliad we use Ugarit's grc-eng gold standard, sentences 0–147 (Il. 1.1–268). Its English is Perseus's Book 1 of Murray (`sources/perseus/tlg0012.tlg001.perseus-eng3.xml`), a light modernisation of the 1924 text that names no reviser; it is not Wyatt's 1999 revision. Every word of Ugarit's English matches it. The scored test uses cuts made with that English (`prep_perseus.py` → `ilp1a` … `ilp1f`), so the model aligns the same translation the annotators did: Greek 100%, English 99.8–100% covered. The `il1a` … `il1f` cuts carry the site's 1924 Murray; mapped onto them the gold covers only 56–79% of the English, so their scores leave out Murray's archaic words. S is their Sure links; P is Sure and Possible.

For the Odyssey we use four separate annotators' alignments of Od. 1.1–50 against Murray's 1919 English, our own text. S is the links at least three of the four made; P is the links any of them made.

| cut | Greek covered | English covered | S | P |
|---|---|---|---|---|
| il1a | 366/366 (100%) | 469/595 (78.8%) | 419 | 469 |
| il1b | 361/361 (100%) | 385/545 (70.6%) | 346 | 404 |
| il1c | 348/348 (100%) | 325/543 (59.9%) | 279 | 342 |
| il1d | 346/346 (100%) | 284/506 (56.1%) | 237 | 278 |
| il1e | 299/299 (100%) | 285/479 (59.5%) | 250 | 292 |
| il1f | 267/267 (100%) | 293/428 (68.5%) | 261 | 309 |
| od1a | 354/354 (100%) | 549/549 (100%) | 406 | 629 |

Iliad links: 2957 in Ugarit, 2097 kept, 858 dropped because the English word is not Murray's, 2 dropped on punctuation. Odyssey links: 1899 across the four annotators, 1895 kept, 4 dropped on punctuation.

The Iliad's uncovered English is mostly Murray's archaic forms and the function words around them: thou 52, of 41, that 34, and 27, the 26, thee 25, thy 21, to 19, I 17, spake 16, be 15, for 14, not 12 (1055 words, 380 types). The scorer counts only covered words, so on the Iliad the test says little about how the aligner handles "thou", "do thou" and the like. The Odyssey covers them.

The human ceiling on the Odyssey, as AER between annotators (each pair, one taken as gold with S = P):

| | 28466 | 28451 | 28458 |
|---|---|---|---|
| 28447 | 0.132 | 0.178 | 0.201 |
| 28466 | | 0.217 | 0.175 |
| 28451 | | | 0.145 |

Each annotator against the other three (S = links two of the three made, P = links any made): 28447 0.114, 28466 0.146, 28451 0.081, 28458 0.098. These are the numbers to set a model's AER against.

## Parrish Odyssey 5 test

This test scores an aligner against a second human alignment: Amelia Parrish and Gregory Crane's word alignment of all of Odyssey 5, made for Perseus's Beyond Translation site. The aligner gets Parrish's English and the Greek Parrish aligned it to, so it is a test of aligning skill, not of our site's text. Parrish's English is a literal translation, one English line for each Greek line. Her Greek is Perseus's `tlg0012.tlg002.perseus-grc2` (Murray's 1919 text), which is also `sources/perseus/tlg0012.tlg002.perseus-grc2.xml` here.

The alignment was made by hand. The source document (`backend/data/raw/homer-parrish/od-5-content.xml`, headed "A.T. Murray edit") puts each English word or phrase before the Greek she typed in brackets, `[0]` for English with no Greek, and about 500 brackets carry a parse note ("3rd sg imperf ind mp: ὤρνυθ᾽").

None of these files is committed. The beyond-translation-site repository states no licence, so the cuts, the gold and the prompts made from them stay on this machine (`.gitignore`). The scripts are committed.

- `prep_parrish.py` writes `od5a.json` … `od5j.json`. Token ids are `5.<line>.<k>`. Scaife-viewer numbers each line's tokens by splitting its text on spaces (`t1`, `t2` …), and our `k` is that number less one. Each part ends at a Greek line ending in `.`, `;` or `·` and holds at most 370 Greek tokens.
- `parrish_gold.py` writes `parrish-od5a.json` … in the format of `ugarit-<cut>.json`. Parrish's links have no Sure or Possible, so S and P are the same.
- `score_parrish.py` is `score_links.py` reading `parrish-<cut>.json`.

```
python3 -I prep_parrish.py <beyond-translation-site> ../../../sources/perseus/tlg0012.tlg002.perseus-grc2.xml [odyssey book-05.json]
python3 -I parrish_gold.py <beyond-translation-site>
python3 -I score_parrish.py od5a <run.json> ...
```

The gold covers every Greek token and every English word, because they are the texts Parrish aligned. Of the 4,399 records, 3,348 link English to Greek and 1,051 mark English she left unlinked. A Greek token she linked to nothing counts as a word with no English, so a model that links it loses precision.

| cut | lines | Greek tokens | Greek unlinked | English words | English unlinked | links |
|---|---|---|---|---|---|---|
| od5a | Od. 5.1–49 | 365 | 15 (4.1%) | 607 | 124 (20.4%) | 506 |
| od5b | Od. 5.50–102 | 366 | 26 (7.1%) | 627 | 127 (20.3%) | 516 |
| od5c | Od. 5.103–153 | 366 | 9 (2.5%) | 658 | 112 (17.0%) | 568 |
| od5d | Od. 5.154–200 | 358 | 24 (6.7%) | 603 | 110 (18.2%) | 515 |
| od5e | Od. 5.201–251 | 370 | 31 (8.4%) | 642 | 112 (17.4%) | 555 |
| od5f | Od. 5.252–299 | 352 | 30 (8.5%) | 607 | 127 (20.9%) | 502 |
| od5g | Od. 5.300–350 | 370 | 24 (6.5%) | 672 | 141 (21.0%) | 543 |
| od5h | Od. 5.351–399 | 359 | 28 (7.8%) | 604 | 127 (21.0%) | 502 |
| od5i | Od. 5.400–449 | 367 | 23 (6.3%) | 623 | 129 (20.7%) | 509 |
| od5j | Od. 5.450–493 | 350 | 32 (9.1%) | 557 | 111 (19.9%) | 462 |
| all | Od. 5.1–493 | 3623 | 242 (6.7%) | 6200 | 1220 (19.7%) | 5178 |

Parrish leaves unlinked most English that spells out a Greek form: the 328, he 121, a 83, his 58, I 49, of 45, it 44. Prompt v7 calls such English Literal and links it, so on this gold a v7 run loses precision there by design. The unlinked Greek is mostly particles: δʼ 53, τʼ 22, δέ/δὲ 31, δή/δὴ 23, καί 12, ἄρα/ἄρʼ 15. She links 53 Greek tokens in two records, where the English splits them (οὐδʼ at 5.43 is "and" in one and "did not" in the other).

Perseus's Greek and our live book file differ at one token. At Od. 5.312 Perseus has νῦν δέ λευγαλέῳ, without με; the site has νῦν δέ με λευγαλέῳ. Parrish's "for me" there is unlinked, which shows she aligned Perseus's text. The cuts keep Perseus's.

Checks, all passing: each cut's Greek is Perseus's tokens in order, each once, and the parts together are all of Book 5; the parts' English, joined, is all of Parrish's; a planted output with one unit per Parrish record scores AER 0 on every cut, and one added wrong link raises it; `check_align.py` runs on it.

Sources:

Parrish, Amelia, and Gregory Crane. "Odyssey Word Alignment" (Odyssey 5) and "Towards a grammatically literal translation of the Odyssey, starting with Odyssey 5" (`tlg0012.tlg002.parrish-eng1`). *Beyond Translation*. Perseus Digital Library. Data from [scaife-viewer/beyond-translation-site](https://github.com/scaife-viewer/beyond-translation-site), commit 5481e95, 2025-03-04: `backend/data/annotations/text-alignments/odyssey-word-alignment-parrish-998078bc3bab42978b47fa8e8b852cae.json`, `backend/data/library/tlg0012/tlg002/tlg0012.tlg002.parrish-eng1.txt`, `backend/data/raw/homer-parrish/od-5-content.xml`. The repository states no licence.

Token numbering: `Token.tokenize` in `atlas/scaife_viewer/atlas/models.py`, [scaife-viewer/backend](https://github.com/scaife-viewer/backend), commit 3328a96, 2026-04-16.

Homer. *The Odyssey*. Edited by A. T. Murray. Perseus Digital Library, `tlg0012.tlg002.perseus-grc2` ([PerseusDL/canonical-greekLit](https://github.com/PerseusDL/canonical-greekLit)), from Homer, *The Odyssey*, translated by A. T. Murray, Loeb Classical Library (London: William Heinemann; New York: G. P. Putnam's Sons, 1919).

## Parrish Iliad 1.1–268 test

This test scores an aligner against Amelia Parrish's word alignment of Iliad 1 for Beyond Translation, on the lines the `ilp1` cuts score against Ugarit. The `ilq1` cuts (Il. 1.269–611) use the same alignment; the two tests share their scripts. The cuts are `ilr1a` … `ilr1f`, on the same lines as `il1a` … `il1f`, so the passages can be compared across the three tests. The aligner gets Parrish's English and Perseus's `tlg0012.tlg001.perseus-grc2` Greek (Murray 1924), the text her alignment names. Token ids are `1.<line>.<k>`, as for Od. 5.

None of the data files is committed (`.gitignore`): the repository states no licence.

```
python3 -I prep_parrish_ilq.py --cuts ilr1 <beyond-translation-site> ../../../sources/perseus/tlg0012.tlg001.perseus-grc2.xml [iliad book-01.json]
python3 -I parrish_gold_ilq.py --cuts ilr1 <beyond-translation-site>/backend/data/annotations/text-alignments <beyond-translation-site>
python3 -I score_parrish.py ilr1a <run.json> ...
```

Without `--cuts` the two scripts write the `ilq1` cuts, unchanged. `compare.py` lists the test as "Il. 1.1-268 Parrish raw" and "adjusted".

| cut | lines | Greek tokens | Greek unlinked | English words | English unlinked | links |
|---|---|---|---|---|---|---|
| ilr1a | Il. 1.1–52 | 367 | 22 (6.0%) | 672 | 113 (16.8%) | 563 |
| ilr1b | Il. 1.53–100 | 362 | 45 (12.4%) | 582 | 111 (19.1%) | 492 |
| ilr1c | Il. 1.101–147 | 348 | 36 (10.3%) | 637 | 125 (19.6%) | 528 |
| ilr1d | Il. 1.148–192 | 346 | 29 (8.4%) | 602 | 102 (16.9%) | 526 |
| ilr1e | Il. 1.193–232 | 299 | 18 (6.0%) | 552 | 98 (17.8%) | 475 |
| ilr1f | Il. 1.233–268 | 267 | 29 (10.9%) | 466 | 100 (21.5%) | 383 |
| all | Il. 1.1–268 | 1989 | 179 (9.0%) | 3511 | 649 (18.5%) | 2967 |

Things to know about the gold:

- Parrish has no English for 1.90b–91 (οὐδʼ ἢν Ἀγαμέμνονα εἴπῃς, ὃς … εἶναι). Those 11 Greek tokens are unlinked.
- She has no English line for 1.236. Its English sits on 234 and 235 ("will sprout", "For the bronze stripped it all around"). Her records never span two lines, so those words and all of 236's Greek are unlinked, and a correct link across the line break counts as wrong.
- Her English carries three stage directions in parentheses. The two at 1.29 ("again, emphasizing with tone and body language the pronoun “I”" and "Agamemnon emphasizes the next two words as a taunt") are linked; the one at 1.136 (19 words, "Agamemnon uses non-verbal communication …") is not.
- Seven English tokens hold no word (1.29, 43, 58, 93, 101, 136, 199) and get no word number. A spaced "--" counts as a word.
- 27 Greek tokens sit in two records.

Perseus's Greek and our live book file differ in reading at eight lines: τʼ ἄρ for the site's τάρ or ταρ (1.8, 65, 93, where Perseus has one token more), ὁ for ὃ (1.35), Κίλλαν for Κίλλάν (1.38), νηυσί for νηυσὶ (1.89) and τήνδε for τῆνδε (1.127, 134). The site brackets 1.29–31, 96, 110, 133, 139, 192 and 195–96; Perseus brackets none. The cuts keep Perseus's text.

Checks, all passing: the cuts hold every Greek token of 1.1–268 once, in Perseus's order; their English, joined, is Parrish's English for 1.1–268; a planted output with one unit per Parrish record scores AER 0 on every cut, and one added wrong link raises it.

## Checks (`verify.py`)

All pass: every Greek token of each cut appears once; the cuts' token ids and forms are the live book file's tokens in order; the parts' English, joined, is Murray's text with nothing lost or doubled; the gold covers 100% of each cut's Greek tokens and names only the cut's ids and word numbers; a planted perfect output (the sure links as units) scores AER 0 and one planted wrong link raises it; each prompt names every token id and word.

## Reference tools

`lex.py` and `gram.py` are for aligners working a hard case. `python3 -I lex.py il1a 1.1.0` prints the token's word in Cunliffe, then Autenrieth, then the LSJ, and marks each sense that cites this line. `--short` keeps only the sense headings and the citing senses. `python3 -I gram.py monro 176`, `gram.py smyth 1099` and `gram.py search <words>` read Monro and Smyth. Each tool stops with an error naming the file when a source is missing. The docstrings give the details.

The sources stay outside git, in `/home/user/homer-refs/` or the folder named by `$HOMER_REFS`.

- Cunliffe, *A Lexicon of the Homeric Dialect* (1924), is the repo's own copy, `sources/cunliffe/`. Provenance is in `sources/INVENTORY.md`.
- Autenrieth, *A Homeric Dictionary*, tr. Keep (New York: Harper, 1891), is `autenrieth/autenrieth.xml`. It is the Perseus TEI (text 1999.04.0073, 9,824 entries), taken on 2026-12-19 from https://raw.githubusercontent.com/gregorycrane/Homerica/d71ed43cc912d3e053cbb0dd6341f798ea058378/autenrieth.xml. The book is public domain in the US. The encoding is Perseus's, CC BY-SA. The Homerica repository states no licence of its own.
- The LSJ is `diogenes/grc.lsj.xml`, the Perseus LSJ (CC BY-SA) as shipped in Diogenes 4.7.2 (GPL). It was fetched on 2026-12-19 by `python -m homer_pipeline.inputs fetch` from https://github.com/pjheslin/diogenes/releases/download/4.7.2/diogenes-mac-arm64-4.7.2.zip, and it matches the pipeline's pinned hash. The same fetch brought `greek-analyses.txt`, which the tools do not read. `lex.py` writes an index of the LSJ beside it on first use.
- The parse table is `reader/iliad-analyses.json` and `reader/odyssey-analyses.json`, the reader's own files, taken on 2026-12-19 from https://homer-data.johnhboyer.com/iliad/analyses.json and `/odyssey/analyses.json`. It gives each form its lemma and its LSJ and Cunliffe keys.
- Monro, *A Grammar of the Homeric Dialect*, 2nd ed. (Oxford, 1891), and Smyth, *A Greek Grammar for Colleges* (1920), are the section files of the grammars repo, `grammars/data/monro/sections.jsonl` and `grammars/data/smyth/sections.jsonl`. The repo is github.com/johnhboyer-sys/grammars, cloned on 2026-12-19 at commit b0b20e3d70683e1e245d74d1bd4d697c93d6b8f8. Monro's text is the Dickinson College Commentaries edition, CC BY-SA 4.0. Smyth's is the Perseus TEI, CC BY-SA. The Monro text drops some of the print's line references (§ 176 quotes its examples without them).

No clean text was found for Seymour, *Introduction to the Language and Verse of Homer* (1885), or Pharr, *Homeric Greek* (1920). The archive.org copies (`homericlanguagev0000thom`, `homericgreekabo00phargoog`) have OCR in which the Greek is unreadable, and neither book is on Project Gutenberg or in Perseus.

## Sources

Ugarit Iliad gold: Palladino, Chiara, Farnoosh Shamsian, Tariq Yousef, David J. Wright, Anise d'Orange Ferreira, and Michel Ferreira dos Reis. "Translation Alignment for Ancient Greek: Annotation Guidelines and Gold Standards." *Journal of Open Humanities Data* 9 (2023): 22. https://doi.org/10.5334/johd.131. Data: Palladino, Chiara, Farnoosh Shamsian, and Tariq Yousef. *Translation Alignment: Ancient Greek to English. Annotation Style Guide and Gold Standard*. Version 1.0. Zenodo, 2022. https://doi.org/10.5281/zenodo.7362097. CC BY-SA 4.0, from [UgaritAlignment/Alignment-Gold-Standards](https://github.com/UgaritAlignment/Alignment-Gold-Standards) (`grc-eng/grc-eng-goldstandards.json`).

Ugarit Odyssey alignments: Palladino, Chiara, and Tariq Yousef. "To Say Almost the Same Thing? A Study on Cross-Linguistic Variation in Ancient Texts and Their Translations." *Digital Scholarship in the Humanities* (2023): fqac086. https://doi.org/10.1093/llc/fqac086. Files 28447, 28466, 28451 and 28458 from [UgaritAlignment/manual-alignments](https://github.com/UgaritAlignment/manual-alignments) (`dsh_files/`). That repository states no licence.

Homer. *The Iliad*. Translated by A. T. Murray. 2 vols. Loeb Classical Library. London: William Heinemann; New York: G. P. Putnam's Sons, 1924–25.

Homer. *The Odyssey*. Translated by A. T. Murray. 2 vols. Loeb Classical Library. London: William Heinemann; New York: G. P. Putnam's Sons, 1919.

Homer. *Iliad*, Book 1. Translated by A. T. Murray (1924), in the modernised form of the Perseus Digital Library's `tlg0012.tlg001.perseus-eng3.xml` (CC BY-SA). Ugarit's Iliad English and the English of the `ilp` cuts.

Prompt v7, the construction table and the checker: the Plato pilot, plato-reader branch `claude/aligner-guide-1797349471`, `docs/mockups/2026-12-12-word-hover-pilot/`.
