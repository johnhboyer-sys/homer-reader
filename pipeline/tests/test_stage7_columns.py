import json

from homer_pipeline import stage7_emit
from homer_pipeline.config import Manifest
from homer_pipeline.stage7_emit import line_runs


def test_line_runs_splits_at_every_gap():
    assert line_runs([454, 455, 456, 457, 462, 463, 470]) == [(454, 457), (462, 463), (470, 470)]


def test_line_runs_single_line():
    assert line_runs([7]) == [(7, 7)]


def test_line_runs_no_gaps():
    assert line_runs(range(1, 714)) == [(1, 713)]


def test_line_runs_sorts_and_drops_duplicates():
    assert line_runs([5, 3, 4, 4, 9, 3]) == [(3, 5), (9, 9)]


def test_line_runs_empty():
    assert line_runs([]) == []


def test_stage7_emits_separate_column_ranges_for_a_gapped_book(tmp_path, monkeypatch):
    monkeypatch.setattr(stage7_emit, "BUILD_DIR", tmp_path)
    manifest = Manifest({"work": {"id": "iliad"}, "citation": {"scheme": "verse-line"}},
                        tmp_path / "Iliad.yaml")
    lines = [{"n": n, "text": "ἔπος", "bracketed": n == 462} for n in (456, 457, 462, 463)]
    files = {
        "stage1/greek_spine.json": {"segments": [{"id": "9.1", "book": 9, "column": "9", "lines": lines}]},
        "stage1/english_chunks.json": {"chunks": []},
        "stage3/tokens.json": {"segments": [{"id": "9.1", "lines": [{"n": line["n"], "tokens": []} for line in lines]}]},
        "stage6/meta.json": [],
    }
    # The other stage inputs and report files can be empty for this text.
    for rel in (
        "stage2/validation_report.md", "stage2/validation_report.json", "stage3/sigla_log.json",
        "stage4/unmatched.json", "stage4/summary.json", "stage4/analyses.json", "stage4/key_map.json",
        "stage5/summary.json", "stage5/cunliffe_summary.json", "stage5/missing_lemmata.json",
        "stage5/lemma_map.json", "stage5/cunliffe_lemma_map.json", "stage6/greek_lemma.json",
        "stage6/greek_form.json", "stage6/english.json", "stage6/offsets.json",
        "stage6/grammar-dict.json", "stage6/grammar-col.bin",
    ):
        files[rel] = {}
    for rel, data in files.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")

    out = stage7_emit.run(manifest)
    assert json.loads((out / "columns.json").read_text(encoding="utf-8")) == {
        "9": [{"book": 9, "lo": 456, "hi": 457}, {"book": 9, "lo": 462, "hi": 463}],
    }
