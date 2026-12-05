#!/usr/bin/env python3
"""Design review of the gate-off queue (2026-12-04): does the place of a run inside its pass change its rate?

Why: the arm order of a pass is a seeded shuffle (l2-chain.sh). For the planned arms "C D g o p l" the passes 601
to 604 put arm g at the places 1, 1, 6, 2 and arm o at the places 5, 4, 4, 6. If early runs of a pass were faster
or slower than late runs, the pair g to o would carry that difference.

Words: pass = every arm runs once. Arm = one build with its environment. Rate = decode perf of one run in tokens
per second (analysis-*.json of the record, key "rates"). Deviation = the rate of one run minus the mean rate of
its arm over the 4 passes of its queue, in percent of that mean.

Input: the stored counted runs of the six queues of the record (passes 101 to 508), and the arm orders from
l2-chain.log. Output: the mean deviation per place in the pass, and for the first run of each queue.
Usage: python3 -B position-check.py
"""
import json
import re
import statistics
from pathlib import Path

R = Path("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07")
QUEUES = [("endpoint", 101), ("search", 201), ("fixed", 301), ("same", 401), ("revert", 501), ("revert-copies2", 505)]
order = {}
for line in (R / "l2-chain.log").read_text().splitlines():
    m = re.match(r"\S+ pass (\d+) cell G arm order: (.*)$", line)
    if m and int(m.group(1)) < 9000:
        order[int(m.group(1))] = m.group(2).split()
by_place, by_third, first_runs, n_runs = {}, {}, [], 0
for name, first in QUEUES:
    rates = json.loads((R / ("analysis-%s.json" % name)).read_text())["cells"]["G"]["rates"]
    for arm, v in rates.items():
        ps = [p for p in range(first, first + 4) if str(p) in v]
        if len(ps) != 4:
            continue
        mean = statistics.fmean(v[str(p)] for p in ps)
        for p in ps:
            if arm not in order.get(p, []):
                continue
            place, n = order[p].index(arm) + 1, len(order[p])
            dev = 100.0 * (v[str(p)] / mean - 1.0)
            by_place.setdefault(place, []).append(dev)
            by_third.setdefault(min(2, (place - 1) * 3 // n), []).append(dev)
            n_runs += 1
            if p == first and place == 1:
                first_runs.append((name, arm, dev))
print("counted runs used: %d (6 queues, passes 101 to 508)" % n_runs)
for place in sorted(by_place):
    d = by_place[place]
    print("place %d in the pass: %3d runs, mean deviation %+.3f %%, sd %.3f" % (place, len(d), statistics.fmean(d), statistics.stdev(d) if len(d) > 1 else 0))
for k, label in ((0, "first third of a pass"), (1, "middle third"), (2, "last third")):
    d = by_third[k]
    se = statistics.stdev(d) / len(d) ** 0.5
    print("%-22s: %3d runs, mean deviation %+.3f %% (standard error %.3f)" % (label, len(d), statistics.fmean(d), se))
print("first run of each queue: " + "; ".join("%s arm %s %+.2f %%" % x for x in first_runs))
