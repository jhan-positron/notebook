---
name: test-readout-before-queue-ends
description: "My lesson of 2026-12-04: a read-out script of a run queue had two bugs that only the full path showed; test it on the trial runs with their planned settings and on synthetic complete data while the queue runs, and check with a run log which code path the moved variable belongs to before a test design"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 62013e3d-656a-4524-adf5-03b755751b4e
  modified: 2026-12-04T19:39:03.719Z
---

Three errors of mine in the second test of item 3 (queues aq and aq2 on delphi-3b35, see [[intel-amd-difference-plan]] and [[tron-amx-code-work-arrays]]). I found all three myself before a result was read, but two of them only by luck of timing.

1. The read-out `aq-readout.py` called `.split()` on a list in its switch check. The trial-run check never reached that line, because the mode `--runs` passes no placement. The first full read-out would have stopped with an exception.
2. Its pattern for the run list of the second queue expected a comma right after the cell letter. The labels had got the text "(users: 4)" in between. The read-out would have printed "no run list yet" for the parts C, D and E without an error.
3. The first test of item 3 (2026-12-03) moved an array of the dot-product loop. With AMX on that loop handles about 3.7 % of the key tokens. jhan's question on the report sentence showed the gap on 2026-12-04.

**Why:** A read-out that is only tested by its smoke mode has untested branches for the real plan. A silent "not there yet" looks like a state of the queue, not like a bug. And a test design that names "the arrays" without the share of work behind them answers a smaller question than the prompt asked.

**How to apply:**
- While a queue runs, call the read-out's checking function on every finished run with its planned setting, plus two cases that must fail (a wrong offset, a wrong placement).
- Build a synthetic complete read-out (replace the run reader by random values, keep the plan) and generate the report from it through `REPORT_INPUTS`. Harness of 2026-12-04: scratchpad `fake-aq/make_fake.py` (session scratchpad, not kept), so write it again from this description.
- Run the functions that write the report sentences over every combination of verdict words (same, open, differs, per comparison and cell, plus "runs not complete"), not only over the outcome that I expect. On 2026-12-04 a loop over 324 combinations took seconds and showed three wrong sentences: a pair result "differs" was reported as "undecided", a scan candidate was reported as a confirmed difference although the pair runs said "no difference", and the word "differs" had no phrase in the word table. The two synthetic pages (expected outcome, one candidate) had not shown them.
- A page that fits two printed pages for the expected outcome can break for another outcome (the candidate page ran onto page 3). Keep a spare trim option ready before the results arrive.
- Before a design that moves "the arrays" of a code path, read from a run log which path handles which share of the work (for AMX on: the line of the AMX share), and name the arrays one by one.
