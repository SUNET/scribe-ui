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

Every dialog in the service is a Quasar dialog, and Quasar does not catch Tab
from the last element (or Shift+Tab from the first): focus goes to the page
behind. dialog_focus.js, added to the head of every page, takes the two ends.
Why, and what is left alone, is in the script's own comment.
"""

import pathlib

SCRIPT = (pathlib.Path(__file__).with_name("dialog_focus.js")).read_text(
    encoding="utf-8"
)


def head_html() -> str:
    """
    The script, for the head of a page. Inline, and in the head: a script
    added later, over the socket, is never run (as the passphrase meter's).
    """

    return "<script>" + SCRIPT + "</script>"
