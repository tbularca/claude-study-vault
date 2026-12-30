"""UserPromptSubmit hook: when the owner asks for an audit or a review, tells Claude
which checklists to read before it judges anything itself.

Hook: UserPromptSubmit (no matcher)
Blocks: nothing, it only adds context
On failure: allow, a missing reminder must not stop a prompt
Timeout: 5 s
Self-test: .verificare/hooks_selftest.py
Needed because: the main session audited the uncommitted changes without the
  reviewers' checklists until the owner asked whether it had loaded them, then
  asked for this hook

A reviewer agent reads its checklist by its own definition; the main session,
doing the same work, has nothing that sends it there. The reviewers are the
files .claude/agents/*-reviewer.md, found on disk, so a new one is covered
the day it exists. hook_reminders.py cannot do this: its rows need a file
that is about to be written, and an audit only reads.

It answers every prompt that matches, not one per session: a long session is
summarized, and the first reminder goes with the rest. What it cannot see: a
request in other words ("is this any good?"), and whether Claude then reads
the files.

Usage (Claude Code runs it, passing the hook event JSON on stdin):
    hook_review_knowledge.py < userpromptsubmit-event.json
Reads: the event, the names in .claude/agents/. Writes nothing.
Needs: Python 3.8+, standard library only.
"""

import re
import sys

import hook_lib

AGENTS_FOLDER = hook_lib.VAULT / ".claude" / "agents"
REVIEWER_FILES = "*-reviewer.md"
# English, then Romanian: revizuieste, recenzie, critica
REVIEW_WORDS = re.compile(
    r"\b(?:audit|review|critici[sz]|critique|roast|burn\b|revizu|recenz|critica\b)",
    re.IGNORECASE,
)
TEXT = (
    "The prompt names an audit or a review. If you judge the work yourself, "
    "without starting a reviewer agent, then before you judge read in full, "
    "unless read in this session: the definition in .claude/agents/ of each "
    "reviewer that fits what is under review ({reviewers}), and every "
    "knowledge, rule and checklist file it names for those files. Walk its "
    "checks as the agent would; its limits on tools and its report file are "
    "the agent's. In the report, name the files you read. A prompt that only "
    "mentions a review needs none of this."
)


def remind(event):
    prompt = event.get("prompt")
    if not isinstance(prompt, str):
        raise hook_lib.HookError("no prompt in the hook input")
    if not REVIEW_WORDS.search(prompt):
        return
    reviewers = sorted(path.stem for path in AGENTS_FOLDER.glob(REVIEWER_FILES))
    if not reviewers:
        raise hook_lib.HookError(f"no {REVIEWER_FILES} in {AGENTS_FOLDER}")
    hook_lib.add_context(event, TEXT.format(reviewers=", ".join(reviewers)))


if __name__ == "__main__":
    sys.exit(hook_lib.run_hook(remind))
