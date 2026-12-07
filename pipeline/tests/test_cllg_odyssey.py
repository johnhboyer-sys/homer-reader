"""Von der Mühll's Odyssey as CLLG distributes it (sources/cllg/).

The file is vendored unchanged from a pinned commit; sources/INVENTORY.md
(cllg/) records where it came from. These tests check it is that file, that
it is the TLG's text (wherever a local Diogenes export exists to compare),
and what the build makes of it beside Murray's text.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import Counter

import pytest
from lxml import etree

from homer_pipeline import editions, extract
from homer_pipeline.config import REPO_ROOT, SOURCES_DIR, Manifest
from homer_pipeline.stage1_perseus_greek import _line_text, parse_spine

CLLG = SOURCES_DIR / "cllg" / "tlg0012.tlg002.cllg-grc1.xml"
# Commit 9fbca76986b2167246e4cb2e050c930108ae2c91 of
# gitlab.inria.fr/almanach/cllg/freed-corpus,
# data/tlg0012/tlg002/tlg0012.tlg002.cllg-grc1.xml.
CLLG_SHA256 = "8e92e38b66070eed09be3c4065f608d4cbe5fc8e1624a902d72a3b645d1001d4"


@pytest.fixture(scope="module")
def manifest():
    return Manifest.load(REPO_ROOT / "manifests" / "Odyssey.yaml")


@pytest.fixture(scope="module")
def edition(manifest):
    [e] = [e for e in editions.declared(manifest) if e["id"] == "von-der-muehll"]
    return e


@pytest.fixture(scope="module")
def spine(manifest, edition):
    reference = parse_spine(manifest.perseus_grc(), manifest)
    return reference, editions.build_spine(reference, edition)[0]


def test_the_vendored_file_is_the_pinned_one(edition):
    assert editions.source_file(edition) == CLLG
    assert hashlib.sha256(CLLG.read_bytes()).hexdigest() == CLLG_SHA256


def _verse_lines(path):
    """{book: {n: text}} and {book: title} from a Diogenes or CLLG TEI."""
    lines, titles = {}, {}
    for div in etree.parse(str(path)).iter("{*}div"):
        if (div.get("type") or "").lower() != "book":
            continue
        book = int(div.get("n"))
        lines[book] = {}
        for head in div.iter("{*}head"):
            titles[book] = _line_text(head)
        for el in div.iter("{*}l"):
            n = el.get("n") or ""
            if n.isdigit():
                lines[book][int(n)] = _line_text(el)
            elif n == "t":
                titles[book] = _line_text(el)
    return lines, titles


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()


def test_the_file_is_our_own_tlg_export(manifest):
    """The comparison of 2026-12-07, re-run against a local Diogenes export of
    TLG 0012.002 (python -m homer_pipeline.extract writes one into
    build/export/, which is never committed)."""
    export = extract.exported_xml_path(manifest)
    if not export.exists():
        pytest.skip(f"NO LOCAL TLG EXPORT at {export}: the CLLG file was not compared with the TLG. "
                    "Export it on a machine with the TLG and Diogenes to run this check.")
    tlg, tlg_titles = _verse_lines(export)
    cllg, cllg_titles = _verse_lines(CLLG)
    assert sorted(tlg) == sorted(cllg) == list(range(1, 25))
    for book in tlg:
        assert sorted(tlg[book]) == sorted(cllg[book]), f"book {book}: line numbers differ"
        diff = [n for n in tlg[book] if _norm(tlg[book][n]) != _norm(cllg[book][n])]
        assert not diff, f"book {book}: text differs at {diff[:10]}"
        assert _norm(tlg_titles[book]) == _norm(cllg_titles[book])
    assert sum(map(len, cllg.values())) == 12110


def test_numbering_is_murrays_plus_the_three_lines_he_omits(manifest, spine):
    """Every Murray line is at the same number in von der Mühll; his only
    extra lines are the vulgate numbers the manifest lists as Murray's gaps."""
    reference, ed = spine
    gaps = {(g["book"], g["after"] + 1) for g in manifest.data["expected_line_gaps"]}
    assert gaps == {(10, 456), (16, 101), (23, 48)}
    ref = {(s["book"], l["n"]) for s in reference["segments"] for l in s["lines"]}
    got = {(s["book"], l["n"]) for s in ed["segments"] for l in s["lines"]}
    assert got - ref == gaps and not ref - got
    assert len(got) == 12110


def test_brackets_become_bracketed_lines(spine):
    _, ed = spine
    by = {(s["book"], l["n"]): l for s in ed["segments"] for l in s["lines"]}
    bracketed = sorted(k for k, l in by.items() if l.get("bracketed"))
    assert len(bracketed) == 109
    assert not any("[" in l["text"] or "]" in l["text"] for l in by.values())
    # Runs over several lines bracket every line between (10.368-372).
    assert all(by[(10, n)].get("bracketed") for n in range(368, 373))
    assert not by[(10, 367)].get("bracketed") and not by[(10, 373)].get("bracketed")
    # Two of the lines Murray omits are bracketed; 16.101 is not.
    assert by[(10, 456)].get("bracketed") and by[(23, 48)].get("bracketed")
    assert not by[(16, 101)].get("bracketed")
    runs = sum(1 for (b, n) in bracketed if (b, n - 1) not in set(bracketed) and (b, n + 1) in set(bracketed))
    assert runs == 12


def test_marks_beside_murray(spine):
    """850 lines differ from Murray's in letters, 225 in word division or
    elision only, 3 are added; the other 11,032 differ at most in accents,
    capitals, punctuation or quotation marks, and carry no mark."""
    _, ed = spine
    marks = Counter((l.get("edition") or {}).get("difference") for s in ed["segments"] for l in s["lines"])
    assert marks == {None: 11032, "letters": 850, "division": 225, "added": 3}
    by = {(s["book"], l["n"]): l for s in ed["segments"] for l in s["lines"]}
    assert by[(11, 390)]["text"] == "ἔγνω δ' αἶψ' ἐμὲ κεῖνος, ἐπεὶ ἴδεν ὀφθαλμοῖσι·"
    assert by[(11, 390)]["edition"] == {"reference": "ἔγνω δʼ αἶψʼ ἔμʼ ἐκεῖνος, ἐπεὶ πίεν αἷμα κελαινόν·",
                                        "difference": "letters"}
