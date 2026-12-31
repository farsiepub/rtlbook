# Tomorrow 2006: its checked text

`book.json`'s `reference` names `tests/data/fa/tomorrow/reference.txt`, the story's ground truth there
([its README](../../../../tests/data/fa/tomorrow/README.md): what it is, why public domain), so the text is kept once.
`rtlbook regress` scores this book's output against it, letters and words wrong, when its text changes (the
snapshot tests keep the text as the baseline's, and so its score).

- **The text:** pages 2–11 of the 2006 retyping, rebuilt from the PDF's own stored text: the letters are exact, the
  gaps between words may differ from the print in places. The title page (page 1) isn't in it and isn't scored.
- **Why public domain:** author d. 1951; a retyping, no editor.

## Baseline (2026-12-30)

PP-OCRv6's lines read by ParisaOCR fa-0.2: 1 letter wrong of 15,531, words wrong 1.1%. Tesseract's whole pages, scored the
same way: 26 and 2.9% (the 91 of 0.21.0 counted the title page).
