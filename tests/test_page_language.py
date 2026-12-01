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

"""The language of the pages (WCAG 3.1.1): every page says what it is written in."""

import ast
import pathlib
import typing

import nicegui
from nicegui.language import Language

ROOT = pathlib.Path(__file__).resolve().parent.parent
NICEGUI = pathlib.Path(nicegui.__file__).parent


def run_keywords() -> dict:
    """The keyword arguments of main.py's ui.run(...), as written."""

    tree = ast.parse((ROOT / "main.py").read_text())

    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "run"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "ui"
        ):
            return {k.arg: k.value for k in node.keywords if k.arg}

    raise AssertionError("main.py has no ui.run(...)")


class TestThePagesSayWhichLanguageTheyAreIn:
    def test_the_interface_is_english(self):
        language = run_keywords().get("language")

        assert isinstance(language, ast.Constant) and language.value == "en-US"

    def test_it_is_a_language_nicegui_and_quasar_know(self):
        assert "en-US" in typing.get_args(Language)

    def test_nicegui_puts_it_on_the_html_element(self):
        # What the fix leans on: if a NiceGUI upgrade moves this, the pages
        # lose their lang again without anything else failing.
        template = (NICEGUI / "templates" / "index.html").read_text()

        assert '<html{% if html_lang %} lang="{{ html_lang }}"' in template

        client = (NICEGUI / "client.py").read_text()

        assert "html_lang = self.page.resolve_language()" in client

    def test_no_page_of_ours_sets_another_language(self):
        # A page's own language= would override the app's; one that is
        # wanted later is a decision of its own, and this test is told.
        for path in (ROOT / "pages").rglob("*.py"):
            tree = ast.parse(path.read_text())

            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "page"
                ):
                    assert not any(k.arg == "language" for k in node.keywords), path
