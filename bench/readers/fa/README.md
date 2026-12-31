# Farsi readers on the same book

Each reader converts the same scan with `convert` (as the scan reader, `--scan-reader`) and is scored against the
same checked text: *Buried Alive* 1963, pages 9–126, against [its text](../../regress/fa/buried-alive-1963/README.md) (90,802
letters, 23,626 words), on 2026-12-17. The default reader, ParisaOCR, is drawn in colour and named; it gives the same
figures as the release record of 0.21.0. Fewer is better in all four.

- **Letters wrong** ignore spaces and half-spaces; **words wrong** count a word joined to its neighbour or split in
  two; **word gaps wrong** count only those (spaces, half-spaces). A checked text made from one reader's output, then
  checked by a person, can lean toward that reader in word gaps: its letters were checked against the printed page,
  its gaps less surely.
- **Seconds a page** come from one machine, two pages at a time: they compare the readers with each other, not with
  other machines or with the releases' figures.
- Bina's weights are non-commercial (CC BY-NC 4.0): it is measured, never shipped. Readers measured before and not
  used, with their figures: `git show 9fb3150:docs/HISTORY.md` §4.5.

![Letters wrong, Farsi](charts/letters-wrong.svg)

![Words wrong, Farsi](charts/words-wrong.svg)

![Word gaps wrong, Farsi](charts/word-gaps-wrong.svg)

![Seconds a page, Farsi](charts/seconds-a-page.svg)

**Why the default is not the shortest letters bar.** Ketab OCR gets a few letters fewer wrong, but it joins words
(more words and word gaps wrong), it reads footnote numbers and marks poorly, and it is behind on 1932 type (0.80% letters wrong on the
scorecard's lines, ParisaOCR 0.60%; the same record, §4.5). It is about four times faster.

How to read the numbers: [bench/README.md](../../README.md). Written by `make compare-readers`: a record a reader
(`<reader>.json`) and the charts; this page by hand.
