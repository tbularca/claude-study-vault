# JavaScript checklist

Covers `.js` files: Obsidian plugins (`.obsidian/plugins/*/main.js`) and browser scripts. JavaScript inside an HTML page also follows `web.md`.

## Reference

MDN (https://developer.mozilla.org/) for the language and the DOM API; cite the MDN page. For Obsidian's own classes and DOM, the source of truth is the app itself: grep its bundle in `~/.var/app/md.obsidian.Obsidian/config/obsidian/obsidian-<version>.asar` with `grep -a -o -E '.{0,30}NAME.{0,40}'` (ugrep fails on longer context ranges), and cite the version and what was found in a code comment. Several `.asar` files on disk: take the running version (`flatpak run md.obsidian.Obsidian version`), not the newest. How a settings page or a window should look and behave: `.claude/knowledge/ui-design.md`.

## Check

There is no `node` on this machine.

- **Syntax:** `gjs <file>` (GNOME's JS engine) parses the whole file before running it. A `SyntaxError` means broken code. For an Obsidian plugin, `ReferenceError: require is not defined` at the `require("obsidian")` line means the syntax is fine. Compare with a run on the file before the change: the same error at the same statement is the baseline.
- **Logic:** code that touches the DOM or Obsidian runs in a gjs harness in the scratchpad: a prefix file with stubs for `require("obsidian")`, `document` and the objects the code reads, then the real file, then a test file of checks, joined with `cat` into one file and run with `gjs`. Each check prints PASS or FAIL. Run a mutated copy once (one wrong constant) to show the harness catches a bug. A mutant that still prints ALL PASS is a finding: add the check that pins the mutated value, then rerun both the real file and the mutant.
- For every feature that follows internal objects, run the harness once with each internal field deleted, one at a time: no exception escapes, and the listener count is 0 after the feature is turned off.
- A stub of something asynchronous (a render, a file read) changes state the way the real one does, also after the event the code waits for (Obsidian's Reading view can mark its sections unmeasured right after a completed render). The code under test goes idle before the stub completes: completing it early lets a running animation hide a missing redraw.
- A change that moves code between plugin files also gets a smoke run of the whole plugin with stubs (onload, apply, every settings tab, every command, every toggle off and on, onunload): parsing and the function tests miss a name left undefined.
- A change to one of our Obsidian plugins updates the text of its `README.md` in the same task, by hand; `plugin_export.py` stops when only the code changed. Its pictures and GIFs stay as they are until the owner asks: the report names the ones that no longer match. Work taken from others gets its line, with its license, in the plugin's `CREDITS.md`. `python3 .export/plugin_readme.py` checks the READMEs, `--page FILE` shows them as a page.
- A scanner that guesses what code means (a function header, a declaration) is tested with each ambiguous form (`a * b`, `a & b`, `a < b`) in every place a bracket can stand: a call, an initialiser list, a `for` header, outside any function.
- **Look and real events in Obsidian** (screenshots, controls pressed, popout windows): in a second, headless Obsidian with its own data folder and a test vault, never in the owner's app, whose saved settings a pressed control changes. How to start and drive it: `.claude/memory/obsidian-cli.md` (headless test instance); existing code: `TestObsidian` in `.export/plugin_pictures.py`. What was not seen there is reported as untested, never as passed.
- `.markdown-preview-view` looked up from a note's view in a test: an embed in the hidden editor view has that class too and comes first, so two versions can compare as equal on an empty element. Use `.markdown-reading-view > .markdown-preview-view` (1.16.2).
- `dev:screenshot` taken as proof of how a settings page looks: it captures only the main window, and Settings opens in a window of its own (1.16.2). Capture that window itself: `require("@electron/remote").BrowserWindow.getAllWindows()`, the one whose `getTitle()` starts with "Settings", then `webContents.capturePage()`. Wait 1 s after a click first: a toggle's thumb slides to its new place, so an early capture shows the old state.
- An animation checked with one reading after a fixed wait: a headless Chrome may not have drawn a frame yet, so a working glide reads as standing still. Record the position on every `requestAnimationFrame` in the page and check the series.

## Critical

- A listener, observer, timer or animation frame that is not removed when its feature turns off or the plugin unloads (`onunload`): it keeps running on a dead view.
- Internal Obsidian or PDF.js fields (`view.viewer.child...`, `_private` methods) used without a guard: an update renames them. Check they exist and do nothing when they are missing. The guard covers the whole chain: the result of an internal call and each field read from it (`_getVisiblePages()?.views ?? []`, `page.view?.div`), not only that the method exists. Code that registers several listeners does the steps that can throw (`observe`, `new X`) before the first `on`/`addEventListener`, so a throw leaves nothing attached.
- User or file text inserted with `innerHTML`: use `textContent` or `createEl`.
- An animation frame, observer, computed style or pixel ratio taken from the global `window` in code that touches a tab: a popout window has its own, so use the element's window (`el.win` in Obsidian) and test a fake second window in the harness.
- Text from settings or an import that goes into CSS: escape backslashes, quotes and line breaks in strings, limit numbers to their slider's range, and check a color against a list of allowed characters. `CSS.supports` accepts nearly anything that contains `var()`.
- Code that runs after an `await` in a save checks that the plugin is still loaded before it applies anything.

## Warnings

### Any script

- Work redone per event that can be done once per frame (`requestAnimationFrame`) or cached.
- `var`, or `let` where `const` would do; `==` instead of `===`.
- A `transition: none` class removed in the same frame as a move: the transition takes its duration from the style after the change (CSS Transitions 1, "Starting of transitions"), so the move still animates. Remove it one frame after the last snap.
- A page size (`scrollHeight`, `scrollTop`) read while a temporary margin or height is set: the decision made from it is wrong, and no ResizeObserver corrects it when the element ends at its old size. Set the final style first, then measure. Test it with a resize that brings no scroll event.
- A button whose press changes what it or its neighbour does (Send turns into Stop, a list closes up): the second press of a double click, or a held Enter, lands on the new meaning. Test both.

### Obsidian

- Class names guessed instead of read from the app's bundle.
- An Obsidian handler that reads `view.file` and assumes the view's text belongs to it: `FileView.loadFile` sets `file` before it reads the text, and callers often do not await `openFile` (1.15.1 app.js), so "file-open" can arrive while the old text is still shown.
- A heading in a sample on a settings page left to the app's styles: under `.vertical-tab-content`, app.css hides `h1` and restyles `h2` to `h4` (1.16.2). Set the look of a sample's headings on the elements themselves.
- A size or computed style read in the `render` of a settings page: it runs before the page is in the window (1.16.2). Read them in a microtask started there (`Promise.resolve().then(...)`).
- `setTooltip` with `delay: 0`: it writes the delay only when it is not 0, so an earlier `data-tooltip-delay` stays (1.16.2 app.js). A delay setting starts above 0.
- A ribbon button removed only with `el.remove()`: the ribbon keeps it in `items` and puts it back at its next `onChange` (1.16.2 app.js). Also call `workspace.leftRibbon.removeRibbonAction?.("<plugin id>:<title>")`.
- The other theme mode shown inside a page with a `<div class="theme-light">`: app.css sets most variables on `body` (`--text-normal`, `--background-primary`; 1.16.2), so the `div` keeps the page's own text and background colours. Use a nested `<body class="theme-light">` element, which those rules match.
- `getViewType()` of an Obsidian view that reads a field: the constructor of `View` calls it before the fields of the subclass exist (1.16.2). Return a constant.
- An Obsidian `Menu` taller than the window: the app cuts it, and only the arrow keys reach the rest (1.16.2 app.css, `.menu-scroll`). Set `overflowY = "auto"` on its `scrollEl`, which is internal, so guard it.
- A setting moved to another plugin whose default for it differs, when the value is carried over from the old `data.json`: a key on its default can be missing there. Write the old plugin's default out in that case, or the setting silently takes the new one.

### Chrome

- A drag handle that moves with the pointer, without `preventDefault()` on its `mousedown`: Chrome looks again at the place of the press, finds the link that is there now and starts its own drag, which sends `pointercancel` (Chrome 159). Test a drag in both directions, over links.
- `aria-expanded` on a button with `popovertarget`: Chrome tells a screen reader the state of the popover instead (159). Check with `Accessibility.getPartialAXTree`, not by reading the attribute.
- `h` read from a pale color in `oklch(from ...)`: under a chroma of about 0.02 Chrome gives `none`, which counts as red, so cream turns pink (Chrome 159). Compute in `oklab(from ... l a b)`, and compare the result with the color that went in.
- A window that fades out with `transition: display allow-discrete`, its layout properties set only under `[open]`: they drop at once, so it jumps while it fades (Chrome 159). Set them on the element itself, and take one picture during the closing.
- `focus()` on a `contenteditable` element, then a saved cursor restored only when the selection is outside: Chrome puts the cursor at the start before `focusin` runs, so it already is inside (Chrome 159). Restore it without that check.
- `document.activeElement.matches("select")` as a test for an open select: with `appearance: base-select` Chrome puts the focus on its `option` (159). Use `closest("select")`.

## Known bad patterns

```js
container.addEventListener("scroll", update);   // BAD: never removed, runs on every scroll event
this.registerDomEvent(container, "scroll", schedule); // GOOD: Obsidian removes it on unload; schedule() runs update() once per frame
```
