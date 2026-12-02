# C checklist

## Reference

cppreference C pages (https://en.cppreference.com/w/c) and the C standard. The C++ Core Guidelines do **not** apply to C: no RAII, smart pointers or `std::` advice; `malloc`/`free` and C arrays are correct C. Cite the cppreference page for each finding.

## Check

```bash
gcc -std=c11 -Wall -Wextra -g -fsanitize=address,undefined file.c -o <scratchpad>/<task>/prog
<scratchpad>/<task>/prog < input.txt
```

Use the project's or the course's standard when it differs (`-std=c99`). Sanitizers catch at run time what warnings miss (tested: an out-of-bounds read gives `AddressSanitizer: stack-buffer-overflow`), so run the edge cases, not just the happy path. Not installed here: `clang-tidy`, `cppcheck`, `valgrind`.

## Critical

- **Undefined behaviour:** signed integer overflow (unsigned wraps modulo 2^N, signed does not); out-of-bounds array or pointer access; reading an uninitialized variable; null or dangling pointer dereference; unsequenced modification (`i = i++`); strict aliasing violations.
- **Buffer overflows:** `gets` (removed in C11, use `fgets`); `strcpy`, `strcat`, `sprintf` without a bound; `scanf("%s")` without a width; off-by-one on the terminating `'\0'`.
- `strncpy` does not null-terminate when it reaches `count` before the end of the source: terminate by hand.
- **Format string:** user input as the format (`printf(buf)`); use `printf("%s", buf)`.
- **Memory:** use after `free`, double `free` (UB; `free(NULL)` is a no-op), leak on an early return or error path, returning a pointer to a local.
- **Command injection:** unvalidated input in `system()` or `popen()`.

## Warnings

- `malloc`/`calloc`/`realloc` result not checked for `NULL` (they return a null pointer on failure). `p = realloc(p, n)` loses `p` when it fails: assign to a temporary first.
- `scanf` return value not checked: it returns the number of items assigned (0 on a matching failure) or `EOF`; after a failed read, do not use the variable.
- `fopen` and other I/O calls not checked; errors silently swallowed.
- Integer overflow on untrusted input before an allocation (`n * sizeof(T)`).
- Mixed signed/unsigned comparisons (`int i < size_t n`): compile with `-Wextra` and read the warning.
- `sizeof(ptr)` where the array size was meant (inside a function, an array parameter is a pointer).

## Suggestions

- Magic numbers: name them (`#define` or `enum`, `const` where it fits the course).
- Functions over ~50 lines or nesting over 4 levels: split, return early.
- `const` on pointer parameters that are only read.
- Leftover debug `printf`, dead or commented-out code.

## Known bad patterns

```c
char name[20];
scanf("%s", name);          // BAD: no bound, overflows on 20+ chars
scanf("%19s", name);        // GOOD: width = size - 1

p = realloc(p, n);          // BAD: on failure p is lost (leak)
tmp = realloc(p, n);        // GOOD
if (tmp == NULL) { /* handle, p still valid */ } else p = tmp;
```
