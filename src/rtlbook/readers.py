"""Line readers: one printed line's image in, its text and confidence out (ROADMAP.md "Reader and line-finding slots,
and measuring readers").

`convert` reads a scan's lines through this slot (`pipeline.read_lines`: a line finder (finders.py) finds the lines,
each is cut and read alone, by the language's reader, languages.py, unless told otherwise), or whole pages in
Tesseract's one call (`ocr.ocr_lines`); readers are compared on the regression's books (`regress --readers`, `make compare-readers`).
Tesseract, ParisaOCR and PG-OCR Arabic are in rtlbook's image; the others are open models measured there, in a separate image
(`docker/Dockerfile.readers`).
"""

from __future__ import annotations

import functools
import json
import os
import re
from pathlib import Path
from typing import Protocol

from PIL import Image

from rtlbook import ocr, preprocess
from rtlbook.chars import ZWNJ


class Reader(Protocol):
    name: str

    def read(self, image: Image.Image) -> tuple[str, float | None]:
        """The line's text, words in reading order, and a confidence (0–100) or None. Readers convert uses give it on
        Tesseract's scale, the one its thresholds are tuned to; the other readers on their own."""
        ...


class Tesseract:
    """Tesseract on one line as a raw line (`--psm 13`), the image binarized as `convert` does with whole pages. On the
    1932 book's checked test lines: 6.4% letters wrong, against 19.8% with `--psm 7` (one line, but with Tesseract's
    own line handling, which the crop's bits of the neighbouring lines confuse) and 9.6% reading whole pages."""

    def __init__(self, lang: str = "fas"):
        self.lang = lang
        self.name = self.named(lang)

    @staticmethod
    def named(lang: str) -> str:
        return f"{ocr.tesseract_version()} {lang}"  # e.g. "tesseract 5.3.0 fas": another version is another reader

    def read(self, image: Image.Image) -> tuple[str, float | None]:
        return ocr.read_line(preprocess.prepare(image), self.lang)  # through the C API: no program start a line


class ParisaOCR:
    """ParisaOCR's line reader (Apache-2.0, Ali Javadi): PaddleOCR's PP-OCRv6 recognizer design trained with Kraken on
    Persian print, run by ONNX Runtime from the file `docker/parisaocr_onnx.py` makes in the image (no PyTorch, no
    Kraken). Kraken's steps for a line, redone: 96 pixels high, 16 white columns at each end, inverted; then a margin
    of white instead of the 2560 columns of padding the model was trained with (the ONNX file adds them back by
    calculation); greedy CTC; display order to reading order (Kraken's bidi, copied in `rtlbook.bidi`); ParisaOCR's
    own clean-up of each word. The same text as ParisaOCR's reader on the scorecard's test lines (until 0.22.0), 2.7
    times faster.
    Its confidence is put on Tesseract's scale, which convert's thresholds are tuned to (DESIGN.md §4.5)."""

    NAME = "parisaocr fa-0.1 onnx"  # the stock model, as docker/Dockerfile's parisaocr stage exports it
    HEIGHT, PAD, MARGIN = 96, 16, 128
    PLACEHOLDER = "\u00a6"  # what the model writes for ZWNJ (Kraken's bidi would drop a ZWNJ, kraken#809)
    SPACE = 1  # the model's class for " " (codec.json)
    words = None  # a gaps.WordList (convert --words): the gaps it is unsure of decided by it (gaps.respace)

    def __init__(self, lang: str = "fas", folder: Path | None = None):  # lang: its model reads Persian only
        import onnxruntime as ort

        folder = folder or self.folder()
        options = ort.SessionOptions()
        # pages run side by side, each worker on its share of the CPUs (pipeline.extract_pages)
        options.intra_op_num_threads = int(os.environ.get("RTLBOOK_READER_THREADS")
                                           or os.environ.get("OMP_THREAD_LIMIT", "0"))
        options.inter_op_num_threads = 1
        self._session = ort.InferenceSession(str(folder / "parisaocr.onnx"), options,
                                             providers=["CPUExecutionProvider"])
        self._chars = {int(k): v for k, v in json.loads((folder / "codec.json").read_text(encoding="utf-8")).items()}
        self.name = self._named(self._session)

    @staticmethod
    def folder() -> Path:
        return Path(os.environ.get("RTLBOOK_MODELS", "/opt/models")) / "parisaocr"

    @classmethod
    def _named(cls, session) -> str:
        """The name the model file carries (the export writes it in the ONNX file's metadata); the stock model's for
        a file without one. Results carry it, so a fine-tuned model reads as another reader."""
        return session.get_modelmeta().custom_metadata_map.get("name") or cls.NAME

    @classmethod
    def model_name(cls, folder: Path | None = None) -> str:
        """The name of the model in the folder, asked of the file without reading anything (0.1 s), in a process of its
        own: ONNX Runtime keeps threads in a process that loads it, and the page workers forked from this one after
        that could hang (pipeline.cache_key asks before the pages are read)."""
        model = (folder or cls.folder()) / "parisaocr.onnx"
        if not model.exists():
            return cls.NAME
        return _model_name(str(model), model.stat().st_mtime_ns)

    @classmethod
    def named(cls, lang: str) -> str:
        return cls.model_name()  # in a process of its own, without loading the model here

    @staticmethod
    def tesseract_scale(conf: float) -> float:
        """ParisaOCR's confidence on Tesseract's scale. ParisaOCR's crowds near 100: on the 1932 book's checked train
        lines its lines below 96 have 12% or more letters wrong, as Tesseract's do below 70, and from 98 up almost
        none. A straight line through those: 95 -> 50, 97 -> 70, 99 -> 90."""
        return round(max(0.0, 100 - 10 * (100 - conf)), 1)

    def _respace(self, chars: list[str], confs: list[float], spans: list[list[int]], p) -> tuple[list[str], list[float]]:
        """The line's gaps decided again where the model is unsure (gaps.respace): its letters in display order, the
        space probability between each two the highest over the frames from one's last to the next one's first."""
        from rtlbook import gaps

        kept = [k for k, ch in enumerate(chars) if not ch.isspace()]
        if len(kept) < 2:
            return chars, confs
        spaces = [any(chars[m].isspace() for m in range(a + 1, b)) for a, b in zip(kept, kept[1:])]
        probs = [float(p[self.SPACE, spans[a][1]:spans[b][0] + 1].max()) for a, b in zip(kept, kept[1:])]
        new = gaps.respace("".join(chars[k] for k in kept), spaces, probs, self.words)
        if new == spaces:
            return chars, confs
        out_chars, out_confs = [chars[kept[0]]], [confs[kept[0]]]
        for s, k in zip(new, kept[1:]):
            if s:
                out_chars.append(" ")
                out_confs.append(1.0)
            out_chars.append(chars[k])
            out_confs.append(confs[k])
        return out_chars, out_confs

    def _probs(self, image: Image.Image):
        """The line through the model: probabilities, classes x frames (class 0 the CTC blank); None for a sliver."""
        import numpy as np

        g = image.convert("L").convert("RGB")
        w = int(g.width * self.HEIGHT / g.height)
        if w < 1:
            return None
        n = w + 2 * self.PAD
        line = np.full((self.HEIGHT, n, 3), 255, np.uint8)
        line[:, self.PAD:self.PAD + w] = np.asarray(g.resize((w, self.HEIGHT), Image.LANCZOS))
        x = np.zeros((self.HEIGHT, -(-(n + self.MARGIN) // 32) * 32, 3), np.float32)  # 0: white, once inverted
        x[:, :n] = 1 - line / 255
        probs, olens = self._session.run(None, {"image": x.transpose(2, 0, 1)[None],
                                                "lens": np.array([n], np.int64)})
        return probs[0, :, :int(olens[0])]

    def read(self, image: Image.Image) -> tuple[str, float | None]:
        p = self._probs(image)
        if p is None:
            return "", None
        chars, confs, spans, prev = [], [], [], 0
        for f, (label, c) in enumerate(zip(p.argmax(0).tolist(), p.max(0).tolist())):
            if label and label != prev:
                chars.append(self._chars.get(label, ""))
                confs.append(c)
                spans.append([f, f])
            elif label:
                confs[-1] = max(confs[-1], c)
                spans[-1][1] = f
            prev = label
        if self.words is not None:
            chars, confs = self._respace(chars, confs, spans, p)
        words = _reading_order_words("".join(chars), confs, self.PLACEHOLDER)
        if not words:
            return "", None
        return (_canonical(" ".join(t for t, _ in words)),
                self.tesseract_scale(round(sum(c for _, c in words) / len(words), 1)))


class ParisaOCR02(ParisaOCR):
    """ParisaOCR 0.8.0's reading model, 0.2 (Apache-2.0, Ali Javadi), an exported PDF's reader (languages.py;
    scans keep 0.1): a CNN + transformer read by CTC, 5.8M parameters, 8-bit ONNX as its package ships it. Its own
    steps for a line (parisaocr/onnx_reader.py): grey, 64 pixels high, bilinear, ink 1, no margin added, at most 2400
    wide (a longer line is squeezed). It writes a real ZWNJ. Decoding, reading order and clean-up as 0.1's, the same
    code in its package too. Confidence: put on Tesseract's scale by its own points (SCALE)."""

    NAME = "parisaocr fa-0.2 onnx"
    HEIGHT, MIN_WIDTH, MAX_WIDTH = 64, 8, 2400

    def __init__(self, lang: str = "fas", folder: Path | None = None):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = int(os.environ.get("RTLBOOK_READER_THREADS")
                                           or os.environ.get("OMP_THREAD_LIMIT", "0"))
        options.inter_op_num_threads = 1
        self._session = ort.InferenceSession(str((folder or self.folder()) / "parisaocr-fa-0.2.onnx"), options,
                                             providers=["CPUExecutionProvider"])
        alphabet = json.loads(self._session.get_modelmeta().custom_metadata_map["alphabet"])
        self._chars = dict(enumerate(alphabet, 1))
        self.name = self.NAME

    # its confidence and Tesseract's with as many letters wrong, on 5,767 and 2,877 lines of three exported books
    # (experiments/fa.md, "Exported PDFs"). Below 92 there were few lines, short and nearly all right: a gentle slope
    SCALE = ((60, 0), (93, 52), (95, 60), (98, 72), (99.25, 80), (100, 90))

    @staticmethod
    def tesseract_scale(conf: float) -> float:
        """0.2's confidence on Tesseract's scale, by SCALE's points."""
        import numpy as np

        return round(float(np.interp(conf, *zip(*ParisaOCR02.SCALE))), 1)

    @staticmethod
    def folder() -> Path:
        return Path(os.environ.get("RTLBOOK_MODELS", "/opt/models")) / "parisaocr-02"

    @classmethod
    def named(cls, lang: str) -> str:
        return cls.NAME  # its file carries no name of its own

    def _probs(self, image: Image.Image):
        import numpy as np

        g = image.convert("L")
        w = max(self.MIN_WIDTH, min(self.MAX_WIDTH, round(g.width * self.HEIGHT / g.height)))
        x = 1 - np.asarray(g.resize((w, self.HEIGHT), Image.BILINEAR), np.float32) / 255
        logits, frames = self._session.run(None, {"images": x[None, None], "widths": np.array([w], np.int64)})
        z = logits[0, :int(frames[0])]
        z = np.exp(z - z.max(-1, keepdims=True))
        return (z / z.sum(-1, keepdims=True)).T


class PGOCRArabic:
    """PG-OCR Arabic v1 (Apache-2.0, loay), Arabic's reader (languages.py): about 18M parameters read by CTC, 8-bit ONNX as
    published. A line is made grey, 80 pixels high, at most 2048 wide (a longer one is squeezed) and a multiple of 4,
    ink -1, paper 1; it writes display order, put into reading order here. Its letters stay as read: ParisaOCR's
    clean-up would make them Persian's."""

    NAME = "pg-ocr arabic v1 int8 onnx"
    HEIGHT, MIN_WIDTH, MAX_WIDTH, STEP = 80, 16, 2048, 4

    def __init__(self, lang: str = "ara", folder: Path | None = None):  # lang: its model reads Arabic only
        import onnxruntime as ort

        folder = folder or Path(os.environ.get("RTLBOOK_MODELS", "/opt/models")) / "pg-ocr-arabic"
        options = ort.SessionOptions()
        options.intra_op_num_threads = int(os.environ.get("RTLBOOK_READER_THREADS")
                                           or os.environ.get("OMP_THREAD_LIMIT", "0"))
        options.inter_op_num_threads = 1
        self._session = ort.InferenceSession(str(folder / "model_int8.onnx"), options,
                                             providers=["CPUExecutionProvider"])
        self._chars = dict(enumerate(json.loads((folder / "vocab.json").read_text("utf-8"))["chars"], 1))
        self.name = self.NAME

    # its confidence and Tesseract's with as many letters wrong, on 91 pages of five books (experiments/ar.md,
    # "Readers"). Rough at the low end: only 37 lines were under 90, nearly all short, most of their letters wrong
    SCALE = ((70, 0), (85, 35), (91.5, 80), (95, 87), (100, 92))

    @staticmethod
    def tesseract_scale(conf: float) -> float:
        """Its confidence on Tesseract's scale, by SCALE's points."""
        import numpy as np

        return round(float(np.interp(conf, *zip(*PGOCRArabic.SCALE))), 1)

    @classmethod
    def named(cls, lang: str) -> str:
        return cls.NAME  # its file carries no name of its own

    def read(self, image: Image.Image) -> tuple[str, float | None]:
        import numpy as np

        from rtlbook.bidi import get_display_map

        g = image.convert("L")
        w = max(self.MIN_WIDTH, min(self.MAX_WIDTH, round(g.width * self.HEIGHT / g.height)))
        w = -(-w // self.STEP) * self.STEP
        x = np.asarray(g.resize((w, self.HEIGHT), Image.BICUBIC), np.float32) / 127.5 - 1
        z = self._session.run(["logits"], {"image": x[None, None]})[0][0]
        p = np.exp(z - z.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        chars, confs, prev = [], [], 0
        for label, c in zip(p.argmax(1).tolist(), p.max(1).tolist()):
            if label and label != prev:
                chars.append(self._chars[label])
                confs.append(c)
            prev = label
        display = "".join(chars).strip()
        if not display:
            return "", None
        text = str(get_display_map(display, base_dir="R")[0])
        return " ".join(text.split()), self.tesseract_scale(100 * sum(confs) / len(confs))


def _reading_order_words(display: str, confs: list[float], placeholder: str) -> list[tuple[str, float]]:
    """A line in display order (left to right, as a line reader sees it) -> its words in reading order, each with its
    confidence (0-100, the mean of its letters'). A line with more Latin than Arabic-script letters reads left to
    right, any other right to left. ZWNJ is kept: swapped for a neutral the bidi algorithm leaves in place."""
    import unicodedata

    from rtlbook.bidi import get_display_map

    zwnj = ZWNJ
    display = display.replace(placeholder, zwnj)
    if not display.strip():
        return []
    latin = sum(1 for c in display if c.isalpha() and unicodedata.bidirectional(c) == "L")
    arabic = sum(1 for c in display if unicodedata.bidirectional(c) in ("R", "AL"))
    text, order = get_display_map(display.replace(zwnj, placeholder), base_dir="L" if latin > arabic else "R")
    words, cur = [], []
    for ch, i in zip(text.replace(placeholder, zwnj), order):
        if ch.isspace():
            if cur:
                words.append(cur)
            cur = []
        else:
            cur.append((ch, i))
    if cur:
        words.append(cur)
    out = []
    for word in words:
        if t := _canonical("".join(c for c, _ in word)):
            out.append((t, round(100 * sum(confs[i] for _, i in word) / len(word), 1)))
    return out


# ParisaOCR's text clean-up (parisaocr/fa_text.py, canonical(); Apache-2.0, Ali Javadi), for the same text as its
# reader: Arabic yeh and kaf, Arabic-Indic digits, presentation forms, bidi controls and tatweel fixed; ZWNJ, Persian
# vs Latin digits, diacritics and Persian punctuation kept. One change: the ezafe after heh is heh + hamza above
# (U+0647 U+0654), where ParisaOCR writes U+06C0, the form the engine writes everywhere (text.normalize_letters).
_BIDI_CONTROLS = "\u061c\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"
_CANON = str.maketrans({"\u064a": "\u06cc", "\u0649": "\u06cc", "\u0643": "\u06a9", "\u06d5": "\u0647",
                        "\u0640": None, "\u2026": "...",
                        **{d: "-" for d in "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"},
                        **{chr(0x0660 + i): chr(0x06F0 + i) for i in range(10)},
                        **{c: None for c in _BIDI_CONTROLS}})
_PRESENTATION_FORMS = re.compile("[\ufb50-\ufdff\ufe70-\ufeff]")
_DASH_TATWEEL = re.compile("(?<![\u0620-\u065f\u066e-\u06d3\u06d5\u06fa-\u06ff])\u0640+")


def _canonical(text: str) -> str:
    import unicodedata

    zwnj = ZWNJ
    text = _PRESENTATION_FORMS.sub(lambda m: unicodedata.normalize("NFKC", m.group()), text)
    text = _DASH_TATWEEL.sub("-", unicodedata.normalize("NFC", text)).translate(_CANON)
    text = re.sub(f"\u0647{zwnj}?\u0654|\u06c0", "\u0647\u0654", text)  # one ezafe form: text.normalize_letters
    text = re.sub(f"{zwnj}+", zwnj, text)
    text = re.sub(f"{zwnj}(?=\\s|$)|(?<=\\s){zwnj}|^{zwnj}", "", text, flags=re.M)
    lines = (re.sub(r"[^\S\n]+", " ", line).strip() for line in text.splitlines())
    return "\n".join(line for line in lines if line)


class Ketab:
    """Ketab OCR's line reader (Apache-2.0, iw4p/ketab-ocr 1.8.1): a CNN + transformer read by CTC, 5.6M parameters,
    lines 48 pixels high, ONNX; through its own package (its framing of a line, bidi and clean-up), the files of its
    release's Hub tag. `crop`: its own framing of the line in the image (trimmed to the text, as it was trained);
    `split`: an image of several lines read as several (its line finder); `version`: v10 (its default), v7 or v8.
    Confidence: its letters' mean probability, put on Tesseract's scale as ParisaOCR's is (not tuned for it). On the
    scorecard's 109 lines (until 0.22.0): 0.80% letters wrong without spaces (ParisaOCR 0.60%), 13.5% word gaps wrong,
    3 times faster; on Buried Alive 1963, bench/readers/ (DESIGN.md §4.5, §4.10)."""

    VERSION, RELEASE = "v10", "v1.8.1"

    def __init__(self, crop: bool = True, split: bool = False, version: str = VERSION):
        os.environ.setdefault("HF_HUB_OFFLINE", "1")  # the readers image holds the files
        from ketab_ocr import KetabOCR  # the readers image only

        threads = int(os.environ.get("OMP_THREAD_LIMIT", "0")) or None
        self._ocr = KetabOCR.from_hub(version, revision=self.RELEASE, threads=threads)
        self.crop, self.split = crop, split
        mode = "" if (crop, split) == (True, False) else f" crop={crop} split={split}"
        self.name = f"ketab-ocr {self.RELEASE[1:]} {self._ocr.version}{mode}"

    def read(self, image: Image.Image) -> tuple[str, float | None]:
        r = self._ocr.recognize([image.convert("L")], crop=self.crop, split=self.split)[0]
        if not r.text:
            return "", None
        return r.text.replace("\n", " "), ParisaOCR.tesseract_scale(round(100 * r.confidence, 1))


class Bina:
    """Bina 0.4 Microscopy's line reader (Reza2kn/Bina-0.4-Microscopy, ONNX; weights CC BY-NC 4.0, so only measured,
    never in rtlbook's image): a 19-block CTC reader of 64-pixel-high lines, 8.13M parameters, through
    its own code (its crop of a line, padded by a fifth of its height above and below, and bidi). The cut line is
    given as one box, the whole image. Confidence: its letters' mean probability, on its own scale (0-100)."""

    def __init__(self):
        import sys

        folder = Path(os.environ.get("RTLBOOK_MODELS", "/opt/models")) / "bina"
        sys.path.insert(0, str(folder))
        from microscopy import Microscopy  # the readers image only

        threads = int(os.environ.get("RTLBOOK_READER_THREADS") or os.environ.get("OMP_THREAD_LIMIT", "0")) or 1
        self._ocr = Microscopy(threads=threads, single=True, parallel=False, backend="onnx")
        self.name = "bina 0.4 microscopy"

    def read(self, image: Image.Image) -> tuple[str, float | None]:
        import numpy as np

        gray = np.asarray(image.convert("L"))
        [(text, conf)] = self._ocr.read(gray, [(0, 0, gray.shape[1], gray.shape[0])])
        return (text.strip(), round(100 * conf, 1)) if text.strip() else ("", None)


READERS = {  # each made for the book's OCR language(s), which only Tesseract uses; those convert uses name themselves
            # without loading a model (`named`, for describe)
    "bina": lambda lang: Bina(),
    "ketab": lambda lang: Ketab(),
    "ketab-split": lambda lang: Ketab(split=True),
    "ketab-asis": lambda lang: Ketab(crop=False),
    "ketab-v7": lambda lang: Ketab(version="v7"),
    "ketab-v8": lambda lang: Ketab(version="v8"),
    "tesseract": Tesseract,
    "parisaocr": ParisaOCR,
    "parisaocr-02": ParisaOCR02,
    "pgocr-ar": PGOCRArabic,
}


IN_RTLBOOK = ("tesseract", "parisaocr", "pgocr-ar")  # in rtlbook's own image; the others only in rtlbook:readers (make readers)
LICENCES = {"tesseract": "Apache-2.0", "parisaocr": "Apache-2.0", "ketab": "Apache-2.0", "bina": "CC BY-NC 4.0",
            "pgocr": "Apache-2.0"}
LANGUAGES = {"pgocr-ar": ("ar",), "tesseract": ("fa", "ar")}  # what a reader reads when it isn't Farsi alone, by name


def reads(name: str, language: str) -> bool:
    """Whether a reader is made for a language (its EPUB code), and so compared with the others on its books."""
    return language in LANGUAGES.get(name, ("fa",))


def about(name: str) -> dict:
    """What the readers' comparison (`regress --readers`) records of a reader besides its figures: its weights'
    licence (None: not checked) and the image it runs in."""
    if name not in READERS:
        raise ValueError(f"unknown reader {name!r}: one of {', '.join(READERS)}")
    return {"licence": LICENCES.get(name.split("-")[0]), "image": "rtlbook" if name in IN_RTLBOOK else "readers"}


def _name_in_file(path: str) -> str:
    import onnxruntime as ort

    return ParisaOCR._named(ort.InferenceSession(path, providers=["CPUExecutionProvider"]))


@functools.lru_cache
def _model_name(path: str, mtime_ns: int) -> str:  # by the file's time too: a model replaced is asked again
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor

    # spawned, not forked: a fresh process, whatever threads this one holds (a reader already loaded, as in bench)
    with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context("spawn")) as ex:
        return ex.submit(_name_in_file, path).result()


def describe(name: str, lang: str) -> str:
    """The reader's name with its version, for report.json and the OCR cache key: names carry versions, so a changed
    model or Tesseract reads as another reader. Without loading a model where the reader can name itself (`named`)."""
    if name not in READERS:
        raise ValueError(f"unknown reader {name!r}: one of {', '.join(READERS)}")
    named = getattr(READERS[name], "named", None)
    return named(lang) if named else get(name, lang).name


def get(name: str, lang: str = "fas") -> Reader:
    """The line reader `name`; Tesseract reads in `lang` (e.g. fas+ara)."""
    if name not in READERS:
        raise ValueError(f"unknown reader {name!r}: one of {', '.join(READERS)}")
    return READERS[name](lang)
