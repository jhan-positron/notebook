# Update 9 of the report page: the fixes after the second check of part 1 (version 2)

Written by the main session on 2026-12-04. Version 1 of this file is from about 10:20 UTC. THIS version 2 is
from 10:53 UTC (file time) and REPLACES version 1 in full. It changes single texts of the page version of 09:41 UTC
(sha256 322efb1fc8f90322). Everything else of update8.md stays.

## 0. Why, and why a version 2

Two checkers read the rewritten part 1 (the copy of 09:22 UTC, whose part 1 equals the version of 09:41 UTC),
and a skeptic tried to refute each finding. Every printed number of part 1 agreed with the raw files. The
defects are in sentences that I wrote in update8.md:

- The Short version and the heading of finding 2 said "under the same copy load" for two values that come from
  two copy codes (+0.37 us is the Intel value under rep movsb, +9.3 us is the AMD value under the copy with
  non-temporal stores), with 72 copy threads on one machine and 16 on the other.
- The Short version and the heading of finding 1 did not say what differs between 29.0 us and 11.8 us. Both
  values are measured WITH the reading threads. The difference is the place of the array W.
- Several limits were stated too narrowly or with a record label ("run 16"), and one value of finding 1 came
  from the first form of the program.

Why version 2: the second skeptic printed the texts of version 1 as one set. Part 1 then needed 4 pages (line
cost on page 1: Short version +1, row 2 +1, row 3 +2, row 4 +1, finding 1 bullet 3 +3, bullet 4 +1). The same
skeptic printed its own shorter texts as one set, with the page break before finding 2: page 1 had 136 lines
and 49 px free, page 2 had 93 lines and 47 px free, and "End of part 1" stood on page 2. Its test files are in
`/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad/recheck/skeptic-wording-print/`
(test name t-fin-m5; script mytest.py changes a copy of the page and prints part 1).

So this file has two kinds of text:

- **TESTED**: the skeptic's text, printed in the set t-fin-m5. Use it as it stands.
- **MINE**: a change of mine on top of the tested set, not printed yet. Each one has a fallback. Apply them in
  the order of section 2, each only if the print check still passes.

Facts of the layout that the skeptic measured:

- Page 1 takes no added line (49 px free, 45 px must stay free). Every text of page 1 must keep its present
  line count.
- With the three-line heading of finding 2, page 2 takes no added line (47 px free). With a two-line heading
  it has 61 px free, room for one more line.
- In finding 2 the bullet column is about 7 pt taller than the figure column. A line less in the bullets gives
  back only about 6 px. A line more costs a full line.
- Without the page break class, the three-line heading leaves two heading lines at the bottom of page 1. With
  the class, an overflow of page 1 makes a third page.

## 1. Part 1: the texts

Give the section of finding 2 the class "item pagebreak" (`<section class="item pagebreak">`). The style rule
`.part1 .pagebreak { break-before: page; ... }` exists already.

### 1.1 Short version (TESTED: keeps 6 lines)

> A C program of 489 lines reproduces the delay of tron (the inference program under test) on the AMD CPU:
> while other cores read memory, one visit of a data block takes 29.0 us (microseconds) with a work array at a
> slow place of its memory page and 11.8 us at a fast place. On the Intel CPU the proposed prefetch fix shows
> no loss of the size that counts in 7 of 8 comparisons, and 1 comparison is undecided. Why the delay shows on
> the AMD CPU only is answered in part, and a proved difference between the two systems is not covered: while
> other cores copy with the same instructions, the Intel machine loses +0.30 to +0.33 us for each visit and
> the AMD machine +7.9 to +9.3 us, and the cause of the larger AMD loss is not named.

### 1.2 Answer table

- Row 2 (TESTED: keeps two lines): "No task was running. "exploring" was a class label of the records. On disk
  the old page has your pick. Its published version is not changed (open point 5). The skill has both
  sentences [Ref9]."
- Row 3 (TESTED: keeps two lines): "Tested in part. With AMX on, the layer time shows no offset effect of the
  size that counts, and the decode rate is undecided (finding 4). The arrays of the AMX code path were not
  moved."
- Row 4 (MINE, 1 character longer than now): write "on the long C program" for "on the C program", and
  "(open point 1)" for "(first open point)". Fallback: leave the row as it is. Reason: the capture ran the
  long program kvhello (level 4, 1,694 lines, with the memory read test membw as the 24 reading threads). It
  did not run the 489-line program. Part 2, section 6 says so already.

### 1.3 Finding 1

Heading (TESTED: keeps two lines):

> Finding 1. A C program of 489 lines reproduces the delay on the AMD CPU: while other cores of the socket read
> memory, a visit takes 29.0 us with the array W at the slow place against 11.8 us at the fast place (+145 %)

Bullet 3. Fallback (TESTED: keeps four lines):

> Limit: W at 2,560 is slow in the C program too (+145 % with the first form of the program). tron is +1.8 to
> +3.3 % slower at 2,560 and 2,688 than beside 1,088. Finding 2 uses that place.

Bullet 3, the form I want if it keeps the four lines (MINE; it gives the scale of tron's value):

> Limit: W at 2,560 is slow in the C program too (+145 % with the first form of the program). In tron the loop
> is +1.8 to +3.3 % slower there than beside 1,088 (its slowest offsets: +6.0 to +8.2 %). Finding 2 uses 2,560.

Check values (file exec/results/amd-mech-20261130/andoria-b1a3/es-G-scan.txt, column "loop ticks per ready
visit"): offsets 1,024 and 1,152: 9,024.6 and 9,121.4. Offsets 2,560 and 2,688: 9,283.5 and 9,321.4, that is
+1.78 to +3.29 % above the two rows. Offsets 0 and 128 (the two slowest of the scan): 9,667.7 and 9,766.8,
that is +5.99 to +8.22 %. The earlier text "+0.08 to +0.49 %" is the same two offsets against the median of
the 32 offsets (9,275.75): keep that value in part 2 with its base named. The +145 % at 2,560 is run 9, step
"half A, 6 groups: W 2560 against 1088 (second peak)", +144.90 %, binary kvmini4.load (482 lines).

Bullet 4 (TESTED: keeps its lines; MINE: the words "give less or none" for "do not give it", 2 characters
more, fallback "do not give it"):

> Which load gives the delay: threads that read, threads that only write with ordinary stores (+52 to +162 %),
> and threads that copy with non-temporal stores (+54 to +113 %). The loads that give less or none: part 2,
> 7.5 Kinds of stream load on the AMD CPU.

Check values (W 64 against 1,088, no prefetch request, no extra arrays; skeptic script
scratchpad/recheck/skeptic-numbers-claims/f1_w64.py): the 9 memcpy steps of runs 11 to 15 give +54.37 to
+113.22 % (run 13, "C: copy 4 groups, W 64 against 1088": +113.22 %), and the one cpnt step of run 15 gives
+85.30 %. The old range "+54 to +102 %" was the range of run 11 alone. Bind the range over these 10 steps, and
correct part 2, 7.1 and 7.5 where they give the range of run 11 as the range of the load. The memcpy of the C
library ran non-temporal stores on this machine (instruction sample of run 15: 28 of 28): part 2 says so, and
part 1 need not.

### 1.4 Finding 2

Heading (TESTED with the page break class: three lines):

> Finding 2. Why only on the AMD CPU: answered in part, and a proved difference is not covered. While other
> cores copy with non-temporal stores, the Intel machine loses +0.30 to +0.33 us for each visit and the AMD
> machine +7.9 to +9.3 us. Not answered: whether both are one effect, and why the AMD loss is larger

Heading, last fallback only (TESTED: two lines, page 2 then has 61 px free):

> Finding 2. Why only on the AMD CPU: answered in part. Same copy instructions: the Intel machine loses +0.30
> to +0.33 us for each visit, the AMD machine +7.9 to +9.3 us. Not answered: whether both are one effect, and
> why the AMD loss is larger

Bullet 1. Fallback (TESTED: 7 lines, one less than now), with one change that must stay ("under the copy
loads" for "of this finding", because the values under reading threads have W at 64 and at 0 too):

> The two values of the heading come from the same copy instructions on both machines (non-temporal stores, set
> in the program itself, two starts each). The AMD loss is 24 to 31 times the Intel loss. W stands at 2,560
> against 1,088 in all values under the copy loads. The largest Intel mean of all runs is +0.37 us (rep movsb,
> an earlier lab copy, six starts).

Bullet 1, the form I want (MINE; about 25 characters shorter than the fallback; it names the thread counts and
gives up the +0.37 us, which stays in part 2, 7.2):

> The two values of the heading come from the same copy instructions on both machines (non-temporal stores set
> in the program itself, two starts each), with 72 copy threads on the Intel machine and 16 on the AMD machine.
> The AMD loss is 24 to 31 times the Intel loss. W stands at 2,560 against 1,088 in all values under the copy
> loads.

Bullet 2. Fallback (TESTED: one line longer than now, paid by the shorter last bullet below):

> Limit: under the two other copy codes (copy with ordinary stores, copy with rep movsb) the AMD value is +2.0
> to +3.0 us as a mean of 8 lab threads. 2 to 4 of these threads have the whole loss (+6.3 to +9.5 us in the
> test of Figure 2), and the others lose nothing. With the query row source where malloc puts it, all 12 Intel
> lab threads lose under the copy with ordinary stores (+0.13 to +0.41 us).

Bullet 2, the form I want (MINE; about 23 characters longer than the fallback; it is exact on the starts and
on the threads):

> Limit: under the two other copy codes (copy with ordinary stores, copy with rep movsb) the AMD value is +2.0
> to +5.5 us as a mean of 8 lab threads in 10 starts. 2 threads have the loss in every start (+4.4 to
> +10.2 us), 2 more have it in part or in full in 4 starts, and 4 lose nothing. With the query row source where
> malloc puts it, all 12 Intel lab threads lose under the copy with ordinary stores (+0.13 to +0.41 us).

Check values (skeptic script scratchpad/recheck/skeptic-numbers-claims/f3_threads.py; a swapped pair counts
with its sign turned). The 10 steps of run 15 and run 16 under cploop and movsb with W at 2,560 and 1,088:
means +1,968.1 to +2,957.3 ns in 9 steps, and +5,478.0 ns in the step "B: cploop 4 groups, pair swapped, W
1088 against 2560" of run 15. Threads on CPUs 122 and 123: +4,361 to +10,994 ns in the 10 steps (CORRECTED on 2026-12-04 after the worker and the last reader: this file said +10,216 ns before, and the largest value is +10,994 ns in the swapped cploop step of run 15, so my form of bullet 2 above must read "+4.4 to +11.0 us", as the page prints it) (lowest: run
15, "B: movsb 4 groups, W 2560 against 1088", CPU 123). Threads on CPUs 114 and 115: +2,294 to +2,978 ns in 3
steps (run 15: movsb, cploop repeat, movsb repeat), +10,273 and +11,744 ns in the swapped cploop step, and
-160 to +281 ns in the other 6 steps. Threads on CPUs 98, 99, 106, 107: -60 to +293 ns in all 10 steps. Bind
your own values, and say in part 2, 7.2 or 7.10 which CPUs these are (cache groups).

Bullet 3 (TESTED: keeps its lines): "The Intel effect depends on the place of a second array, the query row
source (4 KiB, Figure 2). Two AMD starts at one place differ by up to 0.9 us, so an influence of the Intel size
could not be seen there."

Bullet 4. Fallback (the text of now with one number changed; the 77 % is the value under reading threads with
W at 64, and it does not belong to the copy loads of this finding):

> A prefetch request 8 rows ahead removes 91 % or more of the Intel effect and 86 to 95 % of the AMD delay
> under the copy loads (shares of the loss in time).

Bullet 4, the form I want (MINE; about 60 characters longer than now):

> A prefetch request 8 rows ahead removes 91 % or more of the Intel effect and 86 to 95 % of the AMD delay
> under the copy loads, as shares of the loss in time (77 % under reading threads, Figure 1).

Check values (AMD, W at 2,560, copy loads): run 15 cploop 86.3 %, movsb 93.6 %; run 13 (memcpy copy) 88.5 and
90.3 %; run 16 92.6 to 94.9 %. Other states: run 13 with W at 64 81.2 %; run 10 (reading threads, W at 64)
77.0 %. Intel, all 6 steps with W at 2,560 (runs 8, 10, 11): 91.6 to 106.2 %. Bind your own.

Last bullet (TESTED, 14 characters shorter than now): "For and against one effect, and what is not tested:
part 2, 7.2 The place effect on the Intel CPU."

Limits bullet (TESTED: keeps four lines):

> Limits. One machine of each CPU type. The pair W at 2,560 against 1,088 was chosen after the results: it
> gives the highest value in two of the three scans under load (not in the AMD scan under threads that copy
> with non-temporal stores: highest at 0), and it moves W to another memory page as well as to another offset.
> Under reading threads the Intel machine shows +0.14 to +0.24 % (control -0.03 %), but they slow its visit
> 1.13 to 1.16 times, against 2.2 times on the AMD machine. The loads are not equal.

Figure 2 (TESTED: the label stays inside the chart, title and takeaway keep their lines): title "Loss for each
visit by the place of the query row source". Label of the diamonds: "AMD, copy with ordinary stores: +2.0 to
+2.3 us as a mean, the loss is in 2 of the 8 threads". Takeaway: "... and +2.0 us as a mean while they copy
with ordinary stores (one of those places measured: 2,560)."

### 1.5 Finding 3 (MINE, a few characters each; fallback: the text of now)

- Heading: "in the long C program" for "in the C program".
- Bullet 1 (TESTED: keeps its three lines): "TLB at the reads of the K rows: in tron 0.019 % of the samples
  missed the first-level TLB at the slow offset (512), against 0.024 % at the fast offset (2,304) [Ref12]."
  The rest of the bullet stays.
- Bullet 2: "Long C program kvhello: 24.0 % against 8.6 % ..." for "C program: 24.0 % against 8.6 % ...".

### 1.6 Finding 4 (TESTED: all three keep their lines)

- Heading: "... With AMX on, the slow offset differs from the fast offset by +0.32 % and +0.09 % in the layer
  time (4 and 16 users), for the arrays that the test moved".
- Bullet 1: "Item 1: fix build against base build in 4 cases, 8 pairs of runs each [Ref2]. ..." (the rest
  stays).
- Bullet "Item 3": "Item 3: AMX on, slow offset against fast offset, 6 rounds, 4 and 16 users. Layer time: no
  difference of the size that counts. Decode rate: -0.32 % and -0.31 %, undecided (the intervals reach to
  -1.02 % and -0.94 %)."

### 1.7 Open point 4 (TESTED: keeps two lines)

> Say whether a test may use all 72 cores of the Intel socket (another account uses cores of it). It concerns
> reading threads and threads that only write with ordinary stores: on our 48 cores they slow the Intel visit
> less than they slow the AMD visit.

### 1.8 Words used here (folded: no printed line)

- "slow place, fast place: The place of the moved work array where the visit is slow or fast. In the C
  program: the softmax array W at offset 64 and at offset 1,088. In tron (the captures and item 3): its work
  arrays at offset 512 and at offset 2,304, also written slow offset and fast offset."
- "pair value, control: The pair value is the visit time with W at the first offset minus the visit time with
  W at the second offset, in percent of the second. In findings 1 and 2 "pair" means two places of W in one
  step. In finding 4 a pair is one run of each of two builds. A control is a pair with W at 1,088 on both
  sides. It shows the zero point of the measurement."
- "scan, setting, slow setting: A scan is a row of steps over many settings of one array: 64 offsets in the
  scans of the short programs, 34 offsets of W in the scans under load, 15 places of the query row source in
  Figure 2. The rule for the scans of the short programs, fixed before the runs: a setting is slow when its
  whole 97.5 % interval lies above +1.0 % of the median visit time."
- New: "case, comparison: A case is AMX on or off with 4 or 16 users (4 cases). Each case gives 2 comparisons:
  one of the layer time and one of the decode rate."
- New: "long C program: kvhello (1,694 lines), the program before the short forms. The captures ran it at
  level 4, with the memory read test membw as its reading threads."
- The print keeps the list folded, so a reader of the paper gets no definition. Print a copy of the list at
  the start of part 2 that shows in print only, and let the line of part 1 read in print "Words used here:
  printed at the start of part 2". This must add no line to part 1.

## 2. Order of work for part 1

1. Apply every TESTED text and the page break class. Run the print check. Expected: 2 pages for part 1, about
   49 px free on page 1 and about 47 px on page 2.
2. Then try my forms one by one, in this order, and keep each one only if part 1 still has 2 pages with 45 px
   or more free on each page and no text of page 1 gains a line:
   a. finding 2, bullet 4 (the 86 to 95 % with the note on the 77 %). If the long form does not fit, the
      fallback of bullet 4 is REQUIRED (the number 77 must not stand as the lower end for the copy loads).
   b. finding 2, bullet 1 (thread counts; gives up the +0.37 us).
   c. finding 2, bullet 2 (the 10 starts and the threads).
   d. finding 1, bullet 3 (the scale of tron's value).
   e. finding 3, heading and bullet 2 ("long C program"), and row 4.
   f. finding 1, bullet 4 ("give less or none").
3. If a, b and c do not fit together with the three-line heading, you may free lines in this order: move the
   last sentence of bullet 2 (the 12 Intel lab threads) to part 2, 7.2; then shorten open point 5 to "Decide
   the five points of part 2, section 11." Use the two-line heading only as the last step.
4. Do not cut a sentence that starts with "Limit". Body type stays 11.5 px or more, the prompt 10 px or more.
5. Tell me which of my forms are in the page and which fallbacks.

## 3. Part 2

1. Section 12: replace the sentence "The fixes themselves were read by the main session, and no further full
   check ran on this version." by the text of section 4 below. In the list of the pieces that left part 1,
   drop the labels "(rule 3 a)" to "(rule 3 d)": the reader does not know these rules. Add to that list what
   update 9 moved out of part 1 (for example the +0.37 us).
2. 7.2 (and where else the page says it): the +0.37 us, +9.3 us pair must not stand as a comparison "under the
   same copy load" or "in the same mode". Search the page's own text for "same copy load". Where 7.2 gives the
   largest AMD value of the copy runs, the value over all copy runs is +9.95 us (run 14, step "A: load4 extra
   0, copy 4 groups, W 2560 against 1088", memcpy). Say which runs a largest value covers.
3. Where part 2 prints tron's "+0.08 to +0.49 %" at 2,560 and 2,688, name the base (the median of the 32
   offsets of the scan), and add the values against the rows beside 1,088 (section 1.3 above).
4. 7.2 or 7.10: add the thread values under the two other copy codes on the AMD machine as a small table (10
   steps, the three thread groups of the check values in 1.4), if no table shows them yet.

## 4. Section 12: text to add

> A third check read the rewritten part 1 (page copy of 2026-12-04 09:22 UTC). Two checkers each had one view:
> numbers with claims, and wording with the print. THIRD-CHECK-COUNTS Every printed number of part 1 agreed
> with the raw files. The defects were in sentences of the main session: a comparison "under the same copy
> load" of two values from two copy codes, a first sentence that did not say what differs between the two
> visit times, and limits that were too narrow. One skeptic also printed the first fix texts of the main
> session: part 1 then needed four pages, so this version uses shorter texts. After these fixes one more
> reader agent compared the changed sentences with the raw run files (page version of 2026-12-04 11:27 UTC).
> It found no wrong number and reported 5 defects of scope and wording, 2 of medium weight and 3 of low
> weight: "tron" for a value of tron's row loop, values of lab copies that read as values of the 489-line
> program, a prefetch share that was not tried under one copy code, and two sentences of this section. This
> version holds the fixes for all 5. No reader checked those last fixes: the main session read them and
> looked at the two printed pages. On 2026-12-04 at 18:00 UTC, after a question of jhan, the answer row of
> item 3 got a clearer wording. Workflow C of the next paragraph read a later form of that row and confirmed
> two defects in it. This version holds the fixes.

Read the counts at generation time from the one line of this file that starts with the marker
`THIRD-CHECK-COUNTS:` (below), and print the text after the marker in place of the word THIRD-CHECK-COUNTS
above. While no such line exists, print: "The verdicts of one skeptic were not complete when this version was
made."

THIRD-CHECK-COUNTS: They reported 24 findings: 8 on numbers and claims, and 16 on wording and the print. Two skeptics, one for each checker, then tried to refute each finding. They confirmed 20, confirmed 4 in part, and refuted none.

## 5. When done

Send a final message with the print check result (pages, free px on pages 1 and 2, type sizes), which of my
forms are in the page and which fallbacks, what you cut, the values of yours that differ from mine, and what
is not done. Add a README row through add-row.py.

## 6. Update 9b: the fixes after the last reader (added by the main session, 2026-12-04, after 12:07 UTC)

One more reader agent compared the changed sentences of the page version of 11:27 UTC (sha256 f5031e19dae8ffe6)
with the raw run files. It found no wrong number and 5 defects of scope and wording. Its report is the last
message of the agent final-reader-9. It printed every replacement text on a copy of the page: page 1 keeps 136
lines and 49 px free, page 2 keeps 47 px free (its files:
`/tmp/claude-0/-home-jhan-workspace-intel-AMX-muse-glimmer/62013e3d-656a-4524-adf5-03b755751b4e/scratchpad/final9/reader/print/`,
tests t-short and t-long6c, scripts ptest.py and moresets.py).

Texts of part 1 to replace (where part 2 repeats a bullet word for word, change it there too):

1. Finding 1, bullet 3 (4 lines as now). The value is the time of tron's row loop, not of tron: the layer time
   of the same four scan rows differs by +0.72 to +0.94 % (column "layer us": 224.63, 224.93, 226.75, 226.54).
   > Limit: W at 2,560 is slow in the C program too (+145 %, first form of the program). tron's row loop is
   > +1.8 to +3.3 % slower at 2,560 and 2,688 than beside 1,088. Finding 2 uses 2,560.
2. Finding 1, bullet 4 (2 lines as now). The write and copy values come from lab copies, not from the 489-line
   program.
   > Which load gives the delay: threads that read, and in lab copies threads that only write with ordinary
   > stores (+52 to +162 %) and threads that copy with non-temporal stores (+54 to +113 %). Less or none: part
   > 2, 7.5 Kinds of stream load on the AMD CPU.
3. Finding 2, bullet 1 (7 lines as now): "(non-temporal stores set in a lab copy of the program, two starts
   each)" for "(non-temporal stores set in the program itself, two starts each)".
4. Finding 2, bullet 3, second sentence (4 lines as now): "Two AMD starts at one place differ by up to 0.9 us,
   so an influence as small as the Intel one would not show."
5. Finding 2, bullet 4 (5 lines, one more than now: the reader measured that the bullet column has room for
   this one line, and page 2 keeps 47 px free). No Intel step ran the request under the copy with non-temporal
   stores (the 6 Intel steps with the request: memcpy twice, cploop three times, movsb once).
   > A prefetch request 8 rows ahead removes 91 % or more of the Intel effect (not tried under the copy with
   > non-temporal stores) and 86 to 95 % of the AMD delay under the copy loads, as shares of the loss in time
   > (77 % under reading threads, Figure 1).
   Fallback if the print check fails (4 lines): "A prefetch request 8 rows ahead removes 91 % or more of the
   Intel effect (not tried with non-temporal stores) and 86 to 95 % of the AMD delay under the copy loads, as
   shares of the loss in time."

Section 12: the texts changed in this file (section 4 and the marker line) and in update8.md (section 6 and
its counts block). The order now reads: the checkers reported, then the skeptics tried to refute. A new run of
the generator takes them in. Check that the page shows no warning for section 12.
