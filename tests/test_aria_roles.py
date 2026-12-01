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

"""
aria-label only where ARIA allows it (WCAG 4.1.2, F-87).

An aria-label on a div or span with no role is prohibited: a screen reader
may ignore it or read it differently. The invisible targets of the skip links
are such divs; they are given role=group, which allows the label and, unlike
a region, is not a landmark. aria-multiline is only allowed on a textbox, and
the editor is deliberately not one (a textbox makes its children
presentational, which would hide the fields and buttons inside it).
"""

import ast
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = sorted([*(ROOT / "pages").rglob("*.py"), *(ROOT / "utils").rglob("*.py")])


def props_text(node: ast.Call) -> str:
    return " ".join(ast.unparse(arg) for arg in node.args)


def plain_element_chains():
    """(file, line, text of the props) for ui.element("div"/"span")...props(...)."""

    for path in SOURCES:
        tree = ast.parse(path.read_text())

        for node in ast.walk(tree):
            if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "props"):
                continue

            link = node.func.value

            while isinstance(link, ast.Call) and isinstance(link.func, ast.Attribute) and link.func.attr != "element":
                link = link.func.value

            if (
                isinstance(link, ast.Call)
                and isinstance(link.func, ast.Attribute)
                and link.func.attr == "element"
                and link.args
                and ast.unparse(link.args[0]) in ("'div'", "'span'")
            ):
                yield path.relative_to(ROOT), node.lineno, props_text(node)


def test_no_div_or_span_has_a_label_and_no_role():
    found = [
        f"{path}:{line}"
        for path, line, text in plain_element_chains()
        if ("aria-label=" in text or "aria-label'" in text) and "role=" not in text
    ]

    assert not found, "aria-label on a div/span with no role: " + ", ".join(found)


def test_the_check_sees_what_it_is_meant_to():
    # The skip links' targets are among what it looks at.
    seen = [text for _, _, text in plain_element_chains()]

    assert sum("id=main-content" in t for t in seen) == 1
    assert sum("id=srt-transcript-panel" in t for t in seen) == 1
    assert sum("id=srt-player-panel" in t for t in seen) == 1


class TestTheSkipTargets:
    COMMON = (ROOT / "utils" / "common.py").read_text()
    SRT = (ROOT / "pages" / "srt.py").read_text()

    def test_each_is_a_group_with_its_name(self):
        assert "'id=main-content tabindex=-1 role=group'" in self.COMMON
        assert "'id=srt-transcript-panel tabindex=-1 role=group'" in self.SRT
        assert "'id=srt-player-panel tabindex=-1 role=group'" in self.SRT

    def test_they_are_still_what_the_skip_links_land_on(self):
        # tabindex=-1 so focus can land there without being a tab stop.
        assert 'ui.link("Skip to content", "#main-content")' in self.COMMON
        assert '"#srt-player-panel"' in self.SRT and '"#srt-transcript-panel"' in self.SRT
        for source, ident in ((self.COMMON, "main-content"), (self.SRT, "srt-transcript-panel"), (self.SRT, "srt-player-panel")):
            assert f"id={ident} tabindex=-1" in source

    def test_they_keep_their_names(self):
        assert "aria-label=\"Main content{header_text}\"" in self.COMMON
        assert 'aria-label="Transcript"' in self.SRT
        assert 'aria-label="Video and settings"' in self.SRT


class TestTheEditor:
    def test_aria_multiline_is_not_used_without_a_textbox(self):
        js = (ROOT / "utils" / "transcript_editor.js").read_text()

        assert "aria-multiline" not in js
        # Left out on purpose; see the module docstring.
        assert "role=\"textbox\"" not in js and "role='textbox'" not in js

    def test_the_editor_keeps_its_name_and_its_keys(self):
        js = (ROOT / "utils" / "transcript_editor.js").read_text()

        assert ":aria-label=\"subtitleMode ? 'Captions' : 'Transcript'\"" in js
        assert 'aria-describedby="transcript-editor-keys"' in js


class TestTheHeadingsThatStartEmpty:
    VALIDATION = (ROOT / "utils" / "validation_panel.py").read_text()
    COMMENTS = (ROOT / "utils" / "comments_panel.py").read_text()

    def test_they_start_with_words(self):
        # They are hidden until the panel is drawn, which sets the real text;
        # a heading with no text is a heading with no name.
        assert 'ui.label("")\n                        .classes("validation-panel-heading")' not in self.VALIDATION
        assert 'ui.label("")\n                        .classes("validation-panel-heading")' not in self.COMMENTS
        assert "ui.label(heading_text(0))\n                        .classes(\"validation-panel-heading\")" in self.VALIDATION
        assert 'ui.label("Comments")\n                        .classes("validation-panel-heading")' in self.COMMENTS

    def test_the_panels_are_hidden_until_drawn(self):
        assert self.VALIDATION.count("self.container.set_visibility(False)") >= 1
        assert self.COMMENTS.count("self.container.set_visibility(False)") >= 1
