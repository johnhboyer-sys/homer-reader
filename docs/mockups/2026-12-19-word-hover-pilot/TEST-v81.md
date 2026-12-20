# Prompt v8.1 test, 2026-12-20

Prompt v8.1 is v8 with Decisions 1 and 3 flipped and the defects listed in
`TEST-v8.md` fixed (`V81-CHANGES.md`). We ran it with Opus and Sonnet on
the same cuts as v7 and v8, and on a new passage, Il. 1.269–611, that no
version had seen. Every run passed `check_align.py` with no flags: 62 runs
in all.

## The new passage

The key is Amelia Parrish's alignment of Il. 1.269–611 for Perseus's
Beyond Translation site, built into seven cuts (`ilq1a` … `ilq1g`) by
`prep_parrish_ilq.py` and `parrish_gold_ilq.py`. The aligners get
Parrish's English and the Greek she aligned it to. Her Greek differs from
our Allen text at 277, 302, 452 and 591.

Caveats:

- No source we could reach says whether this alignment was made by hand.
  Od. 5 was. Treat Il. 1.269–611 as the weaker key until we know.
- Parrish's records never span two lines, so correct links across a line
  break count as wrong (278, 279, 506, 543).
- Parrish gives no English for 435b or 542b–543, and has 11 empty English
  tokens.
- `lex.py` refused the `ilq1` token ids until a fix partway through the
  runs. Most v8.1 runs on this passage looked words up by headword and line
  instead, which reaches the same entries.

The English data stays out of git, as for Od. 5. Only the scores are
committed.

## Scores

AER, pooled per test. Lower is better. L+Lo = Literal and Loose links;
L = Literal alone. "Adjusted" drops links to English that Parrish left
unlinked (see `TEST-v7.md`).

| Test | v7 Opus | v8 Opus | v8.1 Opus | v7 Sonnet | v8 Sonnet | v8.1 Sonnet |
|---|---|---|---|---|---|---|
| Iliad 1.1–268, L+Lo | 0.051 | 0.063 | 0.058 | 0.061 | 0.062 | 0.058 |
| Iliad 1.1–268, L | 0.079 | 0.071 | 0.068 | 0.100 | 0.076 | 0.074 |
| Od. 1.1–50, L+Lo | 0.041 | 0.036 | 0.031 | 0.050 | 0.046 | 0.043 |
| Od. 1.1–50, L | 0.062 | 0.053 | 0.070 | 0.103 | 0.091 | 0.093 |
| Od. 5 adjusted, L+Lo | 0.064 | 0.066 | 0.069 | 0.069 | 0.070 | 0.072 |
| Od. 5 adjusted, L | 0.123 | 0.111 | 0.113 | 0.130 | 0.114 | 0.119 |
| Il. 1.269–611 adjusted, L+Lo | 0.069 | — | 0.077 | 0.083 | — | 0.080 |
| Il. 1.269–611 adjusted, L | 0.143 | — | 0.138 | 0.163 | — | 0.155 |

Raw Parrish scores (Od. 5: 0.150–0.160; Il. 1.269–611: 0.148–0.162) are in
`compare.py`'s output. v8 was not run on the new passage.

## What the scores say

- Sonnet does better under v8.1 than under v7 on every score but Od. 5
  L+Lo.
- Opus does better under v8.1 on the Literal list on three of the four
  tests (not Od. 1), and worse on Literal plus Loose on three of the four
  (all but Od. 1). Opus on v7 is still the best
  single setup on Iliad 1.1–268 and on both Parrish passages.
- The Od. 5 loss is real but small: Opus is worse on 7 of 10 cuts and
  Sonnet on 6. On the Iliad the two models split, and the differences are
  close to the spread between cuts.
- Most of v8.1's extra errors are gold links it missed, not wrong links it
  made (Od. 5: 859 → 933 missed, 495 → 500 wrong).

## Where v8.1 loses

Change in errors from v7 to v8.1, by English word class. The last column
is v8.1's L+Lo AER on Od. 5 / Il. 1.269–611 with that class's links taken
from v7 instead.

| Words | Od. 5 | Il. 269 | Iliad 1–268 | Taken from v7 | Finding |
|---|---|---|---|---|---|
| his, my, their | +33 | +9 | +2 | 0.069 / 0.078 | Parrish links the possessive to the noun or verb; Ugarit leaves it out. Keep v8.1's rule (Supplied). |
| at, of, among, against | +25 | +31 | +1 | 0.069 / 0.076 | "out of" moved off ἐκ and "on account of" off εἵνεκα are errors. Put these back on the Greek preposition or compound verb. |
| should, will | +13 | +2 | +6 | 0.070 / 0.078 | Both keys put the modal on the verb, not on κε. Go back to v7. |
| and, but, then | +14 | −2 | +1 | 0.070 / 0.079 | Put "then" back on ἄρα (v8.1 moved it to δέ). "and" with no Greek can stay free. |
| is, was | +4 | +4 | +9 | 0.070 / 0.078 | Neither key links the copula to the predicate word. Go back to Supplied. |
| oh, me, as, ah | −23 | −12 | +6 | 0.072 / 0.079 | Gains from the ὦ πόποι, "as for" and ἐγώ rules. Keep. |

Reverting the first four fixes (prepositions, modals, "then", copula) and
keeping the rest gives Od. 5 0.066 (level with v7), Il. 1.269–611 0.076
(better than v7) and Iliad 1.1–268 0.057. The fix tuned on Parrish does not
hurt the Ugarit key.

Clefts cost little either way (about 6 errors).

## Rule gaps the runs reported

The aligners report each case the rules did not settle. The ones that came
up more than once:

- A possessive in an idiom with no noun ("on his way", "my fill").
- Two Greek words given as one English word outside epithets (πατρίδα
  γαῖαν "fatherland", λάρῳ ὄρνιθι, μέσῳ … πόντῳ "mid-sea").
- Sentence adverbs with no Greek ("as it happened", "you can be sure"):
  put in free, Loose and Supplied by turns.
- The line between Supplied and free ("telling him", "both" with καί
  alone): Opus and Sonnet split.
- "as for" with a fronted noun or αὐτός.
- Tmesis, adverb or anastrophe: no rule decides.
- Whether a unit may sit in two phrases, or phrases nest.
- Clashes between rows:
  - the subject-before-two-verbs rule against `pron-subject`;
  - pronoun-before-noun against participle subject;
  - ὃ γέρων under L20 against `hom-art-pron`;
  - `hom-e` against `inf-indirect`.
- `hom-epei-de` should also cover ὅτε δή and ἐπὴν δή.
- "kept on", "went on" for an imperfect; only "began to" is covered.
- ναὶ μά oaths.
- τε chains:
  - when the English reverses the order;
  - with three members;
  - with "both" after the members.
- ἄν and κε with a subjunctive or future, or both in one clause.
- Apocopated ἂν for ἀνά, easily taken for modal ἄν.
- Parrish's English carries notes in brackets ("(plural)"), stage
  directions, dashes and typos.
- What to do with a translator's wrong sense or left-out word.

Tool faults:

- `lex.py` lacks Cunliffe entries for some words (σχεδίη, πρόφρασσα,
  φυλίης).
- `lex.py` gave δύσετ' the lemma δύω 'two'.
- `lex.py` confuses aligners about argument order.
- The Read tool cuts a long prompt line, so the English list should be
  split over several lines.

One reading error: an Opus run took Χρύσην at 1.390 as the priest; it is
the town.

## Recommendation

Make v8.2 from v8.1:

- Put prepositions, modals, "then" and the copula back as v7 had them.
- Keep the possessive, "as for", ὦ πόποι and ἐγώ rules.
- Settle the repeated gaps above.
- Fix the tools.

Then test v8.2 on all four keys. Il. 1.269–611 is no longer unseen, so a
fair test of v8.2 needs one more fresh passage.
