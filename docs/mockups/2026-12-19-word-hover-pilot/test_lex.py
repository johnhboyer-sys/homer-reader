"""The lex.py fixes of v8.2, each shown on the case that found it (TEST-v81.md, "Tool faults").
Needs the sources README.md names ("Reference tools"). Cases on cuts that are not on this machine
(the od5 and ilr1 cuts are kept out of git) are skipped, and the skip is printed.

    python3 -I test_lex.py
"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
fails, skips = [], []


def lex(*a):
    r = subprocess.run([sys.executable, "-I", str(HERE / "lex.py"), *a], capture_output=True, text=True, cwd=HERE)
    return r.returncode, r.stdout, r.stderr


def cunliffe(out):
    return out.split("--- Cunliffe", 1)[1].split("--- Autenrieth", 1)[0]


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def have(cut):
    if (HERE / f"{cut}.json").is_file():
        return True
    skips.append(cut)
    print(f"skip {cut}: no {cut}.json here")
    return False


# Argument order: a cut and a token id, either way round; a headword and a passage, either way round.
rc1, a, _ = lex("il1a", "1.1.0", "--short")
rc2, b, _ = lex("1.1.0", "il1a", "--short")
check(rc1 == rc2 == 0 and a == b and "Cunliffe (Lexicon): μῆνις" in a, "il1a 1.1.0 and 1.1.0 il1a give the same entry, μῆνις")
rc1, a, _ = lex("μῆνις", "Il.1.1")
rc2, b, _ = lex("Il.1.1", "μῆνις")
check(rc1 == rc2 == 0 and a == b and "<-- cites this passage" in a, "μῆνις Il.1.1 and Il.1.1 μῆνις give the same entry, citing the line")
# Bad input: one line of usage, non-zero exit.
for bad in (["il1a"], ["1.1.0"], ["il1a", "Il.1.1"], ["1.1.0", "1.1.1"]):
    rc, out, err = lex(*bad)
    check(rc != 0 and out == "" and err.strip().startswith("usage:") and len(err.strip().splitlines()) == 1,
          f"lex.py {' '.join(bad)}: one usage line, exit {rc}")

if have("od5j"):
    # δύσετʼ is the aorist of δύω 'enter, sink' (Cunliffe δύνω), not δύω 'two'.
    rc, out, _ = lex("od5j", "5.482.0", "--short")
    c = cunliffe(out)
    check(rc == 0 and "Cunliffe (Lexicon): δύνω" in c and "Od. 5.482" in c and "\n  δύω two" not in c,
          "od5j 5.482.0 δύσετʼ: Cunliffe δύνω (δύω 'enter'), not δύω 'two'")
    # φυλίη: the parse's lemma is Attic φυλία; Cunliffe spells it φυλίη.
    rc, out, _ = lex("od5j", "5.477.5", "--short")
    check(rc == 0 and "Cunliffe (Lexicon): φυλίη" in cunliffe(out), "od5j 5.477.5 φυλίης: Cunliffe φυλίη")
    # A form of the cut in place of its token id.
    rc, out, _ = lex("od5j", "δύσετʼ", "--short")
    check(rc == 0 and out.startswith("=== od5j 5.482.0"), "od5j δύσετʼ: the form finds its token 5.482.0")
    rc, out, err = lex("od5j", "οὐδαμῶς")
    check(rc != 0 and "usage:" in err, "od5j οὐδαμῶς (not in the cut): an error and the usage line")

if have("od5d"):
    # σχεδίη: Attic lemma σχεδία in the parse table, Ionic headword in Cunliffe.
    rc, out, _ = lex("od5d", "5.163.1", "--short")
    check(rc == 0 and "Cunliffe (Lexicon): σχεδίη" in cunliffe(out), "od5d 5.163.1 σχεδίην: Cunliffe σχεδίη")
    # πρόφρασσʼ: elided; the parse table sends it to προφράζω; Cunliffe gives πρόφρασσα under πρόφρων.
    rc, out, _ = lex("od5d", "5.161.5", "--short")
    c = cunliffe(out)
    check(rc == 0 and "Cunliffe (Lexicon): πρόφρων" in c and "πρόφρασσα" in c and "LSJ: πρόφρασσα" in out,
          "od5d 5.161.5 πρόφρασσʼ: Cunliffe πρόφρων (fem. πρόφρασσα), LSJ πρόφρασσα")

# A cut name from prompt_v7.CUTS that no hand-kept pattern listed (only the exit status is read).
if have("ilr1a"):
    rc, out, _ = lex("ilr1a", "1.1.0", "--short")
    check(rc == 0 and out.startswith("=== ilr1a 1.1.0"), "ilr1a 1.1.0 --short: the cut is accepted")

print(f"\n{len(fails)} failed, {len(skips)} skipped")
sys.exit(1 if fails else 0)
