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

// The script of utils/list_position.py (a list page that is where the reader
// left it), run without a browser: read out of the module, given a small
// stand-in for the page and the tab's storage, and driven with made-up
// clicks and navigations. Run by tests/test_list_position.py (skipped where
// there is no node), or directly: node --test tests/js/

"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const module_ = fs.readFileSync(path.join(__dirname, "..", "..", "utils", "list_position.py"), "utf8");
const constant = (name) => Number(new RegExp("^" + name + " = (\\d+)", "m").exec(module_)[1]);
const start = module_.indexOf("<script>") + "<script>".length;
const end = module_.indexOf("</script>", start);
const SCRIPT = module_
  .slice(start, end)
  .replace("__ARMED_SECONDS__", constant("ARMED_SECONDS"))
  .replace("__GIVE_UP_MS__", constant("GIVE_UP_MS"))
  .replace("__SETTLE_FRAMES__", constant("SETTLE_FRAMES"))
  .replace("__SETTLE_MS__", constant("SETTLE_MS"));

const KEY = "scribe-list-position:/admin";

// A tab with a list in it: two customers (Alpha open or not, Beta), each with a
// card, in a scroll area. Opening Alpha pushes Beta's card down by 200.
function tab({ stored, navigation = "navigate", armed = false, pathname = "/admin" } = {}) {
  let now = 1000000;
  const storage = new Map();

  if (stored !== undefined) {
    storage.set(KEY, typeof stored === "string" ? stored : JSON.stringify(stored));
  }

  const listeners = {};
  const frames = [];
  const timers = [];
  const rootClasses = new Set();
  const everything = [];
  const clicks = [];
  const focused = [];

  function element(attrs, parent) {
    const classes = new Set();
    const el = {
      attrs,
      classes,
      parent: parent || null,
      parentElement: parent || null,
      children: [],
      classList: {
        contains: (name) => classes.has(name),
        add: (name) => classes.add(name),
        remove: (name) => classes.delete(name),
      },
      getAttribute: (name) => (name in attrs ? attrs[name] : null),
      closest(selector) {
        const name = selector.slice(1, -1);

        for (let node = el; node; node = node.parent) {
          if (name in node.attrs) {
            return node;
          }
        }

        return null;
      },
      querySelectorAll(selector) {
        const name = selector.slice(1, -1);

        return everything.filter((node) => node !== el && name in node.attrs && contains(el, node));
      },
      focus: (options) => focused.push({ el, options }),
    };

    if (parent) {
      parent.children.push(el);
    }

    everything.push(el);

    return el;
  }

  function contains(outer, inner) {
    for (let node = inner; node; node = node.parent) {
      if (node === outer) {
        return true;
      }
    }

    return false;
  }

  const area = element({});
  area.scrollTop = 0;
  area.scrollHeight = 5000;
  area.clientHeight = 600;
  area.scrollTo = ({ top }) => {
    area.scrollTop = top;
  };

  function group(name, tops) {
    const g = element({ "data-list-group": name }, area);
    const header = element({}, g);
    header.click = () => {
      clicks.push(name);
      g.classes.add("q-expansion-item--expanded");
    };
    g.querySelector = (selector) => (selector === ".q-expansion-item__container > .q-item" ? header : null);
    return g;
  }

  const alpha = group("Alpha");
  const beta = group("Beta");

  function card(id, within, base) {
    const c = element({ "data-list-item": id }, within);
    const stats = element({ "data-list-leaves": "statistics" }, c);
    const edit = element({ "data-list-leaves": "edit" }, c);
    // Beta's card is below Alpha's, which is 200 taller when it is open.
    c.getBoundingClientRect = () => ({
      top: base + (within === beta && alpha.classes.has("q-expansion-item--expanded") ? 200 : 0) - area.scrollTop,
      height: within.classes.has("q-expansion-item--expanded") || within === alpha || within === beta ? 150 : 0,
    });
    return { c, stats, edit };
  }

  const a1 = card("a1", alpha, 100);
  const b1 = card("b1", beta, 300);

  let observer = null;

  const sandbox = {
    document: {
      documentElement: { classList: { add: (n) => rootClasses.add(n), remove: (n) => rootClasses.delete(n), contains: (n) => rootClasses.has(n) } },
      body: {},
      addEventListener: (type, fn) => {
        listeners[type] = fn;
      },
      querySelectorAll: (selector) => {
        const name = selector.slice(1, -1);
        return everything.filter((node) => name in node.attrs);
      },
    },
    location: { pathname },
    sessionStorage: {
      getItem: (key) => (storage.has(key) ? storage.get(key) : null),
      setItem: (key, value) => storage.set(key, String(value)),
      removeItem: (key) => storage.delete(key),
    },
    performance: { getEntriesByType: () => [{ type: navigation }] },
    getComputedStyle: (node) => ({ overflowY: node === area ? "auto" : "visible" }),
    requestAnimationFrame: (fn) => frames.push(fn),
    setTimeout: (fn, ms) => timers.push({ fn, at: now + ms }),
    MutationObserver: function (callback) {
      observer = { callback, observed: false, disconnected: false };
      this.observe = () => {
        observer.observed = true;
      };
      this.disconnect = () => {
        observer.disconnected = true;
      };
    },
    Date: { now: () => now },
    window: { scrollBy: () => assert.fail("the list is in a scroll area, not the window") },
    isFinite,
    JSON,
    Array,
  };

  if (armed !== false && stored && typeof stored === "object") {
    stored.armed = armed === true ? now - 1000 : armed;
    storage.set(KEY, JSON.stringify(stored));
  }

  vm.runInNewContext(SCRIPT, sandbox);

  return {
    sandbox, storage, area, alpha, beta, a1, b1, rootClasses, clicks, focused,
    get observer() { return observer; },
    saved: () => JSON.parse(storage.get(KEY) || "null"),
    click(target, detail = 1) {
      listeners.click({ target, detail });
    },
    arm() {
      sandbox.window.scribeListPosition.arm("/admin");
    },
    // The page's elements are in: the script looks for its card.
    arrive() {
      observer.callback();
    },
    // Frames until nothing is waiting, a few milliseconds each.
    settle(max = 40) {
      for (let at = 0; at < max && frames.length; at += 1) {
        now += 16;
        frames.splice(0).forEach((fn) => fn());
      }
    },
    wait(ms) {
      now += ms;
      timers.filter((t) => t.at <= now).forEach((t) => t.fn());
    },
  };
}

test("leaving from a card's button remembers the card, where it stood and the groups that were open", () => {
  const t = tab();
  t.alpha.classes.add("q-expansion-item--expanded");
  t.area.scrollTop = 150;
  t.click(t.b1.edit);

  assert.deepEqual(t.saved(), { item: "b1", action: "edit", top: 350, open: ["Alpha"], keyboard: false, armed: 0 });
});

test("a click anywhere else remembers nothing", () => {
  const t = tab();
  t.click(t.alpha);
  t.click({ closest: () => null });

  assert.equal(t.saved(), null);
});

test("the browser's Back puts the groups and the card back, and keeps what it remembered", () => {
  // Left with Alpha open and Beta's card 250 from the top of the screen.
  const t = tab({ stored: { item: "b1", action: "statistics", top: 250, open: ["Alpha"], keyboard: true, armed: 0 }, navigation: "back_forward" });

  assert.ok(t.rootClasses.has("scribe-restoring"), "hidden until it is put back");

  t.arrive();
  t.settle();

  assert.deepEqual(t.clicks, ["Alpha"]);
  assert.equal(t.b1.c.getBoundingClientRect().top, 250);
  assert.equal(t.area.scrollTop, 250);
  assert.ok(!t.rootClasses.has("scribe-restoring"), "shown again");
  assert.equal(t.focused.length, 1);
  assert.equal(t.focused[0].el, t.b1.stats);
  assert.equal(JSON.stringify(t.focused[0].options), JSON.stringify({ preventScroll: true }));
  assert.ok(t.saved(), "Back can be pressed again");
});

test("a reader who left with a pointer does not get a button that looks pressed", () => {
  const t = tab({ stored: { item: "b1", action: "statistics", top: 250, open: [], keyboard: false, armed: 0 }, navigation: "back_forward" });
  t.arrive();
  t.settle();

  assert.equal(t.b1.c.getBoundingClientRect().top, 250);
  assert.equal(t.focused.length, 0);
});

test("pressing Enter or Space on a button is a click with a count of 0, and is remembered as the keyboard", () => {
  const t = tab();
  t.click(t.b1.edit, 0);

  assert.equal(t.saved().keyboard, true);

  t.click(t.b1.edit, 1);

  assert.equal(t.saved().keyboard, false);
});

test("a group that was already open is not clicked shut", () => {
  const t = tab({ stored: { item: "b1", action: "edit", top: 250, open: ["Alpha"], armed: 0 }, navigation: "back_forward" });
  t.alpha.classes.add("q-expansion-item--expanded");
  t.arrive();
  t.settle();

  assert.deepEqual(t.clicks, []);
});

test("a return by Back, Cancel or Save is put back once and is then used up", () => {
  const t = tab({ stored: { item: "b1", action: "edit", top: 250, open: [], armed: 0 }, armed: true });

  assert.equal(t.saved(), null, "used up at once");
  t.arrive();
  t.settle();

  assert.equal(t.b1.c.getBoundingClientRect().top, 250);
});

test("a return that is too old, and a visit from the menu, start at the top and forget it", () => {
  const stale = tab({ stored: { item: "b1", action: "edit", top: 250, open: ["Alpha"], armed: 0 }, armed: 1 });

  assert.equal(stale.saved(), null);
  assert.ok(!stale.rootClasses.has("scribe-restoring"));

  const menu = tab({ stored: { item: "b1", action: "edit", top: 250, open: [], armed: 0 }, navigation: "navigate" });

  assert.equal(menu.saved(), null);
  assert.ok(!menu.rootClasses.has("scribe-restoring"));
  assert.equal(menu.area.scrollTop, 0);
});

test("a reload starts at the top", () => {
  const t = tab({ stored: { item: "b1", action: "edit", top: 250, open: [], armed: 0 }, navigation: "reload" });

  assert.equal(t.saved(), null);
  assert.ok(!t.rootClasses.has("scribe-restoring"));
});

test("arm marks what was remembered as on its way back, and only that", () => {
  // Armed from the edit page, which is not the list: what the list left is kept.
  const t = tab({ stored: { item: "b1", action: "edit", top: 250, open: [], armed: 0 }, armed: 0, pathname: "/admin/edit" });

  assert.equal(t.saved().armed, 0);

  t.arm();

  assert.ok(t.saved().armed > 0);

  const none = tab({ pathname: "/admin/edit" });
  none.arm();

  assert.equal(none.saved(), null);
});

test("what was remembered is not trusted", () => {
  for (const bad of [
    "not json",
    "null",
    "[1]",
    { item: 5, top: 1, open: [], armed: 0 },
    { item: "b1", top: "250", open: [], armed: 0 },
    { item: "b1", top: Infinity, open: [], armed: 0 },
    { item: "b1", top: NaN, open: [], armed: 0 },
  ]) {
    const t = tab({ stored: bad, navigation: "back_forward" });

    assert.doesNotThrow(() => {
      if (t.observer) {
        t.arrive();
        t.settle();
      }
    });
    assert.equal(t.area.scrollTop, 0, JSON.stringify(bad));
    assert.ok(!t.rootClasses.has("scribe-restoring"), JSON.stringify(bad));
  }
});

test("open groups that are not text, or are gone, are left out and the card is still found", () => {
  const t = tab({ stored: { item: "b1", action: "edit", top: 250, open: [7, "Alpha", null], armed: 0 }, navigation: "back_forward" });
  t.arrive();
  t.settle();

  assert.deepEqual(t.clicks, ["Alpha"]);
  assert.equal(t.b1.c.getBoundingClientRect().top, 250);
});

test("a card that is gone: the list is shown as it is, and nothing is scrolled", () => {
  const t = tab({ stored: { item: "gone", action: "edit", top: 250, open: [], armed: 0 }, navigation: "back_forward" });
  t.arrive();
  t.wait(10000);

  assert.ok(!t.rootClasses.has("scribe-restoring"));
  assert.equal(t.area.scrollTop, 0);
  assert.equal(t.focused.length, 0);
});

test("no list at all: shown as it is once it has waited long enough", () => {
  const t = tab({ stored: { item: "b1", action: "edit", top: 250, open: [], armed: 0 }, navigation: "back_forward" });

  assert.ok(t.rootClasses.has("scribe-restoring"));

  t.wait(constant("GIVE_UP_MS") + 1000);

  assert.ok(!t.rootClasses.has("scribe-restoring"));
});

test("the script keeps to the tab: no network, no cookies, no storage that outlives it", () => {
  assert.ok(!/fetch|XMLHttpRequest|sendBeacon|localStorage|document\.cookie|innerHTML|eval\(/.test(SCRIPT));
  assert.ok(SCRIPT.includes("sessionStorage"));
});
