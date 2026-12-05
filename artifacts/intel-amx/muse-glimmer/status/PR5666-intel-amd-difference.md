# Plan: prove which difference between the Intel system and the AMD system causes the offset loss

Written 2026-12-02 18:06 UTC by the session that revised the handoff of 2026-12-01. jhan approved the split from that handoff on 2026-12-02 ("yes, split"). The handoff stays as the reviewed record of the state on 2026-12-02, and this plan does not edit it [Ref1]. This plan takes section 1.5 of the handoff and the steps 1, 2, 3, 6 and 7 of its section 5 as input. No reviewer has checked this plan.

## Short version

The AMD CPU loses about 2 % of the time of one attention layer when one work array of tron (the inference program under test) starts 0 to 640 bytes after a memory page boundary, and the Intel CPU shows no loss with the same program file and the same array places. This plan orders the tests that can prove which difference between the two systems causes that, and it says what follows from each outcome. The first test runs the AMD machine with one engine against two engines, and its rule is fixed in section 5 before any run.

## Words used here

- **tron**: the inference program under test. **rinzler**: its production server.
- **Muse Glimmer 30B**: the model of these tests.
- **AMD CPU, Intel CPU**: AMD EPYC 9654 and Intel Xeon 6962P, the CPU models of the test machines. **andoria-b1a3**: the AMD machine of the nightly tests. **delphi-3b35**: the Intel test machine.
- **Engine**: one server process of rinzler with its 4 FPGA cards (the accelerator cards that run the other parts of the model). The run files name the engine of the first CPU socket `0-2` and the engine of the second socket `1-2`. **Worker**: a CPU thread of an engine that runs the attention code.
- **Kernel**: the compiled attention function of tron. **Loop**: the part of the kernel that computes the dot products of the query vectors with the stored key vectors.
- **Score array** (`s_pages`) and **query copies** (`dot_q`): the two work arrays of the kernel, on the stack of a worker.
- **Offset**: the start address of an array modulo 4,096 bytes (one memory page). **Slow offset**: 512. **Fast offset**: 2,304.
- **The loss**: the longer layer time at the slow offset.
- **Probe build**: a test build of tron that is never merged. It reads its settings from the environment at start. **Build E**: the probe build with offsets of both arrays that can be set. **Build Y**: the newest probe build, with every timer.
- **Nightly file x, nightly file y**: the rinzler files of the nightly packages of 2026-11-25 (before the change that moved the arrays) and of 2026-11-26 (after it).
- **Software-attention layer**: a model layer in which the CPU computes the whole attention. Muse Glimmer has 39 such layers among its 52 layers.
- **Layer time**: the time of one software-attention layer in microseconds (us), from tron's own timers. It is the mean over the software-attention layers of one engine. For a run with two engines the usual layer time is the mean of both engines.
- **Pilot run**: a run with tron's timers on (`TRON_ATTN_STATS=1`) and one request per user.
- **Cell G**: Muse Glimmer 30B, 2 engines, 8 users, prompt 1024, 1,536 generated tokens per request. **Cell H**: the same with 1 engine and 4 users. The Intel runs used cell H.
- **Pair**: one run at the slow offset (side A) and one run at the fast offset (side B), one directly after the other.
- **Interval**: the 97.5 % confidence interval of the mean pair difference. **sd**: the standard deviation of the pair differences.
- **Limit**: 2.6 us of layer time. It is half of the loss that the nightly test showed.
- **Verdict**: "differs, side A is slower" when the whole interval lies above the limit. "Differs, side A is faster" when it lies below minus the limit. "Same" when it lies between minus the limit and plus the limit. "Open" in every other case.
- **Control**: the part of a test that must show the known loss. A test whose control fails decides nothing.
- **Reference run**: a pilot run of a nightly file at its default setting. Three reference runs that span more than the limit mark their set of runs as noisy.
- **AMX off**: with `TRON_AMX_DISABLE=1` the Intel CPU runs the same loop as the AMD CPU.
- **Nightly test**: the test of the product that runs every night on andoria-b1a3. **Nightly engines**: its two engines, which stay up between two nightly tests. **Lease**: the file that the nightly test writes while it holds the machine. **Free window**: the hours between two nightly tests, from about 11:45 UTC to 02:15 UTC.
- **Root**: the admin rights on a machine.

## 1. The question, and when it counts as answered

jhan's requirement of 2026-12-02 [Ref1]: whatever fix we propose, we have to prove that a named difference between the Intel system and the AMD system causes the different effect on speed.

State on 2026-12-02 18:06 UTC: **not answered**. No test has proved a difference between the two systems [Ref1].

State on 2026-12-03 01:59 UTC, after the tests 1, 1b, 2, 2b, 3, 7, 9 and 10: **not answered**. Result page: https://claude.ai/artifact/H6zvsL4ZzR3tVqKg6kuLeY (source `exec/results/intel-amd-diff-20261202/intel-amd-difference-report.html`). Since 2026-12-03 03:13 UTC it is a two-part investigation report (version 4): part 1 answers on two letter pages, and part 2 is the record of every check.

- End A is not reached. The AMD CPU shows the loss with one engine, 55 workers and 16 huge pages (test 1b).
- End B is not reached. No test names a hardware part that differs.
- Ruled out: the run settings of the Intel runs, and the count of users (the Intel CPU shows no block difference with 4 and with 16 users, and the AMD CPU shows one with both).
- Not supported: the first-level cache (test 3), the pace of the loop (test 7), the size of the caches (test 9).
- Narrowed (test 10, exploring): on the AMD CPU a prefetch request for the K rows removes the block difference between the offsets and 71 % of the layer time loss. So the cost of the slow offset inside the loop is late K rows. The Intel CPU has no such blocks at the slow offset.
- New condition (test 9): the AMD CPU shows no block difference with 1 and 2 users on one engine.
- Not explained: which part of the AMD core brings a K row late, the +1.52 us of layer time that stays with the request (it lies between two jobs), and the fall of the block difference from 8 users to 16 users.
- A lead that this plan did not test (the root-cause work, exploring, AMD CPU only): at the slow offset the first-level stream prefetcher of the AMD core makes 5.5 % fewer requests that find their line in the second-level cache (923 against 977 for each million multiply-add operations of the loop), and 37 % more lines come into the first-level cache by demand [Ref8]. The counters do not say why that prefetcher asks for fewer lines. No counter read of the Intel CPU exists (test 5). Test 4 would confirm or reject the lead. Sampled reads of the same work agree with the result of test 10: at the slow offset 8.1 % and 8.9 % of the reads of K rows miss the first-level cache on two other machines with the same AMD CPU, against 4.4 % and 4.3 % at a fast offset [Ref8].
- The tests that the machine rules allow are done. Tests 4, 5 and 6 did not run: test 4 needs root on an AMD machine, test 5 needs counter access on delphi-3b35, and test 6 has no design. Without a decision of jhan on these, the plan stands at end C.

The plan ends in one of three ways:

- **End A, the run settings.** The AMD runs and the Intel runs differ in the CPU and in four run settings: the engine count (2 against 1), the workers per engine (70 and 71 against 55), the huge pages per engine (44 against 16) and the load of the second socket (table in section 2). End A is reached when the AMD CPU shows no loss above the limit after one setting is changed to its value of the Intel runs: one engine (test 1), 55 workers or 16 huge pages (test 1b). Then the Intel runs did not test the condition of the loss, and their result says nothing about the Intel CPU. The next test is the Intel CPU with the AMD value of that setting. For the engine count that is a run with two engines. It needs 8 FPGA cards, and we own 4 of the 8 cards of delphi-3b35 (section 4).
- **End B, a named difference is proved.** One change removes the loss on the AMD CPU, or brings it to the Intel CPU. A second change, which the explanation says must not matter, does not matter.
- **End C, not identified within the budget.** The report lists what the tests ruled out.

What "proved" needs (from the handoff, "What counts as a proof") [Ref1]:

- The prediction of a test is written before its run.
- The result gives the absolute times at both offsets. A closed gap alone is not enough: a change that slows the fast offset also closes the gap.
- A verdict "open" decides nothing. A verdict "differs" counts only with its direction.
- Each test has a control.

## 2. What is known today

All values are from the handoff and its sources [Ref1].

- One program file has the two work arrays at the same offsets on both CPUs (5 measured cases).
- Build E, both arrays at 512 against 2,304:
  - AMD CPU, cell G: layer time +2.44 % (+1.58 to +3.29 %), "differs, side A is slower", 8 pairs.
  - Intel CPU, cell H, AMX off: -0.13 % (-0.90 to +0.65 %), "same", 4 pairs.
- The AMD loss per engine in those 8 pairs (exploring read-out): +4.43 us (+2.63 to +6.22 us) on engine `0-2`, and +6.37 us (+3.04 to +9.70 us) on engine `1-2`.
- Differences of the test set-up:

| Item | AMD runs | Intel runs |
|---|---|---|
| Engines | 2, each on its own socket | 1 |
| Users per engine | 4 | 4 |
| Workers of one engine | 70 and 71 | 55 |
| Huge pages (memory pages of 1 GiB) per engine | 44 | 16 |
| Second socket | our second engine | work of other users, 42.40 to 42.70 % busy before the runs |

- Differences of the hardware, read from the machines: the first-level data cache (32 KiB with 8 ways against 48 KiB with 12 ways), the second-level cache (1 MiB against 2 MiB) and the third-level cache (32 MiB for 8 cores against 432 MiB for 72 cores).
- Measured: the pace of the kernel (143 ns of worker time per key token on the AMD CPU, 209 ns on the Intel CPU with AMX off).
- Not known, a hypothesis: the hardware prefetchers (the CPU parts that load data ahead by themselves). Each vendor documents its own set. No difference between the two machines is measured, and the prefetcher settings of both machines are not read (test 4). One lead exists on the AMD side: the counter read-out in the state paragraph of section 1 [Ref8].
- The versions of the Linux kernel and of the C library are not the difference. A second AMD machine shows the loss with the versions of delphi-3b35.

## 3. Decisions of jhan that this plan rests on

- **The split** (2026-12-02): "yes, split".
- **The AMD machine** (2026-12-02): "Still use the CI machine as you did yesterday andoria-b1a3, just make sure to follow the usage guidance".
  - This names andoria-b1a3 for the AMD tests of this plan, in the free window between two nightly tests.
  - My reading on one point: "as you did yesterday" covers the stop of the nightly engines through their control service. No run with FPGA cards is possible while they hold all cards. Yesterday's runs stopped them with jhan's yes of 2026-12-01. Each stop still passes every idle check of section 9. jhan gets this reading in the chat before the first stop.
- **Not decided yet:** the budget and the end rule (section 8), root for test 4, the FPGA cards of the other user on delphi-3b35 (needed after end A), and whether the search for the cause inside the CPU goes on after an answer.

## 4. The tests, in order

| # | Test | Machine | What a result can show | State |
|---|---|---|---|---|
| 1 | Build E at 512 against 2,304 with one engine, and with two engines as the control | andoria-b1a3 | Whether the loss needs the second engine | Rule fixed in section 5. Done 2026-12-02 21:10 UTC: outcome (d). The control shows the loss (+3.56 us, +2.73 to +4.39 us, "differs, side A is slower"). The part with one engine gives +3.67 us (+2.58 to +4.76 us), which is "open" by 0.023 us against the limit 2.6 us. All 16 pair differences of that part are positive (exploring). Set 2 was noisy and ran once more as set 5, so the read uses the sets 1, 3, 4 and 5 (record, state rows of 20:43 and 21:12 UTC) |
| 1b | The same with one engine of 55 workers, and with 55 workers and 16 huge pages (the set-up of the Intel runs) | andoria-b1a3 | Whether the loss needs more than 55 workers, or more than 16 huge pages | After outcome (a) of test 1. Changed 2026-12-02 20:50 UTC, before the final read of test 1: the first queue (the set-up of the Intel runs alone) also runs after outcome (d), because its verdict stands alone (record, state row of 20:50 UTC). Needs a changed resource map (the file that gives an engine its CPUs): staged as `w55build.e-311138e0`. A draft of the design is in the record since 18:35 UTC. Changed at 20:08 UTC: the first queue runs the set-up of the Intel runs alone (56 runs), and the queue with all three parts runs only when that verdict is not "differs, side A is slower". Fixed in the record at 21:12 UTC, before any run of it, with a second read-out ("a loss shows": the whole interval above zero) and an optional stage 2 of 16 more pairs. Its smoke runs passed every check at 21:25 UTC (55 workers, 16 huge pages). Done 2026-12-02 22:33 UTC: "differs, side A is slower". In the set-up of the Intel runs the AMD CPU loses +8.96 us at the slow offset (+8.42 to +9.51 us, +4.10 % of the fast offset, 16 pairs, no noisy set). So neither the number of workers nor the number of huge pages removes the loss, and the queue with three parts and stage 2 do not run. The loss is 2.4 times the loss with 70 workers and 44 huge pages (+3.67 us, exploring comparison of two queues). An exploring follow-up (which of the two items changes the size) is fixed in the record since 22:33 UTC and runs only when the window has time for it. It did not run in the window of 2026-12-02: the tests 9 and 10 took the time (record, state row of 23:46 UTC). Its design stays fixed for a later window |
| 2 | Build Y with AMX off: the time of a usual block of 16 key tokens, the share of slow blocks, and the phases of a page visit at the two offsets | delphi-3b35 | Whether the Intel CPU shows the small effects of the AMD CPU without a loss. It also gives the pace of the loop for test 7 | Done 2026-12-02 19:43 UTC: "no more slow blocks at the slow offset" in both comparisons, and the layer time is "same" (record, state row of 19:45 UTC). The same settings run on andoria-b1a3 in cell H after test 1b, as a description of the AMD side (design fixed in the record at 19:21 UTC). AMD side done 2026-12-02 23:12 UTC: in the cell of the Intel runs the AMD CPU gives "differs, side A is higher" for the share of slow blocks, for the mean block and for the layer time, in both comparisons. The layer time is +3.98 us (+3.30 to +4.67 us) with the softmax array alone at 512, and +3.88 us (+2.90 to +4.86 us) with tron as it is (record, state row of 23:13 UTC) |
| 2b | Build Y with AMX off: one run at each of 32 offsets of the array that the softmax step writes (the AMD scan ES repeated) | delphi-3b35 | Whether the Intel CPU has a slow range at offsets that the pair comparisons did not test | Added 2026-12-02 after the read-out of test 2. Done 2026-12-02 20:28 UTC: no candidate. The layer time of the 32 offsets stays within -0.53 % and +0.58 % of the median, and the share of slow blocks is 0.44 to 0.46 % at every offset (record, state row of 20:29 UTC). Exploring: single runs. An optional AMD side (the same scan on andoria-b1a3 with build Y in cell H) is fixed in the record since 21:39 UTC. It runs only with window time left after test 7 |
| 3 | Extra load on the first-level cache in two settings (handoff, row 3) | both | Whether more cache load brings the loss to the Intel CPU | Design for the Intel CPU fixed in the record on 2026-12-02 19:29 UTC. The new probe build Y2 is built, checked and staged since 19:45 UTC (record, section "Build Y2"). Its three smoke runs on delphi-3b35 passed every point. Done 2026-12-02 21:21 UTC on the Intel CPU: outcome (c). The layer time is "same" with no extra reads (+0.10 %), with 16 KiB of extra cache load (+0.01 %) and with the control load (+0.02 %), limit 1.17 %. This speaks against the hypothesis at this load (record, state row of 21:22 UTC). The AMD side of this test did not run |
| 7 | A fixed wait per key token, and the same total wait once per page visit as the control (handoff, row 7) | an AMD machine | Whether the slower pace of the Intel loop removes the loss | The same probe build Y2. A draft of the design is in the record since 19:38 UTC. Three values were open (the comparison, the wait per key token, the wait of the control). Two are fixed in the record since 2026-12-02 21:36 UTC, from calibration runs: a wait of 56 ticks per key token, which gives 82.42 ns per key token (97.5 % of the Intel pace of 84.52 ns), and a control wait of 54 ticks per key token once per page visit. The comparison is fixed after the read-out of the AMD side of test 2, before the first run of the test. Fixed 2026-12-02 23:13 UTC: comparison A (tron as it is, 512 against 2,304), and a limit of 37.0 ticks for the block difference (record, state row of 23:13 UTC). Test 1 gave outcome (d), and the test runs all the same: its base setting is its own control. Done 2026-12-03 00:14 UTC (one read, queue not noisy): outcome (d) by the table of the design. Block difference between the slow and the fast offset, limit 37.0 ticks, 8 pairs each: base +49.1 ticks (+42.5 to +55.7), "differs, side A is higher". With the wait at every key token (82.16 ns per key token, 97.2 % of the Intel pace) +63.1 ticks (+52.8 to +73.5), "differs, side A is higher". With the control wait +35.4 ticks (+26.0 to +44.8), "open". The layer time is "open" in all three settings (+2.31, +1.93 and +2.44 us, limit 2.6 us). So the block difference stays at the pace of the Intel loop, against the prediction of the hypothesis of row 7. The outcome is (d) and not (c) because the control is "open". The CPU use sampled before the runs was 0.01 to 0.08 % |
| 8 | Build E at 512 against 2,304 at several context lengths (cells with another prompt length) | andoria-b1a3 | Whether the loss per key token grows with the context. Hypothesis M of the record: a K row that is late (not in the first-level cache when the loop reads it) costs more when it comes from memory. The third-level cache of a core group of the AMD CPU is 32 MiB for 8 cores, and the one cache of the Intel CPU is 432 MiB | Added 2026-12-02 23:11 UTC from read-outs of stored runs. NOT RUN: replaced by test 9 at 23:44 UTC, before any run of it (record, state row of 23:46 UTC). Reasons: build E has no block timers. The smoke runs showed a cap of the CPU work at a context of about 2,000 tokens, so a longer context adds no rows for the CPU. The count of users changes the rows over a wider range |
| 9 | Build Y, comparison A of test 2, with 1, 2, 4, 8 and 16 users on one engine at prompt 2048 (AMD), and with 4 and 16 users (Intel, AMX off) | andoria-b1a3 and delphi-3b35 | AMD: whether the cost of the slow offset per block grows with the K and V rows that one decode step reads. Intel: whether a block difference between the two offsets appears when the rows of one decode step no longer fit in the caches of the CPU (est. 1,194 MiB with 16 users against 542 MiB). This is the test of hypothesis M on both CPUs | Added and fixed 2026-12-02 23:44 UTC, before any run of it (record, section "Test 9"). Exploring. Intel smoke runs passed, and the Intel queue (38 runs) runs since 23:50 UTC. The AMD smoke runs passed for all 5 counts of users, and the AMD queue (66 runs, 6 pairs for each count) runs since 2026-12-03 00:20 UTC. Intel side done 2026-12-03 00:43 UTC (one read, queue not noisy, 8 pairs for each count): "no block difference shows" with 4 users (+0.8 ticks, -5.7 to +7.2) and with 16 users (-3.0 ticks, -9.3 to +3.4). The share of slow blocks, the mean block and the layer time are "same" by the limits of test 2 in both cells. So with rows that do not fit in its caches (1,194 MiB per decode step) the Intel CPU still shows no effect of the offset. By the design, hypothesis M then does not name the difference between the two systems. CPU use sampled before the Intel runs: 21.2 to 21.5 % of all CPUs, 42.4 to 42.6 % on the socket of the other users, 0.01 to 0.38 % on our socket. AMD side done 2026-12-03 01:32 UTC (one read, queue not noisy, 6 pairs for each count, 66 of 66 runs). Block difference: +6.4 ticks (-50.3 to +63.1) with 1 user and +26.4 ticks (-56.2 to +108.9) with 2 users, both "no block difference shows". +105.9 ticks (+93.1 to +118.7) with 4 users, +280.6 ticks (+255.0 to +306.1) with 8 users and +101.7 ticks (+74.3 to +129.0) with 16 users, all three "a block difference shows". The layer time loss is -0.11, +0.79, +4.10, +11.80 and +6.14 us. Contrasts: 4 users above 1 and 2 users, and 8 users above 4 users ("higher with more users"). 16 users against 4 users is "not decided", and 16 users against 8 users is "lower with more users". So the prediction of hypothesis M for the AMD CPU holds from 1 to 8 users and fails for 16 users. New fact: with 1 and 2 users the AMD CPU shows no block difference, so the loss needs more load than 2 users on one engine. The Intel runs had 4 and 16 users. CPU use sampled before the AMD runs: 0.01 to 0.08 % (record, state row of 01:34 UTC) |
| 10 | Build Y with a prefetch request for the K rows (`TRON_PROBE_K_PREFETCH=8`, the request of build P) and block timers. AMD: both offsets, with and without the request, 4 users. Intel: the fast offset, with and without the request, 4 and 16 users, AMX off | andoria-b1a3 and delphi-3b35 | Hypothesis L of the record: a slow block is a block whose K rows are late. The AMD core does not fetch them in time in about 1 of 10 blocks, and the Intel core does. AMD: whether the request removes the slow blocks and the block difference between the offsets. Intel: whether the request changes the block time | Added and fixed 2026-12-03 00:27 UTC, before any run of it (record, section "Test 10"). Exploring. Reason: the smoke runs of test 9 show a group of very slow blocks on the AMD CPU and none on the Intel CPU, also with rows that do not fit in the Intel caches, and no stored run has the block timers together with the request. The AMD part runs after the queue of test 9 only when it can end by 01:58 UTC. The Intel queue (38 runs) ran from 2026-12-03 00:45 to 01:37 UTC. Intel side done 01:38 UTC (one read, queue not noisy, 8 pairs for each count of users, the engine log line matches the setting in every run). With 4 users the mean block is -6.0 ticks (-9.0 to -2.9, -0.16 %) and the layer time is -1.37 us (-1.87 to -0.88, -0.53 %), both "lower with the request". With 16 users the mean block is -66.1 ticks (-74.0 to -58.3, -1.77 %) and the layer time is -6.63 us (-8.29 to -4.97, -0.99 %), both "lower with the request". The share of slow blocks does not fall (0.38 % against 0.39 % with 4 users, 0.29 % against 0.28 % with 16 users). So the request acts on the Intel CPU, and it acts more when the rows do not fit in the caches. My prediction for the Intel CPU ("not decided" in both cells) was wrong. CPU use sampled before the Intel runs: 21.2 to 21.5 % of all CPUs, 42.4 to 42.7 % on the socket of the other users, 0.01 to 0.34 % on our socket (record, state row of 01:39 UTC). The AMD queue (4 rounds, 18 runs) ran from 01:32 to 01:49 UTC. AMD side done 01:49 UTC (one read, queue not noisy, the engine log line matches the setting in every run). Control: without the request the block difference between the offsets is +108.1 ticks (+73.1 to +143.1), "a block difference shows". With the request it is +2.6 ticks (-9.3 to +14.4), "no block difference shows". The request lowers the mean block by 134.7 ticks (-5.37 %) at the slow offset and by 29.2 ticks (-1.22 %) at the fast offset, both "lower with the request". Share of slow blocks: 15.94 % (slow offset) and 12.60 % (fast offset) without the request, 11.80 % and 11.68 % with it. So the ratio of the slow blocks is 0.74 and 0.93, not below 0.25. By the predictions of the design the outcome is "hypothesis L for the extra blocks only": the cost of the slow offset is late K rows, and the other slow blocks of the AMD CPU (11.7 % of the blocks) are something else. Layer time: 235.28 us (slow offset) and 230.04 us (fast offset) without the request, 228.48 us and 226.96 us with it. A layer time difference of +1.52 us (+0.91 to +2.13) stays with the request. It lies between two jobs (+1.13 us, exploring), not in the blocks and not in the join wait. Conflict with a stored value: comparison P1 of the root-cause work gave no gain of the request at the fast offset (+0.03 us, build P, another cell), and here the gain is 3.08 us. CPU use sampled before the AMD runs: 0.01 to 0.08 % (record, state rows of 01:51 UTC). What the test does not show: which hardware part of the AMD core brings a K row late at the slow offset |
| 4 | AMD hardware prefetchers off, one by one (handoff, row 4) | an AMD machine with root | Which part of the AMD CPU reacts | Not on andoria-b1a3: its rules forbid a change of a CPU register |
| 5 | Cache and prefetch counters on the Intel CPU (handoff, row 5) | delphi-3b35 | A description of the Intel side | Counter access is closed for our account |
| 6 | A test program with the softmax step and several page visits per call (handoff, step 6) | any | A way to test both CPUs without FPGA cards | est. half a day |

Tests 2 and 5 describe the Intel side and prove nothing alone. Tests 1, 3, 4 and 7 can connect a result to both systems [Ref1].

What follows from each outcome:

```
test 1: AMD CPU, one engine against two engines
   |
   +-- the control does not show the loss, or (d) "open"
   |      the set-up question stays undecided -> test 2
   |      (changed 2026-12-02 20:50 UTC: after (d) the first
   |      queue of test 1b runs too, see the row of test 1b)
   |
   +-- (b) "same", or (c) a reversal
   |      end A: the Intel runs did not test the condition
   |      of the loss. jhan decides on an Intel run with
   |      two engines (it needs the other user's 4 cards)
   |
   +-- (a) the loss shows with one engine
          the engine count is not the difference
          -> test 1b (55 workers) -> test 2

test 2: Intel CPU, build Y, AMX off
   |
   +-- no more slow blocks at the slow offset
   |      the small effect is absent on the Intel CPU
   |      -> tests 3 and 7 (one new probe build)
   |
   +-- more slow blocks at the slow offset, and no loss
          the small effect exists and does not reach the
          layer time -> a timer test of what sets the
          layer time on each CPU (design not written)

tests 3 and 7 -> end B when one of them holds with its control
test 4 only with root on another AMD machine
```

The second outcome of test 1 needs a note. Our half of delphi-3b35 has 4 FPGA cards, and one engine of Muse Glimmer uses 4 cards [Ref4]. So an Intel run with two engines needs the 4 cards of the other user. That is a decision for jhan.

## 5. Test 1 in full: one engine against two engines on the AMD CPU

Fixed 2026-12-02 18:06 UTC, before any run of the test.

### 5.1 Question and prediction

- **Question.** Does the loss on the AMD CPU need the second engine? The AMD runs had two engines, and the Intel runs had one.
- **Prediction: outcome (a) of section 5.4.** The loss shows with one engine, near the stored +4.43 us of engine `0-2`.
- **Why.** Each engine runs on its own CPU socket, and its memory comes from that socket [Ref3]. I know no path by which the second engine could change the effect of an offset in the first one. This is an expectation, not a measured fact.

### 5.2 The runs

- **Program file.** Build E (staged build `swdbuild.e-311138e0`, sha256 `fbd8a277d9bb7059`), the file of the stored AMD comparison and of the Intel comparison.
- **Side A.** Both arrays at 512: `TRON_PROBE_S_OFFSET=512 TRON_PROBE_Q_OFFSET=512`. **Side B.** Both arrays at 2,304.
- **Part C, the control.** Cell G: the engines `0,2` and `1,2`, 8 users.
- **Part O, one engine.** Cell H: the engine `0,2` alone, 4 users. The second socket carries no engine. Cell H is new in the run scripts of andoria-b1a3. It uses the first engine of cell G with the same cards, CPUs and 44 huge pages.
- **Every run** is a pilot run with fresh engines: Muse Glimmer 30B, prompt 1024, 1,536 generated tokens per request.
- **Pairs.** 16 pairs for each part, in 4 sets of 4 pairs. The two parts take turns inside each set, so a slow drift of the machine reaches both parts in the same way.
  - Side A runs first in the pairs 1 and 3 of a set, and side B runs first in the pairs 2 and 4.
  - Part C runs first in the pairs 1 and 2 of a set, and part O runs first in the pairs 3 and 4.
- **Reference runs.** The nightly files x and y at their default setting, in both cells, at the start of each set, after its pair 2, and at its end.
- **Count.** 64 runs of the pairs and 48 reference runs, 112 runs in all. A stored pilot run of cell G took 58 s, with 3 s to the next run [Ref2]. So the queue takes est. 2 hours.
- **Why 16 pairs.** The stored pair differences of engine `0-2` have a mean of +4.43 us and an sd of 1.79 us. A simulation with these two values gives the chance of a decided verdict [Ref5]:

| True loss with one engine | 8 pairs | 16 pairs |
|---|---|---|
| +4.43 us (the stored loss of engine `0-2`) | "differs, side A is slower" in est. 55 % of the cases | est. 93 % |
| 0 us | "same" in est. 73 % | est. 99.8 % |

  The sd of a run with one engine is not known. With twice the stored sd the first cell of the 16-pair column falls to est. 36 %.

### 5.3 Read-out and rule

- **Quantity.** The layer time of engine `0-2` alone, in both parts. In cell H it is the layer time of the run. In cell G the usual layer time is the mean of both engines, so it is not the quantity that a run with one engine gives [Ref1].
- **Pair difference.** Layer time of engine `0-2` on side A minus the same on side B.
- **Interval.** Mean ± 0.6225 × sd for 16 pairs. The factor follows the rule of the stored comparisons, which have 2.09 for 4 pairs and 1.00 for 8 pairs [Ref2] [Ref5].
- **Limit.** 2.6 us.
- **Verdict.** The four verdict words of "Words used here", from `b1a3/pilot-compare.py` [Ref2].
- **One read.** The verdict of each part is read once, from its 16 pairs. Values that show before the end of the queue decide nothing. A part gets no more pairs after its 16.
- **Complete pairs only.** A pair counts when both of its runs are complete. A pair with a missing run is replaced by a fresh pair in a new queue, before the verdict is read.
- **Noisy set.** A set is noisy when the three reference runs of one nightly file in one cell span more than 2.6 us. The pairs of a noisy set are not used, in either part, and the set runs once more. A repeat that is noisy too runs once more. When this second repeat is noisy too, the test ends without a valid verdict.
  - Changed 2026-12-02 18:28 UTC, before any run of the test. The first text allowed one repeat. The stored runs of cell G have 32 groups of 3 reference runs, and 1 of them spans more than 2.6 us [Ref7]. A set has 4 such groups. So est. 12 % of the sets are noisy, and the first text gave est. 5 % for a test without a valid verdict.
  - The noise rule reads the reference runs only. It does not read the pair differences, so a repeat cannot move the verdict to one side.

### 5.4 Control and outcomes

The control (part C) reproduces the loss when its verdict is "differs, side A is slower". With any other verdict the test decides nothing about the engine count.

With a control that reproduces the loss, part O has four outcomes:

| Outcome | Verdict of part O | Meaning |
|---|---|---|
| (a) | "differs, side A is slower" | A loss above the limit does not need the second engine. The engine count is not the difference between the two systems. The worker count still differs (70 against 55) |
| (b) | "same" | A loss above the limit needs the second engine. The Intel runs had one engine, so they did not test the condition of the loss |
| (c) | "differs, side A is faster" | The offset 512 is the faster one with one engine. A loss needs the second engine in this case too. No hypothesis predicts it |
| (d) | "open" | Whether the loss needs the second engine stays undecided |

### 5.5 More read-outs of the same runs (exploring, they decide nothing)

- The absolute layer time of engine `0-2` on both sides of both parts.
- The usual layer time of part C over both engines, by the same rule. The stored value is +5.40 us (+3.53 to +7.27 us).
- Engine `1-2` alone in part C.
- The loss of part C minus the loss of part O, pair by pair, with its interval. It shows whether the second engine changes the size of the loss.
- The join wait per job (the time that a worker waits for the other workers of its layer) on both sides of both parts.
- The reference runs: nightly file y against nightly file x in both cells.

### 5.6 What test 1 cannot show

- **The worker count.** Cell H on the AMD machine has 70 workers, and the Intel runs had 55. Test 1b covers that.
- **The start of the requests.** The load tool starts user i 0.1 s times i after the start. Engine `0-2` gets every second user in cell G and every user in cell H. So its 4 users start 0.2 s apart in cell G and 0.1 s apart in cell H.
- **The second socket.** It is idle in cell H, and it carries our second engine in cell G. In the Intel runs it carried the work of other users. We cannot make it idle there.
- **The huge pages.** An engine gets 44 on the AMD machine and 16 on the Intel machine. Test 1 does not change that.

## 6. Test 2 in outline: build Y on the Intel CPU

- Runs on delphi-3b35 with AMX off, cell H: the softmax array at 512 against 1,280, and the kernel as it is at 512 against 2,304 [Ref1].
- First read-out: the time of a usual block of 16 key tokens. The class limit of a slow block (3,072 ticks of the CPU clock) is a value of the AMD machine.
- Then the share of slow blocks and the phases of a page visit by place, as absolute values for each offset.
- The rule and the prediction are written to the record before the first run.
- The load of the machine is measured before every run and reported [Ref4].

## 7. The later tests

Tests 3, 7, 4 and 5 keep the designs of the rows 3, 7, 4 and 5 of section 1.5 of the handoff, with their predictions and controls [Ref1]. Each design is copied to the record and fixed there before its first run. Tests 3 and 7 share one new probe build.

## 8. End rule and budget (a proposal, it waits for jhan)

- **Free window of 2026-12-02:** test 1, and test 1b when outcome (a) leaves time for its design.
- **After that, with no limit by a window:** test 2 on delphi-3b35.
- **One more free window on andoria-b1a3:** tests 3 and 7 with the new probe build.
- **The plan ends** at end A or end B. Without one of them after these steps, it ends with end C and with jhan's decisions on test 4 and on the test program.
- **Est. cost:** 2 working days, with today.

## 9. Rules of the machines

andoria-b1a3 [Ref4] [Ref6]:

- jhan named it for this plan on 2026-12-02 (section 3).
- The lease is read before every run and between runs. It is never written or removed.
- Every process of ours ends by 02:15 UTC. Every queue carries the stop time 02:10 UTC, a watchdog and a cleanup check.
- No kernel setting and no CPU register is changed.
- The nightly engines are stopped only when they are idle, only through their control service (`POST /api/inference/down`), and with jhan's word for the task (section 3). The script `engines-down-b1a3.sh` holds the checks: the lease is not busy, each engine is up for 10 minutes, the engine log shows no activity for 10 minutes, and no connection from another host is open. We do not start them again.
- The state reader `b1a3-state.sh` runs before the window and at its end. Its output is kept with the results, and every report gives the load.
- No login to the machine while a queue runs. The session reads the files of the shared folder.

delphi-3b35 [Ref4]:

- We own the second half of the FPGA cards (`--instance 1,2`). The load is measured before every timed run and reported.

General: nothing is pushed, no PR text is changed, and no Slack message is posted without jhan's word.

## 10. Record and files

| File | What it holds |
|---|---|
| `exec/intel-amd-diff-20261202/README.md` | The record of this plan: every design, command and result, with a state table |
| `exec/results/intel-amd-diff-20261202/` | The read-outs and verdicts of this plan, and the outputs of the state reader |
| `exec/amd-mech-20261130/b1a3/` | The run scripts of andoria-b1a3. This plan shares them with the root-cause work. New here: cell H |
| `exec/results/amd-mech-20261130/andoria-b1a3/l2/` | The run files. The run scripts write them there. The runs of test 1 are `G__E__p41001` to `p41032` and `H__E__p42001` to `p42032` |
| `exec/results/intel-amd-diff-20261202/intel-amd-difference-report.html` | The result page (made by `gen_report.py` with `report_investigation.py` for the two-part layout and `report_text.py` for the texts of the record, from the read-outs named in `report-inputs.json`; `print_check.py` prints it and counts the pages of part 1). Published as a private artifact: https://claude.ai/artifact/H6zvsL4ZzR3tVqKg6kuLeY |
| `muse-glimmer/status/12-1-handoff.md` | The handoff of 2026-12-01, with the state of the question and the eight differences |

## References

- [Ref1] `intel-AMX/muse-glimmer/status/12-1-handoff.md`: section 1.1 (jhan's requirement), section 1.3 (what is established about the two systems), section 1.5 (the eight differences, their tests, and "What counts as a proof"), section 5 (next steps). Its review record is `12-1-handoff.md.review.md` beside it.
- [Ref2] `intel-AMX/exec/amd-mech-20261130/b1a3/pilot-compare.py`: the rule of the stored comparisons (lines 10 to 16 and 68 to 75). `intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2-chain.log`: the start and end times of the stored runs `G__E__p9201` to `p9208`.
- [Ref3] `intel-AMX/exec/results/amd-mech-20261130/intel-amd-engine-facts-20261202.txt`: the engines of one stored run per machine, with their workers, CPUs and memory policy.
- [Ref4] `~/.claude/CLAUDE.md`, sections "delphi-3b35" and "andoria-b1a3". The how-to of the AMD machine: `~/workspace/notebook/handoffs/andoria-b1a3.md`.
- [Ref5] `intel-AMX/exec/intel-amd-diff-20261202/README.md`, section "Why 16 pairs": the interval factors and the simulation of the verdicts, with the script.
- [Ref6] `intel-AMX/exec/amd-mech-20261130/b1a3/guard-b1a3.sh`, `watchdog-b1a3.sh` and `engines-down-b1a3.sh`: the rules of andoria-b1a3 as scripts.
- [Ref7] The lines "reference runs of file" of the stored verdict files `intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/*-G-*.txt` and `v1*-G*.txt`, each distinct line counted once. The count is in the state table of the record, row of 2026-12-02 18:28 UTC.
- [Ref8] `intel-AMX/exec/amd-mech-20261130/README.md`: the record of the root-cause work. State row of 2026-12-01 18:19 UTC (the counter runs C1, by event, on andoria-b1a3) and section "Result of D1" (sampled reads of K rows by cache level, on andoria-11 and andoria-07).
