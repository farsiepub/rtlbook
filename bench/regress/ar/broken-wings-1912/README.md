# The Broken Wings 1912: its checked text

`reference.txt`: what `rtlbook regress` scores this book's letters against (`reference` and `scored` in `book.json`).

- **The book:** الأجنحة المتكسرة (The Broken Wings), Kahlil Gibran, a novel; first edition, New York 1912. PDF pages 7–152,
  the whole novel.
- **The text:** this engine's reading (PG-OCR Arabic v1), compared word by word with Wikisource's proofread text. The
  assistant looked at the scan wherever they differ, 502 places without page numbers and alef's hamza, and corrected
  81. Spelled as printed, a printer's mistake included; Wikisource only pointed to the places.
- **A person's check (2026-12-31)** against the scan: the 24 places the assistant couldn't settle (4 then settled by the
  sentence and the size of a mark); 30 picked at random from the rest, 29 the same and one they couldn't tell; 8 of 8 random
  lines where both texts agree.
- **Letters only:** its spacing and punctuation came from this engine, and so did alef's hamza, most of which this print
  leaves out. A misreading that is also in Wikisource isn't counted.
- **Left out:** page numbers, stamps and the handwriting beside the 11 chapter titles; the one printed note is at the
  end, not scored.
- **Why public domain:** author d. 1931; no one else's preface, notes or drawings on these pages (all looked at).

## Numbers (2026-12-31)

242 letters wrong of 74,720 (0.32%): 92 misread (0.12%), and 150 that aren't the book's, read from handwriting and stamps.
Paragraph breaks (watched): 6 missed and 1 extra of 301. Its chapter titles aren't found as headings.

**On GitHub's processors** 26 paragraphs read slightly differently, 243 letters wrong: PG-OCR's int8 model isn't exact from one
kind of processor to another, as the Farsi books' reader was. So a letter or two more there is no change of the engine.
