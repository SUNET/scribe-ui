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
Pauses between paragraphs, and between two words of one paragraph
(SUNET/scribe-ui#202).

A pause is the stretch with no transcribed speech between one paragraph and
the next. It is *calculated*, never stored and never part of the transcript
text: the editor draws it from the current captions, and an export writes it
only when asked to. Because it is recomputed from the captions as they are
now, a retime, split, merge or undo moves it along with them.

Measured from the word timings where there are any -- the last word of the
paragraph before to the first word of this one -- and from the paragraphs' own
times where there are not. A paragraph's own start and end are loose (the
worker notes that whisper dates segment edges into the silence around speech),
which makes the gap between them shorter than the real one; a word's own times
are the better of the two available answers. Neither is the audio, and the
reader is told so: the figure is "no transcribed speech", not "silence" (a
filler the model left out is a pause here).

Inside a paragraph the same is measured between two neighbouring words: the end
of one to the start of the next. Only two words that the transcription itself
timed and that sit next to each other in it are measured, so a word the reader
has edited, or deleted, never puts a pause where the time of a word was.
"""

import math
import re
from typing import Dict, List, Optional, Tuple

# The thresholds offered, in seconds, and the one a reader starts on. The two
# shortest are for reading a conversation closely: they are finer than the word
# times can be trusted to be (see FINE_PAUSE_BELOW), and are never the default.
PAUSE_THRESHOLDS = (0.2, 0.5, 1.0, 2.0, 3.0, 5.0)
DEFAULT_PAUSE_THRESHOLD = 3.0

# A threshold under this is within the error of the word times (a word can be
# dated from the silence before it), so a pause that short is a pointer to
# where to listen, not a measurement. The menu says so.
FINE_PAUSE_BELOW = 1.0

# A gap is rounded to this many decimals before it is compared with a
# threshold. The words are timed to a few decimals, and 3.3 - 3.1 is
# 0.19999999999999973: without this a pause of exactly 0.2 s would be left out
# at a threshold of 0.2, which is the one reader who would notice.
GAP_DECIMALS = 3

# How a pause is written, on screen and in an export. A fixed set rather than
# a template the reader types: a template has to be validated, and for RTF
# escaped. "{s}" is the duration with one decimal.
PAUSE_NOTATIONS = {
    "plain": "({s})",
    "unit": "({s} s)",
    "label": "[Pause: {s} s]",
}
DEFAULT_PAUSE_NOTATION = "unit"

# Stored with the reader's other editor settings. Off is a threshold of None;
# the level chosen last is kept underneath it, as with the uncertain words.
PAUSE_SHOW_KEY = "srt_show_pauses"
PAUSE_THRESHOLD_KEY = "srt_pause_threshold"
PAUSE_NOTATION_KEY = "srt_pause_notation"


def clean_threshold(value) -> float:
    """
    A threshold the editor accepts, whatever was stored: anything that is not
    one of the offered levels is the default, so a stale or tampered value in
    browser storage can neither turn every gap into a marker nor hide them.
    """

    try:
        number = float(value)
    except (TypeError, ValueError):
        return DEFAULT_PAUSE_THRESHOLD

    return number if number in PAUSE_THRESHOLDS else DEFAULT_PAUSE_THRESHOLD


def clean_notation(value) -> str:
    """
    A notation key the editor accepts; anything else is the default.
    """

    # A dict key lookup raises on an unhashable value, and a stored setting
    # is not something to trust to be a string.
    if isinstance(value, str) and value in PAUSE_NOTATIONS:
        return value

    return DEFAULT_PAUSE_NOTATION


def format_seconds(seconds: float) -> str:
    """
    A duration as it is written in a marker: one decimal, a full stop.
    """

    return f"{seconds:.1f}"


def format_pause(seconds: float, notation: str = DEFAULT_PAUSE_NOTATION) -> str:
    """
    The marker for a pause, in one of PAUSE_NOTATIONS.
    """

    return PAUSE_NOTATIONS[clean_notation(notation)].format(s=format_seconds(seconds))


def spoken_pause(seconds: float) -> str:
    """
    The same pause in words, for a screen reader: the notation's brackets and
    full stop are read out as punctuation otherwise, whichever one is chosen.
    """

    return f"Pause {format_seconds(seconds)} seconds"


def word_end_offsets(text: str) -> List[int]:
    """
    Where each word of a text ends, as an offset into it: the words are what
    the editor aligns to the transcription's, split on white space.
    """

    return [match.end() for match in re.finditer(r"\S+", text)]


def text_with_pauses(text: str, marks: List[Tuple[int, str]]) -> str:
    """
    A text with a marker written after the words that a pause follows, by the
    index of the word: "quite (2.1 s) difficult". Everything else, white space
    included, is as it was. A mark for a word the text does not have is left
    out.
    """

    ends = word_end_offsets(text)
    out: List[str] = []
    done = 0

    for index, label in sorted(marks):
        if not 0 <= index < len(ends):
            continue

        out.append(text[done : ends[index]])
        out.append(" " + label)
        done = ends[index]

    out.append(text[done:])

    return "".join(out)


def inline_pause_marks(
    editor, include: bool, minimum: float, notation: str
) -> Dict[int, List[Tuple[int, str, float]]]:
    """
    What an export writes inside each paragraph, by the paragraph's index: the
    word a pause follows, the marker, and its length. The same options as
    pause_labels, cleaned the same way; nothing for subtitles or unless asked.
    """

    if not include or editor.data_format == "srt":
        return {}

    notation = clean_notation(notation)
    found: Dict[int, List[Tuple[int, str, float]]] = {}

    for index, gaps in editor.inline_pauses_all(clean_threshold(minimum)).items():
        found[index] = [
            (word, format_pause(gap, notation), gap)
            for word, gap in sorted(gaps.items())
        ]

    return found


def pause_labels(
    editor, include: bool, minimum: float, notation: str
) -> Dict[int, str]:
    """
    What an export writes at each pause, by the index of the paragraph that
    follows it: nothing at all unless asked for, and nothing for a set of
    subtitles, whose gaps are their timing. The options are cleaned here, so
    an export cannot be given a threshold or a notation the editor would not
    offer. The captions are not touched: this reads them and returns text.
    """

    if not include or editor.data_format == "srt":
        return {}

    notation = clean_notation(notation)

    return {
        index: format_pause(gap, notation)
        for index, gap in editor.pauses(clean_threshold(minimum)).items()
    }


class PauseMixin:
    """
    Pauses between paragraphs, for the editor and for exports.
    """

    def paragraph_span(self, caption) -> Optional[tuple]:
        """
        When a paragraph's speech begins and ends: its first and last timed
        word, or the paragraph's own times when it has no timed word.

        The words are the ones caption_words() says belong to it, so a word
        dated a little outside its paragraph (whisper dates a leading word from
        the silence before it) is still counted with it, and a pause is not
        measured from a paragraph's own loose edge instead.
        """

        words = [
            word
            for word in self.caption_words(caption)
            if "s" in word and "e" in word
        ]

        if words:
            return (
                min(float(word["s"]) for word in words),
                max(float(word["e"]) for word in words),
            )

        start = caption.get_start_seconds()
        end = caption.get_end_seconds()

        return (start, end) if end > start else None

    def pauses(self, minimum: float = 0.0) -> Dict[int, float]:
        """
        The pause before each paragraph, by caption index: only those at least
        `minimum` seconds long, and never one before the first paragraph.

        Paragraphs that touch or overlap have no pause, and nor has one whose
        neighbour has no timing at all.
        """

        found: Dict[int, float] = {}
        previous_end: Optional[float] = None

        for caption in self.captions:
            span = self.paragraph_span(caption)

            if span is None:
                previous_end = None
                continue

            start, end = span

            if previous_end is not None:
                gap = round(start - previous_end, GAP_DECIMALS)

                # Finite: a word payload is read from the backend, and
                # float() accepts "inf" and "nan".
                if math.isfinite(gap) and gap > 0 and gap >= minimum:
                    found[caption.index] = gap

            previous_end = max(end, previous_end) if previous_end is not None else end

        return found

    def inline_pauses(self, caption, minimum: float = 0.0) -> Dict[int, float]:
        """
        The pauses inside one paragraph, by the index of the word each follows:
        the end of the word to the start of the next, at least `minimum`
        seconds.

        Only two neighbours that the transcription timed, and that are next to
        each other in it, are measured. A word that has been edited has no
        timing to attribute to it, and a word deleted between two others leaves
        a stretch that was speech, so neither gives a pause.
        """

        timed = self.caption_words(caption)

        if len(timed) < 2:
            return {}

        order = {id(word): position for position, word in enumerate(timed)}
        aligned = self.aligned_words(caption)
        found: Dict[int, float] = {}

        for index in range(len(aligned) - 1):
            before, after = aligned[index], aligned[index + 1]

            if (
                before is None
                or after is None
                or not self.word_is_timed(before)
                or not self.word_is_timed(after)
                or order.get(id(after)) != order.get(id(before), -2) + 1
            ):
                continue

            gap = round(float(after["s"]) - float(before["e"]), GAP_DECIMALS)

            if math.isfinite(gap) and gap > 0 and gap >= minimum:
                found[index] = gap

        return found

    def inline_pauses_all(self, minimum: float = 0.0) -> Dict[int, Dict[int, float]]:
        """
        The pauses inside every paragraph that has one, by the paragraph's
        index and then the word's.
        """

        found: Dict[int, Dict[int, float]] = {}

        for caption in self.captions:
            gaps = self.inline_pauses(caption, minimum)

            if gaps:
                found[caption.index] = gaps

        return found

    def pause_list(self, minimum: float) -> List[Optional[float]]:
        """
        The pause before each paragraph in order, None where there is none:
        what an export walks alongside the captions.
        """

        found = self.pauses(minimum)

        return [found.get(caption.index) for caption in self.captions]


# The colours the pause controls ask Quasar for, kept here and not in the page:
# tests/test_my_edits.py reads pages/srt.py for the uncertain-words selector's
# colours and would take these for that selector's. "Off" is drawn plainly, as
# it is there; a level takes Quasar's own primary.
PAUSE_OFF_COLOURS = "toggle-color=toggle-off toggle-text-color=toggle-off-fg"
PAUSE_ON_COLOURS = "toggle-color=primary"


def level_colours(choice: str) -> tuple:
    """
    The colour props to take off and to put on a level control for `choice`.
    """

    if choice == "off":
        return PAUSE_ON_COLOURS, PAUSE_OFF_COLOURS

    return PAUSE_OFF_COLOURS, PAUSE_ON_COLOURS
