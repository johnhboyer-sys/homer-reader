"""Score where a run puts its English links against Ugarit's expert gold (ugarit-<cut>.json).
Ported from the Plato pilot (plato-reader docs/mockups/2026-12-12-word-hover-pilot/score_links.py);
the only change is that the cut is named on the command line instead of fixed to cr43.

    python3 -I score_links.py il1a out7-il1a-claude-opus-5-5.json out7-il1a-claude-sonnet-5-5.json ...

Each run becomes (Greek id, English index) pairs: every token of a unit with each English
word of the unit; a phrase's own English with every token of the phrase. Ugarit has no
categories, so three readings: Literal only; Literal + Loose; all three lists.
Measures (Och and Ney; Ugarit's own evaluation): precision = |A∩P|/|A|, recall = |A∩S|/|S|,
alignment error rate AER = 1 - (|A∩S| + |A∩P|) / (|A| + |S|). Lower AER is better.
Only Greek and English the gold covers are counted.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
LISTS = {"L": ("lit",), "L+Lo": ("lit", "loose"), "all": ("lit", "loose", "sup")}


def load_gold(cut):
    G = json.loads((HERE / f"ugarit-{cut}.json").read_text())
    return {tuple(x) for x in G["S"]}, {tuple(x) for x in G["P"]}, set(G["greek"]), set(G["english"])


def pairs(run, keys, GT, EW):
    A = set()
    for u in run.get("units") or []:
        for t in u["g"]:
            A |= {(t, i) for k in keys for i in u.get(k, [])}
    for ph in run.get("phrases") or []:
        for t in ph.get("g", []):
            A |= {(t, i) for k in keys for i in ph.get(k, [])}
    return {(t, i) for t, i in A if t in GT and i in EW}


def score(A, S, P):
    if not A:
        return dict(n=0, prec=0, rec=0, aer=1)
    return dict(n=len(A), prec=len(A & P) / len(A), rec=len(A & S) / len(S), aer=1 - (len(A & S) + len(A & P)) / (len(A) + len(S)))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cut = sys.argv[1]
    S, P, GT, EW = load_gold(cut)
    print(f"gold {cut}: {len(S)} sure, {len(P)} sure or possible links over {len(GT)} Greek tokens, {len(EW)} English words")
    print(f"{'run':44} {'lists':5} {'links':>5} {'prec':>6} {'rec':>6} {'AER':>6}")
    for f in sys.argv[2:]:
        run = json.loads((HERE / f).read_text())
        for name, keys in LISTS.items():
            s = score(pairs(run, keys, GT, EW), S, P)
            print(f"{f:44} {name:5} {s['n']:5} {s['prec']:6.3f} {s['rec']:6.3f} {s['aer']:6.3f}")
