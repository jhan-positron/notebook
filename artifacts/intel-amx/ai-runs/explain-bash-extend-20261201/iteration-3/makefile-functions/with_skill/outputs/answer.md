### Purpose

This Makefile defines six commands for the `asimov-address-map` repository: check or download the input, build the address-map package, unpack it, run the tests, and delete the build output. The input is the register description archive of the Asimov chip (`asimov-rdl.tar.gz`), and the package holds the header files, HTML pages and data files that are generated from it.

### Main flow

A Makefile is a set of targets (named groups of commands). `make <name>` runs one target, and plain `make` runs the first one in the file.

**1. Set-up.** make does this each time it reads the file, before any target runs.

- It finds the repository folder, which is the folder that holds this Makefile, as a full path. All commands and paths below start from that folder, also when you start make from another folder with `make -f <path>/Makefile`.
- It sets three output paths:

| Output | Default | Name to change it |
|---|---|---|
| package file | `build/asimov-address-map.tar.gz` | `ADDRESS_MAP_PACKAGE` |
| generated-files folder | `build/platform` | `ADDRESS_MAP_PACKAGE_DIR` |
| install folder | `install` | `ADDRESS_MAP_INSTALL_DIR` |

- A new value counts only when you give it on the make command line, for example `make package ADDRESS_MAP_PACKAGE=/tmp/map.tar.gz`. An environment variable with the same name is ignored. A value given on the command line of an outer make that starts this one counts too.
- The helper `_am_path` then puts the repository folder in front of every path that does not start with `/`, and it stops make with the error "Address-map output path must not be empty" when a value is empty.

**2. Plain `make` runs `deps`,** the first target. The `.PHONY` line above it is not a target to run. It marks the six names as commands, and make then runs them even when a file or folder with the same name exists. `deps` has no prerequisites (things that make must build first). It runs one command:

- Change into the repository folder, then run the Python script `depends/resolve-deps.py` with `uv run python`. uv is a Python project tool. `uv run` installs the project's recorded packages when needed and then starts the command with them. Set `PYTHON` to use another Python command.
- The script checks that the repository's records of the chip version (the Git submodule entry `asimov`, `manifest.yaml` and `silicon.lock.json`) agree. Then it verifies the input archive `build/deps/asimov-rdl.tar.gz` against the recorded SHA-256 checksums (fingerprints of the file content). When no local copy exists, it first downloads the recorded release from GitHub with `gh` (the GitHub command-line tool).

**3. Other targets, which you call by name:**

- `make deps-check` runs the same script with `--check`, which checks the records and any local copy of the input, and never downloads.
- `make package` runs the repository's build command (`asimov_address_map.cli build`), which gets the input the same way as `deps`, writes the generated files into the generated-files folder, and packs them into the package file.
- `make install` creates the install folder when it is missing and unpacks the package file into it, and it stops with an error when the package file does not exist yet (no rule here builds it, so run `make package` first).
- `make clean` deletes the three output paths with everything inside and without asking, and it deletes nothing when one of them lies outside the repository's `build/` or `install/` folder (it prints a refusal and fails).
- `make test` runs the repository's tests with pytest (the Python test runner).
