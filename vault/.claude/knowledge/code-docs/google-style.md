# Style: Google

Shared by `code-docs-builder` and `code-docs-reviewer`, read when the brief or the overview's `docs_style` names `google`. Professional project docs written to the Google developer documentation style guide: an API reference of member tables, verb-first descriptions and a short sample at the top of each page. The rules below are condensed from the vault notes built from the guide (sources saved in `.surse/web/google-style-*.txt`); each rule names the note section that holds the full text, the reasons and the guide's examples. Read that section whenever a rule here is not enough to decide a case.

## Module page layout

One `<name>-<module>` note per header/source pair, in this order:

1. `# <name> <module>` (sentence case, as every heading).
2. `**In short:**` one paragraph: what the module is for, in terms the type names alone do not give.
3. `Code:` line: the files with their line counts, what they include and what includes them.
4. `## Example`: a code sample of about 5-20 lines that shows the module's main use, `<!-- fragment -->` above it when it has no `main(`. The guide puts the sample at the top of every reference page ([[google-style-code-and-api-docs#What must be documented]]).
5. `## Synopsis`: the public declarations, as one `<!-- fragment -->` C++ block.
6. One `##` per type, in the order of the header. First a paragraph whose first sentence states the type's purpose (rules below), then a table `Member | Description`, one row per public member, constants and nested types included. Constants and type aliases may take their own small table.
7. `## Known issues`: table `Issue | Trigger | Effect | Where | Verified`, each row reproduced against the built code or marked "code reading". Write "None found at commit `<hash>`." when there are none.
8. `## References`: the repo entry and every other source read (APA, `.claude/rules/bibliography.md`).

## Describing the API

From [[google-style-code-and-api-docs#API reference code comments]]:

- **Coverage.** Every class, struct, enum, constant, field and type alias, and every method with each parameter, its return value and how it fails.
- **First sentence of a type.** States the purpose with information that the name and signature do not give. It does not repeat the type name, does not say "this class", and has no period before its real end (write "for example", never "e.g."), because generators cut the summary at the first period.
- **Methods.** Present tense, starting with the verb for what the method does: a boolean getter "Checks whether ...", another getter "Gets the ...", a setter "Sets the ...", an update "Updates the ...", a delete "Deletes the ...", a callback "Called by ...", a factory "Creates a ...". Then why and how to use it, preconditions, failure behaviour and related members.
- **Parameters.** Start with a capital letter and end with a period. A non-boolean starts with "The" or "A". A boolean that makes the code act states both cases ("If true, ... If false, ..."); one that reports a state reads "True if ...; false otherwise." A parameter with a default ends with `Default: <value>.`
- **Return values.** As short as possible: "The ..." for a value, "True if ...; false otherwise." for a boolean. Details go in the type's description.
- **Failure.** Name exactly what the caller sees: the return value, the `errno` it leaves, an exception ("Thrown when ...") or an assert.
- **Constants and fields.** As brief as possible, and name the members that use them.
- **Names.** Every identifier in code font, spelled as in the code, never made plural (`client` objects, not `clients`).

## Language

From [[google-style-foundations#The highlights]] and [[google-style-language]]:

- Second person ("you") for the reader, active voice, present tense. No "we", no future tense for what the code does now ([[google-style-language#Who does what: voice and person]], [[google-style-language#Time: tense, future features and timeless documentation]]).
- Timeless: no "new", "currently" or "soon"; such words go stale, and the changelog holds history.
- Conditions before instructions ("To build the library, run ..."). One idea per sentence, short paragraphs ([[google-style-language#Sentences and paragraphs]]).
- Must, can or might, not should: "should" leaves the reader unsure whether an action is required ([[google-style-language#Claims and recommendations]]).
- No excessive claims: no superlatives such as "best", "simplest", "fastest", "never" or "always", no performance or security statement the reader cannot verify, and "ensure" or "guarantee" only when it truly holds ([[google-style-language#Claims and recommendations]]). No human qualities for software ([[google-style-language#Choosing words: jargon, abbreviations and anthropomorphism]]).
- Spelling and word choice from the word list, [[google-style-word-list]] (for example "data" is a singular mass noun, "data type" is two words). Check a doubtful word there before writing it.

## Formatting

From [[google-style-page-structure]] and [[google-style-punctuation-and-mechanics]]:

- Sentence case for every heading. A task heading starts with a bare verb ("Build the library"), a concept heading is a noun phrase, and no heading starts with an -ing word ([[google-style-page-structure#Headings and titles]]). Vault rule on top: no colon in a heading that gets linked.
- Numbered lists for sequences, bulleted lists for sets, tables only to compare items on the same attributes ([[google-style-page-structure#Lists]], [[google-style-page-structure#Tables]]).
- Link text is short and says what it links to, never "click here" ([[google-style-page-structure#Cross-references and link text]]).
- Serial comma; numbers per [[google-style-punctuation-and-mechanics#Numbers]]; a numeric date is written `YYYY-MM-DD` ([[google-style-punctuation-and-mechanics#Dates and times]]).
- Code font for code-related text: identifiers, file names, paths, commands, values, error names ([[google-style-code-and-api-docs#Code font in running text]]). Placeholders in commands follow [[google-style-code-and-api-docs#Placeholders]].
- Commands and output: input and output in separate blocks, and a separate block for each variant of a command ([[google-style-code-and-api-docs#Documenting command-line syntax]]).
- Figures: the vault embed with a one-line italic caption saying what to look at; the text around a figure carries the same information in words, as the guide asks ([[google-style-page-structure#Images]]).
