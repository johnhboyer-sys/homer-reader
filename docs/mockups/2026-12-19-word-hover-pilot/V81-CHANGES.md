# Prompt v8.1: changes from v8 (2026-12-20)

v8.1 is v8 with the two flips recommended in `TEST-v8.md` and the rule defects found by the v8 runs fixed. The v8 files are unchanged. New files: `build_table_v81.py` writes `construction-table-v81.json`; `prompt_v81.py` writes `prompts81/<cut>.txt` (ignored by git, like `prompts8/`). Decisions 2 and 4 stay as in v8.

New examples are from outside the test passages, in Murray's English (Perseus).

## The two flips

- **Possessives with no Greek** (`hom-possessive`, decision 1 flipped). Always Supplied, in the noun's unit, with a note naming whose it is. This covers body and mind nouns, emotions ("his wrath") and every other noun. The Literal-on-the-noun option is gone from the row, the HOMER section and the worked example (φρένα "his heart" at Il. 2.3 now has "his" Supplied).
- **English clefts** (`hom-cleft`, decision 3 flipped). "it is … that" with no Greek goes in "free", with a note, as v7 did. The Loose-on-the-first-word option is gone from the row and the HOMER section. This also settles Od. 5.112, where the stressed word has no Greek.

## Defects fixed

- **τε … τε chains** (`hom-te-chain`, rewritten; `hom-te-epic`, exception added). Each τε belongs to the member it follows (Monro 331). "and" goes to the τε or καί of the member it introduces; "both" to the first member's τε. The main text and the row now say the same thing.
- **Chain of three** (`hom-te-chain`). Each "and" goes to its own member's connective; a τε the English gives only a comma has no English. Example: Il. 12.269-70, "or" on the third τε, Loose.
- **"both" after a relative with τε** (`hom-te-chain`, `hom-te-epic`). A τε right after a relative is a link in the chain when it pairs with a later τε or καί and no nearer τε stands between; then it takes "both". Otherwise it is epic τε (Il. 21.253, ὅς θ' ἅμα κάρτιστός τε καί).
- **"and"/"but" with no Greek** (`hom-conj-no-greek`, new). Free, with a note; never Supplied. "and" from a participle made finite still goes to the participle; a connective from a relative made a new clause goes to the relative (Smyth 2165, 2490).
- **Unexpressed copula** (`hom-copula`, new). "is", "are", "was" go to the predicate word, Literal (Il. 2.204 "No good thing is"); with a preposition used as an adverb, to the preposition, as `hom-prep-adverb` already said (Smyth 944; Monro 177).
- **Pronoun rendered twice; pronoun before its noun** (`hom-one-word-twice`, widened). Both English words go to the one unit; an English pronoun put before its noun goes to the noun's unit. No example yet from outside the test passages.
- **"as for me", "for my part", ἐγώ** (`hom-as-for`, new). All on the pronoun's unit: the pronoun Literal each time, "as for" or "for my part" Loose; with γε, "for my part" goes to γε (Il. 24.370; Smyth 1190).
- **αὐτὰρ ὁ "as for him"** (`hom-as-for`; one pointer added to `hom-art-pron`). "as for him" goes to ὁ; αὐτάρ keeps its "but" or has a note.
- **"began to" for an imperfect** (`hom-began-to`, new). Literal on the verb (Smyth 1900; Il. 2.154). For an aorist, Literal only of a verb of state (Smyth 1924), else Loose.
- **δῖα θεάων** (`hom-dia-theaon`, new). Two units, one phrase: δῖα "bright, fairest", θεάων "among goddesses" (Cunliffe δῖος 2.b; Il. 6.305). A noun "goddess" is Loose (Il. 5.381).
- **ὅς τις as two tokens** (`hom-hos-tis`, new). One unit when one English word renders it ("whosoever", Il. 5.301); split English, two units in a phrase (Cunliffe ὅστις; Monro 108).
- **Relative as "he"/"she" at a new sentence** (`hom-rel-pronoun`, new). Literal on the relative, with any connective the English adds for it (Monro 262, 265; Smyth 2490).
- **Relative repeating its antecedent ("you who")** (`hom-rel-pronoun`, `hom-one-word-twice`). A repeated antecedent goes to the antecedent's unit; with no Greek antecedent, to the relative (Smyth 2509).
- **ἤν** (`hom-en`, new). One unit, "if", "if so be" (Cunliffe ἤν; Smyth 2283; Il. 16.39). Not ἦν 'was'.
- **ἐπεὶ δή "as soon as"** (`hom-epei-de`, new). "when" or "as soon as" on ἐπεί; δή a note; one phrase (Cunliffe δή 1.c; Il. 4.124).
- **μή of fearing, no verb of fearing** (`hom-me-fear`, new). "lest", "beware lest", "I fear that" all on μή, Literal (Monro 278 b; Smyth 1802; Il. 2.195).
- **ὢ πόποι as a question** (`hom-exclam`, rendering added). Another exclamation or a question in its place ("Are you kidding me?", Od. 5.286) is Loose on ὦ πόποι, with a note giving Cunliffe's sense. An address in its place stays Supplied (decision 4); the row now states that rule itself instead of pointing to `V8-RULINGS.md`.

## Prompt text

- The HOMER section changes only by the replacements in `prompt_v81.py` (each asserted to match once), plus three short new bullets for the new rows.
- The TOOLS line points at `prompt_v81.py --entry`.
- The table index shows "free" as a call beside L, Lo and S.
- `check_align.py` needed no change: a free cleft and a Supplied possessive, each with a note, raise no flag.

## Counts

122 v8 rows: 6 replaced, 1 extended. 10 new rows. 132 rows in all, 47 of them `hom-*`.
