"""Prompt v8.3 for Homer: prompt v8.2 (prompt_v82.py, unchanged) with the changes in V83-CHANGES.md.

v8.3 takes v8.2's HOMER and TOOLS text and changes it by exact replacement (each one asserted), and reads
construction-table-v83.json (written by build_table_v83.py) in place of the v8.2 table. The changes are the
rule fixes of TEST-v82.md, "Fixes for v8.3"; the numbers in the comments are that list's.
The cuts are prompt_v7.CUTS, read when this script runs, so new cuts need no edit here.
No prompt line is longer than MAXLINE characters: the Read tool cuts long lines.

    python3 -I prompt_v83.py                      # writes prompts83/<cut>.txt for every cut
    python3 -I prompt_v83.py --all                # the same
    python3 -I prompt_v83.py il1a                 # prints the prompt
    python3 -I prompt_v83.py --entry hom-copula   # one table row in full (for an aligner)
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import prompt_v7, prompt_v82  # noqa: E402
from prompt_v81 import swap, index_line  # noqa: E402
from prompt_v82 import wrap, covers, MAXLINE, MURRAY, PARRISH  # noqa: E402
from table import full  # noqa: E402

T83 = json.loads((HERE / "construction-table-v83.json").read_text())

HOMER = swap(prompt_v82.HOMER, [
    # 3, 14: Cunliffe's citation decides tmesis; a preposition from the English verb.
    ("otherwise an adverb (hom-prep-adverb).",
     "otherwise an adverb (hom-prep-adverb). When Cunliffe cites this line under the preposition, as adverb or as preposition, Cunliffe decides and the order is skipped (hom-tmesis)."),
    ("(prep-phrase, prep-compound).",
     "(prep-phrase, prep-compound). One that belongs to the English verb (\"plead with\", \"took hold of\") goes to the Greek object (prep-compound)."),
    # 15: μέν pairs; ἧος … τόφρα; τε continuing a negative; a preposition over a chain.
    ("μέν answered by ἀλλά or αὐτάρ is a pair like μέν … δέ (hom-men-pairs).",
     "μέν answered by ἀλλά, αὐτάρ, ἠδέ or οὐδέ, even lines later, is a pair like μέν … δέ; in \"first … then\", \"first\" goes to μέν (hom-men-pairs). "
     "ἧος or ὄφρα … τόφρα is a pair too (hom-heos-tophra)."),
    ("and no nearer τε stands between (hom-te-chain).",
     "and no nearer τε stands between. A τε that continues a negative takes \"nor\"; a preposition before a chain governs both members (hom-te-chain)."),
    # 7, 13: "own"; a possessive whose idiom sits on an adverb.
    ("In an English idiom with no Greek noun (\"on your way\", \"my fill\"), it goes Supplied in the unit of the verb whose English holds the idiom (hom-possessive).",
     "In an English idiom with no Greek noun, it goes Supplied in the unit of the word whose English holds the idiom: the verb (\"on your way\") "
     "or an adverb (\"his fill\" on ἅδην, \"your clever way\" on ἐπισταμένως). \"own\" (\"my own\") goes with its possessive and takes its call (hom-possessive)."),
    # 1, 2: αὐτάρ before ἄρα; the rule covers narrative too.
    ("else to ἄρα, ἄρ or ῥα when it has one (τὸν δ' ἄρ', ὣς ἄρ'), and only else to δέ (hom-speech-formula, hom-ara).",
     "else to αὐτάρ, else to ἄρα, ἄρ or ῥα (τὸν δ' ἄρ', and in narrative δ' ἄρα, ὣς ἄρα), and only else to δέ (hom-speech-formula, hom-ara)."),
    # 6: one word rendered twice a clause apart.
    ("an antecedent repeated before \"who\", any word given twice), both go to that word's unit (hom-one-word-twice).",
     "an antecedent repeated before \"who\", any word given twice, even a clause apart: \"ever … ever\" for one ποτε), both go to that word's unit (hom-one-word-twice)."),
    # 1, 11: αὐτάρ keeps its English; "for my part" with πέρ or μέν.
    ("with γε, \"for my part\" goes to γε (hom-as-for). In αὐτὰρ ὁ, αὐτάρ keeps its \"but\" or has a note.",
     "with γε, πέρ or μέν after the pronoun, \"for my part\" goes to that particle. In a clause with αὐτάρ, \"as for\" goes to αὐτάρ when the English gives αὐτάρ no other word; "
     "αὐτάρ never has a note only (hom-as-for)."),
    # 12: the subject pronoun on a participle the English makes its verb.
    ("An English subject pronoun goes to the finite verb whose ending gives it, even when the English puts a participle first and makes it finite;",
     "An English subject pronoun goes to the finite verb whose ending gives it, or to a participle the English makes its verb (\"she gripped\" for ἑλοῦσα);"),
    # 5, 4: degree words Supplied; a particle's recast English stays on it.
    ("\"quickly\" with its verb).",
     "\"quickly\" with its verb; \"very\", \"much\", \"too\" with the word they modify)."),
    ("with a particle behind it (γάρ \"as you know\"), it goes to the particle.",
     "with a particle behind it, it goes to the particle, Loose, however the English recasts it (γάρ \"as you know\", \"of course\", \"Here is what I mean\"; "
     "\"you may be sure\", \"look!\", \"for all I care\")."),
    # 9, 10: a repeated phrase; a stage direction that stands for Greek.
    ("a stage direction, a dash, a doubled word or a typing slip is free, with a note;",
     "a stage direction, a dash, a doubled word, the first copy of a phrase the translator repeats by mistake, or a typing slip is free, with a note; "
     "a stage direction that stands for Greek (\"(sighing deeply)\" for ὤ μοι) is Loose on it;"),
    # 8: a whole clause left out.
    ("and a Greek word the translation leaves out is a unit with no English; both get a note and \"check\": true (hom-translator-error).",
     "and a Greek word or a whole clause the translation leaves out is one unit with no English; both get one note and \"check\": true (hom-translator-error)."),
])

TOOLS = swap(prompt_v82.TOOLS, [
    ("python3 -I prompt_v82.py --entry", "python3 -I prompt_v83.py --entry"),
    # 3, 16: Cunliffe's citation decides; a look-up minimum.
    ("A rendering within a sense Cunliffe gives for Homer is Literal, even when LSJ lacks it.",
     "A rendering within a sense Cunliffe gives for Homer is Literal, even when LSJ lacks it. When Cunliffe cites this line under a sense, that sense decides, "
     "even when a lexicon lists the translator's sense elsewhere. Look up every content word whose Literal or Loose call is not obvious, "
     "and give the number of look-ups in your report."),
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
    attic = [index_line(e) for e in T83 if not e["id"].startswith("hom-")]
    homer = [index_line(e) for e in T83 if e["id"].startswith("hom-")]
    return "\n".join(attic) + "\nHomeric rows:\n" + "\n".join(homer)


def prompt(d, title):
    """As prompt_v82.prompt, with the v8.3 instructions and table."""
    ins = INSTRUCTIONS
    if not d.get("translator", "").startswith("A. T. Murray"):
        ins = ins.replace(MURRAY, PARRISH)  # the Parrish cuts: name the translator the English really is
    return wrap(ins + "\n\n<construction_table>\n" + index() + "\n</construction_table>" + prompt_v7.data(d, title))


def write_all():
    (HERE / "prompts83").mkdir(exist_ok=True)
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
        (HERE / "prompts83" / f"{cut}.txt").write_text(p + "\n")
        print(f"prompts83/{cut}.txt: {len(p)} characters")
    if missing:
        sys.exit(f"prompt_v83.py: no cut file for {', '.join(missing)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a in ([], ["--all"]):
        write_all()
    elif len(a) == 2 and a[0] == "--entry":
        hit = [e for e in T83 if e["id"] == a[1]]
        if not hit:
            sys.exit(f"prompt_v83.py: no table row {a[1]}")
        e = hit[0]
        print(full(e) + (f"\nMonro: {', '.join(map(str, e['monro']))}" if e.get("monro") else ""))
    elif len(a) == 1 and not a[0].startswith("-"):
        d = json.loads((HERE / f"{a[0]}.json").read_text())
        print(prompt(d, d["title"]))
    else:
        sys.exit(__doc__)
