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
The pause controls in the editor's settings menu and the export dialog
(#202): where they are, what they say to assistive technology, and that what
the page reads back from storage or from the dialog is cleaned first. The
page is built in a handler that these tests cannot run, so it is read.
"""

import inspect
import pathlib

import pytest

from utils.srt import SRTEditor


def page() -> str:
    return pathlib.Path("pages/srt.py").read_text()


def pause_group() -> str:
    source = page()
    start = source.index('pause_group = settings_group("Pauses")')

    return source[start : source.index("The menu is drawn at the end of the page", start)]


class TestTheSettingsGroup:
    def test_it_is_only_built_for_a_transcription(self):
        source = page()
        built = source.index('pause_group = settings_group("Pauses")')
        guard = source.rindex('if data_format != "srt":', 0, built)

        assert built - guard < 120

    def test_both_controls_are_groups_with_a_name(self):
        group = pause_group()

        assert group.count("role=group") == 2
        assert "aria-labelledby={pause_label.html_id}" in group
        assert "aria-labelledby={notation_label.html_id}" in group

    def test_a_change_is_said_without_moving_focus(self):
        group = pause_group()

        assert 'role=status aria-live=polite aria-atomic=true' in group
        assert "Pauses are hidden." in group
        assert "announce_pauses()" in group
        assert "focus_element" not in group and ".focus(" not in group

    def test_the_menu_is_the_same_size_with_pauses_off_and_on(self):
        group = " ".join(pause_group().split())

        # The notation row is always there; it is switched off, not taken
        # away, so the menu does not change size under the pointer. (Taking it
        # away, and a note that came and went, is what made the menu narrower
        # and its rows move.) At the start, and again whenever the level
        # changes.
        assert "set_visibility" not in group
        assert group.count("pause_notation_toggle.set_enabled( editor.show_pauses )") == 2

    def test_it_says_where_the_figure_comes_from(self):
        assert "Calculated from the transcription's" in pause_group()

    def test_the_note_does_not_set_the_width_of_the_menu(self):
        # One long line, it was the widest thing in the menu: nearly twice
        # the width of the rows, with the choices far from their labels. The
        # note takes the width the rows give and wraps in it.
        group = " ".join(pause_group().split())
        css = pathlib.Path("utils/styles.py").read_text()
        start = css.index(".editor-settings .editor-settings-note {")
        rule = css[start : css.index("}", start)]

        assert '"text-sm text-theme-muted " "editor-settings-note"' in group
        assert "width: 0;" in rule and "min-width: 100%;" in rule


class TestTheNote:
    def test_the_menu_and_the_export_say_the_same(self):
        group = " ".join(pause_group().split())
        export = " ".join(pathlib.Path("utils/srt_export.py").read_text().split())
        note = "Calculated from the transcription's"

        # Strings are split over lines in the source, so the start of the
        # sentence is what is looked for, and that what follows it is the same.
        assert group.count(note) == 1 and export.count(note) == 1
        assert (
            '"timing, not measured in the audio." ' in group
            and '"timing, not measured in the audio." ' in export
        )

    def test_no_level_is_called_less_exact_than_another(self):
        # Everything in a machine transcription is approximate, and the
        # pauses are not singled out; there is no threshold under which they
        # are said to be worse, in the menu, in the status line or in the
        # export.
        for path in ("pages/srt.py", "utils/srt_export.py", "utils/srt_pauses.py"):
            source = pathlib.Path(path).read_text()

            assert "FINE_PAUSE_BELOW" not in source
            assert "Short pauses are approximate" not in source
            assert "Pauses under a second" not in source

    def test_the_change_says_what_it_did_and_the_unit_agrees(self):
        group = " ".join(pause_group().split())

        assert '"second" if editor.pause_threshold == 1 else "seconds"' in group


class TestTheExportChoices:
    def test_they_are_off_until_the_box_is_ticked(self):
        source = " ".join(pathlib.Path("utils/srt_export.py").read_text().split())

        assert "pause_min.set_enabled(False) pause_fmt.set_enabled(False)" in source
        assert "pause_incl.on_value_change(pause_choices_on)" in source
        assert "pause_min.set_enabled(bool(event.value))" in source
        assert "pause_fmt.set_enabled(bool(event.value))" in source


class TestInsideAParagraph:
    def test_the_status_counts_those_inside_a_paragraph_too(self):
        group = " ".join(pause_group().split())

        assert "editor.inline_pauses_all(" in group

    def test_the_export_writes_them_where_it_writes_the_others(self):
        source = " ".join(pathlib.Path("utils/srt_export.py").read_text().split())

        assert source.count("pause_inline(") >= 5
        assert source.count("text_of(") >= 5
        assert "inline_pauses=pause_inline(editor)" in source
        assert source.count('"pauses_within"') == 2


class TestWhatIsReadBack:
    def test_storage_is_cleaned_before_it_is_used(self):
        source = page()

        assert "clean_threshold(" in source
        assert "clean_notation(" in source
        # Only a real True turns it on; nothing truthy-looking does.
        assert "app.storage.user.get(PAUSE_SHOW_KEY) is True" in source

    def test_what_is_stored_is_what_the_editor_accepted(self):
        group = pause_group()

        assert "app.storage.user[PAUSE_THRESHOLD_KEY] = (\n" in group
        assert "editor.pause_threshold" in group
        assert "editor.pause_notation" in group

    def test_subtitles_never_show_them_whatever_is_stored(self):
        assert 'data_format != "srt" and app.storage.user.get(PAUSE_SHOW_KEY) is True' in " ".join(
            page().split()
        )


class TestTheSaveIsUntouched:
    def test_export_json_knows_nothing_about_pauses(self):
        """
        export_json is what a save is made from; a pause is calculated and
        must never reach a saved file.
        """

        assert "pause" not in inspect.getsource(SRTEditor.export_json).lower()

    def test_the_dialog_adds_them_after_the_save_form_is_made(self):
        source = pathlib.Path("utils/srt_export.py").read_text()
        start = source.index("data = editor.export_json()")
        added = source.index('["pause_before"]', start) if '["pause_before"]' in source[start:] else source.index('"pause_before"', start)

        assert added > start


class TestWhenTheStatisticsBranchIsMergedToo:
    def test_a_bulk_export_with_pauses_fetches_the_word_timings(self):
        """
        A pause is worked out from the words' times, inside a paragraph and
        between two. In a bulk export the dialog only has the text of each file
        until the word timings are fetched, which the speaker statistics branch
        (#215) adds (fetch_word_timings). This branch does not contain it; the
        day both are in the same tree, that fetch has to be asked for when
        pauses are chosen. This test is skipped until then and fails if it is
        forgotten.

        The change: in exp() in utils/srt_export.py,
            wants_pauses = bool(pause_incl is not None
                                and pause_section.visible and pause_incl.value)
        and "if is_bulk and (want_stats or wants_uncertain or wants_pauses):".
        """

        source = " ".join(pathlib.Path("utils/srt_export.py").read_text().split())
        if "fetch_word_timings" not in source:
            pytest.skip("the speaker statistics branch (#215) is not in this tree")

        assert "wants_pauses = bool( pause_incl is not None and pause_section.visible and pause_incl.value )" in source
        assert "if is_bulk and ( want_stats or wants_uncertain or wants_pauses ):" in source
