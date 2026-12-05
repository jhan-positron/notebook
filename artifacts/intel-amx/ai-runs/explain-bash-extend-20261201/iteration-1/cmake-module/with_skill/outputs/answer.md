## Purpose (short version)

`cmake/model_selection.cmake` decides which models go into a build of tron (the inference program under test). It compiles nothing. It turns the user's build switches into filter arguments for the Python script `config/model_definitions.py`, and it finds a Python interpreter that can run that script.

```
-D switches ─> this file ─> Python path + filter arguments
                                  │
                                  v
registry file ─> model_definitions.py ─> list of selected models
                 (run by CMakeLists.txt)
```

## Words used here

- **Model registry**: `config/models.yaml`, the list of every model that tron can run. Each model has variants (one set of weights each). Each variant carries tags such as `test` or `production` [Ref3].
- **Support level**: how far the work on a model has come. The order is `none`, `typed_fx`, `cpp_plugin`, `working`, `production` [Ref3].
- **Ingest pipeline**: the tool chain that generates the C++ code of a model. Other models have hand-written C++ code [Ref3].
- **PyYAML**: the Python library that reads YAML files. The script needs it to read the registry.
- **Nix**: the package manager that provides the development shell of the project (`nix develop`).

## Main flow

CMake compiles nothing itself. It reads its files once, top to bottom (the configure step), and writes the build files that a build tool (make or ninja) runs later. The top-level `CMakeLists.txt` reads this file through `include()` [Ref2]. The file declares no program and no library. It only sets variables that later files read.

**1. Declare the switches.** The user sets them with `-DNAME=value` on the `cmake` command line. CMake keeps each value in the build folder until the user changes it [Ref1].

| Switch | Default | What it changes |
|---|---|---|
| `BUILD_ALL_MODELS` | off | Include every model with support level `working` or `production`. Tags are ignored. |
| `BUILD_EXPERIMENTAL_MODELS` | off | Include the variants tagged `test`, `production` or `experimental`. |
| `BUILD_PRODUCTION_MODELS` | off | Include the variants tagged `production`. |
| `BUILD_TEST_MODELS` | off | Include the variants tagged `test`. |
| `BUILD_INGEST_MODELS` | on | When off, leave out the models whose C++ code comes from the ingest pipeline. |
| `TRON_INGEST_PLUGIN_BUNDLE` | empty | Path of a folder with ingest-generated C++ code from an earlier build. `ingest/CMakeLists.txt` then uses that code and does not run the ingest pipeline [Ref4]. |
| `DEV_MODEL_CONFIG` | empty | Path of a personal YAML file that replaces the model registry. |
| `TRON_REQUIRE_ALL_MODEL_TESTS` | off | When off, a test whose model is not selected is left out without an error. When on, configuration stops with an error in that case. This file only declares the switch, and `t/model_test_selection.cmake` acts on it [Ref5]. |

**2. Reject one bad combination.** Configuration stops with an error when a bundle path is given and `BUILD_INGEST_MODELS` is off.

**3. Choose the Python interpreter for the script.** The first case that applies is used:

- Inside the Nix shell (the environment variable `IN_NIX_SHELL` is set): ask the shell for the full path of the first `python3` on `PATH`. Configuration stops with an error if there is none. A `Python3_EXECUTABLE` value saved earlier is ignored here on purpose.
- Else, if `ingest/export/.venv/bin/python3` exists (the Python virtual environment of the ingest pipeline): use it.
- Else: locate a Python 3 interpreter on this machine, and stop with an error if it is missing. Only this case uses `-DPython3_EXECUTABLE=...`.

The comment in the file gives the reason for the Nix case. Inside Nix, ninja runs through a Python wrapper. A program that ninja starts can then find another Python first, one without PyYAML.

**4. Test that interpreter.** CMake starts the chosen Python once and lets it load PyYAML. Configuration stops with an error if the load fails. The error names the interpreter and three fixes: enter `nix develop`, run `make ingest-deps`, or install PyYAML.

The shell command of step 3 and the Python start of step 4 run during the configure step, not during the build.

**5. Build the filter arguments** (the list `TRON_MODEL_FILTER_ARGS`), in four parts:

- **Registry.** `--registry` gets the `DEV_MODEL_CONFIG` file when one is set, and `config/models.yaml` otherwise. A personal file also turns off one check: that every model named by a test exists in the registry [Ref5].
- **Profile.** Only the first switch that is on is used, in this order: all, experimental, production, test. The switches do not combine. With production and test both on, only the `production` tag is used. When no switch is on, the build takes the variants tagged `test`. One exception: with a personal registry file and no switch, no tag filter is set. Every enabled variant of that file is then included [Ref3].
- **Ingest.** `--exclude-ingest` is added when `BUILD_INGEST_MODELS` is off.
- **Local overrides.** `--local config/models.local.yaml` is added when that file exists. It is a personal file, not tracked by git, that adds models or changes fields on top of the registry [Ref3]. CMake repeats this existence check at every build (`file(GLOB ... CONFIGURE_DEPENDS)`). So CMake configures again when the file appears or disappears.

**6. Register the inputs.** CMake is told to run the configure step again when the active registry file, the local file or `model_definitions.py` changes.

**7. After this file.** Right after the `include()`, the top-level `CMakeLists.txt` runs the script with these arguments. The script writes the selected models into two files in the build folder: `selected_models.cmake` and `selected_generated_plugins.txt`. The CMake files under `src/tron`, `ingest` and `t` use the same variables [Ref2].

## References

All statements come from reading these files in `/home/jhan/workspace/tron` (branch `main`, commit `e6c53ba70a` of 2026-09-23). No CMake run was made. A newer `main` can differ.

- [Ref1] `cmake/model_selection.cmake`: switches, lines 3 to 16. Bundle check, lines 28 to 31. Python choice, lines 33 to 59. PyYAML test, lines 61 to 75. Filter arguments, lines 77 to 119. Re-configure inputs, lines 121 to 129. The switches are `option()` and `set(... CACHE ...)` entries. CMake stores such values in `CMakeCache.txt` of the build folder (CMake manual, commands `option` and `set`).
- [Ref2] `CMakeLists.txt`, lines 676 to 695: the `include()` of this file and the run of the script. Other users of the variables: `src/tron/CMakeLists.txt`, `ingest/CMakeLists.txt`, `t/CMakeLists.txt`.
- [Ref3] `README.models.md`, lines 29 to 58 (support levels, tags, ingest), lines 66 to 107 (local overrides), lines 149 to 165 (order of the profile switches, personal registry file). The filter itself: `config/model_definitions.py`, function `filter_models`, lines 432 to 491.
- [Ref4] `ingest/CMakeLists.txt`, lines 39 to 41 (nothing is done when `BUILD_INGEST_MODELS` is off) and lines 59 to 205 (use of the bundle).
- [Ref5] `t/model_test_selection.cmake`, lines 42 to 65, and `t/README.testing.md`, lines 105 to 120.
