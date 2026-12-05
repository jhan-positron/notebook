**Purpose (short version)**

This Makefile (the instruction file of `make`, a build tool) gives six commands for the asimov-address-map repository. The commands fetch and check the hardware input package, build the address-map package from it, unpack that package, delete the outputs, and run the tests.

Two terms:

- Hardware input package: `asimov-rdl.tar.gz`, an archive with the register descriptions of the Asimov chip. The Asimov hardware repository publishes it.
- Address-map package: `asimov-address-map.tar.gz`, an archive of generated C/C++ headers, HTML pages and CMake files. Firmware and OS projects use it.

**Main flow**

Make reads three settings before it runs any command [Ref1]:

- Make finds the folder that holds this Makefile. Every command runs from that folder. `make -f <path>/Makefile ...` from another directory gives the same result.
- The Python command is `uv run python`. uv is a tool that runs Python with the exact package versions that the project records. `PYTHON=<command>` replaces it.
- There are three output locations:

  | Variable | Meaning | Default |
  |---|---|---|
  | `ADDRESS_MAP_PACKAGE` | the address-map package | `build/asimov-address-map.tar.gz` |
  | `ADDRESS_MAP_PACKAGE_DIR` | the folder of generated files | `build/platform` |
  | `ADDRESS_MAP_INSTALL_DIR` | the unpack folder | `install` |

  Make uses a variable only when you give it on the make command line, for example `make package ADDRESS_MAP_PACKAGE=/tmp/am.tar.gz`. An environment variable of the same name is ignored. Each value passes through the helper `_am_path`. The helper keeps an absolute path, puts a relative path under the Makefile's folder, and stops make with an error on an empty value.

The usual order of the commands, with the default paths:

```
hardware input package (asimov-rdl.tar.gz)
   |  make deps      find or download it, then verify it
   v
build/deps/asimov-rdl.tar.gz
   |  make package   generate the files, then pack them
   v
build/platform/  and  build/asimov-address-map.tar.gz
   |  make install   unpack the archive
   v
install/asimov-address-map/<version>/
```

The six commands (make calls them targets), in file order [Ref1]:

- `make deps` runs `depends/resolve-deps.py`. `make` without a name runs the same command, as `deps` is the first one in the file.
  - The program checks that git, `manifest.yaml` and `silicon.lock.json` name the same hardware revision (one commit of the Asimov hardware repository). `silicon.lock.json` is the lock file. It records the exact revision and the file hashes.
  - Then the program finds the hardware input package. It takes the path in the environment variable `ASIMOV_SILICON_DIR` when that is set. Otherwise it takes the cached file `build/deps/asimov-rdl.tar.gz`. Otherwise it downloads the locked release to that path with `gh` (the GitHub command-line tool).
  - It verifies the package against the hashes in the lock file [Ref2].
- `make deps-check` runs the same program with `--check`. It makes the same checks and never downloads. It passes when no local copy of the input exists [Ref2].
- `make package` runs the `build` command of the repository's Python tool. The command gets the hardware input in the same way as `make deps`. It writes the generated files to the folder of generated files, and it packs them into the address-map package.
  - It fails when files that git tracks have uncommitted changes, when the folder of generated files is not empty, or when the package file already exists [Ref3]. I read this in the code and did not run it.
  - So run `make clean` before a second `make package`.
- `make install` creates the unpack folder, with missing parent folders, and unpacks the address-map package into it. The files go to `install/asimov-address-map/<version>/` [Ref3]. `<version>` is the release version, or `dev-` plus the first 12 characters of the commit hash.
  - This command does not build the package. Make stops with an error when the package file is missing. Run `make package` first, or put a downloaded package at that path.
- `make clean` **deletes** the three output locations, files and whole folder trees (`rm -rf`). It does not ask for confirmation.
  - Before it deletes, it computes the full path of each of the three locations, with symbolic links and `..` parts replaced. Each full path must be `build`, `install`, or a path inside one of them, in the Makefile's folder.
  - When one path is elsewhere, it prints "Refusing to clean outside build/ or install/" and stops with a failure. Nothing is deleted then. You must delete such an output yourself.
  - With the default paths, the rest of `build/` stays. The cached input `build/deps/asimov-rdl.tar.gz` stays too.
- `make test` runs the tests of the repository with pytest (a Python test runner).

**References**

All paths are under `/home/jhan/dev/asimov-address-map`, at commit `2fdecd6`.

- [Ref1] `Makefile`: lines 3 to 11 (settings and the helper `_am_path`), lines 13 to 42 (the six commands).
- [Ref2] `src/asimov_address_map/dependencies.py`, lines 31 to 52 (function `resolve`), and `src/asimov_address_map/silicon.py`, lines 255 to 272 (the download with `gh`).
- [Ref3] `src/asimov_address_map/cli.py`, lines 66 to 80 (the `build` command). `src/asimov_address_map/package.py`, lines 135 to 136 and 283 to 284 (the outputs must be new). `src/asimov_address_map/provenance.py`, line 85 (no uncommitted changes) and lines 110 to 118 (the top folders of the archive).
