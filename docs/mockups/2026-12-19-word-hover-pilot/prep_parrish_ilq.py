"""Iliad 1.269-611 cut with Amelia Parrish's literal English and the Greek Perseus aligned it to, for a
test scored against Parrish's word alignment of Iliad 1 (parrish_gold_ilq.py). prep_parrish.py does the
same for Odyssey 5; this follows it step for step. The same code makes a second test of Il. 1.1-268,
the ilr1 cuts (--cuts ilr1), on the lines the ilp1 cuts score against Ugarit's gold.

    python3 -I prep_parrish_ilq.py [--cuts ilr1] <beyond-translation-site dir> <repo>/sources/perseus/tlg0012.tlg001.perseus-grc2.xml [iliad book-01.json]

Writes ilq1a.json ... ilq1g.json (Il. 1.269-611), or with --cuts ilr1 ilr1a.json ... ilr1f.json
(Il. 1.1-268). Local only: the repositories state no licence (.gitignore).

Greek: Perseus tlg0012.tlg001.perseus-grc2 (Murray 1924), the version the alignment's urns name; its
Book 1 lines 269-611 are the same whitespace pieces as the beyond-translation-site copy ATLAS read
(backend/data/library/tlg0012/tlg001/tlg0012.tlg001.perseus-grc2.txt). Ids and forms as prep_parrish.py:
"1.<line>.<k>" with k = ATLAS's t - 1.

English: Parrish's tlg0012.tlg001.parrish-eng1.txt. It has no line for 1.91, 236, 506 or 543: the
English of 506 sits at the end of 505's line, and 542b-543 (οὐδέ τί πώ μοι ... ὅττι νοήσῃς) has none.
A Greek line with no English line gets no tick.

Unlike Odyssey 5, eleven whitespace tokens of 1.269-611 hold no word: a quotation mark or comma set off
by spaces (1.286, 299, 304, 362, 364, 365, 442, 517 twice, 577) and the number 2274351 opening 1.437.
They stay in the English text, as ATLAS has them, and get no word number; every other token holds
exactly one word of WORD (asserted). word_tokens() gives the mapping parrish_gold_ilq.py uses. In
1.1-268 seven such tokens stand in the English (1.29, 43, 58, 93, 101, 136, 199: ( . : “ : … ,).

Parts end at a Greek line ending in . ; or · and hold at most 380 Greek tokens (PARTS: seven parts of
45-52 lines, each ending at a speech or scene boundary where one falls near the mark). The ilr1 parts
are the il1 and ilp1 cuts' lines (1-52, 53-100, 101-147, 148-192, 193-232, 233-268), so the three
tests can be set side by side passage by passage.
"""
import json, sys
from pathlib import Path
from lxml import etree

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from prep_parrish import WORD, form  # noqa: E402

ENG = "backend/data/library/tlg0012/tlg001/tlg0012.tlg001.parrish-eng1.txt"
BOOK = 1
FIRST, LAST = 269, 611
PARTS = [("ilq1a", 269, 317), ("ilq1b", 318, 363), ("ilq1c", 364, 412), ("ilq1d", 413, 461),
         ("ilq1e", 462, 510), ("ilq1f", 511, 559), ("ilq1g", 560, 611)]
PARTS_R = [("ilr1a", 1, 52), ("ilr1b", 53, 100), ("ilr1c", 101, 147), ("ilr1d", 148, 192),
           ("ilr1e", 193, 232), ("ilr1f", 233, 268)]
TESTS = {"ilq1": (FIRST, LAST, PARTS), "ilr1": (1, 268, PARTS_R)}  # --cuts: (first, last, parts)
MAX_TOKENS = 380
NO_ENGLISH = {91, 236, 506, 543}


def perseus_lines(xml):
    """{line: [whitespace pieces]} for Book 1, as ATLAS splits each <l>'s text."""
    div = next(d for d in etree.parse(xml).iter("{*}div")
               if (d.get("subtype") or "").lower() == "book" and d.get("n") == str(BOOK))
    out = {}
    for l in div.iter("{*}l"):
        n = int(l.get("n"))
        assert n not in out, ("line twice", n)
        out[n] = "".join(l.itertext()).split()
    assert sorted(out) == list(range(1, len(out) + 1)), "Book 1 lines are not 1..N"
    return out


def parrish_lines(site):
    out = {}
    for line in (Path(site) / ENG).read_text().splitlines():
        ref, text = line.strip().split(maxsplit=1)       # as ATLAS's extract_urn_and_text_content
        b, n = map(int, ref.split("."))
        assert b == BOOK and n not in out
        out[n] = text.split()
    return out


def word_tokens(E, n):
    """ATLAS token numbers t of English line n that hold a word, in order."""
    return [t for t, p in enumerate(E[n], 1) if WORD.findall(p)]


def cuts(site, xml, test="ilq1"):
    G, E = perseus_lines(xml), parrish_lines(site)
    FIRST, LAST, PARTS = TESTS[test]
    assert set(G) - set(E) == NO_ENGLISH and set(E) <= set(G), "Greek and English lines differ"
    assert PARTS[0][1] == FIRST and PARTS[-1][2] == LAST
    assert all(a[2] + 1 == b[1] for a, b in zip(PARTS, PARTS[1:])), "parts leave a gap"
    assert sorted(n for f, l, _ in TESTS.values() for n in range(f, l + 1)) == sorted(G), "tests do not tile the book"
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
            if n not in E:
                continue
            for p in E[n]:
                assert len(WORD.findall(p)) <= 1, ("English token is more than one word", ln, p)
            ticks.append([ln, len(english) + (1 if english else 0), True])
            english = (english + " " if english else "") + " ".join(E[n])
            words += [w for p in E[n] for w in WORD.findall(p)]
        assert glines[f"{BOOK}.{last}"][-1] in ".;·", (name, "Greek does not end at a stop")
        assert len(greek) <= MAX_TOKENS, (name, len(greek))
        assert WORD.findall(english) == words
        out[name] = {"title": f"Homer, Iliad {BOOK}.{first}–{BOOK}.{last}, Parrish (Beyond Translation)",
                     "translator": "Amelia Parrish (Perseus, Beyond Translation), a literal translation",
                     "greek": greek, "lines": glines, "offs": offs, "english": english, "words": words,
                     "ticks": ticks, "bracketed": [], "stripped": []}
    return out, G


def compare_live(G, live_path, test="ilq1"):
    """Lines FIRST-LAST (269-611, or 1-268 for ilr1) where the live book file's tokens differ from Perseus's: a raw count, and the lines
    that still differ with the elision mark and capitals set aside."""
    FIRST, LAST, _ = TESTS[test]
    seg = json.loads(Path(live_path).read_text())["segments"][0]
    live = {l["n"]: [t["t"] for t in l["tokens"]] for l in seg["greek"]}
    br = [l["n"] for l in seg["greek"] if l.get("bracketed") and FIRST <= l["n"] <= LAST]
    raw = sum(1 for n in range(FIRST, LAST + 1) if [form(p) for p in G[n]] != live.get(n))
    # The site's Iliad is Allen's (TLG), with ' for the elision mark and a capital at a paragraph's
    # first word; set those aside so only differences of reading are listed.
    norm = lambda ts: [t.replace("'", "ʼ").lower() for t in ts or []]
    diffs = [(n, [form(p) for p in G[n]], live.get(n)) for n in range(FIRST, LAST + 1)
             if norm(form(p) for p in G[n]) != norm(live.get(n))]
    return raw, diffs, br


if __name__ == "__main__":
    a = sys.argv[1:]
    test = "ilq1"
    if a[:1] == ["--cuts"] and len(a) > 1 and a[1] in TESTS:
        test, a = a[1], a[2:]
    if len(a) not in (2, 3):
        sys.exit(__doc__)
    FIRST, LAST, _ = TESTS[test]
    parts, G = cuts(a[0], a[1], test)
    for name, d in parts.items():
        (HERE / f"{name}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
        print(f"{name}: {d['title']}: {len(d['lines'])} lines, {len(d['greek'])} Greek tokens, {len(d['words'])} English words")
        print(f"   {d['english'][:60]} … {d['english'][-60:]}")
    if len(a) == 3:
        raw, diffs, br = compare_live(G, a[2], test)
        print(f"live book file: {raw} lines in {BOOK}.{FIRST}-{LAST} whose tokens differ from Perseus's, "
              f"{len(diffs)} once the elision mark and capitals are set aside; bracketed lines {br}")
        for n, p, l in diffs:
            print(f"   {BOOK}.{n}\n     Perseus {' '.join(p)}\n     live    {' '.join(l or [])}")
