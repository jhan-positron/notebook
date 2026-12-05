---
name: amd-regress-execution
description: "Execution of the reviewed AMD slowdown plan on 2026-11-28: result, where the files are, what stays open (folder exec/amd-regress-20261127, machines andoria-11 and andoria-07)"
metadata:
  type: project
---

jhan, 2026-11-28 (06:05 UTC): "Now please execute the reviewed design to debug the problem causing perf regression", with the machines to check in order: andoria-07 first, then the shared machines andoria-11, 02, 09, 14, 16. jhan added that andoria-07 has "1 bad DIMM" and: "If the bad DIMM is show stopper for the debug, please move on to check other shared machines". I used andoria-11 as the main machine (andoria-07 has about 40 % less memory throughput) and andoria-07 as the second one.

The plan is `intel-AMX/muse-glimmer/status/debug-amd-regression.md` (review complete, do not edit it). Scripts and README: `intel-AMX/exec/amd-regress-20261127/`. Results: `intel-AMX/exec/results/amd-regress-20261127/<host>/`. Result page: private artifact https://claude.ai/artifact/NykLRDfZipC1tFbzj63J8y (version 9, 16:35 UTC), built by `python3 -B gen_report.py "<state text>"`.

Result (all runs ended 2026-11-28 16:30 UTC):
- Level L3 (runtron, own builds): not reproduced on both machines.
- Level L2 (nightly rinzler files started by hand): the loss repeats. andoria-07 cell G -2.87 % ("loss"); andoria-11 second look cell G -1.96 % and cell L -1.10 % (both "loss"), control cell "open" by two single low runs.
- Cause for Muse Glimmer: the stack position of the worker threads, see [[tron-attention-stack-position-effect]]. Proof: position swap with a glibc setting on both machines, a 32-position scan, and a counted test (nightly y at a fast position: +3.22 %, 0.29 % left against nightly x).
- llama-3.1-8b: the position effect exists (3.6 % over 8 positions, our own build Y is the slow one there, -3.38 %), but the nightly loss of 1.1 % is NOT explained: the nightly file sits near its best tested position.
- Page-cache test of the L3 same-build control: no effect of the file state; the control difference did not repeat.

State of the machines: andoria-07 and andoria-11 cleaned (no process, mount or pid file of mine; `restore-hugepages.sh` ran on both; bcraig's slice files have their old sizes). My trees stay under `/var/tmp/jhan` there (2.2 GB and 3.1 GB: arm trees `l2-arm-*`, script copies `scripts-l2c` is the newest). delphi-3b35 keeps the build trees `/var/tmp/jhan/b35-amxoff-{x,a,b,y,p,r}`. andoria-b1a3, delphi-3bda and other machines were not used.

Open, for jhan: the fix in tron (no source was changed, no PR opened); the llama-3.1-8b part (full scan of both files in cell L); the processor mechanism; whether to confirm the position on the CI machine.

Fix plan and handoff (jhan's request of 2026-11-28, about 18:00 UTC: "write status/fix-amd-regression.md: the context, the test result and the plan. Note that both Muse Glimmer and llama-3.1-8b problems need to be addressed", then a review loop, then a handoff for another agent):
- Plan: `intel-AMX/muse-glimmer/status/fix-amd-regression.md`, reviewed in 4 rounds by a Codex reviewer (record beside it, session `20261128T1816Z-6f26be`, findings F1 to F10, `REVIEW_COMPLETE` at 18:42 UTC, digest 8aa4cd44...). Do not edit it without telling jhan: the review holds for that digest.
- Handoff: `intel-AMX/muse-glimmer/status/fix-amd-regression-handoff.md`. It quotes jhan's machine list and says how to pick the AMD machine. Another agent implements and tests. I ran no test of the plan.
- Desk tools: `intel-AMX/exec/amd-fix-20261128/` (`kernel-listing.py`, `array-address-check.py`, `check-plan-numbers.py`).
- 7 decisions of the plan wait for jhan (its section 8). The build machine is one of them, see [[tron-build-machine-rule]].

Lessons for running such queues:
- Never edit a script that a queue on a machine is running; copy the scripts to a new folder on the machine and start the next queue from there.
- Never `pgrep -f` a pattern that my own ssh command line contains; keep a pid file.
- A background command of this harness that sets `timeout` is cut after that time; start long waiters without it.
- To skip a queued chain cleanly, create the `<run>.ok` markers of its runs before it starts, and remove them afterwards.
- perf hooks with post-processing on the machine (perf script, gzip) add about 3 us per layer to the timers of the same run; keep timer runs free of them when the absolute value matters.

Related: [[pr5022-nightly-watch]], [[andoria-test-machines-facts]], [[andoria-b1a3-access-facts]], [[tron-attention-stack-position-effect]].
