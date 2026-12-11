import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

from homer_pipeline import apparatus_vocab as v
from homer_pipeline.config import Manifest


# ── resolve_lemma / is_proper_name: the two pure lookups everything else
#    is built on ────────────────────────────────────────────────────────────


def test_resolve_lemma_takes_first_analyses_entry():
    analyses = {"k1": [{"lemma": "primary"}, {"lemma": "homonym"}]}
    assert v.resolve_lemma({"t": "x", "k": "k1"}, analyses) == "primary"


def test_resolve_lemma_returns_none_for_unresolved_key():
    # A token key with no analyses entry at all must never fall back to the
    # raw Beta Code key -- that is not a real "word to know" (see module
    # docstring), so it is simply not counted.
    assert v.resolve_lemma({"t": "x", "k": "missing"}, {}) is None


def test_is_proper_name_true_for_star_prefixed_lemma():
    # Real corpus example: Ἕκτωρ resolves to the Beta Code lemma
    # '*(/ektwr' -- the '*' is exactly the capitalization signal
    # stage4_morphology/beta.py's capital_key produces for a proper name.
    assert v.is_proper_name("*(/ektwr") is True


def test_is_proper_name_false_for_ordinary_lemma():
    assert v.is_proper_name("mh=nis") is False


# ── HOMOGRAPH_LEMMA: curated surface-form override (ship/temple) ─────────────


def test_resolve_lemma_applies_homograph_override():
    # νηός is gen sg of ναῦς "ship"; Morpheus ranks ναός "temple" first. The
    # curated override re-ranks to ναῦς, which IS among the token's analyses.
    analyses = {"nho/s": [{"lemma": "nao/s"}, {"lemma": "nau=s"}]}
    assert v.resolve_lemma({"t": "νηὸς", "k": "nho/s"}, analyses) == "nau=s"


def test_resolve_lemma_homograph_override_ignored_when_target_absent():
    # SAFETY: the override only re-ranks Morpheus's OWN candidates. If a corpus
    # change means the target lemma is no longer analysed for this form, we fall
    # back to first-entry-wins rather than fabricate the override lemma.
    analyses = {"nho/s": [{"lemma": "nao/s"}]}  # no nau=s candidate
    assert v.resolve_lemma({"t": "νηὸς", "k": "nho/s"}, analyses) == "nao/s"


def test_homograph_targets_are_purely_reranking_not_fabrication():
    """Every override must re-rank one of Morpheus's OWN analyses for that
    form, never invent a lemma.

    This used to pin the table to the three ship forms by name, which said
    nothing about the property the table actually has to hold and failed the
    moment the table legitimately grew. Checked against the shipped analyses
    instead: for each entry, the target must appear among the candidates for
    that surface form in at least one work — which is the thing that makes an
    override a re-ranking rather than a fabrication.
    """
    import json
    dist = REAL_DIST_DIR
    if not (dist / "iliad").is_dir():
        import pytest
        pytest.skip("requires a local build/dist")
    candidates: dict[str, set[str]] = {}
    for work in ("iliad", "odyssey"):
        f = dist / work / "analyses.json"
        if not f.exists():
            continue
        for key, entries in json.loads(f.read_text(encoding="utf-8")).items():
            candidates.setdefault(key, set()).update(
                e.get("lemma") for e in entries)
    fabricated = [
        (form, target) for form, target in v.HOMOGRAPH_LEMMA.items()
        if target not in candidates.get(form, set())
    ]
    assert fabricated == [], f"targets Morpheus never offers: {fabricated}"


def test_ghost_lemmata_are_never_the_only_analysis():
    """Skipping a ghost must stand a token down to a real lemma, not to nothing.

    χάω is LSJ's "coined as etym. of χάος by Simp. in Ph. 620.14" — a sixth
    century AD invention that was winning 39 Homeric forms.
    """
    import json
    dist = REAL_DIST_DIR
    if not (dist / "iliad").is_dir():
        import pytest
        pytest.skip("requires a local build/dist")
    stranded = []
    for work in ("iliad", "odyssey"):
        f = dist / work / "analyses.json"
        if not f.exists():
            continue
        for key, entries in json.loads(f.read_text(encoding="utf-8")).items():
            lemmas = {e.get("lemma") for e in entries}
            if lemmas and lemmas <= v.GHOST_LEMMA:
                stranded.append((work, key))
    assert stranded == [], f"only a ghost analysis: {stranded}"


# ── top_stoplist: mechanical, no hand list ──────────────────────────────────


def test_top_stoplist_picks_n_most_frequent_with_deterministic_tiebreak():
    pooled = Counter({"a": 5, "b": 5, "c": 3, "d": 1})
    # a and b tie at count 5 -> alphabetical tiebreak picks 'a' before 'b'.
    assert v.top_stoplist(pooled, size=1) == {"a"}
    assert v.top_stoplist(pooled, size=2) == {"a", "b"}
    assert v.top_stoplist(pooled, size=3) == {"a", "b", "c"}


def test_pooled_lemma_counts_sums_across_works_and_books():
    per_work = {
        "workA": {1: Counter({"x": 2}), 2: Counter({"x": 1, "y": 4})},
        "workB": {1: Counter({"x": 3, "y": 1})},
    }
    pooled = v.pooled_lemma_counts(per_work)
    assert pooled == Counter({"x": 6, "y": 5})


# ── book_vocab_entries: ranking + the two independent filters ──────────────


def test_book_vocab_entries_excludes_stoplisted_lemmas():
    counts = Counter({"stopword": 50, "content": 5})
    entries, _ = v.book_vocab_entries(counts, stoplist={"stopword"}, gloss_map={"content": "a gloss"})
    assert [e["lemma"] for e in entries] == ["content"]


def test_book_vocab_entries_excludes_proper_names_and_reports_them():
    counts = Counter({"*propername": 40, "commonword": 5})
    entries, proper = v.book_vocab_entries(counts, stoplist=set(), gloss_map={})
    assert [e["lemma"] for e in entries] == ["commonword"]
    assert proper == {"*propername"}


def test_book_vocab_entries_ranks_by_count_desc_then_lemma_asc():
    counts = Counter({"zeta": 3, "alpha": 3, "beta": 5})
    entries, _ = v.book_vocab_entries(counts, stoplist=set(), gloss_map={})
    assert [e["lemma"] for e in entries] == ["beta", "alpha", "zeta"]


def test_book_vocab_entries_caps_at_limit():
    counts = Counter({f"w{i}": 10 - i for i in range(10)})
    entries, _ = v.book_vocab_entries(counts, stoplist=set(), gloss_map={}, limit=3)
    assert len(entries) == 3
    assert [e["lemma"] for e in entries] == ["w0", "w1", "w2"]


def test_book_vocab_entries_honesty_omits_gloss_key_when_none_found():
    # HONESTY RULE: no fabricated placeholder text -- the key is simply absent.
    counts = Counter({"glossed": 5, "glossless": 4})
    entries, _ = v.book_vocab_entries(
        counts, stoplist=set(), gloss_map={"glossed": "a real gloss"}
    )
    by_lemma = {e["lemma"]: e for e in entries}
    assert by_lemma["glossed"]["gloss"] == "a real gloss"
    assert "gloss" not in by_lemma["glossless"]


# ── GLOSS_OVERRIDE: curated glosses win over Morpheus, fill the empty tail ──


def test_book_vocab_entries_gloss_override_wins_over_morpheus():
    # ἅλς: Morpheus's gloss is the rare masc "salt"; the curated override
    # supplies the dominant Homeric fem sense and MUST win.
    counts = Counter({"a(/ls": 10})
    entries, _ = v.book_vocab_entries(counts, stoplist=set(), gloss_map={"a(/ls": "salt"})
    assert entries[0]["gloss"] == "sea, brine"


def test_book_vocab_entries_gloss_override_fills_morpheus_empty_tail():
    # A lemma Morpheus never glossed (absent from gloss_map) still gets a gloss
    # when it is in the curated table.
    counts = Counter({"kefalh/": 7})
    entries, _ = v.book_vocab_entries(counts, stoplist=set(), gloss_map={})
    assert entries[0]["gloss"] == "head"


def test_gloss_override_pins_hals_as_sea_not_salt():
    # Regression pin for the reported defect: ἅλς must read as sea/brine.
    assert "salt" not in v.GLOSS_OVERRIDE["a(/ls"]
    assert v.GLOSS_OVERRIDE["a(/ls"] == "sea, brine"


def test_gloss_overrides_are_short_and_nonempty():
    # Every curated gloss stays within the length budget and is real text.
    for lemma, gloss in v.GLOSS_OVERRIDE.items():
        assert gloss.strip(), lemma
        assert len(gloss) <= v.MAX_GLOSS_LEN, lemma


# ── lemma_gloss_map: honest, deterministic, first-non-empty-wins ───────────


def test_lemma_gloss_map_skips_lemmata_with_no_non_empty_gloss(tmp_path):
    dist_dir = tmp_path / "work"
    dist_dir.mkdir()
    (dist_dir / "analyses.json").write_text(
        json.dumps({
            "k1": [{"lemma": "hasgloss", "gloss": "a gloss"}],
            "k2": [{"lemma": "nogloss", "gloss": ""}],
            "k3": [{"lemma": "properonly"}],
        }),
        encoding="utf-8",
    )
    gloss_map = v.lemma_gloss_map(dist_dir)
    assert gloss_map == {"hasgloss": "a gloss"}


def test_lemma_gloss_map_first_non_empty_wins_deterministically(tmp_path):
    dist_dir = tmp_path / "work"
    dist_dir.mkdir()
    # Two keys resolve to the same lemma with different glosses; sorted-key
    # iteration means 'k1' (alphabetically first) wins over 'k2'.
    (dist_dir / "analyses.json").write_text(
        json.dumps({
            "k2": [{"lemma": "shared", "gloss": "second"}],
            "k1": [{"lemma": "shared", "gloss": "first"}],
        }),
        encoding="utf-8",
    )
    assert v.lemma_gloss_map(dist_dir) == {"shared": "first"}


def test_capped_gloss_truncates_on_word_boundary():
    long_gloss = "word " * 30  # far past MAX_GLOSS_LEN
    capped = v._capped_gloss(long_gloss.strip())
    assert len(capped) <= v.MAX_GLOSS_LEN + 1  # +1 for the ellipsis char
    assert capped.endswith("…")
    assert not capped[:-1].endswith(" ")  # truncated cleanly, no dangling space


def test_capped_gloss_leaves_short_gloss_untouched():
    assert v._capped_gloss("sheep") == "sheep"


# ── run(): fixture-corpus integration, cross-epic pooling, determinism ─────


def _tok(k):
    return {"t": k, "o": 0, "k": k}


def _write_book(dist_dir: Path, book_n: int, token_keys: list[str]) -> None:
    dist_dir.mkdir(parents=True, exist_ok=True)
    doc = {
        "book": book_n,
        "segments": [{
            "id": f"{book_n}:1",
            "column": str(book_n),
            "greek": [{"n": 1, "tokens": [_tok(k) for k in token_keys]}],
        }],
    }
    (dist_dir / f"book-{book_n:02d}.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8"
    )


def _write_analyses(dist_dir: Path, entries: dict) -> None:
    dist_dir.mkdir(parents=True, exist_ok=True)
    (dist_dir / "analyses.json").write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")


ANALYSES_FIXTURE = {
    "k_common": [{"lemma": "commonword", "gloss": "a very frequent word"}],
    "k_target": [{"lemma": "targetword", "gloss": "the word we want to see ranked"}],
    "k_rare": [{"lemma": "rareword", "gloss": "a rare word"}],
    "k_noglossword": [{"lemma": "noglossword"}],
    "k_name": [{"lemma": "*ProperName"}],
    # unresolved key deliberately omitted -- a token using it has no entry.
}


def _fixture_manifest(tmp_path: Path, work_id: str = "fixture") -> Manifest:
    return Manifest({"work": {"id": work_id}}, tmp_path / f"{work_id}.yaml")


def _setup_two_work_fixture(tmp_path: Path, monkeypatch) -> tuple[Manifest, Path]:
    """Two works ('fixture' and 'other'), so the whole-corpus pooled stoplist
    genuinely differs from either work's own book counts -- this is what
    proves cross-epic pooling, not just per-work counting."""
    build_dir = tmp_path / "build"
    monkeypatch.setattr(v, "BUILD_DIR", build_dir)

    fixture_dist = build_dir / "dist" / "fixture"
    _write_analyses(fixture_dist, ANALYSES_FIXTURE)
    # k_common x8, k_target x5, k_rare x2, k_noglossword x1, k_name x6,
    # plus one unresolved token (skipped).
    _write_book(
        fixture_dist, 1,
        ["k_common"] * 8 + ["k_target"] * 5 + ["k_rare"] * 2
        + ["k_noglossword"] + ["k_name"] * 6 + ["k_unresolved"],
    )

    # The other work pushes k_common's POOLED total far higher than anything
    # in 'fixture' alone, so it lands in the stoplist only because of
    # cross-epic pooling.
    other_dist = build_dir / "dist" / "other"
    _write_analyses(other_dist, {"k_common": [{"lemma": "commonword", "gloss": "a very frequent word"}]})
    _write_book(other_dist, 1, ["k_common"] * 50)

    manifest = _fixture_manifest(tmp_path)
    return manifest, fixture_dist


def test_build_order_first_work_vocab_is_flagged_until_rerun(tmp_path, monkeypatch):
    """scripts/build-public.mjs builds the works one at a time, so the first
    work's vocab stage runs while the second has no books in dist yet and its
    stoplist pools the first work alone (the Iliad's lists, 2026-12-11).
    Preflight must catch that, and a re-run once every work is built must
    clear it -- the re-run build-public.mjs now makes after its works loop."""
    from homer_pipeline.preflight import WorkManifest, _validate_vocab_pooled

    build_dir = tmp_path / "build"
    monkeypatch.setattr(v, "BUILD_DIR", build_dir)
    monkeypatch.setattr(v, "STOPLIST_SIZE", 1)
    dist = build_dir / "dist"
    work_ids = ["fixture", "other"]

    # 'fixture' is built first: 'other' has nothing in dist yet. Alone,
    # 'fixture' stoplists its own top lemma (commonword, 8) and lists
    # targetword; pooled, 'other' makes otherword the top lemma instead, so
    # commonword belongs back on the list.
    _write_analyses(dist / "fixture", ANALYSES_FIXTURE)
    _write_book(dist / "fixture", 1, ["k_common"] * 8 + ["k_target"] * 5)
    first = v.run(_fixture_manifest(tmp_path, "fixture"), work_ids=work_ids)
    assert first["works_missing"] == ["other"]

    _write_analyses(dist / "other", {"k_other": [{"lemma": "otherword", "gloss": "x"}]})
    _write_book(dist / "other", 1, ["k_other"] * 50)
    second = v.run(_fixture_manifest(tmp_path, "other"), work_ids=work_ids)
    assert second["works_missing"] == []

    manifests = [
        WorkManifest(work_id=wid, path=tmp_path / f"{wid}.yaml",
                     data={"citation": {"scheme": "verse-line"}})
        for wid in work_ids
    ]
    problems: list = []
    _validate_vocab_pooled(dist, manifests, problems)
    assert [(p[0], p[1]) for p in problems] == [("fixture", "vocab.json")]
    assert "books ['1']" in problems[0][2]

    rerun = v.run(_fixture_manifest(tmp_path, "fixture"), work_ids=work_ids)
    assert rerun["works_missing"] == []
    lemmas = [e["lemma"] for e in json.loads((dist / "fixture" / "vocab.json").read_text())["books"]["1"]]
    assert lemmas == ["commonword", "targetword"]
    problems = []
    _validate_vocab_pooled(dist, manifests, problems)
    assert problems == []


def test_run_emits_vocab_json_with_draft_status_and_books(tmp_path, monkeypatch):
    manifest, fixture_dist = _setup_two_work_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(v, "STOPLIST_SIZE", 1)  # only 'commonword' should stoplist

    result = v.run(manifest, work_ids=["fixture", "other"])

    doc = json.loads((fixture_dist / "vocab.json").read_text(encoding="utf-8"))
    assert doc["status"] == "draft"
    assert set(doc["books"]) == {"1"}
    lemmas = [e["lemma"] for e in doc["books"]["1"]]
    # commonword: stoplisted (pooled top-1). *ProperName: proper-name filtered.
    assert "commonword" not in lemmas
    assert "*ProperName" not in lemmas
    # targetword (count 5) outranks rareword (count 2).
    assert lemmas.index("targetword") < lemmas.index("rareword")
    assert result["books_covered"] == 1
    assert result["proper_names_excluded_distinct"] == 1


def test_run_never_touches_book_json(tmp_path, monkeypatch):
    manifest, fixture_dist = _setup_two_work_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(v, "STOPLIST_SIZE", 1)
    book_path = fixture_dist / "book-01.json"
    before = book_path.read_bytes()

    v.run(manifest, work_ids=["fixture", "other"])

    assert book_path.read_bytes() == before


def test_run_honesty_omits_gloss_for_glossless_lemma(tmp_path, monkeypatch):
    manifest, fixture_dist = _setup_two_work_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(v, "STOPLIST_SIZE", 1)

    result = v.run(manifest, work_ids=["fixture", "other"])

    doc = json.loads((fixture_dist / "vocab.json").read_text(encoding="utf-8"))
    by_lemma = {e["lemma"]: e for e in doc["books"]["1"]}
    assert "gloss" not in by_lemma["noglossword"]
    assert result["total_entries"] == 3  # targetword, rareword, noglossword
    assert result["entries_with_gloss"] == 2


def test_run_is_deterministic_across_repeated_runs(tmp_path, monkeypatch):
    manifest, fixture_dist = _setup_two_work_fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(v, "STOPLIST_SIZE", 1)

    v.run(manifest, work_ids=["fixture", "other"])
    first = (fixture_dist / "vocab.json").read_bytes()
    v.run(manifest, work_ids=["fixture", "other"])
    second = (fixture_dist / "vocab.json").read_bytes()
    assert first == second


# ── real-book fixture assertion (skipped without a local build/dist) ───────

REAL_DIST_DIR = ROOT / "build" / "dist"


@pytest.mark.skipif(
    not (REAL_DIST_DIR / "odyssey").is_dir(),
    reason="requires a local build/dist/odyssey (homer_pipeline stage7, then vocab)",
)
def test_real_odyssey_book9_surfaces_the_cyclops_flocks_noun():
    # Od. 9 is the Cyclops episode: Polyphemus's flocks are the book's most
    # concrete recurring noun. Κύκλωψ itself is a proper name and correctly
    # excluded (see is_proper_name); 'μῆλον' (Beta Code 'mh=lon1') is the real
    # common noun this stage actually surfaces at the top of Od. 9's ranked
    # list against the live corpus (measured 2026-07-17: count 19, rank #2
    # behind the pronoun-ish 'τότε'). Pinned here so a future regression in
    # lemma resolution or the stoplist/proper-name filters is caught, not just
    # a byte-diff. The gloss was Morpheus's truncated "sheep" until stage 5
    # began deriving short defs from LSJ itself (μῆλον B, "sheep or goat").
    result = v.run(Manifest.for_work("Odyssey"), work_ids=["iliad", "odyssey"])
    doc = json.loads(result["path"].read_text(encoding="utf-8"))
    book9 = {e["lemma"]: e for e in doc["books"]["9"]}
    assert "mh=lon1" in book9
    assert book9["mh=lon1"]["gloss"] == "sheep or goat"
    assert book9["mh=lon1"]["count"] >= 15
    # The Cyclops himself is a proper name and must be excluded, not just
    # absent by chance.
    assert "*ku/klwy" not in book9
    # HOMOGRAPH FIX: the ship-genitives νηός/νηῶν in Od. 9 must NOT surface as
    # ναός "temple" -- they fold into ναῦς "ship" (stoplisted, so excluded).
    assert "nao/s" not in book9


@pytest.mark.skipif(
    not (REAL_DIST_DIR / "iliad").is_dir(),
    reason="requires a local build/dist/iliad (homer_pipeline stage7, then vocab)",
)
def test_real_iliad_book1_hals_reads_as_sea_not_salt():
    # GLOSS FIX: ἅλς is a top-frequency noun in Il. 1 (the seashore where
    # Chryses prays, Achilles sits weeping). Morpheus's first gloss is the rare
    # masc "salt"; the curated override makes it read as the dominant fem sea
    # sense. Pinned against the live corpus.
    result = v.run(Manifest.for_work("Iliad"), work_ids=["iliad", "odyssey"])
    doc = json.loads(result["path"].read_text(encoding="utf-8"))
    book1 = {e["lemma"]: e for e in doc["books"]["1"]}
    assert "a(/ls" in book1
    assert book1["a(/ls"]["gloss"] == "sea, brine"


@pytest.mark.skipif(
    not (REAL_DIST_DIR / "iliad").is_dir() or not (REAL_DIST_DIR / "odyssey").is_dir(),
    reason="requires a local build/dist for both works (stage7, then vocab)",
)
def test_real_full_gloss_coverage_both_works():
    # After the curated override table, every emitted vocab entry carries a
    # gloss (the 35-entry empty tail is closed). Guards against a future lemma
    # climbing into a list ungloussed.
    for work_id in ("Iliad", "Odyssey"):
        result = v.run(Manifest.for_work(work_id), work_ids=["iliad", "odyssey"])
        doc = json.loads(result["path"].read_text(encoding="utf-8"))
        missing = [
            (bk, e["lemma"])
            for bk, ents in doc["books"].items()
            for e in ents
            if "gloss" not in e
        ]
        assert missing == [], f"{work_id}: ungloussed entries {missing}"
