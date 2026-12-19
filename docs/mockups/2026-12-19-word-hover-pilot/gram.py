"""Read a section of Smyth's Greek Grammar or Monro's Grammar of the Homeric Dialect, or search both.

    python3 -I gram.py monro 176            # Monro section, plain text (176 is tmesis)
    python3 -I gram.py smyth 1099           # Smyth section
    python3 -I gram.py search tmesis        # every section of either grammar holding all the words
    python3 -I gram.py search article anaphoric

Search ignores case and Greek accents and breathings, so "κατα" finds κατά.

Sources: the section files of the grammars repo (johnhboyer-sys/grammars), cloned to
$HOMER_REFS/grammars (default /home/user/homer-refs/grammars):
  data/monro/sections.jsonl   Monro, 2nd ed. (Oxford 1891), Dickinson College Commentaries text, CC BY-SA 4.0
  data/smyth/sections.jsonl   Smyth, Greek Grammar for Colleges (1920), Perseus TEI, CC BY-SA
See README.md, "Reference tools".
"""
import html, json, os, re, sys, unicodedata
from pathlib import Path

REFS = Path(os.environ.get("HOMER_REFS", "/home/user/homer-refs"))
FILES = {w: REFS / "grammars/data" / w / "sections.jsonl" for w in ("monro", "smyth")}


def sections(work):
    f = FILES[work]
    if not f.is_file():
        sys.exit(f"gram.py: missing source {f}\n  Clone the grammars repo there as README.md 'Reference tools' says, "
                 "or point $HOMER_REFS at the folder that holds it.")
    with open(f, encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


def fold(s):
    """Lowercase, accents and breathings off, one character out for each character in."""
    out = []
    for c in s.lower():
        d = unicodedata.normalize("NFD", c)
        out.append(" " if unicodedata.combining(d[0]) else d[0])
    return "".join(out).replace("ς", "σ")


def text(h):
    h = re.sub(r"<(br|/p|/tr|/li|/h\d|/blockquote)[^>]*>", "\n", h)
    h = html.unescape(re.sub(r"<[^>]+>", "", h))
    h = re.sub(r"(?m)^ +", "", re.sub(r"[ \t]+", " ", h))
    return re.sub(r"\n\s*\n+", "\n\n", h).strip()


def show(work, n):
    for s in sections(work):
        if str(s["n"]) == n:
            print(f"{work} {s['n']}: {' > '.join(s['path'])}\n")
            print(text(s["html"]))
            return
    sys.exit(f"gram.py: {work} has no section {n}")


def search(words):
    qs = [fold(w) for w in words]
    found = 0
    for work in ("monro", "smyth"):
        for s in sections(work):
            t = re.sub(r"\s+", " ", s["plain"])
            ft = fold(t)
            hay = fold(" ".join(s["path"])) + " " + ft
            if all(q in hay for q in qs):
                i = max(ft.find(qs[0]), 0)       # fold keeps length, so i indexes t
                print(f"{work} {s['n']} ({s['head']}): …{t[max(0, i - 70): i + 110]}…")
                found += 1
    if not found:
        print("no section holds " + " ".join(words))


def main(a):
    if len(a) == 2 and a[0] in FILES:
        show(a[0], a[1])
    elif len(a) >= 2 and a[0] == "search":
        search(a[1:])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
