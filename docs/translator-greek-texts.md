# The translators' Greek texts

Research and proposal, 2026-11-30; updated 2026-12-01 with a full collation of Murray's Loeb Greek. Nothing here is built. The copyright verdicts and the scope are John's calls; this report only sets them out.

John asked (design review, 2026-11-30) that the site "vendor and provide the greek that the different translators used. those editions may not be the same as Allen." This report says which Greek each translator used, where a copy exists, how far it departs from the site's Greek, and how the reader might show it.

## The short answer

- **John is right, and the gap is visible on the page.** At Il. 1.350 Murray's Greek reads ἐπὶ οἴνοπα πόντον and his English says "looking forth over the wine-dark deep". The site prints Allen's ἐπ' ἀπείρονα πόντον, the "boundless" sea, beside that English.
- **Murray's Iliad Greek is not Allen's, and it is not the Oxford text (OCT) either.** Over the whole Iliad it differs from the site in 838 of 15,687 lines (5.3%), every one read from page images of his Loeb: vol. 2 in the 1925 first printing, vol. 1 in a 1928 reprint from the 1924 plates (three lines from the 1924 printing itself). In 340 the letters differ; in the other 498 only the word division or elision does. He also prints five verses the site lacks (9.458–61, 14.269). Which edition he started from is not established; the closest found is Leaf's (2nd ed., 1900), which matches 12 of 14 test readings. The text is best called the Loeb's own.
- **The site's Odyssey Greek is Murray's own Loeb text (1919)**, as Perseus encoded it. "Allen 1931" describes the Iliad only. Collated against Murray's printed pages over the whole Odyssey, the Perseus file departs from them in 25 lines (typing errors such as 11.286 Χρόνιον for Χρομίον) and numbers one line differently (23.48/49).
- **Butler's Odyssey was Dindorf's Teubner text as revised by Hentze.** Butler names "the Leipsic Teubner edition of 1894" but no editor; Hentze's edition matches all eight typographic details he gives, and Ludwich's Teubner fails one. In Od. 9 it differs from the site in 37 of 566 lines, but only 12 of those are real readings. Scans only.
- **Butler's Iliad and the Kosmos revision name no Greek text.** Pope's notes cite Joshua Barnes's Cambridge Homer (1711) at several passages; his base text is not established.
- **Every text measured has the site's line set and numbering, with three exceptions:** Murray's Iliad prints 9.458–61 and 14.269, which the site lacks; Murray's Odyssey has no verse 23.48 and numbers the next verse 49, where the site calls it 48; and Murray prints Od. 9.483 in a footnote, not in the text. Nothing proposed here renumbers a line.

## Table

"Differs" counts lines whose words differ from the site's Greek, read line by line from page images. Accents, breathings, punctuation, capitals and apostrophe forms are ignored. Word division and movable -ν are counted but reported separately.

| Translation | Greek text used | Evidence | Digital source | US copyright | Differs from site Greek | Recommendation |
|---|---|---|---|---|---|---|
| Murray, *Odyssey* (Loeb 1919) | His own Loeb text, "in all essentials the modern vulgate" | Murray's Introduction | Perseus `tlg0012.tlg002.perseus-grc2`: this is the site's Odyssey Greek | Text PD (1919). Encoding CC BY-SA 4.0, already credited | Whole Odyssey against Murray's printed page: Perseus departs in 25 lines and numbers 23.49 as 48 | Say so on the work page; correct the 25 lines from Murray's page (John's call) |
| Murray, *Iliad* (Loeb 1924–25) | The Loeb's own text. Closest earlier edition found: Leaf, 2nd ed. (1900), 12 of 14 test readings. Not the OCT | Page images of Murray's Greek, collated against candidate editions | No free transcription. Digital Loeb (Wyatt's 1999 revision, in copyright) used only to find differences; every reading taken from the PD scans: [vol. 1](https://archive.org/details/iliadmurray01homeuoft) (a 1928 reprint from the 1924 plates), [vol. 2](https://archive.org/details/in.ernet.dli.2015.57762) (1925) | PD (1924–25) | Whole Iliad: 838 of 15,687 (5.3%); 340 differ in letters, 498 in word division or elision only. Murray adds 5 verses | Variant notes against Allen, from Murray's own pages (data built) |
| Butler, *Odyssey* (1900) | Dindorf, rev. Hentze, Teubner, 5th ed. (Butler: "of 1894") | Butler's preface, p. xi; all eight of his typographic details match Hentze | Scans only: [Pars I, 1891](https://archive.org/details/odyssea00homegoog), [Pars II, 1900](https://archive.org/details/homeriodyssea02home_0) | PD | Od. 9: 37 of 566 (6.5%); 12 readings, 24 movable -ν, 1 iota subscript. Same line set | Credit line; variant notes only if John wants a full collation |
| Butler, *Iliad* (1898) | Not established | Prefaces silent | n/a | n/a | n/a | Credit line saying so |
| Pope, *Iliad* (1715–20), *Odyssey* (1725–26) | Not established; the notes cite Barnes (Cambridge, 1711) at several passages | The translation's notes | Barnes 1711: [vol. 1](https://archive.org/details/bim_eighteenth-century_homerou-ilias-kai-odysse_homer_1711_1), [vol. 2](https://archive.org/details/bim_eighteenth-century_homerou-ilias-kai-odysse_homer_1711_2), microfilm scans | PD | Not measured; Pope is not line-for-line | Credit line only |
| Kosmos revision of Butler (CC BY-NC-ND 3.0) | Not established | No edition statement on the site or in the CHS Sourcebook | n/a | n/a | n/a | Credit line saying so |

## Each translation

### A. T. Murray, *Odyssey* (Loeb, 1919)

Murray: "The Greek text of this edition is in all essentials the modern vulgate. The notes under the text give occasionally the name of the ancient critic whose reading is adopted and note the lines rejected by the Alexandrians." (Homer, *The Odyssey*, trans. A. T. Murray, Loeb Classical Library [London: Heinemann; New York: Putnam, 1919], 1:xi–xii, [scan](https://archive.org/details/odysseymurray01homeuoft); page number read from OCR, approximate.) He names no editor.

The site's Odyssey Greek is Perseus's `tlg0012.tlg002.perseus-grc2`, whose `sourceDesc` names this Loeb (`manifests/Odyssey.yaml`, `shared/lib/works.ts`). The site reproduces that file exactly: a script comparison of Od. 1 and Od. 9 found no differences.

The Perseus file is faithful to Murray's page in the sample checked. Read from page images of a 1945 reprint ([archive.org](https://archive.org/details/odysseymurray01homeuoft); verso "First printed 1919"), 155 lines of Od. 9 on six full pages, two more pages in full, and 15 test lines (the places where Hentze differs) all match the site, word for word. The only difference is layout: Murray prints 9.483 in a footnote ("rejected by Aristarchus"), not in the body, while the site prints it as an ordinary line. Murray's footnotes also record the other reading at several of the places where Hentze differs. At 9.239 and 9.338 he prints ἔκτοθεν and notes that "most editors" read ἔντοθεν, which is Hentze's reading.

**The whole Odyssey, from page images (2026-12-01).** Every line where the Digital Loeb's Odyssey (Dimock's 1995 revision) differs from the site in words was read on the 1919 pages (two archive.org scans: [vol. 1](https://archive.org/details/odysseymurray01homeuoft), [vol. 2](https://archive.org/details/homerodyssey0002atmu_k0t7)). Most such lines were Dimock's changes, with the site matching the 1919 page. In 25 lines the site departs from Murray's page. Most are typing errors in the Perseus file: 4.332 προσέθη (Murray προσέφη), 11.286 Χρόνιον (Χρομίον), 18.381 ὑβρίξεις (ὑβρίζεις), 20.174 μετέρεπον (μετέπρεπον), 24.18 Πηλεΐδαο (Πηλεΐωνα), 24.501 ἄρχε (ἦρχε). Others drop a word or an elision mark: 3.139 οἱ ἦλθον (οἱ δ’ ἦλθον), 5.312 δέ λευγαλέῳ (δέ με λευγαλέῳ), 14.325 νύ ἐς (νύ κεν ἐς). At 19.147 and 24.137 Murray prints κῆται where the site has κεῖται. Perseus also copies three misprints of the 1919 page faithfully (3.400 πὰρ’ δ’, 9.539 and 10.172 κὰδ’ δ’); they are not counted.

Lines: Murray has no verse 23.48 (p. 376 ends at 47, p. 378 opens with νῦν δ’ οἱ μὲν δὴ πάντες, the next line is marked 50), so that verse is his 49; the site numbers it 48 and has no 49. Murray does not print 10.456 (given in a footnote as a manuscript variant) or 16.101, and neither does the site; Dimock added both in 1995.

### A. T. Murray, *Iliad* (Loeb, 1924–25)

Murray names no text. His Bibliography says only: "The most convenient text editions are those in the Oxford and the Teubner series; that by Monro…; that by Cauer, Leipzig; and that by Platt, Cambridge." (Homer, *The Iliad*, trans. A. T. Murray, Loeb Classical Library [London: Heinemann; New York: Putnam, 1924], 1:xvii, [scan](https://archive.org/details/iliad0001home_l4b0), a 1954 reprint.) The vol. 2 front-matter pages that were viewed ([1925 scan](https://archive.org/details/in.ernet.dli.2015.57762)) say nothing more.

**It is not the OCT.** Murray's Greek agrees with the Oxford text (Monro and Allen, 1908) at some places where Allen 1931 differs (1.8 τ' ἄρ, 1.277 ἔθελ'), but parts from it at others, checked on the OCT's own pages ([archive.org](https://archive.org/details/homerioperarecog01homeuoft)):

| Line | OCT (1908) | Murray |
|---|---|---|
| 1.203 | ἴδῃ | ἴδῃς |
| 1.207 | τὸ σὸν μένος (apparatus: "τεὸν e Eust.") | τεὸν μένος |
| 1.211 | ἀλλ' ἤτοι | ἀλλ' ἦ τοι |
| 1.350 | ἐπ' ἀπείρονα πόντον (apparatus: "ἐπὶ οἴνοπα codd.") | ἐπὶ οἴνοπα πόντον, with a footnote giving ἐπ' ἀπείρονα to Aristarchus |

**Which edition, then?** Not established. Fourteen of Murray's distinctive Book 1 readings were checked on page images of every candidate we could find. Each edition differs from him somewhere:

| Edition | Result |
|---|---|
| Leaf, *The Iliad*, 2nd ed., vol. 1 (London: Macmillan, 1900), [scan](https://archive.org/details/cu31924011101643) | 12 of 14 match; differs at 1.65 (εἴ ταρ … ἠδ') and 1.554 (ἅσσ' ἐθέλῃισθα) |
| Leaf, 1st ed. (1886), [scan](https://archive.org/details/iliadhome01home) | differs at 1.33 (ἔδεισεν) |
| Platt, *The Iliad of Homer* (Cambridge, 1894), [scan](https://archive.org/details/iliadhom00home) | differs at 1.117 (σάον) |
| Cauer (Vienna: Tempsky, 1890), [scan](https://archive.org/details/iliasscholarum01home) | differs at 1.203, 1.207, 1.350 |
| Cauer, school ed., 2nd ed., later printing, [scan](https://archive.org/details/rcin.org.pl.WA248_94982_F-23-380_homers-ilias_o_73536) | differs at 1.103 (ἀμφιμέλαιναι) |
| Dindorf–Hentze, Teubner, stereotype printing 1910, [scan](https://archive.org/details/homeriilias01home_0) | differs at 1.103 |
| Monro, *Homeri Opera et Reliquiae* (Oxford, 1896), [scan](https://archive.org/details/homerioperaetre00homegoog) | differs at 1.203, 1.207 |
| OCT, Monro and Allen (1908; 3rd ed. 1920) | differs at 1.203, 1.207, 1.211, 1.350 |

Leaf's own note on 1.65 says the older printed editions read εἴ τ' ἄρ' … εἴ θ', which is what Murray prints, so that reading is the old printed vulgate, not the mark of one edition. The best reading of the evidence is that Murray built his own text close to Leaf's second edition, which his Bibliography lists among the commentaries. That is an inference. Not checked: Ludwich's Teubner Iliad (1902–07), which Murray lists among critical editions, and the Leaf–Bayfield school edition; neither scan could be reached.

**Murray's Book 1 against the site (Allen 1931), from page images.** The pages are a 1928 reprint from the 1924 plates ([archive.org](https://archive.org/details/iliadmurray01homeuoft)); p. 2, missing there, is the 1924 printing ([archive.org](https://archive.org/details/in.gov.ignca.748)). 611 lines, none unread; 54 differ. (The first count, 53, came from a word-by-word reading of a 1954 reprint and missed 1.10.) "Letters differ" means the lines still differ once spaces and elision marks are removed; the rest differ only in word division or elision.

- *Letters differ (23 lines):* 1.10 ὦρσε (site ὄρσε); 1.33 ἔδδεισεν (ἔδεισεν); 1.65 εἴτ' ἄρ' … εἴθ' (εἴ ταρ … ἠδ'); 1.93 οὔτ' ἄρ' … οὔθ' (οὔ ταρ … οὐδ'); 1.117 σόον (σῶν); 1.128 ἀποτίσομεν (ἀποτείσομεν); 1.131 μὴ δὴ (μὴ δ'); 1.203 ἴδῃς (ἴδῃ); 1.207 τεὸν (τὸ σὸν); 1.277 ἔθελ' ('θελ'); 1.281 ὅδε (ὅ γε); 1.340 δὴ αὖτε (δ' αὖτε); 1.350 ἐπὶ οἴνοπα (ἐπ' ἀπείρονα); 1.393 ἑοῖο (ἑῆος); 1.404 βίῃ (βίην); 1.406 ὑπέδδεισαν … οὐδέ τ' ἔδησαν (ὑπέδεισαν … οὐδ' ἔτ' ἔδησαν); 1.453 ἤδη μέν ποτ' (ἦ μὲν δή ποτ'); 1.464 μῆρ' ἐκάη … σπλάγχν' ἐπάσαντο (μῆρε κάη … σπλάγχνα πάσαντο); 1.540 τίς δὴ αὖ (τίς δ' αὖ); 1.548 τόν γ' εἴσεται (τὸν εἴσεται); 1.554 ἅσσα θέλῃσθα (ἅσσ' ἐθέλῃσθα); 1.568 ἔδδεισεν (ἔδεισεν); 1.582 τόν γ' (τὸν).
- *Word division or elision only (31 lines):* for example 1.54 ἀγορήνδε (ἀγορὴν δὲ), 1.57 τ' ἐγένοντο (τε γένοντο), 1.103 ἀμφὶ μέλαιναι (ἀμφιμέλαιναι), 1.173 ἐγώ γε (ἔγωγε), 1.221 Οὔλυμπόνδε (Οὔλυμπον δὲ), 1.572 ἐπὶ ἦρα (ἐπίηρα). The full list: 8, 41, 54, 57, 68, 74, 76, 86, 101, 103, 140, 154, 169, 173, 174, 185, 211, 221, 227, 282, 295, 296, 298, 308, 394, 425, 487, 541, 572, 578, 606.
- *Line set:* the same 611 lines, the same numbers. Murray prints no square brackets in Book 1; lines the ancient critics rejected, and 1.265 ("omitted in most mss."), are marked only in his footnotes.

Most of the 23 change no English. 1.350 does, and the site shows it: Murray's English, "looking forth over the wine-dark deep", translates his οἴνοπα, while the Greek beside it says ἀπείρονα.

**The whole Iliad (2026-12-01).** No free transcription of Murray's Greek exists, but the Digital Loeb Classical Library carries the Loeb Greek. Its Iliad is Wyatt's 1999 revision, in copyright, and it matched Murray's 1924 page at 12 of 12 test places. With John signed in through Loyola's subscription, it was read at reading pace and compared with the site line by line. The DLCL terms (2014) bar saving or downloading "beyond what is permitted under the provisions of copyright fair use"; John read that clause and chose to go ahead. That text served only to find the lines worth looking at. Every one of the 978 Iliad lines it flagged was then read on Murray's own pages (vol. 1 in the 1928 reprint from the 1924 plates, vol. 2 in the 1925 first printing), and the reading recorded is the printed one. Wyatt's text is kept in a gitignored folder and never ships.

Result: Murray differs from the site in 838 lines, spread evenly (21 to 56 per book; Book 23 has the most). 340 differ in letters, 498 in word division or elision only. The other flagged lines were Wyatt's own changes or typing errors in the DLCL, where Murray's page agrees with the site. Murray also prints five verses the site lacks:

- 9.458–61 (Phoenix's thought of killing his father), unbracketed. Footnote: "Lines 458–461, not found in the mss. of the Iliad, are given by Plutarch, De aud. poet. 8."
- 14.269 (Πασιθέην, ἧς αἰὲν ἱμείρεαι ἤματα πάντα), unbracketed. Footnote: "Line 269 is omitted in most MSS."

At six places his page confirms that the site's text has a typing error, since Murray prints the expected word: 5.797 εὐκύκλου (site εὐκύλου), 5.823 ἐνθάδε (ἐνδάδε), 8.374 σὺ (σὰ), 13.818 ἄλλοις (ἄλλις), 15.600 ἰδέσθαι (ἰδέθαι), and 19.175 Ἀργείοισιν (Ἀργείοσιν). Whether Allen's printed page has these errors or only the TLG encoding does is not checked.

The data is one record per verse (book, line, Murray's printed line, the site's line, Murray's footnote, scan and page), 869 records in all with the Odyssey. It sits in `research-cache/loeb-murray-greek/murray-readings.jsonl`, gitignored until John decides what ships.

Outside Book 1, Murray prints Il. 8.548 and 550–52 as text, unbracketed, with the note that they are "not found in the mss. of the *Iliad*, are found in [Plato,] *Alcib. II.* 149 D" (vol. 1, p. 378), and translates them. Allen 1931 omits them; the site already supplies them, bracketed. At Il. 18.604–5 he prints τερπόμενοι· δοιὼ δὲ κυβιστητῆρε κατ' αὐτοὺς as one line numbered "604, 605" (vol. 2, p. 332), as the OCT and Allen do.

**Perseus is not a stand-in.** The Perseus Iliad file (`tlg0012.tlg001.perseus-grc2`, in `sources/perseus/`) claims the OCT. It is not Murray's text, and it does not always match the printed OCT either: at 18.604–5 it adds the minstrel (μετὰ δέ σφιν ἐμέλπετο θεῖος ἀοιδὸς / φορμίζων), which the OCT does not print ([vol. 2 scan](https://archive.org/details/homerioperarecog02homeuoft), leaf 157), and at 13.60 its own comment records a reading from a different printing ("keko/pwn in 1920 reprint"). A script comparison of the Perseus file against the site finds the same 15,687 lines and only 19 lines that differ in letters. Murray's own pages show far more than that, so that figure says nothing about Murray.

### Samuel Butler, *Odyssey* (1900)

Butler: "I observe that the Leipsic Teubner edition of 1894 makes Books ii. and iii. end with a comma." He goes on to list which books that edition opens with a capital. (Samuel Butler, trans., *The Odyssey* [London: Longmans, Green, 1900], xi, [Wikisource](https://en.wikisource.org/wiki/Page:The_Odyssey_(Butler).djvu/19).) He names no editor.

His details make a fingerprint: Books ii and iii end with a comma; Books ii and viii open with a capital Ἦμος and Book vii with a capital Ὧς; Books vi and xiii open with a lowercase ὧς and Book xvii with a lowercase ἦμος. Checked on page images:

| Detail | Dindorf–Hentze, 5th ed. | Ludwich, editio minor |
|---|---|---|
| 2.434 ends with a comma | yes (Pars I, p. 29) | not seen |
| 3.497 ends with a comma | yes (p. 46) | not seen |
| Book ii opens Ἦμος | yes (p. 15) | yes |
| Book viii opens Ἦμος | yes (p. 112) | not seen |
| Book vii opens Ὧς | yes (p. 101) | not seen |
| Book vi opens ὧς | yes (p. 90) | not seen |
| Book xiii opens ὧς | yes (Pars II, p. 1) | **no: capital Ὧς** |
| Book xvii opens ἦμος | yes (p. 67) | not seen |

Scans: Dindorf–Hentze Pars I, title page 1891 ([archive.org](https://archive.org/details/odyssea00homegoog)); Pars II, a stereotype printing of 1900 ([archive.org](https://archive.org/details/homeriodyssea02home_0)); Ludwich, editio minor, 1890–91 ([vol. 1](https://archive.org/details/homeriodyssea01home), [vol. 2](https://archive.org/details/odyssea00unkngoog)). Dindorf–Hentze is the strongest match found. Teubner reprinted it from stereotype plates, so Butler's "1894" was most likely a reprint of the same setting. I found no scan dated 1894, on archive.org at least, so the exact printing is inferred, and no other Teubner Odyssey of the period was tested.

**Hentze's Book 9 against the site (Murray's text), every line, from page images.** 566 lines compared, none wholly unread; 37 differ, and the line set and numbering are the same.

- *Readings (12 lines):* 9.190 θαῦμα τέτυκτο … ἐῴκειν (site θαῦμ' ἐτέτυκτο … ἐῴκει); 9.233 εἷος (ἧος); 9.239 ἔντοθεν (ἔκτοθεν); 9.322 ἐεικοσσόροιο (ἐεικοσόροιο); 9.326 ἀποξῦσαι δὲ κέλευσα (ἀποξῦναι δ' ἐκέλευσα); 9.333 ἐπ' (ἐν); 9.338 ἔντοθεν (ἔκτοθεν); 9.376 εἵως (ἧος); 9.388 ἰόντα (ἐόντα); 9.403 ὧδε βόησας (ὧδ' ἐβόησας); 9.485 ἂψ (αἶψ'); 9.545 εἷατ' (ἥατ').
- *Movable -ν only (24 lines):* Hentze prints the final -ν and the site does not (e.g. 9.10 δεπάεσσιν).
- *Iota subscript (1 line):* 9.189 ἤδη (ᾔδη).
- *Brackets:* Hentze brackets 9.30, 90, 483 and 531; the site brackets none of them.

Parts of the 1891 scan are blacked out (9.361–79, line starts); those were read from a 1908 Teubner printing from the same plates ([archive.org](https://archive.org/details/homeriodyssea00wolfgoog)). Butler's English does not obviously turn on any of the 12 readings in this book.

His marginal Greek line numbers (one per paragraph) follow the vulgate in the books checked. He prints the Nekyia's catalogue of sinners (11.565–627) without comment. He brackets a four-line passage at 4.621–24 ("an interpolation consisting only of four lines", `sources/butler/wikisource/odyssey/page-082.wiki`), which Hentze also brackets. He brackets 9.535 too (`page-156.wiki`), but Hentze prints that line plain, and Butler's note gives his own reason: "This line exists in the text here… I am inclined to think it is interpolated."

### Samuel Butler, *Iliad* (1898)

Not established. His preface (pp. v–xi) names no Greek text. It credits the Lang, Leaf and Myers prose version, which he says he consulted for every paragraph, and Liddell and Scott (Samuel Butler, trans., *The Iliad of Homer* [London: Longmans, Green, 1898], v–xi, [Wikisource](https://en.wikisource.org/wiki/Index:The_Iliad_of_Homer_(Butler).djvu)). Neither the memoir (Henry Festing Jones, *Samuel Butler, Author of Erewhon: A Memoir*, 2 vols. [London: Macmillan, 1919]) nor the *Note-Books* (1912) names an edition. The marginal numbers checked follow the vulgate. He brackets Il. 13.345–60 as "generally suspected" (`sources/butler/wikisource/iliad/page-230.wiki`). His Odyssey suggests a Teubner text, but a fingerprint like the Odyssey's would be needed before naming one.

### Alexander Pope, *Iliad* (1715–20) and *Odyssey* (1725–26)

The notes to Pope's Iliad name Joshua Barnes's edition (*Homerou Ilias kai Odysseia*, Cambridge, 1711) at several passages:

- Il. 8.548–52 (his v. 679): the lines are "added from the authority of Plato in Mr. Barnes his edition."
- Il. 13, on lines he left out: "Mr. Barnes is of the same opinion."
- Il. 16, on a verse "not found to be in the editions before that of Barnes's."

(Alexander Pope, trans., *The Iliad of Homer*, 6 vols. [London, 1750], notes, [scan](https://archive.org/details/bim_eighteenth-century_the-iliad-of-homer-tran_homer_1750_1); a reprint, not checked against the 1715–20 notes.)

A note in the Odyssey, on Phaeacia (Book 6 by its content), reads: "Mr. Barnes has here added a verse that is not to be found in any other edition; and I have render'd it." (Alexander Pope, trans., *The Odyssey of Homer*, vol. 2, notes, [scan](https://archive.org/details/homerpopeodyssey02).) The Odyssey's title page gives most of its notes to Broome, so "I" may be Broome, not Pope.

So the translators worked with Barnes open. Whether Barnes was the base text is not established: the notes also lean on Eustathius, Spondanus and Mme Dacier. The Twickenham Edition's index lists "AP debt to" Barnes at vol. VII, pp. xl, lxxxi and cvi–cvii (Maynard Mack, ed., *The Poems of Alexander Pope*, vols. VII–X, Twickenham Edition [London: Methuen; New Haven: Yale University Press, 1967]). I could not read those pages online, and they may clarify the question. What Broome and Fenton used for their Odyssey books is not established.

Barnes 1711 exists as page scans on archive.org (links in the table). They come from microfilm; the Greek OCR is unusable, and archive.org gives no licence. Barnes prints vulgate line numbers every fifth line. Il. 1 ends at 611 and Il. 8 at 565, and 8.548–52 are in the text, asterisked, with "Addo & lego, ex Platone" in his notes.

Pope's couplets do not track Homer's lines; his own note renders four Greek lines in six. The site already aligns Pope by scene (`curatedTicks`), and any Greek beside him could only be matched the same way.

### The Kosmos revision of Butler (Kim, McCray, Nagy, Power)

Not established. Neither the saved pages (`sources/kosmos/`) nor the [Kosmos text library](https://kosmossociety.org/text-library/) nor the CHS Sourcebook names an edition. Its highest line numbers match vulgate book lengths (Od. 11 at 640, Il. 16 at 867), and its bracketed Greek glosses are standard forms (mēnis, polu-tropos, psūkhai), so nothing points to a different line set. Pairing it with the Perseus Greek is what other sites do; the revisers do not say so.

## US copyright

Every Greek text named here was published before 1931, so all are public domain in the US: Barnes (1711), Dindorf–Hentze (1891–1900 printings), Ludwich (1890–91), the OCT (1908–20), and Murray's Loebs (1919, 1924–25). The open questions concern digital copies, not the texts:

- **Perseus (CC BY-SA 4.0).** The site already uses Perseus's Odyssey under this licence, with credit. The Perseus Iliad file turns out not to be Murray's text, so the proposal below does not use it.
- **archive.org scans** carry no licence field. Scans of public-domain pages add no new copyright in the US, and a transcription made from them would be our own. That still deserves John's eye before anything ships.
- **The Digital Loeb (DLCL)** text is Wyatt's 1999 / Dimock's 1995 revision, in copyright, and under subscription terms that bar saving beyond fair use. It was used only to find which lines to read on the PD pages. Nothing from it ships: every Murray reading in the data was transcribed from the 1919 or 1924–25 page images (John's rule, 2026-11-30).
- **The Kosmos text** is CC BY-NC-ND 3.0, as already recorded; nothing here changes that.

## How the reader could show it

No option renumbers a line. Where the line sets differ (Murray's added Iliad verses, his footnoted Od. 9.483), that is shown as a note too. Bracket status (Hentze's four brackets in Od. 9, Murray's footnoted athetesis) differs between texts. It would be shown as a note beside the line, never by moving or dropping one.

**Option 1: a credit line per translation (small).** Under each translation's name on the work page and in the translation picker: "Greek used: …", with the evidence a click away. For Murray's Odyssey it says the facing Greek is his. For Butler's Iliad, Pope and Kosmos it says the edition is not established, or that the notes cite Barnes. This fixes the label John flagged and needs no new data.

**Option 2: variant notes against Allen for Murray's Iliad (recommended).** Mark each Greek line where Murray's text differs from Allen and show Murray's reading, the way bracketed lines are flagged now. The data now exists: 838 lines plus the five added verses, each read from Murray's page, with his footnote where he has one. What is left is a data file in the repo, a loader, and the note in the reader, not a pipeline change. It could show only the 340 lines whose letters differ, which is where the English can differ (1.350 is the model case), and leave word division and elision out. Showing these as notes, not a second text, keeps the main Greek stable and the line numbers untouched.

**Option 3: a second Greek text per translation (large; not recommended now).** A "Greek: Allen 1931 / Murray / Hentze" switch would mean transcribing the whole of each text from scans (Greek OCR on all of them is unusable), then tokenizing and lemmatizing each like the main text: a full second run through the pipeline per text. Most of what it would show is word division and movable -ν, which changes no English. For Pope, Butler's Iliad and Kosmos there is no established text to show.

**Recommendation:** Option 1 for all four translations now. Option 2 for Murray's Iliad, starting with the 340 lines where the letters differ; its data is ready. Separately, correct the site's Odyssey Greek at the 25 lines where Perseus departs from Murray's page, since that page is the site's stated source. Butler's Odyssey (Hentze) stays a credit line unless John wants a full collation; the Od. 9 sample found 12 readings in 566 lines, and none clearly changes Butler's English.

## Decisions for John

1. Scope: credit lines only, credit lines plus Murray-Iliad variant notes, or a full second text.
2. Whether readings transcribed from archive.org scans of Murray's Loeb may ship (the text is PD; the scans carry no licence; the DLCL served only as a finder).
3. Whether to pursue a Hentze collation for Butler's Odyssey, or leave it as a credit line.
4. Whether to get the Twickenham volumes (library or interlibrary loan) to settle Pope's base text.
5. Whether to correct the 25 Odyssey lines where the site's Perseus text departs from Murray's page, and the six Iliad typing errors his page exposes (5.797, 5.823, 8.374, 13.818, 15.600, 19.175), after a check of Allen's own page for the Iliad six.
6. Od. 23.48/49: Murray prints no verse 48 and numbers the next verse 49; the site calls that verse 48 and has no 49. Which number the vulgate gives it should be checked on the Oxford text's page before anything changes; renumbering is a lineation call.

## Follow-ups

- Typing errors in the site's Iliad: Murray's page prints the expected word at all six places first noticed against Perseus (5.797, 5.823, 8.374, 13.818, 15.600, 19.175). Allen's own 1931 page is not yet checked, so it is not known whether the errors are his or the TLG encoding's.
- Lines Murray puts in footnotes: the collation could only find lines the DLCL marked as different. If Wyatt or Dimock moved a footnoted line back into the text (as Dimock did with Od. 10.456), and the site prints it, the collation would miss it. Od. 9.483 is one known case (Murray footnotes it; the site prints it). A pass over Murray's footnotes for "rejected"/"omitted" lines would settle how many more there are.

## Method

- Site Greek: the live corpus at `https://homer-data.johnhboyer.com/<work>/book-NN.json`, fetched 2026-11-30.
- Page-image collations (Murray Il. 1; Hentze Od. 9; the fingerprints): Claude Opus and Sonnet agents read archive.org page images line by line against the site's text and zoomed in to confirm every difference they listed. The orchestrator checked these by eye: Murray vol. 1 pp. 6 and 378, vol. 2 p. 332; OCT vol. 1 at 1.207 and 1.350; Hentze pp. 29 and 139.
- Script comparison (Perseus against the site): a stdlib Python script matches TEI `<l n>` lines to the site's lines by number, normalizes to NFC, folds apostrophe forms, and reports differences at three levels. It is kept outside the repo. No corpus text is committed.
- Digital Loeb pull (2026-11-30): through Loyola's EZproxy with John's sign-in, one page spread about every 11 seconds, 1,070 spreads in all. Lines were re-assembled by Murray's printed line numbers (runover lines joined, footnote verses and stray lines dropped, merged numbers such as "604–5" kept), then compared with the site in words (accents, breathings, punctuation and capitals ignored).
- Page-image check (2026-11-30 to 12-01): each flagged line was read on page images of the 1919 Odyssey and the 1924–25 Iliad (vol. 1 in a 1928 reprint from the same plates) by Claude Opus agents in eight batches (Iliad in six, Book 1 separately; the Odyssey in one); 1,162 lines, none unread. Quotation-mark-only flags were set aside.
- Cross-family check (2026-12-01/02): Codex re-read all 869 recorded lines from the page images (GPT-6.1-Sol for the first 381, GPT-6.2-Sol for the rest). It found no difference in words. It flagged nine accent differences, each then read on the page at full resolution: five were errors in the first reading and are corrected (Il. 1.296 ὀΐω, 9.461 ὡς, 16.169 δίϊφιλος, 20.202 ἀίσιμα, 20.294 Ἄϊδόσδε); four were Codex misreadings. An earlier 43-line sample had found no disagreements.
- Review: a findings-only review by Codex (GPT-6.1-Sol) of the first draft caught the main error in it: the draft had treated the Perseus file as Murray's text. This version answers its findings.
- Research notes from all agents are in the session scratchpad, not the repo.
