# Prompt v8: proposed Homeric rulings (2026-12-19)

Every ruling here is proposed. Each names its table row in `construction-table-v8.json` (ids `hom-*`); `prompt_v8.py` carries all of them, and uses the recommended option for each decision below. "v7" lines give what the 24 blind v7 runs on Il. 1.1–268 and Od. 1.1–50 reported, as summarised to me; I did not open the runs. All examples are from outside the test passages; Murray's English throughout. Cunliffe, Monro and Smyth are read with `lex.py` and `gram.py`.

L = Literal, Lo = Loose, S = Supplied.

## Decisions for John

1. **Possessives with no Greek behind them** ("in his heart" for κατὰ φρένα, Il. 2.3).
   (a) Always Supplied, with a note. (b) Literal on the noun when it names a part of the body or the mind of the clause's subject; Supplied with a note otherwise.
   Recommend (b). Greek leaves the possessor unsaid when it is plain (Smyth 1121), and (a) puts a note on almost every line of Homer.
2. **Epithet rendered as a relative clause** ("Apollo that worketh afar" for ἑκάεργος, Il. 5.439; "Zeus that beareth the aegis" for αἰγιόχοιο, Il. 2.157).
   (a) Literal while the clause stays within Cunliffe's or LSJ's gloss. (b) Always Loose.
   Recommend (a). The clause spells out a compound adjective the way "which is" spells out an attributive, which v7 already calls Literal.
3. **English clefts with no Greek words** ("Yet it is on Alcinous here that deed and word depend" for Ἀλκινόου δ' ἐκ τοῦδ' ἔχεται ἔργον τε ἔπος τε, Od. 11.346).
   (a) "free", with a note (what v7 runs did). (b) Loose on the unit of the Greek word that stands first for stress, with a note.
   Recommend (b). The cleft renders that word's first place, so a reader pointing at the word should see it.
4. **An address put in place of ὦ πόποι** ("Comrades", "Friends").
   (a) Loose on ὦ πόποι, with a note. (b) Supplied, with a note; ὦ πόποι gets its own note giving its sense (Cunliffe: surprise, grief, anger, rebuke).
   Recommend (b). ὦ πόποι is a cry, not an address; linking "Comrades" to it would tell a reader without Greek that πόποι means comrades.

## 1. Prepositions

- **Tmesis** (ἐκ … ὄρουσεν "leapt forth", Il. 3.325). Proposed: the preposition and the verb are two units in one phrase, kind `hom-tmesis`. The preposition takes its adverb sense, L ("forth"); the verb takes its own, L. English that renders only the compound goes to the phrase, L ("promising" for ὑπὸ δ' ἔσχετο, Od. 4.525; "weeping" for κατὰ δάκρυ χέουσαν, Il. 6.459). Note on the phrase names the compound. Never one unit across both tokens; never `prep-compound`.
  Authority: Monro 175, 176 (tmesis and the adverb use cannot be told apart, so treat them alike); Smyth 1638, 1650; Cunliffe gives each preposition an "Adv." sense.
  v7 split three ways: phrase with prefix unlinked; prefix and verb each linked; `prep-compound`.
- **Preposition as adverb, no case** (ἐν δ' Ἔρις "therein is Strife", Il. 5.740; ἀνὰ δ' … ἔστη "up rose", Il. 2.278-79). Proposed: own unit, adverb English, L. With the verb understood, "is" or "are" goes to it, L. If a verb later completes it, treat as tmesis.
  Authority: Monro 175, 177; Smyth 1639, 1642.
  v7: no row (ἐν, ἐς, ἀνά standing alone were reported).
- **Anastrophe** (νεῶν ἄπο "from the ships", Il. 2.91). Proposed: as `prep-phrase`; the accent changes nothing. ᾧ ἔπι: relative "which", preposition "on".
  Authority: Smyth 175, 1665; Monro 180.

## 2. The article and ὅ

- **Article as pronoun** (ἀλλ' ὅ γε μερμήριζε "for he was pondering", Il. 2.3). Proposed: its own unit; "he", "him", "this" L; a name for it ("Zeus") Lo. In ὅ γε, γε is its own unit with no English and a note. Only a noun in apposition rendered "the" + noun brings in `art-the`.
  Authority: Monro 256-259; Smyth 1100-1102.
  v7: its article rule assumes Attic; the runs reported ὁ, ὅ γε, τόν as pronouns and τό, τοῦ, τά as relatives with no row to follow.
- **Article as relative** (τά "that", Il. 7.146). Proposed: its own unit, "who", "which", "that" L.
  Authority: Monro 262; Smyth 1105.
- **ὅ, ὅ τε = ὅτι** ("for that", Il. 16.433). Proposed: ὅ takes "that", "because", "for that", L; τε gets a note.
  Authority: Monro 269-270.

## 3. Particles

- **Epic τε** (ὅς τε … ἀνάσσει "that is king", Il. 2.669). Proposed: own unit, no English; note: τε marks the clause as a standing fact or general truth. Never "and".
  Authority: Monro 263, 332; Smyth 2970-2972.
  v7: no row (οἵ τε, ὅ τ' reported).
- **ἄρα, ἄρ, ῥα, τάρ** (μέν ῥα "Now", Il. 2.1). Proposed: own unit; "so", "then", "now" L; else no English and a note giving the sense (next step of the story; or a reason seen afterwards). τάρ = τ' ἄρ in one token: one unit, note names both.
  Authority: Monro 347; Smyth 2787, 2789; Cunliffe ἄρα 1, 2.
- **ἤτοι** (Il. 3.168 "Verily"). Proposed: own unit; "verily", "truly" L, or no English and a note. ἤτοι … δέ / αὐτάρ / ἀλλά: one phrase, as μέν … δέ.
  Authority: Monro 338, 346; Autenrieth ἤτοι. (Smyth 2858 is the other ἤτοι, 'either'.)
- **Asseverative ἦ; ἦ μέν in oaths** (ἦ δή "verily … ere now", Il. 2.272; ἦ μέν "lo", Il. 24.749). Proposed: ἦ takes "verily", "surely", "lo", L. In ἦ μέν, μέν is its own unit with no English and a note (= μήν 'surely'); the two are one phrase.
  Authority: Monro 338, 345; Smyth 2864, 2895.
- **μέν = μήν** (οὐ μάν "verily not", Od. 11.344). Proposed: own unit; "verily", "surely" L, or a note. Not paired with a δέ that does not answer it.
  Authority: Monro 342-345; Smyth 2895, 2920.
- **Pairs μέν … ἀλλά, μέν … αὐτάρ, ἤτοι … δέ** (Il. 2.1-2). Proposed: one phrase; "but" goes to the answering particle.
  Authority: Monro 336, 337, 342; Smyth 2904.
- **Apodotic δέ** (σὺ δέ "then do thou", Il. 5.261). Proposed: "then" L, or no English and a note: δέ opens the main clause after the εἰ / ὅτε / relative clause.
  Authority: Monro 334; Smyth 2837.
- **Resumptive second δέ; δέ after οὔτε.** Proposed: resumptive δέ has no English and a note; δέ after οὔτε takes "nor" or "and", L.
  Authority: Monro 333-334; Smyth 2839.
- **Narrative δέ as "now", "then", "so".** Proposed: L.
  Authority: Smyth 2836.
- **περ** (μάλα περ … χατίζων "for all his great longing", Od. 11.350). Proposed: own unit; "very", "even" L; with a concessive participle "though", "however", "for all" L on περ. καὶ … περ: one phrase.
  Authority: Monro 353; Smyth 2965; Cunliffe περ 1, 2.
- **νυ, θην, που, τοι** (οὔ θην "verily … not", Il. 16.852). Proposed: own unit; senses as in Cunliffe, L; else a note. τοι is the pronoun only where a dative makes sense.
  Authority: Monro 346, 349-352; Smyth 2984-2985.
- **τε … τε chains** (μάχεσθαί τε φρονέειν τε "both in war and in counsel", Il. 6.79). Proposed: each English "and" goes to the connective at the same join; "both" to the first τε; a τε the English drops has no English; the phrase note covers it.
  Authority: Monro 331; Smyth 2973-2974, 2981.
- **πρὶν … πρίν** ("first … or ever", Il. 2.348-49). Proposed: two units, one phrase; first "first", "before"; second "before", "ere", "or ever". Same for πάρος … πρίν.
  Authority: Smyth 2440a; Monro 236, 297.

## 4. κε, ἄν and the moods

- **Modals.** Proposed: a modal in the English ("would", "may", "will", "shall") goes to κε / ἄν when the Greek has one, else to the verb. κε with no English: note (it points to a particular case in the future). εἰ κε / αἴ κε "if so be" is one phrase. ὅς κε "whoever": "whoever" to ὅς, κε a note. (νῦν γάρ κεν ἕλοι "since now he may take", Il. 2.12.)
  Authority: Monro 283, 292, 362-363; Smyth 1793, 2339.
  v7: no Homeric row; εἰ κε, ὅς κε, κε + subjunctive and κεν + future reported as unfitted.
- **Subjunctive as future** (καί ποτέ τις εἴπῃσιν "And some man shall say", Il. 6.459). Proposed: "shall", "will" on the verb, L; no note.
  Authority: Monro 275-276; Smyth 1810.
- **Optative of wish** (καί ποτέ τις εἴποι "And some day may some man say", Il. 6.479). Proposed: L while the English keeps it a wish or request ("may", "would that", "grant that", an imperative, "let"); Lo only for a statement of fact.
  Authority: Monro 299; Smyth 1814-1815.
  v7: δοῖεν Literal, λύσαιτε Loose in the same runs.

## 5. Place

- **Directional -δε written as δέ** (πρὶν Ἄργος δ' ἰέναι "to depart first to Argos", Il. 2.348). Proposed: when δέ follows an accusative of place after a verb of motion and is not the clause's connective, it is the suffix -δε. Noun and δέ are one unit, taking "to" + noun, L. Note: δ' here is the suffix -δε 'to', not the particle δέ.
  Authority: Monro 335; Smyth 342, 1589.
  v7: split off as a token and taken for the particle δέ.
- **Accusative of goal** (Ἄργος ἱκέσθαι "return … to Argos", Il. 2.115). Proposed: "to" on the noun, L.
  Authority: Monro 140; Smyth 1588.

## 6. Epithets and names

- **One English word for several Greek** (πόδας ὠκύς "swift-footed", Il. 9.307; εὐρὺ κρείων "wide-ruling", Il. 3.178; εὖ ναιόμενα "well-peopled", Il. 9.149). Proposed: one unit (v7 unit exception 2), L within Cunliffe's sense. If the English splits ("swift of foot"), each word its own unit, in a phrase.
  Authority: Monro 134, 137; Smyth 898, 1601.
- **Epithet as relative clause.** Decision 2. Proposed (a): all of the clause on the epithet, L.
- **A noun added to an epithet standing alone** ("the god" for ἑκηβόλος). Proposed: S, note names who is meant.
  Authority: Smyth 1021 (adjective as noun).
- **Patronymic** (Ἀτρεΐδῃ "son of Atreus", Il. 2.6). Proposed: all of "son of X" on the one word, L.
  Authority: Monro 117; Smyth 845.

## 7. Address and cries

- **"O", "thou", "ye" before a bare vocative** (οὖλε ὄνειρε "thou baneful Dream", Il. 2.8). Proposed: on the vocative, L: it spells out the case.
  Authority: Monro 164; Smyth 1283-1284.
- **ὦ πόποι** ("Out upon it", Il. 2.157). Proposed: one unit; "alas", "out upon it", "ah well", "look you" L (Cunliffe). An address in its place: decision 4.
  Authority: Monro 267; Smyth 904; Cunliffe πόποι.
- **ὤ μοι** ("Ah, woe is me", Il. 16.433). Proposed: one unit, L. A following ἐγών is its own unit with a note unless the English has a second "me".
  Authority: Smyth 904, 1288.
- **Checker bug.** `check_align.py` stripped accents and breathings, so ᾧ (relative) and ὤ (cry) counted as ὦ. Fixed: only ω with smooth breathing and circumflex counts, and ὦ before πόποι is exempt. Test in `test_check_align.py`: fails on the old checker, passes now.

## 8. Possessives

- **No Greek behind the possessive.** Decision 1. Proposed (b).
- **Possessive dative** (τὼ δέ οἱ ὤμω "his two shoulders", Il. 2.217). Proposed: "his", "my" on the dative, L.
  Authority: Monro 143; Smyth 1481.
- **φίλος as 'own'** (φίλον ἦτορ "his heart"). Proposed: "his", "my", "own" on φίλος, L.
  Authority: Cunliffe and LSJ φίλος ('one's own').

## 9. Negatives

- **οὐ … ποτε, οὔ πω, οὔτε ποτέ, οὔ τι** (οὔ πω ἴδον "have … never yet beheld", Il. 3.169). Proposed: "never", "nowise", "in no wise" on the negative, L; "ever", "yet" on ποτε, πω if the English has them, else no English; one phrase with a note.
  Authority: Monro 355-356; Smyth 2688, 2761.
  v7: no row for "never" and "in no wise" over two Greek words.
- **μή … οὐ.** Proposed: "lest … not", "that … not", L; one phrase.
  Authority: Monro 358; Smyth 2221.
- **Negative oath οὐ μά** (οὐ μὰ Ζῆν' "Nay, verily by Zeus", Il. 23.43). Proposed: οὐ "Nay", "No"; μά "by" (and "verily" if the English has it), L; one phrase.
  Authority: Smyth 1596, 2894.

## 10. Others

- **Dual** (τὼ δὲ βάτην "So the twain went their way", Il. 9.192). Proposed: "two", "both", "twain" L on the word; plural English verb for dual verb, L, no note.
  Authority: Monro 173; Smyth 999.
- **Infinitive of respect** (μάχεσθαί τε φρονέειν τε "in war and in counsel", Il. 6.79). Proposed: "in", "to" L on the infinitive; an English noun for it ("war") Lo.
  Authority: Monro 232; Smyth 2001-2002.
- **Infinitive as imperative** (ἀγορευέμεν "tell him", Il. 2.10). Proposed: imperative and any "thou" on the infinitive, L; an added object ("him") S.
  Authority: Monro 241; Smyth 2013.
- **Whole and part** (ἑκάστῳ καρδίῃ "in the heart of each man", Il. 2.451-52). Proposed: each word its own unit; "of" or 's on the whole, L; the two in one phrase, kind `hom-whole-part`.
  Authority: Smyth 985, 1601; Monro 137, 143.
- **English cleft.** Decision 3. Proposed (b).
- **One Greek word rendered twice.** Proposed: both English words on that unit; L if the second is a pronoun the English needs, Lo if it adds sense; note says the English names it twice. No example found outside the test passages.
- **Bracketed (athetized) lines.** Proposed: align as any other line, no note on the bracket. If the translator leaves one out, its units have no English and one note says so.
- **Speech formulas** (Τὸν δ' ἀπαμειβόμενος προσέφη πόδας ὠκὺς Ἀχιλλεύς "Then in answer to him spake swift-footed Achilles", Il. 9.307). Proposed: every word its own English, all L: τόν "to him" (pronoun; accusative of the person addressed), δ' "Then", ἀπαμειβόμενος "in answer", προσέφη "spake", πόδας ὠκύς "swift-footed" (one unit). φωνήσας "spake and" for a participle made a finite verb, L.
  Authority: Monro 140, 257; Autenrieth ἀπαμείβομαι.

## Lexicon

- **Cunliffe first.** Proposed: a rendering within a sense Cunliffe gives for Homer is Literal even where LSJ lacks it; the aligner reads Cunliffe (`lex.py <cut> <id> --short`) before calling Literal or Loose.

## Counts

46 rulings above (one bullet each), 4 of them the decisions at the top. 37 new table rows (`hom-*`), 122 rows in all. The Homeric rows carry a `monro` field (the v7 rows have it empty); otherwise the schema is v7's.
