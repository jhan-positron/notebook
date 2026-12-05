---
name: kprefetch-pr-work
description: "K-row prefetch PR for the AMD slowdown of Muse Glimmer (work of 2026-12-04/05) - draft PR 5741, folders, builds, rule, measured results on andoria-b1a3 for both models and on delphi-3b35 (Intel check: no loss in 4 of 4 cases, llama-3.1-8b +13.86 % with AMX off, token identity), what did not run, what waits for jhan"
metadata:
  node_type: memory
  type: project
  originSessionId: 08f54660-2606-4062-b3f8-074fd324af51
  modified: 2026-12-05T04:59:01.523Z
---

jhan's prompt of 2026-12-04: sort the reports of all sessions on the AMD slowdown of Muse Glimmer, decide whether the prefetch request in the C++ code is still the best fix, and prepare the PR. His choices that day: engine stop on andoria-b1a3 allowed for this task, and "Open a new draft PR" (label `Skip benchmarks`; no `Run CI`, no legacy CI run, not ready for review without his word; PR 5666 stays as it is).

**State on 2026-12-05 04:31 UTC**
- Draft PR 5741 is open: https://github.com/positron-ai/tron/pull/5741, branch `jhan-attn-k-row-prefetch`, code commit `dc44a3823f` (18 added lines in `h/tron/models/self_attention.hpp`) plus the changelog commit `9fb74fda1d` (`changelog.d/5741.fixed.md`), base tron main `cef015a563`, label `Skip benchmarks`.
- Its description was updated at 04:30:00 UTC with the Intel check (token identity table, Intel table, unit tests on the Intel host). It has 1,998 words by the command of the PR-description skill (limit: under 2,000), so every new sentence needs a cut elsewhere. Copy of the posted text: `exec/kprefetch-pr-20261204/pr-body.posted-intel.md`.
- PR 5741 at 04:30 UTC: draft, Lint and 5 small checks pass, 12 build, test and benchmark jobs skipped (no `Run CI`), 0 reviews, 0 comments, no review request, no automated review more than 2 hours after the push (as on draft PR 5666).
- Result page: https://claude.ai/artifact/GF7ExAMaUtNNjZH9uV6aDy (slug 7b7156aa-fb13-4efd-8c5a-428b18cc739c, fourth version 1796445061-c69f of 04:31 UTC). The read time of the PR state is the constant `CI_READ` in `content_item2.py`.
- Run window on andoria-b1a3: 2026-12-04 22:02 to 2026-12-05 01:44 UTC, left clean (SWEEP-CLEAN, state file `exec/results/kprefetch-pr-20261204/andoria-b1a3-state-20261205-0144.txt`). The nightly engines were stopped and not started again.
- Intel check on delphi-3b35: done 2026-12-05 03:04 to 04:26 UTC, after the main session (muse-glimmer-d3) released the slot at 03:02:25 UTC. My TAKEN line is of 03:04:05 UTC and my RELEASED line of 04:26:11 UTC in `exec/results/intel-amd-followup-20261203/delphi-3b35/icap-slot.txt`. Left there: `/var/tmp/jhan/kprefetch-pr-20261204` (script copy rt-01), `/var/tmp/jhan/swd-kprfix-u` and `-k` (staged builds), empty lock files. No huge page file of ours is left.
- NOT run: the check of the exploring form with the V data at both places (run list kept as `andoria-b1a3/kq5-vform-not-run.spec`), the second look of the decode-rate comparisons 2 and 5 of Muse Glimmer, counted runs of llama-3.1-8b on the AMD machine.
- andoria-07: jhan wrote "andoria-07 is available to us" on 2026-12-05 about 04:36 UTC (after the report on the main prompt). I read it as the go for the three tests that did not run (my reading). Session started 04:57:46 UTC: plan and rule in the README section "Session on andoria-07" (written before the first run), run folder `exec/kprefetch-pr-20261204/a07` (copies of the block-search scripts plus `q-driver.sh`, `start-a07.sh`, `make-specs-a07.py`, `readout-a07.py`, `positions-a07.py`, `rounds-a07.py`, `load-summary-a07.py`), results `exec/results/kprefetch-pr-20261204/andoria-07`, local copy on the machine `/var/tmp/jhan/kprefetch-pr-20261204/scripts-01`. The driver starts queue a<N> when `a07/specs/a<N>.spec` appears (written by `make-specs-a07.py`), so no ssh is needed between queues. A file `STOP` in `a07/specs` ends the driver and a running queue before its next run. Driver stop time 2026-12-05 20:00 UTC. Queues: a0 positions of cell G, a1 counted G, a2 pilot G, a3 positions of cell LS, a4 counted LS, a5 pilot LS, a6 to a9 second looks. Cell LS = llama-3.1-8b with one engine per CPU socket (2 engines, 16 users), because the nightly cell L is limited by the memory of andoria-07. Arms b, c = base build, f, g = fix build, s, d = V form (build s). AFTER THE LAST QUEUE: run `a07/restore-hugepages.sh` with `SETTINGS=<local copy>/settings-andoria-07.sh` (four huge page files of bcraig, 4 GiB each before the session, record `andoria-07/hugepages-before.txt`), check that no process of ours is left, then update the PR description, the page and this note.

**Where things are**
- Record: `exec/kprefetch-pr-20261204/README.md` (State table, rows by time). Results: `exec/results/kprefetch-pr-20261204/` (read-outs in `andoria-b1a3/`, final one `readout-final.txt`, build records in `build/`, Intel check in `delphi-3b35/`). Run records of the AMD machine: `exec/results/amd-mech-20261130/andoria-b1a3/l2/`.
- PR work tree: `~/workspace/ai-runs/kprefetch-pr-20261204/tron` (a git worktree of `~/workspace/tron`).
- PR description: `exec/kprefetch-pr-20261204/pr-body.template.md` plus `intel-texts.py` (writes `pr-identity.md`, `pr-intel-fresh.md` and `delphi-3b35/intel-fresh.json` from the two read-outs) plus `fill-pr-body.py <readout.json> --identity-done pr-identity.md --intel-fresh pr-intel-fresh.md` writes `pr-body.md`.
- Result page sources: `muse-glimmer/amd-overview-20261204/` (`build_page.py`, `content.py`, `content_item2.py` with `STATE`, `update_fronts.py`, `update_followup_front.py`, `data/`). The fact file `data/fronts.json` holds 127 results in 10 work fronts, 16 open questions, 11 missing things.
- Intel run tools: `exec/kprefetch-pr-20261204/start-rt-3b35.sh` (modes stage, start, look, unit, cleanup; one ssh per call), queue `i3b35rt/queue-3b35-s7.sh`, read-out `exec/amd-fix-20261128/rt-pairs.py <results>/delphi-3b35 1-4 --amx on|off --pair u:k --json FILE`, unit tests `unit-tests-3b35.sh` (CPUs 96-103, about 15 s).

**Builds** (tron main cef015a563 plus one patch, 2 models, built on sw-dev-01; first 16 characters of the rinzler sha256): u base `0aca27054d4bfd2f`, k tested fix `0e600ef2f67d1b3f`, n final PR text `e097a2b5d9af6088` (sections `.text`, `.rodata`, `.data` equal to k), s exploring form with the V data `1fbb5ad7c98d0b3b`, q 4 rows ahead, t 16 rows ahead, p rows 1 to 7 at the start of a visit. runtron of the Intel check: u `5f5e2fb31bfdaaf2`, k `8851b89aa71d258e`.

**Rule of the test** (fixed before the first run): block passes with every kind of run once in random order, paired differences, 97.5 % interval (mean ± 2.09 × sd for 4 block passes, ± 1.00 × sd for 8), limit half of the nightly loss (2.6 us and 0.85 % for Muse Glimmer, 5.3 us for llama-3.1-8b), verdicts differs / same / open, an open comparison gets 4 more block passes once. Intel check: decode rate in percent, limits -0.85 % (Muse Glimmer) and -0.55 % (llama-3.1-8b), "no loss of the nightly size" when the whole interval lies above the limit.

**Measured on andoria-b1a3, Muse Glimmer 30B, 8 users, prompt 1024** (slow place byte 512 = setting 3,968, fast place byte 2,304 = setting 2,176)
- Base build, slow against fast place: +5.12 us per layer and -1.92 % of decode rate, both "differs".
- Slow place, fix build against base build: -4.01 us and +1.60 %, both "differs". This comparison uses both copies of each build (the design). The first copies alone give +1.50 % (78.138 to 79.309 tokens/s per user). Say "2 copies each" wherever the +1.60 % stands beside those two means.
- Fast place, fix build against base build: +0.04 us and -0.08 %, both "same".
- Fix build, slow against fast place: +1.35 us (+0.79 to +1.91, 8 block passes) "same", and the interval does not contain zero. Decode rate -0.36 % "open"; its second look did not run.
- So the request removes about three quarters of the place cost in layer time and about four fifths in decode rate.

**Measured on andoria-b1a3, llama-3.1-8b, 32 users, prompt 4096, layer time only** (slow place byte 1,280 = setting 3,392; fast place byte 3,072 = setting 1,600; derived place of the nightly package byte 704 = setting 3,968)
- Base build: slow against fast place +50.26 us (5.3 %), nightly place against fast place +16.53 us, both "differs".
- Fix build against base build: slow place -32.32 us "differs" (about two thirds of the place cost), nightly place -5.89 us (-8.02 to -3.75) "open", fast place +4.56 us (+3.35 to +5.78, 8 block passes) "open" final, interval without zero: the request COSTS about 0.5 % of layer time at a fast place in this kernel.
- Fix build, slow against fast place: +13.12 us "differs". So the condition "comparison 2 same" of the confirmed-fix rule is NOT met for llama-3.1-8b: the request is no full remedy there.
- Pilot-run decode rates, for information only: fast place -0.43 %, nightly place +0.62 %, slow place +3.2 %.
- Hypothesis for the cost (not shown): 4 added instructions per K row are a larger share of the 4-head loop. Test: instruction count per layer.

**Measured on delphi-3b35 (Intel Xeon 6962P), 2026-12-05, runtron on our 4 cards, fix build k against base build u, 4 passes per case, decode rate in tokens/s per user**
- Muse Glimmer 30B (8 users, prompt 1024), AMX on: +0.17 % (-0.39 to +0.73), base 58.270, fix 58.368. AMX off: +0.64 % (-0.00 to +1.29), base 51.770, fix 52.102.
- llama-3.1-8b (CPU attention `USE_HW_ATTN=0`, 32 users in one process, prompt 4096), AMX on: +0.43 % (+0.12 to +0.73), base 16.076, fix 16.144. AMX off (`TRON_AMX_DISABLE=1`): **+13.86 % (+13.60 to +14.12)**, base 13.618, fix 15.505.
- All 4 cases: "no loss of the nightly size". Token identity (1 user, temperature 0, prompt 1024, 256 tokens): identical in all 4 cases, fix against base and repeat of base.
- The base level of the llama AMX-off case equals the record of 2026-11-27 (`exec/pr5022-amxoff-ab-20261126/README.md`: 13.53 to 13.63 for four builds). So the gain is no slow base run.
- The cause of the +13.86 % is NOT measured. Hypothesis: without the request many K-row reads miss the cache of the Intel CPU in this case. Test: cache-miss counters of the K-row reads, base against fix (perf; `kernel.perf_event_paranoid` stood at 1 on 2026-12-05 03:02 UTC by the slot file, set by jhan, he decides when it goes back). Not tested: the place of the score array in this case, other cells. No matched pair with the AMD machine (there: 4 engines with 8 users each).
- Load: our CPUs 0.0 to 0.1 % busy before each of the 44 runs, socket 0 42.4 to 42.6 % busy (three rinzler processes of the account disagg), our cards closed.
- Unit tests of the PR head on the Intel CPU (the test programs of the build machine, same sha256): t_llama_unit 265,808 assertions in 83 test cases with the default environment and with `TRON_AMX_DISABLE=1`, t_amx_numerics 21,521 assertions in 5 test cases (none skipped), t_amx_dispatch_dtype 30,747 assertions in 1 test case.

**Exploring (no rule):** distances 4, 8, 16 rows are not told apart. The form that also asks for the V data of the page left +0.13 us of the place cost in the first look, against +1.55 us for the form of the PR (best of four, likely too good).

**Waits for jhan:** label `Run CI`, legacy CI run, ready for review; whether PR 5666 stays open; whether the request stays in the llama-3.1-8b kernel (three ways named in the page and the report: both kernels (tested, my recommendation), Muse Glimmer kernel only, a cheaper request for the 4-head kernel); a run window on an AMD machine for the follow-up tests; whether the llama gain on the Intel CPU with AMX off gets a follow-up with counters.

**How to apply:** read the State table of the README for anything newer. The question "why only the AMD CPU" stays answered in part, and a proved difference between the two systems is not covered.

Related: [[andoria-b1a3-access-facts]], [[amd-mech-investigation]], [[intel-amd-difference-plan]], [[amd-fix-execution]], [[tron-attention-stack-position-effect]], [[exploring-followup-selection-effect]], [[tron-constant-spelling-conflict]], [[tron-pr-push-triggers-bot-review]], [[delphi-3b35-ab-runtron-recipe]].
