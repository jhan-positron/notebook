---
name: intel-amd-difference-plan
description: "Plan of 2026-12-02 for jhan's top-level question (why the offset loss shows on the AMD CPU only): split from the handoff with jhan's yes; plan, record and result page; tests 1, 1b, 2, 2b, 3, 7, 9, 10 done by 2026-12-03 01:49 UTC; follow-up of 2026-12-03/04 (exec/intel-amd-followup-20261203): answered IN PART, a proved difference NOT covered; the Intel CPU shows a place effect in the plain C program under every copy load, 8 to 31 times smaller with the same copy instructions; a prefetch request removes it on Intel and 74 to 94 % on AMD; what makes it larger on the AMD machine is not named; statements of mine that fell; what waits for jhan; tools and lessons"
metadata:
  node_type: memory
  type: project
  originSessionId: b715106f-0b95-4772-a24b-624ae8b0a043
  modified: 2026-12-04T05:50:00.000Z
---

**Follow-up of 2026-12-03/04 (jhan's five-item prompt; record `intel-AMX/exec/intel-amd-followup-20261203/README.md`, results `exec/results/intel-amd-followup-20261203/`, report page `intel-amd-followup-report.html` there, generator `report/gen_report.py` + `report/report_text.py`, specs `report/update6.md`, `update7.md`, `update7b.md`, `update7c.md` (the later one overrides)):**
- State at the end (2026-12-04 05:50 UTC): "why only on the AMD CPU" is answered IN PART, and a proved difference between the two systems is NOT covered. In the plain C program the Intel CPU shows a place effect too while other cores copy memory (+1.4 to +2.1 %, +0.26 to +0.37 us per visit, under every copy code), 6 to 31 times smaller than on andoria-07 with the same copy instructions where it shows (see the update line below). Not decided: whether it is the same effect. Not known: what makes the AMD effect larger. The number of ways of the first-level data cache was tested and does not explain the size. Details and numbers: [[kvhello-kvmini-amd-offset-repro]].
- Update 2026-12-04 06:16 UTC (qsrc test, Intel run11 and AMD run16, README rows 06:01 to 06:16): the Intel effect also depends on the place of a second array (the heap source of the query rows): none at some places, at most +0.37 us; no place takes the AMD delay away (+2.0 to +9.3 us under the same copy instructions; 6 to 31 times where the Intel effect shows). This is a mark against 'one effect on both machines'; still not decided, and a proved difference is still NOT covered. The check workflow ended: 53 findings, 40 confirmed, 13 partly, 0 refuted. Report spec: report/update7d.md over update7c.md.
- Statements of mine that fell on the way, each wider than its data: "a property of the AMD system", "the Intel CPU shows no slow place", "the delay needs a loaded memory path", "the same kind of delay, about 50 times / about 20 times smaller" (percent and time mixed at chosen offsets; then two different copy codes compared), "a prefetch request removes it on both CPUs" (AMD: 74 to 94 %), "a proved difference is covered for the size", "the delay comes when other cores read lines through the caches" as a cause. A check workflow (finders plus refuters, run wf_90154dda-386) found the last four before the page went out: run such a check on the report spec before the final page, not after.
- The stream mode "copy" of the C program was the C library memcpy (non-temporal stores on andoria-07, rep movsb on delphi-3b35): see the trap in [[kvhello-kvmini-amd-offset-repro]].
- Measured on andoria-07: counters in four load states: the delay and a drop of the hardware prefetch requests to memory (to 0.57 to 0.61 times per 1,000 stores) come together; no TLB misses. An association, not a cause.
- Open: capture on the Intel CPU under a copy load (jhan's `sudo sysctl -w kernel.perf_event_paranoid=1` on delphi-3b35; the value was still 4 at 05:38 UTC of 2026-12-04), a second AMD machine (andoria-11 reads 359 to 364 GB/s per socket, andoria-07 214 to 234), single AMD prefetchers off (MSR C000_0108, root), a memory latency probe under the copy loads on both machines, the cache-group split under the ordinary-store copy.
- Prefetch fix on Intel (queue fq, 115 runs on delphi-3b35): no loss of the yardstick size in 7 of 8 comparisons; decode rate open in 1 case (16 users, AMX on, -0.51 %). AMX on: no offset effect in the layer time (6 of 6 contrasts same); the arrays of the AMX code path were not moved.
- Capture on tron on AMD (andoria-07, IBS): K-row reads miss L1 6.5 % against 1.7 %, in both CPU halves; no TLB difference at these reads. Intel capture not done.
- Machines: andoria-07 named by jhan on 2026-12-03 for this work; andoria-b1a3 closed for 2026-12-03 on jhan's word (Rhys needed it).

**Decisions of jhan, 2026-12-02 (chat):**

- "yes, split": the question "why only on the AMD CPU" got a plan of its own. The handoff
  `muse-glimmer/status/12-1-handoff.md` stays unedited as the reviewed record (front 1). This plan is front 2.
- "Still use the CI machine as you did yesterday andoria-b1a3, just make sure to follow the usage guidance": this
  named andoria-b1a3 for the AMD tests of this plan. That window is over (18:35 UTC of 2026-12-02 to 01:49 UTC of
  2026-12-03). A new window needs jhan's word again.
- My reading, not jhan's words: "as you did yesterday" covered the stop of the nightly engines through platformd,
  with every idle check, never restarted by us. I wrote this reading to jhan before the first stop. jhan did not
  object. It held for that window only.

**Where things are.**

- Plan: `intel-AMX/muse-glimmer/status/PR5666-intel-amd-difference.md` (state paragraph of 2026-12-03 01:59 UTC
  in section 1, test table in section 4). No reviewer has checked it.
- Record with the state table (the source of truth for what ran and when):
  `intel-AMX/exec/intel-amd-diff-20261202/README.md`. Read-outs and page inputs:
  `intel-AMX/exec/results/intel-amd-diff-20261202/` (Intel run files under `delphi-3b35/l2/`). AMD run files:
  `exec/results/amd-mech-20261130/andoria-b1a3/l2/`.
- Result page: https://claude.ai/artifact/H6zvsL4ZzR3tVqKg6kuLeY (private, version 4 of 2026-12-03 03:13 UTC).
  Since version 4 it is a two-part investigation report, made on jhan's command `/report-investigation` with the
  argument "re-generates the report": part 1 answers on two letter pages (3 findings, 3 figures), part 2 is the
  record (11 checks, the source of every number of part 1, the candidates table, the earlier sections, other
  checks). Source `exec/results/intel-amd-diff-20261202/intel-amd-difference-report.html`, made by
  `gen_report.py` with `report_investigation.py` (the layout and the texts of part 1) and `report_text.py` (the
  texts of the record, numbers only through `{name}`) from the read-outs named in `report-inputs.json`.
  `python3 -B gen_report.py <scratch file>` builds a trial copy. Without an argument it writes the published
  source. `print_check.py <file>` must say "layout rule ... kept". Publish the same file path again to keep the
  link. The long layout of version 3 is kept beside the page (`...v3-long-layout.html`).
- Tools in the record folder: per test a spec maker and a read-out (`make-test1-spec.py`, `test1-readout.py`,
  `test1b-readout.py`, `test2-readout.py`, `scan-readout.py`, `make-y2-spec.py`, `y2-readout.py`,
  `make-users-spec.py`, `users-readout.py`, `users-hist.py`, `make-k10-spec.py`, `k10-readout.py`),
  `sw-own-join.py` (the four parts of the layer time, a set = 4 pairs from a base pass), `smoke-check.py`,
  `watch-queue.sh` (AMD) and `watch-queue-i3b35.sh` (Intel).
- Probe builds: Y (`a0b197549f9e764e`, block timers, holds `TRON_PROBE_K_PREFETCH`), Y2 (`e1f1d51e6634157d`,
  Y plus waits and extra reads, local commit `0b94c24945`, branch `jhan-attn-probe-y2`, never pushed). Build E
  has no block timers.

**End state, 2026-12-03 01:59 UTC: "why only on the AMD CPU" is NOT answered.**

- Ruled out as the cause: the run settings of the Intel runs (the AMD CPU loses +8.96 us with one engine,
  55 workers and 16 huge pages, test 1b) and the count of users (Intel shows no block difference with 4 and with
  16 users, AMD shows one with both).
- Not supported: first-level cache load (test 3, Intel "same"), the pace of the loop (test 7, the block
  difference stays at the Intel pace, formal outcome undecided), the size of the caches (test 9, Intel shows no
  block difference with 1,194 MiB of rows per decode step).
- New condition (test 9, AMD): no block difference with 1 and 2 users on one engine. +105.9 ticks with 4 users,
  +280.6 with 8, +101.7 with 16. The fall at 16 users is not explained.
- Narrowed (test 10, exploring, cell T = 4 users at prompt 2048): the request `TRON_PROBE_K_PREFETCH=8` removes
  the block difference (+2.6 ticks against +108.1) and 71 % of the layer loss (+5.23 us to +1.52 us). The rest
  lies between two jobs, not in the attention job. About 11.7 % of the AMD blocks stay slow with the request
  (a group about 1.9 us above the usual block that neither the offset nor the request changes).
- The request also helps at the fast offset in that cell (-3.08 us, -1.34 %). This conflicts with comparison P1
  of the root-cause work (+0.03 us, build P, cell G). No run explains the gap.
- Intel with AMX off: the request changes the layer time by -0.53 % (4 users) and -0.99 % (16 users).
- Not known: which part of the AMD core brings a K row late at the slow offset. One lead is stored in the record
  of the root-cause work (state row of 2026-12-01 18:19 UTC, exploring, AMD CPU only): at the slow offset the
  first-level stream prefetcher makes 5.5 % fewer requests (923 against 977 for each million multiply-add
  operations). The page (since version 3) and the plan name it as a lead, not as a proof. Before I write
  "no test names X", I check the record of the other front for a stored lead on X.

**After the window.** The nightly test of 2026-12-03 started on time (03:07:38 UTC, run 47025212415, read from
GitHub at 03:12 UTC). Its result was not known when I wrote this.

**Waits for jhan.** Root on an AMD machine for the prefetcher switches (test 4). The budget and end rule (plan,
section 8). A further window on andoria-b1a3 (the follow-up of test 1b is designed, three more questions have no
design). Counter access on delphi-3b35. The decision on the prefetch fix belongs to the handoff (front 1).

**Lessons (mine).**

- While a queue runs on a test machine, send no `ssh` to it. Watch through the shared folder. The same holds
  for a scheduled check during the nightly test on andoria-b1a3: read GitHub (`gh run list -R
  positron-ai/systems_test --workflow system_ci_genoa96_rinzler.yaml`), do not run the state reader.
- The shared folder is on NFS. A test for one new file name can say "missing" for minutes. A listing of the
  folder shows the file at once.
- The dry tests (`b1a3/dry-tests.sh`) fail when any process of the account has `l2-chain.sh` or `l2-run.sh` in
  its command line. Run them alone, and use globs for these names in other commands.
- A time written into a plan or record comes from `date -u` in the same command. I wrote times ahead of the
  clock four times in this work.
- The end signal of an AMD queue is the line "watchdog ends" in `watchdog-<name>.log`. Start the next queue
  only after it.
- An engine start fails at random when its process number equals the one of an old run file ("Failed to open
  run file ... Permission denied"). The queue repeats the attempt once. Name it in the end row of the queue.
- A start check with `pgrep -f` must not match its own ssh command line.
- A comparison of two offsets cannot show a slow range elsewhere. Scan all offsets on a new machine first.
- 8 pairs give est. 55 % chance of a decided verdict for a loss of +4.4 us with sd 1.8 us against the limit
  2.6 us. 16 pairs give est. 93 %.
- After a Python edit of a file inside Bash, the Edit tool needs a new Read of that file.
- A figure of part 1 that lists the tested differences must cover every row of the candidates table of part 2.
  My first Figure 3 left out two rows (software versions, second CPU socket). I found it by comparing the two.
- A value typed from another record (the counter values of the root-cause work) is checked against that record
  before the page goes out. The same row held a value that points the other way (stride prefetcher, +45 %).
  Part 2 of the page names it since version 4.

Related: [[amd-mech-investigation]], [[one-system-only-prove-the-difference]], [[andoria-b1a3-access-facts]],
[[timed-runs-keep-side-commands-off]], [[intel-prefetcher-vendor-texts]], [[html-print-check-recipe]].
- Update 2026-12-04 12:38 UTC: final result page of the follow-up published, https://claude.ai/artifact/6q4xAbGcUsUyRE2hR5deDS (version of 12:35 UTC). State unchanged: answered IN PART, a proved difference NOT covered, the capture on the Intel CPU has not run (kernel.perf_event_paranoid still 4 on delphi-3b35 at 12:37:59 UTC; jhan offered to run `sudo sysctl -w kernel.perf_event_paranoid=1`). The matched pair for the headline: while other cores copy with non-temporal stores (same lab copy load5, two starts each), Intel +0.30 to +0.33 us against AMD +7.9 to +9.3 us for each visit, 24 to 31 times, with 72 copy threads against 16. WITHDRAWN: 'under the same copy load at most +0.37 us against up to +9.3 us' (two copy codes). Open with jhan: the sudo command, the rule wording for andoria-07 (he wrote 'we need to update that' on 2026-12-03; my proposal went out in the final report, no edit of CLAUDE.md before his pick), the C program on andoria-11, a root session on an AMD machine for the prefetcher bits, all 72 cores of the Intel socket, the run that moves the arrays of the AMX code path, the build of the corrected fix, the files left on the test machines, the republishing of the old page (12 uses of the label 'exploring'). Lessons of the page work: [[report-part1-fit-and-claim-lessons]].
- Update 2026-12-04 22:50 UTC: the perf capture on the Intel CPU HAS RUN (jhan set kernel.perf_event_paranoid to 1; delphi-3b35, 21:33 to 22:15 UTC, machine slot released). Result page https://claude.ai/artifact/HYgy3wuw9ZzBQwsPmWhd89 (version of 22:49 UTC), record `exec/intel-amd-followup-20261203/intel-capture.md` section 15, page file `exec/results/intel-amd-followup-20261203/intel-capture-result.html`. In tron (build E, both work arrays at 512 against 2,304) all 12 main measures of the Intel capture say 'no difference' (K-row loads not from L1: 0.66 against 0.70 %; AMD: 6.55 against 1.67 %); the formal rule line is NO VERDICT for 1 bad sample of 218,227. No TLB signal on either CPU, so jhan's lean to a TLB miss is not supported. C program under the copy load (kvmini4.load6, qsrc at 1,088): +2.09 % visit time on Intel, +1,017 clock cycles per 1,000 K-row reads, the stall cycles behind an L1 miss rise by 850, the counted L1, L2 and L3 misses do not rise; the 16 pair runs do not count by the rule (throttled samples); outside the rule the fill-buffer hits of the K-row loads are +8.5 %. STILL NOT ANSWERED: why the effect is larger on the AMD CPU; a proved difference is NOT covered. Waits for jhan: kernel.perf_event_paranoid back to 4 or not; root restore of kernel.perf_event_max_sample_rate (fell to 1,000, see [[perf-sampling-kernel-limit-and-exit-codes]]); a repeat of the 16 pair runs. The main session muse-glimmer-d3 folds these results into its own page.
- Update 2026-12-05 03:09 UTC: the SECOND TEST OF ITEM 3 is complete (jhan's question of 2026-12-04 17:35 UTC on the sentence 'The arrays of the AMX code path were not moved'; answer: no, the first A/B test moved an array of the dot-product loop only, about 3.7 % of the key tokens with AMX on; product code unchanged). Test 2 moved the five work arrays of the AMX code with the uncommitted switch build YB on delphi-3b35: no tested place changes the layer time by the size that counts, the decode rate is undecided in 6 of 14 pair comparisons, slow starts with 4 users have no known cause (numbers in [[tron-amx-code-work-arrays]]). Page https://claude.ai/artifact/6q4xAbGcUsUyRE2hR5deDS version 1796440141-4bef (file `exec/results/intel-amd-followup-20261203/intel-amd-followup-report.html`, generator `report/gen_report.py`, publish from a copy in the session scratch folder). Machine slot released 03:02:25 UTC (`delphi-3b35/icap-slot.txt`); the session muse-glimmer-9d (K-row prefetch PR) asked for the slot in that file and is not in my agent list. Two check workflows on the page text ran at publication time (their result goes into section 12 through `FINAL_CHECK` and `COUNT_CHECK` in `report/part10.py`). STILL: why only on the AMD CPU is answered in part, a proved difference is NOT covered. Waits for jhan: the rule wording for andoria-07 (A or B), the C program on andoria-11, a root AMD machine for the prefetcher test, all 72 cores of the Intel socket, the run with the corrected form of the fix, the old page (12 uses of 'exploring'), files left on the test machines (our four huge page files on delphi-3b35 too), `kernel.perf_event_paranoid` back to 4 and `kernel.perf_event_max_sample_rate` back to 25,000 on delphi-3b35, a repeat of the 16 pair runs of the capture and a counter or sample test for the stores, whether my points on the capture record go to the capture session. Methods of that night: [[repeat-undecided-comparison-rule-first]], [[exploring-followup-selection-effect]].
- Update 2026-12-05 04:35 UTC: page version 1796445296-3d53 (same link) holds the 41 confirmed findings of the two check workflows on the page text: C (26 findings, 21 confirmed) and D (21 findings, 20 confirmed). Answer row 3 now says first: tested twice with AMX on, in test builds, no product code changed. WRONG in the version before: 'The sign changes from queue to queue' (the mean lies below 0 in the queues aq2 and aq4 and above 0 in aq7). The design note `intel-queue.md` has a block 'Corrections and one closed lead' of 04:28 UTC (the pass-number pattern of the slow starts has no path into a run). In `report/part10.py` the check constants are CHECK_C, CHECK_D and CHECK_E (FINAL_CHECK and COUNT_CHECK are gone). Check workflow E (run wf_784633a4-2ef) is the last read of the 46 changed places, started 04:33 UTC: put its counts into CHECK_E, apply its confirmed findings and publish once more. What waits for jhan is unchanged (list of the update above).
