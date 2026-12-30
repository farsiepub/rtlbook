"""Draws the experiments' charts, experiments/charts/*.svg, from the figures below (each written only here), in the look of
bench/readers/charts (rtlbook.releases.panels). Edit this, never the SVGs, then `make experiments`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "src"))
from rtlbook.releases import Panel, panels  # noqa: E402

COLOURS = {  # a model's colour in every chart, light and dark mode; the one in use for the job is the engine's blue
    "PP-OCRv5 mobile": ("#00b894", "#00a888"),
    "PP-OCRv6 small": ("#f47230", "#e76624"),
    "ParisaOCR fa-0.2": ("#f2a600", "#d28e05"),
    "PP-OCRv5 Arabic": ("#008a17", "#0aac23"),
    "Waraqa v1": ("#ee7fac", "#e24d8b"),
    "PG-OCR Persian": ("#ec4647", "#eb6263"),
}
TODAY = "Blue and bold: what the engine uses today."
FINDERS = ("Tesseract", "PP-OCRv5 mobile", "PP-OCRv6 small")
FARSI = ("ParisaOCR fa-0.1", "PG-OCR Persian")
MARGINS = ("Tesseract, today's", "v6, today's", "v6, wider, painted", "v6, wider")
ARABIC = ("Tesseract", "PP-OCRv5 Arabic", "Waraqa v1", "ParisaOCR fa-0.1")


def one(title, names, values, show="{:,}", top=None):
    return Panel(title, [("", list(zip(names, values)))], show, top)


def by_finder(title, *pairs):
    return Panel(title, [(f"{f}'s lines", [("ParisaOCR fa-0.1", a), ("ParisaOCR fa-0.2", b)]) for f, (a, b) in zip(FINDERS, pairs)])


CHARTS = {
    "fa-line-finders": lambda: panels("Line finders, Farsi", [
        one("Letters wrong, of 90,802 (lower is better)", FINDERS, (365, 352, 334)),
        one("Lines with a letter cut at the edge (lower is better)", FINDERS, (23, 51, 2)),
        one("Note marks right, of 30 (higher is better)", FINDERS, (26, 23, 23), top=30),
        one("Seconds a page to find lines (lower is better)", FINDERS, (0.17, 0.22, 0.33), "{:.2f}"),
    ], "Tesseract", COLOURS, ["Letters: Buried Alive 1963. Cut letters: three prose books. Note marks: Golestan's five marked pages. "
                              + TODAY]),
    "fa-margins": lambda: panels("Margins around a line, with PP-OCRv6 small's lines", [
        one("Letters wrong (lower is better)", MARGINS, (365, 334, 370, 370)),
        one("Words wrong (lower is better)", MARGINS, (2078, 2078, 2101, 2105)),
        one("Note marks right, of 30 (higher is better)", MARGINS, (26, 23, 20, 20), top=30),
    ], MARGINS[0], {**COLOURS, **dict.fromkeys(MARGINS[1:], COLOURS["PP-OCRv6 small"])},
        ["Letters and words: Buried Alive 1963, of 90,802 and 23,626. Note marks: Golestan's five marked pages. " + TODAY],
        columns=3, label=142, width=1080),
    "fa-parisaocr-02": lambda: panels("ParisaOCR fa-0.2 against fa-0.1, with each finder's lines", [
        by_finder("Words wrong (lower is better)", (2078, 2171), (2074, 2151), (2078, 2102)),
        by_finder("Words joined (lower is better)", (62, 117), (63, 104), (61, 82)),
        by_finder("Notes linked (higher is better)", (157, 177), (165, 172), (156, 168)),
    ], "ParisaOCR fa-0.1", COLOURS, ["Words: Buried Alive 1963, of 23,626. Notes: Golestan 1937, pages 30–60. " + TODAY], columns=3, label=122, width=1040),
    "fa-pg-ocr-persian": lambda: panels("PG-OCR Persian v1 against ParisaOCR fa-0.1, through the engine", [
        one("Letters wrong (lower is better)", FARSI, (365, 391)),
        one("Words wrong (lower is better)", FARSI, (2078, 2133)),
        one("Word gaps wrong (lower is better)", FARSI, (1097, 1128)),
    ], "ParisaOCR fa-0.1", COLOURS, ["Buried Alive 1963, of 90,802 letters and 23,626 words; PG-OCR's confidence matched to fa-0.1's on this "
                                     "same book. " + TODAY], columns=3, label=122, width=1040),
    "ar-readers": lambda: panels("Words wrong, %, Arabic (lower is better)", [
        one(book, ARABIC, values, "{:.1f}", 70) for book, values in (
            ("Gibran 1908, scan", (46.3, 41.5, 22.9, 64.1)),
            ("Zaydan 1923, scan", (44.1, 43.3, 20.3, 68.4)),
            ("Taha Hussein 1926, scan", (34.5, 29.9, 13.2, 54.9)),
            ("al-Jahiz, Hindawi 2021, exported", (17.8, 16.8, 4.5, 46.9)),
            ("Morocco's constitution 1996, exported", (0.8, 1.1, 1.8, 49.6)))
    ], "Tesseract", COLOURS, ["One scale for all five. Blue and bold: what the engine starts with in Arabic. Grey: a Farsi model."]),
}

if __name__ == "__main__":
    for name, draw in CHARTS.items():
        (Path(__file__).parent / f"{name}.svg").write_text(draw(), "utf-8")
