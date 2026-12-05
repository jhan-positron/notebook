#!/usr/bin/env python3
"""pr5022-bisect-20261202: copy the code of the two code changes of the result out of the tron repository.

Words: tron = the inference program under test. PR 5022 = the tron change with the merge commit 67a380d9c0. Commit
before PR 5022 = 1a7e0b637e. Gate line = the line of `shape_ok` in h/tron/kernels/amx_attn_iface.hpp that decides
at compile time which model shapes get the AMX branch (AMX = the matrix instructions of the Intel CPU). Second
thread-local buffer = the buffer `P` of `weights_times_v_128x4` in src/tron/kernels/amx_attn.cpp, which exists twice
since PR 5022 made the function a template. Attention function = `apply_page_tok` in
h/tron/models/self_attention.hpp, where the gate takes effect; the compiler inlines it into `apply_page_range`.

The result page (muse-glimmer/pr5022-bisect/gen_page.py) shows code only from the files that this script writes, so
no code line of the page is typed by hand. Every output file starts with header lines ("# ...") that name its source.

Output folder: code/ beside this script.
  pr5022.amx_attn_iface.hpp.diff   what PR 5022 changed in the header of the gate line (8 lines of context)
  pr5022.amx_attn.cpp.diff         what PR 5022 changed in the AMX functions (12 lines of context)
  before.self_attention.hpp.txt    numbered lines of the attention header at the commit before PR 5022
  check.txt                        proof that PR 5022 left the lines of the gate use and of the two work arrays unchanged

Usage: code-excerpts.py [<tron work tree>]
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "code")
TREE = sys.argv[1] if len(sys.argv) > 1 else "/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-build/swd-s"
BEFORE, PR = "1a7e0b637e", "67a380d9c0"
ATTN = "h/tron/models/self_attention.hpp"
# Line ranges of the attention header at the commit before PR 5022 (first line, last line, what the range holds).
RANGES = [
    (1529, 1564, "apply_page_range: the compile-time gate (amx_eligible) and the run-time switch (amx_on)"),
    (1626, 1641, "apply_page_range: the packed query exists only when amx_on holds; call of apply_page_tok"),
    (1736, 1793, "apply_dense_amx_page: the AMX page function with its local arrays"),
    (1827, 1940, "apply_page_tok: the gate use, then the two work arrays s_pages and dot_q"),
]
# The block of apply_page_tok that the page quotes: from the gate use to the first use of dot_q.
QUOTED = (1872, 1940)


def git(*args):
    return subprocess.run(["git", "-C", TREE] + list(args), capture_output=True, text=True, check=True).stdout


def write(name, header, body):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write("".join("# %s\n" % h for h in header) + body)
    print("%-34s %5d lines" % (name, body.count("\n")))


def main():
    os.makedirs(OUT, exist_ok=True)
    full = {c: git("rev-parse", c).strip() for c in (BEFORE, PR)}
    subject = git("log", "-n", "1", "--format=%s", PR).strip()
    for path, context, name in (("h/tron/kernels/amx_attn_iface.hpp", 8, "pr5022.amx_attn_iface.hpp.diff"),
                                ("src/tron/kernels/amx_attn.cpp", 12, "pr5022.amx_attn.cpp.diff")):
        body = git("show", "--format=", "-U%d" % context, PR, "--", path)
        write(name, ["source: tron commit %s (%s)" % (full[PR], subject),
                     "command: git show --format= -U%d %s -- %s" % (context, PR, path)], body)
    before = git("show", "%s:%s" % (BEFORE, ATTN)).split("\n")
    after = git("show", "%s:%s" % (PR, ATTN)).split("\n")
    body = ""
    for first, last, what in RANGES:
        body += "## lines %d to %d: %s\n" % (first, last, what)
        body += "".join("%5d\t%s\n" % (i, before[i - 1]) for i in range(first, last + 1))
    write("before.self_attention.hpp.txt",
          ["source: tron commit %s (the commit before PR 5022), file %s" % (full[BEFORE], ATTN),
           "command: git show %s:%s, with the line number in front of every line" % (BEFORE, ATTN)], body)
    block = before[QUOTED[0] - 1:QUOTED[1]]
    joined = "\n".join(after)
    same = "\n".join(block) in joined
    at = joined[:joined.index("\n".join(block))].count("\n") + 1 if same else None
    write("check.txt",
          ["check: did PR 5022 change the lines %d to %d of %s (gate use, s_pages, dot_q)?" % (QUOTED[0], QUOTED[1], ATTN)],
          ("unchanged: the %d lines stand in the file of commit %s as one block, from line %d on\n" % (len(block), full[PR], at))
          if same else "CHANGED: the block is not in the file of the PR commit\n")
    if not same:
        raise SystemExit("PR 5022 changed the quoted block; the page text must say so")


if __name__ == "__main__":
    main()
