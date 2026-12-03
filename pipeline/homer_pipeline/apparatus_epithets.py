"""Computed apparatus stage (Phase 4d, docs/APPARATUS-SCHEMAS.md): per-work
noun-epithet formula detection.

Emits build/dist/<work>/epithets.json: a JSON array of
`{entity, formulas: [{text, lemmaKeys, count, refs: [{book, line}]}]}`, one
entry per apparatus/characters.json entity that has at least one qualifying
formula. Fully mechanical n-gram counting over lemma sequences -- no
authored/hand-curated content, no philological judgment beyond the
deterministic algorithm below.

Algorithm
---------
1. For each line of the work, resolve every token's lemma. Ordinary
   (lowercase-surface) tokens use the work's own build/dist/<work>/
   analyses.json (already emitted by stage4/stage7). CAPITALIZED tokens are
   re-resolved via `_capitalized_lemma_overrides` instead -- see that
   function's docstring for why: stage4's own resolution silently prefers a
   homonymous common-word reading over a proper name for some tokens
   (Τηλέμαχος/τηλέμαχος is a real example in this corpus), which would make
   this stage miss real characters. That override is local to this stage and
   does not touch stage4/analyses.json.
2. Each apparatus/characters.json entity's headword (`greek`, nominative) is
   resolved to a Diogenes lemma the same way, so entity and token lemmas are
   directly comparable regardless of dialect-spelling normalization (e.g.
   Ἥρη -> Diogenes' Attic-normalized lemma, not a literal re-encoding of the
   Ionic spelling).
3. For every line containing an occurrence of an entity's lemma, every
   contiguous window of MIN_FORMULA_LEN..MAX_FORMULA_LEN tokens that covers
   that occurrence is a formula candidate (windows never cross line
   boundaries). Candidates are grouped by their LEMMA sequence (inflection-
   insensitive matching, per the phase brief) and kept when they recur
   MIN_FORMULA_COUNT+ times within the work -- but only windows that pass
   the noun-epithet filter (`window_is_epithet`, step 3a) are counted. `text` is the most frequent
   concrete surface rendering among that lemma-sequence's occurrences (ties
   broken by first occurrence in corpus reading order, which is
   deterministic).
3a. Noun-epithet filter (John's ruling, 2026-12-03: the formulas page
   lists noun-epithet formulas only, never speech introductions or other
   collocations). A window is kept only if every token is (1) the name; (2)
   a declinable nominal or participle -- not an article or pronoun
   (PRONOUN_LEMMAS) -- with at least one analysis whose case (and number
   and gender, where the parse gives them) agrees with an analysis of the
   name token in one shared case (only perfect participles count; a noun in
   apposition need not match in gender); or (3) in a run of oblique words
   standing next to such a word, which governs them (πόδας beside ὠκύς,
   λαῶν beside ποιμένα); or (4) a person's name in the genitive beside the
   name (see `_window_fits` for the full list). Any verb,
   particle, conjunction, adverb, article, pronoun, unanalysed token, or
   non-agreeing noun drops the window. Applied before pruning, so a
   sub-window pruned for sharing its refs with a rejected super-window is
   still reported.
4. Maximal-formula pruning (explosion control): a shorter candidate is
   dropped when a strictly longer *accepted* candidate contains it as a
   contiguous sub-sequence AND has the IDENTICAL set of (book, line) refs --
   i.e. it adds no information beyond the longer entry. A shorter candidate
   whose ref set differs (even partially) from any longer super-sequence is
   kept, since it represents a genuinely broader recurring collocation.
   MAX_FORMULA_LEN caps window growth; no Homeric noun-epithet formula in
   this corpus needs more than a handful of words to see the effect, and the
   cap keeps the per-entity scan bounded.

Determinism: the only per-run-varying Python feature this module touches is
`set` object identity/iteration (hash-seed-dependent in CPython); every set
built here is used solely for O(1) membership tests, never iterated to
produce output order, so results are byte-identical across runs (see the
stage's determinism test).
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from .beta import lookup_variants, to_beta_key
from .config import BUILD_DIR, REPO_ROOT, Manifest
from .stage4_morphology import scan_analyses

APPARATUS_DIR = REPO_ROOT / "apparatus"
CHARACTERS_PATH = APPARATUS_DIR / "characters.json"

MIN_FORMULA_LEN = 2
MAX_FORMULA_LEN = 6
MIN_FORMULA_COUNT = 3

# Articles and pronouns (Diogenes lemmas). They decline and so can agree in
# case with a name ("ὁ Ἀχιλλεύς", "Ἀχιλλεὺς αὐτός"), but never form part of
# a noun-epithet formula.
PRONOUN_LEMMAS = frozenset({
    "o(", "o(/s", "o(/de", "ou(=tos", "e)kei=nos", "kei=nos", "au)to/s",
    "e)gw/", "su/", "e(/", "sfei=s", "min", "tis", "ti/s", "o(/stis",
    "a)llh/lwn", "e)mo/s", "so/s", "e(o/s", "sfo/s", "h(me/teros",
    "u(me/teros", "sfe/teros", "a)/llos", "e(/teros", "o(/sos", "toi=os",
    "to/sos", "tosou=tos", "toiou=tos", "ou)dei/s", "mhdei/s", "ou)/tis",
    "e(/kastos", "a)mfo/teros", "oi(=os",
})

# Forms Morpheus parses wrongly, with the reading that replaces its own.
# Each entry needs a reason.
MORPHEUS_FIXES = {
    # Πατρόκλεες: vocative singular of the by-form Πατροκλέης (Il. 1.337,
    # 16.20); Morpheus reads it as a nominative plural of Πάτροκλος.
    "patro/klees": [{"lemma": "*pa/troklos", "parse": "masc voc sg"}],
}

# Dependent words inside an epithet phrase that do not agree with the name:
# (lemma, case) -> lemmas of the epithet word that governs it. The governor
# must stand next to it, or next to another word it governs (Διὶ μῆτιν
# ἀτάλαντον). Adjectives agreeing with a governed word may follow it
# (Ἐνυαλίῳ ἀνδρειφόντῃ). A general rule ("any oblique word beside an
# epithet") was tried in the fourth pass and let in speech formulas
# (Τηλέμαχος πεπνυμένος ἀντίον), so the list stays.
GOVERNED_WORDS = {
    ("pou/s", "acc"): frozenset({"w)ku/s", "taxu/s"}),   # πόδας ὠκύς / ταχύς
    ("qeo/s", "dat"): frozenset({"e)piei/kelos"}),       # θεοῖς ἐπιείκελος
    ("boh/", "acc"): frozenset({"a)gaqo/s"}),            # βοὴν ἀγαθός
    ("qea/", "gen"): frozenset({"di=os"}),               # δῖα θεάων
    ("pa=s", "gen"): frozenset({"a)ridei/ketos"}),       # πάντων ἀριδείκετε λαῶν
    ("lao/s", "gen"): frozenset({"a)ridei/ketos"}),
    ("eu)ru/s", "acc"): frozenset({"krei/wn"}),          # εὐρὺ κρείων
    ("*)enua/lios", "dat"): frozenset({"a)ta/lantos"}),  # ἀτάλαντος Ἐνυαλίῳ
    ("*zeu/s", "dat"): frozenset({"a)ta/lantos"}),       # Διὶ μῆτιν ἀτάλαντον
    ("mh=tis", "acc"): frozenset({"a)ta/lantos"}),
    ("po/lemos", "gen"): frozenset({"a)/atos"}),         # ἆτος πολέμοιο
    ("me/nos", "acc"): frozenset({"a)/sxetos"}),         # μένος ἄσχετε
    ("*zeu/s", "gen"): frozenset({"e)kgi/gnomai"}),      # Διὸς ἐκγεγαυῖα
}

# Nouns of kinship or role that stand in apposition to a name and take a
# genitive: Διὸς θυγάτηρ Ἀφροδίτη, κούρη Ἰκαρίοιο, ἄναξ ἀνδρῶν, ποιμένα
# λαῶν, Τρώων βουληφόρε, κοίρανε λαῶν, κῦδος Ἀχαιῶν. The genitive stands
# next to the noun, or past an adjective agreeing with the name (θεράπων
# ἐῢς Ἰδομενῆος); adjectives agreeing with the genitive may stand on
# either side of the noun (Ἑλένης πόσις ἠϋκόμοιο). κῦδος and τέκος are
# neuter: as appositions they need case and number, not gender, but only
# when their genitive is in the window ("Ζεὺς κῦδος", where κῦδος is an
# object, stays out).
GENITIVE_GOVERNORS = frozenset({
    "ui(o/s", "quga/thr", "ko/rh", "te/kos", "pai=s", "po/sis1", "a)/loxos",
    "qera/pwn", "a)go/s", "o)/rxamos", "ai)po/los", "poimh/n", "a)/nac",
    "koi/ranos", "boulhfo/ros", "h(gh/twr", "ku=dos",
})

# Nouns that, with a name in the genitive, stand for the hero himself:
# ἱερὸν μένος Ἀλκινόοιο, ἱερὴ ἲς Τηλεμάχοιο, βίη Ἡρακλῆος.
PERIPHRASIS_NOUNS = frozenset({"me/nos", "i)/s", "bi/a"})

_CASES = ("nom", "gen", "dat", "acc", "voc")
_GENDERS = ("masc", "fem", "neut")
_NUMBERS = ("sg", "pl", "dual")
_FINITE = ("ind", "subj", "opt", "imperat", "inf", "1st", "2nd", "3rd")


def load_characters() -> list[dict]:
    return json.loads(CHARACTERS_PATH.read_text(encoding="utf-8"))["characters"]


def entity_head_word(greek: str) -> str:
    """The name itself, for entities whose `greek` field disambiguates a
    homonym with a trailing epithet/patronymic (e.g. 'Αἴας Τελαμώνιος' /
    'Αἴας Ὀϊλῆος' -- the two Ajaxes). Known, reported (not hacked around)
    limitation: such entries share their head lemma, so this stage cannot
    mechanically tell their formulas apart by name alone."""
    return greek.split()[0]


def _load_book_lines(dist_dir: Path) -> list[tuple[int, int, list[dict]]]:
    """[(book, line_n, tokens)] for every line in the work, in the corpus's
    own emitted order (book-NN.json filename order, then line order --
    already ascending)."""
    out = []
    for path in sorted(dist_dir.glob("book-*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        book_n = doc["book"]
        for seg in doc["segments"]:
            for line in seg["greek"]:
                out.append((book_n, line["n"], line["tokens"]))
    return out


def _capitalized_variants(key: str) -> list[str]:
    """Capitalized ('*'-prefixed) Beta Code lookup variants for a key,
    dropping any plain-lowercase alternatives lookup_variants would also try
    -- see capitalized_lemma_overrides' docstring for why the plain variant
    must never be consulted here."""
    return [v for v in lookup_variants(key, capitalized=True) if v.startswith("*")]


def token_capitalized_variant_map(
    lines: list[tuple[int, int, list[dict]]],
) -> dict[str, list[str]]:
    """Token Beta Code key -> ranked capitalized lookup variants, for every
    token whose surface text is capitalized in the source."""
    cap_keys = {
        tok["k"] for _, _, tokens in lines for tok in tokens if tok["t"][:1].isupper()
    }
    return {k: _capitalized_variants(k) for k in cap_keys}


def token_lowercase_variant_map(
    lines: list[tuple[int, int, list[dict]]],
) -> dict[str, list[str]]:
    """Token Beta Code key -> lowercase lookup variants, for every token
    whose surface text is lowercase in the source."""
    lower_keys = {
        tok["k"] for _, _, tokens in lines for tok in tokens if not tok["t"][:1].isupper()
    }
    return {k: lookup_variants(k) for k in lower_keys}


def entity_capitalized_variant_map(characters: list[dict]) -> dict[str, list[str]]:
    """Entity id -> ranked capitalized lookup variants for its nominative
    headword (entity_head_word)."""
    return {
        char["id"]: _capitalized_variants(to_beta_key(entity_head_word(char["greek"])))
        for char in characters
    }


def resolve_lemma_map(
    variant_map: dict[str, list[str]], found: dict[str, list[dict]]
) -> dict[str, str]:
    """id/key -> lemma, taking the first variant (in each entry's own ranked
    order) present in `found`. Pure and testable without touching Diogenes:
    `found` is whatever scan_capitalized_variants (or a fixture) returned."""
    resolved: dict[str, str] = {}
    for key, variants in variant_map.items():
        hit = next((v for v in variants if v in found), None)
        if hit is not None:
            resolved[key] = found[hit][0]["lemma"]
    return resolved


def scan_capitalized_variants(manifest: Manifest, needed: set[str]) -> dict[str, list[dict]]:
    """One targeted pass over Diogenes' greek-analyses.txt for every needed
    capitalized Beta Code key -- shared by token-key and entity-headword
    resolution so a work needs exactly one scan of the (120MB) source file,
    not one per entity.

    Why the override exists at all: build/dist/<work>/analyses.json
    (stage4/stage7) tries the plain lowercase variant of a token's key FIRST
    regardless of whether the token was actually capitalized in the source
    text (see beta.lookup_variants / stage4_morphology.run's "first variant
    wins" resolution). So a proper name that happens to share a Beta Code
    key with an ordinary word loses to the common-word reading corpus-wide
    -- e.g. Τηλέμαχος ('Telemachus') and τηλέμαχος ('fighting from afar')
    share the key 'thle/maxos', and every occurrence resolves to the
    adjective in analyses.json even where the source text plainly
    capitalizes the name. That is stage4's correct, general-purpose,
    corpus-wide behavior and out of this stage's blast radius to change;
    this function instead does its own narrower, capitalized-only
    resolution against the same Diogenes source (reusing
    stage4_morphology.scan_analyses), used only by this stage.

    Keys not found in Diogenes at all are simply absent from the result;
    callers fall back to the work's regular analyses.json lemma for token
    keys (ordinary capitalized common words, sentence-initial happenstance,
    etc.), or report the entity as unresolved (run()'s report), never
    patched over with a hand-curated override."""
    analyses_path = manifest.diogenes_data() / "greek-analyses.txt"
    return scan_analyses(analyses_path, needed)


def _line_lemmas(
    tokens: list[dict], analyses: dict[str, list[dict]], cap_overrides: dict[str, str],
    lower_overrides: dict[str, str],
) -> tuple[list[str], list[str], list[str | None]]:
    """Per-token (lemma, surface) sequences for one line. Capitalized tokens
    prefer cap_overrides (proper-noun-first resolution); lowercase tokens
    prefer their own lowercase Diogenes analysis. A token with no resolvable
    analysis anywhere falls back to its own raw Beta Code key so it still
    occupies a slot in the sequence -- harmless, since an unresolved key is
    effectively unique and cannot spuriously match a real lemma."""
    lemmas: list[str] = []
    surfaces: list[str] = []
    known_lemmas: list[str | None] = []
    for tok in tokens:
        k = tok["k"]
        surfaces.append(tok["t"])
        lemma = tok.get("lemma")
        if lemma is None and tok["t"][:1].isupper() and k in cap_overrides:
            lemma = cap_overrides[k]
        elif lemma is None and k in lower_overrides:
            lemma = lower_overrides[k]
        elif lemma is None:
            entries = analyses.get(k)
            lemma = entries[0]["lemma"] if entries else None
        known_lemmas.append(lemma)
        lemmas.append(lemma if lemma is not None else k)
    return lemmas, surfaces, known_lemmas


def entity_occurrence_indices(
    tokens: list[dict], name_lemmas: set[str], name_forms: set[str]
) -> list[int]:
    """Indexes of an entity's name tokens. Known token morphology takes
    precedence over the surface-form fallback, so a homonymous surface cannot
    become a name merely because it shares a prefix with one."""
    return [
        i for i, tok in enumerate(tokens)
        if (tok.get("lemma") in name_lemmas if tok.get("lemma") is not None
            else tok["k"] in name_forms)
    ]


def _plain(text: str) -> str:
    """Lowercase Greek letters only, accents and breathings stripped."""
    out = "".join(
        c for c in unicodedata.normalize("NFD", text.lower())
        if not unicodedata.combining(c) and c.isalpha()
    )
    return out.replace("ς", "σ")


_DERIVED_ENDING = re.compile(
    r"η?ι(οσ|ον|ε|οι|ου|οιο|ω|η|ησ|ην|α|αι|ασ|οισι|οισιν|οισ|ων)$"
)


def can_be_singular(analyses: list[dict]) -> bool:
    """A personal name is singular. A token whose every reading is plural or
    dual is a people or a pair, not the figure: Τρῶες is the Trojans, not
    Tros; Δάρδανοι the Dardanians, not Dardanus; Αἴαντε the two Ajaxes. A
    token with no number information passes."""
    numbers = [f[2] for a in analyses if (f := parse_features(a["parse"])) is not None]
    return not numbers or any(not n or "sg" in n for n in numbers)


def is_derived_name_form(surface: str, headword: str) -> bool:
    """True when a token is an adjective or patronymic built on the name
    rather than the name itself. Morpheus files these under the name's own
    lemma (ἀρήϊος -> *)/arhs; Τελαμώνιος -> *telamw/n; Πηλεΐδης -> *phleu/s),
    so lemma equality cannot tell them apart; the surface can. After the
    stem the token shares with the headword, a derived form carries a
    patronymic -ιδ-/-ιαδ- or, straight after the shared stem, an adjectival
    -(η)ι- + ending (-ιος, -ιε, -ήϊος, ...). Inflected forms of the name do
    not (Ἄρηϊ, Τελαμῶνος, Θέτιδος, Ἑρμείας). Under a
    three-letter shared stem the test does not apply (Ζεύς / Διός)."""
    tok, head = _plain(surface), _plain(headword)
    p = 0
    while p < min(len(tok), len(head)) and tok[p] == head[p]:
        p += 1
    if p < 3:
        return False
    tail = tok[p:]
    return "ιδ" in tail or "ιαδ" in tail or bool(_DERIVED_ENDING.match(tail))


def _formula_windows(
    lemmas: list[str], surfaces: list[str], book_n: int, line_n: int, target_lemma: str,
    keep=None, indexes=None,
) -> list[tuple[tuple[str, ...], tuple[str, ...], int, int]]:
    """Every (lemma_tuple, surface_tuple, book, line) window of
    MIN_FORMULA_LEN..MAX_FORMULA_LEN tokens, within this one line, that
    covers an occurrence of target_lemma. `keep(name_idx, start, end)`, when
    given, must also accept the window. `indexes`, when given, limits the
    windows to those name positions."""
    length = len(lemmas)
    out = []
    for i, lemma in enumerate(lemmas):
        if lemma != target_lemma or (indexes is not None and i not in indexes):
            continue
        max_n = min(MAX_FORMULA_LEN, length)
        for n in range(MIN_FORMULA_LEN, max_n + 1):
            start_lo = max(0, i - n + 1)
            start_hi = min(i, length - n)
            for start in range(start_lo, start_hi + 1):
                if keep is not None and not keep(i, start, start + n):
                    continue
                out.append(
                    (
                        tuple(lemmas[start:start + n]),
                        tuple(surfaces[start:start + n]),
                        book_n,
                        line_n,
                    )
                )
    return out


def parse_features(parse: str) -> tuple[frozenset, frozenset, frozenset] | None:
    """(cases, genders, numbers) for a declinable nominal or participle
    analysis, else None (finite verb, infinitive, indeclinable, personal
    pronoun with a person). Dialect notes in parentheses are ignored; empty
    gender/number sets mean the parse does not say."""
    words: list[str] = []
    depth = 0
    for ch_word in parse.replace("(", " ( ").replace(")", " ) ").split():
        if ch_word == "(":
            depth += 1
        elif ch_word == ")":
            depth -= 1
        elif depth == 0:
            words.extend(ch_word.split("/"))
    if "indeclform" in words or "adverbial" in words:
        return None
    if "part" in words and "perf" not in words:
        return None  # only perfect participles (πεπνυμένος) serve as epithets
    if "part" not in words and any(w in _FINITE for w in words):
        return None
    cases = frozenset(w for w in words if w in _CASES)
    if not cases:
        return None
    return (
        cases,
        frozenset(w for w in words if w in _GENDERS),
        frozenset(w for w in words if w in _NUMBERS),
    )


def noun_lemmas(analysis_lists) -> set[str]:
    """Lemmas seen in a single gender only: nouns (κῦδος, θεράπων, Ὤψ).
    Adjectives show more than one gender across a corpus (μέγας, μέγα).
    Proper names count as nouns too."""
    genders: dict[str, set[str]] = defaultdict(set)
    for analyses in analysis_lists:
        for a in analyses:
            f = parse_features(a["parse"])
            if f is not None:
                genders[a["lemma"]] |= f[1] or {"?"}
    return {lemma for lemma, g in genders.items() if len(g) == 1 and "?" not in g}


def _agree(a, b, noun: bool = False) -> bool:
    """Case and number must match where the parses say. Gender must match
    too, except for a noun in apposition (κῦδος beside Νέστορ, Ὦπος beside
    Πεισηνορίδαο), which keeps its own gender."""
    pairs = ((a[2], b[2]),) if noun else ((a[1], b[1]), (a[2], b[2]))
    return bool(a[0] & b[0]) and all(not x or not y or bool(x & y) for x, y in pairs)


def _feats(analyses: list[dict]) -> list[tuple[str, tuple, bool]]:
    """(lemma, features, is_noun) for every declinable, non-pronoun analysis."""
    return [
        (a["lemma"], f, bool(a.get("noun")))
        for a in analyses
        if a["lemma"] not in PRONOUN_LEMMAS and (f := parse_features(a["parse"])) is not None
    ]


def _heads(feats):
    """One-case readings of a head word: the whole window must agree with a
    single case, so 'πόρε' (voc) and 'Φοῖβος' (nom) cannot both pass beside
    a nom/voc 'Ἀπόλλων'."""
    for _, (cases, genders, numbers), _ in feats:
        for case in sorted(cases):
            yield (frozenset({case}), genders, numbers)


def _window_fits(feats, head_idx, head, exempt, start, end) -> bool:
    """Every token of the window must be one of: the head (the name) or
    exempt; in agreement with the head; a word in GOVERNED_WORDS (or an
    adjective agreeing with it) beside its governor; a genitive run beside a
    GENITIVE_GOVERNORS noun; a father's name (masculine genitive singular
    proper name) beside an agreeing epithet (Ὀϊλῆος ταχὺς Αἴας, Ἰκαρίοιο περίφρων
    Πηνελόπεια). Obliques beside the name alone stay out (Ἀχιλεὺς Τρώεσσι,
    χερσὶν Ἀχιλλῆος, Ἀχιλῆα πόδας)."""
    def agrees(j, noun_ok=False):
        return any(_agree(f, head, noun and noun_ok) for _, f, noun in feats[j])

    def in_window(j):
        return start <= j < end and j != head_idx and j not in exempt

    covered = set(exempt) | {head_idx}
    agreeing = {j for j in range(start, end) if in_window(j) and agrees(j)}
    covered |= agreeing

    # GOVERNED_WORDS: walk outward from each governor over words it governs
    # and adjectives agreeing with them.
    for g in sorted(agreeing):
        governor_lemmas = {lemma for lemma, _, _ in feats[g]}
        for step in (-1, 1):
            j, governed = g + step, []
            while in_window(j):
                if any(
                    GOVERNED_WORDS.get((lemma, case), frozenset()) & governor_lemmas
                    for lemma, f, _ in feats[j] for case in f[0]
                ):
                    governed.append(j)
                elif governed and any(
                    _agree(f, gf) for _, f, _ in feats[j]
                    for _, gf, _ in feats[governed[-1]]
                ):
                    pass
                else:
                    break
                covered.add(j)
                j += step

    # GENITIVE_GOVERNORS: the noun agrees with the name (a neuter noun in
    # case and number only); its genitive run may sit past agreeing words.
    for g in range(start, end):
        if not in_window(g) or not any(lemma in GENITIVE_GOVERNORS for lemma, _, _ in feats[g]):
            continue
        if not agrees(g, noun_ok=True):
            continue
        runs = []
        for step in (-1, 1):
            run, j = [], g + step
            while in_window(j) and (j in agreeing and not run):
                j += step  # skip agreeing adjectives before the genitive
            while in_window(j) and any("gen" in f[0] for _, f, _ in feats[j]):
                run.append(j)
                j += step
            runs.append(run)
        for members in (runs[0] + runs[1], runs[0], runs[1]):
            if not members:
                continue
            gen_feats = [
                (frozenset({"gen"}), f[1], f[2])
                for m in members for _, f, _ in feats[m] if "gen" in f[0]
            ]
            if any(all(any(_agree(f, gf, noun) for _, f, noun in feats[m]) for m in members)
                   for gf in gen_feats):
                covered.update(members)
                covered.add(g)
                # adjectives agreeing with the noun itself (μέγα κῦδος)
                g_feats = [f for _, f, _ in feats[g]]
                for step in (-1, 1):
                    j = g + step
                    while in_window(j) and any(
                        _agree(f, gf) for _, f, _ in feats[j] for gf in g_feats
                    ):
                        covered.add(j)
                        j += step
                break

    # A father's name, in the masculine genitive singular, beside an agreeing
    # epithet. Masculine only: Ἴδηθεν, which Morpheus also reads as a
    # feminine genitive of Ἴδη, must not enter "Ζεῦ πάτερ Ἴδηθεν".
    head_lemmas = {lemma for lemma, _, _ in feats[head_idx]}
    for g in agreeing:
        for j in (g - 1, g + 1):
            if in_window(j) and any(
                lemma.startswith("*") and lemma not in head_lemmas
                and "gen" in f[0] and (not f[2] or "sg" in f[2])
                and (not f[1] or "masc" in f[1])
                for lemma, f, _ in feats[j]
            ):
                covered.add(j)

    return all(j in covered for j in range(start, end))


def window_is_epithet(
    token_analyses: list[list[dict]], name_idx: int, start: int, end: int,
) -> bool:
    """Noun-epithet filter for window token_analyses[start:end] around the
    name at name_idx (module docstring step 3a). token_analyses holds each
    token's Diogenes analyses ({lemma, parse}). A second occurrence of the
    name in the window must agree like any other word ("Πρίαμος Πριάμοιό
    τε παῖδες" is no formula)."""
    feats = [_feats(a) for a in token_analyses]
    # Only the name's singular readings head the window: Αἴαντ' can be a
    # dual, but a dual is a pair, not the figure.
    singular = [x for x in feats[name_idx] if not x[1][2] or "sg" in x[1][2]]
    if any(
        _window_fits(feats, name_idx, head, (), start, end) for head in _heads(singular)
    ):
        return True
    # Periphrasis: the name in the genitive beside μένος / ἴς / βίη, which
    # then heads the window in its place.
    if not any("gen" in x[1][0] for x in feats[name_idx]):
        return False
    if end - start < 3:
        return False  # the noun needs its adjective: ἱερὸν μένος Ἀλκινόοιο
    for p in (name_idx - 1, name_idx + 1):
        if start <= p < end and any(x[0] in PERIPHRASIS_NOUNS for x in feats[p]):
            p_feats = [x for x in feats[p] if x[0] in PERIPHRASIS_NOUNS]
            if any(_window_fits(feats, p, head, (name_idx,), start, end)
                   for head in _heads(p_feats)):
                return True
    return False


def _is_contiguous_subsequence(short: tuple, long: tuple) -> bool:
    ls, ll = len(short), len(long)
    if ls >= ll:
        return short == long and ls == ll
    return any(long[i:i + ls] == short for i in range(ll - ls + 1))


def formulas_from_occurrences(
    occurrences: list[tuple[tuple[str, ...], tuple[str, ...], int, int]],
) -> list[dict]:
    """Group formula-window occurrences by lemma sequence, keep those
    recurring MIN_FORMULA_COUNT+ times, apply maximal-formula pruning (see
    module docstring), and shape the result per docs/APPARATUS-SCHEMAS.md."""
    by_lemma: dict[tuple[str, ...], list[tuple[tuple[str, ...], int, int]]] = defaultdict(list)
    for lemma_tuple, surface_tuple, book_n, line_n in occurrences:
        by_lemma[lemma_tuple].append((surface_tuple, book_n, line_n))

    candidates = {lt: occ for lt, occ in by_lemma.items() if len(occ) >= MIN_FORMULA_COUNT}

    def ref_set(occ) -> frozenset[tuple[int, int]]:
        return frozenset((b, l) for _, b, l in occ)

    # Domination only ever fires between candidates sharing the IDENTICAL
    # ref set (see module docstring), so bucketing already-accepted lemma
    # sequences by their ref set turns the pruning pass from
    # O(candidates^2) into O(one small-bucket scan per candidate) -- the
    # same result, without re-checking every unrelated accepted formula.
    accepted: list[tuple[tuple[str, ...], list]] = []
    accepted_by_refset: dict[frozenset, list[tuple[str, ...]]] = defaultdict(list)
    for lemma_tuple in sorted(candidates, key=lambda t: (-len(t), t)):
        occ = candidates[lemma_tuple]
        rs = ref_set(occ)
        dominated = any(
            _is_contiguous_subsequence(lemma_tuple, acc_lt)
            for acc_lt in accepted_by_refset.get(rs, ())
        )
        if not dominated:
            accepted.append((lemma_tuple, occ))
            accepted_by_refset[rs].append(lemma_tuple)

    formulas = []
    for lemma_tuple, occ in accepted:
        surface_counts = Counter(" ".join(surface_tuple) for surface_tuple, _, _ in occ)
        text = surface_counts.most_common(1)[0][0]
        formulas.append(
            {
                "text": text,
                "lemmaKeys": list(lemma_tuple),
                "count": len(occ),
                "refs": [{"book": b, "line": l} for _, b, l in occ],
            }
        )
    formulas.sort(key=lambda f: (-f["count"], f["text"]))
    return formulas


def run(manifest: Manifest) -> dict:
    work_id = manifest.work_id
    dist_dir = BUILD_DIR / "dist" / work_id
    analyses_out_path = dist_dir / "analyses.json"

    lines_raw = _load_book_lines(dist_dir)
    analyses = json.loads(analyses_out_path.read_text(encoding="utf-8"))
    characters = load_characters()

    # One combined Diogenes scan for every token variant and every entity
    # headword variant this work could need -- see
    # scan_capitalized_variants' docstring. Scanning per-entity here would
    # mean re-reading the 120MB source file up to 101 times.
    token_variants = token_capitalized_variant_map(lines_raw)
    lower_variants = token_lowercase_variant_map(lines_raw)
    entity_variants = entity_capitalized_variant_map(characters)
    needed = {v for vs in token_variants.values() for v in vs}
    needed |= {v for vs in lower_variants.values() for v in vs}
    needed |= {v for vs in entity_variants.values() for v in vs}
    found = scan_capitalized_variants(manifest, needed)

    cap_overrides = resolve_lemma_map(token_variants, found)
    lower_overrides = resolve_lemma_map(lower_variants, found)
    entity_lemma = resolve_lemma_map(entity_variants, found)

    nouns = noun_lemmas([*analyses.values(), *found.values()])

    def token_analyses(tok: dict) -> list[dict]:
        """Every analysis the token can have: the work's analyses.json plus
        the Diogenes entry this stage resolved for it (capitalized-first for
        capitalized tokens), so the filter sees the proper-name reading."""
        k = tok["k"]
        variants = (token_variants if tok["t"][:1].isupper() else lower_variants).get(k, [])
        hit = next((v for v in variants if v in found), None)
        out = MORPHEUS_FIXES.get(k) or list(analyses.get(k, [])) + (found[hit] if hit else [])
        return [{**a, "noun": a["lemma"] in nouns} for a in out]
    unresolved_entities = [c["id"] for c in characters if c["id"] not in entity_lemma]

    lines: list[tuple[int, int, list[dict], list[str], list[str], set[str]]] = []
    for book_n, line_n, tokens in lines_raw:
        lemmas, surfaces, known_lemmas = _line_lemmas(
            tokens, analyses, cap_overrides, lower_overrides
        )
        lines.append((
            book_n,
            line_n,
            [{**tok, **({"lemma": lemma} if lemma is not None else {})}
             for tok, lemma in zip(tokens, known_lemmas)],
            lemmas,
            surfaces,
            set(lemmas),
        ))

    entities_out = []
    for char in characters:
        target = entity_lemma.get(char["id"])
        if target is None:
            continue
        name_forms = {v.lstrip("*") for v in entity_variants[char["id"]]}
        head_word = entity_head_word(char["greek"])
        occurrences = []
        for book_n, line_n, tokens, lemmas, surfaces, lemma_set in lines:
            if target not in lemma_set and not any(
                tok.get("lemma") is None and tok["k"] in name_forms for tok in tokens
            ):
                continue
            # Every analysis of the name token counts for agreement, not only
            # those under `target`: Diogenes' first lemma for a headword can be
            # a homonym (Ἀθήνη resolves to *)aqh/neus, masc), and the case test
            # needs the name's own readings.
            tok_analyses = [token_analyses(tok) for tok in tokens]
            indexes = [
                i for i in entity_occurrence_indices(tokens, {target}, name_forms)
                if not is_derived_name_form(tokens[i]["t"], head_word)
                and can_be_singular(tok_analyses[i])
            ]
            line_lemmas = list(lemmas)
            for i in indexes:
                if line_lemmas[i] != target:
                    line_lemmas[i] = target

            def keep(i, start, end, tok_analyses=tok_analyses):
                return window_is_epithet(tok_analyses, i, start, end)

            occurrences.extend(
                _formula_windows(
                    line_lemmas, surfaces, book_n, line_n, target, keep, set(indexes)
                )
            )
        formulas = formulas_from_occurrences(occurrences)
        if formulas:
            entities_out.append({"entity": char["id"], "formulas": formulas})

    entities_out.sort(key=lambda e: e["entity"])
    out_path = dist_dir / "epithets.json"
    out_path.write_text(
        json.dumps(entities_out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    return {
        "work": work_id,
        "path": out_path,
        "entities_total": len(characters),
        "entities_with_formulas": len(entities_out),
        "entities_unresolved": unresolved_entities,
        "total_formulas": sum(len(e["formulas"]) for e in entities_out),
    }
