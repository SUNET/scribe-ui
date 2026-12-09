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

"""The export dialog's preview (WCAG 2.1.1): a scrolling region a keyboard can reach."""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXPORT = (ROOT / "utils" / "srt_export.py").read_text()
STYLES = (ROOT / "utils" / "styles.py").read_text()


def preview_card() -> str:
    start = EXPORT.index('with ui.card().classes("w-full bg-gray-900 p-4")')

    return EXPORT[start : start + 420]


class TestThePreviewCanBeScrolledFromTheKeyboard:
    def test_it_takes_focus(self):
        assert "tabindex=0" in preview_card()

    def test_it_is_a_region_with_a_name(self):
        card = preview_card()

        assert "role=region" in card
        assert 'aria-label="Export preview"' in card

    def test_it_still_scrolls(self):
        # The reason for the tabindex: a box that scrolls and cannot be focused.
        assert 'height: 550px; overflow-y: auto;' in preview_card()

    def test_the_focus_ring_comes_from_the_pages_own_rule(self):
        # Any [tabindex] that is not -1 gets the 3 px ring, in the theme layer.
        rule = STYLES[STYLES.index("[tabindex]:focus-visible") :][:200]

        assert ':not([tabindex="-1"])' in rule
        # 3px, or the width a stylesheet sets for more contrast (--focus-ring-width).
        assert re.search(
            r"outline: (3px|var\(--focus-ring-width, 3px\)) solid var\(--color-brand-primary\) !important;", rule
        )

    def test_nothing_in_it_is_a_second_stop(self):
        # Only the card: the text inside is not focusable on its own.
        assert preview_card().count("tabindex") == 1
