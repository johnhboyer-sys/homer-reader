"""Parrish and Crane's hand alignment of Odyssey 5 (Perseus, Beyond Translation), mapped onto the
od5 cuts (prep_parrish.py).

    python3 -I parrish_gold.py <beyond-translation-site dir>

Writes parrish-<cut>.json for od5a ... od5j in the format of ugarit-<cut>.json:
{"S": [[greek id, english index], ...], "P": [...], "greek": [ids covered], "english": [indices covered]}.
Only ids and indices are written. Local only: the repository states no licence (.gitignore).

Each record of the alignment is [[English token urns], [Greek token urns]]; it links every English
token in it to every Greek token in it. A record with no Greek marks English Parrish left unlinked
(her "[0]"). Token t of a line is our token t - 1 (Greek) or the line's t-th word in the cut
(English); see prep_parrish.py. Parrish's links carry no Sure or Possible, so S = P = all links.
Both texts are the ones Parrish aligned, so the gold covers every Greek token and every English word:
a Greek token in no record is one she gave no English, and a model's link to it counts against it.
"""
import collections, json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from prep_parrish import PARTS, BOOK, parrish_lines  # noqa: E402

ALIGN = ("backend/data/annotations/text-alignments/"
         "odyssey-word-alignment-parrish-998078bc3bab42978b47fa8e8b852cae.json")
URN = re.compile(r"urn:cts:greekLit:tlg0012\.tlg002\.(parrish-eng1|perseus-grc2):(\d+)\.(\d+)\.t(\d+)")


def parse(u, version):
    m = URN.fullmatch(u)
    assert m and m.group(1) == version and int(m.group(2)) == BOOK, u
    return int(m.group(3)), int(m.group(4))


def main(site):
    cuts = {n: json.loads((HERE / f"{n}.json").read_text()) for n, *_ in PARTS}
    cut_of = {n: name for name, a, b in PARTS for n in range(a, b + 1)}
    E = parrish_lines(site)
    # English token (line, t) -> (cut, word index)
    eidx, at = {}, collections.Counter()
    for n in sorted(E):
        c = cut_of[n]
        for t in range(1, len(E[n]) + 1):
            eidx[(n, t)] = (c, at[c]); at[c] += 1
    assert all(at[c] == len(cuts[c]["words"]) for c in cuts), "English word count differs from the cuts"
    gids = {c: {g for g, _ in d["greek"]} for c, d in cuts.items()}
    recs = json.loads((Path(site) / ALIGN).read_text())["records"]
    S = collections.defaultdict(set)
    why = collections.Counter()
    eseen, gseen = collections.Counter(), collections.Counter()
    for r in recs:
        eng, grc = r["relations"]
        es = [eidx[parse(u, "parrish-eng1")] for u in eng]
        gs = []
        for u in grc:
            n, t = parse(u, "perseus-grc2")
            gs.append((cut_of[n], f"{BOOK}.{n}.{t - 1}"))
        for x in es:
            eseen[x] += 1
        for x in gs:
            gseen[x] += 1
        if not gs:
            why["English left unlinked (no Greek)"] += 1
            continue
        if not es:
            why["Greek with no English"] += 1
            continue
        if len({c for c, _ in es} | {c for c, _ in gs}) > 1:
            why["crosses a cut boundary"] += 1
            continue
        for (c, g), (_, e) in ((g, e) for g in gs for e in es):
            assert g in gids[c], (g, c)
            S[c].add((g, e))
        why["kept"] += 1
    assert all(v == 1 for v in eseen.values()), "an English token in two records"
    print(f"Parrish, Od. 5: {len(recs)} records; kept {why['kept']}; "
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
    print(f"  {'all':5} {'5.1–493':>9} {tot['g']:6} {tot['ug']:5} ({100 * tot['ug'] / tot['g']:4.1f}%) {tot['w']:8} "
          f"{tot['ue']:5} ({100 * tot['ue'] / tot['w']:4.1f}%) {tot['l']:6} {tot['m']:15}")
    unl_e = collections.Counter(cuts[c]["words"][e].lower().strip(",.;:?“’-") for (c, e) in eidx.values()
                                if e not in {x for _, x in S[c]})
    print("  unlinked English, most common: " + ", ".join(f"{w} {k}" for w, k in unl_e.most_common(25)))
    forms = {(c, g): f for c, d in cuts.items() for g, f in d["greek"]}
    unl_g = collections.Counter(f for (c, g), f in forms.items() if g not in {x for x, _ in S[c]})
    print("  unlinked Greek, most common: " + ", ".join(f"{w} {k}" for w, k in unl_g.most_common(25)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
