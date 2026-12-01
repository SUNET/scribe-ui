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
What an announcement's message may contain: plain text and links.

The message is written by an administrator and shown, as HTML, in a banner
on every page for every signed-in user. Left as it is, whatever is stored is
what runs in their browsers; so it is reduced to text and links, both when
it is saved and again when it is shown (the stored ones were never reduced).

A link is an `<a href>` to http, https or a path on the service itself
("/user"). Any other address ("javascript:", "data:", "//elsewhere") is not
a link: its text stays, the link goes. Every other tag goes and its text
stays; the contents of `script` and `style` go with them.
"""

import html
from html.parser import HTMLParser
from urllib.parse import urlsplit

LINK_SCHEMES = ("http", "https")


def safe_href(value) -> str | None:
    """The address if a message may link to it, else None."""

    if not isinstance(value, str):
        return None

    # Browsers ignore tabs, newlines and control characters inside an
    # address ("java\tscript:"), so the check is made on what they would see.
    address = "".join(ch for ch in value if ch > " " and ch != "\x7f")

    if not address:
        return None

    if address.startswith("/") and not address.startswith("//") and "\\" not in address:
        return address

    try:
        parts = urlsplit(address)
    except ValueError:
        return None

    if parts.scheme.lower() in LINK_SCHEMES and parts.netloc:
        return address

    return None


class _Reducer(HTMLParser):
    def __init__(self, links: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.links = links
        self.out: list[str] = []
        self.open_links: list[bool] = []
        self.skipping = 0

    def handle_starttag(self, tag, attrs) -> None:
        if tag in ("script", "style"):
            self.skipping += 1
            return

        if tag != "a":
            return

        # A browser ends a link where the next one begins, and the markup
        # saved should read the way it will be drawn.
        if self.open_links and self.open_links[-1]:
            self.out.append("</a>")
            self.open_links[-1] = False

        href = safe_href(dict(attrs).get("href")) if self.links else None
        self.open_links.append(href is not None)

        if href is not None:
            self.out.append(f'<a href="{html.escape(href, quote=True)}">')

    def handle_startendtag(self, tag, attrs) -> None:
        # <a/> encloses nothing: no link, and nothing to close.
        return

    def handle_endtag(self, tag) -> None:
        if tag in ("script", "style"):
            self.skipping = max(0, self.skipping - 1)
        elif tag == "a" and self.open_links and self.open_links.pop():
            self.out.append("</a>")

    def handle_data(self, data) -> None:
        if not self.skipping:
            self.out.append(html.escape(data, quote=False))

    def result(self) -> str:
        self.close()

        # A link left open is shut, so what follows the message is not
        # part of it.
        self.out.extend("</a>" for opened in self.open_links if opened)
        self.open_links = []

        return "".join(self.out)


def safe_message(message) -> str:
    """The message reduced to text and links, as HTML to show or to save."""

    if not isinstance(message, str):
        return ""

    reducer = _Reducer(links=True)
    reducer.feed(message)

    return reducer.result()


def plain_text(message) -> str:
    """The message's words with no markup: for a table cell, a label, a name."""

    if not isinstance(message, str):
        return ""

    reducer = _Reducer(links=False)
    reducer.feed(message)

    return html.unescape(reducer.result())
