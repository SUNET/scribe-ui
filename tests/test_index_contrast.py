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
The caption number in the subtitle editor is readable (WCAG 1.4.3, F-88).

It sat back from the text through `opacity: 0.7` on the muted colour, which
made it 3.23:1 on white. Opacity lowers the contrast of whatever it is on,
so the quieter tone is a colour of its own (--color-text-faint), measured.
"""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
STYLES = (ROOT / "utils" / "styles.py").read_text()

MINIMUM = 4.5


def luminance(colour: str) -> float:
    def linear(value: int) -> float:
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(int(colour[i : i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def tokens(name: str) -> dict:
    """The token's value in the light theme and in the dark one."""

    # The two themes' own blocks: what comes before any media query that
    # raises the contrast further (@media (prefers-contrast: more) sets the
    # text tokens again, and is measured in tests/test_prefers_contrast.py).
    found = re.findall(rf"{re.escape(name)}: (#[0-9a-f]{{6}});", STYLES.split("@media (prefers-contrast: more)")[0])

    assert len(found) == 2, (name, found)

    return {"light": found[0], "dark": found[1]}


def rule(selector: str) -> str:
    at = STYLES.index(f"\n    {selector} {{")

    return STYLES[at : STYLES.index("}", at)]


class TestTheNumber:
    def test_it_has_a_colour_of_its_own_and_no_opacity(self):
        index = rule(".transcript-subtitle-index")

        assert "color: var(--color-text-faint);" in index
        assert "opacity" not in index

    def test_the_token_clears_the_minimum_on_the_page_and_the_surface(self):
        faint = tokens("--color-text-faint")

        for theme in ("light", "dark"):
            for ground in ("--color-bg-page", "--color-bg-surface"):
                ratio = contrast(faint[theme], tokens(ground)[theme])
                assert ratio >= MINIMUM, (theme, ground, round(ratio, 2))

    def test_the_figures_the_audit_measured(self):
        faint = tokens("--color-text-faint")

        assert round(contrast(faint["light"], "#ffffff"), 2) == 4.54
        assert round(contrast(faint["dark"], tokens("--color-bg-surface")["dark"]), 2) == 5.58
        assert round(contrast(faint["dark"], tokens("--color-bg-page")["dark"]), 2) == 6.60

    def test_it_is_still_quieter_than_the_muted_text(self):
        # The point of a quieter tone: less contrast than muted, in both themes.
        faint, muted = tokens("--color-text-faint"), tokens("--color-text-muted")

        for theme in ("light", "dark"):
            ground = tokens("--color-bg-page")[theme]
            assert contrast(faint[theme], ground) < contrast(muted[theme], ground), theme

    def test_it_is_not_a_second_muted(self):
        faint, muted = tokens("--color-text-faint"), tokens("--color-text-muted")

        assert faint["light"] != muted["light"] and faint["dark"] != muted["dark"]


class TestWhatWasWrong:
    def test_the_old_look_was_under_the_minimum(self):
        # Muted at 0.7 over white: what the browser drew.
        muted = tokens("--color-text-muted")["light"]
        channels = [round(0.7 * int(muted[i : i + 2], 16) + 0.3 * 255) for i in (1, 3, 5)]
        drawn = "#" + "".join(f"{value:02x}" for value in channels)

        assert contrast(drawn, "#ffffff") < MINIMUM
        assert round(contrast(drawn, "#ffffff"), 2) == 3.23
