#!/usr/bin/env python3
"""amd-mech-20261130: how one engine of tron was set up in a stored run, for the comparison of two machines.

Words: tron = the inference program under test. rinzler = its production server. Engine = one server process of
rinzler with its FPGA cards. Worker thread = a thread of the engine whose name ends in "-worker" (the thread pool
that computes attention on the CPU). Attention workers = the workers that took part in the attention jobs of the
decode steps (fields n_attn_workers_min and n_attn_workers_max of tron's own statistics, section
decode_like_forwards). Tick rate = the rate of the CPU time stamp counter that the engine log reports.

For every engine of one run it prints: the worker threads, the CPUs they ran on, how many different CPU cores
these are (two CPUs with the same remainder modulo --smt-step are the two threads of one core), how many groups of
--l3-cpus CPUs they cover (CPUs of one group share a third-level cache), the attention workers of the decode steps,
the tick rate, and the memory policy line of the engine log. It reads stored files only.

Usage: engine-facts.py --l2 DIR --run G__E__p9201 --smt-step 192 --l3-cpus 8
       (andoria-b1a3: --smt-step 192 --l3-cpus 8.  delphi-3b35: --smt-step 144 --l3-cpus 72)
"""
import glob
import json
import os
import re
import sys


def ranges(cpus):
    cpus, out, s, p = sorted(cpus), [], None, None
    for c in cpus:
        if s is None:
            s = p = c
        elif c == p + 1:
            p = c
        else:
            out.append((s, p))
            s = p = c
    if s is not None:
        out.append((s, p))
    return ",".join("%d-%d" % (a, b) if a != b else "%d" % a for a, b in out)


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2, run = opt("--l2"), opt("--run")
    smt, l3 = int(opt("--smt-step")), int(opt("--l3-cpus"))
    head = open(os.path.join(l2, run + ".txt")).readline().strip()
    print(head)
    for f in sorted(glob.glob(os.path.join(l2, "logs", run + ".*.threads"))):
        inst = f.split(".")[-2]
        cpus, n = [], 0
        for line in open(f):
            m = re.match(r"\s*(\d+)\s+(\S+)\s+last_cpu=(\d+)", line)
            if m and m.group(2).endswith("-worker"):
                n += int(m.group(1))
                cpus.append(int(m.group(3)))
        cores = set(c % smt for c in cpus)
        groups = {}
        for c in set(cpus):
            groups.setdefault((c % smt) // l3, []).append(c)
        sizes = sorted(len(v) for v in groups.values())
        print("engine %s: %d worker threads on %d CPUs (%s), %d different cores, %d third-level cache group(s) with %d to %d workers each"
              % (inst, n, len(set(cpus)), ranges(set(cpus)), len(cores), len(groups), sizes[0], sizes[-1]))
        sec = None
        for line in open(f.replace(".threads", ".attnstats")):
            if line.startswith("== "):
                sec = line.strip().rsplit("/", 1)[-1]
            elif sec == "decode_like_forwards" and line.startswith("{"):
                j = json.loads(line)
                print("engine %s: attention workers in the decode steps: %d to %d" % (inst, j["n_attn_workers_min"], j["n_attn_workers_max"]))
        for line in open(f.replace(".threads", ".log")):
            if "TSC frequency stable" in line or "Memory allocation policy" in line:
                print("engine %s: %s" % (inst, line.split("] ", 2)[-1].strip()))


if __name__ == "__main__":
    main()
