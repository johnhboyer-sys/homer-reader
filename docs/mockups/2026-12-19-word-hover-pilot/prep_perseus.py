"""Iliad 1.1-268 cut with the English Ugarit's annotators aligned: Perseus's Book 1 of Murray.

Perseus's Book 1 (tlg0012.tlg001.perseus-eng3.xml) is a light modernisation of Murray's 1924 text
("The wrath sing, goddess", "you" for "thou"); sources/INVENTORY.md says so. The site shows the 1924
text instead, but Ugarit's gold aligns this one word for word, so a test scored against Ugarit must
align this English. Greek and part bounds are as in prep.py (il1a ... il1f); these cuts are ilp1a ... ilp1f.

    python3 -I prep_perseus.py <iliad book-01.json> <repo>/sources/perseus/tlg0012.tlg001.perseus-eng3.xml

Perseus's English carries the Loeb notes as <note> elements; their text is left out.
"""
import json, re, sys
from pathlib import Path
from lxml import etree

HERE = Path(__file__).parent
WORD = re.compile(r"[A-Za-zÀ-ÿ’'-]+")
PARTS = [  # name, first line, last line, last words of the part's English
    ("ilp1a", 1, 52, "and constantly the pyres of the dead burned thick."),
    ("ilp1b", 53, 100, "Then we might appease and persuade him."),
    ("ilp1c", 101, 147, "the god who strikes from afar by offering sacrifice."),
    ("ilp1d", 148, 192, "or stay his anger and curb his spirit."),
    ("ilp1e", 193, 232, "this would be your last piece of insolence."),
    ("ilp1f", 233, 268, "and they destroyed them terribly."),
]


def book1_text(path):
    """Book 1's English without notes, whitespace collapsed; {line: offset} from the line milestones."""
    b1 = next(d for d in etree.parse(path).iter()
              if isinstance(d.tag, str) and d.tag.endswith("div") and d.get("n") == "1")
    out, ticks = [], {}

    def walk(e, top=False):
        tag = e.tag.split("}")[-1] if isinstance(e.tag, str) else ""
        if tag == "note":
            if e.tail:
                out.append(e.tail)
            return
        if tag == "milestone":
            out.append(" ")                  # a milestone between two words stands for a line break
            if e.get("unit") == "line":
                ticks[int(e.get("n"))] = len("".join(out))
        if e.text:
            out.append(e.text)
        for c in e:
            walk(c)
        if e.tail and not top:
            out.append(e.tail)
    walk(b1, top=True)
    raw, txt, m = "".join(out), [], {}
    for i, ch in enumerate(raw):
        m[i] = len(txt)
        if ch.isspace():
            if txt and txt[-1] != " ":
                txt.append(" ")
        else:
            txt.append(ch)
    m[len(raw)] = len(txt)
    s = "".join(txt)
    lead = len(s) - len(s.lstrip())
    return s.strip(), {k: max(0, m[v] - lead) for k, v in ticks.items()}


def main(book_path, eng_path):
    book = json.loads(Path(book_path).read_text())
    seg = book["segments"][0]
    lines = {l["n"]: l for l in seg["greek"]}
    text, ticks = book1_text(eng_path)
    at = 0
    for name, first, last, end_en in PARTS:
        base = json.loads((HERE / f"il{name[3:]}.json").read_text())
        greek = [[f"1.{n}.{k}", t["t"]] for n in range(first, last + 1) for k, t in enumerate(lines[n]["tokens"])]
        assert greek == base["greek"], (name, "Greek differs from prep.py's cut")
        while text[at] == " ":
            at += 1
        end = text.index(end_en, at) + len(end_en)
        lo, hi = ticks.get(first - first % 5, 0), ticks.get((last // 5 + 2) * 5, len(text))
        assert lo <= at and end <= hi, (name, "English end is not near the Greek end", lo, at, end, hi)
        english = text[at:end]
        words = WORD.findall(english)
        d = dict(base, title=f"Homer, Iliad 1.{first}–1.{last}, Murray (Perseus's Book 1)",
                 translator="A. T. Murray, 1924, as modernised in Perseus's Book 1 (tlg0012.tlg001.perseus-eng3)",
                 english=english, words=words, stripped=[],
                 ticks=[["1.%d" % first, 0, True]] + [["1.%d" % n, o - at, True] for n, o in sorted(ticks.items())
                                                       if first < n <= last])
        (HERE / f"{name}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
        print(f"{name}: {len(greek)} Greek tokens, {len(words)} English words: {english[:50]} … {english[-50:]}")
        at = end


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
