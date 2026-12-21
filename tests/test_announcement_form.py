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

"""What the announcements form checks, and what its table shows."""

import pytest

from utils.announcement_form import (
    END_OF_DAY,
    NO_TEXT,
    SHORT,
    WHEN_ERROR,
    check_form,
    date_part,
    display_when,
    merge_date,
    normalise_when,
    prepare_row,
)


class TestWhen:
    @pytest.mark.parametrize(
        "typed, sent",
        [
            ("2026-12-01", "2026-12-01"),
            ("  2026-12-01  ", "2026-12-01"),
            ("2026-12-01 14:00", "2026-12-01 14:00"),
            ("2026-12-01 14:00:30", "2026-12-01 14:00:30"),
            ("2026-12-01T14:00", "2026-12-01 14:00"),
            ("", ""),
            ("   ", ""),
            (None, ""),
        ],
    )
    def test_what_is_sent(self, typed, sent):
        assert normalise_when(typed) == sent

    @pytest.mark.parametrize(
        "typed",
        [
            "tomorrow",
            "2026-12",
            "2026-13-01",
            "2026-02-30",
            "2026-12-01 25:00",
            "2026-12-01 14:60",
            "2026-12-01 14",
            "2026-12-01 14:00+01:00",
            "2026-12-01 14:00Z",
            "20261201",
            "1/12/2026",
            "2026-12-01; drop table",
        ],
    )
    def test_what_is_refused(self, typed):
        # The backend reads it with datetime.fromisoformat and answers a
        # value it cannot read with a 500; an aware time it cannot store.
        with pytest.raises(ValueError):
            normalise_when(typed)

    @pytest.mark.parametrize(
        "stored, shown",
        [
            ("2026-12-01 00:00:00", "2026-12-01"),
            ("2026-12-01 14:00:00", "2026-12-01 14:00"),
            ("2026-12-01 14:05:09", "2026-12-01 14:05:09"),
            ("2026-12-01", "2026-12-01"),
            (None, ""),
            ("", ""),
        ],
    )
    def test_a_stored_time_as_it_is_written_in_a_field(self, stored, shown):
        assert display_when(stored) == shown

    @pytest.mark.parametrize("stored", ["2026-12-01 14:00:00", "2026-12-01 09:30:00", "2026-12-01 00:00:00", "2026-12-01 23:59:59"])
    def test_saving_what_was_not_touched_keeps_its_time(self, stored):
        # The old edit dialog cut a stored time down to its date, so saving
        # an announcement moved it to midnight.
        from datetime import datetime

        sent = normalise_when(display_when(stored))

        assert datetime.fromisoformat(sent) == datetime.fromisoformat(stored)

    def test_a_start_with_no_time_is_the_start_of_the_day(self):
        assert normalise_when("2026-12-01") == "2026-12-01"
        assert normalise_when("2026-12-01", end=False) == "2026-12-01"

    def test_an_end_with_no_time_is_the_end_of_the_day(self):
        # The backend reads a bare date as midnight, which for an end would
        # be before the day began: "ends 5 December" means through the 5th.
        assert END_OF_DAY == "23:59:59"
        assert normalise_when("2026-12-05", end=True) == "2026-12-05 23:59:59"
        assert normalise_when("  2026-12-05  ", end=True) == "2026-12-05 23:59:59"

    @pytest.mark.parametrize("typed", ["2026-12-05 00:00", "2026-12-05 14:00", "2026-12-05 14:00:30", "2026-12-05T08:30"])
    def test_an_end_with_a_time_keeps_it(self, typed):
        assert normalise_when(typed, end=True) == normalise_when(typed)

    def test_no_end_is_still_no_end(self):
        assert normalise_when("", end=True) == "" and normalise_when(None, end=True) == ""

    @pytest.mark.parametrize("typed", ["tomorrow", "2026-02-30", "2026-12-01 25:00"])
    def test_an_end_that_is_not_a_date_is_still_refused(self, typed):
        with pytest.raises(ValueError):
            normalise_when(typed, end=True)

    @pytest.mark.parametrize(
        "stored, shown",
        [
            ("2026-12-01 23:59:59", "2026-12-01"),
            ("2026-12-01T23:59:59", "2026-12-01"),
            ("2026-12-01 14:00:00", "2026-12-01 14:00"),
            ("2026-12-01 14:05:09", "2026-12-01 14:05:09"),
            # Midnight, from a date with no time before this: shown as what
            # it is, since a date alone would be saved as the end of the day.
            ("2026-12-01 00:00:00", "2026-12-01 00:00"),
            ("2026-12-01", "2026-12-01 00:00"),
            (None, ""),
            ("", ""),
        ],
    )
    def test_a_stored_end_as_it_is_written_in_a_field(self, stored, shown):
        assert display_when(stored, end=True) == shown

    @pytest.mark.parametrize(
        "stored",
        ["2026-12-01 23:59:59", "2026-12-01 14:00:00", "2026-12-01 00:00:00", "2026-12-01", "2026-12-01 23:59:00"],
    )
    def test_saving_an_end_that_was_not_touched_keeps_it(self, stored):
        # Whatever the backend holds, what the field shows is what is sent
        # back: an end a person never changed does not move by a day.
        from datetime import datetime

        sent = normalise_when(display_when(stored, end=True), end=True)

        assert datetime.fromisoformat(sent) == datetime.fromisoformat(stored)

    def test_the_calendar_shows_the_date_of_what_is_typed(self):
        assert date_part("2026-12-01 14:00") == "2026-12-01"
        assert date_part("2026-12-01") == "2026-12-01"
        assert date_part("2026-12-0") == ""
        assert date_part("") == "" and date_part(None) == ""

    def test_picking_a_day_keeps_a_time_already_there(self):
        assert merge_date("2026-12-01 14:00", "2026-12-05") == "2026-12-05 14:00"
        assert merge_date("2026-12-01 14:00:30", "2026-12-05") == "2026-12-05 14:00:30"
        assert merge_date("2026-12-01", "2026-12-05") == "2026-12-05"
        assert merge_date("", "2026-12-05") == "2026-12-05"
        assert merge_date("junk", "2026-12-05") == "2026-12-05"

    def test_unpicking_the_day_empties_the_field(self):
        assert merge_date("2026-12-01 14:00", None) == ""
        assert merge_date("2026-12-01", "") == ""


class TestCheckForm:
    def test_a_good_form(self):
        clean, errors = check_form("Maintenance <b>tonight</b>", "2026-12-01", "2026-12-02 06:00")

        assert errors == {}
        assert clean == {
            "message": "Maintenance <b>tonight</b>",
            "starts_at": "2026-12-01",
            "ends_at": "2026-12-02 06:00",
        }

    def test_the_dates_are_optional(self):
        clean, errors = check_form("Hello", "", None)

        assert errors == {} and clean["starts_at"] == "" and clean["ends_at"] == ""

    @pytest.mark.parametrize("message", ["", "   ", "\n\t", None, 5])
    def test_a_message_is_required(self, message):
        clean, errors = check_form(message, "", "")

        assert errors == {"message": "Enter a message."}
        assert "message" not in clean

    @pytest.mark.parametrize(
        "message", ["<script>alert(1)</script>", "<img src=x onerror=alert(1)>", "<b></b>", "<style>x{}</style>", "<!-- note -->"]
    )
    def test_a_message_of_nothing_but_markup_has_no_text(self, message):
        # It would be saved as an empty banner.
        _, errors = check_form(message, "", "")

        assert errors["message"].startswith("The message has no text.")

    def test_what_is_saved_is_what_will_be_shown(self):
        clean, _ = check_form('<img src=x onerror=alert(1)>Read <a href="javascript:alert(1)">this</a>', "", "")

        assert clean["message"] == "Read this"

    def test_a_link_to_a_page_on_the_service_is_kept(self):
        clean, _ = check_form('See <a href="/user">your settings</a>', "", "")

        assert clean["message"] == 'See <a href="/user">your settings</a>'

    def test_each_date_is_checked_on_its_own_field(self):
        _, errors = check_form("Hello", "soon", "2026-13-40")

        assert errors == {"starts": WHEN_ERROR, "ends": WHEN_ERROR}

    def test_the_end_must_be_after_the_start(self):
        assert check_form("Hello", "2026-12-02", "2026-12-01")[1] == {"ends": "The end must be after the start."}
        assert check_form("Hello", "2026-12-01 08:00", "2026-12-01 09:00")[1] == {}
        assert check_form("Hello", "2026-12-01 09:00", "2026-12-01 09:00")[1] == {"ends": "The end must be after the start."}
        assert check_form("Hello", "2026-12-01", "2026-12-01 00:00")[1] == {"ends": "The end must be after the start."}

    def test_one_whole_day_is_a_start_and_an_end_on_the_same_date(self):
        clean, errors = check_form("Hello", "2026-12-01", "2026-12-01")

        assert errors == {}
        assert clean["starts_at"] == "2026-12-01"
        assert clean["ends_at"] == "2026-12-01 23:59:59"

    def test_an_end_date_runs_through_that_day(self):
        clean, errors = check_form("Hello", "2026-12-01", "2026-12-05")

        assert errors == {} and clean["ends_at"] == "2026-12-05 23:59:59"

    def test_a_start_after_the_end_date_is_still_refused(self):
        assert check_form("Hello", "2026-12-06", "2026-12-05")[1] == {"ends": "The end must be after the start."}

    def test_one_end_alone_is_never_out_of_order(self):
        assert check_form("Hello", "", "2020-01-01")[1] == {}
        assert check_form("Hello", "2099-01-01", "")[1] == {}

    def test_an_unreadable_date_is_not_also_out_of_order(self):
        assert check_form("Hello", "2026-12-01", "later")[1] == {"ends": WHEN_ERROR}

    def test_every_error_text_can_be_written_into_a_prop(self):
        # The page writes them as error-message="...".
        _, errors = check_form("", "x", "y")
        _, no_text = check_form("<b></b>", "", "")
        _, order = check_form("Hello", "2026-12-02", "2026-12-01")

        for text in [*errors.values(), *no_text.values(), *order.values()]:
            assert '"' not in text and "\\" not in text


class TestPrepareRow:
    def row(self, **over):
        ann = {
            "id": 7,
            "message": 'Planned <b>maintenance</b>, see <a href="https://status.example">status</a>',
            "severity": "maintenance",
            "starts_at": "2026-12-01 14:00:00",
            "ends_at": None,
            "enabled": True,
            "created_by": "erik",
        }
        ann.update(over)

        return prepare_row(ann)

    def test_an_end_of_the_day_shows_as_the_date(self):
        row = self.row(ends_at="2026-12-05 23:59:59")

        assert row["ends_label"] == "2026-12-05"
        assert row["ends_at"] == "2026-12-05 23:59:59"

    def test_an_end_at_midnight_shows_its_time(self):
        assert self.row(ends_at="2026-12-05 00:00:00")["ends_label"] == "2026-12-05 00:00"

    def test_the_message_as_words(self):
        row = self.row()

        assert row["message_text"] == "Planned maintenance, see status"
        assert row["message_short"] == "Planned maintenance, see status"

    def test_a_long_message_is_cut_for_the_table_but_not_for_the_search(self):
        row = self.row(message="word " * 60)

        assert len(row["message_short"]) <= SHORT
        assert row["message_short"].endswith("…")
        assert len(row["message_text"]) > SHORT

    def test_a_message_with_no_words_still_has_a_name(self):
        # The link that opens it, and the names of its buttons, come from it.
        for message in ("", "<img src=x>", None):
            assert self.row(message=message)["message_short"] == NO_TEXT

    def test_the_words_carry_no_markup(self):
        row = self.row(message="<script>alert(1)</script><b>hi</b> &lt;b&gt;")

        assert "<script" not in row["message_text"] and row["message_text"].startswith("hi")

    def test_when_it_shows_in_words(self):
        row = self.row()

        assert row["starts_label"] == "2026-12-01 14:00"
        assert row["ends_label"] == "No end"
        assert self.row(starts_at=None)["starts_label"] == "Immediately"

    def test_raw_times_stay_sortable(self):
        assert self.row()["starts_at"] == "2026-12-01 14:00:00"
        assert self.row()["ends_at"] == ""

    def test_severity_enabled_and_author_in_words(self):
        row = self.row()

        assert (row["severity_label"], row["enabled_label"], row["created_by_label"]) == ("Maintenance", "Yes", "erik")

        row = self.row(severity="no-such", enabled=False, created_by=None)

        assert (row["severity_label"], row["enabled_label"], row["created_by_label"]) == ("Info", "No", "Unknown")

    def test_the_backends_own_row_is_not_changed(self):
        ann = {"id": 1, "message": "<b>x</b>", "severity": "info"}

        prepare_row(ann)

        assert ann == {"id": 1, "message": "<b>x</b>", "severity": "info"}
