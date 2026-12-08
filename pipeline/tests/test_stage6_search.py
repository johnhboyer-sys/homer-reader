"""Stage 6: the offset primitive, the morphology feature parser/signatures,
and the grammar/n-gram validators ported from aristotle_pipeline.

The honesty tier is what these tests defend. Morpheus emits one raw parse
string per analysis, and a single analysis can itself be ambiguous ("fem
nom/voc sg"). Counting analysis records would call that a sole certain parse;
expanding syncretic values inside each reading is what makes the ambiguity
count mean what a reader is told it means. And the vulgate lineation is
sacred: `line_runs` must carry the EMITTED line numbers (gaps and all), never
a renumbered enumeration index.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

from homer_pipeline.stage6_search import (  # noqa: E402
    SIG_UNANALYSED,
    SIG_UNKEYED,
    _FEATURES,
    _curated_entries,
    check_known_tag,
    fold_lemma,
    parse_reading,
    signature,
)
from homer_pipeline.stage2_validate import (  # noqa: E402
    check_grammar,
    check_ngram_streams,
    check_offsets,
    merge_search_checks,
)


def _tokens(*surfaces):
    return [{"t": s, "o": 0} for s in surfaces]


class TestParseReading:
    def test_reads_a_full_verbal_parse(self):
        assert parse_reading("pres ind act 2nd sg") == {
            "tense": ["pres"],
            "mood": ["ind"],
            "voice": ["act"],
            "person": ["2nd"],
            "number": ["sg"],
        }

    def test_expands_syncretic_values_inside_one_reading(self):
        # e.g. a single Morpheus analysis that is genuinely nom-or-voc.
        assert parse_reading("fem nom/voc sg")["case"] == ["nom", "voc"]
        assert parse_reading("neut nom/voc/acc pl")["case"] == ["acc", "nom", "voc"]
        assert parse_reading("masc/fem acc sg")["gender"] == ["fem", "masc"]

    def test_strips_glued_parentheses_from_qualifier_runs(self):
        # Morpheus glues parens to the first and last word: "(epic ionic)".
        assert parse_reading("pres ind act 2nd sg (epic ionic)") == parse_reading(
            "pres ind act 2nd sg"
        )

    def test_ignores_dialect_and_clitic_markers(self):
        assert parse_reading("epic doric aeolic enclitic nu_movable indeclform") == {}

    def test_indexes_explicit_markers_but_infers_no_part_of_speech(self):
        assert parse_reading("indeclform (conj)") == {"marker": ["conj"]}
        assert "marker" not in parse_reading("masc nom sg")

    def test_part_is_the_participle_mood_not_the_particle_marker(self):
        assert parse_reading("pres part act masc nom sg")["mood"] == ["part"]
        assert parse_reading("(particle)") == {"marker": ["particle"]}

    def test_classifies_the_epic_adv_marker(self):
        # Confirmed against the real Odyssey stage-4 output: Beta a(mo/qen
        # (Od. 1.10) parses as exactly "adv". Aristotle's own build/stage4
        # never emits this abbreviated spelling (it is Attic prose only), but
        # it is the same explicit, non-inflectional Morpheus marker as
        # "adverb"/"adverbial" and belongs in the same category (F1).
        assert parse_reading("adv") == {"marker": ["adv"]}

    def test_no_part_of_speech_category_exists(self):
        # Morpheus emits no noun/verb/adjective field, and _FEATURES must
        # never grow one -- participles carry both nominal and verbal
        # morphology, so a pos category would misrepresent the data.
        assert "pos" not in _FEATURES.values()
        assert "part_of_speech" not in _FEATURES.values()


class TestSignature:
    def test_keeps_whole_readings_so_correlations_survive(self):
        # A flattened per-category union would collapse these two readings
        # into ONE reading carrying every value from both ({"case": ["acc",
        # "nom"], "gender": ["fem", "masc"], "number": ["pl", "sg"]}), which
        # would let a masc+acc+sg query match though neither original
        # reading licenses that combination. Asserting the exact two-reading
        # set (not just a "no bad combo" spot check) is what catches that: a
        # union still passes a spot check unless it happens to reproduce
        # this exact pair, but it can never reproduce two DISTINCT readings.
        sig = signature([{"parse": "masc nom sg"}, {"parse": "fem acc pl"}])
        expected = {
            (("case", ("nom",)), ("gender", ("masc",)), ("number", ("sg",))),
            (("case", ("acc",)), ("gender", ("fem",)), ("number", ("pl",))),
        }
        assert set(sig) == expected
        assert len(sig) == 2  # union would flatten to a single reading

    def test_is_order_independent(self):
        a = signature([{"parse": "masc nom sg"}, {"parse": "fem acc pl"}])
        b = signature([{"parse": "fem acc pl"}, {"parse": "masc nom sg"}])
        assert a == b

    def test_single_analysis_can_still_be_ambiguous(self):
        # One analysis record, three possible cases -- not one certain parse.
        sig = signature([{"parse": "neut nom/voc/acc pl"}])
        assert len(sig) == 1
        values = {v for reading in sig for cat, vs in reading if cat == "case" for v in vs}
        assert values == {"nom", "voc", "acc"}

    def test_empty_for_analyses_with_no_usable_parse(self):
        assert signature([]) == ()
        assert signature([{"parse": ""}, {"parse": "epic"}]) == ()


class TestCuratedEntries:
    """The grammar signature builder reads this corpus's own curation
    (filter_parses), not Morpheus's raw candidate list -- see
    stage6_search._curated_entries's docstring for why overrides/ranking are
    structurally inert here and filtering is not.
    """

    def test_filters_a_redundant_unresolved_reading(self):
        # A resolved (LSJ-backed) genitive reading, plus an unresolved
        # nominative reading whose gloss exactly duplicates it -- the kind of
        # Morpheus noise filter_parses exists to drop.
        entries = [
            {"parse": "masc gen sg", "lemma": "a", "gloss": "man"},
            {"parse": "masc nom sg", "lemma": "b", "gloss": "man"},
        ]
        lemma_map = {"a": ["a1"]}  # only "a" has LSJ backing
        curated = _curated_entries(entries, lemma_map)
        assert len(curated) == 1
        assert signature(curated) == signature([entries[0]])

    def test_keeps_a_genuinely_distinct_unresolved_reading(self):
        entries = [
            {"parse": "masc gen sg", "lemma": "a", "gloss": "man"},
            {"parse": "masc nom sg", "lemma": "b", "gloss": "totally different"},
        ]
        lemma_map = {"a": ["a1"]}
        curated = _curated_entries(entries, lemma_map)
        assert len(curated) == 2
        assert len(signature(curated)) == 2

    def test_single_entry_is_never_filtered(self):
        entries = [{"parse": "masc gen sg", "lemma": "a", "gloss": ""}]
        assert _curated_entries(entries, {}) == entries


class TestFoldLemma:
    def test_strips_beta_code_diacritics(self):
        assert fold_lemma("a)/nqrwpos") == "anqrwpos"


class TestCheckKnownTag:
    """F2: a parse word outside both _FEATURES and _IGNORED_TAGS must fail
    the build loudly rather than being logged and silently dropped."""

    def test_known_feature_value_is_a_no_op(self):
        check_known_tag("masc", work_id="iliad", surface="foo", key="foo")

    def test_ignored_dialect_qualifier_is_a_no_op(self):
        check_known_tag("epic", work_id="iliad", surface="foo", key="foo")

    def test_unknown_tag_raises_naming_work_tag_and_surface_form(self):
        with pytest.raises(ValueError) as exc_info:
            check_known_tag(
                "totally_bogus_tag",
                work_id="iliad",
                surface="a)/nqrwpos",
                key="anqrwpos",
            )
        message = str(exc_info.value)
        assert "iliad" in message
        assert "totally_bogus_tag" in message
        assert "a)/nqrwpos" in message


def test_reserved_signature_ids_are_0_and_1():
    # column.append(SIG_UNKEYED / SIG_UNANALYSED) relies on these exact
    # values to keep the packed column aligned with the offset space.
    assert SIG_UNKEYED == 0
    assert SIG_UNANALYSED == 1


def _semantic_fixture():
    """Two one-line books, each carrying one token per line, mirroring
    aristotle_pipeline's stage6-grammar test fixture but keyed by Homer's
    `book` field rather than a Bekker `column`."""
    segments = [
        {
            "id": "1",
            "book": 1,
            "lines": [
                {"n": 1, "tokens": [{"t": "alpha", "k": "alpha"}]},
                {"n": 2, "tokens": [{"t": "beta", "k": "beta"}]},
            ],
        },
        {
            "id": "2",
            "book": 2,
            "lines": [
                {"n": 1, "tokens": [{"t": "gamma", "k": "alpha"}]},
                {"n": 2, "tokens": [{"t": "delta", "k": "beta"}]},
            ],
        },
    ]
    key_map = {"alpha": "alpha", "beta": "beta"}
    analyses = {
        "alpha": [{"parse": "masc nom sg", "lemma": "alpha", "gloss": ""}],
        "beta": [{"parse": "fem acc pl", "lemma": "beta", "gloss": ""}],
    }
    sigs = [(), ()]
    for key in ("alpha", "beta"):
        sigs.append(signature(analyses[key]))
    grammar = {
        "token_count": 4,
        "width": 2,
        "categories": ["case", "gender", "number"],
        "reserved": {"unkeyed": 0, "unanalysed": 1},
        "sigs": [
            [
                {category: list(values) for category, values in reading}
                for reading in sig
            ]
            for sig in sigs
        ],
    }
    offsets = {
        "token_count": 4,
        "seg_base_offset": [0, 2],
        "segments": [
            {"book": 1, "column": "1", "line_runs": [[1, 1], [2, 1]]},
            {"book": 2, "column": "2", "line_runs": [[1, 1], [2, 1]]},
        ],
        "book_bounds": [{"book": 1, "start": 0}, {"book": 2, "start": 2}],
        "chapter_bounds": [],
    }
    column = [2, 3, 2, 3]
    return segments, key_map, analyses, grammar, offsets, column


class TestCheckOffsets:
    def test_line_runs_reproduce_a_declared_numbering_gap(self):
        # Il. 9.457 -> 462: a genuine vulgate skip, declared in the manifest.
        segments, *_ = _semantic_fixture()
        segments = [
            {
                "id": "1",
                "book": 1,
                "lines": [
                    {"n": 457, "tokens": _tokens("a")},
                    {"n": 462, "tokens": _tokens("b")},
                ],
            }
        ]
        offsets = {
            "token_count": 2,
            "seg_base_offset": [0],
            "segments": [{"book": 1, "column": "1", "line_runs": [[457, 1], [462, 1]]}],
            "chapter_bounds": [{"book": 1, "chapter": "457-462", "start": 0, "accuracy": "exact"}],
        }
        result = check_offsets(
            offsets, segments, [{"book": 1, "after": 457, "next": 462}]
        )
        assert result["ok"], result["problems"]
        assert result["lineation_unexpected"] == []

    def test_rejects_a_renumbered_line_sequence_not_in_the_declared_gaps(self):
        # Same skip, but NOT declared -- a renumbering defect must be caught,
        # not silently accepted as if the enumeration index were the citation.
        segments = [
            {
                "id": "1",
                "book": 1,
                "lines": [
                    {"n": 457, "tokens": _tokens("a")},
                    {"n": 462, "tokens": _tokens("b")},
                ],
            }
        ]
        offsets = {
            "token_count": 2,
            "seg_base_offset": [0],
            "segments": [{"book": 1, "column": "1", "line_runs": [[457, 1], [462, 1]]}],
            "chapter_bounds": [],
        }
        result = check_offsets(offsets, segments, [])
        assert not result["ok"]
        assert result["lineation_unexpected"] == [
            {"book": 1, "after": 457, "next": 462}
        ]
        assert "line_runs" in result["problems"][0]

    def test_a_declared_gap_in_a_different_book_does_not_excuse_this_one(self):
        segments = [
            {
                "id": "1",
                "book": 9,
                "lines": [
                    {"n": 457, "tokens": _tokens("a")},
                    {"n": 462, "tokens": _tokens("b")},
                ],
            }
        ]
        offsets = {
            "token_count": 2,
            "seg_base_offset": [0],
            "segments": [{"book": 9, "column": "9", "line_runs": [[457, 1], [462, 1]]}],
            "chapter_bounds": [],
        }
        result = check_offsets(
            offsets, segments, [{"book": 1, "after": 457, "next": 462}]
        )
        assert not result["ok"]

    def test_line_runs_mismatch_against_stage3_lines_fails(self):
        segments = [
            {
                "id": "1",
                "book": 1,
                "lines": [
                    {"n": 1, "tokens": _tokens("a", "b")},
                    {"n": 2, "tokens": _tokens("c", "d")},
                ],
            }
        ]
        offsets = {
            "token_count": 4,
            "seg_base_offset": [0],
            "segments": [{"book": 1, "column": "1", "line_runs": [[2, 2], [1, 2]]}],
            "chapter_bounds": [],
        }
        result = check_offsets(offsets, segments)
        assert not result["ok"]
        assert "line_runs do not match stage3 lines" in result["problems"][0]

    def test_empty_chapter_bounds_is_rejected(self):
        # Replaces "nonempty chapter_bounds is rejected" (search port, 16 Nov
        # 2026): the scenes are now Homer's chapters, and a book with none
        # would leave the search nowhere to count its hits.
        # test_search_port.py pins the bounds themselves.
        segments = [{"id": "1", "book": 1, "lines": [{"n": 1, "tokens": _tokens("a")}]}]
        offsets = {
            "token_count": 1,
            "seg_base_offset": [0],
            "segments": [{"book": 1, "column": "1", "line_runs": [[1, 1]]}],
            "chapter_bounds": [],
        }
        result = check_offsets(offsets, segments)
        assert not result["ok"]
        assert "no scene bounds" in result["problems"][0]


class TestCheckGrammar:
    def test_column_length_matches_token_count(self):
        segments, key_map, analyses, grammar, offsets, column = _semantic_fixture()
        assert len(column) == offsets["token_count"] == grammar["token_count"]

    def test_accepts_the_true_column(self):
        segments, key_map, analyses, grammar, offsets, column = _semantic_fixture()
        result = check_grammar(
            grammar, column, offsets, segments, key_map, analyses, signature
        )
        assert result["ok"], result["problems"]
        assert result["semantic_offsets_sampled"] == 4

    def test_rejects_transposed_signature_ids(self):
        segments, key_map, analyses, grammar, offsets, column = _semantic_fixture()
        corrupt = [3 if sid == 2 else 2 for sid in column]
        result = check_grammar(
            grammar, corrupt, offsets, segments, key_map, analyses, signature
        )
        assert not result["ok"]
        assert "grammar semantic mismatch" in result["problems"][0]


class TestCheckNgramStreams:
    def test_detects_a_stream_that_drifts_from_the_lexical_index(self):
        greek_form = {"alpha": [[0, 0]]}
        greek_lemma = {"alpha": [[0, 0]]}
        base = [0]
        # The stream disagrees with the index above -- a defect the phrase
        # browser must never ship silently.
        form_stream = ["beta"]
        lemma_stream = [["alpha"]]
        result = check_ngram_streams(
            form_stream, lemma_stream, greek_form, greek_lemma, base, 1
        )
        assert not result["ok"]
        assert "form-stream mismatch" in result["problems"][0]

    def test_agreeing_streams_pass(self):
        greek_form = {"alpha": [[0, 0]]}
        greek_lemma = {"alpha": [[0, 0]]}
        base = [0]
        result = check_ngram_streams(
            ["alpha"], [["alpha"]], greek_form, greek_lemma, base, 1
        )
        assert result["ok"], result["problems"]


def test_merge_search_checks_folds_new_sections_into_an_existing_report():
    report = {"ok": True, "checks": {"columns": {"ok": True}}}
    merge_search_checks(
        report,
        offsets={"ok": True},
        grammar={"ok": False},
        ngram_streams={"ok": True},
    )
    assert set(report["checks"]) == {"columns", "offsets", "grammar", "ngram_streams"}
    assert report["ok"] is False  # one failing section fails the whole report


_STAGE6_OUT = (
    "greek_lemma.json",
    "greek_form.json",
    "meta.json",
    "offsets.json",
    "grammar-dict.json",
    "grammar-col.bin",
    "english.json",
    "summary.json",
    "grammar_report.json",
)


def test_reference_search_output_is_byte_identical(tmp_path, monkeypatch):
    """run() and write_greek_index() match the bytes the unmodified stage6
    wrote for this fixture (tests/fixtures/stage6_reference/golden)."""
    import json

    import homer_pipeline.config as config
    import homer_pipeline.stage6_search as stage6
    from homer_pipeline.config import Manifest
    from homer_pipeline.stage6_search import write_greek_index

    fixture = Path(__file__).resolve().parent / "fixtures" / "stage6_reference"
    inputs = json.loads((fixture / "input" / "manifest.json").read_text(encoding="utf-8"))
    tokens = json.loads((fixture / "input" / "tokens.json").read_text(encoding="utf-8"))
    key_map = json.loads((fixture / "input" / "key_map.json").read_text(encoding="utf-8"))
    analyses = json.loads((fixture / "input" / "analyses.json").read_text(encoding="utf-8"))
    english = json.loads((fixture / "input" / "english_chunks.json").read_text(encoding="utf-8"))
    lemma_map = json.loads((fixture / "input" / "lemma_map.json").read_text(encoding="utf-8"))
    scenes = json.loads((fixture / "input" / "scenes.json").read_text(encoding="utf-8"))

    build = tmp_path / "build"
    for name, doc in (
        ("stage3/tokens.json", tokens),
        ("stage4/key_map.json", key_map),
        ("stage4/analyses.json", analyses),
        ("stage1/english_chunks.json", english),
        ("stage5/lemma_map.json", lemma_map),
    ):
        path = build / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    scenes_dir = tmp_path / "scenes"
    scenes_dir.mkdir()
    (scenes_dir / "refgold.json").write_text(json.dumps(scenes, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(stage6, "BUILD_DIR", build)
    monkeypatch.setattr(stage6, "SCENES_DIR", scenes_dir)
    monkeypatch.setattr(config, "BUILD_DIR", build)

    manifest = Manifest(
        {"work": {"id": inputs["work_id"]}, "expected_line_gaps": inputs["expected_line_gaps"]},
        tmp_path / "manifests" / "refgold.yaml",
    )
    out = stage6.run(manifest)
    golden = fixture / "golden"
    for name in _STAGE6_OUT:
        assert (out / name).read_bytes() == (golden / name).read_bytes(), name
    assert (build / "ngrams" / "refgold.json").read_bytes() == (golden / "ngram.json").read_bytes()

    direct = tmp_path / "direct"
    write_greek_index(
        tokens, key_map, analyses, lemma_map, english, scenes["books"],
        work_id=inputs["work_id"],
        out_dir=direct,
        expected_line_gaps=inputs["expected_line_gaps"],
    )
    for name in _STAGE6_OUT[:6]:
        assert (direct / name).read_bytes() == (golden / name).read_bytes(), name
