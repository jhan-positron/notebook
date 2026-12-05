#!/usr/bin/env python3
"""Read-out of the counter runs of perf-kv.sh.

Every run counted one group of events for one setting (offset of S = Q = W) of kvhello. Every group holds the
work counter ls_dispatch.store_dispatch. This script divides every event by the work counter of its own run
(events per 1,000 stores), takes the mean of the two passes, and prints one line per event with the value of
every offset and the ratio to the reference offset. "sep" marks an event whose two values of an offset do not
overlap the two values of the reference offset.

The time of a visit comes from the program output of the same runs (ns per visit, all threads together).

usage: perf_kv_report.py DIR TAG LEVEL REF_OFFSET [--json OUT]
"""
import glob
import json
import os
import re
import sys
from collections import defaultdict

WORK = "ls_dispatch.store_dispatch:u"


def read_stat(path):
    out = {}
    for line in open(path):
        f = line.strip().split(",")
        if len(f) < 5 or not f[0] or f[0].startswith("#"):
            continue
        try:
            val = float(f[0])
        except ValueError:
            continue
        out[f[2]] = (val, float(f[4]) if f[4] else 0.0)
    return out


def read_visit_ns(path):
    hz = None
    ticks = visits = 0
    for line in open(path):
        if line.startswith("# tsc_hz="):
            hz = float(line.split("tsc_hz=")[1].split()[0])
        elif line.startswith("R "):
            f = line.split()
            visits += int(f[8])
            ticks += int(f[9]) + int(f[10]) + int(f[11])
    return ticks * 1e9 / hz / visits if hz and visits else float("nan")


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        return 2
    d, tag, level, ref = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
    out_json = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    val = defaultdict(lambda: defaultdict(list))   # event -> offset -> [per 1000 stores, one per pass]
    vis = defaultdict(list)
    work = defaultdict(list)
    bad = 0
    for path in sorted(glob.glob(os.path.join(d, "perf-%s-L%s-o*-g*-p*.stat" % (tag, level)))):
        m = re.search(r"-o(\d+)-(g\d+)-p(\d+)\.stat$", path)
        off = int(m.group(1))
        st = read_stat(path)
        if WORK not in st:
            bad += 1
            continue
        w = st[WORK][0]
        work[off].append(w)
        for ev, (v, run) in st.items():
            if run < 99.9:
                bad += 1
            if ev != WORK:
                val[ev][off].append(1000.0 * v / w)
        vis[off].append(read_visit_ns(path[:-5] + ".txt"))
    offs = sorted(vis)
    print("# %s level %s: %d runs, runs with a counter problem: %d" % (tag, level, sum(len(v) for v in vis.values()), bad))
    print("# stores per run (work counter): " + ", ".join("%d: %.4g (spread %.2f %%)" % (
        o, sum(work[o]) / len(work[o]), 100.0 * (max(work[o]) - min(work[o])) / (sum(work[o]) / len(work[o]))) for o in offs))
    print("%-58s %s  | ratio to offset %d" % ("events per 1,000 stores", " ".join("%12d" % o for o in offs), ref))
    res = {"tag": tag, "level": level, "ref": ref, "offsets": offs, "events": {}}
    mv = {o: sum(vis[o]) / len(vis[o]) for o in offs}
    print("%-58s %s  | %s" % ("visit time (ns, from the program)", " ".join("%12.1f" % mv[o] for o in offs),
                               " ".join("%6.3f" % (mv[o] / mv[ref]) for o in offs)))
    res["visit_ns"] = mv
    for ev in sorted(val):
        mean = {o: sum(val[ev][o]) / len(val[ev][o]) for o in offs if val[ev][o]}
        if ref not in mean:
            continue
        cells, ratios = [], []
        for o in offs:
            if o not in mean:
                cells.append("%12s" % "n/a")
                ratios.append("   n/a")
                continue
            cells.append("%12.4f" % mean[o])
            r = mean[o] / mean[ref] if mean[ref] else float("nan")
            sep = ""
            if o != ref and len(val[ev][o]) > 1 and len(val[ev][ref]) > 1:
                if min(val[ev][o]) > max(val[ev][ref]) or max(val[ev][o]) < min(val[ev][ref]):
                    sep = "*"
            ratios.append("%6.3f%s" % (r, sep or " "))
        print("%-58s %s  | %s" % (ev.replace(":u", ""), " ".join(cells), " ".join(ratios)))
        res["events"][ev] = {str(o): val[ev][o] for o in offs}
    print("# * = the two runs of this offset do not overlap the two runs of the reference offset")
    if out_json:
        json.dump(res, open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
