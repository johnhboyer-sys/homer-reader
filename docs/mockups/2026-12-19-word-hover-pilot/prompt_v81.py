"""Prompt v8.1 for Homer: prompt v8 (prompt_v8.py, unchanged) with the changes in V81-CHANGES.md.

v8.1 takes v8's HOMER, TOOLS and EXAMPLE text and changes it by exact replacement (each one asserted),
and reads construction-table-v81.json (written by build_table_v81.py) in place of the v8 table.
The two flipped decisions: a possessive with no Greek behind it is always Supplied, with a note;
an English cleft with no Greek is "free", with a note. The rest is v8, with the defects of TEST-v8.md fixed.
The translator naming is v8's: Murray, or Parrish's literal English for the od5 cuts.

    python3 -I prompt_v81.py                      # writes prompts81/<cut>.txt for every cut
    python3 -I prompt_v81.py --all                # the same
    python3 -I prompt_v81.py il1a                 # prints the prompt
    python3 -I prompt_v81.py --entry hom-te-chain # one table row in full (for an aligner)
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import prompt_v7, prompt_v8  # noqa: E402
from prompt_v7 import CUTS, data  # noqa: E402
from table import AB, first_sentence, full  # noqa: E402

T81 = json.loads((HERE / "construction-table-v81.json").read_text())
AB81 = dict(AB, free="free")


def swap(text, pairs):
    for old, new in pairs:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text


HOMER = swap(prompt_v8.HOMER, [
    ("Epic τε after a relative or a conjunction (ὅς τε, ὅ τε) never takes \"and\" (hom-te-epic).",
     "Epic τε after a relative or a conjunction (ὅς τε, ὅ τε) never takes \"and\" (hom-te-epic), unless it pairs with a later τε or καί in its clause: then it is a link in a chain."),
    ("In τε … τε chains each English \"and\" goes to the connective at the same join.",
     "In τε … τε and τε … καί chains each τε belongs to the member it follows (it stands after that member's first word); καί stands before its member. "
     "An English \"and\" goes to the τε or καί of the member it introduces; \"both\" goes to the first member's τε; a τε the English leaves out, or gives only a comma, has no English and the phrase note covers it. "
     "This holds for chains of three or more, and for a τε right after a relative when it pairs with a later τε or καί and no nearer τε stands between (hom-te-chain)."),
    ("An address the translator puts in place of ὦ πόποι (\"Friends\") is Supplied with a note, and ὦ πόποι gets its own note.",
     "An address the translator puts in place of ὦ πόποι (\"Friends\") is Supplied with a note, and ὦ πόποι gets its own note. "
     "Another exclamation or a question in its place is Loose on ὦ πόποι, with a note giving its sense."),
    ("One with no Greek behind it goes to the noun as Literal when the noun is a part of the body or the mind of the clause's subject (\"in his heart\" for κατὰ φρένα); otherwise it is Supplied, with a note naming whose it is.",
     "One with no Greek behind it is always Supplied, in the noun's unit, with a note naming whose it is: \"in his heart\" for κατὰ φρένα, \"his wrath\", any noun alike."),
    ("An English cleft (\"it is … that\") goes to the Greek word that stands first for stress, as Loose, with a note. When the English renders one Greek word twice, both go to that word's unit.",
     "An English cleft (\"it is … that\") with no Greek words of its own goes in \"free\", with a note (hom-cleft). "
     "When the English renders one Greek word twice (a pronoun given twice, a pronoun put before the noun it stands for, an antecedent repeated before \"who\"), both go to that word's unit (hom-one-word-twice)."),
    (" Align bracketed lines like any other.",
     " Align bracketed lines like any other.\n"
     "- Connectives and the copula. An English \"and\", \"but\", \"so\" or \"for\" with no Greek connective behind it goes in \"free\", with a note (hom-conj-no-greek); "
     "but \"and\" from a participle made a finite verb goes to the participle, and a connective from a relative made a new clause goes to the relative. "
     "A copula the Greek leaves out (\"is\", \"are\", \"was\") goes to the predicate word, Literal (hom-copula); with a preposition used as an adverb, to the preposition.\n"
     "- Pronouns and relatives. \"as for me\", \"for my part\", \"as for him\" go to the pronoun's unit: the pronoun Literal each time the English gives it, \"as for\" or \"for my part\" Loose; with γε, \"for my part\" goes to γε (hom-as-for). "
     "In αὐτὰρ ὁ, αὐτάρ keeps its \"but\" or has a note. A relative the English starts a new sentence with takes \"he\", \"she\", \"this\", Literal, with any connective the English adds for it (hom-rel-pronoun). "
     "ὅς τις, ὅ τι written as two tokens are one unit when one English word renders them (\"whoever\") (hom-hos-tis).\n"
     "- Other words. \"began to\" for an imperfect is Literal on the verb; for an aorist, Literal only of a verb of state, else Loose (hom-began-to). "
     "δῖα θεάων is two units in a phrase: δῖα \"bright\", \"fairest\"; θεάων \"among goddesses\"; a noun \"goddess\" is Loose (hom-dia-theaon). "
     "ἤν is εἰ ἄν, \"if\" (hom-en). In ἐπεὶ δή, \"when\" or \"as soon as\" goes to ἐπεί and δή has a note; the two are one phrase (hom-epei-de). "
     "μή with a subjunctive voicing a fear takes \"lest\", \"beware lest\" or \"I fear that\", Literal, with no verb of fearing in the Greek (hom-me-fear)."),
])

TOOLS = swap(prompt_v8.TOOLS, [("python3 -I prompt_v8.py --entry", "python3 -I prompt_v81.py --entry")])

EXAMPLE = swap(prompt_v8.EXAMPLE, [
    ('{"g":["2.3.5"],"lit":[28,29]} φρένα "his heart" (his own mind: Literal);',
     '{"g":["2.3.5"],"lit":[29],"sup":[28],"why":"φρένα \'heart\' has no possessive in the Greek; Murray adds "his", meaning Zeus."} φρένα "heart", "his" Supplied;'),
])


def build_instructions():
    ins = prompt_v7.INSTRUCTIONS
    start = ins.index("EXAMPLE (Apology 17a1, Fowler)")
    end = ins.index("Return JSON:")
    ins = ins[:start] + HOMER + "\n\n" + TOOLS + "\n\n" + EXAMPLE + "\n\n" + ins[end:]
    return swap(ins, [("THE TABLE below lists the constructions:",
                       "THE TABLE below lists the constructions (the Homeric rows, ids hom-*, come last and take precedence):")])


INSTRUCTIONS = build_instructions()


def index_line(e):
    """As prompt_v8.index_line, with "free" as a call."""
    r = "; ".join(f"{AB81[x['call']]} {x['en']}" for x in e["renderings"])
    s = f"[{e['id']}] {e['construction']}{' (phrase)' if e['level'] == 'phrase' else ''}: {r}. {first_sentence(e['links'])}"
    refs = [f"Monro {', '.join(map(str, e['monro'][:2]))}" if e.get("monro") else "",
            f"Smyth {', '.join(map(str, e['smyth'][:2]))}" if e["smyth"] else ""]
    refs = "; ".join(x for x in refs if x)
    return s + (f" ({refs})" if refs else "")


def index():
    attic = [index_line(e) for e in T81 if not e["id"].startswith("hom-")]
    homer = [index_line(e) for e in T81 if e["id"].startswith("hom-")]
    return "\n".join(attic) + "\nHomeric rows:\n" + "\n".join(homer)


MURRAY = "one English translation, A. T. Murray's,"
PARRISH = "one English translation, Amelia Parrish's literal one (Perseus, Beyond Translation),"
assert INSTRUCTIONS.count(MURRAY) == 1


def prompt(d, title):
    """As prompt_v8.prompt, with the v8.1 instructions and table."""
    ins = INSTRUCTIONS
    if not d.get("translator", "").startswith("A. T. Murray"):
        ins = ins.replace(MURRAY, PARRISH)  # the Parrish cuts: name the translator the English really is
    return ins + "\n\n<construction_table>\n" + index() + "\n</construction_table>" + data(d, title)


def write_all():
    (HERE / "prompts81").mkdir(exist_ok=True)
    for cut in CUTS:
        d = json.loads((HERE / f"{cut}.json").read_text())
        p = prompt(d, d["title"])
        (HERE / "prompts81" / f"{cut}.txt").write_text(p + "\n")
        print(f"prompts81/{cut}.txt: {len(p)} characters")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a in ([], ["--all"]):
        write_all()
    elif len(a) == 2 and a[0] == "--entry":
        hit = [e for e in T81 if e["id"] == a[1]]
        if not hit:
            sys.exit(f"prompt_v81.py: no table row {a[1]}")
        e = hit[0]
        print(full(e) + (f"\nMonro: {', '.join(map(str, e['monro']))}" if e.get("monro") else ""))
    elif len(a) == 1 and not a[0].startswith("-"):
        d = json.loads((HERE / f"{a[0]}.json").read_text())
        print(prompt(d, d["title"]))
    else:
        sys.exit(__doc__)
