# Prompt v8.3: changes from v8.2 (2026-12-20)

v8.3 is v8.2 with the fixes of `TEST-v82.md`, "Fixes for v8.3". The v8.2 files are unchanged. New files: `build_table_v83.py` writes `construction-table-v83.json` (139 rows, ids unique, 54 `hom-*`); `prompt_v83.py` writes `prompts83/<cut>.txt` for every cut in `prompt_v7.CUTS`. Each prompt change is an asserted replacement of v8.2 text; each table change is an asserted replacement of a v8.2 row's text, an added rendering, or a new row. "Rule n" and "lex n" are the numbers in `TEST-v82.md`. The instructions grow from 20,987 to 22,360 characters; the il1a prompt from 90,153 to 94,030.

## Rules

- Rule 1. αὐτάρ keeps its own English: "Then" goes to αὐτάρ before ἄρα, and "as for" goes to αὐτάρ when the English gives it no other word; it never has a note only (HOMER "Then" and "as for" sentences; rows `hom-speech-formula`, `hom-ara`, `hom-as-for`).
- Rule 2. The "Then"/"So" order is written for narrative δʼ ἄρα and ὣς ἄρα as well as speech formulas (same sentences and rows).
- Rule 3. When Cunliffe cites the line under a sense, that sense decides; for tmesis, Cunliffe citing the line under the preposition as adverb or preposition overrides the test order (TOOLS; HOMER prepositions bullet; row `hom-tmesis`).
- Rule 4. A particle's English stays on the particle, Loose, however the English recasts it ("Here is what I mean", "you may be sure", "look!", "for all I care") (HOMER no-Greek bullet; row `hom-no-greek`).
- Rule 5. "very", "much", "too" with no Greek are Supplied on the word they modify (HOMER no-Greek bullet; row `hom-no-greek`).
- Rule 6. One Greek word rendered twice a clause apart ("ever … ever" for one ποτε): both English words on that word (HOMER one-word-twice sentence; row `hom-one-word-twice`).
- Rule 7. "own" in "my own", "his own" goes with its possessive and takes its call (HOMER possessives bullet; row `hom-possessive`).
- Rule 8. A whole clause the translator leaves out is one unit, one note, `"check": true` (HOMER no-Greek bullet; row `hom-translator-error`).
- Rule 9. A phrase the translator repeats by mistake: the first copy is free (HOMER no-Greek bullet; row `hom-english-notes`).
- Rule 10. A stage direction that stands for Greek ("(sighing deeply)" for ὤ μοι) is Loose on that Greek (HOMER no-Greek bullet; row `hom-english-notes`).
- Rule 11. "for my part" goes to πέρ or μέν after the pronoun, as to γε; with no particle, to the pronoun, Loose (HOMER pronouns bullet; row `hom-as-for`).
- Rule 12. A subject pronoun goes to a participle the English makes its verb ("she gripped" for ἑλοῦσα). This reverses v8.2's ruling on that clash (HOMER pronouns bullet; row `pron-subject`, its links and check).
- Rule 13. A possessive in an idiom with no noun goes on the word whose English holds the idiom, a verb or an adverb ("his fill" on ἅδην, "your clever way" on ἐπισταμένως) (HOMER possessives bullet; row `hom-possessive`).
- Rule 14. A preposition from the English verb ("plead with", "took hold of") goes to the Greek object (HOMER prepositions bullet; row `prep-compound`).
- Rule 15. Added to the table: μέν answered by ἠδέ or οὐδέ, and μέν … δέ "first … then" (row `hom-men-pairs`, Smyth 2913); τε continuing a negative takes "nor", and a preposition before a τε … καί chain governs both members (row `hom-te-chain`, Smyth 2944, 2982); ἧος or ὄφρα … τόφρα (new row `hom-heos-tophra`, Cunliffe ἧος, τόφρα 3; Monro 267, 287, 307; Smyth 2383). The HOMER particles bullet names all of them.
- Rule 16. Look up every content word whose Literal or Loose call is not obvious, and give the number of look-ups in the report (TOOLS).

## lex.py

- Lex 1. No homograph is left out as "spelt alike". Every Cunliffe candidate is printed, after a line "candidates, best first". Order: the entry that cites this passage; a full entry before a "See X" stub; the form's own entry; for a verb form, an entry that reads as a verb; a prefix entry last; else the parse's order. LSJ's epic spelling of a lemma Cunliffe lacks is tried (ἔρομαι "Ion. and Ep. εἴρομαι"). Now: δεύεται (Od. 5.53) δεύω1 'wet' first; ἐδεύετο (Il. 1.468) δεύω2 'lack' first; νεῦσε νεύω first; εἴρετο εἴρομαι first; ὑπόσχεο ὑπίσχομαι, ἀναΐξας ἀναΐσσω, ἤιεν εἶμι first. A bug found on the way: a movable-nu form (ἀνώγει, ἀνώγειν) was taken for an elided one, which sent ἀνώγει to ἰάομαι; it now finds ἀνώγω.
- Lex 2. The form's own entry ranks first: ἐπισταμένως finds Cunliffe ἐπισταμένως before ἐφίστημι; ἀντίον finds ἀντίος ("In neut. sing. ἀντίον as adv.") before ἀντάω, and Autenrieth ἀντίος and ἀντίον first; εὖ finds Cunliffe ἐΰ ("ἐΰ εὖ … Well") before the εὐ- prefix entry (second headwords of two letters now count, articles excepted).
- Lex 3. A "See X" stub is followed one level: ἤτοι prints ἦ2's senses. In `--short`, an entry with no numbered senses keeps its gloss (χράω2 "To attack"), not its forms line alone.
- Lex 4. A token with no Cunliffe entry by its key gets the headword's: παιήονα finds παιήων through LSJ's "Ep. Παιήων". The reverse: a headword Cunliffe lacks as typed is read as a form in the reader's parse table (ἤ finds ἦ and ἠέ), then by LSJ's epic spelling, then by spellings one letter away, labelled so (ἀπεῖπον finds ἀποεῖπον).
- Lex 5 (speed) is not attempted: a call still takes about 1.2 s.
- `test_lex.py` has twelve new checks, one per case above; each failed on the v8.2 `lex.py`. The v8.2 check that δύσετʼ prints no δύω 'two' is replaced: δύω 'two' is now printed, after δύνω and δύσετο.
- Compared with the v8.2 `lex.py` on 240 tokens (il1a, od1a, od5a, ilq1c, first 60 each): 157 outputs are the same; 44 add only the candidates line; 39 reorder the entries or add some. Added where v8.2 found none: ἕταρος for ἑταίρων and ἑτάρους, σφέας for σφίσιν, four spellings one letter away for ἴδεν (ἴδον first). Added beside others: ἐΰ for εὖ, ἑός for ὅς, φάος for φόως, θῶκος and θόωκος for θῶκόνδε, ῥύομαι for ἐρρύσατο.

## Other

- `compare.py` scores version 83 (`out83-…`). `.gitignore` adds `prompts83/`, `scratch83-*/`, `out83-od5*.json`, `out83-ilq1*.json`; `out*-ilr1*.json` and `prompts*/ilr1*.txt` already cover the ilr1 runs.
