# Handoff of 2026-12-01: root cause of the AMD slowdown behind tron PR 5666

Written 2026-12-02 02:58 UTC by the session that executed `status/PR5666-root-cause.md` on andoria-b1a3. That session ended at 04:24 UTC.

Revised 2026-12-02 04:56 UTC by a second session, for the review of this file. The second session checked the claims against the record and the result files, corrected the text, and added three read-outs of stored runs (section 1.3). It started no run on any machine. The review file beside this file lists the changes.

Revised again 2026-12-02 05:29 UTC after round 1 of the review (findings R1 to R8 of the review file). This revision read the join wait again for the software-attention layers, and it added a fourth read-out, the count of the run records.

Revised a third time 2026-12-02 05:42 UTC after round 2 of the review (findings R3, R4, R9 and R10). This revision read build E for each engine alone and build J on the software-attention layers, and it corrected the count of the layers with card passes.

Revised a fourth time 2026-12-02 05:59 UTC after round 3 of the review (findings R11 and R12). This revision names the two ways to average the layer period, and it adds the outcome "open" to test 1 of section 1.5.

Revised a fifth time 2026-12-02 06:04 UTC after round 4 of the review (R11 and R12 again). This revision says when the two ways to average agree for one engine, and test 1 of section 1.5 now reads the direction of the difference.

## Short version

On the AMD CPU, one attention layer of tron (the inference program under test) takes about 2 % longer for the model Muse Glimmer when one work array of the attention code starts 0 to 640 bytes after a memory page boundary. The Intel CPU runs the same program file with the same array places and shows no loss, and **no test has yet proved which difference between the two systems causes that** (the top-level question, section 1). A draft code change exists for preview (section 4): its prefetch request removed the loss for Muse Glimmer and 65 % of it for the second model in test builds on the AMD CPU, and the draft build itself has not run on any test machine.

## Words used here

- **tron**: the inference program under test. **rinzler**: its production server. **libtron**: the library with tron's code, linked into rinzler.
- **Muse Glimmer 30B, llama-3.1-8b**: the two models of these tests.
- **PR 5022**: the tron pull request that added the AMX code for Muse Glimmer. It merged on 2026-11-25. **PR 5666**: the draft pull request that places the two work arrays of the Muse Glimmer kernel at a fixed offset [Ref8].
- **AMD CPU, Intel CPU**: AMD EPYC 9654 and Intel Xeon 6962P, the CPU models of the test machines.
- **Engine**: one server process of rinzler with its FPGA cards (the accelerator cards that run the other parts of the model). **Worker**: a CPU thread of an engine that runs the kernel.
- **Nightly test**: the test of the product that runs every night on andoria-b1a3. **Nightly file**: the rinzler file of a nightly package. **Decode rate**: generated tokens per second per user, the number that the nightly test reports.
- **andoria-b1a3**: the AMD machine of the nightly tests. **andoria-07, andoria-11**: two AMD test machines. **delphi-3b35**: the Intel test machine. **sw-dev-01**: the build machine.
- **Kernel**: the compiled attention function of tron for one model shape. In the source, the function `apply_page_range` works through a section of KV pages, and it calls `apply_page_tok` once per KV page and query token. The compiler puts both into one function. It runs on the CPU.
- **KV page**: 64 stored tokens of one user. **K row**: the key vector of one stored token (256 bytes). **V data**: the value vectors of the same tokens. A KV page starts at a memory page boundary.
- **Page visit**: one run of `apply_page_tok`, for one KV page and one query token. Its phases, in order: the fill of the score array, **the loop** (the dot products of the query vectors with the K rows, called the dotter loop in the source), and **the softmax step** with the sum of the V data.
- **Call, place**: a worker makes its page visits in calls of `apply_page_range`, one call per section of KV pages. The place of a visit is its number in the call.
- **Query copies** (`dot_q`): the copies of the query vectors that the loop reads, 4,096 bytes on the stack for Muse Glimmer.
- **Thread-local block**: the per-thread data of the program. The C library puts it at the top of every thread stack, so its size moves the stack frame of the kernel.
- **Score array** (`s_pages`): one row of 64 scores for each query head that shares a K row, on the stack of a worker thread. Muse Glimmer has 16 rows (4,096 bytes), and llama-3.1-8b has 4 rows (1,024 bytes). In tron the loop writes it and the softmax step then reads and writes it.
- **Softmax array**: in the probe builds D to Y the softmax step can write an array of its own (`e_pages`). Then the loop and the softmax step can be placed one by one.
- **Offset**: the start address of an array modulo 4,096 bytes (one memory page). **Slow offset**: 512 for Muse Glimmer, 1,280 for llama-3.1-8b. **Fast offset**: 2,304 and 3,072.
- **Software-attention layer**: a model layer in which the CPU computes the whole attention, without a pass on the FPGA cards. Muse Glimmer has 52 layers. 39 of them are software-attention layers, and 13 have card passes in a decode step (every fourth layer). llama-3.1-8b has no layer with card passes.
- **Layer period**: the time from the attention work of one layer to that of the next layer, from tron's own timers. **Layer time**: the measure of the controlled comparisons, in microseconds (us). It is the mean period of each layer, then the mean over the software-attention layers of an engine, then the mean over the engines. Every layer and every engine has the same weight in it.
- **Tick**: one tick of the CPU time stamp counter. 2,400 ticks are 1 us on andoria-b1a3, and 2,700 ticks are 1 us on delphi-3b35 [Ref10].
- **Pooled**: a second way to average, used by the read-outs of the stored runs [Ref9]. A pooled value divides the total ticks of the layers and engines read by their total count (periods, jobs or key tokens). An engine with more periods has more weight in it. In the runs read, every software-attention layer of an engine has the same count of periods, and that count equals the count of decode steps of the engine. So the two ways give the same value for one engine alone in these runs. One engine alone does not make that true for other data. For the two engines of the AMD runs the two ways differ by up to 0.016 us in one run. Section 1.3 gives one loss in both ways: 5.39 us as pooled layer period, and 5.40 us as layer time.
- **Job, ready pass, pending pass**: a job is the work of one worker for one attention layer of one decode step (one pass of the model in which every user gets one token). Its ready pass visits the KV pages that were complete before the step. Its pending pass visits the pages with the newest token.
- **Join wait**: the time that a worker waits in the join of its job without progress. tron counts it itself. In a software-attention layer the worker waits for the partial results of the other workers. In a layer with card passes the wait also ends when a card pass is ready. **Own time**: tron's timer of the worker's job minus the join wait. It holds the page visits and the merge of the partial results.
- **KV head**: a head of the stored keys and values. 16 query heads share one KV head in Muse Glimmer, and 4 in llama-3.1-8b. Muse Glimmer has 2 KV heads.
- **bf16**: the 16-bit floating-point format of the K rows and the V data.
- **Block**: 16 key tokens in a row inside the loop, which read one memory page of K rows. **Slow block**: a block of 3,072 ticks and more on andoria-b1a3 (the usual block takes 1,536 to 2,047 ticks there).
- **Prefetch request**: an instruction that asks the CPU to load a cache line before the program reads it. **Hardware prefetcher**: a part of the CPU that does this by itself.
- **Probe build**: a test build of tron that is never merged. It reads its settings from the environment at start. **Build E**: the first one, with offsets of both arrays that can be set. **Build P**: build E with a prefetch request that can be switched on. **Build Y**: the newest one, with every timer and switch. **Build M**: tron main `d78690dbf6` without a change, the base of the probe builds.
- **Controlled / exploring**: a controlled comparison has its rule fixed before it runs: 4 pairs of runs, and a verdict against a limit. "Same" means that the whole interval lies between minus the limit and plus the limit. "Differs" means that the whole interval lies outside that range. It has a direction: the first side is slower when the interval lies above the limit, and it is faster when the interval lies below minus the limit. "Open" means neither. An open comparison gets 4 more pairs once, and after 8 pairs it stays open. An exploring read-out gives leads and decides nothing.
- **Limit**: for the AMD comparisons 2.6 us of layer time for Muse Glimmer, and 5.3 us for llama-3.1-8b. The Intel comparisons use the same rule with the limit 1.17 % of the layer time of the fast side. That is 2.6 us over the AMD layer time of 221.82 us. It is about 2.9 us of the Intel layer time of 244 us with AMX off [Ref3].
- **Interval**: the 97.5 % confidence interval of the mean pair difference. It is the mean ± 2.09 standard deviations of the pair differences for 4 pairs, and the mean ± 1.00 standard deviations for 8 pairs. **sd**: the standard deviation of the pair differences.
- **A/B test**: a comparison of two builds or two settings in runs that take turns.
- **Queue**: a list of runs that a script starts one after the other. **Watchdog**: a helper that ends a queue at its stop time.
- **Root**: the admin rights on a machine.
- **AMX on, AMX off**: AMX is the matrix instruction set of the Intel CPU. With `TRON_AMX_DISABLE=1` the Intel CPU runs the same loop as the AMD CPU.
- **Cell G**: Muse Glimmer 30B, 2 engines of 4 FPGA cards, 8 users. The run files name its engines `0-2` (first socket) and `1-2` (second socket). **Cell L**: llama-3.1-8b, 4 engines of 2 cards, 32 users.
- **Run window 1**: our runs on andoria-b1a3 between two nightly tests, from 2026-12-01 11:45 UTC to 2026-12-02 01:47 UTC.
- **Peer session**: another agent session that works for jhan. **Rhys**: Rhys Jordan, the owner of the nightly tests.

## 1. Top-level question, not answered: why does the problem happen on the AMD CPU only?

### 1.1 The question and the request (jhan, 2026-12-02 02:40 UTC, in the chat)

- libtron is one binary, and it runs on both systems.
- The two work arrays have the same offsets in the running processes on both systems. A peer session measured this [Ref3].
- So whatever fix we propose, we have to **prove that a named difference between the Intel system and the AMD system causes the different effect on speed**.

### 1.2 What this investigation covers, and what it does not

- **Not covered.** Run window 1 ran on the AMD machine only. It did not run on the Intel CPU, and it did not test any difference between the two systems.
- The plan asks for it. Its test for "root cause found" says under point 2 that the mechanism must also say why the Intel CPU does not show the effect [Ref2]. That test is not met.
- The proposed fix (section 4) removed the loss for Muse Glimmer in a probe build on the AMD CPU. It does not explain the Intel CPU, and it is not measured there.
- The revision of this file read stored runs of both machines again (the rows "stored runs" in section 1.3). These read-outs describe the two systems. They prove no difference.

### 1.3 What is established about the two systems

The values in parentheses are intervals.

| Fact | AMD CPU | Intel CPU | Kind | Source |
|---|---|---|---|---|
| Offsets of `s_pages` and `dot_q` in one program file | the same on both CPUs in all 5 measured cases (4 program files, one of them at two settings of the C library) | the same | measured | [Ref3] |
| Probe build E in rinzler (one file on both machines), both arrays at 512 against 2,304, AMX off on the Intel CPU | layer time +2.44 % (+1.58 to +3.29 %), "differs", 8 pairs | -0.13 % (-0.90 to +0.65 %), "same", 4 pairs | controlled | [Ref3] |
| Nightly file of 2026-11-26, its own offset 512 against 3,968 | decode rate +3.22 % at 3,968 (+2.90 to +3.54 %), 4 passes on andoria-07 | layer time -0.05 % (-0.51 to +0.40 %), "same", 8 pairs (AMX off). +0.22 % (-0.35 to +0.79 %), "same", 4 pairs (AMX on) | controlled | [Ref3] |
| Join wait per job in the software-attention layers, slow offset against fast offset, in the runs of the build E row | +35.14 % (+28.01 to +42.28 %), 8 pairs. That is +6,633 ticks per job. | +3.07 % (-5.53 to +11.68 %), 4 pairs. That is +732 ticks per job. | exploring, stored runs | [Ref9] |
| The same join wait in the Intel runs of the nightly file row, AMX off | not read | +1.31 % (-2.80 to +5.41 %), 8 pairs. That is +306 ticks per job. | exploring, stored runs | [Ref9] |
| Own time of the workers per key token of the CPU in the software-attention layers, at the fast offset, in the runs of the build E row | 343 ticks, which is 143 ns | 563 ticks, which is 209 ns (AMX off) | measured, stored runs | [Ref9] |
| Machines tested | three machines (andoria-b1a3, andoria-07, andoria-11), all with the EPYC 9654. All show the loss. | one machine (delphi-3b35). It shows no loss. | measured | [Ref1] [Ref3] [Ref12] |
| Engines and CPU sockets in these runs | 2 engines, each on its own socket, with 4 users per engine | 1 engine on one socket, with 4 users | read from the run records | [Ref10] |
| CPU use that the run scripts sampled before each run (no sample during a run) | all CPUs of the machine 0.01 to 0.12 % busy, in the 690 run records of run window 1 | our socket 0.01 to 0.34 % busy, and the other socket 42.40 to 42.70 % busy with the work of other users, in the 52 run records of the rinzler runs | measured before the runs | [Ref1] [Ref3] |
| Worker threads of one engine | 70 and 71, each on its own CPU core. They spread over 12 groups of 8 cores, and each group shares one third-level cache. | 55, each on its own CPU core. All share one third-level cache. | read from the run records | [Ref10] |
| Workers that take part in the attention of a decode step | 66 to 70 | 51 to 54 | read from the run records | [Ref10] |
| Huge pages (memory pages of 1 GiB) that one engine gets | 44 | 16 | read from the run records | [Ref10] |
| First-level data cache | 32 KiB, 8 ways, 64 sets | 48 KiB, 12 ways, 64 sets | read from the machines | [Ref6] |
| Second-level cache | 1 MiB, 8 ways | 2 MiB, 16 ways | read from the machines | [Ref6] |
| Third-level cache | 32 MiB, shared by 8 cores | 432 MiB, shared by 72 cores | read from the machines | [Ref6] |
| Linux kernel and C library | andoria-b1a3: kernel 5.15.0-185, glibc 2.35. andoria-11: kernel 6.8.0-138, glibc 2.35. Both show the loss. | kernel 6.8.0-138, glibc 2.35 | read from the machines | [Ref12] |

What follows from this table without a new test:

- The place of the arrays is not the difference. One program file has them at the same offsets on both CPUs [Ref3].
- The version of the Linux kernel and the version of the C library are not the difference. andoria-11 shows the loss with the versions that delphi-3b35 runs [Ref12].
- The stored Intel runs cannot resolve a small increase of the join wait at the offset 512 [Ref9].
  - Both Intel point estimates are positive (+3.07 % and +1.31 %). The intervals allow up to +11.68 % and +5.41 %.
  - No limit for "same" was fixed for the join wait before the runs. The controlled verdict "same" of the Intel runs belongs to the layer time.
  - Both Intel intervals lie below the AMD interval (+28.01 to +42.28 %).
- On the AMD CPU the join wait grows at the slow offset, and the growth is smaller than the loss. In the software-attention layers of the runs of build E the join wait per job grows by 6,633 ticks (2.76 us), and the layer period grows by 12,944 ticks (5.39 us) [Ref9]. Both are pooled values. The layer time of the same runs grows by 5.40 us. So the longer join wait is not an account of the whole loss.

What run window 1 adds for the AMD side (all on andoria-b1a3) [Ref1]:

- The loss follows the softmax array alone, by the addresses of its rows (controlled: +5.27 us "differs" with the score array at a fast offset on both sides).
- Stages of a job (exploring, 5 builds with stage timers, means per job over all workers and all decode layers): the ready pass changes by -0.4 to +1.2 % at the slow offset, and the pending pass by -2.4 to -0.1 %. The join stage gets longer (section 3.2).
- Blocks (exploring): with the softmax array at 512, 13 of 100 blocks of K rows take about twice as long, against 9 of 100 at 1,280.
- The worker that completes a KV head during its ready pass (exploring, build J, all decode layers): its ready pass is 5,495 ticks longer at the slow offset. This timer names a worker for each KV head. It does not name the last worker of a whole layer.
- Counters (exploring), as events per million bf16 multiply-add operations: at the slow offset, 923 requests of the first-level stream prefetcher find their line in the second-level cache, against 977 at the fast offset (-5.5 %). 169 lines come into the first-level cache by demand from the third-level cache or from the second-level cache of another core of the same group, against 123 (+37 %). The counter cannot tell these two sources apart [Ref7].
- The prefetch request of build P removes the loss for Muse Glimmer (controlled, "same"). It asks for the K row 8 tokens ahead, and near the end of a KV page it reaches into the first V data (section 4).

### 1.4 What is not established

1. **Which part of the AMD CPU reacts to the offset.** Section 3 lists what is refuted.
2. **Whether the Intel result is a result of the CPU or of the test set-up.**
   - One socket carried one engine with 4 users on both machines [Ref10]. That is the requested work. The CPU use during the runs was not sampled, so an equal load is not shown.
   - Two things differ in the set-up. The other socket carried our second engine on the AMD machine and the work of other users on the Intel machine. An engine had 70 and 71 workers on the AMD machine and 55 on the Intel machine.
   - The AMD records hold no comparison of the two offsets with one engine. Their cells have 2 or 4 engines [Ref1] [Ref12].
   - A higher user count did not bring the effect to the Intel CPU in one earlier scan (exploring, 2026-11-28). That scan ran 8 users on the one engine with runtron (the command-line tool of tron). Its layer time spans 0.37 % (AMX off) and 0.40 % (AMX on) over 8 settings of the stack position. At one of the 8 settings the arrays lie at offset 448, which is inside the range that is slow on the AMD CPU [Ref3].
   - On the AMD CPU the workers wait longer in the join at the slow offset, and 66 to 70 workers take part in that join. So the number of workers can matter. It is not tested.
3. **Whether the Intel CPU shows the small effects without the loss.**
   - The stored Intel runs hold the layer time, the decode rate and tron's own statistics. The join wait is read from them (section 1.3). That read-out cannot resolve a small increase.
   - They hold no timers for slow blocks or for the phases of a visit. Those timers exist only in the probe builds H and later, and the Intel runs used build E and the nightly files [Ref3].
4. **Why the Intel workers need 1.46 times the own time per key token with AMX off** (209 ns against 143 ns in the software-attention layers, with one rinzler file on both machines) [Ref9].
   - No record looks at it.
   - The own time holds the loop, the softmax step and the merge. Which of them takes longer on the Intel CPU is not measured.
   - It can matter for the question (row 7 of section 1.5).

### 1.5 Differences between the two systems, and the test that would prove or refute each

| # | Difference | State | Test | Needs |
|---|---|---|---|---|
| 1 | Test set-up: 1 engine with 55 workers on Intel, 2 engines with 70 and 71 workers on AMD | open | On an AMD machine, compare 512 against 2,304 in two parts of one queue: one engine with 4 users, and two engines with 8 users as the control. Both parts use build E and the worker map of the stored runs. The one engine is engine `0-2` of cell G. The primary read-out is the layer time of engine `0-2` alone, in both parts. The usual layer time of a run with two engines is the mean of both engines, so it is not the quantity that a run with one engine gives. In the stored 8 pairs of build E the loss of layer time is +4.43 us (+2.63 to +6.22 us) on engine `0-2` and +6.37 us (+3.04 to +9.70 us) on engine `1-2` (exploring read-out). The published +5.40 us is their mean [Ref9]. Plan 8 pairs for each part. With 4 pairs the interval of one engine reaches est. 3.7 us to each side of the mean, from the sd of the stored pair differences (1.79 us). Fix the rule for this read-out before the run. Report the absolute layer time of engine `0-2` for both sides of each part. Read the direction of the difference, not only the word "differs". The difference is the layer time of engine `0-2` at 512 (side A) minus its layer time at 2,304 (side B), and the limit is 2.6 us. The control reproduces the loss when its whole interval lies above +2.6 us. The run script calls that "differs, side A is slower". In the stored 8 pairs the interval of engine `0-2` begins at +2.63 us, which is 0.03 us above the limit. So the control can come out "open" in a new queue. A control with "same", with "open" or with a whole interval below -2.6 us does not reproduce the loss, and the test then decides nothing. With a control that reproduces the loss, the one-engine part has four outcomes. (a) Its whole interval lies above +2.6 us: a loss above the limit does not need the second engine under these settings. The second engine can still change the size of the loss. The AMD CPU then shows a loss at the engine count of the Intel runs. The worker count still differs (70 against 55). (b) "Same", its whole interval lies between -2.6 and +2.6 us: a loss above the limit needs the second engine under these settings. The Intel runs had one engine. So they did not test the condition of the loss. (c) A reversal, its whole interval lies below -2.6 us: the offset 512 is then the faster one with one engine. The run script calls that "differs, side A is faster". A loss above the limit needs the second engine in this case too. No hypothesis of this file predicts a reversal. (d) "Open" after the 8 pairs: whether the loss needs the second engine stays undecided. An interval from +1 to +4 us is such a case. It crosses the limit. The layer time over both engines of the control still describes the whole system. A run with 55 workers needs a changed resource map of tron (the file that gives an engine its CPUs). That map is not prepared. | An AMD machine with cards, est. 45 min for 38 runs (2 parts of 8 pairs, and 6 reference runs). No root. A cell with one engine is new in the settings file of the run scripts. |
| 2 | The Intel CPU may show the small effects (more slow blocks, shorter softmax step) and no loss | open. The join wait is read from the stored runs, and a small increase is not resolved (section 1.3). | Run probe build Y on delphi-3b35 with AMX off: softmax array at 512 against 1,280, and tron as it is at 512 against 2,304. Read the time of a usual block first. The limit of 3,072 ticks is a value of the AMD machine. Then read the share of slow blocks and the phases by place, as absolute values for each offset. | delphi-3b35 (our half), est. 40 min. The timers work without counter access. |
| 3 | First-level data cache: 8 ways against 12. One page visit of Muse Glimmer touches about 40 KiB (K rows 16 KiB, V data 16 KiB, the score array and the query copies with 4 KiB each). Over a whole visit that is 10 cache lines per cache set, at every offset of the score array. | hypothesis, not tested, and not complete. The count of 10 lines does not change with the offset. What can change with the offset is which K and V rows share a cache set with the rows of the array while these are in use. That occupancy is not measured. | A probe switch with two settings of about equal work. Setting A reads est. 16 KiB of extra data in every visit: 4 more lines in each cache set, 14 in all. Setting B reads one extra memory page of 4 KiB four times: 1 more line in each set, 11 in all. The hypothesis predicts for the Intel CPU that the offset effect appears with setting A and not with setting B. An effect with both settings, or with none, speaks against it. Report the absolute layer time and block time of both offsets for each setting. The extra reads slow both offsets, and they change the access stream (the order of the memory reads) as well as the cache load. | One new probe build, both machines. |
| 4 | Hardware prefetchers: each vendor builds its own set (5 on the AMD CPU [Ref7]) | hypothesis. Two exploring counter read-outs on the AMD side fit it (section 1.3). | Switch the AMD prefetchers off one by one, and report the absolute times of both offsets for each setting. A closed gap alone decides nothing: a prefetcher that is off can slow the fast offset down to the slow one. Three readings. (a) The fast offset slows down to the slow one, and the slow one stays: the slow offset had lost the help of that prefetcher. (b) The slow offset gets as fast as the fast one: that prefetcher does harm at the slow offset. (c) Both offsets change by the same amount, and the gap stays: that prefetcher is not the part. The test names a part of the AMD CPU. Alone it does not say why the Intel CPU differs. | Root on an AMD machine, and a restore of the CPU registers that runs by itself. See section 6. |
| 5 | Counters of the cache and the prefetchers on the Intel CPU | not measured | The counter comparison of step C1 [Ref1] on delphi-3b35. | Counter access on delphi-3b35 (closed for our account today). |
| 6 | Load on the other socket. On delphi-3b35 the other users had it 42.40 to 42.70 % busy before the runs. On andoria-b1a3 it carried our second engine. | not tested | The one-engine part of test 1 gives the AMD side a quiet second socket. The loss is then measured with a busy and with a quiet second socket. The Intel side is measured with a busy second socket only, and we cannot quiet it: other users own that socket. | - |
| 7 | Pace of the kernel: in the software-attention layers the Intel workers need 209 ns of own time per key token (AMX off), and the AMD workers need 143 ns [Ref9]. The time of the loop alone is not measured on the Intel CPU. | hypothesis of the revision, not tested: a slower loop gives the hardware prefetchers more time per K row. Two exploring observations of build D on the AMD CPU [Ref4]. (a) With a memory fence at every key token a block takes about 60 % longer at both offsets. The block difference between the offsets is then +7.5 ticks (sd 35.6 ticks), against +80.8 ticks (sd 15.1 ticks) without the fence. The layer time of that comparison is "open" (+1.07 us, -0.77 to +2.91 us). The memory fence also changes how writes complete, so the observation does not separate the pace from the writes. (b) With the fence `lfence` at every key token a block takes 14 to 16 % longer, and the block difference is +145.9 ticks (sd 27.5 ticks). The layer time of that comparison is "open" (+5.25 us, +2.05 to +8.44 us). | A probe switch that waits a fixed time at every key token and touches no memory, and a control switch that waits the same total time once per page visit. Take the wait from the loop time per key token that test 2 measures on the Intel CPU, not from the own time. Report the absolute block time of both offsets for each setting. The hypothesis predicts that the block difference goes to zero with the wait per key token and stays with the wait per visit. A gap that closes in both settings, or in none, speaks against it. | One new probe build (it can be the build of test 3), an AMD machine. |
| 8 | Second-level cache, third-level cache with 8 against 72 cores, huge pages per engine (44 against 16), memory speed, firmware settings | no hypothesis, no test | The stand-alone test program below would let us vary some of them. | - |

**What counts as a proof.** The plan asks three things of a cause: it is named, it predicts, and it causes. "Causes" means that one change that must remove the effect removes it, and one change that must not matter does not matter [Ref2]. For the question of this section:

- Each test states its prediction before the run, as the absolute times at both offsets and not only as their difference. A closed gap is not enough: a change that slows the fast offset also closes the gap.
- A verdict "open" leaves the question of its test undecided. It is not a "same". A verdict "differs" counts only with its direction.
- Each test has a control. The two-engine part of test 1 must show the loss on engine `0-2`, with its whole interval above +2.6 us. Setting B of test 3 and the wait per visit of test 7 are changes that the explanation says must not matter.
- The result ties to both systems. Either the change removes the loss on the AMD CPU (tests 1, 4 and 7), or it brings the loss to the Intel CPU (test 3).
- Tests 2 and 5 describe the Intel side and prove nothing alone. Test 4 names a part of the AMD CPU. It needs test 2 or test 5 beside it to show what the Intel CPU does at the same offset.

A second way to the same proof: a stand-alone test program that shows the effect without FPGA cards. The program of step 3 has only the loop, and it did not show the slow range [Ref1]. The softmax step is the part that decides, so the program needs the softmax step, the V sum and a call with several visits. With it, both CPUs and a machine with root can be tested without the servers.

## 2. Context: how we got here

```
PR 5022 makes the thread-local block of the program larger
        |                     (one program file, both CPUs)
        v
the stack frame of the kernel moves, and s_pages lands
512 bytes after a memory page boundary
        |                          (measured on both CPUs)
        |
        +--> Intel CPU: layer time the same
        |         (controlled, "same")
        |         why?  -> section 1, not answered
        v
AMD CPU: 10 of 100 blocks of K rows take about twice
as long, against 8 of 100 at a fast offset   (exploring)
        |
        v
the worker that completes a KV head in its ready pass
completes it later, and the mean join wait per job
grows                                        (exploring)
        |     (software-attention layers, pooled values:
        |      the join wait grows by 45 to 51 % of what
        v      the layer period grows, sections 1.3, 3.2)
layer time +3.4 to +6.0 us (about 2 %)      (controlled)
nightly decode rate on the AMD machine lower
```

- 2026-11-26: the nightly decode rate on the AMD machine drops with the first file that holds PR 5022.
- 2026-11-28 to 11-30: the fix work finds the stack position, and draft PR 5666 places the two work arrays of the Muse Glimmer kernel at a fixed offset [Ref8].
- 2026-11-30: jhan asks on the PR why a move of data changes the speed. Plan: `status/PR5666-root-cause.md` [Ref2].
- 2026-12-01 00:36 UTC: jhan orders the execution on andoria-b1a3. Two decisions of jhan: the stop of the nightly engines is allowed for this task, and the runs start when the nightly test releases the machine.
- 2026-12-01: a peer session measures the Intel side and answers the PR comment [Ref3].
- 2026-12-01 11:45 to 2026-12-02 01:47 UTC: run window 1, with 690 runs of 15 probe builds and 2 nightly files. Every queue ended with a clean machine [Ref1].
  - 18 probe builds were made for the window (P to Y). 14 of them have runs, and so has build E from before. The builds R, U, W and L have no run.
  - The record counts 436 runs. That count is too low: its script skipped 254 run records [Ref1].
- 2026-12-02 02:40 UTC: jhan asks for this file and names the top-level question of section 1.

## 3. Where we are

Result page with every chart and table: https://claude.ai/artifact/LGyDkdvZGwj9HqejBatRLY [Ref4]. Record with every design, prediction and result: [Ref1].

### 3.1 Controlled comparisons (AMD CPU)

| Comparison (slow side against fast side) | Layer time | Verdict |
|---|---|---|
| Muse Glimmer, score array at 512 against 2,304, 10 probe builds | +3.4 to +6.0 us (about 2 %). The 6 decided ones: +3.9 to +6.0 us | "differs" in 6, "open" with the whole interval above zero in 4 |
| The same with the prefetch request of build P | +0.53 us (-0.39 to +1.46 us) | "same" |
| Request on against off, both at the fast offset | +0.03 us (-1.03 to +1.10 us) | "same" (8 pairs) |
| Softmax array at 512 against 1,280, score array at 2,304 on both sides | +5.27 us (+3.07 to +7.47 us) | "differs" |
| Only extra reads next to the softmax array | +0.31 us (-0.91 to +1.54 us) | "same" |
| llama-3.1-8b, 1,280 against 3,072 | +54.6 us (build P). +34.3 us (build X) | build P: "differs". Build X: no valid verdict, noisy queue |
| llama-3.1-8b with the request of build P | +19.3 us | "differs" (the request removes 65 %) |
| llama-3.1-8b, request on against off at the fast offset | +2.10 us (-1.31 to +5.51 us) | "open" |
| llama-3.1-8b, softmax array at 1,280 against 3,072, score array at 3,072 on both sides | +21.3 us (build X) | no valid verdict, noisy queue |

Two limits of this table:

- "Open" means not decided. The rule gives an open comparison 4 more pairs once. The open comparisons of this table did not get them in run window 1 [Ref1].
- The two values of build X come from a queue that is noisy by the rule. The three reference runs of one nightly file span 7.1 us (942.7 to 949.8 us), and the limit is 5.3 us. By the rule the verdict of a noisy queue is not used, and the queue runs once more. The window ended before that. So the two values have no valid verdict. The queue itself printed "differs" for both, and the differences are 6.5 and 4.0 times the limit [Ref1].

### 3.2 Exploring results (AMD CPU)

- **Longer join waits, and an account of the loss that is not complete.**
  - Muse Glimmer, 5 builds with stage timers. The values are means per job over all workers and all decode layers of a build. The ready pass changes by -0.4 to +1.2 % at the slow offset, and the pending pass by -2.4 to -0.1 %. The join stage is 3,131 to 5,205 ticks longer.
  - Single workers differ from these means. In build J the join stage is longer for 138 of the 139 workers with jobs. It is 149 ticks shorter for one of them (worker 38 of engine `0-2`).
  - Build J, all decode layers, pooled values: the join wait itself grows by 3,333 ticks per job (1.4 us), and the layer period grows by 7,912 ticks (3.3 us).
  - Build J, the 39 software-attention layers, pooled values: the join wait grows by 4,476 ticks per job (1.87 us), and the layer period by 9,957 ticks (4.15 us) [Ref9]. The layer time of the controlled comparison of build J grows by 4.15 us too. For build E the pooled values are 6,633 and 12,944 ticks (section 1.3). So the join wait grows by 45 to 51 % of what the layer period grows.
  - The result page explains the rest of the period with a hypothesis that no run tested: each of the two KV heads has its own last worker.
  - The worker that completes a KV head during its ready pass (build J, all decode layers): the KV head is complete 5,543 ticks later at the slow offset, and the ready pass of that worker is 5,495 ticks longer. The timer names a worker for each KV head. It does not name the last worker of a whole layer.
  - llama-3.1-8b (build X, noisy queue, no layer with card passes): the mean page visit is 3.0 % faster at the slow offset, the join wait summed over the workers is 3.3 times as long, and the layer period is 3.6 % longer.
- **Slow blocks.** With the softmax array at 512, 13 of 100 blocks of K rows take about twice as long. At 1,280 it is 9 of 100. In tron as it is, it is 10 of 100 at 512 against 8 of 100 at 2,304.
- **Time moves between visits.** The softmax step of the first visit of a call gets 590 to 1,030 ticks shorter. The loop of the next visit gets 540 to 990 ticks longer.
- **Addresses, not order.** The share of slow blocks follows the offset of the softmax array, in a scan with one run per offset:
  - 10.4 to 13.5 % at the offsets 0 to 640,
  - 9.7 to 10.7 % at 2,176 to 3,328, and 10.2 to 10.6 % at 3,840 and 3,968,
  - 8.1 to 9.9 % at the other offsets.
  - These offsets do not move with the score array or the query copies. A rotated order of the rows changes nothing. The rows add up, and no single row carries the effect.
- **Fetching the lines of the softmax array before the softmax step halves the effect.** It does not remove it.

### 3.3 Refuted or not supported

- The place of the score writes of the loop decides (H1a, H1b, H1c of the plan as worded): refuted.
- The first V data waits for the score writes of the first head (H7): refuted.
- The pending pass, the FPGA cards or the new K and V rows are late (W1 to W3): not supported.
  - For the FPGA cards (W2): the layer time is the mean over the 39 software-attention layers, and these have no card pass. The record gives another reason. It says that 51 of the 52 layers have no card pass. The stored statistics show card passes in 13 of the 52 layers [Ref1].
- The shared section counter is slow (X2, X3): refuted.
- One address class, one user or the newest pages carry it (Y1, Y2): not supported.
- The first writes to new score lines start it (Z2): not supported.
- The start or the end of the access stream of the softmax step decides (S1): refuted.
- A memory page boundary inside the array is needed: refuted.
- Only the rows of the first and the last head count (M): refuted.

### 3.4 State of the plan

| Step of the plan [Ref2] | State |
|---|---|
| 1 Desk model and vendor texts | done |
| 2 Counters in rinzler | done (step C1) |
| 3 Test program shows the slow range | done, with the result that it does not show it |
| 4 Switches that separate the hypotheses | done as probe builds in rinzler, because of step 3 |
| 5 Confirm in tron | done for both models on andoria-b1a3, with the limits of section 3.1. **Left: the repeat of the Muse Glimmer comparisons on a second AMD machine.** |
| 6 Write the result | the result page exists. The PR text is not changed. |

The test "root cause found" of the plan is **not met**: no mechanism is named, the llama-3.1-8b curve (slow at 0 to 128, 1,280 to 1,536 and 2,304 to 2,560) is not predicted, and the Intel CPU is not explained.

## 4. The proposed fix: a prefetch request for the K rows (draft, for preview)

**What it is.** A code change in the loop of the kernel. Before the loop works on a key token, it asks the CPU for the K row that it will read 8 tokens later, with one prefetch instruction per cache line of that row. The K rows of the two measured models have 256 bytes, which gives 4 instructions per key token. The loop is a template over the head size, so another row size gives another count.

**The draft.** File `exec/amd-mech-20261130/draft-k-prefetch.patch`, against tron main `da12ea94c2`. Local branch `jhan-k-prefetch-draft` (commit `d75c66968e`), never pushed. It is the request of probe build P with a fixed distance of 8 tokens in place of the setting.

```diff
--- a/h/tron/models/self_attention.hpp
+++ b/h/tron/models/self_attention.hpp
@@ -1951,6 +1951,24 @@ struct self_attention {
           relevant_k_tokens++;
           if (!keys.valid()) keys = page.template k<geometry.kv>(slot, kv_head);
           const auto k = keys[i];
+          // Ask the CPU for the K row that this loop reads k_prefetch_tokens
+          // tokens later, with one prefetch instruction per cache line of the
+          // row. On the AMD EPYC 9654 the CPU fetches the K rows ahead less
+          // well when s_pages starts 0 to 640 bytes after a memory page
+          // boundary, and single memory pages of K rows then take about twice
+          // as long to read. With the request the time of a layer no longer
+          // depends on that place. A request past the last K row of the page
+          // reads no memory and cannot fault.
+          {
+            constexpr size_t k_prefetch_tokens = 8;
+            constexpr size_t cache_line_bytes = 64;
+            const size_t row_bytes = operation_head_size * sizeof(k.data[0]);
+            const char* const ahead =
+                reinterpret_cast<const char*>(&k.data[0]) + k_prefetch_tokens * row_bytes;
+            for (size_t line = 0; line < row_bytes; line += cache_line_bytes) {
+              __builtin_prefetch(ahead + line);
+            }
+          }
           for (size_t offset = 0; offset < operation_kv_mul; ++offset) {
             s_pages[offset][i] = dot_q[offset](k);
           }
```

**State of the draft build** [Ref11].

- It compiles: built and staged on sw-dev-01 from 02:44:42 to 02:55:33 UTC on 2026-12-02. The compile step took 648 s. The rinzler file has the sha256 `9491789a023603a1`, and the staged build is `swdbuild.a-d75c6696`.
- The unit test of the kernel passes: `t_llama_unit`, 265,750 assertions in 83 test cases. One test case is left out. It needs a file system mount that the build machine does not allow (FUSE). A prefetch request changes no result. So this test shows only that the change builds and runs.
- The compiled kernels hold the request: each of the two kernels of the draft build has 4 `prefetcht0` instructions. They ask for the memory 2,048 bytes behind the K row in work, which is the K row 8 tokens later. Build M has none.
- The listing check (a comparison of the compiled instructions of two builds) set the draft build against build M. Build M is 23 commits older than the base of the draft (`d78690dbf6` against `da12ea94c2`). The dot-product blocks are equal: 23 and 23 instructions for Muse Glimmer, 67 and 67 for llama-3.1-8b.
- No build of `da12ea94c2` without the change exists. So the check cannot say which other differences come from the draft and which from the 23 commits.
- The frame of the llama-3.1-8b kernel has 10,688 bytes in the draft build and 10,752 bytes in build M. So its arrays can lie at another offset. Every A/B test of the draft has to measure the array offsets of both sides first.
- How to read an A/B test of the draft when the offsets of the two binaries differ:
  - The plain test of the base build against the draft build, each at its own offsets, gives the effect of shipping the whole binary. That effect holds the new instructions and the new placement together.
  - A difference belongs to the prefetch request alone only when both sides have equal offsets. One way: move the stack of one binary with the C library setting (`GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes>`) until the measured offsets match. The other way: one binary with a switch for the request. Probe build P has that switch, and the rows "request on against off" of section 3.1 are of that kind.
- No run on a test machine has used this build.

**What is measured for this request (probe builds, AMD CPU, layer time).** See the rows of section 3.1. Three details:

- The request with the verdict "same" is the one of build P. Near the end of a KV page it reaches past the K rows into the first V data. The V data follows the K rows in memory. The draft has this form.
- A request that stays inside the K rows of the page is "open" by the rule in two builds: +0.89 us (-1.62 to +3.39 us) in build V, and +1.44 us (-1.40 to +4.27 us) in build Z.
- A request for the first V data alone is "open" by the rule too: +3.85 us (+0.88 to +6.82 us).

**What is missing before this can be a PR.**

1. The answer to section 1. Without it we cannot say why the change is needed on one CPU only.
2. A build of `da12ea94c2` without the change. Every A/B test of the draft needs it as the other side, and the listing check needs it as the right base.
3. The Intel CPU: an A/B test of the change on delphi-3b35 with AMX on (production) and with AMX off. With AMX on, the loop works on 4.8 % of the key tokens of the CPU [Ref3], so the cost is expected to be small. It is not measured.
4. The decode rate (the number of the nightly test) on the AMD CPU, for both models. The probe runs measured the layer time, not the decode rate.
5. llama-3.1-8b: the request removes 65 % of the loss. What removes the rest is not known. What the request costs at the fast offset is "open" for this model (section 3.1).
6. A second AMD machine (the open part of step 5).
7. The relation to PR 5666. The request does not depend on the place of any array, so it could replace the placement of that PR or go in beside it. This is jhan's choice.
8. tron main has no prefetch instruction in `h/` or `src/` at `da12ea94c2`. So this would be the first one, and a reviewer may ask for a shared helper.
9. The comment of the draft. It states readings of exploring data as facts ("the CPU fetches the K rows ahead less well"). Its last sentence says that a request past the last K row "reads no memory". That is misleading: such a request cannot fault, and it can load the first V lines into the cache. The comment needs new words before a PR.
10. The address arithmetic of the draft, a code correction before a PR.
    - The struct `kv_block` of tron holds the K array `k` and, behind it, the V data `v` [Ref13].
    - For the last 8 key tokens of a full page the draft starts at an element of `k` and adds past the end of `k`. The address then lies in `v`, up to 2,048 bytes deep.
    - The two members lie next to each other in memory, and a prefetch instruction does not fault. That does not make the pointer arithmetic valid C++. An addition that leaves the array has undefined behavior, and the compiler manual asks for a valid address expression [Ref13].
    - The correction: take the address of the K lines from `k`, and take the address of the intended V lines from `v`.
    - Keep both parts apart and visible. The request with the verdict "same" reaches into the V data, and the request for K rows alone is "open" in two builds.
    - The corrected code is a new binary. The measured verdicts do not carry over to it without a new test.
    - The diff above stays as the commit has it.

## 5. Next steps, in the recommended order

| # | Step | Answers | Machine | Est. | Needs jhan's word |
|---|---|---|---|---|---|
| 1 | AMD comparison of 512 against 2,304 with one engine and 4 users, and with two engines as the control, build E, one queue, 8 pairs per part. Read engine `0-2` alone in both parts | section 1.5 test 1 | an AMD machine with cards | 45 min | the machine |
| 2 | Build Y on the Intel CPU, AMX off: the time of a usual block, slow blocks and phases at the two offsets | section 1.5 test 2, and the Intel pace of test 7 | delphi-3b35, our half | 40 min | no (default machine). Measure the load first. |
| 3 | One new probe build with the switches of tests 3 and 7: extra data per visit in two settings, a wait per key token, and a wait per visit as its control | section 1.5 tests 3 and 7 | both | 1 build, 3 h | the AMD machine |
| 4 | Correct the address arithmetic of the draft. Build `da12ea94c2` without and with the change. Then the A/B test on the Intel CPU, AMX on and off, read by the rule of section 4 | section 4 points 2, 3 and 10 | sw-dev-01, then delphi-3b35 | 2 builds of 11 min, 1 h runs | no |
| 5 | Decode rate of the corrected draft change on the AMD CPU, both models, and the repeat on a second AMD machine | section 4 points 4 and 6, step 5 of the plan | AMD machines | 2 h | the machines |
| 6 | Test program with the softmax step and several visits per call | a way to test both CPUs without cards | any | half a day | no |
| 7 | Prefetchers off, one by one | section 1.5 test 4 | an AMD machine with root | 1 h | yes, and Rhys or the owner of the machine |

- Steps 1 and 2 come first. They are cheap, and they can decide what the Intel result means. A verdict "open" in step 1 leaves that undecided, and so does a control that does not reproduce the loss (section 1.5, test 1).
- Step 7 tests the parts of the AMD CPU directly, and it is the only step that needs root. Its result needs the three readings of section 1.5.
- Every step reports the absolute times of both offsets and the result of its control. A closed gap alone is not a result (section 1.5).
- For step 2, the peer session's scripts ran rinzler on delphi-3b35. They are in `exec/pr5666-intel-amd-20261201/l2/` [Ref3].
- All times in the column "Est." are estimates. The build time of step 4 is the time of the draft build (648 s) [Ref11].

## 6. Three points that the report of 2026-12-02 01:54 UTC worded badly

The first session wrote that report in the chat. jhan asked about three of its sentences.

- **"My recommendation: take the prefetch request for the key rows forward as the general fix."** Meant: make the code change of section 4 the fix that goes into tron. It is a proposal, not a decision.
- **"A second run window. I recommend it only if the PR text needs the named cause."** This was too narrow. The search for the cause can stop if jhan does not need it. The proposed fix still needs test runs (section 4), and section 1 needs runs on both CPUs.
- **"Prefetchers off. [...] It needs root, so it needs Rhys."** It blocks one test, not the work. The plan says the same: "The plan also works without it" [Ref2]. The steps 1 to 6 of section 5 need no root. Two limits apply: switching a prefetcher off writes a CPU register, and jhan's rule for andoria-b1a3 forbids that ("Change no kernel setting and no CPU register there. Nothing restores them."). So this test needs another AMD machine or an exception with a restore that runs by itself.

## 7. Machine state and rules

- andoria-b1a3: our last process ended 2026-12-02 01:47:19 UTC. The cleanup check was clean, the lease file (the file that says whether the nightly test holds the machine) was absent, and we left the nightly engines down, as the rule says [Ref5].
- The nightly test of 2026-12-02 started as usual after our window. GitHub run 46800223144 began at 03:07:31 UTC. At 03:27 UTC the lease file said `busy`, and the two nightly engines were up [Ref1].
- The check of the end of that nightly test is open. The first session had scheduled it for 12:12 UTC, and the schedule ended with that session at 04:24 UTC. A session checks by hand after about 11:45 UTC: `gh run list -R positron-ai/systems_test --workflow system_ci_genoa96_rinzler.yaml --limit 3`.
- Left on andoria-b1a3: the script copies `scripts-01` to `scripts-18` in the queue folder [Ref5]. The record does not say that the unpacked builds under `/var/tmp/jhan/l2-arm-<letter>` were removed. So they are probably still there. No process uses them.
- A new run window on andoria-b1a3 needs jhan to name the machine for the task. jhan's yes for the engine stop was "Yes, for this task" on 2026-12-01, and the record reads it as a standing yes for the root-cause task [Ref1]. A second window would serve the question of section 1, so ask again before it.
- Rules of the machine: `~/workspace/notebook/handoffs/andoria-b1a3.md` and the run scripts in `exec/amd-mech-20261130/b1a3/`. Every queue gets a stop time (02:10 UTC), a watchdog and a cleanup check. Newest script copy on the machine: `scripts-18`.
- delphi-3b35: we own the second half of the FPGA cards (`--instance 1,2`). Measure the load before every timed run and report it. In the samples before the peer session's 52 rinzler runs, the other socket was 42.40 to 42.70 % busy [Ref3]. Counters are closed for our account.
- Left on delphi-3b35 by the peer session: the rinzler files of the builds E, M and S and of two nightly files under `/var/tmp/jhan/l2-arm-{E,M,S,x,y}` (952 MB), and its script copies [Ref3]. Build Y is not there.
- Nothing of this work is pushed. PR 5666 is a draft at head `31d665ab90`. No PR text, label or CI run was changed.

## 8. Traps of the probe builds and queues

- In builds Q and later the default is two arrays. Every run of tron as it is needs `TRON_PROBE_W_IS_S=1`, also for llama-3.1-8b.
- A change in the statistics code can change the loop of the kernel (build X: 84 instead of 75 instructions). Run `exec/amd-fix-20261128/kernel-pair.py` after every build, and put a base comparison of the same build into every run list.
- `__builtin_prefetch(p, 1, 3)` gives the instruction `prefetcht0` on this target, not a write prefetch.
- `queue-pairs.sh` has 4 pairs fixed. For exploring run lists use `queue-extra.sh` with single runs and a shared reference setting. Read them with `settings-table.py` and `place-table.py`.
- The share of slow blocks is the most sensitive read-out: single runs spread by 0.1 to 0.7 points, and the effect is 2 to 5 points.
- The limit of 3,072 ticks for a slow block holds for andoria-b1a3. Another machine has another tick rate and another loop time.
- Arm letters are case-sensitive (an arm is the build or file that a run tests): the builds X and Y are not the nightly files x and y.
- A commit on the agent machine needs `--no-verify` after hand checks. The commit hook is missing there.

## 9. Decisions for jhan

1. Which AMD machine steps 1, 3 and 5 of section 5 may use, and when.
2. Whether the search for the cause inside the CPU goes on (steps 3, 6 and 7), or stops with "not identified" once section 1 has an answer.
3. Whether the draft change of section 4 becomes a PR, and how it relates to PR 5666.
4. Prefetchers off: on which machine, and who asks its owner.
5. The budget. The plan proposed two working days [Ref2], and run window 1 used one.

## 10. Files

| File | What it holds |
|---|---|
| `muse-glimmer/status/PR5666-root-cause.md` | The plan. Step 5 is the section "Step 5: confirm in tron" (line 334). The test for "root cause found" is at line 191. |
| `muse-glimmer/status/12-1-handoff.md.review.md` | The review of this file: every finding, reply and change. |
| `exec/amd-mech-20261130/README.md` | The record: state at the top, every design and prediction, the state table near the end. |
| `exec/results/amd-mech-20261130/` | Results. `window1-report.html` is the result page. `andoria-b1a3/` holds verdicts, timer tables and the runs. |
| `exec/amd-mech-20261130/draft-k-prefetch.patch` | The draft code change of section 4. |
| `exec/amd-mech-20261130/b1a3/` | Run scripts, settings and run lists for andoria-b1a3. `pilot-compare.py` there holds the rule of the controlled comparisons: the verdicts with their direction, and 4 or 8 pairs. |
| `exec/amd-mech-20261130/join-wait-pairs.py`, `join-wait-readout.py`, `engine-facts.py`, `prefetch-count.py`, `run-record-count.py` | The four read-outs of the revision. They read stored files only. `join-wait-readout.py` writes the join wait file with one command. |
| `~/workspace/ai-runs/amd-mech-20261130-build/swd-<letter>` | Work trees of the probe builds (local branches `jhan-attn-probe-<letter>`), and `swd-a` for the draft. |
| `exec/pr5666-intel-amd-20261201/README.md` | The peer session's record of the Intel runs. Its results are in `exec/results/pr5666-intel-amd-20261201/`. |
| `muse-glimmer/status/PR5666-general-placement-handoff.md` | The handoff of the general placement work (items B, C, D). Item A is this work. |

## References

- [Ref1] `intel-AMX/exec/amd-mech-20261130/README.md`: the record of the root-cause work. State rows of 2026-12-01 00:45 UTC (jhan's decisions), 12:39 UTC (test program), 18:19 UTC (counters, step C1), 19:15 UTC (llama-3.1-8b with the request) and 2026-12-02 00:10 to 03:27 UTC (softmax array, places, the last run lists, the noisy queue of build X at 01:05 UTC, end of the window, the CPU use before the runs and what was not done at 01:53 UTC, the nightly check). Counter summary of step C1: `intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/c1-summary.txt`. Run records of the window: the 690 files `intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2/*__p*.txt`. The state row of 01:53 UTC names 436 run records, and the row of 01:49 UTC says that 18 probe builds ran. The state row of 2026-12-02 05:27 UTC and the file `intel-AMX/exec/results/amd-mech-20261130/run-record-count-20261202.txt` hold the recount: 690 run records, 15 probe builds with runs, and the same range of the CPU use (script `intel-AMX/exec/amd-mech-20261130/run-record-count.py`). The state row of 2026-12-02 05:41 UTC holds the count of the layers with card passes (13 of 52) and the join stage of single workers in build J.
- [Ref2] `intel-AMX/muse-glimmer/status/PR5666-root-cause.md`: the plan. Lines 191 to 205 (when the root cause counts as found), 334 to 347 (step 5), 514 to 525 (decisions for jhan).
- [Ref3] The peer session's reply on tron PR 5666: https://github.com/positron-ai/tron/pull/5666#issuecomment-7328479726, with its record `intel-AMX/exec/pr5666-intel-amd-20261201/README.md` (design of the runs, state rows of 2026-12-01 20:02 to 22:27 UTC).
- [Ref4] Result page of run window 1: https://claude.ai/artifact/LGyDkdvZGwj9HqejBatRLY (file `intel-AMX/exec/results/amd-mech-20261130/window1-report.html`).
- [Ref5] `intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/end-of-window-20261202-0147.txt` and `andoria-b1a3-state-20261202-0147.txt` in the folder above it.
- [Ref6] `intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3-cache-facts-20261201.txt` and `delphi-3b35-cache-facts-20261202.txt`: the cache sizes, read from the two machines.
- [Ref7] `intel-AMX/exec/results/amd-mech-20261130/vendor-texts.md`: the vendor texts on the prefetchers, on the order of reads behind writes, and on the sources of a cache fill that the counters name (its section E.8).
- [Ref8] tron draft PR 5666, "Attention kernel: give the dotter work arrays of kv_mul 16 a constant offset inside a memory page", head `31d665ab90`.
- [Ref9] `intel-AMX/exec/results/amd-mech-20261130/intel-amd-join-wait-20261202.txt`: the join wait, the own time of the workers and the layer period in the stored runs of both machines, with the pair differences. It holds two populations of layers: the software-attention layers (used in this file) and all layers. It also holds build E for each engine alone, and build J. It gives the layer period in two ways. The line "layer period on worker 0, pooled" divides the total ticks by the total count of periods. The line "layer time, pilot calculation" uses the calculation of the controlled comparisons, which the scripts call pilot comparisons. Only the second line reproduces the stored verdict files. The last block gives the counts of periods and of forwards (decode steps) per engine, and the largest difference between the two ways in one run. The join wait per job and the own time per key token are pooled values. Scripts: `intel-AMX/exec/amd-mech-20261130/join-wait-readout.py` writes the file, and `intel-AMX/exec/amd-mech-20261130/join-wait-pairs.py` does the reading.
- [Ref10] `intel-AMX/exec/results/amd-mech-20261130/intel-amd-engine-facts-20261202.txt`: engines, memory policy, worker threads with their CPUs, attention workers and tick rates of one stored run per machine. Script: `intel-AMX/exec/amd-mech-20261130/engine-facts.py`.
- [Ref11] `intel-AMX/exec/results/amd-mech-20261130/build/`: `build-a.txt` and `build-a.log` (the draft build), `a-unit-test.txt` (the unit test), `kernel-pair-M-A.txt` (the listing check against build M), `a-prefetch-count.txt` (the prefetch instructions, script `intel-AMX/exec/amd-mech-20261130/prefetch-count.py`).
- [Ref12] Kernel and C library versions: `intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3-facts-20261201.txt` (andoria-b1a3), `intel-AMX/exec/results/amd-fix-20261128/andoria-11/profile-andoria-11-20261128T1852Z.txt` (andoria-11), and the state row of 2026-12-01 20:02 UTC of the peer session's record (delphi-3b35) [Ref3]. The record of the fix work on andoria-11 and andoria-07: `intel-AMX/exec/amd-fix-20261128/README.md`. Its section "Words used here" lists the cells (2 or 4 engines each). Its row "S3b, cell G" of 2026-11-29 01:56 UTC holds the loss on andoria-11.
- [Ref13] The address arithmetic of the draft. tron source: `h/tron/models/kv_cache.hpp`, struct `kv_block`, lines 2463 to 2476 at tron main `da12ea94c2` (the members `k` and `v`). C++ working draft, section [expr.add], paragraph 4: https://eel.is/c++draft/expr.add#4. Its last case reads "Otherwise, the behavior is undefined". GCC manual, entry `__builtin_prefetch`: https://gcc.gnu.org/onlinedocs/gcc/Other-Builtins.html. It reads "Data prefetch does not generate faults if addr is invalid, but the address expression itself must be valid." The draft build uses clang 19 [Ref11], which offers the same builtin. Both pages were read on 2026-12-02.
