"""Greek editions beside the main text (homer_pipeline.editions)."""

from __future__ import annotations

import copy
import json
import unicodedata

import pytest

from homer_pipeline import editions, stage1_tlg_iliad
from homer_pipeline.config import REPO_ROOT, Manifest

# --- normalize_line: the edition line in the main text's encoding -----------


@pytest.mark.parametrize("printed, expected", [
    ("Τίς τ᾿ ἄρ σφωε θεῶν ἔριδι ξυνέηκε μάχεσθαι;", "Τίς τ' ἄρ σφωε θεῶν ἔριδι ξυνέηκε μάχεσθαι;"),
    ("“Τηλέμαχ’, εἰ γάρ κεν σὺ", "Τηλέμαχ', εἰ γάρ κεν σὺ"),
    ("αἴ κεν ἄτερ σπείρου κῆται πολλὰ κτεατίσσας.’", "αἴ κεν ἄτερ σπείρου κῆται πολλὰ κτεατίσσας."),
    ("ἀλλ’ ἄγεθ’, ὡς ἂν ἐγὼν εἴπω, πειθώμεθα πάντες·", "ἀλλ' ἄγεθ', ὡς ἂν ἐγὼν εἴπω, πειθώμεθα πάντες·"),
    ("θεῶν αἰειγενετάων.”", "θεῶν αἰειγενετάων."),
    ("‘ἀλλά", "ἀλλά"),
])
def test_normalize_line(printed, expected):
    assert editions.normalize_line(printed) == expected


def test_difference_letters_and_division():
    # 1.350: a different word, so the English can differ.
    assert editions.difference("ἥμενος ἐπὶ θῖν' ἁλὸς πολιῆς, ὁρόων ἐπὶ οἴνοπα πόντον·",
                               "θῖν' ἔφ' ἁλὸς πολιῆς, ὁρόων ἐπ' ἀπείρονα πόντον·") == "letters"
    # 1.54: the same letters divided differently.
    assert editions.difference("τῇ δεκάτῃ δ' ἀγορήνδε καλέσσατο λαὸν Ἀχιλλεύς·",
                               "τῇ δεκάτῃ δ' ἀγορὴν δὲ καλέσσατο λαὸν Ἀχιλλεύς·") == "division"


# --- edition_spine on a small spine -----------------------------------------

REFERENCE = {
    "work": "fixture",
    "segments": [
        {"id": "1:1", "book": 1, "column": "1", "lines": [
            {"n": 1, "text": "μῆνιν ἄειδε θεὰ"},
            {"n": 2, "text": "οὐλομένην, ἣ μυρί'"},
            {"n": 4, "text": "ἡρώων", "bracketed": True, "sigla": "⸖"},
        ]},
    ],
}
EDITION = {"id": "ed", "adds": [{"book": 1, "lines": [3]}], "unbracket": [{"book": 1, "lines": [4]}]}
READINGS = [
    {"book": 1, "line": 1, "kind": "words", "murray": "Μῆνιν ἄειδε, θεά,", "site": "μῆνιν ἄειδε θεὰ",
     "murray_footnote": None},
    {"book": 1, "line": 3, "kind": "murray-adds", "murray": "πολλὰς δ’ ἰφθίμους", "site": None,
     "murray_footnote": "Line 3 is omitted in most MSS."},
]


def test_edition_spine_applies_readings_adds_and_unbrackets():
    spine = editions.edition_spine(REFERENCE, EDITION, READINGS)
    lines = spine["segments"][0]["lines"]
    assert [l["n"] for l in lines] == [1, 2, 3, 4]
    assert lines[0]["text"] == "Μῆνιν ἄειδε, θεά,"
    assert lines[0]["edition"] == {"reference": "μῆνιν ἄειδε θεὰ", "difference": "division"}
    assert "edition" not in lines[1] and lines[1]["text"] == "οὐλομένην, ἣ μυρί'"
    assert lines[2] == {"n": 3, "text": "πολλὰς δ' ἰφθίμους",
                        "edition": {"difference": "added", "note": "Line 3 is omitted in most MSS."}}
    assert "bracketed" not in lines[3] and lines[3]["sigla"] == "⸖"
    assert lines[3]["edition"] == {"difference": "unbracketed"}
    # The reference spine is not touched.
    assert REFERENCE["segments"][0]["lines"][0]["text"] == "μῆνιν ἄειδε θεὰ"
    assert REFERENCE["segments"][0]["lines"][2]["bracketed"] is True


@pytest.mark.parametrize("change", [
    lambda e, r: r[0].update(site="μῆνιν ἄειδε θεὰ."),           # main text moved under the reading
    lambda e, r: r[0].update(line=9),                             # no such line
    lambda e, r: r[1].update(line=2),                             # an added verse the main text has
    lambda e, r: e.update(adds=[]),                               # an added verse not declared
    lambda e, r: e.update(unbracket=[{"book": 1, "lines": [2]}]), # not bracketed
    lambda e, r: r[0].update(kind="accents"),                     # unknown kind
])
def test_edition_spine_fails_loudly(change):
    e, r = copy.deepcopy(EDITION), copy.deepcopy(READINGS)
    change(e, r)
    with pytest.raises(ValueError):
        editions.edition_spine(REFERENCE, e, r)


# --- the real Murray edition of the Iliad -------------------------------------


@pytest.fixture(scope="module")
def murray():
    m = Manifest.for_work("Iliad")
    [edition] = m.data["greek_editions"]
    reference = stage1_tlg_iliad.parse_rows(stage1_tlg_iliad.read_lines(m), m)
    readings = editions.load_readings(REPO_ROOT / edition["readings"])
    return reference, editions.edition_spine(reference, edition, readings), readings


def test_murray_readings_apply_to_the_committed_main_text(murray):
    reference, spine, readings = murray
    assert len(readings) == 843
    marked = [l["edition"]["difference"] for s in spine["segments"] for l in s["lines"] if "edition" in l]
    assert (marked.count("letters") + marked.count("division"), marked.count("added"),
            marked.count("unbracketed")) == (838, 5, 4)
    assert marked.count("letters") == 356


def test_murray_line_set_is_the_main_text_plus_his_five_verses(murray):
    reference, spine, _ = murray
    ref = {(s["book"], l["n"]) for s in reference["segments"] for l in s["lines"]}
    ed = {(s["book"], l["n"]) for s in spine["segments"] for l in s["lines"]}
    assert ed - ref == {(9, 458), (9, 459), (9, 460), (9, 461), (14, 269)}
    assert ref <= ed


def test_murray_model_lines(murray):
    _, spine, _ = murray
    text = {(s["book"], l["n"]): l for s in spine["segments"] for l in s["lines"]}
    assert "ἐπὶ οἴνοπα πόντον" in text[(1, 350)]["text"]
    assert text[(1, 350)]["edition"]["difference"] == "letters"
    assert "ἀπείρονα" in text[(1, 350)]["edition"]["reference"]
    assert "bracketed" not in text[(8, 548)]
    assert "Plutarch" in text[(9, 458)]["edition"]["note"]


def test_murray_lines_use_the_main_texts_marks(murray):
    """No quotation marks, ’ ᾿ elision, middle dot, Latin semicolon or hyphen
    reach the edition: the tokenizer and the reader expect the main text's
    encoding. (A hyphen came from a verse the page turns over at the column's
    end, 5.148 and 7.188: layout, not Murray's spelling.)"""
    _, spine, _ = murray
    for s in spine["segments"]:
        for l in s["lines"]:
            if (l.get("edition") or {}).get("difference") in ("letters", "division", "added"):
                assert not set(l["text"]) & set("“”‘’᾿·;-"), (s["book"], l["n"], l["text"])
                assert l["text"] == unicodedata.normalize("NFC", l["text"].replace("·", "·").replace(";", ";")) \
                    .replace("·", "·").replace(";", ";")


# --- preflight: the emitted edition ------------------------------------------


def _emitted(tmp_path, record_changes=None, ed_lines=None):
    """A work dir with one main book and edition 'ed' emitted beside it."""
    from homer_pipeline.preflight import WorkManifest

    main = {"segments": [{"id": "1:1", "greek": [{"n": 1}, {"n": 2}, {"n": 4}]}]}
    ed = {"segments": [{"id": "1:1", "greek": ed_lines if ed_lines is not None else [
        {"n": 1, "edition": {"difference": "letters"}}, {"n": 2},
        {"n": 3, "edition": {"difference": "added"}}, {"n": 4}]}]}
    record = {"schema_version": "edition.v1", "id": "ed", "books": 1, "lines": 4,
              "marked": {"letters": 1, "added": 1}, **(record_changes or {})}
    d = tmp_path / "ed" / "ed"
    d.mkdir(parents=True)
    (d / "book-01.json").write_text(json.dumps(ed), encoding="utf-8")
    (d / "scansion-01.json").write_text("{}", encoding="utf-8")
    (d / "edition.json").write_text(json.dumps(record), encoding="utf-8")
    manifest = WorkManifest(work_id="fixture", path=tmp_path / "fixture.yaml", data={
        "books": [{"n": 1}], "greek_editions": [{"id": "ed", "adds": [{"book": 1, "lines": [3]}]}]})
    loaded = {"book-01.json": main, "manifest.json": {"greekEditions": [{"id": "ed", "path": "ed/ed/"}]}}
    return manifest, loaded


def _edition_problems(tmp_path, **kw):
    from homer_pipeline.preflight import _validate_greek_editions

    manifest, loaded = _emitted(tmp_path, **kw)
    problems: list = []
    _validate_greek_editions(manifest, tmp_path, loaded, problems)
    return [m for _w, _f, m in problems]


def test_preflight_accepts_a_whole_edition(tmp_path):
    assert _edition_problems(tmp_path) == []


@pytest.mark.parametrize("kw, expect", [
    ({"ed_lines": [{"n": 1}, {"n": 2}, {"n": 4}]}, "lines differ"),               # added verse lost
    ({"ed_lines": [{"n": 1}, {"n": 2}, {"n": 3}, {"n": 4}, {"n": 5}]}, "lines differ"),
    ({"record_changes": {"lines": 5}}, "do not match the books"),
    ({"record_changes": {"marked": {"letters": 2, "added": 1}}}, "do not match the books"),
    ({"record_changes": {"id": "other"}}, "id must match"),
])
def test_preflight_rejects_a_broken_edition(tmp_path, kw, expect):
    assert any(expect in m for m in _edition_problems(tmp_path, **kw))


def test_preflight_rejects_undeclared_and_unlisted_editions(tmp_path):
    from homer_pipeline.preflight import _validate_greek_editions

    manifest, loaded = _emitted(tmp_path)
    (tmp_path / "ed" / "stray").mkdir()
    loaded["manifest.json"] = {"greekEditions": []}
    problems: list = []
    _validate_greek_editions(manifest, tmp_path, loaded, problems)
    messages = [m for _w, _f, m in problems]
    assert any("not declared" in m for m in messages)
    assert any("no entry with path ed/ed/" in m for m in messages)
