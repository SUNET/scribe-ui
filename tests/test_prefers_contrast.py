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
More contrast for whoever asked for it (@media (prefers-contrast: more)).

The operating system's own setting (macOS, iOS, Windows, Android) switches
the interface to a block of tokens with text at 7:1 or more and lines, icons
and borders at 4.5:1 or more, on the page and on every surface they are read
on. Nothing in the app has to be found or set. Each pair is measured here.
"""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
STYLES = (ROOT / "utils" / "styles.py").read_text()

TEXT = 7.0
NON_TEXT = 4.5

SURFACES = ("--color-bg-page", "--color-bg-surface", "--color-bg-surface-alt", "--color-bg-surface-hover")


def luminance(colour: str) -> float:
    def linear(value: int) -> float:
        value /= 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(int(colour[i : i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def declarations(block: str) -> dict:
    return dict(re.findall(r"(--[a-z0-9-]+):\s*([^;]+);", block))


def base(theme: str) -> dict:
    return declarations(re.search(rf"\n    \.body--{theme} \{{(.*?)\n    \}}", STYLES, re.S).group(1))


MORE = STYLES[STYLES.index("@media (prefers-contrast: more) {") :]
MORE = MORE[: MORE.index("\n    }\n") + 7]


def more(theme: str) -> dict:
    return declarations(re.search(rf"\n        \.body--{theme} \{{(.*?)\n        \}}", MORE, re.S).group(1))


def effective(theme: str, name: str) -> str:
    value = more(theme).get(name) or base(theme)[name]

    assert re.fullmatch(r"#[0-9a-f]{6}", value), (theme, name, value)

    return value


THEMES = ("light", "dark")

NEW_HERE = ("--focus-ring-width", "--color-text-faint")

TEXT_TOKENS = (
    "--color-text-primary",
    "--color-text-secondary",
    "--color-text-tertiary",
    "--color-text-muted",
    "--color-text-faint",
    "--color-text-danger",
    "--color-text-delete",
    "--color-stats-heading",
    "--color-stats-text",
)
LINE_TOKENS = ("--color-border", "--color-border-subtle")

# (token, the washes it is drawn on, the minimum)
ON_WASHES = [
    ("--color-severity-info-link", ("--color-severity-info-bg",), TEXT),
    ("--color-severity-maint-link", ("--color-severity-maint-bg",), TEXT),
    ("--color-severity-incident-link", ("--color-severity-incident-bg",), TEXT),
    ("--color-text-primary", ("--color-severity-info-bg", "--color-severity-maint-bg", "--color-severity-incident-bg"), TEXT),
    ("--color-text-primary", ("--color-find-bg", "--color-playing-bg"), TEXT),
    ("--color-severity-info-icon", ("--color-severity-info-bg",), NON_TEXT),
    ("--color-severity-maint-icon", ("--color-severity-maint-bg",), NON_TEXT),
    ("--color-severity-incident-icon", ("--color-severity-incident-bg",), NON_TEXT),
    ("--color-status-ok-border", ("--color-status-ok-bg", "--color-bg-page"), NON_TEXT),
    ("--color-status-error-border", ("--color-status-error-bg", "--color-bg-page"), NON_TEXT),
    ("--color-warning-border", ("--color-warning-bg", "--color-bg-page"), NON_TEXT),
    ("--color-warning-icon", ("--color-warning-bg", "--color-bg-page"), NON_TEXT),
    ("--color-review-text", ("--color-review-bg",), TEXT),
    ("--color-review-accent", ("--color-review-bg", "--color-bg-page"), NON_TEXT),
    ("--color-edit-text", ("--color-edit-bg",), TEXT),
    ("--color-edit-accent", ("--color-edit-bg", "--color-bg-page"), NON_TEXT),
    ("--color-highlight-text", ("--color-highlight-bg",), TEXT),
    ("--color-highlight-frame", ("--color-highlight-bg", "--color-bg-page"), NON_TEXT),
    (
        "--color-comment-line",
        ("--color-bg-page", "--color-highlight-bg", "--color-review-bg", "--color-edit-bg"),
        NON_TEXT,
    ),
    ("--color-find-line", ("--color-find-bg", "--color-bg-page"), NON_TEXT),
    ("--color-help-about-icon", ("--color-help-about-bg",), NON_TEXT),
    ("--color-help-privacy-icon", ("--color-help-privacy-bg",), NON_TEXT),
    ("--color-help-support-icon", ("--color-help-support-bg",), NON_TEXT),
]

CHART_TOKENS = tuple(
    f"--color-chart-{name}"
    for name in (
        "bar-current",
        "bar-previous",
        "bar-primary",
        "bar-secondary",
        "line-cpu",
        "line-memory",
        "line-gpu",
        "line-gpu-mem",
        "wow-positive",
        "wow-negative",
        "wow-neutral",
    )
)


class TestTheBlock:
    def test_it_comes_after_both_themes_so_it_wins(self):
        assert STYLES.count("@media (prefers-contrast: more) {") == 1
        assert STYLES.index("@media (prefers-contrast: more) {") > STYLES.index("\n    .body--dark {")
        assert STYLES.index("@media (prefers-contrast: more) {") < STYLES.index("/* ── Dark mode overrides for Quasar components ── */")

    def test_it_changes_each_theme_and_only_its_own_tokens(self):
        for theme in THEMES:
            assert more(theme), theme
            # A token it sets must exist in the theme it overrides (a typo
            # would add a token nothing reads).
            # Two have no base to override here: the focus ring's width is new,
            # and --color-text-faint comes with the caption-number change
            # (tests/test_index_contrast.py), a separate branch; until both
            # are in, nothing reads it.
            missing = [name for name in more(theme) if name not in base(theme) and name not in NEW_HERE]
            assert not missing, (theme, missing)

    def test_the_surfaces_and_the_washes_stay_so_nothing_moves(self):
        for theme in THEMES:
            moved = [
                name
                for name in more(theme)
                if name in SURFACES or name.endswith("-bg") or name.endswith("-bg-start") or name.endswith("-bg-end")
            ]
            assert not moved, (theme, moved)

    def test_the_focus_ring_is_heavier_and_the_rules_read_it(self):
        assert STYLES.count("outline: var(--focus-ring-width, 3px) solid var(--color-brand-primary) !important;") == 2
        for theme in THEMES:
            assert more(theme)["--focus-ring-width"] == "4px"

    def test_the_standard_look_is_untouched(self):
        # The block is inside the media query; the plain blocks still set the
        # tokens the standard themes were measured on.
        assert base("light")["--color-text-primary"] == "#111827"
        assert base("dark")["--color-text-primary"] == "#e6e8eb"
        assert base("light")["--color-border"] == "#6b7280"


class TestTheText:
    def test_text_is_seven_to_one_on_every_surface(self):
        for theme in THEMES:
            for name in TEXT_TOKENS:
                for ground in SURFACES:
                    ratio = contrast(effective(theme, name), effective(theme, ground))
                    assert ratio >= TEXT, (theme, name, ground, round(ratio, 2))

    def test_lines_are_four_and_a_half_to_one_on_every_surface(self):
        for theme in THEMES:
            for name in LINE_TOKENS:
                for ground in SURFACES:
                    ratio = contrast(effective(theme, name), effective(theme, ground))
                    assert ratio >= NON_TEXT, (theme, name, ground, round(ratio, 2))

    def test_the_brand_colour_that_links_and_rules_use(self):
        for theme in THEMES:
            for ground in SURFACES:
                assert contrast(effective(theme, "--color-brand-primary"), effective(theme, ground)) >= TEXT, (theme, ground)

    def test_what_is_drawn_on_a_wash(self):
        for theme in THEMES:
            for name, washes, minimum in ON_WASHES:
                for wash in washes:
                    ratio = contrast(effective(theme, name), effective(theme, wash))
                    assert ratio >= minimum, (theme, name, wash, round(ratio, 2))

    def test_the_charts_stand_out_from_their_surface(self):
        for theme in THEMES:
            for name in CHART_TOKENS:
                ratio = contrast(effective(theme, name), effective(theme, "--color-bg-surface"))
                assert ratio >= NON_TEXT, (theme, name, round(ratio, 2))

    def test_the_buttons(self):
        for theme in THEMES:
            assert contrast(effective(theme, "--color-btn-primary-text"), effective(theme, "--color-btn-primary-bg")) >= TEXT, theme
            assert contrast(effective(theme, "--color-btn-primary-border"), effective(theme, "--color-bg-page")) >= NON_TEXT, theme

        # Delete has no fill: its text is read on the page.
        for theme in THEMES:
            assert contrast(effective(theme, "--color-btn-delete-text"), effective(theme, "--color-bg-page")) >= TEXT, theme


class TestNeverWeakerThanStandard:
    def test_every_text_token_has_at_least_the_standard_contrast_on_the_page(self):
        for theme in THEMES:
            page = effective(theme, "--color-bg-page")
            for name in TEXT_TOKENS:
                if name not in base(theme):
                    continue
                standard = contrast(base(theme)[name], page)
                assert contrast(effective(theme, name), page) >= standard - 0.005, (theme, name)

    def test_the_tones_still_step_down_from_primary(self):
        # Primary > secondary > tertiary > muted > faint, as in the standard
        # themes: the hierarchy survives, at a higher floor.
        for theme in THEMES:
            page = effective(theme, "--color-bg-page")
            ratios = [
                contrast(effective(theme, name), page)
                for name in (
                    "--color-text-primary",
                    "--color-text-secondary",
                    "--color-text-tertiary",
                    "--color-text-muted",
                    "--color-text-faint",
                )
            ]
            assert ratios == sorted(ratios, reverse=True), (theme, [round(r, 2) for r in ratios])
