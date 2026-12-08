"""Greek editions beside the main text (docs/greek-editions-plan.md).

A work's manifest may declare ``greek_editions``, of two kinds:

- ``readings``: the main text with a committed set of readings applied: the
  edition's own line where it differs, the verses it adds, and lines it
  prints without the main text's brackets (Murray's Iliad on Allen's);
- ``text``: an edition read whole from a vendored TEI under sources/ (von der
  Mühll's Odyssey beside Murray's). Each line is the edition's own; a line is
  marked where its letters or word division differ from the main text's, and
  the edition's square brackets become bracketed lines (``whole_spine``).

Every edition keeps the vulgate numbering, so line n is line n in both texts;
nothing is renumbered and no concordance is needed.

The build uses this module three times:

- stage 1 (``write_spines``): after the main spine, writes each edition's
  spine to ``build/stage1/edition-<id>.json``;
- stage 3 (``tokenize_spines``) tokenizes those spines beside the main one,
  and stage 4 looks up their forms too, so ``analyses.json`` covers both texts;
- the ``edition`` stage (``emit``), after the apparatus steps, copies each
  finished book of the main text to ``<work>/ed/<id>/book-NN.json`` with the
  edition's Greek lines in place of the main text's, writes the edition's own
  scansion and ``edition.json``, and a Greek-only search index at
  ``<work>/ed/<id>/search/`` (the six Greek files stage 6 builds, counted by
  this edition's own scenes, added verses included).

Lemma pages, repetitions, the English indexes and the other indexes stay on
the main text.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import shutil
import unicodedata
from pathlib import Path

from lxml import etree

from .config import BUILD_DIR, REPO_ROOT, SOURCES_DIR, Manifest
from .stage1_perseus_greek import _line_text
from .stage1_tlg_iliad import correct_word

# The Iliad's main text (corpus/greek/Iliad.tsv) writes elision with ' and
# has no quotation marks; stage 1 makes it NFC, which turns its ano teleia
# (U+0387) and question mark (U+037E) into U+00B7 and U+003B. Murray's
# transcribed lines use ’ or ᾿ for elision and print quotation marks.
_ELISION_MARKS = "’᾿"
_LETTER = r"[^\W\d_]"


def normalize_line(text: str) -> str:
    """An edition line in the main text's encoding.

    Elision becomes '. Quotation marks are dropped, since the main text has
    none: “ ” ‘, and a ’ that does not follow a letter (it closes a
    quotation). Letters, accents and every other mark stay as printed. The
    result is NFC, as stage 1 makes the main text, so the ano teleia is
    U+00B7 and the question mark U+003B in both (NFC maps U+0387 and U+037E
    to them)."""
    s = unicodedata.normalize("NFC", text)
    s = s.replace("“", "").replace("”", "").replace("‘", "")
    # ’ or ᾿ after a letter (and its accents) elides the word; anywhere else
    # it closes a quotation.
    s = re.sub(rf"(?<={_LETTER})[{_ELISION_MARKS}]", "'", s)
    s = re.sub(r"(?<=[̀-ͯͅ])[’᾿]", "'", s)
    s = s.replace("’", "").replace("᾿", "'")
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s).strip())


def _letters(text: str) -> str:
    """Letters only: no spaces, elision marks, punctuation or diacritics."""
    s = unicodedata.normalize("NFD", text)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[\s'’᾿‘“”,.··;;:—\-]", "", s)
    return s.lower()


def difference(edition: str, reference: str) -> str:
    """"letters" when the two lines differ once spaces, elision marks,
    punctuation and diacritics are set aside (the English can differ there);
    else "division" (word division or elision only)."""
    return "letters" if _letters(edition) != _letters(reference) else "division"


def load_readings(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def declared(manifest: Manifest) -> list[dict]:
    return manifest.data.get("greek_editions") or []


def edition_spine(reference: dict, edition: dict, readings: list[dict]) -> dict:
    """The edition's spine: the reference spine with its readings applied.

    Fails, naming the line, when a reading's ``site`` text is not the main
    text's line, when an added verse's number is already taken, when the
    added verses are not the ones the manifest declares, or when a line to
    unbracket is not bracketed."""
    eid = edition["id"]
    spine = copy.deepcopy(reference)
    by_book = {seg["book"]: seg for seg in spine["segments"]}

    declared_adds = {(a["book"], n) for a in edition.get("adds") or [] for n in a["lines"]}
    found_adds = {(r["book"], r["line"]) for r in readings if r["kind"] == "murray-adds"}
    if declared_adds != found_adds:
        raise ValueError(f"{eid}: added verses {sorted(found_adds)} are not the declared {sorted(declared_adds)}")

    for r in readings:
        book, n, kind = r["book"], r["line"], r["kind"]
        seg = by_book.get(book)
        if seg is None:
            raise ValueError(f"{eid}: {book}.{n}: no such book")
        lines = {line["n"]: line for line in seg["lines"]}
        printed = unicodedata.normalize("NFC", r["murray"])
        for m in r.get("misprints") or []:
            printed = correct_word(printed, book, n, m["printed"], m["corrected"])
        text = normalize_line(printed)
        if kind == "words":
            line = lines.get(n)
            if line is None:
                raise ValueError(f"{eid}: {book}.{n}: no such line in the main text")
            if line["text"] != r["site"]:
                raise ValueError(f"{eid}: {book}.{n}: the main text now reads {line['text']!r}, "
                                 f"not {r['site']!r}; re-check the reading")
            if text == line["text"]:
                raise ValueError(f"{eid}: {book}.{n}: the reading is the main text's line")
            line["edition"] = {"reference": line["text"], "difference": difference(text, line["text"]),
                               **({"note": r["murray_footnote"]} if r.get("murray_footnote") else {})}
            line["text"] = text
        elif kind == "murray-adds":
            if n in lines:
                raise ValueError(f"{eid}: {book}.{n}: added verse, but the main text has that line")
            seg["lines"].append({"n": n, "text": text, "edition": {"difference": "added",
                                 **({"note": r["murray_footnote"]} if r.get("murray_footnote") else {})}})
        else:
            raise ValueError(f"{eid}: {book}.{n}: unknown reading kind {kind!r}")

    for u in edition.get("unbracket") or []:
        lines = {line["n"]: line for line in by_book[u["book"]]["lines"]}
        for n in u["lines"]:
            line = lines.get(n)
            if line is None or not line.get("bracketed"):
                raise ValueError(f"{eid}: {u['book']}.{n}: to unbracket, but not a bracketed line")
            if "edition" in line:
                # One mark per line: the reader and preflight have no way to
                # show a line that is both reworded and unbracketed.
                raise ValueError(f"{eid}: {u['book']}.{n}: both a reading and unbracketed")
            del line["bracketed"]
            line["edition"] = {"difference": "unbracketed"}

    for seg in spine["segments"]:
        seg["lines"].sort(key=lambda line: line["n"])
    spine["edition_id"] = eid
    return spine


# --- Editions read whole from a vendored TEI (`text`) -------------------------

# What may stand between a bracket and its line's edge: quotation marks
# (opening ’ and ", as the TLG writes them) and closing punctuation (5.84
# "[… λείβων].", 5.91 "[… θείω.]"").
_BEFORE_OPEN = set("\"“‘’'᾿ʼ«— ")
_AFTER_CLOSE = set("\"”’'᾿ʼ».,·;;:!— ")


def _unbracket(text: str, where: str) -> tuple[str, bool, bool]:
    """A line without its edition's square brackets, and whether one opens or
    closes on it. A bracket secludes whole lines: one inside the line (words
    secluded, not the verse) stops the build, since the reader can only mark
    a line."""
    opens = closes = False
    i = text.find("[")
    if i >= 0:
        if text.count("[") > 1 or not set(text[:i]) <= _BEFORE_OPEN:
            raise ValueError(f"{where}: '[' inside the line: {text!r}")
        opens = True
    j = text.rfind("]")
    if j >= 0:
        if text.count("]") > 1 or not set(text[j + 1:]) <= _AFTER_CLOSE or j < i:
            raise ValueError(f"{where}: ']' inside the line: {text!r}")
        closes = True
    out = text.replace("[", "").replace("]", "")
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", out).strip()), opens, closes


def read_whole_text(path: Path) -> dict[int, dict[int, dict]]:
    """A whole edition's verse lines, by book and vulgate number, as
    ``{"text", "bracketed"}``. Line numbers are the file's own ``n``, never
    renumbered; book titles are ``<head>`` and page breaks carry no text. A
    bracket that opens on one line and closes on a later one brackets every
    line between (10.368-372)."""
    tree = etree.parse(str(path))
    out: dict[int, dict[int, dict]] = {}
    for div in tree.iter("{*}div"):
        if (div.get("type") or "").lower() != "book":
            continue
        book = int(div.get("n"))
        if book in out:
            raise ValueError(f"{path.name}: book {book} twice")
        lines: dict[int, dict] = {}
        run_from = None
        for el in div.iter("{*}l"):
            # Bare text only: a verse line holds its words and page breaks,
            # never an apparatus (<app>, <rdg>, <note>) or other markup
            # whose words would run into the verse.
            inner = [c for c in el.iter() if c is not el and isinstance(c.tag, str)]
            if any(etree.QName(c).localname != "pb" or c.text or len(c) for c in inner):
                raise ValueError(f"{path.name}: {book}.{el.get('n')}: markup inside a verse line: "
                                 f"{sorted({etree.QName(c).localname for c in inner})}")
            n_attr = el.get("n") or ""
            if not n_attr.isdigit():
                raise ValueError(f"{path.name}: {book}: a verse line numbered {n_attr!r}")
            n = int(n_attr)
            if n in lines:
                raise ValueError(f"{path.name}: {book}.{n} twice")
            text, opens, closes = _unbracket(_line_text(el), f"{path.name}: {book}.{n}")
            if opens:
                if run_from is not None:
                    raise ValueError(f"{path.name}: {book}.{n}: a bracket opens inside the run from {run_from}")
                run_from = n
            bracketed = run_from is not None
            if closes:
                if run_from is None:
                    raise ValueError(f"{path.name}: {book}.{n}: a bracket closes that never opened")
                run_from = None
            if not text:
                raise ValueError(f"{path.name}: {book}.{n}: an empty line")
            lines[n] = {"text": text, "bracketed": bracketed}
        if run_from is not None:
            raise ValueError(f"{path.name}: {book}: the bracket opened at {run_from} never closes")
        out[book] = lines
    return out


def _close_quotes(text: str, elide: frozenset = frozenset()) -> str:
    """The line with each ‘ and the ’ that closes it made spaces (so the
    words they touch stay apart), nested quotations counted. A ’ with no ‘
    open before it stays: Murray's Perseus text elides with it once
    (γήρα’ ὕπο, 23.283). So does a ’ whose index is in `elide`."""
    out, depth = [], 0
    for i, ch in enumerate(text):
        if ch == "‘":
            depth += 1
            ch = " "
        elif ch == "’" and depth and i not in elide:
            depth -= 1
            ch = " "
        out.append(ch)
    return "".join(out)


def _open_elisions(text: str) -> list[int]:
    """Each ’ after a letter with a ‘ before it in the line: it may close a
    quotation or elide, and nothing in the line can tell which (a quotation
    may run on to the next verse). Not after a written final ς: an elided
    word keeps a medial σ (μεγάροισ’), so a ’ after ς closes."""
    opened = text.find("‘")
    return [i for i, ch in enumerate(text)
            if ch == "’" and 0 <= opened < i and text[i - 1].isalpha() and text[i - 1] != "ς"]


def _fold(text: str, elide: frozenset = frozenset()) -> list[str]:
    """A line's words as two encodings of the same words share them: every
    elision mark written ', no accents, breathings or capitals, final ς as σ,
    and nothing but letters and elision marks. The Perseus Odyssey elides
    with ʼ (U+02BC), the TLG with '; a ' that does not follow a letter is a
    quotation mark."""
    s = _close_quotes(unicodedata.normalize("NFC", text), elide)
    s = re.sub(r"[ʼ’᾿᾽]", "'", s)
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower().replace("ς", "σ")
    s = re.sub(r"[^\w']|[\d_]", " ", s)
    s = re.sub(r"(?<![^\W\d_])'", " ", s)
    return s.split()


def whole_difference(edition: str, reference: str) -> str | None:
    """How a whole edition's line differs from the main text's: "letters",
    "division" (word division or elision only), or None when they differ at
    most in accents, breathings, capitals, punctuation or quotation marks,
    which get no mark (as Murray's readings list none). Final ς counts as σ:
    μεγάροισ' (elided -οισι) against μεγάροις is elision, not other letters."""
    a, b = _fold(edition), _fold(reference)
    if "".join(a).replace("'", "") != "".join(b).replace("'", ""):
        return "letters"
    if a == b:
        return None
    # A ’ inside an open quotation may elide: no mark if some reading agrees.
    refs = [_fold(reference, r) for r in _readings(reference)]
    if any(_fold(edition, e) in refs for e in _readings(edition)):
        return None
    return "division"


def _readings(text: str) -> list[frozenset]:
    """Each way to read the line's ambiguous ’ (_open_elisions) as elision,
    up to ten of them (past that, the plain reading only). A reading in which
    a ’ after punctuation (ἔβη!’) closes no quotation is dropped: such a mark
    can only close one."""
    text = unicodedata.normalize("NFC", text)
    amb = _open_elisions(text)
    if len(amb) > 10:
        return [frozenset()]
    subsets = (frozenset(i for j, i in enumerate(amb) if m >> j & 1) for m in range(1 << len(amb)))
    return [frozenset()] + [e for e in subsets if e and _closes_all(text, e)]


def _closes_all(text: str, elide: frozenset) -> bool:
    """Whether, reading the ’ in `elide` as elision, every ’ after
    punctuation closes an open quotation."""
    depth = 0
    for i, ch in enumerate(text):
        if ch == "‘":
            depth += 1
        elif ch == "’" and i not in elide:
            if depth:
                depth -= 1
            elif i and not text[i - 1].isalpha() and not text[i - 1].isspace():
                return False
    return True


def whole_spine(reference: dict, edition: dict, text: dict[int, dict[int, dict]]) -> dict:
    """A whole edition's spine: its own lines, in the main spine's segments.

    Fails, naming the line, when the edition lacks a line the main text has
    (the edition stage copies the main books, so every main line needs its
    edition line), or when the verses it adds are not the declared ones."""
    eid = edition["id"]
    ref_books = {seg["book"]: seg for seg in reference["segments"]}
    if set(text) != set(ref_books):
        raise ValueError(f"{eid}: books {sorted(text)} are not the main text's {sorted(ref_books)}")
    declared_adds = {(a["book"], n) for a in edition.get("adds") or [] for n in a["lines"]}
    found_adds: set[tuple[int, int]] = set()
    segments = []
    for seg in reference["segments"]:
        book = seg["book"]
        ref_by_n = {line["n"]: line for line in seg["lines"]}
        missing = sorted(set(ref_by_n) - set(text[book]))
        if missing:
            raise ValueError(f"{eid}: book {book}: the edition lacks the main text's lines {missing[:10]}")
        lines = []
        for n in sorted(text[book]):
            src = text[book][n]
            line: dict = {"n": n, "text": src["text"], **({"bracketed": True} if src["bracketed"] else {})}
            ref = ref_by_n.get(n)
            if ref is None:
                found_adds.add((book, n))
                line["edition"] = {"difference": "added"}
            elif d := whole_difference(src["text"], ref["text"]):
                line["edition"] = {"reference": ref["text"], "difference": d}
            lines.append(line)
        segments.append({**{k: v for k, v in seg.items() if k != "lines"}, "lines": lines})
    if found_adds != declared_adds:
        raise ValueError(f"{eid}: added verses {sorted(found_adds)} are not the declared {sorted(declared_adds)}")
    spine = {k: v for k, v in reference.items() if k != "segments"}
    spine.update(segments=segments, edition=edition["label"]["full"], edition_id=eid)
    return spine


def source_file(edition: dict) -> Path:
    """The committed file an edition is built from: its whole text under
    sources/, or its readings."""
    return SOURCES_DIR / edition["text"] if edition.get("text") else REPO_ROOT / edition["readings"]


def build_spine(reference: dict, edition: dict) -> tuple[dict, int]:
    """An edition's spine, and how many readings or source lines made it."""
    if edition.get("text"):
        text = read_whole_text(source_file(edition))
        return whole_spine(reference, edition, text), sum(map(len, text.values()))
    readings = load_readings(source_file(edition))
    return edition_spine(reference, edition, readings), len(readings)


def spine_path(eid: str) -> Path:
    return BUILD_DIR / "stage1" / f"edition-{eid}.json"


def tokens_path(eid: str) -> Path:
    return BUILD_DIR / "stage3" / f"edition-{eid}-tokens.json"


def write_spines(manifest: Manifest, reference: dict) -> list[dict]:
    """Stage 1: write each declared edition's spine. Returns a summary per edition."""
    for stale in (BUILD_DIR / "stage1").glob("edition-*.json"):
        stale.unlink()
    out = []
    for edition in declared(manifest):
        spine, n_source = build_spine(reference, edition)
        spine["readings_sha256"] = readings_hash(source_file(edition))
        spine_path(edition["id"]).write_text(json.dumps(spine, ensure_ascii=False), encoding="utf-8")
        marked = [l["edition"]["difference"] for s in spine["segments"] for l in s["lines"] if "edition" in l]
        bracketed = sum(1 for s in spine["segments"] for l in s["lines"] if l.get("bracketed"))
        out.append({"id": edition["id"], ("lines" if edition.get("text") else "readings"): n_source,
                    **{k: marked.count(k) for k in ("letters", "division", "added", "unbracketed")},
                    "bracketed": bracketed})
    return out


def tokenize_spines(manifest: Manifest) -> list[dict]:
    """Stage 3: tokenize each edition spine. Returns the token docs."""
    from .stage3_tokenize import tokenize

    for stale in (BUILD_DIR / "stage3").glob("edition-*-tokens.json"):
        stale.unlink()
    docs = []
    for edition in declared(manifest):
        spine = json.loads(spine_path(edition["id"]).read_text(encoding="utf-8"))
        doc, _sigla, failures = tokenize(spine)
        if failures:
            raise ValueError(f"{edition['id']}: tokens with no lookup key: {failures[:5]}")
        tokens_path(edition["id"]).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        docs.append(doc)
    return docs


def extra_segments(manifest: Manifest, main_tokens: dict) -> list[dict]:
    """Stage 4: the edition lines whose tokens the main text lacks, as token
    segments, so their forms are looked up without counting the shared lines
    twice."""
    main = {(s["id"], l["n"]): l["tokens"] for s in main_tokens["segments"] for l in s["lines"]}
    out = []
    for e in declared(manifest):
        doc = json.loads(tokens_path(e["id"]).read_text(encoding="utf-8"))
        for seg in doc["segments"]:
            lines = [l for l in seg["lines"] if main.get((seg["id"], l["n"])) != l["tokens"]]
            if lines:
                out.append({**seg, "lines": lines})
    return out


def _line_entry(line: dict, tokens: list[dict]) -> dict:
    """A Greek line in the book JSON's shape (stage7_emit.emit_books)."""
    from .stage7_emit import _greek_cells

    return {
        "n": line["n"],
        "text": line["text"],
        **({"joined": True} if line.get("joined") else {}),
        **({"bracketed": True} if line.get("bracketed") else {}),
        **({"sigla": line["sigla"]} if line.get("sigla") else {}),
        "tokens": tokens,
        **({"cells": cells} if (cells := _greek_cells(line["text"], tokens)) else {}),
        **({"edition": line["edition"]} if line.get("edition") else {}),
    }


def readings_hash(path: Path) -> str:
    """The sha256 of the file an edition is built from (its readings, or its
    whole text), kept in edition.json as readings_sha256: preflight compares it
    with the committed file, so a build from an older file fails."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def edition_record(edition: dict, books: int, lines: int, marked: dict) -> dict:
    return {
        "schema_version": "edition.v1",
        "id": edition["id"],
        "label": edition["label"],
        "editor": edition["editor"],
        "years": edition["years"],
        "pairs": edition.get("pairs") or [],
        "licence": edition["licence"],
        "books": books,
        "lines": lines,
        "marked": marked,
        "readings_sha256": readings_hash(source_file(edition)),
    }


def _scenes_cover(doc: dict, added: set[int], where: str) -> None:
    """An added verse belongs to the scene that ends just before it: the
    main text's scenes skip the numbers it lacks (9.457 → 9.462), so in the
    edition's copy that scene runs on over the added verses."""
    scenes = (doc.get("apparatus") or {}).get("scenes") or []
    for n in sorted(added):
        if any(a <= n <= b for a, b in (s["lines"] for s in scenes)):
            continue
        before = [s for s in scenes if s["lines"][1] == n - 1]
        if not before:
            raise ValueError(f"{where}: added verse {n} has no scene, and none ends at {n - 1}")
        before[0]["lines"] = [before[0]["lines"][0], n]


def _greek_index_inputs() -> dict:
    """Stage 4/5 and the reference English, shared by every edition's index."""
    lemma_path = BUILD_DIR / "stage5" / "lemma_map.json"
    return {
        "key_map": json.loads((BUILD_DIR / "stage4" / "key_map.json").read_text(encoding="utf-8")),
        "analyses": json.loads((BUILD_DIR / "stage4" / "analyses.json").read_text(encoding="utf-8")),
        "english": json.loads((BUILD_DIR / "stage1" / "english_chunks.json").read_text(encoding="utf-8")),
        "lemma_map": json.loads(lemma_path.read_text(encoding="utf-8")) if lemma_path.exists() else {},
    }


def emit(manifest: Manifest) -> list[dict]:
    """The edition stage: write <work>/ed/<id>/ from the finished main books."""
    from .apparatus_scansion import scan_line
    from .stage6_search import write_greek_index

    dist = BUILD_DIR / "dist" / manifest.work_id
    out = []
    index_inputs = None
    for edition in declared(manifest):
        eid = edition["id"]
        if not spine_path(eid).exists():
            raise FileNotFoundError(f"{spine_path(eid)} is missing: build/stage1 holds another work's run. "
                                    f"Run `all --work {manifest.work_id}` instead.")
        spine = json.loads(spine_path(eid).read_text(encoding="utf-8"))
        if spine.get("readings_sha256") != readings_hash(source_file(edition)):
            raise ValueError(f"{eid}: {source_file(edition).name} changed since stage 1 built the edition. "
                             f"Run `all --work {manifest.work_id}` instead.")
        tokens = json.loads(tokens_path(eid).read_text(encoding="utf-8"))
        tok_by_seg = {s["id"]: {l["n"]: l["tokens"] for l in s["lines"]} for s in tokens["segments"]}
        target = dist / "ed" / eid
        if target.exists():
            for old in list(target.iterdir()):
                if old.is_dir():
                    shutil.rmtree(old)
                else:
                    old.unlink()
        target.mkdir(parents=True, exist_ok=True)

        n_books = n_lines = 0
        marked: dict[str, int] = {}
        scene_books: list[dict] = []
        for seg in spine["segments"]:
            book_path = dist / f"book-{seg['book']:02d}.json"
            doc = json.loads(book_path.read_text(encoding="utf-8"))
            [out_seg] = [s for s in doc["segments"] if s["id"] == seg["id"]]
            ref_ns = [l["n"] for l in out_seg["greek"]]
            ed_ns = [l["n"] for l in seg["lines"]]
            added = {l["n"] for l in seg["lines"] if (l.get("edition") or {}).get("difference") == "added"}
            if sorted(set(ref_ns) | added) != ed_ns:
                raise ValueError(f"{eid}: book {seg['book']}: line numbers differ from the main text "
                                 f"beyond the declared added verses")
            out_seg["greek"] = [_line_entry(l, tok_by_seg[seg["id"]][l["n"]]) for l in seg["lines"]]
            _scenes_cover(doc, added, f"{eid}: book {seg['book']}")
            (target / book_path.name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
            scene_books.append({
                "book": seg["book"],
                "scenes": (doc.get("apparatus") or {}).get("scenes") or [],
            })

            scansion = {f"{seg['book']}.{l['n']}": scan_line([t["t"] for t in tok_by_seg[seg["id"]][l["n"]]])
                        for l in seg["lines"]}
            (target / f"scansion-{seg['book']:02d}.json").write_text(
                json.dumps({"work": manifest.work_id, "edition": eid, "book": seg["book"], "lines": scansion},
                           ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8",
            )
            n_books += 1
            n_lines += len(seg["lines"])
            for l in seg["lines"]:
                if "edition" in l:
                    marked[l["edition"]["difference"]] = marked.get(l["edition"]["difference"], 0) + 1

        if index_inputs is None:
            index_inputs = _greek_index_inputs()
        write_greek_index(
            tokens,
            index_inputs["key_map"],
            index_inputs["analyses"],
            index_inputs["lemma_map"],
            index_inputs["english"],
            scene_books,
            work_id=manifest.work_id,
            out_dir=target / "search",
            expected_line_gaps=manifest.data.get("expected_line_gaps") or [],
        )

        record = edition_record(edition, n_books, n_lines, marked)
        (target / "edition.json").write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")

        # The work's manifest.json lists its editions for the reader.
        man_path = dist / "manifest.json"
        man = json.loads(man_path.read_text(encoding="utf-8"))
        man["greekEditions"] = [e for e in man.get("greekEditions") or [] if e["id"] != eid] + [
            {**{k: record[k] for k in ("id", "label", "editor", "years", "pairs", "licence")}, "path": f"ed/{eid}/"}
        ]
        man_path.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
        out.append(record)
    return out
