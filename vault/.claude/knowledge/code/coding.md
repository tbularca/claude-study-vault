# Coding rules (every language)

Part of the `professional` code style (`conduct.md`, Code styles), read together with `~/.claude/rules/code.md` (header, comments say why, names, layout, plain code) and the language checklist, which adds that language's rules and its check commands. Where a project has its own conventions, they win (`conduct.md`, Context).

Sources: Steve McConnell, *Code Complete*, 2nd ed. (vault notes `development/code-complete-*`), and the Google C++ Style Guide (`development/google-cpp-style-*`). Tags: `CC 12` = Code Complete chapter 12, `G` = Google guide. Cite the tag in a review finding.

## Names

- A name says fully what the thing holds or does, in the problem's terms (`employee_count`), not the computer's (`input_rec`) (CC 11).
- Length follows scope: `i` only for a loop of a few lines; nested or long loops get meaningful index names (CC 11).
- Qualifiers go last: `revenue_total`, `count_max`. Use `count` or `index`, not `num` (CC 11).
- Booleans read as true or false: `done`, `found`, `is_valid`. Never `flag` (CC 11).
- An action is verb + object (`print_report`); a query names what it returns (`current_color`) (CC 7).
- Avoid names that mislead, differ by one or two characters, sound alike, carry numerals (`file1`, `file2`), are misspelled or clash with standard names. No leftover temporaries (`tmp`, `x2`) (CC 11).
- Only abbreviations an outsider knows; never shorten a word by dropping inner letters (`nmbr`) (CC 11, G).
- Follow the language's standard naming convention (the checklist names it) (CC 11).

## Variables

- Declare a variable where it is first used and initialize it in the same statement. Keep its scope as narrow as possible (CC 10, G).
- A variable that only an `if`, `while` or `for` needs is declared in that statement (G).
- Reset counters and accumulators where code runs again (CC 10).
- One purpose per variable. No hidden meaning in special values, such as a page count that means "error" at `-1` (CC 10).
- Remove variables that are declared and never used (CC 10).
- Global data only as a last resort: documented, behind access functions. Static and global objects hold only plain data or compile-time constants; a function-local static is fine (CC 13, G).

## Data

- Named constants instead of magic numbers, strings and characters (`0` and `1` are fine). Never use a constant in one place and its literal value in another (CC 12).
- Make type conversions visible. Do not compare values of different types (CC 12).
- Guard every division against zero (CC 12).
- Integer division drops the fraction: divide last (`a * b / c`, not `a / c * b`). Check that products cannot overflow (CC 12).
- Floating point: do not compare with `==`, compare within a tolerance (`abs(a - b) < eps`). Never count a loop with a float. Avoid adding numbers of very different size. Keep money in integer units (cents) (CC 12).
- Enums instead of lists of integer constants. Reserve the first value for "invalid", and make tests on an enum catch invalid values (CC 12).
- Arrays: check the first and last index of every access. Keep multidimensional subscripts in the right order, and never use one loop's index in another loop's subscript (CC 12).

## Functions

- One function does one job. If its name needs "and", split it (CC 7).
- A function returns a valid value on every path (CC 7).
- Parameters in the order input, modify, output; at most about 7; each one used; never reused as a working variable. Document the assumptions the interface makes (units, ranges, null allowed or not) (CC 7).
- Prefer small functions. Past about 40 lines, ask whether it can be split (G); past about 200 lines it needs a strong reason (CC 7).

## Control flow

- Make dependencies between statements visible through names and parameters. Keep related statements together, readable top to bottom (CC 14).
- `if`: put the normal path right after the `if`, not in the `else`. Think through the equality case (`<` or `<=`) (CC 15).
- An `if` / `else if` chain ends with an `else` that catches the unplanned case (CC 15).
- `switch`: cases in a deliberate order and short (call a function for more). `default` is a real default or an error trap. Every case ends in `break`; a deliberate fall-through has a comment (CC 15).
- Test booleans implicitly (`if (done)`), and numbers, characters and pointers explicitly (`if (count != 0)`, `if (ptr != nullptr)`). Use `true` and `false`, never 1 and 0 (CC 19).
- A complex condition becomes a named boolean or a boolean function. State it positively, put parentheses around every comparison, and write it in number-line order: `min <= x && x <= max` (CC 19).
- At most 3 levels of nesting. Flatten deeper code with guard clauses, early returns or a separate function (CC 19).
- Early returns only where they make the function easier to read (CC 17).
- More than 10 decision points in one function needs a good reason. Count 1, plus 1 for each `if`, `while`, `for`, `&&`, `||` and each `case` (CC 19).

## Loops

- `for` for simple counting, `while` for everything else. The `for` header holds only loop control (CC 16).
- Enter a loop only from the top, and initialize its variables right before it (CC 16).
- The body sits in braces, is never empty, does one job, and is short enough to see at once. Long contents move into a function (CC 16).
- Never change a `for` index inside the body, and never use it after the loop: copy the value you need into a separate variable (CC 16).
- A loop index is an integer or an enum, never floating point (CC 16).
- Every loop ends under every condition, and its end condition is obvious (CC 16).
- Check the first, a middle and the last pass by hand. Do not fix an off-by-one by trying `<=` instead of `<` or adding 1 until it works (CC 16).

## Recursive functions and goto

- A recursive function only where the problem is recursive and a loop would be worse (not factorial or Fibonacci). It needs an obvious stop and a depth the stack can hold (CC 17).
- `goto` only as a last resort, such as error cleanup in C: forward only, one label per function, documented (CC 17).

## Errors

- Validate data from outside (user input, files, the network) once, where it enters. Code behind that boundary trusts it (CC 8).
- Error handling for bad input you expect; assertions for conditions that can never happen. Never put code with side effects inside an assertion: it disappears when assertions are compiled out (CC 8).
- One error strategy per program: exceptions, error codes or result types, used the same way everywhere (CC 8).
- Handle an error locally when you can. Never swallow one: no empty `catch`, no ignored return codes (CC 8).
- Exceptions only for truly exceptional conditions, thrown at the caller's level of abstraction, with every value that caused the error in the message (for an index error: the bounds and the index) (CC 8).
- Know which errors and exceptions the libraries you call can produce (CC 8).

## Comments

- Code first: rewrite tricky code instead of explaining it (CC 32).
- A comment states intent or summarizes a block; it never repeats the code. It sits before the code it describes, indented with it (CC 32).
- No comments at the end of a code line, except beside a declaration (CC 32).
- Declarations document units, ranges, coded meanings and limits on input (CC 32).
- Document surprises and workarounds where they happen (CC 32).
- Each function says what it is for, its inputs, outputs and assumptions, its limits and any effect beyond its return value (CC 32, G).
- Never the same comment in two places (header and implementation): copies drift apart (G).
- `TODO(name):` with a concrete date or event, not "someday" (G).

## Layout

- Layout shows the logical structure: indentation and blank lines follow the code's structure (CC 31).
- One statement and one declaration per line. No side effects inside another expression (`a[i++] = b`) (CC 31).
- Use more parentheses than the minimum (CC 31).
- A wrapped line ends where it is obviously incomplete (on an operator or a comma); the continuation is indented the standard amount (CC 31).
- Blank lines split a function into paragraphs (CC 31).

## Classes

- A class has one central purpose, and its name says it. Its interface is consistent and hides the implementation (CC 6).
- Data is private, in base classes too (not protected). The constructor initializes every member (CC 6).
- Containment ("has a") by default. Inheritance only for "is a", where the derived class works everywhere the base does; keep inheritance trees shallow (CC 6).
- About 7 data members or fewer, and few collaborating classes (CC 6).

## Testing, debugging and changing code

- Zero warnings at the strictest level the compiler offers (CC 23).
- Test each requirement and every statement. Test boundaries (just below, on and just above each limit), combinations that push a computed value out of range, bad data, typical data, and the smallest and largest normal configuration (CC 22).
- Keep the tests and make them rerunnable after every change (CC 22).
- Debug by the scientific method: make the error reproducible, form a hypothesis, test it. Fix the cause, not the symptom, then look for the same defect elsewhere (CC 23).
- Refactor in small steps, one at a time, retesting after each (CC 24).
- Write clean code first. Optimize only after measuring where the time goes, and undo a change that does not measurably help (CC 25).
