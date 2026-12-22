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

// Tab stays inside an open dialog (utils/dialog_focus.js, F-99), run without a
// browser: the script is read, given a made-up document of a few elements in
// order, and its keydown listener called with made-up key events. Run by
// tests/test_dialog_focus.py (skipped where there is no node), or directly:
// node --test tests/js/

"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "..", "..", "utils", "dialog_focus.js"), "utf8");

// An element at a place in the page. Elements are listed in document order and
// know their parent, which is all the script asks of them.
function element(name, options = {}) {
  return {
    name,
    parent: options.parent || null,
    order: 0,
    tabIndex: options.tabIndex === undefined ? 0 : options.tabIndex,
    disabled: Boolean(options.disabled),
    drawn: options.drawn === undefined ? true : options.drawn,
    classes: options.classes || [],
    inert: Boolean(options.inert),
    focused: 0,
    contains(other) {
      for (let node = other; node; node = node.parent) {
        if (node === this) {
          return true;
        }
      }

      return false;
    },
    closest(selector) {
      const wanted = selector.split(",").map((part) => part.trim());
      for (let node = this; node; node = node.parent) {
        for (const part of wanted) {
          if (part === "[inert]" && node.inert) {
            return node;
          }
          if (part.startsWith(".") && node.classes.includes(part.slice(1))) {
            return node;
          }
        }
      }

      return null;
    },
    getClientRects() {
      return this.drawn ? [{}] : [];
    },
    compareDocumentPosition(other) {
      if (other === this) {
        return 0;
      }
      let result = other.order > this.order ? 4 : 2;
      if (this.contains(other)) {
        result |= 16;
      }
      if (other.contains(this)) {
        result |= 8;
      }

      return result;
    },
    focus() {
      this.focused += 1;
      page.document.activeElement = this;
    },
  };
}

let page;

// A page with a body, some page elements, and the dialogs given: each a list of
// the elements in it (a string is a plain tabbable element).
function build(dialogs = [], { modal = "true", extra = [] } = {}) {
  const body = element("body", { tabIndex: -1 });
  const before = element("before", { parent: body });
  const everything = [body, before];
  const roots = [];

  for (const items of dialogs) {
    const root = element("dialog", { parent: body, tabIndex: -1 });
    root.modal = modal;
    everything.push(root);
    const built = items.map((item) => {
      const options = typeof item === "string" ? {} : item;
      const made = element(options.name || item, { parent: options.parent || root, ...options });
      everything.push(made);

      return made;
    });
    root.items = built;
    roots.push(root);
  }

  const after = element("after", { parent: body });
  everything.push(after, ...extra);
  everything.forEach((node, index) => {
    node.order = index;
  });

  const listeners = [];
  const document = {
    activeElement: body,
    querySelectorAll(selector) {
      if (selector.includes(".q-dialog")) {
        return roots.filter((root) => root.modal === "true");
      }

      return [];
    },
    addEventListener: (type, fn, capture) => listeners.push({ type, fn, capture }),
  };
  for (const root of roots) {
    root.querySelectorAll = () => root.items;
  }

  page = { document, body, before, after, roots };
  const window = {
    getComputedStyle: () => ({ visibility: "visible" }),
  };
  vm.runInContext(source, vm.createContext({ window, document }));
  page.listener = listeners.find((entry) => entry.type === "keydown");

  return page;
}

function key(options = {}) {
  return {
    key: "Tab",
    shiftKey: false,
    ctrlKey: false,
    altKey: false,
    metaKey: false,
    defaultPrevented: false,
    preventDefault() {
      this.defaultPrevented = true;
    },
    ...options,
  };
}

function press(options) {
  const event = key(options);
  page.listener.fn(event);

  return event;
}

test("it listens for keydown in the capture phase", () => {
  build([["a"]]);

  assert.ok(page.listener);
  assert.equal(page.listener.capture, true);
});

test("Tab from the last element goes to the first", () => {
  const { roots } = build([["a", "b", "c"]]);
  const [a, , c] = roots[0].items;
  page.document.activeElement = c;

  const event = press();

  assert.equal(event.defaultPrevented, true);
  assert.equal(page.document.activeElement, a);
});

test("Shift+Tab from the first element goes to the last", () => {
  const { roots } = build([["a", "b", "c"]]);
  const [a, , c] = roots[0].items;
  page.document.activeElement = a;

  const event = press({ shiftKey: true });

  assert.equal(event.defaultPrevented, true);
  assert.equal(page.document.activeElement, c);
});

test("in between, the browser's own order is left alone", () => {
  const { roots } = build([["a", "b", "c"]]);
  page.document.activeElement = roots[0].items[1];

  assert.equal(press().defaultPrevented, false);
  assert.equal(press({ shiftKey: true }).defaultPrevented, false);
  assert.equal(page.document.activeElement, roots[0].items[1]);
});

test("a dialog with one element keeps focus on it, both ways", () => {
  const { roots } = build([["close"]]);
  const [close] = roots[0].items;
  page.document.activeElement = close;

  assert.equal(press().defaultPrevented, true);
  assert.equal(page.document.activeElement, close);
  assert.equal(press({ shiftKey: true }).defaultPrevented, true);
  assert.equal(page.document.activeElement, close);
});

test("from the page behind, or the body, it takes focus in", () => {
  const { roots, before, body } = build([["a", "b"]]);
  const [a, b] = roots[0].items;

  page.document.activeElement = body;
  assert.equal(press().defaultPrevented, true);
  assert.equal(page.document.activeElement, a);

  page.document.activeElement = before;
  press({ shiftKey: true });
  assert.equal(page.document.activeElement, b);
});

test("what cannot be tabbed to is not an end of the dialog", () => {
  const { roots } = build([
    ["a", { name: "x", tabIndex: -1 }, "b", { name: "off", disabled: true }, { name: "gone", drawn: false }, { name: "ghost", inert: true }],
  ]);
  const [a, , b] = roots[0].items;

  page.document.activeElement = b;
  press();
  assert.equal(page.document.activeElement, a);

  page.document.activeElement = a;
  press({ shiftKey: true });
  assert.equal(page.document.activeElement, b);
});

test("a region that holds something to tab to is not the end while it does", () => {
  const { roots } = build([["region", "close"]]);
  const [region, close] = roots[0].items;
  const inner = element("inner", { parent: region });
  inner.order = region.order + 0.5;
  roots[0].items = [region, inner, close];
  page.document.activeElement = region;

  assert.equal(press().defaultPrevented, false);
  page.document.activeElement = close;
  press();
  assert.equal(page.document.activeElement, region);
});

test("only the dialog on top is kept to", () => {
  const { roots } = build([["a1", "a2"], ["b1", "b2"]]);
  page.document.activeElement = roots[1].items[1];

  press();

  assert.equal(page.document.activeElement, roots[1].items[0]);
});

test("a dialog that is not modal (Quick Jump) is left alone", () => {
  const { roots } = build([["a", "b"]], { modal: "false" });
  page.document.activeElement = roots[0].items[1];

  assert.equal(press().defaultPrevented, false);
});

test("with no dialog open it does nothing", () => {
  build([]);

  assert.equal(press().defaultPrevented, false);
});

test("focus in a Quasar menu or a notification is left alone", () => {
  const { roots } = build([["a", "b"]]);
  const menu = element("menu", { classes: ["q-menu"], parent: page.body });
  const notice = element("notice", { classes: ["q-notifications"], parent: page.body });

  for (const where of [menu, notice]) {
    page.document.activeElement = where;
    assert.equal(press().defaultPrevented, false);
    assert.equal(page.document.activeElement, where);
  }
  assert.equal(roots[0].items[0].focused, 0);
});

test("other keys, and Tab with Ctrl, Alt or Meta, are not taken", () => {
  const { roots } = build([["a", "b"]]);
  page.document.activeElement = roots[0].items[1];

  assert.equal(press({ key: "Enter" }).defaultPrevented, false);
  assert.equal(press({ ctrlKey: true }).defaultPrevented, false);
  assert.equal(press({ altKey: true }).defaultPrevented, false);
  assert.equal(press({ metaKey: true }).defaultPrevented, false);
  assert.equal(press({ defaultPrevented: true }).defaultPrevented, true);
  assert.equal(roots[0].items[0].focused, 0);
});

test("a second run of the script adds no second listener", () => {
  const listeners = [];
  const document = {
    activeElement: null,
    querySelectorAll: () => [],
    addEventListener: (type, fn) => listeners.push(type),
  };
  const context = vm.createContext({ window: {}, document });

  vm.runInContext(source, context);
  vm.runInContext(source, context);

  assert.deepEqual(listeners, ["keydown"]);
});
