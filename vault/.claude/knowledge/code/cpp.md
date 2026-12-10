# C++ checklist

## Reference

C++ Core Guidelines (https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines), cppreference.com, the C++ standard. Cite the rule ID in every finding (`R.11`, `F.15`, `C.21`). Everything in `c.md` under Critical (undefined behaviour, overflows, format strings) applies to C++ too.

## Check

```bash
# a project with CMake: configure and build out of tree
cmake -S <repo> -B <scratchpad>/<task>/build -DCMAKE_CXX_FLAGS="-Wall -Wextra -g -fsanitize=address,undefined"
cmake --build <scratchpad>/<task>/build
# a single file (vault notes use C++20)
g++ -std=c++20 -Wall -Wextra -g -fsanitize=address,undefined file.cpp -o <scratchpad>/<task>/prog
```

Build-file rules and CMake traps are in `cmake.md`. Use the project's standard (`CMAKE_CXX_STANDARD`) and formatter config (`uncrustify.cfg`, `.clang-format`). Not installed here: `clang-tidy`, `cppcheck`, `valgrind`.

## Guidelines map

| Prefix | Rules to know |
|---|---|
| **R** resources | R.1 RAII; R.3 raw pointer = non-owning; R.5 prefer stack; R.11 no explicit `new`/`delete`; R.20 `unique_ptr` for ownership; R.21 `shared_ptr` only for shared ownership |
| **I/F** interfaces, functions | I.11 never transfer ownership by raw pointer; F.2 one operation per function; F.15/F.16 pass by the right mechanism; F.18 sink by value; F.21 struct/tuple over output params |
| **C** classes | C.20 Rule of Zero; C.21 define or `=delete` all five; C.35 virtual destructor in a polymorphic base; C.46 `explicit` single-argument constructors; C.67 polymorphic class suppresses copy |
| **ES** expressions | ES.20 always initialize; ES.47 `nullptr`; ES.49 named casts only, no C-style casts |
| **E** errors | E.1 one error strategy (exceptions, codes or `std::expected`) used consistently; E.12 `noexcept` only when it cannot throw |
| **Con/CP/SF** | Con.4 `constexpr` constants; CP.2 no data races; CP.20 RAII locks; CP.42 wait with a predicate; SF.7 no `using namespace` in headers |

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
- `[[nodiscard]]` where ignoring the result is a bug; `enum class` over plain `enum`; `std::optional`/`std::variant`/`std::expected` over sentinels and output params.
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
