# rtlbook design

How the engine works today, stage by stage. Plans are in [ROADMAP.md](ROADMAP.md), options and commands in
[USAGE.md](USAGE.md). Every earlier decision in full, dated, with its measurements and what was tried and dropped, is
in git: `git show 9fb3150:docs/HISTORY.md` (to 0.26.0), and before 9fb3150 this file's own history; practical
traps (text layers, Tesseract, ONNX export, epubcheck, Docker on macOS): `git show 22c957e:docs/LESSONS.md`.

## 1. Goal

RTLBook turns scans and PDFs of right-to-left books into good EPUBs by joining the best available models with an
engine that understands books. Two aims hold it together (§3). **Models are replaceable:** a better line finder or
reader can take the place of today's without changing the rest. **The engine doesn't do a model's job:** it works on
the page and the book, and a weak reading is met first with a better model, not another repair.

A PDF of a book in a right-to-left language becomes a clean, reflowable EPUB 3 for reading systems built on Readium
(Thorium). Persian first; Arabic, Urdu and Hebrew later, as configuration where possible. Support grows one kind of
document at a time, each measured before the next:

| Kind | Status |
|---|---|
| **Exported PDF** (a word processor's) | Supported |
| **Scan of modern print** (1970s on) | Converts, read by ParisaOCR |
| **Scan of old letterpress** (1900–1960s) | Converts: 0.3–0.5% of letters wrong where measured (§4.10) |
| Typewritten | Later |
| Handwriting, lithographs | Out of scope |

Every page is OCR'd, exported PDFs too: their stored text rarely copies out right in Persian (wrong character codes,
words in visual order), each PDF tool scrambling it differently. Not goals: the PDF's exact look, tables and math,
multi-column magazines, formats other than EPUB.

## 2. Output

EPUB 3 only: right-to-left page progression, `dir` and `lang` on every document, the Parastoo font embedded, cover,
chapter TOC, the print's page list, footnotes, couplets. Device formats (Kindle, Kobo) are other tools' job.

## 3. Pipeline

![How RTLBook makes a book](diagrams/pipeline.svg)

Each page is read once and cached in the work folder (`pages/`), keyed by the OCR settings, `OCR_REVISION` and what
found and read the lines (names and versions); a re-run with other text or EPUB options takes seconds. The book's
steps run in `book.py`, in the order drawn; `conversion.run` is `convert` without its CLI.

**Models are replaceable.** The line finder and the line reader each sit behind one small interface (`finders.Finder`:
a page's image in, its lines' boxes out; `readers.py`: a line's image in, its text and confidence out). Either can be
swapped, or a new version tried beside the old one, without touching the layout code or the other model. Only a
model's own adapter knows which model it is: it names and versions it, puts its confidence on the engine's one scale,
and handles its habits (which boxes are lines and which pictures, too: `limits`). The handoff goes one way: the
finder's boxes to the engine, a line's image to the reader, nothing back, and neither knows which the other is.
A model is chosen on its results and used on its own licence (Apache-2.0 or as open) (2026-12-29).

**The engine doesn't do a model's job.** Reading (letters, spaces, half-spaces, note digits) is the reader's, finding
lines the finder's. The engine does what needs the whole page or book: titles, paragraphs, running heads, notes linked
to their marks, chapters. A language's spelling and typesetting conventions are its rules' (`languages.py`):
making Persian's half-spaces from printed spaces (`halfspace.py`) is spelling, on any reader's text, while a
half-space a model writes between two words is its reading mistake. When a model does badly, a better model is looked
for first. A repair of its output is the exception, and it:
- helps across the regression books, not on one;
- says which weakness of which model it makes up for;
- can be switched off on its own;
- is measured again whenever a model changes, and removed when it no longer helps.

Not all of today's code keeps to this yet: ROADMAP.md, "Replaceable models".

**The language is settled once.** After inspecting the PDF, `convert` looks up `--lang` in one table (`languages.py`),
reads the book with the language's readers unless told otherwise, and hands its rules to every step after the reading.
A step asks what to do, never which language it is. A language not in the table is refused
before any page is read. A reader the person names is kept, with a warning: nothing is tested there, all the steps are
off, and the EPUB's words are in English:

| Rule | Turns on | Farsi | Arabic |
|---|---|---|---|
| `scan_reader` | What reads a scan | ParisaOCR fa-0.1 | PG-OCR Arabic v1 |
| `exported_reader` | What reads an exported PDF | ParisaOCR fa-0.2 | PG-OCR Arabic v1 |
| `sign` | The letters the language check goes by, 0.8% or more | پ چ ژ گ | ة |
| `letters` | Persian letters and digits, one ezafe form, no tatweel | on | – |
| `repairs` | Commas misread, letters read for digits, chapter words mended | on | – |
| `spacing` | Joined words split, half-spaces, a verb broken after می- | on | – |
| `words` | "Contents", "Text", "Beginning", "Page" in the EPUB | Farsi | Arabic |

The table is code, not a settings file: a language's defaults are chosen by tests, so a change to them goes through the
tests and the regression. For one book, `--reader`, `--scan-reader` and `--finder` choose otherwise.

## 4. Stages

### 4.1 Inspect
`inspect` and `convert` tell a scan (page images) from an exported PDF, and check that the book fits the language
the caller names (`--lang`, required: the engine assumes none). Farsi and Arabic are checked on two to six sampled pages, by
the letters read (`script.Letters`): a book doesn't fit with under half in Arabic script, or with too few of the
language's sign: under 0.8% of پ چ ژ گ for Farsi, of ة for Arabic. The engine says so and `convert` goes on, using the
pages read; refusing the book is the caller's choice (trials: [Farsi](../experiments/fa.md#the-script-check),
[Arabic](../experiments/ar.md#the-language-check)). Arabic's limit rests on seven Arabic books, none a modern novel, and
no Urdu was tried. Books read by another reader than the language's own get Tesseract's script detection.

### 4.2 Rendering
Pages render at 300 DPI with `pypdfium2`.

### 4.3 Preprocessing
Grayscale and Otsu binarization; optional edge crop.

### 4.4 Layout and reading order
- **The model marks the text:** PP-OCRv6 small, a text detector, draws boxes around pieces of text and reads nothing.
  On an exported PDF it isn't shown what is pale (a watermark over a line); on a scan's dark paper that would lose lines.
  With `--finder tesseract` Tesseract's layout does it (single column, `--psm 4`), and rows of ink it lost are found
  again alone.
- **The engine makes them lines** (`ppocr.py`, `finders.py`): boxes side by side are joined into rows, two-column verse
  is split at wide gaps that line up down the page, and lines under a page's foot rule are found again.
- Slivers and specks (letters' tails, frame pieces) are dropped, and so is a mark taller than a line, about as wide as
  high, alone in its row and unreadable (a scan's stamp, a bit of a drawing); lines side by side read as one row, right to left.
- Running heads and footers, also those that change by chapter, are left out, and a page's edge line read unsurely and
  apart from the text; a row far below where pages start (a
  story's sunk title) is never taken for one.
- Footnotes: a page's foot is its note block when two of three signs agree (a rule; type that is
  smaller, by its lines' height or its letters' width, or closer set; a note's number, its dash not
  needed on one or two short lines under a rule); the block is split at its numbers, and the marks in the text are
  matched to them.

### 4.5 Readers
Two slots: a **finder** finds the lines (PP-OCRv6 small, or Tesseract's layout) and a **reader** reads each line
cut out alone, 8 pixels more above and below and 12 at its ends (ParisaOCR for Farsi, PG-OCR for Arabic; each one's confidence put on Tesseract's scale).
The models run with ONNX Runtime. PP-OCRv6 took the finder's place (decided 2026-12-30, after a review by eye): on
Buried Alive 323 letters wrong against 365 with Tesseract's lines, words level, for twice the time finding (0.33 s a
page) and 814 MB against 503 for a conversion with two page workers. Turned down: PP-OCRv5 mobile, wider margins and
joining Tesseract's cut lines ([trials](../experiments/fa.md#finding-lines)). Exported Farsi PDFs are read by
ParisaOCR fa-0.2 ([trial](../experiments/fa.md#exported-pdfs)), Arabic scans and exported PDFs by PG-OCR Arabic v1
([trial](../experiments/ar.md#readers)). Pages are read in parallel, on the CPUs the container may use. Other readers (Ketab OCR, Bina) are compared in their own
image, never shipped. Why these: [experiments](../experiments/README.md). They were chosen on prose.
Couplets are read by the same reader, which isn't measured on them yet ([ROADMAP](ROADMAP.md#verse-layout-phase-3));
everything after the reading keeps them apart from prose.

### 4.6 Document model
```
Page:      number, width, height, settings (cache key), lines[], rules[], notes[] (footnote lines)
Line:      text, bbox (pixels), confidence; heading, checked (a person's) and trail (lines.json), never cached
Paragraph: segments (text, page starts), heading, verse, end, poem ("\t" between half-lines, "\n" between couplets)
Section:   title, paragraphs[] → one XHTML file
```

### 4.7 Text clean-up
- Letters: Persian ی and ک, no tatweel, one ezafe form; Persian digits by default.
- OCR's punctuation misreads repaired (a comma read as » or ء or a Latin comma, mirrored parentheses); « repeated at
  each line of a quotation dropped; no space before a closing mark or after «.
- Word breaks, in this order: a word list decides the reader's unsure gaps (`--words`, scans); words run together
  are split (scans only); half-spaces are made before endings and after prefixes (Farsi), تر kept apart after a short
  word, every other -tar join listed in `report.json`. Neither step touches a corrected line (§4.11, the amber
  arrow in §3's diagram).
- Paragraphs start where the print sets a line in, by the book's own indent, measured from its lines
  (`text.book_indent`, [why](../experiments/fa.md#paragraphs-by-their-indent)); a turn of speech set in like a
  paragraph is one. In a book without a clear indent (a ragged edge, as in handwriting), dialogue marks decide. In
  both, a sentence ending in a short line, a large gap or a numbered list's next entry starts one too. Paragraphs run
  across page breaks; a line ending in a broken می- joins the next with a half-space. Known limit: a line set in
  though its sentence goes on starts a paragraph.
- Verse keeps its lines; couplets set in two columns become poems; `--verse` reads a book set flush right as verse.
- A short line set against the end side of its column (starting within 8% of it, reaching under half across, alone on
  its row, with two letters or more), after a text's end (a sentence's, a stanza's, a poem's, a line set in from the
  right): a paragraph of its own, set at the end side. A poem's place and date, a story's, a letter's closing.

### 4.8 Structure
Headings: فصل with an ordinal, a short line in large type, a short numbered title, a short centred line sunk at the
top of its page (over text, or alone there). Books without headings are cut
into ~20-page sections. Title, credits and contents pages (few words, and not three full lines of text) keep their lines apart; the contents page repairs headings.
A contents page is also known by its layout, however long: rows of a title, sometimes a name, and a page number, most
of the numbers rising. Each row is a line of its own. The shift from the print's page numbers to the PDF's is the one
most titles agree on; each title found on its page becomes a heading, a misread number placed between its neighbours.
The printed contents stays in the text as printed: a reader's own list (the nav) has the links.
Title and author come from the title page.

### 4.9 EPUB 3
Written directly (no AGPL libraries): an XHTML file a section, nav with TOC and page list, NCX, the font. Every
paragraph has an id from its first line's page and place (`p057-03`), stable across rebuilds. Footnotes link both
ways; couplets are a grid on wide screens. The package records the engine and readers (`rtlbook:` metadata); a page
can be appended after the text (`--back-matter`, `rtlbook append`).

### 4.10 Validation and measuring
- epubcheck on every build; an error fails `convert`.
- `rtlbook eval` and `tests/test_ground_truth.py` score against checked public-domain text, letters
  compared by the language's own rules (in Farsi ي and ی are one letter, in Arabic two).
- `make regress` converts the regression's books (`bench/regress/<language>/<book>/`) and shows every paragraph changed;
  snapshot tests run it from their saved pages in `make test`.
- The full regression reads the books with public scans from their PDFs, a CI job each, on every push and release:
  more letters or words wrong (Three Drops and Stray Dog: letters only) fails it, in Arabic only reported for now; word gaps, paragraph breaks and
  slowdowns are noted. Release records: `bench/releases/`.
- `regress --readers` compares readers on the same books (`bench/readers/`).

### 4.11 A person's corrections
`convert --corrections FILE`: a JSON list of `{page, bbox, text, was}`; each entry replaces the one line its box
matches (empty text drops it; `heading` makes it a heading; `add` puts a line where none was found; `paragraph`, `start` or `continue`, settles its line's paragraph
break). A file that
doesn't fit the pages is refused whole. They are applied to the cached reading, so `pages/` stays the engine's.
A corrected line is final: no words split, no half-spaces, no misreads fixed, never dropped as a running head or
debris; `report.json` lists the half-spaces it didn't get. `work/lines.json` follows each line from its reading through each step to its final text and EPUB
paragraph, so a mistake in the book leads to its line. The regression never takes a corrections file.

## 5. CLI
`inspect`, `convert`, `append`, `eval`, `regress`, `releases`, run in Docker through `./rtlbook`; options in
[USAGE.md](USAGE.md).

## 6. Review page
A prototype: a crop of each uncertain line, candidate readings as buttons, decisions saved as JSON.

## 7. Repository layout
`rtlbook` (the wrapper), `Makefile`, `tools/release`, `docker/` (the image), `src/rtlbook/` (a module a stage),
`tests/` (`tests/data/`: public-domain ground truth), `bench/` (regression books, release and reader records),
`docs/` (`diagrams/` drawn by `diagrams.py`); `input/` and `output/` are git-ignored.

