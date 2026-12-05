---
name: run-environment-check-compare-as-set
description: "My lesson of 2026-12-04 on delphi-3b35 - a bash wrap script passes the environment on in its own order, so a check of a run's environment words must compare them as a set with counts, and a check must be tried on the real start path before the queue"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 62013e3d-656a-4524-adf5-03b755751b4e
  modified: 2026-12-05T01:09:32.477Z
---

On 2026-12-04 my read-out of the position runs (queue aq2p, folder
`exec/intel-amd-followup-20261203`) marked two good runs as void: "environment is not the planned one". Each run held
its 25 planned words once. Only the order of the words differed.

- Cause, tested at the desk: the wrap script of these runs (`i3b35/spwrap.sh`) is a bash script that starts the
  sampler with `exec`. bash passes its environment on in its own order (bash 5.1.16 gave exactly the recorded order).
  A start without bash keeps the order of the run line.
- The 123 runs of the queue before had no wrap script, so the check never met this case.
- My rule text said "in this order". That made a run void for a property that changes nothing in the run: a process
  reads an environment word by its name.
- I had to correct the check after I had seen the result. The record says so (intel-queue.md, "Correction of the
  environment check after the position runs").

**Why:** a void rule that is wrong costs runs, or it costs trust when it is changed after the result.

**How to apply:**

- Compare the environment words of a run without their order: every planned word is there, each the same number of
  times. Keep one desk case with a changed order (not void) and one with a word twice (void).
- A void rule names only properties that can change the run.
- Try every check of a read-out on one run that went through the real start path (wrap script, sampler, queue
  script) before the queue starts. See [[test-readout-before-queue-ends]].
