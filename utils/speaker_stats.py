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
Speaker statistics for a transcription (SUNET/scribe-ui#215).

Who spoke how much, worked out from what the editor already holds: the
paragraphs with their speakers, the word timings the transcription carries
and, where it is known, the length of the recording. Nothing is inferred
beyond that, nothing is stored and nothing is sent to the backend. Pure
functions, so the dialog and the export (and the tests) draw on the same
figures: the page only draws them.

The figures are estimates *derived from the transcription and its speaker
diarisation*, not measurements of the audio, and are said to be so wherever
they are shown (about_dialog(), about_file()). They describe; they do not assess anyone.

How it is worked out
--------------------

Turn
    A run of paragraphs by the same speaker. A paragraph is not a turn: the
    worker cuts a long turn into paragraphs of about fifty words, and a reader
    may split one by hand, and neither makes the speaker speak again.

Words
    The words of the paragraphs' text as it is now, split on white space (the
    same count as the editor's reading speed). A correction changes it.

Speaking time
    From the word timings where there are any: the stretches in which the
    speaker's words are timed, words SPEECH_GAP or less apart counted as one
    stretch (the same rule as the strip under the video, speech_runs()), so
    that a breath between two words is not taken out of the speaking. It
    follows the recording, not the edited text: deleting a word does not give
    the speaker time back. A paragraph with no timed word is counted from its
    own start and end, and the figures say which basis was used (`basis`).
    Time is counted once per speaker, so two paragraphs of one speaker that
    overlap do not count twice.

Overlapping speech
    Each speaker gets the whole of their time, so two people speaking at once
    are both counted for it. The time when more than one is speaking is worked
    out (`overlap_seconds`) but is *not shown* in the dialog or the files: the
    transcripts this site makes have one speaker per word, so it would
    nearly always read 0:00 and suggest that nobody spoke at the same time
    (see AGENTS.md for what is needed to show it). Speakers' shares of the
    speaking time are measured against the *sum* of the speakers' times, so
    they add up to 100 %.

Time without transcribed speech
    The length of the recording (or, where that is not known, the end of the
    last paragraph) less the time in which anyone speaks. It is named for
    what is measured, nothing transcribed, and not "silence": silence is in
    it, and so are music, noise and speech the model left out or did not
    catch.

Turn length
    From the first timed start to the last timed end of the turn, so a
    speaker's own pauses inside a turn are part of it.

Paragraphs with no speaker
    Counted under their own row (the key None, drawn as NO_SPEAKER_LABEL) and
    never dropped. The editor does not let a speaker be removed, so none are
    expected; this keeps the totals true if one ever is. The key is None and
    not the label, so a speaker someone has named "No speaker" is not
    mistaken for them.
"""

import csv
import io
import math
from dataclasses import dataclass, replace
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

from utils.settings import get_settings

# Words this close together, or closer, are one stretch of speech. The same figure
# as the strip under the video (SRTEditor.speech_runs), so the two agree.
SPEECH_GAP = 0.3

NO_SPEAKER_LABEL = "No speaker"

NBSP = " "

# What a reader needs to read the figures, in the site's words, under the
# heading "Notes" -- in two texts, since the dialog and a file are read in
# different places. What differs from one transcript to the next is in
# basis_notes().
ABOUT_HEADING = "Notes"


def service_name() -> str:
    """
    The service's full name, which is what a file says: it is read where
    the short form means nothing.
    """

    return get_settings().SERVICE_NAME


def about_dialog() -> Tuple[str, str]:
    """
    The two paragraphs of the dialog. Whoever reads them has just pressed the
    button, so it needs no name and no date, and "editing the text" is the
    editor beside it.
    """

    return (
        "These figures are calculated automatically from the transcript each "
        "time you open this window. They are estimates, not taken from the "
        "media itself, and mistakes in the transcript, such as a paragraph "
        "with the wrong speaker, carry over into them. They describe the "
        "transcript, not anyone's behaviour.",
        "Word counts are of the text as it is now, including any edits you "
        "have made. Editing the text does not change the speaking time.",
    )


def about_file(today: Optional[date] = None, edited: bool = False) -> Tuple[str, str]:
    """
    The two paragraphs of an exported file. A file is read where the dialog
    is not and long after it was made, so it names the service that made the
    figures and the day. It says the word counts are of the text *as edited*
    only where the text is known to have been edited (`edited`,
    text_was_edited()), and never speaks of "editing the text" (the reader of
    a file could take it to mean the file). `today` is for the tests.
    """

    name = service_name()
    day = (today or date.today()).isoformat()
    text = f"text as edited in {name}" if edited else "text"

    return (
        f"These figures were calculated automatically by {name} on {day}. "
        "They are estimates worked out from the transcript, not from the "
        "media itself. Mistakes in the transcript, such as a paragraph with "
        "the wrong speaker, carry over into them. They describe the "
        "transcript, not anyone's behaviour.",
        f"Word counts are of the {text} at the time of the export.",
    )


BASIS_WORDS = "words"
BASIS_PARAGRAPHS = "paragraphs"
BASIS_MIXED = "mixed"

# Said only where this transcript differs from the usual (basis_notes()).
BASIS_TEXT = {
    BASIS_WORDS: "",
    BASIS_PARAGRAPHS: (
        "This transcript has no word-level timestamps, so speaking time is "
        "taken from where each paragraph starts and ends, pauses inside it "
        "included."
    ),
    BASIS_MIXED: (
        "For some paragraphs the transcript has no word-level timestamps. "
        "Their speaking time is taken from where the paragraph starts and "
        "ends."
    ),
}

LENGTH_MEDIA = "media"
LENGTH_TRANSCRIPT = "transcript"

LENGTH_TEXT = {
    LENGTH_MEDIA: "",
    LENGTH_TRANSCRIPT: (
        "The length of the media is not known, so time without transcribed "
        "speech is counted up to the end of the last paragraph."
    ),
}

Interval = Tuple[float, float]


@dataclass(frozen=True)
class Row:
    """
    One speaker's figures. A share is a fraction of 1 and None where there
    is nothing to measure it against.
    """

    speaker: Optional[str]
    turns: int
    words: int
    seconds: float
    turn_seconds: float
    timed_turns: int
    turn_share: Optional[float]
    word_share: Optional[float]
    time_share: Optional[float]

    @property
    def label(self) -> str:
        return speaker_label(self.speaker)

    @property
    def words_per_turn(self) -> Optional[float]:
        return self.words / self.turns if self.turns else None

    @property
    def words_per_minute(self) -> Optional[float]:
        return self.words / (self.seconds / 60) if self.seconds > 0 else None

    @property
    def average_turn_seconds(self) -> Optional[float]:
        return self.turn_seconds / self.timed_turns if self.timed_turns else None


@dataclass(frozen=True)
class Statistics:
    """
    The whole transcript: a row per speaker, most speaking time first and
    paragraphs with no speaker last, and the totals.
    """

    rows: Tuple[Row, ...]
    turns: int
    words: int
    speaking_seconds: float
    overlap_seconds: float
    no_speech_seconds: float
    length_seconds: float
    length_basis: str
    basis: str
    untimed_paragraphs: int
    paragraphs: int
    # Whether the text is known to have been changed since it was read in
    # (text_was_edited()). False where that is not known: a file then says
    # only what it is sure of.
    edited: bool = False

    @property
    def speakers(self) -> int:
        """
        How many speakers there are, not counting paragraphs with none.
        """

        return sum(1 for row in self.rows if row.speaker is not None)

    @property
    def words_per_turn(self) -> Optional[float]:
        return self.words / self.turns if self.turns else None

    @property
    def words_per_minute(self) -> Optional[float]:
        return (
            self.words / (self.speaking_seconds / 60)
            if self.speaking_seconds > 0
            else None
        )

    @property
    def average_turn_seconds(self) -> Optional[float]:
        timed = sum(row.timed_turns for row in self.rows)

        return sum(row.turn_seconds for row in self.rows) / timed if timed else None


def speaker_key(speaker) -> Optional[str]:
    """
    The key a paragraph's speaker is counted under: the name as it is, or
    None for none -- a name that is empty or only white space, or not a name
    at all.
    """

    if isinstance(speaker, str) and speaker.strip():
        return speaker

    return None


def speaker_label(speaker: Optional[str]) -> str:
    """
    A speaker as drawn: their name, or NO_SPEAKER_LABEL for the key None.
    """

    return NO_SPEAKER_LABEL if speaker is None else speaker


def job_media_seconds(job) -> Optional[float]:
    """
    How long the recording is, in seconds, as the backend has it for a job
    (`transcribed_seconds`: the whole playing time, which is what is charged
    for), or None where there is no usable figure -- a job from before it was
    kept, a zero, or anything that is not a positive, finite number. A bulk
    export has no player to ask, as the editor page does. The figure is from
    the backend, so it is checked like the word payload is.
    """

    try:
        seconds = job.get("transcribed_seconds")
    except AttributeError:
        return None

    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        return None

    if not math.isfinite(seconds) or seconds <= 0:
        return None

    return float(seconds)


def _interval(start, end) -> Optional[Interval]:
    """
    A usable stretch of time, or None: both ends numbers, finite, and the
    end not before the start. The word payload comes from the backend, and
    float() accepts "inf" and "nan".
    """

    try:
        first, last = float(start), float(end)
    except (TypeError, ValueError):
        return None

    if not (math.isfinite(first) and math.isfinite(last)) or last < first:
        return None

    return first, last


def paragraph_intervals(caption, timed_words: Callable) -> Tuple[List[Interval], bool]:
    """
    When a paragraph is spoken, as stretches of time, and whether that is
    from its words: the timed words that belong to it, or, where it has none,
    its own start and end. Nothing for a paragraph with no usable timing.
    """

    found: List[Interval] = []

    for word in timed_words(caption) or ():
        if isinstance(word, dict) and "s" in word and "e" in word:
            spoken = _interval(word["s"], word["e"])

            if spoken:
                found.append(spoken)

    if found:
        return found, True

    own = _interval(caption.get_start_seconds(), caption.get_end_seconds())

    if own and own[1] > own[0]:
        return [own], False

    return [], False


def merge(intervals: Iterable[Interval], gap: float = SPEECH_GAP) -> List[Interval]:
    """
    Stretches of time joined where `gap` or less apart (or overlapping),
    in order.
    """

    merged: List[List[float]] = []

    for start, end in sorted(intervals):
        if merged and start - merged[-1][1] <= gap:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])

    return [(start, end) for start, end in merged]


def measure(intervals: Iterable[Interval]) -> float:
    return sum(end - start for start, end in intervals)


def coverage(by_speaker: Iterable[Sequence[Interval]]) -> Tuple[float, float]:
    """
    How much time is spoken in at all, and how much by more than one speaker
    at once, from each speaker's own merged stretches. Stretches that only
    touch do not overlap.
    """

    events: List[Tuple[float, int]] = []

    for intervals in by_speaker:
        for start, end in intervals:
            events.append((start, 1))
            events.append((end, -1))

    # At one moment an end comes before a start: a stretch that ends where
    # another begins is not an overlap.
    events.sort()

    active = 0
    spoken = 0.0
    overlapped = 0.0
    before = 0.0

    for moment, change in events:
        if active >= 1:
            spoken += moment - before

        if active >= 2:
            overlapped += moment - before

        active += change
        before = moment

    return spoken, overlapped


def share(part: float, whole: float) -> Optional[float]:
    return part / whole if whole > 0 else None


_START = object()


def speaker_statistics(
    captions: Sequence,
    timed_words: Callable = lambda caption: (),
    media_seconds: Optional[float] = None,
) -> Statistics:
    """
    The statistics for a transcription.

    `captions` are its paragraphs (speaker, text, start and end), in order.
    `timed_words(caption)` gives the timed words that belong to a paragraph
    (SRTEditor.caption_words), and nothing where there are none. `media_seconds`
    is the length of the recording where it is known.
    """

    order: List[Optional[str]] = []
    turns: Dict[Optional[str], int] = {}
    timed_turns: Dict[Optional[str], int] = {}
    turn_seconds: Dict[Optional[str], float] = {}
    words: Dict[Optional[str], int] = {}
    spoken: Dict[Optional[str], List[Interval]] = {}

    paragraphs = 0
    untimed = 0
    from_words = 0
    from_own = 0
    latest_end = 0.0

    turn_key: object = _START
    turn_start: Optional[float] = None
    turn_end: Optional[float] = None

    def close() -> None:
        if turn_start is not None and turn_end is not None:
            timed_turns[turn_key] = timed_turns.get(turn_key, 0) + 1
            turn_seconds[turn_key] = turn_seconds.get(turn_key, 0.0) + (
                turn_end - turn_start
            )

    for caption in captions:
        key = speaker_key(caption.speaker)
        paragraphs += 1

        if key not in turns:
            order.append(key)
            turns[key] = 0
            words[key] = 0
            spoken[key] = []

        # A new turn begins where the speaker changes.
        if turn_key is _START or key != turn_key:
            if turn_key is not _START:
                close()

            turns[key] += 1
            turn_key = key
            turn_start = turn_end = None

        words[key] += len((caption.text or "").split())

        intervals, from_word_times = paragraph_intervals(caption, timed_words)

        if not intervals:
            untimed += 1
            continue

        if from_word_times:
            from_words += 1
        else:
            from_own += 1

        spoken[key].extend(intervals)

        first = min(start for start, _ in intervals)
        last = max(end for _, end in intervals)
        latest_end = max(latest_end, last)
        turn_start = first if turn_start is None else min(turn_start, first)
        turn_end = last if turn_end is None else max(turn_end, last)

    if turn_key is not _START:
        close()

    merged = {key: merge(spoken[key]) for key in order}
    seconds = {key: measure(merged[key]) for key in order}
    speaking = sum(seconds.values())
    covered, overlapped = coverage(merged.values())

    total_turns = sum(turns.values())
    total_words = sum(words.values())

    # The length the time without speech is taken from.
    media = None

    if media_seconds is not None:
        known = _interval(0, media_seconds)
        media = known[1] if known and known[1] > 0 else None

    if media is not None:
        length, length_basis = max(media, latest_end), LENGTH_MEDIA
    else:
        length, length_basis = latest_end, LENGTH_TRANSCRIPT

    if from_words and from_own:
        basis = BASIS_MIXED
    elif from_own:
        basis = BASIS_PARAGRAPHS
    else:
        basis = BASIS_WORDS

    rows = [
        Row(
            speaker=key,
            turns=turns[key],
            words=words[key],
            seconds=seconds[key],
            turn_seconds=turn_seconds.get(key, 0.0),
            timed_turns=timed_turns.get(key, 0),
            turn_share=share(turns[key], total_turns),
            word_share=share(words[key], total_words),
            time_share=share(seconds[key], speaking),
        )
        for key in order
    ]

    # Most speaking time first (then most words, then who spoke first), and
    # paragraphs with no speaker last wherever they come.
    position = {key: at for at, key in enumerate(order)}
    rows.sort(
        key=lambda row: (
            row.speaker is None,
            -row.seconds,
            -row.words,
            position[row.speaker],
        )
    )

    return Statistics(
        rows=tuple(rows),
        turns=total_turns,
        words=total_words,
        speaking_seconds=speaking,
        overlap_seconds=overlapped,
        no_speech_seconds=max(0.0, length - covered),
        length_seconds=length,
        length_basis=length_basis,
        basis=basis,
        untimed_paragraphs=untimed,
        paragraphs=paragraphs,
    )


def editor_statistics(editor) -> Statistics:
    """
    The statistics for what an editor holds now: its paragraphs as they have
    been corrected, with the word timings and the length of the recording it
    has, if any.
    """

    stats = speaker_statistics(
        editor.captions,
        editor.caption_words,
        getattr(editor, "media_seconds", None),
    )

    return replace(stats, edited=text_was_edited(editor))


def text_was_edited(editor) -> bool:
    """
    Whether the text is known to have been changed since it was read in: a
    word the reader marked as edited (what the editor records, and what a save
    keeps), or the words now not being the words that were read in -- which
    also finds a word that was only taken away, since that leaves no mark.
    False where neither is known to hold, including where no record of what
    was read in exists, so that the answer is never a claim of an edit that
    may not have been made.
    """

    if any(getattr(caption, "edited_words", None) for caption in editor.captions):
        return True

    loaded = getattr(editor, "loaded_words", None)

    if loaded is None:
        return False

    now = [word for caption in editor.captions for word in caption.text.split()]

    return now != loaded


# -- How the figures are written ---------------------------------------------


def _half_up(value: float, decimals: int) -> str:
    quantum = Decimal(1).scaleb(-decimals)

    return str(Decimal(repr(float(value))).quantize(quantum, rounding=ROUND_HALF_UP))


def percent(fraction: Optional[float]) -> str:
    """
    A share as a percentage with one decimal ("42.3 %"), or a dash where there
    is nothing to measure it against.
    """

    if fraction is None:
        return "–"

    return f"{_half_up(fraction * 100, 1)}{NBSP}%"


def _grouped(text: str) -> str:
    """
    A written number with its thousands set apart by a space that does not
    break ("6\u00a0000", "1\u00a0234.5"): the site's way (the activity overview),
    and the same in every language the page may be read in, since a comma
    is a decimal point to some of its readers. The decimals are untouched.
    """

    sign = "-" if text.startswith("-") else ""
    whole, point, fraction = text.lstrip("-").partition(".")

    return f"{sign}{int(whole):,}".replace(",", NBSP) + point + fraction


def integer(value: int) -> str:
    """
    A whole number as the page writes it: "84", "6\u00a0000".
    """

    return _grouped(str(int(value)))


def number(value: Optional[float], decimals: int = 1) -> str:
    """
    A figure with the given decimals, half up, thousands set apart, or a dash.
    """

    if value is None:
        return "–"

    return _grouped(_half_up(value, decimals))


def clock(seconds: Optional[float]) -> str:
    """
    A duration as a player shows it: "3:07", or "1:02:03" from an hour.
    """

    if seconds is None:
        return "–"

    total = max(0, int(round(seconds)))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)

    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"

    return f"{minutes}:{secs:02d}"


def count(value: int, noun: str) -> str:
    """
    "1 turn", "3 turns".
    """

    return f"{integer(value)}{NBSP}{noun}" if value == 1 else f"{integer(value)}{NBSP}{noun}s"


# A share's header keeps its "%" with the word before it: a header that wraps
# must not leave the sign alone on a line.
TABLE_HEADERS = (
    "Speaker",
    "Turns",
    f"Turns,{NBSP}%",
    "Words",
    f"Words,{NBSP}%",
    "Words per turn",
    "Speaking time",
    f"Speaking time,{NBSP}%",
    "Words per minute",
    "Average turn length",
)


def figures(row: Row) -> list:
    """
    A speaker's figures in the order of the table's columns, as numbers.
    """

    return [
        row.turns,
        row.turn_share,
        row.words,
        row.word_share,
        row.words_per_turn,
        row.seconds,
        row.time_share,
        row.words_per_minute,
        row.average_turn_seconds,
    ]


def whole_transcript(stats: Statistics) -> Row:
    """
    The whole transcript as one more row, for the last line of a table: every
    share is the whole of it, or nothing where there is nothing to measure.
    """

    return Row(
        speaker="All speakers",
        turns=stats.turns,
        words=stats.words,
        seconds=stats.speaking_seconds,
        turn_seconds=sum(row.turn_seconds for row in stats.rows),
        timed_turns=sum(row.timed_turns for row in stats.rows),
        turn_share=1.0 if stats.turns else None,
        word_share=1.0 if stats.words else None,
        time_share=1.0 if stats.speaking_seconds > 0 else None,
    )


def table_rows(stats: Statistics) -> List[List[str]]:
    """
    The table for a person: a row per speaker and one for the whole
    transcript. Every cell is text; the first is a name and is not to be
    taken for markup by whatever draws it.
    """

    def cells(row: Row) -> List[str]:
        return [
            row.label,
            integer(row.turns),
            percent(row.turn_share),
            integer(row.words),
            percent(row.word_share),
            number(row.words_per_turn),
            clock(row.seconds),
            percent(row.time_share),
            number(row.words_per_minute, 0),
            clock(row.average_turn_seconds),
        ]

    return [cells(row) for row in stats.rows] + [cells(whole_transcript(stats))]


def length_line(stats: Statistics) -> Tuple[str, str]:
    """
    The length the time without transcribed speech is measured against, as
    (name, value): the media's where it is known, otherwise where the last
    paragraph ends, and said so.
    """

    if stats.length_basis == LENGTH_MEDIA:
        return ("Media length", clock(stats.length_seconds))

    return ("Transcript ends at", clock(stats.length_seconds))


def totals_lines(stats: Statistics) -> List[Tuple[str, str]]:
    """
    The figures that belong to the whole transcript and not to a speaker, as
    (name, value) pairs.
    """

    return [
        ("Speakers", integer(stats.speakers)),
        ("Paragraphs", integer(stats.paragraphs)),
        ("Time without transcribed speech", clock(stats.no_speech_seconds)),
        length_line(stats),
    ]


def basis_notes(stats: Statistics) -> List[str]:
    """
    What a reader of this transcript's figures needs to be told beyond the
    usual (about_dialog(), about_file()): speaking time taken from the paragraphs where words have
    no timing, paragraphs with no timing at all, and a length that is the
    transcript's and not the media's. None for a transcript with word timings
    and a known media length.
    """

    lines = [BASIS_TEXT[stats.basis]] if BASIS_TEXT[stats.basis] else []

    if stats.untimed_paragraphs == 1:
        lines.append("1 paragraph has no start or end time, so it is left out of all time figures.")
    elif stats.untimed_paragraphs:
        lines.append(
            f"{integer(stats.untimed_paragraphs)} paragraphs have no start or end "
            "time, so they are left out of all time figures."
        )

    if LENGTH_TEXT[stats.length_basis]:
        lines.append(LENGTH_TEXT[stats.length_basis])

    return lines


def notes(stats: Statistics) -> List[str]:
    """
    What a reader of a file needs to know to read the figures: what they are
    (about_file()), where this transcript is not the usual, the basis they
    rest on and what is left out (basis_notes()), then how to read the word
    counts and shares. The dialog has its own text.
    """

    first, second = about_file(edited=stats.edited)

    return [first, *basis_notes(stats), second]


def summary_sentence(stats: Statistics) -> str:
    """
    The top of the dialog: how many speakers, turns and words, and who
    spoke most.
    """

    if not stats.paragraphs:
        return "There is nothing in the transcript to count."

    parts = [
        f"{count(stats.speakers, 'speaker')}, "
        f"{count(stats.turns, 'turn')} and {count(stats.words, 'word')}."
    ]

    if stats.speaking_seconds > 0 and stats.rows:
        top = stats.rows[0]
        parts.append(
            f"Most active speaker: {top.label}, with {clock(top.seconds)} of "
            f"speaking time{NBSP}({percent(top.time_share)})."
        )

    return " ".join(parts)


# -- Export -------------------------------------------------------------------

# A cell that starts with one of these is a formula to a spreadsheet.
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r")


def csv_cell(value) -> str:
    """
    A text for a CSV cell that a spreadsheet will not take for a formula: a
    speaker's name is typed by the reader, and "=HYPERLINK(...)" is a name
    like any other. A single quote in front is what spreadsheets show as
    nothing and treat as "this is text".
    """

    text = str(value)

    return "'" + text if text.startswith(FORMULA_STARTS) else text


def statistics_csv(stats: Statistics) -> str:
    """
    The statistics as a CSV file, for the file beside an export: the table
    (numbers, no units or non-breaking spaces, so a spreadsheet reads them),
    then the figures of the whole transcript, then the notes. Names go
    through csv_cell().
    """

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")

    writer.writerow(
        [
            "Speaker",
            "Turns",
            "Turns (share)",
            "Words",
            "Words (share)",
            "Words per turn",
            "Speaking time (s)",
            "Speaking time (share)",
            "Words per minute",
            "Average turn length (s)",
        ]
    )

    def plain(value: Optional[float], decimals: int) -> str:
        return "" if value is None else _half_up(value, decimals)

    def line(row: Row) -> None:
        writer.writerow(
            [
                csv_cell(row.label),
                row.turns,
                plain(row.turn_share, 4),
                row.words,
                plain(row.word_share, 4),
                plain(row.words_per_turn, 1),
                plain(row.seconds, 1),
                plain(row.time_share, 4),
                plain(row.words_per_minute, 0),
                plain(row.average_turn_seconds, 1),
            ]
        )

    for row in stats.rows:
        line(row)

    line(whole_transcript(stats))

    writer.writerow([])
    writer.writerow(["Measure", "Value"])
    writer.writerow(["Speakers", stats.speakers])
    writer.writerow(["Paragraphs", stats.paragraphs])
    writer.writerow(["Paragraphs with no timing", stats.untimed_paragraphs])
    writer.writerow(
        ["Time without transcribed speech (s)", plain(stats.no_speech_seconds, 1)]
    )
    writer.writerow(["Length (s)", plain(stats.length_seconds, 1)])
    writer.writerow(["Speaking time basis", stats.basis])
    writer.writerow(["Length basis", stats.length_basis])

    writer.writerow([])
    writer.writerow(["Note"])

    for line_of_text in notes(stats):
        # Plain spaces: a file for a spreadsheet has no use for the page's
        # non-breaking ones.
        writer.writerow([line_of_text.replace(NBSP, " ")])

    return out.getvalue()


STATISTICS_TITLE = "Speaker statistics"


def statistics_title(filename: Optional[str] = None) -> str:
    """
    The heading of the statistics in an export: "Speaker statistics for" and
    the name of the file the transcript is of, so that a page of statistics
    on its own says what it is about. Just the title where no name is known.
    The name is whatever a person called the file, so any run of white space
    in it, a line break included, becomes one space: the heading is one line.
    """

    name = " ".join(str(filename).split()) if filename else ""

    return f"{STATISTICS_TITLE} for {name}" if name else STATISTICS_TITLE


def statistics_text(stats: Statistics, filename: Optional[str] = None) -> str:
    """
    The statistics as plain text, to be put into a text export: a heading
    (statistics_title), one block per speaker, the whole transcript and the
    notes. Written as lines and not as a table, since a text file has no
    columns to keep.
    """

    out = [statistics_title(filename), ""]

    for row in stats.rows:
        out.append(row.label)
        out.append(f"  Turns: {integer(row.turns)} ({percent(row.turn_share)})")
        out.append(f"  Words: {integer(row.words)} ({percent(row.word_share)})")
        out.append(f"  Words per turn: {number(row.words_per_turn)}")
        out.append(
            f"  Speaking time: {clock(row.seconds)} ({percent(row.time_share)})"
        )
        out.append(f"  Words per minute: {number(row.words_per_minute, 0)}")
        out.append(f"  Average turn length: {clock(row.average_turn_seconds)}")
        out.append("")

    out.append("All speakers")

    for name, value in totals_lines(stats):
        out.append(f"  {name}: {value}")

    out.append(f"  Turns: {integer(stats.turns)}")
    out.append(f"  Words: {integer(stats.words)}")
    out.append(f"  Speaking time: {clock(stats.speaking_seconds)}")
    out.append("")
    out.append(ABOUT_HEADING)

    for line_of_text in notes(stats):
        out.append(f"  {line_of_text}")

    return "\n".join(out)
