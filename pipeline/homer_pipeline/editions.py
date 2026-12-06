"""Greek editions beside the main text (docs/greek-editions-plan.md).

A work's manifest may declare ``greek_editions``. Each is the main text with a
committed set of readings applied: the edition's own line where it differs,
the verses it adds, and lines it prints without the main text's brackets.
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
  scansion, and ``edition.json``.

Search, lemma pages, repetitions and the other indexes stay on the main text.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
import unicodedata
from pathlib import Path

from .config import BUILD_DIR, REPO_ROOT, Manifest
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
        readings = load_readings(REPO_ROOT / edition["readings"])
        spine = edition_spine(reference, edition, readings)
        spine["readings_sha256"] = readings_hash(REPO_ROOT / edition["readings"])
        spine_path(edition["id"]).write_text(json.dumps(spine, ensure_ascii=False), encoding="utf-8")
        marked = [l["edition"]["difference"] for s in spine["segments"] for l in s["lines"] if "edition" in l]
        out.append({"id": edition["id"], "readings": len(readings),
                    **{k: marked.count(k) for k in ("letters", "division", "added", "unbracketed")}})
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
    """The readings file's sha256, kept in edition.json: preflight compares it
    with the committed file, so a build from older readings fails."""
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
        "readings_sha256": readings_hash(REPO_ROOT / edition["readings"]),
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


def emit(manifest: Manifest) -> list[dict]:
    """The edition stage: write <work>/ed/<id>/ from the finished main books."""
    from .apparatus_scansion import scan_line

    dist = BUILD_DIR / "dist" / manifest.work_id
    out = []
    for edition in declared(manifest):
        eid = edition["id"]
        if not spine_path(eid).exists():
            raise FileNotFoundError(f"{spine_path(eid)} is missing: build/stage1 holds another work's run. "
                                    f"Run `all --work {manifest.work_id}` instead.")
        spine = json.loads(spine_path(eid).read_text(encoding="utf-8"))
        if spine.get("readings_sha256") != readings_hash(REPO_ROOT / edition["readings"]):
            raise ValueError(f"{eid}: {edition['readings']} changed since stage 1 built the edition. "
                             f"Run `all --work {manifest.work_id}` instead.")
        tokens = json.loads(tokens_path(eid).read_text(encoding="utf-8"))
        tok_by_seg = {s["id"]: {l["n"]: l["tokens"] for l in s["lines"]} for s in tokens["segments"]}
        target = dist / "ed" / eid
        if target.exists():
            for old in target.iterdir():
                old.unlink()
        target.mkdir(parents=True, exist_ok=True)

        n_books = n_lines = 0
        marked: dict[str, int] = {}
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
