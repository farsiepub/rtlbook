# The records here are made up, but for the repository's own (bench/releases/), which hold figures and no book text.
from pathlib import Path

from rtlbook import regress as rg, releases

KEPT = Path(__file__).parent.parent / "bench" / "releases"


def book(cer=None, ref=None, sha=None, **more):
    score = cer and {"cer": cer, "char_errors": 40, "ref_chars": 9000, "wer": 0.08, "word_errors": 200, "ref_words": 2400}
    return {"reference": ref, "reference_sha256": sha, "score": score, "seconds_a_page": 2.0, "peak_mb": 300,
            "paragraphs": 100, **more}


def record(version, cpu="A", **books):
    return {"version": version, "date": "2026-01-01", "cpu": cpu, "cpus": 2, "books": books, "passed": True,
            "failures": [], "slower": [], "notes": [], "compared_with": "the one before"}


def test_the_kept_records_make_a_page_with_nothing_fetched():
    records = rg.release_results(KEPT)
    assert records
    page = releases.page(records)
    for r in records:
        assert f">{r['version']}<" in page
        for name in r["books"]:
            assert name in page
    for s in releases.SERIES:
        assert f"<h2>{s.title}" in page
    assert " src=" not in page and "@import" not in page and "<link" not in page and "url(" not in page
    assert "http://" not in page and "xlink" not in page  # an address only as a record's own words


def test_a_record_with_fields_missing_is_left_out_of_what_it_lacks():
    old = {"version": "0.1.0", "books": {"a": {"score": None}}}  # no date, processor, speed, verdict
    bare = {"version": "0.2.0"}  # not even books
    new = record("0.3.0", a=book(0.004, "a.txt"), b=book())
    page = releases.page([new, bare, old])  # in any order
    assert page.index(">0.1.0<") < page.index(">0.2.0<") < page.index(">0.3.0<")
    assert "processor not recorded" in page and "0.40%" in page
    assert releases.page([]).count("No release records") == 1
    assert "Not recorded" in releases.page([bare]) and "no figures yet" in releases.page([bare])
    assert "<h2>0.1.0 against nothing" in releases.page([old])


def test_a_changed_checked_text_is_marked_and_breaks_the_line():
    a, b = record("1.0.0", a=book(0.004, "old.txt")), record("1.1.0", a=book(0.004, "old.txt"))
    c = record("1.2.0", a=book(0.005, "new.txt", "22"))
    d = record("1.3.0", a=book(0.005, "moved.txt", "22"))  # the same file by its content: moved, not changed
    e = record("1.4.0", a=book(0.005, "moved.txt", "33"))  # corrected in place
    page = releases.page([a, b, c, d, e])
    letters = page.split("<h2>Letters wrong")[1].split("<h2>")[0]
    assert letters.count('class="changed"') == 2
    assert "changed in 1.2.0" in letters and "changed in 1.4.0" in letters and "changed in 1.3.0" not in letters
    assert letters.count('<polyline class="line') == 2  # 1.0.0-1.1.0 and 1.2.0-1.3.0; 1.4.0 alone
    assert not releases.text_changed({"score": {"cer": 0.1}}, book(0.1, "a.txt"))  # before the path was kept
    paragraphs = page.split("<h2>Paragraphs")[1].split("<h2>")[0]
    assert 'class="changed"' not in paragraphs and paragraphs.count('<polyline class="line') == 1


def test_speed_is_joined_only_on_the_same_processor():
    recs = [record(f"1.{k}.0", cpu, a=book(seconds_a_page=2 + k / 10)) for k, cpu in enumerate("ABABC")]
    page = releases.page(recs)
    speed = page.split("<h2>Seconds a page")[1].split("<h2>")[0]
    assert speed.count('<polyline class="line') == 2  # A's three runs, B's two; C's one stands alone
    key = page.split("by processor</h2>")[1].split("</ul>")[0]  # a shape for each processor, named once
    assert key.count("<li>") == 3
    assert "do not compare" in page.split("<h2>1.4.0 against 1.3.0</h2>")[1]


def test_a_new_figure_is_one_more_series(monkeypatch):
    lines = releases.Series("Lines", "How many lines were read.", lambda b: b.get("lines"), "")
    monkeypatch.setattr(releases, "SERIES", releases.SERIES + [lines])
    page = releases.page([record("1.0.0", a=book()), record("1.1.0", a=book(lines=1234))])
    assert "<h2>Lines" in page and "Lines: 1,234" in page and "<th>Lines</th>" in page


def reader(name, model, cer, seconds, cpu="A", language="fa", **more):
    b = book(cer, ref="bench/regress/a/reference.txt", sha="x", spacing_wrong=0.05, spacing_errors=50,
             spacing_gaps=1000, language=language, pages="9-20", pdf="input/public-domain/a.pdf", **more)
    b["seconds_a_page"] = seconds
    return {"reader": name, "model": model, "licence": "Apache-2.0", "image": "rtlbook", "language": language,
            "date": "2026-01-02", "cpu": cpu, "cpus": 2, "note": "a checked text can lean toward a reader", "books": {"a": b}}


def test_readers_are_shown_a_section_a_language_the_default_marked():
    recs = [reader("tesseract", "tesseract 5 fas", 0.03, 0.4), reader("parisaocr", "parisaocr fa-0.1 onnx", 0.004, 1.7)]
    part = releases.readers_part(recs)
    assert part.count("<h2>") == 1 and "<h2>Farsi</h2>" in part and "Arabic" not in part  # no records, no section
    assert "parisaocr fa-0.1 onnx (default)" in part and "tesseract 5 fas (default)" not in part  # named, not colour alone
    assert part.index("parisaocr fa-0.1 onnx (default)") < part.index("tesseract 5 fas<")  # fewest letters wrong first
    for title in ("Letters wrong", "Words wrong", "Word gaps wrong", "Seconds a page", "Peak memory"):
        assert f"<h3>{title}" in part
    assert "reference.txt" in part and "lean toward" in part and "9-20" in part
    assert "Not one processor" not in part
    assert "Not one processor" in releases.readers_part(recs + [reader("ketab", "ketab-ocr 1.8.1 v10", 0.004, 0.6, cpu="B")])
    two = releases.readers_part(recs + [reader("arabic", "an arabic reader", 0.05, 1.0, language="ar")])
    assert two.index("<h2>Farsi</h2>") < two.index("<h2>Arabic</h2>")  # Farsi first, the others after
    assert releases.readers_part([]) == "" and releases.readers_part([{**recs[0], "books": {}}]) == ""
    page = releases.page([], recs)
    assert "Readers on the same books" in page and "No release records" in page
    assert "Readers on the same books" not in releases.page([record("0.1.0", a=book(0.01))])


def test_the_readers_charts_are_svg_files_from_the_records_there(tmp_path):
    assert releases.reader_charts([]) == {}  # no records, no charts: no made-up figures
    charts = releases.reader_charts([reader("tesseract", "tesseract 5 fas", 0.03, 0.4),
                                     reader("parisaocr", "parisaocr fa-0.1 onnx", 0.004, 1.7),
                                     reader("arabic", "an arabic reader", 0.05, 1.0, language="ar")])
    assert set(charts) == {f"{code}/charts/{f}.svg" for code in ("fa", "ar")
                           for f in ("letters-wrong", "words-wrong", "word-gaps-wrong", "seconds-a-page")}
    svg = charts["fa/charts/letters-wrong.svg"]
    assert svg.startswith("<svg") and "parisaocr fa-0.1 onnx (default)" in svg and "0.40%" in svg and "arabic" not in svg
    assert svg.index("parisaocr") < svg.index("tesseract 5 fas")  # fewest letters wrong first
    assert releases.DEFAULT_BAR in svg and releases.OTHER_BAR in svg  # the default in colour, and named (above)
    assert "a, pages 9–20, against bench/regress/a/reference.txt" in svg and "One machine" not in svg  # the caption
    speed = charts["fa/charts/seconds-a-page.svg"]
    assert "1.70 s" in speed and "One machine (A, 2 CPUs" in speed and "prefers-color-scheme: dark" in speed

    folder = tmp_path / "readers"
    (folder / "fa" / "charts").mkdir(parents=True)
    (folder / "fa" / "charts" / "old.svg").write_text("<svg/>")
    import json
    (folder / "fa" / "parisaocr.json").write_text(json.dumps(reader("parisaocr", "parisaocr fa-0.1 onnx", 0.004, 1.7)))
    written = rg.write_reader_charts(folder)
    assert sorted(p.name for p in written) == ["letters-wrong.svg", "seconds-a-page.svg", "word-gaps-wrong.svg", "words-wrong.svg"]
    assert not (folder / "fa" / "charts" / "old.svg").exists()


def test_the_default_reader_is_convert_s():
    from rtlbook import conversion
    from rtlbook.pipeline import reader_for

    default = conversion.Settings.scan_reader  # what convert passes when --scan-reader isn't given
    for lang, code in (("fas", "fa"), ("ara", "ar")):
        assert releases.is_default({"reader": reader_for("auto", "scan", default, lang), "language": code})
    assert not releases.is_default({"reader": "parisaocr", "language": "ar"})


def test_each_language_has_graphs_of_its_own():
    page = releases.page([record("1.0.0", a=book(0.004)), record("1.1.0", a=book(0.004), b=book(0.2, language="ar"))])
    farsi, arabic = page.split('<h1 class="part">Farsi</h1>')[1].split('<h1 class="part">Every language</h1>')[0].split(
        '<h1 class="part">Arabic</h1>')
    for part, mine, other in ((farsi, "a", "b"), (arabic, "b", "a")):
        assert part.count("<h2>Letters wrong") == 1 and f"</svg>{mine}</li>" in part and f"</svg>{other}</li>" not in part
    assert '<h1 class="part">' not in releases.page([record("1.0.0", a=book(0.004))])  # one language: no headings


def test_where_the_time_goes_is_a_stacked_bar_a_run_from_the_records_that_have_it():
    staged = book(0.01, stage_seconds_a_page={"pages_timed": 10, "prepare": 0.1, "find": 0.4, "read": 1.2,
                                              "after_ocr": 0.05})
    page = releases.page([record("0.21.0", a=book(0.01)), record("0.22.0", cpu="B", a=staged)])
    assert "Where the time goes" in page and "0.22.0 · B, 2 CPUs" in page and "0.21.0 · A" not in page
    assert "Finding the lines: 0.4 s a page" in page and "1.75 s" in page
    assert "Where the time goes" not in releases.page([record("0.21.0", a=book(0.01))])  # older records: nothing
    rec = reader("ketab", "ketab-ocr 1.8.1 v10", 0.004, 0.6)
    rec["books"]["a"]["stage_seconds_a_page"] = {"prepare": 0.1, "find": 0.3, "read": 0.2, "after_ocr": 0.05}
    assert "Reading them: 0.2 s a page" in releases.readers_part([rec])
