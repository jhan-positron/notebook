---
name: say-build-not-file
description: "jhan 2026-12-02: never call a compiled tron program a \"file\"; say \"build\" with a qualifier such as \"nightly build (all models)\" or \"our build (2 models)\"; my lesson from the same exchange on step names and on \"source\""
metadata:
  node_type: memory
  type: feedback
  originSessionId: 4c2eda6b-c7b5-4bda-ba96-ff5ca7fd1ac2
  modified: 2026-12-02T22:06:45.711Z
---

In chat answers, diagrams and reports, a compiled tron or rinzler program is a "build", with a qualifier that says
which one: "nightly build (all models)", "our build (2 models)". Do not write "file", "nightly file" or "program
file" for it.

**Why:** jhan wrote on 2026-12-02, about my diagram of the first search for the AMD slowdown: "Do not use 'file' to
mean build, use 'build' with some qualification such as 'all models', '2 models', etc." jhan had read "One source
gives a slow file and a fast file" as two source code files. jhan also rewrote one diagram line to "same commit,
nightly build (all models) -> our build (2 models) +2.55% decode perf".

**How to apply:**

- Older records of this project say "nightly file" and "file x / file y" (handoffs, READMEs, result pages). When I
  quote or summarize them for jhan, translate to "nightly build (all models) of Nov 25 / Nov 26".
- Give a rate difference its quantity in the same line: "+2.55 % decode perf", not a bare percentage.
- When two builds of one commit differ, say in the same place why two builds exist (the nightly pipeline builds all
  models; we built 2 models for commits that have no nightly build).
- My reading, not jhan's words: avoid "source" alone for "the source code at one commit"; write "the same commit" or
  "the same source code".
- My lesson of the same exchange: name a step by what it does ("end-point check", "fixed-place runs"). jhan read
  "the first step of section 4" as row 4 of a table in the same reply.

Related: [[brief-report-style]], [[name-the-items-behind-a-collective-term]], [[pr5022-block-bisect-front]].
