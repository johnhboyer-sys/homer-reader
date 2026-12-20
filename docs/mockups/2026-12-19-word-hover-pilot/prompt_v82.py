"""Prompt v8.2 for Homer: prompt v8.1 (prompt_v81.py, unchanged) with the changes in V82-CHANGES.md.

v8.2 takes v8.1's HOMER, TOOLS and EXAMPLE text and changes it by exact replacement (each one asserted),
and reads construction-table-v82.json (written by build_table_v82.py) in place of the v8.1 table.
Four v8.1 rules go back to v7's handling (prepositions, modals, "then", the copula); the rule gaps of
TEST-v81.md are settled. The cuts are prompt_v7.CUTS, read when this script runs, so new cuts need no edit here.
No prompt line is longer than MAXLINE characters: the Read tool cuts long lines.

    python3 -I prompt_v82.py                      # writes prompts82/<cut>.txt for every cut
    python3 -I prompt_v82.py --all                # the same
    python3 -I prompt_v82.py il1a                 # prints the prompt
    python3 -I prompt_v82.py --entry hom-copula   # one table row in full (for an aligner)
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import prompt_v7, prompt_v81  # noqa: E402
from prompt_v81 import swap, index_line  # noqa: E402
from table import full  # noqa: E402

T82 = json.loads((HERE / "construction-table-v82.json").read_text())
MAXLINE = 1000

HOMER = swap(prompt_v81.HOMER, [
    # Prepositions: v7's handling back, and the order for tmesis, adverb and anastrophe.
    ("A preposition with no case is an adverb (hom-prep-adverb); one after its noun is still a preposition (hom-anastrophe).",
     "To tell tmesis, adverb and anastrophe apart, take the first test that holds: after a noun in its case with the accent thrown back, anastrophe (hom-anastrophe); "
     "next to a noun in its case that the English makes its object, a preposition phrase; with a verb in its clause that makes a compound the lexicon lists, tmesis; "
     "otherwise an adverb (hom-prep-adverb). An English preposition that renders a Greek preposition goes to it whole, \"of\" included (\"out of\" on ἐκ, \"on account of\" on εἵνεκα); "
     "one that renders a compound verb's prefix goes to the verb (\"out of\" for ἐκ-, \"away from\" for ἀπο-) (prep-phrase, prep-compound). "
     "ἂν, ἂμ before a consonant may be ἀνά cut short, not the modal (hom-an-apocope)."),
    # Modals: on the verb; κε / ἄν in the verb's unit.
    ("A modal in the English (\"would\", \"may\", \"shall\") goes to κε or ἄν when the Greek has one, and to the verb when it has none. κε with no English gets a note (hom-ke).",
     "A modal in the English (\"would\", \"should\", \"may\", \"will\", \"shall\") goes to the verb, with the verb's English, in every mood and tense. "
     "κε or ἄν then goes in the verb's unit, with no English of its own; so do both when κε and ἄν stand in one clause. "
     "κε or ἄν is its own unit only when the English has a word for it besides the modal (\"then\", \"in that case\", \"haply\", \"if so be\", \"else\"), or when its verb is not written. "
     "For ὅς κε \"whoever\", \"whoever\" goes to ὅς; κε goes in the verb's unit if the verb has a modal, else in ὅς's unit (hom-ke)."),
    # τε chains: reversed order, "both" after.
    ("This holds for chains of three or more, and for a τε right after a relative when it pairs with a later τε or καί and no nearer τε stands between (hom-te-chain).",
     "When the English reverses the order, \"and\" goes to the connective of the member whose English follows it, and \"both\" to the τε of the member the English puts first, "
     "wherever \"both\" stands. \"both\" with καί alone has no Greek behind it: free. "
     "This holds for chains of three or more, and for a τε right after a relative when it pairs with a later τε or καί and no nearer τε stands between (hom-te-chain)."),
    # Possessive with no noun.
    ("\"in his heart\" for κατὰ φρένα, \"his wrath\", any noun alike.",
     "\"in his heart\" for κατὰ φρένα, \"his wrath\", any noun alike; for a noun the English makes of a participle (\"your grief\"), in the participle's unit. "
     "In an English idiom with no Greek noun (\"on your way\", \"my fill\"), it goes Supplied in the unit of the verb whose English holds the idiom (hom-possessive)."),
    # Negatives: ναὶ μά.
    ("In an oath, οὐ takes \"Nay\" and μά takes \"by\".",
     "In an oath, οὐ takes \"Nay\" and μά takes \"by\"; in ναὶ μά, ναί takes \"Yea\" or \"yes\", μά \"by\", and the three words are one phrase (hom-nai-ma)."),
    # "then" on ἄρα.
    ("τόν \"to him\", δ' \"Then\", ἀπαμειβόμενος \"in answer\", προσέφη \"spake\".",
     "τόν \"to him\", δ' \"Then\", ἀπαμειβόμενος \"in answer\", προσέφη \"spake\". "
     "\"Then\", \"So\" or \"Now\" goes to ἔπειτα, τότε or ἔνθα when the clause has one, else to ἄρα, ἄρ or ῥα when it has one (τὸν δ' ἄρ', ὣς ἄρ'), and only else to δέ (hom-speech-formula, hom-ara)."),
    ("When the English renders one Greek word twice (a pronoun given twice, a pronoun put before the noun it stands for, an antecedent repeated before \"who\"), both go to that word's unit (hom-one-word-twice).",
     "When the English renders one Greek word twice (a pronoun given twice, a pronoun put before the noun it stands for, an antecedent repeated before \"who\", any word given twice), both go to that word's unit (hom-one-word-twice)."),
    # Copula: Supplied.
    ("A copula the Greek leaves out (\"is\", \"are\", \"was\") goes to the predicate word, Literal (hom-copula); with a preposition used as an adverb, to the preposition.",
     "A copula the Greek leaves out (\"is\", \"are\", \"was\") is Supplied, in the predicate word's unit, with a note (sc. ἐστί); with no predicate word (\"there is fear\"), in the subject's unit (hom-copula). "
     "A preposition used as an adverb with no verb stands for the predicate, so \"is\" is Literal on it (hom-prep-adverb)."),
    # as for: fronted noun, αὐτός.
    ("\"as for me\", \"for my part\", \"as for him\" go to the pronoun's unit:",
     "\"as for me\", \"for my part\", \"as for him\" go to the unit of the word the English fronts, the pronoun (ἐγώ, σύ, αὐτός, ὁ) or, with none, the fronted noun:"),
    # Subject pronoun clashes.
    ("ὅς τις, ὅ τι written as two tokens are one unit when one English word renders them (\"whoever\") (hom-hos-tis).",
     "ὅς τις, ὅ τι written as two tokens are one unit when one English word renders them (\"whoever\") (hom-hos-tis). "
     "An English subject pronoun goes to the finite verb whose ending gives it, even when the English puts a participle first and makes it finite; "
     "one subject for two finite verbs goes to the first (pron-subject). A pronoun put before a noun the Greek names goes to the noun, not to a participle (hom-one-word-twice). "
     "ὃ γέρων \"the old man\" is one unit; \"he, the old man\" is two units in a phrase; a noun the English uses for the pronoun ὁ, a name or a common noun, is Loose on it (hom-art-pron)."),
    # Other words.
    ("\"began to\" for an imperfect is Literal on the verb; for an aorist, Literal only of a verb of state, else Loose (hom-began-to).",
     "\"began to\", \"kept on\", \"went on\", \"used to\" for an imperfect are Literal on the verb; \"began to\" for an aorist is Literal only of a verb of state, else Loose (hom-began-to)."),
    ("In ἐπεὶ δή, \"when\" or \"as soon as\" goes to ἐπεί and δή has a note; the two are one phrase (hom-epei-de).",
     "In ἐπεὶ δή, ὅτε δή and ἐπὴν δή, \"when\" or \"as soon as\" goes to the conjunction and δή has a note; the two are one phrase (hom-epei-de). ἐπήν holds ἄν, like ἤν (hom-en)."),
    ("(hom-me-fear).",
     "(hom-me-fear). With an infinitive after a verb of swearing, ἦ μέν takes \"verily\" or a note, and \"that\" goes to the infinitive (hom-e). "
     "ἦ before ῥα or καί after a speech is 'he spoke' (hom-e).\n"
     "- Two Greek words, one English word. When one English word, or a phrase no part of which renders one Greek word alone, renders two or more Greek words together "
     "(πατρίδα γαῖαν \"fatherland\", μέσῳ … πόντῳ \"mid-sea\", καὶ οὐ \"nor\", εἰ μή \"unless\"), they are one unit, Literal within the lexicon's sense of the pair, even with words between. "
     "Two particles rendered by one English word are the exception: it goes to the particle it renders, and the other has a note (τοὶ γάρ \"for\") (hom-two-one).\n"
     "- English with no Greek. Take the word out: if a person, thing, act, place, time or manner is lost, it is Supplied, in the unit of the Greek word it fills out, with a note "
     "(\"telling him\": \"him\" with the verb; \"that of Aias\": \"that\" with the genitive; \"quickly\" with its verb). "
     "If only joining, stress or comment is lost (\"and\", \"both\", \"as it happened\", \"you can be sure\", \"after all\"), it is free, with a note; "
     "with a particle behind it (γάρ \"as you know\"), it goes to the particle. A whole clause the translator adds (\"Let me tell you\", \"Stop it\") is one free stretch, with a note; "
     "the nearest unit gets a note only if the clause explains a Greek word there. "
     "An English word with a Greek word behind it is linked to that word and never Supplied on another: in οὔτε … οὔτε ποτ' \"never … nor ever\", \"ever\" goes to ποτε (hom-no-greek). "
     "A bracketed note on the form (\"(plural)\"), a stage direction, a dash, a doubled word or a typing slip is free, with a note; "
     "a bracketed word that renders a Greek word is linked; a misspelt word is linked as the word meant (hom-english-notes). "
     "A translator's wrong sense goes Loose to the Greek word it was meant for, and a Greek word the translation leaves out is a unit with no English; "
     "both get a note and \"check\": true (hom-translator-error).\n"
     "- Phrases. A unit may be in two phrases only when one phrase lies wholly inside the other. When two phrases would share a unit and neither holds the other "
     "(οὔτε ποτε and οὔτε … οὔτε), make one phrase of all their units, and let its note name both (unit-phrase-word). check_align.py does not flag this; the rule is for the reader."),
])

TOOLS = swap(prompt_v81.TOOLS, [
    ("python3 -I prompt_v81.py --entry", "python3 -I prompt_v82.py --entry"),
    ("- python3 -I lex.py <cut> <token id> --short gives",
     "- python3 -I lex.py <cut> <token id> --short (either order; or <headword> [Il.1.1]) gives"),
])

EXAMPLE = prompt_v81.EXAMPLE


def build_instructions():
    ins = prompt_v7.INSTRUCTIONS
    start = ins.index("EXAMPLE (Apology 17a1, Fowler)")
    end = ins.index("Return JSON:")
    ins = ins[:start] + HOMER + "\n\n" + TOOLS + "\n\n" + EXAMPLE + "\n\n" + ins[end:]
    return swap(ins, [("THE TABLE below lists the constructions:",
                       "THE TABLE below lists the constructions (the Homeric rows, ids hom-*, come last and take precedence):")])


INSTRUCTIONS = build_instructions()


def index():
    attic = [index_line(e) for e in T82 if not e["id"].startswith("hom-")]
    homer = [index_line(e) for e in T82 if e["id"].startswith("hom-")]
    return "\n".join(attic) + "\nHomeric rows:\n" + "\n".join(homer)


def wrap(text, width=MAXLINE):
    """Break every line longer than width: at the last sentence end before width, else the last space.
    Only spaces are replaced, so every "n:word" and every token line stays whole."""
    out = []
    for line in text.split("\n"):
        while len(line) > width:
            cut = line.rfind(". ", 0, width)
            cut = cut + 1 if cut > width // 2 else line.rfind(" ", 0, width)
            if cut <= 0:
                break
            out.append(line[:cut])
            line = line[cut + 1:]
        out.append(line)
    return "\n".join(out)


MURRAY = "one English translation, A. T. Murray's,"
PARRISH = "one English translation, Amelia Parrish's literal one (Perseus, Beyond Translation),"
assert INSTRUCTIONS.count(MURRAY) == 1


def prompt(d, title):
    """As prompt_v81.prompt, with the v8.2 instructions and table, and no line over MAXLINE characters."""
    ins = INSTRUCTIONS
    if not d.get("translator", "").startswith("A. T. Murray"):
        ins = ins.replace(MURRAY, PARRISH)  # the Parrish cuts: name the translator the English really is
    return wrap(ins + "\n\n<construction_table>\n" + index() + "\n</construction_table>" + prompt_v7.data(d, title))


def covers(p, d):
    """The prompt names every token id with its form, and every English word as n:word, in order."""
    if not all(f"\n{g} {f}\n" in p for g, f in d["greek"]):
        return False
    words = p[p.index("<english_words>"):].split()
    return words[1:-1] == [f"{i}:{w}" for i, w in enumerate(d["words"])]


def write_all():
    (HERE / "prompts82").mkdir(exist_ok=True)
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
        (HERE / "prompts82" / f"{cut}.txt").write_text(p + "\n")
        print(f"prompts82/{cut}.txt: {len(p)} characters")
    if missing:
        sys.exit(f"prompt_v82.py: no cut file for {', '.join(missing)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a in ([], ["--all"]):
        write_all()
    elif len(a) == 2 and a[0] == "--entry":
        hit = [e for e in T82 if e["id"] == a[1]]
        if not hit:
            sys.exit(f"prompt_v82.py: no table row {a[1]}")
        e = hit[0]
        print(full(e) + (f"\nMonro: {', '.join(map(str, e['monro']))}" if e.get("monro") else ""))
    elif len(a) == 1 and not a[0].startswith("-"):
        d = json.loads((HERE / f"{a[0]}.json").read_text())
        print(prompt(d, d["title"]))
    else:
        sys.exit(__doc__)
