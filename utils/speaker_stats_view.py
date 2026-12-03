# Copyright (c) 2025-2026 Sunet.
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
The speaker statistics dialog of a transcription (SUNET/scribe-ui#215).

What utils/speaker_stats.py works out, drawn the way the page's other figures
are: summary cards, a chart that is a picture only, and the numbers as a
table that is the real content (utils/chart_tables.py, utils/bar_chart.py).

A dialog and not a card beside the text: it is looked at when a reader
wonders, as Information is, and a table of ten columns does not fit the
narrow column the cards live in. It is worked out when it is opened and not
kept up to date: nothing in the text can change while a dialog is over it.

Nothing here decides who may see what. The figures are of the transcript the
reader has open, from what the editor already holds; no request is made.
"""

import html
import logging
from typing import List

from nicegui import ui

from utils.bar_chart import NBSP, SHARE_BAR_STYLES, share_bars
from utils.chart_tables import CHART_STYLES, shown_table, summary_cards
from utils.common import focus_element
from utils.speaker_stats import (
    LENGTH_MEDIA,
    LIMITATIONS,
    METHOD,
    TABLE_HEADERS,
    Statistics,
    basis_notes,
    clock,
    count,
    editor_statistics,
    number,
    percent,
    summary_sentence,
    table_rows,
)

logger = logging.getLogger(__name__)

TITLE = "Speaker statistics"
NOTHING_MEASURABLE = "There are no timings to measure speaking time from."
FAILED = "The speaker statistics could not be worked out."
METHOD_SUMMARY = "How the figures are worked out"


def heading(text: str, level: int = 3) -> None:
    ui.label(text).classes("speaker-stats-heading").props(
        f"role=heading aria-level={level}"
    )


def figure_line(value: str):
    """A card's figure: a line that draws itself, larger than the rest."""

    return lambda: ui.label(value).classes("speaker-stats-figure")


def cards(stats: Statistics) -> list:
    """
    The summary as (name, [lines]) pairs, for summary_cards().
    """

    wpm = stats.words_per_minute
    length = clock(stats.length_seconds)
    of_length = (
        f"in a recording of {length}"
        if stats.length_basis == LENGTH_MEDIA
        else f"in a transcript that ends at {length}"
    )

    return [
        ("Speakers", [figure_line(str(stats.speakers))]),
        (
            "Turns",
            [
                figure_line(str(stats.turns)),
                count(stats.paragraphs, "paragraph"),
            ],
        ),
        (
            "Words",
            [figure_line(str(stats.words))]
            + ([f"{number(wpm, 0)} words per minute"] if wpm else []),
        ),
        (
            "Speaking time",
            [figure_line(clock(stats.speaking_seconds)), of_length],
        ),
        (
            "Overlapping speech",
            [
                figure_line(clock(stats.overlap_seconds)),
                "counted in full for each speaker in it",
            ],
        ),
        (
            "Without transcribed speech",
            [
                figure_line(clock(stats.no_speech_seconds)),
                "not the same as silence",
            ],
        ),
    ]


def bar_items(stats: Statistics) -> List[tuple]:
    """
    (name, share, figures) for each speaker's share of the speaking time.
    """

    return [
        (
            row.label,
            row.time_share,
            f"{clock(row.seconds)} · {percent(row.time_share)}",
        )
        for row in stats.rows
    ]


def draw(stats: Statistics) -> None:
    """
    The statistics in the slot that is open: a sentence, cards, the bars,
    the table and how to read them. Empty or untimed transcripts say so and
    leave out what there is nothing to draw of.
    """

    ui.label(summary_sentence(stats)).classes("speaker-stats-sentence")

    if not stats.paragraphs:
        return

    summary_cards(cards(stats))

    if stats.speaking_seconds > 0:
        heading("Share of speaking time")

        # A picture: the table says the same in words and numbers.
        with ui.element("div").classes("w-full").props('aria-hidden="true"'):
            ui.html(share_bars(bar_items(stats)), sanitize=False).classes("w-full")
    else:
        ui.label(NOTHING_MEASURABLE).classes("speaker-stats-sentence")

    heading("Per speaker")
    ui.html(
        shown_table(
            "Figures per speaker, most speaking time first",
            TABLE_HEADERS,
            table_rows(stats),
            numeric=range(1, len(TABLE_HEADERS)),
        ),
        sanitize=False,
    ).classes("w-full")

    heading("How to read these figures")

    for line in basis_notes(stats):
        ui.label(line.replace(NBSP, " ")).classes("speaker-stats-note")

    ui.label(" ".join(LIMITATIONS)).classes("speaker-stats-note")

    # How they are worked out: behind a native disclosure, in the look of the
    # page's other ones. Fixed text, escaped all the same.
    items = "".join(f"<li>{html.escape(line)}</li>" for line in METHOD)
    ui.html(
        '<details class="chart-data speaker-stats-method">'
        f"<summary>{html.escape(METHOD_SUMMARY)}</summary><ul>{items}</ul>"
        "</details>",
        sanitize=False,
    ).classes("w-full")


class SpeakerStatisticsDialog:
    """
    The dialog and the button's way to open it.
    """

    def __init__(self, editor) -> None:
        self.editor = editor

        # The table's and the bars' styles; the page's own are in
        # utils/styles.py.
        ui.add_head_html(CHART_STYLES + SHARE_BAR_STYLES)

        with ui.dialog().props(f'aria-label="{TITLE}"').classes(
            "speaker-stats-dialog"
        ) as self.dialog, ui.card().classes("speaker-stats-card"):
            ui.label(TITLE).classes("text-h6").props("role=heading aria-level=2")
            ui.separator()

            self.body = ui.column().classes("speaker-stats-body w-full")

            # Always in view at the foot of the card, so focus can go there
            # on opening without scrolling the card to its end.
            with ui.row().classes("speaker-stats-footer w-full justify-end"):
                self.close_button = ui.button(
                    "Close", on_click=self.dialog.close
                ).props("flat").classes("editor-btn")

        self.dialog.on_value_change(self.focus_close_on_open)

    def focus_close_on_open(self, event) -> None:
        # As Information does (F-74): focus into the dialog, off the toolbar
        # button, so Space does not fall through to the browser.
        if event.sender.value:
            focus_element(self.close_button)

    def refresh(self) -> None:
        self.body.clear()

        with self.body:
            try:
                stats = editor_statistics(self.editor)
            except Exception as error:  # noqa: BLE001 -- shown, not raised
                # Which error, not what it says: it may quote the text.
                logger.warning(
                    "Speaker statistics failed: %s", type(error).__name__
                )
                ui.label(FAILED).classes("speaker-stats-sentence").props(
                    'role="alert"'
                )
                return

            draw(stats)

    def open(self) -> None:
        self.refresh()
        self.dialog.open()
