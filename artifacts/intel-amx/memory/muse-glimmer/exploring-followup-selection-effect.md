---
name: exploring-followup-selection-effect
description: My lesson of 2026-12-05 - when the best of several exploring builds is followed up, its first values are likely too good; plan new block passes after the pick and report them alone first
metadata:
  type: feedback
---

When several exploring builds run side by side and I follow up the best one, its values of that first look are likely too good (the best of N draws).

**Why:** On 2026-12-05 the form of the K-row prefetch that also asks for the V data was the best of four exploring forms in queue kq4 (4 block passes). A statement "this form removes the rest" from those 4 block passes alone would rest on a picked result.

**How to apply:**
- Plan the follow-up block passes after the pick, in a new queue, and write the design into the record before the first run.
- In the read-out print the new block passes alone first. Print the joined set for information only (`exec/kprefetch-pr-20261204/vform-readout.py` does this).
- Give the follow-up a drift check: a kind of run that both queues hold (there: the base build at the fast place).
- Say in the report that the first look selected the build, and that an exploring result is a reason for a test with a rule, not a finding by the rule.

**Two more cases, 2026-12-05 (second test of item 3, delphi-3b35, record `exec/intel-amd-followup-20261203/intel-queue.md`):**
- Placement 14 was the highest of 40 placements in the mean of two scan passes (+0.83 % layer time). 12 new pairs gave +0.12 % (-0.11 to +0.36 %). I had predicted +0.3 to +0.9 %.
- 7 of 18 stored starts of one layout were slow against 0 of 18 of the other. I chose the limit of "slow" on those runs. 20 new pairs gave 0 of 20 against 2 of 20. I had predicted 5 to 11 against 0 to 2.
- In both cases the rule stood in the record before the new runs, so the failed prediction was visible at once.

Related: [[report-part1-fit-and-claim-lessons]], [[test-readout-before-queue-ends]].
