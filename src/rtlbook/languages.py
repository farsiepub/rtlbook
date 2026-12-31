"""What a book's language turns on, in one table. `convert` settles the language once, after inspecting the PDF
(conversion.run), reads the book with the language's own readers (pipeline.reader_for) and hands its Rules to every step
after the reading: a step asks what to do, never which language it is. A language not in the table isn't supported: it
is refused (NotSupported) unless the person names a reader, and then has every such step off. Not here: steps that go
by the page itself, for any language (paragraphs by their indent, large type, running heads, mirrored parentheses), and a reader's own habits, its adapter's.
"""

from __future__ import annotations

from dataclasses import dataclass

from rtlbook.chars import TO_PERSIAN_DIGITS

PAGE = "page"  # the reader setting for whole pages read in Tesseract's one call


@dataclass(frozen=True)
class Words:
    """The words the engine writes into an EPUB itself."""

    contents: str  # the navigation page's title
    text: str  # the landmark where the text starts
    start: str  # the section before the first heading
    page: str  # a section of a book without headings, by the page it starts on


@dataclass(frozen=True)
class Sign:
    """Letters that tell a language from the others in its script (script.Letters): a book in it has at least this share
    of them among its Arabic-script letters, as its own readers read it."""

    letters: str
    names: str  # in English, for messages
    share: float
    without: str  # a book with fewer, for messages


ENGLISH = Words("Contents", "Text", "Beginning", "Page")


@dataclass(frozen=True)
class Rules:
    epub: str  # the EPUB's language code
    name: str = ""  # in English, for messages
    scan_reader: str | None = None  # what reads a scan with --reader auto: a line reader (readers.READERS) or PAGE
    exported_reader: str | None = None  # the same for an exported PDF
    sign: Sign | None = None  # what the language check goes by
    letters: bool = False  # letters and digits in the language's one form: ی ک for ي ك, no tatweel, ۰-۹
    repairs: bool = False  # OCR's misreads that are real text elsewhere: ء » or , for ،, ه for ۵, ا for ۱, a chapter's words
    spacing: bool = False  # joined words split (scans), half-spaces made, a verb broken after می- made whole
    words: Words = ENGLISH

    def number(self, n: int) -> str:
        """A number the engine writes itself, in the book's digits."""
        return str(n).translate(TO_PERSIAN_DIGITS) if self.letters else str(n)


# ParisaOCR on old print: a tenth of Tesseract's letters wrong, five times slower; 0.2 on exported PDFs: a third, as fast
FARSI = Rules("fa", "Farsi", scan_reader="parisaocr", exported_reader="parisaocr-02",
              # 1.2% or more in Farsi, 0.54% at most in Arabic, which lacks them (Urdu and Pashto have them and pass;
              # experiments/fa.md, "The script check")
              sign=Sign("پچژگ", "pe, che, zhe and gaf", 0.008, "an Arabic book"),
              letters=True, repairs=True, spacing=True, words=Words("فهرست", "متن", "آغاز", "صفحهٔ"))
# PG-OCR Arabic on 91 pages: the fewest words wrong of five readers (experiments/ar.md)
ARABIC = Rules("ar", "Arabic", scan_reader="pgocr-ar", exported_reader="pgocr-ar",
              # 1.27% or more in seven Arabic books, 0.53% at most in 19 Farsi ones (experiments/ar.md, "The language check")
              sign=Sign("ة", "teh marbuta", 0.008, "a Farsi book"),
               words=Words("المحتويات", "النص", "البداية", "صفحة"))

TABLE = {"fas": FARSI, "ara": ARABIC}  # by Tesseract's language code, --lang's


class NotSupported(ValueError):
    """--lang's first language isn't in the table, and no reader was named for it."""


def supported(lang: str) -> bool:
    return lang.split("+")[0] in TABLE


def not_supported(lang: str) -> str:
    known = ", ".join(f"{r.name} ({code})" for code, r in TABLE.items())
    return f"--lang {lang}: this language isn't supported. Supported: {known}."


def require(lang: str) -> Rules:
    """The rules of a language in the table; NotSupported for any other."""
    if not supported(lang):
        raise NotSupported(not_supported(lang))
    return rules(lang)


def named(epub: str) -> tuple[str, Rules]:
    """A language of the table by its EPUB code (fa, ar), as bench/'s folders name it: --lang's code and its rules."""
    return next((code, r) for code, r in TABLE.items() if r.epub == epub)


def rules(lang: str) -> Rules:
    """The rules of --lang's first language (fas+ara: Farsi's); one not in the table has every step off."""
    code = lang.split("+")[0]
    return TABLE.get(code) or Rules(code[:2])
