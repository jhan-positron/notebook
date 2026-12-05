# Block search of tron PR 5022 on the AMD CPU (third front), record

The task text of jhan (2026-12-02), verbatim: "The thought: Binary search of PR5022 code changes and identify the
smallest change causing the regression."

## Short version

jhan asked on 2026-12-02 for the smallest set of code changes of tron PR 5022 that reproduces the decode perf loss
of Muse Glimmer on the AMD CPU. The runs on andoria-07 show that the whole loss (−2.7 %) needs two changes together,
the gate line (1 code line) and a second thread-local buffer (2 code lines), and that both act by moving the stack
data. This work does not answer why the loss shows on the AMD CPU and not on the Intel CPU.

More detail:

- The second buffer alone gives −1.21 % (about 45 % of the loss). The gate line alone gives none. The other three
  code changes of the PR add no loss that the test can show.
- Revert runs (2026-12-03, the test of the task text): the PR without the two changes gives +0.10 %. Without block
  3, block 4 or block 5 alone the PR keeps its loss (−2.96 %, −3.59 % and −3.01 % against the reference). In 4 more
  passes none of these three builds was faster than every one of four copies of the PR build. Block 2 was not taken out as
  a whole.
- Copies of one build differ, with no known cause: two copies of the PR build by 0.86 % in the passes 501 to 504 and
  by 0.60 % over the 8 passes 501 to 508. Four copies span 0.51 % in the passes 505 to 508, and the memory node of
  the copy does not explain it. So these runs cannot show an effect of a block below about 0.9 %.
- Extra runs that jhan did not ask for moved the same builds to other stack places with a C library setting. At
  the fast place the whole PR gives −0.05 %. At the slow place the commit before the PR gives −3.40 % with no code
  change.
- Test of jhan of 2026-12-04: the PR with `return false` in the gate function `shape_ok` still loses 1.40 % and 1.07 %
  against the commit before the PR (two copies of the build). The desk read shows that the second buffer stays in the
  build. So the build keeps the stack place of the PR without the gate line. Without the three explicit
  instantiations for 16 heads the build has one buffer and gives −0.22 % ("stable"). Section "Test of jhan of
  2026-12-04".
- This file is the record: what was built, what was predicted before each run, what ran on andoria-07, and what
  the runs showed. The section "Results" holds the tables and the reading. The section "State" holds every step
  with its time.

## Words used here

- tron: the inference program under test. rinzler: its production server.
- PR 5022: the tron change "AMX attention: serve kv_mul 16 (Muse Glimmer) with a group_heads template parameter",
  merge commit `67a380d9c0`. AMX is an Intel instruction set for matrix products. An AMD CPU does not have it.
- Commit before PR 5022: `1a7e0b637e`.
- Nightly build (all models): the rinzler of a nightly tron package (preset `deb`, all production models).
  Nov 25 = commit `73ab189135` (last normal rates). Nov 26 = commit `d78690dbf6` (first low rates).
- Our build (2 models): a rinzler that we built with a registry of two models (Muse Glimmer 30B, llama-3.1-8b).
- Decode perf: decode tokens per second per user, mean over the generated tokens 896 to 1024 (the read-out of the
  nightly test).
- Cell G: Muse Glimmer on 4 FPGA cards per engine, 2 engines, 8 users, prompt length 1024 tokens, 1536 generated
  tokens. Engine: one rinzler process with its own cards. Pass: every arm runs once. Arm: one build with its
  environment.
- TLS block: thread-local storage, a memory block that every thread gets at the top of its stack. Its size is a
  property of the build (program header PT_TLS).
- Attention kernel: the compiled function `apply_page_range` of one model shape. Frame: the stack memory of one
  call of it. `s_pages`: the score array of one KV page (a 64-token block of stored keys and values). `dot_q`: the
  copy of the query vectors that the dot products read. Both arrays lie in the frame.
- Offset: an address modulo 4,096 bytes (one memory page).
- glibc setting: `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>` (512 by default). More bytes move every
  stack frame of every thread down by the difference.
- Way A (jhan's choice of 2026-12-02): every one of our builds (2 models) runs with the glibc setting 3,968. That
  moves its stacks down by 3,456 bytes, which is the difference of the TLS blocks of a nightly build (all models)
  and of our build (2 models) at commit `d78690dbf6` (19,968 against 16,512 bytes, both rounded up to 64).
- Gate line: the line `shape_ok` in `h/tron/kernels/amx_attn_iface.hpp`. It decides at compile time which model
  shapes get the AMX branch compiled into their attention kernel. PR 5022 made it accept kv_mul 16 (the shape of
  Muse Glimmer; kv_mul = query heads per KV head). The compiler evaluates the line. It leaves no function, no call
  and no instruction in a build (section "Check of the compiled builds").
- Second thread-local buffer, also "second `P`": the second copy of the buffer `P` (2,048 bytes) of
  `weights_times_v_128x4` (`src/tron/kernels/amx_attn.cpp`). `P` is declared once, inside that function. PR 5022
  made the function a template, and the compiler now compiles it twice, for 4 and for 16 heads. Each compiled
  function has its own `P`. No line of the PR declares a second buffer.

## Rules of this work (from jhan, 2026-12-02)

- No test on an Intel machine.
- The changed code does not run on the AMD CPU, so a build only has to compile and start.
- A result of two blocks is fine. The goal is the smallest set of code changes that reproduces the problem.
- Test machine: andoria-07 (Bret Craig confirmed through jhan that the machine is free for us).
- Wording: a compiled rinzler is a "build" with a qualifier, never a "file".

## The code changes of PR 5022 that reach rinzler

| Block | Files | What changed |
|---|---|---|
| 1 gate line | `amx_attn_iface.hpp` | `shape_ok` accepts kv_mul 16 beside kv_mul 4 |
| 2 kernels as templates | `amx_attn_iface.hpp`, `amx_attn.cpp`, call sites in `self_attention.hpp` | the three AMX kernels get a `group_heads` parameter, with instantiations for 4 and 16; the buffer `P` exists twice |
| 3 transpose | `amx_attn_transpose.hpp` (new), `amx_attn.cpp` | the transpose of the scores moved to a header and serves 4 or 16 rows |
| 4 no zero fill | `self_attention.hpp` | `s_pages` of the AMX page function is no longer zero-filled |
| 5 view in place of a copy | `self_attention.hpp` | the PV step reads the kernel output through a view, without `memcpy` |

Tests, documents and comments of the PR are not in rinzler.

### Every changed code line of the PR, sorted into the blocks (2026-12-03, tool `block-map.py`)

jhan asked on 2026-12-03 03:57 UTC for the list of all product code changes of the PR in blocks.

`block-map.py` reads the diff of the PR commit (`git show -U0 67a380d9c0`). It stops when a changed code line of a
product file lies in no block, or in two blocks. A product file is a file that is compiled into rinzler. A code line
is a changed line that is not blank and not a comment. The output is `code/blocks.json` and `code/blocks.md`. The
three tables below are copies of `code/blocks.md`.

- The PR changes 12 files. It adds 608 lines and removes 270 lines.
- 5 of the 12 files are product files. The other 7 files are tests, documents and the list of the tests.
- In the product files the PR adds 120 code lines and removes 51 code lines. The other changed lines of these files
  are comments or blank lines (133 added, 107 removed).
- The build file `src/tron/CMakeLists.txt` changed in comments only.
- Every one of the 171 changed code lines lies in exactly one of the 5 blocks.
- No line of the PR declares a second buffer. The line that declares the buffer `P` (line 198 of `amx_attn.cpp`) is
  unchanged. The function around it became a template (block 2), and the PR has it compiled for 4 and for 16 heads.
  Each compiled function has its own `P`.

| File of the PR | Lines added | Lines removed | Kind |
|---|---|---|---|
| `README.ci.md` | 14 | 7 | document |
| `changelog.d/5022.changed.md` | 1 | 0 | document |
| `config/test-benchmarks.json` | 2 | 2 | list of the benchmark tests |
| `h/tron/kernels/amx_attn_iface.hpp` | 89 | 71 | product code |
| `h/tron/kernels/amx_attn_transpose.hpp` | 94 | 0 | product code (new file) |
| `h/tron/models/self_attention.hpp` | 28 | 27 | product code |
| `src/tron/CMakeLists.txt` | 9 | 5 | build file of the product |
| `src/tron/kernels/amx_attn.cpp` | 33 | 55 | product code |
| `t/CMakeLists.txt` | 11 | 3 | build file of the tests |
| `t/t_amx_dispatch_dtype.cpp` | 150 | 41 | test |
| `t/t_amx_numerics.cpp` | 173 | 57 | test |
| `t/t_llama_unit.cpp` | 4 | 2 | test |

| Product file | Code lines added | Code lines removed | Comment or blank lines added | Comment or blank lines removed |
|---|---|---|---|---|
| `h/tron/kernels/amx_attn_iface.hpp` | 17 | 4 | 72 | 67 |
| `src/tron/kernels/amx_attn.cpp` | 22 | 35 | 11 | 20 |
| `h/tron/kernels/amx_attn_transpose.hpp` | 67 | 0 | 27 | 0 |
| `h/tron/models/self_attention.hpp` | 14 | 12 | 14 | 15 |
| `src/tron/CMakeLists.txt` | 0 | 0 | 9 | 5 |
| all 5 product files | 120 | 51 | 133 | 107 |

| Block | Code lines added | Code lines removed | Changed code lines: file, lines of the PR (lines of the commit before) | What the lines do |
|---|---|---|---|---|
| 1 gate line | 7 | 1 | `amx_attn_iface.hpp` 136-138 | new constant `GROUP_HEADS_16` with its compile-time check |
|  |  |  | `amx_attn_iface.hpp` 150-152 | new function `group_heads_ok`: true for 4 and for 16 heads |
|  |  |  | `amx_attn_iface.hpp` 160 (before: 150) | `shape_ok` uses `group_heads_ok` in place of `== GROUP_HEADS_4` (the gate line itself). The compiler evaluates both forms, and neither leaves a call in a build. |
| 2 kernels as templates | 37 | 13 | `amx_attn_iface.hpp` 142-143 | two type names for the K plane and the V plane, used by the kernel declarations |
|  |  |  | `amx_attn_iface.hpp` 197-198 | `pack_q_group_128x4` is declared as a template |
|  |  |  | `amx_attn_iface.hpp` 237-239 (before: 222) | `qk_rowmajor_128x4` is declared as a template |
|  |  |  | `amx_attn_iface.hpp` 251-253 (before: 234-235) | `weights_times_v_128x4` is declared as a template |
|  |  |  | `amx_attn.cpp` 124-125 | `pack_q_group_128x4` is defined as a template |
|  |  |  | `amx_attn.cpp` 130 (before: 135) | its loop runs over `group_heads` in place of 4 |
|  |  |  | `amx_attn.cpp` 144-146 (before: 149) | `qk_rowmajor_128x4` is defined as a template |
|  |  |  | `amx_attn.cpp` 183-185 (before: 218-219) | `weights_times_v_128x4` is defined as a template. Its buffer `P` (line 198, unchanged) is a thread_local inside the function, so it now exists once per head count |
|  |  |  | `amx_attn.cpp` 199 (before: 233) | its loop runs over `group_heads` in place of 4 |
|  |  |  | `amx_attn.cpp` 245-254 | the three kernels are compiled for 4 and for 16 heads (6 explicit instantiations). The statement at the lines 253 to 254 creates the 16-head PV kernel, and with it the second buffer `P`. |
|  |  |  | `self_attention.hpp` 1693-1696 (before: 1697-1698) | the call of `pack_q_group_128x4` passes the head count |
|  |  |  | `self_attention.hpp` 1764-1766 (before: 1764-1765) | the call of `qk_rowmajor_128x4` passes the head count |
|  |  |  | `self_attention.hpp` 1792 (before: 1791) | the call of `weights_times_v_128x4` passes the head count |
| 3 transpose in a header | 69 | 30 | `amx_attn.cpp` 14 | include of the new header |
|  |  |  | `amx_attn.cpp` (before: 58-59, removed) | constant `TILE_FP32S` with its check leaves the file (it moved to the new header) |
|  |  |  | `amx_attn.cpp` 180 (before: 186-215) | the transpose loop is replaced by one call of `transpose_scores<group_heads>` |
|  |  |  | `amx_attn_transpose.hpp` 1-94 | new file: `transpose_scores<group_heads>` and its helper `store_transposed_rows<lane>` |
| 4 no zero fill | 2 | 1 | `self_attention.hpp` 1758-1759 (before: 1757) | `s_pages` of the AMX branch becomes an array of rows without the zero fill |
| 5 view in place of a copy | 5 | 6 | `self_attention.hpp` (before: 7, removed) | `#include <cstring>` is removed |
|  |  |  | `self_attention.hpp` 1799-1801 (before: 1798-1800) | a view `row` on the kernel output replaces the copy `scratch` |
|  |  |  | `self_attention.hpp` 1804 (before: 1803) | first use of the view |
|  |  |  | `self_attention.hpp` 1807 (before: 1806) | second use of the view |

## Desk read of the existing builds (2026-12-02, before any run)

Tools: `tls_read.py` (TLS block), `kernel-pair.py` (kernel symbol, frame, array places). Raw output:
`tls-sizes-20261202.txt`.

| Build | TLS block (bytes) | Kernel frame (bytes) | `s_pages` at frame byte | `dot_q` at frame byte |
|---|---|---|---|---|
| our build (2 models), commit before PR 5022 | 14,449 | 9,408 | 576 | 5,248 |
| our build (2 models), PR 5022 | 16,497 | 13,824 | 1,472 | 9,664 |
| nightly build (all models), Nov 25 | 17,809 | 9,408 (from the stored listing of commit `73ab189135`) | 576 | 5,248 |
| nightly build (all models), Nov 26 | 19,921 | 13,824 (from the stored listing of commit `d78690dbf6`) | 1,472 | 9,664 |

Rule for the stack pointer inside the kernel (rinzler, Muse Glimmer, glibc 2.35, measured in the earlier work):
stack pointer offset = (64 − TLS rounded up to 64 − (setting − 512) − frame) modulo 4,096.
Array offset = (stack pointer offset + frame byte) modulo 4,096.

## End-point check

Question: do our builds (2 models) of the commit before PR 5022 and of PR 5022 show the nightly loss, when they
run at the stack position of the nightly builds (all models)? Without that, a search with our builds is not valid.

Arms (cell G, 4 counted passes 101 to 104, 4 rounds per run, random arm order per pass, no measurement tool):

| Arm | Build | glibc setting |
|---|---|---|
| x | nightly build (all models), Nov 25 | default (512) |
| y | nightly build (all models), Nov 26 | default (512) |
| C | our build (2 models), commit before PR 5022 | 3,968 |
| D | our build (2 models), PR 5022 | 3,968 |

### Predicted places (written 2026-12-02 22:29 UTC, before the runs)

| Arm | Stack pointer offset | `s_pages` offset | `dot_q` offset |
|---|---|---|---|
| x | 1,472 | 2,048 | 2,624 |
| y | 3,136 | 512 | 512 |
| C | 1,408 | 1,984 | 2,560 |
| D | 3,136 | 512 | 512 |

Arm C lies 64 bytes below arm x. The TLS block of the nightly builds (all models) grew by 2,112 bytes over the six
commits of the range, and the TLS block of our builds (2 models) grew by 2,048 bytes. One setting for all of our
builds therefore matches the nightly build of Nov 26 exactly and the nightly build of Nov 25 within 64 bytes.

### Predicted results (written 2026-12-02 22:29 UTC, before the runs)

The decision rule is the one of the earlier work (`analyze.py`): the 97.5 % confidence interval of the mean paired
difference over the passes. "Loss": the whole interval is below −0.85 % (half of the nightly loss of 1.7 %).
"No loss of the nightly size": the whole interval is above −0.85 %. "Open" otherwise, then 4 more passes, once.

| Pair | Prediction | Source of the prediction |
|---|---|---|
| x to y | −2.9 to −3.4 % decode perf, "loss" | two stored tests on andoria-07: −2.87 % and −3.41 % |
| C to D | −2.5 to −3.4 % decode perf, "loss" | hypothesis: at this stack position PR 5022 carries the whole loss; stored single runs of our builds of `73ab189135` and `d78690dbf6` with a sampler point the same way |
| y to D | inside ±0.85 % ("stable") | stored single runs: our build of `d78690dbf6` at 3,968 gave 76.51 against 76.56 tokens per second |
| x to C | inside ±0.85 % ("stable") | same place within 64 bytes, same kernel |

If the pair C to D shows no loss, Way A is not valid for the commits a and b. Then the search stops and the result
goes to jhan.

## The three builds of the search

All three are our builds (2 models) of the commit before PR 5022 (`1a7e0b637e`) plus patch files. No commit was
made in the tron repository: `build-swdev.sh` applies the patches to a work tree and keeps the difference beside
the build record (`exec/results/pr5022-bisect-20261202/build/build-<s|t|u>.diff`).

| Build | Patches | Meaning | Staged as | sha256 of rinzler (first 16) |
|---|---|---|---|---|
| S | `patches/gate-line.patch` | the gate line alone: `shape_ok` accepts kv_mul 16 (1 code line) | `swdbuild.s-1a7e0b63` | `891c56b0df0fb469` |
| T | `patches/second-tls-buffer.patch` | a second thread-local buffer alone: 2,048 bytes, aligned to 64, beside `P` (2 code lines) | `swdbuild.t-1a7e0b63` | `075a6d8693856d46` |
| U | both patches | both changes | `swdbuild.u-1a7e0b63` | `3fef38c9aaa1e966` |

Builds S and T were built from clean trees (801 s and 781 s, 4 jobs each). Build U was built in the tree of build
S after the second patch (17 s).

The kernels of build S on an AMX machine would give wrong results for Muse Glimmer (the kernels of that commit
serve 4 heads). The build is for the AMD CPU only, where the AMX page code never runs (the function
`apply_dense_amx_page`, which serves one KV page with the AMX kernels).

### Desk read of the three builds (2026-12-02 22:47 UTC, before any run; tools `frame-read.py`, `kernel-pair.py`)

| Build | TLS block (bytes) | Kernel frame (bytes) | `s_pages` at frame byte | `dot_q` at frame byte | Kernel instructions |
|---|---|---|---|---|---|
| commit before PR 5022 (arm C) | 14,449 | 9,408 | 576 | 5,248 | 1,771 |
| S, gate line alone | 14,449 | 13,824 | 1,472 | 9,664 | 2,328 |
| T, second buffer alone | 16,497 | 9,408 | 576 | 5,248 | 1,771 |
| U, both | 16,497 | 13,824 | 1,472 | 9,664 | 2,328 |
| PR 5022 (arm D) | 16,497 | 13,824 | 1,472 | 9,664 | 2,316 |

What the desk read shows, with no run:

- The gate line alone gives the whole frame growth of PR 5022 (9,408 to 13,824 bytes, +4,416) and the array
  places of the PR build. Before this build that was a reasoned hypothesis.
- The second buffer alone gives the whole TLS growth of PR 5022 in our builds (14,449 to 16,497 bytes, +2,048).
- The kernel of build T equals the kernel of the commit before PR 5022 in all 1,771 instructions. The kernel of
  build U equals the kernel of build S in all 2,328 instructions.
- The kernel of build U is not the kernel of the PR build. The dot-product block is equal (23 instructions). The
  loop per key token has 208 against 207 instructions. Over the whole kernel 300 lines differ at the loosest
  masking level, most of them in the AMX page path, which does not run on the AMD CPU. Build U still zero-fills
  `s_pages` of the AMX page function (1 `memset` call) and copies the PV output; PR 5022 removed both.

### Predicted places of the search arms (written 2026-12-02 22:48 UTC, before the runs; all at the glibc setting 3,968)

| Arm | Build | Stack pointer offset | `s_pages` offset | `dot_q` offset |
|---|---|---|---|---|
| C | commit before PR 5022 | 1,408 (measured 22:32 UTC) | 1,984 | 2,560 |
| S | plus the gate line | 1,088 | 2,560 | 2,560 |
| T | plus a second thread-local buffer | 3,456 | 4,032 | 512 |
| U | plus both | 3,136 | 512 | 512 |
| D | PR 5022 | 3,136 (measured 22:37 UTC) | 512 | 512 |
| E | PR 5022, second copy of the build of arm D (same-build control) | 3,136 | 512 | 512 |

### Predicted results of the search (written 2026-12-02 22:48 UTC, before the runs)

Counted passes 201 to 204, cell G, arms C D E S T U, 4 rounds per run, random arm order per pass, no measurement
tool. Same decision rule as the end-point check (limit −0.85 % decode perf).

| Pair | Prediction | Source of the prediction |
|---|---|---|
| D to E (same build twice) | inside ±0.85 %, "stable" | the same build at the same place |
| C to D (PR 5022) | "loss", −2.5 to −3.4 % | the end-point check (pass 101: −2.75 %) |
| C to S (gate line alone) | −0.1 to −0.4 %, "no loss of the nightly size" | stored single runs of 2026-11-28 with a sampler: the new kernel at the old TLS size gave 78.3 to 78.5 against 78.6 tokens per second |
| C to T (second buffer alone) | −0.9 to −1.4 %, "loss" or "open" | stored single runs of 2026-11-28: the old kernel at the new TLS size gave 77.5 to 77.9 against 78.6 tokens per second |
| C to U (both) | "loss", like C to D | build U has the place of the PR build |
| U to D (both changes against the whole PR) | inside ±0.85 %, "stable" | hypothesis: at one stack place the other blocks of the PR add nothing; the AVX loop of the two kernels differs by one instruction |

How the result will be read:

- U to D "stable" and C to U "loss": the gate line and the second buffer together reproduce the loss of PR 5022.
  The pairs C to S and C to T then say whether one of the two is enough.
- U to D not "stable": another block of the PR also counts. The next builds then add block 4 (no zero fill) and
  block 5 (view in place of a copy) to build U, one at a time.

## Fixed-place runs (an extra of mine, after the search)

jhan did not decide these runs. I named them on 2026-12-02 as an optional part ("now, later, or not") and
recommended "later, for the two ends and the smallest set only". jhan answered a question about the setting and gave
no word on the runs themselves. I run them after the search, on the machine that is free for us, and every report
names them as an extra.

Question: does a code change of PR 5022 cost decode perf in any way other than by moving the score array? Each arm
is a build of the search with its own glibc setting, so that `s_pages` starts at a chosen offset. No new build.

| Arm | Build | glibc setting | Stack pointer offset | `s_pages` offset | `dot_q` offset | Meaning |
|---|---|---|---|---|---|---|
| C | commit before PR 5022 | 3,968 | 1,408 | 1,984 | 2,560 | reference, as in the search |
| D | PR 5022 | 3,968 | 3,136 | 512 | 512 | as in the search |
| V | commit before PR 5022 | 1,344 | 4,032 | 512 | 1,088 | no code change, the score array at the slow offset |
| K | plus the gate line (build S) | 1,920 | 3,136 | 512 | 512 | the gate line alone, at the place of the PR build |
| W | PR 5022 | 2,496 | 512 | 1,984 | 1,984 | the whole PR, the score array at the offset of the reference |
| Z | plus both changes (build U) | 2,496 | 512 | 1,984 | 1,984 | both changes, the score array at the offset of the reference |

The offsets are predictions of `places.py` (the rule of the desk read). A sampler run per arm checks them before the
counted passes (`specs/sp-fixed.spec`, passes 9201 to 9204).

The old kernel cannot have both arrays at 512: its `dot_q` lies 576 bytes above `s_pages` (modulo 4,096), and in the
new kernel both arrays have the same offset.

### Predicted results of the fixed-place runs (written 2026-12-02 23:05 UTC, before the search runs and before these runs)

Counted passes 301 to 304, cell G, arms C D V K W Z, 4 rounds per run, random arm order per pass, no measurement
tool. Same decision rule (limit 0.85 % decode perf).

| Pair | Prediction | Source of the prediction |
|---|---|---|
| C to D | "loss", as in the end-point check and the search | repeat |
| C to K (gate line alone, at the place of the PR build) | "loss", like C to U of the search | the kernel of build S equals the kernel of build U in all 2,328 instructions, and the stack pointer offset is the same (3,136). Hypothesis: the second buffer acts only through the 2,048 bytes by which it moves the stacks |
| K to D | inside ±0.85 %, "stable" | same hypothesis |
| C to V (no code change, score array at 512) | "loss", size between −1.0 and −3.4 % | hypothesis: the place of the score array carries the loss also in the old kernel. Not measured before: the stored runs hold the old kernel only at `s_pages` 4,032 with `dot_q` 512 (about half of the loss) |
| C to W (whole PR, score array at 1,984) | inside ±0.85 %, "stable" | stored single runs of 2026-11-28 with a sampler: the nightly build of Nov 26 at this place gave 78.3 to 78.5 against 78.6 tokens per second |
| C to Z (both changes, score array at 1,984) | inside ±0.85 %, "stable" | same place and same kernel frame as arm W |
| D to W | gain of 2.5 to 3.4 % | mirror of C to D |

How the result will be read:

- C to W "stable": at a fast place the whole PR costs nothing that 4 passes can show. Then no code change of the PR
  slows the AMD CPU by its instructions; the loss needs the place.
- C to K "loss" and K to D "stable": one code line (the gate line) reproduces the loss when the stacks lie 2,048
  bytes lower. The second buffer is then one way to move the stacks, and any other change of the thread-local block
  by the same size would do the same.
- C to V: says whether the place alone, with no code change at all, gives a loss in the old kernel.

## Same-build check of the second-buffer place (an extra of mine, after the follow-up queue)

jhan did not ask for these runs. I add them on my own judgment, and every report names them as an extra.

Why. The search pair "commit before PR 5022" against "plus the second thread-local buffer" (arms C and T) gave a
partial loss (−1.20 % after 4 passes). The reading "the second buffer acts only by moving the stacks" rests on the
desk read: the attention kernel of build T equals the kernel of build C in all 1,771 instructions. But the two
builds are not equal elsewhere. Desk comparison of 2026-12-03 00:31 UTC (tool `text-compare.py`, output
`exec/results/pr5022-bisect-20261202/build/text-compare.txt`):

| Pair of builds | Code (section `.text`) | Constant data (section `.rodata`) |
|---|---|---|
| S against U (one build machine, one tree) | same start address, same size (36,092,688 bytes); 8,064 bytes differ (0.02 %) in 7,346 places | equal in every byte |
| C against T (two build machines) | same size (36,081,232 bytes), but the code of T starts 30,592 bytes higher (1,920 modulo 4,096, 0 modulo 64); 316,142 bytes differ (0.88 %) in 122,821 places | 30,592 bytes larger in T (all three builds of sw-dev-01 have this size) |

So the pair S against U is clean: the builds differ only in the references to thread-local variables. The pair C
against T mixes two things: the stack place and the place of all code in memory. The check below separates them.

| Arm | Build | glibc setting | Stack pointer offset | `s_pages` offset | `dot_q` offset | Meaning |
|---|---|---|---|---|---|---|
| C | commit before PR 5022 | 3,968 | 1,408 | 1,984 | 2,560 | reference, as in the search |
| T | plus the second buffer | 3,968 | 3,456 | 4,032 | 512 | as in the search |
| Q | commit before PR 5022 (the build of arm C) | 1,920 | 3,456 | 4,032 | 512 | one build, moved to the place of arm T by the setting alone |

The offsets of arm Q are a prediction of `places.py`. One sampler run checks them before the counted passes
(`specs/sp-same.spec`, pass 9301). Arms file: `arms/same-build.arms`.

### Predicted results of the same-build check (written 2026-12-03 00:32 UTC, before its runs and before the results of the passes 301 to 304)

Counted passes 401 to 404, cell G, arms C Q T, 4 rounds per run, random arm order per pass, no measurement tool.
Same decision rule (limit 0.85 % decode perf).

| Pair | Prediction | Source of the prediction |
|---|---|---|
| C to Q (one build, two stack places) | a loss between −0.9 and −1.5 %, like C to T of the search | stored single runs of 2026-11-28 with a sampler (`tls-test-G.txt`): a build of the commit before PR 5022 at this place lost 1.0 to 1.4 % |
| Q to T (two builds, one stack place) | inside ±0.85 %, "stable" | hypothesis: the place of the code in memory has no effect of this size |
| C to T | as in the search (−1.20 %) | repeat |

How the result will be read:

- C to Q shows a loss and Q to T is "stable": the partial loss of the second-buffer build is an effect of the stack
  place. The build machine and the place of the code have no part in it.
- Q to T shows a loss or a gain: the two builds differ at one stack place. Then the −1.20 % of the search pair is
  not a clean number for the second buffer, and the report says so.
- The passes 401 to 404 are not added to the 8 passes of the pair C to T. The rule has two looks (4 and 8 passes).

## Which blocks each build holds, and the direction of the search (written 2026-12-03, after jhan's question)

jhan asked on 2026-12-03 03:57 UTC which blocks and which sets of blocks were tested with a revert.

The answer for all runs up to pass 404 (2026-12-03 01:54 UTC): none. No build of these runs takes a block out of the
PR. The search went the other way. It added code changes to the commit before the PR.

Words of the table. "in" = the build holds the block as the PR wrote it. "not in" = the build does not hold it.
"in, test form" = block 1 as one changed line, `(model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16)`, without the
constant `GROUP_HEADS_16` and the function `group_heads_ok` of the PR. Both forms give the same build (added on
2026-12-04 00:31 UTC): build j holds block 1 in the code form of the PR on the commit before the PR, and it equals
build S byte for byte (section "Check of the compiled builds"). "part: second buffer only" = a second plain
thread-local buffer with the size and the alignment of `P`, and nothing else of block 2 (no template, no change of
the callers). "taken out" = a revert patch (`patches/revert-*.patch`) removes the block from the PR commit. For
block 1 the patch takes out the gate line only (added on 2026-12-04 01:54 UTC): it changes the return line of
`shape_ok` back. The constant `GROUP_HEADS_16` and the function `group_heads_ok` stay in the source. They leave no
code in a build (section "Check of the compiled builds"). "in, one
buffer" = block 2 as the PR wrote it, but its two instantiations share one buffer `P`.

| Build | Arm | Base | Direction | 1 gate line | 2 kernels as templates | 3 transpose in a header | 4 no zero fill | 5 view in place of a copy | Counted passes | Pair with the result |
|---|---|---|---|---|---|---|---|---|---|---|
| our build (2 models), commit before PR 5022 | C | commit before the PR | none (reference) | not in | not in | not in | not in | not in | 101 to 104, 201 to 204, 301 to 304, 401 to 404, 501 to 504 and 505 to 508 | reference |
| test build with the gate line | S | commit before the PR | added | in, test form | not in | not in | not in | not in | 201 to 204 | C to S |
| test build with the second buffer | T | commit before the PR | added | not in | part: second buffer only | not in | not in | not in | 201 to 204, 301 to 304, 401 to 404 | C to T |
| test build with both changes | U | commit before the PR | added | in, test form | part: second buffer only | not in | not in | not in | 201 to 204 | C to U |
| our build (2 models), PR 5022 | D | the PR | whole PR | in | in | in | in | in | 101 to 104, 201 to 204, 301 to 304, 501 to 504 and 505 to 508 | C to D |
| revert build: PR without the gate line | g | the PR | taken out | taken out | in | in | in | in | 501 to 504 | C to g, D to g |
| revert build: PR with one buffer `P` | b | the PR | taken out | in | in, one buffer | in | in | in | 501 to 504 | C to b, D to b |
| revert build: PR without the gate line, with one buffer `P` | n | the PR | taken out | taken out | in, one buffer | in | in | in | 501 to 504 | C to n, D to n |
| revert build: PR with the transpose loop in the source file | h | the PR | taken out | in | in | taken out | in | in | 501 to 504 and 505 to 508 | C to h, D to h |
| revert build: PR with the zero fill | f | the PR | taken out | in | in | in | taken out | in | 501 to 504 and 505 to 508 | C to f, D to f |
| revert build: PR with the copy | m | the PR | taken out | in | in | in | in | taken out | 501 to 504 and 505 to 508 | C to m, D to m |

Arm E is a second copy of the build of arm D. The arms V, K, W, Z and Q are the builds of the arms C, S, D, U and C
with another glibc setting. Each holds the blocks of its build.

What the runs up to pass 404 tested:

- **Sets of changes that were added to the commit before the PR:** block 1 alone (arm S), the second buffer of block
  2 alone (arm T), and both together (arm U).
- **All 5 blocks:** the PR itself (arms D and E).
- **Tested only together:** the template code of block 2 and the blocks 3, 4 and 5. The pair U to D holds them all:
  +0.26 % decode perf, "stable".
- **Never tested alone:** block 3, block 4, block 5, and block 2 as the PR wrote it.
- **Taken out of the PR:** no block and no set of blocks.

How this differs from the task text. The task of jhan (2026-12-02 20:32 UTC) describes a revert of one block at a
time. My plan of 2026-12-02 21:48 UTC said "small sets added to the commit before the PR", after jhan's answer that
a result of two blocks is fine. So the direction was announced, but no report said plainly that no block was
reverted, until jhan asked.

What an added set shows, and what it does not show:

- An added set that reproduces the loss shows that these changes are enough for the loss.
- It does not show that the PR without these changes has no loss. Only a build that takes them out of the PR shows
  that.
- The fixed-place run of arm W covers a part of this gap. Arm W is the whole PR with all 5 blocks, moved to the
  stack place of arm C by the glibc setting. It gives −0.05 % (pair C to W, "stable").

## Revert builds: one code change taken out of the PR (2026-12-03, after jhan's question)

The task text of jhan describes this test. The builds were started on 2026-12-03 04:10 UTC on the build machine
sw-dev-01, by jhan's rule that a build needs no go.

Tools: `revert-patches.py` writes the patches `patches/revert-*.patch` from the two tron commits and checks that each
one applies to the PR commit. `build-revert-chain.sh` builds several of them in one work tree. No tron commit is made.
All six are our builds (2 models) of the PR commit `67a380d9c0` plus revert patches.

| Build | Patches | Meaning |
|---|---|---|
| g | `revert-1-gate-line.patch` | the gate line of block 1 taken out: `shape_ok` accepts kv_mul 4 only, as before the PR. The constant `GROUP_HEADS_16` and the function `group_heads_ok` of block 1 stay in the source. They leave no code in a build |
| b | `revert-2-second-buffer.patch` | the second buffer taken out: one thread-local buffer `P` for both instantiations of the PV kernel. The template code of block 2 stays |
| n | `revert-1-gate-line.patch`, `revert-2-second-buffer.patch` | both changes of the forward search taken out: the gate line of block 1 and the second buffer |
| h | `revert-3-transpose.patch` | block 3 taken out: the transpose loop of the commit before the PR stands in `amx_attn.cpp` again. The header file `amx_attn_transpose.hpp` stays on disk and is not compiled into build h |
| f | `revert-4-zero-fill.patch` | block 4 taken out: `s_pages` of the AMX branch is the zero-filled tensor again |
| m | `revert-5-copy.patch` | block 5 taken out: the step after the PV kernel copies the kernel output again |

Block 2 is not taken out as a whole. Build b removes the part of block 2 that the forward search found (the second
buffer). The template code of block 2 never runs on the AMD CPU.

The builds are for the AMD CPU only. On a machine with AMX two of them would not be correct. This is a read of the
code, not a test (corrected 2026-12-03 05:16 UTC: the first text named the builds b, n and h and gave one reason for
all three):

- Build h: the transpose loop of before the PR writes the score rows 0 to 3 only. A model with 16 query heads per KV
  head needs 16 rows.
- Build b: the comment of the PR at the buffer `P` says that a call for 4 heads must never see the rows of a call
  for 16 heads. With one buffer for both instantiations it can see them.
- Build n has the same one buffer, but its gate refuses 16 heads. So only the instantiation for 4 heads runs there,
  as before the PR.

All six builds ended with the marker "ok" (g 04:23:02, n 04:23:23, b 04:23:27, h 04:23:41, f 04:28:41, m 04:28:56
UTC). Staged as `swdbuild.<letter>-67a380d9`. First 16 digits of the sha256 of rinzler: g `c73d6bac9be82552`,
b `c43cafaec1012c27`, n `0ebc2e701f1028f7`, h `34819ee90b104c95`, f `b8e49fd6e7ee024c`, m `4774f9f9f840d5d5`.
The build id of arm D is `b35build.b-67a380d9` (built on delphi-3b35). It is not the revert build b
(`swdbuild.b-67a380d9`).

### Desk read of the revert builds (2026-12-03 04:24 to 04:30 UTC, before any run; tools `frame-read.py`, `kernel-pair.py`)

Raw output of the kernel comparison: `exec/results/pr5022-bisect-20261202/build/kernel-pair-<pair>.txt`.

| Build | TLS block (bytes) | Kernel frame (bytes) | `s_pages` at frame byte | `dot_q` at frame byte | Kernel instructions | Kernel compared with |
|---|---|---|---|---|---|---|
| commit before PR 5022 (arm C) | 14,449 | 9,408 | 576 | 5,248 | 1,771 | |
| PR 5022 (arm D) | 16,497 | 13,824 | 1,472 | 9,664 | 2,316 | |
| g, PR without the gate line | 16,497 | 9,408 | 576 | 5,248 | 1,771 | arm C: equal in all 1,771 instructions |
| b, PR with one buffer `P` | 14,449 | 13,824 | 1,472 | 9,664 | 2,316 | arm D: equal in all 2,316 instructions |
| n, PR without the gate line, with one buffer `P` | 14,449 | 9,408 | 576 | 5,248 | 1,771 | arm C: equal in all 1,771 instructions |
| h, PR with the transpose loop in the source file | 16,497 | 13,824 | 1,472 | 9,664 | 2,316 | arm D: equal in all 2,316 instructions |
| f, PR with the zero fill | 16,497 | 13,824 | 1,472 | 9,664 | 2,320 | arm D: 180 lines differ at the loosest masking level; dot-product block equal (23 instructions); loop per key token 208 against 207 instructions; 1 `memset` call against 0 |
| m, PR with the copy | 16,497 | 13,824 | 1,472 | 9,664 | 2,324 | arm D: 120 lines differ at the loosest masking level; dot-product block equal (23 instructions); loop per key token 207 against 207 instructions |

What the desk read shows, with no run:

- The gate line taken out of the PR gives back the kernel of the commit before the PR, instruction for instruction.
  The TLS block keeps the size of the PR (16,497 bytes, two buffers `P`).
- The second buffer taken out of the PR gives back the TLS size of the commit before the PR (14,449 bytes). The kernel
  stays the kernel of the PR.
- With both taken out, the kernel and the TLS size are those of the commit before the PR. The blocks 3, 4 and 5 and the
  template code are still in the source of build n. They are not in the kernel of Muse Glimmer, because the gate
  refuses its shape.
- Block 3 taken out changes no instruction of the kernel and not the TLS size.
- Block 4 or block 5 taken out changes instructions of the kernel. The source lines of both blocks lie in the AMX
  page code, which never runs on the AMD CPU. Corrected on 2026-12-03 07:28 UTC, after the runs: the first text of this
  line said that all changed instructions lie in that branch. For build m this holds for the loop per key token: it
  is equal to the loop of arm D. For build f it does not hold: its loop per key token has 208 against 207
  instructions (7 against 5 of them padding) and 24 against 25 accesses to a stack slot, and it starts 49 bytes
  later in the kernel (table row of build f, record `build/kernel-pair-D-f.txt`).
  The frame and the frame bytes of the two arrays stay those of the PR.

### Predicted places of the revert arms (written 2026-12-03 04:30 UTC, before the runs; all at the glibc setting 3,968)

| Arm | Build | Stack pointer offset | `s_pages` offset | `dot_q` offset | The same place as |
|---|---|---|---|---|---|
| g | PR without the gate line | 3,456 | 4,032 | 512 | arm T (second buffer added) |
| b | PR with one buffer `P` | 1,088 | 2,560 | 2,560 | arm S (gate line added) |
| n | PR without the gate line, with one buffer `P` | 1,408 | 1,984 | 2,560 | arm C (reference) |
| h | PR with the transpose loop in the source file | 3,136 | 512 | 512 | arm D (PR) |
| f | PR with the zero fill | 3,136 | 512 | 512 | arm D (PR) |
| m | PR with the copy | 3,136 | 512 | 512 | arm D (PR) |

### Predicted results of the revert runs (written 2026-12-03 04:30 UTC, before the runs)

Counted passes 501 to 504, cell G, arms C D E g b n h f m, 4 rounds per run, random arm order per pass, no
measurement tool. Same decision rule as before (limit −0.85 % decode perf). Before the counted passes, one sampler
run per revert arm measures its stack place (passes 9401 to 9406, never counted).

| Pair | Prediction | Source of the prediction |
|---|---|---|
| C to D (whole PR) | "loss", −2.4 to −3.4 % | passes 101 to 104: −2.86 %; passes 201 to 204: −2.66 % |
| D to E (same build twice) | inside ±0.85 %, "stable" | the same build at the same place |
| C to g (block 1 taken out) | −0.9 to −1.7 %, "loss" or "open" | the place of arm T: C to T −1.21 % over 8 passes, C to Q −1.44 % |
| C to b (second buffer taken out) | −0.6 to +0.2 %, "no loss of the nightly size" | the place of arm S: C to S −0.20 % |
| C to n (both taken out) | inside ±0.85 %, "stable" | kernel, TLS size and place of arm C |
| C to h (block 3 taken out) | "loss", like C to D | kernel and place of arm D |
| C to f (block 4 taken out) | "loss", like C to D | the place of arm D |
| C to m (block 5 taken out) | "loss", like C to D | the place of arm D |
| D to h, D to f, D to m | inside ±0.85 %, "stable" | the place of arm D. Hypothesis: the changed instructions of f and m never run on the AMD CPU, so they add nothing |

How the result will be read:

- A block carries the loss, or a part of it, when the PR without the block loses less than the PR. The pair D to the
  revert build then lies above 0 with its whole interval. The pair C to the revert build says how much loss stays.
- A block carries nothing that the test can show when the pair D to the revert build is "stable".
- C to n "stable": the PR without the gate line and without the second buffer has no loss. Then no other code
  change of the PR costs decode perf at the stack place of the reference.
- C to n with a loss: another code change of the PR costs decode perf, and the single reverts h, f and m say which.

### Second look of the revert runs, and a check of the same-build control (written 2026-12-03 06:10 UTC, before these runs)

The first look (passes 501 to 504, section "Results") left two pairs "open": D to E (the same build twice, −0.86 %)
and D to f (block 4 taken out, −0.93 %). The rule gives an "open" pair 4 more passes, once.

Counted passes 505 to 508, cell G, 4 rounds per run, random arm order per pass, no measurement tool, every arm at the
glibc setting 3,968. Arms file: `arms/revert-second.arms`. No sampler run.

| Arm | Build | Why it runs |
|---|---|---|
| C | commit before PR 5022 | reference |
| D, E | PR 5022, first and second copy | the rule: 4 more passes for the pair D to E |
| f | PR with the zero fill (block 4 taken out) | the rule: 4 more passes for the pair D to f |
| h, m | PR with block 3 taken out, PR with block 5 taken out | an extra of mine: they run in the same passes as the fresh copies. The first look closed their pairs with D ("stable") |
| r | PR 5022, third copy, file pages written to NUMA node 1 | an extra of mine (below) |
| s | PR 5022, fourth copy, file pages written to NUMA node 0 | an extra of mine (below) |

Why the arms r and s (an extra that jhan did not ask for). The same-build control did not hold its prediction. The
two copies differ in one known thing. The kernel keeps the files of a copy in memory (the page cache), on the memory
of one CPU socket (NUMA node). The copy of arm D lies on node 1, and the copy of arm E lies on node 0 (records
`andoria-07/filepages-l2-*.txt`). The copies of the arms C and D lie on node 1. The copies of all other arms lie on
node 0, the six revert builds included.

An observation, not a test: in every pair of arm D with another arm at the same stack place, arm D had the higher
mean rate. These are 9 pairs: y, U, K (earlier passes), E (passes 201 to 204, 301 to 304 and 501 to 504), h, f, m
(passes 501 to 504). The differences are 0.11 to 0.93 %. Apart from arm E the other arms are other builds.

The fresh copies test whether the node of the copy goes with the difference. A process on CPU 191 (node 1) writes
the tree of arm r before the queue. The queue writes the tree of arm s on CPU 0 (node 0), as it writes every new arm
tree.

| Pair | Prediction | Source of the prediction |
|---|---|---|
| C to D, passes 505 to 508 | "loss", −2.4 to −3.0 % | five pass sets so far: −2.66 to −2.86 % |
| D to E, passes 505 to 508 | E slower in every pass. Mean −1.1 to −0.3 % | passes 501 to 504: −1.02, −0.96, −0.85, −0.60 % |
| D to f, passes 505 to 508 | f slower in every pass. Mean −1.3 to −0.4 % | passes 501 to 504: −0.83, −1.29, −0.94, −0.66 % |
| E to f, passes 505 to 508 | inside ±0.5 % | passes 501 to 504: −0.07 % (read after the results were seen) |
| E to h, E to m, passes 505 to 508 | +0.2 to +0.9 % | passes 501 to 504: +0.58 % and +0.53 % (read after the results were seen) |
| D to r, D to s, E to s, r to s | no prediction. Two hypotheses (below) | |

- Hypothesis N (the node of the copy decides): arm r agrees with arm D, and arm s agrees with arm E, each within
  0.3 %.
- Hypothesis I (each copy has its own level): the arms r and s do not sort by node.

How the result will be read:

- The verdicts of D to E and D to f over the 8 passes 501 to 508 close these two pairs. The rule allows no third
  look.
- If hypothesis N holds, the fair reference of the revert builds h, f and m is a copy of the PR build on node 0
  (arms E and s), because their copies lie on node 0.
- If it does not hold, the difference between two copies of one build has no known cause. Then a difference that is
  not larger than the largest difference between two copies of the PR build is not read as an effect of a build.
- In both cases a block carries a part of the loss only when its revert build is faster than every copy of the PR
  build in the same passes, with the whole interval above 0.

## Results

Every table below is the output of `pairs-table.py` on the file that its heading names. The unit is percent change of
decode perf from the first arm to the second arm. "Mean" is the mean paired difference over the passes. The interval
is the 97.5 % confidence interval of that mean. sd is the standard deviation of the per-pass differences. "Verdict"
is the word of the decision rule (limit 0.85 %). "Against 0" says whether the interval contains 0.

The arm letters are those of the arm tables above. Arm E is a second copy of the build of arm D with the same
setting (the same-build control).

### Places of the stack data (file `places.json`, tool `places.py`)

The stack pointer offset is measured: it is the most frequent value inside the attention kernel in the sampler run
of the arm. In every arm, both engines gave that value in 99.93 % or more of the samples, and the value equals the
prediction of the desk read. The offsets of the two arrays are the measured stack pointer offset plus the frame byte
of the listing. All offsets are bytes modulo 4,096.

The samples that are not at that value (tool `sp-other-samples.py`, file `sampler-other-samples.json`):

- The 18 sampler runs hold 386,243 samples inside the kernel. 105 of them (0.027 %) are not at the main offset, at
  most 7 per engine and run.
- 68 of the 105 lie in the first 16 bytes of the kernel. There its entry code pushes the saved registers, and the
  stack frame does not exist yet.
- The other 37 lie in the exit code of the kernel (the `pop` instructions, `vzeroupper` and `ret`). There the stack
  frame is removed already.
- Each of the 105 has its stack pointer 40 to 88 bytes above the top of the stack frame. So no sample shows a second
  stack place.

| Arm | Build | glibc setting | TLS block (bytes) | Kernel frame (bytes) | Stack pointer offset | `s_pages` offset | `dot_q` offset | Sampler run |
|---|---|---|---|---|---|---|---|---|
| x | nightly build (all models), Nov 25 | 512 | 17,809 | 9,408 | 1,472 | 2,048 | 2,624 | `G__x__p9001` |
| y | nightly build (all models), Nov 26 | 512 | 19,921 | 13,824 | 3,136 | 512 | 512 | `G__y__p9001` |
| C | our build (2 models), commit before PR 5022 | 3,968 | 14,449 | 9,408 | 1,408 | 1,984 | 2,560 | `G__C__p9001` |
| S | commit before PR 5022 + gate line | 3,968 | 14,449 | 13,824 | 1,088 | 2,560 | 2,560 | `G__S__p9101` |
| T | commit before PR 5022 + second thread-local buffer | 3,968 | 16,497 | 9,408 | 3,456 | 4,032 | 512 | `G__T__p9102` |
| U | commit before PR 5022 + both changes | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__U__p9103` |
| D | our build (2 models), PR 5022 | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__D__p9001` |
| V | commit before PR 5022, stack moved to the slow place | 1,344 | 14,449 | 9,408 | 4,032 | 512 | 1,088 | `G__V__p9201` |
| K | commit before PR 5022 + gate line, stack moved to the slow place | 1,920 | 14,449 | 13,824 | 3,136 | 512 | 512 | `G__K__p9203` |
| W | PR 5022, stack moved to the fast place | 2,496 | 16,497 | 13,824 | 512 | 1,984 | 1,984 | `G__W__p9202` |
| Z | commit before PR 5022 + both changes, stack moved to the fast place | 2,496 | 16,497 | 13,824 | 512 | 1,984 | 1,984 | `G__Z__p9204` |
| Q | commit before PR 5022, stack moved to the place of the second-buffer build | 1,920 | 14,449 | 9,408 | 3,456 | 4,032 | 512 | `G__Q__p9301` |
| g | revert build: PR without the gate line | 3,968 | 16,497 | 9,408 | 3,456 | 4,032 | 512 | `G__g__p9401` |
| b | revert build: PR with one buffer `P` | 3,968 | 14,449 | 13,824 | 1,088 | 2,560 | 2,560 | `G__b__p9402` |
| n | revert build: PR without the gate line, with one buffer `P` | 3,968 | 14,449 | 9,408 | 1,408 | 1,984 | 2,560 | `G__n__p9403` |
| h | revert build: PR with the transpose loop in the source file | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__h__p9404` |
| f | revert build: PR with the zero fill | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__f__p9405` |
| m | revert build: PR with the copy | 3,968 | 16,497 | 13,824 | 3,136 | 512 | 512 | `G__m__p9406` |

### End-point check: passes 101 to 104 (file `analysis-endpoint.json`)

| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |
|---|---|---|---|---|---|---|---|
| x to y | -3.01 % | -3.40 to -2.62 | 0.19 | 4 | -3.10  -3.23  -2.84  -2.88 | "loss" | shows a loss |
| C to D | -2.86 % | -3.13 to -2.60 | 0.13 | 4 | -2.75  -3.01  -2.93  -2.77 | "loss" | shows a loss |
| y to D | +0.11 % | -0.20 to +0.43 | 0.15 | 4 | +0.22  +0.26  -0.03  -0.00 | "stable" (both directions) | contains 0 |
| x to C | -0.04 % | -0.26 to +0.18 | 0.11 | 4 | -0.15  +0.04  +0.06  -0.12 | "stable" (both directions) | contains 0 |

Mean rates in tokens per second: C 79.526 (4 passes), D 77.250 (4 passes), x 79.558 (4 passes), y 77.163 (4 passes)

### Search: passes 201 to 204 (file `analysis-search.json`)

| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |
|---|---|---|---|---|---|---|---|
| C to S | -0.20 % | -0.46 to +0.05 | 0.12 | 4 | -0.08  -0.19  -0.37  -0.17 | "no loss of the nightly size" | contains 0 |
| C to T | -1.20 % | -1.83 to -0.58 | 0.30 | 4 | -0.84  -1.09  -1.40  -1.49 | "open" | shows a loss |
| C to U | -2.91 % | -3.70 to -2.12 | 0.38 | 4 | -2.41  -2.91  -3.33  -2.99 | "loss" | shows a loss |
| C to D | -2.66 % | -3.18 to -2.14 | 0.25 | 4 | -2.34  -2.81  -2.90  -2.59 | "loss" | shows a loss |
| U to D | +0.26 % | -0.17 to +0.68 | 0.20 | 4 | +0.07  +0.10  +0.45  +0.42 | "stable" (both directions) | contains 0 |
| D to E | -0.22 % | -1.36 to +0.92 | 0.55 | 4 | -0.03  +0.21  -0.03  -1.02 | "open" (both directions) | contains 0 |
| S to U | -2.71 % | -3.28 to -2.14 | 0.27 | 4 | -2.34  -2.72  -2.97  -2.83 | "loss" | shows a loss |
| T to U | -1.73 % | -2.16 to -1.30 | 0.21 | 4 | -1.59  -1.84  -1.96  -1.52 | "loss" | shows a loss |
| C to E | -2.87 % | -3.97 to -1.78 | 0.52 | 4 | -2.37  -2.60  -2.93  -3.58 | "loss" | shows a loss |
| U to E | +0.04 % | -0.92 to +0.99 | 0.46 | 4 | +0.04  +0.31  +0.41  -0.60 | "open" (both directions) | contains 0 |

Mean rates in tokens per second: C 79.573 (4 passes), D 77.455 (4 passes), E 77.287 (4 passes), S 79.412 (4 passes), T 78.614 (4 passes), U 77.257 (4 passes)

### The 4 more passes of the rule and the fixed-place runs: passes 301 to 304 (file `analysis-fixed.json`)

The arms C, D, E, T are the 4 more passes that the rule gives to an "open" pair. The arms V, K, W, Z are the
fixed-place runs, an extra that jhan did not ask for.

| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |
|---|---|---|---|---|---|---|---|
| C to D | -2.77 % | -3.12 to -2.42 | 0.17 | 4 | -2.63  -2.64  -2.99  -2.81 | "loss" | shows a loss |
| C to T | -1.22 % | -1.65 to -0.78 | 0.21 | 4 | -1.11  -1.06  -1.52  -1.17 | "open" | shows a loss |
| D to E | -0.24 % | -0.31 to -0.18 | 0.03 | 4 | -0.21  -0.24  -0.28  -0.25 | "stable" (both directions) | shows a loss |
| C to V | -3.40 % | -3.90 to -2.90 | 0.24 | 4 | -3.14  -3.30  -3.69  -3.49 | "loss" | shows a loss |
| C to K | -2.95 % | -3.39 to -2.52 | 0.21 | 4 | -2.85  -2.76  -3.24  -2.96 | "loss" | shows a loss |
| K to D | +0.19 % | +0.06 to +0.32 | 0.06 | 4 | +0.22  +0.12  +0.26  +0.16 | "stable" (both directions) | shows a gain |
| V to K | +0.47 % | +0.22 to +0.72 | 0.12 | 4 | +0.30  +0.56  +0.47  +0.54 | "stable" (both directions) | shows a gain |
| C to W | -0.05 % | -0.18 to +0.08 | 0.06 | 4 | -0.12  +0.03  -0.04  -0.08 | "stable" (both directions) | contains 0 |
| C to Z | -0.24 % | -0.67 to +0.19 | 0.21 | 4 | -0.03  -0.13  -0.49  -0.32 | "stable" (both directions) | contains 0 |
| D to W | +2.79 % | +2.40 to +3.19 | 0.19 | 4 | +2.58  +2.75  +3.04  +2.81 | "no loss of the nightly size" | shows a gain |

Mean rates in tokens per second: C 79.628 (4 passes), D 77.423 (4 passes), E 77.234 (4 passes), K 77.277 (4 passes), T 78.659 (4 passes), V 76.918 (4 passes), W 79.587 (4 passes), Z 79.436 (4 passes)

### Second look of the rule: passes 201 to 204 and 301 to 304 together (file `analysis-second.json`)

| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |
|---|---|---|---|---|---|---|---|
| C to T | -1.21 % | -1.45 to -0.97 | 0.24 | 8 | -0.84  -1.09  -1.40  -1.49  -1.11  -1.06  -1.52  -1.17 | "loss" | shows a loss |
| D to E | -0.23 % | -0.59 to +0.13 | 0.36 | 8 | -0.03  +0.21  -0.03  -1.02  -0.21  -0.24  -0.28  -0.25 | "stable" (both directions) | contains 0 |
| C to D | -2.71 % | -2.92 to -2.51 | 0.20 | 8 | -2.34  -2.81  -2.90  -2.59  -2.63  -2.64  -2.99  -2.81 | "loss" | shows a loss |

Mean rates in tokens per second: C 79.600 (8 passes), D 77.439 (8 passes), E 77.260 (8 passes), K 77.277 (4 passes), S 79.412 (4 passes), T 78.637 (8 passes), U 77.257 (4 passes), V 76.918 (4 passes), W 79.587 (4 passes), Z 79.436 (4 passes)

The second buffer alone gives 44.6 % of the loss of the whole PR over the same 8 passes (-1.21 % of -2.71 %).

### Same-build check: passes 401 to 404 (file `analysis-same.json`)

A second extra that jhan did not ask for. Arm Q is the build of arm C (the commit before PR 5022), moved to the
stack place of arm T (the second-buffer build) by the glibc setting alone.

| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |
|---|---|---|---|---|---|---|---|
| C to Q | -1.44 % | -1.77 to -1.12 | 0.16 | 4 | -1.54  -1.58  -1.43  -1.23 | "loss" | shows a loss |
| Q to T | +0.17 % | -0.04 to +0.39 | 0.10 | 4 | +0.30  +0.05  +0.15  +0.18 | "stable" (both directions) | contains 0 |
| C to T | -1.27 % | -1.69 to -0.86 | 0.20 | 4 | -1.24  -1.53  -1.28  -1.05 | "loss" | shows a loss |

Mean rates in tokens per second: C 79.616 (4 passes), Q 78.465 (4 passes), T 78.601 (4 passes)

### Revert runs: passes 501 to 504 (file `analysis-revert.json`)

The test of the task text: one code change taken out of the PR at a time. I started these builds and runs without a
new question to jhan, on the basis of the task text.

36 counted runs: 4 passes of the 9 arms C D E g b n h f m. Arm orders: 501 b n C f D h g m E; 502 m g n C E D h b f; 503 m f n h E D C b g; 504 D C h b g m E f n.

| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |
|---|---|---|---|---|---|---|---|
| C to D | -2.68 % | -2.87 to -2.50 | 0.09 | 4 | -2.71  -2.55  -2.71  -2.75 | "loss" | shows a loss |
| D to E | -0.86 % | -1.25 to -0.47 | 0.19 | 4 | -1.02  -0.96  -0.85  -0.60 | "open" (both directions) | shows a loss |
| C to g | -1.63 % | -1.89 to -1.37 | 0.12 | 4 | -1.67  -1.46  -1.76  -1.63 | "loss" | shows a loss |
| C to b | -0.12 % | -0.41 to +0.17 | 0.14 | 4 | -0.24  -0.03  +0.02  -0.24 | "no loss of the nightly size" | contains 0 |
| C to n | +0.10 % | -0.15 to +0.35 | 0.12 | 4 | +0.13  +0.13  +0.20  -0.07 | "stable" (both directions) | contains 0 |
| C to h | -2.96 % | -3.20 to -2.73 | 0.11 | 4 | -2.99  -2.82  -3.09  -2.96 | "loss" | shows a loss |
| C to f | -3.59 % | -3.96 to -3.21 | 0.18 | 4 | -3.51  -3.81  -3.63  -3.39 | "loss" | shows a loss |
| C to m | -3.01 % | -3.31 to -2.72 | 0.14 | 4 | -3.19  -3.05  -2.95  -2.86 | "loss" | shows a loss |
| D to g | +1.08 % | +0.93 to +1.23 | 0.07 | 4 | +1.07  +1.12  +0.98  +1.15 | "no loss of the nightly size" | shows a gain |
| D to b | +2.63 % | +2.37 to +2.89 | 0.12 | 4 | +2.54  +2.59  +2.81  +2.58 | "no loss of the nightly size" | shows a gain |
| D to n | +2.86 % | +2.60 to +3.11 | 0.12 | 4 | +2.92  +2.75  +3.00  +2.76 | "no loss of the nightly size" | shows a gain |
| D to h | -0.29 % | -0.44 to -0.14 | 0.07 | 4 | -0.29  -0.27  -0.38  -0.21 | "stable" (both directions) | shows a loss |
| D to f | -0.93 % | -1.49 to -0.37 | 0.27 | 4 | -0.83  -1.29  -0.94  -0.66 | "open" (both directions) | shows a loss |
| D to m | -0.34 % | -0.75 to +0.07 | 0.20 | 4 | -0.49  -0.51  -0.24  -0.11 | "stable" (both directions) | contains 0 |

Mean rates in tokens per second: C 79.574 (4 passes), D 77.440 (4 passes), E 76.774 (4 passes), b 79.478 (4 passes), f 76.720 (4 passes), g 78.277 (4 passes), h 77.216 (4 passes), m 77.178 (4 passes), n 79.653 (4 passes)

Five more pairs of the same passes, read at 2026-12-03 06:07 UTC after the results were seen (file
`analysis-revert-copies.json`). They are no test: no prediction was written for them. They compare the builds with
the second copy of the PR build (arm E).

| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |
|---|---|---|---|---|---|---|---|
| C to E | -3.52 % | -3.84 to -3.20 | 0.15 | 4 | -3.71  -3.49  -3.54  -3.33 | "loss" | shows a loss |
| E to D | +0.87 % | +0.47 to +1.26 | 0.19 | 4 | +1.03  +0.97  +0.86  +0.60 | "open" (both directions) | shows a gain |
| E to h | +0.58 % | +0.22 to +0.93 | 0.17 | 4 | +0.74  +0.70  +0.47  +0.39 | "open" (both directions) | shows a gain |
| E to f | -0.07 % | -0.53 to +0.39 | 0.22 | 4 | +0.20  -0.34  -0.09  -0.06 | "stable" (both directions) | contains 0 |
| E to m | +0.53 % | +0.38 to +0.68 | 0.07 | 4 | +0.54  +0.45  +0.62  +0.49 | "stable" (both directions) | shows a gain |

The predictions of 2026-12-03 04:30 UTC against the results (a range is compared with the mean after rounding to
0.1 %):

| Pair | Prediction | Result | Prediction held |
|---|---|---|---|
| C to D (whole PR) | "loss", −2.4 to −3.4 % | −2.68 % (−2.87 to −2.50), "loss" | yes |
| D to E (same build twice) | inside ±0.85 %, "stable" | −0.86 % (−1.25 to −0.47), "open" | NO |
| C to g (block 1 taken out) | −0.9 to −1.7 %, "loss" or "open" | −1.63 % (−1.89 to −1.37), "loss" | yes |
| C to b (second buffer taken out) | −0.6 to +0.2 %, "no loss of the nightly size" | −0.12 % (−0.41 to +0.17), "no loss of the nightly size" | yes |
| C to n (both taken out) | inside ±0.85 %, "stable" | +0.10 % (−0.15 to +0.35), "stable" | yes |
| C to h (block 3 taken out) | "loss", like C to D | −2.96 % (−3.20 to −2.73), "loss" | yes |
| C to f (block 4 taken out) | "loss", like C to D | −3.59 % (−3.96 to −3.21), "loss" | yes |
| C to m (block 5 taken out) | "loss", like C to D | −3.01 % (−3.31 to −2.72), "loss" | yes |
| D to h | inside ±0.85 %, "stable" | −0.29 % (−0.44 to −0.14), "stable" | yes |
| D to f | inside ±0.85 %, "stable" | −0.93 % (−1.49 to −0.37), "open" | NO |
| D to m | inside ±0.85 %, "stable" | −0.34 % (−0.75 to +0.07), "stable" | yes |

9 of the 11 predictions held.

### Second look of the revert runs: passes 505 to 508 (files `analysis-revert-second.json`, `analysis-revert-copies2.json`)

32 counted runs: 4 passes of the 8 arms C D E f h m r s. Arm orders: 505 r C E D m f s h; 506 s E r h C f D m; 507 h D C f r s E m; 508 C h D f m s E r.

The pairs of the rule over the 8 passes 501 to 508 (file `analysis-revert-second.json`). The pairs with the arms h
and m are an extra: the first look closed their pairs with arm D.

| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |
|---|---|---|---|---|---|---|---|
| D to E | -0.60 % | -0.92 to -0.27 | 0.33 | 8 | -1.02  -0.96  -0.85  -0.60  -0.28  -0.14  -0.54  -0.36 | "open" (both directions) | shows a loss |
| D to f | -0.85 % | -1.07 to -0.63 | 0.22 | 8 | -0.83  -1.29  -0.94  -0.66  -0.63  -0.77  -0.95  -0.72 | "open" (both directions) | shows a loss |
| E to f | -0.25 % | -0.51 to +0.01 | 0.26 | 8 | +0.20  -0.34  -0.09  -0.06  -0.35  -0.63  -0.41  -0.36 | "stable" (both directions) | contains 0 |
| D to h | -0.30 % | -0.39 to -0.20 | 0.10 | 8 | -0.29  -0.27  -0.38  -0.21  -0.15  -0.39  -0.42  -0.24 | "stable" (both directions) | shows a loss |
| E to h | +0.30 % | -0.03 to +0.64 | 0.33 | 8 | +0.74  +0.70  +0.47  +0.39  +0.13  -0.25  +0.12  +0.12 | "stable" (both directions) | contains 0 |
| D to m | -0.37 % | -0.54 to -0.19 | 0.18 | 8 | -0.49  -0.51  -0.24  -0.11  -0.19  -0.62  -0.34  -0.42 | "stable" (both directions) | shows a loss |
| E to m | +0.23 % | -0.14 to +0.61 | 0.37 | 8 | +0.54  +0.45  +0.62  +0.49  +0.09  -0.48  +0.20  -0.06 | "stable" (both directions) | contains 0 |
| C to D | -2.72 % | -2.82 to -2.62 | 0.10 | 8 | -2.71  -2.55  -2.71  -2.75  -2.69  -2.79  -2.89  -2.65 | "loss" | shows a loss |
| C to E | -3.30 % | -3.60 to -3.00 | 0.30 | 8 | -3.71  -3.49  -3.54  -3.33  -2.97  -2.92  -3.42  -3.00 | "loss" | shows a loss |
| C to f | -3.54 % | -3.74 to -3.34 | 0.20 | 8 | -3.51  -3.81  -3.63  -3.39  -3.30  -3.53  -3.82  -3.35 | "loss" | shows a loss |
| C to h | -3.01 % | -3.18 to -2.84 | 0.17 | 8 | -2.99  -2.82  -3.09  -2.96  -2.84  -3.17  -3.30  -2.89 | "loss" | shows a loss |
| C to m | -3.08 % | -3.26 to -2.89 | 0.18 | 8 | -3.19  -3.05  -2.95  -2.86  -2.88  -3.39  -3.22  -3.06 | "loss" | shows a loss |

Mean rates in tokens per second: C 79.570 (8 passes), D 77.407 (8 passes), E 76.946 (8 passes), b 79.478 (4 passes), f 76.751 (8 passes), g 78.277 (4 passes), h 77.179 (8 passes), m 77.123 (8 passes), n 79.653 (4 passes), r 77.291 (4 passes), s 77.521 (4 passes)

The passes 505 to 508 alone (file `analysis-revert-copies2.json`). The arms r and s are the fresh copies of the
build of arm D (r on node 1, s on node 0). Every pair with one of them is an extra.

| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |
|---|---|---|---|---|---|---|---|
| C to D | -2.76 % | -2.98 to -2.53 | 0.11 | 4 | -2.69  -2.79  -2.89  -2.65 | "loss" | shows a loss |
| C to r | -2.86 % | -3.27 to -2.45 | 0.20 | 4 | -2.66  -2.80  -3.13  -2.85 | "loss" | shows a loss |
| C to E | -3.08 % | -3.56 to -2.60 | 0.23 | 4 | -2.97  -2.92  -3.42  -3.00 | "loss" | shows a loss |
| C to s | -2.57 % | -3.10 to -2.04 | 0.26 | 4 | -2.45  -2.40  -2.95  -2.48 | "loss" | shows a loss |
| C to h | -3.05 % | -3.51 to -2.58 | 0.22 | 4 | -2.84  -3.17  -3.30  -2.89 | "loss" | shows a loss |
| C to f | -3.50 % | -3.99 to -3.01 | 0.23 | 4 | -3.30  -3.53  -3.82  -3.35 | "loss" | shows a loss |
| C to m | -3.14 % | -3.59 to -2.68 | 0.22 | 4 | -2.88  -3.39  -3.22  -3.06 | "loss" | shows a loss |
| D to r | -0.11 % | -0.39 to +0.18 | 0.14 | 4 | +0.03  -0.02  -0.24  -0.21 | "stable" (both directions) | contains 0 |
| E to s | +0.52 % | +0.47 to +0.58 | 0.03 | 4 | +0.53  +0.54  +0.49  +0.54 | "stable" (both directions) | shows a gain |
| D to E | -0.33 % | -0.68 to +0.02 | 0.17 | 4 | -0.28  -0.14  -0.54  -0.36 | "stable" (both directions) | contains 0 |
| D to s | +0.19 % | -0.21 to +0.59 | 0.19 | 4 | +0.25  +0.40  -0.06  +0.18 | "stable" (both directions) | contains 0 |
| r to s | +0.30 % | +0.06 to +0.54 | 0.12 | 4 | +0.22  +0.41  +0.18  +0.38 | "stable" (both directions) | shows a gain |
| E to r | +0.22 % | +0.02 to +0.43 | 0.10 | 4 | +0.31  +0.13  +0.30  +0.16 | "stable" (both directions) | shows a gain |
| D to f | -0.77 % | -1.05 to -0.48 | 0.14 | 4 | -0.63  -0.77  -0.95  -0.72 | "open" (both directions) | shows a loss |
| r to f | -0.66 % | -0.88 to -0.44 | 0.11 | 4 | -0.66  -0.75  -0.71  -0.51 | "open" (both directions) | shows a loss |
| E to f | -0.44 % | -0.71 to -0.16 | 0.13 | 4 | -0.35  -0.63  -0.41  -0.36 | "stable" (both directions) | shows a loss |
| s to f | -0.95 % | -1.24 to -0.67 | 0.14 | 4 | -0.88  -1.16  -0.89  -0.89 | "open" (both directions) | shows a loss |
| D to h | -0.30 % | -0.57 to -0.03 | 0.13 | 4 | -0.15  -0.39  -0.42  -0.24 | "stable" (both directions) | shows a loss |
| r to h | -0.19 % | -0.48 to +0.10 | 0.14 | 4 | -0.18  -0.38  -0.18  -0.04 | "stable" (both directions) | contains 0 |
| E to h | +0.03 % | -0.36 to +0.42 | 0.19 | 4 | +0.13  -0.25  +0.12  +0.12 | "stable" (both directions) | contains 0 |
| s to h | -0.49 % | -0.90 to -0.08 | 0.20 | 4 | -0.39  -0.79  -0.36  -0.42 | "open" (both directions) | shows a loss |
| D to m | -0.39 % | -0.77 to -0.02 | 0.18 | 4 | -0.19  -0.62  -0.34  -0.42 | "stable" (both directions) | shows a loss |
| r to m | -0.29 % | -0.75 to +0.18 | 0.22 | 4 | -0.23  -0.61  -0.10  -0.21 | "stable" (both directions) | contains 0 |
| E to m | -0.06 % | -0.69 to +0.56 | 0.30 | 4 | +0.09  -0.48  +0.20  -0.06 | "stable" (both directions) | contains 0 |
| s to m | -0.58 % | -1.24 to +0.08 | 0.32 | 4 | -0.44  -1.02  -0.28  -0.60 | "open" (both directions) | contains 0 |

Mean rates in tokens per second: C 79.567 (4 passes), D 77.374 (4 passes), E 77.117 (4 passes), f 76.781 (4 passes), h 77.142 (4 passes), m 77.069 (4 passes), r 77.291 (4 passes), s 77.521 (4 passes)

Mean rates of the passes 505 to 508 in tokens per second: C 79.567, D 77.374, r 77.291, E 77.117, s 77.521, h 77.142, f 76.781, m 77.069.

The predictions of 2026-12-03 06:10 UTC against the results of the passes 505 to 508 (a range is compared with the
mean after rounding to 0.1 %):

| Pair | Prediction | Result | Prediction held |
|---|---|---|---|
| C to D | "loss", −2.4 to −3.0 % | −2.76 % (−2.98 to −2.53), "loss" | yes |
| D to E | E slower in every pass. Mean −1.1 to −0.3 % | −0.33 % (−0.68 to +0.02), "stable". Per pass: −0.28, −0.14, −0.54, −0.36 | yes |
| D to f | f slower in every pass. Mean −1.3 to −0.4 % | −0.77 % (−1.05 to −0.48), "open". Per pass: −0.63, −0.77, −0.95, −0.72 | yes |
| E to f | inside ±0.5 % | −0.44 % (−0.71 to −0.16), "stable" | yes |
| E to h | +0.2 to +0.9 % | +0.03 % (−0.36 to +0.42), "stable" | NO |
| E to m | +0.2 to +0.9 % | −0.06 % (−0.69 to +0.56), "stable" | NO |

4 of the 6 predictions held.

The fresh copies (no prediction, two hypotheses):

- Same node: D to r −0.11 % (−0.39 to +0.18), "stable". E to s +0.52 % (+0.47 to +0.58), "stable".
- Other node: D to E −0.33 % (−0.68 to +0.02), "stable". D to s +0.19 % (−0.21 to +0.59), "stable". r to s +0.30 % (+0.06 to +0.54), "stable". E to r +0.22 % (+0.02 to +0.43), "stable".
- Hypothesis N asks that both pairs on the same node lie within 0.3 %. It does not hold.
- The four copies against the reference: s −2.57 %, D −2.76 %, r −2.86 %, E −3.08 %. The fastest and the slowest copy differ by 0.51 %.

The reading rule, written before the runs: a block carries a part of the loss only when its revert build is faster
than every copy of the PR build in the same passes, with the whole interval above 0.

- Arm h (block 3 taken out): lower ends of the intervals against the copies D, r, E, s: −0.57, −0.48, −0.36, −0.90 %. The rule is not met.
- Arm f (block 4 taken out): lower ends of the intervals against the copies D, r, E, s: −1.05, −0.88, −0.71, −1.24 %. The rule is not met.
- Arm m (block 5 taken out): lower ends of the intervals against the copies D, r, E, s: −0.77, −0.75, −0.69, −1.24 %. The rule is not met.

### What the results say

The question of the task: which smallest set of code changes of PR 5022 reproduces the loss?

- **The whole loss needs two code changes.** The commit before the PR, plus the gate line (1 code line), plus a
  second thread-local buffer (2 code lines in the test build), gives −2.91 % decode perf (pair C to U, "loss"). The
  whole PR gives −2.66 % in the same passes (pair C to D). The build with both changes against the PR build gives
  +0.26 % (pair U to D, "stable").
- **The other three code changes add no loss that the test can show.** They are the transpose in a header, the
  removed zero fill, and the view in place of a copy. The pair U to D holds all three together. No build of the
  first direction holds one of them alone. The revert runs took each one out of the PR alone (below).
- **The gate line alone gives no loss of the nightly size:** −0.20 % (pair C to S, interval −0.46 to +0.05).
- **The second buffer alone gives −1.21 % over 8 passes** (pair C to T, interval −1.45 to −0.97). That is 44.6 % of
  the loss of the PR over the same passes. By the rule it is a "loss", because the whole interval is below −0.85 %.
  Caution: the interval ends 0.12 % from the limit, and two copies of one build differed by 0.24 % in the passes
  301 to 304. So the size (about 1.2 %) is the firm part of this result. The word "loss" depends on 0.12 %.
- **So the answer has two readings.** For the whole loss: the gate line plus the second buffer, 3 code lines. For a
  loss that passes the rule: the second buffer alone, 2 code lines, with less than half of the size.
- **Both changes move the stack data. The gate line also adds instructions that run.**
  - The second buffer changes no instruction of the attention kernel (1,771 instructions, equal in the builds of
    the arms C and T).
  - The gate line adds the AMX page code to the kernel (the code of the function `apply_dense_amx_page`, which
    serves one KV page with the AMX kernels). The AMX page code never runs on the AMD CPU.
  - The gate line also adds a run-time check in front of that code. The check decides at every call whether the
    AMX page code may run, and it runs on every CPU. The compiled loop per key token has 208 instructions in
    build S against 204 in the build of arm C.
  - The gate line alone gives −0.20 % (pair C to S, interval −0.46 to +0.05). The interval contains 0. So the runs
    give an upper limit for the cost of these instructions. They do not show that the cost is zero.
  - The fixed-place runs support the conclusion that the stack place decides the loss (C to V −3.40 %, C to K
    −2.95 %, C to W −0.05 %). Both change the place of the stack data. The gate line makes the kernel frame 4,416 bytes larger.
    The second buffer makes the TLS block 2,048 bytes larger.
  - Corrected on 2026-12-04 00:31 UTC: the first text of this item began with "Neither change acts through
    instructions that run." and said "The gate line adds a branch that never runs on the AMD CPU." The listings of
    the builds S and D show that this was too strong for the gate line (section "Check of the compiled builds",
    question 1). Reworded on 2026-12-04 01:54 UTC after a review (State row of that time).

What the fixed-place runs add (an extra that jhan did not ask for):

- No code change at all, with the score array moved to byte 512 by the glibc setting: −3.40 % (pair C to V,
  "loss").
- The gate line alone, moved to the stack place of the PR build: −2.95 % (pair C to K, "loss"). Against the PR
  build it gives +0.19 % (pair K to D, "stable").
- The whole PR, with the score array moved back to byte 1,984: −0.05 % (pair C to W, "stable").
- The build with both changes, at the same place: −0.24 % (pair C to Z, "stable").
- So the place of the stack data decides the loss, with or without the code changes. In this test a code change of
  PR 5022 costs decode perf on the AMD CPU through the place that it gives to the stack data, and in no other way
  that 4 passes can show.

What the same-build check adds (a second extra that jhan did not ask for):

- One build at two stack places. The build of the commit before the PR, moved to the stack place of the
  second-buffer build by the glibc setting, gives −1.44 % (pair C to Q, interval −1.77 to −1.12, "loss"). The
  second-buffer build gives −1.27 % in the same passes (pair C to T, interval −1.69 to −0.86, "loss").
- Two builds at one stack place. The second-buffer build against the moved build gives +0.17 % (pair Q to T,
  interval −0.04 to +0.39, "stable"). The interval contains 0.
- So the loss of the second-buffer build comes from the stack place. The buffer itself, the second build machine
  and the place of the code in memory add nothing that 4 passes can show beyond the limit of 0.85 %.

What the revert runs add (the test of the task text, first look, passes 501 to 504; I started them without a new
question to jhan):

- **The PR without the two changes has no loss.** Build n is the PR without the gate line and with one buffer `P`.
  It gives +0.10 % (interval −0.15 to +0.35) against the reference (pair C to n, "stable"). Against the PR build it
  gives +2.86 % (interval +2.60 to +3.11) (pair D to n).
- **Without the second buffer** (build b, one buffer `P`): −0.12 % (interval −0.41 to +0.17) against the reference
  (pair C to b, "no loss of the nightly size"). The interval contains 0. Against the PR build: +2.63 % (interval
  +2.37 to +2.89) (pair D to b). That is 95 % of the loss of the PR in the same passes (C to D: −2.68 %).
- **Without the gate line** (build g): −1.63 % (interval −1.89 to −1.37) against the reference (pair C to g,
  "loss"). Against the PR build: +1.08 % (interval +0.93 to +1.23) (pair D to g). That is 39 % of the loss of the
  PR.
- **The two shares are not a plain sum.** Taken out of the PR alone, the second buffer gives back 95 % of the loss
  and the gate line 39 %. Added alone to the commit before the PR, the second buffer gave 44.6 % of the loss and the
  gate line gave no loss. So the effect of each change depends on the other one. The stack places explain this: each
  revert build sits at the place of the test build with the same set of the two changes (g at the place of arm T, b
  at the place of arm S, n at the place of arm C), and it has the result of that place.
- **The blocks 3, 4 and 5, each taken out alone, leave the loss.** Against the reference: −2.96 % (block 3, pair C
  to h), −3.59 % (block 4, pair C to f) and −3.01 % (block 5, pair C to m), all "loss". Against the PR build:
  −0.29 % (interval −0.44 to −0.14) (pair D to h, "stable"), −0.93 % (interval −1.49 to −0.37) (pair D to f, "open")
  and −0.34 % (interval −0.75 to +0.07) (pair D to m, "stable"). No interval lies above 0. So by the reading rule of
  04:30 UTC none of the three blocks carries a part of the loss.
- **The same-build control did not hold its prediction.** The second copy of the PR build gives −0.86 % (interval
  −1.25 to −0.47) against the first copy (pair D to E, "open"). The prediction was "stable". The second copy is
  slower in all 4 passes and on both engines (−0.87 % and −0.85 %). In the passes 301 to 304 the same pair gave
  −0.24 %. No cause is known. One difference between the two copies is known: the kernel keeps the files of arm D in
  the memory of NUMA node 1, and the files of arm E in the memory of node 0 (record
  `andoria-07/filepages-l2-20261203T0439Z.txt`). The copies of all six revert builds lie on node 0.
- **The pair D to f is not read as a cost of block 4.** Against the second copy of the PR build, the build without
  block 4 gives −0.07 % (interval −0.53 to +0.39) (pair E to f, "stable"). The builds without block 3 and without
  block 5 give +0.58 % (interval +0.22 to +0.93) and +0.53 % (interval +0.38 to +0.68) against the second copy
  (pairs E to h and E to m). These pairs were read after the results were seen (file `analysis-revert-copies.json`),
  so they are no test. They show that the three single reverts lie between the two copies of the PR build, or at the
  slower copy. So in these passes a difference of up to 0.86 % between two builds at the stack place of the PR is
  not read as an effect of a build.
- **Both directions agree.** Each set of the two changes exists as two builds: one made by adding to the commit
  before the PR, and one made by taking out of the PR. Neither change: C (reference) and n (+0.10 %). Gate line
  only: S (−0.20 %) and b (−0.12 %). Second buffer only: T (−1.21 % over 8 passes) and g (−1.63 %). Both: U
  (−2.91 %) and D (−2.68 % in the passes 501 to 504). The two builds of a set have one stack place.
- **Not taken out:** block 2 as a whole. Build b keeps the template code of block 2 and shares one buffer `P`. No
  other set of two or more blocks was taken out together.
- **By the rule, the two "open" pairs get 4 more passes, once** (passes 505 to 508, section "Second look of the
  revert runs").

What the second look adds (passes 505 to 508, and the 8 passes 501 to 508; the arms h, m, r and s are extras that
jhan did not ask for):

- **The two open pairs stay open after 8 passes.** The second copy of the PR build against the first copy (pair D to
  E): −0.60 % (interval −0.92 to −0.27), "open". The build without block 4 against the PR build (pair D to f):
  −0.85 % (interval −1.07 to −0.63), "open". Both whole intervals are below 0. Arm E is slower than arm D in all 8
  passes (−0.14 to −1.02 %). Arm f is slower than arm D in all 8 passes (−0.63 to −1.29 %). The rule allows no third
  look, so these two pairs are closed as not decided.
- **The memory node of a copy does not explain the difference between copies.** The two copies on node 1 agree: D to
  r −0.11 % (interval −0.39 to +0.18). The two copies on node 0 differ: E to s +0.52 % (interval +0.47 to +0.58),
  with +0.49 to +0.54 % in the single passes (sd 0.03 %). Against the reference the four copies give: s −2.57 %, D
  −2.76 %, r −2.86 %, E −3.08 %. The fastest copy (s) and the slowest copy (E) both lie on node 0. So hypothesis N
  does not hold, and hypothesis I holds: each copy has its own level. The four copies span 0.51 %.
- **The observation of 06:10 UTC did not continue.** Arm s has a higher mean rate than arm D (D to s +0.19 %
  (interval −0.21 to +0.59)). So arm D is not the faster one in every pair at its stack place.
- **The level of a copy can change between two queues.** The pair D to E gave
  −0.86 % in the passes 501 to 504 and −0.33 % in the passes 505 to 508. The pairs of arm D with the three revert
  builds stayed: D to h −0.29 % then −0.30 %, D to f −0.93 % then −0.77 % (interval −1.05 to −0.48), D to m −0.34 %
  then −0.39 %. So arm E moved by about 0.5 % against four other arms between the two queues. No cause is known.
  Between the two queues, the huge page files were set back (05:58 UTC) and the trees of the arms r and s were
  written (06:10 UTC).
- **Two of the six predictions did not hold:** E to h (+0.03 %) and E to m (−0.06 %), both predicted as +0.2 to
  +0.9 %. These predictions came from the passes 501 to 504, where arm E had its lowest rates.
- **None of the blocks 3, 4 and 5 gives a part of the loss back.** The reading rule was written before the runs: a
  block carries a part of the loss only when its revert build is faster than every copy of the PR build in the same
  passes, with the whole interval above 0. No revert build meets it against any copy. The largest mean of the 12
  pairs is +0.03 % (E to h).
- **The build without block 4 (arm f, the zero fill put back) is the slowest arm of the second look.** Against the
  reference it gives −3.50 %. It is slower than each of the four copies of the PR build, and each whole interval is
  below 0: D to f −0.77 % (interval −1.05 to −0.48), r to f −0.66 % (interval −0.88 to −0.44), E to f −0.44 %
  (interval −0.71 to −0.16), s to f −0.95 % (interval −1.24 to −0.67). This is not read as an effect of block 4, for
  three reasons. First, build f ran as one copy, and copies of one build differ by up to 0.86 % (pair D to E, passes
  501 to 504). Second, two arms that hold block 4 unchanged were as slow at this stack place: arm E in the passes
  501 to 504 (−3.52 % against the reference), and arm V, the commit before the PR moved to this place (−3.40 %,
  passes 301 to 304). Third, the kernel of build h is equal to the kernel of the PR build in all 2,316 instructions,
  and arm h still differs from arm D by −0.30 % over 8 passes, with the whole interval below 0. This third reason is
  weaker support than a pair of two copies of one build (added on 2026-12-04 00:31 UTC). Build h is not a copy of the
  PR build. It comes from the build machine sw-dev-01, and the PR build of arm D comes from delphi-3b35. The 16-head
  QK kernel (the compiled function `qk_rowmajor_128x4` for 16 heads) is 216 bytes larger in build h. So 29,178
  functions behind it start at addresses that differ by 16 bytes modulo 64 from those of the PR build. One fact speaks for
  an effect of the build. The source lines of block 4 lie in the AMX page code, which never runs on the AMD CPU. But
  the compiled loop per key token, which does run, is not the same in build f: 208 against 207 instructions (7
  against 5 of them padding), 24 against 25 accesses to a stack slot, and the loop starts 49 bytes later in the
  kernel (record `build/kernel-pair-D-f.txt`). In the builds h and m this loop is equal to the loop of the PR build.
  So the runs do not separate the level of the copy from an effect of the code of build f. If the difference is an
  effect of the build, it comes from this compiled loop code. The zero fill itself lies in the AMX page code and never
  runs on the AMD CPU. In that case block 4 is a gain of the PR, and not a part of its loss. The check that would
  decide it: several copies of build f beside several copies of the PR build.
- **The builds without block 3 and without block 5 (arms h and m)** lie at the slower copies of the PR build.
  Against arm D over 8 passes: −0.30 % (interval −0.39 to −0.20) and −0.37 % (interval −0.54 to −0.19). Against arm
  s: −0.49 % (interval −0.90 to −0.08) and −0.58 % (interval −1.24 to +0.08). Against the arms r and E the four
  intervals contain 0.
- **The yardstick for small differences is now wider.** In the passes 501 to 508, a difference of up to about 0.9 %
  between two builds at the stack place of the PR is not read as an effect of a build. This is the largest mean
  difference between two copies of the PR build over 4 passes (0.86 %).
- **Hypothesis on the cause, not tested.** The kernel keeps the files of a copy in memory pages, and the physical
  addresses of these pages differ from copy to copy. They can change when the kernel moves pages. The hypothesis:
  the level of a copy comes from these addresses, for example through the place of the program code in the caches of
  the CPU. The test that would decide it: many fresh copies of one build in one queue, with the physical page
  numbers of each copy read as root.

On jhan's doubt that the focus on the two arrays (`s_pages`, `dot_q`) is too narrow:

- The block search found no code block of the PR that costs decode perf, apart from the two blocks that move the
  stack data. So it gives no second cause in the code.
- Every step of this work moves a whole stack frame. So this work cannot say which data in the frame costs the
  time. The probe build tests of 2026-11-29 on andoria-11 moved each array alone (record
  `exec/amd-fix-20261128/README.md`, rows S3a to S3c). They found the loss with `s_pages` at byte 512, and none with
  `dot_q` at byte 512.
- This work agrees with that, in two frame layouts. The old frame is the kernel frame without the gate line (9,408
  bytes). The new frame is the kernel frame with the gate line (13,824 bytes). Every arm with a loss of the full
  size has `s_pages` at byte 512 (arms y, D, U, K, V). In the new frame `dot_q` also starts at byte 512 (arms y, D,
  U, K). In the old frame `dot_q` starts at byte 1,088 (arm V), and arm V has the largest loss (−3.40 %). So the
  full loss does not need `dot_q` at byte 512.
- The arms without a loss have `s_pages` at byte 1,984, 2,048 or 2,560 (arms C, W, Z, x, S).
- One place is new. With `s_pages` at byte 4,032 and `dot_q` at byte 512 (arms T and Q, old frame), the loss is
  1.2 % to 1.4 % (pairs C to T over 8 passes, C to T and C to Q over the passes 401 to 404). The scan of 2026-11-29
  had one point every 256 bytes. Byte 3,840 was fast and byte 0 was slow there (probe build, both arrays at one
  offset). Byte 4,032 lies between these two points. So the partial loss agrees with a
  slow zone that begins between byte 3,840 and the end of the memory page. This is a reading of two different
  tests, not a measurement. The test that would decide it: the probe build with `s_pages` alone at the bytes 3,840
  to 4,095.
- A small part is not attributed. With `s_pages` at byte 512, the old frame loses 0.47 % more than the new frame
  (pair V to K, interval +0.22 to +0.72). The two arms differ in the frame layout, in the place of `dot_q` and in
  the instructions of the kernel. The difference is smaller than the largest difference between two copies of one
  build (0.86 %, pair D to E, passes 501 to 504).

Limits:

- This work does not answer why the place is slow on the AMD CPU and not on the Intel CPU. No run of this work was
  on an Intel machine, by the rule of the task.
- The first runs added code changes to the commit before the PR. The revert runs (passes 501 to 508) took one code
  change out of the PR at a time, and the gate line with the second buffer together. Block 2 was not taken out as a
  whole: build b keeps its template code. No other set of two or more blocks was taken out together.
- Each revert build ran as one copy. So the runs do not separate the level of that copy from an effect of the build,
  for a difference below about 0.9 %.
- The test builds are not the code of the PR. Their second buffer is a plain buffer of the same size and
  alignment, not the template. The build with both changes has 208 instructions in the loop per key token, and the
  PR build has 207.
- One machine (andoria-07), one test (cell G).
- Small differences: copies of one build differ, with no known cause. Two copies of the PR build (arms D and E)
  differed by 0.24 % in every one of the passes 301 to 304, by 0.86 % in the passes 501 to 504 and by 0.33 % in the
  passes 505 to 508. Four copies span 0.51 % in the passes 505 to 508, and the memory node of the copy does not
  explain it. So the statement of the earlier passes, that a difference of about 0.25 % is not read as an effect of
  a build, is too narrow. In the passes 501 to 508 a difference of up to about 0.9 % between two builds at the stack
  place of the PR is not read as an effect of a build.

## Check of the compiled builds after three questions of jhan (2026-12-03)

jhan read the result page (version `1796284126-3a05`) and asked three questions on 2026-12-03. Four checks answered
them, one AI agent per check. The first agent started at 23:04 UTC. Each check read the tron source of the two commits and the compiled
builds. No check ran a build on a test machine. A second AI agent (here: the verifier) repeated each check with its own
tools. One more AI agent (here: the critic) read all results against this record and against the page. Where a verifier
corrected a number, this section holds the corrected number.

- **Evidence:** the folder `exec/results/pr5022-bisect-20261202/asm-check-20261203`. Its file `workflow-result.json`
  holds the results of the four checks, of the four verifiers and of the critic.
- **Tool:** `asm-check.py` measures the facts of this section again in 12 builds. It stops when a number differs
  from the verified results. Its run of 2026-12-04 00:17 UTC made 180 comparisons and found 0 differences. Each
  comparison holds a number that the tool measured against the verified result of the checks. It wrote
  `asm-check-20261203/summary.json` (the data) and `summary.md` (the same data as tables).
- **Numbers:** every number of this section that describes a build stands in `summary.md`, unless the sentence
  names another source. Every number in percent is a decode perf result of the section "Results" of this file. The
  numbers after "interval" are the confidence interval of that result.

Words of this section:

- Gate functions: `group_heads_ok`, `shape_ok` and `eligible` in `h/tron/kernels/amx_attn_iface.hpp`. Together they
  are the compile-time condition that decides which model shapes get the AMX code. `shape_ok` holds the gate line.
- AMX kernels: the three functions of `src/tron/kernels/amx_attn.cpp` that use AMX instructions. QK kernel =
  `qk_rowmajor_128x4` (the product of the queries and the keys). PV kernel = `weights_times_v_128x4` (the product of
  the attention weights and the values). The third one is `pack_q_group_128x4`.
- AMX page code: the function `apply_dense_amx_page` in `h/tron/models/self_attention.hpp`. It serves one KV page
  with the AMX kernels. It is always inlined: the compiler copies its code into the attention kernel.
- `.symtab`: the full symbol table of a build, local names included. `.dynsym`: the dynamic symbol table of a
  build. It holds the names that the build takes from shared libraries or offers to them.
- Run-time check: the code in front of the AMX page code that decides at every call whether the AMX page code may
  run. It runs on every CPU.
- Normal path: the attention code without AMX (the AVX loop). It runs on every CPU. Frame byte N: the byte that
  lies N bytes above the stack pointer.
- Attention statistics file: a file with the counters of the attention code. Each rinzler process writes one per
  run. Visit: one call of the page function `apply_page_tok`, for one query token, one KV page and one KV head. The
  file counts the visits per code path (AVX loop, AMX kernel, none).
- Build S: the test build with the gate line (arm S). Build j: a new build of this check (section "Build j" below).
- The result page and `summary.md` say "attention function" for the attention kernel of this file.

### Question 1 of jhan: "The gate line impact does not make sense to me: this testing code change, '154 + return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);' essentially removed the function call to group_heads_ok. However I'd expect compiler would inline that simple function and thus the product binary has no function call either. If not done yet, please poke the binary assembly and confirm whether the function is indeed kept as function or inlined."

Answer: `group_heads_ok` is not kept as a function, and it is not inlined either. The compiler computes its result
while it compiles. jhan expected that the product build has no call of it. That holds: none of the 12 checked builds
has a call of it. The commit before the PR has no `group_heads_ok`. So the 1-line change of the test build removed
no call.

- **No call exists.** Every use of the three gate functions in product code stands at a place where C++ needs the
  value at compile time: a `constexpr` variable, a `static_assert`, an `if constexpr` condition or a `requires`
  clause (a compile-time condition on a template). This holds at both commits. None of the 12 builds has a symbol
  of a gate function: 0 in `.symtab` (139,020 to 139,027 entries per build) and 0 in `.dynsym` (876 entries per
  build).
- **The name `group_heads_ok` still stands inside 8 symbols of the PR build.** None of them is the function. They
  are 6 AMX kernel functions and the 2 buffers `P`. Each carries its `requires` clause inside its name. The builds
  g, h, f and m hold the same 8 symbols. The builds b and n hold the 6 functions only. The builds C, S, T, U and j
  hold none.
- **The attention kernel calls no gate function.** With the gate line it has 6 calls into the AMX namespace
  `tron::amx_attn_h128g4`: `available`, `begin_region`, `pack_q_group_128x4`, `qk_rowmajor_128x4`,
  `weights_times_v_128x4` and `end_region`. Without the gate line it has 0 such calls. None of the 12 builds has an
  indirect call (a call through a pointer) in the attention kernel.
- **The one-line test form and the code form of the PR give the same build.** Build j holds block 1 as the PR wrote
  it: the constant, the function and its use in `shape_ok`. It equals build S byte for byte: 155,342,768 bytes each, the same
  sha256 (`891c56b0df0fb469`, first 16 digits), 0 differing bytes. So the pair C to S does not compare a call with
  an inline expression. It compares a gate that refuses 16 heads with a gate that accepts 16 heads.

What the gate line does change in a build. With a gate that accepts 16 heads, the compiler adds the AMX page code
and a run-time check in front of it to the attention kernel of Muse Glimmer:

| Attention kernel of Muse Glimmer | Build of arm C (gate refuses 16 heads) | Builds S and j (gate line added) | Build of arm D (PR 5022) |
|---|---|---|---|
| Size (bytes) | 10,119 | 13,239 | 13,181 |
| Instructions | 1,771 | 2,328 | 2,316 |
| Calls into the AMX namespace | 0 | 6 | 6 |
| Frame (bytes) | 9,408 | 13,824 | 13,824 |
| `s_pages` at frame byte (bytes from the stack pointer) | 576 | 1,472 | 1,472 |
| `dot_q` at frame byte | 5,248 | 9,664 | 9,664 |
| Compiled loop per key token (instructions) | 204 | 208 | 207 |

- **The frame grows by 4,416 bytes** (13,824 − 9,408). By the source of the PR commit, the stack objects that the
  compiler adds when the gate line accepts the shape have 12,608 bytes: the AMX score array (4,096 bytes), the AMX
  output array `amx_o` (8,192 bytes), three arrays of 64 bytes each, and the flag bits `amx_packed` (128 bytes).
  - The commit before the PR is the source of the builds S, U and j. Its AMX page code declares one more stack
    object: the copy buffer `scratch` (128 floats, line 1798 of `h/tron/models/self_attention.hpp`). Block 5 of the
    PR removes it. The size of this object in the frame was not read. The frame has 13,824 bytes in the builds S, U
    and j and in the PR build (added on 2026-12-04 01:54 UTC after a review).
  - The frame grows by less than 12,608 bytes. The two large AMX arrays lie at the frame bytes of the arrays of the
    normal path: the AMX output array `amx_o` lies at frame byte 1,472, and the AMX score array at frame byte 9,664.
  - By the reading of the critic the growth has two parts. The frame memory of `s_pages` (4,096 bytes) now also
    holds `amx_o` (8,192 bytes), so it grew by 4,096 bytes. Four new objects add 320 bytes (3 × 64 + 128).
- **The AMX page code never runs on the AMD CPU.** All 340 attention statistics files of the block search say
  `amx_available` false. The 36 files of the sampler runs count 0 AMX visits. The 304 files of the counted passes
  hold no visit counts.
- **A part of the added code runs on every CPU.** It is the run-time check in front of the AMX page code. Per call
  of the attention kernel: 1 call of `available()` (the check whether the CPU has AMX), a zero fill of `amx_packed` (a set of flag bits, 128 bytes), 1 byte store, and 1
  byte compare at the exit. Per query token and KV page: 1 byte compare and 1 pointer test. The compiled loop per
  key token has 208 instructions in build S, 207 in the PR build, and 204 in the build of arm C. These are counts of
  compiled code, not of executed instructions.
- **So one item of this record was too strong.** The item "Neither change acts through instructions that run" of
  the section "What the results say" did not hold for the gate line. It is corrected in place.
- **The runs give an upper limit for the cost of this code. They do not show that the cost is zero.** The gate line
  alone gives −0.20 % (pair C to S, interval −0.46 to +0.05). The interval contains 0, and copies of one build differ
  by up to 0.9 %.
- **The gate line acts on decode perf through the stack place.** The larger frame and the new frame byte of
  `s_pages` together move the start of the score array by 576 bytes inside its memory page: from byte 1,984 to byte
  2,560 without the second buffer, and from byte 4,032 to byte 512 with it. Byte 512 is the slow place. The
  fixed-place runs support this conclusion: C to V −3.40 %, C to K −2.95 %, C to W −0.05 %.

### Question 2 of jhan: "h/tron/kernels/amx_attn_transpose.hpp has code changes, is it part of the 5 blocks as you experimented reverting? If not, why not?"

Answer: yes. The file is block 3 (transpose in a header), and build h takes block 3 out of the PR.

- **All 67 code lines of the file lie in block 3,** and in no other block (table of the blocks, row
  `amx_attn_transpose.hpp` 1-94).
- **What the patch of build h does** (`patches/revert-3-transpose.patch`). It removes the include of the header and
  the one call of `transpose_scores` in `src/tron/kernels/amx_attn.cpp`. It puts back the transpose loop of the
  commit before the PR (33 lines, 28 of them code lines, by the count of the verifier) and the constant
  `TILE_FP32S` (the count of 32-bit floats in one tile, the register of the AMX instructions).
- **The header file stays on disk, and it is not compiled into build h.** No product file includes it any more. The
  debug line table of a build maps its code bytes to source lines. The table of the PR build names the file in 147
  rows. The table of build h names it in 0 rows.
- **Build h keeps the loss.** Against the reference it gives −2.96 % in the passes 501 to 504 (interval −3.20 to
  −2.73) and −3.01 % over the 8 passes 501 to 508 (interval −3.18 to −2.84). Against the PR build it gives −0.30 %
  over 8 passes (interval −0.39 to −0.20).
- **Block 3 changes neither the attention kernel nor the stack data.** In build h and in the PR build the attention
  kernel has the same size, the same instruction count and the same frame (13,181 bytes, 2,316 instructions, 13,824
  bytes). The TLS block is the same too (16,497 bytes).
- **The code of block 3 lies in the QK kernel only, and the QK kernel never runs on the AMD CPU.** The table below
  shows the compiled functions of the QK kernel.
- **Build h is not a copy of the PR build.** It comes from the build machine sw-dev-01, and the PR build of arm D
  comes from delphi-3b35. Its 16-head QK kernel is 216 bytes larger (1,487 against 1,271 bytes). So 29,178 functions
  behind that kernel start at addresses that differ by 16 bytes modulo 64 from those of the PR build (64 bytes is
  one cache line of the CPU). The pair D to h (−0.30 %) therefore mixes
  block 3 with these differences and with the level of one copy. The item of the section "What the results say"
  that used this pair now says so.

| Build | Compiled functions of the QK kernel | Size of each (bytes) |
|---|---|---|
| C (commit before the PR) | 1 | 1,487 |
| D (PR 5022) | 2 | 1,487 (4 heads), 1,271 (16 heads) |
| h (PR without block 3) | 2 | 1,487 (4 heads), 1,487 (16 heads) |

### Question 3 of jhan: "I am confused at your explanation, 'second P: thread-local block 14,449 -> 16,497 bytes', what is second P? weights_times_v_128x4 is a template function declaration here."

jhan asked this at a note of the result page. The note stood at the code line 253 of `src/tron/kernels/amx_attn.cpp`,
`template void weights_times_v_128x4<GROUP_HEADS_16>(`.

Answer: "second P" is a note of the page. It is not code of that line. It means the second copy of the thread-local
buffer `P` (2,048 bytes), the copy that belongs to the 16-head PV kernel. jhan wrote that the line is a declaration
of a template function. That is right: in the C++ grammar an explicit instantiation is a declaration. But the line
declares no new function and no `P`. The note stood at a line that shows no `P`, and it did not say what the line
does.

- **`P` is declared once,** at line 198 of `amx_attn.cpp`, inside the function `weights_times_v_128x4`. PR 5022 did
  not change that line. It made the function a template with the head count as its parameter (lines 183 to 185).
- **The lines 251 to 254 are two explicit instantiations** (the C++ standard calls this form an explicit
  instantiation definition). An explicit instantiation is a C++ statement that makes the compiler emit the code of
  a template for one argument in the source file that holds the statement. The lines 251 to 252 do
  it for 4 heads, and the lines 253 to 254 for 16 heads.
- **Each compiled function of a template has its own copy of a thread-local variable inside it.** So two compiled
  functions hold two buffers `P`. The comment of the PR at the lines 195 to 197 says the same.
- **The statement for 16 heads creates the second `P` without any caller.** Build g (the PR without the gate line)
  holds 0 references to the 16-head PV kernel: no call, no jump, no stored address, and no relocation entry (a note
  for the loader to write an address). It still holds both buffers `P` and a TLS block of 16,497 bytes.
- **The statements are needed by the C++ rule. No build without them was made.** `amx_attn.cpp` is the only source file that is compiled with the AMX options, and
  the body of the template stands in that file only. So no other source file can compile the function.
- **The second `P` is the whole difference of the TLS blocks:** 16,497 − 14,449 = 2,048 bytes, the size of one
  buffer `P`. The lists of the thread-local symbols of the builds of the arms C and D differ in the `P` symbols
  only, apart from one 16-byte symbol of the Rust library. The name of that symbol ends with a number that differs
  between the two builds (file `verify-q3-second-p/v2-tls-symbol-diff.txt`).
- **Why 2,048 bytes matter.** The TLS block lies at the top of every thread stack, so a larger block moves the stack
  data of the thread. The second buffer alone gave −1.21 % over 8 passes (pair C to T, interval −1.45 to −0.97).

Each buffer of the table has 2,048 bytes.

| Build | Compiled functions of the PV kernel, with the size of each (bytes) | Thread-local buffers of the PV kernel, with the offset in the TLS block (bytes) | TLS block (bytes) |
|---|---|---|---|
| C (commit before the PR) | 1: 706 | `P` at 5,696 | 14,449 |
| T (commit before the PR + a plain second buffer) | 1: 713 | `P` at 5,696, `P_second` at 7,744 | 16,497 |
| D (PR 5022) | 2: 680 (4 heads), 1,269 (16 heads) | `P` of the 4-head function at 5,696, `P` of the 16-head function at 7,744 | 16,497 |
| g (PR without the gate line) | 2: 680 (4 heads), 1,269 (16 heads) | `P` of the 4-head function at 5,696, `P` of the 16-head function at 7,744 | 16,497 |
| b (PR with one buffer for both functions) | 2: 706 (4 heads), 1,367 (16 heads) | `pv_weights_one_buffer` at 5,696 | 14,449 |

### Build j

Build j answers one part of question 1: does the one-line test form of the gate line give another build than the
code form of the PR? It does not.

- **Patch:** `patches/gate-line-pr-form.patch` on the commit before the PR (`1a7e0b637e`). It adds the constant
  `GROUP_HEADS_16` with its compile-time check, the function `group_heads_ok`, and its use in `shape_ok` (12
  changed source lines, record `build/build-j.diff`).
- **Where and how:** on the build machine sw-dev-01, in the tree
  `/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-build/swd-s` (the tree of the builds S and U), with clang
  19.1.7 and 4 jobs.
- **Times (record `build/build-j.log`):** start 2026-12-03 23:05:49 UTC. The compile and link step ended at 23:10:58
  UTC after 309 s. The build script ended at 23:11:01 UTC with the marker "ok".
- **Result:** copied to the agent machine as `swdbuild.j-1a7e0b63` (folder
  `ai-runs/pr5022-bisect-20261202-stage/unpacked`). rinzler has 155,342,768 bytes and the sha256
  `891c56b0df0fb46918a507b2f88d66e5c93ae1ee2cef8c758fb0626d6bf106e0`.
- **Build j equals build S byte for byte.** `asm-check.py` compared all 155,342,768 bytes and both sha256 values.
- **Build j never ran on a test machine.** It needs no run. Every result of build S (arms S and K) holds for it.

### What these checks do not cover

- **Why the stack place is slow on the AMD CPU and not on the Intel CPU is not answered.** The answers end at "this
  stack place is slow". They name no cause inside the CPU, and they prove no difference between the two systems.
- **Nightly builds (all models).** The answers are shown for our builds (2 models). A nightly build has no full
  symbol table and no debug data. So the evidence there is weaker. It has two parts. No name of a gate function stands in
  the dynamic symbol table (876 entries) or in any other part of a nightly build. The preset of the nightly package
  sets the same build type (RelWithDebInfo) and the same AMX option (TRON_AMX_DISPATCH on) as our builds. The
  check: build both commits with all models and with a full symbol table by the nightly
  recipe, then repeat the symbol check and the call check.
- **No whole build was disassembled.** "No call anywhere in a build" rests on four facts: no symbol of a gate
  function, uses at compile time only in the source, no gate call in the listed attention kernels, and build j
  equal to build S. The check: `llvm-dwarfdump --name=group_heads_ok --name=shape_ok` on the PR build, on the build
  machine (`llvm-dwarfdump` is the LLVM tool that prints the debug data of a build).
- **Build j, two small limits.** Its patch puts `group_heads_ok` behind the constant `Q_PACK_ELEMS_2048` and its
  compile-time check (2 code lines). The PR puts it in front of them. The patch leaves the comments of the PR out.
  The compiler cache was on, and its counters were not read. The step times (280.8 s and 106.9 s for the two model
  objects) and 14 of 14 recompiled objects show that the compiler ran and did not take the objects from its cache.
  The check: one more build
  of j with the cache off, and a sha256 compare.
- **The other parts of the frame.** The growth of the frame is split into 4,096 bytes of the frame memory that
  `amx_o` shares with `s_pages`, and 320 bytes of four new objects (question 1). Which variable lies in each other
  part of the frame was not read. So "no other part of the frame changed its size" is not shown. The check: the variable locations of the attention kernel in the builds of the arms C and D, read with
  `llvm-dwarfdump` on the build machine.
- **Build S at two stack places never ran in the same passes.** Arm S (byte 2,560) ran in the passes 201 to 204.
  Arm K (the same build at byte 512) ran in the passes 301 to 304. Each was compared with the reference in its own
  passes. The check: 4 passes with the arms C, S, K and V in one queue.
- **The cost of the run-time check that the gate line adds on every CPU has an upper limit. It is not shown to be
  zero.** Three pairs give the limit: C to S −0.20 %, C to Z −0.24 % and C to W −0.05 %. Each interval contains 0, and copies of one build differ by
  up to 0.9 %. The check: several copies of the build of arm C and of build S, with the score array of both at byte
  1,984, over 8 passes.
- **Which data in the frame cost the time.** The block search moves whole stack frames. That the score array costs
  the time comes from the probe builds of 2026-11-29 on andoria-11, another AMD machine. The check: the probe build
  on andoria-07 with `s_pages` alone at byte 512.
- **No stored CPU flag line shows that the CPU of andoria-07 lacks AMX.** The stored facts are `amx_available` false
  in all 340 statistics files and 0 AMX visits in the 36 files of the sampler runs. The check: `grep -c amx_tile
  /proc/cpuinfo` on andoria-07 at the next run there.
- **The cause of the difference of the pair D to h (−0.30 % over 8 passes) is not known.** Three possible causes
  are not separated: the level of
  the one copy of build h, the other build machine, and the 16-byte shift of 29,178 functions. The check: a build
  of the unpatched PR on sw-dev-01 beside build h, several copies of each, in the same passes.
- **Block 3 was never added to the commit before the PR.** As the PR wrote it, the header does not compile there.
  It needs `group_heads_ok` of block 1, and its call needs the template parameter of block 2. This was checked with
  g++ 11.4, not with the clang 19.1.7 of the builds. This compile check was made on 2026-12-03, after the search.
  This record holds no sentence with the reason why block 3 was left out of that direction. The plan of the search
  names the blocks 4 and 5 as the next builds for the case that the pair U to D is not "stable" (section "Predicted
  results of the search"). It does not name block 3. The check: a test form of the header without its `requires` clause, called for 4
  heads, and a comparison of its QK kernel with `kernel-pair.py`.
- **No build takes block 3 out together with another block.** The check: one build with the patches
  `revert-3-transpose.patch`, `revert-4-zero-fill.patch` and `revert-5-copy.patch` together, several copies, beside
  the PR build.
- **The effect of block 3 where its code runs (a CPU with AMX) is not measured.** In build h
  its 16-head QK kernel stores 4 of the 16 score rows. So build h cannot be used for that. The check: a revert form that still serves 16 rows,
  run on an Intel machine with AMX. The rules of this work allow no test on an Intel machine.
- **No build of the PR without the explicit instantiation for 16 heads exists.** Hypothesis, not tested: the PR
  without the lines 253 to 254 does not link, because the attention kernel of Muse Glimmer calls the 16-head PV
  kernel and no source file would compile it. The check: that build, and a build of the PR without the gate line
  and without these lines, both read with `tls_read.py`.
- **Nightly builds: the cause of 64 bytes of the TLS block is not known.** In the nightly builds (all models) the TLS block
  grows by 2,112 bytes (17,809 to 19,921 bytes). In our builds (2 models) the second `P` gives a growth of 2,048
  bytes. A nightly build has no full symbol table, so its buffer `P` was not read. If the nightly build of Nov 26 holds
  the same second `P`, the cause of the other 64 bytes is not known. The nightly range holds PR 5022 and other
  commits. The check: the thread-local symbol lists of builds of the two commits with all models
  and with a full symbol table.
- **The direction of the shift is not measured.** The stack places are measured modulo 4,096 bytes. There a shift
  of 2,048 bytes up and a shift of 2,048 bytes down look the same. The direction (down) comes from the rule for the
  stack pointer inside the kernel (section "Desk read of the existing builds"). The check: the absolute stack addresses of a worker thread against the top of its stack mapping, in the
  sampler data of the builds of the arms C and T.
- **Limits of the tools.** The agent machine has no LLVM tools, and its GNU tools (binutils 2.38) cannot read the
  debug line data of clang 19. The verifiers used their own readers, written in Python. The C++ rules were read in
  the working draft of the standard, not in the C++23 text that tron compiles with. The compile checks used g++
  11.4, not the clang 19.1.7 of the builds.
- **Already in this record:** the difference of the pair V to K (+0.47 %) is not attributed (section "What the
  results say", item "A small part is not attributed").
- **Questions on a fix, which belong to the fix reports:** Would the frame stay at 9,408 bytes if the AMX page code were not
  inlined? Can the PR avoid the second `P`?

### The state left behind

- **Build tree on sw-dev-01.** The tree `swd-s` now holds the source of build j: the commit before the PR plus
  `gate-line-pr-form.patch`. Until 2026-12-03 23:05:39 UTC it held the source of build U. The source difference of
  build U is kept as `asm-check-20261203/q1-gate-build/build/tree-s-before-reset.diff`.
- **tron repository `~/workspace/tron`.** It holds one unreferenced blob, `300eff4041` (a stored file content that
  no commit and no branch points to). The blob is the header `amx_attn_iface.hpp` with the patch of build j. The
  patch check of 2026-12-03 23:05:06 UTC wrote it with `git apply --cached` and a scratch index (a temporary index
  file outside the repository). No file of the work tree and no branch changed.
- **Evidence folder `exec/results/pr5022-bisect-20261202/asm-check-20261203`,** with its sub-folders:
  - `q1-gate-asm`, `q1-gate-build`, `q2-block3`, `q3-second-p`: the files of the four checks.
  - `verify-q1-gate-asm`, `verify-q1-gate-build`, `verify-q2-block3`, `verify-q3-second-p`: the files of the four
    verifiers.
  - `critic`: the files of the critic.
  - `page-before`: copies of the result page, of its generator, of this file and of the block list, as they were
    before the changes of 2026-12-04.
  - `scratch`: one test output of the page generator.
  - Files: `workflow-result.json`, `summary.json`, `summary.md`.
- **Left in the evidence folder:** `q3-second-p/toy` holds the object files and programs of a small C++ example (240
  KiB on disk). A safety check did not let the agent delete them.
- **Staged build:** `swdbuild.j-1a7e0b63` stays beside the other staged builds, under
  `/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked`.
- **Patch comment.** The comment of `patches/gate-line.patch` says that the build is for the AMD CPU, and that its
  result on a machine with AMX would be wrong. The comment of `patches/gate-line-pr-form.patch` does not carry this
  warning. The two patches give the same build, so the warning holds for build j too. The comment of
  `patches/gate-line.patch` also says "where the branch never runs". This is the old wording. The AMX page code
  never runs on the AMD CPU, and the run-time check in front of it runs on every CPU. The patch file is not
  changed: it is the source of the builds S and U.

## Test of jhan of 2026-12-04: the gate set to `return false` (builds o and l (lower-case L), passes 601 to 604)

Short version of this section. jhan asked for the PR with `return false` in the gate function `shape_ok`, and he
expected no decode perf loss on the AMD CPU. That build still loses decode perf against the commit before the PR:
1.40 % in the first copy and 1.07 % in the second copy (4 passes on the AMD test machine andoria-07). A second build
that also leaves out the three explicit instantiations for 16 heads shows no loss of 0.85 % or more (−0.22 %, 97.5 %
confidence interval −0.52 to +0.08 %).

More detail:

- The limit 0.85 % is half of the nightly loss of 1.7 %.
- The desk read shows what `return false` changes. It takes the AMX code out of the attention kernel. It leaves the
  second buffer `P` in the build.
- So the build keeps the stack place of build g, the PR without the gate line (measured in the sampler run of pass
  9601). Earlier runs of this record showed a loss at this stack place (C to Q −1.44 %).
- The second build has one `P` and the stack place of the commit before the PR (measured in the sampler run of pass
  9602). jhan did not ask for this build.
- The runs of this test do not separate the buffer in the build from the stack place.
- This test does not answer why the loss shows on the AMD CPU and not on the Intel CPU.

### Gate-off test: the task text and how I read it

The task text of jhan (2026-12-04 06:41 UTC), verbatim: "Please do one more text, when reverting block 1, instead of
`return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);`, just do
`return False;`. This basically tell compiler not to bring in Muse Glimmer AMX code at all, neither the data
associated with it, right? E.g. the 2nd P. So we shall see no regression at AMD. But we will still cannot get rid off
the code for AMD because we build one binary for both processors and cpuid read is at run time. Anyway, please do the
above test to confirm my understanding"

Words of this section:

- Gate-off test = this test: the PR with `return false` in the gate.
- Gate = the compile-time condition `shape_ok` (`amx_attn_iface.hpp`, lines 159 to 161). The tron source calls it the
  shape half of the gate: the gate function `eligible` is true when `shape_ok` and `query_scalar_ok` are both true.
  This section says "gate" for `shape_ok` alone.
- Kernel = attention kernel (word list at the top): the compiled function `apply_page_range` of one model. "The
  kernel" without a model name is the kernel of Muse Glimmer. Each model has three compiled copies of its kernel.
- AMX kernels = the functions `pack_q_group_128x4`, `qk_rowmajor_128x4` and `weights_times_v_128x4` of
  `amx_attn.cpp`. An explicit instantiation compiles each of them once per value of the template parameter
  `group_heads` (4 or 16 query heads per KV head).
- AMX page code = the function `apply_dense_amx_page`, which serves one KV page with the AMX kernels. The compiler
  copies it into the attention kernel of every model shape that the gate accepts.
- Run-time check = the code in front of the AMX page code that decides at every call whether the AMX page code may
  run.
- Loop per key token = the loop of the kernel that runs on the AMD CPU (the AVX path).
- Stack place (short: place) = the offsets of the stack pointer and of the arrays `s_pages` and `dot_q` inside the
  kernel, each modulo 4,096 bytes.
- Desk read = an inspection of the compiled builds with tools (`readelf`, `objdump`, the scripts of this record),
  without a run on a test machine.
- Sampler run = a run with the stack pointer sampler, a tool that reads the stack pointer of the engine threads. A
  sampler run is never counted.
- Round = one repeat of the request set inside a run. A counted run has 4 rounds.
- Build l and arm l carry a lower-case L, not the digit 1 and not a capital i. Arm o carries a lower-case o, not the
  digit 0. Arm p (lower case) is a second copy of the build of arm o. It is not the buffer `P`.
- The other arms: arm C is the commit before the PR (the reference). Arm D is the PR. Arm g is the PR without the
  gate line (revert build g of 2026-12-03). Arm n is the PR without the gate line and with one buffer `P`. Arm T is
  the commit before the PR plus a second thread-local buffer. Arm Q is the build of arm C, moved to the stack place
  of arm T by the glibc setting 1,920. Arm W is the PR build, moved to the stack place of arm C by the glibc setting
  2,496.

How I read the task text. This list was written at 16:05 UTC, after the builds and the desk read, and before the
runs. The first two points are the reading that the patch of 06:41 UTC follows. The split into statements comes from
the design review.

- The base is the PR commit `67a380d9c0`, as in the revert builds ("when reverting block 1").
- The changed function is `shape_ok`. Its body becomes `return false;`. The source line that the patch replaces is
  `return model_head_size == HEAD_SIZE_128 && group_heads_ok(model_kv_mul);`. jhan quotes another form of the same
  condition: `(model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16)` in place of the call
  `group_heads_ok(model_kv_mul)`. That form comes from `gate-line.patch`, the patch of the earlier search build S.
  Both forms give the same build (build j equals build S byte for byte).
- The text of jhan holds four statements:
  - (a) `return false` keeps the AMX code of Muse Glimmer out of the build.
  - (b) It keeps the data of that code out, for example the second buffer `P`.
  - (c) So the build shows no decode perf loss on the AMD CPU.
  - (d) One package serves both CPUs and the CPU check runs at run time, so the AMX code cannot be left out for the
    AMD CPU. (Statement (d) was added to this list on 2026-12-04 16:24 UTC, after the record review. The desk read
    had answered it before.)
- The desk read answers (a), (b) and (d). The runs answer (c).

### Gate-off test: the two builds

Both builds were made on 2026-12-04 on the build machine sw-dev-01 with `build-revert-chain.sh`. jhan's rule of
2026-12-02 allows a build to start without his approval. Both are our builds (2 models) of the PR commit plus
patches. The patches are applied in the work tree. No commit is made in the tron repository.

| Build | Patches | Meaning | Asked by jhan |
|---|---|---|---|
| o | `gate-return-false.patch` | `shape_ok` returns false. No model shape gets the AMX branch | yes |
| l (lower-case L) | `gate-return-false.patch`, `no-16-head-instantiations.patch` | as build o, and the three explicit instantiations for 16 heads at the end of `amx_attn.cpp` are taken out | no, I added this build |

Why build l. I started build l together with build o at 06:44:33 UTC. My reading of the tron source had predicted
that the second `P` stays in build o. The desk read (from 06:52 UTC) confirmed that prediction (see the desk read
below). Build l holds no AMX code and no AMX data for 16 heads. So, as I read the text of jhan, build l is the build
that his text describes.

Both builds started at 06:44:33 UTC, and the build script ended each with its end marker "ok". Build o took 327 s in
the work tree `swd-r1`. Build l took 322 s in the work tree `swd-r2`. Both durations are from the build records. The
builds are stored under the names `swdbuild.o-67a380d9` and `swdbuild.l-67a380d9`. First 16 digits of the sha256 of
rinzler: build o `e977044844b727c0` (155,271,248 bytes), build l `5aa7eda895568e5c` (155,260,792 bytes). The compiler
gave 28 warnings per build, all for the two unused parameters of `shape_ok`.

Both builds are test builds for the AMD CPU. Do not use them for a run with the model llama-3.1-8b. In these builds
the llama kernel has no AMX branch, and its frame has 2,432 bytes against 10,752 bytes in the PR build. So its stack
place differs, and a llama result of these builds would not compare with the other builds.

### Gate-off test: desk read of the builds (2026-12-04 06:52 to 07:41 UTC, before any run)

One AI agent read the builds with the tools of this record (`kernel-pair.py`, `tls_read.py`, `places.py`). A second
AI agent (the verifier) measured the numbers again with other commands (`readelf`, `objdump`, its own scripts). Of
its 70 claims, 65 are confirmed and 4 were not checked. 1 count was corrected: 32 thread-local symbols lie in front
of the second `P`, not 34. This section does not use that count. No conclusion changed. A third AI agent read the
tron source and the CMake build files (folder `source`). A fourth reviewed the run design (folder `design-review`).
Evidence: `exec/results/pr5022-bisect-20261202/gate-off-20261204` (folders
`desk`, `verify-desk`, `source`, `design-review`), raw kernel comparisons `build/kernel-pair-o-g.txt`,
`kernel-pair-o-C.txt`, `kernel-pair-o-D.txt`, `kernel-pair-l-n.txt`, `kernel-pair-l-C.txt`, `kernel-pair-o-l.txt`.

| Build | TLS block (bytes) | Buffers `P` (count) | AMX kernel functions in the build | References to them | Kernel frame (bytes) | Kernel instructions (count) | Calls of AMX functions in the kernel | Kernel compared with |
|---|---|---|---|---|---|---|---|---|
| commit before PR 5022 (arm C) | 14,449 | 1 | 3 | 4-head functions: 3 calls each, from the three copies of the llama kernel | 9,408 | 1,771 | 0 | |
| PR 5022 (arm D) | 16,497 | 2 | 6 | 4-head functions: 3 calls each. 16-head functions: 3 calls each, from the three copies of the kernel of Muse Glimmer | 13,824 | 2,316 | 6 | |
| g, PR without the gate line | 16,497 | 2 | 6 | 4-head functions: 3 calls each. 16-head functions: 0 calls | 9,408 | 1,771 | 0 | |
| o, PR with `return false` | 16,497 | 2 (at the bytes 5,696 and 7,744 of the TLS block) | 6 (16,877 bytes) | 0 calls for all six | 9,408 | 1,771 | 0 | build g: equal in all 1,771 instructions |
| l (lower-case L), as o without the 16-head instantiations | 14,449 | 1 (at byte 5,696 of the TLS block) | 3 (6,005 bytes) | 0 calls for all three | 9,408 | 1,771 | 0 | build n: equal in all 1,771 instructions |

What the desk read shows, with no run:

- Statement (a) is true in part. The kernel of Muse Glimmer in build o contains no AMX page code. It has 0 calls of
  AMX functions. It equals the kernel of build g in all 1,771 instructions. But the three AMX kernels for 16 heads
  are still in the build. Nothing calls them.
- Statement (b) is not true for the example that jhan names. The second `P` is in build o. The TLS block of build o
  has 16,497 bytes, the size of the PR build. The list of the thread-local symbols of build o equals the list of
  build g in every name, size and position in the TLS block. The other data of the AMX code, its stack objects in the
  kernel, does go (see the fourth point).
- Why the second `P` stays. `P` belongs to the 16-head compiled function of `weights_times_v_128x4`. The explicit
  instantiation at the lines 253 to 254 of `amx_attn.cpp` makes the compiler emit that function, with or without a
  caller. The template of the function has a `requires` clause that uses `group_heads_ok` (lines 183 to 184). Neither
  the template nor the explicit instantiation uses `shape_ok`. The link step also removes nothing. The linker option
  `--gc-sections` removes sections that nothing refers to. The build file `build.ninja` of the work tree `swd-r1`
  does not contain it. The tron build files have macros for this option and for link-time optimization
  (`gc_sections()` and `lto()`). A comment at `src/CMakeLists.txt` lines 170 to 172 says that these macros do nothing
  at present. The comment names positron-ai/tron#4944.
- What `return false` does remove: the AMX page code, its run-time check and its stack objects, in the attention
  kernels of both models. The llama kernel has 9,528 bytes in build o, against 12,962 bytes in the PR build (frame
  2,432 against 10,752 bytes, 0 against 6 calls of AMX functions). One source line with a call of `available()` (the run-time CPU check) stays: line 478 of `self_attention.hpp`, in
  the constructor of the attention state. Build o has 6 calls from it (3 copies of the constructor per model). This
  line does not depend on `shape_ok`.
- Build l has one `P`. Its TLS block has 14,449 bytes, and every thread-local symbol has the position that it has in
  the build of arm C. No symbol of build l names a function that is compiled for 16 heads. So for build l the
  statements (a) and (b) are true for the 16-head code and its buffer `P`. The three AMX kernels for 4 heads and
  their one `P` are still in build l, and nothing calls them.
- Statement (d). Both facts are right. The CPU check runs at run time: `cpuid` is executed once per process
  (`amx_attn.cpp` line 87). One package serves both CPUs: the preset `deb` of the nightly package sets the build
  option `TRON_AMX_DISPATCH` to ON, and this option compiles the AMX kernels into the build. The conclusion is true in
  part. It is true for the AMX kernel functions: the one package must contain them, as long as the Intel CPU uses
  them. It does not follow for the loss. This record ties the loss on the AMD CPU to the place of stack data, not to
  the presence of the AMX code. Two source facts set that place, and both can change inside the one build: the frame
  growth of the kernel (the inlined AMX page code) and the second `P` (one `P` per explicit instantiation). Arm b of
  this record is the PR with one shared buffer `P`, with the AMX page code of Muse Glimmer kept. It gave −0.12 %
  against arm C (interval −0.41 to +0.17 %, passes 501 to 504).

Differences outside the kernel of Muse Glimmer. They limit what the pairs g to o and g to p can show.

- Build o differs from build g in the three copies of the llama kernel and in 5 helper functions that only build g
  has. So code addresses differ.
- The kernel of Muse Glimmer and its loop per key token start 384 bytes lower in build o than in build g, at the same
  address modulo 64 bytes (64 bytes is one cache line).
- 24,937 of the 81,333 matched function symbols start at another address modulo 64 bytes. 22,633 of them lie 48 bytes
  higher modulo 64 in build g than in build o. 2,304 lie 16 bytes higher. None of the 10,297 symbols with
  `Muse_Glimmer` in the name is among them.
- Which of the moved functions run while Muse Glimmer decodes is not shown.
- Build l against build n (not a pair of these passes): 4 functions differ (the three copies of the llama kernel and
  the 4-head PV kernel, 680 against 706 bytes), 8 functions exist in build n only, the kernel of Muse Glimmer starts
  512 bytes lower, and 7,721 function symbols start at another address modulo 64 bytes.

### Gate-off test: predicted places (written 2026-12-04 16:05 UTC, before the runs; all at the glibc setting 3,968)

| Arm | Build | Stack pointer offset | `s_pages` offset | `dot_q` offset | The same place as |
|---|---|---|---|---|---|
| o | PR with `return false` | 3,456 | 4,032 | 512 | arms g, T and Q |
| p | second copy of the build of arm o | 3,456 | 4,032 | 512 | arm o (not measured by a sampler run) |
| l | as o without the 16-head instantiations | 1,408 | 1,984 | 2,560 | arms C and n |

### Gate-off test: predicted results and the reading rule (written 2026-12-04 16:05 UTC, before the runs)

Counted passes 601 to 604, cell G, arms C D g o p l, 4 rounds per run, random arm order per pass, no measurement
tool. Before them, two sampler runs measure the stack place of the arms o and l (passes 9601 and 9602, never
counted). Arms file `arms/gate-off.arms`, spec `specs/sp-gateoff.spec`, copy `scripts-07`. Arm g is the revert build
of 2026-12-03, as the comparison at the place of arm o. Same decision rule as before (limit 0.85 % decode perf,
97.5 % interval).

| Pair | Prediction | Source of the prediction |
|---|---|---|
| C to D (whole PR) | "loss", −2.4 to −3.4 % | passes 101 to 104, 201 to 204, 501 to 508: −2.66 to −2.86 % |
| C to g | mean −0.9 to −2.0 %, whole interval below 0, "loss" or "open" | passes 501 to 504: −1.63 % |
| C to o, C to p (the pairs of the rule) | mean −0.9 to −2.0 %, whole interval below 0, "loss" or "open" | kernel, TLS block and predicted place of arm g. Three arms at this place gave −1.21 % (T), −1.44 % (Q) and −1.63 % (g) |
| g to o, g to p, o to p | mean inside ±0.9 % | the same kernel at the same place. A mean up to 0.9 % is not read as an effect of a build (the yardstick of this record for copies) |
| C to l | inside ±0.85 %, "stable" in both directions | kernel, TLS block and place of arm C. C to n gave +0.10 % |
| o to l, p to l | +0.9 to +2.0 % | the reverse of C to o |
| D to g, D to o, D to p | +0.6 to +1.6 % | passes 501 to 504: D to g +1.08 % |
| D to l | +2.4 to +3.6 % | the reverse of C to D |

What jhan expects for the pairs of the rule: no loss, so "stable".

How the result will be read (fixed before the runs):

- Statement (c) of jhan holds when both pairs C to o and C to p are "stable" in both directions.
- My prediction holds when both whole intervals lie below 0 and both means lie between −0.9 and −2.0 %.
- Every other result is "not decided".
- Only the pairs C to o and C to p can start the 4 more passes of the rule (605 to 608, all six arms). In that case
  the passes 605 to 608 start directly, and `restore-hugepages.sh` runs once, after the last queue.
- Arm l is read as: with the 16-head kernels and the second `P` out of the build, the build sits at the reference
  place and has the result of that place. Arm l cannot say whether a loss goes with the data in the build or with
  the stack place: both change at once. The fixed-place runs of this record separate the two (C to W −0.05 %, C to Q
  −1.44 %).
- No pair is read before the marker of the counted queue.

Read-out command: `analyze.py <results> 601-604 --level L2 --pairs
C:D,C:g,C:o,C:p,C:l,g:o,g:p,o:p,D:g,D:o,D:p,D:l,o:l,p:l --two-sided C:o,C:p,C:l,g:o,g:p,o:p --json
analysis-gateoff.json`.

### Gate-off test: notes on the two sub-sections above, added after the record review (2026-12-04 16:26 UTC)

The two sub-sections above stay as they were written at 16:05 UTC. Two AI agents reviewed this section (workflow
`pr5022-gate-off-record-review`, ended 16:20 UTC, result file `gate-off-20261204/workflow-record-review.json`). They
found terms without a definition and sentences that a reader can take in two ways. This sub-section adds the
definitions and the plain forms. It changes no predicted number and no condition of the reading rule.

State at the time of writing: the counted queue was running. The queue watcher (the script `watch-queue.sh`, defined
in the results sub-section) had printed the decode perf of the six arms of pass 601 at 16:21:47 UTC (one value per
arm), and I had seen that line. No pair had been computed with the
read-out tools.

Words of the decision rule (the rule of the earlier runs of this record, tool `analyze.py`):

- A pair "X to Y" is the change of decode perf from arm X to arm Y, in percent of arm X, one value per pass.
- The interval is the 97.5 % confidence interval of the mean of these values.
- The limit is 0.85 % (half of the nightly loss of 1.7 %).
- A pair "in both directions" is a pair that is judged for a loss and for a gain (option `--two-sided`). Here these
  are the pairs C to o, C to p, C to l (lower-case L), g to o, g to p and o to p. For such a pair:
  - "stable" = the whole interval lies between −0.85 % and +0.85 %. This excludes a loss and a gain of 0.85 % or
    more. It does not exclude a smaller one.
  - "loss" = the whole interval lies below −0.85 %. "Gain" = the whole interval lies above +0.85 %.
  - "open" = every other case.
- For the other pairs: "loss" = the whole interval lies below −0.85 %. "No loss of the nightly size" = the whole
  interval lies above −0.85 %. "Open" = every other case.
- The read-out also has a column "Against 0": "shows a loss" when the whole interval lies below 0, "shows a gain"
  when it lies above 0, "contains 0" otherwise. The result text gives this column for the pairs C to o and C to p. So
  a small loss inside the limit is named as a loss that is smaller than the limit, and not as "no loss".

The 4 more passes, in plain form:

- The decision rule gives a pair that is "open" after 4 passes 4 more passes, once.
- In this test only the pairs C to o and C to p count for that ("the pairs of the rule" in the table above means
  these two pairs: they decide statement (c)).
- When one of them is "open" after the passes 601 to 604, the passes 605 to 608 run with all six arms. They start at
  once after the read-out of the passes 601 to 604, with no other step between the two queues.
- `restore-hugepages.sh` (the script that sets the huge page files on andoria-07 back to their recorded sizes) runs
  once, after the last queue.
- When the passes 605 to 608 exist, the three readings of the rule are taken from all 8 passes, as for the passes
  501 to 508 of this record.

What jhan expects and what I predict, in one place:

- jhan expects no loss for build o (pairs C to o and C to p). His reason: `return false` keeps the AMX code of Muse
  Glimmer and its data out of the build, the second `P` included.
- I predict a loss of 0.9 to 2.0 % for build o. My reason: the desk read shows that the second `P` stays. So build o
  has the TLS block size and the predicted stack place of build g, and build g lost 1.63 % against arm C.
- The two differ in one point: whether the second `P` leaves the build.
- For build l, where the second `P` does leave, I predict what jhan expects for build o (C to l inside ±0.85 %).

Notes on single rows and sentences:

- Row "C to o, C to p", column "Source". Arm o has the kernel, the TLS block size and the predicted stack place of
  arm g. Three arms at this stack place lost decode perf against arm C: −1.21 % (C to T), −1.44 % (C to Q) and
  −1.63 % (C to g).
- Row "g to o, g to p, o to p". These arms have the same kernel at the same predicted stack place. 0.9 % is the limit
  of this record for two copies of one build: two copies of the PR build differed by 0.86 % in the passes 501 to
  504. It is not the limit of the decision rule (0.85 %, half of the nightly loss).
- Row "C to l". "Inside ±0.85 %" means the whole interval. The place of arm l was a prediction at 16:05 UTC. The
  kernel of build l equals the kernel of build C in all 1,771 instructions with the call targets masked. 1 call
  names a trace helper with another source line in its name. Arm n has the same kernel, TLS block size and stack
  place, and it gave +0.10 % against arm C.
- Rows "o to l, p to l" and "D to l". Arm l is predicted at the stack place of arm C. So "the reverse of C to o"
  means the pair C to o with the sign turned, and "the reverse of C to D" means the pair C to D with the sign turned.
  A loss of 3.4 % turned is a gain of 3.5 %. The table says 3.6 %, and it stays as written.
- How I will read arm l. If the pair C to l is "stable" in both directions, I read it so: without the 16-head kernels
  and the second `P`, the build has the stack place of arm C, and its decode perf equals that of arm C within the
  limit. The pairs o to l and p to l cannot show whether a loss comes from the data in the build or from the stack
  place. Build l differs from build o in both at once. Two earlier tests of this record separated the two causes.
  The PR build, moved to the stack place of arm C, gave −0.05 % (pair C to W, fixed-place runs, passes 301 to 304).
  The build of arm C, moved to the stack place of arm T, gave −1.44 % (pair C to Q, same-build check, passes 401 to
  404). The sentence above calls both "fixed-place runs". Only C to W is one.
- "No pair is read before the marker of the counted queue" means: I compute and judge no pair before the counted
  queue has written its end marker.
- The text on the runs, plain: the arms are set in the file `arms/gate-off.arms`. The two sampler runs are set in
  `specs/sp-gateoff.spec`. The run scripts are the copy `scripts-07` on andoria-07. Arm g is the revert build g of
  2026-12-03 (the PR without the gate line). It runs again as the comparison arm for arm o: it has the same kernel
  and the same predicted stack place.

### Gate-off test: limits known before the runs

- Arm g runs as one copy. A difference between arm g and arm o below about 0.9 % cannot be read as an effect of the
  build. The code addresses outside the kernel also differ between the two builds (above).
- No two copies of one build have run at this stack place before. The pair o to p is the first.
- One machine, one cell, one prompt length, as in the whole search.
- Another AI agent session of jhan used andoria-07 for short runs of its own test programs until 2026-12-04 06:02
  UTC. jhan answered at 16:01 UTC: "please monitor the other session, after it is done, you can start". The record
  of the other session says that its work is delivered and that it waits for jhan (last run on andoria-07: 06:01:40
  to 06:02:54 UTC). The run scripts of this queue check the load only before a run. (This sentence is wrong. The
  results sub-section holds the correction: the run script takes a second load sample after a run.) So after the queue
  the tool `gate-off-20261204/design-review/collision-check.py` compares the start and end times of the runs of this
  queue with every time stamp of the other work.
- The account bcraig holds 4 huge page files on andoria-07. Their sizes were compared with the stored list before the
  start. jhan was not asked about this account for this queue.
- These runs do not show why decode is slower at this stack place on the AMD CPU and not on the Intel CPU.

### Gate-off test: results (passes 601 to 604, read out on 2026-12-04 at 17:00 UTC)

The counted queue ran from 16:08:30 to 17:00:46 UTC: 4 passes, 24 runs, 0 repeated attempts. These two times are the
start of the first run and the end of the chain of runs (`andoria-07/l2-chain.log`). The queue script had started at
16:08:27 UTC with the check of the arm folders, and it wrote its end line at 17:00:46 UTC
(`andoria-07/queue-counted.log`). The read-out command of this section ran at 17:00:58 UTC (output:
`gate-off-20261204/readout-601-604.txt`, data: `andoria-07/analysis-gateoff.json`). Before that time I computed no
pair. The queue watcher is the script `watch-queue.sh` of this record. It runs on the agent machine, reads the shared
results folder, and prints one line with the decode perf of every arm when a pass is complete. I saw its line of pass
601 at 16:22 UTC and its other three lines after the end of the queue.

Decode perf per arm, mean of the 4 passes. The byte in the third column is the place of the score array `s_pages`
modulo 4,096 bytes:

| Arm | Build | `s_pages` at byte | Decode perf (tokens per second) |
|---|---|---|---|
| C | commit before PR 5022 | 1,984 (measured on 2026-12-02) | 79.576 |
| l (lower-case L) | PR with `return false`, without the 16-head instantiations | 1,984 (measured, pass 9602) | 79.401 |
| p | PR with `return false`, second copy | 4,032 (predicted, as arm o) | 78.721 |
| g | PR without the gate line | 4,032 (measured on 2026-12-03) | 78.628 |
| o | PR with `return false` | 4,032 (measured, pass 9601) | 78.461 |
| D | PR 5022 | 512 (measured on 2026-12-02) | 77.342 |

The 14 pairs, each with the prediction that was fixed before the runs. A value is the change of decode perf from the
first arm to the second arm, in percent of the first arm:

| Pair | Prediction | Mean | 97.5 % interval | Per pass (601 to 604) | Verdict | Against 0 | Prediction held |
|---|---|---|---|---|---|---|---|
| C to D | "loss", −2.4 to −3.4 % | −2.81 % | −3.09 to −2.52 | −2.87  −2.88  −2.88  −2.60 | "loss" | shows a loss | yes |
| C to g | mean −0.9 to −2.0 %, whole interval below 0, "loss" or "open" | −1.19 % | −1.98 to −0.40 | −1.75  −0.96  −1.00  −1.05 | "open" | shows a loss | yes |
| C to o | mean −0.9 to −2.0 %, whole interval below 0, "loss" or "open" | −1.40 % | −1.64 to −1.17 | −1.35  −1.30  −1.40  −1.56 | "loss" (both directions) | shows a loss | yes |
| C to p | mean −0.9 to −2.0 %, whole interval below 0, "loss" or "open" | −1.07 % | −1.28 to −0.87 | −1.16  −1.08  −0.94  −1.11 | "loss" (both directions) | shows a loss | yes |
| C to l | inside ±0.85 %, "stable" in both directions | −0.22 % | −0.52 to +0.08 | −0.32  −0.17  −0.35  −0.04 | "stable" (both directions) | contains 0 | yes |
| g to o | mean inside ±0.9 % | −0.21 % | −1.09 to +0.67 | +0.41  −0.34  −0.40  −0.51 | "open" (both directions) | contains 0 | yes |
| g to p | mean inside ±0.9 % | +0.12 % | −0.57 to +0.81 | +0.60  −0.13  +0.07  −0.07 | "stable" (both directions) | contains 0 | yes |
| o to p | mean inside ±0.9 % | +0.33 % | +0.02 to +0.64 | +0.19  +0.22  +0.47  +0.45 | "stable" (both directions) | shows a gain | yes |
| o to l | +0.9 to +2.0 % | +1.20 % | +0.71 to +1.69 | +1.04  +1.14  +1.06  +1.54 | "no loss of the nightly size" | shows a gain | yes |
| p to l | +0.9 to +2.0 % | +0.86 % | +0.43 to +1.30 | +0.85  +0.92  +0.59  +1.09 | "no loss of the nightly size" | shows a gain | no: the mean lies 0.04 percentage points below the range |
| D to g | +0.6 to +1.6 % | +1.66 % | +0.86 to +2.46 | +1.15  +1.98  +1.93  +1.60 | "no loss of the nightly size" | shows a gain | no: the mean lies 0.06 percentage points above the range |
| D to o | +0.6 to +1.6 % | +1.45 % | +0.92 to +1.97 | +1.56  +1.63  +1.52  +1.07 | "no loss of the nightly size" | shows a gain | yes |
| D to p | +0.6 to +1.6 % | +1.78 % | +1.37 to +2.19 | +1.76  +1.85  +2.00  +1.53 | "no loss of the nightly size" | shows a gain | no: the mean lies 0.18 percentage points above the range |
| D to l | +2.4 to +3.6 % | +2.66 % | +2.48 to +2.84 | +2.62  +2.79  +2.60  +2.63 | "no loss of the nightly size" | shows a gain | yes |

Notes on the table:

- The column "Prediction" holds the text of 16:05 UTC. For the pair C to l, the note of 16:26 UTC (sub-section above)
  says that "inside ±0.85 %" means the whole interval.
- For the 8 pairs without "(both directions)" the read-out tool tests for a loss only. For 6 of them its label is "no
  loss of the nightly size". The label says that the whole interval lies above −0.85 %. All 6 show a gain (column
  "Against 0").

11 of the 14 predictions held. The 3 others missed their range by 0.04 to 0.18 percentage points (p to l, D to g, D to
p). None of them is a pair of the reading rule. The prediction for D to g used +1.08 % from the passes 501 to 504. The
pair gave +1.15 % in pass 601 and +1.60 to +1.98 % in the passes 602 to 604. Arm g ran at two levels in this queue
(see the limits below).

The reading by the rule that was fixed before the runs:

- Statement (c) of jhan does not hold for the build with `return false`. Neither C to o nor C to p is "stable". Both
  are "loss": the whole interval lies below −0.85 %.
- My prediction holds. Both whole intervals lie below 0, and both means (−1.40 % and −1.07 %) lie between −0.9 and −2.0 %.
- Neither pair is "open". So the rule gives no more passes, and the passes 605 to 608 did not run.
- Only the pairs C to o and C to p can start the 4 more passes of the rule. So the pairs C to g and g to o stay "open"
  after 4 passes.
- Caution: the word "loss" for C to p depends on 0.022 percentage points. The upper end of its interval is −0.872 %,
  and the limit is −0.85 %. A change of 0.018 % in one run moves this end to the limit (0.014 tokens per second in the
  run of arm C in pass 603, `gate-off-20261204/verify-integrity/margin_C_p.txt`). The pair is then "open", and the
  rule asks for the passes 605 to 608. The 4 runs of one arm differ by 0.16 to 0.81 % in these passes. So the word
  "loss" for C to p is not firm, and the step "no more passes" is not firm either. The pair C to o lies 0.317
  percentage points from the limit.
- The reading of statement (c) does not depend on this margin. All 8 per-pass values of C to o and C to p lie between
  −0.94 % and −1.56 %. My prediction needs both whole intervals below 0, and the upper end of C to p lies 0.87
  percentage points below 0. More passes would settle the word "loss" for C to p. That step lies outside the rule that
  was fixed before the runs. Whether the passes 605 to 608 run now is a decision of jhan. I did not start them.
- The word "stable" for g to p depends on 0.036 percentage points: the upper end of its interval is +0.814 %, and the
  limit is +0.85 %. g to p is not a pair of the reading rule.

What the pairs show:

- The build with `return false` loses decode perf on the AMD test machine andoria-07. The first copy (arm o) gives
  −1.40 % against arm C (interval −1.64 to −1.17 %). The second copy (arm p) gives −1.07 % (interval −1.28 to
  −0.87 %). That is 50 % and 38 % of the loss of the whole PR in the same passes (−2.81 %). The two copies give two
  values, 0.33 percentage points apart. So the size of the loss of this build is known only to that width.
- The means of the two pairs with build g (the PR without the gate line) lie inside 0.9 %, the limit of this record
  for two copies of one build. g to o gives −0.21 % (interval −1.09 to +0.67 %, "open"). g to p gives +0.12 %
  (interval −0.57 to +0.81 %, "stable"). Both intervals contain 0. The pair g to o does not exclude a difference of up
  to 1.09 %. Arm g ran at two levels in this queue (see the limits below). So these runs do not fix the sign of g to o
  or of g to p.
- The second copy (arm p) is 0.33 % faster than the first copy (arm o) (pair o to p, interval +0.02 to +0.64 %). It is
  faster in all 4 passes and on both engines. Arm p ran before arm o in the passes 601, 602 and 604, and after it in
  pass 603 (+0.47 % in that pass). So the order inside a pass does not explain the sign. Both arms run the same build
  (sha256 `e977044844b727c0`), and the file pages of both copies lie on memory node 0. The stack place of arm p was
  not measured. The copy of arm o had one sampler run before the queue (pass 9601), and the copy of arm p had none.
  The cause of the difference is not known. This is the first pair of two copies at this stack place.
- Build l shows no loss of 0.85 % or more: C to l gives −0.22 % (interval −0.52 to +0.08 %, "stable"). The interval
  contains 0. All 4 passes are below 0. The lower end of the interval is −0.52 %. So the runs do not exclude a loss of
  up to 0.52 %. Arm l ran as one copy.
- Build l is faster than the build with `return false` in all 8 pass values (+0.59 to +1.54 %) and on both engines. o
  to l gives +1.20 % (interval +0.71 to +1.69 %). p to l gives +0.86 % (interval +0.43 to +1.30 %). The mean of p to l
  and the lower ends of both intervals lie below 0.9 %, the limit of this record for two copies of one build. So the
  direction of the difference is supported, and its size is not firm.
- Both engines show the same sign for the three pairs against arm C, and their means differ by 0.06 to 0.11 percentage
  points (`gate-off-20261204/engine-split-601-604.txt`): C to o −1.46 % and −1.35 %, C to p −1.12 % and −1.03 %, C to
  l −0.19 % and −0.25 %. Read with the interval rule for each engine alone, the words differ in two places
  (`gate-off-20261204/verify-results/extras.txt`, part C). C to p is "open" on the engine of port 13000 (interval
  −1.45 to −0.79 %) and "loss" on the engine of port 13001 (interval −1.14 to −0.91 %). C to l is "stable" on both
  engines, and on the engine of port 13001 its whole interval lies below 0 (−0.46 to −0.04 %). C to o is "loss" on
  both engines (intervals −1.81 to −1.10 % and −1.56 to −1.13 %).
- An observation that this section did not predict: the rounds 2 and 4 are slower than the rounds 1 and 3 in every
  arm. The difference is 0.12 % in arm l, 0.31 % in arm C, 0.49 % in arm p, 0.59 % in arm g, 0.61 % in arm o and
  0.83 % in arm D. C to D gives −2.59 % and −2.52 % in the rounds 1 and 3, and −2.98 % and −3.14 % in the rounds 2 and
  4 (`gate-off-20261204/verify-results/extras.txt`, parts B and G). Each round number has its own request set, the
  same in every run. The cause is not known. Hypothesis, not tested: the size of the loss depends on the request set.
  Runs with the request sets in another round order would confirm or reject it.

What the test says about the four statements of jhan:

| Statement | Verdict | Evidence |
|---|---|---|
| (a) `return false` keeps the AMX code of Muse Glimmer out of the build | true in part | True for the attention kernel: 0 calls of AMX functions, and the kernel equals that of build g in all 1,771 instructions (desk read). Not true for the three AMX kernel functions for 16 heads: they stay in the build, and nothing calls them |
| (b) It keeps the data of that code out, for example the second buffer `P` | not true for the second `P` | The second `P` stays, and the TLS block has 16,497 bytes as in the PR build (desk read). The stack objects of the AMX page code are removed: the frame of the kernel has 9,408 bytes against 13,824 bytes in the PR build |
| (c) So the build shows no decode perf loss on the AMD CPU | not true for the build with `return false`. Outside the reading rule: build l (lower-case L), an extra build of this work, shows no loss of 0.85 % or more | C to o −1.40 % and C to p −1.07 %, both "loss". C to l −0.22 %, "stable": one copy, and a loss of up to 0.52 % is not excluded. Build l is the build with `return false` and without the three explicit instantiations for 16 heads, so it has one `P`. The reading rule defines statement (c) through the pairs C to o and C to p only |
| (d) One package serves both CPUs and the CPU check runs at run time, so the AMX code cannot be left out for the AMD CPU | the two facts are right, the conclusion is true in part | The package must hold the AMX kernel functions as long as the Intel CPU uses them (desk read). The loss on the AMD CPU does not follow from that: the runs of this record show that the loss follows the place of the stack data, and arm b (the PR with one shared `P`) gave −0.12 % against arm C in the passes 501 to 504 (interval −0.41 to +0.17 %). Statement (d) makes no claim on the loss. "In part" means: the AMX code must stay in the package, and the loss need not stay with it |

Summary: statement (b) of jhan does not hold for the second `P`. `return false` alone does not take the second `P` out
of the build. So statement (c) does not hold for the build that jhan asked for. Build l, the extra build without the
16-head kernels and without the second `P`, shows no loss of 0.85 % or more. This does not show that the buffer in the
build causes the loss. The PR build with both buffers gave −0.05 % when the glibc setting 2,496 moved its score array
`s_pages` to the byte of arm C (pair C to W, passes 301 to 304).

What these runs cannot show, in addition to the limits above:

- Build l differs from the build with `return false` in five things at once: the three 16-head kernel functions, the
  second `P`, the stack place that follows from the smaller TLS block, the offsets of 58 thread-local variables (2,048
  bytes lower in build l, used in 7,123 functions), and the start address modulo 64 bytes of 30,354 function symbols
  (48 bytes off). The last two are from `gate-off-20261204/desk/symbol-compare-o-l.txt` and from section 8 of
  `desk/desk-read.md`. These runs cannot say which of the five removes the loss.
- Earlier pairs of this record separate the stack place from the code for the builds of the arms C and D. The PR build
  with its score array `s_pages` at the byte of arm C gave −0.05 % (C to W, passes 301 to 304). The build of arm C at
  the stack place of arm T gave −1.44 % (C to Q, passes 401 to 404). No such run exists for the builds o and l. A run
  that would give it, not done: build o and build l at the glibc setting 1,920, with one sampler run each. By the rule
  of the stack place, this setting puts build o at the stack pointer offset 1,408 (the place of arm C) and build l at
  3,456 (the place of the arms g, T and Q). These two offsets are a calculation, not a measurement.
- Arm g ran as one copy, and this copy shows two levels. Its interval is 1.57 percentage points wide (C to g −1.19 %,
  interval −1.98 to −0.40 %, "open"). The intervals of C to o and C to p are 0.47 and 0.41 percentage points wide. The
  run of pass 601 gave 78.211 tokens per second. The runs of the passes 602 to 604 gave 78.682 to 78.844 tokens per
  second. Each round of the run of pass 601 is lower than the round of the same number in the three later runs
  (`gate-off-20261204/rounds-601-604.txt`). The same holds for all 8 users and for both engines
  (`gate-off-20261204/verify-integrity/g601_detail.txt`).
- The two levels of arm g against 2026-12-03. The 4 runs of the same copy in the passes 501 to 504 gave 78.158 to
  78.387 tokens per second. So the run of pass 601 has the level of 2026-12-03. The mean of the three later runs
  (78.767 tokens per second) lies 0.64 % above the mean of the other five runs (78.264). Arm C gave the same decode
  perf on both days (79.574 and 79.576 tokens per second). So C to g gave −1.46 to −1.76 % in 5 runs and −0.96 to
  −1.05 % in 3 runs.
- The share of the loss of the PR that a build gives back is 100 × (1 − loss of the build / loss of the PR), with both
  losses read against arm C in the same passes. With the means of the passes 601 to 604 build g gives back 58 %
  (39 % in the passes 501 to 504, section "What the results say"). By the same formula the two copies of the build
  with `return false` give back 50 % and 62 %. The share of build g in the passes 601 to 604 is less certain than
  its share in the passes 501 to 504: the interval of C to g is 1.57 percentage points wide against 0.51.
- What the two levels do to the pairs with arm g (`gate-off-20261204/verify-integrity/arm_g_two_levels.txt`). A pair
  with arm g can move by 0.63 to 0.65 percentage points. C to g is −1.65 % with the first level and −1.02 % with the second
  level. g to o is +0.25 % or −0.39 %. g to p is +0.58 % or −0.06 %. D to g is +1.19 % or +1.84 %. Both levels keep C
  to g, g to o and g to p inside their predicted ranges. The result "missed by 0.06 percentage points" of D to g
  depends on the level.
- The run of pass 601 was the first counted run of the queue. The first counted runs of the six earlier queues differ
  from the other runs of their arm by −0.07 to +0.14 % (`gate-off-20261204/verify-integrity/first_run_of_queue.txt`).
  So the earlier queues show no effect of the first run. The cause of the two levels is not known, and the files do
  not say which level is the usual one. This record has one earlier case of a copy that changed its level: arm E moved
  by about 0.5 % between the passes 501 to 504 and 505 to 508 (section "What the results say"). Insufficient data: a
  queue with several runs of this copy and of a fresh copy of build g would show which level comes back.
- Arm l ran as one copy. No pair of two copies ran at the stack place of the arms C and l in this test. The lower end
  of C to l (−0.52 %) lies 0.33 percentage points from the limit −0.85 %, and the two copies of the build with `return
  false` differ by 0.33 %. Insufficient data for the difference between two copies at this stack place: a second copy
  of build l in the same passes would give it.
- The file pages of rinzler in the page cache lay on memory node 1 for the arms C (96.2 % of its pages) and D (100 %).
  They lay on memory node 0 for the arms g, o, p and l (100 %; arm g has 6 of 37,921 pages on node 1, and it had none
  there on 2026-12-03) (`andoria-07/filepages-l2-20261204T1608Z.txt`). The arms o, p and l share one node, so the node
  does not explain the difference between build l and the build with `return false`. The pair C to l compares a copy
  on node 1 with a copy on node 0, and it is "stable". The 6 pages of arm g lie on node 1 in all 4 run records of the
  passes 601 to 604, so they do not explain the two levels of arm g. An estimate from the two engines of the arms C
  and l (est., `gate-off-20261204/verify-integrity/engine_ratio.txt`): file pages on the other node cost one engine
  +0.03 % decode perf (interval −0.08 to +0.14 %), so no cost shows.
- The test ran on one machine, in one cell (Muse Glimmer, 2 engines, 8 users, prompt length 1024 tokens).
- This test does not answer why the loss shows on the AMD CPU and not on the Intel CPU.

The machine during and after the runs:

- Load before the runs (5 s sample of each run record, `gate-off-20261204/load-summary-601-604.txt`): at most 0.06 %
  of all CPUs busy. The largest process of another account used 11.4 % of one CPU (tailscaled, a network service,
  before the run of arm C in pass 603). No other login. Load after the runs (second 5 s sample of each run record): at
  most 0.06 % of all CPUs busy, and the largest process of another account used 10.4 % of one CPU (tailscaled, after
  the same run).
- Correction of one sentence of the sub-section "limits known before the runs". It says that the run scripts check the
  load only before a run. That is wrong. The run script `l2-run.sh` takes one load sample of 5 s before the start of a
  run and a second one after the engines stopped. A run with a process of another account above the limit in the
  second sample is void. The run scripts do not check the load during a run. So the tool `collision-check.py` stays
  needed: it compares the start and end times of the runs with every time stamp of the other work.
- The other AI agent session of jhan did nothing on the machine during the queue. Its last tool call was at 12:41:23
  UTC. Its last login on andoria-07 was a look without a run at 12:37:53 UTC
  (`gate-off-20261204/verify-integrity/other_session_scan.txt`). No file of its work changed after 16:00 UTC. The tool
  `collision-check.py` ends with "COLLISION-CHECK clean" (`gate-off-20261204/collision-check-601-604.txt`).
- The clock in pass 603. In the run of arm l in pass 603 both engines logged "TSC frequency unstable" at 16:37:46 UTC.
  TSC is the time stamp counter of the CPU, and each engine measures its rate against the system clock. The measured
  rate fell by 94.5 parts per million (0.0094 %). It then rose slowly, and it was 20.4 parts per million below its
  first value at the start of the last run (`gate-off-20261204/verify-integrity/tsc_per_run.txt`). The files do not
  say which of the two clocks changed. The load tool times a run with the system clock. So the decode perf of one run
  can be wrong by 0.0094 % at most. Between the runs of the arms C and p in pass 603 the measured rate differs by 29.5
  parts per million. So the largest effect on that value of C to p is 0.003 percentage points. 22 of the 392 engine
  logs of this record hold the same warning.
- After the queue, at 17:01:20 UTC, `restore-hugepages.sh` (copy `scripts-07`) left the four huge page files of bcraig
  at 4,294,967,296 bytes (4 GiB), and 256 of 272 huge pages were free. The output of that check shows 0 in the memory
  error counters (0 corrected and 0 uncorrected errors on both memory controllers) and 6.7 GiB in `/var/tmp/jhan`
  (`gate-off-20261204/hygiene-after-601-604.txt`). The second look at 17:01:30 UTC shows no process of ours and no
  login (`look-andoria-07-after-hygiene.txt`). The first lines of the output of the check after the queue were cut by
  the command that saved the output. So the sizes of the four files before the restore are not in a file.
- Left on andoria-07: the arm folders `l2-arm-o`, `l2-arm-p` and `l2-arm-l` under `/var/tmp/jhan`, and the script copy
  `scripts-07`. Left on the build machine sw-dev-01: the work trees `swd-r1` and `swd-r2` with the two patches
  applied.

## State

| Time (UTC) | Step | Result |
|---|---|---|
| 2026-12-02 22:24 | andoria-07 read (no run) | load 0.16, no login, no engine; huge page files `slice-0..3-of-8` of bcraig, 4 GiB each |
| 2026-12-02 22:29 | predictions of the end-point check written | see above |
| 2026-12-02 22:30 | scripts copied to andoria-07 (`/var/tmp/jhan/pr5022-bisect-20261202/scripts-01`), queue `sp-endpoint` (sampler runs) and queue `counted-101` (end-point check) started | - |
| 2026-12-02 22:30 to 22:37 | queue `sp-endpoint`: one run per arm with the stack pointer sampler, pass 9001, 2 rounds, not counted | stack pointer offset inside the kernel, both engines, 100 % of the samples: x 1,472, y 3,136, C 1,408, D 3,136. All four equal the prediction (`sp-check.py`). Rates of these single runs: x 79.70, y 77.04, C 79.59, D 77.27 tokens per second |
| 2026-12-02 22:34 | deviation: the arms file exports `ARMS_G`, so the sampler queue ran all four arms in pass 9001, and pass 9002 would have repeated them. I wrote four marker files `G__<arm>__p9002.ok` by hand from the agent machine, so that `l2-run.sh` skipped pass 9002. After the skip I renamed them to `G__<arm>__p9002.skipped`. No run of pass 9002 exists | the chain log says "is already done" for the four runs of pass 9002 |
| 2026-12-02 22:33 | builds S (gate line alone) and T (second thread-local buffer alone) started on sw-dev-01, 4 jobs each | - |
| 2026-12-02 22:37 | queue `counted-101` started: passes 101 to 104, arms x y C D | - |
| 2026-12-02 22:46 | builds S and T ended ("ok"); build U started in the tree of build S, ended 22:46:58 ("ok", 17 s) | records `build-s.txt`, `build-t.txt`, `build-u.txt` |
| 2026-12-02 22:47 | desk read of builds S, T, U | table "Desk read of the three builds" |
| 2026-12-02 22:48 | predictions of the search written | tables above |
| 2026-12-02 23:00 | error found before the first search run, and fixed: `settings-andoria-07.sh` sets the arm letters S and E to builds of the fix work (`swdbuild.s-986cdca5`, `swdbuild.e-311138e0`). `l2-chain.sh`, `l2-run.sh` and `l2-prepare-arms.sh` read the settings file again after the queue has read the arms file. So the arms S and E of `arms/search.arms` would have run the builds of the fix work | the search arms E, S, T, U now stand at the end of the settings file (the last assignment wins). Proof: a shell that reads the arms file and then the settings file prints `swdbuild.s-1a7e0b63 891c56b0df0fb469` for S and `b35build.b-67a380d9 c84f3bacabc40b83` for E. The arms C and D of the end-point check were never affected (their run records name `b35build.a-1a7e0b63` and `b35build.b-67a380d9`) |
| 2026-12-02 23:12 | queue `counted-101` ended ("ok", 0 repeated attempts): 16 counted runs, passes 101 to 104 | read with `analyze.py ... 101-104 --level L2 --pairs x:y,C:D,y:D,x:C --two-sided y:D,x:C` (file `analysis-endpoint.json`). x to y: −3.01 % (interval −3.40 to −2.62), "loss". C to D: −2.86 % (−3.13 to −2.60), "loss". y to D: +0.11 % (−0.20 to +0.43), "stable". x to C: −0.04 % (−0.26 to +0.18), "stable". All four predictions hold. Mean rates in tokens per second: x 79.558, y 77.163, C 79.526, D 77.250. Build and setting of every run checked with `load-summary.py` (file `load-endpoint.json`): one build and one setting per arm. Machine load before the runs: at most 0.05 % of all CPUs busy, largest foreign process 11.4 % of one CPU (tailscaled), no other login |
| 2026-12-02 23:13 | end-point check passed, so the search is valid with Way A. Scripts copied to `/var/tmp/jhan/pr5022-bisect-20261202/scripts-02` (tool `start-queues.sh`); queue `sp-search` (sampler runs of S, T, U) and queue `counted-201` (passes 201 to 204, arms C D E S T U) started at 23:13:03 | - |
| 2026-12-02 23:13 to 23:17 | queue `sp-search`: one run per arm S, T, U with the stack pointer sampler, passes 9101 to 9103, 2 rounds, not counted (marker "done") | stack pointer offset inside the kernel, both engines, 100 % of the samples: S 1,088, T 3,456, U 3,136. All three equal the prediction (`places.py`, file `places.json`; the table holds x, y, C, D too). Build proof of the run records: S `swdbuild.s-1a7e0b63` sha256 `891c56b0df0fb469`, T `075a6d8693856d46`, U `3fef38c9aaa1e966`, all with the setting 3,968. Rates of these single runs: S 78.88, T 78.76, U 77.32 tokens per second (C 79.59 and D 77.27 in their sampler runs) |
| 2026-12-03 00:09 | queue `counted-201` ended ("ok", 0 repeated attempts): 24 counted runs, passes 201 to 204. Arm orders: 201 and 202 both T E C S U D (the seeded draw gave the same order twice), 203 T S C D U E, 204 S E D C U T | read with `analyze.py ... 201-204 --level L2 --pairs C:D,D:E,C:S,C:T,C:U,U:D,C:E,U:E,S:U,T:U --two-sided D:E,U:D,U:E` (file `analysis-search.json`). C to S (gate line alone): −0.20 % (interval −0.46 to +0.05), "no loss of the nightly size", contains 0. C to T (second buffer alone): −1.20 % (−1.83 to −0.58), "open", shows a loss. C to U (both): −2.91 % (−3.70 to −2.12), "loss". C to D (PR 5022): −2.66 % (−3.18 to −2.14), "loss". U to D: +0.26 % (−0.17 to +0.68), "stable". D to E (same build twice): −0.22 % (−1.36 to +0.92), "open". Mean rates in tokens per second: C 79.573, S 79.412, T 78.614, U 77.257, D 77.455, E 77.287. `load-summary.py` (file `load-search.json`): one build and one setting per arm; at most 0.05 % of all CPUs busy before a run; no other login |
| 2026-12-03 00:10 | the two "open" pairs | D to E is open through one run: `G__E__p204` had a slow fourth round (74.27 tokens per second; the fourth rounds of the other 7 runs of the arms D and E gave 76.88 to 77.05). The pair gave −0.03, +0.21, −0.03 % in the passes 201 to 203 and −1.02 % in pass 204. The run record shows no cause: the load before and after the run was as in the other runs. C to T is open because its interval contains the limit; all four passes show a loss (−0.84, −1.09, −1.40, −1.49 %). By the rule both pairs get 4 more passes, once |
| 2026-12-03 00:10 | plan of the next queue, written before its start | passes 301 to 304, arms C D E T V K W Z. C, D, E, T: the 4 more passes of the rule (predictions: D to E inside ±0.85 %, C to T between −0.9 and −1.5 %). V, K, W, Z: the fixed-place runs, an extra of mine (section "Fixed-place runs", predictions written 2026-12-02 23:05 UTC). Sampler runs of V, W, K, Z first (`specs/sp-fixed.spec`). Read-out of the pooled pairs over the passes 201 to 204 and 301 to 304 |
| 2026-12-03 00:10 | scripts copied to `/var/tmp/jhan/pr5022-bisect-20261202/scripts-03`; queue `sp-fixed` (sampler runs of V, W, K, Z) and queue `counted-301` (passes 301 to 304, arms C D E T V K W Z) started at 00:10:49 | - |
| 2026-12-03 00:10 to 00:16 | queue `sp-fixed`: one run per arm V, W, K, Z with the stack pointer sampler, passes 9201 to 9204, 2 rounds, not counted (marker "done" at 00:16:39, 0 repeated attempts) | stack pointer offset inside the kernel, both engines, 100 % of the samples: V 4,032, W 512, K 3,136, Z 512. All four equal the prediction (`places.py`, file `places.json`). So the score array `s_pages` lies at 512 in V and K (the slow place of the PR build) and at 1,984 in W and Z (the place of the commit-before build). Build proof in the run records: V `b35build.a-1a7e0b63` sha `ed403f1ec3e95919` at the setting 1,344; W `b35build.b-67a380d9` sha `c84f3bacabc40b83` at 2,496; K `swdbuild.s-1a7e0b63` sha `891c56b0df0fb469` at 1,920; Z `swdbuild.u-1a7e0b63` sha `3fef38c9aaa1e966` at 2,496. Rates of these single runs with the profiler on (a hint, not a result): V 77.02, W 79.50, K 77.28, Z 79.57 tokens per second |
| 2026-12-03 00:16 | queue `counted-301` started its first run (`G__K__p301`, build `swdbuild.s-1a7e0b63`, as planned for arm K) | - |
| 2026-12-03 00:17 | interim result page published as a private artifact (generator `muse-glimmer/pr5022-bisect/gen_page.py`, print check: 2 printed pages) | https://claude.ai/artifact/7xYgvhxrAkZTdayENKxCqn (slug `38584499-7ff6-4299-83b6-1f1f53a0c9b1`, version `1796257054-115b`). State of the page: search complete, the 4 more passes and the extra runs in progress |
| 2026-12-03 00:31 | desk comparison of the builds C, S, T, U, D (`text-compare.py`) | section "Same-build check": S against U differs only in 7,346 small places of the code; C against T has the same code size, the code of T starts 30,592 bytes higher, and 0.88 % of the code bytes differ |
| 2026-12-03 00:32 | same-build check prepared (an extra of mine): arm Q in `settings-andoria-07.sh`, `arms/same-build.arms`, `specs/sp-same.spec`, `places.py`; predictions written | section "Same-build check". Not started: it follows the queue `counted-301` |
| 2026-12-03 00:39 | the two engines read apart (`engine-split.py`, output `andoria-07/engine-split.txt`). Engine 1 (port 13000) has its worker CPUs on CPU socket 0, the socket with the bad memory module. Engine 2 (port 13001) is on socket 1 | both engines show the same change in every pair. Nightly builds Nov 25 to Nov 26: −3.10 % and −2.93 %. Commit before PR 5022 to PR 5022: −2.93 % and −2.79 % (passes 101 to 104), −2.70 % and −2.62 % (passes 201 to 204). Both changes: −2.84 % and −2.98 %. Second buffer: −1.29 % and −1.12 %. Gate line: −0.22 % and −0.18 %. The engine on socket 0 is the faster one (79.95 against 79.19 tokens per second for arm C). So the bad memory module does not distort this test. The slow run `G__E__p204` is slow on both engines (−0.96 % and −1.08 % against arm D), so its cause is not one socket |
| 2026-12-03 00:41 | arm order of the counted passes read from `l2-chain.log` (the order rule is a seeded shuffle per pass) | passes 201 and 202 drew the same order (T E C S U D), pass 203 drew T S C D U E, pass 204 drew S E D C U T. So arm T ran first in three of the four search passes, and arm U ran fifth in all four. The pair C to T shows no sign of a position effect: −0.84, −1.09, −1.40 % with T first and −1.49 % with T last. The 4 more passes have T at the positions 8, 4, 2, 6 (orders: 301 K Z W D V C E T; 302 K C D T Z E V W; 303 Z T E K V C W D; 304 C V E Z W T D K). The same-build pair D to E gave at most 0.21 % between positions (apart from the slow run) |
| 2026-12-03 01:26 | queue `counted-301` ended at 01:26:27 ("ok", 0 repeated attempts): 32 counted runs, passes 301 to 304, arms C D E T V K W Z | read at 01:27 with `analyze.py ... 301-304 --level L2 --pairs C:D,C:V,C:K,K:D,C:W,C:Z,D:W,C:T,D:E,V:K --two-sided K:D,C:W,C:Z,D:E,V:K` (file `analysis-fixed.json`); table in the section "Results". Fixed-place runs: C to V −3.40 % ("loss"), C to K −2.95 % ("loss"), K to D +0.19 % ("stable"), C to W −0.05 % ("stable"), C to Z −0.24 % ("stable"), D to W +2.79 % (a gain). All seven predictions of 2026-12-02 23:05 UTC hold. `load-summary.py` (file `load-fixed.json`): one build and one setting per arm in all 32 runs; at most 0.05 % of all CPUs busy before a run; largest foreign process 9.0 % of one CPU (tailscaled); no other login |
| 2026-12-03 01:27 | second look of the rule: the passes 201 to 204 and 301 to 304 read together, `analyze.py ... 201-304 --level L2 --pairs C:T,D:E,C:D --two-sided D:E` (file `analysis-second.json`) | C to T (second buffer alone): −1.21 % (interval −1.45 to −0.97), 8 passes, "loss". D to E (same build twice): −0.23 % (−0.59 to +0.13), "stable". C to D (PR 5022): −2.71 % (−2.92 to −2.51), "loss". The second buffer alone gives 44.6 % of the loss of the PR. Both predictions of 00:10 UTC hold (D to E inside ±0.85 %; C to T between −0.9 and −1.5 %). The rule allows no third look |
| 2026-12-03 01:27 | same-build pair in the passes 301 to 304 | D to E gave −0.21, −0.24, −0.28, −0.25 % (mean −0.24 %, interval −0.31 to −0.18). So the second copy of one build was slower in every pass, by an amount that is 9 % of the loss of the PR. In the passes 201 to 203 the same pair gave −0.03, +0.21, −0.03 %. Per round (4 rounds per run, read from the stored run records at 01:42): the second copy is slower in all 16 rounds of the passes 301 to 304 (−0.08 to −0.41 %), and the sign is mixed in the 12 rounds of the passes 201 to 203 (−0.14 to +0.46 %). All 8 users show the same difference (−0.23 to −0.26 %). The mean rate of the second copy over the rounds 1 to 3 fell from 77.49 to 77.67 tokens per second (passes 201 to 204) to 77.27 to 77.44 (passes 301 to 304), and the first copy stayed (77.45 to 77.81, then 77.48 to 77.66). So the second copy became slower between the two queues. No cause is known: build, setting, folder and page-cache node of the copy are the same in both queues. Reading for this work: a difference of about 0.25 % between two arms is not read as an effect of a build |
| 2026-12-03 01:27 | the two engines read apart for the passes 301 to 304 (`engine-split.py`, appended to `andoria-07/engine-split.txt` at 01:27:58) | engine on socket 0 and engine on socket 1: C to D −2.60 % and −2.94 %; C to V −3.19 % and −3.61 %; C to K −2.73 % and −3.17 %; C to T −1.25 % and −1.19 %; C to W −0.07 % and −0.04 %; C to Z −0.40 % and −0.08 %; V to K +0.48 % and +0.46 %; D to E −0.23 % and −0.26 %. Every pair has the same sign on both engines |
| 2026-12-03 01:26 to 01:28 | third queue (an extra of mine, section "Same-build check"): scripts copied to `/var/tmp/jhan/pr5022-bisect-20261202/scripts-04`; queue `sp-same` started at 01:26:48: one run of arm Q with the stack pointer sampler, pass 9301, 2 rounds, not counted; ended 01:28:14 ("ok", 0 repeated attempts) | stack pointer offset inside the kernel, both engines, 100 % of the samples: 3,456, equal to the prediction and equal to arm T (`places.py`, file `places.json` written again at 01:29 with arm Q). So `s_pages` lies at 4,032 and `dot_q` at 512 in arm Q. Build proof in the run record: `b35build.a-1a7e0b63` sha `ed403f1ec3e95919` (the build of arm C) at the setting 1,920. Rate of this single run with the profiler on (a hint, not a result): 78.42 tokens per second |
| 2026-12-03 01:28 | queue `counted-401` started at 01:28:15: passes 401 to 404, arms C Q T, 4 rounds per run | arm orders: 401 Q T C; 402 C T Q |
| 2026-12-03 01:34 | result page published again at 01:34:42 (generator `muse-glimmer/pr5022-bisect/gen_page.py`; print check: 2 printed pages, 71 and 74 px free) | https://claude.ai/artifact/7xYgvhxrAkZTdayENKxCqn, version `1796261682-cb0e`. State of the page: search, second look and fixed-place runs complete; same-build check still running |
| 2026-12-03 01:36 | NUMA node of the program copies in the page cache, read from the records `andoria-07/filepages-l2-*.txt` (one record per queue start, 22:30 to 01:28) | the copy of arm C has 96.2 % of its pages on node 1 (its code section: 100 % on node 1). The copy of arm D has 100 % on node 1. The copies of all other arms (x, y, E, S, T, U, V, K, W, Z, Q) have 100 % on node 0. No record shows a change between two queue starts. So a pair of arm C or D with another of our arms compares a copy on node 1 with a copy on node 0. Two checks from the stored runs speak against an effect of the node. First: D to E (one build, node 1 against node 0) has the same sign and size on both engines (−0.23 % and −0.26 %), and the two engines run on different sockets, so a cost of far memory would have opposite signs. Second: C to W (node 1 against node 0) gave −0.05 %. Not tested directly: no arm ran with its copy on both nodes in turn |
| 2026-12-03 01:54 | queue `counted-401` ended at 01:54:20 ("ok", 0 repeated attempts): 12 counted runs, passes 401 to 404, arms C Q T. Arm orders: 401 Q T C; 402 C T Q; 403 T Q C; 404 C Q T | read at 01:54:28 with `analyze.py ... 401-404 --level L2 --pairs C:Q,Q:T,C:T --two-sided Q:T` (file `analysis-same.json`); table in the section "Results". C to Q (one build, two stack places): −1.44 % (interval −1.77 to −1.12), "loss". Q to T (two builds, one stack place): +0.17 % (−0.04 to +0.39), "stable", contains 0. C to T: −1.27 % (−1.69 to −0.86), "loss". All three predictions of 00:32 UTC hold. The passes 401 to 404 are not added to the 8 passes of the pair C to T. `load-summary.py` (file `load-same.json`): one build and one setting per arm in all 12 runs (arm Q: `b35build.a-1a7e0b63` sha `ed403f1ec3e95919` at the setting 1,920); at most 0.05 % of all CPUs busy before a run; largest foreign process 11.4 % of one CPU (tailscaled); no other login |
| 2026-12-03 01:54 | the two engines read apart for the passes 401 to 404 (`engine-split.py`, appended to `andoria-07/engine-split.txt`) | engine on socket 0 and engine on socket 1: C to Q −1.31 % and −1.58 %; C to T −1.23 % and −1.32 %; Q to T +0.07 % and +0.27 % |
| 2026-12-03 01:54 | count over the whole work, from the markers `l2/*.ok` and from `l2-chain.log` | 84 counted runs (16 + 24 + 32 + 12) and 12 sampler runs (4 + 3 + 4 + 1). Every queue ended with "ok" and with 0 repeated attempts |
| 2026-12-03 01:54 | machine hygiene on andoria-07, at 01:54:39 to 01:54:52 | no engine and no queue of ours ran. `restore-hugepages.sh` (copy `scripts-04`) set the four huge page files of bcraig (`slice-0..3-of-8`) back from 11,811,160,064 to 4,294,967,296 bytes and removed our four files (`slice-4..7-of-8`); record `andoria-07/hugepages-after.txt`. Huge pages after that: 272 in total, 256 free. `/var/log/positron` holds no file of ours. No login was open (`who` printed none). Left on the machine: our folders under `/var/tmp/jhan` (5.0 GiB in total, with the folders of the earlier work): the arm trees `l2-arm-*` and the script copies `pr5022-bisect-20261202/scripts-01..04` |
| 2026-12-03 01:54 | memory error counters of andoria-07, read only (`/sys/devices/system/edac/mc/mc0` and `mc1`) | 0 corrected and 0 uncorrected errors on both memory controllers, at an uptime of 124 days. So the kernel counted no memory error since the last boot, and none during the runs. This read is not a test of the memory module that jhan named as bad |
| 2026-12-03 01:55 | final result page published at 01:55:20 (state line "2026-12-03 01:54 UTC, all runs complete"; print check: 2 printed pages, 71 and 58 px free) | https://claude.ai/artifact/7xYgvhxrAkZTdayENKxCqn, version `1796262920-6113`. The page holds the search, the second look, the fixed-place runs and the same-build check |
| 2026-12-03 02:41 | request of jhan for the result page: show the two code changes with their surrounding code, and write the report with both parts of the skill `report-investigation` | the page of 01:55 was a brief of two printed pages. It was not written with that skill, so it had no part 2 |
| 2026-12-03 02:47 | code of the two changes stored in the record: tool `code-excerpts.py` read the tron work tree `~/workspace/ai-runs/pr5022-bisect-20261202-build/swd-s` and wrote the folder `code/` | `code/pr5022.amx_attn_iface.hpp.diff` and `code/pr5022.amx_attn.cpp.diff` (`git show` of commit `67a380d9c0`), `code/before.self_attention.hpp.txt` (the file at commit `1a7e0b637e`, with line numbers), `code/check.txt`: the 69 lines 1872 to 1940 of `self_attention.hpp` (gate use, `s_pages`, `dot_q`) stand in the file of the PR commit as one block, from line 1873 on. So PR 5022 left them unchanged. The result page shows code only from these files and from `patches/` |
| 2026-12-03 03:20 | both load samples of every run log read (`andoria-07/l2/G__*.txt`: one sample of 5 s before the run, one after it), for the report | 96 runs, 192 samples. Busy share of all CPUs: at most 0.05 % before a counted run, at most 0.07 % after one. 1-minute load average: 4.3 before the first run of the work (22:30), 40 to 119 before every later run, 126 to 140 after a counted run. So the load average before a run still counts the server threads of the run before, and the busy share is the measure of the load at a start. Largest process of another user per sample: `tailscaled` (root) in 179 samples with at most 11.4 % of one CPU, `herdr` (ahill) in 10 samples with at most 2.9 %, `kcompactd0` (root) in 2 samples with at most 7.1 %, `kcompactd1` (root) in 1 sample with 18.3 %. The 3 samples with a `kcompactd` thread belong to sampler runs. No sample shows a login |
| 2026-12-03 03:36 to 03:44 | read for the report: the points of the earlier scans of the probe build (`exec/results/amd-fix-20261128/andoria-11/l2/logs/s3a-G-both.json`, `s3a-G-q.json`), and the pair C to T per pass against the order of the two arms (`l2-chain.log`) | scan with both arrays at one offset: 19 points, one every 128 bytes from 0 to 768, then one every 256 bytes to 3,840. Byte 4,032, the place of `s_pages` in the arms T and Q, is not a scan point. C to T over the 12 passes 201 to 204, 301 to 304 and 401 to 404: mean −1.23 % in the 6 passes where T ran before C, mean −1.24 % in the 6 passes where T ran after C. So the order of the two arms shows no effect |
| 2026-12-03 03:51 | result page published as a report in two parts at 03:51:02 (`muse-glimmer/pr5022-bisect/gen_page.py` rewritten; `print_check.py` checks the page rules of the two parts) | https://claude.ai/artifact/7xYgvhxrAkZTdayENKxCqn, version `1796269862-c822`. Part 1: the answer, the two code changes with their surrounding code, three findings. Part 2: the investigation record in the sections A to N, with the complete code in section J |
| 2026-12-03 03:53 | fault of the page version `1796269862-c822` found and fixed | its table of the builds was 27 px wider than the text column. So the browser shrank the whole print by 3.4 %, and the print check of that version (23 printed pages, 105 and 81 px free in part 1) was read from a shrunk print. The content of the page was not touched by the fault. Fix: the table is narrower, and `print_check.py` now fails when an element is wider than the text column |
| 2026-12-03 03:57 | question of jhan: list all product code changes of the PR in blocks, and state which blocks and which sets of blocks were tested with a revert | answer: no block and no set of blocks was reverted in the runs up to pass 404. The search added changes to the commit before the PR. Sections “Every changed code line of the PR” and “Which blocks each build holds” written |
| 2026-12-03 04:09 | `revert-patches.py`: five revert patches written from the two tron commits | `patches/revert-1-gate-line.patch` to `revert-5-copy.patch`. Each applies to the PR commit, and the patches 1 and 2 apply together (checked with a scratch index, no work tree touched) |
| 2026-12-03 04:10 | six revert builds started on the build machine sw-dev-01 (`build-revert-chain.sh`, two chains with 4 jobs each; 1-minute load average of the machine before: 6.05) | chain in tree `swd-r1`: builds g, n, f. Chain in tree `swd-r2`: builds b, h, m. Base of all: the PR commit `67a380d9c0` |
| 2026-12-03 04:13 | `block-map.py`: every changed code line of the PR sorted into the blocks | 12 files, 608 lines added, 270 removed. 5 product files with 120 added and 51 removed code lines. Block 1: +7 −1. Block 2: +37 −13. Block 3: +69 −30. Block 4: +2 −1. Block 5: +5 −6. No changed code line lies outside a block. Output `code/blocks.json`, `code/blocks.md` |
| 2026-12-03 04:19 | result page published at 04:19:08 with the block list and the table of the builds against the blocks (part 2, new section C; the sections C to N moved one letter on) | https://claude.ai/artifact/7xYgvhxrAkZTdayENKxCqn, version `1796271548-ef72`. Print check: 26 printed pages, part 1 on 2 pages with 56 and 57 px free, no element wider than the text column |
| 2026-12-03 04:23 to 04:29 | the six revert builds ended with the marker “ok” (g 04:23:02, n 04:23:23, b 04:23:27, h 04:23:41, f 04:28:41, m 04:28:56) | build times: g 768 s, b 793 s (clean trees, 4 jobs each); n 18 s, h 12 s (only `amx_attn.cpp` compiled again); f 314 s, m 312 s. Records `build/build-<letter>.txt`, `.diff`, `.log` |
| 2026-12-03 04:24 to 04:30 | desk read of the six revert builds (`frame-read.py`, `kernel-pair.py`; no run) | g and n: the kernel equals the kernel of arm C in all 1,771 instructions. b and h: the kernel equals the kernel of arm D in all 2,316 instructions. TLS block: g, h, f, m 16,497 bytes; b, n 14,449 bytes. Predicted places: g = place of arm T, b = place of arm S, n = place of arm C, h, f, m = place of arm D |
| 2026-12-03 04:30 | predictions of the revert runs written (places and results), arms added to `settings-andoria-07.sh`, `arms/revert.arms`, `specs/sp-revert.spec`, `places.py` | see the section “Revert builds” |
| 2026-12-03 04:30 | andoria-07 read before the start (no run) | load average 0.16, no login, no process of ours, 256 of 272 huge pages free, huge page files `slice-0..3-of-8` of bcraig as before |
| 2026-12-03 04:30 | sampler queue (passes 9401 to 9406) and counted queue (passes 501 to 504, arms C D E g b n h f m) started at 04:30:28 from the copy `scripts-05` | the sampler queue ran first, and the counted queue started when it had ended (rows below) |
| 2026-12-03 04:30 to 04:39 | sampler queue: one sampler run per revert arm (passes 9401 to 9406, arms g b n h f m), never counted | all six runs ended with return code 0 (g 04:31:51, b 04:33:16, n 04:34:41, h 04:36:07, f 04:37:33, m 04:38:59). Marker `queue-sp-revert.done`: "done" |
| 2026-12-03 04:39 | counted queue of the revert runs started at 04:39:02 (`queue-counted.log`): passes 501 to 504, arms C D E g b n h f m, 36 runs | every arm tree was checked against the expected sha256 before the first run. Arm order of pass 501: b n C f D h g m E |
| 2026-12-03 04:39 | `places.py` at 04:39:45: stack places of the six revert arms from their sampler runs (written to `places.json`) | all six equal the predictions of 04:30. g: stack pointer offset 3,456, `s_pages` 4,032, `dot_q` 512 (the place of arm T). b: 1,088, 2,560, 2,560 (the place of arm S). n: 1,408, 1,984, 2,560 (the place of arm C). h, f and m: 3,136, 512, 512 (the place of arm D). Samples inside the kernel per engine: g 10,884 and 10,980; b 10,722 and 10,960; n 10,756 and 10,937; h 10,223 and 10,566; f 10,228 and 10,172; m 10,362 and 10,702 |
| 2026-12-03 04:41 to 05:11 | `places.py` printed a share of 99.9 % at the main offset for one engine of the arms n, h and f. So the samples that are not at the main offset were counted over all 18 sampler runs (tool `sp-other-samples.py`, file `andoria-07/sampler-other-samples.json`, written 04:41 and again 05:09 with the kernel byte of each sample) | 386,243 samples inside the kernel. 105 of them (0.027 %) are not at the main offset, at most 7 per engine and run. Smallest share at the main offset: 99.932 %. 68 of the 105 lie in the first 16 bytes of the kernel (entry code: `push` of the saved registers). The other 37 lie in its exit code (`pop` of the saved registers, `vzeroupper`, `ret`), read with `objdump` in the builds of the arms C, D, S, f and m. Each has its stack pointer 40 to 88 bytes above the top of the stack frame. So the text "100.0 % of the samples" of this record and of the result page (up to version `1796271548-ef72`) was a rounded figure. No sample shows a second stack place |
| 2026-12-03 05:16 | correction of this record: which revert builds would not be correct on a machine with AMX (a read of the code, section "Revert builds") | the first text named the builds b, n and h with one reason for all three. Corrected: build h (the old transpose loop writes 4 of the 16 score rows) and build b (one buffer for both instantiations). Build n is not in the list, because its gate refuses 16 heads. The header of `revert-patches.py` has the corrected text. I ran that tool once more at 05:15:58 as a check of the edit, and it wrote the five patch files again. Their changed lines equal the diffs of the build records `build/build-<letter>.diff` (4, 7, 39, 10 and 11 lines for the patches 1 to 5). So the patch files still are what the builds hold |
| 2026-12-03 05:21 | check during the queue, read from the shared results folder only (no command on andoria-07): `load-summary.py` over the passes 501 and 502 | every arm ran its expected build with the setting 3,968 in all 18 runs so far (sha256 of rinzler: C `ed403f1ec3e95919`, D and E `c84f3bacabc40b83`, g `c73d6bac9be82552`, b `c43cafaec1012c27`, n `0ebc2e701f1028f7`, h `34819ee90b104c95`, f `b8e49fd6e7ee024c`, m `4774f9f9f840d5d5`). No repeated attempt. This check prints no decode perf value. One line of the queue log with the rate of one run of arm C (`G__C__p502`, 79.552 tokens per second) was read at 05:07 during a look at the progress. No pair was read before the queue ended |
| 2026-12-03 05:57 | counted queue of the revert runs ended at 05:57:47 ("ok", 0 repeated attempts): 36 counted runs, passes 501 to 504, arms C D E g b n h f m. Arm orders: 501 b n C f D h g m E; 502 m g n C E D h b f; 503 m f n h E D C b g; 504 D C h b g m E f n | read at 05:58:27 with `analyze.py ... 501-504 --level L2 --pairs C:D,D:E,C:g,C:b,C:n,C:h,C:f,C:m,D:g,D:b,D:n,D:h,D:f,D:m --two-sided D:E,C:n,D:h,D:f,D:m` (file `analysis-revert.json`); table in the section "Results". Both changes taken out: C to n +0.10 % (interval −0.15 to +0.35), "stable". Second buffer taken out: C to b −0.12 % (−0.41 to +0.17), "no loss of the nightly size". Gate line taken out: C to g −1.63 % (−1.89 to −1.37), "loss". Block 3, 4 or 5 taken out: C to h −2.96 %, C to f −3.59 %, C to m −3.01 %, all "loss". Against the PR build: D to g +1.08 %, D to b +2.63 %, D to n +2.86 % (each interval above 0), D to h −0.29 % ("stable"), D to f −0.93 % (−1.49 to −0.37, "open"), D to m −0.34 % ("stable"). Whole PR: C to D −2.68 % (−2.87 to −2.50), "loss". Same build twice: D to E −0.86 % (−1.25 to −0.47), "open". 9 of the 11 predictions of 04:30 UTC hold. The two that do not hold: D to E and D to f (both predicted "stable"). Mean rates in tokens per second: C 79.574, D 77.440, E 76.774, g 78.277, b 79.478, n 79.653, h 77.216, f 76.720, m 77.178. `load-summary.py` (file `load-revert.json`): one build and one setting per arm in all 36 runs; at most 0.07 % of all CPUs busy before a run; largest foreign process 12.4 % of one CPU (tailscaled, before the run `G__f__p503`); no other login |
| 2026-12-03 05:58 | the two engines read apart for the passes 501 to 504 (`engine-split.py`, appended to `andoria-07/engine-split.txt` at 05:58:27) | engine on socket 0 and engine on socket 1: C to D −2.37 % and −2.99 %; D to E −0.87 % and −0.85 %; C to g −1.36 % and −1.90 %; C to b +0.11 % and −0.35 %; C to n +0.36 % and −0.16 %; C to h −2.60 % and −3.33 %; C to f −3.10 % and −4.08 %; C to m −2.65 % and −3.37 %; D to g +1.03 % and +1.13 %; D to b +2.54 % and +2.72 %; D to n +2.80 % and +2.92 %; D to h −0.24 % and −0.34 %; D to f −0.74 % and −1.12 %; D to m −0.29 % and −0.39 %. The pairs C to b and C to n have different signs on the two engines, and their means lie within 0.4 % of 0. Every other pair has the same sign on both engines |
| 2026-12-03 05:58 | machine hygiene on andoria-07 after the queue of the passes 501 to 504, at 05:58:29 to 05:58:30 | no engine and no queue of ours ran (the process list showed the shell of this check only). `restore-hugepages.sh` (copy `scripts-05`) set the four huge page files of bcraig (`slice-0..3-of-8`) back from 11,811,160,064 to 4,294,967,296 bytes and removed our four files (`slice-4..7-of-8`); record `andoria-07/hugepages-after.txt`. Huge pages after that: 272 in total, 256 free (120 on node 0, 136 on node 1). `/var/log/positron` holds no file of ours. No login was open (`who` printed none). 1-minute load average 60.67, 43 s after the last run: it still counts the server threads of that run. Memory error counters `mc0` and `mc1`: 0 corrected and 0 uncorrected errors, uptime 124 days. Left on the machine: our folders under `/var/tmp/jhan` (5.8 GiB in total, with the folders of the earlier work) |
| 2026-12-03 06:07 | five more pairs of the passes 501 to 504 read after the results were seen: `analyze.py ... 501-504 --level L2 --pairs C:E,E:h,E:f,E:m,E:D --two-sided E:h,E:f,E:m,E:D` (file `analysis-revert-copies.json`) | no prediction was written for these pairs, so they are no test. C to E −3.52 % (interval −3.84 to −3.20). Against the second copy of the PR build: E to f −0.07 % (−0.53 to +0.39), E to h +0.58 % (+0.22 to +0.93), E to m +0.53 % (+0.38 to +0.68). So the three single reverts lie between the two copies of the PR build, or at the slower copy |
| 2026-12-03 06:08 | andoria-07 read before the start of the second look (no run), at 06:08:55 | load average 0.05, no login, no engine and no queue of ours, 256 of 272 huge pages free. CPUs of NUMA node 0: 0 to 95 and 192 to 287. CPUs of node 1: 96 to 191 and 288 to 383 |
| 2026-12-03 06:09 | second look prepared: plan and predictions written (section "Second look of the revert runs", 06:09:58), arms r and s added to `settings-andoria-07.sh`, new arms file `arms/revert-second.arms`, `start-queues.sh` accepts the spec name "none" (no sampler queue) | by the rule, the "open" pairs D to E and D to f get 4 more passes, once. The arms h, m, r and s are an extra of mine |
| 2026-12-03 06:10 | third copy of the PR build (arm r) written on andoria-07 at 06:10:11 by `l2-prepare-arms.sh` with `ARMS=r CPU=191` (a CPU of node 1), run from the record folder | tree `/var/tmp/jhan/l2-arm-r`, rinzler sha256 `c84f3bacabc40b83` (the build of arm D). All 37,906 file pages of rinzler lie on node 1. Record `andoria-07/filepages-l2-20261203T0610Z-arm-r.txt`: I renamed it from `filepages-l2-20261203T0610Z.txt`, so that the record of the queue start of the same minute did not overwrite it |
| 2026-12-03 06:10 | counted queue of the second look started at 06:10:39 from the copy `scripts-06` (63 files): `start-queues.sh 06 none revert-second "505 506 507 508" "C D E f h m r s"`. The chain started at 06:10:43: passes 505 to 508, 32 runs | page record of the queue start `andoria-07/filepages-l2-20261203T0610Z.txt`: every arm tree has the expected sha256. File pages of rinzler: arm C 96.2 % on node 1, arm D 100 % on node 1, arm r 100 % on node 1; arms E, f, h, m and s 100 % on node 0. Arm order of pass 505: r C E D m f s h |
| 2026-12-03 06:13 | look at the progress, from the shared results folder only (no command on andoria-07) | the first run `G__r__p505` ended at 06:12:54 with return code 0. My command printed the last lines of the chain log, and one of them holds the rate of this run (77.347 tokens per second, arm r). No pair was read |
| 2026-12-03 07:21 | counted queue of the second look ended at 07:21:02 ("ok", 0 repeated attempts): 32 counted runs, passes 505 to 508, arms C D E f h m r s. Arm orders: 505 r C E D m f s h; 506 s E r h C f D m; 507 h D C f r s E m; 508 C h D f m s E r | read at 07:23:15 with `analyze.py ... 501-508 --level L2 --pairs D:E,D:f,C:D,C:E,C:f,E:f,D:h,D:m,C:h,C:m,E:h,E:m --two-sided D:E,D:f,E:f,D:h,D:m,E:h,E:m` (file `analysis-revert-second.json`) and with `analyze.py ... 505-508 --level L2` for 25 pairs of the arms C D E f h m r s (file `analysis-revert-copies2.json`, every pair without arm C in both directions); tables in the section "Results". The two open pairs over the 8 passes 501 to 508: D to E −0.60 % (interval −0.92 to −0.27), "open"; D to f −0.85 % (−1.07 to −0.63), "open". Both whole intervals are below 0. Passes 505 to 508: C to D −2.76 % (−2.98 to −2.53), "loss". The four copies of the PR build against the reference: s −2.57 %, D −2.76 %, r −2.86 %, E −3.08 %. Same node: D to r −0.11 % (−0.39 to +0.18), E to s +0.52 % (+0.47 to +0.58). Hypothesis N does not hold. The revert builds against the reference: h −3.05 %, f −3.50 %, m −3.14 %. No revert build is faster than a copy of the PR build with the whole interval above 0. Arm f is slower than each of the four copies, with each whole interval below 0 (−0.44 to −0.95 %). 4 of the 6 predictions of 06:10 UTC hold. The two that do not hold: E to h (+0.03 %) and E to m (−0.06 %), both predicted as +0.2 to +0.9 %. Mean rates of the passes 505 to 508 in tokens per second: C 79.567, D 77.374, r 77.291, E 77.117, s 77.521, h 77.142, f 76.781, m 77.069. `load-summary.py` (file `load-revert-second.json`): one build and one setting per arm in all 32 runs; at most 0.07 % of all CPUs busy before a run; largest foreign process 14.2 % of one CPU (tailscaled, before a run of arm E); no other login |
| 2026-12-03 07:23 | machine hygiene on andoria-07 after the queue of the passes 505 to 508, at 07:23:07 to 07:23:08 | no engine and no queue of ours ran (the process list showed the shell of this check only). `restore-hugepages.sh` (copy `scripts-06`) set the four huge page files of bcraig (`slice-0..3-of-8`) back from 11,811,160,064 to 4,294,967,296 bytes and removed our four files (`slice-4..7-of-8`); record `andoria-07/hugepages-after.txt`. Huge pages after that: 272 in total, 256 free (120 on node 0, 136 on node 1). `/var/log/positron` holds no file of ours. No login was open (`who` printed none). 1-minute load average 15.89, 2 min 5 s after the last run: it still counts the server threads of that run. Memory error counters `mc0` and `mc1`: 0 corrected and 0 uncorrected errors, uptime 124 days. Left on the machine: our folders under `/var/tmp/jhan` (6.1 GiB in total, with the trees of the arms r and s of the second look and the script copies `scripts-01` to `scripts-06`). They stay until jhan says that they can go |
| 2026-12-03 07:23 | the two engines read apart for the passes 505 to 508 (`engine-split.py`, appended to `andoria-07/engine-split.txt` at 07:23:15) | engine on socket 0 and engine on socket 1: C to D −2.56 % and −2.95 %; D to E −0.34 % and −0.32 %; D to r −0.23 % and +0.02 %; D to s +0.21 % and +0.17 %; E to s +0.55 % and +0.50 %; r to s +0.44 % and +0.16 %; D to f −0.67 % and −0.87 %; D to h −0.21 % and −0.39 %; D to m −0.35 % and −0.44 %; E to f −0.33 % and −0.54 %; E to h +0.13 % and −0.07 %; E to m −0.01 % and −0.11 %. The pairs D to r and E to h have different signs on the two engines, and their means lie within 0.25 % of 0. Every other pair has the same sign on both engines. The difference between the copies E and s shows on both engines |
| 2026-12-03 07:24 | results of the second look written into this file | section "Second look of the revert runs: passes 505 to 508" (tables of `pairs-table.py`, predictions against results, the two hypotheses, the reading rule); the build matrix names the passes 505 to 508 for the arms C, D, h, f and m; block "What the second look adds"; the short version and the limits |
| 2026-12-03 07:28 | summary line of the desk read of the revert builds corrected, while the result of arm f was read | the line said that block 4 or block 5 taken out changes instructions of the kernel in the AMX branch that never runs on the AMD CPU. The raw comparison `build/kernel-pair-D-f.txt` shows more for build f: its loop per key token, which runs on the AMD CPU, has 208 against 207 instructions (7 against 5 of them padding) and 24 against 25 accesses to a stack slot, and it starts 49 bytes later in the kernel. The table row of build f held the count 208 against 207 since 04:30 UTC. For build m the loop is equal to the loop of arm D. Corrected on 2026-12-03 07:47 UTC: this row first said that the page version `1796271548-ef72` of 04:19 UTC holds the first text of the line in its section G. That was wrong. The line was written at 04:30 UTC, after that publish, and no published page holds it (row of 07:36 to 07:47 below) |
| 2026-12-03 07:35 | generator `gen_page.py`: one sentence of the second look reworded ("Whole intervals below 0: 1 of 4" in place of "1 of the 4 whole intervals are below 0"), and one more check: the page stops when a revert build of the blocks 3, 4 and 5 is faster than one copy of the PR build with the whole interval above 0 | no number changed. Print check of the page at 07:35: 40 printed pages, part 1 on 2 pages with 61 and 56 px free, no element wider than the text column |
| 2026-12-03 07:36 to 07:47 | check of what the page version `1796271548-ef72` held, before the new page names its faults. Sources: the generator backups of 04:17:27, 04:39:39 and 05:01:55 UTC (scratchpad of the session), and an exact copy of the live page. A sub-agent read the live page with `read_artifact` in 3 parts (1,565 lines) and rebuilt it as one file of 246,203 bytes. Its sha256 `e34f35a8aaddaa4b` (first 16 digits) equals the value that `list_files` reports for the live `index.html`. Copy kept: `intel-AMX/exec/results/pr5022-bisect-20261202/page/live-1796271548-ef72.html` | three faults hold. (a) The column "Section" of its timeline (section E) names every section after section B one letter early (E to I in place of F to J, 23 rows; the entries "B" are right). (b) The code blocks of its section K carry the labels J1 to J8. (c) Its section G says "In all 12 runs both engines show one stack pointer offset in 100.0 % of the samples", a rounded figure (row of 04:41 to 05:11). Two statements of mine about this version were wrong, and neither was published. First, the row of 07:28 said that the version holds the wrong summary line of the desk read. The version holds no desk read of a revert build: its section C says "0 of the 6 are built, and none has run". The wrong line stood in this record only, from 04:30 to 07:28 UTC. Second, a draft of the new page said that a text of the section "Other checks" of that version names a section one letter early. All four section references of that section are right in that version. The stale reference ("same-build check of section G") arose in the generator after 04:39 UTC, when the section of the revert runs was inserted, and it was fixed before any publish |
| 2026-12-03 07:42 | wording corrected in the block "What the second look adds" of this file (07:42:05) and in the generator: a possible effect of build f | the first text called it "a cost of the zero fill that the revert puts back". The zero fill lies in the AMX branch and never runs on the AMD CPU (`patches/revert-4-zero-fill.patch`). New text: the effect would come from the compiled loop per key token, which differs in build f. Block 4 would then be a gain of the PR, and not a part of its loss |
| 2026-12-03 07:43 | generator `gen_page.py` (07:43:39): the section "Errors of mine" of the page names the three faults of the page version `1796271548-ef72` (item "Third"), and the wrong summary line of the desk read as an error of this record (new item "Fourth": the prediction "stable" for the pair D to f rested on that line as a hypothesis, and it did not hold) | the desk-read text of the page says "Until 2026-12-03 07:28 UTC the record said ..." in place of "The page version of 2026-12-03 04:19 UTC said ..." |
| 2026-12-03 07:48 | result page published at 07:48:46 with the revert runs, the second look and the corrections (part 2: section C lists the blocks and says which were taken out, section G holds the runs of the revert builds, section I the copies of one build) | https://claude.ai/artifact/7xYgvhxrAkZTdayENKxCqn, version `1796284126-3a05`. Print check: 40 printed pages, part 1 on 2 pages with 61 and 56 px free, no element wider than the text column. The live `index.html` has 407,088 bytes, and its sha256 `a2bd3f84b94d64f6` (first 16 digits) is the one of the local page `muse-glimmer/pr5022-bisect/pr5022-bisect.html`. The table of the steps inside the page ends with the row of 07:43 |
| 2026-12-03 23:04 | three questions of jhan on the result page of 07:48 UTC. Is `group_heads_ok` kept as a function or inlined? Is `amx_attn_transpose.hpp` a part of the 5 blocks, and was it reverted? What does the page note "second P" mean at the code line 253? Four checks started, one AI agent each (the first agent started at 23:04 UTC): `q1-gate-asm`, `q1-gate-build`, `q2-block3`, `q3-second-p`. A verifier repeated each check, and a critic read all results | the questions stand verbatim in the section "Check of the compiled builds". No check ran a build on a test machine. Evidence folder `exec/results/pr5022-bisect-20261202/asm-check-20261203`; all results in its file `workflow-result.json` (written 2026-12-04 00:03 UTC) |
| 2026-12-03 23:05 to 23:11 | build j on the build machine sw-dev-01: the commit before the PR plus `patches/gate-line-pr-form.patch` (block 1 in the code form of the PR), in the tree `swd-s`, 4 jobs. The tree was set back to the commit at 23:05:39. Start 23:05:49, compile and link step done at 23:10:58 (309 s), marker "ok" at 23:11:01 | staged as `swdbuild.j-1a7e0b63`. rinzler: 155,342,768 bytes, sha256 `891c56b0df0fb469` (first 16 digits). Equal to build S byte for byte. Build j never ran on a test machine. Records `build/build-j.txt`, `.diff`, `.log` |
| 2026-12-03 23:04 to 23:38 | check `q1-gate-asm` (23:04 to 23:17, verifier 23:20 to 23:38): the gate functions in the source and in the compiled builds | none of the checked builds has a symbol or a call of `group_heads_ok`, `shape_ok` or `eligible`. The compiler evaluates them. The gate line adds the AMX page code to the attention kernel of Muse Glimmer: 1,771 to 2,328 instructions, 0 to 6 calls into the AMX namespace, frame 9,408 to 13,824 bytes. The AMX page code never runs on the AMD CPU, but a run-time check in front of it runs on every CPU. Correction of the verifier: the stack objects that the compiler adds when the gate line accepts the shape have 12,608 bytes, not 12,480 (the first agent missed the 128-byte bitset `amx_packed`) |
| 2026-12-03 23:04 to 23:40 | check `q1-gate-build` (23:04 to 23:21, verifier 23:22 to 23:40): build j against build S | equal byte for byte: 155,342,768 bytes each, the same sha256. So the one-line test form of the gate line and the code form of the PR give the same build, and every result of build S holds for the code form of the PR |
| 2026-12-03 23:04 to 23:44 | check `q2-block3` (23:04 to 23:16, verifier 23:19 to 23:44): the file `amx_attn_transpose.hpp` and the blocks | the file is block 3, with all its 67 code lines. Build h takes block 3 out of the PR. The header file stays on disk and is not compiled into build h (rows of the debug line table that name the file: 147 in the PR build, 0 in build h). Build h is not a copy of the PR build: its 16-head QK kernel is 216 bytes larger, and 29,178 functions behind it start at addresses that differ by 16 bytes modulo 64 from those of the PR build. Correction of the verifier: the loop that the patch puts back has 33 lines with 28 code lines, not 34 and 29 |
| 2026-12-03 23:04 to 23:27 | check `q3-second-p` (23:04 to 23:17, verifier 23:18 to 23:27 by the time stamps of its files): the meaning of the page note "second P" | the second copy of the thread-local buffer `P` (2,048 bytes), which belongs to the 16-head PV kernel. `P` is declared once (line 198 of `amx_attn.cpp`). The explicit instantiation at the lines 253 to 254 creates the 16-head PV kernel, and with it the second `P`, without any caller (build g: 0 references to that kernel, both buffers). TLS block 14,449 to 16,497 bytes, a difference of 2,048 bytes. Correction of the critic: the lines 251 to 254 declare no new function. The C++ grammar lists an explicit instantiation under the declarations. So the word "declaration" of jhan is right |
| 2026-12-03 23:47 to 23:55 | critic: all results of the four checks and of the four verifiers read against this record and against the result page | 22 points that the checks leave unanswered, and 24 points where a result disagrees with this record, with the page or with another result (lists in `workflow-result.json`). The main one: the item "Neither change acts through instructions that run" of this file was too strong for the gate line |
| 2026-12-04 00:17 | tool `asm-check.py` written and run (00:16:46 to 00:17:13): it measures the facts of the four checks again in the 12 builds C D S T U j g b n h f m, and it stops when a number differs from the verified results | 180 comparisons, 0 differences. 15 more facts are taken from the evidence files, and every evidence file holds the text that carries its fact. Data file `asm-check-20261203/summary.json`, the same data as tables in `asm-check-20261203/summary.md` |
| 2026-12-04 00:31 | correction of this record: the item "Neither change acts through instructions that run" (section "What the results say") | the first text said that the gate line adds a branch that never runs on the AMD CPU. Corrected: the AMX page code never runs there, but a run-time check in front of it runs on every CPU, and the compiled loop per key token has 208 instructions in build S against 204 in the build of arm C. The runs give an upper limit for the cost of this code (C to S −0.20 %, interval −0.46 to +0.05) and do not show that the cost is zero. The fixed-place runs support the conclusion on the stack place (C to V −3.40 %, C to K −2.95 %, C to W −0.05 %) |
| 2026-12-04 00:31 | correction of this record: two rows of the block table (block 1, `amx_attn_iface.hpp` 160, and block 2, `amx_attn.cpp` 245-254). The same two texts were changed in `block-map.py`, and the tool ran at 00:17:35 | row of line 160: "uses" in place of "asks", and one more sentence: the compiler evaluates both forms, and neither leaves a call in a build. Row of the lines 245-254: one more sentence: the statement at the lines 253 to 254 creates the 16-head PV kernel, and with it the second buffer `P`. `code/blocks.json` and `code/blocks.md` changed in these two texts only (compared with the copies in `asm-check-20261203/page-before`) |
| 2026-12-04 00:31 | correction of this record: the third reason in the item of arm f (section "What the results say"), which uses the pair D to h | added: build h is not a copy of the PR build (other build machine, 16-head QK kernel 216 bytes larger, the start addresses of 29,178 functions behind it differ by 16 bytes modulo 64). So the pair is weaker support than a pair of two copies of one build |
| 2026-12-04 00:31 | correction of this record: the words of the build table, "in, test form" (section "Which blocks each build holds") | added: both forms of block 1 give the same build (build j equals build S byte for byte) |
| 2026-12-04 00:31 | correction of this record: the row of build h in the table of the revert builds | the first text said "The new header stays in the tree, unused". Corrected: the header file `amx_attn_transpose.hpp` stays on disk and is not compiled into build h |
| 2026-12-04 00:33 | this file: section "Check of the compiled builds after three questions of jhan (2026-12-03)" written, and one sentence with the task text of jhan added to the short version | the section holds the three questions verbatim with their answers, build j, the points that the checks do not cover, and the state left behind. Source of the task text: the stored record of the session of 2026-12-02 in which jhan gave the task |
| 2026-12-04 01:53 | tool `asm-check.py` run again (01:53:11 to 01:53:38) after a change of its two texts on `.dynsym` (head comment and word line of `summary.md`) | 180 comparisons, 0 differences. `summary.json` and `summary.md` are written again. Against the files of 00:17 they differ in the time of the run and in the two text lines on `.dynsym`, and in nothing else |
| 2026-12-04 01:54 | correction of this record after review round 1. Three review agents (facts, wording, layout) read the page version of 2026-12-04 01:11 UTC and this file, and gave 47 findings. Each finding was checked against the source, the builds and the record before a change. This row: the facts | seven texts corrected. (1) Frame item of the section "Check of the compiled builds": the first text gave the sum of 12,608 bytes without its source. Corrected: the sum holds for the source of the PR commit. The commit before the PR, the source of the builds S, U and j, declares one more stack object, the copy buffer `scratch` (128 floats, line 1798 of `h/tron/models/self_attention.hpp`), and block 5 removes it. (2) `.dynsym`: the first text said "its table of the names that other programs can see". Corrected: the dynamic symbol table, which holds the names that a build takes from shared libraries or offers to them. (3) Patch of build g: the first text said "block 1 taken out". Corrected: the patch takes out the gate line of block 1 only. The constant `GROUP_HEADS_16` and the function `group_heads_ok` stay in the source (words of the build table, rows g and n of the table of the revert builds). (4) Loop per key token: the text of question 1 now gives all three counts: 208 instructions in build S, 207 in the PR build, 204 in the build of arm C. (5) Block 3 in the first direction: added that the compile check was made on 2026-12-03, after the search, and that the plan of the search names the blocks 4 and 5 and does not name block 3. (6) Nightly builds: the item on the TLS block now says that the buffer `P` of a nightly build was not read. The item on the gate functions now names its two parts of evidence. (7) Answers 1 and 3: "none of the 12 checked builds" in place of "no build", and the answer to the last sentence of question 3 (an explicit instantiation is a declaration in the C++ grammar, but it declares no new function and no `P`). No number of a result was changed |
| 2026-12-04 01:54 | correction of this record after review round 1. This row: the wording | the task text of jhan now stands above the short version. "Run-time check" names the check in front of the AMX page code, and "condition" names the gate line (before: "test" for both). "AMX page code" stands in place of "AMX branch" in four sentences on code that never runs. "The runs give an upper limit for the cost" stands in place of "the runs bound the cost". "The cause is not known" stands in place of "not attributed". The item "Both changes move the stack data" is a list now. New word entries: run-time check, normal path, frame byte, attention statistics file, visit. Seven rows of this table from 2026-12-03 23:04 to 2026-12-04 00:31 got the same words. No number of a result was changed |
| 2026-12-04 02:22 | tool `asm-check.py` run again (02:22:12 to 02:22:39) after a change of three texts that it writes: the word line of `summary.md` and two sentences of the table of facts (the head comment of the tool got the same word as the word line) | 180 comparisons, 0 differences. `summary.json` and `summary.md` are written again. Against the files of 01:53, `summary.md` differs in the time of the run and in the three texts, `summary.json` differs in the time of the run and in the two sentences, and nothing else differs. The three texts: "the compile-time condition" in place of "the compile-time test" for the gate functions. "The stack objects that the compiler adds when the gate line accepts the shape" in place of "the stack objects that the gate line switches on". "Start at addresses that differ by 16 bytes modulo 64 from those of the PR build" in place of "lie 16 bytes off modulo 64" |
| 2026-12-04 02:23 | correction of this record after review round 2. A final review read the result page as built on 2026-12-04 01:57 UTC and this file, and gave 6 findings. Each finding was checked against the record, the builds and the printed page before a change | two texts of this file corrected. (1) Section "Every changed code line of the PR, sorted into the blocks": the first text said "The second buffer is not a changed line". Corrected: no line of the PR declares a second buffer. The line that declares `P` is unchanged, the PR has the function compiled for 4 and for 16 heads, and each compiled function has its own `P`. (2) Section "What these checks do not cover", the two items on the nightly builds: "no full symbol table" in place of "no symbol table". A nightly build holds a dynamic symbol table and no `.symtab` (read again with `readelf -SW` in the nightly builds of Nov 25 and Nov 26: no section `.symtab`, no `.debug` section, `.dynsym` with 876 entries). The result page got the same wording at its two places on the nightly builds, and three more changes: the caption of Figure 2 now says that the run-time check runs on every CPU, section D of the page names the source of the count of 12 checked builds, and the quoted questions of jhan are drawn letter for letter (before: the body font drew `->` as an arrow and the `x` of `weights_times_v_128x4` as a multiplication sign). No number of a result was changed |
| 2026-12-04 02:36 | result page published at 02:36:54 with the check of the compiled builds after the three questions of jhan. Part 1: new notes at the code lines 150, 160, 198, 251 and 253 of Figure 2, a new caption of Figure 2, new word entries (gate line, second P, explicit instantiation, AMX branch, run-time check), the file name of block 3 in the words of Figure 1, and the task text of jhan above the short version. Part 2: section I holds the three questions with their answers, the table of the 12 builds and build j; the sections C, G, K and M and the list of my errors (item "Fifth") are corrected. Before the publication, three review agents and two final checks read the page and this file (rows of 01:54 and 02:23), and I read the two printed pages of part 1 and the new part of section I | https://claude.ai/artifact/7xYgvhxrAkZTdayENKxCqn, version `1796351814-a14c` (the version before: `1796284126-3a05`). Print check at 02:36: 46 printed pages, part 1 on 2 pages with 45 and 47 px free, no element wider than the text column. The live `index.html` has 455,834 bytes, and its sha256 `cc50f0857786f696` (first 16 digits) is the one of the local page `muse-glimmer/pr5022-bisect/pr5022-bisect.html`. The table of the steps inside the page ends with the row of 02:23. Copies of the page, of the generator and of this file as they were before this work: `asm-check-20261203/page-before` |
| 2026-12-04 06:41 | new task of jhan: the PR with `return false` in the gate function `shape_ok`, "to confirm my understanding" (no AMX code and no AMX data of Muse Glimmer in the build, so no loss on the AMD CPU) | the task text stands verbatim in the section "Test of jhan of 2026-12-04". Two patches written: `patches/gate-return-false.patch` (the test) and `patches/no-16-head-instantiations.patch` (for an extra build of mine). Both apply to the PR commit (checked with a scratch index: no work tree file and no branch of the tron repository changed) |
| 2026-12-04 06:44 to 06:50 | builds o (PR with `return false`) and l (lower-case L: the same without the three explicit instantiations for 16 heads) on the build machine sw-dev-01, work trees `swd-r1` and `swd-r2`, 4 jobs each, started at 06:44:33 | the build script ended both with its end marker "ok" (build o at 06:50:03, build l at 06:49:59). The builds are stored as `swdbuild.o-67a380d9` (sha256 `e977044844b727c0`, first 16 digits) and `swdbuild.l-67a380d9` (`5aa7eda895568e5c`). 28 compiler warnings per build, all for the two unused parameters of `shape_ok` |
| 2026-12-04 06:45 | andoria-07, read-only look, and a look at the other work of jhan on this machine | no login, 1-minute load average 0.06, no engine, 4 huge page files of the account bcraig with 4,294,967,296 bytes (4 GiB) each, 256 of 272 huge pages free, memory error counters 0 (command output: `gate-off-20261204/look-andoria-07-0645.txt`). Found: another AI agent session of jhan (work folder `exec/intel-amd-followup-20261203`) ran short runs of its own test programs on andoria-07 until 06:02 UTC. So I asked jhan at 06:50 UTC how to share the machine, and started no run |
| 2026-12-04 06:50 to 07:41 | desk read of the builds o and l (lower-case L) by one AI agent. A second AI agent measured the numbers again with other commands. A third read the tron source and the CMake build files. A fourth reviewed the run design. The four agents started at 06:50 UTC, and the desk read and its repeat ran from 06:52 to 07:41 | build o keeps the second buffer `P` (TLS block 16,497 bytes) and all six AMX kernel functions, with 0 references. Its kernel of Muse Glimmer equals the kernel of build g in all 1,771 instructions (frame 9,408 bytes). Build l has one `P` (TLS block 14,449 bytes). Verifier: of 70 claims, 65 confirmed, 1 count corrected (32 thread-local symbols in front of the second `P`, not 34), 4 not checked. The design review gave 2 must-fix points, 9 should-fix points and 5 notes. Must-fix point 1: the pairs C to o, C to p and C to l must be judged for a loss and for a gain. Must-fix point 2: the other session can disturb a run. The section of the test takes up both must-fix points. One should-fix point is covered in part: the huge page files of the account bcraig were compared before the start, and jhan was not asked about this account |
| 2026-12-04 16:01 | answer of jhan to the question on the machine: "please monitor the other session, after it is done, you can start" | I read the record of the other session and the state of andoria-07 from 16:02 to 16:03 UTC (command outputs: `gate-off-20261204/other-session-look-1602a.txt`, `other-session-look-1602b.txt`, `look-andoria-07-1603.txt`). The record of the other session says that its work is delivered (page published 12:35 UTC) and that it waits for jhan. Its last run on andoria-07 ended at 06:02:54 UTC (its record, row of 06:13). The newest top-level entry of its folder on andoria-07 is from 06:01:40 UTC, and its newest result file on the shared filer is the look of 06:10:37 UTC. andoria-07 at 16:03:15 UTC: no login, 1-minute load average 0.12, no process of ours, no process above 2 % of one CPU, the 4 huge page files of bcraig at 4,294,967,296 bytes (4 GiB, equal to `hugepages-before.txt`), 256 of 272 huge pages free, arm trees C, D and g present |
| 2026-12-04 16:04 | prepared before the first run: at 16:04 three arm lines at the end of `settings-andoria-07.sh` (o, p, l) and two rows in the table of `places.py` (o, l). `arms/gate-off.arms` and `specs/sp-gateoff.spec` are from 06:47 UTC. One comment line of the spec was changed at 16:05:27 UTC | check of the settings (command output: `gate-off-20261204/settings-proof-1604.txt`): a shell that reads the arms file and then the settings file prints, for each of the arms C, D, g, o, p and l (lower-case L), the expected build name, its sha256 and the glibc setting 3,968. The variable `ARMS_G` is empty, as wanted: a sampler queue then takes its arm from its spec line. The sha256 values of the two stored builds equal the values in the settings lines |
| 2026-12-04 16:05 | predictions and the reading rule written into this file, before the first run | section "Test of jhan of 2026-12-04": predicted places (o and p at the place of arm g, l at the place of arm C), predicted results for 14 pairs, and what result confirms the expectation of jhan and what result confirms my prediction |
| 2026-12-04 16:05 | start of the queues on andoria-07, after a look on the machine at 16:05:19 | look: no login, 1-minute load average 0.07, no process of ours, the 4 huge page files of bcraig at 4,294,967,296 bytes (4 GiB), 256 of 272 huge pages free (`gate-off-20261204/look-andoria-07-1605.txt`). Start at 16:05:39 UTC with `start-queues.sh 07 sp-gateoff gate-off "601 602 603 604" "C D g o p l"`: 69 script files copied to `scripts-07`, sampler queue and counted queue started (`gate-off-20261204/queue-start-1605.txt`) |
| 2026-12-04 16:05 to 16:08 | queue `sp-gateoff`: one run per arm o and l (lower-case L) with the stack pointer sampler, passes 9601 and 9602, 2 rounds, not counted (marker "done" at 16:08:27, 0 repeated attempts) | stack pointer offset inside the kernel, both engines, 100.0 % of the samples: o 3,456, l 1,408. Both equal the prediction (`places.py`, file `places.json`). So the score array `s_pages` lies at byte 4,032 in arm o (the place of the arms g, T and Q) and at byte 1,984 in arm l (the place of the arms C and n) |
| 2026-12-04 16:08 to 16:21 | pass 601 of the counted queue, complete at 16:21:47 | check with `load-summary.py 601-601`: each of the six runs used the expected build and the glibc setting 3,968 (C `b35build.a-1a7e0b63` `ed403f1ec3e95919`, D `b35build.b-67a380d9` `c84f3bacabc40b83`, g `swdbuild.g-67a380d9` `c73d6bac9be82552`, o and p `swdbuild.o-67a380d9` `e977044844b727c0`, l `swdbuild.l-67a380d9` `5aa7eda895568e5c`). Load before the runs: at most 0.05 % of all CPUs busy, largest other process 8.5 % of one CPU (tailscaled, before the run of arm p), no other login. The queue watcher printed the decode perf of the six arms of this pass. No pair was computed |
| 2026-12-04 16:20 to 16:29 | review of the section of this test by two AI agents while the queue ran (workflow `pr5022-gate-off-record-review`: one agent checked the facts against the files, one checked the wording), and the corrections | facts: 2 wrong numbers (24,937 moved function symbols, not 22,633; 9 should-fix points of the design review, not 8), 6 statements that were too strong or had no file in the record, 7 notes. Wording: 42 findings (3 must fix, 24 should fix, 15 notes). Corrected from 16:24: the texts outside the two prediction sub-sections. The two prediction sub-sections stay as written at 16:05, and the new sub-section "notes on the two sub-sections above" holds the definitions and the plain forms. The command outputs of the machine looks and of the settings check were copied from the session record into files under `gate-off-20261204`. Not taken up: a reference section at the end (plain-english Rule 5), because the whole record gives file and line references inside the sentences. Result file: `gate-off-20261204/workflow-record-review.json` |
| 2026-12-04 16:21 to 17:00 | passes 602 to 604 of the counted queue | pass 602 complete at 16:34:47, pass 603 at 16:47:48, pass 604 at 17:00:48. The chain ended at 17:00:46 with "ok" and 0 repeated attempts, and the queue wrote its end marker at 17:00:48. Arm order: 601 g l D p o C, 602 g p C o l D, 603 D l C o p g, 604 l g C D p o |
| 2026-12-04 17:00 | read-out of the passes 601 to 604 at 17:00:58, with the command that the section fixed before the runs | C to o −1.40 % (interval −1.64 to −1.17, "loss"), C to p −1.07 % (interval −1.28 to −0.87, "loss"), C to l −0.22 % (interval −0.52 to +0.08, "stable"), C to D −2.81 % ("loss"), C to g −1.19 % ("open"). By the reading rule: statement (c) of jhan does not hold for the build with `return false`, and my prediction holds. Neither rule pair is "open", so the passes 605 to 608 did not run. 11 of the 14 predictions held (missed: p to l, D to g, D to p). Files: `analysis-gateoff.json`, `gate-off-20261204/readout-601-604.txt` |
| 2026-12-04 17:01 | machine hygiene on andoria-07 after the queue, at 17:01:17 to 17:01:30 | `restore-hugepages.sh` (copy `scripts-07`) ran at 17:01:20: the four huge page files of bcraig (`slice-0..3-of-8`) are at 4,294,967,296 bytes (4 GiB), 256 of 272 huge pages free (120 on node 0, 136 on node 1), record `andoria-07/hugepages-after.txt`. Second look at 17:01:30: the process list showed the shell of this check only, and no login. The memory error counters are 0 in the output of 17:01:20. The 1-minute load average was 71 at 17:01:20, 34 s after the end of the last run (it falls after the engines stop). The first lines of the hygiene output (process list and huge pages before the restore) were cut by the command that saved the output, so the sizes before the restore are not in a file |
| 2026-12-04 17:01 to 17:03 | checks on the 24 runs | `load-summary.py 601-604`: every run used the expected build and the glibc setting 3,968, at most 0.06 % of all CPUs busy before a run, largest other process 11.4 % of one CPU (tailscaled), no other login. `engine-split.py`: both engines show the same sign for the pairs C to o, C to p and C to l. `collision-check.py`: "COLLISION-CHECK clean". The record file of the other session gained one bookkeeping record of 347 bytes at 16:20:21 UTC (type `artifact-autoreact-ledger`, no tool call), and no file of its work changed. Rounds: no round lies more than 1 % from the median of its run, and each round of the run of arm g in pass 601 is lower than the round of the same number in the three later runs. Memory node of the file pages of rinzler: C (96.2 % of its pages) and D on node 1, g, o, p and l on node 0 |
| 2026-12-04 17:04 | results written into this file | sub-section "Gate-off test: results", the short version of the section, and one item in the short version of this file. A workflow of AI agents then computes the pairs again from the run records, checks the runs and the reading, and brings the test into the result page |
| 2026-12-04 18:42 | correction of this record after the review | Three AI agents checked the results after the runs (folders `gate-off-20261204/verify-results` and `gate-off-20261204/verify-integrity`), and three AI agents reviewed the result page. Changed in this file: the short version of the section of the test, the sub-section "Gate-off test: results", and the State rows of 17:01 and of 17:01 to 17:03. No number of a result changed. (1) Times. The State rows of 16:08 to 17:00 give "complete at" 16:21:47, 16:34:47, 16:47:48 and 17:00:48. These are the times at which the queue watcher on the agent machine saw a pass complete. By `andoria-07/l2-chain.log` the last runs of the four passes ended at 16:21:31, 16:34:35, 16:47:39 and 17:00:43 UTC. The queue wrote its end marker at 17:00:46 UTC, not at 17:00:48 (time of the file `queue-counted-601.done`). These two rows are not changed. (2) One sentence of the sub-section "limits known before the runs" is wrong: "The run scripts of this queue check the load only before a run." The run script `l2-run.sh` takes a second load sample after the engines stopped. The results sub-section holds the correct statement. (3) New in the results sub-section: the margin of 0.022 percentage points of the pair C to p, the two levels of arm g, the reading for each engine alone, the five differences between build l and the build with `return false`, the run that would separate the stack place from the build (not done), the slower rounds 2 and 4, the clock warning in pass 603, the last times of the other session (tool call 12:41:23 UTC, login 12:37:53 UTC; the sentence before said "no tool call after 13:37 UTC"), and the size of `/var/tmp/jhan` (6.7 GiB). (4) Wording: the verdict on statement (c), the prediction cell of C to l in the result table (now the text of 16:05 UTC), "percentage points" in the three missed predictions, the State row of 17:01 (the memory error counters are in the output of 17:01:20, not in the second look), and the State row of 17:01 to 17:03 ("the same sign", "each round", "file pages of rinzler"). (5) Not changed in this step, since these places lie outside the part of the file that this step may edit: the item of this test in the short version at the top of the file, the first use of "queue watcher" in the notes of 16:26 UTC, and the two sentences named under (1) and (2). (6) New data in `gate-off-20261204/apply-round1`: `sp-other-samples.py` ran for all 20 sampler runs. In the two sampler runs of this test, 16 of 43,743 samples lie at another stack pointer offset: 8 in the entry code and 8 in the exit code of the kernel (listing of that code: `kernel-entry-exit-o-l.txt`, tool `kernel-entry-exit.py`) |
| 2026-12-04 19:20 | last corrections of this record and of the page generator, by the session that owns this record | The last review agent of the workflow left two findings of the class "should fix" and seven notes open, since its fix steps were not allowed to edit these places. A copy of this file before this step is `gate-off-20261204/README-before-last-corrections.md`. No number of a result changed. (1) The item of this test in the short version at the top of this file said that the build loses decode perf "because the second buffer stays in the build". The runs do not separate the buffer in the build from the stack place. New text: the desk read shows that the second buffer stays, so the build keeps the stack place of the PR without the gate line. The two losses now stand without a second minus sign. (2) Sub-section "limits known before the runs": the sentence "The run scripts of this queue check the load only before a run." is marked as wrong in place, with a pointer to the correction in the results sub-section. (3) Notes of 16:26 UTC: the first use of "queue watcher" names the script `watch-queue.sh`. (4) Table of the four statements, row (d): one sentence says what "in part" means. (5) Results sub-section, new item: the share of the loss of the PR that a build gives back (build g 58 % in the passes 601 to 604 against 39 % in the passes 501 to 504; the two copies of the build with `return false` 50 % and 62 %). (6) Item (5) of the row of 18:42 is out of date: the two places that it names first are corrected by (1) and (3), and the wrong sentence is marked by (2). The two times of the State rows of 16:08 to 17:00 stay as they are, with their correction in the row of 18:42. (7) Time of the row of 16:05: that row gives 16:05:39 UTC, the time that the start script printed at its end. By `andoria-07/l2-chain.log` the first sampler run started at 16:05:34 UTC. That row is not changed. (8) Page generator `gen_page.py`, section G, second fix round of the workflow (19:06 UTC), six texts: the table cell "4,032 (predicted)" of the second copy; "The two means are 50 % and 38 % of the loss of the whole PR"; the sentence with 0.86 % in the item on build l against build o; "Statement (b) does not hold for the second P"; "So the earlier queues show no effect of the first run."; and the new item on the share that build g gives back. (9) Page generator, this step: the pointer "New test: section G" in the title row is a link to the new sub-section; "followed the stack place" in two sentences; the sentence with 50 % and 62 % beside the share of build g; and the sentence on "in part" in row (d) of the table of the four statements |
| 2026-12-04 19:22 | result page published at 19:22:28 with the test of jhan of 2026-12-04 (the gate set to `return false`, passes 601 to 604). Part 1: the pointer "New test: section G" in the title row, a link to the new sub-section. No finding of part 1 changed. Part 2: a new sub-section at the end of section G (task text, the four statements with their verdicts, the two patches, the desk read of the builds, predicted and measured stack places, the 14 pairs with a figure, the reading by the rule fixed before the runs, the load, the limits), rows of the builds o and l in section B, and entries in the sections E, J, M, N and O. Before the publication a workflow of 11 AI agents computed the 14 pairs again from the run records (0 differences), checked the integrity of the 24 runs, reviewed the text, built the page and reviewed it in two fix rounds (rows of 18:42 and 19:20). I read the two printed pages of part 1 and the printed pages 24 and 30 of the new sub-section | https://claude.ai/artifact/7xYgvhxrAkZTdayENKxCqn, version `1796412148-a37d` (the version before: `1796351814-a14c`). Page file `muse-glimmer/pr5022-bisect/pr5022-bisect.html`: 536,901 bytes, sha256 `edf9cb1ca2b62031…`, equal to the served file (list of the files of the artifact after the publication). Print check at 19:21 UTC: 55 printed pages, part 1 on 2 pages with 45 px and 47 px free, 0 elements wider than the text column. This row is not on the published page, since the page was built before it |
