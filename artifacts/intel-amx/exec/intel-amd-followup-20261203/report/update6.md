# Update 6 of the report page (final wording of part 1, new record sections)

Written by the main session, 2026-12-04 about 03:45 UTC. Reader: the report worker.
Files: `report/report_text.py`, `report/gen_report.py`, page `results/intel-amd-followup-20261203/intel-amd-followup-report.html`.

## 0. Rules for this update

- Bind every number below to its source file through the generator (as the other numbers of part 1). When a
  bound value differs from the value written here, keep the bound value and tell me the pair in your final message.
- Part 1 must print on 2 US Letter pages (print_check.py), end with the rule "End of part 1", and quote the
  prompt above the Short version. Each prompt item stays the subtitle of its section.
- Plain English: one claim per sentence where it fits, short sentences, every term defined at first use or in
  "Words used here", every number with its unit. No project labels as plain words ("large form", "run9",
  "half A", "perf6" are labels: in part 1 say what was done; part 2 may give the label beside the plain words).
- A "build" is a compiled program, never a "file". Write "prompt N", never "ctx N".
- Remove every sentence of part 1 and part 2 that says the delay is "a property of the AMD system", "needs load
  on the third-level cache group", or "no effect at the same read rate, so ...". Where part 2 quotes a record row
  word for word, keep the quote and put the correction note beside it (as you did for the corrections row).
- Remove the four TODO-update-6 comments when their text is replaced.

## 1. New data since your last run (all recorded in README.md)

| What | Source | Record row (UTC) |
| --- | --- | --- |
| Matched-load test on the Intel machine | `results/.../delphi-3b35/hello/kvmini4-run5.txt` (reader `hello/kvmini4_pt_read.py`) | 03:13 (design, rules), 03:32 (my reading), 03:34 (rows of the Intel worker) |
| Reviewer of the reasoning (K5 wider than the data) | section 3 below (text) | workflow verify-rate-claims, agent review:logic |
| Counter block on andoria-07 with and without the reading threads | `results/.../andoria-07/perf/perf-c7a-*`, `perf-p7a-*`, `perf-c7n-*`, `perf-p7n-*` | 03:36 (design). The result row comes after this spec. I send it as "update 6b". Leave a place for it in part 2, section 6. |

Already in your data: run6 to run9 of the C program (`andoria-07/hello/kvmini4-run6.txt` to `-run9.txt`), the capture
of the C program with the reading threads (`andoria-07/perf/ibs-i6-L4.report.txt`, `ibs-i6-L4.json`, rows 03:15 and
03:20), tron split by CPU half (`andoria-07/tron-cap/by-half.txt`, row 03:05), the corrections row of 03:17.

## 2. Part 1, final content

Words to add to "Words used here":
- lab thread: a thread of the C program that repeats tron's attention visit.
- reading thread: a thread of the same C program (or of the memory read test membw) that reads 48 MiB of its own memory again and again. It makes memory traffic and nothing else.
- cache group: 8 cores of the AMD CPU that share one third-level cache of 32 MiB. A socket of andoria-07 has 12.
- loaded cache group: a cache group with 2 lab threads and 4 reading threads.
- CPU half: the first or the last 48 cores of a socket of andoria-07 (6 cache groups each).
- memory path: the way from the cores to the memory modules that all cores of a socket share.
- slow place, fast place: the softmax array W at offset 64 (slow in tron) and at offset 1,088 (fast in tron).
- memory read test (membw): a program whose threads only read memory. It gives GB/s for each thread.
- IBS: sampling of single instructions on the AMD CPU; a sample of a read says where the data came from and how long the read waited.

### 2.1 Short version (3 sentences)

1. A C program of 482 lines without tron code reproduces tron's delay on the AMD CPU: with the softmax array at one
   of tron's slow places a visit of one data block takes 30.1 us in place of 12.4 us (+143 %) while other cores of
   the socket read memory (item 5).
2. The captures show stored key rows (K rows) that arrive late from memory at the slow place, and no TLB miss
   (item 4), and why only the AMD CPU loses time is not answered: the delay needs a loaded memory path, and the
   Intel socket could not be loaded that far.
3. Your existing third sentence (lead3 + tail3: prefetch fix on the Intel CPU, AMX on).

Sources: run9, step "half A, 6 groups: 12 lab threads, 24 stream threads": visit 12,381 ns with W at 1,088,
difference +17,753.7 ns = +143.39 % (so 30,135 ns with W at 64).

### 2.2 Table "The answer for each item of your prompt"

- Row 1 (prefetch fix on Intel): keep your text.
- Row 2 (wording): keep.
- Row 3 (AMX on): keep.
- Row 4 (perf): "AMD CPU: done on tron and on the C program. The K rows arrive late from memory. TLB misses are
  equal and rare in tron and absent in the C program (finding 3). Intel CPU: not run, the counter access is closed
  there (waits for you)."
- Row 5 (hello-world): "Reproduced. One C program of 482 lines: +143 to +157 % for each visit when other cores of
  the socket read memory. The first program of 421 lines: +4.4 to +6.6 % as a mean of 24 threads, slow at tron's
  own places (finding 1)."
- Row 6 (why only on the AMD CPU): "NOT answered. Measured: the delay needs the softmax array of the thread at a
  slow place and a loaded memory path of the socket. The Intel CPU shows no slow place (-0.13 to +0.24 %), but its
  memory path was not at its limit in any run. Not known: whether the Intel CPU shows the delay at that limit, and
  which part of the AMD core makes the K rows late (finding 2)."

### 2.3 Finding 1 (item 5)

Heading: "Finding 1. A C program of 482 lines reproduces the delay on the AMD CPU: a visit takes 30.1 us against
12.4 us (+143 %) when other cores of the socket read memory, at tron's own slow places"

Figure 1, two panels.
- Left (new, dumbbell form: one row for each condition, one dot for W at the fast place and one for W at the slow
  place, the gap labeled in percent, direct value labels in us). Rows, all from run9, half A, 6 groups:
  1. "12 lab threads alone": 5,634 ns and +0.41 %.
  2. "with 24 reading threads on other cores of the same cache groups": 12,381 ns and +143.39 % (30,135 ns). Label the gap "+143 %".
  3. "the same, W at the fast place on both sides (control)": 12,319 ns and +0.31 %.
  4. "the same, with a prefetch request 8 rows ahead": 10,954 ns and +38.30 % (+4,194.9 ns in place of +17,753.7 ns). Label "76 % of the loss removed".
- Right: your Figure 1 as it is (offset curves of tron, kvmini4, kvhello), smaller.
- Takeaway line: "Only the row with the reading threads and the slow place is slow. A prefetch request removes 76 % of the loss."

Bullets:
- "The program (kvmini4.load, 482 lines) runs two kinds of threads. 12 lab threads repeat tron's attention visit: a
  row loop over 64 K rows with 16 dot products each, then the softmax step and the V sums with tron's exact memory
  accesses. 24 reading threads read their own memory again and again on other cores of the same cache groups."
- "With the softmax array W at offset 64 against 1,088 a visit takes +143 % and +147 % longer (two runs). The
  control with W at 1,088 on both sides gives +0.31 %. Without the reading threads the pair gives +0.41 %. The loss
  is in the row loop (+15.8 us of +17.8 us)."
- "It holds in the second CPU half (+137 %) and on the other socket (+157 % and +153 %). W at 2,560 is slow too
  (+145 %). W at 1,600 is not (+0.8 %)."
- "The first program (kvmini4, 421 lines, 24 lab threads, no reading threads) loses +4.4 to +6.6 % as a mean of
  all threads, and its curve over 32 offsets follows tron's (correlation 0.825, right panel). That mean is made of
  two groups: the 12 threads on the second CPU half lose +10.7 to +14.0 %, the other 12 lose nothing (-0.5 to -0.7 %)."
- "Limits: one AMD machine (andoria-07). The peak at 2,496 to 2,688 is in the C programs only."

Sources: run9 steps "half A, 6 groups ..." (first run and "repeat": +143.39 %, +146.57 %), "half B, 6 groups"
(+137.43 %), "socket 0, first 6 groups" (+157.09 %), "socket 0, last 6 groups" (+153.30 %), "W 2560" (+144.90 %),
"W 1600" (+0.79 %), row loop +15,799.4 ns of +17,753.7 ns; run6 usual list (half B +10.65, +14.02, +11.52 %; half A
-0.47, -0.60, -0.70 %: you computed +10.68, +14.04, +11.53 from the thread values, use one of the two and say which).

### 2.4 Finding 2 (the question behind the items)

Heading: "Finding 2. Why only the AMD CPU loses time is not answered. On the AMD CPU the delay needs a loaded memory
path (4 loaded cache groups: -0.0 %, 5: +23 %, 6: +143 %). The Intel CPU shows no slow place (-0.13 to +0.24 %),
and its memory path was not at its limit"

Figure 2 replaces the query-row figure in part 1 (move the old Figure 2 to part 2, section 7). Two panels.
- Left: AMD, visit difference (W at 64 against 1,088) against the number of loaded cache groups. Values of run9:
  0 groups loaded (12 lab threads alone) +0.41 %; 1: -1.18 %; 2: -1.18 %; 3: -0.77 %; 4: -0.03 %; 5: +23.00 %;
  6: +143.39 % and +146.57 %; all 12: +48.35 % in the first CPU half and -0.72 % in the second. Label the step
  between 4 and 5.
- Right: memory read test, GB/s for each reading thread against the number of reading threads. AMD, one CPU half
  alone (run6): 12 threads 23.94 and 24.60; 24 threads 9.99 and 10.09; 48 threads 4.58 and 4.47. Intel
  (delphi-3b35/hello/kvmini4-run5.txt): 24 threads 12.43; 48 threads 10.75; beside the lab threads 24 cores 12.49
  and 36 cores 12.42.
- Takeaway line: "The AMD delay starts between 4 and 5 loaded cache groups. One AMD thread reads less when more
  threads read. One Intel core keeps its rate."

Bullets:
- "Own array: a thread is slow only when its own softmax array is at a slow place. When only the arrays of one CPU
  half move, only that half loses time (+9.3 and +10.8 %)."
- "Load: with 1 to 12 busy threads no layout loses time (-0.5 to +0.4 %), also with 8 busy cores in one cache group.
  12 lab threads with 6, 12 and 24 reading threads in their cache groups lose +1.1 %, +110 % and +145 to +150 %."
- "Intel CPU, same builds: 12 or 24 lab threads with up to 72 reading threads, 17 pairs: -0.13 to +0.24 %. The rule
  fixed before the run asked for a lab visit that the load slows 1.5 times. The Intel run reached 1.13 to 1.40
  times, the AMD run 2.2 times. So by the rule the load was not matched."
- "Measured difference of the two machines: one AMD thread reads 24 GB/s when 12 threads of a CPU half read, and 10
  GB/s when 24 read. One Intel core reads 12.4 GB/s whether 24 or 36 cores read (up to 470 GB/s in all). The Intel
  memory path had room. The AMD memory path had none."
- "Two readings stay open. (a) The Intel core does not make K rows late at a slow place. (b) It does, and this
  costs no time while its memory path has room. Tests that decide: the capture on the Intel CPU (needs your
  command), the Intel socket with all 72 cores busy (24 of them are not ours), single AMD prefetchers switched off
  (needs root on an AMD machine)."

Sources: run8 part 1 (only half B moves: +9.26, +10.75 %), run6 small layouts (1 thread -0.34 and +0.04 %; 2 threads
+0.15, +0.14 %; 8 threads in one cache group +0.26, +0.21 %; 12 threads +0.06 to +0.29 %; 12 lab threads alone in
run9 +0.41 %), run8 part 2 (6 reading threads +1.12 %, 12: +110.21 %, 24: +145.03 and +149.99 %; visit 12,541 ns
against 5,7xx ns without load = 2.2 times: compute it from the files), Intel run5 (17 pair values; load factors
1.133, 1.156, 1.320, 1.396; stream totals 299.8, 447.2, 310.2, 469.6 GB/s).

### 2.5 Finding 3 (item 4)

Heading: "Finding 3. The captures on the AMD CPU show K rows that arrive late from memory, not a page-map delay: in
the C program a K-row read waits 383 cycles at the slow place against 60 cycles, and 0 of 246,302 K-row samples
missed the TLB"

Figure 3 (dumbbell form, slow against fast place, two measures side by side: share of K-row reads that missed the
first-level cache, and cycles that a K-row read waits). Rows:
1. tron (capture of 2026-12-04 01:0x UTC): your values (6.5 to 6.6 % against 1.6 to 1.7 %); wait 13.6 to 18.0 against 5.2 to 9.9 cycles (by-half.txt).
2. C program with the reading threads: 23.99 and 24.01 % against 8.65 and 8.64 %; wait 383.3 and 383.7 against 60.3 and 58.9 cycles.
3. C program without the reading threads: 1.71 % against 1.84 %; wait 4.2 against 4.4 cycles.
4. Keep the gray mark of the 4 KiB page run if it fits.
Takeaway line: "The K rows are late at the slow place when the memory path is loaded. The TLB miss share is zero or too small to see."

Bullets:
- "You expected a TLB miss. The captures do not show one. In tron the K-row reads missed the first-level TLB in
  {kc_a_slow_tlb} of the samples at the slow place against {kc_a_fast_tlb} at the fast place. In the C program
  with the reading threads 0 of 246,302 K-row samples missed it. The K rows lie on 1 GiB pages, and with 4 KiB
  pages the delay is gone."
- "What the captures show: the K rows are not in the first-level cache when the loop reads them. tron: 6.5 to 6.6 %
  of the K-row reads against 1.6 to 1.7 %, in both CPU halves. C program with the reading threads: 24.0 % against
  8.6 %. In 95 to 97 % of these misses the line was already on its way, so the hardware prefetch started too late."
- "Without the reading threads the K rows are in time at both places (1.7 % against 1.8 %). The stores into the
  small arrays still miss the first-level cache twice as often at the slow place (16.9 % against 8.3 %). So the
  place changes the cache state at any load, and the load decides whether the K rows get late."
- "A step of 4 KiB can matter without the TLB: one way of the first-level data cache of this CPU covers 4 KiB (64
  sets of 64 bytes), so two addresses 4 KiB apart share a set. This is a fact of the cache, not a proved cause."
- "Intel CPU: no capture. The counter access is closed there (kernel.perf_event_paranoid = 4)."

Sources: ibs-i6-L4.report.txt (K-row loads: slow1, slow2, fast1, fast2, noload-slow, noload-fast; stores (not kv):
16.50, 16.38 % against 7.99, 8.14 % with the load, 16.88 % against 8.25 % without; noMAB 95.0 to 96.8 %; L1TLB 0.0000 %
in all K rows: 61,840 + 61,504 + 61,282 + 61,676 = 246,302 samples), by-half.txt, cache geometry section of part 2.

### 2.6 Finding 4 (items 1 and 3)

Keep your text and Figure 4 if it fits on the two pages. If space is short, drop the figure from part 1 (part 2
has it) and keep the heading with its numbers and the three bullets.

### 2.7 Wrong predictions (one compact paragraph)

Keep your sentences and add:
"Four predictions on the load failed: 'the second CPU half alone still shows the delay' (12 threads: +0.21 and
+0.06 %), 'reading threads in the other CPU half bring the delay' (+0.2 to +2.2 %), '1 lab thread with 7 reading
threads in its cache group shows it' (-0.52 %), and 'the delay grows with the number of loaded cache groups' (all
12 groups: +48 % and -0.7 %). Two of my earlier sentences were wrong or too wide: 'the delay needs load on the
cache group', and 'the delay is a property of the AMD system'. A reviewer found both."

### 2.8 Open points and what waits for jhan (compact list)

- Run `sudo sysctl -w kernel.perf_event_paranoid=1` on delphi-3b35 for the capture on the Intel CPU (back to 4 after it).
- Say whether one Intel run may use all 72 cores of socket 1 of delphi-3b35. The CPUs 72-95 are not ours.
- Say whether the C program may run on a second AMD machine (andoria-11). It would show whether the split of the CPU halves belongs to andoria-07.
- Name a machine with root on an AMD CPU for the prefetcher test, or say that this test is not wanted.
- Decide: the machine rule for andoria-07, the files left on the test machines, the republishing of the old page, and two more runs (corrected address arithmetic of the draft fix, arrays of the AMX code path moved). Part 2, section 11.

## 3. Part 2

### 3.1 Section 7 (item 5)

- New subsection at the top: "The single program kvmini4.load: lab threads and reading threads in one program".
  - What it is: `hello/kvmini4_load.c` (482 lines), binary `kvmini4.load` (sha256 142dc09d3e829291), usage
    `kvmini4.load LAB-CPU-LIST STREAM-CPU-LIST [SLOW-W [FAST-W [PREFETCH-ROWS [MEMORY-ORDER]]]]`.
  - The command of the headline run, word for word:
    `kvmini4.load 98-99,106-107,114-115,122-123,130-131,138-139 100-103,108-111,116-119,124-127,132-135,140-143`
  - Build line: `gcc -O2 -pthread -mavx512f -mavx512bw -mavx512dq -mavx512vl -mavx512bf16 -mfma kvmini4_load.c -o kvmini4.load -lm`.
  - Show the function `stream_thread()` of `kvmini4_load.c` with its surrounding code (the place in `main()` that
    starts the reading threads and waits for them), as you show `batch()` of kvmini4.c.
  - Compiled code check: the function `batch` of kvmini4.load differs from kvmini4 only in the address of the call to `expf@plt` (record row of 03:17 to 03:22).
  - Table of all 19 steps of run9 (you have `table_pt`): label, lab threads, reading threads, visit with W at 1,088, difference in ns and %, range over the threads.
- "What the delay needs": the corrected list (replaces rows_n). Rows:
  1. "The thread's own softmax array at a slow place": run8 part 1 (only half B moves: +9.26, +10.75 %; only half A moves: +0.41, +0.50 %).
  2. "Many cores of the socket that read memory": 1 to 12 busy threads nothing; 24 lab threads: second CPU half +10.7 to +14.0 %; 5 loaded cache groups +23 %, 6: +143 to +147 %; all 12: +48 % and -0.7 %.
  3. "Reading threads in the lab thread's own cache groups": in the other CPU half they give +0.2 to +2.2 % (run7); in the same groups +125 to +150 % (run7, run8).
  4. "K rows from memory, on 1 GiB pages": your existing row.
  5. "4 or more query rows at the default pair": your existing row with the reviewer's limit: with W at 0 the build with 2 query rows loses +3.01 % (kvmini4-run4.txt), so the border between 2 and 4 query rows comes from the choice of the pair.
- Keep the query-row series, the rate tests and the Intel mirror, each with the limit sentences of section 3.3.
- New subsection "The matched-load test on the Intel CPU" with the table of the 19 steps (label, query rows, lab
  threads, reading threads, visit with W at 1,088, load factor, pair difference with its standard error, GB/s for
  each reading thread), the rules of the row of 03:13 word for word, and the verdict of the row of 03:32. Add the
  observation of that row: under the heaviest load the three slow places read +0.15 to +0.24 % and the control
  reads -0.03 %; inside the "no effect" range; a small effect of the AMD kind is not excluded.

### 3.2 Section 6 (item 4)

- New subsection "The capture of the C program with the reading threads" (rows 03:15, 03:20): the full table of
  `ibs-i6-L4.report.txt` (K-row loads, V-row loads, other loads, stores; by block of 16 rows; by row inside its 4
  KiB page), and these read-outs in sentences: the first K row of every 4 KiB page misses most at both places
  (32 % and 583 cycles against 19 to 20 % and 293 to 302 cycles); at the fast place the later blocks are nearly in
  time (5.6 to 7.6 %, 19 to 28 cycles), at the slow place every block is late (23.3 to 24.7 %, 361 to 401 cycles).
- New subsection "tron split by CPU half" (by-half.txt, row 03:05).
- A place for "Counters with and without the reading threads" (update 6b).
- The TLB answer keeps its three pieces (capture on tron, positive control, page-size test) and gets the fourth: 0
  of 246,302 samples in the C program with the reading threads.

### 3.3 The reviewer of the reasoning: limits that must stand beside the Intel results (section 7 and section 9)

Put these sentences beside the matched-rate test and the Intel mirror (they come from the reviewer "review:logic",
all numbers recomputed by it from the output files):
- The matched-rate test matched the row loop time of one thread. It did not match the load. So it excludes two
  reasons for the Intel result (the lower rate of one Intel thread, and the build). It does not show that the
  cause lies in the AMD CPU.
- The AMD values of that test are means of 24 threads. With 16 query rows the mean is made of -0.5 % (first CPU
  half) and +10 to +14 % (second CPU half). For 8 and 4 query rows no value for each thread is stored.
- "At higher rates" rests on the build with 4 query rows alone. The builds with 2 and 1 query rows are no valid
  probes at the default pair.
- With 4 threads in each cache group the busy work leaves 27 to 29 % of the delay at 2.3 times the row loop time.
  "Gone at the Intel rate" holds for 2 threads in each cache group only.
- The zero point of a pair is about -0.1 % on both machines (control pairs).
- 44 of the 48 Intel CPUs run at 2.70 GHz and 4 at about 4.0 GHz. kvmini4 prints thread means.
- Withdrawn sentences of the record (rows of 02:30 and 02:39 UTC): "the effect is a matter of the read rate of the
  K rows against the memory supply" and "the effect needs a high read rate of the K rows AND the AMD system".
  Supported wording: "at a fixed number of query rows and with 24 threads the delay falls when the time for each K
  row grows".

### 3.4 Hypotheses (section 6 or 7, clearly labeled, not in part 1 beyond the two open readings)

"Which part of the AMD core makes the K rows late is not known. Three readings fit the stored data, and the data
does not separate them:
- Reading 1 (prefetch lead): at the slow place the extra store misses into the small arrays disturb the hardware
  prefetch of the K rows, so the prefetch runs a shorter distance ahead. With a fast memory path a short distance is
  enough. When the memory path is loaded, a line takes longer than that distance, and every K row arrives late. For
  it: the store misses differ at any load, the K rows are late only with load, and a software prefetch request 8
  rows ahead removes 76 to 77 %.
- Reading 2 (size of the small arrays): S, Q and W have 256 bytes for each query row, so fewer query rows mean fewer
  lines written.
- Reading 3 (first-level cache with 8 ways): with 16 query rows S, Q and W take 3 of the 8 ways of every set. The
  Intel CPU has 12 ways.
Tests that separate them: single AMD prefetchers switched off (MSR C000_0108, needs root); the store-miss read-out
on the Intel CPU (needs the counters); a split build with 16 query rows in the row loop and a softmax over 2 rows."

### 3.5 Section 8 (machine load): add

- andoria-07, block perf7 (03:36 UTC): load average 0.00 before, no busy process of another account, the 4 files of bcraig at 4,294,967,296 bytes.
- delphi-3b35, matched-load test: load average 63.06 before; socket 0 42.5 % busy by the account disagg; socket 1 0.1 %; our CPUs 0.0 %; after: 88.59 (our own run).

### 3.6 Section 9 (wrong predictions and errors): add the four load predictions of 2.7 with their rows (03:05,
03:09, 03:12, 03:22), and the two withdrawn sentences of 3.3.

### 3.7 Section 10 (what was not run): add

- The Intel socket at the limit of its memory path (needs all 72 cores of socket 1; the CPUs 72-95 are not ours).
- The C program on a second AMD machine.
- The capture on the Intel CPU.
- The lab copy with one value for each thread, built with 8 and with 4 query rows.
- The C program with its K and V rows on the memory of the other socket (a test of "latency alone").
- The prefetcher switches of the AMD CPU.

## 4. Other fixes

- `kvmini4.c` header: the line "kvmini4 ITSELF HAS NOT BEEN MEASURED on the AMD machine yet" is outdated. Do not
  edit the source (its binary hash is recorded). Say beside the code excerpt that the line is outdated.
- Report the three generator differences of your last message in section 9 (correlation 0.49 against the
  predicted 0.9; +10.68 against +10.65; the control value +8.05 %).

## 5. When done

Run the generator, print_check.py (part 1 on 2 pages), look at the page (screenshot of part 1), and send me: the
print check result, every bound value that differs from this spec, and what you could not fit.

## 6. Update 6b (03:45 UTC): two more blocks and three reviewers. This section overrides sections 2 and 3 where they differ.

### 6.1 New data

| What | Source | Record row (UTC) |
| --- | --- | --- |
| run10: the single program with a clean frame (kvmini4.load2) against the first frame, one block | `andoria-07/hello/kvmini4-run10.txt` (reader `hello/kvmini4_pt_read.py`) | 03:40 (reviewer finding, design, rule), 03:42 (result) |
| perf7: CPU counters of the lab program with and without the reading threads | `andoria-07/perf/perf-c7a-L4.txt`, `perf-p7a-L4.txt`, `perf-c7n-L4.txt`, `perf-p7n-L4.txt` (and the `.json` beside them) | 03:36 (design, expectation), 03:42 (result) |
| Reviewers: capture (review:perf), mechanism (review:mechanism, verified), code (review:code) | sections 6.5 to 6.7 below | workflows verify-followup-claims and verify-rate-claims |

### 6.2 The program to show is now kvmini4_load2.c (489 lines), binary kvmini4.load2 (sha256 6ee0c2ba6d2e4f64)

Why: a reviewer of the code found that the 72-byte thread records of kvmini4 and of all its lab copies lie side by
side, so the store of one thread's block position hits a cache line that the next thread reads in every visit.
kvmini4_load2.c gives every record two cache lines of its own. The compiled `batch` function has the same 570
instructions. run10 ran both frames in one block.

Part 1 uses the clean frame for the headline (replace the run9 values of sections 2.1, 2.2, 2.3):
- Short version, sentence 1: "A C program of 489 lines without tron code reproduces tron's delay on the AMD CPU:
  with the softmax array at one of tron's slow places a visit of one data block takes 29.0 us in place of 11.8 us
  (+145 %) while other cores of the socket read memory (item 5)."
- Short version, sentence 2: "The captures show stored key rows (K rows) that are not yet in the first-level cache
  when the loop reads them at the slow place, and no TLB miss at these reads (item 4), and why only the AMD CPU
  loses time is not answered: the delay needs a loaded memory path, and the Intel socket could not be loaded that far."
- Answer row 5: "Reproduced. One C program of 489 lines: +136 to +157 % for each visit when other cores of the
  socket read memory. The first program of 421 lines: +4.4 to +6.6 % as a mean of 24 threads, slow at tron's own
  places (finding 1)."
- Finding 1 heading: "Finding 1. A C program of 489 lines reproduces the delay on the AMD CPU: a visit takes 29.0 us
  against 11.8 us (+145 %) when other cores of the socket read memory, at tron's own slow places"
- Figure 1, left panel, rows from run10, clean frame:
  1. "12 lab threads alone": 5,453 ns and +0.09 %.
  2. "with 24 reading threads on other cores of the same cache groups": 11,842 ns and +144.78 % (28,987 ns); repeat +149.50 %.
  3. "the same, W at the fast place on both sides (control)": 11,880 ns and -0.08 %.
  4. "the same, with a prefetch request 8 rows ahead": 10,498 ns and +37.58 % (+3,944.6 ns in place of +17,144.9 ns: 77 % of the loss removed).
- Finding 1 bullets:
  - "The program (kvmini4_load2.c, 489 lines) runs two kinds of threads. 12 lab threads repeat tron's attention
    visit: a row loop over 64 K rows with 16 dot products each, then the softmax step and the V sums with tron's
    exact memory accesses. 24 reading threads read their own memory again and again on other cores of the same
    cache groups."
  - "With the softmax array W at offset 64 against 1,088 a visit takes +145 % and +150 % longer (two runs). The
    control with W at 1,088 on both sides gives -0.08 %. Without the reading threads the pair gives +0.09 %. The loss
    is in the row loop (+15.3 us of +17.1 us)."
  - "It holds in the second CPU half (+136 %) and, with the first form of the program, on the other socket (+157 %
    and +153 %). W at 2,560 is slow too (+145 %). W at 1,600 is not (+0.8 %)."
  - "Without reading threads, 24 lab threads lose +6.6 % as a mean of all threads (first program: +4.4 to +6.6 %),
    and the curve over 32 offsets follows tron's (correlation 0.825, right panel). That mean is made of two groups:
    the 12 threads on the second CPU half lose +13.7 and +13.9 %, the other 12 lose nothing (-0.7 and -0.8 %)."
  - "Limits: one AMD machine (andoria-07). The peak at 2,496 to 2,688 is in the C programs only."
- Finding 2 heading and left panel of Figure 2: keep the run9 series (first form of the program: 1, 2, 3, 4, 5, 6 and
  12 loaded cache groups) and add the clean-frame values of run10 as a second mark: 4 groups -0.34 %, 5 groups
  +24.85 %, 6 groups +144.78 and +149.50 %. Heading: "(4 loaded cache groups: -0.3 %, 5: +25 %, 6: +145 %)".
- Part 2, section 7: a table of all 14 runs of run10 (both frames), the rule of the row of 03:40 and its verdict, the
  build line with `kvmini4_load2.c`, the command of the headline run with `kvmini4.load2`, and the code excerpts
  from `kvmini4_load2.c` (the record `worker_t`, `stream_thread()`, the place in `main()` that starts the threads).
  Say in one sentence that the runs before run10 used the first frame, and that run10 shows equal results for both.

### 6.3 perf7 in part 1 (finding 3): one more bullet, placed after the bullet "What the captures show"

"The counters of the same layout say how the rows get late. At the slow place the hardware prefetchers send fewer
requests to memory (109 against 179 for each 1,000 stores, est. 35 % fewer for each visit), and demand reads fetch
47 % of the lines from memory in place of 21 %. Without the reading threads both places are equal (160 against 161
requests, 29 % at both places). So the prefetch requests are not sent. They are not sent and served late."

Replace the earlier sentence "In 95 to 97 % of these misses the line was already on its way, so the hardware
prefetch started too late" by: "A late K-row read waits about as long as the read of the first row of a visit
(1,598 cycles against 1,508 to 1,552 cycles for a miss in the first block), so for these rows the hardware prefetch
gives no lead." (source: ibs-i6-L4.report.txt, column lat, rows slow1, slow2 and block 0.)

### 6.4 perf7 in part 2, section 6: new subsection "Counters with and without the reading threads"

- The four read-out tables (c7a, p7a, c7n, p7n), and the basis sentence of the row of 03:42: under the load the lab
  program has 7.3 % more stores for each run at the slow place (spin wait), so a ratio for each visit is the printed
  ratio times 1.073 (est.).
- A compact table "lines from memory for each 1,000 stores": prefetch requests to memory (all classes; L2 burst, L2
  stream, L1 stream), demand fills from memory, their sum, share fetched by a demand read; columns: with the load
  slow and fast, without the load slow and fast. Values: 108.6 / 179.3 / 160.4 / 160.6; 53.6 / 92.0 / 82.4 / 82.3;
  26.6 / 47.1 / 69.9 / 68.7; 20.9 / 36.5 / 4.4 / 4.5; 95.6 / 48.9 / 64.5 / 64.3; share 47 % / 21 % / 29 % / 29 %.
- What differs without the load (the place alone): L2 up/down requests that find the line in the second-level
  cache 21.7 against 5.5; L1 stride 16.8 against 11.7; demand fills from the second-level cache 139.9 against 108.4.
- Limits (word for word from the row): an observation, not a proof of the cause; class names from the event list
  of Linux perf; one machine; the ratios for each visit are estimates.

### 6.5 Hypotheses (replaces section 3.4)

"Which part of the AMD core is the cause is not known. What is measured: with a loaded memory path and the softmax
array at a slow place, the hardware prefetchers send about 35 to 40 % fewer requests to memory (classes L2 burst,
L2 stream, L1 stream), and for a share of the K rows the prefetch gives no lead. Not measured: why the requests
are not sent. Readings that the data does not separate:
- Reading 1: the store misses into the small arrays at the slow place train other prefetcher classes (L2 up/down,
  L1 stride, L1 region), and these take the place of the stream of the K rows. Against a direct effect: the same
  store misses occur without any delay on threads without load, and they lie outside the row loop. So only a state
  that lasts through the row loop fits.
- Reading 2: a throttle of the prefetchers under load. For it: the delay has a lower and an upper limit of load.
  The vendor texts state no throttle.
- Reading 3 (size of the small arrays) and reading 4 (first-level cache with 8 ways): as in section 3.4.
What the first reading does not explain: the load range, the difference of the two CPU halves, the offset rule, and
the Intel result. Tests that separate them: single AMD prefetchers switched off (MSR C000_0108, needs root), one
bit at a time, in the layout with the reading threads, with absolute visit times and the control pair."

A proved difference between the two systems needs five things (reviewer of the mechanism; put the list in part 2,
section 10): (1) the Intel CPU in a load state that gives the delay on the AMD CPU; (2) a scan of all offsets in
that state; (3) a second AMD machine; (4) one named AMD part whose switch-off removes the delay while the fast place
keeps its time; (5) a measurement of the same part on the Intel CPU. The runs so far give (1) in part. Nothing
gives (4) and (5).

### 6.6 Limits from the reviewers, to place beside the texts they concern (part 2 unless marked)

Capture on tron (review:perf, 52 numbers recomputed, 0 mismatches, no claim refuted):
- The capture does not close the time sum. Inside the kernel function the difference is in the K-row reads. Most of
  the extra thread time is wait for other workers (a poll loop of tron::self_attention grows 1.81 times). The record
  names neither.
- A small TLB difference exists at stores: stores of the kernel function miss the first-level TLB in 80 of 64,588
  samples (0.124 %) at the slow place against 48 of 68,417 (0.070 %). Its cost rules it out as the cause (est.
  3,600 times smaller than the difference of the cache-miss wait). Keep one sentence of it in part 1, finding 3.
- Part 1 wording of the TLB answer: "no TLB miss at the measured reads of the K rows". The instruction TLB and the
  page handling of the prefetchers were not measured.
- In tron 60 % of the late K-row reads of the later blocks come from the third-level cache or from another core of
  the cache group (wait about 40 cycles), and 24 % from memory. By summed wait the reads from memory carry est. 74 to
  82 % of the extra wait. In the C program 91 % come from memory. So "late from memory" holds for the C program; for
  tron write "from the third-level cache and from memory".
- Supporting checks to add: the K-row miss share is higher at the slow place on 127 of 127 CPUs; 82 % of all extra
  first-level-miss samples of the worker threads are K-row reads; a third fast run (the smoke run) agrees.
- The decode rate of the capture (77.03, 77.04 against 79.55, 79.60 tokens/s for each user, -3.19 %) is the rate of
  the generated tokens 896 to 1,024; over all generated tokens it is -2.63 %.
- kvhello and tron move different arrays: the tron build moves the score array and the query array together (512
  against 2,304); the C programs move W. So the C program is a model of the K-row effect, not a copy of tron's placement.

Mechanism (review:mechanism; finding F01 confirmed by its verifier):
- "The delay needs K rows from memory" is not tested apart from the load: the runs with 8 and 32 MiB for each
  thread have no memory load at all.
- "The delay needs 1 GiB pages" holds as: with 4 KiB pages the common slow offsets are gone at 24 threads. No
  page-size run exists with the reading threads. 2 MiB pages alone were not tested.
- The rule "1.5 times" of the Intel matched-load test is not a sufficient mark of the AMD load state: the AMD CPU
  shows no delay at 2.1 times with 1 to 4 loaded cache groups. That test used 3 offsets taken from the AMD scan; a
  slow place of the Intel CPU could lie elsewhere. Read "no effect" as "no effect under the loads that were tried".
- The late K rows are spread evenly over rows 8 to 63 of a visit; there is no peak at the 4 KiB steps of the K
  block. So "the stream prefetch stops at a 4 KiB step" is not supported.
- Excluded for the time loss: the TLB; the core frequency (all 24 lab CPUs read 3.70 GHz); the memory slice and the
  thread number (run6); a stall of a load behind a store with equal low address bits (the row loop does not access
  W, and the same addresses give no loss without load).

Code (review:code; every number of the claims recomputed, no fault found that could make the offset effect):
- The spread between process starts is larger than the printed standard error: 18 runs of the default pair on the
  same 24 CPUs give +4.39 to +6.81 % (standard deviation 0.69 %), the mean printed standard error is 0.19 %. Give
  ranges over runs where a value carries a claim.
- In the scan of 32 offsets the page of W changes at offset 1,600 (offsets from 1,600 on put W one page lower than
  the reference 1,088). The second peak (2,560, 2,688) lies in that group. The default pair (64 against 1,088) is
  not touched by this.
- The zero point of a pair is about -0.1 % (control pairs on both machines).

### 6.7 Part 1, wrong predictions: add one sentence

"A reviewer of the code found that the thread records of the first program share cache lines; the clean program
gives the same result (+145 and +150 % against +141 and +146 % in one block)."

### 6.8 Section 8 (machine load): add run10

andoria-07, run10 (03:41:02 UTC): load average 13.23 before (our own block perf7 had ended 14 s earlier), no busy
process of another account, the 4 files of bcraig at 4,294,967,296 bytes.
