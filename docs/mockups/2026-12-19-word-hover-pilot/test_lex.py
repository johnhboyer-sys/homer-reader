"""The lex.py fixes of v8.2 to v8.5, each shown on the case that found it (TEST-v81.md, "Tool faults";
TEST-v82.md, "lex.py"; TEST-v83.md, "Other faults found"; the v8.4 runs' gaps, for v8.5).
Needs the sources README.md names ("Reference tools"). Cases on cuts that are not on this machine
(the od5, ilq1 and ilr1 cuts are kept out of git) are skipped, and the skip is printed.

    python3 -I test_lex.py -v
    python3 -m unittest test_lex -v       (from this folder; -I keeps the folder off the import path)

$LEX_PY points the tests at another copy of lex.py (to show a new test failing on the old one).
"""
import os, re, subprocess, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEX = os.environ.get("LEX_PY", str(HERE / "lex.py"))


def lex(*a):
    r = subprocess.run([sys.executable, "-I", LEX, *a], capture_output=True, text=True, cwd=HERE)
    return r.returncode, r.stdout, r.stderr


def cunliffe(out):
    return out.split("--- Cunliffe", 1)[1].split("--- Autenrieth", 1)[0]


def heads(out, section="Cunliffe"):
    """The headwords a section prints, in order ("Cunliffe (Lexicon): δεύω1" -> "δεύω1")."""
    nxt = {"Cunliffe": "--- Autenrieth", "Autenrieth": "--- LSJ", "LSJ": "\0"}[section]
    body = out.split(f"--- {section}", 1)[1].split(nxt, 1)[0]
    pre = "Cunliffe (" if section == "Cunliffe" else f"{section}: "
    return [l.split(": ", 1)[1].split("  ")[0].split(",")[0].lstrip("†").rstrip(".") for l in body.splitlines() if l.startswith(pre)]


def parses(out):
    """The lemmas of the parse lines, in order."""
    return [l.split(": ", 1)[1].split(" — ")[0] for l in out.splitlines() if l.startswith("parse: ")]


class Case(unittest.TestCase):
    def have(self, cut):
        if not (HERE / f"{cut}.json").is_file():
            self.skipTest(f"no {cut}.json here")

    def run_ok(self, *a):
        rc, out, err = lex(*a)
        self.assertEqual(rc, 0, err)
        return out


# ---------- v8.2 ----------
class V82(Case):
    def test_argument_order(self):
        """A cut and a token id, either way round; a headword and a passage, either way round."""
        a, b = self.run_ok("il1a", "1.1.0", "--short"), self.run_ok("1.1.0", "il1a", "--short")
        self.assertEqual(a, b)
        self.assertIn("Cunliffe (Lexicon): μῆνις", a)
        a, b = self.run_ok("μῆνις", "Il.1.1"), self.run_ok("Il.1.1", "μῆνις")
        self.assertEqual(a, b)
        self.assertIn("<-- cites this passage", a)

    def test_bad_input(self):
        """Bad input: one line of usage, non-zero exit."""
        for bad in (["il1a"], ["1.1.0"], ["il1a", "Il.1.1"], ["1.1.0", "1.1.1"]):
            with self.subTest(bad=bad):
                rc, out, err = lex(*bad)
                self.assertNotEqual(rc, 0)
                self.assertEqual(out, "")
                self.assertTrue(err.strip().startswith("usage:"))
                self.assertEqual(len(err.strip().splitlines()), 1)

    def test_dusetʼ(self):
        """δύσετʼ is the aorist of δύω 'enter' (Cunliffe δύνω), not δύω 'two'; δύω 'two' is still printed, after."""
        self.have("od5j")
        out = self.run_ok("od5j", "5.482.0", "--short")
        h = heads(out)
        self.assertEqual(h[:2], ["δύνω", "δύσετο"])
        self.assertIn("Od. 5.482", cunliffe(out))
        self.assertIn("δύω", h[2:])

    def test_phylies(self):
        """φυλίης: the parse's lemma is Attic φυλία; Cunliffe spells it φυλίη."""
        self.have("od5j")
        self.assertIn("Cunliffe (Lexicon): φυλίη", cunliffe(self.run_ok("od5j", "5.477.5", "--short")))

    def test_form_for_token(self):
        """A form of the cut in place of its token id; a form not in the cut is an error."""
        self.have("od5j")
        self.assertTrue(self.run_ok("od5j", "δύσετʼ", "--short").startswith("=== od5j 5.482.0"))
        rc, out, err = lex("od5j", "οὐδαμῶς")
        self.assertNotEqual(rc, 0)
        self.assertIn("usage:", err)

    def test_schedie(self):
        """σχεδίην: Attic lemma σχεδία in the parse table, Ionic headword in Cunliffe."""
        self.have("od5d")
        self.assertIn("Cunliffe (Lexicon): σχεδίη", cunliffe(self.run_ok("od5d", "5.163.1", "--short")))

    def test_prophrassʼ(self):
        """πρόφρασσʼ: elided; the parse sends it to προφράζω; Cunliffe gives πρόφρασσα under πρόφρων."""
        self.have("od5d")
        out = self.run_ok("od5d", "5.161.5", "--short")
        c = cunliffe(out)
        self.assertIn("Cunliffe (Lexicon): πρόφρων", c)
        self.assertIn("πρόφρασσα", c)
        self.assertIn("LSJ: πρόφρασσα", out)

    def test_cut_from_prompt_v7(self):
        """A cut name from prompt_v7.CUTS that no hand-kept pattern listed."""
        self.have("ilr1a")
        self.assertTrue(self.run_ok("ilr1a", "1.1.0", "--short").startswith("=== ilr1a 1.1.0"))


# ---------- v8.3 ----------
class V83(Case):
    def test_homographs_deuetai(self):
        """Every homograph is printed, best first: δεύεται 'wets' (Od. 5.53)."""
        self.have("od5b")
        out = self.run_ok("od5b", "5.53.4", "--short")
        h = heads(out)
        self.assertNotIn("left out", out)
        self.assertEqual(h[:1], ["δεύω1"])
        self.assertIn("δεύω2", h)
        self.assertIn("δέω", h)

    def test_homographs_edeueto(self):
        """ἐδεύετο 'lacked' (Il. 1.468): δεύω2 first."""
        self.have("ilq1e")
        h = heads(self.run_ok("ilq1e", "1.468.4", "--short"))
        self.assertEqual(h[:1], ["δεύω2"])
        self.assertIn("δεύω1", h)
        self.assertIn("δέω", h)

    def test_homographs_neuse_eireto(self):
        """νεῦσε (Il. 1.528): νεύω first; εἴρετο (Il. 1.513): εἴρομαι first."""
        self.have("ilq1f")
        h = heads(self.run_ok("ilq1f", "1.528.5", "--short"))
        self.assertEqual(h[:1], ["νεύω"])
        self.assertIn("νέω1", h)
        h = heads(self.run_ok("ilq1f", "1.513.4", "--short"))
        self.assertEqual(h[:1], ["εἴρομαι"])
        self.assertIn("εἴρω2", h)

    def test_adverb_entries(self):
        """An adverb gets its adverb entry first, not a participle's verb or a prefix."""
        out = self.run_ok("il1e", "1.230.5", "--short")
        self.assertEqual(heads(out)[:1], ["ἀντίος"])
        self.assertIn("ἀντίον as adv.", cunliffe(out))
        self.assertEqual(heads(out, "Autenrieth")[:2], ["ἀντίος", "ἀντίον"])
        out = self.run_ok("il1a", "1.19.3", "--short")
        self.assertEqual(heads(out)[:1], ["ἐΰ"])
        self.assertIn("Well", cunliffe(out))
        if (HERE / "od5a.json").is_file():
            self.assertEqual(heads(self.run_ok("od5a", "5.25.4", "--short"))[:1], ["ἐπισταμένως"])

    def test_see_followed_and_gloss_kept(self):
        """A "See X" entry is followed one level; an entry with no numbered senses keeps its gloss in --short."""
        out = self.run_ok("il1e", "1.211.1", "--short")
        self.assertIn("ἦ2", heads(out))
        self.assertIn("Affirmative or emphasizing particle", cunliffe(out))
        self.assertIn("To attack", cunliffe(self.run_ok("χράω", "--short")))

    def test_headword_fallbacks(self):
        """No Cunliffe entry by the key: the headword, and the reverse."""
        self.assertIn("ἀποεῖπον", heads(self.run_ok("ἀπεῖπον", "--short")))
        out = self.run_ok("ἤ", "--short")
        self.assertNotEqual(heads(out), [])
        self.assertNotIn("no entry", cunliffe(out))
        if (HERE / "ilq1e.json").is_file():
            self.assertIn("παιήων", heads(self.run_ok("ilq1e", "1.473.2", "--short")))


# ---------- v8.4 ----------
class V84(Case):
    def test_toigar(self):
        """τοὶ before γάρ offers τοιγάρ, first; τοι with no γάρ after it does not."""
        h = heads(self.run_ok("il1b", "1.76.0", "--short"))
        self.assertEqual(h[:1], ["τοιγάρ"])
        self.assertIn("τοι2", h)
        self.assertNotIn("τοιγάρ", heads(self.run_ok("il1a", "1.28.2", "--short")))

    def test_form_and_lemma_as_headwords(self):
        """ἠΰκομος (the parse gives εὔκομος); μεταφρασόμεσθα -> μεταφράζομαι, citing the line."""
        self.assertEqual(heads(self.run_ok("il1a", "1.36.3", "--short"))[:1], ["ἠΰκομος"])
        out = self.run_ok("il1c", "1.140.4", "--short")
        self.assertEqual(heads(out)[:1], ["μεταφράζομαι"])
        self.assertIn("<-- cites this passage", cunliffe(out))

    def test_middle_pple_and_voice(self):
        """ἀχνύμενος -> ἄχνυμαι first; ἑσπόμεθʼ -> ἕπω2 (ἕπομαι); ἐΐκτην follows ἔοικα to εἴκω1."""
        h = heads(self.run_ok("il1c", "1.103.0", "--short"))
        self.assertEqual(h[:1], ["ἄχνυμαι"])
        self.assertIn("ἀχεύω", h)
        h = heads(self.run_ok("il1d", "1.158.6", "--short"))
        self.assertEqual(h[:1], ["ἕπω2"])
        self.assertNotIn("ἕζομαι", h)
        out = self.run_ok("il1c", "1.104.6", "--short")
        self.assertIn("εἴκω1", heads(out))
        self.assertIn("followed from ἔοικα", out)


# ---------- v8.5 (faults the aligners reported in the 60-run test) ----------
class V85(Case):
    def test_A_one_call_is_cheap(self):
        """A: ~120 calls at once ran out of memory. One warm call: peak RSS under 100 MB, under 2 s."""
        self.run_ok("il1a", "1.1.0")  # warm: the cache exists
        probe = ("import resource, subprocess, sys, time; t = time.time(); "
                 "subprocess.run([sys.executable, '-I', sys.argv[1], 'il1b', '1.55.0'], capture_output=True, cwd=sys.argv[2]); "
                 "print(time.time() - t, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)")
        r = subprocess.run([sys.executable, "-I", "-c", probe, LEX, str(HERE)], capture_output=True, text=True)
        secs, kb = r.stdout.split()
        self.assertLess(int(kb) / 1024, 100, f"peak RSS {int(kb) / 1024:.0f} MB")
        self.assertLess(float(secs), 2.0)

    def test_B_ranking(self):
        """B: ἄρσαντες -> ἀραρίσκω before ἄρδω (parse lines and LSJ); χερείων -> χείρων ("Also χερείων"), not χρείων;
        ἐικυῖα -> εἴκω1, not οἶκος. (ἤϊʼ at Il. 1.609 is ἤϊε, impf. of εἶμι: see the next test.)"""
        out = self.run_ok("il1c", "1.136.0", "--short")
        self.assertEqual(parses(out)[:1], ["ἀραρίσκω"])
        self.assertEqual(heads(out, "LSJ")[:1], ["ἀραρίσκω"])
        h = heads(self.run_ok("il1c", "1.114.6", "--short"))
        self.assertEqual(h[:1], ["χείρων"])
        self.assertNotIn("χρείων", h)
        if (HERE / "od5h.json").is_file():
            h = heads(self.run_ok("od5h", "5.353.1", "--short"))
            self.assertEqual(h[:1], ["εἴκω1"])
            self.assertNotIn("οἶκος", h)

    def test_B_eii(self):
        """B: ἤϊʼ Ὀλύμπιος (Il. 1.609) is ἤϊε 'went', impf. of εἶμι, which Cunliffe lists; εἶμι first, not ἀΐω."""
        self.have("ilq1g")
        out = self.run_ok("ilq1g", "1.609.5", "--short")
        self.assertEqual(parses(out)[:1], ["εἶμι"])
        self.assertEqual(heads(out)[:1], ["εἶμι"])

    def test_C_filed_elsewhere(self):
        """C: a Cunliffe entry filed under another headword is found (it lists the form, or cites the passage under a
        headword of the same stem)."""
        cases = [("il1f", "1.268.0", "φῆρες"), ("ilq1g", "1.572.2", "ἤρ"), ("ilq1g", "1.590.6", "μάω"),
                 ("od5g", "5.311.3", "κτέρας"), ("od5h", "5.378.5", "μίσγω"), ("ilq1b", "1.348.6", "κίον"),
                 ("od5i", "5.404.7", "ἐπιωγή"), ("ilq1c", "1.410.3", "ἐπαυρίσκω"), ("od1a", "1.22.4", "μετεκίαθον"),
                 ("od5g", "5.324.4", "ἐπιλήθω")]
        for cut, tid, want in cases:
            with self.subTest(cut=cut, tid=tid, want=want):
                if not (HERE / f"{cut}.json").is_file():
                    continue
                self.assertEqual(heads(self.run_ok(cut, tid, "--short"))[:1], [want])

    def test_D_section_followed(self):
        """D: εἰδώς: "οἶδα pf. εἴδω C." is followed to εἴδω, section C only, and the sense citing Il. 1.385 is marked."""
        self.have("ilq1c")
        out = self.run_ok("ilq1c", "1.385.1", "--short")
        c = cunliffe(out)
        self.assertIn("followed from οἶδα", c)
        self.assertIn("εἴδω, section C only", c)
        self.assertIn("To have cognizance of", c)
        self.assertIn("<-- cites this passage", c.split("section C only", 1)[1])

    def test_D_unnumbered_entry_shows_its_sense(self):
        """D: χωόμενος: χώομαι has no numbered senses; --short shows its gloss and the words that cite Il. 1.244."""
        c = cunliffe(self.run_ok("il1f", "1.244.0", "--short"))
        part = c.split("Cunliffe (Lexicon): χώομαι", 1)[1].split("Cunliffe (", 1)[0]
        self.assertIn("To be angry", part)
        self.assertIn("Il. 1.244  <-- cites this passage", part)

    def test_E_short_is_a_summary(self):
        """E: --short is never longer than the full output, and cuts only at a space."""
        for tid in ["1.59.3", "1.61.7", "1.65.5", "1.69.0", "1.75.2", "1.81.8", "1.99.0", "1.55.0"]:
            with self.subTest(tid=tid):
                full, short = self.run_ok("il1b", tid), self.run_ok("il1b", tid, "--short")
                self.assertLessEqual(len(short), len(full))
                self.assertIsNone(re.search(r"[^\s(]…", short), "a cut inside a word")
        full, short = self.run_ok("il1b", "1.55.0"), self.run_ok("il1b", "1.55.0", "--short")
        self.assertLess(len(short), len(full) / 4)

    def test_F_one_sense(self):
        """F: ὄχ' (Il. 1.69): ὄχα has one sense and cites the line; that sense is marked, not "not located"."""
        c = cunliffe(self.run_ok("il1b", "1.69.3", "--short"))
        part = c.split("Cunliffe (Lexicon): ὄχα", 1)[1].split("Cunliffe (", 1)[0]
        self.assertIn("<-- cites this passage", part)
        self.assertNotIn("not located", part)

    def test_G_right_candidate_offered(self):
        """G: σφωϊν (Il. 1.338) gets σφωέ, which cites the line ('to them two', the heralds), and σφῶϊ is offered;
        the headword ἀνέζω gets ἀνέζομαι, not a one-letter guess; a one-letter guess says it is a guess."""
        if (HERE / "ilq1b.json").is_file():
            h = heads(self.run_ok("ilq1b", "1.338.1", "--short"))
            self.assertEqual(h[:1], ["σφωέ"])
            self.assertIn("σφῶϊ", h)
        h = heads(self.run_ok("ἀνέζω", "--short"))
        self.assertEqual(h[:1], ["ἀνέζομαι"])
        self.assertNotIn("ἀνέχω", h)
        self.assertIn("(a guess:", self.run_ok("ἀνίζω", "--short"))

    def test_H_phrase(self):
        """H: il1b 1.73.2+1.73.3 (ἐὺ φρονέων): Cunliffe's ἐϋφρονέων, then each word's own lookup."""
        out = self.run_ok("il1b", "1.73.2+1.73.3", "--short")
        self.assertIn("Cunliffe (Lexicon): ἐϋφρονέων", out.split("=== il1b 1.73.2 ", 1)[0])
        self.assertIn("=== il1b 1.73.2 ", out)
        self.assertIn("=== il1b 1.73.3 ", out)

    def test_I_no_numeral_glosses(self):
        """I: the parse table's gloss is LSJ's first italic, here a later Pythagorean name for a number; it is withheld."""
        out = self.run_ok("il1b", "1.75.2", "--short")
        self.assertNotRegex(out.split("--- Cunliffe")[0], r"; six$|; six\n")
        out = self.run_ok("il1c", "1.147.2", "--short")
        self.assertNotRegex(out.split("--- Cunliffe")[0], r"; nine$|; nine\n")
        self.assertIn("gloss withheld", out)

    def test_autenrieth_entities(self):
        """Autenrieth's &lpar; &rpar; inside Greek are parentheses, not letters (χάζομαι: subj. χαζώμε(σ)θ(α))."""
        out = self.run_ok("il1f", "1.244.0")
        self.assertIn("χαζώμε(σ)θ(α)", out)
        self.assertNotRegex(out, r"&[a-zα-ω]+;")


if __name__ == "__main__":
    unittest.main()
