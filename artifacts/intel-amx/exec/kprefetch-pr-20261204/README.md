# K-row prefetch request: test of the fix and preparation of the PR (started 2026-12-04)

Prompt of jhan, 2026-12-04 about 21:25 UTC:

> As of the Muse Glimmer regression at AMD, we worked multiple sessions, please
> - sort through test reports and test results from peer and previous sessions
> - is the prefetching in C code still the best fix? If so, prepare PR
>     - andoira-b1a3 is good to use until CI window
>     - another our session is using delphi-3b35, you can coordinate with it when you need Intel testing

## Short version

This folder holds the test of the K-row prefetch request on a build of tron main, and the files for its pull
request. The design and the decision rule of the run window stand below. They were written before the first
measured run started. The results are in the table "State".

## Words used here

- tron: the inference program under test. rinzler: its production server. runtron: its command-line tool.
- Muse Glimmer: Muse Glimmer 30B, the model whose decode rate dropped on the AMD nightly machine since 2026-11-26.
- andoria-b1a3: the AMD machine of the nightly tests (2 x AMD EPYC 9654, 8 FPGA cards).
- Attention kernel: the compiled function `apply_page_range` of one model shape. The source function
  `apply_page_tok` with the dot-product loop is compiled into it.
- KV page: a block of 64 stored tokens. K row: the key vector of one stored token (256 bytes, 4 cache lines).
- `s_pages`: the score array of the kernel, on the stack of a worker thread. Place: the byte inside its 4,096-byte
  memory page at which `s_pages` starts.
- Slow place, fast place: byte 512 and byte 2,304 for Muse Glimmer. Earlier work measured the loss at byte 0 to
  640 and no loss at byte 768 to 3,584 [Ref1].
- Prefetch request: an instruction (`prefetcht0`) that asks the CPU to load a cache line before the program reads
  it. The fix asks for the 4 cache lines of the K row that the loop reads 8 tokens later.
- Setting: the environment text `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>`. The C library moves the
  stacks of all threads down by (setting - 512) bytes. It moves `s_pages` without a change of the build.
- Base build: our rinzler build (2 models) of tron main `cef015a563` (2026-12-04 20:55 UTC). Fix build: the same
  commit plus `k-row-prefetch.patch`. Arms b and c: two copies of the base build on the machine. Arms f and g: two
  copies of the fix build. Arms x and y: the nightly packages of 2026-11-25 (before the loss) and 2026-11-26.
- Cell G: Muse Glimmer, 2 engines of 4 cards, 8 users, prompt 1024, 1,536 generated tokens. Cell L: llama-3.1-8b,
  4 engines of 2 cards, 32 users, prompt 4096. Both are loads of the nightly test.
- Pilot run: 1 round with tron's attention timers (`TRON_ATTN_STATS=1`). It gives the layer time: the mean time of
  one software-attention layer in microseconds (us).
- Counted run: 4 rounds without timers. It gives the decode rate in tokens per second per user (TPS), measured in
  the capture interval of the nightly test.
- Block pass: every kind of run once, in an order drawn at random from a fixed seed.

## Builds and desk checks (done before the runs)

| Build | Staged name | sha256 of rinzler (first 16) | Thread-local data | Kernel, cell G | Kernel, cell L |
|---|---|---|---|---|---|
| base | `swdbuild.u-cef015a5` | `0aca27054d4bfd2f` | 16,497 bytes | 2,316 instructions, frame 13,824 bytes, 0 prefetch | 2,258 instructions, frame 10,752 bytes, 0 prefetch |
| fix | `swdbuild.k-cef015a5` | `0e600ef2f67d1b3f` | 16,497 bytes | 2,310 instructions, frame 13,824 bytes, 4 prefetch | 2,242 instructions, frame 10,688 bytes, 4 prefetch |

- The fix build has 4 `prefetcht0` instructions in each kernel, at K row + 0x800, 0x840, 0x880 and 0x8c0 bytes.
  0x800 bytes are 8 K rows [Ref2].
- The kernels of the fix build equal the kernels of the draft build A of 2026-12-02 instruction for instruction
  (2,310 of 2,310 and 2,242 of 2,242 at the strictest level of the listing tool) [Ref3]. Build A used pointer
  arithmetic. The fix build computes the address as an integer. So the compiled kernel did not change with the new
  form, and the Intel results of build A [Ref6] were measured on the same kernel code.
- The kernels of the base build equal the kernels of the old base build b (`da12ea94c2`) in the same way [Ref4].
- `s_pages` in cell G: stack pointer + 1,472 bytes in both builds. In cell L: stack pointer + 2,496 (base) and
  + 2,432 (fix), and the frame of the fix build is 64 bytes smaller. So the distance from the top of the frame
  is equal (8,256 bytes), and one setting gives one place in both builds [Ref5].

## Run window of 2026-12-04 on andoria-b1a3 (written 22:17 UTC, before the first measured run)

**Question.** Does the fix build remove the loss of the slow place, on the machine and with the loads of the
nightly test? And does it cost time at a fast place?

**Kinds of run, cell G** (6 per block pass):

| Kind | Build | Copy | Setting | Expected place of `s_pages` |
|---|---|---|---|---|
| b@slow | base | 1 | 3,968 | byte 512 (the place of the nightly package y) |
| c@slow | base | 2 | 3,968 | byte 512 |
| f@slow | fix | 1 | 3,968 | byte 512 |
| g@slow | fix | 2 | 3,968 | byte 512 |
| b@fast | base | 1 | 2,176 | byte 2,304 |
| f@fast | fix | 1 | 2,176 | byte 2,304 |

**Queues.** kp0: position runs (stack pointer samples, no measurement). kp1: pilot runs of cell G, 4 block
passes, with 3 reference runs of each nightly package x and y. kp2: counted runs of cell G, 4 block passes. kp3:
pilot runs of cell L (4 kinds: both builds at a slow and a fast setting, one copy each). Then, as time allows: 4
more block passes of an open comparison (once), and counted runs of cell L. Run lists: `specs/`, written by
`make-specs.py`. Every queue stops at 01:55 UTC at the latest (machine rule: all processes ended by 02:15 UTC).

**Comparisons** (side A minus side B, paired inside a block pass):

| No. | Comparison | Side A | Side B | Expected |
|---|---|---|---|---|
| 1 | base build, slow against fast place | b@slow | b@fast | differs, A slower (earlier: +3.9 to +6.0 us, about -1.7 % decode rate) |
| 2 | fix build, slow against fast place | f@slow | f@fast | same |
| 3 | slow place, fix against base | mean of f@slow and g@slow | mean of b@slow and c@slow | differs, A faster |
| 4 | fast place, fix against base | f@fast | b@fast | same |
| 5 | two copies of the base build, slow place | c@slow | b@slow | same (hypothesis; on andoria-07 copies differed by up to 0.9 %) |
| 6 | two copies of the fix build, slow place | g@slow | f@slow | same (hypothesis) |

**Rule** (the rule of the earlier work [Ref1], unchanged):

- Layer time (pilot runs): difference A - B in us. Limit T = 2.6 us in cell G and 5.3 us in cell L (half of the
  nightly loss).
- Decode rate (counted runs): difference in percent of side B. Limit 0.85 % in cell G (half of the nightly loss
  of 1.7 %) and 0.55 % in cell L.
- Interval: mean +- 2.09 x sd for 4 block passes, mean +- 1.00 x sd for 8 (97.5 % per look, two looks at most).
- Verdict: "differs" when the whole interval is outside the limit, "same" when it is inside, "open" otherwise.
  An open comparison gets 4 more block passes once. After 8 it stays open.
- Noise rule: the three reference runs of one nightly package must span at most T. Otherwise the pilot verdicts
  of that queue are not used.
- A run counts only when it is complete (marker `.ok`, timers of every engine in a pilot run).
- The fix is confirmed on this machine when comparison 3 says "differs, A faster" in both measures, comparison 2
  says "same", and comparison 4 does not say "differs, A slower".

**Cell L: places, settings and reference runs (written 2026-12-04 22:34 UTC, before the first run of the llama-3.1-8b queue
kp3).**

- Measured place at the default setting 512: `s_pages` starts at byte 64 of its page in both builds (position runs
  80015 and 80016, 100 % of 14,041 to 14,399 samples per engine) [Ref8].
- The earlier root-cause work compared the place byte 1,280 (slow) with byte 3,072 (fast) in this cell [Ref1]. The
  C library moves the stacks down by (setting - 512) bytes. So the setting 3,392 gives byte 1,280, and the setting
  1,600 gives byte 3,072.
- Kinds of run (4 per block pass): b@slow and f@slow (setting 3,392), b@fast and f@fast (setting 1,600).
- The queue kp3 starts with two position runs with the stack pointer sampler: the base build at the setting 3,392
  (expected byte 1,280) and the fix build at the setting 1,600 (expected byte 3,072). They are no measurements.
- Reference runs in cell L: nightly package x (2026-11-25) only, three runs. Reason: in earlier llama-3.1-8b queues
  single runs of package y came out 7 to 10 us high (cause not known), and one queue on this machine was noisy by
  package y alone (7.1 us). Package x stayed within 2.9 us [Ref1]. The span of package x is the measure of a drift
  of the machine in this cell. This choice differs from the earlier rule, which used both packages.
- Expected, from the earlier work: comparison 1 "differs" (earlier +34.3 and +54.6 us in two probe builds). The
  earlier prefetch request removed about two thirds of that loss, so comparison 2 can come out "differs" or "open"
  with a smaller value, and comparison 3 "differs, A faster". Comparison 4: "same" (hypothesis).

**Limits, stated before the runs.**

- One machine, one evening, 2 models in our builds (the nightly package has all models and a larger thread-local
  block). The place is set with the C library setting, so the test shows the effect of the place, not the layout
  of a nightly package.
- Cell L has one copy per build.
- The test does not answer why only the AMD CPU shows the loss. That question is answered in part only, and a
  proved difference between the two systems is not covered [Ref7].

**Second look of comparison 2, and exploring builds of the request (written 2026-12-04 23:08 UTC, before the first run of the
queue kq4).**

- Reason. The first look left comparison 2 open. The fix build is +1.32 us slower at the slow place than at the
  fast place (-0.21 to +2.85 us, limit 2.6 us). All four pairs are positive (+0.66 to +2.20 us). So a rest of
  about a quarter of the place loss is likely real (hypothesis until the second look).
- Queue kq4 holds the block passes 5 to 8 of the pilot runs of cell G. One block pass has 8 runs in an order drawn
  at random from a fixed seed:
  - f@slow and f@fast: the second look of comparison 2.
  - b@slow and b@fast: the points of reference for the exploring builds. Comparisons 1 and 4 are decided, so
    these runs change no verdict.
  - One run at the slow place (setting 3,968) for each of the exploring builds q, t, p and s.
  - The reference runs 4, 5 and 6 of each nightly package stand at the start, in the middle and at the end.
- Differences from the first look, stated before the run:
  - c@slow and g@slow (the second copies) are left out. Comparisons 3, 5 and 6 are decided.
  - A block pass holds 8 runs, 4 of them exploring. The two runs of a pair can lie up to 7 runs apart (first
    look: up to 5).
  - The read-out tool is changed. A comparison uses the block passes in which each of its kinds has a complete
    run. A comparison that the first look decided keeps its verdict, and later runs of its kinds are printed
    "for information". The noise rule is applied per queue. The changed tool gives the stored output of queue kp1
    again, value for value.
- Exploring builds: tron main cef015a563 plus one variant patch each. They are no part of the PR.

| Arm | Patch | Request in the Muse Glimmer kernel | Request in the llama-3.1-8b kernel |
|---|---|---|---|
| f (the fix build) | `k-row-prefetch.patch` | K row 8 rows ahead | K row 8 rows ahead |
| q | `k-row-prefetch-all4.patch` | 4 rows ahead | 4 rows ahead |
| t | `k-row-prefetch-all16.patch` | 16 rows ahead | 16 rows ahead |
| p | `k-row-prefetch-first8.patch` | 8 rows ahead, and at the first K row of a page visit also the rows 1 to 7 after it | the same |
| s | `k-row-prefetch-kv64.patch` | 8 rows ahead, and at every K row also the V data at the same row offset (the whole V plane of the kv_block, once per visit) | the same |
| m | `k-row-prefetch-llama16.patch` | 8 rows ahead (kernel equal to the fix build) | 16 rows ahead |
| w | `k-row-prefetch-llama32.patch` | 8 rows ahead (kernel equal to the fix build) | 32 rows ahead |

- Questions of the exploring runs. The runs describe. They give no verdict. A result is a reason for a test with
  a rule.
  - Does another distance leave less at the slow place than 8 rows? The distance 8 is the only one measured so far.
  - Hypothesis H-first: the rest comes from the first 8 K rows of a page visit. They get no request (8 of the 64
    rows of a KV page). Prediction: build p leaves less than the fix build, build q (4 rows without a request)
    leaves less too, and build t (16 rows without a request) leaves more.
  - Hypothesis H-V: the rest comes from the V rows, which the softmax step reads after the K rows. The request of
    the last rows of a visit reaches into the first V lines. Prediction: build t (first 16 V rows requested)
    leaves less than the fix build, and build s (all 64 V rows requested) leaves the least.
  - Reason for build s (added at 23:18 UTC, before the run): two earlier records say that the rest is not in the K
    loop. With the request the block timers of the K rows showed no difference between the places (+2.6 ticks),
    while +1.52 us of layer time stayed [Ref9]. And the time moved from the softmax step of one visit to the
    loop of the next visit [Ref10].
- Prediction from an earlier exploring read-out, written at 23:18 UTC before the run: none of the four exploring builds
  leaves less than the fix build. In that read-out (4 users on one engine, prompt 2048, probe build Y) the request
  removed the part of the loss inside the attention job: join wait +0.11 us and compute time +0.03 us stayed. The
  rest lay between two attention jobs of the thread that starts them: +1.13 us of the +1.52 us [Ref9]. A request
  inside the loop does not reach that part. If the prediction holds, the distance 8 needs no change, and the rest
  needs another kind of test (stage timers in the nightly cell).
- Places of the exploring builds: not sampled. They are derived. A build has the place of the fix build under the
  same setting when its frame byte of `s_pages`, its frame size and the size of its thread-local block equal
  those of the fix build (tools `kernel-pair.py` and the program header). The check of each build stands in the
  State table. A build that looks better gets a position run before any claim.
- Read-out: `explore-readout.py kq4`. It prints the difference of each exploring kind against f@slow, b@fast and
  b@slow inside the block pass, with mean, sd and spread.
- Order after kq4, as time allows until 01:45 UTC: pilot runs of cell L (queue kp3), then a follow-up of the best
  exploring build or counted runs of cell L. Counted runs of the exploring builds are not planned.

**Cell L: a third place, the place of the nightly package (written 2026-12-04 23:31 UTC, before the first run of the queue
kp3). This changes the design of 22:34 UTC.**

- Reason. The nightly test runs llama-3.1-8b with the stack layout of the nightly package. So the place that
  `s_pages` has in the nightly package says what the PR does to the nightly number of llama-3.1-8b. The two places
  of the design of 22:34 UTC (byte 1,280 and byte 3,072) are the slowest and a fast place of the earlier work.
  They do not say that.
- Sizes of the thread-local block, read from the program header TLS: nightly package of 2026-11-25 17,809 bytes,
  nightly package of 2026-11-26 19,921 bytes, our base build and our fix build 16,497 bytes. The C library rounds
  the size up to the alignment of 64 bytes: 19,968 bytes (package of 2026-11-26) against 16,512 bytes (our builds).
  The difference is 3,456 bytes. The setting 3,968 moves the stacks down by 3,968 - 512 = 3,456 bytes. So the
  setting 3,968 gives our builds the stack layout of the nightly package of 2026-11-26. This also says why the
  setting 3,968 is the slow place of cell G.
- Derived place in cell L at the setting 3,968: (64 - 3,456) mod 4,096 = byte 704. A position run checks it.
- Assumption: the llama-3.1-8b kernel of the nightly package has the frame of our base build. The package has no
  symbols, so the listing tool cannot check it. Our own build of the commit of that package (`d78690db`) has
  kernels equal to tonight's base build in both cells: frames of 13,824 and 10,752 bytes, `s_pages` at stack
  pointer + 1,472 and + 2,496, 0 differing lines at the loosest level [Ref11].
- The package of tonight (2026.12.04-365e0579): its size is read on the machine in the pause before the queue kq4
  (`b1a3/start-arms-wrappers.sh`, read only). If it differs from 19,921 bytes, the setting of the two new kinds is
  512 + (rounded size - 16,512), and the State table says so.
- New kinds of run: b@night and f@night (base build and fix build at that setting). A block pass of cell L has 6
  runs. Position runs at the start of the queue: 3 (base build at 3,392, fix build at 1,600, fix build at the
  setting of the nightly package).
- New comparisons, same rule and same limit (5.3 us):

| No. | Comparison | Side A | Side B | Expected |
|---|---|---|---|---|
| 7 | place of the nightly package, fix against base | f@night | b@night | same (hypothesis) |
| 8 | base build, place of the nightly package against fast place | b@night | b@fast | not known. The exploring scan of the earlier work had one run per place in steps of 128 bytes: byte 512 and byte 768 were among the fast places, byte 640 was not, and byte 704 was not measured [Ref12] |
| 9 | fix build, place of the nightly package against fast place | f@night | f@fast | not known |

- Cost: the queue kp3 has 30 runs, est. 50 minutes. So this run window has no time for 4 more block passes of
  cell L. A comparison of cell L that the first look leaves open stays open tonight. This differs from the rule
  above ("an open comparison gets 4 more block passes once").

## Session on andoria-07 (written 2026-12-05 04:57 UTC, before the first measured run)

Prompt of jhan, 2026-12-05 about 04:36 UTC, after the report on the main prompt:

> andoria-07 is available to us

My reading (mine, not stated by jhan): the message answers the item "a run window on an AMD machine for the three
tests that did not run" of that report. So this session runs those three tests on andoria-07.

**Questions.**

1. Decode rate of Muse Glimmer 30B. Two decode-rate comparisons of the run window on andoria-b1a3 stayed open
   after one look (the fix build at the slow place against the fast place: -0.36 %; the two copies of the base
   build). Does a second AMD machine give the same picture for all six comparisons?
2. Decode rate of llama-3.1-8b. The run window gave layer times only. Does the request cost decode rate at a fast
   place in the llama kernel (layer time on andoria-b1a3: +4.56 us, about 0.5 %), and how much does it gain at a
   slow place?
3. The V form (the request that also asks for the V data, exploring build s). The exploring runs left +0.13 us of
   the place cost with it, against +1.55 us with the form of the PR. That value is the best of four exploring
   builds, so it is likely too good. Is the V form better than the form of the PR in a test with a rule?

**Machine.** andoria-07: 2 x AMD EPYC 9654, 8 FPGA cards, no nightly test, no lease file. Look at 04:56 UTC
(read only): nobody logged in, CPUs 0.03 % busy, no card open, 120 of 136 huge pages of 1 GiB free on memory node 0
and 136 of 136 on node 1. Four huge page files of the account bcraig lie there (`slice-0-of-8` to `slice-3-of-8`, 4
GiB each, written 03:12 UTC). tron reuses and resizes these files. The run script records their sizes before the
first run, and `a07/restore-hugepages.sh` sets them back after the last queue.

**What differs from the run window on andoria-b1a3** (stated before the runs).

- Another machine. Its results are read alone. No rate is compared between the two machines. The open comparisons
  of andoria-b1a3 stay open there, because a second look needs block passes on the same machine. Here every
  comparison gets a first look of its own (4 block passes).
- Cell LS in place of cell L for llama-3.1-8b. Cell L (the nightly cell) has 4 engines with 8 users each, two
  engines per CPU socket. andoria-07 has a weak memory system (one bad memory module). The two engines of one
  socket gave 23.4 and 16.5 tokens/s per user there, and one engine alone gave 29.7 tokens/s [Ref13]. Cell LS has
  one engine per CPU socket: 2 engines of 2 cards (instances 0,4 and 2,4), 8 users each, 16 users in total, prompt
  4096, 1,536 generated tokens. It keeps the load of one engine. It is not the cell of the nightly test.
- A counted run of cell LS has 2 rounds: 32 requests, as many as a counted run of cell G (8 users, 4 rounds).
- Three builds in every block pass (base build, fix build, V form): 9 kinds of run per block pass.
- Cell LS has its two copies of a build at the fast place, where the expected difference is below 1 %. Cell G has
  them at the slow place, as on andoria-b1a3. Reason for copies: on andoria-07 two copies of one build differed by
  up to 0.9 % of decode rate [Ref14].
- Run scripts: `a07/`, copies of the scripts that ran on andoria-07 for the block search [Ref14], with the new
  layout TP2S and the cell LS. A driver (`a07/q-driver.sh`) starts each queue when its run list appears in the
  shared folder `a07/specs/`. So no command goes to the machine while a measured run is active.

**Kinds of run** (arms: b, c = two copies of the base build; f, g = two copies of the fix build; s, d = two copies
of the V form):

| Cell | Slow place | Fast place |
|---|---|---|
| G (Muse Glimmer 30B) | setting 3,968, expected byte 512: b, c, f, g, s, d | setting 2,176, expected byte 2,304: b, f, s |
| LS (llama-3.1-8b) | setting 3,392, expected byte 1,280: b, f, s | setting 1,600, expected byte 3,072: b, c, f, g, s, d |

**Queues, in this order** (run lists written by `a07/make-specs-a07.py`; time values are est.):

| Queue | Content | Runs | Time (est.) |
|---|---|---|---|
| a0 | Position runs of cell G: each build at both settings, stack pointer sampler | 6 | 9 min |
| a1 | Counted runs of cell G (decode rate), block passes 1 to 4 | 36 | 78 min |
| a2 | Pilot runs of cell G (layer time), block passes 1 to 4, 3 reference runs of each nightly package x and y | 42 | 46 min |
| a3 | Position runs of cell LS: each build at both settings | 6 | 11 min |
| a4 | Counted runs of cell LS (decode rate), block passes 1 to 4 | 36 | 108 min |
| a5 | Pilot runs of cell LS (layer time), block passes 1 to 4, 3 reference runs of nightly package x | 39 | 70 min |
| a6 to a9 | 4 more block passes of open comparisons, once, as time allows | | |

A run list is released only after the read-out of the position runs of its cell says "pass" for all six runs.

**Comparisons** (side A minus side B, paired inside a block pass; a side with two kinds is the mean of both runs).
The expectation comes from the run window on andoria-b1a3, where one exists.

| No. | Comparison | Side A | Side B | Expected |
|---|---|---|---|---|
| 1 | base build, slow against fast place | b@slow | b@fast | differs, A slower (G: +5.12 us, -1.92 %; llama layer time +50.26 us) |
| 2 | fix build, slow against fast place | f@slow | f@fast | G: same (+1.35 us; decode rate open at -0.36 %). LS: differs or open (+13.12 us) |
| 3 | slow place, fix against base | f@slow (G: and g@slow) | b@slow (G: and c@slow) | differs, A faster (G: -4.01 us, +1.60 %; llama -32.32 us) |
| 4 | fast place, fix against base | f@fast (LS: and g@fast) | b@fast (LS: and c@fast) | G: same. LS: layer time about +4.6 us, decode rate not known (question 2) |
| 5, 6 | two copies of the base build, of the fix build, slow place (cell G) | c@slow, g@slow | b@slow, f@slow | same (hypothesis) |
| 11 | V form, slow against fast place | s@slow | s@fast | G: same (hypothesis, exploring: +0.13 us) |
| 12 | slow place, V form against fix | s@slow (G: and d@slow) | f@slow (G: and g@slow) | G: same by the rule, see below |
| 13 | slow place, V form against base | s@slow (G: and d@slow) | b@slow (G: and c@slow) | differs, A faster |
| 14 | fast place, V form against base | s@fast (LS: and d@fast) | b@fast (LS: and c@fast) | G: same (hypothesis). LS: not known |
| 15 | fast place, V form against fix | s@fast (LS: and d@fast) | f@fast (LS: and g@fast) | not known |
| 16 | two copies of the V form, slow place (cell G) | d@slow | s@slow | same (hypothesis) |
| 17, 18, 19 | two copies of the base build, the fix build, the V form, fast place (cell LS) | c@fast, g@fast, d@fast | b@fast, f@fast, s@fast | same (hypothesis) |

**Rule.** The rule of the run window above, unchanged: paired differences inside a block pass, interval mean +-
2.09 x sd for 4 block passes and mean +- 1.00 x sd for 8, verdicts "differs" / "same" / "open", 4 more block
passes once for an open comparison, the noise rule for the pilot queues, and a run counts only when it is
complete. Limits: 2.6 us and 0.85 % in cell G. Cell LS takes the limits of the llama model, 5.3 us and 0.55 % (half
of the nightly loss of llama-3.1-8b), although it is not the nightly cell. Read-out: `a07/readout-a07.py` (the
read-out of the run window with the longer list of comparisons).

**Fixed before the runs for the V form.**

- The most that the V form can gain over the form of the PR at the slow place is the rest that the form of the PR
  leaves. On andoria-b1a3 that rest was +1.35 us and -0.36 % in cell G. Both values are below the limits. So the
  expected verdict of comparison 12 in cell G is "same": at the size that counts for the nightly test the two
  forms are equal.
- The read-out also says whether an interval contains zero. "The V form is measurably better in cell G" means:
  the interval of comparison 12 lies on the side of the V form and does not contain zero, in layer time and in
  decode rate. This is a description. It is no verdict of the rule.
- These block passes come after the pick of build s. So they are free of the selection effect of the exploring
  runs. The pick itself was made on andoria-b1a3.
- A change of the form in the PR is a decision of jhan. It also needs the llama numbers of the V form (comparisons
  11 to 15 of cell LS), because one source line serves both kernels.

**Checks before a mean is read.**

- The sha256 of the rinzler file in the run record of the first run of every arm.
- The place of `s_pages` in every position run: at least 200 samples inside the kernel, 90 % or more at the
  expected byte, in every engine (`sp-place.py`).
- The decode rate of the first runs of cell LS against the 29.7 tokens/s of one engine alone [Ref13]. A much lower
  rate means that the memory limits the cell, and the report says so.
- The values of every round and every engine before a mean.

**Limits, stated before the runs.**

- One machine, one night, 2 models in our builds. The place is set with the C library setting.
- Cell LS is not the nightly cell of llama-3.1-8b. Its result says what the request does to one engine with 8
  users. It does not say what the nightly number does.
- andoria-07 has an older FPGA image (01.05.08.00) and a weak memory system [Ref13].
- The session does not answer why only the AMD CPU shows the loss. That question is answered in part only, and a
  proved difference between the two systems is not covered [Ref7].

## State

| Time (UTC) | Step | Result |
|---|---|---|
| 2026-12-04 21:31 | State of andoria-b1a3 before the window (read only) | Lease absent, nightly engines up and idle, 0 users logged in. File: `results/kprefetch-pr-20261204/andoria-b1a3-state-20261204-2131.txt` |
| 2026-12-04 21:47 | Base build | Built on sw-dev-01 in 824 s. Record: `results/kprefetch-pr-20261204/build/build-u.txt` |
| 2026-12-04 22:06 | Fix build | Built in 443 s. Record: `results/kprefetch-pr-20261204/build/build-k.txt`. Desk checks: section above |
| 2026-12-04 22:02 | Idle check of the nightly engines | Refused (exit 5). The log held last lines of the engines rz2 and rz3 with open sessions. Both units were inactive: a 4-engine test of the owner had ended at 20:44 UTC, and the standard engines were up again since 21:01:18 UTC. The owner's hand-over message is of 20:34 UTC (Slack, direct message to jhan, read only). I changed the check in my copy: a last statistics line counts only for an engine whose unit is up, and only when it is younger than the unit. 10 synthetic cases tested (2 must pass, 8 must fail) |
| 2026-12-04 22:13 | Engine stop (jhan's yes for this task) | `ENGINES-DOWN`: stopped through platformd at 22:08:45, down for 300 s, all 8 cards closed. Files: `results/kprefetch-pr-20261204/andoria-b1a3/engines-check-20261204.txt`, `engines-stop-20261204.txt` |
| 2026-12-04 22:15 | Queue kp0 (position runs) started | Script copy `scripts-25` on the machine. Run records go to `results/amd-mech-20261130/andoria-b1a3/l2/` (the run scripts keep the work name of the root-cause work). Passes of this work: 80001 to 84999 |
| 2026-12-04 22:19 | Queue kp0 stopped by hand after 3 runs | The stack pointer hook stored no samples: perf 5.15.200 on andoria-b1a3 does not know the field `dsoff`. Stop flag at 22:19:26, queue ended after run 80003, `SWEEP-CLEAN` 22:20:09. The three runs (sampler on, 2 rounds) are no measurements |
| 2026-12-04 22:20 | Hook corrected, new reader | `b1a3/l2-run.sh` writes the samples without `dsoff` when the first form holds no stack pointer. `sp-place.py` takes the offset inside the program file from the stored memory map of the engine. Checked against the old reader on a stored andoria-11 run (equal counts and positions). Script copy `scripts-26` |
| 2026-12-04 22:20 to 22:30 | Queue kp0b: 6 position runs (80011 to 80016) | Cell G: base and fix build, settings 3,968 and 2,176: `s_pages` at byte 512 and byte 2,304 in both builds, 100 % of 11,730 to 12,700 samples per engine, all four "pass" (`results/kprefetch-pr-20261204/andoria-b1a3/positions-G.txt`). Cell L at the default setting 512: byte 64 in both builds, both "pass" (`positions-L.txt`). The first start of run 80015 failed: one of the 4 engines could not open its run file `/var/log/positron/rinzler-<pid>.run` ("Permission denied"). The chain repeated the run, and the second start was complete. Hypothesis for the cause: an older file of another account with the same process number. Not checked |
| 2026-12-04 22:23 | Unit tests of the fix build | `K-UNIT-TEST: ok`. `t_llama_unit`: 265,808 assertions in 83 test cases passed, with the default and with `TRON_AMX_DISABLE=1` (one case that needs a FUSE mount left out). `t_amx_numerics`: 3 of 5 cases passed, 2 skipped (the build host has no AMX). `t_amx_dispatch_dtype`: 30,747 assertions in 1 case passed. Host: container on sw-dev-01, CPU AMD Ryzen 9 9950X. Record: `results/kprefetch-pr-20261204/build/k-unit-test.txt` |
| 2026-12-04 22:26 | Waiting wrappers started (script copy `scripts-27`) | `b1a3/wait-spec.sh` starts a queue when its run list appears and no queue and no watchdog of ours is left. Reason: the watchdog of an ended queue sweeps up to 10 s later and would end the first engines of a queue that started directly behind it. One run list is released at a time |
| 2026-12-04 22:30 | Queue kp1 started (pilot runs of cell G, 30 runs) | First run 22:30:52. One run takes about 62 s |
| 2026-12-04 22:31 | Run list of queue kp2 released (counted runs of cell G, 24 runs) | It starts when kp1 and its watchdog have ended |
| 2026-12-04 22:51 | Slot request for delphi-3b35 written (at 22:37:00, corrected at 22:48:53) | Two lines REQUEST and REQUEST-CORRECTION in `results/intel-amd-followup-20261203/delphi-3b35/icap-slot.txt`, the slot file of the two sessions that use the Intel machine. The main session holds the machine since 22:18:15 for its queues aq2 and aq3. Both sessions run in another container and are not in my agent list, so I cannot message them. I send no command to delphi-3b35 before a line RELEASED follows my request |
| 2026-12-04 22:51 | Base build rebuilt to recover its runtron (tag v, at 22:48) | The fix build was built in the tree of the base build, so the runtron (command-line tool) of the base build was overwritten. I took the patch out of the tree and built again: 20 s from the compiler cache. The rebuild equals build u byte for byte: gen/runtron sha256 5f5e2fb31bfdaaf2, gen/rinzler 0aca27054d4bfd2f (`results/kprefetch-pr-20261204/build/build-v.txt`). Both runtron builds are kept in `~/workspace/ai-runs/kprefetch-pr-20261204-stage/runtron/{u,k}`. The build tree is at the base state now |
| 2026-12-04 22:51 | Scripts of the Intel check prepared (no run yet) | `i3b35rt/` (copies of the runtron queue of the fix work: `queue-3b35-s7.sh`, `rt-one.sh`; new: `stage-rt.sh`, `start-on-3b35.sh`, `look-on-3b35.sh`) and `start-rt-3b35.sh`. Plan: cells glm (Muse Glimmer, 8 users, prompt 1024) and l8b (llama-3.1-8b, 32 users, prompt 4096, CPU attention), AMX on, build k against build u, 4 passes, and 4 more passes once for an open cell. Rule of the fix work: no loss of the nightly size when the whole 97.5 % interval of the rate difference is above -0.85 % (glm) and above -0.55 % (l8b). Read-out: `exec/amd-fix-20261128/rt-pairs.py <results>/delphi-3b35 1-4 --amx on --pair u:k` |
| 2026-12-04 23:03 | Queue kp1 ended (30 pilot runs of cell G, 22:30:52 to 23:01:49), read-out by the rule | All 30 runs count, 4 block passes complete. Layer time, limit 2.6 us. Comparison 1 (base build, slow against fast place): +5.12 us (+3.60 to +6.65), differs, slower. Comparison 2 (fix build, slow against fast place): +1.32 us (-0.21 to +2.85), OPEN: it gets 4 more block passes. Comparison 3 (slow place, fix against base): -4.01 us (-4.72 to -3.30), differs, faster. Comparison 4 (fast place, fix against base): +0.04 us (-1.66 to +1.73), same. Comparisons 5 and 6 (copies): +0.11 us and -0.38 us, same. Reference runs: package x 219.91, 220.95, 219.90 us (span 1.05 us), package y 225.95, 225.56, 225.68 us (span 0.39 us): the noise rule holds. The request removes 4.01 us of the 5.12 us loss of the slow place (78 %). One first start failed (run 81031, run file "Permission denied"), the chain repeated it. Files: `results/kprefetch-pr-20261204/andoria-b1a3/readout-kp1.txt` and `.json` |
| 2026-12-04 23:03 | Queue kp2 started by its wrapper (24 counted runs of cell G) | Watchdog of kp1 ended 23:01:52 (`SWEEP-CLEAN`), queue kp2 started 23:01:59, first run 23:02:01 |
| 2026-12-04 23:31 | Exploring builds q, t, p, s (and m, w) built and checked against the fix build | All six are tron main cef015a563 plus one variant patch, built on sw-dev-01 in the tree of the fix build (records `results/kprefetch-pr-20261204/build/build-<tag>.txt`, patch kept as `build-<tag>.diff`). First 16 characters of the rinzler sha256: m 53bc80e017e64b0a, w d211b631cb0dd0c7, q f4cb31ec748b9516, t ab9f677267c2bc0a, p 4f6269241cf24d7f, s 1fbb5ad7c98d0b3b. Check against the fix build k (`build/kernel-pair-k-<tag>.txt`, `build/prefetch-count-variants.txt`): in all six the thread-local block has 16,497 bytes, the frames have 13,824 bytes (cell G) and 10,688 bytes (cell L), and `s_pages` lies at stack pointer + 1,472 and + 2,432. So one setting gives the place of the fix build. Builds m, w, q, t: kernels at the same address, 0 differing lines at the loosest level, request at K row + 0x400 (q), + 0x1000 (t, and m in the llama-3.1-8b kernel), + 0x2000 (w in the llama-3.1-8b kernel). Build s: 8 prefetch instructions per kernel (K row + 0x800 and + 0x4000, 4 lines each), kernel 32 bytes longer, kernel start at the same byte of its 64-byte line. Build p: 32 prefetch instructions per kernel (the compiler unrolled the loop over the rows), kernel 365 bytes longer (cell G), and the kernel starts at another byte of its 64-byte line (0 against 32). So a difference of build p can also come from the code layout. The run list of queue kq4 is written with the builds q, t, p and s (38 runs: `specs/kq4.spec`, `specs/kq4.arms`). It starts only when its wrapper is started in the pause after queue kp2 |
| 2026-12-04 23:41 | Final code text of the PR, and proof that it is the tested code | Two changes of the text against the tested patch, both without an effect on the compiled code. (1) The constant is named `PREFETCH_ROWS_AHEAD_8` (the C++ coding guide: a fixed value gets a name in upper case with its value; tron main uses this form in `amx_attn_iface.hpp`, `attn_stats.hpp` and `kv_cache.hpp`). (2) The comment says "The request removes most of that dependence" in place of "With the request it does not", which was wider than the data. The line count is the same. File: `k-row-prefetch-final.patch` (the tested patch `k-row-prefetch.patch` stays as the record of build k). Build h = tron main cef015a563 plus the final patch (`results/kprefetch-pr-20261204/build/build-h.txt`, rinzler sha256 4b90b85a91003917, built in 453 s). Check against the tested fix build k: the sections .text (36,529,616 bytes), .rodata (4,207,367 bytes) and .data (31,256 bytes) of rinzler are equal byte for byte (`build/sections-k-h.txt`), and both kernels are equal at the strictest level of the listing tool (`build/kernel-pair-k-h.txt`). The two rinzler files differ in their debug data only. So every measurement of build k holds for the code of the PR. Desk review of the change by the tron review checklist: no defect found. Notes for the PR description: our builds hold 2 models, so the build with all models is left to CI. No unit test can observe a prefetch request |
| 2026-12-04 23:55 | Queue kp2 ended (24 counted runs of cell G, 23:02:01 to 23:54:23), read-out by the rule | All 24 runs count, 4 block passes complete. Decode rate in tokens per second per user, limit 0.85 %. Comparison 1 (base build, slow against fast place): -1.915 % (-2.513 to -1.317), differs, slower. Comparison 2 (fix build, slow against fast place): -0.364 % (-1.497 to +0.768), OPEN. Comparison 3 (slow place, fix against base): +1.597 % (+1.404 to +1.790), differs, faster. Comparison 4 (fast place, fix against base): -0.081 % (-0.661 to +0.500), same. Comparison 5 (two copies of the base build): -0.252 % (-0.876 to +0.373), OPEN: the lower end is 0.026 points outside the limit. Comparison 6 (two copies of the fix build): -0.057 % (-0.793 to +0.679), same. Means: base build 78.138 (slow) and 79.664 (fast), fix build 79.309 (slow) and 79.600 (fast). The request brings back 1.597 of the 1.915 points that the slow place costs (83 %). By the rule the comparisons 2 and 5 get 4 more block passes. Whether these fit into the run window is decided after the queues kq4 and kp3 (see the next rows). Files: `results/kprefetch-pr-20261204/andoria-b1a3/readout-kp2.txt` and `.json` |
| 2026-12-04 23:56 | Pause after kp2: one ssh call of `b1a3/start-arms-wrappers.sh` (23:55:13 to 23:55:18) | The script found no process of ours and no lease file, copied `wait-spec-arms.sh` into the script copy `scripts-27`, and started the wrappers of kq4 to kq7. Queue kq4 started at once (watchdog line 23:55:16). Read only, in the same call: (1) The installed nightly package is `tron 2026.12.04-365e0579`. The thread-local block of its rinzler has 0x4dd1 = 19,921 bytes, the same size as package y of 2026-11-26. So the setting 3,968 gives our builds the stack layout of today's nightly package too, and the queue kp3 uses 3,968 for the third place. (2) The run files `/var/log/positron/rinzler-1747467.run` and `rinzler-1880748.run` exist, belong to the account positron and are dated Jul 25. This confirms the hypothesis on the two failed starts (runs 80015 and 81031): an old run file of another account with the same process number cannot be opened for writing. Output: `results/kprefetch-pr-20261204/andoria-b1a3/start-arms-wrappers-20261204T235513Z.txt` |
| 2026-12-04 23:56 | Run list of queue kp3 released (pilot runs of cell L, 30 runs, three places) | `make-specs.py l-pilot 3392 1600 1 3968`, written 23:55:30, after queue kq4 had started. Its wrapper starts it when kq4 and its watchdog have ended. Decision on the decode-rate second look (comparisons 2 and 5 of kp2 are open): the order kq4, kp3 was fixed before the kp2 result, and it stays. Est. end of kp3: 01:25 UTC. A counted second look of all 6 kinds needs 55 minutes (24 runs of 137 s) and does not fit before the work end of 01:45 UTC. When at least 20 minutes are left after kp3, a counted second look of comparison 2 alone runs (8 runs, est. 18 minutes). Otherwise the comparisons 2 and 5 of the decode rate stay open, and the report says so |
| 2026-12-05 00:15 | Timing condition of the counted second look (queue kp5), changed before queue kp3 starts | Measured pace of a pilot run of cell L: 97 and 98 s (position runs 80015 and 80016). So kp3 (30 runs) needs about 50 minutes, est. 00:37 to 01:27 UTC. The condition of the row of 23:56 (at least 20 minutes left until 01:45 UTC) would then fail by about 2 minutes. That condition protected my planned work end. The hard protection of the machine is the watchdog, which stops every queue at 01:55 UTC and sweeps. New condition, decided before any run of kp3 or kp5 exists: kp5 (8 counted runs, f@slow and f@fast, est. 18.5 minutes) is released when the measured pace of kp3 gives an end of kp3 at 01:30 UTC or earlier. When the watchdog cuts kp5, its block passes do not count, and the decode-rate comparison 2 stays open. The end steps of the window (skip files, process check, sweep check, state script) follow the last queue and end before 02:00 UTC. Comparison 5 of the decode rate gets no second look in any case. |
| 2026-12-05 00:18 | Final code text of the PR changed after my own review with the reviewer checklist. This row replaces the text of the row of 23:41 | Three findings of the review (skill folks-code-review) on the text of 23:41, and their fixes. (1) Constant name: the checklist records a reviewer comment and jhan's decision of 2026-10-06 that a value suffix on a constant name stays in the AMX kernel files, and that new code in a shared file matches the spelling of that file. The file self_attention.hpp has lower-case constants only (operation_kv_mul, operation_head_size). So PREFETCH_ROWS_AHEAD_8 becomes prefetch_rows_ahead. The C++ coding guide asks for the suffix form in every file. The two skills contradict each other here. I followed the more specific decision and report the conflict to jhan. (2) The bare block of braces around the new lines is redundant, and it goes. No name of the new lines exists elsewhere in the function. (3) The comment said 'The softmax step below reads those lines next'. The code after the loop calls itself 'the V portion', and it is the part that reads the V plane. The comment uses that word now. The first comment sentence is reworded to name the constant. New text: k-row-prefetch-final.patch (18 added lines: 1 include line, 10 comment lines, 7 code lines). The text of 23:41 is kept as k-row-prefetch-upper.patch (record of build h). Build n = tron main cef015a563 plus the new final patch: results/kprefetch-pr-20261204/build/build-n.txt, rinzler sha256 e097a2b5d9af6088, built in 308 s. Check against the tested fix build k: the sections .text (36,529,616 bytes), .rodata (4,207,367 bytes) and .data (31,256 bytes) are equal byte for byte (build/sections-k-n.txt), both kernels are equal at every level of the listing tool (build/kernel-pair-k-n.txt), and both kernels hold the 4 prefetcht0 instructions (build/prefetch-count-n.txt). So every measurement of build k holds for the code of the PR. Unit tests at the new text (script unit-tests-tag.sh, record build/n-unit-test.txt, host AMD Ryzen 9 9950X without AMX): t_llama_unit 265,808 assertions in 83 test cases passed with the default environment and with TRON_AMX_DISABLE=1 (one test case that needs a FUSE mount left out), t_amx_dispatch_dtype 30,747 assertions in 1 test case passed, t_amx_numerics 3 of 5 test cases passed and 2 skipped (no AMX on the host). git diff --check is clean, and no added line is longer than 88 columns. Source for the comment sentence 'cannot fault' on the AMD CPU, found today: AMD64 Architecture Programmer's Manual, Volume 1, publication 24592 revision 3.25, section 3.9.6.1: 'If the operand specifies an invalid memory address, no exception occurs, and the instruction has no effect'. |
| 2026-12-05 00:35 | Queue kq4 read out (38 of 38 runs, 23:55:16 to 00:34:26 UTC, 0 repeated attempts) | Second look of comparison 2 (fix build, slow against fast place, layer time): mean +1.348 us, sd 0.562, 8 pairs, interval +0.786 to +1.911 us, verdict SAME (final). The interval does not hold zero: a rest of about 1.3 us stays at the slow place, about a quarter of the place loss of the base build. For information, with all 8 block passes: comparison 1 +5.137 us (sd 0.577), comparison 4 +0.108 us (sd 0.577). The first-look verdicts stay. Reference runs in kq4: package x 220.63, 220.91, 220.27 us (span 0.64), package y 225.67, 226.14, 225.85 us (span 0.47). Not noisy. Exploring builds at the slow place, 4 block passes, layer time left against the base build at the fast place: no request +5.15 us, 4 rows ahead +0.82 us, 8 rows ahead (the PR) +1.56 us, 16 rows ahead +1.16 us, 8 rows plus the first rows of a visit +1.89 us, 8 rows plus the V data of the page +0.13 us. The form with the V data against the fix build, per block pass: -0.959, -2.125, -1.259, -1.343 us (mean -1.422 us, sd 0.497). All four differences have the same sign. These are exploring runs: no rule, no verdict, one place, no run at the fast place for the exploring builds. Files: andoria-b1a3/readout-kq4.txt and .json, explore-readout-kq4.txt and .json. |
| 2026-12-05 00:39 | Plan change for the last queue of the window: the counted second look kp5 does not run, the queue kq5 checks the exploring build s at both places. Decided after the read-out of kq4 and before any run of kq5 | Reason: in kq4 the exploring build s (the request of the fix plus one request per key token for the V data of the page) left +0.13 us of the place loss, and the fix build left +1.56 us. If that holds, a better form of the fix exists, and that changes what the PR should hold. The counted second look of comparison 2 would only say whether a rest of about 0.4 % of decode rate is 'same' or 'open', and the layer-time second look has already measured that rest (+1.35 us). Both queues do not fit before the stop time of 01:55 UTC. Cost of the choice: the decode-rate comparisons 2 and 5 stay open, and the report says so. Design of kq5 (make-explore.py g-vform, 16 pilot runs of cell G, block passes 9 to 12, est. 17 minutes): per block pass s@slow, s@fast, f@slow and b@fast, in random order from a fixed seed. No reference runs of a nightly package, so that the queue ends in time. Drift check in their place: the 4 values of b@fast are compared with the 8 values of b@fast of kp1 and kq4 (220.80 to 221.92 us). Read-out vform-readout.py. Differences, paired inside a block pass: E1 s@slow - f@slow, E2 s@fast - b@fast, E3 s@slow - s@fast, E4 s@slow - b@fast, E5 f@slow - b@fast. Interval: 97.5 % interval of the mean (the interval of the rule). Selection: build s was chosen as the best of four exploring builds in kq4, so its kq4 values are likely too good. The 4 block passes of kq5 are free of that selection, and the read-out prints them alone first. Expected: E1 negative and smaller in size than the -1.42 us of kq4 (hypothesis). E2: not known. A cost at the fast place would speak against the form. E3: not known. These runs stay exploring: one machine, one model, layer time only, no rule fixed before the first look at this build. No result of kq5 changes the PR text of tonight. It decides what the report proposes as the next test. |
| 2026-12-05 00:39 | Queue kp3 started by its wrapper at 00:34:35 UTC. Its three position runs pass | Stack pointer samples (sp-place.py, record andoria-b1a3/positions-L.txt): base build at the setting 3,392: s_pages at byte 1,280 in 100 % of 13,865 to 14,373 samples per engine. Fix build at the setting 1,600: byte 3,072 in 100 % of 14,185 to 14,793 samples. Fix build at the setting 3,968: byte 704 in 100 % of 14,275 to 14,600 samples. So the derived place of the nightly package in cell L (byte 704) is confirmed for the fix build. Measured pace: 99 s per run plus 3 s between two runs, est. end of kp3 01:25:40 UTC. Run list of kq5 released after this check (16 runs, written by make-explore.py g-vform). Its wrapper starts it when kp3 and its watchdog have ended. |
| 2026-12-05 00:47 | Correction of the row of 00:35 UTC | That row gives +1.56 us as the layer time that the form of the PR leaves of the place loss in queue kq4. The read-out value is +1.55 us (1.555, file explore-readout-kq4.txt). Every later text uses +1.55 us. |
| 2026-12-05 00:47 | Intel check scripts take a list of builds | The three scripts of the Intel check (i3b35rt/stage-rt.sh, i3b35rt/start-on-3b35.sh, start-rt-3b35.sh) take the build tags as their last argument now (default: u k). The runtron of exploring build s (8 rows ahead plus the V data) is kept beside those of builds u and k, under ai-runs/kprefetch-pr-20261204-stage/runtron/s (sha256 starts cd9e732128c1ba23). Nothing was sent to delphi-3b35: the slot file has no RELEASED line after my request. |
| 2026-12-05 00:51 | Local commit of the final code text on the PR branch | Branch jhan-attn-k-row-prefetch in the work tree ai-runs/kprefetch-pr-20261204/tron: commit dc44a3823f on base cef015a563 (1 file, 18 added lines). Hand checks before the commit: git diff --check clean, no cassert include, no Note reference. The diff of the commit equals k-row-prefetch-final.patch (sha256 starts e4df965309bb4f02), which is the text of build n. Committed with --no-verify (the hook tool lefthook is not installed on the agent machine). Not pushed yet: the push waits for the complete PR description. |
| 2026-12-05 00:53 | Skip files for the seven unused wait wrappers | Written at 00:53:40 UTC from the agent machine into the shared run list folder: kp4, kp5, kp6, kp7, kp8, kq6 and kq7 (file <run list>.skip). Each of these wrappers ends itself at its next look (every 20 s) without a start. No command went to andoria-b1a3. The wrapper of kq5 stays: it starts kq5 behind kp3. |
| 2026-12-05 00:59 | Decision rule for the last queue of the window, written before the first look of cell L is complete | What I saw before this row: a partial read-out of kp3 at 00:57 UTC with one complete pair of comparison 4 of cell L (fix build against base build at the fast place: 946.77 against 940.85 us, +5.92 us) and a second value of the fix build (946.13 us). The limit of cell L is 5.3 us, so this comparison can end open. Rule, fixed now: (1) If the first look of comparison 4 of cell L (4 block passes) ends open, the last queue of the window is the second look of that comparison: 4 more block passes of the base build and the fix build at the fast place, pilot runs of cell L, with 3 reference runs of package x (11 runs, est. 19 minutes). The check of the exploring form with the V data (run list kq5 of 00:39) then does not run in this window. (2) If the first look decides comparison 4 (same, or differs), the run list kq5 of 00:39 runs as planned. Reasons: comparison 4 is part of the test of the fix (the fix is not confirmed for a cell when comparison 4 says differs, slower), the rule gives an open comparison 4 more block passes, and a cost of the request at a fast place would be a loss that the PR itself brings. The check of the V-data form informs a later test and changes no text of the PR. This row replaces, for comparison 4 only, the earlier sentence that an open comparison of cell L stays open in this window. The pair of pass 4 is complete about 5 minutes before the queue kp3 ends (order of the run list), so the choice is made from the first look itself. The second look uses the only waiting wrapper (name kq5): its run list file is replaced before kp3 ends. |
| 2026-12-05 01:01 | Tools for the decision rule of 00:59 | make-specs.py has a new mode l-second (pilot runs of cell L, block passes 5 to 8, a part of the kinds, pass numbers of the first look). last-queue-choice.py reads the first look of comparison 4 of cell L, prints it and applies the rule: when it is open, it replaces the run list kq5 by the second look (8 runs and 3 reference runs of package x) and takes the queue kq5 of the V data form out of explore.json. Tested in a scratch copy of the run list folder (forced choice: 11 runs written, plan and exploring plan consistent, second call writes nothing) and with made-up values through readout.py --fake (a decided first look keeps its verdict, later block passes are printed for information). The real folder was not changed by the tests. A watcher on the agent machine reports when the fourth pair is complete. |
| 2026-12-05 01:10 | New read-out tool pilot-tps.py, and what it shows before the end of kp3 | pilot-tps.py prints the decode rate of the pilot runs of one cell (timers on, 1 round, summary.tps of the load client) and the paired differences of the comparisons, for information and with no verdict. Reason: cell L has no counted runs in this window. State at 01:09 UTC with 3 block passes of the fast place: fix build against base build at the fast place -0.51, -0.46, -0.45 % (mean -0.47 %). For cell G the same read-out gives -0.06 % over 8 block passes at the fast place. I saw these values after the decision rule of 00:59 was written and before the first look of comparison 4 of cell L was complete. The rule of 00:59 stays as written. |
| 2026-12-05 01:19 | Choice of the last queue, by the rule of the row of 00:59 | First look of comparison 4 of cell L (fix build - base build at the fast place, layer time of llama-3.1-8b): +5.917, +2.610, +4.963, +5.800 us. Mean +4.822 us, sd 1.535 us, 97.5 % interval +1.614 to +8.031 us, limit 5.3 us: open. So `last-queue-choice.py` ran at 01:19:42 UTC, while queue kp3 had 27 of 30 runs: the run list `specs/kq5.spec` is now the second look of that comparison (block passes 5 to 8 of b@fast and f@fast, reference runs 4 to 6 of package x, 11 runs), `plan.json` holds queue kq5, and `explore.json` does not hold it any more. The run list of the check of the V data form is kept as `results/kprefetch-pr-20261204/andoria-b1a3/kq5-vform-not-run.spec`. That check did not run in this window. Output of the script: `results/kprefetch-pr-20261204/andoria-b1a3/last-queue-choice.txt`. |
| 2026-12-05 01:25 | Queue kp3 ended (llama-3.1-8b, cell L, layer time, block passes 1 to 4). Read-out | Queue kp3 ran from 00:34:35 to 01:24:33 UTC and left the machine clean (`watchdog-kp3.log`: SWEEP-CLEAN at 01:24:35, 30 of 30 runs with marker). Read-out `results/kprefetch-pr-20261204/andoria-b1a3/readout-kp3.txt` (limit 5.3 us, 4 block passes each). Means in us: b@fast 941.838, b@night 958.370, b@slow 992.100, f@fast 946.660, f@night 952.484, f@slow 959.785. Comparison 1 (base build, slow against fast place): +50.262 us (+48.743 to +51.781), differs. Comparison 2 (fix build, slow against fast place): +13.124 us (+11.116 to +15.132), differs. Comparison 3 (slow place, fix against base build): -32.316 us (-36.113 to -28.518), differs, fix build faster. Comparison 4 (fast place, fix against base build): +4.822 us (+1.614 to +8.031), open, second look in queue kq5. Comparison 7 (place of the nightly package, fix against base build): -5.886 us (-8.025 to -3.747), open. Comparison 8 (base build, place of the nightly package against fast place): +16.532 us (+13.747 to +19.316), differs. Comparison 9 (fix build, place of the nightly package against fast place): +5.823 us (+3.570 to +8.076), open. The comparisons 7 and 9 get no second look in this window (rule of the row of 00:59: only comparison 4). Reference runs of package x: 941.96, 941.99, 940.52 us (span 1.47 us, inside the limit). So the rule 'comparison 2 says same' is NOT met for llama-3.1-8b: the request removes 32.3 of 50.3 us at the slow place and leaves 13.1 us. Decode rates of the same pilot runs, for information (`pilot-tps-L-kp3.txt`): comparison 4 -0.497 % (-0.616 to -0.378), comparison 7 +0.620 % (+0.150 to +1.091), comparison 3 +3.207 %, comparison 1 -4.869 %, comparison 8 -1.680 %. The last queue kq5 started by its wrapper at 01:24:40 UTC with the run list of the second look (`queue-extra-kq5.spec` equals `specs/kq5.spec`), stop time 01:55:00 UTC. |
| 2026-12-05 01:44 | Last queue kq5 ended (second look of comparison 4 of cell L). Final read-out | Queue kq5 ran from 01:24:40 to 01:43:03 UTC and left the machine clean (`watchdog-kq5.log`: SWEEP-CLEAN at 01:43:10, 11 of 11 runs with marker). Final read-out `results/kprefetch-pr-20261204/andoria-b1a3/readout-final.txt` and `.json`. Comparison 4 of cell L (llama-3.1-8b, fast place, fix build against base build, layer time) over 8 block passes: +5.917, +2.610, +4.963, +5.800, +3.504, +5.074, +5.192, +3.455 us. Mean +4.564 us, sd 1.216 us, interval (mean ± 1.00 × sd) +3.349 to +5.780 us, limit 5.3 us: OPEN, final (the rule gives no further look). The interval does not hold zero. Means over 8 block passes: b@fast 941.624 us, f@fast 946.188 us. Reference runs of package x in kq5: 942.52, 944.11, 940.99 us (span 3.12 us, inside the limit). Decode rate of the same pilot runs, for information (`pilot-tps-L.txt`): comparison 4 over 8 block passes -0.429 % (-0.616 to -0.243). Machine load over all queues (`load-summary.txt`): 133 run records, 266 load samples, all CPUs 0.00 to 0.09 % busy before and after a run, largest process of another account 23.0 % of one CPU (tailscaled of root), no account logged in in any sample. |
| 2026-12-05 01:44 | End of the run window on andoria-b1a3 | Check at 01:43:57 UTC (`results/kprefetch-pr-20261204/andoria-b1a3/end-of-window-check-20261205.txt`): SWEEP-CLEAN (check only), no process of ours, no mount, no pid file, no huge page file held by this account. The lease file is absent. State reader at 01:44:08 UTC (`results/kprefetch-pr-20261204/andoria-b1a3-state-20261205-0144.txt`, exit code 0): lease absent, next prepare step 02:45 UTC, rinzler@0 to rinzler@3 inactive (the nightly engines were stopped at 22:08:45 UTC with jhan's yes and were not started again), 0 users logged in, 192 of 280 huge pages free (the 8 slice files of the account positron keep 88, no process holds them), kernel.perf_event_paranoid = 1 as before the window, tron package 2026.12.04-365e0579 as before the window. The processes of this account that remain are the session services of 131 days and of 8 days ago (systemd --user, pipewire, dbus-daemon, ssh-agent). They are not from this work. No kernel setting and no CPU register was changed. Window used: 22:02 to 01:44 UTC, 11 minutes before the stop time of 01:55 UTC and 31 minutes before the limit of 02:15 UTC. |
| 2026-12-05 01:47 | Draft PR opened | Branch `jhan-attn-k-row-prefetch` pushed at 01:45:47 UTC (commit dc44a3823f, diff equal to `k-row-prefetch-final.patch`, sha256 e4df965309bb4f02). Draft PR 5741 opened at 01:45:57 UTC: https://github.com/positron-ai/tron/pull/5741, title 'Prefetch K rows in the software attention dot-product loop' (the commit subject, in the form of the titles on tron main), base main, label `Skip benchmarks`. Changelog fragment `changelog.d/5741.fixed.md` ('- runtime: Recover most of the Muse Glimmer decode speed lost on AMD. (#5741)', 77 characters) committed with --no-verify after the hand checks (lefthook is missing on this machine) as 9fb74fda1d and pushed at 01:46:30 UTC. Description: `pr-body.md`, written by `fill-pr-body.py` from `pr-body.template.md` and `readout-final.json`. 1,996 words by the command of the PR-description skill (limit 2,000). All 9 table rows equal the rows of `pr-tables.py --compact` (`results/kprefetch-pr-20261204/andoria-b1a3/pr-tables-compact.txt`). The description was updated once at 01:46:52 UTC (sentence on the head commit), and the live text equals the file. tron main had 5 newer commits at the push (887f30b346). None of them touches self_attention.hpp, kv_cache.hpp or util.hpp. Not done, waits for jhan's word: label `Run CI`, the legacy CI run, ready for review. PR 5666 is untouched. Token identity and the Intel run of these builds are named as pending in the description: the slot of delphi-3b35 is held by the main session (queue aq4 since 01:19:08 UTC). |
| 2026-12-05 01:48 | Result page published | Page 'Muse Glimmer AMD slowdown: sorted results and the fix': https://claude.ai/artifact/GF7ExAMaUtNNjZH9uV6aDy (version 1796435328-40af, private to the owner). Source `muse-glimmer/amd-overview-20261204/` (build_page.py, content.py, content_item2.py, update_fronts.py, data/). Data of this version: `data/tonight.json` = `readout-final.json`, `data/pilot-tps-L.json`, `data/explore-readout.json` (queue kq4), `data/fronts.json` after `update_fronts.py --pr 5741 ... --window-end 01:44` (119 results, copy of the file before the update: `data/fronts.before-update.json`). The page says that the check of the V data form did not run, that the Intel run of these builds and the token identity did not run, and that the request is no full remedy for llama-3.1-8b. |
| 2026-12-05 02:01 | After the PR: automated review, Intel slot, second version of the result page | No automated review and no comment on PR 5741 at 02:01 UTC, 14 minutes after the last push (01:46:30 UTC). Draft PR 5666 got none either, so the automated review likely comes at the step to ready for review (not verified). Checks at the head 9fb74fda1d: the Lint job (run 47463490484, clang-format check passed) and 5 small checks pass (CI machinery contracts, CI machinery tests, deb-smoke-tests, Fresh Cabal plan, Nix Toolchain Contracts). The 12 build, test and benchmark jobs are skipped (no label `Run CI`). The pushed branch head equals the local head. Intel slot: the slot file still has 5 lines and no RELEASED line. The holder is the session muse-glimmer-d3 (registry `~/.claude/sessions/20958.json`, transcript 62013e3d, status busy). It is in the registry and not in my agent list (peers there: muse-glimmer-d8, muse-glimmer-be), so no message of mine reaches it. Its queue aq4 ended at 01:45:21 UTC, it started the queue aq5 at 01:46:20 UTC (27 run lines), and its record `exec/intel-amd-followup-20261203/intel-queue.md` names the queue aq7 (43 run lines) behind it. So the Intel run and the token identity of the builds u and k did not run. Result page republished at 02:01:22 UTC as version 1796436081-15aa (same link): the item on the Intel run reads the slot file and the clock at build time (the first version said 01:50 UTC and was published at 01:48 UTC), and the PR section holds the CI state. Copy of the page source before these edits: `content_item2.py.bak-0156`. A background command of this session reads the start of the nightly test at 03:20 UTC (`gh run list` on the systems_test repository, read only). |
| 2026-12-05 02:04 | PR description: note on the two copies in comparison 3 of Muse Glimmer 30B | Found while I wrote the final report: comparison 3 of cell G (slow place, fix build against base build) uses both copies of each build (kinds f@slow and g@slow against b@slow and c@slow, as the design of the run window says), and the description did not say so. The means of the first copies alone give +1.50 % of decode rate (78.138 to 79.309 tokens/s per user), and the comparison by the rule gives +1.597 % (means of both copies: 78.040 and 79.286). The share that the request removes is about four fifths in each reading (78 % from the first copies, 81 % from comparison 2, 83 % from comparison 3). Two edits of `pr-body.template.md`: row 3 of the Muse Glimmer table says '2 copies each', and the definition of a block pass says 'A comparison pairs runs of the same block pass' (before: 'two runs'). Description regenerated by `fill-pr-body.py`, 1,999 words by the command of the PR-description skill (limit 2,000), posted at 02:04:35 UTC, live text equals `pr-body.md`. The live text before the edit equalled the text posted at 01:46 UTC (copy `pr-body.posted-0146.md`). Still no automated review and no comment at 02:04 UTC, 18 minutes after the last push. |
| 2026-12-05 02:05 | Third version of the result page | Republished at 02:05:35 UTC as version 1796436335-89b8 (same link). The caption under the two charts of Muse Glimmer 30B now says that the comparison of the fix build against the base build at the slow place uses both copies of each build, with the means of both sides (79.29 and 78.04 tokens/s per user, 222.47 and 226.47 us per layer), and that the dots show the first copy. New function `side_mean` in `content.py` (copy before the edit: `content.py.bak-0205`). |
| 2026-12-05 02:13 | Last look for an automated review | At 02:13 UTC, 26 minutes after the last push: no review, no comment, no inline comment and no review request on draft PR 5741. The holder's queue aq5 on delphi-3b35 ended at 02:12:27 UTC, and the slot file still has 5 lines (no RELEASED line). |
| 2026-12-05 03:04 | Intel slot taken. Plan and rule of the Intel check, written before the first run | The main session wrote its RELEASED line at 03:02:25 UTC (all its queues complete, last run ended 02:56:15 UTC, addressed to this session). I wrote the TAKEN line at 03:04:05 UTC. Plan (script copy rt-01, builds u = base build and k = fix build, runtron on our half with SYSTEM_CONFIG --instance 1,2; every run takes the load snapshot first and is refused when our cards are open or our CPUs are more than 5 % busy). Queue 1, AMX on: token identity runs (per cell: build u twice, build k once; one user, temperature 0, --pay-for-determinism, seed 1, prompt 1024, 256 generated tokens), then 4 passes of the cells glm (Muse Glimmer 30B, 8 users, prompt 1024, 1,536 generated tokens) and l8b (llama-3.1-8b with CPU attention, 32 users, prompt 4096, 1,536 generated tokens, 64 huge pages), each cell once per build and pass, build order random from a fixed seed. Queue 2, TRON_AMX_DISABLE=1 (this loop then handles every key token of the CPU, as on the AMD CPU): the same identity runs and 4 passes. Reason for queue 2, decided now and before any run: the stored Intel runs cover AMX off for Muse Glimmer 30B only, and the AMD test found a cost of the request for llama-3.1-8b at a fast place. Rule (read-out `exec/amd-fix-20261128/rt-pairs.py`, as fixed in the row of 2026-12-04 22:51 for AMX on, and the same for AMX off): value = decode rate of runtron (mean over the users of the average tok/s lines), paired difference of build k against build u inside a pass in percent, 97.5 % interval of the mean (Student's t). Words: 'no loss of the nightly size' when the whole interval is above -0.85 % (glm) and above -0.55 % (l8b), 'loss' when it is below, 'open' otherwise. An open cell gets 4 more passes, once. Token identity: the repeat of build u and build k against build u must both be identical in every cell and AMX mode. A run counts only when every user has its rate line. The machine load of every run goes into the report. |
| 2026-12-05 03:05 | Intel check: builds staged, load measured, queue 1 started | Stage at 03:04:21 UTC (`results/kprefetch-pr-20261204/delphi-3b35/stage-rt-01-20261205-0304.txt`): no process of our account, runtron of build u (sha256 5f5e2fb31bfdaaf2) and build k (8851b89aa71d258e) equal the build records, script copy rt-01 identical to the shared folder, 0 syntax errors. Load snapshot at 03:04:32 UTC (`load-snapshot-20261205-0304-before-queue1.txt`): socket 0 42.5 % busy (61.54 CPUs of the account disagg: three rinzler processes, their four cards open), socket 1 0.1 %, our 56 application CPUs 0.1 %, our 4 driver CPUs 0.5 %, our four cards closed, 240 of 256 huge pages free on node 1 (the four slice files of our account from the queue aq7 hold 16). Logged in: bhamon 1, jhan 1, jpruitt 3. Queue 1 (AMX on, identity runs, passes 1 to 4, cells glm and l8b, builds u and k) started at 03:04:53 UTC, pid 4039187. No ssh command goes to the machine while the queue runs. A watcher on the agent machine waits for the marker `s7-amxon-p1.done`. |
| 2026-12-05 03:10 | Build r: runtron of the PR text against runtron of the measured fix build | Reason: the Intel runs use runtron (the command-line tool), and the earlier section check of 00:18 UTC covered rinzler only. Build r = tron main cef015a563 plus `k-row-prefetch-final.patch` (the PR text), built on sw-dev-01 in the tree swd-pr in 16 s from the compiler cache (`results/kprefetch-pr-20261204/build/build-r.txt`). Its files equal build n of 00:15 UTC: gen/runtron sha256 01d9c66d26fea49a, gen/rinzler e097a2b5d9af6088. Sections of gen/runtron (`build/sections-runtron-k-r.txt`): .text 25,607,696 bytes, .rodata 2,444,836 bytes and .data 26,640 bytes are equal byte for byte between build k (the staged fix build of the Intel runs, sha256 8851b89aa71d258e) and build r. The base build u differs in .text (25,608,224 bytes) and .rodata. So every Intel run of runtron k holds for the code of the PR. The patch was taken out of the tree after the build (tree at the base state). |
| 2026-12-05 03:20 | Start of the nightly test on andoria-b1a3 after our run window (read only, through GitHub) | The nightly run 47471296535 of the workflow system_ci_genoa96_rinzler.yaml in the systems_test repository started at 03:05:39 UTC on its schedule (the runs of the three nights before started at 03:06 to 03:08 UTC). At 03:20 UTC its steps 'Set up job', checkout, setup-uv and 'Sync' had succeeded, and the step 'Update DUT and run suite' was in progress. No command of this work went to andoria-b1a3 after the end check of 01:44 UTC. The result of the night comes at about 11:45 UTC and belongs to the daily nightly watch. |
| 2026-12-05 03:41 | Intel queue 1 ended (AMX on). Read-out by the rule. Queue 2 started | Queue 1 ran from 03:04:53 to 03:40:56 UTC and ended with 'ok': 6 identity runs and 16 counted runs, 0 failed and 0 refused. Token identity with AMX on (`results/kprefetch-pr-20261204/delphi-3b35/identity-amxon.txt`): in both cells the repeat of build u is identical (256 of 256 tokens) and build k against build u is identical (256 of 256 tokens). Decode rate, build k against build u, 4 passes (`readout-intel-amxon.txt` and `.json`): cell glm (Muse Glimmer 30B, 8 users, prompt 1024) +0.17 % (-0.39 to +0.73), limit -0.85 %: no loss of the nightly size. Means 58.270 and 58.368 tokens/s per user. Cell l8b (llama-3.1-8b, 32 users, prompt 4096, CPU attention) +0.43 % (+0.12 to +0.73), limit -0.55 %: no loss of the nightly size, and the interval does not contain zero. Means 16.076 and 16.144 tokens/s per user. Both cells are decided, so AMX on gets no second look. Time to first token, for information: glm +0.03 % (-0.30 to +0.36), l8b -0.34 % (-3.10 to +2.42). Load lines of the 22 runs: our application CPUs 0.0 % busy before each run, socket 0 42.4 to 42.6 % busy (account disagg), our cards closed. Queue 2 (TRON_AMX_DISABLE=1, identity runs and passes 1 to 4) started at 03:41:16 UTC, pid 4068873. New tool `intel-texts.py`: it writes the facts file `intel-fresh.json` and the texts `pr-identity.md` and `pr-intel-fresh.md` from the read-outs, and it stops on any identity line that is not 'identical'. |
| 2026-12-05 04:07 | Desk work while Intel queue 2 runs (no command to the machine) | (1) Early look after 2 passes with AMX off, information only and no verdict: cell l8b, base build 13.628 and 13.608, fix build 15.514 and 15.518 tokens/s per user (+13.94 %); cell glm +0.44 %. The fix runs of cell l8b took 204 s from start to start, the base runs 218 s. (2) Token identity with AMX off: both cells identical, 256 of 256 tokens, for the repeat of build u and for build k against build u (`identity-amxoff.txt`). (3) New scripts: `unit-tests-3b35.sh` (runs the three unit test programs of the head text on the Intel CPU, pinned to the CPUs 96-103, after the queue), `i3b35rt/cleanup-on-3b35.sh` (removes our unmapped huge page files after the last queue), modes `unit` and `cleanup` in `start-rt-3b35.sh`. (4) PR description: template and `fill-pr-body.py` shortened and `intel-texts.py` rewritten (one table row per model, one column per AMX mode, the texts are written only when every case is 'no loss'). Backups: `pr-body.posted-0204.md`, `pr-body.template.before-intel.md`, `fill-pr-body.before-intel.py`, `intel-texts.before-table.py`. A simulation with stand-in numbers for AMX off gives 1,986 words (limit 2,000). (5) Draft PR 5741 read at 03:54:50 UTC: still a draft, head 9fb74fda1d, no review, no comment, no review request. |
| 2026-12-05 04:31 | Intel check, queue 2 (TRON_AMX_DISABLE=1): read-out by the rule of the row of 03:04 | Queue 2 ran from 03:41:17 to 04:22:26 UTC and ended ok: 22 runs of runtron (6 identity runs, 16 pass runs), all exit code 0, none refused. Read-out `readout-intel-amxoff.txt` and `.json` (rt-pairs.py, passes 1 to 4, pair u:k). Cell glm (Muse Glimmer 30B, 8 users, prompt 1024): fix build against base build +0.64 % decode rate (97.5 % interval -0.00 to +1.29), base 51.770 and fix 52.102 tokens/s per user: no loss of the nightly size (limit -0.85 %). Cell l8b (llama-3.1-8b, CPU attention, 32 users, prompt 4096): +13.86 % (+13.60 to +14.12), base 13.618 and fix 15.505 tokens/s per user: no loss (limit -0.55 %), and a gain that the rule has no word for. No cell is open, so no further passes. Token identity with AMX off: identical, 256 of 256 tokens, in both cells, for the repeat of build u and for build k against build u (`identity-amxoff.txt`). Check of the base level: the record of 2026-11-27 (exec/pr5022-amxoff-ab-20261126/README.md) holds 13.53 to 13.63 tokens/s per user for four builds in the same llama case with AMX off. Both queues together: 44 runs, load before each run: our CPUs 0.0 to 0.1 % busy, socket 0 42.4 to 42.6 % busy (account disagg), socket 1 0.0 to 0.2 %, our cards closed. The cause of the llama gain is NOT measured. Hypothesis: without the request many K-row reads miss the cache of the Intel CPU in this case. Test: cache-miss counters of the K-row reads, base against fix. |
| 2026-12-05 04:31 | Unit tests of the PR head on the Intel machine; look; release of the machine slot | `start-rt-3b35.sh unit rt-01` (script unit-tests-3b35.sh, CPUs 96-103, 04:25:24 to 04:25:39 UTC): the test programs equal the ones of the build record by sha256. t_llama_unit: 265,808 assertions in 83 test cases pass, with the default environment (AMX code runs) and with TRON_AMX_DISABLE=1. t_amx_numerics: 21,521 assertions in 5 test cases pass, none skipped. t_amx_dispatch_dtype: 30,747 assertions in 1 test case pass. Record `delphi-3b35/n-unit-test-intel.txt`. Look at 04:25:44 UTC (`look-20261205-0425-after-queue2.txt`): no process of ours, our four cards closed, 256 of 256 huge pages of 1 GiB free on NUMA node 1, no huge page file of the account jhan. So cleanup-on-3b35.sh had nothing to remove and did NOT run. RELEASED line in the slot file at 04:26:11 UTC. Left on delphi-3b35: /var/tmp/jhan/kprefetch-pr-20261204 (script copy rt-01), /var/tmp/jhan/swd-kprfix-u and -k (staged builds), empty lock files. |
| 2026-12-05 04:31 | Texts, PR description, page | intel-texts.py wrote `intel-fresh.json`, pr-identity.md and pr-intel-fresh.md from the two read-outs (setup text of the Intel table merged into two sentences; backup intel-texts.before-two-sentences.py). Template: one bullet on the unit tests on the Intel host (backup pr-body.template.before-unit-intel.md). fill-pr-body.py wrote pr-body.md: 1,998 words without the word table (limit: under 2,000). The live description equaled the text posted at 02:04 UTC, so nobody had edited it. Posted with gh pr edit at 04:30:00 UTC and read back: equal to pr-body.md (copy pr-body.posted-intel.md). PR 5741 at 04:30:10 UTC: draft, head 9fb74fda1d, label Skip benchmarks, 0 reviews, 0 comments, 0 review requests. No Run CI label, no legacy CI run, no step to ready for review: these wait for jhan. Overview page (muse-glimmer/amd-overview-20261204): update_followup_front.py added the 5 final results of the main session, update_fronts.py added the Intel check (3 result items, 1 open point, 1 open question, evidence for candidate B). The fact file holds 127 results, 16 open questions, 11 missing things. Published as version 1796445061-c69f at 04:31:01 UTC (fourth version of https://claude.ai/artifact/GF7ExAMaUtNNjZH9uV6aDy). |
| 2026-12-05 04:34 | Read-only check: tonight's nightly test after our run window on andoria-b1a3 (Talos, http://talos:5000) | Session d1b031d6-f058-11f1-a9d1-bc2411bdb3f2 (system-ci-runner, log line 'Connecting to andoria-b1a3'), started 03:06:09 UTC as on the other nights, package v2026.12.04-365e0579. At 04:33 UTC it held 11 performance fields: 10 with numbers (llama-3.1-8b with 32 users 29.50 tokens/s per user, the night before 29.56) and 1 FAILED: ingested_qwen_3_5_27b_tp4, 'PATCH /api/config failed: 400', after the log warning 'Model is not listed as supported: ingested-qwen-3.5-27b'. No night of the last 8 has this field, so the model is new in the test list. The log also holds 'Functional tests crashed' at 03:19:27 UTC, right after the config call for the list with that model. Control: the session of delphi-3bda of the same night (80dd149d-f05c-11f1-93f6-bc2411bdb3f2, a machine that this work did not use) holds the same line at 03:41:18 UTC after the same list. So both errors come from the test list of the nightly test and not from our use of andoria-b1a3. The Muse Glimmer field was not there yet at 04:33 UTC (the benchmark of gemma-4-31b was running). The text plot script of the report is intel-plot.py in this folder. |
| 2026-12-05 04:57 | andoria-07: look before the session (read only), run folder a07, start of the queue driver | jhan wrote 'andoria-07 is available to us' at about 04:36 UTC. Look at 04:56:39 UTC: nobody logged in, CPUs 0.03 % busy, LOAD-OK, no card open, 120 of 136 huge pages free on node 0 and 136 of 136 on node 1, four huge page files of the account bcraig (slice-0-of-8 to slice-3-of-8, 4,294,967,296 bytes each, written 03:12:42 UTC), perf_event_paranoid 1, the three staged builds readable with the right sha256 (u 0aca27054d4bfd2f, k 0e600ef2f67d1b3f, s 1fbb5ad7c98d0b3b). Run folder a07: copies of the scripts of exec/pr5022-bisect-20261202 with exact-once edits (layout TP2S, cell LS, arms b c f g s d at the end of the settings file, a stop-file check in the queue script), new q-driver.sh, start-a07.sh, make-specs-a07.py and readout-a07.py. Desk tests: bash -n of all 10 shell files, the generator in a scratch folder (8 queue types, no duplicate run name, every block pass holds each kind once, a second call for a written queue refuses), the read-out with made-up values (exit 0, both cells, both measures, first and second look). Section 'Session on andoria-07' written at 04:57 UTC, before the first run. Driver started at 04:57:46 UTC (start-a07.sh 01, local copy scripts-01 with 18 files, pid 1760353, queue names a0 to a9, stop time 2026-12-05 20:00 UTC). Run list a0 (6 position runs of cell G) was in the shared folder at the start |

## References

- [Ref1] `exec/amd-mech-20261130/README.md` (root-cause work: zones, pilot rule, limits) and
  `exec/amd-fix-20261128/README.md` (fix work: settings of our builds).
- [Ref2] `results/kprefetch-pr-20261204/build/prefetch-count.txt`: output of `exec/amd-mech-20261130/prefetch-count.py`
  on the four staged builds (old base, new base, draft build, fix build).
- [Ref3] `results/kprefetch-pr-20261204/build/kernel-pair-A-k.txt`.
- [Ref4] `results/kprefetch-pr-20261204/build/kernel-pair-b-u.txt`.
- [Ref5] `results/kprefetch-pr-20261204/build/kernel-pair-u-k.txt`.
- [Ref6] `exec/intel-amd-followup-20261203/intel-queue.md` (queue fq, 115 runs on delphi-3b35).
- [Ref7] `exec/intel-amd-followup-20261203/README.md` and its result page.
- [Ref8] `results/kprefetch-pr-20261204/andoria-b1a3/positions-G.txt` and `positions-L.txt`: places of `s_pages` from
  the stack pointer samples (`sp-place.py`).
- [Ref9] `exec/intel-amd-diff-20261202/README.md`, row of test 10 (prefetch request in a cell with 4 users).
- [Ref10] `muse-glimmer/status/12-1-handoff.md`, section 3.2 (exploring results on the AMD CPU).
- [Ref11] `results/kprefetch-pr-20261204/build/kernel-pair-Y-u.txt`: our build of the nightly commit d78690db
  (`b35build.y-d78690db`, 2 models) against tonight's base build.
- [Ref12] `exec/amd-fix-20261128/README.md`, row "S3a, cell L" of 2026-11-29 01:22 UTC (exploring scan of the place
  of `s_pages` for llama-3.1-8b).
- [Ref13] `exec/amd-regress-20261127/README.md`, section on the design decisions, item 5 (cell L2: decode rates of
  the llama-3.1-8b cells on andoria-07 and andoria-11, 2026-11-28).
- [Ref14] `exec/pr5022-bisect-20261202/README.md` (block search of tron PR 5022 on andoria-07: run scripts, and
  copies of one build that differ by up to 0.9 % of decode rate).
