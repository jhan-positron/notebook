# Update 7c of the report page (cache-ways test, check of updates 7 and 7b, control of the copy load)

Written by the main session, 2026-12-04 about 05:50 UTC. Reader: the report worker.
This file OVERRIDES update7b.md and update7.md wherever they differ. What it does not name stays.
Section 2 gives COMPLETE replacement texts for the named elements of part 1. Do not merge them with the
older texts of the same elements. Fit them to the two pages as before, and tell me what moved to part 2.

## 0. What happened since update 7b

Record rows in README.md (UTC, 2026-12-04): 05:11 (design of the cache-ways test), 05:21 (three rows: AMD run14,
Intel run9, look), 05:33 (design of the control of the copy load), 05:39 (two rows: AMD run15, Intel run10).
Read these rows first. In short:

A. Cache-ways test (lab copy `kvmini4.load4`, Intel run9, AMD run14). Extra 4 KiB arrays that every lab thread
   keeps in its first-level data cache make every place of W slow on both machines. The number of ways does not
   explain the size difference. My prediction for the Intel CPU failed.

B. A check workflow of this session read update7.md and update7b.md against the raw files: four finders (numbers,
   AMD and counters, wording and gaps, Intel effect), and a second agent tried to refute every finding. The
   confirmed findings are applied in this file. The largest three:
   - "a prefetch request removes it on both CPUs" was wrong for the AMD machine (74 to 89 % removed);
   - "covered for the SIZE" is not a proved difference between the two systems, and "the same kind ... not in its
     kind" was stated as a result although the rule fixed before the run left it not decided;
   - the stream mode `copy` does not run the store loop of the source: the compiler replaced the loop by a call
     of the C library function memcpy.

C. Control of the copy load (lab copy `kvmini4.load5`, Intel run10, AMD run15), started because of the last point.
   - Instruction samples show what memcpy ran: NON-TEMPORAL STORES on the AMD machine (28 of 28 samples), the
     instruction `rep movsb` on the Intel machine (120 of 120 samples). So the earlier "copy" comparison compared
     two different copy codes.
   - kvmini4.load5 has three copy codes fixed in the program: `cpnt` (load 64 bytes, non-temporal store),
     `cploop` (load 64 bytes, ordinary store), `movsb` (one rep movsb for each 1 MiB).
   - Intel machine: the place effect is the same under all four codes (+1.44 to +1.66 %).
   - AMD machine: +95 and +112 % under the non-temporal copy (every lab thread), +22 and +26 % as a mean under the
     ordinary-store copy and under rep movsb (the delay shows at full size in one cache group, in part in a
     second, and not in two).
   - With the same copy instructions the AMD loss for each visit is 8 to 31 times the Intel loss. The number
     "about 20 times" of update 7b is withdrawn as a single number.

Plain words for part 1: `cpnt` = "copy with non-temporal stores". `cploop` = "copy with ordinary stores".
`movsb` = "copy with rep movsb". `copy` = "copy by the C library function memcpy". "The AMD machine" or
"andoria-07" where a measured size is stated (every AMD value comes from this one machine); "the AMD CPU" only
where the CPU type is meant. The same for "the Intel machine" (delphi-3b35).

## 1. New data files (bind the numbers from these)

| What | File (under `results/intel-amd-followup-20261203/`) | Tool |
| --- | --- | --- |
| Intel cache-ways test, 60 steps | `delphi-3b35/hello/kvmini4-run9.txt`, `.json`, `.table.txt` | `hello/load3_read.py` |
| AMD cache-ways test, 58 steps | `andoria-07/hello/kvmini4-run14.txt`, `.json`, `.table.txt` | `hello/load3_read.py` |
| Intel control of the copy load, 27 timed and 2 sampled steps | `delphi-3b35/hello/kvmini4-run10.txt`, `.json`, `.table.txt` | `hello/load5_read.py` |
| AMD control of the copy load, 27 timed and 2 sampled steps | `andoria-07/hello/kvmini4-run15.txt`, `.json`, `.table.txt` | `hello/load5_read.py` |
| Instruction samples | `<machine>/hello/kvmini4-run10.ip-copy.tsv`, `.ip-movsb.tsv`, `.ip-copy.where.txt`, `.ip-copy.where.json`, `.ip-movsb.where.*` (run15 on andoria-07), the C library copies `<machine>/hello/libc/libc.so.6` | `hello/spsample` (sha256 6c9feae0d18f2549), `hello/ip_where.py` |
| Start checks and looks | `delphi-3b35/our-cpus-check-20261204-0511-before-m9.txt` (DO NOT START), `-051309-before-m9.txt` (START OK), `-053304-`, `-053353-before-m10.txt` (DO NOT START), `-053446-before-m10.txt` (START OK), `look-after-m9.txt`, `look-after-m10.txt`; `andoria-07/look-and-start-run14.txt`, `look-after-run14.txt`, `look-and-start-run15.txt`, `look-after-run15.txt` | - |
| Programs | `hello/kvmini4_load4.c` (589 lines, binary sha256 03c640e7a63e5fcd), `hello/kvmini4_load5.c` (623 lines, binary sha256 a327b78a702ded61), scripts `hello/kvmini4-3b35-9.sh`, `-10.sh` (blocks m9 and m10 of `icap/h3b35.sh`), `hello/kvmini4-a07-14.sh`, `-15.sh` | - |

`load5_read.py` differs from `load3_read.py` in three points: the stream rate line may say "line transfers ... not
known in this mode"; M1 uses the side of the step that has W at 1,088 (field `visit_1088`); the table prints the
row loop of both sides. NOTE: `load3_read.py` computes M1 from the SECOND side of every step. For a swapped pair
(W 1,088 against 2,560) that is wrong: the JSON fields M1 = 1.68 (Intel run8) and 3.00 (AMD run13) of the swapped
steps are not M1. By the definition they are 1.65 and 1.43. In every step table take the side with W at 1,088.

## 2. Part 1: complete replacement texts

### 2.1 Short version (3 sentences)

1. Sentence 1 of update 6b (489 lines, 29.0 us in place of 11.8 us, +145 %), joined with: ", and the AMD captures
   show stored key rows (K rows) that arrive late at the slow place and no TLB miss (item 4)."
2. "A lab copy of the program shows a place effect on the Intel CPU too while other cores copy memory, 8 to 31
   times smaller (+0.26 to +0.37 us for each visit against +2.3 to +9.3 us on the AMD machine under the same copy
   instructions), and a prefetch request in software removes it there and 74 to 94 % of it on the AMD machine."
3. "What makes the AMD effect larger is not named, so a proved difference between the two systems is not covered,
   and <your existing clause on the prefetch fix on the Intel CPU and on AMX on>."

### 2.2 Table "The answer for each item of your prompt"

- Row 1 (prefetch fix on the Intel CPU): keep your text on tron. Replace the addition of update 7b by: "In the C
  program the request does not cost time on the Intel CPU either. While other cores copy memory it shortens the
  visit by 9.5 to 16.3 % and removes the place effect (finding 2). That is the C program, not tron."
- Row 4 (perf): as update7.md, last sentence: "The state to capture is known: other cores copy memory (any of the
  four copy codes), W at 2,560 against 1,088."
- Row 6 (why only on the AMD CPU): "Answered in part. In the C lab program the effect is not only on the AMD
  machine. While other cores copy memory the Intel CPU shows a place effect of +1.4 to +2.1 % (+0.26 to +0.37 us
  for each visit), none without that load, and a prefetch request removes it. Under the same copy instructions
  the AMD machine loses 8 to 31 times more. Under reading threads and without load threads the AMD machine shows
  the delay and the Intel machine shows none (-0.05 to +0.24 %). tron on the Intel CPU shows no loss (items 1 and
  3). A proved difference between the two systems: NOT covered. No part and no setting of either system is named
  and tested as the cause. One candidate, the number of ways of the first-level data cache, was tested and does
  not explain the size. Not decided: whether the Intel effect and the AMD delay are one effect (finding 2)."

### 2.3 Finding 1: the bullet on the kinds of load (replaces the bullet of update7.md section 2.3)

"The delay does not need reading threads. Threads that write memory with ordinary stores give +52 to +162 % in
the four states with 3 to 6 loaded cache groups (+162, +67, +122, +52 %). Threads that copy memory with memcpy
give +54 to +102 % (+79, +102, +82, +54 %). The values do not rise with the number of groups. In three of these
eight states the lab threads of one or two cache groups show no delay, so such a value is a mean over cache
groups with and without the delay. Threads that only write with non-temporal stores (stores that do not read the
line first) give no delay in 3 steps. Their pair value is slightly negative (-0.4 to -1.1 %). This is not
explained, and there is no control step under this load. So on andoria-07 the delay showed under every load in
which the other cores read memory, but reading is not enough: reading threads on 4 cache groups give +0.1 %, and
the copy with non-temporal stores gives the full delay in that same 4-group state. What else it needs is not
known."

(If the two pages are full, keep the first two and the last three sentences in part 1 and move the rest to part
2.)

### 2.4 Finding 2 (replaces Finding 2 of update7.md and update7b.md in full)

Heading: "Finding 2. In the C lab program the Intel CPU shows a place effect too, 8 to 31 times smaller: +0.26 to
+0.33 us for each visit (+1.4 to +1.7 %) under each of four copy loads, against +2.3 to +9.3 us (+20 to +112 %)
on the AMD machine under the same copy instructions. A prefetch request in software removes it on the Intel CPU
and 74 to 94 % of it on the AMD machine. Whether both are one effect, and what makes the AMD effect larger, is
not answered"

Figure 2, panel A (NEW, the main panel): "The same copy instructions on both machines". A paired-dot chart
(the form of the July "missing decode boost" chart). Three rows, one for each copy code: "load 64 bytes, then a
non-temporal store", "load 64 bytes, then an ordinary store", "rep movsb". X axis: loss for each visit with W at
2,560 against 1,088, in us, linear from 0 to 10. In each row two dots for the AMD machine (the two starts) and
two dots for the Intel machine, direct labels on the dots, and the gap labeled with the ratio:
- non-temporal: AMD +7.9 and +9.3 us (+95 and +112 %); Intel +0.33 and +0.30 us (+1.66 and +1.51 %); "24 to 31
  times".
- ordinary store: AMD +2.4 and +2.9 us (+22 and +26 %, mean of 8 lab threads; 2 to 4 of them carry the delay);
  Intel +0.27 and +0.29 us (+1.49 and +1.55 %); "9 to 11 times".
- rep movsb: AMD +2.3 and +3.0 us (+20 and +26 %, the same split); Intel +0.28 and +0.26 us (+1.56 and +1.44 %);
  "8 to 11 times".
Takeaway line: "With the same copy instructions the Intel dots stay at +0.3 us. The AMD dots lie 8 to 31 times
further right."

Figure 2, panel B (the left scan panel of update7.md, kept if there is room, else part 2 with the other scan
panel and the prefetch panel): relabel the three series "AMD machine, other cores read", "AMD machine, other
cores copy by memcpy (non-temporal stores)", "Intel machine, other cores copy by memcpy (rep movsb)". Takeaway of
the scan panels: "Its largest value lies at the AMD peak 2,560, and W at 128 and at 2,688 are among its five
largest values. W at 64, 512 and 640 are AMD peaks and lie below the mean of the Intel scan. W at 2,304 and at
2,048 are high on the Intel CPU only (rank correlation 0.43)." Print the scale factor of the Intel-alone panel as
computed from the axes that you draw, not "70 times". Add under the scan panels: "In percent the AMD copy curve
is 48 times the Intel curve at its peak, in time about 21 times, because the Intel visit under this load is 2.2
times as long (17.6 us against 7.9 us). The AMD read curve (+170 %) has no Intel state at an equal load."

Bullets, in this order. Bullets 1, 2, 4 and 6 stay in part 1. Bullets 3, 5 and 7 may move to part 2 with one
line that points to them, but the first sentence of bullet 7 stays in part 1.

1. "What 'copy load' means. In the runs before this version the copy threads called the C library function
   memcpy. Instruction samples show what it ran: non-temporal stores on the AMD machine (28 of 28 samples) and
   the instruction rep movsb (the block copy of the CPU itself) on the Intel machine (120 of 120 samples). So
   those runs compared two different copy codes. A new build of the lab program fixes the copy instructions in
   the program itself. Figure 2 shows its result."
2. "Intel machine, 12 lab threads and 72 copy threads: W at 2,560 against 1,088 gives +1.44 to +1.66 % in eight
   starts, two for each of the four copy codes (+0.26 to +0.33 us for each visit). 94 of the 96 thread values lie
   between +0.8 and +2.4 %. The control with W at 1,088 on both sides gives -0.05 to +0.02 %. With the pair
   swapped the sign turns (-1.36 and -1.42 %, every thread). Without the copy threads the pairs give -0.03 to
   +0.07 % (W at 2,560, 64 and 0). All of the difference lies in the row loop, which never touches W (100 to 103 %). The earlier build of
   the lab program gives +2.03 to +2.07 % in the same state (six starts, +0.36 to +0.37 us)."
3. "AMD machine, 8 lab threads and 16 copy threads in 4 cache groups: the copy with non-temporal stores gives +95
   and +112 %, and every lab thread shows it (+61 to +132 %). The copy with ordinary stores gives +22 and +26 %
   as a mean. That mean hides two groups of threads: the 2 lab threads of one cache group show +78 to +86 %, the
   2 of a second group +1 to +25 %, and the 4 of the other two groups nothing (-0.5 to +0.8 %). The cause of this
   split is not known. rep movsb behaves like the copy with ordinary stores on this CPU. About 90 % of the AMD
   difference lies in the row loop (88 to 92 %), and the softmax step is 6 to 20 % slower at the slow place as
   well. The Intel CPU shows no such second part."
4. "The prefetch request in software, 8 rows ahead. Intel machine: the effect is gone under each copy code that
   was tried (-0.16 to +0.15 % in 6 steps). AMD machine: under the copy with non-temporal stores the request takes
   +107.7 % down to +13.0 % at W 2,560 (88 % less) and +113.2 % down to +23.0 % at W 64 (80 % less), and +26.3 %
   stay at W 0 (est. 74 % less). Under the copy with ordinary stores +3.6 % stay (84 to 86 % less), under rep
   movsb +1.6 % (92 to 94 % less), under reading threads +37.6 % (74 % less)."
5. "Cache ways, tested. Extra 4 KiB arrays that every lab thread keeps in its first-level data cache make every
   place of W slow on both machines. AMD machine: one extra array makes the visit at the fast place 1.56 to 1.69
   times longer, two or four make it 2.6 to 3.1 times longer, and the place effect shrinks from +116 to +129 % to
   +43 % (one array), +4 % (two) and +1 % (four). Intel machine: one extra array removes the place effect
   (+0.10 %), and the visit grows by 1.5 to 4 % with one array and by 17 to 20 % with eight. So the place effect
   fits lines that compete for the ways of the first-level data cache (8 ways on the AMD core, 12 on the Intel
   core). This is a reading of timings, not a counter measurement. The number of ways does not explain the size
   difference: with the ways taken on both machines the AMD row loop takes 1.9 to 4.4 times its time at the fast
   place, the Intel row loop 1.04 to 1.11 times. These runs used the memcpy copy."
6. "NOT answered. (a) Whether the Intel effect and the AMD delay are one effect is not decided. Marks that agree:
   the sign, the row loop, no effect without the load, the answer to the prefetch request, no effect under
   threads that only write with non-temporal stores. Marks that differ: the curve over 34 offsets (rank
   correlation 0.43), the second part in the softmax step on the AMD machine only, and the kinds of load: under
   reading threads and without load threads the AMD machine shows the delay and the Intel machine shows none.
   (b) What makes the AMD effect 8 to 31 times larger is not known. No part and no setting of either system is
   named and tested as the cause. Two hypotheses are not tested: a memory read under this load takes longer on
   andoria-07, or the hardware prefetch of the two CPUs reacts differently when the place disturbs it."
7. "Limits. One machine of each CPU type, and the comparison was chosen after I saw the results (the rule fixed
   before the runs was not met). andoria-07 reads 214 to 234 GB/s of memory for each socket. A second machine
   with the same CPU model (andoria-11) reads 359 to 364 GB/s and was not tried with this program. The two load
   measures of the program (how much the load slows the visit, and the share of its own rate that a copy thread
   keeps) do not decide the delay on the AMD machine: reading threads on 4 and on 6 cache groups have nearly
   equal measures and give +0.1 % and +138 %. The Intel state has two copy threads on each core, the AMD state
   one. On the AMD machine the pair W 2,560 against 1,088 changes the memory page of W as well as its offset
   (not checked on the Intel machine); at the offsets that keep the page the largest Intel value is +1.5 % (W at
   128, one start). The build of the lab program changes the Intel value by a quarter (+2.05 % against +1.5 %).
   Starts with the earlier build on the Intel machine: W at 2,560 six, W at 64 six, W at 0 and W at 512 two each,
   the other offsets one."

Sources (bind from the JSON files; my values are a check, report every difference):
- Bullet 1: `kvmini4-run15.ip-copy.where.txt` (andoria-07: 4 stream threads, 7 readings each, all in the C
  library loop with `prefetcht0` and four `vmovntdq`, addresses 1a6c4c to 1a6ce8), `kvmini4-run10.ip-copy.where.txt`
  (delphi-3b35: 8 stream threads, 15 readings each, all at `1a6c15: rep movsb`). Control of the method, mode
  movsb: 48 of 48 and 120 of 120 readings at `2655: rep movsb` of the program. objdump of `hello/kvmini4.load3`,
  function stream_thread: `24c8 mov $0x100000,%edx`, `24d5 call memcpy@plt`.
- Panel A and bullets 2, 3: steps "<mode> 72, W 2560 against 1088" and "..., repeat" of run10, "<mode> 4 groups,
  W 2560 against 1088" and "..., repeat" of run15, field d_ns and d_pct:

  | Mode | AMD run15, d_ns (d_pct, standard error) | Intel run10, d_ns (d_pct, standard error) | Ratio of d_ns, lowest to highest |
  | --- | --- | --- | --- |
  | cpnt | +7,882.0 (+94.85, 3.10), +9,301.9 (+111.54, 0.88) | +331.2 (+1.66, 0.05), +304.9 (+1.51, 0.09) | 23.80 to 30.51 |
  | cploop | +2,446.6 (+21.73, 3.56), +2,907.9 (+25.54, 4.81) | +271.8 (+1.49, 0.03), +285.8 (+1.55, 0.06) | 8.56 to 10.70 |
  | movsb | +2,306.7 (+20.22, 3.98), +2,957.3 (+25.81, 4.96) | +282.9 (+1.56, 0.06), +258.1 (+1.44, 0.05) | 8.15 to 11.46 |
  | copy (memcpy) | +6,302.8 (+82.17, 2.75), +6,930.9 (+89.93, 1.97) | +273.1 (+1.51, 0.04), +262.7 (+1.48, 0.04) | 23.08 to 26.38 (two different codes) |

  The heading's "+0.26 to +0.33 us (+1.4 to +1.7 %)" = Intel run10, all eight steps. "+2.3 to +9.3 us (+20 to
  +112 %)" = AMD run15, the six steps of cpnt, cploop and movsb. "8 to 31 times" = the three ratio ranges. The
  Short version's "+0.26 to +0.37 us" adds the earlier build (run7, run8: +362.4 to +367.1 ns).
- Bullet 2: controls of run10 (-0.05, -0.04, +0.01, +0.02 %), swapped steps (cploop -1.36 %, threads -0.77 to
  -2.09 %; movsb -1.42 %, threads -0.62 to -2.14 %), thread values of the eight pair steps (96 values, +0.03 to
  +2.41 %, two below +0.8 %: +0.03 and +0.36 %), without stream threads: run8 (-0.03 to +0.03 %), run10 (+0.07
  and +0.00 %, W at 64). Row loop share (s_row - f_row) / (s_visit - f_visit) of the eight pair steps: 1.003 to
  1.029. Earlier build: run7 +2.07 and +2.06 %, run8 +2.03 and +2.06 %, run9 "M: load3 ..." +2.04 %, run10 "N:
  load3 copy 72 ..." +2.05 %.
- Bullet 3: field thr of the run15 steps. cploop: CPUs 122, 123 +84.5 and +85.5 %, repeat +78.5 and +78.9 %; CPUs
  114, 115 +2.5 and +0.8 %, repeat +24.7 and +22.4 %; CPUs 98, 99, 106, 107 -0.3 to +0.8 %. movsb: 122, 123 +78.6
  and +39.5 %, repeat +79.5 and +80.7 %; 114, 115 +19.7 to +25.7 %; the other four -0.5 to +0.7 %. cpnt: +60.9 to
  +132.4 %. Row loop share: copy 0.908 and 0.909, cpnt 0.915 and 0.918, cploop 0.878 and 0.884, movsb 0.886 and
  0.887; run13: 0.904. s_soft / f_soft: copy 1.163 and 1.176, cpnt 1.175 and 1.200, cploop 1.064 and 1.072, movsb
  1.056 and 1.071; Intel 0.999 to 1.000.
- Bullet 4: Intel run8 (-0.00, -0.15, +0.11, -0.16 %), run10 (cploop +0.15 %, movsb +0.07 %). AMD run13 (+12.98
  and +11.04 % at W 2,560, +22.97 % at W 64, +26.34 % at W 0 against +99.82 % of the scan of run12), run15
  (cploop +3.57 % against +21.73 and +25.54 %; movsb +1.61 % against +20.22 and +25.81 %), run10 of andoria-07
  (reading threads: +144.78 % down to +37.58 %). "74 to 94 %" in the heading and in the Short version = the
  lowest and the highest of these cuts.
- Bullet 5: run14 and run9, visit and row loop of the side with W at 1,088 by the number of extra arrays (label
  "extra N"), steps under the copy load without the request:

  | Extra arrays | AMD visit (ns) | AMD row loop (ns) | AMD pair value at W 2,560 | Intel visit (ns) | Intel row loop (ns) | Intel pair value at W 2,560 |
  | --- | --- | --- | --- | --- | --- | --- |
  | 0 | 7,618 to 7,736 | 4,046 to 4,128 | +128.60, +116.09 % | 17,728 to 18,152 | 9,790 to 9,946 | +1.61, +1.63 % |
  | 1 | 12,028 to 12,838 | 7,899 to 8,664 | +43.02 % | 18,417 | 10,380 | +0.10 % |
  | 2 | 19,781 to 23,417 (37 steps with the scan) | 14,607 to 17,904 | +3.95 % | 19,531 | 10,825 | -0.09 % |
  | 3 | - | - | - | 19,584 | 10,674 | -0.05 % |
  | 4 | 22,994 to 23,174 | 16,774 to 16,948 | +1.17 % | 19,417 to 20,146 (40 steps with the scan) | 10,558 to 10,909 | -0.05, -0.07 % |
  | 5, 6, 8 | - | - | - | 19,918; 19,990; 21,319 | 10,723; 10,658; 10,816 | +0.02, -0.14, -0.23 % |

  Ratios against 0 extra arrays (lowest to highest): AMD visit 1.555 to 1.685 (1 array), 2.557 to 3.074 (2),
  2.972 to 3.042 (4); AMD row loop 1.913 to 2.141, 3.538 to 4.425, 4.063 to 4.189. Intel visit 1.015 to 1.039
  (1), 1.070 to 1.136 (4), 1.174 to 1.203 (8); Intel row loop 1.044 to 1.060 (1), 1.062 to 1.114 (4), 1.087 to
  1.105 (8). Row loop at the slow place without extra arrays: AMD 2.36 to 3.19 times the fast place, Intel 1.03
  times.
- Bullet 7: memory read rate of the two AMD machines: `exec/amd-regress-20261127/README.md`, table "Machines",
  row "Memory read throughput per socket" (andoria-11 364 and 359 GB/s, andoria-07 234 and 214 GB/s). The page
  of W: update6.md section 6.6 (from offset 1,600 on W lies one page lower than at 1,088). Offsets that keep the
  page in the Intel scan of run7: W at 128 +1.54 %.

### 2.5 Finding 3, changes against update7.md section 2.5

- Lead sentence: "In four load states the delay comes together with a drop of the requests that the hardware
  prefetcher sends to memory. The table gives the slow place against the fast place."
- Table heads: "Load on the other cores | Visit time | Requests of the hardware prefetcher to memory | Demand
  reads from memory (reads that the loop itself asked for)". Cell of the row "reading threads", last column:
  "1.87 to 1.96" (two read-outs). The other cells stay.
- Under the table: "The two counter columns are for each 1,000 stores of the lab program. The slow place has 7 %
  and 6 % more stores for each visit in the two loaded rows (spin wait). For each visit the request ratios are
  0.65 and 0.61, and the demand reads 2.0 to 2.1 and 2.3. Rows 1 to 3: 12 lab threads on 6 cache groups. Row 4:
  6 lab threads on 3. A heavy load without the delay (row 2 slows the visit 1.77 times at both places) shows no
  drop. This is an association in four states. It does not say why the requests are not issued."
- Takeaway of Finding 3, wherever it says "when the memory path is loaded": "The K rows are late at the slow
  place while other cores read memory or write it with ordinary stores. Under threads that only write with
  non-temporal stores they are not late, although that load slows the visit 1.77 times." Use the words "requests
  of the hardware prefetcher" for the counter and keep "prefetch request in software" for the instruction of the
  fix. The two must not share one term.

### 2.6 The section that tells the prefetch fix on the Intel CPU (replaces update7b.md section 2.4)

Bullet: "In the C program, while other cores copy memory, the prefetch request shortens the visit on the Intel
machine by 9.5 to 16.3 % (15.3 to 15.9 us against 17.6 to 18.4 us with W at 1,088) and on the AMD machine by 6.0
to 10.5 % (7.3 us against 7.8 to 7.9 us under the copy with non-temporal stores; 10.3 to 10.4 us against 11.3 to
11.5 us under the copy with ordinary stores and under rep movsb). This is the C program under a heavy load. It
is not a tron measurement."
Sources: run8 (5 steps with the request 15,322 to 15,896 ns, 4 without 17,566 to 17,984 ns), run10 (cploop
15,853 against 18,087 to 18,442 ns; movsb 15,366 against 17,934 to 18,354 ns), run13 (7,264 to 7,321 against
7,790 to 7,909 ns), run15 (cploop 10,303 against 11,260 to 11,509 ns; movsb 10,422 against 11,363 to 11,462 ns).

### 2.7 Wrong predictions and withdrawn statements (add to the paragraph; keep what update 6, 7 and 7b list)

Failed predictions of this version:
- "Cache ways: the Intel effect grows with 4 extra arrays" failed. The effect vanished with one extra array.
- "The AMD machine shows more than +40 % under the copy with ordinary stores" failed for the mean (+22 and
  +26 %; the delay shows in 2 to 4 of the 8 lab threads).
- "The Intel effect stays below +0.5 % under the copy with ordinary stores and under the copy with non-temporal
  stores" failed (+1.49 to +1.66 %).
- Values outside the ranges written before the runs: swapped pair on the AMD machine -52.33 % (range -44 to
  -52 %); the build kvmini4.load4 with no extra array: +128.60 and +116.09 % on the AMD machine (range +80 to
  +115 %), +1.61 and +1.63 % on the Intel machine (range +1.7 to +2.4 %).
- One expectation held in part: under load the offsets 768 to 1,280 stayed near zero, as expected, and the
  offsets 1,408 and 1,536 rose, which the expectation (768 to 1,600 near zero) did not say. (Bind the values
  from the scan steps of run12; print them.)

Statements of earlier versions of this page or of the record that are withdrawn:
1. "copy with ordinary stores, 3 line transfers per copied line": the copy load was the C library memcpy
   (non-temporal stores on the AMD machine, rep movsb on the Intel machine).
2. "a prefetch request in software removes it on both CPUs": on the AMD machine it removes 74 to 94 %.
3. "the same kind of delay; the two CPUs differ in the size of the effect and not in its kind": not decided.
4. "a proved difference is covered for the size": a different size is the observation. It is not a proved
   difference.
5. "about 50 times smaller" and "about 20 times smaller in the same mode": the first mixed percent and time at
   offsets that I chose; the second compared two copy codes. With the same instructions: 8 to 31 times.
6. "under load the curve is about 25 times larger": one offset of one scan, in percent, with another list of lab
   threads.
7. "the delay comes when other cores read lines through the caches" as a cause: it is a list of observations,
   and reading is not enough.
(8 to 10: the three withdrawn statements that the page already lists: "a property of the AMD system", "the Intel
CPU shows no slow place", "the delay needs a loaded memory path".)

### 2.8 Open points and what waits for jhan (complete list)

Waits for you:
- `sudo sysctl -w kernel.perf_event_paranoid=1` on delphi-3b35 for the Intel capture (back to 4 after it). "The
  setting holds for the whole machine while it is on, and another account uses the machine. The state to capture
  is known: other cores copy memory, W at 2,560 against 1,088."
- Your word for the C program on a second AMD machine (andoria-11). "It would show whether the size of the AMD
  effect belongs to andoria-07, which reads 214 to 234 GB/s of memory for each socket where andoria-11 reads 359
  to 364 GB/s."
- A machine with root on an AMD CPU for the prefetcher test (as before).
- All 72 cores of the Intel socket (the other account uses half of them): "From our 48 cores the Intel visit
  slows 1.13 times under reading threads and 1.3 to 1.4 times under ordinary stores. The AMD states with the
  largest delays slow it 2.2 and 2.7 times. So these two kinds of load are not tried at the AMD level on the
  Intel machine."
- REMOVE the point "Say whether you want the test of the cache-ways hypothesis" (it is done).
Next tests that need no input (est. 1 hour each; not started):
- a probe of the memory read time on the lab CPUs under the copy loads on both machines (hypothesis 1 of bullet
  6);
- why only some cache groups show the delay under the copy with ordinary stores on the AMD machine (the same
  steps with the cache groups in another order);
- a match of the row loop time: the Intel row loop takes about twice as long as the AMD row loop, and the record
  rows of 02:31 to 02:39 show that the AMD delay without load threads shrinks when the row loop is slowed. Not
  tried under the copy load.
Keep the "Decide" line.

### 2.9 Words (add to "Words used here", or fix)

- memcpy: the copy function of the C library. The library chooses its copy instructions at run time from the CPU
  type and the cache sizes.
- non-temporal store: a store that does not read the target line first and does not keep it in the caches.
- ordinary store: a store through the caches. The CPU reads the target line before it writes it.
- rep movsb: one CPU instruction that copies a block of bytes. The CPU itself chooses how.
- copy thread, load thread: a thread on another core that copies (or reads, or writes) its own 48 MiB again and
  again while the lab threads are measured. "Its own rate" = the rate of one such thread when it runs alone.
- way: one of the places of a cache set that can hold a line. Lines whose addresses differ by a multiple of
  4 KiB share a set of the first-level data cache.
- instruction sample: a read of the instruction pointer of a running thread (tool spsample, through ptrace).
- "pair" in findings 2 and 3 means the two places of W in one step (first place against second place). The word
  list defines "pair" for two builds. Add this second meaning, or write "the two places" in finding 2.
- "loaded cache group": the definition names reading threads. It now holds for any kind of load thread.

## 3. Part 2, additions and corrections

### 3.1 New subsection "Cache-ways test (lab copy kvmini4.load4; Intel run9, AMD run14)"

After the subsection on the control runs (run8, run13). Content:
- What kvmini4.load4 is: kvmini4.load3 plus `KV_EXTRA=n` (0 to 8): n extra thread-local arrays of 4,096 bytes
  that each lab thread touches (one byte of each line) before every 16th K row of the row loop and at the start
  of each query row of the softmax step. Show the code with its surrounding code from `hello/kvmini4_load4.c`:
  the pool `xpool`, the function `touch_extra()`, the changed lines of `batch()` (the row loop and the softmax
  loop around the two calls), the `memset` in `worker()`, and the lines of `main()` that read KV_EXTRA.
- Desk checks (record row of 05:11): check sum 492905 with 0, 4 and 8 extra arrays; the compiled inner row loop
  (27 instructions) equals that of load3 apart from register names; batch has 581 instructions against 570.
- The design row of 05:11 word for word (predictions Pv, Pw, Pa).
- Tables of all 60 and all 58 steps (the columns of the run11 table, plus the number of extra arrays and the row
  loop of both sides).
- The table of section 2.4 "by the number of extra arrays", and the scans: AMD with 2 extra arrays (34 offsets,
  -1.17 to +4.86 %; rank correlation 0.69 with the copy scan without extra arrays), Intel with 4 extra arrays (34
  offsets, -0.10 to +0.28 %; rank correlation -0.12 with the scan without extra arrays). Recompute both
  correlations from the JSON files and report differences.
- Without stream threads: AMD 2 extra arrays control +0.07 %, W 2,560 +0.19 %, W 64 +0.23 % (visit 6,085 to
  6,088 ns against 5,411 ns); 4 extra arrays W 2,560 -0.04 % (7,123 ns). Intel 4 extra arrays: control -0.06 %,
  W 2,560 -0.05 %, W 64 +0.09 %, W 0 +0.09 % (visit 12,120 to 12,424 ns against 10,842 to 10,972 ns).
- With the prefetch request: AMD, 2 extra arrays: control -0.01 % (visit 10,254 ns against 22,464 ns without the
  request in the matching step), W 2,560 +2.41 %. Intel, 4 extra arrays: control +0.01 % (16,420 ns), W 2,560
  -0.02 %.
- Outcomes: Pv (validity): holds on both machines (the build load4 with no extra array shows the effect: AMD
  +128.60 and +116.09 % against +113.29 % of load3; Intel +1.61 and +1.63 % against +2.04 %), with the values
  outside the written ranges of section 2.7. Pw FAILS. Pa HOLDS.
- The reading (bullet 5 of finding 2) and its limit: "These runs used the memcpy copy: non-temporal stores on
  the AMD machine, rep movsb on the Intel machine."

### 3.2 New subsection "Control of the copy load (lab copy kvmini4.load5; Intel run10, AMD run15)"

- How it was found: the check workflow (section 0, point B). Show the lines of the disassembly of
  `kvmini4.load3`, function stream_thread, that hold the call (`mov $0x100000,%edx`, `call memcpy@plt`), beside
  the source loop of `stream_thread()` that the compiler replaced.
- What kvmini4.load5 is. Show from `hello/kvmini4_load5.c` the copy branch of `stream_thread()` with its
  surrounding code (the whole `while` loop of the function) and the lines of `main()` that read KV_STREAM and
  print the rate line. Show the three compiled loops of load5: cploop (`vmovdqa64 (%rax),%zmm1` /
  `vmovdqa64 %zmm1,0x1800000(%rax)`), cpnt (`vmovdqa64 -0x1800000(%rdi),%zmm2` / `vmovntdq %zmm2,-0x40(%rdi)`),
  movsb (`rep movsb`), and the unchanged call of memcpy.
- Desk checks and the local test: record row of 05:33.
- The design row of 05:33 word for word (expectations X1 to X5).
- Machine facts (from the head of the two run files): glibc 2.35 on both (file sha256 4ebb1967c395ca54 on
  andoria-07, b2cf6c33b74d2f22 on delphi-3b35); second-level cache 1,048,576 and 2,097,152 bytes;
  x86_non_temporal_threshold 0x1800000 and 0x300000; x86_rep_movsb_threshold 0x840 on both;
  x86_shared_cache_size 0x2000000 and 0x400000.
- Instruction samples: for both machines the summary lines of `.ip-copy.where.txt` and `.ip-movsb.where.txt`
  (readings for each thread and function), and the listing "C library code around the samples" of the two
  `.ip-copy.where.txt` files (the AMD listing shows the loop with `prefetcht0` and `vmovntdq`; the Intel listing
  shows one line, `rep movsb`). Say that the function name printed by the tool (`__nss_database_lookup`) is the
  nearest exported name of a stripped library and not the real name of the code.
- Tables of all 27 timed steps of each run (columns of `load5_read.py`), and the two sampled steps with the note
  "not timed steps".
- A per-thread table of the AMD pair steps (one column for each lab CPU 98, 99, 106, 107, 114, 115, 122, 123,
  grouped by cache group; rows = the steps of copy, cpnt, cploop, movsb with W 2,560, their repeats, the swapped
  steps and the steps with the request).
- The like-for-like table by copy code of section 2.4, with the load measures of each mode: AMD visit with W at
  1,088: copy 7,651 to 7,707 ns (M1 1.41 to 1.42), cpnt 8,310 to 8,506 (1.53 to 1.57), cploop 11,260 to 11,509
  (2.07 to 2.12), movsb 11,363 to 11,462 (2.09 to 2.11); rate of a stream thread 5.02 to 5.60, 5.17 to 5.68, 3.68
  to 3.87, 3.65 to 3.86 GB/s (M2 0.22 to 0.25, 0.19 to 0.21, 0.17 to 0.18, 0.17 to 0.18); rate alone 22.64,
  26.61, 21.83, 21.72 GB/s. Intel visit: copy 17,807 to 18,209 ns (M1 1.62 to 1.66), cpnt 19,917 to 20,398 (1.81
  to 1.85), cploop 18,087 to 18,442 (1.64 to 1.68), movsb 17,934 to 18,354 (1.63 to 1.67); rate 3.17 to 3.20
  GB/s in all modes (M2 0.26 to 0.28); rate alone 12.13, 11.52, 11.92, 12.13 GB/s. AMD row loop at the fast
  place: copy 4,092 to 4,126 ns, cpnt 4,468 to 4,593, cploop 6,632 to 6,837, movsb 6,685 to 6,756 (without stream
  threads 2,968 to 2,973).
- Outcomes: X1 HOLDS. X2 HOLDS. X3 FAILS for the mean. X4 FAILS. X5 (no expectation): rep movsb behaves like the
  copy with ordinary stores on the AMD CPU.
- What this changes in the earlier parts of the record (print as a note beside the rows of 04:02 to 05:21): the
  words "copy with ordinary stores, 3 line transfers per copied line" are wrong for both machines; the AMD copy
  load was a read stream plus non-temporal stores (2 line transfers per copied line: the 110.7 GB/s of the
  6-group state of run11 put 221 GB/s on the memory path, not 332); "non-temporal stores give no delay" holds for
  threads that only write.

### 3.3 Corrections of part 2 texts of update 7 and 7b

- update7.md section 0 point 1 and wherever the mode list is printed: "copy: copy 24 MiB into another 24 MiB by
  calls of the C library function memcpy, 1 MiB for each call (the compiler replaced the store loop of the source
  by this call)". Remove "with ordinary stores" and "3 transfers" for this mode.
- update7.md section 3.1, sentence on the scans under load. Replace "about 25 times larger" by: "Under load the
  curve has the known shape (correlation 0.95 and 0.97 with the scan without stream threads). At W 0 the loss
  for each visit is 51 times larger under the read load (+20.6 us against +0.40 us) and 20 times larger under
  the copy load (+7.9 us). In percent of the visit the factors are 25 and 14. The scan without stream threads
  had 24 lab threads on both halves of the socket (one half gives -0.7 % and the other +13.7 % at W 64 in
  run10). The scans under load had 12 and 8 lab threads. So a ratio between the scans is not a ratio for one
  layout."
- Like-for-like table by stream mode (update7.md section 3.1): keep it as a record of the earlier comparison.
  Rename the row "copy" to "copy by memcpy (AMD: non-temporal stores; Intel: rep movsb)". Add under it: "The two
  measures do not fix the size of the effect. On the AMD machine with reading threads, the states with 4, 5 and
  6 loaded cache groups are alike by both measures (visit slowed 2.1 to 2.2 times, a load thread keeps 0.32 to
  0.34 of its own rate) and give +0.1 %, +25 % and +138 %." The rows "copy, with the prefetch request" of
  update7b.md section 3.2: name the reference ("M1 against the visit without stream threads and without the
  request").
- Step tables of run8 and run13: for the swapped steps print the visit of the side with W at 1,088 and M1 1.65
  (Intel) and 1.43 (AMD). Sources line of update7b.md: "run8 1.62 to 1.66".
- Row loop share on the Intel machine with the earlier build: "95 to 106 %" over all copy steps of run6, run7 and
  run8 with a visit difference above 100 ns (97 to 105 % holds for the 7 steps of part F of run7).
- Starts: "W at 64 six (five in run7, one in run6)", "W at 512 two".
- Size table of update7b.md section 0 point 3: keep it in part 2 as the record of the comparison under memcpy,
  with the percent row "48 to 56 times" and the title "Under the memcpy copy (two different copy codes)".
- Section "Loads" of update7.md section 3.4: the two "after" statements without a file (04:11:48 UTC on
  delphi-3b35 and 04:18:37 UTC on andoria-07) have no saved look. Replace them by the next looks that have files:
  "delphi-3b35 after the control run (04:34:43 UTC, look-after-m8.txt): no process of ours, load average 61.10,
  free pages of 1 GiB 208 and 256." and "andoria-07 before run13 (04:28:32 UTC, look-and-start-run13.txt): no
  process of ours, the 4 files of bcraig at 4,294,967,296 bytes, 256 of 272 pages of 1 GiB free."
- Hypotheses (update7.md section 3.3 and update7b.md section 3.3):
  - H1: keep. Add the limit of the units (section 2.5).
  - H2 (cache ways): "Tested (run9, run14). The place effect fits lines that compete for the ways of the
    first-level data cache. The number of ways does not explain the size difference."
  - H3 (one cause): "Not decided." For and against as bullet 6 of finding 2. Take "growth with the load on both
    CPUs" out of the list "for": it is measured on the Intel machine (12 to 72 copy threads) and on the AMD
    machine for reading threads only; under memcpy copy threads the AMD mean does not grow from 3 to 6 loaded
    cache groups (+79, +102, +82, +54 %).
  - H4 (the effect is in tron on the Intel CPU and too small to see): keep as not tested.
  - New H5: "A memory read under the load takes longer on andoria-07." Not tested. Derived numbers, est.: time
    lost for each K row of the row loop under the memcpy copy = (row loop under the load - row loop without
    stream threads with the same number of extra arrays) / 64 rows, W at 1,088. AMD: 17 to 18 ns with no extra
    array (4,046 to 4,128 ns against 2,973 ns), 180 to 230 ns with two (14,607 to 17,904 ns against 3,131 to
    3,134 ns), 211 to 214 ns with four (16,774 to 16,948 ns against 3,281 ns). Intel: 65 to 68 ns with no extra
    array (9,790 to 9,946 ns against 5,611 ns), 71 to 80 ns with four (10,558 to 10,909 ns against 5,817 to
    5,999 ns). (Recompute these from the JSON files of run9 and run14 and print your own values.)
  - New H6: "The hardware prefetch keeps the K rows in time at the fast place on the AMD CPU and loses them when
    the place disturbs it (row loop at the fast place 1.36 to 1.39 times its time without stream threads); on
    the Intel CPU the row loop is already slowed 1.75 to 1.77 times at every place under the load, and a
    disturbance adds 4 to 11 %." Not tested.
  - New H7 (from the check): "The Intel row loop takes about twice as long as the AMD row loop (5.6 us against
    3.0 us without stream threads). The record rows of 02:31 to 02:39 show that the AMD delay without load
    threads shrinks when the row loop is slowed. The comparison of the two machines does not match the row loop
    time." Not tested under the copy load.
  - The five needs for a proved difference: (1) "the Intel machine in a load state that gives the delay on the
    AMD machine: done with the same copy instructions for three copy codes; the choice was made after the
    results, and the two load measures do not decide the delay"; (2) done; (3), (4), (5) open. Verdict line: "A
    proved difference between the two systems is NOT covered."
- Record note (add to update7.md section 3.5): "Row 04:05 says 'no slow place in any state' in its title; its
  part B value under the copy load (+0.68 %) was later confirmed as an effect of the place. Row 04:11 says 'at
  about one fiftieth of the AMD size': that is the ratio in percent of the visit. Row 04:40 says of that ratio
  'It was not in this record': row 04:11 holds it. The rows of 04:02 to 05:21 call the memcpy copy 'copy with
  ordinary stores': see the rows of 05:39." (I add a correction row with these points to README.md myself.)

### 3.4 Loads of the new runs (section on machine loads)

- andoria-07: load average 0.19 before run14 and 0.22 before run15; no busy process of another account in both
  looks; the 4 files of bcraig at 4,294,967,296 bytes before and after; after run15 (05:38:28 UTC): no process of
  ours, load average 0.46, 256 of 272 pages of 1 GiB free.
- delphi-3b35: before run9 the start check said DO NOT START at 05:12:00 UTC (platformd 0.044 CPUs and tailscaled
  0.008 CPUs on our CPU set) and START OK at 05:13:09 UTC (load average 61.00). Before run10 it said DO NOT START
  at 05:33:04 UTC (programs of other accounts 0.056 CPUs on the set) and at 05:33:53 UTC (CPUs 96 to 99 between
  2.4 and 11.5 % busy), and START OK at 05:34:46 UTC (load average 61.35). I did not start against a DO NOT
  START verdict. After run10 (05:38:25 UTC): no process of ours, free pages of 1 GiB 208 and 256, load average
  66.47. kernel.perf_event_paranoid = 4 in every look.

### 3.5 New short section "How this version was checked"

"Before this version a check workflow read the texts of update 7 and 7b against the raw run files. Four agents
searched for faults (numbers; the AMD side and the counters; wording and gaps; the Intel effect), each with its
own parser of the raw files. A second agent then tried to refute every finding. The findings that were confirmed
are applied in this version. The largest one, the call of memcpy in the copy mode, led to the control runs run10
and run15." (I send you the counts of findings and verdicts when the last two verifiers have ended. Leave a
place for one sentence.)

## 4. When done

As update7.md section 4: trial copy, print check (part 1 on 2 pages), then the real page. In your final message:
the print check result, every pair of differing values (your bound value against mine), what did not fit on the
two pages and where it went, and the names of the figures and sections added. If you cannot finish, write
`report/worker-state.md` with what is done and what is open.
