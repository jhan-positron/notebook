# State of the worker fork "report" on update 9

Written by the worker fork "report". Times are in the record rows of README.md, not here.

## Short version

Update 9 (the fix list report/update9.md, version 2) is on the page. Part 1 prints on two pages, with 52 px
free on page 1 and 49 px free on page 2. One form of the main session is not in part 1 (bullet 3 of finding 1
with the scale of tron's value), and one is in a shorter form (bullet 2 of finding 3 without the name
kvhello).

## Words used here

- part 1, part 2: the two parts of the report page. Part 1 is the two-page summary. Part 2 is the record.
- TESTED text, MINE form: the two marks of update9.md. A TESTED text was printed by the second skeptic of the
  third check. A MINE form is a change of the main session on top of it, with a fallback.
- switch: a key of the dict FIT8 in part8.py. It chooses one of two texts of part 1.
- trial page: a copy of the page that the generator writes to another path, for a print check before the
  real page is written.
- print check: the script exec/intel-amd-diff-20261202/print_check.py. It prints the page to a PDF with a
  headless browser. It reports the page count and the free room on the pages 1 and 2. Run it without --keep.
- kvhello: the long C program of the captures (1,694 lines).

## Where each step of update 9 landed

1. Bound numbers: the block "update 9" at the end of part8.numbers(), with the prefix "p9_". The function
   thread_ns() of part8.py reads the lines of each thread from the text of a kvmini4 run.
2. Texts of part 1: part8.part1(). The switches of update 9 are the last keys of FIT8:
   - f2_b4_note (form a), f2_b1_counts (form b), f2_b2_exact (form c), f1_b3_scale (form d), f1_b4_less
     (form f). True = the form of the main session.
   - long_c_row4, long_c_h3, long_c_b2 (form e in three places). long_c_b2 is "short" ("Long C program:"),
     "kvhello" (with the name) or None (the tested text).
   - f2_b2_no_intel, open5_short, f2_h_two: the three ways to free lines of section 2, step 3 of the note.
   - break_before "f2" gives the section of finding 2 the class "item pagebreak".
3. Words list: the list WORDS of report_text.py (three entries replaced, two new). Its copy for the print
   stands after the head of part 2 in report_text.build() (section class "printonly"). The style rules
   ".scr", ".prn" and ".printonly" are in the style sheet string of gen_report.py.
4. Section 12: part8.numbers() reads the text of section 4 of update9.md and the line that starts with
   "THIRD-CHECK-COUNTS:" into D["p8"]["s12_text9"]. Without that line the page prints the sentence on the
   verdicts that were not complete. part8.part2() prints the text, and the list of the pieces that left
   part 1 (the dict CUT_WORDS, without the rule labels).
5. Part 2: part8.part2() for section 7.2 (shares of the prefetch request for each state, the largest means of
   all copy runs with their runs, thread_table() with the lab threads of the 10 steps under the two other
   copy codes). report_text.py for 7.1, 7.5, 7.18, 7.26, point 11 of section 9, and reference 17.
6. Input key update9_spec in exec/results/intel-amd-followup-20261203/report-inputs.json.

## Print trials of update 9 (free room on page 1 and on page 2)

- All TESTED texts, with the required number change of bullet 4 of finding 2: 52 px and 49 px.
- With form a: 52 px and 43 px. With the forms b and c added: 52 px and 43 px.
- With the sentence on the 12 Intel lab threads moved to part 2 (step 3 of the note): 52 px and 49 px.
- With form d: 46 px and 49 px. Bullet 3 of finding 1 then has five lines, so the tested fallback is in.
- With all of form e: 35 px on page 2. The name kvhello in bullet 2 of finding 3 costs one line. Row 4, the
  heading of finding 3 and "Long C program:" in bullet 2 keep 49 px.
- The page as written: 52 px and 49 px, 275 printed pages, body type 11.5 px, prompt 10 px, chart labels
  7.08 pt or more.

## State of update 9

- All steps are done. The real page is written and print-checked.
- New check scripts in report/check-tools/:
  - diff9.py: the text blocks of part 1 that differ between two page files (used against the tested print of
    the skeptic).
  - nocount.py: builds a trial page as if update9.md had no line THIRD-CHECK-COUNTS. It changes no file.
  - p2look.py: prints the text of the page from the first hit of a regular expression.
- Backups of the generator files, of the page and of the inputs before update 9 are in the scratchpad of the
  session (folder "before9"). A reboot can clear the scratchpad.

## What deviates from update9.md

- Form d is not in part 1. Part 2 gives the scale of tron's value (section 7 under bullet 3 of finding 1,
  7.18 and 7.26).
- Bullet 2 of finding 3 says "Long C program:" without the name kvhello.
- Bullet 2 of finding 2 gives "+4.4 to +11.0 us" for the two threads that always have the loss. The note had
  "+10.2 us". The largest value is in the swapped step of run 15 under the copy with ordinary stores.
- Bullet 2 of finding 2 says "4 stay inside -0.1 to +0.3 us" for "4 lose nothing". The four threads show
  -97 to +293 ns in the 10 steps (the note had -60 to +293 ns).
- The last sentence of bullet 2 of finding 2 (the 12 Intel lab threads) stands in part 2, 7.2 only.

## Update 9b (section 6 of update9.md)

- Five texts of part 1 changed after the last reader: bullets 3 and 4 of finding 1, bullets 1, 3 and 4 of
  finding 2. They are in part8.part1(). The pieces that part 2 shares with part 1 changed with them (the
  full forms under "Finding 1 of part 1 in full" and "Finding 2 of part 1 in full").
- Bullet 4 of finding 2 is in its long form (five lines). The switch f2_b4_note of FIT8 chooses it. False
  gives the fallback in four lines, without the share under reading threads.
- The words "not tried under the copy with non-temporal stores" are bound to the step lists. part1() gives a
  warning when a step of an Intel run with the prefetch request has the stream mode cpnt. The Intel runs 6 to
  11 hold 12 steps with the request: 7 under memcpy, 3 under the copy with ordinary stores, 1 under rep movsb
  and 1 in a step list of the mode "read".
- Two more sentences of part 2 changed for the same defects, beyond the word-for-word repeats
  (report_text.py):
  - Subsection 7.26 says "tron's row loop is" for "tron is".
  - The paragraph of subsection 7.1 on the kinds of load says that its values come from lab copies of the
    program (runs 11 to 15), and it says "the copy code that a lab copy sets itself".
- Section 12: the generator read the changed texts of update8.md (section 6) and of update9.md (section 4
  and the line THIRD-CHECK-COUNTS). No code changed for it, and no warning shows.
- Print check of the page as written: 52 px free on page 1 and 49 px on page 2, 275 printed pages.
- Backups of the state before update 9b are in the scratchpad of the session (folder "before9b").

## Earlier: the state note of update 8

Written by the worker fork "report". Times are in the record rows of README.md, not here.

### Short version

Update 8 (the fix list report/update8.md) is on the page. All twelve points of its section 4 and the print
rules of its section 5 are done. Nothing of update 8 is left for a later step.

### Words used here

- part 1, part 2: the two parts of the report page. Part 1 is the two-page summary. Part 2 is the record.
- trial page: a copy of the page that the generator writes to another path, for a print check before the
  real page is written.
- print check: the script exec/intel-amd-diff-20261202/print_check.py. It prints the page to a PDF with a
  headless browser. It reports the page count and the free room on the pages 1 and 2.

### Files of the generator

- gen_report.py: numbers, charts, tables, the style sheet, the main program.
- report_text.py: all prose. build() makes the page, part2_updates() makes the texts of part 2.
- part7c.py: numbers and charts of the updates 7c and 7d.
- part2_7cd.py: the three newest subsections of section 7 (cache-ways test, control of the copy load, place
  of the query row source).
- part8.py: update 8.
  - numbers() holds the bound numbers with the prefix "p8_".
  - part1() builds part 1 from the texts of update8.md section 2.
  - part2() builds the pieces of part 2 that update 8 adds.
  - finish() numbers the subsections, resolves the links and renumbers the figures.
  - pred_ways(), pred_copy() and pred_qsrc() build the three tables of predictions in plain words.
  - rowq() breaks a record row into bullets at its own labels.

### Where each step of update 8 landed

1. Bound numbers: part8.numbers(), called from gen_report.build_numbers().
2. Part 1 texts: part8.part1(), called from report_text.build(). The dict FIT8 of part8.py holds the
   switches of the cuts. The first four switches are the cuts (a) to (d) of rule 3 of update8.md section 1.
3. Type sizes of part 1 and the print rules: the style sheet string in gen_report.py.
4. Figure 2: part8.chart_qsrc().
5. Section 12 with the counts of the final check: part8.numbers() reads the sentence from the block
   "FINAL-CHECK-COUNTS" of update8.md into D["p8"]["final_counts"]. part8.part2() prints it in the slot
   "s12". report_text.build() appends that slot to section 12.
6. Part 2 points of update8.md section 4: report_text.py (old texts), part2_7cd.py (the three newest
   subsections), part8.part2() (new pieces), gen_report.py (table cells with the words of the rule, three
   chart fixes, the short label of one row of the AMX chart).

### State

- All steps are done. The real page is written and print-checked.
- The check scripts are in report/check-tools/ (copies from the scratchpad of the session):
  - own.py and ownh.py: a phrase in the page's own text against quoted text, with the heading above each hit.
  - cutnum.py: numbers that the print cut at a line end. Control: it finds 4 cuts in the page version before
    update 8 and 0 in the page with update 8.
  - fontmin.py: type sizes of printed pages. wc1.py and wcs.py: word counts of part 1.
  - figpage.py, render.py, clip.py: find, render and clip printed pages.
- Backups of the generator files before update 8 are in the scratchpad of the session (names "*.before8.*").
  A reboot can clear the scratchpad.

### What deviates from update8.md

- Part 1 is shorter than the texts of update8.md section 2. An earlier step of this work counted about 2,150
  to 2,200 words in these texts. Part 1 of the page holds 1,769 words of running text at a body type of
  11.5 px. Section 12 of the page lists every piece that left part 1, with its place in part 2.
- The pointers of part 1 to whole sections name the section number. The section title is in the tip of the
  link, not in the visible text. A visible title costs lines of part 1.
- Section 2 has no row for the count of the sampler readings (28), because part 1 no longer prints it.
