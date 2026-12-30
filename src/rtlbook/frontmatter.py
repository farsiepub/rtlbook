"""Title and author from a book's title page (a first page with little text).

PDF metadata isn't used: in exported Persian PDFs it is usually wrong or junk (another book's title, a website,
"Me"). On the title page, the title is the topmost line in large type, or one in much larger type below it; the author
is a line such as "نوشته: …" / "اثر …", or else the name above such a title, the next large line or the short line
right below the title. Credit lines
(e-book makers, websites, publishers, prizes) are skipped. A guess can be wrong, so convert reports it.
"""

from __future__ import annotations

import re

from rtlbook.chars import ARABIC_LETTERS
from rtlbook.languages import FARSI, Rules
from rtlbook.model import Line, Page, usual_line_height
from rtlbook.text import normalize_text, sparse_pages

CREDITS = re.compile(r"الکترونیک|وب ?لاگ|وب ?گاه|اهتمام|تهیه|توسط|نشر|ناشر|چاپ|جایزه|کتابخانه|سایت|تایپ|تنظیم|"
                     r"تبدیل|کاری از|صفحه ?آرایی|ویراست|www|http|\.com", re.I)
# The city a book was published in, alone on its line (_clean has taken a year off): neither title nor author
CITY = re.compile(r"(?:تهران|طهران|تبریز|مشهد|اصفهان|شیراز|قم|رشت|کرمان|اهواز|همدان|یزد|کابل|برلین|برلن|بمبئی|پاریس|لندن)")
TITLE_MARK = re.compile(r"^(?:نام کتاب|عنوان(?: کتاب)?)\s*[:：]\s*(.+)$")
AUTHOR_MARK = re.compile(r"^(?:نوشته(?:\u200c?ی|\u0654)?|نویسنده|اثر|به قلم|سروده(?:\u200c?ی)?)\s*[:：]?\s*(.+)$")
INITIAL_NAME = re.compile(rf"^[{ARABIC_LETTERS}]\s*\.\s*\S")  # "م. مودب‌پور": a pen name, not a title
LARGE = 1.5  # times the book's usual line height
LARGER = 1.5  # times the topmost large line's height: a line this much larger under it is the title, the top one its author
MIN_CONF = 40
SURE_CONF = 80  # a title read this surely is taken; one read worse only when no other front page gives a better
PERSIAN = re.compile(r"[ء-يپ-ۓ]")


def _clean(text: str, rules: Rules) -> str:
    text = normalize_text(text, rules).strip(" «»\"'()[]-–—ـ:،.")
    text = re.sub(r"\s*[۰-۹0-9]{4}$", "", text).strip()  # a trailing year
    if text.count("(") != text.count(")"):  # "ماندانا معینی (مودب پور" -> keep it readable
        text = text.replace("(", "").replace(")", "").strip()
    return text


def _usable(ln: Line, max_words: int, rules: Rules) -> bool:
    text = _clean(ln.text, rules)
    return (bool(text) and len(PERSIAN.findall(text)) >= 2 and len(text.split()) <= max_words
            and (ln.conf or 0) >= MIN_CONF and not CREDITS.search(ln.text) and not CITY.fullmatch(text.rstrip(" -–—ـ،:")))


def guess_title_author(pages: list[Page], rules: Rules = FARSI) -> tuple[str | None, str | None]:
    """(title, author) from the title page, or None where nothing convincing is found. Of the first pages with little
    text (a cover, a half-title, the title page), the first whose title is read surely, else the one read best; but a
    cover with a name alone is no title when a page after it gives a title by that name."""
    line_h = usual_line_height(pages)
    if line_h is None:
        return None, None
    sparse = sparse_pages(pages)
    found = [_from_page(p, line_h, rules) for p in pages[:5] if p.number in sparse and p.lines]
    if not found:
        return None, None
    title, author, _ = next((f for f in found if f[0] and f[2] >= SURE_CONF), None) or max(found, key=lambda f: f[2])
    if title and not author:
        same = lambda a, b: re.sub(r"\W", "", a) == re.sub(r"\W", "", b)
        title, author = next(((t, a) for t, a, conf in found if t and a and conf >= MIN_CONF and same(a, title)),
                             (title, author))
    return title, author


def _from_page(front: Page, line_h: float, rules: Rules) -> tuple[str | None, str | None, float]:
    """The title and author one page gives, and how surely its title is read (0 for an author alone; -1 for nothing)."""
    lines = sorted(front.lines, key=lambda ln: ln.bbox[1])

    def marked(pattern: re.Pattern) -> tuple[str | None, Line | None]:
        for ln in lines:
            if (m := pattern.match(normalize_text(ln.text, rules))) and (ln.conf or 0) >= MIN_CONF:
                return _clean(m.group(1), rules) or None, ln
        return None, None

    title, _ = marked(TITLE_MARK)  # "نام کتاب : گندم"
    author, author_line = marked(AUTHOR_MARK)  # "نویسنده : م. مودب‌پور"
    if title:
        return title, author, 100.0  # the page says so
    if author_line is not None:  # the title is usually the line right above "نویسنده: …"
        above = [ln for ln in lines if ln.bbox[3] <= author_line.bbox[1]]
        if above and _usable(above[-1], 6, rules) and (above[-1].conf or 0) >= 60:
            return _clean(above[-1].text, rules), author, 100.0

    height = lambda ln: ln.bbox[3] - ln.bbox[1]
    large = [ln for ln in lines if height(ln) >= LARGE * line_h and _usable(ln, 8, rules)]
    names = [ln for ln in large if INITIAL_NAME.match(_clean(ln.text, rules))]
    large = [ln for ln in large if ln not in names]
    if author is None and names:
        author = _clean(names[0].text, rules)
    if not large:
        return None, author, 0.0 if author else -1.0
    title_line = large[0]
    largest = max(large, key=height)
    if height(largest) >= LARGER * height(title_line):  # the author's name above the title
        if author is None and _usable(title_line, 4, rules):
            author = _clean(title_line.text, rules)
        title_line = largest
    title = _clean(title_line.text, rules)
    if author is None:
        below = [ln for ln in lines if ln.bbox[1] > title_line.bbox[3]]
        nxt = next((ln for ln in large if ln.bbox[1] > title_line.bbox[1] and _usable(ln, 4, rules)), None) or next(
            (ln for ln in below[:1] if _usable(ln, 4, rules)), None)
        if nxt is not None:
            author = _clean(nxt.text, rules)
    return title, author, title_line.conf or 0.0
