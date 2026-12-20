"""Prompt v7 for Homer: the Plato pilot's v7 (plato-reader, branch claude/aligner-guide-1797349471,
docs/mockups/2026-12-12-word-hover-pilot/prompt_v7.py, 2026-12-15) with only the Plato framing changed,
so a run is a fair baseline. The Apology example and the construction table stay as they are;
Homer-specific rules come later, from results.

The text below is Plato's INSTRUCTIONS verbatim (PLATO_V7); SWAPS changes:
- "Plato's Greek" to "Homer's Greek", and names Murray as the translator;
- Stephanus ids to book.line.token ids;
- the lexicons: LSJ, Autenrieth and Cunliffe for LSJ and Ast (Ast's Lexicon Platonicum is Plato's
  only); the ὑπακοῦσαι example keeps its LSJ sense and drops "Ast I".
Batch-style only: no tool lines, because gram.py and lex.py (Smyth, Goodwin, CGCG, the lexicon
packs) are not on this machine. Plato's v7 in a session added those lines; with --batch it left
them out, which is what this prints.

The prompt is the instructions, the table's compact index (table.py, construction-table.json,
copied unchanged), then the cut's Greek lines, tokens, English and numbered words, laid out as
prompt_v2.prompt does in the Plato pilot (copied below as data()). The Plato chain (v6p, v5p,
prompt_plato, v4) only fed instructions that v7 replaces whole, so it is not copied. Homer has
no speaker labels, so v6p's TURNS block does not apply.

    python3 -I prompt_v7.py il1a                 # prints the prompt
    python3 -I prompt_v7.py --all                # writes prompts/<cut>.txt for every cut
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from table import index  # noqa: E402

CUTS = ["il1a", "il1b", "il1c", "il1d", "il1e", "il1f", "od1a",
        "ilp1a", "ilp1b", "ilp1c", "ilp1d", "ilp1e", "ilp1f",
        "od5a", "od5b", "od5c", "od5d", "od5e", "od5f", "od5g", "od5h", "od5i", "od5j",
        "ilq1a", "ilq1b", "ilq1c", "ilq1d", "ilq1e", "ilq1f", "ilq1g",
        "ilr1a", "ilr1b", "ilr1c", "ilr1d", "ilr1e", "ilr1f"]

PLATO_V7 = """You are aligning Plato's Greek with one English translation, for a bilingual reader, many of whom have no Greek. When a reader points at a Greek word, the page shows the English that renders it and the phrase it belongs to; when they point at an English word, the Greek behind it. The marks must not lead a reader without Greek to think a Greek word means more, or other, than it does.

Every Greek token has an id (Stephanus page and section, line, token number). Every English word has a number.

TWO LEVELS.
- A unit is one Greek word, with two kinds of exception. (1) An article and its word are one unit ("the watchman" for ὁ … φύλαξ); an attributive standing between them (a genitive, a prepositional phrase) is a unit of its own. But an article the translator renders as a possessive ("your", "their") stays a word of its own, in a phrase with its noun, so the reader sees where the possessive comes from. (2) Words none of which has English of its own, which the English renders together: an idiom with no word-for-word English, a clause the English leaves out (one unit, one note), two predicates one English word paraphrases. Put every Greek token in exactly one unit, including tokens with no English. Do not stop before the last token.
- A phrase groups units that belong together for the reader: a preposition with its object, a noun phrase with an attributive inside it (ὁ τοῦ δεσμωτηρίου φύλαξ: units ὁ … φύλαξ and τοῦ δεσμωτηρίου), a possessive article with its noun, ὦ with its vocative, a correlative pair (μέν … δέ, τε … καί, οὔτε … οὔτε, οὕτως … ὥσπερ, διότι … διὰ τοῦτο), a particle combination (καίτοι … γε), an idiom, a partitive genitive, τυγχάνω or λανθάνω with its participle. Inside a phrase each unit keeps its own English. Only English that renders the phrase as a whole and no single word in it belongs to the phrase (in "there is hardly a word" for ὡς ἔπος εἰπεῖν οὐδέν, ἔπος keeps "word", and "there is hardly a" belongs to the phrase).

THE THREE CALLS, for each unit's English and each phrase's own English.
- "lit" (Literal): English within the normal range of renderings a grammar lists for that Greek form or construction, and within a sense the lexicon (LSJ, Ast's Lexicon Platonicum) lists for the word, figurative, special and extended senses included (ὑπακοῦσαι "let in" of a doorkeeper: LSJ II.1, Ast I, both citing Crito 43a). That includes English that spells out the Greek form: "I" from a person ending, "will" for a future, "have been" for a perfect passive, "of" for a genitive, "to" for a dative, "would" with ἄν; "that" and its subject for an infinitive or participle of indirect statement, an articular infinitive, or an infinitive after a verb of asking; the English subject of a participle or infinitive turned into a clause; "which is", "the one who", "a thing which" for an article with an adjective or participle; a generic noun ("thing", "one", "ones") for an adjective or participle used as a noun.
- "loose" (Loose): English that conveys the sense by a rendering outside those ranges, the translator's own recasting: a paraphrase, a different construction, a passive made active (the verb itself is Loose too, and the subject and object the English adds), English that recasts an idiom with neighbouring words.
- "sup" (Supplied): English with no Greek behind it, added from context: a specific noun ("conduct", "case"), a word carried over from another clause or from the question being answered, an object pronoun the Greek leaves out ("heard me"). Always give a note.
Every English word goes in exactly one place: one list of one unit, one list of one phrase, or "free" (English that serves no Greek word, with a note). When the Greek repeats a word the English gives once, the English goes to the first Greek word and the other gets a note. A subject the English supplies for two verbs goes with the first.

THE TABLE below lists the constructions: their standard renderings, each marked L (Literal), Lo (Loose) or S (Supplied), and how the words link. Follow it. Where a construction is not in it, apply the three calls above. Set "check": true on a unit when you are unsure of its call or its links; a reviewer will look at it.

NOTES ("why"). Write one for: a unit with no English (unless it sits in a phrase whose note explains it); anything Supplied; a phrase or idiom whose English is not word for word, giving its literal sense ("ὀλίγου (sc. δεῖν) 'by a little', that is, "almost""); a Loose rendering whose reason a reader would not see. ἆρα has no English, only a note, unless the translator writes a phrase a grammar lists for it ("can it be that"). Style: Greek without quotation marks; its meaning in single quotes right after it (διὰ τοῦτο 'for this reason'); the translator's English in double quotes; sc. for a word the Greek leaves understood; Smyth as (Smyth 2650). Each note is a short plain sentence that names the English word and says what it does ("ταῦτα 'these things' has no noun; the translator adds "deeds""), never a bare tag ("noun implied", "emphasis not expressed"). A particle's note gives its sense ("γε 'at least' stresses ἀληθές"), not a label.

EXAMPLE (Apology 17a1, Fowler): Ὅτι μὲν ὑμεῖς, ὦ ἄνδρες Ἀθηναῖοι, πεπόνθατε ὑπὸ τῶν ἐμῶν κατηγόρων, οὐκ οἶδα· ἐγὼ δ' … "How you, men of Athens, have been affected by my accusers, I do not know; but I …"
units: {"g":["17a1.6"],"lit":[5,6,7]} πεπόνθατε "have been affected"; {"g":["17a1.7"],"lit":[8]} ὑπὸ "by"; {"g":["17a1.8","17a2.1"],"lit":[10]} τῶν … κατηγόρων "accusers"; {"g":["17a2.0"],"lit":[9]} ἐμῶν "my"; {"g":["17a1.3"],"lit":[]} ὦ; {"g":["17a1.4"],"lit":[2]} ἄνδρες "men"; {"g":["17a1.5"],"lit":[3,4]} Ἀθηναῖοι "of Athens"; {"g":["17a1.1"],"lit":[],"why":"μέν 'on the one hand' looks ahead to δ'; the English leaves it unsaid."}; {"g":["17a2.5"],"lit":[15]} δ' "but".
phrases: {"g":["17a1.7","17a1.8","17a2.0","17a2.1"],"kind":"prep-phrase","why":"ὑπό with the genitive of the agent (Smyth 1698); ἐμῶν stands in attributive position between τῶν and κατηγόρων."}; {"g":["17a1.3","17a1.4","17a1.5"],"kind":"voc-o","why":"ὦ marks the address; Fowler has no "O"."}; {"g":["17a1.1","17a2.5"],"kind":"prt-men-de","why":"μέν … δέ sets what he cannot know against what he does."}.

Return JSON: {"units": [{"g": ["<greek id>", ...], "lit": [<english word numbers>], "loose": [...], "sup": [...], "why": "<note or empty>", "check": false}], "phrases": [{"g": ["<greek id>", ...], "kind": "<table id or a short name>", "lit": [...], "loose": [...], "sup": [...], "why": "<note or empty>"}], "free": [{"e": [<english word numbers>], "why": "<note>"}]}. Every Greek token in exactly one unit; a phrase's tokens are all the tokens of the units it groups; every English word in exactly one place."""

SWAPS = [
    ("You are aligning Plato's Greek with one English translation,",
     "You are aligning Homer's Greek with one English translation, A. T. Murray's,"),
    ("Every Greek token has an id (Stephanus page and section, line, token number).",
     "Every Greek token has an id (book, line, token number)."),
    ("within a sense the lexicon (LSJ, Ast's Lexicon Platonicum) lists for the word",
     "within a sense the lexicon (LSJ, Autenrieth's Homeric Dictionary, Cunliffe's Lexicon of the Homeric Dialect) lists for the word"),
    ("(ὑπακοῦσαι \"let in\" of a doorkeeper: LSJ II.1, Ast I, both citing Crito 43a)",
     "(ὑπακοῦσαι \"let in\" of a doorkeeper: LSJ II.1, citing Crito 43a)"),
]
INSTRUCTIONS = PLATO_V7
for old, new in SWAPS:
    assert INSTRUCTIONS.count(old) == 1, old[:60]
    INSTRUCTIONS = INSTRUCTIONS.replace(old, new)


def data(d, title):
    """The cut, as prompt_v2.prompt lays it out after the instructions."""
    greek_text = "\n".join(f"{k}: {v}" for k, v in d["lines"].items())
    toks = "\n".join(f"{gid} {form}" for gid, form in d["greek"])
    words = " ".join(f"{i}:{w}" for i, w in enumerate(d["words"]))
    return (f"\n\n<greek_lines>\n{greek_text}\n</greek_lines>\n\n"
            f"Align these Greek tokens ({title}); there are {len(d['greek'])}, and every one must appear in a unit:\n"
            f"<greek_tokens>\n{toks}\n</greek_tokens>\n\n"
            f"<english_text>\n{d['english']}\n</english_text>\n\n"
            f"<english_words>\n{words}\n</english_words>")


def prompt(d, title):
    """As Plato's prompt_v7.prompt(d, title, tools=False) builds it."""
    ins = INSTRUCTIONS
    if not d.get("translator", "").startswith("A. T. Murray"):
        # The Parrish cuts: name the translator the English really is.
        ins = ins.replace("one English translation, A. T. Murray's,",
                          "one English translation, Amelia Parrish's literal one (Perseus, Beyond Translation),")
    return ins + "\n\n<construction_table>\n" + index() + "\n</construction_table>" + data(d, title)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--all"]:
        (HERE / "prompts").mkdir(exist_ok=True)
        for cut in CUTS:
            d = json.loads((HERE / f"{cut}.json").read_text())
            p = prompt(d, d["title"])
            (HERE / "prompts" / f"{cut}.txt").write_text(p + "\n")
            print(f"prompts/{cut}.txt: {len(p)} characters")
    elif len(a) == 1:
        d = json.loads((HERE / f"{a[0]}.json").read_text())
        print(prompt(d, d["title"]))
    else:
        sys.exit(__doc__)
