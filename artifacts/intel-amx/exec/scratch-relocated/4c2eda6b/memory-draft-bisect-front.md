---
name: pr5022-block-bisect-front
description: "jhan's third front for the AMD slowdown of Muse Glimmer: block search of PR 5022 on andoria-07, done 2026-12-03 in both directions (changes added to the commit before the PR, blocks taken out of the PR). Whole loss = gate line + second thread-local buffer; blocks 3, 4, 5 taken out leave the loss; copies of one build differ by up to 0.9 %; record, page link, tools, traps, what waits for jhan"
metadata:
  type: project
---

**The task.** jhan, 2026-12-02: "Binary search of PR5022 code changes and identify the smallest change causing the
regression", beside the two other fronts (CPU mechanism, Intel against AMD). jhan's rules: the software only has to
build (the changed code does not run on AMD), "Do not test on Intel", use andoria-07, "2 blocks are fine, the goal is
to identify the smallest code changes which can repro the problem". jhan's reason: "I suspect our focus on those 2
variables are too narrow". The task text also says "We pick a code change block and revert it, do this one block a
time". jhan chose "Way A": our builds (2 models) run with the glibc setting 3,968, which puts their stacks at the
place of the nightly builds (all models). Bret Craig confirmed through jhan that andoria-07 is free for us.
Two requests of 2026-12-03 on the result page: [[investigation-report-content-rules]].

**Where everything is.**

- Record (source of truth, every step with its clock time): `intel-AMX/exec/pr5022-bisect-20261202/README.md`.
  Sections "Results" and "State". Code of the blocks: `code/blocks.json`, `code/blocks.md` (tool `block-map.py`).
- Results: `intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07` (`analysis-*.json`, `places.json`,
  `engine-split.txt`, `load-*.json`, one record per run under `l2/`), build records and raw kernel comparisons
  (`kernel-pair-<pair>.txt`) under `.../build`.
- Result page: https://claude.ai/artifact/7xYgvhxrAkZTdayENKxCqn (slug `38584499-7ff6-4299-83b6-1f1f53a0c9b1`,
  private), a two-part investigation report. Generator `muse-glimmer/pr5022-bisect/gen_page.py` (reads the record
  and the result files, stops when a text does not match them), print check `print_check.py` beside it. Republish
  with `publish_files` after `list_files`, `base_version` = the live version (`get_artifact`).

**The 5 blocks of PR 5022** (product code lines +120 -51 in 5 files): 1 gate line (+7 -1), 2 kernels as templates
(+37 -13; the second thread-local buffer `P` is its consequence, no changed line), 3 transpose in a header
(+69 -30), 4 no zero fill (+2 -1), 5 view in place of a copy (+5 -6).

**Result (andoria-07, Muse Glimmer, 8 users, prompt 1024; percent change of decode perf against the reference =
our build (2 models) of the commit before the PR, with the 97.5 % interval; limit of the rule 0.85 %).**

- End-point check: nightly builds Nov 25 to Nov 26 -3.01 % (-3.40 to -2.62). Our builds, commit before the PR to
  the PR, at the setting 3,968: -2.86 % (-3.13 to -2.60). So Way A is valid.
- Direction 1, changes added to the commit before the PR: gate line alone -0.20 % (no loss). Second buffer alone
  -1.21 % (-1.45 to -0.97) over 8 passes, about 45 % of the PR loss. Both -2.91 %. Both against the whole PR
  +0.26 % "stable".
- Direction 2, blocks taken out of the PR (revert builds `swdbuild.<letter>-67a380d9`, passes 501 to 504; started
  2026-12-03 04:10 UTC without a new question, on the basis of the task text): PR as is -2.68 % (-2.87 to -2.50).
  Without the gate line (g) -1.63 %, 39 % of the loss given back. Without the second buffer (b) -0.12 %, 95 %
  given back. Without both (n) +0.10 % (-0.15 to +0.35) "stable". Without block 3 (h) -2.96 %, block 4 (f)
  -3.59 %, block 5 (m) -3.01 %: the loss stays. Block 2 as a whole was not taken out, and no other set.
- Reading rule, written before the runs: a block carries a part of the loss only when its revert build is faster
  than every copy of the PR build in the same passes with the whole interval above 0. None of h, f, m meets it
  (passes 505 to 508, four copies of the PR build).
- Two pairs stayed "open" over 8 passes (501 to 508) and are closed as not decided, because the rule allows no
  third look: PR build to its second copy -0.60 % (-0.92 to -0.27), PR build to the build without block 4 -0.85 %
  (-1.07 to -0.63).
- Fixed-place runs (MY EXTRA, not asked for; say so in every report): the same builds moved by the glibc setting.
  No code change with the score array at byte 512: -3.40 %. Whole PR with the score array back at byte 1,984:
  -0.05 %. So the place of the stack data decides the loss. Same-build check (second extra): the reference at the
  stack place of the second-buffer build gives -1.44 %.
- Places: every arm measured = predicted (18 sampler runs; 105 of 386,243 samples are not at the main offset, all
  in entry or exit code of the kernel). Full loss with `s_pages` at byte 512; no loss at 1,984, 2,048, 2,560;
  about -1.2 % with `s_pages` at 4,032. Hypothesis, not tested: the slow zone begins between 3,840 and the page end.
- Both sockets show the same loss in every pair (`engine-split.py`). So andoria-07 is fit for this test.

**Copies of one build differ (weight for all fronts).** At the stack place of the PR, two copies of the PR build
(same sha256) differed by -0.86 % in the passes 501 to 504 and by -0.60 % over 8 passes. Four copies (D and r on
memory node 1, E and s on node 0) span 0.51 % in the passes 505 to 508; the fastest (s) and the slowest (E) both lie
on node 0, and E to s is +0.52 % with a spread of 0.03 between the passes. So the memory node of the copy does not
explain it. One copy moved by about 0.5 % between two queues. Cause not known. Hypothesis, not tested: the
physical memory pages that hold the files of the copy. Yardstick: at this stack place a difference below about
0.9 % between two builds is not an effect of a build, unless several copies of each build ran.

**Build without block 4 (f).** Slower than each of the four PR copies (-0.44 to -0.95 %, every whole interval below
0). Not read as an effect of block 4: one copy only. One fact speaks for an effect of the build: its compiled loop
per key token differs from the PR build (208 against 207 instructions, 24 against 25 stack slot accesses, start 49
bytes later; `build/kernel-pair-D-f.txt`), while the zero fill itself lies in the AMX branch and never runs on the
AMD CPU. If real, block 4 is a gain of the PR, not a part of its loss. Deciding check, not run: several copies of
build f beside several copies of the PR build, about 1 hour on andoria-07.

**Not answered.** Why the place is slow on the AMD CPU and not on the Intel CPU
([[one-system-only-prove-the-difference]]); say so in every report of this work. Which data inside the frame costs
the time (every step moves whole frames). The cause of the differences between copies.

**Lessons for later A/B tests and reports.**

- Keep two or more copies of the reference build AND of each test build in every queue when the expected effect
  is below 1 %. A single same-build control pair is not enough: its difference changed between two queues.
- One run had one slow round (`G__E__p204`, 74.27 against about 77.0 tokens per second, both engines), no cause in
  the run record. It alone made a pair "open". Read the rounds before reading a mean.
- The seeded shuffle of `queue-counted.sh` gave the same arm order in two passes. Read the arm orders from
  `l2-chain.log` before reading a position-sensitive pair.
- `settings-andoria-07.sh` is read again after the arms file, so an arm letter that the settings file already uses
  wins over the arms file. New arm letters go to the end of the settings file. Check the build of the first run of
  every new arm (every run record names the sha256 of its rinzler).
- An arms file that a sampler queue reads must not export `ARMS_G` (every spec line then runs all arms).
- Two build machines give different code addresses for one source. Compare the builds at the desk first
  (`text-compare.py`, `kernel-pair.py`).
- A summary line of a desk read must be checked against the raw comparison file. I wrote "the changed instructions
  of the build without block 4 lie in the AMX branch" while the table row of the same build said 208 against 207
  instructions in the loop that runs. A prediction rested on the wrong line and failed.
- Before a report says what an earlier page version held, check that version (generator backup of that time, or a
  read of the live page). I had attributed a sentence of an unpublished draft to a published version.
- Never run `print_check.py --keep` with `BISECT_OUT` of a stand-in page: it writes the PDF beside the real page.
  `post_second.sh`-style scripts that append to `engine-split.txt` run once only.

**Tools in the record folder.** `build-swdev.sh` with PATCHES and TREE (no commit in the tron repo),
`build-revert-chain.sh`, `revert-patches.py` (writes `patches/revert-1..5-*.patch`), `patches/gate-line.patch`,
`patches/second-tls-buffer.patch`, `block-map.py`, `frame-read.py` and `kernel-pair.py` (desk read), `places.py`
(predicted and measured places of every arm), `sp-other-samples.py`, `l2-prepare-arms.sh` (`ARMS=r CPU=191` writes
a copy to a chosen memory node), `start-queues.sh <copy number> <spec or "none"> <arms file> "<passes>" "<arms>"`
(on andoria-07 through `ssh jhan@andoria-07`), `watch-queue.sh`, `analyze.py` (two looks: 4 and 8 passes;
`--pairs`, `--two-sided`), `pairs-table.py`, `engine-split.py`, `load-summary.py`, `text-compare.py`,
`restore-hugepages.sh`. Local copies on andoria-07: `/var/tmp/jhan/pr5022-bisect-20261202/scripts-01..06`; never
edit a running copy.

**State at STATE_TIME: all runs done, machine restored.**

- 152 counted runs and 18 sampler runs, every queue "ok" with 0 repeated attempts; at most 0.07 % of all CPUs busy
  before a run; largest foreign process 14.2 % of one CPU (tailscaled); no other login.
- Page version `PAGE_VERSION`, published PUBLISH_TIME: 40 printed pages, part 1 on 2 pages.
- andoria-07 after the work (2026-12-03 07:23 UTC): huge page files of bcraig back at 4 GiB each, ours removed, no
  process of ours, EDAC counters 0. Left there: `/var/tmp/jhan` (6.1 GiB with the earlier work: `l2-arm-*` trees
  incl. `l2-arm-r`, `l2-arm-s`, `pr5022-bisect-20261202/scripts-01..06`). Deleting them needs jhan's word.
- Final answer given to jhan in the chat on 2026-12-03. Waits for jhan: the check of block 4 with several copies
  (about 1 hour), block 2 taken out as a whole, the probe build with `s_pages` at the bytes 3,840 to 4,095, a test
  of the cause of the copy differences, and the word to delete the folders on andoria-07.

Related: [[tron-attention-stack-position-effect]], [[andoria-test-machines-facts]], [[builds-need-no-go]],
[[say-build-not-file]], [[html-print-check-recipe]], [[investigation-report-content-rules]].
