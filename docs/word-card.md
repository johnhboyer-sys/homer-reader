# The word card's definitions and the order of its readings

On the branch `claude/word-card-definitions`. **Not merged, not deployed.** The design of the card itself is a separate question, open in aristotle-reader (`HANDOFF-WORD-CARD.md`
on `claude/word-card-refine`); nothing here depends on it.

**Why.** On 30 December 2026 John saw ἰατρικός defined as "of" in the Aristotle reader: "Regardless of which style, a summary def like this as "of" is unacceptable." The glosses are
Morpheus's, the first italic words of each LSJ entry, so they stop short, come out blank, or give LSJ's oldest sense. Readings came in alphabetical order, so a rare word could open the card.
John: "Let's fix this and see if it's broken on the other readers too", then "Yep. Have subagents do through audit."

**What.** `pipeline/homer_pipeline/word_card.py`, run last in stage 7 (`emit_analyses`), with two tables:

- `word_definitions.json`: 2,705 headwords and the definition to show.
- `reading_order.json`: 1,728 forms and the headword to put first. The first reading is also the one the lexicon counts.
  A key that begins with a work ("Protagoras e(/cei") speaks for that work alone.

A gloss written for one form (crasis, a dialect form, a hand-made override) is kept.

| Live data, 199,080 running words | Before | After |
|---|---|---|
| Card opens on a blank definition | 9,337 | 0 |
| Card opens on another headword | | 9,831 |
| Card opens on another definition | | 131,144 |

**Who checked.** AI models wrote the tables; other AI readers then checked the order, the definitions, and the words that came first only after reordering, against LSJ and lines of the text.
After a Codex review of the Aristotle tables (1 January 2027) the words used three times or fewer were read once more, each in its own line.
**John has not read them.**

## To put it on the site

A full build does it. Without the Morpheus table: `python -m homer_pipeline.word_card apply <dist>` changes built data, and `check <dist>` fails if any form is not as the tables say, or if it finds
nothing to examine. The lemma pages and search indexes must then be rebuilt too.

**Decide first:** 509 headwords lose every use and 167 gain one, so that many lexicon pages go or appear. What should the old addresses do?

## Known gaps

- Forms with no right reading among their choices (each needs an override): ἔνεσαν, σπῆι, πέπασθε, λελασμένος, κάλ', and ἔρειο (Il. 11.611, "ask", filed under ἐρῶ).
- One order per form, so a form that is two words keeps the commoner first: λίπ' is λίπα "richly" in 9 of 14 places and "left" in 5; καρπῷ is "wrist" in 11 of 12 and "fruit" at Il. 8.307.
- The rulings in `short_def_corrections.json` were kept.
- A form that is written with a capital anywhere keeps only its proper-name reading, even where it is the plain word. The definitions give the plain sense first; the real fix is in the parse filter.
