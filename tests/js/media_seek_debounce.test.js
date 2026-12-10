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

// How often the player is told to seek (SUNET/scribe-ui#194), without a
// browser: the Timeline's seekTo and the player bar's moveTo are run on made-up
// objects with a clock that only moves when the test says so. Run by
// tests/test_speech_timeline.py (skipped where there is no node), or directly:
// node --test tests/js/

"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

// A clock that stands still until advance() is called.
function clock() {
  let now = 0;
  let next = 1;
  const timers = new Map();

  return {
    setTimeout(fn, ms) {
      const id = next++;
      timers.set(id, { at: now + ms, fn });
      return id;
    },
    clearTimeout(id) {
      timers.delete(id);
    },
    advance(ms) {
      const until = now + ms;

      for (;;) {
        const due = [...timers.entries()]
          .filter(([, timer]) => timer.at <= until)
          .sort((a, b) => a[1].at - b[1].at)[0];

        if (!due) break;

        now = due[1].at;
        timers.delete(due[0]);
        due[1].fn();
      }

      now = until;
    },
    pending: () => timers.size,
  };
}

function load(file, time) {
  const source = fs.readFileSync(
    path.join(__dirname, "..", "..", "utils", file),
    "utf8"
  );
  const context = vm.createContext({
    module: {},
    document: {},
    window: {},
    setTimeout: time.setTimeout,
    clearTimeout: time.clearTimeout,
  });

  vm.runInContext(source.replace("export default", "module.exports ="), context);

  return { component: context.module.exports, quiet: vm.runInContext("SEEK_QUIET", context) };
}

// A player that remembers every time it was told to seek.
function player() {
  let at = 0;
  const seeks = [];

  return {
    seeks,
    paused: true,
    ended: false,
    duration: 6000,
    volume: 1,
    muted: false,
    playbackRate: 1,
    readyState: 4,
    videoWidth: 640,
    get currentTime() {
      return at;
    },
    set currentTime(value) {
      seeks.push(value);
      at = value;
    },
  };
}

function bind(self, component, names) {
  for (const name of names) self[name] = component.methods[name].bind(self);
}

function strip(time) {
  const { component, quiet } = load("speech_timeline.js", time);
  const self = {
    video: player(),
    position: 0,
    draws: 0,
    seekPending: null,
    seekTimer: null,
    span: () => 6000,
    draw() {
      this.draws += 1;
    },
  };

  bind(self, component, ["seekTo", "commitSeek", "flushSeek", "dropSeek"]);

  return { self, quiet };
}

function bar(time) {
  const { component, quiet } = load("player_controls.js", time);
  const self = {
    video: player(),
    duration: 6000,
    current: 0,
    scrubbing: false,
    seekTarget: null,
    seekTimer: null,
  };

  bind(self, component, ["moveTo", "commitSeek", "flushSeek", "endScrub", "sync"]);

  return { self, quiet };
}

test("the two components wait the same time", () => {
  const time = clock();

  assert.equal(strip(time).quiet, bar(time).quiet);
  assert.ok(strip(time).quiet >= 100 && strip(time).quiet <= 300);
});

test("Timeline: a key held down is one seek, when it lets go", () => {
  const time = clock();
  const { self, quiet } = strip(time);

  for (let i = 1; i <= 60; i += 1) {
    self.seekTo(i * 0.5);
    time.advance(16);
  }

  // The strip followed every one; the player has not been asked anything.
  assert.equal(self.position, 30);
  assert.equal(self.draws, 60);
  assert.deepEqual(self.video.seeks, []);

  time.advance(quiet);

  assert.deepEqual(self.video.seeks, [30]);
  assert.equal(self.seekPending, null);
});

test("Timeline: two moves with a pause between them are two seeks", () => {
  const time = clock();
  const { self, quiet } = strip(time);

  self.seekTo(10);
  time.advance(quiet + 1);
  self.seekTo(20);
  time.advance(quiet + 1);

  assert.deepEqual(self.video.seeks, [10, 20]);
});

test("Timeline: it never goes past either end", () => {
  const time = clock();
  const { self, quiet } = strip(time);

  self.seekTo(-5);
  time.advance(quiet);
  self.seekTo(99999);
  time.advance(quiet);

  assert.deepEqual(self.video.seeks, [0, 6000]);
});

test("Timeline: a move still waiting is sent at once when something has to read the player", () => {
  const time = clock();
  const { self } = strip(time);

  self.seekTo(42);
  self.flushSeek();

  assert.deepEqual(self.video.seeks, [42]);
  assert.equal(time.pending(), 0);

  time.advance(1000);

  assert.deepEqual(self.video.seeks, [42]);
});

test("Timeline: flushing when nothing waits does nothing", () => {
  const time = clock();
  const { self } = strip(time);

  self.flushSeek();

  assert.deepEqual(self.video.seeks, []);
});

test("Timeline: a click goes ahead of a move still waiting, and is not taken back", () => {
  const time = clock();
  const { self, quiet } = strip(time);

  self.seekTo(100);
  self.dropSeek();
  self.video.currentTime = 7;
  time.advance(quiet * 3);

  assert.deepEqual(self.video.seeks, [7]);
});

test("Timeline: with no player there is nothing to tell, and nothing breaks", () => {
  const time = clock();
  const { self, quiet } = strip(time);

  self.video = null;
  self.seekTo(10);
  time.advance(quiet);

  assert.equal(self.position, 10);
  assert.equal(self.seekPending, null);
});

test("Player bar: dragging is one seek, and the thumb follows every step", () => {
  const time = clock();
  const { self, quiet } = bar(time);

  for (let i = 1; i <= 80; i += 1) {
    self.scrubbing = true;
    self.moveTo(i * 10);
    time.advance(10);
    assert.equal(self.current, i * 10);
  }

  assert.deepEqual(self.video.seeks, []);

  time.advance(quiet);

  assert.deepEqual(self.video.seeks, [800]);
});

test("Player bar: letting go sends the last place at once", () => {
  const time = clock();
  const { self } = bar(time);

  self.scrubbing = true;
  self.moveTo(1234);
  self.endScrub();

  assert.deepEqual(self.video.seeks, [1234]);
  assert.equal(self.scrubbing, false);
  assert.equal(self.current, 1234);
  assert.equal(time.pending(), 0);
});

test("Player bar: the player's own position does not pull the thumb back while a move waits", () => {
  const time = clock();
  const { self, quiet } = bar(time);

  self.moveTo(500);
  self.sync();

  assert.equal(self.current, 500);

  time.advance(quiet);
  self.sync();

  assert.deepEqual(self.video.seeks, [500]);
  assert.equal(self.current, 500);
});

test("Player bar: steps from the keyboard add up before the player is told", () => {
  const time = clock();
  const { self, quiet } = bar(time);

  for (let i = 0; i < 6; i += 1) {
    self.moveTo(self.current + 5);
    time.advance(20);
  }

  time.advance(quiet);

  assert.deepEqual(self.video.seeks, [30]);
});

test("Player bar: it is kept inside the recording, and does nothing before the length is known", () => {
  const time = clock();
  const { self, quiet } = bar(time);

  self.moveTo(-10);
  time.advance(quiet);
  self.moveTo(99999);
  time.advance(quiet);

  assert.deepEqual(self.video.seeks, [0, 6000]);

  self.duration = 0;
  self.moveTo(50);
  time.advance(quiet);

  assert.deepEqual(self.video.seeks, [0, 6000]);
});
