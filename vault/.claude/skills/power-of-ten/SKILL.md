---
name: power-of-ten
description: Check code in any language against the Power of Ten, Gerard J. Holzmann's rules for safety-critical code, with a detailed report in chat. Use when the owner says power of ten.
---

# Power of Ten

Credits: the ten rules are Gerard J. Holzmann's (NASA/JPL), from *The Power of Ten – Rules for Developing Safety Critical Code*. The idea of reading them for languages other than C comes from Stanley Ulili's article *NASA's Power of Ten: Coding Rules That Make Software Easier to Check* (Better Stack, https://betterstack.com/community/guides/scaling-nodejs/nasa-power-of-ten-coding-rules/). The wording and the examples here are our own.

Ten strict rules for code that must not fail, applied to the code the owner names, in whatever language it is. Each rule exists because of one kind of failure, and that failure is what the skill looks for; C code is also held to a stricter version. The skill reads and reports; it changes no file. A general review (security, idiom, style) is `code-reviewer`'s job.

Arguments: $ARGUMENTS (files, a folder, a repository, a commit or a range; code pasted in chat also counts)

## 1. Scope

List the files to check. A folder or repository: `git ls-files` there, without third-party, generated and vendored code; tests are checked and reported apart. A commit or range: the functions it touches, read in their full files. Nothing named: the code this conversation is about, else ask. More than about 3,000 lines: say the size and ask which part comes first.

Done when every file is either in the list or left out with a reason.

## 2. Measure

Run what the machine has, out of tree in the scratchpad, and keep the output:

- **Rule 10:** the strictest checks the language has: the project's own linter, type checker and compiler settings first, then the check commands of the language's file in `.claude/knowledge/code/`. Where a compiler has a static analyzer, run it too (`gcc -fanalyzer` for C; it needs a real compile, `-c` into the scratchpad, and prints nothing with `-fsyntax-only`). A tool that is not installed is named in the report, never installed.
- **Rule 4:** the length of every function, from its first to its last line, without blank and comment-only lines. "Function" means any callable: method, closure, script body.
- **Rule 5:** the number of assertions and of functions.
- **Rule 1:** who calls whom. Search every function's name for calls that lead back to it, through other functions too.

Done when each of the four has a number, or "not measured" with the reason.

## 3. Walk the rules

Read every file in full, then take the ten rules one at a time over all of it. The middle column describes what breaks the rule in any language. The last one adds what also breaks it in C, and in C++ where the code uses the same feature.

| Rule | What to look for, in any language | Also, in C |
|---|---|---|
| 1 Traceable flow | a reader cannot list the paths through the code: a function that ends up calling itself, such as a folder walk that follows a link back to its parent; an event that triggers its own handler | `goto`, `setjmp`, `longjmp`, any function that calls itself, directly or through others |
| 2 Loops that end | a loop with no stated maximum: waiting for a file that never appears, reconnecting to a dead server, reading until a marker that damaged input does not contain | a maximum that is not visible in the code |
| 3 Known memory use | anything that grows with input or uptime and is never trimmed: a history list, a map keyed by user, a whole file read at once, a thread per connection; estimate the worst case | `malloc`, `calloc`, `realloc` once the program has started its real work |
| 4 Short functions | a function over 60 lines; a shorter one that does several jobs; helpers that only work when called in one secret order | |
| 5 Built-in self-checks | fewer than two assertions per function on average; an assertion that changes state, that is always true, or whose failure nobody handles; a program that behaves differently with assertions off | |
| 6 Narrow variables | a variable declared far from its use, given a second meaning halfway, or writable from code that has no business with it | |
| 7 No ignored failure | a call that can fail and whose result nobody looks at: an empty `catch`, a background task whose error goes nowhere, "saved" printed before the write is confirmed; a function that trusts its arguments | a returned value neither used nor cast to `(void)` |
| 8 Few versions | switches that turn one program into many: options, platform branches, debug modes; count the combinations and how many a test has run; list the ones nothing sets any more | macros beyond constants and small whole expressions; `##`, variadic or self-referring macros; more than two `#if` besides include guards |
| 9 Visible targets | on a path that matters, a call or a value whose target cannot be found by reading: a function looked up by a text name, a handler replaced at run time, an object reached through a long chain of others | `**p` and deeper, a dereference hidden in a macro or `typedef`, function pointers |
| 10 Clean tools | any warning left at the strictest setting; a warning switched off for a whole file, or with no comment saying why | |

A rule whose failure the language makes impossible is `N/A`, with that reason (rule 8 in a language with no preprocessor and code with no switches).

Not findings: leaving a function early with `return`, the main loop of a service that runs until it is stopped, a result discarded openly where its failure would change nothing, include guards, a function pointer with a comment that justifies it.

For each finding keep: the rule, `file:line`, the code, what goes wrong and with which input or state, and the smallest fix. Then reread the lines and look for what would prove the finding wrong: a caller that checks, a bound set elsewhere, a language guarantee. One that falls is dropped; one that cannot be settled goes under Not settled.

Severity:

- **High:** a real failure can be named: it can hang, crash, corrupt or lose data, or hide an error.
- **Medium:** the rule is broken and no guard was found, but no failing case was built.
- **Low:** only the letter of the rule is broken, and in this language or program it costs little.

Done when each rule has a verdict and every finding survived the reread. No findings is a valid result: never force one.

## 4. Report in chat

In the chat language, in the form of `~/.claude/rules/answer-style.md` (tables in a `text` block, at most 90 characters wide). In this order:

1. **Verdict:** one or two sentences: how the code stands, and the finding that matters most.
2. **Scope:** the files, lines, functions and languages; what was left out.
3. **The ten rules**, one row each: rule, verdict (`OK`, `BROKEN`, `N/A`), findings per severity, the measured number (longest function, assertions per function, warnings).
4. **Findings**, High first, numbered. Each: `file:line`, the rule, the code in a block, what goes wrong and when, the fix as code. Repeats of one problem are one finding with every place listed.
5. **Not settled** and **Not measured**, each with the command or question that would settle it.
6. **What to fix first:** at most three, with the reason.

Say it plainly when a rule is a poor fit for the program: the rules suit software whose failure is expensive, and a small script that breaks rule 3 is not a bad script. A clean report means that none of these ten problems was found, not that the code is correct.

Fixes are applied only when the owner asks, and in `<repos>/` he commits.
