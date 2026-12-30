# Experiments in Farsi

Books: the regression's ([bench/regress](../bench/regress/README.md)), their scans pinned there. "Wrong" is counted on Buried
Alive 1963, which has a checked text: 90,802 letters, 23,626 words.

## Finding lines

### Margins around a line
*2026-12-29.* Do margins set by the page's line height read better than today's fixed 12 pixels at a line's ends and 8 above
and below?
**Tested on:** Buried Alive 1963 and Three Drops 1962, lines found by v6 small, read by fa-0.1. Wider: 0.4 of the line
height at the ends and half that above and below (about 40 and 20 pixels), the neighbouring lines painted out or left.

![Margins: with PP-OCRv6 small's lines, today's margins get 334 letters wrong and both wider ones 370; Tesseract's lines give 365](charts/fa-margins.svg)

The wider margins also lose a few more note marks in a small check, and a title in Three Drops (PDF 125) as a heading, though
it's read the same.
**Decision (2026-12-29):** today's margins stay, the wider ones read worse, and don't bring back the note marks lost with v6.
**Not checked:** by eye against the scans; narrower margins; why that title is lost.

### Line finders
*2026-12-29.* Does a text detector find a scan's lines better than Tesseract's layout?
**Tested on:** 0.27.0's four regression scans (494 pages) and the 1932 Three Drops' tilted pages 110, 124, 134, 150; reader fa-0.1.
Tesseract 5.3.0; PP-OCRv5 mobile, SHA-256 `6e58ad7b…0ef67af85e`; PP-OCRv6 small, `090f04ab…1ef44e1ff94f`.

![Line finders: PP-OCRv6 small gets the fewest letters wrong (334, Tesseract 365) and cuts hardly any (2 lines, Tesseract 23), but takes twice as long, 0.33 seconds a page](charts/fa-line-finders.svg)

Words wrong are level (2,078, 2,074, 2,078).
**Decision (2026-12-30):** v6 small finds the lines of scans from 0.28.0; v5 isn't taken further. The detectors mend five
titles and find all 23 lines of the tilted pages, where a person judging the scan preferred v6's reading in 24 lines and Tesseract's in
13 (2026-12-30). A lost title page (Buried Alive 97) is back since v6 has its own height
limits. A whole conversion takes 814 MB with v6, 503 with Tesseract.
**Built in, with its own limits and the title rules that go with it:** Buried Alive 323 letters wrong, 2,074 words, 1,112 word gaps
(Tesseract 365, 2,078, 1,097). All 801 changed lines of the three typeset books against the scan: v6 closer in 469, Tesseract in 285,
neither in 36, unsure 11 (judged by the assistant, spacing mostly). Of the 25 changed titles, notes, lines and unsure places a person
judged v6 closer in 15, Tesseract in 3, neither in 3, and left 4 open. Neither book that counts a note fewer lost one: they were junk
and an item of a list. Against proofread Wikisource texts, partly of other printings, so only the differences count:

| | Buried Alive | Three Drops | Stray Dog |
|---|---|---|---|
| places with wrong letters, Tesseract \| v6 | 73 \| 48 | 359 \| 339 | 2,138 \| 2,118 |
| spaces and half-spaces, Tesseract \| v6 | 1,149 \| 1,173 | 2,061 \| 1,958 | 908 \| 878 |

**Note marks and tighter cuts (2026-12-30):** 38 pages of Neyrangestan 1963, 56 notes. The reader scales a cut to one height, so v6's
taller boxes give it smaller raised digits; two tighter cuts were tried for that:

| | Tesseract | v6 | v6, no margin above and below | v6, trimmed to the ink |
|---|---|---|---|---|
| notes found, of 56 | 55 | 55 | 55 | 55 |
| marks linked | 39 | 33 | 24 | 32 |
| usual cut, pixels high | 103 | 121 | 105 | 104 |
| Buried Alive, letters \| words wrong | 365 \| 2,078 | 323 \| 2,074 | 335 \| 2,105 | 347 \| 2,115 |

As high as Tesseract's, the cuts don't bring the marks back: height isn't the cause, which is unknown. Seven marks read from
Tesseract's lines are missed with all three v6 cuts. **Decision:** v6's cuts stay, the fewer links a known cost of 0.28.0. **Look again**
with the next reading model, before Tesseract leaves the engine.
**Weak spots:** a publisher's name in hand lettering, misread (Three Drops), « before a dash read as a comma, some words split in two.
**Not checked:** by eye, the handwritten Blind Owl, unreadable with either (it left the regression for that).

### Joining cut lines
*2026-12-29.* Tesseract's layout sometimes cuts a printed line in two, even through a word. Can the boxes be joined?
**Tested on:** the regression's books, Tesseract 5.3.0 and ParisaOCR fa-0.1. Letters wrong went from 365 to 360; two places
changed in the typeset scans, both mended, and six in the handwritten Blind Owl, two for the worse.
**Decision (2026-12-30):** dropped: PP-OCRv6 finds scans' lines now, and its lines leave nothing to join in prose. Joining stray
specks to their line was dropped before: it mended one title but spoiled a word and a note.

## Reading

### PG-OCR Persian v1
*2026-12-29.* Does PG-OCR Persian read Farsi better than today's ParisaOCR fa-0.1?
**Tested on:** Buried Alive, on the lines of its saved pages. `loay/pg-ocr-persian-v1` at `5d74f08`, `model_int8.onnx`,
SHA-256 `d1429d8b…8ecba7d55774e`; Apache-2.0, training material not stated.

![PG-OCR Persian gets a little more wrong than ParisaOCR fa-0.1 through the engine: 391 letters against 365, 2,133 words against 2,078, 1,128 word gaps against 1,097](charts/fa-pg-ocr-persian.svg)

As read, before the engine's steps, PG-OCR has fewer letters wrong (1,355 against 1,503). On the wrong confidence scale the engine
dropped three real lines as running heads (445 letters wrong); the chart has its confidence matched to fa-0.1's on this same book.
**Decision:** ParisaOCR stays for 0.28.0. **Not checked:** its word list, speed, other books. The checked text started from a
ParisaOCR reading, so it may lean ParisaOCR's way.
**Look again** after 0.28.0, once each reader sets its own confidence scale, with the full regression in CI.

### ParisaOCR fa-0.2
*2026-12-29.* Is ParisaOCR's new model better than today's fa-0.1?
**Tested on:** Buried Alive, with each finder above. fa-0.2: SHA-256 `a0d39efd…e458437c0bee5`; fa-0.1:
`994b9627…67a221a3601ba`.

![ParisaOCR fa-0.2 gets more words wrong than fa-0.1 with every finder's lines (2,171 against 2,078 with Tesseract's) and joins more words (117 against 62)](charts/fa-parisaocr-02.svg)

A word list helps both alike (1,996 and 2,091 words wrong, engine 0.27.0). fa-0.2 reads about five times faster, and read more
note marks in a small check.
**Decision:** the reader stays fa-0.1, fa-0.2 isn't in 0.28.0: it joins words, and the full regression would fail it.
**Not checked:** the other books. **Look again** after 0.28.0, now that finder and margins are chosen: the note marks
it reads in Neyrangestan first ([ROADMAP](../docs/ROADMAP.md)); or with a new ParisaOCR model.

### Exported PDFs
*2026-12-30.* Can exported PDFs go the scans' way, PP-OCRv6 small's lines read by ParisaOCR fa-0.2, in place of Tesseract's whole pages?
**Tested on:** seven books that aren't public, picked at random, 40 pages each. Three have stored text that rebuilds cleanly, a
fourth (a decorative font) roughly:

| Letters wrong | Tesseract | PP-OCRv6 and fa-0.2 | of |
|---|---|---|---|
| C | 1,455 | 531 | 32,045 |
| D | 231 | 44 | 30,177 |
| E | 173 | 48 | 53,769 |
| F, decorative | 6,797 | 1,656 | 16,032 |

Tomorrow, the regression's: 26 to 1 of 15,531. Speed the same (2.4 and 2.3 seconds a page); memory 2.1 GB against 0.9 with a page worker on every CPU. Joined words up a little (C 715 to 828), words wrong down all the same.
**Mended on the way:** lines lost beside or under a watermark; a list taken for notes; 26 good lines dropped at pages' edges for
low confidence. A looser box threshold brought none of the watermark's lines back. Whitening pale areas did, but on two scans on
dark paper it lost 24 rows, so exported PDFs only.
**Confidence:** on fa-0.1's scale a right "2- title" got 17 and was no heading. fa-0.2 now has its own (`readers.ParisaOCR02.SCALE`),
matched to Tesseract's by letters wrong on C, D and E (its 98 to 72, 95 to 60, 93 to 52). In the eight books, 6,630 lines, two
changed: that title is back, a stray mark is left out.
**Decision:** the default for exported Farsi PDFs. **Not checked:** the other three books' letters (their stored text is scrambled).

### Note marks in Neyrangestan
*2026-12-30.* Which finder and reader link most of its 56 notes? fa-0.1: 33 on PP-OCRv6's lines, 39 on Tesseract's. fa-0.2: 44 on
either. **Decision:** with fa-0.2, `--finder tesseract` is no longer needed for notes; scans get fa-0.2 only once the whole
regression says so.

## Layout and paragraphs

### Paragraphs by their indent
*2026-12-30.* Does the print's own indent start paragraphs better than a guess from words that open like speech?
**Tested on:** the regression's books and the handwritten Blind Owl, from their saved pages (v6 small, fa-0.1).
Buried Alive against its checked text (356 paragraphs): extra breaks 43 to 25, missed 12 to 15. With a person's answers on its
doubtful places nothing is extra or missed, but those answers mostly rest on the indent, which the rule itself looks at.
Breaks added and taken out: Three Drops 59 and 18, Stray Dog 54 and 50, Tomorrow 7 and 8, Blind Owl none. Letters,
titles and notes are the same. The assistant looked at all 197 not judged before on the scans: 191 right, 6 unsure. A person, with
the assistant's suggestions in view, backed the new rule in 9 of 10 random places; of the 6 unsure ones, the old in 5, 1 open.
Neyrangestan, joined later: 10 added, 9 taken out, 18 right on the scan and 1 unsure, a couplet's second half set in (PDF 35).
**Decision (2026-12-30):** in 0.28.0. A turn of speech set in like a paragraph is one. Accepted: a line set in though its sentence
goes on starts a paragraph (Three Drops, PDF 68 and 149). A song's lines (Stray Dog, PDF 105) wait for verse in prose.
**Not checked:** a book that sets its paragraphs apart by blank lines.

### A layout model
*2026-12-14.* Can a model mark headings, notes and couplets better than the engine's rules?
**Tested on:** Ketab OCR 1.8.1's `book/layout.onnx`, 172 MB, SHA-256 `64adb853…9d0a565d`, on a few pages.
It was no better than the engine on notes in this small check, and takes 2–6 seconds a page.
**Decision:** not used. **Not checked:** titles and running heads over whole books.
**Look again** if titles or notes are still a main weakness after the line finder, or when a smaller, faster model appears.

## Inspect

### The script check
*2026-12-30.* Can the reader's own text tell a book in another language, in place of Tesseract's script detection?
**Tested on:** 20 PDFs (7 Farsi, 4 Arabic, 2 Urdu, 2 Hebrew, 3 English, 2 Russian), the two to six pages today's check samples;
Tesseract's lines, read by ParisaOCR fa-0.1. Today's check lets all four Arabic PDFs through and stops a Farsi one of pictures.
- **Alphabet:** 98% or more of the letters are Arabic script on Farsi, Arabic and Urdu, 1.3% at most on the others.
- **پ چ ژ گ,** which Arabic lacks and Urdu has: 1.2% or more of the letters in five Farsi books (490 pages), 0.54% at most on 91
  Arabic pages. Limit tried: 0.8%.
- **Confidence** alone fails: ParisaOCR reads English as surely as Farsi (94–100), handwritten Farsi at 78.5.

**Tried again (2026-12-30),** the same limits, 46 new PDFs, PP-OCRv6's lines and fa-0.2: 33 Farsi go on (2.1% or more of پ چ ژ گ), 5
Arabic are told apart (0.4% at most; one page alone had 1.0%), Hebrew, Russian and English are stopped. Urdu, Pashto and one of two
Ottoman books pass as Farsi. Tesseract's check let 4 of the 5 Arabic through. All six pages sampled gave the same answers.
**Decision:** the alphabet and the four letters replace Tesseract's check for Farsi, on two pages, more up to six until 300 letters
are read. The conversion uses the pages read. Confidence isn't used: `convert` warns of it after reading.
**Not checked:** exported PDFs in other languages, beyond the first trial's five.
