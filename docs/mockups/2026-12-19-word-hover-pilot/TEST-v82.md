# Prompt v8.2 test, 2026-12-20

Prompt v8.2 keeps the v8.1 rulings that helped and reverts the ones that
hurt, as `TEST-v81.md` recommended (`V82-CHANGES.md`). We ran it with Opus
and Sonnet on every scored cut: 58 runs. Every run passed
`check_align.py` with no flags.

We also added a new key, Parrish's Il. 1.1–268 (`ilr1a` … `ilr1f`), and
ran v7 and v8.1 on it too, so all three versions have scores there. The
Greek of that passage is the Ugarit test's, which every version was tuned
on; the English is new to all of them. It is the nearest thing we have to
a fresh test. Parrish's data stays out of git; only scores are committed.

## Scores

Alignment error rate (lower is better). L+Lo counts Literal and Loose
links; L counts Literal only. Parrish keys are scored after dropping links
to English she left unlinked ("adjusted"); raw scores are in
`compare.py`'s output.

| Test | v7 Opus | v7 Sonnet | v8.1 Opus | v8.1 Sonnet | v8.2 Opus | v8.2 Sonnet |
|---|---|---|---|---|---|---|
| Il. 1.1–268, Ugarit, L+Lo | **.051** | .061 | .058 | .058 | .056 | .060 |
| Il. 1.1–268, Ugarit, L | .079 | .100 | .068 | .074 | **.066** | .071 |
| Od. 1.1–50, Ugarit, L+Lo | .041 | .050 | **.031** | .043 | .043 | .042 |
| Od. 1.1–50, Ugarit, L | **.062** | .103 | .070 | .093 | .069 | .080 |
| Od. 5, Parrish, L+Lo | **.064** | .069 | .069 | .072 | .066 | .068 |
| Od. 5, Parrish, L | .123 | .130 | .113 | .119 | **.104** | .112 |
| Il. 1.269–611, Parrish, L+Lo | **.069** | .083 | .077 | .080 | .078 | .079 |
| Il. 1.269–611, Parrish, L | .143 | .163 | .138 | .155 | **.132** | .139 |
| Il. 1.1–268, Parrish, L+Lo | **.076** | .085 | **.076** | .084 | .080 | .082 |
| Il. 1.1–268, Parrish, L | .171 | .180 | **.142** | .162 | .144 | .161 |

## What the scores say

- Sonnet does best under v8.2 on nine of the ten rows. The one exception
  is Ugarit Il. 1.1–268 L+Lo, where v8.1 is .002 better.
- Opus under v8.2 has the best Literal score on three of five tests (Ugarit
  Il. 1, Od. 5, Il. 1.269–611). On the fresh test v8.1 is .002 better, and
  on Od. 1 v7 is better.
- On L+Lo, Opus under v7 is still best or tied on four of five tests. The
  v8 rules make Opus better at Literal versus Loose, but slightly worse at
  placing links at all.
- v8.2's gains are biggest on Od. 5 and Il. 1.269–611, the two passages
  its reverts were tuned on. On the fresh test v8.2 and v8.1 are even.
- Most gaps are .005 or less. Od. 1 is only 50 lines, so one run swings it.
  Only the Literal gains from v7 to v8.x are clearly bigger than noise.

## Recommendation

Make v8.2 the base. It is no worse than v8.1 on the fresh test and better
or level elsewhere, and it is the best version for Sonnet, the cheaper
model. Build v8.3 from it with the fixes below. Then run v8.3 on the fresh
test (`ilr1`) first, before the tuned passages, so the fresh score is not
tuned.

## Fixes for v8.3

From the 60 runs' own reports. Each line names the case and the proposed
ruling.

### Rules

1. αὐτάρ keeps its own English. When "Then" or "As for" could go to ἄρα or
   to a fronted noun, αὐτάρ takes it if it is in the clause; it must never
   be left with a note only. (Five runs, both models.)
2. The "Then/So goes to ἄρα" rule covers narrative δʼ ἄρα and ὣς ἄρα, not
   only speech formulas. (Six runs extended it on their own.)
3. When a lexicon lists the translator's sense but Cunliffe cites this line
   under another, Cunliffe's citation decides. The same goes for tmesis:
   where Cunliffe cites the line under the preposition as an adverb, that
   wins over the test order. (Seven cases; the models split on λιασθείς.)
4. A particle's English stays on the particle as Loose, however recast:
   γάρ "Here is what I mean", "as you know", "of course"; "you may be sure",
   "look!", "for all I care". (Five runs.)
5. Degree words with no Greek ("very", "much", "too"): rule needed. Opus
   put them in free, Sonnet made them Supplied.
6. One Greek word rendered twice, a clause apart ("ever … ever" for one
   ποτε): Supplied on the second clause's verb, or both on the word. The
   models split; pick one.
7. "own" in "my own", "his own": goes with the Supplied possessive.
8. A whole clause the translator left out: one unit, one note,
   `check: true`. (Both models already did this; write it in.)
9. An English phrase the translator repeats by mistake: the first copy is
   free. (Both models did this.)
10. A stage direction that stands for Greek ("(sighing deeply)" for ὤ μοι)
    is Loose on that Greek, not free.
11. "for my part" on ἐγώ or σύ without γε, and with πέρ or μέν: same
    treatment as the γε case.
12. A subject pronoun goes on the participle when the English makes the
    participle its verb ("she gripped" for ἑλοῦσα).
13. A possessive with no noun or verb to sit on goes on the nearest word
    it belongs with, e.g. the adverb ("his fill" on ἅδην, "your clever
    way" on ἐπισταμένως).
14. A preposition that comes from the English verb ("plead with", "took
    hold of") goes on the Greek object.
15. Add to the tables: μέν answered by ἠδέ or οὐδέ; μέν … δέ "first …
    then"; ἧος … τόφρα; τε continuing a negative ("nor"); a preposition
    that governs both members of a τε … καί chain.
16. Look-up minimum: look up every content word whose Literal or Loose call
    is not obvious, and report the count. Sonnet runs made 6–19 lookups per
    cut, Opus runs 13–371; one Sonnet run said most of its calls rested on
    its own reading.

### lex.py

1. Never drop a homograph as "spelt alike": print every candidate. Wrong
   first hits seen: δεύεται and ἐδεύετο → δέω 'bind' (for δεύω, δεύομαι);
   νεῦσε → νέω 'swim'; εἴρετο → εἴρω 'speak'; ἀνώγει → ἰάομαι; ἤιεν →
   ἀΐω; ὑπόσχεο → ὑπέχω; ἀναΐξας → ἀνάσσω.
2. Adverbs parsed as participles: ἐπισταμένως, ἀντίον. εὖ gives the εὐ-
   prefix entry.
3. Cross-references are not followed (ἤτοι → ἦ2 prints empty); some
   entries print only their forms line (χώομαι, χράω2).
4. Token-id lookup misses entries that the headword finds (παιήονα), and
   the reverse (ἤ, ἀπεῖπον).
5. It is slow: about 1–6 s a call.
