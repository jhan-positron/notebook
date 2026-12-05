---
name: amd-mech-investigation
description: "Root-cause work for the AMD stack-position effect of tron's attention kernel (jhan's comment on PR 5666, plan status/PR5666-root-cause.md): run window 1 on andoria-b1a3 is over (2026-12-01 11:45 to 2026-12-02 01:47 UTC); the loss follows the array that the softmax step writes, the join wait of the workers grows by about half of the loss, the CPU cause is not named; the handoff was revised and reviewed on 2026-12-02 and corrects three counts of the record; where the record, the result page and the probe builds are; what waits for jhan; traps of the probe builds, queues and read-outs"
metadata:
  node_type: memory
  type: project
  modified: 2026-12-02T06:06:11.876Z
  originSessionId: f54365ed-343b-4abf-9345-95f47601acb2
---

**Task.** jhan wrote on tron draft PR 5666 on 2026-11-30 05:42 UTC: "So, we are not clear why data section move
would cause performance regression? If so, please investigate." Plan: `intel-AMX/muse-glimmer/status/PR5666-root-cause.md`
(six steps; success = a named cause that predicts both curves and that one change removes). jhan's order of
2026-12-01 00:36 UTC: "Execute status/PR5666-root-cause.md on andoria-b1a3" (watch Slack for the counter permission,
follow the machine rules). jhan's answers the same hour: engine stop "Yes, for this task", first runs "Start at
lease release". Not answered by jhan: prefetchers off (needs root), andoria-07 as second machine for step 5, the
budget.

**Top-level question from jhan (2026-12-02, after my report), not answered:** why does the problem happen on the AMD
CPU only? libtron is one binary, and a peer session measured the same array offsets on both CPUs and no loss on the
Intel CPU (PR 5666 comment 7328479726, record `exec/pr5666-intel-amd-20261201/README.md`). jhan: whatever fix we
propose, we must prove which difference between the Intel system and the AMD system causes the different effect.
Run window 1 did not cover it. The handoff `intel-AMX/muse-glimmer/status/12-1-handoff.md` (written on jhan's
request) holds it as section 1, with eight differences and a test for each (first: the AMD comparison of 512
against 2,304 with 1 engine and 4 users, read on engine `0-2` alone, with 2 engines as the control; second: probe
build Y on delphi-3b35 with AMX off). No test has proved a difference between the two systems. See
[[one-system-only-prove-the-difference]].

**Where things are.**

- Handoff for the next session or for jhan: `intel-AMX/muse-glimmer/status/12-1-handoff.md` (context, state, the
  proposed fix with its draft, next steps, decisions for jhan). A second session revised it, and a reviewer agent
  checked it with the skill inter-agent-review-loop: review complete 2026-12-02 06:05 UTC (5 rounds, 12 findings,
  file `12-1-handoff.md.review.md` beside it). Take numbers from the handoff, not from this memory.
- Draft of the proposed fix (prefetch request for the K rows, 8 tokens ahead, the form of build P):
  `exec/amd-mech-20261130/draft-k-prefetch.patch` against tron main `da12ea94c2`, local branch
  `jhan-k-prefetch-draft` (commit `d75c66968e`, tree `swd-a`, never pushed). It compiles and passes `t_llama_unit`.
  No run on a test machine. jhan asked to preview the code of a proposed fix, so a recommendation of a fix gets a
  draft diff with it (my reading of the question).

- Record with every design, prediction and result: `intel-AMX/exec/amd-mech-20261130/README.md` (Short version and
  state at the top, state table near the end). Results: `intel-AMX/exec/results/amd-mech-20261130/`.
- Result page of run window 1: https://claude.ai/artifact/LGyDkdvZGwj9HqejBatRLY (file `window1-report.html` in the
  results folder, generator `gen_window1_report2.py` with `window1_report_text2.py`; in a new session read the
  artifact once, then publish the same file with `url`). Page of step 1: https://claude.ai/artifact/FKxqFxVC5Z5tEpbrWyrUMh.
- Probe builds: local branches `jhan-attn-probe-<letter>` of `~/workspace/tron` (never pushed), trees
  `~/workspace/ai-runs/amd-mech-20261130-build/swd-<letter>`, staged `swdbuild.<letter>-<commit8>`, arms in
  `b1a3/settings-andoria-b1a3.sh`. Newest is Y (holds every timer and switch). Run scripts and machine rules:
  [[andoria-b1a3-access-facts]]. Newest script copy on the machine: `scripts-18`.

**State after run window 1 (2026-12-02 01:52 UTC).** The window is closed, the machine was left clean, the nightly
engines were not restarted by us (rule). Two session cron jobs check the nightly test at 03:27 and 12:12 UTC
(step 10 of the runbook); they die with the session.

- Controlled: slow offset 512 against 2,304 costs 3.9 to 6.0 us per layer for Muse Glimmer (cell G). llama-3.1-8b
  (1,280 against 3,072): +54.6 us in build P, +34.3 us in build X. A prefetch request for the K rows removes the
  loss for Muse Glimmer ("same") and two thirds for llama-3.1-8b. With an array of its own for the softmax step
  (`TRON_PROBE_EXP_SEPARATE=1`), that array alone carries the loss in both models (cell G +5.3 us "differs",
  llama-3.1-8b +21.3 us "differs"). Extra reads next to that array alone: "same".
- Exploring: the join wait of the workers grows at the slow offset. In the software-attention layers it grows by
  45 to 51 % of what the layer period grows (pooled values, builds J and E), so it is not an account of the whole
  loss (corrected 2026-12-02: the earlier wording "the loss is waiting for the last worker" was too strong, and the
  timer behind it names the worker that completes a KV head, not the last worker of a layer). The mean kernel time
  changes by 1 % at most for Muse Glimmer and is 3 % lower for llama-3.1-8b. More blocks of 16 key tokens take twice as long (9 against 13 of
  100 with the softmax array at 512). By place in a call: the softmax step of the first visit gets shorter, the
  loops of the next visits longer. Offset scan of the softmax array: high 0 to 640, middle 2,176 to 3,328, low
  elsewhere, at fixed offsets (not relative to the score array or the query copies). Rows add up, no single row,
  order in time has no role, fetching the lines first halves the effect.
- Refuted: H7, X2, X3, S1 (end or start of the access stream), M (first and last head near a page start). Not
  supported: W1 to W3, Y1, Y2, Z2. The plan's H1a, H1b, H1c as worded do not hold.
- Open: the cause inside the CPU; why llama-3.1-8b workers end further apart; the three slow ranges of
  llama-3.1-8b; step 5 on a second AMD machine; comparisons "open" by the rule.

**Waits for jhan.** The three unanswered decisions above. Whether the K-row prefetch request should become the
general fix (it needs checks on both CPUs and both model shapes). Whether a second run window is wanted. The
correction of the D1 numbers (below) and the wrong sentence on the debug page are reported and not decided.

**How to apply (traps that cost time).**

- A request found in a PR comment is no go for runs on a shared machine. Prepare, then ask jhan in the chat.
- In builds Q and later the default is TWO arrays: every one-array run needs `TRON_PROBE_W_IS_S=1`, also llama-3.1-8b.
- A change in the statistics code can change the kernel loop (build X: 84 instead of 75 instructions in the
  dot-product block). Run `exec/amd-fix-20261128/kernel-pair.py` after every build, and put a base comparison of
  the same build into every block.
- `__builtin_prefetch(p, 1, 3)` gives `prefetcht0` on this target, not a write prefetch. Count instructions with
  objdump before writing what a switch does.
- `queue-pairs.sh` has 4 pairs fixed. For exploring blocks use `queue-extra.sh` with single runs and a shared
  reference setting; read with `settings-table.py` and `place-table.py`. The share of blocks of 3,072 ticks and
  more is the most sensitive read-out (sd of single runs 0.1 to 0.7 points, effect 2 to 5 points).
- Arm letters are case-sensitive: builds X and Y are not the nightly files x and y.
- Each queue only after the watchdog of the one before wrote "watchdog ends"; lease and cleanup check before each
  start; a run list newer than the script copy is passed by its path in the shared folder; no login to the
  machine while a queue runs (wait on the files of the shared folder).
- tron's tensor default constructor fills with zero: build probe arrays with `(uninitialized)`.
- Rule of the pilot comparison: "open" needs 4 more pairs once; reference runs that span more than T make the
  queue noisy (the llama-3.1-8b queue dl was noisy by file y, 7.1 us).

**Read-outs of tron's statistics files (lessons of the handoff review, 2026-12-02).** Scripts in
`exec/amd-mech-20261130/`: `join-wait-pairs.py`, `join-wait-readout.py` (writes
`results/amd-mech-20261130/intel-amd-join-wait-20261202.txt`), `run-record-count.py`, `engine-facts.py`.

- Muse Glimmer has 52 layers: 39 software-attention layers and 13 layers with card passes (every fourth layer, 3 to
  51). The leaf `decode_like_totals` mixes both kinds. For a join wait or a layer period, read the layer leaves and
  keep `fpga_query_passes == 0 and period_cycles_w0 > 0`. llama-3.1-8b has no layer with card passes.
- The layer time of the controlled comparisons is: ticks of a layer over the forwards, then the mean over the
  software-attention layers of an engine, then the mean over the engines (`b1a3/scan-summary.py`). A pooled total
  (all ticks over all periods) is another measure: the engines have different counts of periods (1,565 and 1,550).
  Label a pooled value "pooled", and never call it the layer time.
- The layer time of a run with two engines is the mean of both engines. The stored loss of build E is +4.43 us on
  engine `0-2` and +6.37 us on engine `1-2`. A test with one engine has to read engine `0-2` alone in both parts.
  Its stored interval begins at +2.63 us, 0.03 us above the limit of 2.6 us.
- A verdict "differs" has a direction ("side A is slower" or "side A is faster", `b1a3/pilot-compare.py`). State
  the signed difference in every planned outcome, and list "open" and a reversal as outcomes.
- Count run records with `run-record-count.py`. A pattern that asks for a process name behind `foreign_max` skips
  the records with `foreign_max=0.0%`.

**Wrong counts in the record, corrected by later rows of the record and by the handoff (2026-12-02).** Run window 1
has 690 run records, not 436. 18 probe builds were made and 15 probe builds have runs (R, U, W and L have none).
13 of the 52 layers of Muse Glimmer have card passes, not 1. The published result page still says "every worker"
(true for 138 of 139 workers in build J) and "51 of 52 layers". A new version of the page needs jhan's word.

**Corrections that still stand.** (1) D1 numbers: the line pattern of `exec/amd-fix-20261128/perf-mem-summary.py`
drops samples of one cache level; with all lines the K-row miss shares are 8.22 % and 9.04 % at offset 512 and
4.51 % and 4.38 % at 3,968 (posted values 8.1, 8.9, 4.4, 4.3 stand in PR comment 7287267187 and in the plan).
(2) The debug result page of 2026-11-28 says the prefetch counters need root. Wrong: only switching the
prefetchers off needs root.

Related: [[amd-fix-execution]], [[tron-attention-stack-position-effect]], [[general-placement-work]],
[[andoria-test-machines-facts]].
