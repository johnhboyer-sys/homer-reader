"""Machine checks on the cuts, the gold and the scorer. No model cost.

    python3 -I verify.py <iliad book-01.json> <odyssey book-01.json>

1. Every Greek token of each cut appears once, and the cuts' token ids and forms are the live
   book file's tokens in order (il1a ... il1f together are Iliad 1.1-268; od1a is Odyssey 1.1-50).
2. The parts' English, joined, is Murray's text from the start of the book to the last part's
   end, with only the footnote markers removed: nothing lost or doubled between parts.
3. The gold covers at least 95% of each cut's Greek tokens, and its links name only ids and
   word numbers the cut has.
4. A planted perfect output (the gold's sure links as units) scores AER 0 with score_links.py,
   and one planted wrong link raises it.
5. Each prompt in prompts/ names every token id and every English word of its cut.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
from prep import strip_notes  # noqa: E402
from score_links import load_gold, pairs, score  # noqa: E402

BOOKS = {"iliad": (["il1a", "il1b", "il1c", "il1d", "il1e", "il1f"], 268), "odyssey": (["od1a"], 50)}
fails = []


def check(ok, what):
    print(("PASS " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def main(paths):
    for (work, (cuts, last)), path in zip(BOOKS.items(), paths):
        bj = json.loads(Path(path).read_text())
        seg, book = bj["segments"][0], bj["book"]
        live = [[f"{book}.{l['n']}.{k}", t["t"]] for l in seg["greek"] if l["n"] <= last for k, t in enumerate(l["tokens"])]
        D = {c: json.loads((HERE / f"{c}.json").read_text()) for c in cuts}
        for c in cuts:
            ids = [g for g, _ in D[c]["greek"]]
            check(len(ids) == len(set(ids)), f"{c}: every Greek token once ({len(ids)} tokens)")
        joined = [x for c in cuts for x in D[c]["greek"]]
        check(joined == live, f"{work}: cuts' tokens = live book tokens {book}.1-{book}.{last} in order ({len(live)})")
        text, _, _ = strip_notes(seg["english"]["text"])
        eng = " ".join(D[c]["english"] for c in cuts)
        check(text.startswith(eng) and re.sub(r"\s+", " ", text[:len(eng)]) == eng,
              f"{work}: parts' English joined = Murray's text from the start ({len(eng)} characters)")
        for c in cuts:
            S, P, GT, EW = load_gold(c)
            ids = {g for g, _ in D[c]["greek"]}
            cov = len(GT) / len(ids)
            check(cov >= 0.95, f"{c}: gold covers {len(GT)}/{len(ids)} Greek tokens ({100 * cov:.1f}%)")
            check(GT <= ids and EW <= set(range(len(D[c]["words"]))) and all(g in GT and e in EW for g, e in P) and S <= P,
                  f"{c}: gold names only the cut's ids and word numbers; S within P")
            # planted perfect output: one unit per Greek token, its sure links as Literal
            units = {g: [] for g, _ in D[c]["greek"]}
            for g, e in sorted(S):
                units[g].append(e)
            run = {"units": [{"g": [g], "lit": es, "loose": [], "sup": [], "why": ""} for g, es in units.items()]}
            r = score(pairs(run, ("lit",), GT, EW), S, P)
            check(abs(r["aer"]) < 1e-9 and r["prec"] == 1 and r["rec"] == 1, f"{c}: planted perfect output AER {r['aer']:.4f}")
            g0 = next(g for g in units if g in GT)
            wrong = next(e for e in sorted(EW) if (g0, e) not in P)
            run["units"][list(units).index(g0)]["lit"].append(wrong)
            r2 = score(pairs(run, ("lit",), GT, EW), S, P)
            check(r2["aer"] > r["aer"], f"{c}: one planted wrong link ({g0}, word {wrong}) raises AER to {r2['aer']:.4f}")
            pr = HERE / "prompts" / f"{c}.txt"
            if pr.exists():
                p = pr.read_text()
                check(all(f"\n{g} {f}\n" in p for g, f in D[c]["greek"]) and
                      " ".join(f"{i}:{w}" for i, w in enumerate(D[c]["words"])) in p,
                      f"{c}: prompt names every token id and English word")
            else:
                check(False, f"{c}: prompts/{c}.txt missing (run prompt_v7.py --all)")
    print(f"\n{len(fails)} failed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1:])
