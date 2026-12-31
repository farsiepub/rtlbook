# Made-up Persian text (no book text).
import json

import pytest

from rtlbook import conversion
from rtlbook.pipeline import OcrSettings, cache_key, reader_for
from tests.test_regress import _saved_book


def test_a_book_converted_without_the_command(tmp_path):
    _saved_book(tmp_path / "b", cache_key(OcrSettings(reader=reader_for("auto", "exported"))))
    events = []
    s = conversion.Settings(tmp_path / "b", tmp_path / "b.epub", tmp_path / "w", "fas")
    report = conversion.run(s, lambda kind, **fields: events.append((kind, fields)))
    assert [k for k, _ in events] == ["doctype", "start", "ocr", "page", "page", "ocr_done", "title"]
    assert [f["done"] for k, f in events if k == "page"] == [1, 2]
    assert report == json.loads((tmp_path / "w" / "report.json").read_text("utf-8"))
    assert report["pages"] == 2 and report["pages_from_cache"] == 2 and (tmp_path / "b.epub").exists()


def test_saved_pages_read_otherwise_are_refused(tmp_path):
    _saved_book(tmp_path / "c", {**cache_key(OcrSettings(reader=reader_for("auto", "exported"))), "revision": 0})
    with pytest.raises(conversion.ConvertError, match="other OCR settings") as e:
        conversion.run(conversion.Settings(tmp_path / "c", tmp_path / "c.epub", tmp_path / "w", "fas"))
    assert e.value.code == 2


def test_a_language_check_that_fails_leaves_it_to_the_ocr(tmp_path, monkeypatch):
    from PIL import Image

    from rtlbook import pipeline

    Image.new("L", (400, 600), 255).save(tmp_path / "b.pdf")

    def fails(*_, **__):
        raise RuntimeError("a page worker died")

    monkeypatch.setattr(pipeline, "extract_pages", fails)  # the check reads through it, and then the OCR
    events = []
    with pytest.raises(RuntimeError):
        conversion.run(conversion.Settings(tmp_path / "b.pdf", tmp_path / "b.epub", tmp_path / "w", "fas"),
                       lambda kind, **fields: events.append((kind, fields)))
    assert [k for k, _ in events] == ["doctype", "script", "start", "ocr", "message"]  # told that it started
    assert dict(events)["start"]["language_fits"] is None and dict(events)["start"]["script"] is None


@pytest.mark.parametrize("line, fits", [("ذهب الولد الى المدرسة ثم رجع الى البيت مع اخيه", True),
                                        ("پدر چند ژاله و گل در باغ دید و به خانه برگشت", False)])
def test_the_pages_checked_for_arabic_are_kept_and_the_conversion_goes_on(tmp_path, monkeypatch, line, fits):
    import pypdfium2 as pdfium

    from rtlbook import pipeline
    from rtlbook.model import Line, Page
    from tests.test_pipeline import Inline

    doc = pdfium.PdfDocument.new()
    for _ in range(4):
        doc.new_page(360, 540)
    doc.save(str(tmp_path / "b.pdf"))
    read = []

    def fake(number, settings):
        read.append(number)
        return Page(number, "ocr", 2000, 3000, [Line(line, (300, 400 + 80 * i, 1700, 460 + 80 * i), 95.0)
                                                for i in range(10)], settings=settings, stages={"read": 0.1}).to_dict()

    monkeypatch.setattr(pipeline, "_process_page", fake)
    monkeypatch.setattr(pipeline, "ProcessPoolExecutor", Inline)
    events = []
    report = conversion.run(conversion.Settings(tmp_path / "b.pdf", tmp_path / "b.epub", tmp_path / "w", "ara"),
                            lambda kind, **fields: events.append((kind, fields)))
    assert dict(events)["start"]["language_fits"] is fits and report["script"]["language_fits"] is fits
    assert sorted(read) == [1, 2, 3, 4] and (tmp_path / "b.epub").exists()  # each page read once
