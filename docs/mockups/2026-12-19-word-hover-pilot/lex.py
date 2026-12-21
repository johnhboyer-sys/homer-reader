"""Look up a Homeric word in Cunliffe, Autenrieth and the LSJ, and say which sense, if any,
cites the passage being aligned.

    python3 -I lex.py il1a 1.1.0            # a token of a cut: its lemma(s) from the reader's parse
    python3 -I lex.py od1a 1.8.2 --short    # sense headings plus the senses that cite this line
    python3 -I lex.py μῆνις Il.1.1          # a headword (Unicode) and a passage
    python3 -I lex.py μῆνις                 # a headword alone
    python3 -I lex.py 1.1.0 il1a            # either order; also Il.1.1 μῆνις
    python3 -I lex.py od5j δύσετʼ           # a form of the cut: looked up as its token
    python3 -I lex.py il1b 1.73.2+1.73.3    # a phrase (ἐὺ φρονέων): the words as one entry, or quoted together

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

Since v8.5: the dictionaries are read from a cache (.lexcache/lex.sqlite, built once in a few seconds and rebuilt
when a source changes), so a call takes about 25 MB and 0.1 s. When the parse table names no Cunliffe key and its
lemmas find no entry that cites the passage or lists the form, Cunliffe is searched for an entry that lists the form
(μεμαῶτα under μάω, μιγήῃς under μίσγω) and for one that cites the passage under a headword of the same stem
(κτερέων -> κτέρας, φηρσίν -> φῆρες). The parse lines, and so Autenrieth and LSJ, are ordered by the same evidence
(ἄρσαντες: ἀραρίσκω before ἄρδω). A stub naming a section ("οἶδα pf. εἴδω C.") is followed to that section and its
senses. --short prints each sense's gloss, cut at a word, and the words that cite the passage. A phrase:
lex.py <cut> <id>+<id>.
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
WORKS = {"il": ("iliad", "Il.", "001"), "od": ("odyssey", "Od.", "002")}
MARK = "  <-- cites this passage"


def need(*paths):
    gone = [str(p) for p in paths if not Path(p).is_file()]
    if gone:
        sys.exit("lex.py: missing source " + ", ".join(gone) +
                 "\n  Fetch it as README.md 'Reference tools' says, or point $HOMER_REFS at the folder that holds it.")


# ---------- the on-disk cache ----------
# One SQLite file, built once from the sources and rebuilt when any of them (or CACHE_VERSION) changes, so a call
# reads only the rows it needs instead of parsing whole dictionaries (v8.5: ~120 calls at once ran out of memory).
CACHE_DIR = Path(os.environ.get("LEX_CACHE", HERE / ".lexcache"))
CACHE_VERSION = 5


def _sources():
    return [p for p in CUNLIFFE + [AUT, LSJ] + [REFS / f"reader/{w[0]}-analyses.json" for w in WORKS.values()] if p.is_file()]


def _signature():
    return json.dumps([CACHE_VERSION] + [[str(p), p.stat().st_size, p.stat().st_mtime_ns] for p in _sources()])


def cache():
    """The open cache, built first if it is missing or stale. Concurrent first calls wait on one builder."""
    if "db" in _MEMO:
        return _MEMO["db"]
    import sqlite3
    need(*CUNLIFFE, AUT, LSJ)
    path, sig = CACHE_DIR / "lex.sqlite", _signature()

    def fresh():
        if not path.is_file():
            return None
        try:
            db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            if db.execute("SELECT v FROM meta WHERE k='sig'").fetchone() == (sig,):
                return db
            db.close()
        except sqlite3.Error:
            pass
        return None

    db = fresh()
    if db is None:
        import fcntl
        CACHE_DIR.mkdir(exist_ok=True)
        with open(CACHE_DIR / "build.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            db = fresh()
            if db is None:
                _build_cache(path, sig)
                db = fresh()
    _MEMO["db"] = db
    return db


def _build_cache(path, sig):
    import sqlite3
    print("lex.py: building the lookup cache in " + str(CACHE_DIR) + " (once; a few seconds)", file=sys.stderr)
    tmp = path.with_suffix(f".tmp{os.getpid()}")
    db = sqlite3.connect(tmp)
    db.executescript("""
        CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT);
        CREATE TABLE cun(id INTEGER PRIMARY KEY, key TEXT, bare TEXT, j TEXT);
        CREATE TABLE cun_alias(bare TEXT, key TEXT);
        CREATE TABLE cun_head(word TEXT, id INTEGER);
        CREATE TABLE cun_form(word TEXT, id INTEGER);
        CREATE TABLE cun_cite(w TEXT, b INTEGER, l INTEGER, id INTEGER);
        CREATE TABLE aut(id INTEGER PRIMARY KEY, key TEXT, body TEXT);
        CREATE TABLE aut_name(name TEXT, id INTEGER);
        CREATE TABLE lsj(key TEXT, bare TEXT, off INTEGER, len INTEGER);
        CREATE TABLE ana(work TEXT, key TEXT, j TEXT);
    """)
    for e in _cunliffe_entries():
        cur = db.execute("INSERT INTO cun(key, bare, j) VALUES (?,?,?)", (e["key"], bare(e["key"]), json.dumps(e, ensure_ascii=False)))
        a = alias_of(e)
        if a:
            db.execute("INSERT INTO cun_alias VALUES (?,?)", (a, e["key"]))
        db.executemany("INSERT INTO cun_form VALUES (?,?)", [(ungreek(w), cur.lastrowid) for w in listed_forms(e["definition"])])
        cites = {r[2:] for r in cunliffe_refs(e["definition"])} | {_urn(c["data"]["urn"]) for c in e["citations"]} - {None}
        db.executemany("INSERT INTO cun_cite VALUES (?,?,?,?)", [(*c, cur.lastrowid) for c in cites])
        head = re.split(r"\b(?:Il|Od)\.", e["definition"], maxsplit=1)[0]
        db.executemany("INSERT INTO cun_head VALUES (?,?)",
                       [(w, cur.lastrowid) for w in {ungreek(w.strip(".,;:()[]")) for w in head.split()[1:]}])
    for key, body, names in _autenrieth_entries():
        cur = db.execute("INSERT INTO aut(key, body) VALUES (?,?)", (key, body))
        db.executemany("INSERT INTO aut_name VALUES (?,?)", [(n, cur.lastrowid) for n in names])
    db.executemany("INSERT INTO lsj VALUES (?,?,?,?)", ((k, bare(k), o, n) for k, o, n in _lsj_offsets()))
    for w, (name, _, _) in WORKS.items():
        f = REFS / f"reader/{name}-analyses.json"
        if f.is_file():
            db.executemany("INSERT INTO ana VALUES (?,?,?)",
                           ((w, k, json.dumps(v, ensure_ascii=False)) for k, v in json.loads(f.read_text()).items()))
    db.executescript("""
        CREATE INDEX cun_key ON cun(key); CREATE INDEX cun_bare ON cun(bare);
        CREATE INDEX cun_alias_bare ON cun_alias(bare); CREATE INDEX cun_head_word ON cun_head(word);
        CREATE INDEX cun_form_word ON cun_form(word); CREATE INDEX cun_cite_at ON cun_cite(w, b, l);
        CREATE INDEX aut_name_name ON aut_name(name);
        CREATE INDEX lsj_key ON lsj(key); CREATE INDEX lsj_bare ON lsj(bare);
        CREATE INDEX ana_key ON ana(work, key);
    """)
    db.execute("INSERT INTO meta VALUES ('sig', ?)", (sig,))
    db.commit()
    db.close()
    os.replace(tmp, path)


# ---------- Beta Code ----------
_LET = dict(zip("abgdezhqiklmncoprstufxywv", "αβγδεζηθικλμνξοπρστυφχψωϝ"))
_DIA = {")": "\u0313", "(": "\u0314", "/": "\u0301", "\\": "\u0300", "=": "\u0342",
        "|": "\u0345", "+": "\u0308", "_": "\u0304", "^": "\u0306"}


_PAREN = "\ue001\ue002"  # stand-ins for &lpar; &rpar; inside Beta Code (Autenrieth), where ( would be a breathing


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
                    if k >= n or not ((s[k].isascii() and s[k].isalpha()) or s[k] in _PAREN):  # αἰδέσ(σ)ομαι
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


USAGE = ("usage: lex.py <cut> <token id> [--short] (either order) | lex.py <cut> <id>+<id> (a phrase) | lex.py <cut> <form>"
         " | lex.py <headword> [Il.1.1] (either order)")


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
    need(REFS / f"reader/{WORKS[work][0]}-analyses.json")
    db = cache()
    tries = [key, key.replace("+", ""), key.replace("+", "("), key.replace("+", ")")]
    if surface[:1].isupper():
        tries = ["*" + k for k in tries] + tries
    for k in tries:
        r = db.execute("SELECT j FROM ana WHERE work=? AND key=?", (work, k)).fetchone()
        if r:
            return json.loads(r[0])
    return []


# ---------- citation scanning ----------
def cites_here(abbr, book, line):
    """A predicate on (work abbr, book, line)."""
    return lambda w, b, l: w == abbr and b == book and l == line


# ---------- Cunliffe ----------
_ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
_CAND = re.compile(r"(?:(?<=\s)|^)(X|IX|VIII|VII|VI|IV|V|III|II|I|\d{1,2}|[a-n]|\((?:\d{1,2}|[a-n])\))(?=\s+(?:[A-Z(\[‘“\u0370-\u03ff\u1f00-\u1fff]|[a-n]\s))")
_MORPH = re.compile(r"\s+(?:sing|pl|dual|du)\b")
# "(?<=[a-z])": the source sometimes runs a reference on to the word before it ("the veryIl. 1.69", ὄχα)
_REF = re.compile(r"(?:\b|(?<=[a-z]))(Il|Od)\.\s*(\d{1,2})\.(\d{1,3})\b|(?<![\w.])(\d{1,3})(?![\w]|\.\w)")


def _cunliffe_entries():
    """Every Cunliffe entry, in file order (used only when the cache is built)."""
    need(*CUNLIFFE)
    out = []
    for f in CUNLIFFE:
        for l in open(f, encoding="utf-8"):
            e = json.loads(l)
            e["vol"] = "Proper Names" if "hompers" in f.name else "Lexicon"
            if e["headword"].isascii():  # the source splits a few entries: κάρη's sections b, c, d come as entries "b", "c", "d"
                if re.fullmatch(r"[a-h]", e["headword"]) and out:
                    out[-1]["definition"] += " " + e["definition"]
                    out[-1]["citations"] += e["citations"]
                    continue
                w = e["definition"].split()[1:2]  # "+ καταβρόχω [κατα- 5 …": the headword is the next word
                if w and _GREEKWORD.match(w[0]):
                    e["headword"], e["key"] = w[0], u2b(w[0])
            out.append(e)
    return out


class _Cun:
    """Cunliffe by key, read from the cache: .get(key) -> [entries], key in cidx, iter -> keys in file order."""

    def __init__(self, db):
        self.db, self._memo = db, {}

    def get(self, k, default=()):
        if k not in self._memo:
            self._memo[k] = [dict(json.loads(j), _id=i) for i, j in self.db.execute("SELECT id, j FROM cun WHERE key=? ORDER BY id", (k,))]
        return self._memo[k] or (list(default) if default else [])

    __getitem__ = get

    def __contains__(self, k):
        return bool(self.get(k))

    def __iter__(self):
        return (k for (k,) in self.db.execute("SELECT key FROM cun GROUP BY key ORDER BY MIN(id)"))

    def keys_with_bare(self, bares):
        bares = list(bares)
        q = f"SELECT key FROM cun WHERE bare IN ({','.join('?' * len(bares))}) GROUP BY key ORDER BY MIN(id)"
        return [k for (k,) in self.db.execute(q, bares)] if bares else []

    def _ids(self, ids):
        """Entries by row id, as the same objects .get gives (so an entry found twice is printed once)."""
        out = []
        for i in sorted(set(ids)):
            k = self.db.execute("SELECT key FROM cun WHERE id=?", (i,)).fetchone()[0]
            out += [e for e in self.get(k) if e["_id"] == i]
        return out

    def listing(self, forms):
        """Entries that list one of `forms` (norm_acc; three letters or more) among their own forms; accents are
        ignored in the search (σφωϊν, σφωΐν) and kept in the ranking (entry_lists)."""
        return self._ids(i for w in {ungreek(f) for f in forms if len(ungreek(f)) >= 3}
                         for (i,) in self.db.execute("SELECT id FROM cun_form WHERE word=?", (w,)))

    def citing(self, w, b, l):
        """Entries that cite the passage (by a reference in the text or a citation URN)."""
        return self._ids(i for (i,) in self.db.execute("SELECT id FROM cun_cite WHERE w=? AND b=? AND l=?", (w, b, l)))

    def by_bare(self):
        out = {}
        for b, k in self.db.execute("SELECT bare, key FROM cun GROUP BY key ORDER BY MIN(id)"):
            out.setdefault(b, []).append(k)
        return out


_MEMO = {}


def cunliffe_index():
    if "cun" not in _MEMO:
        _MEMO["cun"] = _Cun(cache())
    return _MEMO["cun"]


def cunliffe_by_bare():
    """bare key -> Cunliffe keys (file order)."""
    if "bb" not in _MEMO:
        _MEMO["bb"] = cunliffe_index().by_bare()
    return _MEMO["bb"]


def cunliffe_senses(text):
    """[(pos, label-path)] for each sense mark Cunliffe prints, kept only when it continues
    the run at its level (I, II…; 1, 2…; a, b…; (1), (2)…)."""
    brackets = [(m.start(), m.end()) for m in re.finditer(r"\[[^\]]*\]", text)]
    refs = [(m.start(), m.end()) for m in re.finditer(r"(?:\b|(?<=[a-z]))(?:Il|Od)\.\s*\d+\.\d+", text)]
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


def cunliffe_refs(text, senses=None):
    """(start, end, work abbr, book, line) for each reference in `text`; bare line numbers take the last book named."""
    marks = {s[0] for s in (cunliffe_senses(text) if senses is None else senses)}
    out, ctx = [], None
    for m in _REF.finditer(text):
        if m.group(1):
            ctx = (m.group(1) + ".", int(m.group(2)))
            out.append((m.start(), m.end(), ctx[0], ctx[1], int(m.group(3))))
        elif ctx and m.start(4) not in marks:
            out.append((m.start(), m.end(), ctx[0], ctx[1], int(m.group(4))))
    return out


def cunliffe_hits(text, senses, pred):
    """Positions of the references in `text` that the predicate accepts."""
    return [r[0] for r in cunliffe_refs(text, senses) if pred(*r[2:])]


def show_cunliffe(e, pred, short, section=None):
    """Print an entry: the head, then each numbered sense, marking the sense that cites the passage.
    section: a lettered section to print alone (εἴδω C, for οἶδα). In --short, each part is cut to its gloss
    (at a word, never inside one), the citing part keeps the words that quote the passage, and no part is longer
    than it is in the full output."""
    text = e["definition"]
    title = e["headword"]
    senses = cunliffe_senses(text)
    if section:  # the section's forms, then its sense group "In forms (C)"
        secs = section_groups(text)
        a, b, g0, g1 = secs[section]
        text = text[a:b] + " " + text[g0:g1]
        title = f"{e['headword']}, section {section} only (sections {', '.join(secs)}; the passage or form is in {section})"
        senses = cunliffe_senses(text)
    refs = cunliffe_refs(text, senses)
    hits = [r for r in refs if pred and pred(*r[2:])]
    by_urn = pred and any(pred(*_urn(c["data"]["urn"])) for c in e["citations"] if _urn(c["data"]["urn"]))
    print(f"Cunliffe ({e['vol']}): {title}")
    bounds = [(0, 0, "head")] + senses
    cited = {}
    for h in hits:
        cited.setdefault(max(i for i, s in enumerate(bounds) if s[0] <= h[0]), h)
    located = bool(cited)
    if pred and not cited and by_urn and len(senses) <= 1 and not section:
        cited[len(bounds) - 1] = None  # one sense, or none numbered: that sense is the one the passage is cited for (ὄχα)
    for i, (at, end, lab) in enumerate(bounds):
        stop = bounds[i + 1][0] if i + 1 < len(bounds) else len(text)
        body = text[end:stop].strip()
        if not body:
            continue
        tag = MARK if i in cited else ""
        if short:
            raw = text[end:stop]
            body = _short_part(body, end + len(raw) - len(raw.lstrip()), cited.get(i), numbered=bool(senses) or i > 0,
                               head=(i == 0 and bool(senses)))
        print(f"  {lab + ' ' if lab != 'head' else ''}{body}{tag}")
    if pred and not located:
        if cited:
            print("  (cites this passage: Cunliffe gives the reference without a sense mark; the entry has one sense)")
        else:
            print("  (cites this passage, but its sense was not located)" if by_urn else "  (does not cite this passage)")


def section_groups(text):
    """The lettered sections whose senses Cunliffe groups as "In forms (X)": {letter: (forms start, forms end,
    group start, group end)}. Other lettered entries (ἀραρίσκω A trans., B intrans.) are printed whole."""
    secs, senses = cunliffe_sections(text), cunliffe_senses(text)
    tops = [s for s in senses if "." not in s[2]]
    out = {}
    for i, s in enumerate(tops):
        m = re.match(r"\s*In forms \(([A-H])\)", text[s[1]:s[1] + 30])
        if m and m.group(1) in secs:
            out[m.group(1)] = secs[m.group(1)] + (s[0], tops[i + 1][0] if i + 1 < len(tops) else len(text))
    return out


def pick_section(e, pred, forms):
    """For an entry in lettered sections (εἴδω A, B, C), the one section that cites the passage, or failing that
    the one that lists the form; None to print the whole entry."""
    secs = {l: (a, b) for l, (a, b, _, _) in section_groups(e["definition"]).items()}
    if not secs:
        return None
    for test in ((lambda t: pred and any(pred(*r[2:]) for r in cunliffe_refs(t))), (lambda t: forms and forms & listed_forms(t))):
        found = [l for l, (a, b) in secs.items() if test(e["definition"][a:b])]
        if len(found) == 1:
            return found[0]
    return None


def _clip(s, room):
    """s cut to at most `room` characters at a space, with "…"; never inside a word."""
    s = s.strip()
    if len(s) <= room:
        return s
    cut = s.rfind(" ", 0, room)
    return s[: cut if cut > room // 2 else room].rstrip(" ,;:") + " …"


_QSTART = re.compile(r"(?:[:;]|(?<=[\d)])\.|(?<=[a-z]{4})\.)\s")


def _short_part(body, offset, hit, numbered, head):
    """The --short form of one part of a Cunliffe entry (see show_cunliffe). offset: where body starts in the text,
    for the hit's position; hit: the (start, end, …) reference that cites the passage, or None."""
    if len(body) <= 200 and not (numbered and not hit):
        return body
    if head:  # the head of an entry with numbered senses: the headword and its first forms
        out = _heading(body, 100)
    elif numbered:  # a numbered sense: its gloss
        out = _heading(body, 140)
    else:  # an entry with no numbered senses: the forms, then the gloss (χώομαι: "(περι-) To be angry")
        g = _gloss_at(body)
        out = (_heading(body[:g], 100).rstrip(" …") + " … " if g else "") + _heading(body[g:], 160)
    if hit:
        h0, h1 = hit[0] - offset, hit[1] - offset
        starts = [m.end() for m in _QSTART.finditer(body, 0, h0)]
        lead = body[starts[-1] if starts else 0:h0].strip()
        if len(lead) > 120:
            lead = "… " + lead[-120:].split(" ", 1)[-1]
        if lead.strip("… ") and lead.strip("… ") in out:
            lead = ""
        out = out.rstrip(" …") + " … " + (lead + " " if lead else "") + body[h0:h1]
    return out if len(out) < len(body) else body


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
# ... or one that names a lettered section of its headword ("οἶδα pf. εἴδω C.")
_FORMREF = re.compile(r"\b(?:pf|plupf|aor|fut|impf|pres|pple|infin|subj|opt|imp|mid|pass)\.\s+([\u0370-\u03ff\u1f00-\u1fff]+)(\d?)(?:\s+([A-H]))?\.?$")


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
    sec = m.group(3) if m.re is _FORMREF else None
    out = []
    for k in by_bare.get(bare(u2b(m.group(1))), []):
        for t in cidx[k]:
            hw = t["headword"].lstrip("†").rstrip(".")
            if _acute(hw) == word and (not num or hw.endswith(num)) and t is not e:
                out.append((k, t, sec if sec in section_groups(t["definition"]) else None))
    return out


_SECTION = re.compile(r"(?:^|(?<=\s))([A-H])\s+(?=[A-Z0-9\u0370-\u03ff\u1f00-\u1fff(†])")


def cunliffe_sections(text):
    """{letter: (start, end)} of the lettered sections A, B, C… of a long entry (εἴδω: A aor., B mid., C pf. οἶδα).
    These are sections of forms; they end where the numbered senses begin, which Cunliffe then groups
    "I In forms (A)", "II In forms (B)"…; show_cunliffe joins each section to its group."""
    marks, want = [], "A"
    first = cunliffe_senses(text)
    stop = first[0][0] if first else len(text)
    for m in _SECTION.finditer(text, 0, stop):
        if m.group(1) == want:
            marks.append((want, m.start(1)))
            want = chr(ord(want) + 1)
    return {l: (at, marks[i + 1][1] if i + 1 < len(marks) else stop) for i, (l, at) in enumerate(marks)} if len(marks) > 1 else {}


def _urn(u):
    m = re.search(r"tlg0012\.tlg00([12])\.[^:]+:(\d+)\.(\d+)", u)
    return (("Il.", "Od.")[int(m.group(1)) - 1], int(m.group(2)), int(m.group(3))) if m else None


def _heading(body, room=140):
    """A sense's gloss: its text up to the first quotation or reference, cut at a word."""
    cut = re.search(r"\s:\s|:\s|(?:\b|(?<=[a-z]))(?:Il|Od)\.\s*\d", body)
    h = body[: cut.start()] if cut else body
    return _clip(h, room).rstrip(" ,;")


# ---------- Autenrieth ----------
_GBOOK = "abgdezhqiklmncoprstufxyw"


def _autenrieth_entries():
    """(key, body, names) for each Autenrieth entry in file order (used only when the cache is built).
    names: bare keys, and "=" + accented headword for an exact match."""
    need(AUT)
    t = open(AUT, encoding="utf-8").read()
    for m in re.finditer(r'<entryFree[^>]*key="([^"]*)"[^>]*>(.*?)</entryFree>', t, re.S):
        key, body = m.group(1), m.group(2)
        names = {bare(key)}
        o = re.search(r"<orth[^>]*>(.*?)</orth>", body, re.S)
        if o:
            names |= {bare(x.strip()) for x in o.group(1).split(",") if x.strip()}
        names |= {"=" + nm for nm in {key.rstrip("0123456789")} | ({o.group(1).split(",")[0].strip()} if o else set())}
        yield key, body, names


class _Aut:
    """Autenrieth by name (bare key, or "=" + headword): .get(name) -> [(key, body)] in file order."""

    def __init__(self, db):
        self.db = db

    def get(self, nm, default=()):
        return [(k, b) for k, b in self.db.execute(
            "SELECT e.key, e.body FROM aut_name n JOIN aut e ON e.id=n.id WHERE n.name=? ORDER BY e.id", (nm,))] or list(default)

    def __contains__(self, nm):
        return self.db.execute("SELECT 1 FROM aut_name WHERE name=? LIMIT 1", (nm,)).fetchone() is not None


def autenrieth_index():
    if "aut" not in _MEMO:
        _MEMO["aut"] = _Aut(cache())
    return _MEMO["aut"]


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
        return _b2u_entities(re.sub(r"<[^>]+>", "", s))

    body = re.sub(r"<bibl([^>]*)>(.*?)</bibl>", bibl, body, flags=re.S)
    body = re.sub(r'<(orth|foreign)[^>]*lang="greek"[^>]*>(.*?)</\1>', greek, body, flags=re.S)
    body = html.unescape(re.sub(r"<[^>]+>", "", body))
    return re.sub(r"\s+", " ", body).strip(), bool(found)


def _b2u_entities(s):
    """b2u for Beta Code that carries XML entities (χαζώμε&lpar;s&rpar;q): each entity decoded, not read as letters."""
    ents = []

    def hold(m):
        if m.group(0) in ("&lpar;", "&rpar;"):
            return _PAREN[m.group(0) == "&rpar;"]
        ents.append(html.unescape(m.group(0)))
        return chr(0xE100 + len(ents) - 1)
    out = b2u(re.sub(r"&[a-z]+;", hold, s))
    out = out.replace(_PAREN[0], "(").replace(_PAREN[1], ")")
    return re.sub("[\ue100-\ue1ff]", lambda m: ents[ord(m.group(0)) - 0xE100], out)


def show_autenrieth(key, body, pred, short):
    text, hit = aut_text(body, pred)
    print(f"Autenrieth: {b2u(key.rstrip('0123456789'))}{MARK if hit else ''}")
    plain = text.replace(" «HERE»", "")
    if short and len(plain) <= 300:  # short enough to print whole
        print("  " + text.replace(" «HERE»", " [<-- this passage]"))
    elif short:
        head = _clip(plain, 200)
        print("  " + head)
        for m in re.finditer("«HERE»", text):  # the words that quote the passage, from the last ; or :
            st = max(text.rfind(";", 0, m.start()), text.rfind(":", 0, m.start())) + 1
            x = text[st: m.start()].strip()
            if len(x) > 160:
                x = "… " + x[-160:].split(" ", 1)[-1]
            print("  … " + x.replace(" «HERE»", "") + MARK)
    else:
        print("  " + text.replace(" «HERE»", " [<-- this passage]"))
    if pred and not hit:
        print("  (does not cite this passage)")


# ---------- LSJ ----------
class _Lsj:
    """LSJ by key: .get(key) -> [[offset, length]] into grc.lsj.xml; key in lidx; .keys_with_bare(bares)."""

    def __init__(self, db):
        self.db = db

    def get(self, k, default=()):
        return [[o, n] for o, n in self.db.execute("SELECT off, len FROM lsj WHERE key=? ORDER BY off", (k,))] or list(default)

    def __contains__(self, k):
        return self.db.execute("SELECT 1 FROM lsj WHERE key=? LIMIT 1", (k,)).fetchone() is not None

    def keys_with_bare(self, bares):
        bares = list(bares)
        q = f"SELECT key FROM lsj WHERE bare IN ({','.join('?' * len(bares))}) GROUP BY key ORDER BY MIN(off)"
        return [k for (k,) in self.db.execute(q, bares)] if bares else []


def _lsj_offsets():
    """(key, offset, length) of each LSJ entry (used only when the cache is built)."""
    need(LSJ)
    off = 0
    with open(LSJ, "rb") as f:
        for line in f:
            m = re.match(rb'<div2 [^>]*key="([^"]*)"', line)
            if m:
                yield m.group(1).decode(), off, len(line)
            off += len(line)


def lsj_index():
    if "lsj" not in _MEMO:
        _MEMO["lsj"] = _Lsj(cache())
    return _MEMO["lsj"]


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
    print("  " + (_clip(_heading(t, 10 ** 6), 160) if short else t))
    any_hit, skipped = False, 0
    for i, s in enumerate(senses):
        n = re.match(r'<sense[^>]*\bn="([^"]*)"', s)
        lvl = re.match(r'<sense[^>]*\blevel="(\d)"', s)
        ind = "  " * (int(lvl.group(1)) if lvl else 1)
        body = lsj_plain(s)
        h = hit(s)
        any_hit |= h
        if short:  # a sense's gloss only; the citing sense keeps the words that quote the passage; at most 12 others
            if not h and i >= 12:
                skipped += 1
                continue
            full = body
            body = _lsj_heading(body, 90)
            if h:
                q = _lsj_quote(s, pred)
                if q and q not in body:
                    body = body.rstrip(" …") + " … " + q
            body = body if len(body) < len(full) else full
        print(f"{ind}{(n.group(1) + ' ') if n and n.group(1) else ''}{body}{MARK if h else ''}")
    if skipped:
        print(f"  (… {skipped} more senses; without --short they are printed)")
    if pred and not any_hit:
        print("  (does not cite this passage)")


def _lsj_heading(body, room=120):
    cut = re.search(r",\s*(?:[A-Z][a-z]*\.?\s*)?(?:Il|Od|Hes|Pi|A|S|E|Ar|Hdt|Th|Pl|X)\.?\s*\d", body)
    h = body[: cut.start()] if cut else body
    return _clip(h, room)


def _lsj_quote(raw, pred):
    """In an LSJ sense, the words before the reference that cites the passage (as far back as the last ; or :)."""
    for m in re.finditer(r'<bibl n="Perseus:abo:tlg,0012,(00[12]):(\d+):(\d+)"[^>]*>(.*?)</bibl>', raw):
        if pred and pred("Il." if m.group(1) == "001" else "Od.", int(m.group(2)), int(m.group(3))):
            before = lsj_plain(raw[: m.start()])
            st = max(before.rfind(";"), before.rfind(":")) + 1
            x = before[st:].strip()
            if len(x) > 80:
                x = "… " + x[-80:].split(" ", 1)[-1]
            return (x + " " + lsj_plain(m.group(4))).strip()
    return ""


# ---------- Cunliffe candidates beyond the parse table's keys ----------
_GREEKWORD = re.compile(r"[\u0370-\u03ff\u1f00-\u1fff]+$")
_VERB_ENTRY = re.compile(r"\b(?:aor|fut|pf|plupf|impf|infin|pple|pres|subj|opt)\.|\biterative\b|\bTo [a-z]", re.I)
_VERB_PARSE = re.compile(r"\b(?:ind|subj|opt|imperat|inf|part)\b")


def ungreek(w):
    """Unicode Greek without accents or breathings, lower case, final sigma as sigma."""
    d = "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c))
    return d.lower().replace("ς", "σ")


ARTICLES = {"ὁ", "ἡ", "τό", "τά", "οἱ", "αἱ", "τώ"}


# Grammatical labels after which Cunliffe lists a word's forms ("3 sing. impf. ἤϊε", "Dat. σφωΐν", "Also χερείων").
_LABEL = re.compile(r"(?:\d|sing|pl|dual|du|pple|pples|aor|impf|fut|pf|plupf|pres|infin|subj|opt|imp|mid|pass|fem|masc|"
                    r"neut|nom|acc|gen|genit|dat|voc|comp|superl|iterative|contr|also|augment|redup|imper)\.?$", re.I)  # "in mid., οὔ πώ σφιν": a phrase, not a form


def listed_forms(text):
    """The Greek words an entry lists as its own forms: those after a grammatical label, through a run of Greek words,
    commas, "or" and bracketed digammas, up to the next reference, colon or English word (not a quotation)."""
    out, on = set(), False
    for w in text.split():
        core = w.strip(".,;()[]")
        if _LABEL.match(w):
            on = True
        elif on and core and _GREEKWORD.match(core.strip("ʼ’'")):
            out.add(norm_acc(core))
        elif on and (w in ("or", "and", ",") or w.startswith("(ϝ") or w.startswith("-")):
            continue
        else:
            on = False
    return out


def entry_lists(e, forms):
    """The entry lists one of `forms` (as norm_acc gives them, accents kept) as its own form. (Its headword is
    heads_form's test: spelt alike without accents is not enough, χειρῶν is not χείρων.)"""
    forms = {f for f in forms if len(ungreek(f)) >= 3}  # not ὅ, τά: ὅς lists ὅ as its neuter, but ὅ γε is ὁ
    return bool(forms & listed_forms(e["definition"]))


_ENDINGS = sorted("ομενος ομενη ομενον ονται ωνται εσθαι ασθαι οντο ομαι εται ετο σιν σι οισι εσσι ων ον ος ου οι αι ας ης ες εν η α ε ω ι ν σ".replace("ς", "σ").split(), key=len, reverse=True)
_PREVERBS = sorted("αμφι αντι απο απ δια εισ εκ εξ εν επι επ κατα κατ μετα μετ παρα παρ περι προσ προ συν συμ υπερ υπο υπ ανα αν".split(), key=len, reverse=True)


def stems_of(w):
    """Rough stems of a bare unaccented word (ungreek): its ending taken off, and the same again without a preverb.
    For matching a form with a headword of the same stem among the few entries that cite one passage."""
    def stem(x):
        for e in _ENDINGS:
            if x.endswith(e) and len(x) - len(e) >= 2:
                return x[: -len(e)]
        return x
    out = [stem(w)]
    for p in _PREVERBS:
        if w.startswith(p) and len(w) - len(p) >= 3:
            out.append(stem(w[len(p):]))
            break
    return [x for x in out if len(x) >= 2]


def same_stem(a, b):
    """Two rough stems agree: equal; one of three letters or more begins the other; or they share their first four
    letters (επιλανθαν, επιληθ)."""
    if a == b:
        return True
    return (min(len(a), len(b)) >= 3 and (a.startswith(b) or b.startswith(a))) or (len(a) >= 4 and len(b) >= 4 and a[:4] == b[:4])


def alias_of(e):
    """The bare key an entry gives as a second headword ("δύνω δύω 3 sing. …", "ἐΰ εὖ"), or None.
    Only a Greek word straight after the headword, of two letters or more and not an article (ἡ, τό: "ἄκοιτις ἡ"),
    with no comma after it (that is a genitive: "ἅλς ἁλός, ἡ"), in a full entry, not a one-line form note."""
    words = e["definition"].split()
    w = words[1] if len(words) > 2 else ""
    if _GREEKWORD.match(w) and len(ungreek(w)) >= 2 and w not in ARTICLES and len(e["definition"]) >= 200:  # not a form note ("εἶς εἰς 2 sing. …")
        return bare(u2b(w))
    return None


def cunliffe_aliases(b):
    """Cunliffe keys whose entry gives bare key b as a second headword (from the cache)."""
    return sorted({k for (k,) in cache().execute("SELECT key FROM cun_alias WHERE bare=?", (b,))})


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
    """Beta Code keys of the epic or Ionic spellings an LSJ entry's head names (Παιάν "Ep. Παιήων"; ἔρομαι "Ion. and Ep. εἴρομαι")."""
    out = []
    for k in keys:
        for raw in lsj_entry(lidx, k):
            head = lsj_plain(re.split(r"(?=<sense )", raw)[0])[:400]
            out += [u2b(w) for w in _EPIC.findall(head)]
    return list(dict.fromkeys(out))


def epic_keys(lidx, keys, by_bare):
    """Cunliffe keys spelt as the epic or Ionic form LSJ names, accents included (εἰκός "Ion. οἰκός" is not οἶκος)."""
    return [k for w in lsj_epic(lidx, keys) for k in by_bare.get(bare(w), []) if k.rstrip("0123456789") == w]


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
            found = epic_keys(lidx, x["lsj"] or [lem], by_bare)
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
def lookup(cands, surface_keys, passage, short, verbal=None, form=None, fallback=(), near=(), forms=(), lemmas=(), trusted=True):
    """cands: Cunliffe/LSJ/Autenrieth keys from the parse; surface_keys: keys of the form itself.
    verbal: True when every analysis is a verb form, False when none is; form: the surface form (Unicode).
    These rank the Cunliffe entries, best first; no entry is left out. fallback: Cunliffe keys (or a function giving them) to try when nothing else is found; near: bare keys whose
    one-letter neighbours are tried after that. forms: the token's form(s) as ungreek gives them, elision restored;
    lemmas: the parse's lemmas (Unicode); trusted: the parse table names Cunliffe keys of its own. When it does not,
    and no entry found from its lemmas cites the passage or lists the form,
    Cunliffe is searched for entries that list the form and for entries that cite the passage under a headword of the
    same stem (κτερέων -> κτέρας, φηρσίν -> φῆρες, ἐπελήθετο -> ἐπιλήθω)."""
    pred = cites_here(*passage) if passage else None
    cidx, aidx, lidx = cunliffe_index(), autenrieth_index(), lsj_index()
    by_bare = cunliffe_by_bare()
    c_keys = list(dict.fromkeys(cands["cunliffe"]))
    parse_keys = set(c_keys)
    c_keys += [k for c in list(c_keys) for k in cunliffe_aliases(bare(c)) if k not in c_keys]
    c_keys = list(dict.fromkeys(c_keys))
    extra_c = [k for k in cidx.keys_with_bare(surface_keys) if k not in c_keys]
    why = {k: "(headword matching the surface form)" for k in extra_c}
    entries = [(k, e) for k in c_keys + extra_c for e in cidx.get(k, [])]
    print("--- Cunliffe")
    forms = set(forms)
    if forms and not trusted and not any(entry_cites(e, pred) or entry_lists(e, forms) for _, e in entries):
        have = {id(e) for _, e in entries}
        for e in cidx.listing(forms):
            if id(e) not in have:
                have.add(id(e))
                entries.append((e["key"], e))
                why.setdefault(e["key"], f"(an entry that lists the form {form} among its own)")
        if pred:
            stems = {st for w in {ungreek(f) for f in forms} | {ungreek(l) for l in lemmas} for st in stems_of(w)}
            for e in cidx.citing(*passage):
                if id(e) not in have and \
                        any(same_stem(a, b) for a in stems for b in stems_of(ungreek(_acute(e["headword"]).rstrip("-")))):
                    have.add(id(e))
                    entries.append((e["key"], e))
                    why.setdefault(e["key"], "(an entry that cites this passage under a headword of the same stem)")
    if not entries:  # last resort, for an elided form: an entry that names it restored in its head (πρόφρασσα under πρόφρων)
        want = {ungreek(b2u(v)) for v in surface_keys if v[-1] in "aeoi" and v[:-1] in surface_keys and len(v) >= 5}  # elided forms only (not κε -> κεν)
        for e in cidx._ids(i for w in want for (i,) in cidx.db.execute("SELECT id FROM cun_head WHERE word=?", (w,))):
            entries.append((e["key"], e))
            why[e["key"]] = "(an entry that names the surface form in its head)"
    if not entries:  # the headword route: the parse table's keys for a headword, or LSJ's epic spelling
        for k in dict.fromkeys(fallback() if callable(fallback) else fallback):
            for e in cidx.get(k, []):
                entries.append((k, e))
                why[k] = "(found from the headword: the reader's parse table, the other voice, or LSJ's epic spelling)"
    if not entries:
        for k in dict.fromkeys(k for w in near for k in near_keys(w, by_bare)):
            for e in cidx[k]:
                entries.append((k, e))
                why[k] = "(a guess: no entry found for the word itself; this headword is spelt one letter differently)"

    def rank(item):
        n, (k, e) = item
        mismatch = verbal is True and not is_verb_entry(e)  # a verb form: entries that read as verbs first
        return (not entry_cites(e, pred), is_stub(e), not heads_form(e, form), not (forms and entry_lists(e, forms)), mismatch,
                e["headword"].endswith("-") and not (form or "").endswith("-"), n)
    ranked = sorted(enumerate(entries), key=rank)
    entries = [x for _, x in ranked]
    demoted = {id(e) for (n, (k, e)) in ranked if rank((n, (k, e)))[2]}
    if len(entries) > 1:
        print("candidates, best first: " + ", ".join(
            e["headword"] + (" (cites this passage)" if entry_cites(e, pred) else "") for _, e in entries))
    only_stubs = all(is_stub(e) or (len(e["definition"].strip()) <= 80 and _FORMREF.search(e["definition"].strip())) for _, e in entries)
    shown, seen = 0, {id(e) for _, e in entries}
    # for Autenrieth and LSJ, in a token's lookup: the headwords Cunliffe gave that the parse did not (ἐπέρριψαν ->
    # ἐπιρρίπτω; ἀποαίρεο, a "See" stub, -> ἀφαιρέω), as Cunliffe spells them
    via_c = [k for k, e in entries[:2] if k in why and k not in parse_keys] if forms else []
    for k, e in entries:
        if k in why:
            print(why[k])
        show_cunliffe(e, pred, short, section=pick_section(e, pred, forms))
        shown += 1
        if id(e) in demoted and not (k in parse_keys and only_stubs):
            continue  # but when the parse finds only stubs, they are followed (ἐΐκτην: "ἔοικα pf. εἴκω1.")
        for tk, t, sec in see_target(e, cidx, by_bare):
            if id(t) not in seen:
                seen.add(id(t))
                print(f"(followed from {e['headword']}: {e['definition'].strip()})")
                show_cunliffe(t, pred, short, section=sec)
                if forms and tk not in parse_keys:
                    via_c.append(tk)
    if not shown:
        print("Cunliffe: no entry for " + (", ".join(b2u(k) for k in c_keys) or "this word"))
    print("--- Autenrieth")
    keys = list(dict.fromkeys(k.rstrip("0123456789") for k in cands["cunliffe"] + cands["lemma"] + cands["lsj"] + via_c))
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
    extra_l = [k for k in lidx.keys_with_bare(restored) if k not in l_keys]
    lsj_bare = {bare(k).rstrip("'") for k in l_keys + extra_l}
    from_c = [k for k in dict.fromkeys(via_c) if k in lidx and bare(k) not in lsj_bare]
    shown = 0
    got = [(k, raw) for k in l_keys + extra_l + from_c for raw in lsj_entry(lidx, k)]
    if passage:  # an entry that cites the passage first
        pat = 'n="Perseus:abo:tlg,0012,%s:%d:%d"' % (("001", "002")[passage[0] == "Od."], passage[1], passage[2])
        got.sort(key=lambda x: pat not in x[1])
    for k, raw in got:
        if k in from_c:
            print("(the headword Cunliffe gives)")
        elif k in extra_l:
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
PHRASE = re.compile(r"\d+\.\d+\.\d+(?:\+\d+\.\d+\.\d+)+$")  # 1.73.2+1.73.3: a phrase of tokens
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
        if is_cut(x) and PHRASE.match(y):
            return "phrase", x, y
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
    if mode == "phrase":
        return phrase(x, y.split("+"), short)
    if mode == "token":
        a = [x, y]
        work, book, line, surface, key = token(*a)
        an = analyses(work, key, surface)
        print(f"=== {a[0]} {a[1]} {surface}  ({WORKS[work][1]} {book}.{line})  key {key}")
        cidx, by_bare, lidx = cunliffe_index(), cunliffe_by_bare(), lsj_index()
        passage = (WORKS[work][1], book, line)
        forms = token_forms(surface)
        an = rank_analyses(an, passage, forms, cidx, by_bare, lidx)
        for x in an:
            print(f"parse: {b2u(x['lemma'].rstrip('0123456789'))} — {x['parse']}; {parse_gloss(x, lidx)}")
        if not an:
            print("parse: none in the reader's table; looking up the form itself")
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
        lookup(cands, surf, passage, short, verbal=kinds.pop() if len(kinds) == 1 else None,
               form=surface, fallback=fallback, near=[bare(k) for k in cands["lemma"]],
               forms=forms, lemmas=[b2u(l) for l in cands["lemma"]], trusted=any(x["cunliffe"] for x in an))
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


def norm_acc(w):
    """A Greek word for comparing forms: lower case, grave as acute, no diaeresis (ἐϊκυῖα = ἐικυῖα), no elision mark;
    accents and breathings kept (ὁ is not ὅ)."""
    d = unicodedata.normalize("NFD", w.lower()).replace("\u0300", "\u0301").replace("\u0308", "")
    return unicodedata.normalize("NFC", d).strip(".,;:()[]ʼ’'᾽")


def phrase(cut, tids, short):
    """A phrase of tokens (ἐὺ φρονέων, 1.73.2+1.73.3): Cunliffe's entry for the words written as one (ἐϋφρονέων), and
    each place an entry for one of the words quotes them together; then each token's own lookup."""
    words = [token(cut, t) for t in tids]
    if len({(w[1], w[2]) for w in words}) > 1:
        sys.exit(f"lex.py: a phrase is tokens of one line ({'+'.join(tids)})\n{USAGE}")
    work, book, line = words[0][:3]
    pred = cites_here(WORKS[work][1], book, line)
    forms = [{ungreek(f) for f in token_forms(w[3])} for w in words]
    print(f"=== {cut} {'+'.join(tids)} {' '.join(w[3] for w in words)}  ({WORKS[work][1]} {book}.{line})")
    print("--- the phrase in Cunliffe")
    cidx, found = cunliffe_index(), 0
    joined = "".join(ungreek(w[3]).strip("ʼ’'") for w in words)
    for k, keys in cunliffe_by_bare().items():
        if ungreek(b2u(k)) == joined:
            for e in [e for kk in keys for e in cidx.get(kk)]:
                print("(the words written as one)")
                show_cunliffe(e, pred, short)
                found += 1
    seen = set()
    for w in words:  # the entries of each word that quote the words together
        for e in _phrase_entries(work, w):
            if id(e) in seen:
                continue
            seen.add(id(e))
            d = e["definition"]
            for at in _together(d, forms):
                lab = [x[2] for x in cunliffe_senses(d) if x[0] <= at]
                st = max(d.rfind(". ", 0, at), d.rfind(": ", 0, at), 0)
                en = min([x for x in (d.find(". ", at), d.find(": ", at)) if x > 0] + [at + 160])
                print(f"Cunliffe ({e['vol']}): {e['headword']}{', sense ' + lab[-1] if lab else ''}: "
                      f"{_clip(d[st:en + 1].lstrip('.: '), 200)}")
                found += 1
    if not found:
        print("(no Cunliffe entry writes the words as one or quotes them together)")
    for t in tids:
        print()
        main([cut, t] + (["--short"] if short else []))


def _phrase_entries(work, w):
    """The Cunliffe entries the parse table gives for one token of a phrase (its keys, aliases and lemmas)."""
    cidx, by_bare = cunliffe_index(), cunliffe_by_bare()
    keys = cunliffe_keys(analyses(work, w[4], w[3]), cidx, by_bare)
    keys += [k for c in list(keys) for k in cunliffe_aliases(bare(c))]
    keys += by_bare.get(bare(w[4]).rstrip("'"), [])
    return [e for k in dict.fromkeys(keys) for e in cidx.get(k)]


def _together(text, forms):
    """Positions in `text` where the phrase's words stand next to each other, in order."""
    ws = [(m.start(), ungreek(m.group(0))) for m in re.finditer(r"[\u0370-\u03ff\u1f00-\u1fff\u0300-\u036fʼ’']+", text)]
    return [ws[i][0] for i in range(len(ws) - len(forms) + 1)
            if all(ws[i + j][1].strip("ʼ’'") in {f.strip("ʼ’'") for f in forms[j]} for j in range(len(forms)))]


def token_forms(surface):
    """The token's form (norm_acc), and for an elided form each vowel restored (ἤϊʼ -> ἤια, ἤιε, ἤιο, ἤιι)."""
    f = norm_acc(surface)
    out = {f}
    if surface.rstrip()[-1:] in "ʼ’'᾽" and len(ungreek(f)) >= 2:
        out |= {f + v for v in "αεοι"}
    return out


def rank_analyses(an, passage, forms, cidx, by_bare, lidx):
    """The parse's analyses, best first: one whose Cunliffe entry quotes the form at a reference to this passage, then
    one whose Cunliffe entry lists the form, then one whose LSJ entry quotes the form at a reference to the passage;
    else the table's order (ἄρσαντες: ἀραρίσκω before ἄρδω). A reference alone is not enough: an entry may cite the
    line for another of its words (ὁ cites Il. 1.72 for τήν, not for οἱ)."""
    pred = cites_here(*passage)
    bibl = re.compile(r'<bibl n="Perseus:abo:tlg,0012,%s:%d:%d"' % (("001", "002")[passage[0] == "Od."], passage[1], passage[2]))

    bare_forms = {ungreek(f) for f in forms}

    def quoted(before):  # the form is among the words just before a reference to the passage
        return bool(bare_forms & {ungreek(w.strip(".,;:()[]ʼ’'")) for w in before.split()})

    def score(x):
        es = [e for k in cunliffe_keys([x], cidx, by_bare) for e in cidx.get(k, [])]
        c_hit = any(quoted(e["definition"][max(0, r[0] - 100):r[0]]) for e in es for r in cunliffe_refs(e["definition"]) if pred(*r[2:]))
        l_hit = any(quoted(lsj_plain(raw[max(0, m.start() - 400):m.start()])[-100:])
                    for k in x["lsj"] for raw in lsj_entry(lidx, k) for m in bibl.finditer(raw))
        return (not c_hit, not any(entry_lists(e, forms) for e in es), not l_hit)
    return sorted(an, key=score) if len(an) > 1 else an


def parse_gloss(x, lidx):
    """The parse table's gloss, withheld when LSJ gives it only after all its Homeric citations: the table takes LSJ's
    first italic, which for some epithets is a later use (ἑκατηβελέτης "six", ἑκάεργος "nine": Pythagorean names)."""
    g = x["gloss"].strip()
    for k in x["lsj"][:1]:
        for raw in lsj_entry(lidx, k)[:1]:
            m = re.search(r"<i>\s*" + re.escape(g.rstrip(",;.")) + r"[\s,;.]*</i>", raw) if g else None
            homer = [h.start() for h in re.finditer(r'n="Perseus:abo:tlg,0012,', raw)]
            if m and homer and m.start() > homer[-1]:
                return f'gloss withheld (the table\'s "{g}" is LSJ\'s post-Homeric use)'
    return g


def headword_fallback(k):
    """Cunliffe keys for a headword Cunliffe does not have as typed: the reader's parse table read with the
    headword as a form (ἤ -> ἦ, ἠέ), the same spelling without accents, the other voice (ἀνέζω -> ἀνέζομαι),
    and the epic spelling LSJ names."""
    cidx, lidx = cunliffe_index(), lsj_index()
    if k in cidx:
        return []
    by_bare = cunliffe_by_bare()
    an = []
    for work in WORKS:
        f = REFS / f"reader/{WORKS[work][0]}-analyses.json"
        if f.is_file():
            an += analyses(work, k, b2u(k))
    keys = cunliffe_keys(an, cidx, by_bare, lidx) + by_bare.get(bare(k), []) + by_bare.get(bare(k).replace("+", ""), [])
    keys += [c for b in other_voice(bare(k)) for c in by_bare.get(b, [])]  # ἀνέζω -> ἀνέζομαι
    keys += epic_keys(lidx, [x for x in (k, k + "1", k + "2") if x in lidx], by_bare)
    return list(dict.fromkeys(keys))


if __name__ == "__main__":
    main(sys.argv[1:])
