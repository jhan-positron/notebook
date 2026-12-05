---
name: name-the-items-behind-a-collective-term
description: "jhan 2026-12-02 could not follow two passages of a plan that used a collective word (\"the set-up\", \"the hardware prefetchers\") without its items; list the items where the word carries a claim, and keep an untested category out of a list of known facts"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 521d9b36-52d0-49cb-8578-742599be1d0e
  modified: 2026-12-02T20:16:30.715Z
---

When a plan or report lets a collective word carry a claim, write its items right there. Examples of such words:
"the set-up", "the hardware prefetchers", "the configuration", "the environment". Keep a category that no test or
document has filled out of a list headed "what is known". Put it under hypotheses, with the test that would fill it.

**Why:** On 2026-12-02 jhan read `muse-glimmer/status/PR5666-intel-amd-difference.md` and asked two questions in the
chat. (1) "End A is puzzling ... What set-up do you refer to?" End A said "under the set-up of the Intel runs". The
five items of that set-up stood in a table of another section, and test 1 changed only one of them (the engine
count). (2) "what are hardware prefetcher differences between AMD and Intel do you refer to?" Section 2 "What is
known today" listed "the hardware prefetchers" among the hardware differences. No difference was named, and the
record held vendor texts for the AMD CPU only. Both were questions, not instructions. The rule above is my reading
of them. jhan then had both rewordings applied to the plan word for word (2026-12-02 20:16 UTC): End A now lists
the four settings with their values and names the test that changes each one, and the prefetchers stand in a bullet
of their own that starts with "Not known, a hypothesis".

**How to apply:**

- At the first use of such a word in a plan, a handoff or a report, add the list ("the set-up: engine count, worker
  count, huge pages per engine, load of the second socket"), or a pointer to the table plus the items that the
  sentence is about.
- When a sentence says "under the set-up of X" and the test changes one item only, name that item in place of the
  collective word.
- Before a line says that two systems differ in a part, check that the record names the difference for both systems.
  If one side was never read, say so, and read it when a public document can answer it
  ([[intel-prefetcher-vendor-texts]] is the result of doing that).

Related: [[one-system-only-prove-the-difference]], [[brief-report-style]].
