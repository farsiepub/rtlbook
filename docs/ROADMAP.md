# rtlbook roadmap

What isn't built yet; [DESIGN.md](DESIGN.md) says what is. When an item ships it goes into DESIGN.md in a few lines
and into [CHANGELOG.md](../CHANGELOG.md), and leaves this file; one only tried goes into
[experiments](../experiments/README.md). Engine only. The sections follow FarsiEPUB's shared pattern (Vision · Where
it stands · Now · Next · Later · Open decisions); [FarsiEPUB](https://farsiepub.org), which builds its library and
converter on this engine, sets the order of work. Before this layout (2026-11-19): `git show 53c4483:docs/ROADMAP.md`.

## 1. Vision

Persian books printed as PDFs, born digital or scanned, become EPUB 3 you would read without noticing the
conversion: the right letters, half-spaces and punctuation, the book's own structure, verse as verse. One document
type at a time, each measured on the regression's books before it ships.

Two aims lead there ([DESIGN.md, Goal](DESIGN.md#1-goal), in full in [its section 3](DESIGN.md#3-pipeline)): models
are replaceable, so the best line finder and reader of the day can be used, and the engine doesn't do a model's job,
so its own work goes into the page and the book. What follows from them now is in §3, "Replaceable models".

## 2. Where it stands

Version 0.25.1 (2026-12-20). Exported PDFs convert well. A scan's lines are found by PP-OCRv6 small (from
0.28.0) and read by ParisaOCR; footnotes are linked, couplets in two columns laid out, `--verse` keeps a book of verse,
`--words` decides unsure gaps. A person's corrections go in as a file, final as typed, and `lines.json` follows each
line into the book (unreleased). Every change is checked by `make regress` and the snapshot tests, every push and
release by the full regression on four public scans (DESIGN.md §4.10).

| Phase | Scope | Done when |
|---|---|---|
| **1: Exported PDFs, prose** (current) | OCR every page ✅, document type ✅, low-confidence warning ✅, front pages kept out ✅, chapters ✅, title and author ✅, a regression book ✅; Latin footers | Every exported prose book reads without noticeable errors, measured |
| **2: Publishable output** | Footnotes ✅, half-spaces (five patterns ✅, compounds), front matter, the book's own TOC; checked in Thorium | One complete book you'd happily recommend |
| **3: Scans of modern print, then verse** | Deskew, spreads, low-resolution warnings; couplets (two columns ✅, stacked) | Measured accuracy on scans; verse reads correctly |
| **4: Old letterpress** | A modern reader ✅ (ParisaOCR); an opt-in second reading, a review step for disagreements | A 1930s book with errors only a review can catch |
| Later | Typewriter, other languages | — |

## 3. Now

Where the engine is weakest, in the order to work on it (2026-12-16; none is a regression):
1. **Two-page spreads:** the only case where a book comes out unusable.
2. **Chapter headings in long books:** the text is right, the contents empty; titles sunk at the top of their page are
   found (DESIGN.md §4.8), the rest not.
3. **Line finding's gaps:** half-height copies and pieces of lines, page frames cut into "lines", close verse lines
   merged, a page's only line or a lone numeral lost, a short title cut in two (Buried Alive p. 39).
4. **Spacing:** compound words' half-spaces.
5. **Layout:** couplets stacked in prose, notes running on to the next page, a boxed title taken for a footnote rule.
6. **Readers' marks in scans.**
7. **Unusual fonts** (§6).

Each has its item under §4. Text clean-up, structure, the EPUB and validation hold up.

### Replaceable models, and an engine that leaves reading to them
The work that follows from the two aims (§1), in this order, each step measured alone on the regression's books.
Prose, titles, notes and their marks, lines lost, time and memory decide; verse and couplets, not fully supported yet,
are reported apart and decide nothing, unless a change makes them much worse (2026-12-29). What was tried, with its
figures: [experiments](../experiments/README.md).
- **The line finder:** done (2026-12-30): PP-OCRv6 small, in 0.28.0 (DESIGN.md §4.5,
  [trial](../experiments/fa.md#line-finders)). Tesseract's repairs checked (2026-12-30): none to turn off in 0.28.0; lost
  rows found again and `MIN_GUTTER_SHARE` serve only `--finder tesseract` and go with it.
  - Known weak spots, none blocking: a publisher's name in hand lettering, misread (Three Drops), an opening
    quotation mark before a dash read as a comma, some words split in two, a contents page's ditto marks kept in its
    entries.
- **One path for every PDF (after 0.28.0):** exported PDFs through the line finder and reader, as scans are, unless
  that is clearly less accurate, or more than about twice as slow as Tesseract's whole page (being measured on
  *Tomorrow*). Inspect's fork (DESIGN.md §4.1) goes, and Tesseract leaves the engine entirely (about 50 MB, and one
  more program to keep up). Its script check is replaced by reading the same sampled pages: the alphabet written, the
  share of پ چ ژ گ, and confidence only as a warning ([trial](../experiments/fa.md#the-script-check)); first tried on
  new PDFs with the final finder, then in the whole converter. The Farsi word list taken from Tesseract's file
  (`joined.py`) stays, as a plain file with its licence.
- **The reading models, with each repair on and off (planned, 2026-12-29),** with the finder chosen; all of it after
  0.28.0, which doesn't wait for it. Each repair below is turned off alone and measured with ParisaOCR's fa-0.1 and
  fa-0.2: letters, words and word gaps wrong, notes found and linked. One that no longer helps may go; the newer model
  may replace today's if it does as well with fewer. No new repair for one book or one model. Layout (titles,
  paragraphs, running heads, linking notes) isn't part of it.
  1. Words run together split (`joined.py`).
  2. A whole book's commas read as » or ء (`detect_comma_misreads`; made for Tesseract).
  3. A Latin comma between Persian words made ، (`_latin_to_persian_commas`).
  4. A » that closes nothing made ، (`fix_unopened_guillemets`; made for Tesseract).
  5. A closing parenthesis read as an opening one (`fix_mirrored_parens`).
  6. A note's number misread: ه for ۵, ا for ۱, a stop, colon, comma or ۰ for its dash or none, numbers put back in
     order (`split_notes`); and a numbered title's ۱ read as ا (`numbered_title`).
  7. A chapter word or ordinal a letter or two off put right (`match_heading`).
  8. Letters unified (Arabic ی and ک, tatweel, the ezafe after heh), in the reader's own clean-up and again in the
     engine's (`_canonical`, `normalize_letters`): is the second still needed?

  Measured apart, since they set old print's typesetting right whatever the model: spaces before closing marks and
  after « (`close_marks`), « repeated at each line, digits in one style. `--words` (a list deciding the reader's
  unsure gaps) is off by default: measured on, not off. Making half-spaces (`halfspace.py`) is Persian spelling, not a
  repair, and stays. A half-space a model writes between two words is its reading mistake: counted against it on its
  own (half-spaces for spaces), with no rule to undo it.
  A third reader beside the two, Ketab OCR's v7 (Apache-2.0; `models/v7.onnx` at tag v1.8.1, SHA-256
  `322291160d4137ac84399aef269410b11c4aa2afb4169f44c7ed7e3ab5415188`), gets a quick check first, on Buried Alive, and is
  dropped if it's behind there. On 109 lines of the 1932 book (2026-12-14) it got 13.5% of word gaps wrong, fa-0.1 5.2%.
- **Where the code doesn't keep to the aims yet:**
  - The comma, quote, parenthesis and note-number repairs (2 to 6 above) run on every reader's text, without a switch
    each.
  - The engine's confidence scale is Tesseract's, and limits tuned to it are spread over the layout code (`layout.py`,
    `headings.py`, `text.py`, `furniture.py`, `frontmatter.py`, `verse.py`). Each reader is to set its own scale; then
    PG-OCR Persian v1 is read again, with the full regression in CI ([trial](../experiments/fa.md#pg-ocr-persian-v1)).
  - `--words` and its cache key ask for ParisaOCR by name (`pipeline.py`).
  - Specks and slivers of Tesseract's line finding are dropped in the layout code (`layout.py`), not in its finder.
  - A gap between columns counts when it lines up on 20% of the page's lines (`MIN_GUTTER_SHARE`, `ocr.py`), a share
    set on Tesseract's lines; a finder that cuts a page into more or fewer lines moves it (couplets
    stay joined that a detector's lines would part).
- **Still open:** speed (5.6 s a page on one M2 thread, 1.7 s at 2 CPUs on GitHub); the confidence map
  (100 − 10 × (100 − c)) rests on 22 training lines below 96: recheck on 1960s type.
- **Next:** a checked text of 1932 type in the regression; the readers' comparison run in CI after each release (to
  decide).
- **Later:** Kraken's segmenter with verse and footnotes. A few built-in choices per slot, kept only when they win;
  no reader training of our own (2026-12-16).

## 4. Next

### One settings table per language (first after 0.28.0)
Extend `conversion.Language` so that every language-specific step asks it and none assumes Farsi. The steps stay in
their stages, only the settings are in one place; a language not filled in has every such step off. The settings:
- **Letters and digits:** letters unified, the ezafe after heh; digits in the text, and in the numbers the engine writes
  itself (numbered titles, notes, the page list).
- **Repairs:** a hamza, » or Latin comma made ،; letters read for digits (ه for ۵, ا for ۱).
- **Words:** joined words split and `--words`, with their lists; half-spaces; a verb broken after می-.
- **Wording:** chapter words and ordinals; what marks a title, an author and a credits line; the EPUB's own words
  (فهرست, متن, صفحهٔ).
- **Scoring:** `eval` and the regression count Arabic's letters as Persian's, which would hide this very fault.
- **Models:** the default line finder and reader. One image holds all languages, each loading only its own models
  (decided 2026-12-30). A reader's own clean-up (ParisaOCR's Persian letters) stays in that reader.

Today `normalize_letters` runs on every language: body, notes, front matter, contents and comma detection all reach it,
most through `normalize_text`. **Tests:** correct Arabic sentences, hamza included, come out unchanged; Farsi's output
stays the same in the regression.

### Arabic (after the settings table)
PG-OCR Arabic v1 as its reader, Waraqa v1 the backup ([trial](../experiments/ar.md#readers)); then titles, notes and
paragraphs. The README says "Being evaluated" until whole books are checked.

### Two-page spreads (open, 2026-12-16)
A PDF page holding two book pages side by side is read as one: the two pages' lines at one height are taken for
couplets (prose becomes hundreds of poems) and read interleaved. Seen on a scan people converted with FarsiEPUB.
**Approach:** split per page, right-hand page first, from the page's shape and a gutter with no ink. **Test on:**
`buried-alive-1930-spreads.pdf`; `divan-of-parvin-2002.pdf` (verse two pages to a PDF page) must not break.

### Chapter titles the heading rules miss (open, 2026-12-16)
Long books came out with almost no headings. Two kinds are read well and missed: *a keyword, ordinal and title on
one line* ("فصل دوم: …"; `match_heading` takes only keyword and ordinal, and the type is under big type's 1.6), and
*a lone centred numeral* (`is_debris` drops a line without letters first).
**Rules measured on saved readings:** R1, keyword and ordinal then `:` or a dash and 1–6 words: all but one of a
book's ~20 titles, wrong only on contents pages (skip sparse pages). R2, 1–3 digits alone, centred within 5%, outside
the top and bottom 15%, 1.5 line heights clear above and below: nine in ten of one book's numbers, six in ten of
another's (the rest lost by line finding), one wrong hit in eighteen books. Neither fires on the regression's books,
which have few such chapters. Big type at 1.35 brought noise. **Test on:** `metamorphosis-hedayat.pdf` (Roman
numerals, R2); no public-domain book for R1 yet.
**Out of a text rule's reach:** numerals line finding never found (a dozen in one scan; a watermark at every top also
hid the sunk opening pages), and calligraphic title pages (only the contents page could name them, by page number).

### A page whose only line the layout lost (open, 2026-12-16)
Lost lines are found again from uncovered ink, measured by the page's found lines, so not on a page with none: Three
Drops of Blood (1962) p. 146, a story's half-title, runs into the story before. Until fixed, a correction adds it.
**Approach:** measure by the book's line height and the page's ink. **Cost:** an OCR change: every page read again,
saved pages rewritten, a full regression.

### Section breaks are lost (open, 2026-12-17)
Two marks of a scene break come out as nothing: *a row of evenly spaced dots* (Buried Alive p. 17, Stray Dog 1963
p. 61; under the lost-row recovery's half-line minimum) and *a small centred ornament* (Buried Alive pp. 100, 105,
110; read as nonsense and kept: neither sliver nor speck). Letter-only comparisons don't see it.
**Approach:** rules: a gap well over the usual spacing with evenly spaced dots, or a small cluster near the centre
with no known letters; output `<hr>` shown as a small centred mark, never text (the maintainer's choice).
**Measure:** Wikisource's * * * against breaks found on the regression's and three library books.

### Word gaps: watched, not yet failed (open, 2026-12-17)
The full regression records gaps wrong per book; a rise is a note. **Decide after a release or two:** fail on a rise
(with a reason to accept one) if it tracks real spacing changes; otherwise keep watching, or fail on spaces only.
Seen: a 1977 children's book has 9.3% of gaps wrong (Buried Alive 4.5%), nearly all after a letter that doesn't join
the next; only word knowledge helps (`--words`).

### A footnote book for the regression (after 0.28.0)
Hedayat's *Neyrangestan*, third printing, Amir Kabir 1342 (1963): Commons' `Neyrangestaan.pdf`, 202 pages, SHA-256
`7c580dec752f52b395a80f185cc2de013a305f4d7f7b22754e599a254ff3dab9`, proofread on Persian Wikisource. PDF pages 22–41,
73–75 and 174–188 have 56 notes, two carried over to the next page, and no verse. **Needs:** `book.json` to take several
page ranges (one today). First its scan hosted and its text checked against the scan, each on the maintainer's yes.

### Two more books scored by letters (after 0.28.0)
Three Drops and Stray Dog, as Buried Alive is, with no new book or page: today the regression shows what changed in
them, not whether it got better. **Checked text:** FarsiEPUB's corrected texts of the same scans, letters only: their
spacing and punctuation came from this engine, so words and gaps aren't scored with them. Stray Dog's Wikisource text
is of the same printing and could check spacing, but is CC BY-SA: a checker, never kept here. Three Drops' is of
another printing.

### The regression by line (open, 2026-12-20)
Compare `lines.json` instead of paragraphs, and report the lines that changed and at which step.

### Verse layout (phase 3)
- **A verse book joins the regression when couplets are supported.**
- **Couplets stacked and stepped in prose:** kept as lines, not paired; a prototype paired them but
  missed one on a framed page. A song in a story (Stray Dog, PDF p. 105), each line opening with «, becomes a paragraph
  a line; a person read it as verse or dialogue.
- **A couplet's number in the margin** (a numbered Masnavi): read into its half-line, which then spans the gutter;
  cut lines at the column's edge once the columns are known.
- **Two book pages on one PDF page** (Divan of Parvin 2002): needs spreads split first.
- **Chapter titles on a page of their own** (Bustan's باب): lines, not headings; one found twice.
- A wide gap inside a verse line is sometimes split as a column gap.

### Ragged lines end paragraphs (open, 2026-11-14)
In a typed PDF with unjustified lines, a short line ends a paragraph mid-sentence (10 of 25 in an 11-page story).
**Approach:** decide per book whether it's justified; in a ragged one a short line ends a paragraph only with a
sentence end, a dialogue mark, a gap or an indent. **Measure:** paragraphs ending without punctuation; the regression
must not change. Also there: 182 commas in the PDF's text, 85 in the EPUB, cause unknown.

### A boxed title's edge taken for the footnote rule (open, 2026-12-16)
A box's bottom edge is taken for the notes' rule, and a numbered list below moves into the notes. **Approach:** a
rule with another of its width a few lines above is a box. **Test on:** no public-domain book found yet.

### Readers' marks in scans (open)
Earlier readers' handwriting is read as nonsense words, and damages printed words under it (a 1963 poetry printing,
a 1925 Masnavi). **Goal:** no handwriting as text; a lost printed word shown as a gap marker (`[ناخوانا]`), never a
guess. **Approach:** drop low-confidence words beyond the book's column edges; mark very low-confidence words inside
good lines (threshold measured on checked pages); list marked-up pages in `report.json`; fill a gap only from another
copy or edition of the text, recorded. **Measure:** nonsense let through and real words lost, on checked pages.

### Checked text of old type
Books are checked by comparing their lines with a proofread text of the same printing and correcting only those that
differ (`--corrections`). **Next:** a corrected book's text as a regression book's checked text, so more than one
book is scored, noting that a text made from one reader's output leans toward it in spacing.

### Planned, by stage
- **Input:** a folder of page images instead of a PDF (dropped 2026-10-06; old books often come so).
- **Preprocessing:** deskew, spreads, denoise, adaptive binarization, low-resolution warnings.
- **Layout:** notes running on to the next page; note marks OCR doesn't read: cut the raised
  numbers out before reading; Latin page furniture; multi-column prose.
- **Readers (phase 4):** the engine chosen per book from a reviewed sample; where two disagree, a person decides. An
  outside AI service only opt-in.
- **Document model:** block types (verse, table), printed page labels.
- **Text:** compound words' half-spaces; spaces read as half-spaces; `!` read as `ا` in bold fonts.
- **AI correction (opt-in):** low-confidence lines corrected by a vision model, large edits flagged.
- **Review page:** disagreements between readers; proofreading a whole book.
- **Readers' rendering:** check the EPUBs in Thorium (direction, font, page list, TOC).

## 5. Later
- Typewritten books (none found yet).
- Urdu and Hebrew as configuration, after Arabic (§4). Each language adds regression books; move saved pages out of git
  past ~100 MB.
- Side outputs: searchable PDF, Markdown/HTML/DOCX, hOCR/ALTO; fixed-layout EPUB where reflow fails.
- Narrated EPUBs (media overlays): a Farsi TTS voice or an aligned recording; unwritten vowels and the ezafe make
  voices misread. Try DAISY Pipeline 2's enhancer and Storyteller first.

## 6. Open decisions

### Unusual fonts: a fallback, or none
Decorative fonts defeat Tesseract; `convert` warns below confidence 70. On one book (confidence 55) no setting helped
(word recall 37–45%), while the PDF's stored text, rebuilt from positions, had every letter right but stray spaces in
1 word in 5. Options: an opt-in text-layer fallback (brings back per-PDF rules) or opt-in AI vision. Deferred.
