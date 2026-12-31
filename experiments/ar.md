# Experiments in Arabic

## Reading

### Readers
*2026-12-30.* Does an open line reader read printed Arabic better than Tesseract?
**Tested on:** 91 pages of five books against Arabic Wikisource's proofread text, whose modern spellings raise every reader's
figures on old print; lines found by Tesseract 5.3.0. SHA-256: its `ara` `ab9d157d…24335896`, PP-OCRv5 Arabic mobile
`799113eb…52a59110`, PG-OCR Arabic v1 int8 `c060c86d…c5fa5526`, Waraqa v1 `4b365feb…ee3b65d5`, Waraqa Turath H96 `5a84172c…08bf8982`.

![Words wrong in Arabic: PG-OCR Arabic v1 gets the fewest wrong on four of five books, 18% of Gibran where Tesseract gets 46%, and is level with Waraqa v1 on the fifth; it takes 5.3 seconds a page, Waraqa 2.6, Tesseract 1.4](charts/ar-readers.svg)

**As EPUBs,** PG-OCR's three scans have 54, 53 and 44% of words wrong with today's Farsi clean-up; 19, 18 and 10% without its
letter unification and hamza-to-comma repair. Titles, notes and paragraphs aren't there yet.
**Licences, read on 2026-12-29:** all are marked Apache-2.0. PG-OCR's training isn't stated. Waraqa's names two sets,
`alielfilali01/Hindawi-Books-dataset` (CC BY-NC 4.0; it may favour Waraqa on al-Jahiz, a Hindawi edition) and
`freococo/ocr_arabic_books` (CC BY-NC-ND 4.0). Turath, trained on from Waraqa, adds a set with no source or licence stated.
**With PP-OCRv6's lines** (2026-12-30, the same pages): 2.31% of letters wrong, against 2.72% with Tesseract's.
**Confidence:** 93 and up, 1–2% of letters wrong; under 90, most, but on only 37 lines, so its scale is rough there.
**Decision (2026-12-30):** PG-OCR Arabic reads scans and exported PDFs, on PP-OCRv6's lines; Waraqa v1 is the backup.
**Not checked:** clean modern scans, scans with many notes. **Look again** when a new model appears.

### The language check
*2026-12-30.* Can the reader's own text tell that a book named Arabic isn't, as it does for Farsi?
**Tested on:** 7 Arabic books and 19 Farsi ones, six sampled pages each, read by PG-OCR Arabic v1 on PP-OCRv6's lines. Share of the
Arabic-script letters, on the pages the check reads (two, more until 300 letters):

| Sign | Arabic | Farsi, printed | Farsi, one handwritten book |
|---|---|---|---|
| ة | 1.27–4.49% | 0–0.53% | 0% |
| پ چ ژ گ | 0% | 0.75–3.87% | 0.34% |

- **ة under 0.8%** is right on all 26 books, whichever of their six pages come first; single pages reach 0.63% in Farsi and
  start at 0.87% in Arabic.
- **پ چ ژ گ,** alone (0.3% or more) or with ة, is as good on print, but misses the handwritten book in most page orders, and
  0.3% is only three letters in a thousand.
- **Farsi's ی and ک** are no sign: the reader writes neither, on any book.
- **Other alphabets:** made-up English, Hebrew and Russian pages are told apart, as Tesseract's check did.

**Decision:** ة alone, at 0.8%, the simpler rule.
**Not checked:** a modern Arabic novel, Urdu, old print that leaves the dots off ة (it would be called not Arabic).
**Look again** when an Arabic book is told it doesn't fit.

### A whole novel: what is misread
*2026-12-31.* *The Broken Wings* (1912), 146 pages, PG-OCR Arabic v1 on PP-OCRv6's lines, against its
[checked text](../bench/regress/ar/broken-wings-1912/README.md): 0.12% of letters misread, in 81 places. 46 of them are only dots:

| Dots | Places | |
|---|---|---|
| Real dots missed | 26 | Mostly two dots set one above the other, read as one: ي as ب, ت as ن |
| A speck read as a dot | 17 | Mostly in the bowl of ح; 12–45% of a usual dot's size here |
| Other | 3 | |

- **Wikisource's proofread text** differs from the print in far more places (375 where the reader is right), so it can't be
  the checked text by itself.
- **Handwriting and stamps** add more wrong letters (150) than the print does (92).

**Decision:** nothing in the engine for one book; dropping specks by size could drop real dots.
**Not checked:** whether Waraqa v1 reads these 81 places better.
**Look again** when a second Arabic book shows the same.
