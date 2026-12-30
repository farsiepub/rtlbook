"""A page with few words: a title or contents page, its lines kept apart, or a story's short last page, which is prose
(text.sparse_pages)."""

from rtlbook.model import Line, Page
from rtlbook.text import build_paragraphs, sparse_pages

BODY = "روز بعد همه با هم به باغ رفتند و تا عصر آنجا ماندند و"


def lines(*texts, x0=300):
    return [Line(t, (x0, 400 + k * 100, 1700, 460 + k * 100), 95.0) for k, t in enumerate(texts)]


def book(*last):
    pages = [Page(n, "ocr", 2000, 3000, lines(*[BODY] * 24)) for n in range(1, 7)]
    return [*pages, Page(7, "ocr", 2000, 3000, list(last))]


def test_a_storys_short_last_page_is_prose():
    pages = book(*lines(BODY, BODY, BODY))
    assert sparse_pages(pages) == set()
    [whole] = build_paragraphs(pages)  # one sentence running over every page
    assert whole.text.endswith(" ".join([BODY] * 3))


def test_a_title_page_is_not():
    assert sparse_pages(book(*lines("باغ سیب", "نشر نمونه", "تهران", x0=1200))) == {7}


def test_nor_a_contents_page_wide_with_dots():
    row = "سیب " + "." * 60 + " ۱۲"
    assert sparse_pages(book(*lines(row, row, row, row))) == {7}
