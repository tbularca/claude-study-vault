# JavaScript checklist

Covers `.js` files: Obsidian plugins (`.obsidian/plugins/*/main.js`) and browser scripts. JavaScript inside an HTML page also follows `web.md`.

## Reference

MDN (https://developer.mozilla.org/) for the language and the DOM API; cite the MDN page. For Obsidian's own classes and DOM, the source of truth is the app itself: grep its bundle in `~/.var/app/md.obsidian.Obsidian/config/obsidian/obsidian-<version>.asar` with `grep -a -o -E '.{0,30}NAME.{0,40}'` (ugrep fails on longer context ranges), and cite the version and what was found in a code comment.

## Check

There is no `node` on this machine.

- **Syntax:** `gjs <file>` (GNOME's JS engine) parses the whole file before running it. A `SyntaxError` means broken code. For an Obsidian plugin, `ReferenceError: require is not defined` at the `require("obsidian")` line means the syntax is fine. Compare with a run on the file before the change: the same error at the same statement is the baseline.
- **Logic:** code that touches the DOM or Obsidian runs in a gjs harness in the scratchpad: a prefix file with stubs for `require("obsidian")`, `document` and the objects the code reads, then the real file, then a test file of checks, joined with `cat` into one file and run with `gjs`. Each check prints PASS or FAIL. Run a mutated copy once (one wrong constant) to show the harness catches a bug. A mutant that still prints ALL PASS is a finding: add the check that pins the mutated value, then rerun both the real file and the mutant.
- For every feature that follows internal objects, run the harness once with each internal field deleted, one at a time: no exception escapes, and the listener count is 0 after the feature is turned off.
- A stub of something asynchronous (a render, a file read) changes state the way the real one does, also after the event the code waits for (Obsidian's Reading view can mark its sections unmeasured right after a completed render). The code under test goes idle before the stub completes: completing it early lets a running animation hide a missing redraw.
- A change that moves code between plugin files also gets a smoke run of the whole plugin with stubs (onload, apply, every settings tab, every command, every toggle off and on, onunload): parsing and the function tests miss a name left undefined.
- What a harness cannot show (the look, real Obsidian events, popout windows) is reported as untested, never as passed.

## Critical

- A listener, observer, timer or animation frame that is not removed when its feature turns off or the plugin unloads (`onunload`): it keeps running on a dead view.
- Internal Obsidian or PDF.js fields (`view.viewer.child...`, `_private` methods) used without a guard: an update renames them. Check they exist and do nothing when they are missing. The guard covers the whole chain: the result of an internal call and each field read from it (`_getVisiblePages()?.views ?? []`, `page.view?.div`), not only that the method exists. Code that registers several listeners does the steps that can throw (`observe`, `new X`) before the first `on`/`addEventListener`, so a throw leaves nothing attached.
- User or file text inserted with `innerHTML`: use `textContent` or `createEl`.
- An animation frame, observer, computed style or pixel ratio taken from the global `window` in code that touches a tab: a popout window has its own, so use the element's window (`el.win` in Obsidian) and test a fake second window in the harness.

## Warnings

- Work redone per event that can be done once per frame (`requestAnimationFrame`) or cached.
- `var`, or `let` where `const` would do; `==` instead of `===`.
- Class names guessed instead of read from the app's bundle.
- A `transition: none` class removed in the same frame as a move: the transition takes its duration from the style after the change (CSS Transitions 1, "Starting of transitions"), so the move still animates. Remove it one frame after the last snap.
- An Obsidian handler that reads `view.file` and assumes the view's text belongs to it: `FileView.loadFile` sets `file` before it reads the text, and callers often do not await `openFile` (1.15.1 app.js), so "file-open" can arrive while the old text is still shown.

## Known bad patterns

```js
container.addEventListener("scroll", update);   // BAD: never removed, runs on every scroll event
this.registerDomEvent(container, "scroll", schedule); // GOOD: Obsidian removes it on unload; schedule() runs update() once per frame
```
