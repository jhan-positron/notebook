# pr5666-review-20261130: answer to review round 1 of tron PR 5666

## Short version

jhan asked on 2026-11-30 to respond to the review comments on tron draft PR 5666 (tron is the inference program
under test). Both review findings are fixed in one commit, `31d665ab90`, which is pushed. The replies are posted,
the PR description is updated, and the plan for the open question (why the place of the array changes the speed)
is in `muse-glimmer/status/PR5666-root-cause.md`.

## Words used here

- **PR 5666**: https://github.com/positron-ai/tron/pull/5666, a draft. It gives the two work arrays of the Muse
  Glimmer attention kernel a constant offset inside a memory page.
- **Attention kernel**: the compiled function `apply_page_tok` of one model shape
  (`h/tron/models/self_attention.hpp`). **Dotter loop**: its loop that computes the dot products on the CPU.
- **`s_pages`, `dot_q`**: the two work arrays of the dotter loop (scores, and copies of the query vectors).
- **`page_placed`**: the wrapper of the PR that gives a local a constant offset inside a memory page.
- **kv_mul**: the number of query heads per key head (16 for Muse Glimmer 30B, 4 for llama-3.1-8b).
- **Build S**: rinzler (the production server) and runtron (the command-line tool) built from commit `986cdca562`,
  the commit that all performance results of the PR come from. **Build R**: the same from the head of this round.
- **Mutant**: a copy of the source with one planted defect. A test is good when it fails on the mutant.
- **Build host**: the container `claude-dev` on sw-dev-01 (an AMD CPU, no AMX). **Intel machine**: delphi-3b35
  (Intel Xeon 6962P). AMX is the matrix instruction set of Intel CPUs.

## What the review asked, and what was done

| Review item (2026-11-30 05:45 UTC, review 6107404557) | Answer |
|---|---|
| Coverage, comment 4735401998: the test declares its own `page_placed` object and never enters the kernel. | The dotter loop reports the addresses of both arrays to `attn_work_array_probe`, under the macro `TRON_ATTN_WORK_ARRAY_PROBE`. Only the test target `t_amx_dispatch_dtype` sets the macro. A new case there runs the production kernel of Muse Glimmer's shape at 4 stack depths and checks both offsets. The old case in `t/t_llama_unit.cpp` is removed. |
| Design, comment 4735402010: the offset is keyed on kv_mul only. | The table is `MEASURED_BF16_WORK_ARRAY_OFFSETS`. An entry names kv_mul and the head size, and `work_array_offset` takes the element type of the queries. Only the kernel with bf16 queries, head size 128 and kv_mul 16 is placed. |
| Review body: complete the build and test runs before the merge. | Unit tests ran by hand at the head on the build host and on the Intel machine. The CI build and test jobs and the CMake workflow have not run. They need jhan's word. The description lists them under "Open items". |
| Conversation comment 7269929520: why does the place of the data change the speed? | Not known. Answer posted with what is measured and one lead. The plan is `muse-glimmer/status/PR5666-root-cause.md`. No machine run was started. |

## Results at the head `31d665ab90`

| Check | Result | Record |
|---|---|---|
| Build R on the build host (clang 19.1.7, preset native, `TRON_AMX_DISPATCH=ON`, two models) | ok in 306 s, 0 changed source lines in the tree | `results/amd-fix-20261128/build/build-r.txt` |
| Kernels of build R against build S | Muse Glimmer: 2,314 of 2,314 instructions equal. llama-3.1-8b: 2,258 of 2,258 equal. Same code address, frame size and frame alignment. The thread-local storage has 16,497 bytes in both. | `results/amd-fix-20261128/build/kernel-pair-S-R.txt` |
| Unit tests, build host | `t_amx_numerics` 6,671 assertions (3 cases pass, 2 skip: no AMX). `t_amx_dispatch_dtype` 47,477 assertions in 2 cases. `t_llama_unit` 265,725 assertions in 82 cases (the 3 FUSE cases do not run there). | `results/amd-fix-20261128/build/tests-claude-sw-dev-01-r.txt` |
| Unit tests, Intel machine, AMX on and AMX off | All pass. `t_amx_numerics` 21,521 assertions in 5 cases with AMX on. `t_amx_dispatch_dtype` 47,477 in 2 cases. `t_llama_unit` 265,801 in 85 cases. | `results/amd-fix-20261128/build/tests-delphi-3b35-r.txt` |
| Mutation check (8 runs) | The control passes. `s_pages` plain: 4 of 4 checks of `s_pages` fail (offset 3,520). `dot_q` plain: 4 of 4 checks of `dot_q` fail (offset 4,032). Both plain, no alignment, no unused bytes: all 8 fail. No table entry: does not compile. Macro not set: fails at the first check. | `results/pr5666-review-20261130/mutants-r.txt` |
| Probe macro on one test target | The test object defines 23 symbols of the kernel, the probe or the placement. No library and no shared object file of the test program defines one of them. | State table below, 17:59 |
| Wall time of `t_amx_dispatch_dtype` on the Intel machine, 11 runs each | Before: median 789 ms. After: median 824 ms (+35 ms, +4.4 %). The scheduler of the tests warns at 30 %. Load: our CPUs 0.0 % to 0.1 % busy, load average of the whole machine 61 to 65. | `results/pr5666-review-20261130/test-time-delphi-3b35.txt` |
| Format, whitespace, prohibited header | clang-format 19.1.7 clean, `git diff --check` clean, no `<cassert>`. The Lint job of the CI passes at the head. | State table below |

## State (times in UTC, 2026-11-30, taken from the logs)

| Time | Step | What |
|---|---|---|
| 17:31 | Source, first form | Commit `e3caccb607` in the new work tree `~/workspace/ai-runs/pr5666-review-20261130/tron` (local branch `jhan-attn-work-array-placement-kv16-r1`, on top of the PR head `79d3115d23`). Hook checks by hand, commit with `--no-verify` (lefthook is missing on the agent machine). |
| 17:32 to 17:50 | First pass | Build in tree `swd-r` (612 s), unit tests on both machines, kernel comparison and mutation check: all ok. The case ran 8 stack depths. Records: `results/pr5666-review-20261130/first-pass-e3caccb6/`. |
| 17:52 | Source, final form | Commit `31d665ab90` (an amend). Against the first form: named constants for the two bools of the call, no bare `1`, 4 stack depths, and one corrected comment at the probe declaration. Reason for 4 depths: each depth builds a model, and the run time of the test program counts for the scheduler. |
| 17:53 to 17:59 | Final pass | Chain `chain-r.sh` on the build host: build ok (17:58:07), unit tests ok (17:58:17), mutation check ok (17:59:59). Unit tests on the Intel machine ok (17:58:55). Kernel comparison ok. Symbol check for the probe macro ok. Test time measured (17:59:33). |
| 18:00:57 | Push | `79d3115d23..31d665ab90` to the PR branch (fast-forward). tron main had not moved (`d78690dbf6`). |
| 18:02 | CI at the head | Lint, Fresh Cabal plan, deb-smoke-tests and Nix Toolchain Contracts pass. 12 jobs are skipped (draft without the label `Run CI`). No bot review and no new comment before the replies. |
| 18:02:41 | Description | Updated from `pr-text/body-r1.md` (1,999 words by the count of the PR-description skill) and read back equal. The text before the update: `results/pr5666-review-20261130/pr-body-before.md`. |
| 18:03:11 | Replies | Review 6117674027 (kind "comment"): reply 4743343608 in the coverage thread, reply 4743344071 in the design thread, and the review body. Read back equal before the submit. |
| 18:03:22 | Answer to the comment | Conversation comment 7287267187, read back equal. |

## Not done, and why

- The label `Run CI` and the CMake workflow (`cmake-single-platform.yml`): the agent guide of tron allows them only
  on the user's word. jhan asked for the replies, not for these runs.
- No performance run at the head. The two kernels of build R equal those of build S instruction for instruction, so
  the results of build S hold.
- The row of `t_amx_dispatch_dtype` in `config/test-benchmarks.json` is unchanged. The measured change is +4.4 %.
- The long result page of the fix work (`results/amd-fix-20261128/report.html` and its artifact) still shows the PR
  at its first head. The two-page brief names no fact that this round changed.
- No step of the root-cause plan ran.

## Files

| File | Purpose |
|---|---|
| `make_mutant.py`, `mutants.sh` | The mutation check: 7 mutants of the header and the control, each compiled into the test program from the build tree, without a change of the tree |
| `chain-r.sh` | Build, unit tests and mutation check of one commit in tree `swd-r`, in one detached shell on the build host |
| `test-time.sh` | Wall time of the test program before and after, on our CPUs of the Intel machine, with the load |
| `pr-text/make_body.py`, `pr-text/body-r1.md` | The PR description of this head: every changed passage as one pair, and the result |
| `post/md/T1.md`, `T2.md`, `REVIEW.md`, `COMMENT.md` | The texts as posted |
| `post/post_review.py`, `post/post_comment.py` | The posting scripts (pending review, read back, submit). Done. Do not run `--post` again |

## Related

- The plan for the open question: `muse-glimmer/status/PR5666-root-cause.md`.
- The record of the fix work: `exec/amd-fix-20261128/README.md`. The desk work on the mechanism:
  `exec/amd-mech-20261130/README.md`.
