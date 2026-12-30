"""Chapter heading detection that tolerates OCR errors. (Headings set in large type are found by
their size, in text.build_paragraphs; titles sunk on their opening page by their place, sunk_title below.)

Persian novels mark chapters as "فصل <ordinal>" (or بخش/قسمت). OCR mangles these in predictable
ways: a lost dot turns فصل into نصل/قصل, "اول" becomes "اآول", "یازدهم" becomes "بازدهم", and
"دوازدهم" is split into "دو از دهم". We accept a keyword within edit distance 1 and an ordinal
within a small edit distance (spaces ignored), and emit the canonical spelling.
"""

from __future__ import annotations

import re

from rtlbook.chars import ARABIC_LETTERS, LETTERS, TO_LATIN_DIGITS, TO_PERSIAN_DIGITS
from rtlbook.furniture import SUNK
from rtlbook.languages import FARSI, Rules
from rtlbook.layout import rows
from rtlbook.model import Line, Page

KEYWORDS = ("فصل", "بخش", "قسمت")
_UNITS = ["یکم", "دوم", "سوم", "چهارم", "پنجم", "ششم", "هفتم", "هشتم", "نهم"]
_TEENS = ["دهم", "یازدهم", "دوازدهم", "سیزدهم", "چهاردهم", "پانزدهم", "شانزدهم", "هفدهم", "هجدهم", "نوزدهم"]
_TENS = {"بیست": "بیستم", "سی": "سی‌ام", "چهل": "چهلم", "پنجاه": "پنجاهم"}


def _ordinals() -> dict[str, int]:
    words = {"اول": 1, "نخست": 1, "یکم": 1, "هیجدهم": 18}
    for i, w in enumerate(_UNITS[1:], 2):
        words[w] = i
    for i, w in enumerate(_TEENS, 10):
        words[w] = i
    for t, (stem, final) in enumerate(_TENS.items(), 2):
        words[final] = t * 10
        for u, unit in enumerate(_UNITS, 1):
            words[f"{stem} و {unit}"] = t * 10 + u
    return words


ORDINALS = _ordinals()
_ORDINALS_NOSPACE = {k.replace(" ", "").replace("\u200c", ""): (k, v) for k, v in ORDINALS.items()}


def _edit_distance(a: str, b: str, limit: int) -> int:
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > limit:
            return limit + 1
        prev = cur
    return prev[-1]


def match_heading(text: str, rules: Rules = FARSI) -> str | None:
    """Return the canonical heading ("فصل دوازدهم", "فصل ۳") or None; without the language's repairs, as read."""
    as_read = text
    text = re.sub(r"[\s\u200c:.\-–—ـ]+$", "", text.strip())
    toks = text.split()
    if not 2 <= len(toks) <= 5 or re.search(r"[!?؟«»،,]", text):
        return None
    keyword = next((k for k in KEYWORDS if _edit_distance(toks[0], k, 1) <= (1 if k == "فصل" else 0)), None)
    if not keyword:
        return None
    rest = "".join(toks[1:]).replace("\u200c", "")
    if rest.translate(TO_LATIN_DIGITS).isdigit():
        return f"{keyword} {rest}" if rules.repairs else as_read
    best, best_d = None, 99
    for key, (canon, _) in _ORDINALS_NOSPACE.items():
        d = _edit_distance(rest, key, 2)
        if d < best_d:
            best, best_d = canon, d
    # Short ordinals ("دوم") must be exact or 1 edit; long ones allow 2
    if best and best_d <= (1 if len(rest) <= 5 else 2):
        return f"{keyword} {best}" if rules.repairs else as_read
    return None


NUMBERED = re.compile(r"^\s*(?:([۰-۹0-9]{1,2})\s*[-–—ـ:.)]?|ا\s*[-–—ـ:.)])\s*")


def numbered_title(text: str, rules: Rules = FARSI) -> str | None:
    """A numbered title such as "۲ـ غلام" or "۳: طرح یک بیماری", as "۲- غلام". OCR often reads a
    lone ۱ as the letter ا ("ا-مهدی"). Only the text is checked here: the caller also requires a
    short line with space above it, so numbered list items inside paragraphs don't qualify."""
    m = NUMBERED.match(text)
    if not m or not m.group(1) and not rules.repairs:
        return None
    rest = text[m.end():].strip()
    letters = re.findall(f"[{ARABIC_LETTERS}]", rest)
    if (not rest or not re.match(r"[\u0600-\u06FF]", rest) or len(rest.split()) > 6 or len(letters) < 3
            or re.search(r"[0-9۰-۹٠-٩]", rest) or re.search(r"[.!،,:؛]$", rest)):
        return None
    if m.group(1) and int(m.group(1)) == 0:  # chapters never start at zero: OCR junk
        return None
    if not rules.letters:
        return text.strip()  # as read
    number = (m.group(1) or "1").translate(TO_PERSIAN_DIGITS)
    return f"{number}- {rest}"


SUNK_WIDTH = 0.72  # a title sunk on its opening page: narrower than this share of the text column (a detector's box
                   # grown around large type reaches 0.69; the narrowest line that is no title, an imprint, 0.75)...
SUNK_CENTRE = 0.08  # ...its middle this near the column's middle (a share of its width)...
SUNK_TEXT = 0.75  # ...and text under it: one of the next two rows at least this wide a share of the column
SUNK_ALONE_CONF = 60  # a line alone on its page is a title (a half-title) only read with this confidence: else a picture


def sunk_title(page: Page, column: tuple[float, float] | None, start: float | None, line_h: float,
               sparse: bool = False) -> Line | None:
    """The title a chapter or story opens with, known by its place alone, whatever its words, type or language: the
    page's first row, set well below where the book's pages start (`start`, furniture.usual_edges; SUNK), one short
    line centred on the text column (`column`, its left and right edges in pixels), and the text under it, or nothing
    else on the page. A page of short lines (a poem) has no full line under its first; on one with few words (`sparse`:
    credits, a contents page, a publisher's last page) a first line over others is no title."""
    if not column or start is None or not line_h:
        return None
    found = rows([ln for ln in page.lines if len(LETTERS.findall(ln.text)) >= 2])  # specks aside
    if not found or len(found[0]) > 1:
        return None
    ln, (left, right) = found[0][0], column
    width = right - left
    if (width <= 0 or ln.bbox[1] <= start + SUNK * line_h or ln.bbox[2] - ln.bbox[0] >= SUNK_WIDTH * width
            or abs((ln.bbox[0] + ln.bbox[2]) / 2 - (left + right) / 2) > SUNK_CENTRE * width):
        return None
    if len(found) == 1:
        return ln if ln.conf is None or ln.conf >= SUNK_ALONE_CONF else None
    return ln if not sparse and any(o.bbox[2] - o.bbox[0] >= SUNK_TEXT * width for row in found[1:3] for o in row) else None
