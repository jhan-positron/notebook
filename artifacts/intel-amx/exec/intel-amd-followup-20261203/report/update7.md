# Update 7 of the report page (new runs of 03:57 to 04:18 UTC; the answer to "why only on the AMD CPU" changes)

Written by the main session, 2026-12-04 about 04:25 UTC. Reader: the report worker.
This file OVERRIDES update6.md (sections 2 to 6) wherever the two differ. Everything of update 6 and 6b that this
file does not name stays as it is. The rules of section 0 of update6.md stay in force.

## 0. What happened

Four runs after update 6b changed the main statement. Record rows in README.md (UTC): 03:57 (two design rows),
04:00 (run11), 04:02 (design), 04:05 (Intel run6), 04:06 (run12), 04:07 (design of perf8), 04:11 (Intel run7),
04:18 (perf8). Read these rows first. In short:

1. A new lab copy of the C program, `hello/kvmini4_load3.c` (552 lines, binary `kvmini4.load3`, sha256
   aae441b431669c25), lets the stream threads write. `KV_STREAM=read|fill|nt|copy`:
   - read: read 48 MiB again and again (as kvmini4.load2).
   - fill: write it with ordinary 64-byte stores. The CPU reads each line from memory before it owns it, and writes
     it back later.
   - nt: write it with non-temporal stores. The line goes to memory without the read.
   - copy: copy 24 MiB into another 24 MiB with ordinary stores.
   It prints the rate of every stream thread. Two measures of a load state come from it:
   - M1 = lab visit with W at 1,088 under the load, divided by the visit without stream threads.
   - M2 = rate of a stream thread under the load, divided by the rate of ONE stream thread alone in that mode.
2. AMD (run11, run12): the delay comes with read, fill and copy streams, with as few as 3 loaded cache groups, and
   NOT with nt streams. Scans of 34 offsets under a read load and under a copy load give the known offset curve,
   about 25 times larger than without stream threads.
3. Intel (run6, run7): with write streams the Intel memory path can be loaded far more than before (lab visit up to
   4.3 times its time without load). Under a COPY load the Intel CPU shows a place effect of the same kind:
   W at 64 against 1,088 = +0.68 to +0.78 % in five starts, W at 0 +1.17 and +1.18 %, W at 2,560 +2.07 and +2.06 %,
   control -0.03 and -0.02 %, 97 to 105 % of the difference in the row loop. The AMD values in the same mode are
   +54 to +102 %.
4. Counters on AMD under two more loads (perf8): under the nt load (no delay) the prefetch requests to memory are
   equal at both places (0.995 times). Under the fill load (visit 2.59 times) they drop to 0.57 times and the
   demand fills from memory are 2.17 times. Both expectations held.

Plain words for part 1 (labels stay in part 2): "read streams" = "reading threads" (as before). "fill" = "threads
that write memory with ordinary stores". "nt" = "threads that write memory with non-temporal stores (stores that
do not read the line first)". "copy" = "threads that copy memory". "M1" = "how much the load slows the visit".
"M2" = "the share of its own rate that a load thread keeps".

## 1. New data files (bind the numbers from these)

| What | File (under `results/intel-amd-followup-20261203/`) | Tool |
| --- | --- | --- |
| AMD, kinds of stream load, 23 steps | `andoria-07/hello/kvmini4-run11.txt`, `.json`, `.table.txt` | `hello/load3_read.py` |
| AMD, two scans of 34 offsets under load, 76 steps | `andoria-07/hello/kvmini4-run12.txt`, `.json`, `.table.txt` | `hello/load3_read.py` |
| Intel, first heavy-load test, 56 steps | `delphi-3b35/hello/kvmini4-run6.txt`, `.json`, `.table.txt` | `hello/load3_read.py` |
| Intel, second heavy-load test, 60 steps | `delphi-3b35/hello/kvmini4-run7.txt`, `.json`, `.table.txt` | `hello/load3_read.py` |
| Scans side by side, correlations | `scan-compare.json` | `hello/scan_compare.py` |
| AMD counters under nt and fill load | `andoria-07/perf/perf-c8n-L4.txt/.json`, `perf-p8n-L4.*`, `perf-c8f-L4.*`, `perf-p8f-L4.*`, `perf-chain-8.start`, `.done`, `perf-chain-8-streamw-n.txt`, `-f.txt` | `hello/perf_kv_report.py` |
| Start checks and looks | `delphi-3b35/our-cpus-check-20261204-0358-before-m6.txt`, `-0404-before-m7.txt`; `andoria-07/look-and-start-run11.txt`, `-run12.txt`, `-perf8.txt` | - |
| Programs | `hello/kvmini4_load3.c`, `hello/streamw.c` (117 lines, binary sha256 0b8a29a5f012cbe3), scripts `hello/kvmini4-a07-11.sh`, `-12.sh`, `hello/kvmini4-3b35-6.sh`, `-7.sh`, `hello/perf-chain-a07-8.sh`, wrapper blocks m6 and m7 of `icap/h3b35.sh` | - |

The JSON files of load3_read.py hold one record per step: label, lab, str, mode, s_off, f_off, s_visit, f_visit,
s_row, f_row, s_soft, f_soft, d_ns, d_pct, se, thr (list of cpu and pair value per lab thread), rate, rate_lo,
rate_hi, total, M1, M2.

## 2. Part 1, changes

### 2.1 Short version (3 sentences)

1. Sentence 1 of update 6b stays (489 lines, 29.0 us in place of 11.8 us, +145 %).
2. NEW: "The same program shows the same kind of delay on the Intel CPU, about 50 times smaller: at most +2.1 %
   under the heaviest copy load, against +54 to +170 % on the AMD CPU, so the two CPUs differ in the size of the
   effect and not in its kind, and what makes it so much larger on the AMD CPU is not named."
3. "The AMD captures show stored key rows (K rows) that are not yet in the first-level cache when the loop reads
   them at the slow place, and no TLB miss at these reads (item 4), and <your existing third sentence on the
   prefetch fix on the Intel CPU and on AMX on, joined with a comma>." If the sentence gets too long for a
   reader, cut the capture clause to "The AMD captures show late K rows and no TLB miss (item 4), and ...".

### 2.2 Table "The answer for each item of your prompt"

- Row 4 (perf): "AMD CPU: done on tron and on the C program. The K rows are not yet in the first-level cache
  when the loop reads them at the slow place. TLB misses are equal and rare in tron and absent in the C program
  (finding 3). Intel CPU: not run, the counter access is closed there (waits for you). The state to capture is
  now known: the copy load, W at 2,560 against 1,088."
- Row 5: as update 6b.
- Row 6 (why only on the AMD CPU): "Answered in part. It is NOT only on the AMD CPU. Under a copy load the Intel
  CPU shows the same kind of delay in the same program: +0.7 to +2.1 %, all of it in the row loop, control
  -0.03 %. The AMD CPU shows +54 to +170 % in like states. A proved difference between the two systems: covered
  for the SIZE of the effect, NOT covered for its cause. Not known: what makes the AMD effect about 50 times
  larger, and whether both effects have one cause (finding 2)."

### 2.3 Finding 1

As update 6b. Add one bullet (it may go to part 2 if the two pages are full):
"The delay does not need read streams. Threads that write memory with ordinary stores give +162 % with 3 loaded
cache groups, and threads that copy memory give +102 % with 4. Threads that write with non-temporal stores give
none (finding 2)."

### 2.4 Finding 2 (replaces the Finding 2 of update 6)

Heading: "Finding 2. The Intel CPU shows the same kind of delay, about 50 times smaller: at most +2.1 % under a
copy load (control -0.03 %), against +54 to +170 % on the AMD CPU. What makes the AMD effect so much larger is
not answered"

Figure 2 (new; the Figure 2 of update 6 with the loaded cache groups and the GB/s per reading thread moves to
part 2, section 7). Two panels, x axis = offset of W inside its memory page (0 to 4,032 bytes), y axis = visit
difference against W at 1,088 in percent.
- Left panel "Both CPUs on one scale" (y from 0 to 180 %). Three series from the scans:
  AMD CPU under a read load (run12, steps "R: scan ...", 34 values, -0.52 to +170.09 %),
  AMD CPU under a copy load (run12, steps "C: scan ...", 34 values, -0.39 to +99.82 %),
  Intel CPU under a copy load (run7, steps "J: scan ...", 34 values, +0.11 to +2.06 %).
  Direct labels: "+170 %" at the AMD read peak (W 2,560), "+100 %" at the AMD copy peak (W 0), and "Intel CPU:
  +0.1 to +2.1 %" on the line that stays at the bottom. Draw the Intel line at its true height.
- Right panel "The Intel CPU alone, scale 70 times finer" (y from -0.5 to 2.5 %). The Intel copy scan as dots
  with their standard errors, labels "+2.06 %" (W 2,560), "+0.78 %" (W 64), "+0.11 %" (W 384); one mark for the
  control (W 1,088 against 1,088: -0.03 and -0.02 %); in gray the Intel scan under the non-temporal store load
  (run6, steps "E: scan ...", -0.32 to +0.41 %).
- Takeaway line: "Same program, same offsets. The AMD peaks reach +170 %. The Intel curve stays below +2.1 %. It
  is raised at some AMD peaks (0 to 128, 2,560) and does not follow the AMD curve in full (rank correlation 0.43)."

Bullets (order = importance; bullets 5 and 7 may move to part 2 if the two pages are full):
1. "On the AMD CPU the delay comes when other cores read lines through the caches. Reading threads: +138 to
   +154 % with 6 loaded cache groups, +25 % with 5, +0.1 % with 4. Threads that write with ordinary stores (the
   CPU reads each line before it writes it): +162 % with 3 loaded cache groups. Threads that copy: +102 % with 4.
   Threads that write with non-temporal stores (no read of the line): -0.4 to -1.1 %, although they slow the lab
   visit 1.77 times."
2. "Intel CPU, same program, 12 lab threads and 72 threads that copy memory: W at 64 against 1,088 gives +0.73,
   +0.76, +0.72, +0.78 and +0.68 % in five starts. W at 0 gives +1.17 and +1.18 %, W at 2,560 +2.07 and +2.06 %.
   The control with W at 1,088 on both sides gives -0.03 and -0.02 %. Every one of the 12 lab threads is slower.
   97 to 105 % of the difference lies in the row loop, which never touches W. That is the mark of the AMD effect."
3. "It grows with the load on the Intel CPU too: 12, 24, 36 and 72 copy threads give +0.03, +0.08, +0.32 and
   +0.73 %. Under the other loads the Intel CPU shows +0.14 to +0.24 % (reading threads), no clear value (ordinary
   stores: -0.11 and +0.23 %) and nothing (non-temporal stores: 34 offsets inside -0.32 to +0.41 %, with the lab
   visit slowed 3.3 times)."
4. "Like for like: under the copy load both machines are loaded alike by the two measures that the program
   prints. The load slows the visit 1.60 times on the Intel CPU and 1.45 times on the AMD CPU. A load thread keeps
   0.26 of its own rate on the Intel CPU and 0.27 on the AMD CPU. At the AMD peaks the Intel effect is 46 to 122
   times smaller in percent and 20 to 53 times smaller in time (+0.12 to +0.36 us against +5.0 to +7.9 us for
   each visit)."
5. "This fits tron's own numbers. tron loses 2 to 3 % on the AMD CPU. An effect 50 times smaller would be est.
   0.05 %, and the Intel runs of tron resolve about 0.3 %." (Mark it as an estimate. Use your bound numbers for
   tron's AMD loss and for the Intel range of item 3. If you cannot bind both, drop this bullet.)
6. "NOT answered: what makes the AMD effect about 50 times larger, and whether both effects have one cause. For
   one cause: same program, same sign, the row loop, growth with the load, no effect under non-temporal stores on
   both CPUs. Against it: the Intel curve over 34 offsets is only partly the AMD curve (rank correlation 0.43; the
   two AMD scans agree at 0.99), and ordinary stores give no clear effect on the Intel CPU. One difference of the
   two cores that could matter is not tested (hypothesis): the first-level data cache has 8 ways of 4 KiB on the
   AMD core and 12 ways of 4 KiB on the Intel core."
7. "Limits: one machine of each CPU type. The AMD machine has the weakest memory system in the records. On the
   Intel CPU W at 64 has five starts, W at 0 and at 2,560 two each, the other offsets one. The like-for-like
   comparison was defined after the results were seen: the rule fixed before the run (a match to the AMD state
   with reading threads by both measures) was not met."

Sources:
- AMD kinds of load: run11 steps (pair value): read 6 groups +137.87 and +142.56 % (kvmini4.load2 in the same
  block +154.35 %), 5 groups +24.70 %, 4 groups +0.13 %; fill 3 groups +162.08 %, 4: +66.90 %, 5: +121.67 %,
  6: +52.48 %; copy 3 groups +78.64 %, 4: +102.46 %, 5: +81.51 %, 6: +54.37 %; nt 6 groups -0.40 %, 5: -1.04 %,
  4: -1.12 %; M1 of nt with 6 groups 1.77. The heading's "+54 to +170 %": lowest loaded AMD state with the delay
  that is compared (copy 6 groups, +54.37 %) to the highest scan value (read 6 groups, W 2,560, +170.09 %).
- Intel: run7 steps "F: copy 72, W 64 against 1088" (+0.73), "... repeat" (+0.76), "... second repeat" (+0.72),
  "J: scan copy 72, W 64 against 1088" (+0.78), "F: ... at the end" (+0.68); "F: copy 72, W 0" (+1.17), "J: scan
  ... W 0" (+1.18); "F: copy 72, W 2560" (+2.07), "J: scan ... W 2560" (+2.06); the two control steps (-0.03,
  -0.02); thread ranges from the field thr; row loop share = (s_row - f_row) / (s_visit - f_visit) for the steps
  with a visit difference above 100 ns (97 to 105 %). Part I: +0.03, +0.08, +0.32 %. run6 part B: read +0.10 and
  +0.14 %, fill +0.12 and +0.09 %, nt +0.22 and +0.13 %, copy +0.36 and +0.68 %; run7 part G: fill -0.11, +0.23 %,
  control -0.04 %, W 0 +0.03 %. run6 part E: 34 values -0.32 to +0.41 %; M1 3.16 to 3.28 there. Read load of the
  earlier test: run5 (+0.15 to +0.24 %).
- Like for like: Intel "F: copy 72 ..." M1 1.58 to 1.62 and M2 0.26; AMD run12 state C M1 1.44 to 1.47 and M2
  0.24 to 0.27 (run11 copy 4 groups: 1.45, 0.27). Ratios at the offsets 0, 64, 128, 512, 2,560, 2,688, 4,032:
  percent 84.6, 122.1, 55.0, 93.5, 45.8, 50.2, 93.0; time per visit (s_visit - f_visit) 36.9, 53.4, 24.5, 40.8,
  20.3, 22.3, 41.2. Intel differences +122 to +362 ns, AMD copy differences +4,977 to +7,868 ns.
- Correlations: scan-compare.json (amd_R~amd_C 0.991 / 0.987; amd_R~intel_C 0.332 / 0.429; amd_C~intel_C 0.330 /
  0.431; amd_R~amd_0 0.952 / 0.955; amd_R~tron 0.677 / 0.820).
- Cache geometry: Intel `delphi-3b35/look-20261204-0236-before-m4.txt` (level 1 Data: 48K, 12 ways, 64 sets);
  AMD: record row of 2026-12-04 01:16 (32 KiB, 8 ways, 64 sets).

### 2.5 Finding 3, changes

- Replace the counter bullet of update 6b (section 6.3) by this bullet and a small table:
  "In four load states the delay and a drop of the prefetch requests come together. The table gives the slow place
  against the fast place."

  | Load on the other cores | Visit time | Prefetch requests to memory | Demand reads from memory |
  | --- | --- | --- | --- |
  | none | 1.006 times | 1.00 times | 1.00 times |
  | threads that write with non-temporal stores | 1.004 | 0.995 | 1.014 |
  | reading threads | 2.35 | 0.61 | 1.96 |
  | threads that write with ordinary stores | 2.59 | 0.57 | 2.17 |

  "A heavy load without the delay (row 2 slows the visit 1.77 times at both places) shows no drop. This is an
  association in four states. It does not say why the requests are not issued."
  Sources: perf7 read-outs (c7n, p7n: 5,430 against 5,396 ns; requests to memory 160.4 against 160.6; demand
  fills from memory 64.5 against 64.3. c7a, p7a: 27,367 against 11,672 ns; 108.6 against 179.3; 95.6 against
  48.9), perf8 read-outs (c8n, p8n: 9,631 against 9,594 ns; `l2_pf_miss_l2_l3.all` 180.8 against 181.8;
  `ls_dmnd_fills_from_sys.dram_io_near` 36.9 against 36.4. c8f, p8f: 35,849 against 13,850 ns; 104.0 against
  183.2; 99.1 against 45.7).
- The bullet on the Intel CPU becomes: "Intel CPU: no capture. The counter access is closed there
  (kernel.perf_event_paranoid = 4). The state to capture is the copy load with W at 2,560 against 1,088."

### 2.7 Wrong predictions

Add to the paragraph of update 6: "A fifth failed in part: 'any heavy memory traffic gives the delay' (threads
that write with non-temporal stores give none). And one sentence of the earlier versions of this page held only
for the loads tried then: 'the Intel CPU shows no slow place'."

### 2.8 Open points and what waits for jhan

- Keep: the command `sudo sysctl -w kernel.perf_event_paranoid=1` on delphi-3b35 (back to 4 after it). New
  reason: the capture can now run in a state where the Intel CPU shows the effect.
- REMOVE the point on all 72 cores of the Intel socket. It is not needed: write streams loaded the Intel memory
  path from our own cores (the lab visit reached 3.3 to 4.3 times its time without load).
- Keep: a second AMD machine (andoria-11). New wording: "It would show whether the size of the AMD effect belongs
  to andoria-07, whose memory system is the weakest in the records."
- Keep: a machine with root on an AMD CPU for the prefetcher test.
- NEW: "Say whether you want the test of the cache-ways hypothesis: a lab copy with extra 4 KiB arrays on the
  Intel CPU, to see whether its effect grows toward the AMD size. est. 1 hour."
- Keep the "Decide" line.

## 3. Part 2, additions

### 3.1 Section 7 (item 5)

New subsections, in this order after the subsection on kvmini4.load2:
- "The lab copy kvmini4.load3: stream threads that can write". What it is (section 0, point 1), the usage line
  `[KV_STREAM=read|fill|nt|copy] kvmini4.load3 LAB-CPU-LIST STREAM-CPU-LIST [SLOW-W [FAST-W [PREFETCH-ROWS
  [MEMORY-ORDER]]]]`, the function `stream_thread()` of kvmini4_load3.c with its surrounding code (the record
  type `stream_t`, and the lines of `main()` that read KV_STREAM and print the rates). Checks at the desk (record
  row of 03:57): the compiled lab functions equal those of kvmini4.load2 apart from addresses (batch 568
  instructions, lookup 14, worker 140, run 67); all 4 modes run with check sum 492905.
- "Kinds of stream load on the AMD CPU (run11)": the table of all 23 steps (label, lab threads, stream threads
  and mode, visit with W at 1,088, pair value with standard error, range over the lab threads, M1, rate of a
  stream thread with lowest and highest, M2), the three expectations E1, E2, E3 of the row of 03:57 word for word
  and their outcome (E1 holds; E2 holds for fill and copy and fails for nt; E3 holds).
- "Scans under load on the AMD CPU (run12)": both scans as a table of 34 offsets (state R and state C side by
  side with the scan without stream threads of kvmini4-run1 and tron's scan), the two controls, and the
  correlation table of scan-compare.json. Sentence: under load the curve is the known curve, about 25 times
  larger (W 0: +169.53 % against +6.90 %).
- "The heavy-load tests on the Intel CPU (run6 and run7)": the rule of the row of 03:57 and the reading rule of
  the row of 04:02 word for word; tables of all 56 and all 60 steps; the verdicts: rule of 03:57: no Intel state
  matched the AMD state with reading threads (M1 2.20, M2 0.34) by both measures (nt: M1 3.28 and 4.30 with M2
  0.39 and 0.35; copy: M2 0.26 with M1 1.60), so reading (iii) applies; rule of 04:02: (a) holds, (b) is not
  decided (rank correlation 0.43 between the marks 0.3 and 0.6). Then the like-for-like table by stream mode
  with the note "defined after the results were seen":

  | Stream mode | AMD state | AMD M1 | AMD M2 | AMD pair value | Intel state | Intel M1 | Intel M2 | Intel pair value |
  | --- | --- | --- | --- | --- | --- | --- | --- | --- |
  | read | 6 groups, 12 lab + 24 stream | 2.20 | 0.34 | +138 to +154 % | 12 lab + 72 stream | 1.13 | 0.38 | +0.14 % |
  | fill | 3 groups, 6 + 12 | 2.72 | 0.19 | +162 % | 12 + 72 | 1.32 to 1.38 | 0.15 | -0.11 to +0.23 % |
  | copy | 4 groups, 8 + 16 | 1.45 | 0.27 | +102 % | 12 + 72 | 1.58 to 1.62 | 0.26 | +0.68 to +0.78 % |
  | nt | 6 groups, 12 + 24 | 1.77 | 0.25 | -0.40 % | 12 + 72 | 3.2 to 3.3 | 0.39 | -0.07 to +0.13 % |

  (Bind the cells from the JSON files. AMD fill 3 groups: M1 = 14,735.5 ns divided by the visit of 6 lab threads
  without stream threads. run11 has no such step, so use the 8-thread reference 5,415.6 ns and say so, or leave
  the cell empty.)
- Move here: Figure 2 of update 6 (loaded cache groups; GB/s for each reading thread) with its bullets "Own
  array", "Load", "Measured difference of the two machines". Reword the last one: the Intel memory path had room
  under READ streams. Under write streams it had none (lab visit 3.3 to 4.3 times).

### 3.2 Section 6 (item 4)

New subsection "Counters under two more kinds of load (perf8)": design and expectation of the row of 04:07 word
for word; for each of the 4 read-outs the lines: visit time, cycles, `ex_no_retire.load_not_complete`,
`l2_cache_req_stat.ls_rd_blk_c`, `l2_cache_req_stat.dc_hit_in_l2`, `ls_dmnd_fills_from_sys.*`,
`ls_hw_pf_dc_fills.*`, `ls_mab_alloc.*`, `ls_l1_d_tlb_miss.all`, `l2_pf_miss_l2_l3.*`, `l2_pf_hit_l2.all`; the
rates of the load program (nt: 24 threads, 7.11 GB/s each; fill: 12 threads, 6.74 GB/s each); the four-state
table of section 2.5; the outcome (both expectations hold). Note for the fill part: the slow place has 6 % more
stores per run (spin wait), so per visit the ratio of the prefetch requests is est. 0.60.

### 3.3 Hypotheses (replaces the two open readings (a) and (b) of update 6)

- H1 "The delay goes with prefetch requests that are not issued at the slow place": holds in the four measured
  states (association). Why they are not issued is not known.
- H2 "The size difference of the two CPUs comes from the first-level data cache (8 ways of 4 KiB on the AMD core,
  12 ways of 4 KiB on the Intel core)": not tested. Test: a lab copy with extra 4 KiB arrays on the Intel CPU.
- H3 "Both CPUs have one cause": open. For and against as in bullet 6 of finding 2.
- The five needs of the reviewer for a proved difference, with their state: (1) the Intel CPU in a load state
  that gives the delay on the AMD CPU: done for the copy mode by two measures, defined after the results;
  (2) a scan of the offsets there: done, 34 offsets; (3) a second AMD machine: open; (4) one named AMD part whose
  switch-off removes the delay: open; (5) the same part measured on the Intel CPU: open.

### 3.4 Loads of the new runs (section on machine loads)

- andoria-07: load average 0.10 before run11, 0.38 before run12, 1.79 before perf8 (from our own run12). No busy
  process of another account in the three looks. The 4 files of bcraig at 4,294,967,296 bytes before each block
  and at 04:18:37 UTC, when the machine was clean (no process of ours, 256 of 272 pages of 1 GiB free).
- delphi-3b35: before run6 load average 61.08 (the busy threads of the account disagg on socket 0), our 96 CPUs
  0.08 % busy, check verdict START OK. Before run7 load average 103 from our own run6, our 96 CPUs 0.04 % busy,
  START OK. After (04:11:48 UTC): no process of ours, load average 62.41, free pages of 1 GiB 208 and 256 as
  before. Lab and stream threads only on the CPUs 96-143 and 240-287; script and main thread on 72-74.

### 3.5 Record note

My record row of 04:05 had a slip in its text ("control -0.07... see table"). I removed these words in place a
minute later. The numbers of the row did not change.

## 4. When done

As section 5 of update6.md: trial copy, print check (part 1 on 2 pages), then the real page. In your final
message: the print check result, every pair of differing values, what did not fit on the two pages and where it
went, and the names of the figures and sections added.
