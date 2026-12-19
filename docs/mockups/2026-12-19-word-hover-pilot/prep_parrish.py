"""Odyssey 5 cut with Amelia Parrish's literal English and the Greek Perseus aligned it to, for a test
scored against Parrish and Crane's hand alignment (Perseus, Beyond Translation; parrish_gold.py).

The point is the aligner's skill, not our site's text: the model gets the English and Greek that
Parrish aligned, so its links can be set against hers word for word.

    python3 -I prep_parrish.py <beyond-translation-site dir> <repo>/sources/perseus/tlg0012.tlg002.perseus-grc2.xml [odyssey book-05.json]

Writes od5a.json ... od5j.json (Od. 5.1-493). Local only: the beyond-translation-site repository
states no licence, so nothing derived from Parrish is committed (.gitignore).

Greek: Perseus tlg0012.tlg002.perseus-grc2 (Murray 1919), the version the alignment's urns name.
Tokens are numbered as scaife-viewer's ATLAS numbers them (scaife_viewer.atlas.models.Token.tokenize):
the line's text split on whitespace, t1, t2 ... Our ids are "5.<line>.<k>" with k = t - 1. A token's
form is its whitespace piece without the punctuation at its ends (the elision mark ʼ is kept), as the
live book file gives its tokens. Given the live book file, the script lists where its tokens differ.

English: Parrish's tlg0012.tlg002.parrish-eng1.txt, one line of English per Greek line. A part's
English is its lines' English joined by single spaces. ATLAS numbers English tokens the same way;
every whitespace token of Parrish's English holds exactly one word of WORD (asserted), so the
English token t of a line is one word number in the cut.

Parts end at a Greek line ending in . ; or · and hold at most 370 Greek tokens (PARTS, chosen to
split the book's 3623 tokens into ten parts of near-equal size).
"""
import json, re, sys
from pathlib import Path
from lxml import etree

HERE = Path(__file__).parent
WORD = re.compile(r"[A-Za-zÀ-ÿ’'-]+")     # prep.py's word pattern
ENG = "backend/data/library/tlg0012/tlg002/tlg0012.tlg002.parrish-eng1.txt"
BOOK = 5
PARTS = [("od5a", 1, 49), ("od5b", 50, 102), ("od5c", 103, 153), ("od5d", 154, 200), ("od5e", 201, 251),
         ("od5f", 252, 299), ("od5g", 300, 350), ("od5h", 351, 399), ("od5i", 400, 449), ("od5j", 450, 493)]
MAX_TOKENS = 370


def form(piece):
    return re.sub(r"^[^\w]+|[^\wʼ]+$", "", piece)


def perseus_lines(xml):
    """{line: [whitespace pieces]} for Book 5, as ATLAS splits each <l>'s text."""
    div = next(d for d in etree.parse(xml).iter("{*}div") if d.get("subtype") == "book" and d.get("n") == str(BOOK))
    out = {}
    for l in div.iter("{*}l"):
        n = int(l.get("n"))
        assert n not in out, ("line twice", n)
        out[n] = "".join(l.itertext()).split()
    assert sorted(out) == list(range(1, len(out) + 1)), "Book 5 lines are not 1..N"
    return out


def parrish_lines(site):
    out = {}
    for line in (Path(site) / ENG).read_text().splitlines():
        ref, text = line.strip().split(maxsplit=1)       # as ATLAS's extract_urn_and_text_content
        b, n = map(int, ref.split("."))
        assert b == BOOK
        out[n] = text.split()
    return out


def cuts(site, xml):
    G, E = perseus_lines(xml), parrish_lines(site)
    assert set(G) == set(E), "Greek and English lines differ"
    assert PARTS[0][1] == 1 and PARTS[-1][2] == max(G)
    assert all(a[2] + 1 == b[1] for a, b in zip(PARTS, PARTS[1:])), "parts leave a gap"
    out = {}
    for name, first, last in PARTS:
        greek, glines, offs, words, ticks, english = [], {}, {}, [], [], ""
        for n in range(first, last + 1):
            ln = f"{BOOK}.{n}"
            text = " ".join(G[n])
            glines[ln] = text
            at = 0
            for k, p in enumerate(G[n]):
                f = form(p)
                assert f, ("a token with no letters", ln, p)
                at = text.index(p, at)
                gid = f"{ln}.{k}"
                greek.append([gid, f])
                offs[gid] = at + p.index(f)
                at += len(p)
            for p in E[n]:
                assert len(WORD.findall(p)) == 1, ("English token is not one word", ln, p)
            ticks.append([ln, len(english) + (1 if english else 0), True])
            english = (english + " " if english else "") + " ".join(E[n])
            words += [WORD.findall(p)[0] for p in E[n]]
        assert glines[f"{BOOK}.{last}"][-1] in ".;·", (name, "Greek does not end at a stop")
        assert len(greek) <= MAX_TOKENS, (name, len(greek))
        assert WORD.findall(english) == words
        out[name] = {"title": f"Homer, Odyssey {BOOK}.{first}–{BOOK}.{last}, Parrish (Beyond Translation)",
                     "translator": "Amelia Parrish and Gregory Crane (Perseus, Beyond Translation), a literal translation",
                     "greek": greek, "lines": glines, "offs": offs, "english": english, "words": words,
                     "ticks": ticks, "bracketed": [], "stripped": []}
    return out, G


def compare_live(G, live_path):
    """Lines where the live book file's tokens differ from Perseus's."""
    seg = json.loads(Path(live_path).read_text())["segments"][0]
    live = {l["n"]: [t["t"] for t in l["tokens"]] for l in seg["greek"]}
    br = [l["n"] for l in seg["greek"] if l.get("bracketed")]
    diffs = [(n, [form(p) for p in G[n]], live.get(n)) for n in sorted(set(G) | set(live))
             if [form(p) for p in G.get(n, [])] != live.get(n)]
    return diffs, br


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    parts, G = cuts(sys.argv[1], sys.argv[2])
    for name, d in parts.items():
        (HERE / f"{name}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
        print(f"{name}: {d['title']}: {len(d['greek'])} Greek tokens, {len(d['words'])} English words")
        print(f"   {d['english'][:60]} … {d['english'][-60:]}")
    if len(sys.argv) == 4:
        diffs, br = compare_live(G, sys.argv[3])
        print(f"live book file: {len(diffs)} lines whose tokens differ from Perseus's; bracketed lines {br}")
        for n, p, l in diffs:
            print(f"   5.{n}\n     Perseus {' '.join(p)}\n     live    {' '.join(l or [])}")
