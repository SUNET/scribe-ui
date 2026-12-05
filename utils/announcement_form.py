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
What the announcements page checks and shows, apart from the page itself.

The backend reads a start or end with `datetime.fromisoformat`, and shows
a banner when the time is inside the window. So the page sends exactly one
of two shapes, "YYYY-MM-DD" (midnight) or "YYYY-MM-DD HH:MM[:SS]", and says
so in a field's own error rather than letting the backend's 500 become a
silent "nothing happened".
"""

import re
from datetime import datetime

from utils.announcement_html import plain_text, safe_message

SEVERITY_OPTIONS = {
    "info": "Info",
    "maintenance": "Maintenance",
    "major_incident": "Major incident",
}

# How a row's message reads when it has no words (only markup, stored
# before messages were reduced): a link with no text has no name.
NO_TEXT = "(no text)"

SHORT = 100

_WHEN = re.compile(
    r"^(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2})(?::(\d{2}))?)?$"
)

WHEN_ERROR = "Enter a date as YYYY-MM-DD, or a date and time as YYYY-MM-DD HH:MM."


# What a date with no time means, as the time the backend is sent: a start
# is the start of that day (the backend reads a bare date as midnight), an
# end is the end of it. Someone who writes an end date means "through that
# day"; sent as it stood it would end before the day began.
END_OF_DAY = "23:59:59"


def normalise_when(value, end: bool = False) -> str:
    """
    A start or end as the backend takes it; "" for none.

    A date with no time is the start of that day, or for an `end` the end of
    it (END_OF_DAY). A time that was written is kept as it was.

    Raises ValueError for anything that is not a real date (and time).
    """

    text = value.strip() if isinstance(value, str) else ""

    if not text:
        return ""

    match = _WHEN.match(text)

    if not match:
        raise ValueError(text)

    day, clock, seconds = match.groups()

    if clock is None:
        out = f"{day} {END_OF_DAY}" if end else day
    else:
        out = f"{day} {clock}" + (f":{seconds}" if seconds else "")

    # Rejects 2026-02-30 and 25:00; the pattern only checks the shape.
    datetime.fromisoformat(out)

    return out


def display_when(value, end: bool = False) -> str:
    """
    A stored start or end as it is written into a field, so that saving a
    window that was not touched sends back the time it had.

    A start is the date alone when it is midnight. An end is the date alone
    when it is the end of the day, which is what a date alone means for an
    end (normalise_when); an end at midnight keeps its time, since written
    as a date it would be saved a day later. No seconds when there are none.
    """

    if not isinstance(value, str) or not value.strip():
        return ""

    try:
        text = normalise_when(value)
    except ValueError:
        return value.strip()

    if " " not in text:
        # A date with no time is midnight to the backend, whichever it is.
        return f"{text} 00:00" if end else text

    day, clock = text.split(" ")

    if end and clock == END_OF_DAY:
        return day

    if not end and clock in ("00:00", "00:00:00"):
        return day

    if len(clock) == 8 and clock.endswith(":00"):
        return f"{day} {clock[:5]}"

    return f"{day} {clock}"


def date_part(value) -> str:
    """The date a field holds, for the calendar to show; "" if it is not one yet."""

    match = _WHEN.match(value.strip()) if isinstance(value, str) else None

    return match.group(1) if match else ""


def merge_date(current, picked) -> str:
    """
    What a field says after a date is picked: the picked date, with the time
    it already had. The calendar picks a day, not a time of day, and must not
    throw away one that was typed.
    """

    if not picked:
        return ""

    match = _WHEN.match(current.strip()) if isinstance(current, str) else None

    if match and match.group(2):
        return f"{picked} {match.group(2)}" + (f":{match.group(3)}" if match.group(3) else "")

    return picked


def check_form(message, starts, ends) -> tuple[dict, dict]:
    """
    The form's values as they will be sent, and what is wrong with it.

    Returns (clean, errors). `errors` is keyed by the field ("message",
    "starts", "ends") and holds the words to show on it; `clean` is only
    complete when `errors` is empty.
    """

    clean: dict = {}
    errors: dict = {}

    text = message if isinstance(message, str) else ""

    if not text.strip():
        errors["message"] = "Enter a message."
    else:
        # What is saved is what will be shown: text, emphasis and links only. A
        # message of nothing but markup would save as an empty banner.
        reduced = safe_message(text).strip()

        if not plain_text(reduced).strip():
            errors["message"] = "The message has no text. Only plain text, bold, italic and links are kept."
        else:
            clean["message"] = reduced

    parsed = {}

    for key, field, value in (("starts", "starts_at", starts), ("ends", "ends_at", ends)):
        try:
            clean[field] = normalise_when(value, end=key == "ends")
        except ValueError:
            errors[key] = WHEN_ERROR
        else:
            parsed[key] = clean[field]

    if "starts" in parsed and "ends" in parsed and parsed["starts"] and parsed["ends"]:
        if datetime.fromisoformat(parsed["ends"]) <= datetime.fromisoformat(parsed["starts"]):
            errors["ends"] = "The end must be after the start."

    return clean, errors


def prepare_row(ann: dict) -> dict:
    """An announcement from the backend, with what the table shows of it."""

    row = dict(ann)

    text = " ".join(plain_text(ann.get("message")).split())

    # The whole text is what the search and the sort look at; the table
    # shows the start of it.
    row["message_text"] = text
    row["message_short"] = (
        NO_TEXT if not text else text if len(text) <= SHORT else text[: SHORT - 1].rstrip() + "…"
    )
    row["severity_label"] = SEVERITY_OPTIONS.get(ann.get("severity"), SEVERITY_OPTIONS["info"])
    row["starts_at"] = ann.get("starts_at") or ""
    row["ends_at"] = ann.get("ends_at") or ""
    row["starts_label"] = display_when(row["starts_at"]) or "Immediately"
    row["ends_label"] = display_when(row["ends_at"], end=True) or "No end"
    row["enabled"] = bool(ann.get("enabled", True))
    row["enabled_label"] = "Yes" if row["enabled"] else "No"
    row["created_by_label"] = ann.get("created_by") or "Unknown"

    return row
