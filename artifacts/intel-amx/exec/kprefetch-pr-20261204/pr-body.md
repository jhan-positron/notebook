## Short version

On hosts with the AMD EPYC 9654 CPU, the software attention loop of tron is slow when one stack array of the attention kernel starts at certain bytes of its 4 KiB memory page, and #5022 moved the array of Muse Glimmer 30B to such a byte (nightly decode rate -1.8 %). This PR adds a software prefetch request for the K rows to the loop: on the AMD host of the nightly tests it raises the decode rate of Muse Glimmer 30B at such a byte by 1.60 % (the byte costs the base build 1.92 %), with no measured cost at a fast byte. For llama-3.1-8b it lowers the layer time by 3.3 % at the slowest byte of the test and raises it by 0.5 % at a fast byte, and on an Intel host (Intel Xeon 6962P) neither model loses decode rate.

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
- Verification: the token-identity runs, the unit tests and the instruction listing [Verification].

**Does the request cost time where the loop is fast already?**

- `h/tron/models/self_attention.hpp`, the same lines: the request adds 4 instructions per K row and no branch.
- The cost differs by kernel: none measured for Muse Glimmer 30B, and 4.56 us per layer (0.5 %) for llama-3.1-8b.
- Verification: comparison 4 of both performance tables and the table of the Intel host [Verification]. The cost for llama-3.1-8b is an open item [Open items].

## Verification

Every result of this section belongs to the commit `dc44a3823f` and its base `cef015a563`, unless a paragraph names another commit. The head adds only the changelog fragment. Unless a paragraph names the Intel host, the runs took place on 2026-12-04 and 2026-12-05 on the AMD host of the nightly tests. The CPUs of the host were 0.00 to 0.09 % busy before and after each run. Build settings: clang 19.1.7, `cmake --preset native -DBUILD_INGEST_MODELS=ON -DTRON_AMX_DISPATCH=ON`, RelWithDebInfo, 2 models (Muse Glimmer 30B and llama-3.1-8b), Ubuntu 22.04. The measured fix build holds an earlier wording of this change (another constant name and comment text). The sections `.text`, `.rodata` and `.data` of its rinzler and of its runtron (the command-line tool of tron) equal those of a build of the head byte for byte.

### Builds and tests

| Configuration | Built | Result |
|---|---|---|
| Head text, default environment | rinzler, runtron, 3 test programs | `t_llama_unit`: 265,808 assertions in 83 test cases pass. `t_amx_dispatch_dtype`: 30,747 assertions in 1 test case pass. `t_amx_numerics`: 3 of 5 test cases pass, and 2 skip because the build host has no AMX (Intel's matrix instruction set). |
| Head text, `TRON_AMX_DISABLE=1` (every key token takes the changed loop) | same programs | `t_llama_unit`: 265,808 assertions in 83 test cases pass. |

- Both rows leave out one test case of `t_llama_unit` ("attn-stats FUSE leaves ..."). It needs a FUSE mount, and the build container has none.
- On the Intel host the runs of both rows pass, with 5 of 5 test cases of `t_amx_numerics`.
- No unit test can observe a prefetch request. The tests show that the loop still computes the same values.
- `git diff --check` is clean, and the CI Lint job (clang-format) passes at the head.
- The kernels of both models hold exactly 4 `prefetcht0` instructions, at 0x800 to 0x8c0 bytes behind the current K row. The dot-product instructions of the fix build equal those of the base build.
- The build with all models is left to CI, and the nightly test on the AMD host is the system test of this change.

### Token identity

One user, temperature 0, `--pay-for-determinism`, seed 1, prompt 1024, 256 generated tokens, with runtron on the Intel host. Both pairs must be identical.

| Model | AMX | Base build, repeat | Fix build against base build |
|---|---|---|---|
| Muse Glimmer 30B | on | identical, 256 of 256 tokens | identical, 256 of 256 tokens |
| Muse Glimmer 30B | `TRON_AMX_DISABLE=1` | identical, 256 of 256 tokens | identical, 256 of 256 tokens |
| llama-3.1-8b | on | identical, 256 of 256 tokens | identical, 256 of 256 tokens |
| llama-3.1-8b | `TRON_AMX_DISABLE=1` | identical, 256 of 256 tokens | identical, 256 of 256 tokens |

### Performance

Cells of the nightly test: Muse Glimmer 30B with 8 users at prompt 1024 on 2 engines of 4 cards, and llama-3.1-8b with 32 users at prompt 4096 on 4 engines of 2 cards. An engine is one rinzler process with its FPGA cards. Rule, fixed before the first run:

- The interval of a comparison is the 97.5 % interval of its paired differences: mean ± 2.09 standard deviations for 4 block passes, and ± 1.00 for 8.
- The limit is half of the nightly loss: 2.6 us of layer time and 0.85 % of decode rate for Muse Glimmer 30B, and 5.3 us of layer time for llama-3.1-8b. The verdict is "differs" when the whole interval lies outside the limit, "same" when it lies inside, and "open" otherwise. A comparison has 4 block passes, and an open one gets 4 more, once.

Muse Glimmer 30B:

| No. | Comparison (A against B) | Layer time, A - B (97.5 % interval) | Verdict | Decode rate, A - B (97.5 % interval) | Verdict |
|---|---|---|---|---|---|
| 1 | Base build: slow place against fast place | +5.12 us (+3.60 to +6.65) | differs | -1.92 % (-2.51 to -1.32) | differs |
| 2 | Fix build: slow place against fast place | +1.35 us (+0.79 to +1.91), 8 block passes | same | -0.36 % (-1.50 to +0.77) | open |
| 3 | Slow place: fix build against base build, 2 copies each | -4.01 us (-4.72 to -3.30) | differs | +1.60 % (+1.40 to +1.79) | differs |
| 4 | Fast place: fix build against base build | +0.04 us (-1.66 to +1.73) | same | -0.08 % (-0.66 to +0.50) | same |

What the table says:

- Comparison 1 is the cost of the slow place. The nightly packages show the same step on this host: 220.43 us before #5022 and 225.81 us with it.
- The request removes about three quarters of that cost in layer time, and about four fifths in decode rate (comparison 3). Mechanism: the request brings a K row into the first-level cache before the loop reads it.
- 1.35 us per layer of the cost remain (comparison 2). The interval lies inside the limit, and it does not contain zero.

llama-3.1-8b, layer time:

| No. | Comparison (A against B) | Layer time, A - B (97.5 % interval) | Verdict |
|---|---|---|---|
| 1 | Base build: slow place against fast place | +50.26 us (+48.74 to +51.78) | differs |
| 2 | Fix build: slow place against fast place | +13.12 us (+11.12 to +15.13) | differs |
| 3 | Slow place: fix build against base build | -32.32 us (-36.11 to -28.52) | differs |
| 4 | Fast place: fix build against base build | +4.56 us (+3.35 to +5.78), 8 block passes | open |
| 7 | Place of the nightly package: fix build against base build | -5.89 us (-8.02 to -3.75) | open |

What the table says:

- The request removes about two thirds of the cost of the slow place (comparisons 1 and 3). 13.12 us per layer remain, more than the limit (comparison 2).
- Comparison 7 stays open: its 4 further block passes are not run.
- At the fast place the fix build is 4.56 us per layer slower (comparison 4). The interval contains the limit, and it does not contain zero.

Intel host, 2026-12-05: runtron with 4 cards, users and prompt lengths as above, llama-3.1-8b with CPU attention (`USE_HW_ATTN=0`), and 4 passes that each run both builds once in random order. The CPUs of the test were 0.0 to 0.1 % busy before each run, and another account kept the other CPU socket 42.4 to 42.6 % busy.

| Model | Decode rate, fix build - base build (97.5 % interval), AMX on | With `TRON_AMX_DISABLE=1` | Limit |
|---|---|---|---|
| Muse Glimmer 30B | +0.17 % (-0.39 to +0.73) | +0.64 % (-0.00 to +1.29) | -0.85 % |
| llama-3.1-8b | +0.43 % (+0.12 to +0.73) | +13.86 % (+13.60 to +14.12) | -0.55 % |

What the table says:

- Every interval lies above its limit (half of the nightly loss), so no case loses decode rate of the nightly size.
- With `TRON_AMX_DISABLE=1`, llama-3.1-8b decodes 13.9 % faster with the request: 15.51 against 13.62 tokens per second per user.
- Earlier builds with instruction-equal attention kernels (base `da12ea94c2`, Muse Glimmer 30B, 4 and 16 users) leave one of 4 decode-rate cases open: 16 users with AMX on, -0.51 % (-1.27 to +0.24).

## Open items

**Cost for llama-3.1-8b at a fast place.** Reviewers decide whether the request stays in the kernels of both models, or only in the kernel of Muse Glimmer 30B [Verification, table of llama-3.1-8b]. The second form has no build and no test.

**Form of the request.** Exploring runs without a rule do not distinguish the distances 4, 8 and 16 rows. A form that also requests the V data of the page leaves +0.13 us of the place cost per layer, against +1.55 us for this PR. It was the best of four forms, so these runs likely show it too fast. Reviewers decide whether it goes into this PR after a test by the rule, or into a later PR.

**Pending measurements.**

- Decode rate on the AMD host, runs without timers: llama-3.1-8b (4 block passes), and comparison 2 of Muse Glimmer 30B (4 more block passes).

**Relation to draft PR #5666.** #5666 gives the two work arrays of the Muse Glimmer kernel a constant fast place, which removes the cost of the slow place for that one kernel. Reviewers decide whether #5666 stays open.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
