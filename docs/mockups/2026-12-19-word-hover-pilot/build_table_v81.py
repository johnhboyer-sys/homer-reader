"""Build construction-table-v81.json: the v8 table (construction-table-v8.json, unchanged on disk)
with the v8.1 changes listed in V81-CHANGES.md: rows replaced by id, and new Homeric rows added.
Run: python3 -I build_table_v81.py [HERE]   (HERE defaults to this script's folder)"""
import json, sys
from pathlib import Path

HERE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
T8 = json.loads((HERE / "construction-table-v8.json").read_text())

L, Lo, S, FREE = "Literal", "Loose", "Supplied", "free"


def row(id, construction, example, renderings, level, links, smyth, monro, check=None, conflict=None, hard=False):
    """As build_table_v8.row (that script runs on import, so the helper is repeated here)."""
    return {"id": id, "construction": construction, "example": example,
            "renderings": [{"en": en, "call": c} for c, en in renderings],
            "level": level, "links": links, "smyth": smyth, "cgcg": [], "gmt": [], "hard": hard,
            "john": None, "conflict": conflict, "check": check, "monro": monro}


# Rows of v8 replaced whole (same id).
REPLACE = [
    row("hom-te-chain", "τε … τε, τε … καί, τε … δέ chains of two or more members; τε after a relative inside a chain",
        "μάχεσθαί τε φρονέειν τε \"both in war and in counsel\" (Il. 6.79); "
        "ὦ φίλοι Ἀργείων ὅς τ' ἔξοχος ὅς τε μεσήεις ὅς τε χερειότερος \"Friends, whoso is pre-eminent among the Danaans, whoso holds a middle place, or whoso is lesser\" (Il. 12.269-70); "
        "ὅς θ' ἅμα κάρτιστός τε καὶ ὤκιστος πετεηνῶν \"that is alike the strongest and swiftest of winged things\" (Il. 21.253)",
        [(L, "and (on the τε or καί of the member it introduces)"), (L, "both (on the first member's τε)"),
         (L, "no English on a τε the English leaves out: the phrase note"),
         (Lo, "or (the translator's own word at the join)")],
        "phrase",
        "An English \"and\" goes to the τε or καί of the member it introduces, and \"both\" to the first member's τε. "
        "Each τε belongs to the member it follows, standing after the member's first word (Monro 331); καί stands before its member. "
        "In a chain of three or more, each \"and\" goes to the connective of its own member; a τε the English gives only a comma has no English. "
        "A τε right after a relative is a link in the chain when it pairs with a later τε or καί in its clause and no nearer τε stands between them; "
        "then it takes \"both\" if the English has it. Otherwise it is epic τε (hom-te-epic): in Il. 21.253 θ' is epic, and κάρτιστός τε … καί is the chain. "
        "\"both\" or \"alike\" for a Greek word of its own (ἅμα, ἀμφότερον) goes to that word. All the members' connectives are one phrase.",
        [2973, 2974, 2981], [331]),
    row("hom-te-epic", "Epic τε after relatives and conjunctions (ὅς τε, οἵ τε, ὅ τε, ἐπεί τε) and in maxims and similes",
        "ἐκ Διός, ὅς τε θεοῖσι καὶ ἀνθρώποισιν ἀνάσσει \"of Zeus that is king among gods and men\" (Il. 2.669)",
        [(L, "no English: a note"), (Lo, "ever, always, it is ever so (when the translator writes it)")],
        "word",
        "τε is its own unit. Usually it has no English: the note says it marks the clause as a standing fact or a general truth (Monro 332). "
        "It is not the τε of τε … καί, and it never takes \"and\". "
        "Exception: a τε after a relative that pairs with a later τε or καί in its clause is a link in a chain (hom-te-chain).",
        [2970, 2971, 2972], [263, 332],
        check="A τε directly after a relative or a conjunction has no \"and\", unless it is a link in a chain (hom-te-chain)."),
    row("hom-possessive", "Possessives the English adds: \"his\", \"my\", \"your\" with no Greek; possessive dative (οἱ, μοι, τοι); φίλος 'own'",
        "τὼ δέ οἱ ὤμω κυρτώ \"and his two shoulders were rounded\" (Il. 2.217); κατὰ φρένα \"in his heart\" (Il. 2.3)",
        [(L, "his, my, your, for a dative of the person (οἱ, μοι, τοι) beside a noun"),
         (L, "his, my, own, for φίλος of a part or a person close to the possessor (Cunliffe φίλος 'own')"),
         (S, "his, her, their, my, your, with no Greek word behind it, for any noun (body, mind, emotion, or other); note")],
        "word",
        "A possessive with a Greek dative or φίλος behind it goes to that word. One with no Greek behind it is always Supplied, "
        "in the unit of the noun it goes with, and the note names whose it is. This holds for parts of the body and the mind (\"in his heart\" for κατὰ φρένα) "
        "and for every other noun (\"his wrath\").",
        [1121, 1481], [143], check="A possessive with no Greek behind it is Supplied, with a note."),
    row("hom-cleft", "English cleft (\"It is … that\", \"It was … who\") with no Greek words of its own",
        "Ἀλκινόου δ' ἐκ τοῦδ' ἔχεται ἔργον τε ἔπος τε \"Yet it is on Alcinous here that deed and word depend\" (Od. 11.346)",
        [(FREE, "it is … that, it was … who (the cleft words: free, with a note)")],
        "word",
        "The cleft words go in \"free\", with one note saying what the cleft stresses. They are not linked to any Greek word. "
        "The words the cleft frames keep their own units.",
        [], []),
    row("hom-one-word-twice", "One Greek word the English renders twice: a noun or pronoun given twice; an English pronoun put before the noun it stands for; an antecedent repeated before \"who\"",
        "none chosen outside the test passages; the cases are a pronoun given as \"my\" and again as \"to me\", "
        "\"she\" put before the name the Greek gives after the verb, and \"you, you who\"",
        [(L, "both renderings, when each renders the word's own sense or case, or the second is a pronoun the English needs"),
         (L, "a pronoun the English puts before the noun it stands for (on the noun's unit)"),
         (Lo, "a second rendering that adds sense")],
        "word",
        "Both English words go to the one unit; the note says the English names it twice. "
        "An English pronoun put before its noun goes to the noun's unit. An antecedent the English repeats before \"who\" goes to the antecedent's unit; "
        "when the Greek has no antecedent, the relative takes it (hom-rel-pronoun). This is the converse of unit-one-word.",
        [], []),
    row("hom-exclam", "Exclamations: ὦ πόποι (ὢ πόποι), ὤ μοι (ὤ μοι ἐγώ), οἴμοι",
        "ὢ πόποι αἰγιόχοιο Διὸς τέκος \"Out upon it, child of Zeus that beareth the aegis\" (Il. 2.157); "
        "ὤ μοι ἐγών \"Ah, woe is me\" (Il. 16.433)",
        [(L, "alas, ah, out upon it, look you, ah well, for shame (ὦ πόποι: Cunliffe)"),
         (L, "ah me, woe is me, alas (ὤ μοι)"),
         (Lo, "another exclamation or a question in place of ὦ πόποι, giving its surprise or anger; note"),
         (S, "an address in place of ὦ πόποι (\"Comrades\", \"Friends\"); note")],
        "word",
        "ὦ πόποι is one unit (two tokens, one cry); ὤ μοι is one unit. A following ἐγώ / ἐγών is its own unit, with no English and a note, unless the English has a second \"me\" or \"I\". "
        "An English exclamation or question in place of ὦ πόποι is Loose on it, and the note gives Cunliffe's sense (surprise, grief, anger, rebuke). "
        "An address in its place (\"Comrades\") is Supplied with a note, and ὦ πόποι gets its own note giving its sense.",
        [904, 1288], [267], check="ὦ in ὦ πόποι is the cry, not the vocative particle."),
]

# New Homeric rows in v8.1.
NEW = [
    row("hom-copula", "Copula left out: ἐστί, εἰσί, ἦν understood",
        "οὐκ ἀγαθὸν πολυκοιρανίη \"No good thing is a multitude of lords\" (Il. 2.204); "
        "Ἀχαιῶν ὅς τις ἄριστος \"whoso is best of the Achaeans\" (Il. 7.50)",
        [(L, "is, are, was, were, be (on the predicate word)"), (L, "it is, there is (with an infinitive or a noun as subject)")],
        "word",
        "The English copula goes to the predicate word: the adjective, noun or adverb it joins to the subject (\"is\" on ἀγαθόν, on ἄριστος). "
        "With a preposition used as an adverb it goes to the preposition (hom-prep-adverb). A dummy \"it\" or \"there\" goes with it.",
        [944, 945], [177]),
    row("hom-as-for", "\"as for me\", \"for my part\", \"as for him\" for an expressed or fronted pronoun: ἐγώ, σύ; ὁ, τόν in first place; αὐτὰρ ὁ",
        "ἀλλ' ἐγὼ οὐδέν σε ῥέξω κακά \"But as for me, I will nowise harm thee\" (Il. 24.370)",
        [(L, "the pronoun, each time the English gives it (\"me\", \"I\"; \"him\", \"him\")"),
         (Lo, "as for, for my part, for his part (on the pronoun)"),
         (L, "for my part, I at least (on γε, when ἐγώ γε or ἔγωγε)")],
        "word",
        "All of it goes to the pronoun's unit. The pronoun's English is Literal, each time the English gives it; \"as for\" or \"for my part\" is Loose. "
        "If γε follows the pronoun, \"for my part\" goes to γε, Literal. In αὐτὰρ ὁ, αὐτάρ keeps its \"but\" or, with none, has a note; \"as for him\" goes to ὁ. "
        "When the English names the person for the pronoun (\"as for Odysseus\"), the name is Loose on the pronoun (hom-art-pron).",
        [1190, 1191, 2821], [256]),
    row("hom-began-to", "\"began to\" for an imperfect (or for an aorist of a verb of state)",
        "ὑπὸ δ' ᾕρεον ἕρματα νηῶν \"they began to take the props from beneath the ships\" (Il. 2.154)",
        [(L, "began to, set to, fell to (an imperfect)"), (L, "began to, came to (an aorist of a verb of state or continued action)"),
         (Lo, "began to, for any other aorist")],
        "word",
        "\"began to\" goes to the verb. For an imperfect it is Literal (inchoative imperfect). For an aorist it is Literal only when the verb's present denotes a state or continued action (ingressive aorist); otherwise Loose.",
        [1900, 1924], []),
    row("hom-dia-theaon", "δῖα θεάων 'bright among goddesses'",
        "πότνι' Ἀθηναίη ἐρυσίπτολι δῖα θεάων \"Lady Athene, that dost guard our city, fairest among goddesses\" (Il. 6.305); "
        "Διώνη, δῖα θεάων \"Dione, the fair goddess\" (Il. 5.381)",
        [(L, "bright, fair, divine; brightest, fairest (on δῖα: Cunliffe δῖος 2.b)"), (L, "among goddesses, of goddesses (on θεάων)"),
         (Lo, "goddess (a noun for δῖα, or for θεάων when the English drops \"among\")")],
        "phrase",
        "Two units, one phrase of kind hom-dia-theaon. δῖα takes the adjective; θεάων takes \"among goddesses\" or \"of goddesses\" (partitive genitive). "
        "A noun \"goddess\" is Loose on the word it stands for: on δῖα in \"goddess among goddesses\", on θεάων in \"the fair goddess\".",
        [1315, 1434], []),
    row("hom-hos-tis", "ὅς τις, ὅ τι, ὅν τινα written as two tokens (= ὅστις)",
        "τὸν κτάμεναι μεμαὼς ὅς τις τοῦ γ' ἀντίος ἔλθοι \"eager to slay the man whosoever should come to seize the corpse\" (Il. 5.301)",
        [(L, "whoever, whosoever, whoso, whatever (one English word: one unit)"),
         (L, "he who, any who, what (the English splits: each word its own unit)")],
        "word",
        "ὅς τις is one word written as two (Cunliffe ὅστις, Monro 108). When one English word renders it, the two tokens are one unit. "
        "When the English splits it, ὅς takes the relative and τις the \"any\" or \"he\", and the two are one phrase.",
        [339], [108]),
    row("hom-conj-no-greek", "English \"and\", \"but\", \"so\", \"for\" with no Greek connective behind it (asyndeton; the English joins what the Greek sets side by side)",
        "βάσκ' ἴθι οὖλε ὄνειρε \"Up, go, thou baneful Dream\" (Il. 2.8); the case is a translation that writes \"and\" between two such clauses",
        [(FREE, "and, but, so, for, with no Greek behind it (free, with a note)"),
         (L, "and, for a participle made a finite verb (on the participle: hom-speech-formula)"),
         (L, "and, for, but, for a relative made a new clause (on the relative: hom-rel-pronoun)")],
        "word",
        "A connective the English adds with no Greek behind it goes in \"free\", with a note saying the Greek has none. "
        "Never Supplied, and never on a neighbouring Greek word. Two exceptions: \"and\" from a participle the English makes a finite verb goes to the participle; "
        "a connective from a relative the English makes a new clause goes to the relative.",
        [2165, 2490], []),
    row("hom-rel-pronoun", "Relative rendered as a pronoun (\"he\", \"she\", \"this\") at a new English sentence; relative with no antecedent (\"he who\", \"you who\")",
        "none chosen outside the test passages; the cases are ὅς or ἥ opening a clause that the English starts as a new sentence with \"He\" or \"She\", "
        "and ὅς with a second-person verb rendered \"you who\"",
        [(L, "he, she, it, this, they (the relative opening a new English sentence)"),
         (L, "and he, for he, but she (with the connective the English adds for it)"),
         (L, "he who, you who, those who (no Greek antecedent: on the relative)")],
        "word",
        "The relative takes the pronoun, Literal: a Homeric relative often has the force of a demonstrative, and a relative clause may stand for a coordinate one. "
        "A connective the English adds for it goes to the relative too. With no Greek antecedent, the English antecedent goes to the relative (as pron-rel). "
        "An antecedent the Greek has and the English repeats before \"who\" goes to the antecedent's unit (hom-one-word-twice).",
        [2490, 2509, 1113], [262, 265]),
    row("hom-en", "ἤν (= εἰ ἄν) with the subjunctive",
        "ἤν πού τι φόως Δαναοῖσι γένωμαι \"if so be I may prove a light of deliverance to the Danaans\" (Il. 16.39)",
        [(L, "if, if so be, if haply, in the hope that, whether (Cunliffe ἤν 1-4)"), (L, "even if, though (Cunliffe ἤν 1)")],
        "word",
        "ἤν is one unit and takes \"if\" or the like. A modal in the English (\"may\") goes to the verb: the ἄν is inside ἤν. "
        "Do not confuse it with ἦν 'was' (circumflex).",
        [2283], []),
    row("hom-epei-de", "ἐπεὶ δή 'when once', 'as soon as'",
        "αὐτὰρ ἐπεὶ δὴ κυκλοτερὲς μέγα τόξον ἔτεινε \"But when he had drawn the great bow into a round\" (Il. 4.124)",
        [(L, "when, after, as soon as, when once, now that (on ἐπεί)"), (L, "no English on δή: a note")],
        "phrase",
        "ἐπεί and δή are two units, one phrase. \"when\" or \"as soon as\" goes to ἐπεί. δή has no English unless the English gives it a word (\"now\", \"once\"); "
        "its note says it sharpens ἐπεί, marking the point of time reached (Cunliffe δή 1.c).",
        [2843], []),
    row("hom-me-fear", "μή with the subjunctive voicing a fear, with no verb of fearing",
        "μή τι χολωσάμενος ῥέξῃ κακὸν υἷας Ἀχαιῶν \"Beware lest waxing wroth he work mischief to the sons of the Achaeans\" (Il. 2.195)",
        [(L, "lest, beware lest, I fear that, see that … not (on μή)"), (L, "the verb's own English")],
        "word",
        "All of \"lest\", \"beware lest\" or \"I fear that\" goes to μή, Literal: the fear is in the construction (Monro 278 b), not Supplied.",
        [1802], [278]),
]

# One sentence added to a v8 row, so the αὐτὰρ ὁ case points at its new row.
ADD_LINKS = {"hom-art-pron": " \"as for him\" for ὁ: see hom-as-for."}

out = [dict(e) for e in T8]
by_id = {e["id"]: n for n, e in enumerate(out)}
for r in REPLACE:
    assert r["id"] in by_id, r["id"]
    out[by_id[r["id"]]] = r
for i, s in ADD_LINKS.items():
    out[by_id[i]] = dict(out[by_id[i]], links=out[by_id[i]]["links"] + s)
for r in NEW:
    assert r["id"] not in by_id, r["id"]
out += NEW
ids = [e["id"] for e in out]
assert len(ids) == len(set(ids)), "duplicate ids"
for e in out:
    assert e["conflict"] is None or e["conflict"] in ids, e["conflict"]
(HERE / "construction-table-v81.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
print(f"{len(T8)} v8 rows ({len(REPLACE)} replaced, {len(ADD_LINKS)} extended) + {len(NEW)} new = {len(out)}")
