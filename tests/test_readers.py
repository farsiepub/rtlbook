# Words below are everyday Persian words, chosen for these tests (no book text).
import os
from pathlib import Path

import pytest
from PIL import Image

from rtlbook import finders, readers
from rtlbook.bidi import get_display
from rtlbook.pipeline import OcrSettings, describe as engine
from rtlbook.readers import ParisaOCR, _canonical, _reading_order_words

ZWNJ, PLACEHOLDER = "‌", "¦"


def display(text: str) -> str:
    """A line as a line reader sees it, left to right, with ZWNJ written as the model writes it."""
    return get_display(text.replace(ZWNJ, PLACEHOLDER), base_dir="R")


def test_display_order_back_to_reading_order():
    line = "من به خانه رفتم"
    words = _reading_order_words(display(line), [0.9] * len(line), PLACEHOLDER)
    assert " ".join(w for w, _ in words) == line
    assert all(c == 90.0 for _, c in words)


def test_numbers_latin_and_half_spaces_keep_their_order():
    # a line with more Latin than Persian letters reads left to right (ParisaOCR's rule): here Persian leads
    for line in ("سال ۱۳۱۱ بود", "این کتاب خوب (Hedayat) را دیدم", "می" + ZWNJ + "رفتم"):
        assert " ".join(w for w, _ in _reading_order_words(display(line), [1.0] * len(line), PLACEHOLDER)) == line
    assert _reading_order_words("Page 12", [1.0] * 7, PLACEHOLDER) == [("Page", 100.0), ("12", 100.0)]


def test_word_confidence_is_its_letters_mean():
    line = "از در"
    confs = [0.5, 1.0, 1.0, 1.0, 1.0]  # display order: the last word read first, left to right
    words = _reading_order_words(display(line), confs, PLACEHOLDER)
    assert [w for w, _ in words] == ["از", "در"]
    assert words[1][1] == 75.0


def test_canonical_letters():
    assert _canonical("كتاب علي") == "کتاب علی"  # Arabic kaf and yeh
    assert _canonical("سال ١٣١١") == "سال ۱۳۱۱"  # Arabic-Indic digits
    assert _canonical("  خانه" + ZWNJ + " ") == "خانه"
    assert _canonical("خانۀ من") == _canonical("خانه" + ZWNJ + "\u0654 من") == "خانه\u0654 من"  # the ezafe after heh


def test_confidence_on_tesseracts_scale():
    assert ParisaOCR.tesseract_scale(99.0) == 90.0
    assert ParisaOCR.tesseract_scale(97.0) == 70.0
    assert ParisaOCR.tesseract_scale(80.0) == 0.0


MODEL = Path(os.environ.get("RTLBOOK_MODELS", "/opt/models")) / "parisaocr" / "parisaocr.onnx"


@pytest.mark.skipif(not MODEL.exists(), reason="ParisaOCR's model is in rtlbook's image")
def test_a_blank_line_reads_as_nothing():
    reader = ParisaOCR()
    assert reader.read(Image.new("L", (600, 60), 255)) == ("", None)
    assert reader.read(Image.new("L", (1, 400), 255)) == ("", None)  # too narrow to scale


def describe(reader: str, lang: str) -> dict[str, str]:
    return engine(OcrSettings(lang=lang, reader=reader))


def test_describe_names_what_found_and_read_the_lines():
    d = describe("parisaocr", "fas")
    assert d["read_by"] == ParisaOCR.NAME and d["lines_found_by"] == finders.describe(finders.DEFAULT, "fas")
    tesseract = finders.describe("tesseract", "fas")
    assert tesseract.endswith(" fas") and tesseract != d["lines_found_by"]
    assert describe("page", "fas") == {"lines_found_by": tesseract, "read_by": tesseract + ", whole pages"}
    assert describe("tesseract", "fas") == {"lines_found_by": d["lines_found_by"], "read_by": tesseract}


def test_a_model_is_named_by_its_file(tmp_path):
    assert ParisaOCR.model_name(tmp_path) == ParisaOCR.NAME  # no model there: the stock model's name


@pytest.mark.skipif(not MODEL.exists(), reason="ParisaOCR's model is in rtlbook's image")
def test_the_reader_carries_its_models_name():
    assert ParisaOCR().name == ParisaOCR.model_name()


@pytest.mark.skipif(not (ParisaOCR.folder() / "parisaocr.onnx").exists(), reason="needs ParisaOCR's model (the image)")
def test_the_model_name_is_asked_without_forking_a_threaded_process():
    import warnings

    from rtlbook import readers

    ParisaOCR()  # ONNX Runtime loaded here: its threads stay in this process
    readers._model_name.cache_clear()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert ParisaOCR.model_name() == ParisaOCR.NAME
    assert not [w for w in caught if "fork()" in str(w.message)]


def test_describe_asks_parisaocr_only_when_it_reads(monkeypatch):
    def no(*a, **k):
        raise AssertionError("ParisaOCR asked")

    monkeypatch.setattr(ParisaOCR, "model_name", no)
    assert describe("page", "fas")["read_by"].endswith(", whole pages")
    assert describe("tesseract", "fas")["read_by"] == finders.describe("tesseract", "fas")


def test_parisaocr_02_prepares_a_line_as_its_package_does():
    import numpy as np

    class Session:  # two letters in display order, a blank between them, then a frame past the line's end
        def run(self, _, inputs):
            self.inputs = inputs
            logits = np.full((1, 4, 3), -9.0, np.float32)
            for frame, label in enumerate((2, 0, 1, 1)):
                logits[0, frame, label] = 9.0
            return logits, np.array([3])

    reader = object.__new__(readers.ParisaOCR02)
    reader._session, reader._chars = Session(), {1: "\u0628", 2: "\u0627"}  # beh, alef
    text, conf = reader.read(Image.new("L", (200, 128), 255))
    assert text == "\u0628\u0627" and conf == 90  # right to left; 90 is the top of its scale
    assert reader._session.inputs["images"].shape == (1, 1, 64, 100) and reader._session.inputs["images"].max() == 0
    reader.read(Image.new("L", (9000, 64), 255))
    assert int(reader._session.inputs["widths"][0]) == 2400  # squeezed, as in its training


def test_the_new_model_has_its_own_confidence_scale():
    from rtlbook.readers import ParisaOCR02

    scale = ParisaOCR02.tesseract_scale
    assert [scale(c) for c in (100.0, 98.0, 93.0, 50.0)] == [90.0, 72.0, 52.0, 0.0]
    assert scale(91.7) >= 40  # a short title read right ("2- ..."): a heading (text.NUMBERED_MIN_CONF), 17 on 0.1's
    marks = [scale(c / 2) for c in range(201)]
    assert marks == sorted(marks)
