#!/usr/bin/env python3
"""kvmini_table.py FILE... [--json OUT]: one table line per kvmini or kvmini4 run of a result file
(kvmini-3b35-1.sh, kvmini-a07-*.sh, kvmini4-3b35-3.sh, kvmini4-a07-*.sh). kvmini4 = the form with tron's exact
softmax step; its lab copies kvmini4.hN have N query rows (column "q"), and they print a check sum. kvmini = the short test program of ../hello that imitates the attention kernel of tron (the
inference program under test). A visit = the work on one block of 64 K rows: the row loop, then the softmax step
with the V sums. The program runs the visit with the array W at a first offset ("slow?") and at a second one
("fast?") and prints the paired difference of the visit time with its standard error over 30 rounds.
Columns: threads, the two offsets of W, then per offset the row loop, the softmax step and the visit in ns,
then the differences first minus second (row loop in ns, visit in ns and percent, standard error in percent)."""
import json
import re
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
jout = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
if jout in args:
    args.remove(jout)
out = []
for path in args:
    title = None
    cur = None
    head = []
    for line in open(path, errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("== "):
            title = line[3:].strip()
        elif line.startswith(("kvmini: ", "kvmini4: ")) and " threads, " in line:
            m = re.match(r"kvmini4?: (?:(\d+) query rows, )?(\d+) threads, (.*?), S and Q at offset (\d+), "
                         r"prefetch request (\d+) rows ahead(?:, check sum (\S+))?", line)
            cur = {"file": path.split("/")[-1], "title": title, "query_rows": int(m.group(1) or 16),
                   "threads": int(m.group(2)), "pages": m.group(3), "sq": int(m.group(4)),
                   "prefetch": int(m.group(5)), "check_sum": m.group(6) or "", "rows": []} if m else None
        elif line.startswith("W at offset") and cur is not None:
            f = line.replace("(slow?)", "").replace("(fast?)", "").split()
            cur["rows"].append({"w": int(f[3]), "row_loop": float(f[4]), "softmax": float(f[5]), "visit": float(f[6])})
        elif line.startswith("difference of the visit time") and cur is not None:
            m = re.search(r"([-+][0-9.]+) ns = ([-+][0-9.]+) % \(standard error ([0-9.]+) %, (\d+) rounds\)", line)
            if m and len(cur["rows"]) == 2:
                cur.update(diff_ns=float(m.group(1)), diff_pct=float(m.group(2)), se_pct=float(m.group(3)), rounds=int(m.group(4)))
                cur["row_loop_diff_ns"] = cur["rows"][0]["row_loop"] - cur["rows"][1]["row_loop"]
                cur["softmax_diff_ns"] = cur["rows"][0]["softmax"] - cur["rows"][1]["softmax"]
                out.append(cur)
            cur = None
        elif line.startswith(("start ", "end ", "load average", "HugePages", "kvmini: no 1 GiB", "kvmini4: no 1 GiB",
                              "binaries", "free pages", "pages of 1 GiB", "placement", "  free pages", "  exit",
                              "PROBLEM")):
            head.append(line)
    print("== %s" % path)
    for h in head:
        print("   " + h[:200])
print("%-46s %2s %3s %5s %5s | %8s %8s %8s | %8s %8s %8s | %8s %8s %7s %6s  %s" % (
    "run", "q", "thr", "W 1", "W 2", "rows 1", "smax 1", "visit 1", "rows 2", "smax 2", "visit 2", "d rows", "d visit", "d %", "se %", "pages, check sum"))
for r in out:
    a, b = r["rows"]
    print("%-46s %2d %3d %5d %5d | %8.1f %8.1f %8.1f | %8.1f %8.1f %8.1f | %+8.1f %+8.1f %+7.2f %6.2f  %s%s%s" % (
        (r["title"] or "")[:46], r["query_rows"], r["threads"], a["w"], b["w"], a["row_loop"], a["softmax"], a["visit"],
        b["row_loop"], b["softmax"], b["visit"], r["row_loop_diff_ns"], r["diff_ns"], r["diff_pct"], r["se_pct"],
        r["pages"], ", prefetch %d rows" % r["prefetch"] if r["prefetch"] else "",
        ", " + r["check_sum"] if r["check_sum"] else ""))
if jout:
    json.dump(out, open(jout, "w"), indent=1)
