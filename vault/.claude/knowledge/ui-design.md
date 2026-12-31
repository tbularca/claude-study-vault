# UI design: what makes an interface good

For whoever builds, changes or reviews something a person looks at and clicks: a settings page, a window, a web page. Shared by `ui-designer` and `ui-reviewer`; `code/conduct.md` sends the code agents here, and the main session reads it before UI work of its own. Correctness and check commands stay in the language checklist (`javascript.md`, `web.md`). It applies to new and changed UI; existing UI is not redone for it.

Source tags: [T] a decision of the owner's, 2026-12-30 unless dated; [GS] Google developer style guide, UI elements, in `topic_notes/google-style-code-and-api-docs.md`; [Re], [Wi], [GT] as in `figure-design.md`, whose Color and Text sections hold for UI too. A rule without a tag names no source here. Where [T] and another rule differ, [T] wins.

## Styles

The rules here hold everywhere. A style adds values, parts to reuse and pictures to look at: write one file per style and name it in the brief. None is included. A project with a design of its own follows that.

## Before building

- Know who uses it and what for; the same tool can be playful or professional, and its use decides which. [Re pp. 3-7]
- Have an opinion: make the good path short, and put the rarely right one a step further away instead of removing it.
- Compare a few rough directions before polishing one. A layout the owner has not seen is shown to him before it is built; he approves setting names too, since saved values depend on them. [T]
- Inside another app (a plugin), use its own controls, classes and color variables in every theme, no palette of your own to fix one control. On the web: a library for the hard behavior (focus, keyboard, toasts, drawers), with its default radius, gray and font changed; at most one standout moment per page.

## Page layout

- Every setting sits in a box, and every box has a title. [T]
- One page per topic, reached from a first page whose rows say what is inside and how much of it is on ("6 of 6 on"). Two things that do not affect each other get two pages, even when they look alike. [T]
- A page opens with its example; import, export, restore and reset come last; then a footer of links (issue, source, license, version). [T]
- No heading that frightens, such as "Danger zone": the reset is a plain row at the end. [T]
- A row: name, one short line under it, the control at the right. Rows are laid out as the host lays them out.
- A count stands at the end of its row or title, small and faint, without brackets.
- General on the left, details on the right: where you are, then the content, then the properties of what is selected.
- Each bar has one principle that decides what belongs in it; an exception is named, not slipped in.
- At most two levels of "show more". The simple way is complete by itself; each stronger way is optional.
- When a familiar design changes, people can go back to the old one for a while.

## Show the effect

- Every setting with a look has a live example that changes while the control moves. A setting with nothing to see gets none. [T]
- The example is made with the real rendering code and real styles, so it cannot promise what the app does not do. An example that differs from the real thing is a bug. [T]
- It stays in view while its settings scroll, but does not eat the page: full size at the top, then gradually a small version with a layout of its own, not the big one scaled down. It leaves at settings that change nothing in it. [T] On a phone or tablet it scrolls away at full size and switches to the small version once, with a short fade: the page scrolls there without waiting for scripts, so a size set on every frame comes late and jitters. [T, 2026-12-31]
- Nothing under the pointer moves because the example changes size. [T]
- A window that picks something shows a live preview beside the controls. The preview is always whole; only the settings scroll. [T]
- A color is previewed in light and in dark mode at once. [T]

## Controls

- A slider shows its value with the unit, in a reserved width, so the track does not jump when a digit is added. [T] It repaints while dragged and saves on release.
- The row shows the default where it helps ("Default: 750px"). [T]
- A reset arrow exists only while the value differs from its default, one per row and one per box. Never dimmed, never live with nothing to reset; hidden with `visibility: hidden`, which keeps its room, never `opacity: 0`, which the pointer and Tab still reach. [T]
- Several values are a real list (add, suggestions, remove, drag), never a text field with separators. An entry that matches nothing says so. [T]
- A just-clicked item stays where it is until the list is opened again.
- A list row that is not clickable does not change on hover; only its buttons do. Hover styles sit behind `@media (hover: hover)`, or touch replays them.
- The main action is the accent button at the end of the bar, Cancel before it.
- A menu opened by a button is anchored to the button, never to the pointer; only a right-click menu opens at the pointer. A submenu opens at the side of its row, level with it, and the row stays highlighted while it is open. Rows crossed on a diagonal path to the open submenu do not take over: the triangle from the pointer to the submenu's two near corners is safe.

- Which window: a dialog for a task that needs input, an alert dialog to confirm something destructive, a side sheet for details or filters, a popover for a little content on click, a hover card for quick information. Each window has a title.
- Which control: a switch for a setting and a checkbox in a form, radio buttons for one of a few, a toggle group for 2 to 7 choices, a select for a fixed list, a combobox when the list needs a search.
- Heights come from one short scale and a row of controls shares one: in the compact style, 24, 28, 32 (the normal one) and 36 px for buttons, 32 px for a text field.
- Corners come from one base radius: smaller for small parts, larger for cards and windows.

## Selecting and moving

- Dragging moves the selected item, even when another one lies on top: selecting was a decision.
- Outlines and handles hide while the user nudges something with the keyboard; they cover the place being aimed at.
- After a paste or an insert the result is visible. It keeps its position where that fits, checked for each axis, and is centered on the axis where it does not.
- A simple rule is tested at its edges: too big, out of view, nested. Correct to the specification can still look broken.
- Undo covers what is laborious to redo, such as a selection, not only changes to the file. Its history has a limit, since it takes memory.

## Buttons, hover and touch

- A button highlights on press and acts on release. Moving away cancels, with a margin around it for small slips; coming back restores the highlight. `pointercancel` ends the press without acting.
- A tap is told from a drag by distance (8 to 10 px), never by time.
- Targets are at least 24 x 24 px, or have that much room around them; 44 x 44 px for important ones and on touch. An icon and its label are one target.
- An extra control appears when an item is selected, not on every hover, and near the item. It never covers what is selected.
- Between an item and its floating control lies a safe area: while the pointer is inside, the control stays. After the pointer leaves, it waits about 0.5 s before it hides, for a pointer that overshot.
- Every hidden gesture has a visible hint, and every feature reached by search or shortcut also has a visible way in.

## States

- A main button that is blocked for a reason the screen does not show is dimmed (`aria-disabled`), not disabled, and a press says the one thing in the way. `disabled` is only for a button that is busy and says so.
- Empty, one, very many, very long names, missing file, failed action: each has a designed state. Break the UI with such data before calling it done.
- An error in one row never blanks the page.
- After a failure: what is safe, what happened, what to do. A comforting sentence only when its fact is true; a sentence names a button only when that button is there.
- No waiting for something the tool already has.
- Waiting: no sign under 1 s, a spinner up to 10 s, a skeleton where a whole page loads, then progress with a way to stop.
- Progress counts the unit that costs the time (bytes, not files). Without an honest estimate it says "3 of 50".
- Status text follows the real work, never a timer: a text that changes by itself goes on after the work has frozen.

## Working with an AI

- The state of the work shows on the item it concerns. "Needs your answer" is a state of its own, with a way to continue.
- Stop is there during the work and Undo after it. The user can go on elsewhere meanwhile.
- The result is something the user can edit, not a finished picture.

## Risky actions

- The action does one thing. An action that did two is split.
- The question names the item, lists what goes and with how many, and leaves out what would not change. Nothing to reset: say so, do not ask.
- A backup is saved and read back before a reset or an import. [T]
- Undo in the notice replaces the question where nothing depends on the item.
- Red only for an action that destroys something.

## Words

- Sentence case. Instructions start from the task, not from the control. [GS]
- One short sentence under a name; the full explanation behind an info button. [T]
- A limit stands in the visible line, not in the tooltip: "Reading view only." [T]
- `…` on a button means the next step asks for something the label does not say. Not for "sure?", not for a window the label names, never on a dialog's last button.
- Simple words, no jargon, no marketing.
- A notice stays as long as it takes to read: 1.5 s plus 0.3 s a word, between 4 and 10 s; with a button, 10 s.
- An unknown icon explains itself at once; for a familiar control the tooltip waits, and the next tooltip comes without a wait. Better: words beside the icon, then no tooltip is needed. [Re p. 56]

## Color and type

- Few colors, each with one meaning, never the only cue. [Re pp. 17, 31-33; Wi p. 241]
- Derive colors from a few inputs or the theme's variables instead of setting each by hand.
- Light mode gets its own shades, not the dark ones: on a near-white background, colored text has a contrast of at least 5.5 to 1, plain text 7 to 1. [T] One exception: the hint in an empty field is fainter (about 5 to 1), or the field looks filled; its label and its error keep the rule. [T]
- Focus rings are visible, in the host app's color; on the web a 3 px ring at half strength around the control.
- Colors are named by role (background, muted text, destructive), never by value, so dark mode needs no second rule per part.
- Check text at the size it is shown. [Wi pp. 291, 295]

## Motion

- Animate only what explains a change: where something went, what opened from where. A menu grows out of the element that opened it, unless the next rule applies.
- No animation on what the keyboard started or what is used many times a day: a right-click menu, a launcher, a hover highlight. The user knows what will appear, and motion only makes them wait.
- `ease-out` for what enters or leaves, `ease-in-out` for what is on the screen and moves, under 300 ms.
- Animate only `transform` and `opacity`. What the user can take back is a transition, which turns around midway; keyframes do not.
- With motion off, whatever carried information stays, in another form.
- Short: an example reaches its new size with a glide of about 90 ms, on a phone or tablet in one step (Show the effect). No jump, no rest half way. [T]
- With `prefers-reduced-motion` the new state comes at once. [T]

## Keyboard, touch, narrow windows

- Everything works by keyboard: Tab reaches it, Enter confirms, Escape cancels, focus is never lost under a staying example. [T]
- The cursor starts in a text field only when something new needs a name; an edit window takes no focus, and a phone or tablet never does.
- Columns that no longer fit wrap, the preview first. [T]

## Checklist (each page or window, on screenshots)

For an Obsidian plugin, take the pictures as `code/javascript.md` says. A picture that was not taken is reported as untested.

1. Dark and light, at rest and scrolled, a wide and a narrow window. Look at every picture: a difference check missed four faults on 2026-12-30.
2. Every box has a title; the main action stands out; nothing on the page could be erased without loss.
3. Each control changed once: the example follows, nothing jumps, the reset arrow comes and goes.
4. Empty, very long and very many entries; a blocked button says why.
5. Each line of text read aloud: short, true, with its limits visible.
6. Keyboard only, once through. Reduced motion on.
7. Press a button, slide off, release: nothing happens. Reach every floating control on a slanted path and overshoot it once.
8. Beside a page of the host app and beside the pictures of its style it looks like the same family.
