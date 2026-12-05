#!/usr/bin/env python3
"""pr5022-amxoff-ab-20261126: paired differences of the comparisons in summary.json, with their 95 % intervals.

Words: arm = one build with one setting (x, a, b, y, and c = build b with AMX on). Pass = one repetition, in which
every arm of a cell ran once. Paired difference = (rate of the second arm - rate of the first arm) / rate of the
first arm, inside one pass, in percent. Interval = the 95 % confidence interval of the mean paired difference:
mean +- t * sd / sqrt(n), with Student's t for n - 1 degrees of freedom (3.182 for n = 4).

The test had a fixed 4 passes, so the 95 % interval is the one to read for it. The last column applies the decision
rule of status/debug-amd-regression.md (section 4.7) to the same values as an example. That rule may look twice
(after 4 and after 8 passes), so each look uses a 97.5 % interval (t = 4.1765 for n = 4, from two-look-coverage.py).

The script reads only. It uses the decode rate per user (tps_user) of the complete runs, as collect.py stored them.

Usage: python3 -B paired-intervals.py [summary.json]
"""
import json
import math
import statistics as st
import sys
from pathlib import Path

SUMMARY = Path(sys.argv[1] if len(sys.argv) > 1 else
               "/home/jhan/workspace/intel-AMX/exec/results/pr5022-amxoff-ab-20261126/summary.json")
T95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 7: 2.447, 8: 2.365}
T975 = {4: 4.1765, 8: 2.8412}
ROWS = (("glm-tp4-rng", "y_x_tps_user", "Muse Glimmer, build y against build x"),
        ("glm-tp4-rng", "a_x_tps_user", "Muse Glimmer, build a against build x"),
        ("glm-tp4-rng", "b_a_tps_user", "Muse Glimmer, build b against build a (second chain)"),
        ("glm-tp4", "b_a_tps_user", "Muse Glimmer, build b against build a (first chain)"),
        ("glm-tp4-rng", "y_b_tps_user", "Muse Glimmer, build y against build b"),
        ("glm-tp4", "c_b_tps_user", "Muse Glimmer, build b with AMX on against AMX disabled"),
        ("l8b-tp4-cpu-hp64-rng", "y_x_tps_user", "llama-3.1-8b, build y against build x"),
        ("l8b-tp4-cpu-hp64", "b_a_tps_user", "llama-3.1-8b, build b against build a"))


def main():
    cells = json.loads(SUMMARY.read_text())["cells"]
    for cell, key, label in ROWS:
        m = cells[cell]["compare"][key]
        second, first = key.split("_")[:2]
        d = [100.0 * (b - a) / a for a, b in zip(m[first], m[second])]
        n, mean, sd = len(d), st.fmean(d), st.stdev(d)
        half = T95[n] * sd / math.sqrt(n)
        look = T975[n] * sd / math.sqrt(n)
        print("%-58s n %d  differences %s %%  mean %+.2f %%  sd %.2f %%  interval %+.2f %% to %+.2f %%  (half-width %.2f %%)"
              "  first of two looks %+.2f %% to %+.2f %%  (half-width %.2f %%)"
              % (label, n, " ".join("%+.2f" % x for x in d), mean, sd, mean - half, mean + half, half,
                 mean - look, mean + look, look))


main()
