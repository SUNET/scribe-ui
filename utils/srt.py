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
import json
import re
import time

from nicegui import events, ui
from typing import Callable, List, Optional
from utils.caption import SRTCaption
from utils.common import get_auth_header
from utils.settings import get_settings
from utils.srt_comments import CommentsMixin
from utils.srt_export import ExportMixin
from utils.srt_pauses import (
    DEFAULT_PAUSE_NOTATION,
    DEFAULT_PAUSE_THRESHOLD,
    PauseMixin,
    clean_notation,
    clean_threshold,
)
from utils.srt_render import RenderMixin, CHARACTER_LIMIT_EXCEEDED_COLOR
from utils.srt_review import (
    AUTOSCROLL_KEY,
    DEFAULT_REVIEW_SENSITIVITY,
    EDIT_TOOLTIP,
    EDITS_SHOW_KEY,
    OVERLAY_SHOW_KEY,
    TIMELINE_DOCK_KEY,
    TIMELINE_SHOW_KEY,
    REVIEW_SENSITIVITIES,
    REVIEW_SENSITIVITY_KEY,
    REVIEW_SHOW_KEY,
    REVIEW_TOOLTIP,
    WORDS_FORMAT_VERSION,
    ReviewMixin,
)
from utils.srt_search import SearchMixin
from utils.undo_redo import UndoRedoManager

# Re-exported so that `from utils.srt import ...` keeps working for everything
# that was here before the module was split up.
__all__ = [
    "AUTOSCROLL_KEY",
    "CHARACTER_LIMIT_EXCEEDED_COLOR",
    "DEFAULT_REVIEW_SENSITIVITY",
    "EDITS_SHOW_KEY",
    "EDIT_TOOLTIP",
    "OVERLAY_SHOW_KEY",
    "TIMELINE_DOCK_KEY",
    "TIMELINE_SHOW_KEY",
    "REVIEW_SENSITIVITIES",
    "REVIEW_SENSITIVITY_KEY",
    "REVIEW_SHOW_KEY",
    "REVIEW_TOOLTIP",
    "WORDS_FORMAT_VERSION",
    "SRTEditor",
]

settings = get_settings()


class SRTEditor(
    ReviewMixin, SearchMixin, ExportMixin, RenderMixin, CommentsMixin, PauseMixin
):
    def __init__(self, uuid: str, srt_format: str, filename: str):
        """
        Initialize the SRT editor with empty captions and other properties.
        """

        self.uuid = uuid
        # A recording made in the recorder: Export offers its original.
        # Asked of the backend once the page is up (pages/srt.py).
        self.has_original = False
        self.srt_format = srt_format
        self.captions: List[SRTCaption] = []
        self.selected_caption: Optional[SRTCaption] = None
        # Opens the Quick Jump prompt; set by the document view that owns it.
        self.on_quick_jump: Optional[Callable[[], None]] = None
        self.search_term = ""
        self.search_results = []
        self.current_search_index = 0
        # The caption the caret last settled in (the transcript reports it),
        # which is where a new search begins when none is live.
        self.caret_index: Optional[int] = None
        self.case_sensitive = False
        # The Find card and its toolbar button; set by the page. The text
        # editor hands the matches' words to on_find_marks.
        self.find_panel = None
        self.find_button = None
        self.on_find_marks: Optional[Callable] = None
        self._video_player = None
        self.autoscroll = False

        # Follow the audio word by word. Off by default: it needs one element
        # per word, which is only worth paying for when it is being used.
        self.highlight_word = False

        # Set by the document editor once it is built, so refresh_display has
        # somewhere to send changes; see refresh_display in srt_render.py.
        self.render_override: Optional[Callable] = None
        # Set the same way, for search and autoscroll to say which caption
        # the reader's attention should move to.
        self.on_select: Optional[Callable] = None
        self.words_per_minute_element = None
        # The status line's own figures, by name -- see set_status_elements.
        self.status_elements: dict = {}
        # How long the media file is, in seconds, as the player reports it.
        # None until the player has read the file, and for a file whose
        # length it cannot tell. Only the browser knows it -- see
        # look_up_media_seconds.
        self.media_seconds: Optional[float] = None
        self.speakers = set()

        # Seeded from what the page opened, not left as None until parsing:
        # the toolbar is built before any content is fetched, and everything
        # in it that asks which format is open -- the Shortcuts dialog most
        # of all, which is worded for captions or for paragraphs -- read
        # None and answered as though it were a transcription. parse_srt and
        # parse_txt still set it, and are still the authority once content
        # has actually been read.
        self.data_format = srt_format
        self.filename = filename

        # Per-word timings, empty for results produced before they existed.
        self.words: List[dict] = []
        self._word_midpoints: List[float] = []
        self.has_confidence = False
        # The language the recording was transcribed in, as the job names it
        # ("Swedish"), when the page knows it. The RTF export marks the text
        # with it (rtf_language()).
        self.language: Optional[str] = None
        self.show_uncertain_words = False
        self.show_my_edits = False
        # The reader's own highlights, shown whenever an editor is opened.
        # Hiding them draws nothing and reads out nothing, but keeps them, and
        # is not remembered: it is a way of looking at the text for a while,
        # and a hidden highlight forgotten for days is worse than having to
        # switch them off again.
        self.show_highlights = True
        # Told when a command turns them back on, so the switch can follow.
        self.on_highlights_shown = None
        # The reader's own comments, shown whenever an editor is opened.
        # Hiding them draws nothing and reads out nothing, but keeps them, and
        # is not remembered: it is a way of looking at the text for a while,
        # and a hidden comment forgotten for days is worse than having to
        # switch them off again.
        self.show_comments = True
        # Told when a command turns them back on, so the switch can follow.
        self.on_comments_shown = None
        # The strip under the video. On by default, the same as the overlay
        # and for the same reason: it shows what is already there rather
        # than adding anything to read.
        self.show_timeline = True
        # The caption playing right now, drawn over the video (subtitles
        # only). On by default, unlike the review markings: it shows what a
        # viewer would see rather than adding anything to read.
        self.show_subtitle_overlay = True
        self.review_sensitivity = DEFAULT_REVIEW_SENSITIVITY
        # Pauses between paragraphs (#202): off until the reader asks, and
        # then drawn from this many seconds. The level and the notation are
        # kept while it is off so that turning it on again lands where the
        # reader left it. Never part of the transcript or of a save.
        self.show_pauses = False
        self.pause_threshold = DEFAULT_PAUSE_THRESHOLD
        self.pause_notation = DEFAULT_PAUSE_NOTATION
        self.flagged_count_element = None

        # Initialize undo/redo manager
        self.undo_redo_manager = UndoRedoManager()
        self.undo_button = None
        self.redo_button = None

        # The words of the transcript as it was read in, one flat list, so
        # that "has the text been changed?" can be answered by comparing: the
        # marks on edited words miss a word that was only taken away. None
        # where nothing was read in. Only the words are kept, not the timing
        # or who said them, since splitting, joining and renaming do not
        # change the text.
        self.loaded_words: Optional[List[str]] = None

        # Track unsaved changes
        self._has_unsaved_changes = False
        self._save_confirmation_dialog = None
        self._pending_action_after_save: Optional[Callable] = None
        self._play_pause = False

    def has_unsaved_changes(self) -> bool:
        """
        Check if there are unsaved changes.
        """

        return self._has_unsaved_changes

    def mark_as_changed(self) -> None:
        """
        Mark the editor as having unsaved changes.
        """

        self._has_unsaved_changes = True

    def mark_as_saved(self) -> None:
        """
        Mark the editor as having no unsaved changes.
        """

        self._has_unsaved_changes = False

    def setup_beforeunload_warning(self) -> None:
        """
        Setup browser beforeunload warning for unsaved changes.
        """

        ui.run_javascript(
            """
            window.addEventListener('beforeunload', function(e) {
                if (window.hasUnsavedChanges) {
                    e.preventDefault();
                    e.returnValue = 'You have unsaved changes. Are you sure you want to leave?';
                    return e.returnValue;
                }
            });
        """
        )

    def update_beforeunload_state(self) -> None:
        """
        Update the browser's beforeunload state based on unsaved changes.
        """

        if self._has_unsaved_changes:
            ui.run_javascript("window.hasUnsavedChanges = true;")
        else:
            ui.run_javascript("window.hasUnsavedChanges = false;")

    def close_editor(self, redirect_url: Optional[str] = None) -> None:
        """
        Close the editor, prompting to save if there are unsaved changes.
        If redirect_url is provided, navigate there after closing.
        """

        def do_close():
            if redirect_url:
                ui.navigate.to(redirect_url)

        do_close()

    def save_state_for_undo(self) -> None:
        """
        Save the current state before making changes.
        """

        self.undo_redo_manager.save_state(self.captions, self.speakers)
        self._update_undo_redo_buttons()
        # Mark as having unsaved changes
        self.mark_as_changed()
        self.update_beforeunload_state()

    def restore_speakers(self, speakers) -> None:
        """
        Put the speaker list back as a restored state recorded it.

        Mutated in place rather than rebound: the list is read straight off
        the editor by the speaker menu and by refresh(), and a state saved
        before speakers were tracked carries None, which leaves the current
        list alone rather than emptying it.
        """

        if speakers is None:
            return

        self.speakers.clear()
        self.speakers.update(speakers)

    def undo(self) -> None:
        """
        Undo the last action.
        """
        previous_state = self.undo_redo_manager.undo(self.captions, self.speakers)
        if previous_state is not None:
            self.captions = previous_state.captions
            self.restore_speakers(previous_state.speakers)
            self.selected_caption = None
            self.renumber_captions()
            self.update_words_per_minute()
            # The text just moved, so which words are flagged moved with it.
            self.update_flagged_count()
            self.refresh_display(force_full_refresh=True)
            self._update_undo_redo_buttons()
            # Mark as having unsaved changes (undo is still a change from saved state)
            self.mark_as_changed()
            self.update_beforeunload_state()
        else:
            ui.notify("Nothing to undo", type="info", position="bottom")

    def redo(self) -> None:
        """
        Redo the last undone action.
        """
        next_state = self.undo_redo_manager.redo(self.captions, self.speakers)
        if next_state is not None:
            self.captions = next_state.captions
            self.restore_speakers(next_state.speakers)
            self.selected_caption = None
            self.renumber_captions()
            self.update_words_per_minute()
            # The text just moved, so which words are flagged moved with it.
            self.update_flagged_count()
            self.refresh_display(force_full_refresh=True)
            self._update_undo_redo_buttons()
            # Mark as having unsaved changes
            self.mark_as_changed()
            self.update_beforeunload_state()
        else:
            ui.notify("Nothing to redo", type="info", position="bottom")

    def _update_undo_redo_buttons(self) -> None:
        """
        Update the enabled state of undo/redo buttons.
        """
        if self.undo_button:
            if self.undo_redo_manager.can_undo():
                self.undo_button.enable()
                self.undo_button.props("flat dense color=black")
            else:
                self.undo_button.disable()
                self.undo_button.props("flat dense color=grey")

        if self.redo_button:
            if self.undo_redo_manager.can_redo():
                self.redo_button.enable()
                self.redo_button.props("flat dense color=black")
            else:
                self.redo_button.disable()
                self.redo_button.props("flat dense color=grey")

    def create_undo_redo_panel(self) -> None:
        """
        Create the undo/redo buttons panel.
        """
        with ui.row().classes("editor-toolbar-group"):
            self.undo_button = (
                ui.button("Undo", icon="undo")
                .props("flat")
                .classes("editor-btn editor-toolbar-btn editor-quiet")
                .on("click", self.undo)
            )
            self.undo_button.disable()

            self.redo_button = (
                ui.button("Redo", icon="redo")
                .props("flat")
                .classes("editor-btn editor-toolbar-btn editor-quiet")
                .on("click", self.redo)
            )
            self.redo_button.disable()

    def save_srt_changes(self) -> None:
        try:
            if self.srt_format == "srt":
                data = self.export_srt()
                fmt = "srt"
            else:
                data = json.dumps(self.export_json())
                fmt = "json"

            jsondata = {"format": fmt, "data": data}
            headers = get_auth_header()
            headers["Content-Type"] = "application/json"
            res = httpx.put(
                f"{settings.API_URL}/api/v1/transcriber/{self.uuid}/result",
                headers=headers,
                json=jsondata,
            )
            res.raise_for_status()
        except httpx.HTTPError as e:
            ui.notify(
                f"Error:  Failed to save file:  {e}",
                type="negative",
                timeout=None,
                close_button="Close",
            )
            return

        # Mark as saved after successful save
        self.mark_as_saved()
        self.update_beforeunload_state()

        ui.notify(
            "File saved successfully",
            type="positive",
            position="bottom",
            icon="check_circle",
        )

    def set_highlight_word(self, highlight_word: bool) -> None:
        """
        Set whether the word being played is highlighted.

        Coerced, because the value can come straight from stored preferences.
        """

        self.highlight_word = bool(highlight_word)

    def set_autoscroll(self, autoscroll: bool) -> None:
        """
        Set autoscroll property.

        Coerced, because the value can come straight from stored preferences.
        """
        self.autoscroll = bool(autoscroll)

    async def handle_key_event(self, event: events.KeyEventArguments) -> None:
        # Only handle keydown events, not keyup to prevent double-firing
        if not event.action.keydown:
            return

        match event.key:
            # Play/pause video, Ctrl+Space. self._play_pause is set
            # optimistically here and reconciled against the player's
            # own play/pause events in _set_play_pause_state (see
            # set_video_player) -- see F-40.
            case " " if event.modifiers.ctrl and not event.modifiers.shift and not event.modifiers.alt and not event.modifiers.meta:
                if self._video_player:
                    if self._play_pause:
                        self._video_player.pause()
                        self._set_play_pause_state(False)
                    else:
                        self._video_player.play()
                        self._set_play_pause_state(True)

            # Undo, Ctrl+Z
            case "z" if event.modifiers.ctrl and not event.modifiers.shift:
                self.undo()
            case "z" if event.modifiers.meta and not event.modifiers.shift:
                self.undo()

            # Redo, Ctrl+Y
            case "y" if event.modifiers.ctrl and not event.modifiers.shift:
                self.redo()
            case "z" if event.modifiers.meta and event.modifiers.shift:
                self.redo()
            case "y" if event.modifiers.meta and not event.modifiers.shift:
                self.redo()

            # Quick Jump, Ctrl+G / Cmd+G: "go to", as in most editors.
            # Shift is not asked about: Ctrl+Shift+G is find-previous in a
            # browser, which is just as much not wanted here.
            case "g" if (
                (event.modifiers.ctrl or event.modifiers.meta)
                and not event.modifiers.alt
            ):
                if self.on_quick_jump is not None:
                    self.on_quick_jump()

            # Open find, Ctrl+F
            case "f" if event.modifiers.ctrl and not event.modifiers.shift:
                self.open_find()
            case "f" if event.modifiers.meta and not event.modifiers.shift:
                self.open_find()

            # Find and replace, Ctrl+H, as in Word. Ctrl only: Cmd+H hides
            # the application on a Mac and never reaches the page.
            case "h" if event.modifiers.ctrl and not event.modifiers.shift:
                self.open_find(replace=True)

            # Save file, Ctrl+S / Cmd+S
            case "s" if event.modifiers.ctrl or event.modifiers.meta:
                self.save_srt_changes()

            # Export file, Ctrl+E / Cmd+E
            case "e" if event.modifiers.ctrl and not event.modifiers.shift:
                self.show_export_dialog(self.filename)
            case "e" if event.modifiers.meta and not event.modifiers.shift:
                self.show_export_dialog(self.filename)

            # Validate captions, Ctrl+Shift+V. Subtitles only -- there is
            # nothing to validate in a transcription, which has neither a
            # line-length guideline nor a line count to exceed. Ctrl rather
            # than Cmd as well: Cmd+Shift+V is paste-without-formatting on a
            # Mac, which a text editor should not be taking.
            case "v" if (
                event.modifiers.ctrl
                and event.modifiers.shift
                and self.data_format == "srt"
            ):
                self.validate_captions()

            # Everything else
            case _:
                pass

    def set_words_per_minute_element(self, element) -> None:
        """
        Set the element to display words per minute.
        """

        self.words_per_minute_element = element

    def set_status_elements(self, **elements) -> None:
        """
        Register the status line's own figures, by name: "captions",
        "duration" and "wpm". Each is a label of its own rather than one
        line of text, so each can say what it means on hover -- a bare
        number in a row of numbers explains nothing.

        The language is not among them: it never changes, so the page draws
        it once and the editor never touches it again.
        """

        self.status_elements = elements
        self.update_status()

    def status_values(self) -> dict:
        """
        What the status line reports, keyed the same way its elements are.
        """

        count = len(self.captions)

        # A reader editing a transcription has paragraphs in front of them,
        # not captions -- the same noun the information dialog's own row
        # label uses.
        noun = "caption" if self.data_format == "srt" else "paragraph"

        return {
            "captions": f"{count} {noun}" if count == 1 else f"{count} {noun}s",
            "duration": (
                self.format_duration(self.captions[-1].get_end_seconds())
                if self.captions
                else ""
            ),
            "wpm": f"{self.get_words_per_minute():.0f} wpm",
            "media": (
                self.format_duration(self.media_seconds)
                if self.media_seconds is not None
                else "\u2013"
            ),
        }

    def set_media_seconds(self, seconds: Optional[float]) -> None:
        """
        Record how long the media file is, and redraw the figures that show it.
        """

        self.media_seconds = seconds
        self.update_status()

    async def look_up_media_seconds(self, video) -> None:
        """
        Ask the browser how long the media file is. The length lives in the
        player's own element, so it has to come from there: wait for the file's
        metadata if the player has not read it yet, then answer the length --
        or nothing, when the player cannot tell. A recording made in the
        browser has no length in the file until it has been played to the end,
        and the player then says Infinity, which is no length to compare
        captions against.
        """

        try:
            seconds = await ui.run_javascript(
                f"""
                const video = getHtmlElement({video.id});
                if (!video) return null;
                if (video.readyState < 1) {{
                  await new Promise((resolve) => {{
                    video.addEventListener("loadedmetadata", resolve, {{ once: true }});
                    video.addEventListener("error", resolve, {{ once: true }});
                  }});
                }}
                return Number.isFinite(video.duration) ? video.duration : null;
                """,
                timeout=30.0,
            )
        except TimeoutError:
            return

        if isinstance(seconds, (int, float)) and seconds > 0:
            self.set_media_seconds(float(seconds))

    def update_status(self) -> None:
        """
        Redraw the status line: how many captions there are, how far the
        last one runs to, and how fast the result reads.
        """

        elements = getattr(self, "status_elements", None)

        if not elements:
            return

        values = self.status_values()

        for name, element in elements.items():
            element.set_text(values.get(name, ""))

    @staticmethod
    def format_duration(seconds: float) -> str:
        """
        A running time, as a viewer would read it off a player.
        """

        total = max(0, int(seconds))
        hours, remainder = divmod(total, 3600)
        minutes, secs = divmod(remainder, 60)

        if hours:
            return f"{hours}:{minutes:02d}:{secs:02d}"

        return f"{minutes}:{secs:02d}"

    def update_words_per_minute(self) -> None:
        """
        Update the words per minute display.

        The status line goes with it: the moments the words-per-minute
        figure changes -- an edit, a split, a merge, an undo -- are exactly
        the moments the caption count and the running time change too, and
        every one of them already calls this.
        """

        if self.words_per_minute_element:
            wpm = self.get_words_per_minute()
            # The value alone: the panel names it in a label of its own
            # beside this one, rather than repeating the name in the value.
            self.words_per_minute_element.set_text(f"{wpm:.2f}")

        self.update_status()

    def get_words_per_minute(self) -> float:
        """
        Calculate the average words per minute based on caption text.
        """

        total_words = sum(len(caption.text.split()) for caption in self.captions)
        total_seconds = sum(
            caption.get_end_seconds() - caption.get_start_seconds()
            for caption in self.captions
        )

        if total_seconds == 0:
            return 0.0

        return (total_words / total_seconds) * 60.0

    def seek_video(self, seconds: float) -> None:
        """
        Move the video to a point in the recording, if a player is attached.
        """

        if self._video_player:
            self._video_player.seek(seconds)

    # Play a stretch of the recording and stop at its end. The stop has to
    # be decided next to the player, a frame at a time: timeupdate comes a
    # few times a second, which would let the recording run on into the next
    # words, and a round trip to the server would be later still.
    #
    # Gives way to the reader at once: pausing, or moving the recording
    # somewhere else -- in either direction, by the strip, Quick Jump or the
    # player's own bar -- ends the watch rather than being undone by it, and
    # the recording goes on playing from where the reader put it. A move is
    # told by the player's own `seeking` event, which playing never raises;
    # comparing positions could not tell a jump forward past the end from the
    # recording simply reaching it. Playing does not take the keyboard focus
    # -- nothing here touches it.
    PLAY_RANGE_SCRIPT = """
        const video = %(element)s;
        if (!video) return;
        if (video._scribeStopWatch) video._scribeStopWatch();
        const start = %(start)s;
        const end = %(end)s;
        let frame = null;
        const finish = () => {
          if (frame !== null) cancelAnimationFrame(frame);
          frame = null;
          video.removeEventListener("seeking", leave);
          video.removeEventListener("play", leave);
          video._scribeStopWatch = null;
        };
        // What a next press of "Play with context" needs to know, kept on the
        // player (see RANGE_STATE_SCRIPT): this stretch is running, or it has
        // stopped and the reader has not touched the position since. Anything
        // of the reader's -- a pause, a move, playing on -- clears it.
        const leave = () => {
          video._scribeRange = null;
          finish();
        };
        // At its end, by the stop or by the recording running out first.
        const rest = () => {
          video._scribeRange = "stopped";
          if (frame !== null) cancelAnimationFrame(frame);
          frame = null;
          video.addEventListener("play", leave);
        };
        video._scribeStopWatch = finish;
        video._scribeRange = "playing";
        const watch = () => {
          if (video.ended) return rest();
          if (video.paused) return leave();
          if (video.currentTime >= end) {
            video.pause();
            return rest();
          }
          frame = requestAnimationFrame(watch);
        };
        const begin = () => {
          // Any move from here on is the reader's: this one has been made.
          video.addEventListener("seeking", leave);
          video.play();
          frame = requestAnimationFrame(watch);
        };
        if (Math.abs(video.currentTime - start) < 0.01) {
          begin();
        } else {
          video.addEventListener("seeked", begin, { once: true });
          video.currentTime = start;
        }
    """

    # Whether the last stretch played is still "the reader's current one":
    # "playing" while it runs, "stopped" once it has reached its end with
    # nothing of the reader's done to the position since, and null otherwise
    # (never played, or the reader paused, moved or played on).
    RANGE_STATE_SCRIPT = """
        (() => {
          const video = %(element)s;
          return (video && video._scribeRange) || null;
        })()
    """

    def _player_element(self) -> Optional[str]:
        """
        How the scripts above reach the video, or None with no player.
        """

        if not self._video_player:
            return None

        identifier = getattr(self._video_player, "id", None)

        if isinstance(identifier, int):
            return f"getHtmlElement({int(identifier)})"

        return 'document.querySelector("video")'

    def play_range(self, start: float, end: float) -> None:
        """
        Play from `start` to `end` once and stop, if a player is attached.
        """

        element = self._player_element()

        if element is None or end <= start:
            return

        ui.run_javascript(
            self.PLAY_RANGE_SCRIPT
            % {"element": element, "start": float(start), "end": float(end)}
        )
        self._set_play_pause_state(True)

    async def context_state(self) -> Optional[str]:
        """
        "playing", "stopped" or None -- see RANGE_STATE_SCRIPT.
        """

        element = self._player_element()

        if element is None:
            return None

        state = await ui.run_javascript(
            self.RANGE_STATE_SCRIPT % {"element": element}
        )

        return state if state in ("playing", "stopped") else None

    def set_video_player(self, player) -> None:
        """
        Set the video player for the editor, and keep self._play_pause
        in sync with the player's own play/pause state from here on.

        Without this, self._play_pause was only ever written by
        handle_key_event's Ctrl+Space branch below, so it reflected
        what Ctrl+Space last did, not what the player is actually
        doing. The moment a user reaches play/pause some other way --
        the native video controls being the obvious case -- the flag
        and the player disagree, and the next Ctrl+Space does the
        opposite of what the user expects (see F-40). Listening to the
        player's own "play"/"pause" events, the same way follow_video
        already listens to "timeupdate" elsewhere in this editor, makes
        the flag track reality regardless of who or what started or
        stopped playback.
        """

        self._video_player = player

        # Some tests pass a minimal player double that only implements
        # seek() -- it is not this editor's job to require more of it
        # than the feature under test actually needs, so the play/pause
        # sync below is skipped for a player that cannot report it.
        if hasattr(player, "on"):
            player.on("play", lambda: self._set_play_pause_state(True))
            player.on("pause", lambda: self._set_play_pause_state(False))

    def _set_play_pause_state(self, is_playing: bool) -> None:
        """
        Record whether the video is currently playing.

        Called both from the player's own "play"/"pause" events (set
        up in set_video_player) and optimistically from Ctrl+Space in
        handle_key_event, so a keyboard-only user sees no round-trip
        delay while a mouse user reaching the native controls directly
        still keeps the flag honest (see F-40).
        """

        self._play_pause = is_playing

    def parse_txt(self, data: dict) -> None:
        """
        Parse TXT content and populate captions list.

        Raw output from the worker arrives as many short diarisation segments
        in lower case, so it is merged into readable blocks and capitalised.
        Anything saved from the editor says so, and is taken exactly as it is:
        merging it again would undo the reader's splits, and capitalising it
        again would undo their corrections.
        """

        self.data_format = "txt"

        original_data = json.loads(data)
        raw_segments = original_data.get("segments")

        if not raw_segments:
            return

        if original_data.get("preserve_segments"):
            segments = [segment.copy() for segment in raw_segments]
        else:
            segments = self.tidy_segments(raw_segments)

        for index, segment in enumerate(segments):
            if not segment.get("text", "").strip():
                continue

            restored = SRTCaption(
                index,
                self.seconds_to_timestamp(segment.get("start", 0.0)),
                self.seconds_to_timestamp(segment.get("end", 0.0)),
                segment["text"],
                speaker=segment.get("speaker", ""),
            )

            # Which words the reader had changed, as the last save recorded
            # them. Absent from the worker's own output and from anything saved
            # before this was kept, and then nothing is marked.
            marks = segment.get("edited")

            if isinstance(marks, list):
                restored.edited_words = {
                    position for position in marks if isinstance(position, int)
                }

            # The same for the reader's highlights.
            highlights = segment.get("highlighted")

            if isinstance(highlights, list):
                restored.highlighted_words = {
                    position
                    for position in highlights
                    if isinstance(position, int) and not isinstance(position, bool)
                }

            # And the reader's comments.
            restored.comments = self.restore_comments(
                segment.get("comments"), segment["text"]
            )

            self.captions.append(restored)
            self.speakers.add(segment.get("speaker", ""))

        self.renumber_captions()
        self.loaded_words = [
            word for caption in self.captions for word in caption.text.split()
        ]

    def tidy_segments(self, raw_segments: list) -> list:
        """
        Turn the worker's diarisation segments into readable blocks.

        Neighbouring segments by one speaker are joined until the block is long
        enough and has reached the end of a sentence, and the text is
        capitalised -- the models emit it in lower case.
        """

        max_words = 50

        merged = []
        current = raw_segments[0].copy()

        for segment in raw_segments[1:]:
            past_limit = len(current["text"].split()) >= max_words

            if segment["speaker"] != current["speaker"]:
                merged.append(current)
                current = segment.copy()
            elif past_limit and current["text"].rstrip().endswith("."):
                merged.append(current)
                current = segment.copy()
            else:
                current["text"] += " " + segment["text"]
                current["end"] = segment["end"]
                current["duration"] = current["end"] - current["start"]

        merged.append(current)

        for segment in merged:
            text = segment.get("text", "")

            if text.strip():
                text = re.sub(
                    r"(\.\s+)([a-z])",
                    lambda match: match.group(1) + match.group(2).upper(),
                    text,
                )
                segment["text"] = text[0].upper() + text[1:]

        return merged

    def parse_srt(self, srt_content: str) -> None:
        """
        Parse SRT content and populate captions list.
        """

        self.data_format = "srt"

        caption_blocks = re.split(r"\n\s*\n", srt_content.strip())

        for block in caption_blocks:
            if not block.strip():
                continue

            lines = block.strip().split("\n")
            if len(lines) < 3:
                continue

            try:
                index = int(lines[0])
                timestamp_line = lines[1]

                lines[2:] = [line.lstrip() for line in lines[2:]]
                text = "\n".join(lines[2:])

                # Parse timestamp
                if " --> " in timestamp_line:
                    start_time, end_time = timestamp_line.split(" --> ")
                    caption = SRTCaption(
                        index, start_time.strip(), end_time.strip(), text
                    )
                    self.captions.append(caption)
            except (ValueError, IndexError):
                continue

        self.renumber_captions()

    def renumber_captions(self) -> None:
        """
        Renumber all captions sequentially.

        Refreshes the status line with them: this runs after parsing and
        after every structural edit, so it is the one place that always
        knows the count has just changed. Without it the line reported the
        editor as empty for the whole session -- the page registers its
        figures while building the toolbar, which is before the captions
        have been parsed at all, and nothing else redrew them until the
        first edit.
        """

        for i, caption in enumerate(self.captions, 1):
            caption.index = i

        self.update_status()

    def sort_captions(self) -> None:
        """
        Put the captions back into the order they play in, and renumber.

        Nothing else does: a caption's number is its position in the list,
        and the list is the order it was parsed in. Retiming one -- dragged
        on the strip, or typed into -- can move it past a neighbour, and
        without this the text editor went on showing it where it used to be,
        with numbering that no longer matched either the times beside it or
        the brackets on the strip.

        Stable, so two captions starting at the same instant keep the order
        they already had rather than swapping on every unrelated retime.
        """

        self.captions.sort(key=lambda caption: caption.get_start_seconds())
        self.renumber_captions()

    def format_time_display(self, timestamp: str) -> str:
        """
        Format timestamp for display.
        """

        return str(timestamp).replace(",", ".")

    # One keypress moves a caption's start or end by this much.
    NUDGE_MILLISECONDS = 100

    # Nudges of the same edge of the same caption this close together are
    # one undo step: holding the key, or tapping it a few times to find the
    # spot, is one adjustment to the reader and should be one to undo.
    NUDGE_UNDO_WINDOW = 1.5

    def nudge_caption_time(
        self, caption: SRTCaption, edge: str, direction: str
    ) -> bool:
        """
        Move a caption's start or end one step earlier or later.

        Only that edge moves -- the caption's other edge and the neighbours
        stay where they are, and overlap with a neighbour is left for the
        validation to report, as it is for a drag on the strip. An edge
        cannot cross the other one (it stops one step short of it), the start
        cannot go before the beginning of the recording nor the end past its
        last moment when that is known. A step that would go further than
        the limit goes as far as it can; when it cannot move at all the
        reader is told why.

        Returns whether anything moved.
        """

        if edge not in ("start", "end") or direction not in ("earlier", "later"):
            return False

        step = self.NUDGE_MILLISECONDS
        delta = -step if direction == "earlier" else step
        start = round(caption.get_start_seconds() * 1000)
        end = round(caption.get_end_seconds() * 1000)

        if edge == "start":
            floor, ceiling = 0, end - step
            current = start
        else:
            floor, ceiling = start + step, None
            if self.media_seconds is not None:
                ceiling = round(self.media_seconds * 1000)
            current = end

        target = current + delta
        target = max(floor, target) if delta < 0 else target

        if ceiling is not None and delta > 0:
            target = min(ceiling, target)

        # Already past the limit (a caption shorter than one step, say):
        # never pull it back towards it by moving the other way's limit.
        if (delta < 0 and target >= current) or (delta > 0 and target <= current):
            reason = {
                ("start", "earlier"): "The start is already at the beginning of the recording",
                ("start", "later"): "The start cannot move past the end of the caption",
                ("end", "earlier"): "The end cannot move before the start of the caption",
                ("end", "later"): "The end is already at the end of the recording",
            }[(edge, direction)]
            ui.notify(reason, type="warning", timeout=None, close_button="Close")
            return False

        # One undo step for a run of nudges of the same edge: the state
        # saved at the first is the one a single undo returns to. Anything
        # else saved in between (an edit, another caption) ends the run.
        #
        # "Anything else saved" is told by the state on top of the stack
        # being the one this run left there -- not by its depth, which
        # stops changing once the history is full.
        run = (id(caption), edge)
        stack = self.undo_redo_manager.undo_stack
        now = time.monotonic()
        last = getattr(self, "_nudge_run", None)

        if not (
            last is not None
            and last[0] == run
            and stack
            and last[1] is stack[-1]
            and now - last[2] <= self.NUDGE_UNDO_WINDOW
        ):
            self.save_state_for_undo()

        self._nudge_run = (run, stack[-1] if stack else None, now)

        stamp = self.seconds_to_timestamp(target / 1000)

        if edge == "start":
            caption.start_time = stamp
        else:
            caption.end_time = stamp

        # An earlier start can pass the previous caption's start; the list
        # follows the clock, as after any retime.
        self.sort_captions()
        self.mark_as_changed()

        return True

    def seconds_to_timestamp(self, seconds: float) -> str:
        """
        Convert seconds back to SRT timestamp format.
        """

        # Round to whole milliseconds first, then split. Rounding each field
        # on its own lets a carry strand a timestamp on 59 seconds or 60
        # minutes. Rounding rather than truncating matters because 2.4 is
        # held as 2.39999..., which would otherwise lose a millisecond off
        # most timestamps; the worker writes them the same way.
        total_milliseconds = max(0, int(round(seconds * 1000)))

        hours, remainder = divmod(total_milliseconds, 3_600_000)
        minutes, remainder = divmod(remainder, 60_000)
        secs, milliseconds = divmod(remainder, 1000)

        return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

    def split_time(
        self,
        caption: SRTCaption,
        first_part: str,
        second_part: str,
        at_cursor: bool = False,
    ) -> float:
        """
        Timestamp to cut a caption at, best source first:

        1. the silence between the last word of the first half and the first
           word of the second half, when per-word timings are available,
        2. the split point's position through the text, scaled over the
           caption's duration -- only for a caret-driven split, where the two
           halves are usually uneven,
        3. the middle of the caption, which is what an unaided split has
           always done.
        """

        start_seconds = caption.get_start_seconds()
        end_seconds = caption.get_end_seconds()
        duration = end_seconds - start_seconds

        if duration <= 0:
            return end_seconds

        words = self.caption_words(caption)
        offset = len(first_part.split())

        if words and 0 < offset < len(words):
            before = words[offset - 1]
            after = words[offset]

            # Both sides have to be placed in the recording for the gap between
            # them to mean anything. Without that, the fallbacks below decide.
            if self.word_is_timed(before) and self.word_is_timed(after):
                boundary = (before["e"] + after["s"]) / 2

                if start_seconds < boundary < end_seconds:
                    return boundary

        if at_cursor:
            first_length = len(first_part.strip())
            total_length = first_length + len(second_part.strip())

            if total_length > 0:
                proportional = start_seconds + duration * (first_length / total_length)

                if start_seconds < proportional < end_seconds:
                    return proportional

        return start_seconds + duration / 2

    @staticmethod
    def split_point(text: str) -> int:
        """
        Where to halve a caption that has no caret to break at.

        The nearest gap between words to the middle, looking both ways. It
        used to only look backwards and fall back to the bare middle when it
        found nothing, which cut straight through the first word of a caption
        that had no space before its midpoint -- "internationalization
        matters" came out as "internationali" and "zation matters".

        A caption of one long word has no gap to find, and there the middle is
        all there is; every real caption has one.
        """

        middle = len(text) // 2
        gaps = [index for index, character in enumerate(text) if character.isspace()]

        if not gaps:
            return middle

        # Ties go to the earlier gap, so the same text always breaks the same
        # way rather than depending on which side was searched first.
        return min(gaps, key=lambda index: (abs(index - middle), index))

    def split_caption(
        self,
        caption: SRTCaption,
        cursor_position: Optional[int] = None,
        text: Optional[str] = None,
    ) -> None:
        """
        Split a caption into two parts.

        Splits at ``cursor_position`` when given, and halfway through when it
        is not.

        A caret at the very edge of the block is refused rather than falling
        back to halving: the caret says exactly where the user wanted the
        break, and there is nothing on one side of it. Halving instead would
        cut a word they never asked to touch.
        """

        if not caption:
            return

        source = caption.text if text is None else text
        first_part = None
        second_part = None
        at_cursor = False

        if cursor_position is not None:
            # Clamped, because the offset comes from the browser.
            position = max(0, min(int(cursor_position), len(source)))
            head = source[:position].strip()
            tail = source[position:].strip()

            if not (head and tail):
                # Nothing to divide. Keep any uncommitted typing, but leave
                # the block whole.
                if text is not None and text != caption.text:
                    self.update_caption_text(caption, text)

                return

            first_part = head
            second_part = tail
            at_cursor = True

        # Save state before making changes
        self.save_state_for_undo()

        if text is not None and text != caption.text:
            # The text area holds edits that have not been committed yet;
            # splitting must not discard them, nor the marks they earned.
            self.carry_marks(caption, text)
            caption.text = text
            self.mark_as_changed()

        if first_part is None:
            text_lines = caption.text.split("\n")

            if len(text_lines) == 1:
                text = caption.text
                mid_point = self.split_point(text)

                first_part = text[:mid_point].strip()
                second_part = text[mid_point:].strip()
            else:
                # Split at middle line
                mid_line = len(text_lines) // 2
                first_part = "\n".join(text_lines[:mid_line])
                second_part = "\n".join(text_lines[mid_line:])

        # Calculate time split
        end_seconds = caption.get_end_seconds()
        mid_seconds = self.split_time(caption, first_part, second_part, at_cursor)

        # Marks follow their words across the break.
        kept, moved = self.split_edits(caption.edited_words, len(first_part.split()))
        kept_highlights, moved_highlights = self.split_edits(
            caption.highlighted_words, len(first_part.split())
        )
        kept_comments, moved_comments = self.split_comments(
            caption.comments, len(first_part.split())
        )

        # Update first caption
        caption.text = first_part
        caption.edited_words = kept
        caption.highlighted_words = kept_highlights
        caption.comments = kept_comments
        caption.end_time = self.seconds_to_timestamp(mid_seconds)

        # Create second caption
        new_caption = SRTCaption(
            caption.index + 1,
            self.seconds_to_timestamp(mid_seconds),
            self.seconds_to_timestamp(end_seconds),
            second_part,
            speaker=caption.speaker,
        )
        new_caption.edited_words = moved
        new_caption.highlighted_words = moved_highlights
        new_caption.comments = moved_comments

        # Insert new caption
        caption_index = self.captions.index(caption)
        self.captions.insert(caption_index + 1, new_caption)

        self.renumber_captions()
        self.update_words_per_minute()
        self.refresh_display(force_full_refresh=True)

    @staticmethod
    def split_off_first_word(text: str) -> tuple:
        """
        Split text into its first word and the remainder.

        Separators are preserved in the remainder, so a two-line subtitle
        keeps its line break instead of collapsing to one line.
        """

        parts = re.split(r"(\s+)", text.strip())

        if len(parts) < 3:
            return text.strip(), ""

        return parts[0], "".join(parts[2:]).strip()

    @staticmethod
    def split_off_last_word(text: str) -> tuple:
        """
        Split text into everything up to the last word, and the last word.
        """

        parts = re.split(r"(\s+)", text.strip())

        if len(parts) < 3:
            return "", text.strip()

        return "".join(parts[:-2]).strip(), parts[-1]

    def move_first_word_to_previous(self, caption: SRTCaption) -> Optional[str]:
        """
        Move the first word of a block to the end of the previous one.

        Both blocks are re-timed from the word data: the previous block now
        ends where the moved word ends, and this one starts where its new
        first word starts.

        When it is the only word, moving it would leave the block with nothing,
        so it is a merge with the previous block instead, as it is for
        move_text_before_cursor_to_previous. Returns "merged" when it merged, and
        nothing otherwise.
        """

        if not caption:
            return

        position = self.captions.index(caption)

        if position == 0:
            ui.notify(
                "No previous block to move the word to",
                type="warning",
                timeout=None,
                close_button="Close",
            )
            return

        moved_word, remaining = self.split_off_first_word(caption.text)

        if not remaining:
            self.merge_with_previous(caption)
            return "merged"

        # Resolve the timings before the text changes, since words are matched
        # to a block by its time range.
        aligned = self.aligned_words(caption)
        moved_timing = aligned[0] if aligned else None
        next_timing = aligned[1] if len(aligned) > 1 else None

        self.save_state_for_undo()

        previous = self.captions[position - 1]

        # A highlight on the word follows it across. Read before either text
        # changes, since both positions are counted against the old words.
        first_was_highlighted = 0 in caption.highlighted_words
        previous_count = len(previous.text.split())

        previous.text = f"{previous.text.rstrip()} {moved_word}"
        caption.text = remaining

        caption.highlighted_words = {
            index - 1 for index in caption.highlighted_words if index > 0
        }
        if first_was_highlighted:
            previous.highlighted_words.add(previous_count)

        # A comment stays on the word it was written about: one on the moved
        # word goes with it, and one on that word and others is on both sides
        # (a copy with the same text), as when a block is split.
        moved_comments, caption.comments = self.split_comments(caption.comments, 1)
        previous.comments = self.join_comments(
            previous.comments, moved_comments, previous_count
        )

        if self.word_is_timed(moved_timing) and self.word_is_timed(next_timing):
            previous.end_time = self.seconds_to_timestamp(moved_timing["e"])
            caption.start_time = self.seconds_to_timestamp(next_timing["s"])
        else:
            ui.notify(
                "Word moved, but the timings could not be updated",
                type="warning",
                timeout=None,
                close_button="Close",
            )

        self.finish_word_move()

    def move_last_word_to_next(self, caption: SRTCaption) -> Optional[str]:
        """
        Move the last word of a block to the start of the next one.

        Both blocks are re-timed from the word data: the next block now starts
        where the moved word starts, and this one ends where its new last word
        ends.

        When it is the only word, moving it would leave the block with nothing,
        so it is a merge with the next block instead, as it is for
        move_text_after_cursor_to_next. Returns "merged" when it merged, and
        nothing otherwise.
        """

        if not caption:
            return

        position = self.captions.index(caption)

        if position == len(self.captions) - 1:
            ui.notify(
                "No next block to move the word to",
                type="warning",
                timeout=None,
                close_button="Close",
            )
            return

        remaining, moved_word = self.split_off_last_word(caption.text)

        if not remaining:
            self.merge_with_next(caption)
            return "merged"

        aligned = self.aligned_words(caption)
        moved_timing = aligned[-1] if aligned else None
        previous_timing = aligned[-2] if len(aligned) > 1 else None

        self.save_state_for_undo()

        following = self.captions[position + 1]

        # See move_first_word_to_previous: the highlight goes with the word.
        last_index = len(caption.text.split()) - 1
        last_was_highlighted = last_index in caption.highlighted_words

        following.text = f"{moved_word} {following.text.lstrip()}"
        caption.text = remaining

        caption.highlighted_words.discard(last_index)
        following.highlighted_words = {
            index + 1 for index in following.highlighted_words
        }
        if last_was_highlighted:
            following.highlighted_words.add(0)

        # See move_first_word_to_previous: a comment stays on its word.
        caption.comments, moved_comments = self.split_comments(
            caption.comments, last_index
        )
        following.comments = self.join_comments(
            moved_comments, following.comments, 1
        )

        if self.word_is_timed(moved_timing) and self.word_is_timed(previous_timing):
            following.start_time = self.seconds_to_timestamp(moved_timing["s"])
            caption.end_time = self.seconds_to_timestamp(previous_timing["e"])
        else:
            ui.notify(
                "Word moved, but the timings could not be updated",
                type="warning",
                timeout=None,
                close_button="Close",
            )

        self.finish_word_move()

    @staticmethod
    def word_spans(text: str) -> list:
        """
        Where each whitespace-separated word of the text starts and ends, as
        (start, end) character offsets -- the words as the alignment and the
        marks count them.
        """

        return [match.span() for match in re.finditer(r"\S+", text)]

    def move_text_before_cursor_to_previous(
        self, caption: SRTCaption, offset: int
    ) -> str:
        """
        Move everything before the cursor to the end of the previous block.

        The word the cursor is in goes too: the move divides the text between
        words, never through one. Both blocks are re-timed from the word data,
        as when one word is moved (move_first_word_to_previous): the previous
        block now ends where the last moved word ends, and this one starts
        where its new first word starts.

        When that would leave this block with nothing, it is a merge with the
        previous one instead. Returns "moved", "merged", or "" when there was
        nothing to do.
        """

        if not caption:
            return ""

        position = self.captions.index(caption)

        if position == 0:
            ui.notify(
                "No previous block to move the text to",
                type="warning",
                timeout=None,
                close_button="Close",
            )
            return ""

        spans = self.word_spans(caption.text)
        offset = max(0, min(int(offset), len(caption.text)))

        # Every word that starts before the cursor: the ones wholly before it,
        # and the one it is in.
        count = sum(1 for start, _ in spans if start < offset)

        if count == 0:
            ui.notify(
                "There is no text before the cursor to move",
                type="warning",
                timeout=None,
                close_button="Close",
            )
            return ""

        if count == len(spans):
            # All of it: nothing would be left. The same as joining the block
            # to the previous one, so that is what happens (and what saves the
            # undo state).
            self.merge_with_previous(caption)
            return "merged"

        moved_text = caption.text[: spans[count - 1][1]].strip()
        remaining = caption.text[spans[count][0]:].strip()

        # Timings are looked up before the text changes, since words are
        # matched to a block by its time range.
        aligned = self.aligned_words(caption)
        last_moved = aligned[count - 1] if len(aligned) >= count else None
        first_left = aligned[count] if len(aligned) > count else None

        self.save_state_for_undo()

        previous = self.captions[position - 1]
        previous_text = previous.text.rstrip()

        # The marks of edited words are word positions, so they follow their
        # words across.
        carried, kept = self.split_edits(caption.edited_words, count)
        previous.edited_words = self.joined_edits(
            previous.edited_words, carried, len(previous_text.split())
        )
        caption.edited_words = kept

        # So are a highlight and a comment: both are on words, counted from
        # the first word of the block, and so go where their words go. A
        # comment across the cursor is on both sides, as when a block is split.
        carried, kept = self.split_edits(caption.highlighted_words, count)
        previous.highlighted_words = self.joined_edits(
            previous.highlighted_words, carried, len(previous_text.split())
        )
        caption.highlighted_words = kept

        carried, kept = self.split_comments(caption.comments, count)
        previous.comments = self.join_comments(
            previous.comments, carried, len(previous_text.split())
        )
        caption.comments = kept

        previous.text = " ".join(part for part in (previous_text, moved_text) if part)
        caption.text = remaining

        if self.word_is_timed(last_moved) and self.word_is_timed(first_left):
            previous.end_time = self.seconds_to_timestamp(last_moved["e"])
            caption.start_time = self.seconds_to_timestamp(first_left["s"])
        else:
            ui.notify(
                "Text moved, but the timings could not be updated",
                type="warning",
                timeout=None,
                close_button="Close",
            )

        self.finish_word_move()

        return "moved"

    def move_text_after_cursor_to_next(
        self, caption: SRTCaption, offset: int
    ) -> str:
        """
        Move everything after the cursor to the start of the next block.

        The word the cursor is in goes too, as in
        move_text_before_cursor_to_previous. Both blocks are re-timed from the
        word data: the next block now starts where the first moved word
        starts, and this one ends where its new last word ends.

        When that would leave this block with nothing, it is a merge with the
        next one instead. Returns "moved", "merged", or "" when there was
        nothing to do.
        """

        if not caption:
            return ""

        position = self.captions.index(caption)

        if position == len(self.captions) - 1:
            ui.notify(
                "No next block to move the text to",
                type="warning",
                timeout=None,
                close_button="Close",
            )
            return ""

        spans = self.word_spans(caption.text)
        offset = max(0, min(int(offset), len(caption.text)))

        # The first word that ends after the cursor: the one it is in, or the
        # first one wholly after it.
        first = next(
            (index for index, (_, end) in enumerate(spans) if end > offset),
            len(spans),
        )

        if first == len(spans):
            ui.notify(
                "There is no text after the cursor to move",
                type="warning",
                timeout=None,
                close_button="Close",
            )
            return ""

        if first == 0:
            self.merge_with_next(caption)
            return "merged"

        remaining = caption.text[: spans[first - 1][1]].strip()
        moved_text = caption.text[spans[first][0]:].strip()

        aligned = self.aligned_words(caption)
        first_moved = aligned[first] if len(aligned) > first else None
        last_left = aligned[first - 1] if len(aligned) >= first else None

        self.save_state_for_undo()

        following = self.captions[position + 1]
        kept, carried = self.split_edits(caption.edited_words, first)
        following.edited_words = self.joined_edits(
            carried, following.edited_words, len(moved_text.split())
        )
        caption.edited_words = kept

        # And the highlights and comments, as in move_text_before_cursor_to_previous.
        kept, carried = self.split_edits(caption.highlighted_words, first)
        following.highlighted_words = self.joined_edits(
            carried, following.highlighted_words, len(moved_text.split())
        )
        caption.highlighted_words = kept

        kept, carried = self.split_comments(caption.comments, first)
        following.comments = self.join_comments(
            carried, following.comments, len(moved_text.split())
        )
        caption.comments = kept

        following.text = " ".join(
            part for part in (moved_text, following.text.lstrip()) if part
        )
        caption.text = remaining

        if self.word_is_timed(first_moved) and self.word_is_timed(last_left):
            following.start_time = self.seconds_to_timestamp(first_moved["s"])
            caption.end_time = self.seconds_to_timestamp(last_left["e"])
        else:
            ui.notify(
                "Text moved, but the timings could not be updated",
                type="warning",
                timeout=None,
                close_button="Close",
            )

        self.finish_word_move()

        return "moved"

    def finish_word_move(self) -> None:
        """
        Shared bookkeeping after a word has moved between blocks.
        """

        self.mark_as_changed()
        self.update_words_per_minute()
        self.refresh_display(force_full_refresh=True)

    def toggle_highlight(self, selections: list) -> str:
        """
        Highlight the words a selection touches, or take the highlight off.

        `selections` is a list of (caption, start, end) with the offsets in the
        caption's text, one entry per caption the selection reaches into. A
        selection that reaches across blocks is one gesture and one undo step.

        One key does both, so which it is depends on what is there: when every
        word taken is already highlighted the highlight comes off, otherwise
        everything taken gets one. A mixed selection therefore becomes fully
        highlighted first -- the reader can press again to clear it.

        Returns "added", "removed", "shown" (hidden highlights were only
        shown again), or "" when nothing was selected (a notice says so).

        Transcriptions only, for now. A set of subtitles is saved as plain
        SRT, which has nowhere to keep a highlight, so it gets none: nothing
        in the editor asks for one there, and this refuses if something does.
        """

        if self.data_format == "srt":
            return ""

        touched = []

        for caption, start, end in selections:
            positions = self.words_in_selection(caption.text, start, end)

            if positions:
                touched.append((caption, positions))

        if not touched:
            ui.notify(
                "Select the words to highlight first",
                type="warning",
                timeout=None,
                close_button="Close",
            )
            return ""

        already = [
            position in caption.highlighted_words
            for caption, positions in touched
            for position in positions
        ]

        # Hidden highlights are not something the key may take off: what
        # cannot be seen should not be deleted. The command turns the display
        # on instead, adds a highlight to any word taken that lacks one, and
        # says what happened -- a second press, with them showing, is the one
        # that removes.
        if not self.show_highlights:
            return self.reveal_highlights(touched, already)

        remove = all(already)

        self.save_state_for_undo()

        for caption, positions in touched:
            if remove:
                caption.highlighted_words.difference_update(positions)
            else:
                caption.highlighted_words.update(positions)

        # Kept with the transcription's own data, so it is a change to save.
        self.mark_as_changed()

        return "removed" if remove else "added"

    def reveal_highlights(self, touched: list, already: list) -> str:
        """
        The highlight command while highlights are hidden.

        Never removes anything. Words taken that have none get one; if they
        all have one already, nothing changes and the notice says why nothing
        seems to have happened. Returns "added" or "shown".
        """

        if all(already):
            message = (
                "Highlights were hidden and are shown again. "
                "Press again to remove this highlight."
            )
            result = "shown"
        else:
            self.save_state_for_undo()

            for caption, positions in touched:
                caption.highlighted_words.update(positions)

            self.mark_as_changed()

            message = (
                "Highlight added. Highlights were hidden and are shown again."
                if not any(already)
                else "Highlights were hidden and are shown again, and the "
                "words without one were highlighted."
            )
            result = "added"

        self.set_show_highlights(True)

        # A toast is announced as it appears (Quasar gives it role=alert), so
        # this is what tells a screen reader user why the key did what it did.
        # It stays until closed, like the other notices (WCAG 2.2.1).
        ui.notify(message, type="info", timeout=None, close_button="Close")

        if self.on_highlights_shown is not None:
            self.on_highlights_shown()

        return result

    def add_caption_after(self, caption: SRTCaption) -> None:
        """
        Add a new caption after the selected one.
        """

        if not caption:
            return

        # Save state before making changes
        self.save_state_for_undo()

        # Calculate new caption timing
        start_seconds = caption.get_end_seconds()

        # Find next caption or add 3 seconds if it's the last one
        caption_index = self.captions.index(caption)
        if caption_index < len(self.captions) - 1:
            next_caption = self.captions[caption_index + 1]
            end_seconds = next_caption.get_start_seconds()
        else:
            end_seconds = start_seconds + 3.0

        # Create new caption
        new_caption = SRTCaption(
            caption.index + 1,
            self.seconds_to_timestamp(start_seconds),
            self.seconds_to_timestamp(end_seconds),
            "New caption text",
            speaker=caption.speaker,
        )

        # Insert new caption
        self.captions.insert(caption_index + 1, new_caption)

        self.renumber_captions()
        self.refresh_display(force_full_refresh=True)
        self.update_words_per_minute()

    def remove_caption(self, caption: SRTCaption) -> None:
        """
        Remove a caption.
        """

        if not caption:
            return

        if len(self.captions) > 1:  # Don't remove if it's the only caption
            # Save state before making changes
            self.save_state_for_undo()

            self.captions.remove(caption)
            self.renumber_captions()
            self.refresh_display(force_full_refresh=True)
        else:
            ui.notify(
                "Cannot remove the only remaining caption",
                type="warning",
                timeout=None,
                close_button="Close",
            )

        self.update_words_per_minute()

    def select_caption(self, caption: SRTCaption, seek: Optional[bool] = True) -> None:
        """
        Mark a caption as the current one -- what search and autoscroll use
        to say which caption the reader's attention should move to. Every
        caption's text is editable regardless, so this no longer opens or
        closes anything; it seeks the video and asks the editor in use (see
        on_select) to bring the caption into view.
        """

        old_selected = self.selected_caption

        if self.selected_caption:
            self.selected_caption.is_selected = False

        if self.selected_caption == caption:
            self.selected_caption = None
        else:
            caption.is_selected = True
            self.selected_caption = caption

            if self._video_player and seek:
                self._video_player.seek(caption.get_start_seconds())

        # Only update the captions that changed state
        indices_to_update = set()
        if old_selected:
            indices_to_update.add(old_selected.index)
        if caption:
            indices_to_update.add(caption.index)
        self.refresh_display(specific_indices=indices_to_update)

        if self.selected_caption and self.on_select:
            self.on_select(self.selected_caption)

    def update_caption_text(
        self, caption: SRTCaption, new_text: str, force: Optional[bool] = False
    ) -> None:
        """
        Update caption text.
        """

        # Only save state if text actually changed
        if caption.text != new_text or force:
            self.save_state_for_undo()
            # Worked out before the text is replaced, while there is still
            # something to compare it against.
            self.carry_marks(caption, new_text)
            caption.text = new_text
            # Editing a word can take it off the count, or put one on it.
            self.update_flagged_count()

    def delete_range(
        self,
        first: SRTCaption,
        last: SRTCaption,
        start_offset: int,
        end_offset: int,
        text: str = "",
    ) -> Optional[int]:
        """
        Delete a selection that reaches across two or more captions, putting
        ``text`` (a typed character, a paste, or nothing at all) where it was.

        The browser cannot be left to do this itself. Two captions are
        separate elements with the gutter's timings and numbers between them,
        and a native delete across that boundary takes those elements with the
        text -- the page comes apart rather than the captions being edited.
        So the whole gesture is one edit here: the first caption keeps what
        lies before the selection, the last keeps what lies after, the two
        become one caption spanning both timings, and every caption between
        them goes.

        Returns the seam's character offset in the surviving caption, for the
        caret to be put back at, or None when the range is not one this can
        act on.
        """

        if first is None or last is None or first is last:
            return None

        start = self.captions.index(first)
        end = self.captions.index(last)

        if end <= start:
            return None

        # Offsets come from the browser, so they are clamped rather than
        # trusted.
        head = first.text[: max(0, min(int(start_offset), len(first.text)))]
        tail = last.text[max(0, min(int(end_offset), len(last.text))) :]
        merged = head + text + tail

        self.save_state_for_undo()

        # The marks of every caption the selection touched, as if their texts
        # had already been joined -- then retagged against what is left of
        # them. Both halves that survive keep their marks; whatever the
        # reader typed or pasted in earns marks of its own, which is what
        # retag_edits does with words a change brought in.
        old_text = first.text
        old_marks = set(first.edited_words)
        old_highlights = set(first.highlighted_words)
        old_comments = [comment.copy() for comment in first.comments]

        for caption in self.captions[start + 1 : end + 1]:
            old_marks = self.joined_edits(
                old_marks, caption.edited_words, len(old_text.split())
            )
            old_highlights = self.joined_edits(
                old_highlights, caption.highlighted_words, len(old_text.split())
            )
            old_comments = self.join_comments(
                old_comments, caption.comments, len(old_text.split())
            )
            old_text = "\n".join(part for part in (old_text, caption.text) if part)

        first.edited_words = self.retag_edits(old_text, merged, old_marks)
        first.highlighted_words = self.carry_highlights(
            old_text, merged, old_highlights
        )
        first.comments = self.carry_comments(old_text, merged, old_comments)
        first.text = merged
        first.end_time = last.end_time

        del self.captions[start + 1 : end + 1]

        self.renumber_captions()
        self.update_flagged_count()
        self.update_words_per_minute()
        self.refresh_display(force_full_refresh=True)

        return len(head + text)

    def merge_with_next(self, caption: SRTCaption) -> None:
        """
        Merge the current caption with the next one.
        Update the current cation with the text and end_time from
        the next caption and remove the next caption.
        """

        if not caption:
            return

        caption_index = self.captions.index(caption)
        if caption_index == len(self.captions) - 1:
            ui.notify(
                "No next caption to merge with",
                type="warning",
                timeout=None,
                close_button="Close",
            )
            return

        # Save state before making changes
        self.save_state_for_undo()

        next_caption = self.captions[caption_index + 1]

        # Merge text and update end time
        caption.edited_words = self.joined_edits(
            caption.edited_words,
            next_caption.edited_words,
            len(caption.text.split()),
        )
        caption.highlighted_words = self.joined_edits(
            caption.highlighted_words,
            next_caption.highlighted_words,
            len(caption.text.split()),
        )
        caption.comments = self.join_comments(
            caption.comments, next_caption.comments, len(caption.text.split())
        )
        # Only actually joined with a newline when both sides have text --
        # an empty caption (freshly added, then merged straight back away
        # with Backspace) has nothing to separate from the other, and a
        # bare "\n" would show up as a spurious blank line the reader never
        # typed.
        caption.text = "\n".join(
            text for text in (caption.text, next_caption.text) if text
        )
        caption.end_time = next_caption.end_time

        # Remove next caption
        self.captions.remove(next_caption)

        self.renumber_captions()
        self.update_words_per_minute()
        self.refresh_display(force_full_refresh=True)

    def merge_with_previous(self, caption: SRTCaption) -> None:
        """
        Merge the current caption with the previous one.
        Update the current cation with the text and end_time from
        the previous caption and remove the previous caption.
        """

        if not caption:
            return

        caption_index = self.captions.index(caption)
        if caption_index == 0:
            ui.notify(
                "No previous caption to merge with",
                type="warning",
                timeout=None,
                close_button="Close",
            )
            return

        # Save state before making changes
        self.save_state_for_undo()

        previous_caption = self.captions[caption_index - 1]

        # Merge text and update end time
        previous_caption.edited_words = self.joined_edits(
            previous_caption.edited_words,
            caption.edited_words,
            len(previous_caption.text.split()),
        )
        previous_caption.highlighted_words = self.joined_edits(
            previous_caption.highlighted_words,
            caption.highlighted_words,
            len(previous_caption.text.split()),
        )
        previous_caption.comments = self.join_comments(
            previous_caption.comments,
            caption.comments,
            len(previous_caption.text.split()),
        )
        # See the equivalent join in merge_with_next for why this is not
        # always a bare "\n" join.
        previous_caption.text = "\n".join(
            text for text in (previous_caption.text, caption.text) if text
        )
        previous_caption.end_time = caption.end_time

        # Remove current caption
        self.captions.remove(caption)

        self.renumber_captions()
        self.update_words_per_minute()
        self.refresh_display(force_full_refresh=True)
