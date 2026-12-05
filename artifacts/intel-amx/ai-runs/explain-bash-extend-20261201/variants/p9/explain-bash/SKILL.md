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

Each section below gives only what differs from bash. Where a file embeds a shell command (a Makefile recipe, `subprocess.run`, `execute_process`), explain that command by the bash rules.

### Python

- **Main flow** starts at the entry point: the `if __name__ == "__main__":` block and the function it calls. The functions and classes defined above it are helpers.
- **A file with no entry point** is a library that other files import. Replace Main flow with **What it provides**: one or two sentences per public function or class.

### Makefile

- **How it runs**: a Makefile is a set of rules, not a script that runs top to bottom. Say so in one sentence at the start of Main flow: make builds a target from its prerequisites, and skips a target that is already up to date.
- **Main flow** is what a plain `make` does: start at the default target (the first target in the file) and walk its prerequisites in the order make builds them. Then give the other targets that a user calls by name (`test`, `clean`), one sentence each.
- **Argument handling** is the variables that a caller can set on the `make` command line or in the environment.

### CMake (`CMakeLists.txt`, `*.cmake`)

- **How it runs**: CMake compiles nothing itself. Say so in one sentence at the start of Main flow: CMake reads the file top to bottom to describe the build (the configure step), and a build tool such as make or ninja compiles later.
- **Main flow** follows the file top to bottom. Gather the commands about one target (a program or library to build) at its first mention, even when the file spreads them out.
- **Argument handling** is the `option()` switches and cache variables that a user sets with `-DNAME=value`.
- **A `.cmake` file that only defines functions or macros** is a library: use **What it provides**, as for Python.
