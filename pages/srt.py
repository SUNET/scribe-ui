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

import httpx

from uuid import UUID

from nicegui import app, ui
from utils.common import focus_element, get_auth_header
from utils.styles import default_styles
from utils.common import hidden_page_heading, job_has_original, page_init
from utils.toolbar import roving_toolbar
from utils.helpers import storage_decrypt
from utils.settings import get_settings
from utils.srt import (
    AUTOSCROLL_KEY,
    DEFAULT_REVIEW_SENSITIVITY,
    EDITS_SHOW_KEY,
    OVERLAY_SHOW_KEY,
    REVIEW_SENSITIVITY_KEY,
    REVIEW_SHOW_KEY,
    SRTEditor,
    TIMELINE_DOCK_KEY,
    TIMELINE_SHOW_KEY,
)
from utils.srt_pauses import (
    DEFAULT_PAUSE_NOTATION,
    DEFAULT_PAUSE_THRESHOLD,
    PAUSE_NOTATIONS,
    PAUSE_NOTATION_KEY,
    PAUSE_ON_COLOURS,
    PAUSE_SHOW_KEY,
    PAUSE_THRESHOLDS,
    PAUSE_THRESHOLD_KEY,
    clean_notation,
    clean_threshold,
    format_pause,
    level_colours,
)
from utils.player_controls import PlayerControls
from utils.speaker_stats_view import SpeakerStatisticsDialog
from utils.speech_timeline import SpeechTimeline
from utils.comments_panel import CommentsPanel
from utils.find_panel import FindPanel
from utils.validation_panel import ValidationPanel
from utils.transcript_editor import TranscriptEditor
from utils.video import create_video_proxy

create_video_proxy()

settings = get_settings()


def editor_title(data_format: str) -> str:
    """
    What the page is called, in the tab and to a screen reader: the same
    words the file list uses for the two kinds of file.
    """

    return "Subtitle editor" if data_format == "srt" else "Transcript editor"


def create() -> None:
    # A long reconnect window, unlike every other page: the captions being
    # edited live in this client's own SRTEditor on the server, and when the
    # socket stays down past reconnect_timeout NiceGUI deletes that content
    # and the browser reloads itself when it comes back -- taking every
    # unsaved edit with it. A closed laptop lid, a wifi hop or an idle proxy
    # is enough at the default 15 seconds. Five minutes covers those without
    # keeping abandoned editors alive for long.
    @ui.page("/srt", reconnect_timeout=300)
    async def result(
        uuid: str, filename: str, model: str, language: str, data_format: str
    ) -> None:
        """
        Display the result of the transcription job.
        """
        title = editor_title(data_format)

        await page_init(use_drawer=True, title=title)

        try:
            UUID(uuid)
        except (ValueError, TypeError):
            ui.label("Invalid job identifier.").classes("text-h6")
            return

        hidden_page_heading(title)

        editor = SRTEditor(uuid, data_format, filename)
        # What the recording was transcribed in, for the RTF export to mark
        # the text with.
        editor.language = language
        editor.setup_beforeunload_warning()

        ui.add_head_html(
            f"<link rel='preload' as='video' href='/video/{uuid}' type='video/mp4'>"
        )
        ui.add_head_html(
            """
        <script>
        window.addEventListener('keydown', function(e) {
            // The fields in the cards under the video (Find, Replace, a
            // comment) keep their own undo: this listener runs first, in the
            // capture phase, and what it cancels is cancelled for them too.
            // The page's undo is the transcript's, and those fields do not
            // pass their keys on to it.
            const inCard = !!(e.target && e.target.closest && e.target.closest('.validation-panel'));

            // Block Cmd + z / Ctrl + z for undo
            if (!inCard && (e.metaKey || e.ctrlKey) && ! e.shiftKey && e.key.toLowerCase() === 'z') {
                e.preventDefault();
            }

            // Block Cmd + s / Ctrl + s, which would save the page
            if ((e.metaKey || e.ctrlKey) && ! e.shiftKey && e.key.toLowerCase() === 's') {
                e.preventDefault();
            }

            // Block Cmd + y / Ctrl + y for redo
            if (!inCard && (e.metaKey || e.ctrlKey) && ! e.shiftKey && e.key.toLowerCase() === 'y') {
                e.preventDefault();
            }

            // Block Cmd + Shift + z / Ctrl + Shift + z for redo
            if (!inCard && (e.metaKey || e.ctrlKey) && e.shiftKey && e.key.toLowerCase() === 'z') {
                e.preventDefault();
            }

            // Block Ctrl + f / Cmd + f for find
            if ((e.metaKey || e.ctrlKey) && ! e.shiftKey && e.key.toLowerCase() === 'f') {
                e.preventDefault();
            }

            // Block Ctrl + h (history in a browser): Find with Replace. Ctrl
            // only -- Cmd + h hides the application and never gets here.
            if (e.ctrlKey && ! e.metaKey && ! e.shiftKey && ! e.altKey && e.key.toLowerCase() === 'h') {
                e.preventDefault();
            }

            // Block Ctrl + g / Cmd + g (find next in a browser): Quick Jump
            if ((e.metaKey || e.ctrlKey) && !e.altKey && e.key.toLowerCase() === 'g') {
                e.preventDefault();
            }

            // Block Ctrl + e / Cmd + e for search
            if ((e.metaKey || e.ctrlKey) && ! e.shiftKey && e.key.toLowerCase() === 'e') {
                e.preventDefault();
            }

            // Space never plays or pauses the recording from here. It used to,
            // whenever nothing was being typed into, and it was the source of
            // the page's one inconsistency: Space played and paused with one
            // thing focused and typed or pressed with another, and the native
            // player added its own rules on top. Now the recording has no
            // controls of its own to land on (see PlayerControls), so Space
            // means what it means on whatever has focus -- a space in the
            // text, a press on a button -- and the keyboard's way to play and
            // pause is Ctrl+Space (see SRTEditor.handle_key_event), which works
            // wherever focus is.

            // There used to be a global Escape handler here that
            // unconditionally blurred document.activeElement (2.4.3: it
            // fired even inside dialogs and the transcript editor's own
            // controls, throwing focus to <body> with nothing to show for
            // it -- the CustomEvent it dispatched had no listener anywhere
            // in the codebase). Removed rather than fixed to move focus
            // "back" somewhere: this handler has no notion of which block
            // or dialog Escape was meant for, so it cannot know where focus
            // should go instead. Each component now handles its own
            // Escape (the speaker menu's closeMenu, a q-dialog's own
            // close-and-restore-focus, ...) without this blunt override.
        }, true);
        </script>
        """
        )
        ui.add_head_html(default_styles)
        ui.keyboard(on_key=editor.handle_key_event, ignore=[])

        try:
            if data_format == "srt":
                response = httpx.request(
                    "GET",
                    f"{settings.API_URL}/api/v1/transcriber/{uuid}/result/srt",
                    headers=get_auth_header(),
                    json={
                        "encryption_password": storage_decrypt(
                            app.storage.user.get("encryption_password"),
                        )
                    },
                )
            else:
                response = httpx.request(
                    "GET",
                    f"{settings.API_URL}/api/v1/transcriber/{uuid}/result/txt",
                    headers=get_auth_header(),
                    json={
                        "encryption_password": storage_decrypt(
                            app.storage.user.get("encryption_password"),
                        )
                    },
                )

            response.raise_for_status()
            data = response.json()

        except httpx.HTTPError as e:
            ui.notify(f"Error: Failed to get result: {e}", type="negative", timeout=None, close_button="Close")
            return

        # Per-word timings are optional: jobs transcribed before they existed
        # simply have none, and the editor stays fully usable without them.
        try:
            words_response = httpx.request(
                "GET",
                f"{settings.API_URL}/api/v1/transcriber/{uuid}/words",
                headers=get_auth_header(),
                json={
                    "encryption_password": storage_decrypt(
                        app.storage.user.get("encryption_password"),
                    )
                },
            )
            words_response.raise_for_status()
            editor.load_words(words_response.json().get("result"))
        except (httpx.HTTPError, ValueError):
            editor.load_words(None)

        # A recording's original can be exported alongside the text.  Asked
        # after the page is up, so the editor does not wait on it.
        async def look_up_original() -> None:
            editor.has_original = await job_has_original(uuid)

        ui.timer(0, look_up_original, once=True)

        # Restore the review preferences before the captions are rendered, so
        # the first paint already reflects them rather than flashing unmarked.
        editor.restore_review_state(
            app.storage.user.get(REVIEW_SHOW_KEY, False),
            app.storage.user.get(REVIEW_SENSITIVITY_KEY, DEFAULT_REVIEW_SENSITIVITY),
            app.storage.user.get(EDITS_SHOW_KEY, False),
            app.storage.user.get(OVERLAY_SHOW_KEY, True),
            app.storage.user.get(TIMELINE_SHOW_KEY, True),
        )
        # Pauses between paragraphs (#202). What storage holds is not trusted:
        # anything that is not one of the offered choices is the default.
        editor.show_pauses = (
            data_format != "srt" and app.storage.user.get(PAUSE_SHOW_KEY) is True
        )
        editor.pause_threshold = clean_threshold(
            app.storage.user.get(PAUSE_THRESHOLD_KEY, DEFAULT_PAUSE_THRESHOLD)
        )
        editor.pause_notation = clean_notation(
            app.storage.user.get(PAUSE_NOTATION_KEY, DEFAULT_PAUSE_NOTATION)
        )
        editor.set_autoscroll(app.storage.user.get(AUTOSCROLL_KEY, False))
        editor.set_highlight_word(editor.autoscroll)

        # Design A of the eight drawn for it (Save made white too): what
        # works on the text on the left -- history, then finding and
        # checking -- as quiet buttons with no box around each; what is
        # about the document as a whole on the right. Shortcuts and Info
        # are looked up rather than used while working, so they are icons.
        # Export and Save are the two outlined buttons, and closing is the
        # usual x at the end of the row.
        # Two toolbars, as the row is two groups to the eye: what works on the
        # text, and the document as a whole. Each is one Tab stop, the arrows
        # between its buttons (utils/toolbar.py).
        with ui.row().classes(
            "editor-toolbar justify-between w-full gap-2 items-center"
        ):
            with roving_toolbar(ui.row().classes("editor-toolbar-group"), "Text tools"):
                editor.create_undo_redo_panel()

                ui.separator().props("vertical")

                editor.create_search_panel()
                if data_format == "srt":
                    with ui.button("Validate", icon="check").props(
                        "flat"
                    ).classes(
                        "editor-btn editor-toolbar-btn editor-quiet"
                    ) as validate_button:
                        validate_button.on(
                            "click",
                            lambda: editor.validate_captions(),
                        )
                else:
                    # Where Validate is in the subtitle editor: the one thing
                    # about the text that is not history or finding. The same
                    # as Ctrl+Shift+H. Transcriptions only, for now.
                    #
                    # A mouse press must not take focus, or the selection it
                    # is meant to act on is the first thing it would lose --
                    # the same reason the caption row's music-note icon
                    # prevents the default on mousedown.
                    # sym_o_ is Quasar's prefix for Material Symbols Outlined, which
                    # ships with NiceGUI and has the marker pen the plain
                    # Material Icons "highlight" (a torch) does not.
                    with ui.button("Highlight", icon="sym_o_format_ink_highlighter").props(
                        "flat aria-keyshortcuts=Control+Shift+H"
                    ).classes(
                        "editor-btn editor-toolbar-btn editor-quiet"
                    ) as highlight_button:
                        highlight_button.tooltip(
                            "Toggle highlight on selected text (Ctrl + Shift + H)"
                        )
                        highlight_button.on(
                            "mousedown", js_handler="(event) => event.preventDefault()"
                        )
                        highlight_button.on(
                            "click", lambda: transcript.highlight_selection()
                        )

                    # Beside it: a note on the selected words. The same as
                    # Ctrl+Shift+K, and for the same reason it does not take
                    # focus on a mouse press.
                    with ui.button("Comment", icon="sym_o_add_comment").props(
                        "flat aria-keyshortcuts=Control+Shift+K"
                    ).classes(
                        "editor-btn editor-toolbar-btn editor-quiet"
                    ) as comment_button:
                        comment_button.tooltip(
                            "Add or open comment (Ctrl + Shift + K)"
                        )
                        comment_button.on(
                            "mousedown", js_handler="(event) => event.preventDefault()"
                        )
                        comment_button.on(
                            "click", lambda: transcript.comment_selection()
                        )

            with roving_toolbar(ui.row().classes("editor-toolbar-group"), "File and settings"):
                editor.show_keyboard_shortcuts()

                # What is open and what is in it. A dialog rather than a
                # strip of the toolbar: it is read when a reader wonders,
                # not while they work, and the figures are far easier to
                # label properly with room to put the labels in.
                with ui.dialog().props('aria-label="Information"') as info_dialog, ui.card().classes(
                    "editor-info-card"
                ):
                    ui.label("Information").classes("text-h6").props("role=heading aria-level=2")
                    ui.separator()

                    figures = {}

                    # Each row is a name, a value and what the value
                    # means. The last two move as the reader edits; the
                    # first two never do. One set of rows for both
                    # formats -- they say the same things about the same
                    # file -- differing only in what a block of it is
                    # called: a reader has captions in front of them or
                    # paragraphs, and "block" is neither.
                    counted = "captions" if data_format == "srt" else "paragraphs"

                    rows = (
                        (
                            "Media file",
                            filename,
                            "The source file for this transcription.",
                        ),
                        (
                            "Media length",
                            "media",
                            "The length of the source file.",
                        ),
                        (
                            "Language",
                            language,
                            "The language used for the transcription.",
                        ),
                        (
                            counted.capitalize(),
                            "captions",
                            f"The number of {counted} in the transcription.",
                        ),
                        (
                            "Reading speed",
                            "wpm",
                            "Average reading speed across the transcription.",
                        ),
                    )

                    with ui.column().classes("editor-info-rows"):
                        for label, value, explanation in rows:
                            with ui.row().classes("editor-info-row"):
                                ui.label(label).classes("editor-info-label")

                                with ui.column().classes("editor-info-value"):
                                    # A figure the editor keeps up to
                                    # date is registered by name; the
                                    # fixed ones are drawn as they are.
                                    if value in ("captions", "wpm", "media"):
                                        figures[value] = ui.label().classes(
                                            "editor-info-figure"
                                        )
                                    else:
                                        ui.label(value).classes(
                                            "editor-info-figure"
                                        )

                                    if explanation:
                                        ui.label(explanation).classes(
                                            "editor-info-explanation"
                                        )

                    editor.set_status_elements(**figures)

                    with ui.row().classes("w-full justify-end"):
                        info_close_button = ui.button(
                            "Close", on_click=info_dialog.close
                        ).props("flat").classes("editor-btn")

                def focus_info_close_button_on_open(event) -> None:
                    # Move focus into the dialog when it opens rather than
                    # leaving it on the toolbar button, which would leave
                    # Space free to fall through to the browser's native
                    # video play/pause shortcut (F-74).
                    if event.sender.value:
                        focus_element(info_close_button)

                info_dialog.on_value_change(focus_info_close_button_on_open)

                ui.button(icon="info").props(
                    'flat aria-label="Information"'
                ).classes("editor-btn editor-icon").on(
                    "click", info_dialog.open
                ).tooltip("Information")

                # Who spoke how much. A transcription only: a subtitle file
                # has no speakers to count. Its own dialog and button rather
                # than rows of Information -- a table of ten columns does not
                # fit that box -- and an icon, like the button before it, with
                # the name for a screen reader and for the pointer.
                if data_format != "srt":
                    speaker_statistics = SpeakerStatisticsDialog(editor)

                    ui.button(icon="sym_o_bar_chart").props(
                        'flat aria-label="Speaker statistics"'
                    ).classes("editor-btn editor-icon").on(
                        "click", speaker_statistics.open
                    ).tooltip("Speaker statistics")

                # The settings that change how the editor behaves while it is
                # worked in: what follows the recording, the timeline, what is
                # marked in the text. They are set now and then rather than
                # used all the time, so like Shortcuts and Info they are an
                # icon, and what used to be a row of switches under the video
                # is the menu it opens. The menu is filled in further down,
                # where what the switches act on exists.
                with ui.button(icon="settings").props(
                    'flat aria-label="Editor settings" aria-haspopup=dialog '
                    "aria-expanded=false"
                ).classes("editor-btn editor-icon") as settings_button:
                    # Where the other icons' tooltips are (below). The menu
                    # opens below too, and the pointer is still on the button
                    # when it does, so the tooltip is put away when the menu
                    # opens and kept off while it is open.
                    settings_tip = ui.tooltip("Editor settings")

                    # Quasar gives a menu role="menu", which promises a list
                    # of menu items; this holds switches, so it says what it
                    # is. It stays open until Esc or a click outside, so a
                    # few settings cost one opening, and focus goes into it
                    # and comes back to the button.
                    settings_menu = ui.menu().props(
                        'role=dialog aria-label="Editor settings"'
                    ).classes("editor-settings-menu")

                def settings_menu_toggled(event) -> None:
                    settings_button.props(
                        "aria-expanded=" + ("true" if event.value else "false")
                    )
                    if event.value:
                        settings_tip.props("disable")
                        settings_tip.run_method("hide")
                        return

                    settings_tip.props(remove="disable")

                    # Esc hands focus back to the button, but Quasar gives it
                    # to the button's own presentational span, which does not
                    # take a Space the way the button does (F-74). Moved on
                    # to the button itself -- and only from there, so a click
                    # that closed the menu on something else is left alone.
                    ui.run_javascript(
                        "(function () {"
                        f' const gear = document.getElementById("{settings_button.html_id}");'
                        " const check = function () {"
                        "  const here = document.activeElement;"
                        "  if (gear && here !== gear && gear.contains(here)) gear.focus();"
                        " };"
                        " setTimeout(check, 60); setTimeout(check, 350);"
                        "})();"
                    )

                settings_menu.on_value_change(settings_menu_toggled)

                ui.separator().props("vertical")

                ui.button("Export", icon="download").props("flat").classes(
                    "editor-btn editor-toolbar-btn editor-outlined"
                ).on("click", lambda: editor.show_export_dialog(filename))

                with ui.button("Save", icon="save") as save_button:
                    save_button.on("click", lambda: editor.save_srt_changes())
                    save_button.props("flat").classes(
                        "editor-btn editor-toolbar-btn editor-outlined"
                    )

                with ui.button(icon="close").props(
                    'flat aria-label="Close editor"'
                ).classes("editor-btn editor-icon") as close_button:
                    close_button.on("click", lambda: editor.close_editor("/home"))
                    close_button.tooltip("Close editor")

        # One document editor for both formats now; subtitleMode (set in
        # TranscriptEditor.build) is what tells it to drop the speaker margin
        # for a length guideline and a per-caption delete action.
        transcript = TranscriptEditor(editor)

        # Said on a phone instead of the editor, which is a caption list, a
        # video and a timeline side by side and wants a desk. A sentence
        # rather than a redirect: a reader who followed a link here should
        # be told what to do, not bounced back to where they came from.
        # The stylesheet decides which of the two is on screen -- the
        # server cannot know how wide a phone is, and a reader who turns
        # the tablet in their hands should not have to reload.
        with ui.element("div").classes("editor-too-small w-full"):
            ui.icon("desktop_windows").style("font-size: 2.5rem;").props(
                'role="img" aria-hidden="true"'
            )
            ui.label("Editing needs a bigger screen").classes(
                "editor-too-small-title"
            )
            ui.label(
                "The editor puts the recording, the captions and the "
                "timeline side by side. Open this transcription on a "
                "computer to edit it."
            )

            # Reading it back does fit a phone, so the notice offers that
            # rather than only turning the reader away -- the same page
            # the jobs list's own card opens.
            ui.button(
                "View transcription",
                on_click=lambda: ui.navigate.to(
                    f"/view?uuid={uuid}&filename={filename}&model={model}"
                    f"&language={language}&data_format={data_format}"
                ),
            ).props("flat color=black")
            ui.button(
                "Back to my files", on_click=lambda: ui.navigate.to("/home")
            ).props("flat color=black")

        with ui.splitter(value=60).classes("editor-panes w-full h-full") as splitter:
            with splitter.before:
                with ui.card().classes("editor-panel w-full h-full"):
                    # A long transcription can put well over a hundred
                    # keyboard stops (two time fields per block) between here
                    # and the video/settings panel, with nothing in between
                    # to jump past them (WCAG 2.4.1). Same skip-link pattern
                    # as "Skip to content" in common.py: an invisible link,
                    # revealed on focus, targeting a tabindex="-1" landmark
                    # at the top of the other panel.
                    ui.link(
                        "Skip to video and settings", "#srt-player-panel"
                    ).classes("skip-link")
                    if data_format == "srt":
                        # Right after the link above, so it is the last stop
                        # before the text: Shift+Tab from a caption lands
                        # here, which is where a reader fixing issues one
                        # after the other wants to go back to. Only there
                        # while the validation panel is open on an issue.
                        validation_skip = ui.link(
                            "Skip to validation issue", "#"
                        ).classes("skip-link")
                        validation_skip.on(
                            "click.prevent",
                            lambda: editor.validation_panel
                            and editor.validation_panel.focus_issue(),
                        )
                        validation_skip.set_visibility(False)
                    ui.element("div").props(
                        'id=srt-transcript-panel tabindex=-1 role=group'
                        ' aria-label="Transcript"'
                    ).style(
                        "position: absolute; width: 0; height: 0;"
                        " overflow: hidden; outline: none;"
                    )
                    # The text's own heading, unseen, so a screen reader's
                    # heading keys reach it as they reach the cards beside it
                    # (Validation, Find, Comments: h2 as well) -- F-65.
                    ui.label(
                        "Captions" if data_format == "srt" else "Transcript"
                    ).classes("sr-only").props("role=heading aria-level=2")
                    with ui.scroll_area().style("height: calc(90vh - 100px);"):
                        if data_format == "srt":
                            editor.parse_srt(data["result"])
                        else:
                            editor.parse_txt(data["result"])

                        transcript.build()
                        # Apply the restored autoscroll preference to the new
                        # editor, not just to later clicks.
                        transcript.set_follow(editor.autoscroll)
                        transcript.body.set_highlight_word(editor.highlight_word)
                        transcript.body.set_show_edits(editor.show_my_edits)

                with splitter.after:
                    with ui.card().classes("editor-panel w-full h-full"):
                        # The link moves focus to the panel; the caret then
                        # goes back to where it was and the text scrolls to
                        # it, rather than the reader landing at the top.
                        ui.link(
                            "Skip to transcript", "#srt-transcript-panel"
                        ).classes("skip-link").on(
                            "click", lambda: transcript.focus_caret()
                        )
                        ui.element("div").props(
                            'id=srt-player-panel tabindex=-1 role=group'
                            ' aria-label="Video and settings"'
                        ).style(
                            "position: absolute; width: 0; height: 0;"
                            " overflow: hidden; outline: none;"
                        )
                        with ui.element("div").classes("video-frame w-full h-full"):
                            video = ui.video(
                                f"/video/{uuid}",
                                controls=False,
                                autoplay=False,
                                loop=False,
                            ).classes("w-full h-full")
                            editor.set_video_player(video)
                            # The length is only known to the player; asked
                            # once the page is up, for the information box
                            # and for Validate's check against it.
                            ui.timer(
                                0, lambda: editor.look_up_media_seconds(video), once=True
                            )
                            video.on(
                                "loadedmetadata",
                                lambda: editor.look_up_media_seconds(video),
                            )
                            # playsinline: iOS plays a video fullscreen
                            # without it, which takes the captions off
                            # the screen every time the reader presses
                            # play on a tablet.
                            video.props(
                                "playsinline webkit-playsinline preload='auto'"
                            )

                            # Subtitles only -- a transcription's own
                            # blocks are a speaker's whole turn, not a
                            # short timed cue, and would cover half the
                            # video rather than read like a real subtitle.
                            if data_format == "srt":
                                # Hidden from a screen reader: it repeats
                                # the caption the editor already holds, as
                                # text a reader of the page can reach, and
                                # changes with every caption. A caption burnt
                                # into a video is not in the page either.
                                overlay = (
                                    ui.element("div")
                                    .classes("video-subtitle-overlay")
                                    .props('aria-hidden="true"')
                                )
                                # The overlay sizes its own type so a line
                                # of the guideline's full length still fits
                                # the frame on one line -- the limit itself
                                # is a setting, so the stylesheet is told
                                # what it is rather than hard-coding it.
                                overlay.style(
                                    "--subtitle-char-limit: "
                                    f"{settings.CHARACTER_LIMIT}"
                                )
                                overlay.set_visibility(False)
                                transcript.set_overlay(overlay)

                                transcript.set_overlay_enabled(
                                    editor.show_subtitle_overlay
                                )

                            # The player's own controls, in place of the
                            # browser's bar: play and pause, "play with
                            # context", speed, a position bar and the volume.
                            # Over the foot of the picture, as the browser's
                            # were, and in the frame so they share its
                            # rounded corners; a recording with no picture
                            # turns the frame into the player's own surface
                            # instead (see PlayerControls). Everything they
                            # show they read from the video; the one thing
                            # that needs the editor is the stretch around the
                            # caption the caret was last in.
                            player_controls = PlayerControls(
                                filename,
                                captions=data_format == "srt",
                                captions_on=editor.show_subtitle_overlay,
                            )
                            player_controls.on(
                                "playcontext", transcript.play_with_context_here
                            )

                            # The CC button: the subtitles on the picture, on
                            # or off. It shows what a viewer sees while the
                            # recording plays, so it belongs with the player
                            # rather than among the editor's own markings.
                            # Subtitles only, the same as the overlay itself.
                            if data_format == "srt":

                                def save_show_overlay(event) -> None:
                                    value = bool(event.args)
                                    editor.show_subtitle_overlay = value
                                    app.storage.user[OVERLAY_SHOW_KEY] = value
                                    transcript.set_overlay_enabled(value)

                                player_controls.on("captions", save_show_overlay)

                        # Where speech is, under the video: drawn from the
                        # word timings rather than from the audio, so it
                        # costs no decoding and no second download of the
                        # recording. Nothing to draw without them.
                        #
                        # Subtitles only, the same as the overlay: this is a
                        # tool for timing short cues against speech, and a
                        # transcription's blocks are a speaker's whole turn
                        # -- there is no cue timing to do there, and the
                        # brackets would be minutes wide.
                        timeline = None

                        if data_format == "srt" and editor.words:
                            timeline = SpeechTimeline().classes("w-full")
                            transcript.set_timeline(timeline)

                            # Where the reader left it: under the video, or
                            # along the foot of the page. Only where it
                            # starts -- the component owns the position from
                            # then on and reports each move back here to be
                            # remembered.
                            timeline.set_docked(
                                app.storage.user.get(TIMELINE_DOCK_KEY, False)
                            )

                            def save_dock(event) -> None:
                                app.storage.user[TIMELINE_DOCK_KEY] = bool(
                                    (event.args or {}).get("docked")
                                )

                            timeline.on("dock", save_dock)
                            # Restored before the first paint, so a reader
                            # who turned it off does not see it flash past.
                            timeline.set_shown(editor.show_timeline)

                        # Always run, independent of the autoscroll switch
                        # below -- follow_video only moves the editor's own
                        # active block when that is on, but the overlay is
                        # a preview of what a viewer sees, not tied to it.
                        video.on("timeupdate", transcript.follow_video)

                        def settings_group(title: str = "") -> ui.column:
                            """
                            A group of settings, one to a row. With a title it
                            is a group for a screen reader too, named by it, so
                            "Review tools, group" is heard before the switches
                            in it. Without one it is only a column: the first
                            group has none, being what is left when what has a
                            name of its own is taken away.
                            """

                            group = ui.column().classes(
                                "editor-settings-group items-stretch gap-1 w-full"
                            )
                            if title:
                                with group:
                                    title_label = ui.label(title).classes(
                                        "editor-settings-title"
                                    )
                                group.props(
                                    f"role=group aria-labelledby={title_label.html_id}"
                                )

                            return group

                        # The settings, in the menu the gear in the toolbar
                        # opens (see settings_menu), in two groups by what
                        # they are about: how the editor follows the recording
                        # and the strip that shows where its speech is, with no
                        # title, and the review tools (what is marked in the
                        # text, with the sensitivity selector last) under
                        # theirs. "Review tools" is what the manual calls them.
                        with settings_menu, ui.column().classes(
                            "editor-settings"
                        ) as settings_content:
                            with settings_group():

                                def save_follow(event) -> None:
                                    value = bool(event.sender.value)
                                    editor.set_autoscroll(value)
                                    app.storage.user[AUTOSCROLL_KEY] = value
                                    transcript.set_follow(value)
                                    transcript.set_highlight_word(value)

                                    # A click on this switch (or the ones
                                    # below) can leave real DOM focus on a
                                    # presentational wrapper around it
                                    # rather than on the switch itself; a
                                    # later Space keypress then falls
                                    # through to the browser's native video
                                    # play/pause shortcut instead of doing
                                    # nothing or toggling the switch again
                                    # (see F-74). Re-focusing the switch
                                    # after every change closes that gap.
                                    focus_element(event.sender)

                                # Scrolling to the block and marking the word
                                # in it are two halves of one thing --
                                # following the recording -- so the switch
                                # offers them as one when there is word-level
                                # data to follow, and plain Autoscroll (block
                                # only) when there is not.
                                following_words = bool(editor.words)

                                follow = ui.switch(
                                    "Follow audio" if following_words else "Autoscroll",
                                    value=editor.autoscroll,
                                ).props("dense left-label data-autofocus").classes("editor-switch")
                                # Click only fires from a mouse. Quasar's
                                # QToggle answers Enter/Space with its own
                                # internal onClick(), which only emits
                                # update:model-value -- never a DOM click.
                                # Measured: with "click" here, Enter/Space
                                # visibly flips the switch but save_follow
                                # never runs, so nothing is persisted and
                                # nothing downstream updates -- the switch
                                # was a mouse-only control despite looking
                                # like any other. update:model-value fires
                                # for a mouse click too, with the same
                                # event.sender.value, so save_follow needs
                                # no change of its own. The sensitivity
                                # toggle below already listens on
                                # update:model-value for the same reason.
                                follow.on("update:model-value", save_follow)

                                if following_words:
                                    with follow:
                                        ui.tooltip(
                                            "Follow playback and highlight the "
                                            "current word."
                                        )

                                # Only when there is a strip to hide: it is
                                # drawn from word timings, and subtitles
                                # only.
                                if timeline is not None:

                                    def save_show_timeline(event) -> None:
                                        value = bool(event.sender.value)
                                        editor.show_timeline = value
                                        app.storage.user[TIMELINE_SHOW_KEY] = value
                                        timeline.set_shown(value)

                                        # See save_follow above (F-74).
                                        focus_element(event.sender)

                                    timeline_switch = ui.switch(
                                        "Timeline",
                                        value=editor.show_timeline,
                                    ).props("dense left-label").classes("editor-switch")
                                    # Same reason as the switches above:
                                    # "click" is mouse-only on a QToggle,
                                    # and update:model-value fires for a
                                    # keyboard activation too.
                                    timeline_switch.on(
                                        "update:model-value", save_show_timeline
                                    )
                                    with timeline_switch:
                                        ui.tooltip(
                                            "Show the caption timeline under "
                                            "the video."
                                        )

                            review_group = settings_group("Review tools")
                            with review_group:
                                # Offered wherever there are transcribed
                                # words to compare against, with or without
                                # confidence scores: knowing which words came
                                # from the recording is enough to know which
                                # ones did not.
                                if editor.words:

                                    def save_show_edits(event) -> None:
                                        value = bool(event.sender.value)
                                        transcript.set_show_my_edits(value)
                                        app.storage.user[EDITS_SHOW_KEY] = value

                                        # See save_follow above (F-74).
                                        focus_element(event.sender)

                                    edits_switch = ui.switch(
                                        "My edits",
                                        value=editor.show_my_edits,
                                    ).props("dense left-label").classes("editor-switch edits-switch")
                                    # Same reason as the switches above:
                                    # "click" is mouse-only on a QToggle,
                                    # and update:model-value fires for a
                                    # keyboard activation too.
                                    edits_switch.on(
                                        "update:model-value", save_show_edits
                                    )
                                    with edits_switch:
                                        ui.tooltip(
                                            "Highlight words you have added or "
                                            "changed"
                                        )

                                # Only a transcription can hold highlights;
                                # a set of subtitles is saved as plain SRT.
                                if data_format != "srt":

                                    def save_show_highlights(event) -> None:
                                        value = bool(event.sender.value)

                                        # The highlight command turns this on
                                        # itself and moves the switch to
                                        # match, which lands here too.
                                        if value != editor.show_highlights:
                                            transcript.set_show_highlights(value)

                                        # Not saved: hiding them is a way of
                                        # looking at the text for a while, and
                                        # every editor opens with them shown.

                                        # See save_follow above (F-74).
                                        focus_element(event.sender)

                                    highlights_switch = ui.switch(
                                        "Highlights",
                                        value=editor.show_highlights,
                                    ).props("dense left-label").classes(
                                        "editor-switch highlights-switch"
                                    )
                                    # Same reason as the switches above:
                                    # "click" is mouse-only on a QToggle,
                                    # and update:model-value fires for a
                                    # keyboard activation too.
                                    highlights_switch.on(
                                        "update:model-value", save_show_highlights
                                    )
                                    with highlights_switch:
                                        ui.tooltip(
                                            "Show the words you have "
                                            "highlighted. Hiding them keeps "
                                            "them."
                                        )

                                    def highlights_shown() -> None:
                                        highlights_switch.value = True

                                    editor.on_highlights_shown = highlights_shown
                                # Only a transcription can hold comments; a
                                # set of subtitles is saved as plain SRT.
                                if data_format != "srt":

                                    def save_show_comments(event) -> None:
                                        value = bool(event.sender.value)

                                        # The comment command turns this on
                                        # itself and moves the switch to
                                        # match, which lands here too.
                                        if value != editor.show_comments:
                                            transcript.set_show_comments(value)

                                        # Not saved: hiding them is a way of
                                        # looking at the text for a while, and
                                        # every editor opens with them shown.

                                        # See save_follow above (F-74).
                                        focus_element(event.sender)

                                    comments_switch = ui.switch(
                                        "Comments",
                                        value=editor.show_comments,
                                    ).props("dense left-label").classes(
                                        "editor-switch comments-switch"
                                    )
                                    # Same reason as the switches above:
                                    # "click" is mouse-only on a QToggle,
                                    # and update:model-value fires for a
                                    # keyboard activation too.
                                    comments_switch.on(
                                        "update:model-value", save_show_comments
                                    )
                                    with comments_switch:
                                        ui.tooltip(
                                            "Show the comments on words. "
                                            "Hiding them keeps them."
                                        )

                                    def comments_shown() -> None:
                                        comments_switch.value = True

                                    editor.on_comments_shown = comments_shown

                                # One control rather than a switch plus a level:
                                # "off" is just the lowest setting of the same
                                # thing, and splitting them meant two places to
                                # look to find out whether anything was being
                                # flagged at all. Only offered when the result
                                # carries confidence scores; older jobs have none
                                # to show.
                                if editor.has_confidence:
                                    # The count is under the row, in a place of its own, and the row does
                                    # not wrap, so the menu is as wide and as tall with the marking off as
                                    # with it on. (The count used to be a third item in the row, which made
                                    # the menu wider when it showed and then wrapped it onto a line of
                                    # its own.)
                                    with ui.column().classes(
                                        "editor-settings-uncertain items-stretch gap-1 w-full"
                                    ):
                                        with ui.row().classes(
                                            "items-center justify-between gap-4 no-wrap w-full"
                                        ):
                                            uncertain_label = ui.label("Uncertain words:")
                                            uncertain_label.classes(
                                                "text-sm text-theme-secondary"
                                            )

                                            def paint_sensitivity(choice) -> None:
                                                """
                                                The review violet belongs to the
                                                levels, not to "Off" -- one
                                                toggle-color paints whichever
                                                segment is selected, which made the
                                                loudest thing in the panel the
                                                setting that marks nothing at all.
                                                """

                                                off = choice == "off"

                                                sensitivity.props(
                                                    remove=(
                                                        "toggle-color=toggle-off "
                                                        "toggle-text-color=toggle-off-fg"
                                                        if not off
                                                        else "toggle-color=review-accent "
                                                        "toggle-text-color=review-accent-fg"
                                                    )
                                                )
                                                sensitivity.props(
                                                    "toggle-color=toggle-off "
                                                    "toggle-text-color=toggle-off-fg"
                                                    if off
                                                    else "toggle-color=review-accent "
                                                    "toggle-text-color=review-accent-fg"
                                                )

                                            def save_sensitivity(event) -> None:
                                                choice = event.sender.value

                                                paint_sensitivity(choice)

                                                # "off" is not one of the editor's own
                                                # sensitivities -- it is the marking
                                                # turned off, with whatever level was
                                                # last chosen left untouched underneath
                                                # so that coming back lands where the
                                                # reader left it.
                                                editor.set_show_uncertain_words(
                                                    choice != "off"
                                                )
                                                app.storage.user[REVIEW_SHOW_KEY] = (
                                                    choice != "off"
                                                )

                                                if choice == "off":
                                                    return

                                                editor.set_review_sensitivity(choice)
                                                # Persist what the editor accepted, so
                                                # an unrecognised value cannot be
                                                # stored.
                                                app.storage.user[REVIEW_SENSITIVITY_KEY] = (
                                                    editor.review_sensitivity
                                                )

                                            sensitivity = ui.toggle(
                                                {
                                                    "off": "Off",
                                                    "low": "Low",
                                                    "medium": "Medium",
                                                    "high": "High",
                                                },
                                                value=(
                                                    editor.review_sensitivity
                                                    if editor.show_uncertain_words
                                                    else "off"
                                                ),
                                            ).props(
                                                "dense unelevated no-caps role=group "
                                                f"aria-labelledby={uncertain_label.html_id}"
                                            )
                                            paint_sensitivity(
                                                editor.review_sensitivity
                                                if editor.show_uncertain_words
                                                else "off"
                                            )
                                            sensitivity.on(
                                                "update:model-value", save_sensitivity
                                            )
                                            with sensitivity:
                                                ui.tooltip(
                                                    "Higher levels also highlight words "
                                                    "the model is more certain about."
                                                )

                                        with ui.element("div").classes("editor-settings-count"):
                                                flagged = ui.label().classes(
                                                    "text-sm text-theme-muted review-count"
                                                )
                                                # The count changes when the level does;
                                                # say so without moving focus (WCAG 4.1.3).
                                                flagged.props("role=status aria-live=polite")
                                                editor.set_flagged_count_element(flagged)

                            # Pauses between paragraphs (#202): a transcription
                            # only, since a subtitle's gaps are its timing and
                            # the strip under the video shows them. One control
                            # for on/off and how long, the way the uncertain
                            # words are, so "Off" is just the lowest setting.
                            if data_format != "srt":
                                pause_group = settings_group("Pauses")
                                with pause_group:
                                    with ui.row().classes(
                                        "items-center justify-between gap-4 no-wrap w-full"
                                    ):
                                        pause_label = ui.label("Show pauses of:")
                                        pause_label.classes(
                                            "text-sm text-theme-secondary"
                                        )

                                        def paint_pause_level(choice) -> None:
                                            """
                                            "Off" is drawn plainly, as the
                                            uncertain-words control does it.
                                            """

                                            remove, add = level_colours(choice)

                                            pause_level.props(remove=remove)
                                            pause_level.props(add)

                                        def pause_choice(event=None) -> str:
                                            return (
                                                f"{editor.pause_threshold:g}"
                                                if editor.show_pauses
                                                else "off"
                                            )

                                        def announce_pauses() -> None:
                                            """
                                            Say what the change did, without
                                            moving focus (WCAG 4.1.3).
                                            """

                                            if not editor.show_pauses:
                                                pause_status.text = "Pauses are hidden."
                                                return

                                            # Between paragraphs and inside them.
                                            shown = len(
                                                editor.pauses(editor.pause_threshold)
                                            ) + sum(
                                                len(gaps)
                                                for gaps in editor.inline_pauses_all(
                                                    editor.pause_threshold
                                                ).values()
                                            )
                                            unit = (
                                                "second"
                                                if editor.pause_threshold == 1
                                                else "seconds"
                                            )
                                            pause_status.text = (
                                                f"{shown} "
                                                f"{'pause' if shown == 1 else 'pauses'} "
                                                f"of {editor.pause_threshold:g} "
                                                f"{unit} or longer shown."
                                            )

                                        def save_pause_level(event) -> None:
                                            choice = event.sender.value

                                            # The level is one of the offered
                                            # ones, or it is "off"; clean_threshold
                                            # settles anything else.
                                            if choice == "off":
                                                editor.set_pauses(False)
                                            else:
                                                editor.set_pauses(True, choice)

                                            paint_pause_level(choice)
                                            pause_notation_toggle.set_enabled(
                                                editor.show_pauses
                                            )
                                            app.storage.user[PAUSE_SHOW_KEY] = (
                                                editor.show_pauses
                                            )
                                            # What the editor accepted, so an
                                            # unrecognised value cannot be stored.
                                            app.storage.user[PAUSE_THRESHOLD_KEY] = (
                                                editor.pause_threshold
                                            )
                                            announce_pauses()

                                        pause_level = ui.toggle(
                                            {
                                                "off": "Off",
                                                **{
                                                    f"{level:g}": f"{level:g} s"
                                                    for level in PAUSE_THRESHOLDS
                                                },
                                            },
                                            value=pause_choice(),
                                        ).props(
                                            "dense unelevated no-caps role=group "
                                            f"aria-labelledby={pause_label.html_id}"
                                        )
                                        paint_pause_level(pause_choice())
                                        pause_level.on(
                                            "update:model-value", save_pause_level
                                        )
                                        with pause_level:
                                            ui.tooltip(
                                                "Show a marker between two "
                                                "paragraphs, and between two "
                                                "words of one, when nothing was "
                                                "said for at least this long."
                                            )

                                    # How a pause is written. Always drawn, and
                                    # switched off while pauses are off: the
                                    # menu is the same size with pauses off as
                                    # with them on, as it is with the uncertain
                                    # words, so the rows do not move under the
                                    # pointer when the level is changed.
                                    with ui.row().classes(
                                        "items-center justify-between gap-4 no-wrap w-full"
                                    ):
                                        notation_label = ui.label("Written as:")
                                        notation_label.classes(
                                            "text-sm text-theme-secondary"
                                        )

                                        def save_pause_notation(event) -> None:
                                            editor.set_pauses(
                                                editor.show_pauses,
                                                notation=event.sender.value,
                                            )
                                            app.storage.user[PAUSE_NOTATION_KEY] = (
                                                editor.pause_notation
                                            )

                                        pause_notation_toggle = ui.toggle(
                                            {
                                                key: format_pause(6.4, key)
                                                for key in PAUSE_NOTATIONS
                                            },
                                            value=editor.pause_notation,
                                        ).props(
                                            "dense unelevated no-caps role=group "
                                            f"{PAUSE_ON_COLOURS} "
                                            f"aria-labelledby={notation_label.html_id}"
                                        )
                                        pause_notation_toggle.on(
                                            "update:model-value", save_pause_notation
                                        )
                                        pause_notation_toggle.set_enabled(
                                            editor.show_pauses
                                        )

                                    # What the figure is and is not, always
                                    # shown (the export says the same, in the
                                    # same words): it comes from the
                                    # transcription's timings, so a filler the
                                    # model left out is a pause here, and
                                    # nothing in the audio was checked.
                                    # Everything in a machine transcription is
                                    # approximate; that is not said of the
                                    # pauses alone, nor is a level named as
                                    # less exact than another.
                                    ui.label(
                                        "Calculated from the transcription's "
                                        "timing, not measured in the audio."
                                    ).classes(
                                        "text-sm text-theme-muted "
                                        "editor-settings-note"
                                    )

                                    pause_status = ui.label().classes("sr-only")
                                    pause_status.props(
                                        "role=status aria-live=polite aria-atomic=true"
                                    )


                            # The menu is drawn at the end of the page, so Tab
                            # past its last row (or Shift+Tab before its first)
                            # would drop focus on the page behind it with the menu
                            # still open. Leaving it that way closes it and puts
                            # focus on the gear, which is where it came from.
                            settings_content.on(
                                "keydown",
                                settings_menu.close,
                                js_handler=(
                                    "(event) => {"
                                    " if (event.key !== 'Tab') return;"
                                    " const stops = [...event.currentTarget"
                                    ".querySelectorAll('button, [tabindex]')]"
                                    ".filter((e) => e.tabIndex >= 0 && !e.disabled"
                                    " && e.offsetParent !== null);"
                                    " if (!stops.length) return;"
                                    " const here = document.activeElement;"
                                    " const leaving = event.shiftKey"
                                    " ? here === stops[0]"
                                    " : here === stops[stops.length - 1];"
                                    " if (!leaving) return;"
                                    " event.preventDefault();"
                                    f" document.getElementById('{settings_button.html_id}')?.focus();"
                                    " emit();"
                                    "}"
                                ),
                            )

                            # A title with nothing under it is not shown (a set of
                            # subtitles with no words has no review tools).
                            review_group.set_visibility(
                                len(review_group.default_slot.children) > 1
                            )

                        # Validation results (issue #138), under the video:
                        # one issue at a time with Previous and Next,
                        # rather than a dialog over the work. Built hidden;
                        # Validate opens and refills it. Subtitles only, like
                        # Validate itself.
                        if data_format == "srt":
                            editor.validation_panel = ValidationPanel(
                                transcript,
                                captions=lambda: editor.captions,
                                return_focus=lambda: validate_button,
                                revalidate=editor.revalidate_items,
                            )
                            editor.validation_panel.skip_link = validation_skip
                            # The panel shows the issue of whichever caption
                            # the caret is in (WCAG 1.4.1).
                            transcript.on_caret = (
                                editor.validation_panel.follow_caret
                            )
                        else:
                            # Its counterpart in a transcription: the card
                            # where comments are written and read, drawn like
                            # the validation card and following the caret the
                            # same way. Shut until needed -- except in a file
                            # that already has comments, which opens on the
                            # first.
                            transcript.comments_panel = CommentsPanel(transcript)
                            transcript.comments_panel.open_first()

                        # Find, a deck of its own under the first one -- the
                        # validation card or the comments card, when that is
                        # open. Shut until it is asked for; closing it takes
                        # its marks off the text.
                        editor.find_panel = FindPanel(
                            editor, return_focus=lambda: editor.find_button
                        )
