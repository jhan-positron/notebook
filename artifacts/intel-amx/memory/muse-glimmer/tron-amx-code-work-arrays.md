---
name: tron-amx-code-work-arrays
description: "With AMX on, tron's AMX code handles about 96.3 % of the key tokens of Muse Glimmer and has five work arrays of its own (Q, T, S, P, O); the probe switches TRON_PROBE_S_OFFSET etc. move the dot-product loop only; the switch build YB (not committed) moves the five arrays, with its tools, places of the arrays in build Y and traps"
metadata:
  node_type: memory
  type: project
  originSessionId: 62013e3d-656a-4524-adf5-03b755751b4e
  modified: 2026-12-04T18:56:45.445Z
---

Facts of 2026-12-04 (source of commit `8ea3868a3f`, runs on delphi-3b35). They came from jhan's question on the report sentence "The arrays of the AMX code path were not moved". Related: [[intel-amd-difference-plan]], [[tron-attention-stack-position-effect]], [[test-readout-before-queue-ends]].

**Which code handles a key token with AMX on**
- `apply_page_tok` (h/tron/models/self_attention.hpp) sends a full, fully visible KV page with a packed query to `apply_dense_amx_page` and returns before the dot-product loop.
- Measured share of the AMX code: 96.28 % (4 users) and 96.31 % (16 users) of the key tokens, Muse Glimmer 30B, prompt 2048. The dot-product loop handles about 3.7 %.
- So the probe switches of build Y (`TRON_PROBE_S_OFFSET`, `_W_`, `_Q_`, `_E_`) move arrays of the 3.7 % path only.

**The five work arrays of the AMX code**
- Q: packed query `attn_accum::amx_qpack`, heap, 4,096 bytes per token.
- T: `s_transposed`, stack of the first kernel `qk_rowmajor_128x4`, 4,096 bytes.
- S: `s_pages` of `apply_dense_amx_page`, stack, 4,096 bytes.
- P: thread-local `P` of the second kernel `weights_times_v_128x4`, 2,048 bytes, one per head count (4 and 16).
- O: `amx_o`, stack, 8,192 bytes.
- Not movable: K and V planes, `v_star`, `m_star`, `s_star`, three 64-byte stack arrays.

**Where they stand in rinzler of build Y** (read from the compiled code by review agents, then measured on 2026-12-04 22:18 to 22:24 UTC by two sampled runs of the queue aq2p, with 4 and with 16 users): T 3,968, S 0, P 1,472, O 0 in every sampled worker (P is 2,944 in runtron by the code reading, not measured). The frame of build Y is aligned to 4,096 bytes for its probe buffers, so these are NOT the places of a nightly build. I named the setting with these offsets "nightly-like" on 2026-12-04 18:42 UTC. That name was wrong, and I corrected it at 19:12 UTC before any run used it.

**Where they stand in the nightly build y** (package `2026.11.26-d78690db`, rinzler, 4 users, AMX on; measured 2026-12-04 from the stored register samples of run `H__y__p39107`): T 3,008, S 512, P 1,792, O 512 in every sampled worker thread (35, 41, 41 and 26 threads). Two sampled runs of the queue aq2p in the cells of the test (prompt 2048, 4 and 16 users) gave the same four places. The three stack arrays keep fixed distances (T = S + 2,496, O = S, modulo 4,096; one stack position sampled). S 512 is the slow place of the AMD work.

**Q differs per worker in the nightly build** (measured, same samples): 30 worker threads had Q at 25 different offsets, all multiples of 64 bytes, none 0. rinzler loads jemalloc 5.2.1 with `config.cache_oblivious: true`. So no single Q value equals a nightly build.

**How to read the places from a sampler table** (spsample tables `l2/sp/<run>.tsv` plus `.maps.0`):
- `exec/intel-amd-followup-20261203/amx-places.py TSV MAPS bin/rinzler [nightly-y|probe-Y]` gives T, S, P, O, the stack pointer of the calling function and the thread pointer. `qaddr.py` (same folder) gives Q.
- Register rules, same distances from the kernel start in both builds: first kernel QK: Q = rsi up to QK+0x11f, S = rdx up to QK+0x19a, T = rsp from QK+0xf to QK+0x4ef. Second kernel PV: O = rbx after PV+0xb, S = r15 after PV+0x11, P = fs_base - D.
- Constants: nightly y rinzler QK 0x337edb0, PV 0x337f560, D 0x2f40. Probe build Y rinzler QK 0x1a6f1f0, PV 0x1a6f9a0, D 0x3080. A new build needs new constants from its own listing.

**The switch build (arm YB)**
- Patch `exec/intel-amd-followup-20261203/build-yb.patch` on commit `8ea3868a3f`, not committed. Tree `ai-runs/amd-mech-20261130-build/swd-yb`, staged as `swdbuild.yb-8ea3868a`, rinzler sha256 `5f2af43037274685`.
- Switches `TRON_PROBE_AMX_{Q,T,S,P,O}_OFFSET`: multiples of 64 from 0 to 4,032, default 2,048. The build prints a start line and one first-use line per thread and array.
- First form (arm YA, `build-ya.patch`) gave each packed query an 8,192-byte slot. A review agent found that this changes the page count of a batch, so YB keeps the side-by-side layout of build Y.
- Tools: `make-aq-spec.py` (run lists; `part-c ... wrap=<staged folder>` adds the position runs), `aq-readout.py` (read-out with the address proof), `amx-places.py` and `qaddr.py` (places from register samples), `i3b35/aq-identity.sh` (same-tokens check), `i3b35/spwrap.sh` and `spwrap-x.sh` (sampler hooks for 4 and 16 users), `smoke-aq-check.sh`, review record `build-ya-review.md`, design note `intel-queue.md` section "Part 3".

**Traps**
- Write every switch value with 4 digits, so that the environment text has one length in every run.
- Build YB is not a timing copy of build Y: the thread-local segment of rinzler grew from 23,793 to 44,449 bytes and the patch adds 59 instructions per page visit of 3,472 to 4,144 (1.4 to 1.7 %; count of one review agent: 32 in the first kernel, 14 in the second, 13 in the calling function; a second agent counted 29 in the first kernel). Compare placements inside YB, and use a control against build Y.
- A queue marker on the shared folder can be stale for some seconds after a new start: wait on the content of the new result file, not only on the marker.

**Result of the second test of item 3** (delphi-3b35, Intel CPU, switch build YB, AMX on, Muse Glimmer 30B, prompt 2048; queues aq, aq2p, aq2, aq3, aq4, aq5, aq7; complete 2026-12-05 02:56 UTC; record `intel-queue.md` section "Part 3", page https://claude.ai/artifact/6q4xAbGcUsUyRE2hR5deDS version of 2026-12-05 03:09 UTC, sections 5.3 to 5.21)
- No tested place of the five arrays changes the layer time by the size that counts (1.17 %). Scan of 40 placements in single runs against 8 base runs: -0.56 to +1.02 % with 4 users (two passes), -0.30 to +0.54 % with 16 users. Pair comparisons with a rule: no "differs" in any of them.
- Placement 14 (the highest mean of the two scan passes, +0.83 %) gave +0.12 % (-0.11 to +0.36 %) in 12 new pairs: "not confirmed". See [[exploring-followup-selection-effect]].
- The nightly layout (setting N: Q 3968, T 3008, S 512, P 1792, O 512) against the same layout at a second stack position (setting N2: T 704, S 2304, O 2304): -0.47 % in 6 pairs (undecided), -0.07 % in 12 new pairs (no difference), +0.18 % in 20 more pairs (no rule). All 38 pairs: -0.003 %.
- The decode rate is undecided in 6 of 14 pair comparisons (limit 0.85 %).
- Slow starts: with 4 users some engine starts have a layer time about 1.1 % higher (17 of 176 stored runs more than 0.7 % above the median; 0 of 104 with 16 users). They stood at setting N2 in two queues (7 of 18 against 0 of 18) and at setting N in the next queue (the 7 highest of 40 starts). Two counts by a rule written first said "not shown". Cause not known. Chance or a property of a queue: not told apart.
- The layer time of tron's timers is the period from the attention job of one layer to the job of the next layer on worker 0. The attention jobs are about one fifth of it (est.). A slow start does not show in the time inside the attention kernel.
- Not covered: Q at a place for each worker (the switch gives all workers one place), places outside the 40 of 64 that the scan saw for each array, a second Intel machine.
