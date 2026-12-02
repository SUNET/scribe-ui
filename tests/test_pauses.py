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
    PAUSE_NOTATIONS,
    clean_notation,
    clean_threshold,
    format_pause,
    spoken_pause,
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

    @pytest.mark.parametrize("value", [None, "x", -1, 0, 0.5, 4, 1e9, float("nan")])
    def test_unknown_threshold_is_the_default(self, value):
        assert clean_threshold(value) == DEFAULT_PAUSE_THRESHOLD

    @pytest.mark.parametrize("value", [1, 2.0, "3", 5])
    def test_offered_thresholds_are_kept(self, value):
        assert clean_threshold(value) == float(value)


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
