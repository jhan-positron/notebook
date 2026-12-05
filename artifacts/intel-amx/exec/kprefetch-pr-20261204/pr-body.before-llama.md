## Short version

On hosts with the AMD EPYC 9654 CPU, the software attention loop of tron is slow when one stack array of the attention kernel starts at certain bytes of its 4 KiB memory page. A code change that did not touch this loop moved the array of Muse Glimmer 30B to such a byte, and the nightly decode rate on the AMD host fell by 1.8 %. This PR adds a software prefetch request for the K rows to the loop: on the AMD host of the nightly tests it raises the decode rate at such a byte by 1.60 % (the byte costs the base build 1.92 %), with no measured cost at a fast byte.

## Background

- Since #5022 merged, the nightly test on the AMD host measures 78.28 tokens per second per user for Muse Glimmer 30B with 8 users (mean of 9 nights). Before, it measured 79.72 (mean of 6 nights).
- #5022 changed no code that the AMD host runs in this loop. It changed two sizes that move the stack frames of the attention workers. The score array `s_pages` of the Muse Glimmer kernel started at byte 2,048 of its memory page before #5022, and it starts at byte 512 since.
- On the AMD CPU the dot-product loop is slow when `s_pages` starts at byte 0 to 640 of its page, and fast at byte 768 to 3,584. At the slow place the reads of the K rows miss the first-level cache about four times as often (6.5 % against 1.7 % of the sampled reads).
- The place of `s_pages` changes with the size of the thread-local data and with every stack frame above the kernel. The request acts in the loop itself, so it does not depend on one stack layout. The comment at the request in `apply_page_tok` says how its address is formed.

## Words used here

| Term | Meaning |
|---|---|
| K row | The key vector of one stored token of one KV head: 128 bf16 values (16-bit floating point), 256 bytes, 4 cache lines. A KV page holds 64 K rows per head. |
| `s_pages` | The score array of the attention kernel. It lies on the stack of a worker thread. |
| Place | The byte inside its 4,096-byte memory page at which `s_pages` starts. The tests name two places of the Muse Glimmer kernel: the slow place (byte 512, the place in the nightly package) and the fast place (byte 2,304). |
| Setting | The C library setting `glibc.rtld.optional_static_tls`. It moves the stacks of all threads, so it moves `s_pages` without a change of the build. The tests use it to choose the place. |
| Layer time | The mean time of one software-attention layer in microseconds (us), from tron's attention timers (`TRON_ATTN_STATS=1`). |
| Decode rate | Generated tokens per second per user, measured as the nightly test measures it. |
| Base build, fix build | rinzler (the production server of tron) built from the base commit, and from the base commit plus this change. |

## How to review this PR

**Can the request read outside the K rows, or fault?**

- `h/tron/models/self_attention.hpp`, the new lines behind `const auto k = keys[i];` in `apply_page_tok`: check that only `__builtin_prefetch` uses the address `ahead`.
- `h/tron/models/kv_cache.hpp`, `kv_block`: the V plane follows the K plane and has the same size.
- The address is an integer sum, so no pointer arithmetic leaves the K array. It always lies inside the `kv_block` of the loop: for the last 8 rows of a page it lies on the first rows of the V plane.
- A prefetch instruction changes no register and no memory, and it raises no exception. Sources: Intel 64 and IA-32 Architectures Optimization Reference Manual, document 248966-051, section 9.3.3, and AMD64 Architecture Programmer's Manual, volume 1, publication 24592, section 3.9.6.1.
- Verification: <<IDENTITY-POINTER>>

**Does the request cost time where the loop is fast already?**

- `h/tron/models/self_attention.hpp`, the same lines: the request adds 4 instructions per key token and no branch [Verification].
- <<COST-CLAIMS>>
- Verification: comparison 4 of the performance tables [Verification].

**Is this the right form of the request?**

- `h/tron/models/self_attention.hpp`, `prefetch_rows_ahead` and the loop behind it: one request per cache line of one K row, 8 rows ahead.
- The exploring runs do not tell the distances 4, 8 and 16 rows apart.
- A form that also requests the V data of the page leaves less of the cost of the slow place in the exploring runs. This PR does not hold that form, because no test by the rule exists for it.
- Verification: Open. The exploring tables [Verification] and the item "Request for the V data" [Open items].

## Verification

Every result of this section belongs to the head `dc44a3823f` and its base `cef015a563` (tron main), unless a paragraph names another commit. The runs took place on 2026-12-04 and 2026-12-05 (UTC) on the AMD host of the nightly tests (AMD EPYC 9654), between two nightly tests. The CPUs of the host were 0.00 to <<LOADMAX>> % busy before and after each run. Build settings: clang 19.1.7, `cmake --preset native -DBUILD_INGEST_MODELS=ON -DTRON_AMX_DISPATCH=ON`, RelWithDebInfo, 2 models (Muse Glimmer 30B and llama-3.1-8b), Ubuntu 22.04. The measured fix build holds an earlier wording of this change (another constant name and comment text). The sections `.text`, `.rodata` and `.data` of its rinzler equal those of a build of the head byte for byte.

### Builds and tests

| Configuration | Built | Result |
|---|---|---|
| Head text, default environment | rinzler, runtron, 3 test programs | `t_llama_unit`: 265,808 assertions in 83 test cases pass. `t_amx_dispatch_dtype`: 30,747 assertions in 1 test case pass. `t_amx_numerics`: 3 of 5 test cases pass, and 2 skip because the build host has no AMX. |
| Head text, `TRON_AMX_DISABLE=1` (every key token takes the changed loop) | same programs | `t_llama_unit`: 265,808 assertions in 83 test cases pass. |

- One test case of `t_llama_unit` is left out in both rows: "attn-stats FUSE leaves ...". It needs a FUSE mount, and the build container has none.
- No unit test can observe a prefetch request. The tests show that the changed loop still computes the same values.
- `git diff --check` is clean. clang-format is not installed on the build host, so the format check is left to the CI Lint job.
- The kernels of both models hold exactly 4 `prefetcht0` instructions, at 0x800 to 0x8c0 bytes behind the current K row. The dot-product instructions of the fix build equal those of the base build.
- The builds hold 2 models. The build with all models is left to CI, and the nightly test on the AMD host is the system test of this change.

### Token identity

<<TOKEN-IDENTITY>>

### Performance

Cells of the nightly test: Muse Glimmer 30B with 8 users at prompt 1024 on 2 engines of 4 cards, and llama-3.1-8b with 32 users at prompt 4096 on 4 engines of 2 cards. Rule, fixed before the first run:

- A block pass runs every kind of run once, in random order. A comparison pairs two runs of the same block pass. Its interval is the 97.5 % interval of the paired differences: mean ± 2.09 × sd for 4 block passes, and mean ± 1.00 × sd for 8.
- The limit is half of the nightly loss: 2.6 us of layer time and 0.85 % of decode rate for Muse Glimmer 30B, and 5.3 us of layer time for llama-3.1-8b. The verdict is "differs" when the whole interval lies outside the limit, "same" when it lies inside, and "open" otherwise. An open comparison gets 4 more block passes, once.

Muse Glimmer 30B, 4 block passes per comparison where the table names no other number:

| No. | Comparison (A against B) | Layer time, A - B (97.5 % interval) | Verdict | Decode rate, A - B (97.5 % interval) | Verdict |
|---|---|---|---|---|---|
| 1 | Base build: slow place against fast place | +5.12 us (+3.60 to +6.65) | differs | -1.92 % (-2.51 to -1.32) | differs |
| 2 | Fix build: slow place against fast place | +1.35 us (+0.79 to +1.91), 8 block passes | same | -0.36 % (-1.50 to +0.77) | open |
| 3 | Slow place: fix build against base build | -4.01 us (-4.72 to -3.30) | differs | +1.60 % (+1.40 to +1.79) | differs |
| 4 | Fast place: fix build against base build | +0.04 us (-1.66 to +1.73) | same | -0.08 % (-0.66 to +0.50) | same |

What the table says:

- The slow place costs the base build 5.12 us per layer and 1.92 % of decode rate (comparison 1). The nightly packages show the same step on this host: 220.43 us before #5022 and 225.81 us with it.
- At the slow place the fix build needs 4.01 us less per layer than the base build, and its decode rate is 1.60 % higher (comparison 3). That is about three quarters of the cost of the place in layer time, and about four fifths in decode rate.
- At the fast place the two builds do not differ by the rule (comparison 4).
- A rest stays. With the request, the slow place is 1.35 us per layer slower than the fast place (comparison 2). Its interval lies inside the limit, and it does not hold zero.
- Two copies of one build at the slow place differ by up to 0.38 us of layer time and 0.25 % of decode rate. A difference of that size between two builds is not a finding.
- Mechanism: the request brings a K row into the first-level cache before the loop reads it. Why the reads miss more often at a slow place on this CPU is not known.

<<TABLE-L-LAYER>>

<<SAYS-L-LAYER>>

Exploring runs, with no rule and no verdict: other forms of the request, Muse Glimmer 30B at the slow place, 4 block passes. The last column is the difference to the base build at the fast place.

| Form of the request | Layer time (us) | Left of the place cost (us) |
|---|---|---|
| No request (base build) | 226.62 | +5.15 |
| K row 4 rows ahead | 222.29 | +0.82 |
| K row 8 rows ahead (this PR) | 223.03 | +1.55 |
| K row 16 rows ahead | 222.63 | +1.16 |
| 8 rows ahead, and rows 1 to 7 at the start of a page visit | 223.37 | +1.89 |
| 8 rows ahead, and the V data of the page | 221.61 | +0.13 |

What the table says:

- The distances 4, 8 and 16 rows lie within 0.74 us of each other, and their paired differences have a standard deviation of 0.43 to 0.51 us. These runs do not tell them apart.
- The form with the V data leaves the least. It was picked as the best of four forms, so these 4 block passes likely show it too fast.
- <<VFORM-CHECK>>

Intel host (Intel Xeon 6962P), measured on 2026-12-03 and 2026-12-04 with builds of an earlier base (`da12ea94c2`, and that commit plus this request). The attention kernels of that pair equal the kernels of the builds above, instruction by instruction. Muse Glimmer 30B on one engine of 4 cards, with 4 and with 16 users, with AMX on and with `TRON_AMX_DISABLE=1`, fix build against base build, 8 pairs of runs per case:

- Layer time: no loss in any of the 4 cases (-1.52 % to 0.00 %). With AMX off the changed loop handles every key token, and the fix build is faster in both cases.
- Decode rate: no loss in 3 cases (-0.01 % to +1.04 %). The case with 16 users and AMX on is open: -0.51 % (-1.27 to +0.24), against a limit of -0.85 %.
<<INTEL-FRESH>>

## Open items

**Rest at the slow place.** With the request, the slow place still costs 1.35 us per layer (comparison 2 of Muse Glimmer 30B). The decode-rate side of comparison 2 is open after 4 block passes. 4 more block passes of runs without timers settle it.

**Request for the V data.** <<VFORM-OPEN>> Reviewers decide whether that form goes into this PR after its test, or into a later PR.

<<IDENTITY-OPEN>>**Decode rate of llama-3.1-8b.** The llama-3.1-8b runs measure the layer time. 4 block passes of runs without timers give its decode rate.

**Relation to draft PR #5666.** #5666 gives the two work arrays of the Muse Glimmer kernel a constant fast place, so it removes the cost of the slow place for that one kernel. This PR acts at every place and in the kernels of both models, and it leaves the rest named above. Both changes can merge together. Reviewers decide whether #5666 stays open.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
