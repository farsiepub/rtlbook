"""Draws the experiments' charts, experiments/charts/*.svg, from the figures below (each written only here), in the look of
bench/readers/fa/charts (rtlbook.releases.panels). Edit this, never the SVGs, then `make experiments`."""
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
    "PG-OCR Arabic v1": ("#6a4ce2", "#9887ef"),
    "Waraqa Turath H96": ("#8a6d00", "#a08018"),
}
TODAY = "Blue and bold: what the engine uses today."
FINDERS = ("Tesseract", "PP-OCRv5 mobile", "PP-OCRv6 small")
FARSI = ("ParisaOCR fa-0.1", "PG-OCR Persian")
MARGINS = ("Tesseract, today's", "v6, today's", "v6, wider, painted", "v6, wider")
ARABIC = ("Tesseract", "PP-OCRv5 Arabic", "PG-OCR Arabic v1", "Waraqa v1", "Waraqa Turath H96", "ParisaOCR fa-0.1")


def one(title, names, values, show="{:,}", top=None):
    return Panel(title, [("", list(zip(names, values)))], show, top)


def by_finder(title, *pairs):
    return Panel(title, [(f"{f}'s lines", [("ParisaOCR fa-0.1", a), ("ParisaOCR fa-0.2", b)]) for f, (a, b) in zip(FINDERS, pairs)])


CHARTS = {
    "fa-line-finders": lambda: panels("Line finders, Farsi", [
        one("Letters wrong, of 90,802 (lower is better)", FINDERS, (365, 352, 334)),
        one("Lines with a letter cut at the edge (lower is better)", FINDERS, (23, 51, 2)),
        one("Seconds a page to find lines (lower is better)", FINDERS, (0.17, 0.22, 0.33), "{:.2f}"),
    ], "Tesseract", COLOURS, ["Letters: Buried Alive 1963. Cut letters: three prose books. Seconds: 12 pages of four scanned books. "
                              + TODAY], columns=3, width=1120),
    "fa-margins": lambda: panels("Margins around a line, with PP-OCRv6 small's lines", [
        one("Letters wrong (lower is better)", MARGINS, (365, 334, 370, 370)),
        one("Words wrong (lower is better)", MARGINS, (2078, 2078, 2101, 2105)),
    ], MARGINS[0], {**COLOURS, **dict.fromkeys(MARGINS[1:], COLOURS["PP-OCRv6 small"])},
        ["Buried Alive 1963, of 90,802 letters and 23,626 words. " + TODAY], label=142),
    "fa-parisaocr-02": lambda: panels("ParisaOCR fa-0.2 against fa-0.1, with each finder's lines", [
        by_finder("Words wrong (lower is better)", (2078, 2171), (2074, 2151), (2078, 2102)),
        by_finder("Words joined (lower is better)", (62, 117), (63, 104), (61, 82)),
    ], "ParisaOCR fa-0.1", COLOURS, ["Buried Alive 1963, of 23,626 words. " + TODAY]),
    "fa-pg-ocr-persian": lambda: panels("PG-OCR Persian v1 against ParisaOCR fa-0.1, through the engine", [
        one("Letters wrong (lower is better)", FARSI, (365, 391)),
        one("Words wrong (lower is better)", FARSI, (2078, 2133)),
        one("Word gaps wrong (lower is better)", FARSI, (1097, 1128)),
    ], "ParisaOCR fa-0.1", COLOURS, ["Buried Alive 1963, of 90,802 letters and 23,626 words; PG-OCR's confidence matched to fa-0.1's on this "
                                     "same book. " + TODAY], columns=3, label=122, width=1040),
    "ar-readers": lambda: panels("Line readers, Arabic: words wrong by book, and speed", [
        *(one(f"{book}: words wrong, % (lower is better)", ARABIC, values, "{:.1f}", 70) for book, values in (
            ("Gibran 1908, scan", (46.3, 41.5, 17.9, 22.9, 19.7, 64.1)),
            ("Zaydan 1923, scan", (44.1, 43.3, 17.7, 20.3, 19.9, 68.4)),
            ("Taha Hussein 1926, scan", (34.5, 29.9, 9.6, 13.2, 13.1, 54.9)),
            ("al-Jahiz 2021, exported", (17.8, 16.8, 4.6, 4.5, 4.7, 46.9)),
            ("Constitution 1996, exported", (0.8, 1.1, 0.1, 1.8, 0.8, 49.6)))),
        one("Seconds a page to read, 1 thread (lower is better)", ARABIC, (1.35, 1.71, 5.27, 2.55, 8.09, 5.76), "{:.2f}"),
    ], "Tesseract", COLOURS, ["The five books share one scale. Blue and bold: what the engine starts with in Arabic. Grey: a Farsi model."],
        label=142, width=940),
}

if __name__ == "__main__":
    for name, draw in CHARTS.items():
        (Path(__file__).parent / f"{name}.svg").write_text(draw(), "utf-8")
