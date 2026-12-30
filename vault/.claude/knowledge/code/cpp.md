# C++ checklist

## Reference

C++ Core Guidelines (https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines), cppreference.com, the C++ standard. Cite the rule ID in every finding (`R.11`, `F.15`, `C.21`). Everything in `c.md` under Critical (undefined behaviour, overflows, format strings) applies to C++ too.

The Style rules section adds, for the `professional` style, rules from the Google C++ Style Guide (tag `G`, vault notes `code_notes/google-cpp-style-*`) and Scott Meyers, *Effective Modern C++* (tag `EMC 21` = Item 21, notes `code_notes/modern-cpp-*`). The generic rules for every language are in `coding.md`. Where the Core Guidelines and Google differ, the Core Guidelines win: exceptions are allowed (E.1, one strategy per program), and an in-out parameter is a non-const reference (F.17).

## Check

```bash
# a project with CMake: configure and build out of tree
cmake -S <repo> -B <scratchpad>/<task>/build -DCMAKE_CXX_FLAGS="-Wall -Wextra -g -fsanitize=address,undefined"
cmake --build <scratchpad>/<task>/build
# a single file (vault notes use C++20)
g++ -std=c++20 -Wall -Wextra -g -fsanitize=address,undefined file.cpp -o <scratchpad>/<task>/prog
```

Build-file rules and CMake traps are in `cmake.md`. Use the project's standard (`CMAKE_CXX_STANDARD`) and formatter config (`uncrustify.cfg`, `.clang-format`).

## Guidelines map

| Prefix | Rules to know |
|---|---|
| **R** resources | R.1 RAII; R.3 raw pointer = non-owning; R.5 prefer stack; R.11 no explicit `new`/`delete`; R.20 `unique_ptr` for ownership; R.21 `shared_ptr` only for shared ownership |
| **I/F** interfaces, functions | I.11 never transfer ownership by raw pointer; F.2 one operation per function; F.15/F.16 pass by the right mechanism; F.18 sink by value; F.21 struct/tuple over output params |
| **C** classes | C.20 Rule of Zero; C.21 define or `=delete` all five; C.35 virtual destructor in a polymorphic base; C.46 `explicit` single-argument constructors; C.67 polymorphic class suppresses copy |
| **ES** expressions | ES.20 always initialize; ES.47 `nullptr`; ES.49 named casts only, no C-style casts |
| **E** errors | E.1 one error strategy (exceptions, codes or `std::expected` (C++23)) used consistently; E.12 `noexcept` only when it cannot throw |
| **Con/CP/SF** | Con.4 `constexpr` constants; CP.2 no data races; CP.20 RAII locks; CP.42 wait with a predicate; SF.7 no `using namespace` in headers |

## Style rules (professional)

**Naming**: the standard library's style. `snake_case` for types, functions, variables and namespaces; class data members end in `_` (`count_`); constants are `constexpr` and `snake_case`; macros in `ALL_CAPS`. Layout: 4 spaces, `{` at the end of the line; line length as in `~/.claude/rules/code.md`. A project's own convention wins.

**Pointers, references and const**: `*` and `&` stay at the type in declarations and casts (`int* p`), at the variable as operators (`*p`, `&x`); const goes first (`const int&`, `const int* const`).

**Headers and scope**
- Every header is self-contained and has `#pragma once` or an include guard, as the project does (G).
- Include what you use; never rely on a header arriving through another one (G).
- Include order: the file's own header, C system headers, C++ standard headers, other libraries, the project's headers; alphabetical within each group. Include paths start at the project root, never `.` or `..` (G).
- Project code lives in a namespace. Helpers used by one `.cpp` go in an unnamed namespace there, never in a header. Nothing is declared inside `std` (G).
- No `using namespace` at global scope (G). A class holding only static functions should be a namespace (G).
- `inline` only for functions of about 10 lines or fewer (G).

**Initialization and types**
- Brace initialization, knowing its trap: a braced list picks an `std::initializer_list` constructor when one exists, so `std::vector<int> v{10, 20}` holds two elements and `v(10, 20)` holds ten (EMC 7).
- `using` aliases instead of `typedef`; `= delete` to forbid a call (EMC 9, EMC 11).
- `auto` when the type is obvious from the initializer or cannot be written. For a proxy type such as `std::vector<bool>::reference`, cast the initializer: `auto b = static_cast<bool>(v[5]);` (EMC 5, EMC 6).
- `int` for ordinary integers; a fixed-width type from `<cstdint>` when the size matters. Unsigned only for bit patterns or arithmetic that must wrap, never to say "not negative": assert that instead (G).
- `const` wherever it fits; `constexpr` for true constants and the functions that compute them (G, EMC 15).
- Macros only for include guards and conditional compilation: `constexpr`, `inline` functions and templates do the rest (G).

**Classes**
- Constructors call no virtual functions, and no object is left half-built behind an `Init()` call (G). A constructor that cannot finish throws: exceptions are allowed (top of this file), and Google's "no work that can fail" comes from its exception ban.
- `explicit` on conversion operators too, not only on single-argument constructors (G, C.46).
- Copy constructor and copy assignment are defined or deleted together; likewise the two move operations (G).
- Declaring a destructor or a copy operation stops the compiler from generating the move operations: declare all five special members or none (EMC 17, C.21).
- A base class meant for derivation has no public copy constructor or copy assignment, so objects cannot be sliced (G).
- Every override carries exactly one of `override` (preferred) or `final` (EMC 12, G).
- Multiple inheritance only from pure interfaces: classes with only pure virtual and static functions (G).
- `struct` only for passive data; everything else is a `class` with private data. Sections in the order `public`, `protected`, `private`; `protected` only for member functions (G).
- `noexcept` on move operations and `swap`: `std::vector` moves its elements when it grows only if the move constructor is `noexcept` (EMC 14).
- A `const` member function is safe to call from several threads: `std::atomic` for one variable, a `std::mutex` for several that change together (EMC 16).
- Overload an operator only when its meaning is obvious and matches the built-in one. Define it with its type, define related operators together and keep them consistent. Never overload `&&`, `||`, `,` or unary `&`; no user-defined literals (G).
- Different behaviour per class through virtual functions, not type checks (`typeid`, `dynamic_cast` chains) (G).

**Functions**
- Inputs before outputs. Return outputs by value (a struct for several) rather than through parameters (G, F.21).
- Overload only when the call site shows which overload runs. Prefer overloads to default arguments (G).
- `std::move` on rvalue references, `std::forward` on forwarding references (`T&&` with `T` deduced), each at the last use. Never on a local object you return: that blocks the return value optimization (EMC 23-25).
- Never overload a function on a forwarding reference: it hijacks calls meant for the other overloads (EMC 26).
- Pass by value and move only for copyable, cheap-to-move parameters the function always copies (EMC 41).
- `cbegin()`, `cend()` and `const_iterator` when the code does not modify the elements (EMC 13).

**Ownership**
- `std::make_unique` and `std::make_shared` instead of `new` (EMC 21).
- `std::weak_ptr` for caches, observer lists and breaking `std::shared_ptr` cycles (EMC 20).
- Pimpl with `std::unique_ptr`: declare the special member functions in the header and define them in the `.cpp` (EMC 22).
- `emplace_back` with a pointer from `new` can leak, and it accepts `explicit` constructors that `push_back` refuses (EMC 42).

**Lambdas and concurrency**
- No default captures (`[&]`, `[=]`): name each capture. `[&]` dangles once the locals are gone; `[=]` copies `this`, not the members (EMC 31).
- Move an object into a lambda with an init capture: `[p = std::move(p)]` (EMC 32). Lambdas instead of `std::bind` (EMC 34).
- Prefer tasks (`std::async`, with `std::launch::async` when the work must run concurrently) to threads you manage. Make every `std::thread` unjoinable on every path out of its scope (EMC 35-37).
- `std::atomic` for data shared between threads; `volatile` only for special memory such as memory-mapped I/O (EMC 40).

**Comments**
- Each class: what it is for, how to use it, and its rules for use from several threads (G).
- Each function declaration: inputs, outputs, whether it keeps references to its arguments or frees them, and its errors. The definition comments how it works (G).
- Each data member: what it is for, including special values (G).

## Critical

- Raw owning `new`/`delete` or `malloc` in new C++ code (R.11, R.10); ownership passed by raw pointer (I.11).
- Use-after-free, dangling references, iterators used after the container was modified, returning a reference to a local.
- Data races on shared mutable state (CP.2); lock order inversions; `std::thread` destroyed while joinable (calls `std::terminate`).
- Missing virtual destructor in a polymorphic base deleted through a base pointer (C.35).
- Command injection via `system()`/`popen()`.

## Warnings

- Rule of Five broken: some special members defined, others left implicit (C.21).
- Exceptions swallowed or `noexcept` on code that throws (E.12); error codes not checked.
- Manual `lock()`/`unlock()` instead of `std::lock_guard`/`std::unique_lock` (CP.20); `cv.wait` without a predicate (CP.42).
- Implicit conversions from single-argument constructors (C.46); C-style or unjustified `reinterpret_cast` (ES.49).
- `using namespace` in a header (SF.7).

## Suggestions

- Parameter passing (F.15-F.18): small trivially-copyable by value; read-only non-trivial by `const&`; read-only string as `std::string_view`; sink by value then `std::move`; ownership transfer as `std::unique_ptr<T>` by value; non-owning nullable `T*`, non-null `T&`.
- `[[nodiscard]]` where ignoring the result is a bug; `enum class` over plain `enum`; `std::optional`/`std::variant`/`std::expected` (C++23) over sentinels and output params.
- Copies in hot paths: `reserve()` a known size, `emplace_back` for in-place construction. Returning a `std::string` by value is fine (Per.1).
- `const` correctness, include hygiene, no leftover `std::cout` debugging.
- Pre-increment wherever the result is unused: `++i` and `++it` as a loop step or as a statement. `it++` copies the old iterator only to throw the copy away.

## Known bad patterns

```cpp
Widget* w = new Widget();             // BAD: R.11, leaks on an exception
auto w = std::make_unique<Widget>();  // GOOD: R.20

std::thread t(work);                  // BAD: destroyed joinable -> std::terminate
std::jthread t(work);                 // GOOD (C++20): joins in its destructor
```
