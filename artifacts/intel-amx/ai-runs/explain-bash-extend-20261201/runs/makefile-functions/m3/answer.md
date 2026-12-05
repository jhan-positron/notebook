**Purpose**

This Makefile gives short command names to the routine jobs of the `asimov-address-map` repository. The jobs are: fetch the hardware input (an archive of register descriptions from the Asimov chip project), build the address-map package (generated C headers, JSON tables and HTML pages for that chip), unpack the package, delete the outputs, and run the tests.

**Main flow**

Make does not run this file top to bottom. The file is a set of rules. Each rule has a target (a name you pass to `make`), optional prerequisites (things that must exist first) and a recipe (the shell commands to run). Make normally skips a target whose file is already up to date. All six targets here are names of actions, not files. So a recipe runs every time you ask for it.

Settings the caller can change:

- `PYTHON`: the command that starts Python. The default is `uv run python` (uv is a Python project tool, and it runs Python inside the project's own environment). Set it on the command line or in the environment.
- `ADDRESS_MAP_PACKAGE`: the package archive. Default: `build/asimov-address-map.tar.gz`.
- `ADDRESS_MAP_PACKAGE_DIR`: the folder where the build writes the package files before it packs them. Default: `build/platform`.
- `ADDRESS_MAP_INSTALL_DIR`: the folder that `install` unpacks into. Default: `install`.

Three rules hold for the `ADDRESS_MAP_*` settings:

- A value counts only when it is given on the `make` command line, for example `make package ADDRESS_MAP_PACKAGE=/tmp/p.tar.gz`. A value from the environment is ignored. Make passes command-line values to every make that it starts. So a value on the command line of a parent make counts too.
- A relative path starts at the folder that holds this Makefile, not at the folder where you typed `make`. The recipes work from that folder too. So `make -f <path>/Makefile` from another folder gives the same result.
- An empty value stops make with the error "Address-map output path must not be empty", whatever the target.

What a plain `make` does:

- **`deps`** is the first target in the file, and that makes it the default. It runs `depends/resolve-deps.py`. The script first checks that the files which record the exact hardware revision agree with each other and with the last commit. Then it looks for the hardware input, the archive `asimov-rdl.tar.gz`. It verifies an existing copy against the checksums in `silicon.lock.json`. The copy is `build/deps/asimov-rdl.tar.gz`, or the one that the environment variable `ASIMOV_SILICON_DIR` names. With no copy, it downloads the exact recorded release with `gh` (the GitHub command-line tool) [Ref1].

The other targets, which you call by name:

- **`deps-check`** runs the same script with `--check`. It only checks, and it never downloads.
- **`package`** runs the project's own `build` command. That command gets the hardware input in the same way as `deps`, writes the package files into the package folder, and packs them into the package archive. It does not overwrite. It fails when the archive exists already or the package folder is not empty [Ref2]. So run `make clean` before a second `make package`.
- **`install`** creates the install folder if needed and unpacks the package archive into it. The archive must exist already. No rule in this file builds the archive. So make stops with "No rule to make target ..." when the archive is missing. The files land under `asimov-address-map/<version>/` inside the install folder [Ref3].
- **`clean`** deletes the package archive, the package folder and the install folder with everything inside, without asking. Before that, it resolves each of the three paths (symbolic links and `..` included). Each path must be the `build` or `install` folder beside this Makefile, or lie inside one of them. If one path fails this check, the recipe prints "Refusing to clean outside build/ or install/" and stops with an error, and nothing is deleted. With the default paths, the downloaded hardware input in `build/deps` stays.
- **`test`** runs the test suite with pytest (the Python test runner).

Where the files go with the default paths:

```
GitHub release
   |  make deps   (make package also fetches it when missing)
   v
build/deps/asimov-rdl.tar.gz         hardware input
   |  make package
   v
build/asimov-address-map.tar.gz      package archive
build/platform/                      the same files, not packed
   |  make install
   v
install/asimov-address-map/<version>/
```

**References**

All paths are inside `/home/jhan/dev/asimov-address-map`.

- [Ref1] `src/asimov_address_map/dependencies.py`, function `resolve` (line 31), and `src/asimov_address_map/silicon.py`, function `fetch_silicon` (line 255).
- [Ref2] `src/asimov_address_map/package.py`, lines 135-136 (package folder must be empty) and lines 283-284 (archive must be new).
- [Ref3] `README.md`, section "Output and provenance" (line 412).
