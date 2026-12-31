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
   merged, a lone numeral lost.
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
  rows found again and `MIN_GUTTER_SHARE` serve only Tesseract's lines (exported PDFs, `--finder tesseract`) and go
  with them.
  - Known weak spots, none blocking: a publisher's name in hand lettering, misread (Three Drops), an opening
    quotation mark before a dash read as a comma, some words split in two, a contents page's ditto marks kept in its
    entries.
  - Known cost: fewer note marks read, so fewer notes linked (*Neyrangestan*: 33 of 56, 39 with Tesseract's lines); the
    notes themselves are kept. Tighter cuts don't help ([trial](../experiments/fa.md#line-finders)).
- **One path for every PDF:** exported Farsi PDFs go through the line finder and reader since 0.29.0, and their script
  check reads letters ([trials](../experiments/fa.md#exported-pdfs)). Left:
  Tesseract leaves the engine entirely (about 50 MB, and one more program to keep up), once other languages have a
  reader and a check of their own. The Farsi word list taken from Tesseract's file
  (`joined.py`) stays, as a plain file with its licence. *Neyrangestan*'s note links no
  longer need `--finder tesseract` with fa-0.2 ([trial](../experiments/fa.md#note-marks-in-neyrangestan)); scans get fa-0.2
  first, or lose that way to more of them.
  **In the same commit,** whenever a default finder or reader changes: README's "Supported languages" and
  [experiments](../experiments/README.md#by-model)' "By model".
- **The word lists for joined words (after 0.29.0).** `joined.py` uses two, Tesseract's Farsi list and Lilak; there is still
  no reliable Farsi dictionary. A first look (2026-12-30) at about 133,000 words of three letters or more from proofread
  books: how many a list knows, and how many wrongly joined pairs it takes for a word.

  | List | Words known | Wrong pairs taken |
  |---|---|---|
  | Today's two | 88.8% | 0.7% |
  | [Uppsala corpus list](https://github.com/samanvp/persian-lexicon), 66,000 words, alone | 89.0% | 0.6% |
  | Hazm's alone | 74.3% | 1.2% |
  | Today's two and Hazm's | 92.9% | 1.5% |
  | [Persian-Words-Database](https://github.com/shahind/Persian-Words-Database), 411,000 words | 97.2% | 4.7% |

  The Uppsala list could replace both, and one of them comes from Tesseract. First its corpus's own licence (the repository
  is MIT), then the regression's books. The largest is partly from the Moin dictionary, so its licence is doubtful.
  ParisaOCR ships no list; Soheildict was looked at before, without much luck.
- **The reading models, with each repair on and off (planned, 2026-12-29),** with the finder chosen; all of it after
  0.28.0, which doesn't wait for it. First of all: the note marks each model reads in *Neyrangestan*, from PP-OCRv6's
  lines. Each repair below is turned off alone and measured with ParisaOCR's fa-0.1 and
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
- **Still open:** speed (5.6 s a page on one M2 thread, 1.7 s at 2 CPUs on GitHub); the confidence map
  (100 − 10 × (100 − c)) rests on 22 training lines below 96: recheck on 1960s type.
- **Next:** a checked text of 1932 type in the regression; the readers' comparison run in CI after each release (to
  decide).
- **Later:** Kraken's segmenter with verse and footnotes. A few built-in choices per slot, kept only when they win;
  no reader training of our own (2026-12-16).

## 4. Next

### Arabic
What a language turns on is in one table ([DESIGN.md](DESIGN.md#3-pipeline)); correct Arabic comes out unchanged. Left for Arabic
itself: chapter words and ordinals, what marks a title, an author and a credits line (still Farsi's lists); `eval` and
the regression, which count Arabic's letters as Persian's; a check that a book named Arabic is
Arabic. One image holds all languages, each loading only its own models (decided 2026-12-30). A language that needs only some steps of a rule
splits that rule; a repair may later also ask whether the reader needs it.

PG-OCR Arabic v1 reads it, Waraqa v1 the backup ([trial](../experiments/ar.md#readers)); next titles, notes and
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

### Section breaks are lost (open, 2026-12-17)
Three marks of a scene break are lost: *a row of evenly spaced dots* (Buried Alive p. 17, Stray Dog 1963
p. 61; under the lost-row recovery's half-line minimum) and *a small centred ornament* (Buried Alive pp. 100, 105,
110; read as nonsense and kept: neither sliver nor speck); *a centred row of three stars* (Three Drops 1962 pp. 164, 168,
170, 174, 176; read as Latin letters or left out). Letter-only comparisons don't see it.
**Approach:** rules: a gap well over the usual spacing with evenly spaced dots, or a small cluster near the centre
with no known letters; output `<hr>` shown as a small centred mark, never text (the maintainer's choice). A line corrected to `***`
(`--corrections`) becomes one too: today it's a paragraph at the right edge.
**Measure:** Wikisource's * * * against breaks found on the regression's and three library books.

### Word gaps: watched, not yet failed (open, 2026-12-17)
The full regression records gaps wrong per book; a rise is a note. **Decide after a release or two:** fail on a rise
(with a reason to accept one) if it tracks real spacing changes; otherwise keep watching, or fail on spaces only.
Seen: a 1977 children's book has 9.3% of gaps wrong (Buried Alive 4.5%), nearly all after a letter that doesn't join
the next; only word knowledge helps (`--words`).

### The regression by line (open, 2026-12-20)
Compare `lines.json` instead of paragraphs, and report the lines that changed and at which step.

### Verse layout (phase 3)
- **A verse book joins the regression when couplets are supported.**
- **The line readers on couplets, measured apart from prose:** fa-0.1 and fa-0.2 are measured on prose only. Before a
  verse book is supported: letters and words wrong on half-lines, against a checked text, as figures of their own. Scans
  and exported PDFs, half-lines whole and cut, numbers in the margin.
- **Couplets stacked and stepped in prose:** kept as lines, not paired; a prototype paired them but
  missed one on a framed page. A song in a story (Stray Dog, PDF p. 105), each line opening with «, becomes a paragraph
  a line; a person read it as verse or dialogue.
- **A couplet's number in the margin** (a numbered Masnavi): read into its half-line, which then spans the gutter;
  cut lines at the column's edge once the columns are known.
- **Two book pages on one PDF page** (Divan of Parvin 2002): needs spreads split first.
- **Chapter titles on a page of their own** (Bustan's باب): lines, not headings; one found twice.
- A wide gap inside a verse line is sometimes split as a column gap.
- **A half-line found as two boxes stays cut** when a short word's box overlaps the rest a little (`ppocr.rows`; an Arabic
  book of verse, 4 pages of 21). Allowing an overlap up to a share of the line's height joined them (letters wrong 1.85 ->
  1.48% there, no line changed on the regression's five books), but also joined couplets' margin numbers in a Masnavi.
  Decide with the couplet evaluation.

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
