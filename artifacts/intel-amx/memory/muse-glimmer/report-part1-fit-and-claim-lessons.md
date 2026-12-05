---
name: report-part1-fit-and-claim-lessons
description: "My lessons of 2026-12-04 from the Intel AMD follow-up page: print-test part 1 texts before a worker gets them, compare two machines only with one matched pair, name the measure and the program form behind each value, and plan a last reader for every round of new sentences"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 62013e3d-656a-4524-adf5-03b755751b4e
  modified: 2026-12-05T04:35:53.876Z
---

My own lessons (not jhan's words) from three check rounds on the page `intel-amd-followup-report.html` on 2026-12-04. In every round the printed numbers agreed with the raw files, and the defects were in sentences that I had written for part 1.

- **Print-test my part 1 texts before I send them.** Twice I sent texts that did not fit two US Letter pages: once I guessed "about 1,450 words" where a script counted about 2,200, and once a skeptic printed my fix texts and part 1 needed 4 pages. A worker then loses a round on cuts. Count words by script, and print a copy of the page with the new texts (the earlier skeptic's scripts `mytest.py` and `print_part1.py` under the session scratchpad did this; `print_check.py` of [[html-print-check-recipe]] counts the free px). A part 1 that meets the page limit only through 10 px type is a defect too: keep the body at 11.5 px or more.
- **A headline that compares two machines takes ONE matched pair.** Same program build, same mode, the thread counts named, the number of starts named. Never put the largest value of one run set beside the largest of another ("at most +0.37 us against up to +9.3 us" mixed two copy codes and 72 against 16 copy threads). See [[kvhello-kvmini-amd-offset-repro]].
- **Name the measure and the program form behind each value.** "tron is +1.8 to +3.3 % slower" was the time of tron's row loop (the layer time differed by +0.7 to +0.9 %). "The C program" was three programs (the 489-line program, lab copies, the long program kvhello). A range must say which runs it covers ("+54 to +102 %" was one run of five).
- **Say what differs between two values.** "29.0 us in place of 11.8 us while other cores read memory" hid that both values had the reading threads and that only the place of one array differed.
- **Every round of new sentences needs a last reader.** After each fix round a fresh reader found new overclaims in the sentences I had just written. Plan one reader agent for the changed sentences only (about 35 minutes), give it the raw files and the earlier parsers, and have it print its replacement texts. Then say in the page which fixes no reader has seen.

**Why:** jhan reads part 1 closely and has corrected labels used as plain words and claims wider than their data ([[one-system-only-prove-the-difference]], [[investigation-report-content-rules]]). Each lost round cost 30 to 90 minutes of a long session.

**How to apply:** before a report worker gets part 1 texts, run the word count and one print test. Before a headline compares two systems, write down the pair (build, mode, threads, starts) and check that both values come from it.

**Added 2026-12-04, evening (page of the Intel perf capture, my own lessons):**

- Three numbers that I typed into the record by hand were wrong or unclear: "14 main measures" for 12, "1,020 cycles
  and 83 %" for 1,017 and 84 %, and four control values without their kind. The page generator took the same
  numbers from the JSON files and was right, and the peer session found the wrong count too. Write the numbers of a
  record section from the numbers file of the generator (`*-numbers.tsv`), not from memory.
- "None of these measures differs" was wider than its data (7 of 9 said "no difference", one "differs", one "not
  resolved"). For every "all" or "none" sentence let the generator count the words of the read-out.
- "Of the same kind as the AMD effect" needed the respect in which it is the same, and the detail that differs (the
  counted misses rise on AMD and not on Intel).
- I wrote three estimated times into the record. Run `date -u` first, then write the time
  ([[timed-runs-keep-side-commands-off]]).

**Added 2026-12-04, night (two review workflows on my texts about the Intel capture; my own lessons):**

- A counter name can hide what it leaves out. The Intel event `MEM_LOAD_RETIRED.L1_MISS` leaves out the reads that
  found their line in a fill buffer (`FB_HIT` was the larger count: 380.9 against 232.3 for each 1,000 K rows read). I
  had written "the core does not miss more often". Before such a sentence, check how the counters divide the events,
  and name a measure by what it counts. Compare two CPUs only by like measures (the AMD share of sampled misses
  includes the reads that found a fill in work).
- A TLB or cache sentence names its access kind: reads, stores or instructions. The Intel capture counted TLB events
  of reads only, and the one small TLB difference of the AMD capture is at stores. "No TLB measure differs" needed
  "of the reads" and "stores were not counted".
- "Tested and not confirmed" names the part that the test covers. My cache hypothesis was tested for reads only: the
  C program writes the arrays S, Q and W before it reads them, so a line that left the cache comes back through a
  store, and the capture had no counter for stores that miss.
- Part 1 of this page has no free line. Each new clause in part 1 needs the print check at once
  ([[html-print-check-recipe]]). Measured capacities of this layout: about 92 to 96 characters for each line in the
  right cell of the answer table, 126 to 130 in a full-width bullet, 121 to 125 in a heading.
- Check a review finding against the raw file before the change. The checking agents refuted 4 of about 130 findings,
  and one "better fix" named number names that did not exist.
- A time range in a record row is a time too: I wrote "between 22:50 and 23:45 UTC" without a look at the clock or at
  the file times ([[timed-runs-keep-side-commands-off]]).

**Added 2026-12-05 (third review workflow on the capture sentences, 22 of 27 findings real; my own lessons):**

- Two kinds of samples of one event can disagree. The precise samples of `MEM_LOAD_RETIRED.L1_MISS` at the K-row reads
  gave 1.5 to 4.8 times the value of the load samples for the same kind of read. Name a sample row by its event, and
  print the gap with computed values. Do not give the row a label that claims what the event leaves out.
- "Tested" or "not tested" for an array names the case. A line that left the cache comes back through its next
  access: a read (the read counters see it) or a store (the capture had no counter for it).
- A measure outside the main measures can still decide the verdict line: the measure of a method check does. Read the
  rule before a sentence says "does not decide".
- A yardstick sentence says which rows have which relative part. Two captures of one page used 1.17 % and 0.9 %.
- A new sentence in part 1 that names "the rule" needs the owner of the rule when part 1 names more than one rule.
- I typed the start time of a workflow one minute off into a record row. The file time of its script gives the time
  ([[timed-runs-keep-side-commands-off]]).

**Added 2026-12-05 (final page of the second test of item 3):**

- Print-check a trial page as soon as a new read-out changes part 1. `pdf_lines.py` in the session scratch folder
  listed the printed rows, so the row that grew was visible. One new sentence in an answer row cost 13 px.
- Start the independent check on a frozen copy of the page text and of the read-outs while the last queue still runs.
  Name in the prompt what is out of scope. Then say in the page which check read which copy: my first sentence in
  section 12 let the reader think that the check covered the last queue.
- The journal of a workflow (`subagents/workflows/<run id>/journal.jsonl`) holds each finished agent result. It can be
  read before the workflow ends.
- `publish_files` takes a file only from the working directory or the session scratch folder. Copy the page there
  first (`scratchpad/publish<N>/index.html`).

**Added 2026-12-05, later (two check workflows on the texts of the last queues, 41 of 47 findings real; my own
lessons):**

- Every mean of pair differences names its direction and its percent base at each place. One set of 20 pairs stood on
  the page as -0.17 %, +0.176 % and +0.18 %, because the read-out and the earlier rules had opposite directions and
  bases.
- One name for one set of runs, defined once ("the 18 earlier pairs"). "The stored runs" named two sets (36 runs and
  176 runs).
- Part 1 keeps a look after the data apart from a test by a rule: "Seen after the runs above: ..." and then "N new
  pairs with a rule ...". A size from a look (1.12 %) is not a general size.
- A sentence on a pattern over several values comes from the generator, not from my reading. "The sign changes from
  queue to queue" was wrong for minus, minus, plus.
- A "because" or a colon gives a reason. Check that the reason carries the claim ("chance can give that, because both
  looks were made after the data" gave a wrong reason: the late looks are why the chance values do not count as
  tests).
- A count in part 1 carries its scope and has a row in the source table ("19 predictions failed" covered the last
  five tests only).
- The first p value of a test gets one plain sentence: what p is the chance of, and which direction the one side has.
  A limit line names its base side. A margin names the meaning of each factor at first use.
- A check workflow that reads a copy made before the last queue ended returns findings on "no read-out yet". A second
  small check for the last queue, started in parallel, covered that gap.
- Tools of this round, kept in `~/workspace/intel-AMX/exec/intel-amd-followup-20261203/selftest/`: `rep.py`
  (exact-once replacements in a file with a compile step), `txt.py` (plain text of a page, one block for each line),
  `mkchanges.py` (change list of two page texts: the scope of the last reader).
