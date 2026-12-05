# Review of the tools of the second test of item 3 (queues aq2p, aq2 and aq3), before their first run

## Short version

Four reviewer agents read the tools of the second run queue while the first queue (aq) ran, and one more agent per
finding tried to refute it. They reported 28 findings: 2 major, 15 minor and 11 notes. 26 checks confirmed their
finding and 2 judged it not real; every change that followed was made before the first run of the queues aq2p and
aq2.

## Words used here

- tron: the inference program under test. rinzler: its production server. AMX: an instruction set of the Intel CPU.
- Queue: a list of runs that a script starts one after the other on the test machine delphi-3b35.
- Queue aq: the first queue of the second test (123 runs). Queue aq2p: 4 position runs. Queue aq2: 87 timing runs.
  Queue aq3: a second pass of the scan, planned at 21:18 UTC.
- Position run: a run of the server under a register sampler. It shows where the work arrays stand. It gives no
  time value.
- Read-out: the script `aq-readout.py`. It reads the finished runs and prints the comparisons.
- Design note: the file `intel-queue.md` in this folder. It holds the plan, the rules and every change with its
  clock time.
- Parts A to G, settings DY, DB, E0, N, N2, placement, scan: defined in the design note, section "Part 3".
- Lens: the part of the tools that one reviewer agent read.
- Checking agent: the agent that tried to refute one finding. Its verdict is "real" or "not real".

## How the review ran

- Tool: one workflow of the session (id `wf_969fb111-23c`), started 2026-12-04 19:33 UTC, ended about 21:16 UTC.
- 32 agents: 4 reviewers and 28 checking agents. They worked on the agent machine only. No command went to a test
  machine.
- Every reviewer text and every verdict text is in the journal copy `aq2-tools-review-journal.jsonl` beside this
  file (one line per agent).
- The agents read the running queue aq for their own checks. So their texts hold interim values of that queue.
  The design note lists what I had seen of them at each change (sections of 20:49 and 21:18 UTC).

## The 28 findings, their verdicts, and what was done

Severity as the reviewer gave it. Verdict of the checking agent with its confidence.

### Lens "register rules" (the rules that turn a register sample into the place of an array)

| No. | Severity | Verdict | Finding | What was done |
|---|---|---|---|---|
| 1 | minor | real, high | The lines of a position run count a thread once for each offset, and do not print the threads with two offsets. | Fixed in the read-out and in the report page: a thread counts once for each array, and the threads with more than one offset are printed. |
| 2 | note | not real, high | `amx-places.py` does not check which program made a table. The rules of probe build Y on a table of test build YB would give a wrong S and O without a warning. | No code change. The checking agent showed that no planned run makes a table of build YB, and that a wrong program behind a table of the two planned builds is caught by the sha256 of the run. The proposed frame check passes on the case it is meant for, so it was not adopted. The head of the tool got a sentence on build YB. |
| 3 | note | real, high | The design note names 160 samples for the stored run. The table holds 96. | Corrected in the design note (20:49 UTC) and in the report page. |

### Lens "run list and hooks" (the run-list tool and the scripts that start a run under the sampler)

| No. | Severity | Verdict | Finding | What was done |
|---|---|---|---|---|
| 4 | minor | real, high | A position run whose port never answers leaves the sampler and the server running. | Fixed in `i3b35/l2-start.sh`: the script stops the wrap program too. Tested at the desk. |
| 5 | minor | real, high | Nothing checks before the start that the wrap programs of the run list exist on the test machine. | Fixed in `i3b35/fq-start.sh`: it checks every wrap program of the run list and the sampler beside it before the start. |
| 6 | note | real, high | Two paths count a run line as done without running it. Neither can occur with the present names and logs. | No change of the queue scripts. Before each start the run list goes through the name check `selftest/mynames.py`. The run list of the mode `smoke` is not started again. Not adopted: one more line in `queue-extra.sh` (the path needs a chain that somebody starts by hand during the queue). |
| 7 | note | real, high | Sample windows: the table of the cell with 4 users will be cut by the end of the run, and with 16 users the end falls near the last sample. | No change. The expected sample counts are written in the plan (about 90 to 104 of 160 with 4 users, 187 to 200 of 200 with 16 users). A cut table gives a result when it shows each of the five arrays. |
| 8 | note | real, high | Setting DY always runs directly after a run of the other build. | Named as a limit of part D in the design note and in the report (12 of its 12 runs, counted on the run list). |
| 9 | note | real, high | The staged sampler is the build of `sampler/spsample.c`, not of `sampler-c`. | Corrected in the design note. The check before the start compares the sha256 of the staged sampler (`6c9feae0d18f2549`). |
| 10 | note | real, high | The wrap script adds two environment words (PWD, SHLVL) to the server of a position run. | Not adopted, named as a limit of the position runs in the design note. |

### Lens "read-out" (the script `aq-readout.py`)

| No. | Severity | Verdict | Finding | What was done |
|---|---|---|---|---|
| 11 | major | real, high | The reference run of the queue aq2 enters no rule. The parts C to G get verdicts when it deviates or is missing. | Plan and rule changed (20:49 UTC): three reference runs in the queue aq2, and the rule "noisy" per queue. The read-out prints no verdict for a comparison of a noisy queue or with a void or missing reference run. |
| 12 | minor | real, high | A position table without samples of an array counts as complete. The page turns it into "other places" and "failed". | Rule made exact: a position run gives a result only when its samples show each of the five arrays. Read-out and page follow it. |
| 13 | minor | real, high | The summary prints the word of a comparison that holds a void run. Part lines say VERDICT in a noisy queue. | Fixed: one function decides for every line whether a comparison has a verdict. |
| 14 | minor | real, high | The placements of part C come from the labels of the run list and are not compared with the scan. | Fixed: the read-out compares them with the two ends of the scan and prints a warning when they differ. |
| 15 | minor | real, high | One damaged file of one run ends the whole read-out with an error: no summary and no JSON file. | Fixed: a damaged log line makes its run void, a run without a decode rate counts as not complete, and the JSON file is written also when a later part stops. |
| 16 | minor | real, high | A void position run still feeds the prediction rows and the sentences of the page. | Fixed: the page uses only the position runs that give a result. |
| 17 | minor | real, high | The environment check covers 5 of the 25 planned words, and none of the switch words for runs of build Y. | Rule changed (20:49 UTC): the environment of a run is compared word for word with the planned words. |
| 18 | minor | real, high | The thread count of an array counts a thread once for each offset. | Same fix as number 1. |
| 19 | minor | real, high | The summary does not name the position runs, the reference runs of the queue aq2 or its count of runs. | Fixed: the summary has these lines. |
| 20 | note | real, high | The two synthetic data sets hold no run files, so they never test the path that reads a run. | A second test tool builds a run folder in the real file format (`selftest/rf.py`), and 15 desk cases run the read-out on it (`selftest/cases.sh`, 13 of them must show an error line). The head of the generator of the synthetic sets says what it does not test. |

### Lens "conclusions" (what the plan can show)

| No. | Severity | Verdict | Finding | What was done |
|---|---|---|---|---|
| 21 | major | real, high | Part B: one run per placement finds a difference of 1.17 % in half of the cases only. | Three steps. The read-out prints the size that the scan finds in 95 % of the cases (20:49 UTC). It prints what the scan alone excludes in each cell (21:18 UTC). A cell where the scan alone does not exclude a difference of 1.17 % gets a second pass of the scan (queue aq3; my decision of 21:18 UTC). The report writes the word of the scan as "no single run reached the size that counts". |
| 22 | minor | real, high | Part B: 7 of 8 base runs are the first run after a run of another cell, and no placement run is. | Two read-outs without a verdict word: the runs at placement 0 of the queue aq2 against the base runs of the queue aq, and the counts of such runs from the run list. The wording of the design note was corrected at 21:18 UTC (what that read-out can show). |
| 23 | minor | not real, medium | Part G is not the counterpart of the AMD comparison: part A is. | I had adopted this finding at 20:49 UTC and corrected it again at 21:18 UTC. The AMD work compared the offsets 512 and 2,304 in two forms: both stack arrays together, and the score array alone. Part G is the counterpart of the first form and part A of the second. What stays: part G moves three arrays, so a result that is not "same" does not name the array. |
| 24 | minor | real, high | The reference run of the queue aq2 enters no rule. | Same change as number 11. |
| 25 | minor | real, high | The labels of the settings DB, N and N2 rest on position runs that come last, and the read-out does not compare them. | Plan changed (20:49 UTC): the position runs run first, as the queue aq2p. The read-out compares their places with the settings. Since 21:18 UTC the summary lines of the parts D to G carry the mark "LABEL NOT CONFIRMED" where a position run does not confirm the label, and the rules for differing places are exact. |
| 26 | note | real, high | Address pairs: in a desk model three pairs of addresses with the same low 12 bits change most with the placement. | No run and no rule. A bullet in the design note, section "What part 3 does not measure": the CPU counter of such reads was not read, and no rule uses the model. The tools of the model are in `selftest/`. |
| 27 | note | real, high | No positive control can be argued from the code. | A bullet in the same section names the three facts that stand in its place. The report does not name part D or part G as a proof that the method sees a difference. |
| 28 | note | real, high | Part F: "same" shows that the nightly layout equals one random layout. | A read-out without a verdict word: (N minus E0) minus the mean of the 40 differences of the scan. |

## Defects that the checking agents found in my changes of 20:37 to 20:55 UTC

- Between 20:37 and 20:47 UTC the read-out and the run-list tool did not fit each other (key `ref_c` against
  `refs_c`). My own edit of 20:47 UTC ended that state. No result was read in between.
- With exactly one complete pair of part F, the new read-out "the nightly layout against the mean placement"
  stopped with an error. Fixed at 21:17 UTC with a guard.
- A correction of the constant `OFFSETS_OF_Y` would have made both position runs of the probe build void. Fixed at
  21:17 UTC with the tested patch of the checking agent: the planned environment of such a run comes from the
  stored run list of the queue aq2p.

## What the review did not cover

- The test machine itself. No agent sent a command there.
- The tools of the queue aq3 (the second pass of the scan). They were written after the review.
- The report generator beyond the lines that single findings name.

## References

- [Ref1] Journal of the workflow, copy: `aq2-tools-review-journal.jsonl` (65 lines: 1 start line, 32 lines "started",
  32 lines "result").
- [Ref2] Design note `intel-queue.md`, sections "Changes after the review of the tools of the queue aq2 (2026-12-04
  20:49 UTC ...)" and "Changes after the last verdicts of the tool review (2026-12-04 21:18 UTC ...)".
- [Ref3] AMD records behind number 23: `exec/amd-fix-20261128/specs/s3b-G.spec` and the result files
  `exec/results/amd-fix-20261128/andoria-11/l2/logs/s3b-G-both.json`, `s3b-G-s.json`, `s3b-G-q.json`; run list
  `exec/results/amd-mech-20261130/andoria-b1a3/queue-extra-xg.spec`.
- [Ref4] Test tools: folder `selftest/` (copies of the session tools and of tools of the checking agents).
