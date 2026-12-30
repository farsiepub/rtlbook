# Experiments in Farsi

Books: the regression's ([bench/regress](../bench/regress/README.md)), their scans pinned there. "Wrong" is counted on Buried
Alive 1963, which has a checked text: 90,802 letters, 23,626 words.

## Finding lines

### Margins around a line
*2026-12-29, running.* Do ParisaOCR's margins around a cut line, set by the page's line height, read better than today's fixed
8 and 12 pixels, with the neighbouring lines painted out or not?

### Line finders
*2026-12-29.* Does a text detector find a scan's lines better than Tesseract's layout?
**Tested on:** the regression's five scans (525 pages) and the 1932 Three Drops' tilted pages 110, 124, 134, 150; reader fa-0.1.
Tesseract 5.3.0; PP-OCRv5 mobile, SHA-256 `6e58ad7b…0ef67af85e`; PP-OCRv6 small, `090f04ab…1ef44e1ff94f`.

![Line finders: PP-OCRv6 small gets the fewest letters wrong (334, Tesseract 365) and cuts hardly any (2 lines, Tesseract 23), but gets 23 of 30 note marks right where Tesseract gets 26, and takes twice as long, 0.33 seconds a page](charts/fa-line-finders.svg)

Words wrong are level (2,078, 2,074, 2,078); most memory 414 MB with Tesseract, 528 and 514 with the detectors.
**Decision:** v6 small goes into the margins trial; the engine's finder is open until then. The detectors mend five titles and
find all 23 lines of the tilted pages; three fewer marks and a lost title page (Buried Alive 97) hold them back.
**Not checked:** by eye, Golestan's marks and the pages where only one side finds lines (Golestan 53, Three Drops 146, 177).

### Joining cut lines
*2026-12-29.* Tesseract's layout sometimes cuts a printed line in two, even through a word. Can the boxes be joined?
**Tested on:** all six regression books, Tesseract 5.3.0 and ParisaOCR fa-0.1. Letters wrong went from 365 to 360; two places
changed in the typeset scans, both mended, and six in the handwritten Blind Owl, two for the worse.
**Decision:** on hold on its own branch, only for Tesseract: PP-OCRv5's and v6's lines leave it nothing to join in prose. Joining
stray specks to their line was dropped: it mended one title but spoiled a word and a note.
**Look again** if Tesseract stays the finder. **Not checked:** the pairs it finds in Golestan with v5 and v6.

## Reading

### ParisaOCR fa-0.2
*2026-12-29.* Is ParisaOCR's new model better than today's fa-0.1?
**Tested on:** Buried Alive and Golestan 1937 (pp. 30–60), with each finder above. fa-0.2: SHA-256 `a0d39efd…e458437c0bee5`;
fa-0.1: `994b9627…67a221a3601ba`.

![ParisaOCR fa-0.2 gets more words wrong than fa-0.1 with every finder's lines (2,171 against 2,078 with Tesseract's) and joins more, but links more of Golestan's notes (177 against 157)](charts/fa-parisaocr-02.svg)

A word list helps both alike (1,996 and 2,091 words wrong, engine 0.27.0). fa-0.2 reads about five times faster.
**Decision:** the reader stays fa-0.1, fa-0.2 isn't in 0.28.0: it joins words, and the full regression would fail it.
**Not checked:** the other books. **Look again** once finder and margins are chosen, or with a new ParisaOCR model.

## Layout and paragraphs

### Paragraphs by their indent
*2026-12-29, not measured yet.* Does the print's own indent start paragraphs better than today's guess from words that open like
speech? That guess makes 33 of Buried Alive's 44 extra breaks. Decided: a turn of speech set in like a paragraph is one.

### A layout model
*2026-12-14.* Can a model mark headings, notes and couplets better than the engine's rules?
**Tested on:** Ketab OCR 1.8.1's `book/layout.onnx`, 172 MB, SHA-256 `64adb853…9d0a565d`, on Golestan's five hand-marked pages and a
few hard pages. Ketab's pipeline, its own reading included, found 6 of 29 notes, the engine 28; 2–6 seconds a page.
**Decision:** not used. **Not checked:** titles and running heads over whole books.
**Look again** if titles or notes are still a main weakness after the line finder, or when a smaller, faster model appears.
