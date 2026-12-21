// Copyright (c) 2025-2026 Sunet.
// Contributor: Kristofer Hallin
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

// A transcription editor: one contenteditable holding every speaker turn.
//
// The gutter cells carry the speaker; the cell itself carries the timing,
// as a pair of plain inputs. Both are real elements so they can be clicked
// or typed into, but contenteditable=false, so the caret cannot enter them
// through the surrounding text and typing there can never damage it.
//
// Structural keys are intercepted rather than left to the browser. Enter,
// Backspace at the start of a block and Delete at its end would otherwise let
// the browser invent or destroy elements inside the contenteditable, which is
// where this kind of editor usually falls apart. Instead each of them is
// reported to the server, which owns the block structure and sends back a
// fresh set. The contenteditable is then only ever doing what it is reliable
// at: editing text inside one block.

// What a caption of song, or of music under the picture, is written with.
const NOTE = "\u266a";

export default {
  template: `
    <div class="transcript-editor" :class="{ 'transcript-show-edits': showEdits, 'transcript-subtitle-mode': subtitleMode }">
      <div
        class="transcript-body"
        contenteditable="true"
        role="textbox"
        aria-multiline="true"
        spellcheck="false"
        :aria-label="subtitleMode ? 'Captions' : 'Transcript'"
        aria-describedby="transcript-editor-keys"
        aria-keyshortcuts="Alt+ArrowUp Alt+ArrowDown"
        @input="onInput"
        @keydown="onKeydown"
        @keyup="updateCaretBlock"
        @click="onClick"
        @blur="onBlur"
        @paste="onPaste"
        @cut="onCut"
        @drop.prevent
        @dragover.prevent
        ref="body"
      ><template v-for="block in blocks" :key="blockKey(block)"><div
          v-if="block.pause"
          class="transcript-pause"
          contenteditable="false"
          role="note"
        ><span aria-hidden="true">{{ block.pause.label }}</span><span class="sr-only">{{ block.pause.spoken }}</span></div><div
          class="transcript-gutter"
          contenteditable="false"
          :data-id="block.id"
        ><span
            v-if="subtitleMode"
            class="transcript-subtitle-index"
            title="Caption number. Renumbered automatically when captions are split, merged or deleted."
          >#{{ block.id }}</span><div
            v-if="subtitleMode"
            class="transcript-subtitle-counts"
          ><span
              v-for="(count, i) in (liveCounts[block.id] || block.line_counts)"
              :key="i"
              class="transcript-count-row"
            ><span
                class="transcript-count"
                :class="{ 'transcript-count-exceeded': count.exceeded }"
                :title="count.tooltip"
              >{{ count.length }}</span></span></div><span
            v-else
            class="transcript-speaker"
            title="Who is speaking. Click to assign a different speaker, rename one, or add one."
            role="button"
            :aria-label="'Speaker: ' + block.speaker + (block.pause ? '. ' + block.pause.spoken + ' before this paragraph' : '') + '. Activate to change.'"
            aria-haspopup="true"
            :aria-expanded="String(menu.open && menu.id === block.id)"
            :tabindex="controlTabindex(block.id, 'speaker')"
            :data-id="block.id"
            data-col="speaker"
            @focus="setActiveControl(block.id, 'speaker')"
            @keydown="onControlKeydown($event, block.id, 'speaker')"
          >{{ block.speaker }}</span><span v-if="!subtitleMode" class="transcript-colon" aria-hidden="true">:</span></div><div
          class="transcript-cell"
          :class="{ 'transcript-cell-active': block.id === activeId, 'transcript-cell-editing': block.id === caretId, 'transcript-cell-invalid': block.invalid, 'transcript-cell-warning': block.warning, 'transcript-cell-reviewing': block.id === reviewId, 'transcript-cell-muted': mutedIds.includes(block.id), 'transcript-cell-commenting': block.id === commentId }"
          :data-id="block.id"
        ><div
            v-if="!subtitleMode"
            class="transcript-time"
            contenteditable="false"
            :data-id="block.id"
          ><input
              class="transcript-time-input"
              title="When this caption appears (HH:MM:SS.mmm). Click to edit."
              aria-label="Start time"
              :tabindex="controlTabindex(block.id, 'start')"
              :data-id="block.id"
              data-col="start"
              :value="block.start_label"
              @click.stop
              @focus="setActiveControl(block.id, 'start')"
              @keydown="onTimeInputKeydown($event, block.id, 'start')"
              @blur="retimeBlock(block.id, 'start', $event)"
            /><span class="transcript-dash">-</span><input
              class="transcript-time-input"
              title="When this caption disappears (HH:MM:SS.mmm). Click to edit."
              aria-label="End time"
              :tabindex="controlTabindex(block.id, 'end')"
              :data-id="block.id"
              data-col="end"
              :value="block.end_label"
              @click.stop
              @focus="setActiveControl(block.id, 'end')"
              @keydown="onTimeInputKeydown($event, block.id, 'end')"
              @blur="retimeBlock(block.id, 'end', $event)"
            /></div><div
            v-if="subtitleMode"
            class="transcript-subtitle-content"
          ><div
              class="transcript-subtitle-time"
              contenteditable="false"
              :data-id="block.id"
            ><div class="transcript-subtitle-timing"><input
                  class="transcript-time-input"
                  title="When this caption appears (HH:MM:SS.mmm). Click to edit."
                  aria-label="Start time"
                  :tabindex="controlTabindex(block.id, 'start')"
                  :data-id="block.id"
                  data-col="start"
                  :value="block.start_label"
                  @click.stop
                  @focus="setActiveControl(block.id, 'start')"
                  @keydown="onTimeInputKeydown($event, block.id, 'start')"
                  @blur="retimeBlock(block.id, 'start', $event)"
                /><span class="transcript-dash">-</span><input
                  class="transcript-time-input"
                  title="When this caption disappears (HH:MM:SS.mmm). Click to edit."
                  aria-label="End time"
                  :tabindex="controlTabindex(block.id, 'end')"
                  :data-id="block.id"
                  data-col="end"
                  :value="block.end_label"
                  @click.stop
                  @focus="setActiveControl(block.id, 'end')"
                  @keydown="onTimeInputKeydown($event, block.id, 'end')"
                  @blur="retimeBlock(block.id, 'end', $event)"
                /></div><div
                class="transcript-cell-actions"
              ><div
                  class="transcript-action transcript-action-split"
                  role="button"
                  aria-label="Split caption"
                  :tabindex="controlTabindex(block.id, 'split')"
                  :data-id="block.id"
                  data-col="split"
                  @mousedown.prevent.stop
                  @focus="setActiveControl(block.id, 'split')"
                  @keydown="onControlKeydown($event, block.id, 'split')"
                  @click.stop="splitAt(block.id)"
                ><q-icon name="call_split" size="16px" /><q-tooltip>Split</q-tooltip></div><div
                  class="transcript-action transcript-action-merge"
                  role="button"
                  aria-label="Merge with next caption"
                  :tabindex="controlTabindex(block.id, 'merge')"
                  :data-id="block.id"
                  data-col="merge"
                  @focus="setActiveControl(block.id, 'merge')"
                  @keydown="onControlKeydown($event, block.id, 'merge')"
                  @click.stop="mergeWithNext(block.id)"
                ><q-icon name="merge_type" size="16px" /><q-tooltip>Merge with next caption</q-tooltip></div><div
                  class="transcript-action transcript-action-note"
                  role="button"
                  aria-label="Insert music note"
                  :tabindex="controlTabindex(block.id, 'note')"
                  :data-id="block.id"
                  data-col="note"
                  @mousedown.prevent.stop
                  @focus="setActiveControl(block.id, 'note')"
                  @keydown="onControlKeydown($event, block.id, 'note')"
                  @click.stop="insertNote(block.id)"
                ><span class="transcript-note-glyph">♪</span><q-tooltip>Insert music note</q-tooltip></div><div
                  class="transcript-action transcript-action-add"
                  role="button"
                  aria-label="Add caption after"
                  :tabindex="controlTabindex(block.id, 'add')"
                  :data-id="block.id"
                  data-col="add"
                  @focus="setActiveControl(block.id, 'add')"
                  @keydown="onControlKeydown($event, block.id, 'add')"
                  @click.stop="$emit('addblock', { id: block.id })"
                ><q-icon name="add" size="16px" /><q-tooltip>Add caption after</q-tooltip></div><div
                  class="transcript-action transcript-action-delete"
                  role="button"
                  aria-label="Delete caption"
                  :tabindex="controlTabindex(block.id, 'delete')"
                  :data-id="block.id"
                  data-col="delete"
                  @focus="setActiveControl(block.id, 'delete')"
                  @keydown="onControlKeydown($event, block.id, 'delete')"
                  @click.stop="$emit('deleteblock', { id: block.id })"
                ><q-icon name="delete_outline" size="16px" /><q-tooltip>Delete caption</q-tooltip></div></div></div><div
              class="transcript-text"
              :lang="textLanguage || null"
              :data-id="block.id"
            ><span v-for="(run, i) in block.runs" :key="i" :class="runClass(run)" :role="run.hl ? 'mark' : null" :data-review="run.flag ? reviewLabel : null" :data-edit="editLabel" :aria-label="run.flag ? reviewLabel : (run.edit ? editLabel : null)" :data-comment="run.cm" :data-comment-current="isCommentOnShow(run, block) ? '' : null" :aria-description="run.cf ? 'Comment: ' + run.ct : null" :data-pause-after="run.pause ? run.pause.label : null" :data-pause-spoken="run.pause ? run.pause.spoken : null" :data-s="run.s" :data-e="run.e">{{ run.t }}</span><br v-if="!block.runs || block.runs.length === 0"></div></div><div
            v-else
            class="transcript-text"
            :lang="textLanguage || null"
            :data-id="block.id"
          ><span v-for="(run, i) in block.runs" :key="i" :class="runClass(run)" :role="run.hl ? 'mark' : null" :data-review="run.flag ? reviewLabel : null" :data-edit="editLabel" :aria-label="run.flag ? reviewLabel : (run.edit ? editLabel : null)" :data-comment="run.cm" :data-comment-current="isCommentOnShow(run, block) ? '' : null" :aria-description="run.cf ? 'Comment: ' + run.ct : null" :data-pause-after="run.pause ? run.pause.label : null" :data-pause-spoken="run.pause ? run.pause.spoken : null" :data-s="run.s" :data-e="run.e">{{ run.t }}</span><br v-if="!block.runs || block.runs.length === 0"></div></div></template></div>

      <!-- What the keys do and where the caret is, for a screen reader:
           outside the contenteditable, or they would be read as part of the
           text and could be typed into. -->
      <span id="transcript-editor-keys" class="sr-only">{{ keysText() }}</span>
      <span class="sr-only" role="status" aria-live="polite" aria-atomic="true">{{ where }}</span>

      <!-- Outside the contenteditable, or it would become editable content.
           Positioned against this component's own root rather than the
           viewport: the transcription sits in a Quasar scroll area, which sets
           contain: strict, and that quietly makes it the containing block for
           anything position: fixed inside it. Taking the difference between two
           client rects sidesteps the question of which ancestor wins. -->
      <div
        v-if="menu.open"
        class="speaker-menu"
        role="menu"
        aria-label="Speaker"
        :style="{ top: menu.y + 'px', left: menu.x + 'px' }"
        @click.stop
        @keydown="onMenuKeydown($event)"
        @focusout="onMenuFocusOut($event)"
      >
        <div
          class="speaker-menu-add"
          role="menuitem"
          tabindex="0"
          data-menu-item="add"
          @click="$emit('addspeaker', {})"
          @keydown.enter="$emit('addspeaker', {})"
          @keydown.space.prevent="$emit('addspeaker', {})"
        >
          <span>Add new</span>
          <q-icon name="add" size="20px" />
        </div>
        <div
          v-for="name in speakers"
          :key="name"
          class="speaker-menu-row"
          :class="{ 'speaker-menu-row-current': name === menu.speaker }"
          role="menuitem"
          tabindex="0"
          :aria-label="'Assign ' + name"
          :data-menu-item="name === menu.speaker ? 'current' : null"
          @click="assign(name)"
          @keydown.enter="assign(name)"
          @keydown.space.prevent="assign(name)"
        >
          <span class="speaker-menu-name">{{ name }}</span>
          <!-- sym_o_ is Quasar's prefix for Material Symbols Outlined, which
               is where person_edit lives; the plain Material Icons set has no
               such name and would render the ligature text instead. Both fonts
               ship with NiceGUI, so nothing is fetched for this. -->
          <q-icon
            name="sym_o_person_edit"
            size="18px"
            class="speaker-menu-icon"
            role="button"
            tabindex="0"
            :aria-label="'Rename ' + name"
            @click.stop="$emit('renamespeaker', { speaker: name })"
            @keydown.enter.stop="$emit('renamespeaker', { speaker: name })"
            @keydown.space.stop.prevent="$emit('renamespeaker', { speaker: name })"
          ><q-tooltip>Rename speaker</q-tooltip></q-icon>
          <q-icon
            v-if="unused.includes(name)"
            name="delete_outline"
            size="18px"
            class="speaker-menu-icon speaker-menu-remove"
            role="button"
            tabindex="0"
            :aria-label="'Remove ' + name"
            @click.stop="$emit('removespeaker', { speaker: name })"
            @keydown.enter.stop="$emit('removespeaker', { speaker: name })"
            @keydown.space.stop.prevent="$emit('removespeaker', { speaker: name })"
          />
        </div>
      </div>
    </div>
  `,
  props: {
    blocks: { type: Array, default: () => [] },
    // The language the text is written in, as a BCP 47 tag ("sv"), put on
    // each caption's text and nothing else: the speaker names, times and
    // controls around it are the interface's, in English (3.1.2). Empty when
    // the job's language is not known, which leaves the page's own.
    textLanguage: { type: String, default: "" },
    activeId: { type: Number, default: -1 },
    // The caption whose validation issue the panel under the video is
    // showing (utils/validation_panel.py); -1 when none is.
    reviewId: { type: Number, default: -1 },
    // Marked captions whose every issue is of a kind the validation panel
    // hides: drawn with a dashed rule and no tint. A prop of its own, so a
    // change restyles the captions without rebuilding them.
    mutedIds: { type: Array, default: () => [] },
    // The caption, and the comment in it, that the comments card under the
    // video is showing (utils/comments_panel.py); -1 when none is. A comment
    // being written has a caption but no comment yet.
    commentId: { type: Number, default: -1 },
    commentIndex: { type: Number, default: -1 },
    // What the Find card has found (utils/find_panel.py): each match as
    // { id, s, e } -- the caption and where in its text -- and which of them
    // is the current one, or -1. Painted over the words with the browser's
    // highlight registry, so no element is added to the text and nothing
    // about it has to be rebuilt for a search.
    findMarks: { type: Array, default: () => [] },
    findCurrent: { type: Number, default: -1 },
    reviewLabel: { type: String, default: "" },
    editLabel: { type: String, default: "" },
    showEdits: { type: Boolean, default: false },
    highlightWord: { type: Boolean, default: false },
    follow: { type: Boolean, default: false },
    revision: { type: Number, default: 0 },
    speakers: { type: Array, default: () => [] },
    unused: { type: Array, default: () => [] },
    subtitleMode: { type: Boolean, default: false },
    characterLimit: { type: Number, default: 42 },
    maxSubtitleLines: { type: Number, default: 2 },
  },
  // One watch block. Two would silently discard the first: duplicate keys in
  // an object literal keep only the last.
  watch: {
    activeId(id) {
      if (!this.follow) return;
      this.scrollToBlock(id);
    },
    // Tell the server which caption the caret has moved into, so the
    // validation panel can show that caption's issue (WCAG 1.4.1: the red
    // marking alone says nothing to someone who cannot see it). Only when
    // the caret changes caption, never on every keystroke, and only once it
    // has stayed put for a moment -- stepping through the captions with the
    // arrow keys would otherwise ask the panel to redraw, and a screen
    // reader to speak, for every caption passed on the way.
    caretId(id) {
      clearTimeout(this.caretSync);
      if (id === null) {
        // Out of the text: back in it, the block is said again.
        this.saidFor = null;
        return;
      }
      this.caretSync = setTimeout(() => {
        if (this.caretId !== id) return;
        this.$emit("caretblock", { id });
        // And say which block it is, for whoever cannot see the margin:
        // the number and the times, or the speaker (F-65, 1.3.1). Once the
        // caret has come to rest, so stepping through several blocks says
        // only the one it stops in -- and not again if it has just been
        // said, as "First caption." is by the step that found the end.
        if (this.saidFor !== id) this.sayWhere(id);
      }, 300);
    },
    // An update resends every prop, and an array arrives as a new reference
    // each time, so these fire as often as the active word moves; paintFind
    // does nothing when what it would draw has not changed.
    findMarks() {
      this.$nextTick(() => this.paintFind());
    },
    findCurrent() {
      this.$nextTick(() => this.paintFind());
    },
    revision() {
      // Bumped by the server only when the blocks actually change. Watching
      // the blocks themselves fires on every update, because an update
      // resends all props and the array arrives as a new reference -- several
      // times a second while the audio plays.
      //
      // A block that was typed into has its text changed directly in the DOM,
      // not through Vue -- the server does not re-render the block the caret
      // is in while it is still being typed into, see set_text. So Vue's own
      // record of that block's text is still whatever it was at the last
      // render, and stays that way through the edit. If a later render (undo,
      // most of all) sends back exactly that same text, Vue's diff finds
      // nothing to do and leaves the browser's own DOM as it is -- which
      // still holds the typed word, unrelated to what was just sent down. The
      // word looked as if undo had not reached it, because for that block it
      // truly had not: nothing told Vue that the DOM no longer matched what
      // it last rendered. Changing the block's key throws the element away
      // instead of patching it, so the next render always builds it fresh
      // from the props actually sent.
      //
      // Thrown away is the operative word for a dirty block's own element --
      // typed into, then undo pressed while it was still dirty, is the usual
      // way there. But even a block that keeps its own key can lose the
      // specific node the caret was anchored to: undoing a merge, for one,
      // patches the survivor's runs back down to fewer spans than it had a
      // moment ago, and if the caret was in one that no longer exists past
      // the patch, the browser does not so much as leave it at the block's
      // edge. A caret whose node was removed collapses to the very start of
      // the contenteditable, or to an unrelated block adjacent to where the
      // node used to be -- either way it reads as the cursor jumping
      // somewhere it was never asked to go. Read before this render can
      // touch anything, restored once Vue has finished patching, for
      // whichever block held it -- a block whose own content did not
      // change under the caret just gets put back where it already was, so
      // there is no reason to restrict this to only the blocks known to be
      // dirty. Superseded a moment later wherever a render is paired with
      // its own explicit focus() call (add_after, delete, merge): that
      // always reaches the client as a second, later message, and wins.
      const restoring = this.caret();

      this.dirty.forEach((id) => {
        this.stamps[id] = (this.stamps[id] || 0) + 1;
      });
      this.dirty.clear();

      // A fresh render's own block.line_counts is the server's authoritative
      // account, worked out from the caption text it actually holds now --
      // whatever was guessed at locally in the meantime is stale.
      this.liveCounts = {};

      // Rebuilt from scratch below, so whatever span it named is about to
      // stop existing -- effectiveSpan would just fail its identity check
      // either way, this only saves it the trouble. editingWord the same:
      // left stale it still compares unequal to whatever wordAt finds next
      // (a detached node matches nothing), so it costs nothing beyond an
      // unnecessary flush() of an edit that was likely already sent -- but
      // nothing needs that flush to keep pointing at an element that no
      // longer exists either.
      this.newWordBoundary = null;
      this.editingWord = null;
      this.syntheticSpace = null;

      this.$nextTick(() => {
        this.indexWords();

        // The text was rebuilt, so the ranges the matches were painted on are
        // gone with it.
        this.paintFind(true);

        // A fresh render is the server's own account of which words have been
        // changed, worked out by diffing the text properly rather than word by
        // word, so the marks put on here in the meantime are dropped. Left in
        // place they would decorate whatever word now sits where they were put:
        // these spans are keyed by position, so Vue reuses them.
        this.$refs.body
          ?.querySelectorAll("[data-changed]")
          .forEach((el) => el.removeAttribute("data-changed"));

        // The same for a word that was highlighted here because it was typed
        // between two highlighted ones: the server's render says which words
        // are highlighted now.
        this.$refs.body?.querySelectorAll("[data-highlighted]").forEach((el) => {
          el.removeAttribute("data-highlighted");
          el.removeAttribute("role");
        });

        if (restoring) {
          const block = this.$refs.body?.querySelector(
            `.transcript-text[data-id="${restoring.id}"]`
          );
          if (block) {
            // The caret was always at or after whatever just changed --
            // typing leaves it there, and so does clicking undo or redo
            // right after. Carrying the block's own change in length along
            // with it is what keeps the caret at the same word rather than
            // the naive offset overshooting into the next one once undo
            // shrinks the text out from under it (or redo falling short
            // once it grows again): restoring offset 12 unchanged into a
            // block one character shorter lands one character into
            // whatever now sits where the old offset 12 used to be, not
            // the same place in the word the reader was actually at.
            const newLength = this.plainText(block.textContent).length;
            const offset = Math.max(
              0,
              restoring.offset + (newLength - restoring.length)
            );
            this.placeCaretAt(block, offset);
          }
        }
      });
    },
    highlightWord(on) {
      if (on) this.$nextTick(() => this.indexWords());
      else this.clearCurrentWord();
    },
  },
  data() {
    return {
      pending: null,
      // The edit waiting to be sent, kept separately from the caret because
      // by the time it is sent -- on blur, in particular -- the caret may
      // already have moved or gone.
      edit: null,
      // The word span currently being typed into. A keystroke landing in a
      // different word flushes whatever was pending first, so two words
      // edited one after another become two undo steps rather than one --
      // see onInput.
      editingWord: null,
      // Where, within editingWord's own span, the word itself ends and a
      // new one starts forming -- see pastWordBoundary.
      newWordBoundary: null,
      // A space inserted by hand, not typed, to hold a new word apart from
      // the one right after it until the reader types a separator of
      // their own -- see effectiveSpan's headMatch branch.
      syntheticSpace: null,
      // Blocks typed into since the last real render, and how many times
      // each has had to be rebuilt because of it. See the revision watcher.
      dirty: new Set(),
      stamps: {},
      timed: [],
      menu: { open: false, x: 0, y: 0, id: null, speaker: null },
      // The block the caret is in, so the caption being edited can look
      // like it. Purely presentational, and separate from activeId, which
      // is the caption the recording is playing -- the reader is very
      // often editing one caption while listening to another.
      caretId: null,
      // Where the caret last was ({id, offset}), kept after it leaves the
      // editor so a skip link can send the reader back to it.
      lastCaret: null,
      // What the live region last said: where the caret is (sayWhere), and
      // the block it was said for.
      where: "",
      saidFor: null,
      // Roving tabindex over the gutter and cell controls (speaker, the two
      // timings, and -- subtitles only -- the five action icons): exactly
      // one control across the *entire* transcript carries a real tabindex
      // at any moment, everything else is tabindex="-1". That is what keeps
      // the whole editor down to two stops in the native Tab order --
      // its text, then this one control -- rather than one stop per input
      // per caption. Arrow keys move which control this is (see
      // moveControl); Tab from the text jumps straight to it instead of
      // walking through whatever comes before it in a long transcription.
      // Null until the reader first tabs or clicks into a control, at
      // which point controlTabindex() falls back to the first block's own
      // default column so there is always exactly one reachable control.
      activeControl: null,
      // Where in the text to put the caret back when Shift+Tab leaves the
      // controls -- recorded the moment Tab leaves the text, since the
      // caret itself is long gone by the time the controls are done with
      // it. See onKeydown's Tab branch and onControlKeydown's Shift+Tab
      // branch.
      returnCaret: null,
      // A block's own guess at its character-count guideline, from the text
      // as typed rather than what the server last rendered -- keyed by
      // block id, and only ever set for subtitles. See onInput and the
      // revision watcher.
      liveCounts: {},
    };
  },
  mounted() {
    // Following the audio has to happen here rather than on the server: a
    // word lasts a few hundred milliseconds, and a round trip per word would
    // be both late and wasteful.
    this.onTime = () => this.markCurrentWord();
    this.onOutside = (event) => {
      if (!event.target.closest(".speaker-menu")) this.closeMenu();
    };
    this.onEscape = (event) => {
      if (event.key === "Escape") this.closeMenu(true);
    };
    document.addEventListener("pointerdown", this.onOutside, true);
    document.addEventListener("keydown", this.onEscape, true);
    this.attachVideo();
    this.$nextTick(() => this.indexWords());
  },
  beforeUnmount() {
    this.clearFind();
    clearTimeout(this.caretSync);
    this.video?.removeEventListener("timeupdate", this.onTime);
    this.video?.removeEventListener("seeking", this.onTime);
    document.removeEventListener("pointerdown", this.onOutside, true);
    document.removeEventListener("keydown", this.onEscape, true);
  },
  methods: {
    // Paint what the Find card found over the words: every match, and the
    // current one over it (two highlights, drawn in styles.py). The browser's
    // highlight registry is used rather than wrapping the matches in
    // elements: this text is a contenteditable the reader types into, and a
    // search must not change it or take the caret anywhere. Where the
    // registry does not exist the caption's own marking is all there is.
    //
    // `force` repaints even when nothing changed -- after the text was
    // rebuilt, when the ranges point at nodes that are gone.
    paintFind(force = false) {
      if (!window.CSS || !CSS.highlights || typeof Highlight === "undefined") return;

      const signature = JSON.stringify([this.findMarks, this.findCurrent]);
      if (!force && signature === this.findSignature) return;
      this.findSignature = signature;

      this.clearFind();
      if (!this.findMarks.length) return;

      const found = [];
      const current = [];
      const nodesOf = {};

      this.findMarks.forEach((mark, at) => {
        if (!(mark.id in nodesOf)) {
          const block = this.$refs.body?.querySelector(
            `.transcript-text[data-id="${mark.id}"]`
          );
          const nodes = [];
          if (block) {
            const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
            let node;
            let from = 0;
            while ((node = walker.nextNode())) {
              nodes.push({ node, from, to: from + node.data.length });
              from += node.data.length;
            }
          }
          nodesOf[mark.id] = nodes;
        }

        const nodes = nodesOf[mark.id];
        const first = nodes.find((n) => mark.s >= n.from && mark.s < n.to);
        const last = nodes.find((n) => mark.e > n.from && mark.e <= n.to);
        if (!first || !last) return;

        const range = new Range();
        range.setStart(first.node, mark.s - first.from);
        range.setEnd(last.node, mark.e - last.from);
        (at === this.findCurrent ? current : found).push(range);
      });

      if (found.length) CSS.highlights.set("find-match", new Highlight(...found));
      if (current.length) CSS.highlights.set("find-current", new Highlight(...current));
    },

    clearFind() {
      if (!window.CSS || !CSS.highlights) return;
      CSS.highlights.delete("find-match");
      CSS.highlights.delete("find-current");
    },

    // The block a node sits in, walking up from wherever the caret is.
    blockOf(node) {
      let el = node instanceof Element ? node : node?.parentElement;
      while (el && !el.classList?.contains("transcript-text")) {
        el = el.parentElement;
      }
      return el;
    },

    // A block's real text, with the zero-width space insertLineBreak plants
    // at the end of a trailing empty line stripped back out -- that
    // character exists only to give the browser something to hang a caret
    // on there (see insertLineBreak), never part of the caption itself.
    plainText(text) {
      return (text || "").replace(/\u200B/g, "");
    },

    // Offset from the start of a block's text, not of the text node, so a
    // block split across highlight spans still reports one number.
    offsetIn(block, container, offset) {
      const measure = document.createRange();
      measure.selectNodeContents(block);
      measure.setEnd(container, offset);
      return this.plainText(measure.toString()).length;
    },

    caret() {
      const selection = window.getSelection();
      if (!selection || selection.rangeCount === 0) return null;
      const range = selection.getRangeAt(0);
      const block = this.blockOf(range.startContainer);
      if (!block) return null;
      return {
        id: Number(block.dataset.id),
        offset: this.offsetIn(block, range.startContainer, range.startOffset),
        length: this.plainText(block.textContent).length,
        collapsed: range.collapsed,
        block,
      };
    },

    // A selection that reaches across two or more blocks, as the pair of
    // ends the server needs to act on it -- or null for the ordinary case
    // of a selection inside one block, which the browser can be left to.
    //
    // Nothing in a contenteditable stops a reader dragging across the
    // gutters between blocks, and a native edit over such a selection
    // deletes them: the timings, the numbers and the block elements
    // themselves go with the text, and the page is left as wreckage rather
    // than as captions. So every key that would edit over one is
    // intercepted (see onKeydown) and reported as a deleterange instead.
    //
    // getRangeAt reports its ends in document order, which is caption
    // order, however the drag itself went.
    selectionSpan() {
      const selection = window.getSelection();
      if (!selection || selection.rangeCount === 0) return null;

      const range = selection.getRangeAt(0);
      if (range.collapsed) return null;

      const start = this.blockOf(range.startContainer);
      const end = this.blockOf(range.endContainer);

      if (!start || !end || start === end) return null;

      return {
        startId: Number(start.dataset.id),
        startOffset: this.offsetIn(start, range.startContainer, range.startOffset),
        endId: Number(end.dataset.id),
        endOffset: this.offsetIn(end, range.endContainer, range.endOffset),
      };
    },

    // What a cross-block selection actually holds, for the clipboard. Built
    // from the blocks' own text rather than from selection.toString(),
    // which sweeps up the gutters in between -- the numbers, the speaker
    // and the timings are not part of any caption's text.
    spanText(span) {
      const blocks = Array.from(
        this.$refs.body?.querySelectorAll(".transcript-text") ?? []
      );
      const first = blocks.findIndex((block) => Number(block.dataset.id) === span.startId);
      const last = blocks.findIndex((block) => Number(block.dataset.id) === span.endId);

      if (first < 0 || last < 0) return "";

      return blocks
        .slice(first, last + 1)
        .map((block, offset) => {
          const text = this.plainText(block.textContent);
          const from = offset === 0 ? span.startOffset : 0;
          const to = first + offset === last ? span.endOffset : text.length;
          return text.slice(from, to);
        })
        .join("\n");
    },

    // The classes a run is drawn with: which of the two word markings it
    // carries (a word is never both), and whether the reader has highlighted
    // it on top of that. The highlight is a class of its own so it can sit on
    // a flagged or changed word without taking either marking away.
    runClass(run) {
      return [
        run.flag ? "review-word" : run.edit ? "edit-word" : null,
        run.hl ? "highlight-word" : null,
        run.cm !== undefined ? "comment-word" : null,
        run.cl ? "comment-end" : null,
      ];
    },

    // Whether a run is a word of the comment the card under the video is
    // showing. It is an attribute of its own rather than one more class so
    // the tint can sit on top of whatever the word is, and a word of that
    // comment is told apart from the rest of the paragraph.
    isCommentOnShow(run, block) {
      return (
        run.cm !== undefined &&
        block.id === this.commentId &&
        run.cm === this.commentIndex
      );
    },

    // The selection as one range per block it reaches into, each as offsets
    // in that block's own text -- what the server needs to say which words
    // are taken. A selection inside one block is one entry; one that reaches
    // across blocks is the tail of the first, all of those between, and the
    // head of the last. Empty without a selection in the text. A caret with
    // nothing selected is a range of nothing, which the server reads as the
    // word the caret touches.
    highlightSpans() {
      const selection = window.getSelection();
      if (!selection || selection.rangeCount === 0) return [];

      const range = selection.getRangeAt(0);
      const first = this.blockOf(range.startContainer);
      const last = this.blockOf(range.endContainer);

      if (!first || !last) return [];

      const start = this.offsetIn(first, range.startContainer, range.startOffset);
      const end = this.offsetIn(last, range.endContainer, range.endOffset);

      if (first === last) {
        return [{ id: Number(first.dataset.id), start, end }];
      }

      const blocks = Array.from(
        this.$refs.body?.querySelectorAll(".transcript-text") ?? []
      );
      const from = blocks.indexOf(first);
      const to = blocks.indexOf(last);

      if (from < 0 || to < 0) return [];

      return blocks.slice(from, to + 1).map((block, at) => ({
        id: Number(block.dataset.id),
        start: at === 0 ? start : 0,
        end: from + at === to ? end : this.plainText(block.textContent).length,
      }));
    },

    // The toolbar's Highlight button: the same as the key, reading the
    // selection as it is. The button does not take the selection with it --
    // it does not take focus on a mouse press either (see the page) -- so
    // this finds it where the reader left it. Nothing selected sends an empty
    // list, which the server answers with the notice.
    highlightSelection() {
      this.flush();
      this.$emit("togglehighlight", { spans: this.highlightSpans() });
    },

    // The toolbar's Comment button, and the key: ask the server to open the
    // comment on the selected words. The server decides what that means --
    // a new comment, or the one the words already have -- and shows it in the
    // comments panel under the video.
    commentSelection() {
      this.flush();
      this.$emit("opencomment", { spans: this.highlightSpans() });
    },

    // The comment the caret is in, as the block and the comment's number in
    // it -- what the comments panel under the video follows. Nothing for a
    // selection, or a caret in words that have no comment.
    commentAtCaret() {
      const selection = window.getSelection();
      if (!selection || selection.rangeCount === 0 || !selection.isCollapsed) {
        return null;
      }

      const node = selection.anchorNode;
      const element = node && (node.nodeType === 1 ? node : node.parentElement);
      const word = element?.closest?.("[data-comment]");
      const block = element ? this.blockOf(element) : null;

      if (!word || !block) return null;

      return { id: Number(block.dataset.id), cm: Number(word.dataset.comment) };
    },

    // Tell the server when the caret comes into a different comment, so the
    // panel can show it. Said once per comment rather than per key, and again
    // for a click, which also opens the panel if it is shut -- an arrow key
    // that happens to cross a commented word does not.
    reportCommentCaret(clicked = false) {
      const at = this.commentAtCaret();
      const key = at ? `${at.id}:${at.cm}` : null;

      if (key === this.lastCommentKey && !clicked) return;
      this.lastCommentKey = key;

      if (at) this.$emit("caretcomment", { ...at, click: clicked });
    },

    // The text node and offset a block's character offset falls at. An
    // offset past the end gives null, for the caller to treat as "the end".
    pointAt(block, offset) {
      const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
      let remaining = offset;
      let node = walker.nextNode();

      while (node) {
        const length = node.textContent.length;
        if (remaining <= length) return { node, offset: remaining };
        remaining -= length;
        node = walker.nextNode();
      }

      return null;
    },

    // Select a stretch of text again after a block has been rebuilt -- the
    // selection a highlight was applied to does not survive the redraw, and
    // the same key undoes it only while it is still there.
    selectRange(startId, startOffset, endId, endOffset) {
      this.$nextTick(() => {
        const body = this.$refs.body;
        const first = body?.querySelector(`.transcript-text[data-id="${startId}"]`);
        const last = body?.querySelector(`.transcript-text[data-id="${endId}"]`);
        if (!first || !last) return;

        const from = this.pointAt(first, startOffset);
        const to = this.pointAt(last, endOffset);
        if (!from || !to) return;

        const range = document.createRange();
        range.setStart(from.node, from.offset);
        range.setEnd(to.node, to.offset);

        // preventScroll for the reason placeCaretAt gives.
        body.focus({ preventScroll: true });
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        this.caretId = endId;
      });
    },

    // The inverse of caret()'s own offset -- used to put the caret back
    // after a block has been rebuilt from scratch (see the revision
    // watcher), where nothing else remembers where it was. A freshly
    // rendered block is the server's own text with none of plainText's
    // placeholder in it, so this walks the DOM's own text nodes directly
    // rather than stripping anything. An offset past the end (the caption
    // shrank out from under it) collapses to the end instead of failing.
    placeCaretAt(block, offset) {
      const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
      let remaining = offset;
      let node = walker.nextNode();
      let target = null;
      let targetOffset = 0;

      while (node) {
        const length = node.textContent.length;
        if (remaining <= length) {
          target = node;
          targetOffset = remaining;
          break;
        }
        remaining -= length;
        node = walker.nextNode();
      }

      const range = document.createRange();
      if (target) {
        // setStart alone leaves the range collapsed already -- a fresh
        // Range starts out collapsed at the document's own start, and
        // setStart pulls the end boundary along with it rather than
        // leaving a start-after-end range behind.
        range.setStart(target, targetOffset);
      } else {
        range.selectNodeContents(block);
        range.collapse(false);
      }

      // preventScroll: focusing the editor scrolls it into view by itself,
      // which jumped the text to wherever the browser last had focus before
      // the caller's own scroll (centring on the caption) ran -- two
      // scrolls, the first in the wrong place. The caller scrolls, once.
      this.$refs.body?.focus({ preventScroll: true });
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
    },

    // The word the caret is inside, which is the one being typed into.
    wordAt(range) {
      let el = range?.startContainer;
      if (el && !(el instanceof Element)) el = el.parentElement;
      const span = el?.closest?.("span");
      // Only the word spans, not the gutter's speaker or timestamp spans.
      return span && this.blockOf(span) ? span : null;
    },

    // How far into a span the caret sits, in characters -- caret()'s own
    // offset, but scoped to one span instead of the whole block.
    offsetWithinSpan(span, range) {
      const measure = range.cloneRange();
      measure.selectNodeContents(span);
      measure.setEnd(range.startContainer, range.startOffset);

      return measure.toString().length;
    },

    // A space typed right after a word starts a new word; it is not an edit
    // to the word before it. The browser disagrees: a caret sitting at the
    // very end of a word's span -- wherever that word is, mid-caption or the
    // last one, verified against both -- keeps extending that span's own text
    // node instead of starting a new one, because there is nowhere else there
    // for the character to go.
    //
    // Caught by asking two things together: does the span the caret is in now
    // end in whitespace, and does the caret sit at the very end of it. Either
    // one alone is not enough. A span ending in whitespace but with the caret
    // still inside its real content is a genuine edit -- most of all a span
    // holding several whitespace-joined words at once, which is what My edits
    // being off renders instead of one span per word, and where the caret is
    // essentially never at the tail while the reader is editing one of the
    // words in the middle. And a caret at the tail of a span that does not
    // end in whitespace is just the ordinary case of typing at the end of a
    // word, real content and no quirk to catch.
    // A line break typed at a word's tail is the same case and is caught the
    // same way: it starts a new line, it is not an edit to the word before
    // it. It arrives with a complication a space does not have, though --
    // when the break lands at the very end of the caption, insertLineBreak
    // plants a zero-width space after it for the browser to hang a caret on,
    // so the span no longer *ends* in whitespace and the caret is no longer
    // at its last character. That character is not content (plainText strips
    // it everywhere a block's text is read), so it is stripped on both sides
    // of the question here as well; without that, pressing Enter at the end
    // of a caption marked the word before the break as edited.
    spaceAtTail(span, range) {
      if (!span || !range) return false;

      const text = this.plainText(span.textContent);
      if (!/\s$/.test(text)) return false;
      if (!span.contains(range.startContainer)) return false;

      const measure = range.cloneRange();
      measure.selectNodeContents(span);
      measure.setEnd(range.startContainer, range.startOffset);

      return this.plainText(measure.toString()).length === text.length;
    },

    // spaceAtTail alone only catches the instant the space is typed, while
    // the span still ends in whitespace. The very next real character
    // removes that trailing whitespace -- the browser keeps extending the
    // same span for as long as the caret stays at its own tail, same as it
    // did for the space itself -- so on that keystroke spaceAtTail no
    // longer matches, and without remembering where the boundary was, the
    // word before the space reads as edited by a keystroke that was
    // actually starting the next one.
    //
    // Remembered as a span-and-offset pair rather than re-derived, then, and
    // kept only for as long as the caret stays in that same span. wordAt
    // resetting to a genuinely different span, or a real render rebuilding
    // the spans outright, both leave the remembered span no longer
    // matching, which is what retires it without needing to clear it
    // explicitly everywhere.
    //
    // A Backspace that reaches back before the remembered offset -- undoing
    // the space itself, or eating into the new word and then the original
    // one -- means the reader is editing that earlier content now, not
    // extending what came after it, and the boundary stops describing
    // anything real. Forgotten there rather than left standing, or typing
    // forward again later -- appending to the original word for a real
    // reason, nothing to do with the space any more -- would still read as
    // past a boundary that should not apply to it, which is exactly a
    // regression this once caused: a genuine edit stopped marking at all.
    //
    // The other side of that same regression: once real content exists past
    // the boundary, it is a word of its own and has to be markable as one --
    // but marking the span it still physically shares with the original
    // word would mark that word too, right back to the first regression.
    // splitNewWord gives it a span of its own the moment that happens, the
    // one time this needs to reach into the DOM directly rather than only
    // read it -- a plain move of existing nodes into a new wrapper, nothing
    // like the execCommand corruption insertLineBreak hit, and dirty
    // already guarantees whatever shape it leaves behind is thrown away and
    // rebuilt whenever a real render finally reaches this block anyway.
    effectiveSpan(span, range) {
      if (this.newWordBoundary && this.newWordBoundary.span === span) {
        const boundary = this.newWordBoundary.offset;
        const offset = this.offsetWithinSpan(span, range);

        if (offset > boundary) {
          // Still nothing but whitespace past the space -- a second space,
          // typed right after the first -- extends the boundary rather
          // than splitting off a span with nothing in it worth marking.
          if (/^\s*$/.test(span.textContent.slice(boundary, offset))) {
            this.newWordBoundary = { span, offset };
            return null;
          }

          // How much of what sits before the boundary is the separator
          // itself. The zero-width space insertLineBreak plants counts as
          // part of it: it is not content anywhere else either.
          const separatorMatch = /[\s\u200B]+$/.exec(
            span.textContent.slice(0, boundary)
          );
          const separatorLength = separatorMatch ? separatorMatch[0].length : 0;

          // Split twice, not once. The separator itself has to end up
          // outside both words: it sits in the original span only because
          // the browser had nowhere else to put it (see spaceAtTail), and
          // that span is marked, so a single split at the boundary left
          // the highlight running on across the gap between two edited
          // words. The first split moves the separator and the new word
          // out together, the second leaves the separator holding nothing
          // but whitespace -- which markChanged refuses to mark, and which
          // is the same shape review_runs sends down for a separator
          // anyway. Both splits leave the caret at the end of what they
          // moved, which is where it already is.
          const separator = this.splitNewWord(span, boundary - separatorLength);
          const wrapper =
            separator && separatorLength
              ? this.splitNewWord(separator, separatorLength)
              : separator;
          this.newWordBoundary = null;
          // Set here rather than left to onInput's own comparison below:
          // the space keystroke that started this already cleared
          // editingWord (spaceAtTail's own null), so onInput would read
          // this new wrapper as a different word and flush whatever was
          // still pending -- the space's own transient snapshot, not a
          // finished edit in its own right, which split the reader's one
          // continuous "type a word after a space" action into two undo
          // steps, the second one landing on that half-finished text.
          // Setting it here first makes onInput's span !== editingWord
          // already false, so nothing flushes and the pending edit simply
          // keeps being overwritten with fuller text until the real,
          // debounced flush finally sends the finished word.
          this.editingWord = wrapper;
          return wrapper;
        }
        if (offset === boundary) return null;

        this.newWordBoundary = null;
        return span;
      }

      if (this.spaceAtTail(span, range)) {
        // A real separator now exists where the synthetic one was standing
        // in -- see the headMatch branch below -- so it is retired here,
        // the same moment spaceAtTail itself starts tracking this space.
        if (this.syntheticSpace && this.syntheticSpace.previousSibling === span) {
          this.syntheticSpace.remove();
          this.syntheticSpace = null;
        }
        this.newWordBoundary = { span, offset: this.offsetWithinSpan(span, range) };
        return null;
      }

      // The mirror image of spaceAtTail: a separator span -- pure
      // whitespace up to here -- has just gained its first real character,
      // typed at its own tail. A caret sitting between a separator and the
      // word right after it resolves into the separator's own tail, not
      // the word's head, so this is what a new word inserted right before
      // an existing one looks like as it starts. Left alone the new word
      // keeps growing inside the separator's own span, flush against the
      // word after it with nothing keeping them apart -- harmless while
      // the reader keeps typing, since nothing has been sent yet, but the
      // debounced flush 400ms out does not know that: a natural pause
      // mid-word sends the two run together as whatever is on screen at
      // that moment, and undo then makes that permanent.
      //
      // splitNewWord isolates the new word into a span of its own, same as
      // the boundary-crossing branch above, and a synthetic space follows
      // it immediately so every flush from here on stays properly spaced
      // even before the reader has typed a separator of their own.
      const headMatch = /^(\s+)(\S+)$/.exec(span.textContent);
      if (headMatch && this.offsetWithinSpan(span, range) === span.textContent.length) {
        const wrapper = this.splitNewWord(span, headMatch[1].length);
        if (wrapper) {
          // After the new word itself, which is the span's next sibling now
          // rather than its last child -- see splitNewWord.
          const next = wrapper.nextSibling;
          if (next && !/^\s/.test(next.textContent || "")) {
            this.syntheticSpace = document.createTextNode(" ");
            wrapper.parentNode.insertBefore(this.syntheticSpace, next);
          }
          return wrapper;
        }
      }

      return span;
    },

    // The synthetic space above stands in for a separator the reader has not
    // typed yet, and only earns its place while there is a new word in front
    // of it to hold apart from the next one. Backspacing that word away again
    // leaves it separating nothing -- and, left in the DOM, it is read back
    // out as part of the caption and flushed as text the reader never typed
    // (a stray double space, which in subtitleMode also counts against the
    // character guideline). Retired here rather than in spaceAtTail's own
    // branch, which only fires when a real space is typed and so never sees
    // the word being deleted instead.
    //
    // "Separating nothing" is the node right before it holding nothing but
    // whitespace, or being gone outright: the word had a span of its own
    // (splitNewWord), and the browser takes that span away with the last
    // character of it. The node before is the whole question now that the
    // word is a sibling rather than a child -- everything before it inside
    // its parent, which this used to read, is the rest of the caption.
    retireSyntheticSpace() {
      const space = this.syntheticSpace;
      if (!space) return;

      if (!space.parentNode) {
        // Already gone -- a Backspace reaching it, or a render rebuilding
        // the block around it.
        this.syntheticSpace = null;
        return;
      }

      const before = space.previousSibling;

      if (!before || !/\S/.test(before.textContent || "")) {
        space.remove();
        this.syntheticSpace = null;
      }
    },

    // Moves everything from characterOffset onward, within span, into a new
    // sibling span of its own -- left holding the caret, since that is
    // always at its end (see effectiveSpan, the only caller: this only ever
    // runs the instant typing forward crosses the boundary, and only once
    // effectiveSpan has already checked there is something other than more
    // whitespace to move). Marking it is onInput's own job, same as any
    // other span -- effectiveSpan hands this one back just like it would
    // any other. Text.splitText divides the one text node characterOffset
    // falls in; any further nodes after it (rare here, but a span can hold
    // more than one) move across whole.
    splitNewWord(span, characterOffset) {
      const walker = document.createTreeWalker(span, NodeFilter.SHOW_TEXT);
      let remaining = characterOffset;
      let node = walker.nextNode();

      while (node && remaining > node.textContent.length) {
        remaining -= node.textContent.length;
        node = walker.nextNode();
      }
      if (!node) return null;

      const tail = remaining < node.textContent.length ? node.splitText(remaining) : node.nextSibling;
      if (!tail) return null;

      const parent = span.parentNode;
      if (!parent) return null;

      // Beside the span, not inside it. Nested, the new word stayed part of
      // the span it came out of -- fine while that span was an untouched
      // transcript word, but a second new word typed after a first nests
      // inside a span that is itself marked, and the marking paints
      // everything under it: the whole run, separators and all, came out
      // green. Siblings keep one word to a span, which is also the shape
      // review_runs sends down.
      const wrapper = document.createElement("span");
      parent.insertBefore(wrapper, span.nextSibling);

      let moving = tail;
      while (moving) {
        const next = moving.nextSibling;
        wrapper.appendChild(moving);
        moving = next;
      }

      const range = document.createRange();
      range.selectNodeContents(wrapper);
      range.collapse(false);

      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);

      this.highlightNewWord(wrapper);

      return wrapper;
    },

    // A word typed between two highlighted words is highlighted too: the rule
    // carry_highlights follows on the server, which has recorded it by the
    // time the next render comes. That render is the problem -- set_text does
    // not re-render the block being typed into, so until some later render
    // the word stood there plain in the middle of a highlighted passage and
    // only turned yellow after a reload. Done here, in the DOM, for the same
    // reason markChanged is, and it follows the server's rule exactly: only a
    // *new* word (this is called from splitNewWord and nowhere else), and only
    // when the nearest word on each side is highlighted -- a word typed
    // beside a highlight, or between a highlight and anything else, is not.
    //
    // An attribute rather than a class, because Vue owns the class and
    // rewrites it whenever it patches the span; role=mark because that is
    // what a highlighted word is told as. Both go at the next real render.
    highlightNewWord(span) {
      const nearestWord = (step) => {
        for (let node = span[step]; node; node = node[step]) {
          if (node.nodeType === 1 && !/^\s*$/.test(node.textContent)) return node;
        }
        return null;
      };
      const highlighted = (node) =>
        !!node && (node.classList.contains("highlight-word") || node.hasAttribute("data-highlighted"));

      if (highlighted(nearestWord("previousSibling")) && highlighted(nearestWord("nextSibling"))) {
        span.setAttribute("data-highlighted", "");
        span.setAttribute("role", "mark");
      }
    },

    // Text typed straight into a block, belonging to no span at all -- what
    // a caption started by "Add caption after" is: it has no runs, so the
    // template renders a bare <br> and the first character typed becomes a
    // text node child of the block itself. wordAt finds no span there, so
    // nothing was ever marked, and set_text deliberately does not re-render
    // the block being typed into, so the server's own marking of it did not
    // show either until some later render happened to arrive. Wrapping the
    // text in a span of its own gives the marking something to live on, and
    // every keystroke after this one lands inside that span and takes the
    // ordinary path.
    //
    // Reaches into the DOM, like splitNewWord, and safe for the same reason:
    // onInput marks this block dirty, so whatever shape this leaves behind is
    // discarded and rebuilt at the next real render regardless.
    wrapBareText(range) {
      const node = range?.startContainer;
      if (!node || node.nodeType !== Node.TEXT_NODE) return null;

      // Only text sitting directly in the block. Anything inside a span is
      // already something wordAt would have found.
      const block = this.blockOf(node);
      if (!block || node.parentElement !== block) return null;

      const offset = range.startOffset;
      const wrapper = document.createElement("span");

      block.insertBefore(wrapper, node);
      wrapper.appendChild(node);

      const restored = document.createRange();
      restored.setStart(node, Math.min(offset, node.textContent.length));
      restored.collapse(true);

      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(restored);

      return wrapper;
    },

    // Normalised the same way as match_key on the server: neither case nor the
    // punctuation around a word decides whether it is still the word that was
    // transcribed. Both sides have to agree, or a mark would come off as the
    // reader types and be put straight back by the next render.
    //
    // The character class is Python's \w -- letters, numbers, underscore -- so
    // that the two strip the same things. toLowerCase stands in for casefold,
    // which JavaScript has no equivalent of; they differ only on characters
    // that change length when lowercased, such as ß.
    // The word the caret is in has just been typed into, so it is a word the
    // reader has changed. Nothing is compared: an edit is something that
    // happened, not something to be worked out from how the text now differs
    // from what the model transcribed. Working it out that way marked words
    // nobody had touched, wherever a word's timing put it outside the segment
    // it belongs to.
    //
    // Done here rather than waiting for the server, which records the same
    // thing but cannot re-render the block the caret is sitting in without
    // moving it. A render clears these and takes the server's account instead.
    //
    // An attribute rather than a class: Vue owns the class and rewrites it
    // whenever it patches the span.
    //
    // Whitespace has no word in it to have changed, so it never earns the
    // marking even when wordAt does hand back a separator's own span --
    // caret() and effectiveSpan() both work at the DOM's own element
    // boundaries, not word boundaries, so a caret landing in the gap
    // between two words is exactly as valid a position as one inside
    // either of them. Highlighting it would draw a floating green box over
    // a plain space, nothing there for the reader to actually look at.
    markChanged(span) {
      if (span && !/^\s*$/.test(span.textContent)) span.setAttribute("data-changed", "");
    },

    // Text edits are reported on a short delay: the server recomputes the
    // review highlighting from them, and doing that per keystroke would fight
    // the caret.
    onInput() {
      // Before the caret and the text are read below, so a space that has
      // stopped separating anything is gone by the time either is measured
      // and never reaches the flush.
      this.retireSyntheticSpace();

      const at = this.caret();
      if (!at) return;

      const selection = window.getSelection();
      const range = selection?.rangeCount ? selection.getRangeAt(0) : null;
      let span = range ? this.wordAt(range) : null;

      // No span at all under the caret: text typed straight into a block
      // that had none, which is what a caption added by "Add caption after"
      // starts as. Give it one, then treat it like any other span --
      // spaceAtTail and the rest all work off it from here on.
      if (!span && range) span = this.wrapBareText(range);

      span = this.effectiveSpan(span, range);

      this.markChanged(span);

      // A different word than the one already being typed into: whatever was
      // pending belongs to a finished edit, so it is sent now, as its own
      // undo step, before this one starts accumulating. Comparing elements
      // rather than text or position is what makes this safe -- the server
      // does not re-render the block the caret is in while it is still being
      // typed into, so the same word keeps the same span for as long as the
      // reader stays on it, and a real render (see the revision watcher)
      // resets this along with everything else.
      if (span !== this.editingWord) {
        this.flush();
        this.editingWord = span;
      }

      // This block now disagrees with what Vue thinks it rendered. See the
      // revision watcher for why that matters.
      this.dirty.add(at.id);

      const text = this.plainText(at.block.textContent);

      // The character-count guideline in the margin, redrawn from what was
      // just typed rather than waiting for the debounced report below and
      // the server's own answer to it -- that round trip is exactly what
      // set_text avoids taking for the block's own text, for the same
      // reason: it would fight the caret. Vue-reactive rather than a direct
      // DOM write, unlike markChanged above, because these spans live in
      // the gutter, outside the contenteditable -- patching them here
      // cannot disturb the caret the way patching the text ever could.
      if (this.subtitleMode) {
        this.liveCounts = { ...this.liveCounts, [at.id]: this.computeLineCounts(text) };
      }

      clearTimeout(this.pending);
      this.edit = { id: at.id, text };
      this.pending = setTimeout(() => this.flush(), 400);

      this.caretId = at.id;
    },

    // Mirrors caption_line_counts on the Python side exactly -- same
    // guideline, same tooltip wording -- so what is shown while typing
    // matches what the next real render sends down.
    computeLineCounts(text) {
      const lines = (text || "").split("\n");
      const tooManyLines = lines.length > this.maxSubtitleLines;

      return lines.map((line) => {
        const length = line.length;
        // The line's own length, and nothing else: the caption having too
        // many lines is not this line being too long. See
        // caption_line_counts, which this mirrors.
        const exceeded = length > this.characterLimit;

        let tooltip =
          `Guideline: max ${this.characterLimit} characters per line, ` +
          `${this.maxSubtitleLines} lines.`;
        if (exceeded) tooltip += ` This line is ${length} characters.`;
        if (tooManyLines) tooltip += ` ${lines.length} lines in this caption.`;

        return { length, exceeded, tooltip };
      });
    },

    // Which caption the caret is in now. Read from the selection rather
    // than tracked through every edit: the caret moves for reasons nothing
    // here hears about -- an arrow key, a click, a selection dragged with
    // the mouse -- and the answer is cheap to ask for.
    updateCaretBlock() {
      const at = this.caret();
      this.caretId = at ? at.id : null;
      if (at) this.lastCaret = { id: at.id, offset: at.offset };
      this.reportCommentCaret();
    },

    // Leaving the editor sends whatever was pending and takes the editing
    // marking off with it: nothing is being edited once the caret is gone.
    onBlur() {
      this.flush();
      this.caretId = null;
    },

    // Report a waiting edit now, e.g. before the caret is going to leave the
    // block it is in. Kept rather than read back off the caret when sent: by
    // the time this runs -- on blur, in particular -- the caret may already
    // be gone.
    flush() {
      clearTimeout(this.pending);
      this.editingWord = null;

      const edit = this.edit;
      this.edit = null;

      if (edit) this.$emit("blocktext", edit);
    },

    // The key a block is drawn under -- see the revision watcher.
    blockKey(block) {
      return `${block.id}:${this.stamps[block.id] || 0}`;
    },

    // A literal line break at the caret, replacing any selection the way
    // typing a character would. document.execCommand("insertText", ...)
    // looked like the natural fit but does not behave as a plain insertion
    // for "\n" -- it went as far as deleting surrounding content in testing
    // -- so this builds the same result by hand: a real text node, spliced
    // in with the Range API. white-space: pre-wrap is what turns that
    // character into a visible line break; nothing here draws one.
    //
    // A "\n" with nothing after it does not get a line box at all -- the
    // browser only reserves room for a forced break when there is a real
    // character following it, so a break at the very end of a caption drew
    // no second line and the caret had nowhere on it to go. A zero-width
    // space after the "\n" is exactly that character, invisible but real,
    // and only added when the break lands at the true end -- one already
    // followed by real text needs nothing extra, that text already earns
    // its line box. plainText strips it back out wherever a block's text
    // is read for anything other than drawing it, so it never reaches the
    // caption's saved text, a character count, or an offset.
    //
    // Inserting through the DOM this way fires no input event, so onInput's
    // own bookkeeping (marking the block dirty, scheduling the debounced
    // send) is called directly afterward rather than left to fire on its
    // own the way a real keystroke's insertion does.
    insertLineBreak() {
      const selection = window.getSelection();
      if (!selection.rangeCount) return;

      const range = selection.getRangeAt(0);
      const block = this.blockOf(range.startContainer);

      let atEnd = false;
      if (block) {
        const rest = range.cloneRange();
        rest.selectNodeContents(block);
        rest.setStart(range.endContainer, range.endOffset);
        atEnd = this.plainText(rest.toString()).length === 0;
      }

      range.deleteContents();

      const node = document.createTextNode(atEnd ? "\n\u200B" : "\n");
      range.insertNode(node);
      range.setStart(node, 1);
      range.collapse(true);

      selection.removeAllRanges();
      selection.addRange(range);

      this.onInput();
    },

    // Paste, reduced to the plain text it carries.
    //
    // Left alone, a contenteditable inserts the clipboard's *HTML* flavour
    // -- whatever markup the page the reader copied from chose to put
    // there, styling, elements, and event-handler attributes included. An
    // <img onerror=...> in that flavour runs its handler the moment it is
    // inserted, in this origin, with this session: copying a quote from a
    // hostile page and pasting it into a caption is all it takes. The text
    // the caption keeps was never going to be anything but plain
    // (plainText/textContent strip markup before the server sees it), so
    // nothing is lost by never letting the markup in at all.
    //
    // Inserted with the same Range splice insertLineBreak uses, for the
    // same reason: execCommand("insertText") corrupted surrounding content
    // in testing. And like there, a programmatic insertion fires no input
    // event, so onInput is called by hand to mark, count and report the
    // edit exactly as typing it would have. Drop is simply prevented on
    // the editor above -- the same HTML flavour arrives that way, dropping
    // text into a caption is not a gesture this editor means anything by,
    // and a caret position for dropped content is nothing onPaste's own
    // selection-based insert could honour anyway.
    //
    // Newlines survive (white-space: pre-wrap draws them, the same as
    // Shift+Enter's own "\n"); a trailing one gets insertLineBreak's
    // zero-width space so it earns a line box, and plainText strips that
    // back out before the text is read for anything.
    // Cut over a cross-block selection, same hazard as the keys above and
    // the same answer -- with the clipboard filled by hand first, since
    // preventing the default prevents the copy half of the cut too.
    onCut(event) {
      const span = this.selectionSpan();

      if (!span) return;

      event.preventDefault();
      event.clipboardData?.setData("text/plain", this.spanText(span));
      this.flush();
      this.$emit("deleterange", { ...span, text: "" });
    },

    onPaste(event) {
      event.preventDefault();

      const text = event.clipboardData?.getData("text/plain") ?? "";

      const selection = window.getSelection();
      if (!selection.rangeCount) return;

      const range = selection.getRangeAt(0);
      const block = this.blockOf(range.startContainer);
      if (!block) return;

      // A selection reaching into another block cannot be deleted here --
      // the gutters between are not editable text, and taking them out
      // takes the block structure with them. The server owns that, so the
      // whole gesture goes to it as one deleterange carrying the pasted
      // text (see selectionSpan).
      const span = this.selectionSpan();

      if (span) {
        this.flush();
        this.$emit("deleterange", { ...span, text });
        return;
      }

      if (!text) return;

      let atEnd = false;
      const rest = range.cloneRange();
      rest.selectNodeContents(block);
      rest.setStart(range.endContainer, range.endOffset);
      atEnd = this.plainText(rest.toString()).length === 0;

      range.deleteContents();

      const trailingBreak = text.endsWith("\n") && atEnd;
      const node = document.createTextNode(
        trailingBreak ? text + "\u200B" : text
      );
      range.insertNode(node);
      range.setStart(node, node.length);
      range.collapse(true);

      selection.removeAllRanges();
      selection.addRange(range);

      this.onInput();
    },

    // The music note, at the caret. A caption of song or of music playing
    // under the picture is written with one, and it is not a character any
    // keyboard offers.
    //
    // Note the @mousedown.prevent on the icon itself: pressing the mouse
    // down anywhere moves the caret, and by the time the click arrives the
    // reader's own caret is gone -- every note landed at the end of the
    // caption because the fallback below was all that was left. Preventing
    // the default on mousedown leaves the selection exactly where it was.
    //
    // Typed into the caption rather than reported as a structural edit: it
    // is a character like any other once it is in, and the same onInput
    // that follows a keystroke carries it to the server, marks it as the
    // reader's own and redraws the character counts.
    //
    // A caret inside this caption puts one note exactly where it is. A
    // caret elsewhere -- the reader clicked the icon without ever putting
    // it in this caption -- means the note belongs to the caption as a
    // whole rather than to a place in it, and a caption that is all music
    // is written with a note at each end: "♪ Lyrics ♪". An empty caption
    // gets one note rather than a pair with nothing between them.
    insertNote(id) {
      const block = this.$refs.body?.querySelector(
        `.transcript-text[data-id="${id}"]`
      );

      if (!block) return;

      const at = this.caret();

      if (at && at.id === id) {
        this.writeNote(NOTE);
        this.onInput();

        return;
      }

      const text = this.plainText(block.textContent);

      if (!text.trim()) {
        this.placeCaretAt(block, text.length);
        this.writeNote(NOTE);
        this.onInput();

        return;
      }

      // The end first: writing the opening note would move it along by
      // everything just inserted, and the length read here would be stale.
      // Each note is held off the text by a space unless one is already
      // there.
      this.placeCaretAt(block, text.length);
      this.writeNote(`${/\s$/.test(text) ? "" : " "}${NOTE}`);

      this.placeCaretAt(block, 0);
      this.writeNote(`${NOTE}${/^\s/.test(text) ? "" : " "}`);

      this.onInput();
    },

    // Put text in at the caret, leaving the caret after it. Replaces the
    // selection when there is one, the same as typing the character would.
    writeNote(text) {
      const selection = window.getSelection();

      if (!selection.rangeCount) return;

      const range = selection.getRangeAt(0);
      range.deleteContents();

      const node = document.createTextNode(text);
      range.insertNode(node);
      range.setStart(node, node.length);
      range.collapse(true);

      selection.removeAllRanges();
      selection.addRange(range);
    },

    // The split icon in a caption's own action row -- the mouse equivalent
    // of Ctrl/Cmd+Enter, for a reader who has not necessarily got the caret
    // in this particular caption's text right now (clicking the icon does
    // not itself move it there). Splits at the caret when it already is;
    // otherwise the middle of the caption's own text is as reasonable a
    // point as any, and split_caption falls back to exactly that when no
    // cursor position reaches it at all -- this just picks it here instead,
    // since a click always carries a block id and this event needs an
    // offset it can act on.
    splitAt(id) {
      const at = this.caret();

      // No offset at all when the caret is somewhere else: the server halves
      // the caption then, breaking it between two words. Sending the middle
      // of the text as though it were a caret -- which this used to do --
      // made a made-up position indistinguishable from one the reader chose,
      // and a chosen one is honoured to the character, so the break landed
      // inside whatever word the middle happened to fall in.
      const offset = at && at.id === id ? at.offset : null;

      this.flush();
      this.$emit("splitblock", { id, offset });
    },

    // The merge icon in a caption's own action row -- the mouse equivalent
    // of Delete at the end of its text. Always the caption after this one:
    // "after" is already the direction Add works in, and a reader wanting
    // the other direction can open that caption's own menu instead, rather
    // than this row carrying two arrows for what Backspace and Delete
    // already do without needing a direction spelled out.
    mergeWithNext(id) {
      this.flush();
      this.$emit("mergeblock", { id, direction: "next" });
    },

    // A start or end time typed directly into its own input -- no dialog,
    // no slider, in either mode. Marked dirty the same way a text edit
    // does: the reply might leave the value exactly as it was (a mistyped
    // time is refused, not guessed at), and an unchanged prop is a patch
    // Vue's own diff skips, which would leave whatever the reader typed
    // showing in an input that never actually saved it.
    retimeBlock(id, edge, event) {
      // Leaving a timestamp without having changed it is not an edit. Every
      // retime the server accepts takes an undo snapshot, so reporting an
      // unchanged value -- which merely clicking into a timestamp and out of
      // it again did -- put a step on the undo stack that undoes nothing
      // visible, and buried the edit before it one press further down.
      const block = this.blocks.find((candidate) => candidate.id === id);
      const label = block
        ? edge === "start"
          ? block.start_label
          : block.end_label
        : null;

      if (label !== null && event.target.value === label) return;

      this.dirty.add(id);
      this.$emit("retime", { id, edge, value: event.target.value });
    },

    // Typing in a time input must not reach the document's own keydown
    // handling below -- Enter there splits a caption, not this. Enter and
    // Escape here just commit or abandon the edit, the same as leaving the
    // field any other way. Also where a start or end input takes part in
    // the roving tabindex, alongside every other control -- see
    // onControlKeydown, which this otherwise mirrors exactly. Kept as its
    // own method rather than folded into onControlKeydown because a time
    // input's Left/Right and Enter mean something to the field itself
    // first, and only fall through to onControlKeydown once the field is
    // done with them.
    onTimeInputKeydown(event, id, col) {
      event.stopPropagation();

      if (event.key === "Enter" || event.key === "Escape") {
        event.target.blur();
        return;
      }

      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        // The field's own text caret keeps Left/Right until it has nowhere
        // left within the value to go -- only then does the key move which
        // control has focus instead. A collapsed caret already at that
        // edge satisfies this on its own; a selection reaching all the way
        // to it (focusControl leaves a freshly-focused field selected end
        // to end, see its own comment) satisfies both edges at once,
        // which is what lets the very first Left or Right after tabbing
        // or arrowing into a field move straight on to the next control.
        const atStart = event.target.selectionStart === 0;
        const atEnd = event.target.selectionEnd === event.target.value.length;

        if (event.key === "ArrowLeft" && !atStart) return;
        if (event.key === "ArrowRight" && !atEnd) return;
      }

      this.onControlKeydown(event, id, col);
    },

    // Which column a control sits in gets its own list per format --
    // subtitles have the five action icons a transcription does not, and
    // the two share no default first stop either (see defaultColumn).
    // Left/Right in moveControl clamp against whichever list this is
    // rather than wrapping, so overrunning a row's own end leaves the
    // reader at its last control instead of skipping to the next caption's
    // first one -- Up/Down already do that, deliberately, and overloading
    // Left/Right with it too would make the two pairs mean the same thing.
    controlColumns() {
      return this.subtitleMode
        ? ["start", "end", "split", "merge", "note", "add", "delete"]
        : ["speaker", "start", "end"];
    },

    // The control Tab lands on coming out of the text. Confirmed against
    // the two formats' own editing habits rather than assumed: retiming is
    // the rare edit in a transcription, where the timestamps already come
    // from the recording and speaker is the one thing a reader actually
    // reaches for, but a common one in subtitles, where getting a caption's
    // timing right is often the point of the edit.
    defaultColumn() {
      return this.subtitleMode ? "start" : "speaker";
    },

    // The single control the roving tabindex currently sits on, or the
    // first caption's own default column when nothing has set it yet --
    // there is always exactly one, so Shift+Tab from below the editor (the
    // player controls, say) always has a real control to land back on.
    activeControlOrDefault() {
      return this.activeControl || { id: this.blocks[0]?.id, col: this.defaultColumn() };
    },

    // Whether a given control is that one -- "0" for a real Tab stop, "-1"
    // for every other control in the whole transcript. Read by every
    // control's own :tabindex binding.
    controlTabindex(id, col) {
      const active = this.activeControlOrDefault();
      return active.id === id && active.col === col ? "0" : "-1";
    },

    // Point the roving tabindex at a control without necessarily moving
    // the browser's own focus there too -- a control reached by mouse
    // click focuses itself; this just keeps the tabindex bookkeeping in
    // step with it, or the next Tab press would jump back to wherever the
    // keyboard last left it instead of where the reader's mouse just was.
    setActiveControl(id, col) {
      this.activeControl = { id, col };
    },

    // Point the roving tabindex at a control and actually focus it --
    // what Tab out of the text and the arrow keys within the controls
    // both do. Waits a tick for Vue to have applied the new tabindex
    // bindings first; focusing a control still marked tabindex="-1" would
    // work (tabindex only governs sequential Tab navigation, not direct
    // focus()), but leaves the DOM tabindex a step behind the element that
    // actually holds focus until the next unrelated re-render catches it
    // up.
    focusControl(id, col) {
      this.setActiveControl(id, col);
      this.$nextTick(() => {
        const el = this.$refs.body?.querySelector(`[data-id="${id}"][data-col="${col}"]`);
        if (!el) return;

        el.focus();

        // A time input lands fully selected, the same convention a
        // spreadsheet cell reached by keyboard does: ready to be
        // overtyped outright, and it is also what satisfies
        // onTimeInputKeydown's own boundary check on both sides at once,
        // so the very next Left or Right carries straight on to the next
        // control instead of first spending a press collapsing the
        // selection to whichever edge it points toward.
        if (el.tagName === "INPUT") el.select();
      });
    },

    // Left/Right within a caption's own row of controls, Up/Down to the
    // same control one caption up or down -- the two axes of the roving
    // tabindex grid. Both clamp at the edges rather than wrapping: running
    // past the last caption stays on the last caption, the same as running
    // past the last column stays on it, rather than either one looping
    // back around to the opposite end of a transcription that reader may
    // not even remember the start of.
    moveControl(direction) {
      const active = this.activeControlOrDefault();
      const columns = this.controlColumns();
      const ids = this.blocks.map((block) => block.id);
      const colIndex = columns.indexOf(active.col);
      const rowIndex = ids.indexOf(active.id);

      if (colIndex < 0 || rowIndex < 0) return;

      let col = active.col;
      let id = active.id;

      if (direction === "left") col = columns[Math.max(0, colIndex - 1)];
      if (direction === "right") col = columns[Math.min(columns.length - 1, colIndex + 1)];
      if (direction === "up") id = ids[Math.max(0, rowIndex - 1)];
      if (direction === "down") id = ids[Math.min(ids.length - 1, rowIndex + 1)];

      this.focusControl(id, col);
    },

    // Keyboard handling shared by every gutter and cell control once the
    // roving tabindex has put the browser's real focus on one of them --
    // the speaker span and, in subtitles, the five action icons. Time
    // inputs go through onTimeInputKeydown instead, which defers to this
    // for everything past its own field-editing keys.
    onControlKeydown(event, id, col) {
      // Every one of these controls sits inside the contenteditable, so a
      // key left to bubble would also reach onKeydown below -- which reads
      // Tab, the arrows and Enter as text-editing keys in their own right,
      // and did, in testing, re-trigger the very Tab-out-of-the-text
      // branch this control's own Tab handling was trying to move past.
      // onTimeInputKeydown already stops it for the fields; this is the
      // same guard for every other control.
      event.stopPropagation();

      if (event.key === "Tab" && event.shiftKey) {
        // Back to the text, at the exact spot Tab left it from -- see
        // returnCaret's own comment. Falls back to this caption's own
        // start if the reader has since arrowed to a different caption
        // than the one they tabbed out of, where the recorded offset
        // would belong to the wrong block.
        event.preventDefault();
        const back =
          this.returnCaret && this.returnCaret.id === id ? this.returnCaret : { id, offset: 0 };
        this.focusBlock(back.id, back.offset);
        return;
      }

      if (event.key === "ArrowUp" || event.key === "ArrowDown") {
        event.preventDefault();
        this.moveControl(event.key === "ArrowUp" ? "up" : "down");
        return;
      }

      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        this.moveControl(event.key === "ArrowLeft" ? "left" : "right");
        return;
      }

      // Activation, for the controls that are buttons rather than fields --
      // the same as a click, dispatched as a real one so it runs through
      // the one place each control's own click handling already lives
      // (delegated up to onClick for the speaker span, bound directly for
      // an action icon) instead of a second copy of it living here too.
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        event.target.click();
      }
    },

    // Arrow keys move between the speaker menu's own rows and icons the
    // ordinary way already, since each is a real tabindex="0" element in
    // document order and the menu never has more than a handful -- nothing
    // here needs the roving-tabindex treatment the transcript's hundreds
    // of captions do. This only adds Up/Down as a convenience alongside
    // the Tab a reader could already use, moving among the menu's own
    // items rather than escaping it.
    onMenuKeydown(event) {
      if (event.key !== "ArrowUp" && event.key !== "ArrowDown") return;

      const items = Array.from(
        event.currentTarget.querySelectorAll('[role="menuitem"], .speaker-menu-icon')
      );
      const at = items.indexOf(document.activeElement);
      if (at < 0) return;

      event.preventDefault();
      const next =
        event.key === "ArrowDown"
          ? items[Math.min(items.length - 1, at + 1)]
          : items[Math.max(0, at - 1)];
      next?.focus();
    },

    // Tab and Shift+Tab are deliberately left native within the menu --
    // its own items are plain tabindex="0" elements in document order, and
    // stepping off either end of that order is exactly how a reader
    // leaves a short, ordinary list of them. But nothing else was
    // watching for that: closeMenu previously only ran from a pointer
    // click outside, Escape, or picking an item, and tabbing past the
    // menu's own last (or first) control left it open with focus already
    // somewhere else on the page entirely -- reported directly, testing
    // this by keyboard. relatedTarget is the element about to take focus,
    // so a focusout landing on another control inside the menu itself
    // (moving from "Add new" to a speaker row, say) is left alone; only a
    // focusout that leaves the whole menu closes it, and without pulling
    // focus back -- it has already gone where the reader's own Tab sent
    // it, and yanking it back to the speaker label would undo that.
    onMenuFocusOut(event) {
      const next = event.relatedTarget;
      if (next && event.currentTarget.contains(next)) return;
      this.closeMenu();
    },

    onKeydown(event) {
      // Tab out of the text and straight to this caption's own controls,
      // rather than to whichever input a hundred captions down happens to
      // be next in the browser's native tab order -- see activeControl's
      // own comment. Shift+Tab is left alone: going backward out of the
      // text is already exactly one native stop, out of the editor
      // entirely, and there is nothing of this editor's own before it to
      // aim at instead.
      if (event.key === "Tab" && !event.shiftKey) {
        const at = this.caret();
        if (at) {
          event.preventDefault();
          this.returnCaret = { id: at.id, offset: at.offset };
          this.focusControl(at.id, this.defaultColumn());
        }
        return;
      }

      // Undo and redo are the server's alone. It holds the real history --
      // every block, speaker and timing, not just the text of the one being
      // typed into -- and this key reaches it too, through the page's own
      // keyboard handler. Left alone, the browser also treats Ctrl/Cmd+Z and
      // +Y as contenteditable's native undo/redo: it replays a DOM edit of
      // its own, invisible to the server, and that replay fires an input
      // event that onInput reports as a fresh edit -- on whatever word the
      // caret ends up in, which is how a redo left an unrelated word marked.
      // Only preventDefault is needed to stop it; the key itself still
      // reaches the document handler that drives the server's undo.
      const key = event.key.toLowerCase();

      if ((event.ctrlKey || event.metaKey) && (key === "z" || key === "y")) {
        event.preventDefault();
        this.flush();
        return;
      }

      // Anything that would edit over a selection reaching across blocks is
      // the server's, not the browser's: see selectionSpan for what the
      // browser does with the gutters otherwise. flush first, so the text
      // typed into a block before the selection was made reaches the server
      // ahead of the offsets measured against it.
      //
      // A printable key is sent along as the replacement text, the same as
      // the paste is; Backspace, Delete and Enter replace with nothing.
      // Enter does not also split at the seam -- one gesture, one edit, one
      // undo step, and a second Enter there splits as it always does.
      const span = this.selectionSpan();

      if (span) {
        const typed =
          event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey;

        if (typed || ["Backspace", "Delete", "Enter"].includes(event.key)) {
          event.preventDefault();
          this.flush();
          this.$emit("deleterange", { ...span, text: typed ? event.key : "" });
          return;
        }
      }

      // Highlight the selection, or take the highlight off. Ctrl only and by
      // physical key: Cmd+Shift+H is the browser's own Home on a Mac. Ahead
      // of the block-scoped lists because a selection may reach across
      // blocks, which those lists, working from the caret's block alone,
      // cannot see. For transcriptions only, for now: subtitles are saved as
      // plain SRT, which has nowhere to keep a highlight.
      if (
        !this.subtitleMode &&
        event.ctrlKey &&
        event.shiftKey &&
        !event.altKey &&
        !event.metaKey &&
        event.code === "KeyH"
      ) {
        const spans = this.highlightSpans();
        if (spans.length > 0) {
          return this.report(event, "togglehighlight", { spans });
        }
      }

      // Comment on the selection, or open the comment the words already
      // have. Ctrl only and by physical key, for the reasons given for the
      // highlight above. Transcriptions only, for now.
      if (
        !this.subtitleMode &&
        event.ctrlKey &&
        event.shiftKey &&
        !event.altKey &&
        !event.metaKey &&
        event.code === "KeyK"
      ) {
        const spans = this.highlightSpans();
        if (spans.length > 0) {
          return this.report(event, "opencomment", { spans });
        }
      }

      const at = this.caret();
      if (!at) return;

      // Alt (Option) with the up or down arrow: to the previous or next
      // block (stepBlock). Plain Alt only -- Ctrl/Cmd with the arrows moves
      // words across the boundary, below -- and ahead of everything else
      // that reads the arrows. On a Mac, Option with the arrow keys would
      // otherwise move to the start or end of a paragraph of the text.
      if (
        event.altKey &&
        !event.ctrlKey &&
        !event.metaKey &&
        !event.shiftKey &&
        (event.key === "ArrowUp" || event.key === "ArrowDown")
      ) {
        event.preventDefault();
        this.flush();
        this.stepBlock(at.id, event.key === "ArrowUp" ? -1 : 1);
        return;
      }

      // The block-scoped shortcuts: one list per format, in
      // subtitleShortcut and transcriptionShortcut below. They need to know
      // which block the caret is in, which is why they live here rather
      // than in the page's own document-level handler, and they are kept
      // apart so a key can be given to one format without silently giving
      // it to the other.
      //
      // Ahead of the Enter branches below: Ctrl/Cmd+Shift+Enter would
      // otherwise fall through to the split, which only checks for Enter
      // with a modifier and would not notice the Shift.
      if (event.ctrlKey || event.metaKey) {
        const handled = this.subtitleMode
          ? this.subtitleShortcut(event, at)
          : this.transcriptionShortcut(event, at);

        if (handled) return;
      }

      // Shift+Enter is a line break inside this caption. Ahead of the split
      // below, which only asks for Enter and would otherwise swallow it.
      if (event.key === "Enter" && event.shiftKey && !event.ctrlKey && !event.metaKey) {
        event.preventDefault();
        this.insertLineBreak();
        return;
      }

      // Enter starts a new caption (a new block, in a transcription): the
      // text after the caret goes into it, and at the end of a caption
      // there is nothing to move and a new empty one is started instead.
      // Ctrl/Cmd+Enter means the same thing, and is kept -- it was the
      // split key before Enter itself was.
      //
      // Let the server split and re-render, rather than letting the browser
      // guess what element a new line should be.
      if (event.key === "Enter") {
        event.preventDefault();
        this.flush();
        this.$emit("splitblock", { id: at.id, offset: at.offset });
        return;
      }

      // Joining blocks is a structural change too, but only when the caret is
      // against the edge and nothing is selected -- otherwise it is an
      // ordinary character delete.
      if (event.key === "Backspace" && at.collapsed && at.offset === 0) {
        event.preventDefault();
        this.flush();
        this.$emit("mergeblock", { id: at.id, direction: "previous" });
        return;
      }

      if (event.key === "Delete" && at.collapsed && at.offset === at.length) {
        event.preventDefault();
        this.flush();
        this.$emit("mergeblock", { id: at.id, direction: "next" });
      }
    },

    // Ctrl/Cmd with the caret in a caption. The keyboard's half of the
    // caption row's own action icons, and deliberately a list of its own
    // rather than one list shared with a transcription: the two agree today
    // -- a paragraph is split, merged, deleted and trimmed at its edges
    // exactly as a caption is -- but they are separate things to change,
    // and add-after already only means something here, being the half of a
    // caption row a transcription does not have.
    subtitleShortcut(event, at) {
      const key = event.key.toLowerCase();

      // Add a caption after this one. Shift is what separates it from the
      // plain Ctrl/Cmd+Enter split.
      if (event.key === "Enter" && event.shiftKey) {
        return this.report(event, "addblock", { id: at.id });
      }

      // Hand everything up to the caret to the previous caption, or
      // everything from it to the next. Ahead of the plain arrows below,
      // which hand over one word and would otherwise swallow the Shift.
      // The offset goes along because, unlike a word, the amount moved
      // depends on where the caret is; the server works out the rest.
      if (event.shiftKey && event.key === "ArrowUp") {
        return this.report(event, "movetext", {
          id: at.id,
          direction: "previous",
          offset: at.offset,
        });
      }

      if (event.shiftKey && event.key === "ArrowDown") {
        return this.report(event, "movetext", {
          id: at.id,
          direction: "next",
          offset: at.offset,
        });
      }

      // Nudge this caption's start (Ctrl+, / Ctrl+.) or end (Ctrl+Shift+,
      // / Ctrl+Shift+.) a step earlier / later: < and > on a US keyboard,
      // which is what they mean. By physical key, event.code, because
      // Shift turns the character into ; and : on a Swedish one. Ctrl only,
      // never Cmd -- Cmd+, opens the browser's settings on a Mac -- and no
      // Alt, so AltGr cannot be mistaken for it. The caret goes along so
      // it can be put back where it was after the redraw.
      if (
        event.ctrlKey &&
        !event.metaKey &&
        !event.altKey &&
        (event.code === "Comma" || event.code === "Period")
      ) {
        return this.report(event, "nudge", {
          id: at.id,
          edge: event.shiftKey ? "end" : "start",
          direction: event.code === "Comma" ? "earlier" : "later",
          offset: at.offset,
        });
      }

      if (this.playWithContextKey(event)) {
        return this.report(event, "playcontext", { id: at.id });
      }

      // Hand a word across the boundary to the caption either side. The
      // server picks the timings back up from the word data, so this is a
      // report rather than anything worked out here.
      if (event.key === "ArrowUp") {
        return this.report(event, "moveword", { id: at.id, direction: "previous" });
      }

      if (event.key === "ArrowDown") {
        return this.report(event, "moveword", { id: at.id, direction: "next" });
      }

      // Ctrl only for these two, deliberately: Cmd+D and Cmd+M are the
      // browser's own bookmark and minimise on a Mac, and taking them
      // would be taking them from the whole window.
      if (key === "m" && !event.metaKey) {
        return this.report(event, "mergeblock", { id: at.id, direction: "next" });
      }

      if (key === "d" && !event.metaKey) {
        return this.report(event, "deleteblock", { id: at.id });
      }

      return false;
    },

    // Ctrl/Cmd with the caret in a paragraph. The same keys as the subtitle
    // list above, minus add-after: a transcription has no caption row for
    // it to be the other half of. Kept as its own list for the reason given
    // there.
    transcriptionShortcut(event, at) {
      const key = event.key.toLowerCase();

      // Text up to / from the caret, as in the subtitle list.
      if (event.shiftKey && event.key === "ArrowUp") {
        return this.report(event, "movetext", {
          id: at.id,
          direction: "previous",
          offset: at.offset,
        });
      }

      if (event.shiftKey && event.key === "ArrowDown") {
        return this.report(event, "movetext", {
          id: at.id,
          direction: "next",
          offset: at.offset,
        });
      }

      if (this.playWithContextKey(event)) {
        return this.report(event, "playcontext", { id: at.id });
      }

      if (event.key === "ArrowUp") {
        return this.report(event, "moveword", { id: at.id, direction: "previous" });
      }

      if (event.key === "ArrowDown") {
        return this.report(event, "moveword", { id: at.id, direction: "next" });
      }

      // Ctrl only, same reasoning as the subtitle list.
      if (key === "m" && !event.metaKey) {
        return this.report(event, "mergeblock", { id: at.id, direction: "next" });
      }

      if (key === "d" && !event.metaKey) {
        return this.report(event, "deleteblock", { id: at.id });
      }

      return false;
    },

    // Ctrl+Shift+Space: play this block with a few words of speech either
    // side. Ctrl only, never Cmd -- it sits beside Ctrl+Space, play/pause,
    // which is Ctrl only too. Plain Ctrl+Space is the page's own handler's,
    // and is left to it: the Shift is what tells them apart.
    playWithContextKey(event) {
      return (
        event.ctrlKey &&
        event.shiftKey &&
        !event.altKey &&
        !event.metaKey &&
        (event.code === "Space" || event.key === " ")
      );
    },

    // Stop the browser from acting on the key, get whatever is pending to
    // the server before the structure changes under it, then report the
    // change. Returns true, so a key list can hand its own answer straight
    // back with `return this.report(...)`.
    report(event, name, payload) {
      event.preventDefault();
      this.flush();
      this.$emit(name, payload);

      return true;
    },

    assign(name) {
      const id = this.menu.id;
      this.closeMenu(true);
      if (id !== null) this.$emit("assignspeaker", { id, speaker: name });
    },

    openMenu(label) {
      // Not part of the reactive menu object: a plain DOM reference has no
      // business going through Vue's reactivity, and closeMenu only ever
      // needs it back once, to restore focus.
      this.menuInvoker = label;

      const box = label.getBoundingClientRect();
      const root = this.$el.getBoundingClientRect();

      // Estimates, only used to keep the menu on screen. Width follows the
      // min-width in the stylesheet; height is the "Add new" row plus one per
      // speaker.
      const width = 176;
      const height = 44 + this.speakers.length * 38;
      const gap = 8;
      const edge = 8;

      // Beside the label, on its right. If the right hand side has no room,
      // it goes to the left instead rather than off the screen.
      const fitsRight = box.right + gap + width <= window.innerWidth - edge;
      const x = fitsRight ? box.right + gap : box.left - gap - width;

      // Top aligned with the label, lifted only by as much as it would
      // otherwise hang below the bottom of the window.
      const overhang = Math.max(0, box.top + height - (window.innerHeight - edge));

      // Offsets within this component, so the menu sits beside the label
      // whatever the page has done to positioning further up the tree, and
      // stays with it while the transcription scrolls.
      this.menu = {
        open: true,
        x: Math.max(edge, x) - root.left,
        y: Math.max(edge, box.top - overhang) - root.top,
        id: Number(label.dataset.id),
        speaker: label.textContent.trim(),
      };

      // Into the menu, not left behind on the label: a menu that opens
      // without moving focus into it reads, to a screen reader, as though
      // nothing happened. The current speaker's own row when it is in the
      // list -- naming the block's speaker again first is exactly what a
      // reader opening this menu already knows -- and the first item
      // otherwise.
      this.$nextTick(() => {
        const current = this.$el.querySelector('[data-menu-item="current"]');
        const first = this.$el.querySelector('.speaker-menu [role="menuitem"]');
        (current || first)?.focus();
      });
    },

    // restoreFocus puts focus back on whatever label opened the menu --
    // right after an action taken inside it (Escape, or assigning a
    // speaker) finishes with it, so the reader ends up back where they
    // started rather than wherever the removed menu's own DOM node used to
    // be. Left false for a plain click outside the menu: the reader's
    // pointer is already wherever they meant it to be, and pulling focus
    // back to the label would undo that.
    closeMenu(restoreFocus = false) {
      this.menu = { open: false, x: 0, y: 0, id: null, speaker: null };
      if (restoreFocus) this.menuInvoker?.focus();
      this.menuInvoker = null;
    },

    onClick(event) {
      const speaker = event.target.closest(".transcript-speaker");
      if (speaker) {
        this.openMenu(speaker);
        return;
      }

      this.closeMenu();

      const block = this.blockOf(event.target);
      if (!block) return;

      // Where in the block the caret landed, so the recording can be moved to
      // that word rather than to the start of the block. The browser places
      // the caret on mousedown, so it is already correct by the time click
      // runs.
      const id = Number(block.dataset.id);
      const at = this.caret();

      this.caretId = id;
      this.reportCommentCaret(true);

      this.$emit("blockclick", {
        id,
        offset: at && at.id === id ? at.offset : 0,
      });
    },

    // Put the caret in a block, at a character offset that defaults to its
    // very start. Used after a new block is started, so it can be typed
    // into without reaching for the mouse, and after a merge, so the caret
    // lands at the seam between the two texts rather than wherever a
    // removed block leaves the browser's own selection -- see merge() on
    // the Python side. placeCaretAt is what actually walks to the offset;
    // this only waits for the block to exist to hand it to.
    focusBlock(id, offset = 0, center = false) {
      this.$nextTick(() => {
        const block = this.$refs.body?.querySelector(
          `.transcript-text[data-id="${id}"]`
        );
        if (!block) return;

        this.placeCaretAt(block, offset);
        this.caretId = id;

        // A caret placed by script does not bring itself into view. Centred
        // when asked, the way stepping between validation issues shows a
        // caption; otherwise only as far as it takes to be seen.
        const cell = center ? block.closest(".transcript-cell") || block : block;
        this.scrollWithin(
          cell,
          center ? { block: "center", behavior: "smooth" } : { block: "nearest" }
        );
      });
    },

    // ── where the caret is, for a screen reader (F-65) ─────────────────────

    // The word for a block, as the shortcut list and the margin have it.
    blockNoun() {
      return this.subtitleMode ? "caption" : "paragraph";
    },

    // What the text's keys do, said with its name (aria-describedby). The
    // editing keys are in the shortcut list; these are the ones for finding
    // one's way, which is what cannot be seen.
    keysText() {
      const noun = this.blockNoun();
      const control = this.subtitleMode ? "start time" : "speaker";

      return (
        `Alt or Option with the up or down arrow key goes to the previous ` +
        `or next ${noun}. Tab goes to this ${noun}'s ${control}, Shift+Tab ` +
        `back to the text.`
      );
    },

    // A moment as it is said: 0:12.3, or 1:02:03.4 past the hour. The labels
    // are HH:MM:SS.mmm, which is long to listen to: the same form as the
    // Timeline's own value. Counted in whole tenths, so 9.96 s is 0:10.0 and
    // never 0:9.10.
    spokenTime(label) {
      const found = /^(\d+):(\d{2}):(\d{2})[.,](\d{1,3})$/.exec(label || "");
      if (!found) return label || "";

      const seconds =
        Number(found[1]) * 3600 +
        Number(found[2]) * 60 +
        Number(found[3]) +
        Number(`0.${found[4]}`);
      const tenths = Math.round(seconds * 10);
      const hours = Math.floor(tenths / 36000);
      const minutes = Math.floor((tenths % 36000) / 600);
      const rest = tenths % 600;
      const secs = `${String(Math.floor(rest / 10)).padStart(2, "0")}.${rest % 10}`;

      return hours
        ? `${hours}:${String(minutes).padStart(2, "0")}:${secs}`
        : `${minutes}:${secs}`;
    },

    // Where a block is: "Caption 14, 0:12.3 to 0:15.0" -- the number and the
    // times in the margin -- or "Paragraph 3, Anna, 1:02.0" in a
    // transcription, whose margin has the speaker and the start.
    whereText(block) {
      if (!block) return "";

      if (this.subtitleMode) {
        return (
          `Caption ${block.id}, ${this.spokenTime(block.start_label)} ` +
          `to ${this.spokenTime(block.end_label)}`
        );
      }

      return [`Paragraph ${block.id}`, block.speaker, this.spokenTime(block.start_label)]
        .filter(Boolean)
        .join(", ");
    },

    // Say where a block is, through the live region. A live region speaks
    // when its text changes, so the same words again (the caret back in the
    // block it left) are cleared first and put back a tick later.
    sayWhere(id, before = "") {
      const block = this.blocks.find((entry) => entry.id === id);
      const text = before + this.whereText(block);
      if (!block) return;

      this.saidFor = id;

      if (text !== this.where) {
        this.where = text;
        return;
      }

      this.where = "";
      this.$nextTick(() => {
        this.where = text;
      });
    },

    // Alt+Up / Alt+Down: the caret to the start of the previous or next
    // block, without opening or selecting anything -- the text stays one
    // text. The caretId watcher then says where it is, once it has come to
    // rest. At either end nothing moves, and the reader is told so.
    stepBlock(id, step) {
      const index = this.blocks.findIndex((entry) => entry.id === id);
      const to = index < 0 ? null : this.blocks[index + step];

      if (!to) {
        const noun = this.blockNoun();
        this.sayWhere(id, `${step < 0 ? "First" : "Last"} ${noun}. `);
        return;
      }

      this.focusBlock(to.id, 0);
    },

    // Back to where the caret was last -- or, if it has not been in the text
    // yet, the caption being played, or the first one -- and scroll there.
    focusCaret() {
      const body = this.$refs.body;
      if (!body) return;

      const exists = (id) =>
        id !== null &&
        id !== undefined &&
        body.querySelector(`.transcript-text[data-id="${id}"]`);

      if (this.lastCaret && exists(this.lastCaret.id)) {
        this.focusBlock(this.lastCaret.id, this.lastCaret.offset);
        return;
      }

      if (exists(this.activeId)) {
        this.focusBlock(this.activeId, 0);
        return;
      }

      const first = body.querySelector(".transcript-text");
      if (first) this.focusBlock(Number(first.dataset.id), 0);
    },

    // Bring a block into view without moving the caret -- what search and
    // autoscroll use once they have picked a caption, and what the activeId
    // watcher above uses too. Wrapped in nextTick since this can follow a
    // render, e.g. when search has just changed which block is highlighted.
    scrollToBlock(id) {
      this.$nextTick(() => {
        const cell = this.$refs.body?.querySelector(
          `.transcript-cell[data-id="${id}"]`
        );
        if (cell) this.scrollWithin(cell, { block: "center", behavior: "smooth" });
      });
    },

    // Bring an element into view by moving the transcript's own scroller
    // first. Element.scrollIntoView() moves every scrollable ancestor, the
    // window included, and the window can be scrolled: with the Timeline
    // docked along the foot the page is given room for it (about 170 px), so
    // centring a caption slid the whole page up and took the video and its
    // controls out of view.
    //
    // The part of the scroller under the docked Timeline does not count as
    // visible, so a caption is not brought to rest behind it. The transcript
    // ends under the Timeline, though, so its last captions cannot be scrolled
    // clear of it from inside; for those, and only for those, the window moves,
    // by as little as it takes.
    //
    // `block` is "center" or "nearest", as for scrollIntoView.
    scrollWithin(element, { block = "nearest", behavior = "auto" } = {}) {
      const scroller = this.scrollerOf(element);

      if (!scroller) {
        element.scrollIntoView({ block, behavior });
        return;
      }

      const view = scroller.getBoundingClientRect();
      const at = element.getBoundingClientRect();
      // A Timeline that is switched off keeps its element, hidden with
      // v-show: it has no box, and its rectangle is all zeros, which would
      // read as a dock at the very top of the page. No box, no dock.
      const dock = document.querySelector(".speech-timeline-docked");
      const dockTop =
        dock && dock.getClientRects().length ? dock.getBoundingClientRect().top : Infinity;
      const bottom = dockTop > view.top && dockTop < view.bottom ? dockTop : view.bottom;

      let delta = 0;

      if (block === "center") {
        delta = at.top + at.height / 2 - (view.top + (bottom - view.top) / 2);
      } else if (at.top < view.top && at.bottom <= bottom) {
        // Above the top, its foot in view. Aligned the way scrollIntoView's
        // "nearest" does it: by the edge that takes the shorter move, which
        // for a paragraph taller than the scroller is its foot.
        delta = Math.max(at.top - view.top, at.bottom - bottom);
      } else if (at.bottom > bottom && at.top >= view.top) {
        // Its head in view, the foot below.
        delta = Math.min(at.bottom - bottom, at.top - view.top);
      }
      // Inside, or spanning both edges (a long paragraph the caret is in the
      // middle of): left where it is, as "nearest" leaves it.

      // What the scroller can actually do: it stops at its ends.
      const room = scroller.scrollHeight - scroller.clientHeight;
      const target = Math.max(0, Math.min(room, scroller.scrollTop + delta));
      const moved = target - scroller.scrollTop;

      if (Math.abs(moved) >= 1) scroller.scrollTo({ top: target, behavior });

      // Still behind the Timeline once the scroller has done what it can:
      // the window gives way by that much. It is given back as soon as a
      // caption no longer needs it, so going up the transcript again does
      // not leave the page where the last captions put it. What the reader
      // scrolled the window by is not touched: only what was moved here is
      // given back.
      // Something taller than what is left above the Timeline cannot be
      // cleared of it by moving the page, so it does not move it.
      const fits = at.height <= bottom - view.top;
      const hidden = fits ? at.bottom - moved - dockTop : 0;
      const pageRoom =
        document.documentElement.scrollHeight - window.innerHeight - window.scrollY;
      const given = this.pageGiven || 0;
      let shift = 0;

      if (hidden > 0) {
        shift = Math.max(0, Math.min(hidden, pageRoom));
      } else if (given > 0) {
        shift = -Math.min(given, window.scrollY, -hidden);
      }

      if (Math.abs(shift) >= 1) {
        window.scrollBy({ top: shift, behavior });
        this.pageGiven = Math.max(0, given + shift);
      }
    },

    // The nearest ancestor that scrolls by itself: the area the transcript
    // sits in. Not the window, which is never what is meant.
    scrollerOf(element) {
      for (let el = element.parentElement; el && el !== document.body; el = el.parentElement) {
        const overflow = getComputedStyle(el).overflowY;
        if (overflow === "auto" || overflow === "scroll") return el;
      }
      return null;
    },

    attachVideo() {
      this.video = document.querySelector("video");
      if (!this.video) return;
      this.video.addEventListener("timeupdate", this.onTime);
      this.video.addEventListener("seeking", this.onTime);
    },

    // Every word that carries a timing, in playback order, so the word under
    // the playhead can be found by bisection rather than by scanning.
    indexWords() {
      const body = this.$refs.body;
      if (!body) return;
      this.timed = Array.from(body.querySelectorAll("[data-s]"))
        .map((el) => ({ el, s: Number(el.dataset.s), e: Number(el.dataset.e) }))
        .filter((w) => Number.isFinite(w.s) && Number.isFinite(w.e))
        .sort((a, b) => a.s - b.s);
    },

    // Asks the DOM what is marked rather than trusting a remembered element.
    // A re-render can drop that reference while the mark is still on the page,
    // which is how marks were piling up as playback moved on.
    clearCurrentWord() {
      this.$refs.body
        ?.querySelectorAll("[data-current]")
        .forEach((el) => el.removeAttribute("data-current"));
    },

    currentWord() {
      return this.$refs.body?.querySelector("[data-current]") || null;
    },

    markCurrentWord() {
      if (!this.highlightWord || !this.video || this.timed.length === 0) return;

      const t = this.video.currentTime;
      const marked = this.currentWord();

      // Still inside the word already marked: nothing to do, which is the
      // common case between ticks.
      if (marked) {
        const s = Number(marked.dataset.s);
        const e = Number(marked.dataset.e);
        if (t >= s && t < e) return;
      }

      let low = 0;
      let high = this.timed.length - 1;
      let found = null;

      while (low <= high) {
        const mid = (low + high) >> 1;
        const word = this.timed[mid];
        if (t < word.s) high = mid - 1;
        else if (t >= word.e) low = mid + 1;
        else {
          found = word;
          break;
        }
      }

      // The timing belonged to the word that was transcribed here. Once that
      // word has been replaced it describes nothing on screen, so nothing is
      // marked rather than the reader's own word being lit up as if spoken.
      if (found && found.el.hasAttribute("data-changed")) found = null;

      if (found && found.el === marked) return;

      this.clearCurrentWord();

      // Marked with an attribute, not a class: the spans have a bound :class
      // for the review marking, and Vue rewrites that list whenever it
      // patches them, which would take a class added here with it.
      //
      // Silence between words leaves nothing marked, rather than leaving the
      // previous word lit until the next one starts.
      if (found) found.el.setAttribute("data-current", "");
    },
  },
};
