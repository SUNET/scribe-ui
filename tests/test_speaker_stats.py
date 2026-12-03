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

import pytest

from utils.caption import SRTCaption
from utils.speaker_stats import (
    LIMITATIONS,
    NO_SPEAKER_LABEL,
    SPEECH_GAP,
    csv_cell,
    editor_statistics,
    merge,
    notes,
    percent,
    speaker_key,
    speaker_statistics,
    statistics_csv,
    statistics_text,
    summary_sentence,
    table_rows,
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
        assert "Most speaking time: Maria" in sentence

    def test_the_sentence_of_nothing(self):
        assert "nothing" in summary_sentence(speaker_statistics([])).lower()

    def test_the_notes_say_what_the_figures_are(self):
        said = " ".join(notes(self.stats()))

        for sentence in LIMITATIONS:
            assert sentence in said

        assert "not silence" in said
        assert "estimates" in said

    def test_the_notes_say_what_was_not_timed(self):
        stats = speaker_statistics([Paragraph("A", "x y", 3.0, 3.0)])

        assert "had no timing" in " ".join(notes(stats))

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
