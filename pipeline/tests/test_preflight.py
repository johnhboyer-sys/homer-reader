import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from homer_pipeline.preflight import (
    WorkManifest,
    _validate_manifest_schema,
    _validate_overlay_bekker,
    _validate_third_bekker,
)


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "pipeline" / "tests" / "fixtures" / "preflight"
MANIFESTS = ROOT / "manifests"


def _load_manifest(name: str) -> dict:
    return yaml.safe_load((MANIFESTS / name).read_text(encoding="utf-8"))


def _schema_problems(data: dict, name: str = "Euthyphro.yaml") -> list[str]:
    manifest = WorkManifest(work_id=data["work"]["id"], path=MANIFESTS / name, data=data)
    problems: list = []
    _validate_manifest_schema(manifest, problems)
    return [message for _work, _file, message in problems]


def _run_preflight(name: str) -> subprocess.CompletedProcess[str]:
    fixture = FIXTURES / name
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "homer_pipeline.preflight",
            str(fixture / "data"),
            str(fixture / "manifests"),
        ],
        cwd=ROOT / "pipeline",
        text=True,
        capture_output=True,
        check=False,
    )


def test_preflight_valid_fixture_passes():
    result = _run_preflight("valid")

    assert result.returncode == 0, result.stdout + result.stderr
    assert "preflight ok:" in result.stdout


def test_preflight_broken_fixture_reports_bekker_order_and_dangling_reference():
    result = _run_preflight("broken")

    assert result.returncode != 0
    output = result.stdout + result.stderr
    assert "Greek Bekker lines are out of order" in output
    assert "chapter '1' has dangling Bekker anchor 1094a5" in output


def test_preflight_schema_accepts_real_homer_manifests():
    # Verse-line manifests: no bekker_range/chapters/section_spine; books bounded
    # by book.line refs; expected_line_gaps use {book, after, next}.
    assert _schema_problems(_load_manifest("Iliad.yaml"), "Iliad.yaml") == []
    assert _schema_problems(_load_manifest("Odyssey.yaml"), "Odyssey.yaml") == []


def test_preflight_schema_rejects_bad_verse_ref():
    data = _load_manifest("Iliad.yaml")
    data["books"][0]["start"] = "1a1"  # Bekker-shaped, not book.line
    problems = _schema_problems(data, "Iliad.yaml")
    assert any("books[0].start must be a verse book.line ref" in p for p in problems)


def _apparatus_manifest() -> "WorkManifest":
    from homer_pipeline.preflight import WorkManifest

    return WorkManifest(
        work_id="testwork",
        path=MANIFESTS / "Iliad.yaml",
        data={"books": [{"n": 1, "start": "1.1", "end": "1.10"}], "expected_line_gaps": []},
    )


def _stub_epithets(data_dir, work_id: str = "testwork") -> None:
    # _validate_apparatus_epithets_emitted and _validate_apparatus_vocab_emitted
    # each require build/dist/<work>/{epithets,vocab}.json to exist for every
    # verse work; tests that aren't exercising THOSE checks stub both out so
    # they stay focused on what they actually test.
    # _validate_apparatus_scansion_emitted is per-book (scansion-<NN>.json)
    # and only fires for a book whose book-<NN>.json is physically on disk in
    # data_dir -- none of these tests write one there (they pass a `loaded`
    # dict in memory instead), so it stays inert without a stub.
    work_dir = data_dir / work_id
    work_dir.mkdir(parents=True, exist_ok=True)
    (work_dir / "epithets.json").write_text("{}", encoding="utf-8")
    (work_dir / "vocab.json").write_text("{}", encoding="utf-8")


def test_validate_apparatus_skips_books_with_no_apparatus_yet(tmp_path):
    from homer_pipeline.preflight import _validate_apparatus

    _stub_epithets(tmp_path)
    problems: list = []
    _validate_apparatus(_apparatus_manifest(), tmp_path, {"book-01.json": {"book": 1}}, problems)
    assert problems == []


def test_validate_apparatus_accepts_clean_apparatus(tmp_path):
    from homer_pipeline.preflight import _validate_apparatus

    _stub_epithets(tmp_path)
    loaded = {
        "book-01.json": {
            "book": 1,
            "apparatus": {
                "argument": "A clean argument.",
                "who": ["A"],
                "draft": True,
                "scenes": [
                    {"lines": [1, 10], "summary": "ok", "location": "x", "dayNumber": 1}
                ],
            },
        }
    }
    problems: list = []
    _validate_apparatus(_apparatus_manifest(), tmp_path, loaded, problems)
    assert problems == []


def test_validate_apparatus_fails_loudly_on_missing_draft_flag_and_coverage_hole(tmp_path):
    from homer_pipeline.preflight import _validate_apparatus

    _stub_epithets(tmp_path)
    loaded = {
        "book-01.json": {
            "book": 1,
            "apparatus": {
                "argument": "A clean argument.",
                "scenes": [
                    {"lines": [1, 4], "summary": "ok", "location": "x", "dayNumber": 1},
                    {"lines": [6, 10], "summary": "ok", "location": "x", "dayNumber": 1},
                ],
            },
        }
    }
    problems: list = []
    _validate_apparatus(_apparatus_manifest(), tmp_path, loaded, problems)
    messages = [p[2] for p in problems]
    assert any("draft flag" in m for m in messages)
    assert any("coverage hole" in m for m in messages)


# ── Gate-4 hardening: apparatus/scenes/<work>.json coverage vs. the emit ────


def _scene(lo, hi, summary="A short factual summary of the scene.", location="camp", day=1):
    return {"lines": [lo, hi], "summary": summary, "location": location, "dayNumber": day}


def _canonical_scenes_doc(book_n: int = 1) -> dict:
    return {
        "work": "testwork",
        "status": "draft",
        "books": [
            {
                "book": book_n,
                "status": "draft",
                "argument": "A clean argument.",
                "where": ["Troy"],
                "who": ["A"],
                "days": "1",
                "scenes": [_scene(1, 10)],
            }
        ],
    }


def test_apparatus_scenes_coverage_passes_when_emit_matches_canonical(tmp_path, monkeypatch):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import _validate_apparatus_scenes_coverage

    scenes_dir = tmp_path / "scenes"
    scenes_dir.mkdir()
    canonical = _canonical_scenes_doc()
    (scenes_dir / "testwork.json").write_text(json.dumps(canonical), encoding="utf-8")
    monkeypatch.setattr(apparatus_scenes, "SCENES_DIR", scenes_dir)

    expected_scenes = apparatus_scenes.emit_book_apparatus(canonical["books"][0])["scenes"]
    loaded = {
        "book-01.json": {
            "book": 1,
            "apparatus": {"argument": "A clean argument.", "draft": True, "scenes": expected_scenes},
        }
    }
    problems: list = []
    _validate_apparatus_scenes_coverage(_apparatus_manifest(), loaded, problems)
    assert problems == []


def test_apparatus_scenes_coverage_fails_when_canonical_omits_manifest_book(
    tmp_path, monkeypatch
):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import WorkManifest, _validate_apparatus_scenes_coverage

    scenes_dir = tmp_path / "scenes"
    scenes_dir.mkdir()
    canonical = _canonical_scenes_doc()
    (scenes_dir / "testwork.json").write_text(json.dumps(canonical), encoding="utf-8")
    monkeypatch.setattr(apparatus_scenes, "SCENES_DIR", scenes_dir)
    manifest = WorkManifest(
        work_id="testwork",
        path=MANIFESTS / "Iliad.yaml",
        data={
            "books": [
                {"n": 1, "start": "1.1", "end": "1.10"},
                {"n": 2, "start": "2.1", "end": "2.6"},
            ],
            "expected_line_gaps": [],
        },
    )
    expected_scenes = apparatus_scenes.emit_book_apparatus(canonical["books"][0])["scenes"]
    loaded = {
        "book-01.json": {
            "book": 1,
            "apparatus": {"argument": "A clean argument.", "draft": True, "scenes": expected_scenes},
        }
    }
    problems: list = []

    _validate_apparatus_scenes_coverage(manifest, loaded, problems)

    assert [problem[2] for problem in problems] == [
        "canonical scenes cover 1/2 manifest books; missing books: [2]"
    ]


def test_apparatus_scenes_coverage_fails_when_emitted_book_missing_apparatus(tmp_path, monkeypatch):
    # Reproduces the Gate-4 incident: canonical scenes.json covers book 1, but
    # the emitted book file carries no apparatus at all (a rebuild that
    # silently skipped the apparatus merge/emit stage).
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import _validate_apparatus_scenes_coverage

    scenes_dir = tmp_path / "scenes"
    scenes_dir.mkdir()
    (scenes_dir / "testwork.json").write_text(json.dumps(_canonical_scenes_doc()), encoding="utf-8")
    monkeypatch.setattr(apparatus_scenes, "SCENES_DIR", scenes_dir)

    loaded = {"book-01.json": {"book": 1, "segments": []}}  # no "apparatus" key
    problems: list = []
    _validate_apparatus_scenes_coverage(_apparatus_manifest(), loaded, problems)
    messages = [p[2] for p in problems]
    assert any("missing or empty" in m for m in messages)


def test_apparatus_scenes_coverage_fails_when_emitted_scenes_diverge_from_canonical(tmp_path, monkeypatch):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import _validate_apparatus_scenes_coverage

    scenes_dir = tmp_path / "scenes"
    scenes_dir.mkdir()
    (scenes_dir / "testwork.json").write_text(json.dumps(_canonical_scenes_doc()), encoding="utf-8")
    monkeypatch.setattr(apparatus_scenes, "SCENES_DIR", scenes_dir)

    loaded = {
        "book-01.json": {
            "book": 1,
            "apparatus": {
                "argument": "Stale.",
                "draft": True,
                "scenes": [_scene(1, 10, summary="A stale, wrong summary.")],
            },
        }
    }
    problems: list = []
    _validate_apparatus_scenes_coverage(_apparatus_manifest(), loaded, problems)
    messages = [p[2] for p in problems]
    assert any("does not match" in m for m in messages)


def test_apparatus_scenes_coverage_noop_when_no_canonical_file(tmp_path, monkeypatch):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import _validate_apparatus_scenes_coverage

    monkeypatch.setattr(apparatus_scenes, "SCENES_DIR", tmp_path / "no-such-dir")
    problems: list = []
    _validate_apparatus_scenes_coverage(_apparatus_manifest(), {}, problems)
    assert problems == []


# ── speeches.json / epithets.json / characters.json / repetitions.json ─────


def test_apparatus_speeches_emitted_fails_when_source_exists_but_copy_missing(tmp_path, monkeypatch):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import _validate_apparatus_speeches_emitted

    apparatus_dir = tmp_path / "apparatus"
    (apparatus_dir / "speeches").mkdir(parents=True)
    (apparatus_dir / "speeches" / "testwork.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(apparatus_scenes, "APPARATUS_DIR", apparatus_dir)

    data_dir = tmp_path / "data"
    (data_dir / "testwork").mkdir(parents=True)
    problems: list = []
    _validate_apparatus_speeches_emitted(_apparatus_manifest(), data_dir, problems)
    messages = [p[2] for p in problems]
    assert any("was not copied" in m for m in messages)


def test_apparatus_speeches_emitted_passes_when_copied(tmp_path, monkeypatch):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import _validate_apparatus_speeches_emitted

    apparatus_dir = tmp_path / "apparatus"
    (apparatus_dir / "speeches").mkdir(parents=True)
    (apparatus_dir / "speeches" / "testwork.json").write_text("[]", encoding="utf-8")
    monkeypatch.setattr(apparatus_scenes, "APPARATUS_DIR", apparatus_dir)

    data_dir = tmp_path / "data"
    (data_dir / "testwork").mkdir(parents=True)
    (data_dir / "testwork" / "speeches.json").write_text("[]", encoding="utf-8")
    problems: list = []
    _validate_apparatus_speeches_emitted(_apparatus_manifest(), data_dir, problems)
    assert problems == []


def test_apparatus_epithets_emitted_fails_when_missing(tmp_path):
    from homer_pipeline.preflight import _validate_apparatus_epithets_emitted

    data_dir = tmp_path / "data"
    (data_dir / "testwork").mkdir(parents=True)
    problems: list = []
    _validate_apparatus_epithets_emitted(_apparatus_manifest(), data_dir, problems)
    messages = [p[2] for p in problems]
    assert any("epithets.json was not emitted" in m for m in messages)


def test_apparatus_scansion_emitted_fails_when_missing(tmp_path):
    from homer_pipeline.preflight import _validate_apparatus_scansion_emitted

    data_dir = tmp_path / "data"
    work_dir = data_dir / "testwork"
    work_dir.mkdir(parents=True)
    # book-01.json IS present (the stage's input exists), but no
    # scansion-01.json was emitted for it -- that's the failure this checks.
    (work_dir / "book-01.json").write_text('{"book": 1}', encoding="utf-8")
    problems: list = []
    _validate_apparatus_scansion_emitted(_apparatus_manifest(), data_dir, problems)
    messages = [p[2] for p in problems]
    assert any("scansion-01.json was not emitted" in m for m in messages)


def test_apparatus_scansion_emitted_skips_books_with_no_book_file_yet(tmp_path):
    from homer_pipeline.preflight import _validate_apparatus_scansion_emitted

    data_dir = tmp_path / "data"
    (data_dir / "testwork").mkdir(parents=True)
    problems: list = []
    _validate_apparatus_scansion_emitted(_apparatus_manifest(), data_dir, problems)
    assert problems == []


def test_apparatus_scansion_emitted_passes_when_present(tmp_path):
    from homer_pipeline.preflight import _validate_apparatus_scansion_emitted

    data_dir = tmp_path / "data"
    work_dir = data_dir / "testwork"
    work_dir.mkdir(parents=True)
    (work_dir / "book-01.json").write_text('{"book": 1}', encoding="utf-8")
    (work_dir / "scansion-01.json").write_text(
        '{"work": "testwork", "book": 1, "lines": {}}', encoding="utf-8"
    )
    problems: list = []
    _validate_apparatus_scansion_emitted(_apparatus_manifest(), data_dir, problems)
    assert problems == []


def test_apparatus_vocab_emitted_fails_when_missing(tmp_path):
    from homer_pipeline.preflight import _validate_apparatus_vocab_emitted

    data_dir = tmp_path / "data"
    (data_dir / "testwork").mkdir(parents=True)
    problems: list = []
    _validate_apparatus_vocab_emitted(_apparatus_manifest(), data_dir, problems)
    messages = [p[2] for p in problems]
    assert any("vocab.json was not emitted" in m for m in messages)


def test_apparatus_vocab_emitted_passes_when_present(tmp_path):
    from homer_pipeline.preflight import _validate_apparatus_vocab_emitted

    data_dir = tmp_path / "data"
    work_dir = data_dir / "testwork"
    work_dir.mkdir(parents=True)
    (work_dir / "vocab.json").write_text('{"status": "draft", "books": {}}', encoding="utf-8")
    problems: list = []
    _validate_apparatus_vocab_emitted(_apparatus_manifest(), data_dir, problems)
    assert problems == []


def test_validate_global_apparatus_emits_flags_missing_characters_and_repetitions(tmp_path, monkeypatch):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import WorkManifest, _validate_global_apparatus_emits

    apparatus_dir = tmp_path / "apparatus"
    apparatus_dir.mkdir()
    (apparatus_dir / "characters.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(apparatus_scenes, "APPARATUS_DIR", apparatus_dir)

    manifest = WorkManifest(
        work_id="iliad",
        path=MANIFESTS / "Iliad.yaml",
        data={"citation": {"scheme": "verse-line"}, "books": []},
    )
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    problems: list = []
    _validate_global_apparatus_emits(data_dir, [manifest], problems)
    messages = [p[2] for p in problems]
    assert any("characters.json exists but was not copied" in m for m in messages)
    assert any("repetitions.json was not emitted" in m for m in messages)


# ── Phase P7a: scene.places[] referential integrity against places.json ────


def _write_places_json(apparatus_dir: Path, ids: list[str]) -> None:
    doc = {"places": [{"id": pid, "name": pid.title(), "coords": [0, 0]} for pid in ids]}
    (apparatus_dir / "places.json").write_text(json.dumps(doc), encoding="utf-8")


def _write_canonical_scenes(scenes_dir: Path, work_id: str, places: list[str]) -> None:
    scenes_dir.mkdir(exist_ok=True)
    scene = _scene(1, 10)
    scene["places"] = places
    doc = {
        "work": work_id, "status": "draft",
        "books": [{"book": 1, "argument": "A.", "where": ["Troy"], "who": ["A"],
                   "days": "1", "scenes": [scene]}],
    }
    (scenes_dir / f"{work_id}.json").write_text(json.dumps(doc), encoding="utf-8")


def test_global_apparatus_emits_accepts_scene_places_that_resolve(tmp_path, monkeypatch):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import WorkManifest, _validate_global_apparatus_emits

    apparatus_dir = tmp_path / "apparatus"
    apparatus_dir.mkdir()
    _write_places_json(apparatus_dir, ["troy", "olympus"])
    monkeypatch.setattr(apparatus_scenes, "APPARATUS_DIR", apparatus_dir)
    scenes_dir = tmp_path / "scenes"
    _write_canonical_scenes(scenes_dir, "iliad", ["troy", "olympus"])
    monkeypatch.setattr(apparatus_scenes, "SCENES_DIR", scenes_dir)

    manifest = WorkManifest(
        work_id="iliad", path=MANIFESTS / "Iliad.yaml",
        data={"citation": {"scheme": "verse-line"}, "books": []},
    )
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    problems: list = []
    _validate_global_apparatus_emits(data_dir, [manifest], problems)
    messages = [p[2] for p in problems]
    assert not any("places id" in m for m in messages)


def test_global_apparatus_emits_flags_dangling_scene_place_id(tmp_path, monkeypatch):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import WorkManifest, _validate_global_apparatus_emits

    apparatus_dir = tmp_path / "apparatus"
    apparatus_dir.mkdir()
    _write_places_json(apparatus_dir, ["troy"])
    monkeypatch.setattr(apparatus_scenes, "APPARATUS_DIR", apparatus_dir)
    scenes_dir = tmp_path / "scenes"
    _write_canonical_scenes(scenes_dir, "iliad", ["troy", "no-such-place"])
    monkeypatch.setattr(apparatus_scenes, "SCENES_DIR", scenes_dir)

    manifest = WorkManifest(
        work_id="iliad", path=MANIFESTS / "Iliad.yaml",
        data={"citation": {"scheme": "verse-line"}, "books": []},
    )
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    problems: list = []
    _validate_global_apparatus_emits(data_dir, [manifest], problems)
    messages = [p[2] for p in problems]
    matches = [m for m in messages if "no-such-place" in m]
    assert len(matches) == 1
    assert "book 1" in matches[0]
    assert "1-10" in matches[0]


def test_validate_global_apparatus_emits_skips_non_verse_corpora(tmp_path, monkeypatch):
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import WorkManifest, _validate_global_apparatus_emits

    apparatus_dir = tmp_path / "apparatus"
    apparatus_dir.mkdir()
    (apparatus_dir / "characters.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(apparatus_scenes, "APPARATUS_DIR", apparatus_dir)

    manifest = WorkManifest(work_id="EN", path=MANIFESTS / "Iliad.yaml", data={"books": []})
    problems: list = []
    _validate_global_apparatus_emits(tmp_path / "data", [manifest], problems)
    assert problems == []


# ── vulgate-numbering verifier: runs as part of preflight's book walk ──────


def _numbering_manifest(expected_gaps: list | None = None) -> "WorkManifest":
    from homer_pipeline.preflight import WorkManifest

    return WorkManifest(
        work_id="testwork",
        path=MANIFESTS / "Iliad.yaml",
        data={
            "books": [{"n": 1, "start": "1.1", "end": "1.10"}],
            "expected_line_gaps": expected_gaps or [],
        },
    )


def _numbering_doc(lines: list[int]) -> dict:
    return {
        "book": 1,
        "segments": [
            {
                "id": "1.1",
                "column": "1",
                "greek": [{"n": n, "tokens": []} for n in lines],
            }
        ],
    }


def test_preflight_flags_undeclared_verse_numbering_gap():
    from homer_pipeline.preflight import _validate_books

    loaded = {"book-01.json": _numbering_doc([1, 2, 5, 6])}
    problems: list = []
    _validate_books(_numbering_manifest(), loaded, problems, verse=True)
    messages = [p[2] for p in problems]
    assert any("unexpected verse gap 2 -> 5" in m for m in messages)


def test_preflight_honours_declared_verse_numbering_gap():
    from homer_pipeline.preflight import _validate_books

    loaded = {"book-01.json": _numbering_doc([1, 2, 5, 6])}
    manifest = _numbering_manifest([{"book": 1, "after": 2, "next": 5}])
    expected_gaps = {("1", 2, 5)}
    problems: list = []
    _validate_books(manifest, loaded, problems, expected_gaps=expected_gaps, verse=True)
    messages = [p[2] for p in problems]
    assert not any("verse gap" in m for m in messages)


# ── alignment coverage: Murray/Butler tick counts and the floor check ──────


def _book_with_ticks(book_n: int, murray_ticks: int, butler_ticks: int, pope_ticks: int = 0) -> dict:
    return {
        "book": book_n,
        "segments": [
            {
                "id": f"{book_n}.1",
                "column": str(book_n),
                "english": {"bekker": [{"n": i + 1, "offset": i, "real": True} for i in range(murray_ticks)]},
                "ross": [
                    {"bekker": [{"n": i + 1, "offset": i, "real": True} for i in range(butler_ticks)]}
                ],
                "third": [
                    {"bekker": [{"n": i + 1, "offset": i, "real": True} for i in range(pope_ticks)]}
                ],
            }
        ],
    }


def test_translation_tick_counts_reads_bekker_marker_lists(tmp_path):
    from homer_pipeline.preflight import translation_tick_counts

    work_dir = tmp_path / "testwork"
    work_dir.mkdir()
    (work_dir / "book-01.json").write_text(
        json.dumps(_book_with_ticks(1, 5, 3, pope_ticks=2)), encoding="utf-8"
    )
    counts = translation_tick_counts(tmp_path, "testwork")
    assert counts == {1: {"murray": 5, "butler": 3, "pope": 2}}


def test_translation_tick_counts_empty_for_missing_work_dir(tmp_path):
    from homer_pipeline.preflight import translation_tick_counts

    assert translation_tick_counts(tmp_path, "nonesuch") == {}


def test_tick_coverage_violations_reports_regression():
    from homer_pipeline.preflight import tick_coverage_violations

    counts = {1: {"murray": 10, "butler": 8}}
    floor = {1: {"murray": 12, "butler": 8}}
    assert tick_coverage_violations(counts, floor) == [
        "book 1 murray ticks 10 below recorded floor 12"
    ]


def test_tick_coverage_violations_clean_when_at_or_above_floor():
    from homer_pipeline.preflight import tick_coverage_violations

    counts = {1: {"murray": 12, "butler": 9}}
    floor = {1: {"murray": 12, "butler": 8}}
    assert tick_coverage_violations(counts, floor) == []


# ── Public-domain translation allowlist (fail-closed) ──────────────────────


def test_preflight_refuses_non_allowlisted_translation():
    """A manifest that declares an invented, non-allowlisted translation id
    must fail preflight. No real copyrighted text is used — only a fake id."""
    from homer_pipeline.preflight import WorkManifest, _validate_public_domain_allowlist

    data = _load_manifest("Iliad.yaml")
    # Invented placeholder — not a real translator, not on the allowlist.
    data["english"]["secondary"] = {
        "id": "quilliam",
        "name": "H. Quilliam (1977)",
        "source": "fake/quilliam-iliad.xml",
    }
    manifest = WorkManifest(
        work_id=data["work"]["id"],
        path=MANIFESTS / "Iliad.yaml",
        data=data,
    )
    problems: list = []
    _validate_public_domain_allowlist(manifest, problems)
    messages = [p[2] for p in problems]
    assert any(
        "quilliam" in m and "allowlist" in m for m in messages
    ), f"expected allowlist refusal for quilliam, got: {messages}"


def test_preflight_allowlist_accepts_murray_butler_pope():
    from homer_pipeline.preflight import WorkManifest, _validate_public_domain_allowlist

    for name in ("Iliad.yaml", "Odyssey.yaml"):
        data = _load_manifest(name)
        manifest = WorkManifest(
            work_id=data["work"]["id"],
            path=MANIFESTS / name,
            data=data,
        )
        problems: list = []
        _validate_public_domain_allowlist(manifest, problems)
        assert problems == [], f"{name}: unexpected allowlist problems: {problems}"


# ── Creative Commons translation list (John, 2026-09-12) ───────────────────

_CC_ENTRY = {
    "id": "kosmos",
    "translator": "Samuel Butler",
    "revisers": ["Soo-Young Kim", "Kelly McCray", "Gregory Nagy", "Timothy Power"],
    "license_name": "CC BY-NC-ND 3.0",
    "license_url": "https://creativecommons.org/licenses/by-nc-nd/3.0/",
    "source_urls": ["https://kosmossociety.org/homeric-iliad/"],
    "attribution": "Butler, revised by Kim, McCray, Nagy, and Power. CC BY-NC-ND 3.0.",
}


def _manifest_with_overlay(tid: str):
    data = _load_manifest("Iliad.yaml")
    data["english"]["overlays"] = [{"id": tid, "model": "kosmos", "name": "x", "source": "x"}]
    return WorkManifest(work_id=data["work"]["id"], path=MANIFESTS / "Iliad.yaml", data=data)


def _cc_problems(tmp_path, entries, tid="kosmos") -> list[str]:
    from homer_pipeline.preflight import _validate_public_domain_allowlist

    path = tmp_path / "cc.yaml"
    path.write_text(yaml.safe_dump({"translations": entries}, allow_unicode=True), encoding="utf-8")
    problems: list = []
    _validate_public_domain_allowlist(_manifest_with_overlay(tid), problems, cc_list_path=path)
    return [p[2] for p in problems]


def test_cc_list_valid_entry_passes(tmp_path):
    assert _cc_problems(tmp_path, [_CC_ENTRY]) == []


@pytest.mark.parametrize("missing", ["translator", "revisers", "license_name", "license_url", "source_urls", "attribution"])
def test_cc_list_entry_missing_a_field_fails(tmp_path, missing):
    entry = {k: v for k, v in _CC_ENTRY.items() if k != missing}
    messages = _cc_problems(tmp_path, [entry])
    assert any(missing in m for m in messages), messages


def test_cc_list_empty_revisers_fails(tmp_path):
    messages = _cc_problems(tmp_path, [{**_CC_ENTRY, "revisers": []}])
    assert any("revisers" in m for m in messages), messages


def test_cc_list_missing_file_fails(tmp_path):
    from homer_pipeline.preflight import _validate_public_domain_allowlist

    problems: list = []
    _validate_public_domain_allowlist(
        _manifest_with_overlay("kosmos"), problems, cc_list_path=tmp_path / "absent.yaml")
    assert any("missing" in p[2] for p in problems), problems


def test_id_on_neither_list_fails(tmp_path):
    messages = _cc_problems(tmp_path, [_CC_ENTRY], tid="quilliam")
    assert any("quilliam" in m and "Creative Commons" in m for m in messages), messages


def test_id_on_both_lists_fails(tmp_path):
    """An id present on BOTH lists must be rejected, not waved through as
    public domain because it also happens to satisfy the CC check. Without
    this, a restricted CC text (or a copyrighted one) could be validated
    through the public-domain path simply by also appearing on that list."""
    from homer_pipeline.preflight import _validate_public_domain_allowlist

    pd_path = tmp_path / "pd.yaml"
    pd_path.write_text(
        yaml.safe_dump(
            {"translations": [{"id": "kosmos", "translator": "Samuel Butler", "year": 1898, "note": "test"}]},
            allow_unicode=True,
        ),
        encoding="utf-8",
    )
    cc_path = tmp_path / "cc.yaml"
    cc_path.write_text(yaml.safe_dump({"translations": [_CC_ENTRY]}, allow_unicode=True), encoding="utf-8")
    problems: list = []
    _validate_public_domain_allowlist(
        _manifest_with_overlay("kosmos"), problems, allowlist_path=pd_path, cc_list_path=cc_path
    )
    messages = [p[2] for p in problems]
    assert any("kosmos" in m and "both" in m for m in messages), messages


def test_real_cc_list_carries_kosmos_and_not_the_pd_list():
    from homer_pipeline.preflight import load_cc_translations, load_public_domain_allowlist

    cc = load_cc_translations()
    assert "kosmos" in cc and "kosmos" not in load_public_domain_allowlist()
    assert cc["kosmos"]["license_url"] == "https://creativecommons.org/licenses/by-nc-nd/3.0/"


def test_translation_tick_counts_include_overlays(tmp_path):
    from homer_pipeline.preflight import translation_tick_counts

    doc = _book_with_ticks(1, 2, 1)
    doc["segments"][0]["overlays"] = {"kosmos": [{"bekker": [{"n": 1, "offset": 0, "real": True}] * 3}]}
    (tmp_path / "w").mkdir()
    (tmp_path / "w" / "book-01.json").write_text(json.dumps(doc), encoding="utf-8")
    assert translation_tick_counts(tmp_path, "w")[1]["kosmos"] == 3


def test_tick_coverage_violations_missing_book_counts_as_zero():
    from homer_pipeline.preflight import tick_coverage_violations

    assert tick_coverage_violations({}, {1: {"murray": 1}}) == [
        "book 1 murray ticks 0 below recorded floor 1"
    ]


# --- _validate_third_bekker: Pope-overlay tick-list validation --------------

def _third_bekker_problems(segment: dict, line_numbers: set) -> list[str]:
    manifest = WorkManifest(work_id="iliad", path=MANIFESTS / "Iliad.yaml", data={})
    problems: list = []
    _validate_third_bekker(manifest, "01.json", "seg-1", segment, line_numbers, problems)
    return [message for _work, _file, message in problems]


def test_validate_third_bekker_valid_ticks_pass():
    segment = {
        "third": [
            {
                "text": "0123456789",
                "bekker": [
                    {"n": 1, "offset": 0},
                    {"n": 10, "offset": 5},
                    {"n": 20, "offset": 8},
                ],
            }
        ]
    }
    assert _third_bekker_problems(segment, {1, 10, 20}) == []


def test_validate_third_bekker_duplicate_pair_fails():
    segment = {
        "third": [
            {
                "text": "0123456789",
                "bekker": [
                    {"n": 1, "offset": 0},
                    {"n": 10, "offset": 5},
                    {"n": 10, "offset": 5},
                ],
            }
        ]
    }
    problems = _third_bekker_problems(segment, {1, 10})
    assert any("not strictly increasing" in p for p in problems)


def test_validate_third_bekker_decreasing_n_fails():
    segment = {
        "third": [
            {
                "text": "0123456789",
                "bekker": [
                    {"n": 10, "offset": 0},
                    {"n": 1, "offset": 5},
                ],
            }
        ]
    }
    problems = _third_bekker_problems(segment, {1, 10})
    assert any("not strictly increasing" in p for p in problems)


def test_validate_third_bekker_offset_beyond_text_length_fails():
    segment = {
        "third": [
            {
                "text": "0123456789",
                "bekker": [
                    {"n": 1, "offset": 0},
                    {"n": 10, "offset": 50},
                ],
            }
        ]
    }
    problems = _third_bekker_problems(segment, {1, 10})
    assert any("outside the piece text" in p for p in problems)


def test_validate_third_bekker_n_outside_book_lines_fails():
    segment = {
        "third": [
            {
                "text": "0123456789",
                "bekker": [
                    {"n": 1, "offset": 0},
                    {"n": 999, "offset": 5},
                ],
            }
        ]
    }
    problems = _third_bekker_problems(segment, {1, 10})
    assert any("is not a Greek line of this book" in p for p in problems)


# --- _validate_overlay_bekker: tuple-comparison tick order (2026-09-12) -----

def _overlay_bekker_problems(segment: dict, line_numbers: set) -> list[str]:
    manifest = WorkManifest(work_id="iliad", path=MANIFESTS / "Iliad.yaml", data={})
    problems: list = []
    _validate_overlay_bekker(manifest, "01.json", "seg-1", segment, line_numbers, problems)
    return [message for _work, _file, message in problems]


def test_validate_overlay_bekker_valid_ticks_pass():
    segment = {
        "overlays": {
            "kosmos": [
                {
                    "text": "0" * 200,
                    "bekker": [
                        {"n": 1, "offset": 0},
                        {"n": 5, "offset": 50},
                        {"n": 10, "offset": 100},
                    ],
                }
            ]
        }
    }
    assert _overlay_bekker_problems(segment, {1, 5, 10}) == []


def test_validate_overlay_bekker_offset_going_backwards_fails_even_though_n_climbs():
    # Tuple comparison ((1, 0), (5, 100), (10, 50)) reads as strictly
    # increasing lexicographically -- n climbs at every step -- even though
    # offset falls back from 100 to 50 at the third tick, which cannot
    # happen in real text (offsets only move forward through a piece).
    # Both n and offset must independently strictly increase.
    segment = {
        "overlays": {
            "kosmos": [
                {
                    "text": "0" * 200,
                    "bekker": [
                        {"n": 1, "offset": 0},
                        {"n": 5, "offset": 100},
                        {"n": 10, "offset": 50},
                    ],
                }
            ]
        }
    }
    problems = _overlay_bekker_problems(segment, {1, 5, 10})
    assert any("not strictly increasing" in p for p in problems), problems


def test_validate_overlay_bekker_duplicate_offset_with_higher_n_fails():
    # Same defect class, the tie form: n climbs but offset repeats exactly.
    segment = {
        "overlays": {
            "kosmos": [
                {
                    "text": "0" * 200,
                    "bekker": [
                        {"n": 1, "offset": 0},
                        {"n": 5, "offset": 50},
                        {"n": 10, "offset": 50},
                    ],
                }
            ]
        }
    }
    problems = _overlay_bekker_problems(segment, {1, 5, 10})
    assert any("not strictly increasing" in p for p in problems), problems


def test_validate_third_bekker_offset_going_backwards_fails_even_though_n_climbs():
    # Tuple comparison ((1, 0), (5, 100), (10, 50)) reads as strictly
    # increasing lexicographically -- n climbs at every step -- even though
    # offset falls back from 100 to 50 at the third tick, which cannot
    # happen in real text (offsets only move forward through a piece).
    # Both n and offset must independently strictly increase.
    segment = {
        "third": [
            {
                "text": "0" * 200,
                "bekker": [
                    {"n": 1, "offset": 0},
                    {"n": 5, "offset": 100},
                    {"n": 10, "offset": 50},
                ],
            }
        ]
    }
    problems = _third_bekker_problems(segment, {1, 5, 10})
    assert any("not strictly increasing" in p for p in problems), problems


# ── Sol review (2026-10-09): plate-set gaps ─────────────────────────────────


def _plate_preflight_problems(tmp_path, monkeypatch, plates: dict[str, dict] | None):
    """Run _validate_global_apparatus_emits against a scratch apparatus dir.
    `plates` maps filename -> document; None means no plates/ folder at all.
    Every plate is also copied into the scratch data dir."""
    from homer_pipeline import apparatus_scenes
    from homer_pipeline.preflight import WorkManifest, _validate_global_apparatus_emits

    apparatus_dir = tmp_path / "apparatus"
    apparatus_dir.mkdir()
    _write_places_json(apparatus_dir, ["troy"])
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    if plates is not None:
        (apparatus_dir / "plates").mkdir()
        (data_dir / "plates").mkdir()
        for name, doc in plates.items():
            text = json.dumps(doc)
            (apparatus_dir / "plates" / name).write_text(text, encoding="utf-8")
            (data_dir / "plates" / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(apparatus_scenes, "APPARATUS_DIR", apparatus_dir)
    monkeypatch.setattr(apparatus_scenes, "SCENES_DIR", tmp_path / "scenes")
    manifest = WorkManifest(
        work_id="iliad", path=MANIFESTS / "Iliad.yaml",
        data={"citation": {"scheme": "verse-line"}, "books": []},
    )
    problems: list = []
    _validate_global_apparatus_emits(data_dir, [manifest], problems)
    return [p[2] for p in problems]


def _good_plate(plate_id: str) -> dict:
    return {
        "id": plate_id, "title": "T", "kind": "geographic", "status": "draft",
        "seed": 1, "bbox": [39.86, 26.12, 40.02, 26.36], "size": [880, 620],
        "layers": [{"id": "r", "kind": "river", "path": [[39.9, 26.15], [39.95, 26.2]]}],
        "sources": [{"cite": "A Book."}],
    }


def test_preflight_fails_when_plates_folder_is_missing(tmp_path, monkeypatch):
    messages = _plate_preflight_problems(tmp_path, monkeypatch, None)
    assert any("apparatus/plates" in m and "missing" in m for m in messages)


def test_preflight_fails_when_a_site_plate_is_absent(tmp_path, monkeypatch):
    from homer_pipeline.apparatus_places import SITE_PLATE_IDS

    keep = sorted(SITE_PLATE_IDS)[1:]
    dropped = sorted(SITE_PLATE_IDS)[0]
    plates = {f"{pid}.json": _good_plate(pid) for pid in keep}
    messages = _plate_preflight_problems(tmp_path, monkeypatch, plates)
    assert any(dropped in m and "site requests" in m for m in messages)


def test_preflight_accepts_every_site_plate_present(tmp_path, monkeypatch):
    from homer_pipeline.apparatus_places import SITE_PLATE_IDS

    plates = {f"{pid}.json": _good_plate(pid) for pid in SITE_PLATE_IDS}
    messages = _plate_preflight_problems(tmp_path, monkeypatch, plates)
    assert not any("site requests" in m or "apparatus/plates" in m for m in messages)


def test_preflight_fails_when_plate_id_differs_from_filename(tmp_path, monkeypatch):
    from homer_pipeline.apparatus_places import SITE_PLATE_IDS

    plates = {f"{pid}.json": _good_plate(pid) for pid in SITE_PLATE_IDS}
    victim = sorted(SITE_PLATE_IDS)[0]
    plates[f"{victim}.json"]["id"] = "something-else"
    messages = _plate_preflight_problems(tmp_path, monkeypatch, plates)
    assert any(victim in m and "something-else" in m and "filename" in m for m in messages)


def test_site_plate_ids_match_the_ts_sources():
    """SITE_PLATE_IDS is a hand-kept list, so tie it to the TS/Svelte code
    that actually requests plates: every `fetchPlate('x')`, `plateId="x"` and
    SCHEMATIC_PLATE_ID literal in the site must be in the list, and vice
    versa."""
    import re

    from homer_pipeline.apparatus_places import SITE_PLATE_IDS

    sources = [
        ROOT / "app" / "src" / "components" / "MapsPage.svelte",
        ROOT / "shared" / "components" / "Reader.svelte",
        ROOT / "shared" / "lib" / "scene-place.ts",
    ]
    found: set[str] = set()
    for path in sources:
        text = path.read_text(encoding="utf-8")
        found |= set(re.findall(r"fetchPlate\(\s*['\"]([\w-]+)['\"]", text))
        found |= set(re.findall(r"\bplateId=\"([\w-]+)\"", text))
        found |= set(re.findall(r"SCHEMATIC_PLATE_ID\s*=\s*['\"]([\w-]+)['\"]", text))
    assert found, "found no plate ids in the TS/Svelte sources; update this regex"
    assert found == set(SITE_PLATE_IDS)


# ── columns.json: one {book, lo, hi} per run of consecutive lines ──────────


def _columns_problems(columns: dict, lines: set[int]) -> list[str]:
    from homer_pipeline.preflight import _validate_columns

    segments = {(1, "1"): {"lines": lines}}
    problems: list = []
    _validate_columns(_numbering_manifest(), columns, segments, problems, verse=True)
    return [p[2] for p in problems]


def test_columns_single_range_for_gapped_book_is_an_error():
    msgs = _columns_problems({"1": [{"book": 1, "lo": 1, "hi": 6}]}, {1, 2, 5, 6})
    assert any("do not match Greek lines" in m for m in msgs)


def test_columns_runs_matching_the_greek_lines_pass():
    columns = {"1": [{"book": 1, "lo": 1, "hi": 2}, {"book": 1, "lo": 5, "hi": 6}]}
    assert _columns_problems(columns, {1, 2, 5, 6}) == []


def test_columns_overlapping_or_unordered_runs_are_errors():
    columns = {"1": [{"book": 1, "lo": 5, "hi": 6}, {"book": 1, "lo": 1, "hi": 5}]}
    msgs = _columns_problems(columns, {1, 2, 5, 6})
    assert any("out of order" in m or "overlap" in m for m in msgs)


def test_columns_match_greek_lines_across_segments():
    from homer_pipeline.preflight import _validate_books, _validate_columns

    manifest = _numbering_manifest()
    doc = _numbering_doc([456, 457])
    second = _numbering_doc([462, 463])["segments"][0]
    second["id"] = "1.462"
    second["greek"][0]["bracketed"] = True
    doc["segments"].append(second)
    problems: list = []
    segments, _, _ = _validate_books(manifest, {"book-01.json": doc}, problems, verse=True)
    columns = {"1": [{"book": 1, "lo": 456, "hi": 457}, {"book": 1, "lo": 462, "hi": 463}]}
    _validate_columns(manifest, columns, segments, problems, verse=True)
    assert problems == []


@pytest.mark.parametrize("columns", [
    {"1": []},
    {"1": [{"book": 2, "lo": 7, "hi": 8}]},
], ids=["empty-column", "missing-book-in-shared-column"])
def test_columns_require_entries_for_every_book_and_column(columns):
    from homer_pipeline.preflight import _validate_columns

    segments = {(1, "1"): {"lines": {1, 2}}, (2, "1"): {"lines": {7, 8}}}
    problems: list = []
    _validate_columns(_numbering_manifest(), columns, segments, problems, verse=True)
    assert any("missing column entry for 1:1" in p[2] for p in problems)


def test_columns_reject_split_runs_without_a_gap():
    columns = {"1": [{"book": 1, "lo": 1, "hi": 2}, {"book": 1, "lo": 3, "hi": 4}]}
    assert any("do not match Greek lines" in m for m in _columns_problems(columns, {1, 2, 3, 4}))
