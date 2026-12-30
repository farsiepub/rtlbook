"""Titles known by their place: a short centred line sunk at the top of its page (headings.sunk_title)."""

from rtlbook.model import Line, Page
from rtlbook.text import build_paragraphs

LEFT, RIGHT, LINE = 300, 1700, 60
BODY = "روز بعد همه با هم به باغ رفتند و تا عصر آنجا ماندند و"
TITLE = (850, 1100, 1150, 1100 + LINE)  # centred, far below where pages start (400)


def body(top, n):
    return [Line(BODY, (LEFT, top + k * 100, RIGHT, top + k * 100 + LINE), 95.0) for k in range(n)]


def headings(*lines):
    """The headings of a book of six full pages with these lines on a page in its middle."""
    pages = [Page(n, "ocr", 2000, 3000, body(400, 20)) for n in range(1, 8)]
    pages[3].lines = list(lines)
    return [p.text for p in build_paragraphs(pages) if p.heading]


def test_a_title_sunk_over_its_text():
    assert headings(Line("باغ سیب", TITLE, 0.0), *body(1300, 12)) == ["باغ سیب"]  # however sure its reading


def test_in_any_language():
    assert headings(Line("The Orchard", TITLE, 95.0), *body(1300, 12)) == ["The Orchard"]


def test_a_title_alone_on_its_page():
    assert headings(Line("باغ سیب", TITLE, 95.0)) == ["باغ سیب"]
    assert headings(Line("باغ سیب", TITLE, 20.0)) == []  # read badly: a picture


def test_a_title_is_up_to_seven_tenths_of_the_column():
    """A detector's box is grown around the ink: a title in very large type fills more of the column than its letters
    do. A line three quarters of it wide, or more, is text or an imprint."""
    wide = lambda share: Line("باغ سیب", (round(1000 - 700 * share), 1100, round(1000 + 700 * share), 1100 + LINE), 95.0)
    assert headings(wide(0.7), *body(1700, 8)) == ["باغ سیب"] and headings(wide(0.7)) == ["باغ سیب"]
    assert headings(wide(0.75), *body(1700, 8)) == [] and headings(wide(0.75)) == []


def test_no_title():
    high = (850, 400, 1150, 400 + LINE)
    aside = (1400, 1100, RIGHT, 1100 + LINE)
    assert headings(Line("باغ سیب", high, 95.0), *body(600, 18)) == []  # where every page starts
    assert headings(Line("باغ سیب", aside, 95.0), *body(1300, 12)) == []  # at the column's edge, as a paragraph's line
    assert headings(Line(BODY, (LEFT, 1100, RIGHT, 1160), 95.0), *body(1300, 12)) == []  # a full line
    short = [Line("نشر نمونه", (800, y, 1200, y + LINE), 95.0) for y in (1300, 1500)]
    assert headings(Line("باغ سیب", TITLE, 95.0), *short) == []  # a page of credits
