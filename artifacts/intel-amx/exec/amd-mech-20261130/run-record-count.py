#!/usr/bin/env python3
"""amd-mech-20261130: count the run records of a run folder and read the CPU use that each run sampled before it started.

Words: a run record is the file <cell>__<arm>__p<pass>.txt that the run script l2-run.sh writes for one run. Its first
line starts with "### run=" and holds the start time. Its line "load: " holds the CPU use that the script sampled before
the run started the engines: busy_all (all CPUs of the machine), busy_node0 and busy_node1 (the CPUs of each socket),
and foreign_max (the largest process of another account, in percent of one CPU, with its name when the value is above 0).
Arm = the build or the nightly file that a run tested.

The script counts every run record, with or without a process name behind foreign_max. A count that asks for the name
skips the records with "foreign_max=0.0%".

Usage: run-record-count.py LABEL=FOLDER [LABEL=FOLDER ...]
"""
import collections
import glob
import os
import re
import sys


def scan(label, folder):
    recs = sorted(glob.glob(os.path.join(folder, "*__p*.txt")))
    times, arms, busy, foreign, named, no_load, ok = [], collections.Counter(), collections.defaultdict(list), [], 0, 0, 0
    for f in recs:
        head, load, run_ok = None, None, False
        for ln in open(f, errors="replace"):
            if head is None and ln.startswith("### run="):
                head = ln
            elif load is None and ln.startswith("load: "):
                load = ln
            elif ln.startswith("RUN-OK"):
                run_ok = True
        ok += run_ok
        arms[os.path.basename(f).split("__")[1]] += 1
        t = re.search(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)", head or "")
        if t:
            times.append(t.group(1))
        if load is None:
            no_load += 1
            continue
        for key, val in re.findall(r"(busy_\w+)=([0-9.]+)%", load):
            busy[key].append(float(val))
        m = re.search(r"foreign_max=([0-9.]+)%(\(([^)]*)\))?", load)
        foreign.append((float(m.group(1)), m.group(3) or "no name"))
        named += 1 if m.group(2) else 0
    print("%s: %s" % (label, folder))
    print("  run records: %d, with the line RUN-OK: %d, start times %s to %s" % (len(recs), ok, min(times), max(times)))
    print("  arms: %d (%s)" % (len(arms), " ".join("%s=%d" % kv for kv in sorted(arms.items()))))
    print("  load line before the run: %d records have one, %d have none" % (len(recs) - no_load, no_load))
    print("  the load line names a process of another account in %d records, and it has foreign_max=0.0%% without a name in %d"
          % (named, len(foreign) - named))
    for key in ("busy_all", "busy_node0", "busy_node1"):
        v = sorted(busy[key])
        print("  %-10s before a run, %d records: min %.2f %%, median %.2f %%, max %.2f %%" % (key, len(v), v[0], v[len(v) // 2], v[-1]))
    print("  largest process of another account before a run: %.1f %% of one CPU (%s)" % max(foreign))


def main():
    for arg in sys.argv[1:]:
        label, folder = arg.split("=", 1)
        scan(label, folder)


if __name__ == "__main__":
    main()
