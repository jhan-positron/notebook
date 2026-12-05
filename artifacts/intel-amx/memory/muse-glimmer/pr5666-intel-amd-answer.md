---
name: pr5666-intel-amd-answer
description: "tron PR 5666, comment 7321862151 (do the same data lie at different places on Intel and AMD, and is the Intel place faster): answered 2026-12-01 22:54 UTC with comment 7328479726 after 135 runs on delphi-3b35; same offsets on both CPUs, no offset effect on the Intel CPU; record folder, artifact, what is left on the machine, and the comment of 18:52 UTC that is not answered"
metadata:
  node_type: memory
  type: project
  originSessionId: bcce4ec2-7119-4cba-beb7-37dbeb925f9a
  modified: 2026-12-01T23:00:12.301Z
---

jhan asked in the chat on 2026-12-01: "Please address review comments at PR5666" with the link to comment
7321862151 (jhan's account, 18:56 UTC). The comment asks two things: is there a measurement that the same data
lie at different memory locations on Intel and AMD, and is the Intel location "premium" for speed. I read
"address" as: measure, then post a reply (my reading, as in the earlier rounds of [[amd-fix-execution]]).
Posted: comment 7328479726, 2026-12-01 22:54:03 UTC. No code change, no push, no edit of the description.

**The answer, measured on delphi-3b35 (Xeon 6962P) on 2026-12-01, 20:16 to 22:27 UTC:**
- One program file has the two arrays `s_pages` and `dot_q` at the same offset (address modulo 4,096) on both
  CPUs. Six rinzler files read with the ptrace sampler ([[ptrace-sampler-without-perf]]) give exactly the AMD
  values: nightly file of 2026-11-25: 2,048 and 2,624. Nightly file of 2026-11-26: 512 and 512. The same file
  with the glibc setting 1,152: 3,968 and 3,968. Build M: 3,968 and 3,968. Build E set to 512: 512 and 512.
  Build S (the PR): 2,304 and 2,304. The placement arithmetic has no term that depends on the CPU.
- The Intel CPU shows no effect of the offset for Muse Glimmer 30B. All 8 comparisons are "same" by the rule
  (97.5 % interval inside 1.17 % of the layer time). Test build E in rinzler, both arrays at 512 against 2,304,
  AMX off: -0.13 % (-0.90 % to +0.65 %), against +2.44 % (+1.58 % to +3.29 %) on the AMD CPU. Nightly file at
  512 against 3,968, AMX off, 8 pairs: -0.05 % (-0.51 % to +0.40 %).
- One layout had 2 slow runs of 9 on the Intel CPU (`s_pages` at 2,560 with `dot_q` at 2,304, AMX off: +6.5 %
  and +2.0 %). The comparison is "same" after 8 pairs. The cause is not known.
- llama-3.1-8b was not run on 2026-12-01.

**Where:**
- Record: `intel-AMX/exec/pr5666-intel-amd-20261201/README.md` (state table, newest row last; rows are written
  with `add-row.py`, which takes the time from the clock).
- Results: `intel-AMX/exec/results/pr5666-intel-amd-20261201/` (135 runs under `delphi-3b35/`, `report.html`).
- Reply text: `reply/reply.md` in the record folder. Post tool: `reply/post_reply.py` (add 7328479726 to its
  list `KNOWN` before a reuse).
- Private artifact: https://claude.ai/artifact/C4fSVVQD1RJpq8PGpFkPqu (version 2).

**Open on 2026-12-01 23:00 UTC:**
- Comment 7321713778 (jhan's account, 18:52 UTC) repeats three sentences of comment 7294790709 on the general
  solution. That text was answered by comment 7296135311. The request named comment 7321862151 only, so I did
  not reply to the other one. I reported it to jhan, and jhan has not said what to do with it.
- Left on delphi-3b35: `/var/tmp/jhan/l2-arm-{E,M,S,x,y}` (952 MB) and
  `/var/tmp/jhan/pr5666-intel-amd-20261201` (656 kB). jhan has not said to remove them.
- The session of the root-cause work ([[amd-mech-investigation]]) could not be reached with a message
  ([[peer-sync-verify-identity]]). The sync was one way: I read its record up to its row of 22:53 UTC. This
  task did not use andoria-b1a3.

**Why:** the comment tests the base of the PR. The PR says that the build moved the data, not that the two
CPUs place it differently. Before 2026-12-01 no address was measured on the Intel machine.

**How to apply:**
- In a text that compares the two CPUs for PR 5666, use these measured values, and name the machine and the
  date. Related facts: [[tron-attention-stack-position-effect]].
- The reply states the mechanism as "not identified by 2026-12-01". Read the record of the root-cause work
  again before any later text repeats that sentence.
