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
    ("Τίς τ᾿ ἄρ σφωε θεῶν ἔριδι ξυνέηκε μάχεσθαι;", "Τίς τ' ἄρ σφωε θεῶν ἔριδι ξυνέηκε μάχεσθαι;"),
    ("“Τηλέμαχ’, εἰ γάρ κεν σὺ", "Τηλέμαχ', εἰ γάρ κεν σὺ"),
    ("αἴ κεν ἄτερ σπείρου κῆται πολλὰ κτεατίσσας.’", "αἴ κεν ἄτερ σπείρου κῆται πολλὰ κτεατίσσας."),
    ("ἀλλ’ ἄγεθ’, ὡς ἂν ἐγὼν εἴπω, πειθώμεθα πάντες·", "ἀλλ' ἄγεθ', ὡς ἂν ἐγὼν εἴπω, πειθώμεθα πάντες·"),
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
    lambda e, r: r.append({**r[0], "line": 4, "site": "ἡρώων"}),  # a reading on a line to unbracket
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
    assert len(readings) == 836
    marked = [l["edition"]["difference"] for s in spine["segments"] for l in s["lines"] if "edition" in l]
    assert (marked.count("letters") + marked.count("division"), marked.count("added"),
            marked.count("unbracketed")) == (831, 5, 4)
    assert marked.count("letters") == 349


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
    """No quotation marks, ’ ᾿ elision, Greek-block ano teleia (U+0387) or
    question mark (U+037E), or hyphen reach the edition: the tokenizer and the
    reader expect the main text's encoding, which stage 1 makes NFC (U+00B7,
    U+003B). (A hyphen came from a verse the page turns over at the column's
    end, 5.148 and 7.188: layout, not Murray's spelling.)"""
    _, spine, _ = murray
    for s in spine["segments"]:
        for l in s["lines"]:
            if (l.get("edition") or {}).get("difference") in ("letters", "division", "added"):
                assert not set(l["text"]) & set("“”‘’᾿·;-"), (s["book"], l["n"], l["text"])
                assert l["text"] == unicodedata.normalize("NFC", l["text"])


# --- preflight: the emitted edition ------------------------------------------


_READINGS = '{"book": 1, "line": 1, "text": "A"}\n'


def _emitted(tmp_path, record_changes=None, ed_lines=None, scansion=None, unbracket=None, ed_scenes=None):
    """A work dir with one main book and edition 'ed' emitted beside it: line 1
    differs in letters, 3 is added (its scene runs on over it), 4 is
    unbracketed. The manifest sits in <tmp>/manifests/, its readings in
    <tmp>/corpus/, as in the repo."""
    from homer_pipeline.preflight import WorkManifest

    main = {"segments": [{"id": "1:1", "greek": [
        {"n": 1, "text": "a"}, {"n": 2, "text": "b"}, {"n": 4, "text": "d", "bracketed": True}],
        "english": {"text": "e"}}], "apparatus": {"scenes": [{"lines": [1, 2]}, {"lines": [4, 4]}]}}
    ed = {"segments": [{"id": "1:1", "greek": ed_lines if ed_lines is not None else [
        {"n": 1, "text": "A", "edition": {"difference": "letters", "reference": "a"}}, {"n": 2, "text": "b"},
        {"n": 3, "text": "c", "edition": {"difference": "added"}},
        {"n": 4, "text": "d", "edition": {"difference": "unbracketed"}}], "english": {"text": "e"}}],
        "apparatus": {"scenes": ed_scenes if ed_scenes is not None else [{"lines": [1, 3]}, {"lines": [4, 4]}]}}
    (tmp_path / "corpus").mkdir()
    (tmp_path / "corpus" / "r.jsonl").write_text(_READINGS, encoding="utf-8")
    record = {"schema_version": "edition.v1", "id": "ed", "books": 1, "lines": len(ed["segments"][0]["greek"]),
              "marked": {"letters": 1, "added": 1, "unbracketed": 1},
              "readings_sha256": editions.readings_hash(tmp_path / "corpus" / "r.jsonl"),
              **(record_changes or {})}
    d = tmp_path / "ed" / "ed"
    d.mkdir(parents=True)
    (d / "book-01.json").write_text(json.dumps(ed), encoding="utf-8")
    lines = scansion if scansion is not None else {f"1.{n}": {} for n in (1, 2, 3, 4)}
    (d / "scansion-01.json").write_text(json.dumps({"lines": lines}), encoding="utf-8")
    (d / "edition.json").write_text(json.dumps(record), encoding="utf-8")
    manifest = WorkManifest(work_id="fixture", path=tmp_path / "manifests" / "fixture.yaml", data={
        "books": [{"n": 1}], "greek_editions": [{
            "id": "ed", "adds": [{"book": 1, "lines": [3]}], "readings": "corpus/r.jsonl",
            "unbracket": unbracket if unbracket is not None else [{"book": 1, "lines": [4]}]}]})
    loaded = {"book-01.json": main, "manifest.json": {"greekEditions": [{"id": "ed", "path": "ed/ed/"}]}}
    return manifest, loaded


def _edition_problems(tmp_path, **kw):
    from homer_pipeline.preflight import _validate_greek_editions

    manifest, loaded = _emitted(tmp_path, **kw)
    problems: list = []
    _validate_greek_editions(manifest, tmp_path, loaded, problems)
    return [m for _w, _f, m in problems]


def test_preflight_rejects_an_added_verse_in_no_scene(tmp_path):
    from homer_pipeline.preflight import _validate_greek_editions

    manifest, loaded = _emitted(tmp_path)
    path = tmp_path / "ed" / "ed" / "book-01.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["apparatus"]["scenes"] = [{"lines": [1, 2]}, {"lines": [4, 4]}]
    path.write_text(json.dumps(doc), encoding="utf-8")
    problems: list = []
    _validate_greek_editions(manifest, tmp_path, loaded, problems)
    assert "1.3 added verse is in no scene" in [m for _w, _f, m in problems]


def test_scenes_cover_extends_the_scene_before_an_added_verse():
    doc = {"apparatus": {"scenes": [{"lines": [430, 457]}, {"lines": [462, 522]}]}}
    editions._scenes_cover(doc, {458, 459, 460, 461}, "fixture")
    assert [s["lines"] for s in doc["apparatus"]["scenes"]] == [[430, 461], [462, 522]]
    with pytest.raises(ValueError):
        editions._scenes_cover({"apparatus": {"scenes": [{"lines": [1, 2]}]}}, {5}, "fixture")


def test_preflight_accepts_a_whole_edition(tmp_path):
    assert _edition_problems(tmp_path) == []


_A = {"n": 1, "text": "A", "edition": {"difference": "letters", "reference": "a"}}
_B = {"n": 2, "text": "b"}
_C = {"n": 3, "text": "c", "edition": {"difference": "added"}}
_D = {"n": 4, "text": "d", "edition": {"difference": "unbracketed"}}


@pytest.mark.parametrize("kw, expect", [
    ({"ed_lines": [_A, _B, _D]}, "lines differ"),                                   # added verse lost
    ({"ed_lines": [_A, _B, _C, _D, {"n": 5, "text": "e"}]}, "lines differ"),
    ({"ed_lines": [_B, _A, _C, _D]}, "out of order"),
    ({"ed_lines": [{**_A, "text": "a"}, _B, _C, _D]}, "has the main text's words"),
    ({"ed_lines": [_A, {**_B, "text": "B"}, _C, _D]}, "not marked"),
    ({"ed_lines": [_A, _B, _C, {**_D, "bracketed": True}]}, "bracketing differs"),
    ({"ed_lines": [_A, _B, _C, {"n": 4, "text": "d"}]}, "unbracketed mark"),        # declared, not marked
    ({"unbracket": []}, "unbracketed mark"),
    ({"scansion": {"1.1": {}, "1.2": {}, "1.3": {}}}, "has no scansion"),
    ({"record_changes": {"lines": 5}}, "do not match the books"),
    ({"record_changes": {"marked": {"letters": 2, "added": 1, "unbracketed": 1}}}, "do not match the books"),
    ({"record_changes": {"id": "other"}}, "id must match"),
    # Codex's review of PR #87
    ({"ed_scenes": [{"lines": [1, 1]}, {"lines": [2, 3]}, {"lines": [4, 4]}]}, "stale copy"),    # old apparatus
    ({"ed_lines": [_A, _B, {**_C, "edition": {"difference": "division", "reference": "c"}}, _D]},
     "not marked added"),
    ({"ed_lines": [{**_A, "edition": {"difference": "letters", "reference": "x"}}, _B, _C, _D]},
     "reference that is not the main text"),
    ({"ed_lines": [{**_A, "tokens": [{"t": "B", "o": 0}]}, _B, _C, _D]}, "tokens do not match"),
    ({"record_changes": {"readings_sha256": "0" * 64}}, "has changed since"),
    # Grok's read of 504dc6be5
    ({"ed_lines": [_A, _B, _C, {**_D, "text": "D"}]}, "differs from the main text but is not marked"),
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


def test_standalone_apparatus_reemits_the_editions(monkeypatch):
    """`apparatus` rewrites the main books; an edition's copies of them go
    stale unless the edition stage runs after it."""
    import homer_pipeline.__main__ as cli

    calls = []
    monkeypatch.setitem(cli._STAGES, "apparatus", lambda m, allow_partial=False: calls.append("apparatus"))
    monkeypatch.setitem(cli._STAGES, "edition", lambda m: calls.append("edition"))
    cli.main(["apparatus", "--work", "Iliad"])
    assert calls == ["apparatus", "edition"]
    calls.clear()
    # The Odyssey has von der Mühll's text since 2026-12-07.
    cli.main(["apparatus", "--work", "Odyssey"])
    assert calls == ["apparatus", "edition"]


def test_preflight_rejects_an_edition_line_without_tokens_when_the_main_text_has_them(tmp_path):
    from homer_pipeline.preflight import _validate_greek_editions

    manifest, loaded = _emitted(tmp_path)
    for line in loaded["book-01.json"]["segments"][0]["greek"]:
        line["tokens"] = [{"t": line["text"], "o": 0}]
    problems: list = []
    _validate_greek_editions(manifest, tmp_path, loaded, problems)
    assert any("has no tokens" in m for _w, _f, m in problems)


# --- misprints on Murray's page ------------------------------------------------


def test_a_misprint_is_corrected_in_the_edition_and_kept_in_the_record():
    r = copy.deepcopy(READINGS)
    r[0].update(murray="Μῆνιν ἀειδε, θεά,", misprints=[{"printed": "ἀειδε", "corrected": "ἄειδε"}])
    spine = editions.edition_spine(REFERENCE, EDITION, r)
    assert spine["segments"][0]["lines"][0]["text"] == "Μῆνιν ἄειδε, θεά,"
    assert r[0]["murray"] == "Μῆνιν ἀειδε, θεά,"


@pytest.mark.parametrize("change", [
    lambda r: r[0].update(misprints=[{"printed": "ἀειδε", "corrected": "ἄειδε"}]),  # not on the line
    lambda r: r[0].update(murray="μῆνιν ἄειδε θεὰ"),                                # no difference left
    lambda r: r[0].update(murray="μῆνιν ἀειδε θεὰ",
                          misprints=[{"printed": "ἀειδε", "corrected": "ἄειδε"}]),  # none once corrected
])
def test_misprints_and_empty_readings_fail_loudly(change):
    r = copy.deepcopy(READINGS)
    change(r)
    with pytest.raises(ValueError):
        editions.edition_spine(REFERENCE, EDITION, r)


def test_murrays_misprints_are_corrected(murray):
    _, spine, readings = murray
    text = {(s["book"], l["n"]): l["text"] for s in spine["segments"] for l in s["lines"]}
    assert {(r["book"], r["line"]) for r in readings if r.get("misprints")} == {(2, 111), (6, 318), (16, 169), (20, 202)}
    assert "βαρείῃ" in text[(2, 111)] and "διΐφιλος" in text[(6, 318)] and "διΐφιλος" in text[(16, 169)]
    assert "αἴσιμα" in text[(20, 202)]
    # 7.315: once πανταέτηρον is read as πενταέτηρον, Murray agrees with Allen.
    assert (7, 315) not in {(r["book"], r["line"]) for r in readings}


def test_emit_refuses_a_spine_built_from_other_readings(tmp_path, monkeypatch):
    """A standalone `edition` stage after the readings changed would emit the
    old spine under the new file's hash; it must stop instead."""
    from homer_pipeline.config import Manifest

    monkeypatch.setattr(editions, "BUILD_DIR", tmp_path / "build")
    monkeypatch.setattr(editions, "REPO_ROOT", tmp_path)
    (tmp_path / "build" / "stage1").mkdir(parents=True)
    (tmp_path / "build" / "stage3").mkdir(parents=True)
    (tmp_path / "corpus").mkdir()
    (tmp_path / "corpus" / "r.jsonl").write_text(_READINGS, encoding="utf-8")
    manifest = Manifest({"work": {"id": "fixture"}, "greek_editions": [{"id": "ed", "readings": "corpus/r.jsonl"}]},
                        tmp_path / "manifests" / "fixture.yaml")
    editions.spine_path("ed").write_text(json.dumps({"segments": [], "readings_sha256": "0" * 64}), encoding="utf-8")
    editions.tokens_path("ed").write_text(json.dumps({"segments": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="all --work"):
        editions.emit(manifest)


# --- whole editions (`text`): von der Mühll's Odyssey ------------------------


@pytest.mark.parametrize("line, expected", [
    ("[κοῦροι δὲ κρητῆρας ἐπεστέψαντο ποτοῖο.]", ("κοῦροι δὲ κρητῆρας ἐπεστέψαντο ποτοῖο.", True, True)),
    ("[δαιτρὸς δὲ κρειῶν πίνακας παρέθηκεν ἀείρας", ("δαιτρὸς δὲ κρειῶν πίνακας παρέθηκεν ἀείρας", True, False)),
    ("παντοίων, παρὰ δέ σφι τίθει χρύσεια κύπελλα.]", ("παντοίων, παρὰ δέ σφι τίθει χρύσεια κύπελλα.", False, True)),
    ("[πόντον ἐπ' ἀτρύγετον δερκέσκετο δάκρυα λείβων].", ("πόντον ἐπ' ἀτρύγετον δερκέσκετο δάκρυα λείβων.", True, True)),
    ("[ἀλλ' ἕπεο προτέρω, ἵνα τοι πὰρ ξείνια θείω.]\"", ("ἀλλ' ἕπεο προτέρω, ἵνα τοι πὰρ ξείνια θείω.\"", True, True)),
    ("[’κέκλυτέ μευ μύθων, κακά περ πάσχοντες ἑταῖροι·]", ("’κέκλυτέ μευ μύθων, κακά περ πάσχοντες ἑταῖροι·", True, True)),
    ("ἄνδρα μοι ἔννεπε", ("ἄνδρα μοι ἔννεπε", False, False)),
    ("[ἄνδρα]!", ("ἄνδρα!", True, True)),
    ("«[ἄνδρα]»", ("«ἄνδρα»", True, True)),
    ("—[ἄνδρα]", ("—ἄνδρα", True, True)),
])
def test_unbracket(line, expected):
    assert editions._unbracket(line, "x") == expected


@pytest.mark.parametrize("line", ["ἄνδρα [μοι] ἔννεπε", "ἄνδρα μοι] ἔννεπε", "[ἄνδρα] μοι ἔννεπε", "]ἄνδρα[", "ἄνδρα [μοι"])
def test_a_bracket_inside_a_line_stops_the_build(line):
    with pytest.raises(ValueError, match="inside the line"):
        editions._unbracket(line, "x")


def _tei(tmp_path, books: dict[int, list[tuple[str, str]]]):
    body = "".join(f'<div type="book" n="{b}"><head>Τ</head>'
                   + "".join(f'<l n="{n}">{t}<pb/></l>' for n, t in lines) + "</div>"
                   for b, lines in books.items())
    p = tmp_path / "e.xml"
    p.write_text(f'<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body>{body}</body></text></TEI>', encoding="utf-8")
    return p


def test_read_whole_text_brackets_every_line_of_a_run(tmp_path):
    p = _tei(tmp_path, {1: [("1", "α"), ("2", "[β"), ("3", "γ"), ("4", "δ.]"), ("5", "ε")]})
    got = editions.read_whole_text(p)
    assert [(n, v["bracketed"]) for n, v in got[1].items()] == [(1, False), (2, True), (3, True), (4, True), (5, False)]
    assert got[1][4]["text"] == "δ."


@pytest.mark.parametrize("lines, match", [
    ([("1", "[α"), ("2", "β")], "never closes"),
    ([("1", "α]")], "never opened"),
    ([("1", "[α"), ("2", "[β]")], "opens inside the run"),
    ([("1", "α"), ("1", "β")], "twice"),
    ([("t", "α")], "numbered 't'"),
    # An apparatus inside a verse line stops the build (Codex's review).
    ([("1", "<app><lem>ἄνδρα</lem><rdg>ἄνδρες</rdg></app>")], "markup inside a verse line"),
    ([("1", "ἄνδρα<note>x</note>")], "markup inside a verse line"),
    ([("1", "ἄνδρα<pb>νόθος</pb> μοι")], "markup inside a verse line"),
    ([("1", "λό<pb> </pb>γος")], "markup inside a verse line"),
])
def test_read_whole_text_fails_loudly(tmp_path, lines, match):
    with pytest.raises(ValueError, match=match):
        editions.read_whole_text(_tei(tmp_path, {1: lines}))


@pytest.mark.parametrize("vdm, murray, expected", [
    # Elision written ' against ʼ, quotation marks, capitals, punctuation, accents: no mark.
    ("ἀλλ' οὐδ' ὧς ἑτάρους ἐρρύσατο, ἱέμενός περ·", "ἀλλʼ οὐδʼ ὣς ἑτάρους ἐρρύσατο, ἱέμενός περ·", None),
    ("ἐκ τοῦ δ' οὔτ' Ὀδυσῆα\"", "ἐκ τοῦ δʼ οὔτʼ Ὀδυσῆα", None),
    ("Ἄνδρα μοι ἔννεπε, Μοῦσα,", "ἄνδρα μοι ἔννεπε, μοῦσα,", None),
    # Other letters: movable nu, another word (1.2, 11.390).
    ("πλάγχθη, ἐπεὶ Τροίης ἱερὸν πτολίεθρον ἔπερσε·", "πλάγχθη, ἐπεὶ Τροίης ἱερὸν πτολίεθρον ἔπερσεν·", "letters"),
    ("ἔγνω δ' αἶψ' ἐμὲ κεῖνος, ἐπεὶ ἴδεν ὀφθαλμοῖσι·", "ἔγνω δʼ αἶψʼ ἔμʼ ἐκεῖνος, ἐπεὶ πίεν αἷμα κελαινόν·", "letters"),
    # Word division and elision only (1.26, 1.212); -οισ' against -οις.
    ("ἔνθ' ὅ γε τέρπετο δαιτὶ", "ἔνθʼ ὅ γʼ ἐτέρπετο δαιτὶ", "division"),
    ("ἐγὼν ἴδον οὔτ' ἐμὲ κεῖνος.\"", "ἐγὼν ἴδον οὔτʼ ἔμʼ ἐκεῖνος.", "division"),
    ("ἐν μεγάροισ' ἔχεν", "ἐν μεγάροις ἔχεν", "division"),
    # Codex's review of dbfa5bc43: capitals and other punctuation are no difference.
    ("ΛΟΓΟΣ", "λόγος", None),
    ("ἄνδρα!", "ἄνδρα.", None),
    ("«ἄνδρα»", "ἄνδρα", None),
    # Sol's recheck: a ’ that closes a ‘ is a quotation mark, not elision;
    # one with no ‘ before it elides (Murray, 23.283 γήρα’ ὕπο).
    ("‘λόγος’", "λόγος", None),
    ("γήρα' ὕπο", "γήρα’ ὕπο", None),
    # Sol's third read: nested quotations, and a quote mark touching a word.
    ("‘ἔφη ‘λόγος’ μῦθος’", "ἔφη λόγος μῦθος", None),
    ("ἔφη‘λόγος!’", "ἔφη λόγος", None),
])
def test_whole_difference(vdm, murray, expected):
    assert editions.whole_difference(vdm, murray) == expected


def _ref(lines):
    return {"work": "w", "edition": "main", "segments": [
        {"id": "1:1", "book": 1, "column": "1", "lines": [{"n": n, "text": t} for n, t in lines]}]}


def test_whole_spine_marks_differences_adds_and_brackets():
    ref = _ref([(1, "ἄνδρα μοι"), (2, "πλάγχθη ἔπερσεν"), (4, "δ")])
    text = {1: {1: {"text": "Ἄνδρα μοι", "bracketed": False}, 2: {"text": "πλάγχθη ἔπερσε", "bracketed": True},
                3: {"text": "γ", "bracketed": True}, 4: {"text": "δ", "bracketed": False}}}
    sp = editions.whole_spine(ref, {"id": "e", "label": {"full": "E"}, "adds": [{"book": 1, "lines": [3]}]}, text)
    assert sp["segments"][0]["lines"] == [
        {"n": 1, "text": "Ἄνδρα μοι"},
        {"n": 2, "text": "πλάγχθη ἔπερσε", "bracketed": True,
         "edition": {"reference": "πλάγχθη ἔπερσεν", "difference": "letters"}},
        {"n": 3, "text": "γ", "bracketed": True, "edition": {"difference": "added"}},
        {"n": 4, "text": "δ"},
    ]
    assert sp["edition_id"] == "e" and sp["segments"][0]["id"] == "1:1"


@pytest.mark.parametrize("text, adds, match", [
    ({1: {1: {"text": "α", "bracketed": False}}}, [], "lacks the main text's lines"),
    ({1: {1: {"text": "α", "bracketed": False}, 2: {"text": "β", "bracketed": False},
          3: {"text": "γ", "bracketed": False}}}, [], "added verses"),
    ({2: {}}, [], "books"),
])
def test_whole_spine_fails_loudly(text, adds, match):
    with pytest.raises(ValueError, match=match):
        editions.whole_spine(_ref([(1, "α"), (2, "β")]), {"id": "e", "label": {"full": "E"}, "adds": adds}, text)


def _whole_emitted(tmp_path, ed_lines=None, source=None):
    """A work dir with a whole edition 'vm' built from <tmp>/sources/e.xml."""
    from homer_pipeline.preflight import WorkManifest

    _tei(tmp_path, {1: source or [("1", "Α μοι"), ("2", "[β ἔπερσε]"), ("3", "γ")]})
    (tmp_path / "sources").mkdir()
    (tmp_path / "e.xml").rename(tmp_path / "sources" / "e.xml")
    main = {"segments": [{"id": "1:1", "greek": [{"n": 1, "text": "α μοι"}, {"n": 2, "text": "β ἔπερσεν"}],
                          "english": {"text": "e"}}], "apparatus": {"scenes": [{"lines": [1, 2]}]}}
    lines = ed_lines if ed_lines is not None else [
        {"n": 1, "text": "Α μοι"},
        {"n": 2, "text": "β ἔπερσε", "bracketed": True, "edition": {"difference": "letters", "reference": "β ἔπερσεν"}},
        {"n": 3, "text": "γ", "edition": {"difference": "added"}}]
    ed = {"segments": [{"id": "1:1", "greek": lines, "english": {"text": "e"}}],
          "apparatus": {"scenes": [{"lines": [1, 3]}]}}
    d = tmp_path / "ed" / "vm"
    d.mkdir(parents=True)
    (d / "book-01.json").write_text(json.dumps(ed), encoding="utf-8")
    (d / "scansion-01.json").write_text(json.dumps({"lines": {f"1.{n}": {} for n in (1, 2, 3)}}), encoding="utf-8")
    marked: dict = {}
    for l in lines:
        if "edition" in l:
            marked[l["edition"]["difference"]] = marked.get(l["edition"]["difference"], 0) + 1
    (d / "edition.json").write_text(json.dumps({
        "schema_version": "edition.v1", "id": "vm", "books": 1, "lines": len(lines), "marked": marked,
        "readings_sha256": editions.readings_hash(tmp_path / "sources" / "e.xml")}), encoding="utf-8")
    manifest = WorkManifest(work_id="fixture", path=tmp_path / "manifests" / "fixture.yaml", data={
        "books": [{"n": 1}], "greek_editions": [{"id": "vm", "text": "e.xml", "adds": [{"book": 1, "lines": [3]}]}]})
    loaded = {"book-01.json": main, "manifest.json": {"greekEditions": [{"id": "vm", "path": "ed/vm/"}]}}
    problems: list = []
    from homer_pipeline.preflight import _validate_greek_editions
    _validate_greek_editions(manifest, tmp_path, loaded, problems)
    return [m for _w, _f, m in problems]


def test_preflight_accepts_a_whole_text_edition(tmp_path):
    assert _whole_emitted(tmp_path) == []


@pytest.mark.parametrize("lines, expect", [
    ([{"n": 1, "text": "Α μοι"}, {"n": 2, "text": "β ἔπερσε", "edition": {"difference": "letters", "reference": "β ἔπερσεν"}},
      {"n": 3, "text": "γ", "edition": {"difference": "added"}}], "1.2 bracketing differs from its source file's"),
    ([{"n": 1, "text": "Α μοι"}, {"n": 2, "text": "β ἔπερσε", "bracketed": True},
      {"n": 3, "text": "γ", "edition": {"difference": "added"}}], "1.2 difference mark is not the one"),
    ([{"n": 1, "text": "Α μοὶ"}, {"n": 2, "text": "β ἔπερσε", "bracketed": True, "edition": {"difference": "letters", "reference": "β ἔπερσεν"}},
      {"n": 3, "text": "γ", "edition": {"difference": "added"}}], "1.1 is not its source file's line"),
    ([{"n": 1, "text": "Α μοι"}, {"n": 2, "text": "β ἔπερσε", "bracketed": True, "edition": {"difference": "letters", "reference": "x"}},
      {"n": 3, "text": "γ", "edition": {"difference": "added"}}], "1.2 names a reference"),
])
def test_preflight_rejects_a_broken_whole_edition(tmp_path, lines, expect):
    assert any(m.startswith(expect) for m in _whole_emitted(tmp_path, lines))


def test_preflight_rejects_a_whole_edition_missing_a_source_line(tmp_path):
    # The source has 1.4, which neither the emitted book nor the main text has.
    src = [("1", "Α μοι"), ("2", "[β ἔπερσε]"), ("3", "γ"), ("4", "δ")]
    assert any(m.startswith("lines differ from the edition's source file: missing [4]")
               for m in _whole_emitted(tmp_path, source=src))


def test_preflight_rejects_whole_edition_tokens_that_stage_3_would_not_make(tmp_path):
    from homer_pipeline.preflight import _fresh_tokens

    good = _fresh_tokens("Α μοι")
    assert [t["t"] for t in good] == ["Α", "μοι"]
    for tokens in (good[:1], [{**good[0], "k": "wrong"}, good[1]]):
        lines = [{"n": 1, "text": "Α μοι", "tokens": tokens},
                 {"n": 2, "text": "β ἔπερσε", "bracketed": True, "tokens": _fresh_tokens("β ἔπερσε"),
                  "edition": {"difference": "letters", "reference": "β ἔπερσεν"}},
                 {"n": 3, "text": "γ", "tokens": _fresh_tokens("γ"), "edition": {"difference": "added"}}]
        d = tmp_path / f"{len(tokens)}-{tokens[0]['k']}"
        d.mkdir()
        assert "1.1 tokens are not stage 3's tokens of its text" in _whole_emitted(d, lines)


def test_preflight_checks_an_added_verses_tokens(tmp_path):
    from homer_pipeline.preflight import _fresh_tokens

    lines = [{"n": 1, "text": "Α μοι", "tokens": _fresh_tokens("Α μοι")},
             {"n": 2, "text": "β ἔπερσε", "bracketed": True, "tokens": _fresh_tokens("β ἔπερσε"),
              "edition": {"difference": "letters", "reference": "β ἔπερσεν"}},
             {"n": 3, "text": "γ", "tokens": [{"t": "γ", "o": 0, "k": "wrong"}], "edition": {"difference": "added"}}]
    assert "1.3 tokens are not stage 3's tokens of its text" in _whole_emitted(tmp_path, lines)


def test_preflight_rejects_an_edition_book_the_work_does_not_have(tmp_path):
    from homer_pipeline.preflight import _validate_greek_editions

    manifest, loaded = _emitted(tmp_path)
    (tmp_path / "ed" / "ed" / "book-25.json").write_text("{}", encoding="utf-8")
    problems: list = []
    _validate_greek_editions(manifest, tmp_path, loaded, problems)
    assert "book files the work does not have: ['book-25.json']" in [m for _w, _f, m in problems]


def test_preflight_requires_tokens_on_an_added_verse_when_the_main_text_has_them(tmp_path):
    from homer_pipeline.preflight import _validate_greek_editions, _fresh_tokens

    _whole_emitted(tmp_path)  # writes the source, the edition and its record
    main = {"segments": [{"id": "1:1", "greek": [{"n": 1, "text": "α μοι", "tokens": _fresh_tokens("α μοι")},
                                                {"n": 2, "text": "β ἔπερσεν", "tokens": _fresh_tokens("β ἔπερσεν")}],
                          "english": {"text": "e"}}], "apparatus": {"scenes": [{"lines": [1, 2]}]}}
    path = tmp_path / "ed" / "vm" / "book-01.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    for l in doc["segments"][0]["greek"]:
        l["tokens"] = None if l["n"] == 3 else _fresh_tokens(l["text"])
    path.write_text(json.dumps(doc), encoding="utf-8")
    from homer_pipeline.preflight import WorkManifest
    manifest = WorkManifest(work_id="fixture", path=tmp_path / "manifests" / "fixture.yaml", data={
        "books": [{"n": 1}], "greek_editions": [{"id": "vm", "text": "e.xml", "adds": [{"book": 1, "lines": [3]}]}]})
    problems: list = []
    _validate_greek_editions(manifest, tmp_path, {"book-01.json": main, "manifest.json": {
        "greekEditions": [{"id": "vm", "path": "ed/vm/"}]}}, problems)
    assert "1.3 tokens are not stage 3's tokens of its text" in [m for _w, _f, m in problems]
