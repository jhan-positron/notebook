# Update 7b of the report page (two control runs of 04:28 UTC; the size wording of update 7 changes)

Written by the main session, 2026-12-04 about 04:40 UTC. Reader: the report worker.
This file OVERRIDES update7.md wherever the two differ. What it does not name stays as update7.md says.

## 0. What happened

Record rows in README.md (UTC): 04:28 (design with the expectations Ea to Ef), 04:34 (result of the Intel control
run), 04:34 (result of the AMD control run13). Read them first.

1. Intel control run (run8, 16 steps, 12 lab threads, 72 threads that copy memory):
   - WITHOUT stream threads the pairs give nothing: W 64 +0.03 and -0.02 %, W 0 +0.03 %, W 2,560 -0.03 %,
     control -0.10 %. So the Intel effect comes with the load.
   - Under the copy load W 2,560 against 1,088 gives +2.03 and +2.06 % again (+364 and +367 ns for each visit).
   - The pair SWAPPED (W 1,088 against 2,560) gives -1.81 %. 11 of the 12 lab threads give -1.35 to -2.68 %
     (mean -2.01 %), the thread on CPU 104 gives +0.44 %. The sign turns, so the effect belongs to the place.
   - With a PREFETCH REQUEST 8 rows ahead the effect is gone: W 2,560 -0.00 and -0.15 %, W 0 +0.11 %, W 64 -0.16 %,
     control -0.05 %. The request also shortens the visit under the load with W at 1,088 on both sides: 15,832 ns
     against 17,566 ns (9.9 % less).
2. AMD control run (run13, 15 steps, the copy state of run12: 8 lab and 16 copy threads in 4 cache groups):
   - W 2,560 against 1,088: +107.69 and +101.78 % (+8,518 and +8,008 ns); W 64: +113.22 % (+8,859 ns).
   - Pair swapped: -52.33 %.
   - With the prefetch request: W 2,560 +12.98 and +11.04 % (88 to 89 % less), W 64 +22.97 % (80 % less),
     W 0 +26.34 %, control -0.08 %. Visit with W at 1,088 on both sides: 7,294 ns against 7,890 ns (7.6 % less).
   - Without stream threads: W 64 +0.20 and +0.22 %, W 2,560 +0.05 %.
3. The size ratio of update 7 ("about 50 times", "46 to 122 times", "20 to 53 times") was read at seven offsets
   that I chose, and it mixed percent and time. Computed over the full scans (the 34 offsets of run12 state C and
   of run7 part J) it reads:

   | Measure | AMD CPU, copy load | Intel CPU, copy load | Ratio |
   | --- | --- | --- | --- |
   | Largest loss for each visit, in time | +7.9 us (scan, W 0); +8.0 to +8.9 us (run13, W 2,560 and W 64) | +0.36 to +0.37 us (W 2,560, four starts) | 21 to 24 times |
   | The same, in percent of the visit | +99.8 % (scan, W 0); +102 to +113 % (run13) | +2.03 to +2.07 % | 48 to 55 times |
   | Mean over the 34 offsets, in time | +1.86 us | +0.16 us | 11 times |
   | Mean over the 34 offsets, in percent | +23.7 % | +0.91 % | 26 times |
   | At the 8 offsets where the AMD CPU loses more than 40 %, in time | +3.7 to +7.9 us | +0.04 to +0.36 us | 20 to 87 times |

   The percent ratios are about 2.2 times the time ratios, because the Intel visit under the load (17.6 us) is
   about 2.2 times the AMD visit (7.9 us). The plain statement for part 1 is: "about 20 times smaller at its
   largest, in time for each visit". Do not print "about 50 times" as the size ratio anywhere.

## 1. New data files

| What | File (under `results/intel-amd-followup-20261203/`) | Tool |
| --- | --- | --- |
| Intel control run, 16 steps | `delphi-3b35/hello/kvmini4-run8.txt`, `.json`, `.table.txt` | `hello/load3_read.py` |
| AMD control run, 15 steps | `andoria-07/hello/kvmini4-run13.txt`, `.json`, `.table.txt` | `hello/load3_read.py` |
| Start check and looks | `delphi-3b35/our-cpus-check-20261204-0428-before-m8.txt`, `delphi-3b35/look-after-m8.txt`, `andoria-07/look-and-start-run13.txt`, `andoria-07/look-after-run13.txt` | - |
| Scripts | `hello/kvmini4-3b35-8.sh` (block m8 of `icap/h3b35.sh`), `hello/kvmini4-a07-13.sh` | - |

## 2. Part 1, changes against update7.md

### 2.1 Short version

Sentence 2 becomes: "The same program shows the same kind of delay on the Intel CPU, about 20 times smaller (at
most +0.37 us for each visit under the heaviest copy load, against +7.9 to +8.9 us on the AMD CPU in the same
mode), and a prefetch request in software removes it on both CPUs, so the two CPUs differ in the size of the
effect and not in its kind, and what makes it so much larger on the AMD CPU is not named."
If it is too long, cut the clause "so the two CPUs differ in the size of the effect and not in its kind".

### 2.2 Answer table

- Row 1 (prefetch fix on the Intel CPU): keep your text on tron. Add: "In the C program the request does not
  cost time on the Intel CPU either. Under a copy load it shortens the visit by 9.9 % (15.8 us against 17.6 us)
  and removes the place effect (finding 2). That is the C program, not tron."
- Row 6: "Answered in part. It is NOT only on the AMD CPU. Under a copy load the Intel CPU shows the same kind
  of delay in the same program: up to +2.1 % (+0.37 us for each visit), all of it in the row loop, none without
  the load, and a prefetch request in software removes it. The AMD CPU loses +7.9 to +8.9 us in the same mode,
  about 20 times more. A proved difference between the two systems: covered for the SIZE of the effect, NOT
  covered for its cause. Not known: what makes the AMD effect about 20 times larger, and whether both effects
  have one cause (finding 2)."

### 2.3 Finding 2

Heading: "Finding 2. The Intel CPU shows the same kind of delay, about 20 times smaller: at most +0.37 us for
each visit (+2.1 %) under a copy load, against +7.9 to +8.9 us (+100 to +113 %) on the AMD CPU. A prefetch
request in software removes it on both CPUs. What makes the AMD effect so much larger is not answered"

Figure 2: the two panels of update7.md stay. In the takeaway line replace nothing but add nothing either. If
there is room, add a third narrow panel "With a prefetch request in software" as a paired-dot chart (one row for
each CPU, W at 2,560 against 1,088 under the copy load, value without the request and value with it, the gap
labeled): AMD CPU +107.7 % to +13.0 % ("88 % less"), Intel CPU +2.03 % to 0.00 % ("gone"). Use one axis for each
row (the two rows differ 50 times in scale) or print the two rows as two small strips. If there is no room,
bullet 3 below carries it alone.

Bullets (replace the list of update7.md section 2.4; bullets 6 and 8 may move to part 2 if the two pages are
full):
1. As bullet 1 of update7.md (kinds of load on the AMD CPU).
2. "Intel CPU, same program, 12 lab threads and 72 threads that copy memory: W at 2,560 against 1,088 gives
   +2.07, +2.06, +2.03 and +2.06 % in four starts (+0.36 to +0.37 us for each visit). W at 0 gives +1.17 and
   +1.18 %. W at 64 gives +0.68 to +0.78 % in five starts. The control with W at 1,088 on both sides gives -0.03,
   -0.02 and -0.03 % in three starts. Every one of the 12 lab threads is slower. 97 to 105 % of the difference
   lies in the row loop, which never touches W. That is the mark of the AMD effect."
3. "Three controls on the Intel CPU. Without the copy threads the same pairs give -0.03 to +0.03 %. With the pair
   swapped the sign turns (-1.81 %). With a prefetch request 8 rows ahead the effect is gone (W at 2,560: -0.00
   and -0.15 %). On the AMD CPU the same request takes +107.7 % down to +13.0 % (88 % less)."
4. As bullet 3 of update7.md (growth with the load; the other kinds of load).
5. "Like for like: under the copy load both machines are loaded alike by the two measures that the program
   prints. The load slows the visit 1.6 times on the Intel CPU and 1.45 times on the AMD CPU. A load thread
   keeps 0.26 of its own rate on both. The largest Intel loss is +0.37 us for each visit, the largest AMD loss
   +7.9 to +8.9 us: 21 to 24 times more. Over all 34 offsets the mean is +0.16 us against +1.86 us (11 times)."
6. DROP bullet 5 of update7.md ("This fits tron's own numbers") from part 1. In part 2 it becomes a hypothesis
   (section 3.3 below).
7. "NOT answered: what makes the AMD effect about 20 times larger, and whether both effects have one cause. For
   one cause: same program, same sign, the row loop, growth with the load, no effect under non-temporal stores,
   and the answer to the prefetch request, on both CPUs. Against it: the Intel curve over 34 offsets is only
   partly the AMD curve (rank correlation 0.43; the two AMD scans agree at 0.99), and ordinary stores give no
   clear effect on the Intel CPU. One difference of the two cores that could matter is not tested (hypothesis):
   the first-level data cache has 8 ways of 4 KiB on the AMD core and 12 ways of 4 KiB on the Intel core."
8. Limits, as bullet 7 of update7.md, with "W at 2,560 has four starts, W at 64 five, W at 0 two, the other
   offsets one".

Sources: section 0 above and the two JSON files. Intel run7: "F: copy 72, W 2560 against 1088" +2.07 %, "J: scan
copy 72, W 2560 against 1088" +2.06 %; run8: "K: copy 72, W 2560 against 1088" +2.03 %, "... repeat" +2.06 %.
Controls of the copy load with W at 1,088 on both sides: run7 -0.03 and -0.02 %, run8 -0.03 %; with the request
-0.05 %. M1 of the Intel copy steps: run7 1.58 to 1.62, run8 1.62 to 1.68 (print "1.6"). AMD: run12 state C and
run13, M1 1.44 to 1.47, M2 0.24 to 0.27; Intel M2 0.26. Means over the 34 offsets: mean of d_ns of the steps
"C: scan ..." (run12) = +1,858.9 ns and of "J: scan ..." (run7) = +162.8 ns.

### 2.4 Finding 4 or the item 1 section (wherever the prefetch fix on the Intel CPU is told)

Add one bullet: "In the C program under a copy load the prefetch request shortens the visit on the Intel CPU
(15.8 us against 17.6 us, 9.9 % less, W at 1,088 on both sides) and on the AMD CPU (7.3 us against 7.9 us, 7.6 %
less). This is the C program under a heavy load. It is not a tron measurement."

### 2.5 Wrong predictions

Add: "In the control runs one value fell outside its range: the swapped pair on the AMD CPU gave -52.33 %, the
range written before the run was -44 to -52 %."

### 2.6 Open points

No change against update7.md, but in the point on the cache-ways hypothesis keep "est. 1 hour" and add nothing.

## 3. Part 2, additions

### 3.1 Section 7 (item 5), after the subsection on run6 and run7

New subsection "Control runs of the copy-load effect (Intel run8, AMD run13)": the design row of 04:28 word for
word with the expectations Ea to Ef; the tables of all 16 and all 15 steps (same columns as for run11, plus the
row-loop time and the softmax time of both sides); the outcomes: Ea holds, Eb holds, Ec: the effect answers to
the request (ratio 0.00 and -0.07), Ed holds for the pair and the swapped value is 0.33 points outside the range,
Ee holds (0.12 and 0.11 at W 2,560, 0.20 at W 64), Ef holds at the low end. Per-thread values of the swapped
Intel step (field thr). The size table of section 0, point 3, with its note on percent against time.

### 3.2 Like-for-like table of update7.md section 3.1

Keep it. Add two rows "copy, with the prefetch request": AMD 4 groups: M1 1.34, pair values +12.98 and +11.04 %
(W 2,560), +22.97 % (W 64); Intel 12 + 72: M1 1.41 to 1.47, pair values -0.00 and -0.15 % (W 2,560), -0.16 %
(W 64).

### 3.3 Hypotheses (changes against update7.md section 3.3)

- H1: add "On both CPUs a prefetch request in software for the K rows removes most or all of the effect (run8,
  run13). This fits K rows that arrive late at the slow place on both CPUs. On the Intel CPU no counter shows
  it: the counter access is closed there."
- H3 (one cause): add the prefetch request to the list "for".
- New H4, from the dropped bullet: "The same effect is present in tron on the Intel CPU and is too small to
  see there. Not tested. tron's own stream load is not one of the loads measured here, and the Intel contrasts
  of tron (items 1 and 3) all lie inside about 0.3 %."
- The five needs: (1) add "and the pair gives nothing without the load, and turns its sign when swapped".

### 3.4 Loads of the two runs

- delphi-3b35 before run8 (04:28:17 UTC): check verdict START OK, load average 61.00 (the busy threads of the
  account disagg on socket 0), programs of other accounts on our CPU set 0.000 CPUs, free pages of 1 GiB 208 and
  256. After (04:34:43 UTC): no process of ours, load average 61.10, pages 208 and 256.
- andoria-07 before run13 (04:28:32 UTC): no process of ours, no busy process of another account, load average
  0.06, the 4 files of bcraig at 4,294,967,296 bytes, 256 of 272 pages free. After (04:34:41 UTC): the same, load
  average 0.10.

## 4. When done

As update7.md section 4.
