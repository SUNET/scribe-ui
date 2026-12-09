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
Word level review: which words the model was unsure of, and which of those
the reader has since confirmed.

Mixed into SRTEditor rather than kept as a separate object, so that call
sites stay `editor.get_review_html(...)`. Everything here reads the editor's
own captions and word list.
"""

import bisect
import json
import re

from difflib import SequenceMatcher
from html import escape as html_escape
from typing import List, Optional

from utils.caption import SRTCaption
from utils.settings import get_settings
from utils.srt_pauses import clean_notation, clean_threshold

settings = get_settings()

# Word timing payload version this editor understands. A wire format constant,
# deliberately not a setting: anything with a different version is treated as
# absent rather than guessed at.
WORDS_FORMAT_VERSION = 1

# How many words of the speech either side of a caption "Play with context"
# adds. Counted in words, not seconds, so the context follows the speaking
# pace; not a setting yet.
CONTEXT_WORDS = 5

# ... but never further than this many seconds from the block on either side.
# Five words are normally two seconds, but across a long silence they can be
# minutes away, and nobody wants to sit through that to hear them. A word
# further out is left out altogether -- the silence before it is not played
# either -- so a block with nothing near it is played on its own.
CONTEXT_SECONDS = 5.0

# How far up the confidence range each sensitivity flags. Words are marked
# identically whichever setting is in force -- the setting decides how many
# are marked, not how alarming any one of them looks. The raw score is never
# surfaced: it is not a calibrated probability, so a number would read as odds
# it cannot back up, and its absolute value shifts between models.
REVIEW_SENSITIVITIES = ("low", "medium", "high")
DEFAULT_REVIEW_SENSITIVITY = "low"

REVIEW_TOOLTIP = "This word may need review"
EDIT_TOOLTIP = "You changed this word"

# Where the review preferences live in app.storage.user, so a reload does not
# reset them. Plain values: they are display preferences, not secrets, so they
# do not go through storage_encrypt the way tokens and passwords do.
REVIEW_SHOW_KEY = "srt_show_uncertain_words"
REVIEW_SENSITIVITY_KEY = "srt_review_sensitivity"
EDITS_SHOW_KEY = "srt_show_my_edits"
AUTOSCROLL_KEY = "srt_autoscroll"
OVERLAY_SHOW_KEY = "srt_show_subtitle_overlay"
TIMELINE_SHOW_KEY = "srt_show_timeline"
TIMELINE_DOCK_KEY = "srt_timeline_docked"



class ReviewMixin:
    """
    Word level confidence, review marking and the flagged-word counter.
    """

    def load_words(self, payload) -> None:
        """
        Load the per-word timing payload returned by the backend.

        Anything unrecognised is discarded silently: word data is an optional
        enhancement, and an editor that cannot read it must still open the
        transcription normally.
        """

        self.words = []
        self._word_midpoints = []
        self.has_confidence = False

        if not payload:
            return

        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except (ValueError, TypeError):
                return

        if not isinstance(payload, dict):
            return

        if payload.get("version") != WORDS_FORMAT_VERSION:
            return

        words = payload.get("words")

        if not isinstance(words, list):
            return

        loaded = []

        for word in words:
            if not isinstance(word, dict):
                continue

            text = word.get("t")

            if not text:
                continue

            entry = {"t": str(text)}
            start = word.get("s")
            end = word.get("e")

            # A timing is optional. A word can be transcribed without one and
            # is still part of the transcript, still carrying its confidence
            # score; only seeking to it and following it are unavailable.
            # Discarding it left a hole that read as a word the reader had
            # written, and took its review flag out with it.
            if start is not None and end is not None:
                try:
                    entry["s"] = float(start)
                    entry["e"] = float(end)
                except (TypeError, ValueError):
                    pass

            confidence = word.get("c")

            if confidence is not None:
                try:
                    entry["c"] = float(confidence)
                    self.has_confidence = True
                except (TypeError, ValueError):
                    pass

            loaded.append(entry)

        # Ordered and located by midpoint -- the same value words_in_range
        # searches on, so the list it bisects is sorted by the key it is
        # searched with. A word with no timing takes the midpoint of the last
        # word that had one: it was spoken after that word, which is enough to
        # put it in the same caption rather than outside every range. The sort
        # is stable, so words sharing a midpoint keep the order they arrived in.
        midpoints = []
        carried = 0.0

        for word in loaded:
            if "s" in word:
                carried = (word["s"] + word["e"]) / 2

            midpoints.append(carried)

        order = sorted(range(len(loaded)), key=lambda position: midpoints[position])

        self.words = [loaded[position] for position in order]
        self._word_midpoints = [midpoints[position] for position in order]


    def context_range(
        self,
        caption: SRTCaption,
        words: int = CONTEXT_WORDS,
        seconds: float = CONTEXT_SECONDS,
    ) -> Optional[tuple]:
        """
        The stretch of the recording to play for a caption with its context:
        from the start of the word `words` words before the caption to the
        end of the word `words` words after it.

        The caption's own times are the floor -- the stretch never starts
        later or ends earlier than the caption does, so a caption timed
        wider than its words is still heard whole. Context crosses caption
        boundaries, since it is measured in the words of the whole
        recording; near either end of it there are simply fewer words, and
        what exists is played. A word more than `seconds` from the caption's
        edge is not context (see CONTEXT_SECONDS): the stretch stops short of
        it, and with no word that near it is the caption alone. Without word
        timings the stretch is the caption alone.

        Returns None for a caption that does not end after it starts: there
        is nothing to play.
        """

        start = caption.get_start_seconds()
        end = caption.get_end_seconds()

        if end <= start:
            return None

        if not self.words:
            return (start, end)

        # The same midpoint test words_in_range uses, so "before" and
        # "after" agree with which caption a word belongs to.
        before = bisect.bisect_left(self._word_midpoints, start)
        after = bisect.bisect_right(self._word_midpoints, end)

        # Nearest first, so the first word to be too far away ends it: the
        # ones beyond it are further still.
        floor = start - seconds
        ceiling = end + seconds
        first, last = start, end

        for position in range(before - 1, max(0, before - words) - 1, -1):
            word = self.words[position]
            began = word.get("s", self._word_midpoints[position])

            if began < floor:
                break

            first = min(first, began)

        for position in range(after, min(len(self.words), after + words)):
            word = self.words[position]
            ended = word.get("e", self._word_midpoints[position])

            if ended > ceiling:
                break

            last = max(last, ended)

        start, end = first, last

        return (max(0.0, start), end)

    def context_range_at(
        self,
        moment: float,
        words: int = CONTEXT_WORDS,
        seconds: float = CONTEXT_SECONDS,
    ) -> tuple:
        """
        The stretch to play around a moment that belongs to no caption: from
        the start of the word `words` words before it to the end of the word
        `words` words after it, no word further than `seconds` from it.

        Unlike context_range this never comes back empty. A moment with no
        word near it -- a pause, a stretch the recording was not marked as
        speech in, a recording with no word timings at all -- is played as
        the plain window of `seconds` either side. Whether anyone is speaking
        there is not for this to decide; the reader asked to hear it.

        The stretch always contains the moment itself. Near the start of the
        recording it begins at 0; past its end the player simply stops.
        """

        moment = max(0.0, float(moment))
        first = last = moment

        if self.words:
            # Words that began before the moment are "before" (a word
            # straddling it is heard whole), the rest "after".
            split = bisect.bisect_left(self._word_midpoints, moment)
            floor = moment - seconds
            ceiling = moment + seconds

            for position in range(split - 1, max(0, split - words) - 1, -1):
                began = self.words[position].get(
                    "s", self._word_midpoints[position]
                )

                if began < floor:
                    break

                first = min(first, began)

                # A word straddling the moment has its midpoint before it, so
                # it is "before" -- but it is heard whole, so its end counts.
                ended = self.words[position].get(
                    "e", self._word_midpoints[position]
                )

                last = max(last, min(ended, ceiling))

            for position in range(split, min(len(self.words), split + words)):
                word = self.words[position]
                began = word.get("s", self._word_midpoints[position])
                ended = word.get("e", self._word_midpoints[position])

                if ended > ceiling:
                    break

                if began < moment:
                    first = min(first, max(began, floor))

                last = max(last, ended)

        if last <= first:
            return (max(0.0, moment - seconds), moment + seconds)

        return (first, last)

    def words_in_range(self, start: float, end: float) -> List[dict]:
        """
        Words spoken inside a time range, matched on their midpoint so a word
        straddling a caption boundary belongs to exactly one caption.
        """

        if not self.words or end < start:
            return []

        first = bisect.bisect_left(self._word_midpoints, start)
        last = bisect.bisect_right(self._word_midpoints, end)

        return self.words[first:last]


    def caption_words(self, caption: SRTCaption) -> List[dict]:
        """
        Words belonging to a caption.

        Claimed from where the previous caption ended rather than from this
        one's own start, and to the end of the recording for the last one, so
        that the captions divide the whole of it and leave no gaps to fall into.

        A word's own timing cannot be relied on to sit inside the segment it was
        transcribed in: whisper dates a leading word from the silence before it,
        so a caption starting at 2.32 has been seen holding a word timed from
        0.00. Matching each caption only against its own range left that word
        claimed by nobody -- invisible to the review marking, and, back when
        edits were inferred rather than recorded, looking like a word the reader
        had written.
        """

        if not caption:
            return []

        captions = getattr(self, "captions", None) or []
        position = next(
            (
                index
                for index, candidate in enumerate(captions)
                if candidate is caption
            ),
            None,
        )

        if position is None:
            # Not one of ours -- an uncommitted copy, say. Nothing to bound it
            # against, so it answers for its own range as it always did.
            return self.words_in_range(
                caption.get_start_seconds(), caption.get_end_seconds()
            )

        floor = (
            captions[position - 1].get_end_seconds() if position > 0 else 0.0
        )
        ceiling = (
            caption.get_end_seconds()
            if position < len(captions) - 1
            else float("inf")
        )

        return self.words_in_range(floor, ceiling)


    def review_threshold(self, sensitivity: Optional[str] = None) -> float:
        """
        Confidence below which a word is flagged, for the current sensitivity
        -- or for the one given, which is how an export asks for a level of
        its own without touching the editor's.
        """

        return {
            "low": settings.REVIEW_SENSITIVITY_LOW,
            "medium": settings.REVIEW_SENSITIVITY_MEDIUM,
            "high": settings.REVIEW_SENSITIVITY_HIGH,
        }.get(sensitivity or self.review_sensitivity, settings.REVIEW_SENSITIVITY_LOW)


    def is_flagged(self, score: Optional[float], sensitivity: Optional[str] = None) -> bool:
        """
        Whether a word scoring this low is worth a second look.
        """

        return score is not None and score < self.review_threshold(sensitivity)


    @staticmethod
    def word_is_timed(word: Optional[dict]) -> bool:
        """
        Whether a word can be placed in the recording.

        A word can be transcribed without a timing. It still belongs to the
        transcript and can still be uncertain; what it cannot do is be sought
        to, or be followed as the audio plays.
        """

        return bool(word) and "s" in word and "e" in word


    def word_needs_review(self, word: Optional[dict]) -> bool:
        """
        Whether a word should carry a flag.
        """

        if not word or "c" not in word:
            return False

        return self.is_flagged(word["c"])


    @staticmethod
    def token_is_edit(caption: SRTCaption, index: int) -> bool:
        """
        Whether the word at this position is one the reader changed.

        Read from what the caption recorded as it was edited. This used to be
        inferred instead, from a word failing to align against the words the
        model transcribed -- but a word fails to align for several reasons, only
        one of which is the reader having written it, so untouched words came
        out marked.
        """

        return index in caption.edited_words


    @staticmethod
    def retag_edits(previous: str, current: str, edited: set) -> set:
        """
        Carry a caption's marks across a change to its text.

        Marks are word positions, so they move when words are added or removed
        ahead of them, and words the change itself brought in take marks of
        their own -- that is precisely what the reader just did.

        Compared word for word without normalising, unlike the alignment used
        for confidence: changing only a word's capitalisation is still the
        reader changing it.
        """

        before = previous.split()
        after = current.split()
        carried = set()

        matcher = SequenceMatcher(None, before, after, autojunk=False)

        for tag, before_start, before_end, after_start, after_end in (
            matcher.get_opcodes()
        ):
            if tag == "equal":
                # The same words, possibly at new positions: their marks move
                # with them.
                for offset in range(before_end - before_start):
                    if before_start + offset in edited:
                        carried.add(after_start + offset)
            elif tag in ("replace", "insert"):
                carried.update(range(after_start, after_end))

            # "delete" contributes nothing: those words are gone, and so is
            # anything that was marked about them.

        return carried


    @staticmethod
    def split_edits(edited: set, at: int) -> tuple:
        """
        Divide a caption's marks where its text is split, the second half
        counted from its own first word.
        """

        return (
            {index for index in edited if index < at},
            {index - at for index in edited if index >= at},
        )


    @staticmethod
    def joined_edits(first: set, second: set, offset: int) -> set:
        """
        Combine two captions' marks when their text is joined, the second half
        moved along by however many words now precede it.
        """

        return set(first) | {index + offset for index in second}


    @staticmethod
    def carry_highlights(previous: str, current: str, marked: set) -> set:
        """
        Carry a caption's highlights across a change to its text.

        Unlike an edit mark, a highlight is the reader's note about a passage
        and not about who wrote it, so a change does not earn one: typing a
        new word somewhere does not highlight it. The reader's marks do have
        to survive the corrections made inside a highlighted passage, though,
        or fixing a typo would quietly take the highlight away.

        - Words that stay move with their marks, however far they shift.
        - Words replaced one for one keep the mark of the word they replace.
        - A longer or shorter replacement is highlighted when everything it
          replaced was.
        - Words inserted between two highlighted words are inside the
          highlight and take it; anywhere else they do not.
        - Words that are gone take their highlight with them.
        """

        before = previous.split()
        after = current.split()
        carried: set = set()

        matcher = SequenceMatcher(None, before, after, autojunk=False)

        for tag, before_start, before_end, after_start, after_end in (
            matcher.get_opcodes()
        ):
            if tag == "equal":
                for offset in range(before_end - before_start):
                    if before_start + offset in marked:
                        carried.add(after_start + offset)
            elif tag == "replace":
                old = range(before_start, before_end)
                new = range(after_start, after_end)

                if len(old) == len(new):
                    carried.update(
                        after_start + offset
                        for offset, index in enumerate(old)
                        if index in marked
                    )
                elif all(index in marked for index in old):
                    carried.update(new)
            elif tag == "insert":
                if before_start - 1 in marked and before_start in marked:
                    carried.update(range(after_start, after_end))

        return carried

    def marked_spans(
        self,
        caption: SRTCaption,
        highlights: bool,
        edits: bool,
        uncertain: Optional[str] = None,
    ) -> list:
        """
        A caption's text as (text, highlighted, edited, uncertain) pieces, for
        a format that draws the marks itself -- the RTF export.

        `uncertain` is a sensitivity ("low", "medium", "high") or None for
        none: a word is uncertain at it as the editor would flag it there. A
        word the reader changed is never uncertain -- the doubt was about the
        word that was transcribed, and that is not the word any more -- the
        same as in the editor, where a changed word no longer aligns with the
        word that carried the score.

        Not the editor's own runs (review_runs): those follow the switches
        under the video, while an export is told what to carry. A piece's
        text is whole words and the space between them, so concatenating the
        pieces gives the caption's text back exactly.

        The space between two marked words is marked with them, so a passage
        is one stretch and not a row of words, as it is drawn in the editor.
        A line break is left outside the marking, for the same reason as
        there.
        """

        tokens = [token for token in re.split(r"(\s+)", caption.text) if token]
        position = -1
        positions: list = []

        for token in tokens:
            if token.strip():
                position += 1
                positions.append(position)
            else:
                positions.append(None)

        aligned = self.aligned_words(caption) if uncertain else []

        def doubtful(word: int) -> bool:
            if not uncertain or word >= len(aligned) or self.token_is_edit(caption, word):
                return False

            found = aligned[word]

            return bool(found) and "c" in found and self.is_flagged(found["c"], uncertain)

        def flags(at: int) -> tuple:
            word = positions[at]

            if word is not None:
                return (
                    highlights and self.token_is_highlight(caption, word),
                    edits and self.token_is_edit(caption, word),
                    doubtful(word),
                )

            before = positions[at - 1] if at > 0 else None
            after = positions[at + 1] if at + 1 < len(tokens) else None

            # The space between two uncertain words is not uncertain: the
            # doubt is word by word, and the dotted line has its gaps.
            if before is None or after is None or "\n" in tokens[at]:
                return (False, False, False)

            return (
                highlights
                and self.token_is_highlight(caption, before)
                and self.token_is_highlight(caption, after),
                edits
                and self.token_is_edit(caption, before)
                and self.token_is_edit(caption, after),
                False,
            )

        pieces: list = []

        for at, token in enumerate(tokens):
            marks = flags(at)

            if pieces and pieces[-1][1:] == marks:
                pieces[-1] = (pieces[-1][0] + token, *marks)
            else:
                pieces.append((token, *marks))

        return pieces

    def carry_marks(self, caption: SRTCaption, new_text: str) -> None:
        """
        Carry every kind of mark on a caption across a change to its text.

        Called before the text itself is replaced, while there is still
        something to compare the new text against.
        """

        caption.edited_words = self.retag_edits(
            caption.text, new_text, caption.edited_words
        )
        caption.highlighted_words = self.carry_highlights(
            caption.text, new_text, caption.highlighted_words
        )
        caption.comments = self.carry_comments(
            caption.text, new_text, caption.comments
        )

    @staticmethod
    def words_in_selection(text: str, start: int, end: int) -> list:
        """
        The positions of the words a selection touches, counted in
        whitespace separated words from the start of the text.

        A word is touched when the selection takes any of it, so a selection
        that ends part way through a word takes the whole word: marking a
        passage never cuts a word in two. A selection that only brushes a
        word's edge, ending where it begins or starting where it ends, does
        not touch it.

        Nothing selected means the word the caret is in or against: either
        edge counts, since the caret is as often just after a word as in it,
        and no two words share an edge because whitespace separates them. A
        caret in the space between words touches neither.
        """

        if end < start:
            start, end = end, start

        touched = []

        for position, match in enumerate(re.finditer(r"\S+", text)):
            if start == end:
                if match.start() <= start <= match.end():
                    touched.append(position)
            elif match.start() < end and match.end() > start:
                touched.append(position)

        return touched

    @staticmethod
    def token_is_highlight(caption: SRTCaption, index: int) -> bool:
        """
        Whether the reader has highlighted the word at this position.
        """

        return index in caption.highlighted_words


    def speech_runs(self, gap: float = 0.3) -> List[list]:
        """
        Where speech actually is, as [start, end] pairs.

        Built from the word timings rather than from the audio: a word's own
        start and end are already a far better answer to "is anyone talking
        here" than a waveform's amplitude is, and they cost nothing -- no
        decoding, no second download of the recording.

        Words closer together than `gap` are one run: the space between two
        words in a sentence is not a silence anyone means, and drawing every
        one of them would turn a paragraph into a picket fence. What is left
        is the pauses that matter -- where a caption could end.

        Words without a timing are skipped; they were transcribed but not
        placed, so there is nothing to say about when they were said.
        """

        runs: List[list] = []

        for word in self.words:
            if "s" not in word or "e" not in word:
                continue

            start = float(word["s"])
            end = float(word["e"])

            if runs and start - runs[-1][1] <= gap:
                runs[-1][1] = max(runs[-1][1], end)
                continue

            runs.append([start, end])

        return runs

    def speech_duration(self) -> float:
        """
        How far the timeline runs: the last thing said or the last caption's
        end, whichever is later -- a caption can be stretched past the last
        word, and its own end has to stay on the strip.
        """

        last_word = 0.0

        for word in reversed(self.words):
            if "e" in word:
                last_word = float(word["e"])
                break

        last_caption = (
            self.captions[-1].get_end_seconds() if self.captions else 0.0
        )

        return max(last_word, last_caption)

    def flagged_word_count(self) -> int:
        """
        How many words are flagged across the whole transcription.

        Counts what is actually marked in the captions rather than scanning
        the raw word list, so the number tracks edits: fixing a flagged word
        takes it off the count.
        """

        return sum(
            1
            for caption in self.captions
            for word in self.aligned_words(caption)
            if self.word_needs_review(word)
        )


    def restore_review_state(
        self, show, sensitivity, edits=False, overlay=True, timeline=True
    ) -> None:
        """
        Apply persisted review preferences before the first render.

        Assigns rather than going through the setters, which refresh a caption
        list that does not exist yet. A sensitivity that is not recognised is
        ignored, so a value left behind by an older version of the editor
        falls back to the default instead of flagging nothing.

        overlay and timeline default to True, unlike the markings: they show
        what is already there rather than adding anything to read, so nothing
        stored yet means a reader who has never touched either switch gets
        both on. The highlights and comments switches are not here: hiding
        them is a way of looking at the text for a while, not a preference, so
        every editor opens with them shown (show_highlights and show_comments,
        set in __init__).
        """

        self.show_uncertain_words = bool(show)
        self.show_my_edits = bool(edits)
        self.show_subtitle_overlay = bool(overlay)
        self.show_timeline = bool(timeline)

        if sensitivity in REVIEW_SENSITIVITIES:
            self.review_sensitivity = sensitivity


    def set_show_comments(self, show: bool) -> None:
        """
        Show or hide the reader's comments.

        Hiding only stops them being drawn and read out: the comments stay on
        their words in the data, so they still follow the text through every
        split, merge and move, and they are still in a save and in an export.
        """

        self.show_comments = bool(show)
        self.refresh_display(force_full_refresh=True)

    def set_show_uncertain_words(self, show: bool) -> None:
        """
        Toggle the review marking on the caption list.
        """

        self.show_uncertain_words = bool(show)
        self.refresh_display(force_full_refresh=True)
        self.update_flagged_count()


    def set_show_my_edits(self, show: bool) -> None:
        """
        Toggle the marking of words the reader has changed.

        No effect on the flagged count: an edited word carries no confidence
        score, so it was never part of that number.
        """

        self.show_my_edits = bool(show)
        self.refresh_display(force_full_refresh=True)


    def set_pauses(
        self,
        show: bool,
        threshold=None,
        notation=None,
    ) -> None:
        """
        Show or hide the pauses between paragraphs, and choose how long a gap
        has to be and how it is written. Values that are not one of the
        offered choices are the defaults (see srt_pauses.clean_threshold).
        Nothing here touches the captions: a pause is drawn, never stored.
        """

        self.show_pauses = bool(show)

        if threshold is not None:
            self.pause_threshold = clean_threshold(threshold)

        if notation is not None:
            self.pause_notation = clean_notation(notation)

        self.refresh_display(force_full_refresh=True)

    def set_show_highlights(self, show: bool) -> None:
        """
        Show or hide the reader's highlights.

        Hiding only stops them being drawn and read out: the words stay
        marked in the data, so they still follow the text through every
        split, merge and move, and they are still in a save and in an export.
        """

        self.show_highlights = bool(show)
        self.refresh_display(force_full_refresh=True)


    def set_review_sensitivity(self, sensitivity: str) -> None:
        """
        Choose how far up the confidence range to flag words.
        """

        if sensitivity not in REVIEW_SENSITIVITIES:
            return

        self.review_sensitivity = sensitivity

        if self.show_uncertain_words:
            self.refresh_display(force_full_refresh=True)

        self.update_flagged_count()


    def set_flagged_count_element(self, element) -> None:
        """
        Register the label that reports how many words are flagged.
        """

        self.flagged_count_element = element
        self.update_flagged_count()


    def update_flagged_count(self) -> None:
        """
        Refresh the flagged-word counter.

        Hidden outright while the marking is off rather than reporting zero:
        nothing is flagged by definition then, so the number says nothing
        and only adds another thing to read in the controls.
        """

        if self.flagged_count_element is None:
            return

        self.flagged_count_element.set_visibility(self.show_uncertain_words)

        if not self.show_uncertain_words:
            return

        self.flagged_count_element.set_text(f"{self.flagged_word_count()} flagged")


    @staticmethod
    def match_key(text: str) -> str:
        """
        Normalised form used to decide whether a token is still the word the
        model transcribed. Case and surrounding punctuation are ignored, so
        recasing a word or adding a comma does not discard its score.
        """

        return re.sub(r"^\W+|\W+$", "", text).casefold()


    def aligned_words(
        self, caption: SRTCaption, text: Optional[str] = None
    ) -> List[Optional[dict]]:
        """
        The transcribed word behind each word of a caption, in order.

        The caption text is aligned against the words the model actually
        transcribed, rather than paired off by position. Position alone breaks
        as soon as the text is edited: replacing a word would keep the entry
        that belonged to the old one, and inserting a word would shift every
        entry after it onto the wrong word.

        A token that no longer matches the word it came from returns None --
        it has no timing or confidence we can honestly attribute to it.

        Pass text to align something other than what the caption currently
        holds, such as the uncommitted value of an open text area.
        """

        source = caption.text if text is None else text
        tokens = [token for token in re.split(r"\s+", source) if token]
        aligned: List[Optional[dict]] = [None] * len(tokens)
        words = self.caption_words(caption)

        if not words or not tokens:
            return aligned

        # autojunk would treat repeated words as noise in long captions and
        # silently drop them from the alignment.
        matcher = SequenceMatcher(
            None,
            [self.match_key(token) for token in tokens],
            [self.match_key(word["t"]) for word in words],
            autojunk=False,
        )

        for tag, token_start, token_end, word_start, _ in matcher.get_opcodes():
            if tag != "equal":
                continue

            for offset in range(token_end - token_start):
                aligned[token_start + offset] = words[word_start + offset]

        return aligned


    def get_review_html(
        self, caption: SRTCaption, text: Optional[str] = None
    ) -> Optional[str]:
        """
        Caption text with the words worth reviewing, and the ones the reader
        has changed, marked up.

        Returns None when neither applies to anything in this caption.

        Both toggles are honoured here rather than at the call site, so that
        turning one on cannot bring the other's marking with it.
        """

        source = caption.text if text is None else text
        words = self.aligned_words(caption, source)

        if not words:
            return None

        # Keep the separators so line breaks and spacing survive the round trip.
        tokens = re.split(r"(\s+)", source)
        marked = False
        parts = []
        index = 0

        for token in tokens:
            if not token.strip():
                parts.append(html_escape(token).replace("\n", "<br>"))
                continue

            word = words[index] if index < len(words) else None
            index += 1

            flagged = self.show_uncertain_words and self.word_needs_review(word)
            edited = self.show_my_edits and self.token_is_edit(caption, index - 1)

            if not flagged and not edited:
                parts.append(html_escape(token))
                continue

            marked = True

            # One marking and one message per word: the score behind a flag is
            # not precise enough to grade flags against each other. The message
            # rides on a data attribute rather than title= so the tooltip is a
            # CSS box we can style; aria-label keeps it reachable for screen
            # readers.
            #
            # Flagged wins if a word is somehow both. They are no longer
            # exclusive by construction: one comes from the score the model gave
            # the word here, the other from the reader having changed it, and a
            # word worth a second look is the more useful thing to say.
            css, message = (
                ("review-word", REVIEW_TOOLTIP)
                if flagged
                else ("edit-word", EDIT_TOOLTIP)
            )
            attribute = "data-review" if flagged else "data-edit"

            parts.append(
                f'<span class="{css}" '
                f'{attribute}="{message}" '
                f'aria-label="{message}">{html_escape(token)}</span>'
            )

        return "".join(parts) if marked else None


    def review_runs(
        self,
        caption: SRTCaption,
        text: Optional[str] = None,
        per_word: bool = False,
        pauses: Optional[dict] = None,
    ) -> list:
        """
        A block's text split into runs, marking the words worth reviewing.

        Structured rather than marked up, so a client can render the marking
        itself. Nothing has to escape or unescape anything, and no HTML string
        built here can end up interpreted somewhere it should not be.

        Runs of unmarked text are merged by default, so a block with two
        flagged words is five runs rather than one per word.

        Every word becomes a run of its own in two cases. With per_word each
        one also carries its start and end, which is what lets a client follow
        the audio word by word. While the reader's own words are being marked,
        the split alone is needed: a word cannot be marked as changed part way
        through being typed unless it is already a run by itself.

        `pauses` is the marker to draw after a word, by the word's index
        (srt_pauses): the word is a run of its own and carries it as "pause",
        so the marker is drawn beside the text and never in it.

        Either way it costs one element per word, so neither is done unless
        something needs it.
        """

        source = caption.text if text is None else text

        if not source:
            return []

        # Hidden highlights and comments are not drawn: no run carries one,
        # so nothing is marked up for a screen reader either. They stay in
        # the caption.
        highlighted = caption.highlighted_words if self.show_highlights else ()
        commented = bool(caption.comments) and self.show_comments

        if (
            not self.show_uncertain_words
            and not self.show_my_edits
            and not per_word
            and not highlighted
            and not commented
            and not pauses
        ):
            return [{"t": source, "flag": False}]

        # A word has to be a run of its own before it can be marked at all, so
        # marking the reader's words needs the same split that following the
        # audio does. So does a highlight, while they are shown. Nor does a
        # comment.
        one_run_per_word = (
            per_word
            or self.show_my_edits
            or bool(highlighted)
            or commented
            or bool(pauses)
        )

        words = self.aligned_words(caption, source)
        runs: list = []
        plain: list = []
        index = 0

        def flush() -> None:
            if plain:
                runs.append({"t": "".join(plain), "flag": False})
                plain.clear()

        tokens = [token for token in re.split(r"(\s+)", source) if token]

        def is_highlighted(position: int) -> bool:
            return self.show_highlights and self.token_is_highlight(
                caption, position
            )

        def comment_of(position: Optional[int]) -> Optional[int]:
            if position is None or not self.show_comments:
                return None
            return self.comment_index_at(caption, position)

        # Which word each token is, so that the space between two highlighted
        # words can be drawn highlighted too: a passage reads as one marked
        # stretch, not a row of separate words.
        word_position = -1
        positions: list = []

        for token in tokens:
            if token.strip():
                word_position += 1
                positions.append(word_position)
            else:
                positions.append(None)

        for at, token in enumerate(tokens):
            if not token.strip():
                before = positions[at - 1] if at > 0 else None
                after = positions[at + 1] if at + 1 < len(tokens) else None

                # A line break is left unmarked: a highlight running out to the
                # edge of the block would draw a stub at the end of the line.
                # The same goes for a comment, and for the space between two
                # words that belong to different comments, which is in neither.
                inside = (
                    "\n" not in token
                    and before is not None
                    and after is not None
                )
                space: dict = {"t": token, "flag": False}

                if inside and is_highlighted(before) and is_highlighted(after):
                    space["hl"] = True

                note = comment_of(before) if inside else None

                if note is not None and note == comment_of(after):
                    space["cm"] = note

                if len(space) > 2:
                    flush()
                    runs.append(space)
                else:
                    plain.append(token)
                continue

            word = words[index] if index < len(words) else None
            index += 1
            # per_word bypasses the early return above, so the toggles have to
            # be honoured here too or words stay marked with them switched off.
            flagged = self.show_uncertain_words and self.word_needs_review(word)
            edited = self.show_my_edits and self.token_is_edit(caption, index - 1)
            marked = is_highlighted(index - 1)
            note = comment_of(index - 1)

            if (
                not one_run_per_word
                and not flagged
                and not edited
                and not marked
                and note is None
            ):
                plain.append(token)
                continue

            flush()
            run = {"t": token, "flag": flagged}

            # Only carried when true, like "edit".
            if marked:
                run["hl"] = True

            # Only carried when true, so a run reads the same as it always did
            # wherever nothing has been edited.
            if edited:
                run["edit"] = True

            # A pause after this word, text only: the component draws it
            # beside the word, and nothing of it is part of the text.
            if pauses and index - 1 in pauses:
                run["pause"] = pauses[index - 1]

            # A word in a comment says which one, and the first and last word
            # of it say so too -- the first carries the text, which is what a
            # screen reader is given, and the last is where the comment is
            # opened from. Only carried when there is one.
            if note is not None:
                comment = caption.comments[note]
                run["cm"] = note

                if index - 1 == min(comment.words):
                    run["cf"] = True
                    run["ct"] = comment.text

                if index - 1 == max(comment.words):
                    run["cl"] = True

            # Only a word still matching what the model transcribed has a
            # timing we can attribute to it; an edited word has none, and nor
            # has a word transcribed without one. Neither is ever lit up as the
            # word being played.
            if per_word and self.word_is_timed(word):
                run["s"] = word["s"]
                run["e"] = word["e"]

            runs.append(run)

        flush()

        return runs

    def review_backdrop_html(self, caption: SRTCaption, text: str) -> str:
        """
        Markup for the highlight layer behind an open text area.

        Always returns markup, even with nothing flagged: the layer has to
        mirror the text area character for character or the highlight boxes
        drift off their words.
        """

        markup = None

        if self.show_uncertain_words or self.show_my_edits:
            markup = self.get_review_html(caption, text)

        if markup is None:
            markup = html_escape(text).replace("\n", "<br>")

        # A trailing newline opens no line box, so without this the layer comes
        # up one line short of the text area.
        return f"{markup}<br>" if text.endswith("\n") else markup

