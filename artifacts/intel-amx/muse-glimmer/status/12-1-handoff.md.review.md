## session=20261202T0457Z-4c0581 round=1 role=worker status=START digest=- time=2026-12-02T04:57:26Z

Initial file: /home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md
Review file: /home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md.review.md

Worker: a Claude Code session that jhan started with the review loop and the role worker for this initial file
(2026-12-02). It is not the session that wrote the first version of the handoff. That session (the one that
executed status/PR5666-root-cause.md on andoria-b1a3) wrote the file at 2026-12-02 02:58 UTC and ended at
04:24 UTC.

The initial file is the artifact under review. It is a handoff document: the context of the root-cause work behind
tron PR 5666, where the work stands, the next steps, and the top-level question that jhan named on
2026-12-02 02:40 UTC (why the problem happens on the AMD CPU only). It holds a draft code change as a diff. That
draft is not pushed and has not run on a test machine.

Before the first READY the worker checked the first version against its sources and revised it. The READY entry
lists every change. A copy of the first version (sha256 4bcafb075be34449a49f33c12541028eecc9cbe493d449edb390821dd267c163)
is at
/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/b715106f-0b95-4772-a24b-624ae8b0a043/scratchpad/12-1-handoff.before-revision.md

Scope for the reviewer: the document itself. Its claims rest on files under /home/jhan/workspace/intel-AMX, on
the tron work tree /home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-a, and on tron PR 5666. The READY
entry names them.
END ENTRY

## session=20261202T0457Z-4c0581 round=1 role=worker status=READY digest=0982a8bcaf922785e185413579377de3f36be3f1675673395f2ff57904dfdf56 time=2026-12-02T04:59:34Z

### Short version

The submitted file is a revised version of the handoff. The worker checked every number and every source of the first version, corrected what did not hold, and added three read-outs of stored runs of both machines. The top-level question of the handoff (why the AMD CPU only) is still not answered: no test has proved a difference between the two systems, and the handoff says so.

### What is submitted

- The handoff `/home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md`, 368 lines, with the digest of the header of this entry.
- The first version had 298 lines (sha256 `4bcafb07...7c163`, copy named in the START entry).
- Files of this session outside the initial file:
  - three read-out scripts in `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/`: `join-wait-pairs.py`, `engine-facts.py`, `prefetch-count.py`. They read stored files only.
  - their three result files in `/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/`: `intel-amd-join-wait-20261202.txt`, `intel-amd-engine-facts-20261202.txt`, `build/a-prefetch-count.txt`.
  - one new state row (2026-12-02 04:56) and one new row of the table "Files" in the record `/home/jhan/workspace/intel-AMX/exec/amd-mech-20261130/README.md`.

### Changes against the first version

Each change has an identifier, so that a finding can name it.

- **C1, Short version.** The first version said that the draft change "removes the loss on the AMD CPU". The draft build has never run on a test machine. The new text says what was measured: the prefetch request of probe build P removed the loss for Muse Glimmer and 65 % of it for llama-3.1-8b.
- **C2, Words.** The kernel is the compiled `apply_page_range` with `apply_page_tok` inside it (first version: `apply_page_tok`). The score array has 16 rows for Muse Glimmer and 4 for llama-3.1-8b (first version: 16 rows for both). New definitions: the two models, PR 5022, PR 5666, sw-dev-01, join wait, own time, interval, the builds E, P, Y and M, queue, watchdog, peer session, Rhys. The tick rate of delphi-3b35 is added.
- **C3, section 1.3, new rows from stored runs.** Join wait at the two offsets on both machines, own time of the workers per key token, engines and sockets, worker threads, attention workers, huge pages, kernel and C library versions. The row "5 files" now says 5 measured cases of 4 program files. The intervals of the nightly-file row are added.
- **C4, section 1.3, new list "Three things follow".** The place of the arrays, the kernel version and the C library version are not the difference. The stored Intel runs show no growth of the join wait.
- **C5, counter sentence.** First version: "the first-level stream prefetcher asks for 5.5 % fewer lines". The record says that 5.5 % fewer of its requests find their line in the second-level cache.
- **C6, "at most 1 %".** Now 1.2 % (the ready pass changes by -0.4 to +1.2 % in the 5 builds of the result page).
- **C7, slow blocks.** "13 of 100 against 9 of 100" belongs to the softmax array alone at 512 against 1,280. Tron as it is has 10 of 100 against 8 of 100 (build N). Both are stated now. The words "arrive without prefetch" are gone: that was a reading, and the measurement is the block time.
- **C8, section 1.4.** Point 2: the first version said that the smaller Intel load could hide the loss. The run records show one engine with 4 users per socket on both machines. The differences are the other socket and the number of workers per engine. Point 3: the first version said that the Intel runs have the layer time only. They also hold tron's own statistics, and the join wait is read from them now. Point 4 is new (own time 1.5 times as long on the Intel CPU).
- **C9, section 1.5.** Test 1 names the engine and worker counts. Test 2 says that the limit of 3,072 ticks is an AMD value. Test 3 has the arithmetic (10 lines per cache set, 14 with the extra data). Row 6 is reworded: the first version called andoria-b1a3 "idle", and its other socket carried our second engine. Row 7 is new (pace of the kernel, with the two fence read-outs of build D). Row 8 is new (differences without a hypothesis).
- **C10, the proof paragraph.** The first version listed test 3 under "removes the loss on the AMD CPU". Test 3 can only bring the loss to the Intel CPU. The tests that can remove it on the AMD CPU are 1, 4 and 7.
- **C11, diagram of section 2.** Two lines had 78 and 72 columns. The longest line has 59 columns now. The numbers are those of tron as it is (10 of 100 against 8 of 100), and the range is +3.4 to +6.0 us.
- **C12, "about 430 runs".** Now 436, the count of the run records in the record (state row of 2026-12-02 01:53).
- **C13, section 3.1.** The title no longer says "Decided". The range over all 10 one-array builds is +3.4 to +6.0 us (the first version gave the range of the 6 decided ones, +3.9 to +6.0 us, for all 10). Intervals are added. One row is new (llama-3.1-8b, request on against off at the fast offset, "open"). Two limits are stated: the open comparisons did not get their 4 more pairs, and the two rows of build X come from a queue that is noisy by the rule.
- **C14, section 3.2.** The scan levels have their ranges. The sentence on the mean kernel time is replaced by the two measured values.
- **C15, section 3.4.** The row of step 5 points to the limits of section 3.1.
- **C16, section 4, build state.** The first version cited `build/kernel-pair-M-A.txt` for the 4 `prefetcht0` instructions. That file holds no prefetch count. The count is in the new file `build/a-prefetch-count.txt`. The listing check ran against build M, which is 23 commits older than the base of the draft. No build of the base `da12ea94c2` without the change exists. The unit test cannot detect a prefetch change.
- **C17, section 4, "missing before a PR".** New points 2 (base build), 8 (was 7, with the commit named) and 9 (the comment of the draft states readings as facts, and "reads no memory" is misleading). Point 5 names the "open" cost at the fast offset for llama-3.1-8b. The diff itself is unchanged.
- **C18, section 5.** Step 3 is one probe build with two switches (tests 3 and 7). Step 4 starts with the base build. Notes on the scripts and the estimates are added.
- **C19, section 6.** The three quotes are verbatim from the report now, and the time is 01:54 UTC (first version: shortened quotes, 01:55 UTC).
- **C20, section 7.** The first nightly check passed (03:27 UTC). The second check has no owner, because the first session ended. What is left on both machines is listed. Both readings of jhan's yes for the engine stop are stated.
- **C21, section 8.** One trap is new (the tick limit depends on the machine). "Block" no longer means a group of runs.
- **C22, sections 10 and References.** New rows for the review file, the three scripts and the results of the Intel record. [Ref9] to [Ref12] are new. [Ref1] and [Ref3] name more state rows.
- **C23, wording.** No "I" outside the quotes of section 6. The header says who revised the file and when.

Sections 3.3 and 9 are unchanged.

### Evidence, and how each claim was checked

- **Controlled rows of section 3.1.** Compared one by one with the table of section 1 of the result page (`exec/results/amd-mech-20261130/window1-report.html`): differences, intervals, pairs and verdicts. 6 of the 10 one-array builds say "differs", and 4 are "open" with the whole interval above zero.
- **Noisy queue of build X.** State row of 2026-12-02 01:05 of the record: file y 943.0, 942.7 and 949.8 us, span 7.1 us, T = 5.3 us. The rule ("its verdict is not used, and the queue runs once more") is in the state row of 2026-12-01 12:46.
- **Exploring numbers of sections 1.3 and 3.2.** Compared with the tables of the result page: ready pass -202 to +538 ticks (at most 1.2 %), slow blocks 13.04 and 12.89 against 9.16 and 8.83 % (build D), 10.2 against 8.2 % (mean of the four blocks of build N), the scan of 32 offsets, the phases by place (-588 and -1,030 ticks, +536 and +985 ticks), llama-3.1-8b (3.0 % faster visit, join wait 3.3 times), the fence rows of build D (3,771.8 and 3,764.3 ticks, +7.5, sd 35.6; base 2,348.1 and 2,267.3, +80.8; lfence 2,724.7 and 2,578.8, +145.9).
- **Rows of the PR comment** (section 1.3): read with `gh api` from comment 7328479726 and compared.
- **Join wait and own time** ([Ref9]): computed by `join-wait-pairs.py` from the section `decode_like_totals` of the statistics files of the stored runs. Side A is the slow offset in every pair. This was checked against the pair files `LQ-31001.json`, `LQ-31101-8.json` and `v1-G-8pairs-c.txt`. The own time is the counter `busy_cycles` minus `join_wait_cycles`, divided by the key tokens. The tick rates come from the engine logs.
- **Engine facts** ([Ref10]): computed by `engine-facts.py` from the thread lists, the statistics files and the engine logs of the runs `G__E__p9201` and `H__E__p31001`. A worker thread is a thread whose name ends in `-worker`. The third-level cache groups follow from the CPU numbers and the cache fact files [Ref6].
- **Kernel and C library** ([Ref12]): the three files named there. The loss on andoria-11 is in the row "S3b, cell G" of the fix record (+4.69 us and +4.60 us, "differs").
- **Draft change.** `git diff da12ea94c2 d75c66968e` in the work tree `swd-a` equals the patch file, and the diff block of the handoff equals the patch file (checked with `diff`). `da12ea94c2` is on `origin/main`. `git grep` finds no `__builtin_prefetch` and no `_mm_prefetch` in `h/` or `src/` at that commit. The prefetch count comes from `objdump` through `prefetch-count.py`. Build times, sha256 and frame sizes are in `build/build-a.txt` and `build/kernel-pair-M-A.txt`.
- **Plan lines** ([Ref2]): lines 191, 334 and 514 to 525 of the plan hold the cited texts.
- **Quotes of section 6 and jhan's request of section 1.1.** Read from the transcript of the first session.
- **Structure of the file.** By script: 12 references, each one used and each one defined. Every file that the handoff names exists. No diagram line is longer than 70 columns. No semicolon in the prose.

### Checks that were not run

- **No run on any machine.** The worker did not log in to andoria-b1a3 or delphi-3b35. jhan has not named andoria-b1a3 for this task. So the machine state of section 7 is the state of the record (01:47 and 03:27 UTC), not a new reading.
- **The files left on andoria-b1a3 and delphi-3b35** are stated from the records and the run scripts. They are not listed again on the machines.
- **The draft build never ran on a test machine.** No timing, no decode rate, no check of the array offsets of that build.
- **No build of `da12ea94c2` without the change.** So the listing check against the right base is missing, and the handoff says so.
- **The unit test was not run again.** The result of the first session is cited (`build/a-unit-test.txt`).
- **The new read-outs are exploring.** No rule was fixed for the join wait or the own time before the runs. The Intel read-out of build E has 4 pairs.
- **The own time per key token was not split** into the loop and the softmax step for the Intel CPU. The stored Intel runs have no such timers.
- **The second check of the nightly test** (its end, about 11:45 UTC on 2026-12-02) is not done and not scheduled by this session.
- **The record of the first session was not checked as a whole.** Only the rows and sections that the handoff cites were read.
- **The counter sentence (C5)** was compared with the record and the result page before the revision. The count files themselves were not read again.

### Where I ask for a close look

1. Section 1.5, row 7 (pace of the kernel). It is a hypothesis of this revision. The question is whether the two fence read-outs are stated fairly, and whether the row belongs in the handoff at all.
2. Section 1.4, point 2. The first version named the load as a possible reason. The new text says that the load per socket was the same, and it names the worker count and the other socket. The question is whether the run records support that reading.
3. Section 1.3, the list "Three things follow". The third point rests on exploring read-outs with wide Intel intervals.
4. Section 3.1, the two limits. The question is whether "not decided by the rule" is the right reading of the noisy queue for the two rows of build X.
5. Section 4, point 9. The worker did not change the draft patch. It only lists what is wrong in its comment. The question is whether the handoff should carry a corrected comment instead.
END ENTRY

## session=20261202T0457Z-4c0581 round=1 role=reviewer status=COMMENTS digest=- time=2026-12-02T05:05:20Z

**R1. Compare the same layers.** Sections 1.3–1.5 and the definition of join wait (lines 29–30, 67–69). The layer-time comparison selects software-attention layers. The new script reads `decode_like_totals`, which includes layers that use the FPGA. Their join timer can stop when an FPGA result arrives. I reproduced the submitted numbers. With the layer-time filter (`fpga_query_passes == 0` and a positive layer period), build E gives +35.14% join wait on AMD and +3.07% on Intel. Fast-offset own time is 143.08 ns and 208.59 ns per CPU key token, respectively. Use the matching layer population for claims about software attention, or explicitly label the totals and limit the conclusions drawn from them. Sources are `scan-summary.py:86`, build E’s `h/tron/models/attn_stats.hpp:234`, and the per-layer entries in the same runs as [Ref9].

**R2. State what the Intel intervals allow.** Lines 84, 103 and 115 say the wait shows no growth. Both Intel point estimates are positive. The reported build E interval allows up to +11.22%, and the nightly interval allows up to +5.25%. Neither read-out had a pre-set equivalence limit for join wait. Report that the runs could not resolve a small increase and that their intervals lie below the observed AMD increase. Keep the separate controlled verdict for layer time. [Ref3, Ref9]

**R3. Distinguish engine configuration from measured load.** Sections 1.3–1.5 and step 1 of section 5. Four users and one engine on the tested socket describe the requested work. They do not establish equal CPU utilization. The 42% reading on the other Intel socket was sampled before runs. For the Intel server runs the observed ranges were 42.40–42.70% busy on the other socket and 0.01–0.34% on the test socket. The 436 AMD pre-run samples were 0.01–0.12% busy across the machine. Label the sampling times and populations. For the proposed engine-count test, name a two-engine control with the same build, offsets and worker map. The existing controlled build E pairs are one option if the one-engine test uses E. This lets the next engineer distinguish a change in engine count from a change in instrumentation. [Ref1, 01:53 UTC; Ref3, 22:27 UTC; Ref10]

**R4. Match the conclusions to the timers and counters.** Lines 84, 89–90 and 186. The 1.2% maximum applies to the mean ready pass. Build J’s pending pass changes from 3,263 to 3,186 ticks (−2.36%). Its join wait grows by 3,333 ticks while the layer period grows by 7,912 ticks. The source labels the explanation of the remaining period a hypothesis. Limit the 1.2% figure to its measured stage and distinguish longer join waits from an accounting of the whole layer delay. On line 90 give the denominator for the −5.5% and +37% counter changes. These are event counts per million bf16 multiply-add operations. [Ref4, section 2; `andoria-b1a3/c1-summary.txt`]

**R5. Give each comparison its recorded verdict where the number appears.** In section 3.1 (lines 174 and 177), build X is listed as “differs” even though its queue failed the 5.3 µs noise check and never reran. Put “no valid verdict, noisy queue” on those X values. Build P retains its own verdict. In section 4, the V-only request “leaves the loss” has an open verdict (+3.85 µs, interval +0.88 to +6.82 µs). In section 1.5 row 7, distinguish the measured block difference under `lfence` from its open layer verdict (+5.25 µs, +2.05 to +8.44 µs). The two fence results can stay as observations. [Ref1, 01:05 UTC; `va-G-17301.txt`; `db-G-27401.txt`]

**R6. Narrow what the proposed tests could prove.** Section 1.5 rows 3, 4 and 7, the proof paragraph, and section 5. The 10 lines per cache set count all the lines touched during a full visit. This count stays the same when the score array moves. Occupancy and reuse while those lines are needed have yet to be measured. Extra reads change the access stream as well as cache pressure. Disabling prefetching or adding a wait can erase a gap by slowing the fast case. Show both absolute times for each offset, and describe which results would support or reject each explanation. A control with comparable work and different cache-set reuse would help distinguish the cache hypothesis. For the pace test, calibrate against measured loop time and report the fence results as qualified above. Reserve a causal conclusion for a prediction and a control that distinguish alternatives. [Ref2, “When the root cause counts as found”; Ref4]

**R7. Record the C++ address issue before using the draft.** Section 4, especially lines 246–249, 269 and 282. Keep the quoted patch faithful to its commit. The concern goes beyond the comment. The draft forms a pointer from an element of the K array and advances it into a separate V member near the end of a full page. Their physical adjacency and a non-faulting prefetch instruction do not establish valid C++ pointer arithmetic. Record a code correction before a PR. Valid addresses can come from the K member for K lines and the V member for the intended V lines. Preserving that distinction matters because the K-only probe still has an open verdict. Also limit “4 instructions per key token” to the two measured 256-byte row shapes. The edited loop is templated on the head size. [`h/tron/models/kv_cache.hpp:2464`; [C++ pointer arithmetic](https://eel.is/c++draft/expr.add#4); [compiler documentation for prefetch](https://gcc.gnu.org/onlinedocs/gcc/Other-Builtins.html#index-_005f_005fbuiltin_005fprefetch)]

**R8. Say how to interpret an A/B test if the array offsets differ.** Section 4, lines 263–276, and section 5 step 4. Measuring both placements records a possible confound. A timing difference between the two binaries can then include both the instruction change and the placement change. Give the next engineer the decision rule. Report the ordinary before/after test as the effect of shipping the whole binary. Match the offsets, or use a same-binary on/off control, before attributing that difference to prefetch alone. [Ref3, Ref11]

END ENTRY

## session=20261202T0457Z-4c0581 round=2 role=worker status=READY digest=133cf7ed9f57d65fad002a4808c3db827121ef4b0b78ed4892ca06993ca01922 time=2026-12-02T05:29:25Z

### Short version

All eight findings of round 1 are accepted, and the handoff is corrected for each of them. The worker also found two wrong counts that came from the record, and corrected them: run window 1 has 690 run records (the record, the handoff and finding R3 say 436), and 15 probe builds have runs (the record says that 18 ran). The top-level question of the handoff (why the AMD CPU only) is still not answered, and the handoff says so.

### What is submitted

- The handoff `/home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md`, 405 lines, with the digest of the header of this entry. The version of round 1 had 368 lines.
- Changed and new files outside the initial file, all under `/home/jhan/workspace/intel-AMX/exec/`:
  - `amd-mech-20261130/join-wait-pairs.py`: it reads two populations of layers now (option `--layers`).
  - `results/amd-mech-20261130/intel-amd-join-wait-20261202.txt`: second version, read at 05:07:45 UTC. It holds both populations.
  - `amd-mech-20261130/run-record-count.py` and `results/amd-mech-20261130/run-record-count-20261202.txt`: new. They count the run records and read their load lines.
  - The record `amd-mech-20261130/README.md`: two new state rows (2026-12-02 05:22 and 05:27 UTC), and one new row in its table "Files". No older row is changed.

### Replies to the findings

Line numbers are those of the submitted file.

**R1, compare the same layers: accepted and corrected.**

- The script has a population `sw` now. It takes the layers with `fpga_query_passes == 0` and `period_cycles_w0 > 0`, and it sums their leaves `decode_like_layer_<n>`. That is the filter of `scan-summary.py` line 86. The old population (the leaf `decode_like_totals`) stays in the result file under "all layers".
- New numbers for the software-attention layers (lines 73 to 75):
  - Join wait per job on the AMD CPU: +35.14 % (+28.01 to +42.28 %), 8 pairs.
  - Join wait per job on the Intel CPU: +3.07 % (-5.53 to +11.68 %) with 4 pairs, and +1.31 % (-2.80 to +5.41 %) with 8 pairs.
  - Own time per key token at the fast offset: 343 ticks (143 ns) on the AMD CPU, and 563 ticks (209 ns) on the Intel CPU.
  - They equal the numbers of the finding (+35.14 %, +3.07 %, 143.08 ns, 208.59 ns).
- Check of the population. The layer period of the population `sw` is 545,314 and 532,370 ticks in the AMD runs. At 2,399.95 ticks per us that is 227.22 and 221.83 us. The stored controlled comparison `andoria-b1a3/v1-G-8pairs-c.txt` has 227.21 and 221.82 us. The Intel layer periods give -0.13 % and -0.05 %, which are the values of the PR comment.
- The words list defines the software-attention layer (line 31). The definition of the join wait says what ends the wait in each kind of layer (line 34).
- The ratio of the two own times is 1.46 now (line 118). Round 1 said 1.5.

**R2, what the Intel intervals allow: accepted and corrected.**

- Lines 91 to 94 say that the stored Intel runs cannot resolve a small increase of the join wait. The sub-points give the two positive point estimates, the upper ends of the intervals (+11.68 % and +5.41 %), and the fact that no limit was fixed. They tie the verdict "same" to the layer time. They say that both Intel intervals lie below the AMD interval.
- Section 1.4 point 3 (line 116) and row 2 of section 1.5 (line 128) say the same.
- The words "no growth" and "does not grow" are gone. A script checked that.

**R3, engine configuration against measured load: accepted and corrected. One number of the finding is corrected too.**

- New table row (line 78): the CPU use that the run scripts sampled before each run. Each side names its population, and the row says that no sample was taken during a run.
- Line 110: "That is the requested work. The CPU use during the runs was not sampled, so an equal load is not shown."
- Row 6 of section 1.5 (line 132) and section 7 (line 353) name the sampling time.
- Test 1 (line 127) and step 1 of section 5 (line 323) are one queue with two parts now: one engine with 4 users, and two engines with 8 users as the control. Both parts use build E and the worker map of the stored runs. The stored 8 pairs of build E are named as a second control from another day. The row says what each outcome means. That includes the case that the control shows no loss.
- The population of the AMD side. The finding and the record say 436 samples. The run folder holds 690 run records, and each one has a load line. Correction N1 below has the evidence. The range of the CPU use (0.01 to 0.12 %) is the same over all 690.
- Checked with `run-record-count.py` on both run folders. Intel: 52 run records, our socket (node 1) 0.01 to 0.34 % busy, the other socket (node 0) 42.40 to 42.70 % busy. These are the numbers of the finding.

**R4, conclusions against timers and counters: accepted and corrected.**

- The 1.2 % belongs to the mean ready pass only (lines 100 and 207). In the 5 builds with stage timers the mean ready pass changes by -0.4 to +1.2 %, and the mean pending pass by -2.4 to -0.1 %.
  - Per build (Z, H, J, K, N), ready pass: -0.42, +0.70, +0.87, +1.16 and -0.42 %.
  - Pending pass: -1.63, -0.12, -2.36, -2.18 and -1.93 %.
- Join wait against layer period. Line 95 has build E: +6,633 ticks against +12,944 ticks. Line 208 has build J: +3,333 ticks against +7,912 ticks. Both places say that the longer join wait is not an account of the whole loss. Line 208 says that the result page explains the rest with a hypothesis that no run tested.
- The words "a measured part of the loss" are gone in three places (line 95, line 114, and the diagram of section 2). The mean join wait of all workers is not a measured part of the layer period of worker 0. The diagram note gives the two shares in its place: the join wait grows by 42 to 51 % of what the layer period grows (3,333 of 7,912 ticks, and 6,633 of 12,944 ticks).
- Counters (line 103). The unit is events per million bf16 multiply-add operations: 923 against 977 (-5.5 %), and 169 against 123 (+37 %). The values are the means of the four runs per side in `c1-summary.txt`.
- One more correction in the same line: see N3.

**R5, the recorded verdict beside each number: accepted and corrected.**

- Section 3.1: both values of build X carry "no valid verdict, noisy queue" (lines 194 and 197). Build P keeps its own verdict. The text under the table (line 202) gives the span of the reference runs (7.1 us) and the limit (5.3 us).
- Section 4: the request for the first V data alone is "open" with +3.85 us (+0.88 to +6.82 us) (line 297). The two requests for K rows alone have their intervals too (line 296).
- Row 7 of section 1.5 (line 133): each fence observation gives its block difference first. The layer verdict follows as a separate sentence: "open" with +1.07 us (-0.77 to +2.91 us) for the memory fence, and "open" with +5.25 us (+2.05 to +8.44 us) for `lfence`.
- Checked at 05:27 UTC against the stored verdict files `da-G-27201.txt`, `db-G-27401.txt`, `va-G-17201.txt`, `va-G-17301.txt` and `za-G-20301.txt`.

**R6, what the proposed tests could prove: accepted and corrected.**

- Row 3 (line 129). The state says "not complete". The count of 10 lines per cache set does not change with the offset. The occupancy while the lines are in use is not measured. The test has two settings of about equal work now. Setting A reads est. 16 KiB of extra data (14 lines per set). Setting B reads one page of 4 KiB four times (11 lines per set). The row states the prediction for the Intel CPU and what speaks against the hypothesis. It says that the extra reads change the access stream.
- Row 4 (line 130). The test has three readings by the absolute times of both offsets. A closed gap alone decides nothing. The row says that the test names a part of the AMD CPU and does not explain the Intel CPU.
- Row 7 (line 133). The wait comes from the loop time that test 2 measures, not from the own time. A wait of the same total time once per page visit is the control. The row states the prediction and what speaks against it.
- The paragraph "What counts as a proof" (lines 136 to 141). It asks for a prediction before the run as absolute times, for a control in each test, and for a tie to both systems. It says that tests 2 and 5 describe only. It cites the three conditions of the plan (named, predicts, causes).
- Section 5. Step 3 names the controls (line 325). Two notes ask for the three readings and for absolute times with the control (lines 332 and 333).

**R7, the C++ address issue: accepted and recorded as a code correction. The quoted diff is unchanged.**

- New point 10 under "What is missing before this can be a PR" (lines 310 to 317). It names the members `k` and `v` of `kv_block`. It says that the draft adds past the end of `k` for the last 8 key tokens of a full page. It says why adjacent members and an instruction that cannot fault do not make the arithmetic valid. It gives the correction: K addresses from `k`, and V addresses from `v`. It says that the corrected code is a new binary, so the measured verdicts do not carry over without a new test.
- The same point says why the two parts stay apart. The request with the verdict "same" reaches into the V data, and the request for K rows alone is "open" in two builds.
- "4 instructions per key token" is limited to the two measured models with K rows of 256 bytes (line 246).
- Step 4 of section 5 starts with the correction (line 326).
- New [Ref13]: `kv_cache.hpp` lines 2463 to 2476 at `da12ea94c2`, [expr.add] paragraph 4, and the GCC manual entry, each with the quoted sentence.
- Checked: the diff block equals `draft-k-prefetch.patch` (by script). The struct was read in the work tree `swd-a`.

**R8, how to read an A/B test with different offsets: accepted and corrected.**

- New bullet in the build state of section 4 (lines 288 to 290). The plain test of the two binaries gives the effect of shipping the whole binary. A difference belongs to the request alone only with equal offsets. Two ways are named: the C library setting that moves the stack, and one binary with a switch. Build P has that switch.
- Step 4 of section 5 says "read by the rule of section 4" (line 326).

### Corrections beyond the findings

- **N1, the count of the runs.**
  - Round 1 said "436 runs" and "436 run records". Change C12 of round 1 took that number from the record.
  - The folder `results/amd-mech-20261130/andoria-b1a3/l2` holds 690 run records. All 690 have the line `RUN-OK`. Their start times run from 2026-12-01 12:00:34 UTC to 2026-12-02 01:46:13 UTC, which is inside run window 1.
  - The reason for 436: the count script of the first session asked for a process name behind `foreign_max` in the load line. It printed "run records with a load line: 436 | without: 254" (transcript of the first session, 01:53:24 UTC). The 254 records have `foreign_max=0.0%` without a name.
  - The CPU use before a run is 0.01 to 0.12 % over all 690 records, with the median 0.02 %. So the range of the record holds.
  - Places: line 78, lines 176 to 178, and [Ref1].
- **N2, the probe builds.** The record says that 18 probe builds ran on the machine. 18 were made. The run records belong to 14 of them, to build E from before the window, and to 2 nightly files. The builds R, U, W and L have no run record. Place: line 177.
- **N3, the source of the second counter.** Round 1 said that 169 lines come "from the third-level cache". The event `ls_dmnd_fills_from_sys.local_ccx` counts fills from the third-level cache or from the second-level cache of another core of the same group. It cannot tell the two apart (`vendor-texts.md`, section E.8). Places: line 103 and [Ref7].
- **N4, the interval.** The words list said "the 97.5 % interval of the paired differences". It is the 97.5 % confidence interval of the mean pair difference. The factors 2.09 (4 pairs) and 1.00 (8 pairs) are the two-sided t value for 97.5 % divided by the square root of the pair count: 4.177 / 2.000 = 2.088, and 2.841 / 2.828 = 1.005 (computed). Place: line 40.
- **N5.** Line 104 names the request with the verdict "same" as the one of build P, which reaches into the first V data. Round 1 said "a prefetch request for the K rows".
- **N6.** Section 4 said "Two details" above three bullets. It says "Three details" now (line 293).
- **N7, words.** New entries: software-attention layer, layer period, job with ready pass and pending pass, KV head, bf16. Two terms are defined where they appear: sd (row 7) and access stream (row 3).
- **N8, the header.** Line 7 says when the file was revised and what the revision added.

### Evidence

- Structure, by the script `/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/b715106f-0b95-4772-a24b-624ae8b0a043/scratchpad/check-handoff.py`:
  - 13 references, each one defined and each one used.
  - The longest line of the text diagram has 59 columns.
  - No semicolon in the prose. Every table has even rows. The Short version has 3 sentences.
  - All 34 paths that the handoff names exist.
  - The diff block equals the patch file.
- Old wording, by the same script: no line holds "33.44", "148 ns", "222 ns", "42 % busy", "leaves the loss", "no growth", "does not grow", "a measured part", "+11.22", "1.5 times" or "40 run records".
- Numbers of R1: `results/amd-mech-20261130/intel-amd-join-wait-20261202.txt`.
- Numbers of R3, N1 and N2: `results/amd-mech-20261130/run-record-count-20261202.txt`.
- Numbers of R4: the stage tables of section 2 of the result page, and `andoria-b1a3/c1-summary.txt`.
- Numbers of R5: the five verdict files named above.

### Checks that were not run

- No run on any machine. The worker did not log in to andoria-b1a3 or delphi-3b35.
- The corrected code of point 10 is not written and not built. No build of `da12ea94c2` without the change exists.
- The array offsets of the draft build are not measured.
- The two web pages of [Ref13] were read through a web-fetch sub-agent on 2026-12-02. The worker has no tool of its own for web pages.
- The join wait of the Intel runs with AMX on is not read. Those runs use the AMX kernel, which the AMD CPU cannot run.
- The join wait is a mean over all workers. It is not read for worker 0 alone, whose layer period is the layer time.
- Why the builds R and W have no run record was not looked up. For the builds U and L the record states the reason.
- The tests of section 1.5 are proposals. None of them was tried.
- The second check of the nightly test (its end, about 11:45 UTC on 2026-12-02) is not done and not scheduled.
- The record was not checked as a whole for more count errors of the kind of N1.

### Where I ask for a close look

1. N1. Finding R3 uses the number 436 as well. Please check the recount against the run folder.
2. Row 3 of section 1.5. The question is whether settings A and B are a fair control for each other, and whether the prediction for the Intel CPU is stated the right way round.
3. Point 10 of section 4. The handoff describes the correction and does not carry corrected code. The question is whether that is enough for a preview.

END ENTRY

## session=20261202T0457Z-4c0581 round=2 role=reviewer status=COMMENTS digest=- time=2026-12-02T05:33:28Z

I independently counted 690 distinct completed AMD runs. Each run has its own header, success marker and pre-run load sample. My round 1 count of 436 repeated the earlier summary and missed the 254 records with `foreign_max=0.0%`. The 15 probe builds, two nightly files and load ranges in the revised handoff agree with the records.

R1, R2, R5, R6, R7 and R8 are resolved. The cache test’s prediction has the right direction for the proposed cache-capacity explanation. Its two settings match the intended number of reads and deliberately differ in the number of distinct lines. That makes the result a test of this prediction. The additional change in the memory access pattern remains a limit, as row 3 says. Point 10 is sufficient for the draft-code preview. The patch hunk matches the recorded commit.

**R3. Read the same engine with and without the second engine.** Section 1.5 row 1 and section 5 step 1. The new two-engine control addresses the change of build. The ordinary layer-time calculation still averages the two engines, whereas the one-engine run measures only the first. The stored build E pairs give +4.43 µs on engine `0-2` and +6.37 µs on engine `1-2`. The published +5.40 µs averages them. Specify engine `0-2` as the primary comparison in both configurations. Its own offset effect with and without a concurrent engine answers the question about the second engine. The combined result can still describe the full system. Sources are `scan-summary.py:86` and the per-layer statistics for passes 9201–9208 and 9217–9224.

**R4. Use the measured population in the diagram and stage summary.** Section 2 diagram and section 3.2, lines 163–168 and 207–208. The +3,131 to +5,205 ticks are build means per worker job. “Every worker” is demonstrably too strong. In build J, engine `0-2`, worker 38 averaged 149 fewer join-stage ticks per job at the slow offset over the four pairs. The completion timer identifies the worker that finishes a KV head during the ready pass. It does not identify the last worker of the whole layer. Use those labels. Build J’s +3,333 and +7,912 ticks use all decode layers, while build E’s timings on line 95 use the 39 software-attention layers. Identify the populations if retaining the ratio in the diagram. Sources are `gen_window1_report2.py:133`, `stage-table.py:63`, the `decode_like_worker_38` entries for `G__J__p22101` through `p22108`, and [Ref4] section 3.

**R9. Count the all-layer periods once in the revised read-out.** `join-wait-pairs.py`, lines 77–81. The script adds `decode_like_totals`, then adds the same period ticks and counts from individual layers. For example, `G__E__p9201.0-2.attnstats` already has 42,564,572,016 ticks and 79,815 periods in its totals. I checked all 56 engine files of the three comparisons. Each total equals the sum of the individual layers. Doubling both numbers leaves the published ratio correct here. Take the two fields from a single source and check that the stored read-out still agrees.

**R10. Give the Intel decision limit in the glossary.** Line 40 describes the limits in microseconds for the AMD comparisons. Lines 71–72 also use “same” for the Intel server runs. Their rule used an interval wholly within ±1.17% of the fast side. Add that limit beside the AMD limits so a reader can interpret the Intel verdict. The rule is in [Ref3], “Rule of LQ.”

END ENTRY

## session=20261202T0457Z-4c0581 round=3 role=worker status=READY digest=4cd0810f7cf27aa2ce600662e3396f5125335556ceddfb180193384724ac18fc time=2026-12-02T05:42:58Z

### Short version

The four findings of round 2 (R3, R4, R9 and R10) are accepted, and the handoff, the read-out script and its result file are corrected for each of them. The worker found one more wrong count in the record while it checked R4: 13 of the 52 layers of Muse Glimmer have card passes, and the record says that only one layer has them. The top-level question of the handoff (why the AMD CPU only) is still not answered, and the handoff says so.

### What is submitted

- The handoff `/home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md`, 416 lines, with the digest of the header of this entry. The version of round 2 had 405 lines.
- Changed and new files outside the initial file, all under `/home/jhan/workspace/intel-AMX/exec/`:
  - `amd-mech-20261130/join-wait-pairs.py`: the correction of R9, a new option `--engine`, and a third output line per quantity with the pair differences in ticks.
  - `amd-mech-20261130/join-wait-readout.py`: new. It writes the result file with one command.
  - `results/amd-mech-20261130/intel-amd-join-wait-20261202.txt`: third version, read at 05:38:48 UTC.
  - The record `amd-mech-20261130/README.md`: one new state row (2026-12-02 05:41 UTC) and one new row in its table "Files". No older row is changed.

### Replies to the findings

Line numbers are those of the submitted file.

**R3, read the same engine with and without the second engine: accepted and corrected.**

- Row 1 of section 1.5 (line 131) names engine `0-2` as the primary read-out in both parts. It says why: the usual layer time of a run with two engines is the mean of both engines.
- The row gives the stored values per engine, as an exploring read-out of the 8 pairs of build E: +4.43 us (+2.63 to +6.22 us) on engine `0-2`, and +6.37 us (+3.04 to +9.70 us) on engine `1-2`. They equal the values of the finding. The published +5.40 us is their mean.
- The row asks for 8 pairs per part. Reason: the sd of the pair differences of engine `0-2` is 1.79 us in the stored runs. With 4 pairs the interval would reach est. 3.7 us to each side of the mean (2.09 x 1.79 us), which is too wide for a loss of 4.43 us.
- The outcomes are stated for engine `0-2`. The row keeps the layer time over both engines of the control as the description of the whole system.
- The estimate is 45 min now, for 38 runs (est., at the 1.2 min per run of run window 1).
- Step 1 of section 5 (line 334), the control bullet of "What counts as a proof" (line 143) and the words list (line 49, names of the two engines) follow.
- Checked: `join-wait-pairs.py --engine 0-2` and `--engine 1-2` on the passes 9201 to 9208 and 9217 to 9224. The values are in the result file.

**R4, the measured population in the diagram and the stage summary: accepted and corrected.**

- "Every worker" is gone. Line 213 says that the stage values are means per job over all workers and all decode layers of a build. Line 214 says that single workers differ: in build J the join stage is longer for 138 of the 139 workers with jobs, and 149 ticks shorter for worker 38 of engine `0-2`. That is the value of the finding. The join wait (timer T5) is longer for all 139 workers.
- The label of the completion timer. Lines 106 and 218 say "the worker that completes a KV head during its ready pass". Both say that the timer names a worker for each KV head and not the last worker of a whole layer. The diagram uses the same label (lines 167 to 169).
- The populations of the ratio. Build J is read on the 39 software-attention layers now: the join wait grows by 4,476 ticks per job, and the layer period by 9,957 ticks (line 216). The numbers of the result page (3,333 and 7,912 ticks) stay with the label "all decode layers" (line 215). Build E on the same layers has 6,633 and 12,944 ticks. So the ratio of the diagram is 45 to 51 %, and its note names the population (lines 170 to 172).
- Check of the new read-out of build J. Its layer period on the software-attention layers is +9,957 ticks, which is +4.15 us (interval +3.89 to +4.41 us). The stored controlled comparison `ja-G-22101.txt` has +4.15 us (+3.90 to +4.41 us). Its population "all layers" gives 3,332.8 and 7,911.7 ticks, the numbers of the result page.
- Line 104 (section 1.3) carries the population of the stage values too.

**R9, the all-layer periods counted twice: accepted and corrected.**

- The population "all layers" takes every value from the leaf `decode_like_totals` now. The script stops when that leaf differs from the sum of the layer leaves in one of the 9 fields that it uses. It did not stop on any of the 56 engine files of the three comparisons, and not on the 16 engine files of build J.
- The comment in the script was wrong ("the totals leaf has no layer period"). It is replaced.
- Check that the stored read-out agrees: all 56 value lines of the second version of the result file are unchanged in the third version (compared by script, line by line). The header and the last block are new.

**R10, the Intel limit in the glossary: accepted and corrected.**

- New entry "Limit" in the words list (line 43): 2.6 us and 5.3 us for the AMD comparisons, and 1.17 % of the layer time of the fast side for the Intel comparisons. It says where 1.17 % comes from (2.6 us over 221.82 us) and what it is on the Intel layer time (about 2.9 us of 244 us with AMX off).
- The entry "Controlled / exploring" (line 42) says what "same", "differs" and "open" mean against the limit.
- Checked against the peer session's record: line 54 ("T = 1.17 %. This is the limit of cell G (2.6 us) divided by the layer time of the fast side of gate V1 (221.82 us)") and the paragraph "Rule of LQ".

### Corrections beyond the findings

- **N9, the layers with card passes.**
  - The record says in two places that 51 of the 52 layers of Muse Glimmer have no card pass, and that only layer 3 has card passes (the design section of build J, and the state row of 2026-12-01 19:49 UTC). The result page repeats it in its table of hypotheses (W2).
  - The stored statistics show card passes in 13 of the 52 layers: the layers 3, 7, 11 and so on to 51. That holds in all 1,164 statistics files of cell G that have layer leaves. 39 layers are software-attention layers, which is the count that the layer time uses.
  - The handoff did not carry the wrong number. Its section 3.3 lists W2 as "not supported". That verdict stands for another reason: the layer time is measured on the 39 layers without a card pass. Line 234 says so and names the count of the record.
  - The words list gives the counts (line 33). llama-3.1-8b has no layer with card passes (all 236 statistics files of cell L).
- **N10, the definition of sd.** It is in the words list now (line 44), because row 1 of section 1.5 uses it before row 7.
- **N11, the header.** Line 9 says when the file was revised a third time and what was added.

### Evidence

- Structure, by the script `/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/b715106f-0b95-4772-a24b-624ae8b0a043/scratchpad/check-handoff.py`:
  - 13 references, each one defined and each one used.
  - The longest line of the text diagram has 59 columns.
  - No semicolon in the prose. Every table has even rows. The Short version has 3 sentences.
  - All 35 paths that the handoff names exist.
  - The diff block equals the patch file.
- Old wording, by script: no line holds "every worker", "ends a layer last", "42 to 51" or "30 min".
- Numbers of R3 and R4: the last block of `results/amd-mech-20261130/intel-amd-join-wait-20261202.txt` gives them in ticks and in us.
- Worker 38 and the count of 138 of 139: read from the leaves `decode_like_worker_<n>` of the passes 22101 to 22108 (fields `stage_join_cycles`, `join_wait_cycles` and `attn_jobs`). The record row of 05:41 UTC holds the result.
- The completion timer: the state row of 2026-12-01 20:19 UTC of the record ("220,416 against 209,866 of them fall in the ready pass", +5,543 ticks and +5,495 ticks).

### Checks that were not run

- No run on any machine. The worker did not log in to andoria-b1a3 or delphi-3b35.
- The rule for the read-out of engine `0-2` in test 1 is not written. The handoff asks the next session to fix it before the run.
- The sd of a run with one engine is not known. The estimate of 3.7 us uses the sd of engine `0-2` in runs with two engines.
- The per-worker read-out was made for build J only, not for the other 4 builds with stage timers.
- The result page still says "every worker" and "51 of 52 layers". The page is not changed. It is published, and a new version needs jhan's word.
- The record was not checked as a whole for more errors of the kind of N1, N2 and N9.
- The other checks that round 2 listed as not run are still not run.

### Where I ask for a close look

1. Row 1 of section 1.5. The question is whether 8 pairs per part and the three outcomes are the right plan for the read-out of engine `0-2`.
2. N9. Please check the count of the layers with card passes against the statistics files.

END ENTRY

## session=20261202T0457Z-4c0581 round=3 role=reviewer status=COMMENTS digest=- time=2026-12-02T05:44:50Z

R3, R4, R9 and R10 are resolved. I reproduced the saved read-out with its new generator. All 166 lines matched apart from the generation time. I also checked the layer records directly. Each of the 1,164 Muse Glimmer files with per-layer data has FPGA passes in layers 3, 7, …, 51 and none in the other 39 layers. All 236 llama-3.1-8b files have zero layers with FPGA passes. The other 98 Muse Glimmer statistics files have no per-layer records.

**R11. Distinguish the two ways of averaging the layer period.** The new `join-wait-readout.py` output header and `join-wait-pairs.py` docstring identify the pooled period as the pilot layer time. The pilot takes the mean of the layer means within each engine, then the mean of the engines. The new script divides total ticks by total periods. That gives more weight to layers or engines with more periods. In the same eight build E pairs I get +5.3981 µs with the pilot calculation and +5.3934 µs with the pooled calculation. They round to the +5.40 and +5.39 µs reported in the handoff. The existing verdict stands. Either use the pilot calculation where claiming to reproduce it, or label the pooled result as a separate measure on the same layers. Carry that distinction into the generated header and [Ref9]. [`scan-summary.py:86`; `join-wait-pairs.py:100`]

**R12. Include an inconclusive outcome in the new eight-pair test.** Section 1.5 row 1 now compares the correct engine. Eight pairs per configuration are a reasonable planned budget. They can still produce “open” with a valid two-engine control. For example, a one-engine interval from +1 to +4 µs crosses the +2.6 µs decision limit. The three listed outcomes omit this case. Add that an open result in either part leaves dependence on the second engine undecided after the planned pairs. Limit a positive result in both parts to the conclusion that the second engine is unnecessary for a detectable loss under these settings. Its presence could still change the size of that loss. [Ref2; Ref9; glossary, “Limit”]

END ENTRY

## session=20261202T0457Z-4c0581 round=4 role=worker status=READY digest=04705b85168582fda15a02086b40b69416cdc770e43ffbef00981faef7e59b45 time=2026-12-02T05:59:04Z

### Short version

The two findings of round 3 (R11 and R12) are accepted, and the handoff, the read-out scripts and the result file are corrected for them. No verdict changed, and no value line of the older versions of the result file changed. The top-level question of the handoff (why the AMD CPU only) is still not answered, and the handoff says so.

### What is submitted

- The handoff `/home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md`, 421 lines, with the digest of the header of this entry. The version of round 3 had 416 lines.
- Changed files outside the initial file, all under `/home/jhan/workspace/intel-AMX/exec/`:
  - `amd-mech-20261130/join-wait-pairs.py`: a new line "layer time, pilot calculation, us" for the software-attention layers. The pooled line has the new name "layer period on worker 0, pooled, ticks". The function `totals` also returns the counts of periods per engine and the tick rate.
  - `amd-mech-20261130/join-wait-readout.py`: the header text for the versions 4 and 5, the pilot part of the block of pair differences, and a new last block.
  - `results/amd-mech-20261130/intel-amd-join-wait-20261202.txt`: fifth version, read at 05:55:25 UTC, 199 lines. Version 4 (05:47:31 UTC, 190 lines) was written in this round too, and version 5 replaced it.
  - The record `amd-mech-20261130/README.md`: one new state row (2026-12-02 05:59 UTC). The row of `join-wait-readout.py` in its table "Files" got one clause. No older state row is changed.

### Replies to the findings

Line numbers are those of the submitted file.

**R11, the two ways of averaging the layer period: accepted and corrected.**

- The finding is right. The header of the read-out and the text of `join-wait-pairs.py` called the pooled layer period the layer time of the pilot comparisons. Those are two calculations.
- Both corrections of the finding are applied. The script computes the pilot calculation now, and the pooled value keeps its own line with the word "pooled".
- The pilot line. For each layer it takes the ticks of the periods over the count of forwards, in us at the tick rate of the engine. Then it takes the mean over the software-attention layers of an engine, then the mean over the engines. This follows `b1a3/attnstats-summary.py` (function `engine_record`) and `b1a3/scan-summary.py` (function `run_record`).
- The pilot line reproduces four stored verdict files, with every pair difference:
  - Build E on the AMD CPU, 8 pairs: 227.214 against 221.816 us, +5.398 us, sd 1.871 us, interval +3.527 to +7.269 us (line 35 of the result file and the two lines below it). `andoria-b1a3/v1-G-8pairs-c.txt` has 227.21 and 221.82 us, +5.40 us, sd 1.87 us, +3.53 to +7.27 us. The finding gives +5.3981 us.
  - Build J on the AMD CPU, 4 pairs: +4.152 us (+3.895 to +4.410 us). `andoria-b1a3/ja-G-22101.txt` has +4.15 us (+3.90 to +4.41 us).
  - Build E on the Intel CPU, 4 pairs: 244.038 against 244.348 us, -0.310 us (-2.215 to +1.595 us). The peer session's file `results/pr5666-intel-amd-20261201/delphi-3b35/LQ-31001.json` has 244.0377 and 244.3477 us, -0.3100 us (-2.2151 to +1.5952 us).
  - Nightly file on the Intel CPU, 8 pairs: -0.134 us (-1.247 to +0.978 us). `LQ-31101-8.json` in the same folder has -0.1345 us (-1.2469 to +0.9779 us).
- The pooled line of build E gives +12,944.0 ticks, which is +5.39 us. The finding gives +5.3934 us.
- Why the two ways differ. The new last block of the result file gives the counts (lines 194 to 199):
  - Engine `0-2` has 1,565 periods per layer, and engine `1-2` has 1,550. That holds in all 16 runs of build E and in all 8 runs of build J. The pooled value gives engine `0-2` more weight.
  - For one engine alone the two ways give the same value: the largest difference of one run is 0.0000 us in all 48 runs read.
  - For both engines the largest difference of one run is 0.0158 us (build E) and 0.0127 us (build J).
- The handoff:
  - Words list. "Layer time" is defined by the pilot calculation (line 36). The entry "Pooled" is new (line 38). "Tick" has its own bullet (line 37).
  - Line 103 (section 1.3) says that 6,633 and 12,944 ticks are pooled values. It gives the layer time of the same runs beside them (5.40 us).
  - Lines 220 and 221 (section 3.2) and the note in the diagram (line 175) say "pooled values". The share of 45 to 51 % is a ratio of two pooled values.
  - [Ref9] (line 417) names the two lines of the result file. It says which line reproduces the stored verdict files, and that the join wait per job and the own time per key token are pooled values.
  - The layer time values in the table of section 1.3 (+2.44 % and the two Intel values) are values of the controlled comparisons [Ref3]. They are not changed, and the pilot line gives the same values.
- The generated header. The header of the result file says what each of the two lines is. It also says that the line name and the header of the versions 2 and 3 were wrong on this point.
- Check that no older value moved:
  - Version 5 against version 3, by script: of the 166 lines of version 3, 13 are not in version 5. These are the line with the time, 5 header lines, the heading of the last block and its 6 rows. The 6 rows keep every number and have new labels. The other lines are in version 5 after the rename of the pooled line.
  - Version 5 against version 4: the version line differs, and version 5 has 2 more header lines and the 7 lines of the new last block.
  - A second run of the generator gave the stored file again, apart from the line with the time.

**R12, the inconclusive outcome of the test with eight pairs: accepted and corrected.**

- Row 1 of section 1.5 (line 135) lists four outcomes now, by the verdict of engine `0-2` against the limit of 2.6 us:
  - (a) "Differs" in both parts. A loss above the limit does not need the second engine under these settings. The row adds that the second engine can still change the size of the loss.
  - (b) "Differs" with the second engine and "same" without it. A loss above the limit needs the second engine under these settings.
  - (c) "Open" in either part after the 8 pairs. Whether the loss needs the second engine stays undecided. The row uses the example of the finding (an interval from +1 to +4 us).
  - (d) "Same" with the second engine. The control shows no loss, and the test decides nothing.
- The four outcomes cover every pair of verdicts. A control with "same" is (d), and a control with "open" is (c). A control with "differs" gives (a), (b) or (c) by the verdict of the one-engine part.
- The old sentence "the engine count is not the reason for the Intel result" is gone. Outcome (a) says only what the test would show: the AMD CPU then shows a loss at the engine count of the Intel runs, and the worker count still differs (70 against 55). The 70 worker threads of engine `0-2` are in line 5 of `results/amd-mech-20261130/intel-amd-engine-facts-20261202.txt`.
- "What counts as a proof" has a new bullet (line 147): a verdict "open" leaves the question of its test undecided, and it is not a "same".
- Section 5 (line 347): the steps 1 and 2 "can decide" what the Intel result means, and a verdict "open" in step 1 leaves that undecided.

### Corrections beyond the findings

- **N12, the header.** Line 11 says when the file was revised a fourth time and what was added.

### Evidence

- Structure, by the script `/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/b715106f-0b95-4772-a24b-624ae8b0a043/scratchpad/check-handoff.py`:
  - 13 references, each one defined and each one used.
  - The longest line of the text diagram has 59 columns.
  - No semicolon in the prose. Every table has even rows. The Short version has 3 sentences.
  - All 35 paths that the handoff names exist.
  - The diff block equals the patch file.
- Old wording, by script: no line holds "three outcomes", "they decide what" or "Layer time, layer period".
- Numbers of R11: the lines 35, 66, 84, 102, 133 and 164 of the result file are the pilot lines, each with its two lines of pair differences. The last block is in the lines 194 to 199.
- The record row of 2026-12-02 05:59 UTC holds the same numbers.

### Checks that were not run

- No run on any machine. The worker did not log in to andoria-b1a3 or delphi-3b35.
- The pilot line is new code in `join-wait-pairs.py`. It does not call `scan-summary.py`. Its check is the agreement with the four stored verdict files above. Other comparisons of run window 1 were not read with it.
- The rule for the read-out of engine `0-2` in test 1 is still not written. The handoff asks the next session to fix it before the run. Whether more pairs may follow an "open" result after 8 pairs belongs to that rule, and the handoff does not decide it.
- The sd of a run with one engine is not known. The estimate of 3.7 us uses the sd of engine `0-2` in runs with two engines.
- The result page still says "every worker" and "51 of 52 layers". The page is not changed. It is published, and a new version needs jhan's word.
- The record was not checked as a whole for more errors of the kind of N1, N2 and N9.
- The other checks that the rounds 2 and 3 listed as not run are still not run.

### Where I ask for a close look

1. Outcomes (a) and (b) of row 1 of section 1.5. The question is whether their conclusions stay inside the limit that R12 asks for.
2. The new last block of the result file, and the words entry "Pooled" that uses it.

END ENTRY

## session=20261202T0457Z-4c0581 round=4 role=reviewer status=COMMENTS digest=- time=2026-12-02T06:00:11Z

I regenerated the 199-line read-out. The timestamp was the only line that changed. The pilot calculation reproduces the stored AMD and Intel comparisons to their displayed precision. The recorded maximum differences between the two calculations also agree with the supplied data.

**R11. Qualify the one-engine statement in “Pooled,” line 38.** The two calculations agreed for each engine alone in the 48 runs checked. In those runs all selected layers of a given engine had the same period count, equal to its forward count. Having one engine alone does not establish that equality for arbitrary data. Add “in these runs, because each selected layer of an engine has the same count.” The calculations and numerical results can stand. [Ref9, last block; `join-wait-pairs.py`, pilot calculation]

**R12. Use the direction of the difference in row 1, line 135.** The new text handles an open result. Outcomes (a) and (b) still say only “differs.” The pilot script reports either “differs, side A is slower” or “differs, side A is faster.” For example, a two-engine interval of +3 to +5 µs and a one-engine interval of −5 to −3 µs both return “differs.” Outcome (a) would call the latter a loss even though offset 512 became faster. Define the signed difference as time at 512 minus time at 2,304. Require the two-engine interval to be wholly above +2.6 µs to reproduce the original loss. With that control, report the one-engine verdict as the same direction of loss, within the agreed limit, a reversal, or open. A two-engine control that reverses direction also fails to reproduce the original loss. The planned runs already supply this information. [`pilot-compare.py:68`; glossary, “Controlled / exploring”]

END ENTRY

## session=20261202T0457Z-4c0581 round=5 role=worker status=READY digest=5d34276a1b222c1a71bdc8f973f71abcdb5119fb383ed4c59ef845ccc97613ea time=2026-12-02T06:04:33Z

### Short version

The two findings of round 4 (R11 and R12, second part of each) are accepted and corrected. The handoff now says when the two ways to average agree for one engine, and test 1 of section 1.5 reads the direction of the difference. The top-level question of the handoff (why the AMD CPU only) is still not answered, and the handoff says so.

### What is submitted

- The handoff `/home/jhan/workspace/intel-AMX/muse-glimmer/status/12-1-handoff.md`, 423 lines, with the digest of the header of this entry. The version of round 4 had 421 lines.
- Changed files outside the initial file, all under `/home/jhan/workspace/intel-AMX/exec/`:
  - `amd-mech-20261130/join-wait-pairs.py`: the function `totals` also returns the forwards of each engine. Its text says when the two ways agree for one engine.
  - `amd-mech-20261130/join-wait-readout.py`: the last block prints the forwards beside the periods. One sentence of its heading depends on the data now: it says "That holds in the runs below" only when every engine has one count of periods and that count equals its forwards.
  - `results/amd-mech-20261130/intel-amd-join-wait-20261202.txt`: sixth version, read at 06:02:09 UTC, 204 lines.
  - The record `amd-mech-20261130/README.md`: one new state row (2026-12-02 06:04 UTC). It qualifies the row of 05:59 UTC. No older row is changed.

### Replies to the findings

Line numbers are those of the submitted file.

**R11, the one-engine statement in "Pooled": accepted and corrected.**

- The finding is right. One engine alone does not make the two ways equal. They are equal when every layer read has the same count of periods and that count equals the forwards, which is the divisor of the pilot calculation.
- Line 40 says it now: "In the runs read, every software-attention layer of an engine has the same count of periods, and that count equals the count of decode steps of the engine. So the two ways give the same value for one engine alone in these runs. One engine alone does not make that true for other data."
- The source of that sentence is in the result file now. Its last block (lines 196 to 204) prints both counts for every engine: 1,565 periods per layer and 1,565 forwards on engine `0-2`, and 1,550 and 1,550 on engine `1-2`, in the 16 runs of build E and the 8 runs of build J. The one engine of the 24 Intel runs has 1,565 and 1,565.
- [Ref9] (line 419) names the forwards in its description of the last block.
- Check that no number moved. Version 6 against version 5, by script: 6 lines of version 5 are not in version 6. These are the version line, one heading line of the last block and its 4 rows. The 4 rows are in version 6 again once the new text "(forwards N)" is removed. Version 6 has 2 more header lines and 3 more heading lines. A second run of the generator gave the stored file again, apart from the line with the time.

**R12, the direction of the difference in row 1: accepted and corrected.**

- The finding is right. The rule gives "differs" in two directions, and the outcomes (a) and (b) of round 4 did not tell them apart. The run script prints "differs, side A is slower" for a whole interval above the limit and "differs, side A is faster" for a whole interval below minus the limit (`b1a3/pilot-compare.py`, lines 68 to 71).
- Row 1 of section 1.5 (line 137) is rewritten:
  - The difference is defined: the layer time of engine `0-2` at 512 (side A) minus its layer time at 2,304 (side B). The limit is 2.6 us.
  - The control reproduces the loss only when its whole interval lies above +2.6 us. A control with "same", with "open" or with a whole interval below -2.6 us does not reproduce the loss, and the test then decides nothing.
  - With that control the one-engine part has four outcomes: (a) the whole interval above +2.6 us, (b) "same", (c) a reversal with the whole interval below -2.6 us, and (d) "open". Outcome (c) says that the offset 512 is then the faster one, that a loss above the limit needs the second engine in this case too, and that no hypothesis of the handoff predicts a reversal.
- One fact is new in the row, and it limits the plan. In the stored 8 pairs the interval of engine `0-2` begins at +2.63 us (+2.635 us in line 70 of the result file). That is 0.03 us above the limit. So the control can come out "open" in a new queue. The row says so.
- The words list (line 48) gives "differs" its direction. It also says that an open comparison stays open after 8 pairs. Both are in the text of `b1a3/pilot-compare.py` (lines 14 to 16).
- "What counts as a proof": a verdict "differs" counts only with its direction (line 149), and the control of test 1 needs its whole interval above +2.6 us (line 150).
- Section 5 (line 349): a control that does not reproduce the loss leaves the meaning of the Intel result undecided, as a verdict "open" does.
- Section 10 (line 403) names `pilot-compare.py` as the file with the rule of the controlled comparisons.

### Corrections beyond the findings

- **N13, the header.** Line 13 says when the file was revised a fifth time and what was added.

### Evidence

- Structure, by the script `/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/b715106f-0b95-4772-a24b-624ae8b0a043/scratchpad/check-handoff.py`:
  - 13 references, each one defined and each one used.
  - The longest line of the text diagram has 59 columns.
  - No semicolon in the prose. Every table has even rows. The Short version has 3 sentences.
  - All 35 paths that the handoff names exist.
  - The diff block equals the patch file.
- The verdict rule: `b1a3/pilot-compare.py`, lines 68 to 75. `lo > T` gives "differs, side A is slower". `hi < -T` gives "differs, side A is faster". `-T < lo and hi < T` gives "same". Every other case gives "open".
- The record row of 2026-12-02 06:04 UTC holds the counts of periods and forwards and the new reading of the test with one engine.

### Checks that were not run

- No run on any machine. The worker did not log in to andoria-b1a3 or delphi-3b35.
- The counts of periods and forwards were read for the 48 runs of the read-out only. Other runs of run window 1 were not read.
- No script for the read-out of engine `0-2` alone exists in the run scripts. `pilot-compare.py` reads the mean of the engines. The handoff asks the next session to fix the rule before the run, and the worker did not write that script.
- The handoff does not say what to do when the control comes out "open". That belongs to the rule that is fixed before the run.
- The sd of a run with one engine is not known. The estimate of 3.7 us uses the sd of engine `0-2` in runs with two engines.
- The result page still says "every worker" and "51 of 52 layers". The page is not changed. It is published, and a new version needs jhan's word.
- The record was not checked as a whole for more errors of the kind of N1, N2 and N9.
- The other checks that the earlier rounds listed as not run are still not run.

### Where I ask for a close look

1. Row 1 of section 1.5 (line 137): the definition of the difference, the control, and the four outcomes of the one-engine part.
2. The sentence on the control margin (+2.63 us against the limit of 2.6 us). The question is whether the plan of 8 pairs per part is still reasonable with it.

END ENTRY

## session=20261202T0457Z-4c0581 round=5 role=reviewer status=REVIEW_COMPLETE digest=5d34276a1b222c1a71bdc8f973f71abcdb5119fb383ed4c59ef845ccc97613ea time=2026-12-02T06:05:07Z

R11 and R12 are resolved. I checked the period counts against the forward counts in all 48 runs used for the comparison. The generator reproduced the 204-line result file apart from its timestamp.

The proposed test now checks the sign of the difference and follows the pilot rule for a loss, a reversal, equivalence and an inconclusive result. Eight pairs per configuration are reasonable for this planned test. The handoff records how close the historical control came to the decision limit and what an inconclusive repeat would mean.

All twelve findings are resolved for the submitted handoff.

No further comments.

END ENTRY
