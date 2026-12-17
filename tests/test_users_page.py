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

"""The Users page (pages/admin/users.py) on a phone and on a wide page."""

import json
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "pages" / "admin" / "users.py").read_text()
STYLES = (ROOT / "utils" / "styles.py").read_text()


def rule(selector: str) -> str:
    at = STYLES.index(f"    {selector} {{")

    return STYLES[at : STYLES.index("}", at)]


def phone() -> str:
    at = STYLES.index("    /* A phone: the users as cards")

    return STYLES[at : at + 1300]


class TestOnAPhone:
    def test_each_user_is_a_card_as_the_files_are_on_home(self):
        assert """users_table.props(':grid="window.innerWidth < 700"')""" in PAGE
        assert 'users_table.add_slot(\n        "item",' in PAGE
        assert 'class="jobs-card user-card"' in PAGE

    def test_the_card_has_its_checkbox_named_for_the_user(self):
        item = PAGE[PAGE.index('"item",') :]
        assert """:aria-label="'Select ' + props.row.username\"""" in item
        assert 'v-model="props.selected"' in item

    def test_the_card_says_what_the_columns_say(self):
        item = PAGE[PAGE.index('"item",') :]
        for field in ("username", "realm", "status", "groups", "admin_domains"):
            assert f"props.row.{field}" in item, field
        assert 'v-if="props.row.groups"' in item and 'v-if="props.row.admin_domains"' in item

    def test_one_status_line_for_three_columns(self):
        assert '"Admin" if user["admin"] == "Yes" else ""' in PAGE
        assert 'user["active"] = "Enabled" if user.get("active", True) else "Disabled"' in PAGE
        assert '                    user["active"],' in PAGE

    def test_status_in_the_words_of_the_buttons(self):
        assert '"name": "active",\n                "label": "Status",' in PAGE
        assert '"label": "Active"' not in PAGE
        assert "f\"{user['provisioning']} provisioning\"" in PAGE

    def test_lists_read_as_a_comma_and_a_space(self):
        assert 'for field in ("groups", "admin_domains"):' in PAGE
        assert '", ".join(str(item) for item in user[field])' in PAGE

    def test_the_list_is_as_long_as_it_is_and_the_search_comes_first(self):
        block = phone()
        assert "height: auto;" in block
        assert ".users-find-group {\n            flex: 1 1 100%;" in block
        # First on the screen by being first in the page, not by "order",
        # so the keyboard and a screen reader meet it first too (1.3.2).
        group = block[block.index(".users-find-group {") :]
        assert "order:" not in group[: group.index("}")]
        assert "order:" not in rule(".users-find-group")
        assert "flex: 1 1 0;" in block


class TestTheBar:
    def test_the_title_on_the_left_the_controls_on_the_right(self):
        header = PAGE[PAGE.index('with ui.element("div").classes("users-header"):') :]
        assert header.index('ui.label("Users").classes("text-3xl font-bold users-title")') < header.index("users-toolbar")
        assert "justify-content: space-between;" in rule(".users-header")
        assert "justify-content: flex-end;" in rule(".users-toolbar")
        assert 'add_slot("top-left")' not in PAGE

    def test_actions_and_search_in_one_bar(self):
        assert 'users_table.add_slot("top")' in PAGE
        assert 'ui.element("div").classes("users-toolbar")' in PAGE
        assert 'ui.element("div").classes("users-actions")' in PAGE
        assert '"users-search"' in PAGE
        assert "flex-wrap: wrap;" in rule(".users-toolbar")
        assert "align-items: flex-start;" in rule(".users-toolbar")
        assert "align-items: flex-start;" in rule(".users-header")

    def test_buttons_big_enough_to_hit_and_no_fixed_width(self):
        assert "min-height: 44px;" in rule(".users-actions .q-btn")
        assert 'style(\n                "width: 150px"' not in PAGE and '"width: 150px"' not in PAGE

    def test_the_height_and_size_in_the_stylesheet(self):
        assert "height: calc(100vh - 160px - var(--banner-offset, 0px));" in rule(".users-table")
        assert "height: calc(100vh - 100px" not in PAGE


class TestFilters:
    def test_status_admin_provisioning_and_realm_where_there_are_several(self):
        assert '("active", "Status", {"": "All", "Enabled": "Enabled", "Disabled": "Disabled"})' in PAGE
        assert '("admin", "Admin", {"": "All", "Yes": "Admins", "No": "Not admins"})' in PAGE
        assert '("provisioning", "Provisioning", {"": "All", "Auto": "Auto", "Manual": "Manual"})' in PAGE
        assert "if len(realms) > 1:" in PAGE

    def test_group_with_no_group_wherever_there_are_groups(self):
        assert '("group", "Group", {"": "All", "__none__": "No group", **{name: name for name in group_names}})' in PAGE
        assert "if group_names:" in PAGE
        assert "users-filter-group" not in PAGE and "users-filter-group" not in STYLES

    def test_long_lists_can_be_typed_into(self):
        assert 'with_input=key in ("realm", "group"),' in PAGE

    def test_a_groups_own_comma_is_not_a_separator(self):
        assert 'user["group_list"] = (' in PAGE
        assert "else ([str(groups)] if groups else [])" in PAGE

    def test_each_filter_has_a_visible_label(self):
        assert "label=label," in PAGE

    def test_the_filter_method(self):
        method = PAGE[PAGE.index('FILTER_METHOD = """') :]
        method = method[: method.index('"""\n', 20)]
        assert '["active", "admin", "provisioning", "realm"].every' in method
        assert "cols.some((col) =>" in method
        assert "JSON.parse(terms)" in method
        assert 'users_table._props[":filter-method"] = FILTER_METHOD' in PAGE
        assert "users_table.filter = json.dumps(asked)" in PAGE
        # The search no longer binds the filter as a bare string.
        assert 'bind_value(users_table, "filter")' not in PAGE

    def test_a_search_or_a_filter_does_not_send_the_rows_again(self):
        # users_table.filter = ... updates the table, and an update sends
        # all its rows. A search or a filter sets it in the browser only.
        ask = PAGE[PAGE.index("    def ask(key: str, value: str) -> None:") :]
        ask = ask[: ask.index("\n\n")]
        assert "users_table.filter =" not in ask
        assert "users_table.update()" not in ask
        assert 'with users_table._props.suspend_updates():\n            users_table._props["filter"] = terms' in ask
        assert "users_table.client.run_javascript(" in ask
        assert 'f"mounted_app.elements[{users_table.id}].props.filter = {json.dumps(terms)};"' in ask

    def test_how_many_are_shown_is_said(self):
        # The whole number from the start: Quasar first filters before the
        # label is there to be filled in.
        assert """ui.label(f"{len(users)} user{'s' if len(users) != 1 else ''}").classes(
            "users-count text-theme-secondary"
        ).props('role=status aria-live=polite')""" in PAGE
        assert 'ui.label("").classes("users-count' not in PAGE
        method = PAGE[PAGE.index('FILTER_METHOD = """') :]
        assert '"Showing " + shown.length + " of " + all' in method

    def test_behind_a_filter_button(self):
        assert 'ui.button(icon="filter_alt", color=None)' in PAGE
        assert "color: var(--color-text-primary);" in rule(".users-filter-toggle")
        assert '.users-filter-toggle[aria-expanded="true"]' in STYLES
        assert 'toggle._props["aria-label"] = "Filters"' in PAGE
        assert 'toggle._props["aria-expanded"] = "true" if opened else "false"' in PAGE
        assert "panel.set_visibility(False)" in PAGE
        assert "min-height: 44px;" in rule(".users-filter-toggle")

    def test_the_button_says_how_many_filters_are_in_use(self):
        assert 'f"Filters, {in_use} in use"' in PAGE
        assert "badge.set_visibility(in_use > 0)" in PAGE

    def test_filters_can_be_cleared(self):
        assert 'ui.button("Clear filters", on_click=clear_filters, color=None)' in PAGE
        assert "color: var(--color-brand-primary);" in rule(".users-filter-clear")

    def test_all_filters_one_size_and_clear_in_the_cell_after_them(self):
        assert "grid-column: -2 / -1;" in rule(".users-filter-clear")
        assert 'classes("users-filter")' in PAGE

    def test_two_filters_to_a_line_in_a_box_under_the_search(self):
        assert "grid-template-columns: repeat(2, minmax(0, 1fr));" in rule(".users-filters")
        assert "border: 1px solid var(--color-border-subtle);" in rule(".users-filters")
        assert "flex-direction: column;" in rule(".users-find-group")

    def test_search_button_and_filters_in_one_group_in_that_order(self):
        group = PAGE[PAGE.index('with ui.element("div").classes("users-find-group"):') :]
        search = group.index('placeholder="Search"')
        toggle = group.index('ui.button(icon="filter_alt"')
        panel = group.index('panel = ui.element("div").classes("users-filters")')
        clear = group.index('ui.button("Clear filters"')
        assert search < toggle < panel < clear
        # The group comes before the actions, as on the screen, on a phone
        # and on a wide page alike.
        assert PAGE.index('classes("users-find-group")') < PAGE.index('ui.element("div").classes("users-actions")')

    def test_the_panel_is_a_group_named_by_its_button(self):
        assert 'toggle._props["aria-controls"] = f"c{panel.id}"' in PAGE
        assert 'panel._props["aria-labelledby"] = f"c{toggle.id}"' in PAGE
        assert """.props('role="group"')""" in PAGE


def run_filter(rows: list, asked: dict) -> list:
    """FILTER_METHOD run in node on made-up rows; the user names it keeps."""

    from pages.admin.users import FILTER_METHOD

    script = (
        "global.document = { querySelector: () => null };\n"
        f"const filter = {FILTER_METHOD};\n"
        f"const rows = {json.dumps(rows)};\n"
        "const cols = Object.keys(rows[0]);\n"
        f"const shown = filter(rows, {json.dumps(json.dumps(asked))}, cols, (col, row) => row[col]);\n"
        "console.log(JSON.stringify(shown.map((row) => row.username)));\n"
    )
    out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)

    return json.loads(out.stdout)


ROWS = [
    {"username": "anna.berg@su.se", "realm": "su.se", "active": "Enabled", "admin": "No", "provisioning": "Auto",
     "group_list": ["Humsam"]},
    {"username": "erik.lund@gu.se", "realm": "gu.se", "active": "Disabled", "admin": "Yes", "provisioning": "Manual",
     "group_list": ["Humsam", "Krishantering, styrning och samverkan"]},
    {"username": "anna.ek@gu.se", "realm": "gu.se", "active": "Disabled", "admin": "No", "provisioning": "Auto",
     "group_list": []},
    {"username": "a+b(c)@x.se", "realm": "x.se", "active": "Enabled", "admin": "No", "provisioning": "Auto",
     "group_list": []},
]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
class TestTheFilterInTheBrowser:
    def test_a_plain_word_anywhere_in_any_column(self):
        assert run_filter(ROWS, {"q": "ANNA"}) == ["anna.berg@su.se", "anna.ek@gu.se"]
        assert run_filter(ROWS, {"q": "gu.se"}) == ["erik.lund@gu.se", "anna.ek@gu.se"]

    def test_wildcards_are_the_whole_cell(self):
        assert run_filter(ROWS, {"q": "*@su.se"}) == ["anna.berg@su.se"]
        assert run_filter(ROWS, {"q": "anna*"}) == ["anna.berg@su.se", "anna.ek@gu.se"]
        assert run_filter(ROWS, {"q": "anna.??@gu.se"}) == ["anna.ek@gu.se"]
        assert run_filter(ROWS, {"q": "*"}) == [row["username"] for row in ROWS]

    def test_the_rest_of_a_pattern_is_taken_as_it_is(self):
        assert run_filter(ROWS, {"q": "a+b(c)*"}) == ["a+b(c)@x.se"]
        assert run_filter(ROWS, {"q": "anna.berg@su?se"}) == ["anna.berg@su.se"]
        assert run_filter(ROWS, {"q": "anna.berg@su.s"}) == ["anna.berg@su.se"]  # plain: anywhere

    def test_many_stars_do_not_take_long(self):
        # As a regular expression, each * a .*, this took seconds on one
        # name; walked side by side, it is at most the pattern times the cell.
        import time

        rows = [{"username": "a" * 40, "realm": "x.se", "active": "Enabled", "admin": "No",
                 "provisioning": "Auto", "group_list": []}] * 200
        started = time.monotonic()
        assert run_filter(rows, {"q": "*a" * 10 + "b"}) == []
        assert run_filter(rows, {"q": "*a" * 10}) == ["a" * 40] * 200
        assert time.monotonic() - started < 2

    def test_stars_and_question_marks_together(self):
        assert run_filter(ROWS, {"q": "*.*@*.se"}) == ["anna.berg@su.se", "erik.lund@gu.se", "anna.ek@gu.se"]
        assert run_filter(ROWS, {"q": "*ek*"}) == ["anna.ek@gu.se"]
        assert run_filter(ROWS, {"q": "a**k@g?.se"}) == ["anna.ek@gu.se"]
        assert run_filter(ROWS, {"q": "e*k@g?.se"}) == []
        assert run_filter(ROWS, {"q": "*k@g?.se"}) == ["anna.ek@gu.se"]
        assert run_filter(ROWS, {"q": "?"}) == []

    def test_a_group_and_no_group(self):
        assert run_filter(ROWS, {"group": "Humsam"}) == ["anna.berg@su.se", "erik.lund@gu.se"]
        assert run_filter(ROWS, {"group": "Krishantering, styrning och samverkan"}) == ["erik.lund@gu.se"]
        assert run_filter(ROWS, {"group": "__none__"}) == ["anna.ek@gu.se", "a+b(c)@x.se"]
        assert run_filter(ROWS, {"group": "__none__", "realm": "gu.se"}) == ["anna.ek@gu.se"]

    def test_the_filters_and_the_search_together(self):
        assert run_filter(ROWS, {"active": "Disabled"}) == ["erik.lund@gu.se", "anna.ek@gu.se"]
        assert run_filter(ROWS, {"active": "Disabled", "realm": "gu.se", "admin": "No"}) == ["anna.ek@gu.se"]
        assert run_filter(ROWS, {"active": "Enabled", "q": "anna*"}) == ["anna.berg@su.se"]
        assert run_filter(ROWS, {"provisioning": "Manual"}) == ["erik.lund@gu.se"]


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
class TestLastLoginFilter:
    @staticmethod
    def rows():
        from datetime import datetime, timedelta, timezone

        def ago(days):
            when = datetime.now(timezone.utc) - timedelta(days=days)
            return when.strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        def row(name, last):
            return {"username": name, "realm": "x.se", "active": "Enabled", "admin": "No",
                    "provisioning": "Auto", "group_list": [], "last_login": last}

        return [row("today", ago(0)), row("ten", ago(10)), row("hundred", ago(100)),
                row("never", None), row("naive", ago(2)[:-1])]

    def test_choices_are_offered(self):
        assert '"last_login",\n                        "Last login",' in PAGE

    def test_within(self):
        assert run_filter(self.rows(), {"last_login": "within_7"}) == ["today", "naive"]
        assert run_filter(self.rows(), {"last_login": "within_30"}) == ["today", "ten", "naive"]

    def test_over_leaves_never_out(self):
        assert run_filter(self.rows(), {"last_login": "over_30"}) == ["hundred"]
        assert run_filter(self.rows(), {"last_login": "over_90"}) == ["hundred"]

    def test_never(self):
        assert run_filter(self.rows(), {"last_login": "never"}) == ["never"]

    def test_no_choice_is_no_filter(self):
        assert len(run_filter(self.rows(), {"last_login": ""})) == 5


class TestTheSameWordsOnTheEditGroupPage:
    def test_members_status_is_enabled_or_disabled(self):
        groups = (ROOT / "pages" / "admin" / "groups.py").read_text()
        edit = groups[groups.index("async def edit_group") :]

        assert 'user["active"] = "Enabled" if user.get("active", True) else "Disabled"' in edit
        assert '"name": "active",\n                    "label": "Status",' in edit
        assert '"label": "Active"' not in groups


class TestLastLogin:
    def test_shown_in_the_readers_zone(self):
        from zoneinfo import ZoneInfo

        from pages.admin.users import format_last_login

        value = "2026-12-15T10:23:01.123456Z"
        assert format_last_login(value) == "2026-12-15 10:23"
        assert format_last_login(value, ZoneInfo("Europe/Stockholm")) == "2026-12-15 11:23"
        assert format_last_login(value, ZoneInfo("Asia/Tokyo")) == "2026-12-15 19:23"

    def test_summer_time_follows_the_zone(self):
        from zoneinfo import ZoneInfo

        from pages.admin.users import format_last_login

        assert format_last_login("2026-07-01T10:00:00Z", ZoneInfo("Europe/Stockholm")) == "2026-07-01 12:00"

    def test_a_value_without_a_zone_is_taken_as_utc(self):
        from zoneinfo import ZoneInfo

        from pages.admin.users import format_last_login

        assert format_last_login("2026-12-15 10:23:01", ZoneInfo("Europe/Stockholm")) == "2026-12-15 11:23"

    def test_never_when_missing_and_the_text_when_unreadable(self):
        from pages.admin.users import format_last_login

        assert format_last_login(None) == "Never"
        assert format_last_login("") == "Never"
        assert format_last_login("garbage") == "garbage"

    def test_the_zone_is_the_one_on_the_user_page_and_utc_if_unknown(self):
        from unittest.mock import patch

        from pages.admin.users import reader_zone

        with patch("pages.admin.users.app") as app:
            app.storage.user = {"timezone": "Europe/Stockholm"}
            assert reader_zone()[1] == "Europe/Stockholm"
            app.storage.user = {"timezone": "Not/AZone"}
            assert reader_zone()[1] == "UTC"
            app.storage.user = {}
            assert reader_zone()[1] == "UTC"

    def test_the_column_names_the_zone_and_sorts_on_the_iso_value(self):
        column = PAGE[PAGE.index('"name": "last_login",') :]
        column = column[: column.index("},")]
        assert 'f"Last login ({zone_name})"' in column
        assert '"field": "last_login_display"' in column
        assert '"sortable": True' in column
        assert "rowA.last_login" in column and "rowB.last_login" in column

    def test_the_card_on_a_phone_has_it_too(self):
        item = PAGE[PAGE.index('"item",') :]
        assert "props.row.last_login_display" in item
