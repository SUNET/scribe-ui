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

"""What an announcement's message may contain: text, links and emphasis, nothing else."""

import random
import re
from html.parser import HTMLParser

import pytest

from utils.announcement_html import EMPHASIS, MAX_OPEN_TAGS, plain_text, safe_href, safe_message

HOSTILE = [
    "<script>alert(1)</script>",
    "<SCRIPT SRC=//evil.example/x.js></SCRIPT>",
    "<img src=x onerror=alert(1)>",
    "<svg onload=alert(1)>",
    "<iframe src=//evil.example></iframe>",
    '<a href="javascript:alert(1)">x</a>',
    '<a href="JaVaScRiPt:alert(1)">x</a>',
    '<a href="java\tscript:alert(1)">x</a>',
    '<a href="java&#10;script:alert(1)">x</a>',
    '<a href="&#106;avascript:alert(1)">x</a>',
    '<a href="data:text/html;base64,PHNjcmlwdD4=">x</a>',
    '<a href="vbscript:x">x</a>',
    '<a href="//evil.example">x</a>',
    '<a href="/\\evil.example">x</a>',
    '<a href="https://ok.example" onclick="alert(1)" onmouseover=alert(2)>x</a>',
    '<a href="https://ok.example" style="x" target=_blank>x</a>',
    '<a href=" https://ok.example "><b onclick=x>y</b></a>',
    '<a href="https://ok.example"><script>alert(1)</script>',
    "<style>*{background:url(javascript:alert(1))}</style>",
    "<!-- <script>alert(1)</script> -->",
    "<![CDATA[<script>alert(1)</script>]]>",
    "<?php echo 1 ?>",
    "<math><mi xlink:href=javascript:alert(1)>x</mi></math>",
    "<a/href=javascript:alert(1)>x</a>",
    "<<script>script>alert(1)<</script>/script>",
    '"><script>alert(1)</script>',
    "<form action=//evil.example><input name=x></form>",
]


ALLOWED_TAGS = {"a", *EMPHASIS}


class _Nesting(HTMLParser):
    """Whether what is drawn is well nested: every end tag closes the innermost open tag."""

    def __init__(self):
        super().__init__()
        self.open = []
        self.ok = True

    def handle_starttag(self, tag, attrs):
        self.open.append(tag)

    def handle_endtag(self, tag):
        if not self.open or self.open[-1] != tag:
            self.ok = False
        else:
            self.open.pop()


def well_nested(markup: str) -> bool:
    parser = _Nesting()
    parser.feed(markup)
    parser.close()

    return parser.ok and not parser.open


def tags(html: str) -> list:
    return re.findall(r"<\s*/?\s*([a-zA-Z0-9]+)", html)


class TestWhatIsKept:
    def test_plain_text_is_kept_and_escaped(self):
        assert safe_message("Maintenance tonight") == "Maintenance tonight"
        assert safe_message("1 < 2 & 3 > 2") == "1 &lt; 2 &amp; 3 &gt; 2"

    def test_a_link_to_https_is_kept_with_its_address_escaped(self):
        assert (
            safe_message('See <a href="https://example.com/x?a=1&b=2">the page</a>.')
            == 'See <a href="https://example.com/x?a=1&amp;b=2">the page</a>.'
        )

    def test_http_and_a_path_on_the_service_are_links_too(self):
        assert safe_message('<a href="http://example.com">x</a>') == '<a href="http://example.com">x</a>'
        assert safe_message('<a href="/user">my settings</a>') == '<a href="/user">my settings</a>'

    def test_an_address_with_a_quote_in_it_cannot_leave_the_attribute(self):
        out = safe_message("<a href='https://ok.example/\"><script>alert(1)</script>'>x</a>")

        assert "<script" not in out
        assert out.count('"') == 2

    def test_emphasis_is_kept(self):
        assert safe_message("<b>Maintenance:</b> tonight") == "<b>Maintenance:</b> tonight"
        assert safe_message("<strong>a</strong> <i>b</i> <em>c</em>") == "<strong>a</strong> <i>b</i> <em>c</em>"
        assert safe_message("<B>loud</B>") == "<b>loud</b>"

    def test_other_tags_go_and_their_words_stay(self):
        assert safe_message("<u>under</u> <span>s</span> <p>p</p><br>done") == "under s pdone"

    def test_what_emphasis_carries_goes(self):
        out = safe_message('<b onclick="x()" style="color:red" class="c" id="i">t</b>')

        assert out == "<b>t</b>"

    def test_emphasis_and_a_link_can_hold_each_other(self):
        assert (
            safe_message('<b>see <a href="https://ok.example">the page</a></b>')
            == '<b>see <a href="https://ok.example">the page</a></b>'
        )
        assert (
            safe_message('<a href="https://ok.example"><b>bold link</b></a>')
            == '<a href="https://ok.example"><b>bold link</b></a>'
        )

    def test_emphasis_left_open_is_shut(self):
        assert safe_message("a <b>b <i>c") == "a <b>b <i>c</i></b>"

    def test_an_end_tag_with_nothing_open_is_nothing(self):
        assert safe_message("a</b>b</a>c") == "abc"

    def test_an_end_tag_out_of_order_closes_what_is_inside_and_opens_it_again(self):
        assert safe_message("<b>a<i>b</b>c</i>d") == "<b>a<i>b</i></b><i>c</i>d"
        assert (
            safe_message('<b><a href="https://ok.example">x</b>y</a>z')
            == '<b><a href="https://ok.example">x</a></b><a href="https://ok.example">y</a>z'
        )

    def test_a_link_inside_emphasis_inside_a_link_ends_the_first_link_and_keeps_the_emphasis(self):
        out = safe_message('<a href="https://a.example">one<b>two<a href="https://b.example">three</a></b></a>')

        assert out == (
            '<a href="https://a.example">one<b>two</b></a>'
            '<b><a href="https://b.example">three</a></b>'
        )
        assert well_nested(out) and safe_message(out) == out

    def test_a_link_that_is_not_one_leaves_its_emphasis_alone(self):
        assert safe_message('<b>x <a href="javascript:y">z</b></a>') == "<b>x z</b>"

    def test_tags_beyond_the_number_allowed_open_are_dropped_and_their_words_kept(self):
        deep = "<b>" * (MAX_OPEN_TAGS + 5) + "x" + "</b>" * (MAX_OPEN_TAGS + 5)
        out = safe_message(deep)

        assert out.count("<b>") == MAX_OPEN_TAGS == out.count("</b>")
        assert "x" in out and well_nested(out) and safe_message(out) == out

    def test_a_great_deal_of_nesting_is_not_slow(self):
        import time

        # Many of one kind open, then end tags that find another kind below.
        for message in (
            "<b>" * 100000 + "x" + "</b>" * 100000,
            "<i>" * 50000 + "<b>" * 50000 + "</i>" * 50000,
            '<a href="javascript:x">' * 100000 + "</a>" * 100000,
        ):
            start = time.perf_counter()
            safe_message(message)

            assert time.perf_counter() - start < 1.5

    def test_what_a_link_carries_besides_its_address_goes(self):
        out = safe_message('<a href="https://ok.example" onclick="x()" style="y" target="_blank">t</a>')

        assert out == '<a href="https://ok.example">t</a>'

    def test_a_link_left_open_is_shut(self):
        assert safe_message('go <a href="https://ok.example">here') == 'go <a href="https://ok.example">here</a>'

    def test_a_link_inside_a_link_ends_the_first_where_the_second_begins(self):
        # What a browser makes of it, so what is saved is what is drawn.
        out = safe_message(
            '<a href="https://a.example">one<a href="https://b.example">two</a>three</a>four'
        )

        assert out == (
            '<a href="https://a.example">one</a>'
            '<a href="https://b.example">two</a>threefour'
        )
        assert safe_message(out) == out
        assert out.count("<a ") == out.count("</a>")

    def test_a_link_that_is_not_one_inside_a_link_changes_nothing(self):
        out = safe_message('<a href="https://a.example">one<a href="javascript:x">two</a>three</a>')

        assert out == '<a href="https://a.example">one</a>twothree'

    def test_what_is_not_text_gives_nothing(self):
        for value in (None, 3, [], {}):
            assert safe_message(value) == "" and plain_text(value) == ""


class TestWhatIsNotAllowed:
    @pytest.mark.parametrize("hostile", HOSTILE)
    def test_nothing_but_links_and_emphasis_is_left(self, hostile):
        out = safe_message(hostile)

        assert set(tags(out)) <= ALLOWED_TAGS, out
        assert well_nested(out), out
        assert not re.search(r"(?i)\bon[a-z]+\s*=", out), out
        assert "javascript:" not in re.sub(r"[\s\x00-\x1f]", "", out).lower(), out
        assert "<script" not in out.lower()

    @pytest.mark.parametrize("hostile", HOSTILE)
    def test_it_is_the_same_the_second_time(self, hostile):
        # Saved reduced and reduced again when shown: the second does nothing.
        once = safe_message(hostile)

        assert safe_message(once) == once

    def test_whatever_is_written_is_well_nested_and_the_same_the_second_time(self):
        # Pieces of a message put together at random, in every order.
        pieces = [
            "<b>", "</b>", "<i>", "</i>", "<em>", "</em>", "<strong>", "</strong>",
            '<a href="https://a.example">', '<a href="javascript:x">', "</a>",
            "<script>", "</script>", "<u>", "</u>", "<b/>", "<a/>", "text ", "<", ">", "&amp;",
        ]
        rng = random.Random(208)

        for _ in range(3000):
            message = "".join(rng.choice(pieces) for _ in range(rng.randint(1, 25)))
            out = safe_message(message)

            assert set(tags(out)) <= ALLOWED_TAGS, (message, out)
            assert well_nested(out), (message, out)
            assert safe_message(out) == out, (message, out)

    def test_the_contents_of_script_and_style_go_with_them(self):
        assert safe_message("a<script>alert(1)</script>b<style>x{}</style>c") == "abc"

    @pytest.mark.parametrize(
        "address",
        [
            "javascript:alert(1)",
            "JAVASCRIPT:alert(1)",
            "java\tscript:alert(1)",
            "java\nscript:alert(1)",
            "data:text/html,x",
            "vbscript:x",
            "file:///etc/passwd",
            "//evil.example",
            "///evil.example",
            "/\\evil.example",
            "https:///nothing",
            "mailto:a@b.se",
            "ftp://example.com",
            "relative/path",
            "",
            "   ",
            None,
            5,
        ],
    )
    def test_addresses_that_are_not_links(self, address):
        assert safe_href(address) is None

    @pytest.mark.parametrize(
        "address", ["https://example.com", "http://example.com/a?b=c#d", "/user", "/admin/announcements"]
    )
    def test_addresses_that_are_(self, address):
        assert safe_href(address) == address


class TestPlainText:
    def test_what_script_and_style_hold_is_not_words(self):
        assert plain_text("a<script>alert(1)</script>b<style>x{}</style>c") == "abc"

    def test_the_words_with_no_markup(self):
        assert plain_text('See <a href="https://ok.example">the <b>page</b></a> now') == "See the page now"

    def test_emphasis_is_not_kept_in_plain_text(self):
        assert plain_text("<b>Maintenance:</b> <i>tonight</i>") == "Maintenance: tonight"

    def test_a_less_than_sign_is_text(self):
        assert plain_text("1 < 2 & 3 > 2") == "1 < 2 & 3 > 2"


class TestInTheElement:
    """ui.html runs the reduction itself, on the first content and on every change."""

    def html(self, message):
        # No client of its own: an element made outside a page lands in
        # NiceGUI's script-mode client, as in the other tests that build them.
        from nicegui import ui

        return ui.html(message, sanitize=safe_message)

    def test_the_first_content_is_reduced(self):
        element = self.html('hi <img src=x onerror=alert(1)><a href="javascript:x">j</a> <a href="https://a.se/">ok</a>')

        assert element._props["innerHTML"] == 'hi j <a href="https://a.se/">ok</a>'

    def test_a_changed_content_is_reduced_too(self):
        element = self.html("first")

        element.set_content("<script>alert(1)</script>second")

        assert element._props["innerHTML"] == "second"

    def test_a_message_that_would_stop_nicegui_cannot(self):
        # NiceGUI raises for content holding </script>, which, in a banner
        # drawn on every page, would take every page down.
        assert self.html("x</script>y")._props["innerHTML"] == "xy"
