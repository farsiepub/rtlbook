"""A stamp or a bit of a drawing found as a line (layout._stamp): known by its shape, not by what it says."""

from rtlbook.layout import drop_slivers
from rtlbook.model import Line, Page

STAMP = (900, 1500, 1060, 1660)  # 160 by 160, over lines 80 high


def dropped(text="شگ", box=STAMP, conf=0.0, *more):
    body = [Line("روز بعد همه با هم به باغ رفتند و", (300, 300 + k * 110, 1700, 380 + k * 110), 95.0) for k in range(8)]
    page = Page(1, "ocr", 2000, 3000, [*body, Line(text, box, conf), *more])
    return drop_slivers([page])


def test_a_stamp_is_dropped():
    assert dropped() == 1


def test_what_stays():
    assert dropped(conf=70.0) == 0  # a short word in large type, read well
    assert dropped("۵") == 0  # a chapter's large number
    assert dropped(box=(700, 1500, 1260, 1660)) == 0  # long, as a line of text is
    assert dropped("شگ", STAMP, 0.0, Line("باغ سیب", (1200, 1540, 1700, 1620), 95.0)) == 0  # in a row of text
