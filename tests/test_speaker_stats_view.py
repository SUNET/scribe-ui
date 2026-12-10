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
from dataclasses import replace
from datetime import date

from utils.bar_chart import share_bars
from utils.chart_tables import CHART_STYLES, table_region
from utils.settings import get_settings
from utils.speaker_stats import (
    about_dialog,
    about_file,
    ABOUT_HEADING,
    TABLE_HEADERS,
    basis_notes,
    notes,
    speaker_statistics,
)
from utils.speaker_stats_view import (
    FAILED,
    SHARE_HEADING,
    TABLE_CAPTION,
    TITLE,
    bar_items,
    cards,
)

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
    def test_three_cards_in_a_fixed_order(self):
        # The two that are about time first, side by side, then the count.
        stats = stats_of(Paragraph("A", "one two", 0.0, 10.0), Paragraph("B", "three", 10.0, 20.0), media=30.0)

        assert [name for name, _ in cards(stats)] == [
            "Speaking time",
            "Without transcribed speech",
            "Turns",
        ]

    def test_what_is_in_the_sentence_and_the_table_is_not_a_card_as_well(self):
        # Speakers and words are in the sentence and the table, and the pace
        # is in the table: a card each repeated them.
        stats = stats_of(Paragraph("A", "one two", 0.0, 10.0), media=30.0)

        names = [name for name, _ in cards(stats)]

        assert "Speakers" not in names and "Words" not in names

    def test_every_card_leads_with_its_figure(self):
        stats = stats_of(Paragraph("A", "one two", 0.0, 10.0), media=30.0)

        for name, lines in cards(stats):
            assert callable(lines[0]), name

    def test_the_figure_is_the_sites_own_card_figure(self):
        assert 'classes("stats-tile-count")' in VIEW
        assert "speaker-stats-figure" not in VIEW + STYLES

    def test_every_card_says_what_its_figure_is(self):
        stats = stats_of(Paragraph("A", "one two", 0.0, 10.0), media=30.0)

        for name, lines in cards(stats):
            assert written(lines), name

    def test_speaking_time_is_each_speakers_added_up_and_gives_the_media_length(self):
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0), media=125.0)

        assert written(card(cards(stats), "Speaking time")) == [
            "Sum of all speakers' speaking time",
            "Media length: 2:05",
        ]

    def test_without_a_media_length_it_says_where_the_transcript_ends(self):
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0))

        assert written(card(cards(stats), "Speaking time")) == [
            "Sum of all speakers' speaking time",
            "Transcript ends at 0:10",
        ]

    def test_a_turn_lasts_until_another_speaker_takes_over(self):
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0), Paragraph("B", "two", 10.0, 20.0))

        assert written(card(cards(stats), "Turns")) == ["A turn lasts until another speaker takes over"]

    def test_the_time_without_speech_can_be_silence_and_the_card_does_not_say_it_cannot(self):
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0), media=30.0)

        lines = written(card(cards(stats), "Without transcribed speech"))

        assert lines == ["Silence, music, noise or speech not in the transcript"]
        assert not any("not silence" in line.lower() or "not the same as silence" in line.lower() for line in lines)

    def test_overlap_is_not_a_card_while_the_transcripts_cannot_show_it(self):
        # One speaker per word, so it would read 0:00 and mislead (AGENTS.md).
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0), Paragraph("B", "two", 5.0, 15.0), media=20.0)

        assert "Overlapping speech" not in [name for name, _ in cards(stats)]

    def test_no_card_uses_a_word_the_site_keeps_for_something_else(self):
        # "Recording" is the original recording on this site; a file's length is its media length.
        stats = stats_of(Paragraph("A", "one", 0.0, 10.0), media=125.0)
        text = " ".join(line for _, lines in cards(stats) for line in written(lines)).lower()

        assert "recording" not in text

    def test_the_turns_are_written_as_the_page_writes_numbers(self):
        paragraphs = [Paragraph("A" if i % 2 else "B", "x", float(i), float(i) + 1) for i in range(1200)]
        figure = card(cards(stats_of(*paragraphs)), "Turns")[0]

        assert "1\u00a0200" in figure.__closure__[0].cell_contents


class TestTheBars:
    def test_a_bar_for_each_speaker_most_time_first(self):
        stats = stats_of(Paragraph("Few", "x", 0.0, 10.0), Paragraph("Many", "y", 10.0, 40.0), media=40.0)

        items = bar_items(stats)

        assert [name for name, _, _ in items] == ["Many", "Few"]

    def test_the_figure_beside_a_bar_is_its_share_and_nothing_else(self):
        # One value to a bar: the time is in the table.
        stats = stats_of(Paragraph("A", "x", 0.0, 30.0), Paragraph("B", "y", 30.0, 40.0), media=40.0)

        assert [figures for _, _, figures in bar_items(stats)] == [
            "75.0\u00a0%",
            "25.0\u00a0%",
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
    def test_what_the_figures_are_comes_first_then_the_note_on_this_transcript_then_how_to_read(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 10.0), media=20.0)
        what_they_are, how_to_read = about_file()

        assert notes(stats) == [what_they_are, *basis_notes(stats), how_to_read]
        assert about_dialog()[0].startswith("These figures are calculated automatically")
        assert what_they_are.startswith("These figures were calculated automatically")

    def test_both_say_the_figures_are_estimates_and_not_a_judgement_of_anyone(self):
        for what_they_are, _ in (about_dialog(), about_file()):
            assert "estimates" in what_they_are and "carry over" in what_they_are
            assert "not anyone's behaviour" in what_they_are

    def test_the_dialog_names_neither_the_service_nor_a_day(self):
        said = " ".join(about_dialog())

        assert get_settings().SERVICE_NAME not in said
        assert not re.search(r"\d{4}-\d{2}-\d{2}", said)

    def test_a_file_names_the_service_in_full_and_the_day_it_was_made(self, monkeypatch):
        from utils import speaker_stats

        assert speaker_stats.service_name() == get_settings().SERVICE_NAME

        what_they_are, _ = about_file(date(2026, 12, 5))

        assert f"by {get_settings().SERVICE_NAME} on 2026-12-05." in what_they_are

        monkeypatch.setattr(speaker_stats, "service_name", lambda: "Någon Tjänst")

        assert f"by Någon Tjänst on {date.today().isoformat()}." in speaker_stats.about_file()[0]

    def test_a_file_says_as_edited_only_where_the_text_was_edited(self):
        name = get_settings().SERVICE_NAME

        assert about_file(edited=True)[1].startswith(f"Word counts are of the text as edited in {name} at the time of the export.")
        assert about_file(edited=False)[1].startswith("Word counts are of the text at the time of the export.")
        assert about_file()[1] == about_file(edited=False)[1]

    def test_the_notes_of_a_file_follow_whether_the_text_was_edited(self):
        plain = stats_of(Paragraph("A", "x", 0.0, 10.0), media=20.0)

        assert "as edited" not in " ".join(notes(plain))
        assert "as edited in" in " ".join(notes(replace(plain, edited=True)))

    def test_the_texts_use_no_word_of_the_code(self):
        said = " ".join([*about_dialog(), *about_file()]).lower()

        for word in ("diaris", "timings", "speaker labels", "recording", "basis", "segment", "measured from", "overlap"):
            assert word not in said, word

    def test_a_note_is_added_only_where_this_transcript_is_not_the_usual(self):
        # No word timings here, so the speaking time is from the paragraphs.
        stats = stats_of(Paragraph("A", "x", 0.0, 10.0), media=20.0)

        assert len(basis_notes(stats)) == 1
        assert basis_notes(stats)[0].startswith("This transcript has no word-level timestamps")
        assert "where each paragraph starts and ends, pauses inside it included" in basis_notes(stats)[0]
        assert "media has no timing" not in basis_notes(stats)[0]

    def test_some_paragraphs_with_and_some_without_word_timing_say_so_of_those(self):
        from utils.speaker_stats import BASIS_MIXED, BASIS_TEXT

        assert BASIS_TEXT[BASIS_MIXED].startswith("For some paragraphs the transcript has no word-level timestamps.")
        assert "Their speaking time is taken from where the paragraph starts and ends." in BASIS_TEXT[BASIS_MIXED]

    def test_paragraphs_with_no_timing_are_said_to_be_left_out(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 10.0), Paragraph("B", "y", None, None), media=20.0)

        assert "1 paragraph has no start or end time, so it is left out of all time figures." in basis_notes(stats)

    def test_the_files_say_these_are_estimates_and_not_a_judgement_of_anyone(self):
        stats = stats_of(Paragraph("A", "x", 0.0, 10.0), media=20.0)
        text = " ".join(notes(stats))

        assert "estimates worked out from the transcript" in text and "carry over" in text
        assert "They describe the transcript, not anyone's behaviour." in text
        assert "diaris" not in text.lower() and "audio" not in text

    def test_nothing_to_measure_is_said_in_plain_words(self):
        from utils.speaker_stats_view import NOTHING_MEASURABLE

        assert NOTHING_MEASURABLE == "The transcript has no times, so speaking time cannot be worked out."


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
        rule = STYLES[STYLES.index(".speaker-stats-footer {") :][:600]
        rule = rule[: rule.index("}")]

        assert "position: sticky;" in rule and "bottom: 0;" in rule
        # The card's own colour: opaque for what scrolls under it, and the same
        # in both themes (a token for the page's surface was a darker band in
        # the dark theme, where the card is the alternate surface).
        assert "background: inherit;" in rule
        assert "var(--color-bg-surface)" not in rule

    def test_nothing_scrolls_past_under_close(self):
        """
        A sticky footer stops at the edge of what it scrolls in, minus that
        element's padding: with the card's own 1rem below it, the text went by
        through that 1rem, under Close. The space is the footer's instead.
        """

        card = STYLES[STYLES.index(".speaker-stats-dialog .speaker-stats-card {") :]
        card = card[: card.index("}")]
        footer = STYLES[STYLES.index(".speaker-stats-footer {") :]
        footer = footer[: footer.index("\n    }")]

        assert "padding-bottom: 0;" in card
        assert "padding-bottom: 1rem;" in footer
        # Two classes: the card's own padding is a rule of one, and an equal
        # rule would be settled by which style sheet comes last.
        assert STYLES.count(".speaker-stats-dialog .speaker-stats-card {") == 1

    def test_the_bars_are_a_picture_and_the_table_is_the_content(self):
        assert "aria-hidden=\"true\"" in VIEW
        assert VIEW.index("share_bars(bar_items(stats))") < VIEW.index("table_region(")
        assert TABLE_CAPTION == "Figures per speaker, most speaking time first"

    def test_the_table_is_in_a_region_that_scrolls_and_can_be_reached(self):
        # shown_table() left the region out (1.4.10): a table wider than the card pushed the dialog.
        assert "table_region(" in VIEW and "shown_table" not in VIEW
        markup = table_region(TABLE_CAPTION, TABLE_HEADERS, [["A"] + ["1"] * 9], numeric=range(1, 10))

        assert markup.startswith('<div class="chart-scroll" role="region" tabindex="0" ')
        assert f'aria-label="{TABLE_CAPTION}"' in markup
        assert markup.count("<div") == markup.count("</div>")
        assert markup.endswith("</div>")

    def test_headers_may_break_between_words_but_a_row_and_its_figures_do_not(self):
        rule = STYLES[STYLES.index(".speaker-stats-body .chart-scroll thead th {") :][:200]

        assert "white-space: normal;" in rule
        # The region's own rule keeps the rest on a line (chart_tables.CHART_STYLES).
        assert ".chart-scroll td" in CHART_STYLES and "white-space: nowrap;" in CHART_STYLES

    def test_the_sections_are_a_heading_and_what_it_is_about_close_together(self):
        assert "def section()" in VIEW
        assert VIEW.count("with section():") == 3
        assert ".speaker-stats-section {\n        gap: 0.5rem;" in STYLES
        assert ".speaker-stats-body {\n        gap: 2rem;" in STYLES

    def test_the_table_sits_as_close_under_its_heading_as_the_bars_and_the_notes(self):
        # Measured in the running dialog: from the heading's text to the first
        # text of what follows, 12 px for the bars and 13 for the notes, and
        # 17 for the table with its own 0.5rem margin and the header cells'
        # 0.25rem of padding on top.
        table = STYLES[STYLES.index(".speaker-stats-body .chart-data table {") :][:80]
        head = STYLES[STYLES.index(".speaker-stats-body .chart-data thead th {") :][:80]

        assert "margin-top: 0;" in table
        assert "padding-top: 0;" in head

    def test_the_last_row_of_the_table_is_set_apart_as_the_one_that_sums_up(self):
        assert "total_row=True" in VIEW
        markup = table_region(TABLE_CAPTION, TABLE_HEADERS, [["A"] + ["1"] * 9, ["All speakers"] + ["2"] * 9], numeric=range(1, 10), total_row=True)

        assert markup.count('<tr class="chart-total">') == 1
        assert markup.index('<tr class="chart-total"><th scope="row">All speakers</th>') > markup.index("<th scope=\"row\">A</th>")
        rule = CHART_STYLES[CHART_STYLES.index(".chart-data tr.chart-total th,") :][:400]
        assert "font-weight: 700;" in rule
        assert "border-top: 2px solid var(--color-text-primary);" in rule
        assert "border-bottom: none;" in rule

    def test_a_table_without_the_option_is_as_it_was(self):
        markup = table_region(TABLE_CAPTION, TABLE_HEADERS, [["A"] + ["1"] * 9], numeric=range(1, 10))

        assert "chart-total" not in markup

    def test_the_cards_are_three_across_where_the_body_has_room(self):
        # The width of the body decides (a container query), in rem so that a
        # larger text size gives way to one column sooner.
        assert ".speaker-stats-body {\n        container-type: inline-size;" in STYLES
        query = STYLES[STYLES.index("@container (min-width: 39rem) {") :][:200]

        assert ".speaker-stats-body .stats-tiles {" in query
        assert "grid-template-columns: repeat(3, minmax(0, 1fr));" in query

    def test_otherwise_they_are_one_above_the_other_never_two_and_one(self):
        rule = STYLES[STYLES.index(".speaker-stats-body .stats-tiles {") :][:600]
        rule = rule[: rule.index("}")]

        assert "grid-template-columns: minmax(0, 1fr);" in rule
        assert "auto-fit" not in rule
        assert "repeat(2" not in STYLES[STYLES.index(".speaker-stats-body {") :][:1200]

    def test_the_cards_take_the_width_of_the_dialog_though_the_body_is_a_column(self):
        # The body is ui.column(), which is a flex column with align-items:
        # flex-start: a child without a width is as wide as its longest line,
        # and an auto-fit grid in it then has room for one column (seen in the
        # real page, not in a plain block).
        assert 'ui.column().classes("speaker-stats-body w-full")' in VIEW
        rule = STYLES[STYLES.index(".speaker-stats-body .stats-tiles {") :][:600]
        rule = rule[: rule.index("}")]
        assert "width: 100%;" in rule

    def test_three_columns_fit_at_the_width_they_are_asked_for(self):
        # 12.5rem for a card and two gaps of 0.75rem: the query's 39rem
        # leaves each of the three that, and the dialog (at most 60rem, less
        # 1rem of padding each side) has the room.
        assert (39 - 2 * 0.75) / 3 >= 12.5
        assert 60 - 2 >= 39

    def test_reading_text_keeps_to_a_line_a_reader_can_follow_and_the_sentence_does_not_orphan_a_word(self):
        note = STYLES[STYLES.index(".speaker-stats-note {") :][:200]
        sentence = STYLES[STYLES.index(".speaker-stats-sentence {") :][:200]

        assert "max-width: 68ch;" in note
        assert "text-wrap: balance;" in STYLES[STYLES.index(".speaker-stats-heading {") :][:250]
        assert "text-wrap: pretty;" in sentence
        assert "max-width" not in sentence

    def test_how_the_figures_are_worked_out_is_not_in_the_dialog(self):
        assert "<details" not in VIEW
        assert ABOUT_HEADING == "Notes"
        assert SHARE_HEADING == "Each speaker's share of the speaking time"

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
        # Every ui.html here is the output of share_bars() or table_region(),
        # which escape, around fixed markup.
        calls = re.findall(r"ui\.html\(\n?\s*([^\n]+)", VIEW)

        assert len(calls) == 2
        for call in calls:
            assert "share_bars(" in call or "chart-data chart-table" in call, call
        assert "table_region(" in VIEW
        assert "v-html" not in VIEW

    def test_no_request_is_made(self):
        assert "httpx" not in VIEW and "requests" not in VIEW
