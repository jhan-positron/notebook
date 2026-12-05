#!/usr/bin/env python3
"""K-row reads of tron's dot-product loop per CPU half, from the sample lists of the capture on andoria-07.
usage: kcap_by_half.py --binary RINZLER --l2 DIR --slow RUN,RUN --fast RUN,RUN
Why: the lab program kvmini4 shows the offset effect on the second half of the CPUs of a socket only (24 threads).
This read-out asks the same of tron itself. Half A = CPUs 0-47 (engine 0) or 96-143 (engine 1); half B = CPUs 48-95
or 144-191. A hyper-thread sibling (CPU number + 192) counts for the half of its core.
Per side, engine and half it prints: K-row read samples, the share that missed the first-level data cache, the mean
wait of a read (cycles; the field 'lat' of a sample), and the share of all samples of the worker threads that lie
in the dot-product loop (from the cycle-based lists, a measure of the time share of the loop)."""
import sys, os, gzip, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kcap_readout as K

def opt(name, default=None):
    a = sys.argv[1:]
    return a[a.index(name) + 1] if name in a else default

def half(cpu):
    core = cpu % 192
    return "A" if (core % 96) < 48 else "B"

def main():
    binary, l2 = opt("--binary"), opt("--l2")
    sides = {"slow": opt("--slow", "").split(","), "fast": opt("--fast", "").split(",")}
    info, table, found = K.classes(binary)
    k0, k1 = info["kernel_off"]; b0, b1 = info["block_off"]
    IX = K.IX
    acc = collections.defaultdict(lambda: collections.Counter())
    cyc = collections.defaultdict(lambda: collections.Counter())
    cpus = collections.defaultdict(set)
    for side, runs in sides.items():
        for run in runs:
            for eng in ("0-2", "1-2"):
                p = os.path.join(l2, "logs", "%s.%s.ibsop.tsv.gz" % (run, eng))
                with gzip.open(p, "rt") as fh:
                    fh.readline()
                    for line in fh:
                        f = line.rstrip("\n").split("\t")
                        hit = table.get(f[3])
                        if hit is None or hit[0] != "k":
                            continue
                        if f[IX["ld"]] != "1" or int(f[IX["addr"]], 16) == 0:
                            continue
                        cpu = int(f[1]); h = half(cpu)
                        key = (side, run, eng, h)
                        a = acc[key]
                        a["n"] += 1
                        cpus[(eng, h)].add(cpu)
                        if f[IX["dcmiss"]] == "1":
                            a["miss"] += 1
                            a["lat"] += int(f[IX["lat"]])
                            if f[IX["l2miss"]] == "1":
                                a["l2miss"] += 1
                p = os.path.join(l2, "logs", "%s.%s.ibscyc.tsv.gz" % (run, eng))
                if os.path.exists(p):
                    with gzip.open(p, "rt") as fh:
                        fh.readline()
                        for line in fh:
                            f = line.split("\t", 4)
                            h = half(int(f[1]))
                            c = cyc[(side, run, eng, h)]
                            c["all"] += 1
                            if f[3] == "-":
                                continue
                            o = int(f[3], 16)
                            if k0 <= o < k1:
                                c["kernel"] += 1
                                if b0 <= o <= b1:
                                    c["loop"] += 1
    print("program %s" % binary)
    for (eng, h), s in sorted(cpus.items()):
        print("engine %s half %s: %d CPUs with K-row samples, %d to %d" % (eng, h, len(s), min(s), max(s)))
    print()
    print("%-5s %-12s %-4s %-4s %9s %8s %9s %10s %12s %12s" % ("side", "run", "eng", "half", "K reads", "L1 miss", "L2 miss", "wait/read", "loop share", "kernel share"))
    for key in sorted(acc):
        a = acc[key]; c = cyc.get(key, {})
        print("%-5s %-12s %-4s %-4s %9d %7.2f%% %8.2f%% %10.2f %11.2f%% %11.2f%%" % (
            key[0], key[1], key[2], key[3], a["n"], 100.0 * a["miss"] / a["n"], 100.0 * a["l2miss"] / a["n"], a["lat"] / a["n"],
            100.0 * c.get("loop", 0) / max(1, c.get("all", 0)), 100.0 * c.get("kernel", 0) / max(1, c.get("all", 0))))
    print()
    print("pooled over the runs of a side:")
    pool = collections.defaultdict(collections.Counter); pc = collections.defaultdict(collections.Counter)
    for key, a in acc.items():
        pool[(key[0], key[2], key[3])].update(a)
    for key, c in cyc.items():
        pc[(key[0], key[2], key[3])].update(c)
    for eng in ("0-2", "1-2"):
        for h in ("A", "B"):
            s, f = pool[("slow", eng, h)], pool[("fast", eng, h)]
            cs, cf = pc[("slow", eng, h)], pc[("fast", eng, h)]
            if not s["n"] or not f["n"]:
                continue
            print("engine %s half %s: L1 miss %.2f %% (slow, %d reads) against %.2f %% (fast, %d reads); wait per read %.2f against %.2f cycles; "
                  "loop share of the samples %.2f %% against %.2f %%" % (
                      eng, h, 100.0 * s["miss"] / s["n"], s["n"], 100.0 * f["miss"] / f["n"], f["n"], s["lat"] / s["n"], f["lat"] / f["n"],
                      100.0 * cs["loop"] / max(1, cs["all"]), 100.0 * cf["loop"] / max(1, cf["all"])))

if __name__ == "__main__":
    main()
