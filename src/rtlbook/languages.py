"""What a book's language turns on, in one table. `convert` settles the language once, after inspecting the PDF
(conversion.run), and hands its Rules to every step after the reading: a step asks what to do, never which language it
is. A language not in the table has every such step off. Not here: steps that go by the page itself, for any language
(paragraphs by their indent, large type, running heads, mirrored parentheses), and a reader's own habits, its adapter's.
"""

from __future__ import annotations

from dataclasses import dataclass

from rtlbook.chars import TO_PERSIAN_DIGITS


@dataclass(frozen=True)
class Words:
    """The words the engine writes into an EPUB itself."""

    contents: str  # the navigation page's title
    text: str  # the landmark where the text starts
    start: str  # the section before the first heading
    page: str  # a section of a book without headings, by the page it starts on


ENGLISH = Words("Contents", "Text", "Beginning", "Page")


@dataclass(frozen=True)
class Rules:
    epub: str  # the EPUB's language code
    letters: bool = False  # letters and digits in the language's one form: ی ک for ي ك, no tatweel, ۰-۹
    repairs: bool = False  # OCR's misreads that are real text elsewhere: ء » or , for ،, ه for ۵, ا for ۱, a chapter's words
    spacing: bool = False  # joined words split (scans), half-spaces made, a verb broken after می- made whole
    words: Words = ENGLISH

    def number(self, n: int) -> str:
        """A number the engine writes itself, in the book's digits."""
        return str(n).translate(TO_PERSIAN_DIGITS) if self.letters else str(n)


FARSI = Rules("fa", letters=True, repairs=True, spacing=True, words=Words("فهرست", "متن", "آغاز", "صفحهٔ"))
ARABIC = Rules("ar", words=Words("المحتويات", "النص", "البداية", "صفحة"))

TABLE = {"fas": FARSI, "ara": ARABIC}  # by Tesseract's language code, --lang's


def rules(lang: str) -> Rules:
    """The rules of --lang's first language (fas+ara: Farsi's)."""
    code = lang.split("+")[0]
    return TABLE.get(code) or Rules(code[:2])
