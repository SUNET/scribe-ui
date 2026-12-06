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
The passphrase strength meter (SUNET/scribe-ui#80).

The judgement is made in the browser and is tested without one, in
tests/js/passphrase_strength.test.js, which this runs when node is there. What
is tested here is the rest: that the page asks for nothing more than it did,
that nothing typed can leave the browser from this script, that the meter says
its levels in words as well as colour, and that its colours hold.
"""

import pathlib
import re
import shutil
import subprocess

import pytest

import utils.passphrase_strength as module

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = (ROOT / "utils" / "passphrase_strength.js").read_text()
MAIN = (ROOT / "main.py").read_text()


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_passphrase_strength_in_node():
    done = subprocess.run(
        ["node", "--test", str(ROOT / "tests" / "js" / "passphrase_strength.test.js")],
        capture_output=True,
        text=True,
    )

    assert done.returncode == 0, done.stdout[-3000:]


def code(text: str) -> str:
    """The script without its comments, which talk about what it does not do."""

    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)

    return "\n".join(
        line for line in text.splitlines() if not line.lstrip().startswith("//")
    )


def setting_dialog() -> str:
    start = MAIN.index('aria-label="Set your encryption passphrase"')

    return MAIN[start : MAIN.index('aria-label="Enter your encryption passphrase"', start)]


class TestNothingTypedLeaves:
    """
    The passphrase is judged where it is typed. A script that could send it
    anywhere, store it or write it to a log would make that a promise on trust.
    """

    @pytest.mark.parametrize(
        "needle",
        [
            "fetch(",
            "XMLHttpRequest",
            "WebSocket",
            "sendBeacon",
            "socket",
            "emit(",
            "console.",
            "localStorage",
            "sessionStorage",
            "indexedDB",
            "document.cookie",
            "import(",
            "eval(",
            "new Function",
            "postMessage",
            "location",
        ],
    )
    def test_the_script_has_no_way_out(self, needle):
        assert needle not in code(SCRIPT), needle

    def test_it_only_listens_to_typing_and_arriving(self):
        events = set(re.findall(r'addEventListener\(\s*"([a-z]+)"', code(SCRIPT)))

        assert events == {"focusin", "input"}

    def test_the_page_does_not_listen_to_the_value_either(self):
        """
        NiceGUI sends a field's value to the server as it changes whether or
        not anything listens, and has always done so. Nothing here adds to it:
        no handler on the field, and no judgement made in Python.
        """

        dialog = setting_dialog()

        assert "on_value_change" not in dialog
        assert '.on("update:model-value"' not in dialog
        assert ".bind_value" not in dialog
        assert "evaluate" not in dialog


class TestOnThePage:
    def test_the_minimum_is_the_one_the_script_knows(self):
        found = re.search(r"const MIN_LENGTH = (\d+);", SCRIPT)

        assert found and int(found.group(1)) == module.MIN_LENGTH == 12

    def test_the_page_uses_the_constant_and_not_a_number_of_its_own(self):
        dialog = setting_dialog()

        assert "{MIN_LENGTH}" in dialog
        assert ">= MIN_LENGTH" in dialog
        assert ">= 12" not in dialog
        assert "at least 12" not in dialog
        assert "less than 12" not in dialog

    def test_the_first_field_is_marked_for_the_script_and_the_meter_follows_it(self):
        dialog = setting_dialog()
        field = dialog.index('"Encryption Passphrase", password=True')
        meter = dialog.index("meter(reader_words(user_data))")
        confirm = dialog.index('"Confirm Encryption Passphrase"')

        assert "input-class=passphrase-field" in dialog[field:meter]
        assert field < meter < confirm
        # Only the one field: the confirmation is not rated.
        assert dialog.count("passphrase-field") == 1
        # And it still lets a password manager offer a new one.
        assert "autocomplete=new-password" in dialog[field:meter]

    def test_the_script_and_styles_are_in_the_page_before_it_connects(self):
        """
        A head added after the client has connected goes over the socket, and a
        script that arrives that way is never run.
        """

        index = MAIN.index("async def index")
        connected = MAIN.index("await ui.context.client.connected()", index)
        added = MAIN.index("ui.add_head_html(passphrase_head())", index)

        assert added < connected

    def test_nothing_stops_a_paste_or_caps_the_length(self):
        text = setting_dialog() + code(SCRIPT)

        for needle in ("maxlength", "max-length", "onpaste", '"paste"', "preventDefault"):
            assert needle not in text, needle

    def test_the_head_carries_the_script_and_the_styles(self):
        head = module.head_html()

        assert head.lstrip().startswith("<style>")
        assert "<script>" in head and head.rstrip().endswith("</script>")
        assert "window._scribePassphraseStrength" in head
        assert ".passphrase-strength" in head


class TestRefusing:
    """
    Too easy to guess is not set. The browser judged it; the page asks for the
    verdict, which is the reason alone, and refuses on it.
    """

    def test_the_reasons_refused_are_the_ones_the_script_refuses(self):
        found = re.search(r"const REFUSED = \[([^\]]*)\];", SCRIPT)
        script = re.findall(r'"([a-z]+)"', found.group(1))

        assert set(script) == set(module.REFUSALS) == {"short", "guessable", "personal", "place"}

    @pytest.mark.parametrize("reason", ["short", "guessable", "personal", "place"])
    def test_each_refused_reason_has_its_own_words(self, reason):
        said = module.refusal(reason)

        assert said and said.endswith(".")
        if reason != "short":
            assert said.startswith("This passphrase is too easy to guess and can't be used.")

    @pytest.mark.parametrize("reason", ["weak", "good", "strong", "empty", None, "", 42, "unknown"])
    def test_anything_else_is_not_a_refusal(self, reason):
        assert module.refusal(reason) is None

    def test_the_question_asks_for_the_reason_and_not_the_text(self):
        assert module.VERDICT_JS == (
            "window.PassphraseStrength ? window.PassphraseStrength.verdict() : null"
        )
        assert ".value" not in module.VERDICT_JS

    def test_the_verdict_is_what_the_browser_says(self, monkeypatch):
        import asyncio

        async def answer(code, timeout=None):
            assert code == module.VERDICT_JS
            return "place"

        monkeypatch.setattr(module.ui, "run_javascript", answer)

        assert asyncio.run(module.verdict()) == "place"

    @pytest.mark.parametrize("failure", [TimeoutError(), RuntimeError("no client")])
    def test_no_answer_is_no_verdict(self, monkeypatch, failure):
        import asyncio

        async def answer(code, timeout=None):
            raise failure

        monkeypatch.setattr(module.ui, "run_javascript", answer)

        assert asyncio.run(module.verdict()) is None

    @pytest.mark.parametrize("odd", [None, {"reason": "place"}, 3, ["place"]])
    def test_an_answer_that_is_not_a_reason_is_no_verdict(self, monkeypatch, odd):
        import asyncio

        async def answer(code, timeout=None):
            return odd

        monkeypatch.setattr(module.ui, "run_javascript", answer)

        assert asyncio.run(module.verdict()) is None

    def test_the_page_asks_before_it_sets_and_stops_on_a_refusal(self):
        dialog = setting_dialog()
        handler = dialog[dialog.index("async def set_encryption_password") :]

        asked = handler.index("refused = refusal(await verdict())")
        stops = handler.index("return", asked)
        sets = handler.index("encryption_password_set(password_input.value)")

        # The length and the match first, as before; then the verdict; then set.
        assert handler.index(">= MIN_LENGTH") < asked < stops < sets
        refusing = handler[asked:stops]
        assert "error_label.set_text(refused)" in refusing
        assert "error_label.visible = True" in refusing
        assert 'password_input.run_method("focus")' in refusing

    def test_the_reason_is_said_aloud(self):
        dialog = setting_dialog()
        label = dialog[dialog.index("error_label = (") : dialog.index("error_label.visible = False")]

        assert '.props("role=alert")' in label

    def test_a_mismatch_still_says_the_mismatch(self):
        """The label is shared: after a refusal, a mismatch must not show it."""

        dialog = setting_dialog()
        otherwise = dialog[: dialog.index('"Set Passphrase"')]
        otherwise = otherwise[otherwise.rindex("else:") :]

        assert "error_label.set_text(mismatch)" in otherwise


class Html:
    """What ui.html gives back, as far as meter() uses it."""

    def classes(self, names):
        return self


class TestTheReadersOwnWords:
    def test_parts_of_three_letters_or_more_without_accents(self):
        assert module.personal_words(
            "Ångström Öberg-Nilsson", "anna.andersson@lu.se", "ab1234@su.se", None, 7
        ) == ["andersson", "angstrom", "anna", "nilsson", "oberg"]

    def test_from_the_backend_and_the_sign_in_token(self, monkeypatch):
        class Storage:
            user = {"token": "a.b.c"}

        class App:
            storage = Storage()

        class JWT:
            def decode(self, token, do_verify=True):
                assert do_verify is False
                return {
                    "given_name": "Zimtalia",
                    "family_name": "Blefonsson",
                    "eduPersonPrincipalName": "zbl123@example.org",
                    "exp": 0,
                }

        monkeypatch.setattr(module, "app", App())
        monkeypatch.setattr(module.jwt, "JWT", JWT)

        words = module.reader_words({"username": "zbl123", "email": "quorp@vexl.se"})

        assert words == ["blefonsson", "example", "org", "quorp", "vexl", "zbl", "zimtalia"]

    def test_a_token_that_cannot_be_read_still_gives_the_backends_words(self, monkeypatch):
        class Storage:
            user = {"token": "garbage"}

        class App:
            storage = Storage()

        class JWT:
            def decode(self, token, do_verify=True):
                raise ValueError("not a token")

        monkeypatch.setattr(module, "app", App())
        monkeypatch.setattr(module.jwt, "JWT", JWT)

        assert module.reader_words({"username": "quorpvexl"}) == ["quorpvexl"]

    def test_the_meter_carries_them_for_the_script(self, monkeypatch):
        seen = {}
        monkeypatch.setattr(module.ui, "html", lambda content, **kwargs: seen.update(content=content) or Html())

        module.meter(["zimtalia", "blefonsson"])

        assert 'data-personal="zimtalia blefonsson"' in seen["content"]
        assert "data-personal" in SCRIPT

    def test_the_meter_without_them_carries_none(self, monkeypatch):
        seen = {}
        monkeypatch.setattr(module.ui, "html", lambda content, **kwargs: seen.update(content=content) or Html())

        module.meter()

        assert 'data-personal=""' in seen["content"]


class TestTheMeter:
    def markup(self, monkeypatch):
        seen = {}

        class Html:
            def classes(self, names):
                seen["classes"] = names
                return self

        def html(content, **kwargs):
            seen["content"] = content
            seen["kwargs"] = kwargs
            return Html()

        monkeypatch.setattr(module.ui, "html", html)

        module.meter()
        self.seen = seen

        return seen["content"], seen["kwargs"]

    def test_it_has_what_the_script_looks_for(self, monkeypatch):
        content, _ = self.markup(monkeypatch)

        for needed in (
            "passphrase-strength",
            "passphrase-strength-label",
            "passphrase-strength-text",
            "passphrase-strength-status",
        ):
            assert f'id="{needed}"' in content, needed
            assert needed in SCRIPT, needed

        assert 'data-level="empty"' in content
        assert "data-empty-hint=" in content

    def test_the_hint_is_the_one_in_this_file_in_both_places(self, monkeypatch):
        content, _ = self.markup(monkeypatch)

        escaped = module.html.escape(module.EMPTY_HINT, quote=True)

        # Once as what the script restores, once as what is shown first.
        assert f'data-empty-hint="{escaped}"' in content
        assert f">{escaped}</p>" in content
        assert content.count(escaped) == 2

    def test_the_bar_is_decoration_and_the_words_carry_it(self, monkeypatch):
        content, _ = self.markup(monkeypatch)

        assert 'class="passphrase-strength-bar" aria-hidden="true"' in content
        assert "progressbar" not in content and "role=\"meter\"" not in content
        # A label and a line of advice, as text.
        assert 'id="passphrase-strength-label"' in content
        assert 'id="passphrase-strength-text"' in content

    def test_one_polite_live_region_that_is_read_whole_and_not_seen(self, monkeypatch):
        content, _ = self.markup(monkeypatch)
        status = re.search(r'<p id="passphrase-strength-status"[^>]*>', content).group(0)

        assert 'role="status"' in status
        assert 'aria-live="polite"' in status
        assert 'aria-atomic="true"' in status
        assert 'class="sr-only"' in status
        assert content.count("aria-live") == 1

    def test_it_takes_the_whole_width_whatever_it_says(self, monkeypatch):
        """
        Otherwise the bar is as wide as the line under it, and grows and
        shrinks as the advice changes.
        """

        self.markup(monkeypatch)

        assert self.seen["classes"] == "w-full"
        assert "width: 100%;" in module.STYLES[module.STYLES.index(".passphrase-strength {") :]

    def test_the_refusal_is_in_a_colour_that_can_be_read_in_both_themes(self):
        rule = module.STYLES[module.STYLES.index(".q-dialog .q-card .passphrase-error") :]
        assert "color: var(--color-text-danger) !important;" in rule[: rule.index("}")]

        styles = (ROOT / "utils" / "styles.py").read_text()
        light, dark = re.findall(r"--color-text-danger: (#[0-9a-f]{6});", styles)[:2]

        for surface in LIGHT_SURFACES:
            assert contrast(light, surface) >= 4.5, surface
        for surface in DARK_SURFACES:
            assert contrast(dark, surface) >= 4.5, surface

        dialog = setting_dialog()
        label = dialog[dialog.index("error_label = (") : dialog.index("error_label.visible = False")]
        assert '.classes("passphrase-error")' in label
        assert "text-negative" not in label

    def test_it_is_plain_markup_from_this_file(self, monkeypatch):
        _, kwargs = self.markup(monkeypatch)

        # Nothing typed is in it, so it needs no sanitising -- and a sanitiser
        # would take the ids and attributes the script reads away.
        assert kwargs == {"sanitize": False}

    def test_the_hint_says_how_and_gives_no_phrase_to_copy(self):
        hint = module.EMPTY_HINT.lower()

        assert "password manager" in hint
        assert "four or more words" in hint
        assert "quote or a song line" in hint
        # An example in the page is the one that gets used.
        assert "for example" not in hint
        assert "e.g." not in hint
        assert "“" not in module.EMPTY_HINT and '"' not in module.EMPTY_HINT
        for word in ("sommar", "summer", "bicycle", "library", "cykel"):
            assert word not in hint


def declared_colour(name: str, scope: str) -> str:
    """The value of a custom property in the rule that sets it for `scope`."""

    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", module.STYLES):
        if selector.split(">")[-1].strip() == scope:
            found = re.search(rf"{re.escape(name)}:\s*(#[0-9a-fA-F]{{6}})", body)

            if found:
                return found.group(1)

    raise AssertionError(f"{name} not set for {scope}")


def luminance(colour: str) -> float:
    def linear(value: int) -> float:
        value /= 255

        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(int(colour[i : i + 2], 16)) for i in (1, 3, 5))

    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)

    return (lighter + 0.05) / (darker + 0.05)


# The surfaces the dialog's card is drawn on: --color-bg-surface and
# --color-bg-surface-alt in each theme (utils/styles.py).
LIGHT_SURFACES = ["#ffffff", "#f3f4f6"]
DARK_SURFACES = ["#16181d", "#1e2128"]


class TestTheLevelColours:
    @pytest.mark.parametrize("level", ["weak", "good", "strong"])
    def test_each_clears_3_to_1_in_light(self, level):
        colour = declared_colour(f"--strength-{level}", ".passphrase-strength")

        for surface in LIGHT_SURFACES:
            assert contrast(colour, surface) >= 3, (level, surface)

    @pytest.mark.parametrize("level", ["weak", "good", "strong"])
    def test_each_clears_3_to_1_in_dark(self, level):
        colour = declared_colour(f"--strength-{level}", ".body--dark .passphrase-strength")

        for surface in DARK_SURFACES:
            assert contrast(colour, surface) >= 3, (level, surface)

    def test_the_surfaces_are_still_those(self):
        styles = (ROOT / "utils" / "styles.py").read_text()

        for colour in LIGHT_SURFACES + DARK_SURFACES:
            assert colour in styles, colour

    def test_the_empty_bar_has_an_outline_that_clears_3_to_1(self):
        """
        An unfilled bar is its border. --color-border is what the page uses for
        a component boundary.
        """

        assert "border: 1px solid var(--color-border);" in module.STYLES

        styles = (ROOT / "utils" / "styles.py").read_text()
        light = re.search(r"--color-border: (#[0-9a-f]{6});", styles).group(1)

        for surface in LIGHT_SURFACES:
            assert contrast(light, surface) >= 3

    def test_one_two_three_segments_for_weak_good_strong(self):
        for level, count in (("weak", 1), ("good", 2), ("strong", 3)):
            assert f'[data-level="{level}"] .passphrase-strength-bar span:nth-child(-n+{count})' in module.STYLES

    def test_high_contrast_draws_the_filled_part_in_the_system_colour(self):
        start = module.STYLES.index("@media (forced-colors: active)")
        block = module.STYLES[start:]

        assert "forced-color-adjust: none;" in block
        assert "background: Highlight;" in block

    def test_the_text_is_not_coloured(self):
        """
        The dialog sets its own text colour in dark mode and would override it;
        the words carry the level, so they do not need one.
        """

        for rule in re.findall(r"\.passphrase-strength-(?:label|text)[^{]*\{([^}]*)\}", module.STYLES):
            assert "var(--strength" not in rule


class TestAdvisingAWeakPassphrase:
    """
    A passphrase that is right but weak is advised against when it unlocks
    (the browser judges it, as when it is set). Advice, not a refusal: the
    reader is let through if they choose to be.
    """

    @pytest.mark.parametrize("reason", ["weak", "short", "guessable", "personal", "place"])
    def test_weak_and_refused_reasons_are_advised_against(self, reason):
        assert module.is_weak(reason) is True

    @pytest.mark.parametrize("reason", ["good", "strong", "empty", None, "", 42, "unknown"])
    def test_anything_else_is_let_through(self, reason):
        assert module.is_weak(reason) is False

    def test_the_question_names_the_unlock_field_and_never_reads_the_text(self):
        code = module.judge_js(["anna", "andersson"])

        assert code == (
            "window.PassphraseStrength ? window.PassphraseStrength.judge("
            '".unlock-passphrase", ["anna", "andersson"]) : null'
        )
        assert ".value" not in code

    def test_the_readers_words_cannot_break_out_of_the_expression(self):
        code = module.judge_js(['x"]);alert(1);//'])

        assert 'x\\"' in code and code.count("judge(") == 1

    def test_the_answer_is_the_reason_the_browser_gives(self, monkeypatch):
        import asyncio

        async def answer(code, timeout=None):
            assert code == module.judge_js(["anna"])
            return "weak"

        monkeypatch.setattr(module.ui, "run_javascript", answer)

        assert asyncio.run(module.unlock_verdict(["anna"])) == "weak"

    @pytest.mark.parametrize("failure", [TimeoutError(), RuntimeError("no client")])
    def test_no_answer_advises_nothing(self, monkeypatch, failure):
        import asyncio

        async def answer(code, timeout=None):
            raise failure

        monkeypatch.setattr(module.ui, "run_javascript", answer)

        assert module.is_weak(asyncio.run(module.unlock_verdict())) is False

    @pytest.mark.parametrize("odd", [None, {"reason": "weak"}, 3, ["weak"]])
    def test_an_answer_that_is_not_a_reason_advises_nothing(self, monkeypatch, odd):
        import asyncio

        async def answer(code, timeout=None):
            return odd

        monkeypatch.setattr(module.ui, "run_javascript", answer)

        assert module.is_weak(asyncio.run(module.unlock_verdict())) is False


def unlocking_dialog() -> str:
    start = MAIN.index('aria-label="Enter your encryption passphrase"')

    return MAIN[start : MAIN.index("else:\n        has_token", start)]


class TestTheUnlockingPage:
    def test_the_field_carries_the_class_the_question_asks_about(self):
        assert "input-class=unlock-passphrase" in unlocking_dialog()
        assert module.UNLOCK_FIELD == ".unlock-passphrase"

    def test_it_is_judged_only_after_the_passphrase_proved_right(self):
        handler = unlocking_dialog()
        handler = handler[handler.index("async def verify_encryption_password") :]

        verified = handler.index("if encryption_password_verify(password_input.value):")
        asked = handler.index("is_weak(", verified)
        advised = handler.index("weak_passphrase_dialog()", asked)
        otherwise = handler.index('ui.navigate.to("/home")', advised)
        wrong = handler.index("Incorrect encryption passphrase.")

        assert verified < asked < advised < otherwise < wrong
        assert "await unlock_verdict(reader_words(user_data))" in handler[asked : advised]

    def test_the_advice_says_what_resetting_costs_and_lets_the_reader_go_on(self):
        dialog = unlocking_dialog()
        advice = dialog[dialog.index("def weak_passphrase_dialog") : dialog.index("async def verify_encryption_password")]
        # Adjacent string literals are one sentence: join them before reading.
        advice = re.sub(r'"\s*\n\s*"', "", advice)

        assert "persistent" in advice
        assert "strongly recommend" in advice
        assert "permanently deletes all your previously" in advice
        assert "cannot be undone" in advice
        assert 'on_click=lambda: ui.navigate.to("/home")' in advice
        assert "on_click=lambda: reset_password()" in advice

    def test_the_enter_key_still_unlocks(self):
        assert 'lambda e: verify_encryption_password()' in unlocking_dialog()


class TestHintsForChoosing:
    def test_the_setting_dialog_shows_them_before_the_field(self):
        dialog = setting_dialog()

        assert dialog.index("hints()") < dialog.index('"Encryption Passphrase", password=True')

    def test_they_give_the_method_and_never_an_example(self):
        text = " ".join(module.HINTS).lower()

        assert "for example" not in text and "e.g." not in text
        assert "password manager" in text
        assert "unrelated" in text or "nothing to do with each other" in text
        assert "reuse" in text
        assert "recovered" in text

    def test_they_are_drawn_escaped(self, monkeypatch):
        drawn = {}

        class Capture(Html):
            def style(self, text):
                return self

        def fake_html(content, sanitize=True):
            drawn["html"] = content
            drawn["sanitize"] = sanitize
            return Capture()

        monkeypatch.setattr(module.ui, "html", fake_html)
        monkeypatch.setattr(module, "HINTS", ("a <b> & c",))
        module.hints()

        assert "<li>a &lt;b&gt; &amp; c</li>" in drawn["html"]
        assert module.HINTS_TITLE in drawn["html"]


class TestTheSettingDialogIsTheBigOne:
    """
    The setting dialog has the hints, two fields and the meter, so it has a
    size of its own, and it never scrolls: its height is what it needs with
    its error line showing (measured in a browser), as a minimum rather than a
    limit. The weak, help and reset dialogs share a smaller size of their own,
    and the unlock dialog stays a plain card.
    """

    HELPERS = (ROOT / "utils" / "helpers.py").read_text()

    def test_the_style_fixes_width_and_height_and_never_scrolls(self):
        style = module.DIALOG_STYLE

        assert "width: 520px" in style
        assert f"min-height: {module.DIALOG_HEIGHT}" in style
        assert module.DIALOG_HEIGHT == "700px"
        assert "overflow" not in style
        assert "max-height" not in style
        assert "flex-direction: column" in style

    def test_the_button_sits_at_the_bottom(self):
        assert module.BOTTOM == "margin-top: auto;"

    def test_the_setting_dialog_uses_the_card(self):
        start = MAIN.index('aria-label="Set your encryption passphrase"')

        assert "with dialog_card():" in MAIN[start : start + 400]
        assert "BOTTOM + " in setting_dialog()

    def test_the_notice_style_is_one_size_and_never_scrolls(self):
        style = module.NOTICE_STYLE

        assert "width: 520px" in style
        assert f"min-height: {module.NOTICE_HEIGHT}" in style
        assert module.NOTICE_HEIGHT == "340px"
        assert "overflow" not in style and "max-height" not in style

    @pytest.mark.parametrize(
        "label",
        [
            "Your passphrase is weak",
            "Help with Encryption Passphrase",
        ],
    )
    def test_the_notice_dialogs_in_main_use_the_notice_card(self, label):
        start = MAIN.index(f'aria-label="{label}"')
        opening = MAIN[start : start + 500]

        assert "with notice_card():" in opening
        assert "ui.card()" not in opening

    def test_the_unlock_dialog_keeps_a_plain_card(self):
        """Little in it, so a tall box looked wrong: it stays as it was."""

        start = MAIN.index('aria-label="Enter your encryption passphrase"')
        opening = MAIN[start : start + 400]

        assert "with ui.card():" in opening
        assert "_card()" not in opening

    def test_the_reset_confirmation_uses_the_notice_card(self):
        start = self.HELPERS.index('aria-label="Reset encryption passphrase"')

        assert "with notice_card():" in self.HELPERS[start : start + 200]

    def test_the_buttons_of_the_notices_sit_at_the_bottom(self):
        weak = MAIN[MAIN.index('aria-label="Your passphrase is weak"') :]
        help_ = MAIN[MAIN.index('aria-label="Help with Encryption Passphrase"') :]
        reset = self.HELPERS[self.HELPERS.index('aria-label="Reset encryption passphrase"') :]

        assert 'style("gap: 8px; " + BOTTOM)' in weak[:3500]
        assert ".style(\n                                    BOTTOM" in help_[:1500]
        assert ".style(BOTTOM)" in reset[:1200]
