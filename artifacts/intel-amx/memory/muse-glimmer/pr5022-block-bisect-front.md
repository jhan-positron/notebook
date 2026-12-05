---
name: pr5022-block-bisect-front
description: "jhan's third front for the AMD slowdown of Muse Glimmer: block search of PR 5022 on andoria-07, done 2026-12-03 in both directions (changes added to the commit before the PR, blocks taken out of the PR). Whole loss = gate line + second thread-local buffer; blocks 3, 4, 5 taken out leave the loss; copies of one build differ by up to 0.9 %; jhan's three questions on the page answered 2026-12-04 (gate functions leave no code, build j equals build S, meaning of second P); record, page link, tools, traps, what waits for jhan"
metadata:
  node_type: memory
  type: project
  originSessionId: 4c2eda6b-c7b5-4bda-ba96-ff5ca7fd1ac2
  modified: 2026-12-04T19:23:05Z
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
- Check of the compiled builds (2026-12-03/04): evidence `intel-AMX/exec/results/pr5022-bisect-20261202/asm-check-20261203`
  (`summary.json`, `summary.md`, `workflow-result.json`, sub-folders per check, `page-before` = page, generator and
  README as they were before that work). Tool `exec/pr5022-bisect-20261202/asm-check.py` measures the facts again in
  12 builds in about 30 s and stops when a number differs. `gen_page.py` now reads that folder and stops without it.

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

**jhan's three questions on the page (2026-12-03), answered and built into the record and the page 2026-12-04.**

- Gate line. `group_heads_ok`, `shape_ok` and `eligible` are `constexpr` functions used only where C++ needs a
  compile-time value. No build holds a symbol, a call or an instruction of them (0 symbols in 12 builds). So "kept
  as a function or inlined" is neither. New build j (commit before the PR + block 1 in the code form of the PR,
  `patches/gate-line-pr-form.patch`, `swdbuild.j-1a7e0b63`) equals build S (1-line test form) byte for byte
  (155,342,768 bytes, sha256 `891c56b0df0fb469`). Build j never ran, and every result of S holds for it.
- What the gate line changes: the condition is true for Muse Glimmer, so the compiler adds the AMX page code and a
  run-time check in front of it to the attention function: 1,771 to 2,328 instructions (2,316 in the PR build), 0 to
  6 calls of AMX functions, frame 9,408 to 13,824 bytes. The AMX page code never runs on the AMD CPU. The run-time
  check runs on every CPU (per call: `available()`, a 128-byte zero fill, 1 byte store, 1 byte compare; per query
  token and page: 1 byte compare, 1 pointer test), and the loop per key token has 208 against 204 instructions.
  CORRECTED record sentence: "Neither change acts through instructions that run" was too strong for the gate line.
  The runs give an upper limit for that cost (gate line alone -0.20 %, interval -0.46 to +0.05), not zero. The
  conclusion rests on the fixed-place runs and did not change.
- `amx_attn_transpose.hpp` is block 3 (all 67 code lines). Build h takes it out (header stays on disk, not compiled
  in: 0 debug line rows against 147). Its code lives only in the QK kernel, which never runs on the AMD CPU. Build h
  is not a copy of the PR build (sw-dev-01 against delphi-3b35, 16-head QK kernel 216 bytes larger, 29,178 functions
  shifted by 16 bytes modulo 64), so the pair D to h is weaker support than two copies. Block 3 was not added to
  the commit before the PR: as the PR wrote it, it does not compile there (checked with g++ 11.4 only).
- "Second P" was my page note for the second copy of the thread-local buffer `P` (2,048 bytes), the copy of the
  16-head compiled function of `weights_times_v_128x4`. `P` is declared once (line 198, unchanged by the PR). The
  lines 251 to 254 of `amx_attn.cpp` are explicit instantiations: they declare no new function, each makes the
  compiler emit the function for one head count, and each compiled function has its own `P`. The statement for 16
  heads creates the second `P` without any caller (build g). Thread-local block 14,449 to 16,497 bytes.
- Left behind, in the README section "The state left behind", waits for jhan: tree `swd-s` on sw-dev-01 holds the
  source of build j (not of build U any more); one unreferenced blob `300eff4041` in the tron repository object
  store; the comment of `gate-line-pr-form.patch` lacks the warning "for the AMD CPU only".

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
- My reading of jhan's three questions of 2026-12-03 (not a rule that jhan stated): a note beside a code line must
  say what that line does, and must not name an effect that the line does not show ("second P" stood at a line
  without `P`). Write "evaluated by the compiler, no call in the build" for `constexpr` helpers, never "calls". When
  a test patch has another code form than the PR, say that both forms are the same condition and prove it with a
  byte compare of the two builds. Before a report says "this code never runs", read the compiled function for
  code in front of it that does run.
- Part 1 of the page has no reserve since 2026-12-04: 45 px free on page 1 (the least) and 47 px on page 2. The
  caption of Figure 2 has 6 full lines. One more printed line in part 1 breaks the page rule, so a new text there
  needs another text taken out.
- Never run `print_check.py --keep` with `BISECT_OUT` of a stand-in page: it writes the PDF beside the real page.
  `engine-split.py` output is appended to `engine-split.txt`, so a read-out script runs once only on the real folder.
- A copy of the page version of 04:19 UTC (`1796271548-ef72`) lies in
  `exec/results/pr5022-bisect-20261202/page/`. A sub-agent can rebuild a live page from `read_artifact` parts; check
  the sha256 against `list_files`.

**Tools in the record folder.** `build-swdev.sh` with PATCHES and TREE (no commit in the tron repo),
`build-revert-chain.sh`, `revert-patches.py` (writes `patches/revert-1..5-*.patch`), `patches/gate-line.patch`,
`patches/second-tls-buffer.patch`, `block-map.py`, `frame-read.py` and `kernel-pair.py` (desk read), `places.py`
(predicted and measured places of every arm), `sp-other-samples.py`, `l2-prepare-arms.sh` (`ARMS=r CPU=191` writes
a copy to a chosen memory node), `start-queues.sh <copy number> <spec or "none"> <arms file> "<passes>" "<arms>"`
(on andoria-07 through `ssh jhan@andoria-07`), `watch-queue.sh`, `analyze.py` (two looks: 4 and 8 passes;
`--pairs`, `--two-sided`), `pairs-table.py`, `engine-split.py`, `load-summary.py`, `text-compare.py`,
`restore-hugepages.sh`. Local copies on andoria-07: `/var/tmp/jhan/pr5022-bisect-20261202/scripts-01..06`; never
edit a running copy.

**State at 2026-12-04 02:40 UTC: all runs done, machine restored, three questions answered.**

- 152 counted runs and 18 sampler runs, every queue "ok" with 0 repeated attempts; at most 0.07 % of all CPUs busy
  before a run; largest foreign process 14.2 % of one CPU (tailscaled); no other login.
- Page version `1796351814-a14c`, published 2026-12-04 02:36:54 UTC: 46 printed pages, part 1 on 2 pages, sha256
  `cc50f0857786f696` (first 16 digits). It holds the answers to the three questions (part 1: notes and caption of
  Figure 2, word list; part 2: section I, and corrections in C, G, K, M). The version before: `1796284126-3a05`
  (2026-12-03 07:48 UTC, 40 printed pages).
- andoria-07 after the work (2026-12-03 07:23 UTC): huge page files of bcraig back at 4 GiB each, ours removed, no
  process of ours, EDAC counters 0. Left there: `/var/tmp/jhan` (6.1 GiB with the earlier work: `l2-arm-*` trees
  incl. `l2-arm-r`, `l2-arm-s`, `pr5022-bisect-20261202/scripts-01..06`). Deleting them needs jhan's word.
- Final answer given to jhan in the chat on 2026-12-03, the answers to the three questions on 2026-12-04. Waits
  for jhan: the check of block 4 with several copies
  (about 1 hour), block 2 taken out as a whole, the probe build with `s_pages` at the bytes 3,840 to 4,095, a test
  of the cause of the copy differences, and the word to delete the folders on andoria-07.

**Test of jhan of 2026-12-04: `return false` in the gate function `shape_ok` (runs done 17:00 UTC).** jhan's text
(06:41 UTC): the PR with `return false;` in place of the gate line, "to confirm my understanding" (no AMX code and
no AMX data of Muse Glimmer in the build, "E.g. the 2nd P", so no regression on AMD; one build for both CPUs, cpuid
at run time). Record: README section "Test of jhan of 2026-12-04" (predictions and reading rule fixed before the
runs); evidence `exec/results/pr5022-bisect-20261202/gate-off-20261204`.

- Builds (sw-dev-01): o = PR + `patches/gate-return-false.patch` (`swdbuild.o-67a380d9`, sha256 `e977044844b727c0`),
  l (lower-case L) = o + `patches/no-16-head-instantiations.patch` (`swdbuild.l-67a380d9`, `5aa7eda895568e5c`; MY
  EXTRA, say so). Arm p = second copy of build o. Arms file `arms/gate-off.arms`, spec `specs/sp-gateoff.spec`.
- Desk read (no run, verified by a second agent): `return false` takes the AMX page code out of the attention
  kernels of BOTH models (Muse Glimmer kernel equals that of build g in all 1,771 instructions; llama loses its AMX
  branch too, so never run a llama cell with these builds). The second `P` and all six AMX kernel functions STAY
  (0 references): the explicit instantiations in `amx_attn.cpp` lines 245 to 254 do not depend on `shape_ok`, and the
  link step drops nothing. FACT worth keeping: tron builds have no `--gc-sections` and no LTO at present, because
  the CMake macros `gc_sections()` and `lto()` loop over ARGN inside a macro and run 0 times (comment at
  `src/CMakeLists.txt` lines 170 to 172, positron-ai/tron#4944). So unreferenced functions and thread-local
  objects stay in every build.
- Runs (andoria-07, passes 601 to 604, arms C D g o p l, 24 runs, 0 repeats; sampler passes 9601, 9602): stack
  places as predicted (o at the place of g: `s_pages` byte 4,032; l at the place of C: byte 1,984). C to o -1.40 %
  (-1.64 to -1.17) "loss", C to p -1.07 % (-1.28 to -0.87) "loss", C to l -0.22 % (-0.52 to +0.08) "stable",
  C to D -2.81 %, C to g -1.19 % "open" (arm g ran at TWO LEVELS: its run of pass 601, 78.211 tokens per second,
  has the level of its 4 runs of 2026-12-03, and the runs 602 to 604 lie 0.64 % higher; cause not known; my first
  text wrongly called run 601 "the low run"), o to p +0.33 % (two copies of one build, same sign in all 4 passes).
  The word "loss" of C to p rests on 0.022 percentage points (upper end -0.872 % against the limit -0.85 %); the
  firm statement is "shows a loss, whole interval below 0". Build l differs from build o in FIVE things at once
  (16-head kernel functions, second `P`, stack place, offsets of 58 thread-local variables, start address modulo
  64 of 30,354 function symbols), and it ran as one copy. 11 of 14 pair predictions held (p to l, D to g,
  D to p missed by 0.04 to 0.18 points). By the fixed rule: jhan's expectation of no loss does not hold for
  `return false` alone; it holds within the limit for build l. No passes 605 to 608 (no rule pair "open").
- Machine sharing: jhan's other session (Intel against AMD follow-up) had used andoria-07 until 06:02 UTC. jhan
  (16:01 UTC): "please monitor the other session, after it is done, you can start". Practice that worked: read its
  record and files, look at the machine, start, and run `gate-off-20261204/design-review/collision-check.py
  <results folder> <passes>` after the queue (it compares the run windows with the other work and the forced
  switches of the worker threads with reference passes).
- Left behind: `/var/tmp/jhan/l2-arm-o`, `l2-arm-p`, `l2-arm-l` and `scripts-07` on andoria-07; work trees `swd-r1`
  and `swd-r2` on sw-dev-01 with the patches applied. Huge page files restored at 17:01:20 UTC.
- Verification and page (2026-12-04 17:05 to 19:22 UTC): workflow of 11 agents (2.2 hours): the 14 pairs
  computed again from the run records with 0 differences, integrity of the 24 runs confirmed, page built and
  reviewed in two fix rounds. Page published 19:22:28 UTC, version `1796412148-a37d` (55 printed pages, new
  sub-section at the end of section G, anchor `sec-g-gate`). README copies: `gate-off-20261204/README-at-launch.md`
  and `README-before-last-corrections.md`. Not run and open for jhan: passes 605 to 608, a second copy of build l,
  the builds o and l with glibc setting 2,496 (the run that would separate the stack place from the build).
- My lessons of this test: (0) a workflow fix step with a narrow edit limit left two "should fix" findings open
  in both rounds, and the final check said "not ready"; give the fixer the right to edit every place that a
  reviewer may name (with the fixed prediction texts as the only exception), or plan to apply the rest myself.
  Before a text calls one run "low", compare it with the earlier runs of the same copy. (1) three times I wrote a clock time that lay minutes in the future (README headings, a
  note, a status line): take every time stamp from `date -u` in the same command, or let the script that writes the
  text read the clock. (2) The hygiene command ends with `tail -n 70`, which cut its first lines once the list of
  arm folders grew: save the whole output to a file and show the tail. (3) The queue watcher prints the decode perf
  per arm after each pass, so "I read no pair before the end" must say that these lines were seen.

Related: [[tron-attention-stack-position-effect]], [[andoria-test-machines-facts]], [[builds-need-no-go]],
[[say-build-not-file]], [[html-print-check-recipe]], [[investigation-report-content-rules]].
