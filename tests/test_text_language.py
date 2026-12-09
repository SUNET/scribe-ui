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

"""The language of the text itself (WCAG 3.1.2): transcripts say what they are written in."""

import pathlib
import re

import pytest

from utils.page_language import LANGUAGE_TAGS, language_tag
from utils.settings import Settings
from utils.srt_export import RTF_LANGUAGES

ROOT = pathlib.Path(__file__).resolve().parent.parent
EDITOR_JS = (ROOT / "utils" / "transcript_editor.js").read_text()
EDITOR_PY = (ROOT / "utils" / "transcript_editor.py").read_text()
VIEW = (ROOT / "pages" / "view.py").read_text()


class TestTheTagForALanguage:
    @pytest.mark.parametrize(
        "name, tag",
        [
            ("Swedish", "sv"),
            ("English", "en"),
            ("Norwegian", "no"),
            ("Finnish", "fi"),
            ("Danish", "da"),
            ("French", "fr"),
            ("Spanish", "es"),
            ("Portuguese", "pt"),
            ("German", "de"),
            ("Italian", "it"),
            ("Dutch", "nl"),
            ("Russian", "ru"),
            ("Ukrainian", "uk"),
            ("Icelandic", "is"),
            ("Northern Sámi (Experimental)", "se"),
        ],
    )
    def test_the_languages_the_service_offers(self, name, tag):
        assert language_tag(name) == tag

    def test_every_language_the_service_offers_has_one(self):
        for name in Settings.model_fields["WHISPER_LANGUAGES"].default:
            assert language_tag(name), name

    def test_the_names_and_the_case_do_not_matter(self):
        assert language_tag("swedish") == language_tag("SWEDISH") == language_tag(" Swedish ") == "sv"
        assert language_tag("Northern Sami") == "se"

    def test_languages_that_are_not_the_obvious_country(self):
        assert language_tag("Cantonese") == "yue"  # not zh
        assert language_tag("Mandarin") == "zh" and language_tag("Chinese") == "zh"
        assert language_tag("Nynorsk") == "nn"
        assert language_tag("Flemish") == "nl" and language_tag("Castilian") == "es"
        assert language_tag("Lule Sami") == "smj" and language_tag("Southern Sami") == "sma"

    def test_no_region_is_claimed(self):
        # "Swedish" is not "Swedish in Sweden": the job does not say.
        assert all(re.fullmatch(r"[a-z]{2,3}", tag) for tag in LANGUAGE_TAGS.values())

    def test_what_is_not_known_is_none_not_a_guess(self):
        assert language_tag(None) is None and language_tag("") is None and language_tag(3) is None
        assert language_tag("Klingon") is None and language_tag("auto") is None

    def test_a_value_from_the_address_cannot_get_into_the_attribute(self):
        # /view takes the language from the query string.
        for hostile in ('sv" onfocus="alert(1)', "sv lang=en", "<b>", "sv\n", "../sv", "Swedish; x"):
            assert language_tag(hostile) is None

    def test_it_knows_every_language_the_rtf_export_knows(self):
        # The two lists are one list: a language added to one and not the
        # other is a transcript marked in a Word file and not on the page.
        assert set(LANGUAGE_TAGS) == set(RTF_LANGUAGES)


class TestTheEditorsText:
    def test_the_caption_text_has_the_language_and_nothing_around_it(self):
        assert EDITOR_JS.count(':lang="textLanguage || null"') == 2
        assert EDITOR_JS.count('class="transcript-text"') == 2

        # On the text, not on the editable body or the editor: the speakers,
        # times and buttons around it are the interface's, in English.
        body_tag = EDITOR_JS.split('class="transcript-body"')[1].split(">")[0]
        assert "lang" not in body_tag.replace("aria-label", "")
        assert "lang" not in EDITOR_JS.split('<div class="transcript-editor"')[1].split(">")[0]

    def test_the_prop_is_a_string_with_no_language_by_default(self):
        assert 'textLanguage: { type: String, default: "" }' in EDITOR_JS
        assert 'self._props["textLanguage"] = ""' in EDITOR_PY

    def test_the_editor_gives_it_the_jobs_language(self):
        assert "self.body.set_text_language(language_tag(self.editor.language))" in EDITOR_PY
        assert 'self._props["textLanguage"] = tag or ""' in EDITOR_PY


class TestTheViewersText:
    def test_each_caption_text_gets_the_language(self):
        assert "text_language = language_tag(language)" in VIEW
        assert 'text = ui.label(caption.text).classes("view-caption-text")' in VIEW
        assert 'text.props(f"lang={text_language}")' in VIEW

    def test_only_when_the_language_is_known(self):
        assert "if text_language:" in VIEW

    def test_the_speaker_and_the_time_are_not_marked(self):
        assert 'ui.label(caption.speaker).classes("view-caption-meta")' in VIEW
        assert 'view-caption-meta").props' not in VIEW


class TestTheOverlayIsNotReadAsText:
    SRT = (ROOT / "pages" / "srt.py").read_text()

    def test_the_caption_over_the_video_is_hidden_from_a_screen_reader(self):
        # It repeats the caption the editor holds, which is what is read; so
        # it needs no lang of its own either.
        start = self.SRT.index('.classes("video-subtitle-overlay")')
        around = self.SRT[start - 200 : start + 120]

        assert '.props(\'aria-hidden="true"\')' in around

    def test_it_is_not_a_live_region_either(self):
        start = self.SRT.index('.classes("video-subtitle-overlay")')

        assert "aria-live" not in self.SRT[start - 200 : start + 400]
        assert "aria-live" not in EDITOR_PY[EDITOR_PY.index("def draw_overlay") :][:1500]

    def test_its_lines_carry_no_language(self):
        draw = EDITOR_PY[EDITOR_PY.index("def draw_overlay") :][:1800]

        assert "lang" not in draw.replace("language", "").replace("lang-", "")


class TestTheCommentsPanelsQuote:
    PANEL = (ROOT / "utils" / "comments_panel.py").read_text()

    def test_the_button_is_named_by_its_text_not_by_an_aria_label(self):
        # An aria-label has one language; the words are in the
        # transcript's and "Go to the words" is the interface's.
        assert "aria-label=\"Go to the words" not in self.PANEL
        assert 'TextElement(tag="span", text="Go to the words: ").classes("sr-only")' in self.PANEL
        assert 'self.words_quote = TextElement(tag="span", text="")' in self.PANEL

    def test_the_quote_has_the_language_and_the_prefix_does_not(self):
        assert "language = language_tag(self.editor.language)" in self.PANEL
        assert 'self.words_quote.props(f"lang={language}")' in self.PANEL
        assert "if language:" in self.PANEL
        prefix = self.PANEL[self.PANEL.index("Go to the words: ") :][:80]
        assert "lang" not in prefix

    def test_the_quote_is_set_as_text(self):
        assert 'self.words_quote.set_text(f"“{quote_of(caption.text[start:end])}”")' in self.PANEL
        assert "words_button.set_text" not in self.PANEL


class TestTheExportPreview:
    EXPORT = (ROOT / "utils" / "srt_export.py").read_text()

    def test_the_preview_has_the_captions_language(self):
        assert "preview_language = language_tag(self.language)" in self.EXPORT
        assert 'prev.props(f"lang={preview_language}")' in self.EXPORT

    def test_only_when_the_language_is_known(self):
        at = self.EXPORT.index("preview_language = language_tag(self.language)")

        assert "if preview_language:" in self.EXPORT[at : at + 120]

    def test_an_error_in_it_is_the_interfaces_own_english(self):
        assert "<span lang='en-US' style='color:#f88'>" in self.EXPORT
