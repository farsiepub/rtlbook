"""What a language turns on (languages.py). Made-up sentences (no book text)."""
import json
import re
import zipfile

import pytest
from typer.testing import CliRunner

from rtlbook import book, conversion, frontmatter, languages, regress
from rtlbook.cli import app
from rtlbook.model import Line, Page
from rtlbook.pipeline import OcrSettings, cache_key, reader_for

# Correct Arabic: yeh, alef maksura, kaf, teh marbuta, hamza at words' ends (and no comma, which would look like a
# book whose commas were misread), mi- before a dash at a line's end, and words Farsi would write with a half-space
ARABIC = ["جاء الشتاء إلى القرية وهطل المطر على كل بيت وامتلأ", "الإناء بالماء وكان الهواء باردا في ذلك المساء",
          "ثم مشى علي مع أخيه الكبير إلى شاطئ البحر ورأى سامي -", "وهو صديقه - ضوء القمر على الماء فقال هذا أجمل شيء",
          "رأيته في حياتي كلها ولن أنسى هذه الليلة أبدا"]


def _saved(folder, lines, lang, reader="auto", kind="exported"):
    """The lines as the first of two saved pages, read as `lang`."""
    (folder / "pages").mkdir(parents=True)
    for n in (1, 2):
        page = Page(n, "ocr", 2000, 3000, [Line(w, (300, 400 + 80 * i, 1700, 460 + 80 * i), 95.0)
                                           for i, w in enumerate(lines)], settings=cache_key(
                                                   OcrSettings(lang=lang, reader=reader_for(reader, kind, lang=lang))))
        (folder / "pages" / f"{n:04d}.json").write_text(regress._page_json(page.to_dict()), "utf-8")
    (folder / "source.json").write_text(json.dumps({
        "name": "b", "pdf": "b.pdf", "pages": None, "page_count": 2, "digest": "0" * 64,
        "kinds": [{"number": n, "kind": kind, "dpi": None} for n in (1, 2)]}), "utf-8")


def _convert(tmp_path, lines, lang, reader="auto"):
    _saved(tmp_path / lang, lines, lang, reader)
    conversion.run(conversion.Settings(tmp_path / lang, tmp_path / f"{lang}.epub", tmp_path / f"w-{lang}", lang=lang,
                                       reader=reader))
    with zipfile.ZipFile(tmp_path / f"{lang}.epub") as z:
        files = {n: z.read(n).decode("utf-8") for n in z.namelist() if n.endswith((".xhtml", ".opf", ".ncx"))}
    return (tmp_path / f"w-{lang}" / "paragraphs.txt").read_text("utf-8"), files


def test_the_table():
    fa, ar = languages.rules("fas+ara"), languages.rules("ara")
    assert fa.epub == "fa" and fa.letters and fa.repairs and fa.spacing and fa.number(12) == "۱۲"
    assert ar.epub == "ar" and not (ar.letters or ar.repairs or ar.spacing) and ar.number(12) == "12"
    other = languages.rules("urd")  # not in the table: every step off, the EPUB's words in English
    assert other == languages.Rules("ur") and other.words.contents == "Contents"


def test_correct_arabic_comes_out_as_it_was(tmp_path):
    text, files = _convert(tmp_path, ARABIC, "ara")
    assert " ".join(text.split()) == " ".join(ARABIC * 2)
    assert not re.search("[یکۀ۰-۹]", "".join(files.values()))  # no Persian letter or digit anywhere in the EPUB
    nav = files["OEBPS/nav.xhtml"]
    assert 'lang="ar"' in nav and "المحتويات" in nav and "النص" in nav and "صفحة 1" in nav and "فهرست" not in nav


def test_the_same_lines_as_farsi_do_change(tmp_path):
    """The steps these sentences would trip are on for Farsi: the test above isn't empty."""
    text, files = _convert(tmp_path, ARABIC, "fas")
    assert "ی" in text and "ي" not in text and "الشتا،" in text
    assert "فهرست" in files["OEBPS/nav.xhtml"] and "صفحهٔ ۱" in files["OEBPS/nav.xhtml"]


def test_a_language_without_words_of_its_own(tmp_path):
    _, files = _convert(tmp_path, ARABIC, "urd", "parisaocr")
    assert "Contents" in files["OEBPS/nav.xhtml"] and "Page 1" in files["OEBPS/nav.xhtml"]


@pytest.mark.parametrize("kind, options", [("scan", {}), ("exported", {}), ("exported", {"scan_reader": "parisaocr"})])
def test_a_language_not_in_the_table_is_refused(tmp_path, kind, options):
    _saved(tmp_path / "b", ARABIC, "urd", "parisaocr", kind)
    events = []
    with pytest.raises(conversion.ConvertError, match=r"--lang urd: .*Farsi \(fas\), Arabic \(ara\)") as e:
        conversion.run(conversion.Settings(tmp_path / "b", tmp_path / "b.epub", tmp_path / "w", "urd", **options),
                       lambda name, **_: events.append(name))
    assert e.value.code == 2 and events == ["doctype"] and not (tmp_path / "b.epub").exists()  # no page read


@pytest.mark.parametrize("kind, option", [("scan", "--reader"), ("exported", "--reader"), ("scan", "--scan-reader")])
def test_a_named_reader_goes_on_with_a_warning(tmp_path, kind, option):
    _saved(tmp_path / "b", ARABIC, "urd", "parisaocr", kind)
    r = CliRunner().invoke(app, ["convert", str(tmp_path / "b"), "--lang", "urd", option, "parisaocr", "--progress", "json",
                                 "-o", str(tmp_path / "b.epub"), "--work", str(tmp_path / "w")])
    assert r.exit_code == 0, r.output
    events = [json.loads(line) for line in r.stderr.splitlines() if line.startswith("{")]
    assert [e["event"] for e in events] == ["start", "language_warning", "page", "page", "done"]
    report = json.loads((tmp_path / "w" / "report.json").read_text("utf-8"))
    assert report["language_warning"] == events[1]["text"]
    assert "isn't supported" in events[1]["text"] and "expect errors" in events[1]["text"]
    assert report["warning"] is None and events[-1]["warning"] is None  # callers take it for low confidence


def test_a_language_in_the_table_has_no_warning(tmp_path):
    _convert(tmp_path, ARABIC, "fas+ara")
    assert json.loads((tmp_path / "w-fas+ara" / "report.json").read_text("utf-8"))["language_warning"] is None


def test_inspect_refuses_a_language_not_in_the_table(tmp_path):
    (tmp_path / "b.pdf").write_bytes(b"not read")
    r = CliRunner().invoke(app, ["inspect", str(tmp_path / "b.pdf"), "--lang", "urd"])
    assert r.exit_code == 2 and "isn't supported" in r.output and "Arabic (ara)" in " ".join(r.output.split())


@pytest.mark.parametrize("rules, title, note", [(languages.FARSI, "حکایة البیت", 1), (languages.ARABIC, "حكاية البيت", None)])
def test_titles_and_notes_follow_the_rules(rules, title, note):
    body = [Line("وكان الهواء باردا في ذلك المساء وعاد الجميع إلى البيت", (300, 400 + 80 * i, 1700, 460 + 80 * i), 95.0)
            for i in range(20)]
    front = Page(1, "ocr", 2000, 3000, [Line("حكاية البيت", (700, 900, 1300, 1060), 95.0)])
    text = Page(2, "ocr", 2000, 3000, body, notes=[Line("ا - كتاب قديم", (900, 2700, 1700, 2740), 90.0)])
    pages = [front, text, *(Page(n, "ocr", 2000, 3000, list(body)) for n in (3, 4))]
    assert frontmatter.guess_title_author(pages, rules)[0] == title
    assert book.build(pages, rules=rules).notes[0].number == note  # a lone alef is a misread 1 only in Farsi


def test_only_the_table_knows_the_languages():
    """No step asks which language a book is in: only languages.py has them by name."""
    from pathlib import Path

    asks = re.compile(r"""languages\.(?:FARSI|ARABIC|TABLE)|rules\.epub\s*==|lang\s*==|lang\.startswith""")
    src = Path(languages.__file__).parent
    assert [p.name for p in src.glob("*.py") if p.name != "languages.py" and asks.search(p.read_text("utf-8"))] == []
