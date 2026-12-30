"""PP-OCRv6 small as the line finder (ppocr.py): its place in the finder slot, its own limits, and its boxes made rows."""
import pytest
from PIL import Image, ImageDraw, ImageFont

from rtlbook import finders, ocr, pipeline, ppocr


def test_it_is_the_default_and_tesseract_can_be_chosen():
    scan = pipeline.OcrSettings(reader="parisaocr")
    assert scan.finder == "ppocrv6-small" and set(finders.FINDERS) == {"ppocrv6-small", "tesseract"}
    assert pipeline.describe(scan)["lines_found_by"] == ppocr.NAME
    chosen = pipeline.OcrSettings(reader="parisaocr", finder="tesseract")
    assert pipeline.describe(chosen)["lines_found_by"].startswith("tesseract")
    assert pipeline.cache_key(scan) != pipeline.cache_key(chosen)  # a page one found isn't the other's


def test_it_names_itself_without_its_model(monkeypatch):
    monkeypatch.setattr(ppocr, "Detector", lambda: pytest.fail("the model was loaded"))
    assert finders.describe("ppocrv6-small", "fas") == finders.describe("ppocrv6-small", "ara") == ppocr.NAME


def test_a_whole_page_read_by_tesseract_has_no_finder():
    page = pipeline.OcrSettings(reader=pipeline.PAGE)
    assert pipeline.describe(page)["lines_found_by"].startswith("tesseract") and "finder" not in pipeline.cache_key(page)


def test_each_finder_has_its_own_limits(monkeypatch):
    """A title in very large type, 494 pixels high as a detector's grown box: a line by its finder's limits, a picture by
    Tesseract's; a drawing over most of the page is a picture by both."""
    class Same:
        name = "same"

        def __init__(self, limits):
            self.limits = limits

        def find(self, image, rule, gray=None):
            return [finders.FoundLine((500, 100, 1600, 594)), finders.FoundLine((300, 700, 1900, 2700))]

    class Reader:
        def read(self, image):
            return "x", 90.0

    page = Image.new("L", (2200, 3300), 255)
    monkeypatch.setattr(pipeline, "_READERS", {"r": Reader()})
    monkeypatch.setattr(pipeline, "_FINDERS", {"v6": Same(ppocr.Finder.limits), "t": Same(finders.Tesseract.limits)})
    boxes = lambda f: [ln.bbox for ln in pipeline.read_lines(page, page, {"reader": "r", "finder": f, "dpi": 300})]
    assert boxes("v6") == [(500, 100, 1600, 594)] and boxes("t") == []


def test_a_line_beside_a_picture_stays_a_line():
    """A watermark's box over half the page, or one low enough to be a line by the finder's limits, takes no line of text
    into its row; a title in very large type found in two pieces is still one row."""
    box = lambda x0, y0, x1, y1: [ocr.Word("", x0, x1, y0, y1, 0.0)]
    text = [box(300, 400 + 140 * k, 2100, 490 + 140 * k) for k in range(12)]
    short = box(1700, 1000, 2100, 1090)  # beside the picture, at its middle
    for picture in (box(200, 500, 1600, 1600), box(200, 700, 1600, 1400)):
        found = ppocr.rows([*text[:3], *text[9:], short, picture])
        assert short in found and picture in found and len(found) == 8
    title = [box(1200, 2300, 2000, 2790), box(300, 2320, 1100, 2800)]
    assert ppocr.rows(text + title)[-1] == title[0] + title[1]


def test_an_empty_page_has_no_lines():
    page = Image.new("L", (2480, 3508), 255)
    assert finders.get("ppocrv6-small").find(page, None, page) == []


def test_printed_lines_are_found_top_to_bottom():
    page = Image.new("L", (2480, 3508), 255)
    draw, font = ImageDraw.Draw(page), ImageFont.truetype("/opt/fonts/Parastoo.ttf", 60)
    for y in (900, 1100, 1300):
        draw.text((600, y), "\u06a9\u062a\u0627\u0628 \u0631\u0648\u06cc \u0645\u06cc\u0632 \u0627\u0633\u062a " * 3, font=font, fill=0)
    tops = [ln.box[1] for ln in finders.get("ppocrv6-small").find(page, None, page)]
    assert len(tops) == 3 and tops == sorted(tops)


def test_the_size_it_sees_a_page_at():
    assert ppocr.size(2200, 3300) == (640, 960)  # its long side 960
    assert ppocr.size(2000, 20)[1] == 32  # a thin strip still has a row to see


def piece(x0, y0, x1, y1):
    return [ocr.Word("", x0, x1, y0, y1, 0.0)]


def test_boxes_side_by_side_are_one_row_right_to_left():
    [row] = ppocr.rows([piece(100, 200, 900, 260), piece(1000, 205, 1800, 262)])
    assert [w.x0 for w in row] == [1000, 100]


def test_lines_of_a_tilted_page_stay_apart():
    # two whole lines, tilted: each box is twice a line's height and holds the other's middle
    found = ppocr.rows([piece(100, 200, 1800, 330), piece(100, 260, 1800, 390)])
    assert [finders._box(r) for r in found] == [(100, 200, 1800, 330), (100, 260, 1800, 390)]


def couplets(rows=6, gap=80, words=1):
    """A binarized page of couplets: halves of ink 60 pixels high, `gap` apart; grown boxes would be 90 high."""
    im = Image.new("L", (1200, 100 * rows + 100), 255)
    for k in range(rows):
        for x in (100, 600 + gap):
            ImageDraw.Draw(im).rectangle((x, 100 * k + 60, x + 499, 100 * k + 119), fill=0)
    return im


def test_couplet_halves_are_split_by_their_ink_not_by_grown_boxes():
    halves = [[ocr.Word("", x - 15, x + 515, 100 * k + 45, 100 * k + 135, 0.0) for x in (680, 100)] for k in range(6)]
    assert len(finders.columns(halves)) == 6  # 50 pixels between boxes 90 high: no column gap by the boxes
    split = ppocr.split_rows(halves, couplets())
    assert len(split) == 12 and finders._box(split[0]) == (665, 45, 1195, 135)  # the detector's own box, kept


def test_one_box_over_both_halves_is_cut_at_the_gap():
    wide = [[ocr.Word("", 85, 1195, 100 * k + 45, 100 * k + 135, 0.0)] for k in range(6)]
    split = ppocr.split_rows(wide, couplets())
    assert [finders._box(r) for r in split[:2]] == [(680, 45, 1195, 135), (85, 45, 600, 135)]


def test_prose_is_not_split():
    im = Image.new("L", (1200, 700), 255)
    for k in range(6):
        for x in range(100, 1100, 120):  # words 95 wide, 25 apart
            ImageDraw.Draw(im).rectangle((x, 100 * k + 60, x + 94, 100 * k + 119), fill=0)
    lines = [[ocr.Word("", 85, 1175, 100 * k + 45, 100 * k + 135, 0.0)] for k in range(6)]
    assert ppocr.split_rows(lines, im) == lines


def test_a_neighbours_tail_doesnt_make_a_line_higher():
    im = couplets(gap=70)
    for k in range(6):  # a tail from the line above, hanging into each grown box beside the gap
        ImageDraw.Draw(im).rectangle((300, 100 * k + 22, 305, 100 * k + 50), fill=0)
    halves = [[ocr.Word("", 85, 1185, 100 * k + 40, 100 * k + 135, 0.0)] for k in range(6)]
    assert len(ppocr.split_rows(halves, im)) == 12


def test_a_few_rows_in_line_split_the_others_there():
    im = Image.new("L", (1200, 1700), 255)
    rows = []
    for k in range(16):  # 3 couplets with a wide gap, 1 with a narrower one in the same place, 12 lines of prose
        gap = 80 if k < 3 else 40 if k == 3 else 0
        for x in range(100, 1100, 125) if not gap else (100, 600 + gap):
            ImageDraw.Draw(im).rectangle((x, 100 * k + 60, x + (105 if not gap else 499), 100 * k + 119), fill=0)
        rows.append([ocr.Word("", 85, 1195, 100 * k + 45, 100 * k + 135, 0.0)])
    assert len(ppocr.split_rows(rows, im)) == 20  # 3 of 16 rows line up, under a fifth: all four split, no prose
