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
The label on the green accent, and the tooltip.

In dark mode the accent is a mid green (#3d7a2e). The ordinary text colour on
it measures 4.25:1, short of the 4.5:1 that 1.4.3 asks of text; white measures
5.22:1. Three things are painted with the accent (.default-style buttons,
.q-chip and .recorder-primary) and each sets its label itself, and the dialog
rule sets the colour of everything inside a dialog card with !important, so
the white label has to be stated for each and has to win in a dialog too.

Quasar's own tooltip, #fafafa on #757575, measures 4.41:1. The app's
tooltips take their colours from two tokens instead.
"""

import re

from tests.test_prefers_contrast import (
    NON_TEXT,
    STYLES,
    TEXT,
    base,
    contrast,
    effective,
)

AA_TEXT = 4.5

LABELLED = (".q-btn.default-style", ".q-chip", ".recorder-primary")


def rules() -> list:
    """Every (selectors, body) rule of the stylesheet, in source order."""
    return [
        ([s.strip() for s in selectors.split(",")], body)
        for selectors, body in re.findall(r"([^{}@]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", STYLES, flags=re.S))
    ]


def classes(selector: str) -> int:
    return len(re.findall(r"\.[A-Za-z_-][\w-]*", selector))


def label_rules(prefix: str) -> list:
    """(position, selector) of the rules that set color to the on-accent token under prefix."""
    found = []

    for position, (selectors, body) in enumerate(rules()):
        if re.search(r"color:\s*var\(--color-on-accent\)\s*!important", body):
            found += [(position, s) for s in selectors if s.startswith(prefix)]

    return found


def dialog_rule_position() -> int:
    for position, (selectors, body) in enumerate(rules()):
        if any(s.startswith(".body--dark .q-dialog .q-card *") for s in selectors):
            return position

    raise AssertionError("the dialog colour rule is gone; revisit this test")


class TestTheLabelOnTheAccent:
    def test_the_label_token_is_white_and_reads_on_the_dark_accent(self):
        dark = base("dark")

        assert dark["--color-on-accent"] == "#ffffff"
        assert contrast(dark["--color-on-accent"], dark["--color-brand-accent"]) >= AA_TEXT

    def test_the_ordinary_text_colour_would_not_have(self):
        # The reason the token exists; if this starts to pass, the token can go.
        dark = base("dark")

        assert contrast(dark["--color-text-primary"], dark["--color-brand-accent"]) < AA_TEXT

    def test_light_mode_needs_no_token_because_the_accent_is_pale(self):
        assert "--color-on-accent" not in base("light")
        assert contrast(base("light")["--color-text-primary"], base("light")["--color-brand-accent"]) >= TEXT

    def test_every_painted_thing_has_its_label_stated_outside_a_dialog(self):
        outside = {s for _, s in label_rules(".body--dark")}

        for thing in LABELLED:
            assert f".body--dark {thing}" in outside, thing

    def test_every_painted_thing_has_its_label_stated_inside_a_dialog(self):
        inside = {s for _, s in label_rules(".body--dark .q-dialog .q-card")}

        for thing in LABELLED:
            # .q-chip and .recorder-primary are named twice, to reach the dialog rule's five classes
            stated = f".body--dark .q-dialog .q-card {thing}" + ("" if thing == ".q-btn.default-style" else thing)
            assert stated in inside, thing

    def test_icon_and_text_children_are_covered_too(self):
        selectors = {s for _, s in label_rules(".body--dark")}

        for thing in (".q-btn.default-style", ".recorder-primary"):
            for child in (".q-icon", ".q-btn__content", ".block"):
                assert f".body--dark .q-dialog .q-card {thing} {child}" in selectors, (thing, child)

        assert ".body--dark .q-dialog .q-card .q-chip .q-chip__content" in selectors
        assert ".body--dark .q-dialog .q-card .q-chip .q-icon" in selectors

    def test_inside_a_dialog_each_rule_beats_the_dialog_rule(self):
        # The dialog rule is `.body--dark .q-dialog .q-card *:not(.q-checkbox):not(.q-checkbox *)`,
        # !important. A rule wins with more classes, or the same number and a later position.
        dialog_position = dialog_rule_position()
        dialog_classes = max(
            classes(s) for selectors, _ in [rules()[dialog_position]] for s in selectors if s.startswith(".body--dark .q-dialog")
        )

        for position, selector in label_rules(".body--dark .q-dialog .q-card"):
            assert classes(selector) > dialog_classes or (classes(selector) == dialog_classes and position > dialog_position), selector

    def test_the_dialog_rule_still_sets_every_descendant(self):
        # If this changes shape, the test above measures the wrong thing.
        dialog_position = dialog_rule_position()
        selector = rules()[dialog_position][0][0]

        assert dialog_position > 0
        assert "*:not(.q-checkbox)" in selector


class TestTheTooltip:
    def test_light_tooltip_reads(self):
        light = base("light")

        assert contrast(light["--color-tooltip-text"], light["--color-tooltip-fill"]) >= AA_TEXT

    def test_dark_tooltip_reads(self):
        dark = base("dark")

        assert contrast(dark["--color-tooltip-text"], dark["--color-tooltip-fill"]) >= TEXT

    def test_dark_tooltip_stands_clear_of_the_page(self):
        assert contrast(effective("dark", "--color-tooltip-fill"), effective("dark", "--color-bg-page")) >= NON_TEXT

    def test_with_more_contrast_the_text_reaches_seven(self):
        for theme in ("light", "dark"):
            assert contrast(effective(theme, "--color-tooltip-text"), effective(theme, "--color-tooltip-fill")) >= TEXT, theme

    def test_quasars_own_colours_are_what_failed(self):
        assert contrast("#fafafa", "#757575") < AA_TEXT

    def test_the_rule_uses_the_tokens(self):
        match = re.search(r"\.q-tooltip\.q-tooltip--style \{([^}]*)\}", STYLES)

        assert match
        assert "background: var(--color-tooltip-fill)" in match.group(1)
        assert "color: var(--color-tooltip-text)" in match.group(1)

    def test_a_tooltip_kept_inside_a_dialog_card_keeps_its_own_text_colour(self):

        assert re.search(
            r"\.body--dark \.q-dialog \.q-card \.q-tooltip\.q-tooltip--style \*\s*\{\s*color: var\(--color-tooltip-text\) !important",
            STYLES,
        )
