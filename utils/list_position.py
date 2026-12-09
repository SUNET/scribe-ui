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
A list page that is where the reader left it when they come back.

The Groups and Customers pages are lists of cards, built again from the top
every time they are opened. A reader who opens a card's Statistics or Edit and
comes back (with the browser's Back, or with Back / Cancel / Save on the page)
found the list at its top with every customer folded, and had to find the
card again.

This remembers, for the tab only (sessionStorage, never the server), which
folded groups were open and where the card the reader left from stood on the
screen, and puts both back when they return: the groups open again, and the
list scrolled so that the card is on the same line of the screen as when they
left. The page then looks as it did, with nothing moving. A reader who left
with the keyboard also gets focus back on the button they used; one who left
with a pointer does not (the button would only look pressed).

It is the browser that knows all of this, so it is a script and not Python:
the page is built before anything is known about the tab. The pages only mark
what is what:

- `data-list-item` on a card, with a value that names it (its id);
- `data-list-leaves` on the button that leaves the page from that card
  (Statistics, Edit), with the name of the action; and
- `data-list-group` on a folded group (a customer's expansion) that holds
  cards, with a value that names it.

A page that the reader goes back from (Back to groups, Cancel, a Save that
worked) calls `back_to_list()`. Coming back with the browser's own Back needs
nothing: the browser says so.

What it does not do: a visit that is neither (the menu, a typed address,
a reload) starts at the top as it always has, and what was remembered is
dropped. Nothing remembered is trusted: a value that is not text, a card that
is gone and a group that is gone are left out, and the page opens as usual.
"""

import json

from nicegui import ui

# How long a Back / Cancel / Save stays "on its way back" to the list: long
# enough for the page to load, short enough that a Save that failed and left
# the reader on the edit page does not turn a visit to the list next hour
# into one that jumps.
ARMED_SECONDS = 120

# How long the page waits for the card to appear before it gives up and
# shows the list as it is: a card that was deleted, or a slow response.
GIVE_UP_MS = 5000

# Where the card is placed is checked each frame until it has stayed put for
# this many (the groups opening takes a few frames in Quasar), but no longer
# than this.
SETTLE_FRAMES = 3
SETTLE_MS = 1000

LIST_POSITION_SCRIPT = (
    """
<style>
/* Applied by the script while a list is being put back, and only then: the
   list is out of sight and nothing animates, so the reader sees the page as
   it was left, not the groups opening or the list moving. */
html.scribe-restoring [data-list-item],
html.scribe-restoring [data-list-group] {
    visibility: hidden;
}
html.scribe-restoring [data-list-group],
html.scribe-restoring [data-list-group] * {
    transition: none !important;
    animation: none !important;
}
</style>
<script>
(function () {
    "use strict";

    var PREFIX = "scribe-list-position:";
    var ARMED_MS = __ARMED_SECONDS__ * 1000;
    var GIVE_UP_MS = __GIVE_UP_MS__;
    var SETTLE_FRAMES = __SETTLE_FRAMES__;
    var SETTLE_MS = __SETTLE_MS__;
    var root = document.documentElement;

    function read(path) {
        try {
            var value = JSON.parse(sessionStorage.getItem(PREFIX + path));
            return value && typeof value === "object" ? value : null;
        } catch (error) {
            return null;
        }
    }

    function write(path, value) {
        try {
            sessionStorage.setItem(PREFIX + path, JSON.stringify(value));
        } catch (error) {
            /* storage can be full or refused: then nothing is remembered */
        }
    }

    function forget(path) {
        try {
            sessionStorage.removeItem(PREFIX + path);
        } catch (error) {
            /* as above */
        }
    }

    function named(attribute, value) {
        var found = document.querySelectorAll("[" + attribute + "]");

        for (var at = 0; at < found.length; at += 1) {
            if (found[at].getAttribute(attribute) === value) {
                return found[at];
            }
        }

        return null;
    }

    // The nearest ancestor that scrolls (the Groups list is in a scroll
    // area of its own), or null for the page.
    function scroller(element) {
        for (var node = element.parentElement; node && node !== document.body; node = node.parentElement) {
            var overflow = getComputedStyle(node).overflowY;

            if ((overflow === "auto" || overflow === "scroll") && node.scrollHeight > node.clientHeight) {
                return node;
            }
        }

        return null;
    }

    function scrollBy(element, delta) {
        var parent = scroller(element);

        if (parent) {
            parent.scrollTo({ top: parent.scrollTop + delta, left: parent.scrollLeft, behavior: "instant" });
        } else {
            window.scrollBy({ top: delta, left: 0, behavior: "instant" });
        }
    }

    // Leaving: from a card's own Statistics / Edit button.
    document.addEventListener("click", function (event) {
        var leaves = event.target.closest ? event.target.closest("[data-list-leaves]") : null;
        var item = leaves ? leaves.closest("[data-list-item]") : null;

        if (!item) {
            return;
        }

        var open = [];
        var groups = document.querySelectorAll("[data-list-group]");

        for (var at = 0; at < groups.length; at += 1) {
            if (groups[at].classList.contains("q-expansion-item--expanded")) {
                open.push(groups[at].getAttribute("data-list-group"));
            }
        }

        write(location.pathname, {
            item: item.getAttribute("data-list-item"),
            action: leaves.getAttribute("data-list-leaves"),
            top: item.getBoundingClientRect().top,
            open: open,
            // A click with a pointer has a count of 1 or more; Enter and
            // Space on a button (and a screen reader's activation) have 0.
            keyboard: event.detail === 0,
            armed: 0,
        });
    }, true);

    // Called by a page on its way back to the list (Back, Cancel, a Save
    // that worked): the visit that follows is a return, not a first visit.
    window.scribeListPosition = {
        arm: function (path) {
            var saved = read(path);

            if (saved) {
                saved.armed = Date.now();
                write(path, saved);
            }
        },
    };

    // Coming back.
    var saved = read(location.pathname);

    if (!saved) {
        return;
    }

    var entry = performance.getEntriesByType ? performance.getEntriesByType("navigation")[0] : null;
    var viaHistory = !!entry && entry.type === "back_forward";
    var armed = typeof saved.armed === "number" && saved.armed > 0 && Date.now() - saved.armed < ARMED_MS;

    if (!viaHistory && !armed) {
        forget(location.pathname);

        return;
    }

    // The browser's Back can be pressed again later, and should find the
    // same; a Back / Cancel / Save is one return and is used up.
    if (!viaHistory) {
        forget(location.pathname);
    }

    if (typeof saved.item !== "string" || typeof saved.top !== "number" || !isFinite(saved.top)) {
        return;
    }

    var wanted = Array.isArray(saved.open)
        ? saved.open.filter(function (name) { return typeof name === "string"; })
        : [];
    var started = Date.now();
    var settling = 0;
    var finished = false;
    var observer = null;

    root.classList.add("scribe-restoring");

    function finish() {
        if (finished) {
            return;
        }

        finished = true;

        if (observer) {
            observer.disconnect();
        }

        root.classList.remove("scribe-restoring");

        var item = named("data-list-item", saved.item);
        var button = null;

        if (item && typeof saved.action === "string") {
            var buttons = item.querySelectorAll("[data-list-leaves]");

            for (var at = 0; at < buttons.length; at += 1) {
                if (buttons[at].getAttribute("data-list-leaves") === saved.action) {
                    button = buttons[at];
                }
            }
        }

        // Focus is where a keyboard reader was; for one with a pointer the
        // button would only look pressed.
        if (button && saved.keyboard === true) {
            button.focus({ preventScroll: true });
        }
    }

    function settle(still) {
        if (finished) {
            return;
        }

        var item = named("data-list-item", saved.item);

        if (!item) {
            finish();

            return;
        }

        var box = item.getBoundingClientRect();

        // Hidden inside a group that has not opened (yet): nothing to place.
        if (box.height > 0) {
            var delta = box.top - saved.top;

            if (Math.abs(delta) >= 1) {
                scrollBy(item, delta);
                still = 0;
            } else {
                still += 1;
            }
        }

        if (still >= SETTLE_FRAMES || Date.now() - settling > SETTLE_MS) {
            finish();

            return;
        }

        requestAnimationFrame(function () { settle(still); });
    }

    function attempt() {
        if (finished || settling) {
            return;
        }

        var item = named("data-list-item", saved.item);

        if (!item) {
            if (Date.now() - started > GIVE_UP_MS) {
                finish();
            }

            return;
        }

        // Every group that was open has to be there before the card can be
        // found in the place it was.
        var groups = wanted.map(function (name) { return named("data-list-group", name); });

        if (groups.some(function (group) { return !group; }) && Date.now() - started < GIVE_UP_MS) {
            return;
        }

        groups.forEach(function (group) {
            if (group && !group.classList.contains("q-expansion-item--expanded")) {
                var header = group.querySelector(".q-expansion-item__container > .q-item");

                if (header) {
                    header.click();
                }
            }
        });

        settling = Date.now();
        requestAnimationFrame(function () { settle(0); });
    }

    observer = new MutationObserver(attempt);
    observer.observe(root, { childList: true, subtree: true });
    document.addEventListener("DOMContentLoaded", attempt);

    // A list that never comes (no groups, an error) is shown as it is.
    setTimeout(function () {
        if (!settling) {
            finish();
        }
    }, GIVE_UP_MS + 500);
})();
</script>
""".replace("__ARMED_SECONDS__", str(ARMED_SECONDS))
    .replace("__GIVE_UP_MS__", str(GIVE_UP_MS))
    .replace("__SETTLE_FRAMES__", str(SETTLE_FRAMES))
    .replace("__SETTLE_MS__", str(SETTLE_MS))
)


def mark(element: ui.element, name: str, value: str) -> ui.element:
    """
    Put one of the `data-list-*` attributes on an element. Set as a value, not
    through props(): a customer's name can hold a quote, which a props string
    would take apart.
    """

    element._props[name] = value

    return element


def mark_item(element: ui.element, item_id: str) -> ui.element:
    """A card the reader can leave the list from, named by its id."""

    return mark(element, "data-list-item", str(item_id))


def mark_leaves(element: ui.element, action: str) -> ui.element:
    """The button on a card that leaves the list ("statistics", "edit")."""

    return mark(element, "data-list-leaves", action)


def mark_group(element: ui.element, key: str) -> ui.element:
    """A folded group that holds cards (a customer's), named by its key."""

    return mark(element, "data-list-group", str(key))


def back_to_list(path: str) -> None:
    """
    Go to the list the reader came from, as a return: Back, Cancel and a Save
    that worked. `path` is the list's own address, a constant of the page.
    """

    ui.run_javascript(
        "window.scribeListPosition && window.scribeListPosition.arm("
        + json.dumps(path)
        + ");"
    )
    ui.navigate.to(path)
