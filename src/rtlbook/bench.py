"""Measures shared by the regression and the tests: word gaps (spacing, spacing_long: the readers' comparison,
regress.compare_readers). Letters and words wrong are evaluate.compare's.

Until 0.22.0 this was the scorecard (`rtlbook bench`, `make bench SET=`): readers on 109 checked lines of a 1932
printing, whole pages, an exported PDF and the footnotes, kept in bench/results.jsonl. The readers' comparison on the
regression's own books replaced it (docs/DESIGN.md 4.10); its figures that explain a decision are in DESIGN.md 4.5.
"""

from __future__ import annotations

import difflib
from collections import Counter

from rtlbook import evaluate
from rtlbook.chars import ZWNJ
from rtlbook.languages import FARSI, Rules


def _gapped(text: str, rules: Rules = FARSI) -> tuple[str, list[str]]:
    """The text's letters (evaluate's normalization) and what follows each: "" (joined), "half" or "space"."""
    letters, gaps = "", []
    for word in text.split():
        first = True
        for part in word.split(ZWNJ):
            if not (ls := "".join(evaluate.words(part, rules=rules))):
                continue
            if gaps:
                gaps[-1] = "space" if first else "half"
            letters += ls
            gaps += [""] * len(ls)
            first = False
    return letters, gaps


def gap_errors(reference: str, text: str, rules: Rules = FARSI) -> Counter:
    """Where the letters line up, each place where one text has a space, a half-space or nothing and the other
    something else: counted by (the reference's, the text's), e.g. ("space", "half"): a half-space for a space."""
    rl, rg = _gapped(reference, rules)
    hl, hg = _gapped(text, rules)
    return Counter((rg[a + k], hg[b + k])
                   for a, b, size in difflib.SequenceMatcher(None, rl, hl, autojunk=False).get_matching_blocks()
                   for k in range(size - 1) if rg[a + k] != hg[b + k])


def spacing(reference: str, text: str) -> tuple[int, int]:
    """(spacing errors, gaps between words in the reference): where the letters line up, each place where one text
    has a space, a half-space or nothing and the other something else counts once."""
    return sum(gap_errors(reference, text).values()), sum(bool(g) for g in _gapped(reference)[1][:-1])


def gap_errors_long(reference: str, text: str, rules: Rules = FARSI) -> Counter:
    """gap_errors() for a whole book: the words lined up first (as evaluate.compare does), then gap_errors() on each
    stretch where they differ. Letters alone line up badly over a book (some 32 of them, each seen thousands of times)
    and slowly. Between two words that match, the gap is a space in both: never an error."""
    ref, hyp = reference.split(), text.split()
    errors = Counter()
    for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, ref, hyp, autojunk=False).get_opcodes():
        if tag != "equal":
            errors += gap_errors(" ".join(ref[a1:a2]), " ".join(hyp[b1:b2]), rules)
    return errors


def spacing_long(reference: str, text: str) -> tuple[int, int]:
    """spacing() for a whole book (gap_errors_long): (spacing errors, gaps between words in the reference)."""
    return sum(gap_errors_long(reference, text).values()), sum(bool(g) for g in _gapped(reference)[1][:-1])


def breaks(errors: Counter) -> dict[str, int]:
    """Word breaks of the wrong kind, each way: a half-space where the reference has a space (half_for_space: a word
    joined that is two, as a half-space rule can), a space where it has a half-space (space_for_half)."""
    return {"half_for_space": errors[("space", "half")], "space_for_half": errors[("half", "space")]}
