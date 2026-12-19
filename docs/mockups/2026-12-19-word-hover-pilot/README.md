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

## Checks (`verify.py`)

All pass: every Greek token of each cut appears once; the cuts' token ids and forms are the live book file's tokens in order; the parts' English, joined, is Murray's text with nothing lost or doubled; the gold covers 100% of each cut's Greek tokens and names only the cut's ids and word numbers; a planted perfect output (the sure links as units) scores AER 0 and one planted wrong link raises it; each prompt names every token id and word.

## Sources

Ugarit Iliad gold: Palladino, Chiara, Farnoosh Shamsian, Tariq Yousef, David J. Wright, Anise d'Orange Ferreira, and Michel Ferreira dos Reis. "Translation Alignment for Ancient Greek: Annotation Guidelines and Gold Standards." *Journal of Open Humanities Data* 9 (2023): 22. https://doi.org/10.5334/johd.131. Data: Palladino, Chiara, Farnoosh Shamsian, and Tariq Yousef. *Translation Alignment: Ancient Greek to English. Annotation Style Guide and Gold Standard*. Version 1.0. Zenodo, 2022. https://doi.org/10.5281/zenodo.7362097. CC BY-SA 4.0, from [UgaritAlignment/Alignment-Gold-Standards](https://github.com/UgaritAlignment/Alignment-Gold-Standards) (`grc-eng/grc-eng-goldstandards.json`).

Ugarit Odyssey alignments: Palladino, Chiara, and Tariq Yousef. "To Say Almost the Same Thing? A Study on Cross-Linguistic Variation in Ancient Texts and Their Translations." *Digital Scholarship in the Humanities* (2023): fqac086. https://doi.org/10.1093/llc/fqac086. Files 28447, 28466, 28451 and 28458 from [UgaritAlignment/manual-alignments](https://github.com/UgaritAlignment/manual-alignments) (`dsh_files/`). That repository states no licence.

Homer. *The Iliad*. Translated by A. T. Murray. 2 vols. Loeb Classical Library. London: William Heinemann; New York: G. P. Putnam's Sons, 1924–25.

Homer. *The Odyssey*. Translated by A. T. Murray. 2 vols. Loeb Classical Library. London: William Heinemann; New York: G. P. Putnam's Sons, 1919.

Homer. *Iliad*, Book 1. Translated by A. T. Murray (1924), in the modernised form of the Perseus Digital Library's `tlg0012.tlg001.perseus-eng3.xml` (CC BY-SA). Ugarit's Iliad English and the English of the `ilp` cuts.

Prompt v7, the construction table and the checker: the Plato pilot, plato-reader branch `claude/aligner-guide-1797349471`, `docs/mockups/2026-12-12-word-hover-pilot/`.
