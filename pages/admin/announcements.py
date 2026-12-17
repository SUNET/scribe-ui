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
Service announcements shown to all users.

The page is laid out like the provisioning rules (pages/admin/rules.py): the
same header, the same table and, on a phone, the same cards. What an
announcement's message may hold is decided in utils/announcement_html.py;
what the form checks, in utils/announcement_form.py.
"""


from nicegui import app, ui
from utils.common import page_init
from utils.styles import default_styles, severity_styles
from utils.helpers import (
    announcements_get,
    announcement_create,
    announcement_update,
    announcement_delete,
)
from utils.announcement_form import (
    SEVERITY_OPTIONS,
    check_form,
    date_part,
    display_when,
    merge_date,
    prepare_row,
)
from utils.announcement_html import safe_message
from utils.settings import get_settings

settings = get_settings()


PAGE_URL = "/admin/announcements"

# What a date field says about itself, under it.
WHEN_HINT = "YYYY-MM-DD or YYYY-MM-DD HH:MM"

# Under the two date fields: what a date with no time means.
DATES_NOTE = (
    "Leave dates empty for no time restriction. A start with no time begins "
    "at the start of that day, an end with no time ends at the end of it. "
    "All times are in server time."
)


def _show_error(field, text: str | None) -> None:
    """
    Put an error on a field, or take it off.

    The words go in the field's own error line, under it (3.3.1), where
    they are read out when they appear, and the field itself says it is
    invalid (Quasar does not). The texts are fixed ones with no
    quotation marks (check_form), so they can be written into the prop.
    """

    if text:
        field.props(f'error error-message="{text}" aria-invalid="true"')
    else:
        field.props(remove="error error-message aria-invalid")


def _announcement_preview_dialog(message: str, severity: str = "info") -> None:
    """Show a preview of how the announcement banner will look."""

    style = severity_styles.get(severity, severity_styles["info"])

    with ui.dialog().props('aria-label="Banner preview"') as preview_dialog:
        with ui.card().style("width: 700px; max-width: 90vw; padding: 24px;"):
            ui.label("Banner preview").classes("text-2xl font-bold mb-4").props("role=heading aria-level=2")
            with ui.element("div").classes(
                f"announcement-banner {style['css_class']}"
            ).style(
                "border-radius: 4px; padding: 10px 20px; display: flex;"
                " align-items: center; gap: 10px; width: 100%;"
            ):
                ui.icon(style["icon"], size="sm").style(
                    f"color: {style['icon_color']};"
                )
                # Text and links only, as in the banner itself.
                ui.html(message, sanitize=safe_message).style(
                    "color: var(--color-text-primary); font-size: 0.95rem;"
                )
                if style["dismissible"]:
                    ui.button(icon="close").props(
                        "flat round dense size=sm color=grey-7 disable"
                        ' aria-hidden="true"'
                    )
            with ui.row().classes("w-full justify-end mt-4"):
                ui.button("Close", on_click=preview_dialog.close).classes(
                    "button-close"
                ).props("color=black flat")
        preview_dialog.open()


def _date_field(label: str, value, calendar_label: str, end: bool = False):
    """
    An input for a start or end, with a calendar to pick the day from.

    The calendar picks a day, not a time of day: a time already in the field
    stays when a day is picked (merge_date). The two follow each other, but
    only when there is something to follow -- a date half typed is left alone.
    """

    field = (
        ui.input(label, value=display_when(value, end=end))
        .classes("flex-1")
        .props(f'outlined clearable hint="{WHEN_HINT}"')
    )

    def picked(e) -> None:
        if (e.value or "") != date_part(field.value):
            field.set_value(merge_date(field.value, e.value))

    with field:
        with ui.menu().props("no-parent-event") as menu:
            picker = ui.date(value=date_part(field.value) or None, on_change=picked)
        with field.add_slot("append"):
            (
                ui.icon("edit_calendar")
                .classes("cursor-pointer")
                # Quasar gives every icon aria-hidden="true"; a button that
                # can be focused must not be hidden from a screen reader.
                .props(f'tabindex="0" role="button" aria-hidden="false" aria-label="{calendar_label}"')
                .on("click", menu.open)
                .on("keydown.enter", menu.open)
                .on("keydown.space.prevent", menu.open)
            )

    field.on_value_change(lambda e: picker.set_value(date_part(e.value) or None))

    return field


def _announcement_dialog(ann: dict | None = None) -> None:
    """Show the dialog to create an announcement, or to edit `ann`."""

    editing = ann is not None
    title = "Edit announcement" if editing else "Create announcement"
    ann = ann or {}

    ui.dark_mode(app.storage.user.get("dark_mode", None))

    with ui.dialog().props(f'aria-label="{title}"') as dialog:
        with ui.card().style("width: 600px; max-width: 90vw; padding: 24px;"):
            ui.label(title).classes("text-2xl font-bold mb-2").props("role=heading aria-level=2")

            help_text = ui.label(
                "Text, with <b>bold</b>, <i>italic</i> and links. Write a link as "
                '<a href="https://example.com">link text</a>; '
                "any other formatting is removed."
            ).classes("text-body2 text-theme-muted mb-2")

            message_input = (
                ui.textarea("Message", value=ann.get("message", ""))
                .classes("w-full")
                # The message is the one field that cannot be left empty
                # (the dates are "optional" in their labels): say so on the
                # field, in text (3.3.2).
                .props(
                    f'outlined required hint="Required" '
                    f"aria-describedby={help_text.html_id}"
                )
            )

            severity_select = (
                ui.select(
                    options=SEVERITY_OPTIONS,
                    label="Severity",
                    value=ann.get("severity", "info"),
                )
                .classes("w-full")
                .props("outlined")
            )

            with ui.row().classes("w-full gap-4"):
                starts_input = _date_field(
                    "Start date/time (optional)", ann.get("starts_at"), "Choose start date"
                )
                ends_input = _date_field(
                    "End date/time (optional)", ann.get("ends_at"), "Choose end date", end=True
                )

            ui.label(
                DATES_NOTE
            ).classes("text-body2 text-theme-muted")

            enabled_switch = ui.switch("Enabled", value=ann.get("enabled", True))

            fields = (
                ("message", message_input),
                ("starts", starts_input),
                ("ends", ends_input),
            )

            def preview() -> None:
                # Only the message is needed to see how it will look.
                clean, errors = check_form(message_input.value, "", "")
                _show_error(message_input, errors.get("message"))
                if "message" in errors:
                    message_input.run_method("focus")
                    return
                _announcement_preview_dialog(clean["message"], severity_select.value)

            def save() -> None:
                # Checked here, against the fields themselves: this is the
                # one place with the elements to put each error on and to
                # move focus to (3.3.1). The dialog stays open, with what
                # was typed, until it is right and the backend has it.
                clean, errors = check_form(
                    message_input.value, starts_input.value, ends_input.value
                )
                for key, field in fields:
                    _show_error(field, errors.get(key))
                if errors:
                    for key, field in fields:
                        if key in errors:
                            field.run_method("focus")
                            break
                    return

                data = {
                    "message": clean["message"],
                    "severity": severity_select.value,
                    "starts_at": clean["starts_at"],
                    "ends_at": clean["ends_at"],
                    "enabled": enabled_switch.value,
                }
                result = (
                    announcement_update(ann["id"], data)
                    if editing
                    else announcement_create(data)
                )
                if not result:
                    ui.notify(
                        f"Failed to {'update' if editing else 'create'} announcement.",
                        color="negative",
                        timeout=None,
                        close_button="Close",
                    )
                    return

                ui.notify(
                    "Announcement updated." if editing else "Announcement created.",
                    color="positive",
                )
                dialog.close()
                ui.navigate.to(PAGE_URL)

            with ui.row().classes("w-full justify-between mt-4"):
                ui.button("Preview", icon="visibility", on_click=preview).props(
                    "color=black flat"
                )

                with ui.row().classes("gap-2"):
                    ui.button("Cancel", on_click=dialog.close).classes(
                        "button-close"
                    ).props("color=black flat")
                    ui.button("Save" if editing else "Create", on_click=save).classes(
                        "default-style"
                    ).props("color=black flat")

        dialog.open()


def _announcement_delete_confirm(row: dict) -> None:
    """Show confirmation dialog before deleting an announcement."""

    ui.dark_mode(app.storage.user.get("dark_mode", None))

    with ui.dialog().props('aria-label="Delete announcement"') as dialog:
        with ui.card().style("width: 400px; max-width: 90vw; padding: 24px;"):
            ui.label("Delete announcement").classes("text-2xl font-bold mb-2").props("role=heading aria-level=2")
            ui.label("Are you sure you want to delete this announcement?").classes(
                "text-body1 mb-2"
            )
            # As text, never as markup: it is the stored message.
            ui.label(f"“{row['message_short']}”").classes("mb-4").style(
                "font-style: italic; overflow-wrap: anywhere;"
            )

            def delete() -> None:
                if not announcement_delete(row["id"]):
                    ui.notify(
                        "Failed to delete announcement.",
                        color="negative",
                        timeout=None,
                        close_button="Close",
                    )
                    return
                ui.notify("Announcement deleted.", color="positive")
                dialog.close()
                ui.navigate.to(PAGE_URL)

            with ui.row().classes("w-full justify-end gap-2"):
                ui.button("Cancel", on_click=dialog.close).classes(
                    "button-close"
                ).props("color=black flat")
                ui.button("Delete", on_click=delete).classes("delete-style").props(
                    "color=red flat"
                )

        dialog.open()


def _show_announcements_help() -> None:
    """Show a help dialog explaining how announcements work."""

    with ui.dialog().props('aria-label="How announcements work"') as dialog, ui.card().style(
        "min-width: 550px; max-width: 700px; padding: 32px;"
    ):
        ui.label("How announcements work").classes("text-2xl font-bold mb-4").props("role=heading aria-level=2")

        with ui.column().classes("gap-4"):
            ui.label(
                "An announcement is a banner at the top of every page, shown to "
                "every signed-in user while it is enabled and inside its dates."
            ).classes("text-body1")

            ui.separator()

            with ui.column().classes("gap-1"):
                ui.label("The message").classes("text-lg font-semibold").props("role=heading aria-level=3")
                ui.label(
                    "The message is text with bold, italic and links. Bold is "
                    "written <b>like this</b> and italic <i>like this</i> "
                    "(<strong> and <em> do the same). A link is written as "
                    '<a href="https://example.com">link text</a>, to an '
                    "https address, an http address or a page on this service "
                    '(for example "/user"). Anything else, such as other '
                    "formatting or a link to anywhere else, is removed when the "
                    "announcement is saved and again when it is shown."
                ).classes("text-body2 text-theme-secondary")

            with ui.column().classes("gap-1"):
                ui.label("Severity").classes("text-lg font-semibold").props("role=heading aria-level=3")
                with ui.column().classes("gap-0 pl-2"):
                    for name, desc in [
                        ("Info", "Users can dismiss the banner."),
                        ("Maintenance", "Users can dismiss the banner."),
                        (
                            "Major incident",
                            "Users cannot dismiss the banner; it stays until it ends or is disabled.",
                        ),
                    ]:
                        with ui.row().classes("items-start gap-2"):
                            ui.label(f"• {name}").classes(
                                "text-body2 font-medium"
                            ).style("min-width: 140px;")
                            ui.label(f"— {desc}").classes(
                                "text-body2 text-theme-secondary"
                            )

            with ui.column().classes("gap-1"):
                ui.label("Dates").classes("text-lg font-semibold").props("role=heading aria-level=3")
                ui.label(
                    "Start and end are optional: with no start the banner shows "
                    "at once, with no end it shows until it is disabled or "
                    "deleted. Write a date as YYYY-MM-DD, or a date and time as "
                    "YYYY-MM-DD HH:MM. With no time, a start begins at the start of "
                    "that day and an end ends at the end of it. All times are in "
                    "server time."
                ).classes("text-body2 text-theme-secondary")

            with ui.column().classes("gap-1"):
                ui.label("Enabled").classes("text-lg font-semibold").props("role=heading aria-level=3")
                ui.label(
                    "The Enabled switch in the list turns a banner on or off "
                    "without changing it. Use Preview to see how a banner will "
                    "look before it is saved."
                ).classes("text-body2 text-theme-secondary")

        with ui.row().classes("w-full justify-end mt-4"):
            ui.button("Close", on_click=dialog.close).props("flat")

    dialog.open()


@ui.page(PAGE_URL)
async def announcements_page() -> None:
    """Announcement banner management page. BOFH only."""

    user_data = await page_init(use_drawer=True, title="Announcements")

    if not (user_data or {}).get("bofh"):
        ui.navigate.to("/home")
        return

    ui.add_head_html(default_styles)

    # The title (with its help) on the left and the action on the right;
    # on a phone the action goes under the title and shares its width
    # (utils/styles.py, .rules-header).
    with ui.element("div").classes("rules-header"):
        with ui.row().classes("items-center gap-2 no-wrap"):
            ui.label("Announcements").classes("text-3xl font-bold").props("role=heading aria-level=1")
            ui.button(icon="help_outline").props(
                "flat round dense color=grey-7 aria-label='Show announcements help'"
            ).on("click", lambda: _show_announcements_help())
        with ui.element("div").classes("rules-actions"):
            ui.button("New announcement", icon="add").classes("default-style").props(
                "color=black flat"
            ).on("click", lambda: _announcement_dialog())

    ui.label(
        "Manage announcement banners shown to all users. "
        "All times are in server time."
    ).classes("text-body2")

    rows = [prepare_row(a) for a in announcements_get()]

    if not rows:
        ui.label("No announcements yet.").classes("text-lg mt-4")
        return

    # The page acts on what it listed, not on what the browser sends back:
    # an event carries only an id, and that id is looked up here. An id that
    # was not listed (or is not a number) is nothing.
    by_id = {row["id"]: row for row in rows}

    def row_of(args) -> dict | None:
        ident = args.get("id") if isinstance(args, dict) else None
        if not isinstance(ident, int) or isinstance(ident, bool):
            return None
        return by_id.get(ident)

    table = (
        ui.table(
            columns=[
                {
                    "name": "message",
                    "label": "Message",
                    # The search and the sort look at the whole text; the
                    # cell shows the start of it.
                    "field": "message_text",
                    "align": "left",
                    "sortable": True,
                    "classes": "rules-col-wrap rules-col-match",
                },
                {
                    "name": "severity_label",
                    "label": "Severity",
                    "field": "severity_label",
                    "align": "left",
                    "sortable": True,
                },
                {
                    "name": "starts",
                    "label": "Starts",
                    "field": "starts_at",
                    "align": "left",
                    "sortable": True,
                },
                {
                    "name": "ends",
                    "label": "Ends",
                    "field": "ends_at",
                    "align": "left",
                    "sortable": True,
                },
                {
                    "name": "enabled_label",
                    "label": "Enabled",
                    "field": "enabled_label",
                    "align": "left",
                    "sortable": True,
                },
                {
                    "name": "created_by",
                    "label": "Created by",
                    "field": "created_by_label",
                    "align": "left",
                    "sortable": True,
                },
                {
                    "name": "row_actions",
                    "label": "",
                    "field": "row_actions",
                    "align": "right",
                    "sortable": False,
                },
            ],
            rows=rows,
            row_key="id",
            pagination=20,
        )
        .style("width: 100%; box-shadow: none; font-size: 18px;")
        .classes("table-style rules-table")
    )

    # On a phone seven columns cannot be read; Quasar's grid mode draws each
    # announcement as a card instead, as on the rules page: its message (to
    # edit it), when it shows, the switch, and Preview / Delete named for it.
    # The table needs about 840px, so the cards are used up to 900.
    table.props(':grid="window.innerWidth < 900"')
    table.add_slot(
        "item",
        r"""
        <div class="q-pa-xs col-12">
            <q-card flat bordered class="jobs-card rule-card">
                <div class="row items-start no-wrap q-gutter-x-sm">
                    <div class="col">
                        <a
                            class="cursor-pointer jobs-card-name rule-name-link"
                            tabindex="0"
                            role="button"
                            @click="$parent.$emit('edit_announcement', {id: props.row.id})"
                            @keydown.enter="$parent.$emit('edit_announcement', {id: props.row.id})"
                            @keydown.space.prevent="$parent.$emit('edit_announcement', {id: props.row.id})"
                        >{{ props.row.message_short }}</a>
                        <div class="jobs-card-meta">Severity: {{ props.row.severity_label }}</div>
                        <div class="jobs-card-meta">Starts: {{ props.row.starts_label }}</div>
                        <div class="jobs-card-meta">Ends: {{ props.row.ends_label }}</div>
                        <div class="jobs-card-meta">Created by: {{ props.row.created_by_label }}</div>
                    </div>
                    <q-toggle
                        :model-value="props.row.enabled"
                        label="Enabled"
                        left-label
                        :aria-label="'Enabled: ' + props.row.message_short"
                        @update:model-value="val => $parent.$emit('toggle_enabled', {id: props.row.id, enabled: val})"
                        color="positive"
                        :dark="$q.dark.isActive"
                    />
                </div>
                <div class="rule-card-actions">
                    <q-btn flat no-caps icon="visibility" label="Preview"
                        :aria-label="'Preview announcement: ' + props.row.message_short"
                        @click="$parent.$emit('preview_announcement', {id: props.row.id})" />
                    <q-btn flat no-caps icon="delete" label="Delete"
                        :aria-label="'Delete announcement: ' + props.row.message_short"
                        @click="$parent.$emit('delete_announcement', {id: props.row.id})" />
                </div>
            </q-card>
        </div>
        """,
    )

    with table.add_slot("top-right"):
        with ui.input(placeholder="Search").props(
            'type=search aria-label="Search announcements"'
        ).bind_value(table, "filter").add_slot("append"):
            ui.icon("search")

    table.add_slot(
        "body-cell-message",
        r"""
        <q-td :props="props">
            <a
                class="cursor-pointer rule-name-link"
                tabindex="0"
                role="button"
                @click="$parent.$emit('edit_announcement', {id: props.row.id})"
                @keydown.enter="$parent.$emit('edit_announcement', {id: props.row.id})"
                @keydown.space.prevent="$parent.$emit('edit_announcement', {id: props.row.id})"
            >
                {{ props.row.message_short }}
            </a>
        </q-td>
        """,
    )

    # No start or end says so in words rather than as an empty cell.
    for column, label in (("starts", "starts_label"), ("ends", "ends_label")):
        table.add_slot(
            f"body-cell-{column}",
            f"""
            <q-td :props="props">
                {{{{ props.row.{label} }}}}
            </q-td>
            """,
        )

    table.add_slot(
        "body-cell-enabled_label",
        r"""
        <q-td :props="props">
            <q-toggle
                :model-value="props.row.enabled"
                :aria-label="'Enabled: ' + props.row.message_short"
                @update:model-value="val => $parent.$emit('toggle_enabled', {id: props.row.id, enabled: val})"
                color="positive"
                :dark="$q.dark.isActive"
                dense
            />
        </q-td>
        """,
    )

    table.add_slot(
        "body-cell-row_actions",
        r"""
        <q-td :props="props">
            <q-btn flat dense icon="visibility" size="sm"
                style="width: 90px;"
                label="Preview"
                :aria-label="'Preview announcement: ' + props.row.message_short"
                @click="$parent.$emit('preview_announcement', {id: props.row.id})"
            >
            </q-btn>
            <q-btn flat dense icon="delete" size="sm"
                style="width: 80px;"
                label="Delete"
                :aria-label="'Delete announcement: ' + props.row.message_short"
                @click="$parent.$emit('delete_announcement', {id: props.row.id})"
            >
            </q-btn>
        </q-td>
        """,
    )

    def handle_toggle(msg) -> None:
        row = row_of(msg.args)
        new_enabled = msg.args.get("enabled")
        if row is None or not isinstance(new_enabled, bool):
            return
        if not announcement_update(row["id"], {"enabled": new_enabled}):
            # The switch is driven by the row's value, which has not
            # changed, so it stays where the backend still has it.
            ui.notify(
                "Failed to update announcement.",
                color="negative",
                timeout=None,
                close_button="Close",
            )
            return
        ui.notify(
            f"Announcement {'enabled' if new_enabled else 'disabled'}.",
            color="positive",
        )
        # Update the row in place rather than a full-page navigate: a
        # whole-page reload for flipping one switch is an unannounced
        # context change (3.2.2) and throws focus back to the top of the
        # page, away from the switch just used. The table renders from
        # table.rows, not from the list it was given: NiceGUI wraps a
        # prop's value in observable copies, so editing `rows` changed
        # nothing on screen. by_id is kept right as well, for the dialogs.
        row["enabled"] = new_enabled
        row["enabled_label"] = "Yes" if new_enabled else "No"
        for shown in table.rows:
            if shown["id"] == row["id"]:
                shown["enabled"] = new_enabled
                shown["enabled_label"] = row["enabled_label"]
                break
        table.update()

    def handle_edit(msg) -> None:
        row = row_of(msg.args)
        if row is not None:
            _announcement_dialog(row)

    def handle_preview(msg) -> None:
        row = row_of(msg.args)
        if row is not None:
            _announcement_preview_dialog(row.get("message", ""), row.get("severity", "info"))

    def handle_delete(msg) -> None:
        row = row_of(msg.args)
        if row is not None:
            _announcement_delete_confirm(row)

    table.on("toggle_enabled", handle_toggle)
    table.on("edit_announcement", handle_edit)
    table.on("preview_announcement", handle_preview)
    table.on("delete_announcement", handle_delete)
