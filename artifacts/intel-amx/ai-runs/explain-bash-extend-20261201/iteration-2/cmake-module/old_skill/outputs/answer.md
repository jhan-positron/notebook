**Purpose**

`cmake/model_selection.cmake` prepares the choice of which models are compiled into tron (the inference program). It determines a Python interpreter, a model list file and filter flags, and the main build file then runs the script `config/model_definitions.py` with them to pick the models [Ref1].

**Main flow**

The file is written in CMake (the tool that sets up the tron build), not in shell. Its commands run once from top to bottom each time CMake configures the build (the setup step before any compile).

1. Declare eight build switches. A user sets one with `-DNAME=value` on the `cmake` command line. All are off or empty by default, except `BUILD_INGEST_MODELS`, which is on. The steps below name each switch where it takes effect.
2. Stop with an error if `TRON_INGEST_PLUGIN_BUNDLE` (the path to a prebuilt bundle of ingest plugins) is set while `BUILD_INGEST_MODELS` is off.
3. Choose the Python interpreter for the script:
   - Inside a Nix shell (the developer environment that the repository defines, marked by the environment variable `IN_NIX_SHELL`), ask the shell for the first `python3` on `PATH` (the list of folders searched for programs). Stop with an error if none is found. A `Python3_EXECUTABLE` setting is ignored in this case.
   - Otherwise, use `ingest/export/.venv/bin/python3` if that file exists. It is the Python of the ingest pipeline (the tool chain that turns a PyTorch model into a tron C++ plugin).
   - Otherwise, let CMake search the machine for any Python 3.
4. Run that Python once with `import yaml` as a test. Stop with an error if the test fails. The script needs PyYAML (the Python library that reads YAML files). The error message names the interpreter and three ways to fix it.
5. Choose the registry (the YAML file that lists the models):
   - If `DEV_MODEL_CONFIG` names a developer's own file, that file replaces the repository registry. The check that every model test names a registered model is then switched off [Ref3].
   - Otherwise, use `config/models.yaml` and keep that check on.
6. Add one model filter, which the script applies later [Ref2]. CMake checks the rows from top to bottom and uses the first row that applies. Two switches are never combined.

   | Switch that is on | Models kept |
   |---|---|
   | `BUILD_ALL_MODELS` | support level (the maturity grade in the registry) `working` or `production` |
   | `BUILD_EXPERIMENTAL_MODELS` | tagged `test`, `production` or `experimental` |
   | `BUILD_PRODUCTION_MODELS` | tagged `production` |
   | `BUILD_TEST_MODELS` | tagged `test` |
   | none, repository registry | tagged `test` |
   | none, developer file | no filter, all of that file |

7. If `BUILD_INGEST_MODELS` is off, add a flag that drops the models whose code the ingest pipeline generates.
8. Look for `config/models.local.yaml` (an optional personal file that the script merges over the registry [Ref2]). If it exists, add it to the flags. The lookup also makes CMake configure again when this file is created or deleted later.
9. Tell CMake to configure again whenever the registry in use, the local file or the script changes.

The module writes no file. It leaves variables for the rest of the build: the interpreter, the filter flags, the list of registry files, and the paths of two output files that the script writes afterwards [Ref1]. `TRON_REQUIRE_ALL_MODEL_TESTS` is only declared here, and the test selection file acts on it [Ref3].

**References**

- [Ref1] `/home/jhan/workspace/tron/CMakeLists.txt:676-695`
- [Ref2] `/home/jhan/workspace/tron/config/model_definitions.py:318-326` (merge of the local file) and `432-491` (filters)
- [Ref3] `/home/jhan/workspace/tron/t/model_test_selection.cmake:42-63`
