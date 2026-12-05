---
name: read-per-thread-before-concluding
description: "My lesson of 2026-12-04 (hello-world work on andoria-07): a mean over threads hid two groups, and a 'matched' test matched a proxy; print one value per thread and match the condition that the effect needs before a conclusion on a machine difference"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 62013e3d-656a-4524-adf5-03b755751b4e
  modified: 2026-12-04T03:45:01.544Z
---

Two errors of mine in the Intel against AMD follow-up of 2026-12-03/04 (see [[kvhello-kvmini-amd-offset-repro]], [[intel-amd-difference-plan]]). Both were found by reviewers of a workflow and by my own later run, not by me at the time.

- A mean over 24 threads (+5 to +6 %) was a mix of about -0.5 % (12 threads on the first CPU half of the socket) and about +12 % (the other 12). I built three conclusions on the mean: "needs load on the cache group", controls on CPUs that never show the effect, and a comparison with another machine.
- The "matched-rate" test matched the row loop time of one thread on the Intel machine. The AMD effect depends on the load of the socket's memory path, which that test did not match. I wrote "a property of the AMD system" from it.

**Why:** the user's rule [[one-system-only-prove-the-difference]] asks for a proved difference. A conclusion from a proxy match or from a pooled mean is not one, and the user would have carried it to colleagues.

**How to apply:**
- A test program with several threads prints one value per thread from the first run on. Read the spread and the groups (by CPU, by socket half, by cache group) before any mean enters a claim.
- Run a control with equal settings on both sides in every script, and give ranges over process starts, not the printed standard error of one start (it was 3.6 times too small here).
- Before a cross-machine comparison, list what the effect needs on the machine that shows it (load, layout, data source) from measurements, and match those. Say "no effect under the loads that were tried" when the state could not be reached.
- Fix the rule and the expectation in the record before each run (this part worked: four wrong expectations were visible as wrong at once).

**Added 2026-12-05:** the same holds for the single runs of a pair comparison. A repeat with the word "same" (mean -0.07 %) held 4 of 12 starts of one side about 1.1 % above the others. Print the single runs of both sides in every read-out (`aq-g2.py`, `aq-p14.py` and `aq-slow.py` in `exec/intel-amd-followup-20261203` do it).
