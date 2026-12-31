from rtlbook import script
from rtlbook.languages import ARABIC as ARABIC_RULES, FARSI as FARSI_RULES
from rtlbook.script import sample_pages


def test_sample_pages_skip_the_ends_and_repeat_for_the_same_book():
    pages = sample_pages(list(range(1, 201)), "abc")
    assert len(pages) == script.TRIES and len(set(pages)) == len(pages)
    assert all(21 <= n <= 180 for n in pages)  # not the first or last tenth
    assert sample_pages(list(range(1, 201)), "abc") == pages
    assert sorted(sample_pages([1, 2, 3], "abc")) == [1, 2, 3]  # short books: every page


def test_a_reader_not_the_languages_own_gives_no_answer(monkeypatch):
    from pathlib import Path

    from rtlbook import conversion, pipeline

    monkeypatch.setattr(pipeline, "extract_pages", lambda *a: 1 / 0)  # no page read for it
    for lang, reader in (("fas", "ketab"), ("ara", "parisaocr"), ("urd", "parisaocr")):
        got = conversion.check_script_of(Path("x.pdf"), [1, 2], pipeline.OcrSettings(lang=lang, reader=reader), Path("c"), 1, "abc")
        assert got.fits is None and got.found is None and not got.mismatch and "skipped" in got.message()


FARSI = "پدر چند ژاله و گل در باغ دید و به خانه برگشت"
ARABIC = "ذهب الولد الى المدرسة ثم رجع الى البيت مع اخيه"


def letters(*pages, rules=FARSI_RULES):
    """The check on a book whose sampled pages hold these lines, in the order they are asked for."""
    asked, given = [], iter(pages)

    def read(numbers):
        asked.append(len(numbers))
        return [next(given) for _ in numbers]

    return script.check_letters(read, list(range(1, 101)), "abc", rules), asked


def test_farsi_goes_on_and_arabic_is_told_apart():
    farsi, asked = letters([FARSI] * 10, [FARSI] * 10)
    assert asked == [2] and farsi.found == "Arabic" and not farsi.mismatch
    arabic, _ = letters([ARABIC] * 10, [ARABIC] * 9 + [ARABIC + " گ"])  # a foreign name in it changes nothing
    assert arabic.found == arabic.expected and arabic.no_sign and arabic.mismatch
    assert (farsi.fits, arabic.fits) == (True, False)
    assert "not Farsi" in arabic.message()


def test_a_book_named_arabic_is_told_from_farsi():
    arabic, asked = letters([ARABIC] * 10, [ARABIC] * 9 + [ARABIC + " گ چ پ"], rules=ARABIC_RULES)  # foreign names in it
    assert asked == [2] and arabic.fits is True and arabic.message().startswith("Language: Arabic")
    farsi, _ = letters([FARSI] * 10, [FARSI] * 9 + [FARSI + " دائرة"], rules=ARABIC_RULES)  # an Arabic spelling in it
    assert farsi.fits is False and farsi.mismatch and farsi.found == "Arabic"
    assert "not Arabic" in farsi.message() and "teh marbuta" in farsi.message() and "a Farsi book" in farsi.message()
    english, _ = letters(["The king of Persia came home"] * 20, [], rules=ARABIC_RULES)
    assert english.found == script.OTHER and english.fits is False and "not Arabic" in english.message()
    assert letters(*[[]] * script.TRIES, rules=ARABIC_RULES)[0].fits is None


def test_another_alphabet_is_a_mismatch():
    english, _ = letters(["The king of Persia came home"] * 20, [FARSI, "and the story ends here"] * 3)
    assert english.found == script.OTHER and english.mismatch and english.fits is False


def test_more_pages_are_read_until_there_is_enough_text():
    sparse, asked = letters([], ["12"], [FARSI] * 4, [FARSI] * 10)
    assert asked == [2, 1, 1] and sparse.found == "Arabic"
    empty, asked = letters(*[[]] * script.TRIES)
    assert asked == [2, 1, 1, 1, 1] and empty.found is None and empty.fits is None and not empty.mismatch  # never stopped on too little
