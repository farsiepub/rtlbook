# Made-up Persian text (no book text).
import json
from pathlib import Path

from rtlbook import regress as rg


def test_a_book_against_its_baseline(tmp_path, monkeypatch):
    monkeypatch.setattr(rg, "SAVED", tmp_path / "saved")
    monkeypatch.setattr(rg, "WORK", tmp_path / "work")
    book = rg.Book("کتاب", rg.Path("input/public-domain/a.pdf"), "1-3")
    assert book.public and book.baseline == tmp_path / "saved" / "fa" / "کتاب" / "baseline.json"
    assert not rg.Book("b", rg.Path("input/test/b.pdf")).public  # not public domain: its baseline stays local

    paras = ["## فصل یک", "باد آمد و باران زد.", "شب شد\tما رفتیم"]
    rg.save(book, {"paragraphs": 3, "poems": None}, paras)
    saved = json.loads(book.baseline.read_text("utf-8"))
    assert "باد" not in json.dumps(saved, ensure_ascii=False)  # fingerprints only, never the text
    assert rg.compare(book, {"paragraphs": 3, "poems": 0}, paras).same  # a count it didn't have, now 0: the same

    r = rg.compare(book, {"paragraphs": 4, "poems": 1}, ["## فصل یک", "باد آمد.", "و باران زد.", "شب شد\tما رفتیم"])
    assert r.counts == {"paragraphs": (3, 4), "poems": (None, 1)}
    [c] = r.changes
    assert (c.kind, c.at, c.old, c.new) == ("replace", 2, ["باد آمد و باران زد."], ["باد آمد.", "و باران زد."])

    rg.write_page([r, rg.compare(rg.Book("دیگر", rg.Path("input/test/x.pdf")), {}, [])], tmp_path / "r.html")
    page = (tmp_path / "r.html").read_text("utf-8")
    assert "و باران زد." in page and "no baseline" in page
    assert page.count("type=radio") == 3 and "checked>" not in page and "Save my choices" in page  # none chosen for you
    rg.write_page([r], tmp_path / "r.html", {("کتاب", 2): ("now", "Two paragraphs in print.")})
    page = (tmp_path / "r.html").read_text("utf-8")
    assert "value=now checked>" in page and "Two paragraphs in print." in page


def test_the_report_marks_what_differs():
    old, new = rg._marked(["باد آمد و باران زد."], ["باد آمد", "و برف زد."])
    assert old == "<p>باد آمد و <mark>باران</mark> زد. </p>"
    assert new == "<p>باد آمد <mark>¶</mark> </p><p>و <mark>برف</mark> زد. </p>"  # the new break, and the new word
    assert rg._marked(["شگ"], []) == ("<p><mark>شگ</mark> </p>", "")  # left out whole


def _large(n=30):
    """A public book with n small changes in two groups, and one of each kind a person always sees."""
    book = rg.Book("کتاب", rg.Path("input/public-domain/a.pdf"))
    small = [rg.Change("replace", k, ["باد آمد"], ["باد امد"]) for k in range(1, n + 1)]
    title, lost = rg.Change("replace", 40, ["فصل"], ["## فصل"]), rg.Change("delete", 41, ["باران زد"], [])
    unsure, note = (rg.Change("replace", k, ["شب شد"], ["شب سد"]) for k in (42, 50))
    r = rg.Result(book, {}, 60, [*small, title, lost, unsure, note], notes_at=50)
    chosen = {("کتاب", c.at): ("baseline", "The print has a madda.", "madda" if c.at % 2 else "alef") for c in r.changes}
    return r, {**chosen, ("کتاب", 42): (None, "Blurred.")}


def test_a_large_change_shows_a_person_what_must_be_seen(tmp_path):
    r, chosen = _large()
    why = {c.at: rg.must_see(r, c, rg.Suggestion(*chosen["کتاب", c.at])) for c in r.changes}
    assert {k: v for k, v in why.items() if v} == {40: "title", 41: "line lost or added", 42: "unsure", 50: "note"}
    assert rg.must_see(r, r.changes[0], None) == "unsure"  # nobody looked at it
    private = rg.Result(rg.Book("b", rg.Path("input/test/b.pdf")), {}, 60, r.changes)
    assert rg.must_see(private, r.changes[0], None) is None  # never looked at beforehand: only picked from

    rg.write_page([r], tmp_path / "r.html", chosen, picks=10)
    page = (tmp_path / "r.html").read_text("utf-8")
    assert "To look at: 14 of 34" in page and "4 a person always sees, 10 of the other 30" in page
    assert page.count("picked at random ·") == 10 and "Suggested: unsure. Blurred." in page
    assert page.count("<td class=choice") == 34  # each place once, in what is to look at or in its group
    assert "madda: 15" in page and "alef: 15" in page and "<summary>The other 9</summary>" in page


def test_the_random_picks_are_the_reports_own():
    places = [(g, ("کتاب", 10 * k + j)) for k, g in enumerate("abc") for j in range(5)] + [("d", ("کتاب", 99))]
    got = rg.pick(places, 4)
    assert got == rg.pick(places[::-1], 4)  # the same places, the same picks
    assert len({g for g, key in places if key in got}) == 4  # one from each group first
    assert len(rg.pick(places, 50)) == len(places) and rg.pick([], 10) == set()


def test_a_book_against_its_checked_text(tmp_path, monkeypatch):
    import zipfile

    monkeypatch.setattr(rg, "SAVED", tmp_path / "saved")
    monkeypatch.setattr(rg, "WORK", tmp_path / "work")
    epub = tmp_path / "checked.epub"
    with zipfile.ZipFile(epub, "w") as z:
        z.writestr("META-INF/container.xml", '<rootfile full-path="OEBPS/content.opf"/>')
        z.writestr("OEBPS/content.opf", '<manifest><item id="c1" href="one.xhtml"/><item id="c2" href="two.xhtml"/>'
                   '</manifest><spine><itemref idref="c2"/><itemref idref="c1"/></spine>')
        z.writestr("OEBPS/two.xhtml", '<html><body><h1>فصل یک</h1><p>باد آمد و <b>باران</b> زد.'
                   '<span epub:type="pagebreak" id="p2" title="2"/></p></body></html>')
        z.writestr("OEBPS/one.xhtml", "<html><body><p>شب شد و ما رفتیم.</p></body></html>")
    assert rg.epub_text(epub.read_bytes()) == "فصل یک\n\nباد آمد و باران زد.\n\nشب شد و ما رفتیم."  # spine order

    book = rg.Book("کتاب", rg.Path("input/public-domain/a.pdf"), reference=str(epub))
    right = ["## فصل یک", "باد آمد و باران زد.", "شب شد و ما رفتیم."]
    rg.save(book, {"paragraphs": 3}, right)
    assert rg.compare(book, {"paragraphs": 3}, right).score is None  # the same text: not scored again
    r = rg.compare(book, {"paragraphs": 3}, ["## فصل یک", "باد امد و باران زد.", "شب شد و ما رفتیم."])
    was, now = r.score
    assert was["char_errors"] == 0 and now["char_errors"] == 1 and r.worse
    assert "باد" not in rg.json.dumps(rg.json.loads(book.baseline.read_text("utf-8")), ensure_ascii=False)


def _saved_book(folder, settings):
    """Two made-up pages saved as a book's folder in bench/regress/ keeps them: source.json and pages/."""
    from rtlbook.model import Line, Page

    words = ["باد آمد و باران زد و ما در خانه ماندیم تا شب شد و", "همه خوابیدند و کسی چیزی نگفت."]
    (folder / "pages").mkdir(parents=True)
    for n in (1, 2):
        page = Page(n, "ocr", 2000, 3000, [Line(w, (300, 400 + 80 * i, 1700, 460 + 80 * i), 95.0)
                                           for i, w in enumerate(words)], settings=settings)
        (folder / "pages" / f"{n:04d}.json").write_text(rg._page_json(page.to_dict()), "utf-8")
    (folder / "source.json").write_text(json.dumps({
        "name": "b", "pdf": "b.pdf", "pages": None, "page_count": 2, "digest": "0" * 64,
        "kinds": [{"number": n, "kind": "exported", "dpi": None} for n in (1, 2)]}), "utf-8")


def test_a_book_converted_from_its_saved_pages(tmp_path):
    from typer.testing import CliRunner

    from rtlbook.cli import app
    from rtlbook.pipeline import OcrSettings, cache_key, reader_for

    _saved_book(tmp_path / "b", cache_key(OcrSettings(reader=reader_for("auto", "exported"))))
    saved = (tmp_path / "b" / "pages" / "0001.json").read_text("utf-8")
    assert saved.count("\n") > 10 and '"seconds": 0' in saved  # a text line to a line, for diffs
    out = tmp_path / "out"
    r = CliRunner().invoke(app, ["convert", str(tmp_path / "b"), "--lang", "fas", "-o", str(out / "b.epub"), "--work", str(out / "w")])
    assert r.exit_code == 0, r.output
    assert "ما در خانه ماندیم" in (out / "w" / "paragraphs.txt").read_text("utf-8") and (out / "b.epub").exists()
    assert (out / "w" / "notes.txt").read_text("utf-8") == ""  # no notes in it

    _saved_book(tmp_path / "c", {**cache_key(OcrSettings(reader=reader_for("auto", "exported"))), "revision": 0})  # the OCR changed since
    r = CliRunner().invoke(app, ["convert", str(tmp_path / "c"), "--lang", "fas", "-o", str(out / "c.epub"), "--work", str(out / "c")])
    assert r.exit_code == 2 and "other OCR settings" in r.output


def test_a_book_may_name_several_page_ranges(tmp_path, monkeypatch):
    from rtlbook.conversion import parse_pages

    monkeypatch.setattr(rg, "SAVED", tmp_path)
    monkeypatch.setattr(rg, "LOCAL_BOOKS", tmp_path / "none.json")
    (tmp_path / "fa" / "b").mkdir(parents=True)
    (tmp_path / "fa" / "b" / rg.BOOK).write_text(json.dumps({"pdf": "b.pdf", "pages": "2-4,7,9-10"}), "utf-8")
    [book] = rg.books()
    assert parse_pages(book.pages, 20) == [2, 3, 4, 7, 9, 10]
    assert parse_pages(book.pages, 9) == [2, 3, 4, 7, 9]  # never past the PDF's end


def test_a_books_folder_says_its_language(tmp_path, monkeypatch):
    monkeypatch.setattr(rg, "SAVED", tmp_path)
    monkeypatch.setattr(rg, "LOCAL_BOOKS", tmp_path / "local.json")
    for language, name in (("ar", "a"), ("fa", "b")):
        (tmp_path / language / name).mkdir(parents=True)
        (tmp_path / language / name / rg.BOOK).write_text(json.dumps({"pdf": f"input/public-domain/{name}.pdf"}), "utf-8")
    (tmp_path / "local.json").write_text(json.dumps([{"name": "c", "pdf": "c.pdf"}, {"name": "d", "pdf": "d.pdf", "language": "ar"}]))
    assert [(b.name, b.language) for b in rg.books()] == [("b", "fa"), ("a", "ar"), ("c", "fa"), ("d", "ar")]  # Farsi first
    assert rg.books(["a"])[0].saved == tmp_path / "ar" / "a"


def test_languages_are_never_added_up_and_arabic_is_reported_not_failed(tmp_path, monkeypatch):
    monkeypatch.setattr(rg, "SAVED", tmp_path)
    book = lambda c, **more: {"pdf": "input/public-domain/a.pdf", "page_count": 1, "seconds_a_page": 1.0, "peak_mb": 1,
                              "score": {"char_errors": c, "ref_chars": 1000}, **more}
    got = rg.totals({"a": book(10), "b": book(30, language="fa"), "c": book(500, language="ar"), "d": {"page_count": 1}})
    assert {k: (t["char_errors"], t["ref_chars"]) for k, t in got.items()} == {"fa": (40, 2000), "ar": (500, 1000)}
    run = lambda c, language: {"version": "1.0.0", "cpu": "x", "cpus": 2, "books": {"a": book(c, language=language)}}
    assert rg.check(run(11, "fa"), [run(10, "fa")])[0] == ["a: more letters wrong, 10 -> 11"]
    failures, _, notes = rg.check(run(11, "ar"), [run(10, "ar")])
    assert failures == [] and notes == ["a: more letters wrong, 10 -> 11 (reported, not failed: Arabic is being evaluated)"]


def test_an_arabic_book_is_scored_by_arabics_letters(tmp_path):
    text = tmp_path / "reference.txt"
    right = ["ذهبت الفتاة إلى المدرسة في الصباح مع أخيها الصغير وعادت إلى البيت", "ثم نامت حتى المساء"]
    text.write_text("\n\n".join(right), "utf-8")
    book = lambda language: rg.Book("a", Path("input/public-domain/a.pdf"), reference=str(text), language=language)
    read = [right[0].replace("الفتاة", "الفتاه"), right[1]]
    assert rg.score(book("ar"), right)["char_errors"] == 0 and rg.spacing_score(book("ar"), right)["spacing_errors"] == 0
    assert rg.score(book("ar"), read)["char_errors"] == 1 and rg.score(book("fa"), read)["char_errors"] == 0
    # printed without the hamza, as old books are: hidden by the second figure, a real misreading isn't
    old = rg.score(book("ar"), [p.translate(str.maketrans("أإ", "اا")) for p in read])
    assert (old["char_errors"], old["char_errors_bare_alef"], old["word_errors_bare_alef"]) == (4, 1, 1)
    assert "but for alef's hamza: letters" in rg.score_line(old) and "cer_bare_alef" not in rg.score(book("fa"), read)
    run = lambda n: {"version": "1.0.0", "cpu": "x", "cpus": 2, "books": {"a": {"language": "ar", "pdf": "a.pdf", "page_count": 1,
           "seconds_a_page": 1.0, "peak_mb": 1, "score": {"char_errors": 9, "ref_chars": 99, "char_errors_bare_alef": n}}}}
    assert rg.check(run(3), [run(2)])[2] == ["a: more letters wrong but for alef's hamza, 2 -> 3 (watched, not failed)"]


def test_a_change_to_a_note_is_a_change(tmp_path, monkeypatch):
    monkeypatch.setattr(rg, "SAVED", tmp_path / "saved")
    monkeypatch.setattr(rg, "WORK", tmp_path / "work")
    book = rg.Book("کتاب", rg.Path("input/public-domain/a.pdf"))
    paras = ["باد آمد[^1] و باران زد.", rg.NOTES, "[page 1] 1 - یادداشتی کوتاه"]
    rg.save(book, {"notes": 1}, paras)
    assert rg.compare(book, {"notes": 1}, paras).same
    [c] = rg.compare(book, {"notes": 1}, paras[:2] + ["[page 1] 1 - یادداشتی بلند"]).changes  # same count, new text
    assert c.at == 3
    [c] = rg.compare(book, {"notes": 1}, ["باد آمد و باران[^1] زد."] + paras[1:]).changes  # the mark moved
    assert c.at == 1
    assert rg.text_only(paras) == paras[:1] and rg.text_only(paras[:1]) == paras[:1]


def test_note_marks_are_not_scored():
    from rtlbook import evaluate

    assert evaluate.read_text("## فصل[^2]\nباد آمد[^12] و رفت.") == "فصل\nباد آمد و رفت."


def test_a_book_s_pdf_is_fetched_from_its_address_and_must_be_the_file_named(tmp_path, monkeypatch):
    import hashlib
    import http.client
    import urllib.error

    data = b"%PDF-1.4 a made-up scan"
    sha = hashlib.sha256(data).hexdigest()
    url = f"https://copies.example/{sha}.pdf"
    asked = []

    def get(answer):
        def _get(address, timeout=300):
            asked.append(address)
            if isinstance(answer, Exception):
                raise answer
            return answer
        return _get

    book = lambda name: rg.Book(name, tmp_path / "public-domain" / f"{name}.pdf", url=url, sha256=sha)
    monkeypatch.setattr(rg, "_get", get(data))
    rg.fetch(book("a"))
    assert book("a").pdf.read_bytes() == data and asked == [url]
    rg.fetch(book("a"))  # already here, the file named: not asked again
    assert asked == [url]
    for answer, said in ((b"%PDF-1.4 another file", "SHA-256 differs"),
                         (urllib.error.HTTPError(url, 404, "Not Found", None, None), "couldn't be fetched"),
                         (http.client.IncompleteRead(b"%PDF"), "couldn't be fetched")):
        monkeypatch.setattr(rg, "_get", get(answer))
        try:
            rg.fetch(book("b"))
            raise AssertionError("kept a file that isn't the one named")
        except RuntimeError as e:
            assert said in str(e) and "b" in str(e) and not book("b").pdf.exists()
    asked.clear()
    rg.fetch(rg.Book("c", tmp_path / "c.pdf"))  # no address: a local book, nothing fetched
    assert asked == []


def test_the_full_regression_stops_on_more_errors_and_on_a_slowdown_on_the_same_processor(tmp_path, monkeypatch):
    monkeypatch.setattr(rg, "SAVED", tmp_path / "saved")
    rec = lambda c, w, s=2.0, mb=600: {"pdf": "input/public-domain/a.pdf", "seconds_a_page": s, "peak_mb": mb,
                                        "score": {"char_errors": c, "word_errors": w}}
    run = lambda book, cpu="X", **kw: {"version": kw.get("version", "0.19.0"), "cpu": cpu, "cpus": 2,
                                        "books": {"a": book}, **({"accepted_slower": kw["ok"]} if "ok" in kw else {})}
    first = run(rec(400, 2000), version="0.18.0")
    assert rg.check(run(rec(400, 2000)), [first]) == ([], [], [])
    assert rg.check(run(rec(390, 1990)), [first]) == ([], [], [])  # better
    # more word gaps wrong: a note, never a failure
    gapped = run({**rec(400, 2000), "spacing_errors": 50}, version="0.18.0")
    assert rg.check(run({**rec(400, 2000), "spacing_errors": 50}), [gapped]) == ([], [], [])
    failures, _, notes = rg.check(run({**rec(400, 2000), "spacing_errors": 51}), [gapped])
    assert failures == [] and notes == ["a: more word gaps wrong, 50 -> 51 (watched, not failed)"]
    # a word joined that is two (a half-space for a space): its own note, never a failure
    broken = run({**rec(400, 2000), "half_for_space": 14, "space_for_half": 400}, version="0.18.0")
    failures, _, notes = rg.check(run({**rec(400, 2000), "half_for_space": 19, "space_for_half": 400}), [broken])
    assert failures == [] and notes == ["a: more half-spaces where the checked text has a space, 14 -> 19 "
                                        "(watched, not failed)"]
    assert rg.check(run(rec(401, 2000)), [first])[0] == ["a: more letters wrong, 400 -> 401"]
    _, slower, _ = rg.check(run(rec(400, 2000, s=2.7, mb=900)), [first])  # 35% slower, 50% bigger
    assert len(slower) == 2
    assert rg.check(run(rec(400, 2000, s=2.5)), [first])[1] == []  # within the 30%
    # another processor: speed not compared, said so
    _, slower, notes = rg.check(run(rec(400, 2000, s=5.0), cpu="Y"), [first])
    assert not slower and len(notes) == 1
    # many small slowdowns add up: 2.0 -> 2.5 -> 3.1 is within 30% of the last, over 50% of the first
    second = run(rec(400, 2000, s=2.5), version="0.18.1")
    assert any("drift" in x for x in rg.check(run(rec(400, 2000, s=3.1)), [first, second])[1])
    # an accepted slowdown becomes the drift reference
    accepted = run(rec(400, 2000, s=2.5), version="0.18.1", ok="a more accurate reader")
    assert rg.check(run(rec(400, 2000, s=3.1)), [first, accepted])[1] == []
    # no release's numbers: the book's baseline score
    (tmp_path / "saved" / "fa" / "a").mkdir(parents=True)
    (tmp_path / "saved" / "fa" / "a" / "baseline.json").write_text(json.dumps({"score": {"char_errors": 400, "word_errors": 2000}}))
    assert rg.check(run(rec(400, 2001)), [])[0] == ["a: more words wrong, 2000 -> 2001"]
    # the checked text changed since the last release: compared with the baseline, said so
    old_text = run({**rec(390, 1990), "reference": "https://example.org/a.epub"}, version="0.19.0")
    now = run({**rec(410, 2000), "reference": "tests/data/a/reference.txt"})
    failures, _, notes = rg.check(now, [old_text])
    assert failures == ["a: more letters wrong, 400 -> 410"] and any("checked text changed" in x for x in notes)
    assert rg.check(run({**rec(395, 1995), "reference": "tests/data/a/reference.txt"}), [old_text])[0] == []


def test_the_full_regressions_parts_merge_into_one_record_each_book_on_its_own_processor():
    score = lambda c, w: {"char_errors": c, "ref_chars": 1000, "word_errors": w, "ref_words": 200}
    part = lambda name, cpu, passed=True, **b: {
        "version": "0.24.0-3-gabc", "commit": "old", "date": "2026-12-20", "cpu": cpu, "cpus": 2,
        "books": {name: {"page_count": 10, "score": score(10, 5), "cpu": cpu, "cpus": 2, **b}},
        "passed": passed, "failures": [] if passed else [f"{name}: more letters wrong, 9 -> 10"],
        "slower": [], "notes": [f"{name}: a note", "shared"], "compared_with": "0.24.0"}
    now = rg.merge([part("a", "X"), part("b", "Y")], "0.25.0", "abc")
    assert set(now["books"]) == {"a", "b"} and now["passed"] and now["failures"] == []
    assert (now["version"], now["commit"], now["compared_with"]) == ("0.25.0", "abc", "0.24.0")
    assert now["cpu"] == "X / Y" and now["books"]["a"]["cpu"] == "X" and now["notes"] == ["a: a note", "shared", "b: a note"]
    assert now["totals"]["fa"]["char_errors"] == 20 and now["totals"]["fa"]["pages"] == 20
    failed = rg.merge([part("a", "X"), part("b", "X", passed=False)], "0.25.0", "abc")
    assert not failed["passed"] and failed["failures"] == ["b: more letters wrong, 9 -> 10"] and failed["cpu"] == "X"
    assert not rg.merge([], "0.25.0", None)["passed"]
    # a book's own processor decides whether its speed is compared, not the run's (which names both)
    rec = lambda cpu, s: {"pdf": "input/public-domain/a.pdf", "seconds_a_page": s, "peak_mb": 600, "cpu": cpu, "cpus": 2,
                          "score": {"char_errors": 1, "word_errors": 1}}
    last = {"version": "0.24.0", "cpu": "X", "cpus": 2, "books": {"a": rec("X", 2.0)}}
    assert len(rg.check({"cpu": "X / Y", "cpus": 2, "books": {"a": rec("X", 3.0)}}, [last])[1]) == 1
    _, slower, notes = rg.check({"cpu": "X", "cpus": 2, "books": {"a": rec("Y", 3.0)}}, [last])
    assert slower == [] and "now Y, 2 CPUs" in notes[0]


def test_a_changed_checked_text_is_known_by_its_content_when_both_records_have_it(tmp_path, monkeypatch):
    monkeypatch.setattr(rg, "SAVED", tmp_path / "saved")
    (tmp_path / "saved" / "fa" / "a").mkdir(parents=True)
    (tmp_path / "saved" / "fa" / "a" / "baseline.json").write_text(json.dumps({"score": {"char_errors": 400, "word_errors": 2000}}))
    rec = lambda c, path, sha=None: {"pdf": "input/public-domain/a.pdf", "seconds_a_page": 2.0, "peak_mb": 600,
                                     "score": {"char_errors": c, "word_errors": 2000}, "reference": path,
                                     **({"reference_sha256": sha} if sha else {})}
    run = lambda book, version="0.21.0": {"version": version, "cpu": "X", "cpus": 2, "books": {"a": book}}
    last = run(rec(390, "bench/regress/a/reference.txt", "1" * 64), "0.20.1")
    # corrected in place: the same path, another file. Compared with the baseline (400), not the release (390)
    failures, _, notes = rg.check(run(rec(395, "bench/regress/a/reference.txt", "2" * 64)), [last])
    assert failures == [] and any("checked text changed" in x and "SHA-256" in x for x in notes)
    assert rg.check(run(rec(401, "bench/regress/a/reference.txt", "2" * 64)), [last])[0] == ["a: more letters wrong, 400 -> 401"]
    # moved, the same file: still compared with the release
    failures, _, notes = rg.check(run(rec(395, "elsewhere/a.txt", "1" * 64)), [last])
    assert failures == ["a: more letters wrong, 390 -> 395"] and notes == []
    # a record from before the SHA-256 was kept: by its path, as before
    before = run(rec(390, "bench/regress/a/reference.txt"), "0.20.0")
    assert rg.check(run(rec(395, "bench/regress/a/reference.txt", "2" * 64)), [before])[0] == ["a: more letters wrong, 390 -> 395"]
    assert any("checked text changed" in x for x in rg.check(run(rec(395, "elsewhere/a.txt", "1" * 64)), [before])[2])


def test_the_release_record_names_the_checked_text_by_its_content(tmp_path):
    import hashlib

    text = tmp_path / "reference.txt"
    text.write_text("باد آمد و باران زد.", "utf-8")
    book = rg.Book("a", Path("input/public-domain/a.pdf"), reference=str(text))
    report = {"pages": 1, "engine": {}, "ocr_settings": {}}
    b = rg.bench_record(book, ["باد آمد و باران زد."], {"report": report, "seconds": 2.0, "peak_mb": 300})
    assert b["reference_sha256"] == hashlib.sha256(text.read_bytes()).hexdigest() and b["score"]["char_errors"] == 0
    none = rg.bench_record(rg.Book("b", Path("b.pdf")), [], {"report": report, "seconds": 2.0, "peak_mb": 300})
    assert none["reference_sha256"] is None and none["score"] is None


def test_the_releases_results_are_read_oldest_first_up_to_a_version(tmp_path):
    for v in ("0.18.0", "0.9.1", "0.18.10", "0.19.0"):
        (tmp_path / f"v{v}.json").write_text(json.dumps({"version": v}))
    assert [r["version"] for r in rg.release_results(tmp_path, upto="0.18.10")] == ["0.9.1", "0.18.0", "0.18.10"]
    # a build between releases (git describe's version) and one outside the image
    assert [r["version"] for r in rg.release_results(tmp_path, upto="0.18.0-3-gabc1234")] == ["0.9.1", "0.18.0"]
    assert len(rg.release_results(tmp_path, upto="dev")) == 4


def test_the_full_regression_reads_every_book_with_a_public_scan_and_adds_them_up():
    both = rg.Book("a", Path("a.pdf"), reference="https://x/a.epub", url="https://x/a.pdf")
    no_text = rg.Book("b", Path("b.pdf"), url="https://x/b.pdf")
    assert rg.from_scans([both, no_text, rg.Book("c", Path("c.pdf"))]) == [both, no_text]
    book = lambda c, n, w, m, s, pages, mb: {"score": {"char_errors": c, "ref_chars": n, "word_errors": w,
                                                         "ref_words": m}, "seconds_a_page": s, "page_count": pages,
                                              "peak_mb": mb, "low_confidence_pages": 1}
    t = rg.total({"a": book(10, 1000, 5, 100, 2.0, 10, 300), "b": book(30, 1000, 15, 100, 4.0, 30, 400)})
    assert (t["cer"], t["wer"], t["pages"], t["books"]) == (0.02, 0.1, 40, 2)
    assert not {"seconds_a_page", "peak_mb", "low_confidence_pages"} & set(t)  # they move whenever a book joins
    gaps = {"spacing_errors": 30, "spacing_gaps": 600, "half_for_space": 3, "space_for_half": 20}
    t = rg.total({"a": {**book(10, 1000, 5, 100, 2.0, 10, 300), **gaps}, "b": book(30, 1000, 15, 100, 4.0, 30, 400)})
    assert (t["spacing_errors"], t["spacing_gaps"], t["spacing_wrong"]) == (30, 600, 0.05)  # books with gaps only
    assert (t["half_for_space"], t["space_for_half"]) == (3, 20)


STORY = ["## باران", "آن روز باد آمد و باران زد و ما همه در خانه ماندیم.", "گفت: برویم.", "شب که شد چراغ را روشن کردیم و کنار "
         "پنجره نشستیم و حرف زدیم.", "پایان"]


def test_a_book_scored_by_its_letters_alone(tmp_path):
    """`scored: letters`: a spoiled letter is worse, a changed space isn't, no words or gaps are counted; its title and
    contents pages, which the checked text doesn't have, are left out, and a paragraph lost isn't."""
    text = tmp_path / "reference.txt"
    text.write_text("\n\n".join(STORY).replace("## ", "") + f"\n\n{rg.NOTES}\n\nیادداشتی", "utf-8")
    book = rg.Book("a", Path("input/public-domain/a.pdf"), reference=str(text), letters_only=True)
    front, back = ["باران", "تهران ۱۳۴۱", "فهرست", "باران ۵"], ["چاپخانه"]
    clean = rg.score(book, front + STORY + back)
    assert clean["char_errors"] == 0 and "word_errors" not in clean and rg.spacing_score(book, STORY) is None
    assert rg.covered(rg.reference_text(book), front + STORY + back) == STORY
    worse = lambda paras: rg.Result(book, {}, 0, [], score=(clean, rg.score(book, front + paras + back))).worse
    assert worse([p.replace("خانه", "خابه") for p in STORY])
    assert not worse([p.replace("باد آمد", "بادآمد") for p in STORY])
    assert worse(STORY[:2] + STORY[3:]) and worse(STORY[1:]) and worse(STORY[:-1])
    spoiled = rg.score(book, [p.replace("خانه", "خابه") for p in STORY])
    rg.write_page([rg.Result(book, {}, 0, [], score=(clean, spoiled))], tmp_path / "r.html")
    page = (tmp_path / "r.html").read_text("utf-8")
    assert "Against its checked text: 0.00% letters wrong" in page and "words wrong" not in page
    whole = rg.Book("a", book.pdf, reference=str(text))
    assert rg.score(whole, STORY)["word_errors"] == 0 and rg.spacing_score(whole, STORY)["spacing_errors"] == 0


def test_paragraph_breaks_missed_and_extra():
    breaks = lambda paras: tuple(rg.paragraph_breaks("\n\n".join(STORY).replace("## ", ""), paras).values())
    assert breaks(STORY) == (0, 0, 4)
    assert breaks([*STORY[:1], " ".join(STORY[1:3]), *STORY[3:]]) == (1, 0, 4)
    first, rest = STORY[3].split(" و ", 1)
    assert breaks([*STORY[:3], first, "و " + rest, *STORY[4:]]) == (0, 1, 4)
    assert breaks([*STORY[:2], "گقت: بر ویم.", *STORY[3:]]) == (0, 0, 4)  # a misread and a split word beside a break


def test_books_scored_by_their_letters_in_the_verdict_and_the_total():
    """More letters wrong fails, more paragraph breaks wrong is a note; the total's words are the other books'."""
    dog = lambda c, m: {"pdf": "input/public-domain/a.pdf", "page_count": 1, "seconds_a_page": 1.0, "peak_mb": 1,
                        "reference": "r.txt", "score": {"char_errors": c, "ref_chars": 1000, "breaks_missed": m,
                                                        "breaks_extra": 0, "ref_breaks": 40}}
    run = lambda b: {"version": "1.0.0", "cpu": "x", "cpus": 2, "books": {"a": b}}
    assert rg.check(run(dog(10, 5)), [run(dog(10, 5))]) == ([], [], [])
    assert rg.check(run(dog(11, 5)), [run(dog(10, 5))])[0] == ["a: more letters wrong, 10 -> 11"]
    failures, _, notes = rg.check(run(dog(10, 6)), [run(dog(10, 5))])
    assert failures == [] and notes == ["a: more paragraph breaks missed, 5 -> 6 (watched, not failed)"]
    words = {**dog(5, 0), "score": {"char_errors": 5, "ref_chars": 1000, "word_errors": 20, "ref_words": 200}}
    assert "wer" not in rg.total({"a": dog(10, 5)})
    t = rg.total({"a": dog(10, 5), "b": words})
    assert (t["char_errors"], t["ref_chars"], t["word_errors"], t["ref_words"]) == (15, 2000, 20, 200)


def test_the_books_table_is_the_folders():
    """bench/regress/README.md's table of the books says what the folders hold: every book, its pages, whether its
    scan is fetched and whether it has a checked text; and every folder there is a whole book."""
    import re

    rows = {m[1]: [c.strip() for c in m[2].split("|")] for m in
            re.finditer(r"^\| `([a-z0-9-]+)` \|(.*)\|$", (rg.SAVED / "README.md").read_text("utf-8"), re.M)}
    found = {b.name: b for b in rg.books() if b.baseline.parent.parent.parent == rg.SAVED}
    assert set(rows) == set(found) == {p.name for p in rg.SAVED.glob("*/*") if p.is_dir()}
    for name, (_, pages, scan, text, why) in rows.items():
        book = found[name]
        assert book.public and book.baseline.exists() and (book.saved / "source.json").exists(), name
        assert pages.replace("–", "-") == book.pages if book.pages else pages.startswith("all "), name
        assert (scan == "yes") == bool(book.url and book.sha256 and book.url.endswith(f"/{book.sha256}.pdf")), name
        assert ("reference.txt" in text) == bool(book.reference), name
        assert not book.reference or (Path(book.reference).is_file() and (book.saved / "README.md").exists()), name
        assert why, name


def test_a_release_record_has_lines_and_words_and_no_mean_confidence(monkeypatch):
    """bench_record keeps the lines and words read (report.json), not the mean confidence: each reader has its own
    scale, so it compares nothing (dropped after 0.21.0)."""
    monkeypatch.setattr(rg, "score", lambda book, paras: None)
    report = {"pages": 2, "lines": 40, "words": 300, "engine": {"read_by": "parisaocr"}, "ocr_settings": {"jobs": 2},
              "ocr_seconds_per_page_single_thread": 1.5, "mean_confidence": 2.0, "low_confidence_pages": [1],
              "paragraphs": 9}
    b = rg.bench_record(rg.Book("a", Path("a.pdf")), [], {"report": report, "seconds": 4.0, "peak_mb": 300})
    assert (b["lines"], b["words"], b["low_confidence_pages"], b["seconds_a_page"]) == (40, 300, 1, 2.0)
    assert "mean_confidence" not in b and "changed_paragraphs" not in b


def test_comparing_readers_writes_only_their_records(tmp_path, monkeypatch):
    """`regress --readers`: each reader converts the books with a checked text in its own work folder, and only its
    record is written: every baseline.json and the releases' records stay byte for byte as they were."""
    kept = {p: p.read_bytes() for p in [*Path("bench/regress").glob("*/*/baseline.json"), *Path("bench/releases").glob("*")]}
    assert any(p.name == "baseline.json" for p in kept)
    monkeypatch.setattr(rg, "READER_WORK", tmp_path / "work")
    monkeypatch.setattr(rg, "READER_RECORDS", tmp_path / "records")
    pdf = tmp_path / "scan.pdf"
    pdf.write_bytes(b"%PDF")

    def fetch(book):
        book.pdf = pdf  # the scan, as if fetched

    seen = []

    def convert(book, jobs, source=None, work=None, measure=None, reader=None):
        seen.append((book.name, source, work, reader))
        measure.update(seconds=10.0, peak_mb=500, report={
            "pages": 5, "lines": 100, "words": 900, "engine": {"rtlbook": "dev", "read_by": f"{reader} 1.0"},
            "ocr_settings": {"jobs": jobs}})
        return {}, ["## فصل یک", "باد آمد و باران زد.", "شب شد و ما رفتیم."]

    monkeypatch.setattr(rg, "fetch", fetch)
    monkeypatch.setattr(rg, "convert", convert)
    monkeypatch.setattr(rg, "score", lambda book, paras: {"cer": 0.01, "char_errors": 1, "ref_chars": 100,
                                                          "wer": 0.1, "word_errors": 1, "ref_words": 10})
    monkeypatch.setattr(rg, "reference_text", lambda book: "فصل یک باد آمد و باران زد. شب شد و ما رفتیم.")
    assert rg.compare_readers(["parisaocr", "ketab"], jobs=2, image_mb=1000, commit="abc", say=lambda s: None) == 0

    assert {p: p.read_bytes() for p in kept} == kept
    names = [b.name for b in rg.reader_books()]
    assert "buried-alive-1963" in names and all(b.url and b.reference and not b.letters_only for b in rg.reader_books())
    assert [(n, s, w, r) for n, s, w, r in seen] == [(n, pdf, tmp_path / "work" / r, r)
                                                     for r in ("parisaocr", "ketab") for n in names]
    assert not list((tmp_path / "records").glob("ar/*"))  # neither reads Arabic
    rec = json.loads((tmp_path / "records" / "fa" / "ketab.json").read_text("utf-8"))
    assert {k: rec[k] for k in ("reader", "licence", "image", "language", "model", "jobs", "image_mb", "commit")} == {
        "reader": "ketab", "licence": "Apache-2.0", "image": "readers", "language": "fa", "model": "ketab 1.0",
        "jobs": 2, "image_mb": 1000, "commit": "abc"}
    b = rec["books"]["buried-alive-1963"]
    assert b["language"] == "fa" and b["seconds_a_page"] == 2.0 and b["spacing_wrong"] == 0 and b["spacing_gaps"] > 0
    assert json.loads((tmp_path / "records" / "fa" / "parisaocr.json").read_text("utf-8"))["image"] == "rtlbook"

    # a book named: its record stays in the work folder, out of git
    assert rg.compare_readers(["tesseract"], only=["buried-alive-1963"], say=lambda s: None) == 0
    assert (tmp_path / "work" / "fa" / "tesseract.json").exists() and not (tmp_path / "records" / "fa" / "tesseract.json").exists()
    assert rg.compare_readers(["nobody"], say=lambda s: None) == 2


def test_word_gaps_over_a_whole_text_line_up_words_first():
    from rtlbook import bench

    ref = "باد آمد و باران زد. شب شد و ما رفتیم به خانه‌ها."
    assert bench.spacing_long(ref, ref) == (0, bench.spacing(ref, ref)[1])
    hyp = "باد آمد و باران زد. شب شدو ما رفتیم به خانه ها."  # a gap lost, a half-space read as a space
    assert bench.spacing_long(ref, hyp) == bench.spacing(ref, hyp) == (2, bench.spacing(ref, ref)[1])
