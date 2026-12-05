---
name: builds-need-no-go
description: "jhan 2026-12-02: a build on the build machine needs no go from jhan; start it when the work needs it, also while a discussion of the run plan is still open"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 4c2eda6b-c7b5-4bda-ba96-ff5ca7fd1ac2
  modified: 2026-12-02T22:38:06.140Z
---

A tron build on the build machine (sw-dev-01, container claude-dev) needs no word from jhan. Start it as soon as
the work needs it.

**Why:** in the PR 5022 block search of 2026-12-02 I listed "your go for the three builds" among the things I
needed from jhan. jhan answered: "As for 1, why do you need my word to build?" I had held the builds because jhan's
first message said "let's discuss first". A build changes no shared machine state and costs only CPU time of our
own account.

**How to apply:**

- "Let's discuss first" holds the runs on a test machine and the choice of the design. It does not hold a build,
  a desk read of a build, or a script copy.
- My reading, not jhan's words: the same holds for other steps that change nothing outside our own folders (patch
  files, predictions, analysis scripts). Do them while the discussion runs, and say what was prepared.
- Things that still need jhan's word are named in the instruction files: Slack posts, launches on the emulator
  filer, a commit or a push in a user branch, a run on a machine that jhan did not name.

Related: [[pr5022-block-bisect-front]].
