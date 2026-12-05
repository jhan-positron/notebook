---
name: explain-bash
description: Use when the user asks what a bash/shell script or command, a Python file, a Makefile or a CMake file (CMakeLists.txt, *.cmake) does, or asks to explain one in plain English. Produces a brief plain-English explanation.
---

# Explain BASH in plain English

Explain the given bash script or command in plain English. Assume the reader does not know shell syntax.

For a Python file, a Makefile or a CMake file, use the same rules together with the section for that file type under "Other file types".

## How to translate

- Turn each command into a plain sentence, not shell jargon.
  Example: `find . -name "foo"` → "find all the files and directories under the current folder tree whose names are `foo`".
- Fold flag meanings into the sentence.
  Example: `sort -u` → "sort the lines and drop duplicates".
- Be brief: one sentence per significant command or pipeline stage. Skip lines that need no explanation (comments, progress `echo`s, simple variable assignments).

## Structure

For a single command or one-liner: one short paragraph, no headers.

For a script:

1. **Purpose** — one or two sentences on what the whole script accomplishes.
2. **Main flow** — walk the top-level execution path in order: argument/environment handling, then each major step or primary function in the order it runs.

Do not give helper functions dedicated sections. Explain what a helper does in one clause at the point where a primary function calls it; if a helper is called from several places, explain it at its first use and refer back after that.

Mention a detail outside the main flow only when it changes behavior the reader must know, e.g. `set -e` (the script stops at the first failed command) or a destructive step like `rm -rf "$DIR"`.

## line by line explaination
By default, line by line explaination is not needed, but if specifically requested, use side by side structure to list the source code at left and explaination at right. Each line is explained.

## Other file types

The rules above also apply to Python files, Makefiles and CMake files. Read "command" as a Python statement or call, a make rule, or a CMake command call. Read "script" as the whole file. Assume the reader does not know the syntax of that language either.

Each section below adds only what differs from bash. Where a file embeds a shell command (a Makefile recipe, `subprocess.run`, `execute_process`, `add_custom_command`), explain that command by the bash rules.

### Python

- **Main flow starts at the entry point, not at line 1.** A Python file defines its functions and classes first and runs them later. Begin with the statements that run at the top level, then the `if __name__ == "__main__":` block and the function it calls (usually `main()`). Follow the calls from there.
- **A file without an entry point is a library** that other files import. Replace Main flow with **What it provides**: one or two sentences per public function or class. For a class, say what it represents and what its main methods do.
- **Argument handling**: describe an `argparse` or `click` block as the options the user can pass, one clause per option. Do not walk through each `add_argument` call.
- **Translate** a call like a command, and its arguments like flags. Describe a comprehension, a decorator or a `with` block by its effect.
  Example: `sorted(set(names))` → "sort the names and drop duplicates".
  Example: `[p for p in paths if p.suffix == ".log"]` → "keep only the paths that end in `.log`".
- **Skip** imports, docstrings, type hints, logging and progress `print`s.
- **Mention**, as the counterparts of `set -e` and `rm -rf`: a failure that is caught and hidden, so that the program continues or still exits with success; an early `sys.exit`; and a step that deletes or overwrites files (`shutil.rmtree`, `os.remove`, opening an existing file with `"w"`).

### Makefile

- **Open Main flow with one sentence on how make runs**, because the reader cannot follow the order without it. A Makefile is not run top to bottom. It is a set of rules: each names a target (usually a file to produce), the prerequisites that must be up to date first, and a recipe (the shell commands that produce the target). Make skips a target that is already newer than its prerequisites.
- **Main flow is what a plain `make` does.** Start at the default target (the first target in the file, or `.DEFAULT_GOAL`) and walk its prerequisites in the order make builds them. Then list the other targets a user calls by name (`test`, `install`, `clean`), one sentence each.
- **Argument handling**: the variables a caller can set on the command line or in the environment (`CC ?= gcc`, `make DEBUG=1`), and what each one changes.
- **Translate** make syntax away. Replace an automatic variable by the thing it stands for (`$@` the target, `$<` the first prerequisite, `$^` all prerequisites). Read a pattern rule as a recipe for every file of one kind. Fold a make function into the sentence.
  Example: `$(CC) -c $< -o $@` under `%.o: %.c` → "to make any `.o` file, compile the `.c` file of the same name".
  Example: `SRCS := $(wildcard src/*.c)` → "all `.c` files in `src`".
- **Skip** `.PHONY` lines, `@echo` progress lines and simple variable assignments.
- **Mention**: a recipe line that starts with `-` (its failure is ignored), a `cd` that does not carry over to the next recipe line (each line runs in its own shell), `$(MAKE) -C dir` (make runs again in another folder), an `include` of another makefile, and a target that deletes (`clean`).

### CMake (`CMakeLists.txt`, `*.cmake`)

- **Open Main flow with one sentence on how CMake runs.** CMake compiles nothing itself. It reads the file once, top to bottom (the configure step), and writes the build files that make or ninja run later. So most commands declare something: a target (a program or library to build), its source files, its settings.
- **Main flow follows the file top to bottom, with one exception**: gather every command about one target at that target's first mention, even when the file spreads them out. Say for each target what it is (program, library, test), what it is built from and what it links to. Follow `add_subdirectory()` and `include()` where they appear.
- **A `.cmake` file that only defines functions or macros is a library**: use **What it provides**, as for Python.
- **Argument handling**: `option()` switches and cache variables, which the user sets with `-DNAME=value`, and what each one changes.
- **Translate** a command call like a bash command, and its keywords like flags.
  Example: `find_package(OpenSSL REQUIRED)` → "locate the OpenSSL library on this machine, and stop with an error if it is missing".
  `PRIVATE`, `PUBLIC` and `INTERFACE` say who gets a setting: this target only, this target and everything that links to it, or only what links to it.
  Example: `target_include_directories(foo PUBLIC include)` → "`foo`, and everything that links to `foo`, can include headers from `include`".
  Turn a condition or a generator expression (`$<...>`) into the case it selects.
  Example: `$<$<CONFIG:Debug>:-O0>` → "in Debug builds, turn optimization off".
- **Skip** `cmake_minimum_required`, `message(STATUS ...)` and simple `set` lines. Take the project name for Purpose from `project()`.
- **Mention**: a command that acts during the configure step and not during the build (`execute_process`, `file(DOWNLOAD ...)`, `FetchContent`, which fetches code from the network), `message(FATAL_ERROR ...)` (configuration stops), a `file(GLOB ...)` source list without `CONFIGURE_DEPENDS` (a new file is not picked up until CMake runs again), `CACHE ... FORCE` (overrides the user's setting), and a directory-wide command (`add_compile_options`, `include_directories`, `CMAKE_CXX_FLAGS`), which changes every target defined after it.
