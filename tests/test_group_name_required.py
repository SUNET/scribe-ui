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

"""
A group has to have a name (F-89, 3.3.2): the field says so, and Create and
Save group are not on offer while it is empty.
"""

import pathlib

import pytest

from utils.group import has_a_name

ROOT = pathlib.Path(__file__).resolve().parent.parent
GROUPS = (ROOT / "pages" / "admin" / "groups.py").read_text()
CREATE = GROUPS[GROUPS.index("def create_group_dialog") :]
CREATE = CREATE[: CREATE.index("\ndef ", 10)]


class TestHasAName:
    @pytest.mark.parametrize("value", [None, "", " ", "   ", "\t", "\n", " "])
    def test_nothing_or_blank_is_not_a_name(self, value):
        assert has_a_name(value) is False

    @pytest.mark.parametrize("value", ["a", "Fisk", "  Fisk  ", "Grupp 1", 0, 7])
    def test_anything_with_something_in_it_is_a_name(self, value):
        assert has_a_name(value) is True


class TestTheCreateDialog:
    def test_the_field_is_required_and_says_so(self):
        field = CREATE[CREATE.index('ui.input("Group name")') :]
        field = field[: field.index(")\n            )")]

        assert "required" in field
        assert 'hint="Required"' in field

    def test_create_follows_the_name(self):
        assert "create_button.bind_enabled_from(" in CREATE
        assert 'name_input, "value", backward=has_a_name' in CREATE

    def test_a_click_that_gets_through_still_does_nothing_without_a_name(self):
        body = CREATE[CREATE.index("def do_create()") :]
        first = body[: body.index("try:")]

        assert "if not has_a_name(name_input.value):" in first
        assert "return" in first
        # Before anything is sent.
        assert body.index("has_a_name") < body.index("httpx.post")


class TestTheEditPage:
    def test_the_field_is_required_and_says_so(self):
        field = GROUPS[GROUPS.index('ui.input("Group name", value=group["name"])') :]
        field = field[: field.index(".classes")]

        assert "required" in field
        assert 'hint="Required"' in field

    def test_save_follows_the_name(self):
        assert "save_button.bind_enabled_from(" in GROUPS
        assert 'name_input, "value", backward=has_a_name' in GROUPS

    def test_the_button_is_bound_after_the_field_exists(self):
        assert GROUPS.index('ui.input("Group name", value=group["name"])') < (
            GROUPS.index("save_button.bind_enabled_from(")
        )

    def test_a_click_that_gets_through_still_saves_nothing_without_a_name(self):
        body = GROUPS[GROUPS.index("def do_save()") :]

        assert "if not has_a_name(name_input.value):" in body[:200]
        assert body.index("has_a_name") < body.index("save_group(")
