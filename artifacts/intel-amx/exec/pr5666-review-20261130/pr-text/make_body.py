#!/usr/bin/env python3
"""pr5666-review-20261130: write the body of tron PR 5666 for the head of review round 1.

Words: tron = the inference program under test. PR body = the description text of the pull request on GitHub.
Input: the body as posted on 2026-11-30 (exec/amd-fix-20261128/pr-text/form1-kv16.md, equal to the live body).
Output: body-r1.md beside this script. Every changed passage is one (old, new) pair below. The script stops when an
old passage is not found exactly once, so an edit of the live body by somebody else cannot be lost silently.
Usage: make_body.py <head commit, 10 characters> <assertions of t_amx_dispatch_dtype at the head>
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "amd-fix-20261128", "pr-text", "form1-kv16.md")


def main():
    head, dispatch = sys.argv[1], int(sys.argv[2])
    d = f"{dispatch:,}"
    text = open(SRC).read()
    pairs = [
        # Background
        ("Only the place of the data differs. The mechanism inside the CPU is not identified.\n"
         "- The placement covers kv_mul 16 only [Open items].\n",
         "Only the place of the data differs. The mechanism inside the CPU is not identified [Open items].\n"
         "- The placement covers one kernel: bf16 queries, head size 128 and kv_mul 16. That is the kernel of Muse "
         "Glimmer 30B [Open items].\n"),
        # Words used here
        ("| kv_mul | The number of query heads per key-value head: 16 for Muse Glimmer 30B, 4 for llama-3.1-8b. |\n"
         "| build M, build S | rinzler (the production server) and runtron (the command-line tool) built from the "
         "base commit and from the commit of the code change [Verification]. |\n",
         "| kv_mul | The number of query heads per key-value head: 16 for Muse Glimmer 30B, 4 for llama-3.1-8b. |\n"
         "| head size | The number of elements of one query vector or key vector: 128 for both models. |\n"
         "| bf16 | A 16-bit floating-point number format. Both models store queries and keys in it. |\n"
         "| build M, build S | rinzler (the production server) and runtron (the command-line tool) built from the "
         "base commit and from commit `986cdca562` [Verification]. |\n"),
        # How to review, question 1 (now also holds the AMX path)
        ("**Does the wrapper give the arrays their offset without added work on the per-page path?**\n",
         "**Does the placement add work on the per-page path, in the dotter loop or on the AMX path?**\n"),
        ("- The compiler aligns the frame of the kernel to a memory page and reaches both arrays with a constant "
         "from the stack pointer.\n"
         "- Verification: the listing comparison of the kernel in builds M and S, and the sampled data addresses of "
         "the two arrays under load [Builds and tests].\n",
         "- The compiler aligns the frame of the kernel to a memory page and reaches both arrays with a constant "
         "from the stack pointer.\n"
         "- Read `apply_dense_amx_page` and its call in `apply_page_tok`: the AMX branch is inlined into the kernel, "
         "so its buffers lie in the frame that is now aligned to a memory page.\n"
         "- Verification: the listing comparison of the kernel in builds M and S, the sampled data addresses of the "
         "two arrays under load [Builds and tests], and build M against build S on the Intel CPU with AMX on "
         "[Performance].\n"),
        # question 2
        ("**Which shapes get the placement, and is every other shape unchanged?**\n"
         "- Read `MEASURED_WORK_ARRAY_OFFSETS` and `work_array_offset`: one entry, for kv_mul 16. Every other kv_mul "
         "gets offset 0.\n",
         "**Which kernels get the placement, and is every other kernel unchanged?**\n"
         "- Read `MEASURED_BF16_WORK_ARRAY_OFFSETS` and `work_array_offset`: one entry, for kv_mul 16 and head size "
         "128. For every element type but bf16 the function returns 0. So every other kernel gets offset 0.\n"),
        ("- A kernel of a shape without an entry compiles to the instructions of the base.\n",
         "- A kernel without an entry compiles to the instructions of the base.\n"),
        # question 3 (was the AMX path, now the test)
        ("**Does the page-aligned frame cost anything on the AMX path, which shares the function?**\n"
         "- Read `apply_dense_amx_page` and its call in `apply_page_tok`: the AMX branch is inlined into the kernel, "
         "so its buffers lie in the frame that is now aligned to a memory page.\n"
         "- Verification: build M against build S on the Intel CPU with AMX on [Performance].\n",
         "**Does a test fail when the kernel loses the placement, and does the probe stay out of every other "
         "build?**\n"
         "- Read `attn_work_array_probe` in `h/tron/models/self_attention.hpp` and its call in `apply_page_tok`: "
         "both sit under the macro `TRON_ATTN_WORK_ARRAY_PROBE`.\n"
         "- Read the registration of `t_amx_dispatch_dtype` in `t/CMakeLists.txt`: no other place sets the macro.\n"
         "- Read the last case of `t/t_amx_dispatch_dtype.cpp`: it runs the production kernel of Muse Glimmer's "
         "shape at 4 stack depths, and it checks the offset of both arrays each time.\n"
         "- Verification: the mutation check, and the kernels of the head against build S [Builds and tests].\n"),
        # Verification, opening paragraph
        ("All results are of 2026-11-29. Base `d78690dbf6` gives build M, and commit `986cdca562` gives build S. "
         "The head `79d3115d23` adds only the changelog fragment to that commit. Both builds use clang 19.1.7,",
         "The performance results and the token results are of 2026-11-29. Base `d78690dbf6` gives build M, and "
         "commit `986cdca562` gives build S. The head `%s` changes the key of the placement and the test after "
         "that commit. In a build of the head, both kernels equal those of build S instruction for instruction "
         "[Builds and tests]. So the results of build S hold for the head. The tests and the mutation check ran at "
         "the head on 2026-11-30. All builds use clang 19.1.7," % head),
        # Builds and tests table
        ("| Configuration | `t_llama_unit` | `t_amx_numerics` |\n"
         "|---|---|---|\n"
         "| AMD build host (no AMX) | 265,735 assertions in 83 cases pass | 6,671 assertions: 3 cases pass, 2 skip "
         "(the CPU has no AMX) |\n"
         "| Intel CPU, AMX on | 265,811 assertions in 86 cases pass | 21,521 assertions in 5 cases pass |\n"
         "| Intel CPU, AMX off | 265,811 assertions in 86 cases pass | 6,671 assertions: 3 cases pass, 2 skip (they "
         "need AMX) |\n"
         "\n"
         "- `t_amx_dispatch_dtype` passes in all three configurations: 30,747 assertions in 1 case.\n",
         "| Configuration | `t_llama_unit` | `t_amx_numerics` |\n"
         "|---|---|---|\n"
         "| AMD build host (no AMX) | 265,725 assertions in 82 cases pass | 6,671 assertions: 3 cases pass, 2 skip "
         "(the CPU has no AMX) |\n"
         "| Intel CPU, AMX on | 265,801 assertions in 85 cases pass | 21,521 assertions in 5 cases pass |\n"
         "| Intel CPU, AMX off | 265,801 assertions in 85 cases pass | 6,671 assertions: 3 cases pass, 2 skip (they "
         "need AMX) |\n"
         "\n"
         "- `t_amx_dispatch_dtype` passes in all three configurations: %s assertions in 2 cases.\n" % d),
        ("- The new case \"the attention work arrays keep their offset inside a memory page\" adds 10 assertions to "
         "`t_llama_unit`. It runs in all three configurations.\n",
         "- One of its cases is new: \"the dotter work arrays of the Muse Glimmer kernel keep their offset inside a "
         "memory page\".\n"),
        ("- Mutation check on a stand-alone copy of the wrapper and of the test helpers (16 checks): without the "
         "alignment of the wrapper 15 to 16 checks fail, and without its unused bytes all 16 fail.\n",
         "- Mutation check, each mutant of the header compiled into the test. With `s_pages` as a plain local, the 4 "
         "checks of `s_pages` fail. With `dot_q` as a plain local, the 4 checks of `dot_q` fail. With both plain, "
         "or with a wrapper that lacks its alignment or its unused bytes, all 8 fail. Without the table entry the "
         "case does not compile. Without the macro the case fails at its first check.\n"
         "- Kernels of the head against build S: 2,314 of 2,314 instructions of the Muse Glimmer kernel are equal, "
         "and 2,258 of 2,258 of the llama-3.1-8b kernel.\n"),
        ("- The run at the slow stack position samples for 16 s. With 8 s, one worker stays 320 bytes behind, and "
         "the check allows 256 bytes.\n", ""),
        # Open items
        ("**The offset is keyed on kv_mul.** Every shape with kv_mul 16 gets offset 2304, which is measured with "
         "Muse Glimmer 30B only. The scan that the Note describes is the measurement for another model. Reviewers "
         "decide whether the key stays kv_mul.\n"
         "\n"
         "**No unit test fails when `apply_page_tok` stops using the wrapper.** The new case tests `page_placed` and "
         "the table of offsets through a helper. The check of the kernel itself is the sampled data addresses under "
         "load [Builds and tests], which runs by hand. Reviewers decide whether that is enough.\n"
         "\n"
         "**The legacy CMake workflow has not run at this head.** It is the only CI pipeline that builds the AMX "
         "code, and it runs before the merge.\n",
         "**The CI build and test jobs have not run at this head.** The PR is a draft, so the GCP Nix workflow skips "
         "its jobs `Build Tron`, `Test host` and `Test FPGA`. The CMake workflow (`cmake-single-platform.yml`) is "
         "the only CI pipeline that builds the AMX code, and it has not run at this head. Both run before the "
         "merge.\n"
         "\n"
         "**The mechanism inside the CPU is not identified.** Samples of build M give one lead: at a slow offset "
         "8.1 % of the sampled reads of key vectors miss the first-level cache, against 4.4 % at a fast offset. An "
         "investigation is planned. Reviewers decide whether the PR waits for it.\n"),
    ]
    # Second pass: cuts that keep the body under the word limit of the PR-description skill. They apply to the text
    # after the first pass.
    cuts = [
        ("- Verification: the listing comparison of the kernel in builds M and S, the sampled data addresses of the "
         "two arrays under load [Builds and tests], and build M against build S on the Intel CPU with AMX on "
         "[Performance].\n",
         "- Verification: the listings of builds M and S and the sampled data addresses [Builds and tests], and "
         "build M against build S on the Intel CPU with AMX on [Performance].\n"),
        ("- Read `attn_work_array_probe` in `h/tron/models/self_attention.hpp` and its call in `apply_page_tok`: "
         "both sit under the macro `TRON_ATTN_WORK_ARRAY_PROBE`.\n"
         "- Read the registration of `t_amx_dispatch_dtype` in `t/CMakeLists.txt`: no other place sets the macro.\n"
         "- Read the last case of `t/t_amx_dispatch_dtype.cpp`: it runs the production kernel of Muse Glimmer's "
         "shape at 4 stack depths, and it checks the offset of both arrays each time.\n",
         "- Read `attn_work_array_probe` and its call in `apply_page_tok`: both sit under the macro "
         "`TRON_ATTN_WORK_ARRAY_PROBE`, which only the registration of `t_amx_dispatch_dtype` sets "
         "(`t/CMakeLists.txt`).\n"
         "- Read the last case of `t/t_amx_dispatch_dtype.cpp`: it runs the production kernel of Muse Glimmer's "
         "shape at 4 stack depths and checks the offset of both arrays.\n"),
        ("- `t_amx_dispatch_dtype` passes in all three configurations: %s assertions in 2 cases.\n"
         "- On the AMD build host the 3 cases \"attn-stats FUSE leaves ...\" of `t_llama_unit` do not run, at the "
         "base too: the build container lacks a FUSE device.\n"
         "- One of its cases is new: \"the dotter work arrays of the Muse Glimmer kernel keep their offset inside a "
         "memory page\".\n" % d,
         "- `t_amx_dispatch_dtype` passes in all three configurations: %s assertions in 2 cases. One case is new: "
         "\"the dotter work arrays of the Muse Glimmer kernel keep their offset inside a memory page\".\n"
         "- On the AMD build host the 3 cases \"attn-stats FUSE leaves ...\" of `t_llama_unit` do not run, at the "
         "base too: the build container lacks a FUSE device.\n" % d),
        ("The dot-product block has 23 instructions in both builds, with equal operations. Both builds have 96 "
         "stores of a whole 64-byte vector, and 25 stack accesses in the loop per key token.\n",
         "Both builds have a dot-product block of 23 instructions with equal operations, 96 stores of a whole "
         "64-byte vector, and 25 stack accesses in the loop per key token.\n"),
        ("the lowest sampled address of `s_pages` is offset 2304 for 99 to 129 workers and at most 192 bytes behind "
         "for the others. For `dot_q` it is offset 2304 for 131 to 133 workers and 64 bytes behind for the "
         "others.\n",
         "for both arrays the lowest sampled address lies at offset 2304 or at most 192 bytes behind it.\n"),
        ("Its kernel is unchanged, so its rate still follows the stack position: in cell L build S changes by "
         "+4.03 % (+3.79 % to +4.27 %) from the default to the fast stack position. The placement that removes the "
         "loss, offset 3008 for kv_mul 4, changes the decode rate on the Intel CPU with AMX on by -0.59 % (-0.97 % "
         "to -0.21 %, 8 passes, \"open\"). A placement for kv_mul 4 that removes the AMD loss without that Intel "
         "loss, measured as in [Performance] on both CPUs, settles it.",
         "Its kernel is unchanged, so its rate still follows the stack position: in cell L build S changes by "
         "+4.03 % (+3.79 % to +4.27 %) from the default to the fast stack position. A placement of its kernel at "
         "offset 3008 removes the loss, and it changes the decode rate on the Intel CPU with AMX on by -0.59 % "
         "(-0.97 % to -0.21 %, 8 passes, \"open\"). A placement that removes the AMD loss without that Intel "
         "loss, measured as in [Performance] on both CPUs, settles it."),
    ]
    cuts += [
        ("AMD CPU, cells L and C, decode rate, build M to build S, 4 passes:\n"
         "\n"
         "| Cell | Stack position of both builds | Decode rate | 97.5 % interval, in % | Verdict |\n"
         "|---|---|---|---|---|\n"
         "| L | default | -0.11 % | -0.33 to +0.12 | no loss |\n"
         "| L | fast | +0.07 % | -0.24 to +0.37 | no loss |\n"
         "| C | default | -0.06 % | -0.33 to +0.20 | stable |\n"
         "| C | fast | +0.09 % | -0.25 to +0.42 | stable |\n"
         "\n"
         "What the table says:\n"
         "\n"
         "- The llama-3.1-8b kernel is unchanged, and its rate is unchanged at both stack positions. Every interval "
         "contains 0.\n",
         "AMD CPU, cells L and C, decode rate, build M to build S, 4 passes at the default and at the fast stack "
         "position: -0.11 % to +0.09 %. Every 97.5 % interval contains 0. The verdicts are \"no loss\" in cell L "
         "and \"stable\" in cell C. The llama-3.1-8b kernel is unchanged.\n"),
        ("- A kernel without an entry compiles to the instructions of the base.\n", ""),
        ("**The CI build and test jobs have not run at this head.** The PR is a draft, so the GCP Nix workflow skips "
         "its jobs `Build Tron`, `Test host` and `Test FPGA`. The CMake workflow (`cmake-single-platform.yml`) is "
         "the only CI pipeline that builds the AMX code, and it has not run at this head. Both run before the "
         "merge.\n",
         "**The CI build and test jobs have not run at this head.** The GCP Nix workflow skips `Build Tron`, `Test "
         "host` and `Test FPGA` for a draft without the label `Run CI`. The CMake workflow "
         "(`cmake-single-platform.yml`) is the only CI pipeline that builds the AMX code, and it has not run "
         "either. Both run before the merge.\n"),
        ("- Mutation check, each mutant of the header compiled into the test. With `s_pages` as a plain local, the 4 "
         "checks of `s_pages` fail. With `dot_q` as a plain local, the 4 checks of `dot_q` fail. With both plain, "
         "or with a wrapper that lacks its alignment or its unused bytes, all 8 fail. Without the table entry the "
         "case does not compile. Without the macro the case fails at its first check.\n",
         "- Mutation check: one planted defect of the header per run, compiled into the test. With `s_pages` or "
         "`dot_q` as a plain local, the 4 checks of that array fail. With both plain, or with a wrapper that lacks its alignment or "
         "its unused bytes, all 8 fail. Without the table entry the case does not compile. Without the macro it "
         "fails at its first check.\n"),
        ("**The mechanism inside the CPU is not identified.** Samples of build M give one lead: at a slow offset "
         "8.1 % of the sampled reads of key vectors miss the first-level cache, against 4.4 % at a fast offset. An "
         "investigation is planned. Reviewers decide whether the PR waits for it.\n",
         "**The mechanism inside the CPU is not identified.** An investigation is planned. Reviewers decide whether "
         "the PR waits for it.\n"),
        ("one entry, for kv_mul 16 and head size "
         "128. For every element type but bf16 the function returns 0. So every other kernel gets offset 0.\n",
         "one entry, for kv_mul 16 and head size "
         "128, and offset 0 for every element type but bf16. So every other kernel gets offset 0.\n"),
        ("- The placement covers one kernel: bf16 queries, head size 128 and kv_mul 16. That is the kernel of Muse "
         "Glimmer 30B [Open items].\n",
         "- The placement covers the kernel of Muse Glimmer 30B only: bf16 queries, head size 128 and kv_mul 16 "
         "[Open items].\n"),
        ("- Kernels of the head against build S: 2,314 of 2,314 instructions of the Muse Glimmer kernel are equal, "
         "and 2,258 of 2,258 of the llama-3.1-8b kernel.\n",
         "- Kernels of the head against build S: equal in 2,314 of 2,314 instructions (Muse Glimmer) and in 2,258 "
         "of 2,258 (llama-3.1-8b).\n"),
    ]
    cuts += [
        (" Note [Placement of the attention work arrays] in `h/tron/models/self_attention.hpp` gives the measured "
         "loop times per offset. It also says how to measure another shape.\n",
         " Note [Placement of the attention work arrays] in `h/tron/models/self_attention.hpp` gives the measured "
         "loop times per offset.\n"),
    ]
    for old, new in pairs + cuts:
        if text.count(old) != 1:
            print("NOT FOUND EXACTLY ONCE (%d):\n%s" % (text.count(old), old))
            return 2
        text = text.replace(old, new)
    out = os.path.join(HERE, "body-r1.md")
    open(out, "w").write(text)
    print("written", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
