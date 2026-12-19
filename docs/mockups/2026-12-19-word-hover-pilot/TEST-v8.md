# Prompt v8 test, 2026-12-19

Prompt v8 adds the Homeric rulings in `V8-RULINGS.md`, 37 `hom-*` rows in
`construction-table-v8.json`, and the lookup tools `lex.py` (Cunliffe,
Autenrieth, LSJ) and `gram.py` (Monro, Smyth). We ran it on the same cuts
as v7, with Opus and Sonnet, and scored it the same way (`compare.py`).

Caveat: the rulings were drawn from the v7 aligners' reports on these same
passages. A fair test of v8 needs a passage neither version has seen.

## Scores

AER, pooled per test. Lower is better. L+Lo = Literal and Loose links; L =
Literal alone.

| Test | v7 Opus | v8 Opus | v7 Sonnet | v8 Sonnet |
|---|---|---|---|---|
| Iliad 1.1–268, L+Lo | 0.051 | 0.063 | 0.061 | 0.062 |
| Iliad 1.1–268, L | 0.079 | 0.071 | 0.100 | 0.076 |
| Od. 1.1–50, L+Lo | 0.041 | 0.036 | 0.050 | 0.046 |
| Od. 1.1–50, L | 0.062 | 0.053 | 0.103 | 0.091 |
| Od. 5 raw, L+Lo | 0.150 | 0.155 | 0.154 | 0.158 |
| Od. 5 raw, L | 0.199 | 0.192 | 0.202 | 0.195 |
| Od. 5 adjusted, L+Lo | 0.064 | 0.066 | 0.069 | 0.070 |
| Od. 5 adjusted, L | 0.123 | 0.111 | 0.130 | 0.114 |

The human Ugarit annotators score 0.081–0.146 against the Iliad key.
"Adjusted" drops links to English that Parrish left unlinked (see
`TEST-v7.md`).

## What changed

- The Literal list improved on every test, for both models.
- Literal plus Loose stayed level or got worse. The Iliad Opus score
  rose from 0.051 to 0.063.
- Opus and Sonnet agree more under v8 (Iliad and Od. 1 cuts): the same
  Literal link 88.2% → 90.3%; the same link in all three lists
  85.1% → 88.3%.

## Why the Iliad got worse

Opus's wrong links on the Iliad rose from 194 to 251. The rise is led by
"his" (+10), "to", "that", "it", "was", "her" and "your". Most come from
two rulings:

- Decision 1 put a possessive with no Greek on the noun, as Literal, when
  it names the subject's body or mind.
- Decision 3 put a cleft ("it was X that") on the first Greek word, as Loose.

The human annotators leave both unlinked, as v7 did. With those words
taken out, v7 still leads on the Iliad (0.051 against 0.059). Od. 1 goes
the other way (0.039 against 0.035), and Od. 5 adjusted is level (0.063
against 0.064).

## Recommendation

- Flip Decision 1: a possessive with no Greek is always Supplied.
- Flip Decision 3: leave clefts unlinked.
- Keep the rest of v8 for the Literal gain and the closer agreement.

## Rule defects found by the v8 runs

- The τε…τε chain rules contradict each other (the main text against the
  `hom-te-chain` row). They don't say which "and" goes where in a chain of
  three, or where "both" goes after a relative with τε.
- The cleft's "first word" is unclear, and sometimes the stressed word has
  no Greek at all (Od. 5.112).
- A possessive with an emotion ("his wrath") or a non-body noun is
  undecided.
- No row covers an unexpressed copula, so the aligners attach it
  differently.
- No row covers a pronoun rendered twice, an English pronoun put before
  its noun, or "as for me" / "for my part" with ἐγώ.
- No row covers αὐτὰρ ὁ as "as for him", "began to" for an imperfect,
  δῖα θεάων, ὅς τις as two tokens, or "and"/"but" with no Greek (free
  or Supplied).
- No row covers a relative rendered "she"/"he" at a new sentence, or one
  that repeats its antecedent ("you who").
- No row covers ἤν, ἐπεὶ δή as "as soon as", or μή of fearing with no
  verb of fearing.
- No row covers ὢ πόποι rendered as a question ("Are you kidding me?",
  Od. 5.286).

## Next

- v8.1: flip Decisions 1 and 3 and fix the defects above.
- Test v8.1 on a passage with a human key that no run has used yet.
- Cross-model (GPT or Grok) review of the prompt. That needs John's Mac;
  neither tool is installed in this cloud session.
