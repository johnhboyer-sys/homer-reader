# DEPLOY-STATUS — The Homer Reader

Ledger for John. Since 2026-11-19 the site runs on Cloudflare: the Worker
`homer-reader` and the R2 bucket `homer-reader-data` (`docs/cloudflare.md`).
Before that, GitHub Pages. Every deploy is John-gated. Newest first.

## Deploy — 2026-12-23: search titles and the author record, PR #122

Worker `homer-reader` version `ecae694d` (source: main `43e679539`, tag `deploy/2026-12-23`). John: "Do it all", then "Great" to putting it on all the sites.
App-only build over a copy of live's data (all 5,372 keys, each MD5 checked against live's ETag), with
`PUBLIC_EDITIONS=1`. Rehearsal and deploy: 4735 pages against 4735 live, 0 broken links, preflight and lexicon gates ok,
0 data files to upload.

**What shipped.** Reading-page titles open with "Homer", work pages end in "(Free)", and the home page's record names
John H. Boyer as the author.

**Checked live.** Seven pages byte-identical to the build; a missing page answers 404; a word click on
`/iliad/book/1/` opens its entry; the service worker activates in Chrome with no console errors.

## Deploy — 2026-12-12: Flaxman plates on the OG cards, PR #120

Worker `homer-reader` version `950c490e` (source: main `68134ab4a`, tag `deploy/2026-12-12`). John:
"update the homer og card and the support og card with flaxman plates"; a first split card was
"UGLY" and "Too busy"; he picked the duel on wine with a short description like the Plato and
Aristotle cards, then "go live" and "and merge". App-only build over a copy of live's data (all
5,372 keys in the bucket's `_deploy/keys.json`, downloaded from homer-data.johnhboyer.com):
`cd app && PUBLIC_SHOW_PRIVATE=0 PUBLIC_EDITIONS=1 PUBLIC_DATA_ROOT=https://homer-data.johnhboyer.com
npm run build`, then `npm run deploy:cloudflare:dry` (4,735 pages against 4,735 live, 0 broken
links, preflight and lexicon gates ok, 0 data files to upload), then `npm run deploy:cloudflare`.
`VERSION` stays `v8`.

**What shipped.** `og-default.png`: "The Homer Reader", Iliad 7 (the duel parted by the heralds)
whole on wine, "The Iliad and the Odyssey in Greek and English. Click any Greek word to parse
it.", homer.johnhboyer.com. `og-support.png`: "Support the Homer Reader", the bard with his lyre,
"The Homer Reader is free, with no ads. Your gift keeps it that way.", homer.johnhboyer.com/support.
Sources: `docs/og-default-card.html`, `docs/og-support-card.html`.

**Checked live.** Both PNGs served byte-identical to the build; `/`, `/support/`, `/iliad/`,
`/iliad/book/1/` answer 200; the data root answers. X and Facebook keep their cached cards for
links they have already seen until their caches expire.

## Deploy — 2026-12-11 (third): the Greek-text choice moves into the Settings sheet, PR #117

Worker `homer-reader` version `99fb3bbe` (source: main `da534bc6a`, tag `deploy/2026-12-11.3`). John,
of a phone held sideways on the live site after the second deploy: "why is this edition picker still
on the page below the book band?", then "Go" and "Deploy And wrap and tidy". App-only build over the
data the second deploy built: `cd app && PUBLIC_SHOW_PRIVATE=0 PUBLIC_EDITIONS=1
PUBLIC_DATA_ROOT=https://homer-data.johnhboyer.com npm run build`, then `npm run
deploy:cloudflare:dry`, then `npm run deploy:cloudflare`. Data: 0 files to R2. `VERSION` stays `v8`.

**What shipped.** PR #108 hid the strip's Greek-text select only where the header's picker shows
(691 px wide or more and taller than 500 px). A phone on its side is too short for that and kept
the old strip, select and all; an upright phone could choose the Greek text only in the Greek view.
Now the strip above the columns holds no select at any size, and the Settings sheet has a **Greek
text** row above Translation wherever the header's picker is absent. It offers every text in the
Greek view, those that fit beside the translation in Both, and none in English, compare or Reading
Mode. The guide and the Help window say so; the guide's phone scansion picture is retaken. Desktop
is unchanged.

Gates: 4,736 pages built · 0 broken of 449,001 links · preflight ok · LSJ and Cunliffe keys all
resolve · dry run 4,735 pages = live sitemap, 0 data files to upload. CI green on the PR head; its
first `app` run failed on a 5-second timeout in `plate-panel-split.test.ts`, which the PR does not
touch, and passed on the next commit.

Review: Grok read the change (Codex out of credit until 2026-12-12): SHIP. Its one SHOULD FIX is
not a change: on a sideways phone in Reading Mode the old select could still change the Greek text,
and the sheet has no row there. Reading Mode shows one translation and no Greek. Three stale
comments it named are fixed in `7b994518f`, a comments-only commit not read again.

Live-verified (Chromium, no service worker, Odyssey 1): at 390×844 the strip is hidden in Both and
Greek views and the sheet's row picks the other text (`?ed=` and the select agree); at 844×390 the
strip reads "Murray (1919)" and "Reading Mode" with no select, and the sheet has the row; in
Reading Mode there the sheet has none; at 1440×900 the row does not show. `/start/` reads "on a
phone, Greek text in Settings". Not checked: Safari itself, John's phone.

Missed before the second deploy: its live check looked at 1440 and 390 px wide and never at a
window under 500 px tall.

## Deploy — 2026-12-11 (second): Butler's own Iliad; the new reader header; the guide and the art page, PRs #99–#115

Worker `homer-reader` version `5cf2c194` (source: main `e0a1914b7`, tag `deploy/2026-12-11.2`). John:
"first tidy and then deploy and then tidy up (including the build)". Full build in the session's
worktree on main: `PUBLIC_DATA_ROOT=https://homer-data.johnhboyer.com PUBLIC_EDITIONS=1 npm run
build:public`, then `npm run deploy:cloudflare:dry`, then `npm run deploy:cloudflare`. Data: 54
files to R2, all changed, none new. `VERSION` goes from `v7` to `v8` (PR #115): the data changed.

**What shipped.**
- **Butler's Iliad (PRs #106, #109, #113).** The Butler slot holds Butler's own 1898 text. Books
  I–XIV.485 come from the Wikisource scan transcription with his footnotes; XIV.486–XXIV from
  Gutenberg #2199's words with line markers at his paragraph starts, the missing notes marked
  missing. Two stray quote marks in the 1898 print (p. 122, Il. 6; p. 250, Il. 14) are removed and
  listed. The Power–Nagy revision is off the site.
- **Reader header (PRs #108, #112).** One line. One picker for Greek text and translation, Compare
  beside the views, "Aa" in place of "Settings" on desktop (phones keep Settings), Atlas to the
  left of Aa.
- **Home and Start Here (PRs #99, #110, #114).** The home heroes lead to the poem pages; the four
  paths sit on the home page; `/start/` is a guide to what a reader would miss, with screenshots in
  both themes and phone cuts under 600 px.
- **Flaxman's plates (PRs #104, #107, #102).** `/art/` shows all 48 plates with their titles and
  the credit; each opens the whole engraved sheet. Links from the poem pages, Go to, Texts &
  Licences and Start Here. Plate line weights as John picked them, place by place.
- **Texts named by edition (PRs #100, #105).** No page says where a digital copy came from. Texts
  & Licences carries the full licence credits.
- **Vocabulary lists (PR #111).** A fresh build made the Iliad's lists before the Odyssey existed,
  so its stoplist came from one poem. The build now pools both and preflight checks it. The
  Iliad's "words to know" change in all 24 books (93 of 600 entries); the Odyssey's do not.
- **Wording (PRs #101, #103).** Pages and the Help window say what the site does; "honestly
  marked" is gone from Home and the genealogies.

**The 54 data files**, each checked against the bucket before the upload: `iliad/book-01…24.json`;
the same 24 under `iliad/ed/murray-loeb/` (they carry the Butler slot too; their Greek is
unchanged); `iliad/footnotes.json`, `iliad/vocab.json`, `iliad/rows.json`,
`iliad/search/eng-chapters.json`, `iliad/search/english-ross.json` and
`reports/milestone_report_iliad.json`. No Odyssey file changed.

Gates: 4,736 pages built · 0 broken of 449,001 links and 149,485 anchors · preflight ok · LSJ and
Cunliffe keys all resolve · dry run 4,735 pages against 4,686 in the live sitemap. CI green on
`e0a1914b7`.

Review: Codex (gpt-6.2-sol, medium) read the art links (PR #107) and the screenshot script (PR
#110); its findings are fixed or listed in those PRs. Codex ran out of credit at about 13:20, so
Grok read the vocabulary fix (PR #111) and the second misprint (PR #113) and found no defect. Not
read by a second model family: the last fix commits of PRs #108 and #110, PR #112 (John: "that
does not need a grok review, does it?"), and the picture-only PR #114.

Live-verified (Chromium, no service worker, 1440 and 390 px): `/`, `/iliad/`, `/odyssey/`,
`/start/`, `/art/`, `/attribution/` and `/vocabulary/iliad/` answer 200 and do not scroll sideways;
`sw.js` reads `v8` and names the data address; Iliad 1 under Butler opens "Sing, O goddess, the
anger of Achilles son of Peleus" with no bracketed Greek; Book 6 reads `heart be glad."` and Book
14 "hold him clasped in my embrace"; the desktop header has Atlas left of Aa; the guide's ten
pictures load, the phone cuts on a phone; the art page draws its 48 plates; the reader's data
comes from the data address only. Not checked: Safari, a real phone, offline reading after the
cache bump.

Known and not fixed: the Resume link on the poem pages can pair a new book with the old book's
line. The page count is 50 above the live sitemap's because of `/art/` and its 48 plate pages.

## Deploy — 2026-12-11: Flaxman's plates as solid figures; the new heroes and book list, PRs #94–#97

Worker `homer-reader` version `326d12c1` (source: main `1841ba73a`, tag `deploy/2026-12-11`). John:
"Yes to both" (merge PR #95, then deploy). App-only build in a fresh worktree off main, over a copy
of live's data: `cd app && PUBLIC_SHOW_PRIVATE=0 PUBLIC_EDITIONS=1
PUBLIC_DATA_ROOT=https://homer-data.johnhboyer.com npm run build`, then `npm run
deploy:cloudflare:dry`, then `npm run deploy:cloudflare`. Data: 0 files to R2 (the copy matched
the bucket, 5,372 files). `VERSION` stays `v7`: no data changed.

**What shipped.**
- **The plates (PR #95).** All 48 book plates and the two poem cards cut from the Internet Archive's
  London 1805 scans as solid figures (`app/public/art/solid/`), every one signed off by John on
  2026-12-10. They stand on wine for the Iliad and sea for the Odyssey, in both themes. A book's head
  is a band of the poem's colour with its plate.
- **Heroes and book list (PR #97).** John's choices of 2026-12-10/11. Desktop: text on one half, the
  plate on the other; Home is two stacked bands, the Odyssey mirrored. Phones: text on top, the plate
  edge to edge under it. The poem pages carry the Greek name once, in capitals. The book list gives
  half of each row to the summary and half to the plate; on a phone "Book 1" is a heading across
  the row.
- **Start Here (PR #94).** An onboarding page: four paths in and a tour of the reader.
- **Reader (PR #96).** The two legend lines are gone; the marks explain themselves.

Gates: 4,687 pages built · 0 broken of 441,478 links · preflight ok · LSJ and Cunliffe keys all
resolve · dry run 4,686 pages = live sitemap. CI green on the merged head, `shared` included.

Review: Codex (gpt-6.2-sol, medium) read the part of PR #97 no other model family had. Two findings
reproduced at a 32 px root font size and are fixed in `89351ff80` (the book list's head wraps, a long
word in a summary breaks); Grok read that fix and found no defect. Left for later, all older than
PR #97: between 900 and 901 px wide neither hero rule applies; the Start Here text is squeezed past
about 3200 px wide; `svh` has no `vh` fallback (Safari before 15.4); the site header overflows at
doubled text size.

Looked at before the deploy, on the dev server: `/`, `/iliad/`, `/odyssey/`, `/start/` and
`/read-the-iliad-online/` at 390 and 1440 px, both themes, in Chromium 159, WebKit 26.5 and
Firefox 151 (Playwright). The three agree to within a pixel; no page scrolls sideways; no hero text
meets a plate. Not checked: Safari itself, a real phone.

Live-verified (Chromium, no service worker): `/`, `/iliad/`, `/odyssey/`, `/start/` and
`/iliad/book/1/` answer 200 at 390 and 1440 px with the new heroes, all 24 rows of each book list
with a plate, and the book-head band; the plate files answer 200; Book 1's data comes from the data
address.

Two snags on the way, both in CLAUDE.md now: the system `python3` has no `lxml`, which preflight has
needed since the Greek editions, so the gates ran from `uv sync` in `pipeline/`; and the copy of
live's data held a stray `list.txt`, which the deploy script refused until it was removed.

## Deploy — 2026-12-08: the redesign; Greek editions; edition search, PRs #78–#92

Worker `homer-reader` version `b8b4f782` (source: main `4ad806710`, tag `deploy/2026-12-08`). John:
"Deploy". Full build in a fresh worktree off main: `PUBLIC_EDITIONS=1
PUBLIC_DATA_ROOT=https://homer-data.johnhboyer.com npm run build:public`, then
`npm run deploy:cloudflare:dry`, then `npm run deploy:cloudflare`. Data: 631 files to R2 (110 new,
521 changed). `VERSION` stayed `v6`; a second deploy the same day bumped it to `v7` (below).

**What shipped.**
- **The redesign (PR #88).** New home, Start Here, poem pages and reader chrome; Chart Room
  renamed Atlas; the Trojan Plain keys sit beside the map as HTML, the Pergamos and Ilios insets as maps
  of their own. The home footer links the Plato, Aristotle and Greek Drama readers (#83); the
  formulas page lists noun-epithet formulas only (#86).
- **Greek editions (PRs #87, #89, #90, #92).** The editions switch is on. Iliad: Allen (default) and
  Murray's Loeb Greek, with six TLG typing errors corrected and Murray's misprints listed. Odyssey:
  von der Mühll beside any translation; Murray stays the default. The poem pages carry a Greek row.
- **Edition search (PR #91).** Greek search reads per edition (port of greek-plays).
- **Murray (PRs #84, #85).** Iliad Book 1's English is Murray's 1924 text from the page images,
  replacing Perseus's anonymous modernised version. Odyssey Greek: 25 lines corrected to Murray's
  page; 23.49 numbered as the vulgate.
- **Portability (PRs #78–#81).** The Iliad Greek is read from the committed `corpus/greek/Iliad.tsv`;
  deploys now tag and release.

Gates: 4,686 pages · 0 broken of 441,491 links · preflight ok · dry run 4,686 pages = live sitemap.
Live-verified: `/`, `/iliad/`, both Book 1s, `/search/`, `/lemma/zeus/`, `/maps/`, `/characters/` 200;
the Iliad page names Allen, the Odyssey page von der Mühll; five R2 files (both Book 1s, `analyses.json`,
the Murray and von der Mühll `edition.json`) byte-identical to the build.

**Note: service-worker cache.** Data changed shape (`columns.json` splits at line gaps; new
`ed/` files) and `VERSION` was not bumped. Online readers are unaffected: pages and data are
network-first. An offline reader who has read a page since this deploy can pair the new code with a
book cached before it. John: "Bump it". `VERSION` is `v7` (PR #93), redeployed app-only the same
day over live's data; the new worker drops the `v6` caches on activate.

Before and after clips for the announcement (20 pages × light/dark, both sites):
`~/Screen Studio Projects/before …` and `after …`.

## Deploy — 2026-11-23: lexicon sort; lemma-accents review fixes, PR #75, #76

Worker `homer-reader` version `7c433304` (source: main `24cee78df`). John: "Merge", then "Let's go".
App-only build of main with `PUBLIC_DATA_ROOT=https://homer-data.johnhboyer.com` over `build/dist`
fetched from R2 by the bucket record (5,259 keys; `lemma-accents.json` and each work's `rows.json` left
out, since the build makes them), then `npm run deploy:cloudflare`. Data: 0 files to upload (the
rebuilt `lemma-accents.json` matches R2). `VERSION` stays `v6`.

**What shipped.**
- **Lexicon (PR #76).** The index gains A–Ω / By count buttons (`?sort=count`).
- **Search (PR #75, port of aristotle-reader #238).** `greekFold` reads ᾽ as an elision; `formKey` groups
  it with ’; a lemma index without `meta.json` fails the build.

Gates: 4,686 pages · 0 broken of 335,540 links · preflight ok · shared LSJ and Cunliffe coverage ok.
Live-verified: `/`, `/search/`, `/lemma/` 200; `/lemma/` carries the A–Ω and By count buttons;
`_astro/Search.B_SZ2TCR.js` and `_astro/search.BWikd3pq.js` on live are byte-identical to the build.

## Deploy — 2026-11-19: move to Cloudflare; lemma accents, PR #72, #73

Worker `homer-reader` version `52617c73` (source: main `1a34c08bb`, on branch
`claude/cloudflare-cutover`). John: "Do what Plato said", "And deploy". App-only build of main with
`PUBLIC_DATA_ROOT=https://homer-data.johnhboyer.com` over a copy of live's `data/` (the pipeline is
unchanged since live's commit), then `npm run deploy:cloudflare`. Data: the 5,261 files of gh-pages
`418c356f6` went to R2 earlier the same day; this deploy added `lemma-accents.json`. `VERSION` stays
`v6`: the data did not change shape.

**What shipped.**
- **Hosting (PR #73).** homer.johnhboyer.com is served by Cloudflare; data from
  homer-data.johnhboyer.com. The five `.DS_Store` files gh-pages served are gone. GitHub Pages is
  unpublished and `gh-pages` is a redirect page for old github.io addresses. Cutover log:
  `docs/cloudflare.md`.
- **Accents choose the headword (PR #72).** A typed accented Greek word narrows a lemma search to the
  headwords its spelling carries: αὐτή gives 1,215 hits against 1,603 for unaccented αυτη.

Gates: 4,686 pages · 0 broken of 335,540 links · preflight ok · shared LSJ and Cunliffe coverage ok.
Live-verified: compare with old gh-pages 0 missing, 0 unexplained differences; search and the word
popup read only from the data address.

## Deploy — 2026-11-18: speaker links resolve to speeches; lemma URL fixes, PR #70

gh-pages `f8fe0932e` → `418c356f6` (source: main `bfa064e0e`). John: "Merge all four", then "Deploy all
four". App-only: no checkout had a built corpus, and the PR touches only `shared/`, so `build/dist` was a
copy of live's `data/` (gh-pages `f8fe0932e`), the app built with `PUBLIC_SHOW_PRIVATE=0 npm run build`
(Node 22, after `npm ci`), and `scripts/check-links.mjs` run on `app/dist`, the two steps
`build:public` ends with. Rsynced into `homer-reader-site` excluding `.git`, `.gitignore`, and `.DS_Store`
(four `.DS_Store` files are tracked on `gh-pages`; this deploy leaves them). No data changed, so `VERSION`
stays `v6`.

**What shipped (PR #70).**
- **Speaker links.** The other readers share a speaker filter as `sp=only&sn=<name>`. A one-name `only`
  link now maps to Homer's `spk=<id>` when the name matches exactly one character; otherwise the filter
  is cleared and the URL rewritten.
- **Lemma URL fixes** (port of aristotle-reader #214): fold keys in URLs resolve to headwords; a typed
  accented headword narrows a lemma phrase; a URL load overtaken by a newer search drops its result.
- Codex (GPT-6.1-Sol): the race and a second search after `await tick()`, both fixed with tests.

Gates: 4,687 pages · 0 broken of 335,540 links. Deploy diff 83 files: the `_astro` bundles (9 A, 11 D,
7 R) and the 56 pages naming them; dangling references to the 18 removed bundles 0 (positive control:
the new Search bundle is found).
Live-verified (Playwright, service workers blocked): `/search/?g=κλέος&sp=only&sn=Achilles` lands on
`?g=κλέος&spk=achilles`, "4 scenes · 5 hits".

## Deploy — 2026-11-17 (second): pages count passages; the and/or and or counts, PR #68

gh-pages `323a7caee` → `f8fe0932e` (source: main `140c39bc8`). Same method. Seven
files change (the search and saved-searches pages and their scripts); no data
changed, so `VERSION` stays `v6`. Deployed in turn after Aristotle and the plays
(John, 17 Nov: "wait for evrything to be done. then we redeploy one after
another").

**What shipped (PR #68).**
- **Pages count passages in every view** (John, 17 Nov). By form and by grammar
  keep By work's pages and passages; a page there regroups them, so it may draw
  more than N rows. The row table works in every view: by form, page 1 of
  θάλασσα + sea reads Il. 1–2, not 47 books.
- **The "and/or" and "or" counts** (port of aristotle-reader #212). A two-language
  search not joined by "and" counts Greek and English hits when one translation
  is chosen, else scenes only; never "0 hits". θάλασσα + sea reads "298 scenes"
  (and/or) and "204 scenes" (or); "and" is unchanged.
- Codex (GPT-6.1-Sol, medium): no findings.

Gates: preflight ok · 4,687 pages · 0 broken of 335,540 links.
Live-verified (service worker blocked, so the page came from the server):
- θάλασσα + sea, and/or: "298 scenes · page 1 of 15", 40 rows, reads Il. 1–2 only.
- The same search, or: "204 scenes · page 1 of 9", 40 rows. It reads Il. 1–7,
  the books its 40 rows come from.
- The same, by form: "298 scenes · page 1 of 15", reads Il. 1–2 only.

## Deploy — 2026-11-17: the new search, PRs #65 and #66

gh-pages `1b0cd12a2` → `323a7caee` (source: main `4cdd7c9a6`). Same method:
a fresh build of main with `npm run build:public`, rsynced into
`homer-reader-site`. The search data changed shape, so the service worker's
`VERSION` is now `v6`.

**What shipped.**
- **PR #65: Aristotle's new search page, in Homer's theme, counted by scene**
  (John, 16 Nov). The bar reads "N scenes · M hits". "And" means both
  languages in one scene. The join reads and | and/or | or and loads on
  "and/or". All four translations are searched. Pages hold exactly N rows,
  and an English phrase list sets phrases aside. The book, speech, speaker
  and grammar filters stay. Every count that moved is explained in
  `docs/search-port/counts-after-port.md`.
- **PR #66: page 1 reads only the books it draws.** Ported from
  aristotle-reader #208. A row table (`data/<work>/rows.json`, 63 + 46 KB
  gzip) counts rows without reading books. Page 1 of θάλασσα + sea went from
  47 book files and 5.3 MB gzip to 2 and 285 KB. Every page and row of 26
  searches is identical to #65.
- Codex (GPT-6.1-Sol, medium) reviewed both. Every finding was fixed with a
  test.

Gates: preflight ok · 4,687 pages · 0 broken of 335,540 links.
Live-verified: `sw.js` is `v6`; `/data/iliad/rows.json` is served;
`/search/?g=θάλασσα&e=sea&op=or` reads "298 scenes · 119 hits · page 1 of
15", draws 40 rows, and reads only Iliad 1 and 2.

Open for John: whether the views by form and by grammar may keep reading
every book; the "or" bar's hit figure; porting the Lemma label fix back to
Aristotle (sent to that session).

## Deploy — 2026-10-21 (second): Attribution byline links to johnhboyer.com, PR #56

gh-pages `a4c752715` → `1b0cd12a2` (source: main `b35b0b294`). Same method.
The deploy diff is one file, `attribution/index.html`.

**What shipped (PR #56).** "Site by John H. Boyer" on /attribution/ now
links to https://johnhboyer.com/, not x.com. It was the site's only link to
John's X account; the Homer site has no Aristotle link to update.
Codex (GPT-6.1-Sol, medium) review: no findings.

**Also today, outside this repo.** The `johnhboyer-sys.github.io` root
redirect now points straight at https://homer.johnhboyer.com/ (its README
says so), and the sitemap is submitted under the `johnhboyer.com` Domain
property in Search Console.

Gates: preflight ok · 4,686 pages · 0 broken of 335,501 links.
Live-verified: /attribution/ serves the new href.

## Deploy — 2026-10-21: the site moves to homer.johnhboyer.com, PR #54

gh-pages `f533f0b3e` → `a4c752715` (source: main `e10798663`). Same method
as before: fresh worktree off main, `npm run build:public`, rsync into
`homer-reader-site`. No data changed, so `VERSION` stays `v5`.

**What shipped (PR #54).**
- **Address:** the site now serves at the root of
  `https://homer.johnhboyer.com` (John, 2026-10-21). Hosting is still GitHub
  Pages; Cloudflare holds only the DNS record (CNAME `homer` →
  `johnhboyer-sys.github.io`, DNS only).
- **Build:** `astro.config` `site` is the new origin and `base` is `/`.
  Canonicals, `og:image`, the sitemap and robots.txt follow from these.
- **`app/public/CNAME`:** ships in every build, so a deploy never clears the
  domain.
- **Link checker:** its base is now empty.
- **Old links:** `johnhboyer-sys.github.io/homer-reader/…` returns 301 to the
  same path on the new domain, which then upgrades to HTTPS.
- **Homepage:** johnhboyer.com now links to the new address (Cloudflare
  Worker `johnhboyer`, version `22f947af`).

Gates: preflight ok · 4,686 pages · 0 broken of 335,501 links · no `//`
URLs in any HTML or JS · Codex (GPT-6.1-Sol, medium) review of the diff: no
findings.

Live-verified:
- Pages settings: domain `homer.johnhboyer.com`, certificate approved,
  HTTPS enforced.
- `/`, `/iliad/book/1/` and `/data/iliad/columns.json` return 200 over HTTPS.
- robots.txt names `https://homer.johnhboyer.com/sitemap-index.xml`.
- Before deploy, the same build served from a root path rendered Iliad 1 and
  loaded lexicon data on a token click with no failed requests.

## Deploy — 2026-10-10 (third): an unstamped page is always light, PR #50

gh-pages `7711cdc77` → `f533f0b3e` (source: main `d5ea0c230`, CI green). Same
method as the morning deploys. The diff touches every page (the theme script
is inline in each), plus `_astro/global.*.css` and the homepage CSS. No data
changed, so `VERSION` stays `v5`.

**What shipped (PR #50).**
- **Policy:** the site is light unless the reader chooses dark, and never
  follows the OS. John ruled on 2026-10-10 that a page with no theme stamp is
  light too.
- **Script:** `ThemeInit` now stamps `data-theme` even when `localStorage`
  throws, i.e. when storage is blocked.
- **Stylesheet:** every `prefers-color-scheme: dark` rule is gone. Before, on a
  dark OS with no stamp (storage blocked, or JS off), a partial dark block
  turned the maps and the homepage banner dark on an otherwise light page.
- **Guard test:** it fails if any style or script source names the OS-dark
  media query again.
- **Normal visits:** they were always stamped, so they are unaffected.
- **Also merged, doc only:** #51 salvaged six documents from the closed
  July draft #16 (`AGENTS.md` deliberately left out).

Gates: preflight ok · 4,686 pages · 0 broken of 335,501 links.

Live-verified on the home page:
- It loads stamped `light`. With the stamp removed, the computed tokens are
  still the light values (`--page-bg` #e7e7e9, `--text-mid` #5b4c58,
  `--accent` #6e1f3a, `--plate-lagoon` #87aeb8).
- `data-theme="dark"` gives the dark values.
- No live stylesheet contains a `prefers-color-scheme: dark` rule.
- No console errors.

## Deploy — 2026-10-10 (second): open a citadel panel full size, PR #49

gh-pages `77ebcc41f` → `7711cdc77` (source: main `f2c7fbf7d`, CI green). Same
method as the morning deploy. The diff is the Maps page only: `maps/index.html`
and the MapsPage JS and CSS.

**What shipped (PR #49).**
- **Zoom controls:** the − / Reset / + buttons now end where the map face ends,
  so they no longer cover the Ilios panel.
- **Enlarge:** each citadel panel has an "Enlarge <panel>" button. It opens a
  native dialog with a clone of the panel's SVG (ground, plan, pins of every
  certainty shape, badges and leaders), with ids rewritten so none is
  duplicated.
- **Review:** GPT-6-Sol found 3 defects, among them speculative square pins
  dropped from the clone. All are fixed with tests, and Sol confirmed them
  closed.
- **No `VERSION` bump:** JS and CSS only, and both are content-hashed.

Gates: preflight ok · 4,686 pages · 0 broken of 335,501 links.

Live-verified on `/maps/?map=plain` at 1024×768:
- The page shows two buttons, "Enlarge Pergamos" and "Enlarge Ilios".
- The zoom controls end at x=380 and the panel frames start at x=484, so they
  don't overlap.
- The Pergamos dialog opens with its name and 6 pins, and the page has 0
  duplicate ids with it open.
- On close, focus returns to the button. No console errors.

## Deploy — 2026-10-10: the citadel panels, PR #47 (and PR #46)

gh-pages `185b233f5` → `77ebcc41f` (source: main `6e9006fb0`, CI green). Full
`npm run build:public` on main, detached in the `plates-ship` worktree, the same
method as yesterday. The rsync now excludes `.gitignore`, so `gh-pages` keeps its own.

**What shipped.**
- **PR #47: the Pergamos and Ilios panels on the schematic Trojan Plain sheet,
  finished to ruling 15.**
  - **Pergamos:** the poem's high city drawn on Dörpfeld's surveyed Troy VI
    ground, in its own register: Priam's house and court, the temple of Athena,
    Apollo's shrine, the houses of Hector and Paris, the agora and the streets.
  - **Ilios:** the citadel to scale, 87 house blocks of the lower city inside
    the Troy VI ditch, and colored ground. The elevation bands come from the
    sheet's own SRTM contours, the ditch is drawn as a rock cut, and the scrub
    is keyed as assumed.
  - **Approval:** John passed checkpoint 1 on 2026-10-09 ("Good, finish and
    ship").
  - **Reviews:** GPT-6-Sol found 9 code defects and Grok-4.7 found 39 content
    findings, all fixed except one the note already covers.
  - **Generators:** committed under `scripts/`.
- **PR #46: the retired geographic Trojan Plain sheet deleted.**
  - **Readers:** see no change. `data/plates/trojan-plain.json` now 404s,
    which is expected.
  - **Ground layers:** the schematic is now their source of truth.

**`VERSION` → `v5`.** The plate JSON changed at its existing URL, and an older
bundle cannot parse the new list-valued `insetOf`.

**Diff by category.** About 4,680 HTML pages have new asset hashes only, plus
9 `_astro` files, `data/places.json`, `data/plates/trojan-plain-schematic.json`,
the deleted `trojan-plain.json` and `sw.js`. No Cunliffe shards changed this
time, which confirms the #43 determinism fix holds.

Gates: preflight ok · 4,686 pages · 335,501 links and 148,343 anchors, **0
broken** · CI green on #47.

Live-verified after Pages built `77ebcc41f`:
- Home, `/maps/`, `/iliad/book/6/` and `/iliad/book/22/` return 200, and
  `sw.js` serves `v5`.
- The live plate has 118 layers: 10 drawn only in the panels, 8 plan layers
  and 3 rock-cut ditch layers.
- In the browser, `/maps/?map=plain` draws both panels, PERGAMOS and ILIOS,
  outside the pannable map, with the Ilios ground bands present, the draft
  badge showing and no console errors.
- Noted, not fixed: the map's zoom controls (− Reset +) sit over the bottom
  of the Ilios panel. On a laptop each panel shows at about 100–240 px wide,
  the size problem John set aside as a separate reader change.

## Deploy — 2026-10-09: the Troy plates go live, PR #29

gh-pages `a4c7135fa` → `185b233f5` (source: main `d889ada81`, CI green). Full
`npm run build:public` on main, detached in the `plates-ship` worktree (Node
22.23.1; `build` and `pipeline/.venv` symlinked from the main checkout).
`~/Developer/homer-reader-site` was gone, so it was recreated with `git worktree
add` on `gh-pages`. The rsync `--delete` removed `gh-pages`' own `.gitignore`;
I restored it before the commit. Add `--exclude .gitignore` next time.

**What shipped (PR #29).**
- **The Maps page.** The Trojan Plain tab shows the schematic sheet: the poem's
  features on real ground, east-up, with Pope's numbered key. The geographic
  sheet's sites form an off-by-default "Later tradition and survey" layer.
  A `focus=` link to one of those sites switches the layer on.
- **The Chart Room postcard.** Each Iliad scene is framed on the sheet, and
  links through to `/maps/?map=plain&focus=…`.
- **From July 28.** The cross-epic dual search and the phrases filter, which
  had sat on the branch since then.

The 14 Grok findings on the tradition records were corrected by Opus. Grok
rechecked the result twice: three citation errors and a Pliny word-order slip
turned up and were fixed. John approved the six identification changes
(listed in the PR #29 description) on 2026-10-09. Per his rulings the same
day, the Ajax's-end inset and the "Kesik cut (contested)" label are gone.

**Review.** GPT-6-Sol reviewed the renderer, the Maps page, the pipeline and
preflight: 9 findings, then 3 more in the fixes. All were fixed by Sonnet
with tests that fail before the fix, and Sol confirmed them closed. Preflight
now checks every plate the site requests, and requires a plate's `id` to
match its filename. A plate or gazetteer `status` outside draft/reviewed now
fails validation, so the draft badge cannot silently disappear.

**`VERSION` → `v4`.** Data changed at existing URLs (`places.json`, the scene
apparatus), so this follows the bump rule from the September deploys.

**Diff by category.**
- About 4,780 HTML pages: new asset hashes only.
- 27 `_astro` files.
- `data/plates/` (5 new files).
- `data/places.json`.
- 48 Cunliffe shards: a one-time change to the stable key order from #43.
- Minor `data/lsj`, `data/lemmata` and Odyssey grammar-index updates from
  main.

`data/plates/troy-citadel.json` (the July citadel WIP) is in the data folder
because build:public copies every plate. No page requests it. The
Pergamos/Ilios citadel panels are not in this deploy; they follow as their own
PR after the ruling-15 design pass.

Gates:
- Preflight ok.
- 4,686 pages built; 335,501 links and 148,343 anchors checked, **0 broken**.
- Tests: shared 1386, app 38, pytest 994. svelte-check 0 errors.

Live-verified after Pages built `185b233f5`:
- Home, `/maps/`, `/iliad/book/6/`, `/odyssey/book/1/`, `/search/`, `/lemma/`,
  `/attribution/` and both new data files return 200.
- `sw.js` serves `v4`.
- Live `places.json` has Kesik Tepe as the travelers' tomb of Antilochus.
- The live schematic plate has no inset layers and no Kesik label.
- The attribution page cites *CATENA* 200 (2021).
- In the browser, `/maps/?map=plain&focus=kum-tepe` switches the tradition
  layer on and frames Kum Tepe at scale 8, with the keys fixed off the
  camera, the draft badge showing and no console errors.

## Deploy — 2026-09-14 (second): the lexicon repairs, PR #37

gh-pages `1c7bdc67a` → `9d711223b` (source: main `84dea54df`, CI green). Same
recipe as the first deploy of the day: full `npm run build:public` in a clean
worktree at `origin/main`.

What shipped: PR #37 — Cunliffe parse fixes, LSJ short-definition corrections,
Morpheus re-ranking of 35 surfaces, more ghost lemmata — and the fixes from its
cross-family review (Grok-4.5). The review found seven problems; G1–G5 are fixed:
- a number after "= <Greek word>" (or "as under / fr. / cf. / see") is a pointer
  at that word's sense, not the entry's own sense — 16 Cunliffe entries change,
  all such pointers (ἄστυ, δαιτύς, ἀγχοῦ, …);
- "So as to / So that / So in pl." stays with the sense it opens (164 entries;
  no entry gains or loses a "So");
- a line range in running text is linked whole;
- νηός stays ναῦς "ship"; **Il. 5.446 is a known exception** (ναός "temple"),
  because overrides are keyed by surface form and cannot exempt one line.
G6 is unchanged on purpose (the οὐ, μή, ἵππος overrides depend on it); G7
(θάλος's gloss) is a strict xfail, not reader-facing while Morpheus supplies the
gloss. The Odyssey forms were not checked: its TLG XML is absent from the
checkout.

Gates: preflight ok; shared LSJ and Cunliffe coverage ok; 48/48 books carry
scenes; 4,687 pages, 330,694 links, **0 broken**.

Deletions, read by category: 22 lemma pages and their data files for ghost or
mis-ranked lemmata (θέραψ, ἐλεάω, ἀπέχθομαι, the village οἴη, …), with 5 added
for the right words (ἐλεέω, ἀπεχθάνομαι, νεῖκος, κονία, καλός); one rehashed
bundle. Commit: 286 files.

Live-verified after Pages built `9d711223b`: home, `/iliad/book/5/`,
`/lemma/eleeo/`, `/lemma/apechthanomai/` 200; `/lemma/eleao/` and
`/lemma/theraps/` 404; the live `index.html` and `data/cunliffe-t8/a.json` are
byte-identical to the build's.

## Deploy — 2026-09-18: the service worker keeps its cache writes

gh-pages `44c636010` → `a4c7135fa` (source: main `71fb22876`). Same worktree and
method as yesterday's deploy.

PR #40, and nothing else of substance. `networkFirst` and `cacheFirst` started a
`cache.put` and returned the response without awaiting it or holding the event
open, so the browser could terminate the worker before the write landed — a page
or book JSON the reader had already read could be missing on a later offline
visit, against the worker's own promise that anything you have read is available
offline. Both strategies now take the fetch event and hand the write to
`event.waitUntil`. Awaiting the put would have fixed the lifetime equally well
but would have sat the cache write in front of the response; `waitUntil` leaves
reader-facing latency unchanged. Found by Sol while reviewing PR #39, fixed by a
separate session, reviewed cross-family by Grok-4.5.

**`VERSION` deliberately stayed at `v3`.** `activate` deletes every cache whose
key starts with `CACHE_PREFIX` and is not `VERSION`, so a bump here would have
wiped exactly the accumulated pages and book JSONs the change exists to
preserve. Taken with yesterday's deploy, the rule is: **bump when data or
referenced assets change, never when only worker behaviour changes.** Yesterday
Kosmos changed the data and the bump to `v3` was required; today nothing the
HTML references moved. The new worker still takes over without a bump — `sw.js`
changed, so the browser installs it, and `skipWaiting` with `clients.claim`
hands it control. Entries already in `v3` were written by the old worker, so
some reads may be missing from it; those heal on the reader's next online visit
to those URLs.

Also in the commit, and **not** a content change: 48 Cunliffe shards under
`data/cunliffe/` and `data/cunliffe-t8/`. Every one is parsed-identical to the
previous deploy and identical in byte length (`data/cunliffe/a.json` is 792,009
bytes in both); only the JSON key order moved — first key `a(martoeph/s` before,
`a)gkulomh/ths` after. Verified by parsing all 48 against `HEAD` before
committing, and confirmed live afterwards that `data/cunliffe/m.json` still
resolves `mh=nis`. So the shard builder's output is order-non-deterministic
across rebuilds. Harmless to readers, which look up by key, but it puts 48
spurious files in every deploy diff and makes reading a deploy by category
harder. Queued as its own task; unrelated to PR #40.

Gates: preflight ok; 4,686 pages built, 4,687 crawled; 335,303 links and 148,144
anchors checked, **0 broken**; 934 tests pass (shared 932, app 2 — three new
service-worker tests that run the real `sw.js` in a fake worker scope).

Live-verified after Pages built `a4c7135fa`: `sw.js` carries
`event.waitUntil(cache.put(...))` at both call sites with `VERSION` still `v3`,
and parses clean under `node --check`; home, `/search/`, `/maps/`,
`/iliad/book/1/`, `/odyssey/book/1/`, `/lemma/`, `/vocabulary/` all 200.

## Deploy — 2026-09-17: Astro 7, and Kosmos Butler goes live

gh-pages `9d711223b` → `44c636010` (source: main `000caa232`). Full
`npm run build:public` on `origin/main` in the astro-7 worktree (Node 22.23.1;
`build` and `pipeline/.venv` symlinked from the main checkout), so the data came
from main's pipeline code.

What shipped, two things. **PR #39**, the Astro 6.4.6 → 7.3.3 and
`@astrojs/svelte` 8.1.2 → 9.0.1 upgrade, with `compressHTML: true` pinned
because Astro 7's new `'jsx'` default strips whitespace between inline elements
on separate source lines and ran words together on every page. And **PR #36**,
Kosmos Butler — the CC-licensed Kosmos Society revision of Butler as a fourth
English text in verse groups — merged 2026-09-15 and never deployed until now.

**A bug that was live until this deploy is now fixed.** Astro 6 wrote the search
bundle as `_astro/Search.<hash>.css` while `/search/index.html` asked for
`_astro/search.<hash>.css`. macOS's case-insensitive filesystem hid the
collision; GitHub Pages did not, so the search page had been shipping unstyled.
Verified before: `Search.RIHTUUc4.css` 200, `search.RIHTUUc4.css` 404. Verified
after: the referenced lowercase file 200s, the old capitalised one is gone, and
the live page loads 771 CSS rules.

How the upgrade was checked: both Astro versions were built **from the same
commit** and compared page by page. Visible text identical on 4,687/4,687.
Head (title/meta/link/JSON-LD) and body attributes — after normalising Astro's
`data-astro-cid-*`, Svelte scope classes, island `uid` and content hashes —
differ on exactly 2 pages, and both differences are improvements: `/maps` sheds
`Reader.css` (6 KB) and `Search.css` (18 KB), dead CSS that Astro 6
over-included because the page is one `client:only` island it could not see
into; and the home page's `og:title`/`twitter:title` now escape `&` as `&amp;`
where Astro 6 emitted a bare `&`. Sitemap URL set and robots.txt identical.

Reviewed by GPT-5.6-Sol, which returned five findings and SHIP WITH FIXES. Two
were actionable and both were verified here before applying:

- **Service worker cache `v2` → `v3`.** The earlier judgement that the asset
  rehash needed no bump considered only the assets, not the corpus change
  riding along. Kosmos arrives as an overlay inside the **same** book JSON URL
  (`Reader.svelte` reads `seg.overlays?.[t.id]`, and `ensureFullBook` fetches
  the book lazily), and `/data/` is network-first. So a reader who cached a book
  before the deploy, loaded the new page online, then went offline and selected
  Kosmos would have been served the stale JSON and seen a **blank translation
  with no error**. `sw.js`'s own header already required a bump whenever corpus
  data changes; this was that case.
- **Node floor `>=22.12.0` → `>=22.19.0`.** Astro 7 pulls `unifont` →
  `undici@8.10.2`, whose engines field demands 22.19. Astro 6's lockfile had no
  `undici` at all. It built here only because this machine runs 22.23.1, and
  CI's floating `node-version: 22` resolves to a current release, so neither
  would have caught it.

Sol's third finding — `cache.put` in `sw.js` is neither awaited nor wrapped in
`event.waitUntil`, so the "anything you have read is available offline" promise
is not actually guaranteed — is real but pre-existing and outside the PR's blast
radius. It is queued as its own task, not fixed here.

Gates: preflight ok; shared LSJ and Cunliffe coverage ok; 4,686 pages built,
4,687 crawled; 335,303 links and 148,144 anchors checked, **0 broken**; 931
tests pass (shared 929, app 2). One pre-existing non-fatal pipeline warning
stands: Odyssey speech 931's `l_fi 10.456` is not a real vulgate line.

Deletions, read by category before committing: all 43 are rehashed `_astro`
bundles. Additions are 33 rehashed bundles plus
`data/reports/kosmos_report_{iliad,odyssey}.json` — per-book counts only, no
corpus text, consistent with the reports `data/reports/` already publishes.
Commit: 4,784 modified, 35 added, 43 deleted, 2 renamed.

Live-verified after Pages built `44c636010`: home, `/search/`, `/maps/`,
`/iliad/book/1/`, `/odyssey/book/1/`, `/vocabulary/`, `/lemma/` all 200;
`/about` 301 → 200. `sw.js` serves `v3`. `/data/iliad/book-01.json` carries the
`kosmos` overlay. All four translations appear in the reader, and Kosmos renders
with its bracketed glosses (`[Agamemnon]`, `[= Apollo]`) intact, as the ND
licence requires, above its attribution line.

## Deploy — 2026-09-14: twelve merged PRs since August 19

gh-pages `7e2926339` → `1c7bdc67a` (source: main `f28e0f970`, CI green).
Full `npm run build:public` in a clean worktree at `origin/main` (Node 22.23.1;
`build` and `pipeline/.venv` symlinked from the main checkout), so the data came
from main's pipeline code and no unmerged branch reached the site.

What shipped: PRs #23–#28 and #30–#35 — the LSJ forms block, quantity mark,
grammata port and Logeion flag; the Cunliffe restyle; χάω and ἐφαμάω dropped as
ghost lemmata; lemma pages mounting grammata's T8 entry; the sanitizer and
betacode port; CI, the svelte-check fixes and the Pope-tick preflight. PR #29
(plates, Chart Room postcard) is still open and did not ship.

Gates: preflight ok; shared LSJ and Cunliffe coverage ok; 48/48 books carry
scenes; 4,704 pages, 331,353 links, **0 broken**.

Deletions, read by category before committing: 33 rehashed `_astro` bundles;
the lemma pages and data for χάω and ἐφαμάω (PR #28); and **`data/plates/`**
(five JSONs). The plates were swept into the August 19 deploy from the shared
`build/dist`; main's code never reads them, and they carry draft apparatus, so
they came off. Commit: 4,856 files (48 added, 32 deleted).

Live-verified after Pages built `1c7bdc67a`: home, `/iliad/book/1/`,
`/lemma/menis/` and `/search/` 200; `/lemma/chao/` 404; the live `index.html`
is byte-identical to the build's.

Not shipped: the 29 lexicon commits on `claude/integration-2026-09-01` (Cunliffe
parse fixes, LSJ short definitions, Morpheus re-ranking, more ghost lemmata) —
now PR #37, reviewed by Grok with fixes at `cd13c0ba3`. They are pipeline
changes, so the next deploy needs a full `build:public`.

## Deploy — 2026-08-19: the LSJ sense hierarchy, and one quotation per line

gh-pages `350799e11` → `7e29263` (source: main `3eee452d6`, PR #22). App-only
build, Node 22. Ported from aristotle-reader, which shipped the same work
earlier the same night.

LSJ divides a word's senses A → I → 1 → a, and that division is the argument of
the entry. The sanitizer dropped every sense wrapper, so the stylesheet's
`.lsj-sense` rules matched nothing: **4,708 entries** read as one wall of prose.
Restoring the wrappers is not enough on its own — depth is stored absolutely and
an entry need not start at level 1, so **299 entries** had their real sections
drawn as sub-senses and **937** more sat a step too deep, skipping a rank.
`renderLsjEntry` (now `shared/lib/html.ts`, re-exported by `app/src/lib/html.ts`
**by relative path** — the `@shared` alias is configured for the Astro build only
and breaks under vitest and plain Node) stamps `data-depth`, the ranks THAT entry
uses compressed onto 1..n. `data-level` stays in the markup, so anything keyed on
it keeps working. Quotations take one line each; the break goes BEFORE the
citation so LSJ's own semicolon stays at the end of the line it closes. A
contents list is published for **915 entries**, only where it is a real division.

**The LSJ tab of the lexicon panel was injecting shard HTML RAW, with no
sanitizer at all** — it goes through the shared renderer now. **The Cunliffe tab
is a different dictionary and is deliberately untouched.**

⚠️ **Deployed from `origin/main`, NOT from `claude/build`.** `claude/build`
carries **154 commits that have never shipped** (maps, panorama, plates,
research). The LSJ work was written there first and had to be rebased onto
`origin/main` before deploying, or all of it would have gone live under cover of
a dictionary fix. What shipped beyond the previous deploy is PRs #20/#21 — the
sigla-token fixes, merged to main and not previously deployed — plus this. **Any
future deploy from this repo must check the same thing.**

Accessibility: sense numbers inherit the entry size (never shrunk), the deepest
numbers clear 4.5:1 on both grounds in both themes, and on a phone in landscape
the contents list is capped and scrolls inside itself rather than filling the
screen.

Tests shared 808 / app 2 (on the deployed commit; the `claude/build` base
reports 1,087 / 17 because of its unshipped features). Deploy diff 4,778 files,
9 bundle rehashes, **0 dangling references** (checked against a positive control
— a bare `grep --include` under zsh fails to glob and reports a clean 0 without
ever running); the gh-pages `.gitignore` is preserved through the rsync.
Live-verified: `/homer-reader/lemma/an/` renders 56 senses across four depths
with a contents list; home and search 200.

Reviewed by Sol across all three sibling ports: LSJ logic byte-identical to
aristotle's by SHA-256, real-data probes zero on every failure mode. Its one real
finding — the homonym separator (`.lsj-entry + .lsj-entry`) dropped because the
stylesheet block was extracted one rule too low — was fixed before the deploy.


## Build progress (2026-07-17)

- **Gate 0 PASSED**: docs/PHASE0-FINDINGS.md. Greek source = Perseus
  perseus-grc2 both poems (TLG texts are Allen **1931** and von der Mühll
  **1962** — in-copyright editions; Perseus fallback applied per the written
  degrade rule). Cunliffe included at launch incl. the 1931 proper-names
  volume (John's call, 2026-07-17).
- **Gate 1 PASSED**: fork bootstrapped; verse-line scheme live (dual TS/Python);
  full pipeline (stages 1–7) runs for both epics; dev server serves Il. 1
  (611 lines, n=1..611) and Od. 9 with tokenized Greek + verse layout.
  Tests: shared 218/218, app 2/2, pipeline pytest 125 pass.
- **Gate 2 PASSED** (2026-07-17, checked in main loop): preflight 0 errors;
  Od. 9.105–115 verified — Greek + Murray/Butler blocks aligned at tick 105,
  Pope standalone per degrade rule. All three translations emitted for all
  48 books. Cunliffe pane live (LSJ/Cunliffe/Logeion tabs). Corpus-wide
  gates PASS (LSJ 13,472 keys; Cunliffe 11,003 keys). Autenrieth =
  fast-follow (YELLOW).
- **Phase 3 begun**: design locked (Chart-Room base × Aegean palette,
  docs/DESIGN.md); lookup UX = docked sidebar desktop / popup mobile,
  EXPAND control, no new tabs except Logeion.
- **Gate 3 PASSED** (2026-07-17, checked in main loop): axe 0
  serious/critical both themes (/ and book page); AA both themes;
  Lighthouse /iliad/book/1/ mobile 90 (median of 3, stable), desktop
  100, CLS 0.000. Two Opus perf lanes: delegated token events (~7000
  per-token listeners -> 1 handler; longest task 1250ms -> 75ms) then
  island-prop stripping with DOM token reconstruction (book-1 HTML
  gzip 216KB -> 138KB). Reading Mode, scene chips + draft badges,
  lexicon, deep links, translation switch, compare all verified on the
  built site. Remaining Phase-3-adjacent work tracked separately:
  homepage implementation (Wine-dark token swap), in-book nav (mocks
  with John).

- **Iliad re-based onto TLG Allen 1931** (2026-07-17, John's call +
  Allen-supplement ruling): line-set identity all 24 books, totals
  unchanged (15,687), Murray ticks byte-identical, preflight 0 errors.
  bracketed flag now live: 528 lines (524 Allen obeloi + Il. 8.548/
  550-552 supplied from the vulgate). Stage4 unparsed 0.075% (was
  0.04%). 8,648 Greek lines differ from the Perseus text (Allen
  orthography + genuine variants). PENDING before deploy: attribution
  page + works.ts still credit Monro-Allen/Perseus for the Iliad
  (queued behind the hydration-diagnosis lane).

- **Gate 4 PASSED** (2026-07-17, checked in main loop): 48/48 books
  carry scenes; maps render certainty tiers + legend; epithet and
  repetition stages green (29 tests); 2 crossBook speech spans, both
  flagged, rendered degraded. The gate CAUGHT a real regression: a
  stage-1..7 re-run (lemma fix lane) re-emitted all books WITHOUT
  re-running the apparatus merge, silently wiping scenes corpus-wide;
  restored by re-running the apparatus stage for both works and
  rebuilding. Preflight did not catch scene-less emits — hardening
  queued for Phase 6.

- **Gate 5 PASSED** (2026-07-17, checked in main loop): SSR text
  visible with JS disabled (611 Greek lines in static book-1 HTML;
  funnel/SEO pages full-content, per-lane JS-off Playwright);
  /start + About + 5 SEO landers live in dist; sitemap valid XML,
  4,703 urls incl. the new routes; robots gated on real domain (no
  placeholder origins). Search filters shipped (work/book/speaker/
  speeches-only) — including a pre-existing silent search-grouping
  bug fixed (empty chapters.json for verse-line works). Remaining
  Phase-5-adjacent: formula glosses (Opus drafting; Grok translation
  gate + UI wiring to follow).

## Corpus facts

- Line totals (verbatim from Perseus grc2, independently re-derived): Iliad
  15,687; Odyssey 12,107.
- Vulgate numbering gaps (recorded as expected_line_gaps in manifests, all
  verified against raw TEI): Il. 9.458–461, Il. 11.543, Il. 14.269,
  Od. 10.456, Od. 16.101, Od. 23.49. Doc-order glitches sorted by n:
  Od. 3.304/305, Od. 14.63/64.
- **Morpheus unparsed-token rate** (stage 4, greek-analyses.txt scan):
  Iliad 0.04% (99.96% matched), Odyssey 0.13% (99.87% matched). Phase 0
  sample estimate was 0.33% on Il. 1. Homeric lookup-variants not needed
  (threshold was 8%).
- LSJ entries kept: Iliad 7,155; Odyssey 6,332.

## Model roster notes

- Grok-4.5 restored 2026-07-17 (free trial, ~85% balance; off probation —
  full implementer). Implemented the stage-1 Perseus reader + pipeline run;
  gap list independently confirmed by the orchestrator before commit.

## Known issues / open items

- `bracketed` line flag renders but no data populates it yet (neither Perseus
  nor TLG export carries modern athetesis brackets; TLG's Alexandrian sigla are
  Iliad-only and were left behind with the TLG source). Fast-follow candidate.
- Homepage copy still carries Plato branding (rebrand pass due in Phase 3).
- app vitest.config.ts has a pre-existing vite/vitest Plugin type mismatch
  (does not affect runs).

## Verification gates run

- **Murray/Butler alignment (Grok-4.5 content gate): PASS-WITH-ISSUES.**
  144 tick samples across all 48 books: 0 WRONG, 1 off-by-one-block; all 4
  documented anomaly resolutions and all 6 vulgate-gap boundaries verified
  honest against raw TEI; footnote markers 336/336 consistent. Defects found:
  B1 MAJOR (Butler terminal empty tick window in 34 books), M1 (~38 glued
  word pairs at milestone strips), M2/M5 minor — fix agent dispatched
  (in progress).
- **Odyssey scenes apparatus (Grok-4.5 content gate): PASS-WITH-FIXES**,
  fixes applied (Od.1 ὀτρύνομεν cohortative, Od.7 span, 5 minors) and
  merged to apparatus/scenes/odyssey.json.
- **Iliad scenes apparatus (Grok-4.5 content gate): FAIL** (2026-07-17).
  Concentrated defects: Bk 16 (Patroclus death sequence scenes shifted/
  misattributed), Bk 17 (scene [11] credits Automedon with Aretus — the
  kill is Menelaus→Podes), Bk 6 (Hector–Andromache farewell climax
  swapped across scenes 13–15); plus Bk 1 [3] nine-days boundary, Bk 12
  [6] boundary, Bk 23 [4] location, and a day-calendar ruling (divine
  scenes synchronized with battle action take the battle day; null only
  for proems/elisions/unpinned spans). Evidence: scratchpad
  scenes-verify/findings.md. Sonnet fix lane dispatched; Grok re-verifies
  Bks 6/16/17 before the gate flips.
- **characters.json + places.json (Grok-4.5 content gate): PASS** after
  one fix cycle (2026-07-17). First pass: places PASS-WITH-FIXES (3 tier
  corrections incl. Ithaca certain->traditional, Same unfused from the
  Cephallenian ethnonym), characters FAIL (Hesione presented as Homeric;
  7 majors incl. a note contradicting Od. 4.518; 5 epithet minors). All
  fixed with corpus evidence; nonHomeric genealogy-flag convention added
  to the schema; targeted Grok re-check confirms every item. Note: the
  fixer overturned one gate claim with evidence (Aeacus's Zeus paternity
  is Homeric, Il. 21.189) and Grok independently confirmed.
- **Catalogue of Ships (Grok-4.5 content gate): PASS-WITH-FIXES ->
  fixed** (2026-07-17). All 29 Achaean ship counts verified against
  Greek numerals (fleet total 1,186 = traditional count); spans tile
  exactly; leader traps (Phocians, two Ajaxes, Protesilaus/Philoctetes
  replacements) all correct; 60-toponym stratified sample + full
  237-entry scan: 0 false citations; 8 homonym pairs genuine. Fixes
  applied in main loop: pelion +Il.2.757, peneius-river +2.753/757
  mentions (Greek-verified). Trojans contingent keeps places:["troy"]
  as muster-point per schema (2.816 has ethnic Τρωσί, and places.json
  troy claims no Il.2 mention — nothing false to fix).
- **Loeb real-notes extraction (two-cycle cross-model loop): high band
  SHIPPABLE** (2026-07-17). Grok extracted from first-printing scans
  (texts verified genuine, PD evidence recorded); Codex audit FAILED
  attachment v1 (14%/50%/89% wrong-locus by band); Sonnet re-attached
  deterministically (page running-heads + dual-page pairing); Grok
  audit v2: high 0/22 wrong-locus, medium 33%, low 90%. DECISION:
  ship confidence:high only (~187 notes) + internal-line-ref distance
  post-filter + drop pure app-crit strings; medium/low/null retained
  in sources for human review. Integration lane dispatched.
- **Formula glosses (Grok translation gate, two cycles): PASS**
  (2026-07-17). Opus drafted 1,152 glosses (compositional engine,
  consistency by construction); gate v1 PASS-WITH-FIXES (postpositive
  particle order ~50, mechanical doubles, long-tail case/apposition
  errors, 2 consistency divergences); Sonnet fixed 104 values (engine-
  level where systematic); gate v2: 30/30 fixed confirmed, 0 new
  errors, cores byte-identical, Ἆρες Ἆρες epanalepsis preserved; 5
  optional residuals polished by orchestrator. English glosses live
  under the Greek on /formulas/{iliad,odyssey}/ (draft-badged).
- **Iliad scenes apparatus re-gate: PASS** (2026-07-17). Sonnet fix pass
  corrected all blockers plus wider unsampled cascade members in Bks
  16/17 (Greek-cited); Grok exhaustive re-verify of Bks 6/16/17 (51
  scenes, every scene) found 2 residual defects (16[4] stale Bk-17
  duplicate; 17[8] "fights on"), orchestrator-fixed with line evidence,
  Grok re-checked both: OK. Tiling/lineation confirmed untouched
  throughout. Both epics' scenes now verified (790 scenes total).

## Trademark decision (2026-07-17)

Research (Sonnet, sourced; not legal advice): "Landmark" is a live series
brand of Penguin Random House/Pantheon (continuous use since 1996; Random
House "Landmark Books" lineage since 1950). Masthead use = medium-high risk;
descriptive attributed prose = low (nominative fair use); structural
inspiration = none. **Applied: "Digital Landmark Edition" removed from all
user-facing chrome** (replaced with "The Iliad & Odyssey · Greek and
English"); the word appears publicly only in attributed About-page prose
("in the tradition of Robert Strassler's Landmark editions"). USPTO
registration status could not be confirmed by automated search (tools
blocked) — if certainty is wanted pre-launch, a human clearance search is
the step. "Digital Landmark Homer" remains internal-docs-only vocabulary.

## John's decisions (2026-07-17, review-queue round 1)

1. **Iliad Greek re-bases to TLG Allen 1931** ("Allen ships") — John
   accepts the ~6-months-to-PD copyright posture; not launch-gating.
   Odyssey STAYS Perseus (TLG's Odyssey is von der Muehll 1962, in
   copyright for decades; the OCT Odyssey is not in TLG). Re-base lane
   dispatched with a hard line-set-identity gate before anything else.
2. Odyssey credit wording: draft shown to John (pending his edit).
1a. **Il. 8.548/550-552 ruling (John, 2026-07-17): Allen + supplement.**
   Allen 1931 omits the four "gods hated sacred Ilios" lines that the
   Perseus/OCT vulgate prints. Decision: ship Allen's text with the four
   lines supplied from the vulgate, rendered bracketed/athetized with
   recorded provenance — every vulgate line number stays citable; corpus
   total stays 15,687. Gate A also inventoried Allen's Alexandrian
   sigla (1,789 diplai / 411 obeloi / 290 dotted diplai / 69 asterisks);
   obelos maps to the bracketed flag, other sigla preserved as data only.

3. Pope: keep "alignment approximate" (drift is Pope's uneven couplet
   expansion, not an edition mismatch — not cheaply fixable).
4. Murray footnotes: REAL Loeb notes wanted — acquisition/extraction
   lane queued (PD Loeb scans -> note text -> join to markers).
5. Autenrieth: one-liner re-sent to John for an unconstrained network.
6. Catalogue coords + omitted Pleiades URIs: accepted for now,
   revisit during QA (Phase 6 item).
7. Contested-identification recordings (Oechalia single entry, Zeleia
   included): accepted as recorded.
8. Troop-total extrapolation: omitted from site data AND About;
   instead add a courtesy "see also" link to Mollick's
   catalogue-of-ships.netlify.app visualization (maps page).
9. Nav: wire in the Cmd/Ctrl-K "Go to..." palette (Treatment 3) in
   addition to the scene rail; book-grid stepper stays shelved.

## John's review queue (accumulating; final list at handoff)

0a. NEW: Apologoi nested-speech rendering — level-1 speeches recorded
   under a different book than their crossBook frame (most of Od. 10,
   all of Od. 12, pre-336 Nekyia) currently render as flagged markers,
   not rails (~40% of Odyssey level-1s). Extending containment across
   the two known frames would rail them; needs your call on whether
   that inference is philologically acceptable.
0. NEW: Il. 8.538-541 — TLG carries a bare Beta Code %11 bullet inside
   the line text (not the usual sigla markup) at a known Aristarchan
   athetesis locus. Currently preserved as data, NOT bracketed (obelos-
   only rule). Call: should 8.538-541 render athetized?

1. Greek-source copyright call: confirm Perseus fallback (Allen 1931 enters US
   PD in 2027 — optional future re-basing to the TLG text).
2. Odyssey Greek is the 1919 Loeb text, not the OCT — edition credits must say
   so (About page wording).
3. Autenrieth vs Cunliffe as the launch second-lexicon pane (data reality
   favors Cunliffe; PROMPT.md named Autenrieth). Cunliffe pane in build;
   Autenrieth fast-follow (partial scrape + RESUME.md in sources/autenrieth/;
   bulk download needs an unconstrained network — one-liner curl in the
   conversation log).
4. **Pope alignment verdict** (PROMPT queue item): shipped STANDALONE
   (book-level anchors only) per the written degrade rule — proportional
   anchoring drifted ~15% (~77 lines) on Il. 6 Hector/Andromache. Picker
   label says "alignment approximate"; confirm wording or change to
   "unaligned".
5. Murray's Loeb footnotes are bare citation numbers (no annotation prose
   survives in Perseus's TEI) — popup shows the number verbatim. Decide:
   drop the markers at launch, or fast-follow real Loeb notes from another
   PD source.

## Overnight build ledger (2026-07-17 night — John authorized autonomous build)

Standing order + held-decision queue: docs/OVERNIGHT.md. Landed tonight,
each commit pushed on landing (newest last):

- 201b19f Wanderings **Story mode** — 17 stations in Odysseus's telling
  order, route-as-hero, "Beyond the map's edge" strip (Cimmerians,
  Ogygia), Planctae excluded (never visited). Toggle persists (?story=1).
- 4ebd8fe **Genealogies drawn as real trees** (punch #3) — labels at
  node coordinates, 50 labels/43 connectors; list is now the AT/mobile
  fallback. (Grok implementation, independently verified.)
- 6060c87 **Hexameter scansion stage** — whole-corpus computed scansion
  with honest residue (79% high-confidence; ambiguous/unresolved marked,
  never faked). Found a real corpus quirk: Perseus Odyssey elision is
  U+02BC (phantom-consonant bug fixed; unresolved 23%→3%).
- 51c333b **/places/ gazetteer** — 274 places, certainty tiers, tradition
  lines, Pleiades links, 336 anchor citations deep-linking the reader
  (spot-verified: Abydos lands on the line naming Abydos). (Codex
  implementation + Sonnet taste pass.)
- af03e2f **ἐπ' αἶαν fixed** — epithet entity matching is lemma-aware;
  the 'earth' formulas are out of both Ajaxes (Iliad 877→873, Odyssey
  405→404, same-class corrections only).
- 2917a86 **Per-book vocabulary stage** — top-25 words per book,
  mechanical stoplist (corpus top-100) + proper-name exclusion, Morpheus
  one-line glosses (96.5%/97.7% coverage). Il. 1 surfaces γέρας.
- b4fc237 **/characters/ network** — kinship + speech edges from our
  data, seeded deterministic layout, SSR SVG; 96/100 linked figures
  shown, isolates + all exclusion counts stated on the page.
- 12d6d17 **Design Wave A** — Reading-Mode scene chips fixed (two-layer
  root cause), Wine-dark Homer OG cards replace the Plato ones,
  accent-color token on native controls, compact maps draft badge,
  Homeric search placeholders.

Also: Chamberlain audio recon complete — CC BY confirmed (3.0/4.0 split
per item), NO per-line timing exists anywhere in his corpus → shipping
"hear this passage" at his real chunk granularity, hotlinked from
archive.org (his own pattern); decision detail in docs/OVERNIGHT.md §8.

Superseded queue items above: #1 (Allen re-base LANDED, John's call
2026-07-17) and #5 (real Loeb notes SHIPPED, high-confidence band).

In flight at ledger-write time: vocabulary UI pages, audio manifest,
meter overlay in the reader; then Wave B design cohesion, audio player,
Phase 6 QA + Sol adversarial review + FINAL GATE.

## FINAL GATE — Od. 9.366 (Οὖτις) — PASS (2026-07-18 ~00:20, orchestrator-run, main loop)

Run against the production dist build (fresh, post-QA-fixes HEAD).
1. Jump box: palette resolves 9.366 → lands on ?loc=9.366. PASS
2. Deep link: line 366 scrolled + highlighted (Οὖτις ἐμοί γ' ὄνομα). PASS
3. Parse: Οὖτις → 'no one', masc nom sg; LSJ·Cunliffe·Logeion tabs. PASS
4. Translations: Murray (default) · Butler · Pope ('alignment
   approximate' wording as approved). PASS
5. Wanderings pin: Land of the Cyclopes, certainty traditional, deep
   link → Od. 9.106; Story mode station 6. PASS
6. Nested speech: Odysseus → Polyphemus rail wraps 364–366 inside the
   Apologoi; Polyphemus's replies railed around it. PASS
7. Scene summary: SCENES drawer draft-badged; active scene 345–374
   ('…gives his name as Noman'), scroll-tracked. PASS
Screenshots: session design board, final-gate/.

Gate-walk defects found (fix lane dispatched same hour): palette
rejects the work-prefixed form ('Od. 9.366') its placeholder
advertises; /maps/?map= param not applied on cold load; docked
lexicon intercepts clicks into the settings sidebar when both open.

## Adversarial review + QA sweep (Sol + metrics, 2026-07-18) — all
findings fixed or held

Fixed same night: check-links loc grammar (5,271 false failures —
links were fine, gate now 0 broken); Iliad credit misstatement
('Perseus, CC BY-SA' → 'Allen 1931 (licensed TLG export)'); 6
formula displays missing glosses (Opus, cited); vocab lemma links
(476/471→592/594 of 600, 0 dead); mobile reader toggle names (axe
critical → 0); cluster-badge keyboard access; FormulaLedger empty
gloss node; BASE fork drift.
Sol found NOTHING in: places citations (336/336 resolve), vulgate
exception handling, audio license labels, JSON-LD safety, XSS/regex
injection surface, forbidden-translation scan.
Metrics: Lighthouse home 97/100 mobile/desktop; new pages 97–100;
CLS = 0 everywhere (payload-strip promise holds); axe 0 violations
desktop+mobile after fixes; console clean.
HELD for John (docs/OVERNIGHT.md queue): reader book pages are
0.7–1.8MB SSR HTML (Lighthouse mobile 53–56 measured UNGZIPPED
locally; GH Pages gzip → ~150–250KB wire; cutting the duplicate
Reading-Mode English flow would save ~25% but trades against
SSR-complete deep links) — decision, not defect. Maps mobile 79.
WCAG 2.2 target-size on places/characters (2.2 is beyond the AA
commitment; noted).

## Day-2 ledger (2026-07-18, John-directed session — through compact point)

Morning text/nav round (all landed): Murray space-loss fixed at source
+ corpus re-emit; footnotes now 158 real markers, 0 empty; TOC books
are links; scene-paged Reading Mode (?scene=N, ?loc lands in-scene);
stacked Both view on phones; meter wraps (works all widths); one-row
mobile header; cartouche border fix; mobile genealogies = indented
descent charts (Astro scoping bug fixed); formula noise purged (71
demoted, 'If Achilles' class); Apologoi 'Day 34 · telling' cue + Od.
10/12 frame markers.

Sourced-scholarship apparatus (new standing policy in CLAUDE.md;
Chicago/hyperlink citations): chronology research both epics
(docs/research/); Iliad calendar recalibrated to traditional ~51 days
(Book 24 was miscounting via the nested nine-day quarrel);
/timeline/ page — day strips w/ hatched compressed spans, Day-34
telling inset, voyage strip Troy→Ithaca (all durations verified on
their Greek lines; stated spans sum ~8.3yr vs the asserted twentieth
year; two ref corrections incl. journeys' six-days ἑξῆμαρ fix);
apparatus/bibliography.json (21 entries).

Journeys: apparatus/journeys.json (4 nostoi, 37 legs, Grok-gated
PASS-WITH-FIXES — the Pharos→Sparta citation defect confirmed and
fixed by splitting per 4.581-586); 5 new places; Journeys map tab
(curved arcs, CVD-safe color+dash, honest gap stubs, Ithaca arrival;
Odysseus tail added to Wanderings). Wanderings audit: 32 stations
verified; Ogygia rival tradition → John's queue.

Context panel (John's picks: B plates / A rail-toggle / C sheet):
scenemap SVG foundation (Natural Earth PD, 34.7KB, 27 tests);
Variant B figure plates LIVE in Reading Mode (honest place resolver —
no invented plate titles; Scholar loads zero bytes of it). A-rail +
C-sheet queued. Art survey done (Flaxman = our Doré; licensing
verdicts in docs/research/art-illustrations.md) — mockup-gated.

Also: Οὖτις 404. IN FLIGHT at compact: map timelines + animated
step-by-step playthrough lane. QUEUED: A-rail, C-sheet, full rebuild +
fresh preview + screenshot sweep. John's open queue: Ogygia tier,
domain, PR/main, deploy, Wilson jokes stay off-site.

## Day-2 ledger, afternoon (2026-07-18, post-compact through preview restart)

Usage rebalance in force (John): implementation to Codex/Grok, Claude for
verification + philology. Commits this block, all pushed:

- a467021 places: Pylos (Strabo 8.3.7 three-Pylos dispute) + Scheria
  (Thuc. 1.25.4 reworded to the Corcyraeans' own boast) — first per-place
  `sources` citation arrays. Grok-implemented, orchestrator-verified.
- 41f3966 maps: duration chips (Greek-cited, chip table verified against
  raw lines) + Story-mode animated playthrough (play/pause/step, reduced-
  motion honest, unlocatable legs stay stubs). Sonnet lane; Grok gate
  caught a rough-for-smooth breathing on ὀγδοάτῳ pre-commit.
- f3a579c reader: Chart Room rail (Scholar desktop, toggled, persisted) +
  mobile scene-context bottom sheet (both views; B-plate map yields on
  mobile). Codex-implemented; Sonnet verify: 484/484, a11y, lazy-load
  honesty (gazetteer fetched only on first panel open).
- e749ab5 reader: scene-tracking arms from Chart Room; conditional
  aria-controls (verification nits).
- 99e685a scene-place: THE BIG ONE. Grok audit proved the mention-based
  resolver wrong for 385/592 resolutions (speech hijack: Phthia for the
  Il. 1 assembly, Thymbra for all of Il. 10, Lotus-eaters for all of
  Od. 23). Rewritten around the scenes' authored location prose (94-entry
  curated dictionary, book-scoped + line-spanned rules with explicit-null
  verdicts), journey-leg fallback, Olympus guard, no establishing
  fallback. Independent Grok re-audit: 733/790 resolved, 0 confidently
  wrong, 57 honest nulls; its one finding (post-Thrinacia wreck pinned to
  Sirens) fixed + regression-tested. 492/492.

build:public gate: PASS (4713 pages, 221,467 links, 0 broken;
48/48 books carry apparatus.scenes). Preview restarted: 192.168.1.90:8090.

Queued, non-blocking: Olympus gazetteer entry (37 divine scenes now
honest-null, would gain a pin); panel full-mock fidelity build-out
(place-name headline, citation line, cast chips) — John's call; art
vendoring pending John's B-plates render verdict.

## Day-2 ledger, phone-review fix round (2026-07-18, ~13:00-14:00)

John's live phone review found six defects; all fixed, committed,
pushed, rebuilt, and re-verified the same hour:

- f834559 hero: horizon SVG hidden on the stacked mobile layout
  (preserveAspectRatio stretch artifact).
- fc315c1 reader: scene prose merged across alignment-chunk seams
  ("native land" mid-sentence fracture; Codex, failing-first repro).
- 9236e17 maps: numbered gap badges for unlocatable stations (silent
  9→11 jump; Nekyia #10 + Ogygia #15 now dashed-diamond badges with
  honesty popups; partition test 1-17).
- 41ba38c reader: speech-snap alignment (Il. 1.25/26 seed; 570 seams
  auto-fixed corpus-wide, audit in scratchpad), iOS sheet teleport to
  body (display:contents WebKit hazard; device confirmation pending),
  sheet scene-tracking arming.

build:public gate: PASS again (4713 pages, 0 broken, 48/48 scenes).
Preview refreshed. Open judgment calls for John: snap window 2 vs 1
(4/10 sampled 2-line snaps are partial fixes, none wrong-direction);
speeches-toggle dependency of the snap (pipeline precompute queued).

## Day-2 ledger, afternoon feature batch (2026-07-18, ~14:00-15:00)

Four John-directed features, Codex-implemented, orchestrator-reviewed:
- 2dab236 Catalogue of Ships section explorer (wide Troy-free framing,
  direct per-section city-pin swapping, unlocatable towns disclosed)
- 6e8bf65 contents rail book arguments (single Draft badge)
- 3191d11 scenemap land/sea tokens + 0.006-tolerance coastline (38.4KB;
  global.css drift logged); verified both themes post-build
- 2ff47a7 landing cards: line counts + arguments replace "0 chapters"
Plus 95a37f4 CLAUDE.md: Codex model-flag rejection gotcha (account
default model at --effort high is what actually runs).

build:public: PASS (4713 pages, 0 broken, 48/48 scenes). Preview
refreshed. Pending from John: iOS sheet pin confirmation on device;
snap-window and speeches-toggle judgment calls; render verdicts.

## Day-2 ledger, evening block (2026-07-18, John's live desktop review round)

John reviewed live and directed; every item landed same-session:
- bfa4d1a hero 50/50 + equal titles; 817af30 nav (12 sections,
  aria-current, Timeline discoverable) + hero moonlight seam mask
- 2788544 one-line desktop reader header, Contents/Scenes in nav rail
- 0f46062 Olympus gazetteer (verified refs; 37 divine scenes pin)
- 10ffe4f story-mode overhaul (zoom-banded labels, bottom-right dock
  card, badge-anchored uncertain legs through Nekyia/Ogygia) + Troad/
  Greece tab explainers
- aba6898 sentence-snapped scene pages (discovered + fixed boundary-
  chunk DUPLICATION; lossless partition invariant tested), honest
  Pope book-level notice (data: exactly 1 anchor/book, all 48),
  cartouche gap 52->24px
- 5ba7978 Sol adversarial fixes: speech-snap decoupled from the
  Speeches toggle (major), compare loading/error states, sheet
  aria-hidden+inert, CAWM/Natural Earth attribution

Sol whole-site review: 1 major + 3 minor, all fixed same-day;
verified-clean: footnote seams, XSS/regex, AA contrast, vulgate
integrity, honesty rules, payloads. Art: Flaxman greenlit; recolor
PoC + margin-panel/identity mocks delivered (scratchpad, mockup-gated);
Ogilby researched (verdict: highlights register, IA microfilm baseline).

FINAL GATE: build:public PASS - 4713 pages, 314,575 links, 0 broken,
48/48 scenes, Olympus in data root. Preview: 192.168.1.90:8090.
HEAD this block: 5ba7978 + this ledger commit; all pushed.

Awaiting John: Flaxman mock verdicts (A/B/C), Ogilby register decision,
"FOR GREECE MAP" note (cut off), iPhone sheet-pin confirmation,
domain/PR/deploy (standing).

## LAUNCH — 2026-07-18, evening (Day 2)

**LIVE: https://johnhboyer-sys.github.io/**

John: "Let's launch tonight." Sequence executed per docs/
LAUNCH-CHECKLIST.md: final build:public gate on the launch tree
(4,713 pages, 314,575 links, 0 broken, 48/48 scenes, canonicals/
sitemap on the live origin) -> PR #1 merged (John's order; 159
commits, claude/build -> main @ 7787ab0) -> repo renamed
johnhboyer-sys.github.io -> flipped public (John, via phone, after a
sign-in odyssey worthy of the subject matter) -> gh-pages orphan
published from the gated dist (+.nojekyll) -> Pages enabled
(gh-pages/root, HTTPS enforced) -> live at attempt 3 of polling.
Post-deploy live sweep: home, readers, maps, timeline, sitemap, data
root, and the Outis 404 all verified on the live URL.

URL decision: github.io user site tonight; custom domain may layer
later (config/site + CNAME + DNS, no rebuild of substance).
In flight at launch: Flaxman asset factory (art ships as the first
post-launch update on John's render verdict - his standing order:
"Then give me art").

## Post-launch repo split (2026-07-18, late)

John's call: source back under its own name. `homer-reader` (private)
recreated with full history — canonical source, remote `origin`. The
public `johnhboyer-sys.github.io` repo stripped to a stub README +
`gh-pages` (the served site) only — remote `deploy`. Site verified
live throughout.

## ART LIVE — 2026-07-18, night (second deploy)

John: "Then give me art." Shipped: 48/48 Flaxman book plates in the
reader cartouches (ink-masked, --flaxman-ink, ink A dark), distinct
hero motifs (Thetis / Sirens) behind the English-first titles, and the
og-default.png social card (Sirens on hero navy, polytonic epigraph).
Deployed to homer-reader gh-pages @ source 3d26b81e; verified live
(plate assets 200, plate markup in served HTML, og 200). Known
pre-existing headless-only cosmetic (cartouche meta clip) filed.

## POPE SCENE ALIGNMENT LIVE — 2026-07-21 (fourth deploy)

Ledger note: the third deploy (John, 2026-07-21 midday, gh-pages
aa1d70b0) shipped the merged post-launch PRs #2–#6 — palette temper,
scene-paging fixes (Murray+Butler corpus-verified), omega favicon,
John's boundary overrides — and predates this entry; recorded here
retroactively.

This deploy: Pope pages by scene. 742 curated scene-boundary anchors
(388 Il. + 354 Od.), AI-drafted per book, Grok-verified anchor-by-anchor
(19 boundary corrections), 2 boundaries Opus-adjudicated from the Greek;
stage1_pope resolver with hard-fail validation; preflight validates
third ticks + pope floors; corpus audit 144 books (documented
pope-specific ownership floor 0.565, binary gates all zero); Reader
curated-tick snap-skip + discreet approximate-alignment note; Codex
adversarial review (4 P1s fixed). PR #7 merged by John (ee3a6b5a).

Gate: pytest 364 · shared vitest 678 · app vitest · build:public
preflight 0 errors · 4,713 pages, 0/314,575 broken links · browser
smoke both themes. Deployed gh-pages 94db410c → origin (public
homer-reader repo serves /homer-reader/; the `deploy` remote
johnhboyer-sys.github.io serves only the root redirect). Live verified:
new Reader bundle 200 + served, notice string present, Il. 1 / Od. 9
200. John spot-checking post-deploy.

## LSJ GLOSS REPAIR LIVE — 2026-07-27 (fifth deploy)

PR #10 merged by John (a76e8e39) — the post-launch umbrella, 51 commits.
Lexicon work is what reaches the reader here.

The repair: Diogenes' greek-analyses.txt field 3 keeps only the FIRST
italic run of LSJ sense A, so word popups shipped truncated glosses.
Stage 5 now derives the whole leading italic run into
build/stage5/short_defs.json; stage 7's resolve_parses extends a gloss
only when the derived def starts with it on a word boundary. ~792 of
9,948 distinct lemma/gloss pairs repaired (8.0%) — ei)=mi "come" ->
"come or go", mh=lon "sheep" -> "sheep or goat".

Ordering correction, and it matters: the merge must run AFTER
filter_parses, which identifies junk readings by gloss-duplication on
RAW Morpheus glosses. The FOURTH deploy (source 6da11c3e) shipped the
repair WITHOUT this fix, so junk readings survived into primary
analyses and four spurious lemma pages were live. Corrected here: 7
lemma slugs move (charizomai->charizo, endyno->endyo, dyo-3 added;
epasso and sidereios were spurious and now 404). Anyone holding those
four URLs gets a 404 — the correct outcome, they were wrong pages.

Homonym guards (739b6cefc): merge_short_def refuses to extend when two
candidate LSJ entries disagree (was picking by list position), and
treats a candidate whose def EQUALS the gloss as proof Morpheus was
never truncated. The second fixes a wrong gloss that was live —
malo/s "white" was showing ma/los's "white-tailed". Extensions 792 ->
791; that single loss is the error itself. Zero correct extensions lost.
The ordering defect itself was confirmed UNREACHABLE on current data by
two independent counts, each reusing the real merge_short_def.

Gate: pytest 385 · build:public preflight ok · LSJ + Cunliffe keys all
resolve · 4,713 pages · 0/313,600 broken links, 148,627 anchors ·
48/48 books with scenes (790) · glosses spot-verified in emitted data.
Deployed gh-pages 41eb8385b -> origin. Live verified: Pages build
"built", / and Il. 1 and Od. 9 all 200, /lemma/charizo/ 200,
/lemma/charizomai/ and /lemma/epasso/ 404, "white-tailed" absent.

Known gap, not shipped: the popup renders one card per READING, but a
single reading carrying several LSJ homonym keys shows only the first
(LexiconPanel.svelte:134 reads a.lsj[0]). o(/s1/o(/s2 collapse into one
box. Splitting those into separate cards needs both a data and a
rendering change, and may retire the ambiguity guard above. Scoped,
not started.

## ADVERSARIAL REVIEW FIXES LIVE — 2026-07-27 (sixth deploy)

PR #12 merged by John (8928821d), 12 commits. A three-lane adversarial
review (reader/a11y, philology, engineering) plus follow-up verification
found four real defects; all four shipped fixed.

WRONG GREEK THAT WAS LIVE. Thirteen apparatus claims contradicted the
text while carrying status "reviewed": Polyphemus described as blinding
Odysseus's crew (reversed); Book 6's argument giving Hector the Glaucus
exchange that belongs to Diomedes; Penelope holding off the suitors
"twenty years" when Antinous dates them to the third going on fourth
(Od. 2.89-90); Leto gathering "her children's weapons" at Il. 21.505-511
when she gathers Artemis's bow at 21.502-504; Antilochus's self-sacrifice
cited to Od. 24.78-79, which mentions only his bones. Each corrected with
decisive Greek and audited by a second lane.

JUNK PRIMARY ANALYSES. Nothing in the pipeline ranked parses — Morpheus
emission order reached the reader. 9,175 token occurrences showed junk
first: ou) as "u", a)/n and ke as "he came", mh/ as "will", a)ndrw=n as
a)ndro/w "change into a man". Three ranking rules plus 28 curated
overrides. Zero previously-correct primaries changed; the 1,993 debatable
homonym keys deliberately untouched. Scope came from three independent
measurements (6,918 / 13,944 / 9,175) — the third reproduced the other
two and showed one missed morphological impossibilities while the other
counted debatable homonyms as defects.

Ten lemma pages now 404 — achaia, andris, androo, apeiroo, gynaikoo,
hoste-2, hyphe, katha, podoo, theao. They existed only because junk held
the primary slot. With the four from the fifth deploy, fourteen lemma
URLs have gone in one day, all correctly.

LEXICON. 159 glosses shipped literal <foreign> markup — from Diogenes'
source data, not from the LSJ repair as first assumed. Sanitized at
ingestion; extensions rose 791 -> 797 because the tags had been blocking
prefix matches. 736 empty glosses filled by following LSJ cross-
reference stubs one hop (du/w2 -> "two", pera/w2 -> "export for sale").
4,652 stay empty where no definition or clean pointer exists.

TWO GATES THAT COULD NOT FAIL. A build could silently delete six books of
curated scene apparatus and exit 0 — merge_staging accepted partial
coverage, run() overwrote the canonical file, preflight only checked what
remained. Now raises before the write; --allow-partial-apparatus is the
explicit opt-in. And every public build loaded the private manifest while
the private-content check short-circuited, because no <work>-public.yaml
exists; the check now asserts a positive public-domain allowlist and a
missing or empty allowlist is itself a failure.

Also live: a box per dictionary-level homonym in the word popup (PR #11),
1,462 analyses rendering as 3,061 cards over 890 token-keys.

Gate: pytest 403/404 (known xa/w gloss gap — its LSJ body is not a clean
cross-reference, so the code refuses to invent one; documented in PR #12)
· build:public preflight ok · LSJ + Cunliffe keys all resolve · 4,703
pages · 0/312,770 broken links, 148,137 anchors · 48/48 books with scenes
(790). Deployed gh-pages 9145cd016 -> origin. Live verified: Pages build
"built", / and Il. 1 and Od. 9 200, /lemma/aner/ 200, /lemma/androo/ and
/lemma/achaia/ 404, live data ou) -> "not" and a)ndrw=n -> a)nh/r "man".

LESSON. apparatus/scenes/<work>.json is DERIVED from apparatus/staging/.
Corrections written to it survive exactly until the next re-emit
regenerates the file. They belong in staging, which also subjects them to
schema validation — that caught a 16-word Book 6 argument against a
15-word cap that direct editing had waved through. The loose JSONs at
apparatus/ root (places.json, characters.json) are source, copied verbatim.

## SUPPORT FUNNEL LIVE — 2026-08-05 (seventh deploy)

PR #19 merged by John's order (be3d047c9): the donation funnel, end to
end, in one visual language. app/src/lib/support.ts now carries the live
Stripe Payment Link. og-support.png and og-default.png redrawn as the
black-figure galley — terracotta sail, bone linework, wave band, wine-dark
ground — matching the 1600px graphic John uploaded to the Stripe checkout
itself. Oars fully formed per John's review: shafts from under the hull,
blades in the water. SVG sources live in docs/ (og-support-card.html,
og-default-card.html, stripe-checkout-graphic.html); render via headless
Chrome (macOS system fonts: Big Caslon, Palatino, Iowan Old Style).

Deliberately narrow: cherry-picked support-funnel branch off main, so the
Chart Room and the unsigned citadel plate stayed on claude/build behind
John's sign-off gate. The deploy therefore also ships what main had
accumulated since the sixth deploy: advanced search (PR #13), cross-epic
phrases and dual-number search (PR #14), and the word-popup fixes (PRs
#17, #18). CORRECTION (same night): this entry first claimed the Troad
plates (PR #16) shipped here — false. PR #16 is still OPEN; the five
plates live only on claude/build. A stale session note ("PR #16 merged",
2026-07-29) propagated into the first draft of this entry.

Built in an isolated worktree (main + PR #19 only): own build/ (export
cache copied, 1.6M), venv symlinked read-only — the main checkout's
build/dist untouched with a second session active in it. Gate: pipeline
public build both works · preflight ok · LSJ + Cunliffe keys all resolve
· 4,705 pages · 0/331,431 broken links, 148,145 anchors. Deployed
gh-pages 350799e11 -> origin (source be3d047c9). Live verified: Pages
"built"; /, /support/, Il. 1, Od. 9 all 200; /support/ serves the live
payment link; both OG PNGs byte-identical to the reviewed renders.

Stripe-side, only John can fix: checkout header reads "Aristotle Reader"
(Settings -> Business -> Public business name) and the link description
is missing "is" ("The Homer Reader s free and open").
