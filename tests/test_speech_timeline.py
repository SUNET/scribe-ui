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
The speech strip under the video: where someone is talking, worked out from
the word timings rather than from the audio.
"""

import pathlib
import shutil
import subprocess

import pytest

from utils.caption import SRTCaption
from utils.srt import SRTEditor


def editor(*words, captions=()) -> SRTEditor:
    editor = SRTEditor("job-uuid", "srt", "file.srt")
    editor.data_format = "srt"
    editor.captions = list(captions)
    editor.load_words({"version": 1, "words": list(words)})

    return editor


def word(text, start, end):
    return {"t": text, "s": start, "e": end}


class TestSpeechRuns:
    """
    One run per stretch of speech, not one per word: the space between two
    words in a sentence is not a silence anyone means, and drawing every one
    of them turns a paragraph into a picket fence.
    """

    def test_words_close_together_are_one_run(self):
        runs = editor(
            word("Hej", 0.0, 0.4),
            word("på", 0.5, 0.8),
            word("dig", 0.9, 1.4),
        ).speech_runs()

        assert runs == [[0.0, 1.4]]

    def test_a_real_pause_breaks_the_run(self):
        runs = editor(
            word("Hej", 0.0, 0.4),
            word("igen", 3.0, 3.6),
        ).speech_runs()

        assert runs == [[0.0, 0.4], [3.0, 3.6]]

    def test_the_gap_is_the_caller_s_to_choose(self):
        words = (word("Hej", 0.0, 0.4), word("igen", 1.0, 1.6))

        assert len(editor(*words).speech_runs(gap=0.3) ) == 2
        assert len(editor(*words).speech_runs(gap=1.0)) == 1

    def test_a_word_with_no_timing_is_skipped(self):
        """
        Transcribed but not placed: there is nothing to say about when it
        was said, and inventing a position would put speech where there is
        none.
        """

        runs = editor(
            word("Hej", 0.0, 0.4),
            {"t": "tyst"},
            word("igen", 3.0, 3.6),
        ).speech_runs()

        assert runs == [[0.0, 0.4], [3.0, 3.6]]

    def test_no_words_means_no_runs(self):
        assert editor().speech_runs() == []


class TestSpeechDuration:
    """
    How far the strip runs. The captions can be stretched past the last
    thing said, and their own ends have to stay on it.
    """

    def test_the_last_word_when_it_is_last(self):
        assert editor(word("Hej", 0.0, 4.5)).speech_duration() == 4.5

    def test_the_last_caption_when_it_runs_on(self):
        subtitles = editor(
            word("Hej", 0.0, 4.5),
            captions=[SRTCaption(1, "00:00:00,000", "00:00:09,000", "Hej")],
        )

        assert subtitles.speech_duration() == 9.0

    def test_nothing_at_all_is_zero(self):
        assert editor().speech_duration() == 0.0


class TestTheComponent:
    """
    What the browser is told, and what it works out for itself.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_the_playhead_is_not_pushed_from_the_server(self):
        """
        timeupdate fires several times a second; a round trip per tick to
        move a line two pixels is not worth taking, so the component reads
        the player itself.
        """

        source = self.source()
        props = source[source.index("props: {"):]
        props = props[: props.index("},\n  emits:")]

        assert "document.querySelector(\"video\")" in source
        assert "position" not in props, "the playhead is read, not received"

    def test_it_follows_every_frame_while_playing(self):
        """
        timeupdate alone is visibly steppy for a line travelling across a
        strip this wide.
        """

        source = self.source()

        assert "requestAnimationFrame" in source
        assert "cancelAnimationFrame" in source

    def test_clicking_it_seeks(self):
        source = self.source()

        assert "this.video.currentTime =" in source

    def test_it_redraws_when_the_strip_is_resized(self):
        """
        The splitter can change its width at any time, and a canvas drawn at
        the wrong size is stretched rather than re-laid-out.
        """

        assert "ResizeObserver" in self.source()

    def test_it_draws_at_the_display_s_pixel_density(self):
        assert "devicePixelRatio" in self.source()

    def test_the_colours_come_from_the_stylesheet(self):
        """
        A canvas cannot read a stylesheet, so the component asks for the
        custom properties by name -- which is also what lets dark mode
        change them without the component knowing.
        """

        source = self.source()

        for name in (
            "--timeline-ground",
            "--timeline-speech",
            "--timeline-caption",
            "--timeline-playhead",
        ):
            assert name in source

    def test_the_stylesheet_states_them(self):
        from utils.styles import theme_styles

        for name in (
            "--timeline-ground",
            "--timeline-speech",
            "--timeline-caption",
            "--timeline-playhead",
        ):
            assert f"{name}:" in theme_styles


class TestItExplainsItself:
    """
    The strip draws four things and names none of them: bars, gaps, ticks
    and a playhead. A canvas has no elements to hang a tooltip on, so the
    component says what they mean itself.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_there_is_a_key_for_every_thing_it_draws(self):
        source = self.source()

        for label in ("Speech", "Silence", "Caption", "Playhead"):
            assert label in source

    def test_the_swatches_are_stated_in_the_stylesheet(self):
        from utils.styles import theme_styles

        for swatch in (
            "speech-timeline-swatch-speech",
            "speech-timeline-swatch-silence",
            "speech-timeline-swatch-caption",
            "speech-timeline-swatch-playhead",
        ):
            assert f".{swatch}" in theme_styles

    def test_pointing_at_it_says_what_is_there(self):
        """
        The time, whether anyone is talking there, and which caption covers
        it -- worked out from the same runs and boundaries it draws.
        """

        source = self.source()
        body = source[source.index("onMove(event) {"):]
        body = body[: body.index("\n    onLeave()")]

        assert "speech" in body and "silence" in body
        assert "caption #" in body
        # To a tenth: at twenty seconds across the strip a whole second
        # covers around fifty pixels, and the readout said the same thing
        # across all of them.
        assert "this.moment(seconds)" in body

    def test_the_moment_is_reported_to_a_tenth(self):
        source = self.source()
        body = source[source.index("moment(seconds) {"):]
        body = body[: body.index("\n    },")]

        assert "toFixed(1)" in body

    def test_the_readout_never_takes_a_click(self):
        """
        It sits over the strip the reader is trying to click.
        """

        from utils.styles import theme_styles

        rule = theme_styles[theme_styles.index(".speech-timeline-readout {"):]
        rule = rule[: rule.index("}")]

        assert "pointer-events: none" in rule

    def test_leaving_it_clears_the_readout(self):
        source = self.source()

        assert '@mouseleave="onLeave"' in source


class TestZoom:
    """
    Twenty seconds across the strip to start with, a minute docked. An hour
    across a pane this wide is roughly a minute per pixel, where no caption
    edge can be seen let alone aimed at, so that is where it starts and where
    "Reset zoom" brings it back. Zooming (SUNET/scribe-ui#134) is a step the
    reader takes -- a factor of that window, in doublings -- never something
    that changes underfoot.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_the_window_is_twenty_seconds(self):
        """
        Within the 10-30s SUNET/scribe-ui#126 asks for.
        """

        assert "const WINDOW = 20;" in self.source()

    def test_docked_it_holds_a_minute(self):
        """
        Three times as wide along the foot of the page, so three times the
        window at much the same seconds per pixel -- which is what actually
        decides whether an edge can be seen and aimed at.
        """

        assert "const DOCKED_WINDOW = 60;" in self.source()

    def test_it_zooms_in_doublings_between_a_quarter_and_four_times(self):
        source = self.source()

        assert "const ZOOM_MIN = 0.25;" in source
        assert "const ZOOM_MAX = 4;" in source
        assert "const ZOOM_STEP = 2;" in source

    def test_the_zoom_is_a_factor_of_the_window_of_the_mode(self):
        """
        So that "Reset zoom" is the window the strip started with, docked or
        not, and docking again does not need to know about the zoom at all.
        """

        source = self.source()
        body = source[source.index("visible() {"):]
        body = body[: body.index("\n    },")]

        assert "(this.docked ? DOCKED_WINDOW : WINDOW) / this.zoom" in body

    def test_zooming_changes_only_the_drawing(self):
        """
        Not a caption, not the playhead, not what the player is doing.
        """

        source = self.source()
        body = source[source.index("zoomTo(zoom) {"):]
        body = body[: body.index("\n    },")]

        assert "this.draw();" in body
        assert "currentTime" not in body
        assert "$emit" not in body
        assert "this.position" not in body
        assert "this.captions" not in body

    def test_zooming_out_is_refused_once_everything_is_on_the_strip(self):
        source = self.source()
        body = source[source.index("canZoomOut() {"):]
        body = body[: body.index("\n    },")]

        assert "this.zoom > ZOOM_MIN" in body
        assert "this.visible() < this.span()" in body

    def test_reset_goes_back_to_the_default(self):
        source = self.source()
        body = source[source.index("zoomReset() {"):]
        body = body[: body.index("\n    },")]

        assert "this.zoomTo(1);" in body

    def test_it_is_not_remembered_between_visits(self):
        """
        It is a way of looking at one recording, not a preference like the
        dock: nothing is sent to the server about it.
        """

        source = self.source()

        assert '"zoom"' not in source.split("emits:")[1].split("\n")[0]

    def test_it_says_what_it_did(self):
        """
        The buttons are icons: what a press did is told to the status region.
        """

        source = self.source()
        body = source[source.index("zoomTo(zoom) {"):]
        body = body[: body.index("\n    },")]

        assert "this.note =" in body

    def test_a_short_recording_shows_all_of_itself(self):
        source = self.source()
        body = source[source.index("visible() {"):]
        body = body[: body.index("\n    },")]

        assert "Math.min(window, this.span())" in body
        assert "this.docked ? DOCKED_WINDOW : WINDOW" in body

    def test_the_playhead_stays_in_the_centre(self):
        """
        The recording scrolls behind a fixed playhead, deliberately without
        clamping at the ends -- clamping slides the playhead off centre
        exactly where the reader works most, on the first and last captions.
        What lies outside the recording is shaded instead.
        """

        source = self.source()
        body = source[source.index("viewStart() {"):]
        body = body[: body.index("\n    },")]

        assert body.count("return") == 1
        assert "this.position - this.visible() / 2" in body
        assert "Math.max(0" not in body, "not clamped"
        assert "--timeline-void" in source


class TestDraggingACaption:
    """
    A caption can be dragged on the strip: by an edge to move that edge, by
    the middle to move the whole cue.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_an_edge_is_taken_before_the_body(self):
        source = self.source()
        body = source[source.index("captionAt(seconds) {"):]
        body = body[: body.index("\n    },")]

        assert body.index("if (closest) return closest;") < body.index('edge: "body"')

    def test_the_nearest_edge_wins_not_the_first_caption(self):
        """
        Two cues close together both answer to a point between them. Taking
        whichever came first in the list meant reaching for one caption's
        end and getting the next one's start -- and a caption shorter than
        the grip could only ever be taken by its start.
        """

        source = self.source()
        body = source[source.index("captionAt(seconds) {"):]
        body = body[: body.index("\n    },")]

        assert "let distance = grip;" in body
        assert "if (away > distance) continue;" in body

    def test_a_tie_is_broken_by_which_side_the_pointer_is_on(self):
        """
        Where one cue ends at exactly the instant the next begins, the two
        edges are the same instant: approaching from the left takes the
        first cue's end, from the right the second cue's start. Any fixed
        preference makes one of the two unreachable.
        """

        source = self.source()
        body = source[source.index("captionAt(seconds) {"):]
        body = body[: body.index("\n    },")]

        assert (
            'edge === "end" ? seconds <= caption.end : seconds >= caption.start'
            in body
        )
        assert "away < distance || (towards && !facing)" in body

    def test_the_readout_says_which_edge(self):
        """
        So the reader can see what a drag would take hold of before taking
        it.
        """

        source = self.source()

        assert "`caption #${found.caption.id} ${found.edge}`" in source

    def test_an_edge_never_crosses_its_own_other_end(self):
        """
        A caption that ends before it starts is refused by the server, so it
        is not offered here either.
        """

        source = self.source()
        body = source[source.index("onDragMove(event) {"):]
        body = body[: body.index("\n    },")]

        assert "end - 0.05" in body
        assert "start + 0.05" in body

    def test_it_snaps_to_the_neighbouring_captions_first(self):
        """
        Two cues meeting exactly is something a reader means. A cue landing
        a hundredth of a second from its neighbour -- a gap no viewer can
        perceive, but a gap in the file -- never is. So caption edges are
        tried first, and from further away than anything else.
        """

        source = self.source()
        body = source[source.index("snap(seconds, movingId) {"):]
        body = body[: body.index("\n    },")]

        assert body.index("CAPTION_SNAP") < body.index("SNAP / perSecond")
        assert "caption.id !== movingId" in body, "never to its own edges"

    def test_a_caption_reaches_further_than_speech(self):
        source = self.source()
        caption_reach = int(
            source[source.index("const CAPTION_SNAP = "):].split("=")[1].split(";")[0]
        )
        speech_reach = int(
            source[source.index("const SNAP = "):].split("=")[1].split(";")[0]
        )

        assert caption_reach > speech_reach

    def test_it_still_snaps_to_speech_when_no_caption_is_near(self):
        """
        Where a cut belongs when it is not against another cue.
        """

        source = self.source()
        body = source[source.index("snap(seconds, movingId) {"):]
        body = body[: body.index("\n    },")]

        assert "this.runs.flat()" in body

    def test_it_lands_where_the_pointer_is_when_nothing_is_near(self):
        source = self.source()
        body = source[source.index("snap(seconds, movingId) {"):]
        body = body[: body.index("\n    },")]

        assert "speechEdge === null ? seconds : speechEdge" in body

    def test_every_drag_says_which_caption_is_moving(self):
        """
        Or a caption would snap to the edge it is being dragged away from.
        """

        source = self.source()
        moves = source[source.index("onDragMove(event) {"):]
        moves = moves[: moves.index("\n    },")]

        assert moves.count("this.snap(") == 3
        assert moves.count("this.drag.id)") == 3

    def test_both_ends_travel_in_one_event(self):
        """
        One retime, so one undo step: dragging a caption across is a single
        gesture and putting it back must be a single press.
        """

        source = self.source()

        assert 'this.$emit("retimespan", {' in source
        assert "start: preview.start" in source
        assert "end: preview.end" in source

    def test_a_drag_does_not_seek(self):
        """
        A click event follows the mouseup that ended a drag, and seeking to
        wherever the drag finished is never what was meant.
        """

        source = self.source()
        body = source[source.index("onClick(event) {"):]
        body = body[: body.index("\n    },")]

        assert "if (this.dragged)" in body
        assert body.index("this.dragged") < body.index("currentTime")

    def test_the_drag_continues_off_the_strip(self):
        source = self.source()

        assert 'window.addEventListener("mousemove", this.onDragMove)' in source
        assert 'window.addEventListener("mouseup", this.onUp)' in source
        assert 'window.removeEventListener("mouseup", this.onUp)' in source

    def test_the_caption_is_drawn_where_it_would_land(self):
        source = self.source()

        assert "dragging && dragging.id === caption.id ? dragging : caption" in source


class TestThreeStates:
    """
    The caption being edited, the caption under the pointer and the caption
    being played are three different things. They are often the same
    caption, and must not be treated as one: hovering a caption on the strip
    cannot take the text editor's focus off another.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_the_current_caption_comes_from_the_server(self):
        """
        Which caption is being edited is known where the editing happens.
        The strip is a second view of the captions, not the owner of them.
        """

        source = self.source()

        assert "currentId: { type: Number, default: -1 }" in source
        assert "set_current" in pathlib.Path("utils/speech_timeline.py").read_text()

    def test_the_playing_caption_is_worked_out_locally(self):
        """
        It follows from the playhead, which the component already has --
        pushing it from the server would be a round trip several times a
        second.
        """

        source = self.source()

        assert "playingId() {" in source
        assert "this.position >= caption.start" in source

    def test_hovering_is_its_own_state(self):
        source = self.source()

        assert "hovered: -1," in source
        assert "this.hovered = found ? found.caption.id : -1;" in source

    def test_leaving_the_strip_clears_only_the_hover(self):
        source = self.source()
        body = source[source.index("onLeave() {"):]
        body = body[: body.index("\n    },")]

        assert "this.hovered = -1;" in body
        assert "currentId" not in body

    def test_the_three_are_drawn_differently(self):
        from utils.styles import theme_styles

        for token in (
            "--timeline-caption:",
            "--timeline-caption-playing:",
            "--timeline-caption-current:",
        ):
            assert token in theme_styles


class TestCaptionsAreBrackets:
    """
    A caption is drawn as a bracket pair -- "[" for its start, "]" for its
    end. A plain block cannot say which of two touching edges belongs to
    which caption when one ends exactly where the next begins, which is the
    common case in a subtitle file.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_each_end_has_a_stem_and_two_arms(self):
        source = self.source()
        body = source[source.index("      for (const caption of this.captions) {"):]

        assert body.count("context.fillRect(left") >= 3
        assert "right - arm" in body

    def test_the_brackets_thicken_when_the_caption_is_hovered(self):
        """
        Which is also when they can be taken hold of.
        """

        source = self.source()

        assert "const stem = hovered || held ? 3 : 2;" in source

    def test_the_whole_caption_is_a_hover_target(self):
        """
        Nobody should have to aim at a thin line to pick a caption up.
        """

        source = self.source()

        assert 'edge: "body"' in source

    def test_it_carries_its_own_number(self):
        """
        The same number identifies the same caption in the text editor.
        """

        source = self.source()

        assert "const label = `#${caption.id}`;" in source
        assert "context.measureText(label).width < room" in source, (
            "and only when there is room for it between the brackets"
        )

    def test_the_number_is_readable_against_the_strip(self):
        """
        Drawn in the bracket's own grey it was there without being legible.
        """

        source = self.source()

        assert '--timeline-label' in source
        assert "700 12px" in source


class TestClickingACaption:
    """
    Clicking a caption asks for that caption: the text editor moves to it
    and the recording follows. Clicking the strip itself asks for that
    moment, and nothing else changes.
    """

    def test_the_strip_tells_the_server_which_one(self):
        source = pathlib.Path("utils/speech_timeline.js").read_text()

        assert 'this.$emit("selectcaption", { id: found.caption.id })' in source

    def test_the_server_focuses_it_and_seeks(self):
        source = pathlib.Path("utils/transcript_editor.py").read_text()
        body = source[source.index("def select_from_timeline(self, args)"):]
        body = body[: body.index("\n    def ", 10)]

        assert "self.editor.seek_video(" in body
        assert "self.focus(caption.index)" in body
        assert "self.mark_current(caption.index)" in body

    def test_it_seeks_to_the_start_of_the_caption(self):
        """
        A reader clicking a caption is asking to play it. It once seeked to
        the middle, which meant the first half of the caption was never
        heard without seeking back by hand. A click on the strip itself
        still means the moment it landed on, and never reaches here.
        """

        source = pathlib.Path("utils/transcript_editor.py").read_text()
        body = source[source.index("def select_from_timeline(self, args)"):]
        body = body[: body.index("\n    def ", 10)]

        assert "start = caption.get_start_seconds()" in body
        assert "self.editor.seek_video(start)" in body
        assert "self.moved_to(start)" in body

    def test_clicking_the_strip_only_seeks(self):
        source = pathlib.Path("utils/speech_timeline.js").read_text()
        body = source[source.index("onClick(event) {"):]
        body = body[: body.index("\n    },")]

        assert body.index("selectcaption") < body.index("currentTime")

    def test_moving_to_a_caption_any_other_way_marks_it_too(self):
        """
        Search, autoscroll and a click in the text all move the reader to a
        caption, which is what the strip means by "current".
        """

        source = pathlib.Path("utils/transcript_editor.py").read_text()

        assert source.count("self.mark_current(") >= 3


class TestRetimeSpan:
    """
    The server side of a drag: both ends applied together, as one undo step.
    """

    def source(self) -> str:
        return pathlib.Path("utils/transcript_editor.py").read_text()

    def test_it_applies_both_ends_at_once(self):
        source = self.source()
        body = source[source.index("def retime_span(self, args)"):]
        body = body[: body.index("\n    def ", 10)]

        assert "self.apply_time(caption, start, end)" in body

    def test_a_refused_drag_puts_the_caption_back(self):
        """
        The strip is already drawing it where it was dropped, so nothing
        else would.
        """

        source = self.source()
        body = source[source.index("def retime_span(self, args)"):]
        body = body[: body.index("\n    def ", 10)]

        assert "self.refresh()" in body

    def test_a_value_that_is_not_a_number_is_refused(self):
        source = self.source()
        body = source[source.index("def retime_span(self, args)"):]
        body = body[: body.index("\n    def ", 10)]

        assert "except (TypeError, ValueError):" in body

    def test_the_strip_is_wired_to_it(self):
        source = self.source()

        assert 'timeline.on("retimespan"' in source


class TestCreatingACaption:
    """
    Dragging where there is no caption makes one covering exactly that
    stretch. The strip is where a reader can see that nothing covers a
    passage of speech, so it is where they can say that something now does.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def server(self) -> str:
        return pathlib.Path("utils/transcript_editor.py").read_text()

    @pytest.fixture
    def view(self, monkeypatch):
        from utils.transcript_editor import TranscriptEditor

        held = editor(
            captions=[
                SRTCaption(1, "00:00:00,000", "00:00:02,000", "Ett."),
                SRTCaption(2, "00:00:06,000", "00:00:08,000", "Tva."),
            ]
        )
        held.save_state_for_undo = lambda *a, **k: None
        held.mark_as_changed = lambda *a, **k: None

        # No component attached, so refreshing is a no-op and notifications
        # are swallowed; what the captions become is what matters here.
        monkeypatch.setattr(
            "utils.transcript_editor.ui.notify", lambda *a, **k: None
        )

        return TranscriptEditor(held)

    def times(self, view):
        return [
            (caption.index, caption.get_start_seconds(), caption.get_end_seconds())
            for caption in view.editor.captions
        ]

    def test_it_makes_a_caption_covering_the_drag(self, view):
        view.create_caption({"start": 3.0, "end": 4.5})

        assert self.times(view) == [(1, 0.0, 2.0), (2, 3.0, 4.5), (3, 6.0, 8.0)]

    def test_it_answers_the_caption_it_made(self, view):
        """
        The validation panel's "Add caption" makes one the same way, and
        says which it was.
        """

        added = view.create_caption({"start": 3.0, "end": 4.5})

        assert added is view.editor.captions[1]
        assert added.index == 2

    def test_it_answers_none_when_it_makes_nothing(self, view):
        assert view.create_caption({"start": 1.0, "end": 3.0}) is None
        assert view.create_caption({"start": 4.0, "end": 3.0}) is None

    def test_it_starts_empty_and_takes_the_caret(self, view):
        focused = []
        view.focus = lambda block_id, offset=0: focused.append(block_id)

        view.create_caption({"start": 3.0, "end": 4.5})

        assert view.editor.captions[1].text == ""
        assert focused == [2], "the new caption, by its number after sorting"

    def test_the_recording_moves_to_the_middle_of_it(self, view):
        """
        Making a caption is asking for it as much as clicking one is, and
        the overlay draws whatever caption covers the play position: a
        caption dragged out of the empty stretch around the playhead --
        which is fixed at the centre of the strip, so that is where the
        empty stretch usually is -- covers it, and the text appeared over a
        frame from somewhere else entirely as it was typed.

        The middle rather than the start: the start is the edge just
        placed, and the frame at the very instant a cue begins shows what
        is about to be said rather than what the cue covers.
        """

        sought = []
        view.editor.seek_video = lambda seconds: sought.append(seconds)

        view.create_caption({"start": 3.0, "end": 4.5})

        assert sought == [pytest.approx(3.75)]
        assert view.overlay_seconds == pytest.approx(3.75)

    def test_it_is_numbered_by_where_it_lands(self, view):
        """
        A caption's number is its position in the list, and this one is
        appended rather than inserted -- so nothing is right until the list
        has been sorted.
        """

        view.create_caption({"start": 9.0, "end": 10.0})

        assert self.times(view)[-1] == (3, 9.0, 10.0)

    def test_it_is_one_undo_step(self, view):
        saved = []
        view.editor.save_state_for_undo = lambda *a, **k: saved.append(True)

        view.create_caption({"start": 3.0, "end": 4.5})

        assert len(saved) == 1

    def test_a_stretch_already_covered_is_refused(self, view):
        """
        Two cues over the same instant is one of the things Validate reports
        as an error. The client keeps a drag inside the gap it started in,
        so this is the guard behind that rather than the rule itself.
        """

        view.create_caption({"start": 1.0, "end": 3.0})

        assert len(view.editor.captions) == 2

    @pytest.mark.parametrize(
        "args",
        [None, "nonsense", {}, {"start": 1.0}, {"start": None, "end": 2.0},
         {"start": "x", "end": "y"}, {"start": 4.0, "end": 4.0},
         {"start": 4.0, "end": 3.0}],
    )
    def test_nothing_usable_makes_nothing(self, view, args):
        view.create_caption(args)

        assert len(view.editor.captions) == 2

    def test_the_strip_is_wired_to_it(self):
        assert 'timeline.on("createcaption"' in self.server()

    def test_the_drag_stays_out_of_the_captions(self):
        """
        A new caption is kept inside the gap it was started in rather than
        left to overlap one that is already there.
        """

        source = self.source()
        body = source[source.index("gapAt(seconds) {"):]
        body = body[: body.index("\n    },")]

        assert "if (seconds > caption.start && seconds < caption.end) return null;" in body
        assert "return to > from ? { from, to } : null;" in body

    def test_both_ends_snap_like_any_other_edge(self):
        """
        So a caption pulled out beside an existing one meets it flush, and
        one pulled over a phrase lands on the ends of the speech.
        """

        source = self.source()

        for method in ("startCreate(event, seconds) {", "onCreateMove(event) {"):
            body = source[source.index(method):]
            body = body[: body.index("\n    },")]

            assert "this.snap(" in body
            assert "this.withinGap(" in body

    def test_a_gesture_too_short_to_see_makes_nothing(self):
        """
        A click on empty strip means that moment, not a caption -- and one
        that travelled a pixel or two is still a click.
        """

        source = self.source()
        body = source[source.index("finishCreate() {"):]
        body = body[: body.index("\n    },")]

        assert "if (!this.dragged || made.end - made.start < MIN_NEW_SECONDS)" in body
        assert body.index("this.draw();") < body.index("$emit")

    def test_it_is_drawn_while_it_is_being_made(self):
        """
        It is in no list to draw from -- it exists only as the gesture until
        the server has made it a caption.
        """

        source = self.source()

        assert "id: NEW_CAPTION," in source
        assert "const making = caption.id === NEW_CAPTION;" in source
        assert "if (!making && context.measureText(label).width < room) {" in source, (
            "no number: it has not been given one yet"
        )

    def test_the_pointer_says_a_caption_can_be_made_there(self):
        source = self.source()

        assert '? "crosshair"' in source
        assert "`New caption · ${this.timecode(start)} → ${this.timecode(end)}`" in source


class TestCreatingACaptionAtThePlayhead:
    """
    The button under the strip: a caption where the playhead is, for a
    reader who cannot, or would rather not, drag one out. It names a moment
    rather than a stretch, so the server works out the stretch -- and makes
    the caption exactly as a drag does.
    """

    @pytest.fixture
    def view(self, monkeypatch):
        from utils.transcript_editor import TranscriptEditor

        held = editor(
            captions=[
                SRTCaption(1, "00:00:00,000", "00:00:02,000", "Ett."),
                SRTCaption(2, "00:00:06,000", "00:00:08,000", "Tva."),
            ]
        )
        held.save_state_for_undo = lambda *a, **k: None
        held.mark_as_changed = lambda *a, **k: None

        told = []
        monkeypatch.setattr(
            "utils.transcript_editor.ui.notify",
            lambda message, **k: told.append(message),
        )

        subject = TranscriptEditor(held)
        subject.told = told
        subject.focused = []
        subject.focus = lambda block_id, offset=0, **k: subject.focused.append(block_id)

        return subject

    def times(self, view):
        return [
            (caption.index, caption.get_start_seconds(), caption.get_end_seconds())
            for caption in view.editor.captions
        ]

    def test_it_makes_a_caption_of_the_usual_length_from_the_playhead(self, view):
        from utils.settings import get_settings

        view.create_at_playhead({"at": 3.0})

        assert self.times(view)[1] == (
            2,
            3.0,
            3.0 + get_settings().NEW_CAPTION_SECONDS,
        )

    def test_it_stops_at_the_next_caption(self, view):
        view.create_at_playhead({"at": 5.5})

        assert self.times(view)[1] == (2, 5.5, 6.0)

    def test_after_the_last_caption_there_is_room(self, view):
        from utils.settings import get_settings

        view.create_at_playhead({"at": 9.0})

        assert self.times(view)[-1] == (
            3,
            9.0,
            9.0 + get_settings().NEW_CAPTION_SECONDS,
        )

    def test_it_stops_at_the_end_of_the_recording(self, view):
        view.create_at_playhead({"at": 9.0, "limit": 9.4})

        assert self.times(view)[-1] == (3, 9.0, 9.4)

    def test_an_unknown_length_is_no_limit(self, view):
        view.create_at_playhead({"at": 9.0, "limit": 0})

        assert len(view.editor.captions) == 3

    def test_it_starts_empty_and_takes_the_caret(self, view):
        view.create_at_playhead({"at": 3.0})

        assert view.editor.captions[1].text == ""
        assert view.focused == [2]

    def test_it_is_one_undo_step(self, view):
        saved = []
        view.editor.save_state_for_undo = lambda *a, **k: saved.append(True)

        view.create_at_playhead({"at": 3.0})

        assert len(saved) == 1

    def test_inside_a_caption_nothing_is_made_and_the_reader_is_told(self, view):
        view.create_at_playhead({"at": 7.0})

        assert len(view.editor.captions) == 2
        assert view.told == ["Caption 2 already covers this point"]
        assert view.focused == [2], "the caret goes to the caption that is there"

    def test_the_start_of_a_caption_is_inside_it_and_its_end_is_not(self, view):
        view.create_at_playhead({"at": 6.0})
        assert len(view.editor.captions) == 2

        view.create_at_playhead({"at": 2.0})
        assert len(view.editor.captions) == 3

    def test_no_room_is_said_rather_than_made(self, view):
        """
        Between two captions that leave less than a sliver, or up against
        the end of the recording: a caption too short to see is worse than
        none.
        """

        view.editor.captions[0].end_time = "00:00:05,980"
        view.create_at_playhead({"at": 5.98})

        assert len(view.editor.captions) == 2
        assert view.told == ["There is no room for a caption here"]

    def test_at_the_very_end_of_the_recording_there_is_no_room(self, view):
        view.create_at_playhead({"at": 9.0, "limit": 9.0})

        assert len(view.editor.captions) == 2
        assert view.told == ["There is no room for a caption here"]

    @pytest.mark.parametrize(
        "args",
        [None, "nonsense", {}, {"at": None}, {"at": "x"}, {"at": -1.0}],
    )
    def test_nothing_usable_makes_nothing(self, view, args):
        view.create_at_playhead(args)

        assert len(view.editor.captions) == 2
        assert view.told == []

    def test_the_strip_asks_the_player_where_it_is(self):
        source = pathlib.Path("utils/speech_timeline.js").read_text()
        body = source[source.index("addAtPlayhead() {"):]
        body = body[: body.index("\n    },")]

        assert "this.video.currentTime" in body
        assert 'this.$emit("createatplayhead"' in body

    def test_it_is_wired_to_the_server(self):
        server = pathlib.Path("utils/transcript_editor.py").read_text()
        source = pathlib.Path("utils/speech_timeline.js").read_text()

        assert '"createatplayhead"' in server
        assert '"createatplayhead"' in source.split("emits:")[1].split("\n")[0]


class TestDockingTheStrip:
    """
    The strip can be dragged to the foot of the page, where it spans the
    whole width and holds a minute instead of twenty seconds.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_it_is_moved_by_a_grip_not_by_the_strip(self):
        """
        Dragging the strip already means taking hold of a caption, and one
        gesture cannot mean two things.
        """

        source = self.source()

        assert 'class="speech-timeline-grip"' in source
        assert '@mousedown="startDockDrag"' in source

    def test_letting_go_low_enough_docks_it(self):
        source = self.source()
        body = source[source.index("onDockDragMove(event) {"):]
        body = body[: body.index("\n    },")]

        assert "event.clientY > window.innerHeight * DOCK_AT" in body

    def test_it_is_the_placeholder_that_says_what_letting_go_would_do(self):
        """
        Not a line in the legend as well: said once, where it will happen.
        """

        from utils.styles import theme_styles

        source = self.source()

        assert "speech-timeline-dock-hint" not in source
        assert "speech-timeline-dock-hint" not in theme_styles
        assert "Release to dock along the bottom" not in source

    def test_moving_it_nowhere_changes_nothing(self):
        """
        A grip picked up and put back where it was is not a move, and must
        not be saved as one.
        """

        source = self.source()
        body = source[source.index("setDocked(willDock) {"):]
        body = body[: body.index("\n    },")]

        assert "if (willDock === this.docked) return;" in body
        assert body.index("if (willDock === this.docked)") < body.index('$emit("dock"')

        drop = source[source.index("onDockDrop() {"):]
        drop = drop[: drop.index("\n    },")]

        assert "this.setDocked(willDock);" in drop, "the grip goes through it"

    def test_it_redraws_once_the_page_has_settled(self):
        """
        Moving the strip teleports it, changes the padding the page keeps
        for it and moves the splitter under it. The box it ends up with is
        not known until the browser has laid all of that out, and drawn too
        early the canvas keeps its old backing size -- which is what left it
        stretched on the way back from the bottom of the page.
        """

        source = self.source()
        body = source[source.index("settle() {"):]
        body = body[: body.index("\n    },")]

        assert "this.shrinkCanvas();" in body, "before anything is measured"
        assert "this.$nextTick(" in body
        assert "requestAnimationFrame(" in body
        assert "setTimeout(" in body, "and once more after any transition"
        assert body.count("this.draw();") == 3

    def test_the_canvas_lets_go_of_its_old_size_first(self):
        """
        A canvas is as wide as its own backing store unless something stops
        it, and min-content sizing honours that -- coming back from the foot
        of the page the strip measured itself against a box its own canvas
        was holding open, and came back docked-width with nothing on it.
        """

        source = self.source()
        body = source[source.index("shrinkCanvas() {"):]
        body = body[: body.index("\n    },")]

        assert "canvas.width = 0;" in body
        assert 'canvas.style.width = "100%";' in body

    def test_the_stylesheet_holds_it_to_its_box_too(self):
        from utils.styles import theme_styles

        rule = theme_styles[theme_styles.index(".speech-timeline canvas {"):]
        rule = rule[: rule.index("}")]

        assert "max-width: 100%" in rule
        assert "min-width: 0" in rule

    def test_the_page_is_told_to_leave_room(self):
        """
        A fixed strip takes no space of its own, so the foot of the editor
        would sit underneath it.
        """

        from utils.styles import theme_styles

        source = self.source()

        assert (
            'classList.toggle("timeline-docked", this.docked && this.shown)'
            in source
        )
        assert "body.timeline-docked .nicegui-content" in theme_styles

    def test_coming_back_reallocates_the_canvas(self):
        """
        shrinkCanvas() throws the pixels away, and draw() only allocates new
        ones when the size it measures differs from the size it remembers --
        so the remembered size has to go with them. Hiding the strip and
        showing it again gives back exactly the box it had, which matched,
        and the strip came back blank: drawn into a 0x0 backing store.
        """

        source = self.source()
        shrink = source[source.index("shrinkCanvas() {"):]
        shrink = shrink[: shrink.index("\n    },")]

        assert "canvas.width = 0;" in shrink
        assert "this.backing = null;" in shrink

    def test_a_hidden_strip_gives_the_room_back(self):
        """
        The padding is put on the body by hand, so a strip turned off while
        docked would otherwise leave a gap at the foot of the page.
        """

        source = self.source()
        watcher = source[source.index("shown(on) {"):]
        watcher = watcher[: watcher.index("\n    },")]

        assert "this.markDocked();" in watcher
        assert "if (on) this.settle();" in watcher

    def test_it_is_fixed_to_the_foot_of_the_page(self):
        from utils.styles import theme_styles

        rule = theme_styles[theme_styles.index(".speech-timeline-docked {"):]
        rule = rule[: rule.index("}")]

        assert "position: fixed" in rule
        assert "bottom: 0" in rule

    def test_docked_it_is_teleported_out_of_the_splitter(self):
        """
        Fixed positioning alone was not enough: the strip lives inside the
        splitter, whose separator is a positioned element of its own, and
        that separator drew a line straight down through it. Out at the body
        nothing can clip it, give it a containing block, or paint over it.

        Teleport keeps the component itself where it is -- same instance,
        same listeners, same state -- and only moves where it renders.
        """

        source = self.source()

        assert '<Teleport to="body" :disabled="!docked">' in source

    def test_it_starts_where_the_editor_does(self):
        """
        The menu rail down the left is fixed as well, so a strip at left: 0
        runs underneath it -- and the rail is not a fixed width: it opens
        and closes, and Quasar animates it while it does.
        """

        source = self.source()
        body = source[source.index("followTheRail() {"):]
        body = body[: body.index("\n    },")]

        assert 'document.querySelector(".q-drawer--left")' in body
        assert "Math.max(0, box.right)" in body

    def test_it_follows_the_rail_as_it_moves(self):
        source = self.source()

        assert "this.railObserver = new ResizeObserver" in source
        assert 'rail.addEventListener("transitionend", this.followTheRail)' in source
        assert 'window.addEventListener("resize", this.followTheRail)' in source

    def test_the_stylesheet_leaves_the_left_edge_alone(self):
        from utils.styles import theme_styles

        rule = theme_styles[theme_styles.index(".speech-timeline-docked {"):]
        rule = rule[: rule.index("}")]

        assert "left:" not in rule, "the component sets it"
        assert "right: 0" in rule

    def test_where_it_starts_is_remembered(self):
        page = pathlib.Path("pages/srt.py").read_text()

        assert "timeline.set_docked(" in page
        assert "TIMELINE_DOCK_KEY" in page
        assert 'timeline.on("dock", save_dock)' in page

    def test_the_server_only_says_where_it_starts(self):
        """
        The reader moves it after that, and the component owns the position
        from then on -- a prop pushed back mid-session would yank the strip
        out from under them.
        """

        source = pathlib.Path("utils/speech_timeline.py").read_text()

        assert '_props["startDocked"]' in source


class TestTheDrawLoopIsCheap:
    """
    While the recording plays the strip redraws every animation frame, so
    everything draw() does happens sixty times a second.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_the_canvas_is_resized_only_when_it_changed(self):
        """
        Assigning canvas.width throws the backing store away and allocates a
        new one. The size changes when the splitter moves, when the strip
        docks and when the window is resized -- not sixty times a second.
        """

        source = self.source()
        body = source[source.index("    draw() {"):]
        body = body[: body.index("\n    },")]

        assert "if (backing !== this.backing) {" in body
        assert body.count("canvas.width =") == 1

    def test_the_colours_are_read_once(self):
        """
        getComputedStyle can force a style recalculation, and draw() asks for
        half a dozen custom properties.
        """

        source = self.source()
        body = source[source.index("colour(name, fallback) {"):]
        body = body[: body.index("\n    },")]

        assert "getComputedStyle" not in body
        assert "this.palette[name]" in body

    def test_the_palette_is_dropped_when_it_could_have_changed(self):
        """
        Dark mode is a class on the body, and the strip moving puts it
        somewhere with a different background behind it.
        """

        source = self.source()

        assert "this.themeObserver = new MutationObserver(this.forgetPalette)" in source
        assert 'attributeFilter: ["class"]' in source
        assert "this.palette = null;" in source[source.index("onDockDrop() {"):]

    def test_only_what_is_on_screen_is_drawn(self):
        """
        An hour of speech is thousands of runs and a subtitle file thousands
        of captions; both lists are time-ordered, so the first one that
        could be visible is found by bisection rather than by walking past
        every earlier one.
        """

        source = self.source()
        body = source[source.index("    draw() {"):]
        body = body[: body.index("\n    },")]

        assert "this.within(this.runs, from, from + visible)" in body
        assert "this.visibleCaptions(from, from + visible)" in body
        assert "for (const caption of this.captions)" not in body

    def test_the_search_steps_back_over_a_long_entry(self):
        """
        The first entry reaching into the window is not necessarily the
        first that starts inside it: a long one can begin well before and
        run past.
        """

        source = self.source()
        body = source[source.index("within(entries, from, to,"):]
        body = body[: body.index("\n    },")]

        assert "while (index > 0 && read(entries[index - 1])[1] >= from)" in body

    def test_the_dragged_caption_is_drawn_wherever_it_is_going(self):
        """
        It is drawn where it would land, which can be outside the window its
        own timings still put it in.
        """

        source = self.source()
        body = source[source.index("visibleCaptions(from, to) {"):]
        body = body[: body.index("\n    },")]

        assert "this.preview" in body
        assert "shown.push(held)" in body


class TestWiring:
    """
    The strip is only offered where there is word data to draw it from, and
    its caption boundaries follow every structural edit.
    """

    def page(self) -> str:
        return pathlib.Path("pages/srt.py").read_text()

    def test_it_is_gated_on_word_timings_and_subtitles(self):
        """
        Nothing to draw without timings -- and nothing to time in a
        transcription, whose blocks are a speaker's whole turn rather than a
        short cue. The subtitle overlay is gated the same way.
        """

        page = pathlib.Path("pages/srt.py").read_text()
        gate = page[page.index('if data_format == "srt" and editor.words:'):]

        assert "SpeechTimeline()" in gate[:200]

    def test_a_structural_edit_redraws_the_captions(self):
        editor_source = pathlib.Path("utils/transcript_editor.py").read_text()
        refresh = editor_source[editor_source.index("    def refresh(self) -> None:"):]
        refresh = refresh[: refresh.index("\n    # ")]

        assert "self.refresh_timeline()" in refresh


class TestTheTimelineSwitch:
    """
    "Timeline" under the video turns the strip off.

    It went through NiceGUI's own set_visibility, which hides an element by
    putting a "hidden" class on it -- and this component's template is
    rooted in a <Teleport>, which is not a DOM node and has nothing for a
    fallthrough class to land on. The switch did nothing at all; the strip
    owns the answer itself now, through a prop.
    """

    def source(self) -> str:
        import pathlib

        return pathlib.Path("utils/speech_timeline.js").read_text()

    def page(self) -> str:
        import pathlib

        return pathlib.Path("pages/srt.py").read_text()

    def test_the_strip_takes_it_as_a_prop(self):
        source = self.source()

        assert "shown: { type: Boolean, default: true }" in source
        assert 'v-show="shown"' in source

    def test_the_switch_sets_it_rather_than_the_element_visibility(self):
        page = self.page()

        assert "timeline.set_shown(value)" in page
        assert "timeline.set_shown(editor.show_timeline)" in page
        assert "timeline.set_visibility" not in page

    def test_it_survives_a_reload(self):
        page = self.page()

        assert "app.storage.user[TIMELINE_SHOW_KEY] = value" in page
        assert "editor.show_timeline = value" in page


def method(source: str, header: str) -> str:
    """
    The body of one method of the component, from its header to the end of it.
    """

    body = source[source.index(header):]

    return body[: body.index("\n    },")]


class TestMovingThePlayhead:
    """
    From the keyboard and from sideways scrolling (SUNET/scribe-ui#128): both
    ask the same method for the same thing, so a rule about where the playhead
    may go is stated once.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_it_never_goes_past_either_end_of_the_recording(self):
        body = method(self.source(), "seekTo(seconds) {")

        assert "if (!span) return;" in body
        assert "Math.max(0, Math.min(span, seconds))" in body

    def test_the_strip_moves_at_once_and_the_player_when_the_reader_stops(self):
        """
        A wheel turned fast makes dozens of events a frame and a key held down
        sixty a second, and every one a seek the player would start and
        abandon -- on a recording that is not all in the browser yet, each a
        new request for the rest of the file (SUNET/scribe-ui#194).
        """

        source = self.source()
        body = method(source, "seekTo(seconds) {")

        assert body.index("this.position = to;") < body.index("setTimeout(")
        assert "this.seekPending = to;" in body
        assert "clearTimeout(this.seekTimer);" in body
        assert "SEEK_QUIET" in body
        assert "requestAnimationFrame" not in body
        assert "this.video.currentTime = target" in method(source, "commitSeek() {")

    def test_what_reads_the_player_gets_it_where_the_reader_put_it(self):
        """
        The button that makes a caption at the playhead reads the player's
        time, so a move still waiting is sent first; a click is a jump of its
        own and must not be taken back by a move that was waiting.
        """

        source = self.source()

        assert method(source, "addAtPlayhead() {").index("this.flushSeek();") < method(
            source, "addAtPlayhead() {"
        ).index("this.video.currentTime")
        assert "this.dropSeek();" in method(source, "onClick(event) {")
        assert "clearTimeout(this.seekTimer);" in source[source.index("beforeUnmount() {"):][:1500]

    def test_the_two_places_that_seek_wait_the_same_time(self):
        import re

        wait = [
            re.search(r"const SEEK_QUIET = (\d+);", pathlib.Path(name).read_text()).group(1)
            for name in ("utils/speech_timeline.js", "utils/player_controls.js")
        ]

        assert wait[0] == wait[1]

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_how_often_the_player_is_told_to_seek_run_in_node(self):
        """The Timeline's and the player bar's seeks (tests/js/media_seek_debounce.test.js)."""

        result = subprocess.run(
            ["node", "--test", str(pathlib.Path(__file__).resolve().parent / "js" / "media_seek_debounce.test.js")],
            capture_output=True,
            text=True,
            timeout=120,
        )

        assert result.returncode == 0, result.stdout + result.stderr

    def test_the_player_does_not_pull_it_back_while_a_move_is_waiting(self):
        body = method(self.source(), "follow() {")

        assert "if (this.seekPending !== null) return;" in body

    def test_the_keys(self):
        body = method(self.source(), "onKey(event) {")

        for key in ("ArrowRight", "ArrowLeft", "PageUp", "PageDown", "Home", "End"):
            assert key in body

        assert "this.seekTo(0)" in body
        assert "this.seekTo(this.span())" in body

    def test_the_steps_follow_the_zoom(self):
        """
        A share of what is on the strip, so a fine step zoomed in and a wide
        one zoomed out.
        """

        source = self.source()
        body = method(source, "onKey(event) {")

        assert "const STEP_SMALL = 1 / 40;" in source
        assert "const STEP_PAGE = 1;" in source
        assert "visible * STEP_SMALL" in body
        assert "visible * STEP_PAGE" in body

    def test_plus_minus_and_zero_zoom(self):
        body = method(self.source(), "onKey(event) {")

        assert '"+": () => this.zoomIn()' in body
        assert '"-": () => this.zoomOut()' in body
        assert "0: () => this.zoomReset()" in body

    def test_shift_with_up_and_down_zooms(self):
        """
        Up and down alone stay the page's; with Shift, up is in and down is
        out, as the plus and minus keys are, for keyboards where those need
        a modifier of their own.
        """

        body = method(self.source(), "onKey(event) {")

        assert 'event.shiftKey && (event.key === "ArrowUp" || event.key === "ArrowDown")' in body
        assert 'if (event.key === "ArrowUp") this.zoomIn();' in body
        assert "else this.zoomOut();" in body
        assert body.index("event.ctrlKey || event.metaKey || event.altKey") < body.index(
            "event.shiftKey &&"
        )

    def test_the_browsers_own_zoom_keys_are_left_alone(self):
        """
        Ctrl and Cmd with plus, minus and 0 are the browser's zoom, over the
        strip as everywhere: whoever enlarges the page with them keeps it.
        """

        keys = method(self.source(), "onKey(event) {")

        assert "event.ctrlKey || event.metaKey || event.altKey" in keys

    def test_cmd_with_the_wheel_is_left_to_the_browser(self):
        wheel = method(self.source(), "onWheel(event) {")

        assert "if (event.metaKey) return;" in wheel
        assert wheel.index("if (event.metaKey) return;") < wheel.index("sideways")

    def test_only_the_strip_itself_answers_to_the_keys(self):
        """
        The controls beside it have keys of their own.
        """

        body = method(self.source(), "onKey(event) {")

        assert "event.target !== this.$refs.root" in body

    def test_only_sideways_scrolling_is_taken(self):
        """
        Up and down is the page's. A strip that took it would trap the
        reader in the middle of a long page.
        """

        body = method(self.source(), "onWheel(event) {")

        assert "Math.abs(event.deltaX) > Math.abs(event.deltaY)" in body
        assert "event.shiftKey" in body
        assert body.index("if (!sideways) return;") < body.rindex("event.preventDefault();")

    def test_scrolling_right_goes_forward(self):
        body = method(self.source(), "onWheel(event) {")

        assert "from + pixels / pixelsPerSecond" in body

    def test_the_wheel_and_the_keys_move_it_the_same_way(self):
        source = self.source()

        assert "this.seekTo(" in method(source, "onKey(event) {")
        assert "this.seekTo(" in method(source, "onWheel(event) {")

    def test_a_swipe_that_runs_out_is_not_the_browsers_back(self):
        """
        `overscroll-behavior` only means anything on a scroll container, and
        the strip is not one, so the page itself is told not to navigate
        while the pointer is over the strip -- and put back when it leaves.
        """

        source = self.source()

        assert 'class="speech-timeline"' in source
        assert '@mouseenter="holdSwipe"' in source

        hold = method(source, "holdSwipe() {")
        release = method(source, "releaseSwipe() {")

        for target in ("document.documentElement", "document.body"):
            assert f'{target}.style.overscrollBehaviorX = "none"' in hold
            assert f'{target}.style.overscrollBehaviorX = ""' in release

        assert "this.releaseSwipe();" in method(source, "onLeave() {")
        assert "this.releaseSwipe();" in method(source, "beforeUnmount() {")
        assert "if (!on) this.releaseSwipe();" in source

        from utils.styles import theme_styles

        rule = theme_styles[theme_styles.index("    .speech-timeline {"):]
        rule = rule[: rule.index("}")]

        assert "overscroll-behavior" not in rule

    def test_a_swipe_that_has_begun_stays_the_strips(self):
        """
        A trackpad swipe ends in a tail of events that have drifted vertical;
        taken by the page, one of them would scroll it mid-gesture.
        """

        body = method(self.source(), "onWheel(event) {")

        assert "now < this.swipeUntil" in body
        assert "this.swipeUntil = now + SWIPE_LATCH;" in body
        assert body.index("this.swipeUntil = now + SWIPE_LATCH;") < body.rindex(
            "event.preventDefault();"
        )


class TestPinchingToZoom:
    """
    A pinch over the strip zooms the strip, not the page. A trackpad sends it
    as a wheel with Ctrl held (Chrome, Edge and Firefox) or, in Safari, as a
    gesture of its own; both are taken over the strip and nowhere else.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_ctrl_with_the_wheel_is_taken_and_cancelled(self):
        body = method(self.source(), "onWheel(event) {")
        branch = body[: body.index("if (event.metaKey) return;")]

        assert "if (event.ctrlKey) {" in branch
        assert "event.preventDefault();" in branch
        assert "this.pinch(event);" in branch
        assert "return;" in branch

    def test_it_is_only_over_the_strip(self):
        source = self.source()

        assert '@wheel="onWheel"' in source
        assert source.index('@wheel="onWheel"') < source.index('<canvas ref="canvas"')

    def test_spreading_the_fingers_zooms_in(self):
        """
        A negative deltaY is fingers apart; the zoom is multiplied by a
        factor above one for it.
        """

        source = self.source()
        body = method(source, "pinch(event) {")

        assert "const PINCH_SPEED = 0.01;" in source
        assert "Math.exp(-capped * PINCH_SPEED)" in body

    def test_a_mouse_wheel_notch_is_capped(self):
        source = self.source()
        body = method(source, "pinch(event) {")

        assert "const PINCH_MAX = 40;" in source
        assert "Math.max(-PINCH_MAX, Math.min(PINCH_MAX, pixels))" in body

    def test_lines_and_pages_are_turned_into_pixels(self):
        body = method(self.source(), "pinch(event) {")

        assert "event.deltaMode === 1" in body
        assert "event.deltaMode === 2" in body

    def test_it_stays_within_the_limits_of_the_buttons(self):
        body = method(self.source(), "zoomBy(factor) {")

        assert "Math.max(ZOOM_MIN, Math.min(ZOOM_MAX, this.zoom * factor))" in body
        assert "if (zoom === this.zoom) return;" in body
        assert "if (zoom < this.zoom && !this.canZoomOut()) return;" in body

    def test_it_does_not_zoom_while_a_caption_is_being_dragged(self):
        body = method(self.source(), "zoomBy(factor) {")

        assert "if (this.drag || this.creating || this.dockDrag) return;" in body

    def test_the_page_still_does_not_zoom_during_a_drag(self):
        """
        The wheel is cancelled before pinch() decides, or the page would grow
        under a caption being dragged.
        """

        body = method(self.source(), "onWheel(event) {")

        assert body.index("event.preventDefault();") < body.index("this.pinch(event);")
        assert body.index("if (event.ctrlKey) {") < body.index(
            "if (this.drag || this.creating || this.dockDrag) return;"
        )

    def test_the_strip_is_drawn_at_once_and_said_once_it_settles(self):
        source = self.source()
        zoom = method(source, "zoomBy(factor) {")
        say = method(source, "sayZoomSoon() {")

        assert "this.draw();" in zoom
        assert "this.sayZoomSoon();" in zoom
        assert "this.note" not in zoom
        assert "clearTimeout(this.zoomNoteTimer);" in say
        assert "PINCH_SETTLE" in say
        assert "const PINCH_SETTLE = 500;" in source

    def test_the_timer_is_cleared_when_the_strip_goes(self):
        body = method(self.source(), "beforeUnmount() {") if False else self.source()
        unmount = body[body.index("beforeUnmount() {"):]
        unmount = unmount[: unmount.index("\n  },")]

        assert "clearTimeout(this.zoomNoteTimer);" in unmount

    def test_safari_sends_a_gesture_and_it_is_taken_too(self):
        source = self.source()
        body = method(source, "onGesture(event) {")

        for name in ("gesturestart", "gesturechange", "gestureend"):
            assert f'@{name}="onGesture"' in source

        assert "event.preventDefault();" in body
        assert 'event.type === "gesturestart"' in body
        assert "this.gestureFrom = this.zoom;" in body
        assert "(this.gestureFrom * event.scale) / this.zoom" in body

    def test_the_buttons_say_pinching_works(self):
        source = self.source()

        assert 'tip: "Zoom out (or pinch on the strip)"' in source
        assert 'tip: "Zoom in (or pinch on the strip)"' in source
        assert "Pinching on a trackpad over the strip" in source


class TestTheStripIsASlider:
    """
    What the strip is to assistive technology: a slider whose value is where
    the playhead is, in words, which can be focused and moved.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def root(self) -> str:
        source = self.source()
        root = source[source.index('class="speech-timeline"'):]

        return root[: root.index("\n      >")]

    def test_it_has_a_role_a_name_and_a_value(self):
        root = self.root()

        assert 'role="slider"' in root
        assert 'tabindex="0"' in root
        assert 'aria-label="Playhead position"' in root
        assert 'aria-valuemin="0"' in root
        assert ':aria-valuemax="ariaMax()"' in root
        assert ':aria-valuenow="ariaNow()"' in root
        assert ':aria-valuetext="ariaText"' in root

    def test_the_value_is_said_in_words(self):
        """
        Where in the recording, and which caption that is -- a number of
        seconds says neither.
        """

        source = self.source()
        body = source[source.index("    ariaText() {"):]
        body = body[: body.index("\n    },")]

        assert "this.moment(at)" in body
        assert "of ${this.clock(span)}" in body
        assert "in caption ${caption.id}" in body
        assert "no caption here" in body

    def test_the_value_says_whether_anyone_is_talking(self):
        """
        What the strip shows in colour, said at the playhead (F-84, 1.1.1 and
        1.3.1): speech or silence, and speech no caption covers in the words
        of Validate's card for it. The canvas itself is a picture only.
        """

        source = self.source()
        body = source[source.index("    ariaText() {"):]
        body = body[: body.index("\n    },")]

        assert "this.speakingAt(at)" in body
        assert '"speech without a caption"' in body
        assert "`silence, ${where}`" in body
        assert '<canvas ref="canvas" aria-hidden="true"' in source
        assert "Each position says whether there is speech there" in source
        # The pointer's readout asks the same question, so the two agree.
        assert "const speaking = this.speakingAt(seconds);" in source

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_the_value_on_a_made_up_strip(self):
        """ariaText run in node (tests/js/speech_timeline_value.test.js)."""

        result = subprocess.run(
            ["node", "--test", str(pathlib.Path(__file__).resolve().parent / "js" / "speech_timeline_value.test.js")],
            capture_output=True,
            text=True,
            timeout=120,
        )

        assert result.returncode == 0, result.stdout + result.stderr

    def test_it_does_not_say_a_new_value_every_frame(self):
        """
        While the recording plays the playhead moves sixty times a second,
        and a screen reader told about each would say nothing else.
        """

        source = self.source()

        assert "syncAria" not in method(source, "follow() {")
        assert "syncAria" not in method(source, "animate() {")
        assert "if (!force && playing && focused) return;" in method(
            source, "syncAria(force) {"
        )

    def test_it_is_brought_up_to_date_when_it_matters(self):
        source = self.source()

        assert '@focus="syncAria(true)"' in self.root()
        assert 'this.video.addEventListener("pause", this.rest);' in source
        assert 'this.video.addEventListener("seeked", this.rest);' in source
        assert "this.syncAria(true);" in method(source, "onKey(event) {")

    def test_the_keys_are_described_to_whoever_cannot_see_the_hint(self):
        source = self.source()

        assert 'aria-describedby="speech-timeline-keys"' in self.root()
        assert 'id="speech-timeline-keys"' in source
        assert "Shift with the up and down arrow keys, or plus and minus," in " ".join(source.split())

    def test_the_status_region_is_polite(self):
        source = self.source()

        assert 'role="status" aria-live="polite" aria-atomic="true">{{ note }}' in source


class TestTheTimelineControls:
    """
    Dock, zoom and add a caption at the playhead, as a tray in the strip's own
    legend row: the same family as the caption actions, and out of the way
    until the strip is pointed at or has focus.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def buttons(self) -> str:
        source = self.source()
        start = source.index("<button")

        return source[start: source.index("</button>", start)]

    def test_the_labelled_button_is_gone(self):
        assert "<q-btn" not in self.source()

    def test_the_order(self):
        import re

        body = method(self.source(), "    actions() {")

        assert re.findall(r'key: "(\w+)"', body) == [
            "dock",
            "zoomOut",
            "zoomIn",
            "zoomReset",
            "add",
        ]

    def test_it_is_a_named_toolbar(self):
        source = self.source()
        tray = source[source.index('class="speech-timeline-actions"'):]
        tray = tray[: tray.index(">")]

        assert 'role="toolbar"' in tray
        assert 'aria-label="Timeline controls"' in tray

    def test_every_button_is_named(self):
        """
        They are icons.
        """

        source = self.source()
        body = method(source, "    actions() {")

        assert ':aria-label="action.label"' in self.buttons()
        assert body.count("label:") == 5

        for label in (
            "Dock timeline",
            "Zoom out",
            "Zoom in",
            "Reset zoom",
            "Add caption at playhead",
        ):
            assert f'label: "{label}"' in body

    def test_one_tab_stop_with_arrow_keys_between_them(self):
        """
        As in the caption actions: the strip's own controls are one stop in
        the tab order rather than five.
        """

        buttons = self.buttons()

        assert ':tabindex="index === pillStop ? 0 : -1"' in buttons
        assert '@keydown="onActionKey($event, index)"' in buttons
        assert '@focus="pillStop = index"' in buttons

    def test_the_dock_says_whether_it_is_on_without_changing_its_name(self):
        source = self.source()
        body = method(source, "    actions() {")

        assert 'label: "Dock timeline"' in body
        assert "pressed: this.docked" in body
        assert ":aria-pressed=" in self.buttons()

    def test_a_button_at_the_end_of_its_range_stays_focusable(self):
        """
        Pressing zoom in at the last step must not drop focus on the page,
        which is what a disabled button does.
        """

        buttons = self.buttons()

        assert ":aria-disabled=" in buttons
        assert ":disabled=" not in buttons
        assert " disabled" not in buttons

    def test_focus_comes_back_to_the_dock_after_it_moves(self):
        """
        Docking teleports the strip, and a node that is moved loses focus.
        """

        body = method(self.source(), "toggleDock() {")

        assert "this.$nextTick(" in body
        assert 'this.focusAction("dock")' in body

    def test_adding_a_caption_is_the_same_event_as_before(self):
        source = self.source()

        assert "run: this.addAtPlayhead" in method(source, "    actions() {")
        assert 'this.$emit("createatplayhead"' in method(source, "addAtPlayhead() {")

    def test_hidden_until_the_strip_is_pointed_at_or_focused(self):
        from utils.styles import theme_styles

        rule = theme_styles[theme_styles.index("    .speech-timeline-actions {"):]
        rule = rule[: rule.index("}")]

        assert "opacity: 0;" in rule
        assert "display: none" not in rule
        assert "visibility" not in rule

        assert ".speech-timeline-wrap:hover .speech-timeline-actions," in theme_styles
        assert (
            "body.scribe-user-is-tabbing .speech-timeline-wrap:focus-within "
            ".speech-timeline-actions,"
        ) in theme_styles
        assert ".speech-timeline-actions:focus-within {" in theme_styles

    def test_always_there_where_nothing_can_point(self):
        from utils.styles import theme_styles

        media = theme_styles[theme_styles.index("@media (hover: none) {"):]
        media = media[: media.index("    }\n    }") + 6]

        assert ".speech-timeline-actions {" in media
        assert "opacity: 1;" in media

    def test_it_costs_the_legend_no_height(self):
        """
        In the first legend row, at its end, taking the free space between;
        the hint has a row of its own below, so what the tray costs in width
        never moves it.
        """

        source = self.source()

        assert source.index('class="speech-timeline-actions"') < source.index(
            'class="speech-timeline-hint"'
        )
        assert "speech-timeline-range" not in source

        from utils.styles import theme_styles

        rule = theme_styles[theme_styles.index("    .speech-timeline-actions {"):]
        rule = rule[: rule.index("}")]

        # A fixed distance from the key where the strip is narrow, not pushed
        # to the row's far edge: the row is a different width under the video
        # and docked, and an edge-aligned tray looked as if it jumped between
        # the two.
        assert "margin-left: 0.5rem;" in rule
        assert "margin-left: auto" not in rule

        hint = theme_styles[theme_styles.index("    .speech-timeline-hint {"):]
        hint = hint[: hint.index("}")]

        assert "flex-basis: 100%;" in hint
        assert "speech-timeline-range" not in theme_styles


class TestTheTrayFollowsThePlayhead:
    """
    The playhead is always in the middle of the strip, so where the strip is
    wide the tray sits under it; where it is narrow it stays after the key,
    which stays at the left either way.
    """

    def legend_rules(self):
        from utils.styles import theme_styles

        start = theme_styles.index("    @container (min-width: 30rem) {")
        block = theme_styles[start:]

        return block[: block.index("\n    }\n") + 7]

    def test_the_strip_is_a_container_so_the_legend_can_ask_how_wide_it_is(self):
        from utils.styles import theme_styles

        wrap = theme_styles[theme_styles.index("    .speech-timeline-wrap {"):]
        wrap = wrap[: wrap.index("}")]

        assert "container-type: inline-size;" in wrap

    def test_the_strip_asks_for_the_width_it_is_a_container_of(self):
        from utils.styles import theme_styles

        wrap = theme_styles[theme_styles.index("    .speech-timeline-wrap {"):]
        wrap = wrap[: wrap.index("}")]

        # Containment on the inline axis means the wrap's own content cannot
        # give it a width. In a flex column that aligns to the start (the
        # editor's) nothing else does either, and it was 0 wide.
        #
        # Whole lines: "max-width: 100%;" holds the text "width: 100%;" too,
        # and the test would pass without the declaration.
        assert "width: 100%;" in {line.strip() for line in wrap.splitlines()}

    def test_docked_the_strip_takes_its_width_from_its_two_insets(self):
        from utils.styles import theme_styles

        docked = theme_styles[
            theme_styles.index("    .speech-timeline-wrap.speech-timeline-docked {"):
        ]
        docked = docked[: docked.index("}")]

        # A fixed element with left, right and a width takes the width and
        # ignores right: it ran off the right edge by the rail's width.
        assert "width: auto;" in {line.strip() for line in docked.splitlines()}

    def test_the_docked_rule_comes_after_the_wrap_rule_it_overrides(self):
        from utils.styles import theme_styles

        assert theme_styles.index(
            "    .speech-timeline-wrap {"
        ) < theme_styles.index("    .speech-timeline-wrap.speech-timeline-docked {")

    def test_the_middle_column_is_the_strips_own_centre(self):
        rules = self.legend_rules()

        # 1fr, auto, 1fr: the middle column's centre is the legend's centre,
        # which is the strip's, which is where the playhead is.
        assert "grid-template-columns: 1fr auto 1fr;" in rules

    def test_the_first_column_is_the_key_and_it_never_wraps_there(self):
        rules = self.legend_rules()
        keyrow = rules[rules.index(".speech-timeline-keyrow {"):]
        keyrow = keyrow[: keyrow.index("}")]

        # Never narrower than the key, so a tray that would not fit beside it
        # at the centre follows it instead of lying over it.
        assert "white-space: nowrap;" in keyrow
        assert "display: flex;" in keyrow

    def test_the_tray_has_equal_margins_so_the_centre_is_its_own(self):
        rules = self.legend_rules()
        tray = rules[rules.index(".speech-timeline-actions {"):]
        tray = tray[: tray.index("}")]

        assert "margin: 0 0.5rem;" in tray

    def test_the_hint_has_the_whole_row_to_itself(self):
        rules = self.legend_rules()
        hint = rules[rules.index(".speech-timeline-hint {"):]
        hint = hint[: hint.index("}")]

        assert "grid-column: 1 / -1;" in hint

    def test_narrow_it_is_the_wrapping_row_it_was(self):
        from utils.styles import theme_styles

        # Outside the query the legend is the flex row, the key's own box
        # is not one (its items wrap on their own), and the tray follows the
        # key at a fixed distance.
        assert "    .speech-timeline-keyrow {\n        display: contents;" in theme_styles

        legend = theme_styles[theme_styles.index("    .speech-timeline-legend {"):]
        legend = legend[: legend.index("}")]

        assert "display: flex;" in legend
        assert "flex-wrap: wrap;" in legend

    def test_the_key_stays_at_the_left_in_the_template(self):
        source = self.source()
        legend = source[source.index('class="speech-timeline-legend"'):]

        assert legend.index('class="speech-timeline-keyrow"') < legend.index(
            'class="speech-timeline-grip"'
        )
        assert legend.index('class="speech-timeline-key"') < legend.index(
            'class="speech-timeline-actions"'
        )
        # Grip and keys share one box, which is the grid's first column.
        keyrow = legend[legend.index('class="speech-timeline-keyrow"'):]
        keyrow = keyrow[: keyrow.index('class="speech-timeline-actions"')]

        assert keyrow.count('class="speech-timeline-key"') == 4
        assert 'class="speech-timeline-grip"' in keyrow

    def source(self):
        return pathlib.Path("utils/speech_timeline.js").read_text()


class TestTheRuler:
    """
    Time marks along the top edge of the strip, in the unit the zoom calls
    for: the strip says where in the recording it is without any text to say
    so.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_the_unit_follows_the_zoom(self):
        source = self.source()
        body = method(source, "rulerTicks(from, to, visible, pixels) {")

        assert "const perSecond = pixels / visible;" in body
        assert "major * perSecond >= LABEL_GAP" in body
        assert "RULER_STEPS" in body

        steps = source[source.index("const RULER_STEPS = ["):]
        steps = steps[: steps.index("];")]

        # From a twentieth of a second to hours, coarser each time.
        majors = [float(line.split("[")[1].split(",")[0]) for line in steps.splitlines()[1:]]

        assert majors == sorted(majors)
        assert majors[0] <= 0.1 and majors[-1] >= 3600

    def test_nothing_is_marked_outside_the_recording(self):
        body = method(self.source(), "rulerTicks(from, to, visible, pixels) {")

        assert "const first = Math.max(0, from);" in body
        assert "const last = Math.min(this.span(), to);" in body

    def test_ticks_are_counted_not_added_up(self):
        """
        A tenth added to itself thirty times is not three seconds.
        """

        body = method(self.source(), "rulerTicks(from, to, visible, pixels) {")

        assert "Math.round(index * size * 1000) / 1000" in body

    def test_small_ticks_are_left_out_when_crowded(self):
        body = method(self.source(), "rulerTicks(from, to, visible, pixels) {")

        assert "small * perSecond >= MINOR_GAP" in body

    def test_a_labelled_tick_has_no_small_one_on_top_of_it(self):
        body = method(self.source(), "rulerTicks(from, to, visible, pixels) {")

        assert "Math.abs(seconds / step - Math.round(seconds / step)) > 1e-6" in body

    def test_tenths_only_below_a_second(self):
        body = method(self.source(), "tickLabel(seconds, step) {")

        assert "if (step < 1)" in body
        assert "hours" in body

    def test_it_is_drawn_above_everything_else(self):
        source = self.source()
        draw = method(source, "draw() {")

        assert "const body = height - RULER;" in draw
        assert "const speechTop = RULER + body * 0.1;" in draw
        assert "const bandTop = RULER + body * 0.42;" in draw
        assert "this.rulerTicks(from, from + visible, visible, width)" in draw

        # Under the playhead, which is the last thing drawn.
        assert draw.index("this.rulerTicks(") < draw.index('"--timeline-playhead"')

    def test_the_strip_is_as_tall_as_it_was_plus_the_ruler(self):
        from utils.styles import theme_styles

        assert "const RULER = 16;" in self.source()

        rule = theme_styles[theme_styles.index("    .speech-timeline {"):]
        rule = rule[: rule.index("}")]

        assert "height: calc(4.5rem + 16px);" in rule
        assert "--timeline-ruler: var(--color-text-secondary);" in rule
        assert "padding-bottom: calc(9rem + 16px);" in theme_styles

    def test_the_colour_is_read_from_the_stylesheet(self):
        source = self.source()

        assert '"--timeline-ruler",' in source
        assert 'this.colour("--timeline-ruler"' in source


class TestShowingWhereItWillLand:
    """
    While the strip is being moved with its grip, a placeholder shows where it
    will land if it is let go now (SUNET/scribe-ui#127).
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_there_is_one_only_where_it_is_not_already(self):
        body = method(self.source(), "ghost() {")

        assert "!this.dockDrag || this.dockDrag.willDock === this.docked" in body
        assert 'return this.dockDrag.willDock ? "foot" : "rest";' in body

    def test_the_one_along_the_foot_is_on_body_and_at_the_strips_own_left(self):
        source = self.source()
        foot = source[source.index("<Teleport to=\"body\">\n      <div\n        v-if=\"ghost === 'foot'\""):]
        foot = foot[: foot.index("</Teleport>")]

        assert 'aria-hidden="true"' in foot
        assert ":style=\"{ left: dockLeft + 'px' }\"" in foot

    def test_the_one_under_the_video_is_in_the_page_and_as_tall_as_the_strip_was(self):
        source = self.source()
        rest = source[source.index("v-if=\"ghost === 'rest'\""):]
        rest = rest[: rest.index("</div>")]

        assert 'aria-hidden="true"' in rest
        assert ":style=\"{ height: restHeight + 'px' }\"" in rest
        assert "wrap.offsetHeight" in method(source, "noteRestHeight() {")

    def test_the_height_is_noted_as_the_strip_leaves_and_only_from_under_the_video(self):
        source = self.source()

        assert "if (this.docked || !wrap || !wrap.offsetHeight) return;" in method(
            source, "noteRestHeight() {"
        )

        # By the drop and by the button alike: both go through setDocked.
        body = method(source, "setDocked(willDock) {")

        assert body.index("this.noteRestHeight();") < body.index("this.docked = willDock;")

    def test_the_rail_is_looked_at_again_when_the_drag_starts(self):
        """
        It opens and closes, and the placeholder along the foot starts where
        the strip would.
        """

        assert "this.followTheRail();" in method(self.source(), "startDockDrag(event) {")

    def test_it_lets_the_drop_through(self):
        from utils.styles import theme_styles

        rule = theme_styles[theme_styles.index("    .speech-timeline-ghost {"):]
        rule = rule[: rule.index("}")]

        assert "pointer-events: none;" in rule
        assert "border: 2px dashed var(--color-brand-primary);" in rule

    def test_the_foot_is_as_tall_as_the_docked_strip(self):
        from utils.styles import theme_styles

        foot = theme_styles[theme_styles.index("    .speech-timeline-ghost-foot {"):]
        foot = foot[: foot.index("}")]

        assert "position: fixed;" in foot
        assert "height: calc(10rem + 22px);" in foot

    def test_the_component_still_has_no_element_around_it(self):
        """
        Docked, nothing of it is left where it was: an empty element there
        would take a gap in whatever column it sits in. The placeholder is a
        sibling of the strip, and only while it is wanted.
        """

        source = self.source()
        template = source[source.index("template: `"): source.index("  props: {")]

        assert template.lstrip("template: `\n ").startswith('<Teleport to="body" :disabled="!docked">')
        assert template.count("v-if=\"ghost ===") == 2

    def test_each_one_says_what_letting_go_will_do(self):
        """
        An instruction, not a label: the placeholder is what the drop will
        do, and says so -- with the name of what is being moved.
        """

        source = self.source()

        # The same words in both places: it is docked there either way.
        assert source.count(">Release to dock Timeline here</div>") == 2
        assert "Timeline goes here" not in source

    def test_a_page_that_opened_docked_has_a_stand_in_height(self):
        """
        Nothing was measured under the video: about what it is at the default
        text size, not a guess at something much smaller.
        """

        assert "restHeight: 180," in self.source()


class TestFocusReachesTheStrip:
    """
    A reader who uses the mouse for most things, and the strip's keys because
    they are good ones, had to Tab through the whole page to reach it: a press
    on the strip calls preventDefault (to keep the browser from starting a text
    selection), and that also stops the browser moving focus. So the strip
    takes focus itself, and there is a key that puts it there from anywhere.
    """

    def source(self) -> str:
        return pathlib.Path("utils/speech_timeline.js").read_text()

    def test_it_has_a_method_that_focuses_the_strip(self):
        body = method(self.source(), "focusStrip(options) {")

        assert "root.focus(options)" in body
        # Not again when it already has it: focus events say the value.
        assert "document.activeElement === root" in body

    def test_pressing_on_empty_strip_focuses_it_without_scrolling(self):
        body = method(self.source(), "onDown(event) {")

        assert "this.focusStrip({ preventScroll: true })" in body
        # Before the caption is started, and in the branch with no caption.
        assert body.index("if (!found) {") < body.index("this.focusStrip")
        assert body.index("this.focusStrip") < body.index("this.startCreate(")

    def test_pressing_on_a_caption_does_not_take_focus_from_the_text(self):
        """
        A click on a caption sends the caret to that caption's text
        (select_from_timeline). Taking focus on the press would put it on the
        strip for the round trip first.
        """

        body = method(self.source(), "onDown(event) {")
        after_found = body[body.index("event.preventDefault();") :]

        assert "focusStrip" not in after_found

    def test_pulling_a_caption_focuses_it_once_the_pull_begins(self):
        body = method(self.source(), "onDragMove(event) {")

        assert "if (!this.dragged) this.focusStrip({ preventScroll: true });" in body
        assert body.index("this.focusStrip") < body.index("this.dragged = true")

    def test_the_key_is_listened_for_on_the_window_and_let_go_of(self):
        source = self.source()

        assert source.count('window.addEventListener("keydown", this.onWindowKey);') == 1
        assert source.count('window.removeEventListener("keydown", this.onWindowKey);') == 1

    def test_the_key_is_ctrl_shift_l_by_the_physical_key_and_nothing_else(self):
        source = self.source()
        body = method(source, "onWindowKey(event) {")

        assert 'const FOCUS_KEY_CODE = "KeyL";' in source
        assert "event.code !== FOCUS_KEY_CODE" in body
        assert "!event.ctrlKey || !event.shiftKey || event.altKey || event.metaKey" in body

    def test_the_key_is_only_taken_where_there_is_a_strip(self):
        body = method(self.source(), "onWindowKey(event) {")

        assert "!this.shown || !this.span()" in body
        assert body.index("!this.shown") < body.index("event.preventDefault()")

    def test_the_strip_says_which_key_gets_there(self):
        root = self.source()
        root = root[root.index('class="speech-timeline"') :]
        root = root[: root.index(">")]

        assert 'aria-keyshortcuts="Control+Shift+L"' in root

    def test_the_key_is_not_one_the_page_already_uses(self):
        """
        Ctrl+Shift+L is no one else's here: not the page's own key listener,
        and not the editor's.
        """

        for name in ("pages/srt.py", "utils/transcript_editor.js", "utils/srt.py"):
            text = pathlib.Path(name).read_text()

            assert "KeyL" not in text, name
            assert "=== 'l'" not in text and '=== "l"' not in text, name

    def test_the_key_draws_the_ring_where_the_browser_draws_none(self):
        """
        Chrome does not count a key with Ctrl in it as a keyboard, so after a
        click with the mouse the shortcut moved focus and showed nothing
        (2.4.7). Found in the running page: :focus-visible false after click
        and shortcut, true after any plain key.
        """

        source = self.source()
        key = method(source, "onWindowKey(event) {")
        mark = method(source, "showKeyRing() {")
        unmark = method(source, "hideKeyRing() {")

        assert key.index("this.focusStrip();") < key.index("this.showKeyRing();")
        assert 'matches(":focus-visible")' in mark
        assert 'root.setAttribute("data-key-focus", "")' in mark
        assert 'root.removeAttribute("data-key-focus")' in unmark
        # Gone on the next click on the strip and when focus leaves it.
        down = method(source, "onDown(event) {")
        assert down.index("this.hideKeyRing();") < down.index("const seconds = this.secondsAt(")
        root = source[source.index('class="speech-timeline"') :]
        assert '@blur="hideKeyRing"' in root[: root.index(">\n        <canvas")]

    def test_the_mark_is_drawn_with_the_pages_own_ring(self):
        styles = pathlib.Path("utils/styles.py").read_text()
        rule = styles[styles.index(".speech-timeline[data-key-focus] {") :]
        rule = rule[: rule.index("}")]

        assert "outline: var(--focus-ring-width, 3px) solid var(--color-brand-primary);" in rule
        assert "outline-offset: 2px;" in rule

    def test_it_is_in_the_shortcuts_dialog_only_where_there_is_a_strip(self):
        from utils.srt_render import TIMELINE_FOCUS_KEY, TIMELINE_KEYS

        assert TIMELINE_FOCUS_KEY == ("Move focus to the Timeline", "Ctrl + Shift + L")
        # Not among the keys that work once the strip has focus: it is the one
        # that gets there, so it is not worded "when focused".
        assert TIMELINE_FOCUS_KEY not in TIMELINE_KEYS

        with_strip = editor(word("Hej", 0.0, 0.4))
        with_strip.show_timeline = True
        without = editor(word("Hej", 0.0, 0.4))
        without.show_timeline = False

        def rows(ed):
            return [row for _, rows in ed.keyboard_shortcut_groups() for row in rows]

        assert TIMELINE_FOCUS_KEY in rows(with_strip)
        assert TIMELINE_FOCUS_KEY not in rows(without)

    def test_the_listed_key_is_the_one_the_script_listens_for(self):
        from utils.srt_render import TIMELINE_FOCUS_KEY

        source = self.source()

        assert TIMELINE_FOCUS_KEY[1] == "Ctrl + Shift + L"
        assert 'const FOCUS_KEY_CODE = "KeyL";' in source
        assert 'aria-keyshortcuts="Control+Shift+L"' in source

    @pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
    def test_the_focus_on_a_made_up_strip(self):
        """Focus, run in node (tests/js/speech_timeline_focus.test.js)."""

        result = subprocess.run(
            ["node", "--test", str(pathlib.Path(__file__).resolve().parent / "js" / "speech_timeline_focus.test.js")],
            capture_output=True,
            text=True,
            timeout=120,
        )

        assert result.returncode == 0, result.stdout + result.stderr
