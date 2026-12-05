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
What an announcement's message may contain: plain text, links and emphasis.

The message is written by an administrator and shown, as HTML, in a banner
on every page for every signed-in user. Left as it is, whatever is stored is
what runs in their browsers; so it is reduced to text, links and emphasis, both
when it is saved and again when it is shown (the stored ones were never
reduced).

A link is an `<a href>` to http, https or a path on the service itself
("/user"). Any other address ("javascript:", "data:", "//elsewhere") is not
a link: its text stays, the link goes. Emphasis is `b`, `strong`, `i` and
`em`, with no attributes at all ("<b onclick=...>" is "<b>"), at most
MAX_OPEN_TAGS tags open at once. Every other tag goes and its text stays; the contents of `script` and `style` go with them.

What is drawn is always well nested: a tag that ends out of order closes what
is inside it and opens that again after it, so reducing the result a second
time changes nothing.
"""

import html
from html.parser import HTMLParser
from urllib.parse import urlsplit

LINK_SCHEMES = ("http", "https")

EMPHASIS = ("b", "strong", "i", "em")

# More than this many tags open at once is not a message but an attack on the
# browser's nesting, and on the work of reading it: a tag that would be open
# beyond it is dropped and its words kept.
MAX_OPEN_TAGS = 20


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
    """
    Reads a message and writes it back as text, links and emphasis. `links`
    is False for plain text, where every tag goes.

    `stack` is what is open, innermost last, as (tag, address, drawn): a link
    that is not one is on it too with drawn False, so that its end tag finds
    it and not something else. It never holds more than MAX_OPEN_TAGS.
    """

    def __init__(self, links: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.links = links
        self.out: list[str] = []
        self.stack: list[tuple] = []
        self.skipping = 0

    def _opening(self, tag, address) -> str:
        if tag == "a":
            return f'<a href="{html.escape(address, quote=True)}">'

        return f"<{tag}>"

    def _end(self, tag) -> None:
        """
        Close the innermost `tag` that is open. What is inside it is closed
        first and opened again after it, as a browser would draw it, so what
        is written is well nested.
        """

        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                break
        else:
            return

        inside = self.stack[index + 1 :]
        _, _, drawn = self.stack[index]

        if drawn:
            for name, _, was_drawn in reversed(inside):
                if was_drawn:
                    self.out.append(f"</{name}>")

            self.out.append(f"</{tag}>")

        del self.stack[index:]

        if drawn:
            for name, address, was_drawn in inside:
                if was_drawn:
                    self.out.append(self._opening(name, address))

        self.stack.extend(inside)

    def handle_starttag(self, tag, attrs) -> None:
        if tag in ("script", "style"):
            self.skipping += 1
            return

        if not self.links:
            return

        if tag not in EMPHASIS and tag != "a":
            return

        if tag in EMPHASIS:
            if len(self.stack) < MAX_OPEN_TAGS:
                self.stack.append((tag, None, True))
                self.out.append(f"<{tag}>")

            return

        # A browser ends a link where the next one begins, and the markup
        # saved should read the way it will be drawn.
        if any(name == "a" and drawn for name, _, drawn in self.stack):
            self._end("a")

        if len(self.stack) >= MAX_OPEN_TAGS:
            return

        href = safe_href(dict(attrs).get("href"))
        self.stack.append(("a", href, href is not None))

        if href is not None:
            self.out.append(self._opening("a", href))

    def handle_startendtag(self, tag, attrs) -> None:
        # <a/> and <b/> enclose nothing: no link, no emphasis, nothing to close.
        return

    def handle_endtag(self, tag) -> None:
        if tag in ("script", "style"):
            self.skipping = max(0, self.skipping - 1)
        elif self.links and (tag == "a" or tag in EMPHASIS):
            self._end(tag)

    def handle_data(self, data) -> None:
        if not self.skipping:
            self.out.append(html.escape(data, quote=False))

    def result(self) -> str:
        self.close()

        # Whatever is left open is shut, so what follows the message is not
        # part of it.
        self.out.extend(
            f"</{name}>" for name, _, drawn in reversed(self.stack) if drawn
        )
        self.stack = []

        return "".join(self.out)


def safe_message(message) -> str:
    """The message reduced to text, links and emphasis, as HTML to show or to save."""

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
