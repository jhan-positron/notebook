4a5,7
> The task text of jhan (2026-12-02), verbatim: "The thought: Binary search of PR5022 code changes and identify the
> smallest change causing the regression."
> 
126c129
< |  |  |  | `amx_attn_iface.hpp` 160 (before: 150) | `shape_ok` asks `group_heads_ok` in place of `== GROUP_HEADS_4` (the gate line itself) |
---
> |  |  |  | `amx_attn_iface.hpp` 160 (before: 150) | `shape_ok` uses `group_heads_ok` in place of `== GROUP_HEADS_4` (the gate line itself). The compiler evaluates both forms, and neither leaves a call in a build. |
136c139
< |  |  |  | `amx_attn.cpp` 245-254 | the three kernels are compiled for 4 and for 16 heads (6 explicit instantiations) |
---
> |  |  |  | `amx_attn.cpp` 245-254 | the three kernels are compiled for 4 and for 16 heads (6 explicit instantiations). The statement at the lines 253 to 254 creates the 16-head PV kernel, and with it the second buffer `P`. |
385c388,390
< constant `GROUP_HEADS_16` and the function `group_heads_ok` of the PR. "part: second buffer only" = a second plain
---
> constant `GROUP_HEADS_16` and the function `group_heads_ok` of the PR. Both forms give the same build (added on
> 2026-12-04 00:31 UTC): build j holds block 1 in the code form of the PR on the commit before the PR, and it equals
> build S byte for byte (section "Check of the compiled builds"). "part: second buffer only" = a second plain
444c449
< | h | `revert-3-transpose.patch` | block 3 taken out: the transpose loop of the commit before the PR stands in `amx_attn.cpp` again. The new header stays in the tree, unused |
---
> | h | `revert-3-transpose.patch` | block 3 taken out: the transpose loop of the commit before the PR stands in `amx_attn.cpp` again. The header file `amx_attn_transpose.hpp` stays on disk and is not compiled into build h |
878,881c883,895
< - **Neither change acts through instructions that run.** The second buffer changes no instruction of the attention
<   kernel (1,771 instructions, equal in the builds of the arms C and T). The gate line adds a branch that never runs
<   on the AMD CPU. Both change the place of the stack data. The gate line makes the kernel frame 4,416 bytes larger.
<   The second buffer makes the TLS block 2,048 bytes larger.
---
> - **Both changes move the stack data. The gate line also adds instructions that run.** The second buffer changes no
>   instruction of the attention kernel (1,771 instructions, equal in the builds of the arms C and T). The gate line
>   adds the AMX page code to the kernel (the code of the function `apply_dense_amx_page`, which serves one KV page
>   with the AMX kernels). The AMX page code never runs on the AMD CPU. The gate line also adds a test in front of
>   that code, and this test runs on every CPU. The compiled loop per key token has 208 instructions in build S
>   against 204 in the build of arm C. The runs show no cost of these instructions. The gate line alone gives −0.20 %
>   (pair C to S, interval −0.46 to +0.05). This result bounds the cost. It does not measure the cost as zero. The
>   conclusion that the stack place decides the loss stands on the fixed-place runs (C to V −3.40 %, C to K −2.95 %,
>   C to W −0.05 %). Both change the place of the stack data. The gate line makes the kernel frame 4,416 bytes larger.
>   The second buffer makes the TLS block 2,048 bytes larger. Corrected on 2026-12-04 00:31 UTC: the first text of
>   this item began with "Neither change acts through instructions that run." and said "The gate line adds a branch
>   that never runs on the AMD CPU." The listings of the builds S and D show that this was too strong for the gate
>   line (section "Check of the compiled builds", question 1).
984c998,1002
<   and arm h still differs from arm D by −0.30 % over 8 passes, with the whole interval below 0. One fact speaks for
---
>   and arm h still differs from arm D by −0.30 % over 8 passes, with the whole interval below 0. This third reason is
>   weaker support than a pair of two copies of one build (added on 2026-12-04 00:31 UTC). Build h is not a copy of the
>   PR build. It comes from the build machine sw-dev-01, and the PR build of arm D comes from delphi-3b35. The 16-head
>   QK kernel (the compiled function `qk_rowmajor_128x4` for 16 heads) is 216 bytes larger in build h. So 29,178
>   functions behind it lie 16 bytes off modulo 64 against the PR build. One fact speaks for
1051a1070,1342
> ## Check of the compiled builds after three questions of jhan (2026-12-03)
> 
> jhan read the result page (version `1796284126-3a05`) and asked three questions on 2026-12-03. Four checks answered
> them. The first agent started at 23:04 UTC. Each check read the tron source of the two commits and the compiled
> builds. No check ran a build on a test machine. A second agent (here: the verifier) repeated each check with its own
> tools. One more agent (here: the critic) read all results against this record and against the page. Where a verifier
> corrected a number, this section holds the corrected number.
> 
> - **Evidence:** the folder `exec/results/pr5022-bisect-20261202/asm-check-20261203`. Its file `workflow-result.json`
>   holds the results of the four checks, of the four verifiers and of the critic.
> - **Tool:** `asm-check.py` measures the facts of this section again in 12 builds. It stops when a number differs
>   from the verified results. Its run of 2026-12-04 00:17 UTC made 180 comparisons and found 0 differences. It wrote
>   `asm-check-20261203/summary.json` (the data) and `summary.md` (the same data as tables).
> - **Numbers:** every number of this section that describes a build stands in `summary.md`, unless the sentence
>   names another source. Every number in percent is a decode perf result of the section "Results" of this file. The
>   numbers after "interval" are the confidence interval of that result.
> 
> Words of this section:
> 
> - Gate functions: `group_heads_ok`, `shape_ok` and `eligible` in `h/tron/kernels/amx_attn_iface.hpp`. Together they
>   are the test that decides which model shapes get the AMX code. `shape_ok` holds the gate line.
> - AMX kernels: the three functions of `src/tron/kernels/amx_attn.cpp` that use AMX instructions. QK kernel =
>   `qk_rowmajor_128x4` (the product of the queries and the keys). PV kernel = `weights_times_v_128x4` (the product of
>   the attention weights and the values). The third one is `pack_q_group_128x4`.
> - AMX page code: the function `apply_dense_amx_page` in `h/tron/models/self_attention.hpp`. It serves one KV page
>   with the AMX kernels. It is always inlined: the compiler copies its code into the attention kernel.
> - `.symtab`: the full symbol table of a build, local names included. `.dynsym`: its table of the names that other
>   programs can see.
> - Build S: the test build with the gate line (arm S). Build j: a new build of this check (section "Build j" below).
> - The result page and `summary.md` say "attention function" for the attention kernel of this file.
> 
> ### Question 1 of jhan: "The gate line impact does not make sense to me: this testing code change, '154 + return model_head_size == HEAD_SIZE_128 && (model_kv_mul == GROUP_HEADS_4 || model_kv_mul == 16);' essentially removed the function call to group_heads_ok. However I'd expect compiler would inline that simple function and thus the product binary has no function call either. If not done yet, please poke the binary assembly and confirm whether the function is indeed kept as function or inlined."
> 
> Answer: `group_heads_ok` is not kept as a function, and it is not inlined either. The compiler computes its result
> while it compiles. So the expectation of jhan holds: no build has a call of it. The test line also removed no call,
> because the commit before the PR has no `group_heads_ok`.
> 
> - **No call exists.** Every use of the three gate functions in product code stands at a place where C++ needs the
>   value at compile time: a `constexpr` variable, a `static_assert`, an `if constexpr` condition or a `requires`
>   clause (a compile-time condition on a template). This holds at both commits. None of the 12 builds has a symbol
>   of a gate function: 0 in `.symtab` (139,020 to 139,027 entries per build) and 0 in `.dynsym` (876 entries per
>   build).
> - **The name `group_heads_ok` still stands inside 8 symbols of the PR build.** None of them is the function. They
>   are 6 AMX kernel functions and the 2 buffers `P`. Each carries its `requires` clause inside its name. The builds
>   g, h, f and m hold the same 8 symbols. The builds b and n hold the 6 functions only. The builds C, S, T, U and j
>   hold none.
> - **The attention kernel calls no gate function.** With the gate line it has 6 calls into the AMX namespace
>   `tron::amx_attn_h128g4`: `available`, `begin_region`, `pack_q_group_128x4`, `qk_rowmajor_128x4`,
>   `weights_times_v_128x4` and `end_region`. Without the gate line it has 0 such calls. No build has an indirect
>   call (a call through a pointer) in the attention kernel.
> - **The one-line test form and the code form of the PR give the same build.** Build j holds block 1 as the PR wrote
>   it: the constant, the function and its call. It equals build S byte for byte: 155,342,768 bytes each, the same
>   sha256 (`891c56b0df0fb469`, first 16 digits), 0 differing bytes. So the pair C to S does not compare a call with
>   an inline expression. It compares a gate that refuses 16 heads with a gate that accepts 16 heads.
> 
> What the gate line does change in a build. With a gate that accepts 16 heads, the compiler adds the AMX page code to
> the attention kernel of Muse Glimmer:
> 
> | Attention kernel of Muse Glimmer | Build of arm C (gate refuses 16 heads) | Builds S and j (gate line added) | Build of arm D (PR 5022) |
> |---|---|---|---|
> | Size (bytes) | 10,119 | 13,239 | 13,181 |
> | Instructions | 1,771 | 2,328 | 2,316 |
> | Calls into the AMX namespace | 0 | 6 | 6 |
> | Frame (bytes) | 9,408 | 13,824 | 13,824 |
> | `s_pages` at frame byte (bytes from the stack pointer) | 576 | 1,472 | 1,472 |
> | `dot_q` at frame byte | 5,248 | 9,664 | 9,664 |
> | Compiled loop per key token (instructions) | 204 | 208 | 207 |
> 
> - **The frame grows by 4,416 bytes** (13,824 − 9,408). The stack objects that the gate line switches on have 12,608
>   bytes: 4,096 + 8,192 + 3 × 64 + 128. The frame grows by less than that. The compiler gives the two large AMX arrays
>   the frame bytes of the arrays of the normal path: the AMX output array `amx_o` (8,192 bytes) lies at frame byte
>   1,472, and the AMX score array (4,096 bytes) at frame byte 9,664. By the reading of the critic the growth is 4,096
>   bytes of the frame slot that `amx_o` shares with `s_pages`, plus 320 bytes of four new objects (3 × 64 + 128).
> - **The AMX page code never runs on the AMD CPU.** All 340 attention statistics files of the block search say
>   `amx_available` false. The 36 files of the sampler runs count 0 AMX visits. The 304 files of the counted passes
>   hold no visit counts.
> - **A part of the added code runs on every CPU.** Per call of the attention kernel: 1 call of `available()` (the
>   test whether the CPU has AMX), a zero fill of `amx_packed` (a set of flag bits, 128 bytes), 1 byte store, and 1
>   byte compare at the exit. Per query token and KV page: 1 byte compare and 1 pointer test. The compiled loop per
>   key token has 208 instructions in build S against 204 in the build of arm C. These are counts of compiled code,
>   not of executed instructions.
> - **So one item of this record was too strong.** The item "Neither change acts through instructions that run" of
>   the section "What the results say" did not hold for the gate line. It is corrected in place.
> - **The runs bound the cost of this code. They do not measure it as zero.** The gate line alone gives −0.20 % (pair
>   C to S, interval −0.46 to +0.05). The interval contains 0, and copies of one build differ by up to 0.9 %.
> - **The gate line acts on decode perf through the stack place.** The larger frame and the new frame byte of
>   `s_pages` together move the start of the score array by 576 bytes inside its memory page: from byte 1,984 to byte
>   2,560 without the second buffer, and from byte 4,032 to byte 512 with it. Byte 512 is the slow place. The
>   fixed-place runs carry this conclusion: C to V −3.40 %, C to K −2.95 %, C to W −0.05 %.
> 
> ### Question 2 of jhan: "h/tron/kernels/amx_attn_transpose.hpp has code changes, is it part of the 5 blocks as you experimented reverting? If not, why not?"
> 
> Answer: yes. The file is block 3 (transpose in a header), and build h takes block 3 out of the PR.
> 
> - **All 67 code lines of the file lie in block 3,** and in no other block (table of the blocks, row
>   `amx_attn_transpose.hpp` 1-94).
> - **What the patch of build h does** (`patches/revert-3-transpose.patch`). It removes the include of the header and
>   the one call of `transpose_scores` in `src/tron/kernels/amx_attn.cpp`. It puts back the transpose loop of the
>   commit before the PR (33 lines, 28 of them code lines, by the count of the verifier) and the constant
>   `TILE_FP32S`.
> - **The header file stays on disk, and it is not compiled into build h.** No product file includes it any more. The
>   debug line table of a build maps its code bytes to source lines. The table of the PR build names the file in 147
>   rows. The table of build h names it in 0 rows.
> - **Build h keeps the loss.** Against the reference it gives −2.96 % in the passes 501 to 504 (interval −3.20 to
>   −2.73) and −3.01 % over the 8 passes 501 to 508 (interval −3.18 to −2.84). Against the PR build it gives −0.30 %
>   over 8 passes (interval −0.39 to −0.20).
> - **Block 3 changes neither the attention kernel nor the stack data.** In build h and in the PR build the attention
>   kernel has the same size, the same instruction count and the same frame (13,181 bytes, 2,316 instructions, 13,824
>   bytes). The TLS block is the same too (16,497 bytes).
> - **The code of block 3 lies in the QK kernel only, and the QK kernel never runs on the AMD CPU.** The table below
>   shows the compiled functions of the QK kernel.
> - **Build h is not a copy of the PR build.** It comes from the build machine sw-dev-01, and the PR build of arm D
>   comes from delphi-3b35. Its 16-head QK kernel is 216 bytes larger (1,487 against 1,271 bytes). So 29,178 functions
>   behind that kernel lie 16 bytes off modulo 64 against the PR build. The pair D to h (−0.30 %) therefore mixes
>   block 3 with these differences and with the level of one copy. The item of the section "What the results say"
>   that used this pair now says so.
> 
> | Build | Compiled functions of the QK kernel | Size of each (bytes) |
> |---|---|---|
> | C (commit before the PR) | 1 | 1,487 |
> | D (PR 5022) | 2 | 1,487 (4 heads), 1,271 (16 heads) |
> | h (PR without block 3) | 2 | 1,487 (4 heads), 1,487 (16 heads) |
> 
> ### Question 3 of jhan: "I am confused at your explanation, 'second P: thread-local block 14,449 -> 16,497 bytes', what is second P? weights_times_v_128x4 is a template function declaration here."
> 
> jhan asked this at a note of the result page. The note stood at the code line 253 of `src/tron/kernels/amx_attn.cpp`,
> `template void weights_times_v_128x4<GROUP_HEADS_16>(`.
> 
> Answer: "second P" is a note of the page. It is not code of that line. It means the second copy of the thread-local
> buffer `P` (2,048 bytes), the copy that belongs to the 16-head PV kernel. jhan read the line correctly: it declares
> no new function. The note stood at a line that shows no `P`, and it did not say what the line does.
> 
> - **`P` is declared once,** at line 198 of `amx_attn.cpp`, inside the function `weights_times_v_128x4`. PR 5022 did
>   not change that line. It made the function a template with the head count as its parameter (lines 183 to 185).
> - **The lines 251 to 254 are two explicit instantiation definitions.** An explicit instantiation is a C++ statement
>   that makes the compiler emit the code of a template for one argument in this source file. The lines 251 to 252 do
>   it for 4 heads, and the lines 253 to 254 for 16 heads.
> - **Each compiled function of a template has its own copy of a thread-local variable inside it.** So two compiled
>   functions hold two buffers `P`. The comment of the PR at the lines 195 to 197 says the same.
> - **The statement for 16 heads creates the second `P` without any caller.** Build g (the PR without the gate line)
>   holds 0 references to the 16-head PV kernel: no call, no jump, no stored address, and no relocation entry (a note
>   for the loader to write an address). It still holds both buffers `P` and a TLS block of 16,497 bytes.
> - **The statements are needed.** `amx_attn.cpp` is the only source file that is compiled with the AMX options, and
>   the body of the template stands in that file only. So no other source file can compile the function.
> - **The second `P` is the whole difference of the TLS blocks:** 16,497 − 14,449 = 2,048 bytes, the size of one
>   buffer `P`. The lists of the thread-local symbols of the builds of the arms C and D differ in the `P` symbols
>   only, apart from one 16-byte symbol of the Rust library whose name ends with another number (file
>   `verify-q3-second-p/v2-tls-symbol-diff.txt`).
> - **Why 2,048 bytes count.** The TLS block lies at the top of every thread stack, so a larger block moves the stack
>   data of the thread. The second buffer alone gave −1.21 % over 8 passes (pair C to T, interval −1.45 to −0.97).
> 
> Each buffer of the table has 2,048 bytes.
> 
> | Build | Compiled functions of the PV kernel, with the size of each (bytes) | Thread-local buffers of the PV kernel, with the offset in the TLS block (bytes) | TLS block (bytes) |
> |---|---|---|---|
> | C (commit before the PR) | 1: 706 | `P` at 5,696 | 14,449 |
> | T (commit before the PR + a plain second buffer) | 1: 713 | `P` at 5,696, `P_second` at 7,744 | 16,497 |
> | D (PR 5022) | 2: 680 (4 heads), 1,269 (16 heads) | `P` of the 4-head function at 5,696, `P` of the 16-head function at 7,744 | 16,497 |
> | g (PR without the gate line) | 2: 680 (4 heads), 1,269 (16 heads) | `P` of the 4-head function at 5,696, `P` of the 16-head function at 7,744 | 16,497 |
> | b (PR with one buffer for both functions) | 2: 706 (4 heads), 1,367 (16 heads) | `pv_weights_one_buffer` at 5,696 | 14,449 |
> 
> ### Build j
> 
> Build j answers one part of question 1: does the one-line test form of the gate line give another build than the
> code form of the PR? It does not.
> 
> - **Patch:** `patches/gate-line-pr-form.patch` on the commit before the PR (`1a7e0b637e`). It adds the constant
>   `GROUP_HEADS_16` with its compile-time check, the function `group_heads_ok`, and the call of it in `shape_ok` (12
>   changed source lines, record `build/build-j.diff`).
> - **Where and how:** on the build machine sw-dev-01, in the tree
>   `/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-build/swd-s` (the tree of the builds S and U), with clang
>   19.1.7 and 4 jobs.
> - **Times (record `build/build-j.log`):** start 2026-12-03 23:05:49 UTC. The compile and link step ended at 23:10:58
>   UTC after 309 s. The build script ended at 23:11:01 UTC with the marker "ok".
> - **Result:** staged as `swdbuild.j-1a7e0b63`. rinzler has 155,342,768 bytes and the sha256
>   `891c56b0df0fb46918a507b2f88d66e5c93ae1ee2cef8c758fb0626d6bf106e0`.
> - **Build j equals build S byte for byte.** `asm-check.py` compared all 155,342,768 bytes and both sha256 values.
> - **Build j never ran on a test machine.** It needs no run. Every result of build S (arms S and K) holds for it.
> 
> ### What these checks do not cover
> 
> - **Why the stack place is slow on the AMD CPU and not on the Intel CPU is not answered.** The answers end at "this
>   stack place is slow". They name no cause inside the CPU, and they prove no difference between the two systems.
> - **Nightly builds (all models).** The answers are shown for our builds (2 models). A nightly build has no symbol
>   table and no debug data. The evidence there is weaker: no gate name in `.dynsym` (876 entries) and in no section,
>   and the same build options. The check: build both commits with all models and with a symbol table by the nightly
>   recipe, then repeat the symbol check and the call check.
> - **No whole build was disassembled.** "No call anywhere in a build" rests on four facts: no symbol of a gate
>   function, uses at compile time only in the source, no gate call in the listed attention kernels, and build j
>   equal to build S. The check: `llvm-dwarfdump --name=group_heads_ok --name=shape_ok` on the PR build, on the build
>   machine (`llvm-dwarfdump` is the LLVM tool that prints the debug data of a build).
> - **Build j, two small limits.** Its patch puts `group_heads_ok` a few lines lower than the PR and leaves the
>   comments of the PR out. The compiler cache was on, and its counters were not read. The step times (280.8 s and
>   106.9 s for the two model objects) and 14 of 14 recompiled objects show real compiles. The check: one more build
>   of j with the cache off, and a sha256 compare.
> - **Frame slots.** The growth of the frame is split into 4,096 bytes of one shared slot and 320 bytes of four new
>   objects (question 1). The owner of every other frame slot was not read. So "no other slot changed its size" is not
>   shown. The check: the variable locations of the attention kernel in the builds of the arms C and D, read with
>   `llvm-dwarfdump` on the build machine.
> - **Build S at two stack places never ran in the same passes.** Arm S (byte 2,560) ran in the passes 201 to 204.
>   Arm K (the same build at byte 512) ran in the passes 301 to 304. Each was compared with the reference in its own
>   passes. The check: 4 passes with the arms C, S, K and V in one queue.
> - **The cost of the code that the gate line adds on every CPU is bounded, not measured as zero.** Three pairs bound
>   it: C to S −0.20 %, C to Z −0.24 % and C to W −0.05 %. Each interval contains 0, and copies of one build differ by
>   up to 0.9 %. The check: several copies of the build of arm C and of build S, with the score array of both at byte
>   1,984, over 8 passes.
> - **Which data in the frame cost the time.** The block search moves whole stack frames. That the score array costs
>   the time comes from the probe builds of 2026-11-29 on andoria-11, another AMD machine. The check: the probe build
>   on andoria-07 with `s_pages` alone at byte 512.
> - **No stored CPU flag line shows that the CPU of andoria-07 lacks AMX.** The stored facts are `amx_available` false
>   in all 340 statistics files and 0 AMX visits in the 36 files of the sampler runs. The check: `grep -c amx_tile
>   /proc/cpuinfo` on andoria-07 at the next run there.
> - **The pair D to h (−0.30 % over 8 passes) is not attributed.** Three candidates are not separated: the level of
>   the one copy of build h, the other build machine, and the 16-byte shift of 29,178 functions. The check: a build
>   of the unpatched PR on sw-dev-01 beside build h, several copies of each, in the same passes.
> - **Block 3 was never added to the commit before the PR.** As the PR wrote it, the header does not compile there.
>   It needs `group_heads_ok` of block 1, and its call needs the template parameter of block 2. This was checked with
>   g++ 11.4, not with the clang 19.1.7 of the builds. This record holds no sentence with the reason why block 3 was
>   left out of that direction. The check: a test form of the header without its `requires` clause, called for 4
>   heads, and a comparison of its QK kernel with `kernel-pair.py`.
> - **No build takes block 3 out together with another block.** The check: one build with the patches
>   `revert-3-transpose.patch`, `revert-4-zero-fill.patch` and `revert-5-copy.patch` together, several copies, beside
>   the PR build.
> - **The effect of block 3 where its code runs (a CPU with AMX) is not measured.** Build h cannot serve for that,
>   because its 16-head QK kernel stores 4 of the 16 score rows. The check: a revert form that still serves 16 rows,
>   run on an Intel machine with AMX. The rules of this work allow no test on an Intel machine.
> - **No build of the PR without the explicit instantiation for 16 heads exists.** Hypothesis, not tested: the PR
>   without the lines 253 to 254 does not link, because the attention kernel of Muse Glimmer calls the 16-head PV
>   kernel and no source file would compile it. The check: that build, and a build of the PR without the gate line
>   and without these lines, both read with `tls_read.py`.
> - **Nightly builds: 64 bytes of the TLS block are not attributed.** In the nightly builds (all models) the TLS block
>   grows by 2,112 bytes (17,809 to 19,921 bytes). The second `P` explains 2,048 bytes of that. The nightly range holds
>   PR 5022 and other commits. The check: the thread-local symbol lists of builds of the two commits with all models
>   and with a symbol table.
> - **The direction of the shift is not measured.** The stack places are measured modulo 4,096 bytes. There a shift
>   of 2,048 bytes up and a shift of 2,048 bytes down look the same. The direction (down) comes from the rule of this
>   record. The check: the absolute stack addresses of a worker thread against the top of its stack mapping, in the
>   sampler data of the builds of the arms C and T.
> - **Limits of the tools.** The agent machine has no LLVM tools, and its GNU tools (binutils 2.38) cannot read the
>   debug line data of clang 19. The verifiers used their own readers, written in Python. The C++ rules were read in
>   the working draft of the standard, not in the C++23 text that tron compiles with. The compile checks used g++
>   11.4, not the clang 19.1.7 of the builds.
> - **Already in this record:** the difference of the pair V to K (+0.47 %) is not attributed (section "What the
>   results say", item "A small part is not attributed").
> - **Not listed here:** two questions on a fix. Would the frame stay at 9,408 bytes if the AMX page code were not
>   inlined? Can the PR avoid the second `P`? They belong to the fix reports.
> 
> ### The state left behind
> 
> - **Build tree on sw-dev-01.** The tree `swd-s` now holds the source of build j: the commit before the PR plus
>   `gate-line-pr-form.patch`. Until 2026-12-03 23:05:39 UTC it held the source of build U. The source difference of
>   build U is kept as `asm-check-20261203/q1-gate-build/build/tree-s-before-reset.diff`.
> - **tron repository `~/workspace/tron`.** It holds one unreferenced blob, `300eff4041` (a stored file content that
>   no commit and no branch points to). The blob is the header `amx_attn_iface.hpp` with the patch of build j. The
>   patch check of 2026-12-03 23:05:06 UTC wrote it with `git apply --cached` and a scratch index (a temporary index
>   file outside the repository). No file of the work tree and no branch changed.
> - **Evidence folder `exec/results/pr5022-bisect-20261202/asm-check-20261203`,** with its sub-folders:
>   - `q1-gate-asm`, `q1-gate-build`, `q2-block3`, `q3-second-p`: the files of the four checks.
>   - `verify-q1-gate-asm`, `verify-q1-gate-build`, `verify-q2-block3`, `verify-q3-second-p`: the files of the four
>     verifiers.
>   - `critic`: the files of the critic.
>   - `page-before`: copies of the result page, of its generator, of this file and of the block list, as they were
>     before the changes of 2026-12-04.
>   - `scratch`: one test output of the page generator.
>   - Files: `workflow-result.json`, `summary.json`, `summary.md`.
> - **Left in the evidence folder:** `q3-second-p/toy` holds the object files and programs of a small C++ example (240
>   KiB on disk). A safety check did not let the agent delete them.
> - **Staged build:** `swdbuild.j-1a7e0b63` stays beside the other staged builds, under
>   `/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked`.
> - **Patch comment.** The comment of `patches/gate-line.patch` says that the build is for the AMD CPU, and that its
>   result on a machine with AMX would be wrong. The comment of `patches/gate-line-pr-form.patch` does not carry this
>   warning. The two patches give the same build, so the warning holds for build j too.
> 
1135a1427,1440
> | 2026-12-03 23:04 | three questions of jhan on the result page of 07:48 UTC: is `group_heads_ok` kept as a function or inlined; is `amx_attn_transpose.hpp` a part of the 5 blocks, and was it reverted; what does the page note "second P" mean at the code line 253. Four checks started, one agent each (the first agent started at 23:04 UTC): `q1-gate-asm`, `q1-gate-build`, `q2-block3`, `q3-second-p`. A verifier repeated each check, and a critic read all results | the questions stand verbatim in the section "Check of the compiled builds". No check ran a build on a test machine. Evidence folder `exec/results/pr5022-bisect-20261202/asm-check-20261203`; all results in its file `workflow-result.json` (written 2026-12-04 00:03 UTC) |
> | 2026-12-03 23:05 to 23:11 | build j on the build machine sw-dev-01: the commit before the PR plus `patches/gate-line-pr-form.patch` (block 1 in the code form of the PR), in the tree `swd-s`, 4 jobs. The tree was set back to the commit at 23:05:39. Start 23:05:49, compile and link step done at 23:10:58 (309 s), marker "ok" at 23:11:01 | staged as `swdbuild.j-1a7e0b63`. rinzler: 155,342,768 bytes, sha256 `891c56b0df0fb469` (first 16 digits). Equal to build S byte for byte. Build j never ran on a test machine. Records `build/build-j.txt`, `.diff`, `.log` |
> | 2026-12-03 23:04 to 23:38 | check `q1-gate-asm` (23:04 to 23:17, verifier 23:20 to 23:38): the gate functions in the source and in the compiled builds | no build has a symbol or a call of `group_heads_ok`, `shape_ok` or `eligible`. The compiler evaluates them. The gate line adds the AMX page code to the attention kernel of Muse Glimmer: 1,771 to 2,328 instructions, 0 to 6 calls into the AMX namespace, frame 9,408 to 13,824 bytes. The AMX page code never runs on the AMD CPU, but a test in front of it runs on every CPU. Correction of the verifier: the stack objects that the gate line switches on have 12,608 bytes, not 12,480 (the first agent missed the 128-byte bitset `amx_packed`) |
> | 2026-12-03 23:04 to 23:40 | check `q1-gate-build` (23:04 to 23:21, verifier 23:22 to 23:40): build j against build S | equal byte for byte: 155,342,768 bytes each, the same sha256. So the one-line test form of the gate line and the code form of the PR give the same build, and every result of build S holds for the code form of the PR |
> | 2026-12-03 23:04 to 23:44 | check `q2-block3` (23:04 to 23:16, verifier 23:19 to 23:44): the file `amx_attn_transpose.hpp` and the blocks | the file is block 3, with all its 67 code lines. Build h takes block 3 out of the PR. The header file stays on disk and is not compiled into build h (rows of the debug line table that name the file: 147 in the PR build, 0 in build h). Build h is not a copy of the PR build: its 16-head QK kernel is 216 bytes larger, and 29,178 functions behind it lie 16 bytes off modulo 64. Correction of the verifier: the loop that the patch puts back has 33 lines with 28 code lines, not 34 and 29 |
> | 2026-12-03 23:04 to 23:27 | check `q3-second-p` (23:04 to 23:17, verifier 23:18 to 23:27 by the time stamps of its files): the meaning of the page note "second P" | the second copy of the thread-local buffer `P` (2,048 bytes), which belongs to the 16-head PV kernel. `P` is declared once (line 198 of `amx_attn.cpp`). The explicit instantiation at the lines 253 to 254 creates the 16-head PV kernel, and with it the second `P`, without any caller (build g: 0 references to that kernel, both buffers). TLS block 14,449 to 16,497 bytes, a difference of 2,048 bytes. Correction of the critic: the lines 251 to 254 declare no new function, but the C++ grammar lists an explicit instantiation under the declarations, so the word "declaration" of jhan is right |
> | 2026-12-03 23:47 to 23:55 | critic: all results of the four checks and of the four verifiers read against this record and against the result page | 22 open points and 24 points where a result disagrees with this record, with the page or with another result (lists in `workflow-result.json`). The main one: the item "Neither change acts through instructions that run" of this file was too strong for the gate line |
> | 2026-12-04 00:17 | tool `asm-check.py` written and run (00:16:46 to 00:17:13): it measures the facts of the four checks again in the 12 builds C D S T U j g b n h f m, and it stops when a number differs from the verified results | 180 comparisons, 0 differences. 15 more facts are taken from the evidence files, and every evidence file holds the text that carries its fact. Data file `asm-check-20261203/summary.json`, the same data as tables in `asm-check-20261203/summary.md` |
> | 2026-12-04 00:31 | correction of this record: the item "Neither change acts through instructions that run" (section "What the results say") | the first text said that the gate line adds a branch that never runs on the AMD CPU. Corrected: the AMX page code never runs there, but a test in front of it runs on every CPU, and the compiled loop per key token has 208 instructions in build S against 204 in the build of arm C. The runs bound the cost of this code (C to S −0.20 %, interval −0.46 to +0.05) and do not measure it as zero. The conclusion on the stack place stands on the fixed-place runs (C to V −3.40 %, C to K −2.95 %, C to W −0.05 %) |
> | 2026-12-04 00:31 | correction of this record: two rows of the block table (block 1, `amx_attn_iface.hpp` 160, and block 2, `amx_attn.cpp` 245-254). The same two texts were changed in `block-map.py`, and the tool ran at 00:17:35 | row of line 160: "uses" in place of "asks", and one more sentence: the compiler evaluates both forms, and neither leaves a call in a build. Row of the lines 245-254: one more sentence: the statement at the lines 253 to 254 creates the 16-head PV kernel, and with it the second buffer `P`. `code/blocks.json` and `code/blocks.md` changed in these two texts only (compared with the copies in `asm-check-20261203/page-before`) |
> | 2026-12-04 00:31 | correction of this record: the third reason in the item of arm f (section "What the results say"), which uses the pair D to h | added: build h is not a copy of the PR build (other build machine, 16-head QK kernel 216 bytes larger, 29,178 functions behind it 16 bytes off modulo 64). So the pair is weaker support than a pair of two copies of one build |
> | 2026-12-04 00:31 | correction of this record: the words of the build table, "in, test form" (section "Which blocks each build holds") | added: both forms of block 1 give the same build (build j equals build S byte for byte) |
> | 2026-12-04 00:31 | correction of this record: the row of build h in the table of the revert builds | the first text said "The new header stays in the tree, unused". Corrected: the header file `amx_attn_transpose.hpp` stays on disk and is not compiled into build h |
> | 2026-12-04 00:33 | this file: section "Check of the compiled builds after three questions of jhan (2026-12-03)" written, and one sentence with the task text of jhan added to the short version | the section holds the three questions verbatim with their answers, build j, the points that the checks do not cover, and the state left behind. Source of the task text: the stored record of the session of 2026-12-02 in which jhan gave the task |
