import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

from homer_pipeline import apparatus_epithets as ae
from homer_pipeline.config import Manifest


# ── pure helpers ─────────────────────────────────────────────────────────


def test_entity_head_word_single_word():
    assert ae.entity_head_word("Ἀχιλλεύς") == "Ἀχιλλεύς"


def test_entity_head_word_takes_first_word_of_disambiguated_name():
    # The two Ajaxes disambiguate a homonym with a trailing patronymic; only
    # the name itself is what formulas match against (documented limitation:
    # both entries then share a head lemma).
    assert ae.entity_head_word("Αἴας Τελαμώνιος") == "Αἴας"


def test_is_contiguous_subsequence_true_for_embedded_run():
    assert ae._is_contiguous_subsequence(("b", "c"), ("a", "b", "c", "d"))


def test_is_contiguous_subsequence_false_for_noncontiguous_words():
    assert not ae._is_contiguous_subsequence(("a", "c"), ("a", "b", "c"))


def test_is_contiguous_subsequence_false_when_not_shorter():
    assert not ae._is_contiguous_subsequence(("a", "b", "c"), ("a", "b"))


def test_resolve_lemma_map_takes_first_present_variant():
    variant_map = {"tok1": ["*var_a", "*var_b"]}
    found = {"*var_b": [{"lemma": "*lemma_b"}]}
    assert ae.resolve_lemma_map(variant_map, found) == {"tok1": "*lemma_b"}


def test_resolve_lemma_map_omits_entries_with_no_match():
    variant_map = {"tok1": ["*var_a"]}
    assert ae.resolve_lemma_map(variant_map, {}) == {}


def test_entity_occurrence_indices_rejects_known_non_name_lemma_despite_surface_prefix():
    tokens = [
        {"t": "αἶαν", "k": "ai)=an", "lemma": "ai)=a"},
        {"t": "Αἶαν", "k": "ai)=an", "lemma": "*ai)/as"},
    ]

    assert ae.entity_occurrence_indices(
        tokens, {"*ai)/as"}, {"ai)=an"}
    ) == [1]


# ── _formula_windows: window generation around a target lemma ──────────────


def test_formula_windows_generates_all_lengths_containing_target():
    lemmas = ["pou/s", "w)ku/s", "*)axilleu/s"]
    surfaces = ["πόδας", "ὠκὺς", "Ἀχιλλεύς"]
    windows = ae._formula_windows(lemmas, surfaces, 1, 58, "*)axilleu/s")
    lemma_tuples = {w[0] for w in windows}
    assert ("w)ku/s", "*)axilleu/s") in lemma_tuples
    assert ("pou/s", "w)ku/s", "*)axilleu/s") in lemma_tuples
    assert ("*)axilleu/s",) not in lemma_tuples  # below MIN_FORMULA_LEN


def test_formula_windows_respects_max_formula_len_cap():
    lemmas = ["a", "b", "c", "d", "e", "f", "g", "*)axilleu/s"]
    surfaces = lemmas
    windows = ae._formula_windows(lemmas, surfaces, 1, 1, "*)axilleu/s")
    assert all(len(w[0]) <= ae.MAX_FORMULA_LEN for w in windows)


def test_formula_windows_never_returns_empty_for_single_token_line():
    windows = ae._formula_windows(["*)axilleu/s"], ["Ἀχιλλεύς"], 1, 1, "*)axilleu/s")
    assert windows == []  # can't form a 2+ token window from one token


# ── formulas_from_occurrences: grouping, threshold, maximal pruning ────────


def _occ(lemma_tuple, surface_tuple, book, line):
    return (lemma_tuple, surface_tuple, book, line)


def test_formulas_from_occurrences_requires_min_count():
    occs = [
        _occ(("w)ku/s", "*)axilleu/s"), ("ὠκὺς", "Ἀχιλλεύς"), 1, 1),
        _occ(("w)ku/s", "*)axilleu/s"), ("ὠκὺς", "Ἀχιλλεύς"), 1, 2),
    ]
    assert ae.formulas_from_occurrences(occs) == []  # only 2 < MIN_FORMULA_COUNT


def test_formulas_from_occurrences_reports_count_and_most_frequent_surface():
    occs = [
        _occ(("w)ku/s", "*)axilleu/s"), ("ὠκὺς", "Ἀχιλλεύς"), 1, 1),
        _occ(("w)ku/s", "*)axilleu/s"), ("ὠκὺς", "Ἀχιλλεύς"), 1, 2),
        _occ(("w)ku/s", "*)axilleu/s"), ("ὠκὺς", "Ἀχιλλεύς·"), 1, 3),
    ]
    formulas = ae.formulas_from_occurrences(occs)
    assert len(formulas) == 1
    f = formulas[0]
    assert f["count"] == 3
    assert f["text"] == "ὠκὺς Ἀχιλλεύς"  # 2 vs 1 occurrence wins the tie
    assert f["lemmaKeys"] == ["w)ku/s", "*)axilleu/s"]
    assert f["refs"] == [
        {"book": 1, "line": 1},
        {"book": 1, "line": 2},
        {"book": 1, "line": 3},
    ]


def test_formulas_from_occurrences_prunes_subgram_with_identical_ref_set():
    # "πόδας ὠκὺς Ἀχιλλεύς" (3-gram) occurs on the same 3 lines as its own
    # sub-gram "ὠκὺς Ἀχιλλεύς" (2-gram) -- the 2-gram is pure redundancy and
    # must be dropped.
    long_lemma = ("pou/s", "w)ku/s", "*)axilleu/s")
    short_lemma = ("w)ku/s", "*)axilleu/s")
    occs = []
    for line in (1, 2, 3):
        occs.append(_occ(long_lemma, ("πόδας", "ὠκὺς", "Ἀχιλλεύς"), 1, line))
        occs.append(_occ(short_lemma, ("ὠκὺς", "Ἀχιλλεύς"), 1, line))
    formulas = ae.formulas_from_occurrences(occs)
    assert [f["lemmaKeys"] for f in formulas] == [list(long_lemma)]


def test_formulas_from_occurrences_keeps_subgram_with_a_broader_ref_set():
    # The 2-gram recurs on a 4th line where the 3-gram does NOT -- it is a
    # genuinely broader formula and must be kept alongside the 3-gram.
    long_lemma = ("pou/s", "w)ku/s", "*)axilleu/s")
    short_lemma = ("w)ku/s", "*)axilleu/s")
    occs = []
    for line in (1, 2, 3):
        occs.append(_occ(long_lemma, ("πόδας", "ὠκὺς", "Ἀχιλλεύς"), 1, line))
        occs.append(_occ(short_lemma, ("ὠκὺς", "Ἀχιλλεύς"), 1, line))
    occs.append(_occ(short_lemma, ("ὠκὺς", "Ἀχιλλεύς"), 1, 9))
    formulas = ae.formulas_from_occurrences(occs)
    lemma_key_sets = {tuple(f["lemmaKeys"]) for f in formulas}
    assert long_lemma in lemma_key_sets
    assert short_lemma in lemma_key_sets


# ── run(): end-to-end fixture (fake corpus + fake Diogenes source) ────────


def _fixture_manifest(tmp_path: Path) -> Manifest:
    diogenes_dir = tmp_path / "diogenes"
    diogenes_dir.mkdir()
    (diogenes_dir / "greek-analyses.txt").write_text(
        "*)axilleu/s\t{1 9 *)axilleu/s\tAchilles\tmasc nom sg}\n",
        encoding="utf-8",
    )
    data = {
        "work": {"id": "fixture", "greek_source": "unused.xml"},
        "sources": {
            "tlg_dir_env": "TLG_DIR_UNUSED",
            "tlg_dir_default": ".",
            "diogenes_server": ".",
            "diogenes_data": str(diogenes_dir),
        },
    }
    return Manifest(data, tmp_path / "fixture.yaml")


def _write_book(dist_dir: Path, book_n: int, lines: list[dict]) -> None:
    dist_dir.mkdir(parents=True, exist_ok=True)
    doc = {
        "book": book_n,
        "segments": [{"id": f"{book_n}:1", "column": str(book_n), "greek": lines}],
    }
    (dist_dir / f"book-{book_n:02d}.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8"
    )


def _tok(t, o, k):
    return {"t": t, "o": o, "k": k}


def _setup_fixture_corpus(tmp_path: Path, monkeypatch) -> tuple[Manifest, Path]:
    manifest = _fixture_manifest(tmp_path)
    dist_dir = tmp_path / "build" / "dist" / "fixture"

    # "πόδας ὠκὺς Ἀχιλλεύς" (Achilles swift-footed), repeated 3x plus one
    # distractor line that only has "δῖος Ἀχιλλεύς" -- a shorter, separate
    # 2-gram that should also qualify.
    lines = []
    for i, n in enumerate((1, 2, 3), start=1):
        lines.append({
            "n": n,
            "text": "πόδας ὠκὺς Ἀχιλλεύς",
            "tokens": [
                _tok("πόδας", 0, "po/das"),
                _tok("ὠκὺς", 6, "w)ku/s"),
                _tok("Ἀχιλλεύς", 11, "a)xilleu/s"),
            ],
        })
    lines.append({
        "n": 4,
        "text": "δῖος Ἀχιλλεύς",
        "tokens": [
            _tok("δῖος", 0, "di=os"),
            _tok("Ἀχιλλεύς", 5, "a)xilleu/s"),
        ],
    })
    _write_book(dist_dir, 1, lines)

    analyses = {
        "po/das": [{"lemma": "pou/s", "gloss": "foot", "parse": "masc acc pl", "lsj": [], "cunliffe": []}],
        "w)ku/s": [{"lemma": "w)ku/s", "gloss": "swift", "parse": "masc nom sg", "lsj": [], "cunliffe": []}],
        "di=os": [{"lemma": "di=os", "gloss": "divine", "parse": "masc nom sg", "lsj": [], "cunliffe": []}],
    }
    (dist_dir / "analyses.json").write_text(json.dumps(analyses, ensure_ascii=False), encoding="utf-8")

    characters_dir = tmp_path / "apparatus"
    characters_dir.mkdir()
    characters = {
        "status": "draft",
        "characters": [
            {"id": "achilles", "greek": "Ἀχιλλεύς"},
            {"id": "unresolvable", "greek": "Ζζζζζζ"},  # never in the fixture analyses file
        ],
    }
    (characters_dir / "characters.json").write_text(
        json.dumps(characters, ensure_ascii=False), encoding="utf-8"
    )

    monkeypatch.setattr(ae, "BUILD_DIR", tmp_path / "build")
    monkeypatch.setattr(ae, "CHARACTERS_PATH", characters_dir / "characters.json")
    return manifest, dist_dir


def test_run_emits_epithets_json_with_expected_formula(tmp_path, monkeypatch):
    manifest, dist_dir = _setup_fixture_corpus(tmp_path, monkeypatch)
    result = ae.run(manifest)

    assert result["entities_total"] == 2
    assert result["entities_unresolved"] == ["unresolvable"]

    doc = json.loads((dist_dir / "epithets.json").read_text(encoding="utf-8"))
    assert [e["entity"] for e in doc] == ["achilles"]
    formulas = {tuple(f["lemmaKeys"]): f for f in doc[0]["formulas"]}
    # The maximal 3-gram "πόδας ὠκὺς Ἀχιλλεύς" is reported...
    assert ("pou/s", "w)ku/s", "*)axilleu/s") in formulas
    assert formulas[("pou/s", "w)ku/s", "*)axilleu/s")]["count"] == 3
    assert formulas[("pou/s", "w)ku/s", "*)axilleu/s")]["text"] == "πόδας ὠκὺς Ἀχιλλεύς"
    # ...and its 2-gram sub-formula "ὠκὺς Ἀχιλλεύς" shares the identical
    # 3-line ref set, so maximal-formula pruning drops it as redundant.
    assert ("w)ku/s", "*)axilleu/s") not in formulas
    # "δῖος Ἀχιλλεύς" only occurs once (book 1 line 4), below
    # MIN_FORMULA_COUNT, so it must not appear either.
    assert ("di=os", "*)axilleu/s") not in formulas


def test_run_is_deterministic_across_repeated_runs(tmp_path, monkeypatch):
    manifest, dist_dir = _setup_fixture_corpus(tmp_path, monkeypatch)
    ae.run(manifest)
    first = (dist_dir / "epithets.json").read_bytes()
    ae.run(manifest)
    second = (dist_dir / "epithets.json").read_bytes()
    assert first == second


# ── noun-epithet filter (John's ruling 2026-12-03: epithets only) ──────────


def _an(lemma, parse):
    return {"lemma": lemma, "parse": parse}


NAME_NOM = [_an("*)axilleu/s", "masc nom sg")]


def test_parse_features_reads_case_gender_number_and_ignores_dialect_notes():
    assert ae.parse_features("masc/fem nom/voc pl (doric aeolic)") == (
        frozenset({"nom", "voc"}), frozenset({"masc", "fem"}), frozenset({"pl"}),
    )


def test_parse_features_rejects_verbs_infinitives_and_indeclinables():
    assert ae.parse_features("imperf ind act 3rd sg") is None
    assert ae.parse_features("pres inf act") is None
    assert ae.parse_features("indeclform (particle)") is None
    assert ae.parse_features("epic (indeclform adverb)") is None
    assert ae.parse_features("masc/fem/neut acc 3rd sg (epic ionic)") is None  # μιν


def test_parse_features_keeps_perfect_participles():
    assert ae.parse_features("perf part mp masc nom sg") is not None


def test_window_filter_keeps_agreeing_adjective():
    toks = [[_an("w)ku/s", "masc nom sg")], NAME_NOM]
    assert ae.window_is_epithet(toks, 1, 0, 2)


def test_window_filter_drops_noun_in_another_case():
    # Ἀχιλεὺς Τρώεσσι
    toks = [NAME_NOM, [_an("*trw/s", "masc dat pl")]]
    assert not ae.window_is_epithet(toks, 0, 0, 2)


def test_window_filter_drops_participle_agreeing_with_someone_else():
    # Ἀχιλλῆϊ δαμασθείς: the participle is nominative, the name dative.
    toks = [[_an("*)axilleu/s", "masc dat sg")], [_an("dama/zw", "aor part pass masc nom sg")]]
    assert not ae.window_is_epithet(toks, 0, 0, 2)


def test_window_filter_drops_pronoun_even_when_it_agrees():
    toks = [NAME_NOM, [_an("au)to/s", "masc nom sg")]]
    assert not ae.window_is_epithet(toks, 0, 0, 2)
    # οἷος Ὀδυσσεύς: correlative pronoun
    toks = [[_an("oi(=os", "masc nom sg")], NAME_NOM]
    assert not ae.window_is_epithet(toks, 1, 0, 2)


def test_window_filter_drops_verb_and_particle():
    toks = [[_an("pro/sfhmi", "imperf ind act 3rd sg")], NAME_NOM]
    assert not ae.window_is_epithet(toks, 1, 0, 2)
    toks = [[_an("de/", "indeclform (particle)")], NAME_NOM]
    assert not ae.window_is_epithet(toks, 1, 0, 2)


def test_window_filter_second_name_token_must_agree():
    # Πρίαμος Πριάμοιό τε παῖδες: the genitive starts another phrase
    toks = [[_an("*pri/amos", "masc nom sg")], [_an("*pri/amos", "masc gen sg")]]
    assert not ae.window_is_epithet(toks, 0, 0, 2)
    # Ἆρες Ἄρες: same case, kept
    voc = [_an("*)/arhs", "masc voc sg")]
    assert ae.window_is_epithet([voc, voc], 0, 0, 2)


def test_window_filter_drops_gender_mismatch():
    toks = [[_an("dw=ron", "neut nom/voc/acc pl")], [_an("*)axilleu/s", "masc acc sg")]]
    assert not ae.window_is_epithet(toks, 1, 0, 2)


def test_window_filter_governed_word_needs_its_governor_beside_it():
    podas = [_an("pou/s", "masc acc pl")]
    okus = [_an("w)ku/s", "masc nom sg")]
    # πόδας ὠκὺς Ἀχιλλεύς: kept
    assert ae.window_is_epithet([podas, okus, NAME_NOM], 2, 0, 3)
    # Ἀχιλῆα πόδας: πόδας at the edge without its adjective
    name_acc = [_an("*)axilleu/s", "masc acc sg")]
    assert not ae.window_is_epithet([name_acc, podas, okus], 0, 0, 2)


# ── real Iliad data (skips loudly when the corpus or Diogenes is absent) ──

import pytest  # noqa: E402

_REAL_DIST_ROOT = ROOT / "build" / "dist"


def _run_real(work, tmp_path_factory):
    manifest = Manifest.for_work(work)
    real = _REAL_DIST_ROOT / manifest.work_id
    analyses_txt = manifest.diogenes_data() / "greek-analyses.txt"
    if not (real / "analyses.json").exists() or not analyses_txt.exists():
        pytest.skip(f"real {work} data absent ({real}, {analyses_txt}) -- NOT TESTED")
    build = tmp_path_factory.mktemp("build")
    dist = build / "dist" / manifest.work_id
    dist.mkdir(parents=True)
    for f in [real / "analyses.json", *sorted(real.glob("book-*.json"))]:
        (dist / f.name).symlink_to(f)
    mp = pytest.MonkeyPatch()
    mp.setattr(ae, "BUILD_DIR", build)
    try:
        ae.run(manifest)
    finally:
        mp.undo()
    doc = json.loads((dist / "epithets.json").read_text(encoding="utf-8"))
    return {e["entity"]: {f["text"] for f in e["formulas"]} for e in doc}


@pytest.fixture(scope="module")
def real_iliad_formulas(tmp_path_factory):
    return _run_real("Iliad", tmp_path_factory)


@pytest.fixture(scope="module")
def real_odyssey_formulas(tmp_path_factory):
    return _run_real("Odyssey", tmp_path_factory)


def _norm(text):
    import unicodedata
    return unicodedata.normalize("NFC", text).rstrip(",.;:·")


ACHILLES_KEEP = [
    "δῖος Ἀχιλλεύς", "πόδας ὠκὺς Ἀχιλλεύς", "ποδάρκης δῖος Ἀχιλλεύς",
    "Πηλεΐδῃ Ἀχιλῆϊ", "Πηληϊάδεω Ἀχιλῆος", "θεοῖς ἐπιείκελ' Ἀχιλλεῦ",
    "Ἀχιλλῆα πτολίπορθον", "Ἀχιλῆα πόδας ταχύν", "ὠκὺς Ἀχιλλεύς",
    "φαίδιμ' Ἀχιλλεῦ", "Ἀχιλλῆα ῥηξήνορα", "Ἀχιλῆϊ δαΐφρονι", "Ἀχιλῆος ἀμύμονος",
]
ACHILLES_DROP = [
    "Ἀχιλεὺς Τρώεσσι", "χερσὶν Ἀχιλλῆος", "Ἀχιλλεὺς αὐτὸς", "Ἀχιλλῆος θῆκε",
    "Ἀχιλλῆϊ δαμασθείς", "Ἀχιλῆα πόδας", "ἄγων Ἀχιλῆϊ", "αὐτὰρ Ἀχιλλεὺς",
    "ὦ Ἀχιλεῦ", "προσέφη πόδας ὠκὺς Ἀχιλλεύς",
    "τὸν δ' ἀπαμειβόμενος προσέφη πόδας ὠκὺς Ἀχιλλεύς",
]


@pytest.mark.parametrize("text", ACHILLES_KEEP)
def test_real_iliad_keeps_achilles_epithet(real_iliad_formulas, text):
    assert _norm(text) in {_norm(t) for t in real_iliad_formulas["achilles"]}


@pytest.mark.parametrize("text", ACHILLES_DROP)
def test_real_iliad_drops_achilles_non_epithet(real_iliad_formulas, text):
    assert _norm(text) not in {_norm(t) for t in real_iliad_formulas["achilles"]}


def test_real_iliad_drops_every_speech_introduction(real_iliad_formulas):
    verbs = ("προσέφη", "ἀπαμειβόμενος", "προσέειπε", "ἔειπε", "μετέειπε")
    leaks = [t for ts in real_iliad_formulas.values() for t in ts if any(v in t for v in verbs)]
    assert leaks == []


@pytest.mark.parametrize("entity,text", [
    ("agamemnon", "ἄναξ ἀνδρῶν Ἀγαμέμνων"),
    ("menelaus", "βοὴν ἀγαθὸς Μενέλαος"),
    ("athena", "γλαυκῶπις Ἀθήνη"),
])
def test_real_iliad_keeps_other_epithets(real_iliad_formulas, entity, text):
    assert _norm(text) in {_norm(t) for t in real_iliad_formulas[entity]}


def _has(formulas, entity, text):
    return _norm(text) in {_norm(t) for t in formulas.get(entity, ())}


# ── second pass (orchestrator rulings 2026-12-03) ─────────────────────────


def test_window_filter_needs_one_case_for_the_whole_window():
    # πόρε Φοῖβος Ἀπόλλων: Ἀπόλλων can be nom or voc; πόρε (voc of πόρος)
    # and Φοῖβος (nom) each agree with one reading, never with the same one.
    name = [_an("*)apo/llwn", "masc nom/voc sg")]
    pore = [_an("po/ros", "masc voc sg"), _an("po/rw", "aor ind act 3rd sg")]
    phoibos = [_an("*foi=bos", "masc nom sg")]
    assert not ae.window_is_epithet([pore, phoibos, name], 2, 0, 3)
    assert ae.window_is_epithet([pore, phoibos, name], 2, 1, 3)


def test_parse_features_admits_only_perfect_participles():
    assert ae.parse_features("perf part mp masc nom sg (epic)") is not None  # πεπνυμένος
    assert ae.parse_features("aor part act masc nom sg") is None             # ἰδών
    assert ae.parse_features("pres part act masc voc sg") is None            # ἀνδρῶν < ἀνδρόω
    assert ae.parse_features("fut part act fem nom sg") is None


def test_window_filter_keeps_genitive_governed_by_kinship_noun():
    # Διὸς θυγάτηρ Ἀφροδίτη
    dios = [_an("*zeu/s", "masc gen sg")]
    thug = [_an("quga/thr", "fem nom sg")]
    name = [_an("*)afrodi/th", "fem nom sg")]
    assert ae.window_is_epithet([dios, thug, name], 2, 0, 3)
    # the genitive's own adjective, on the far side of the governor:
    # Ἀλέξανδρος Ἑλένης πόσις ἠϋκόμοιο
    alex = [_an("*)ale/candros", "masc nom sg")]
    helen = [_an("*(ele/nh", "fem gen sg")]
    posis = [_an("po/sis1", "masc nom sg")]
    eukomoio = [_an("h)u/+komos", "masc/fem gen sg (epic)")]
    assert ae.window_is_epithet([alex, helen, posis, eukomoio], 0, 0, 4)


def test_window_filter_keeps_fathers_genitive_beside_an_epithet():
    # Ἰκαρίοιο περίφρων Πηνελόπεια has the shape of Ὀϊλῆος ταχὺς Αἴας: the
    # father's name in the genitive beside an agreeing epithet (fourth-pass
    # ruling; this reverses the second-pass "let it drop").
    ik = [_an("*)ika/rios", "masc/neut gen sg (epic)")]
    peri = [_an("peri/frwn", "masc/fem nom/voc sg")]
    name = [_an("*phnelo/peia", "fem nom sg")]
    assert ae.window_is_epithet([ik, peri, name], 2, 0, 3)
    kourh = [_an("ko/rh", "fem nom/voc sg (epic ionic)")]
    assert ae.window_is_epithet([kourh, ik, peri, name], 3, 0, 4)


def test_window_filter_keeps_periphrasis_on_genitive_name():
    # ἱερὸν μένος Ἀλκινόοιο
    hieron = [_an("i(ero/s", "neut nom/voc/acc sg")]
    menos = [_an("me/nos", "neut nom/voc/acc sg")]
    name = [_an("*)alki/noos", "masc gen sg")]
    assert ae.window_is_epithet([hieron, menos, name], 2, 0, 3)
    # without its adjective the periphrasis is not kept
    assert not ae.window_is_epithet([hieron, menos, name], 2, 1, 3)
    # a non-periphrasis noun in the same slot does not qualify
    dwma = [_an("dw=ma", "neut nom/voc/acc sg")]
    assert not ae.window_is_epithet([hieron, dwma, name], 2, 0, 3)


def test_derived_adjective_is_not_the_name():
    assert ae.is_derived_name_form("ἀρήϊος", "Ἄρης")
    assert ae.is_derived_name_form("Τελαμώνιος", "Τελαμών")
    assert ae.is_derived_name_form("Τελαμωνιάδης", "Τελαμών")
    assert ae.is_derived_name_form("Πηληϊάδεω", "Πηλεύς")
    assert ae.is_derived_name_form("Πριαμίδης", "Πρίαμος")
    for form, head in [("Ἄρηϊ", "Ἄρης"), ("Ἄρηα", "Ἄρης"), ("Ἆρες", "Ἄρης"),
                       ("Τελαμῶνος", "Τελαμών"), ("Ἀχιλλῆϊ", "Ἀχιλλεύς"),
                       ("Διός", "Ζεύς"), ("Θέτιδος", "Θέτις"), ("Ἀλκινόοιο", "Ἀλκίνοος"),
                       ("Ἀρτέμιδος", "Ἄρτεμις"), ("Βρισηΐδα", "Βρισηΐς")]:
        assert not ae.is_derived_name_form(form, head), form


@pytest.mark.parametrize("entity,text", [
    ("agamemnon", "Ἀτρεΐδης εὐρὺ κρείων Ἀγαμέμνων"),
    ("aphrodite", "Διὸς θυγάτηρ Ἀφροδίτη"),
    ("apollo", "Διὸς υἱὸς Ἀπόλλων"),
    ("paris", "Ἀλέξανδρος Ἑλένης πόσις ἠϋκόμοιο"),
])
def test_real_iliad_keeps_governed_genitive_formulas(real_iliad_formulas, entity, text):
    assert _has(real_iliad_formulas, entity, text)


@pytest.mark.parametrize("entity,text", [
    ("penelope", "κούρη Ἰκαρίοιο περίφρων Πηνελόπεια"),
    ("calypso", "Καλυψώ δῖα θεάων"),
    ("alcinous", "ἱερὸν μένος Ἀλκινόοιο"),
    ("alcinous", "Ἀλκίνοε κρεῖον πάντων ἀριδείκετε λαῶν"),
    ("telemachus", "ἱερὴ ἲς Τηλεμάχοιο"),
    ("telemachus", "Τηλέμαχος πεπνυμένος"),
    ("odysseus", "Ὀδυσῆα φίλον πόσιν"),
])
def test_real_odyssey_keeps(real_odyssey_formulas, entity, text):
    assert _has(real_odyssey_formulas, entity, text)


@pytest.mark.parametrize("entity,text", [
    ("alcinous", "μένος Ἀλκινόοιο"),
    ("agamemnon", "ἀνδρῶν Ἀγάμεμνον"),
])
def test_real_odyssey_drops(real_odyssey_formulas, entity, text):
    assert not _has(real_odyssey_formulas, entity, text)


@pytest.mark.parametrize("entity,text", [
    ("agamemnon", "ἰδὼν κρείων Ἀγαμέμνων"),
    ("apollo", "πόρε Φοῖβος Ἀπόλλων"),
    ("patroclus", "Πατρόκλοιο θανόντος"),
    ("hera", "Ἥρη λισσομένη"),
])
def test_real_iliad_drops_non_perfect_participles_and_split_cases(real_iliad_formulas, entity, text):
    assert not _has(real_iliad_formulas, entity, text)


def test_real_iliad_keeps_appositions(real_iliad_formulas):
    # pruned into its longer form, which shares its refs
    assert _has(real_iliad_formulas, "meriones", "Μηριόνης θεράπων ἐῢς Ἰδομενῆος")


def test_real_iliad_derived_adjectives_do_not_count_as_the_name(real_iliad_formulas):
    # Τελαμώνιος Αἴας belongs to Ajax, and never to Telamon.
    assert _has(real_iliad_formulas, "ajax-telamonian", "Τελαμώνιος Αἴας")
    assert not _has(real_iliad_formulas, "telamon", "Τελαμώνιος Αἴας")
    assert _has(real_iliad_formulas, "menelaus", "Μενέλαος ἀρήϊος")
    assert not _has(real_iliad_formulas, "ares", "Μενέλαος ἀρήϊος")


# ── a name token is singular (orchestrator ruling 2026-12-03) ─────────────


def test_name_token_must_be_able_to_parse_singular():
    assert ae.can_be_singular([_an("*)axilleu/s", "masc nom sg")])
    assert ae.can_be_singular([_an("*trw/s", "masc nom/voc pl"), _an("*trw/s", "masc dat sg")])
    assert not ae.can_be_singular([_an("*trw/s", "masc nom/voc pl")])        # Τρῶες
    assert not ae.can_be_singular([_an("*ai)/as", "masc nom/voc/acc dual")])  # Αἴαντε


@pytest.mark.parametrize("entity,text", [
    ("tros", "Τρῶες ὑπέρθυμοι"),
    ("dardanus", "Δάρδανοι ἀγχιμαχηταὶ"),
])
def test_real_iliad_plural_peoples_are_not_the_eponym(real_iliad_formulas, entity, text):
    assert not _has(real_iliad_formulas, entity, text)


# ── fourth pass: real epithets the cross-family review found dropped ──────


def test_oblique_words_governed_by_an_epithet_beside_it():
    mer = [_an("*mhrio/nhs", "masc nom sg")]
    atal = [_an("a)ta/lantos", "masc/fem nom sg")]
    enyal = [_an("*)enua/lios", "masc dat sg")]
    andr = [_an("a)ndreifo/nths", "masc dat sg (attic epic ionic)")]
    assert ae.window_is_epithet([mer, atal, enyal, andr], 0, 0, 4)
    # Ὀδυσῆα Διὶ μῆτιν ἀτάλαντον: two obliques in a row before their adjective
    od = [_an("*)odusseu/s", "masc acc sg (epic ionic)")]
    dii = [_an("*zeu/s", "masc dat sg")]
    metin = [_an("mh=tis", "fem acc sg")]
    atalanton = [_an("a)ta/lantos", "masc/fem acc sg")]
    assert ae.window_is_epithet([od, dii, metin, atalanton], 0, 0, 4)
    # but an oblique beside the NAME alone stays out (Ἀχιλῆα πόδας)
    assert not ae.window_is_epithet([od, dii], 0, 0, 2)


def test_genitive_after_role_noun_may_follow_its_adjective():
    # Μηριόνης θεράπων ἐῢς Ἰδομενῆος
    mer = [_an("*mhrio/nhs", "masc nom sg")]
    ther = [_an("qera/pwn", "masc nom sg")]
    eus = [_an("e)u/s", "masc/fem nom sg")]
    idom = [_an("*)idomeneu/s", "masc gen sg (epic ionic)")]
    assert ae.window_is_epithet([mer, ther, eus, idom], 0, 0, 4)


def test_neuter_noun_in_apposition_needs_case_and_number_not_gender():
    # Νέστορ Νηληϊάδη μέγα κῦδος Ἀχαιῶν
    nestor = [_an("*ne/stwr", "masc voc sg")]
    neleiade = [_an("*nhlhi+a/dhs", "masc voc sg")]
    mega = [_an("me/gas", "neut nom/voc/acc sg")]
    kudos = [{**_an("ku=dos", "neut nom/voc/acc sg"), "noun": True}]
    achaion = [_an("*)axaio/s", "masc/neut gen pl")]
    assert ae.window_is_epithet([nestor, neleiade, mega, kudos, achaion], 0, 0, 5)
    # an adjective still needs gender: neuter μέγα alone beside Νέστορ
    assert not ae.window_is_epithet([nestor, mega], 0, 0, 2)


def test_noun_lemmas_are_those_with_one_gender():
    analyses = {
        "ku=dos": [_an("ku=dos", "neut nom/voc/acc sg")],
        "me/ga": [_an("me/gas", "neut nom/voc/acc sg")],
        "me/gas": [_an("me/gas", "masc nom sg")],
    }
    assert ae.noun_lemmas(analyses.values()) == {"ku=dos"}


def test_can_be_singular_passes_tokens_with_no_number_information():
    assert ae.can_be_singular([])
    assert ae.can_be_singular([_an("x", "indeclform (particle)")])


def test_hermes_own_forms_are_not_derived():
    for form in ("Ἑρμείας", "Ἑρμείᾳ", "Ἑρμείαν", "Ἑρμείαο", "Ἑρμῆς"):
        assert not ae.is_derived_name_form(form, "Ἑρμῆς"), form


@pytest.mark.parametrize("entity,text", [
    ("ajax-telamonian", "Ὀϊλῆος ταχὺς Αἴας"),
    ("odysseus", "Ὀδυσῆα Διὶ μῆτιν ἀτάλαντον"),
    ("meriones", "Μηριόνης θεράπων ἐῢς Ἰδομενῆος"),
    ("meriones", "Μηριόνης ἀτάλαντος Ἐνυαλίῳ ἀνδρειφόντῃ"),
    ("patroclus", "διογενὲς Πατρόκλεες"),
    ("patroclus", "Πατρόκλεες ἱππεῦ"),
    ("patroclus", "Πατρόκλεες ἱπποκέλευθε"),
    ("aeneas", "Αἰνεία Τρώων βουληφόρε"),
    ("nestor", "Νέστορ Νηληϊάδη μέγα κῦδος Ἀχαιῶν"),
    ("ajax-telamonian", "Αἶαν διογενὲς Τελαμώνιε κοίρανε λαῶν"),
    ("ares", "Ἄρης ἆτος πολέμοιο"),
])
def test_real_iliad_keeps_fourth_pass(real_iliad_formulas, entity, text):
    assert _has(real_iliad_formulas, entity, text)


@pytest.mark.parametrize("entity,text", [
    ("helen", "Ἑλένη Διὸς ἐκγεγαυῖα"),
    ("telemachus", "Τηλέμαχʼ ὑψαγόρη μένος ἄσχετε"),
    ("eurycleia", "Εὐρύκλειʼ Ὦπος θυγάτηρ Πεισηνορίδαο"),
])
def test_real_odyssey_keeps_fourth_pass(real_odyssey_formulas, entity, text):
    assert _has(real_odyssey_formulas, entity, text)


def test_fathers_genitive_must_be_masculine():
    # Ζεῦ πάτερ Ἴδηθεν: Morpheus offers a feminine genitive of Ἴδη
    zeu = [_an("*zeu/s", "masc voc sg")]
    pater = [_an("path/r", "masc voc sg")]
    idethen = [_an("*)/idh", "fem gen sg (epic)"), _an("*)/idh", "indeclform (adverb)")]
    assert not ae.window_is_epithet([zeu, pater, idethen], 0, 0, 3)
