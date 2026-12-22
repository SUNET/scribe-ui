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
Tab stays inside an open dialog (F-99, WCAG 2.4.3).

The behaviour is judged in tests/js/dialog_focus.test.js, which this runs when
node is there. What is tested here is the rest: that every page that can open a
dialog carries the script, that it is in the head (a script added later, over
the socket, is never run), and that it reads, stores and sends nothing.
"""

import pathlib
import re
import shutil
import subprocess

import pytest

import utils.dialog_focus as module

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = (ROOT / "utils" / "dialog_focus.js").read_text()
COMMON = (ROOT / "utils" / "common.py").read_text()
MAIN = (ROOT / "main.py").read_text()

# Pages that do not go through page_init and so add the script themselves, or
# have no dialog to keep Tab in. Say which, so a new page is a decision.
OWN_HEAD = {"main.py"}
NO_DIALOG = {"pages/status.py"}


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_dialog_focus_in_node():
    done = subprocess.run(
        ["node", "--test", str(ROOT / "tests" / "js" / "dialog_focus.test.js")],
        capture_output=True,
        text=True,
    )

    assert done.returncode == 0, done.stdout[-3000:]


def code(text: str) -> str:
    """The script without its comments, which talk about what it does not do."""

    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)

    return "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("//")
    )


def test_head_html_is_the_script_inline():
    html = module.head_html()

    assert html.startswith("<script>") and html.endswith("</script>")
    assert module.SCRIPT == SCRIPT
    # Nothing in it can end the element early.
    assert "</script" not in SCRIPT.lower()


def test_page_init_adds_it_to_the_head_of_every_page():
    assert "from utils.dialog_focus import head_html as dialog_focus_head" in COMMON
    assert "ui.add_head_html(dialog_focus_head())" in COMMON


def test_the_sign_in_page_adds_it_too():
    assert "ui.add_head_html(dialog_focus_head())" in MAIN
    # In the page function itself, ahead of anything that waits.
    index = MAIN.index("async def index(")
    assert index < MAIN.index("ui.add_head_html(dialog_focus_head())") < MAIN.index(
        "render_cookie_notice_row(", index
    )


def test_every_page_goes_through_page_init_or_says_why_not():
    for path in sorted((ROOT / "pages").rglob("*.py")):
        text = path.read_text()
        name = str(path.relative_to(ROOT))
        if not re.search(r"^\s*@ui\.page\(", text, re.M) or name in NO_DIALOG:
            continue

        assert "page_init(" in text, (
            f"{name} is a page that does not call page_init, so it has no "
            "dialog_focus script: add it, or say why it has no dialog"
        )


def test_the_script_reads_stores_and_sends_nothing():
    text = code(SCRIPT)

    for forbidden in (
        "fetch(",
        "XMLHttpRequest",
        "sendBeacon",
        "WebSocket",
        "localStorage",
        "sessionStorage",
        "document.cookie",
        "eval(",
        "new Function",
        "innerHTML",
        ".value",
    ):
        assert forbidden not in text, forbidden


def test_it_is_not_on_the_quick_jump_dialog():
    # Quick Jump is seamless on purpose (no backdrop, left by clicking the page);
    # the script keeps to dialogs that say they are modal.
    assert 'aria-modal="true"' in SCRIPT
    assert "seamless" in (ROOT / "utils" / "transcript_editor.py").read_text()
