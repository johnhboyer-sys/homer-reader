"""Cut Iliad 1.1-268 and Odyssey 1.1-50 from the live book files into the Plato pilot's cut
format (plato-reader docs/mockups/2026-12-12-word-hover-pilot/prep.py), for the word-hover test.

  curl -s https://homer-data.johnhboyer.com/iliad/book-01.json -o iliad-01.json
  curl -s https://homer-data.johnhboyer.com/odyssey/book-01.json -o odyssey-01.json
  python3 -I prep.py iliad iliad-01.json        # writes il1a.json ... il1f.json
  python3 -I prep.py odyssey odyssey-01.json    # writes od1a.json

Run once and commit. Every alignment points at the word numbers in these files, so never re-cut.

Token ids are "<book>.<line>.<token>", e.g. "1.1.0"; the token number is the token's index in the
live line, so ids match the reader's own tokens. Each part ends at a Greek full stop or question
mark at a line end, at or under about 370 tokens (il1a is the stretch nearest 370 tokens; the
Odyssey's 354 tokens are one cut). The English runs from the end of the previous part to END_EN,
a string checked by hand to close the same sentence as the Greek.

What is stripped from Murray's English: only the footnote markers "[^book.n.k]" (the book file
carries the markers, not the notes' text). Nothing else is changed.

Format, as ap17.json, plus a few fields the Plato cuts do not have:
  greek [[id, form]], lines {line id: text}, offs {id: offset in line}, english, words, title,
  translator, ticks [[line id, offset in english, true]] (the book file's every-fifth-line markers),
  bracketed [line ids the edition brackets], stripped [footnote markers removed].
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
WORD = re.compile(r"[A-Za-zÀ-ÿ’'-]+")     # Plato's word pattern, widened for Briseïs, Eëtion
NOTE = re.compile(r"\[\^[^\]]*\]")

CUTS = {
    "iliad": {"work": "Iliad", "translator": "A. T. Murray, 1924", "parts": [
        ("il1a", 1, 52, "and ever did the pyres of the dead burn thick."),
        ("il1b", 53, 100, "then haply might we appease his wrath and persuade him.”"),
        ("il1c", 101, 147, "that thou mayest offer sacrifice and appease him that worketh afar.”"),
        ("il1d", 148, 192, "or should stay his wrath and curb his spirit."),
        ("il1e", 193, 232, "wouldest thou now work insolence for the last time."),
        ("il1f", 233, 268, "and in terrible wise did they destroy them."),
    ]},
    "odyssey": {"work": "Odyssey", "translator": "A. T. Murray, 1919", "parts": [
        ("od1a", 1, 50, "in a sea-girt isle, where is the navel of the sea."),
    ]},
}


def strip_notes(raw):
    """Text without footnote markers; for each raw offset, its stripped offset (an offset inside a
    marker maps to where the marker was); and the markers with their stripped offsets."""
    out, pos, marks, at = [], [], [], 0
    for m in NOTE.finditer(raw):
        out.append(raw[at:m.start()])
        n = sum(map(len, out))
        pos += range(n - (m.start() - at), n)
        pos += [n] * (m.end() - m.start())
        marks.append((n, m.group()))
        at = m.end()
    out.append(raw[at:])
    n = sum(map(len, out))
    pos += range(n - (len(raw) - at), n + 1)
    return "".join(out), pos, marks


def cut_parts(work, book_json):
    C = CUTS[work]
    assert len(book_json["segments"]) == 1, "expected one segment per book"
    seg = book_json["segments"][0]
    book = book_json["book"]
    lines = {l["n"]: l for l in seg["greek"]}
    text, pos, marks = strip_notes(seg["english"]["text"])
    tick_at = {b["n"]: pos[b["offset"]] for b in seg["english"]["bekker"]}
    at = 0                                           # where the next part's English starts
    out = {}
    for name, first, last, end_en in C["parts"]:
        greek, glines, offs, bracketed = [], {}, {}, []
        for n in range(first, last + 1):
            l = lines[n]
            ln = f"{book}.{n}"
            glines[ln] = l["text"]
            if l.get("bracketed"):
                bracketed.append(ln)
            for k, t in enumerate(l["tokens"]):
                greek.append([f"{ln}.{k}", t["t"]])
                offs[f"{ln}.{k}"] = t["o"]
        assert glines[f"{book}.{last}"].rstrip()[-1] in ".;", (name, "Greek does not end at a stop")
        while text[at].isspace():
            at += 1
        end = text.index(end_en, at) + len(end_en)
        # sanity: the English end lies between the line markers around the last Greek line
        lo, hi = tick_at.get(first - first % 5, 0), tick_at.get((last // 5 + 2) * 5, len(text))
        assert lo <= at and end <= hi, (name, "English end is not near the Greek end", lo, at, end, hi)
        english = text[at:end]
        assert "[^" not in english and "\n" not in english, "markup left in English"
        ticks = [[f"{book}.{first}", 0, True]] + [[f"{book}.{n}", o - at, True] for n, o in sorted(tick_at.items())
                                                 if first < n <= last]
        words = WORD.findall(english)
        assert all(re.search(r"[A-Za-z]", w) for w in words), "a word with no letter"
        out[name] = {"title": f"Homer, {C['work']} {book}.{first}–{book}.{last}, Murray",
                     "translator": C["translator"], "greek": greek, "lines": glines, "offs": offs,
                     "english": english, "words": words, "ticks": ticks, "bracketed": bracketed,
                     "stripped": [m for o, m in marks if at <= o <= end]}
        at = end
    return out


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in CUTS:
        sys.exit(__doc__)
    parts = cut_parts(sys.argv[1], json.loads(Path(sys.argv[2]).read_text()))
    for name, d in parts.items():
        (HERE / f"{name}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
        print(f"{name}: {d['title']}: {len(d['greek'])} Greek tokens, {len(d['words'])} English words, "
              f"{len(d['stripped'])} footnote markers stripped {d['stripped']}, bracketed lines {d['bracketed']}")
        print(f"   {d['english'][:60]} … {d['english'][-60:]}")
