# Notes on the PR text for form 1 (build S)

Short version: `form1-kv16.md` is the body of tron draft PR 5666, which holds the change for Muse Glimmer 30B only. jhan gave the go for a draft PR on 2026-11-30. The file equals the live body as posted at 04:46 UTC on that day.

## What the text belongs to

- PR: https://github.com/positron-ai/tron/pull/5666, a draft, with the label `Skip benchmarks`.
- Title: "Attention kernel: give the dotter work arrays of kv_mul 16 a constant offset inside a memory page".
- tron branch `jhan-attn-work-array-placement-kv16`, base `d78690dbf6` (tron main at the time of the push).
- Head `79d3115d23`. It holds 3 commits: `3a2ab20de8` and `986cdca562` (the code, built and tested as build S), and `79d3115d23` (the changelog fragment only).
- Work tree: `~/workspace/ai-runs/amd-fix-20261128-build/swd-s`.
- The change touches 3 files: `h/tron/models/self_attention.hpp`, `t/t_llama_unit.cpp` and `changelog.d/5666.fixed.md` (190 lines added, 7 removed).
- The body has 1,993 words by the count of the PR-description skill. The limit is 2,000.

## Where the numbers come from

- AMD tables: `make-tables.py --fixed S,U,V --name S <look1.json> <look2.json>`. Its output is stored in `form1-kv16.tables.txt`.
- The body keeps 6 of the 10 rows of cell G (Muse Glimmer 30B, 8 users). The 4 other rows are in the stored output.
- Intel table: `exec/results/amd-fix-20261128/delphi-3b35/s7-S-look1.json`.
- Test counts: `exec/results/amd-fix-20261128/build/tests-claude-sw-dev-01-m-s.txt` and `tests-delphi-3b35-m-s.txt`.
- Every other number: the README of `exec/amd-fix-20261128/`, table "State".
- Checked again before posting: all 10 AMD table rows are in a fresh output of the table tool, and the Intel numbers equal the result file.

## State of the points that had to happen

1. jhan's go: given on 2026-11-30 for a draft PR. It does not name a CI run that is started by hand.
2. The branch keeps its 2 code commits. The first gives the placement to both model shapes, and the second removes the entry of kv_mul 4. The merge queue of tron main squashes a PR into one commit and lists the commit messages. One commit with one message would read more simply. jhan decides. A squash gives a new commit id, and the body names `986cdca562` as the tested commit.
3. All 3 commits were made with `--no-verify`, because the commit hook tool (lefthook) is missing on the agent machine. The checks of the hook were run by hand: whitespace (`git diff --check`), no `#include <cassert>`, and the Note that the code names exists. The format check ran for the 2 code commits (clang-format 19.1.7). The Lint job of the CI passes on the head.
4. Changelog fragment: done. `changelog.d/5666.fixed.md` holds "- runtime: Fix a Muse Glimmer 30B decode slowdown on AMD EPYC hosts. (#5666)". The wording is mine. jhan may want another one.
5. tron main had not moved at the push: 0 commits after `d78690dbf6`.
6. The legacy CMake workflow has not run: `gh workflow run cmake-single-platform.yml --ref jhan-attn-work-array-placement-kv16 -F skip_benchmarks=true`. It needs jhan's go.
7. The default CI skips its build and test jobs for a draft without the label `Run CI`. The agent guide of tron allows that label only on the user's word. 6 checks pass on the head, and 12 are skipped.
8. No review bot wrote within 27 minutes of the push. The earlier bot reviews were on a PR that was ready for review. Read the PR again before posting a reply.

## Changed against the draft of 2026-11-29

- "Open items", llama-3.1-8b: the draft said that a placement without a page-aligned kernel frame settles the item. The pilot runs of build I do not support that. The posted text names the requirement and no remedy: a placement for kv_mul 4 that removes the AMD loss without the Intel loss.
- "Verification", first paragraph: it names the tested commit and says that the head adds the changelog fragment only.
- "Words used here", builds M and S: build S comes from the commit of the code change.
- The last line is the attribution line of the tool.

## Left out of the body on purpose

- The nightly after the merge is the confirmation of the fix. The test builds hold 2 models, and the nightly package holds every model, so its thread-local storage has another size. The skill keeps an item out of the body when nobody must act on it before the merge.
- The extra arms at the glibc setting 3,968 and the pair of build F against build S.
- The sampled stack pointer runs. The sampled data addresses cover the same question.
- The words "check A1 to A12" of the plan. The body names what each comparison shows.
- The pilot runs of build I (the test build without a page-aligned frame). They are leads for a later change for llama-3.1-8b, and they are no part of this PR.

## If jhan chooses the other form later

- Form 2 (build F, both model shapes) has no text. `make-tables.py --fixed F,J,K --name F` prints its AMD tables from `analysis-s5-look1.json` and `analysis-s5-look2.json`.
- Its body must state the Intel result for llama-3.1-8b with AMX on: -0.59 % (97.5 % interval -0.97 % to -0.21 %, 8 passes), verdict "open".

## Superseded on 2026-11-30

The live body of PR 5666 was replaced at 18:02 UTC for the head `31d665ab90` of review round 1. The current text and its generator are `exec/pr5666-review-20261130/pr-text/body-r1.md` and `make_body.py`. `form1-kv16.md` stays as the text of the first head and as the input of that generator.
