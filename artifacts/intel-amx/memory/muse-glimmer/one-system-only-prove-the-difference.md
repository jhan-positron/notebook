---
name: one-system-only-prove-the-difference
description: "jhan 2026-12-02: when a problem shows on one system only (AMD and not Intel), the investigation must prove which difference between the two systems causes it, and a report must say plainly whether it covered that"
metadata:
  node_type: memory
  type: feedback
  originSessionId: f54365ed-343b-4abf-9345-95f47601acb2
  modified: 2026-12-02T02:59:04.160Z
---

When a regression shows on one system and not on another that runs the same binary, the investigation has to answer
"why only there": name a difference between the two systems and prove by a test that it causes the different effect.
A fix proposal without that proof is incomplete.

**Why:** jhan wrote on 2026-12-02, after my report on the root-cause work for tron PR 5666: "I believe your
investigation missed one important question: why did the problem only happen on AMD?" The facts jhan listed: libtron
is one binary on both systems, and a peer session had confirmed the same data offsets in the running processes on
AMD and Intel. jhan's request: prove that some difference between the Intel system and the AMD system caused the
different effect on speed. If the investigation covered it, make that explicit in the handoff. If not, put the
question and the request there as a top-level question. My report had 14 hours of AMD runs and no word on the
Intel side, although the plan's own success test asked for it (point 2: "It also says why the Intel CPU does not
show the effect").

**How to apply:**

- At the start of such an investigation, write the question "why not on the other system" into the plan as a
  top-level question, and list the differences between the systems (CPU parts, cache sizes, test load, other load,
  settings) with one test for each.
- Before the long runs on the affected system, run the cheap controls: the affected system with the load of the
  unaffected one, and the same probe build on the unaffected one.
- In every report and handoff, say in the Short version whether this question is answered. Say "not covered" in
  plain words when it is not.
- Read the plan's success test again before I write "decided" or recommend a fix. Name each point of it that is
  not met.
- My interpretation, not jhan's words: this holds for any pair of systems (two CPUs, two machines, two builds),
  not only for AMD against Intel.

Related: [[amd-mech-investigation]], [[tron-attention-stack-position-effect]].
