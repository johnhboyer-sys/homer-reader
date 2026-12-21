# Prompt v8.4: changes from v8.3 (2026-12-21)

v8.4 is v8.3 with the fixes `TEST-v83.md` recommends and the faults the v8.3 run reports found. The v8.3 files are unchanged. New files: `build_table_v84.py` writes `construction-table-v84.json` (139 rows, ids unique, no new rows; 8 rows changed by 16 text swaps and 5 added renderings); `prompt_v84.py` writes `prompts84/<cut>.txt` for every cut in `prompt_v7.CUTS`. Each change is an asserted replacement of v8.3 text. The instructions grow from 22,360 to 23,267 characters; the il1a prompt from 84,793 to 86,312.

## Rules

1. The cited-sense rule is loosened. A sense Cunliffe lists, or one LSJ or Autenrieth cites for this line, is Literal. Cunliffe's cited sense decides only when the translator's sense differs in meaning from every listed sense near it; near-synonyms ("spearmen" for 'warrior', "harm" for 'ravage', "god-like", "while" for ὄφρα 'until') are Literal. The tmesis part of v8.3 fix 3 stays (TOOLS).
2. Comment words ("you can be sure", "of course", "after all") and added clauses ("Let me tell you", "Stop it") are free only when no particle stands behind them; when one does, they are Loose on the particle (HOMER no-Greek bullet; row `hom-no-greek`, links and two renderings). No example contradicted the qualified rule, so none was removed.
3. Under Cunliffe's "Adv.", a preverb stays in a tmesis phrase with its verb when the English renders the pair ("explain" for ἔκ … ἐρέω, "embark" for ἂν … βήσομεν); else it is a bare adverb unit (HOMER prepositions bullet; row `hom-tmesis`, links and a rendering).
4. A fixed "that man" or "that woman" for ὁ, τόν, τήν or ὅς is Literal, both words, like "those men" (HOMER pronouns bullet; row `hom-art-pron`, links and renderings).
5. A stage direction is Loose on a Greek word only when it is that word's only English; one that comments on a word already rendered is free (HOMER no-Greek bullet; row `hom-english-notes`, links and renderings).
6. "or" and "either" with no Greek connective are free, like "and" and "but" (HOMER connectives bullet; row `hom-conj-no-greek`).
7. Emphatic "very" ("this very staff") is not a degree word, but takes the same call: Supplied on its noun (HOMER no-Greek bullet; row `hom-no-greek`, links and a rendering).
8. τοὶ γάρ read as τοιγάρ "therefore" is one unit, Literal (Cunliffe τοιγάρ cites Il. 1.76) (HOMER two-words bullet; row `hom-two-one`, links and a rendering).
9. With ὦ, "O" or "oh" goes to ὦ, Literal (HOMER address bullet; row `hom-voc-bare`). `check_align.py` now flags English on ὦ only when it is not a Literal "O" or "oh"; `test_check_align.py` has four new cases. The evidence: in our Ugarit cuts the English never has "O" at a ὦ (5 ὦ tokens: 4 unlinked, and at Od. 1.45 ὦ πάτερ all four annotators link "Father" to both ὦ and πάτερ), so Ugarit never puts "O" on the noun; Parrish links "oh" to ὦ at Il. 1.158, her one ὦ with such English (her other two ὦ have no English). The table row `voc-o` already gave "O" to ὦ; only the checker disagreed.
10. In a speech formula, "Then" goes to ἄρα only when ἄρα stands in the same clause as the verb of speaking (HOMER "Then" sentence; row `hom-speech-formula`, links and rendering).

## lex.py

11. τοι or τοὶ before γάρ puts τοιγάρ first among the candidates: τοὶ at Il. 1.76 now gives τοιγάρ (cites this passage), σύ, ὁ, τοι1, τοι2; before, σύ, ὁ, τοι1, τοι2. A τοι with no γάρ after it gets no τοιγάρ.
12. A token with no Cunliffe entry falls back to its form and its lemmas read as headwords, and the headword route now tries a key without its diaeresis. A lemma Cunliffe lacks is also tried in the other voice (-ω and -ομαι). Now: ἠΰκομος finds ἠΰκομος (before: no entry); μεταφρασόμεσθα finds μεταφράζομαι, citing Il. 1.140 (before: no entry); παιήονα still finds παιήων.
13. A middle or passive participle puts its -μαι headword first: ἀχνύμενος (Il. 1.103, 1.241) gives ἄχνυμαι, citing the line, then ἀχεύω (before: ἀχεύω only). ἑσπόμεθʼ (Il. 1.158) gives ἕπω2 (the middle ἕπομαι), citing the line, then ἕπω1 (before: ἕζομαι and ἕψομαι, one letter away). When the parse finds only stubs, they are followed one level even when they are not the form's own, and a form stub that names its headword ("ἔοικα pf. εἴκω1.") counts as a stub: ἐΐκτην gives ἔοικα and then εἴκω1 (before: ἔοικα only). `test_lex.py` has seven new checks; six failed on the v8.3 `lex.py`, and the seventh (no τοιγάρ without γάρ) guards item 11.

- Compared with the v8.3 `lex.py` on 160 tokens (il1a, il1c, od1a, ilr1d, first 40 each): 151 outputs are the same. Nine add entries and drop none: ἀχνύμενος and ἐΐκτην as above; πολύς (four tokens) now follows its stub to πολλός, ἐνέπω to ἐννέπω, and Ἤτοι to ἦ2; μαχησόμενος adds the form entry μαχήσομαι after μάχομαι.

## Other

- `compare.py` scores version 84 (`out84-…`). `.gitignore` adds `prompts84/`, `scratch84-*/`, `out84-od5*.json`, `out84-ilq1*.json`; `out*-ilr1*.json` already covers the ilr1 runs.
- All 72 existing v8.2 and v8.3 outputs still pass the changed `check_align.py` with no flags.
