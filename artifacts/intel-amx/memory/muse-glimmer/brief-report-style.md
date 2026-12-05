---
name: brief-report-style
description: "jhan 2026-11-29: a long result page was 'too lengthy to understand the key points' - wanted form: conclusion first, semantic phrases in place of procedural labels (cell G, build F), diagrams for the chase, the narrowing and the A/B tests, under 2 letter pages"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7ce21dbb-d1f6-407b-9944-14ff46d4177b
  modified: 2026-11-29T20:54:07.550Z
---

jhan, 2026-11-29, about the result page of the AMD slowdown fix (artifact G65ffGYWGcGDwV52vF6M5h, 12 sections,
about 130,000 characters of text): it "is too lengthy to understand the key points. Please write a new report:
it presents conclusion first; do not use procedural acronyms such as "cell G", instead, always use short phrases
with semantic meaning to refer to specific step/action; use diagram to illustrate problem chasing, issue
narrow-down, A/B testing; the whole report is less than 2 pages of letter page".

**Why:** the long page followed the steps of the plan (S0 to S8) and used the labels of the plan (cell G/L/C,
build M/E/F/S/I, checks A1 to A12, H0/H1). jhan could not get the key points from it.

**How to apply** (my reading of one request; jhan has not yet commented on the result):
- For jhan, a result page leads with the conclusion and the decision that is open. The evidence follows.
- Name things by meaning: "Muse Glimmer, 8 users", "fix for both models", "Nov 26 nightly file", "base build at
  a slow stack position". Keep the labels of the plan out of the body. One lookup line in the references may map
  the names to the labels of the full record.
- Three diagram kinds that jhan asked for: the chase (tests in order, what each excluded, what was left), the
  narrowing in data (the measured curve with the slow and the fast range), and the A/B pairs (dot with interval,
  the limit marked, one row per pair, grouped by question).
- A length limit in pages is a hard limit. Check it with a real print, see [[html-print-check-recipe]].
- The brief: `muse-glimmer/amd-fix-brief/` (`gen_brief.py` writes `amd-fix-brief.html`; the PDF beside it is the
  print; `print_check.py` makes the print and counts the pages). Artifact:
  https://claude.ai/artifact/DF5ymZqzZHiXq2CsUCvs5b. The long page stays the full record, see
  [[amd-fix-execution]].
- 2026-11-30: jhan asked the session that runs the tests to update the brief ("please update it"), after that
  session had said that two lines of the brief were older than its results. So jhan reads the brief and wants it
  kept current with the full record (my reading). Version 2 has the data state 2026-11-30 04:49 UTC: draft PR
  5666, the final results of the fix for Muse Glimmer only, the pilot leads of the variant. When a result or the
  state of the PR changes, update both pages in one go, the full record first.
- Room on the two pages is the hard limit of every update: version 2 has 46 px and 59 px free. New content needs
  a cut of the same size. Say in the report to jhan what was cut.
