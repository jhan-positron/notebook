#!/usr/bin/env python3
"""amd-mech-20261130: read-out of a counter scan of the test program attn-kloop (one process per offset under perf stat).

Words: attn-kloop = the stand-alone copy of the dot-product loop of tron's attention kernel. Visit = the work on one
KV page (64 key rows). Offset = the start address of the score array s_pages modulo 4,096. perf stat = the Linux
tool that counts CPU events of one process. Work counter = the event bfloat_mac_flops (bf16 multiply-add
operations): 64 counts per dot-product instruction, so it gives the number of visits that ran.

Input: a file with blocks "## offset <n>", each followed by the point lines of attn-kloop ("P ...") and the lines of
perf stat -x, ("<count>,,<event>,<time>,<share>,..."). The counts cover the whole process, the set-up included.
Output per offset: every event as counts per visit (mean of the processes of that offset, and each value), and the
run time per visit. An event is marked "follows the kernel" when every offset from 0 to 640 lies above every offset
from 768 to 3840, or every one below.

Usage: perfscan-summary.py FILE [--json FILE]
"""
import collections
import json
import re
import statistics
import sys

FLOPS_PER_VISIT = 64 * 16 * 4 * 64    # 64 key rows x 16 passes x 4 dot-product instructions x 64 counts


def main():
    path = sys.argv[1]
    counts = collections.defaultdict(lambda: collections.defaultdict(list))   # event -> offset -> [per visit]
    times = collections.defaultdict(list)
    off, block = None, {}

    def close():
        if off is None or "bfloat_mac_flops" not in block:
            return
        visits = block["bfloat_mac_flops"] / FLOPS_PER_VISIT
        for ev, n in block.items():
            if ev != "bfloat_mac_flops":
                counts[ev][off].append(n / visits)
    for line in open(path):
        m = re.match(r"## (?:group \S+ )?offset (\d+)", line)
        if m:
            close()
            off, block = int(m.group(1)), {}
        elif line.startswith("P "):
            times[off].append(float(line.split()[6]))
        elif off is not None and re.match(r"^\d+,", line):
            q = line.split(",")
            if float(q[4]) != 100.0:
                print("offset %d: event %s was counted %s %% of the time; the block is left out" % (off, q[2], q[4]))
                block = {}
                continue
            block[q[2]] = int(q[0])
    close()
    offs = sorted(times)
    out = {"file": path, "events": {}, "ns_per_visit": {o: statistics.mean(times[o]) for o in offs}}
    print("offsets: %d, processes per offset: %d to %d" % (len(offs), min(len(v) for v in times.values()), max(len(v) for v in times.values())))
    events = sorted(counts)
    print("%7s %10s  %s" % ("offset", "ns/visit", "  ".join("%22s" % e for e in events)))
    for o in offs:
        cells = []
        for e in events:
            v = counts[e].get(o, [])
            cells.append("%8.2f (%s)" % (statistics.mean(v), " ".join("%.2f" % x for x in v)) if v else "-")
        print("%7d %10.1f  %s" % (o, statistics.mean(times[o]), "  ".join("%22s" % c for c in cells)))
    for e in events:
        slow = [x for o in offs if o <= 640 for x in counts[e].get(o, [])]
        fast = [x for o in offs if 768 <= o <= 3840 for x in counts[e].get(o, [])]
        allv = [statistics.mean(counts[e][o]) for o in offs if counts[e].get(o)]
        verdict = "no"
        if slow and fast and (min(slow) > max(fast) or max(slow) < min(fast)):
            verdict = "yes"
        print("%s: offsets 0 to 640: %.2f to %.2f per visit; offsets 768 to 3840: %.2f to %.2f; span over all offsets %.1f %% of the mean; every value of one range beyond every value of the other: %s" % (
            e, min(slow), max(slow), min(fast), max(fast), 100 * (max(allv) - min(allv)) / statistics.mean(allv), verdict))
        out["events"][e] = {str(o): counts[e][o] for o in offs}
    if "--json" in sys.argv:
        json.dump(out, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)


if __name__ == "__main__":
    main()
