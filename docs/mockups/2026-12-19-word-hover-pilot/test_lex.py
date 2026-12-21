"""The lex.py fixes of v8.2, v8.3 and v8.4, each shown on the case that found it (TEST-v81.md, "Tool faults";
TEST-v82.md, "lex.py"; TEST-v83.md, "Other faults found").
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


def heads(out, section="Cunliffe"):
    """The headwords a section prints, in order ("Cunliffe (Lexicon): δεύω1" -> "δεύω1")."""
    nxt = {"Cunliffe": "--- Autenrieth", "Autenrieth": "--- LSJ", "LSJ": "\0"}[section]
    body = out.split(f"--- {section}", 1)[1].split(nxt, 1)[0]
    pre = "Cunliffe (" if section == "Cunliffe" else f"{section}: "
    return [l.split(": ", 1)[1].split("  ")[0].lstrip("†").rstrip(".") for l in body.splitlines() if l.startswith(pre)]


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
    # δύσετʼ is the aorist of δύω 'enter, sink' (Cunliffe δύνω), not δύω 'two'. Since v8.3 δύω 'two' is still
    # printed (no homograph is left out), but after δύνω and the form's own entry δύσετο.
    rc, out, _ = lex("od5j", "5.482.0", "--short")
    c, h = cunliffe(out), heads(out)
    check(rc == 0 and h[:2] == ["δύνω", "δύσετο"] and "Od. 5.482" in c and "δύω" in h[2:],
          f"od5j 5.482.0 δύσετʼ: Cunliffe δύνω first (δύω 'enter'), δύω 'two' after it (got {h})")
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

# ---------- v8.3 fixes (TEST-v82.md, "lex.py", items 1-4) ----------
# Item 1: every homograph is printed, best first; none is left out as "spelt alike".
if have("od5b"):
    rc, out, _ = lex("od5b", "5.53.4", "--short")  # δεύεται 'wets' (Od. 5.53)
    h = heads(out)
    check(rc == 0 and "left out" not in out and h[:1] == ["δεύω1"] and "δεύω2" in h and "δέω" in h,
          f"od5b 5.53.4 δεύεται: δεύω1 'wet' first, δεύω2 and δέω also shown (got {h})")
if have("ilq1e"):
    rc, out, _ = lex("ilq1e", "1.468.4", "--short")  # ἐδεύετο 'lacked' (Il. 1.468)
    h = heads(out)
    check(rc == 0 and h[:1] == ["δεύω2"] and "δεύω1" in h and "δέω" in h,
          f"ilq1e 1.468.4 ἐδεύετο: δεύω2 (δεύομαι 'lack') first, δεύω1 and δέω also shown (got {h})")
if have("ilq1f"):
    rc, out, _ = lex("ilq1f", "1.528.5", "--short")  # νεῦσε 'nodded' (Il. 1.528)
    h = heads(out)
    check(rc == 0 and h[:1] == ["νεύω"] and "νέω1" in h, f"ilq1f 1.528.5 νεῦσε: νεύω first, νέω also shown (got {h})")
    rc, out, _ = lex("ilq1f", "1.513.4", "--short")  # εἴρετο 'asked' (Il. 1.513)
    h = heads(out)
    check(rc == 0 and h[:1] == ["εἴρομαι"] and "εἴρω2" in h, f"ilq1f 1.513.4 εἴρετο: εἴρομαι first, εἴρω also shown (got {h})")

# Item 2: an adverb gets its adverb entry first, not a participle's verb or a prefix.
if have("od5a"):
    rc, out, _ = lex("od5a", "5.25.4", "--short")
    h = heads(out)
    check(rc == 0 and h[:1] == ["ἐπισταμένως"], f"od5a 5.25.4 ἐπισταμένως: Cunliffe ἐπισταμένως first (got {h})")
rc, out, _ = lex("il1e", "1.230.5", "--short")
h = heads(out)
check(rc == 0 and h[:1] == ["ἀντίος"] and "ἀντίον as adv." in cunliffe(out) and heads(out, "Autenrieth")[:2] == ["ἀντίος", "ἀντίον"],
      f"il1e 1.230.5 ἀντίον: Cunliffe ἀντίος (neut. as adv.) first, Autenrieth ἀντίος and ἀντίον first (got {h})")
rc, out, _ = lex("il1a", "1.19.3", "--short")
h = heads(out)
check(rc == 0 and h[:1] == ["ἐΰ"] and "Well" in cunliffe(out), f"il1a 1.19.3 εὖ: Cunliffe ἐΰ εὖ 'well' first, not εὐ- (got {h})")

# Item 3: a "See X" entry is followed one level; an entry with no numbered senses keeps its gloss in --short.
rc, out, _ = lex("il1e", "1.211.1", "--short")
c = cunliffe(out)
check(rc == 0 and "ἦ2" in heads(out) and "Affirmative or emphasizing particle" in c, "il1e 1.211.1 ἤτοι: 'See ἦ2' followed, ἦ2's senses printed")
rc, out, _ = lex("χράω", "--short")
check(rc == 0 and "To attack" in cunliffe(out), "χράω --short: χράω2's gloss 'To attack' printed, not its forms line only")

# Item 4: a token with no Cunliffe entry by its key falls back to the headword, and the reverse.
if have("ilq1e"):
    rc, out, _ = lex("ilq1e", "1.473.2", "--short")  # παιήονα: the parse gives Attic Παιάν
    check(rc == 0 and "παιήων" in heads(out), f"ilq1e 1.473.2 παιήονα: Cunliffe παιήων (got {heads(out)})")
rc, out, _ = lex("ἀπεῖπον", "--short")
check(rc == 0 and "ἀποεῖπον" in heads(out), f"ἀπεῖπον (headword): Cunliffe ἀποεῖπον (got {heads(out)})")
rc, out, _ = lex("ἤ", "--short")
check(rc == 0 and heads(out) != [] and "no entry" not in cunliffe(out), f"ἤ (headword): a Cunliffe entry by the parse table (got {heads(out)})")

# ---------- v8.4 fixes (TEST-v83.md, "Other faults found"; V84-CHANGES.md, items 11-13) ----------
# Item 11: τοὶ before γάρ offers τοιγάρ, first (Cunliffe cites Il. 1.76 under τοιγάρ).
rc, out, _ = lex("il1b", "1.76.0", "--short")
h = heads(out)
check(rc == 0 and h[:1] == ["τοιγάρ"] and "τοι2" in h, f"il1b 1.76.0 τοὶ (γάρ follows): τοιγάρ first, τοι still shown (got {h})")
rc, out, _ = lex("il1a", "1.28.2", "--short")
check(rc == 0 and "τοιγάρ" not in heads(out), f"il1a 1.28.2 τοι (no γάρ after it): no τοιγάρ (got {heads(out)})")
# Item 12: a token with no Cunliffe entry by the parse falls back to its form and lemmas as headwords.
rc, out, _ = lex("il1a", "1.36.3", "--short")  # ἠΰκομος: the parse gives εὔκομος
check(rc == 0 and heads(out)[:1] == ["ἠΰκομος"], f"il1a 1.36.3 ἠΰκομος: Cunliffe ἠΰκομος (got {heads(out)})")
rc, out, _ = lex("il1c", "1.140.4", "--short")  # μεταφρασόμεσθα: the parse gives μεταφράζω
check(rc == 0 and heads(out)[:1] == ["μεταφράζομαι"] and "<-- cites this passage" in cunliffe(out),
      f"il1c 1.140.4 μεταφρασόμεσθα: Cunliffe μεταφράζομαι, citing the line (got {heads(out)})")
# Item 13: ἀχνύμενος -> ἄχνυμαι first; ἑσπόμεθʼ -> ἕπομαι (Cunliffe ἕπω2, mid.); ἐΐκτην follows ἔοικα to εἴκω1.
rc, out, _ = lex("il1c", "1.103.0", "--short")
h = heads(out)
check(rc == 0 and h[:1] == ["ἄχνυμαι"] and "ἀχεύω" in h, f"il1c 1.103.0 ἀχνύμενος: ἄχνυμαι first, ἀχεύω after (got {h})")
rc, out, _ = lex("il1d", "1.158.6", "--short")
h = heads(out)
check(rc == 0 and h[:1] == ["ἕπω2"] and "ἕζομαι" not in h, f"il1d 1.158.6 ἑσπόμεθʼ: ἕπω2 (ἕπομαι) first, no ἕζομαι (got {h})")
rc, out, _ = lex("il1c", "1.104.6", "--short")
check(rc == 0 and "εἴκω1" in heads(out) and "followed from ἔοικα" in out, f"il1c 1.104.6 ἐΐκτην: ἔοικα followed to εἴκω1 (got {heads(out)})")

print(f"\n{len(fails)} failed, {len(skips)} skipped")
sys.exit(1 if fails else 0)
