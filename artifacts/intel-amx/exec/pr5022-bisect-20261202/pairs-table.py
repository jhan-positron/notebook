#!/usr/bin/env python3
"""pr5022-bisect-20261202: print the pairs of one analysis file (analyze.py --json) as a Markdown table.

Words: pair = two arms (builds with their environment) compared over the same passes. Paired difference = the
decode perf of the second arm minus that of the first arm inside one pass, in percent of the first arm. Interval =
the 97.5 % confidence interval of the mean paired difference. Verdict and sign read-out: see analyze.py.

Usage: pairs-table.py <analysis JSON file> [<first arm>:<second arm> ...]   (no pair given: all pairs of the file)
"""
import json
import statistics
import sys


def main():
    d = json.load(open(sys.argv[1]))["cells"]["G"]
    want = [a.replace(":", "_") for a in sys.argv[2:]] or sorted(d["pairs"])
    print("| Pair | Mean | 97.5 % interval | sd | Passes | Per pass | Verdict | Against 0 |")
    print("|---|---|---|---|---|---|---|---|")
    for k in want:
        r = d["pairs"][k]
        a, b = k.split("_")
        if "lo" not in r:
            print("| %s to %s | no interval | | | %d | | | |" % (a, b, r["n"]))
            continue
        print("| %s to %s | %+.2f %% | %+.2f to %+.2f | %.2f | %d | %s | \"%s\"%s | %s |" % (
            a, b, r["mean"], r["lo"], r["hi"], r["sd"], r["n"], "  ".join("%+.2f" % x for x in r["diffs"]),
            r["verdict"], " (both directions)" if r.get("two_sided") else "", r.get("sign", "")))
    print()
    print("Mean rates in tokens per second: " + ", ".join(
        "%s %.3f (%d passes)" % (arm, statistics.fmean(v.values()), len(v)) for arm, v in sorted(d["rates"].items())))


if __name__ == "__main__":
    main()
