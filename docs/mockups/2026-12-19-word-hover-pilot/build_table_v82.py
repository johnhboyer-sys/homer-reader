"""Build construction-table-v82.json: the v8.1 table (construction-table-v81.json, unchanged on disk)
with the v8.2 changes listed in V82-CHANGES.md: rows replaced by id, fields patched, and new Homeric rows added.
Run: python3 -I build_table_v82.py [HERE]   (HERE defaults to this script's folder)"""
import json, sys
from pathlib import Path

HERE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
T81 = json.loads((HERE / "construction-table-v81.json").read_text())

L, Lo, S, FREE = "Literal", "Loose", "Supplied", "free"


def row(id, construction, example, renderings, level, links, smyth, monro, check=None, conflict=None, hard=False):
    """As build_table_v81.row (that script writes its table on import, so the helper is repeated here)."""
    return {"id": id, "construction": construction, "example": example,
            "renderings": [{"en": en, "call": c} for c, en in renderings],
            "level": level, "links": links, "smyth": smyth, "cgcg": [], "gmt": [], "hard": hard,
            "john": None, "conflict": conflict, "check": check, "monro": monro}


# Rows of v8.1 replaced whole (same id).
REPLACE = [
    # Revert (a): English prepositions go to the Greek preposition or compound verb.
    row("prep-compound", "Preposition in a compound verb; an English preposition that renders the prefix",
        "ἐκμανθάνειν \"learning off\" (Ion 530c1); ἐπὶ δικαστήριον ἀναβέβηκα \"I have come before the court\" (Apology 17d2); "
        "the Homeric case is a compound with ἐκ- or ἀπο- and a genitive, rendered \"out of\" or \"away from\" the place",
        [(L, "a particle or preposition for the prefix (off, up, away, together)"), (L, "a perfective prefix left unrendered"),
         (L, "out of, away from, up through, on to (the prefix with the case it takes: on the verb)")],
        "word",
        "One token: the prefix's English goes to the verb. When the English renders the prefix as a preposition before the verb's object "
        "(\"out of\" for ἐκ-, \"away from\" for ἀπο-), the whole English preposition goes to the verb, \"of\" or \"from\" included; "
        "the object keeps only its own English. A second English preposition that renders the object's case alone (\"to\" for a bare dative) goes to the object.",
        [1384, 1545, 1646, 1648], [],
        check="An English preposition that renders a compound verb's prefix is in the verb's unit, not the object's."),
    row("hom-tmesis", "Tmesis: a preposition standing apart from the verb it belongs with; deciding tmesis, adverb, anastrophe or preposition",
        "Πάριος δὲ θοῶς ἐκ κλῆρος ὄρουσεν \"and straightway the lot of Paris leapt forth\" (Il. 3.325); κατὰ δάκρυ χέουσαν \"weeping\" (Il. 6.459)",
        [(L, 'forth, out, down, up, away, off, round (the preposition\'s adverb sense: Cunliffe lists it as "Adv.")'),
         (L, "the verb's own English (\"leapt\")"),
         (L, "one English verb for the compound, on the phrase (\"weeping\" for κατὰ … χέουσαν, \"promising\" for ὑπὸ δ' ἔσχετο, Od. 4.525)"),
         (L, "no English on the preposition, when the verb's English already covers the compound: the phrase note")],
        "phrase",
        "Decide a preposition standing apart in this order, and stop at the first test that holds. "
        "(1) It follows a noun or pronoun in a case it takes and its accent is thrown back (ἄπο, ἔπι, πέρι): anastrophe (hom-anastrophe). "
        "(2) A noun or pronoun in a case it takes stands next to it (only particles between) and the English renders the two as a preposition and its object: prep-phrase. "
        "(3) A verb in its clause makes with it a compound that Cunliffe or the LSJ lists (ἐκ … ὄρουσεν, ἐξορούω): tmesis, this row. "
        "(4) Otherwise it is an adverb (hom-prep-adverb); with no verb in its clause it stands for the predicate (Monro 177). "
        "In tmesis the preposition and the verb are two units, grouped in one phrase of kind hom-tmesis. The preposition takes the English of its adverb sense; the verb takes its own. "
        "English that renders only the compound (καταχέω, ὑπίσχομαι) goes to the phrase, and the phrase note gives the compound. "
        "If the verb's English already renders the compound, the preposition has no English and the phrase note covers it. "
        "Never one unit across the two tokens; never prep-compound, which is for one written token. "
        "Monro 175-176: Homer does not mark tmesis off from the adverb; the order above is a convention, so apply it every time. "
        "ἂν, ἂμ, κάδ, πάρ before a consonant may be apocopated prepositions (hom-an-apocope).",
        [1638, 1639, 1650], [175, 176, 177],
        check="The preposition's unit has its own English or sits in a phrase with a note.", conflict="prep-compound"),
    # Revert (b): modals go on the verb; κε / ἄν join the verb's unit unless the English has a word of their own for them.
    row("hom-ke", "κε(ν) and ἄν with the subjunctive, optative, future or past indicative: εἰ / αἴ κε; ὅς κε, ὅτε κε; κε and ἄν in one clause",
        "νῦν γάρ κεν ἕλοι πόλιν εὐρυάγυιαν \"since now he may take the broad-wayed city\" (Il. 2.12): κεν … ἕλοι \"he may take\", one unit",
        [(L, "would, might, may, could, should, will, shall (the modal, with the verb's English, in the unit of κε and its verb)"),
         (L, "the verb's English alone, when the English has no modal (κε still in the verb's unit)"),
         (L, "then, in that case, haply, perhaps, so be (\"if so be\"), else (a word for κε besides the modal: κε its own unit)"),
         (L, "whoever, whatever, whenever (on the relative or conjunction; κε in the verb's unit when the verb has a modal, else with the relative)")],
        "word",
        "The English modal goes to the verb, with the verb's English. κε or ἄν is then not a unit of its own: it is in one unit with the verb it goes with, "
        "as an article is with its noun, even when words stand between. This holds with the subjunctive, the future, the optative and the past indicative alike. "
        "When κε and ἄν both stand in one clause, or κε stands twice there, all of them are in the verb's unit. "
        "κε or ἄν is its own unit only when the English has a word for it besides the modal: \"then\", \"in that case\", \"haply\", \"perhaps\", \"so be\" (\"if so be\" for εἰ κε), "
        "\"else\" (an unspoken condition); that word goes to it, and the modal still goes to the verb. "
        "ὅς κε, ὅ κε, ὅτε κε rendered \"whoever\", \"whatever\", \"whenever\": the English goes to the relative or conjunction. "
        "κε joins the verb's unit when the verb's English has a modal (\"whoever may come\"); when it has none (\"whoever obeys\"), κε is in one unit with the relative. "
        "κε or ἄν with no verb of its own in the clause (Smyth 1766) is its own unit, and its note names the verb understood. "
        "κε or ἄν with no English at all needs no note when it is in the verb's unit; give one if its force matters (it points to a particular case in the future, Monro 362). "
        "In Homer this row replaces an-potential and an-unreal. ἤν, ἐπήν hold the ἄν inside them (hom-en). "
        "An ἄν or ἂν standing first, before a consonant and with no verb it could modify, may be ἀνά (hom-an-apocope).",
        [1765, 1766, 1793, 2339], [275, 276, 362, 363],
        check="κε or ἄν with no English of its own is in its verb's unit; an English modal is never on κε or ἄν alone.", conflict="an-potential"),
    # Revert (c): "then" goes on ἄρα when ἄρα is there.
    row("hom-speech-formula", "Speech formulas: τὸν δ' ἀπαμειβόμενος προσέφη; τὸν δ' ἄρ' ὑπόδρα ἰδών; ὣς ἄρ' ἔφη; ἀπαμείβετο φώνησέν τε; ἔπεα πτερόεντα προσηύδα",
        "Τὸν δ' ἀπαμειβόμενος προσέφη πόδας ὠκὺς Ἀχιλλεύς \"Then in answer to him spake swift-footed Achilles\" (Il. 9.307); "
        "καί μιν φωνήσας ἔπεα πτερόεντα προσηύδα \"So he spake, and addressed him with winged words\" (Il. 2.7)",
        [(L, "to him, to her (τόν, τήν: the person addressed)"),
         (L, "Then, So, Now (on ἔπειτα, τότε or ἔνθα if there; else on ἄρα, ἄρ, ῥα if there; else on δέ)"),
         (L, "and, but (δέ, when ἄρα takes \"then\")"), (L, "no English on δέ, when ἄρα takes the only connective word: a note"),
         (L, "in answer, answering (ἀπαμειβόμενος)"), (L, "spake, said, addressed"),
         (L, "spake and (a participle φωνήσας rendered as a finite verb with \"and\")")],
        "word",
        "Every word is its own unit with its own English; no phrase is needed. τόν is the pronoun (hom-art-pron), the accusative of the person spoken to (Monro 140): \"to him\" goes to it. "
        "\"Then\", \"So\" or \"Now\" goes to a Greek word that means 'then' (ἔπειτα, τότε, ἔνθα) when the clause has one; otherwise to ἄρα, ἄρ or ῥα when the clause has it (hom-ara); only otherwise to δέ. "
        "When ἄρα takes \"then\", δέ takes \"and\" or \"but\" if the English has it, and otherwise has no English and a note.",
        [1100], [140, 257]),
    row("hom-ara", "ἄρα, ἄρ, ῥα, and τάρ (τ' ἄρ)",
        "Ἄλλοι μέν ῥα θεοί \"Now all the other gods\" (Il. 2.1)",
        [(L, "so, then, now, thereupon, accordingly"), (L, "it seems, it turns out (of a reason seen afterwards)"), (L, "no English: a note")],
        "word",
        "Its own unit. An English \"then\", \"so\" or \"now\" goes to ἄρα when ἄρα is in the clause and no Greek adverb of time (ἔπειτα, τότε, ἔνθα) is there; δέ beside it takes \"and\", \"but\" or nothing (hom-speech-formula). "
        "With no English, the note gives its sense: it marks the next step of the story, or a reason seen afterwards (Cunliffe ἄρα 1, 2). τάρ is τ' ἄρ in one token: one unit, and the note names both.",
        [2787, 2789], [347], conflict="prt-connective"),
    # Revert (d): a left-out copula is Supplied, in the predicate word's unit.
    row("hom-copula", "Copula left out: ἐστί, εἰσί, ἦν understood",
        "οὐκ ἀγαθὸν πολυκοιρανίη \"No good thing is a multitude of lords\" (Il. 2.204): \"is\" Supplied in ἀγαθόν's unit",
        [(S, "is, are, was, were, be (in the predicate word's unit; note: sc. ἐστί)"),
         (S, "there is, it is (in the subject's unit when there is no predicate word: \"there is fear\" for δέος)"),
         (L, "is, are with a preposition used as an adverb that stands for the whole predicate (hom-prep-adverb)")],
        "word",
        "The English copula has no Greek behind it: it is Supplied, in the unit of the predicate word (the adjective, noun or adverb it joins to the subject), with a note: sc. ἐστί (Smyth 944). "
        "With no predicate word (\"there is fear\"), it goes in the subject's unit, with any dummy \"there\" or \"it\". "
        "The one exception is a preposition used as an adverb with no verb: Monro 177 makes it the predicate itself (ἔνι = ἔνεστι), so \"is\" is Literal on it (hom-prep-adverb).",
        [944, 945], [177], check="A copula with no Greek verb is Supplied, with a note, except on a preposition standing for the predicate."),
    row("hom-prep-adverb", "Preposition used as an adverb, with no case; with ἐστί or εἰσί understood (ἔνι, πάρα, ἔπι)",
        "ἐν δ' Ἔρις \"therein is Strife\" (Il. 5.740)",
        [(L, "therein, thereon, among them, up, round about (the adverb sense)"),
         (L, "is, are, was with it, when no verb is written (\"therein is\"): the preposition stands for the predicate")],
        "word",
        "The preposition is its own unit with its adverb English. When no verb is written, it stands for the whole predicate (Monro 177: ἔνι = ἔνεστι, πάρα = πάρεστι), "
        "so the English \"is\" or \"are\" goes to it, Literal; this is the one Literal copula (hom-copula). When a verb in its clause completes it, follow hom-tmesis.",
        [1639, 1642], [175, 177]),
    row("hom-possessive", "Possessives the English adds: \"his\", \"my\", \"your\" with no Greek; possessive dative (οἱ, μοι, τοι); φίλος 'own'; a possessive in an idiom with no noun",
        "τὼ δέ οἱ ὤμω κυρτώ \"and his two shoulders were rounded\" (Il. 2.217); κατὰ φρένα \"in his heart\" (Il. 2.3)",
        [(L, "his, my, your, for a dative of the person (οἱ, μοι, τοι) beside a noun"),
         (L, "his, my, own, for φίλος as an adjective of a part or a person close to the possessor (Cunliffe φίλος 'own')"),
         (L, "your, his, for a possessive adjective (σός, ἑός, ὅς); the article beside it is in the noun's unit"),
         (S, "his, her, their, my, your, with no Greek word behind it, for any noun (body, mind, emotion, or other); note"),
         (S, "his, my, your in an English idiom with no Greek noun (\"on your way\", \"my fill\"): in the verb's unit; note")],
        "word",
        "A possessive with a Greek dative, φίλος 'own' or a possessive adjective behind it goes to that word. One with no Greek behind it is always Supplied, "
        "in the unit whose English holds the noun it goes with, and the note names whose it is. This holds for parts of the body and the mind (\"in his heart\" for κατὰ φρένα), "
        "for every other noun (\"his wrath\"), for a noun the English makes of a participle (\"your grief\" for ἀχνύμενος: in the participle's unit), "
        "and for φίλοι used as a noun (\"his friends\"). When the English noun is part of an idiom with no Greek noun behind it (\"send you on your way\", \"eat my fill\"), "
        "the possessive goes Supplied in the unit of the verb whose English holds the idiom. In τὸ σὸν μένος \"your might\", σόν takes \"your\" and τό is in μένος's unit with no English.",
        [1121, 1481], [143], check="A possessive with no Greek behind it is Supplied, with a note."),
    row("hom-art-pron", "ὁ, ἡ, τό as a pronoun (Homer's usual use): ὁ δέ, ὁ γάρ, τὸν δέ, ὅ γε, αὐτὰρ ὁ; as a demonstrative with a noun",
        "ἀλλ' ὅ γε μερμήριζε \"for he was pondering\" (Il. 2.3)",
        [(L, "he, she, it, him, her, they, them"), (L, "this, that, this one, the other"), (L, "the one … the other (ὁ μὲν … ὁ δέ)"),
         (Lo, "a noun for the pronoun: the person's name (\"Zeus\") or a common noun (\"the city\")"),
         (L, "the (when a noun in apposition follows and the English has \"the\" + noun: ὃ γέρων \"the old man\")"),
         (L, "that, those, this (with its noun: τῶν ἀνδρῶν \"those men\", one unit)")],
        "word",
        "The article is its own unit and takes the pronoun. It joins a following noun in one unit when the English renders the two as \"the\" + noun (ὃ γέρων \"the old man\"; art-the) "
        "or as a demonstrative + noun (\"those men\"). When the English gives a pronoun for it and then the noun (\"he, the old man\"), the two are units of their own in one phrase. "
        "When the article stands apart from the noun the English puts \"the\" before (τὸν Χρύσην ἀρητῆρα \"the priest Chryses\"), it joins that noun. "
        "A noun the English uses in place of the pronoun, a name or a common noun, is Loose on it. "
        "In ὅ γε, ὅ takes the pronoun and γε is its own unit, with no English and a note, unless the English stresses the pronoun (\"he it was\"). \"as for him\" for ὁ: see hom-as-for.",
        [1100, 1101, 1102], [256, 257, 258, 259],
        check="In Homer a bare ὁ, ἡ, τό before μέν, δέ, γάρ, ἄρα, or after αὐτάρ, ἀλλά, ἤτοι, is a pronoun, not an article.", conflict="art-the"),
    row("hom-e", "Asseverative ἦ; ἦ μέν in oaths and assurances; ἦ δή, ἦ μάλα; ἦ 'he spoke'",
        "ὢ πόποι ἦ δὴ μυρί' Ὀδυσσεὺς ἐσθλὰ ἔοργε \"Out upon it! verily hath Odysseus ere now wrought good deeds without number\" (Il. 2.272); "
        "ἦ μέν μοι ζωός περ ἐὼν φίλος ἦσθα θεοῖσιν \"lo, when thou livedst thou wast dear to the gods\" (Il. 24.749)",
        [(L, "verily, surely, truly, in truth, lo, be sure"), (L, "no English: a note (ἦ μέν before an infinitive of an oath, when \"that\" goes to the infinitive)"),
         (L, "he spoke, said she (ἦ, imperfect of ἠμί, in ἦ ῥα, ἦ καί: Cunliffe ἠμί)")],
        "word",
        "ἦ takes the English. In ἦ μέν, μέν is its own unit with no English and a note (μέν here = μήν 'surely'), and the two are one phrase. "
        "With an infinitive after a verb of swearing (ἦ μέν + infinitive), \"that\" and the finite English verb go to the infinitive (inf-indirect); ἦ takes \"verily\" or \"surely\" if the English has it, else a note. "
        "ἦ before ῥα or καί at the end of a speech is the verb 'he spoke' (Cunliffe ἠμί), not the particle. ἦ is never \"or\" (that is ἤ) and never a question mark unless the clause is a question.",
        [2864, 2895], [338, 345], conflict="inf-indirect"),
    row("hom-te-chain", "τε … τε, τε … καί, τε … δέ chains of two or more members; τε after a relative inside a chain; English order or \"both\" that differs from the Greek",
        "μάχεσθαί τε φρονέειν τε \"both in war and in counsel\" (Il. 6.79); "
        "ὦ φίλοι Ἀργείων ὅς τ' ἔξοχος ὅς τε μεσήεις ὅς τε χερειότερος \"Friends, whoso is pre-eminent among the Danaans, whoso holds a middle place, or whoso is lesser\" (Il. 12.269-70); "
        "ὅς θ' ἅμα κάρτιστός τε καὶ ὤκιστος πετεηνῶν \"that is alike the strongest and swiftest of winged things\" (Il. 21.253)",
        [(L, "and (on the τε or καί of the member whose English follows the \"and\")"), (L, "both (on the τε of the member the English puts first; wherever \"both\" stands)"),
         (L, "no English on a τε the English leaves out: the phrase note"), (Lo, "or (the translator's own word at the join)"),
         (FREE, "both, with καί alone and no τε (free, with a note)")],
        "phrase",
        "Each τε belongs to the member it follows, standing after the member's first word (Monro 331); καί stands before its member. "
        "An English \"and\" goes to the τε or καί of the member whose English comes right after that \"and\", wherever the member stands in the Greek: "
        "for ἀνδρῶν τε θεῶν τε \"gods and men\", \"and\" goes to ἀνδρῶν's τε. "
        "\"both\" goes to the τε of the member the English puts first; if that member has none, to the chain's first τε. It does so wherever the English puts \"both\", before the members or after them. "
        "With καί alone and no τε, \"both\" has no Greek behind it and goes in \"free\" (hom-no-greek). "
        "In a chain of three or more, each \"and\" goes to the connective of its own member; a τε the English gives only a comma has no English. "
        "A τε right after a relative is a link in the chain when it pairs with a later τε or καί in its clause and no nearer τε stands between them; "
        "then it takes \"both\" if the English has it. Otherwise it is epic τε (hom-te-epic): in Il. 21.253 θ' is epic, and κάρτιστός τε … καί is the chain. "
        "\"both\" or \"alike\" for a Greek word of its own (ἅμα, ἀμφότερον) goes to that word. ἠμὲν … ἠδέ is a chain of the same kind: \"both\" on ἠμέν, \"and\" on ἠδέ. All the members' connectives are one phrase.",
        [2973, 2974, 2981], [331]),
    row("hom-epei-de", "ἐπεὶ δή, ὅτε δή, ἐπὴν δή 'when once', 'as soon as'",
        "αὐτὰρ ἐπεὶ δὴ κυκλοτερὲς μέγα τόξον ἔτεινε \"But when he had drawn the great bow into a round\" (Il. 4.124)",
        [(L, "when, after, as soon as, when once, now that (on ἐπεί, ὅτε, ἐπήν)"), (L, "no English on δή: a note"), (L, "now, once (on δή, when the English gives it a word)")],
        "phrase",
        "The conjunction and δή are two units, one phrase. \"when\" or \"as soon as\" goes to ἐπεί, ὅτε or ἐπήν. δή has no English unless the English gives it a word (\"now\", \"once\"); "
        "its note says it sharpens the conjunction, marking the point of time reached (Cunliffe δή 1.c). In ἐπήν a modal goes to the verb (hom-en).",
        [2843], []),
    row("hom-began-to", "\"began to\", \"kept on\", \"went on\", \"continued to\", \"used to\" for an imperfect (or \"began to\" for an aorist of a verb of state)",
        "ὑπὸ δ' ᾕρεον ἕρματα νηῶν \"they began to take the props from beneath the ships\" (Il. 2.154)",
        [(L, "began to, set to, fell to (an imperfect)"), (L, "kept on, kept …ing, went on, continued to, still (an imperfect)"),
         (L, "used to, would (an imperfect or an iterative -σκ- form of repeated action)"),
         (L, "began to, came to (an aorist of a verb of state or continued action)"), (Lo, "began to, kept on, for any other aorist")],
        "word",
        "All of it goes to the verb. For an imperfect it is Literal: \"began to\" renders its inceptive use, \"kept on\" or \"went on\" its continuance (Smyth 1890, 1900), \"used to\" its customary use (Smyth 1893). "
        "For an aorist \"began to\" is Literal only when the verb's present denotes a state or continued action (ingressive aorist, Smyth 1924); otherwise these are Loose.",
        [1890, 1893, 1900, 1924], []),
    row("hom-as-for", "\"as for me\", \"for my part\", \"as for him\" for an expressed or fronted pronoun or noun: ἐγώ, σύ, αὐτός; ὁ, τόν in first place; αὐτὰρ ὁ; a fronted name",
        "ἀλλ' ἐγὼ οὐδέν σε ῥέξω κακά \"But as for me, I will nowise harm thee\" (Il. 24.370)",
        [(L, "the pronoun, each time the English gives it (\"me\", \"I\"; \"him\", \"him\")"),
         (Lo, "as for, for my part, for his part (on the pronoun, or on the fronted noun when there is no pronoun)"),
         (L, "for my part, I at least (on γε, when ἐγώ γε or ἔγωγε)")],
        "word",
        "All of it goes to the unit of the word the English fronts: the pronoun (ἐγώ, σύ, αὐτός, ὁ) when the Greek has one, otherwise the fronted noun. "
        "The pronoun's English is Literal, each time the English gives it; \"as for\" or \"for my part\" is Loose. "
        "If γε follows the pronoun, \"for my part\" goes to γε, Literal. In αὐτὰρ ὁ, αὐτάρ keeps its \"but\" or, with none, has a note; \"as for him\" goes to ὁ. "
        "\"As for him, Odysseus\" with a Greek name and no pronoun: \"as for him\" goes to the name's unit, the \"him\" Literal as a pronoun put before its noun (hom-one-word-twice), \"as for\" Loose. "
        "When the English names the person for a Greek pronoun (\"as for Odysseus\" for ὁ), the name is Loose on the pronoun (hom-art-pron).",
        [1190, 1191, 2821], [256]),
    row("hom-one-word-twice", "One Greek word the English renders twice: a noun, pronoun, adverb or particle given twice; an English pronoun put before the noun it stands for; an antecedent repeated before \"who\"",
        "none chosen outside the test passages; the cases are a pronoun given as \"my\" and again as \"to me\", "
        "\"she\" put before the name the Greek gives after the verb, a relative given as \"that … that\", and \"you, you who\"",
        [(L, "both renderings, when each renders the word's own sense or case, or the second is a pronoun the English needs"),
         (L, "a pronoun the English puts before the noun it stands for (on the noun's unit)"),
         (Lo, "a second rendering that adds sense")],
        "word",
        "Both English words go to the one unit; the note says the English names it twice. This holds for any word, a relative or an adverb as much as a noun. "
        "An English pronoun put before its noun goes to the noun's unit, when the Greek names that noun in the clause; this comes before the rule that a participle takes the pronoun subject of its clause, "
        "which applies only when the Greek names no subject. An antecedent the English repeats before \"who\" goes to the antecedent's unit; "
        "when the Greek has no antecedent, the relative takes it (hom-rel-pronoun). This is the converse of unit-one-word.",
        [], [], conflict="ptc-inf-subject"),
    row("hom-en", "ἤν (= εἰ ἄν) and ἐπήν (= ἐπεὶ ἄν) with the subjunctive",
        "ἤν πού τι φόως Δαναοῖσι γένωμαι \"if so be I may prove a light of deliverance to the Danaans\" (Il. 16.39)",
        [(L, "if, if so be, if haply, in the hope that, whether (Cunliffe ἤν 1-4)"), (L, "even if, though (Cunliffe ἤν 1)"),
         (L, "when, whenever, after (ἐπήν)")],
        "word",
        "ἤν or ἐπήν is one unit and takes \"if\" or \"when\" or the like. A modal in the English (\"may\") goes to the verb: the ἄν is inside the conjunction. "
        "Do not confuse ἤν with ἦν 'was' (circumflex).",
        [2283], [362]),
    row("hom-neg-adverb", "Negative with an indefinite adverb: οὐ … ποτε, οὔ πω, οὔτε ποτέ, οὔ τι, οὔ πως; μή … οὐ; οὐ μά in oaths",
        "καλὸν δ' οὕτω ἐγὼν οὔ πω ἴδον ὀφθαλμοῖσιν \"but so comely a man have mine eyes never yet beheld\" (Il. 3.169); οὐ μὰ Ζῆν' \"Nay, verily by Zeus\" (Il. 23.43)",
        [(L, "never, in no wise, nowise, not at all (on the negative)"), (L, "yet, ever, more (on πω, ποτε, when the English has them: \"never more\")"),
         (L, "no English on ποτε or πω when \"never\" covers it: a note on the phrase"),
         (L, "lest … not, that … not (μή … οὐ)"), (L, "Nay, no (οὐ); by (μά)")],
        "phrase",
        "The negative takes \"not\", \"never\", \"nowise\" or \"in no wise\". The adverb takes \"ever\", \"yet\" or \"more\" if the English has it; else it has no English and the phrase note explains it. "
        "The two are one phrase. In an oath, οὐ takes \"Nay\" or \"No\" and μά takes \"by\"; for ναὶ μά see hom-nai-ma. When the negative is also part of οὔτε … οὔτε, follow unit-phrase-word on overlapping phrases.",
        [2688, 2761, 2894, 1596, 2221], [355, 356, 358]),
    row("pron-subject", "Subject pronoun: from the verb ending, or written out (ἐγώ, σύ, ἡμεῖς, ὑμεῖς)",
        "οὐκ οἶδα \"I do not know\" (Apology 17a2); ἐγὼ … ἐπελαθόμην \"I … forgot\" (Apology 17a2–3)",
        [(L, "I, we, you, he, it, they (finite verb, no pronoun written)"), (Lo, "a named subject for the ending (\"the Good is\")"),
         (L, "a pronoun subject for a participle or infinitive that has no finite verb of its own subject")],
        "word",
        "With no Greek pronoun, the English pronoun goes to the finite verb whose ending gives it. With ἐγώ/σύ/ἡμεῖς/ὑμεῖς (or αὐτός) written, it goes to that word, and the verb takes only its own English. "
        "The emphasis of a written pronoun has no English and needs no note. One English subject for two finite verbs goes to the first of them (change 12). "
        "When the English puts a participle first and makes it finite (\"he rose and spoke\" for ἀνστὰς ἔειπε), the subject still goes to the finite verb: a participle has no person. "
        "A participle or infinitive takes the pronoun only when no finite verb in the Greek has that subject.",
        [1190, 1191], [],
        check="A subject pronoun in a participle's or infinitive's Literal list goes to the judge; a pronoun on a verb whose clause has ἐγώ/σύ/ἡμεῖς/ὑμεῖς is flagged."),
    row("unit-phrase-word", "Two levels: phrase and word; one unit in two phrases",
        "ὑπὸ τῶν ἐμῶν κατηγόρων \"by my accusers\": ὑπό \"by\", ἐμῶν \"my\", κατηγόρων \"accusers\" (17a1–2); ὡς ἔπος εἰπεῖν οὐδέν \"there is hardly a word\": ἔπος \"word\", the phrase \"there is hardly a\" (17a4)",
        [(Lo, "English that renders only the phrase as a whole (\"there is hardly a\")")],
        "phrase",
        "A phrase (correlative pair, particle combination, idiom, preposition + object, vocative, genitive absolute, τυγχάνω + participle, answer formula, resumptive pair) groups its words. "
        "Each word keeps the English that renders it alone; English that renders only the phrase as a whole is the phrase's own, with its own call. "
        "A word with no English of its own needs no note when the phrase's note covers it. "
        "A unit may be in two phrases only when one phrase lies wholly inside the other (a prep-phrase inside a longer idiom). "
        "When two phrases would share a unit and neither holds the other (οὔτε ποτε and οὔτε … οὔτε), make one phrase of all their units, of the kind of the longer construction, and let its note name both. "
        "check_align.py does not flag a unit in two phrases; this rule is for the reader.",
        [], [], check="No English word is both phrase-level and word-level; two phrases sharing a unit are nested, never partly overlapping."),
]

# Fields of v8.1 rows changed in place.
PATCH = {
    "an-potential": {"check": "ἄν is never in one unit with its verb (Attic). In Homer follow hom-ke: κε or ἄν with no English of its own is in the verb's unit, and the modal goes to the verb."},
    "an-unreal": {"check": "No English word is linked to two ἄν units. In Homer follow hom-ke."},
}

# Sentences added to v8.1 rows.
ADD_LINKS = {
    "hom-acc-goal": " With a preposition or a compound verb, \"to\" goes to the preposition or the verb instead (prep-compound).",
    "hom-anastrophe": " εἵνεκα, ἕνεκα after its genitive: \"on account of\", \"for the sake of\" all go to εἵνεκα, \"of\" included; the genitive keeps only its own English.",
    "prep-phrase": " An English preposition of two or more words (\"out of\" for ἐκ, \"on account of\" for εἵνεκα) goes whole to the Greek preposition; the genitive takes no \"of\" of its own.",
    "case-gen-of": " When a Greek preposition or a compound verb governs the genitive, its English preposition goes to that word (prep-phrase, prep-compound). One \"of\" before two genitives in apposition goes to the one it stands beside; the other has a note only if it has no English.",
    "unit-one-word": " Two Greek words rendered by one English word: see hom-two-one.",
    "hom-men-pairs": " ἠμὲν … ἠδέ is a τε-chain (hom-te-chain).",
    "adj-subst-noart": " An English noun for an adjective used as a noun is Literal when it is generic (\"thing\", \"men\") or the lexicon gives the noun sense (ἀθάνατοι 'the immortals, the gods'); otherwise Supplied.",
}

# New Homeric rows in v8.2.
NEW = [
    row("hom-two-one", "Two or more Greek words rendered by one English word, outside epithets (πατρίδα γαῖαν \"fatherland\"; μέσῳ … πόντῳ \"mid-sea\"; καὶ οὐ \"nor\"; εἰ μή \"unless\"); ἦ τοι written as two tokens",
        "none chosen outside the test passages; the cases are a noun and its adjective given one English compound, a noun and a noun in apposition given one English noun, "
        "and a connective and a negative given \"nor\"",
        [(L, "one English word or fixed phrase for the whole, within the lexicon's sense of the pair (Cunliffe πατρίς: πατρὶς αἶα 'native land')"),
         (Lo, "one English word that recasts the pair"),
         (L, "one English word for one of two particles; the other particle has no English and a note (τοὶ γάρ \"for\")")],
        "word",
        "When one English word, or an English phrase no part of which renders one Greek word alone (ἐὺ φρονέων \"with good intent\"), renders two or more Greek words together, those Greek words are one unit, "
        "even when other words stand between them (μέσῳ … πόντῳ). The call is Literal when the English is within the lexicon's sense of the pair, else Loose. "
        "When each Greek word has an English word of its own (\"if not\" for εἰ μή), they are units of their own, in a phrase if they belong together. "
        "Two particles are the exception: when the English word renders one of them (\"for\" for τοὶ γάρ), it goes to that one, and the other is its own unit with no English and a note. "
        "ἦ τοι written as two tokens is ἤτοι, one unit (hom-etoi), as ὅς τις is ὅστις (hom-hos-tis).",
        [], [108]),
    row("hom-no-greek", "English with no Greek behind it: Supplied or free; sentence adverbs and comment words (\"as it happened\", \"you can be sure\", \"after all\", \"even\")",
        "none chosen outside the test passages; the cases are an object pronoun the Greek leaves out (\"telling him\"), an object noun (\"One thing I will say\"), "
        "a noun the Greek leaves understood (\"that of Aias\", sc. γέρας), a manner adverb (\"quickly\"), and a comment phrase (\"as it happened\")",
        [(S, "a person, thing, act, place, time or quality the Greek leaves understood: an object or subject pronoun, a noun, a verb, a manner adverb (\"deeply\", \"quickly\"); note"),
         (S, "\"that\", \"the one\" standing for a noun the Greek leaves understood (in the unit of the word it goes with, e.g. the genitive)"),
         (FREE, "a sentence adverb or comment the translator adds (\"as it happened\", \"you can be sure\", \"after all\", \"of course\", \"even\"): free, with a note"),
         (FREE, "\"and\", \"but\", \"both\" with no Greek connective; a cleft (hom-conj-no-greek, hom-cleft)"),
         (FREE, "a whole clause the translator adds with no Greek (\"Let me tell you\", \"Stop it\"): one free stretch, with a note")],
        "word",
        "The test: take the English word out. If the reader loses a person, a thing, an act, a place or time, or how an act is done, the word is Supplied, in the unit of the Greek word it fills out "
        "(an object with its verb, \"that\" for an understood noun with the word it governs, a manner adverb with its verb), and the note names what the Greek leaves understood. "
        "If nothing in the scene is lost and only the joining, the stress or the speaker's comment goes (\"and\", \"both\", \"as it happened\", \"you can be sure\", \"after all\"), it is free, with a note. "
        "A sentence adverb or comment with a Greek particle behind it (γάρ \"as you know\", τοι \"you know\", δή \"indeed\") goes to the particle: Literal within Cunliffe's sense, else Loose. "
        "Added address words go to the vocative when they spell it out (\"O\", \"thou\", \"ye\"); an added \"all\" (\"you all\") is Supplied there. "
        "A whole clause the translator adds with no Greek behind it (\"Let me tell you\", \"Stop it\") is one free stretch with a note; the nearest unit gets a note only if the clause explains a Greek word in it. "
        "Run the test only on English that has no Greek word behind it. An English word with a Greek match is linked to that word and is never Supplied on another unit: "
        "in οὔτε … οὔτε ποτ' \"never … nor ever\", \"ever\" goes to ποτε, not Supplied on οὔτε.",
        [], []),
    row("hom-english-notes", "English that renders no Greek word: a translator's note in brackets (\"(plural)\", \"(dual)\"), a stage direction, a dash, a doubled word or a typing slip",
        "the cases are in Parrish's literal English: \"(plural)\" after a \"you\", \"(sighing deeply)\", a stray dash",
        [(FREE, "a bracketed note on the Greek form (\"(plural)\", \"(dual)\", \"(sc. …)\"): free, with a note"),
         (FREE, "a stage direction with no Greek word behind it; a dash; a doubled word; a broken fragment: free, with a note"),
         (L, "a bracketed word that renders a Greek word (\"(sighing deeply)\" for a participle that means it): linked as usual"),
         (L, "a misspelt word: linked as the word it is meant to be, with a note giving the spelling")],
        "word",
        "Words that render no Greek word go in \"free\", one stretch per note: notes on the Greek form, stage directions, dashes, a word typed twice, a fragment left by a typing slip. "
        "A bracketed word that renders a Greek word is linked like any other. A misspelt word that still renders a Greek word is linked as the word meant, with a note.",
        [], []),
    row("hom-translator-error", "A translator's wrong sense or left-out word",
        "none chosen outside the test passages; the cases are a verb rendered in a sense Cunliffe does not give, and a noun the translation leaves out",
        [(Lo, "English for a sense the Greek word does not have: on the word the translator meant it for; note gives the true sense; check: true"),
         (L, "no English: a Greek word the translation leaves out; note says the translator leaves it out; check: true")],
        "word",
        "Link English the way the translator meant it: a wrong sense goes to the Greek word it was meant to render, Loose, with a note giving the sense Cunliffe gives, and \"check\": true. "
        "A Greek word the translation leaves out is its own unit with no English, a note saying the translator leaves it out, and \"check\": true "
        "(the same for a clause: unit-omitted-clause). Do not move the English to make the translation look right.",
        [], []),
    row("hom-an-apocope", "ἄν, ἂν, ἂμ = ἀνά (apocope), and κάδ, κάπ, πάρ for κατά, παρά; not the modal ἄν",
        "ὤρνυτο δ' αὐτίκ' ἔπειτα ἄναξ ἀνδρῶν Ἀγαμέμνων, ἂν δ' Ὀδυσεύς (sc. ὤρνυτο) 'and up rose Odysseus' (Il. 3.267; Monro 177)",
        [(L, "up, upon, through, over (ἀνά's senses: Cunliffe ἀνά; on ἂν)"), (L, "down (κάδ, κάπ); beside (πάρ)")],
        "word",
        "Homer cuts ἀνά to ἂν or ἂμ before a consonant (Monro 180*). Read ἂν as ἀνά when it stands first in its clause or before δ', with no optative, subjunctive or past indicative it could modify, "
        "or when it makes with a verb in its clause a compound Cunliffe lists (ἀνα-); then apply hom-tmesis's order (preposition, tmesis or adverb). "
        "The modal ἄν stands after the first word of its clause and goes with a verb of those moods (hom-ke). If lex.py gives only the particle, look up ἀνά.",
        [75], [177, 180],
        check="An ἂν linked to \"up\", \"through\" or the like is ἀνά, never the modal."),
    row("hom-nai-ma", "ναὶ μά in affirmative oaths",
        "none chosen outside the test passages; the case is ναὶ μά with the accusative of what is sworn by (a sceptre, a god)",
        [(L, "Yea, yes, aye, verily (on ναί)"), (L, "by (on μά)"), (L, "the thing or god sworn by (its own unit)")],
        "phrase",
        "ναί, μά and the accusative are units of their own, and the three are one phrase of kind hom-nai-ma; the phrase note says it is an affirmative oath (Smyth 2894). "
        "The negative oath οὐ μά is hom-neg-adverb.",
        [2894], []),
]

out = [dict(e) for e in T81]
by_id = {e["id"]: n for n, e in enumerate(out)}
for r in REPLACE:
    assert r["id"] in by_id, r["id"]
    out[by_id[r["id"]]] = r
for i, fields in PATCH.items():
    assert i in by_id, i
    out[by_id[i]] = dict(out[by_id[i]], **fields)
for i, s in ADD_LINKS.items():
    assert i in by_id, i
    out[by_id[i]] = dict(out[by_id[i]], links=out[by_id[i]]["links"] + s)
for r in NEW:
    assert r["id"] not in by_id, r["id"]
out += NEW
ids = [e["id"] for e in out]
assert len(ids) == len(set(ids)), "duplicate ids"
for e in out:
    assert e["conflict"] is None or e["conflict"] in ids, e["conflict"]
(HERE / "construction-table-v82.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
print(f"{len(T81)} v8.1 rows ({len(REPLACE)} replaced, {len(PATCH)} patched, {len(ADD_LINKS)} extended) + {len(NEW)} new = {len(out)}")
