**Purpose (short version)**

This Makefile gives short command names to the routine jobs of the `asimov-address-map` repository. The jobs are: fetch and verify the hardware input, build the address-map package (C headers, HTML pages and data files generated from that input), unpack the package, delete the outputs, and run the tests.

**Main flow**

A Makefile is a set of rules, not a script that runs top to bottom. Make builds a target (a named job or file) from its prerequisites (what the target needs first), and skips a target that is already up to date. All six targets here are declared "phony" (names of jobs, not files), so make runs the requested target every time.

Settings that a caller can change:

- `PYTHON`: the command that runs Python. The default is `uv run python` (uv is a Python project tool, and `uv run` runs a command inside the project's own Python environment). Set it on the make command line or in the environment.
- `ADDRESS_MAP_PACKAGE`: the package archive. The default is `build/asimov-address-map.tar.gz`.
- `ADDRESS_MAP_PACKAGE_DIR`: the folder that receives the generated files before packing. The default is `build/platform`.
- `ADDRESS_MAP_INSTALL_DIR`: the folder that `install` unpacks into. The default is `install`.

Rules for the three `ADDRESS_MAP_*` settings:

- Make uses a value only when it is given on the make command line, for example `make package ADDRESS_MAP_PACKAGE=/tmp/map.tar.gz`. It ignores a value from the environment.
- A relative path is placed under the folder that holds the Makefile, not under the current folder. Make computes that folder from the Makefile's own path, with symbolic links resolved. The result is therefore the same when make is started from another folder with `make -f <path>`.
- An empty value stops make with the error "Address-map output path must not be empty".

Plain `make` runs the first target in the file, `deps`. It has no prerequisites. It changes to the Makefile's folder and runs the Python script `depends/resolve-deps.py`.

The script first checks the pin files (`manifest.yaml`, `silicon.lock.json` and the `asimov` submodule entry, which fix the hardware revision that this repository uses). They must be committed and must name the same revision. Then the script takes the silicon input (`asimov-rdl.tar.gz`, the hardware description package that the Asimov chip project publishes) from the first source that applies [Ref1]:

1. The folder or archive named by the environment variable `ASIMOV_SILICON_DIR`.
2. The cached copy `build/deps/asimov-rdl.tar.gz`.
3. A download of the pinned release with `gh` (the GitHub command-line tool), saved as that cached copy.

The script checks the input against the checksums in `silicon.lock.json`. Plain `make` builds no package.

The other targets, each called by name:

- `make deps-check` runs the same script with `--check`. It checks the pin files and an input that is already present, and it never downloads.
- `make package` runs the `build` command of the repository's Python tool (`asimov_address_map.cli`). The tool gets the silicon input in the same way as `deps`, generates the files into the package folder, and packs them into the package archive. The tool stops with an error when the package folder holds files or the archive already exists [Ref2]. Run `make clean` before a second `make package`. The tool also stops when a tracked input file, this Makefile included, differs from the last commit [Ref3].
- `make install` creates the install folder when it is missing and unpacks the package archive into it. The files are placed under `asimov-address-map/<version>/` in that folder [Ref4]. This target does not build the archive. When the archive file is missing, make stops with a "No rule to make target" error. Run `make package` first, or put a downloaded archive at that path.
- `make clean` deletes the package archive, the package folder and the install folder with `rm -rf` (delete with all contents, without asking). First it resolves each of the three paths to its real location. It deletes nothing and prints "Refusing to clean outside build/ or install/" unless every path is `build`, `install` or below one of them in the Makefile's folder. The shell also stops before the delete when an earlier command fails (`set -eu`). With the default paths, the downloaded input in `build/deps/` stays.
- `make test` changes to the Makefile's folder and runs the tests in `tests/` with pytest (the Python test runner).

Typical order, with the default paths:

```
pinned release on GitHub
   |  make deps      download and verify
   v
build/deps/asimov-rdl.tar.gz
   |  make package   generate and pack
   v
build/platform/  +  build/asimov-address-map.tar.gz
   |  make install   unpack
   v
install/asimov-address-map/<version>/
```

Make does not chain these steps. You call each target by name. `package` fetches the input itself when the cached copy is missing, so a separate `make deps` is not required.

**References**

Paths are relative to `/home/jhan/dev/asimov-address-map`. I read these files and did not run the Makefile.

- [Ref1] `src/asimov_address_map/dependencies.py:31-52` (order of the input sources), `src/asimov_address_map/provenance.py:39-69` (pin check), `src/asimov_address_map/silicon.py:255-272` (download with `gh`).
- [Ref2] `src/asimov_address_map/package.py:135-136` (package folder must be empty) and `:283-284` (archive must be new).
- [Ref3] `src/asimov_address_map/package.py:62-78` (tracked inputs must equal the last commit, and the list names `Makefile`).
- [Ref4] `src/asimov_address_map/provenance.py:110-118` (folder prefix inside the archive).
