# Prompt v8.4 test: five human keys

Date: 2026-12-21. Prompt: `prompt_v84.py` (changes in `V84-CHANGES.md`).
Runs: 60, one Opus and one Sonnet per cut, on all five keys. Every run
passed `check_align.py` with 0 flags. Scores are AER (lower is better),
from `python3 -I compare.py`. Parrish rows are the adjusted scores. Parrish
runs, prompts and gaps files stay local and out of git; only their numbers
appear here.

## Scores, L+Lo / L

Opus

| Key | v7 | v8.1 | v8.2 | v8.4 |
|---|---|---|---|---|
| Ugarit Il. 1.1-268 | .051/.079 | .058/.068 | .056/.066 | .059/.064 |
| Ugarit Od. 1.1-50 | .041/.062 | .031/.070 | .043/.069 | .038/.046 |
| Parrish Od. 5 | .064/.123 | .069/.113 | .066/.104 | .067/.098 |
| Parrish Il. 1.269-611 | .069/.143 | .077/.138 | .078/.132 | .078/.124 |
| Parrish Il. 1.1-268 | .076/.171 | .076/.142 | .080/.144 | .076/.136 |

Sonnet

| Key | v7 | v8.1 | v8.2 | v8.4 |
|---|---|---|---|---|
| Ugarit Il. 1.1-268 | .061/.100 | .058/.074 | .060/.071 | .060/.073 |
| Ugarit Od. 1.1-50 | .050/.103 | .043/.093 | .042/.080 | .035/.073 |
| Parrish Od. 5 | .069/.130 | .072/.119 | .068/.112 | .072/.115 |
| Parrish Il. 1.269-611 | .083/.163 | .080/.155 | .079/.139 | .084/.147 |
| Parrish Il. 1.1-268 | .085/.180 | .084/.162 | .082/.161 | .081/.150 |

v8.3 ran on Parrish Il. 1.1-268 only: Opus .079/.163, Sonnet .088/.171.

## Reading

- Opus v8.4 has the best L score of any version on all five keys, by
  .002-.023 over v8.2. On L+Lo it ties or beats v8.2 on four keys and is
  .003 worse on Ugarit Il. 1.
- Opus v7 still has the best L+Lo on three keys. The v8 rules turn Loose
  links into correct Literal links; they do not find more links.
- Sonnet v8.4 beats v8.2 on two keys and loses on three.
- Confound: 60 runs at once starved lex.py of memory. Many calls were
  killed or timed out. Opus runs mostly retried; Sonnet runs mostly did not,
  and some read only a third to a half of their lookups (od5g 8 of 24,
  od5d 8 of about 21). The Sonnet scores mix the prompt's effect with lost
  lookups.
- Parrish Il. 1.1-268 is no longer a fresh test: v8.4's fixes came partly
  from v8.3 runs on it. Od. 1.1-50 is 50 lines.

## Recommendation

v8.4 is the base for Opus. For Sonnet, rerun v8.4 on Od. 5, Il. 1.269-611
and Il. 1.1-268 in small batches, so lex.py does not run out of memory,
before choosing between v8.2 and v8.4.

## Gaps the aligners reported

59 gaps files (ilq1d-opus wrote none), 954 lines. Counts are runs, and
overlap.

Rule gaps, most cited first:

1. English with no Greek behind it: Supplied, Loose or free (degree words,
   "also", "even", "all", "own", added nouns, stage directions). ~54 runs.
   Prompt line 38 is the most cited line (44 mentions).
2. A repeated word, or a pronoun before its noun ("he who"). 39 runs.
3. Tmesis, bare adverb or preposition when Cunliffe files the word as Adv.
   37 runs.
4. μέν/δέ pairs and "as for / for my part". 36 runs.
5. Possessives with no Greek possessive; datives of the person. 31 runs.
6. τε chains (both/and/also, lone τε, three members). 29 runs.
7. "that + noun" or "the" with no Greek article, beyond "that man/woman".
   27 runs.
8. Participle or verb recast as a noun or phrase; tense changes. 27 runs.
9. Modals with no κε/ἄν, or one modal shared by several verbs. 26 runs.
10. Two Greek words to one English word. 22 runs.
11. Typing slips and stray fragments in the English. 22 runs.
12. "began to" for aorists and verbs of state. 20 runs.
13. "Then/So" order outside speech formulas; αὖτε missing from the list.
    18 runs.
14. ὤ μοι ἐγώ and vocatives recast as sentences. 18 runs.
15. Translator error, near-synonym or wrong sense. 17 runs.
16. Copula with a predicate adverb, or understood. 16 runs.
17. οὔτε … οὔτε, μήτε, οὐ μά. 14 runs.
18. The English verb's own preposition ("lay hands on"). 11 runs.
19. Suffix -δε against the particle δέ. 13 runs.
20. Cleft sentences. 5 runs.

Runs split on: ὤ μοι ἐγώ (one unit, two, or ἐγώ alone); ἕζετο "began to"
(Literal or Loose); "the" with no Greek article (Literal, Supplied or
Loose); "also" beside τε/καί (Loose on the particle or free); "as for"
(on αὐτάρ, on the pronoun, or on καί); ἔκ … ἐρέω (bare unit or Loose
phrase).

lex.py faults:

- Load: memory kills in 39 runs (47 counting empty output); timeouts in 26.
- Wrong or misranked parse, 30 runs: ἄρσαντες → ἄρδω (1.136), χερείων →
  χρείων (1.114), ἤϊ' → ἀΐω (1.609), ἐικυῖα → οἶκος (Od. 5.353).
- Cunliffe entry missed when filed under another headword, 29 runs:
  φηρσίν, ἐπίηρα, μεμαῶτα, κτερέων, μιγήῃς, κίεν, ἐπιωγαί, ἐπαύρωνται,
  μετεκίαθε, ἐπελήθετο.
- Head line only, no senses, 11 runs (χωόμενος). Cross-reference not
  followed, 10 runs (εἰδώς stops at οἶδα). `--short` too long or cut
  mid-entry, 20 runs. Single-sense entry reported as "sense not located",
  8 runs. Right candidate not offered, 6 runs (σφωϊν → σφέας). No lookup
  for a two-word phrase, 4 runs. Numeral glosses for ἑκατηβελέταο and
  ἑκάεργον (Pythagorean numbers, not senses).

## Next

1. Fix the non-load lex.py faults above, and make lex.py cheap enough to
   run 60 at once (load the dictionaries once, or serve them).
2. Rerun Sonnet v8.4 on the three Parrish keys in small batches.
3. Write rules for gaps 1-5, and settle the split choices.
4. A held-out human key is needed: none of the five is fresh now.

## Sonnet rerun with the fixed lex.py (v8.4b)

After the lex.py fixes (one call ~26 MB, 0.1 s), Sonnet v8.4 was rerun on
the three Parrish keys, 8 at a time. 23 runs; no lookup failed; all 0
flags. Adjusted, L+Lo / L:

| Key | v8.2 | v8.4 | v8.4b |
|---|---|---|---|
| Parrish Od. 5 | .068/.112 | .072/.115 | .072/.111 |
| Parrish Il. 1.269-611 | .079/.139 | .084/.147 | .082/.139 |
| Parrish Il. 1.1-268 | .082/.161 | .081/.150 | .080/.147 |

The fixed lex.py brings Sonnet's L score back to v8.2's, or better. On L+Lo
Sonnet v8.4b is .002-.004 worse than v8.2 on two keys and .002 better on the
third (the one v8.4 was tuned on). These gaps are small; no run-to-run
spread has been measured, so they may be noise. For Sonnet, v8.4 and v8.2
are about even; v8.4 can be the single base for both models.

## Run-to-run spread (v8.4, Ugarit keys)

Three more runs of v8.4 per model on the seven Ugarit cuts (42 runs, tags
84r1-84r3), all with the fixed lex.py; all 0 flags. With the first v8.4
run, that is four runs per model and key. L+Lo / L:

| Model, key | Range L+Lo | Range L | Mean |
|---|---|---|---|
| Opus, Il. 1.1-268 | .056-.059 | .064-.069 | .058/.066 |
| Sonnet, Il. 1.1-268 | .059-.063 | .073-.079 | .061/.075 |
| Opus, Od. 1.1-50 | .036-.040 | .042-.055 | .038/.047 |
| Sonnet, Od. 1.1-50 | .035-.050 | .073-.090 | .042/.077 |

(Sonnet's first v8.4 run used the old lex.py; the three repeats used the
fixed one.)

What this means:

- On the Iliad key, the same prompt moves by about .003 on L+Lo and .005
  on L. Gaps between versions smaller than that are noise. v8.2 and v8.4
  cannot be told apart for either model.
- Real gaps: Opus beats Sonnet on L in every run (no overlap). v8.4 beats
  v7 on L for Opus (.079, outside v8.4's range); v7 beats v8.4 on L+Lo
  (.051, also outside), though v7 had one run.
- The Odyssey key is 50 lines; one run can move L by .013 (Opus) or .017
  (Sonnet). Use it only as a check, not to choose between versions.
- To tell versions apart from here on, run each at least three times and
  compare means and ranges.
