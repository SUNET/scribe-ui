// Copyright (c) 2025-2026 Sunet.
//
// This file is part of Sunet Scribe.
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

// Tab stays inside an open dialog (F-99, WCAG 2.4.3).
//
// Quasar keeps focus in a dialog by listening for focusout and, when the
// element focus moved to is outside, putting it back. Tab from the last
// element of a dialog does not go to an element outside: it goes to nothing
// (document.body), and the focusout's target is still the element inside the
// dialog, so Quasar sees nothing to put right. Focus is then on the page
// behind a dialog that is still drawn over it: invisible, and a screen
// reader's cursor goes on reading what is hidden. The next Tab brings it back
// in, which is why this was missed in Chrome. Shift+Tab from the first element
// is the same.
//
// This takes Tab and Shift+Tab at the two ends only: from the last element
// forward to the first, from the first backward to the last, and from
// anywhere outside an open dialog (body, the page behind) in. Everything in
// between is the browser's own order, left alone.
//
// Left alone on purpose:
//   - a dialog that is not modal (aria-modal is "false" for one with no
//     backdrop -- Quick Jump is `seamless`), which is meant to be left;
//   - focus inside a Quasar menu (the list of a select, a date picker) or a
//     notification: they are not part of the dialog's own list of elements,
//     and Quasar closes and moves focus for them;
//   - any Tab with Ctrl, Alt or Meta held, or already taken.
//
// Nothing is read from, stored by or sent from this file. It is run once a
// page, however many times it is added (window.dialogTabTrapInstalled).
// Behaviour is run in node, without a browser: tests/js/dialog_focus.test.js.

(function () {
  "use strict";

  if (window.dialogTabTrapInstalled) {
    return;
  }
  window.dialogTabTrapInstalled = true;

  const TABBABLE = [
    "a[href]",
    "area[href]",
    "button",
    "input",
    "select",
    "textarea",
    "summary",
    "iframe",
    '[contenteditable]:not([contenteditable="false"])',
    "[tabindex]",
  ].join(",");

  // Where Quasar puts what belongs to a dialog's reader but not to its card.
  const LEAVE_ALONE = ".q-menu, .q-notifications";

  // Node.DOCUMENT_POSITION_PRECEDING and _FOLLOWING.
  const PRECEDING = 2;
  const FOLLOWING = 4;

  function isTabbable(element) {
    if (element.tabIndex < 0 || element.disabled) {
      return false;
    }
    if (element.closest("[inert]")) {
      return false;
    }

    // Not drawn: a hidden input, something under display: none.
    if (element.getClientRects().length === 0) {
      return false;
    }

    return window.getComputedStyle(element).visibility !== "hidden";
  }

  // The dialog on top, or null. A later one in the document is opened after.
  function openDialog() {
    const dialogs = document.querySelectorAll('.q-dialog[aria-modal="true"]');

    return dialogs.length === 0 ? null : dialogs[dialogs.length - 1];
  }

  function onKeydown(event) {
    if (
      event.key !== "Tab" ||
      event.defaultPrevented ||
      event.ctrlKey ||
      event.altKey ||
      event.metaKey
    ) {
      return;
    }

    const dialog = openDialog();
    if (dialog === null) {
      return;
    }

    const active = document.activeElement;
    if (active && active.closest && active.closest(LEAVE_ALONE)) {
      return;
    }

    const items = Array.from(dialog.querySelectorAll(TABBABLE)).filter(isTabbable);
    if (items.length === 0) {
      // Nowhere to go: stay where focus is, in the dialog.
      event.preventDefault();

      return;
    }

    const first = items[0];
    const last = items[items.length - 1];
    let target = null;

    if (!active || !dialog.contains(active)) {
      target = event.shiftKey ? last : first;
    } else if (event.shiftKey) {
      const before = items.some(
        (item) => item !== active && active.compareDocumentPosition(item) & PRECEDING
      );
      if (!before) {
        target = last;
      }
    } else {
      const after = items.some(
        (item) => item !== active && active.compareDocumentPosition(item) & FOLLOWING
      );
      if (!after) {
        target = first;
      }
    }

    if (target !== null) {
      event.preventDefault();
      target.focus();
    }
  }

  // Capture phase, so that a widget inside the dialog that stops Tab from
  // bubbling does not take the end of the dialog with it.
  document.addEventListener("keydown", onKeydown, true);
})();
