#!/usr/bin/env python3
"""kprefetch-pr-20261204: the machine load around the runs of the run window on andoria-b1a3.

Every run record (l2/<run>.txt) holds one load line before the run and one after it (written by b1a3/l2-run.sh
from a 10 s sample). The script prints, per queue, the range of these values over the runs of the plan:
  busy_all, busy_node0, busy_node1   share of busy CPU time of all CPUs and of the CPUs of each memory node
  foreign_max                        the largest process of another account, in percent of one CPU
  users                              accounts logged in

Usage: load-summary.py [queue ...]
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
L2 = "/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2"


def parse(line):
    d = {}
    for key in ("busy_all", "busy_node0", "busy_node1"):
        m = re.search(key + r"=([0-9.]+)%", line)
        d[key] = float(m.group(1)) if m else None
    m = re.search(r"foreign_max=([0-9.]+)%(\(([^)]*)\))?", line)
    d["foreign"] = (float(m.group(1)), m.group(3) or "") if m else None
    m = re.search(r"users=\[([^\]]*)\]", line)
    d["users"] = m.group(1).strip() if m else None
    return d


def main():
    want = sys.argv[1:]
    runs = []
    for name in ("plan.json", "explore.json"):
        p = os.path.join(HERE, "specs", name)
        if os.path.exists(p):
            j = json.load(open(p))
            runs += j["runs"] + j.get("position_runs", [])
    queues = want or sorted({r["queue"] for r in runs})
    all_before, all_after = [], []
    for q in queues:
        before, after, missing = [], [], 0
        for r in runs:
            if r["queue"] != q:
                continue
            p = os.path.join(L2, r["run"] + ".txt")
            if not os.path.exists(p):
                missing += 1
                continue
            for line in open(p, errors="replace"):
                if line.startswith("load: "):
                    before.append(parse(line))
                elif line.startswith("load after the run: "):
                    after.append(parse(line))
        if not before:
            print("queue %s: no run record yet" % q)
            continue

        def rng(rows, key):
            v = [x[key] for x in rows if x[key] is not None]
            return "%.2f to %.2f %%" % (min(v), max(v)) if v else "-"

        def foreign(rows):
            v = [x["foreign"] for x in rows if x["foreign"]]
            return "%.1f %% of one CPU (%s)" % max(v) if v else "-"

        users = sorted({x["users"] for x in before + after if x["users"]})
        print("queue %s: %d run records (%d without a record)" % (q, len(before), missing))
        print("  before a run: all CPUs %s busy, node 0 %s, node 1 %s; largest process of another account %s" % (
            rng(before, "busy_all"), rng(before, "busy_node0"), rng(before, "busy_node1"), foreign(before)))
        print("  after a run:  all CPUs %s busy, node 0 %s, node 1 %s; largest process of another account %s" % (
            rng(after, "busy_all"), rng(after, "busy_node0"), rng(after, "busy_node1"), foreign(after)))
        print("  accounts logged in: %s" % (", ".join(users) if users else "none in any sample"))
        all_before += before
        all_after += after
    if all_before:
        # One line over all queues, for the reports.
        both = all_before + all_after
        v = [x["busy_all"] for x in both if x["busy_all"] is not None]
        f = [x["foreign"] for x in both if x["foreign"]]
        users = sorted({x["users"] for x in both if x["users"]})
        print("all queues (%s): %d run records, %d load samples; all CPUs %.2f to %.2f %% busy before and after a run; largest process of another account %s; accounts logged in: %s" % (
            ", ".join(queues), len(all_before), len(both), min(v), max(v), ("%.1f %% of one CPU (%s)" % max(f)) if f else "-",
            ", ".join(users) if users else "none in any sample"))


if __name__ == "__main__":
    main()
