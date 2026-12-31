from rtlbook import script
from rtlbook.languages import ARABIC as ARABIC_RULES, FARSI as FARSI_RULES
from rtlbook.script import ScriptCheck, check, expected_script, parse_osd, sample_pages

OSD_OUTPUT = """Page number: 0
Orientation in degrees: 0
Rotate: 0
Orientation confidence: 12.34
Script: Latin
Script confidence: 5.28
"""


def test_expected_script():
    assert expected_script("fas") == "Arabic"
    assert expected_script("fas+ara") == "Arabic"
    assert expected_script("heb") == "Hebrew"
    assert expected_script("fas+heb") is None  # two scripts: nothing to check against
    assert expected_script("xyz") is None


def test_parse_osd():
    assert parse_osd(OSD_OUTPUT) == "Latin"
    assert parse_osd("") is None


def test_sample_pages_skip_the_ends_and_repeat_for_the_same_book():
    pages = sample_pages(list(range(1, 201)), "abc")
    assert len(pages) == script.TRIES and len(set(pages)) == len(pages)
    assert all(21 <= n <= 180 for n in pages)  # not the first or last tenth
    assert sample_pages(list(range(1, 201)), "abc") == pages
    assert sorted(sample_pages([1, 2, 3], "abc")) == [1, 2, 3]  # short books: every page


def test_majority_and_mismatch():
    assert ScriptCheck("Arabic", {5: "Latin", 9: "Latin", 12: "Arabic"}).mismatch
    assert not ScriptCheck("Arabic", {5: "Arabic", 9: "Latin", 12: "Arabic"}).mismatch
    assert ScriptCheck("Arabic", {5: "Latin", 9: "Arabic"}).found is None  # a tie is no answer
    assert ScriptCheck("Arabic", {5: None, 9: None}).found is None  # blank pages
    assert not ScriptCheck(None, {5: "Latin"}).mismatch  # nothing expected: never a mismatch


def test_check_stops_once_decided_and_skips_pages_without_an_answer(monkeypatch):
    answers = iter([None, "Latin", "Latin", "Arabic"])
    monkeypatch.setattr(script, "osd", lambda image: next(answers))
    result = check(lambda n: None, list(range(1, 101)), "fas", "abc")
    assert list(result.seen.values()) == [None, "Latin", "Latin"]  # two of three agree: the third can't change it
    assert result.found == "Latin" and result.mismatch


def test_check_skipped_for_unknown_scripts(monkeypatch):
    monkeypatch.setattr(script, "osd", lambda image: 1 / 0)  # never called
    assert check(lambda n: None, [1, 2, 3], "xyz", "abc").seen == {}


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
