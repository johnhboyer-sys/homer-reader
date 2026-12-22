# Metrical position: a spec

Written 2026-12-22. Nothing here is built. It answers item 4 of
`docs/next-features-handoff.md`: where in the verse does a word or phrase
stand? Example: πόδας ὠκὺς Ἀχιλλεύς, at the end of the verse only.

Every number was measured on the built corpus that day (15,687 lines of the
Iliad, 12,107 of the Odyssey), with the scanner as it stands. The scripts were
throwaway and are not in the repo; the tests in section 5 would replace them.

## 1. In short

Split the job in two.

- **Part A, verse start and verse end.** Needs no scansion. The first and last
  word of every line are already known, for all 27,794 lines, with no doubtful
  cases. This is the initial / medial / final split the handoff asks for first,
  and it answers the Achilles example.
- **Part B, the foot.** "Begins in the fourth foot" needs scansion for each
  word. The scanner works this out but does not write it down. It also has
  errors, some on lines it marks `high`, which must be measured before a page
  counts anything.

Recommendation: build A, then check the scanner against lines scanned by hand,
then decide on B.

## 2. What data exists

| Data | Where | Gives |
|---|---|---|
| Words of each line, in order | `search/offsets.json` (`line_runs`) | first and last word of the line: all Part A needs |
| Feet of each line | `<work>/scansion-NN.json` | `feet` such as `DDSDDX`, `confidence`, `notes` |
| Repeated phrases with every place | `ngrams/` | the phrases a page would list |
| Feet for each word | nowhere | must be added for Part B |

A feet string does not say which syllable belongs to which word. The scanner
knows (`build_line_slots` keeps the word number of every vowel) and throws it
away. It also does not record which syllables it ran together, so the browser
cannot work the places out from the feet.

How sure the scanner is:

| Lines | Iliad | Odyssey | Both |
|---|---|---|---|
| `high` | 12,386 | 9,456 | 21,842 |
| `ambiguous`, several answers | 2,803 | 2,296 | 5,099 |
| `ambiguous`, no answer (`unresolved`) | 498 | 355 | 853 |

The last two rows are 5,952 lines, 21.4%. The handoff says 3,302 and 2,656
ambiguous "plus 859 unresolved", but its first two figures already contain the
third.

Doubt about a line is often doubt about one or two of its words. Where all the
scanner's answers put a word in the same place, that word is settled. Counted
that way, 99,728 of 106,693 Iliad words that have a vowel are settled (93.5%),
and 77,838 of 83,088 in the Odyssey (93.7%). The unsettled ones include every
word of an unresolved line. In 13 `high` lines the feet are certain but a word's
place is not, so the check has to be made for each word.

## 3. How the scansion would be got and checked

**Got.** Keep the scanner; do not add a library. Have it return, for each word,
the place of its first and last syllable in every answer it accepts. Settled
means one place in all of them. Write that as a packed column beside
`grammar-col.bin`: 2 bytes a word, about 400 KB for both poems before
compression. Each entry holds first place, last place and a state (settled,
open, line unresolved, no vowel of its own, such as δ'). There are 18 places:
six feet, each with a long, a first short or second long, and a second short.

**`high` does not mean right.** It means the rules left one answer. Two lines
marked `high` that are wrong:

- Od. 1.21 ἀντιθέῳ Ὀδυσῆι πάρος ἣν γαῖαν ἱκέσθαι is given as `DDDSSS`. It is
  D D D S D. The scanner does not know that ἥν "his own" once began with a
  digamma, so it runs two vowels together instead.
- Od. 12.329 ἀλλʼ ὅτε δὴ νηὸς ἐξέφθιτο ἤια πάντα is given as `DSSSSS`. It is
  D S S D D, with the short syllable of νηὸς lengthened, which the scanner has
  no rule for.

**The scanner ignores accents, and they carry evidence.** A circumflex means a
long vowel. An acute on the third syllable from the end, or a circumflex on the
second, means a short vowel in the last. I tried adding those three rules:

- 323 ambiguous lines became `high` (164 Iliad, 159 Odyssey).
- 188 `high` lines had no answer left. Some were wrong before. Others are right,
  and need a rule for a short syllable that Homer lengthens, as before μεγάλῳ.
- 32 more `high` lines changed in the first five feet.

So accents help, but only with a rule for lengthening added at the same time.
The digamma list also needs a reading by a person: it contains ὄφρα, which
looks like a mistake, and lacks ἥν.

**Checked**, in this order:

1. **By hand.** Draw 200 lines at random from fixed seeds: 100 `high`, 60
   ambiguous, 40 unresolved, split between the poems. Someone who did not write
   the scanner scans them without seeing its answer. Report the error rate for
   `high`. Keep the lines as a test file.
2. **Against a published scansion**, if one can be used. David Chamberlain's
   hypotactic.com is the likely one. The site already uses his recordings under
   CC BY; whether the scansions carry the same licence has not been checked.
   Compare only; do not copy it in without John's word.
3. **Against known habits of the verse**, over all `high` lines. These do not
   prove a line right, but a jump in either shows a broken rule.
   - A word ends inside the third foot in 98.2% of Iliad lines and 98.5% of
     Odyssey lines. The handbooks should say nearly all; look up and cite one.
   - A word seldom ends after the first short of the fourth foot (Hermann's
     bridge). Of `high` lines with a dactyl there, it does in 42 of 8,644 in the
     Iliad and 31 of 6,538 in the Odyssey, leaving out small words that lean on
     a neighbour (a rough list). Many of those left are runs of small words such
     as ὅσσον τε γέγωνε.
4. **Against formulas.** πόδας ὠκὺς Ἀχιλλεύς stands in the same place all 30
   times, δῖος Ἀχιλλεύς all 55, πολύμητις Ὀδυσσεύς all 80.

## 4. What the reader would see

**Part A.** A choice on a searched word or phrase: anywhere, starts the verse,
ends the verse, neither. A phrase that crosses a verse end is none of these; it
belongs on the enjambment page and is shown as "crosses". No warning is needed,
because nothing is doubtful. The words rest on the line division of the two
printed texts, which the site already follows.

**Part B.** A page, "Place in the verse", beside Phrases and Enjambment. The
reader types a word or phrase, or picks from a list. The page draws the six feet
as a strip with a count at each place where the phrase begins, then lists the
lines, each opening in the reader. Choosing a place narrows the list.

- Counts come from the lines listed, never from the raw search result.
- Unsettled places are counted apart and named: "76 begin here. 3 are in lines
  the scanner could not settle." They never go into a place's count, and a
  reader can open them.
- A share is worked out over settled places only, and says so.
- If the hand check finds errors in `high`, the page gives the rate it found.
- The strip is also given as a table, for screen readers and phones.

Out of scope: the main break in the line (caesura). It is a judgement and is not
in the data. The page may say a word ends in the third foot; it should not say
"the caesura is here".

## 5. Tests, written first

Part A:

- πόδας ὠκὺς Ἀχιλλεύς ends the verse at every occurrence.
- A one-word line, or a phrase that fills the line, both starts and ends it.
- τε καί at Il. 2.676/677 is neither start nor end; it crosses.
- A bracketed line and a line after a numbering gap keep their own first and
  last word.
- Start, end, both, neither and crosses add up to the number of lines listed.

Part B:

- For Il. 1.1 and the nine other hand-checked lines in
  `test_apparatus_scansion.py`, the place of every word, written out by hand.
- Od. 1.21 and 12.329 come out as given above. Both fail today.
- A word whose answers disagree is open, even on a `high` line (Il. 7.231).
- **Fails if an open word is counted at a place.** The same for an unresolved
  line.
- A word with no vowel has no place of its own and does not move its neighbour.
- The column has one entry for each word, checked in preflight as the grammar
  column is.
- Two runs give the same bytes.
- The share of `high` lines with a word end in the third foot stays above a
  floor set from the numbers above.
- The 200 hand-scanned lines: the error rate may fall but not rise.

## 6. For John to decide

1. **Part A first, by itself?** Recommended.
2. **Where does Part A go:** the search page, `/phrases`, or both? Recommended:
   the search page, because words need it as well as phrases.
3. **Who scans the 200 lines?** It should be a person who reads Homeric verse.
4. **What error rate in `high` is good enough to publish counts?** Suggested: no
   more than 1 in 50, with the rate shown on the page.
5. **May the scanner change?** Accents, lengthening and the digamma list would
   alter the Meter marks already in the reader. Recommended: yes, as a separate
   change with a list of every line whose feet move.
6. **Is ὄφρα in the digamma list on purpose?**
7. **Editions.** The Greek editions have their own words and their own scansion.
   Recommended: leave them out of both parts at first and say so on the page.
