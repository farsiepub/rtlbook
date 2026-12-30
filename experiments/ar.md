# Experiments in Arabic

## Reading

### Readers
*2026-12-29, open; two more readers are being read.* Does an open line reader read printed Arabic better than Tesseract?
**Tested on:** 91 pages against Arabic Wikisource's proofread text: Gibran 1908, Zaydan 1923, Taha Hussein 1926 (scans), al-Jahiz
in Hindawi's 2021 edition, Morocco's 1996 constitution (exported). Tesseract 5.3.0 found the lines. SHA-256: its `ara`
`ab9d157d…24335896`, Waraqa v1 `4b365feb…ee3b65d5`, PP-OCRv5 Arabic mobile `799113eb…52a59110`.

![Words wrong in Arabic: Waraqa v1 gets the fewest wrong on all but the constitution, 23% of Gibran where Tesseract gets 46%; on the constitution Tesseract is best at 0.8%; the Farsi reader ParisaOCR gets 47 to 68% wrong](charts/ar-readers.svg)

Old print runs high for all: the proofread texts use today's spellings.
**Licences, read on 2026-12-29:** all are marked Apache-2.0. Waraqa's pages name two training sets, `alielfilali01/Hindawi-Books-dataset`
(its page: CC BY-NC 4.0; Waraqa took some Hindawi text from it, so the al-Jahiz panel may favour it) and
`freococo/ocr_arabic_books` (its page, last changed on 2026-12-20: CC BY-NC-ND 4.0).
**Decided:** each language has its own reader, chosen by tests in it; Arabic starts with Tesseract. **Open:** its model, to be
chosen on results. **Not checked:** speed, other finders, titles, notes. **Look again** when PG-OCR Arabic v1 and Waraqa Turath H96 have been read.
