---
name: amd-fix-execution
description: "Execution of the AMD slowdown fix plan (handoff of 2026-11-28) - all runs done, tron draft PR 5666 (fix for Muse Glimmer only) open since 2026-11-30; review round 1 answered the same day (head 31d665ab90, replies posted); jhan asked on 2026-11-30 for a general placement solution in place of the specific fix, design reply posted 2026-12-01, direction of the PR open; where the record is, what waits for jhan, queue traps on andoria-11"
metadata:
  node_type: memory
  type: project
  originSessionId: 0eefed59-0114-49d5-ae2e-ca99f9aea3b3
  modified: 2026-12-01T00:47:53.417Z
---

jhan asked on 2026-11-28 to execute `muse-glimmer/status/fix-amd-regression-handoff.md` (the reviewed plan
`fix-amd-regression.md` beside it). All runs of the plan and of the extra work ended on 2026-11-30 00:26 UTC, and
the machines are cleaned up. jhan answered the final report on 2026-11-30 with two orders: "Open a draft PR of the
fix for Muse Glimmer only", and "please update it" for the two-page brief. Both are done.

- **PR:** https://github.com/positron-ai/tron/pull/5666, a draft, opened 2026-11-30 04:44 UTC, label
  `Skip benchmarks`, branch `jhan-attn-work-array-placement-kv16`, base `d78690dbf6`. Head since 2026-11-30
  18:00 UTC: `31d665ab90` = the two code commits (`3a2ab20de8`, `986cdca562`, tested as build S), the changelog
  fragment (`79d3115d23`) and the commit of review round 1. Body = `exec/pr5666-review-20261130/pr-text/body-r1.md`
  (1,999 words, made by `make_body.py` there from the first body `exec/amd-fix-20261128/pr-text/form1-kv16.md`).
- **Review round 1, answered 2026-11-30 (record: `intel-AMX/exec/pr5666-review-20261130/README.md`).** jhan's
  account had left a comment (05:42 UTC, why does the place of the data change the speed) and a review with 2
  inline findings (05:45 UTC, output of a review agent). jhan asked in the chat at about 17:10 UTC: "Please
  respond to review comments at PR5666", and for a plan for the comment. I read this as the go for a fix commit,
  the push and the replies. jhan has not commented on that reading yet.
  - Commit `31d665ab90`: the table is `MEASURED_BF16_WORK_ARRAY_OFFSETS` (key: element type bf16, head size,
    kv_mul), so only the Muse Glimmer kernel is placed. The test moved to `t/t_amx_dispatch_dtype.cpp`: the dotter
    loop reports the addresses of both arrays under the macro `TRON_ATTN_WORK_ARRAY_PROBE`, which only that test
    target sets (`DEFINES` in `t/CMakeLists.txt`). `t/t_llama_unit.cpp` equals the base again.
  - Checks at that head (build R, tree `swd-r`): both kernels equal build S instruction for instruction, so no
    performance run. Unit tests pass on sw-dev-01 and on delphi-3b35 with AMX on and off. Mutation check: every
    removed placement fails the case. Test program +35 ms (+4.4 %), so no registry refresh.
  - Posted: review 6117674027 (replies 4743343608 and 4743344071), conversation comment 7287267187, new body.
    Both threads are answered and not resolved (the reviewer resolves).
- **jhan wants a general placement solution (comment 7294790709, 2026-11-30 23:10 UTC), answered 2026-12-01
  00:16 UTC (comment 7296135311).** jhan's words: the change is "specific to address one stack data", "we need a
  more structured design" (variables declared "through an infra", placed "at premium memory locations"), "I'd
  rather explore such general solution than the specific handling at this PR". In the chat: "The current fix looks
  to me a pointed mitigation. I like to see a more general solution. Please post your response to PR."
  - The reply changes no code. Design: one rule (the speed of a kernel must not depend on where its stack data
    lies) and five steps (detect by a scan of 16 stack positions, locate, place, guard, re-check). It shows the
    steps on existing variables with the stored results, and names two missing parts: no rule gives the offset
    (2,304 is one of the slowest offsets of llama-3.1-8b), and the wrapper costs 0.59 % on the Intel CPU with AMX
    in the llama-3.1-8b kernel.
  - Proposed work items: A the cause, B the scan as a regular check, C a placing form that passes for llama-3.1-8b
    on both CPUs, D the move into shared code. The recommendation (continue the PR, start A and B in parallel)
    differs from jhan's stated preference, and the reply says so. jhan decided on 2026-12-01: "PR 5666 does not
    need to wait for general work". The general work has its own memory: [[general-placement-work]].
  - Record: `intel-AMX/exec/pr5666-general-20261130/README.md`. Two observations reported to jhan, not changed:
    the PR description calls `apply_page_tok` the compiled function (it is `apply_page_range` with it inlined),
    and the PR wraps `dot_q` although its place shows no effect.
- **Comment on huge pages (7296352853, 2026-12-01 00:27 UTC), answered 01:19 UTC (comment 7297375527).** jhan
  asked whether the 4096-byte page size of the PR holds with huge pages of 2 MB or 1 GB, and said in the chat
  "Please respond" with the link. The reply changes no code. Record:
  `intel-AMX/exec/pr5666-hugepage-20261130/README.md`.
  - Measured from 8 stored runs (`access-page-size.py` there): every sampled K-row read lies on a 1 GiB
    hugetlbfs page, and every sampled access to `dot_q` and `s_pages` lies on a thread stack with 4 kB pages.
    No transparent huge page in the stacks. THP mode `madvise` on all four machines.
  - Not measured: the work arrays on a huge page. Two options reported to jhan, not decided: one sentence on
    this in the source note of the PR, and a setting for the page size under the work arrays in the test
    program of the root-cause plan.
- **Comment on Intel against AMD (7321862151, 2026-12-01 18:56 UTC), answered 22:54 UTC (comment 7328479726).**
  jhan asked whether the same data lie at different memory locations on the two CPUs and whether the Intel
  location is the faster one, and said in the chat "Please address review comments at PR5666" with the link. The
  reply changes no code. Measured on delphi-3b35: one program file has the same array offsets on both CPUs, and
  the Intel CPU shows no effect of the offset. Record and open points: [[pr5666-intel-amd-answer]]. A second
  comment of the same account (7321713778, 18:52 UTC) repeats three sentences of comment 7294790709. It is not
  answered, and it waits for jhan's word.
- **Not started, each needs jhan's word:** the label `Run CI` (the default CI skips build and test jobs for a
  draft without it), the legacy CMake workflow ([[tron-manual-legacy-ci-run]]), the step to ready for review, a
  squash of the commits. At 18:05 UTC on 2026-11-30: 6 checks pass, 12 skipped, no bot review 4 minutes after
  the push.
- **Record:** the table "State" in `intel-AMX/exec/amd-fix-20261128/README.md`, newest entry last. It names every
  step that ran, its result, and every rule that was fixed before a step. Read it before anything else.
- **Results:** `intel-AMX/exec/results/amd-fix-20261128/<host>/`. Result page: `gen_report.py` with the texts in
  `report_state.py`, output `results/amd-fix-20261128/report.html`. Private artifact:
  https://claude.ai/artifact/G65ffGYWGcGDwV52vF6M5h (version 16; in a new session: read it once, then publish the
  same file with `url`). Two-page brief: version 2 since 2026-11-30, see [[brief-report-style]].
- **tron source of round 1:** work tree `~/workspace/ai-runs/pr5666-review-20261130/tron` (local branch
  `jhan-attn-work-array-placement-kv16-r1` = the pushed head). The local branch of the PR in `swd-s` still points
  at `79d3115d23`. Build tree of the head: `swd-r`.
- **tron source:** local worktrees under `~/workspace/ai-runs/amd-fix-20261128-build/` (`swd-m` = base build M,
  `swd-f` = fix for both models, build F, branch `jhan-attn-work-array-placement`, commit `3a2ab20de8`; `swd-s` =
  fix for Muse Glimmer only, build S, the PR branch; `swd-e`, `swd-g`, `swd-i` = experimental builds, never
  merged). Only the branch of `swd-s` is pushed.
- **Results in short:**
  - Build F (both models): AMD: every check of Muse Glimmer (8 passes) and of llama-3.1-8b with 32 users (4
    passes) passes; one control-cell check is not decided (+0.13 %, -0.36 % to +0.62 %). Intel with AMX on:
    llama-3.1-8b -0.59 % (-0.97 % to -0.21 %), not decided after 8 passes.
  - Build S (Muse Glimmer only, the PR): Intel: no loss. AMD: every check that reads build S passes; the check
    that the base build loses at its slow stack position is not decided (-1.19 %, -1.58 % to -0.80 %, limit
    -0.85 %). llama-3.1-8b keeps its kernel and its position effect.
  - Build I (no page-aligned frame, test build): leads only. AMD: as fast as build F within the limit; Muse
    Glimmer does not depend on the stack position; llama-3.1-8b is slower at its slowest setting (+5.73 us,
    +1.74 to +9.72 us, limit 5.3 us, open), although its score array lies at the intended offset. So this form
    is no full fix for llama-3.1-8b as it is. The PR body therefore names no remedy for llama-3.1-8b.
- **Still with jhan:** the CI runs and the review step of PR 5666 (above), the three checks that are not decided,
  the way for llama-3.1-8b, decisions 3, 4, 5 and 7 of the plan, whether the test trees may be removed, and the
  plan for the mechanism ([[amd-mech-investigation]]). The long result page (artifact G65ff...) still shows the PR
  at its first head; the two-page brief names nothing that round 1 changed.
- **Left on the machines:** arm trees and script copies under `/var/tmp/jhan` on andoria-11 (9.2 GB) and
  andoria-07 (3.4 GB), staged builds on delphi-3b35 (1.1 GB), 26 GB of source trees with builds under
  `~/workspace/ai-runs/amd-fix-20261128-build`. Kept for more passes; jhan has not said to remove them.

**Why:** the handoff binds the work: no push, no PR and no hand-started CI run without jhan's go. A go for one
action does not cover the next one.

**How to apply:**
- After any push to PR 5666, read the PR again before a reply, and test a bot finding before acting on it
  ([[tron-pr-push-triggers-bot-review]]). Commits on the agent machine need `--no-verify` after hand checks
  ([[tron-commit-hook-on-agentsrv]]).
- tron rules for a new PR (agent guide and `changelog.d/README.md`, read 2026-11-30): add `Skip benchmarks`,
  never add `Run CI` without the user's word, and push the changelog fragment `<PR>.<section>.md` after the PR
  has its number (one line, at most 80 characters, imperative mood).
- Before starting a queue on andoria-11, look at what runs: `pgrep -u jhan -af '[q]ueue-'`. Never copy large
  files to the machine while a run is active; the queues copy their own files inside the queue lock.
- Queues that wait for the same file lock get it in no fixed order. To fix an order, start a queue only while its
  predecessor runs, or run the queues one after the other in one detached shell.
- A command line that names a run script (`l2-chain.sh`) makes the waiting queues wait for that ssh session.
- Log in as `ssh jhan@andoria-11`. Read progress from the shared results folder, not by a login during a run.
- Write README times with `time.gmtime()` inside the script that writes the row. My typed times ran 1 to 8
  minutes ahead of the clock several times on 2026-11-29.
- Pilot queues in the llama-3.1-8b cell: single reference runs of the Nov 26 nightly file come out 7 to 10 us
  high and make a queue "noisy" by the rule, while the Nov 25 file stays within 1.2 us. Cause not known.
- The unit test filter of `unit-tests.sh` leaves out 3 test cases on the build host ("attn-stats FUSE
  leaves ..."), not 1.
- `intel-AMX/exec` is in no git repository (checked 2026-12-01), so a PR reader cannot open its records. In a PR
  text, cite the PR description or the source note where they hold the number, and say that the test record is a
  local file.
- Before the long reply of 2026-12-01, two independent subagent checks found real defects (my practice, not a
  rule of jhan): a fact check against the result files, and a read of the draft as the commenter. The second one
  found that a variable at a constant slow offset passes a stack position scan, and that my recommendation
  disagreed with jhan's stated preference without saying so.
- The two subagent checks found real defects again on 2026-12-01 (the reply on huge pages): a shared line
  pattern dropped 497 samples without a message, and a fact that I called missing was in a file that another
  session had written 30 minutes before. Before writing "not in our records", list the newest files of the
  result folders again.
- Related: [[amd-regress-execution]] (the test day before), [[tron-attention-stack-position-effect]],
  [[pr5022-nightly-watch]] (its cron jobs live in the session that executes this work).
