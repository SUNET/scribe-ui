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

The words are the reader's: what a figure is, in the site's own terms, beside
the figure, and not how it is worked out (that is in the export files and in
utils/speaker_stats.py). Where a figure is not what it usually is for this
transcript, a note says so (basis_notes()).

A dialog and not a card beside the text: it is looked at when a reader
wonders, as Information is, and a table of ten columns does not fit the
narrow column the cards live in. It is worked out when it is opened and not
kept up to date: nothing in the text can change while a dialog is over it.

Nothing here decides who may see what. The figures are of the transcript the
reader has open, from what the editor already holds; no request is made.
"""

import logging
from typing import List

from nicegui import ui

from utils.bar_chart import SHARE_BAR_STYLES, share_bars
from utils.chart_tables import CHART_STYLES, summary_cards, table_region
from utils.common import focus_element
from utils.speaker_stats import (
    ABOUT,
    ABOUT_HEADING,
    LENGTH_MEDIA,
    TABLE_HEADERS,
    Statistics,
    basis_notes,
    clock,
    editor_statistics,
    integer,
    percent,
    summary_sentence,
    table_rows,
)

logger = logging.getLogger(__name__)

TITLE = "Speaker statistics"
NOTHING_MEASURABLE = "The transcript has no times, so speaking time cannot be worked out."
FAILED = "The speaker statistics could not be worked out."
SHARE_HEADING = "Each speaker's share of the speaking time"
TABLE_CAPTION = "Figures per speaker, most speaking time first"


def heading(text: str, level: int = 3) -> None:
    ui.label(text).classes("speaker-stats-heading").props(
        f"role=heading aria-level={level}"
    )


def figure_line(value: str):
    """A card's figure: a line that draws itself, larger than the rest."""

    return lambda: ui.label(value).classes("stats-tile-count")


def cards(stats: Statistics) -> list:
    """
    The summary as (name, [lines]) pairs, for summary_cards(): what is
    counted for the whole transcript, each with a line that says what it is.
    What is said of each speaker is in the bars and the table.
    """

    length = clock(stats.length_seconds)
    of_length = (
        f"Media length: {length}"
        if stats.length_basis == LENGTH_MEDIA
        else f"Transcript ends at {length}"
    )

    return [
        (
            "Speaking time",
            [
                figure_line(clock(stats.speaking_seconds)),
                "Each speaker's time added up",
                of_length,
            ],
        ),
        (
            "Turns",
            [
                figure_line(integer(stats.turns)),
                "A turn lasts until another speaker takes over",
            ],
        ),
        (
            "Overlapping speech",
            [
                figure_line(clock(stats.overlap_seconds)),
                "Two or more speaking at the same time",
            ],
        ),
        (
            "Without transcribed speech",
            [
                figure_line(clock(stats.no_speech_seconds)),
                "Silence, music, noise or speech not in the transcript",
            ],
        ),
    ]


def bar_items(stats: Statistics) -> List[tuple]:
    """
    (name, share, figures) for each speaker's share of the speaking time:
    the figure beside a bar is the share itself, since the time is in the
    table and a bar carries one value.
    """

    return [(row.label, row.time_share, percent(row.time_share)) for row in stats.rows]


def section() -> ui.column:
    """A heading and what it is about, close together; sections are apart."""

    return ui.column().classes("speaker-stats-section w-full")


def draw(stats: Statistics) -> None:
    """
    The statistics in the slot that is open: a sentence, cards, the bars,
    the table and what to know when reading them. Empty or untimed
    transcripts say so and leave out what there is nothing to draw of.
    """

    ui.label(summary_sentence(stats)).classes("speaker-stats-sentence")

    if not stats.paragraphs:
        return

    summary_cards(cards(stats))

    with section():
        if stats.speaking_seconds > 0:
            heading(SHARE_HEADING)

            # A picture: the table says the same in words and numbers.
            with ui.element("div").classes("w-full").props('aria-hidden="true"'):
                ui.html(share_bars(bar_items(stats)), sanitize=False).classes("w-full")
        else:
            ui.label(NOTHING_MEASURABLE).classes("speaker-stats-sentence")

    with section():
        heading("Per speaker")

        # The region scrolls sideways where the table is wider than the card
        # (1.4.10) and can be reached with the keyboard; its caption names it.
        ui.html(
            '<div class="chart-data chart-table">'
            + table_region(
                TABLE_CAPTION,
                TABLE_HEADERS,
                table_rows(stats),
                numeric=range(1, len(TABLE_HEADERS)),
            )
            + "</div>",
            sanitize=False,
        ).classes("w-full")

    with section():
        heading(ABOUT_HEADING)

        ui.label(ABOUT[0]).classes("speaker-stats-note")

        # Where this transcript is not as the paragraph above assumes.
        for line in basis_notes(stats):
            ui.label(line).classes("speaker-stats-note")

        ui.label(ABOUT[1]).classes("speaker-stats-note")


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
