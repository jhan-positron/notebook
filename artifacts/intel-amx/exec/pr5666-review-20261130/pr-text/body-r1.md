## Short version

On the AMD EPYC 9654, the decode rate of Muse Glimmer 30B depends on where one work array of the CPU attention kernel starts inside a 4096-byte memory page, and a size change elsewhere in the program moves that array. For this reason the nightly decode rate of Muse Glimmer 30B is 1.6 % to 1.9 % lower since 2026-11-26. This PR gives the two work arrays of that model shape a constant offset, so the rate no longer follows the stack position.

## Background

- The dotter loop of `apply_page_tok` keeps two work arrays on the stack: `s_pages` and `dot_q`. Note [Placement of the attention work arrays] in `h/tron/models/self_attention.hpp` gives the measured loop times per offset.
- A plain local has no constant offset. Since PR #5022 the thread-local storage of the program is 2,048 bytes larger, and the frame of the Muse Glimmer kernel is 4,416 bytes larger. With these sizes `s_pages` starts at offset 512. There the CPU attention of one model layer takes 4.7 us (microseconds) longer than at offset 2304.
- The AMD CPU never runs the AMX branch that PR #5022 adds to this kernel. The instructions of its dot-product loop are the same with and without that PR. Only the place of the data differs. The mechanism inside the CPU is not identified [Open items].
- The placement covers the kernel of Muse Glimmer 30B only: bf16 queries, head size 128 and kv_mul 16 [Open items].

## Words used here

| Term | Meaning |
|---|---|
| kernel | The compiled function `apply_page_tok` of one model shape. It computes attention on the CPU for one KV page (a 64-token block of stored keys and values). |
| `s_pages`, `dot_q` | The two work arrays of the dotter loop: the scores of one KV page, and one dotter (a copy of a query vector with its dot-product code) per query head. |
| offset | The distance from the last 4096-byte memory page boundary to the first byte of an array. |
| kv_mul | The number of query heads per key-value head: 16 for Muse Glimmer 30B, 4 for llama-3.1-8b. |
| head size | The number of elements of one query vector or key vector: 128 for both models. |
| bf16 | A 16-bit floating-point number format. Both models store queries and keys in it. |
| build M, build S | rinzler (the production server) and runtron (the command-line tool) built from the base commit and from commit `986cdca562` [Verification]. |
| AMX on, AMX off | A run on the Intel CPU with the AMX attention path (AMX is the matrix instruction set of Intel CPUs), and a run with `TRON_AMX_DISABLE=1`. |

## How to review this PR

**Does the placement add work on the per-page path, in the dotter loop or on the AMX path?**
- Read `page_placed` in `h/tron/models/self_attention.hpp`: the type is aligned to a memory page and holds `offset` unused bytes in front of `value`. No constructor writes those bytes. The second constructor builds `value` in place from a callable.
- Read the two declarations in `apply_page_tok`: `s_pages` and `dot_q` are references to the `value` members.
- The compiler aligns the frame of the kernel to a memory page and reaches both arrays with a constant from the stack pointer.
- Read `apply_dense_amx_page` and its call in `apply_page_tok`: the AMX branch is inlined into the kernel, so its buffers lie in the frame that is now aligned to a memory page.
- Verification: the listings of builds M and S and the sampled data addresses [Builds and tests], and build M against build S on the Intel CPU with AMX on [Performance].

**Which kernels get the placement, and is every other kernel unchanged?**
- Read `MEASURED_BF16_WORK_ARRAY_OFFSETS` and `work_array_offset`: one entry, for kv_mul 16 and head size 128, and offset 0 for every element type but bf16. So every other kernel gets offset 0.
- Read the specialization `page_placed<T, 0>`: it holds `value` alone, with no alignment of its own.
- Verification: the llama-3.1-8b kernel (kv_mul 4) of build S equals the kernel of build M instruction for instruction [Builds and tests].

**Does a test fail when the kernel loses the placement, and does the probe stay out of every other build?**
- Read `attn_work_array_probe` and its call in `apply_page_tok`: both sit under the macro `TRON_ATTN_WORK_ARRAY_PROBE`, which only the registration of `t_amx_dispatch_dtype` sets (`t/CMakeLists.txt`).
- Read the last case of `t/t_amx_dispatch_dtype.cpp`: it runs the production kernel of Muse Glimmer's shape at 4 stack depths and checks the offset of both arrays.
- Verification: the mutation check, and the kernels of the head against build S [Builds and tests].

## Verification

The performance results and the token results are of 2026-11-29. Base `d78690dbf6` gives build M, and commit `986cdca562` gives build S. The head `31d665ab90` changes the key of the placement and the test after that commit. In a build of the head, both kernels equal those of build S instruction for instruction [Builds and tests]. So the results of build S hold for the head. The tests and the mutation check ran at the head on 2026-11-30. All builds use clang 19.1.7, the preset `native`, `TRON_AMX_DISPATCH=ON`, build type RelWithDebInfo, and a model registry with Muse Glimmer 30B and llama-3.1-8b.

- AMD results: andoria-11 (AMD EPYC 9654, 8 FPGA cards), rinzler under the load of the nightly test. "Nightly 11-25" and "nightly 11-26" are the rinzler binaries of the nightly packages of 2026-11-25 and 2026-11-26.
- Intel results: delphi-3b35 (Intel Xeon 6962P, 4 FPGA cards), runtron.
- Cell G: Muse Glimmer 30B, 8 users, prompt 1024. Cell L: llama-3.1-8b, 32 users, prompt 4096. Cell C, the control: llama-3.1-8b, 8 users, prompt 1024.
- Stack position: the glibc setting `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>` (512 by default) moves the stack data of every thread. "Fast" and "slow" are the settings at which build M is fastest and slowest in a scan of 16 settings: 3328 and 4352 in cell G, 3840 and the default in cells L and C.

### Builds and tests

| Configuration | `t_llama_unit` | `t_amx_numerics` |
|---|---|---|
| AMD build host (no AMX) | 265,725 assertions in 82 cases pass | 6,671 assertions: 3 cases pass, 2 skip (the CPU has no AMX) |
| Intel CPU, AMX on | 265,801 assertions in 85 cases pass | 21,521 assertions in 5 cases pass |
| Intel CPU, AMX off | 265,801 assertions in 85 cases pass | 6,671 assertions: 3 cases pass, 2 skip (they need AMX) |

- `t_amx_dispatch_dtype` passes in all three configurations: 47,477 assertions in 2 cases. One case is new: "the dotter work arrays of the Muse Glimmer kernel keep their offset inside a memory page".
- On the AMD build host the 3 cases "attn-stats FUSE leaves ..." of `t_llama_unit` do not run, at the base too: the build container lacks a FUSE device.
- Format (clang-format 19.1.7) and whitespace are clean. The change adds no prohibited header.
- Mutation check: one planted defect of the header per run, compiled into the test. With `s_pages` or `dot_q` as a plain local, the 4 checks of that array fail. With both plain, or with a wrapper that lacks its alignment or its unused bytes, all 8 fail. Without the table entry the case does not compile. Without the macro it fails at its first check.
- Kernels of the head against build S: equal in 2,314 of 2,314 instructions (Muse Glimmer) and in 2,258 of 2,258 (llama-3.1-8b).
- Listing of the Muse Glimmer kernel, build S against build M: the frame is aligned to 4096 bytes, and both arrays lie at offset 2304. Both builds have a dot-product block of 23 instructions with equal operations, 96 stores of a whole 64-byte vector, and 25 stack accesses in the loop per key token.
- Listing of the llama-3.1-8b kernel: 2,258 of 2,258 instructions are equal in builds M and S.
- Sampled data addresses under load (cell G, build S, 133 worker threads, three stack positions): for both arrays the lowest sampled address lies at offset 2304 or at most 192 bytes behind it.

### Token identity

Every pair must be identical. One user, temperature 0, 256 generated tokens.

| Cell | Result, build M against build S |
|---|---|
| Muse Glimmer 30B, prompt 1024, Intel CPU, AMX on | identical, 256 of 256 tokens |
| Muse Glimmer 30B, prompt 1024, Intel CPU, AMX off | identical, 256 of 256 tokens |
| llama-3.1-8b, prompt 4096, CPU attention, Intel CPU, AMX on | identical, 256 of 256 tokens |
| llama-3.1-8b, prompt 4096, CPU attention, Intel CPU, AMX off | identical, 256 of 256 tokens |
| Muse Glimmer 30B, prompt 1024, AMD CPU | identical, 256 of 256 tokens |
| llama-3.1-8b, prompt 4096, AMD CPU | identical, 256 of 256 tokens |

### Performance

The decision rule: a pass runs every build at every stack position once, in random order. A comparison has 4 passes, or 8 when it is open after 4. The verdict compares the 97.5 % interval of the paired differences with half of the nightly loss: 0.85 % in cell G and 0.55 % in cells L and C. "Loss": the whole interval is below the negative limit. "No loss": the whole interval is above it. "Stable": the whole interval is inside both limits. "Open": every other case.

AMD CPU, cell G, decode rate, 8 passes:

| Comparison | Decode rate | 97.5 % interval, in % | Verdict |
|---|---|---|---|
| nightly 11-25 to nightly 11-26 | -1.80 % | -2.03 to -1.57 | loss |
| M: fast to slow | -1.19 % | -1.58 to -0.80 | open |
| M to S, both slow | +1.27 % | +0.92 to +1.63 | interval above 0 |
| nightly 11-25 to S, S default | +0.09 % | -0.25 to +0.43 | no loss |
| S: default to slow | -0.02 % | -0.42 to +0.38 | stable |
| M to S, both default | +0.16 % | -0.30 to +0.63 | no loss |

What the table says:

- The two nightly builds reproduce the nightly loss.
- Build M loses 1.19 % from its fast to its slow stack position. The interval is below 0, and its upper end is 0.05 percentage points above the limit, so the verdict stays open.
- At the slow stack position build S is 1.27 % faster than build M.
- The rate of build S does not follow the stack position: from the default to the slow position it is stable, and the interval contains 0.
- At the default stack position build S shows no loss against nightly 11-25 and against build M. Both intervals contain 0.

AMD CPU, cells L and C, decode rate, build M to build S, 4 passes at the default and at the fast stack position: -0.11 % to +0.09 %. Every 97.5 % interval contains 0. The verdicts are "no loss" in cell L and "stable" in cell C. The llama-3.1-8b kernel is unchanged.

Time to first token on the AMD CPU, build M to build S: -0.13 % (-0.39 % to +0.14 %) in cell G, -0.14 % (-0.30 % to +0.01 %) in cell L and -0.19 % (-0.30 % to -0.08 %) in cell C.

Intel CPU, AMX on, decode rate, build M to build S, 4 passes:

| Cell | Decode rate | 97.5 % interval, in % | Verdict |
|---|---|---|---|
| G | -0.16 % | -0.54 to +0.22 | no loss |
| L, with CPU attention | -0.11 % | -0.48 to +0.27 | no loss |

What the table says:

- Neither model shows a loss, and both intervals contain 0. So the page-aligned frame of the Muse Glimmer kernel costs nothing measurable on the AMX path.
- The time to first token changes by -0.19 % (-0.62 % to +0.23 %) and by -0.36 % (-1.59 % to +0.87 %).

## Open items

**llama-3.1-8b keeps its nightly loss on the AMD CPU.** Its kernel is unchanged, so its rate still follows the stack position: in cell L build S changes by +4.03 % (+3.79 % to +4.27 %) from the default to the fast stack position. A placement of its kernel at offset 3008 removes the loss, and it changes the decode rate on the Intel CPU with AMX on by -0.59 % (-0.97 % to -0.21 %, 8 passes, "open"). A placement that removes the AMD loss without that Intel loss, measured as in [Performance] on both CPUs, settles it. Reviewers decide whether this PR merges without the llama-3.1-8b part.

**The CI build and test jobs have not run at this head.** The GCP Nix workflow skips `Build Tron`, `Test host` and `Test FPGA` for a draft without the label `Run CI`. The CMake workflow (`cmake-single-platform.yml`) is the only CI pipeline that builds the AMX code, and it has not run either. Both run before the merge.

**The mechanism inside the CPU is not identified.** An investigation is planned. Reviewers decide whether the PR waits for it.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
