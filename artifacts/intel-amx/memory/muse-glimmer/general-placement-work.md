---
name: general-placement-work
description: "General data placement work after tron PR 5666 (started 2026-12-01): jhan's two decisions, the call on the work items (A cause is executed by the session of the root-cause plan since 00:36 UTC, B detect starts and builds on that session's run scripts for andoria-b1a3, C waits for step 5 of the root-cause plan and jhan's choice of the remedy, D follows), the handoff file and its review loop with the reviewer agent Coder (complete on 2026-12-01 01:42 UTC after 4 rounds and 13 findings), the stack page size facts for the PR comment on huge pages (answered 2026-12-01, comment 7297375527)"
metadata:
  node_type: memory
  type: project
  originSessionId: a4c88d3d-d121-417c-a847-42dd08a6ea93
  modified: 2026-12-01T01:36:21.758Z
---

jhan asked on tron PR 5666 (comment 7294790709, 2026-11-30) for a general solution for data placement in place
of the specific fix. My reply (comment 7296135311, 2026-12-01 00:16 UTC) named four work items: A find the cause,
B detect (a scan of the stack position), C a placing form that passes for the second kernel (llama-3.1-8b) on
both CPUs, D shared code. Record of the reply: `intel-AMX/exec/pr5666-general-20261130/README.md`.

**jhan's decisions (chat, 2026-12-01):** "1. no, PR 5666 does not need to wait for general work 2. you call it
which work items to start. Please write a handoff md file to status/, another agent will review it". Later the
same day: "Coder is reviewing" (the reviewer is another agent that jhan calls Coder).

**My call (in the handoff, as revised in round 3):** item B starts. Item A is not mine to start: jhan ordered
its execution at 00:36 UTC in the chat of the session that wrote the root-cause plan
([[amd-mech-investigation]]). Item C waits until step 5 of that plan has confirmed a cause in tron, or the
plan has stopped, and jhan has then chosen the remedy (a loop change that removes the effect for both models
can replace the placement). Item D waits until the chosen remedy has passed for both kernels on both CPUs.
PR 5666 continues by itself, and each of its steps (label `Run CI`, the CMake workflow, ready for review, two
description edits) still needs jhan's word.

**State that I learned late (2026-12-01 01:22 UTC, from `intel-AMX/exec/amd-mech-20261130/README.md`):**
- The session of the root-cause plan executes it since 00:36 UTC. jhan's decisions there at 00:45 UTC: the
  stop of the nightly engines "Yes, for this task" (the root-cause plan only), and "Start at lease release"
  (its first runs with cards at about 11:45 UTC on 2026-12-01).
- It finished run scripts for andoria-b1a3 at 01:19 UTC: `intel-AMX/exec/amd-mech-20261130/b1a3/` (stop time
  02:10 UTC per queue, lease read, watchdog and cleanup per queue, `engines-down-b1a3.sh`, 62 dry tests). The
  how-to of the machine names this folder as the run scripts of the machine.

**Handoff:** `intel-AMX/muse-glimmer/status/PR5666-general-placement-handoff.md` (written 2026-12-01 00:46 UTC,
revised 01:15, 01:34 and 01:41 UTC, 901 lines).
- Item B: B1 adds the check to the scripts of `b1a3/` (scan queue, gate for a valid queue, selection of the
  slowest and fastest setting, verdict) and closes open rules (no machine, est. one working day). B2 is the
  run window of item B, after run window 1 of the root-cause plan. B3 is a proposal for the standing limit,
  file and schedule.
- Rules for item B: three times per window (work end 01:45, cleanup end 02:00, hard deadline 02:15 UTC), an
  approved window file from jhan's go, a close that is final, ownership of processes by a root process (child
  subreaper; proof in `intel-AMX/exec/pr5666-general-20261130/ownership-proof/`), lease reads directly before
  and after the stop request of the nightly engines.
- Open rules that I found in `b1a3/` by reading (not run, not told to the other session, reported to jhan):
  the caller types the stop time and every time up to 23 hours ahead passes; every queue removes the stop flag
  when it has the lock; a process that left the session of the queue is not found; `engines-down-b1a3.sh`
  reads the lease once at its start and takes no lock; a queue runs on after a failed run; the read-outs give
  a verdict with missing reference runs; the hook `FREQ` calls a file that is not in the folder. Found by the
  reviewer in round 3: the queue gives the lock back before its watchdog cleans up, and that cleanup acts on
  every arm tree; the lease read cannot tell an absent file from a path it cannot inspect; one old idle
  statistics line of one engine passes the idle test, and a failed `ss` reads as "no connection"; the log of
  the watchdog always ends with `watchdog ends`, and the check mode ignores leftover run files.
- B2 needs three things from jhan for item B: the machine named, the go for the window, the yes for the stop
  of the engines ([[andoria-b1a3-access-facts]]).

**Review loop:** review file = the handoff path plus `.review.md`, session `20261201T0046Z-24f397`. I am the
worker. Round 1: 10 findings (R1 to R10), all confirmed and accepted. Round 2: R3, R4, R6, R7 and R10 resolved;
R1, R2, R5, R8, R9 and a new R11 open, all accepted. Round 3: R5, R8, R9 and R11 resolved; R1, R2 and the new
R12 and R13 open, all on the scripts of `b1a3/`, all accepted (lock held through the cleanup, a lease reader
that verifies absence and validates the record, positive evidence that each nightly engine is idle, one
cleanup result per queue start). Round 4 READY was posted 2026-12-01 01:41 UTC (digest `be507f30...`), with
the correction that the PR comment on huge pages is answered. The reviewer wrote `REVIEW_COMPLETE` for round 4
and that digest at 01:42 UTC: all 13 findings resolved, "No further comments." The handoff is final in that
version. A later change of the file needs a new review session. Not done by anyone yet: step B1 (no script of
the check exists) and every machine run of item B.

**PR comment on huge pages (7296352853, jhan, 2026-12-01 00:27 UTC):** do huge pages of 2 MB or 1 GB change the
result? Answered on 2026-12-01 01:19 UTC by another session, on jhan's word in its chat ("Please respond" with
the link): comment 7297375527, no code change. Its record:
`intel-AMX/exec/pr5666-hugepage-20261130/README.md` (the sampled accesses of 8 stored runs mapped to page sizes,
the THP mode `madvise` of all four machines, two independent checks). Facts on record, also in
`intel-AMX/exec/pr5666-general-20261130/stack-pages-20261201.txt`:
- tron maps its own data from huge page files of 1 GB (`src/system/huge.cpp`).
- Direct: in the 13 runs of andoria-11 with stack pointer samples, all 776,472 samples of worker threads lie
  in stack mappings with 4 kB pages. Corroborating only: in every stored engine record, the mappings of the
  same kind report 4 kB (andoria-11: 193,879 of 196,316, the others hold no page; no transparent huge page).
- Not measured: a run with the thread stacks on huge pages. The test program of the root-cause plan has a
  setting for the page size of the K data and none for the page size under the work arrays. The other session
  proposed that setting to jhan on 2026-12-01. jhan has not decided.

**Why:** jhan wants placement to follow a design, not one fix per variable. The stored tests show that no rule
gives the offset yet and that the wrapper of the PR costs 0.59 % on the Intel CPU in the llama-3.1-8b kernel.

**How to apply:**
- Do not start item C or D, and do not use andoria-b1a3, on the strength of the handoff alone. Each needs
  jhan's word as the handoff says.
- A variable at a constant slow offset passes the stack position scan. The scan finds a dependence, not a slow
  place. Keep this limit in every text about the check.
- Before a text states the state of another session's work, read that session's record (its state table and
  folder), not only its plan file, and read it again before each submission. On 2026-12-01 the plan file said
  "no step has run", while its session had jhan's order for 10 minutes and later built the scripts that my
  handoff assigned to a new step. The PR comment that my handoff called open was answered 16 minutes before
  my round 3.
- This memory folder is shared by the sessions of this project. Another session edited this file on
  2026-12-01 01:20 UTC. Read a memory file again before rewriting it.
- Before a plan reuses run scripts on a machine with a hard stop time, read the scripts for three things (the
  reviewer found all three in round 1, I had not looked): a wait without a limit (`flock`, `sleep` in a retry
  loop, a stop with a wait per process), a queue that runs on after a failed run, and a read-out that gives a
  verdict from missing or old data.
- Before writing "no run recorded X", search the stored result files for X. The run script stored the mapping
  lists of every engine, and I claimed the page size was not recorded.
- A search for leftover test processes by a text of the command line also matches the shell that runs the
  test. Test recorded process numbers one by one.
- Related: [[amd-fix-execution]], [[tron-attention-stack-position-effect]], [[no-slack-posts-without-explicit-ask]].
