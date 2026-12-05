"""Stage 1 Perseus grc2 TEI reader: lineation is sacred."""

from __future__ import annotations

from pathlib import Path

from homer_pipeline.config import Manifest
from homer_pipeline import stage1_perseus_greek as s1
from homer_pipeline import scheme as scheme_mod

FIXTURE = Path(__file__).parent / "fixtures" / "perseus_greek" / "tiny_with_gap.xml"


def _manifest() -> Manifest:
    data = {
        "work": {
            "id": "fixture",
            "title": "Fixture",
            "author": "Homer",
            "tlg_author": "0012",
            "tlg_work": "001",
            "greek_edition": "synthetic",
            "greek_source": "unused.xml",
        },
        "citation": {"scheme": "verse-line"},
        "english": {},
        "books": [
            {"n": 1, "start": "1.1", "end": "1.5"},
            {"n": 2, "start": "2.1", "end": "2.3"},
        ],
        "expected_line_gaps": [{"book": 1, "after": 2, "next": 5}],
        "sources": {
            "tlg_dir_env": "TLG_DIR",
            "tlg_dir_default": ".",
            "diogenes_server": ".",
            "diogenes_data": ".",
        },
    }
    return Manifest(data, Path("Fixture.yaml"))


def test_parse_preserves_verbatim_lineation_including_gap():
    """Numbering 1,2,5 stays 1,2,5 — never renumbered to fill the hole."""
    spine = s1.parse_spine(FIXTURE, _manifest())
    by_book = {s["book"]: s for s in spine["segments"]}
    assert set(by_book) == {1, 2}

    b1 = by_book[1]
    assert b1["column"] == "1"
    assert b1["id"] == "1:1"
    nums = [ln["n"] for ln in b1["lines"]]
    assert nums == [1, 2, 5]
    assert "μῆνιν" in b1["lines"][0]["text"]
    assert "οἰωνοῖσί" in b1["lines"][2]["text"]


def test_parse_sorts_document_order_glitches_by_n():
    """TEI document order may swap lines; spine emits ascending n=."""
    spine = s1.parse_spine(FIXTURE, _manifest())
    b2 = next(s for s in spine["segments"] if s["book"] == 2)
    assert [ln["n"] for ln in b2["lines"]] == [1, 2, 3]
    assert "πλάγχθη" in b2["lines"][1]["text"]
    assert "πολλῶν" in b2["lines"][2]["text"]


def test_validate_line_sequence_honours_declared_gap():
    spine = s1.parse_spine(FIXTURE, _manifest())
    lines_by_book = {
        s["book"]: [ln["n"] for ln in s["lines"]] for s in spine["segments"]
    }
    unexpected = scheme_mod.validate_line_sequence(
        lines_by_book, [{"book": 1, "after": 2, "next": 5}]
    )
    assert unexpected == []

    # Without the declaration the 2→5 jump is a defect.
    assert scheme_mod.validate_line_sequence(lines_by_book, []) == [
        {"book": 1, "after": 2, "next": 5}
    ]


def test_nfc_normalization_and_punctuation_kept():
    spine = s1.parse_spine(FIXTURE, _manifest())
    text = spine["segments"][0]["lines"][1]["text"]
    # Curly apostrophe from the fixture is kept; no NFC corruption of letters.
    assert "μυρίʼ" in text or "μυρί'" in text
    assert "," in text


# --- Text fixes from the printed page (Odyssey: Murray's Loeb, 1919) -------

import copy
import re
import unicodedata

import pytest

REPO = Path(__file__).resolve().parents[2]


def _with_fixes(fixes: list[dict]) -> Manifest:
    m = _manifest()
    data = copy.deepcopy(m.data)
    data["greek_text_fixes"] = fixes
    return Manifest(data, Path("Fixture.yaml"))


def test_text_fix_replaces_only_the_named_line():
    fix = {"book": 2, "line": 3, "find": "ἴδεν", "replace": "ἴδε",
           "page": "p. 1", "printed": "πολλῶν δʼ ἀνθρώπων ἴδε ἄστεα καὶ νόον ἔγνω,"}
    spine = s1.parse_spine(FIXTURE, _with_fixes([fix]))
    b2 = {ln["n"]: ln["text"] for ln in spine["segments"][1]["lines"]}
    assert b2[3] == "πολλῶν δʼ ἀνθρώπων ἴδε ἄστεα καὶ νόον ἔγνω,"
    assert "ἴδεν" not in b2[3]
    # Every other line is untouched.
    plain = {ln["n"]: ln["text"] for ln in s1.parse_spine(FIXTURE, _manifest())["segments"][1]["lines"]}
    assert {n: t for n, t in b2.items() if n != 3} == {n: t for n, t in plain.items() if n != 3}


@pytest.mark.parametrize("fix", [
    {"book": 2, "line": 3, "find": "οὐκ ἔστι", "replace": "x", "page": "p. 1"},   # find absent
    {"book": 2, "line": 1, "find": "πολ", "replace": "x", "page": "p. 1"},        # find twice
    {"book": 1, "line": 3, "find": "μῆνιν", "replace": "x", "page": "p. 1"},      # line absent (gap)
    {"book": 9, "line": 1, "find": "μῆνιν", "replace": "x", "page": "p. 1"},      # book absent
    {"book": 2, "line": 3, "find": "ἴδεν", "replace": "ἴδε"},                     # no page named
])
def test_text_fix_fails_loudly(fix):
    with pytest.raises(ValueError):
        s1.parse_spine(FIXTURE, _with_fixes([fix]))


_APOS = dict.fromkeys(map(ord, "ʼ’'᾿"), "ʼ")
_PUNCT = re.compile(r"[,.;:··!?“”‘«»\"—–-]")


def _words(s: str) -> list[str]:
    """Words only: one elision mark, no punctuation, quotes, accents-on-capitals
    aside (case folded). Accents and breathings stay: they are part of a word."""
    s = unicodedata.normalize("NFC", s)
    s = re.sub(r"(?<=[,.;:·!?])[’‘]", "", s)  # a closing quotation mark, not an elision
    s = s.translate(_APOS)
    s = _PUNCT.sub(" ", s.replace("ʼ", "ʼ "))
    return [w.lower() for w in s.split()]


def test_odyssey_fixes_match_murrays_printed_words():
    """Each Odyssey fix makes the line read, word for word, as Murray's 1919
    page prints it (punctuation, quotation marks and capitals aside)."""
    manifest = Manifest.load(REPO / "manifests" / "Odyssey.yaml")
    fixes = manifest.data.get("greek_text_fixes") or []
    assert len(fixes) == 25
    spine = s1.parse_spine(REPO / "sources" / manifest.data["work"]["greek_source"], manifest)
    text = {(s["book"], ln["n"]): ln["text"] for s in spine["segments"] for ln in s["lines"]}
    for fix in fixes:
        got = text[(fix["book"], fix["line"])]
        assert _words(got) == _words(fix["printed"]), (fix["book"], fix["line"], got)
        assert fix["find"] not in got or fix["find"] in fix["replace"]
        assert re.fullmatch(r"archive\.org/details/\S+ leaf n\d+, p\. \d+", fix["page"]), fix["page"]


def test_line_number_fix_moves_one_line_and_nothing_else():
    m = _manifest()
    data = copy.deepcopy(m.data)
    data["greek_line_number_fixes"] = [{"book": 1, "from": 2, "to": 3, "page": "p. 1"}]
    spine = s1.parse_spine(FIXTURE, Manifest(data, Path("Fixture.yaml")))
    b1 = spine["segments"][0]["lines"]
    assert [ln["n"] for ln in b1] == [1, 3, 5]
    assert "οὐλομένην" in b1[1]["text"]


@pytest.mark.parametrize("fix", [
    {"book": 1, "from": 3, "to": 4, "page": "p. 1"},   # no such line
    {"book": 1, "from": 2, "to": 5, "page": "p. 1"},   # target number taken
    {"book": 1, "from": 2, "to": 3},                   # no page named
])
def test_line_number_fix_fails_loudly(fix):
    m = _manifest()
    data = copy.deepcopy(m.data)
    data["greek_line_number_fixes"] = [fix]
    with pytest.raises(ValueError):
        s1.parse_spine(FIXTURE, Manifest(data, Path("Fixture.yaml")))


def test_odyssey_23_49_is_numbered_as_the_oct_and_murray_number_it():
    """Od. 23: the vulgate (OCT; Murray 1919) numbers νῦν δ' οἱ μὲν δὴ πάντες
    49; 48 (αἵματι καὶ λύθρῳ…) is absent from Murray's text. Perseus called it 48."""
    manifest = Manifest.load(REPO / "manifests" / "Odyssey.yaml")
    spine = s1.parse_spine(REPO / "sources" / manifest.data["work"]["greek_source"], manifest)
    b23 = {ln["n"]: ln["text"] for ln in next(s for s in spine["segments"] if s["book"] == 23)["lines"]}
    assert 48 not in b23
    assert b23[49].startswith("νῦν δʼ οἱ μὲν δὴ πάντες")
    assert b23[47].startswith("κείατʼ") and b23[50].startswith("ἀθρόοι")
    assert {"book": 23, "after": 47, "next": 49} in manifest.data["expected_line_gaps"]
