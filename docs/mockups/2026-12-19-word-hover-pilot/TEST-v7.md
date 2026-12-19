# Prompt v7 on Homer: the fair test (2026-12-19)

v7 as ported from the Plato pilot, with only the Plato framing changed. The Apology example and the construction table are unchanged, and the run had no grammar or lexicon lookups. Each model ran once, blind, as a subagent. Scored with `score_links.py` against Ugarit's links. That tests where the English goes, not the Literal / Loose / Supplied calls.

| run | Literal: prec / rec / AER | Literal + Loose: prec / rec / AER |
|---|---|---|
| Il. 1.1–52, Opus | 0.958 / 0.936 / 0.053 | 0.957 / 0.983 / **0.031** |
| Il. 1.1–52, Sonnet | 0.947 / 0.890 / 0.082 | 0.940 / 0.979 / **0.042** |
| Od. 1.1–50, Opus | 0.974 / 0.897 / 0.062 | 0.944 / 0.978 / **0.041** |
| Od. 1.1–50, Sonnet | 0.964 / 0.828 / 0.103 | 0.940 / 0.963 / **0.050** |

- Human ceiling on Od. 1.1–50: each Ugarit annotator against the other three scores 0.081–0.146. The models are scored against all four, which is a little easier, so read this as "as good as the annotators", not better.
- The Iliad gold reaches only 79% of Murray's English in Il. 1.1–52. Ugarit used Perseus's Book 1 of Murray, a light modernisation of the 1924 text (not Wyatt, as first written here), so Murray's archaic words ("thou", "spake") are not scored. The scored Iliad test is the next section.
- Plato's Crito under v7 scored 0.148 (Opus) and 0.143 (Sonnet).
- Opus and Sonnet give a token the same Literal English on 90% of tokens (Iliad) and 87% (Odyssey). They give the same English in all three lists on 87% and 82%.
- All four outputs pass `check_align.py` with 0 flags.

## Where the runs split or the table has no rule

- Tmesis: one unit (Opus, Odyssey), a phrase of two units (both, Iliad), or a silent preposition with a note (Sonnet, Odyssey).
- ὁ as pronoun: read right by both models, but the table's article rules point the other way. Where Murray names the person ("Poseidon"), Sonnet marked it Loose.
- Possessives Murray adds ("his", "thy" with family words and body parts) are Supplied, each with a note. That gives many notes.
- Optative of wish: Sonnet marked δοῖεν Literal and λύσαιτε Loose.
- "sing thou thereof" (Il. 1.6): Supplied under ἐξ οὗ (Opus), or free (Sonnet).
- New phrase kinds the models made up: tmesis, μέν … ἀλλά / αὐτάρ, μή … οὐ, an adverb with its genitive (τηλόθι πάτρης).

## The scored Iliad test: Il. 1.1–268 in Perseus's English

The cuts `ilp1a`–`ilp1f` give the aligner the same English Ugarit's annotators aligned (Perseus's Book 1 of Murray), so the gold covers 99.8–100% of it. Same blind brief, one run per model per cut. AER on Literal + Loose; lower is better.

| lines | Opus | Sonnet |
|---|---|---|
| Il. 1.1–52 | 0.027 | 0.036 |
| Il. 1.53–100 | 0.073 | 0.089 |
| Il. 1.101–147 | 0.048 | 0.048 |
| Il. 1.148–192 | 0.052 | 0.075 |
| Il. 1.193–232 | 0.061 | 0.066 |
| Il. 1.233–268 | 0.050 | 0.051 |
| **all, pooled** | **0.051** (prec 0.932, rec 0.968) | **0.061** (prec 0.921, rec 0.960) |

Literal alone, pooled: Opus 0.079, Sonnet 0.100. All three lists: Opus 0.067, Sonnet 0.075.

- Every run is under the Ugarit annotators' range against each other (0.081–0.146), with the same caveat as above.
- Opus is level with Sonnet or ahead on every cut.
- The Opus runs on the site's 1924 Murray (`il1b`–`il1f`, gold covering only part of the English) scored 0.038–0.069; they are background, not the test.
- The aligners' reports added to the list above: tmesis on every cut, with three different treatments; the article as relative; epic τε, ἤτοι, ἦ, Homeric μέν = μήν; epic κε with the subjunctive or future; directional -δε split off as its own token; πόδας ὠκύς and εὐρὺ κρείων as one English word; ὦ πόποι rendered "Comrades"; Murray's clefts; and a checker bug (the o-english check strips accents, so ᾧ and ὤ are flagged as vocative ὦ).

Files: `out7-<cut>-claude-{opus,sonnet}-5-5.json`.

## The Parrish test: all of Od. 5 in Parrish's English

The cuts `od5a`–`od5j` give the aligner Parrish's literal English and the Perseus grc2 Greek she aligned, and score against her hand alignment (Perseus, Beyond Translation). Her repository states no licence, so the cuts, her gold and the runs on them are local only; this table is our own numbers. Same blind brief; the prompt names Parrish as translator. Twenty runs, pooled over 4,399 of her records.

| | Opus | Sonnet |
|---|---|---|
| Literal + Loose, raw | 0.150 | 0.154 |
| Literal + Loose, her unlinked English left out | **0.064** | **0.069** |
| per cut, adjusted | 0.045–0.079 | 0.053–0.097 |

- Raw precision is 0.79 for both. Parrish leaves "the", "he", "a", "his" and the like unlinked on purpose (about a fifth of her English); v7 links them by rule, so every such link counts as a wrong one. The adjusted rows drop the run's links to those words and keep everything else.
- Adjusted, both models land where they did on the Iliad (Opus 0.051, Sonnet 0.061), on a different translator, a different book and a different annotator.
- Recall is 0.92 (Opus) and 0.91 (Sonnet); the rest is mostly particles and epic τε that v7 leaves without English where Parrish links them.
- The reports repeat the Iliad list (tmesis, the article as pronoun, epic τε and κε, the checker's ὤ/ᾧ bug) and add: iterative -σκ-, the infinitive as imperative, verbless clauses, δῖα θεάων, αὐτὰρ ὁ "as for him", and two words rendered by one English compound (πατρίδα γαῖαν "fatherland").
