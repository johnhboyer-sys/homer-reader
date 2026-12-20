# Prompt v8.3 test, 2026-12-20

Prompt v8.3 is v8.2 with the 16 rule fixes and the `lex.py` fixes listed
in `TEST-v82.md` (`V83-CHANGES.md`). As planned, we ran it first on the
fresh test only: Parrish's Il. 1.1–268 (`ilr1a` … `ilr1f`), Opus and
Sonnet, 12 runs. Every run passed `check_align.py` with no flags.

## Scores

Adjusted alignment error rate (lower is better).

| Version | Opus L+Lo | Sonnet L+Lo | Opus L | Sonnet L |
|---|---|---|---|---|
| v7 | .076 | .085 | .171 | .180 |
| v8.1 | .076 | .084 | **.142** | .162 |
| v8.2 | .080 | **.082** | .144 | **.161** |
| v8.3 | .079 | .088 | .163 | .171 |

v8.3 is worse than v8.2 on Literal for both models, and worse on L+Lo
for Sonnet.

## Why

Opus marked 456 English words Loose under v8.3 against 369 under v8.2
(+24%); Sonnet 453 against 429. The cause is fix 3, "when Cunliffe cites
this line under a sense, that sense decides". Five of the six Opus runs
and two Sonnet runs reported it turning close renderings into Loose
links: "spearmen" for αἰχμητάων, "harm" for ἐδηλήσαντο, "god-like" for
δῖος, "while" for ὄφρα. Parrish counts these as plain renderings.

The lookup minimum worked: Sonnet made 33–84 lookups per cut, against
6–19 under v8.2. More lookups put more cited senses in front of the
aligner, so the strict rule bit harder.

## Other faults found

- The `hom-no-greek` row still lists "you can be sure", "of course" and
  "Let me tell you" as free, without saying "when no particle stands
  behind it". The particle rule says Loose on the particle. The models
  split on these.
- Cunliffe's "Adv." reading of a preverb leaves no phrase when the
  English renders the compound ("explain" for ἔκ … ἐρέω). One Opus run's
  practice fits: keep the tmesis phrase when the English renders the
  pair.
- "that man" / "that woman" for a pronoun is Loose by the `hom-art-pron`
  row; three runs asked that it be Literal, like "those men".
- `check_align.py` flags English on a ὦ unit, but Parrish links "oh" to
  ὦ. Still open from v8.2.
- `lex.py` never offers τοιγάρ for τοὶ γάρ; misses ἠΰκομος, ἀχνύμενος
  (gives ἀχεύω), μεταφρασόμεσθα by token id; ἑσπόμεθ' near-spellings give
  ἕζομαι/ἕψομαι, not ἕπομαι.

## Recommendation

Keep v8.2 as the base. For v8.4, take v8.3 but loosen fix 3: a sense
Cunliffe lists, or that LSJ or Autenrieth cites for this line, stays
Literal; the cited sense decides only when the translator's sense differs
in meaning. Add the fixes above.

The fresh test is no longer fresh: these reports came from it. Any
further version is tuned on all five keys.
