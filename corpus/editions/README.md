# corpus/editions

Greek editions the reader offers beside the main text, as data the build
reads. The main text stays in `corpus/greek/`.

## murray-iliad.jsonl

A. T. Murray's Greek text of the *Iliad* (Loeb Classical Library, 1924–25),
recorded where it differs from the site's main text (Allen, 1931). One JSON
object per verse, 843 in all:

- `kind: "words"` (838): Murray's line differs from Allen's in letters, word
  division or elision. Lines that differ only in accents, breathings or
  punctuation are not listed.
- `kind: "murray-adds"` (5): verses Murray prints and Allen lacks, 9.458–461
  and 14.269.

Fields: `book`, `line` (the vulgate number); `kind`; `murray`, the line as
Murray's page prints it, with his accents and punctuation (a verse that turns
over at the column's end is joined, without the printer's hyphen); `site`, Allen's line
as the build reads it from `corpus/greek/Iliad.tsv` (null for an added verse);
`murray_footnote`, his footnote on the verse, if any; `evidence`, the
archive.org scan, leaf and printed page the line was read from; `checks`, who
read it.

Every `murray` line was transcribed from page images of the printed volumes:
vol. 1 from a 1928 reprint of the 1924 plates (a few lines from the 1924
printing), vol. 2 from the 1925 first printing. Each was read twice, by a
Claude model and then by Codex. Nothing here comes from the later revision by
W. F. Wyatt (1999), which is in copyright. Method and history:
`docs/translator-greek-texts.md` on branch `claude/translator-greek`.

`pipeline/homer_pipeline/editions.py` reads the file. It checks each `site`
line against the main text before using the reading, so a change to the main
text stops the build. `manifests/Iliad.yaml` (`greek_editions`) declares the
edition.

## Licence

Murray's text and footnotes are in the public domain in the United States
(published 1924–25). These files are released under CC0 1.0 Universal
(https://creativecommons.org/publicdomain/zero/1.0/).
