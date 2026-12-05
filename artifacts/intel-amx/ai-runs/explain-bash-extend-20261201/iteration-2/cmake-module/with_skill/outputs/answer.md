**Purpose (short version)**

`model_selection.cmake` prepares the choice of models that a build of tron (the inference program under test) contains. It turns the user's build switches into an argument list for the Python script `config/model_definitions.py`, and that script does the selection. It also finds a Python interpreter that can run the script.

**Main flow**

CMake compiles nothing itself. It reads this file top to bottom to describe the build (the configure step), and a build tool such as make or ninja compiles later. The top-level `CMakeLists.txt` reads this file once [Ref1].

```
-D switches, models.yaml, models.local.yaml
        |
        v
model_selection.cmake          (this file)
        |  Python path + argument list
        v
config/model_definitions.py    (run by CMakeLists.txt)
        |
        v
selected_models.cmake, selected_generated_plugins.txt
```

1. **Declare the switches.** A user sets each switch with `-DNAME=value` on the `cmake` command line. The switches refer to the model list `config/models.yaml` (YAML is a plain-text format for structured data). Each model in that list has a support level and one or more variants, and each variant carries tags [Ref2].

   | Switch | Default | Effect |
   |---|---|---|
   | `BUILD_ALL_MODELS` | OFF | Select every enabled variant of the models at support level `working` or `production`. Tags are ignored. |
   | `BUILD_EXPERIMENTAL_MODELS` | OFF | Select the variants tagged `test`, `production` or `experimental`. |
   | `BUILD_PRODUCTION_MODELS` | OFF | Select the variants tagged `production`. |
   | `BUILD_TEST_MODELS` | OFF | Select the variants tagged `test`. |
   | `BUILD_INGEST_MODELS` | ON | Keep the models whose C++ code comes from the ingest pipeline (the tools under `ingest/` that generate the C++ code of a model). OFF removes them. |
   | `TRON_INGEST_PLUGIN_BUNDLE` | empty | Path to a ready-made bundle of that generated code. The build then uses the bundle and does not run the ingest pipeline [Ref5]. |
   | `TRON_REQUIRE_ALL_MODEL_TESTS` | OFF | ON stops the configure step when a model-specific test needs a model that is not selected. OFF leaves such a test out. This file only declares the switch, and the test folder reads it [Ref3]. |
   | `DEV_MODEL_CONFIG` | empty | Path to a developer's own YAML file. It replaces the main model list. |

2. **Reject one bad combination.** The configure step stops with an error when a bundle path is given and `BUILD_INGEST_MODELS` is OFF.

3. **Pick the Python interpreter for the script.** The first case that applies is used.
   - Inside a Nix development shell (the environment variable `IN_NIX_SHELL` is set): run `sh -c "command -v python3"`, which asks the shell for the full path of the `python3` that it would start. Stop with an error when there is none.
   - The project's own Python environment exists at `ingest/export/.venv/bin/python3`: use it.
   - Otherwise: let CMake search the machine for a Python 3, and stop with an error when it finds none. This is the only case that honors a path given with `-DPython3_EXECUTABLE=...`.

4. **Check that this Python can read YAML.** Run the chosen interpreter with `-c "import yaml"` (load PyYAML, the Python package that reads YAML files). When the load fails, stop with an error that names the interpreter and three ways to fix it.

5. **Choose the model list.** With `DEV_MODEL_CONFIG` set, the developer's file is the model list. In that case this file also turns off the check that every model named by a test exists in the model list [Ref3]. Without `DEV_MODEL_CONFIG`, the model list is `config/models.yaml` and the check stays on.

6. **Choose the filter.** Only the first switch that is ON counts, in this order: `BUILD_ALL_MODELS`, `BUILD_EXPERIMENTAL_MODELS`, `BUILD_PRODUCTION_MODELS`, `BUILD_TEST_MODELS`.
   - Production and test both ON select the production variants only.
   - No switch ON selects the variants tagged `test`.
   - No switch ON together with a developer file sets no filter by tag or by support level. The enabled variants of that file are selected [Ref4].
   - `BUILD_INGEST_MODELS=OFF` adds one more argument, which removes the models with generated code.

7. **Add the personal override file when it exists.** This file looks for `config/models.local.yaml` (a developer's override file, not tracked by git). When it exists, the script merges it into the model list [Ref4]. This also holds when a developer file is in use. The search is registered with the build tool. A later build then runs the configure step again when the override file appears or disappears.

8. **Register the inputs.** CMake is told to run the configure step again when the model list, the override file or the Python script changes.

This file selects no model and writes no file itself. It sets the Python path, the argument list and the list of input files, and it names two output files in the build folder. Right after reading this file, `CMakeLists.txt` runs the script with these values, and the script writes the two output files [Ref1].

**Note on the version**

This explains the file as checked out in `/home/jhan/workspace/tron` (commit `e6c53ba70a`, 2026-09-23). The remote branch `origin/main`, as last fetched into this clone (commit `d78690dbf6`, 2026-11-26), holds a newer version. That version adds a switch `TRON_CORE_BUILD`, which selects only the variants tagged `core` and comes first in the order of step 6. It also skips the personal override file for a core build and for the tron-host package.

**References**

- [Ref1] `/home/jhan/workspace/tron/CMakeLists.txt:676-695`: reads this file, runs the script, reads the script's output.
- [Ref2] `/home/jhan/workspace/tron/config/models.yaml:1-15`: the support levels and the tags.
- [Ref3] `/home/jhan/workspace/tron/t/model_test_selection.cmake:36-68` and `/home/jhan/workspace/tron/t/README.testing.md:103-120`: the two test switches.
- [Ref4] `/home/jhan/workspace/tron/config/model_definitions.py:432-491` (the filter) and `:318-327` (the merge of the override file).
- [Ref5] `/home/jhan/workspace/tron/ingest/CMakeLists.txt:59-205`: the bundle path replaces the ingest pipeline run.
