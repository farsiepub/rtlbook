"""A paragraph starts where the print sets its first line in, by the indent the book itself uses (text.book_indent)."""

from rtlbook.model import Line, Page
from rtlbook.text import book_indent, build_paragraphs

RIGHT, LEFT, INDENT = 1850, 350, 150
FULL = "باد آمد و باران زد و ما در خانه ماندیم تا شب شد و"


def page(rows, number=1):
    """rows: (text, how far in it starts, where it ends) a line."""
    return Page(number, "ocr", 2200, 3300, [Line(t, (left, 500 + 110 * k, RIGHT - inset, 580 + 110 * k), 99.0)
                                            for k, (t, inset, left) in enumerate(rows)])


def full(text=FULL, inset=0):
    return (text, inset, LEFT)


def book(rows):
    """The rows after five pages that show the book's indent."""
    usual = [full(FULL, INDENT), full(), full(), ("همه خوابیدند.", 0, 1400)] * 4
    return [page(usual, n) for n in range(1, 6)] + [page(rows + [full()] * 6, 6)]


def texts(pages):
    return [p.text for p in build_paragraphs(pages) if p.id.startswith("p006")]


def test_the_indent_is_the_books():
    assert abs(book_indent(book([])) - INDENT / (RIGHT - LEFT)) < 0.01
    assert book_indent([page([full()] * 20, n) for n in range(1, 6)]) is None  # none: paragraphs set otherwise


def test_a_ragged_right_edge_is_no_indent():
    insets = [0, 10, 20, 10, 40, 20, 10, 30, 20, 50, 10, 20, 0, 30, 20, 60]  # pixels, as in handwriting: most near the margin
    ragged = [page([full(inset=i) for i in insets], n) for n in range(1, 6)]
    assert book_indent(ragged) is None


def test_a_line_that_happens_to_open_with_a_word_and_a_colon_goes_on():
    got = texts(book([full(inset=INDENT), full(), full("گفت: شب شد و ما در خانه ماندیم و باران زد و باد"), full()]))
    assert len(got) == 1


def test_a_line_set_in_starts_a_paragraph_after_a_full_line_too():
    got = texts(book([full(inset=INDENT), full("باد آمد و باران زد و ما در خانه ماندیم تا شب شد."), full(inset=INDENT), full()]))
    assert len(got) == 2


def test_turns_of_speech_each_start_one():
    got = texts(book([("- کجا بودی؟", INDENT, 1300), ("- در خانه.", INDENT, 1350), ("مادر: - بیا!", INDENT, 1300),
                      full(inset=INDENT)]))
    assert len(got) == 4


def test_speech_that_is_not_set_in_goes_on():
    got = texts(book([full(inset=INDENT), full("باد آمد و باران زد و ما در خانه ماندیم تا او گفت:"), full("- شب شد و باران زد و ما ماندیم")]))
    assert len(got) == 1


def test_a_numbered_lists_entries_at_the_margin_stay_apart():
    got = texts(book([full("۱ - باد و باران و داستان‌های دیگر که در این کتاب آمده است"), full("۲ - شب و خانه و داستان‌های دیگر که در این کتاب آمده است")]))
    assert len(got) == 2


def test_verse_set_in_keeps_its_lines_together():
    got = texts(book([("باد آمد و باران زد", INDENT, 900), ("شب شد و ما ماندیم", INDENT, 900), full(inset=INDENT)]))
    assert len(got) == 2 and "\n" in got[0]


def test_a_book_without_an_indent_goes_by_the_dialogue_marks():
    pages = [page([full()] * 12, n) for n in range(1, 4)] + [page([full(), full("- شب شد و باران زد"), *[full()] * 6], 6)]
    assert len(texts(pages)) >= 1 and any(t.startswith("-") for t in texts(pages))
