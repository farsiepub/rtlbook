"""experiments/charts/*.svg: small bar charts side by side, drawn by charts.py from the figures in it."""

import runpy
from pathlib import Path

import pytest

from rtlbook import releases

CHARTS = Path(__file__).parents[1] / "experiments" / "charts"


def test_panels_have_their_own_scale_from_zero_and_every_bar_its_name_and_value():
    svg = releases.panels("Title", [releases.Panel("A (lower is better)", [("", [("old", 100), ("new", 50)])]),
                                    releases.Panel("B", [("book", [("old", 1), ("new", 2), ("other", 1)])], "{:.1f}")],
                          "old", {"new": ("#123456", "#654321")}, ["Caption"])
    bars = [float(x.split('"')[0]) for x in svg.split(' width="')[2:]]
    assert bars[0] == 2 * bars[1] and bars[3] == bars[0] == 2 * bars[2]  # each panel's longest bar is as long
    assert svg.count(">old<") == 2 and svg.count(">new<") == 2 and ">100<" in svg and ">2.0<" in svg
    assert svg.count(releases.DEFAULT_BAR) == 2 and svg.count('class="c0"') == 2 and releases.OTHER_BAR in svg
    assert "#123456" in svg and "#654321" in svg.split("prefers-color-scheme: dark")[1]


@pytest.mark.skipif(not CHARTS.is_dir(), reason="experiments/ isn't in the image")
def test_the_charts_are_what_their_script_draws():
    drawn = {f"{name}.svg": draw() for name, draw in runpy.run_path(str(CHARTS / "charts.py"))["CHARTS"].items()}
    assert {f.name for f in CHARTS.glob("*.svg")} == set(drawn)
    for name, svg in drawn.items():
        assert (CHARTS / name).read_text("utf-8") == svg, f"{name}: make experiments"
