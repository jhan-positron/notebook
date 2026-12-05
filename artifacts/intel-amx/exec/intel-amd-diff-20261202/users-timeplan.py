#!/usr/bin/env python3
"""intel-amd-diff-20261202: choose the run list of the user-count test (test 9) on the AMD machine by its time rule.

The rule of the record (section "Test 9"): the queue must end by est. 01:55 UTC of 2026-12-03. The list has 6 pairs
of the cells N, D, T, K and X. If that does not fit, 5 pairs, then 4 pairs, then 4 pairs without cell D. A cell
whose smoke run failed is left out.
Run time of a cell: from the start line of its smoke run in the chain log to the line "finished" of that chain,
plus 3 s for the step to the next run. Reference runs (cell H): 57 s each (measured in queue t7), 6 runs.

Usage: users-timeplan.py <start time HH:MM:SS UTC of 2026-12-03> "<cells that passed>"
"""
import datetime
import re
import sys

LOG = "/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2-chain.log"
BASE = {"N": 61000, "D": 62000, "T": 63000, "K": 65000, "X": 66000}
END = datetime.datetime(2026, 12, 3, 1, 55, 0)
REF_S, STEP_S = 57.0, 3.0


def run_seconds(cell):
    run = "%s__Y__p%d" % (cell, BASE[cell] + 991)
    start = end = None
    seen = False
    for line in open(LOG, errors="replace"):
        m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)Z start %s " % re.escape(run), line)
        if m:
            start, seen = m.group(1), True
        m = re.match(r"=== L2 chain \S+ finished (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)Z", line)
        if m and seen and end is None:
            end = m.group(1)
            seen = False
    if not start or not end:
        raise SystemExit("no start line or no end line for %s in the chain log" % run)
    f = lambda s: datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S")
    return (f(end) - f(start)).total_seconds() + STEP_S


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    h, m, s = (int(x) for x in sys.argv[1].split(":"))
    start = datetime.datetime(2026, 12, 3, h, m, s)
    cells = sys.argv[2].split()
    secs = {c: run_seconds(c) for c in cells}
    print("run time of one run, s: " + ", ".join("%s %.0f" % (c, secs[c]) for c in cells) + ", reference run %.0f" % REF_S)
    options = [(6, cells), (5, cells), (4, cells), (4, [c for c in cells if c != "D"])]
    chosen = None
    for pairs, cs in options:
        total = 2 * pairs * sum(secs[c] for c in cs) + 6 * REF_S
        end = start + datetime.timedelta(seconds=total)
        ok = end <= END
        print("%d pairs of %s: %d runs, est. %.1f min, est. end %s UTC: %s" % (
            pairs, " ".join(cs), 2 * pairs * len(cs) + 6, total / 60.0, end.strftime("%H:%M:%S"), "fits" if ok else "does not fit"))
        if ok and chosen is None:
            chosen = (pairs, cs)
    if chosen:
        print("CHOSEN by the rule: %d pairs, cells \"%s\"" % (chosen[0], " ".join(chosen[1])))
    else:
        print("CHOSEN by the rule: none of the four lists fits")


if __name__ == "__main__":
    main()
