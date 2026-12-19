"""Ugarit's expert alignments of Iliad 1.1-268 and Odyssey 1.1-50, mapped onto our cuts.

Iliad: the grc-eng gold standard (Palladino, Shamsian and Yousef; CC BY-SA), sentences 0-147,
aligned against Perseus's Book 1 of Murray (a light modernisation of the 1924 text; not Wyatt's 1999 revision). Sure (S) = their Sure links; P = Sure ∪ Possible.
Odyssey: the four separate alignments of Od. 1.1-50 against Murray 1919 from Palladino and
Yousef's DSH study (files 28447, 28466, 28451, 28458). S = links at least 3 of the 4 annotators
made; P = links any of them made.

    python3 -I ugarit_gold.py <Alignment-Gold-Standards dir> <manual-alignments dir>

Writes ugarit-<cut>.json for every cut (il1a ... il1f, od1a), in the Plato pilot's format:
{"S": [[greek id, english index], ...], "P": [...], "greek": [ids covered], "english": [indices covered]},
and ugarit-od-annotators.json (each annotator's links on our ids). Only ids and indices are written,
never Ugarit's own English.

Tokens are matched by sequence (accents, breathings, punctuation and case ignored). Where the two
tokenizations differ but spell the same letters (Ugarit's τ᾽ ἄρ for our τάρ), the tokens are matched by
their letters. Any other difference is left out and counted: for the Iliad's English, those are
the places where Perseus's Book 1 differs from Murray's 1924 words (on the il1 cuts; the ilp cuts carry that English itself).
"""
import collections, difflib, itertools, json, os, re, sys, unicodedata
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from score_links import score  # noqa: E402

# IL_CUTS=ilp1a,...,ilp1f maps the gold onto the cuts made with Perseus's Book 1 English (prep_perseus.py)
IL_CUTS = os.environ.get("IL_CUTS", "il1a,il1b,il1c,il1d,il1e,il1f").split(",")
OD_CUTS = ["od1a"]
IL_SENTENCES = range(0, 148)                 # Iliad 1.1-268 in grc-eng-goldstandards.json
OD_FILES = ["28447", "28466", "28451", "28458"]


def norm(w):
    w = "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c)).lower()
    return re.sub(r"[^\w]", "", w.replace("ς", "σ"))


# English function words. A match of one or two of these alone, between stretches where the modernised text
# rewrote Murray, is as likely chance as the same word ("fight amain with warriors" against
# "fight against men with force"), so it counts only between word-for-word substitutions.
FUNC = set("""a an the of to and or nor but with in on at by for from as so that this these those
is are was were be am will shall not no he she it i me him her his its we us they them you thou thee
ye my thy our your their who which what then than there""".split())


def seqmap(ours, theirs):
    """ours: [form]; theirs: [(key, form)]. Returns {key: [our index, ...]}."""
    a = [norm(w) for w in ours]
    keep = [(k, norm(w)) for k, w in theirs if norm(w)]
    b = [w for _, w in keep]
    out = {}
    ops = difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    for t, (op, i1, i2, j1, j2) in enumerate(ops):
        if op == "equal" and i2 - i1 <= 2 and set(a[i1:i2]) <= FUNC:
            near = [ops[x] for x in (t - 1, t + 1) if 0 <= x < len(ops)]
            if not all(o == "replace" and y1 - x1 == y2 - x2 for o, x1, y1, x2, y2 in near):
                continue
        if op == "equal":
            for d in range(i2 - i1):
                out[keep[j1 + d][0]] = [i1 + d]
        elif op == "replace" and "".join(a[i1:i2]) == "".join(b[j1:j2]):   # split or joined tokens
            spans, at = [], 0
            for i in range(i1, i2):
                spans.append((at, at + len(a[i]), i)); at += len(a[i])
            at = 0
            for j in range(j1, j2):
                s, e = at, at + len(b[j]); at = e
                out[keep[j][0]] = [i for x, y, i in spans if x < e and s < y]
    return out


def load_cuts(names):
    cuts = {n: json.loads((HERE / f"{n}.json").read_text()) for n in names}
    greek = [(n, gid, form) for n in names for gid, form in cuts[n]["greek"]]
    words = [(n, i, w) for n in names for i, w in enumerate(cuts[n]["words"])]
    return cuts, greek, words


class Mapper:
    """Maps one Ugarit alignment's tokens onto a run of our cuts."""

    def __init__(self, greek, words, ugreek, ueng):
        self.greek, self.words = greek, words
        self.gm = seqmap([f for *_, f in greek], ugreek)
        self.em = seqmap([w for *_, w in words], ueng)
        self.uform = dict(ugreek) | dict(ueng)
        self.keys = {"greek": {k for k, _ in ugreek}, "eng": {k for k, _ in ueng}}

    def link(self, gk, ek, why):
        """Our (cut, gid, eidx) pairs for one Ugarit link, or count why it is dropped."""
        if gk not in self.gm:
            why["Greek token not matched" if norm(self.uform.get(gk, "")) else "Greek punctuation"] += 1
            return []
        if ek not in self.em:
            why["English word not matched" if norm(self.uform.get(ek, "")) else "English punctuation"] += 1
            return []
        out = []
        for gi, ei in itertools.product(self.gm[gk], self.em[ek]):
            gc, gid, _ = self.greek[gi]
            ec, eidx, _ = self.words[ei]
            if gc != ec:
                why["crosses a cut boundary"] += 1
                return []
            out.append((gc, gid, eidx))
        why["kept"] += 1
        return out

    def covered(self):
        g = collections.defaultdict(set); e = collections.defaultdict(set)
        for v in self.gm.values():
            for i in v:
                g[self.greek[i][0]].add(self.greek[i][1])
        for v in self.em.values():
            for i in v:
                e[self.words[i][0]].add(self.words[i][1])
        return g, e


def iliad(gold_dir):
    U = json.loads((Path(gold_dir) / "grc-eng" / "grc-eng-goldstandards.json").read_text())
    cuts, greek, words = load_cuts(IL_CUTS)
    ug = [((k, i), w) for k in IL_SENTENCES for i, w in enumerate(U[k]["grc"].split(" "))]
    ue = [((k, i), w) for k in IL_SENTENCES for i, w in enumerate(U[k]["eng"].split(" "))]
    M = Mapper(greek, words, ug, ue)
    S, P = collections.defaultdict(set), collections.defaultdict(set)
    why = collections.Counter()
    for k in IL_SENTENCES:
        for link in U[k]["alignment"].split():
            m = re.fullmatch(r"(\d+)-(\d+)([SP])", link)
            for c, gid, e in M.link((k, int(m.group(1))), (k, int(m.group(2))), why):
                P[c].add((gid, e))
                if m.group(3) == "S":
                    S[c].add((gid, e))
    gcov, ecov = M.covered()
    write(cuts, S, P, gcov, ecov)
    report("Iliad 1.1-268 (Ugarit grc-eng gold, sentences 0-147; English is Perseus's Book 1 of Murray)", cuts, S, P, gcov, ecov, why)
    return cuts, gcov, ecov


def dsh(path):
    """One annotator's file: Greek tokens, English tokens, and links (from the Greek side's refs)."""
    d = json.loads(Path(path).read_text())["aligned-text"]["sentence"]
    side = {wd["@lnum"]: wd["w"] for wd in d["wds"]}
    g = [(w["@n"], w["text"]) for w in side["L1"] if w["text"] != "###"]
    e = [(w["@n"], w["text"]) for w in side["L2"] if w["text"] != "###"]
    links = {(w["@n"], r) for w in side["L1"] for r in (w.get("refs") or {}).get("@nrefs", "").split()}
    back = {(r, w["@n"]) for w in side["L2"] for r in (w.get("refs") or {}).get("@nrefs", "").split()}
    return g, e, links, len(links ^ back)


def odyssey(man_dir):
    cuts, greek, words = load_cuts(OD_CUTS)
    ann, why_all, cov = {}, {}, []
    for f in OD_FILES:
        g, e, links, asym = dsh(Path(man_dir) / "dsh_files" / f"{f}.json")
        M = Mapper(greek, words, g, e)
        why = collections.Counter()
        ann[f] = {(c, gid, ei) for gk, ek in sorted(links) for c, gid, ei in M.link(gk, ek, why)}
        why_all[f] = (why, asym)
        cov.append(M.covered())
    # covered: what every annotator's tokens map onto
    gcov = {c: set.intersection(*[gc[c] for gc, _ in cov]) for c in OD_CUTS}
    ecov = {c: set.intersection(*[ec[c] for _, ec in cov]) for c in OD_CUTS}
    count = collections.Counter(x for f in OD_FILES for x in ann[f])
    S, P = collections.defaultdict(set), collections.defaultdict(set)
    for (c, gid, ei), n in count.items():
        P[c].add((gid, ei))
        if n >= 3:
            S[c].add((gid, ei))
    write(cuts, S, P, gcov, ecov)
    out = {"source": "Palladino and Yousef, DSH 2023 (doi 10.1093/llc/fqac086), manual-alignments/dsh_files",
           "annotators": {f: {c: sorted([gid, ei] for cc, gid, ei in ann[f] if cc == c) for c in OD_CUTS} for f in OD_FILES}}
    (HERE / "ugarit-od-annotators.json").write_text(json.dumps(out) + "\n")
    why = sum((w for w, _ in why_all.values()), collections.Counter())
    report("Odyssey 1.1-50 (four DSH annotators; English is Murray 1919)", cuts, S, P, gcov, ecov, why)
    for f in OD_FILES:
        w, asym = why_all[f]
        print(f"  annotator {f}: {len(ann[f])} links on our ids; dropped {dict((k, v) for k, v in w.items() if k != 'kept')}; "
              f"Greek-side and English-side refs differ on {asym} links")
    # the human ceiling: pairwise, and each annotator against the other three combined
    c = OD_CUTS[0]
    sets = {f: {(g, e) for cc, g, e in ann[f] if cc == c and g in gcov[c] and e in ecov[c]} for f in OD_FILES}
    print("  pairwise AER (each pair, one as gold with S = P; symmetric):")
    for a, b in itertools.combinations(OD_FILES, 2):
        print(f"    {a} vs {b}: AER {score(sets[a], sets[b], sets[b])['aer']:.3f}")
    print("  each annotator against the other three (S = links 2 of 3 made, P = links any made):")
    for f in OD_FILES:
        rest = [sets[x] for x in OD_FILES if x != f]
        n = collections.Counter(x for s in rest for x in s)
        s3 = {x for x, k in n.items() if k >= 2}
        r = score(sets[f], s3, set(n))
        print(f"    {f}: prec {r['prec']:.3f} rec {r['rec']:.3f} AER {r['aer']:.3f}")


def write(cuts, S, P, gcov, ecov):
    for c in cuts:
        res = {"S": sorted(map(list, S[c])), "P": sorted(map(list, P[c] | S[c])),
               "greek": [g for g, _ in cuts[c]["greek"] if g in gcov[c]], "english": sorted(ecov[c])}
        (HERE / f"ugarit-{c}.json").write_text(json.dumps(res) + "\n")


def report(title, cuts, S, P, gcov, ecov, why):
    print(title)
    print(f"  Ugarit links: {sum(why.values())}; kept {why['kept']}; dropped "
          + ", ".join(f"{k} {v}" for k, v in why.most_common() if k != "kept"))
    print(f"  {'cut':5} {'Greek covered':>15} {'English covered':>17} {'S':>5} {'P':>5}")
    for c, d in cuts.items():
        ng, nw = len(d["greek"]), len(d["words"])
        print(f"  {c:5} {len(gcov[c]):>5}/{ng:<4} {100 * len(gcov[c]) / ng:5.1f}% {len(ecov[c]):>5}/{nw:<4} {100 * len(ecov[c]) / nw:5.1f}% "
              f"{len(S[c]):5} {len(P[c] | S[c]):5}")
    miss = collections.Counter(w.lower() for c, d in cuts.items() for i, w in enumerate(d["words"]) if i not in ecov[c])
    print(f"  English words with no match in Ugarit's English: {sum(miss.values())} ({len(miss)} types); most common:")
    print("   " + ", ".join(f"{w} {n}" for w, n in miss.most_common(40)))
    gmiss = [(c, g, f) for c, d in cuts.items() for g, f in d["greek"] if g not in gcov[c]]
    if gmiss:
        print(f"  Greek tokens not matched: {gmiss}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    iliad(sys.argv[1])
    print()
    odyssey(sys.argv[2])
