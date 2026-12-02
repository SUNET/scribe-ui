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
Pauses in the transcript editor (#202): what the server sends, and that the
component draws them as text that cannot be edited and is read out in words.
"""

import pathlib

import pytest

from utils.caption import SRTCaption
from utils.srt import SRTEditor
from utils.transcript_editor import TranscriptEditor

JS = pathlib.Path(__file__).resolve().parent.parent / "utils" / "transcript_editor.js"
STYLES = pathlib.Path(__file__).resolve().parent.parent / "utils" / "styles.py"

WORDS = {
    "version": 1,
    "words": [
        {"t": "a", "s": 0.0, "e": 1.0},
        {"t": "b", "s": 7.4, "e": 8.0},
        {"t": "c", "s": 10.0, "e": 11.0},
    ],
}


def build(data_format="txt"):
    editor = SRTEditor("id", data_format, "f")
    editor.data_format = data_format

    for name in ("refresh_display", "update_words_per_minute",
                 "save_state_for_undo", "mark_as_changed"):
        setattr(editor, name, lambda *a, **k: None)

    for index, (start, end, text) in enumerate(
        [(0.0, 2.0, "a"), (2.0, 9.0, "b"), (9.0, 12.0, "c")]
    ):
        editor.captions.append(
            SRTCaption(
                index + 1,
                editor.seconds_to_timestamp(start),
                editor.seconds_to_timestamp(end),
                text,
                speaker="S",
            )
        )

    editor.load_words(WORDS)

    return editor, TranscriptEditor(editor)


class TestBlocks:
    def test_off_by_default_nothing_is_sent(self):
        editor, view = build()

        assert all("pause" not in block for block in view.blocks())

    def test_on_marks_the_paragraphs_a_pause_precedes(self):
        editor, view = build()
        editor.show_pauses = True
        editor.pause_threshold = 1.0

        blocks = view.blocks()

        assert "pause" not in blocks[0]
        assert blocks[1]["pause"] == {
            "label": "(6.4 s)",
            "spoken": "Pause 6.4 seconds",
        }
        # 10.0 - 8.0 = 2.0 s, over a threshold of 1 but not of 3.
        assert blocks[2]["pause"]["label"] == "(2.0 s)"

    def test_threshold_filters(self):
        editor, view = build()
        editor.show_pauses = True
        editor.pause_threshold = 3.0

        blocks = view.blocks()

        assert "pause" in blocks[1]
        assert "pause" not in blocks[2]

    def test_notation_is_applied(self):
        editor, view = build()
        editor.show_pauses = True
        editor.pause_notation = "label"

        assert view.blocks()[1]["pause"]["label"] == "[Pause: 6.4 s]"

    def test_subtitles_never_get_pauses(self):
        editor, view = build("srt")
        editor.show_pauses = True
        editor.pause_threshold = 1.0

        assert all("pause" not in block for block in view.blocks())

    def test_showing_pauses_leaves_the_text_alone(self):
        editor, view = build()
        before = [(c.text, c.start_time, c.end_time) for c in editor.captions]

        editor.show_pauses = True
        view.blocks()

        assert [(c.text, c.start_time, c.end_time) for c in editor.captions] == before
        assert not editor.has_unsaved_changes()


class TestSetPauses:
    def test_bad_values_become_the_defaults(self):
        editor, _ = build()

        editor.set_pauses(True, "<script>", {"x": 1})

        assert editor.show_pauses is True
        assert editor.pause_threshold == 3.0
        assert editor.pause_notation == "unit"

    def test_off_keeps_the_level_and_the_notation(self):
        editor, _ = build()

        editor.set_pauses(True, 5, "label")
        editor.set_pauses(False)

        assert editor.show_pauses is False
        assert editor.pause_threshold == 5.0
        assert editor.pause_notation == "label"

    def test_does_not_count_as_a_change_to_save(self):
        editor, _ = build()

        editor.set_pauses(True, 2)

        assert not editor.has_unsaved_changes()


class TestComponent:
    """
    The template is JS the tests cannot run, so what matters is read from it.
    """

    @pytest.fixture
    def template(self):
        return JS.read_text()

    def test_the_marker_is_not_editable(self, template):
        marker = template.split('class="transcript-pause"', 1)[1].split("</div>", 1)[0]

        assert 'contenteditable="false"' in marker

    def test_it_is_drawn_as_text_never_html(self, template):
        marker = template.split('class="transcript-pause"', 1)[1].split("</div>", 1)[0]

        assert "v-html" not in marker
        assert "{{ block.pause.label }}" in marker
        assert "{{ block.pause.spoken }}" in marker

    def test_the_notation_is_hidden_from_assistive_technology(self, template):
        marker = template.split('class="transcript-pause"', 1)[1].split("</div>", 1)[0]

        # The brackets and the full stop would be read out as punctuation;
        # the spoken form says the same thing in words.
        assert 'aria-hidden="true">{{ block.pause.label }}' in marker
        assert 'class="sr-only">{{ block.pause.spoken }}' in marker

    def test_a_keyboard_user_can_reach_it_through_the_speaker_control(self, template):
        # The marker itself is not focusable and the caret steps over it, so
        # the paragraph's own focusable control says it too.
        speaker = template.split('role="button"', 1)[1].split("@focus", 1)[0]

        assert "block.pause.spoken" in speaker
        assert "before this paragraph" in speaker

    def test_it_has_no_id_for_the_editor_to_mistake_for_a_caption(self, template):
        marker = template.split('class="transcript-pause"', 1)[1].split("</div>", 1)[0]

        assert "data-id" not in marker

    def test_it_cannot_be_selected_and_meets_contrast(self):
        css = STYLES.read_text().split(".transcript-pause {", 1)[1].split("}", 1)[0]

        assert "user-select: none" in css
        assert "--color-text-secondary" in css
        assert "--color-text-muted" not in css
