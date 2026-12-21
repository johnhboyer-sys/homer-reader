"""Build construction-table-v84.json: the v8.3 table (construction-table-v83.json, unchanged on disk)
with the v8.4 changes listed in V84-CHANGES.md: sentences of v8.3 rows replaced (each replacement asserted)
and renderings added. No new rows. The numbers in the comments are those of V84-CHANGES.md.
Run: python3 -I build_table_v84.py [HERE]   (HERE defaults to this script's folder)"""
import json, sys
from pathlib import Path

HERE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
T83 = json.loads((HERE / "construction-table-v83.json").read_text())

L, Lo, S, FREE = "Literal", "Loose", "Supplied", "free"

# Text of v8.3 rows replaced in place: (id, field, old, new). Each old text must occur once in that field.
SWAP = [
    # 2: free comment words and clauses only when no particle stands behind them.
    ("hom-no-greek", "links",
     "goes (\"and\", \"both\", \"as it happened\", \"you can be sure\", \"after all\"), it is free, with a note.",
     "goes (\"and\", \"both\", \"as it happened\", \"you can be sure\", \"after all\") and no particle stands behind it, it is free, with a note."),
    ("hom-no-greek", "links",
     "A whole clause the translator adds with no Greek behind it (\"Let me tell you\", \"Stop it\") is one free stretch with a note;",
     "A whole clause the translator adds (\"Let me tell you\", \"Stop it\") is one free stretch with a note when no particle stands behind it; "
     "when one does, the clause is Loose on the particle;"),
    ("hom-no-greek", "renderings",
     "a sentence adverb or comment the translator adds (\"as it happened\", \"you can be sure\", \"after all\", \"of course\", \"even\"): free, with a note",
     "a sentence adverb or comment the translator adds (\"as it happened\", \"you can be sure\", \"after all\", \"of course\", \"even\"), "
     "when no particle stands behind it: free, with a note"),
    ("hom-no-greek", "renderings",
     "a whole clause the translator adds with no Greek (\"Let me tell you\", \"Stop it\"): one free stretch, with a note",
     "a whole clause the translator adds (\"Let me tell you\", \"Stop it\"), when no particle stands behind it: one free stretch, with a note"),
    # 7: emphatic "very".
    ("hom-no-greek", "links",
     "a degree word (\"very\", \"much\", \"too\") with the word it modifies),",
     "a degree word (\"very\", \"much\", \"too\") with the word it modifies; emphatic \"very\" (\"this very staff\") is not a degree word, "
     "but takes the same call on its noun),"),
    # 3: Cunliffe's "Adv." for a preverb.
    ("hom-tmesis", "links",
     "follow Cunliffe and skip the order below.",
     "follow Cunliffe and skip the order below. Under \"Adv.\", the preposition stays in a tmesis phrase with the verb when the English renders "
     "the pair (\"explain\" for ἔκ … ἐρέω, \"embark\" for ἂν … βήσομεν); else it is a bare adverb unit (hom-prep-adverb)."),
    # 4: "that man", "that woman".
    ("hom-art-pron", "links",
     "A noun the English uses in place of the pronoun, a name or a common noun, is Loose on it.",
     "A noun the English uses in place of the pronoun, a name or a common noun, is Loose on it. A fixed \"that man\" or \"that woman\" "
     "for ὁ, τόν, τήν or ὅς is Literal, \"that\" and \"man\" or \"woman\" alike, as \"those men\" is."),
    ("hom-art-pron", "renderings",
     "a noun for the pronoun: the person's name (\"Zeus\") or a common noun (\"the city\")",
     "a noun for the pronoun: the person's name (\"Zeus\") or a common noun (\"the city\"); not \"that man\", \"that woman\""),
    # 5: a stage direction is Loose only when it is the Greek word's only English.
    ("hom-english-notes", "links",
     "A stage direction that stands for a Greek word (\"(sighing deeply)\" for ὤ μοι) is Loose on that word.",
     "A stage direction is Loose on a Greek word only when it is that word's only English (\"(sighing deeply)\" for ὤ μοι); "
     "one that comments on a word already rendered is free, with a note."),
    ("hom-english-notes", "renderings",
     "a stage direction that stands for a Greek word (\"(sighing deeply)\" for ὤ μοι): on that word",
     "a stage direction that is a Greek word's only English (\"(sighing deeply)\" for ὤ μοι): on that word"),
    # 6: "or" and "either".
    ("hom-conj-no-greek", "construction",
     "English \"and\", \"but\", \"so\", \"for\" with no Greek connective behind it",
     "English \"and\", \"but\", \"so\", \"for\", \"or\", \"either\" with no Greek connective behind it"),
    ("hom-conj-no-greek", "renderings",
     "and, but, so, for, with no Greek behind it (free, with a note)",
     "and, but, so, for, or, either, with no Greek behind it (free, with a note)"),
    # 8: τοὶ γάρ as τοιγάρ.
    ("hom-two-one", "links",
     "and the other is its own unit with no English and a note.",
     "and the other is its own unit with no English and a note. τοὶ γάρ read as τοιγάρ \"therefore\", \"so then\" is one unit, Literal (Cunliffe τοιγάρ, Il. 1.76)."),
    # 10: "Then" to ἄρα only in the clause of the verb of speaking.
    ("hom-speech-formula", "links",
     "otherwise to ἄρα, ἄρ or ῥα when the clause has it (hom-ara); only otherwise to δέ.",
     "otherwise to ἄρα, ἄρ or ῥα when it stands in the same clause as the verb of speaking (hom-ara); only otherwise to δέ."),
    ("hom-speech-formula", "renderings",
     "Then, So, Now (on ἔπειτα, τότε or ἔνθα if there; else on αὐτάρ if there; else on ἄρα, ἄρ, ῥα if there; else on δέ)",
     "Then, So, Now (on ἔπειτα, τότε or ἔνθα if there; else on αὐτάρ if there; else on ἄρα, ἄρ, ῥα if in the verb's clause; else on δέ)"),
    # 9: "O" or "oh" on ὦ.
    ("hom-voc-bare", "links",
     "\"O\", \"thou\" or \"ye\" goes to the vocative noun: it spells out the vocative.",
     "\"O\", \"thou\" or \"ye\" goes to the vocative noun: it spells out the vocative. With ὦ, \"O\" or \"oh\" goes to ὦ, Literal (voc-o)."),
]

# Renderings added to v8.3 rows: id -> [(call, English)].
ADD_RENDER = {
    "hom-no-greek": [(S, "very, emphatic (\"this very staff\"): not a degree word, but Supplied on its noun, the same call; note")],
    "hom-art-pron": [(L, "that man, that woman (a fixed rendering of ὁ, τόν, τήν, ὅς: both words Literal, like \"those men\")")],
    "hom-tmesis": [(L, "the compound's English (\"explain\" for ἔκ … ἐρέω), when Cunliffe reads the preposition \"Adv.\": still on the tmesis phrase")],
    "hom-english-notes": [(FREE, "a stage direction that comments on a Greek word already rendered: free, with a note")],
    "hom-two-one": [(L, "therefore, so then (τοὶ γάρ read as τοιγάρ: one unit)")],
}

out = [dict(e) for e in T83]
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
ids = [e["id"] for e in out]
assert len(ids) == len(set(ids)), "duplicate ids"
for e in out:
    assert e["conflict"] is None or e["conflict"] in ids, e["conflict"]
(HERE / "construction-table-v84.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
changed = len({s[0] for s in SWAP} | set(ADD_RENDER))
print(f"{len(T83)} v8.3 rows ({changed} changed: {len(SWAP)} text swaps, {sum(map(len, ADD_RENDER.values()))} renderings added) "
      f"= {len(out)}; ids unique")
