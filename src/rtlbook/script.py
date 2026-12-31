"""Is a book in the language it is read as, checked on a few pages before the rest is read.

A book read by its language's own reader (languages.py): by the letters read (Letters). With another reader it isn't
checked (NotChecked): the limits were measured on the languages' own."""

from __future__ import annotations

import random
import re
from dataclasses import dataclass, field

from rtlbook.languages import FARSI, Rules

TRIES = 6  # pages tried at most (blank pages and pictures give no answer)


def sample_pages(numbers: list[int], seed: str, tries: int = TRIES) -> list[int]:
    """Up to `tries` pages in random order, from the body of the book: the first and last tenth (cover, title page,
    index) are left out when there's enough left. The same seed (the book's hash) picks the same pages."""
    skip = len(numbers) // 10
    body = numbers[skip:len(numbers) - skip] or numbers
    return random.Random(seed).sample(body, min(tries, len(body)))


@dataclass(frozen=True)
class NotChecked:
    """No check made, or it failed: no answer, in Letters' fields."""

    expected = found = fits = None
    mismatch = False
    seen = {}

    def message(self) -> str:
        return "Language check skipped: this reader isn't the language's own."


LEAST = 2  # pages read at least: one page of an Arabic book can hold several foreign names
ENOUGH = 300  # letters read before anything is said; pages are added up to TRIES
OTHER = "Other"  # the script found when most letters read aren't Arabic script (which one it is, the reader can't tell)
ARABIC_SHARE = 0.5  # at least this share of the letters in Arabic script, else another alphabet
_ARABIC = re.compile("[\u0621-\u063a\u0641-\u064a\u067e\u0686\u0698\u06a9\u06af\u06cc]")
_LATIN = re.compile("[A-Za-z]")
SHORT = 5  # a line of fewer characters than this is a page number or a speck: not counted


@dataclass
class Letters:
    """What the pages read say about a book: its alphabet, and the letters that are its language's sign (languages.Sign). Its
    `found`, `expected`, `mismatch` and message() are NotChecked's too, for the same callers."""

    seen: dict[int, tuple[int, int, int]] = field(default_factory=dict)  # page → Arabic-script, Latin, the sign's letters
    expected: str = "Arabic"
    rules: Rules = FARSI  # the language's

    def add(self, number: int, lines: list[str]) -> None:
        text = "".join(t for t in lines if len(t.replace(" ", "")) >= SHORT)
        self.seen[number] = (len(_ARABIC.findall(text)), len(_LATIN.findall(text)),
                             sum(map(text.count, self.rules.sign.letters)))

    @property
    def _sums(self) -> tuple[int, int, int]:
        return tuple(sum(page[i] for page in self.seen.values()) for i in range(3))

    @property
    def enough(self) -> bool:
        return sum(self._sums[:2]) >= ENOUGH

    @property
    def found(self) -> str | None:
        """The script: "Arabic" (Farsi's and Arabic's), OTHER, or None when too little was read."""
        arabic, latin, _ = self._sums
        return None if not self.enough else "Arabic" if arabic >= ARABIC_SHARE * (arabic + latin) else OTHER

    @property
    def no_sign(self) -> bool:
        """Arabic script, but with too few of the language's sign."""
        arabic, _, sign = self._sums
        return self.found == "Arabic" and sign < self.rules.sign.share * arabic

    @property
    def fits(self) -> bool | None:
        """Is the book in the language expected? None: too little text. As Farsi, True for Urdu too, which has its letters."""
        return None if self.found is None else not self.mismatch

    @property
    def mismatch(self) -> bool:
        return self.found == OTHER or self.no_sign

    def message(self) -> str:
        name, sign, pages = self.rules.name, self.rules.sign, "pages " + ", ".join(map(str, sorted(self.seen)))
        if self.found is None:
            return f"Language: no clear answer, too little text ({pages})."
        if self.found == OTHER:
            return (f"Language: not {name}, another alphabet ({pages}). This book is probably in another language: OCR "
                    "would produce nonsense.")
        share = f"{self._sums[2] / self._sums[0]:.1%} of the letters are {sign.names}"
        if self.no_sign:
            return (f"Language: not {name}: only {share}, as in {sign.without} ({pages}). Read as {name}, expect many "
                    "misread letters.")
        return f"Language: {name}, or another with its letters ({share}; {pages})."


def check_letters(read, numbers: list[int], seed: str, rules: Rules = FARSI) -> Letters:
    """Sampled pages read until they hold ENOUGH letters. `read(numbers)` gives each page's lines of text."""
    result, pages = Letters(rules=rules), sample_pages(numbers, seed)
    todo, pages = pages[:LEAST], pages[LEAST:]
    while todo:
        for n, lines in zip(todo, read(todo)):
            result.add(n, lines)
        todo, pages = ([], []) if result.enough else (pages[:1], pages[1:])
    return result
