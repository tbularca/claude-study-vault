# Figure design: what makes a figure good

Shared by `figure-builder`, which draws a set's figure list in runs of at most 15 (decision 0053). The main session reads it only when it draws the figures itself (`figures.md`, Who draws a set). How a figure is stored, named, generated and previewed is set by `.claude/rules/figures.md`, including Source first (every label tied to a source place). This file judges only the design. It applies to new and changed figures; existing ones are not redrawn for it.

Source tags, each with its printed page or section: [Tu] Tufte, "The Visual Display of Quantitative Information", 2nd ed.; [Wi] Wilke, "Fundamentals of Data Visualization"; [Re] Read, "Communication Patterns" (all three in `topic_notes/materiale/`, summarized in the `topic_notes/tufte-*`, `topic_notes/wilke-*` and `topic_notes/read-*` notes); [GT] Google Technical Writing Two, Illustrations (`.surse/web/tw2-illustrations.txt`); [GS] Google developer style guide, Images (`.surse/web/google-style-images.txt`); [UML] OMG UML 2.5.1 (`.surse/web/uml-2-5-1.txt`), by clause; [SDM] Intel 64 and IA-32 Architectures Software Developer's Manual, vol. 1, September 2026 (order no. 253665-093; `.surse/web/intel-sdm-vol1.txt`).

## Decide the message first

- Write the caption before drawing, then draw what best represents it. [GT, Write the caption first]
- One paragraph's worth of information per diagram at most, or no more than five bullet points to explain it. A bigger system is shown as the big picture first, then one figure per subsystem. [GT, Constrain the amount of information in a single drawing]
- Know the audience: what they want, what you want them to take away, their technical level and the detail they need. [Re pp. 3-7]
- One level of abstraction per diagram: a figure that mixes, say, a context view with container detail makes no sense to anyone. [Re pp. 7-10]
- The big picture comes first: a context or overview diagram opens the narrative, the detailed levels follow in order. [Re pp. 43-45]
- Never assume the audience can rapidly process a complex visual display. [Wi p. 338]
- Show the data above all else. [Tu p. 92]

## Integrity

- The number shown, as measured on the graphic, is directly proportional to the quantity it represents; measure a distortion with the Lie Factor (effect shown divided by effect in the data, acceptable between 0.95 and 1.05). [Tu pp. 56-57]
- Show data variation, not design variation: no change of scale or design that the eye reads as a change in the data. [Tu p. 61]
- No more information-carrying dimensions than the data has: one-dimensional data is never drawn as areas or volumes. [Tu p. 71]
- Do not quote data out of context. [Tu p. 74]
- Principle of proportional ink: a shaded area that represents a value is proportional to that value. [Wi p. 207]
- Bars on a linear scale start at 0. [Wi p. 209; Re p. 75]
- Small multiples share their axis ranges and scaling. [Wi p. 257, p. 259]
- Logical diagrams keep elements the same size unless the size carries meaning, such as capacity. [Re p. 81]
- Avoid gratuitous 3D, and avoid 3D position scales on a 2D display: the projection cannot be inverted by the eye. [Wi pp. 305-309]

## Ink

- Maximize the data-ink ratio, within reason: erase non-data-ink, erase redundant data-ink. [Tu pp. 96, 100, 105]
- Forgo chartjunk: moiré vibration (hatching, dense patterns), heavy grids, the duck (decoration that takes over). [Tu p. 121]
- Do not erase too far: with too little non-data ink, elements float and the reader loses the context. [Wi pp. 277-281]
- Grid lines, when used, run perpendicular to the key variable, and stay light. [Wi p. 286, p. 290]
- Filled shapes over outlines: solid shapes read as objects and convey amounts directly. [Wi p. 297]
- Mobilize every element to show data, several times over where possible (for example labels that are also data). [Tu p. 139]

## Color

- Color enhances a figure; it never turns it into a visual puzzle. [Wi p. 233]
- A qualitative scale works best with three to five categories. [Wi p. 234]
- Few colors, each with one meaning, and a key; colors without meaning confuse. [Re p. 17]
- Never color alone: add a pattern, a symbol or a label, so the figure survives color-vision deficiency. [Re pp. 31-33; Wi p. 241]
- No rainbow scale for data, no large filled areas of saturated color. [Wi p. 237]
- Use direct labeling instead of colors when you need to tell many items apart. [Wi p. 235]
- Text contrasts with its background; color does not overpower the diagram. [GT, Illustrating is re-illustrating]
- The vault's own colors (gray axes and text, blue, orange, green curves) are set in `figures.md`.

## Text and labels

- Label clearly and in detail on the graphic itself; label important events. [Tu p. 56]
- Every component and relationship gets a label or description. [Re pp. 40-41] Read's minimum of 12 pt is not applied here: use the sizes of the generator's helpers, and enlarge a text that is hard to read in the preview.
- Direct labels over a legend, since a legend always adds mental work; where a legend stays, its order matches the order of the data. [Wi pp. 249-250]
- Check the figure at its real display size: text that looks fine on a large monitor is usually too small. [Wi pp. 291, 295]
- Icons only in addition to labels: remove every icon and the message must still be clear. [Re p. 56]
- No text, code or terminal output as an image: write it as text. [GS, Create and save images]
- Callouts focus the reader's attention better than a long explanation of a picture. [GT, Focus the reader's attention]
- In a table: no vertical lines, no lines between data rows, text left-aligned, numbers right-aligned with the same number of decimals, single characters centered, headers aligned with their data. [Wi pp. 273-274]

## Layout and flow

- Start at the top left, flow top to bottom and left to right; in a sequence diagram, requests go left to right and responses come back right to left. [Re pp. 47-49]
- One direction per arrow, labeled in that direction; a double-headed arrow only when the same process truly runs both ways. [Re p. 51]
- Avoid a relationship spiderweb: orthogonal lines, labels in a standard position, line jumps where lines cross. [Re p. 23]
- Avoid boxes in boxes in boxes; avoid color overload. [Re pp. 17-29]
- A landscape canvas (16:9 or 16:10) for diagrams read on screens. [Re pp. 67-69]
- Panels of a compound figure are aligned; panel labels do not stand out. [Wi pp. 261, 264-265]
- Data graphics are paragraphs about data: integrate them with the text around them. [Tu p. 181]

## Notation

- Do not use UML for UML's sake: for an audience that cannot read it, use a simpler notation (C4, or boxes and lines with a legend). Do not mix structure and behavior in one diagram. [Re pp. 57-61]
- Do not go against the audience's mental models (meanings of colors, shapes, directions); announce any deviation. [Re p. 64]
- When UML is used, draw it as the standard says:
  - Class: a rectangle with the name, attributes and operations compartments in that order; any compartment may be suppressed. Generalization is a line with a hollow triangle at the general class. [UML 9.2.4]
  - Association: an open arrowhead marks a navigable end. [UML 11.5.4]
  - State machine: a state is a rectangle with rounded corners; the initial pseudostate a small solid filled circle; a final state a circle around a small solid filled circle; a choice a diamond. [UML 14.2.4]
  - Activity: edges are lines with open arrowheads; an initial node a solid circle; an activity final a solid circle within a hollow circle; fork and join a line segment; decision and merge a diamond. [UML 15.2.4, 15.3.4]
  - Sequence: a lifeline is a rectangle head above a vertical line, which may be dashed. A synchronous message has a filled arrowhead, an asynchronous one an open arrowhead, a reply a dashed line. [UML 17.3.4, 17.4.4]

## Memory and registers

- A register, or memory drawn as one 8-byte slot per row: higher addresses at the top, the highest bit at the left and bit 0 at the right. A slot that holds two `int`s is two cells with a small gap, and the one at the higher address is at the left: `v[9]`, `v[8]`; a slot with one 8-byte value is one cell. Intel draws memory this way: "Bit positions are numbered from right to left". [SDM 1.3.1] One ruler above the column, in the look of the byte ruler below: a line with ticks, bit 63 at the left to bit 0 at the right, split between 32 and 31 where the cells are (helper `_slot_ruler`).
- Bytes drawn one by one in the order of their addresses, as gdb's `x/8xb` prints them: the lowest address at the left, and a short line in the figure that says so.
- Always one ruler over a grid of single bytes, above it and never inside the cells, as in `mem-oob-stack-bytes.svg` (the reference; helper `_byte_scale`): one gray line with a tick at every byte border, the ticks standing on the line and not going below it, with the numbers of the two outer bits of each byte just inside its ticks, 31 to 24, 23 to 16, 15 to 8, 7 to 0, as in Intel's Figure 1-1 [SDM 1.3.1]; where a byte is too narrow for two numbers, only 63, 32, 31 and 0. A number names a bit, never a border, so there is no 32 at the end of 32 bits and no 64. It splits where the grid has its gap. The numbers are the bits of the row read as one value, from the lowest address: 0 to 63 in little-endian, 63 to 0 in big-endian. A row of several 8-byte values restarts the ruler at each value; a message header drawn in one row restarts it every 32 bits, like the rows of its header grid. The 32-bit grid of a header's fields has the same ruler, 31 to 0. A row that is only text has no ruler. Where the byte order changes from one row to the next, each change gets its own ruler. A vertical column of bytes has it beside the cells, on the address side (`_byte_scale_column`). No second ruler line, no numbers inside the cells, no byte offsets or byte positions beside it, except in `endian-two-directions.svg`, whose arrow text needs `+0` to `+7`. Every ruler, of bytes and of slots, stays in the background: 75% of the strength of the other gray text, its line 1 px.
- Every value has its own cell or, drawn byte by byte, its own outlined group; two values never share one, and highlighted cells of different values never touch.
- Look, colors and helpers: `.claude/memory/byte-diagram-style.md`.

## Checklist (each preview)

1. The caption states the takeaway, and the figure shows exactly that, nothing the caption does not need.
2. One level of abstraction; no more than one paragraph's worth of content; split it otherwise.
3. Every label and arrow traces to its source place (`figures.md`, Source first).
4. Sizes, lengths and areas are proportional to the numbers; bars start at 0; shared axes across panels; no 3D.
5. No ink that carries nothing: no box, grid, shading or decoration that could be erased without loss.
6. Colors are few and meaningful, never the only cue, readable on light and dark themes.
7. Labels sit on the data where possible; every element is labeled; text is legible at the size the note shows it.
8. Arrows point one way and are labeled; the flow starts top left; lines do not tangle.
9. Notation follows UML where UML is used, or a legend explains it; bits and addresses run as "Memory and registers" says.
