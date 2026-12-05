#!/usr/bin/env python3
"""Write the revert patches of the block search of tron PR 5022, and check that each one applies.

Words: tron = the inference program under test. rinzler = its production server. PR 5022 = the merge commit
67a380d9c0. Commit before the PR = 1a7e0b637e. AMX = the Intel tile-matrix instructions, absent on the AMD CPU.
Block = one code change of the PR, as the README numbers them (1 to 5).

Each patch takes ONE code change out of the PR commit, so the base of every revert build is the PR itself:
  revert-1-gate-line.patch       block 1: shape_ok accepts kv_mul 4 only, as before the PR
  revert-2-second-buffer.patch   block 2, the part that reaches the AMD run: one buffer P for both instantiations
                                 of the PV kernel (the template code stays)
  revert-3-transpose.patch       block 3: the transpose loop stands in amx_attn.cpp again (the new header is unused)
  revert-4-zero-fill.patch       block 4: s_pages of the AMX page function is the zero-filled tensor again
  revert-5-copy.patch            block 5: the PV step copies the kernel output again (memcpy)
A build with the patches 1 and 2 together has neither of the two changes that the forward search found.

The old text comes from the commit before the PR where the patch restores whole lines of it. No tron commit is made:
build-swdev.sh applies the patches to a work tree of the PR commit. The builds are for the AMD CPU only. On a machine
with AMX two patches would not be correct (a read of the code, not a test). Patch 3: the old transpose loop writes
the score rows 0 to 3 only, and a model with 16 query heads per KV head needs 16 rows. Patch 2: a call for 4 heads
could see the rows of a call for 16 heads in the one buffer, which the comment of the PR at the buffer P excludes.

Usage: python3 -B revert-patches.py     (reads ~/workspace/tron, writes patches/revert-*.patch beside this script)
"""
import difflib
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.expanduser("~/workspace/tron")
PR = "67a380d9c042ddd9fe200a3e8f88fe9308726546"
BEFORE = "1a7e0b637ed72085a1ba9f2e60e46624cb7aff8a"
IFACE = "h/tron/kernels/amx_attn_iface.hpp"
KERNELS = "src/tron/kernels/amx_attn.cpp"
ATTN = "h/tron/models/self_attention.hpp"
NOTE = "BISECT BUILD of PR 5022, never merged: "


def stop(text):
    sys.exit("revert-patches.py: " + text)


def git(*args, env=None):
    return subprocess.run(["git", "-C", REPO] + list(args), check=True, stdout=subprocess.PIPE, env=env).stdout.decode()


def show(commit, path):
    return git("show", "%s:%s" % (commit, path))


def swap(text, old, new, what):
    if text.count(old) != 1:
        stop("%s: the old text stands %d times in the file, not once" % (what, text.count(old)))
    return text.replace(old, new)


def between(text, first, last, what):
    """The lines of text from the line that holds `first` through the next line that equals `last`."""
    lines = text.split("\n")
    start = [k for k, line in enumerate(lines) if first in line]
    if len(start) != 1:
        stop("%s: %d lines hold the start marker" % (what, len(start)))
    end = next((k for k in range(start[0], len(lines)) if lines[k] == last), None)
    if end is None:
        stop("%s: no end line after the start marker" % what)
    return "\n".join(lines[start[0]:end + 1])


def gate_line(files):
    files[IFACE] = swap(
        files[IFACE],
        "  return model_head_size == HEAD_SIZE_128 && group_heads_ok(model_kv_mul);\n",
        "  // " + NOTE + "the gate line of PR 5022 taken out. kv_mul 16 is refused\n"
        "  // again, so the AMX branch is not compiled into the attention kernel of Muse Glimmer.\n"
        "  return model_head_size == HEAD_SIZE_128 && model_kv_mul == GROUP_HEADS_4;\n",
        "gate line")


def second_buffer(files):
    text = swap(
        files[KERNELS],
        "  alignas(64) thread_local uint16_t P[TILE_ROWS_16][PAGE_TOKENS_64] = {};\n",
        "  uint16_t (&P)[TILE_ROWS_16][PAGE_TOKENS_64] = pv_weights_one_buffer;\n",
        "buffer P")
    declaration = ("template <size_t group_heads>\n"
                   "  requires(group_heads_ok(group_heads))\n"
                   "void weights_times_v_128x4(const_v_vnni_plane_view v_page,\n")
    files[KERNELS] = swap(
        text, declaration,
        "// " + NOTE + "one thread-local buffer P for both instantiations of\n"
        "// weights_times_v_128x4. In PR 5022 the buffer is a thread_local inside the function template, so it\n"
        "// exists once per instantiation (twice). The builds are for the AMD CPU, where the kernel never runs.\n"
        "alignas(64) static thread_local uint16_t pv_weights_one_buffer[TILE_ROWS_16][PAGE_TOKENS_64] = {};\n"
        "\n" + declaration,
        "PV kernel definition")


def transpose(files):
    old = show(BEFORE, KERNELS)
    loop = between(old, "// Transpose s_transposed(64x16) -> s rows 0..3 only (width-4", "  }", "old transpose loop")
    constant = between(old, "// One stored tile's worth of fp32 scores (16 rows x 16 values).",
                       "constexpr size_t TILE_FP32S = TILE_ROWS_16 * TILE_ROW_BYTES_64 / sizeof(float);", "old constant")
    text = swap(files[KERNELS], '#include "tron/kernels/amx_attn_transpose.hpp"\n', "", "include of the new header")
    text = swap(text, "constexpr int V_ODD_SLICE_TILE_6 = 6;\n", "constexpr int V_ODD_SLICE_TILE_6 = 6;\n" + constant + "\n",
                "place of the old constant")
    files[KERNELS] = swap(
        text, "  transpose_scores<group_heads>(s_transposed, s, s_stride_floats);\n",
        "  // " + NOTE + "the transpose loop of the commit before PR 5022 (4 rows).\n" + loop + "\n",
        "call of the new transpose")


def zero_fill(files):
    # The new text has as many lines as the old text, so the line numbers of the rest of the file stay.
    files[ATTN] = swap(
        files[ATTN],
        "      // uninitialized: the QK kernel below writes every element before any read.\n"
        "      // The rows are separate 1-D tensors, because the tag is well-defined for a\n"
        "      // 1-D tensor only. See Note [Uninitialized Weight Tensors].\n"
        "      auto s_pages =\n"
        "          make_array_of<tensor<page::page_size>, operation_kv_mul>(uninitialized);\n",
        "      // " + NOTE + "the zero-filled s_pages of the commit\n"
        "      // before PR 5022. PR 5022 made the rows separate 1-D tensors without the zero fill.\n"
        "      // The builds are for the AMD CPU, where this function never runs.\n"
        "      //\n"
        "      tensor<operation_kv_mul, page::page_size> s_pages;\n",
        "s_pages of the AMX page function")


def copy(files):
    text = swap(files[ATTN], "#include <cmath>\n", "#include <cmath>\n#include <cstring>\n", "include list")
    text = swap(
        text,
        "        tron::const_view<float, VIEW_ALIGNED_TRUE, VIEW_DMA_FALSE,\n"
        "            tron::seq<operation_head_size>>\n"
        "            row{amx_o + offset * operation_head_size};\n",
        "        tensor<operation_head_size> scratch;  // " + NOTE + "the copy of the commit before the PR\n"
        "        std::memcpy(&scratch[0], amx_o + offset * operation_head_size,\n"
        "            operation_head_size * sizeof(float));\n",
        "view of the PV output")
    text = swap(text, "          head_sp.v_star.set(fma(head_sp.v_star, corr_, row));\n",
                "          head_sp.v_star.set(fma(head_sp.v_star, corr_, scratch));\n", "first use of the view")
    files[ATTN] = swap(text, "          head_sp.v_star.set(row);\n", "          head_sp.v_star.set(scratch);\n", "second use of the view")


PATCHES = [
    ("revert-1-gate-line.patch", gate_line),
    ("revert-2-second-buffer.patch", second_buffer),
    ("revert-3-transpose.patch", transpose),
    ("revert-4-zero-fill.patch", zero_fill),
    ("revert-5-copy.patch", copy),
]


def main():
    if git("rev-parse", PR + "^").strip() != BEFORE:
        stop("the parent of the PR commit is not the commit before the PR")
    base = {path: show(PR, path) for path in (IFACE, KERNELS, ATTN)}
    for name, change in PATCHES:
        files = dict(base)
        change(files)
        out = []
        for path in (IFACE, KERNELS, ATTN):
            if files[path] != base[path]:
                out += difflib.unified_diff(base[path].splitlines(True), files[path].splitlines(True),
                                            "a/" + path, "b/" + path, n=3)
        patch = os.path.join(HERE, "patches", name)
        with open(patch, "w", encoding="utf-8") as f:
            f.write("".join(out))
        # The patch must apply to the PR commit. The check uses a scratch index, so no work tree is touched.
        with tempfile.TemporaryDirectory() as scratch:
            env = dict(os.environ, GIT_INDEX_FILE=os.path.join(scratch, "index"))
            git("read-tree", PR, env=env)
            git("apply", "--cached", "--check", patch, env=env)
        added = sum(1 for line in out if line.startswith("+") and not line.startswith("+++"))
        removed = sum(1 for line in out if line.startswith("-") and not line.startswith("---"))
        print("%-30s +%d -%d lines, applies to %s" % (name, added, removed, PR[:10]))
    # The patches 1 and 2 go into one build, so they must apply together.
    with tempfile.TemporaryDirectory() as scratch:
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(scratch, "index"))
        git("read-tree", PR, env=env)
        for name in ("revert-1-gate-line.patch", "revert-2-second-buffer.patch"):
            git("apply", "--cached", os.path.join(HERE, "patches", name), env=env)
    print("the patches 1 and 2 apply together")


if __name__ == "__main__":
    main()
