#!/usr/bin/env python3
"""amd-regress-20261127: the threads of an engine in one profile: CPU cycles, instructions and CPUs per thread.

Words: tron = the inference program under test. Engine = one rinzler process. Profile = the sample list that
l2-run.sh writes with PERF (<run>.<engine>.perf.ips.gz), here with the thread name, the thread id and the CPU of
every sample. Forward pass = one decode step. The thread of the forward pass has no fixed name ("rinzler" or
"work_queue"): it is taken as the busiest thread that is neither a pool worker nor a driver thread (TX, RX).

Output: one line per thread group (pool workers, TX, RX, forward thread, other threads) with cycles and instructions
per forward pass, and for the forward thread the CPUs that it ran on with their share of its samples.

Usage: perf-threads.py --l2 DIR RUN... [--round 1] [--seconds 15] [--json FILE]
"""
import collections
import glob
import gzip
import json
import os
import re
import statistics
import sys

LINE = re.compile(r"^\s*(?P<comm>.+?)\s+(?P<tid>\d+)\s+(?:\[(?P<cpu>\d+)\]\s+)?(?P<period>\d+)\s+(?P<event>\S+?):\s+(?P<ip>[0-9a-f]+)\s+\(")


def group_of(comm):
    c = comm.strip()
    if c.endswith("worker") and c != "fuse_worker":
        return "pool workers"
    if re.search(r"TX-", c):
        return "driver TX"
    if re.search(r"RX-", c):
        return "driver RX"
    return None


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2 = opt("--l2")
    rnd, seconds = int(opt("--round", "1")), float(opt("--seconds", "15"))
    skip = {l2, opt("--json"), opt("--round"), opt("--seconds")}
    runs = [a for a in argv if not a.startswith("--") and a not in skip]
    out = []
    for run in runs:
        reqs = json.load(open(os.path.join(l2, run + ".json")))["requests"]
        engines = sorted(set(r["engine"] for r in reqs))
        for k, f in enumerate(sorted(glob.glob(os.path.join(l2, "logs", run + ".*.perf.ips.gz")))):
            rate = statistics.fmean(r["tps_all_tokens"] for r in reqs if r["engine"] == engines[k] and r["round"] == rnd)
            passes = rate * seconds
            cyc, ins = collections.Counter(), collections.Counter()
            cpus = collections.defaultdict(collections.Counter)
            names = {}
            with gzip.open(f, "rt", errors="replace") as fh:
                for line in fh:
                    m = LINE.match(line)
                    if not m:
                        continue
                    tid = m.group("tid")
                    names[tid] = m.group("comm").strip()
                    p = int(m.group("period"))
                    if m.group("event").startswith("cycles"):
                        cyc[tid] += p
                        if m.group("cpu") is not None:
                            cpus[tid][int(m.group("cpu"))] += 1
                    else:
                        ins[tid] += p
            groups = collections.defaultdict(lambda: [0, 0, 0])
            others = [t for t in cyc if group_of(names[t]) is None]
            fwd = max(others, key=lambda t: cyc[t]) if others else None
            for t in cyc:
                g = group_of(names[t]) or ("forward thread" if t == fwd else "other threads")
                groups[g][0] += cyc[t]
                groups[g][1] += ins[t]
                groups[g][2] += 1
            rec = {"file": os.path.basename(f), "rate": rate, "groups": {g: {"mcycles_per_pass": v[0] / passes / 1e6,
                   "minstr_per_pass": v[1] / passes / 1e6, "threads": v[2]} for g, v in groups.items()}}
            if fwd:
                tot = sum(cpus[fwd].values()) or 1
                rec["forward"] = {"name": names[fwd], "tid": fwd, "cpus": {str(c): n / tot for c, n in cpus[fwd].most_common()}}
            out.append(rec)
            print("== %s: rate %.2f TPS in the profiled round" % (rec["file"], rate))
            for g in ("forward thread", "pool workers", "driver TX", "driver RX", "other threads"):
                if g in rec["groups"]:
                    v = rec["groups"][g]
                    print("   %-15s %3d threads  %8.2f million cycles per pass  %8.2f million instructions per pass" % (
                        g, v["threads"], v["mcycles_per_pass"], v["minstr_per_pass"]))
            if fwd:
                print("   forward thread is \"%s\" (tid %s); CPUs of its samples: %s" % (
                    names[fwd], fwd, ", ".join("%s: %.0f %%" % (c, 100 * s) for c, s in list(rec["forward"]["cpus"].items())[:8]) or "not recorded"))
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
