# Note writing: sentence-level criteria

Shared by `note-reviewer`, `note-builder`, `researcher`, `book-notes` and `summary`: the reviewer flags a sentence that breaks a criterion in its writing pass, the builder fixes it in its self-check before handing the note over, the researcher holds its own prose to it (its quotes stay verbatim), and the two skills make the same pass on a note the main session writes. Covers every note written from a source, in Romanian and in English. Not essays (`essay-writing.md`) or presentations (`public-speaking.md`).

What a note must say, how it is laid out and how it cites are set elsewhere: the folder rule, `~/.claude/rules/writing.md` (Context for anything new), the vault `CLAUDE.md` (Notes). This file judges only how the sentences read.

Source tags: [T] set by the owner in `~/.claude/rules/writing.md` (or the vault `CLAUDE.md`, Notes, where named); [G] the Google developer documentation style guide, as summarized in [[google-style-foundations]] and [[google-style-language]]. Scope tags: no tag = both languages, [EN] = English notes only, [RO] = Romanian notes only. The Google guide is written for English, so every [G] criterion is [EN].

## Every sentence earns its place

- Content first, every sentence earns its place, lists and bold only where they carry information, no metaphor the source does not use: `writing.md` (Style, Romanian) sets these, and a sentence that breaks one is a finding. [T]
- No placeholder phrases (*please note*, *at this time*), no *simply*, *It's easy* or *quickly* in a procedure, no exclamation marks in general. [G] [EN]

## Clear sentences

- A Romanian sentence carries a single idea on a verb, as `writing.md` ("Romanian") sets it; a sentence made of stacked nouns is a finding. [T] [RO]
- Short sentences: fewer than about 26 words. Shorter sentences and shorter paragraphs, never a longer sentence to save a paragraph. [G] [EN]
- Active voice: the one who acts is the subject. Passive is fine only to stress the object, to hide an actor that does not matter, or when the reader needs no actor. [G] [EN]
- Subject and verb near the start; the condition or goal before the instruction, so a reader can skip an instruction that does not apply. [G] [EN]
- Every pronoun points to one noun; when it could point to two, repeat the noun. [G] [EN]
- Positive form: no double negatives, no exception to an exception ("You can continue without a path", not "A missing path won't prevent you from continuing"). [G] [EN]
- Plain words over formal ones (*use*, not *utilize* or *leverage*; *so*, not *consequently*), one word over a phrase (*many*, not *a number of*), at most two nouns stacked before a noun. [G] [EN]

## Paragraphs

- One topic per paragraph, at the length `writing.md` (One topic per paragraph) sets, the "In short" / "Pe scurt" block included; a longer paragraph, or a run of one-sentence ones, is a finding. [T]
- The key point stands in the paragraph's first sentence, never hidden at the end. [G] [EN]
- Transitions such as *Though* or *This way* make a paragraph less stilted; *However* or *Nonetheless* can make it more stilted. [G] [EN]
- Sentences in a row do not all open with the same words. [G] [EN]

## Words and terms

- One term per concept in the whole note, as the folder's glossary sets it; two words for one concept read as two concepts. [T] (vault `CLAUDE.md`, Notes, Glossaries)
- Jargon the reader has not met is written around, replaced by a plainer term, or explained at first use. [G] [EN]
- Technical terms in a Romanian note: the Romanian word with the English term in parentheses, as `writing.md` ("Romanian") and the vault `CLAUDE.md` (Notes) set it, including their exceptions. [T] [RO]

## Natural language

- Natural Romanian and natural English, never a translation: no calque, idioms in the target language's own expression. The rule and its examples are in `writing.md` ("Romanian" and "Natural language"); a sentence that breaks it is a finding. [T]
- The test for both languages: read the sentence aloud. A sentence that sounds like a translation, or that is awkward or confusing spoken, is rewritten. [T] [G]

## How a finding is written

Quote the sentence, name the criterion it breaks (its heading and line here), and give a rewrite that keeps exactly the sentence's facts: the rewrite changes how it reads, never what it says. This limit is the reviewer's, who has not read the source: whoever writes the note also adds the step or meaning a hard sentence lacks, from the source (`writing.md`, Clear over short). A sentence that breaks a criterion only by taste is not a finding.
