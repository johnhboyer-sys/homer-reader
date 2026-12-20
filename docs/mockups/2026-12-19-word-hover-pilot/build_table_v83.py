"""Build construction-table-v83.json: the v8.2 table (construction-table-v82.json, unchanged on disk)
with the v8.3 changes listed in V83-CHANGES.md: sentences of v8.2 rows replaced (each replacement asserted),
renderings added, and new Homeric rows. The numbers in the comments are the fixes of TEST-v82.md, "Rules".
Run: python3 -I build_table_v83.py [HERE]   (HERE defaults to this script's folder)"""
import json, sys
from pathlib import Path

HERE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
T82 = json.loads((HERE / "construction-table-v82.json").read_text())

L, Lo, S, FREE = "Literal", "Loose", "Supplied", "free"


def row(id, construction, example, renderings, level, links, smyth, monro, check=None, conflict=None, hard=False):
    """As build_table_v82.row (that script writes its table on import, so the helper is repeated here)."""
    return {"id": id, "construction": construction, "example": example,
            "renderings": [{"en": en, "call": c} for c, en in renderings],
            "level": level, "links": links, "smyth": smyth, "cgcg": [], "gmt": [], "hard": hard,
            "john": None, "conflict": conflict, "check": check, "monro": monro}


# Text of v8.2 rows replaced in place: (id, field, old, new). Each old text must occur once in that field.
SWAP = [
    # 1, 2: αὐτάρ before ἄρα; narrative δ' ἄρα and ὣς ἄρα as well as speech formulas.
    ("hom-ara", "links",
     "An English \"then\", \"so\" or \"now\" goes to ἄρα when ἄρα is in the clause and no Greek adverb of time (ἔπειτα, τότε, ἔνθα) is there;",
     "An English \"then\", \"so\" or \"now\" goes to ἄρα when ἄρα is in the clause and neither a Greek adverb of time (ἔπειτα, τότε, ἔνθα) nor αὐτάρ is there, "
     "in narrative (δ' ἄρα, ὣς ἄρα) as in speech formulas;"),
    ("hom-speech-formula", "links",
     "otherwise to ἄρα, ἄρ or ῥα when the clause has it (hom-ara); only otherwise to δέ.",
     "otherwise to αὐτάρ when the clause has it; otherwise to ἄρα, ἄρ or ῥα when the clause has it (hom-ara); only otherwise to δέ. "
     "The same order holds in narrative (δ' ἄρα, ὣς ἄρα)."),
    ("hom-speech-formula", "renderings",
     "Then, So, Now (on ἔπειτα, τότε or ἔνθα if there; else on ἄρα, ἄρ, ῥα if there; else on δέ)",
     "Then, So, Now (on ἔπειτα, τότε or ἔνθα if there; else on αὐτάρ if there; else on ἄρα, ἄρ, ῥα if there; else on δέ)"),
    ("hom-as-for", "links",
     "In αὐτὰρ ὁ, αὐτάρ keeps its \"but\" or, with none, has a note; \"as for him\" goes to ὁ.",
     "When the clause has αὐτάρ, it keeps its own English: \"but\", \"then\" or \"now\" on it, Literal (Cunliffe αὐτάρ 1, 2); "
     "if the English has only \"as for\", \"as for\" goes to αὐτάρ, Loose, and the pronoun or fronted noun keeps its own English. "
     "αὐτάρ is never left with a note only while the English has a connective or \"as for\" in its clause (αὐτὰρ ὁ \"As for him\": \"As for\" on αὐτάρ, \"him\" on ὁ)."),
    # 11: "for my part" with πέρ or μέν as with γε.
    ("hom-as-for", "links",
     "If γε follows the pronoun, \"for my part\" goes to γε, Literal.",
     "If γε, πέρ or μέν follows the pronoun, \"for my part\" (\"for her part\") goes to that particle, Literal; with none, it goes to the pronoun, Loose."),
    ("hom-as-for", "renderings",
     "for my part, I at least (on γε, when ἐγώ γε or ἔγωγε)",
     "for my part, for her part, I at least (on γε, πέρ or μέν after the pronoun: ἐγώ γε, ἔγωγε, ἐγώ περ, ἣ μέν)"),
    # 3: Cunliffe's citation of the line decides tmesis, adverb or preposition.
    ("hom-tmesis", "links",
     "Decide a preposition standing apart in this order, and stop at the first test that holds.",
     "When Cunliffe cites this line under the preposition, as an adverb (\"Adv.\") or as a preposition with a case, follow Cunliffe and skip the order below. "
     "Otherwise decide in this order, and stop at the first test that holds."),
    ("hom-tmesis", "links",
     "the order above is a convention, so apply it every time.",
     "the order above is a convention, so apply it every time Cunliffe does not cite the line."),
    # 4, 5: a particle's recast English stays on the particle; degree words are Supplied.
    ("hom-no-greek", "links",
     "goes to the particle: Literal within Cunliffe's sense, else Loose.",
     "goes to the particle: Literal within Cunliffe's sense, else Loose. A particle's English stays on the particle, Loose, however the English recasts it, "
     "as a phrase or a clause (γάρ \"Here is what I mean\", \"as you know\", \"of course\"; \"you may be sure\", \"look!\", \"for all I care\"); it is never free."),
    ("hom-no-greek", "links",
     "a manner adverb with its verb),",
     "a manner adverb with its verb, a degree word (\"very\", \"much\", \"too\") with the word it modifies),"),
    ("hom-no-greek", "construction",
     "English with no Greek behind it: Supplied or free;",
     "English with no Greek behind it: Supplied or free; degree words (\"very\", \"much\", \"too\");"),
    # 6: one Greek word rendered twice a clause apart.
    ("hom-one-word-twice", "links",
     "This holds for any word, a relative or an adverb as much as a noun.",
     "This holds for any word, a relative or an adverb as much as a noun, and for a word rendered twice a clause apart "
     "(\"ever … ever\" for one ποτε): both English words go to it, and neither is Supplied on the other clause."),
    # 7, 13: "own" with the possessive; a possessive whose idiom sits on an adverb.
    ("hom-possessive", "links",
     "the possessive goes Supplied in the unit of the verb whose English holds the idiom.",
     "the possessive goes Supplied in the unit of the word whose English holds the idiom: the verb (\"send you on your way\"), "
     "or an adverb (\"his fill\" for ἅδην, \"in your clever way\" for ἐπισταμένως). "
     "\"own\" in \"my own\", \"his own\" goes with its possessive, in the same unit and with the same call (Supplied with a Supplied possessive)."),
    ("hom-possessive", "renderings",
     "his, my, your in an English idiom with no Greek noun (\"on your way\", \"my fill\"): in the verb's unit; note",
     "his, my, your in an English idiom with no Greek noun (\"on your way\", \"his fill\"): in the unit of the verb or adverb whose English holds it; note"),
    # 8: a whole clause left out.
    ("hom-translator-error", "links",
     "(the same for a clause: unit-omitted-clause).",
     "A whole clause the translation leaves out is one unit with no English, one note and \"check\": true; a longer omission is one such unit per clause (unit-omitted-clause)."),
    ("hom-translator-error", "construction",
     "A translator's wrong sense or left-out word",
     "A translator's wrong sense, left-out word or left-out clause"),
    # 9, 10: a repeated phrase; a stage direction that stands for Greek.
    ("hom-english-notes", "links",
     "notes on the Greek form, stage directions, dashes, a word typed twice, a fragment left by a typing slip.",
     "notes on the Greek form, stage directions with no Greek behind them, dashes, a word typed twice, "
     "the first copy of a word or phrase the translator repeats by mistake (the second copy is linked), a fragment left by a typing slip. "
     "A stage direction that stands for a Greek word (\"(sighing deeply)\" for ὤ μοι) is Loose on that word."),
    ("hom-english-notes", "renderings",
     "a bracketed word that renders a Greek word (\"(sighing deeply)\" for a participle that means it): linked as usual",
     "a bracketed word that renders a Greek word (\"(weeping)\" for a participle that means it): linked as usual"),
    # 12: a subject pronoun on the participle the English makes its verb (reverses v8.2's clash ruling).
    ("pron-subject", "links",
     "When the English puts a participle first and makes it finite (\"he rose and spoke\" for ἀνστὰς ἔειπε), the subject still goes to the finite verb: a participle has no person.",
     "When the English makes a participle its verb and gives it the subject pronoun (\"she gripped\" for ἑλοῦσα, \"he rose and spoke\" for ἀνστὰς ἔειπε), "
     "the pronoun goes to the participle; a later finite verb takes only its own English."),
    ("pron-subject", "check",
     "A subject pronoun in a participle's or infinitive's Literal list goes to the judge;",
     "A subject pronoun in a participle's or infinitive's Literal list goes to the judge unless the English makes the participle its verb;"),
    # 15: μέν answered by ἠδέ or οὐδέ; μέν … δέ "first … then".
    ("hom-men-pairs", "construction",
     "μέν answered by ἀλλά, αὐτάρ, ἀτάρ, δ' αὖ, αὖτε",
     "μέν answered by ἀλλά, αὐτάρ, ἀτάρ, δ' αὖ, αὖτε, ἠδέ, οὐδέ; μέν … δέ \"first … then\""),
    ("hom-men-pairs", "links",
     "A μέν with no answer is hom-men-emphatic.",
     "μέν answered by ἠδέ or οὐδέ is the same pair: \"and\" or \"nor\" goes to ἠδέ or οὐδέ. "
     "μέν … δέ rendered \"first … then\": \"first\" goes to μέν and \"then\" to δέ, Loose unless Cunliffe gives the sense. "
     "The answer may stand lines after μέν; the phrase still holds both. A μέν with no answer is hom-men-emphatic."),
    # 15: τε continuing a negative; a preposition governing both members of a chain.
    ("hom-te-chain", "links",
     "All the members' connectives are one phrase.",
     "All the members' connectives are one phrase. A τε that continues a negative clause, rendered \"nor\" (οὐ … τε), takes \"nor\", Literal, "
     "and the note says the negative carries over (Smyth 2944, 2982). A preposition before the first member that governs both members of a τε … καί chain "
     "is one unit with its English; the same English preposition repeated before the second member goes to it too (hom-one-word-twice); "
     "the chain's phrase lies inside the preposition's phrase (unit-phrase-word)."),
    ("hom-te-chain", "construction",
     "English order or \"both\" that differs from the Greek",
     "English order or \"both\" that differs from the Greek; τε continuing a negative (\"nor\"); one preposition governing a whole chain"),
    # 14: a preposition that comes from the English verb.
    ("prep-compound", "links",
     "A second English preposition that renders the object's case alone (\"to\" for a bare dative) goes to the object.",
     "A second English preposition that renders the object's case alone (\"to\" for a bare dative) goes to the object. "
     "An English preposition that belongs to the English verb and renders no Greek preposition or prefix (\"plead with\", \"took hold of\", \"cowered before\") "
     "goes to the Greek object, in its unit."),
]

# Renderings added to v8.2 rows: id -> [(call, English)].
ADD_RENDER = {
    "hom-ara": [(L, "Then, So (on αὐτάρ instead, when the clause has it: hom-speech-formula)")],
    "hom-as-for": [(Lo, "as for (on αὐτάρ, when the clause has it and the English gives αὐτάρ no other word)")],
    "hom-no-greek": [(S, "very, much, too, with no Greek behind it (in the unit of the word it modifies); note"),
                     (Lo, "a particle's English recast as a phrase or clause (\"Here is what I mean\", \"you may be sure\", \"look!\"): on the particle")],
    "hom-one-word-twice": [(L, "ever … ever for one ποτε, a clause apart (both on ποτε)")],
    "hom-possessive": [(S, "own, in \"my own\", \"his own\": with its possessive, the same call")],
    "hom-translator-error": [(L, "no English: a whole clause the translation leaves out, one unit with one note; check: true")],
    "hom-english-notes": [(FREE, "the first copy of a word or phrase the translator repeats by mistake: free, with a note"),
                          (Lo, "a stage direction that stands for a Greek word (\"(sighing deeply)\" for ὤ μοι): on that word")],
    "pron-subject": [(L, "he, she, they on a participle the English makes its verb (\"she gripped\" for ἑλοῦσα)")],
    "hom-men-pairs": [(L, "and, nor (on ἠδέ or οὐδέ answering μέν)"),
                      (Lo, "first … then (first on μέν, then on δέ; Literal where Cunliffe gives the sense)")],
    "hom-te-chain": [(L, "nor (on a τε that continues a negative clause; note)"),
                     (L, "one English preposition for both members (on the Greek preposition before the chain)")],
    "prep-compound": [(L, "with, of, before, belonging to the English verb (\"plead with\", \"took hold of\"): on the Greek object")],
}
ADD_REFS = {"hom-men-pairs": {"smyth": [2913]}, "hom-te-chain": {"smyth": [2944, 2982]}}

# New Homeric rows in v8.3.
NEW = [
    row("hom-heos-tophra", "ἧος … τόφρα, ὄφρα … τόφρα, τόφρα … ὄφρα: correlative clauses of time",
        "ὄφρα μὲν ἠὼς ἦν … τόφρα μάλ' ἀμφοτέρων βέλε' ἥπτετο \"Now as long as it was morn … so long the missiles of either side struck home\" (Il. 8.66-67)",
        [(L, "while, so long as, until (on ἧος or ὄφρα: Cunliffe ἧος 1, 2, 4; ὄφρα)"),
         (L, "so long, all that time, meanwhile, in the meanwhile (on τόφρα: Cunliffe τόφρα 2, 3)"),
         (L, "no English on τόφρα, when the English gives the pair one word: the phrase note")],
        "phrase",
        "ἧος or ὄφρα and τόφρα are units of their own, and the two are one phrase of kind hom-heos-tophra, whichever comes first (Cunliffe τόφρα 3). "
        "Each takes its own English. When the English gives the pair one word (\"while\"), it goes to ἧος or ὄφρα, and τόφρα has no English and the phrase note covers it. "
        "ἧος with the subjunctive or optative is 'until' or 'so that' (Monro 307); the mood's English goes to the verb.",
        [2383], [267, 287, 307]),
]

out = [dict(e) for e in T82]
by_id = {e["id"]: n for n, e in enumerate(out)}
for i, field, old, new in SWAP:
    assert i in by_id, i
    e = out[by_id[i]]
    if field == "renderings":
        hits = [r for r in e["renderings"] if r["en"] == old]
        assert len(hits) == 1, (i, old)
        e["renderings"] = [dict(r, en=new) if r["en"] == old else r for r in e["renderings"]]
    else:
        assert (e[field] or "").count(old) == 1, (i, field, old)
        e[field] = e[field].replace(old, new)
for i, rs in ADD_RENDER.items():
    assert i in by_id, i
    e = out[by_id[i]]
    e["renderings"] = e["renderings"] + [{"en": en, "call": c} for c, en in rs]
for i, refs in ADD_REFS.items():
    e = out[by_id[i]]
    for k, v in refs.items():
        e[k] = e[k] + [x for x in v if x not in e[k]]
for r in NEW:
    assert r["id"] not in by_id, r["id"]
out += NEW
ids = [e["id"] for e in out]
assert len(ids) == len(set(ids)), "duplicate ids"
for e in out:
    assert e["conflict"] is None or e["conflict"] in ids, e["conflict"]
(HERE / "construction-table-v83.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
changed = len({s[0] for s in SWAP} | set(ADD_RENDER))
print(f"{len(T82)} v8.2 rows ({changed} changed: {len(SWAP)} text swaps, {sum(map(len, ADD_RENDER.values()))} renderings added) "
      f"+ {len(NEW)} new = {len(out)}; ids unique")
