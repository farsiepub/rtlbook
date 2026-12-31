import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from rtlbook.cli import app

TOMORROW = Path(__file__).parents[1] / "input" / "public-domain" / "tomorrow-2006.pdf"  # not committed


@pytest.mark.skipif(not TOMORROW.exists(), reason="needs the PDF in input/")
def test_convert_reports_progress_as_json_lines(tmp_path):
    result = CliRunner().invoke(app, ["convert", str(TOMORROW), "--lang", "fas", "--pages", "2-3", "--progress", "json",
                                      "-o", str(tmp_path / "book.epub"), "-j", "2"])
    events = [json.loads(line) for line in result.stderr.splitlines() if line.startswith("{")]
    assert events[0] == {"event": "start", "pages": 2, "document": "exported",
                         "script": "Arabic", "script_expected": "Arabic", "language": "fas",
                         "language_fits": True}
    pages = [e for e in events if e["event"] == "page"]
    assert [e["done"] for e in pages] == [1, 2] and {e["page"] for e in pages} == {2, 3}
    assert all(e["total"] == 2 for e in pages)
    assert events[-1]["event"] == "done" and events[-1]["ok"] is True
    assert Path(events[-1]["epub"]).exists()


def test_init_creates_input_and_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "output").mkdir()
    result = CliRunner().invoke(app, ["init"])
    assert result.exit_code == 0
    assert (tmp_path / "input").is_dir() and (tmp_path / "output").is_dir()
    assert "input/ created" in result.stdout and "output/ exists" in result.stdout


def test_convert_reads_again_the_pages_of_another_pdf(tmp_path, monkeypatch):
    """Two PDFs under one work folder (one file name, a scan replaced): the second's pages are its own, not the first's
    cached ones (pipeline.claim_cache, called by convert before the pages are read)."""
    import pypdfium2 as pdfium

    import rtlbook.pipeline as pl
    from rtlbook.model import Line, Page
    from tests.test_pipeline import Inline

    def fake(number, settings):  # the OCR, made up: one line of text
        return Page(number, "ocr", 2000, 3000, [Line("ما در خانه ماندیم و باران آمد.", (300, 400, 1700, 460), 95.0)],
                    settings=settings).to_dict()

    monkeypatch.setattr(pl, "_process_page", fake)
    monkeypatch.setattr(pl, "ProcessPoolExecutor", Inline)
    work = tmp_path / "work"

    def convert(width=None):
        if width:  # a new PDF (each one made has bytes of its own)
            doc = pdfium.PdfDocument.new()
            doc.new_page(width, 540)
            doc.save(str(tmp_path / "book.pdf"))
        r = CliRunner().invoke(app, ["convert", str(tmp_path / "book.pdf"), "--lang", "fas", "-o", str(tmp_path / "book.epub"),
                                     "--work", str(work), "--no-check-script"])
        assert r.exit_code == 0, r.output
        return json.loads((work / "report.json").read_text("utf-8"))["pages_from_cache"]

    assert convert(360) == 0
    assert convert() == 1  # the same PDF: its page reused
    assert convert(360) == 0  # another PDF under the same name: read again


def test_a_cover_of_another_type_is_refused_before_the_ocr(tmp_path):
    (tmp_path / "cover.webp").write_bytes(b"RIFF")
    (tmp_path / "book.pdf").write_bytes(b"not read")
    r = CliRunner().invoke(app, ["convert", str(tmp_path / "book.pdf"), "--lang", "fas", "--cover", str(tmp_path / "cover.webp"),
                                 "-o", str(tmp_path / "book.epub")])
    assert r.exit_code == 2 and "PNG or JPEG" in r.output  # the PDF isn't even opened


@pytest.mark.parametrize("option", ["--reader", "--scan-reader", "--finder"])
@pytest.mark.parametrize("name", ["nosuch", "tesseract", "page"])  # the last two left in 0.30.0
def test_an_unknown_reader_or_finder_is_refused_before_the_ocr(tmp_path, option, name):
    (tmp_path / "book.pdf").write_bytes(b"not read")
    r = CliRunner().invoke(app, ["convert", str(tmp_path / "book.pdf"), "--lang", "fas", option, name,
                                 "-o", str(tmp_path / "book.epub")])
    assert r.exit_code == 2 and f"{option} {name}: one of" in r.output  # the PDF isn't even opened


@pytest.mark.parametrize("command", ["convert", "inspect"])
def test_the_language_is_never_assumed(tmp_path, command):
    (tmp_path / "book.pdf").write_bytes(b"%PDF-1.4")
    r = CliRunner().invoke(app, [command, str(tmp_path / "book.pdf")])
    assert r.exit_code == 2 and "--lang" in r.output + (r.stderr or "")
