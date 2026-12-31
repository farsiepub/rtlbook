# Experiments

What was tried on the engine, kept or dropped, so nobody has to try it twice: [Farsi](fa.md), [Arabic](ar.md).
How the engine works: [DESIGN.md](../docs/DESIGN.md). What's still to do: [ROADMAP.md](../docs/ROADMAP.md).

An entry is short, 15 lines at most, newest first, under the language it was tested in: the question; what it was tested
on, with model versions or checksums, so it can be repeated; the figures that decided, as a chart (`charts/charts.py`, `make experiments`); the decision and its date, or
*open*; what wasn't checked; when to look again. The regression's own numbers stay in [bench/](../bench/README.md).

## By model

| Model | Part | Farsi | Arabic |
|---|---|---|---|
| Tesseract 5.3.0's layout | Finds lines | `--finder tesseract` ([trial](fa.md#line-finders)) | `--finder tesseract` |
| PP-OCRv6 small | Finds lines | **In use** ([scans](fa.md#line-finders), [exported PDFs](fa.md#exported-pdfs)) | **In use** ([trial](ar.md#readers)) |
| PP-OCRv5 mobile | Finds lines | Not taken further ([trial](fa.md#line-finders)) | – |
| ParisaOCR fa-0.1 | Reads | **In use**, scans ([trial](fa.md#parisaocr-fa-02)) | Not used ([trial](ar.md#readers)) |
| ParisaOCR fa-0.2 | Reads | **In use**, exported PDFs ([trial](fa.md#exported-pdfs)); not scans yet ([trial](fa.md#parisaocr-fa-02)) | – |
| PG-OCR Persian v1 | Reads | Not in 0.28.0 ([trial](fa.md#pg-ocr-persian-v1)) | – |
| Tesseract 5.3.0 | Reads | `--reader tesseract` or `page` ([numbers](../bench/readers/fa/tesseract.json)) | `--reader tesseract` or `page` ([trial](ar.md#readers)) |
| PG-OCR Arabic v1 | Reads | – | **In use** ([trial](ar.md#readers)) |
| Waraqa v1 | Reads | – | Backup ([trial](ar.md#readers)) |
| Waraqa Turath H96 | Reads | – | Not chosen ([trial](ar.md#readers)) |
| PP-OCRv5 Arabic mobile | Reads | – | Not chosen ([trial](ar.md#readers)) |
| Ketab OCR v10 | Reads | Not used ([numbers](../bench/readers/fa/ketab.json)) | – |
| Bina 0.4 | Reads | Not used, CC BY-NC 4.0 ([numbers](../bench/readers/fa/bina.json)) | – |
| Ketab OCR's layout model | Marks headings, notes | Not used ([trial](fa.md#a-layout-model)) | – |
