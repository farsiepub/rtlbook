# The regression's data: one folder per book, by language

`rtlbook regress` (`make regress`, the snapshot tests, and CI's full regression) reads and writes only the places
below. Everything kept of a public-domain book is in its folder here, `bench/regress/<language>/<book>/` (`fa`, `ar`: the folder is what says a book's language, and
book names are unique across them); a new kind of data
goes in one of these places, not in a new one.

| In a book's folder | What | Written by | Rule |
|---|---|---|---|
| `book.json` | Its PDF's place (`pdf`), the pages read (`pages`, one range or several: `22-41,73-75`; all without it), its scan's address (`url`, `sha256`; `source`, where it came from, a record never fetched) its checked text (`reference`: a file in the folder, or an address) (`scored`: `letters` when only its letters were checked: words and gaps aren't scored, and readers aren't compared on it) | hand | The folder's name is the book's name. [Adding a book](#adding-a-book) |
| `baseline.json` | Counts, score and paragraph fingerprints, never the text | `make regress SAVE=1` | Saved only after its review ([Reviewing a change](#reviewing-a-change)) |
| `reference.txt` | Its checked text, when it has one, with a `README.md` saying what it is and its numbers | hand, from a person's check | In git, never fetched. Public domain only |
| `source.json`, `pages/NNNN.json` | Its saved pages: what `convert` would read from the PDF (name, page count, each page's kind, digest), and each page's OCR result, one text line to a line so a diff reads line by line | `make regress-pages` | For the snapshot tests and wherever there is no PDF. Public domain only, never edited by hand; no scan or PDF is kept here |

| Elsewhere | Path | Written by | Rule |
|---|---|---|---|
| A release's numbers | `bench/releases/vX.Y.Z.json` | CI, on a release | What the next release is compared with. Never by hand |
| The scans | FarsiEPUB's copy, `farsiepub.org/rtlbook/regression/<sha256>.pdf`, flat, for every language; here in `input/public-domain/` | FarsiEPUB's repository | PDFs only, named by their SHA-256, so a file there never changes. Too large for git |
| Books that aren't public | `input/regress-books.json`, a list (`name`, `pdf`, `pages`, `reference`, as a `book.json` plus the name, and `language`: `fa` without it); their baselines `output/regress/baseline/<book>.json` | hand; `make regress SAVE=1` | Git-ignored: never committed. No folder here, no saved pages |
| Every baseline's text | `output/regress/baseline/<book>.txt` | `make regress SAVE=1` | Git-ignored: for the report page, old and new side by side |

Beside these, `tests/data/<language>/` holds the small checked samples the unit tests read (a few pages, one
short story), each with its README; nothing of the regression's goes there.

## The books

**Public domain only, checked before every commit** that adds or changes a saved page or a checked text (CLAUDE.md,
"Saved pages"). A test checks this table against the folders (`tests/test_regress.py`).

| Folder | Book | Pages | Scan fetched | Checked text | Why public domain |
|---|---|---|---|---|---|
| `tomorrow-2006` | فردا (Tomorrow), Sadegh Hedayat; a 2006 retyping, no editor (an exported PDF, not a scan) | all 11 | — | `tests/data/fa/tomorrow/reference.txt` (since 2026-12-16; [README](fa/tomorrow-2006/README.md)) | author d. 1951 |
| `three-drops-1962` | سه قطره خون (Three Drops of Blood), Hedayat; 6th printing, Tehran 1341 (1962), Amir Kabir | all 177 | yes | [`reference.txt`](fa/three-drops-1962/README.md), letters | author d. 1951; a reprint, no editor |
| `buried-alive-1963` | زنده بگور (Buried Alive), Hedayat; 6th printing, Tehran 1342 (1963), Amir Kabir | 9–126 | yes | [`reference.txt`](fa/buried-alive-1963/README.md) | author d. 1951; a reprint, no editor |
| `stray-dog-1963` | سگ ولگرد (Stray Dog), Hedayat; 7th printing, Tehran 1342 (1963), Amir Kabir | 9–167 | yes | [`reference.txt`](fa/stray-dog-1963/README.md), letters | author d. 1951; a reprint, no editor |
| `neyrangestan-1963` | نیرنگستان (Neyrangestan), Hedayat; 3rd printing, Tehran 1342 (1963), Amir Kabir; for its footnotes: 56 on 30 pages, two running on to the next page | 22–41,73–75,174–188 | yes | — | author d. 1951; a reprint, no editor's text on these pages (looked at, 2026-12-30) |
| `broken-wings-1912` | الأجنحة المتكسرة (The Broken Wings), Kahlil Gibran; 1st edition, New York 1912; the first Arabic book: a whole novel in old print | 7–152 | yes | [`reference.txt`](ar/broken-wings-1912/README.md), letters | author d. 1931; no one else's text on these pages |

**Scan fetched:** the book has a public scan (`url`), so the full regression reads it from its PDF in CI; the others
are read from their PDFs only here (`make regress`), and from their saved pages in the snapshot tests. A book with a
checked text is also scored, letters and words wrong (letters alone where the table says so), from its first paragraph
to its last: title and contents pages it doesn't have aren't counted. Its paragraph breaks, missed and extra, are
watched and fail nothing.

## Adding a book

The regression stays thin, its books fixed and kept by hand: nothing adds one. A bug gets a small test on made-up
sentences first. A book joins only when that can't show the problem and no book here covers it (a layout, a period of
print, a feature of the script: long verse in two columns, say), with only the pages it needs, and replaces one that
covers the same where it can. Its row above says what it covers. What each one costs:

- **Time in CI**, by its pages when it is read from its PDF (about 2 seconds a page on CI's 2 CPUs; the regression
  job stops at 90 minutes).
- **Size in git:** its saved pages are OCR text here (six books: 676 files, 3.6 MB with all else in their folders), written again whenever the OCR
  changes (`OCR_REVISION`).
- **Looking:** one more book's changed paragraphs to read whenever the OCR changes.
- **The public-domain check** above, before its pages are committed.

To add one: its folder in its language's, with a `book.json` (the scan pinned by its SHA-256 and FarsiEPUB's copy of it, put there
first; the pages to read, a later edition's notes or index left out), then `make regress SAVE=1 BOOK=<book>` and
`make regress-pages BOOK=<book>`, its row above, and its record in `input/BOOKS.md`.

## Reviewing a change

**A small change:** a person looks at every changed place.

**A large change** is a new or changed finder or reader model, or any other change with more than 50 changed places
over all the books:

1. **Scores first.** More letters or words wrong fails, as always. Of several options only the one that wins on the
   scores is reviewed; the others are reported as figures.
2. **The assistant looks at every changed place** against the scan and fills in the suggested choice with its reason,
   or marks it unsure. It never marks a place sure without having looked at the scan.
3. **Changes of one kind are grouped,** with a count and an example that opens to the full list. A place that fits no
   group stands alone.
4. **A person sees** every unsure place; every changed title and note; every line lost or added; and some of the sure
   choices, 30 for a new finder or reader model and 10 for another large change, picked at random by the report, not
   by the assistant, from as many groups as possible.
5. **If the person disagrees with any of those picked,** the rest of that group is shown, and 20 more from the others.
   A second disagreement makes it a small change: every place is looked at.
6. **The person approves the new baselines once,** from a summary: scores before and after, counts by group, every
   book that got worse, and what they disagreed with.

**Books that aren't public:** the assistant doesn't open their pages, scans or text. It reports figures only (counts,
scores). The report page, made and kept on this computer, shows the person their changed titles and notes, lines lost
or added, and as many other places at random. Nothing of them goes in git or in a message.

## Two rules

- **The regression depends on nothing a library publishes.** A book's checked text is a file in this repository, so
  rtlbook is released without waiting for a published book, and a book is published (with a released rtlbook)
  without touching the regression. The scans are the one thing fetched, and they can't change.
- **A checked text is corrected only with a person's check against the scan**, in the commit that needs it, with the
  errors before and after on the new text written in its folder's `README.md`. Errors counted against two different
  texts aren't comparable: the regression then compares a book with its baseline, not with the last release, and
  says so. It knows the text by its content: each release's numbers record the file's SHA-256
  (`reference_sha256`; before it, only its path).
