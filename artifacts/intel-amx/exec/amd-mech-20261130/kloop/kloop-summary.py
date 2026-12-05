#!/usr/bin/env python3
"""amd-mech-20261130, step 3: read-out of one scan of the test program attn-kloop.

Words: attn-kloop = the stand-alone copy of the dot-product loop of tron's attention kernel (attn-kloop.cpp).
Visit = the work on one KV page (64 key rows). Point = one measurement at one offset. Offset = the start address of
the score array s_pages modulo 4,096. Repeat = one pass over all offsets.

Input: the output of attn-kloop (lines "P <thread> <rep> <s_off> <q_off> <visits> <ns per visit> <ticks> <checksum>").
Output per offset: the median over the repeats in ns per visit, the spread of the repeats (largest minus smallest, in
percent of the median), and the difference to the reference in percent. The reference is the median of the offsets
of --fast (default: 768 to 3840, the fast range of the kernel in tron for 16 rows).

The check of step 3 of muse-glimmer/status/PR5666-root-cause.md, fixed in the plan before any run, is printed at the
end for a scan of 16 rows:
  (a) every offset of --slow (default 0 to 640) is at least 1 % slower than the reference, and
  (b) the repeats of every point differ by less than 0.3 % of its median.
The script decides nothing else.

With --mean-threads a point is the mean over all threads of the run (a run with many threads prints one line per
thread and point). With --thread N only thread N is read. Without both, every line counts as its own repeat.

Usage: kloop-summary.py FILE [--slow 0:640] [--fast 768:3840] [--thread N | --mean-threads] [--json FILE]
"""
import collections
import json
import statistics
import sys


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    path = argv[0]
    slow_lo, slow_hi = (int(x) for x in opt("--slow", "0:640").split(":"))
    fast_lo, fast_hi = (int(x) for x in opt("--fast", "768:3840").split(":"))
    thread = opt("--thread")
    head, per = [], collections.defaultdict(list)
    by_point = collections.defaultdict(list)     # (repeat, offset) -> values of the threads
    for line in open(path):
        if line.startswith("#"):
            head.append(line.rstrip("\n"))
        elif line.startswith("P "):
            p = line.split()
            if "--mean-threads" in argv:
                by_point[(int(p[2]), int(p[3]))].append(float(p[6]))
            elif thread is None or p[1] == thread:
                per[int(p[3])].append(float(p[6]))
    for (rep_no, off), values in sorted(by_point.items()):
        per[off].append(statistics.mean(values))
    if by_point:
        print("mean over %d threads per point" % max(len(v) for v in by_point.values()))
    if not per:
        sys.exit("no point line in " + path)
    for h in head[:5]:
        print(h[:230])
    offs = sorted(per)
    med = {o: statistics.median(per[o]) for o in offs}
    spread = {o: 100.0 * (max(per[o]) - min(per[o])) / med[o] for o in offs}
    fast = [med[o] for o in offs if fast_lo <= o <= fast_hi]
    ref = statistics.median(fast) if fast else statistics.median(med.values())
    lo, hi = min(med.values()), max(med.values())
    print("reference: the median of the offsets %d to %d = %.1f ns per visit; repeats per offset: %d" % (
        fast_lo, fast_hi, ref, min(len(v) for v in per.values())))
    print("%7s %12s %9s %10s  %s" % ("offset", "ns per visit", "vs ref", "repeats +-", "bar from the fastest to the slowest offset"))
    rows = {}
    for o in offs:
        d = 100.0 * (med[o] - ref) / ref
        bar = "#" * (1 + int(round(40.0 * (med[o] - lo) / (hi - lo)))) if hi > lo else "#"
        print("%7d %12.1f %+8.2f%% %9.2f%%  %s" % (o, med[o], d, spread[o], bar))
        rows[o] = {"ns_per_visit": med[o], "vs_ref_percent": d, "repeat_spread_percent": spread[o], "values": per[o]}
    slow = [o for o in offs if slow_lo <= o <= slow_hi]
    out = {"file": path, "reference_ns": ref, "offsets": rows}
    if slow and fast:
        worst_slow = min(rows[o]["vs_ref_percent"] for o in slow)
        fast_span = (min(rows[o]["vs_ref_percent"] for o in offs if fast_lo <= o <= fast_hi),
                     max(rows[o]["vs_ref_percent"] for o in offs if fast_lo <= o <= fast_hi))
        worst_spread = max(spread.values())
        a = worst_slow >= 1.0
        b = worst_spread < 0.3
        print("check of step 3 (a): the offsets %d to %d are %+.2f %% to %+.2f %% against the reference; needed: each at least +1 %% -> %s" % (
            slow_lo, slow_hi, worst_slow, max(rows[o]["vs_ref_percent"] for o in slow), "holds" if a else "does NOT hold"))
        print("   the offsets %d to %d span %+.2f %% to %+.2f %% against the reference" % (fast_lo, fast_hi, fast_span[0], fast_span[1]))
        print("check of step 3 (b): the largest spread of the repeats of one point is %.2f %%; needed: below 0.3 %% -> %s" % (
            worst_spread, "holds" if b else "does NOT hold"))
        out["check"] = {"slow_at_least_1_percent": a, "repeats_below_0.3_percent": b, "worst_slow_percent": worst_slow,
                        "worst_repeat_spread_percent": worst_spread}
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
