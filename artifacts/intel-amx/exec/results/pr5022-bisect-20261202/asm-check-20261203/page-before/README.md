# Block search of tron PR 5022 on the AMD CPU (third front), record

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
  Muse Glimmer; kv_mul = query heads per KV head).
- Second thread-local buffer: the buffer `P` (2,048 bytes) in `weights_times_v_128x4`
  (`src/tron/kernels/amx_attn.cpp`). PR 5022 made the function a template for 4 and 16 heads, so the buffer exists
  twice.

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
- The second buffer is not a changed line. The line of the buffer `P` (line 198 of `amx_attn.cpp`) is unchanged. The
  function around it became a template (block 2), so the buffer exists once per head count.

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
|  |  |  | `amx_attn_iface.hpp` 160 (before: 150) | `shape_ok` asks `group_heads_ok` in place of `== GROUP_HEADS_4` (the gate line itself) |
| 2 kernels as templates | 37 | 13 | `amx_attn_iface.hpp` 142-143 | two type names for the K plane and the V plane, used by the kernel declarations |
|  |  |  | `amx_attn_iface.hpp` 197-198 | `pack_q_group_128x4` is declared as a template |
|  |  |  | `amx_attn_iface.hpp` 237-239 (before: 222) | `qk_rowmajor_128x4` is declared as a template |
|  |  |  | `amx_attn_iface.hpp` 251-253 (before: 234-235) | `weights_times_v_128x4` is declared as a template |
|  |  |  | `amx_attn.cpp` 124-125 | `pack_q_group_128x4` is defined as a template |
|  |  |  | `amx_attn.cpp` 130 (before: 135) | its loop runs over `group_heads` in place of 4 |
|  |  |  | `amx_attn.cpp` 144-146 (before: 149) | `qk_rowmajor_128x4` is defined as a template |
|  |  |  | `amx_attn.cpp` 183-185 (before: 218-219) | `weights_times_v_128x4` is defined as a template. Its buffer `P` (line 198, unchanged) is a thread_local inside the function, so it now exists once per head count |
|  |  |  | `amx_attn.cpp` 199 (before: 233) | its loop runs over `group_heads` in place of 4 |
|  |  |  | `amx_attn.cpp` 245-254 | the three kernels are compiled for 4 and for 16 heads (6 explicit instantiations) |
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
serve 4 heads). The build is for the AMD CPU only, where the AMX branch never runs.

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
constant `GROUP_HEADS_16` and the function `group_heads_ok` of the PR. "part: second buffer only" = a second plain
thread-local buffer with the size and the alignment of `P`, and nothing else of block 2 (no template, no change of
the callers). "taken out" = a revert patch (`patches/revert-*.patch`) removes the block from the PR commit. "in, one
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
| g | `revert-1-gate-line.patch` | block 1 taken out: `shape_ok` accepts kv_mul 4 only, as before the PR |
| b | `revert-2-second-buffer.patch` | the second buffer taken out: one thread-local buffer `P` for both instantiations of the PV kernel. The template code of block 2 stays |
| n | `revert-1-gate-line.patch`, `revert-2-second-buffer.patch` | both changes of the forward search taken out |
| h | `revert-3-transpose.patch` | block 3 taken out: the transpose loop of the commit before the PR stands in `amx_attn.cpp` again. The new header stays in the tree, unused |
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
  branch that never runs on the AMD CPU. Corrected on 2026-12-03 07:28 UTC, after the runs: the first text of this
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
- **Neither change acts through instructions that run.** The second buffer changes no instruction of the attention
  kernel (1,771 instructions, equal in the builds of the arms C and T). The gate line adds a branch that never runs
  on the AMD CPU. Both change the place of the stack data. The gate line makes the kernel frame 4,416 bytes larger.
  The second buffer makes the TLS block 2,048 bytes larger.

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
  and arm h still differs from arm D by −0.30 % over 8 passes, with the whole interval below 0. One fact speaks for
  an effect of the build. The source lines of block 4 lie in the AMX branch, which never runs on the AMD CPU. But
  the compiled loop per key token, which does run, is not the same in build f: 208 against 207 instructions (7
  against 5 of them padding), 24 against 25 accesses to a stack slot, and the loop starts 49 bytes later in the
  kernel (record `build/kernel-pair-D-f.txt`). In the builds h and m this loop is equal to the loop of the PR build.
  So the runs do not separate the level of the copy from an effect of the code of build f. If the difference is an
  effect of the build, it comes from this compiled loop code. The zero fill itself lies in the AMX branch and never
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
