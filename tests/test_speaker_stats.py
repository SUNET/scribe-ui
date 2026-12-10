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
Speaker statistics (#215): how the figures are worked out, that they follow
the transcript as it is corrected, that nothing is dropped, and how they are
written. Pure functions and the editor's own paragraphs; no page is needed.
"""

import csv
import inspect
import io
import json

import pytest

from utils.caption import SRTCaption
from utils.speaker_stats import (
    about_file,
    NO_SPEAKER_LABEL,
    SPEECH_GAP,
    TABLE_HEADERS,
    basis_notes,
    count,
    csv_cell,
    editor_statistics,
    integer,
    length_line,
    merge,
    notes,
    number,
    percent,
    speaker_key,
    speaker_statistics,
    statistics_csv,
    statistics_text,
    summary_sentence,
    table_rows,
    text_was_edited,
    totals_lines,
)
from utils.srt import SRTEditor


class Paragraph:
    """
    What the calculation reads of a paragraph, without an editor.
    """

    def __init__(self, speaker, text, start, end):
        self.speaker = speaker
        self.text = text
        self._start = start
        self._end = end

    def get_start_seconds(self):
        return self._start

    def get_end_seconds(self):
        return self._end


def words(*spans):
    return [{"t": f"w{i}", "s": s, "e": e} for i, (s, e) in enumerate(spans)]


def row_of(stats, speaker):
    return next(row for row in stats.rows if row.speaker == speaker)


class TestTurns:
    def test_a_turn_is_a_run_of_paragraphs_by_one_speaker(self):
        stats = speaker_statistics(
            [
                Paragraph("A", "one two", 0, 2),
                Paragraph("A", "three", 2, 3),
                Paragraph("B", "four", 3, 4),
                Paragraph("A", "five", 4, 5),
            ]
        )

        assert row_of(stats, "A").turns == 2
        assert row_of(stats, "B").turns == 1
        assert stats.turns == 3

    def test_splitting_a_paragraph_does_not_add_a_turn(self):
        whole = speaker_statistics([Paragraph("A", "one two three four", 0, 4)])
        split = speaker_statistics(
            [Paragraph("A", "one two", 0, 2), Paragraph("A", "three four", 2, 4)]
        )

        assert whole.turns == split.turns == 1
        assert whole.words == split.words == 4

    def test_a_speaker_who_comes_back_has_two(self):
        stats = speaker_statistics(
            [Paragraph("A", "a", 0, 1), Paragraph("B", "b", 1, 2), Paragraph("A", "c", 2, 3)]
        )

        assert row_of(stats, "A").turns == 2

    def test_nothing_gives_nothing(self):
        stats = speaker_statistics([])

        assert stats.rows == () and stats.turns == 0 and stats.words == 0
        assert stats.speaking_seconds == 0 and stats.no_speech_seconds == 0
        assert stats.words_per_minute is None and stats.words_per_turn is None


class TestWords:
    def test_words_are_those_of_the_text_as_it_is(self):
        stats = speaker_statistics([Paragraph("A", "  one   two\nthree ", 0, 3)])

        assert stats.words == 3

    def test_the_count_is_the_editors_reading_speed_count(self):
        text = "a  b\tc\nd"

        assert speaker_statistics([Paragraph("A", text, 0, 1)]).words == len(text.split())

    def test_shares_of_words_and_turns(self):
        stats = speaker_statistics(
            [Paragraph("A", "a b c", 0, 3), Paragraph("B", "d", 3, 4)]
        )

        assert row_of(stats, "A").word_share == pytest.approx(0.75)
        assert row_of(stats, "B").word_share == pytest.approx(0.25)
        assert row_of(stats, "A").turn_share == pytest.approx(0.5)

    def test_words_per_turn(self):
        stats = speaker_statistics(
            [Paragraph("A", "a b", 0, 2), Paragraph("A", "c d", 2, 4), Paragraph("B", "e", 4, 5)]
        )

        assert row_of(stats, "A").words_per_turn == 4
        assert row_of(stats, "B").words_per_turn == 1
        assert stats.words_per_turn == pytest.approx(5 / 2)


class TestSpeakingTime:
    def timed(self, mapping):
        return lambda caption: mapping.get(id(caption), ())

    def test_it_is_from_the_word_timings(self):
        first = Paragraph("A", "x y", 0, 10)
        second = Paragraph("B", "z", 10, 20)
        stats = speaker_statistics(
            [first, second],
            self.timed(
                {id(first): words((1.0, 2.0), (2.1, 3.0)), id(second): words((11.0, 12.0))}
            ),
        )

        # Not the paragraphs' own ten seconds each.
        assert row_of(stats, "A").seconds == pytest.approx(2.0)
        assert row_of(stats, "B").seconds == pytest.approx(1.0)
        assert stats.basis == "words"

    def test_words_less_than_the_gap_apart_are_one_stretch(self):
        paragraph = Paragraph("A", "x y z", 0, 10)
        stats = speaker_statistics(
            [paragraph],
            self.timed({id(paragraph): words((0.0, 1.0), (1.25, 2.0), (2.35, 3.0))}),
        )

        # 1.0 -> 1.25 is under the gap and is joined; 2.0 -> 2.35 is over it.
        assert SPEECH_GAP == 0.3
        assert row_of(stats, "A").seconds == pytest.approx(2.0 + 0.65)

    def test_the_same_gap_as_the_strip_under_the_video(self):
        assert inspect.signature(SRTEditor.speech_runs).parameters["gap"].default == SPEECH_GAP

    def test_a_paragraph_with_no_timed_words_uses_its_own_times(self):
        stats = speaker_statistics([Paragraph("A", "x", 2.0, 5.0)])

        assert row_of(stats, "A").seconds == pytest.approx(3.0)
        assert stats.basis == "paragraphs"

    def test_a_mixture_says_so(self):
        timed = Paragraph("A", "x", 0, 10)
        bare = Paragraph("B", "y", 10, 12)
        stats = speaker_statistics(
            [timed, bare], self.timed({id(timed): words((1.0, 2.0))})
        )

        assert stats.basis == "mixed"
        assert row_of(stats, "B").seconds == pytest.approx(2.0)

    def test_a_paragraph_with_no_timing_at_all_is_counted_and_has_no_time(self):
        stats = speaker_statistics(
            [Paragraph("A", "x y", 3.0, 3.0), Paragraph("A", "z", 3.0, 4.0)]
        )

        assert stats.untimed_paragraphs == 1
        assert stats.words == 3
        assert row_of(stats, "A").seconds == pytest.approx(1.0)

    def test_a_speakers_own_overlapping_paragraphs_count_once(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 0, 5), Paragraph("A", "y", 3, 8)]
        )

        assert row_of(stats, "A").seconds == pytest.approx(8.0)

    @pytest.mark.parametrize("bad", ["inf", "-inf", "nan", float("inf"), None, "x"])
    def test_a_time_that_is_not_a_number_is_left_out(self, bad):
        paragraph = Paragraph("A", "x y", 0, 10)
        stats = speaker_statistics(
            [paragraph],
            lambda caption: [
                {"t": "x", "s": 1.0, "e": 2.0},
                {"t": "y", "s": bad, "e": 5.0},
            ],
        )

        assert row_of(stats, "A").seconds == pytest.approx(1.0)

    def test_an_end_before_a_start_is_left_out(self):
        paragraph = Paragraph("A", "x", 0, 10)
        stats = speaker_statistics(
            [paragraph], lambda caption: [{"t": "x", "s": 5.0, "e": 4.0}]
        )

        # No usable word: the paragraph's own times instead.
        assert stats.basis == "paragraphs"
        assert row_of(stats, "A").seconds == pytest.approx(10.0)

    def test_words_per_minute(self):
        paragraph = Paragraph("A", " ".join(["w"] * 30), 0, 30)
        stats = speaker_statistics([paragraph])

        assert row_of(stats, "A").words_per_minute == pytest.approx(60.0)
        assert stats.words_per_minute == pytest.approx(60.0)

    def test_no_time_gives_no_rate(self):
        stats = speaker_statistics([Paragraph("A", "x", 1.0, 1.0)])

        assert row_of(stats, "A").words_per_minute is None
        assert row_of(stats, "A").time_share is None


class TestOverlap:
    def test_each_speaker_keeps_the_whole_of_their_time(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 0, 10), Paragraph("B", "y", 6, 12)]
        )

        assert row_of(stats, "A").seconds == pytest.approx(10.0)
        assert row_of(stats, "B").seconds == pytest.approx(6.0)
        assert stats.overlap_seconds == pytest.approx(4.0)

    def test_shares_are_of_the_sum_and_add_up_to_one(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 0, 10), Paragraph("B", "y", 6, 12)]
        )

        assert sum(row.time_share for row in stats.rows) == pytest.approx(1.0)
        assert stats.speaking_seconds == pytest.approx(16.0)

    def test_touching_is_not_overlapping(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 0, 5), Paragraph("B", "y", 5, 9)]
        )

        assert stats.overlap_seconds == 0

    def test_three_at_once_is_one_stretch_of_overlap(self):
        stats = speaker_statistics(
            [
                Paragraph("A", "x", 0, 10),
                Paragraph("B", "y", 2, 8),
                Paragraph("C", "z", 4, 6),
            ]
        )

        assert stats.overlap_seconds == pytest.approx(6.0)


class TestTimeWithoutTranscribedSpeech:
    def test_it_is_the_length_less_the_time_anyone_speaks(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 0, 10), Paragraph("B", "y", 6, 12)],
            media_seconds=20.0,
        )

        # Anyone speaks from 0 to 12, overlap counted once.
        assert stats.no_speech_seconds == pytest.approx(8.0)
        assert stats.length_basis == "media"

    def test_overlap_does_not_count_twice(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 0, 10), Paragraph("B", "y", 0, 10)], media_seconds=10.0
        )

        assert stats.no_speech_seconds == 0

    def test_without_the_length_it_is_the_end_of_the_last_paragraph(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 2, 4), Paragraph("B", "y", 6, 9)]
        )

        assert stats.length_basis == "transcript"
        assert stats.length_seconds == pytest.approx(9.0)
        assert stats.no_speech_seconds == pytest.approx(9.0 - 5.0)

    def test_a_length_shorter_than_what_was_said_is_not_believed(self):
        stats = speaker_statistics([Paragraph("A", "x", 0, 10)], media_seconds=4.0)

        assert stats.length_seconds == pytest.approx(10.0)
        assert stats.no_speech_seconds == 0

    @pytest.mark.parametrize("bad", [0, -3, float("nan"), float("inf"), "x"])
    def test_a_length_that_is_not_one_is_not_used(self, bad):
        stats = speaker_statistics([Paragraph("A", "x", 0, 10)], media_seconds=bad)

        assert stats.length_basis == "transcript"


class TestTurnLength:
    def test_it_runs_from_the_first_start_to_the_last_end(self):
        stats = speaker_statistics(
            [
                Paragraph("A", "x", 0, 4),
                Paragraph("A", "y", 6, 10),
                Paragraph("B", "z", 10, 12),
            ]
        )

        # One turn of A's, 0 to 10, its own pause included.
        assert row_of(stats, "A").average_turn_seconds == pytest.approx(10.0)
        assert row_of(stats, "B").average_turn_seconds == pytest.approx(2.0)

    def test_it_is_averaged_over_the_turns(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 0, 2), Paragraph("B", "y", 2, 3), Paragraph("A", "z", 3, 7)]
        )

        assert row_of(stats, "A").average_turn_seconds == pytest.approx(3.0)

    def test_a_turn_with_no_timing_does_not_pull_it_down(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 0, 4), Paragraph("B", "y", 4, 5), Paragraph("A", "z", 5, 5)]
        )

        assert row_of(stats, "A").turns == 2
        assert row_of(stats, "A").average_turn_seconds == pytest.approx(4.0)


class TestNobodysParagraphs:
    @pytest.mark.parametrize("speaker", [None, "", "   ", "\t\n", 7, object()])
    def test_are_counted_under_a_row_of_their_own(self, speaker):
        stats = speaker_statistics(
            [Paragraph("A", "a b", 0, 2), Paragraph(speaker, "c d e", 2, 5)]
        )

        orphan = row_of(stats, None)

        assert orphan.words == 3 and orphan.turns == 1
        assert orphan.label == NO_SPEAKER_LABEL
        assert stats.words == 5 and stats.turns == 2

    def test_the_row_is_last_whatever_is_said(self):
        stats = speaker_statistics(
            [Paragraph("", "a b c d e f", 0, 20), Paragraph("A", "a", 20, 21)]
        )

        assert [row.speaker for row in stats.rows] == ["A", None]

    def test_a_speaker_called_no_speaker_is_not_the_same(self):
        stats = speaker_statistics(
            [Paragraph(NO_SPEAKER_LABEL, "a", 0, 1), Paragraph("", "b", 1, 2)]
        )

        assert len(stats.rows) == 2
        assert {row.speaker for row in stats.rows} == {NO_SPEAKER_LABEL, None}
        assert stats.speakers == 1

    def test_without_them_there_is_no_such_row(self):
        stats = speaker_statistics([Paragraph("A", "a", 0, 1)])

        assert [row.speaker for row in stats.rows] == ["A"]

    def test_the_key(self):
        assert speaker_key("A") == "A"
        assert speaker_key(" A ") == " A "
        assert speaker_key("  ") is None
        assert speaker_key(None) is None


class TestOrder:
    def test_most_speaking_time_first(self):
        stats = speaker_statistics(
            [Paragraph("A", "a", 0, 2), Paragraph("B", "b", 2, 10), Paragraph("C", "c", 10, 14)]
        )

        assert [row.speaker for row in stats.rows] == ["B", "C", "A"]

    def test_a_tie_goes_to_the_one_who_spoke_first(self):
        stats = speaker_statistics(
            [Paragraph("A", "a", 0, 2), Paragraph("B", "b", 2, 4)]
        )

        assert [row.speaker for row in stats.rows] == ["A", "B"]


class TestMerge:
    def test_joins_what_is_close_and_what_overlaps(self):
        assert merge([(0, 1), (1.2, 2), (5, 6), (5.5, 7)]) == [(0, 2), (5, 7)]

    def test_does_not_need_them_in_order(self):
        assert merge([(5, 6), (0, 1), (1.1, 2)]) == [(0, 2), (5, 6)]


class TestFollowsTheEditor:
    """
    With the editor's own paragraphs: a correction, a rename and a split all
    show in the figures, and the captions are not touched by counting them.
    """

    def editor(self):
        editor = SRTEditor("id", "txt", "f")
        editor.data_format = "txt"

        for index, (speaker, text, start, end) in enumerate(
            [
                ("Speaker 1", "Hello there my friend.", 0.0, 4.0),
                ("Speaker 2", "Hi.", 4.0, 5.0),
                ("Speaker 1", "How are you today.", 5.0, 9.0),
            ]
        ):
            editor.captions.append(
                SRTCaption(
                    index + 1,
                    editor.seconds_to_timestamp(start),
                    editor.seconds_to_timestamp(end),
                    text,
                    speaker=speaker,
                )
            )

        editor.load_words(
            {
                "version": 1,
                "words": [
                    {"t": "Hello", "s": 0.0, "e": 0.5},
                    {"t": "there", "s": 0.6, "e": 1.0},
                    {"t": "my", "s": 1.1, "e": 1.3},
                    {"t": "friend.", "s": 1.4, "e": 2.0},
                    {"t": "Hi.", "s": 4.2, "e": 4.6},
                    {"t": "How", "s": 5.2, "e": 5.5},
                    {"t": "are", "s": 5.6, "e": 5.8},
                    {"t": "you", "s": 5.9, "e": 6.2},
                    {"t": "today.", "s": 6.3, "e": 7.0},
                ],
            }
        )
        editor.media_seconds = 10.0

        return editor

    def test_the_figures_of_the_editor(self):
        stats = editor_statistics(self.editor())

        one = row_of(stats, "Speaker 1")

        assert one.turns == 2 and one.words == 8
        assert one.seconds == pytest.approx(2.0 + 1.8)
        assert stats.basis == "words"
        assert stats.length_seconds == 10.0

    def test_a_correction_changes_the_words_and_not_the_time(self):
        editor = self.editor()
        before = row_of(editor_statistics(editor), "Speaker 1")

        editor.captions[0].text = "Hello."

        after = row_of(editor_statistics(editor), "Speaker 1")

        assert after.words == before.words - 3
        assert after.seconds == pytest.approx(before.seconds)

    def test_editing_the_text_changes_the_words_and_not_the_time_without_word_timings_too(self):
        # The word counts follow the text and the speaking time the timing
        # (the notes say so); that holds where the time is the paragraph's.
        editor = SRTEditor("id", "txt", "f")
        editor.data_format = "txt"
        editor.captions.append(SRTCaption(1, "00:00:00,000", "00:00:04,000", "a b c", speaker="A"))
        before = editor_statistics(editor)

        editor.captions[0].text = "a b c d e f"
        after = editor_statistics(editor)

        assert (before.words, after.words) == (3, 6)
        assert row_of(after, "A").seconds == row_of(before, "A").seconds == pytest.approx(4.0)

    def test_renaming_a_speaker_moves_the_row(self):
        editor = self.editor()

        for caption in editor.captions:
            if caption.speaker == "Speaker 1":
                caption.speaker = "Maria"

        stats = editor_statistics(editor)

        assert {row.speaker for row in stats.rows} == {"Maria", "Speaker 2"}
        assert row_of(stats, "Maria").words == 8

    def test_giving_a_paragraph_to_the_other_speaker_changes_the_turns(self):
        editor = self.editor()

        editor.captions[1].speaker = "Speaker 1"

        stats = editor_statistics(editor)

        # One run of three paragraphs by one speaker: one turn, and the
        # speaker's time is that of all three paragraphs' words.
        assert stats.turns == 1
        assert row_of(stats, "Speaker 1").turns == 1

    def test_splitting_a_paragraph_keeps_the_turns(self):
        editor = self.editor()
        before = editor_statistics(editor)

        # What a split leaves: one more paragraph by the same speaker.
        first = editor.captions[0]
        editor.captions.insert(
            1,
            SRTCaption(
                99,
                editor.seconds_to_timestamp(2.0),
                first.end_time,
                "my friend.",
                speaker=first.speaker,
            ),
        )
        first.text = "Hello there"
        first.end_time = editor.seconds_to_timestamp(2.0)
        editor.renumber_captions()

        after = editor_statistics(editor)

        assert after.turns == before.turns
        assert after.words == before.words

    def test_counting_does_not_touch_the_captions_or_count_as_a_change(self):
        editor = self.editor()
        kept = [(c.speaker, c.text, c.start_time, c.end_time) for c in editor.captions]

        editor_statistics(editor)

        assert [(c.speaker, c.text, c.start_time, c.end_time) for c in editor.captions] == kept
        assert not editor.has_unsaved_changes()

    def test_an_editor_without_word_timings_or_length(self):
        editor = SRTEditor("id", "txt", "f")
        editor.data_format = "txt"
        editor.captions.append(
            SRTCaption(1, "00:00:00,000", "00:00:04,000", "a b c", speaker="A")
        )

        stats = editor_statistics(editor)

        assert stats.basis == "paragraphs"
        assert stats.length_basis == "transcript"
        assert row_of(stats, "A").seconds == pytest.approx(4.0)


class TestWriting:
    def stats(self):
        return speaker_statistics(
            [
                Paragraph("Maria", "a b c d", 0, 8),
                Paragraph("Ali", "e f", 8, 10),
                Paragraph("Maria", "g", 10, 11),
            ],
            media_seconds=20.0,
        )

    def test_a_percentage_has_one_decimal_half_up_and_a_no_break_space(self):
        assert percent(0.4235) == "42.4 %"
        assert percent(0.425) == "42.5 %"
        assert percent(0.0) == "0.0 %"
        assert percent(1.0) == "100.0 %"
        assert percent(None) == "–"

    def test_the_table_has_a_row_a_speaker_and_one_for_all(self):
        rows = table_rows(self.stats())

        assert [row[0] for row in rows] == ["Maria", "Ali", "All speakers"]
        assert all(len(row) == 10 for row in rows)
        assert rows[-1][2] == percent(1.0)

    def test_the_sentence(self):
        sentence = summary_sentence(self.stats())

        assert "2 speakers" in sentence and "3 turns" in sentence
        assert "Most active speaker: Maria, with 0:09 of speaking time\u00a0(81.8\u00a0%)." in sentence

    def test_the_sentence_names_the_figure_beside_the_time(self):
        # "22:18" alone does not say what it is a time of.
        sentence = summary_sentence(self.stats())

        assert "of speaking time" in sentence

    def test_the_figure_and_its_share_never_part(self):
        # The share is kept with "time", so a break cannot leave "(55.2 %)"
        # on a line of its own: a no-break space before the bracket.
        assert "time\u00a0(" in summary_sentence(self.stats())

    def test_the_sentence_of_nothing(self):
        assert "nothing" in summary_sentence(speaker_statistics([])).lower()

    def test_the_notes_say_what_the_figures_are(self):
        said = " ".join(notes(self.stats()))

        for sentence in about_file():
            assert sentence in said

        assert "not silence" not in said
        assert "estimates" in said
        assert "not from the media itself" in said

    def test_the_notes_say_what_was_not_timed(self):
        stats = speaker_statistics([Paragraph("A", "x y", 3.0, 3.0)])

        said = " ".join(notes(stats))

        assert "1 paragraph has no start or end time, so it is left out of all time figures." in said
        assert "every time" not in said and "had no timing" not in said

    def test_several_paragraphs_with_no_timing_agree_in_number(self):
        stats = speaker_statistics(
            [Paragraph("A", "x", 3.0, 3.0), Paragraph("A", "y", 4.0, 4.0)]
        )

        assert "2 paragraphs have no start or end time, so they are left out of all time figures." in " ".join(
            basis_notes(stats)
        )

    def test_the_files_and_the_dialog_head_the_same_text_alike(self):
        assert "\nNotes\n" in statistics_text(self.stats())
        assert "How to read" not in statistics_text(self.stats())

    def test_the_text_says_what_it_is_and_holds_each_speaker(self):
        text = statistics_text(self.stats())

        assert text.startswith("Speaker statistics")
        assert "Maria" in text and "Ali" in text and "All speakers" in text
        assert "estimates" in text
        assert "Time without transcribed speech" in text

    def test_the_csv_is_a_table_of_numbers_a_spreadsheet_can_read(self):
        rows = list(csv.reader(io.StringIO(statistics_csv(self.stats()))))

        header = rows[0]
        maria = next(r for r in rows if r and r[0] == "Maria")

        assert header[0] == "Speaker" and "Speaking time (s)" in header
        assert maria[header.index("Words")] == "5"
        assert float(maria[header.index("Speaking time (s)")]) == pytest.approx(9.0)
        assert " " not in statistics_csv(self.stats())
        assert any(r and r[0] == "All speakers" for r in rows)
        assert ["Speaking time basis", "paragraphs"] in rows

    def test_the_csv_carries_the_notes(self):
        assert "estimates" in statistics_csv(self.stats())


class TestNumbersAreWrittenAlike:
    """
    One way to write a number, as the activity overview does: a point for
    decimals and a no-break space between thousands, so that "6 000" cannot
    be read as "6,000" or "six" by a reader whose language uses the comma for
    decimals, and cannot break across lines.
    """

    @pytest.mark.parametrize(
        "value, written",
        [
            (0, "0"),
            (7, "7"),
            (999, "999"),
            (1000, "1\u00a0000"),
            (6000, "6\u00a0000"),
            (12345, "12\u00a0345"),
            (1000000, "1\u00a0000\u00a0000"),
        ],
    )
    def test_whole_numbers(self, value, written):
        assert integer(value) == written

    @pytest.mark.parametrize(
        "value, decimals, written",
        [
            (0, 1, "0.0"),
            (94.25, 1, "94.3"),
            (999.95, 1, "1\u00a0000.0"),
            (1234.56, 1, "1\u00a0234.6"),
            (148.4, 0, "148"),
            (12345.5, 0, "12\u00a0346"),
        ],
    )
    def test_decimals_keep_the_point_and_group_only_the_whole_part(self, value, decimals, written):
        assert number(value, decimals) == written

    def test_nothing_to_write_is_a_dash(self):
        assert number(None) == "–"

    def test_a_count_groups_too(self):
        assert count(6000, "word") == "6\u00a0000\u00a0words"
        assert count(1, "turn") == "1\u00a0turn"
        assert count(0, "turn") == "0\u00a0turns"

    def test_the_table_groups_turns_and_words(self):
        stats = speaker_statistics([Paragraph("A", "w " * 1500, 0, 600)])
        row = table_rows(stats)[0]

        assert row[3] == "1\u00a0500"

    def test_the_sentence_groups_the_words(self):
        stats = speaker_statistics([Paragraph("A", "w " * 2500, 0, 600)])

        assert "2\u00a0500\u00a0words" in summary_sentence(stats)

    def test_the_text_file_groups_them_the_same_way(self):
        stats = speaker_statistics([Paragraph("A", "w " * 2500, 0, 600)])

        assert "  Words: 2\u00a0500 (" in statistics_text(stats)
        assert "  Words: 2\u00a0500\n" in statistics_text(stats)

    def test_the_csv_does_not(self):
        # A file for a spreadsheet: plain numbers, nothing it would read as text.
        stats = speaker_statistics([Paragraph("A", "w " * 2500, 0, 600)])
        rows = list(csv.reader(io.StringIO(statistics_csv(stats))))
        header = rows[0]

        assert rows[1][header.index("Words")] == "2500"
        assert "\u00a0" not in statistics_csv(stats)


class TestTheTableHeaders:
    def test_a_share_keeps_its_percent_sign_with_the_word_before_it(self):
        shares = [h for h in TABLE_HEADERS if h.endswith("%")]

        assert shares, "no share columns"
        assert all(h.endswith(",\u00a0%") for h in shares)

    def test_no_header_has_a_plain_space_before_the_sign(self):
        assert not any(h.endswith(", %") for h in TABLE_HEADERS)

    def test_the_length_of_a_turn_is_called_a_length(self):
        assert "Average turn length" in TABLE_HEADERS
        assert "Average turn" not in TABLE_HEADERS

    def test_one_header_to_a_cell(self):
        assert len(TABLE_HEADERS) == len(table_rows(speaker_statistics([Paragraph("A", "a", 0, 1)]))[0])


class TestWhatIsSaidOfTheLength:
    def test_the_media_length_when_it_is_known(self):
        stats = speaker_statistics([Paragraph("A", "a", 0, 10)], media_seconds=125.0)

        assert length_line(stats) == ("Media length", "2:05")

    def test_where_the_last_paragraph_ends_when_it_is_not(self):
        stats = speaker_statistics([Paragraph("A", "a", 0, 10)])

        assert length_line(stats) == ("Transcript ends at", "0:10")

    def test_the_text_file_names_it_so(self):
        text = statistics_text(speaker_statistics([Paragraph("A", "a", 0, 10)], media_seconds=125.0))

        assert "  Media length: 2:05" in text
        assert "  Length:" not in text

    def test_nothing_is_said_in_the_usual_case(self):
        # Word timings and a known media length: the dialog's own text says
        # all there is to say, and no note is added.
        paragraph = Paragraph("A", "a", 0, 10)
        stats = speaker_statistics(
            [paragraph],
            timed_words=lambda caption: words((1.0, 2.0)),
            media_seconds=125.0,
        )

        assert basis_notes(stats) == []

    def test_a_length_that_is_not_the_medias_is_said_not_to_be(self):
        stats = speaker_statistics([Paragraph("A", "a", 0, 10)])

        assert "The length of the media is not known" in " ".join(basis_notes(stats))


class TestAFormulaIsNotAFormula:
    @pytest.mark.parametrize(
        "name",
        ["=HYPERLINK(\"http://x\",\"y\")", "+1+1", "-2", "@SUM(A1)", "\tx", "\rx"],
    )
    def test_a_name_that_starts_like_one_is_made_text(self, name):
        assert csv_cell(name) == "'" + name

    @pytest.mark.parametrize("name", ["Maria", "A=B", "1+1", "Speaker 1", " =x", ""])
    def test_any_other_name_is_as_it_is(self, name):
        assert csv_cell(name) == name

    def test_in_the_file(self):
        stats = speaker_statistics(
            [Paragraph("=1+1", "a", 0, 1), Paragraph("@x", "b", 1, 2)]
        )
        rows = list(csv.reader(io.StringIO(statistics_csv(stats))))
        names = [r[0] for r in rows[1:3]]

        assert sorted(names) == ["'=1+1", "'@x"]
        assert not any(cell.startswith(("=", "+", "-", "@")) for r in rows for cell in r[:1] if r)


class TestOverlapIsNotWrittenOut:
    def test_overlap_is_worked_out_but_not_written_out(self):
        stats = speaker_statistics([Paragraph("A", "one", 0, 10), Paragraph("B", "two", 5, 15)])
        shown = " ".join(name for name, _ in totals_lines(stats))

        assert stats.overlap_seconds == pytest.approx(5.0)
        assert "verlap" not in shown
        assert not any(
            "verlap" in row[0] for row in csv.reader(io.StringIO(statistics_csv(stats))) if row
            and not row[0].startswith("Overlapping speech counts")
        )



class TestWasTheTextEdited:
    """
    A file says "as edited" only where the text is known to have been edited:
    a word marked as edited, or the words now not being the words that were
    read in. A word only taken away leaves no mark, and is found by comparing.
    """

    DATA = json.dumps(
        {
            "segments": [
                {"start": 0.0, "end": 4.0, "text": "Hello there my friend.", "speaker": "A"},
                {"start": 4.0, "end": 8.0, "text": "Good day to you.", "speaker": "B"},
            ],
            "preserve_segments": True,
        }
    )

    def editor(self):
        editor = SRTEditor("id", "txt", "f")
        editor.parse_txt(self.DATA)

        return editor

    def change(self, editor, index, text):
        # What the editor does to a paragraph whose text is changed.
        caption = editor.captions[index]
        editor.carry_marks(caption, text)
        caption.text = text

    def test_a_transcript_as_it_was_read_in_has_not_been_edited(self):
        editor = self.editor()

        assert text_was_edited(editor) is False
        assert editor_statistics(editor).edited is False

    def test_a_replaced_or_added_word_is_an_edit(self):
        editor = self.editor()

        self.change(editor, 0, "Hello there my dear friend.")

        assert text_was_edited(editor) is True
        assert editor_statistics(editor).edited is True

    def test_a_word_only_taken_away_is_an_edit_too(self):
        # It leaves no mark on any word: only the comparison finds it.
        editor = self.editor()

        self.change(editor, 0, "Hello my friend.")

        assert not any(caption.edited_words for caption in editor.captions)
        assert text_was_edited(editor) is True

    def test_a_paragraph_taken_away_is_an_edit(self):
        editor = self.editor()
        del editor.captions[1]

        assert text_was_edited(editor) is True

    def test_renaming_a_speaker_or_joining_paragraphs_is_not_an_edit_of_the_text(self):
        editor = self.editor()
        editor.captions[0].speaker = "Anna"
        editor.captions[0].text += " " + editor.captions[1].text
        del editor.captions[1]

        assert text_was_edited(editor) is False

    def test_an_edit_saved_earlier_is_known_from_its_marks(self):
        data = json.loads(self.DATA)
        data["segments"][0]["edited"] = [1]
        editor = SRTEditor("id", "txt", "f")
        editor.parse_txt(json.dumps(data))

        assert text_was_edited(editor) is True

    def test_where_nothing_is_known_of_what_was_read_in_nothing_is_claimed(self):
        editor = SRTEditor("id", "txt", "f")
        editor.captions.append(SRTCaption(1, "00:00:00,000", "00:00:04,000", "a b c", speaker="A"))

        assert editor.loaded_words is None
        assert text_was_edited(editor) is False
