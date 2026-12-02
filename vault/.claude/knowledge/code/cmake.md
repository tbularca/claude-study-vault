# CMake checklist

## Reference

The CMake docs, available offline: `cmake --help-command <name>`, `cmake --help-property <name>`, `cmake --help-variable <name>` (installed: 3.31). Cite the command or property. The language rules of the targets still come from `c.md` / `cpp.md`.

## Check

```bash
cmake -S <dir with the CMakeLists.txt> -B <scratchpad>/<task>/build
cmake --build <scratchpad>/<task>/build
ctest --test-dir <scratchpad>/<task>/build --output-on-failure
```

Configure from the directory the project docs name: in <project> each sample is its own CMake project and the root `CMakeLists.txt` does not configure (missing `tests/gcov`, tested). On a failure: `cmake --build <build> --verbose` shows the exact compile and link lines; `<build>/CMakeFiles/<target>.dir/flags.make` and `link.txt` show which flags reached which step. Read deprecation warnings from configure, don't skip them.

**Old-format CMake stays as it is**. The rules below apply to CMake code the task writes. In existing CMake files, never rewrite old patterns (directory-wide commands, hand-written `-std=` flags, `file(GLOB)`, old `cmake_minimum_required`): list them once under a **Legacy CMake** heading in the report (Suggestions level, `file:line` + the modern form), not as Critical or Warnings. Only a pattern that breaks something the task depends on is a real finding.

## Critical

- **A flag in the wrong step does nothing.** `add_definitions()` and `add_compile_options()` add to the compile line only. A linker flag there (`-static`, `-fsanitize=` without the link side, `-L`, `-l`) never reaches the link, and the build still succeeds. Link flags go in `target_link_options()` / `target_link_libraries()`. Confirm in `link.txt`, and check the result with `file <binary>`.
- In-source build allowed and used: generated files mix with the sources. Build out of tree.

## Warnings

- **Directory-wide commands** (`add_definitions`, `add_compile_options`, `include_directories`, `link_libraries`) where a target command fits: they hit every target in the directory and below. Prefer `target_compile_definitions`, `target_compile_options`, `target_include_directories`, `target_link_libraries`. `add_definitions` is meant for `-D` definitions; the docs list it as superseded.
- **Wrong visibility.** `PRIVATE`: used only to build this target. `INTERFACE`: only by targets that link to it. `PUBLIC`: both. A header that exposes a dependency's types needs that dependency `PUBLIC`.
- **Standard set by hand-written `-std=` flags.** Use `CMAKE_CXX_STANDARD` (or `target_compile_features(<t> PUBLIC cxx_std_20)`) with `CMAKE_CXX_STANDARD_REQUIRED ON`; without `REQUIRED` the standard is optional and may "decay" to an older one. `CMAKE_CXX_EXTENSIONS OFF` gives `-std=c++20` instead of `-std=gnu++20`.
- **`file(GLOB)` for source lists:** the docs advise against it. Adding or removing a file does not rerun CMake, so the build silently misses it. List the sources.
- `cmake_minimum_required` with an old `VERSION`: CMake 3.31 warns that compatibility below 3.10 will be removed. Use a real minimum, or `<min>...<max>`.

## Suggestions

- Compiler-specific flags behind a check of `CMAKE_CXX_COMPILER_ID`, or generator expressions (`$<$<CXX_COMPILER_ID:GNU>:-Wall>`), not unconditional.
- Tests registered with `add_test` after `enable_testing()`, so `ctest` finds them.
- Commented-out blocks (`#add_subdirectory(samples)`) and unused `include(Check...)` modules: remove or explain them.

## Known bad patterns

```cmake
add_definitions("-static")                    # BAD: compile line only, the binary stays dynamic
target_link_options(app PRIVATE -static)      # GOOD: reaches the link step

file(GLOB SRC src/*.cpp)                      # BAD: new files are not noticed
add_executable(app src/main.cpp src/net.cpp)  # GOOD
```

Tested on <project> (`samples/chat/server`): `common.cmake` passes `-static` through `ADD_DEFINITIONS`; it appears in `flags.make`, not in `link.txt`, and `file schat` reports "dynamically linked".
