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
The speaker statistics dialog (#215): what its cards and bars say, and how it
is put on the page. The calculation is tested in test_speaker_stats.py; what
is drawn is checked here from the functions that decide it and from the
source, as the page's other tests do.
"""

import pathlib
import re

from utils.bar_chart import share_bars
from utils.speaker_stats import (
    BASIS_TEXT,
    LENGTH_TEXT,
    LIMITATIONS,
    METHOD,
    basis_notes,
    notes,
    speaker_statistics,
)
from utils.speaker_stats_view import FAILED, TITLE, bar_items, cards

ROOT = pathlib.Path(__file__).resolve().parent.parent
VIEW = (ROOT / "utils" / "speaker_stats_view.py").read_text()
PAGE = (ROOT / "pages" / "srt.py").read_text()
STYLES = (ROOT / "utils" / "styles.py").read_text()


class Paragraph:
    def __init__(self, speaker, text, start, end):
        self.speaker = speaker
        self.text = text
        self._start = start
        self._end = end

    def get_start_seconds(self):
        return self._start

    def get_end_seconds(self):
        return self._end


def stats_of(*paragraphs, media=None):
    return speaker_statistics(list(paragraphs), lambda caption: (), media)


def card(all_cards, name):
    return next(lines for title, lines in all_cards if title == name)


def written(lines):
    return [line for line in lines if isinstance(line, str)]


class TestTheCards:
    def test_six_cards_in_a_fixed_order(self):
        stats = stats_of(Paragraph("A", "one two", 0.0, 10.0), Paragraph("B", "three", 10.0, 20.0), media=30.0)

        assert [name for name, _ in cards(stats)] == [
            "Speakers",
            "Turns",
            "Words",
            "Speaking time",
            "Overlapping speech",
            "Without transcribed speech",
        ]

    def test_every_card_leads_with_its_figure(self):
        stats = stats_of(Paragraph("A", "one two", 0.0, 10.0), media=30.0)

        for name, lines in cards(stats):
            assert callable(lines[0]), name

    def test_the_words_card_gives_the_pace_where_there_is_one(self):
        stats = stats_of(Paragraph("A", "one two three four five six", 0.0, 6.0), media=6.0)

        # 6 words in 6 seconds.
        assert written(card(cards(stats), "Words")) == ["60 words per minute"]

    def test_no_pace_where_nothing_is_timed(self):
        stats = stats_of(Paragraph("A", "one two", None, None))

        assert written(card(cards(stats), "Words")) == []

    def test_the_length_is_said_to_be_the_recordings_when_it_is_known(self):
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0), media=125.0)

        assert written(card(cards(stats), "Speaking time")) == ["in a recording of 2:05"]

    def test_and_the_transcripts_when_it_is_not(self):
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0))

        assert written(card(cards(stats), "Speaking time")) == ["in a transcript that ends at 0:10"]

    def test_the_time_without_speech_is_not_called_silence(self):
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0), media=30.0)

        lines = written(card(cards(stats), "Without transcribed speech"))

        assert lines == ["not the same as silence"]

    def test_overlap_is_said_to_count_for_each_speaker(self):
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0), Paragraph("B", "two", 5.0, 15.0), media=20.0)

        assert written(card(cards(stats), "Overlapping speech")) == ["counted in full for each speaker in it"]


class TestTheBars:
    def test_a_bar_for_each_speaker_most_time_first(self):
        stats = stats_of(Paragraph("Few", "x", 0.0, 10.0), Paragraph("Many", "y", 10.0, 40.0), media=40.0)

        items = bar_items(stats)

        assert [name for name, _, _ in items] == ["Many", "Few"]

    def test_the_figures_are_the_time_and_the_share(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 30.0), Paragraph("B", "y", 30.0, 40.0), media=40.0)

        assert [figures for _, _, figures in bar_items(stats)] == [
            "0:30 · 75.0 %",
            "0:10 · 25.0 %",
        ]

    def test_the_share_is_the_one_the_table_gives(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 30.0), Paragraph("B", "y", 30.0, 40.0), media=40.0)

        assert [share for _, share, _ in bar_items(stats)] == [row.time_share for row in stats.rows]

    def test_a_paragraph_of_nobodys_is_a_row_with_its_own_name(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 10.0), Paragraph(None, "y", 10.0, 15.0), media=15.0)

        assert [name for name, _, _ in bar_items(stats)] == ["A", "No speaker"]

    def test_they_draw_as_bars(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 10.0), Paragraph("B", "y", 10.0, 20.0), media=20.0)

        markup = share_bars(bar_items(stats))

        assert markup.count('class="share-bar-row"') == 2
        assert "width: 50.0%" in markup


class TestWhatItSays:
    def test_the_basis_notes_are_the_start_of_the_notes(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 10.0), media=20.0)

        assert notes(stats) == [*basis_notes(stats), *METHOD, *LIMITATIONS]

    def test_the_basis_says_where_the_time_comes_from_and_what_it_is_measured_against(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 10.0), media=20.0)

        lines = basis_notes(stats)

        assert lines[0] == BASIS_TEXT[stats.basis]
        assert lines[-1].endswith(LENGTH_TEXT[stats.length_basis] + ".")

    def test_paragraphs_with_no_timing_are_counted_in_the_basis(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 10.0), Paragraph("B", "y", None, None), media=20.0)

        assert any("1 paragraph had no timing" in line for line in basis_notes(stats))

    def test_the_limits_say_these_are_estimates_and_not_an_assessment_of_anyone(self):
        text = " ".join(LIMITATIONS)

        assert "estimates" in text and "not an assessment" in text


class TestOnThePage:
    def test_the_button_is_for_transcriptions_only(self):
        at = PAGE.index("speaker_statistics = SpeakerStatisticsDialog(editor)")
        before = PAGE[PAGE.rindex("\n", 0, PAGE.rindex("if ", 0, at)) :at]

        assert 'if data_format != "srt":' in before

    def test_it_is_an_icon_with_a_name_and_a_tooltip(self):
        block = PAGE[PAGE.index("speaker_statistics = SpeakerStatisticsDialog(editor)") :][:600]

        assert 'icon="sym_o_bar_chart"' in block
        assert 'aria-label="Speaker statistics"' in block
        assert '.tooltip("Speaker statistics")' in block
        assert '"editor-btn editor-icon"' in block

    def test_it_follows_information_in_the_same_toolbar(self):
        info = PAGE.index('.tooltip("Information")')
        new = PAGE.index("SpeakerStatisticsDialog(editor)")
        settings = PAGE.index('ui.button(icon="settings")')

        assert info < new < settings

    def test_the_dialog_is_named_and_has_an_h2(self):
        assert "aria-label=\"{TITLE}\"" in VIEW
        assert TITLE == "Speaker statistics"
        assert '.props("role=heading aria-level=2")' in VIEW

    def test_sections_are_h3(self):
        assert 'f"role=heading aria-level={level}"' in VIEW
        assert "def heading(text: str, level: int = 3)" in VIEW

    def test_focus_goes_to_close_on_opening(self):
        assert "focus_element(self.close_button)" in VIEW
        assert "self.dialog.on_value_change(self.focus_close_on_open)" in VIEW

    def test_close_stays_in_view(self):
        rule = STYLES[STYLES.index(".speaker-stats-footer {") :][:200]

        assert "position: sticky;" in rule and "bottom: 0;" in rule
        assert "background: var(--color-bg-surface);" in rule

    def test_the_bars_are_a_picture_and_the_table_is_the_content(self):
        assert "aria-hidden=\"true\"" in VIEW
        assert VIEW.index("share_bars(bar_items(stats))") < VIEW.index("shown_table(")
        assert '"Figures per speaker, most speaking time first"' in VIEW

    def test_the_dialog_is_wider_than_the_information_box(self):
        assert "max-width: min(60rem, 96vw) !important;" in STYLES

    def test_sizes_are_rem(self):
        block = STYLES[STYLES.index(".speaker-stats-dialog"): STYLES.index(".speaker-stats-footer")]

        assert not re.findall(r"\d+px", block)

    def test_it_is_worked_out_when_it_opens_and_redrawn_not_added_to(self):
        assert "self.body.clear()" in VIEW
        assert re.search(r"def open\(self\) -> None:\n\s+self\.refresh\(\)\n\s+self\.dialog\.open\(\)", VIEW)

    def test_a_failure_is_said_in_words_and_logs_no_text(self):
        assert "logger.warning(" in VIEW and "type(error).__name__" in VIEW
        assert 'role="alert"' in VIEW
        assert FAILED == "The speaker statistics could not be worked out."
        assert "exc_info" not in VIEW and "logger.exception" not in VIEW

    def test_nothing_a_reader_types_goes_into_the_page_unescaped(self):
        # Every ui.html here is the output of share_bars()/shown_table(),
        # which escape, or fixed text escaped in place.
        for call in re.findall(r"ui\.html\(\n?\s*([^\n]+)", VIEW):
            assert "share_bars(" in call or "shown_table(" in call or call.startswith(("'<details", '"<details')), call
        assert "v-html" not in VIEW

    def test_no_request_is_made(self):
        assert "httpx" not in VIEW and "requests" not in VIEW
