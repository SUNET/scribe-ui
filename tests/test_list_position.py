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
A list page that is where the reader left it (utils/list_position.py): the
Groups and Customers lists put the open customers and the card the reader left
from back where they were, for the tab only, and only on a return.
"""

import pathlib
import shutil
import subprocess

import pytest

from utils import list_position
from utils.list_position import (
    LIST_POSITION_SCRIPT,
    back_to_list,
    mark_group,
    mark_item,
    mark_leaves,
)

ROOT = pathlib.Path(__file__).parent.parent


def source(path: str) -> str:
    return (ROOT / path).read_text()


class FakeElement:
    def __init__(self):
        self._props = {}


class TestTheMarks:
    def test_the_marks_are_set_as_values_so_a_quote_in_a_name_stays_in_the_name(self):
        group = mark_group(FakeElement(), 'Uni "A"')
        item = mark_item(FakeElement(), "id-1")
        leaves = mark_leaves(FakeElement(), "edit")

        assert group._props["data-list-group"] == 'Uni "A"'
        assert item._props["data-list-item"] == "id-1"
        assert leaves._props["data-list-leaves"] == "edit"

    def test_an_id_that_is_not_text_is_made_text(self):
        assert mark_item(FakeElement(), 7)._props["data-list-item"] == "7"


class TestTheScript:
    def test_the_numbers_are_filled_in_and_nothing_is_left_to_fill(self):
        for name in ("ARMED_SECONDS", "GIVE_UP_MS", "SETTLE_FRAMES", "SETTLE_MS"):
            assert f"__{name}__" not in LIST_POSITION_SCRIPT

        assert f"var GIVE_UP_MS = {list_position.GIVE_UP_MS};" in LIST_POSITION_SCRIPT

    def test_it_stays_in_the_tab(self):
        for forbidden in ("fetch(", "XMLHttpRequest", "sendBeacon", "localStorage", "document.cookie", "innerHTML", "eval("):
            assert forbidden not in LIST_POSITION_SCRIPT

        assert "sessionStorage" in LIST_POSITION_SCRIPT

    def test_the_list_is_hidden_and_still_only_while_it_is_put_back(self):
        assert "html.scribe-restoring" in LIST_POSITION_SCRIPT
        assert "transition: none" in LIST_POSITION_SCRIPT
        assert "root.classList.remove(\"scribe-restoring\")" in LIST_POSITION_SCRIPT

    def test_focus_comes_back_only_for_a_reader_who_left_with_the_keyboard(self):
        assert "keyboard: event.detail === 0" in LIST_POSITION_SCRIPT
        assert "saved.keyboard === true" in LIST_POSITION_SCRIPT

    def test_it_scrolls_without_animation(self):
        assert 'behavior: "instant"' in LIST_POSITION_SCRIPT
        assert "smooth" not in LIST_POSITION_SCRIPT


class TestBackToList:
    def test_it_arms_the_list_and_then_goes_there(self, monkeypatch):
        calls = []
        monkeypatch.setattr(list_position.ui, "run_javascript", lambda js: calls.append(("js", js)))
        monkeypatch.setattr(list_position.ui.navigate, "to", lambda path: calls.append(("to", path)))

        back_to_list("/admin")

        assert calls == [
            ("js", 'window.scribeListPosition && window.scribeListPosition.arm("/admin");'),
            ("to", "/admin"),
        ]


class TestThePagesUseIt:
    def test_the_group_cards_mark_what_leaves_the_list(self):
        group = source("utils/group.py")

        assert "mark_item(ui.card()" in group
        assert 'leaves="statistics"' in group
        assert 'leaves="edit"' in group

    def test_the_customer_cards_mark_edit(self):
        customer = source("utils/customer.py")

        assert "mark_item(" in customer
        assert 'mark_leaves(control, "edit")' in customer

    def test_each_customer_in_groups_is_a_group_that_can_be_opened_again(self):
        assert "mark_group(expansions[customer_name], customer_name)" in source("pages/admin/groups.py")

    def test_every_page_that_leaves_or_returns_has_the_script(self):
        groups = source("pages/admin/groups.py")
        customers = source("pages/admin/customers.py")

        assert groups.count("ui.add_head_html(LIST_POSITION_SCRIPT)") == 3
        assert customers.count("ui.add_head_html(LIST_POSITION_SCRIPT)") == 2

    def test_cancel_back_and_a_save_that_worked_are_returns(self):
        groups = source("pages/admin/groups.py")
        customers = source("pages/admin/customers.py")

        assert 'back_to_list("/admin")' in groups
        assert '"Back to groups"' in groups
        assert 'back_to_list("/admin/customers")' in customers
        assert customers.count('back_to_list("/admin/customers")') == 2
        assert 'back_to_list("/admin")' in source("utils/helpers.py")

    def test_a_save_that_failed_stays_on_the_page(self):
        helpers = source("utils/helpers.py")
        start = helpers.index("def save_group(")
        body = helpers[start:]

        assert body.index("back_to_list") < body.index("except httpx.HTTPError")


class TestTheScriptRunsOnMadeUpPages:
    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_leaving_and_coming_back(self):
        """
        tests/js/list_position.test.js runs the script with a stand-in for the
        page and the tab's storage: what is remembered on leaving, what is put
        back on Back / Cancel / Save, and that anything else starts at the top.
        """

        result = subprocess.run(
            ["node", "--test", "tests/js/list_position.test.js"],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=ROOT,
        )

        assert result.returncode == 0, result.stdout + result.stderr
