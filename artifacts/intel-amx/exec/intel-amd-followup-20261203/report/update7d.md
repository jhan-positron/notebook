# Update 7d for the report worker (2026-12-04, 06:20 UTC)

This file OVERRIDES update7c.md where the two differ. Everything else of update7c.md stays in force.
Apply update7c.md and this file in one pass if you have not finished update7c.md yet.

Words used here:

- W: the 4 KiB thread-local array that the softmax step writes. Its place inside a 4 KiB page is the tested
  variable of all runs.
- query row source (code name `qsrc`): a 4 KiB array on the heap of each lab thread. It holds the 16 query rows.
  The prepare step of every visit copies it into the array Q. In part 1 write "the query row source" or "a second
  array (the source of the query rows)". Give the code name `qsrc` once, in parentheses.
- place: the low 12 bits of an address, that is, where an array starts inside a 4 KiB page.
- first timer interval: the program reads the time stamp before the prepare step and after the row loop. So the
  column that the run files call "row loop" holds the prepare step and the row loop.

## 0. What happened since update 7c

### A. The check workflow has ended

All four verifiers returned. Totals for section 3.5 of update7c.md ("How this version was checked"):

- 53 findings from 4 finders (12, 10, 20, 11).
- 40 confirmed, 13 partly confirmed, 0 refuted.
- The two verifiers that were open when update7c.md was written: wording-and-gaps 16 confirmed, 4 partly;
  intel-effect 8 confirmed, 3 partly.

One finding was an inference and needed a measurement. That is part B.

### B. A direct test: the place of the query row source (lab copy kvmini4.load6; Intel run11, AMD run16)

In plain words:

- The finder "intel-effect" saw that the Intel effect differs between the 12 lab threads by 1.7 to 2.3 times in
  an order that repeats. It linked the order to the place of the query row source, which malloc sets and which
  no run had printed or set. It read those places on another machine, so the link was an inference.
- I built a lab copy that prints the addresses of every lab thread and can set the place of the query row source
  for all lab threads (`KV_QSRC`). I ran it on both machines.
- Intel machine: the inference holds, and more. The printed places are exactly the inferred ones. With the place
  set, the effect of W (2,560 against 1,088) goes from none (-0.05 to +0.05 us with the query row source at
  2,560 to 3,072) to +0.33 us (at 832 to 1,088).
- AMD machine: no place takes the delay away. It is +7.8 to +9.3 us at all 15 places, and +8.7 to +9.2 us at
  the places where the Intel effect is absent. A small influence of the place is not excluded there (the 15
  places span 1.20 times, two starts of one state up to 1.18 times).
- So the Intel effect has a second condition that the AMD delay does not have. This is the strongest mark so far
  against "one effect on both machines". It is still not decided.
- The earlier Intel values (+0.26 to +0.37 us) stay valid as what they are: means over 12 lab threads whose query
  row source lay at 12 places between 64 and 1,088.

## 1. New data files (bind the numbers from these)

| What | File |
| --- | --- |
| Intel run11, raw | `RES/delphi-3b35/hello/kvmini4-run11.txt` |
| Intel run11, table and JSON | `RES/delphi-3b35/hello/kvmini4-run11.table.txt`, `kvmini4-run11.json` |
| AMD run16, raw | `RES/andoria-07/hello/kvmini4-run16.txt` |
| AMD run16, table and JSON | `RES/andoria-07/hello/kvmini4-run16.table.txt`, `kvmini4-run16.json` |
| Reader | `X/hello/load6_read.py` (fields per step: `qsrc`, `d_ns`, `d_pct`, `se`, `visit_1088`, `visit_other`, `row_1088`, `row_other`, `M1`, `M2`, `rank`, `thr[]` with `cpu`, `d_ns`, `d_pct`, and `addr[]` with `cpu`, `qsrc_in_page`, `pool_in_page`, `stack_in_page`) |
| Program | `X/hello/kvmini4_load6.c` (677 lines, sha256 4a9da3af1c452b3e), build `kvmini4.load6` sha256 65c1085115e2c52b |
| Run scripts | `X/hello/kvmini4-3b35-11.sh` (block m11 of `icap/h3b35.sh`), `X/hello/kvmini4-a07-16.sh` |
| Looks | `RES/delphi-3b35/look-after-m11.txt`, `RES/andoria-07/look-and-start-run16.txt`, `RES/andoria-07/look-after-run16.txt` |
| Record | `X/README.md`, rows 2026-12-04 06:01 (design and expectations Q1 to Q5), 06:13 (two result rows and one correction row) |

RES = `/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203`,
X = `/home/jhan/workspace/intel-AMX/exec/intel-amd-followup-20261203`.

## 2. Part 1: replacement texts

### 2.1 Short version (replaces section 2.1 of update7c.md; still 3 sentences)

1. Unchanged (sentence 1 of update 6b with the clause on the AMD captures).
2. "A lab copy of the program shows a place effect on the Intel CPU too while other cores copy memory, but a small
   one: at most +0.37 us for each visit against +2.0 to +9.3 us on the AMD machine under the same copy
   instructions, and it is absent at some places of a second array, where the AMD delay stays whole."
3. Unchanged ("What makes the AMD effect larger is not named, so a proved difference between the two systems is
   not covered, and <your existing clause on the prefetch fix on the Intel CPU and on AMX on>.")

The clause on the prefetch request in the C program leaves the Short version. It stays in the heading of
Finding 2.

### 2.2 Row 6 of the answer table (replaces the row 6 text of update7c.md section 2.2)

"Answered in part. In the C lab program a place effect shows on the Intel machine too, but only while 36 or more
added threads copy memory, and only at some places of a second array (the source of the query rows): from none to
+0.37 us for each visit (+2.1 %). Under the same copy instructions the AMD machine loses +2.0 to +9.3 us, at
every place of that second array. Under reading threads and without added threads the AMD machine shows the
delay and the Intel machine shows none (-0.05 to +0.24 %). tron on the Intel CPU shows no loss (items 1 and 3).
A proved difference between the two systems: NOT covered. No part and no setting of either system is named and
tested as the cause. One candidate, the number of ways of the first-level data cache, was tested and does not
explain the size. Not decided: whether the Intel effect and the AMD delay are one effect. The second array is a
mark against it (finding 2)."

### 2.3 Finding 2 (changes against update7c.md section 2.4)

Heading (replaces the heading):

"Finding 2. In the C lab program the Intel CPU shows a place effect too, but a small and conditional one: at most
+0.37 us for each visit (+2.1 %) while other cores copy memory, and none at some places of a second array. The
AMD machine loses +2.0 to +9.3 us (+18 to +112 %) under the same copy instructions, at every place of that
array. A prefetch request in software removes more than 90 % of it on the Intel CPU and 74 to 95 % on the AMD
machine. Whether both are one effect, and what makes the AMD effect larger, is not answered"

Figure 2, panel A (the paired-dot chart by copy code): keep as update7c.md specifies it. Add one line under it:
"In these runs the source of the query rows lay where malloc put it: at 12 places between 64 and 1,088 on the
Intel machine. Panel B shows what that place does." Keep its values and its three ratio labels.

Figure 2, panel B (NEW; it replaces the scan panel in part 1, and the scan panels go to part 2):
"The place of a second array decides the Intel effect, not the AMD delay."

- X axis: place of the query row source inside its 4 KiB page, 0 to 4,032 bytes, linear, 15 measured places.
- Y axis: loss for each visit with W at 2,560 against 1,088, in us.
- Top panel, linear from 0 to 10 us: the AMD series (non-temporal copy, run16, 15 dots joined by a line, and the
  3 repeat dots as open circles) and the Intel series (ordinary-store copy, run11) on the SAME axis. The Intel
  series then lies close to the zero line. That is intended: it shows the size difference to scale.
- Bottom panel, linear from -0.1 to +0.4 us: the Intel series alone (15 dots joined, 3 repeat dots as open
  circles, the two rep movsb dots as squares at 64 and 1,088), with the zero line drawn. Label it "the same Intel
  values, y axis 25 times finer" and compute the factor from the axes that you draw.
- Direct labels: AMD "+7.8 to +9.3 us at every place"; Intel "+0.33 us" at 1,088, "none" over 2,560 to 3,072
  (shade that span lightly in both panels), "+0.20 us" at 64.
- Takeaway line: "Only the Intel curve reaches zero. Where it does, the AMD machine still loses +8.7 to +9.2 us."
- Caption: "Mean of the lab threads. Intel machine: 12 lab threads, 72 copy threads, ordinary-store copy. AMD
  machine: 8 lab threads, 16 copy threads in 4 cache groups, non-temporal copy. The two series use different copy
  codes: under the ordinary-store copy only 2 of the 8 AMD lab threads carry the delay (bullet 4), so the
  non-temporal copy is the AMD state in which every thread shows it. The AMD values under the ordinary-store copy
  at three places are in the table."
- If part 1 has no room for both panels of Figure 2, keep panel B in part 1 and move panel A to part 2 with its
  three ratio labels kept in the text of bullet 1.

Bullets. Keep the bullets of update7c.md with these changes. New order: 1 (what "copy load" means), 2 (Intel),
3 (NEW, the second array), 4 (AMD, the old 3), 5 (prefetch request, the old 4), 6 (cache ways, the old 5),
7 (NOT answered, the old 6), 8 (limits, the old 7). Bullets 1, 2, 3, 5 and 7 stay in part 1. Bullets 4, 6 and 8
may move to part 2 with one line that points to them, but the first sentence of bullet 8 stays in part 1.

Bullet 2 (Intel), two changes:

- Replace "All of the difference lies in the row loop, which never touches W (100 to 103 %)." by "All of the
  difference lies in the first timer interval (the prepare step and the row loop), which never touches W (100 to
  103 %)."
- Add at the end: "These values are means over 12 lab threads. Their sources of the query rows lay at 12
  different places (bullet 3)."

Bullet 3 (NEW):

"A second array decides the Intel effect. Each lab thread has a 4 KiB array on the heap with the 16 query rows
(code name qsrc), and the prepare step of every visit copies it. Until this test malloc chose its place, a
different one for each thread, and no run printed it. A lab copy of the program prints the addresses and can set
that place for all threads. Intel machine, 12 lab threads, 72 copy threads, W at 2,560 against 1,088: with the
source at 576 to 1,600 the effect is +0.31 to +0.33 us (+1.7 to +1.8 %). With the source at 2,560 to 3,072 it is
absent (-0.05 to +0.05 us). Two starts at one place agree within 0.02 us. With the place left to malloc, the
values of the 12 threads follow their places (rank correlation +0.92 and +0.86). AMD machine, 8 lab threads, 16
copy threads: the delay is +7.8 to +9.3 us at all 15 places, and +8.7 to +9.2 us at the places where the Intel
effect is absent. Two starts at one AMD place differ by up to 0.9 us, and the 15 places span 1.6 us, so a small
influence of the place is not excluded there. So the place of this array changes the Intel effect from none to
its largest value, and no place takes the AMD delay away. Why it matters on the Intel CPU is not known."

Bullet 4 (AMD, the old bullet 3): add at the end: "The new run repeats the split under the ordinary-store copy:
the 2 lab threads of one cache group show +6.4 to +9.5 us (+58 to +85 %), and the other 6 show nothing (-0.16 to
+0.14 us). The visit time and the copy rate of that cache group lie inside the range of the other three, so the
load measures of the program do not tell which group gets the delay."

Bullet 5 (prefetch request, the old bullet 4): replace the Intel sentence by "Intel machine: the request removes
more than 90 % of the effect under each copy code that was tried (what stays lies between -0.16 and +0.18 % in 8
steps; at the place of the second array with the largest effect +0.03 us stays, in every thread)." Add to the AMD
part: "In the new run +5.8 and +7.6 % stay under the non-temporal copy (93 to 95 % less, +0.46 and +0.61 us)."
Replace "74 to 94 %" by "74 to 95 %" wherever it is printed (heading, bullet, answer table, section on the
prefetch fix).

Bullet 7 (NOT answered, the old bullet 6): in part (a), add to the marks that differ, as the first one: "the
Intel effect needs a certain place of a second array and is absent elsewhere, and no place of that array takes
the AMD delay away". Replace "What makes the AMD effect 8 to 31 times larger is not known." by "What makes the AMD
effect larger is not known (6 to 31 times where the Intel effect shows, with the same copy instructions)."
Add part (c): "Why the place of the second array matters on the Intel CPU is not known."

Bullet 8 (limits, the old bullet 7), three changes:

- Replace "On the AMD machine the pair W 2,560 against 1,088 changes the memory page of W as well as its offset
  (not checked on the Intel machine)" by "The pair W 2,560 against 1,088 changes the memory page of W as well as
  its offset, in the same way on both machines (the printed addresses give the same place of the thread-local
  pool, 1,600, on both)".
- Add: "The test of the second array ran with two places of W only. The picture over both places together is not
  measured."
- Add: "On the AMD machine the standard error inside one step understates the spread between starts: two starts
  of one build differ by up to 17 points of the pair value (+94.9 and +111.5 %)."

Sources for the new texts (bind from the JSON files; my values are a check, report every difference):

- Scan, steps "Q: cploop 72, qsrc at N, W 2560 against 1088" of run11 and "Q: cpnt 4 groups, qsrc at N, W 2560
  against 1088" of run16, fields d_ns (d_pct):

  | Place | Intel run11, cploop, ns (%) | AMD run16, cpnt, ns (%) |
  | --- | --- | --- |
  | 0 | +199.6 (+1.08) | +8,942.0 (+106.17) |
  | 64 | +199.0 (+1.07); repeat +198.6 (+1.08) | +8,602.2 (+102.31); repeat +9,051.8 (+107.56) |
  | 320 | +235.3 (+1.27) | +7,775.6 (+92.51) |
  | 576 | +308.5 (+1.70) | +8,631.9 (+102.13) |
  | 832 | +326.3 (+1.80) | +8,659.1 (+103.89) |
  | 1,088 | +329.5 (+1.82); repeat +330.8 (+1.82) | +8,232.7 (+99.08); repeat +9,112.7 (+109.23) |
  | 1,344 | +314.2 (+1.74) | +9,342.8 (+111.89) |
  | 1,600 | +310.7 (+1.68) | +8,765.4 (+105.36) |
  | 2,048 | +229.0 (+1.25) | +8,854.4 (+106.88) |
  | 2,304 | +185.1 (+1.00) | +9,170.1 (+111.03) |
  | 2,560 | +28.1 (+0.15); repeat +47.3 (+0.26) | +9,164.8 (+110.96); repeat +9,078.7 (+110.19) |
  | 2,816 | -47.3 (-0.26) | +8,806.8 (+105.29) |
  | 3,072 | -6.9 (-0.04) | +8,653.4 (+103.07) |
  | 3,584 | +109.8 (+0.60) | +8,698.5 (+103.31) |
  | 4,032 | +161.6 (+0.89) | +8,839.0 (+105.10) |

  Standard errors: Intel 0.04 to 0.07 %, AMD 0.48 to 2.74 %.
- Other Intel steps of run11: movsb at 64 +188.4 ns (+1.03 %), at 1,088 +340.4 ns (+1.90 %); controls with W at
  1,088 on both sides +0.04, -0.07, +0.00 %; no stream threads -0.02, -0.07, -0.03 %; pair swapped -190.5 ns
  (-1.04 %) at 64 and -346.6 ns (-1.85 %) at 1,088, every thread negative; prefetch request +6.6 ns (+0.04 %) at
  64 and +27.5 ns (+0.18 %, threads +18 to +42 ns) at 1,088; place left to malloc: load6 +285.1 ns (+1.55 %) and
  +263.9 ns (+1.46 %), load5 +280.4 ns (+1.51 %) and +303.8 ns (+1.65 %), field rank +0.918 and +0.862.
  Largest mean of run11: +340.4 ns (movsb at 1,088). Largest single thread value +457 ns. "At most +0.37 us
  (+2.1 %)" in the Short version, row 6 and the heading = the largest mean of the lab threads in any run: the
  earlier build kvmini4.load3, six starts, +362.4 to +367.1 ns (+2.03 to +2.07 %), place left to malloc.
- Other AMD steps of run16: cploop +2,160.1 ns (+19.45 %) at 64, +2,282.1 ns (+20.39 %) at 1,088, +1,968.1 ns
  (+17.62 %) at 2,560, +2,163.1 ns (+19.32 %) with malloc; CPUs 122-123 +6,350 to +9,537 ns, the other six -160
  to +144 ns; controls +0.21, -0.30, -0.18 %; no stream threads +0.10, +0.42, +0.11 %; pair swapped -8,715.3 and
  -9,028.9 ns; prefetch request +464.0 ns (+5.78 %) at 64 and +608.3 ns (+7.61 %) at 1,088; place left to
  malloc: load6 +9,231.6 ns (+110.18 %) and +9,191.8 ns (+109.41 %), load5 +8,430.8 ns (+100.33 %) and
  +8,302.5 ns (+98.99 %), field rank -0.024 and +0.167.
  "+2.0 to +9.3 us (+18 to +112 %)" = AMD, all steps of cploop, cpnt and movsb of run15 and run16 with W at
  2,560 against 1,088 and no request (lowest +1,968.1 ns = +17.62 %, highest +9,342.8 ns = +111.89 %).
- "6 to 31 times where the Intel effect shows" = pairs with the same copy instructions in which the Intel effect
  is +0.19 us or more: lowest 5.95 (ordinary-store copy: AMD +1,968.1 ns of run16 against Intel +330.8 ns of
  run11) and 6.28 (rep movsb: AMD +2,306.7 ns of run15 against Intel +367.1 ns of the earlier build), highest
  30.5 (non-temporal copy: AMD +9,301.9 ns against Intel +304.9 ns, run15 and run10). Same copy code and same
  place of the second array (cploop): 10.9 times at 64, 6.9 times at 1,088, 42 to 70 times at 2,560.
- Addresses (field addr): Intel, 72 stream threads, CPUs 96 to 107: places of the source 1,088, 128, 384, 640,
  896, 64, 320, 576, 768, 960, 64, 256. AMD, 16 stream threads, CPUs 98, 99, 106, 107, 114, 115, 122, 123: 960,
  128, 384, 640, 896, 64, 320, 576. Pool at 1,600 and stack pointer at 3,496 in every thread on both machines.

### 2.4 Wrong predictions and withdrawn statements (add to section 2.7 of update7c.md)

Add to the wrong predictions (the README row of 06:01 UTC fixed five expectations before the runs):

- "Q2, second half: with the place of the second array set for all threads, I expected the threads to agree
  within 1.4 times. They do not (2.0 and 1.4 times at the place 1,088, 2.2 and 9.1 times at 64). A second
  influence for each thread exists and is not named."
- "Q2, first half, held in direction only: I expected about +0.25 us at the place 64 and +0.47 us at 1,088. The
  values are +0.20 and +0.33 us."
- "Q4: I expected the AMD delay to change by less than 1.2 times over the 15 places. It changes by 1.20 times, so
  the expectation failed by its letter. Two starts at one place differ by up to 1.11 times, and two starts of
  one state in the run before by 1.18 times. So a small influence of the place is not excluded."
- "Q5 on the AMD machine: I expected the new lab copy to agree with the one before it within 3 standard errors.
  They lie 3.3 and 4.0 standard errors apart (+110.2 and +109.4 % against +100.3 and +99.0 %). Two starts of one
  build differ by as much in the earlier run, so the standard error inside a step was the wrong yardstick."
- Q1, Q3 and Q5 on the Intel machine held. Say so in one line.

Add to the withdrawn statements:

- "'8 to 31 times smaller' (update 7c). The Intel value depends on the place of a second array. Correct: at most
  +0.37 us against +2.0 to +9.3 us; 6 to 31 times where the Intel effect shows, and no Intel effect at some
  places."
- "'A prefetch request removes the Intel effect' (update 7c). Correct: it removes more than 90 %. At the place
  with the largest effect +0.03 us stays in every thread (92 % removed)."
- "'All of the difference lies in the row loop' (updates 7 to 7c). The timer interval holds the prepare step too.
  Correct: it lies in the first timer interval."

The phrases "8 to 31 times" and "removes it on the Intel CPU" must not be printed as results anywhere. They may
appear only in the list of withdrawn statements.

### 2.5 Open points (add to section 2.8 of update7c.md)

Under "next tests that need no input":

- "A scan of W at several places of the second array on the Intel machine (est. 10 minutes of machine time). It
  would give the picture over both places together."
- "The cache-group split on the AMD machine under the ordinary-store copy: which cache group gets the delay, and
  whether it follows the CPUs or the memory slice (the program has a switch for the memory order)."

Change the point on the Intel counter capture (the sysctl command): the state to capture is now "other cores copy
memory, W at 2,560 against 1,088, the source of the query rows at 1,088 (effect) and at 2,816 (no effect)".

### 2.6 Words (add to "Words used here")

- "query row source (code name qsrc): a 4 KiB array on the heap of each lab thread with the 16 query rows. The
  prepare step of every visit copies it into the array Q."
- "first timer interval: the time from the start of the prepare step to the end of the row loop. The run files
  label it 'row loop'."
- "KV_QSRC: the setting of the lab copy kvmini4.load6 that puts the query row source of every lab thread at one
  place of a 4 KiB page."

## 3. Part 2: additions

### 3.1 New subsection "Place of the query row source (lab copy kvmini4.load6; Intel run11, AMD run16)"

Put it after the subsection on the control of the copy load. Content, in this order:

1. Why (the three sentences of section 0.B above, first bullet).
2. The program change. Show the allocation of `main` with its surrounding code from `hello/kvmini4_load6.c` (the
   `for (int i = 0; i < n; i++)` loop with the `g_qsrc_off` branch, about 14 lines), the function
   `note_addresses` with the comment above it, and the `printf` of the "A" lines. Read the lines from the file,
   do not retype them.
3. Desk checks against kvmini4.load5, as the README row of 06:01 UTC lists them: the functions batch (581
   instructions), lookup (15), run (68), touch_extra (32) and stream_thread (168) are equal instruction for
   instruction; worker has 146 against 143 instructions with the same stack frame; two fillers keep every lab
   function 4,096 bytes and every constant 8,192 bytes above its address in load5; all 31 writable data symbols
   keep their place inside a page; equal check sum (492905) on the agent machine. Also say: a first version with
   the attribute `cold` on the new function was thrown away, because the compiler then compiled batch for size.
4. The steps of both run scripts (38 and 40 steps) as a short table: link steps, scan of 15 places in mixed
   order, controls.
5. The five expectations Q1 to Q5, word for word from the README row of 06:01 UTC, each with its outcome.
6. The scan table of section 2.3 above with standard errors and the lowest and highest thread value of each step
   (fields se and thr).
7. A table "values of each lab thread" for the Intel machine: rows = the 12 CPUs, columns = place left to malloc
   (place of the source and difference, both starts), and the set places 64, 1,088, 2,560 (both starts). Say
   under it: "The thread on CPU 96 is the highest and the thread on CPU 107 the lowest in most steps, also with
   the place set. So the place of the query row source is not the only influence for each thread."
8. The AMD table for the ordinary-store copy: the four steps with the values of CPUs 122-123 and of the other
   six, and the visit time and copy rate of each cache group from the README correction row of 06:13 UTC.
9. Limits: one start for 12 of the 15 places; two places of W; one stream mode for the scan on each machine
   (cploop on the Intel machine, cpnt on the AMD machine), with cploop at three places on the AMD machine and
   movsb at two on the Intel machine; the visit time under the load moves by up to 0.58 us between Intel steps,
   more than the effect, so only the pair values inside one step are compared.
10. One hypothesis, labeled as such, with its test: "Hypothesis, not tested: at the slow pair of places one more
    array of 64 cache lines leaves the first-level data cache in each visit. 64 lines at about 5 ns each (a hit in
    the second-level cache) would give the +0.33 us. Against it: the effect is absent without the copy threads,
    and a first-level cache belongs to one core. The test: count first-level cache misses for each visit on the
    Intel CPU with the source at 1,088 and at 2,816. It needs the counter access that is closed on delphi-3b35."

### 3.2 Loads of the new runs (add to the section on machine loads)

- delphi-3b35, run11: start check START OK at 06:01:25 UTC (busy share of our 96 CPUs 0.00 %), load average
  61.02 before the run (the account disagg on socket 0), 06:01:35 to 06:03:21 UTC, look after at 06:10:33 UTC:
  no process of ours, 1 GiB pages free 208 and 256.
- andoria-07, run16: look before at 06:01:40 UTC (no busy process of another account, load average 0.22, the 4
  huge page files of bcraig at 4,294,967,296 bytes), 06:01:40 to 06:02:54 UTC, look after at 06:10:37 UTC: the
  same, no process of ours, 256 of 272 pages free, load average 0.36.

### 3.3 "How this version was checked" (completes section 3.5 of update7c.md)

"Four independent checkers recomputed the numbers of this page from the raw run files, each with its own lens
(numbers, the Intel effect, the AMD claims and the counter table, wording and gaps). They reported 53 findings.
Four more agents then tried to refute each finding: 40 were confirmed, 13 confirmed in part, none refuted. The
largest: the copy threads of the two machines had run different instructions (control run of section 3.2 of
update 7c), and the Intel effect of each thread followed the place of an array that no run had set (test of
section 3.1 of this update). Both were then measured directly."

### 3.4 Small corrections from the last two verifiers (apply where the page prints the text)

- Wherever part 1 or part 2 says that a difference lies "in the row loop" on the strength of the timer values,
  write "in the first timer interval (the prepare step and the row loop)". The AMD share stays 88 to 92 %.
- Finding 1, bullet on the kinds of load: after "(stores that do not read the line first)" no change. After the
  first mention of ordinary stores add the source: "(the CPU reads each line before it writes it: the total rate
  of such threads is half the rate of reading threads, 104.5 against 210.2 GB/s on the AMD machine)". Bind the
  two rates from AMD run11, 6 loaded cache groups.
- Record note for part 2, beside the references to the README rows 04:05 and 04:11: "Row 04:11 says 'about one
  fiftieth of the AMD size'. That is the ratio in percent of the visit. In time for each visit the ratio was 21
  to 24 times (row 04:40). The title of row 04:05 ('no slow place in any state') is corrected by row 04:11."

## 4. When done

As update7c.md section 4. In your final message also say where panel A and panel B of Figure 2 ended up, and
whether part 1 still fits two pages.
