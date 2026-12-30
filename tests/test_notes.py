from PIL import Image, ImageDraw

from rtlbook.model import Line, Page
from rtlbook.notes import find_notes
from rtlbook.preprocess import erase, horizontal_rules


def test_a_printed_rule_is_found_and_a_line_of_text_is_not():
    img = Image.new("L", (2000, 1000), 255)
    draw = ImageDraw.Draw(img)
    draw.rectangle((400, 300, 1300, 303), fill=0)  # a rule, with a break in it (worn type)
    draw.rectangle((700, 300, 705, 303), fill=255)
    for x in range(300, 1700, 60):  # "text": joined letters on a baseline, bodies above it, little gaps
        draw.rectangle((x, 560, x + 55, 600), fill=0)
        draw.rectangle((x, 596, x + 56, 600), fill=0)
    assert horizontal_rules(img) == [(400, 300, 1301, 304)]
    assert horizontal_rules(erase(img, horizontal_rules(img))) == []


def _page(n, lines, rules=()):
    return Page(n, "ocr", width=1000, height=1400, lines=lines, rules=list(rules))


def _text(y, text="متن کتاب در این سطر ادامه دارد و جمله تمام نمی شود", h=50):
    return Line(text, (100, y, 900, y + h), 90.0)


def test_the_notes_under_a_rule_leave_the_text():
    body = [_text(200 + 70 * i) for i in range(12)]
    notes = [Line("۱ - نسخه دیگر . ۲ - کلمه دیگر .", (300, 1120, 900, 1160), 80.0),
             Line("مانند آن . ۳ - س : کلمه .", (500, 1175, 900, 1215), 80.0)]
    plain = [_page(n, [_text(200 + 70 * i) for i in range(14)]) for n in (2, 3)]
    pages = [_page(1, body + notes, rules=[(300, 1100, 900, 1104)])] + plain
    assert find_notes(pages) == 1
    assert pages[0].notes == notes and pages[0].lines == body
    assert all(not p.notes for p in plain)


def test_two_signs_of_three():
    def page(last, rules=()):
        return [_page(1, [_text(200 + 70 * i) for i in range(12)] + [last], rules)] + \
            [_page(n, [_text(200 + 70 * i) for i in range(13)]) for n in (2, 3)]

    numbered, small = "۱ - نسخه دیگر .", 38
    pages = page(_text(1120, numbered, h=small))  # no rule: smaller type, and numbered
    assert find_notes(pages) == 1
    pages = page(_text(1120, numbered), rules=[(300, 1100, 900, 1104)])  # a rule, numbered, the text's own size
    assert find_notes(pages) == 1
    pages = page(_text(1120, "پایان فصل"), rules=[(300, 1100, 900, 1104)])  # a rule alone: a section's end
    assert find_notes(pages) == 0
    pages = page(_text(1120, numbered))  # a numbered line alone: a list in the text
    assert find_notes(pages) == 0


def test_notes_without_a_rule_are_known_by_their_spacing_when_their_boxes_are_as_high_as_the_texts():
    def page(step, first="۱ - نسخه دیگر .", top=1000):
        texts = (first, "۲ - کلمه دیگر", "که در نسخه نیست .", "مانند آن .")
        foot = [_text(top + step * i, t) for i, t in enumerate(texts)]
        return [_page(1, [_text(200 + 70 * i) for i in range(11)] + foot)] + \
            [_page(n, [_text(200 + 70 * i) for i in range(13)]) for n in (2, 3)]

    pages = page(52)  # a detector's grown boxes: small type as high as the text, set closer
    assert find_notes(pages) == 1
    assert len(pages[0].notes) == 4 and len(pages[0].lines) == 11
    assert find_notes(page(70, top=970)) == 0  # the text's own spacing: a list in the text
    pages = page(52, first="یک سطر دیگر")
    assert find_notes(pages) == 1 and len(pages[0].notes) == 3  # from its first numbered line on


def test_a_page_all_in_small_type_is_a_list_and_no_note():
    def pages(*above):
        small = [_text(330 + 45 * i, f"{'۱۲۳۴۵۶۷۸۹'[i % 9]} - نام یک کتاب و نویسنده آن", h=36) for i in range(18)]
        return [_page(1, [*above, *small])] + [_page(n, [_text(200 + 70 * i) for i in range(13)]) for n in (2, 3)]

    assert find_notes(pages()) == 0
    assert find_notes(pages(_text(40, "فهرست کتابها"))) == 0  # its running head, in the text's size
    assert find_notes(pages(_text(180), _text(250))) == 1  # under the page's text they are notes


def test_one_note_under_a_rule_is_known_by_its_narrow_letters():
    def page(last, x1=900, rules=((300, 1100, 900, 1104),)):  # as high as the text, no dash read after its number
        foot = [Line(last, (300, 1120, x1, 1170), 90.0)]
        return [_page(1, [_text(200 + 70 * i) for i in range(12)] + foot, rules)] + \
            [_page(n, [_text(200 + 70 * i) for i in range(13)]) for n in (2, 3)]

    text = "۱ کلمه ای دیگر در نسخه خطی آمده است و این جا نیست"  # about as many letters as a line of the text, 800 wide
    pages = page(text, x1=880)
    assert find_notes(pages) == 1 and [ln.text for ln in pages[0].notes] == [text]
    assert find_notes(page(text, x1=880, rules=())) == 0  # narrow letters alone: one sign
    assert find_notes(page(text, x1=1090)) == 0  # under a rule in the text's own type: its last line
    assert find_notes(page("۱۲", x1=330)) == 0  # a page number under a rule
    assert find_notes(page("یک سطر کوتاه", x1=400)) == 0  # too few letters to tell


def test_a_short_note_under_a_rule_needs_no_dash_after_its_number():
    text = "۲۰ سال پیش در این شهر خانه ای بود که کسی در آن نبود"

    def found(*foot, body=12, rule=1100):  # each line of the foot: its text and its width, in the text's own type
        foot = [Line(t, (900 - w, rule + 20 + 70 * i, 900, rule + 70 + 70 * i), 90.0) for i, (t, w) in enumerate(foot)]
        pages = [_page(1, [_text(200 + 70 * i) for i in range(body)] + foot, [(300, rule, 900, rule + 4)])] + \
            [_page(n, [_text(200 + 70 * i) for i in range(13)]) for n in (2, 3)]
        find_notes(pages)
        return len(pages[0].notes)

    assert found(("۲ همان کتاب", 170)) == 1
    assert found(("۲. همان کتاب", 170), ("۳) کلمه", 120)) == 2
    assert found(("۱۲", 40)) == found(("۱۲ .", 50)) == 0  # a page number
    assert found(("همان کتاب", 150)) == 0  # no number
    assert found((text, 800)) == 0  # the text's last line under a table's rule
    assert found((text, 800), *[("متن کتاب در این سطر ادامه دارد", 800)] * 5, body=6, rule=680) == 0  # a chapter's text
    assert found(*[(f"{n}. کلمه", 170) for n in "۱۲۳۴۵"], body=8, rule=800) == 0  # a list


def test_a_footer_under_a_rule_with_its_page_number_is_no_note():
    pages = [_page(n, [_text(200 + 70 * i) for i in range(13)] + [Line(f"{n} نام کتاب", (700, 1330, 900, 1375), 90.0)],
                   [(100, 1310, 900, 1314)]) for n in range(11, 18)]
    assert find_notes(pages) == 0


def test_a_block_split_into_its_notes():
    from rtlbook.notes import split_notes

    def split(*texts):
        return [(n.number, n.text) for n in split_notes([Line(t, (0, 0, 1, 1), 80.0) for t in texts])]

    # several to a line, one stuck to the word before, one over two lines, a number in a note's own text
    assert split("۱ - نسخه دیگر و۲ - کلمه . ۳ - باب ۲ از کتاب", "آمده است . ۴ - س : کلمه .") == [
        (1, "نسخه دیگر و"), (2, "کلمه ."), (3, "باب ۲ از کتاب آمده است ."), (4, "س : کلمه .")]
    # OCR's misreadings: ۱ with its dash lost, ه for ۵, ۲ again for ۳, ۰ for a dash
    assert [n for n, _ in split("۱ کلمه . ۲ - دیگر . ۲ - سوم . ۴ - چهارم . ه - پنجم . ۶ ۰ ششم .")] == [1, 2, 3, 4, 5, 6]
    # the end of a note from the page before, before the first number
    assert split("ادامه از پیش . ۱ - کلمه .") == [(None, "ادامه از پیش ."), (1, "کلمه .")]
    # a number printed (or read) twice, with a gap before it: the first is the missing one
    assert [n for n, _ in split("۱ - یک . ۲ - دو . ۴ - چهار . ۴ - پنج . ۶ - شش . ۸ - هشت .")] == [1, 2, 3, 4, 6, 8]


def test_note_marks_in_the_text():
    from rtlbook.notes import NOTEREF, mark_refs

    head = Line("- ۲۸ - باب اول ۳", (300, 100, 700, 140), 80.0)  # a running head with its page number
    lines = [head, _text(200, "بهر یک از سایر بندگان ۱حواشی خدمتی متعین۲ است"),
             _text(270, "که در سال ۹ آمد و هندوستان ۳ در فضایل"), _text(340, "۴ آغاز سطر")]
    notes = [Line("۱ - بندگان و . ۲ - معین . ۳ - هند . ۴ - آغاز .", (300, 1120, 900, 1160), 80.0)]
    page = _page(1, lines, rules=[(300, 1100, 900, 1104)])
    page.notes = notes
    book = mark_refs([page])
    ref = lambda n: chr(NOTEREF + n - 1)
    assert [b.number for b in book] == [1, 2, 3, 4] and all(b.referenced for b in book)
    assert page.lines[0] is head  # its ۳ is no mark
    assert page.lines[1].text == f"بهر یک از سایر بندگان{ref(1)} حواشی خدمتی متعین{ref(2)} است"
    assert page.lines[2].text == f"که در سال ۹ آمد و هندوستان{ref(3)} در فضایل"  # no note ۹: a real number
    assert page.lines[3].text == f"{ref(4)}آغاز سطر"


def test_a_footer_repeated_on_every_page_is_no_note():
    """A download site's address stamped at the foot of a scan's pages, read by a reader that reads Latin: neither a
    note itself nor, with a rule above the text's last line, a sign that makes notes of that line."""
    footer = lambda: Line("PDF.example.org", (420, 1330, 580, 1355), 85.0)
    ruled = _page(1, [_text(200 + 70 * i) for i in range(12)] + [_text(1150), footer()], rules=[(300, 1100, 700, 1104)])
    body = [_text(200 + 70 * i) for i in range(12)]
    notes = [Line("۱ - نسخه دیگر . ۲ - کلمه دیگر .", (300, 1220, 900, 1260), 80.0)]
    noted = _page(2, body + notes + [footer()], rules=[(300, 1200, 900, 1204)])
    plain = [_page(n, [_text(200 + 70 * i) for i in range(14)] + [footer()]) for n in range(3, 8)]
    assert find_notes([ruled, noted] + plain) == 1
    assert not ruled.notes and len(ruled.lines) == 14
    assert noted.notes == notes and noted.lines[-1].text == "PDF.example.org"


def test_a_short_note_repeated_on_page_after_page_stays_a_note():
    pages = []
    for n in range(1, 6):
        note = Line("۱ - همان .", (600, 1220, 900, 1260), 80.0)
        pages.append(_page(n, [_text(200 + 70 * i) for i in range(12)] + [note], rules=[(300, 1200, 900, 1204)]))
    assert find_notes(pages) == 5
    assert all(len(p.notes) == 1 for p in pages)
