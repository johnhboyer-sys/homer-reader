"""Look up a Homeric word in Cunliffe, Autenrieth and the LSJ, and say which sense, if any,
cites the passage being aligned.

    python3 -I lex.py il1a 1.1.0            # a token of a cut: its lemma(s) from the reader's parse
    python3 -I lex.py od1a 1.8.2 --short    # sense headings plus the senses that cite this line
    python3 -I lex.py μῆνις Il.1.1          # a headword (Unicode) and a passage
    python3 -I lex.py μῆνις                 # a headword alone
    python3 -I lex.py 1.1.0 il1a            # either order; also Il.1.1 μῆνις
    python3 -I lex.py od5j δύσετʼ           # a form of the cut: looked up as its token

Order: Cunliffe, A Lexicon of the Homeric Dialect (1924); Autenrieth, A Homeric Dictionary
(1891 tr.); LSJ. Each sense that cites the passage is marked "<-- cites this passage".
Entries whose headword is the token's own surface form are added when the parse sends the
word elsewhere (κε -> ἄν, but Cunliffe and Autenrieth also have κεν, κέ).

Sources (see README.md, "Reference tools"). $HOMER_REFS, default /home/user/homer-refs:
  autenrieth/autenrieth.xml       Perseus TEI of Autenrieth (via gregorycrane/Homerica)
  diogenes/grc.lsj.xml            Perseus LSJ as shipped in Diogenes 4.7.2
  reader/<work>-analyses.json     the reader's own parse table (form -> lemma, LSJ and Cunliffe keys)
Cunliffe is in the repo: sources/cunliffe/cunliffe-{1-lex,2-hompers}.jsonl.
Token keys come from $UGARIT (default /home/user/ugarit)/<work>-<book>.json; failing that,
from the cut's own Greek. A cut is any name in prompt_v7.CUTS (read when this runs) that has a <cut>.json here.

Beyond the parse table's own keys, Cunliffe is searched for: the elided vowel of the surface form
restored (δύσετʼ -> δύσετο, πρόφρασσʼ -> πρόφρασσα); the Ionic -η of an Attic -α lemma (σχεδία -> σχεδίη);
the epic or Ionic spelling LSJ's head names (Παιάν "Ep. Παιήων", ἔρομαι "Ion. and Ep. εἴρομαι");
entries that give the lemma as a second headword (δύνω δύω, ἐΰ εὖ); failing all of these, an entry that
names the form in its head (πρόφρασσα under πρόφρων); and last, headwords spelt one letter differently
(ἄνωγα -> ἀνώγω), labelled so. A headword Cunliffe does not have as typed is read as a form in the
reader's parse table (ἤ -> ἦ, ἠέ), then tried by the same routes.

Every Cunliffe candidate is printed; none is left out as "spelt alike". A "candidates, best first" line
lists them in this order: the entry that cites this passage; then a full entry before a "See X" stub;
the form's own entry (its headword or second headword, or "ἀντίον as adv." inside ἀντίος); for a verb
form, an entry that reads as a verb; a prefix entry (εὐ-) last; else the parse's order. A "See X" stub
is followed one level (ἤτοι -> ἦ2); when the parse finds only stubs, they are followed even when they are not
the form's own, a form stub that names its headword included ("ἔοικα pf. εἴκω1.").
In --short, an entry with no numbered senses keeps its gloss.

Since v8.4: a lemma Cunliffe lacks is tried in the other voice (μεταφράζω -> μεταφράζομαι, ἕπομαι -> ἕπω);
a middle participle puts the -μαι headword first (ἀχνύμενος -> ἄχνυμαι before ἀχεύω); τοι or τοὶ before γάρ
puts τοιγάρ first; and a token with no Cunliffe entry falls back to its form and lemmas read as headwords
(ἠΰκομος).
"""
import html, json, os, re, sys, unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REFS = Path(os.environ.get("HOMER_REFS", "/home/user/homer-refs"))
UGARIT = Path(os.environ.get("UGARIT", "/home/user/ugarit"))
CUNLIFFE = [REPO / "sources/cunliffe/cunliffe-1-lex.jsonl", REPO / "sources/cunliffe/cunliffe-2-hompers.jsonl"]
AUT = REFS / "autenrieth/autenrieth.xml"
LSJ = REFS / "diogenes/grc.lsj.xml"
LSJ_IDX = REFS / "diogenes/grc.lsj.index.json"
WORKS = {"il": ("iliad", "Il.", "001"), "od": ("odyssey", "Od.", "002")}
MARK = "  <-- cites this passage"


def need(*paths):
    gone = [str(p) for p in paths if not Path(p).is_file()]
    if gone:
        sys.exit("lex.py: missing source " + ", ".join(gone) +
                 "\n  Fetch it as README.md 'Reference tools' says, or point $HOMER_REFS at the folder that holds it.")


# ---------- Beta Code ----------
_LET = dict(zip("abgdezhqiklmncoprstufxywv", "αβγδεζηθικλμνξοπρστυφχψωϝ"))
_DIA = {")": "\u0313", "(": "\u0314", "/": "\u0301", "\\": "\u0300", "=": "\u0342",
        "|": "\u0345", "+": "\u0308", "_": "\u0304", "^": "\u0306"}


def b2u(s):
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c == "*":
            j = i + 1
            marks = ""
            while j < n and s[j] in _DIA:
                marks += s[j]; j += 1
            if j < n and s[j].lower() in _LET:
                out.append(_LET[s[j].lower()].upper() + "".join(_DIA[m] for m in marks))
                i = j + 1
                while i < n and s[i] in _DIA:
                    out.append(_DIA[s[i]]); i += 1
                continue
            i += 1
            continue
        low = c.lower() if c.isascii() else c
        if low in _LET and c.isascii() and c.isalpha():
            ch = _LET[low]
            if low == "s":
                k = i + 1
                if k < n and s[k] in "123":
                    ch = {"1": "σ", "2": "ς", "3": "ϲ"}[s[k]]; i += 1
                else:
                    while k < n and s[k] in _DIA:
                        k += 1
                    if k >= n or not (s[k].isascii() and s[k].isalpha()):
                        ch = "ς"
            out.append(ch)
        elif c in _DIA:
            out.append(_DIA[c])
        elif c == "'":
            out.append("’")
        else:
            out.append(c)
        i += 1
    return unicodedata.normalize("NFC", "".join(out))


def u2b(word):
    """Unicode Greek -> lowercase Beta Code key (grave to acute), as the reader keys forms."""
    base = {v: k for k, v in _LET.items()}
    base["ς"] = "s"
    marks = {v: k for k, v in _DIA.items() if k not in "_^"}
    out = []
    for ch in unicodedata.normalize("NFD", word):
        lo = ch.lower()
        if lo in base:
            out.append(base[lo])
        elif ch in marks:
            out.append(marks[ch])
        elif ch in "'’᾽ʼ":
            out.append("'")
    return "".join(out).replace("\\", "/")


def bare(key):
    """A key without accents, homonym digits, quantity marks or the capital star."""
    return re.sub(r"[/\\=_^*\d]", "", key)


USAGE = "usage: lex.py <cut> <token id> [--short] (either order) | lex.py <cut> <form> | lex.py <headword> [Il.1.1] (either order)"


def cuts():
    """The cut names prompt_v7 knows, read when this runs (new cuts need no edit here)."""
    sys.path.insert(0, str(HERE))
    try:
        import prompt_v7
        return list(prompt_v7.CUTS)
    except Exception:
        return []


def is_cut(name):
    if name in cuts():
        return True
    return bool(re.fullmatch(r"(il|od)[a-z]?\d+[a-z]?", name)) and (HERE / f"{name}.json").is_file()


# ---------- the token ----------
def token(cut, tid):
    if not is_cut(cut) or cut[:2] not in WORKS:
        sys.exit(f"lex.py: '{cut}' is not a cut (prompt_v7.CUTS)\n{USAGE}")
    work = cut[:2]
    cutfile = HERE / f"{cut}.json"
    need(cutfile)
    greek = dict(json.loads(cutfile.read_text())["greek"])
    if tid not in greek:
        sys.exit(f"lex.py: {cut} has no token {tid}")
    book, line, idx = (int(x) for x in tid.split("."))
    key = None
    bf = UGARIT / f"{WORKS[work][0]}-{book:02d}.json"
    if bf.is_file():
        for seg in json.loads(bf.read_text())["segments"]:
            for g in seg["greek"]:
                if g["n"] == line and idx < len(g["tokens"]):
                    t = g["tokens"][idx]
                    if unicodedata.normalize("NFC", t["t"]) == unicodedata.normalize("NFC", greek[tid]):
                        key = t.get("k")
    if key is None:
        key = u2b(greek[tid])
    return work, book, line, greek[tid], key


def next_token(cut, tid):
    """The form of the token after tid in the cut, or ""."""
    order = json.loads((HERE / f"{cut}.json").read_text())["greek"]
    ids = [t for t, _ in order]
    i = ids.index(tid)
    return order[i + 1][1] if i + 1 < len(order) else ""


def analyses(work, key, surface):
    f = REFS / f"reader/{WORKS[work][0]}-analyses.json"
    need(f)
    a = json.loads(f.read_text())
    tries = [key, key.replace("+", ""), key.replace("+", "("), key.replace("+", ")")]
    if surface[:1].isupper():
        tries = ["*" + k for k in tries] + tries
    for k in tries:
        if k in a:
            return a[k]
    return []


# ---------- citation scanning ----------
def cites_here(abbr, book, line):
    """A predicate on (work abbr, book, line)."""
    return lambda w, b, l: w == abbr and b == book and l == line


# ---------- Cunliffe ----------
_ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
_CAND = re.compile(r"(?:(?<=\s)|^)(X|IX|VIII|VII|VI|IV|V|III|II|I|\d{1,2}|[a-n]|\((?:\d{1,2}|[a-n])\))(?=\s+(?:[A-Z(\[‘“\u0370-\u03ff\u1f00-\u1fff]|[a-n]\s))")
_MORPH = re.compile(r"\s+(?:sing|pl|dual|du)\b")
_REF = re.compile(r"\b(Il|Od)\.\s*(\d{1,2})\.(\d{1,3})\b|(?<![\w.])(\d{1,3})(?![\w]|\.\w)")


def cunliffe_index():
    need(*CUNLIFFE)
    idx = {}
    for f in CUNLIFFE:
        for l in open(f, encoding="utf-8"):
            e = json.loads(l)
            e["vol"] = "Proper Names" if "hompers" in f.name else "Lexicon"
            idx.setdefault(e["key"], []).append(e)
    return idx


def cunliffe_senses(text):
    """[(pos, label-path)] for each sense mark Cunliffe prints, kept only when it continues
    the run at its level (I, II…; 1, 2…; a, b…; (1), (2)…)."""
    brackets = [(m.start(), m.end()) for m in re.finditer(r"\[[^\]]*\]", text)]
    refs = [(m.start(), m.end()) for m in re.finditer(r"\b(?:Il|Od)\.\s*\d+\.\d+", text)]
    want = {"R": 0, "A": 1, "L": "a", "P": 1}
    path = {"R": None, "A": None, "L": None, "P": None}
    out = []
    for m in _CAND.finditer(text):
        at, lab = m.start(1), m.group(1)
        if any(a <= at < b for a, b in brackets + refs) or _MORPH.match(text, m.end(1)):
            continue
        if lab in _ROMAN:
            if _ROMAN.index(lab) != want["R"]:
                continue
            want.update(R=want["R"] + 1, A=1, L="a", P=1)
            path.update(R=lab, A=None, L=None, P=None)
        elif lab.isdigit():
            if int(lab) != want["A"]:
                continue
            want.update(A=want["A"] + 1, L="a", P=1)
            path.update(A=lab, L=None, P=None)
        elif lab.startswith("("):
            inner = lab[1:-1]
            if not (inner.isdigit() and int(inner) == want["P"]):
                continue
            want["P"] += 1
            path["P"] = lab
        else:
            if lab != want["L"]:
                continue
            want.update(L=chr(ord(lab) + 1), P=1)
            path.update(L=lab, P=None)
        out.append((at, m.end(1), ".".join(v for v in path.values() if v)))
    return out


def cunliffe_hits(text, senses, pred):
    """Positions of the references in `text` that the predicate accepts; bare line numbers take
    the last book named."""
    marks = {s[0] for s in senses}
    hits, ctx = [], None
    for m in _REF.finditer(text):
        if m.group(1):
            ctx = (m.group(1) + ".", int(m.group(2)))
            if pred(ctx[0], ctx[1], int(m.group(3))):
                hits.append(m.start())
        elif ctx and m.start(4) not in marks:
            if pred(ctx[0], ctx[1], int(m.group(4))):
                hits.append(m.start())
    return hits


def show_cunliffe(e, pred, short):
    text = e["definition"]
    senses = cunliffe_senses(text)
    hits = cunliffe_hits(text, senses, pred) if pred else []
    by_urn = pred and any(pred(*_urn(c["data"]["urn"])) for c in e["citations"] if _urn(c["data"]["urn"]))
    print(f"Cunliffe ({e['vol']}): {e['headword']}")
    bounds = [(0, 0, "head")] + senses
    cited = set()
    for h in hits:
        cited.add(max(i for i, s in enumerate(bounds) if s[0] <= h))
    for i, (at, end, lab) in enumerate(bounds):
        stop = bounds[i + 1][0] if i + 1 < len(bounds) else len(text)
        body = text[end:stop].strip()
        if not body:
            continue
        tag = MARK if i in cited else ""
        if short and i not in cited and (senses or len(body) > 700):
            g = 0 if senses else _gloss_at(body)  # no numbered senses: keep the gloss (χώομαι, χράω2), not the forms line alone
            body = _heading(body) + (" … " + _heading(body[g:], 300) if g else "")
        print(f"  {lab + ' ' if lab != 'head' else ''}{body}{tag}")
    if pred and not hits:
        print("  (cites this passage, but its sense was not located)" if by_urn else "  (does not cite this passage)")


_GLOSS = re.compile(r"(?:\([^()]*-\.?\)\s*)?(?<![\w.])(?:To [a-z]|(?!(?:Also|From|With|Except|Genit|Pple|Infin|Contr|Comp|Superl)\b)[A-Z][a-z]{3,}\b(?!\.))")


def _gloss_at(body):
    """Where the English gloss of an entry with no numbered senses starts: "(περι-) To be angry", "Skilfully"; 0 if not found."""
    m = _GLOSS.search(body, 1)
    return m.start() if m else 0


def entry_cites(e, pred):
    if not pred:
        return False
    text = e["definition"]
    return bool(cunliffe_hits(text, cunliffe_senses(text), pred)) or \
        any(pred(*_urn(c["data"]["urn"])) for c in e["citations"] if _urn(c["data"]["urn"]))


def _acute(w):
    """NFC, grave turned acute, elision mark and homonym digits dropped: for comparing a form with a headword."""
    w = unicodedata.normalize("NFD", w).replace("\u0300", "\u0301")
    return unicodedata.normalize("NFC", w).strip("†.,;:()[]ʼ’'").rstrip("0123456789")


def heads_form(e, form):
    """The entry is the form's own: the form is its headword or second headword (ἐπισταμένως; ἐΰ εὖ),
    or the entry gives the form "as adv." (ἀντίος: "In neut. sing. ἀντίον as adv.")."""
    if not form:
        return False
    f = _acute(form)
    if f in [_acute(w) for w in e["definition"].split()[:2]]:
        return True
    d = unicodedata.normalize("NFC", unicodedata.normalize("NFD", e["definition"]).replace("\u0300", "\u0301"))
    return bool(re.search(r"(?<![\u0370-\u03ff\u1f00-\u1fff])" + re.escape(f) + r" as adv", d))


def one_edit(a, b):
    """a and b differ by one letter added, dropped or changed."""
    if len(a) > len(b):
        a, b = b, a
    if len(b) - len(a) > 1 or a == b:
        return False
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i + (len(a) == len(b)):] == b[i + 1:]


def near_keys(word, by_bare):
    """Cunliffe keys spelt one letter away from a bare key of five letters or more (ἀπεῖπον -> ἀποεῖπον, ἄνωγα -> ἀνώγω)."""
    if len(word) < 5:
        return []
    near = [b for b in by_bare if one_edit(b, word)]
    near.sort(key=lambda b: len(b) == len(word))  # a letter added or dropped before a letter changed
    return [k for b in near for k in by_bare[b]]


_SEE = re.compile(r"\bSee\s+([\u0370-\u03ff\u1f00-\u1fff]+)(\d?)")
# a form stub: "ἔοικα pf. εἴκω1.", "ἄγαγον aor. ἄγω." (the headword after the last grammatical abbreviation)
_FORMREF = re.compile(r"\b(?:pf|plupf|aor|fut|impf|pres|pple|infin|subj|opt|imp|mid|pass)\.\s+([\u0370-\u03ff\u1f00-\u1fff]+)(\d?)\.?$")


def is_stub(e):
    d = e["definition"].strip()
    return len(d) <= 80 and bool(_SEE.search(d))


def see_target(e, cidx, by_bare):
    """The entries a cross-reference stub points to ("ἤτοι See ἦ2." -> ἦ2; "ἠΰς See ἐΰς."; "ἔοικα pf. εἴκω1." -> εἴκω1).
    One level only."""
    d = e["definition"].strip()
    m = _SEE.search(d) if is_stub(e) else (_FORMREF.search(d) if len(d) <= 80 else None)
    if not m:
        return []
    word, num = _acute(m.group(1)), m.group(2)
    out = []
    for k in by_bare.get(bare(u2b(m.group(1))), []):
        for t in cidx[k]:
            hw = t["headword"].lstrip("†").rstrip(".")
            if _acute(hw) == word and (not num or hw.endswith(num)) and t is not e:
                out.append((k, t))
    return out


def _urn(u):
    m = re.search(r"tlg0012\.tlg00([12])\.[^:]+:(\d+)\.(\d+)", u)
    return (("Il.", "Od.")[int(m.group(1)) - 1], int(m.group(2)), int(m.group(3))) if m else None


def _heading(body, room=140):
    """A sense's gloss: its text up to the first quotation or reference."""
    cut = re.search(r"\s:\s|:\s|\b(?:Il|Od)\.\s*\d", body)
    h = body[: cut.start()] if cut else body
    return (h[:room] + "…") if len(h) > room else h.rstrip(" ,;")


# ---------- Autenrieth ----------
_GBOOK = "abgdezhqiklmncoprstufxyw"


def autenrieth_index():
    need(AUT)
    t = open(AUT, encoding="utf-8").read()
    idx = {}
    for m in re.finditer(r'<entryFree[^>]*key="([^"]*)"[^>]*>(.*?)</entryFree>', t, re.S):
        key, body = m.group(1), m.group(2)
        names = {bare(key)}
        o = re.search(r"<orth[^>]*>(.*?)</orth>", body, re.S)
        if o:
            names |= {bare(x.strip()) for x in o.group(1).split(",") if x.strip()}
        for nm in names:
            idx.setdefault(nm, []).append((key, body))
        for nm in {key.rstrip("0123456789")} | ({o.group(1).split(",")[0].strip()} if o else set()):
            idx.setdefault("=" + nm, []).append((key, body))      # accented: exact headword
    return idx


def aut_text(body, pred):
    """Plain text of an Autenrieth entry, Greek converted, each citing reference flagged."""
    found = []

    def bibl(m):
        n = re.search(r'n="Hom\.\s*(Il|Od)\.\s*(\d+)\.(\d+)', m.group(0))
        txt = re.sub(r"<[^>]+>", "", m.group(2))
        if n and pred and pred(n.group(1) + ".", int(n.group(2)), int(n.group(3))):
            found.append(1)
            return txt + " «HERE»"
        return txt

    def greek(m):
        s = m.group(2)
        # book-letter references: *z 259 is Il. 6.259, z 259 is Od. 6.259; also "*e 565, g 452"
        if re.fullmatch(r"\s*\*?[a-z]\s+\d+(?:\s*,\s*\*?[a-z]\s+\d+)*\s*", s):
            labs = []
            for star, let, ln in re.findall(r"(\*?)([a-z])\s+(\d+)", s):
                w, b = ("Il." if star else "Od."), _GBOOK.index(let) + 1
                here = bool(pred and pred(w, b, int(ln)))
                found.extend([1] if here else [])
                labs.append(f"{w} {b}.{ln}" + (" «HERE»" if here else ""))
            return " " + ", ".join(labs)
        return b2u(re.sub(r"<[^>]+>", "", s))

    body = re.sub(r"<bibl([^>]*)>(.*?)</bibl>", bibl, body, flags=re.S)
    body = re.sub(r'<(orth|foreign)[^>]*lang="greek"[^>]*>(.*?)</\1>', greek, body, flags=re.S)
    body = html.unescape(re.sub(r"<[^>]+>", "", body))
    return re.sub(r"\s+", " ", body).strip(), bool(found)


def show_autenrieth(key, body, pred, short):
    text, hit = aut_text(body, pred)
    print(f"Autenrieth: {b2u(key.rstrip('0123456789'))}{MARK if hit else ''}")
    head = text[:200] + ("…" if len(text) > 200 else "")
    if short and not hit:
        print("  " + head)
    elif short:
        g = []
        for m in re.finditer("«HERE»", text):
            st = max(text.rfind(";", 0, m.start()), text.rfind(":", 0, m.start())) + 1
            g.append(text[max(st, m.start() - 200): m.end()])
        print("  " + head)
        for x in g:
            print("  … " + x.strip().replace(" «HERE»", "") + MARK)
    else:
        print("  " + text.replace(" «HERE»", " [<-- this passage]"))
    if pred and not hit:
        print("  (does not cite this passage)")


# ---------- LSJ ----------
def lsj_index():
    need(LSJ)
    if LSJ_IDX.is_file() and LSJ_IDX.stat().st_mtime >= LSJ.stat().st_mtime:
        return json.loads(LSJ_IDX.read_text())
    idx, off = {}, 0
    with open(LSJ, "rb") as f:
        for line in f:
            m = re.match(rb'<div2 [^>]*key="([^"]*)"', line)
            if m:
                idx.setdefault(m.group(1).decode(), []).append([off, len(line)])
            off += len(line)
    LSJ_IDX.write_text(json.dumps(idx))
    return idx


def lsj_entry(idx, key):
    out = []
    with open(LSJ, "rb") as f:
        for off, ln in idx.get(key, []):
            f.seek(off)
            out.append(f.read(ln).decode("utf-8"))
    return out


def lsj_plain(x):
    x = re.sub(r"<[^>]+>", "", x)
    return re.sub(r"\s+", " ", html.unescape(x)).strip()


def show_lsj(key, raw, pred, short):
    head = re.search(r"<head[^>]*>(.*?)</head>", raw)
    print(f"LSJ: {lsj_plain(head.group(1)) if head else key}  [{key}]")
    parts = re.split(r'(?=<sense )', raw)
    intro, senses = parts[0], parts[1:]

    def hit(chunk):
        for m in re.finditer(r'n="Perseus:abo:tlg,0012,(00[12]):(\d+):(\d+)"', chunk):
            w = "Il." if m.group(1) == "001" else "Od."
            if pred and pred(w, int(m.group(2)), int(m.group(3))):
                return True
        return False
    t = lsj_plain(intro)
    print("  " + (_heading(t, 200) if short else t))
    any_hit = False
    for s in senses:
        n = re.match(r'<sense[^>]*\bn="([^"]*)"', s)
        lvl = re.match(r'<sense[^>]*\blevel="(\d)"', s)
        ind = "  " * (int(lvl.group(1)) if lvl else 1)
        body = lsj_plain(s)
        h = hit(s)
        any_hit |= h
        if short and not h:
            body = _lsj_heading(body)
        print(f"{ind}{(n.group(1) + ' ') if n and n.group(1) else ''}{body}{MARK if h else ''}")
    if pred and not any_hit:
        print("  (does not cite this passage)")


def _lsj_heading(body, room=120):
    cut = re.search(r",\s*(?:[A-Z][a-z]*\.?\s*)?(?:Il|Od|Hes|Pi|A|S|E|Ar|Hdt|Th|Pl|X)\.?\s*\d", body)
    h = body[: cut.start()] if cut else body
    return (h[:room] + "…") if len(h) > room else h


# ---------- Cunliffe candidates beyond the parse table's keys ----------
_GREEKWORD = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]+$")
_VERB_ENTRY = re.compile(r"\b(?:aor|fut|pf|plupf|impf|infin|pple|pres|subj|opt)\.|\biterative\b|\bTo [a-z]", re.I)
_VERB_PARSE = re.compile(r"\b(?:ind|subj|opt|imperat|inf|part)\b")


def ungreek(w):
    """Unicode Greek without accents or breathings, lower case, final sigma as sigma."""
    d = "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c))
    return d.lower().replace("ς", "σ")


ARTICLES = {"ὁ", "ἡ", "τό", "τά", "οἱ", "αἱ", "τώ"}


def cunliffe_aliases(cidx):
    """bare key -> Cunliffe keys whose entry gives it as a second headword ("δύνω δύω 3 sing. …", "ἐΰ εὖ").
    Only a Greek word straight after the headword, of two letters or more and not an article (ἡ, τό: "ἄκοιτις ἡ"),
    with no comma after it (that is a genitive: "ἅλς ἁλός, ἡ"), in a full entry, not a one-line form note."""
    out = {}
    for k, es in cidx.items():
        for e in es:
            words = e["definition"].split()
            w = words[1] if len(words) > 2 else ""
            if _GREEKWORD.match(w) and len(ungreek(w)) >= 2 and w not in ARTICLES and len(e["definition"]) >= 200:  # not a form note ("εἶς εἰς 2 sing. …")
                out.setdefault(bare(u2b(w)), set()).add(k)
    return out


def ionic(key):
    """The Ionic spelling of an Attic lemma in -α, -ας (σχεδία -> σχεδίη, νεανίας -> νεηνίης is not tried)."""
    b = bare(key)
    if b.endswith("as"):
        return {b[:-2] + "hs"}
    if b.endswith("a"):
        return {b[:-1] + "h"}
    return set()


_EPIC = re.compile(r"\b(?:Ep|Ion|Hom)\.(?:\s+(?:and|or)\s+(?:Ep|Ion|Hom)\.)?(?:\s+also)?\s+([\u0370-\u03ff\u1f00-\u1fff\u0300-\u036f]{2,})")


def lsj_epic(lidx, keys):
    """Bare keys of the epic or Ionic spellings an LSJ entry's head names (Παιάν "Ep. Παιήων"; ἔρομαι "Ion. and Ep. εἴρομαι")."""
    out = []
    for k in keys:
        for raw in lsj_entry(lidx, k):
            head = lsj_plain(re.split(r"(?=<sense )", raw)[0])[:400]
            out += [bare(u2b(w)) for w in _EPIC.findall(head)]
    return list(dict.fromkeys(out))


def cunliffe_keys(an, cidx, by_bare, lidx=None):
    """Cunliffe keys for the parse's analyses: their own keys, else the lemma, its Ionic form, or the epic
    spelling LSJ names for it, by spelling."""
    keys = []
    for x in an:
        if x["cunliffe"]:
            keys += x["cunliffe"]
            continue
        lem = x["lemma"].lstrip("*")
        found = [k for b in {bare(lem)} | ionic(lem) for k in by_bare.get(b, [])]
        if not found:  # the other voice: μεταφράζω -> μεταφράζομαι, ἕπομαι -> ἕπω ("Only in mid.")
            found = [k for b in other_voice(bare(lem)) for k in by_bare.get(b, [])]
        if not found and lidx is not None:
            found = [k for b in lsj_epic(lidx, x["lsj"] or [lem]) for k in by_bare.get(b, [])]
        keys += found
    return list(dict.fromkeys(keys))


def other_voice(b):
    """A bare verb key in the other voice: -ω <-> -ομαι, -άω <-> -άομαι and the like."""
    if b.endswith("omai"):
        return {b[:-4] + "w"}
    if b.endswith("w"):
        return {b[:-1] + "omai"}
    return set()


_PPLE_MID = re.compile(r"men(?:os|ou|w\||on|oi|wn|ois|oisi|ous|e|w|h|hs|h\||hn|ai|aw?n|as|a)$")


def middle_pple_keys(key, by_bare):
    """For a middle or passive participle, the Cunliffe keys of its -μαι headword (ἀχνύμενος -> ἄχνυμαι)."""
    b = bare(key).rstrip("'")
    m = _PPLE_MID.search(b)
    return list(by_bare.get(b[: m.start()] + "mai", [])) if m else []


def is_verb_entry(e):
    return bool(_VERB_ENTRY.search(e["definition"][:300]))


# ---------- driver ----------
def lookup(cands, surface_keys, passage, short, verbal=None, form=None, fallback=(), near=()):
    """cands: Cunliffe/LSJ/Autenrieth keys from the parse; surface_keys: keys of the form itself.
    verbal: True when every analysis is a verb form, False when none is; form: the surface form (Unicode).
    These rank the Cunliffe entries, best first; no entry is left out. fallback: Cunliffe keys (or a function giving them) to try when nothing else is found; near: bare keys whose
    one-letter neighbours are tried after that."""
    pred = cites_here(*passage) if passage else None
    cidx, aidx, lidx = cunliffe_index(), autenrieth_index(), lsj_index()
    by_bare = {}
    for k in cidx:
        by_bare.setdefault(bare(k), []).append(k)
    c_keys = list(dict.fromkeys(cands["cunliffe"]))
    parse_keys = set(c_keys)
    aliases = cunliffe_aliases(cidx)
    c_keys += [k for c in list(c_keys) for k in sorted(aliases.get(bare(c), ())) if k not in c_keys]
    c_keys = list(dict.fromkeys(c_keys))
    extra_c = [k for k in cidx if k not in c_keys and bare(k) in surface_keys]
    why = {k: "(headword matching the surface form)" for k in extra_c}
    entries = [(k, e) for k in c_keys + extra_c for e in cidx.get(k, [])]
    print("--- Cunliffe")
    if not entries:  # last resort, for an elided form: an entry that names it restored in its head (πρόφρασσα under πρόφρων)
        want = {ungreek(b2u(v)) for v in surface_keys if v[-1] in "aeoi" and v[:-1] in surface_keys and len(v) >= 5}  # elided forms only (not κε -> κεν)
        for k, es in cidx.items():
            for e in es:
                head = re.split(r"\b(?:Il|Od)\.", e["definition"], maxsplit=1)[0]
                if want & {ungreek(w.strip(".,;:()[]")) for w in head.split()[1:]}:
                    entries.append((k, e))
                    why[k] = "(an entry that names the surface form in its head)"
    if not entries:  # the headword route: the parse table's keys for a headword, or LSJ's epic spelling
        for k in dict.fromkeys(fallback() if callable(fallback) else fallback):
            for e in cidx.get(k, []):
                entries.append((k, e))
                why[k] = "(found from the headword: the reader's parse table or LSJ's epic spelling)"
    if not entries:
        for k in dict.fromkeys(k for w in near for k in near_keys(w, by_bare)):
            for e in cidx[k]:
                entries.append((k, e))
                why[k] = "(spelt one letter differently: check it is the same word)"

    def rank(item):
        n, (k, e) = item
        mismatch = verbal is True and not is_verb_entry(e)  # a verb form: entries that read as verbs first
        return (not entry_cites(e, pred), is_stub(e), not heads_form(e, form), mismatch,
                e["headword"].endswith("-") and not (form or "").endswith("-"), n)
    ranked = sorted(enumerate(entries), key=rank)
    entries = [x for _, x in ranked]
    demoted = {id(e) for (n, (k, e)) in ranked if rank((n, (k, e)))[2]}
    if len(entries) > 1:
        print("candidates, best first: " + ", ".join(
            e["headword"] + (" (cites this passage)" if entry_cites(e, pred) else "") for _, e in entries))
    only_stubs = all(is_stub(e) or (len(e["definition"].strip()) <= 80 and _FORMREF.search(e["definition"].strip())) for _, e in entries)
    shown, seen = 0, {id(e) for _, e in entries}
    for k, e in entries:
        if k in why:
            print(why[k])
        show_cunliffe(e, pred, short)
        shown += 1
        if id(e) in demoted and not (k in parse_keys and only_stubs):
            continue  # but when the parse finds only stubs, they are followed (ἐΐκτην: "ἔοικα pf. εἴκω1.")
        for tk, t in see_target(e, cidx, by_bare):
            if id(t) not in seen:
                seen.add(id(t))
                print(f"(followed from {e['headword']}: {e['definition'].strip()})")
                show_cunliffe(t, pred, short)
    if not shown:
        print("Cunliffe: no entry for " + (", ".join(b2u(k) for k in c_keys) or "this word"))
    print("--- Autenrieth")
    keys = list(dict.fromkeys(k.rstrip("0123456789") for k in cands["cunliffe"] + cands["lemma"] + cands["lsj"]))
    want = [nm for k in keys for nm in (["=" + k] if "=" + k in aidx else [bare(k)])]
    seen, found = set(), []
    for nm in want + sorted(surface_keys):
        for key, body in aidx.get(nm, []):
            if key not in seen:
                seen.add(key)
                found.append((key, body, nm not in want))
    # best first: the entry that cites this passage, then the form's own headword (ἀντίον), then the parse's order
    found.sort(key=lambda x: (not aut_text(x[1], pred)[1], not (x[2] or _acute(b2u(x[0])) == _acute(form or ""))))
    shown = 0
    for key, body, surface in found:
        if surface:
            print("(headword matching the surface form)")
        show_autenrieth(key, body, pred, short)
        shown += 1
    if not shown:
        print("Autenrieth: no entry")
    print("--- LSJ")
    l_keys = list(dict.fromkeys(cands["lsj"])) or [k for k in dict.fromkeys(cands["lemma"]) if k in lidx]
    restored = {v for v in surface_keys if v[-1] in "aeoi" and v[:-1] in surface_keys and len(v) >= 5}  # elided forms, vowel put back
    extra_l = [k for k in lidx if k not in l_keys and bare(k) in restored] if restored else []
    shown = 0
    for k in l_keys + extra_l:
        for raw in lsj_entry(lidx, k):
            if k in extra_l:
                print("(headword matching the surface form)")
            show_lsj(k, raw, pred, short)
            shown += 1
    if not shown:
        print("LSJ: no entry for " + (", ".join(b2u(k) for k in l_keys) or "this word"))


def surface_variants(key):
    """Bare keys the surface form may stand for: itself; with movable nu; with an elided vowel restored."""
    elided = key.rstrip().endswith("'")
    b = bare(key).rstrip("'")
    out = {b}
    if b and b[-1] in "ei":
        out.add(b + "n")                     # movable nu: κε -> κεν
    if elided and len(b) >= 3:               # not δʼ, τʼ, γʼ: too short to tell
        out |= {b + v for v in "aeoi"}       # δύσετʼ -> δύσετο, πρόφρασσʼ -> πρόφρασσα
    return out


TID = re.compile(r"\d+\.\d+\.\d+$")
PASSAGE = re.compile(r"(Il|Od)\.?\s*(\d+)\.(\d+)$")


def norm_form(w):
    return unicodedata.normalize("NFC", w).replace("’", "ʼ").replace("'", "ʼ").replace("᾽", "ʼ")


def parse_args(a):
    """("token", cut, tid) | ("word", word, passage or None). Either order; a cut with a form finds its token.
    Exits with the one-line usage on anything else."""
    if len(a) == 2:
        x, y = a
        if is_cut(y) and not is_cut(x):
            x, y = y, x
        if is_cut(x) and TID.match(y):
            return "token", x, y
        if is_cut(x) and not PASSAGE.match(y):
            f = HERE / f"{x}.json"
            need(f)
            hits = [t for t, g in json.loads(f.read_text())["greek"] if norm_form(g) == norm_form(y)]
            if not hits:
                sys.exit(f"lex.py: {x} has no token whose form is {y}\n{USAGE}")
            if len(hits) > 1:
                print(f"(form {y} is tokens {', '.join(hits)} of {x}; showing {hits[0]})")
            return "token", x, hits[0]
        if PASSAGE.match(x) and not PASSAGE.match(y):
            x, y = y, x
        if PASSAGE.match(y) and not is_cut(x) and not TID.match(x):
            return "word", x, y
    if len(a) == 1 and not is_cut(a[0]) and not TID.match(a[0]) and not PASSAGE.match(a[0]):
        return "word", a[0], None
    sys.exit(USAGE)


def main(a):
    short = "--short" in a
    a = [x for x in a if x != "--short"]
    if not a or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    mode, x, y = parse_args(a)
    need(*CUNLIFFE, AUT, LSJ)
    if mode == "token":
        a = [x, y]
        work, book, line, surface, key = token(*a)
        an = analyses(work, key, surface)
        print(f"=== {a[0]} {a[1]} {surface}  ({WORKS[work][1]} {book}.{line})  key {key}")
        for x in an:
            print(f"parse: {b2u(x['lemma'].rstrip('0123456789'))} — {x['parse']}; {x['gloss']}")
        if not an:
            print("parse: none in the reader's table; looking up the form itself")
        cidx = cunliffe_index()
        by_bare = {}
        for k in cidx:
            by_bare.setdefault(bare(k), []).append(k)
        lidx = lsj_index()
        cands = {"cunliffe": cunliffe_keys(an, cidx, by_bare, lidx), "lsj": [k for x in an for k in x["lsj"]],
                 "lemma": [x["lemma"].lstrip("*") for x in an]}
        first = []
        if any("part" in x["parse"] for x in an):  # a middle participle: its -μαι headword first (ἀχνύμενος -> ἄχνυμαι)
            first += middle_pple_keys(key, by_bare)
        if ungreek(surface) == "τοι" and ungreek(next_token(a[0], a[1])) == "γαρ":  # τοὶ γάρ may be τοιγάρ (Il. 1.76)
            first += by_bare.get("toigar", [])
        cands["cunliffe"] = list(dict.fromkeys(first + cands["cunliffe"]))
        lemmas = {bare(k) for k in cands["cunliffe"] + cands["lemma"]}
        surf = {v for v in surface_variants(key) if v not in lemmas}
        if not an:
            cands = {"cunliffe": [], "lsj": [], "lemma": []}
        kinds = {bool(_VERB_PARSE.search(x["parse"])) for x in an}
        def fallback():  # nothing by the parse: the form and the lemmas read as headwords (ἠΰκομος); only built when needed
            return [c for k in [key] + cands["lemma"] for c in headword_fallback(k)]
        lookup(cands, surf, (WORKS[work][1], book, line), short, verbal=kinds.pop() if len(kinds) == 1 else None,
               form=surface, fallback=fallback, near=[bare(k) for k in cands["lemma"]])
        return
    word = x
    passage = None
    if y:
        m = PASSAGE.match(y)
        passage = (m.group(1) + ".", int(m.group(2)), int(m.group(3)))
    k = u2b(word) if not word.isascii() else word
    print(f"=== {b2u(k)}" + (f"  (passage {passage[0]} {passage[1]}.{passage[2]})" if passage else ""))
    lookup({"cunliffe": [k], "lsj": [k, k + "1", k + "2"], "lemma": [k]}, set(), passage, short,
           form=word, fallback=headword_fallback(k), near=[bare(k)])


def headword_fallback(k):
    """Cunliffe keys for a headword Cunliffe does not have as typed: the reader's parse table read with the
    headword as a form (ἤ -> ἦ, ἠέ), the same spelling without accents, and the epic spelling LSJ names."""
    cidx, lidx = cunliffe_index(), lsj_index()
    if k in cidx:
        return []
    by_bare = {}
    for c in cidx:
        by_bare.setdefault(bare(c), []).append(c)
    an = []
    for work in WORKS:
        f = REFS / f"reader/{WORKS[work][0]}-analyses.json"
        if f.is_file():
            an += analyses(work, k, b2u(k))
    keys = cunliffe_keys(an, cidx, by_bare, lidx) + by_bare.get(bare(k), []) + by_bare.get(bare(k).replace("+", ""), [])
    keys += [c for b in lsj_epic(lidx, [x for x in (k, k + "1", k + "2") if x in lidx]) for c in by_bare.get(b, [])]
    return list(dict.fromkeys(keys))


if __name__ == "__main__":
    main(sys.argv[1:])
