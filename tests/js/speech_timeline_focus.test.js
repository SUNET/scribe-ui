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

// When the Timeline strip takes keyboard focus (pressing on it, pulling a
// caption, Ctrl+Shift+L), without a browser: the component is read from its
// source and the methods are run on a made-up strip whose focus is recorded.
// Run by tests/test_speech_timeline.py (skipped where there is no node), or
// directly: node --test tests/js/

"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "..", "..", "utils", "speech_timeline.js"),
  "utf8"
);

function load(document) {
  const context = vm.createContext({ module: {}, document, window: {}, performance: { now: () => 0 } });
  vm.runInContext(source.replace("export default", "module.exports ="), context);

  return context.module.exports.methods;
}

// A strip whose root records what it was asked to focus, with the page's
// activeElement kept in step the way a browser does.
function strip(overrides = {}) {
  const document = { activeElement: null };
  const methods = load(document);
  const calls = [];

  const root = {
    focus(options) {
      // Copied: an object made inside the component's context is not of this
      // context's Object, and deepEqual tells the two apart.
      calls.push({ what: "focus", options: options && JSON.parse(JSON.stringify(options)) });
      document.activeElement = root;
    },
    getBoundingClientRect: () => ({ left: 0, width: 100 }),
    style: {},
  };

  const self = {
    $refs: { root },
    $emit() {},
    shown: true,
    span: () => 120,
    drag: null,
    creating: null,
    dragged: false,
    preview: null,
    readout: "",
    secondsAt: () => 10,
    captionAt: () => null,
    pixelsPerSecond: () => 10,
    snap: (seconds) => seconds,
    timecode: (seconds) => String(seconds),
    draw() {},
    startCreate() {
      calls.push({ what: "startCreate" });
    },
    ...overrides,
  };

  for (const name of ["focusStrip", "onWindowKey", "showKeyRing", "hideKeyRing", "onDown", "onDragMove"]) {
    self[name] = methods[name].bind(self);
  }

  return { self, calls, root, document };
}

function key(options = {}) {
  return {
    code: "KeyL",
    ctrlKey: true,
    shiftKey: true,
    altKey: false,
    metaKey: false,
    repeat: false,
    defaultPrevented: false,
    preventDefault() {
      this.defaultPrevented = true;
    },
    ...options,
  };
}

function press(clientX = 5) {
  return {
    clientX,
    defaultPrevented: false,
    preventDefault() {
      this.defaultPrevented = true;
    },
  };
}

test("Ctrl+Shift+L puts focus on the strip, and scrolls it into view", () => {
  const { self, calls } = strip();
  const event = key();

  self.onWindowKey(event);

  assert.deepEqual(calls, [{ what: "focus", options: undefined }]);
  assert.equal(event.defaultPrevented, true);
});

test("it does nothing, and takes nothing, when the strip already has focus", () => {
  const { self, calls, root, document } = strip();
  document.activeElement = root;
  const event = key();

  self.onWindowKey(event);

  assert.deepEqual(calls, []);
  assert.equal(event.defaultPrevented, true);
});

test("only exactly Ctrl and Shift with the L key", () => {
  for (const options of [
    { ctrlKey: false },
    { shiftKey: false },
    { altKey: true },
    { metaKey: true },
    { code: "KeyK" },
    { code: "Space" },
  ]) {
    const { self, calls } = strip();
    const event = key(options);

    self.onWindowKey(event);

    assert.deepEqual(calls, [], JSON.stringify(options));
    assert.equal(event.defaultPrevented, false, JSON.stringify(options));
  }
});

test("a key held down, or one already taken, is left alone", () => {
  for (const options of [{ repeat: true }, { defaultPrevented: true }]) {
    const { self, calls } = strip();

    self.onWindowKey(key(options));

    assert.deepEqual(calls, [], JSON.stringify(options));
  }
});

test("nothing is taken where there is no strip to focus", () => {
  for (const overrides of [{ shown: false }, { span: () => 0 }]) {
    const { self, calls } = strip(overrides);
    const event = key();

    self.onWindowKey(event);

    assert.deepEqual(calls, []);
    assert.equal(event.defaultPrevented, false, "the browser's own key stays the browser's");
  }
});

test("pressing on empty strip focuses it without scrolling, before a caption is started", () => {
  const { self, calls } = strip();

  self.onDown(press());

  assert.deepEqual(calls, [
    { what: "focus", options: { preventScroll: true } },
    { what: "startCreate" },
  ]);
});

test("pressing on empty strip where nothing can be made still focuses it", () => {
  const { self, calls } = strip({ startCreate() {} });

  self.onDown(press());

  assert.deepEqual(calls, [{ what: "focus", options: { preventScroll: true } }]);
});

test("pressing on a caption does not focus the strip: a click there goes to the text", () => {
  const found = { caption: { id: 3, start: 5, end: 15 }, edge: null };
  const { self, calls } = strip({ captionAt: () => found });
  const event = press();

  self.onDown(event);

  assert.deepEqual(calls, []);
  assert.equal(event.defaultPrevented, true);
  assert.equal(self.drag.id, 3);
});

test("pulling a caption focuses the strip once the pull begins, once", () => {
  const found = { caption: { id: 3, start: 5, end: 15 }, edge: null };
  const { self, calls } = strip({ captionAt: () => found });

  self.onDown(press());

  // Under the two pixels it takes to be a pull rather than a click.
  self.secondsAt = () => 10.1;
  self.onDragMove({ clientX: 11 });

  assert.equal(self.dragged, false);
  assert.deepEqual(calls, []);

  self.secondsAt = () => 14;
  self.onDragMove({ clientX: 14 });
  self.secondsAt = () => 16;
  self.onDragMove({ clientX: 16 });

  assert.equal(self.dragged, true);
  assert.deepEqual(calls, [{ what: "focus", options: { preventScroll: true } }]);
});

// A strip root that keeps its attributes, and that the browser may or may not
// show a focus ring on (what :focus-visible says).
function ringed(focusVisible) {
  const made = strip();
  const attrs = new Set();

  made.root.setAttribute = (name) => attrs.add(name);
  made.root.removeAttribute = (name) => attrs.delete(name);
  made.root.matches = (selector) => selector === ":focus-visible" && focusVisible;

  return { ...made, attrs };
}

test("Ctrl+Shift+L marks the strip where the browser draws no ring for it", () => {
  // Chrome does not count a key with Ctrl in it as a keyboard: straight after
  // a click, the strip had focus and :focus-visible was false.
  const { self, attrs } = ringed(false);

  self.onWindowKey(key());

  assert.equal(attrs.has("data-key-focus"), true);
});

test("it leaves the strip unmarked where the browser draws the ring itself", () => {
  const { self, attrs } = ringed(true);

  self.onWindowKey(key());

  assert.equal(attrs.has("data-key-focus"), false);
});

test("the mark goes when the strip is pressed on and when focus leaves it", () => {
  const { self, attrs } = ringed(false);

  self.onWindowKey(key());
  assert.equal(attrs.has("data-key-focus"), true);

  self.onDown(press());
  assert.equal(attrs.has("data-key-focus"), false);

  self.onWindowKey(key());
  self.$refs.root.matches = () => false;
  self.hideKeyRing();
  assert.equal(attrs.has("data-key-focus"), false);
});

test("a key that is not Ctrl+Shift+L marks nothing", () => {
  const { self, attrs } = ringed(false);

  self.onWindowKey(key({ shiftKey: false }));
  self.onWindowKey(key({ code: "KeyK" }));

  assert.equal(attrs.size, 0);
});

test("a strip that cannot take attributes does not break the key", () => {
  const { self, calls } = strip();

  self.onWindowKey(key());

  assert.deepEqual(calls, [{ what: "focus", options: undefined }]);
});
