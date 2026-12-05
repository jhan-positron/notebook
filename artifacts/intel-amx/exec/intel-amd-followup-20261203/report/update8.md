# Update 8 of the report page: the fixes after the final check

Written by the main session on 2026-12-04, about 08:00 UTC. This file OVERRIDES update7c.md and update7d.md
where they differ.

## 0. Why

Four checkers read the page version of 2026-12-04 06:59 UTC (sha256 93038dfc879692f8) against the raw run files.
A skeptic then tried to refute each finding. The tables and numbers of part 2 held. Three kinds of defects
remain, and this update fixes them:

- A. Part 1 fits two pages only through small type (body 10 px = 7.5 pt in print, prompt 8.6 px). The earlier
  report page set its part 1 at 12.2 px. Part 1 must get shorter, not smaller.
- B. Part 1 leaves out limits that change how its results read (AMX test, the pair of W, the AMD mean under two
  copy codes, the state of the fix), and it uses labels of the read-out rule ("open", "same") as plain words.
  jhan named exactly this defect in item 2 of the prompt ("so there are on-going tasks?").
- C. Part 2 has stale texts (placeholder rows, withdrawn phrases in the page's own sentences, a contradiction
  between two sections), no prompt quotes under its item sections, pointers that lead into 191 printed pages,
  and print defects (numbers cut inside table cells).

Rules as before: no command to a test machine, no ssh. Every number is bound to a read-out. Where your computed
value differs from mine, print yours and report the pair. Do not print a text of this file that your data
contradict: report it.

## 1. Part 1: layout rules

1. Body type of part 1: 12 px on screen (9 pt in print) is the target. 11.5 px is the lower limit. The quoted
   prompt: 10 px or more. Chart labels of part 1: 7 pt or more in print.
2. Part 1 still ends on printed page 2 with the rule "End of part 1", with 45 px or more free on each page.
3. The texts of section 2 below are sized for this (about 1,450 words without the prompt). If they do not fit
   at 11.5 px, cut in this order and tell me what you cut:
   (a) the open point "Next tests that need no input" (it stays in part 2, section 11);
   (b) bullet 3 of Finding 3 (requests of the hardware prefetcher);
   (c) the two examples in "Wrong predictions and withdrawn statements" (keep the counts and the pointer);
   (d) bullet 4 of Finding 1, down to its first sentence.
   Do NOT cut a sentence that starts with "Limit", and do not go below 11.5 px.
4. Everything that leaves part 1 must exist in part 2 (most of it already stands in section 7 under "finding 2
   of part 1 with all eight points" and in the three newest subsections). Check each moved sentence.
5. Name the loads in full at every place of part 1, of section 7's three newest subsections and of the open
   points. Four different loads carry similar names, and readers mixed them up:
   - "threads that copy with non-temporal stores" (stream mode cpnt; also what memcpy ran on the AMD machine)
   - "threads that copy with ordinary stores" (stream mode cploop)
   - "threads that only write with ordinary stores" (stream mode fill)
   - "threads that only write with non-temporal stores" (stream mode nt)
   Never write "under ordinary stores" or "under non-temporal stores" alone.
6. The words of the read-out rule. In the page's own text (part 1, sections 3 and 5, figure labels, table cells
   that the generator writes) replace the verdict "open" by "undecided", and "same" by "no difference of the
   size that counts". Quotes of the record keep their words. Give the rule once in part 1 (the words list
   entry below) and where part 2 already gives it.
7. Links. Give every subsection of section 7 a number (7.1, 7.2, ...) and an id, and give sections 3 to 12 an
   id. Every pointer of part 1 becomes a link that names the number and the title, for example
   "(part 2, 7.21 Control of the copy load)". Number the figures of part 2 in page order. If a figure number
   stands inside a text that you cut word for word, keep the old number there and add the new one in brackets.

## 2. Part 1: the texts, element by element

The title line, the line "Made ...", and the quoted prompt stay (prompt: three columns, 10 px or more).

### 2.1 Short version (three sentences)

> A C program of 489 lines reproduces the delay of tron (the inference program under test) on the AMD CPU: one
> visit of a data block takes 29.0 us (microseconds) in place of 11.8 us while other cores read memory. On the
> Intel CPU the proposed prefetch fix shows no loss of the size that counts in 7 of 8 comparisons, and 1
> comparison is undecided. Why the delay shows on the AMD CPU only is answered in part, and a proved difference
> between the two systems is not covered: under the same copy load the Intel machine loses at most +0.37 us for
> each visit against up to +9.3 us on the AMD machine, and the cause of the larger AMD loss is not named.

### 2.2 The answer for each item of your prompt (table, left column as now)

| Row | Text |
|---|---|
| 1. "please measure this prefetch fix on Intel" | Measured, and all runs are complete. 7 of 8 comparisons show no loss of the size that counts, and 1 is undecided (finding 4). The measured fix is a draft and is not merged. |
| 2. "on-going tasks?" | No task was running. "exploring" was a class label of the records. The sentence reads as you picked it, and the skill holds the bad and the good sentence [Ref9]. |
| 3. "Not tested. AMX" "this is a worthy test" | Tested in part. With AMX on, the layer time shows no offset effect for the arrays that the test moved. The arrays of the AMX code path were not moved (finding 4). |
| 4. "we need to run perf" "I lean to TLB miss" | AMD CPU: done on tron and on the C program. At the slow place more K-row reads miss the first-level cache, and the TLB misses at these reads do not differ (finding 3). Intel CPU: not run. The counter access is closed there and waits for one command of yours (first open point). |
| 5. "A hello-world experiment" | Reproduced on the AMD CPU: +136 to +154 % for each visit in four runs while other cores read memory. The simplest form (one sum for each K row) showed no slow offset. The form with tron's visit steps showed +4.4 to +6.6 % as a mean of 24 threads. Reading threads on other cores made the loss large (finding 1). |
| Why only on the AMD CPU (the question behind the items) | Answered in part. A proved difference between the two systems: NOT covered. No part and no setting of either system is named and tested as the cause (finding 2). |

Check for row 5: the 489-line program (kvmini4.load2) gave +144.78 %, +149.50 % and +136.02 % in run 10 and
+154.35 % in run 11 (step "load2 (reference program)"). The values +157.09 % and +153.30 % belong to the first
form (kvmini4.load, 482 lines) in run 9, and they do not stand in this row. The level 0 result and the
+4.4 to +6.6 % are on the page already (chain 1 on the AMD CPU, and the program kvmini): bind them as before.

### 2.3 Finding 1 (subtitle: item 5, as now)

Heading:

> Finding 1. A C program of 489 lines reproduces the delay on the AMD CPU: a visit takes 29.0 us against
> 11.8 us (+145 %) while other cores of the socket read memory

Figure 1 stays. Add to its caption: "Exact values: part 2, 7.n <title of the subsection with the table 'Every
step of run 10 (both forms)'>." Its label "77 % of the loss removed" is the share of the loss in time, and it
stays.

Bullets:

1. The program (kvmini4_load2.c) runs 12 lab threads. Each repeats tron's attention visit: a row loop over 64
   K rows with 16 dot products each, then the softmax step and the V sums. 24 reading threads read their own
   memory on other cores of the same cache groups [Ref13].
2. One thing differs between the two sides of a pair: the place of the softmax array W inside its 4 KiB page
   (offset 64 against 1,088, where tron's own arrays are slow and fast). The control with W at 1,088 on both
   sides gives -0.08 %.
3. Limit: W at 2,560 is slow in the C program too (+145 %), but tron itself is not slow there (+0.08 to
   +0.49 %). Finding 2 uses that place.
4. Which load gives the delay: threads that read, threads that only write with ordinary stores (+52 to
   +162 %), and threads that copy (+54 to +102 %). Threads that only write with non-temporal stores do not
   give it. Reading threads on 4 cache groups in place of 6 give none (-0.3 % and +0.1 % in two runs). Why
   is not known (part 2, 7.n).

Check for bullet 4: run 10 "clean frame, half A, 4 groups: 8 lab threads, 16 stream threads" -0.34 %, and run
11 "load3 read, 4 groups" +0.13 %. Run 10 with 5 groups gave +24.85 % (part 2 only).

### 2.4 Finding 2

Subtitle line in the form of the item subtitles (no prompt quote exists for it):

> Behind the items. Why does the delay show on the AMD CPU only? (jhan's rule of 2026-12-02: a problem that
> shows on one system only needs a proved difference between the two systems.)

Heading:

> Finding 2. Why only on the AMD CPU: not proved. Under the same copy load the Intel machine loses at most
> +0.37 us for each visit and the AMD machine up to +9.3 us. Not answered: whether both are one effect, and
> why the AMD loss is larger

Figure 2, changes (section 3 below). Bullets:

1. Same copy instructions on both machines. While other cores copy with non-temporal stores, the AMD machine
   loses +7.9 to +9.3 us for each visit and the Intel machine +0.30 to +0.33 us (24 to 31 times). W stands at
   2,560 against 1,088 in all values of this finding. The +0.37 us of the heading comes from an earlier lab
   copy under rep movsb (six starts, +0.36 to +0.37 us).
2. Limit: under the two other copy codes (ordinary stores, rep movsb) the AMD value is +2.0 to +3.0 us as a
   mean of 8 lab threads. 2 to 4 of these threads carry it (+6.3 to +9.5 us in run 16), and the others lose
   nothing. Under the copy with ordinary stores all 12 Intel lab threads lose (+0.13 to +0.41 us in run 11).
3. The Intel effect depends on the place of a second array, the 4 KiB source of the query rows (Figure 2).
   With the source at 576 to 1,600 the effect is +0.31 to +0.33 us. At 2,560 to 3,072 it lies inside -0.05 to
   +0.05 us and changes its sign. The AMD delay is +7.8 to +9.3 us at all 15 places. Two AMD starts at one
   place differ by up to 0.9 us, so an influence of the Intel size could not be seen there.
4. A prefetch request 8 rows ahead removes 91 % or more of the Intel effect and 77 to 95 % of the AMD delay
   (shares of the loss in time).
5. Not answered. (a) Whether the two are one effect. For it: the sign, the part of the visit that grows
   (prepare step and row loop), and the cut by the prefetch request. Against it: some places of the second
   array take the Intel effect away, and no place takes the AMD delay away. (b) What makes the AMD loss
   larger. Not tested: the memory read time under this load on andoria-07, and the hardware prefetchers.
   (c) Why the place of the second array matters on the Intel CPU.
6. Limits. One machine of each CPU type. The pair W at 2,560 against 1,088 was chosen after the results: it
   gives the highest value of the scans on both machines, and it moves W to another memory page as well as to
   another offset. Under reading threads the Intel machine shows +0.15 to +0.24 % (control -0.03 %), but our
   48 cores load it less than the AMD state (visit 1.13 times slower against 2.2 times). That comparison is
   not at equal load.

Checks for these bullets (my values, from the JSON read-outs):

- Bullet 1: AMD run 15 "B: cpnt 4 groups, W 2560 against 1088" +7,882.0 ns and its repeat +9,301.9 ns. Intel
  run 10 "N: cpnt 72, W 2560 against 1088" +331.2 ns and its repeat +304.9 ns. Ratios 7,882.0 / 331.2 = 23.8
  and 9,301.9 / 304.9 = 30.5. Six starts of kvmini4.load3 with 72 copy threads: +359.7 to +367.1 ns (runs 7,
  8, 9, 10). My record row of 06:16 UTC says "+362.4 to +367.1 ns in six starts": that range covers four
  starts only. Print the note under the quote (section 4, point 6).
- Bullet 2: AMD means: run 15 cploop +2,446.6 and +2,907.9 ns, movsb +2,306.7 and +2,957.3 ns; run 16 cploop
  +1,968.1 to +2,282.1 ns (4 steps). Threads in run 16: CPUs 122 and 123 +6,350 to +9,537 ns, the other six
  -160 to +144 ns. In run 15 the threads on CPUs 114 and 115 carry +19.7 to +25.7 % in 3 of 8 starts. Intel
  run 11, the four steps with the source where malloc puts it (load5 and load6, cploop): threads +130 to
  +413 ns.
- Bullet 3: as in update7d.md. Intel at 2,560: +28.1 and +47.3 ns; at 2,816: -47.3 ns; at 3,072: -6.9 ns.
- Bullet 4, one basis (time): share = 1 - (difference in ns with the request) / (mean difference in ns without
  it, same run, same load). Intel: 91.6 % (run 10, cploop), 96.3 % (run 10, movsb), 96.7 % and 91.7 % (run
  11), and the run 8 values (the checker computed 91.4 % as the lowest of all). AMD: 77.0 % (run 10, reading
  threads: +3,944.6 against +17,144.9 ns), 86.3 % and 93.6 % (run 15, cploop and movsb, against the mean of the
  two starts), 92.6 to 94.9 % (run 16, by the start that serves as the base). The value for W at 0 in run 13 is est. 75.5 % (its step
  without the request comes from another run): it goes to part 2 with its "est." and does not set the range
  of part 1. In part 2 say once that the shares are in time, and give the pair-value basis beside it (Intel
  90 % or more, AMD 74 to 95 %).
- Bullet 6: Intel run 5, 72 reading threads, 16 query rows: +0.152, +0.184, +0.175 and +0.239 %, control
  -0.026 %. Slow-down of the visit 1.13 (Intel) against 2.196 (AMD run 11, "load3 read, 6 groups"). Scans:
  the Intel scan under the copy load is highest at 2,560 (+2.06 %), and the AMD scan under reading threads is
  highest at 2,560 (+170.09 %).

### 2.5 Finding 3 (subtitle: item 4, as now)

Heading:

> Finding 3. The AMD captures show K rows that arrive late from memory, and no extra TLB misses: in the C
> program a K-row read waits 383 cycles at the slow place against 60 cycles, and 0 of 246,302 K-row samples
> missed the TLB

Bullets:

1. You expected a TLB miss. The captures show no extra TLB misses at the reads of the K rows. In tron 0.019 %
   of the samples missed the first-level TLB at the slow place, against 0.024 % at the fast place [Ref12]. A
   small difference exists at the stores that fill the score array (0.82 % against 0.26 % of their samples).
   Not measured: the instruction TLB.
2. More K-row reads miss the first-level cache at the slow place. tron: 6.5 % against 1.7 % of the sampled
   K-row reads. C program: 24.0 % against 8.6 %, and no difference without the reading threads (1.7 % against
   1.8 %).
3. With the delay the hardware prefetcher sends fewer requests to memory: 108.6 for each 1,000 stores at the
   slow place against 179.3 at the fast place, under reading threads. This is an association, not a cause
   (part 2, section 6).
4. Intel CPU: no capture yet. The counter access is closed on delphi-3b35 (first open point). Charts of the
   captures: part 2, section 6.

### 2.6 Finding 4 (subtitles: item 1 and item 3, as now)

Heading:

> Finding 4. Intel CPU: the proposed prefetch fix changes the layer time by -1.52 to -0.00 % and the decode
> rate by -0.51 to +1.04 %, where a loss counts from +1.17 % and from -0.85 %. With AMX on, the slow offset
> differs from the fast offset by +0.32 % and +0.09 % in the layer time, for the arrays that the test moved

Bullets:

1. Item 1: fix build against base build, 8 pairs for each case [Ref2]. Layer time: -0.11 % and -0.00 % with
   AMX on (4 and 16 users), -0.38 % and -1.52 % with AMX off. Decode rate: -0.01 %, -0.51 %, +0.27 % and
   +1.04 %. 7 of the 8 comparisons show no loss of the size that counts. 1 is undecided: the interval of the
   -0.51 % (AMX on, 16 users) reaches from -1.27 to +0.24 %, past -0.85 %.
2. Limits of item 1: the build holds the draft of the fix. Its corrected form is not built and not measured.
   tron's timers were on in every run.
3. Item 3: AMX on, slow offset against fast offset, 6 rounds. Layer time: +0.32 % (-0.14 to +0.78 %) with 4
   users and +0.09 % (-0.20 to +0.37 %) with 16. Decode rate: -0.32 % and -0.31 %, undecided (the intervals
   reach to -1.02 % and -0.94 %).
4. Limit of item 3: the test moved the arrays of the loop that handles about 3.7 % of the key tokens with AMX
   on. It did not move the arrays of the AMX code path, so this result does not cover them. That run is not
   done (part 2, section 11). Charts of every comparison: part 2, sections 3 and 5.

Note: the table of section 5 has 6 comparisons with AMX on. Only 2 of them compare the slow offset with the
fast offset. The other 4 compare a run with the prefetch request against a run without it. Part 1 must not
print "6 of 6 contrasts" for the offset test. Say in section 5 which rows are which.

### 2.7 Wrong predictions and withdrawn statements

> Six predictions of the last three tests failed, and 13 statements of earlier versions are withdrawn. Part 2,
> section 9 gives each with its reason. One example of each. Predicted: the Intel effect grows with one extra
> 4 KiB array. Measured: it vanished. Withdrawn: "8 to 31 times smaller", a prefetch request that "removes it
> on both CPUs", and "the same kind of delay".

### 2.8 Open points and what waits for jhan

1. Run `sudo sysctl -w kernel.perf_event_paranoid=1` on delphi-3b35 for the capture on the Intel CPU, and set
   it back to 4 after it. The setting holds for the whole machine, and another account uses the machine.
2. Say whether the C program may run on a second AMD machine (andoria-11). It would show whether the size of
   the AMD loss belongs to andoria-07, which reads 214 to 234 GB/s of memory for each socket where andoria-11
   reads 359 to 364 GB/s.
3. Name a machine with root on an AMD CPU for the test of the hardware prefetchers, or say that this test is
   not wanted.
4. Say whether a test may use all 72 cores of the Intel socket (another account uses cores of it). It concerns
   reading threads and threads that only write with ordinary stores: there our 48 cores slow the Intel visit
   1.13 and 1.3 to 1.4 times, against 2.2 and est. 2.7 times in the AMD states. Under the copy loads our
   cores are enough.
5. Decide (part 2, section 11): the machine rule for andoria-07, the run that moves the arrays of the AMX code
   path, the build of the corrected fix, the files left on the test machines, the republishing of the old
   page.
6. Next tests that need no input (not started, part 2, section 11): W at several places of the second array on
   the Intel CPU (est. 10 minutes), the memory read time under the copy loads, and the cache group with the
   delay under the copy with ordinary stores (AMD).

Check for point 4, slow-down of the visit under the copy loads (the claims checker computed it; bind your own
values): Intel, 12 lab threads and 72 copy threads, runs 10 and 11: memcpy 1.62 to 1.66, ordinary stores 1.64
to 1.70, non-temporal stores 1.81 to 1.85, rep movsb 1.63 to 1.67. AMD, 8 lab threads and 16 copy threads,
runs 15 and 16: memcpy 1.41 to 1.42, non-temporal stores 1.52 to 1.58, ordinary stores 2.05 to 2.12, rep movsb
2.09 to 2.11. Print these in part 2, section 11, beside the full text of this open point, and add there: the
slow-down does not decide the delay on the AMD machine (reading threads on 4 cache groups: 2.09 times and
+0.13 %), so an equal slow-down would not prove an equal state.

### 2.9 Words used here: entries to add or change

- no loss of the size that counts, undecided: the words of the read-out rule for the tron runs. No loss: the
  whole interval of the difference stays on the good side of the yardstick (+1.17 % of the layer time, -0.85 %
  of the decode rate). Undecided: the interval reaches across the yardstick. Every run is complete in both
  cases. (The record writes "open" and "same" for these words.)
- standard error: the standard error of the mean pair value over the 30 rounds of one step. It does not hold
  the spread between two starts of the program.
- step, start: a step is one start of the program with one setting (30 rounds). Two starts of one setting are
  two steps.
- swapped pair: the same two places of W with the two sides exchanged. The sign of the difference must turn.
- malloc: the memory function of the C library. It chooses the place of a heap array.
- lab copy: ONE entry for the test copies of the C program (merge the entries "lab build", "lab program, lab
  copy" and the lab copy part of "kvmini4, lab copy"). Use the one name "lab copy" in part 1.
- MSR: write "Only the Linux kernel can write it".
- the four loads of rule 5 in section 1 above, in one entry "copy threads and write threads".
- pair value, control: "In finding 2 'pair' means these two places of W in one step" (not "findings 2 and 3").

Replace these phrases in part 1 and in the page's own text of part 2: "A newer build fixes the copy
instructions" -> "The newest lab copy sets the copy instructions in the program itself"; "decides the Intel
effect" -> "The Intel effect depends on"; "a mark against it" -> "an argument against one effect"; "stays
whole" -> "keeps its full size"; "failed by its letter" -> "failed: 1.20 is not less than the limit 1.2";
"the moved loop" -> "the loop whose arrays the test moved".

## 3. Figure 2 (part 1)

1. Name the copy code in the two labels: "AMD machine, other cores copy with non-temporal stores: +7.8 to
   +9.3 us at every place" and "Intel machine, other cores copy with ordinary stores, on the same axis".
2. Draw the three AMD points under the copy with ordinary stores (run 16: +2,160.1 ns at 64, +2,282.1 ns at
   1,088, +1,968.1 ns at 2,560) in the upper panel with their own mark (for example open diamonds) and one
   label: "AMD, copy with ordinary stores: +2.0 to +2.3 us as a mean, 2 of 8 threads carry it".
3. The label "none" in the lower panel becomes "inside -0.05 to +0.05 us", and the caption says "Shaded: the
   Intel effect lies inside -0.05 to +0.05 us and changes its sign".
4. Takeaway line: "Only the Intel curve crosses zero. At those places the AMD machine still loses +8.7 to
   +9.2 us while other cores copy with non-temporal stores, and +2.0 us as a mean while they copy with
   ordinary stores (one place measured, 2,560)."
5. Caption: add "The largest value of this scan is +0.33 us (+0.34 us under rep movsb)."
6. Chart labels 7 pt or more in print.

## 4. Part 2

1. Section 1 "Every check in time order". The last six rows say "A newer state row of the record. The texts of
   this page do not use it yet." That is false: the page uses them. Replace them by rows of the usual form
   (item 5, what was done, result with its numbers, load before), and add the rows for the two results of
   06:13 UTC (run 11 on delphi-3b35, run 16 on andoria-07). The correction rows of 05:47, 06:13 and 06:16 get
   one line each with a pointer to section 9.
2. Sections 3 to 7 (the item sections): under each heading add the quoted prompt item in the form of part 1,
   with the full text of the item. jhan asked for this in the prompt itself ("include my prompts as sub title
   of each section").
3. The page's own sentences that print withdrawn phrases as results (dump lines of the version of 06:59 UTC):
   - section 7 and section 9: "under a copy load the Intel CPU shows a place effect of the same kind (+2.03 to
     +2.07 % with W at 2,560)" -> "under a copy load the Intel CPU shows a place effect too (+2.03 to +2.07 %
     with W at 2,560). Whether it is the effect behind the AMD delay is not decided."
   - section 7: "This run did not exclude a small effect of the AMD kind. The later tests under a copy load
     showed one (above)." -> "This run did not exclude a small place effect. The later tests under a copy load
     showed a place effect (above). Whether it is of the AMD kind is not decided."
   - section 7: "Under load the curve is the known curve of the program without stream threads, about 25 times
     larger" -> drop "about 25 times larger" and keep the two values (+169.53 % against +6.90 % with W at 0,
     measured with two different lists of lab threads).
4. Section 10 says "A run on all 72 cores of the Intel socket: not run, and no longer needed", and section 11
   and part 1 ask jhan to decide on it. Keep one text. Section 10: "A run on all 72 cores of the Intel socket:
   not run. It waits for jhan (section 11). It concerns reading threads and threads that only write with
   ordinary stores, which our 48 cores do not bring to the AMD level. Under threads that only write with
   non-temporal stores the lab visit slows 3.2 to 4.3 times, but that load gives no delay on the AMD machine
   either."
5. Section 7, marks for and against one effect (the paragraph with "Marks that agree" and "Marks that
   differ"): name the layout in both sentences. With 24 lab threads and no added threads the AMD machine shows
   the delay in its second CPU half (+6.63 and +6.67 % as a mean of 24 threads), and the Intel machine shows
   none (+0.00 to +0.09 %). With 8 or 12 lab threads and no added threads neither machine shows an effect.
   Take "the kinds of load differ" out of the marks against one effect: under reading threads and under
   threads that only write with ordinary stores the Intel machine was not tried at the AMD load. Add to the
   mark with the rank correlation 0.43: "measured under two different copy codes, and with the second array of
   the Intel threads at places that were not set".
6. Under the quote of the record row of 06:16 UTC (both places): "This page computes +359.7 to +367.1 ns for
   the six starts (run 9 gave +359.7 ns and run 10 +360.5 ns). The largest value stays +0.37 us." Under the
   record quote with "93 to 95 %" for run 16: name the basis (time), as section 2.4 above says.
7. Section 7, control of the copy load: "28 of 28 readings of the threads that were seen in the C library lie
   in the C library" is circular. Write: "Mode copy on the AMD machine: the sampler read the 4 copy threads 28
   times. All 28 readings lie in one loop of the C library that stores with the non-temporal instruction
   vmovntdq." Change the row of section 2 in the same way.
8. Section 2: "The labels inside the three figures" -> "the two figures of part 1". Section 7: "The scan:
   values of Figure 2, panel of part 1" -> "The scan: the values of Figure 2 (part 1)". The row for the range
   of answer row 5 names both read-out files (run 10 and run 11).
9. The quoted record rows of the three newest subsections are single paragraphs of 2,571 to 4,609 characters.
   Before each, add a small table with one line for each prediction of that row: the prediction in plain
   words, the measured value, and "held" or "failed" (the table of Q1 to Q5 has this form already). Break
   each quoted row into bullets at its own labels ((1), (2), ... or Pv, Pw, Pa, X1 to X5). The words stay as
   they are.
10. Figure 4: the line under the chart tells how to read it and gives no takeaway. Write: "No comparison lies
    on the loss side. One decode rate comparison (AMX on, 16 users) is undecided: its interval reaches past
    -0.85 %."
11. Figure 8: the y axis label "W at 1,600" is cut to "t 1,600". Figure 19: the legend entries touch each
    other, and the label "Intel CPU: +0.1 to +2.1 %" overlaps the AMD curve. Figure 7: the x axis labels
    "+10 %", "+12 %" and "+14 %" touch (label every second tick).
12. Section 12 "How this version was checked": add the paragraph of section 6 below.

## 5. Print rules and narrow screens

1. In the print rules replace `td { overflow-wrap: anywhere; }` by `td { overflow-wrap: break-word; }`. The
   print cut 1,528 numbers in the middle (for example "1.63" as "1.6" and "3"). The render checker tested the
   change on a copy: 0 numbers cut, nothing wider than the print area, 256 printed pages in place of 275.
2. Add `ol { padding-left: 30px; }` to the print rules (the first digit of the list numbers 10 to 14 is cut).
3. Add `p:has(> b:only-child) { break-after: avoid; }` to the print rules, or give these heads the tag h4 and
   add h4 to the rule that keeps a head with its text.
4. Add `@media screen and (max-width: 700px) { .part1 .split { display: block; } }` (use the class name that
   the page has for the figure beside its bullets), so that a figure of part 1 stands above its bullets on a
   narrow screen.
5. Run the print check after all changes.

## 6. Section 12: text to add

> A second check read this page itself, in its version of 2026-12-04 06:59 UTC. Four checkers each had one
> view: the numbers, the claims of part 1, the wording and layout rules, and the print.
> FINAL-CHECK-COUNTS. The tables and step values of part 2 agreed with the raw run files
> in all compared cells (about 5,450 step cells and 1,732 thread values). The defects were in part 1: limits
> that it left out, labels of the read-out rule used as plain words, and type that was too small. This
> version holds the fixes. The fixes themselves were read by the main session, and no further full check ran
> on this version.

FINAL-CHECK-COUNTS (added 2026-12-04 08:10 UTC, after the skeptics finished; source: the journal of the workflow
run wf_a6125d5d-56e, 8 agents):

> They reported 56 findings: 6 on numbers, 15 on the claims of part 1, 25 on wording and layout, and 10 on the
> print. Four skeptics, one for each checker, then tried to refute each finding. They confirmed 46, confirmed 10
> in part, and refuted none.

Two corrections of this file, sent to the worker by message on 2026-12-04 08:05 UTC:

- Section 2.4, bullet 6: "+0.14 to +0.24 %" (5 starts) and "visit 1.13 to 1.16 times slower against 2.2 times".
- Section 2.8, open point 4, last sentence: "Under the copy loads the Intel visit slows 1.6 to 1.9 times from our
  48 cores, and the AMD visit 1.4 to 2.1 times." (not "our cores are enough").
- Section 3, point 2: draw the three AMD points only if no mark and no label overlaps. Otherwise the caption
  says: "Under the copy with ordinary stores the AMD mean is +2.0 to +2.3 us at 3 places (not drawn), and 2 of
  the 8 lab threads carry it." 

## 7. When done

Send a final message with: the print check result (printed pages, free px on pages 1 and 2, body type of part
1 in px and pt, type of the prompt), the word count of part 1 without the prompt, what you cut by rule 3 of
section 1, the values of yours that differ from mine, what of sections 4 and 5 is not done, and the search
result for these phrases in the page's own text: "open" as a verdict, "6 of 6", "none" for the Intel effect,
"no TLB miss", "under ordinary stores", "under non-temporal stores", "do not use it yet", "of the same kind",
"about 25 times larger". Add a README row through add-row.py as before.
