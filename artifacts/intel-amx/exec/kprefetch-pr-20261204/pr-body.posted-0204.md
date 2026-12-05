## Short version

On hosts with the AMD EPYC 9654 CPU, the software attention loop of tron is slow when one stack array of the attention kernel starts at certain bytes of its 4 KiB memory page, and #5022 moved the array of Muse Glimmer 30B to such a byte (nightly decode rate -1.8 %). This PR adds a software prefetch request for the K rows to the loop: on the AMD host of the nightly tests it raises the decode rate of Muse Glimmer 30B at such a byte by 1.60 % (the byte costs the base build 1.92 %), with no measured cost at a fast byte. For llama-3.1-8b it lowers the layer time by 3.3 % at the slowest byte of the test, and at a fast byte it raises the layer time by 0.5 %.

## Background

- Since #5022 merged, the nightly test on the AMD host measures 78.28 tokens per second per user for Muse Glimmer 30B with 8 users (mean of 9 nights), against 79.72 before (mean of 6 nights).
- #5022 changed no code that the AMD host runs in this loop. It changed two sizes that move the stack frames of the attention workers: the score array `s_pages` of the Muse Glimmer kernel, which lies on the stack of a worker thread, moved from byte 2,048 of its memory page to byte 512.
- On the AMD CPU the dot-product loop of the Muse Glimmer kernel is slow when `s_pages` starts at byte 0 to 640 of its page, and fast at byte 768 to 3,584. At the slow place the reads of the K rows miss the first-level cache about four times as often (6.5 % against 1.7 % of the sampled reads). The cause is not known.
- The place of `s_pages` changes with the size of the thread-local data and with every stack frame above the kernel. The request acts in the loop itself, so it does not depend on one stack layout.

## Words used here

| Term | Meaning |
|---|---|
| K row | The key vector of one stored token of one KV head: 128 bf16 values (16-bit floating point), 256 bytes, 4 cache lines. A KV page holds 64 K rows per head. |
| Place | The byte inside its 4,096-byte memory page at which the score array `s_pages` starts. The tests choose it with the C library setting `glibc.rtld.optional_static_tls`, which moves the stacks of all threads without a change of the build. The tests name two places of the Muse Glimmer kernel: the slow place (byte 512, the place in the nightly package) and the fast place (byte 2,304). They name three places of the llama-3.1-8b kernel: the slow place (byte 1,280), the fast place (byte 3,072) and the place of the nightly package (byte 704, derived from the size of the thread-local data of the package). |
| Layer time | The mean time of one software-attention layer in microseconds (us), from tron's attention timers (`TRON_ATTN_STATS=1`). |
| Decode rate | Generated tokens per second per user, measured as the nightly test measures it. |
| Base build, fix build | rinzler (the production server of tron) built from the base commit, and from the base commit plus this change. |
| Block pass | One pass that runs every kind of run once, in random order. A comparison pairs runs of the same block pass. |
| Nightly package | The tron package with all models that the nightly test installs and measures. |

## How to review this PR

**Can the request read outside the K rows, or fault?**

- `h/tron/models/self_attention.hpp`, the new lines behind `const auto k = keys[i];` in `apply_page_tok`: check that only `__builtin_prefetch` uses the address `ahead`.
- `h/tron/models/kv_cache.hpp`, `kv_block`: the V plane follows the K plane and has the same size.
- The address is an integer sum, so no pointer arithmetic leaves the K array. For the last 8 rows of a page it lies on the first rows of the V plane, inside the same `kv_block`.
- A prefetch instruction changes no register and no memory, and it raises no exception (Intel Optimization Reference Manual 248966-051, section 9.3.3, and AMD64 Architecture Programmer's Manual, publication 24592, section 3.9.6.1).
- Verification: the unit tests and the instruction listing [Verification]. The token-identity run is an open item [Open items].

**Does the request cost time where the loop is fast already?**

- `h/tron/models/self_attention.hpp`, the same lines: the request adds 4 instructions per K row and no branch.
- The cost differs by kernel: none measured for Muse Glimmer 30B, and 4.56 us per layer (0.5 %) for llama-3.1-8b.
- Verification: comparison 4 of both performance tables [Verification]. The cost for llama-3.1-8b is an open item [Open items].

## Verification

Every result of this section belongs to the commit `dc44a3823f` and its base `cef015a563`, unless a paragraph names another commit. The head adds only the changelog fragment. The runs took place on 2026-12-04 and 2026-12-05 on the AMD host of the nightly tests (AMD EPYC 9654). The CPUs of the host were 0.00 to 0.09 % busy before and after each run. Build settings: clang 19.1.7, `cmake --preset native -DBUILD_INGEST_MODELS=ON -DTRON_AMX_DISPATCH=ON`, RelWithDebInfo, 2 models (Muse Glimmer 30B and llama-3.1-8b), Ubuntu 22.04. The measured fix build holds an earlier wording of this change (another constant name and comment text). The sections `.text`, `.rodata` and `.data` of its rinzler equal those of a build of the head byte for byte.

### Builds and tests

| Configuration | Built | Result |
|---|---|---|
| Head text, default environment | rinzler, runtron (the command-line tool of tron), 3 test programs | `t_llama_unit`: 265,808 assertions in 83 test cases pass. `t_amx_dispatch_dtype`: 30,747 assertions in 1 test case pass. `t_amx_numerics`: 3 of 5 test cases pass, and 2 skip because the build host has no AMX (Intel's matrix instruction set). |
| Head text, `TRON_AMX_DISABLE=1` (every key token takes the changed loop) | same programs | `t_llama_unit`: 265,808 assertions in 83 test cases pass. |

- Both rows leave out one test case of `t_llama_unit` ("attn-stats FUSE leaves ..."). It needs a FUSE mount, and the build container has none.
- No unit test can observe a prefetch request. The tests show that the loop still computes the same values.
- `git diff --check` is clean. The format check is left to the CI Lint job, because the build host has no clang-format.
- The kernels of both models hold exactly 4 `prefetcht0` instructions, at 0x800 to 0x8c0 bytes behind the current K row. The dot-product instructions of the fix build equal those of the base build.
- The build with all models is left to CI, and the nightly test on the AMD host is the system test of this change.

### Token identity

No token-identity run exists for this change. The performance runs record no generated tokens. The pairs that must be identical: the fix build against the base build, and each build against its own repeat (one user, temperature 0, both models, AMX on and `TRON_AMX_DISABLE=1`).

### Performance

Cells of the nightly test: Muse Glimmer 30B with 8 users at prompt 1024 on 2 engines of 4 cards, and llama-3.1-8b with 32 users at prompt 4096 on 4 engines of 2 cards. An engine is one rinzler process with its FPGA cards. Rule, fixed before the first run:

- The interval of a comparison is the 97.5 % interval of its paired differences: mean ± 2.09 sd for 4 block passes, and mean ± 1.00 sd for 8 (sd: standard deviation).
- The limit is half of the nightly loss: 2.6 us of layer time and 0.85 % of decode rate for Muse Glimmer 30B, and 5.3 us of layer time for llama-3.1-8b. The verdict is "differs" when the whole interval lies outside the limit, "same" when it lies inside, and "open" otherwise. An open comparison gets 4 more block passes, once.

Muse Glimmer 30B, 4 block passes where the table names no other number:

| No. | Comparison (A against B) | Layer time, A - B (97.5 % interval) | Verdict | Decode rate, A - B (97.5 % interval) | Verdict |
|---|---|---|---|---|---|
| 1 | Base build: slow place against fast place | +5.12 us (+3.60 to +6.65) | differs | -1.92 % (-2.51 to -1.32) | differs |
| 2 | Fix build: slow place against fast place | +1.35 us (+0.79 to +1.91), 8 block passes | same | -0.36 % (-1.50 to +0.77) | open |
| 3 | Slow place: fix build against base build, 2 copies each | -4.01 us (-4.72 to -3.30) | differs | +1.60 % (+1.40 to +1.79) | differs |
| 4 | Fast place: fix build against base build | +0.04 us (-1.66 to +1.73) | same | -0.08 % (-0.66 to +0.50) | same |

What the table says:

- The slow place costs the base build 5.12 us per layer and 1.92 % of decode rate (comparison 1). The nightly packages show the same step on this host: 220.43 us before #5022 and 225.81 us with it.
- At the slow place the fix build needs 4.01 us less per layer, and its decode rate is 1.60 % higher (comparison 3). That is about three quarters of the cost of the place in layer time, and about four fifths in decode rate. Mechanism: the request brings a K row into the first-level cache before the loop reads it.
- At the slow place 1.35 us per layer of the cost remain (comparison 2). The interval lies inside the limit, and it does not contain zero.

llama-3.1-8b, layer time, 4 block passes where the table names no other number:

| No. | Comparison (A against B) | Layer time, A - B (97.5 % interval) | Verdict |
|---|---|---|---|
| 1 | Base build: slow place against fast place | +50.26 us (+48.74 to +51.78) | differs |
| 2 | Fix build: slow place against fast place | +13.12 us (+11.12 to +15.13) | differs |
| 3 | Slow place: fix build against base build | -32.32 us (-36.11 to -28.52) | differs |
| 4 | Fast place: fix build against base build | +4.56 us (+3.35 to +5.78), 8 block passes | open |
| 7 | Place of the nightly package: fix build against base build | -5.89 us (-8.02 to -3.75) | open |

What the table says:

- The places cost the base build more in this kernel: 50.26 us per layer at the slow place (comparison 1), and 16.53 us (+13.75 to +19.32) at the place of the nightly package.
- The fix build needs 32.32 us less at the slow place and 5.89 us less at the place of the nightly package (comparisons 3 and 7). Comparison 7 stays open: its 4 further block passes are not run.
- With the request, 13.12 us of the cost of the slow place remain, more than the limit (comparison 2).
- At the fast place the fix build is 4.56 us per layer slower (comparison 4). The interval contains the limit, and it does not contain zero. Hypothesis: the 4 added instructions per K row are a larger share of this loop, because the kernel does a quarter of the work per K row (4 query heads per KV head, against 16). An instruction count per layer tests it.

Intel host (Intel Xeon 6962P), 2026-12-03 and 2026-12-04, Muse Glimmer 30B on one engine of 4 cards, 4 cases (4 and 16 users, AMX on and `TRON_AMX_DISABLE=1`), 8 pairs of runs per case. The builds come from an earlier base (`da12ea94c2`, and that commit plus this request), and their attention kernels equal the kernels above instruction by instruction.

- No loss of layer time in any case (-1.52 % to 0.00 %), and no loss of decode rate in 3 cases (-0.01 % to +1.04 %).
- The decode rate of the case with 16 users and AMX on is open: -0.51 % (-1.27 to +0.24), against a limit of -0.85 %.

## Open items

**Cost for llama-3.1-8b at a fast place.** Reviewers decide whether the request stays in the kernels of both models, or only in the kernel of Muse Glimmer 30B [Verification, table of llama-3.1-8b]. The second form has no build and no test.

**Form of the request.** Exploring runs with no rule and no verdict (Muse Glimmer 30B, slow place, 4 block passes) do not distinguish the distances 4, 8 and 16 rows: they leave +0.82, +1.55 (this PR) and +1.16 us of the 5.15 us per layer that the place costs. A form that also requests the V data of the page leaves +0.13 us. It was the best of four forms, so these runs likely show it too fast, and it has no test by the rule. Reviewers decide whether that form goes into this PR after its test, or into a later PR.

**Pending measurements.**

- Token identity [Verification].
- Decode rate of llama-3.1-8b: 4 block passes of runs without timers.
- Decode-rate side of comparison 2 of Muse Glimmer 30B: 4 more block passes of runs without timers.

**Relation to draft PR #5666.** #5666 gives the two work arrays of the Muse Glimmer kernel a constant fast place, which removes the cost of the slow place for that one kernel. Reviewers decide whether #5666 stays open.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
