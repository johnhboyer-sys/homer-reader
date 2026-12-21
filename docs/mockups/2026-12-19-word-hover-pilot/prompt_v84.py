"""Prompt v8.4 for Homer: prompt v8.3 (prompt_v83.py, unchanged) with the changes in V84-CHANGES.md.

v8.4 takes v8.3's HOMER and TOOLS text and changes it by exact replacement (each one asserted), and reads
construction-table-v84.json (written by build_table_v84.py) in place of the v8.3 table. The numbers in the
comments are those of V84-CHANGES.md.
The cuts are prompt_v7.CUTS, read when this script runs, so new cuts need no edit here.
No prompt line is longer than MAXLINE characters: the Read tool cuts long lines.

    python3 -I prompt_v84.py                      # writes prompts84/<cut>.txt for every cut
    python3 -I prompt_v84.py --all                # the same
    python3 -I prompt_v84.py il1a                 # prints the prompt
    python3 -I prompt_v84.py --entry hom-copula   # one table row in full (for an aligner)
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import prompt_v7, prompt_v82, prompt_v83  # noqa: E402
from prompt_v81 import swap, index_line  # noqa: E402
from prompt_v82 import wrap, covers, MAXLINE, MURRAY, PARRISH  # noqa: E402
from table import full  # noqa: E402

T84 = json.loads((HERE / "construction-table-v84.json").read_text())

HOMER = swap(prompt_v83.HOMER, [
    # 3: Cunliffe's "Adv." for a preverb.
    ("When Cunliffe cites this line under the preposition, as adverb or as preposition, Cunliffe decides and the order is skipped (hom-tmesis).",
     "When Cunliffe cites this line under the preposition, as adverb or as preposition, Cunliffe decides and the order is skipped. "
     "Under \"Adv.\", it stays in a tmesis phrase with the verb when the English renders the pair (\"explain\" for ἔκ … ἐρέω, "
     "\"embark\" for ἂν … βήσομεν); else it is a bare adverb unit (hom-tmesis)."),
    # 9: "O" or "oh" on ὦ.
    ("\"O\", \"thou\" or \"ye\" before a vocative with no ὦ goes to the vocative.",
     "\"O\", \"thou\" or \"ye\" before a vocative with no ὦ goes to the vocative; with ὦ, \"O\" or \"oh\" goes to ὦ, Literal (voc-o)."),
    # 10: "Then" to ἄρα only in the clause of the verb of speaking.
    ("else to αὐτάρ, else to ἄρα, ἄρ or ῥα (τὸν δ' ἄρ', and in narrative δ' ἄρα, ὣς ἄρα), and only else to δέ (hom-speech-formula, hom-ara).",
     "else to αὐτάρ, else to ἄρα, ἄρ or ῥα in the same clause as the verb of speaking (τὸν δ' ἄρ', and in narrative δ' ἄρα, ὣς ἄρα), "
     "and only else to δέ (hom-speech-formula, hom-ara)."),
    # 6: "or" and "either".
    ("An English \"and\", \"but\", \"so\" or \"for\" with no Greek connective behind it goes in \"free\"",
     "An English \"and\", \"but\", \"so\", \"for\", \"or\" or \"either\" with no Greek connective behind it goes in \"free\""),
    # 4: "that man", "that woman".
    ("a noun the English uses for the pronoun ὁ, a name or a common noun, is Loose on it (hom-art-pron).",
     "a noun the English uses for the pronoun ὁ, a name or a common noun, is Loose on it; a fixed \"that man\" or \"that woman\" "
     "for ὁ, τόν, τήν or ὅς is Literal, both words, like \"those men\" (hom-art-pron)."),
    # 8: τοὶ γάρ as τοιγάρ.
    ("and the other has a note (τοὶ γάρ \"for\") (hom-two-one).",
     "and the other has a note (τοὶ γάρ \"for\"). τοὶ γάρ read as τοιγάρ \"therefore\" is one unit, Literal (hom-two-one)."),
    # 7: emphatic "very".
    ("\"very\", \"much\", \"too\" with the word they modify).",
     "\"very\", \"much\", \"too\" with the word they modify; emphatic \"very\" (\"this very staff\") is not a degree word, "
     "but takes the same call, Supplied on its noun)."),
    # 2: free comment words and clauses only when no particle stands behind them.
    ("(\"and\", \"both\", \"as it happened\", \"you can be sure\", \"after all\"), it is free, with a note; with a particle behind it,",
     "(\"and\", \"both\", \"as it happened\", \"you can be sure\", \"after all\") and no particle stands behind it, it is free, with a note; "
     "with a particle behind it,"),
    ("A whole clause the translator adds (\"Let me tell you\", \"Stop it\") is one free stretch, with a note;",
     "A whole clause the translator adds (\"Let me tell you\", \"Stop it\") is one free stretch, with a note, when no particle stands behind it; "
     "when one does, it is Loose on the particle;"),
    # 5: a stage direction is Loose only when it is the Greek word's only English.
    ("a stage direction that stands for Greek (\"(sighing deeply)\" for ὤ μοι) is Loose on it;",
     "a stage direction is Loose on a Greek word only when it is that word's only English (\"(sighing deeply)\" for ὤ μοι); "
     "one that comments on a word already rendered is free;"),
])

TOOLS = swap(prompt_v83.TOOLS, [
    ("python3 -I prompt_v83.py --entry", "python3 -I prompt_v84.py --entry"),
    # 1: the cited-sense rule loosened.
    ("A rendering within a sense Cunliffe gives for Homer is Literal, even when LSJ lacks it. When Cunliffe cites this line under a sense, that sense decides, "
     "even when a lexicon lists the translator's sense elsewhere.",
     "A rendering within a sense Cunliffe lists for Homer, or one LSJ or Autenrieth cites for this line, is Literal, even when LSJ lacks it. "
     "The sense Cunliffe cites this line under decides only when the translator's sense differs in meaning from every listed sense near it; "
     "a near-synonym is Literal (\"spearmen\" for 'warrior', \"harm\" for 'ravage', \"god-like\", \"while\" for ὄφρα 'until')."),
])


def build_instructions():
    ins = prompt_v7.INSTRUCTIONS
    start = ins.index("EXAMPLE (Apology 17a1, Fowler)")
    end = ins.index("Return JSON:")
    ins = ins[:start] + HOMER + "\n\n" + TOOLS + "\n\n" + prompt_v82.EXAMPLE + "\n\n" + ins[end:]
    return swap(ins, [("THE TABLE below lists the constructions:",
                       "THE TABLE below lists the constructions (the Homeric rows, ids hom-*, come last and take precedence):")])


INSTRUCTIONS = build_instructions()
assert INSTRUCTIONS.count(MURRAY) == 1


def index():
    attic = [index_line(e) for e in T84 if not e["id"].startswith("hom-")]
    homer = [index_line(e) for e in T84 if e["id"].startswith("hom-")]
    return "\n".join(attic) + "\nHomeric rows:\n" + "\n".join(homer)


def prompt(d, title):
    """As prompt_v83.prompt, with the v8.4 instructions and table."""
    ins = INSTRUCTIONS
    if not d.get("translator", "").startswith("A. T. Murray"):
        ins = ins.replace(MURRAY, PARRISH)  # the Parrish cuts: name the translator the English really is
    return wrap(ins + "\n\n<construction_table>\n" + index() + "\n</construction_table>" + prompt_v7.data(d, title))


def write_all():
    (HERE / "prompts84").mkdir(exist_ok=True)
    missing = []
    for cut in prompt_v7.CUTS:
        f = HERE / f"{cut}.json"
        if not f.is_file():
            missing.append(cut)
            continue
        d = json.loads(f.read_text())
        p = prompt(d, d["title"])
        assert covers(p, d), f"{cut}: prompt does not name every token id and English word"
        assert max(map(len, p.split("\n"))) <= MAXLINE, f"{cut}: a line over {MAXLINE} characters"
        (HERE / "prompts84" / f"{cut}.txt").write_text(p + "\n")
        print(f"prompts84/{cut}.txt: {len(p)} characters")
    if missing:
        sys.exit(f"prompt_v84.py: no cut file for {', '.join(missing)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a in ([], ["--all"]):
        write_all()
    elif len(a) == 2 and a[0] == "--entry":
        hit = [e for e in T84 if e["id"] == a[1]]
        if not hit:
            sys.exit(f"prompt_v84.py: no table row {a[1]}")
        e = hit[0]
        print(full(e) + (f"\nMonro: {', '.join(map(str, e['monro']))}" if e.get("monro") else ""))
    elif len(a) == 1 and not a[0].startswith("-"):
        d = json.loads((HERE / f"{a[0]}.json").read_text())
        print(prompt(d, d["title"]))
    else:
        sys.exit(__doc__)
