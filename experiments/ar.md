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
