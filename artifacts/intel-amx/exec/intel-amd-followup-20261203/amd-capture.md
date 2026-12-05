# amd-capture.md: the K-row capture on tron itself, AMD side (andoria-07)

Record of the fork session that prepares, and later runs, the AMD side of the perf capture on tron. The record of
the whole follow-up is `README.md` in this folder. Started 2026-12-03 23:37 UTC.

## jhan's prompt item that this capture serves, word for word

> If not done yet, we need to run perf and target the code reading the K row. We expect to see AMD perf capture has
> big clock cycle wait and, if cpu has such counter register, L1 and L2 cache misses or even TLB miss. And do the
> same capture on Intel, and we do not see it. This test will confirm our theory, and it will also tell us the delay
> was on L1/L2 or page-map (TLB miss). Since our experimental code proved that, moving the data by 4KB mitigated the
> problem, I lean to TLB miss is the primary culprit.

This record covers the AMD capture on tron itself. The Intel capture and the small test program are other parts of
the follow-up, with their own records.

## Short version

The capture ran on andoria-07 on 2026-12-04, with the probe build of tron twice at the slow array offset and twice
at the fast one. At the slow offset the reads of the stored key rows (K rows) missed the first-level cache 3.9
times as often (6.5 % against 1.7 % of the sampled reads), and misses of the TLB (the table of the CPU that
translates addresses) were rare and equal on both sides (0.02 % of the sampled reads, exact counters with ratio
1.005). By the rule written before the run this speaks against a TLB cause at these accesses, and it is an
observation of a small test (2 runs per side on one machine), not a proof.

Results: section 12. Design, predictions and the rule, as written before the run: sections 2 to 4.

## Words used here

<details>
<summary>Words used here (click to open)</summary>

- **tron**: the inference program under test. **rinzler**: its production server. **Engine**: one rinzler process
  with its own FPGA cards. **Build**: a compiled tron program.
- **Build E**: the probe build of tron (local commit `311138e0c6`, never merged). The two work arrays of the
  attention kernel start at offsets that the engine reads from its environment (`TRON_PROBE_S_OFFSET`,
  `TRON_PROBE_Q_OFFSET`). Staged as `swdbuild.e-311138e0`, sha256 of rinzler `fbd8a277d9bb7059`.
- **Attention kernel**: the compiled function that computes the attention of one block of 64 tokens on the CPU.
- **K row**: the stored key vector of one token (256 bytes = 4 cache lines of 64 bytes). **V row**: the stored
  value vector of one token (512 bytes). Both lie in the KV cache, on memory pages of 1 GiB.
- **s_pages**: the score array of the kernel, 4,096 bytes on the stack of the worker thread. **dot_q**: the copy
  of the 16 query vectors, 4,096 bytes on the same stack. **Offset**: the start address of an array modulo 4,096.
- **Slow side, fast side**: offsets 512/512 (both arrays at offset 512) and 2,304/2,304. The AMD CPU loses about
  2 % of the layer time at the slow side [Ref 3].
- **Cell G**: Muse Glimmer 30B on 4 FPGA cards per engine, 2 engines, 8 users, prompt 1024, 1,536 generated
  tokens. **Round**: all 8 users send one request at the same time. **Decode rate**: generated tokens per second
  per user.
- **TLB**: the table of the CPU that translates virtual addresses into physical ones. **L1 TLB, L2 TLB**: its
  first and second level. **Page walk**: the search in the page tables of the kernel after a miss of both levels.
- **L1, L2, L3**: the first-level, second-level and third-level data cache.
- **perf**: the Linux tool that reads the counters of the CPU. **Counter group**: events that perf counts at the
  same time. The design had at most 5 events per group, so that every event is counted all the time. The groups
  as run differ (section 11, point 1). **Scaled count**: perf had the event on a hardware counter for a share of
  the window only, and it scaled the count to the whole window. Such a value is an estimate.
- **Separated**: no value of one side lies inside the range of the values of the other side. With 2 runs per
  side that is a weak test.
- **Span, block, place**: the 64 K rows of one KV page (a block of 64 tokens of the context) fill 16 KiB for one
  head. This is the span. A block is 16 K rows (4 KiB) of it. A place is one K row of it (0 to 63).
- **Core complex**: the group of cores that share one L3 cache. **Fill in work**: the CPU already fetches the
  cache line when the read misses. **Prefetcher**: the part of the CPU that fetches cache lines before a read
  asks for them. **Stride prefetcher of L1**: the prefetcher that follows a constant address step of one
  instruction.
- **kvhello**: the small test program of the main session. It repeats the read pattern of the K rows without
  tron.
- **IBS**: instruction-based sampling of AMD CPUs. The CPU picks one operation and reports registers about it: the
  address of the instruction, the address of the data, the cache and TLB result, and wait times.
- **Op window**: IBS counts operations between two samples. Every executed operation has the same chance.
  **Cycle window**: IBS counts clock cycles between two samples. The share of the samples is the share of the time.
- **DcMissLat**: clock cycles from the L1 miss of a load to the arrival of its data. **TlbRefillLat**: clock cycles
  of the refill of the L1 TLB. **TagToRetCtr, CompToRetCtr**: clock cycles from the tagging of the operation, and
  from its completion, to its retirement. Their difference is the time from tagging to completion.
- **DataSrc**: the IBS field that names the place that delivered the data of a load after an L2 miss.
  **MAB**: miss address buffer, one entry per cache line that is being filled.
- **bf16 operation**: one multiply-add on a 16-bit floating-point value. The counter
  `fp_ret_sse_avx_ops.bfloat_mac_flops` counts them. It is the measure of the work done in a window.
- **Hook**: an environment variable of the run script that starts a measurement tool for a window of the load.
- **Smoke run**: one run before the real runs. It only tests that every tool works. It is not part of the result.
- **Preflight**: a test of the perf forms on a small process of our own, before the first engine starts.
- **Desk test**: a test on the agent machine with synthetic data. It uses no test machine.
- **D1**: the stored IBS capture of 2026-11-29 (build M, the base build of that work). **C1**: the stored counter
  runs of 2026-12-01 on the other AMD machine with build E.

</details>

## 1. What exists, and what the new capture adds

- D1 on andoria-07 gave K-row read samples at offset 512 against offset 3,968 [Ref 1].
  - The reads missed the L1 cache in 8.87 % of 39,841 samples (slow) against 4.25 % of 43,278 samples (fast).
  - They missed the L1 TLB in 15 samples (0.038 %) against 9 samples (0.021 %). 2 samples against 0 needed a
    page walk.
  - The extra L1 misses lay in K rows 2 to 14 of a 4 KiB block: 7.26 % against 2.49 % [Ref 2].
- C1 counted `ls_l1_d_tlb_miss.all` (misses of the L1 data TLB) with build E at offsets 512 and 2,304 [Ref 1].
  - The values were 33.3 to 36.7 (slow) against 33.9 to 38.2 (fast) per million bf16 operations, ratio 0.978.
  - The 4 values of one side overlap the 4 values of the other side.
- Missing in the stored data:
  - the raw IBS registers (wait of every load, TLB refill time, L2 TLB bits, fills in work),
  - samples with a fixed count between two samples, in operations and in clock cycles,
  - counters for L2 TLB misses and page walks.
- The scout of this follow-up also noted that the stored TLB field of D1 was not checked against the valid bit of
  the raw register [Ref 1]. The new capture keeps the raw registers, so this point can be checked.

## 2. Design

### 2.1 Build, cell, sides, order

- Build E, cell G, on andoria-07 (named by jhan for this capture).
- Slow side: `TRON_PROBE_S_OFFSET=512 TRON_PROBE_Q_OFFSET=512`. Fast side: `2304` for both.
- Order: slow, fast, fast, slow (runs 9401 to 9404). One smoke run before them (run 9400, fast side).
- Each run has 4 rounds and starts fresh engines.

### 2.2 One measurement window per round

| Round | Hook | Start after the load start | Length | What it measures |
|---|---|---|---|---|
| 1 | `KSTAT1` | 9 s | 12 s | counter group 1 |
| 2 | `KSTAT2` | 32.5 s | 12 s | counter group 2 |
| 3 | `KIBSOP` | 56.5 s | 12 s | IBS samples, one per 1,000,000 operations |
| 4 | `KIBSCYC` | 81.5 s | 10 s | IBS samples, one per 1,000,000 clock cycles |

- The start times come from the 40 stored runs of cell G with 4 rounds on andoria-07 (160 rounds) [Ref 4].
  - The longest request of a round lasts 23.14 to 23.98 s (median 23.27 s). The slow builds are at the upper end.
  - The first token arrives 3.85 to 3.92 s after the request (mean of a round).
  - The whole load lasts 94.95 to 97.35 s. That is 1.94 to 2.23 s more than the 4 longest requests together.
    This time holds the warm-up of the load client and the short gaps between the rounds.
  - The stored runs hold no clock time per request. So the place of a round inside the load is an estimate:
    est. 1.3 s before the first request, and est. 23.4 s (fast builds) to 23.9 s (slow builds) from one round
    to the next.
  - With these values every window keeps est. 2.3 s or more to both ends of its generation phase.
- The new run script records the clock time of the load start and of every request. So the read-out measures the
  real distance of every window to both ends of its round, for every run.
- The counter windows come first. They add no time to a round, so they cannot shift the IBS windows.
- The windows do not overlap. The two IBS windows use the same sampling unit of the CPU.
- Counter group 1: `fp_ret_sse_avx_ops.bfloat_mac_flops`, `ls_l1_d_tlb_miss.all`, `ls_l1_d_tlb_miss.all_l2_miss`,
  `ls_l1_d_tlb_miss.tlb_reload_4k_l2_hit`, `ls_l1_d_tlb_miss.tlb_reload_4k_l2_miss`.
- Counter group 2: `fp_ret_sse_avx_ops.bfloat_mac_flops`, `ls_l1_d_tlb_miss.tlb_reload_1g_l2_hit`,
  `ls_l1_d_tlb_miss.tlb_reload_1g_l2_miss`, `ls_bad_status2.stli_other` (a load that could not complete because
  of a conflict with an earlier store), `ls_stlf` (a load that took its data from an earlier store).
- Every event counts user mode only (`:u`). Both groups hold the work counter, so every event is divided by the
  work of its own window.

### 2.3 The perf commands of the hooks

All four hooks are additions to a copy of the run script. The old hooks are unchanged [Ref 5].

```bash
# counters (KSTAT1, KSTAT2); <tids> = the worker threads of one engine
taskset -c 0,192,191,383 perf stat -x, -e <5 events> -t <tids> -o <results>/l2/logs/<run>.<engine>.kstat1 -- sleep 12
# IBS (KIBSOP: cnt_ctl=1, KIBSCYC: cnt_ctl=0)
taskset -c 0,192,191,383 perf record -q -e ibs_op/cnt_ctl=1/ -c 1000000 -R -d -T --sample-cpu -t <tids> \
    -o /var/tmp/jhan/intel-amd-followup-20261203/tron-cap/<run>.<engine>.ibsop.data -- sleep 12
# after the engines stopped: one line per sample
perf script -D -F comm,tid,cpu,ip,dso,dsoff,addr -i <capture file> | python3 ibs_parse2.py --map <text mapping> | gzip -1
```

- perf itself runs on the 4 CPUs of the load client. No engine thread runs there.
- The capture file stays on the local disk of the machine. The dump runs after the engines stopped, so it
  disturbs no measurement. All four dumps of a run run at the same time.
- A capture file is removed when its list holds 1,000 samples or more and the copy on the filer equals the local
  list. Otherwise the file stays, and the run fails with a `RUN-ABORTED` line.
- A run also fails when a counter file does not hold one count per event.
- If the dump with the field list gives fewer than 1,000 samples, the script dumps again without the field list.
  That plain form is the one that the main session tested on andoria-07 [Ref 6].
- `ibs_parse2.py` takes every field from the bits of the raw registers. For the first 20,000 samples of every
  list it compares its values with the numbers that perf prints, and counts the differences.

### 2.4 The instructions that the read-out looks at

Verified in the rinzler program of build E with `objdump`, on the agent machine [Ref 7]. The kernel function
starts at 0x193f190 and has 13,649 bytes. File offset = address - 0x1000.

| Class | What | Instructions | Addresses |
|---|---|---|---|
| k | reads of the K row, one per cache line of the row | 4 | 0x1940d0c, 0x1940d1f, 0x1940d27, 0x1940d2f |
| q | reads of `dot_q` in the same loop | 4 | 0x1940cf0, 0x1940cf8, 0x1940d00, 0x1940d13 |
| s | store of one score into `s_pages` in the same loop | 1 | 0x1940d63 |
| v | reads of V rows in the softmax part | 16 | 0x19413bb to 0x1941416, 0x194181b to 0x1941876 |
| sl | reads of `s_pages` in the softmax part (12 of 64 bytes, 4 of 4 bytes) | 16 | 0x1940e52 to 0x1941a16 |
| ss | stores into `s_pages` in the softmax part | 12 | 0x1940f14 to 0x1941677 |
| fill | stores that fill `s_pages` before the loop | 64 | 0x1940654 and the 63 that follow |

The dot-product loop runs from 0x1940cf0 to 0x1940d76. One pass handles one query head of one key token.

### 2.5 Read-out (`a07/kcap_readout.py`)

Every line of the read-out names its run or its side. A side pools its two runs.

- Table 0, checks of every run:
  - the engines ran build E (sha256), with the offsets of the side in their environment,
  - every window lies inside the generation phase of one round (from the clock times of the requests),
  - the parser found no bit layout difference, no file offset difference and no lost sample,
  - the start of both arrays modulo 4,096, as the sampled data addresses show it, equals the offset of the side,
  - the decode rate per round. Rounds 1 and 2 have no sampling, so they give the rate difference of the sides.
- Table 1, per class, op window and cycle window: share of the samples, share of L1 misses and the source of the
  data (L2, L3 or the same core complex, memory, other), mean DcMissLat per miss and per access, share of misses
  that found a fill in work, share of L1 TLB misses and of L2 TLB misses, TlbRefillLat per access, mean
  TagToRetCtr and CompToRetCtr, and the share of accesses with 30 cycles or more from tagging to completion.
- Table 2: the K-row reads by the place of the K row inside its 4 KiB page (0 to 15) and by cache line (0 to 3).
- Table 3, cycle window: clock cycles per generated token, by code region (kernel function, loop, each class).
- Table 4: the counters per million bf16 operations, one value per run and engine, with the ratio slow/fast.
  "sep" marks an event whose 4 values of one side do not overlap the 4 values of the other side.
- Table 5, per class: the share of L1 TLB misses and of L2 TLB misses, the TLB refill time, the share of L1
  cache misses, the cache-miss wait, and the time from tagging to completion. The three times have one unit
  (clock cycles per access), so the table shows which of them carries the difference between the sides.
- Last line: `PROBLEMS: none`, or the list of the failed checks.

### 2.6 Sample counts, and the rule for the count between two samples

- est. 600,000 to 700,000 samples per engine in the op window, and est. 400,000 in the cycle window. Basis: C1
  counted 6.97e11 instructions and 6.44e11 cycles of the worker threads per engine in 16 s [Ref 1].
- est. 20,000 to 80,000 K-row read samples per engine in the op window.
- Rule, fixed before the smoke run:
  - Target: 40,000 K-row read samples or more per run in the op window, 10,000 or more in the cycle window.
  - If the smoke run gives fewer, the count between two samples is divided by 2 or by 4 (not below 250,000).
  - If the dump step of the smoke run takes more than 60 s, the count is doubled. This rule goes before the
    target, because the time limit of section 5 goes first.
  - If round 3 or round 4 of the smoke run is more than 5 % slower than rounds 1 and 2 (decode rate over all
    tokens), the count is doubled, as long as the target above still holds.
  - If a window of the smoke run keeps less than 1.5 s to one end of its generation phase, its start is moved to
    the middle of that phase.
- est. 0.4 to 0.5 GB of sample lists on the filer for the 5 runs.

### 2.7 What the capture can show, and what it cannot

- It shows the TLB result of the sampled access only. A page walk that another access causes is not charged to
  the sampled one. The counters of group 1 and group 2 cover that gap: they count every L1 TLB miss of the
  worker threads.
- No event of the instruction TLB is in the list.
- In the cycle window a wait is charged to operations that follow it. The split between large code regions is
  exact. The split between two neighbour instructions is not.
- The test is small: 2 runs per side on one machine. Its result is an observation. It is not a proof.

## 3. Predictions, fixed 2026-12-04 00:35 UTC, before the first run

Predictions 1 to 3 come from the main session, which calls them a guess. The numbers, and predictions 4 to 8,
are mine.

1. **K-row reads, L1 misses.** More L1 misses at the slow side, ratio slow/fast between 1.5 and 2.5 in both
   windows. Cycle window: 7 to 10 % (slow) against 3.5 to 5.5 % (fast), as in D1 [Ref 1]. Op window: the same
   direction. Its size is not predicted, because no stored capture counted operations.
2. **K-row reads, wait.** The time from tagging to completion and DcMissLat per access are longer at the slow
   side. Size not predicted. D1 on andoria-07 had a mean sample weight of 24.4 against 17.7 cycles [Ref 1].
3. **K-row reads, TLB.** L1 TLB misses in 0.1 % of the reads or less on both sides. L2 TLB misses in 0.02 % or
   less. D1 had 0.038 % and 0.021 % [Ref 1].
4. **Accesses to the two stack arrays (classes q, s, sl, ss, fill), TLB.** L1 TLB misses in 0.1 % or less on
   both sides. In D1 the `dot_q` reads hit the L1 TLB in 77,853 of 77,855 samples [Ref 1].
5. **Counters.** `ls_l1_d_tlb_miss.all` between 30 and 42 per million bf16 operations on both sides, ratio
   between 0.9 and 1.1, not separated (C1: 33.3 to 38.2, ratio 0.978). The 5 other TLB events: no stored value.
   Predicted: no event is separated with a ratio above 1.2. `ls_bad_status2.stli_other` and `ls_stlf`: ratio
   between 0.9 and 1.1 (C1: 0.981 and 1.019).
6. **Place of the extra misses.** The extra L1 misses of the slow side lie in K rows 2 to 14 of a 4 KiB page.
   Rows 0 and 1 miss often on both sides (D1: 16.4 % against 12.8 %) [Ref 2].
7. **Rate.** The decode rate of rounds 1 and 2 is 1.5 to 3 % lower at the slow side. Basis: +4.69 us of about
   221 us layer time for the same two settings on this machine [Ref 3].
8. **Time.** The kernel function takes 2 to 5 % more clock cycles per generated token at the slow side (C1:
   +4.3 % cycles per bf16 operation) [Ref 1]. Which class holds the extra cycles is not predicted.

## 4. Rule for the TLB question, fixed before the first run

jhan leans to a TLB miss as the main cause. The capture supports that cause if one of these holds at the slow
side and not at the fast side:

- **T1**: more than 1 % of the K-row reads miss the L1 TLB (op window).
- **T2**: more than 1 % of the accesses of one stack-array class (q, s, sl, ss, fill) miss the L1 TLB.
- **T3**: one TLB counter per million bf16 operations is separated between the sides, with a ratio above 1.2.

The capture speaks against a TLB cause at these accesses if all three fail while the rate difference of
prediction 7 shows in the same runs. The report will then name the numbers that differ between the sides (L1
misses, the source of the data, the waits, the two store-against-load counters).

In both cases the report gives the TLB refill time and the cache-miss wait of every class in clock cycles per
access, for both sides (table 5). So the reader sees how much time each of them can explain.

Hypotheses for the report, not shown by any stored test:

- The loss depends on the place of an array inside a 4 KiB page. A TLB cause fits that. A mechanism that compares
  only the low 12 address bits of a store and a load fits it too. So does a prefetcher that stops at a 4 KiB
  border. Measurement that separates them: T1 to T3 for the TLB, `ls_bad_status2.stli_other` and the wait of the
  reads without an L1 miss for the store-against-load case, the share of misses with a fill in work for the
  prefetcher case.

## 5. Machine rules for the run

- The start waits for the word of the main session. andoria-b1a3 and delphi-3b35 are not used.
- First the state look (`a07-state.sh`, read-only). No start in these cases:
  - an engine of any account runs, or an FPGA card is open,
  - a process of another account uses 50 % of one CPU or more,
  - a queue or a measurement tool of our own account still runs.
- If another account is logged in and runs nothing, the queues get `a07/allow-users.env` as fourth argument.
  It switches off the refusal for a logged-in account. The limit for a busy foreign process stays in force.
- The run script records `/dev/hugepages/*` (size, owner) before the first run. `restore-hugepages.sh` sets the
  sizes back after the last run and removes the files that our engines created.
- 44 huge pages of 1 GiB per engine (the cap of the account is 45 per process).
- Engines are searched by command line. tron renames its main thread.
- The queue start command has no `taskset` and no extra environment.
- Times come from `date -u`.
- Time limit: about 25 minutes for all runs. If a repeat would break the limit, the queue is stopped after the
  current run, the huge page files are restored, and the report says what exists.
- Left on the machine after the capture: the tree of build E (`/var/tmp/jhan/l2-arm-E/tron-swdbuild.e-311138e0`,
  155 MB), the local script copy, the small text files of the preflight, and lock files. Deleting them needs
  jhan's word.

## 6. Start commands

```bash
A=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203/a07
R=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/tron-cap
L=/var/tmp/jhan/intel-amd-followup-20261203/scripts-a07-01
E=/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/swdbuild.e-311138e0/opt/positron/bin/rinzler

# 1. state before (read-only, 6 s)
mkdir -p $R; ssh jhan@andoria-07 "bash $A/a07-state.sh" | tee $R/state-before.txt
# 2. local copy of the scripts
ssh jhan@andoria-07 "[ ! -e $L ] && cp -r $A $L && sha256sum $L/l2-run.sh"
# 3. preflight of the perf forms (no engine, about 10 s); the last line must be PREFLIGHT-OK
ssh jhan@andoria-07 "bash $L/preflight.sh $L/specs/kcap.spec" | tee $R/preflight.txt
# 4. smoke run (detached); wait for the marker $R/queue-kcap-smoke.done
ssh jhan@andoria-07 "(setsid nohup bash $L/queue-extra.sh $L $L/specs/kcap-smoke.spec kcap-smoke >/dev/null 2>&1 </dev/null &)"
# 5. check of the smoke run, on the agent machine
python3 -B $A/kcap_readout.py --l2 $R/l2 --binary $E --fast G__E__p9400 | tee $R/readout-smoke.txt
# 6. the 4 capture runs (detached); wait for the marker $R/queue-kcap.done
ssh jhan@andoria-07 "(setsid nohup bash $L/queue-extra.sh $L $L/specs/kcap.spec kcap >/dev/null 2>&1 </dev/null &)"
# 7. huge page files back, state after
ssh jhan@andoria-07 "SETTINGS=$L/settings-andoria-07.sh bash $L/restore-hugepages.sh" | tee $R/restore.txt
ssh jhan@andoria-07 "bash $A/a07-state.sh" | tee $R/state-after.txt
# 8. read-out
python3 -B $A/kcap_readout.py --l2 $R/l2 --binary $E --slow G__E__p9401,G__E__p9404 --fast G__E__p9402,G__E__p9403 \
    --json $R/readout.json | tee $R/readout.txt
```

- While a run is in its load, no command goes to the machine. The wait reads the marker files on the filer.
- The capture queue starts only when the smoke run is `RUN-OK`, its read-out ends with `PROBLEMS: none`, and the
  rule of section 2.6 is applied.
- Emergency stop, in this order: the queue (`kill $(cat /var/tmp/jhan/intel-amd-followup-20261203/tron-cap/queue.pid)`),
  the chain and the run (`pkill -u jhan -f '[l]2-chain.sh'`, then `'[l]2-run.sh'`, then `'[l]2-load.py'`), perf
  (`pkill -u jhan -x perf`), the engines (`ROOT=/var/tmp/jhan/l2-arm-E VERSION=swdbuild.e-311138e0 bash $L/l2-stop.sh`),
  then step 7.

## 7. Runs and estimated time

| Run | Side | Offsets | Use | est. time |
|---|---|---|---|---|
| preflight | none | none | perf forms on a small process, no engine | 0.3 min |
| `G__E__p9400` | fast | 2,304/2,304 | smoke run, all four windows, one attempt | 2.6 to 3.8 min |
| `G__E__p9401` | slow | 512/512 | capture | 2.6 to 3.1 min |
| `G__E__p9402` | fast | 2,304/2,304 | capture | 2.6 to 3.1 min |
| `G__E__p9403` | fast | 2,304/2,304 | capture | 2.6 to 3.1 min |
| `G__E__p9404` | slow | 512/512 | capture | 2.6 to 3.1 min |

- est. 13 to 17 minutes of machine time, and est. 18 to 22 minutes with the looks and the check of the smoke run.
- Basis: the chain log holds 42 stored runs of cell G that ended with code 0. Their median is 127 s [Ref 4]. The dump step
  is est. 30 to 100 s in the smoke run. No stored run measured it. The rule of section 2.6 holds it at 60 s or
  less in the capture runs.
- A failed capture run is repeated once by the chain script (est. 3 minutes more).

## 8. Files

Folder `exec/intel-amd-followup-20261203/a07/`. Copies come from `exec/amd-fix-20261128` [Ref 5].

| File | State |
|---|---|
| `l2-run.sh` | copy with the 4 new hooks, the clock time of the load start, the dump step and the two fail rules |
| `l2-chain.sh` | copy; new folders; new input `RUN_TRIES` (the smoke run uses 1) |
| `queue-extra.sh` | copy; new folders; a refused run is tried 3 times; the queue stops at the first failed chain |
| `l2-load.py` | copy; every request row also holds 3 clock times |
| `l2-prepare-arms.sh`, `restore-hugepages.sh` | copies; new results folder |
| `settings-andoria-07.sh` | copy; no value changed |
| `l2-start.sh`, `l2-stop.sh`, `load-snapshot.py`, `filepages.py`, `freq-sample.py` | unchanged copies |
| `ibs_parse2.py` | new: raw IBS dump to one line per sample |
| `kcap_readout.py` | new: the read-out of section 2.5 |
| `a07-state.sh` | new: read-only state of the machine |
| `preflight.sh` | new: test of the perf forms before the first engine |
| `allow-users.env` | new: optional fourth queue argument (section 5) |
| `specs/kcap-smoke.spec`, `specs/kcap.spec` | new: the run lists of the design (5 events per counter group). Not used: see section 11 |
| `specs/kcapw-smoke.spec`, `specs/kcapw.spec` | new on 2026-12-04: the run lists as run (section 11) |
| `specs/kcap6-smoke.spec`, `specs/kcap6.spec` | new on 2026-12-04: 6 events per group, used by one preflight only |
| `specs/kcap-smoke2.spec`, `specs/kcapw-smoke2.spec` | new on 2026-12-04: second smoke run, not used |
| `kcap_verdict.py` | new on 2026-12-04: prints the numbers of every prediction and of the TLB rule from the JSON output of the read-out |
| `kcap_timesplit.py` | new on 2026-12-04, after the runs: K-row reads of a window by quarter of the sample list of each thread |
| `kcap_tlbcheck.py` | new on 2026-12-04, after the runs: checks of the TLB bits against the exact counters, TLB numbers of the whole kernel function, fill stores by stack page |

Results are in `exec/results/intel-amd-followup-20261203/andoria-07/tron-cap/` (section 12.11 lists the files).

## 9. Not verified without the test machine

1. perf attaches to the worker threads of a running engine in the form of section 2.3 (`-t` with `-R -d -T`).
   D1 attached by thread in another form [Ref 1]. The preflight tests the new form on a small process. The smoke
   run tests it on the engines.
2. The text of `perf script -D` for a capture by thread, with the sample time and with the field list. The
   parser accepts the sample header with the CPU and the time, with one of them, or with none.
3. `perf stat` takes the 9 event names with `:u` on given threads, in groups of 5, and counts every event all the
   time. The main session checked the names and one group of 5 on its small test program.
4. The bit positions of the TLB and wait fields on values that are not zero. The 1,225 samples of the trial of
   the main session had zero in these fields [Ref 6]. The parser checks the first 20,000 samples of every list.
5. The sample counts, the cost of the sampling and the time of the dump at a count of 1,000,000. Section 2.6 has
   the rule.
6. Whether the windows lie inside the rounds with these hooks. The read-out checks it for every run.
7. Whether the CPU varies the start of the operation count between two samples. If it does not, a fixed count
   can hit the same place of the loop every time. Check in the data: the 4 K-row reads execute equally often, so
   each must hold about 25 % of the K-row read samples of the op window (table 2, by cache line).
8. No window agreed with bcraig is known to this session. bcraig ran engines on this machine on 2026-12-02. The
   load check before and after every run sees a start of his engines during the capture. Such a run is refused
   or void.

## 10. State rows (UTC)

| Time | State |
|---|---|
| 2026-12-03 23:37 | Start of the preparation. Scout map read [Ref 1]. |
| 2026-12-03 23:49 | Folder `a07/` created. Copies of the run scripts of `exec/amd-fix-20261128`. |
| 2026-12-03 23:51 | Read-only look at andoria-07: 905 GB free on the local disk, the trial files of the main session present. |
| 2026-12-04 00:02 | Build E checked with `objdump`: the 4 K-row reads at the addresses of the scout. Classes q, s, v, sl, ss, fill identified. Parser tested on a synthetic dump made from the trial list: 1,225 samples, 0 layout differences. Read-out tested on a synthetic results folder: it returns the built-in rates. |
| 2026-12-04 00:11 | Desk test of the new shell blocks with a small script in the place of perf: 4 cases (good, no capture file, counter file without a count, one event not counted). All behave as designed. |
| 2026-12-04 00:19 | Changes: all dumps of a run go at the same time, the dump time is recorded, the parser sums the lost samples, a counter file must hold one count per event, `RUN_TRIES`. Desk test repeated: 5 cases, all as designed. |
| 2026-12-04 00:21 | `a07-state.sh` run once on andoria-07, pinned to CPUs 8 to 23 (read-only, 6 s). State: no engine, no card open, nobody logged in, 120 of 136 (node 0) and 136 of 136 (node 1) huge pages free, 4 huge page files of bcraig with 4 GiB each, a dump of the main session in work (`ibs-kv.sh`). `preflight.sh` tested on the agent machine with the same script in the place of perf: good case and failing case as designed. |
| 2026-12-04 00:26 | Read-out: new check of the array start from the sampled data addresses. Listing of build E read again: the softmax part addresses `s_pages` through the same pointer that the score store uses. Desk test with a wrong place in one run: 4 problems reported, as designed. |
| 2026-12-04 00:33 | Round and load times measured again from the 40 stored runs (160 rounds). Three windows were moved 0.5 s earlier (32.5 s, 56.5 s, 81.5 s), so that both ends keep est. 2.3 s or more. |
| 2026-12-04 00:35 | Design, predictions (section 3) and the TLB rule (section 4) fixed. No run on andoria-07 yet. Waiting for the start word of the main session. |
| 2026-12-04 00:36 | Desk test of the good case once more, with the event lists of `specs/kcap.spec`: all four windows start, the record holds 20 counter lines (2 engines x 2 groups x 5 events), the dump step takes 1 s, and the local folder keeps the lock file alone. |
| 2026-12-04 00:40 | Last checks at the desk. The 19 files of `a07/` are unchanged since 00:36 (checksums listed), and all scripts pass the syntax check. `l2-start.sh` takes build E from the staged tree [Ref 7]. Its 4 files are present, and the sha256 prefix of rinzler equals `L2_SHA_E` of the settings file. Report "ready" sent to the main session. |
| 2026-12-04 00:48 | Start word of the main session. It reports andoria-07 free of its runs since 00:48:22. |
| 2026-12-04 00:52 | State look before (`state-before.txt`): LOAD-OK, all CPUs 0.03 % busy, no engine of any account, no card open, nobody logged in, no tool of ours. Huge pages free: 120 of 136 on node 0, 136 of 136 on node 1. 4 huge page files of bcraig, 4,294,967,296 bytes each. `nmi_watchdog` 1. Local copy `scripts-a07-01` made. |
| 2026-12-04 00:52 | Preflight with 6 events per counter group: PREFLIGHT-FAILED on both counter groups (five events counted 66 % of the time, one 83 %). Both IBS forms and both dump forms work [Ref 8]. |
| 2026-12-04 00:53 | Preflight with the groups of section 2.3 (5 events): PREFLIGHT-FAILED on both counter groups (every event counted 79 to 80 % of the time) [Ref 8]. |
| 2026-12-04 00:55 | Parser fixed (section 11, point 2). Counter groups changed (section 11, point 1). Desk test of the good case with the new run lists: 24 counter lines (2 engines x (4 + 8) events). |
| 2026-12-04 00:58 | Second local copy `scripts-a07-02`. Preflight with the groups as run: PREFLIGHT-OK at 00:58:46. Group 1: 4 events, each counted 100 % of the time. Group 2: 8 events, counted 49 to 62 % of the time. IBS in operations: 28,431 samples in 2 s. IBS in cycles: 7,257 samples in 2 s. File offset check: 26,490 equal, 0 different [Ref 8]. |
| 2026-12-04 00:58 | Smoke run started at 00:58:56 (queue `kcapw-smoke`, run `G__E__p9400`). |
| 2026-12-04 01:01 | Smoke run ended at 01:01:22 with `RUN-OK`. 32 of 32 requests. Decode rate per round: 79.79, 79.27, 78.42, 78.38 tokens per second and user (the two rounds with IBS are 1.4 % slower). Group 1 counted 100 % of the time, group 2 50 to 62 %. Lists: 576,458 and 581,211 samples in the op window, 402,036 and 410,032 in the cycle window, 0 lost. K-row read samples: 70,942 (op window) and 19,327 (cycle window). Dump step 10 s. File offset check: 0 different in all four lists. |
| 2026-12-04 01:03 | Check of the smoke run. The read-out reported 2 problems: both IBS windows "not inside one round". Cause: the read-out took the end of the perf record process for the end of the window. perf record ends 5 s after its last sample. The samples span 12.30 s and 10.33 s. Read-out fixed: the window ends with the last sample. After the fix: all four windows inside their rounds (2.8 s or more to both ends), `PROBLEMS: none` (`readout-smoke.txt`). Rule of section 2.6: no change of the counts needed. The sampled data addresses put `dot_q` and `s_pages` at offset 2,304, as the engine environment says. |
| 2026-12-04 01:03 | Capture queue started at 01:03:36 (queue `kcapw`, runs `G__E__p9401` to `G__E__p9404`). |
| 2026-12-04 01:13 | Capture queue ended at 01:13:14. Runs by the chain log: `G__E__p9401` (slow) 01:03:40 to 01:06:02, `G__E__p9402` (fast) 01:06:05 to 01:08:23, `G__E__p9403` (fast) 01:08:26 to 01:10:46, `G__E__p9404` (slow) 01:10:49 to 01:13:11. Every run `RUN-OK` at its first attempt. Dump step 10 to 12 s. 0 lost samples. The wait for the queue end read the marker files on the filer. |
| 2026-12-04 01:13 | Huge page files restored at 01:13:21 to 01:13:24 (`restore.txt`): the 4 files of bcraig back from 11,811,160,064 to 4,294,967,296 bytes, the 4 files of our engines removed. State look after at 01:13:24 to 01:13:30 (`state-after.txt`): LOAD-OK, all CPUs 0.02 % busy, no engine, no card open, nobody logged in, no process of ours, huge pages free 120 of 136 (node 0) and 136 of 136 (node 1). |
| 2026-12-04 01:13 | Read-out at 01:13:41 to 01:13:56: `PROBLEMS: none` (`readout.txt`, `readout.json`). Verdict list after it (`verdict.txt`). |
| 2026-12-04 01:21 | Check of the window position: K-row reads by quarter of the sample list (`kcap_timesplit.py`, `timesplit.txt`). The first run of the tool found no K-row sample, because it compared addresses with file offsets. Fixed, second run at 01:21:42. |
| 2026-12-04 01:32 | Checks of the TLB bits against the exact counters, TLB numbers of the whole kernel function, fill stores by stack page (`kcap_tlbcheck.py`, `tlbcheck.txt`). All done on the agent machine from the stored lists. Section 12 written. |

## 11. Changes after the start word of the main session (2026-12-04 00:48 UTC), before the first engine start

The main session gave the start word and added a request. The read-out shall give the splits of its small test
program kvhello, and the counter groups shall hold four more counters if a place is free without a longer run.

1. **Counter groups.** The preflight showed that the groups of section 2.3 do not count all the time on this
   machine [Ref 8].
   - A group of the work counter and 5 events: five events were counted 66 % of the time and one 83 %.
   - A group of the work counter and 4 events (the design of section 2.3): every event was counted 79 to 80 % of
     the time.
   - A group of the work counter and 3 events: every event was counted 100 % of the time.
   - Hypothesis for the limit: the work counter needs two of the six hardware counters of a CPU, and the watchdog of
     the kernel holds one (`nmi_watchdog` is 1 on this machine). The preflight numbers fit this. No test here
     separates it from other causes.
   - Decision: group 1 holds the work counter and 3 events and counts all the time: `ls_l1_d_tlb_miss.all`,
     `ls_l1_d_tlb_miss.all_l2_miss`, and `l2_cache_req_stat.ls_rd_blk_c` (data reads that missed the second-level
     cache, one of the counters that the main session asked for). Group 2 holds the work counter and 7 events:
     the four reload events by page size, `ls_bad_status2.stli_other`, `ls_stlf`, and `l2_pf_hit_l2.l1_stride`
     (requests of the stride prefetcher of the first-level cache that hit the second-level cache, also asked for).
     perf counts the events of group 2 in turns and scales the counts to the window. So every value of group 2 is
     an estimate. The read-out prints the counted share of every event.
   - Not added: `l2_pf_miss_l2_l3.l1_stream` and `ls_hw_pf_dc_fills.*`. No place is free without a longer run.
   - No prediction was fixed for the two added events. Prediction 5 and rule T3 keep their text.
2. **Parser.** The dump of a capture with `-d` holds a line ` . data_src:` before the normal output line. The
   parser took it for the normal line, so its check of the file offset compared nothing. Fixed: lines that start
   with a dot are skipped. After the fix the check compared 26,490 samples of the preflight with 0 differences
   [Ref 8]. The file offsets in the lists did not depend on this check.
3. **Read-out.** New column `mis>L2%` (share of the first-level cache misses that also missed the second-level
   cache). New table 2b (K-row reads by block of 16 K rows: the 4 KiB page of the K row inside its 16 KiB span)
   and table 2c (miss share by the 64 places of that span). New option `--scaled-groups 2`.
4. **Start commands as run.** Local copy `scripts-a07-02`. Run lists `specs/kcapw-smoke.spec` and
   `specs/kcapw.spec`, queue names `kcapw-smoke` and `kcapw`. The run names stay `G__E__p9400` to `G__E__p9404`.
   The run lists `kcap6*.spec` were used by the preflight only. The run lists `kcap.spec`, `kcap-smoke.spec`,
   `kcap-smoke2.spec` and `kcapw-smoke2.spec` were not used.

## 12. Results of the capture (runs of 2026-12-04, 01:03 to 01:13 UTC)

The numbers of this section come from the read-out and the verdict list [Ref 9], and from two later checks of
the sample lists [Ref 11]. Where four values stand in a row, the order is: slow runs `G__E__p9401` and
`G__E__p9404`, then fast runs `G__E__p9402` and `G__E__p9403`. The test was small: 2 runs per side on one AMD
machine. Its result is an observation. It is not a proof.

### 12.1 What ran, and the checks of the runs

- The 4 capture runs ran in the order slow, fast, fast, slow. Each ended with `RUN-OK` at its first attempt.
- The read-out reports `PROBLEMS: none`. Its checks:
  - The sha256 of the running program equals build E in every run.
  - Every window lies inside the generation phase of its round, with 2.7 s or more to both ends.
  - The sampled data addresses put `dot_q` and `s_pages` at offset 512 in the slow runs and at offset 2,304 in
    the fast runs.
  - Each of the 4 K-row read instructions holds 24.8 to 25.2 % of the K-row samples of the op window. So the
    fixed count between two samples did not favour one place of the loop.
  - No sample was lost. The check of the file offsets found 0 differences in all 16 lists.
- Samples of K-row reads: 67,429 and 67,143 (slow) against 71,038 and 71,999 (fast) in the op window, and
  21,290 and 21,119 against 19,682 and 19,852 in the cycle window.
- Load of the machine: all CPUs 0.03 % busy before the first run and 0.02 % busy after the last run [Ref 10].

### 12.2 Verdict on the 8 predictions of section 3

| No. | Prediction, in short | Measured | Verdict |
|---|---|---|---|
| 1 | K-row reads miss L1 more often at the slow side, ratio 1.5 to 2.5. Cycle window: 7 to 10 % against 3.5 to 5.5 %. | Op window: 6.49, 6.60 % against 1.62, 1.72 %, ratio 3.93. Cycle window: 11.26, 11.54 % against 4.74, 4.96 %, ratio 2.35. Separated in both windows. | **Fails by its numbers.** The direction is as predicted. The effect is larger than predicted. |
| 2 | K-row reads wait longer at the slow side. | Cache-miss wait per read, op window: 15.47, 15.29 against 7.75, 7.29 cycles. Tagging to completion: 62.5, 63.1 against 54.1, 54.2 cycles. Cycle window: 28.0, 34.0 against 22.1, 21.9 cycles, and 100.0, 112.7 against 96.7, 97.9 cycles. All separated. | **Holds.** |
| 3 | K-row reads: L1 TLB misses in 0.1 % or less, L2 TLB misses in 0.02 % or less, on both sides. | L1 TLB: 25 of 134,572 reads (0.019 %) against 35 of 143,037 (0.024 %). L2 TLB: 0 against 0. | **Holds.** |
| 4 | Stack-array classes q, s, sl, ss, fill: L1 TLB misses in 0.1 % or less, on both sides. | Classes q, s, sl, ss: 0 misses in 215,601 samples (slow) and 0 in 228,822 (fast). Class fill: 35 of 4,251 (0.82 %) against 12 of 4,675 (0.26 %). | **Fails for the class fill.** Holds for q, s, sl, ss. |
| 5 | TLB counters are equal on both sides. | `ls_l1_d_tlb_miss.all` (exact): 33.9 to 36.8 against 32.9 to 36.6 per million bf16 operations, ratio 1.005, not separated. The 5 other TLB events: ratios 0.978 to 1.060, none separated. `ls_bad_status2.stli_other` 0.967 and `ls_stlf` 1.016 (both est.). | **Holds.** |
| 6 | The extra L1 misses lie in K rows 2 to 14 of a 4 KiB page. Rows 0 and 1 miss often on both sides. | Rows 0 and 1: 10.82 % against 6.13 %. Rows 2 to 14: 5.91 % against 1.01 %. Row 15: 6.18 % against 1.12 %. 82 % of the extra misses lie in rows 2 to 14. | **Holds by its text.** The finer view: every row group has 4.7 to 5.1 extra misses per 100 reads. So the extra misses are spread evenly over the 16 rows. |
| 7 | The decode rate of rounds 1 and 2 is 1.5 to 3 % lower at the slow side. | 77.03, 77.04 against 79.55, 79.60 tokens per second and user: -3.19 %, separated. | **Fails by 0.19 points.** The loss is a little larger than predicted. |
| 8 | The kernel function takes 2 to 5 % more clock cycles per generated token at the slow side. | 56.75, 57.58 against 58.05, 57.99 million cycles per token: -1.47 %. | **Fails as written.** The measure does not compare equal work (section 12.7, point 4). |

### 12.3 Read-out of the K-row reads, slow against fast

"Wait" is DcMissLat, the clock cycles from the L1 miss to the arrival of the data. "Complex" is the core
complex, the group of cores that share one L3 cache. "Fill in work" means: the CPU was already fetching the cache
line when the read missed.

**Op window (every executed read has the same chance to be sampled):**

| Run | Side | Samples | L1 miss % | of the misses: also L2 miss % | data from L2 % | from L3 or complex % | from memory % | wait per miss (cycles) | wait per read (cycles) | misses with a fill in work % | L1 TLB misses (count, %) | L2 TLB misses | tagging to completion (cycles) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `p9401` | slow | 67,429 | 6.49 | 79.1 | 1.36 | 3.59 | 1.53 | 238 | 15.47 | 79.0 | 13 (0.019 %) | 0 | 62.5 |
| `p9404` | slow | 67,143 | 6.60 | 79.7 | 1.34 | 3.72 | 1.52 | 232 | 15.29 | 79.9 | 12 (0.018 %) | 0 | 63.1 |
| `p9402` | fast | 71,038 | 1.62 | 57.8 | 0.68 | 0.32 | 0.60 | 480 | 7.75 | 68.9 | 16 (0.023 %) | 0 | 54.1 |
| `p9403` | fast | 71,999 | 1.72 | 54.8 | 0.78 | 0.37 | 0.54 | 425 | 7.29 | 64.7 | 19 (0.026 %) | 0 | 54.2 |
| pooled | slow | 134,572 | 6.55 | 79.4 | 1.35 | 3.65 | 1.52 | 235 | 15.38 | 79.5 | 25 (0.019 %) | 0 | 62.8 |
| pooled | fast | 143,037 | 1.67 | 56.2 | 0.73 | 0.34 | 0.57 | 451 | 7.52 | 66.7 | 35 (0.024 %) | 0 | 54.2 |

The three "data from" columns are in percent of all K-row reads.

**Cycle window (the share of the samples follows the time):**

| Run | Side | Samples | L1 miss % | of the misses: also L2 miss % | data from L2 % | from L3 or complex % | from memory % | wait per miss (cycles) | wait per read (cycles) | misses with a fill in work % | L1 TLB misses (count, %) | L2 TLB misses | tagging to completion (cycles) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `p9401` | slow | 21,290 | 11.26 | 80.3 | 2.22 | 2.42 | 6.47 | 248 | 27.98 | 79.8 | 5 (0.023 %) | 0 | 100.0 |
| `p9404` | slow | 21,119 | 11.54 | 80.3 | 2.28 | 2.53 | 6.60 | 295 | 34.01 | 79.6 | 3 (0.014 %) | 0 | 112.7 |
| `p9402` | fast | 19,682 | 4.74 | 81.6 | 0.87 | 0.56 | 3.21 | 466 | 22.09 | 83.2 | 7 (0.036 %) | 0 | 96.7 |
| `p9403` | fast | 19,852 | 4.96 | 78.9 | 1.05 | 0.51 | 3.29 | 442 | 21.92 | 81.9 | 4 (0.020 %) | 0 | 97.9 |
| pooled | slow | 42,409 | 11.40 | 80.3 | 2.25 | 2.47 | 6.53 | 272 | 30.98 | 79.7 | 8 (0.019 %) | 0 | 106.3 |
| pooled | fast | 39,534 | 4.85 | 80.2 | 0.96 | 0.54 | 3.25 | 454 | 22.01 | 82.5 | 11 (0.028 %) | 0 | 97.3 |

**By block of 16 K rows, op window.** A block is the 4 KiB page of the K row inside its 16 KiB span. Block 0
holds the first 16 key tokens of a page visit only if the span starts at a 16 KiB boundary. The samples fit
that, and they do not prove it.

| Block | L1 miss %, slow runs | L1 miss %, fast runs | pooled slow | pooled fast | ratio | of the misses: also L2 miss %, slow / fast | wait per miss, slow / fast (cycles) | wait per read, slow / fast (cycles) | L1 TLB misses, slow / fast |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 7.70, 7.65 | 3.73, 3.71 | 7.67 | 3.72 | 2.06 | 69.1 / 47.4 | 198 / 195 | 15.21 / 7.24 | 24 of 34,246 / 32 of 36,216 |
| 1 | 5.79, 5.88 | 0.93, 1.08 | 5.83 | 1.00 | 5.80 | 80.0 / 59.2 | 242 / 673 | 14.09 / 6.76 | 0 of 33,935 / 1 of 36,123 |
| 2 | 6.22, 6.49 | 1.08, 1.15 | 6.36 | 1.12 | 5.69 | 85.6 / 72.3 | 291 / 985 | 18.50 / 11.00 | 1 of 33,609 / 1 of 35,556 |
| 3 | 6.24, 6.36 | 0.69, 0.88 | 6.30 | 0.79 | 7.99 | 85.7 / 72.6 | 217 / 644 | 13.68 / 5.08 | 0 of 32,782 / 1 of 35,142 |

- No L2 TLB miss in any block.
- Cycle window, L1 miss % by block: 11.91, 12.67 against 7.65, 8.25 (block 0). 11.66, 11.29 against 3.79, 3.72
  (block 1). 10.80, 10.52 against 4.06, 4.18 (block 2). 10.67, 11.72 against 3.25, 3.45 (block 3).

**By the 64 places of the span, op window (table 2c of the read-out):**

- Place 0 of block 0 misses L1 in 32.9 % (slow) against 30.6 % (fast) of its reads. No other place has such a
  value. So the first row of a page visit is about equal on both sides.
- Places 1 to 3: 14.5, 7.7, 5.5 % (slow) against 11.1, 4.5, 2.5 % (fast).
- Fast side: from place 4 on, and through blocks 1 to 3, every place but three lies between 0.56 and 1.31 %.
  The three others are the last place of block 1 (1.96 %) and the first two places of block 2 (2.25 %, 1.63 %).
- Slow side: places 4 to 8 have 2.9 to 4.7 %. From place 9 on, and through blocks 1 to 3, every place lies
  between 5.15 and 7.41 %.
- One place has 1,950 to 2,360 samples per side. So a single value of 6 % is good to about 0.5 points, and a
  single value of 1 % to about 0.2 points (est., one standard error).
- By cache line of the K row (4 lines of 64 bytes): 6.28, 6.07, 6.57, 7.26 % (slow) against 1.49, 1.48, 1.64,
  2.05 % (fast). All four lines carry the difference.

**Counters of the worker threads, per million bf16 operations (one value per run and engine):**

| Event | Counted | Slow | Fast | Slow / fast |
|---|---|---|---|---|
| `ls_l1_d_tlb_miss.all` (L1 TLB misses of data accesses) | 100 % of the window, exact | 33.91, 36.58, 34.81, 36.82 | 36.36, 36.60, 32.89, 35.51 | 1.005 |
| `ls_l1_d_tlb_miss.all_l2_miss` (of these: also L2 TLB miss, a page walk) | 100 %, exact | 0.607, 0.636, 0.603, 0.663 | 0.597, 0.675, 0.622, 0.671 | 0.978 |
| `l2_cache_req_stat.ls_rd_blk_c` (data reads that missed L2) | 100 %, exact | 344.2, 346.7, 333.0, 351.7 | 222.6, 231.3, 219.9, 231.0 | **1.521, separated** |
| `ls_l1_d_tlb_miss.tlb_reload_4k_l2_hit` | 50 %, est. | 37.39, 40.07, 37.23, 41.49 | 38.56, 39.26, 35.56, 37.85 | 1.033 |
| `ls_l1_d_tlb_miss.tlb_reload_4k_l2_miss` | 50 %, est. | 0.473, 0.526, 0.480, 0.578 | 0.447, 0.479, 0.471, 0.544 | 1.060 |
| `ls_l1_d_tlb_miss.tlb_reload_1g_l2_hit` | 50 %, est. | 0.695, 0.740, 0.688, 0.790 | 0.740, 0.730, 0.653, 0.698 | 1.033 |
| `ls_l1_d_tlb_miss.tlb_reload_1g_l2_miss` | 50 %, est. | 0.127, 0.132, 0.119, 0.128 | 0.115, 0.131, 0.110, 0.136 | 1.030 |
| `ls_bad_status2.stli_other` (loads held back by an earlier store) | 62 %, est. | 1170, 1160, 1070, 1137 | 1184, 1189, 1158, 1160 | 0.967 |
| `ls_stlf` (loads served from an earlier store) | 62 %, est. | 967.1, 1007, 977.9, 991.2 | 967.1, 970.7, 941.4, 1002 | 1.016 |
| `l2_pf_hit_l2.l1_stride` (requests of the L1 stride prefetcher that hit L2) | 62 %, est. | 72.42, 73.27, 71.88, 73.33 | 51.68, 48.85, 52.75, 49.76 | **1.433, separated** |

- Order of the four values: run `p9401` engine 0, `p9401` engine 1, `p9404` engine 0, `p9404` engine 1 (slow),
  and the same for `p9402` and `p9403` (fast).
- "est." marks a scaled count. perf had the event on a hardware counter for the given share of the window, and
  it scaled the count to the whole window.

**The other access classes, op window, sides pooled (slow against fast):**

| Class | Samples | L1 miss % | wait per access (cycles) | tagging to completion (cycles) | L1 TLB misses |
|---|---|---|---|---|---|
| `dot_q` reads of the loop | 134,541 / 142,877 | 0.05 / 0.07 | 0.01 / 0.02 | 29.1 / 29.0 | 0 / 0 |
| score store of the loop | 33,883 / 35,876 | 0.92 / 0.70 | no wait field for a store | 97.8 / 88.4 | 0 / 0 |
| V-row reads | 136,495 / 145,087 | 6.41 / 6.37 | 21.87 / 19.67 | 66.3 / 64.5 | 1 / 0 |
| reads of `s_pages` in the softmax part | 38,370 / 40,850 | 0.90 / 0.96 | 0.20 / 0.31 | 47.3 / 47.5 | 0 / 0 |
| stores into `s_pages` in the softmax part | 8,807 / 9,219 | 10.50 / 8.96 | no wait field for a store | 59.0 / 60.1 | 0 / 0 |
| fill stores of `s_pages` before the loop | 4,251 / 4,675 | 49.19 / 46.29 | no wait field for a store | 40.9 / 41.5 | 35 / 12 |

### 12.4 The TLB answer, by the rule of section 4

- **T1 fails.** The K-row reads missed the L1 TLB in 0.019 % of the samples at the slow side and in 0.024 % at
  the fast side. The rule asked for more than 1 % at the slow side only.
- **T2 fails.** The highest stack-array class is the class fill, with 0.82 % (slow) against 0.26 % (fast). That
  is below 1 %. The classes q, s, sl and ss have no L1 TLB miss at all.
- **T3 fails.** The 6 TLB counters have ratios of 0.978 to 1.060. None is separated.
- The rate difference of prediction 7 shows in the same runs: -3.19 %, separated.
- **So, by the rule, the capture speaks against a TLB cause at these accesses.**

What the data show for a TLB cause:

- The fill stores of `s_pages` missed the L1 TLB about three times as often at the slow side: 35 against 12
  samples (per run 20 and 15 against 4 and 8).
  - On both sides every one of these misses lies in the second 4 KiB page of the stack that the array
    touches, at the first stores into that page [Ref 11].
  - Slow side: the second page holds the last 512 bytes of the array. 35 of 506 sampled stores into it missed
    (6.9 %). They belong to the first four stores into the page (6, 6, 9 and 14 samples).
  - Fast side: the second page holds the last 2,304 bytes of the array. 12 of 2,634 sampled stores into it
    missed (0.46 %). They belong to its first five stores.
  - Every one of these misses was served by the L2 TLB. The refill took about 10 cycles per miss.
  - In time that is 0.08 against 0.03 clock cycles per fill store.
- Over all loads and stores of the kernel function the L1 TLB miss share is 0.048 % (slow) against 0.040 %
  (fast): 264 against 233 samples. Per list: 72, 61, 64, 67 against 63, 58, 51, 61. The values of the two sides
  overlap [Ref 11].

What the data show against a TLB cause:

- The K-row reads missed the L1 TLB in 0.02 % of the samples on both sides. 56 of these 60 misses lie in
  block 0. No K-row read missed the L2 TLB: 0 of 277,609 samples of the op window.
- The K rows lie on pages of 1 GiB: 99.98 % of the sampled K-row reads used a 1 GiB entry of the L1 TLB.
- The accesses of the loop to the two stack arrays (classes q, s, sl, ss) missed the L1 TLB in 0 of 215,601
  samples (slow) and 0 of 228,822 samples (fast).
- The exact counters are equal on both sides: about 35 L1 TLB misses and about 0.6 page walks per million bf16
  operations.
- No load or store of the kernel function missed the L2 TLB: 0 of 1,140,887 samples of the op window [Ref 11].
- Time: over all loads and stores of the kernel function the TLB refill costs 0.0041 (slow) against 0.0034
  (fast) clock cycles per access. The cache-miss wait costs 9.36 against 6.88 clock cycles per access [Ref 11].
  The difference of the cache-miss wait (2.48 cycles) is about 3,600 times the difference of the TLB refill
  (0.0007 cycles).
- For the K-row reads alone: the cache-miss wait is 15.38 against 7.52 cycles per read, and the TLB refill is
  0.0016 against 0.0022 cycles per read.
- est. upper bound of all TLB refill time of the kernel function: 0.27 % (slow) against 0.22 % (fast) of its
  clock cycles [Ref 11]. The difference is 0.04 points. The decode rate differs by 3.19 %.
  - How the estimate is made: one sample of the op window stands for 1,000,000 operations. So the refill sum
    of the samples, times 1,000,000, is the refill time of the window. The clock cycles of the kernel function
    come from the cycle window, scaled to the same length.

Were the TLB bits of the samples read correctly? Three checks say yes [Ref 11]:

- 99.98 % of the K-row read samples carry the bit "hit a 1 GiB entry", and no sample of the stack accesses
  does. The KV cache lies on 1 GiB pages, and the stack lies on 4 KiB pages.
- The TLB refill time is above zero in every sample with the L1 TLB miss bit, and zero in every other sample
  (0 exceptions in the 8 lists of the op window).
- The samples agree in size with the exact counters. One list of the op window holds 234 to 271 samples with
  the L1 TLB miss bit in user mode. The counter of the same run and engine gives est. 147 to 163 for a window
  of that length. The 8 lists hold 17 samples with the L2 TLB miss bit. The counters give est. 22.3.
  - Hypothesis for the factor of about 1.6 at the L1 TLB: the sample bit marks every access that misses, and
    the counter counts one reload for several accesses to the same page. The names of the sub-events
    ("reload") fit this. Test: a counter of accesses, not of reloads, if the CPU has one.

What the capture cannot say about the TLB:

- It has no event of the instruction TLB.
- It counts the TLB misses of executed loads and stores. It has no event for what a prefetcher does at a
  4 KiB border.
- It covers the worker threads of the two engines, in user mode.

### 12.5 What differs between the sides

- The K-row reads miss L1 3.9 times as often at the slow side (op window), and 2.35 times in the cycle window.
- 79.4 % of these misses also missed L2. At the fast side the share is 56.2 %.
- Source of the data, in percent of the K-row reads (op window):
  - L2: 1.35 against 0.73 (1.8 times).
  - L3 or another core of the same core complex: 3.65 against 0.34 (10.6 times).
  - Memory: 1.52 against 0.57 (2.7 times).
- A miss of the slow side waits 235 cycles on average, and a miss of the fast side 451 cycles. So the extra
  misses of the slow side are shorter than the misses of the fast side. The wait per read is still twice as
  long: 15.38 against 7.52 cycles.
- 79.5 % of the misses of the slow side found a fill in work, against 66.7 % at the fast side.
- The time from tagging to completion grows for the K-row reads (62.8 against 54.2 cycles) and for the score
  store, which needs their result (97.8 against 88.4 cycles). It is equal for the `dot_q` reads (29.1 against
  29.0 cycles).
- Exact counter: data reads that missed L2 are 52 % more frequent at the slow side, separated.
- Scaled counter (est.): requests of the L1 stride prefetcher that hit L2 are 43 % more frequent, separated.
- The other classes show no difference of this size (last table of section 12.3). The V-row reads miss L1 in
  6.41 % against 6.37 %.
- The two counters of the store-against-load case show no difference: `ls_bad_status2.stli_other` 0.967 and
  `ls_stlf` 1.016 (both est., not separated).

Not shown by the capture: why the offset of the two stack arrays changes the cache state of the K rows.

- Hypothesis: at the slow side a prefetcher brings fewer K-row lines into L1 in time. The data fit it: more L1
  misses in every block and every cache line, more misses with a fill in work, more data reads that miss L2,
  and more stride prefetcher requests that hit L2. They do not prove it.
- Measurements that would test it: the counters `l2_pf_miss_l2_l3.l1_stream` and `ls_hw_pf_dc_fills.*`, which
  this capture did not count, and a run pair with single prefetchers switched off (this needs root).

### 12.6 The same splits as kvhello

kvhello is the small test program of the main session. Its numbers come from the record of the main session
[Ref 12].

| Split | kvhello, slow against fast | tron, this capture, slow against fast |
|---|---|---|
| Data reads that missed L2 (counter) | +69 % | +52 % (exact counter) |
| Requests of the L1 stride prefetcher that hit L2 | +27 % | +43 % (est., scaled count) |
| Requests of the L1 stream prefetcher that went to memory | -12 % | not counted |
| Hardware prefetch fills from memory | -10.6 % | not counted |
| TLB misses (counters) | equal and near zero | equal: ratio 1.005 (L1 TLB) and 0.978 (page walks) |
| K-row loads, first block of 16 rows, L1 miss share | equal | 7.67 % against 3.72 %. Its first row is about equal: 32.9 % against 30.6 %. |
| K-row loads, later three blocks, L1 miss share | 1.32 to 1.36 % against 0.54 to 0.56 % | 5.83 to 6.36 % against 0.79 to 1.12 % |
| TLB misses in the sampled K-row loads | 0 in 604,899 | L1 TLB: 60 in 277,609 (0.022 %), equal on both sides. L2 TLB: 0. |

- Same direction as kvhello in every split that both have.
- Difference to kvhello: in tron the first block differs too, by a factor of 2.06. The later blocks differ by
  factors of 5.7 to 8.0.

### 12.7 What did not work, and what deviates from the plan

1. **Counter groups.** The designed groups (the work counter and 4 events) were counted for 79 to 80 % of the
   window only [Ref 8]. Section 11, point 1, has the groups as run.
   - Group 1 (the work counter and 3 events) counted all the time. Its values are exact.
   - Group 2 (the work counter and 7 events) was counted for 50 to 62 % of the window. Its values are estimates.
   - Of the four prefetcher counters that the main session asked for, two were added:
     `l2_cache_req_stat.ls_rd_blk_c` (exact) and `l2_pf_hit_l2.l1_stride` (est.). Two were not:
     `l2_pf_miss_l2_l3.l1_stream` and `ls_hw_pf_dc_fills.*`.
   - The start word said to leave the groups as they are if no place is free. The groups could not stay as
     designed, because they did not count all the time. So this is a deviation from the start word.
2. **Parser check.** The check of the file offsets compared nothing in the first two preflights (section 11,
   point 2). It was fixed before the first engine start. No list of a run was affected.
3. **Window check of the read-out.** In the check of the smoke run the read-out called both IBS windows "not
   inside one round". The read-out was wrong, not the run (state row 01:03). It was fixed before the capture
   runs. No run was repeated.
4. **The measure of prediction 8 does not compare equal work.**
   - The windows start at fixed times after the load start. A slower run is at an earlier token of its round at
     that time.
   - So the windows of the slow runs hold tokens with a shorter context. Mean context length of the tokens of
     the window (est. from the request times): 1,733 against 1,837 tokens in the op window (-5.68 %), and 1,697,
     1,699 against 1,853, 1,852 tokens in the cycle window (-8.34 %).
   - The attention work of a token grows with its context. So "clock cycles per generated token" favours the
     slow side.
   - Per token and KV page (est.: this assumes that the work is proportional to the context length, which no
     test here shows), slow against fast: kernel function +7.49 %, dot-product loop +14.29 %, K-row reads
     +22.08 %, score store +18.90 %, `dot_q` reads +5.73 %, fill stores +5.13 %, V-row reads +1.98 %. All
     separated. The reads and the stores of `s_pages` in the softmax part are not separated (+2.09 %, -0.64 %).
   - Per token, as measured: kernel function -1.47 %, dot-product loop +4.76 %, K-row reads +11.89 %, score
     store +8.99 %, `dot_q` reads -3.09 %, V-row reads -6.52 %. All separated.
   - Insufficient data for a like-for-like time of the kernel function. A cycle window that starts at a fixed
     token of the round, or a work counter inside the same window, would resolve it.
5. **Does the window position also bias the miss shares?** Checked, and the answer is no [Ref 11].
   - The K-row read samples of the op window were split into four quarters, by their place in the sample list
     of their thread. Quarter 1 is the earliest.
   - Slow runs: 5.58, 6.71, 6.59, 7.14 % and 5.69, 6.42, 7.10, 7.20 %. Fast runs: 1.57, 1.74, 1.56, 1.59 % and
     1.66, 1.73, 1.82, 1.65 %.
   - The lowest quarter of a slow run (5.58 %) is 3.1 times the highest quarter of a fast run (1.82 %).
   - At the slow side the share grows through the window. The slow windows lie earlier in the round. So the
     window position can make the difference between the sides smaller. It cannot make it.
6. **Huge page files of bcraig.** The sizes are back at 4,294,967,296 bytes, with the same owner, group and
   mode. The time of the last change of the 4 files is now 2026-12-04 01:13:23 to 01:13:24, because the restore
   step changed the size. Our engines used these files as memory while they ran. The contents were not compared
   with the contents before.
7. No run failed, and no run was repeated.

### 12.8 Limits

- 2 runs per side on one machine. "Separated" is a weak test with 2 values per side.
- The values of counter group 2 are estimates (scaled counts).
- A sample shows the TLB result of the sampled access only. The exact counters of group 1 cover all data
  accesses of the worker threads in user mode.
- The four windows of a run lie in four different rounds. So a counter value and a sample value of one run come
  from different times of the run.
- A round with an IBS window is slower by the cost of the sampling. Prediction 7 uses rounds 1 and 2, which
  have no IBS window. The rate difference also shows in rounds 3 and 4, which carry the IBS windows: 76.61,
  75.96, 76.37, 75.72 against 78.54, 78.53, 78.63, 78.56 tokens per second and user (-3.05 %).
- No window was agreed with bcraig. Nobody was logged in during the capture. Every load check before and after
  a run showed no engine and no busy process of another account.

### 12.9 The 8 points of section 9 after the run

1. perf attached to the worker threads in the designed form. It worked in the smoke run and in the 4 runs.
2. The dump text had one line that the parser did not expect (` . data_src:`). The parser was fixed before the
   first engine start.
3. A group of 5 events did not count all the time on this machine. The groups were changed (section 12.7,
   point 1).
4. The bit positions of the TLB fields were checked on values that are not zero (section 12.4, three checks).
5. Sample counts per run: 1,155,390 to 1,388,421 in the op window and 812,872 to 854,746 in the cycle window.
   The dump step took 10 to 12 s. Rounds 3 and 4 (with an IBS window) were 1.0 to 1.3 % slower than rounds 1
   and 2 (without) in the 4 runs. The share of the sampling in that difference is not separated from the
   change from round to round.
6. All windows lie inside the generation phase of their rounds.
7. Each of the 4 K-row read instructions holds 24.8 to 25.2 % of the K-row samples.
8. No engine of another account started during the capture.

### 12.10 State of the machine after the runs

State look of 2026-12-04 01:13:24 to 01:13:30 UTC [Ref 10]:

- `LOAD-OK`. All CPUs 0.02 % busy. The load average of 1 minute was 76.7 and falling (the last run had ended
  13 s before).
- No engine of any account. No FPGA card open. Nobody logged in. No queue, chain, run or measurement tool of
  ours.
- Huge pages free: 120 of 136 on node 0 and 136 of 136 on node 1, as before the capture.
- The 4 huge page files of bcraig are back at 4,294,967,296 bytes each. The 4 files that our engines created
  (`slice-4-of-8` to `slice-7-of-8`) are removed.
- Left on the machine, and deleting them needs jhan's word: the tree of build E
  (`/var/tmp/jhan/l2-arm-E/tron-swdbuild.e-311138e0`, 155 MB), and under
  `/var/tmp/jhan/intel-amd-followup-20261203/` the script copies `scripts-a07-01` and `scripts-a07-02`, the
  preflight folders `preflight-005244`, `preflight-005310` and `preflight-005833`, and `tron-cap/` with 3 empty
  lock files. The capture files of perf were removed by the run script after the dump.
- First to last command of this capture on the machine: 00:52:27 to 01:13:30 UTC (21 minutes). The 5 runs
  took 11.8 minutes of that together.

### 12.11 Files

Results folder `exec/results/intel-amd-followup-20261203/andoria-07/tron-cap/`:

| File | Content |
|---|---|
| `verdict.txt` | the numbers of every prediction and of the TLB rule, with "holds" or "fails" |
| `readout.txt` | the read-out: table 0 (checks), 1 (classes, both windows), 2, 2b, 2c (K rows by place), 3 (cycles per token), 4 (counters), 5 (TLB against cache) |
| `readout.json` | the same numbers per run, for tools |
| `timesplit.txt` | K-row reads of the op window by quarter of the window (section 12.7, point 5) |
| `tlbcheck.txt` | the checks of the TLB bits and the TLB numbers of the whole kernel function (section 12.4) |
| `readout-smoke.txt` | read-out of the smoke run `G__E__p9400` |
| `state-before.txt`, `state-after.txt` | state of the machine before and after |
| `hugepages-before.txt`, `hugepages-after.txt`, `restore.txt` | the huge page files before and after, and the output of the restore step |
| `preflight-6events.txt`, `preflight.txt`, `preflight-final.txt` | the three preflights |
| `queue-extra.log`, `l2-chain.log`, `queue-kcapw-smoke.done`, `queue-kcapw.done` | logs and end markers of the two queues |
| `l2/G__E__p9400.txt` to `G__E__p9404.txt` | the run records (`.json`: the request lists) |
| `l2/logs/<run>.<engine>.kstat1`, `.kstat2` | the counter outputs of perf |
| `l2/logs/<run>.<engine>.ibsop.tsv.gz`, `.ibscyc.tsv.gz` | the sample lists, one line per sample (`.map`: the address range of the program) |

Tools in `exec/intel-amd-followup-20261203/a07/`: `kcap_readout.py`, `kcap_verdict.py`, `kcap_timesplit.py`,
`kcap_tlbcheck.py`, `ibs_parse2.py`, and the run lists `specs/kcapw-smoke.spec` and `specs/kcapw.spec`.

## References

- [Ref 1] Scout map of the stored counter and sample data: `exec/results/intel-amd-followup-20261203/stored/scout-perf_data.md`
  (table of the D1 lists in section 2, C1 values in section 4, open points in its last section). D1 run records:
  `exec/results/amd-fix-20261128/andoria-07/l2/G__M__p6900.txt` and `G__M__p6901.txt`. C1 summary:
  `exec/results/amd-mech-20261130/andoria-b1a3/c1-summary.txt`.
- [Ref 2] D1 read-out by K row: `exec/results/amd-mech-20261130/d1-mem-leads.txt`.
- [Ref 3] `exec/amd-fix-20261128/README.md`, row 2026-11-29 01:56 (step S3b, cell G on andoria-07: both arrays at
  512 against both at 2,304, +4.69 us).
- [Ref 4] Request lists of the stored runs `exec/results/amd-fix-20261128/andoria-07/l2/G__*.json` (round times), and
  the chain log beside them (run time).
- [Ref 5] `exec/amd-fix-20261128/l2-run.sh`, `l2-chain.sh`, `queue-extra.sh`, `l2-load.py` (the sources of the copies).
- [Ref 6] Trial of the main session on andoria-07, 2026-12-03: `exec/intel-amd-followup-20261203/hello/ibs-kv.sh`
  and `hello/ibs_parse.py`; trial files in `/var/tmp/jhan/intel-amd-followup-20261203/ibs-trial/` on the machine.
- [Ref 8] Preflight outputs on andoria-07, 2026-12-04: `exec/results/intel-amd-followup-20261203/andoria-07/tron-cap/preflight-6events.txt`
  (00:52 UTC, 6 events per group), `preflight.txt` (00:53 UTC, 5 events per group), `preflight-final.txt` (00:58 UTC,
  the groups as run, last line PREFLIGHT-OK).
- [Ref 7] rinzler of build E: `/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/swdbuild.e-311138e0/opt/positron/bin/rinzler`
  (155,525,128 bytes, sha256 prefix `fbd8a277d9bb7059`); class list: `python3 a07/kcap_readout.py --binary <that file> --classes`.
- [Ref 9] Read-out and verdict list of the capture: `exec/results/intel-amd-followup-20261203/andoria-07/tron-cap/readout.txt`
  (tables 0 to 5), `readout.json` (the same numbers per run) and `verdict.txt` (every prediction and the TLB rule).
- [Ref 10] State of the machine: `state-before.txt`, `state-after.txt`, `hugepages-before.txt`, `hugepages-after.txt`
  and `restore.txt` in the same folder.
- [Ref 11] Checks after the runs, in the same folder: `timesplit.txt` (tool `a07/kcap_timesplit.py`) and
  `tlbcheck.txt` (tool `a07/kcap_tlbcheck.py`; part 1: samples against the exact counters, part 2: all loads and
  stores of the kernel function, part 2b: share of the refill time, part 3: instructions with the most TLB miss
  samples, part 4: fill stores by stack page).
- [Ref 12] kvhello numbers: record of the main session, `exec/intel-amd-followup-20261203/README.md`, rows
  2026-12-04 00:24 to 00:45, as quoted in the start word of the main session.
