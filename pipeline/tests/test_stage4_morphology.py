import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

from homer_pipeline import stage4_morphology as s4


def test_parse_analysis_line_cleans_inline_markup_from_stored_gloss():
    value = (
        '{123 9 qwrh/ssw,qwrh/ssw\tarm with a '
        '<foreign lang="greek">θώραξ</foreign> &amp; shield\tpres inf act}'
    )

    [analysis] = s4.parse_analysis_line(value)

    assert analysis["gloss"] == "arm with a θώραξ & shield"
    assert "<" not in analysis["gloss"] and ">" not in analysis["gloss"]


# ── resolve_key: capitalized-source-token lemma resolution ─────────────────
#
# Bug (found by the epithets-stage lane, worked around in apparatus_epithets
# via its own capitalized-only re-resolution): stage4's key resolution tried
# the plain-lowercase Beta Code variant FIRST regardless of whether the
# source token was actually capitalized, so a proper name sharing a Beta Code
# key with a common word (e.g. Τηλέμαχος 'Telemachus' / τηλέμαχος 'fighting
# from afar', both key "thle/maxos") silently mis-lemmatized to the common
# word corpus-wide, even where the source text plainly capitalizes the name.


def test_capitalized_token_prefers_proper_name_analysis_when_both_exist():
    # Diogenes' analyses data has both a plain-lowercase common-word reading
    # and a capitalized ('*'-prefixed) proper-name reading for this key --
    # exactly the Τηλέμαχος/τηλέμαχος homonym pair from the corpus.
    found = {
        "thle/maxos": [
            {
                "lemma_id": 1,
                "form": "thle/maxos",
                "lemma": "thle/maxos",
                "gloss": "fighting from afar",
                "parse": "masc/fem nom sg",
            }
        ],
        "*thle/maxos": [
            {
                "lemma_id": 2,
                "form": "*thle/maxos",
                "lemma": "*thle/maxos",
                "gloss": "",
                "parse": "masc nom sg",
            }
        ],
    }
    # A capitalized source token (the name) must resolve to the proper-name
    # analysis, not the common-word one.
    assert s4.resolve_key("thle/maxos", True, found) == "*thle/maxos"


def test_lowercase_token_still_prefers_lowercase_analysis():
    found = {
        "thle/maxos": [{"lemma_id": 1, "form": "thle/maxos", "lemma": "thle/maxos",
                         "gloss": "fighting from afar", "parse": "masc/fem nom sg"}],
        "*thle/maxos": [{"lemma_id": 2, "form": "*thle/maxos", "lemma": "*thle/maxos",
                          "gloss": "", "parse": "masc nom sg"}],
    }
    # An occurrence never seen capitalized in the source must keep resolving
    # to the common-word reading (current, correct behavior; must not regress).
    assert s4.resolve_key("thle/maxos", False, found) == "thle/maxos"


def test_capitalized_token_falls_back_to_lowercase_when_no_capitalized_analysis():
    # Sentence-initial capitalization is extremely common in verse (every
    # line may start capitalized) and proves nothing about properness on its
    # own -- e.g. a line starting Αὐτὰρ. Diogenes has no '*'-prefixed entry
    # for such ordinary words, so the capitalized token must still fall back
    # to the only analysis that exists.
    found = {
        "au)ta/r": [{"lemma_id": 3, "form": "au)ta/r", "lemma": "au)ta/r",
                     "gloss": "but, however", "parse": "conj"}],
    }
    assert s4.resolve_key("au)ta/r", True, found) == "au)ta/r"


def test_capitalized_token_with_no_analysis_at_all_returns_none():
    assert s4.resolve_key("qzqzqz", True, {}) is None


# ── a second Greek edition must not change the main text's analyses ────────
#
# Bug (found by the edition-search lane, 2026-12-07): stage 4 pooled von der
# Mühll's tokens with Murray's before resolving keys, so a form that Murray
# prints lowercase and von der Mühll capitalises (ἅρπυιαι / Ἅρπυιαι) took the
# proper-name reading in Murray's own text too, and Murray's lemma index
# changed. An edition may add analyses only for forms the main text lacks.

def _doc(*tokens):
    return {"segments": [{"id": "s1", "column": "1.", "lines": [
        {"n": i + 1, "tokens": [{"t": t, "k": k}]} for i, (t, k) in enumerate(tokens)
    ]}]}


def _a(lemma):
    return [{"lemma_id": 1, "form": lemma, "lemma": lemma, "gloss": "", "parse": ""}]


_FOUND = {
    "a(/rpuiai": _a("a(/rpuia"),
    "*(/arpuiai": _a("*a(/rpuia"),
    "nu/mfhs": _a("nu/mfh"),
    "*nu/mfhs": _a("*nu/mfhs"),
    "*)/artemis": _a("*)/artemis"),
}


def test_an_edition_does_not_change_how_the_main_text_resolves():
    main = _doc(("ἅρπυιαι", "a(/rpuiai"), ("νύμφης", "nu/mfhs"))
    edition = _doc(("Ἅρπυιαι", "a(/rpuiai"), ("Νύμφης", "nu/mfhs"))["segments"]
    alone, _ = s4.resolve_texts(main, [], _FOUND, {})
    beside, _ = s4.resolve_texts(main, edition, _FOUND, {})
    assert alone == {"a(/rpuiai": "a(/rpuiai", "nu/mfhs": "nu/mfhs"}
    assert beside == alone


def test_an_edition_still_resolves_the_forms_the_main_text_lacks():
    main = _doc(("ἅρπυιαι", "a(/rpuiai"))
    edition = _doc(("Ἄρτεμις", "a)/rtemis"), ("ζζζ", "zzz"))["segments"]
    resolved, unmatched = s4.resolve_texts(main, edition, _FOUND, {})
    assert resolved == {"a(/rpuiai": "a(/rpuiai", "a)/rtemis": "*)/artemis"}
    assert [u["key"] for u in unmatched] == ["zzz"]


def test_the_edition_s_capitalised_scan_does_not_reach_the_main_text():
    # The edition's capitalised form puts "*(/arpuiai" in the scan. Murray's
    # lowercase form tries only its own variants (resolve_key), so it stays
    # unmatched, as with no edition.
    main = _doc(("ἅρπυιαι", "a(/rpuiai"))
    found = {"*(/arpuiai": _a("*a(/rpuia")}
    alone, un_alone = s4.resolve_texts(main, [], found, {})
    beside, un_beside = s4.resolve_texts(main, _doc(("Ἅρπυιαι", "a(/rpuiai"))["segments"], found, {})
    assert alone == beside == {}
    assert [u["key"] for u in un_beside] == [u["key"] for u in un_alone] == ["a(/rpuiai"]


def test_an_unmatched_key_counts_its_tokens_in_both_texts():
    # Sol, 2026-12-07: a form neither text could resolve was counted only in
    # the main text, so the stage-4 summary undercounted unmatched tokens.
    main = _doc(("ζζζ", "zzz"))
    edition = _doc(("ζζζ", "zzz"), ("ξξξ", "xxx"))["segments"]
    _, unmatched = s4.resolve_texts(main, edition, {}, {})
    assert [(u["key"], u["count"]) for u in unmatched] == [("zzz", 2), ("xxx", 1)]
