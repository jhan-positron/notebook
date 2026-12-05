#!/usr/bin/env python3
"""Sort every changed code line of tron PR 5022 into the blocks of the block search, and check that none is left.

Words: tron = the inference program under test. rinzler = its production server. PR 5022 = the merge commit
67a380d9c0. Block = one code change of the PR, as the README numbers them (1 to 5). Product file = a file that is
compiled into rinzler. Code line = a changed line that is not blank and not a comment.

The script reads the diff of the PR commit with no context lines. For every product file it walks the changed lines.
A comment line or a blank line needs no block. Every other changed line must lie in exactly one entry of PARTS below
(file, lines of the commit before the PR, lines of the PR, block, plain description). The script stops when a
changed code line has no entry, or two entries, or when an entry holds no changed code line.

Output: code/blocks.json (read by the page generator) and code/blocks.md (the tables of the README).
Usage: python3 -B block-map.py     (reads ~/workspace/tron)
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.expanduser("~/workspace/tron")
PR = "67a380d9c042ddd9fe200a3e8f88fe9308726546"
IFACE = "h/tron/kernels/amx_attn_iface.hpp"
KERNELS = "src/tron/kernels/amx_attn.cpp"
ATTN = "h/tron/models/self_attention.hpp"
TRANSPOSE = "h/tron/kernels/amx_attn_transpose.hpp"
CMAKE = "src/tron/CMakeLists.txt"
PRODUCT = [IFACE, KERNELS, TRANSPOSE, ATTN, CMAKE]

BLOCKS = {
    1: ("gate line", "The gate accepts 16 query heads per KV head beside 4. So the attention function of Muse Glimmer is "
                     "compiled with the AMX branch."),
    2: ("kernels as templates", "The three AMX kernels become function templates with the head count as a parameter, "
                                "compiled for 4 and for 16 heads. The callers pass the head count. The thread-local "
                                "buffer `P` of the PV kernel then exists once per head count, so twice."),
    3: ("transpose in a header", "The transpose of the scores moves from the kernel source file to a new header and "
                                 "serves 4 or 16 rows."),
    4: ("no zero fill", "The score array `s_pages` of the AMX branch is no longer filled with zeros."),
    5: ("view in place of a copy", "The step after the PV kernel reads the kernel output through a view. Before, it "
                                   "copied each row with `memcpy`."),
}

# (file, lines of the commit before the PR, lines of the PR, block, description). A range is "first-last" or "".
PARTS = [
    (IFACE, "", "136-138", 1, "new constant `GROUP_HEADS_16` with its compile-time check"),
    (IFACE, "", "142-143", 2, "two type names for the K plane and the V plane, used by the kernel declarations"),
    (IFACE, "", "150-152", 1, "new function `group_heads_ok`: true for 4 and for 16 heads"),
    (IFACE, "150", "160", 1, "`shape_ok` uses `group_heads_ok` in place of `== GROUP_HEADS_4` (the gate line itself). The compiler "
                             "evaluates both forms, and neither leaves a call in a build."),
    (IFACE, "", "197-198", 2, "`pack_q_group_128x4` is declared as a template"),
    (IFACE, "222", "237-239", 2, "`qk_rowmajor_128x4` is declared as a template"),
    (IFACE, "234-235", "251-253", 2, "`weights_times_v_128x4` is declared as a template"),
    (KERNELS, "", "14", 3, "include of the new header"),
    (KERNELS, "58-59", "", 3, "constant `TILE_FP32S` with its check leaves the file (it moved to the new header)"),
    (KERNELS, "", "124-125", 2, "`pack_q_group_128x4` is defined as a template"),
    (KERNELS, "135", "130", 2, "its loop runs over `group_heads` in place of 4"),
    (KERNELS, "149", "144-146", 2, "`qk_rowmajor_128x4` is defined as a template"),
    (KERNELS, "186-215", "180", 3, "the transpose loop is replaced by one call of `transpose_scores<group_heads>`"),
    (KERNELS, "218-219", "183-185", 2, "`weights_times_v_128x4` is defined as a template. Its buffer `P` (line 198, "
                                       "unchanged) is a thread_local inside the function, so it now exists once per head count"),
    (KERNELS, "233", "199", 2, "its loop runs over `group_heads` in place of 4"),
    (KERNELS, "", "245-254", 2, "the three kernels are compiled for 4 and for 16 heads (6 explicit instantiations). The statement at "
                                "the lines 253 to 254 creates the 16-head PV kernel, and with it the second buffer `P`."),
    (ATTN, "7", "", 5, "`#include <cstring>` is removed"),
    (ATTN, "1697-1698", "1693-1696", 2, "the call of `pack_q_group_128x4` passes the head count"),
    (ATTN, "1757", "1758-1759", 4, "`s_pages` of the AMX branch becomes an array of rows without the zero fill"),
    (ATTN, "1764-1765", "1764-1766", 2, "the call of `qk_rowmajor_128x4` passes the head count"),
    (ATTN, "1791", "1792", 2, "the call of `weights_times_v_128x4` passes the head count"),
    (ATTN, "1798-1800", "1799-1801", 5, "a view `row` on the kernel output replaces the copy `scratch`"),
    (ATTN, "1803", "1804", 5, "first use of the view"),
    (ATTN, "1806", "1807", 5, "second use of the view"),
    (TRANSPOSE, "", "1-94", 3, "new file: `transpose_scores<group_heads>` and its helper `store_transposed_rows<lane>`"),
]

KIND = {
    IFACE: "product code", KERNELS: "product code", TRANSPOSE: "product code (new file)", ATTN: "product code",
    CMAKE: "build file of the product",
    "t/CMakeLists.txt": "build file of the tests", "t/t_amx_dispatch_dtype.cpp": "test", "t/t_amx_numerics.cpp": "test",
    "t/t_llama_unit.cpp": "test", "README.ci.md": "document", "changelog.d/5022.changed.md": "document",
    "config/test-benchmarks.json": "list of the benchmark tests",
}


def stop(text):
    sys.exit("block-map.py: " + text)


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), check=True, stdout=subprocess.PIPE).stdout.decode()


def span(text):
    if not text:
        return range(0)
    first, _, last = text.partition("-")
    return range(int(first), int(last or first) + 1)


def changed_lines(path):
    """[(side, line number, is code)] for every changed line of the file. Side "old" = the commit before the PR."""
    mark = "#" if path.endswith("CMakeLists.txt") else "//"
    out, old, new = [], 0, 0
    for line in git("show", "--format=", "-U0", PR, "--", path).split("\n"):
        head = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if head:
            old, new = int(head.group(1)), int(head.group(2))
        elif line.startswith(("+++", "---")) or line[:1] not in ("+", "-"):
            continue
        else:
            body = line[1:].strip()
            code = bool(body) and not body.startswith(mark)
            if line[0] == "+":
                out.append(("new", new, code))
                new += 1
            else:
                out.append(("old", old, code))
                old += 1
    return out


def main():
    numstat = [row.split("\t") for row in git("show", "--format=", "--numstat", PR).strip().split("\n")]
    files = [{"path": p, "added": int(a), "removed": int(r), "kind": KIND.get(p) or stop("no kind for the file " + p)}
             for a, r, p in numstat]
    if sorted(KIND) != sorted(f["path"] for f in files):
        stop("the list of files differs from the files of the PR commit")
    totals = {}
    counts = {k: {"added": 0, "removed": 0} for k in BLOCKS}
    used = [0] * len(PARTS)
    for path in PRODUCT:
        lines = changed_lines(path)
        totals[path] = {"code_added": sum(1 for s, _, c in lines if s == "new" and c),
                        "code_removed": sum(1 for s, _, c in lines if s == "old" and c),
                        "other_added": sum(1 for s, _, c in lines if s == "new" and not c),
                        "other_removed": sum(1 for s, _, c in lines if s == "old" and not c)}
        for side, number, code in lines:
            if not code:
                continue
            hits = [k for k, (f, old, new, _, _) in enumerate(PARTS)
                    if f == path and number in span(old if side == "old" else new)]
            if len(hits) != 1:
                stop("%s, %s line %d: %d entries of PARTS hold this changed code line" % (path, side, number, len(hits)))
            used[hits[0]] += 1
            counts[PARTS[hits[0]][3]]["added" if side == "new" else "removed"] += 1
    for k, n in enumerate(used):
        if n == 0:
            stop("the entry %r of PARTS holds no changed code line" % (PARTS[k][:3],))
    if totals[CMAKE]["code_added"] or totals[CMAKE]["code_removed"]:
        stop("the build file of the product has a changed line that is not a comment")
    product = {key: sum(t[key] for t in totals.values()) for key in ("code_added", "code_removed", "other_added", "other_removed")}
    if product["code_added"] != sum(c["added"] for c in counts.values()) or product["code_removed"] != sum(c["removed"] for c in counts.values()):
        stop("the code lines of the blocks do not add up to the code lines of the product files")
    blocks = [{"id": k, "name": name, "what": what, "added": counts[k]["added"], "removed": counts[k]["removed"],
               "parts": [{"file": f, "old": old, "new": new, "text": text} for f, old, new, b, text in PARTS if b == k]}
              for k, (name, what) in BLOCKS.items()]
    out = {"commit": PR, "files": files, "per_file": totals, "product": product, "blocks": blocks,
           "all_added": sum(f["added"] for f in files), "all_removed": sum(f["removed"] for f in files)}
    os.makedirs(os.path.join(HERE, "code"), exist_ok=True)
    with open(os.path.join(HERE, "code", "blocks.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")

    def where(part):
        name = part["file"].rsplit("/", 1)[1]
        if part["old"] and part["new"]:
            return "`%s` %s (before: %s)" % (name, part["new"], part["old"])
        return "`%s` %s" % (name, part["new"]) if part["new"] else "`%s` (before: %s, removed)" % (name, part["old"])

    md = ["| File of the PR | Lines added | Lines removed | Kind |", "|---|---|---|---|"]
    md += ["| `%s` | %d | %d | %s |" % (f["path"], f["added"], f["removed"], f["kind"]) for f in files]
    md += ["", "| Product file | Code lines added | Code lines removed | Comment or blank lines added | Comment or blank lines removed |", "|---|---|---|---|---|"]
    md += ["| `%s` | %d | %d | %d | %d |" % (p, totals[p]["code_added"], totals[p]["code_removed"], totals[p]["other_added"], totals[p]["other_removed"])
           for p in PRODUCT]
    md += ["| all 5 product files | %d | %d | %d | %d |" % (product["code_added"], product["code_removed"], product["other_added"], product["other_removed"])]
    md += ["", "| Block | Code lines added | Code lines removed | Changed code lines: file, lines of the PR (lines of the commit before) | What the lines do |", "|---|---|---|---|---|"]
    for b in blocks:
        for k, part in enumerate(b["parts"]):
            md.append("| %s | %s | %s | %s | %s |" % ("%d %s" % (b["id"], b["name"]) if k == 0 else "", b["added"] if k == 0 else "",
                                                 b["removed"] if k == 0 else "", where(part), part["text"]))
    with open(os.path.join(HERE, "code", "blocks.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("PR %s: %d files, +%d -%d lines" % (PR[:10], len(files), out["all_added"], out["all_removed"]))
    print("product files: code +%d -%d, comment or blank +%d -%d" % (product["code_added"], product["code_removed"], product["other_added"], product["other_removed"]))
    for b in blocks:
        print("block %d %-24s +%d -%d code lines in %d places" % (b["id"], b["name"], b["added"], b["removed"], len(b["parts"])))
    print("every changed code line of the product files lies in exactly one block")


if __name__ == "__main__":
    main()
