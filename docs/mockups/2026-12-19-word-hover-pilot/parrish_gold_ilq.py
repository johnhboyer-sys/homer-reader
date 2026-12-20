"""Parrish's word alignment of Iliad 1 (Perseus, Beyond Translation), lines 1.269-611, mapped onto the
ilq1 cuts (prep_parrish_ilq.py), or with --cuts ilr1 lines 1.1-268 onto the ilr1 cuts. parrish_gold.py
does the same for Odyssey 5; this follows it.

    python3 -I parrish_gold_ilq.py [--cuts ilr1] <dir holding the alignment> <beyond-translation-site dir>

The alignment is iliad-word-alignment-parrish-998078bc3bab42978b47fa8e8b852cae.json, in
scaife-viewer/atlas-data-prep (test-data/annotations/text-alignments/) and, byte for byte the same, in
beyond-translation-site (backend/data/annotations/text-alignments/). The first argument is the folder
that holds it. The English text comes from beyond-translation-site.

Writes parrish-ilq1a.json ... parrish-ilq1g.json (or parrish-ilr1a.json ... parrish-ilr1f.json) in the
format of parrish-od5a.json. Records outside the test's lines are skipped (no record spans two lines). As in parrish_gold.py, a record links each English token
to each Greek token, S = P = all links, and the gold covers every Greek token and every English word of
the cuts. The English tokens that hold no word (prep_parrish_ilq.py) have no word number: they are taken
out of their records, and a record left with no English keeps no links. Records with no urns at all are
counted and skipped.
"""
import collections, json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from prep_parrish_ilq import TESTS, BOOK, parrish_lines, word_tokens  # noqa: E402

ALIGN = "iliad-word-alignment-parrish-998078bc3bab42978b47fa8e8b852cae.json"
URN = re.compile(r"urn:cts:greekLit:tlg0012\.tlg001\.(parrish-eng1|perseus-grc2):(\d+)\.(\d+)\.t(\d+)")


def parse(u, version):
    m = URN.fullmatch(u)
    assert m and m.group(1) == version and int(m.group(2)) == BOOK, u
    return int(m.group(3)), int(m.group(4))


def main(align_dir, site, test="ilq1"):
    FIRST, LAST, PARTS = TESTS[test]
    cuts = {n: json.loads((HERE / f"{n}.json").read_text()) for n, *_ in PARTS}
    cut_of = {n: name for name, a, b in PARTS for n in range(a, b + 1)}
    E = parrish_lines(site)
    # English token (line, t) -> (cut, word index), or None for a token with no word
    eidx, at = {}, collections.Counter()
    for n in sorted(E):
        if not FIRST <= n <= LAST:
            continue
        c, wt = cut_of[n], set(word_tokens(E, n))
        for t in range(1, len(E[n]) + 1):
            if t in wt:
                eidx[(n, t)] = (c, at[c]); at[c] += 1
            else:
                eidx[(n, t)] = None
    assert all(at[c] == len(cuts[c]["words"]) for c in cuts), "English word count differs from the cuts"
    gids = {c: {g for g, _ in d["greek"]} for c, d in cuts.items()}
    recs = json.loads((Path(align_dir) / ALIGN).read_text())["records"]
    S = collections.defaultdict(set)
    why = collections.Counter()
    eseen, gseen = collections.Counter(), collections.Counter()
    for r in recs:
        eng, grc = r["relations"]
        if not eng and not grc:
            why["empty record"] += 1
            continue
        lines = {parse(u, "parrish-eng1")[0] for u in eng} | {parse(u, "perseus-grc2")[0] for u in grc}
        assert len(lines) == 1, ("a record spans lines", r["urn"])
        if not FIRST <= lines.pop() <= LAST:
            why[f"outside 1.{FIRST}-{LAST}"] += 1
            continue
        etoks = [parse(u, "parrish-eng1") for u in eng]
        for x in etoks:
            eseen[x] += 1
        es = [eidx[x] for x in etoks if eidx[x] is not None]
        if len(es) < len(etoks):
            why["English token with no word, taken out"] += len(etoks) - len(es)
        gs = []
        for u in grc:
            n, t = parse(u, "perseus-grc2")
            gs.append((cut_of[n], f"{BOOK}.{n}.{t - 1}"))
        for x in gs:
            gseen[x] += 1
        if not gs:
            why["English left unlinked (no Greek)"] += 1
            continue
        if not es:
            why["Greek with no English word"] += 1
            continue
        assert len({c for c, _ in es} | {c for c, _ in gs}) == 1
        for (c, g), (_, e) in ((g, e) for g in gs for e in es):
            assert g in gids[c], (g, c)
            S[c].add((g, e))
        why["kept"] += 1
    assert all(v == 1 for v in eseen.values()), "an English token in two records"
    assert set(eseen) == set(eidx), "an English token in no record"
    print(f"Parrish, Il. 1: {len(recs)} records; kept {why['kept']}; "
          + ", ".join(f"{k} {v}" for k, v in why.most_common() if k != "kept"))
    print(f"  {'cut':5} {'lines':>9} {'Greek':>6} {'unlinked':>13} {'English':>8} {'unlinked':>13} {'links':>6} {'Greek in >1 rec':>15}")
    tot = collections.Counter()
    for c, d in cuts.items():
        res = {"S": sorted(map(list, S[c])), "P": sorted(map(list, S[c])),
               "greek": [g for g, _ in d["greek"]], "english": list(range(len(d["words"])))}
        (HERE / f"parrish-{c}.json").write_text(json.dumps(res) + "\n")
        linked_g = {g for g, _ in S[c]}
        linked_e = {e for _, e in S[c]}
        ng, nw = len(d["greek"]), len(d["words"])
        ug, ue = ng - len(linked_g), nw - len(linked_e)
        multi = sum(1 for (cc, g), k in gseen.items() if cc == c and k > 1)
        a, b = d["greek"][0][0].rsplit(".", 1)[0], d["greek"][-1][0].rsplit(".", 1)[0]
        print(f"  {c:5} {a + '–' + b.split('.')[1]:>9} {ng:6} {ug:5} ({100 * ug / ng:4.1f}%) {nw:8} {ue:5} ({100 * ue / nw:4.1f}%) {len(S[c]):6} {multi:15}")
        tot.update(g=ng, ug=ug, w=nw, ue=ue, l=len(S[c]), m=multi)
    print(f"  {'all':5} {f'1.{FIRST}–{LAST}':>9} {tot['g']:6} {tot['ug']:5} ({100 * tot['ug'] / tot['g']:4.1f}%) {tot['w']:8} "
          f"{tot['ue']:5} ({100 * tot['ue'] / tot['w']:4.1f}%) {tot['l']:6} {tot['m']:15}")
    unl_e = collections.Counter(cuts[c]["words"][e].lower().strip(",.;:?“’-") for v in eidx.values() if v
                                for c, e in [v] if e not in {x for _, x in S[c]})
    print("  unlinked English, most common: " + ", ".join(f"{w} {k}" for w, k in unl_e.most_common(25)))
    forms = {(c, g): f for c, d in cuts.items() for g, f in d["greek"]}
    unl_g = collections.Counter(f for (c, g), f in forms.items() if g not in {x for x, _ in S[c]})
    print("  unlinked Greek, most common: " + ", ".join(f"{w} {k}" for w, k in unl_g.most_common(25)))


if __name__ == "__main__":
    a = sys.argv[1:]
    test = "ilq1"
    if a[:1] == ["--cuts"] and len(a) > 1 and a[1] in TESTS:
        test, a = a[1], a[2:]
    if len(a) != 2:
        sys.exit(__doc__)
    main(a[0], a[1], test)
