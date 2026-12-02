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
Pauses between paragraphs (#202): how they are calculated, how they follow the
captions, and that nothing stored or untrusted can change what is drawn.
"""

import pytest

from utils.caption import SRTCaption
from utils.srt import SRTEditor
from utils.srt_pauses import (
    DEFAULT_PAUSE_NOTATION,
    DEFAULT_PAUSE_THRESHOLD,
    FINE_PAUSE_BELOW,
    PAUSE_NOTATIONS,
    PAUSE_THRESHOLDS,
    clean_notation,
    clean_threshold,
    format_pause,
    inline_pause_marks,
    spoken_pause,
    text_with_pauses,
    word_end_offsets,
)


def words(*spans):
    return {
        "version": 1,
        "words": [
            {"t": f"w{i}", "s": s, "e": e} for i, (s, e) in enumerate(spans)
        ],
    }


def editor_with(captions, payload=None) -> SRTEditor:
    editor = SRTEditor("id", "txt", "f")
    editor.data_format = "txt"

    for index, (start, end, text) in enumerate(captions):
        editor.captions.append(
            SRTCaption(
                index,
                editor.seconds_to_timestamp(start),
                editor.seconds_to_timestamp(end),
                text,
            )
        )

    editor.load_words(payload)

    return editor


class TestFromWordTimes:
    def test_gap_is_last_word_to_first_word(self):
        # Paragraph times are loose (1.0 and 9.0), the words are not.
        editor = editor_with(
            [(0.0, 5.0, "a b"), (5.0, 12.0, "c d")],
            words((0.0, 0.5), (0.6, 1.0), (7.4, 7.8), (8.0, 8.5)),
        )

        assert editor.pauses() == {1: pytest.approx(6.4)}

    def test_threshold_is_inclusive(self):
        editor = editor_with(
            [(0.0, 2.0, "a"), (2.0, 9.0, "b")],
            words((0.0, 1.0), (4.0, 5.0)),
        )

        assert editor.pauses(3.0) == {1: pytest.approx(3.0)}
        assert editor.pauses(3.01) == {}

    def test_touching_and_overlapping_have_no_pause(self):
        editor = editor_with(
            [(0.0, 2.0, "a"), (2.0, 4.0, "b"), (3.5, 6.0, "c")],
            words((0.0, 1.9), (2.1, 3.0), (3.6, 4.0)),
        )

        # 0.2 s between the first two; the third starts before the second's
        # last word ends, so there is nothing to show before it.
        assert editor.pauses() == {1: pytest.approx(0.2)}
        assert editor.pauses(1.0) == {}

    def test_no_pause_before_first_paragraph(self):
        editor = editor_with(
            [(10.0, 12.0, "a"), (12.0, 14.0, "b")],
            words((10.0, 11.0), (12.0, 13.0)),
        )

        assert 0 not in editor.pauses()


class TestWithoutWordTimes:
    def test_falls_back_to_paragraph_times(self):
        editor = editor_with([(0.0, 2.0, "a"), (8.0, 9.0, "b")])

        assert editor.pauses() == {1: pytest.approx(6.0)}

    def test_zero_length_paragraph_gives_nothing_and_resets(self):
        editor = editor_with(
            [(0.0, 2.0, "a"), (5.0, 5.0, "b"), (9.0, 10.0, "c")]
        )

        # "b" has no timing, so nothing can be said about either side of it.
        assert editor.pauses() == {}


class TestFollowsTheEdit:
    def test_retime_changes_the_pause(self):
        editor = editor_with(
            [(0.0, 2.0, "a"), (2.0, 4.0, "b")],
            words((0.0, 1.0), (4.0, 5.0)),
        )
        assert editor.pauses() == {1: pytest.approx(3.0)}

        # The first paragraph is stretched to take in the second word: the
        # pause is gone, since nothing is left for the second to start on.
        editor.captions[0].end_time = editor.seconds_to_timestamp(4.6)
        editor.captions[1].start_time = editor.seconds_to_timestamp(4.6)
        editor.captions[1].end_time = editor.seconds_to_timestamp(6.0)

        assert editor.pauses() == {}

    def test_pauses_are_not_in_the_captions(self):
        editor = editor_with(
            [(0.0, 2.0, "a"), (8.0, 9.0, "b")],
        )
        before = [(c.text, c.start_time, c.end_time) for c in editor.captions]

        editor.pauses()

        assert [(c.text, c.start_time, c.end_time) for c in editor.captions] == before


class TestWhatIsDrawn:
    @pytest.mark.parametrize("key", sorted(PAUSE_NOTATIONS))
    def test_each_notation_has_the_duration(self, key):
        assert "6.4" in format_pause(6.4, key)

    def test_notations(self):
        assert format_pause(6.44, "plain") == "(6.4)"
        assert format_pause(6.44, "unit") == "(6.4 s)"
        assert format_pause(6.44, "label") == "[Pause: 6.4 s]"

    def test_spoken_form_has_no_symbols(self):
        text = spoken_pause(2.1)

        assert text == "Pause 2.1 seconds"
        assert not any(c in text for c in "()[]")

    def test_unknown_notation_is_the_default(self):
        assert clean_notation("{s}<script>") == DEFAULT_PAUSE_NOTATION
        assert clean_notation(None) == DEFAULT_PAUSE_NOTATION

    @pytest.mark.parametrize("value", [None, "x", -1, 0, 0.3, 0.1, 4, 1e9, float("nan")])
    def test_unknown_threshold_is_the_default(self, value):
        assert clean_threshold(value) == DEFAULT_PAUSE_THRESHOLD

    @pytest.mark.parametrize("value", [0.2, "0.5", 1, 2.0, "3", 5])
    def test_offered_thresholds_are_kept(self, value):
        assert clean_threshold(value) == float(value)


def spoken(text, *spans):
    """
    Words that say what the caption says, so that they align with it.
    """

    return {
        "version": 1,
        "words": [
            {"t": word, "s": start, "e": end}
            for word, (start, end) in zip(text.split(), spans)
        ],
    }


TEXT = "I think it was quite difficult to process"
SPANS = [
    (0.0, 0.3), (0.4, 0.6), (0.7, 0.9), (1.0, 1.2),
    (3.3, 3.7), (3.8, 4.2), (4.3, 4.4), (4.5, 5.0),
]


class TestInsideAParagraph:
    """
    A pause between two words of one paragraph, measured the way the one
    between paragraphs is: the end of one word to the start of the next.
    """

    def editor(self, text=TEXT):
        return editor_with([(0.0, 6.0, text)], spoken(TEXT, *SPANS))

    def test_it_is_from_the_end_of_a_word_to_the_start_of_the_next(self):
        editor = self.editor()

        assert editor.inline_pauses(editor.captions[0], 1.0) == {
            3: pytest.approx(2.1)
        }

    def test_the_threshold_is_inclusive_and_exact_to_a_tenth(self):
        editor = self.editor()
        caption = editor.captions[0]

        # 0.4 -> 0.3 is 0.1000..., 1.2 -> 3.3 is 2.1 and not 2.0999...
        assert 3 in editor.inline_pauses(caption, 2.1)
        assert 3 not in editor.inline_pauses(caption, 2.2)
        assert set(editor.inline_pauses(caption, 0.1)) == {0, 1, 2, 3, 4, 5, 6}
        assert set(editor.inline_pauses(caption, 0.2)) == {3}

    def test_an_edited_word_has_no_pause_beside_it(self):
        editor = self.editor("I think it was rather difficult to process")

        # "rather" is not what was transcribed, so it has no timing: the
        # stretch before and after it is not measured at all.
        assert 3 not in editor.inline_pauses(editor.captions[0], 0.0)
        assert 4 not in editor.inline_pauses(editor.captions[0], 0.0)

    def test_a_deleted_word_leaves_no_pause_where_it_was(self):
        editor = self.editor("I think it was difficult to process")

        # The 2.1 s from "was" to "quite" would now be drawn as a pause
        # between "was" and "difficult", over the time of a word.
        assert editor.inline_pauses(editor.captions[0], 1.0) == {}

    def test_words_without_a_timing_have_none(self):
        editor = editor_with([(0.0, 6.0, TEXT)], None)

        assert editor.inline_pauses(editor.captions[0]) == {}

    def test_overlapping_words_have_none(self):
        text = "a b"
        editor = editor_with(
            [(0.0, 2.0, text)], spoken(text, (0.0, 1.0), (0.9, 2.0))
        )

        assert editor.inline_pauses(editor.captions[0]) == {}

    @pytest.mark.parametrize("bad", ["inf", "-inf", "nan", 1e999])
    def test_a_time_that_is_not_a_number_gives_none(self, bad):
        payload = spoken(TEXT, *SPANS)
        payload["words"][4]["s"] = bad
        editor = editor_with([(0.0, 6.0, TEXT)], payload)

        assert 3 not in editor.inline_pauses(editor.captions[0], 0.0)

    @pytest.mark.parametrize("bad", ["inf", "nan"])
    def test_nor_between_paragraphs(self, bad):
        editor = editor_with(
            [(0.0, 2.0, "a"), (2.0, 9.0, "b")],
            {
                "version": 1,
                "words": [
                    {"t": "a", "s": 0.0, "e": 1.0},
                    {"t": "b", "s": bad, "e": 8.0},
                ],
            },
        )

        assert editor.pauses() == {}

    def test_by_paragraph(self):
        editor = self.editor()

        assert editor.inline_pauses_all(1.0) == {0: {3: pytest.approx(2.1)}}
        assert editor.inline_pauses_all(5.0) == {}

    def test_the_captions_are_untouched(self):
        editor = self.editor()
        before = [(c.text, c.start_time, c.end_time) for c in editor.captions]

        editor.inline_pauses_all(0.0)

        assert [(c.text, c.start_time, c.end_time) for c in editor.captions] == before
        assert not editor.has_unsaved_changes()


class TestTheMarkerInAText:
    def test_it_goes_after_the_word_and_nothing_else_moves(self):
        assert (
            text_with_pauses("a  b\nc d", [(1, "(2.1 s)")])
            == "a  b (2.1 s)\nc d"
        )

    def test_several_in_any_order(self):
        assert text_with_pauses("a b c", [(1, "(2)"), (0, "(1)")]) == "a (1) b (2) c"

    def test_a_word_that_is_not_there_is_left_out(self):
        assert text_with_pauses("a b", [(5, "(1)"), (-1, "(1)")]) == "a b"

    def test_no_marks_is_the_same_text(self):
        assert text_with_pauses("  a b\n", []) == "  a b\n"

    def test_where_words_end(self):
        assert word_end_offsets(" ab  cd\ne") == [3, 7, 9]

    def test_taking_the_marker_out_gives_the_text_back(self):
        text = "one two\n three  four"
        marks = [(0, "(1 s)"), (2, "(2 s)")]

        written = text_with_pauses(text, marks)

        for _, label in marks:
            written = written.replace(" " + label, "", 1)

        assert written == text


class TestInsideAnExport:
    def editor(self, data_format="txt"):
        editor = editor_with([(0.0, 6.0, TEXT)], spoken(TEXT, *SPANS))
        editor.data_format = data_format

        return editor

    def test_nothing_unless_asked_for(self):
        assert inline_pause_marks(self.editor(), False, 1.0, "unit") == {}

    def test_subtitles_never_have_them(self):
        assert inline_pause_marks(self.editor("srt"), True, 1.0, "unit") == {}

    def test_the_word_the_marker_and_the_length(self):
        marks = inline_pause_marks(self.editor(), True, 1.0, "unit")

        assert marks == {0: [(3, "(2.1 s)", pytest.approx(2.1))]}

    def test_the_options_are_cleaned(self):
        marks = inline_pause_marks(self.editor(), True, "0.01", "{s}<script>")

        # Not an offered level: the default, 3 s, which nothing here reaches.
        assert marks == {}
        assert inline_pause_marks(self.editor(), True, 1.0, "{s}<script>") == {
            0: [(3, "(2.1 s)", pytest.approx(2.1))]
        }

    def test_rtf_writes_it_in_italics_after_the_word(self):
        editor = self.editor()
        marks = inline_pause_marks(editor, True, 1.0, "unit")
        rtf = editor.export_rtf(True, False, False, inline_pauses=marks)

        assert r"{\i\noproof  (2.1 s)}" in rtf
        assert rtf.index("was") < rtf.index("(2.1 s)") < rtf.index("quite")

    def test_rtf_is_unchanged_without_them(self):
        editor = self.editor()
        plain = editor.export_rtf(True, False, False)

        assert editor.export_rtf(True, False, False, inline_pauses=None) == plain
        assert editor.export_rtf(True, False, False, inline_pauses={}) == plain

    def test_rtf_escapes_what_it_is_given(self):
        editor = self.editor()
        rtf = editor.export_rtf(
            True, False, False, inline_pauses={0: [(3, "{\\evil}", 2.1)]}
        )

        assert "{\\evil}" not in rtf

    def test_rtf_for_subtitles_ignores_them(self):
        editor = self.editor("srt")

        assert editor.export_rtf(
            True, False, False, inline_pauses={0: [(3, "(2.1 s)", 2.1)]}
        ) == editor.export_rtf(True, False, False)

    def test_rtf_keeps_a_marked_word_and_a_comment_where_they_were(self):
        editor = self.editor()
        marks = {0: [(3, "(2.1 s)", 2.1)]}

        plain = editor.export_rtf(True, False, False, highlights=True)
        marked = editor.export_rtf(
            True, False, False, highlights=True, inline_pauses=marks
        )

        assert marked.replace(r"{\i\noproof  (2.1 s)}", "") == plain

    def test_the_save_still_knows_nothing_of_them(self):
        editor = self.editor()
        editor.set_pauses(True, 1.0, "label")

        assert "pause" not in str(editor.export_json())


class TestFineLevels:
    """
    0.2 and 0.5 s are offered for reading a conversation closely. They are
    never the default, and a gap is compared with them as the reader sees it.
    """

    def test_the_fine_levels_are_offered_and_never_the_default(self):
        assert 0.2 in PAUSE_THRESHOLDS and 0.5 in PAUSE_THRESHOLDS
        assert PAUSE_THRESHOLDS == tuple(sorted(PAUSE_THRESHOLDS))
        assert DEFAULT_PAUSE_THRESHOLD >= FINE_PAUSE_BELOW

    def test_the_levels_under_a_second_are_the_fine_ones(self):
        assert [t for t in PAUSE_THRESHOLDS if t < FINE_PAUSE_BELOW] == [0.2, 0.5]

    def test_a_pause_of_exactly_the_level_is_kept(self):
        # 3.3 - 3.1 is 0.19999999999999973 in floating point.
        editor = editor_with(
            [(0.0, 3.1, "a"), (3.1, 4.0, "b")],
            words((0.0, 3.1), (3.3, 4.0)),
        )

        assert 3.3 - 3.1 < 0.2
        assert editor.pauses(0.2) == {1: pytest.approx(0.2)}

    def test_no_whole_tenth_is_lost_at_its_own_level(self):
        for tenths in range(1, 60):
            end = tenths / 10

            for level in (0.2, 0.5, 1.0):
                start = round(end + level, 1)
                editor = editor_with(
                    [(0.0, end, "a"), (end, start + 1, "b")],
                    words((0.0, end), (start, start + 1)),
                )

                assert 1 in editor.pauses(level), (end, level)

    def test_a_shorter_pause_is_still_left_out(self):
        editor = editor_with(
            [(0.0, 1.0, "a"), (1.0, 3.0, "b")],
            words((0.0, 1.0), (1.19, 3.0)),
        )

        assert editor.pauses(0.2) == {}
        assert editor.pauses(0.1) == {1: pytest.approx(0.19)}

    def test_a_gap_too_small_to_be_one_is_not_a_pause(self):
        editor = editor_with(
            [(0.0, 1.0, "a"), (1.0, 3.0, "b")],
            words((0.0, 1.0), (1.0004, 3.0)),
        )

        assert editor.pauses() == {}

    def test_the_marker_reads_a_short_pause_in_full(self):
        assert format_pause(0.2, "unit") == "(0.2 s)"
        assert spoken_pause(0.5) == "Pause 0.5 seconds"


class TestExport:
    """
    Pauses in an export: only when asked for, only text-like files, and never
    by changing what is stored.
    """

    def editor(self, data_format="txt"):
        editor = editor_with(
            [(0.0, 2.0, "Hello."), (2.0, 9.0, "Yes."), (9.0, 12.0, "Fine.")],
            words((0.0, 1.0), (7.4, 8.0), (10.0, 11.0)),
        )
        editor.data_format = data_format

        return editor

    def test_nothing_unless_asked_for(self):
        from utils.srt_pauses import pause_labels

        assert pause_labels(self.editor(), False, 1.0, "unit") == {}

    def test_labels_by_the_paragraph_that_follows(self):
        from utils.srt_pauses import pause_labels

        assert pause_labels(self.editor(), True, 1.0, "label") == {
            1: "[Pause: 6.4 s]",
            2: "[Pause: 2.0 s]",
        }
        assert pause_labels(self.editor(), True, 3.0, "plain") == {1: "(6.4)"}

    def test_options_the_dialog_does_not_offer_are_settled(self):
        from utils.srt_pauses import pause_labels

        # A notation that is not one of ours is the default; a threshold that
        # is not offered is the default, and so cannot be used to list every
        # tiny gap or to smuggle a format string in.
        labels = pause_labels(self.editor(), True, "0", "{s}%x")

        assert labels == {1: "(6.4 s)"}

    def test_subtitles_never_get_any(self):
        from utils.srt_pauses import pause_labels

        assert pause_labels(self.editor("srt"), True, 1.0, "unit") == {}

    def test_rtf_is_unchanged_without_them(self):
        editor = self.editor()

        plain = editor.export_rtf(True, False, False)

        assert editor.export_rtf(True, False, False, pauses=None) == plain
        assert editor.export_rtf(True, False, False, pauses={}) == plain

    def test_rtf_carries_them_as_paragraphs_of_their_own(self):
        editor = self.editor()
        rtf = editor.export_rtf(True, False, False, pauses={1: "(6.4 s)"})

        assert r"{\i\noproof (6.4 s)}\line\line" in rtf
        assert rtf.index("(6.4 s)") > rtf.index("Hello.")
        assert rtf.index("(6.4 s)") < rtf.index("Yes.")

    def test_rtf_escapes_what_it_is_given(self):
        editor = self.editor()
        rtf = editor.export_rtf(True, False, False, pauses={1: "{\\evil}"})

        assert "{\\evil}" not in rtf

    def test_rtf_for_subtitles_ignores_them(self):
        editor = self.editor("srt")

        assert editor.export_rtf(True, False, False, pauses={1: "(6.4 s)"}) == (
            editor.export_rtf(True, False, False)
        )

    def test_the_save_never_holds_a_pause(self):
        editor = self.editor()
        editor.set_pauses(True, 1.0, "label")

        saved = editor.export_json()

        assert "pause" not in str(saved)
