# intel-capture.md: the K-row capture on the Intel CPU (delphi-3b35)

Record of the fork session "intel-queue". It prepared the Intel side of the perf capture at the desk, and it will
run it after the queue `fq` has ended. The record of the whole follow-up is `README.md` in this folder. The record
of the queue `fq` is `intel-queue.md`. The AMD side of the capture has its own record, `amd-capture.md`.

## jhan's prompt item that this capture serves, word for word

> If not done yet, we need to run perf and target the code reading the K row. We expect to see AMD perf capture has
> big clock cycle wait and, if cpu has such counter register, L1 and L2 cache misses or even TLB miss. And do the
> same capture on Intel, and we do not see it. This test will confirm our theory, and it will also tell us the delay
> was on L1/L2 or page-map (TLB miss). Since our experimental code proved that, moving the data by 4KB mitigated the
> problem, I lean to TLB miss is the primary culprit.

The question that the main session gave to this capture: at the slow and at the fast array offset, do the K-row
reads of the Intel CPU differ in cache misses, in TLB misses (first level, second level, page walks) or in wait
time?

## Short version

The Intel capture is prepared at the desk, and no command went to delphi-3b35 (the Intel test machine) for it yet.
Part A runs the probe build of tron (the inference program under test) twice at the slow and twice at the fast
array offset, with CPU counters and load samples at the instructions that read the stored key rows (K rows), and
part B does the same on the small test program kvhello. The rule that decides between "no difference", "differs"
and "not decided" is fixed in section 4, before the first run.

## Words used here

<details>
<summary>Words used here (click to open)</summary>

- **tron**: the inference program under test. **rinzler**: its production server. **Engine**: one rinzler process
  with its own FPGA cards. **Build**: a compiled tron program.
- **Build E**: the probe build of tron (local commit `311138e0c6`, never merged). The two work arrays of the
  attention kernel start at offsets that the engine reads from its environment (`TRON_PROBE_S_OFFSET`,
  `TRON_PROBE_Q_OFFSET`). Staged as `swdbuild.e-311138e0`, sha256 of rinzler `fbd8a277d9bb7059`.
- **AMX**: an instruction set of the Intel CPU. **AMX off**: the engine runs with `TRON_AMX_DISABLE=1`, so both
  CPUs run the same loop code.
- **Attention kernel**: the compiled function that computes the attention of one block of 64 tokens on the CPU.
- **K row**: the stored key vector of one token (256 bytes = 4 cache lines of 64 bytes). **K-row read**: the 4
  loads that read one K row once. The kernel reads every K row 16 times, once per query head. So 1 key token is
  16 K-row reads.
- **s_pages**: the score array of the kernel, 4,096 bytes on the stack of the worker thread. **dot_q**: the copy
  of the 16 query vectors, 4,096 bytes on the same stack. **Offset**: the start address of an array modulo 4,096.
- **Slow side, fast side**: offsets 512/512 (both arrays at offset 512) and 2,304/2,304. The names come from the
  AMD CPU, which loses about 2 % of the layer time at the slow side [Ref 3].
- **Cell H**: Muse Glimmer 30B on 4 FPGA cards, 1 engine (`--instance 1,2`), 4 users, prompt 1024, 1,536
  generated tokens. **Round**: all 4 users send one request at the same time. **Decode rate**: generated tokens
  per second per user.
- **L1, L2, L3**: the first-level, second-level and third-level data cache. **Fill buffer (LFB)**: the buffer
  that holds a cache line on its way into L1.
- **TLB**: the table of the CPU that translates virtual addresses into physical ones. **DTLB**: its first level
  for data. **STLB**: its second level. **Page walk**: the search in the page tables after a miss of both levels.
- **perf**: the Linux tool that reads the counters of the CPU. **Counter group**: the events that perf counts in
  one window.
- **PEBS**: precise event-based sampling of Intel CPUs. For a sampled load the CPU stores the address of the
  instruction, the address of the data, the source of the data (cache level, TLB result) and latencies.
- **Cache latency, instruction latency**: two wait times of a sampled load in clock cycles. The cache latency
  runs from the cache access to the arrival of the data. The instruction latency runs from the dispatch of the
  load to its completion.
- **fp512**: the work counter of this capture, the Intel event `FP_ARITH_INST_RETIRED.512B_PACKED_SINGLE`
  (retired 512-bit packed single-precision arithmetic instructions).
- **Window**: 12 s inside the generation phase of one round. **kmem**: the list of load samples with latency.
  **kld**: the list of precise samples of three load events, each with a fixed count between two samples.
- **Hook**: an environment variable of the run script that starts a measurement tool for a window of the load.
- **Smoke run**: one run before the real runs. It only tests that every tool works. It is not part of the result.
- **Preflight**: a test of the perf forms on a small process of our own, before the first engine starts.
- **Desk test**: a test on the agent machine with stand-in data. It uses no test machine.
- **kvhello**: the small test program of the folder `hello/` that imitates the attention kernel. **Level 1**:
  16 results per K row, so every K row is read 16 times. **Level 2**: level 1 with bf16 dot products against the
  query copies. **Visit**: the work on one block of 64 K rows (1,024 K-row reads).
- **Yardstick**: the size that a difference must reach before the rule calls it a difference. **Counting
  error**: the statistical error of a number that rests on samples (est., 1 standard deviation).
- **Main measure**: one of the measures that decide the verdict line of a read-out.

</details>

## 1. What exists, and what the capture adds

- No counter data and no sample data of the Intel machine exists. Counter access was closed there
  (`kernel.perf_event_paranoid` was 4 at 22:32 UTC on 2026-12-03) [Ref 1].
- The decode rate does not depend on the offset on the Intel CPU. 8 stored runs of build E in cell H with AMX off
  gave 75.50 tokens per second (mean of 4 runs at 512/512) against 75.48 (mean of 4 runs at 2,304/2,304), a
  difference of +0.02 %. The 8 runs span 75.26 to 75.83 [Ref 2].
- On the AMD CPU the stored samples show more L1 misses of the K-row reads at the slow offset: 8.87 % and 8.09 %
  at offset 512 against 4.25 % and 4.38 % at offset 3,968, on two machines. 99.96 to 99.98 % of these reads hit
  the first-level data TLB at both offsets [Ref 4].
- kvhello on the Intel CPU showed no slow setting. With 48 threads on 1 GiB pages the 64 settings of level 1 span
  3,899.0 to 3,936.7 ns per visit (median 3,915.5 ns). Level 2 spans 5,646.0 to 5,677.5 ns (median 5,651.7 ns)
  [Ref 5].
- The capture adds, for the Intel CPU: counts of cache misses, TLB misses, page walks, blocked loads and stall
  cycles on the same work at both offsets, and load samples at the 4 instructions that read the K rows.

## 2. Design

### 2.1 Part A: build, cell, sides, order

- Build E, cell H, AMX off, on delphi-3b35. One engine on `--instance 1,2` with 16 huge pages of 1 GiB.
- Slow side: `TRON_PROBE_S_OFFSET=512 TRON_PROBE_Q_OFFSET=512`. Fast side: `2304` for both.
- Order: slow, fast, fast, slow (runs `H__E__p95001` to `H__E__p95004`). One smoke run before them
  (`H__E__p95000`, fast side). Each run has 4 rounds and starts a fresh engine.
- Why build E, and not the probe build Y of the queue `fq`:
  - Its environment sets both offsets exactly to 512/512 and 2,304/2,304.
  - It is the build, with the same environment, of the AMD capture [Ref 6]. So both CPUs run the same program.
  - The addresses of its K-row instructions are known and checked on the agent machine (section 2.5).
  - 9 stored Intel runs of it exist in cell H, so the round times are known [Ref 2].

### 2.2 One measurement window per round

| Round | Hook | Start after the load start | Length | What it measures |
|---|---|---|---|---|
| 1 | `KSTAT1` | 10.0 s | 12 s | counter group g1 (cache) |
| 2 | `KSTAT2` | 35.0 s | 12 s | counter group g2 (TLB) |
| 3 | `KSTAT3` | 60.0 s | 12 s | counter group g3 (blocked loads, stalls) |
| 4 | `KSMP` | 85.0 s | 12 s | load samples with latency (kmem), precise samples (kld), counter group g4 |

- The start times are estimates from the 9 stored runs [Ref 2]. The first token arrives 4.33 to 4.41 s after the
  request. A request generates at 75.3 to 75.8 tokens per second. So a round lasts about 24.7 s (est.).
- The stored load times are 26 to 27 s for one round (resolution 1 s). So est. 1.3 to 2.3 s pass outside the
  round. The stored runs hold no clock time per request, so the share before the first request is not known.
- With 0.5 to 2.3 s before the first request and 24.7 to 25.0 s from round to round, every window keeps est.
  2.3 s or more to both ends of its generation phase.
- The run script records the clock time of the load start and of every request. So the read-out measures the
  real distance of every window to both ends of its round.
- The counter windows come first. A counter adds no time to a round. The sampling is in the last round, so it
  cannot shift another window.
- Every counter group also holds cycles, instructions and fp512. So every event is divided by the work of its
  own window.

### 2.3 The events

All codes were compared by script with the Intel event list for this CPU (Xeon 6962P: family 6, model 0xAD).
0 of 20 raw codes differ [Ref 7]. The file `icap/events-gnr.txt` is the one place that holds them.

| Group | Name here | Intel name | Code | Counts |
|---|---|---|---|---|
| all | cycles, instructions | `CPU_CLK_UNHALTED.THREAD`, `INST_RETIRED.ANY` | perf names, user mode | clock cycles, instructions |
| all | fp512 | `FP_ARITH_INST_RETIRED.512B_PACKED_SINGLE` | 0xc7 / 0x80 | the work counter |
| g1 | l1_hit, l1_miss, l2_miss | `MEM_LOAD_RETIRED.L1_HIT`, `.L1_MISS`, `.L2_MISS` | 0xd1 / 0x01, 0x08, 0x10 | retired loads by cache result |
| g1 | fb_hit | `MEM_LOAD_RETIRED.FB_HIT` | 0xd1 / 0x40 | loads that missed L1 and found their line in a fill buffer |
| g1 | bound_on_loads | `EXE_ACTIVITY.BOUND_ON_LOADS` | 0xa6 / 0x21, cmask 5 | cycles in which execution stood still on a load |
| g2 | l3_miss | `MEM_LOAD_RETIRED.L3_MISS` | 0xd1 / 0x20 | retired loads that missed L3 |
| g2 | stlb_hit | `DTLB_LOAD_MISSES.STLB_HIT` | 0x12 / 0x20 | loads that missed the DTLB and hit the STLB |
| g2 | walk_done | `DTLB_LOAD_MISSES.WALK_COMPLETED` | 0x12 / 0x0e | completed page walks for loads |
| g2 | walk_active | `DTLB_LOAD_MISSES.WALK_ACTIVE` | 0x12 / 0x10, cmask 1 | cycles with a page walk for a load in work |
| g2 | stalls_total | `CYCLE_ACTIVITY.STALLS_TOTAL` | 0xa3 / 0x04, cmask 4 | cycles in which execution stood still |
| g3 | addr_alias | `LD_BLOCKS.ADDRESS_ALIAS` | 0x03 / 0x04 | loads blocked by a store with the same low 12 address bits |
| g3 | store_fwd_blk | `LD_BLOCKS.STORE_FORWARD` | 0x03 / 0x82 | loads blocked by a store that could not be forwarded |
| g3 | stalls_l1d_miss | `MEMORY_ACTIVITY.STALLS_L1D_MISS` | 0x47 / 0x03, cmask 3 | stall cycles with an L1 miss outstanding |
| g3 | fb_full | `L1D_PEND_MISS.FB_FULL` | 0x48 / 0x02 | cycles in which a request waited for a free fill buffer |
| g3 | cycles_mem_any | `CYCLE_ACTIVITY.CYCLES_MEM_ANY` | 0xa3 / 0x10, cmask 16 | cycles with a load outstanding |
| g4 | all_loads | `MEM_INST_RETIRED.ALL_LOADS` | 0xd0 / 0x81 | all retired loads (it scales the sample lists) |
| sample | memld | `MEM_TRANS_RETIRED.LOAD_LATENCY` | perf event `mem-loads`, threshold 3 cycles | loads with data address, cache level, TLB result, latencies |
| sample | all_loads | `MEM_INST_RETIRED.ALL_LOADS` | 0xd0 / 0x81 | one sample per 1,000,003 loads |
| sample | l1_miss | `MEM_LOAD_RETIRED.L1_MISS` | 0xd1 / 0x08 | one sample per 100,003 loads that missed L1 |
| sample | stlb_hit_loads | `MEM_INST_RETIRED.STLB_HIT_LOADS` | 0xd0 / 0x09 | one sample per 2,003 loads that missed the DTLB and hit the STLB |

- Every event counts user mode only.
- The codes that the main session named are in the list: event 0xd1 with the unit masks 0x01, 0x08, 0x10 and
  0x20, and event 0x12 with 0x20 and 0x0e. The CPU has the fill-buffer event (0xd1 / 0x40).
- A load sample of an Intel CPU carries one TLB result only: whether the STLB was missed. The share of K-row
  loads that missed the DTLB comes from the precise event stlb_hit_loads.

### 2.4 The perf commands of the hooks

The hooks are additions to a copy of the run script of the queue `fq`. The old hooks are unchanged [Ref 8].

```bash
# counters (KSTAT1, KSTAT2, KSTAT3, and group g4 in the sample window); <tids> = the 55 worker threads of the engine
taskset -c 72-74 perf stat -x, -e <events of the group> -t <tids> -o <results>/l2/logs/<run>.1-2.kstat1 -- sleep 12
# load samples with latency (list kmem)
taskset -c 72-74 perf record -q -N -e cpu/mem-loads,ldlat=3,name=memld/upp -F 1000 -d -W --sample-cpu -t <tids> \
    -o /var/tmp/jhan/intel-amd-followup-20261203/tron-cap/<run>.1-2.kmem.data -- sleep 12
# precise samples of three load events (list kld)
taskset -c 72-74 perf record -q -N -m 64 -e <all_loads, l1_miss, stlb_hit_loads, each with its period> -d -W \
    --sample-cpu -t <tids> -o <same folder>/<run>.1-2.kld.data -- sleep 12
# after the engine stopped: one text line per sample
taskset -c 72-74,216-218 perf script -i <capture file> \
    -F comm,tid,cpu,period,event,ip,dso,dsoff,addr,weight,ins_lat,data_src | gzip -1
```

- perf runs on the 3 CPUs of the load client. No engine thread runs there.
- The capture files stay on the local disk. The dump runs after the engine stopped.
- A capture file is removed when its list holds 1,000 samples or more that the parser understands, and the copy
  on the filer equals the local list. Otherwise the file stays, and the run fails with a `RUN-ABORTED` line.
- A run also fails when a counter file does not hold one count per event.
- If the first field list gives fewer than 1,000 lines, the script dumps again without `ins_lat`.
- Every tool of the sample window prints its own end time. The read-out takes the end of the window from the
  counter tool. Reason: the AMD session found that perf record ends about 5 s after its last sample, because it
  still writes its file [Ref 6].

### 2.5 The instructions that the read-out looks at

Verified in the rinzler program of build E with `objdump` on the agent machine [Ref 9]. The kernel function
starts at 0x193f190 and has 13,649 bytes. File offset = address - 0x1000. These are the addresses that the AMD
read-out uses [Ref 6].

| Class | What | Instructions | Addresses |
|---|---|---|---|
| k | reads of the K row, one per cache line of the row | 4 | 0x1940d0c, 0x1940d1f, 0x1940d27, 0x1940d2f |
| q | reads of `dot_q` in the same loop | 4 | 0x1940cf0, 0x1940cf8, 0x1940d00, 0x1940d13 |
| v | reads of V rows (the stored value vectors) in the softmax part | 16 | found by the read-out |
| sl | reads of `s_pages` in the softmax part | 16 | found by the read-out |

The read-out also finds three classes of stores: s (1 instruction, the store of a score into `s_pages`), ss (12
stores into `s_pages` in the softmax part) and fill (64 instructions). A load sample cannot lie on them.

### 2.6 Read-out of part A (`icap/icap_readout.py`)

- Table 0, checks of every run: the engine ran build E (sha256) with the offsets of the side and with AMX off.
  Every window lies inside the generation phase of one round. Every counter ran 99.9 % of its window or more.
  The lists parse. The list kmem holds 10,000 K-row loads or more. Each precise event has one count between two
  samples. The decode rate per round is printed.
- Table 1, the scale of the sample window: K-row reads = counted loads x share of the all-loads samples on the 4
  K-row instructions / 4. Work per K-row read = fp512 of the window / K-row reads. One factor is made from all
  runs together. A run more than 3 % away from it is a problem. So is a difference above 2 % between the sides.
- Table 2, counters: events per 1,000 K-row reads = 1,000 x count / fp512 of the same window x the factor.
  Multiply by 16 for events per 1,000 key tokens. So both offsets compare on the same work.
- Table 3, load samples with latency, per class: where the data came from (L1, fill buffer, L2, L3, memory), the
  share that missed the STLB, the share that an earlier store blocked, the mean cache latency, the mean
  instruction latency, and the share with 30 cycles or more.
- Table 4: the K-row loads by the place of the K row inside its 4 KiB page (0 to 15) and by cache line (0 to 3),
  with the L1 misses and the DTLB misses per 1,000 K-row loads of the place.
- Table 5: the precise events per 1,000 loads of every class.
- Table 6: every measure by the rule of section 4, then the verdict line and `PROBLEMS: none` or the problems.
- Fallback, fixed now: if the smoke run shows that fp512 is not usable (no count, or the checks of table 1
  fail), the read-out runs with `--work tokens`. The work of a window is then the number of generated tokens
  inside it (est. from the request list). The choice is made on the smoke run alone, before the 4 capture runs.
- If perf prints no instruction latency, that measure leaves the main measures, and the read-out says so.

### 2.7 Part B: kvhello on the Intel CPU

- Program: the kvhello build of the first Intel ladder (sha256 `5bf0fd1d0a6611bd`), 48 threads on our CPUs
  96-143, 1 GiB pages through `/dev/hugepages/jhan-kvhello`, as `hello/chain-3b35-h1.sh` ran it [Ref 5].
- Counters: level 1 at the offsets 512, 2,304, 2,816 and 3,904, and level 2 at 512, 2,304 and 3,776. These are
  the settings of the AMD counter chain. Each setting runs with each of the groups g1, g2, g3, in 2 passes (the
  second pass in the opposite order). That gives 6 runs per setting and 42 runs in all.
- Samples: level 1 at 512 and 2,304, order slow, fast, fast, slow. Each capture runs the program twice: once for
  the list of load samples with latency, once for the precise samples. That gives 8 runs.
- perf starts the program, so the counts cover the set-up of the memory too. The set-up is the same work at
  every offset. The read-out divides by the K-row reads that the program reports (visits x 1,024).
- Read-outs: `hello/perf_kv_intel_report.py` (counters and visit time, every offset against 2,304) and
  `hello/mem_kv_intel_report.py` (samples: K-row loads by cache level, STLB result, latency, row place).
- The AMD files `hello/perf-kv.sh`, `hello/ibs-kv.sh` and their read-outs are unchanged. The Intel forms have
  new names.

### 2.8 Sample counts, and the rule for the smoke run

- No measured load rate of the Intel CPU exists. est. 1e11 to 1e12 loads of the worker threads per 12 s window.
  With one sample per 1,000,003 loads that gives est. 120,000 to 1,200,000 all-loads samples per run. The list
  kmem takes at most 660,000 samples (55 threads x 1,000 per second x 12 s).
- Rule, fixed before the smoke run (`icap/icap-smoke-check.sh` prints the numbers):
  - If a window keeps less than 2 s to one end of its generation phase, the windows are shifted in the run list.
  - If a list would hold more than about 2,000,000 samples, its count between two samples is raised (kld) or
    `KMEM_HZ` is lowered (kmem).
  - If the list kmem holds fewer than 10,000 K-row loads, `KMEM_HZ` is raised.
  - The all-loads samples times their count must give 0.90 to 1.05 of the counted loads.
  - The work measure is chosen (section 2.6).
- A change is made in the shared folder and staged as a new script copy (`icap-02`). A second smoke run follows
  only if a window was shifted or a perf form was changed.

### 2.9 What the capture can show, and what it cannot

- The counters cover all user-mode code of the worker threads, not the K-row loop alone. Both sides run the same
  code, so a difference between the sides is still a difference on the same work. The samples give the split by
  instruction.
- The worker threads also wait in user mode. So cycles and instructions hold wait time. fp512 does not.
- The list kmem holds loads with a latency of 3 cycles or more. That is the smallest threshold of this form.
- The cycles of the sample window are not a main measure, because sampling costs time. The cycles come from the
  three counter windows.
- The units differ from the AMD read-out (events per million bf16 operations there). The Intel CPU has no event
  for bf16 operations. The ratios slow/fast compare between the CPUs. An exact conversion of the absolute values
  is not available.
- No event of the instruction TLB is in the list.
- The test is small: 2 runs per side on one machine. Its result is an observation. It is not a proof.

## 3. Predictions, fixed 2026-12-04 01:38 UTC, before the first run

1. **Rate.** The decode rate over all tokens in rounds 1 to 3 differs by less than 0.5 % between the sides
   (stored: +0.02 %, with a span of 0.75 % over 8 runs) [Ref 2].
2. **Cycles.** The cycles per 1,000 K-row reads differ by less than the yardstick of 1.17 %.
3. **Cache.** The share of K-row loads that missed L1 differs by less than 0.4 percentage points between the
   sides. The AMD CPU showed 3.7 to 4.6 percentage points [Ref 4].
4. **TLB.** No TLB measure differs between the sides: not the DTLB misses per 1,000 K-row reads, not the
   completed page walks, not the precise DTLB misses at the K-row loads. The size of these numbers is not
   predicted, because no stored Intel value exists.
5. **Wait.** The mean cache latency and the mean instruction latency of the K-row loads differ by less than 5 %.
6. **kvhello.** No offset differs from offset 2,304 in the visit time by 1.0 % or more, at level 1 and at
   level 2 (stored: all 64 settings within +0.54 % and -0.42 % of the median at level 1) [Ref 5].
7. **Verdict lines.** Part A ends with "NO difference ... in any of the 12 main measures". Part B ends with "NO
   difference" for every offset.

The predictions follow jhan's expectation ("And do the same capture on Intel, and we do not see it") and the
stored rate data. A failed prediction is reported as such.

## 4. The rule, fixed 2026-12-04 01:38 UTC, before the first run

### 4.1 Which runs count

A run of part A counts when all of these hold:

- Its record ends with `RUN-OK`, and the record proves build E by sha256.
- The engine environment holds the offsets of its side and `TRON_AMX_DISABLE=1`.
- Every window lies inside the generation phase of one round.
- Every counter ran 99.9 % of its window or more.
- Both lists parse, and perf record printed no message.
- The list kmem holds 10,000 K-row loads or more.
- The scale checks of table 1 pass.

If one run does not count, the read-out prints `NO VERDICT` and names the problem. A failed run is not replaced
by hand. The queue stops at the first failed run.

### 4.2 The words for one measure

- Yardstick = the larger of a relative part of the fast mean and the floor of the measure (table below).
- Error = the counting error of the difference of the two side means (est., 1 standard deviation). A counter has
  no such error.

| Word | Condition |
|---|---|
| no difference | the means differ by less than the yardstick, and 3 errors are not above the yardstick |
| not resolved | the means differ by less than 3 errors (the samples cannot show a difference of this size) |
| differs, slow higher or lower | the means differ by at least the yardstick and at least 3 errors, and the 2 slow runs do not overlap the 2 fast runs |
| not decided | the rest |

Two runs per side do not overlap by chance in 1 of 3 cases. So the rule asks for the size and for the
separation.

### 4.3 The 12 main measures of part A

| Measure | From | Relative part | Floor |
|---|---|---|---|
| cycles per 1,000 K-row reads, windows 1 to 3 together | counters | 1.17 % | none |
| loads that missed L1, per 1,000 K-row reads | counter g1 | 10 % | 1.0 |
| loads that missed L2, per 1,000 K-row reads | counter g1 | 10 % | 0.25 |
| loads that missed L3, per 1,000 K-row reads | counter g2 | 10 % | 0.05 |
| loads that missed the DTLB and hit the STLB, per 1,000 K-row reads | counter g2 | 10 % | 1.0 |
| completed page walks for loads, per 1,000 K-row reads | counter g2 | 10 % | 0.1 |
| K-row loads whose data did not come from L1, percent | list kmem | 10 % | 0.4 percentage points |
| K-row loads whose data came from L2, L3 or memory, percent | list kmem | 10 % | 0.4 percentage points |
| mean cache latency of a K-row load | list kmem | 5 % | 0.25 cycles |
| mean instruction latency of a K-row load | list kmem | 5 % | 0.25 cycles |
| K-row loads that missed L1, per 1,000 K-row loads | list kld | 10 % | 4 |
| K-row loads that missed the DTLB and hit the STLB, per 1,000 K-row loads | list kld | 10 % | 0.25 |

- 1.17 % is the layer-time yardstick of the Intel queues [Ref 10].
- The floors of the counted events are sized so that a difference below the floor can cost at most about 15
  clock cycles per 1,000 K-row reads (est. from the cost of one event: L1 miss about 12 cycles, L2 miss about
  60, L3 miss about 300, DTLB miss about 8, page walk up to about 100).
- 0.4 percentage points is one tenth of the difference that the AMD CPU showed [Ref 4].
- Shown, but not a main measure: fill-buffer hits, the stall-cycle events (yardstick 1.17 % of the cycles), the
  two blocked-load events, instructions, the STLB misses and the blocked share of the K-row samples, and the
  cycles of the sample window.

### 4.4 The verdict line of part A

| Line | Condition |
|---|---|
| `NO VERDICT` | a check of section 4.1 reports a problem |
| `Insufficient data for: ...` | a main measure has fewer than 2 runs on one side |
| `The Intel CPU SHOWS a difference, higher at the slow offset, in: ...` | one main measure or more is "differs, slow higher" |
| `The Intel CPU shows NO difference ... in any of the 12 main measures` | every main measure is "no difference" |
| `NOT DECIDED: ...` | the rest, with the measures and their words |

For jhan's TLB question the report names the three TLB measures (DTLB misses, page walks, precise DTLB misses
at the K-row loads) with their numbers at both offsets, whatever the verdict line says.

### 4.5 Part B

- Counters: every offset is compared with offset 2,304. Visit time and cycles have a yardstick of 1.0 % (the
  limit of the kvhello rule of `README.md`). The stall-cycle events have 1.0 % of the cycles. The counted events
  have 10 % and the floors of section 4.3. Main measures: visit time, cycles, L1 misses, L2 misses, L3 misses,
  DTLB misses, page walks. One verdict line per offset and level.
- Samples: the 6 sample measures of section 4.3, slow (512) against fast (2,304), with the same yardsticks.

## 5. Machine rules for the run

- No command goes to delphi-3b35 before the end marker `queue-fq.done` exists. All three control scripts check it.
- `kernel.perf_event_paranoid` is read first. Above 1, no perf command runs. The preflight prints the command for
  jhan: `sudo sysctl -w kernel.perf_event_paranoid=1`. After the capture jhan sets it back with
  `sudo sysctl -w kernel.perf_event_paranoid=4`. No script of this capture changes a kernel setting.
- `SYSTEM_CONFIG` stays "--instance 1,2". The engine uses our 4 FPGA cards and our CPUs. The other half of the
  machine belongs to other users.
- The load is measured before the smoke run (10 s sample), and every run records a load snapshot before and after.
- No command goes to the machine while a chain runs. Progress is read from the shared results folder.
- The start command has no `taskset` and no extra environment. Times come from `date -u`.
- perf, the load client and the main thread of kvhello stay on CPUs 72-74. The dump after a run uses CPUs 72-74
  and 216-218.
- Time limit: both chains together under about 25 minutes. A refused run is tried 3 times, and the queue stops
  at the first failed run.
- Cleanup after the chains: `icap-cleanup.sh` removes huge page files of our account alone, and only when no
  process of ours runs and no file is mapped.
- Left on the machine: the tree of build E (`/var/tmp/jhan/l2-arm-E/tron-swdbuild.e-311138e0`), the local script
  copies, and the small files of the preflight. Deleting them needs jhan's word.

## 6. Start commands

```bash
X=/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203
RD=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35
D=/var/tmp/jhan/intel-amd-followup-20261203
SNAP=/home/jhan/workspace/intel-AMX/exec/3b35-inspect-20261112/load-snapshot.sh

# 0. desk: the queue fq has ended; its final read-out comes first
ls -la $RD/queue-fq.done && python3 -B $X/fq-readout.py --json $RD/fq-readout.json > $RD/fq-readout.txt
# 1. stage the scripts (no measurement); the last line must be STAGE-OK icap-01
ssh delphi-3b35 "bash $X/icap/icap-stage.sh icap-01" | tee $RD/icap-stage-icap-01.txt
# 2. preflight: reads kernel.perf_event_paranoid, then one short trial of every perf form (no engine)
#    the last line must be PREFLIGHT-OK; exit code 4 = counter access is closed
ssh delphi-3b35 "bash $D/icap-01/icap-preflight.sh icap-01" | tee $RD/icap-preflight.txt
# 3. load before (10 s sample)
ssh delphi-3b35 "SYSTEM_CONFIG='--instance 1,2' bash $SNAP" > $RD/load-snapshot-before-icap.txt
# 4. smoke run (detached); wait for the marker $RD/icap-seq-smoke.done
ssh delphi-3b35 "bash $D/icap-01/icap-start.sh icap-01 smoke" | tee $RD/icap-start-smoke.txt
# 5. desk: check of the smoke run, and the rule of section 2.8
bash $X/icap/icap-smoke-check.sh | tee $RD/tron-cap/icap-smoke-check.txt
# 6. part A, then part B (one detached sequencer); wait for the marker $RD/icap-seq-all.done
ssh delphi-3b35 "bash $D/icap-01/icap-start.sh icap-01 all" | tee $RD/icap-start-all.txt
# 7. cleanup, state after, load after
ssh delphi-3b35 "bash $D/icap-01/icap-cleanup.sh" | tee $RD/icap-cleanup.txt
ssh delphi-3b35 "SYSTEM_CONFIG='--instance 1,2' bash $SNAP" > $RD/load-snapshot-after-icap.txt
# 8. desk: all read-outs (text and JSON beside the results)
bash $X/icap/icap-readout-all.sh | tee $RD/icap-readout-all.txt
```

- End markers: `tron-cap/queue-icapsmoke.done`, `tron-cap/queue-icap.done` (text "done"),
  `hello-cap/chain-cap.done`, and `icap-seq-smoke.done`, `icap-seq-all.done` of the sequencer. Log: `icap-seq.log`.
- Parts alone: `icap-start.sh icap-01 A` and `icap-start.sh icap-01 B`.
- Part B runs also when part A failed. The two parts are independent.
- The 4 capture runs start only when the smoke run is `RUN-OK`, its check ends with `PROBLEMS: none`, and the
  rule of section 2.8 is applied.
- Emergency stop, in this order: the sequencer (`pkill -u jhan -f '[i]cap-seq.sh'`), the queue
  (`kill $(cat $D/queue.pid)`), the chain and the run (`pkill -u jhan -f '[l]2-chain.sh'`, then `'[l]2-run.sh'`,
  then `'[l]2-load.py'`), the kvhello chain (`pkill -u jhan -f '[c]hain-3b35-cap.sh'`, then
  `'[p]erf-kv-intel.sh|[m]em-kv-intel.sh'`), perf (`pkill -u jhan -x perf`), kvhello (`pkill -u jhan -x kvhello`),
  the engine (`ROOT=/var/tmp/jhan/l2-arm-E VERSION=swdbuild.e-311138e0 bash $D/icap-01/l2-stop.sh`), then step 7.

## 7. Runs and estimated time

| Step | Runs | est. time |
|---|---|---|
| stage and preflight | no engine, 8 short kvhello runs with 4 threads (est. 15 to 25 s in all) | 1 min |
| smoke run `H__E__p95000` | 1 run, fast side, all four windows | 2.4 to 2.6 min |
| part A, `H__E__p95001` to `H__E__p95004` | 4 runs | 9.4 to 10.4 min |
| part B, kvhello | 42 counter runs and 8 sample runs | 6 to 7 min |

- Both chains together: est. 16 to 17 minutes. With the stage, the preflight, the smoke run and its check: est.
  20 to 22 minutes.
- Basis of part A: a run of cell H with 1 round took 56 s in the queue `fq` [Ref 11]. 3 more rounds add about
  75 s. The dump step is est. 10 to 25 s (the AMD smoke run needed 10 s [Ref 6]).
- Basis of part B: 1,024,000 visits per thread and run at 3,915.5 ns (level 1) and 5,651.7 ns (level 2) [Ref 5],
  plus est. 1 to 2 s of set-up per run and est. 8 s per dump.
- est. 0.3 to 0.5 GB of lists and program outputs on the filer.

## 8. Files

Folder `icap/` (part A; copies come from `i3b35/`, the script folder of the queue `fq` [Ref 8]):

| File | State |
|---|---|
| `l2-run.sh` | copy with the 4 new hooks, the clock time of the load start, the dump step and the two fail rules |
| `l2-chain.sh`, `l2-prepare-arms.sh`, `l2-start.sh`, `l2-stop.sh`, `load-snapshot.py`, `filepages.py`, `settings-delphi-3b35.sh` | copies; new results folder `tron-cap` |
| `queue-extra.sh` | copy; a refused run is tried 3 times; the queue stops at the first failed chain |
| `l2-load.py` | the copy of the AMD capture: every request row also holds 3 clock times |
| `events-gnr.txt`, `icap-events.sh` | new: the event list and the bash functions that read it |
| `check_events.py` | new: compares the event list with the Intel list |
| `specs/icap-smoke.spec`, `specs/icap.spec` | new: the run lists (1 run and 4 runs) |
| `icap-stage.sh`, `icap-preflight.sh`, `icap-start.sh`, `icap-seq.sh`, `icap-cleanup.sh` | new: the control scripts of section 6 (they run on delphi-3b35) |
| `pebs_parse.py` | new: the text of `perf script` to one record per sample |
| `icap_readout.py` | new: the read-out of section 2.6, text and JSON |
| `icap-smoke-check.sh`, `icap-readout-all.sh` | new: desk wrappers of steps 5 and 8 |

Folder `hello/` (part B; only new names, the AMD files are unchanged): `chain-3b35-cap.sh`, `perf-kv-intel.sh`,
`mem-kv-intel.sh`, `perf_kv_intel_report.py`, `mem_kv_intel_report.py`.

Results: `exec/results/intel-amd-followup-20261203/delphi-3b35/tron-cap/` (part A) and `.../hello-cap/` (part B).

## 9. Not verified without the test machine

perf is not installed on the agent machine. So these points are open until the preflight and the smoke run:

1. The value of `kernel.perf_event_paranoid` (4 at 22:32 UTC on 2026-12-03 [Ref 1]), and whether the perf of
   the machine runs on its kernel.
2. Whether perf takes the event forms as written: `cpu/mem-loads,ldlat=3,name=memld/upp`, and a `period=` term
   per event in one perf record. The preflight tries 5 other forms of the first event when it fails.
3. The exact text of `perf script` for Intel samples: the form of the event name, the column `ins_lat`, the
   texts for the cache level and the TLB. The parser read a stored list of the AMD machine (1,053,956 lines, 0
   not understood) [Ref 4], but that list has no period, no event name and no `ins_lat`.
4. Whether the precise event stlb_hit_loads gives a data address. The kernel of the machine may not know this
   new event as a load event.
5. Whether perf prints the fixed count as the period of a precise sample. The read-out needs one period per
   event, and it checks the all-loads samples against the counted loads.
6. Whether every counter group counts 100 % of its window. A group holds up to 8 events, and 4 of them are bound
   to the counters 0 to 3. The watchdog of the kernel may hold one counter. On the AMD machine a group of 5
   events did not count all the time [Ref 6]. The preflight shows it, and a group can be split in the run list.
7. Whether fp512 counts the bf16 instruction of the K-row loop (`vdpbf16ps`), and whether fp512 per K-row read
   is the same in every run. The fallback is the token measure of section 2.6.
8. The load rate of the worker threads, and so the sample counts at the chosen periods.
9. Whether the four windows lie inside their rounds. The round times are estimates from runs with 1 round.
10. Whether the tree of build E is still on the local disk. The prepare step of the queue copies it when it is
    missing (109 MB, est. 10 s).
11. The run-to-run spread of every measure. The capture has 2 runs per side and no second pair.

## 10. Desk tests done (agent machine, no test machine)

- Syntax: every shell script passes `bash -n`. Every Python file parses with the grammar of Python 3.8.
- Event list against the Intel list: 0 of 20 raw codes differ [Ref 7].
- Instruction classes of build E: found by the read-out (k 4, q 4, v 16, sl 16 instructions) [Ref 9].
- Read-out of part A on stand-in data with known values, 4 cases: no effect ("NO difference ... 12 main
  measures"), an effect at the slow side ("SHOWS a difference"), a broken run ("NO VERDICT"), and lists without
  instruction latency ("NO difference ... 11 main measures"). Both work measures give the same verdicts.
- Read-outs of part B on real program outputs of kvhello (tiny settings on the agent machine) with stand-in
  counter files and sample lists: the cases without and with an effect give the expected lines.
- The hook code of `l2-run.sh` itself, with a stand-in program in the place of perf, 8 cases: good run, perf
  record that ends 3 s late, no capture file, a counter without a count, a counter that ran 80 % of the time, a
  short list, no `ins_lat`, a message of perf record. All behave as designed, and the read-out reads the
  records that the real shell code writes.
- Parser on a real `perf script` list of the AMD machine: 1,053,956 lines, 0 not understood [Ref 4].

## 11. State rows (UTC)

| Time | State |
|---|---|
| 2026-12-04 00:11 | Intel event list for the CPU downloaded (2 files, checksums in `SOURCES.txt` of [Ref 7]). |
| 2026-12-04 01:10 | Scripts of both parts written. Read-outs tested on stand-in data. |
| 2026-12-04 01:27 | Hook code tested with a stand-in perf (8 cases). Window end taken from the counter tool. |
| 2026-12-04 01:35 | Fallback work measure added and tested. Event list compared with the Intel list by script. |
| 2026-12-04 01:38 | Design, predictions (section 3) and rule (section 4) fixed (time of the first write of this file). No command went to delphi-3b35 for the capture. Waiting for the end marker of the queue `fq`. |
| 2026-12-04 01:53 | Part B replaced by the chain `hello/chain-3b35-cap2.sh` on the word of the main session (section 12). |
| 2026-12-04 02:16 | Queue `fq` ended at 02:13:26. Read-only look at 02:16:22: `kernel.perf_event_paranoid` = 4. The capture did not start. |
| 2026-12-04 02:46 | The value was 4 again at 02:36:44 and 02:45:53. The capture has not run (section 13). Cleanup of the machine done at 02:45:54. |

## 12. Changes after 01:38 UTC, on the word of the main session, before the first run

The main session changed the order of the work and the settings of part B (messages of 01:45 and about 01:50 UTC).

- **Part B is replaced by the chain `hello/chain-3b35-cap2.sh`.** Reason: chain 4 on the AMD machine (01:37 to
  01:44 UTC) showed that level 4 of kvhello (tron's exact step after the row loop, binary `hello/kvhello.h4`)
  follows tron's offset curve. So the capture takes the settings that are slow and fast on the AMD CPU:
  - Part 1 of the chain: level 4, the array W (the array that the softmax step writes) at offset 64 against 1,088.
  - Part 2 of the chain: level 3 (binary of chain 3), W at 3,008 against 1,600. These are the settings of kvmini.
  - Both parts: S and Q at offset 2,304, 24 threads on CPUs 96-119, 1 GiB pages, far walk (`-x -d 211`), 716,800
    visits per thread and run (`REPS=700`).
  - Each part: 3 counter groups in 2 passes (12 runs), then load samples in the order slow, fast, fast, slow
    (8 runs). est. 3 to 4 minutes per part.
  - The old chain `hello/chain-3b35-cap.sh` (level 1 and level 2, 48 threads) is not run.
- **Rule for the new chain:** section 4.5, with the reference offsets 1,088 (level 4) and 1,600 (level 3).
- **Prediction for the new chain, fixed 2026-12-04 01:53 UTC:** no measure differs between the two W offsets on
  the Intel CPU, at level 4 and at level 3.
- **Scripts:** `perf-kv-intel.sh` and `mem-kv-intel.sh` take the new setting `SPRE` (text in front of every offset
  in option `-s`). `icap-stage.sh` copies the binary of chain 4 as `hello-cap/kvhello.h4`. `icap/h3b35.sh cap2`
  starts the chain. Desk test: the counter script and its read-out ran with the binary of chain 4 and a stand-in
  perf (12 runs, 8 of 8 counts each).
- **Order after the queue:** read-out of the queue, read-only facts, mirror of kvhello chain 4, kvmini and the
  scans of chain 3, then the capture (new chain first, then the tron capture of part A), then the cleanup.
- **Counter access:** the capture runs only when `kernel.perf_event_paranoid` is 1 or lower. No step works around
  a higher value.
- **Preflight:** trial T4 now starts kvhello with `taskset -c 72-74`, as the other trials do.
- **Read-outs of the new chain (desk):**
  `python3 -B hello/perf_kv_intel_report.py <results>/hello-cap c4 4 1088 --json ...` and `... c3 3 1600 ...`,
  `python3 -B hello/mem_kv_intel_report.py --slow <results>/hello-cap/mem-m4a-L4-o64,<results>/hello-cap/mem-m4b-L4-o64 --fast <results>/hello-cap/mem-m4a-L4-o1088,<results>/hello-cap/mem-m4b-L4-o1088 --json ...`,
  and the same with `m3a`, `m3b`, `L3`, `o3008`, `o1600`.

## 13. State on 2026-12-04 02:46 UTC: the capture has not run

- `kernel.perf_event_paranoid` was 4 at the three looks of 02:16:22, 02:36:44 and 02:45:53 UTC [Ref 12]. The
  capture needs 1 or lower.
- The capture waits for jhan's command `sudo sysctl -w kernel.perf_event_paranoid=1`. After the capture jhan sets
  the value back with `sudo sysctl -w kernel.perf_event_paranoid=4`.
- No perf command ran on delphi-3b35. The staging script `icap/icap-stage.sh` and the preflight did not run. The
  folders `hello-cap` and `tron-cap` do not exist under `/var/tmp/jhan/intel-amd-followup-20261203`.
- The timing runs without counters are done. Their results are in `intel-queue.md`, section "Results of the
  kvhello and kvmini runs after the queue" [Ref 13].

Two facts of these timing runs concern the prepared design:

- **Four worker CPUs are faster.** With all 48 worker CPUs busy, 44 of them ran at 2.70 GHz, and the CPUs 108,
  109, 126 and 127 ran at 3.99 to 4.40 GHz [Ref 13]. The chain `hello/chain-3b35-cap2.sh` uses the CPUs 96-119.
  So 2 of its 24 threads run on fast CPUs. The counters of that chain are sums over the 24 CPUs.
- **The effect did not show at the matched rate either.** kvmini4 with 8 and with 4 query rows reads the K rows on
  the Intel CPU at the rate of the AMD CPU, and every difference stayed inside ±0.5 % [Ref 13]. The chain
  `hello/chain-3b35-cap2.sh` uses kvhello with 16 query rows. It has no part with these builds.

## 14. Added 2026-12-04 20:43 UTC, before the first run: the capture under the copy load (script `hello/kvmini4-3b35-cap.sh`)

Written by the session muse-glimmer-e4, which runs the capture after jhan's word of 2026-12-04 20:28:48 UTC
("kernel.perf_event_paranoid = 1: this is set on delphi-3b35, please go ahead with your test").

### 14.1 Why this part is new

- After section 13 the lab copies of kvmini4 showed that the Intel CPU has a place effect of W, and that it shows
  only while other cores copy memory [Ref 14]. The chain `hello/chain-3b35-cap2.sh` and the tron capture of part A
  run without a copy load. So they capture a state without the effect.
- The stored run with the effect: program `kvmini4.load6`, 12 lab threads on CPUs 96-107, 72 stream threads in the
  copy mode `cploop` (load 64 bytes, ordinary store of 64 bytes) on the cores 108-143 with both hardware threads.
  With the source of the query rows (qsrc) at place 1,088, W at 2,560 against 1,088 gave +329.5 ns and +330.8 ns
  per visit (+1.82 %, standard error 0.05 to 0.06 %, 30 rounds each). The row loop carries it (+340.6 ns, the
  softmax step -11.1 ns). All 12 lab threads show it (+1.20 to +2.42 %). With qsrc at 2,816 the same W pair gave
  -47.3 ns (-0.26 %) [Ref 14].

### 14.2 Design

- **Program:** the stored build `hello/kvmini4.load6` (sha256 `65c1085115e2c52b`), unchanged.
- **One W place per process.** The stock run changes the W place every 1,024 visits (about 19 ms), so a counter
  cannot be split by place inside one process. Every measured process runs one place on both sides (W 2,560 against
  2,560, or W 1,088 against 1,088). The two places are compared between processes.
- **Timing runs without perf** check that method: per qsrc place the stock pair, then one place per process in
  the order slow, fast, fast, slow. Every run with perf also prints its visit time.
- **perf is attached to the 12 lab threads alone** (`-t`), as soon as each has pinned itself to its lab CPU, for
  3 s. Counters: `perf stat --per-thread` with the groups g1, g2, g3 of `icap/events-gnr.txt`, one line per lab
  thread. Samples: the two forms of part A (load samples with latency at 4,000 per second and thread; precise
  samples with one sample per 200,003 loads, per 20,011 L1 misses and per 2,003 DTLB misses).
- **Work measure:** the window can miss the first part of a run. So every count is divided by the work counter
  fp512 of the same thread and window. Two calibration runs (perf starts a process without stream threads and
  counts all its threads) give fp512 per visit. One visit holds 1,024 K-row reads.
- **A K-row load** is a load whose data address lies in the K half of a block of the K and V area of its thread
  (the program prints the address of that area per thread). The read-out also names the loads from the V rows,
  qsrc, Q, S, W and the rest.
- **Places:** qsrc at 1,088 (with the effect) and at 2,816 (without it), W at 2,560 (slow) and 1,088 (fast).
- **Run list of the part `all`:** 2 calibration runs, 10 timing runs, 24 counter runs (per qsrc place: 3 groups x
  2 passes x 2 W places, the second pass in the opposite order), 16 sample runs (per qsrc place: slow, fast,
  fast, slow, each with both sample forms). 52 runs, est. 5 minutes. A part `trial` with 5 runs comes first (6 runs
  since section 14.6).
- **Desk test (agent machine, stand-in for perf, 2 lab threads):** the trial part and the full run list ran; the
  lab threads were found 0.05 to 0.10 s after the program start.

### 14.3 Predictions, fixed 2026-12-04 20:43 UTC

1. **Stock pair.** qsrc at 1,088: +1.5 to +2.1 % of the visit time. qsrc at 2,816: -0.6 to +0.1 %.
2. **Between processes.** qsrc at 1,088: the slow processes are slower than the fast ones by +1.0 to +2.5 % of
   the visit time. qsrc at 2,816: the two differ by less than 0.6 %.
3. **TLB, both qsrc places.** No TLB measure differs. The K and V rows lie on 1 GiB pages.
4. **qsrc at 2,816.** No main measure differs.
5. **qsrc at 1,088, counters and samples.** No test predicts which event carries the +330 ns. My guess, as a
   hypothesis: more loads wait for their cache line at the slow place. That would show as more fill-buffer hits
   or more L1 misses per 1,000 K-row reads, as more stall cycles with an L1 miss outstanding, or as a longer
   latency of the K-row loads. Basis of the guess: a prefetch request 8 rows ahead removed more than 90 % of the
   effect in run 11 [Ref 14]. +330 ns per visit is about 0.9 clock cycles per K-row read at 2.70 GHz (est.).

### 14.4 Rule, fixed 2026-12-04 20:43 UTC

- **A run counts** when: the program ended with exit code 0 on 1 GiB pages, all 12 lab threads were found, perf
  ended with exit code 0, every event of every thread was counted 99.9 % of its time or more, the window holds
  50 % or more of the work of a whole run (fp512), and a sample list parses. The mem lists of one side together
  hold 10,000 K-row loads or more.
- **Words for one measure:** section 4.2, with 2 runs per side.
- **The method check comes first.** Measure: visit time of the 4 timing runs without perf, slow against fast,
  yardstick 0.9 % (half of the stored effect). If the word at qsrc 1,088 is not "differs, slow higher", the
  comparison between processes does not show the effect, and the verdict line of that qsrc place is `NO VERDICT`.
- **Main measures per qsrc place.**
  - Counters, per 1,000 K-row reads: cycles (yardstick 0.9 %), L1 misses, fill-buffer hits, L2 misses, L3
    misses, DTLB misses that hit the STLB, completed page walks, loads blocked by a store with the same low 12
    address bits (10 %, with the floors of section 4.3; fill-buffer hits and blocked loads have the floor 1.0).
  - Samples: the 6 sample measures of section 4.3 with their yardsticks.
- **Shown, not main:** the stall-cycle events (yardstick 0.9 % of the cycles), L1 hits, instructions, loads
  blocked by a store that could not be forwarded, the values per lab thread, and the other load classes.
- **Verdict line per qsrc place:** section 4.4.
- The test is small: 2 runs per side and group on one machine. Its result is an observation. It is not a proof.

### 14.5 Changes to the order of section 12, agreed with the main session

- The queue `aq` of the main session ran on the machine when jhan gave the word. The capture takes the slot
  between the queues `aq` and `aq2` (agreement of 2026-12-04 20:33 UTC, README row of that time; the main session starts `aq2` after the release
  line in `delphi-3b35/icap-slot.txt`).
- Order: stage, preflight, load snapshot, kvhello chain cap2, smoke run and its check, the 4 runs of part A,
  trial and run list of section 14, state after. The old chain `hello/chain-3b35-cap.sh` is not run, so part A
  starts with `icap-start.sh icap-01 A`, not with `all`.
- The huge page files of our account stay (the main session needs them for `aq2`). So `icap/icap-cleanup.sh` is
  not run. `icap/icap-after.sh` prints the state and removes only a left file `/dev/hugepages/jhan-kvhello*`.

### 14.6 Change of 2026-12-04 21:01 UTC, before the first run: the perf window starts after the set-up

- **What the source shows.** A lab thread of `kvmini4.load6` pins itself to its CPU first. Then it fills its 128 MiB
  of K and V rows (about 64 million values). Then it starts the visits [Ref 15]. The fill runs in user mode. It
  holds no visit.
- **The fault of the design of section 14.2.** perf started as soon as the lab threads were pinned. So the window
  started inside the fill. The part of the fill inside a window would differ from run to run: est. up to 2 % of
  the cycles of a run (0.05 s of about 2.4 s). The yardstick of the cycles is 0.9 %.
- **The end of a run needs no change.** The main thread ends the lab threads right after the last visit [Ref 15].
- **Change.** The script waits `CAP_DELAY` seconds after all lab threads exist. Then it starts perf.
  - The value comes from a new trial run. `trial-prof` counts the three base events per 100 ms and lab thread,
    from the moment the lab threads exist (`perf stat -I 100`).
  - The delay is the end of the first interval in which all lab threads count the full work.
    `hello/kvmini4_cap_trial_check.py` prints it.
- **Predictions and rule:** unchanged. The window holds less of a run. The limit of 50 % of the work stays.
- **Read-out:** it also prints the spread of the instructions per 1,000 K-row reads over the counter runs. Both W
  places run the same instructions in a visit. So a spread shows work outside the visits inside a window.
- **Desk test (stand-in for perf):** the trial part ran with delay 0 and with a delay of 0.5 s (6 runs each).

### 14.7 Change of 2026-12-04 21:18 UTC, before the first run: runs that compare both W places inside one process

- **What the stored run shows.** Run 11 holds 4 processes with qsrc at 1,088 under the copy load: the pair, its
  repeat, the control with W at 1,088 on both sides, and the swapped pair [Ref 14]. Their fast side (W at 1,088)
  took 18,113.4, 18,182.7, 18,431.2, 18,183.8 ns per visit. That is a spread of 1.75 %. The softmax step alone spreads
  by 2.79 %, and the row loop by 0.92 %. The stream rate was 3.19 GB/s per thread in all four.
- **What it means for section 14.2.** The effect is 1.82 % of the visit time. Two processes with the same settings
  differ by as much. So a comparison of 2 slow processes with 2 fast processes can miss the effect. It can also
  show a difference that is not the effect. The cause of the difference between processes is not known.
- **The runs of section 14.2 stay.** Their rule and their predictions are unchanged. Their method check can end
  with `NO VERDICT`. That is then the result of that method.
- **Added: pair runs.** One process runs the stock pair. The W place changes every 1,024 visits (about 19 ms). So
  both places see the same process.
  - perf record takes samples. The forms `ld`, `lb` and `lc` use a fixed count between two samples. The form
    `mem` uses a fixed number of samples per second, so the read-out weighs each of its samples with its own
    count. The dump writes a second list with the time stamp of every sample.
  - The read-out needs the W place of every moment. It takes it from the sampled loads from W. The softmax step
    reads its weights back from W (1,088 loads per visit) [Ref 15]. The two W arrays of a thread overlap. A load in
    the part that only one of them covers names the active place. Such a sample is a marker.
  - All lab threads start a batch together [Ref 15]. So the markers of all threads give one order of blocks. A
    block is the time without a change of the place: 1 batch, or 2 batches where two rounds meet.
  - Only whole blocks of 2 batches count (detail fixed 2026-12-04 21:26 UTC, before the first run). They all lie in the
    measured rounds of the program. The 4 warm-up batches and the first batch of round 1 are blocks of 1 batch,
    so they are left out. A counted block holds 2 x 1,024 visits per thread. So the work of a place is known
    exactly: visits = batches x 1,024 x 12. A full run gives 58 slow batches and 60 fast batches.
  - Sample forms: `mem` (load samples with latency, 8,000 per second and thread), `ld` (all loads, L1 misses, DTLB
    misses that hit the STLB, all precise), `lb` (all loads, fill-buffer hits, L2 misses, L3 misses, all precise),
    `lc` (all loads, and without a data address: DTLB load misses that hit the STLB, completed page walks, loads
    blocked by a store with the same low 12 address bits). Every form holds at most 4 events that need the
    counters 0 to 3.
  - Runs: per qsrc place 2 runs of each form (16 runs). perf starts at once, without the delay of section 14.6.
    The read-out uses whole blocks only, so the set-up is not in them.
- **Measures of a pair run, per W place:**
  - events per 1,000 K-row reads = samples x count between two samples / (visits x 1.024), for every event;
  - for the events with a data address: the same for the K-row loads alone;
  - from the list `mem`: the share of the K-row loads not served by L1, and their mean latency.
- **Rule for the pair runs, fixed 2026-12-04 21:18 UTC:**
  - A run counts when all of these hold: the program ended with exit code 0 on 1 GiB pages; its own difference
    line is there; the list and the time list hold the same number of samples; 50 whole blocks of 2 batches or
    more were found; fewer than 1 % of the markers inside the whole blocks name the other place; the stats line of
    perf names no lost and no throttled samples.
  - Method check per run: the difference of the visit time that the process itself prints. At qsrc 1,088 it must
    be +1.0 % or more. If not, the sampling removed the effect in that run, and the run gives no answer.
  - Counting error of a measure: from the number of samples (est., 1 standard deviation, square root rule).
  - A measure **differs inside the process** when slow minus fast has the same sign in both runs of its form, and
    is 3 counting errors or more in each run.
  - Otherwise the measure **shows no difference**. The report then gives the smallest difference that the runs
    could have shown (3 counting errors of the two runs together).
  - The report converts every difference into clock cycles per K-row read with a cost per event (est.: L1 miss
    served by L2 12 cycles, L2 miss 60, L3 miss 300, DTLB miss 8, page walk 100, blocked load 7). It compares the
    sum with the timing effect of the same runs. The costs are estimates. So this comparison is a plausibility
    check. It is not a proof.
- **Predictions for the pair runs, fixed 2026-12-04 21:18 UTC:**
  1. The processes print +1.0 to +2.5 % at qsrc 1,088 and -0.8 to +0.3 % at qsrc 2,816, also under sampling.
  2. No TLB measure differs inside a process, at both qsrc places.
  3. At qsrc 2,816 no measure differs inside a process.
  4. At qsrc 1,088 (hypothesis, as in section 14.3): one or more of these is higher at the slow place: the K-row
     loads that missed L1, the fill-buffer hits, the L2 misses, the latency of the K-row loads.
- **Scripts:** `hello/kvmini4-3b35-cap.sh` (runs `p-...`, forms `lb` and `lc`, time list), `hello/kvmini4_pair.py`
  (the split by blocks). The read-out `hello/kvmini4_pair_report.py` is written after the capture. The rule above
  is fixed before it.
- **The trial part** now has 12 runs: it also counts the groups g2 and g3 (their rates give the counts between
  two samples of the forms `lb` and `lc`) and runs one pair run of each form. The desk check
  `hello/kvmini4_cap_trial_check.py` reads all 12 runs. It suggests a count between two samples for every event
  whose count now gives fewer than 1,000 or more than 4,000 samples per second and thread (target 2,000).

## 15. The run of 2026-12-04 (UTC), session muse-glimmer-e4

### 15.1 State rows

| Time | State |
|---|---|
| 21:31:47 | The queue `aq` of the main session ended (all chains ok). Its end marker was visible at 21:32:59. |
| 21:33:05 | Line `TAKEN` written to `delphi-3b35/icap-slot.txt`. README row written. |
| 21:33:07 | `icap-stage.sh icap-01`: `STAGE-OK icap-01`. Build E is on the local disk (sha256 `fbd8a277d9bb7059`). Free 1 GiB pages: 208 on node 0, 240 on node 1. Output: `delphi-3b35/icap-stage-icap-01.txt`. |
| 21:33:14 to 21:33:36 | `icap-preflight.sh icap-01`: `PREFLIGHT-OK`. `kernel.perf_event_paranoid` = 1 (first read of this value by this session). Output: `delphi-3b35/icap-preflight.txt`. |
| 21:33:52 | Load snapshot before (10 s): socket 0 (the half of the other users) 42.5 % busy, account `disagg` 61.58 CPUs. Socket 1 (our half) 0.2 % busy, our 56 application CPUs 0.1 %. Load average 69.65 (1 min). File: `delphi-3b35/load-snapshot-before-icap.txt`. |
| 21:34:14 | kvhello chain `cap2` started detached (`h3b35.sh cap2`). Output: `delphi-3b35/icap-start-cap2.txt`. |
| 21:40:52 | kvhello chain `cap2` ended: 40 runs, no huge page file and no capture file left (`hello-cap/chain-cap2.done`). The 4 desk read-outs ran without a problem line (`hello-cap/perf-c4-L4.txt`, `perf-c3-L3.txt`, `mem-m4-L4.txt`, `mem-m3-L3.txt`). |
| 21:41:01 to 21:43:22 | Smoke run `H__E__p95000` (fast side): `RUN-OK`. Desk check `tron-cap/icap-smoke-check.txt`: `PROBLEMS: none`. |
| 21:43:39 | Rule of section 2.8 applied to the smoke run: all 6 windows lie inside their round (smallest margin 3.9 s, rule 2 s). List kmem: 654,446 samples with 54,548 K-row loads (rule: at most about 2,000,000 and at least 10,000). List kld: 320,434 samples. All-loads samples x count / counted loads = 1.046 (rule: 0.90 to 1.05). No window was shifted and no perf form was changed. So no second smoke run. |
| 21:44:16 | Part A started (`icap-start.sh icap-01 A`): 4 runs of build E in cell H, order slow, fast, fast, slow. Output: `delphi-3b35/icap-start-A.txt`. |

### 15.2 What the preflight answered of section 9

- Point 1: `kernel.perf_event_paranoid` is 1. perf 6.8.12 runs on kernel 6.8.0-138-generic. The CPU event source is
  `granite_rapids`.
- Point 2: perf takes every event form as written, also `cpu/mem-loads,ldlat=3,name=memld/upp` and one `period=`
  term per event.
- Point 3: every list parses with the first field list (with `ins_lat`): 0 lines not understood in 4 lists.
- Point 4: the precise event stlb_hit_loads gives a data address (8 of 8 and 4 of 4 samples).
- Point 5: perf prints the fixed count as the period of a precise sample. Check in trial T4: 15,699 all-loads
  samples x 1,000,003 = 15,699,047,097 against 15,505,823,189 counted loads (ratio 1.012).
- Point 6: every counter group counted 100.00 % of its window (groups g1, g2, g3 with 8 events, g4 with 4).
- Point 7: fp512 counts 1,027.413 per visit of kvhello at level 2 (1,024 K-row reads per visit), the same value in
  the 4 trials. It counts 0 at level 1. So fp512 does not count one event per bf16 instruction (that would give
  4,096 or more per visit). It is still a fixed count per visit.
- `kernel.perf_event_max_sample_rate` is 25,000 per second (before and after the trials). The default of the
  kernel is 100,000. So the kernel lowered it at an earlier time, or an admin set it. Sample forms must stay below
  25,000 samples per second and CPU.
- Data caches of our CPUs (sysfs, CPU 96): L1 data 48 KiB with 12 ways and 64 sets, so one way holds 4,096
  bytes. L2 2 MiB with 16 ways. L3 432 MiB, shared by the CPUs 72-143 and 216-287 (our socket).

### 15.3 The trial under the copy load, and what it changed (written 22:05 UTC, before the part all)

The trial part of the capture under the copy load ran from 21:53:47 to 21:54:36 UTC (12 runs).
The log holds no PROBLEM line.
The desk check ends with `TRIAL-PROBLEMS: 5` (file `hello-cap3/kvcap-trial-check.txt`).
The 5 lines name two points.

**Point 1: perf record ended with exit code 143.**

- All 6 `perf record` runs of the trial ended with exit code 143. All 4 `perf stat` runs ended with 0.
- The lists of all 6 runs parse. In the 4 pair runs the list and the time list hold the same number of samples.
- Reading: in each of these runs the lab threads ended before the window of 3 s ended.
  perf record then stops by itself. It sends the signal SIGTERM to its own `sleep` and writes the capture file.
  It then ends with the same signal, and the shell shows 128 + 15 = 143.
  This reading comes from the perf source of version 6.8 as I remember it. It was not tested when this note was written.
- Test of the reading (it can fail): a one-place record run gets a window that ends before the lab threads end.
  The prediction is exit code 0. A pair run gets a window that is longer than the run. The prediction is exit code 143.
- Change of the rule of section 14.7: for a pair run, "perf exit code 0" becomes "perf exit code 143".
  The meaning is that the capture holds the run to its end. All other conditions stay.
- The rule of section 14.4 for the one-place runs stays as written (perf exit code 0).

**Point 2: the kernel lowered `kernel.perf_event_max_sample_rate`.**

- The value was 25,000 at the preflight, 8,000 at the start of the trial and 3,000 at its end.
- No script of this capture sets it. The kernel lowers it by itself when the handling of samples takes too long.
- The form mem asked for 4,000 samples per second and thread in a one-place run, and for 8,000 in a pair run.
  Both are above the limit of now.
- The pair run of the form mem had 23,170 throttle events. By the rule of section 14.7 such a run does not count.
- The form mem also slowed the program most: the visit time was 8.6 % (one-place run) and 9.4 % (pair run)
  above the stock pair. The forms with a fixed count cost 2.1 to 3.5 %.
- Change: the form mem gets a fixed count between two samples, like the other forms
  (new settings `CAP_C_MEM` and `CAP_C_PMEM` of the script).

**Other facts of the trial that the settings use.**

- The time profile shows visits alone from 0.30 s to 2.61 s after the lab threads exist.
  The counter runs of the trial started at 0 s, so they hold the set-up work too
  (cycles per visit 55,789, which is 10.5 % above the visit time of the same run).
- The pair method works on the real data: 57 to 60 whole blocks per run, 43 to 105 markers per batch,
  0 markers that name the other place, and the batch length from the blocks is 1.0 to 1.5 % above the batch length of the program.
- The program's own difference under sampling was +1.29 % (form mem, throttled), +1.89 % (ld), +1.67 % (lb) and +2.19 % (lc).
- The trial runs are not counted in any result.

**Settings for the part all** (and for the 4-run part trial2 that checks them first):

| Setting | Value | Why |
| --- | --- | --- |
| `CAP_DELAY` | 0.40 s | a one-place window starts after the set-up |
| `CAP_WIN` | 2.0 s | a one-place window ends before the lab threads end (0.40 + 2.0 = 2.4 s, visits last to 2.61 s) |
| `CAP_WIN_PAIR` | 4 s | longer than a run (about 3.0 to 3.3 s) |
| `CAP_C_MEM` | 2,129 loads | about 4,000 samples per second and thread (est. from the trial) |
| `CAP_C_PMEM` | 1,061 loads | about 8,000 samples per second and thread (est. from the trial) |
| `CAP_P_L1` | 6,619 L1 misses | about 2,000 samples per second and thread, 3 times the trial |

All other counts stay as in the trial (all loads 200,003, fill-buffer hits and L2 misses 20,011, L3 misses 2,003,
second-level TLB hits 2,003, finished page walks 211, blocked loads 2,003).
The trial check suggested lower counts for four more events. They are not taken:
more samples per second slow the program more, and the events of the form lc are not precise events, so every sample is one interrupt.

### 15.4 Two short check parts, and the final settings (written 22:09 UTC, before the part all)

The script got two more parts for a look before the real runs. Their runs are not counted in any result.

**Part trial2 (22:04:51 to 22:05:10 UTC, 4 runs)** with a delay of 0.40 s, a one-place window of 2.0 s, a pair window of 4 s,
and a fixed count for the form mem (2,129 in a one-place run, 1,061 in a pair run):

- The pair run of the form mem had 232,436 samples and no throttle event. The program's own difference was +1.98 %.
  The same form with 8,000 samples per second had 23,170 throttle events and +1.29 % in the first trial.
- The pair run of the form ld (L1 misses every 6,619) had 160,795 samples and no throttle event. The own difference was +1.78 %.
- Both pair runs ended with perf exit code 143, as predicted. Both gave 58 or more whole blocks and no marker that names the other place.
- The one-place record run ended with perf exit code 143. This was NOT as predicted in section 15.3.
  Its sample number (95,338) fits a window of 2.0 s that started about 0.33 s later than planned (est. from the sample rate).
  So perf record needs about 0.3 s before it samples, and the window of 2.0 s reached the end of the lab threads.
- The counter run ended with exit code 0 at 2.73 s (delay 0.40 s, window 2.0 s, lab threads found at 0.25 s).

**Part trial3 (22:09:08 to 22:09:17 UTC, 2 runs)** with a one-place window of 1.6 s:

- Both one-place record runs (forms mem and ld) ended with perf exit code 0.
- So the reading of section 15.3 holds on this machine: perf record ends with 0 when its window ends before the lab threads end,
  and with 143 when the lab threads end first. 10 record runs with 143 and 2 with 0 fit it, and no run contradicts it.

**Final settings of the part all:**
`CAP_DELAY=0.40 CAP_WIN=1.4 CAP_WIN_PAIR=4 CAP_C_MEM=2129 CAP_C_PMEM=1061 CAP_P_L1=6619`

- The one-place window is 1.4 s, which is 0.2 s shorter than the tested 1.6 s. Reason: the place of the window end was not measured
  in trial3, and a run at the fast W place ends about 0.05 s earlier (est.).
- Rules as changed in section 15.3: a pair run counts with perf exit code 143, a one-place run with perf exit code 0.

**`kernel.perf_event_max_sample_rate` fell again:** 3,000 at the start of trial2, 2,000 at its end and after trial3.
With a fixed count the limit does not act on the forms of this capture (no throttle event in the pair runs of trial2).
The lowest value that the kernel sets by itself is 1,000 (est. from the kernel source: one sample per timer tick, 1,000 ticks per second).

### 15.5 State rows after 21:44:16 UTC

| Time (UTC) | What |
| --- | --- |
| 21:53:33 | Part A ended: 4 runs of build E in cell H, each with `rc=0` and `RUN-OK`. |
| 21:53:47 to 21:54:36 | Part trial of the capture under the copy load (12 runs, section 15.3). |
| 22:04:51 to 22:05:10 | Part trial2 (4 runs, section 15.4). |
| 22:09:08 to 22:09:17 | Part trial3 (2 runs, section 15.4). |
| 22:09:55 to 22:14:20 | Part all: 68 runs, 0 lines with PROBLEM in the log, 0 capture files left [Ref 18]. |
| 22:14:31 | State after, read with `icap-after.sh`: no queue, engine, kvhello, kvmini or perf process of ours, no capture file [Ref 20]. |
| 22:14:44 | Load snapshot after the capture [Ref 20]. |
| 22:15:27 | Machine slot released in the three agreed ways (last line of `icap-slot.txt`, message to the main session, README row). |

- Load of the machine: before the capture socket 0 was 42.5 % busy (61 CPUs above 50 %, account `disagg`, program rinzler) and socket 1 was 0.2 % busy.
  After the capture socket 0 was 42.5 % busy and socket 1 was 0.1 % busy [Ref 20]. Our CPUs are on socket 1.
- Free pages of 1 GiB: 208 on memory node 0 and 240 on node 1, before and after.
- Left on the machine: the folders `icap-01`, `icap-trial-20261204-213314`, `hello`, `hello-cap`, `hello-cap-tmp`, `tron-cap` and three empty lock files
  under `/var/tmp/jhan/intel-amd-followup-20261203` (16 MB), and the huge page files `slice-4-of-8` to `slice-7-of-8` of our account
  (they existed before, and the tron runs wrote them again at 21:51 UTC).
- `kernel.perf_event_paranoid` is 1, as jhan set it. No script of this capture changed it. jhan decides about the value 4.
- No command of this session went to the machine after 22:15:08 UTC. The main session runs its queues there.

### 15.6 Result: tron, build E, cell H, slow offsets (512, 512) against fast offsets (2,304, 2,304)

Read-out `tron-cap/icap-readout.txt` and `.json` [Ref 16]. 2 runs per side, order slow, fast, fast, slow.

- Checks of the runs: every run proved its program (sha256 of build E), its offsets from the engine environment, and AMX off.
  Every window lies inside the generation phase of its round.
- **Verdict line of the rule: `NO VERDICT: the checks report problems`.** The read-out names one problem:
  `H__E__p95002: kmem: 1 K-row loads whose row start is not a multiple of 256`.
  - The sample: instruction 3 of the 4 K-row load instructions, data address `0x10`, source "L1 hit", latency 5 cycles, thread 3345341 on CPU 143 [Ref 21].
  - A data address of 16 is not a place in the K rows. So perf gave this one sample a wrong data address.
  - It is 1 of 54,072 K-row load samples of that run, and 1 of 218,227 of the four runs.
  - I add no rule after the run. The verdict line stays "NO VERDICT".
- **What the measures of table 6 say: all 12 main measures say "no difference".** Slow against fast:

| Measure | Slow | Fast | By the rule |
| --- | --- | --- | --- |
| decode rate, rounds 1 to 3 (no sampling there), tokens per second and user | 75.527 | 75.596 | slow is 0.09 % lower (no rule for it) |
| clock cycles of the worker threads per 1,000 K-row reads | 511,700 | 510,900 | no difference |
| loads that missed L1, per 1,000 K-row reads | 851.1 | 847.2 | no difference |
| loads that found their line in a fill buffer, per 1,000 K-row reads | 459.3 | 460.1 | no difference |
| loads that missed L2, per 1,000 K-row reads | 355.9 | 353.8 | no difference |
| loads that missed L3, per 1,000 K-row reads | 0.830 | 0.837 | no difference |
| loads that missed the first TLB level and hit the second, per 1,000 K-row reads | 40.55 | 39.25 | no difference |
| completed page walks for loads, per 1,000 K-row reads | 0.172 | 0.185 | no difference |
| K-row loads whose data did not come from L1, percent | 0.664 | 0.698 | no difference |
| K-row loads whose data came from L2, L3 or memory, percent | 0.137 | 0.144 | no difference |
| K-row loads that missed the second TLB level, percent | 0 | 0 | no difference |
| mean cache latency of a K-row load, clock cycles | 5.536 | 5.603 | no difference |
| mean instruction latency of a K-row load, clock cycles | 7.737 | 7.805 | no difference |
| K-row loads that missed L1 (precise samples), per 1,000 K-row loads | 6.615 | 6.149 | no difference |
| K-row loads that missed the first TLB level (precise samples), per 1,000 K-row loads | 0.00114 | 0.00099 | no difference |

- One measure that is not a main measure differs: loads blocked by a store with the same low 12 address bits (`addr_alias`):
  74.11 (slow) against 125.4 (fast) per 1,000 K-row reads. The slow side has FEWER of them. The runs are separated.
- The sampled round is slower in every run: 68.0 to 68.5 tokens per second and user in round 4, against 73.1 to 73.9 in rounds 1 to 3
  (tokens 896 to 1,024). The cost is the same on both sides.
- Load before each run: socket 0 was 42.4 to 42.6 % busy (other account), socket 1 was 0.01 to 0.07 % busy.

### 15.7 Result: kvhello without a copy load (chain cap2, 40 runs)

Read-outs in `hello-cap/` [Ref 17]. All four say `PROBLEMS: none`.

- Level 4, W at 64 against 1,088: `VERDICT level 4, offset 64 against 1088: NO difference in any of the 7 main measures`.
  The visit time is 11,025.6 against 11,031.1 ns.
- Level 3, W at 3,008 against 1,600: `NO difference in any of the 7 main measures`. The visit time is 10,707.3 against 10,720.6 ns.
- Both sample read-outs: `NOT DECIDED: k_cache_lat (not resolved)`. The mean cache latency of a K-row load is 8.661 against 8.604 cycles (level 4)
  and 8.224 against 8.175 cycles (level 3). No sampled K-row load missed the second TLB level.
- So without a copy load the Intel CPU shows no place effect in this program, in time or in any counter.

### 15.8 Result: the C program under the copy load, compared between processes (rule of section 14.4)

Read-out `hello-cap3/kvcap-readout.txt` and `.json` [Ref 18]. 52 runs. Last line `PROBLEMS: none`.
All 16 one-place record runs ended with perf exit code 0, as section 15.4 predicted.

The method check (W at 2,560 against 1,088):

| qsrc place | Stock pair (one process) | Between processes, no perf (2 runs per side) | Under the counters (6 runs per side) | Under the sampling (4 runs per side) |
| --- | --- | --- | --- | --- |
| 1,088 | +2.09 % (+387.8 ns) | +2.23 % | +2.10 % | +1.92 % |
| 2,816 | -0.01 % (-2.4 ns) | +1.28 % | -0.12 % | -0.03 % |

- The +1.28 % at qsrc 2,816 comes from 2 runs per side: 18,428 and 18,748 ns (slow) against 18,412 and 18,295 ns (fast).
  The two slow values lie 320 ns apart. The difference of the means is 235 ns.
  The stock pair and the 10 other runs per side do not show a difference.
  This is design weakness 2 of section 14.7 (processes with the same settings differ).

The verdict lines:

- `VERDICT for qsrc at 1088 (visit time between processes: differs, slow higher, +2.23 %): The Intel CPU SHOWS a difference between the slow and the fast W place in: ctr_cycles (slow 5.038e+04, fast 4.936e+04, slow higher), ctr_addr_alias (slow 9.306, fast 4.387, slow higher), k_not_l1 (slow 6.368, fast 5.515, slow higher), k_cache_lat (slow 36.24, fast 30.48, slow higher), k_instr_lat (slow 38.97, fast 33.17, slow higher)`
- `VERDICT for qsrc at 2816 (visit time between processes: differs, slow higher, +1.28 %): The Intel CPU SHOWS a difference between the slow and the fast W place in: ctr_addr_alias (slow 9.695, fast 3.704, slow higher). Not 'no difference' and not 'differs': k_cache_lat (not resolved), k_instr_lat (not resolved)`

Slow against fast W place (counters: per 1,000 K-row reads):

| Measure | qsrc 1,088: slow | fast | by the rule | qsrc 2,816: slow | fast | by the rule |
| --- | --- | --- | --- | --- | --- | --- |
| clock cycles | 50,380 | 49,360 | differs, slow higher (+2.06 %) | 49,970 | 49,990 | no difference |
| cycles stopped while an L1 miss is outstanding | 22,960 | 22,110 | differs, slow higher (+3.8 %) | 22,580 | 22,500 | no difference |
| loads that missed L1 | 232.3 | 236.3 | no difference | 234.1 | 236.8 | no difference |
| loads that found their line in a fill buffer | 380.9 | 359.0 | no difference (+6.1 %, below the yardstick of 10 %; runs separated) | 373.2 | 373.0 | no difference |
| loads that missed L2 | 105.4 | 106.1 | no difference | 105.4 | 106.2 | no difference |
| loads that missed L3 | 104.2 | 105.3 | no difference | 104.6 | 105.2 | no difference |
| loads that missed the first TLB level and hit the second | 0.0085 | 0.0095 | no difference | 0.0080 | 0.0070 | no difference |
| completed page walks for loads | 0.0026 | 0.0026 | no difference | 0.0026 | 0.0028 | no difference |
| loads blocked by a store with the same low 12 address bits | 9.31 | 4.39 | differs, slow higher | 9.70 | 3.70 | differs, slow higher |
| K-row loads whose data did not come from L1, percent | 6.368 | 5.515 | differs, slow higher | 6.104 | 6.009 | no difference |
| K-row loads whose data came from L2, L3 or memory, percent | 0.169 | 0.216 | no difference | 0.147 | 0.164 | no difference |
| K-row loads that missed the second TLB level, percent | 0 | 0 | no difference | 0 | 0 | no difference |
| mean cache latency of a K-row load, clock cycles | 36.24 | 30.48 | differs, slow higher | 34.16 | 34.16 | not resolved |
| K-row loads that missed L1 (precise samples), per 1,000 K-row loads | 3.015 | 3.314 | no difference | 2.841 | 3.121 | no difference |

What this table shows at the qsrc place with the effect (1,088), and not at the place without it (2,816):

- The slow W place costs 1,017 more clock cycles per 1,000 K-row reads (50,379.2 against 49,362.7). That is about 1.0 cycle per K-row read.
- The cycles in which the core stood still while an L1 miss was outstanding rise by 850 (22,961.1 against 22,111.1). That is 84 % of the extra cycles.
  The two counters come from different runs of the same setting (counter group g3 and all groups).
- The number of loads that missed L1, L2 or L3 is the same. So the core does not miss more often. It waits longer.
- More K-row loads found their data not yet in L1 (6.37 against 5.52 %), and a K-row load waited longer (36.2 against 30.5 cycles).
- No TLB measure differs. A load missed the first TLB level in about 1 of 100,000 K-row reads at both places.
- The blocked loads (`addr_alias`) differ at both qsrc places by about the same factor. So they follow the W place and not the time effect.
  Their number explains little: 4.9 more blocked loads per 1,000 K-row reads, at 7 cycles each (est.), are 0.03 cycles per K-row read (est.).

### 15.9 Result: both W places inside one process (the pair runs of section 14.7)

**By the rule: no result.** Read-out `hello-cap3/kvpair-readout.txt` and `.json` [Ref 19]:
`RESULT for qsrc at 1088 (0 of 8 runs count, 0 give an answer): NO RESULT`, and the same line for qsrc 2,816.

- perf reports throttle events in all 16 pair runs: 211 to 216 (form mem), 286 to 312 (ld), 768 to 808 (lb), 4,507 to 4,568 (lc).
  The rule of section 14.7 excludes a run in which perf throttled samples.
- All other conditions hold in all 16 runs: perf exit code 143, 56 to 59 blocks of 2 batches, 0 markers that name the other place,
  list and time list with the same samples, no lost sample.
- Cause of the throttle events: the kernel limit `kernel.perf_event_max_sample_rate` was 1,000 at the end of the part all (section 15.10).
  The trial2 pair runs had no throttle event at a limit of 3,000 to 2,000.
- Hypothesis for the mechanism, not checked by a run: the kernel allows `max_samples_per_tick` sample interrupts per timer tick of a CPU.
  The kernel source computes it as the limit divided by the tick rate `HZ`, rounded up [Ref 24].
  The tick rate of delphi-3b35 is 1,000 per second (`CONFIG_HZ=1000`, read 2026-12-05 03:04:01 UTC, section 15.13).
  So the kernel rule gives 1 sample interrupt per tick of 1 ms at a limit of 1,000, and 25 at a limit of 25,000.
  An interrupt above that number stops the event until the next tick.
  Test, first part, done: the tick rate of the machine (section 15.13).
  Test, second part, not done: a repeat of two pair runs with the limit set to 25,000 by root.
  (Until 2026-12-05 03:04 UTC this bullet named both tick rates, 1,000 and 250, because the tick rate was not read.)
- So the predictions 1 to 4 of section 14.7 are **not tested by the rule**.

**A look outside the rule** (read-out `hello-cap3/kvpair-readout-posthoc.txt` and `.json`, made after the runs [Ref 19]).
It treats a throttle event as a note. It replaces no result of the rule. Its statements are observations.

- Check for a loss of samples that depends on the W place: both places run the same loads per visit.
  The sampled loads per 1,000 K-row reads differ between the places by -0.02 % (form ld) and -0.24 % (form lb) at qsrc 1,088,
  and by +0.28 % (ld) and +0.03 % (lb) at qsrc 2,816. Each value is the difference of the means of the two runs of a form.
  Inside one run the difference lies between -0.64 % and +0.41 % (8 runs).
  The two runs of a form could show 1.3 %. So no loss that depends on the place is visible.
- The 4 runs of the form lc are not used. Their own difference is +5.00 and +5.26 % at qsrc 1,088, and +3.74 and +3.60 % at qsrc 2,816.
  The other 12 runs and the stock pair show +1.72 to +2.09 % and -0.25 to -0.01 %. So the sampling of the form lc changed the timing.
  Its three events are not precise events: every sample is one interrupt.
- Own difference of the 12 other runs: +1.72 to +1.97 % at qsrc 1,088 and -0.25 to -0.01 % at qsrc 2,816. Both lie inside the ranges of prediction 1.
- At qsrc 1,088 one event differs in both runs of its form: loads that found their line in a fill buffer.
  All loads: 378.5 against 358.8 per 1,000 K-row reads (+5.49 %). K-row loads: 257.6 against 237.5 (+8.46 %, per run +23.5 and +16.7 at 3 counting errors of 11).
- At qsrc 2,816 the same event shows +0.00 % for the K-row loads, and no measure differs (18 measures).
- Not resolved at qsrc 1,088: K-row loads not from L1 (+0.36 and +0.55 points at 3 counting errors of 0.61), mean cache latency of a K-row load
  (+2.09 and +1.23 cycles at 3 counting errors of 4.1), L1 misses, L2 misses, L3 misses.
- No TLB measure differs: no sampled K-row load missed the second TLB level at either place.
- Size check (est.): the time effect of the 6 used runs is +341.6 ns per visit, which is +0.90 clock cycles per K-row read at 2.70 GHz.
  20.1 more K-row loads per 1,000 K-row reads found their line in a fill buffer. They explain the whole effect if each waits 45 cycles (est.: 0.90 / 0.0201).
  The wait of such a load was not measured.

### 15.10 The kernel lowered `kernel.perf_event_max_sample_rate` during the capture

| Time (UTC) | Value | Where read |
| --- | --- | --- |
| 21:33 | 25,000 | preflight |
| 21:53:47 | 8,000 | start of the part trial |
| 21:54:36 | 3,000 | end of the part trial |
| 22:05:10 | 2,000 | end of the part trial2 |
| 22:14:20 | 1,000 | end of the part all, and state after |

- No script of this capture wrote the value. The kernel lowers it by itself when the handling of samples takes more than
  `kernel.perf_cpu_time_max_percent` (25 %) of the time between two samples.
- The value stays at 1,000 until root sets it or the machine starts again. This session has no right to set it.
- It limits `perf record` with a sample rate for every user of the machine. It does not act on programs that do not use perf.
- Command for root, if the old value is wanted: `sudo sysctl -w kernel.perf_event_max_sample_rate=25000`.
- For a repeat of the pair runs (added 22:47 UTC, from the kernel documentation and the kernel source, not tried on the machine):
  - Root sets the limit back first.
  - Root can stop the kernel from lowering it during the runs: `sudo sysctl -w kernel.perf_cpu_time_max_percent=0`. The value 0 means "Disable the mechanism" [Ref 23].
    The kernel then prints "perf: Dynamic interrupt throttling disabled, can hang your system!" [Ref 24]. After the runs root sets the value back to 25.
  - The order matters: the kernel refuses a write of `kernel.perf_event_max_sample_rate` while `kernel.perf_cpu_time_max_percent` is 0 or 100 [Ref 24].
  - Without that step the capture can read the limit before and after every pair run, and stop when it falls. The trial2 pair runs had no throttle event at 3,000 to 2,000.
  - The machine is shared. The choice between the two ways is jhan's.
- The design did not foresee this. Section 5 should have named it as a kernel value that perf sampling can change.

### 15.11 What the capture answers, and what it does not

The question (section 1): does the AMD capture show a long wait and cache or TLB misses at the code that reads the K row, and does the same capture on the Intel CPU not show it?

- **AMD, tron (record `amd-capture.md`, section 12):** yes. K-row reads miss L1 in 6.55 % (slow) against 1.67 % (fast), and the wait after a miss is
  15.38 against 7.52 cycles per read. The decode rate is 3.19 % lower at the slow offsets.
- **Intel, tron (section 15.6):** the measures show no difference at the same build and the same offsets. The verdict line of the rule is "NO VERDICT" for one sample with a wrong address.
- **TLB:** not on either CPU. AMD: K-row reads missed the first TLB level in 0.019 % against 0.024 %, and the second level never.
  Intel: 0.00011 % against 0.00010 % (precise samples), and the second level never.
- **Intel under a copy load (sections 15.8 and 15.9):** the small place effect of the C program (+2.09 % of the visit time) is of the same kind as the AMD effect in one respect:
  more K-row loads find their data not yet in L1, and they wait longer for it. No TLB measure moves.
  One detail differs. On the Intel CPU the counted L1, L2 and L3 misses do not rise. On the AMD CPU the sampled L1 misses rise 3.9 times.
  (Sentence reworded 2026-12-04 22:47 UTC. The earlier wording "the number of misses is the same" described the Intel counters only.)
- **Not answered:** why the effect is larger on the AMD CPU. A proved difference between the two systems is not covered by this capture.

Limits:

- 2 runs per side in every comparison, on one machine per CPU.
- The AMD capture ran cell G (2 engines with 4 users each). The Intel capture ran cell H (1 engine with 4 users), because our account owns 4 of the 8 FPGA cards.
- The two CPUs give different sample kinds. The AMD wait is the time after an L1 miss, averaged over all reads. The Intel latency is the whole load latency, and an L1 hit counts 5 cycles.
- The comparison inside one process does not count by the rule. A repeat needs the kernel limit set by root before the runs.

### 15.12 The result page, and corrections of this record (written 2026-12-04 22:45 UTC)

The result page [Ref 22]:

- Link: https://claude.ai/artifact/HYgy3wuw9ZzBQwsPmWhd89 (private to jhan). Title "Intel perf capture: K-row reads, slow against fast offsets".
  First version `1796424298-47f7`, published 2026-12-04 22:44:58 UTC.
  Second version `1796424481-c555`, published 22:48:01 UTC: the heading of finding 3 says "with no more counted cache misses", and section 2.8 names the kernel rule and the way of a repeat.
  Third version `1796424558-8ed2`, published 22:49:18 UTC: the page sets its own body margin (same text). The page is a complete HTML document since the first version.
- Page file: `exec/results/intel-amd-followup-20261203/intel-capture-result.html` (sha256 prefix `dbec93fa8eb4a718` for the third version).
  The file `intel-capture-result-numbers.tsv` beside it lists every number of the page text with its source.
- Generator: `icap/gen_capture_page.py` with `icap/capture_text.py` (text) and `icap/capture_chart.py` (charts).
  It reads the read-out files of sections 15.6 to 15.9. The AMD numbers are constants from `amd-capture.md`, section 12.
- Print check (`exec/intel-amd-diff-20261202/print_check.py`): 14 printed pages. Part 1 lies on pages 1 and 2, with 52 px and 50 px free (third version). Part 2 starts on page 3.
- Color check (palette validator of the chart rules, light surface): blue `#257de0` for the slow side and gray `#8a929c` for the fast side.
  The pair passes the checks for lightness, for readers with color blindness (separation 14.5), for normal vision (16.7) and for contrast.
  The gray fails the chroma check. That is by design: the gray is the de-emphasis color of the reference side.

Corrections of this record, made between 22:30 and 22:45 UTC after a check of the page text against the read-out files:

- Section 15.6 said "all 14 main measures". The rule of section 4.3 and the read-out `tron-cap/icap-readout.json` have 12 main measures.
  All 12 say "no difference". The count 14 belongs to the rule of section 14.4 for the C program. The main session reported the same fault.
- Section 15.8 said "1,020 more clock cycles" and "83 %". The read-out gives 1,017 (50,379.2 against 49,362.7) and 84 % (850.0 of 1,016.5).
  The sentence on the 850 cycles now says that the two counters come from different runs.
- Section 15.9 gave four control values without their kind. They are the differences of the means of the forms ld and lb.
  The sentence now says so, and it gives the range inside single runs (-0.64 % to +0.41 %).
- One sentence of an early page draft was wider than its data: "none of these measures differs" at qsrc 2,816.
  The read-out gives 7 of the 9 measures of that chart as "no difference", the visit time between processes as "differs" (+1.28 %, 2 runs per side)
  and the cache latency as "not resolved". The published page says this. Section 15.8 of this record was right.

### 15.13 Tick rate of delphi-3b35, read after the release of the machine (written 2026-12-05 03:08 UTC)

- The main session wrote its line RELEASED at 2026-12-05 03:02:25 UTC in `delphi-3b35/icap-slot.txt`.
  The slot file had 6 lines and no later line when I read it at 03:03:46 UTC, and again directly before the command.
- One read-only command went to delphi-3b35. The clock of the machine read 03:04:01 UTC at its start. It ran for under 2 s (est.).
  It ran `uname -r`, `grep -E "^CONFIG_HZ(_[0-9]+)?=" /boot/config-$(uname -r)` and `sysctl` for three values.
  It took no machine slot, started no run and wrote no value.
- The session muse-glimmer-9d (K-row prefetch PR) wrote its line TAKEN with the time 03:04:05 UTC. That is 4 s after the start of my command, by the clocks of two machines.
  I read that line at 03:07:39 UTC. No command of mine went to the machine after 03:04:01 UTC.
- Output: kernel `6.8.0-138-generic`, `CONFIG_HZ_1000=y`, `CONFIG_HZ=1000`,
  `kernel.perf_event_max_sample_rate = 1000`, `kernel.perf_event_paranoid = 1`, `kernel.perf_cpu_time_max_percent = 25`.
- Meaning for section 15.9: the timer tick of the machine is 1 ms.
  By the kernel rule of [Ref 24] the limit of 1,000 allows 1 sample interrupt per tick, and the limit of the preflight (25,000) allowed 25.
  This is the first part of the test of the hypothesis. It does not prove the mechanism.
  The second part is not done: two pair runs at a limit of 25,000. It needs the root restore of the limit, which is jhan's decision.
- Both kernel values are as the capture left them. jhan decides about both.
- Fourth version of the result page [Ref 22]: `1796439994-1396`, published 2026-12-05 03:06:34 UTC, still private to jhan.
  Section 2.8 gives the tick rate, and the line "Page made" gives 2026-12-05 03:05 UTC. No other text changed (comparison of the two page files: 3 changed places).
  Page file sha256 prefix `05a1241234e2e608` (218,993 bytes). Print check: 14 printed pages, part 1 on pages 1 and 2 with 52 px and 50 px free, part 2 starts on page 3.
  The printed pages 1 and 13 (the two pages with a change) were looked at.

## References

- [Ref 1] `exec/intel-amd-followup-20261203/README.md`, state rows of 2026-12-03 22:32 UTC and about 23:05 UTC
  (`kernel.perf_event_paranoid` = 4, jhan's answer on the command).
- [Ref 2] Stored runs of build E in cell H on delphi-3b35, AMX off, 1 round each:
  `exec/results/pr5666-intel-amd-20261201/delphi-3b35/l2/H__E__p31001.txt` to `H__E__p31008.txt` (4 pairs,
  512/512 against 2,304/2,304) and `H__E__p39105.txt`. Line `L2-LOAD COMPLETE` of every record.
- [Ref 3] `exec/amd-fix-20261128/README.md`, row 2026-11-29 01:56 (cell G on andoria-07: both arrays at 512
  against both at 2,304, +4.69 us of about 221 us).
- [Ref 4] Scout map of the stored counter and sample data:
  `exec/results/intel-amd-followup-20261203/stored/scout-perf_data.md` (table of the K-row reads, lines 36 to
  39). The stored list that the parser read:
  `exec/results/amd-fix-20261128/andoria-07/l2/logs/G__M__p6900.0-2.mem.gz`.
- [Ref 5] kvhello on delphi-3b35, chain 1 of 2026-12-03 22:46 to 22:49 UTC:
  `exec/results/intel-amd-followup-20261203/delphi-3b35/hello/ladder-t48-1g-L1.txt` and `-L2.txt` (64 settings,
  30 repetitions, 48 threads), script `hello/chain-3b35-h1.sh`, and the row of that time in `README.md`.
- [Ref 6] `exec/intel-amd-followup-20261203/amd-capture.md`: design of the AMD capture (sections 2.1 to 2.4),
  the counter groups that did not count all the time (section 11), the end of perf record (row 2026-12-04
  01:03), the dump time of its smoke run (row 01:01).
- [Ref 7] Intel event list: `/home/jhan/workspace/ai-runs/intel-perfmon-events-20261204/gnr-core/graniterapids_core.json`
  ("Performance Monitoring Events for Intel(R) Xeon(R) 6 Processor with P-cores - V1.21", published
  09/03/2026). `SOURCES.txt` beside it holds the addresses and the checksums. Comparison:
  `python3 -I -B icap/check_events.py icap/events-gnr.txt <that file>`, output `check-events-gnr.txt` in the
  same folder.
- [Ref 8] `exec/intel-amd-followup-20261203/i3b35/` (the scripts of the queue `fq`), record `intel-queue.md`.
- [Ref 9] rinzler of build E:
  `/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/swdbuild.e-311138e0/opt/positron/bin/rinzler`
  (sha256 prefix `fbd8a277d9bb7059`). Class list: `python3 -B icap/icap_readout.py --binary <that file> --classes`.
- [Ref 10] `exec/results/intel-amd-followup-20261203/stored/scout-intel_runs.md` (read-out `test2-readout.py`:
  layer time yardstick 1.17 %).
- [Ref 11] `exec/intel-amd-followup-20261203/intel-queue.md`, state row 2026-12-03 23:45:24 (56 s from the start
  of a run of cell H to the start of the next).
- [Ref 12] Looks on delphi-3b35 in `exec/results/intel-amd-followup-20261203/delphi-3b35/`:
  `look-20261204-0216-after-fq.txt`, `look-20261204-0236-before-m4.txt`, `look-20261204-0245-before-cleanup.txt`
  (line `kernel.perf_event_paranoid`), and `left-20261204-0245.txt` (local folders after the cleanup).
- [Ref 13] `exec/intel-amd-followup-20261203/intel-queue.md`, section "Results of the kvhello and kvmini runs
  after the queue": result 3 (matched-rate test, file `hello/kvmini4-run3.txt`) and result 4 (frequency look,
  file `hello/freq-look.txt`).
- [Ref 14] `exec/results/intel-amd-followup-20261203/delphi-3b35/hello/kvmini4-run11.txt` (run 11 of 2026-12-04
  06:01 UTC, script `hello/kvmini4-3b35-11.sh`): steps "cploop 72, qsrc at 1088, W 2560 against 1088" (and its
  repeat), "qsrc at 2816", and "qsrc at 1088, ... prefetch request 8 rows ahead" (+27.5 ns = +0.18 %).
- [Ref 15] `exec/intel-amd-followup-20261203/hello/kvmini4_load6.c`: function `worker` (the call of
  `pthread_setaffinity_np`, then the fill loop over `BLOCKS * KV / 2` values, then the loop that waits for a batch),
  and in `main` the line `atomic_store(&g_w_off, -1)` right after the measured rounds.
- [Ref 16] `exec/results/intel-amd-followup-20261203/delphi-3b35/tron-cap/icap-readout.txt` and `.json` (read-out of the 4 tron
  runs `H__E__p95001` to `H__E__p95004`; sha256 prefix of the JSON `81f5c43e21122ed7`), smoke check `icap-smoke-check.txt`.
- [Ref 17] `exec/results/intel-amd-followup-20261203/delphi-3b35/hello-cap/`: `perf-c4-L4.txt`, `perf-c3-L3.txt`, `mem-m4-L4.txt`,
  `mem-m3-L3.txt` and their `.json` files (kvhello chain cap2).
- [Ref 18] `exec/results/intel-amd-followup-20261203/delphi-3b35/hello-cap3/`: logs `kvcap-trial.log`, `kvcap-trial2.log`,
  `kvcap-trial3.log`, `kvcap-all.log` with their `.facts` and `.done` files, trial check `kvcap-trial-check.txt`, and the read-out
  between processes `kvcap-readout.txt` and `.json` (script `hello/kvmini4_cap_report.py`; sha256 prefix of the JSON `46207d861c7a8e26`).
- [Ref 19] The same folder: `kvpair-readout.txt` and `.json` (by the rule; sha256 prefix `c7a7da76977f473b`) and
  `kvpair-readout-posthoc.txt` and `.json` (outside the rule; sha256 prefix `8612a3fc714c802b`), scripts `hello/kvmini4_pair.py` and
  `hello/kvmini4_pair_report.py` (option `--post-hoc`).
- [Ref 20] `exec/results/intel-amd-followup-20261203/delphi-3b35/`: `icap-after.txt`, `load-snapshot-before-icap.txt`,
  `load-snapshot-after-icap.txt`, `icap-slot.txt`, start files `icap-start-*.txt`, `icap-preflight.txt`.
- [Ref 21] The odd sample of run `H__E__p95002`: list `tron-cap/l2/logs/H__E__p95002.1-2.kmem.txt.gz`, found with the class table of
  `icap/icap_readout.py` (function `classes`) on 2026-12-04 22:20 UTC.
- [Ref 22] Result page `exec/results/intel-amd-followup-20261203/intel-capture-result.html` and `intel-capture-result-numbers.tsv`;
  generator `exec/intel-amd-followup-20261203/icap/gen_capture_page.py`, `capture_text.py`, `capture_chart.py`;
  print check `exec/intel-amd-diff-20261202/print_check.py`; published as https://claude.ai/artifact/HYgy3wuw9ZzBQwsPmWhd89
- [Ref 23] Linux kernel documentation, `Documentation/admin-guide/sysctl/kernel.rst`, entries `perf_cpu_time_max_percent` and `perf_event_max_sample_rate`:
  https://docs.kernel.org/5.10/admin-guide/sysctl/kernel.html (the version that a web search returned on 2026-12-04; value 0: "Disable the mechanism. Do not monitor or correct perf's sampling rate no matter how CPU time it takes").
- [Ref 24] Linux kernel source `kernel/events/core.c`, function `perf_proc_update_handler` (`max_samples_per_tick = DIV_ROUND_UP(sysctl_perf_event_sample_rate, HZ)`,
  and `-EINVAL` for a write while `perf_cpu_time_max_percent` is 0 or 100): commit 1a51c5da5acc "perf core: Fix perf_proc_update_handler() bug",
  https://github.molgen.mpg.de/mariux64/linux/commit/1a51c5da5acc6c188c917ba572eebac5f8793432 ; warning text: commit b303e7c15d53
  "perf/core: Make sysctl_perf_cpu_time_max_percent conform to documentation". Read through a web search on 2026-12-04. The source of kernel 6.8.0-138 itself was not read.
