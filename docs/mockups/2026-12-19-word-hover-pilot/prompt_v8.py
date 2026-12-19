"""Prompt v8 for Homer: prompt v7 (prompt_v7.py, unchanged) with Homer's own rules.

What v8 adds to v7 (proposed rulings and their sources: V8-RULINGS.md):
- a HOMER section of short rules for the places where v7's Attic rules did not fit Homer;
- the table construction-table-v8.json: v7's rows unchanged, plus Homeric rows (ids hom-*),
  each citing Monro and Smyth; the index lists the Homeric rows apart, after the v7 rows;
- a TOOLS section: lex.py (Cunliffe, Autenrieth, LSJ) and gram.py (Monro, Smyth), run from this folder;
- a Homeric worked example (Il. 2.1-4, and a tmesis at Il. 3.325) in place of the Apology example.
The translator naming is v7's: Murray, or Parrish's literal English for the od5 cuts.
Every example comes from outside the test passages (Il. 1.1-268, Od. 1.1-50, Od. 5.1-493).

    python3 -I prompt_v8.py il1a                 # prints the prompt
    python3 -I prompt_v8.py --all                # writes prompts8/<cut>.txt for every cut
    python3 -I prompt_v8.py --entry hom-tmesis   # one table row in full (for an aligner)
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import prompt_v7  # noqa: E402
from prompt_v7 import CUTS, data  # noqa: E402
from table import AB, first_sentence, full  # noqa: E402

T8 = json.loads((HERE / "construction-table-v8.json").read_text())

HOMER = """HOMER. Homer's Greek is not Attic. Where these rules and the table's hom- rows differ from the Attic rows, follow these.
- The article. ὁ, ἡ, τό is usually a pronoun: "he", "she", "him", "this" (hom-art-pron). After a definite noun it can be a relative: "who", "which", "that" (hom-art-rel). ὅ and ὅ τε can mean 'that' or 'because' (hom-hoti). Treat it as art-the only when a noun follows in apposition and the English has "the".
- Prepositions. A preposition standing apart from its verb (tmesis) is its own unit, with its adverb sense ("forth", "down", "up"); the verb is its own unit; the two are one phrase of kind hom-tmesis. English that renders only the compound goes to the phrase. A preposition with no case is an adverb (hom-prep-adverb); one after its noun is still a preposition (hom-anastrophe).
- Particles. Each is its own unit. Epic τε after a relative or a conjunction (ὅς τε, ὅ τε) never takes "and" (hom-te-epic). ἄρα, ῥα, ἤτοι, νυ, θην, που, τοι and περ often have no English; the note then gives the sense. ἦ is "verily", "surely" (hom-e). μέν with no answering particle means 'surely' (hom-men-emphatic). μέν answered by ἀλλά or αὐτάρ is a pair like μέν … δέ (hom-men-pairs). δέ may open a main clause after an εἰ, ὅτε or relative clause (apodotic δέ), or resume an earlier δέ (hom-de). In τε … τε chains each English "and" goes to the connective at the same join.
- κε and ἄν. A modal in the English ("would", "may", "shall") goes to κε or ἄν when the Greek has one, and to the verb when it has none. κε with no English gets a note (hom-ke). A subjunctive without κε is often a plain future: "shall" or "will" goes to the verb (hom-subj-future). An optative of wish is Literal while the English keeps it a wish or a request (hom-opt-wish).
- -δε. A δέ or δ' written after an accusative of place, after a verb of motion, may be the suffix -δε 'to' and not the particle. Then it is one unit with its noun and takes "to" (hom-de-directional). An accusative of the goal with no preposition takes "to" on the noun (hom-acc-goal).
- Epithets and names. When one English word renders two Greek words (πόδας ὠκύς "swift-footed", εὐρὺ κρείων "wide-ruling"), the two are one unit. A relative clause for an epithet ("that worketh afar") goes to the epithet, Literal while it stays within Cunliffe's sense. "the god" added to an epithet standing alone is Supplied. A patronymic takes all of "son of Atreus".
- Address and cries. "O", "thou" or "ye" before a vocative with no ὦ goes to the vocative. ὦ πόποι and ὤ μοι are each one unit: a cry, not an address. An address the translator puts in place of ὦ πόποι ("Friends") is Supplied with a note, and ὦ πόποι gets its own note.
- Possessives. A possessive with a dative (οἱ, μοι, τοι) or φίλος behind it goes to that word. One with no Greek behind it goes to the noun as Literal when the noun is a part of the body or the mind of the clause's subject ("in his heart" for κατὰ φρένα); otherwise it is Supplied, with a note naming whose it is.
- Negatives. "never", "nowise", "in no wise" go to the negative. ποτε and πω take "ever" or "yet" if the English has them; otherwise they have no English and the phrase note explains them (hom-neg-adverb). In an oath, οὐ takes "Nay" and μά takes "by".
- Also: "two", "both", "twain" for a dual are Literal. An infinitive used as an imperative takes the imperative. An infinitive of respect takes "in", "to"; an English noun for it is Loose. A dative of the whole beside its part (ἑκάστῳ … καρδίῃ "in the heart of each man") keeps both words, and "of" goes to the whole. In πρὶν … πρίν, the first is "first", the second "before" or "ere". In speech formulas (τὸν δ' ἀπαμειβόμενος προσέφη) every word has its own English: τόν "to him", δ' "Then", ἀπαμειβόμενος "in answer", προσέφη "spake". An English cleft ("it is … that") goes to the Greek word that stands first for stress, as Loose, with a note. When the English renders one Greek word twice, both go to that word's unit. Align bracketed lines like any other."""

TOOLS = """TOOLS. You may run these from the folder this prompt was made in. They only print.
- python3 -I lex.py <cut> <token id> --short gives the token's word in Cunliffe, Autenrieth and the LSJ, and marks any sense that cites this line.
- python3 -I gram.py monro <section> and python3 -I gram.py smyth <section> print a section of Monro's Homeric Grammar or of Smyth. python3 -I gram.py search <words> finds sections.
- python3 -I prompt_v8.py --entry <table id> prints a table row in full.
Before you call a Homeric word's English Literal or Loose, read its Cunliffe entry. A rendering within a sense Cunliffe gives for Homer is Literal, even when LSJ lacks it."""

EXAMPLE = """EXAMPLE (Il. 2.1-4, Murray): Ἄλλοι μέν ῥα θεοί τε καὶ ἀνέρες ἱπποκορυσταὶ / εὗδον παννύχιοι, Δία δ' οὐκ ἔχε νήδυμος ὕπνος, / ἀλλ' ὅ γε μερμήριζε κατὰ φρένα ὡς Ἀχιλῆα / τιμήσῃ, ὀλέσῃ δὲ πολέας ἐπὶ νηυσὶν Ἀχαιῶν. "0:Now 1:all 2:the 3:other 4:gods 5:and 6:men, 7:lords 8:of 9:chariots, 10:slumbered 11:the 12:whole 13:night 14:through, 15:but 16:Zeus 17:was 18:not 19:holden 20:of 21:sweet 22:sleep, 23:for 24:he 25:was 26:pondering 27:in 28:his 29:heart 30:how 31:he 32:might 33:do 34:honour 35:to 36:Achilles 37:and 38:lay 39:many 40:low 41:beside 42:the 43:ships 44:of 45:the 46:Achaeans."
units: {"g":["2.1.0"],"lit":[1,2,3]} Ἄλλοι "all the other"; {"g":["2.1.1"],"lit":[]} μέν; {"g":["2.1.2"],"lit":[0]} ῥα "Now"; {"g":["2.1.3"],"lit":[4]} θεοί "gods"; {"g":["2.1.4"],"lit":[]} τε; {"g":["2.1.5"],"lit":[5]} καί "and"; {"g":["2.1.6"],"lit":[6]} ἀνέρες "men"; {"g":["2.1.7"],"lit":[8,9],"loose":[7],"why":"ἱπποκορυσταί 'marshallers of chariots' (Cunliffe); "lords" is Murray's own word."}; {"g":["2.2.0"],"lit":[10]} εὗδον "slumbered"; {"g":["2.2.1"],"lit":[11,12,13,14]} παννύχιοι "the whole night through" (Cunliffe 'all the night long'); {"g":["2.2.2"],"loose":[16],"why":"Δία is the object of ἔχε; Murray makes the sentence passive, so "Zeus" becomes its subject."}; {"g":["2.2.3"],"lit":[15]} δ' "but"; {"g":["2.2.4"],"lit":[18]} οὐκ "not"; {"g":["2.2.5"],"loose":[17,19],"why":"ἔχε 'held'; Murray turns it into the passive "was holden"."}; {"g":["2.2.6"],"lit":[21]} νήδυμος "sweet"; {"g":["2.2.7"],"lit":[22],"loose":[20],"why":"ὕπνος 'sleep' is the Greek subject; "of" makes it the agent of Murray's passive."}; {"g":["2.3.0"],"loose":[23],"why":"ἀλλ' 'but rather' sets his pondering against sleep; Murray gives it as a cause, "for"."}; {"g":["2.3.1"],"lit":[24]} ὅ "he" (hom-art-pron); {"g":["2.3.2"],"lit":[],"why":"γε 'for his part' stresses ὅ: he, unlike the others."}; {"g":["2.3.3"],"lit":[25,26]} μερμήριζε "was pondering"; {"g":["2.3.4"],"lit":[27]} κατά "in"; {"g":["2.3.5"],"lit":[28,29]} φρένα "his heart" (his own mind: Literal); {"g":["2.3.6"],"lit":[30]} ὡς "how"; {"g":["2.3.7"],"lit":[36]} Ἀχιλῆα "Achilles"; {"g":["2.4.0"],"lit":[31,32,33,34,35]} τιμήσῃ "he might do honour to"; {"g":["2.4.1"],"lit":[38,40]} ὀλέσῃ "lay … low" (Cunliffe 'slay'); {"g":["2.4.2"],"lit":[37]} δέ "and"; {"g":["2.4.3"],"lit":[39]} πολέας "many"; {"g":["2.4.4"],"lit":[41]} ἐπί "beside"; {"g":["2.4.5"],"lit":[42,43]} νηυσίν "the ships"; {"g":["2.4.6"],"lit":[44,45,46]} Ἀχαιῶν "of the Achaeans".
phrases: {"g":["2.1.1","2.2.3"],"kind":"prt-men-de","why":"μέν … δ' sets the sleeping gods against Zeus, who lies awake."}; {"g":["2.1.4","2.1.5"],"kind":"prt-correlative","why":"τε … καί 'both … and' joins gods and men; Murray has only "and"."}; {"g":["2.3.4","2.3.5"],"kind":"prep-phrase","why":""}; {"g":["2.4.4","2.4.5","2.4.6"],"kind":"prep-phrase","why":""}.
Tmesis (Il. 3.325): Πάριος δὲ θοῶς ἐκ κλῆρος ὄρουσεν "0:and 1:straightway 2:the 3:lot 4:of 5:Paris 6:leapt 7:forth". units: {"g":["3.325.3"],"lit":[0]} δέ; {"g":["3.325.4"],"lit":[1]} θοῶς; {"g":["3.325.6"],"lit":[2,3]} κλῆρος; {"g":["3.325.2"],"lit":[4,5]} Πάριος; {"g":["3.325.7"],"lit":[6]} ὄρουσεν; {"g":["3.325.5"],"lit":[7]} ἐκ "forth". phrases: {"g":["3.325.5","3.325.7"],"kind":"hom-tmesis","why":"ἐκ … ὄρουσεν is ἐξορούω 'leap out', with ἐκ standing apart from its verb (Monro 176)."}."""


def build_instructions():
    ins = prompt_v7.INSTRUCTIONS
    start = ins.index("EXAMPLE (Apology 17a1, Fowler)")
    end = ins.index("Return JSON:")
    ins = ins[:start] + HOMER + "\n\n" + TOOLS + "\n\n" + EXAMPLE + "\n\n" + ins[end:]
    old = "THE TABLE below lists the constructions:"
    assert ins.count(old) == 1
    ins = ins.replace(old, "THE TABLE below lists the constructions (the Homeric rows, ids hom-*, come last and take precedence):")
    return ins


INSTRUCTIONS = build_instructions()


def index_line(e):
    r = "; ".join(f"{AB[x['call']]} {x['en']}" for x in e["renderings"])
    s = f"[{e['id']}] {e['construction']}{' (phrase)' if e['level'] == 'phrase' else ''}: {r}. {first_sentence(e['links'])}"
    refs = [f"Monro {', '.join(map(str, e['monro'][:2]))}" if e.get("monro") else "",
            f"Smyth {', '.join(map(str, e['smyth'][:2]))}" if e["smyth"] else ""]
    refs = "; ".join(x for x in refs if x)
    return s + (f" ({refs})" if refs else "")


def index():
    attic = [index_line(e) for e in T8 if not e["id"].startswith("hom-")]
    homer = [index_line(e) for e in T8 if e["id"].startswith("hom-")]
    return "\n".join(attic) + "\nHomeric rows:\n" + "\n".join(homer)


def prompt(d, title):
    """As prompt_v7.prompt, with the v8 instructions and table."""
    ins = INSTRUCTIONS
    if not d.get("translator", "").startswith("A. T. Murray"):
        # The Parrish cuts: name the translator the English really is.
        ins = ins.replace("one English translation, A. T. Murray's,",
                          "one English translation, Amelia Parrish's literal one (Perseus, Beyond Translation),")
    return ins + "\n\n<construction_table>\n" + index() + "\n</construction_table>" + data(d, title)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--all"]:
        (HERE / "prompts8").mkdir(exist_ok=True)
        for cut in CUTS:
            d = json.loads((HERE / f"{cut}.json").read_text())
            p = prompt(d, d["title"])
            (HERE / "prompts8" / f"{cut}.txt").write_text(p + "\n")
            print(f"prompts8/{cut}.txt: {len(p)} characters")
    elif len(a) == 2 and a[0] == "--entry":
        hit = [e for e in T8 if e["id"] == a[1]]
        if not hit:
            sys.exit(f"prompt_v8.py: no table row {a[1]}")
        e = hit[0]
        print(full(e) + (f"\nMonro: {', '.join(map(str, e['monro']))}" if e.get("monro") else ""))
    elif len(a) == 1 and not a[0].startswith("-"):
        d = json.loads((HERE / f"{a[0]}.json").read_text())
        print(prompt(d, d["title"]))
    else:
        sys.exit(__doc__)
