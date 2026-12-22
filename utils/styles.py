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
Centralized styles, CSS variables, and presentation constants.

All theme-sensitive colors are defined as CSS custom properties under
`.body--light` so that a future `.body--dark` block is the only change
needed to enable dark mode.
"""

theme_styles = """
<style>
    /* ── Theme variables (light mode) ── */
    :root,
    .body--light {
        color-scheme: light;
        /* One stack for the interface, one for figures that are read as
           data -- timestamps, mostly. System faces throughout: nothing is
           fetched, so nothing is left to a network the app does not
           control, and the editor is legible before any font arrives. */
        --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", "Inter",
            Roboto, "Helvetica Neue", Arial, sans-serif;
        /* Monospaced, and with a plain zero. Every other mono this machine
           ships -- SF Mono (what ui-monospace resolves to), Menlo, Monaco,
           Andale Mono, PT Mono -- strikes its zero through, which reads as
           a marking on a timestamp rather than as a digit. Courier is the
           one that does not. */
        --font-mono: "Courier New", Courier, "Liberation Mono", monospace;

        --color-bg-page: #ffffff;
        --color-bg-surface: #ffffff;
        --color-bg-surface-alt: #f3f4f6;
        --color-bg-surface-hover: #e8eaed;

        --color-brand-primary: #082954;
        --color-brand-accent: #d3ecbe;
        /* A tooltip: Quasar's own #757575 with #fafafa text measures 4.41:1,
           short of the 4.5:1 that 1.4.3 asks. #616161 gives 5.93:1 and is
           the same grey, a little deeper. */
        --color-tooltip-fill: #616161;
        --color-tooltip-text: #fafafa;

        /* Near black rather than pure black: long stretches of transcription
           are read here, and #000 on white glares at that length. */
        --color-text-primary: #111827;
        --color-text-secondary: #374151;
        --color-text-tertiary: #626b7a;
        /* #6b7280 measured 4.83:1 against white but fell under the 4.5:1
           minimum (1.4.3) against the surfaces this token is actually read
           on -- 4.39:1 on --color-bg-surface-alt, 4.01:1 on
           --color-bg-surface-hover (the dropzone's own hover state, among
           others). #5f5f5f clears all three with room: 6.39:1, 5.8:1,
           5.3:1. */
        --color-text-muted: #5f5f5f;
        /* One step quieter than muted, and still readable: the lightest
           grey that clears 4.5:1 on the white page is #767676 (4.54:1).
           For what should sit back from the text and the timing -- the
           caption numbers -- where opacity: 0.7 on muted had made them
           3.23:1 (1.4.3). Opacity lowers the contrast of whatever it is on,
           so a quieter text is a colour of its own, never a transparency. */
        --color-text-faint: #767676;
        --color-text-on-brand: #ffffff;

        /* A grey rule, not a black one. Pure black borders drew every button
           and table cell as hard as the text inside it.
           #d0d5dd/#e5e7eb measured 1.47:1 and 1.24:1 against the white
           surfaces these borders actually sit on -- both far under the 3:1
           1.4.11 needs for a component boundary. --color-border-subtle also
           has to hold against --color-bg-surface-alt (the upload dropzone),
           which is the tighter case. #6b7280 clears white at 4.83:1;
           #80858c clears white at 3.56:1 and surface-alt at 3.23:1 -- kept
           darker than --color-border itself so the two still read as
           "regular" vs "subtle" the way they did before. */
        --color-border: #6b7280;
        --color-border-subtle: #80858c;
        --color-border-disabled: #bdbdbd;

        --color-bg-disabled: #e0e0e0;

        --color-status-ok-bg: #e8f5e9;
        --color-status-ok-border: #4caf50;
        --color-status-error-bg: #ffebee;
        --color-status-error-border: #f44336;

        --color-text-danger: #d32f2f;
        --color-text-delete: #721c24;

        --color-severity-info-bg: #e3f2fd;
        --color-severity-info-border: #90caf9;
        --color-severity-info-icon: #1565c0;
        --color-severity-info-link: #1565c0;

        --color-severity-maint-bg: #fff3e0;
        --color-severity-maint-border: #ffb74d;
        --color-severity-maint-icon: #e65100;
        --color-severity-maint-link: #bf360c;

        --color-severity-incident-bg: #fce4ec;
        --color-severity-incident-border: #ef9a9a;
        --color-severity-incident-icon: #c62828;
        --color-severity-incident-link: #b71c1c;

        --color-warning-bg: #fff3cd;
        /* #ffc107 measured 1.63:1 against the page and 1.51:1 against its
           own highlighted-transcript-cell tint -- both far under 1.4.11's
           3:1 for a state border. #b45309 clears both (5.02:1 / 4.14:1).
           Only in light mode: dark already clears 3:1 by a wide margin
           (8.55-12.88:1) with the original colour, which stays. */
        --color-warning-border: #b45309;
        --color-warning-icon: #ff9800;

        /* Words flagged for review. A violet used nowhere else in the app, so
           it cannot be mistaken for a status colour. Not red: the word is not
           wrong, it is worth a look. */
        --color-review-bg: #ede9fb;
        --color-review-accent: #6d51c9;
        --color-review-text: #2f1c66;
        --color-review-on-accent: #ffffff;

        /* Words the reader has changed. A teal, far enough from the review
           violet to be told apart at a glance, and used nowhere else. Not red
           either: an edit is a correction, not a fault. */
        --color-edit-bg: #dcf2ee;
        --color-edit-accent: #12796a;
        --color-edit-text: #10453d;

        /* Words the reader has highlighted for themselves. The one marking
           that is yellow, as a highlighter is. Yellow on white is barely
           brighter than the page (1.14:1) so the colour cannot carry it
           alone: the frame lines carry it, 4.9:1 against the page (1.4.1,
           1.4.11), and the text on the yellow measures 13.6:1. */
        --color-highlight-bg: #fff1a3;
        --color-highlight-frame: #8a6d00;
        --color-highlight-text: #2b2400;
        /* A comment's dotted underline: 7.5:1 on white and at least 6.3:1 on
           every wash a word can have. */
        --color-comment-line: #a1136a;
        /* What Find marks with: the card's stripe and the words found (a heavy
           dashed underline). Only the words: the caption's own tint belongs to
           Validate, and the two must not fight over it. A steel blue, the one
           tone nothing else in the editor has: amber is a warning, red an
           error, violet review, teal the reader's own edits, pink comments,
           and the pale blue-grey is what is playing. 5.9:1 on white. */
        --color-find-line: #2f6690;
        --color-find-bg: #cfe0ef;

        /* The word currently being spoken. A pale tint of the brand
           navy, so it reads as "you are here" rather than as a status. */
        --color-playing-bg: #dbe4f0;

        --color-header-bg: #ffffff;

        --color-help-bg-start: #ffffff;
        --color-help-bg-end: #f8f9fa;
        --color-help-accent-border: #082954;

        --color-shadow-light: rgba(0, 0, 0, 0.05);
        --color-shadow-medium: rgba(0, 0, 0, 0.1);

        --color-stats-heading: #111827;
        --color-stats-text: #374151;

        --color-help-about-bg: #eff6ff;
        --color-help-about-icon: #1d4ed8;
        --color-help-privacy-bg: #fffbeb;
        --color-help-privacy-icon: #92400e;
        --color-help-support-bg: #f0fdf4;
        --color-help-support-icon: #166534;

        --color-btn-primary-bg: #082954;
        --color-btn-primary-text: #ffffff;
        --color-btn-primary-border: #082954;
        --color-btn-edit-bg: #082954;
        --color-btn-edit-text: #ffffff;
        --color-btn-edit-border: #082954;
        --color-btn-delete-bg: transparent;
        --color-btn-delete-text: #721c24;
        /* Was #d0d5dd (1.47:1 against the page). --color-border-subtle clears
           3:1 against the page, the surface and the alt surface (3.72, 3.72,
           3.38:1), so the button keeps its quiet outline without a new token.
           (WCAG 1.4.11) */
        --color-btn-delete-border: var(--color-border-subtle);

        --color-chart-bar-current: #4F46E5;
        /* #10b981/#4caf50/#f59e0b measured 2.54:1, 2.78:1 and 2.15:1 against
           the white chart surface -- all under 1.4.11's 3:1. Darkened one
           step within the same hue so the series stay recognisable: emerald
           #059669 (3.77:1), green #388e3c (4.12:1), amber #b45309 (5.02:1,
           the same value chosen for --color-warning-border above). Dark
           mode's own values already clear 7.0-12.6:1 and are unchanged. */
        --color-chart-bar-previous: #059669;
        --color-chart-bar-primary: #082954;
        --color-chart-bar-secondary: #388e3c;
        --color-chart-line-cpu: #3b82f6;
        --color-chart-line-memory: #059669;
        --color-chart-line-gpu: #8b5cf6;
        --color-chart-line-gpu-mem: #b45309;
        --color-chart-wow-positive: #2e7d32;
        --color-chart-wow-negative: #c62828;
        --color-chart-wow-neutral: #757575;
    }

    /* ── Theme variables (dark mode) ── */
    .body--dark {
        color-scheme: dark;
        --color-bg-page: #000000;
        --color-bg-surface: #16181d;
        --color-bg-surface-alt: #1e2128;
        --color-bg-surface-hover: #2a2e36;

        --color-brand-primary: #5b9bd5;
        --color-brand-accent: #3d7a2e;
        /* The label on --color-brand-accent. Light mode needs no token: the
           accent is pale there and the ordinary text colour reads on it.
           In dark mode the accent is a mid green, and the ordinary text
           colour (#e6e8eb) measures 4.25:1 on it where white measures
           5.22:1. */
        --color-on-accent: #ffffff;
        /* A tooltip is the other way round from the page in dark mode, as
           the chart hover labels already are: pale with dark text, 14.47:1,
           and it stands clear of the black page, which a grey one does not
           (#616161 on #000000 is 3.39:1). */
        --color-tooltip-fill: #e6e8eb;
        --color-tooltip-text: #16181d;

        /* Off white, and three genuinely different weights of it: muted was
           #e0e0e0, all but indistinguishable from primary, so the character
           counts and the gutter read as loudly as the text they annotate. */
        --color-text-primary: #e6e8eb;
        --color-text-secondary: #c7ccd3;
        --color-text-tertiary: #a7aeb8;
        --color-text-muted: #9aa1ab;
        /* Quieter than muted: 6.60:1 on the page, 5.58:1 on the surface. */
        --color-text-faint: #8a919b;
        --color-text-on-brand: #ffffff;

        /* #3a3f47/#2c3038 measured 1.98:1 and 1.34:1 against the dark
           surfaces they sit on (the audit's own #555555/#3a3a3a no longer
           match this codebase's palette at all -- both are stale). #868b95
           clears the darkest case, the page itself, at 6.14:1 (5.19:1 on
           --color-bg-surface, 4.71:1 on --color-bg-surface-alt); #6b7280
           clears the same three at 4.34/3.67/3.33:1 -- kept dimmer than
           --color-border so "regular" still reads stronger than "subtle". */
        --color-border: #868b95;
        --color-border-subtle: #6b7280;
        --color-border-disabled: #444444;

        --color-bg-disabled: #2a2e36;

        --color-status-ok-bg: #1b3a1b;
        --color-status-ok-border: #4caf50;
        --color-status-error-bg: #3a1b1b;
        --color-status-error-border: #f44336;

        --color-text-danger: #ef5350;
        --color-text-delete: #ef9a9a;

        --color-severity-info-bg: #1a2a3a;
        --color-severity-info-border: #42a5f5;
        --color-severity-info-icon: #64b5f6;
        --color-severity-info-link: #64b5f6;

        --color-severity-maint-bg: #3a2a1a;
        --color-severity-maint-border: #ffb74d;
        --color-severity-maint-icon: #ffcc80;
        --color-severity-maint-link: #ffcc80;

        --color-severity-incident-bg: #3a1a1a;
        --color-severity-incident-border: #ef9a9a;
        --color-severity-incident-icon: #ef9a9a;
        --color-severity-incident-link: #ef9a9a;

        --color-warning-bg: #3a3020;
        --color-warning-border: #ffc107;
        --color-warning-icon: #ffb300;

        --color-review-bg: #2f2748;
        --color-review-accent: #b3a1f0;
        --color-review-text: #ece7ff;
        --color-review-on-accent: #241a45;

        --color-edit-bg: #1d3b37;
        --color-edit-accent: #6fd3c1;
        --color-edit-text: #dff5f0;

        /* Dark mode keeps the yellow as a dark gold. Text on it 8.0:1, the
           frame 12.6:1 against the surface. */
        --color-highlight-bg: #5a4a00;
        --color-highlight-frame: #ffd54f;
        --color-highlight-text: #fff6cc;
        /* 4.6:1 on the dark highlight, at least 6.4:1 on the other washes. */
        --color-comment-line: #ff9fd2;
        /* 7.6:1 on the dark page; the wash behind the current match keeps
           the text above 7:1. */
        --color-find-line: #8fb8de;
        --color-find-bg: #26425c;

        --color-playing-bg: #1c3252;

        --color-header-bg: #16181d;

        --color-help-bg-start: #16181d;
        --color-help-bg-end: #1e2128;
        --color-help-accent-border: #5b9bd5;

        --color-shadow-light: rgba(0, 0, 0, 0.3);
        --color-shadow-medium: rgba(0, 0, 0, 0.5);

        --color-stats-heading: #e0e0e0;
        --color-stats-text: #b0b0b0;

        --color-help-about-bg: #1a2a3a;
        --color-help-about-icon: #64b5f6;
        --color-help-privacy-bg: #3a3020;
        --color-help-privacy-icon: #ffcc80;
        --color-help-support-bg: #1b3a1b;
        --color-help-support-icon: #66bb6a;

        --color-btn-primary-bg: #1a4a7a;
        --color-btn-primary-text: #ffffff;
        --color-btn-primary-border: #5b9bd5;
        --color-btn-edit-bg: #1a4a7a;
        --color-btn-edit-text: #ffffff;
        --color-btn-edit-border: #5b9bd5;
        --color-btn-delete-bg: transparent;
        --color-btn-delete-text: #ef9a9a;
        --color-btn-delete-border: #555555;

        --color-chart-bar-current: #818cf8;
        --color-chart-bar-previous: #34d399;
        --color-chart-bar-primary: #5b9bd5;
        --color-chart-bar-secondary: #66bb6a;
        --color-chart-line-cpu: #60a5fa;
        --color-chart-line-memory: #34d399;
        --color-chart-line-gpu: #a78bfa;
        --color-chart-line-gpu-mem: #fbbf24;
        --color-chart-wow-positive: #66bb6a;
        --color-chart-wow-negative: #ef5350;
        --color-chart-wow-neutral: #b0b0b0;
    }

    /* ── More contrast (the operating system's own setting) ──
       @media (prefers-contrast: more) is what someone has chosen in macOS,
       iOS, Windows or Android; nothing in the app asks for it. Text is at
       least 7:1 and lines, icons and borders at least 4.5:1, on the page and
       on every surface they are read on (tests/test_prefers_contrast.py
       measures each pair). Only the tokens that carry text, lines and
       colours change: the surfaces, the washes and the buttons' fills stay,
       so nothing moves. After both theme blocks above, same specificity, so
       these win. */
    @media (prefers-contrast: more) {
        .body--light {
            --color-text-primary: #000000;
            --color-text-secondary: #111827;
            --color-text-tertiary: #343b47;
            --color-text-muted: #404040;
            --color-text-faint: #4d4d4d;
            --color-border: #1f2937;
            --color-border-subtle: #4b5563;
            --color-text-danger: #8f1919;
            --color-text-delete: #721c24;
            --color-status-ok-border: #1b5e20;
            --color-status-error-border: #8f1919;
            --color-severity-info-border: #0b3d91;
            --color-severity-info-icon: #0b3d91;
            --color-severity-info-link: #0b3d91;
            --color-severity-maint-border: #8a3b00;
            --color-severity-maint-icon: #8a3b00;
            --color-severity-maint-link: #7a2e00;
            --color-severity-incident-border: #8b0000;
            --color-severity-incident-icon: #8b0000;
            --color-severity-incident-link: #7f0000;
            --color-warning-border: #7c3a00;
            --color-warning-icon: #92400e;
            --color-review-accent: #4c2fa6;
            --color-review-text: #1e1048;
            --color-edit-accent: #0b5c50;
            --color-edit-text: #0a2f29;
            --color-highlight-frame: #5c4700;
            --color-highlight-text: #000000;
            --color-comment-line: #7a0d4e;
            --color-find-line: #1d4e75;
            --color-help-about-icon: #1e3a8a;
            --color-help-privacy-icon: #78350f;
            --color-help-support-icon: #14532d;
            --color-chart-bar-current: #3730a3;
            --color-chart-bar-previous: #047857;
            --color-chart-bar-primary: #082954;
            --color-chart-bar-secondary: #2e6b32;
            --color-chart-line-cpu: #1d4ed8;
            --color-chart-line-memory: #047857;
            --color-chart-line-gpu: #6d28d9;
            --color-chart-line-gpu-mem: #92400e;
            --color-chart-wow-positive: #1b5e20;
            --color-chart-wow-negative: #8f1919;
            --color-chart-wow-neutral: #595959;
            --color-brand-primary: #082954;
            --color-stats-heading: #000000;
            --color-stats-text: #1f2937;
            --color-btn-delete-text: #721c24;
            --color-tooltip-fill: #424242;
            --focus-ring-width: 4px;
        }
        .body--dark {
            --color-text-primary: #ffffff;
            --color-text-secondary: #f3f4f6;
            --color-text-tertiary: #e0e3e7;
            --color-text-muted: #d1d5db;
            --color-text-faint: #c3c8cf;
            --color-border: #e5e7eb;
            --color-border-subtle: #b8bec7;
            --color-text-danger: #ffa8a0;
            --color-text-delete: #ffb4b4;
            --color-status-ok-border: #81c784;
            --color-status-error-border: #ffa8a0;
            --color-severity-info-border: #90caf9;
            --color-severity-info-icon: #90caf9;
            --color-severity-info-link: #90caf9;
            --color-severity-maint-border: #ffd699;
            --color-severity-maint-icon: #ffd699;
            --color-severity-maint-link: #ffd699;
            --color-severity-incident-border: #ffb3b3;
            --color-severity-incident-icon: #ffb3b3;
            --color-severity-incident-link: #ffb3b3;
            --color-warning-border: #ffd54f;
            --color-warning-icon: #ffd54f;
            --color-review-accent: #cfc2ff;
            --color-review-text: #ffffff;
            --color-edit-accent: #8fe3d3;
            --color-edit-text: #ffffff;
            --color-highlight-frame: #ffe082;
            --color-highlight-text: #ffffff;
            --color-comment-line: #ffb3de;
            --color-find-line: #b3d4f2;
            --color-help-about-icon: #90caf9;
            --color-help-privacy-icon: #ffd699;
            --color-help-support-icon: #a5d6a7;
            --color-chart-bar-current: #a5b4fc;
            --color-chart-bar-previous: #6ee7b7;
            --color-chart-bar-primary: #90caf9;
            --color-chart-bar-secondary: #81c784;
            --color-chart-line-cpu: #93c5fd;
            --color-chart-line-memory: #6ee7b7;
            --color-chart-line-gpu: #c4b5fd;
            --color-chart-line-gpu-mem: #fcd34d;
            --color-chart-wow-positive: #81c784;
            --color-chart-wow-negative: #ffa8a0;
            --color-chart-wow-neutral: #d1d5db;
            --color-brand-primary: #9cc9f0;
            --color-stats-heading: #ffffff;
            --color-stats-text: #e0e3e7;
            --color-btn-delete-text: #ffb4b4;
            --color-btn-delete-border: var(--color-border-subtle);
            --color-btn-primary-border: #90caf9;
            --color-btn-edit-border: #90caf9;
            --focus-ring-width: 4px;
        }
    }

    /* ── Dark mode overrides for Quasar components ── */
    .body--dark .q-table,
    .body--dark .q-table__top,
    .body--dark .q-table__middle,
    .body--dark .q-table__bottom,
    .body--dark .q-table__card,
    .body--dark .q-table__container,
    .body--dark .q-table thead,
    .body--dark .q-table thead tr,
    .body--dark .q-table thead th,
    .body--dark .q-table tbody,
    .body--dark .q-table tbody tr,
    .body--dark .q-table tbody td,
    .body--dark .q-table .q-td,
    .body--dark .q-table .q-tr,
    .body--dark .q-table .q-table__bottom .q-table__control,
    .body--dark .q-table .q-table__bottom .q-table__separator {
        background-color: var(--color-bg-page) !important;
        color: var(--color-text-primary) !important;
    }
    .body--dark .q-card {
        background-color: var(--color-bg-surface);
        box-shadow: none !important;
        /* --color-bg-surface (#16181d) measured 1.18:1 against the page
           (#000000) -- effectively no visible edge at all once the shadow
           above is turned off. A rgba(0,0,0,0.5) shadow over a black page
           does not help either, since black-over-black is still black.
           --color-border (see its own definition) clears 3:1 against both
           the page and this card's own surface, so a real border replaces
           the shadow as the card's boundary. */
        border: 1px solid var(--color-border) !important;
    }
    .body--dark .q-header {
        background-color: var(--color-header-bg);
    }
    .body--dark .q-drawer {
        background-color: var(--color-bg-surface-alt);
    }
    .body--dark .table-style,
    .body--dark .table-style .q-table__top,
    .body--dark .table-style .q-table__middle,
    .body--dark .table-style .q-table__bottom,
    .body--dark .table-style .q-table__card,
    .body--dark .table-style .q-table__container,
    .body--dark .table-style thead,
    .body--dark .table-style thead tr,
    .body--dark .table-style thead th,
    .body--dark .table-style tbody,
    .body--dark .table-style tbody tr,
    .body--dark .table-style tbody td,
    .body--dark .table-style .q-td,
    .body--dark .table-style .q-tr,
    .body--dark .table-style .q-table__bottom .q-table__control,
    .body--dark .table-style .q-table__bottom .q-table__separator {
        background-color: var(--color-bg-page) !important;
        color: var(--color-text-primary) !important;
    }
    .body--dark .table-style p,
    .body--dark .table-style span,
    .body--dark .table-style label,
    .body--dark .table-style .q-field__native,
    .body--dark .table-style .text-3xl {
        color: var(--color-text-primary) !important;
    }
    .body--dark .table-style .q-btn.button-close,
    .body--dark .table-style .q-btn.delete-style,
    .body--dark .table-style .q-btn.default-style {
        border-color: var(--color-border) !important;
    }
    .body--dark .table-style th,
    .body--dark .table-style td {
        border-color: var(--color-border-subtle);
    }
    .body--dark .q-dialog .q-card {
        background-color: var(--color-bg-surface-alt) !important;
        color: var(--color-text-primary) !important;
    }
    .body--dark .q-dialog .q-card *:not(.q-checkbox):not(.q-checkbox *) {
        color: var(--color-text-primary) !important;
    }
    .body--dark .q-field--outlined .q-field__control:before {
        border-color: var(--color-border-subtle) !important;
    }
    .body--dark .q-separator {
        background-color: var(--color-border-subtle);
    }
    .body--dark .drop-shadow-md {
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.5);
    }

    /* ── Header logo auto-mode toggle ── */
    .body--dark .logo-light {
        display: none !important;
    }
    .body--light .logo-dark {
        display: none !important;
    }

    /* ── Header buttons ── */
    .header-btn,
    .header-btn .q-icon,
    .header-btn .q-btn__content {
        color: var(--color-text-primary) !important;
    }
    .q-btn.header-btn.q-btn--flat {
        border: none !important;
    }

    /* ── Page background and type ── */
    body {
        background-color: var(--color-bg-page);
        /* Quasar states Roboto on the body and again on several of its own
           controls, so both have to be answered or the interface ends up
           in two faces at once. */
        font-family: var(--font-sans);
    }
    .q-btn,
    .q-field,
    .q-item,
    .q-table,
    .q-tooltip,
    input,
    button,
    select,
    textarea {
        font-family: var(--font-sans);
    }

    /* ── Quasar chip ── */
    .q-chip {
        background-color: var(--color-brand-accent) !important;
        color: var(--color-text-primary) !important;
    }

    /* ── Button / action styles ── */
    .default-style {
        background-color: var(--color-brand-accent);
        border: 1px solid var(--color-border);
    }
    .default-style.disabled {
        background-color: var(--color-bg-disabled) !important;
        border: 1px solid var(--color-border-disabled) !important;
        opacity: 0.7;
    }
    .delete-style {
        background-color: var(--color-btn-delete-bg);
        color: var(--color-btn-delete-text) !important;
        border: 1px solid var(--color-btn-delete-border);
        /* min-width, not width: a fixed width clips the label instead of
           growing when the browser's text-zoom/reflow makes it wider
           (1.4.4, 1.4.10). */
        min-width: 150px;
    }
    .delete-style.disabled {
        background-color: var(--color-bg-disabled) !important;
        border: 1px solid var(--color-border-disabled) !important;
        opacity: 0.7;
    }
    .cancel-style {
        background-color: var(--color-bg-surface);
        color: var(--color-text-primary) !important;
        border: 1px solid var(--color-border);
        /* min-width, not width -- see .delete-style above. */
        min-width: 150px;
    }
    .button-default-style {
        background-color: var(--color-btn-primary-bg) !important;
        color: var(--color-btn-primary-text) !important;
        border: 1px solid var(--color-btn-primary-border) !important;
        min-width: 150px;
    }
    .button-replace {
        background-color: var(--color-bg-surface);
        color: var(--color-brand-primary) !important;
        border: 1px solid var(--color-brand-primary);
        min-width: 150px;
    }
    .button-replace-current {
        background-color: var(--color-brand-accent);
        color: var(--color-text-primary) !important;
        min-width: 150px;
    }
    .button-replace-prev-next {
        background-color: var(--color-bg-surface);
        color: var(--color-brand-primary) !important;
    }
    .button-close {
        background-color: var(--color-bg-surface);
        color: var(--color-text-primary) !important;
        min-width: 150px;
        border: 1px solid var(--color-border);
    }
    .button-user-status {
        background-color: var(--color-bg-surface);
        min-width: 150px;
        border: 1px solid var(--color-border);
    }
    .button-edit {
        background-color: var(--color-btn-edit-bg) !important;
        color: var(--color-btn-edit-text) !important;
        border: 1px solid var(--color-btn-edit-border) !important;
        min-width: 150px;
    }

    /* ── Upload dropzone ── */
    .dropzone-area {
        background-color: var(--color-bg-surface-alt);
        border-color: var(--color-border-subtle);
        color: var(--color-text-muted);
    }
    .dropzone-area:hover {
        background-color: var(--color-bg-surface-hover);
    }
    .dropzone-drag {
        background-color: var(--color-bg-surface-hover) !important;
    }
    /* The upload dialog's drop zone (design A): what to drop, and the way
       to choose instead. */
    .upload-dropzone {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 12px;
        padding: 40px 24px;
        border: 2px dashed var(--color-border-subtle);
        border-radius: 10px;
        text-align: center;
        cursor: pointer;
        box-sizing: border-box;
        width: 100%;
    }
    .upload-dropzone svg {
        color: var(--color-text-primary);
    }
    .upload-dropzone-title {
        font-size: 18px;
        font-weight: 600;
        color: var(--color-text-primary);
    }
    .upload-dropzone-or {
        font-size: 14px;
        color: var(--color-text-secondary);
    }
    .upload-dropzone-choose {
        display: inline-block;
        padding: 10px 22px;
        border-radius: 4px;
        font-size: 15px;
        background-color: var(--color-btn-primary-bg);
        color: var(--color-btn-primary-text);
        border: 1px solid var(--color-btn-primary-border);
    }
    .upload-limits {
        font-size: 13px;
        color: var(--color-text-muted);
    }

    /* ── Global dark mode button override ── */
    .body--dark .q-btn--flat {
        color: var(--color-text-primary) !important;
        border: 1px solid var(--color-border) !important;
    }
    .body--dark .q-btn--flat .q-icon,
    .body--dark .q-btn--flat .q-btn__content {
        color: var(--color-text-primary) !important;
    }
    /* Everything painted with the green accent (var(--color-brand-accent),
       #3d7a2e in dark mode) carries its label in var(--color-on-accent),
       white. .default-style, .q-chip and .recorder-primary all set their
       label to var(--color-text-primary) (and so does the flat-button
       override above), and #e6e8eb on #3d7a2e measures 4.25:1, short of the
       4.5:1 that 1.4.3 asks for text; white clears it at 5.22:1.
       .block, not just .q-btn__content: on /home a .default-style button
       sits inside the files table's own toolbar slot, which is a descendant
       of .q-table (class table-style), and .table-style span further down
       this file sets every span in the table -- .block, the innermost span
       a QBtn paints its label text in, included -- to
       var(--color-text-primary) with its own !important. Both rules are
       unlayered and !important, so between them specificity decides;
       .block needs naming here explicitly; .q-btn__content alone does not
       reach it, since color set on a parent is overridden, not inherited
       away, by a rule that names the child directly. */
    .body--dark .q-btn.default-style,
    .body--dark .q-btn.default-style .q-icon,
    .body--dark .q-btn.default-style .q-btn__content,
    .body--dark .q-btn.default-style .block,
    .body--dark .q-chip,
    .body--dark .q-chip .q-chip__content,
    .body--dark .q-chip .q-icon,
    .body--dark .recorder-primary,
    .body--dark .recorder-primary .q-icon,
    .body--dark .recorder-primary .q-btn__content,
    .body--dark .recorder-primary .block {
        color: var(--color-on-accent) !important;
    }
    /* The same again inside a dialog, and after the dialog rule near the top
       of the dark rules, which sets the colour of every descendant of
       .q-dialog .q-card with !important at five classes. A rule needs at
       least five classes and to come later to win; these have five or more
       and the later position, the chip and the recorder button by naming
       their class twice (tests/test_accent_label_contrast.py counts both).
       Without them a .default-style button in a dialog (the Create, Save
       and Add buttons of the administration dialogs and of Export) read
       back #e6e8eb, 4.25:1, while the same button outside a dialog read
       white. */
    .body--dark .q-dialog .q-card .q-btn.default-style,
    .body--dark .q-dialog .q-card .q-btn.default-style .q-icon,
    .body--dark .q-dialog .q-card .q-btn.default-style .q-btn__content,
    .body--dark .q-dialog .q-card .q-btn.default-style .block,
    .body--dark .q-dialog .q-card .q-chip.q-chip,
    .body--dark .q-dialog .q-card .q-chip .q-chip__content,
    .body--dark .q-dialog .q-card .q-chip .q-icon,
    .body--dark .q-dialog .q-card .recorder-primary.recorder-primary,
    .body--dark .q-dialog .q-card .recorder-primary .q-icon,
    .body--dark .q-dialog .q-card .recorder-primary .q-btn__content,
    .body--dark .q-dialog .q-card .recorder-primary .block {
        color: var(--color-on-accent) !important;
    }
    /* A tooltip is normally moved out of the card, but one that stays inside
       a dialog card would take the dialog rule's pale text colour and, in
       dark mode, vanish against its own pale background (1:1). */
    .body--dark .q-dialog .q-card .q-tooltip.q-tooltip--style,
    .body--dark .q-dialog .q-card .q-tooltip.q-tooltip--style * {
        color: var(--color-tooltip-text) !important;
    }

    /* ── Toasts (ui.notify) ── */
    /* Quasar paints a toast from its own palette and leaves the rest to
       defaults, which the app's rules then change: white text on
       positive (#21ba45) and info (#31ccec) measured 2.57:1 and 1.91:1,
       and the Close button -- Quasar's blue (#5898d4) in light mode,
       the dark-mode flat-button rule's #e6e8eb in dark -- measured
       1.19-2.09:1 and 1.38-5.22:1 across the four types. 1.4.3 asks
       4.5:1. The icon takes the text colour, so it follows.
       The text of every toast is one of two colours, each chosen for the
       background it sits on: Quasar's dark (#1d1d1d) on warning,
       positive and info (9.93 / 6.56 / 8.81:1), and white on negative
       (6.41:1), which is what it already was. The button and its focus
       ring then take that colour too, so they clear the same ratio on
       whatever the toast is painted with.
       Inheriting alone is not enough for the button: it reads its colour
       from the actions container, which Quasar gives its own primary
       blue, so the container is reset as well.
       The global focus ring is the brand colour, which measured 2.25:1
       on the red toast in light mode and 1.15-2.16:1 on all four in
       dark, under the 3:1 of 1.4.11.
       @layer theme for the same reason as the primary button below:
       these override !important rules, both Quasar's and the dark-mode
       flat-button rule above, and a layered !important beats an
       unlayered one regardless of specificity. */
    @layer theme {
        .q-notification.bg-warning,
        .q-notification.bg-positive,
        .q-notification.bg-info {
            color: #1d1d1d !important;
        }
        .q-notification.bg-negative {
            color: #ffffff !important;
        }
        .q-notification .q-notification__actions,
        .q-notification .q-notification__actions .q-btn.q-btn--flat,
        .q-notification .q-notification__actions .q-btn.q-btn--flat .q-btn__content,
        .q-notification .q-notification__actions .q-btn.q-btn--flat .block,
        .q-notification .q-notification__actions .q-btn.q-btn--flat .q-icon {
            color: inherit !important;
        }
        .body--dark .q-notification .q-notification__actions .q-btn.q-btn--flat {
            border-color: currentColor !important;
        }
        .q-notification .q-notification__actions .q-btn.q-btn--flat:focus-visible {
            outline-color: currentColor !important;
        }
    }

    /* Quasar sizes a toast to its message (inline-flex, up to 65vw), so
       the four types stacked at different widths, and the same type did
       too from one message to the next. They are all one width now:
       26rem. Measured on the app's 74 messages (a name or a count
       stood in for by six characters): 26rem keeps 57 on one line, 17
       on two and 1 on three. 32rem kept 71 on one line but left the
       short ones ("Nothing to undo") adrift in 258px of empty toast;
       24rem wrapped a third of them. Never wider than the window less
       the toast's own 10px margins, so a narrow window gets a
       full-width toast rather than one pushed off the edge. Two classes,
       to win over Quasar's own .q-notification whichever sheet comes
       last; no !important needed. */
    .q-notification.q-notification--standard,
    .q-notification.q-notification--multi-line {
        width: min(26rem, calc(100vw - 20px));
        max-width: none;
    }

    /* ── Editor toolbar ── */
    /* Stays put while the caption list scrolls under it: every one of its
       actions applies to the document as a whole, so scrolling away from
       them meant scrolling back up to save. */
    .editor-toolbar {
        position: sticky;
        top: 0;
        z-index: 20;
        background-color: var(--color-bg-surface);
        /* No rule under it: the toolbar and the editor are one surface,
           and its own background already hides what scrolls beneath. */
        padding: 0.5rem 0.25rem;
    }
    /* On the page's own black, the same as the panels themselves. */
    .body--dark .editor-toolbar {
        background-color: var(--color-bg-page);
    }
    /* Actions that belong together sit together, divided by a rule rather
       than by spacing alone -- undo/redo, then the document's own actions,
       then the ones that only look at it. */
    .editor-toolbar-group {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    .editor-toolbar .q-separator--vertical {
        height: 1.5rem;
        align-self: center;
        margin: 0 0.25rem;
        /* A quiet rule: it only groups the buttons, and is decoration
           rather than a boundary anyone has to see (so no 3:1 to meet).
           The theme's border grey drew it as strongly as the outlined
           buttons beside it. */
        background-color: #d9dce1 !important;
    }
    .body--dark .editor-toolbar .q-separator--vertical {
        background-color: #3a3f46 !important;
    }

    /* The document's own name, at the head of the toolbar: it says what is
       being edited, which is a title, not a detail to be looked up at the
       bottom of a panel. Capped and ellipsised -- a filename can be long
       enough to push everything else off the row. */
    /* ── Video information dialog ── */
    /* What is open and what is in it. Read when a reader wonders rather than
       while they work, so it lives behind a button instead of taking a strip
       of the toolbar -- which also leaves room to say what each figure
       means, which a row of bare numbers never had. */
    .editor-info-card {
        min-width: 26rem;
        max-width: 32rem;
    }
    .editor-info-rows {
        gap: 0.85rem;
        width: 100%;
    }
    /* Each figure is a small heading with its answer under it, rather than
       a name in one column and a value in another: the two-column form gave
       every label a fixed 8rem whatever it said, and a filename -- the one
       value with no room to spare -- got what was left. */
    .editor-info-row {
        display: flex;
        flex-direction: column;
        gap: 0.1rem;
        width: 100%;
    }
    .editor-info-label {
        font-weight: 600;
        color: var(--color-text-primary);
    }
    .editor-info-value {
        min-width: 0;
        gap: 0.1rem;
        padding-left: 0.25rem;
    }
    .editor-info-figure {
        color: var(--color-text-primary);
        font-variant-numeric: tabular-nums;
        /* A filename has no spaces to break at and is often long. */
        overflow-wrap: anywhere;
    }
    /* Italic, so the sentence saying what a figure means cannot be read as
       another figure. */
    .editor-info-explanation {
        font-size: 0.8125rem;
        font-style: italic;
        color: var(--color-text-secondary);
    }

    /* ── Editor toolbar buttons (flat, no border, subtle bg in dark mode) ── */
    .editor-btn {
        border: none !important;
    }
    /* Sized to their own label rather than to a shared floor. A fixed
       130px made six different actions read as one undifferentiated wall
       of boxes, and left Save no way to stand out from Shortcuts. */
    .editor-toolbar-btn {
        min-width: 0 !important;
        padding: 0 0.75rem !important;
    }
    .body--light .q-btn.editor-btn {
        background-color: var(--color-bg-surface) !important;
        border: 1px solid var(--color-border-subtle) !important;
        color: var(--color-text-primary) !important;
    }
    .body--light .q-btn.editor-btn:hover {
        background-color: var(--color-bg-surface-alt) !important;
    }
    .body--light .q-btn.editor-btn .q-icon,
    .body--light .q-btn.editor-btn .q-btn__content {
        color: var(--color-text-primary) !important;
    }
    .body--light .q-btn.editor-btn[disabled] {
        background-color: var(--color-bg-surface) !important;
        border: 1px solid var(--color-border-subtle) !important;
        opacity: 0.4;
    }
    /* Dark mode: the same black the editor panels sit on, drawn white, and
       nothing framing it -- the global .q-btn--flat rule gives every flat
       button a border, so it is turned off here explicitly. */
    .body--dark .q-btn.editor-btn {
        background-color: var(--color-bg-page) !important;
        border: none !important;
        color: #ffffff !important;
    }
    .body--dark .q-btn.editor-btn:hover {
        background-color: var(--color-bg-surface-alt) !important;
    }
    .body--dark .q-btn.editor-btn .q-icon,
    .body--dark .q-btn.editor-btn .q-btn__content {
        color: #ffffff !important;
    }
    .body--dark .q-btn.editor-btn[disabled] {
        background-color: var(--color-bg-page) !important;
        border: none !important;
        opacity: 0.4;
    }

    /* Toolbar design A: the text's own actions (undo, redo, search,
       validate) are quiet -- no box around each, only a hover -- the
       looked-up ones (shortcuts, info, close) are icons, and Export and
       Save are the two outlined buttons. */
    .body--light .q-btn.editor-btn.editor-quiet,
    .body--light .q-btn.editor-btn.editor-quiet[disabled],
    .body--light .q-btn.editor-btn.editor-icon {
        background-color: transparent !important;
        border-color: transparent !important;
    }
    .body--light .q-btn.editor-btn.editor-quiet:hover,
    .body--light .q-btn.editor-btn.editor-icon:hover {
        background-color: var(--color-bg-surface-alt) !important;
    }
    .editor-icon {
        min-width: 0 !important;
        width: 2.5rem;
        padding: 0 !important;
    }
    .body--dark .q-btn.editor-btn.editor-outlined {
        border: 1px solid var(--color-border) !important;
    }

    /* ── Primary button contrast (Quasar color=primary / toggle-color=primary) ── */
    /* Found while re-checking F-72 with axe rather than by eye, and not
       actually dark-mode-specific despite where the old version of this
       rule lived: Quasar's own "bg-primary" utility paints #5898d4 from
       its JS config regardless of .body--light/dark, and white text on it
       measures 3.06:1 in both -- on the theme toggle's own selected
       segment (pages/user.py) and on any plain color=primary button
       (several Save/Close buttons elsewhere use it). --color-btn-primary-*
       already carries a themed pair meant for exactly this (see
       .button-default-style above, a custom class that already reads
       them without trouble), so the fix is applying that pair here too,
       not one theme's version of it.
       Doing so needs @layer: "bg-primary" and "text-white" both carry
       !important from inside the quasar_importants layer, and for
       !important declarations the cascade runs layer priority in
       reverse, so an unlayered rule -- this one, before this change --
       loses to every layered !important no matter its own specificity.
       @layer theme is declared first, which for !important rules makes it
       the strongest layer of all; the focus-ring fix above already
       relies on the same thing. Measured after moving it in and adding
       color: #5898d4/white becomes the themed pair, in both themes. */
    @layer theme {
        .q-btn.bg-primary {
            background-color: var(--color-btn-primary-bg) !important;
            color: var(--color-btn-primary-text) !important;
            border: 1px solid var(--color-btn-primary-border) !important;
        }
    }

    /* ── Table action buttons ── */
    .table-btn-edit {
        background-color: var(--color-bg-surface) !important;
        color: var(--color-text-primary) !important;
        border: 1px solid var(--color-border) !important;
    }
    .table-btn-transcribe {
        background-color: var(--color-btn-primary-bg) !important;
        color: var(--color-btn-primary-text) !important;
        border: 1px solid var(--color-btn-primary-border) !important;
    }

    /* A recording made in the recorder, marked at the right edge of its
       filename's cell so the marks form one column. */
    /* The filename column takes whatever width the other columns leave
       (width: 100%) but never asks for more than that (max-width: 0), so
       a long name truncates instead of widening the table -- and shows
       more of itself as the window grows. */
    .jobs-filename-cell {
        width: 100%;
        max-width: 0;
        /* A floor, or a narrow window squeezed the name to nothing: the
           other columns never shrink below their own text.  On the cell,
           not the text, so the column itself makes room for it. */
        min-width: 16rem;
    }
    .jobs-filename {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem;
        min-width: 0;
    }
    .jobs-recording-badge-placeholder {
        visibility: hidden;
    }
    .jobs-filename-text {
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .jobs-recording-badge {
        flex: none;
        padding: 2px 6px;
        gap: 2px;
        vertical-align: middle;
        font-weight: 500;
        background-color: var(--color-bg-surface-alt) !important;
        color: var(--color-text-secondary) !important;
        border: 1px solid var(--color-border-subtle);
    }

    /* ── Table ── */
    .table-style th {
        font-size: 14px;
    }
    .table-style tr {
        font-size: 14px;
    }

    /* ── Upload area ── */
    .upload-style {
        width: 100%;
        /* min-height, not height: a fixed height clips the dropzone's own
           label/icon instead of growing when text-zoom/reflow makes its
           content taller (1.4.4, 1.4.10). */
        min-height: 200px;
    }

    /* ── Deletion warning ── */
    .deletion-warning {
        color: var(--color-text-danger);
        font-weight: 500;
        display: flex;
        align-items: center;
        gap: 4px;
    }
    .deletion-warning-icon {
        font-size: 18px;
    }
    .body--dark .deletion-warning {
        color: #ff8a80;
        font-weight: 700;
    }
    .body--dark .deletion-warning-icon {
        color: #ff8a80;
    }

    /* ── Tooltip ── */
    /* A tooltip is as wide as its text up to a limit, then wraps. The old
       white-space: nowrap kept every tip on one line, so a long one ran off
       the edge of a narrow screen or a text-zoomed page (WCAG 1.4.10).
       width: max-content keeps a short tip exactly as it was.
       The limit is ours, over Quasar's own: where a tip reaches the
       window's edge, Quasar pulls it in and sets its max-width to the width
       it measured, rounded to whole pixels. Rounded down (a text 72.05px
       wide given 72px), the last word broke onto a line of its own, in a
       tip that fitted on one; which tips broke depended on how the browser
       measured the font. Ours still keeps a tip inside the window. */
    /* Colours from the tooltip tokens. Quasar's own are #fafafa on #757575
       (4.41:1). Two classes, so this wins whichever stylesheet comes first;
       a tooltip is moved to the end of <body> (or of its dialog), outside
       .q-card, so the dialog rule above does not reach it. */
    .q-tooltip.q-tooltip--style {
        background: var(--color-tooltip-fill);
        color: var(--color-tooltip-text);
    }
    .q-tooltip {
        font-size: 14px;
        width: max-content;
        max-width: min(320px, calc(100vw - 32px)) !important;
        white-space: normal;
        overflow-wrap: break-word;
    }

    /* ── Status page cards ── */
    .status-card {
        padding: 24px;
        border-radius: 8px;
        margin-bottom: 16px;
    }
    .status-ok {
        background-color: var(--color-status-ok-bg);
        border-left: 4px solid var(--color-status-ok-border);
    }
    .status-error {
        background-color: var(--color-status-error-bg);
        border-left: 4px solid var(--color-status-error-border);
    }
    .status-icon {
        font-size: 24px;
        margin-right: 12px;
    }

    /* Skip to content (WCAG 2.4.1) */
    .skip-link {
        position: absolute;
        left: -9999px;
        top: 0;
        z-index: 10000;
        padding: 10px 16px;
        background-color: var(--color-bg-surface);
        color: var(--color-text-primary);
        border: 2px solid var(--color-brand-primary);
        border-radius: 0 0 4px 0;
        text-decoration: underline;
        font-weight: 600;
    }
    .skip-link:focus,
    .skip-link:focus-visible {
        left: 0;
    }

    /* Global focus indicator (WCAG 2.4.7) - NEW
       Two things are needed here, both verified in the browser:

       1. !important. Quasar resets the outline on its own components.
       2. @layer theme. NiceGUI declares
          @layer theme, base, quasar, nicegui, components, utilities, overrides,
          quasar_importants
          and imports Quasar into those layers. For !important declarations the
          cascade REVERSES layer order, so an earlier layer wins - and an unlayered
          !important loses to every layered one. A plain
          ":focus-visible { outline: ... !important }" in an unlayered <style>
          therefore has no effect on q-btn, even though :focus-visible matches.
          Putting it in the first layer, theme, makes it win.

       Measured on the collapsed/expanded drawer button: without this the computed
       style stays outline: none 0px; with it, outline: solid 3px.

       Two exclusions were added after the rule shipped, both found by testing
       the running page rather than by reading this rule:

       -- [tabindex] excludes tabindex="-1" (the closing :not()). That value is
          used for two different things: a control reachable by script but
          skipped by Tab, and a plain landmark used only as a fragment/script
          focus target -- see the skip-link target in common.py. The second is
          not a control, and a ring around one is a box with nothing in it to
          explain why it's there, which is exactly what a PR reviewer flagged
          against that target. The bare :focus-visible on the first line needs
          the same exclusion: activating the skip link focuses that target from
          a keyboard action, and the browser carries the keyboard modality over,
          so it matched :focus-visible on arrival same as anything else would.
          Measured: without :not() here, the skip-link target still took the
          ring even though [tabindex] on its own line already excluded it.

       -- input, textarea and [contenteditable] are excluded too, and handled
          by their own rule just below instead. Reported directly: clicking a
          text input with the mouse left it ringed, and so did a field that
          autofocuses with no interaction at all (the encryption passphrase
          dialog). Measured cause: the browser's own :focus-visible heuristic,
          which correctly tells keyboard from pointer focus for buttons and
          links, does not do the same job for text-entry controls -- a plain
          mouse click still matches it there. CSS alone cannot tell those cases
          apart for text entry, so this rule leaves them out and the modality
          script below decides for them instead. */
    @layer theme {
        :is(
            :focus-visible,
            a:focus-visible,
            .q-btn:focus-visible,
            .q-item:focus-visible,
            .q-checkbox:focus-visible,
            .q-toggle:focus-visible,
            [tabindex]:focus-visible
        ):not([tabindex="-1"]):not(input):not(textarea):not([contenteditable]) {
            outline: var(--focus-ring-width, 3px) solid var(--color-brand-primary) !important;
            outline-offset: 2px !important;
        }
    }

    /* Text inputs, textareas and contenteditable, carved out above and
       handled here instead -- see the exclusion note in the rule above for
       why. scribe-user-is-tabbing is set by the script at the bottom of this
       file from a Tab keydown and cleared from mousedown/pointerdown, so the
       ring only appears once the browser has actually seen a keyboard.

       The outline: none just below is deliberately not gated and not
       !important: Quasar's own inputs already reset their outline in Quasar's
       base styles, so this changes nothing for a q-field, but a plain
       [contenteditable] built without Quasar has no such reset and would
       otherwise fall back to the browser's own default focus outline, which
       is not gated on anything. The transcript editor's own contenteditable
       (utils/transcript_editor.py/.js) already has its own focus-visible
       rules for word-marking (see below) and was not re-measured here -- this
       is precautionary for [contenteditable] in general, not a claim about
       what that element does today. Un-!important, so the gated rule after it
       still wins whenever scribe-user-is-tabbing applies. */
    @layer theme {
        input:focus-visible,
        textarea:focus-visible,
        [contenteditable]:focus-visible {
            outline: none;
        }
    }
    @layer theme {
        body.scribe-user-is-tabbing input:focus-visible,
        body.scribe-user-is-tabbing textarea:focus-visible,
        body.scribe-user-is-tabbing [contenteditable]:focus-visible {
            outline: var(--focus-ring-width, 3px) solid var(--color-brand-primary) !important;
            outline-offset: 2px !important;
        }
    }

    /* Hidden visually, still read by screen readers */
    .sr-only {
        position: absolute;
        width: 1px;
        height: 1px;
        padding: 0;
        margin: -1px;
        overflow: hidden;
        clip: rect(0, 0, 0, 0);
        white-space: nowrap;
        border: 0;
    }

    /* ── Drawer / menu ── */
    /* The hover/active fill (--color-bg-surface-hover, set here and in
       menu_active_style below) measured 1.1:1 (light, vs its own
       --color-bg-surface-alt drawer background) and 1.18:1 (dark) -- both far
       under 1.4.11's 3:1 for a state indicator. Making the fill itself hit
       3:1 turned out to be a dead end for dark mode: the darkest value that
       clears 3:1 against the drawer (#1e2128) has a luminance of ~0.146,
       but the menu text (--color-text-primary, #e6e8eb, inherited onto
       every label) needs the fill's luminance under ~0.140 to keep its own
       4.5:1 (1.4.3) -- the two requirements do not overlap, so no single
       fill colour satisfies both at once. An inset left-edge stripe sidesteps
       the conflict: it is a graphical object the text does not sit on, so
       only 1.4.11 applies to it, and --color-border already clears 3:1
       against both drawers (4.39:1 light, 4.71:1 dark -- see its own
       definition) with no new token needed. The existing background tint is
       left in place as a secondary, non-required cue; box-shadow (not a
       real border) so no element changes size when the stripe appears. */
    .menu-item {
        box-shadow: inset 3px 0 0 0 transparent;
    }
    .menu-item:hover {
        background-color: var(--color-bg-surface-hover);
        box-shadow: inset 3px 0 0 0 var(--color-border);
    }
    /* The link itself stays white-space: nowrap (menu_item_style), which a
       label inherits and which cut a long label off at 200% text size
       without any ellipsis. Letting the label wrap changes nothing while it
       fits; mini mode clips the label separately, below (WCAG 1.4.4). */
    .menu-label {
        white-space: normal;
        overflow-wrap: anywhere;
        min-width: 0;
    }
    .q-drawer--mini .menu-header {
        display: none;
    }
    .q-drawer--mini .menu-separator {
        margin: 4px 0;
    }
    .q-drawer--mini .menu-item {
        justify-content: center;
        padding: 10px 0;
        gap: 0;
    }
    .q-drawer--mini .menu-item .q-icon {
        margin: 0;
    }
    /* Mini mode used to hide the label with display: none, which removed the
       link's accessible name and left the icon ligature ("folder") as the only
       text. Clip it visually instead so the name remains available to screen
       readers. (WCAG 4.1.2) */
    .q-drawer--mini .menu-label {
        position: absolute;
        width: 1px;
        height: 1px;
        padding: 0;
        margin: -1px;
        overflow: hidden;
        clip: rect(0, 0, 0, 0);
        white-space: nowrap;
        border: 0;
    }

    /* ── Announcement banners ── */
    .announcement-banner a {
        color: var(--color-severity-info-link);
        text-decoration: underline;
        font-weight: 500;
    }
    .announcement-banner a:hover {
        text-decoration: underline;
        opacity: 0.8;
    }
    .announcement-banner.severity-maintenance a {
        color: var(--color-severity-maint-link);
    }
    .announcement-banner.severity-major_incident a {
        color: var(--color-severity-incident-link);
    }

    .severity-info {
        background-color: var(--color-severity-info-bg);
        border-bottom: 1px solid var(--color-severity-info-border);
    }
    .severity-maintenance {
        background-color: var(--color-severity-maint-bg);
        border-bottom: 1px solid var(--color-severity-maint-border);
    }
    .severity-major_incident {
        background-color: var(--color-severity-incident-bg);
        border-bottom: 1px solid var(--color-severity-incident-border);
    }

    /* ── Admin: group/customer cards ── */
    .body--dark .admin-card {
        background-color: var(--color-bg-surface-alt) !important;
    }

    /* ── User settings (pages/user.py) ── */
    /* Cards: one column on a phone, two from 52rem -- Account, Theme and
       Sunet Drive on the left, Email notifications on the right. Two
       real columns, each read top to bottom, so the page, the keyboard
       and a phone all go Account, Theme, Sunet Drive, Email
       notifications. */
    .settings {
        width: 100%;
        max-width: 72rem;
        container-type: inline-size;
    }
    .settings-grid {
        display: grid;
        grid-template-columns: minmax(0, 1fr);
        gap: 1.5rem;
        align-items: start;
    }
    .settings-column {
        display: flex;
        flex-direction: column;
        gap: 1.5rem;
        min-width: 0;
    }
    @container (min-width: 52rem) {
        .settings-grid {
            grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        }
    }
    .settings-card {
        width: 100%;
        min-width: 0;
        background: var(--color-bg-surface);
        border-radius: 1rem;
        box-shadow: 0 2px 10px var(--color-shadow-light);
        border: 1px solid color-mix(in srgb, var(--color-border-subtle) 35%, transparent);
        padding: 1.25rem 1.5rem;
        container-type: inline-size;
        display: flex;
        flex-direction: column;
        gap: 1rem;
    }
    .settings-card-head {
        display: flex;
        align-items: flex-start;
        gap: 0.75rem;
    }
    .settings-card-head > .q-icon {
        font-size: 1.5rem;
        color: var(--color-brand-primary);
        margin-top: 0.125rem;
    }
    .settings-card-title {
        font-size: 1.25rem;
        font-weight: 600;
        line-height: 1.3;
        color: var(--color-text-primary);
    }
    .settings-card-summary,
    .settings-row-summary,
    .settings-group-summary,
    .settings-option-summary,
    .settings-hint {
        font-size: 0.9375rem;
        color: var(--color-text-secondary);
    }
    /* Who: a box of its own, the name large, the role beside it. */
    .settings-identity {
        display: flex;
        flex-direction: column;
        gap: 0.125rem;
        padding: 0.875rem 1rem;
        border-radius: 0.75rem;
        background: var(--color-bg-surface-alt);
        border-left: 4px solid var(--color-brand-primary);
    }
    .settings-identity-summary {
        font-size: 0.875rem;
        color: var(--color-text-secondary);
    }
    .settings-identity-line {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.25rem 0.625rem;
    }
    .settings-identity-name {
        font-size: 1.125rem;
        font-weight: 600;
        overflow-wrap: anywhere;
    }
    .settings-role {
        font-size: 0.8125rem;
        font-weight: 600;
        padding: 0.0625rem 0.5rem;
        border-radius: 999px;
        border: 1px solid var(--color-brand-primary);
        color: var(--color-brand-primary);
    }
    /* Name and value side by side; the value under its name on a narrow card. */
    .settings-list {
        display: grid;
        grid-template-columns: max-content minmax(0, 1fr);
        gap: 0.625rem 1.5rem;
        margin: 0;
    }
    .settings-list dt {
        color: var(--color-text-secondary);
    }
    .settings-list dd {
        margin: 0;
        color: var(--color-text-primary);
        overflow-wrap: anywhere;
        min-width: 0;
    }
    .settings-mono {
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 0.875rem;
    }
    @container (max-width: 26rem) {
        .settings-list {
            grid-template-columns: minmax(0, 1fr);
            gap: 0.125rem;
        }
        .settings-list dd {
            margin-bottom: 0.5rem;
        }
    }
    /* A line of its own: what it is, and its button beside it or under it. */
    .settings-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem 1rem;
        padding-top: 1rem;
        border-top: 1px solid color-mix(in srgb, var(--color-border-subtle) 35%, transparent);
    }
    .settings-row-first {
        padding-top: 0;
        border-top: none;
    }
    .settings-row-text {
        flex: 1 1 14rem;
        min-width: 0;
    }
    .settings-row-title {
        font-weight: 600;
    }
    .settings-button {
        min-height: 44px;
    }
    /* Signed in or not, above what logging out does. */
    .settings-status {
        margin-bottom: 0.375rem;
        display: inline-flex;
        align-items: center;
        gap: 0.375rem;
        font-size: 0.875rem;
        padding: 0.125rem 0.625rem;
        border-radius: 999px;
        background: var(--color-bg-surface-alt);
        color: var(--color-text-secondary);
    }
    .settings-status::before {
        content: "";
        width: 0.5rem;
        height: 0.5rem;
        border-radius: 50%;
        background: currentColor;
    }
    .settings-status.is-on {
        color: #166534;
        background: #dcfce7;
    }
    .body--dark .settings-status.is-on {
        color: #86efac;
        background: #14532d;
    }
    /* The address and its button side by side; the button under it on a
       narrow card. */
    .settings-email {
        display: grid;
        grid-template-columns: minmax(0, 1fr) auto;
        gap: 0.5rem 0.75rem;
        align-items: start;
    }
    @container (max-width: 26rem) {
        .settings-email {
            grid-template-columns: minmax(0, 1fr);
        }
        .settings-email .q-btn {
            justify-self: start;
        }
    }
    .settings-group {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        padding-top: 1rem;
        border-top: 1px solid color-mix(in srgb, var(--color-border-subtle) 35%, transparent);
    }
    .settings-group-title {
        font-size: 1rem;
        font-weight: 600;
        color: var(--color-text-primary);
    }
    .settings-group-summary {
        margin-bottom: 0.25rem;
    }
    /* A checkbox with its name, and what it is for under the name. */
    .settings-option {
        display: flex;
        flex-direction: column;
        padding: 0.125rem 0;
    }
    .settings-option-box {
        margin-left: -0.5rem;
        font-weight: 500;
    }
    .settings-option-summary {
        margin-left: 2rem;
        margin-top: -0.375rem;
    }
    /* The theme: three tiles, each a real radio button kept for the keyboard
       and screen readers but drawn as the tile; the chosen tile framed. */
    .settings-theme {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.5rem;
    }
    .settings-theme-choice {
        position: relative;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 0.375rem;
        padding: 0.75rem 0.5rem;
        min-height: 44px;
        border-radius: 0.75rem;
        border: 1px solid color-mix(in srgb, var(--color-border-subtle) 60%, transparent);
        text-align: center;
        cursor: pointer;
    }
    .settings-theme-choice input {
        position: absolute;
        opacity: 0;
        width: 1px;
        height: 1px;
        margin: 0;
    }
    .settings-theme-choice .q-icon {
        font-size: 1.5rem;
    }
    .settings-theme-choice:has(input:checked) {
        border: 2px solid var(--color-brand-primary);
        background: color-mix(in srgb, var(--color-brand-primary) 8%, transparent);
        font-weight: 600;
    }
    .settings-theme-choice:has(input:focus-visible) {
        outline: 2px solid var(--color-brand-primary);
        outline-offset: 2px;
    }
    .user-token-card {
        width: min(32rem, 100%);
        max-width: 100%;
    }

    /* ── Admin: user provisioning (pages/admin/rules.py) ──
       The announcements page (pages/admin/announcements.py) uses the same
       header, table and cards, so these classes are shared. */
    /* The title and the actions: side by side, the actions under the title
       on a phone and sharing its width. */
    .rules-header {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.75rem 1rem;
        width: 100%;
    }
    .rules-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .rules-actions .q-btn {
        min-height: 44px;
        min-width: 10rem;
    }
    @media (max-width: 600px) {
        .rules-actions {
            width: 100%;
        }
        .rules-actions .q-btn {
            flex: 1 1 auto;
            min-width: 0;
        }
    }
    /* A rule as a card on a phone: what it matches as a line of words,
       the value set apart; Test and Delete sharing the card's width. */
    /* The cards are used up to 900px for the rules, past the phone rules
       that style the cards on /home, so they carry their own. */
    .rule-card {
        width: 100%;
        /* A long name, description or example with no spaces breaks
           rather than taking the card past the screen. */
        overflow-wrap: anywhere;
        padding: 0.75rem;
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }
    .rule-card .jobs-card-name {
        font-weight: 600;
        overflow-wrap: anywhere;
    }
    .rule-card .jobs-card-meta {
        font-size: 0.8rem;
        color: var(--color-text-muted);
    }
    /* The rule's name opens it: the brand colour, underlined, rather than
       Quasar's lighter text-primary (3:1 on white). */
    .rule-name-link {
        color: var(--color-brand-primary);
        text-decoration: underline;
    }
    /* Long names and values wrap in the table, so all its columns fit. */
    .rules-table td.rules-col-wrap {
        white-space: normal;
        overflow-wrap: anywhere;
        min-width: 8rem;
        max-width: 16rem;
    }
    .rules-table td.rules-col-match {
        max-width: 24rem;
    }
    /* The search as wide as the card on a phone. */
    @media (max-width: 700px) {
        .rules-table .q-table__top .q-field {
            width: 100%;
        }
    }
    .rules-actions .q-btn {
        flex: 1 1 auto;
    }
    .rule-card-match {
        overflow-wrap: anywhere;
    }
    .rule-card-value,
    .rule-card-claim {
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 0.9375em;
    }
    .rule-card-actions {
        display: flex;
        gap: 0.5rem;
    }
    .rule-card-actions .q-btn {
        flex: 1 1 0;
        min-height: 44px;
        border: 1px solid var(--color-border-subtle);
    }

    /* ── Admin: users ── */
    .users-table {
        width: 100%;
        height: calc(100vh - 160px - var(--banner-offset, 0px));
        box-shadow: none;
        font-size: 18px;
    }
    /* The title on the left, the controls together on the right (as
       before): the search, then the actions level with it; the filters
       open under the search. */
    .users-header {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-start;
        justify-content: space-between;
        gap: 0.75rem 1rem;
        width: 100%;
    }
    .users-title {
        min-height: 44px;
        display: flex;
        align-items: center;
    }
    .users-toolbar {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-start;
        justify-content: flex-end;
        gap: 0.75rem 1rem;
        flex: 1 1 auto;
    }
    .users-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .users-actions .q-btn {
        min-width: 9rem;
        min-height: 44px;
    }
    /* The search, the filter button and the filters under them: one
       group on the right, the filters in a box of their own under the
       search, the same width, so they are seen to belong together. */
    .users-find-group {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
        flex: 0 1 26rem;
        min-width: 0;
    }
    .users-find {
        display: flex;
        align-items: center;
        gap: 0.25rem;
    }
    .users-search {
        flex: 1 1 auto;
        min-width: 0;
    }
    .users-filter-toggle {
        min-width: 44px;
        min-height: 44px;
        color: var(--color-text-primary);
    }
    /* Open: a tint behind the funnel, as well as aria-expanded. */
    .users-filter-toggle[aria-expanded="true"] {
        background: color-mix(in srgb, currentColor 14%, transparent);
    }
    .users-filters {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.5rem;
        padding: 0.75rem;
        border: 1px solid var(--color-border-subtle);
        border-radius: 4px;
        background: var(--color-bg-surface);
    }
    .users-filter {
        min-width: 0;
    }
    /* All filters one size, two to a line; Clear filters in the right-hand
       cell after them, so an odd number of filters leaves no hole. */
    .users-filter-clear {
        grid-column: -2 / -1;
        justify-self: end;
        min-height: 44px;
        margin-bottom: -0.5rem;
        color: var(--color-brand-primary);
        text-decoration: underline;
    }
    .users-count {
        width: 100%;
        font-size: 0.875rem;
    }
    /* A phone: the users as cards (grid mode, pages/admin/users.py), the
       list as long as it is rather than a box of its own to scroll in;
       the search first and full width (first in the page too), the
       actions sharing the line under it. */
    @media (max-width: 700px) {
        .users-table {
            height: auto;
            font-size: 1rem;
        }
        .users-toolbar {
            width: 100%;
        }
        .users-find-group {
            flex: 1 1 100%;
        }
        .users-actions {
            width: 100%;
            flex-wrap: nowrap;
        }
        .users-actions .q-btn {
            flex: 1 1 0;
            min-width: 0;
        }
    }

    /* ── Summary cards (group statistics, Groups) ── */
    /* The speaker statistics of a transcription: a dialog wider than the
       information box (a table of ten columns, which scrolls in its own
       region where it is wider than the card), the same look inside. */
    .speaker-stats-dialog .q-dialog__inner--minimized > div {
        max-width: min(60rem, 96vw) !important;
        width: 100%;
    }
    .speaker-stats-card {
        width: 100%;
        gap: 1rem;
    }
    /* No padding below: the footer sticks at the edge of what it scrolls in,
       and with the card's own 1rem under it the text scrolled past through
       that 1rem, under Close. The footer carries the space instead. Two
       classes, so the card's own padding (one class) never wins. */
    .speaker-stats-dialog .speaker-stats-card {
        padding-bottom: 0;
    }
    .speaker-stats-body {
        gap: 2rem;
    }
    /* A heading and what it is about, close together: the sections are what
       is set apart. */
    .speaker-stats-section {
        gap: 0.5rem;
        min-width: 0;
    }
    /* The table brings a top margin of its own (the other tables' charts
       want it) and its header cells a top padding: under a heading that
       made it a third further from the heading's text than the bars and the
       notes are. The heading and what it is about sit as close here as in
       the other two sections; the header's text is bottom-aligned, so the
       padding above it is only space. */
    .speaker-stats-body .chart-data table {
        margin-top: 0;
    }
    .speaker-stats-body .chart-data thead th {
        padding-top: 0;
    }
    .speaker-stats-heading {
        font-size: 1.125rem;
        font-weight: 600;
        color: var(--color-text-primary);
        text-wrap: balance;
    }
    /* The heading already sits close to its table: the table's own space
       above it is for a table under a disclosure. */
    .speaker-stats-section .chart-data {
        margin-top: 0;
    }
    /* A summary sentence is short, and where it must break (a narrow phone,
       a larger text size) not with one word or a percentage on a line of
       its own. */
    .speaker-stats-sentence {
        font-size: 1rem;
        color: var(--color-text-primary);
        text-wrap: pretty;
    }
    /* Reading text is kept to a line a reader can follow; the table is not. */
    .speaker-stats-note {
        font-size: 0.9375rem;
        line-height: 1.4rem;
        color: var(--color-text-secondary);
        max-width: 68ch;
    }
    /* Three cards across where the body is wide enough for them, else one
       above the other -- never two and one over (a lone card on the second
       row looked unfinished). It is the width of the body that decides, not
       the window's, so the dialog being narrower than 60rem is accounted
       for; the length is in rem, so a larger text size gives way to one
       column sooner. Three columns of 12.5rem and their gaps are 39rem. */
    .speaker-stats-body {
        container-type: inline-size;
    }
    .speaker-stats-body .stats-tiles {
        /* The body is a column, and a column puts its children at the start
           and no wider than they need: left to that the list is as wide as
           its longest line and the columns have no room. */
        width: 100%;
        grid-template-columns: minmax(0, 1fr);
    }
    @container (min-width: 39rem) {
        .speaker-stats-body .stats-tiles {
            grid-template-columns: repeat(3, minmax(0, 1fr));
        }
    }
    /* The table's headers may break between words (a number column is as
       wide as its figures, not its header); a row's name and every figure
       stay on one line, and the region scrolls (.chart-scroll). */
    .speaker-stats-body .chart-scroll thead th {
        white-space: normal;
        min-width: 4.5rem;
        vertical-align: bottom;
    }
    /* Always in view, so focus can go to Close on opening without the card
       scrolling to its end and hiding the top of what it says. */
    .speaker-stats-footer {
        position: sticky;
        bottom: 0;
        padding-top: 0.5rem;
        /* The card's bottom padding, moved here (see the card): the space
           under Close is the footer's own and opaque, not a gap. */
        padding-bottom: 1rem;
        /* The card's own colour, not a token: in the dark theme the card is
           the alternate surface and a token for the page's surface drew a
           darker band behind Close. It must be opaque, for what scrolls
           under it. */
        background: inherit;
    }

    /* The summary as cards, as the files are on /home on a phone (the
       jobs-card look): side by side as far as they fit, else one above
       the other. */
    .stats-tiles {
        list-style: none;
        margin: 0;
        padding: 0;
        display: grid;
        /* Never wider than the card: 13rem is more than a phone has at
           a larger text size. */
        grid-template-columns: repeat(auto-fit, minmax(min(13rem, 100%), 1fr));
        gap: 0.75rem;
        text-align: left;
    }
    .stats-tile {
        width: 100%;
        height: 100%;
        padding: 0.75rem;
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
    }
    /* The figures are what the card is for, so in the page's body size
       (the size of the sentences under the charts), not the small print
       of a file's details. */
    .stats-tile-name {
        font-size: 1.125rem;
        font-weight: 600;
        color: var(--color-text-primary);
    }
    .stats-tile-meta {
        font-size: 1rem;
        color: var(--color-text-secondary);
    }

    /* ── Admin: group cards (Groups page) ── */
    /* Name, details and actions, and the months as summary cards: three
       columns on a wide card, one above the other on a narrow one -- the
       card's own width decides (a container query), so an open menu on a
       middling screen counts too. */
    .group-card {
        width: 100%;
        box-shadow: none;
        border: 1px solid var(--color-border-subtle);
        padding: 1rem;
        container-type: inline-size;
        /* The customer's expansion around the cards is text-bold. */
        font-weight: 400;
    }
    .group-layout {
        display: grid;
        gap: 1rem;
        width: 100%;
    }
    .group-info {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
        min-width: 0;
    }
    .group-name {
        font-size: 1.375rem;
        font-weight: 700;
        line-height: 1.3;
        color: var(--color-text-primary);
        overflow-wrap: anywhere;
    }
    .group-description {
        color: var(--color-text-secondary);
        overflow-wrap: anywhere;
    }
    /* A long name cut to two lines and a long description to three;
       "Show more" opens them. */
    .group-name.is-clamped,
    .group-description.is-clamped {
        display: -webkit-box;
        -webkit-box-orient: vertical;
        -webkit-line-clamp: 3;
        line-clamp: 3;
        overflow: hidden;
    }
    .group-name.is-clamped {
        -webkit-line-clamp: 2;
        line-clamp: 2;
    }
    .group-description-toggle {
        align-self: flex-start;
        padding: 0 0.25rem;
        margin-left: -0.25rem;
        min-height: 44px;
        color: var(--color-brand-primary);
        text-decoration: underline;
    }
    .group-meta {
        font-size: 0.875rem;
        color: var(--color-text-muted);
    }
    /* Members, limit and date: one to a line on a narrow card; on a wider
       one in a line with a dot between, wrapping where it must. Each dot
       sits in front of its item, and the line is pulled left by a dot's
       width inside a wrapper that clips, so the dot that would begin a
       line is out of sight. The dot is drawn, not read out. */
    .group-meta-wrap {
        overflow: hidden;
    }
    .group-meta-line {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
    }
    @container (min-width: 36rem) {
        .group-meta-line {
            flex-direction: row;
            flex-wrap: wrap;
            gap: 0.25rem 0;
            margin-left: -1.25rem;
        }
        .group-meta-line > .group-meta {
            white-space: nowrap;
        }
        .group-meta-line > .group-meta::before {
            content: "\\00B7";
            content: "\\00B7" / "";
            display: inline-block;
            width: 1.25rem;
            text-align: center;
        }
    }
    /* The two months share their column, the same in every card. */
    .group-card .stats-tiles {
        grid-template-columns: repeat(auto-fit, minmax(min(13rem, 100%), 1fr));
    }
    /* One above the other, all the same width: the card's full width on a
       narrow card, a column of its own on the right on a wide one. */
    .group-actions {
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }
    .group-actions .q-btn {
        width: 100%;
        min-width: 0;
        min-height: 44px;
    }
    /* A middling card: the actions already on the right, the details and
       the months above one another beside them. */
    @container (min-width: 36rem) {
        .group-layout {
            grid-template-columns: minmax(0, 1fr) 10rem;
            align-items: start;
        }
        .group-layout > .group-actions {
            grid-column: 2;
            grid-row: 1 / span 2;
        }
    }
    @container (min-width: 52rem) {
        .group-layout {
            grid-template-columns: minmax(16rem, 1fr) minmax(0, 1fr) 10rem;
        }
        .group-layout > .group-actions {
            grid-column: 3;
            grid-row: 1;
        }
    }

    /* ── Admin: customer cards (Customers page, utils/customer.py) ── */
    /* The group cards' layout (above); a realm admin's card has no
       actions, and then no column for them. */
    .group-layout:not(:has(> .group-actions)) {
        grid-template-columns: minmax(0, 1fr);
    }
    @container (min-width: 52rem) {
        .group-layout:not(:has(> .group-actions)) {
            grid-template-columns: minmax(16rem, 1fr) minmax(0, 1fr);
        }
    }
    /* The customer's three lines -- plan and blocks, fee and users, date
       -- are lines on any card: on a narrow one too they wrap between
       their items rather than going one to a line, so every customer has
       the same lines. The dot that would begin a line is clipped, as
       above. */
    .customer-meta {
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
    }
    .customer-meta .group-meta-line {
        flex-direction: row;
        flex-wrap: wrap;
        gap: 0.25rem 0;
        margin-left: -1.25rem;
    }
    .customer-meta .group-meta-line > .group-meta::before {
        content: "\\00B7";
        content: "\\00B7" / "";
        display: inline-block;
        width: 1.25rem;
        text-align: center;
    }
    /* The month cards wide enough for "73845 minutes via" and the service's
       name (SERVICE_NAME, by default two words) on one line, so the
       customer's card takes its three columns only from 64rem; under that
       the details and the months share the left column, the months side by
       side where two fit. */
    .customer-card .stats-tiles {
        grid-template-columns: repeat(auto-fit, minmax(min(17.5rem, 100%), 1fr));
    }
    @container (min-width: 52rem) {
        .customer-card .group-layout {
            grid-template-columns: minmax(0, 1fr) 10rem;
        }
        .customer-card .group-layout > .group-actions {
            grid-column: 2;
            grid-row: 1 / span 2;
        }
        .customer-card .group-layout:not(:has(> .group-actions)) {
            grid-template-columns: minmax(0, 1fr);
        }
    }
    @container (min-width: 64rem) {
        .customer-card .group-layout {
            grid-template-columns: minmax(16rem, 1fr) minmax(35.75rem, 1.4fr) 10rem;
        }
        .customer-card .group-layout > .group-actions {
            grid-column: 3;
            grid-row: 1;
        }
        .customer-card .group-layout:not(:has(> .group-actions)) {
            grid-template-columns: minmax(16rem, 1fr) minmax(35.75rem, 1.4fr);
        }
    }
    /* Contact, realms, Drive and Kaltura: a name and its value side by
       side, the value under its name on a narrow card. */
    .customer-facts {
        display: grid;
        /* One width for the names on every card, so the values line up
           from card to card whichever facts a customer has. */
        grid-template-columns: 8.5rem minmax(0, 1fr);
        gap: 0.25rem 1rem;
        margin: 0.5rem 0 0;
        font-size: 0.875rem;
    }
    .customer-facts dt {
        color: var(--color-text-muted);
    }
    .customer-facts dd {
        margin: 0;
        color: var(--color-text-primary);
        overflow-wrap: anywhere;
        min-width: 0;
    }
    @container (max-width: 26rem) {
        .customer-facts {
            grid-template-columns: minmax(0, 1fr);
            gap: 0;
        }
        .customer-facts dd {
            margin-bottom: 0.375rem;
        }
    }
    /* This month's blocks: used of bought, a bar, and what is left (green)
       or over (amber: overage is billed, not an error). */
    .customer-blocks {
        align-self: stretch;
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        gap: 0.375rem;
        margin-top: 0.5rem;
        padding-top: 0.625rem;
        border-top: 1px solid color-mix(in srgb, var(--color-border-subtle) 35%, transparent);
    }
    .customer-blocks-used {
        font-weight: 600;
        color: var(--color-text-primary);
    }
    .customer-meter {
        display: flex;
        gap: 2px;
        width: 100%;
        height: 0.5rem;
        border-radius: 999px;
        background: var(--color-bg-surface-alt);
        box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--color-border-subtle) 60%, transparent);
        overflow: hidden;
    }
    .customer-meter-fill {
        height: 100%;
        border-radius: 999px;
        background: #16a34a;
    }
    /* The overage after the blocks, in amber: the blocks stay green as far
       as they go, so the bar is in two colours once the month is over,
       both of them used minutes. The 2px gap is where the blocks end. */
    .customer-meter-over {
        height: 100%;
        border-radius: 999px;
        background: #d97706;
    }
    .customer-missing {
        color: var(--color-text-secondary);
        font-style: italic;
    }
    .customer-blocks-state {
        display: inline-flex;
        align-items: center;
        gap: 0.375rem;
        font-weight: 600;
        padding: 0.125rem 0.625rem;
        border-radius: 999px;
    }
    .customer-blocks-state::before {
        content: "";
        width: 0.5rem;
        height: 0.5rem;
        border-radius: 50%;
        background: currentColor;
    }
    .customer-blocks-state.is-left {
        color: #166534;
        background: #dcfce7;
    }
    .customer-blocks-state.is-over {
        color: #92400e;
        background: #fef3c7;
    }
    .body--dark .customer-blocks-state.is-left {
        color: #86efac;
        background: #14532d;
    }
    .body--dark .customer-blocks-state.is-over {
        color: #fcd34d;
        background: #78350f;
    }
    @media (forced-colors: active) {
        .customer-meter-fill {
            background: CanvasText;
        }
        .customer-meter-over {
            background: Highlight;
        }
    }
    .customer-notes {
        margin-top: 0.5rem;
        white-space: pre-line;
    }
    /* The title on the left, the actions on the right; under it on a
       phone, sharing its width. */
    .customers-header {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        width: 100%;
    }
    .customers-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    .customers-actions .q-btn {
        min-height: 44px;
    }
    @media (max-width: 600px) {
        .customers-actions {
            width: 100%;
        }
        .customers-actions .q-btn {
            flex: 1 1 auto;
        }
    }
    .customers-list {
        width: 100%;
    }

    /* ── Admin: edit group ── */
    .edit-group-header {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        width: 100%;
    }
    .edit-group-title {
        overflow-wrap: anywhere;
    }
    .edit-group-actions {
        display: flex;
        gap: 0.5rem;
    }
    .edit-group-actions .q-btn {
        min-width: 9rem;
        min-height: 44px;
    }
    /* On a phone the two actions share the width, side by side. */
    @media (max-width: 600px) {
        .edit-group-actions {
            width: 100%;
        }
        .edit-group-actions .q-btn {
            flex: 1 1 0;
            min-width: 0;
        }
    }
    .edit-group-card {
        width: 100%;
        box-shadow: none;
        border: 1px solid var(--color-border-subtle);
        padding: 1rem;
        container-type: inline-size;
        gap: 0.5rem;
    }
    /* One field under another on a narrow card; on a wide one the name and
       the limit side by side, the description under them, full width. */
    .edit-group-fields {
        display: grid;
        grid-template-columns: minmax(0, 1fr);
        gap: 1rem;
        width: 100%;
    }
    @container (min-width: 40rem) {
        .edit-group-fields {
            grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
        }
        .edit-group-description {
            grid-column: 1 / -1;
        }
    }
    .edit-group-members {
        width: 100%;
    }
    /* On a narrow card the members' table fits instead of scrolling
       sideways: closer cells, and a long user name wraps. */
    @container (max-width: 36rem) {
        .edit-group-members .q-table th,
        .edit-group-members .q-table td {
            padding: 0.5rem 0.375rem;
            white-space: normal;
            overflow-wrap: anywhere;
        }
        .edit-group-members .q-table th:first-child,
        .edit-group-members .q-table td:first-child {
            padding-left: 0;
            width: 2.5rem;
        }
    }

    /* ── Admin: edit customer ── */
    /* Sections with headings in Edit group's card; in each, the fields
       two to a line from 40rem of card and one to a line under it, with
       realms and notes full width. */
    .edit-customer-heading:not(:first-child) {
        margin-top: 1.25rem;
    }
    .edit-customer-fields {
        display: grid;
        grid-template-columns: minmax(0, 1fr);
        gap: 1rem;
        width: 100%;
    }
    @container (min-width: 40rem) {
        .edit-customer-fields {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
        .edit-customer-wide {
            grid-column: 1 / -1;
        }
    }

    /* ── Admin: stats page ── */
    .stats-container {
        max-width: 1500px;
        margin: 0 auto;
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 2rem;
        /* No room above: the title's own margin and the page's gap make
           the same 2rem to the first card as between the cards. */
        padding: 0 1rem 2rem;
    }
    .stats-card {
        width: 100%;
        background-color: var(--color-bg-surface);
        box-shadow: 0 2px 10px var(--color-shadow-light);
        border-radius: 1rem;
        padding: 1.5rem 2rem;
        text-align: center;
    }
    .stats-card h1 {
        font-size: 1.8rem;
        font-weight: 700;
        margin-bottom: 1rem;
        color: var(--color-stats-heading);
    }
    .stats-card p {
        margin: 0.25rem 0;
        font-size: 1.1rem;
        color: var(--color-stats-text);
    }
    .chart-container {
        width: 100%;
        background-color: var(--color-bg-surface);
        border-radius: 1rem;
        box-shadow: 0 2px 10px var(--color-shadow-light);
        padding: 1.5rem 2rem;
    }
    .table-container {
        width: 100%;
        background-color: var(--color-bg-surface);
        border-radius: 1rem;
        box-shadow: 0 2px 10px var(--color-shadow-light);
        padding: 1.5rem 2rem;
    }

    /* ── Admin: health page (pages/admin/health.py) ── */
    /* The page's whole width, as the other admin pages: three cards side
       by side on a wide screen. */
    .health {
        width: 100%;
        display: flex;
        flex-direction: column;
        gap: 1.5rem;
    }
    .health-bar {
        display: flex;
        flex-wrap: wrap;
        align-items: flex-end;
        justify-content: space-between;
        gap: 0.75rem 1.5rem;
    }
    .health-count {
        margin-top: 0.25rem;
        color: var(--color-text-secondary);
    }
    /* The count and what the online ones are doing, one sentence in two
       elements (only the first is a live region). */
    .health-count-part {
        display: inline;
        white-space: pre-wrap;
    }
    .health-controls {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.5rem 1rem;
    }
    .health-refresh-label {
        font-weight: 600;
    }
    .health-refresh {
        border: 1px solid var(--color-border-subtle);
        border-radius: 0.5rem;
        overflow: hidden;
    }
    .health-refresh .q-btn {
        min-height: 40px;
        padding: 0 0.75rem;
        color: var(--color-text-primary);
        background: transparent;
    }
    .health-refresh .q-btn + .q-btn {
        border-left: 1px solid var(--color-border-subtle);
    }
    /* The one chosen is Quasar's primary with white text (14.4:1 on the
       light theme's, 9.1:1 on the dark's), and aria-pressed says which. */
    .health-refresh .q-btn[aria-pressed="true"] {
        font-weight: 600;
    }
    .health-update-now {
        min-height: 40px;
        color: var(--color-text-primary);
    }
    .health-updated,
    .health-note {
        font-size: 0.875rem;
        color: var(--color-text-secondary);
    }
    /* Compact cards, three side by side on a wide screen; an opened one
       grows alone, its neighbours keep their height. */
    .health-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(min(26rem, 100%), 1fr));
        align-items: start;
        gap: 1rem;
        width: 100%;
    }
    .health-card {
        min-width: 0;
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
        padding: 1rem 1.25rem;
        background-color: var(--color-bg-surface);
        border: 1px solid color-mix(in srgb, var(--color-border-subtle) 35%, transparent);
        border-radius: 1rem;
        box-shadow: 0 2px 10px var(--color-shadow-light);
        container-type: inline-size;
    }
    @media (max-width: 600px) {
        .health-card {
            padding: 1rem;
        }
    }
    .health-card.is-offline {
        border-color: var(--color-status-error-border);
    }
    .health-head {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 0.5rem 1rem;
    }
    .health-head h2 {
        margin: 0;
        font-size: 1.125rem;
        font-weight: 600;
        line-height: 1.3;
        overflow-wrap: anywhere;
        color: var(--color-text-primary);
    }
    /* Online or offline in words, a shape and a colour: a filled dot, or
       a ring. The words carry it; the colour is only a help. */
    .health-state {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.25rem 0.75rem;
        border-radius: 999px;
        font-size: 0.9375rem;
        font-weight: 600;
    }
    .health-dot {
        width: 0.625rem;
        height: 0.625rem;
        border-radius: 50%;
        flex: none;
    }
    .health-state.is-online {
        background: color-mix(in srgb, #15803d 12%, transparent);
        color: #166534;
    }
    .health-state.is-online .health-dot {
        background: #15803d;
    }
    .health-state.is-offline {
        background: color-mix(in srgb, #b91c1c 12%, transparent);
        color: #991b1b;
    }
    .health-state.is-offline .health-dot {
        border: 2px solid #b91c1c;
    }
    .body--dark .health-state.is-online {
        color: #86efac;
    }
    .body--dark .health-state.is-online .health-dot {
        background: #4ade80;
    }
    .body--dark .health-state.is-offline {
        color: #fca5a5;
    }
    .body--dark .health-state.is-offline .health-dot {
        border-color: #f87171;
    }
    @media (forced-colors: active) {
        .health-state {
            border: 1px solid CanvasText;
        }
        .health-state.is-online .health-dot {
            background: CanvasText;
            forced-color-adjust: none;
        }
        .health-state.is-offline .health-dot {
            border-color: CanvasText;
        }
    }
    /* The state pills in a row: what the GPUs are doing, then whether the
       worker is up. Working a filled dot (amber) and Idle a ring (blue), so
       they differ without the colour; the words are beside them. */
    .health-states {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.375rem;
    }
    .health-state.is-working {
        background: color-mix(in srgb, #b45309 12%, transparent);
        color: #92400e;
    }
    .health-state.is-working .health-dot {
        background: #b45309;
    }
    .health-state.is-idle {
        background: color-mix(in srgb, #1d4ed8 12%, transparent);
        color: #1e40af;
    }
    .health-state.is-idle .health-dot {
        border: 2px solid #1d4ed8;
    }
    .body--dark .health-state.is-working {
        color: #fcd34d;
    }
    .body--dark .health-state.is-working .health-dot {
        background: #fbbf24;
    }
    .body--dark .health-state.is-idle {
        color: #93c5fd;
    }
    .body--dark .health-state.is-idle .health-dot {
        border-color: #60a5fa;
    }
    @media (forced-colors: active) {
        .health-state.is-working .health-dot {
            background: CanvasText;
            forced-color-adjust: none;
        }
        .health-state.is-idle .health-dot {
            border-color: CanvasText;
        }
    }
    .health-last {
        margin-top: -0.375rem;
        min-height: 1.5em;
        line-height: 1.5;
        font-weight: 500;
        color: var(--color-text-primary);
    }
    .health-groups {
        display: flex;
        flex-direction: column;
        gap: 1.25rem;
        margin-top: 0.5rem;
    }
    /* What the charts show, in a sentence: always read out, seen only with
       the charts open, as the trend lines say it at a glance. */
    .health-sentence {
        position: absolute;
        width: 1px;
        height: 1px;
        overflow: hidden;
        clip: rect(0 0 0 0);
        white-space: nowrap;
    }
    .health-card:has(> details.health-more[open]) .health-sentence {
        position: static;
        width: auto;
        height: auto;
        overflow: visible;
        clip: auto;
        white-space: normal;
    }
    .health-all {
        display: flex;
        gap: 0.25rem;
    }
    .health-all-button {
        min-height: 40px;
        color: var(--color-text-primary);
    }
    .health-group {
        display: flex;
        flex-direction: column;
        gap: 0.75rem;
        padding-top: 1rem;
        border-top: 1px solid color-mix(in srgb, var(--color-border-subtle) 35%, transparent);
    }
    .health-group-title {
        margin: 0;
        font-size: 1.0625rem;
        font-weight: 700;
        /* Quasar's h3 has a line of 3rem. */
        line-height: 1.3;
        color: var(--color-text-primary);
    }
    .health-group-sub {
        margin: -0.5rem 0 0;
        font-size: 0.875rem;
        color: var(--color-text-secondary);
    }
    /* The figures in a row of four, each with its trend line; two by two
       in a narrow card. */
    .health-figures {
        list-style: none;
        margin: 0;
        padding: 0;
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        /* No gap between rows: the tiles' own rows are in it (below), and
           the space between one row of tiles and the next is the tiles'
           margin, which the list's margin takes back at the foot. */
        column-gap: 0.5rem;
        row-gap: 0;
        margin-bottom: -0.5rem;
    }
    @container (max-width: 24rem) {
        .health-figures {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }
    /* Each tile takes three rows of the list's grid (label, figure, trend
       line) and shares them with the tiles beside it: a label that wraps
       to two lines ("GPU memory" in a narrow card) makes the row's label
       row taller for every tile, so the figures and the trend lines stay
       level. */
    .health-figures li {
        display: grid;
        grid-row: span 3;
        grid-template-rows: subgrid;
        row-gap: 0;
        margin-bottom: 0.5rem;
        min-width: 0;
        padding: 0.375rem 0.5rem;
        border: 1px solid color-mix(in srgb, var(--color-border-subtle) 45%, transparent);
        border-radius: 0.5rem;
    }
    .health-figure-label {
        font-size: 0.75rem;
        font-weight: 600;
        color: var(--color-text-secondary);
        /* Between the words: "GPU memory" on two lines, never "memo-ry". */
        overflow-wrap: break-word;
    }
    .health-figure-value {
        font-size: 1.25rem;
        line-height: 1.2;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
        color: var(--color-text-primary);
    }
    .health-figure-sub {
        font-size: 0.875rem;
        color: var(--color-text-secondary);
    }
    .health-charts {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 1.25rem 1.5rem;
    }
    @container (max-width: 34rem) {
        .health-charts {
            grid-template-columns: minmax(0, 1fr);
        }
    }
    /* The disclosures' words are a label (a div): on the triangle's line. */
    .health .chart-data summary > div {
        display: inline;
    }
    .health-away-list {
        margin: 0.5rem 0 0;
        padding-left: 1.25rem;
        color: var(--color-text-primary);
    }

    /* ── NiceGUI content padding ── */
    /* The content's own padding, named so the banners that cancel it (cookie
       notice, announcements) cancel exactly what is there at any width. */
    :root {
        --content-pad-x: 2rem;
        --content-pad-top: 1rem;
    }

    .nicegui-content {
        padding-left: var(--content-pad-x);
        padding-right: var(--content-pad-x);
        max-width: 100%;
    }

    /* ── Editor panels ── */
    /* The two halves of the editor -- the caption list and the video --
       are the page's own content, not something floating over it, so they
       carry neither a drop shadow nor a rule around them. Just a radius,
       and the splitter's own handle between them. */
    .editor-panel {
        background-color: var(--color-bg-surface);
        border: none !important;
        border-radius: 12px;
        box-shadow: none !important;
    }
    /* Dark mode puts the editor on the page's own black, not on the
       lifted surface the rest of the app uses -- nothing framing it, so
       the text is all there is to look at. */
    .body--dark .q-card.editor-panel {
        background-color: var(--color-bg-page) !important;
        border: none !important;
    }

    /* The handle between them: a hairline at rest, the brand colour while
       it is being dragged or pointed at, so it reads as something that can
       be moved rather than as a gap between two cards. */
    .q-splitter__separator {
        background-color: var(--color-border-subtle) !important;
        transition: background-color 0.12s ease-in-out;
    }
    .q-splitter__separator:hover,
    .q-splitter--active .q-splitter__separator {
        background-color: var(--color-brand-primary) !important;
    }

    /* ── Editor: selected caption styling ── */
    .body--dark .q-card.shadow-lg {
        box-shadow: 0 4px 16px rgba(255, 255, 255, 0.08) !important;
    }

    /* ── Editor: textarea/input visibility ── */
    .body--dark .q-field--outlined .q-field__control {
        background-color: var(--color-bg-surface);
    }

    /* ── Marked words: flagged for review, or changed by the reader ── */
    /* One marking for every flagged word, whatever its score. Deliberately
       not red and not a wavy underline: red reads as broken and wavy reads as
       a spellchecker, and neither is what this means. It is an invitation to
       look, so it is a calm highlight in a colour used for nothing else.

       Edited words follow the same shape in a second colour. A word is never
       both: one is a word the model was unsure of, the other a word the model
       never produced. */

    .review-word,
    .edit-word {
        position: relative;
        padding: 1px 3px;
        border-radius: 3px;
        /* Keep the highlight intact if a word wraps across lines. */
        box-decoration-break: clone;
        -webkit-box-decoration-break: clone;
    }
    .review-word {
        color: var(--color-review-text);
        background-color: var(--color-review-bg);
        box-shadow: inset 0 -2px 0 var(--color-review-accent);
    }
    .edit-word {
        color: var(--color-edit-text);
        background-color: var(--color-edit-bg);
        box-shadow: inset 0 -2px 0 var(--color-edit-accent);
    }

    /* Words the reader has highlighted. Yellow, like a highlighter, with a
       line above and below so it does not depend on the colour: it is a
       different shape from the other two markings, which are a wash with a
       bar underneath. No horizontal padding, unlike them, so highlighting
       a passage does not move the text -- and a run of highlighted words
       with the spaces between them reads as one stretch.

       On a flagged or changed word the highlight takes the wash and the text
       colour and keeps its own frame, line above and line below, exactly as
       on any other highlighted word; the word's own bar is drawn outside it,
       3px below. Letting the bar take the place of the frame's lower line
       made a flagged highlight read as a flagged word on a yellow wash, and
       was hard to tell from a plain highlight.
       While the word is being played the playing tint wins the wash but the
       lines stay, so the passage can still be seen under the playback. */
    .highlight-word {
        padding: 1px 0;
        color: var(--color-highlight-text);
        background-color: var(--color-highlight-bg);
        box-shadow:
            inset 0 2px 0 var(--color-highlight-frame),
            inset 0 -2px 0 var(--color-highlight-frame);
        box-decoration-break: clone;
        -webkit-box-decoration-break: clone;
    }
    .highlight-word.review-word {
        box-shadow:
            inset 0 2px 0 var(--color-highlight-frame),
            inset 0 -2px 0 var(--color-highlight-frame),
            0 3px 0 var(--color-review-accent);
    }
    .highlight-word.edit-word {
        box-shadow:
            inset 0 2px 0 var(--color-highlight-frame),
            inset 0 -2px 0 var(--color-highlight-frame),
            0 3px 0 var(--color-edit-accent);
    }
    .transcript-text .highlight-word[data-current] {
        background-color: var(--color-playing-bg);
        color: inherit;
        border-radius: 0;
        box-shadow:
            inset 0 2px 0 var(--color-highlight-frame),
            inset 0 -2px 0 var(--color-highlight-frame);
    }
    .transcript-text .highlight-word.review-word[data-current] {
        box-shadow:
            inset 0 2px 0 var(--color-highlight-frame),
            inset 0 -2px 0 var(--color-highlight-frame),
            0 3px 0 var(--color-review-accent);
    }
    .transcript-text .highlight-word.edit-word[data-current] {
        box-shadow:
            inset 0 2px 0 var(--color-highlight-frame),
            inset 0 -2px 0 var(--color-highlight-frame),
            0 3px 0 var(--color-edit-accent);
    }

    /* A comment. The words it is on are underlined with a dotted line: a
       pattern rather than a colour alone (1.4.1), and a different one from
       the solid bars of the flagged and changed words. It is 3px thick and
       sits 4px below the text, clear of the highlight's own frame lines:
       a thinner line closer in was lost against them on words that are
       both highlighted and commented. It is drawn with
       text-decoration, so it needs no room of its own, shows on any wash a
       word can have, and leaves the box-shadows that draw the other markings
       alone. Nothing is added to the line: a marker after the last word
       would sit where the caret goes. */
    .comment-word {
        text-decoration-line: underline;
        text-decoration-style: dotted;
        text-decoration-thickness: 3px;
        text-decoration-color: var(--color-comment-line);
        text-underline-offset: 4px;
        text-decoration-skip-ink: none;
    }

    /* Shared hover message. A CSS box rather than title=, which the browser
       draws itself and stylesheets cannot reach.

       Note for 1.4.13 (Content on Hover or Focus): inside the live editor
       this box never actually renders at all, for anyone, in any input
       modality -- see .transcript-text .review-word::after further down,
       which unconditionally sets content: none there to protect the text
       caret, and the editor is the only place these spans are rendered
       today (get_review_html/review_runs's other caller is test-only). So
       there is currently no hover/focus-triggered content in the live app
       for 1.4.13's Hoverable/Dismissible/Persistent to apply to; the actual
       gap is that the explanation was not reaching anyone at all, sighted
       or not, since data-review/data-edit are plain data attributes with no
       accessibility-tree presence. aria-label (added on the spans in
       transcript_editor.js) is the fix for that: it works with or without
       the ::after box. */
    .review-word::after,
    .edit-word::after,
    .transcript-show-edits [data-changed]::after {
        position: absolute;
        bottom: calc(100% + 6px);
        /* Anchored to the word's left edge rather than centred on it. Centred,
           the tooltip reaches roughly half its width to the left of the word,
           which puts it outside the scrolling caption list for any word at the
           start of a line -- the first word of a caption came out half cut. */
        left: 0;
        z-index: 9000;
        padding: 4px 8px;
        border-radius: 4px;
        background-color: var(--color-bg-surface);
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3);
        font-size: 12px;
        font-weight: 600;
        line-height: 1.3;
        /* Wraps rather than running off the right for a word near the end of
           a line. The message fits on one line at this width in practice. */
        max-width: 14rem;
        width: max-content;
        white-space: normal;
        text-decoration: none;
        pointer-events: none;
        opacity: 0;
        visibility: hidden;
        transition: opacity 0.12s ease-in-out;
    }
    .review-word::after {
        content: attr(data-review);
        border: 1px solid var(--color-review-accent);
        color: var(--color-review-text);
    }
    .edit-word::after {
        content: attr(data-edit);
        border: 1px solid var(--color-edit-accent);
        color: var(--color-edit-text);
    }
    .review-word:hover::after,
    .review-word:focus-visible::after,
    .edit-word:hover::after,
    .edit-word:focus-visible::after,
    .transcript-show-edits [data-changed]:hover::after,
    .transcript-show-edits [data-changed]:focus-visible::after {
        opacity: 1;
        visibility: visible;
    }

    /* A word being typed into, marked by the browser because the server cannot
       re-render the block the caret is in without moving it. The word no longer
       matches what was transcribed, so it is no longer a word the model was
       unsure of -- and it becomes one of the reader's own. An attribute rather
       than a class, so Vue does not take it away on the next patch, and so
       undoing the change restores the marking rather than leaving it bare. */
    .review-word[data-changed] {
        color: inherit;
        background-color: transparent;
        box-shadow: none;
    }
    .review-word[data-changed]::after {
        content: none;
    }

    /* A word typed between two highlighted words, until the next render says
       so itself (highlightNewWord in transcript_editor.js): drawn as a
       highlight, with an attribute because Vue owns the class. Written as
       span[...] so it outranks .transcript-show-edits [data-changed], which
       comes later and would otherwise paint the word as a plain edit. */
    .transcript-text span[data-highlighted] {
        padding: 1px 0;
        color: var(--color-highlight-text);
        background-color: var(--color-highlight-bg);
        border-radius: 0;
        box-shadow:
            inset 0 2px 0 var(--color-highlight-frame),
            inset 0 -2px 0 var(--color-highlight-frame);
        box-decoration-break: clone;
        -webkit-box-decoration-break: clone;
    }
    .transcript-show-edits .transcript-text span[data-highlighted][data-changed] {
        border-radius: 3px;
        box-shadow:
            inset 0 2px 0 var(--color-highlight-frame),
            inset 0 -2px 0 var(--color-highlight-frame),
            0 3px 0 var(--color-edit-accent);
    }
    .transcript-show-edits [data-changed] {
        /* Stated here as well as on .edit-word: a word that was not flagged
           carries neither class, so it has none of the shared geometry. Not
           positioned -- see the rule further down. */
        padding: 1px 3px;
        border-radius: 3px;
        color: var(--color-edit-text);
        background-color: var(--color-edit-bg);
        box-shadow: inset 0 -2px 0 var(--color-edit-accent);
        box-decoration-break: clone;
        -webkit-box-decoration-break: clone;
    }
    /* After the rule above that silences the review message, and at the same
       specificity, so a word that was flagged and has since been changed
       carries the edit message rather than none at all. */
    .transcript-show-edits [data-changed]::after {
        content: attr(data-edit);
        border: 1px solid var(--color-edit-accent);
        color: var(--color-edit-text);
    }

    /* Quasar resolves a control's colour from a class name, so naming a colour
       here is all it takes to hand one of ours to a Quasar control -- no
       guessing at which child element ends up selected, and no fighting the
       !important on its own palette classes. Used by the review sensitivity
       selector, so it matches the switch that reveals it. */
    .bg-review-accent {
        background: var(--color-review-accent) !important;
    }
    .text-review-accent-fg {
        color: var(--color-review-on-accent) !important;
    }

    /* No marking in the transcription is ever positioned.

       position: relative promotes an inline element to paint above the in-flow
       text, and WebKit draws the caret along with the block's own content -- so
       a positioned marking paints its background over the caret and hides it.
       The playing-word highlight has a background too and was never affected,
       which is what gave this away: it was never positioned.

       It was there only to anchor the hover message, and the message goes with
       it: anchoring it per word is the only thing that ever needed a positioned
       word, and in text being edited the caret matters more than an explanation
       of a marking -- the same call the layer behind a caption text area makes.
       The markings themselves are unchanged, and the switches that turn them on
       say what each one means.

       Doing it here for every marking, rather than for the word the caret
       happens to be in, also means nothing changes an element's position while
       it is being clicked. Doing that mid-click left Safari selecting the word
       before the one that was clicked. */
    .transcript-text .review-word,
    .transcript-text .edit-word,
    .transcript-show-edits [data-changed] {
        position: static;
    }
    .transcript-text .review-word::after,
    .transcript-text .edit-word::after,
    .transcript-show-edits [data-changed]::after {
        content: none;
    }

    /* The controls under the video are settings, not content: smaller than
       the text they act on, and all in one colour rather than each in
       whatever Quasar's defaults happened to give it -- three switches in
       three different colours read as three unrelated things. The one
       exception is below: a switch that turns on a marking wears that
       marking's own colour, because the colour is what it is about. */
    .q-toggle.editor-switch .q-toggle__label {
        font-size: 0.875rem;
    }
    /* One row per setting: name at the left, switch at the right edge, so the
       switches line up in a column whatever the labels' lengths. */
    .editor-settings .q-toggle.editor-switch {
        width: 100%;
        min-height: 2.5rem;
        justify-content: space-between;
    }
    .editor-settings .q-toggle.editor-switch .q-toggle__label {
        flex: 1;
        padding-left: 0;
        padding-right: 1rem;
    }
    .q-toggle.editor-switch .q-toggle__inner--truthy {
        color: var(--color-brand-primary);
    }

    /* "Off" is a state of the review control, not the review marking, so it
       is drawn as plainly as any other unselected thing. Painting it in the
       review violet -- which is what naming one toggle-color for every
       segment did -- made the loudest thing in the panel the setting that
       means nothing is being marked at all. */
    .bg-toggle-off {
        background: var(--color-bg-surface-hover) !important;
    }
    .text-toggle-off-fg {
        color: var(--color-text-primary) !important;
    }

    /* Each switch wears the colour of the marking it turns on, so the control
       and the words it affects read as one thing. Quasar draws both the track
       and the thumb of a switch that is on in currentColor, so setting the
       colour is all it takes. The class goes on the switch itself, which puts
       it ahead of Quasar's own light and dark rules for the same element. */
    .q-toggle.edits-switch .q-toggle__inner--truthy {
        color: var(--color-edit-accent);
    }

    /* Review controls under the video. */
    .review-count {
        font-variant-numeric: tabular-nums;
    }

    /* ── Video subtitle overlay ── */
    /* The caption playing right now, drawn over the video the same way a
       real subtitle would be -- a preview of what a viewer sees, not the
       editor's own review marking. .video-frame gives the video a
       positioning context of its own to sit inside, since neither
       ui.video nor the card wrapping it establishes one. */
    .video-frame {
        position: relative;
        /* The frame sits inside a rounded panel now, so the picture is
           rounded to match rather than filling square corners inside it. */
        border-radius: 8px;
        overflow: hidden;
        /* The overlay's type is sized against this frame's own width (cqi
           below), so a caption's longest allowed line still fits on one
           line however narrow the splitter leaves the video. */
        container-type: inline-size;
    }
    .video-subtitle-overlay {
        position: absolute;
        left: 50%;
        /* Where a viewer would see it: at the bottom of the frame. The
           player's controls are laid over that foot while they are up, and
           the preview rises clear of them (see "The player's controls"
           below). */
        bottom: 1rem;
        transform: translateX(-50%);
        max-width: 90%;
        padding: 0.35rem 0.75rem;
        background-color: rgba(0, 0, 0, 0.7);
        color: #fff;
        /* A line the editor accepts (up to CHARACTER_LIMIT characters,
           handed down as --subtitle-char-limit by pages/srt.py) has to fit
           the frame without wrapping, or the overlay stops being a preview
           of what a viewer sees -- the reader breaks a caption at the
           guideline and the overlay breaks it again somewhere else. So the
           type is sized against the frame rather than fixed: roughly 0.55em
           per character for the sans in use, inside the ~85% of the frame
           the box and its padding get, capped at 1rem so a wide video keeps
           an ordinary subtitle rather than a blown-up one. */
        font-size: min(1rem, calc(85cqi / (var(--subtitle-char-limit, 42) * 0.55)));
        line-height: 1.4;
        text-align: center;
        /* One child per line of the caption (see draw_overlay), so the
           overlay breaks exactly where the caption does rather than
           wherever the width happens to run out. pre-line stays as a
           backstop for a line that still arrives carrying its own "\n". */
        white-space: pre-line;
        border-radius: 4px;
        /* A preview, not a control: a click anywhere on the frame goes to
           the video underneath, as it would on a viewer's own screen. */
        pointer-events: none;
    }
    .video-subtitle-line {
        /* Never break a line the editor did not break: draw_overlay gives
           each of the caption's own lines an element, and a wrap inside one
           of them would show a viewer a break the subtitle file does not
           have. The font-size above is what keeps this from overflowing. */
        white-space: nowrap;
    }

    /* ── Document editor (transcriptions and subtitles alike) ── */
    /* One contenteditable holds every block. A two column grid puts the
       margin beside the text, so the margin cells are real elements that can
       be clicked without the text ever leaving a single editable surface.
       They are contenteditable=false, so the caret cannot enter them. A
       transcription puts the speaker there; a subtitle has no speaker, so
       its margin carries a length guideline instead -- see
       .transcript-subtitle-mode throughout this section. The timing itself
       (.transcript-time / .transcript-subtitle-time) is in the cell in both
       modes, as a pair of plain inputs, over the text it belongs to. */
    .transcript-editor {
        /* The speaker menu is placed against this box. */
        position: relative;
        width: 100%;
        padding: 0.5rem 0 4rem;
    }
    .transcript-body {
        /* Stated rather than left to currentColor, which a marked word
           overrides -- the caret would take the marking's text colour and go
           faint against the marking's own background. */
        caret-color: var(--color-text-primary);
        display: grid;
        grid-template-columns: 8rem minmax(0, 1fr);
        column-gap: 1rem;
        row-gap: 1rem;
        outline: none;
        /* Wide enough to use the pane it is in. A subtitle line is capped
           at CHARACTER_LIMIT characters by the guideline itself, so a
           narrow column buys no readability here -- it only left the right
           half of the editor empty. */
        max-width: 72rem;
        margin: 0 auto;
    }
    /* The margin holds only the caption's index and its per-line character
       counts now -- the timing moved into the cell, over the text it times,
       rather than the margin tuned for a speaker name. Column width and gap
       are left at the base rule's own values, not just an equal sum of
       them, so the divider itself -- not only the text past it -- lines up
       with a transcription's. Only row-gap differs: more room between
       captions than the base rule's, which reads dense at a transcription's
       own smaller, denser scale. */
    .transcript-subtitle-mode .transcript-body {
        row-gap: 1.25rem;
    }

    /* A pause between two paragraphs (#202): a short line of its own in the
       text column, in the same form as anywhere else a pause is written. Not
       text -- calculated, drawn, never saved -- so it cannot be selected,
       copied or typed into, and the caret steps over it. The secondary text
       colour rather than the muted one: it is information, so it has to
       meet 4.5:1 (1.4.3), and no colour of its own, which would compete with
       the review, edit, comment and validation marks already on the page.
       The row gap above and below is the room it needs; the pull-up keeps it
       from reading as a paragraph of its own. */
    .transcript-pause {
        grid-column: 2;
        margin: -0.35rem 0;
        padding-left: 1rem;
        color: var(--color-text-secondary);
        font-size: 0.85rem;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
        user-select: none;
        cursor: default;
    }

    /* A pause between two words of one paragraph (#202), drawn after the word
       before it. Generated content, never a node: textContent, the caret's
       offsets and what is copied or saved are all of the text only, so the
       marker can never become part of a transcript. The second declaration
       gives a screen reader the spoken form in place of the brackets; a browser
       without alternative text for generated content keeps the first. */
    .transcript-text span[data-pause-after]::after {
        content: attr(data-pause-after);
        content: attr(data-pause-after) / attr(data-pause-spoken);
        /* inline-block, so a word's underline (review, edit) does not run on
           under the marker. */
        display: inline-block;
        margin-left: 0.3em;
        color: var(--color-text-secondary);
        font-size: 0.85em;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
        user-select: none;
        pointer-events: none;
    }

    .transcript-gutter {
        justify-self: end;
        display: flex;
        gap: 0.25rem;
        /* Line the speaker up with the first line of its text, which sits
           below the timestamp. */
        padding-top: 1.9rem;
        color: var(--color-text-muted);
        font-size: 0.9rem;
        user-select: none;
        white-space: nowrap;
    }
    /* A subtitle's margin is a column instead of the base rule's row: the
       index on its own top line, the per-line counts stacked below it. No
       padding-top skipping down to the text the way the base rule does for
       a speaker -- the index takes that row instead, so there is something
       in the margin to line up with the timing row after all, just not the
       counts. */
    .transcript-subtitle-mode .transcript-gutter {
        flex-direction: column;
        align-items: flex-end;
        /* The base rule's own padding-top is what skips a speaker past the
           timestamp -- the index sits there instead here, so it has to be
           reset back to 0 rather than inherited unchanged. */
        padding-top: 0;
        /* Matches .transcript-subtitle-time's own margin-bottom, so the
           counts below land aligned with the text below in the cell. */
        gap: 0.6rem;
    }
    .transcript-speaker {
        cursor: pointer;
        border-radius: 3px;
        padding: 0 2px;
    }
    .transcript-speaker:hover {
        color: var(--color-text-primary);
        background-color: var(--color-bg-surface-alt);
    }
    .transcript-colon {
        color: var(--color-border-disabled);
    }

    /* A left rule per block marks its state -- active (being played), invalid
       (failed "Validate", subtitles only) or highlighted (a search match).
       Invalid and highlighted are mutually exclusive in practice, since
       Validate and search are two different actions, but if both were ever
       true at once the later rule -- highlighted -- would win, which is the
       more immediate thing to have drawn the reader's attention here. */
    .transcript-cell {
        position: relative;
        border-left: 1px solid var(--color-border-subtle);
        padding-left: 1rem;
        /* Room on the right, and rounded away from the rule, so a tinted
           state below reads as a band around the caption rather than a
           stripe running off the edge of the column. The left corners stay
           square: that edge is the state rule itself. No vertical padding
           -- the margin's character counts are lined up with the text
           lines by line-height alone, and padding here would slide the
           text down out from under them. */
        padding-right: 0.75rem;
        border-radius: 0 6px 6px 0;
        min-width: 0;
        transition: border-color 0.15s ease-in-out, background-color 0.15s ease-in-out;
    }
    /* Subtitles are read as separate cues, not a continuous document, so
       hovering one draws a line under it -- in the middle of the row gap --
       to show where it ends and its neighbour begins. Quiet until then, or a
       long list of captions would read as a table. Hovering the margin
       (its timing) counts too, via the adjacent-sibling match below, since
       that margin belongs to the same caption as the cell right before it. */
    .transcript-subtitle-mode .transcript-cell::before {
        content: "";
        position: absolute;
        bottom: -0.625rem;
        left: -1rem;
        right: 0;
        border-bottom: 1px solid var(--color-border-subtle);
        opacity: 0;
        transition: opacity 0.12s ease-in-out;
        pointer-events: none;
    }
    .transcript-subtitle-mode .transcript-cell:hover::before,
    .transcript-subtitle-mode .transcript-gutter:hover + .transcript-cell::before {
        opacity: 1;
    }
    .transcript-cell-active {
        border-left-color: var(--color-brand-primary);
        border-left-width: 2px;
        padding-left: calc(1rem - 1px);
        background-color: color-mix(
            in srgb, var(--color-brand-primary) 7%, transparent
        );
    }
    /* A tint the same way, rather than the status colour at full strength:
       these sit behind body text that has to stay the easiest thing in the
       cell to read. The rule on the left is what names the state; the wash
       only says which caption it belongs to. */
    /* The caption the caret is in. After .transcript-cell-active, so the
       caption being edited wins when the recording happens to be playing
       the same one -- what the reader is doing beats what the player is
       doing. A quieter fill than the active tint, and the same 2px rule:
       the point is to say where the caret is without pulling the eye away
       from the text itself. */
    .transcript-cell-editing {
        border-left-color: var(--color-brand-primary);
        border-left-width: 2px;
        padding-left: calc(1rem - 1px);
        background-color: var(--color-bg-surface-alt);
    }
    .body--dark .transcript-cell-editing {
        background-color: var(--color-bg-surface);
    }
    .transcript-cell-invalid {
        border-left-color: var(--color-status-error-border);
        background-color: color-mix(
            in srgb, var(--color-status-error-border) 10%, transparent
        );
    }
    /* A caption with warnings only -- a subtitle guideline missed, the file
       itself fine -- is marked amber, as the validation panel draws a
       warning; red is kept for the errors. */
    .transcript-cell-invalid.transcript-cell-warning {
        border-left-color: var(--color-warning-border);
        background-color: color-mix(
            in srgb, var(--color-warning-border) 10%, transparent
        );
    }
    /* The same mixes over a dark page land far fainter than over a light
       one -- the tint is being mixed into the page behind it, and there is
       much less of it there to lift. */
    .body--dark .transcript-cell-active {
        background-color: color-mix(
            in srgb, var(--color-brand-primary) 14%, transparent
        );
    }
    .body--dark .transcript-cell-invalid {
        background-color: color-mix(
            in srgb, var(--color-status-error-border) 18%, transparent
        );
    }
    .body--dark .transcript-cell-invalid.transcript-cell-warning {
        background-color: color-mix(
            in srgb, var(--color-warning-border) 18%, transparent
        );
    }
    /* A caption marked only for kinds of issue the validation panel hides
       (TranscriptEditor.set_hidden_rules): the rule stays, in the caption's
       own colour, but dashed and with no tint. It still says something is
       there -- the caret in it opens the card and shows the kind again --
       without competing with the kinds being worked on; dashed against solid
       is a shape, so the difference is not only a lighter colour, and the
       rule keeps the full colour and its contrast. A caption with one shown
       issue among hidden ones is never muted. After the dark rules, and one
       class more specific, so it wins over every tint above. */
    .transcript-cell.transcript-cell-invalid.transcript-cell-muted {
        border-left-style: dashed;
        border-left-width: 2px;
        padding-left: calc(1rem - 1px);
        background-color: transparent;
    }
    /* With no tint of its own, it takes the tints that say where the
       recording and the caret are, as an unmarked caption does. */
    .transcript-cell.transcript-cell-invalid.transcript-cell-muted.transcript-cell-active {
        background-color: color-mix(
            in srgb, var(--color-brand-primary) 7%, transparent
        );
    }
    .transcript-cell.transcript-cell-invalid.transcript-cell-muted.transcript-cell-editing {
        background-color: var(--color-bg-surface-alt);
    }
    .body--dark .transcript-cell.transcript-cell-invalid.transcript-cell-muted {
        background-color: transparent;
    }
    .body--dark .transcript-cell.transcript-cell-invalid.transcript-cell-muted.transcript-cell-active {
        background-color: color-mix(
            in srgb, var(--color-brand-primary) 14%, transparent
        );
    }
    .body--dark .transcript-cell.transcript-cell-invalid.transcript-cell-muted.transcript-cell-editing {
        background-color: var(--color-bg-surface);
    }
    /* The words Find found, painted over the text by the browser's highlight
       registry (paintFind in transcript_editor.js): a heavy dashed underline
       in the card's colour, which is a shape and not only a colour. The
       current match also has a wash. */
    ::highlight(find-match) {
        text-decoration: underline dashed var(--color-find-line) 3px;
    }
    ::highlight(find-current) {
        background-color: var(--color-find-bg);
        text-decoration: underline dashed var(--color-find-line) 3px;
    }
    /* The caption whose issue the validation panel is showing. After the
       invalid tint so it wins over it: every invalid caption is tinted,
       this one is the one being looked at, so it gets a full outline as
       well as the rule -- shape, not only colour, says which. */
    .transcript-cell-reviewing {
        border-left-color: var(--color-status-error-border);
        border-left-width: 3px;
        padding-left: calc(1rem - 2px);
        box-shadow: inset 0 0 0 2px var(--color-status-error-border);
    }
    /* In the caption's own colour -- its highest severity -- not the
       colour of whichever of its issues the panel is on. */
    .transcript-cell-reviewing.transcript-cell-warning {
        border-left-color: var(--color-warning-border);
        box-shadow: inset 0 0 0 2px var(--color-warning-border);
    }

    /* The caption the comments card under the video is on, marked as the
       validation panel marks its caption but in the comment colour: a
       thicker rule and a full outline, so shape and not only colour say
       which. After the editing and invalid rules, so it wins over them. */
    .transcript-cell-commenting {
        border-left-color: var(--color-comment-line);
        border-left-width: 3px;
        padding-left: calc(1rem - 2px);
        box-shadow: inset 0 0 0 2px var(--color-comment-line);
    }
    /* And the words of the comment the card is showing: a tint of the comment
       colour laid over whatever else the word has. It is a background-image,
       which paints above background-color, so a highlight's or a flagged
       word's own wash still shows through it and nothing is taken away. At
       18% the text keeps at least 6.7:1 (light) and 5.9:1 (dark) on every
       wash a word can have, and the comment line at least 4.3:1 and 3.4:1
       against it. */
    .comment-word[data-comment-current] {
        background-image: linear-gradient(
            color-mix(in srgb, var(--color-comment-line) 18%, transparent),
            color-mix(in srgb, var(--color-comment-line) 18%, transparent)
        );
    }

    /* ── Validation panel, under the video (issue #138) ── */
    /* Design B: a stripe down the left and a tinted header in the colour
       of the issue shown -- the panel's own is-warning / is-error /
       is-clear class, set per issue -- with the arrows and "2 of 5" as a
       compact group in the header. Tints are mixes of the status colours,
       as the editor's own caption tints are, so dark mode follows. */
    .validation-panel {
        --vp-tone: var(--color-warning-border);
        border: 1px solid var(--color-border-subtle);
        border-left: 5px solid var(--vp-tone);
        border-radius: 6px;
        background: var(--color-bg-surface);
        overflow: hidden;
        display: flex;
        flex-direction: column;
    }
    .validation-panel.is-error {
        --vp-tone: var(--color-status-error-border);
    }
    .validation-panel.is-clear {
        --vp-tone: var(--color-status-ok-border);
    }
    .validation-panel.is-muted {
        --vp-tone: var(--color-border-subtle);
    }
    /* The comments panel, a sibling of this one: the colour of the underline
       on the words it is about, which is also the one colour in the editor
       that means nothing else (blue is the playing word, and the
       progress marks). */
    .validation-panel.is-comment {
        --vp-tone: var(--color-comment-line);
    }
    /* Find's card, a second deck under the first: the steel blue its
       matches are marked with. */
    .validation-panel.is-find {
        --vp-tone: var(--color-find-line);
    }
    .comments-panel-words {
        max-width: 100%;
    }
    .comments-panel-words .q-btn__content {
        text-align: left;
        white-space: normal;
    }
    .comments-panel-text {
        margin-top: 8px;
    }
    .comments-panel-actions {
        display: flex;
        flex-wrap: wrap;
        justify-content: flex-end;
        gap: 4px;
        margin-top: 4px;
    }
    .comments-panel-remove {
        margin-right: auto;
    }
    /* Remove and Cancel are flat Quasar buttons, which take the primary
       blue (#5898d4) for their text: 3.06:1 on the card's white, under the
       4.5:1 that 14px text needs. They take the editor's own text colour
       instead, the way the toolbar's quiet buttons do. Light mode only: in
       dark mode the global flat-button rule already draws them white. */
    .body--light .comments-panel-actions .q-btn--flat,
    .body--light .comments-panel-actions .q-btn--flat .q-btn__content {
        color: var(--color-brand-primary) !important;
    }
    /* Which kinds of issue are stepped through: a row of checkboxes under
       the panel, ticked while that kind is shown. */
    .validation-panel-wrap {
        display: flex;
        flex-direction: column;
        gap: 6px;
    }
    .validation-panel-filters {
        display: flex;
        flex-wrap: wrap;
        gap: 2px 14px;
    }
    .validation-panel-check {
        font-size: 0.8125rem;
    }
    .validation-panel-note {
        font-size: 0.8125rem;
        font-weight: 600;
        margin-bottom: 6px;
    }
    .validation-panel .validation-panel-recheck {
        align-self: flex-start;
        margin-top: 8px;
        font-size: 0.8125rem;
    }
    /* The Find card: the field and "Aa" on a row, Replace unfolded under. */
    .find-panel-row {
        display: flex;
        align-items: flex-start;
        gap: 6px;
    }
    .find-panel-input {
        flex: 1 1 auto;
    }
    .find-panel-case {
        min-width: 2.25rem;
        margin-top: 2px;
        font-weight: 600;
        border: 1px solid var(--color-border-subtle);
        color: var(--color-text-primary);
    }
    .find-panel-case-on {
        background: var(--color-find-bg);
        border-color: var(--color-find-line);
    }
    .find-panel-disclosure {
        margin-top: 2px;
        font-size: 0.8125rem;
    }
    .body--light .find-panel-disclosure,
    .body--light .find-panel-disclosure .q-btn__content {
        color: var(--color-brand-primary) !important;
    }
    .find-panel-replace {
        margin-top: 4px;
    }
    .body--dark .validation-panel {
        background: var(--color-bg-page);
    }
    .validation-panel-head {
        display: flex;
        align-items: center;
        gap: 6px;
        padding: 6px 8px 6px 14px;
        background: color-mix(in srgb, var(--vp-tone) 12%, transparent);
        border-bottom: 1px solid color-mix(in srgb, var(--vp-tone) 30%, transparent);
    }
    .validation-panel-heading {
        font-size: 0.9375rem;
        font-weight: 600;
        flex-grow: 1;
        outline: none;
    }
    .validation-panel-nav {
        display: flex;
        align-items: center;
        gap: 4px;
    }
    /* Folding a card to its header (utils/card_fold.py): the chevron comes
       first, so the header gives it the room the heading's left padding
       gave the text. A folded card keeps its header and the visually hidden
       live regions and loses the rest -- including, for Validate, the filter
       row below it. */
    .validation-panel-head:has(.validation-panel-fold) {
        padding-left: 4px;
    }
    .validation-panel .validation-panel-fold {
        min-width: 0 !important;
        width: 2rem;
        height: 2rem;
        padding: 0 !important;
    }
    .validation-panel-heading-fold {
        cursor: pointer;
    }
    .validation-panel-wrap[data-folded] .validation-panel > :not(.validation-panel-head):not(.sr-only),
    .validation-panel-wrap[data-folded] .validation-panel-filters {
        display: none !important;
    }
    .validation-panel-wrap[data-folded] .validation-panel-head {
        border-bottom: 0;
    }
    .validation-panel .validation-panel-step {
        min-width: 0 !important;
        width: 2rem;
        height: 2rem;
        padding: 0 !important;
        border: 1px solid var(--color-border-subtle);
        background: var(--color-bg-surface) !important;
        color: var(--color-text-primary) !important;
    }
    .body--dark .validation-panel .validation-panel-step {
        background: var(--color-bg-page) !important;
    }
    .validation-panel-position {
        font-size: 0.8125rem;
        min-width: 3rem;
        text-align: center;
        font-variant-numeric: tabular-nums;
    }
    .validation-panel-body {
        padding: 12px 16px 14px;
    }
    .validation-panel-issue {
        display: flex;
        flex-direction: column;
        gap: 4px;
    }
    /* The kind in small capitals, in the issue's own colour darkened for
       text: the icon and colour repeat it, the word carries it. */
    .validation-panel-kind {
        display: flex;
        align-items: center;
        gap: 5px;
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.05em;
        text-transform: uppercase;
        color: color-mix(in srgb, var(--vp-tone) 70%, var(--color-text-primary));
    }
    .validation-panel-kind .q-icon {
        font-size: 1rem;
        color: var(--vp-tone);
    }
    .validation-panel-title {
        font-size: 1.0625rem;
        font-weight: 600;
    }
    .validation-panel-detail {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0 6px;
        color: var(--color-text-secondary);
    }
    .validation-panel .validation-panel-caption {
        padding: 0 4px !important;
        min-height: 0 !important;
        text-decoration: underline;
        font-weight: 600;
        color: var(--color-text-primary) !important;
    }
    .validation-panel-gone,
    .validation-panel-clear {
        font-size: 0.875rem;
        color: var(--color-text-secondary);
    }

    /* The timing row is not part of the caption's text, so a selection
       dragged across captions must not paint it as though it were: a
       reader selecting two captions is selecting words, and a highlighted
       timestamp between them reads as text that is about to be deleted
       with them (it never is -- see selectionSpan in transcript_editor.js,
       which acts on the blocks' own text alone). The gutter already opts
       out the same way. The fields themselves opt back in below, or their
       own value could not be selected to be retyped. */
    .transcript-time,
    .transcript-subtitle-time {
        user-select: none;
    }
    /* The field opts back in only while it has focus. A document selection
       that merely encloses an input still paints that input's own value as
       selected, so an unconditional user-select: text here was exactly what
       kept the timestamps highlighted as a selection was dragged past them
       -- and none of that value is ever part of what a cross-block delete
       takes. Focus is enough for editing it: a click focuses the field on
       mousedown, before any drag inside it begins. */
    .transcript-time-input {
        user-select: none;
    }
    .transcript-time-input:focus {
        user-select: text;
    }

    .transcript-time {
        display: flex;
        align-items: baseline;
        margin-bottom: 0.35rem;
    }
    .transcript-dash {
        padding: 0 0.5rem;
        color: var(--color-text-muted);
    }

    /* The caption's index -- in the same column the character counts are
       in, but its own row above them, level with the timing rather than
       the text: it names the caption itself, the same as the timing does,
       not any one line of it.

       A box exactly one .transcript-action tall, with the figure centred
       in it the same way the timing row centres its own contents -- that
       height is what .transcript-subtitle-time actually renders at, since
       .transcript-cell-actions reserves it even hidden. Centring rather
       than a 1.5rem line-height on a 0.8rem figure: half-leading puts a
       short figure at the top of a line box that tall, which read as the
       index sitting a few pixels above the timestamp beside it. The two
       rows still have to agree in height, or the counts below drift out of
       line with the text. */
    .transcript-subtitle-index {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        height: 1.5rem;
        /* 0.8rem plus a pixel, the same as the timestamp it sits level
           with -- the two are read together and stay the same size. */
        font-size: 0.8625rem;
        line-height: 1;
        color: var(--color-text-faint);
        /* Renumbering runs through this column as captions are split and
           merged, so the figures keep one width rather than shifting the
           margin as they change. */
        font-variant-numeric: tabular-nums;
    }

    /* One row per line, each carrying that line's character count and
       lined up with the text line it belongs to. */
    .transcript-subtitle-counts {
        display: flex;
        flex-direction: column;
        align-items: flex-end;
    }
    .transcript-count-row {
        display: flex;
        align-items: baseline;
        gap: 0.35rem;
        /* Has to equal .transcript-text's own line-height (1.6 times its
           font-size, 1.0625rem) in absolute terms, or a row drifts away
           from the text line it belongs to. */
        line-height: 1.7rem;
    }
    /* A plain figure in the margin -- no box around it. Tabular figures so
       a count keeps one width as the number changes under the reader's
       typing. */
    .transcript-count {
        color: var(--color-text-muted);
        font-size: 0.7rem;
        font-variant-numeric: tabular-nums;
    }
    .transcript-count-exceeded {
        color: var(--color-text-danger);
    }

    /* padding-left is left at the base rule's own 1rem (and
       .transcript-cell-active's calc(1rem - 1px) needs no override to
       match), so the divider sits the same distance from the text a
       transcription's does -- the timing row and text are the cell's only
       content and need nothing beyond the plain block layout the base
       rule already gives it. */
    /* The timing sits over the caption it belongs to, not over the margin's
       character counts, so it is a heading inside the cell rather than
       something the margin carries -- the margin has no heading of its own
       to match against, the same as the base rule's speaker. */
    .transcript-subtitle-content {
        display: flex;
        flex-direction: column;
    }
    /* The timing and the four caption actions sit on one row -- both act
       on this specific caption, not the block of text below it.

       A grid rather than a flex row so the actions land on the row's true
       centre: the timing takes the first column, the actions the middle
       one, and the third is left empty purely to balance the first. Equal
       auto margins on a flex item would only centre them in whatever space
       the timing left over, which put them noticeably right of centre. */
    .transcript-subtitle-time {
        display: grid;
        grid-template-columns: 1fr auto 1fr;
        align-items: center;
        margin-bottom: 0.6rem;
    }
    .transcript-subtitle-timing {
        display: flex;
        align-items: baseline;
    }
    /* Edited directly, in place, rather than through a dialog: a plain
       input styled to read as the same clickable-looking label it replaces,
       text selection and a caret instead of the pointer cursor a label
       would have. Sized to its own value rather than a fixed character
       count -- ch is the width of "0", not of the punctuation in a
       timestamp, and a fixed width wide enough for the digits left slack
       after the narrower characters that made the space either side of the
       dash uneven. */
    .transcript-time-input {
        field-sizing: content;
        border: none;
        outline: none;
        padding: 0;
        background: transparent;
        font: inherit;
        /* A timestamp is read digit by digit against the one above it, so
           it is set in figures of one width in a face meant for them.
           "zero" 0 turns off a slashed zero wherever the face offers one
           as a feature rather than as its only glyph -- the stack itself
           is what rules the rest out. Semibold because Courier is a light
           face and a timestamp is set small. */
        font-family: var(--font-mono);
        font-feature-settings: "zero" 0;
        font-weight: 600;
        font-size: 0.8625rem;
        line-height: 1.2;
        font-variant-numeric: tabular-nums;
        color: var(--color-brand-primary);
        cursor: text;
    }
    /* An underline read as a link -- this is a field. Hovering gives it the
       box it will be edited in, and focus states it outright, which is also
       the only visible sign a reader tabbing through the captions has of
       where they are. Padding is compensated by an equal negative margin so
       neither state moves the timing along the row. */
    .transcript-time-input:hover,
    .transcript-time-input:focus {
        padding: 1px 4px;
        margin: -1px -4px;
        border-radius: 4px;
        background-color: var(--color-bg-surface-alt);
    }
    .transcript-time-input:focus {
        box-shadow: 0 0 0 2px var(--color-brand-primary);
    }

    /* Split this caption at the caret, add one after it, merge it with the
       next, or delete it outright -- subtitles only. Quiet until the
       caption is hovered or a reader tabs into one of the icons, so a long
       list of captions is not lined with icons -- an ordinary flex item on
       the timing row rather than a floating overlay, so hidden still
       reserves its own width instead of the row reflowing under it as it
       fades in and out. Sits in the middle column of the timing row's own
       grid (see .transcript-subtitle-time), which is what puts it on the
       row's true centre rather than the centre of whatever space the
       timing left over. */
    .transcript-cell-actions {
        display: flex;
        gap: 2px;
        /* A tray of its own -- surface, hairline, fully rounded -- rather
           than four loose icons fading in over the caption behind them.
           Reserved even while hidden, the same as before: it is an
           ordinary item on the timing row's grid, so the row does not
           reflow as it appears. Deliberately not positioned; see the
           timing row's own note. */
        padding: 2px;
        border: 1px solid var(--color-border-subtle);
        border-radius: 999px;
        background-color: var(--color-bg-surface);
        /* Cancels exactly what the tray's own padding and border add (2px
           + 1px each side), so the timing row still stands one
           .transcript-action tall. The row's height is what the margin's
           index is lined up against, and the counts below it follow from
           that -- letting the tray grow the row by 6px would slide every
           count out of line with the text line it belongs to. */
        margin: -3px 0;
        opacity: 0;
        transition: opacity 0.12s ease-in-out;
    }
    .transcript-cell:hover .transcript-cell-actions,
    .transcript-gutter:hover + .transcript-cell .transcript-cell-actions,
    .transcript-cell-actions:focus-within,
    /* Also where a keyboard reader is, not only where the pointer is: the
       caret in the caption's text (the whole transcript is one
       contenteditable, so the caret never makes the cell itself
       :focus-within -- the editor marks the caption with
       .transcript-cell-editing instead, and clears it when the caret
       leaves) and focus on one of the caption's timestamps. Without this the
       tray was a control only someone who already knew to press Tab from the
       text would ever find.

       Only while the keyboard is what is being used (the body class the
       focus-ring rules above use, set by a Tab and cleared by a click or a
       tap). With a pointer the tray follows the pointer, which is quicker --
       it is under the cursor before the caption has been clicked -- and
       showing it for the caption the caret is in as well would put two on
       screen whenever the pointer is over another caption.

       Opacity only, as before: the tray stays in the tab order and the
       accessibility tree, and its space is reserved, so nothing moves when
       it appears. */
    body.scribe-user-is-tabbing .transcript-cell-editing .transcript-cell-actions,
    body.scribe-user-is-tabbing .transcript-cell:focus-within .transcript-cell-actions {
        opacity: 1;
    }
    .transcript-action {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 1.5rem;
        height: 1.5rem;
        border-radius: 50%;
        color: var(--color-text-muted);
        cursor: pointer;
        transition: color 0.12s ease-in-out, background-color 0.12s ease-in-out;
    }
    /* Each a distinct colour for its own kind of action, rather than the
       four sharing one -- split in the same blue as the clickable timestamp
       it acts relative to, merge in the amber a caption losing its own
       identity into a neighbour warrants, creation (add) in the green
       already used for success, destructive (delete) in the same red as
       every other danger state. */
    .transcript-action-split:hover {
        color: var(--color-brand-primary);
        background-color: var(--color-bg-surface-alt);
    }
    .transcript-action-merge:hover {
        color: var(--color-severity-maint-icon);
        background-color: var(--color-severity-maint-bg);
    }
    /* The reader's own addition to the text, so it wears the colour their
       own edits do. */
    .transcript-action-note:hover {
        color: var(--color-edit-accent);
        background-color: var(--color-edit-bg);
    }
    /* A glyph, not an icon: there is no icon for it, and the character the
       button inserts is the clearest possible label for the button. */
    .transcript-note-glyph {
        font-size: 15px;
        line-height: 1;
    }
    .transcript-action-add:hover {
        color: var(--color-status-ok-border);
        background-color: var(--color-status-ok-bg);
    }
    .transcript-action-delete:hover {
        color: var(--color-text-danger);
        background-color: var(--color-status-error-bg);
    }

    /* The reading surface. Generous leading, because this is read in long
       stretches rather than scanned line by line. */
    .transcript-text {
        /* A shade over the interface's own size. This is read in long
           stretches and corrected word by word, so it is the one place in
           the app that is not set at the size of a form label. Anything
           tied to it moves with it -- .transcript-count-row's line-height
           in the margin above all. */
        font-size: 1.0625rem;
        /* Read in long stretches, but corrected line by line -- 1.85 was
           book leading and pushed a third of the captions off the screen.
           .transcript-count-row's own line-height has to move with this;
           see its note. */
        line-height: 1.6;
        /* An empty block still has to be a line the caret can sit on. */
        min-height: 1.6em;
        white-space: pre-wrap;
        overflow-wrap: break-word;
        outline: none;
        /* This is editable text, and the pointer is the first thing that
           says so -- it stayed an arrow over the whole editor before. */
        cursor: text;
    }

    /* The word under the playhead. Marked with an attribute rather than a
       class, because the spans carry a bound :class for the review marking and
       Vue rewrites that list whenever it patches them.

       Background only: padding or a border would shift the text as the
       highlight travels along the line. */
    .transcript-text [data-current] {
        background-color: var(--color-playing-bg);
        border-radius: 2px;
        box-shadow: 0 0 0 1px var(--color-playing-bg);
    }

    /* Speaker menu, anchored under the label it belongs to. Fixed, so it is
       positioned from the label's own screen position and is not clipped by
       the scrolling transcription. */
    .speaker-menu {
        position: absolute;
        z-index: 9500;
        min-width: 11rem;
        padding: 0.25rem 0;
        border-radius: 4px;
        background-color: var(--color-bg-surface);
        border: 1px solid var(--color-border-subtle);
        box-shadow: 0 4px 14px var(--color-shadow-medium);
        font-size: 0.95rem;
    }
    .speaker-menu-add,
    .speaker-menu-row {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.45rem 0.75rem;
        cursor: pointer;
    }
    .speaker-menu-add {
        border-bottom: 1px solid var(--color-border-subtle);
        justify-content: space-between;
    }
    .speaker-menu-add:hover,
    .speaker-menu-row:hover {
        background-color: var(--color-bg-surface-alt);
    }
    /* The speaker this block already has. */
    .speaker-menu-row-current {
        background-color: var(--color-bg-surface-alt);
        font-weight: 600;
    }
    .speaker-menu-name {
        flex: 1 1 auto;
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .speaker-menu-icon {
        flex: 0 0 auto;
        color: var(--color-text-muted);
        opacity: 0.55;
    }
    .speaker-menu-icon:hover {
        opacity: 1;
        color: var(--color-text-primary);
    }
    .speaker-menu-remove:hover {
        color: var(--color-text-danger);
    }

    .transcript-dialog {
        min-width: 22rem;
    }

    /* ── Validation report ── */
    /* Every caption in the report is a row that jumps to it, so it says as
       much before it is clicked. */
    .validation-issue {
        cursor: pointer;
        padding: 0.35rem 0.5rem;
        border-radius: 6px;
        transition: background-color 0.12s ease-in-out;
    }
    .validation-issue:hover {
        background-color: var(--color-bg-surface-alt);
    }

    /* ── Speech strip ── */
    /* Along the foot of the page rather than under the video: the full width
       of the window, and a minute across it instead of twenty seconds --
       three times as wide, so the same seconds per pixel, which is what
       decides whether a caption edge can be seen and aimed at.

       Fixed rather than moved in the DOM: the strip keeps its component, its
       listeners and its state, and only its box changes. */
    /* The ring for a strip that took focus from Ctrl+Shift+L where the browser
       draws none (speech_timeline.js, showKeyRing): the page's own ring. */
    .speech-timeline[data-key-focus] {
        outline: var(--focus-ring-width, 3px) solid var(--color-brand-primary);
        outline-offset: 2px;
    }
    .speech-timeline-docked {
        position: fixed;
        /* left is set by the component, from where the menu rail ends: the
           rail is fixed too, and it opens and closes. */
        right: 0;
        bottom: 0;
        z-index: 900;
        padding: 0.5rem 1rem 0.75rem;
        background-color: var(--color-bg-surface);
        border-top: 1px solid var(--color-border-subtle);
        box-shadow: 0 -4px 14px var(--color-shadow-light);
    }
    .body--dark .speech-timeline-docked {
        background-color: var(--color-bg-page);
    }
    /* Room for it, so the foot of the editor is not left underneath. Taken
       by the page because the strip is fixed and takes no space of its own;
       the component sets the class (see markDocked). */
    body.timeline-docked .nicegui-content {
        padding-bottom: calc(9rem + 16px);
    }

    /* The grip that moves it. What letting go will do is said by the
       placeholder, not by the strip: see .speech-timeline-ghost. */
    .speech-timeline-grip {
        cursor: grab;
        user-select: none;
        color: var(--color-text-muted);
        letter-spacing: -0.1em;
    }
    .speech-timeline-lifting .speech-timeline-grip {
        cursor: grabbing;
    }
    .speech-timeline-lifting {
        outline: 2px dashed var(--color-brand-primary);
        outline-offset: 4px;
    }

    /* Where it will land if it is let go now, while it is being moved
       (SUNET/scribe-ui#127): the same dashed brand line as the strip's own,
       over the room it will take. Never the pointer's: it has to let the
       drop through. Along the foot it is as tall as the docked strip is; back under the video it is as tall as the
       strip and its legend were there, and in the page's flow, so what
       moves out of its way is what will move for the strip. */
    .speech-timeline-ghost {
        box-sizing: border-box;
        display: flex;
        align-items: center;
        justify-content: center;
        border: 2px dashed var(--color-brand-primary);
        border-radius: 6px;
        background-color: var(--color-bg-surface-hover);
        color: var(--color-brand-primary);
        font-size: 0.75rem;
        font-weight: 600;
        pointer-events: none;
    }
    .speech-timeline-ghost-rest {
        width: 100%;
    }
    .speech-timeline-ghost-foot {
        position: fixed;
        /* left is set by the component, as for the strip itself. */
        right: 0;
        bottom: 0;
        z-index: 899;
        /* The strip along the foot as it measures there: its padding, the
           strip with its ruler, the legend and a line of hint. */
        height: calc(10rem + 22px);
        margin: 0 0.5rem 0.5rem;
    }

    /* Where someone is talking, under the video. The colours are stated as
       custom properties because the canvas cannot read a stylesheet: the
       component asks for these by name at draw time, which is also what
       lets dark mode change them without the component knowing. */
    .speech-timeline {
        min-width: 0;
        /* Speech along the top in the brand blue; the captions below it as
           grey brackets, with the one being played or edited in the same
           blue. The two are never in the same row and a bracket is not a
           bar, so sharing a colour does not blur them together. */
        /* Silence: a shade darker than a hairline border, or the stretches
           between speech read as nothing being drawn there at all. */
        --timeline-ground: var(--color-border);
        --timeline-speech: var(--color-brand-primary);
        --timeline-caption: var(--color-text-tertiary);
        --timeline-caption-playing: var(--color-brand-primary);
        --timeline-caption-current: var(--color-brand-primary);
        /* The caption numbers. The text colour, not the bracket's own: in a
           bracket grey they were on the strip without being readable. */
        --timeline-label: var(--color-text-primary);
        --timeline-void: var(--color-bg-surface-hover);
        --timeline-playhead: var(--color-text-danger);
        /* The time marks along the top edge. Secondary text, since they are
           text (and ticks that are read with it). */
        --timeline-ruler: var(--color-text-secondary);
        position: relative;
        width: 100%;
        /* What the strip always was, plus the ruler's band (RULER in
           speech_timeline.js). */
        height: calc(4.5rem + 16px);
        margin-top: 0.5rem;
        border-radius: 6px;
        background-color: var(--color-bg-surface-alt);
        cursor: pointer;
    }
    .speech-timeline canvas {
        display: block;
        width: 100%;
        height: 100%;
        /* A canvas is as wide as its own backing store unless it is told
           otherwise, and min-content sizing honours that: coming back from
           the foot of the page, where it had been drawn several hundred
           pixels wider, it held its old width open and pushed the legend
           out past the edge of the column. */
        max-width: 100%;
        min-width: 0;
    }
    .speech-timeline-wrap {
        /* Said here rather than left to the component's own w-full class:
           a container with inline-size containment has no width of its own
           to offer, so in the editor's column (a flex column that aligns its
           children to the start) a wrap that did not get that class came out
           0 wide, and the strip and legend with it. */
        width: 100%;
        min-width: 0;
        max-width: 100%;
        /* The legend lays itself out by how wide the strip is, not by how
           wide the window is: under the video and docked are very different
           widths in the same window. Inline size only. */
        container-type: inline-size;
    }
    /* Docked, the strip is placed by its two insets (left from the
       component, right: 0), and they give it its width: a width of its own
       would win over right and carry it off the right edge by as much as the
       menu rail is wide, with the playhead and the tray off the centre of
       what can be seen. */
    .speech-timeline-wrap.speech-timeline-docked {
        width: auto;
    }
    .body--dark .speech-timeline {
        background-color: var(--color-bg-surface-alt);
    }

    /* What is under the pointer -- the time, whether anyone is talking
       there, and which caption covers it. A canvas has no elements to hang
       a tooltip on, so the strip works this out itself and draws it here.
       Anchored to the pointer and never taking one: it would otherwise sit
       between the reader and the strip they are trying to click. */
    .speech-timeline-readout {
        position: absolute;
        bottom: calc(100% + 0.25rem);
        transform: translateX(-50%);
        z-index: 10;
        padding: 2px 6px;
        border-radius: 4px;
        background-color: var(--color-bg-surface);
        border: 1px solid var(--color-border-subtle);
        box-shadow: 0 2px 6px var(--color-shadow-medium);
        font-size: 0.75rem;
        color: var(--color-text-primary);
        white-space: nowrap;
        pointer-events: none;
        font-variant-numeric: tabular-nums;
    }

    /* The strip draws four things and names none of them, so the key does.
       Small, muted, and directly under what it describes. */
    .speech-timeline-legend {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.75rem;
        margin-top: 0.35rem;
        font-size: 0.75rem;
        color: var(--color-text-secondary);
    }
    /* The controls beside the key: dock, zoom, and adding a caption at the
       playhead. The playhead is always in the middle of the strip -- it is
       "now", where the reader works and where "Add caption at playhead"
       acts -- so where there is room the tray sits under it, and where there
       is not it follows the key, as it did before. Both come from the same
       rule (see the container query below the hint): the legend is a grid of
       1fr, auto, 1fr, whose middle column is the strip's own centre, and the
       first column is never narrower than the key, which cannot wrap there.
       The tray therefore moves between the two places continuously, never
       jumping, and is never over the key. Narrower than 30rem the key and the
       tray cannot share a row at all, and the legend is the wrapping row it
       always was.

       The same tray as the caption actions -- surface, hairline, fully
       rounded, round 1.5rem buttons -- so the two read as one family; they
       sit in the strip's own legend row, where they cost it no height, which
       is what matters most docked along the foot of the page.

       Out of the way until the strip is pointed at, or the keyboard is on it
       or on one of the buttons (a button with focus is never hidden). The
       keyboard rule uses the same body class as the caption actions and the
       focus rings: a click on the strip focuses it too, and then the tray
       should follow the pointer as before. Opacity only, as with the caption
       actions:
       the tray stays in the tab order and the accessibility tree, and its
       place is reserved, so nothing moves when it appears. Where nothing can
       point (hover: none) it is simply there, since there is no way to
       reveal it. */
    .speech-timeline-actions {
        display: flex;
        align-items: center;
        gap: 2px;
        margin-left: 0.5rem;
        padding: 2px;
        border: 1px solid var(--color-border-subtle);
        border-radius: 999px;
        background-color: var(--color-bg-surface);
        opacity: 0;
        transition: opacity 0.12s ease-in-out;
    }
    .speech-timeline-wrap:hover .speech-timeline-actions,
    body.scribe-user-is-tabbing .speech-timeline-wrap:focus-within .speech-timeline-actions,
    .speech-timeline-actions:focus-within {
        opacity: 1;
    }
    @media (hover: none) {
        .speech-timeline-actions {
            opacity: 1;
        }
    }
    .speech-timeline-actions-gap {
        align-self: stretch;
        width: 1px;
        margin: 3px 2px;
        background-color: var(--color-border-subtle);
    }
    .speech-timeline-action {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 1.5rem;
        height: 1.5rem;
        padding: 0;
        border: 0;
        border-radius: 50%;
        background-color: transparent;
        color: var(--color-text-muted);
        cursor: pointer;
        transition: color 0.12s ease-in-out, background-color 0.12s ease-in-out;
    }
    .speech-timeline-action:hover {
        color: var(--color-brand-primary);
        background-color: var(--color-bg-surface-alt);
    }
    /* A button that is on -- the dock while the strip is docked -- says so
       with a ring as well as a colour, so it does not rest on colour alone. */
    .speech-timeline-action-on {
        color: var(--color-brand-primary);
        background-color: var(--color-bg-surface-alt);
        box-shadow: inset 0 0 0 1px var(--color-brand-primary);
    }
    /* At the end of its range, and stays focusable: see actions() in
       speech_timeline.js. Dimmed, since an inactive control is not asked to
       meet the contrast of an active one. */
    .speech-timeline-action-off {
        cursor: default;
        opacity: 0.45;
    }
    .speech-timeline-action-off:hover {
        color: var(--color-text-muted);
        background-color: transparent;
    }
    .speech-timeline-key {
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
    }
    /* On a row of its own below the key and the controls, so what the
       controls cost in width never moves it. */
    .speech-timeline-hint {
        flex-basis: 100%;
        color: var(--color-text-muted);
    }
    /* The grip and the four keys, as one item of the legend: the first
       column of the wide layout. Where the legend wraps it is not a box at
       all, so the items wrap on their own as they did. */
    .speech-timeline-keyrow {
        display: contents;
    }
    @container (min-width: 30rem) {
        .speech-timeline-legend {
            display: grid;
            grid-template-columns: 1fr auto 1fr;
            column-gap: 0.75rem;
            row-gap: 0.75rem;
        }
        .speech-timeline-keyrow {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            white-space: nowrap;
        }
        /* Equal on both sides, so the middle column's centre is the tray's. */
        .speech-timeline-actions {
            margin: 0 0.5rem;
        }
        .speech-timeline-hint {
            grid-column: 1 / -1;
        }
    }

    /* While a caption is being dragged the pointer owns it wherever it
       goes, and nothing on the way should look selectable. */
    .speech-timeline-dragging {
        user-select: none;
        cursor: grabbing !important;
    }
    .speech-timeline-swatch {
        display: inline-block;
        border-radius: 1px;
    }
    /* Each swatch is the shape the strip draws, not a uniform square: a
       caption break is a thin full-height line there, and so is the
       playhead, and reading the key should not need a second translation. */
    .speech-timeline-swatch-speech {
        width: 0.85rem;
        height: 0.4rem;
        border-radius: 2px;
        background-color: var(--color-brand-primary);
    }
    .speech-timeline-swatch-silence {
        width: 0.85rem;
        height: 2px;
        background-color: var(--color-border);
    }
    /* Drawn as the bracket it is on the strip, not as a block: which end
       of a caption a boundary belongs to is the whole point of the shape. */
    .speech-timeline-swatch-caption {
        width: 0.7rem;
        height: 0.7rem;
        border: 2px solid var(--color-brand-primary);
        border-left-width: 3px;
        border-right-width: 3px;
        border-top: 2px solid var(--color-brand-primary);
        border-bottom: 2px solid var(--color-brand-primary);
        background: transparent;
        border-radius: 1px;
    }
    .speech-timeline-swatch-playhead {
        width: 2px;
        height: 0.75rem;
        background-color: var(--color-text-danger);
    }

    /* ── The player's controls (utils/player_controls.js) ── */
    /* Laid over the foot of the picture on a dark tone, the way the browser's
       own bar is: nothing of their own to look at, the picture is the
       player. They are white on that tone whatever the theme, because what
       they sit on is a video and not the page. A recording with no picture
       has nothing to lay them over, so the frame becomes a dark surface of
       its own and they sit on that: the same rows, the same glyphs. The
       width they have is their own container's, not the window's -- the
       splitter can leave the video very narrow. */
    .player-controls {
        --player-fg: #fff;
        --player-track: rgba(255, 255, 255, 0.55);
        --player-surface: #101c2e;
        container-type: inline-size;
        color: var(--player-fg);
    }
    .video-frame .player-controls {
        position: absolute;
        left: 0;
        right: 0;
        bottom: 0;
        z-index: 2;
        /* The fade above the rows, so the tone has somewhere to come from.
           Dense under the rows and fading out above them: the position bar's
           unfilled track is half-white, and on a white picture it needs the
           tone behind it to hold 3:1 (measured 4.1:1 there). */
        padding-top: 2.75rem;
        background: linear-gradient(
            to top,
            rgba(0, 0, 0, 0.85) 0,
            rgba(0, 0, 0, 0.72) 62%,
            rgba(0, 0, 0, 0.3) 82%,
            rgba(0, 0, 0, 0) 100%
        );
        transition: opacity 0.2s ease-in-out;
    }
    /* While it plays and nothing is being done to them they go, as the
       browser's do. Never from the keyboard: a control with focus is there.
       Out of reach as well as out of sight: a tap on a touch screen that
       brought them back must not also land on the Play button it brought
       back (the tap that wakes them goes to the picture, the next one to
       the control), and a pointer that moves over the frame wakes them
       before any click. */
    .video-frame .player-controls-asleep:not(:focus-within) {
        opacity: 0;
        pointer-events: none;
    }
    @media (prefers-reduced-motion: reduce) {
        .video-frame .player-controls {
            transition: none;
        }
    }
    /* The preview keeps clear of them while they are up, and goes back to the
       foot of the picture when they are not, as it does under the browser's
       bar. Their height is fixed: two rows, whatever the width. Only the
       foot of the frame is theirs, so a recording with no picture (and no
       preview) is left out. */
    .video-frame:has(.player-controls:not(.player-controls-asleep):not(.player-controls-audio))
        .video-subtitle-overlay,
    .video-frame:has(.player-controls-asleep:focus-within) .video-subtitle-overlay {
        bottom: 6.25rem;
    }
    .video-subtitle-overlay {
        transition: bottom 0.2s ease-in-out;
    }
    @media (prefers-reduced-motion: reduce) {
        .video-subtitle-overlay {
            transition: none;
        }
    }
    .player-bar {
        padding: 0 0.6rem 0.4rem;
    }
    .player-seekrow {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        min-width: 0;
        padding: 0 0.25rem;
    }
    .player-buttons {
        display: flex;
        align-items: center;
        gap: 0.15rem;
        min-width: 0;
    }
    .player-spacer {
        flex: 1;
    }
    .player-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        flex: none;
        width: 2rem;
        height: 2rem;
        padding: 0;
        border: 0;
        border-radius: 50%;
        background-color: transparent;
        color: var(--player-fg);
        cursor: pointer;
        transition: background-color 0.12s ease-in-out;
    }
    .player-btn:hover,
    .player-speed-btn:hover {
        background-color: rgba(255, 255, 255, 0.2);
    }
    .player-btn-main {
        width: 2.25rem;
        height: 2.25rem;
    }
    /* The page's own type (the "Uncertain words" choices beside the video
       are 14px at weight 500), not a thin monospace: the figures keep their
       width through tabular numerals instead. */
    .player-time {
        flex: none;
        font-family: inherit;
        font-size: 0.875rem;
        font-weight: 500;
        font-variant-numeric: tabular-nums;
        color: var(--player-fg);
        white-space: nowrap;
    }
    .player-volume {
        display: flex;
        align-items: center;
        flex: none;
        gap: 0.1rem;
    }
    .player-volume-range {
        flex: none;
        width: 4.5rem;
    }

    /* The two bars are native range inputs, so the keyboard, the pointer and
       a screen reader all get what the browser already does for a slider; only
       the look is drawn here. The filled part is a gradient up to --fill,
       which the component sets, in WebKit and Blink, and the engine's own
       progress part in Firefox. The unfilled track is a clear half-white on
       the tone, not a fainter one: it is a component's boundary and has to
       hold 3:1 against what is behind it (1.4.11), a white picture
       included. */
    .player-range {
        -webkit-appearance: none;
        appearance: none;
        flex: 1;
        min-width: 3rem;
        height: 1.5rem;
        margin: 0;
        padding: 0;
        background: transparent;
        cursor: pointer;
    }
    .player-range:disabled {
        cursor: default;
        opacity: 0.55;
    }
    .player-range::-webkit-slider-runnable-track {
        height: 4px;
        border-radius: 2px;
        background: linear-gradient(
            to right,
            var(--player-fg) var(--fill, 0%),
            var(--player-track) var(--fill, 0%)
        );
    }
    .player-range::-moz-range-track {
        height: 4px;
        border-radius: 2px;
        background: var(--player-track);
    }
    .player-range::-moz-range-progress {
        height: 4px;
        border-radius: 2px;
        background: var(--player-fg);
    }
    .player-range::-webkit-slider-thumb {
        -webkit-appearance: none;
        appearance: none;
        width: 12px;
        height: 12px;
        margin-top: -4px;
        border: 0;
        border-radius: 50%;
        background: var(--player-fg);
        box-shadow: 0 0 3px rgba(0, 0, 0, 0.6);
    }
    .player-range::-moz-range-thumb {
        width: 12px;
        height: 12px;
        border: 0;
        border-radius: 50%;
        background: var(--player-fg);
        box-shadow: 0 0 3px rgba(0, 0, 0, 0.6);
    }

    .player-speed {
        position: relative;
        flex: none;
    }
    .player-speed-btn {
        display: flex;
        align-items: center;
        justify-content: center;
        min-width: 2.5rem;
        height: 2rem;
        margin: 0 0.1rem;
        padding: 0 0.5rem;
        /* Just the figure, no frame: it reads as the speed and the pointer
           and the keyboard say it is a button (a fill on hover, the ring on
           focus, the tooltip). */
        border: 0;
        border-radius: 999px;
        background-color: transparent;
        color: var(--player-fg);
        font-family: inherit;
        font-size: 0.875rem;
        font-weight: 500;
        font-variant-numeric: tabular-nums;
        cursor: pointer;
    }
    /* Open says so with a fill. */
    .player-speed-btn-open {
        background-color: rgba(255, 255, 255, 0.28);
    }
    /* Opens upward: the controls are at the foot of the picture, and there is
       more room over it than under. */
    .player-menu {
        position: absolute;
        bottom: calc(100% + 8px);
        left: 50%;
        transform: translateX(-50%);
        z-index: 10;
        min-width: 6.2rem;
        padding: 4px;
        overflow-y: auto;
        border: 1px solid rgba(255, 255, 255, 0.28);
        border-radius: 8px;
        background-color: rgba(16, 28, 46, 0.97);
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.5);
    }
    .player-menu-item {
        display: flex;
        align-items: center;
        gap: 0.4rem;
        width: 100%;
        height: 1.9rem;
        padding: 0 0.6rem;
        border: 0;
        border-radius: 6px;
        background-color: transparent;
        color: var(--player-fg);
        font-family: inherit;
        font-size: 0.875rem;
        font-weight: 500;
        font-variant-numeric: tabular-nums;
        text-align: left;
        cursor: pointer;
    }
    .player-menu-item:hover {
        background-color: rgba(255, 255, 255, 0.16);
    }
    .player-menu-item-on {
        background-color: rgba(255, 255, 255, 0.22);
        font-weight: 700;
    }
    .player-menu-check {
        visibility: hidden;
    }
    .player-menu-item-on .player-menu-check {
        visibility: visible;
    }

    /* The ring that says where the keyboard is. The page's own is the brand
       colour, which is nearly the colour of the tone it would be drawn on;
       white holds there, over a picture and on the audio surface alike. Stated
       in the same layer, and heavily enough to win against the page's rule,
       which is !important. */
    @layer theme {
        .player-controls.player-controls.player-controls .player-bar *:focus-visible {
            outline: 3px solid #fff !important;
            outline-offset: 1px !important;
        }
    }

    /* A recording that is sound alone has no picture to lay the controls
       over, so the frame that would have held one becomes the player's own
       surface: dark, with the file name where the picture was, and the same
       rows under it. The picture and the subtitle preview over it, which has
       nothing to be a preview of, are gone; and the frame no longer clips,
       so the speed menu is free to open past it. */
    .video-frame.video-frame-audio {
        flex: none;
        height: auto;
        overflow: visible;
        background-color: var(--player-surface, #101c2e);
        border: 1px solid rgba(255, 255, 255, 0.14);
    }
    .video-frame-audio video,
    .video-frame-audio .video-subtitle-overlay {
        display: none !important;
    }
    /* Down rather than up: there is nothing above the surface to open over. */
    .video-frame-audio .player-menu {
        bottom: auto;
        top: calc(100% + 8px);
    }
    .video-frame-audio .player-controls {
        position: static;
        padding-top: 0.75rem;
        background: none;
    }
    .player-name {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        min-width: 0;
        margin: 0 0.85rem 0.35rem;
        font-size: 0.85rem;
        color: var(--player-fg);
    }
    .player-name span {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    /* Narrow: the slider goes and the mute button stays. */
    @container (max-width: 20rem) {
        .player-volume-range {
            display: none;
        }
    }

    /* ── Editor settings (the menu the gear in the toolbar opens) ── */
    /* The switches one to a row, the sensitivity selector under them --
       grouped by what each control affects, without a heading naming each
       group. */
    .editor-settings {
        display: flex;
        flex-direction: column;
        gap: 1.25rem;
        padding: 1rem 1.25rem;
    }
    .editor-settings .editor-settings-group {
        gap: 0.5rem;
    }
    /* The count's reserved place sits right under the row, and the menu's own
       bottom padding is cut to match, so the reserved height does not read
       as a gap. */
    .editor-settings .editor-settings-uncertain {
        gap: 0;
    }
    .editor-settings {
        padding-bottom: 0.5rem;
    }
    /* The flagged count's place, under the Uncertain words row. It keeps its
       height while the marking is off (the count is hidden then), so the menu
       is the same size either way and the count never has to find room. */
    .editor-settings-count {
        min-height: 1.25rem;
        line-height: 1.25rem;
    }
    /* A note under a group's rows: it takes the width the rows give the menu
       and wraps in it. Without this its one long line was the widest thing in
       the menu, which came out far wider than the rows it explains, with the
       choices a long way from their labels. (Zero width, filled up to the
       menu's by min-width, so it adds nothing to what the menu is sized by.) */
    .editor-settings .editor-settings-note {
        width: 0;
        min-width: 100%;
    }
    /* What a group is called: small and quiet, over the rows it names. */
    .editor-settings-title {
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.02em;
        color: var(--color-text-secondary);
    }
    /* ── Theme-aware text utilities ── */
    .text-theme-primary {
        color: var(--color-text-primary);
    }
    .text-theme-secondary {
        color: var(--color-text-secondary);
    }
    .text-theme-muted {
        color: var(--color-text-muted);
    }

    /* ── Help dialog sections ── */
    .help-dialog-card {
        background: linear-gradient(to bottom, var(--color-help-bg-start) 0%, var(--color-help-bg-end) 100%);
    }
    .help-about-card {
        background-color: var(--color-help-about-bg);
        border-left: 4px solid var(--color-help-accent-border);
    }
    .help-about-icon {
        color: var(--color-help-about-icon);
    }
    .help-privacy-card {
        background-color: var(--color-help-privacy-bg);
    }
    .help-privacy-icon {
        color: var(--color-help-privacy-icon);
    }
    .help-support-card {
        background-color: var(--color-help-support-bg);
    }
    .help-support-icon {
        color: var(--color-help-support-icon);
    }

    /* ══════════════════════════════════════════════════════════════════
       Phones
       ══════════════════════════════════════════════════════════════════
       What a phone is for here is recording something and starting a
       transcription of it -- not editing one. Editing wants a video, a
       caption list and a timeline side by side, which is a desk, and the
       editor says so for itself rather than being shrunk into something
       that technically fits (see .editor-too-small).

       One breakpoint, not a scale of them: this is the difference between
       a window and a hand, and everything below reads as either. */
    @media (max-width: 700px) {
        /* The page's own margins are most of a phone's width. */
        :root {
            --content-pad-x: 0.75rem;
            --content-pad-top: 0.75rem;
        }

        .nicegui-content {
            padding-left: var(--content-pad-x);
            padding-right: var(--content-pad-x);
            padding-top: var(--content-pad-top);
        }

        /* The rail is 56px of a 390px screen given over to icons nobody
           is looking at. Hidden entirely when collapsed, and drawn over
           the page rather than beside it when opened -- there is no room
           to put anything beside anything here. Quasar writes the page
           container's padding inline from the drawer's width, which is
           why this has to insist. */
        .q-drawer--mini {
            width: 0 !important;
            min-width: 0 !important;
            overflow: hidden;
        }
        .q-page-container {
            padding-left: 0 !important;
        }
        .q-drawer--left:not(.q-drawer--mini) {
            box-shadow: 0 0 24px rgba(0, 0, 0, 0.35);
            z-index: 3000;
        }

        /* The product name is the first thing to go: the menu button, the
           logo and the two controls on the right all have to fit, and the
           name is the one thing a reader already knows. */
        .topbar-text {
            font-size: 1rem !important;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
            max-width: 40vw;
            min-width: 0;
        }

        /* One row: the header is a wrapping flex row, and the logo group
           would not shrink, so the theme and help buttons wrapped onto a
           line of their own under it.  The logo group gives way (the name
           truncates, above); the buttons keep their size. */
        .q-header {
            flex-wrap: nowrap !important;
        }
        .header-brand {
            flex: 1 1 auto;
            min-width: 0;
        }
        .header-actions {
            flex: none;
        }

        /* A heading, not a banner. */
        .page-title {
            font-size: 1.5rem !important;
        }

        /* The table's own toolbar is a row of four buttons and a title on
           a screen that fits about two. Stacked, and the buttons given a
           row of their own that they may wrap inside. */
        .q-table__top {
            flex-direction: column;
            align-items: stretch;
            gap: 0.5rem;
            padding: 0.5rem 0;
        }
        .q-table__top .q-table__control {
            width: 100%;
        }
        /* The four actions are peers -- none of them is the action of
           the page -- so they are drawn as peers: a two by two grid of
           identical cells rather than four buttons each as wide as its
           own label happens to be, which put Delete and Upload on one
           row and Transcribe alone on the next. A grid rather than
           `flex: 1 1 0`, because four across a 390px screen leaves no
           room for "Transcribe" to be read. The height is the same tap
           target the card's own action has. */
        .jobs-actions {
            width: 100%;
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 0.35rem !important;
        }
        .jobs-actions .q-btn {
            width: 100%;
            min-width: 0;
            min-height: 44px;
        }
        /* "Get from <Drive>" is a fifth action, shown only where Drive is
           offered: a row of its own under the two by two, rather than a
           cell alone with an empty one beside it. */
        .jobs-actions .jobs-action-wide {
            grid-column: 1 / -1;
        }

        /* Rows are cards here (see the table's `grid` prop), so the strip
           of column headings and the fixed table height have nothing left
           to describe. */
        .table-style {
            height: auto !important;
            font-size: 1rem !important;
        }
        .jobs-card {
            width: 100%;
            padding: 0.75rem;
            display: flex;
            flex-direction: column;
            gap: 0.5rem;
        }
        .jobs-card-name {
            font-weight: 600;
            overflow-wrap: anywhere;
        }
        .jobs-card-meta {
            font-size: 0.8rem;
            color: var(--color-text-muted);
        }
        /* A tap target, not a pointer target: the row's own action is the
           whole reason the card is here. */
        .jobs-card-action .q-btn {
            width: 100%;
            min-height: 44px;
        }

        /* A dialog on a phone is the screen. The card inside it carries
           the minimum width that made it a dialog on a desktop, which is
           wider than the phone it is now on. */
        .q-dialog__inner > .q-card,
        .q-dialog__inner > div > .q-card {
            min-width: 0 !important;
            width: 100% !important;
            max-width: 100% !important;
            padding: 1rem !important;
            margin: 0;
        }
        .q-dialog__inner--minimized {
            padding: 0.5rem;
        }

        /* And the same for a card that is the page rather than over it:
           the user settings card asks for 500px, which is wider than the
           phone and takes the whole page sideways with it. Nothing here
           may be wider than the screen it is on. */
        .nicegui-content .q-card {
            min-width: 0 !important;
            max-width: 100% !important;
        }
    }

    /* ══════════════════════════════════════════════════════════════════
       Reading a transcription (/view)
       ══════════════════════════════════════════════════════════════════
       The read-only page a phone's card opens: the recording, the text
       under it, and the passage being played marked. It is a column at
       any width -- there is nothing beside anything here -- so it is not
       inside the phone media query; on a desktop it simply stops growing
       once a line is as long as anyone wants to read. */
    .view-page {
        max-width: 760px;
        margin: 0 auto;
        gap: 0.75rem;
    }
    .view-header {
        gap: 0.5rem;
        flex-wrap: nowrap;
    }
    .view-title {
        font-size: 1.1rem;
        font-weight: 600;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    /* Sticky, because the whole point of tapping a passage is hearing it:
       the player has to stay reachable however far down the text the
       reader has scrolled.

       It sticks *below the header*, not at the top of the window: the
       header is `position: fixed`, so a sticky element stopping at 0
       parks itself underneath it and loses its top to it. The height is
       measured in the page (see VIDEO_TOP_SCRIPT) rather than written
       here as a number -- the header carries the announcement banners,
       so how tall it is is not known until they are drawn, and it
       changes when one is dismissed. The fallback is the header's own
       minimum plus its padding, so the video is never under it even
       before the first measurement. */
    .view-video {
        position: sticky;
        top: var(--view-header, 58px);
        z-index: 2;
        background-color: var(--color-bg-page);
        /* Its own ground, top and bottom: the text scrolls underneath
           it, and a picture flush against the header reads as part of
           it. */
        padding-top: 0.5rem;
        padding-bottom: 0.5rem;
    }
    .view-video video {
        max-height: 40vh;
        background-color: black;
    }
    .view-controls {
        gap: 0.75rem;
        flex-wrap: wrap;
    }
    .view-note {
        font-size: 0.8rem;
        color: var(--color-text-muted);
    }
    .view-captions {
        gap: 0.25rem;
        padding-bottom: 4rem;
    }
    /* A passage, not a filled cell -- the same rule the editor's own
       captions follow. The pointer says it can be tapped; the marking
       says which one is being played. */
    .view-caption {
        padding: 0.5rem 0.6rem;
        border-radius: 6px;
        cursor: pointer;
        border-left: 3px solid transparent;
    }
    .view-caption:hover {
        background-color: var(--color-bg-surface-hover);
    }
    .view-caption.is-playing {
        border-left-color: var(--color-brand-primary);
        background-color: var(--color-bg-surface-hover);
    }
    .view-caption-meta {
        font-size: 0.75rem;
        color: var(--color-text-muted);
    }
    /* The editor's own line breaks are part of a caption, so they are
       kept rather than reflowed. */
    .view-caption-text {
        white-space: pre-line;
        overflow-wrap: anywhere;
    }

    /* Said by the editor about itself, and only where it applies: a
       caption list, a video and a timeline side by side need a desk. It
       is a plain sentence rather than a redirect, because a reader who
       followed a link here should be told what to do, not sent back to
       where they came from. */
    .editor-too-small {
        display: none;
    }
    @media (max-width: 700px) {
        .editor-too-small {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 0.75rem;
            text-align: center;
            padding: 3rem 1.25rem;
            color: var(--color-text-secondary);
        }
        .editor-too-small .editor-too-small-title {
            font-size: 1.15rem;
            font-weight: 600;
            color: var(--color-text-primary);
        }
        .editor-panes {
            display: none !important;
        }
    }

    /* ── Recorder (pages/record.py, utils/recorder.js) ──
       Built for a phone on a lectern: one column, the width of a hand on a
       phone and no wider than a card on a desk, and the one filled action
       large enough for a thumb. */
    .recorder-page {
        max-width: 560px;
        margin: 0 auto;
        padding: 8px 16px 48px;
    }
    .recorder {
        width: 100%;
        display: flex;
        flex-direction: column;
        gap: 14px;
    }
    .recorder-live-name {
        font-weight: 600;
        font-size: 1rem;
        color: var(--color-text-primary);
        overflow-wrap: anywhere;
        text-align: center;
        margin-bottom: 14px;
    }
    /* The record button is the card: round, red, in the middle, with the
       clock under it and the level beneath that. */
    .recorder-hero {
        width: 100%;
        border-radius: 18px;
        background-color: var(--color-bg-surface-alt);
        border: 1px solid var(--color-border-subtle);
        padding: 28px 20px 20px;
        display: flex;
        flex-direction: column;
        align-items: center;
        --recorder-meter: var(--color-text-danger);
        --recorder-meter-paused: var(--color-text-muted);
    }
    .recorder-record {
        width: 96px;
        height: 96px;
        border-radius: 50%;
        border: 6px solid var(--color-bg-surface);
        background-color: var(--color-text-danger);
        color: #ffffff;
        box-shadow: 0 0 0 2px var(--color-text-danger),
            0 6px 18px rgba(211, 47, 47, 0.25);
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 0;
        transition: transform 0.12s ease;
    }
    .recorder-record:hover:not(:disabled) {
        transform: scale(1.04);
    }
    .recorder-record:focus-visible {
        outline: 3px solid var(--color-brand-primary);
        outline-offset: 4px;
    }
    .recorder-record:disabled {
        opacity: 0.5;
        cursor: default;
    }
    /* Stop asks twice: armed, the button says so by changing shape rather
       than colour alone. */
    .recorder-record.is-armed {
        border-radius: 22px;
    }
    .recorder-record-icon {
        display: flex;
    }
    .recorder-record-caption {
        margin-top: 12px;
        font-weight: 600;
        color: var(--color-text-primary);
    }
    .recorder-clock {
        font-family: var(--font-mono);
        font-size: 2rem;
        font-weight: 600;
        color: var(--color-text-muted);
        margin-top: 2px;
    }
    .recorder-hero.is-live .recorder-clock {
        color: var(--color-text-primary);
    }
    .recorder-meter {
        display: block;
        width: 100%;
        max-width: 320px;
        height: 40px;
        margin: 8px 0 4px;
    }
    .recorder-hero .q-btn {
        margin-top: 8px;
    }
    @media (prefers-reduced-motion: reduce) {
        .recorder-record { transition: none; }
        .recorder-record:hover:not(:disabled) { transform: none; }
    }
    /* Name and microphone: two equal columns, one control style, so the
       two are the same height and width wherever they sit. */
    .recorder-settings {
        display: grid;
        grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        gap: 12px;
        width: 100%;
    }
    .recorder-setting {
        display: flex;
        flex-direction: column;
        gap: 4px;
        min-width: 0;
    }
    .recorder-setting-label {
        font-size: 0.8rem;
        color: var(--color-text-secondary);
    }
    .recorder-field {
        box-sizing: border-box;
        width: 100%;
        height: 44px;
        padding: 0 12px;
        border-radius: 8px;
        border: 1px solid var(--color-border);
        background-color: var(--color-bg-surface);
        color: var(--color-text-primary);
        font: inherit;
        font-size: 0.95rem;
        text-overflow: ellipsis;
    }
    .recorder-field::placeholder {
        color: var(--color-text-muted);
    }
    .recorder-field:focus-visible {
        outline: 2px solid var(--color-brand-primary);
        outline-offset: 1px;
    }
    .recorder-field:disabled {
        color: var(--color-text-muted);
    }
    @media (max-width: 400px) {
        .recorder-settings {
            grid-template-columns: minmax(0, 1fr);
        }
    }
    .recorder-safety {
        display: flex;
        flex-wrap: wrap;
        gap: 6px 18px;
        font-size: 0.85rem;
        color: var(--color-text-secondary);
    }
    .recorder-safety-item {
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }
    .recorder-primary,
    .recorder-secondary {
        border-radius: 999px !important;
        min-height: 52px;
        padding: 0 26px !important;
        font-size: 1rem;
        font-weight: 600;
    }
    .recorder-primary {
        background-color: var(--color-brand-accent) !important;
        color: var(--color-text-primary) !important;
        border: 1px solid var(--color-border);
    }
    .recorder-secondary {
        color: var(--color-text-primary) !important;
        background-color: var(--color-bg-surface) !important;
    }
    .recorder-stop.is-armed {
        background-color: var(--color-status-error-bg) !important;
        border-color: var(--color-status-error-border);
        color: var(--color-text-danger) !important;
    }
    .recorder-small {
        min-height: 40px;
        padding: 0 16px !important;
        font-size: 0.9rem;
    }
    .recorder-quiet {
        color: var(--color-text-secondary) !important;
    }
    .body--dark .recorder-quiet {
        border-color: transparent !important;
    }
    .recorder-discard.is-armed {
        color: var(--color-text-danger) !important;
    }
    .recorder-status {
        font-size: 0.9rem;
        color: var(--color-text-secondary);
        text-align: center;
        min-height: 1.2rem;
    }
    .recorder-banner {
        border-radius: 10px;
        padding: 10px 14px;
        font-size: 0.9rem;
        line-height: 1.35;
        color: var(--color-text-primary);
        border: 1px solid;
    }
    .recorder-banner-warn {
        background-color: var(--color-severity-maint-bg);
        border-color: var(--color-severity-maint-border);
    }
    .recorder-banner-danger {
        background-color: var(--color-status-error-bg);
        border-color: var(--color-status-error-border);
    }
    /* "Before you record": a note, not a warning -- the brand colour down
       its edge rather than the warning banners' yellow. */
    .recorder-notice {
        display: flex;
        align-items: flex-start;
        gap: 12px;
        padding: 14px 16px;
        border-radius: 10px;
        background-color: var(--color-bg-surface-alt);
        border: 1px solid var(--color-border-subtle);
        border-left: 4px solid var(--color-brand-primary);
    }
    .recorder-notice-icon {
        color: var(--color-brand-primary);
        flex: none;
        margin-top: 1px;
    }
    .recorder-notice-title {
        margin: 0 0 4px;
        font-size: 0.95rem;
        font-weight: 600;
        line-height: 1.4;
        color: var(--color-text-primary);
    }
    .recorder-notice > div {
        flex: 1;
        min-width: 0;
    }
    .recorder-notice-close {
        flex: none;
        margin: -6px -8px 0 0;
    }
    .recorder-notice-text {
        margin: 0;
        font-size: 0.9rem;
        line-height: 1.45;
        color: var(--color-text-secondary);
    }
    .recorder-help-row {
        display: flex;
        flex-wrap: wrap;
        justify-content: center;
        gap: 4px 16px;
    }
    /* Quasar caps a minimized dialog's card at 560px; the help text needs
       more room than that, so the cap is lifted here. */
    .recorder-help-card {
        width: 100%;
        max-width: min(760px, 95vw) !important;
    }
    /* Test audio.  A dialog is drawn at the body, outside the hero that
       defines the meter's colours, so it defines its own. */
    .recorder-test-card {
        width: 100%;
        max-width: 480px;
        --recorder-meter: var(--color-brand-primary);
        --recorder-meter-paused: var(--color-text-muted);
    }
    .recorder-test-intro {
        margin: 0 0 14px;
        font-size: 0.9rem;
        line-height: 1.45;
        color: var(--color-text-secondary);
    }
    .recorder-test-history {
        max-width: none;
        margin-top: 16px;
    }
    .recorder-level {
        width: 100%;
    }
    .recorder-hero .recorder-level {
        max-width: 320px;
    }
    .recorder-hero .recorder-test-verdict {
        justify-content: center;
        text-align: center;
    }
    .recorder-test-bar {
        position: relative;
        height: 14px;
        border-radius: 7px;
        overflow: hidden;
        background-color: var(--color-bg-surface-alt);
        border: 1px solid var(--color-border-subtle);
    }
    .recorder-test-bar-fill {
        height: 100%;
        background-color: var(--color-text-muted);
    }
    .recorder-test-bar-fill.is-ok { background-color: var(--color-brand-primary); }
    .recorder-test-bar-fill.is-warn { background-color: var(--color-severity-maint-icon); }
    .recorder-test-bar-fill.is-danger { background-color: var(--color-text-danger); }
    .recorder-test-bar-peak {
        position: absolute;
        top: 0;
        bottom: 0;
        width: 2px;
        margin-left: -1px;
        background-color: var(--color-text-primary);
    }
    .recorder-test-scale {
        display: flex;
        justify-content: space-between;
        margin-top: 2px;
        font-size: 0.75rem;
        color: var(--color-text-muted);
    }
    .recorder-test-verdict {
        display: flex;
        align-items: center;
        gap: 6px;
        margin-top: 10px;
        min-height: 2.9em;
        font-size: 0.9rem;
        line-height: 1.45;
        color: var(--color-text-secondary);
    }
    .recorder-test-verdict.is-ok .q-icon { color: var(--color-brand-primary); }
    .recorder-test-verdict.is-warn .q-icon { color: var(--color-severity-maint-icon); }
    .recorder-test-verdict.is-danger { color: var(--color-text-danger); }
    .recorder-test-sample {
        display: flex;
        flex-direction: column;
        align-items: flex-start;
        gap: 10px;
        margin-top: 12px;
    }
    .recorder-test-player {
        width: 100%;
    }
    .recorder-help-title {
        font-size: 1.2rem;
        font-weight: 700;
        line-height: 1.4;
        margin: 0 0 8px;
    }
    /* Short headed sections rather than one list: read once, before the
       first recording, and each part answers a question of its own. */
    .recorder-help-section {
        margin-top: 14px;
    }
    .recorder-help-heading {
        font-size: 0.95rem;
        font-weight: 700;
        line-height: 1.4;
        margin: 0 0 4px;
        color: var(--color-text-primary);
    }
    .recorder-help-section p {
        margin: 0 0 6px;
        font-size: 0.9rem;
        line-height: 1.45;
        color: var(--color-text-secondary);
    }
    .recorder-list {
        width: 100%;
        margin-top: 12px;
        display: flex;
        flex-direction: column;
        gap: 10px;
    }
    .recorder-list-heading {
        font-size: 1.1rem;
        font-weight: 700;
        margin: 0;
        line-height: 1.4;
        color: var(--color-text-primary);
    }
    .recorder-list-note {
        margin: 0;
        font-size: 0.85rem;
        color: var(--color-text-secondary);
    }
    .recorder-item {
        border: 1px solid var(--color-border-subtle);
        border-radius: 12px;
        padding: 12px 14px;
        background-color: var(--color-bg-surface);
        display: flex;
        flex-direction: column;
        gap: 10px;
    }
    .recorder-item-head {
        display: flex;
        align-items: flex-start;
        gap: 8px;
    }
    .recorder-item-text {
        flex: 1;
        min-width: 0;
    }
    .recorder-discard {
        flex: none;
        margin: -4px -6px 0 0;
    }
    .recorder-item-name {
        font-weight: 600;
        color: var(--color-text-primary);
        overflow-wrap: anywhere;
    }
    .recorder-item-meta {
        font-size: 0.8rem;
        color: var(--color-text-muted);
    }
    .recorder-item-state {
        display: flex;
        align-items: flex-start;
        gap: 6px;
        margin-top: 4px;
        font-size: 0.85rem;
        color: var(--color-text-secondary);
    }
    .recorder-item-state .q-icon {
        margin-top: 1px;
        flex: none;
    }
    .recorder-item-state.is-ok .q-icon { color: var(--color-brand-primary); }
    .recorder-item-state.is-warn .q-icon { color: var(--color-severity-maint-icon); }
    .recorder-item-state.is-danger { color: var(--color-text-danger); }
    .recorder-item-state.is-live .q-icon { color: var(--color-text-danger); }
    .recorder-item-actions {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
    }
    .recorder-reminder {
        display: flex;
        align-items: center;
        gap: 10px;
        width: 100%;
        padding: 8px 14px;
        border-radius: 10px;
        border: 1px solid var(--color-severity-info-border);
        background-color: var(--color-severity-info-bg);
        color: var(--color-text-primary);
        font-size: 0.9rem;
    }
    .recorder-reminder-text {
        flex: 1;
    }
    @media (max-width: 700px) {
        .recorder-page {
            padding: 4px 12px 40px;
        }
        .recorder-reminder {
            flex-wrap: wrap;
        }
    }
</style>
<script>
if (!window._scribeFocusModality) {
    window._scribeFocusModality = true;
    // Capture phase so a component that stops propagation on its own
    // container still lets the document see the keydown/pointerdown.
    document.addEventListener('keydown', function (e) {
        if (e.key === 'Tab') {
            document.body.classList.add('scribe-user-is-tabbing');
        }
    }, true);
    document.addEventListener('mousedown', function () {
        document.body.classList.remove('scribe-user-is-tabbing');
    }, true);
    document.addEventListener('pointerdown', function (e) {
        if (e.pointerType !== 'keyboard') {
            document.body.classList.remove('scribe-user-is-tabbing');
        }
    }, true);
}

// A toast that has focus takes it with it when it goes -- by Close, or by
// its own timeout -- and focus falls to the document body, so the next Tab
// starts from the top of the page (WCAG 2.4.3). Remember where it was before
// it went to the toast and put it back there afterwards.
if (!window._scribeToastFocus) {
    window._scribeToastFocus = true;
    (function () {

        var toastSelector = '.q-notification';
        var lastOutsideToast = null;
        var focusIsInToast = false;
        var watchedToasts = null;

        document.addEventListener('focusin', function (e) {
            var target = e.target;
            if (!target || !target.closest) return;

            focusIsInToast = !!target.closest(toastSelector);

            if (!focusIsInToast && target !== document.body) {
                lastOutsideToast = target;
            }
        }, true);

        var returnFocusFromToast = function () {
            if (!focusIsInToast) return;

            // Still on something real -- another toast, say: nothing was lost.
            var active = document.activeElement;
            if (active && active !== document.body && active.isConnected) return;

            focusIsInToast = false;

            // Only where it can be used: the place may be gone, or hidden behind
            // a dialog that has since closed.
            var target = lastOutsideToast;
            if (target && target.isConnected && target.getClientRects().length) {
                target.focus({ preventScroll: true });
            }
        };

        // Quasar adds its container to the body when the first toast is raised,
        // and nothing else is worth watching: only what happens inside it.
        var watchToasts = function () {
            var host = document.querySelector('.q-notifications');
            if (!host || host === watchedToasts) return;

            watchedToasts = host;
            new MutationObserver(returnFocusFromToast).observe(host, {
                childList: true,
                subtree: true,
            });
        };

        var startWatchingToasts = function () {
            new MutationObserver(watchToasts).observe(document.body, {
                childList: true,
            });
            watchToasts();
        };

        if (document.body) startWatchingToasts();
        else document.addEventListener('DOMContentLoaded', startWatchingToasts);
    })();
}
</script>
"""

# The Get from / Save to Sunet Drive dialog (utils/drive_dialogs.py): a
# folder tree beside a table of the folder's contents -- design B of the
# four drawn for it. Colours come from the theme's own tokens, so dark mode
# needs only the one rule for text on the green current-folder mark.
drive_styles = """
<style>
    .drive-browser {
        width: 900px;
        max-width: 95vw !important;
        min-width: 0 !important;
        height: min(680px, 90vh);
        padding: 0 !important;
        /* NiceGUI's card puts a gap between its children; here the head,
           the panes and the foot meet at their rules. */
        gap: 0 !important;
        display: flex;
        flex-direction: column;
        overflow: hidden;
    }
    .drive-tree .q-icon,
    .drive-cell-name .q-icon {
        font-size: 20px;
        color: var(--color-text-tertiary);
    }
    .drive-tree .drive-tree-current .q-icon {
        color: inherit;
    }
    .drive-browser-head,
    .drive-browser-foot {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        padding: 18px 24px;
        flex-shrink: 0;
    }
    .drive-browser-head {
        border-bottom: 1px solid var(--color-border-subtle);
    }
    .drive-browser-foot {
        border-top: 1px solid var(--color-border-subtle);
        flex-wrap: wrap;
    }
    .drive-browser-body {
        flex: 1 1 auto;
        display: flex;
        min-height: 0;
    }
    .drive-tree {
        width: 230px;
        flex-shrink: 0;
        overflow-y: auto;
        padding: 12px 8px;
        background: var(--color-bg-surface-alt);
        border-right: 1px solid var(--color-border-subtle);
    }
    .drive-tree .q-btn {
        width: 100%;
        justify-content: flex-start;
        text-align: left;
        min-height: 36px;
    }
    .drive-tree .q-btn .q-btn__content {
        justify-content: flex-start;
        flex-wrap: nowrap;
        min-width: 0;
    }
    .drive-tree .q-btn .block {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .drive-tree .drive-tree-current {
        background: var(--color-brand-accent) !important;
        font-weight: 600;
    }
    .body--dark .drive-tree .drive-tree-current {
        color: #ffffff !important;
    }
    .drive-table {
        flex: 1 1 auto;
        min-width: 0;
        display: flex;
        flex-direction: column;
    }
    .drive-table-rows {
        flex: 1 1 auto;
        overflow-y: auto;
    }
    /* One grid for the header and every row, so the columns line up. */
    .drive-row {
        display: grid;
        grid-template-columns: 40px minmax(0, 1fr) 100px 130px;
        align-items: center;
        gap: 0 8px;
        padding: 9px 20px;
        min-height: 44px;
        box-sizing: border-box;
        border-bottom: 1px solid var(--color-bg-surface-hover);
        cursor: pointer;
    }
    button.drive-row {
        width: 100%;
        background: none;
        border: 0;
        border-bottom: 1px solid var(--color-bg-surface-hover);
        font: inherit;
        color: inherit;
        text-align: left;
    }
    .drive-row input[type=checkbox] {
        width: 18px;
        height: 18px;
        margin: 0;
        accent-color: var(--color-btn-primary-bg);
        cursor: pointer;
    }
    .drive-row:hover {
        background: var(--color-bg-surface-hover);
    }
    .drive-row-head {
        font-size: 12px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: var(--color-text-tertiary);
        border-bottom-color: var(--color-border-subtle);
        cursor: default;
    }
    .drive-row-head:hover {
        background: transparent;
    }
    .drive-row-selected {
        background: var(--color-bg-surface-alt);
    }
    .drive-row-disabled {
        color: var(--color-text-tertiary);
        cursor: default;
    }
    .drive-row-disabled:hover {
        background: transparent;
    }
    .drive-cell-name {
        display: flex;
        align-items: center;
        gap: 8px;
        min-width: 0;
    }
    .drive-cell-name span {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .drive-cell-num {
        text-align: right;
        color: var(--color-text-muted);
        font-size: 13px;
    }
    .drive-row-up {
        display: none;
    }
    .drive-empty {
        padding: 24px 20px;
        color: var(--color-text-muted);
    }

    /* Importing from Drive (design A): heading and "File n of N", the file
       being imported on a row of its own, one bar segment per file. */
    .drive-progress {
        width: 520px;
        max-width: 95vw !important;
        min-width: 0 !important;
        padding: 28px 32px !important;
        gap: 18px !important;
        /* NiceGUI's card lines its children up at the start; here they
           span the card, or the bar has no width at all. */
        align-items: stretch !important;
    }
    .drive-progress-head {
        display: flex;
        align-items: baseline;
        justify-content: space-between;
        gap: 12px;
    }
    .drive-progress-count {
        font-size: 14px;
        color: var(--color-text-secondary);
        flex-shrink: 0;
    }
    .drive-progress-file {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 12px 14px;
        border-radius: 6px;
        background: var(--color-bg-surface-alt);
        min-width: 0;
    }
    .drive-progress-file span {
        font-size: 15px;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }
    .drive-progress-bar {
        display: grid;
        gap: 6px;
    }
    .drive-progress-segment {
        height: 6px;
        border-radius: 3px;
        background: var(--color-bg-surface-hover);
        position: relative;
        overflow: hidden;
    }
    .drive-progress-segment.is-done {
        background: var(--color-btn-primary-bg);
    }
    .drive-progress-segment.is-failed {
        background: var(--color-text-danger);
    }
    /* The file in flight: a highlight that moves, since there is no
       percentage within a file to fill it with. */
    .drive-progress-segment.is-busy::after {
        content: "";
        position: absolute;
        inset: 0;
        width: 40%;
        border-radius: 3px;
        background: var(--color-btn-primary-bg);
        animation: drive-progress-slide 1.4s ease-in-out infinite;
    }
    @keyframes drive-progress-slide {
        from { transform: translateX(-100%); }
        to { transform: translateX(250%); }
    }
    @media (prefers-reduced-motion: reduce) {
        .drive-progress-segment.is-busy::after {
            animation: none;
            width: 100%;
            opacity: 0.45;
        }
    }
    .drive-progress-note {
        font-size: 13px;
        color: var(--color-text-muted);
    }
    .drive-progress-foot {
        display: flex;
        justify-content: flex-end;
    }

    /* A phone has no room for two panes: the tree goes, a ".." row brings
       back the one thing it did there -- going up -- and the columns drop
       to name and size. */
    @media (max-width: 700px) {
        .drive-tree {
            display: none;
        }
        .drive-row-up {
            display: grid;
        }
        .drive-row {
            grid-template-columns: 40px minmax(0, 1fr) 80px;
            padding: 9px 12px;
        }
        .drive-row > :nth-child(4) {
            display: none;
        }
        .drive-browser-head,
        .drive-browser-foot {
            padding: 14px 16px;
        }
    }
</style>
"""

# Keep backward-compatible alias so existing `from utils.common import default_styles`
# and `from utils.styles import default_styles` both work during migration.
default_styles = theme_styles + drive_styles

# ---------------------------------------------------------------------------
# Chart color tokens for Plotly (keyed by light / dark)
# ---------------------------------------------------------------------------

chart_colors = {
    "light": {
        "bar_current": "#4F46E5",
        # #10B981 was 2.5:1 on the white card, under 1.4.11's 3:1.
        "bar_previous": "#059669",
        "bar_primary": "#082954",
        "bar_secondary": "#4caf50",
        "line_cpu": "#3b82f6",
        "line_memory": "#10b981",
        "line_gpu": "#8b5cf6",
        "line_gpu_mem": "#f59e0b",
        "fill_cpu": "rgba(59, 130, 246, 0.1)",
        "fill_memory": "rgba(16, 185, 129, 0.1)",
        "fill_gpu": "rgba(139, 92, 246, 0.1)",
        "fill_gpu_mem": "rgba(245, 158, 11, 0.1)",
        "wow_positive": "#2e7d32",
        "wow_negative": "#c62828",
        "wow_neutral": "#757575",
        "hourly_bar": "#1565c0",
        "heatmap_zero": "#f5f5f5",
        "heatmap_low": "#bbdefb",
    },
    "dark": {
        "bar_current": "#818cf8",
        "bar_previous": "#34d399",
        "bar_primary": "#5b9bd5",
        "bar_secondary": "#66bb6a",
        "line_cpu": "#60a5fa",
        "line_memory": "#34d399",
        "line_gpu": "#a78bfa",
        "line_gpu_mem": "#fbbf24",
        "fill_cpu": "rgba(96, 165, 250, 0.15)",
        "fill_memory": "rgba(52, 211, 153, 0.15)",
        "fill_gpu": "rgba(167, 139, 250, 0.15)",
        "fill_gpu_mem": "rgba(251, 191, 36, 0.15)",
        "wow_positive": "#66bb6a",
        "wow_negative": "#ef5350",
        "wow_neutral": "#b0b0b0",
        "hourly_bar": "#42a5f5",
        "heatmap_zero": "#1e1e1e",
        "heatmap_low": "#1a3a5c",
    },
}

# ---------------------------------------------------------------------------
# Severity styles (used by announcement banners)
# ---------------------------------------------------------------------------

severity_styles = {
    "info": {
        "css_class": "severity-info",
        "icon": "campaign",
        "icon_color": "var(--color-severity-info-icon)",
        "dismissible": True,
    },
    "maintenance": {
        "css_class": "severity-maintenance",
        "icon": "construction",
        "icon_color": "var(--color-severity-maint-icon)",
        "dismissible": True,
    },
    "major_incident": {
        "css_class": "severity-major_incident",
        "icon": "crisis_alert",
        "icon_color": "var(--color-severity-incident-icon)",
        "dismissible": False,
    },
}

# ---------------------------------------------------------------------------
# Menu style constants (used by page_init drawer)
# ---------------------------------------------------------------------------

menu_item_style = (
    "display: flex; align-items: center; gap: 12px; padding: 10px 16px;"
    " cursor: pointer; font-size: 1.05rem;"
    " transition: background-color 0.15s; width: 100%;"
    " white-space: nowrap; overflow: hidden;"
    # text-decoration and color are required, not cosmetic changes: the menu
    # entries are now <a> elements, which browsers underline and paint in the
    # link colour by default. Resetting both keeps the rendering identical to
    # the current div-based menu.
    " text-decoration: none; color: inherit;"
)

menu_active_style = (
    " background-color: var(--color-bg-surface-hover); font-weight: 600;"
    # Same left-edge accent stripe as .menu-item:hover in styles.py, inlined
    # here because this is an inline style (higher specificity than the
    # external :hover rule) and the current-page item needs the stripe
    # whether or not the pointer happens to be over it. See that rule's
    # comment for why a stripe rather than the fill itself carries 1.4.11.
    " box-shadow: inset 3px 0 0 0 var(--color-border);"
)

# ---------------------------------------------------------------------------
# Table column definitions
# ---------------------------------------------------------------------------

jobs_columns = [
    {
        "name": "filename",
        "label": "Filename",
        "field": "filename",
        "align": "left",
        "classes": "text-weight-medium",
    },
    {
        "name": "job_type",
        "label": "Type",
        "field": "job_type",
        "align": "left",
        "classes": "text-weight-medium",
    },
    {
        "name": "created_at",
        "label": "Created",
        "field": "created_at",
        "align": "left",
    },
    {
        "name": "update_at",
        "label": "Modified",
        "field": "updated_at",
        "align": "left",
    },
    {
        "name": "deletion_date",
        "label": "Scheduled deletion",
        "field": "deletion_date",
        "align": "left",
    },
    {
        "name": "status",
        "label": "Status",
        "field": "status",
        "align": "left",
    },
    {"name": "action", "label": "Action", "field": "action", "align": "center"},
]
