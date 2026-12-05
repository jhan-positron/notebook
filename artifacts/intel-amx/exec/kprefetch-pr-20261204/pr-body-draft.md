<!-- DRAFT of the PR description. Marks <<...>> are numbers or facts that are still open. Written 2026-12-04 23:36 UTC,
     before the read-out of the queues kp2, kq4 and kp3 and before the Intel check. Not posted. -->

## Short version

On hosts with the AMD EPYC 9654 CPU, the software attention loop of tron is slow when one stack array of the attention kernel starts at certain bytes of its 4 KiB memory page. A code change that did not touch this loop moved the array of Muse Glimmer 30B to such a byte, and the nightly decode rate on the AMD host fell by 1.8 %. This PR adds a software prefetch request for the K rows to the loop: on the AMD host of the nightly tests it removes <<78>> % of the loss in layer time and <<NN>> % of the loss in decode rate, with no measured cost at a fast place <<and on the Intel host>>.

## Background

- Since #5022 merged, the nightly test on the AMD host measures 78.28 tokens per second per user for Muse Glimmer 30B with 8 users (9 nights). Before it measured 79.72 (6 nights). On the Intel host the same PR raised the rate by 6.7 %.
- #5022 changed no code that the AMD host runs in this loop. It changed two sizes that move the stack frames of the attention workers. The score array `s_pages` of the Muse Glimmer kernel started at byte 1,984 of its memory page before, and it starts at byte 512 now.
- On the AMD CPU the dot-product loop is slow when `s_pages` starts at byte 0 to 640 of its page, and fast at byte 768 to 3,584. At the slow place the reads of the K rows miss the first-level cache about four times as often.
- The request asks the CPU for the K row that the loop reads 8 tokens later. The comment at the request in `apply_page_tok` says how the address is formed.
- The place of `s_pages` changes whenever the size of the thread-local data or of a stack frame above the kernel changes. So the request acts at every place. It does not depend on one layout.

## Words used here

| Term | Meaning |
|---|---|
| K row | The key vector of one stored token of one KV head: 128 bf16 values (16-bit floating point), 256 bytes, 4 cache lines. A KV page holds 64 K rows per head. |
| `s_pages` | The score array of the attention kernel. It lies on the stack of a worker thread. |
| Place | The byte inside its 4,096-byte memory page at which `s_pages` starts. Slow place: byte 512 for Muse Glimmer 30B. Fast place: byte 2,304. |
| Setting | The C library setting `glibc.rtld.optional_static_tls`. It moves the stacks of all threads, so it moves `s_pages` without a change of the build. The tests use it to choose the place. |
| Layer time | The mean time of one software-attention layer in microseconds (us), from tron's attention timers (`TRON_ATTN_STATS=1`). |
| Decode rate | Generated tokens per second per user, measured as the nightly test measures it. |
| Base build, fix build | rinzler (the production server of tron) built from the base commit, and from the base commit plus this change. |
| AMX on, AMX off | The Intel host with its AMX kernel for dense KV pages (the default), and with `TRON_AMX_DISABLE=1`. With AMX off, the loop of this PR handles every key token, as on the AMD host. |

## How to review this PR

**Can the request read outside the K rows, or fault?**

- `h/tron/models/self_attention.hpp`, the block behind `const auto k = keys[i];` in `apply_page_tok`: check that the address is used by `__builtin_prefetch` only.
- `h/tron/models/kv_cache.hpp`, `kv_block`: the V plane follows the K plane and has the same size.
- The address is an integer sum. No pointer arithmetic leaves the K array.
- For the last 8 tokens of a page the address lies on the first rows of the V plane of the same `kv_block`.
- A prefetch instruction changes no register and no memory, and it does not fault on any address.
- Verification: <<token identity result>> [Verification].

**Does the request cost time where the loop is fast already?**

- `h/tron/models/self_attention.hpp`, the same block: 4 prefetch instructions per key token, with no branch.
- AMD host, fast place: the layer time is the same with and without the request.
- Intel host: <<result>>.
- llama-3.1-8b: <<result>>.
- Verification: the performance tables [Verification].

**Is 8 rows the right distance?**

- `h/tron/models/self_attention.hpp`, `PREFETCH_ROWS_AHEAD_8`.
- <<result of the exploring builds: 4 rows, 16 rows, first rows of a visit, V rows>>.
- Verification: <<Open. Reviewers decide.>>

## Verification

<<one paragraph: head, base cef015a563, machines, date, build settings, the builds compared>>

### Builds and tests

<<table>>

### Token identity

<<table>>

### Performance

<<rule, tables, What the table says>>

## Open items

**The rest at the slow place.** <<numbers>>

**The cause inside the AMD CPU.** It is not named. The question why the Intel CPU does not show the loss is answered in part only. <<issue or record>>

**Draft PR #5666.** It places the two work arrays of the Muse Glimmer kernel at a fixed byte. Reviewers decide whether it stays open.

**The nightly test.** <<what the nightly numbers after the merge settle>>

🤖 Generated with [Claude Code](https://claude.com/claude-code)
