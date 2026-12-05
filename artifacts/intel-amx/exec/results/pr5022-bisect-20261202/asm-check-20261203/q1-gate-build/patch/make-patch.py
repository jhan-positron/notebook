#!/usr/bin/env python3
# asm-check-20261203, question 1: write patches/gate-line-pr-form.patch.
# The patch brings block 1 of tron PR 5022 (the gate line) to the commit before the PR (1a7e0b637e) in the code
# form of the PR: the constant GROUP_HEADS_16 with its static_assert, the function group_heads_ok, and the call
# of that function in shape_ok. Every code line is copied from the header of the PR commit (67a380d9c0), so it
# equals the PR text character by character. The script checks this.
# Usage: make-patch.py <header of 1a7e0b637e> <header of 67a380d9c0> <new header to write>
# It writes the new header. The caller makes the patch with diff -u.
import sys

before_path, pr_path, after_path = sys.argv[1:4]
before = open(before_path).read().split("\n")
pr = open(pr_path).read().split("\n")


def pr_lines(first_text, count):
    """Return `count` lines of the PR header that start at the one line equal to first_text."""
    hits = [i for i, line in enumerate(pr) if line == first_text]
    assert len(hits) == 1, (first_text, hits)
    return pr[hits[0]:hits[0] + count]


def one(text):
    hits = [i for i, line in enumerate(before) if line == text]
    assert len(hits) == 1, (text, hits)
    return hits[0]


# Edit 1: after GROUP_HEADS_4 add the three lines of the PR.
const_lines = pr_lines("inline constexpr size_t GROUP_HEADS_16 = 16;", 3)
assert const_lines[1] == "static_assert(GROUP_HEADS_16 == TILE_ROWS_16,"
assert const_lines[2] == '    "16 heads fill one tile\'s 16 rows (PV) and 16 columns (QK) exactly");'

# Edit 2: the three comment lines above shape_ok become one comment line and the function of the PR.
func_lines = pr_lines("constexpr bool group_heads_ok(size_t group_heads) noexcept {", 3)
assert func_lines[1] == "  return group_heads == GROUP_HEADS_4 || group_heads == GROUP_HEADS_16;"
assert func_lines[2] == "}"
note = ("// BISECT BUILD of PR 5022, never merged: block 1 of PR 5022 in the code form of the PR "
        "(constant, function, call).")

# Edit 3: the return line of shape_ok as in the PR.
ret_line = pr_lines("  return model_head_size == HEAD_SIZE_128 && group_heads_ok(model_kv_mul);", 1)

i4 = one("inline constexpr size_t GROUP_HEADS_4 = 4;")
ic = one("// The shape half of the gate: the AMX kernels serve exactly one attention")
assert before[ic + 1] == "// shape, 4 query heads x 128 dims per KV head (see"
assert before[ic + 2] == "// Note [AMX attention dispatch])."
assert before[ic + 3] == "constexpr bool shape_ok(size_t model_head_size, size_t model_kv_mul) noexcept {"
assert before[ic + 4] == "  return model_head_size == HEAD_SIZE_128 && model_kv_mul == GROUP_HEADS_4;"

after = (before[:i4 + 1] + const_lines + before[i4 + 1:ic] + [note] + func_lines
         + [before[ic + 3]] + ret_line + before[ic + 5:])
open(after_path, "w").write("\n".join(after))
print(f"lines before {len(before) - 1}, after {len(after) - 1}, net {len(after) - len(before):+d}")
print(f"the return line of shape_ok is line {after.index(ret_line[0]) + 1} of the new header")
