**Short version**

Agreed: this PR is a specific fix for one kernel, and it was not written as the infra. A general solution needs one rule (the speed of a CPU kernel must not depend on where its stack data lies) and five steps that enforce it: detect, locate, place, guard and re-check. The tests of this work show these steps on existing variables of the attention kernel, and they show what is missing before a declared variable can be placed with no measurement.

<details>
<summary>Words used here</summary>

- **Infra**: the shared code and tools for data placement that the comment above asks for.
- **Kernel**: the compiled attention function of one model shape: `apply_page_range` with `apply_page_tok` inlined into it. The Muse Glimmer 30B kernel has 16 query heads per key head, and the llama-3.1-8b kernel has 4.
- **AMD CPU, Intel CPU**: AMD EPYC 9654 and Intel Xeon 6962P, the CPU models of the test machines.
- **Dotter loop**: the loop of the kernel that computes the dot products with AVX instructions. The other path of the kernel uses AMX. AVX and AMX are CPU instruction sets, and only the Intel CPU has AMX.
- **`s_pages`, `dot_q`**: the two work arrays of the dotter loop. They hold the scores and the copies of the query vectors.
- **Wrapper**: the type `page_placed<T, offset>` of this PR. It gives a local variable a constant offset.
- **Offset**: the start address of a variable modulo 4,096 bytes (one memory page).
- **Fast offset**: an offset whose layer time is at most T above the fastest offset of the same scan.
- **Premium location**: a fast offset, in the word of the comment above.
- **Stack position**: the place of the stack frames of a worker thread, modulo 4,096 bytes. A setting of glibc (the C library), `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>`, moves it without a rebuild.
- **Layer time**: the time of one attention layer on the CPU, from `TRON_ATTN_STATS=1`, in microseconds (us).
- **Decode rate**: generated tokens per second per user.
- **Spread**: the slowest layer time of a scan minus the fastest.
- **T**: the limit for a spread. It is half of the nightly loss (the drop of the nightly test on 2026-11-26), as time per layer: 2.6 us for Muse Glimmer 30B with 8 users, and 5.3 us for llama-3.1-8b with 32 users.
- **Interval, paired runs**: a paired run measures both sides of a comparison one after the other. The interval is the 97.5 % interval of the paired differences.
- **Base build**: a build of the base commit of this PR.

</details>

### The general design

```
rule: the speed of a kernel must not depend on where
      its stack data lies
  |
  v
1 detect -> 2 locate -> 3 place -> 4 guard -> 5 re-check
```

| Step | What it does | State today |
|---|---|---|
| 1 Detect | Scan 16 stack positions of a finished build with the glibc setting. A kernel passes when its spread is at most T. | Scripts of the fix work, outside this repository. 22 to 37 minutes per scan [Ref2]. |
| 2 Locate | A test build reads the offset of one variable from the environment. One variable moves, and all others stay. | Two hand-written test builds [Ref2]. |
| 3 Place | Declare the variable through the wrapper. One table row per kernel holds its measured offset. | This PR: one row. |
| 4 Guard | A unit test reads the real address in the production kernel. It fails when the variable leaves its offset. | This PR: one kernel. |
| 5 Re-check | Repeat the scan of step 2 for a row after a change of its kernel, of the compiler or of the CPU model. Step 1 cannot do this: a variable at a constant slow offset passes it. | Not done. The source note of this PR says how to measure [Ref4]. |

Step 1 is the general part. It moves all stack data of all threads together. So nobody needs to know the variable in advance.

The recipe for a code change:

- A new work array starts as a plain local (an ordinary local variable).
- Step 1 runs as a regular check. The thread-local storage of the whole program sets the stack position, so a change in another part of the program can move the data of a kernel.
- Steps 2 to 4 run only for a kernel that fails step 1.

### The steps on existing variables

- **Step 1 on two existing builds.** In single runs the spread of the base build is above T for both kernels: 3.2 us for Muse Glimmer 30B (T is 2.6 us) and 56.4 us for llama-3.1-8b (T is 5.3 us). A test build with the score array at a measured offset is within T: 1.0 us and 4.5 us [Ref2].
- **Step 2 on three existing variables.** The place of `s_pages` changes the speed in both kernels: 4.60 us and 20.42 us per layer between two offsets, about 2 % of the layer time each. The place of `dot_q` does not: 0.15 us, and its interval contains 0 [Ref2].
- **Steps 3 and 4 on two existing variables.** `s_pages` of Muse Glimmer 30B has the row of this PR. `s_pages` of llama-3.1-8b had a second row in the first commit of this PR, `3a2ab20de8`. That row removed the dependence on the stack position on the AMD CPU, and it cost 0.59 % of the decode rate on the Intel CPU with AMX. So the second commit removed it [Ref1] [Ref2].

<details>
<summary>The measurements, with intervals and limits</summary>

**Step 1**: the spread over 16 stack positions on the AMD CPU [Ref2].

| Build | Muse Glimmer 30B (T is 2.6 us) | llama-3.1-8b (T is 5.3 us) |
|---|---|---|
| Base build | 3.2 us (1.4 %) | 56.4 us (6.0 %) |
| Test build with the score array at a measured offset | 1.0 us (0.5 %) | 4.5 us (0.5 %) |

- Each position has one run. So the table alone decides nothing, and the paired runs below decide.
- Paired runs at two stack positions, as change of the decode rate [Ref1] [Ref2]:
  - Base build: -1.19 % for Muse Glimmer 30B (interval -1.58 % to -0.80 %), and -3.67 % for llama-3.1-8b (-3.82 % to -3.52 %).
  - With the array placed: -0.02 % for Muse Glimmer 30B (-0.42 % to +0.38 %), and +0.13 % for llama-3.1-8b (-0.17 % to +0.42 %).
- Limit: the scan steps by 256 bytes, so it can miss the slowest position. It shows 3.2 us for Muse Glimmer 30B, and step 2 shows 4.60 us.
- Limit: it tests stack data only. Insufficient data for heap data and static data: no test of this work moved them.
- Limit: T comes from this one incident. A regular check needs a limit with a basis of its own.

**Step 2**: each variable moved alone on the AMD CPU [Ref2].

| Variable | Kernel | Result |
|---|---|---|
| `s_pages` | Muse Glimmer 30B | Offset 512 is 4.60 us per layer slower than offset 2,304 (interval 3.55 to 5.65 us). |
| `dot_q` | Muse Glimmer 30B | Offset 512 against 2,304: +0.15 us (interval -0.91 to +1.20 us). No effect. |
| `s_pages` | llama-3.1-8b | Offset 3,712 is 20.42 us per layer slower than offset 2,944 (interval 15.84 to 25.00 us). |

- Two buffers of the AMX path were moved on the Intel CPU. All four intervals of their comparisons contain 0 [Ref2].

**Steps 3 and 4**: the code of this PR.

```cpp
// A table row, and the declaration in the kernel.
{.kv_mul = 16, .head_size = 128, .offset = 2304},  // Muse Glimmer 30B
page_placed<tensor<operation_kv_mul, page::page_size>, array_offset> s_placed;
```

- The PR also wraps `dot_q`, which shows no effect. The tested build had both arrays wrapped, and the PR keeps the tested form.
- The llama-3.1-8b row (offset 3,008), AMD CPU: the build with that row no longer depends on the stack position (the +0.13 % above). At the default stack position its decode rate is 3.91 % above the base build (interval +3.60 % to +4.23 %) [Ref2].
- The same row, Intel CPU with AMX: the decode rate is 0.59 % below the base build (interval -0.97 % to -0.21 %, 8 paired runs) [Ref1].

</details>

### What is missing before "declare it and it is placed"

1. **No rule gives the offset.** A premium location is valid for one loop: offset 2,304 of this PR is one of the slowest offsets of llama-3.1-8b [Ref2]. The cause inside the CPU is not known [Ref3]. So every row needs scans on both CPU models.
2. **The wrapper has a cost in the second kernel.** It aligns the whole stack frame of the kernel to 4,096 bytes, and the Intel loss above was measured with this form. A test form without the aligned frame showed no loss on the Intel CPU. With that form, the llama-3.1-8b kernel depended on the stack position again on the AMD CPU [Ref2].

<details>
<summary>The numbers behind these two points</summary>

- Muse Glimmer 30B is fast at the offsets 768 to 3,840 bytes, and llama-3.1-8b at 2,816 to 3,200 bytes [Ref4].
- At offset 2,304, llama-3.1-8b takes 986 us per layer, against 942 us at its fastest offset (single runs) [Ref2].
- The offset is a compile-time constant. So one offset applies on every CPU model that runs the binary, and it must be fast on each.
- The test form without the aligned frame, Intel CPU with AMX: -0.16 % decode rate against the base build (interval -0.42 % to +0.10 %) [Ref2].
- The same form, AMD CPU, llama-3.1-8b: +5.73 us per layer between two stack positions (interval +1.74 to +9.72 us, 4 paired runs) [Ref2].
- Hypothesis: other stack data of that kernel has an effect too. A scan that moves the frame of the kernel with `s_pages` fixed would test it. Step 2 cannot move data that has no name.

</details>

So the infra can make a place declared and tested today. It cannot choose the place by itself yet.

### Proposed work

- **A. Find the cause.** The first comment asked for it, and the plan exists [Ref3]. The result can replace the table by a rule, or replace the placement by a change of the loop.
- **B. Detect.** Run step 1 as a regular check for Muse Glimmer 30B and llama-3.1-8b, under the load of the nightly test. It needs no source change.
- **C. Place the second kernel.** Find a form that passes for llama-3.1-8b on both CPU models. Candidates, not built: the array in the scratch memory of the worker (`attn_accum`), or separate stack frames for the AMX path and the dotter loop.
- **D. Move the infra into shared code**, after C: the wrapper in `h/common/`, step 2 as a build mode of the wrapper, and the five steps as its source note.
- **The target after D:** a developer declares a work array through the wrapper, and a tool runs steps 1 and 2 on both CPU models and writes the row.

**Decision for the reviewer:** does this PR wait for A to C, or does it continue as the fix of one kernel?

Recommendation: continue this PR, and start A and B in parallel.

- This differs from the preference in the comment.
- While the PR waits, the nightly decode rate of Muse Glimmer 30B stays 1.6 % to 1.9 % lower on the AMD CPU [Ref1].
- The measured offset and the test stay valid for the general form.
- Whether the general form keeps this wrapper is not known before C.

### References

- [Ref1] The description of this PR, sections "Short version", "Performance" and "Open items".
- [Ref2] The test record of the fix work, 2026-11-28 to 2026-11-30: `intel-AMX/exec/amd-fix-20261128/README.md`, rows S3a, S3b, S3c, "S5 item 1", "S5 item 3", S7 and the rows of build I. It is a local file of the PR author, in no repository. The numbers above are recomputed from its result files.
- [Ref3] The earlier comment on the cause: https://github.com/positron-ai/tron/pull/5666#issuecomment-7287267187
- [Ref4] `Note [Placement of the attention work arrays]` in `h/tron/models/self_attention.hpp` of this PR.
