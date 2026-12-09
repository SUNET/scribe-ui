# Copyright (c) 2025-2026 Sunet.
# Contributor: Kristofer Hallin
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

"""The announcements page (pages/admin/announcements.py): laid out and named like the rules page."""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = (ROOT / "pages" / "admin" / "announcements.py").read_text()
PAGE = SOURCE[SOURCE.index("@ui.page(PAGE_URL)") :]
COMMON = (ROOT / "utils" / "common.py").read_text()
STYLES = (ROOT / "utils" / "styles.py").read_text()


class TestTheHeader:
    def test_the_same_header_as_the_rules_page(self):
        assert 'with ui.element("div").classes("rules-header"):' in PAGE
        assert 'with ui.element("div").classes("rules-actions"):' in PAGE
        assert 'ui.label("Announcements").classes("text-3xl font-bold").props("role=heading aria-level=1")' in PAGE

    def test_a_help_button_with_a_name_opens_the_help(self):
        assert "aria-label='Show announcements help'" in PAGE
        assert "_show_announcements_help()" in PAGE
        assert 'aria-label="How announcements work"' in SOURCE

    def test_the_help_says_what_a_message_may_hold(self):
        help_text = SOURCE[SOURCE.index("def _show_announcements_help") : SOURCE.index("@ui.page(PAGE_URL)")]

        assert "text with bold, italic and links" in help_text.lower()
        assert "removed when the" in help_text
        assert help_text.count('role=heading aria-level=3') >= 4

    def test_the_styles_are_shared_and_say_so(self):
        assert "The announcements page (pages/admin/announcements.py) uses the same" in STYLES


class TestTheTable:
    def test_laid_out_like_the_rules_table(self):
        assert '.classes("table-style rules-table")' in PAGE
        assert "pagination=20" in PAGE
        assert """table.props(':grid="window.innerWidth < 900"')""" in PAGE
        assert '<q-card flat bordered class="jobs-card rule-card">' in PAGE

    def test_the_columns_sort_and_search(self):
        assert PAGE.count('"sortable": True,') == 6
        assert 'aria-label="Search announcements"' in PAGE
        assert '.bind_value(table, "filter")' in PAGE

    def test_the_search_and_the_sort_look_at_the_whole_message(self):
        assert '"field": "message_text",' in PAGE

    def test_the_message_opens_the_announcement_in_the_brand_colour(self):
        # Quasar's text-primary class (3:1 on white), not the colour token.
        assert "text-primary" not in SOURCE.replace("--color-text-primary", "")
        assert PAGE.count("rule-name-link") == 2
        assert PAGE.count("@keydown.enter=\"$parent.$emit('edit_announcement', {id: props.row.id})\"") == 2
        assert PAGE.count("@keydown.space.prevent=\"$parent.$emit('edit_announcement', {id: props.row.id})\"") == 2

    def test_preview_and_delete_have_a_visible_word_and_a_name_with_it(self):
        # 2.5.3: the visible word is in the name.
        assert PAGE.count(":aria-label=\"'Preview announcement: ' + props.row.message_short\"") == 2
        assert PAGE.count(":aria-label=\"'Delete announcement: ' + props.row.message_short\"") == 2
        assert PAGE.count('label="Preview"') == 2 and PAGE.count('label="Delete"') == 2

    def test_the_switch_is_named_for_the_announcement_in_both_layouts(self):
        assert PAGE.count(":aria-label=\"'Enabled: ' + props.row.message_short\"") == 2

    def test_no_start_or_end_says_so_in_words(self):
        assert "props.row.starts_label" in PAGE and "props.row.ends_label" in PAGE

    def test_an_empty_list_says_so_and_is_not_grey(self):
        assert 'ui.label("No announcements yet.").classes("text-lg mt-4")' in PAGE
        assert "text-grey" not in SOURCE


class TestTheSwitch:
    HANDLER = PAGE[PAGE.index("def handle_toggle") : PAGE.index("def handle_edit")]

    def test_it_updates_the_row_where_it_is_and_does_not_reload(self):
        assert "ui.navigate" not in self.HANDLER
        assert "table.update()" in self.HANDLER
        assert "for shown in table.rows:" in self.HANDLER

    def test_a_failure_leaves_the_switch_and_says_so(self):
        assert 'color="negative"' in self.HANDLER and "timeout=None" in self.HANDLER
        assert self.HANDLER.index("Failed to update announcement.") < self.HANDLER.index("table.update()")


class TestWhatTheBrowserSendsBack:
    def test_an_event_carries_only_an_id(self):
        assert "props.row.message" not in PAGE.replace("props.row.message_short", "")
        for slot_event in ("edit_announcement", "preview_announcement", "delete_announcement"):
            assert f"$emit('{slot_event}', {{id: props.row.id}})" in PAGE

    def test_the_id_is_looked_up_among_what_the_page_listed(self):
        assert "by_id = {row[\"id\"]: row for row in rows}" in PAGE
        assert "isinstance(ident, int) or isinstance(ident, bool)" in PAGE
        assert "return by_id.get(ident)" in PAGE

    def test_every_handler_goes_through_it(self):
        for name in ("handle_toggle", "handle_edit", "handle_preview", "handle_delete"):
            at = PAGE.index(f"def {name}")
            assert "row_of(msg.args)" in PAGE[at : at + 200]

    def test_the_switch_value_must_be_a_boolean(self):
        assert "isinstance(new_enabled, bool)" in PAGE


class TestTheDialog:
    DIALOG = SOURCE[SOURCE.index("def _announcement_dialog") : SOURCE.index("def _announcement_delete_confirm")]

    def test_one_dialog_for_creating_and_editing(self):
        assert "_announcement_create_dialog" not in SOURCE and "_announcement_edit_dialog" not in SOURCE
        assert 'title = "Edit announcement" if editing else "Create announcement"' in self.DIALOG
        assert """f'aria-label="{title}"'""" in self.DIALOG
        assert 'ui.label(title).classes("text-2xl font-bold mb-2").props("role=heading aria-level=2")' in self.DIALOG

    def test_a_message_is_required_and_the_error_is_on_the_field(self):
        assert "check_form(" in self.DIALOG
        assert "_show_error(field, errors.get(key))" in self.DIALOG
        assert 'message_input.run_method("focus")' in self.DIALOG
        assert 'field.run_method("focus")' in self.DIALOG

    def test_the_message_field_says_it_is_required(self):
        field = self.DIALOG[self.DIALOG.index("message_input = (") :]
        field = field[: field.index("severity_select")]

        # Marked in the field and said in words (3.3.2); the help text it is
        # described by is still there.
        assert "required" in field
        assert 'hint="Required"' in field
        assert "aria-describedby={help_text.html_id}" in field

    def test_the_dates_are_the_optional_ones(self):
        # The one field that is required is not the dates, which say so.
        assert '"Start date/time (optional)"' in self.DIALOG
        assert '"End date/time (optional)"' in self.DIALOG
        assert "required" not in self.DIALOG[self.DIALOG.index("starts_input = ") : self.DIALOG.index("enabled_switch")]

    def test_the_field_error_is_the_fields_own(self):
        helper = SOURCE[SOURCE.index("def _show_error") : SOURCE.index("def _announcement_preview_dialog")]

        assert """field.props(f'error error-message="{text}" aria-invalid="true"')""" in helper
        assert 'field.props(remove="error error-message aria-invalid")' in helper

    def test_the_dialog_stays_open_until_the_backend_has_it(self):
        save = self.DIALOG[self.DIALOG.index("def save()") : self.DIALOG.index("with ui.row().classes(\"w-full justify-between mt-4\")")]

        assert save.index("if not result:") < save.index("dialog.close()")
        assert save.index("Failed to") < save.index("dialog.close()")
        assert "return" in save[save.index("if not result:") : save.index("dialog.close()")]
        assert "if errors:" in save and save.index("if errors:") < save.index("announcement_update(")

    def test_what_is_sent_is_what_was_checked(self):
        assert '"message": clean["message"],' in self.DIALOG
        assert '"starts_at": clean["starts_at"],' in self.DIALOG
        assert '"ends_at": clean["ends_at"],' in self.DIALOG
        assert "message_input.value.strip()" not in self.DIALOG

    def test_the_message_is_tied_to_what_it_may_hold(self):
        assert "aria-describedby={help_text.html_id}" in self.DIALOG

    def test_the_calendar_buttons_say_which_date_they_pick(self):
        assert '"Choose start date"' in self.DIALOG and '"Choose end date"' in self.DIALOG
        assert 'aria-label="Open calendar"' not in SOURCE

    def test_the_calendar_buttons_are_not_hidden_from_a_screen_reader(self):
        # Quasar draws an icon aria-hidden="true"; these can be focused.
        assert 'role="button" aria-hidden="false" aria-label="{calendar_label}"' in SOURCE

    def test_a_date_field_says_how_to_write_it(self):
        assert 'WHEN_HINT = "YYYY-MM-DD or YYYY-MM-DD HH:MM"' in SOURCE
        assert "hint=\"{WHEN_HINT}\"" in SOURCE

    def test_the_calendar_does_not_throw_away_a_time(self):
        assert "merge_date(field.value, e.value)" in SOURCE
        assert "display_when(value, end=end)" in SOURCE

    def test_the_end_field_knows_it_is_an_end(self):
        # A date with no time means the end of the day there, and the start
        # of the day in the start field.
        assert 'ann.get("ends_at"), "Choose end date", end=True' in SOURCE
        assert 'ann.get("starts_at"), "Choose start date"' in SOURCE and "end=True" not in SOURCE.split('"Choose start date"')[1].split(")")[0]

    def test_the_page_and_its_help_say_what_a_date_with_no_time_means(self):
        # The literals are written across lines; read them as one.
        text = re.sub(r'"\s*\n\s*"', "", SOURCE)

        assert "A start with no time begins at the start of that day" in text
        assert "an end with no time ends at the end of it" in text
        assert "DATES_NOTE" in self.DIALOG
        assert "With no time, a start begins at the start of that day and an end ends at the end of it" in text

    def test_preview_needs_only_a_message(self):
        preview = self.DIALOG[self.DIALOG.index("def preview()") : self.DIALOG.index("def save()")]

        assert 'check_form(message_input.value, "", "")' in preview
        assert preview.index("return") < preview.index("_announcement_preview_dialog(")


class TestDeleting:
    DELETE = SOURCE[SOURCE.index("def _announcement_delete_confirm") : SOURCE.index("def _show_announcements_help")]

    def test_the_message_is_shown_as_text(self):
        assert "ui.html" not in self.DELETE
        assert "ui.label(" in self.DELETE and "message_short" in self.DELETE

    def test_a_failure_is_said_and_the_dialog_stays(self):
        assert self.DELETE.index("if not announcement_delete(row[\"id\"]):") < self.DELETE.index("dialog.close()")
        assert 'color="negative"' in self.DELETE and "timeout=None" in self.DELETE
        assert "Announcement deleted." in self.DELETE


class TestWhatIsShown:
    def test_nothing_is_drawn_from_a_stored_message_without_the_reduction(self):
        assert "sanitize=False" not in SOURCE
        assert "sanitize=False" not in COMMON[COMMON.index("def _show_announcement_banners") : COMMON.index("def reload_on_theme_change")]
        assert "sanitize=safe_message" in SOURCE
        assert 'ui.html(announcement.get("message", ""), sanitize=safe_message)' in COMMON

    def test_the_old_tag_stripping_is_gone(self):
        assert "re.sub" not in SOURCE and "import re" not in SOURCE
