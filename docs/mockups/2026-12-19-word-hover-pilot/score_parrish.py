"""score_links.py against Parrish's gold (parrish-<cut>.json) instead of Ugarit's, for the od5 cuts
(parrish_gold.py) the ilq1 cuts, Il. 1.269-611, and the ilr1 cuts, Il. 1.1-268 (parrish_gold_ilq.py).
score_links.py's own pairs() and score() do the work; only the gold file differs.

    python3 -I score_parrish.py od5a out7-od5a-claude-opus-5-5.json ...
    python3 -I score_parrish.py ilq1a out7-ilq1a-claude-opus-5-5.json ...
    python3 -I score_parrish.py ilr1a out7-ilr1a-claude-opus-5-5.json ...

Rows marked * leave out the run's links to English words Parrish left unlinked.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import score_links  # noqa: E402


def load_gold(cut):
    G = json.loads((HERE / f"parrish-{cut}.json").read_text())
    return {tuple(x) for x in G["S"]}, {tuple(x) for x in G["P"]}, set(G["greek"]), set(G["english"])


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    score_links.load_gold = load_gold
    cut = sys.argv[1]
    S, P, GT, EW = load_gold(cut)
    print(f"gold {cut} (Parrish): {len(S)} links over {len(GT)} Greek tokens, {len(EW)} English words")
    print(f"{'run':44} {'lists':5} {'links':>5} {'prec':>6} {'rec':>6} {'AER':>6}")
    for f in sys.argv[2:]:
        run = json.loads((HERE / f).read_text())
        for name, keys in score_links.LISTS.items():
            s = score_links.score(score_links.pairs(run, keys, GT, EW), S, P)
            print(f"{f:44} {name:5} {s['n']:5} {s['prec']:6.3f} {s['rec']:6.3f} {s['aer']:6.3f}")
        # Second view: drop the run's links to English Parrish left unlinked ([0]: "the", "he", "a" ...),
        # which v7 links by design; this scores only English both sides chose to link.
        linked = {e for _, e in S}
        for name, keys in score_links.LISTS.items():
            A = {(t, i) for t, i in score_links.pairs(run, keys, GT, EW) if i in linked}
            s = score_links.score(A, S, P)
            print(f"{f:44} {name+'*':5} {s['n']:5} {s['prec']:6.3f} {s['rec']:6.3f} {s['aer']:6.3f}")
