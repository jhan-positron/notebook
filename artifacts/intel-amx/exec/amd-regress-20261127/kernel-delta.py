#!/usr/bin/env python3
"""amd-regress-20261127: the kernel counters of a run (file <run>.kernel of l2-run.sh): after minus before.

Words: the file holds two snapshots, one before and one after the load: lines of /proc/vmstat (page faults, the
automatic NUMA balancing) and of /proc/interrupts (interrupts per CPU: LOC = timer, RES = rescheduling, CAL =
function calls from another CPU, TLB = TLB shootdowns). CPU = one hardware thread.

Output: the differences of the vmstat lines, and for every interrupt kind the sum over all CPUs and over the worker
CPUs of the two engines (the CPUs 1 to 95 and 97 to 191 without the driver and server CPUs are close enough: the
script takes all CPUs below 192, the first hardware thread of every core).

Usage: kernel-delta.py FILE.kernel...   (prints one block per file; --json FILE stores them)
"""
import json
import re
import sys


def parse(path):
    snaps, cur = [], None
    for line in open(path):
        if line.startswith("### "):
            cur = {"t": line.split()[2], "vm": {}, "irq": {}}
            snaps.append(cur)
            continue
        if cur is None:
            continue
        m = re.match(r"^\s*([A-Z]{3}):\s+(.*)$", line)
        if m:
            nums = []
            for tok in m.group(2).split():
                if tok.isdigit():
                    nums.append(int(tok))
                else:
                    break
            cur["irq"][m.group(1)] = nums
        else:
            p = line.split()
            if len(p) == 2 and p[1].isdigit():
                cur["vm"][p[0]] = int(p[1])
    return snaps


def delta(path):
    s = parse(path)
    if len(s) < 2:
        return None
    a, b = s[0], s[-1]
    from datetime import datetime
    t = lambda x: datetime.strptime(x[:26], "%Y-%m-%dT%H:%M:%S.%f")
    secs = (t(b["t"]) - t(a["t"])).total_seconds()
    out = {"seconds": secs, "vm": {k: b["vm"][k] - a["vm"].get(k, 0) for k in b["vm"]}, "irq": {}}
    for k, vb in b["irq"].items():
        va = a["irq"].get(k, [0] * len(vb))
        d = [y - x for x, y in zip(va, vb)]
        out["irq"][k] = {"all": sum(d), "first_threads": sum(d[:192]), "max_cpu": max(d) if d else 0}
    return out


def main():
    argv = sys.argv[1:]
    js = argv[argv.index("--json") + 1] if "--json" in argv else None
    res = {}
    for path in [a for a in argv if not a.startswith("--") and a != js]:
        d = delta(path)
        if not d:
            continue
        res[path] = d
        vm = d["vm"]
        print("== %s (%.1f s)" % (path.split("/")[-1], d["seconds"]))
        print("   page faults %d (%.0f per s), major %d; NUMA balancing: pte updates %d, hint faults %d, pages migrated %d" % (
            vm.get("pgfault", 0), vm.get("pgfault", 0) / d["seconds"], vm.get("pgmajfault", 0), vm.get("numa_pte_updates", 0),
            vm.get("numa_hint_faults", 0), vm.get("numa_pages_migrated", 0)))
        print("   interrupts, all CPUs (per s): " + ", ".join("%s %d (%.0f)" % (k, v["all"], v["all"] / d["seconds"]) for k, v in d["irq"].items() if v["all"]))
    if js:
        json.dump(res, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
