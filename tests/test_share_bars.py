# Copyright (c) 2025-2026 Sunet.
# Contributor: Kristofer Hallin
#
# This file is part of Sunet Scribe.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""The bars for shares of a whole (utils/bar_chart.py, share_bars())."""

import re

import pytest

from utils.bar_chart import SHARE_BAR_STYLES, share_bars


def widths(markup):
    return [float(w) for w in re.findall(r'class="share-bar-fill" style="width: ([\d.]+)%"', markup)]


def labels(markup):
    return re.findall(r'class="share-bar-label">(.*?)</span>', markup)


def values(markup):
    return re.findall(r'class="share-bar-value">(.*?)</span>', markup)


class TestTheRows:
    def test_a_row_for_each_item_in_the_order_given(self):
        out = share_bars([("B", 0.6, "60"), ("A", 0.4, "40")])

        assert labels(out) == ["B", "A"]
        assert values(out) == ["60", "40"]
        assert out.count('class="share-bar-row"') == 2

    def test_nothing_gives_an_empty_chart_not_an_error(self):
        out = share_bars([])

        assert out == '<div class="share-bars"></div>'

    def test_accepts_any_iterable(self):
        out = share_bars(item for item in [("A", 0.5, "x")])

        assert labels(out) == ["A"]


class TestTheScale:
    def test_the_scale_is_the_whole_not_the_longest_bar(self):
        out = share_bars([("A", 0.5, ""), ("B", 0.25, "")])

        assert widths(out) == [50.0, 25.0]

    def test_a_whole_is_a_full_bar(self):
        assert widths(share_bars([("A", 1.0, "")])) == [100.0]

    def test_above_a_whole_is_a_full_bar(self):
        assert widths(share_bars([("A", 1.5, "")])) == [100.0]

    @pytest.mark.parametrize(
        "share", [0, 0.0, -0.2, None, float("nan"), float("inf"), float("-inf"), "0.5", True, False]
    )
    def test_no_bar_for_what_is_not_a_share(self, share):
        out = share_bars([("A", share, "")])

        assert widths(out) == []
        # The row is still there, with its name and figures.
        assert labels(out) == ["A"]

    def test_widths_are_rounded_to_three_decimals(self):
        assert widths(share_bars([("A", 1 / 3, "")])) == [33.333]

    def test_a_tiny_share_is_a_bar_with_a_floor_in_the_stylesheet(self):
        assert widths(share_bars([("A", 0.0004, "")])) == [0.04]
        assert "min-width: 2px;" in SHARE_BAR_STYLES


class TestUntrustedText:
    """
    A speaker's name is typed by the person who edits the transcript and
    can be anything.
    """

    @pytest.mark.parametrize(
        "name",
        [
            "<script>alert(1)</script>",
            '"><img src=x onerror=alert(1)>',
            "<b>bold</b>",
            "A & B",
            "' onmouseover='alert(1)",
        ],
    )
    def test_a_name_cannot_put_markup_into_the_page(self, name):
        out = share_bars([(name, 0.5, "1")])

        assert "<script" not in out
        assert "<img" not in out
        assert "<b>" not in out
        # The row is whole: one of each part.
        assert out.count('class="share-bar-label"') == 1
        assert out.count("<span") == out.count("</span>")

    def test_the_figures_are_escaped_too(self):
        out = share_bars([("A", 0.5, "<i>1</i> & 2")])

        assert "<i>" not in out
        assert "&lt;i&gt;1&lt;/i&gt; &amp; 2" in values(out)

    def test_a_name_that_is_not_text_is_shown_as_text(self):
        out = share_bars([(None, 0.5, 7)])

        assert labels(out) == ["None"]
        assert values(out) == ["7"]

    def test_only_numbers_go_into_a_style_attribute(self):
        out = share_bars([('x"; background: url(//evil)', 0.5, "")])

        for style in re.findall(r'style="([^"]*)"', out):
            assert re.fullmatch(r"width: [\d.]+%", style)


class TestTheLook:
    def test_it_takes_the_themes_colours(self):
        assert "--share-bar: var(--color-brand-primary);" in SHARE_BAR_STYLES
        assert "color: var(--color-text-primary);" in SHARE_BAR_STYLES
        assert ".body--dark .share-bars" in SHARE_BAR_STYLES

    def test_sizes_are_rem_so_they_follow_the_text_size(self):
        css = re.sub(r"min-width: 2px;|border-radius: 3px;", "", SHARE_BAR_STYLES)

        assert not re.findall(r"\d+px", css)

    def test_a_narrow_card_puts_the_bar_under_the_name(self):
        assert "@container (max-width: 30rem)" in SHARE_BAR_STYLES
        assert "container-type: inline-size;" in SHARE_BAR_STYLES
        assert '"track track"' in SHARE_BAR_STYLES

    def test_windows_high_contrast_keeps_the_bars(self):
        block = SHARE_BAR_STYLES[SHARE_BAR_STYLES.index("@media (forced-colors: active)") :]

        assert "background: CanvasText;" in block

    def test_a_bar_is_not_told_by_colour_alone(self):
        # Every row has its name and figures as text beside the bar.
        out = share_bars([("A", 0.3, "30 %"), ("B", 0.7, "70 %")])

        for row in out.split('<div class="share-bar-row">')[1:]:
            assert "share-bar-label" in row and "share-bar-value" in row
