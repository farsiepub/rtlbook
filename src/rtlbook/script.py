"""Is a book in the language it is read as, checked on a few pages before the rest is read.

A Farsi book read by ParisaOCR: by the letters read (Letters). With another language or reader: Tesseract's orientation and script detection (OSD,
--psm 0) on a few pages picked at random from the body of the book. OSD looks at the shapes on the page, not at the
PDF's text layer, so it works on scans and on PDFs whose text layer is garbled (old Persian fonts often are). It
names the script (Arabic covers Persian, Arabic, Urdu...), not the language; its confidence number varies too much
to use, so only the name counts, by majority."""

from __future__ import annotations

import io
import random
import re
import subprocess
from collections import Counter
from dataclasses import dataclass, field

from PIL import Image

# The script each OCR language is written in, as OSD names it. Languages OSD can't tell apart (or not listed)
# skip the check.
LANG_SCRIPTS = {
    "fas": "Arabic", "ara": "Arabic", "urd": "Arabic", "pus": "Arabic", "snd": "Arabic", "uig": "Arabic",
    "heb": "Hebrew", "yid": "Hebrew",
}
SAMPLE = 3  # pages with an answer needed
TRIES = 6  # pages tried at most (blank pages and pictures give no answer)


def expected_script(lang: str) -> str | None:
    """The script of a Tesseract language list ("fas+ara"), or None when they differ or aren't known."""
    scripts = {LANG_SCRIPTS.get(code) for code in lang.split("+")}
    return scripts.pop() if len(scripts) == 1 else None


def sample_pages(numbers: list[int], seed: str, tries: int = TRIES) -> list[int]:
    """Up to `tries` pages in random order, from the body of the book: the first and last tenth (cover, title page,
    index) are left out when there's enough left. The same seed (the book's hash) picks the same pages."""
    skip = len(numbers) // 10
    body = numbers[skip:len(numbers) - skip] or numbers
    return random.Random(seed).sample(body, min(tries, len(body)))


def osd(image: Image.Image) -> str | None:
    """The script Tesseract sees on a page, or None (too little text: a blank page, a picture)."""
    buf = io.BytesIO()
    image.save(buf, "PNG", dpi=(300, 300))
    proc = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "0"], input=buf.getvalue(), capture_output=True)
    return parse_osd(proc.stdout.decode("utf-8", "replace")) if proc.returncode == 0 else None


def parse_osd(output: str) -> str | None:
    for line in output.splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "Script":
            return value.strip() or None
    return None


@dataclass
class ScriptCheck:
    expected: str | None  # from the OCR language; None: not checked
    seen: dict[int, str | None] = field(default_factory=dict)  # page number → script (None: no answer)

    @property
    def found(self) -> str | None:
        """The script most sampled pages show, or None without a majority of answers."""
        answers = [s for s in self.seen.values() if s]
        if not answers:
            return None
        script, n = Counter(answers).most_common(1)[0]
        return script if n > len(answers) / 2 else None

    @property
    def mismatch(self) -> bool:
        """The book is clearly in another script than the OCR language's."""
        return self.expected is not None and self.found is not None and self.found != self.expected

    @property
    def fits(self) -> bool | None:
        """Is the book in the language expected? False, or None: the right script can still be another language."""
        return False if self.mismatch else None

    def message(self) -> str:
        pages = ", ".join(f"{n}: {s or '-'}" for n, s in sorted(self.seen.items()))
        if self.expected is None:
            return "Script check skipped (no known script for this OCR language)."
        if self.found is None:
            return f"Script: no clear answer (pages {pages})."
        if self.mismatch:
            return (f"Script: {self.found}, but the OCR language expects {self.expected} (pages {pages}). "
                    "This book is probably in another language: OCR would produce nonsense.")
        return f"Script: {self.found} (pages {pages})."


def check(render, numbers: list[int], lang: str, seed: str) -> ScriptCheck:
    """OSD on sampled pages until SAMPLE have answered. `render(n)` gives page n as an image."""
    result = ScriptCheck(expected_script(lang))
    if result.expected is None:
        return result
    for n in sample_pages(numbers, seed):
        result.seen[n] = osd(render(n))
        answers = Counter(s for s in result.seen.values() if s)
        if answers.total() >= SAMPLE or max(answers.values(), default=0) > SAMPLE / 2:  # decided: stop early
            break
    return result


LEAST = 2  # pages read at least: one page of an Arabic book can hold several foreign names
ENOUGH = 300  # letters read before anything is said; pages are added up to TRIES
OTHER = "Other"  # the script found when most letters read aren't Arabic script (which one it is, the reader can't tell)
ARABIC_SHARE = 0.5  # at least this share of the letters in Arabic script, else another alphabet
FARSI_SHARE = 0.008  # پ چ ژ گ among the Arabic-script letters: 1.2% or more in Farsi, 0.54% at most in Arabic, which
                     # lacks them (Urdu and Pashto have them and pass; experiments/fa.md, "The script check")
_ARABIC = re.compile("[\u0621-\u063a\u0641-\u064a\u067e\u0686\u0698\u06a9\u06af\u06cc]")
_FARSI_ONLY = re.compile("[\u067e\u0686\u0698\u06af]")
_LATIN = re.compile("[A-Za-z]")
SHORT = 5  # a line of fewer characters than this is a page number or a speck: not counted


@dataclass
class Letters:
    """What the pages read say about a book expected to be Farsi: its alphabet, and the letters Arabic lacks. Its
    `found`, `expected`, `mismatch` and message() are ScriptCheck's, for the same callers."""

    seen: dict[int, tuple[int, int, int]] = field(default_factory=dict)  # page → Arabic-script, Latin, پ چ ژ گ letters
    expected: str = "Arabic"

    def add(self, number: int, lines: list[str]) -> None:
        text = "".join(t for t in lines if len(t.replace(" ", "")) >= SHORT)
        self.seen[number] = tuple(len(r.findall(text)) for r in (_ARABIC, _LATIN, _FARSI_ONLY))

    @property
    def _sums(self) -> tuple[int, int, int]:
        return tuple(sum(page[i] for page in self.seen.values()) for i in range(3))

    @property
    def enough(self) -> bool:
        return sum(self._sums[:2]) >= ENOUGH

    @property
    def found(self) -> str | None:
        """The script: "Arabic" (Farsi's too), OTHER, or None when too little was read."""
        arabic, latin, _ = self._sums
        return None if not self.enough else "Arabic" if arabic >= ARABIC_SHARE * (arabic + latin) else OTHER

    @property
    def not_farsi(self) -> bool:
        """Arabic script, but nearly without the letters only Farsi has."""
        arabic, _, farsi = self._sums
        return self.found == "Arabic" and farsi < FARSI_SHARE * arabic

    @property
    def fits(self) -> bool | None:
        """Is the book in Farsi, as expected? None: too little text. True for Urdu too, which has Farsi's letters."""
        return None if self.found is None else not self.mismatch

    @property
    def mismatch(self) -> bool:
        return self.found == OTHER or self.not_farsi

    def message(self) -> str:
        pages = "pages " + ", ".join(map(str, sorted(self.seen)))
        if self.found is None:
            return f"Language: no clear answer, too little text ({pages})."
        if self.found == OTHER:
            return (f"Language: not Farsi, another alphabet ({pages}). This book is probably in another language: OCR "
                    "would produce nonsense.")
        share = f"{self._sums[2] / self._sums[0]:.1%} of the letters are pe, che, zhe and gaf"
        if self.not_farsi:
            return (f"Language: not Farsi: only {share}, as in an Arabic book ({pages}). Read as Farsi, expect many "
                    "misread letters.")
        return f"Language: Farsi, or another with its letters ({share}; {pages})."


def check_letters(read, numbers: list[int], seed: str) -> Letters:
    """Sampled pages read until they hold ENOUGH letters. `read(numbers)` gives each page's lines of text."""
    result, pages = Letters(), sample_pages(numbers, seed)
    todo, pages = pages[:LEAST], pages[LEAST:]
    while todo:
        for n, lines in zip(todo, read(todo)):
            result.add(n, lines)
        todo, pages = ([], []) if result.enough else (pages[:1], pages[1:])
    return result
