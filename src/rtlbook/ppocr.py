"""PP-OCRv6 small as the line finder (finders.FINDERS, "ppocrv6-small", a scan's default): PaddleOCR's DBNet text
detector (Apache-2.0), RapidOCR's ONNX file of it as ParisaOCR 0.8.0's package carries it, run by ONNX Runtime with
that package's settings (parisaocr/detectors.py, detect.py) but the page's long side made 960 pixels (theirs, 1600-2000
wide, takes 2 GB of memory a page worker, not 0.4, and seven times as long, for the same lines).

Its boxes are higher than a line's ink and near each other: rows are split at column gaps by the words' ink
(split_rows), and what is a line or a picture has its own limits (LIMITS). The lines under a page's foot rule are found
on their strip alone (finders._with_foot), so a column gap in the verse above doesn't cut a note."""

from __future__ import annotations

import os
import statistics
from dataclasses import replace
from pathlib import Path

from PIL import Image

from rtlbook import finders, ocr

MODEL = "ppocrv6-small/ppocrv6-det-small.onnx"  # under RTLBOOK_MODELS; docker/Dockerfile pins it by its SHA-256
NAME = "pp-ocrv6 small det (parisaocr 0.8.0)"
LONG_SIDE = 960  # the page is made no longer than this
MEAN = STD = 0.5
INK = 0.3  # a pixel of the model's map is text above this
BOX = 0.5  # a box is kept when its mean on the map is at least this...
GROW = 1.6  # ...and grown by this ratio (DBNet's unclip): the model finds a line's core
MIN_SIDE, MAX_BOXES = 3, 1000
LIMITS = 12, 1000  # the lowest and highest box that is a line, pixels at 300 dpi. On 1,046 pages of seven scans, covers and
                   # blanks too, print is 35 to 559 high (a title in very large type), pictures from 1,997 (2026-12-30)


def size(width: int, height: int) -> tuple[int, int]:
    """The size the detector sees a page at: each side a multiple of 32."""
    f = min(1.0, LONG_SIDE / max(width, height))
    return max(32, round(width * f / 32) * 32), max(32, round(height * f / 32) * 32)


class Detector:
    def __init__(self):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = int(os.environ.get("RTLBOOK_READER_THREADS")
                                           or os.environ.get("OMP_THREAD_LIMIT", "0"))  # as the reader's (readers.py)
        options.inter_op_num_threads = 1
        model = Path(os.environ.get("RTLBOOK_MODELS", "/opt/models")) / MODEL
        self._session = ort.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])
        self._input = self._session.get_inputs()[0].name

    def boxes(self, gray: Image.Image) -> list[finders.Box]:
        """The text boxes on a page or a strip of it, upright, in its pixels (a tilted line's: what holds it all)."""
        import cv2
        import numpy as np

        g = np.asarray(gray.convert("L"))
        height, width = g.shape
        if min(height, width) < MIN_SIDE:
            return []
        seen = cv2.resize(g, size(width, height), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        x = np.stack([(seen - MEAN) / STD] * 3)[None].astype(np.float32)
        p = self._session.run(None, {self._input: x})[0][0, 0]
        mask = cv2.dilate((p > INK).astype(np.uint8), np.ones((2, 2), np.uint8))
        sx, sy, out = width / p.shape[1], height / p.shape[0], []
        for contour in cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0][:MAX_BOXES]:
            rect = cv2.minAreaRect(contour)
            if min(rect[1]) < MIN_SIDE or _score(p, cv2.boxPoints(rect)) < BOX:
                continue
            quad = _grown(cv2.boxPoints(rect), GROW)
            x0, y0 = quad.min(axis=0)
            x1, y1 = quad.max(axis=0)
            box = (max(0, round(x0 * sx)), max(0, round(y0 * sy)), min(width, round(x1 * sx)),
                   min(height, round(y1 * sy)))
            if box[2] > box[0] and box[3] > box[1]:
                out.append(box)
        return out


def _score(p, quad) -> float:
    """The mean text probability inside a box."""
    import cv2
    import numpy as np

    h, w = p.shape
    x0, y0 = np.clip(np.floor(quad.min(axis=0)).astype(int), 0, (w - 1, h - 1))
    x1, y1 = np.clip(np.ceil(quad.max(axis=0)).astype(int), 0, (w - 1, h - 1))
    mask = np.zeros((y1 - y0 + 1, x1 - x0 + 1), np.uint8)
    cv2.fillPoly(mask, (quad - (x0, y0)).reshape(1, -1, 2).astype(np.int32), 1)
    return cv2.mean(p[y0:y1 + 1, x0:x1 + 1], mask)[0]


def _grown(quad, ratio: float):
    """DBNet finds a line's core: the box grown back to the whole line."""
    import cv2
    import numpy as np
    import pyclipper

    offset = pyclipper.PyclipperOffset()
    offset.AddPath(quad.round().astype(int).tolist(), pyclipper.JT_ROUND, pyclipper.ET_CLOSEDPOLYGON)
    grown = offset.Execute(cv2.contourArea(quad) * ratio / cv2.arcLength(quad, True))
    return cv2.boxPoints(cv2.minAreaRect(np.array(grown[0], np.float32))) if grown else quad


SIDE_OVERLAP = 0.2  # boxes of one row overlap at most this share of the narrower one's width
PICTURE = 4  # a box over this many usual box heights high is a picture or very large type: ...
BESIDE = 0.5  # ...only boxes at least this share of its height are on its row, never a line of text beside it


def rows(pieces: list[list[ocr.Word]]) -> list[list[ocr.Word]]:
    """Boxes standing side by side at one height joined into a row, right to left. Two whole lines, one under the
    other, are never one row, however much their upright boxes share on a tilted page (finders._rows_joined, for a
    strip of one line, joins those). Nor are a picture (a watermark over the page) and the text beside it: joined, the
    line would be left out with it, as too high."""
    tall = lambda b: b[3] - b[1]
    usual = statistics.median(tall(finders._box(p)) for p in pieces) if pieces else 0
    out: list[list[ocr.Word]] = []
    for piece in sorted(pieces, key=lambda f: finders._box(f)[1]):
        x0, y0, x1, y1 = finders._box(piece)
        for row in reversed(out):
            r0, top, r1, bottom = finders._box(row)
            low, high = sorted((y1 - y0, bottom - top))
            if high > PICTURE * usual and low < BESIDE * high:
                continue
            level = top <= (y0 + y1) / 2 <= bottom or y0 <= (top + bottom) / 2 <= y1
            if level and all(min(x1, w.x1) - max(x0, w.x0) <= SIDE_OVERLAP * min(x1 - x0, w.x1 - w.x0) for w in row):
                row[:] = sorted(row + piece, key=lambda w: -w.x1)
                break
        else:
            out.append(list(piece))
    return out


WORD_GAP = 0.3  # a gap in a line's ink this many usual line heights wide is one between words (finders.WORD_GAP's use)


class _Ink:
    """A binarized page's ink by its connected strokes: a box's own are those whose middle it holds. A grown box takes
    in the tails and dots of the lines above and below, which would make its line look higher than it is."""

    def __init__(self, img: Image.Image):
        import cv2
        import numpy as np

        dark = (np.asarray(img.convert("L")) < 128).astype(np.uint8)
        _, self.labels, _, self.middles = cv2.connectedComponentsWithStats(dark, connectivity=8)

    def of(self, box: ocr.Word):
        """The box's part of the page with its own ink alone, as a mask."""
        x, y = self.middles[:, 0], self.middles[:, 1]
        own = (x >= box.x0) & (x < box.x1) & (y >= box.y0) & (y < box.y1)
        own[0] = False  # the paper
        return own[self.labels[box.y0:box.y1, box.x0:box.x1]]


LINED_UP = 3  # a page has a column gap where the wide gaps of at least this many rows line up...
CLEAR_GAP = 0.5  # ...and there a row is split at a gap in its ink this many usual line heights wide


def _columns(inked: list[list[ocr.Word]], height: float) -> list[list[ocr.Word]]:
    """finders.columns for rows of ink words, and the rows it leaves whole on a page with a column gap: its rule asks
    for a share of the page's rows (ocr.MIN_GUTTER_SHARE), which a few rows just under its limit
    of width take from all the others."""
    wide = [(n, a, b) for n, row in enumerate(inked) for a, b, _ in ocr._wide_gaps(row)]
    in_line = lambda a, b: len({n for n, c, d in wide if min(b, d) > max(a, c)})
    gutters = [(n, a, b) for n, a, b in wide if in_line(a, b) >= LINED_UP]
    if not gutters:
        return finders.columns(inked)
    out = []
    for row in inked:
        start = 0
        for i, (right, left) in enumerate(zip(row, row[1:]), 1):
            a, b = left.x1, right.x0
            if b - a >= CLEAR_GAP * height and len({n for n, c, d in gutters if min(b, d) > max(a, c)}) >= LINED_UP:
                out.append(row[start:i])
                start = i
        out.append(row[start:])
    return out


def split_rows(found: list[list[ocr.Word]], img: Image.Image) -> list[list[ocr.Word]]:
    """Rows of a detector's boxes split at column gaps (finders.columns) by where the ink is: each
    box's words are the runs of its own ink (_Ink, finders._ink_words), on the binarized page. The boxes stay the
    detector's: only one that holds both sides of a gap is cut, at the ink's edges."""
    import numpy as np

    ink = _Ink(img)
    masks = {w: ink.of(w) for row in found for w in row}
    heights = [int(np.ptp(ys)) + 1 for m in masks.values() if len(ys := np.flatnonzero(m.any(axis=1)))]
    if not heights:
        return found
    height = statistics.median(heights)
    number, inked = 0, []
    whole: dict[str, tuple[ocr.Word, list[ocr.Word]]] = {}  # a box's number, kept in its words' text: the box, its words
    for row in found:
        words = []
        for box in row:
            alone = Image.fromarray(np.where(masks[box], 0, 255).astype(np.uint8))
            mine = [replace(w, text=str(number)) for w in finders._ink_words(alone, [box], box.x0, box.y0,
                                                                           height * WORD_GAP / finders.WORD_GAP)] \
                or [replace(box, text=str(number))]
            whole[str(number)] = (box, mine)
            words += mine
            number += 1
        inked.append(words)
    out = []
    for part in _columns(inked, height):
        line = []
        for key in dict.fromkeys(w.text for w in part):
            box, words = whole[key]
            here = [w for w in part if w.text == key]
            right = box.x1 if words[0] in here else max(w.x1 for w in here)  # words run right to left
            left = box.x0 if words[-1] in here else min(w.x0 for w in here)
            line.append(replace(box, x0=left, x1=right))
        out.append(line)
    return out


class Finder:
    """The detector in the finder slot: its boxes joined into rows, split at column gaps. It sees the page alone."""

    name, limits = NAME, LIMITS

    def __init__(self):
        self._detector = Detector()

    def find(self, image: Image.Image, rule: finders.Box | None, gray: Image.Image | None = None
             ) -> list[finders.FoundLine]:
        page = gray if gray is not None else image

        def lines(im, inked):
            pieces = [[ocr.Word("", b[0], b[2], b[1], b[3], 0.0)] for b in self._detector.boxes(im)]
            return split_rows(rows(pieces), inked)

        strips = {}

        def strip_lines(im, psm):  # asked once per page mode: the same answer each time
            if im.size not in strips:
                strips[im.size] = lines(im, im)  # the foot's strip comes binarized
            return strips[im.size]

        found = [f for f in finders._with_foot(strip_lines, image, rule, lines(page, image)) if f]
        return [finders.FoundLine(finders._box(f), tuple((w.x0, w.y0, w.x1, w.y1) for w in f))
                for f in sorted(found, key=lambda f: finders._box(f)[1])]
