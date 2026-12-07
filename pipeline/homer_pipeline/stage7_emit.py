"""Stage 7: emit the frontend data set under build/dist/ne/.

Per the approved formats:
  - book-{n}.json     spine segments per Bekker column (split per book),
                      Greek lines with token arrays carrying Beta Code
                      analysis keys, paired English chunk with standoff
                      notes/markers.
  - analyses.json     token key -> analyses (lemma, gloss, parse) with the
                      LSJ and Cunliffe keys for each lemma merged in.
  - lsj/{letter}.json       letter-sharded LSJ entries, corpus lemmata only.
  - cunliffe/{letter}.json  letter-sharded Cunliffe entries, corpus lemmata only.
  - cunliffe-t8/{letter}.json  the same entries as T8 records, which is what
    the word popup renders from (the html shards remain for anything that
    wants the prose).
  - manifest.json     work metadata and per-book stats.
Reports (validation, unmatched tokens, sigla, missing lemmata) are copied
to build/dist/reports/ for the Milestone 2 review.
"""

from __future__ import annotations

import json
import re
import shutil
import unicodedata
from collections import defaultdict
from pathlib import Path

from . import scheme as scheme_mod
from .beta import lookup_variants, to_beta_key
from .config import BUILD_DIR, SOURCES_DIR, Manifest
from .parse_filter import (
    apply_morphology_override,
    filter_parses,
    rank_parses,
)
from .refs import column_key
from .stage6_search import emit_translation_indexes


def _load(rel: str):
    return json.loads((BUILD_DIR / rel).read_text(encoding="utf-8"))


_COLSEP = "⎪"  # U+23AA — the TLG column divider inside Aristotle's inline tables
_LSJ_ENTRY_CACHE: dict[str, dict] | None = None
_GREEK_RE = re.compile(r"[\u0370-\u03FF\u1F00-\u1FFF]")
_GREEK_ONLY = re.compile(r"^[\u0370-\u03FF\u1F00-\u1FFF\s.*]+$")
_ROMAN_SUFFIXES = {
    "I": "1",
    "II": "2",
    "III": "3",
    "IV": "4",
    "V": "5",
    "VI": "6",
    "VII": "7",
    "VIII": "8",
    "IX": "9",
    "X": "10",
}


_CORRECTION_PATH = Path(__file__).with_name("short_def_corrections.json")


def load_short_def_corrections(path: Path = _CORRECTION_PATH) -> dict[str, dict]:
    """Load the reviewed per-lemma gloss corrections.

    derive_short_def checks the SHAPE of an LSJ definition, never its sense,
    and the def it derives comes from the entry's FIRST sense — which for a
    Homeric reader is sometimes the wrong one (τρέφω's "thicken or congeal" is
    real LSJ and wrong for Homer). So a blanket "prefer LSJ on disagreement"
    is unsafe, and this file is the reviewed alternative: one entry per lemma,
    each judged by a Homerist against the poems.

    ``morpheus`` records the gloss the correction replaces. The correction only
    fires when that string still matches, so a change upstream in Morpheus
    lapses the entry instead of silently redirecting it at different text.
    ``source`` is "lsj" when the preferred text is LSJ's own derived short def
    and "editorial" when neither source supplies it.
    """
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list):
        raise ValueError(f"{path}: expected a JSON list")

    required = {"lemma", "morpheus", "prefer", "source", "justification"}
    corrections: dict[str, dict] = {}
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != required:
            raise ValueError(f"{path}: every correction needs exactly {sorted(required)}")
        if not all(isinstance(value, str) and value for value in entry.values()):
            raise ValueError(f"{path}: correction values must be non-empty strings")
        if entry["source"] not in ("lsj", "editorial"):
            raise ValueError(f"{path}: unknown source for {entry['lemma']}")
        if entry["lemma"] in corrections:
            raise ValueError(f"{path}: duplicate lemma {entry['lemma']}")
        corrections[entry["lemma"]] = entry
    return corrections


SHORT_DEF_CORRECTIONS = load_short_def_corrections()


# LSJ wraps a coined rendering in scare-quotes or brackets and runs a sense on
# from an em-dash. Morpheus's glosses are LSJ-derived upstream, so a few arrive
# with that punctuation still attached: "‘the joy of men’", "[five years old]",
# "—have no care for". This is typography, not sense — five lemmata, 17
# occurrences, measured over both works — so it is a rule, not five entries on
# the reviewed correction list, which is about what a word means.
_GLOSS_WRAPPERS = {"[": "]", "\u2018": "\u2019", "\u201c": "\u201d"}
_LEADING_DASH = re.compile(r"^[-\u2010-\u2015]+\s*")


def _clean_gloss_typography(gloss: str) -> str:
    """Peel punctuation that wraps or leads the WHOLE gloss, nothing else.

    A parenthesis carrying part of the sense — "accompany, come on (with)",
    "(of a wound) deep" — is untouched: only a wrapper whose mark appears
    nowhere inside is peeled, and only a dash at the very front.
    """
    cleaned = original = gloss.strip()
    while len(cleaned) > 2 and _GLOSS_WRAPPERS.get(cleaned[0]) == cleaned[-1]:
        inner = cleaned[1:-1].strip()
        if not inner or cleaned[0] in inner or cleaned[-1] in inner:
            break
        cleaned = inner
    cleaned = _LEADING_DASH.sub("", cleaned).strip()
    # Nothing typographic to peel: hand back the gloss EXACTLY as it came.
    # Returning the stripped copy would retrim ~300 occurrences of trailing
    # whitespace ("go slowly ", "both . . ") that this rule was not asked to
    # touch, and a whitespace sweep is a separate change from a punctuation one.
    if not cleaned or cleaned == original:
        return gloss
    return cleaned


def _normalized_gloss(value: str) -> str:
    normalized = " ".join(value.lower().split())
    while normalized and (
        normalized[-1].isspace()
        or unicodedata.category(normalized[-1]).startswith("P")
    ):
        normalized = normalized[:-1]
    return normalized


def _lsj_entries() -> dict[str, dict]:
    """Corpus LSJ entries for stub resolution.

    Prefer build/dist/lsj (union across works) and fall back to stage5/lsj
    (current work only). Either may be absent in unit tests that monkeypatch
    the cache.
    """
    global _LSJ_ENTRY_CACHE
    if _LSJ_ENTRY_CACHE is None:
        entries: dict[str, dict] = {}
        for rel in ("dist/lsj", "stage5/lsj"):
            lsj_dir = BUILD_DIR / rel
            if not lsj_dir.is_dir():
                continue
            for shard in sorted(lsj_dir.glob("*.json")):
                entries.update(json.loads(shard.read_text(encoding="utf-8")))
            if entries:
                break
        _LSJ_ENTRY_CACHE = entries
    return _LSJ_ENTRY_CACHE


def _short_def_for_key(key: str, short_defs: dict[str, str]) -> str | None:
    short = short_defs.get(key)
    if short:
        return short
    entry = _lsj_entries().get(key)
    if not entry:
        return None
    short = entry.get("short")
    return short or None


def _strip_sense_labels(chunk: str) -> str:
    """Peel leading (A)/(B) sense marks, [ᾰ] quantity marks, and *."""
    out = chunk.strip()
    while True:
        nxt = re.sub(r"^(\([^)]*\)|\[[^\]]*\]|\*)\s*", "", out).strip()
        if nxt == out:
            return out
        out = nxt


def _stub_target(entry: dict) -> str | None:
    """If the LSJ entry is a cross-reference stub, return its Greek referent.

    Accepts bodies whose first *substantive* chunk is ``v. X`` or ``= X``
    after optional sense labels and pure-Greek morphology. Rejects entries
    whose first substantive material is something else (e.g. χάω's
    ``contr. χῶ, = χωρῶ, coined as etym…``) so we never follow a late
    equals-sign buried in non-stub prose. One hop only — the caller looks
    up the referent's short def and does not re-enter this function.
    """
    html = entry.get("html") or ""
    if not html:
        return None
    after_head = html.split("</b>", 1)[1] if "</b>" in html else html
    text = re.sub(r"<[^>]+>", " ", after_head)
    text = " ".join(text.split())
    target = None
    for raw in (part.strip() for part in text.split(",")):
        chunk = _strip_sense_labels(raw)
        if not chunk:
            continue
        # Pure-Greek morphology (εος, τό, ὁ, …) may precede =/v. on stubs.
        if _GREEK_ONLY.fullmatch(chunk) and not chunk.startswith(("=", "v.")):
            continue
        if chunk.startswith("="):
            target = chunk[1:].strip()
            break
        if chunk.startswith("v."):
            target = chunk[2:].strip()
            break
        # First substantive chunk is not a cross-ref → not a stub.
        return None
    if not target:
        return None
    # "v. sub X" is a "see under" pointer, not a synonym headword.
    if target.lower().startswith("sub "):
        return None
    target = re.split(r"[.;:]", target, maxsplit=1)[0].strip()
    target = re.sub(r"\s*\([^)]*\)$", "", target).strip()
    if target.startswith("*"):
        target = target[1:].lstrip()
    if not target or not _GREEK_RE.search(target[:1]):
        return None
    return target


def _target_variants(target: str) -> list[str]:
    cleaned = target.strip()
    if not cleaned:
        return []
    cleaned = re.sub(r"^\*+", "", cleaned).lstrip()
    cleaned = re.sub(r"^(?:\([^)]*\)|\[[^\]]*\])\s*", "", cleaned)
    if not cleaned or not _GREEK_RE.search(cleaned[:1]):
        return []
    cleaned = re.split(r"[.;:]", cleaned, maxsplit=1)[0].strip()
    cleaned = re.sub(r"\s*\([^)]*\)$", "", cleaned).strip()
    if not cleaned or not _GREEK_RE.search(cleaned[:1]):
        return []
    suffix = ""
    m = re.search(r"\s+([IVX]+)$", cleaned)
    if m and m.group(1) in _ROMAN_SUFFIXES:
        suffix = _ROMAN_SUFFIXES[m.group(1)]
        cleaned = cleaned[: m.start()].strip()
    try:
        beta = to_beta_key(cleaned)
    except ValueError:
        return []
    variants = lookup_variants(beta, capitalized=cleaned[0].isupper())
    if suffix:
        numbered = [f"{variant}{suffix}" for variant in variants]
        variants = numbered + variants
    return variants


def _resolve_cross_ref_target(
    target: str,
    short_defs: dict[str, str],
    origin_keys: frozenset[str] = frozenset(),
) -> str | None:
    """One-hop only: adopt the referent's short def, or refuse on ambiguity.

    ``origin_keys`` are the pointing lemma's own LSJ keys, already known to
    carry no short def. They are excluded from the vote below: a stub is a stub
    because it has no definition of its own, so its silence is not a dissent
    (πλοῦτος, τό "= πλοῦτος, ὁ" must not veto its own referent).
    """
    variants = _target_variants(target)
    if not variants:
        return None
    entries = _lsj_entries()
    candidate_keys: list[str] = []
    seen: set[str] = set()
    for variant in variants:
        if variant not in seen and (
            variant in short_defs or variant in entries
        ):
            seen.add(variant)
            candidate_keys.append(variant)
        pattern = re.compile(rf"^{re.escape(variant)}(?:\d+)?$")
        for key in entries:
            if key in seen:
                continue
            if pattern.match(key):
                seen.add(key)
                candidate_keys.append(key)
        for key in short_defs:
            if key in seen:
                continue
            if pattern.match(key):
                seen.add(key)
                candidate_keys.append(key)
    voters = [key for key in candidate_keys if key not in origin_keys]
    if not voters:
        return None

    # A "v. X" pointer names a HEADWORD, not one of its numbered homonyms. When
    # LSJ splits X into several entries the pointer does not choose between
    # them, so a lone short def wins only because its rivals happen to lack one
    # — an accident of derive_short_def's coverage, not evidence. ἕ "v. οὗ" is
    # the case in point: ou(=1 is the adverb "where" and ou(=2 the pronoun with
    # no short def, so counting *definitions found* elects "where" unopposed.
    # Count *entries* instead: every homonym under the referent must speak, and
    # they must agree.
    defs = [_short_def_for_key(key, short_defs) for key in voters]
    resolved = {d for d in defs if d}
    if len(resolved) != 1 or any(d is None for d in defs):
        return None
    return resolved.pop()


def _empty_gloss_def(
    lemma: str, candidate_keys: list[str], short_defs: dict[str, str]
) -> str:
    """Adopt a short def when Morpheus left the gloss blank.

    Prefer the lemma's own / candidate LSJ keys (no prefix test — nothing to
    conflict with). If those lack a short def but the entry is a cross-ref
    stub, follow the referent one hop. Refuse when candidate definitions
    disagree.
    """
    ordered: list[str] = []
    seen: set[str] = set()
    for key in [lemma, *candidate_keys]:
        if key and key not in seen:
            seen.add(key)
            ordered.append(key)

    by_key = {
        key: d for key in ordered if (d := _short_def_for_key(key, short_defs))
    }
    if lemma in by_key:
        return by_key[lemma]
    unique = set(by_key.values())
    if len(unique) == 1:
        return unique.pop()
    if len(unique) > 1:
        return ""

    # Cross-ref stubs are the numbered homonyms (du/w2, la/w1, …). Lifting this
    # to unnumbered stubs too was measured over both works (2026-09-01): it adds
    # a definition to 129 surface forms / 538 top-analysis token occurrences,
    # of which only ~49% are right. The failures are not cross-ref failures —
    # they are ghost lemmata ranked first (Δαναῶν's top analysis is Δανάη, whose
    # LSJ entry is "= δάφνη"; the correct Δαναοί sits second WITH its gloss) and
    # one junk short def (μέμαα → μέμονα → "mṇ", 115 occurrences). Today the
    # blank line is the only signal that the top analysis is junk, so filling it
    # trades a visibly incomplete card for a confidently wrong one. Keep the
    # restriction until ranking and derive_short_def are fixed; what protects ἕ
    # is the homonym guard in _resolve_cross_ref_target, not this digit test.
    stub_targets: list[str] = []
    for key in ordered:
        if not re.search(r"\d+$", key):
            continue
        entry = _lsj_entries().get(key)
        if not entry:
            continue
        target = _stub_target(entry)
        if target:
            stub_targets.append(target)
    # Unique referents, order-preserving. Several numbered homonyms that name
    # different referents are ambiguity — refuse unless every one resolves to
    # the same non-empty short def.
    unique_targets: list[str] = list(dict.fromkeys(stub_targets))
    if not unique_targets:
        return ""
    origin_keys = frozenset(ordered)
    resolved = {
        target: _resolve_cross_ref_target(target, short_defs, origin_keys)
        for target in unique_targets
    }
    nonempty = {d for d in resolved.values() if d}
    if len(nonempty) != 1:
        return ""
    if any(not resolved[t] for t in unique_targets):
        return ""
    return nonempty.pop()


def merge_short_def(
    gloss: str,
    lemma: str,
    candidate_keys: list[str],
    short_defs: dict[str, str],
    corrections: dict[str, dict] = SHORT_DEF_CORRECTIONS,
) -> str:
    """Conservatively extend a truncated Morpheus gloss from an LSJ definition.

    Extension is the only automatic replacement: an LSJ def that merely
    disagrees with Morpheus is not thereby righter (δαῖς "meal" and δαΐς
    "torch" carry the same Morpheus gloss and the same LSJ def, with opposite
    correct answers). A disagreement is replaced only where a Homerist has
    reviewed it and recorded the verdict in short_def_corrections.json.
    """
    gloss = _clean_gloss_typography(gloss)
    normalized_gloss = _normalized_gloss(gloss)
    if not normalized_gloss:
        return _empty_gloss_def(lemma, candidate_keys, short_defs)

    correction = corrections.get(lemma)
    if correction and _normalized_gloss(correction["morpheus"]) == normalized_gloss:
        return correction["prefer"]

    candidates = sorted(candidate_keys, key=lambda key: key != lemma)
    extensions = []
    for key in candidates:
        derived = short_defs.get(key)
        if not derived:
            continue
        normalized_derived = _normalized_gloss(derived)
        if normalized_derived == normalized_gloss:
            return gloss
        if (
            len(normalized_derived) > len(normalized_gloss)
            and re.match(rf"^{re.escape(normalized_gloss)}\b", normalized_derived)
        ):
            extensions.append((key, derived))
    exact = next((derived for key, derived in extensions if key == lemma), None)
    if exact:
        return exact
    return extensions[0][1] if len({derived for _, derived in extensions}) == 1 else gloss


def resolve_parses(
    parses: list[dict],
    short_defs: dict[str, str],
    token_key: str | None = None,
) -> list[dict]:
    """Filter, stably rank, extend glosses, then apply curated corrections.

    The order matters: filter_parses recognizes a spurious reading by its gloss
    exactly duplicating a resolved sibling's, and those are Morpheus glosses.
    Extending them first would make the duplicate stop looking like one, so the
    junk reading would survive — and can then become the token's primary
    analysis, which shifts the lemma bucket a lexicon page is built from.
    """
    kept = rank_parses(filter_parses(parses), token_key)
    for parse in kept:
        parse["gloss"] = merge_short_def(
            parse["gloss"], parse["lemma"], parse["lsj"], short_defs
        )
    return apply_morphology_override(kept, token_key)


def _greek_cells(text: str, tokens: list[dict]):
    """If a Greek line is a table row (contains the ⎪ column divider), split it
    into cells, partitioning the clickable tokens by their char offset and
    rebasing each cell's token offsets to the cell text. Returns a list of
    {text, tokens} cells, or None for an ordinary (non-table) line."""
    if _COLSEP not in text:
        return None
    cells, start = [], 0
    for end in [m for m, ch in enumerate(text) if ch == _COLSEP] + [len(text)]:
        cell_text = text[start:end]
        lead = len(cell_text) - len(cell_text.lstrip())
        cell_toks = [
            {**t, "o": t["o"] - start - lead}
            for t in tokens if start <= t["o"] < end
        ]
        cells.append({"text": cell_text.strip(), "tokens": cell_toks})
        start = end + 1
    return cells


def _chapter_starts(seg_column, line_ns, eng, chapters_in_col, range_map) -> list[dict]:
    """For each chapter starting in this Bekker column, where to break the
    reader. The Greek heading goes before the chapter's ACTUAL Bekker line
    (ch['line'] — exact for grc-aligned chapters); the reader matches the first
    Greek line >= beforeLine, so an exact line lands exactly. The English column
    heading uses the section marker's char offset. (This replaced an earlier
    proportional offset->line estimate that drifted within a column.)"""
    section_offset = {}
    if eng:
        for m in eng["markers"]:
            if m["kind"] == "section":
                section_offset.setdefault(m["n"], m["offset"])
    first_line = line_ns[0] if line_ns else 1
    starts = []
    for ch in chapters_in_col:
        off = section_offset.get(ch["chapter"], 0)
        before = int(ch["line"]) if str(ch.get("line", "")).lstrip("-").isdigit() else first_line
        starts.append(
            {
                "chapter": ch["chapter"],
                "beforeLine": before,
                "wordIndex": int(ch.get("wordIndex", 0) or 0),
                "engOffset": off,
                "bekker": range_map[(ch["book"], ch["chapter"])],
            }
        )
    starts.sort(key=lambda s: (s["beforeLine"], s["wordIndex"]))
    return starts


def chapter_ranges(spine, chapters) -> dict[tuple, str]:
    """(book, chapter) -> Bekker line span, e.g. '1094a1–17' (same column) or
    '1097a15–1098b8' (crossing pages). End = one Bekker line before the next
    chapter begins; the book's last line for the final chapter of a book."""
    book_cols: dict[int, list[str]] = defaultdict(list)
    col_min: dict[tuple, int] = {}
    col_max: dict[tuple, int] = {}
    for seg in spine["segments"]:
        b, c = seg["book"], seg["column"]
        if c not in book_cols[b]:
            book_cols[b].append(c)
        ns = [l["n"] for l in seg["lines"]]
        col_min[(b, c)], col_max[(b, c)] = min(ns), max(ns)

    def step_back(book, col, line):
        """The Bekker position one line before (col, line) within this book."""
        if line > col_min[(book, col)]:
            return col, line - 1
        cols = book_cols[book]
        i = cols.index(col)
        if i > 0:
            pcol = cols[i - 1]
            return pcol, col_max[(book, pcol)]
        return col, line

    by_book: dict[int, list[dict]] = defaultdict(list)
    for ch in chapters:
        by_book[ch["book"]].append(ch)
    ranges: dict[tuple, str] = {}
    for book, chs in by_book.items():
        for i, ch in enumerate(chs):
            scol, sline = ch["column"], int(ch["line"])
            if i + 1 < len(chs):
                ecol, eline = step_back(book, chs[i + 1]["column"], int(chs[i + 1]["line"]))
            else:
                ecol = book_cols[book][-1]
                eline = col_max[(book, ecol)]
            ranges[(book, ch["chapter"])] = (
                f"{scol}{sline}–{eline}" if scol == ecol
                else f"{scol}{sline}–{ecol}{eline}"
            )
    return ranges


def emit_books(spine, tokens_doc, english, range_map, out_dir: Path, ross=None,
               third=None, overlays=None, turn_flows=None) -> list[dict]:
    turn_flows = turn_flows or {}
    tokens_by_id = {s["id"]: s for s in tokens_doc["segments"]}
    english_by_id = {c["id"]: c for c in english["chunks"]}
    ross = ross or {}
    third = third or {}
    overlays = overlays or {}
    chapters_by_col: dict[tuple, list[dict]] = defaultdict(list)
    seg_keys = {(seg["book"], seg["column"]) for seg in spine["segments"]}
    for ch in english.get("chapters", []):
        if (ch["book"], ch["column"]) not in seg_keys:
            # No spine segment carries this (book, column), so the reader would
            # never render the ch-{book}-{chapter} heading anchor. stage1 clamps
            # book-start chapters onto the spine's book cut; anything arriving
            # here is a real data bug — say so instead of dropping it silently.
            print(f"  stage7 WARNING: chapter {ch['book']}.{ch['chapter']} at "
                  f"{ch['column']}{ch['line']} matches no spine segment — "
                  f"heading not emitted")
        chapters_by_col[(ch["book"], ch["column"])].append(ch)
    by_book: dict[int, list[dict]] = defaultdict(list)
    for seg in spine["segments"]:
        tok_seg = tokens_by_id[seg["id"]]
        tok_lines = {l["n"]: l["tokens"] for l in tok_seg["lines"]}
        eng = english_by_id.get(seg["id"])
        line_ns = [line["n"] for line in seg["lines"]]
        chapter_starts = _chapter_starts(
            seg["column"], line_ns, eng,
            chapters_by_col.get((seg["book"], seg["column"]), []),
            range_map,
        )
        by_book[seg["book"]].append(
            {
                "id": seg["id"],
                "column": seg["column"],
                **({"chapterStarts": chapter_starts} if chapter_starts else {}),
                "greek": [
                    {
                        "n": line["n"],
                        "text": line["text"],
                        **({"joined": True} if line.get("joined") else {}),
                        # Athetized/bracketed (obelos or a supplied-line flag
                        # from stage1_tlg_iliad) and the verbatim Alexandrian
                        # sigla that produced it (see GreekLine.bracketed).
                        **({"bracketed": True} if line.get("bracketed") else {}),
                        **({"sigla": line["sigla"]} if line.get("sigla") else {}),
                        "tokens": tok_lines[line["n"]],
                        **({"cells": cells} if (cells := _greek_cells(line["text"], tok_lines[line["n"]])) else {}),
                    }
                    for line in seg["lines"]
                ],
                "english": (
                    {
                        "text": eng["text"],
                        "notes": eng["notes"],
                        "markers": eng["markers"],
                        "bekker": eng.get("bekker", []),
                        # English speaker turns starting in this chunk (stephanus
                        # dialogues): [{offset, speaker, display}] — the label
                        # lead-in is stripped from `text` and rendered separately,
                        # like the Greek sigla. Present only for dialogue works.
                        **({"turns": eng["turns"]} if eng.get("turns") else {}),
                    }
                    if eng
                    else None
                ),
                # Speaker turn events (stephanus dialogues): [{line, offset,
                # label}] carried straight from the spine so the reader can render
                # the interlocutor at the char offset where each turn begins.
                **({"speakers": seg["speakers"]} if seg.get("speakers") else {}),
                # Second translation (Ross), chapter-anchored: per chapter-block
                # slices the reader pairs to its blocks (cont = continuation of a
                # chapter begun in an earlier column).
                **({"ross": ross[seg["id"]]} if ross.get(seg["id"]) else {}),
                # Optional third translation (same overlay shape as ross).
                **({"third": third[seg["id"]]} if third.get(seg["id"]) else {}),
                # Any further overlays (4th translation onward), keyed by
                # translation id: { <id>: [pieces] }. Same overlay shape as ross.
                **(
                    {"overlays": ov}
                    if (ov := {
                        tid: chunks[seg["id"]]
                        for tid, chunks in overlays.items()
                        if chunks.get(seg["id"])
                    })
                    else {}
                ),
            }
        )
    stats = []
    for book, segments in sorted(by_book.items()):
        # Turn flow (stephanus dialogues): the book's globally-paired turn list
        # (see turns.build_turn_flow). Present only for a book with Greek turn
        # events; the reader then renders the continuous turn flow with section
        # gutter ticks instead of section-row segments.
        flow = turn_flows.get(book)
        (out_dir / f"book-{book:02d}.json").write_text(
            json.dumps(
                {"book": book, "segments": segments,
                 **({"turnFlow": flow} if flow else {})},
                ensure_ascii=False),
            encoding="utf-8",
        )
        stats.append(
            {
                "book": book,
                "segments": len(segments),
                "first_column": segments[0]["column"],
                "last_column": segments[-1]["column"],
            }
        )
    return stats


def line_runs(ns) -> list[tuple[int, int]]:
    """Ascending (lo, hi) runs of consecutive line numbers, split at every gap."""
    runs: list[tuple[int, int]] = []
    for n in sorted(set(ns)):
        if runs and n == runs[-1][1] + 1:
            runs[-1] = (runs[-1][0], n)
        else:
            runs.append((n, n))
    return runs


def emit_sections(spine, out_dir: Path) -> dict:
    """Per-book ordered section outline for a section scheme (stephanus), written
    to sections.json. Replaces chapters.json as the outline-nav source: Plato is
    cited by Stephanus page+section, not by chapter, so the navigator lists the
    section columns (2a, 2b, ... 17e, 18a) in reading order. Each entry carries
    its column token, its page number and section letter, and the stable segment
    anchor id (`book:column`) the reader scrolls to. Segments are already in
    document order, so first-seen order is reading order."""
    by_book: dict[str, list[dict]] = defaultdict(list)
    seen: dict[str, set] = defaultdict(set)
    for seg in spine["segments"]:
        col, book = seg["column"], str(seg["book"])
        if col in seen[book]:
            continue
        seen[book].add(col)
        page, letter = column_key(col)
        by_book[book].append(
            {"column": col, "page": page, "letter": letter, "id": seg["id"]}
        )
    out = dict(by_book)
    (out_dir / "sections.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return out


def emit_analyses(out_dir: Path) -> dict:
    analyses = _load("stage4/analyses.json")
    key_map = _load("stage4/key_map.json")
    lemma_map = _load("stage5/lemma_map.json")
    cunliffe_lemma_map = _load("stage5/cunliffe_lemma_map.json")
    # Absent when stage7 is re-run alone over a build predating short defs;
    # the glosses then stay as Morpheus shipped them.
    short_defs_path = BUILD_DIR / "stage5" / "short_defs.json"
    short_defs = _load("stage5/short_defs.json") if short_defs_path.exists() else {}
    merged: dict[str, list[dict]] = {}
    dropped = 0
    for token_key, stored_key in key_map.items():
        parses = [
            {
                "lemma": g["lemma"],
                "gloss": g["gloss"].strip(),
                "parse": g["parse"],
                "lsj": lemma_map.get(g["lemma"], []),
                "cunliffe": cunliffe_lemma_map.get(g["lemma"], []),
            }
            for g in analyses[stored_key]
        ]
        kept = resolve_parses(parses, short_defs, token_key)
        dropped += len(parses) - len(kept)
        merged[token_key] = kept
    (out_dir / "analyses.json").write_text(
        json.dumps(merged, ensure_ascii=False), encoding="utf-8"
    )
    return {"token_keys": len(merged), "parses_dropped": dropped}


def _merge_shared_lsj() -> None:
    """Merge this work's LSJ shards into the corpus-wide shared dictionary at
    build/dist/lsj/<letter>.json (union by key).

    The reader fetches /data/lsj/<letter>.json regardless of which work is open,
    so dictionary entries are stored ONCE instead of duplicated ~30× across
    per-work subsets. Entry bodies are identical across works (same master
    grc.lsj.xml), so a key-keyed dict merge dedups them: the result is the union
    of every work's needed entries. build/dist persists across the works in one
    build run (it is cleared once at the start), so each work accumulates into
    the shared dir; a single-work rebuild just refreshes its own keys.
    """
    shared = BUILD_DIR / "dist" / "lsj"
    shared.mkdir(parents=True, exist_ok=True)
    for shard in sorted((BUILD_DIR / "stage5" / "lsj").glob("*.json")):
        src = json.loads(shard.read_text(encoding="utf-8"))
        dest = shared / shard.name
        if dest.exists():
            merged = json.loads(dest.read_text(encoding="utf-8"))
            merged.update(src)
        else:
            merged = src
        dest.write_text(json.dumps(merged, ensure_ascii=False), encoding="utf-8")


def _merge_shared_cunliffe() -> None:
    """Merge this work's Cunliffe shards into the corpus-wide shared
    dictionary at build/dist/cunliffe/<letter>.json (union by key) — the same
    scheme as _merge_shared_lsj, for the same reason (one shared copy instead
    of a per-work duplicate; entry bodies are identical across works since
    both come from the same two source JSONL files)."""
    shared = BUILD_DIR / "dist" / "cunliffe"
    shared.mkdir(parents=True, exist_ok=True)
    for shard in sorted((BUILD_DIR / "stage5" / "cunliffe").glob("*.json")):
        src = json.loads(shard.read_text(encoding="utf-8"))
        dest = shared / shard.name
        if dest.exists():
            merged = json.loads(dest.read_text(encoding="utf-8"))
            merged.update(src)
        else:
            merged = src
        dest.write_text(
            json.dumps(merged, ensure_ascii=False, sort_keys=True), encoding="utf-8"
        )


def _merge_shared_cunliffe_t8() -> None:
    """Merge this work's Cunliffe T8 records into build/dist/cunliffe-t8/,
    union by key, exactly as _merge_shared_cunliffe does for the html shards.

    Without this a real build emits no T8 shards at all and the reader's
    Cunliffe tab 404s: the popup renders from these records, not from the html.
    The records only ever existed because a one-off script wrote them, which is
    precisely the kind of gap a deploy finds."""
    src_dir = BUILD_DIR / "stage5" / "cunliffe-t8"
    if not src_dir.is_dir():
        return
    shared = BUILD_DIR / "dist" / "cunliffe-t8"
    shared.mkdir(parents=True, exist_ok=True)
    for shard in sorted(src_dir.glob("*.json")):
        src = json.loads(shard.read_text(encoding="utf-8"))
        dest = shared / shard.name
        if dest.exists():
            merged = json.loads(dest.read_text(encoding="utf-8"))
            merged.update(src)
        else:
            merged = src
        dest.write_text(
            json.dumps(merged, ensure_ascii=False, sort_keys=True), encoding="utf-8"
        )


def run(manifest: Manifest) -> Path:
    spine = _load("stage1/greek_spine.json")
    tokens_doc = _load("stage3/tokens.json")
    english = _load("stage1/english_chunks.json")
    ross_path = BUILD_DIR / "stage1" / "ross_chunks.json"
    ross = json.loads(ross_path.read_text(encoding="utf-8")) if ross_path.exists() else {}
    third_path = BUILD_DIR / "stage1" / "third_chunks.json"
    third = json.loads(third_path.read_text(encoding="utf-8")) if third_path.exists() else {}
    overlays_path = BUILD_DIR / "stage1" / "overlays.json"
    overlays = json.loads(overlays_path.read_text(encoding="utf-8")) if overlays_path.exists() else {}
    # Turn pairing (stephanus dialogues): global per-book pairing of the Greek
    # turn sequence against the English one (turns.build_turn_flow — section
    # boundaries never break a pairing), yielding each dialogue book's turnFlow
    # for emit_books plus the per-work reconciliation metric. Narrated books
    # (no Greek events) get no flow and keep section-row rendering.
    turn_report = None
    prose_report = None
    turn_flows: dict[int, dict] = {}
    if scheme_mod.for_manifest(manifest).has_sections:
        from . import turns as turns_mod

        sigla = ((manifest.data.get("speakers") or {}).get("sigla")) or {}
        segs_by_book: dict[int, list[dict]] = defaultdict(list)
        for seg in spine["segments"]:
            segs_by_book[seg["book"]].append(seg)
        chunks_by_book: dict[int, list[dict]] = defaultdict(list)
        for c in english["chunks"]:
            chunks_by_book[c["book"]].append(c)
        books_stats: dict[str, dict] = {}
        prose_stats: dict[str, dict] = {}
        tot = {"g_turns": 0, "e_turns": 0, "paired": 0,
               "g_residual": 0, "e_residual": 0,
               "e_dropped_empty": 0, "g_folded": 0,
               "e_folded": 0, "residual_rows": 0}
        unmapped_all: dict[str, int] = {}
        # Work-level speaker → printed-display map (Laws: Athenian→"Ath."), so
        # a head row labeled from the Greek side borrows the display the
        # translation uses for that speaker anywhere in the WORK, not just in
        # its own book.
        displays = turns_mod.speaker_displays(english["chunks"])
        for book in sorted(segs_by_book):
            flow, stats = turns_mod.build_turn_flow(
                segs_by_book[book], chunks_by_book.get(book, []), sigla,
                displays=displays)
            if flow:
                turn_flows[book] = flow
            else:
                # Narrated book (no Greek turn events): reflow the English at
                # its paragraph breaks, anchored to Stephanus columns, and emit
                # it under the same turnFlow key (kind:"para").
                para_flow, pstats = turns_mod.build_para_flow(
                    segs_by_book[book], chunks_by_book.get(book, []))
                if para_flow:
                    turn_flows[book] = para_flow
                prose_stats[str(book)] = pstats
            books_stats[str(book)] = {k: v for k, v in stats.items() if k != "unmapped"}
            for k in tot:
                tot[k] += stats[k]
            for s, n in stats["unmapped"].items():
                unmapped_all[s] = unmapped_all.get(s, 0) + n
        turn_report = {"books": books_stats, **tot}
        if prose_stats:
            prose_report = {"books": prose_stats}
        d = tot["g_turns"]
        rate = f"{tot['paired']}/{d}" + (f" ({tot['paired'] / d * 100:.1f}%)" if d else "")
        print(f"  turn_reconciliation (global): paired/greek_turns={rate} "
              f"e_turns={tot['e_turns']} residual g={tot['g_residual']} "
              f"e={tot['e_residual']}")
        if unmapped_all:
            # Roster gate (P8): any unmapped non-dash siglum aborts the emit
            # before the destination directory is touched.
            segment_sigla = {
                seg["id"]: sorted({
                    turns_mod.base_siglum(ev["label"])
                    for ev in seg.get("speakers", [])
                    if turns_mod.base_siglum(ev["label"]) in unmapped_all
                })
                for seg in spine["segments"]
            }
            segment_sigla = {sid: sg for sid, sg in segment_sigla.items() if sg}
            details = ", ".join(
                f"{sid}=[{', '.join(sg)}]" for sid, sg in segment_sigla.items()
            )
            raise RuntimeError(
                f"{manifest.work_id}: unmapped non-dash speaker sigla in segments: {details}"
            )

    # Do not touch the destination until turn reconciliation has passed: an
    # incomplete speaker roster must leave any previous emitted work intact.
    out_dir = BUILD_DIR / "dist" / manifest.work_id
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    # Translation footnotes and related ancillary files are emitted only after
    # the hard-failure checks above.
    footnotes_path = BUILD_DIR / "stage1" / "third_footnotes.json"
    # Verse-line works' primary (Murray, milestone-anchored): Loeb <note>
    # footnotes, see stage1_perseus_milestone_english.
    murray_footnotes_path = BUILD_DIR / "stage1" / "murray_footnotes.json"
    if footnotes_path.exists():
        shutil.copy(footnotes_path, out_dir / "footnotes.json")
    elif murray_footnotes_path.exists():
        shutil.copy(murray_footnotes_path, out_dir / "footnotes.json")
    else:
        prim = (manifest.data.get("english") or {}).get("primary") or {}
        if prim.get("dir"):
            src = SOURCES_DIR / prim["dir"] / "footnotes.json"
            if src.exists():
                shutil.copy(src, out_dir / "footnotes.json")
    # Overlay translations' notes (the Kosmos revision of Butler, keyed
    # "kosmos.<book>.<n>"; Butler's own Odyssey notes, "butler.<book>.<n>",
    # from stage1_butler_wikisource) join the same footnotes.json the popup
    # reads.
    for name in ("overlay_footnotes.json", "butler_footnotes.json"):
        overlay_footnotes_path = BUILD_DIR / "stage1" / name
        if not overlay_footnotes_path.exists():
            continue
        extra = json.loads(overlay_footnotes_path.read_text(encoding="utf-8"))
        if extra:
            fn_out = out_dir / "footnotes.json"
            merged = json.loads(fn_out.read_text(encoding="utf-8")) if fn_out.exists() else {}
            clash = sorted(set(merged) & set(extra))
            if clash:
                raise RuntimeError(f"{manifest.work_id}: overlay footnote keys clash: {clash[:5]}")
            merged.update(extra)
            fn_out.write_text(json.dumps(merged, ensure_ascii=False), encoding="utf-8")
    prim = (manifest.data.get("english") or {}).get("primary") or {}
    if prim.get("dir"):
        for source_name, output_name in (
            ("sidenotes.json", "sidenotes.json"),
            ("figures.json", "figures.json"),
        ):
            src = SOURCES_DIR / prim["dir"] / source_name
            if src.exists():
                shutil.copy(src, out_dir / output_name)

    range_map = chapter_ranges(spine, english.get("chapters", []))
    book_stats = emit_books(spine, tokens_doc, english, range_map, out_dir, ross,
                            third, overlays, turn_flows)
    analyses_stats = emit_analyses(out_dir)

    # Per-book ordered chapter list for navigation (Work → Book → Chapter).
    chapters_by_book: dict[str, list[dict]] = defaultdict(list)
    for ch in english.get("chapters", []):
        chapters_by_book[str(ch["book"])].append(
            {
                "chapter": ch["chapter"],
                "column": ch["column"],
                "line": ch["line"],
                "bekker": range_map[(ch["book"], ch["chapter"])],
            }
        )
    (out_dir / "chapters.json").write_text(
        json.dumps(chapters_by_book, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    # Section schemes (stephanus) are cited by page+section, not by chapter: the
    # chapters.json above is emitted empty for reader compatibility, and the
    # outline navigator reads sections.json instead.
    if scheme_mod.for_manifest(manifest).has_sections:
        emit_sections(spine, out_dir)

    # Optional per-chapter section titles ({book: {chapter: title}}), emitted
    # when the manifest chapters carry a `title` (e.g. the Isagoge's "Of Genus
    # and Species"). The reader's outline and chapter headings show these in
    # place of a bare "Chapter N"; absent → the file is simply not written.
    titles_by_book: dict[str, dict[str, str]] = defaultdict(dict)
    for ch in english.get("chapters", []):
        if ch.get("title"):
            titles_by_book[str(ch["book"])][str(ch["chapter"])] = ch["title"]
    if titles_by_book:
        (out_dir / "chapter-titles.json").write_text(
            json.dumps(titles_by_book, ensure_ascii=False, indent=1), encoding="utf-8"
        )

    # Bekker column -> owning book(s), with each book's line span in that column.
    # Boundary columns (a book starting mid-column) list more than one book, so a
    # citation like 1103a5 can be resolved to the right book by its line number.
    # A book's lines in a column can have gaps (vulgate lineation: Il. 9 runs
    # ...457, 462...), so each (column, book) lists one range per run of
    # consecutive lines, never one min-max span over the gap.
    col_lines: dict[str, dict[int, set[int]]] = defaultdict(lambda: defaultdict(set))
    for seg in spine["segments"]:
        col_lines[seg["column"]][seg["book"]].update(line["n"] for line in seg["lines"])
    columns_out = {
        col: [
            {"book": b, "lo": lo, "hi": hi}
            for b, ns in sorted(books.items())
            for lo, hi in line_runs(ns)
        ]
        for col, books in col_lines.items()
        if any(books.values())
    }
    (out_dir / "columns.json").write_text(
        json.dumps(columns_out, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    _merge_shared_lsj()
    _merge_shared_cunliffe()
    _merge_shared_cunliffe_t8()

    (out_dir / "search").mkdir(exist_ok=True)
    for f in [
        "greek_lemma.json",
        "greek_form.json",
        "english.json",
        "meta.json",
        "offsets.json",
        "grammar-dict.json",
        "grammar-col.bin",
    ]:
        shutil.copy(BUILD_DIR / "stage6" / f, out_dir / "search" / f)
    # One English index per translation beyond the primary, from the books
    # just written (stage6_search.emit_translation_indexes). Where each scene
    # starts in their words (eng-chapters.json) comes later, from
    # scripts/build-public.mjs, because it follows the reader's scene pages.
    emit_translation_indexes(out_dir)

    work = manifest.data["work"]
    (out_dir / "manifest.json").write_text(
        json.dumps(
            {
                "work": work,
                "books": book_stats,
                "analyses": analyses_stats,
                "lsj": _load("stage5/summary.json"),
                "cunliffe": _load("stage5/cunliffe_summary.json"),
                **({"turn_reconciliation": turn_report} if turn_report else {}),
                **({"prose_flow": prose_report} if prose_report else {}),
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )

    reports = BUILD_DIR / "dist" / "reports"
    reports.mkdir(exist_ok=True)
    for rel in [
        "stage2/validation_report.md",
        "stage2/validation_report.json",
        "stage3/sigla_log.json",
        "stage4/unmatched.json",
        "stage4/summary.json",
        "stage5/missing_lemmata.json",
    ]:
        shutil.copy(BUILD_DIR / rel, reports / Path(rel).name)
    # Verse-line works only: milestone parsing anomalies + coverage holes for
    # both translations (see stage1_perseus_milestone_english). Absent for
    # non-verse-line works, so this copy is conditional.
    # The Kosmos overlay's per-book counts and its non-break marks.
    kosmos_report = BUILD_DIR / "stage1" / "kosmos_report.json"
    if kosmos_report.exists():
        shutil.copy(kosmos_report, reports / f"kosmos_report_{manifest.work_id}.json")
    milestone_report = BUILD_DIR / "stage1" / "milestone_report.json"
    if milestone_report.exists():
        shutil.copy(
            milestone_report, reports / f"milestone_report_{manifest.work_id}.json"
        )
    return out_dir
