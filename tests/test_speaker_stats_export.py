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
Speaker statistics in an export (#215): where they go for each format, that
they are off unless asked for, that a name cannot break the document or the
spreadsheet, and that what is saved is not touched. The dialog's own wiring is
checked from the source, as the page's other tests do.
"""

import csv
import io
import pathlib
import re

import pytest

from utils.caption import SRTCaption
from utils.speaker_stats import (
    ABOUT_HEADING,
    TABLE_HEADERS,
    editor_statistics,
    job_media_seconds,
    notes,
    statistics_text,
    statistics_title,
    table_rows,
    totals_lines,
)
from utils.srt import SRTEditor
from utils.srt_export import (
    STATISTICS_BESIDE,
    STATISTICS_EMBEDDED,
    STATISTICS_FORMATS,
    RTF_NAME_MINIMUM,
    RTF_TEXT_WIDTH,
    STATISTICS_SUFFIX,
    rtf_column_widths,
    rtf_even_widths,
    rtf_statistics,
    rtf_table_row,
    rtf_width,
    rtf_text,
    statistics_file_name,
    statistics_note,
    statistics_sidecar,
)

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCE = (ROOT / "utils" / "srt_export.py").read_text()


def make_editor(speakers=("Speaker 1", "Speaker 2", "Speaker 1"), data_format="txt"):
    editor = SRTEditor("id", data_format, "f")
    editor.data_format = data_format

    spans = [(0.0, 4.0), (4.0, 5.0), (5.0, 9.0)]
    texts = ["Hello there my friend.", "Hi.", "How are you today."]

    for index, (speaker, text, (start, end)) in enumerate(zip(speakers, texts, spans)):
        editor.captions.append(
            SRTCaption(
                index + 1,
                editor.seconds_to_timestamp(start),
                editor.seconds_to_timestamp(end),
                text,
                speaker=speaker,
            )
        )

    return editor


def rtf(editor, **kwargs):
    return editor.export_rtf(True, True, False, "both", "srt", **kwargs)


class TestWhichFormats:
    def test_text_and_rtf_carry_them_and_the_data_formats_have_a_file_beside(self):
        assert STATISTICS_EMBEDDED == ("txt", "rtf")
        assert STATISTICS_BESIDE == ("json", "csv", "tsv")
        assert set(STATISTICS_FORMATS) == {"txt", "rtf", "json", "csv", "tsv"}

    def test_subtitles_have_no_place_for_them(self):
        assert "srt" not in STATISTICS_FORMATS and "vtt" not in STATISTICS_FORMATS


class TestTheNote:
    @pytest.mark.parametrize("fmt", STATISTICS_EMBEDDED)
    def test_a_document_says_the_end(self, fmt):
        assert statistics_note(fmt, False, "talk") == "Added at the end of the document."

    @pytest.mark.parametrize("fmt", STATISTICS_BESIDE)
    def test_a_data_format_names_the_file_and_the_zip(self, fmt):
        note = statistics_note(fmt, False, "talk")

        assert "talk.speaker-statistics.csv" in note and "ZIP" in note

    def test_a_bulk_export_says_nothing_of_how_it_is_worked_out(self):
        # It fetches each file's word timings and the length of each
        # recording, so there is nothing to say that is not so for one file;
        # where a job has no timings or no length, its file says so.
        note = statistics_note("txt", True, "talk")

        assert note == statistics_note("txt", False, "talk")
        assert "paragraph" not in note and "lengths" not in note

    def test_a_bulk_export_does_not_name_one_file(self):
        assert "talk" not in statistics_note("json", True, "talk")


class TestTheFileName:
    def test_the_name_without_its_extension_and_the_suffix(self):
        assert statistics_file_name("talk.json", set()) == "talk.speaker-statistics.csv"
        assert STATISTICS_SUFFIX == ".speaker-statistics.csv"

    def test_a_name_that_is_taken_gets_a_number(self):
        taken = {"talk.speaker-statistics.csv"}

        assert statistics_file_name("talk.csv", taken) == "talk.speaker-statistics_2.csv"

    def test_and_the_next_a_higher_one(self):
        taken = {"talk.speaker-statistics.csv", "talk.speaker-statistics_2.csv"}

        assert statistics_file_name("talk.csv", taken) == "talk.speaker-statistics_3.csv"

    def test_a_file_that_is_called_the_same_is_not_overwritten_in_a_zip(self):
        # A transcript named "talk.speaker-statistics", exported as CSV, is
        # "talk.speaker-statistics.csv" -- the name the statistics of "talk"
        # would take.
        taken = {"talk.speaker-statistics.csv"}

        name, _ = statistics_sidecar(make_editor(), "talk.csv", taken)

        assert name not in taken

    def test_a_dot_in_the_name_keeps_its_stem(self):
        assert statistics_file_name("meeting.2026.txt", set()) == "meeting.2026.speaker-statistics.csv"


class TestTheSidecar:
    def test_it_is_the_statistics_as_csv_bytes(self):
        editor = make_editor()

        name, content = statistics_sidecar(editor, "talk.json", set())
        rows = list(csv.reader(io.StringIO(content.decode("utf-8"))))

        assert name == "talk.speaker-statistics.csv"
        assert rows[0][0] == "Speaker" and rows[1][0] == "Speaker 1"
        assert isinstance(content, bytes)

    def test_a_name_that_is_a_formula_is_text(self):
        editor = make_editor(speakers=('=HYPERLINK("http://x")', "+1", "@sum"))

        _, content = statistics_sidecar(editor, "talk.csv", set())
        first_column = [row[0] for row in csv.reader(io.StringIO(content.decode("utf-8"))) if row][1:4]

        assert all(cell.startswith("'") for cell in first_column), first_column


class TestRtf:
    def test_not_in_it_unless_asked_for(self):
        editor = make_editor()

        assert "Speaker statistics" not in rtf(editor)
        assert "Speaker statistics" not in rtf(editor, statistics=False)

    def test_what_is_asked_for_is_a_section_at_the_end(self):
        editor = make_editor()

        out = rtf(editor, statistics=True)

        assert out.endswith("}")
        assert out.index("Hello") < out.index("Speaker statistics")
        assert r"{\noproof \page \pard" in out
        assert r"{\b Speaker statistics for f}\par" in out

    def test_the_text_before_it_is_what_it_was(self):
        editor = make_editor()

        plain = rtf(editor)
        with_it = rtf(editor, statistics=True)

        assert with_it.startswith(plain[:-1])

    def test_every_brace_is_matched(self):
        editor = make_editor(speakers=("A{b}", "C\\d", "A{b}"))

        out = rtf(editor, statistics=True)
        opened = len(re.findall(r"(?<!\\)\{", out))
        closed = len(re.findall(r"(?<!\\)\}", out))

        assert opened == closed

    def test_a_name_with_rtf_characters_is_escaped(self):
        editor = make_editor(speakers=("A{b}", "C\\d", "A{b}"))

        section = rtf(editor, statistics=True)
        section = section[section.index("Speaker statistics") :]

        assert r"A\{b\}" in section and r"C\\d" in section

    def test_a_name_outside_ascii_is_a_unicode_escape(self):
        editor = make_editor(speakers=("Åsa", "Örjan", "Åsa"))

        section = rtf(editor, statistics=True)
        section = section[section.index("Speaker statistics") :]

        assert "Åsa" not in section and r"\u197?sa" in section

    def test_it_is_all_ascii_like_the_rest_of_the_document(self):
        editor = make_editor(speakers=("Åsa", "Örjan", "Åsa"))

        assert rtf(editor, statistics=True).isascii()

    def test_subtitles_never_carry_them(self):
        editor = make_editor(data_format="srt")

        assert "Speaker statistics" not in rtf(editor, statistics=True)

    def test_the_section_is_left_out_of_the_spelling_check(self):
        out = rtf_statistics(editor_statistics(make_editor()))

        assert out.startswith(r"{\noproof ") and out.endswith("}")

    def test_it_starts_a_page_of_its_own(self):
        out = rtf(make_editor(), statistics=True)
        start = out.index(r"{\noproof ")
        section = out[start:]

        # One hard break, right before the title, none anywhere else. It is
        # \page and not \pagebb, which LibreOffice leaves out.
        assert len(re.findall(r"\\page(?![a-z])", out)) == 1
        assert section.startswith(r"{\noproof \page \pard")
        assert section.index(r"\page ") < section.index("Speaker statistics")
        assert r"\pagebb" not in out

    def test_the_heading_names_the_file(self):
        editor = make_editor()
        editor.filename = "Sample interview.mp4"

        out = rtf(editor, statistics=True)

        assert r"{\b Speaker statistics for Sample interview.mp4}\par" in out

    def test_without_a_name_it_is_the_title_alone(self):
        out = rtf_statistics(editor_statistics(make_editor()))

        assert r"{\b Speaker statistics}\par" in out
        assert "Speaker statistics for" not in out

    def test_the_name_of_the_file_is_escaped_like_any_text(self):
        editor = make_editor()
        editor.filename = "Åsa {intervju}\\1.mp4"

        out = rtf(editor, statistics=True)
        section = out[out.index(r"{\noproof ") :]

        assert r"Speaker statistics for \u197?sa \{intervju\}\\1.mp4}" in section
        assert out.isascii()
        assert len(re.findall(r"(?<!\\)\{", out)) == len(re.findall(r"(?<!\\)\}", out))

    def test_the_name_is_one_line_in_the_heading(self):
        editor = make_editor()
        editor.filename = "a\r\n b\t.mp4"

        out = rtf(editor, statistics=True)

        assert r"{\b Speaker statistics for a b .mp4}\par" in out

    def test_it_is_marked_as_english(self):
        out = rtf_statistics(editor_statistics(make_editor()))

        assert r"\lang2057" in out

    def test_the_title_is_bold_and_the_figures_are_tables(self):
        out = rtf_statistics(editor_statistics(make_editor()))

        assert r"{\b Speaker statistics}\par" in out
        assert r"\trowd" in out and r"\intbl" in out
        assert r"\line" not in out

    def test_the_table_has_the_dialogs_headers_and_cells(self):
        stats = editor_statistics(make_editor())
        out = rtf_statistics(stats)

        for header in TABLE_HEADERS:
            assert r"{\b " + rtf_text(header) + "}" in out, header

        for cells in table_rows(stats):
            for cell in cells:
                assert rtf_text(cell) in out, cell

    def test_the_figures_of_the_whole_transcript_are_a_table_too(self):
        stats = editor_statistics(make_editor())
        out = rtf_statistics(stats)
        rows = out.split(r"\row ")
        names = [name for name, _ in totals_lines(stats)]
        values = [value for _, value in totals_lines(stats)]
        header = rows[len(table_rows(stats)) + 1]
        figures = rows[len(table_rows(stats)) + 2]

        # What they are in a header row, the figures in the row under it.
        for name in names:
            assert r"{\b " + rtf_text(name) + r"}\cell" in header, name

        for value in values:
            assert rtf_text(value) + r"\cell" in figures, value

        assert header.count(r"\cell ") == figures.count(r"\cell ") == len(names)

    def test_the_notes_are_there(self):
        stats = editor_statistics(make_editor())
        out = rtf_statistics(stats)

        assert r"{\b " + rtf_text(ABOUT_HEADING) + "}" in out

        for line in notes(stats):
            assert rtf_text(line) in out, line

    def test_a_row_for_each_line_of_the_tables(self):
        stats = editor_statistics(make_editor())
        out = rtf_statistics(stats)

        # The header, a row per speaker and the whole transcript, and the
        # second table's header and its row of figures.
        assert out.count(r"\row ") == 1 + len(table_rows(stats)) + 2
        assert out.count(r"\trhdr") == 2

    def test_the_whole_transcript_is_the_bold_row(self):
        stats = editor_statistics(make_editor())
        out = rtf_statistics(stats)
        rows = out.split(r"\row ")[:-1]
        speakers = len(table_rows(stats)) - 1

        # rows[0] is the header; then a row per speaker, then the whole.
        for cell in table_rows(stats)[-1]:
            assert r"{\b " + rtf_text(cell) + "}" in rows[speakers + 1], cell

        for row in rows[1 : speakers + 1]:
            assert r"{\b " not in row.split(r"\cellx")[-1]

    def test_a_table_is_kept_in_one_piece_but_its_last_row(self):
        stats = editor_statistics(make_editor())
        out = rtf_statistics(stats)
        rows = out.split(r"\row ")[:-1]

        assert r"\keepn" in rows[0]
        assert r"\keepn" not in rows[len(table_rows(stats))]

    def test_a_paragraph_stands_between_the_tables_and_after_them(self):
        out = rtf_statistics(editor_statistics(make_editor()))

        assert out.count(r"\row \pard\fs12\sb0\sa0\par ") == 2

    def test_a_row_names_only_the_line_it_has(self):
        # The other sides as none, and padding for each cell, made Word draw
        # a grid and cut the figures; Pages did not respect them either.
        out = rtf_statistics(editor_statistics(make_editor()))

        assert "brdrnil" not in out and r"\trpadd" not in out and r"\clpad" not in out
        assert r"\clbrdrb" in out and r"\clbrdrt" in out
        assert r"\clbrdrl" not in out and r"\clbrdrr" not in out

    def test_a_row_can_be_left_aligned_throughout(self):
        row = rtf_table_row(["a", "b"], (100, 100), right=False)

        assert r"\qr" not in row and row.count(r"\ql") == 2
        assert r"\qr" in rtf_table_row(["a", "b"], (100, 100))

    def test_a_row_has_a_cell_for_each_column(self):
        out = rtf_statistics(editor_statistics(make_editor()))

        for row in out.split(r"\row ")[:-1]:
            assert row.count(r"\cell ") == row.count(r"\cellx")

    def test_the_tables_keep_inside_the_text(self):
        stats = editor_statistics(make_editor())
        out = rtf_statistics(stats)

        assert max(int(n) for n in re.findall(r"\\cellx(\d+)", out)) <= RTF_TEXT_WIDTH <= 8640
        assert sum(rtf_even_widths(4)) <= RTF_TEXT_WIDTH
        assert len(rtf_column_widths(list(TABLE_HEADERS), table_rows(stats))) == len(TABLE_HEADERS)


class TestColumnWidths:
    """
    The figures' columns are as wide as what is in them, and the speaker's
    name has the rest.
    """

    def widths(self, rows, headers=TABLE_HEADERS):
        return rtf_column_widths(list(headers), rows)

    def rows(self, name="SPEAKER_01", figures=None):
        figures = figures or ["14", "32.6\u00a0%", "554", "39.6\u00a0%", "39.6", "3:53", "39.6\u00a0%", "143", "0:17"]
        return [[name, *figures], ["All speakers", *figures]]

    def test_they_fill_the_text_exactly(self):
        widths = self.widths(self.rows())

        assert sum(widths) == RTF_TEXT_WIDTH

    def test_the_name_has_most_of_it(self):
        widths = self.widths(self.rows())

        assert widths[0] > max(widths[1:]) * 2

    def test_a_narrow_figure_has_a_narrower_column_than_a_wide_one(self):
        small = self.widths(self.rows())
        big = self.widths(self.rows(figures=["14", "32.6\u00a0%", "1\u00a0234\u00a0567", "39.6\u00a0%", "39.6", "3:53", "39.6\u00a0%", "143", "0:17"]))

        # "Words" is the third column (index 3): its column grows with the
        # figure and the name's shrinks by what the others gain.
        assert big[3] > small[3]
        assert big[0] < small[0]

        for column in (1, 2, 4, 5, 6, 7, 8, 9):
            assert big[column] == small[column]

    def test_every_column_is_wide_enough_for_its_widest_cell(self):
        rows = self.rows(figures=["1\u00a0234", "100.0\u00a0%", "13\u00a0905", "100.0\u00a0%", "35.2", "1:37:20", "100.0\u00a0%", "143", "0:15"])
        widths = self.widths(rows)

        for column in range(1, len(TABLE_HEADERS)):
            for row in rows:
                assert rtf_width(row[column], 7.5) <= widths[column], (column, row[column])

            for word in TABLE_HEADERS[column].split(" "):
                assert rtf_width(word, 7) <= widths[column], (column, word)

    def test_a_header_may_break_between_words_so_it_is_sized_by_its_widest_word(self):
        widths = self.widths(self.rows())

        # "Words per minute" is as wide as "minute" asks, not as the whole.
        assert widths[8] < rtf_width("Words per minute", 7)

    def test_the_name_is_never_left_less_than_the_minimum(self):
        rows = self.rows(figures=["9" * 12] * 9)
        widths = self.widths(rows)

        assert widths[0] >= RTF_NAME_MINIMUM
        assert sum(widths) == RTF_TEXT_WIDTH
        assert all(width > 0 for width in widths)

    def test_the_closing_row_is_bold_and_so_wider(self):
        def rows(first, second):
            def row(words):
                return ["A", "1", "1", words, "1", "1", "1", "1", "1", "1"]

            return [row(first), row(second)]

        figure = "12\u00a0345\u00a0678"
        in_a_speaker = self.widths(rows(figure, "1"))
        in_the_closing = self.widths(rows("1", figure))

        # The same figure takes more room in the bold row.
        assert in_the_closing[3] > in_a_speaker[3]

    def test_the_width_of_a_text_is_an_estimate_that_is_high_for_wide_letters(self):
        assert rtf_width("W" * 10, 7.5) > rtf_width("i" * 10, 7.5)
        assert rtf_width("", 7.5) == 0


class TestTheHeading:
    def test_it_names_the_file(self):
        assert statistics_title("Sample interview.mp4") == "Speaker statistics for Sample interview.mp4"

    def test_it_is_the_title_alone_where_no_name_is_known(self):
        for name in (None, "", "   "):
            assert statistics_title(name) == "Speaker statistics", repr(name)

    def test_white_space_in_a_name_is_one_space(self):
        assert statistics_title("a\nb\r\n\tc.mp4") == "Speaker statistics for a b c.mp4"

    def test_a_text_export_has_it_as_its_first_line(self):
        stats = editor_statistics(make_editor())

        assert statistics_text(stats, "Sample interview.mp4").split("\n")[0] == (
            "Speaker statistics for Sample interview.mp4"
        )
        assert statistics_text(stats).split("\n")[0] == "Speaker statistics"


class TestWhatIsSaved:
    def test_the_json_that_is_saved_has_no_statistics(self):
        # export_json() is also what a transcript is saved as: nothing may
        # be added to it.
        data = make_editor().export_json()

        assert set(data) == {"segments", "speaker_count", "full_transcription", "preserve_segments"}
        assert "statistics" not in str(data).lower()

    def test_counting_does_not_change_the_captions(self):
        editor = make_editor()
        before = [(c.speaker, c.text, c.start_time, c.end_time) for c in editor.captions]

        editor_statistics(editor)
        rtf(editor, statistics=True)

        assert before == [(c.speaker, c.text, c.start_time, c.end_time) for c in editor.captions]


class TestTheDialog:
    def test_it_is_off_unless_asked_for(self):
        assert re.search(r'ui\.checkbox\(\s*"Include speaker statistics", value=False\s*\)', SOURCE)

    def test_it_is_for_transcriptions_only(self):
        assert re.search(r'if self\.data_format != "srt":\n\s+stats_section = ', SOURCE)

    def test_its_note_is_the_checkboxs_description(self):
        assert 'f"aria-describedby=c{stats_note.id}"' in SOURCE

    def test_it_is_a_heading_of_its_own(self):
        block = SOURCE[SOURCE.index('ui.label("Speaker statistics")') :][:200]

        assert "role=heading aria-level=3" in block

    def test_it_shows_for_the_formats_that_have_a_place_for_it(self):
        assert "stats_section.visible = (\n                                    current_fmt in STATISTICS_FORMATS" in SOURCE

    def test_it_is_asked_for_and_in_a_format_that_has_a_place(self):
        assert re.search(
            r"want_stats = bool\(\s*stats_incl is not None\s*and stats_section\.visible\s*and stats_incl\.value",
            SOURCE,
        )

    def test_text_is_added_after_the_paragraphs(self):
        block = SOURCE[SOURCE.index("c = sep_str.join(parts)") :][:500]

        assert "if want_stats:" in block and "statistics_text(" in block
        assert 'getattr(editor, "filename", None)' in block

    def test_rtf_is_told(self):
        assert "statistics=want_stats," in SOURCE

    def test_a_file_beside_for_the_data_formats_in_both_cases(self):
        assert SOURCE.count("chosen_fmt in STATISTICS_BESIDE") == 2
        assert SOURCE.count("statistics_sidecar(") >= 3

    def test_a_bulk_sidecar_name_is_one_the_next_files_know_of(self):
        assert "seen_names[beside[0]] = 0" in SOURCE
        assert "set(seen_names) | {n for n, _ in files}" in SOURCE

    def test_the_preview_says_nothing_of_the_statistics(self):
        # It once ended with a line in brackets ("Added at the end of the
        # document.", or that a CSV file goes with the export). The note
        # under the checkbox says what the option does, and only that does.
        assert "statistics_note(" in SOURCE
        assert 'out += "\\n\\n(" + statistics_note(' not in SOURCE
        assert SOURCE.count("statistics_note(") == 2
        assert 'stats_incl.on("update:model-value", lambda: upd_prev())' not in SOURCE

    def test_a_bulk_export_fetches_no_word_timings_unless_they_are_needed(self):
        # Nothing is fetched for the sake of having it: opening the bulk
        # export asks for the text of each file as before, and the word
        # timings only when the speaker statistics or uncertain words are
        # chosen (and only once for each file).
        common = pathlib.Path("utils/common.py").read_text()
        flat = " ".join(SOURCE.split())

        assert "fetch_word_timings(" not in common[common.index("async def fetch_and_show"):]
        assert "load_words(" not in common[common.index("async def fetch_and_show"):]
        assert (
            "if is_bulk and ( want_stats or wants_uncertain or wants_pauses ):" in flat
        )
        assert "wants_pauses = bool( pause_incl is not None and pause_section.visible and pause_incl.value )" in flat
        assert "id(beditor) not in words_asked" in flat
        assert "words_asked.add(id(beditor))" in flat
        assert 'fmt.value == "rtf" and rtf_uncertain.visible and rtf_uncertain.value != "off"' in flat

    def test_the_fetch_is_optional_and_has_a_time_limit(self):
        # As the editor page does it: a job without word timings, or an answer
        # that cannot be read, does not stop the export.
        flat = " ".join(pathlib.Path("utils/common.py").read_text().split())

        assert "async def fetch_word_timings(uuid: str):" in flat
        assert '/api/v1/transcriber/{uuid}/words' in flat
        assert "httpx.AsyncClient(timeout=30)" in flat
        assert "except (httpx.HTTPError, ValueError, AttributeError): return None" in flat

    def test_uncertain_words_are_offered_in_a_bulk_export_of_transcriptions(self):
        flat = " ".join(SOURCE.split())

        assert 'editor.data_format != "srt" for _, editor in bulk_editors or []' in flat

    def test_no_scores_in_any_file_is_said(self):
        assert "None of the files has word scores" in SOURCE

    def test_a_bulk_export_takes_the_length_of_each_recording_from_its_job(self):
        common = " ".join(pathlib.Path("utils/common.py").read_text().split())

        assert "editor.media_seconds = job_media_seconds(row)" in common
        assert '"transcribed_seconds": job.get("transcribed_seconds")' in common

    def test_nothing_is_sent_anywhere_new(self):
        block = SOURCE[SOURCE.index("def statistics_note") : SOURCE.index("def download_originals")]

        assert "httpx" not in block and "requests" not in block


class TestTheLengthOfARecording:
    @pytest.mark.parametrize("seconds, expected", [(40, 40.0), (40.5, 40.5), (1, 1.0)])
    def test_a_positive_number_is_the_length(self, seconds, expected):
        assert job_media_seconds({"transcribed_seconds": seconds}) == expected

    @pytest.mark.parametrize(
        "value",
        [None, 0, -1, -0.5, True, False, "40", "inf", float("inf"), float("nan"), [40], {}],
    )
    def test_anything_else_is_no_length(self, value):
        assert job_media_seconds({"transcribed_seconds": value}) is None

    @pytest.mark.parametrize("job", [{}, None, "job", 5])
    def test_a_job_that_is_not_one_is_no_length(self, job):
        assert job_media_seconds(job) is None

    def test_the_length_is_the_statistics_when_it_is_longer_than_the_text(self):
        editor = make_editor()
        editor.media_seconds = job_media_seconds({"transcribed_seconds": 40})

        stats = editor_statistics(editor)

        assert stats.length_seconds == 40
        assert stats.length_basis == "media"

    def test_without_one_the_statistics_count_to_the_last_paragraph(self):
        editor = make_editor()
        editor.media_seconds = job_media_seconds({"transcribed_seconds": 0})

        stats = editor_statistics(editor)

        assert stats.length_seconds == 9
        assert stats.length_basis == "transcript"


class TestWhenThePauseBranchIsMergedToo:
    def test_a_bulk_export_with_pauses_fetches_the_word_timings(self):
        """
        A pause is worked out from the words' times, inside a paragraph and
        between two, so a bulk export that is asked for pauses must fetch them
        like it does for the statistics and uncertain words. The pause controls
        (pause_incl) come with the pause branch (#202), which this branch does
        not contain; the day both are in the same tree, the fetch has to name
        them. This test is skipped until then and fails if it is forgotten.

        The change: in exp() in utils/srt_export.py,
            wants_pauses = bool(pause_incl is not None
                                and pause_section.visible and pause_incl.value)
        and "if is_bulk and (want_stats or wants_uncertain or wants_pauses):".
        """

        flat = " ".join(SOURCE.split())
        if "pause_incl" not in flat:
            pytest.skip("the pause branch (#202) is not in this tree")

        assert "wants_pauses = bool( pause_incl is not None and pause_section.visible and pause_incl.value )" in flat
        assert "if is_bulk and ( want_stats or wants_uncertain or wants_pauses ):" in flat
