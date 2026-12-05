## Short version

This file is a small stand-alone test project. It is not part of the build of tron (the inference program under test). It runs tron's real "which models does this test need" steps on one made-up test named `t_example`, and it writes the result to text files that a Python unit test reads.

I read the files and did not run anything.

## Words used here

- **CMake**: the tool that reads `CMakeLists.txt` and prepares a build. This first step is called "configure".
- **Target**: one thing that CMake can build, for example a test program.
- **Slug**: the short name of a model, for example `llama-3-8b-host`.
- **Known slugs**: every model name in the model registry (`config/models.yaml`).
- **Selected slugs**: the known models that this build includes.
- **Compile definition**: a `NAME=value` setting passed to the C++ compiler, here `ENABLE_MIXTRAL=1`.

## Purpose

The file is a runnable example of the model rules of `add_catch_test()` (the function that registers a C++ test in tron's test folder) [Ref1]. A test declares the models it uses, and CMake decides from that list whether to build the test. The Python test `config/test_model_definitions.py` configures this project with different inputs and checks the output files [Ref6].

## Main flow

```
5 inputs -> register t_example -> audit source -> registration.txt
```

1. **Project.** It declares a project with no programming language, so CMake does not look for a compiler.
2. **Run counter.** It appends the line `configured` to `configure-runs.txt` in the build folder. A test counts these lines to see whether a later build ran configure again.
3. **Input check.** It stops with an error unless the caller passed all five inputs:
   - the tron source folder
   - a Python interpreter
   - the selected slugs
   - the known slugs
   - the on/off switch `TRON_DECLARE_REQUIRED_MODEL`
4. **Switches.** It turns slug validation on, so an unknown slug stops configure. It turns "require all model tests" off, so a model that is not selected removes the test and does not stop configure.
5. **Helpers.** It loads two helper files from the tron source folder. Loading the first one also checks 14 built-in model names against the known slugs, so the caller's known list must contain them [Ref2].
6. **Registration.** It registers `t_example` with the source file `model_contract_example.cpp` and three kinds of model declaration [Ref3]:
   - **Required** (`llama-3-8b-host`): when this model is not selected, the whole test is left out. Setting `TRON_DECLARE_REQUIRED_MODEL` to off empties this list.
   - **Optional** (`mixtral-8x7b-instruct-v0.1-host`): when this model is selected, the call returns the compile definition `ENABLE_MIXTRAL=1`.
   - **Reference** (`qwen-2.5-32b-it-fast`): the source only mentions this name. It must be a known slug, and it never decides whether the test is built.
7. **Target.** When the registration says the test is enabled, it creates an empty target named `t_example`. The target builds nothing and stands for the real test program.
8. **Audit.** It writes the declarations and the known slugs to two files in the build folder, then runs `config/check_test_model_requirements.py` [Ref4]. That script reads the quoted strings of the source file. It fails when a string is a known slug that the test did not declare [Ref5]. A failure stops configure with "Test model requirement audit failed".
9. **Result file.** It writes `registration.txt` with two lines: `target=created` or `target=omitted`, and `definitions=` followed by the returned compile definitions.

## What the Python test expects

The source file names all three models [Ref7]. The optional model is selected in all three cases [Ref6].

| Required model selected | Required model declared | Expected result |
|---|---|---|
| yes | yes | configure passes, `target=created`, `definitions=ENABLE_MIXTRAL=1` |
| no | yes | configure passes, `target=omitted` |
| yes | no | configure fails in the audit, before `registration.txt` is written |

A fourth test changes the time stamp of the source file and then builds. It expects `configure-runs.txt` to still hold one line, which means the build did not run configure again [Ref6].

## References

- [Ref1] `/home/jhan/workspace/tron/t/testdata/model-registration/CMakeLists.txt:1-58`
- [Ref2] `/home/jhan/workspace/tron/t/model_test_selection.cmake:19-34` and `:186-189`
- [Ref3] `/home/jhan/workspace/tron/t/catch_model_registration.cmake:13-38`
- [Ref4] `/home/jhan/workspace/tron/t/model_requirement_audit.cmake:52-99`
- [Ref5] `/home/jhan/workspace/tron/config/check_test_model_requirements.py:191-207`
- [Ref6] `/home/jhan/workspace/tron/config/test_model_definitions.py:1694-1738` and `:1822-1913`
- [Ref7] `/home/jhan/workspace/tron/t/testdata/model-registration/model_contract_example.cpp:1-3`