"""Pooled scores of prompt versions on each test, side by side.

    python3 -I compare.py            # every version and model with a complete set of runs

Tests: Iliad = ilp1a-f against Ugarit's gold; Od. 1 = od1a against Ugarit's four annotators;
Od. 5 = od5a-j against Parrish's gold, scored two ways (raw, and leaving out the English
Parrish chose not to link); Il. 1.269-611 = ilq1a-g and Il. 1.1-268 Parrish = ilr1a-f against
Parrish's Iliad 1 gold, the same two ways. Versions 7, 8, 81, 82, 83, 84 and 84b (out7-, out8-, out81-,
out82-, out83-, out84-<cut>-claude-<model>-5-5.json); a version and model
missing any cut's run is skipped. AER on Literal + Loose and on Literal alone; lower is better.
Pooling sums links over the cuts, so long cuts weigh more.
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import score_links as s
import score_parrish as p

HERE = Path(__file__).parent
TESTS = {
    "Iliad 1.1-268": ([f"ilp1{c}" for c in "abcdef"], s.load_gold, False),
    "Od. 1.1-50": (["od1a"], s.load_gold, False),
    "Od. 5 raw": ([f"od5{c}" for c in "abcdefghij"], p.load_gold, False),
    "Od. 5 adjusted": ([f"od5{c}" for c in "abcdefghij"], p.load_gold, True),
    "Il. 1.269-611 raw": ([f"ilq1{c}" for c in "abcdefg"], p.load_gold, False),
    "Il. 1.269-611 adjusted": ([f"ilq1{c}" for c in "abcdefg"], p.load_gold, True),
    "Il. 1.1-268 Parrish raw": ([f"ilr1{c}" for c in "abcdef"], p.load_gold, False),
    "Il. 1.1-268 Parrish adjusted": ([f"ilr1{c}" for c in "abcdef"], p.load_gold, True),
}


def pooled(version, model, cuts, load, adjust, keys):
    tA = tS = tAS = tAP = 0
    for cut in cuts:
        f = HERE / f"out{version}-{cut}-claude-{model}-5-5.json"
        if not f.exists():
            return None
        S, P, GT, EW = load(cut)
        A = s.pairs(json.loads(f.read_text()), keys, GT, EW)
        if adjust:
            linked = {e for _, e in S}
            A = {x for x in A if x[1] in linked}
        tA += len(A); tS += len(S); tAS += len(A & S); tAP += len(A & P)
    return 1 - (tAS + tAP) / (tA + tS)


if __name__ == "__main__":
    print(f"{'test':28} {'run':12} {'L+Lo':>6} {'L':>6}")
    for test, (cuts, load, adjust) in TESTS.items():
        for v in ("7", "8", "81", "82", "83", "84", "84b", "84r1", "84r2", "84r3"):
            for m in ("opus", "sonnet"):
                a = pooled(v, m, cuts, load, adjust, s.LISTS["L+Lo"])
                if a is None:
                    continue
                l = pooled(v, m, cuts, load, adjust, s.LISTS["L"])
                print(f"{test:28} v{v:2} {m:8} {a:6.3f} {l:6.3f}")
