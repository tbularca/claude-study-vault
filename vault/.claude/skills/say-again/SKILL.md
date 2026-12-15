---
name: say-again
description: Re-pitch the last reply that did not land - a little context first, then the same point in simpler words, without new content. Use when the owner says say again, wait what or nu am inteles, or otherwise signals the last reply was unclear.
---

# Say again (re-pitch the last reply)

Adapted from mattpocock/skills (MIT), `skills/productivity/wait-what/SKILL.md`; license in `.claude/knowledge/config/mattpocock-skills-license.md`. Its name is the radio procedure word SAY AGAIN, "I have not understood your message, please say again" (https://en.wikipedia.org/wiki/Procedure_word, `.surse/web/concept-procedure-word-wikipedia.txt`). Called `wait-what` until 2026-12-15.

The last reply did not land. Say it again, better, not longer. Arguments: $ARGUMENTS (the part that was unclear, if the owner named one; otherwise the whole last reply)

1. **Context first.** One or two sentences on where the conversation stands: what is being done and why the last point matters for it. The owner may have lost the thread, not the point.
2. **Then the point,** in the chat language:
   - **English:** simple technical English. Short sentences, one idea each, built around a verb; common words; active voice; a term is defined in a clause the first time it appears.
   - **Romanian:** plain Romanian, the way a teacher explains out loud (`~/.claude/rules/writing.md`). A concrete example first, the general idea after it.
3. **Same words as the rest of the work.** Name each concept with the term the notes and the config already use for it, never a new synonym. If the last reply used two words for one thing, pick one and say so.
4. **Same content.** No new facts, no new options, no new opinions. If the re-pitch shows the last reply was wrong, say that plainly and correct it.

Shorter than the original. If a figure would make it clearer (`~/.claude/rules/learning.md`), describe it in words in chat or offer to draw it. End with the one question that checks it landed only when the point is a decision the owner has to make.
