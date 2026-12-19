# Prompt v7 on Homer: the fair test (2026-12-19)

v7 as ported from the Plato pilot, with only the Plato framing changed. The Apology example and the construction table are unchanged, and the run had no grammar or lexicon lookups. Each model ran once, blind, as a subagent. Scored with `score_links.py` against Ugarit's links. That tests where the English goes, not the Literal / Loose / Supplied calls.

| run | Literal: prec / rec / AER | Literal + Loose: prec / rec / AER |
|---|---|---|
| Il. 1.1–52, Opus | 0.958 / 0.936 / 0.053 | 0.957 / 0.983 / **0.031** |
| Il. 1.1–52, Sonnet | 0.947 / 0.890 / 0.082 | 0.940 / 0.979 / **0.042** |
| Od. 1.1–50, Opus | 0.974 / 0.897 / 0.062 | 0.944 / 0.978 / **0.041** |
| Od. 1.1–50, Sonnet | 0.964 / 0.828 / 0.103 | 0.940 / 0.963 / **0.050** |

- Human ceiling on Od. 1.1–50: each Ugarit annotator against the other three scores 0.081–0.146. The models are scored against all four, which is a little easier, so read this as "as good as the annotators", not better.
- The Iliad gold reaches only 79% of Murray's English in Il. 1.1–52. Ugarit used Wyatt's 1999 revision, so Murray's archaic words ("thou", "spake") are not scored.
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

Files: `out7-<cut>-claude-{opus,sonnet}-5-5.json`.
