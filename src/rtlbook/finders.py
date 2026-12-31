"""Line finders: a page's image in, its printed lines out, each a box (and its words' boxes where the finder gives
them), for a line reader (readers.py) to read one by one (`pipeline.read_lines`). `convert --finder` picks one:
PP-OCRv6 small (ppocr.py) is the only one today (DESIGN.md §3). Here: the slot, and the steps on a page's rows."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from typing import Protocol

from PIL import Image

from rtlbook import preprocess

Box = tuple[int, int, int, int]  # x0, y0, x1, y1 in the page's pixels


@dataclass(frozen=True)
class Word:
    """A piece of a row: a detector's box, or a run of its ink. `text`: none, or a mark to know it by (ppocr.split_rows)."""

    text: str
    x0: int
    x1: int
    y0: int
    y1: int


@dataclass(frozen=True)
class FoundLine:
    box: Box
    words: tuple[Box, ...] = ()  # its words' boxes, right to left, where the finder gives them


class Finder(Protocol):
    """What finds a page's lines. `limits`: the lowest and the highest box, in pixels at 300 dpi, it means as a line; the
    pipeline drops the others (specks, pictures) before the reader. Each finder's own: one's boxes are the ink's,
    another's grown around it. Optional: `pad`, (above and below, at each end) in pixels at 300 dpi around a line
    cut for reading, for a finder whose boxes are tight or already grown; pipeline.LINE_PAD if unset."""

    name: str
    limits: tuple[int, int]

    def find(self, image: Image.Image, rule: Box | None, gray: Image.Image | None = None) -> list[FoundLine]:
        """The lines of a binarized page, top to bottom, each split at column gaps (`columns`); `rule`: the rule above
        the page's notes, if it has one (pipeline.foot_rule); `gray`: the page before binarizing, for a finder that
        sees it so (a detector trained on page images)."""
        ...


MIN_GUTTER_LINES = 3  # a column gap must line up on at least this many lines...
MIN_GUTTER_SHARE = 0.2  # ...and on this share of the page's lines


def _wide_gaps(line: list[Word]) -> list[tuple[int, int, int]]:
    """(gap x0, gap x1, split index in reading order) for gaps much wider than the line's usual
    word spacing, or wider than the line is high. Words are in reading order (right to left), so a gap
    lies between word i-1 (right) and word i (left). A whole half-line of verse can be one word, so a line may have only one or two gaps: then there is no usual spacing, and a
    gutter (1.2-1.5 line heights in printed couplets) counts by the line's height."""
    gaps = [(b.x1, a.x0, i) for i, (a, b) in enumerate(zip(line, line[1:]), start=1) if a.x0 > b.x1]
    if not gaps:
        return []
    height = max(w.y1 for w in line) - min(w.y0 for w in line)
    widths = sorted(x1 - x0 for x0, x1, _ in gaps)
    typical = widths[len(widths) // 2] if len(gaps) >= 3 else float("inf")
    return [g for g in gaps if g[1] - g[0] > min(max(2.5 * typical, 20), height)]


def columns(lines: list[list[Word]]) -> list[list[Word]]:
    """Split rows of words, right to left, at column gaps: the two half-lines of a couplet. A wide gap counts as a column gap only where wide
    gaps line up across several lines: wide spaces in prose fall at random places."""
    cands = [(n, g) for n, line in enumerate(lines) for g in _wide_gaps(line)]
    need = max(MIN_GUTTER_LINES, MIN_GUTTER_SHARE * len(lines))
    cuts: dict[int, list[int]] = defaultdict(list)
    for n, (x0, x1, i) in cands:
        aligned = {m for m, (y0, y1, _) in cands if min(x1, y1) > max(x0, y0)}
        if len(aligned) >= need:
            cuts[n].append(i)
    out = []
    for n, line in enumerate(lines):
        start = 0
        for i in sorted(cuts.get(n, [])):
            out.append(line[start:i])
            start = i
        out.append(line[start:])
    return out


def _box(words: list[Word]) -> Box:
    return min(w.x0 for w in words), min(w.y0 for w in words), max(w.x1 for w in words), max(w.y1 for w in words)


def _shift(words: list[Word], dy: int) -> list[Word]:
    return [replace(w, y0=w.y0 + dy, y1=w.y1 + dy) for w in words]


def _with_foot(find, img, rule, found):
    """`found` (the page's lines), those under the foot rule found again on the strip below it, cut out alone with the
    rule taken out (`find(strip)`): the page's own lines there and the strip's compete, the widest in all win."""
    if rule is None:
        return found
    middle = lambda f: (_box(f)[1] + _box(f)[3]) / 2
    strip = preprocess.erase(img, [rule], pad=4).crop((0, rule[1], img.width, img.height))
    tries = [[f for f in found if middle(f) >= rule[3]]]
    tries.append([_shift(f, rule[1]) for f in find(strip)])
    best = max(tries, key=lambda fs: sum(_box(f)[2] - _box(f)[0] for f in fs))
    return [f for f in found if middle(f) < rule[3]] + best


WORD_GAP = 0.3  # a gap in a line's ink this many usual line heights wide is one between words


def _ink_words(strip, line: list[Word], left: int, top: int, height: float) -> list[Word]:
    """A line given as one box as its words: the runs of ink in its box apart by WORD_GAP line heights or more, each its ink's own box, right to left, so
    a couplet's two halves are found apart (`columns`) as in the page's other lines; none without ink. `left`, `top`:
    the strip's place on the page."""
    import numpy as np

    x0, y0, x1, y1 = _box(line)
    ink = np.asarray(strip.convert("L"))[y0 - top:y1 - top, x0 - left:x1 - left] < 128
    runs, start, gap = [], None, 0
    for x, on in enumerate(list(ink.any(axis=0)) + [False] * (round(WORD_GAP * height) + 1)):
        if on:
            if start is None:
                start = x
            gap, end = 0, x + 1
        elif start is not None:
            gap += 1
            if gap > WORD_GAP * height:
                runs.append((start, end))
                start = None
    words = []
    for a, b in runs:
        rows = np.flatnonzero(ink[:, a:b].any(axis=1))
        words.append(replace(line[0], x0=x0 + a, x1=x0 + b, y0=y0 + int(rows[0]), y1=y0 + int(rows[-1]) + 1))
    return sorted(words, key=lambda w: -w.x1)


class PPOCRv6Small:
    """PP-OCRv6 small (ppocr.Finder), imported only when used; it names itself without loading its model. It doesn't
    need the language."""

    def __new__(cls, lang: str = "fas") -> Finder:
        from rtlbook import ppocr

        return ppocr.Finder()

    @staticmethod
    def named(lang: str) -> str:
        from rtlbook import ppocr

        return ppocr.NAME


DEFAULT = "ppocrv6-small"
FINDERS = {  # each made for the book's OCR language(s)
    "ppocrv6-small": PPOCRv6Small,
}


def describe(name: str, lang: str) -> str:
    """The finder's name with its version, for report.json and the OCR cache key: without making it where it can
    name itself (`named`)."""
    if name not in FINDERS:
        raise ValueError(f"unknown line finder {name!r}: one of {', '.join(FINDERS)}")
    named = getattr(FINDERS[name], "named", None)
    return named(lang) if named else get(name, lang).name


def get(name: str, lang: str = "fas") -> Finder:
    if name not in FINDERS:
        raise ValueError(f"unknown line finder {name!r}: one of {', '.join(FINDERS)}")
    return FINDERS[name](lang)
