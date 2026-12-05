---
name: tron-test-mutation-recipe
description: "How to run a mutation check of a tron header against one unit test in about 50 s per mutant, without a rebuild of libtron and without a change of the build tree; scripts in exec/pr5666-review-20261130"
metadata:
  type: reference
---

Used on 2026-11-30 for tron PR 5666 (reviewer: "verify that removing either production placement makes that check
fail"). Scripts: `intel-AMX/exec/pr5666-review-20261130/mutants.sh` and `make_mutant.py` (run inside the container
claude-dev on sw-dev-01, see [[sw-dev-01-tron-build-container]]).

Method:
- A change of a header such as `h/tron/models/self_attention.hpp` makes ninja recompile most of libtron (about 10
  minutes with 8 CPUs). A unit test such as `t_amx_dispatch_dtype` compiles its kernels inside its own source
  file, because its model types exist nowhere else. So one mutant needs one compile of that source file and one
  link.
- Take both commands from `ninja -C gen -t commands <test>`. Put the mutated header into a folder of its own and
  add `-I<that folder>/h` right after the compiler name, so it is found first. Send the object and the dependency
  file to the mutant folder, and link under another output name inside `gen/` (the run path of the test uses
  `$ORIGIN`). Remove the binary after the run.
- `make_mutant.py` stops when the text of a mutant is not found exactly once. A control run with the unchanged
  header must pass, or the method is wrong.
- Precondition, check it with `nm --defined-only`: no library and no shared object file of the test program
  defines the template instances that the test compiles. On 2026-11-30 libtron.a had no instance of the attention
  kernel (the model objects are separate libraries).
- Cost: 50 s per mutant, 4 at a time, 8 mutants in under 2 minutes.

Two facts about the result that are easy to get wrong:
- With one of two page-aligned locals reverted, the frame stays page-aligned. The reverted array then has a
  constant wrong offset. It does not follow the stack pointer. A test must compare with the expected offset, not
  only test for movement.
- A test that reads a value through a macro-gated probe needs one check that fails without the macro (here
  `REQUIRE(reports != 0)`). The mutant "nomacro" compiles the test without the define and shows it.

Related: [[amd-fix-execution]], [[changes-need-system-tests]].
