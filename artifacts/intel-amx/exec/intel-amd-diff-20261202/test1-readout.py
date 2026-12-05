#!/usr/bin/env python3
"""intel-amd-diff-20261202: read-out of test 1 of the plan muse-glimmer/status/PR5666-intel-amd-difference.md.

Words: tron = the inference program under test. Engine = one server process of tron with its 4 FPGA cards. The
statistics files name the engine of the first CPU socket 0-2 and the engine of the second socket 1-2. Cell G =
Muse Glimmer 30B, 2 engines, 8 users. Cell H = the first engine of cell G alone, 4 users. Arm E = the probe build
with array offsets that can be set. Side A = both work arrays at offset 512. Side B = both at 2304. Pair = one run of
side A and one run of side B, one directly after the other. Layer time = the time of one software-attention layer in
microseconds (us), from tron's own timers (the pilot calculation of b1a3/scan-summary.py). Reference run = a run of
nightly file x or y at its default setting. T = the limit, 2.6 us.

The rule of test 1 (section 5.3 of the plan, fixed before the runs):
  quantity   the layer time of engine 0-2 alone, in both parts
  part C     the control: cell G, runs G__E__p<41000 + 2k - 1> (side A) and p<41000 + 2k> (side B) for pair k
  part O     one engine: cell H, runs H__E__p<42000 + 2k - 1> (side A) and p<42000 + 2k> (side B) for pair k
  sets       set s holds the pairs 4s - 3 to 4s. Its reference runs are the passes 41900 + 10s + r (cell G) and
             42900 + 10s + r (cell H) of the arms x and y, for r = 1, 2, 3.
  interval   mean +- f x sd of the pair differences A - B, with f = the 0.9875 quantile of Student's t with n - 1
             degrees of freedom over the square root of n. That is 0.6225 for 16 pairs. For 4 and 8 pairs the script
             uses the rounded factors 2.09 and 1.00 of b1a3/pilot-compare.py, so that it reproduces the stored files.
  verdict    "differs, side A is slower" (whole interval above +T), "differs, side A is faster" (whole interval
             below -T), "same" (whole interval inside +-T), "open" (every other case)
  one read   the verdict of a part counts only with 16 complete pairs from 4 sets that are not noisy
  noisy set  the three reference runs of one nightly file in one cell span more than T. Its pairs are not used.
Every other block of the output is an exploring read-out. It decides nothing.

Usage: test1-readout.py [--sets "1 2 3 4"] [--json FILE]     the read-out of test 1 from the given sets
       test1-readout.py --check-stored                       the same functions on the stored 8 pairs of build E
                                                             (passes 9201 to 9208 and 9217 to 9224)
"""
import importlib.util
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MECH = os.path.join(HERE, "..", "amd-mech-20261130")
L2 = os.path.join(HERE, "..", "results", "amd-mech-20261130", "andoria-b1a3", "l2")
T = 2.6
ROUNDED = {4: 2.09, 8: 1.00}          # the factors of b1a3/pilot-compare.py
JOIN = "join wait per job, ticks"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


JW = module("join_wait_pairs", os.path.join(MECH, "join-wait-pairs.py"))
PILOT = JW.PILOT_TIME


def t_quantile(p, v):
    """Quantile of Student's t with v degrees of freedom: Simpson integration of the density, then bisection."""
    c = math.gamma((v + 1) / 2) / (math.sqrt(v * math.pi) * math.gamma(v / 2))
    pdf = lambda x: c * (1 + x * x / v) ** (-(v + 1) / 2)

    def cdf(x, steps=20000):
        h = x / steps
        s = pdf(0) + pdf(x) + sum((4 if i % 2 else 2) * pdf(i * h) for i in range(1, steps))
        return 0.5 + s * h / 3
    lo, hi = 0.0, 60.0
    for _ in range(70):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) < p else (lo, mid)
    return (lo + hi) / 2


def factor(n):
    return ROUNDED[n] if n in ROUNDED else round(t_quantile(0.9875, n - 1) / math.sqrt(n), 4)


def verdict_of(lo, hi):
    if lo > T:
        return "differs, side A is slower"
    if hi < -T:
        return "differs, side A is faster"
    if -T < lo and hi < T:
        return "same"
    return "open"


def value(cell, arm, p, engine, key=PILOT):
    """One quantity of one run (software-attention layers). engine None = the mean of the engines of the run."""
    return JW.totals(L2, cell, arm, p, "sw", engine)[key]


def interval(d):
    n = len(d)
    m, sd = statistics.fmean(d), statistics.stdev(d)
    f = factor(n)
    return {"n": n, "mean": m, "sd": sd, "factor": f, "lo": m - f * sd, "hi": m + f * sd}


def compare(title, cell, pairs, engine, key=PILOT, unit="us", rule=False, arm="E"):
    """pairs: list of (pass of side A, pass of side B). Prints the pairs and returns the summary."""
    a = [value(cell, arm, pa, engine, key) for pa, _ in pairs]
    b = [value(cell, arm, pb, engine, key) for _, pb in pairs]
    d = [x - y for x, y in zip(a, b)]
    r = interval(d)
    r.update(title=title, cell=cell, engine=engine or "all engines", a=a, b=b, d=d, mean_a=statistics.fmean(a), mean_b=statistics.fmean(b))
    digits = 2 if unit == "us" else 0
    print("%s  (cell %s, %s, %d pairs)" % (title, cell, r["engine"], r["n"]))
    print("    side A %s" % " ".join("%.*f" % (digits, x) for x in a))
    print("    side B %s" % " ".join("%.*f" % (digits, x) for x in b))
    print("    A - B  %s" % " ".join("%+.*f" % (digits, x) for x in d))
    print("    mean of side A %.*f %s, of side B %.*f %s" % (digits + 1, r["mean_a"], unit, digits + 1, r["mean_b"], unit))
    print("    A - B: mean %+.3f %s (%+.2f %% of side B), sd %.3f %s, interval %+.3f to %+.3f %s (factor %.4f)"
          % (r["mean"], unit, 100 * r["mean"] / r["mean_b"], r["sd"], unit, r["lo"], r["hi"], unit, r["factor"]))
    if rule:
        r["verdict"] = verdict_of(r["lo"], r["hi"])
        print("    VERDICT against T = %.1f us: %s" % (T, r["verdict"]))
    return r


def check_stored():
    """The stored 8 pairs of build E in cell G. Expected (join-wait file of 2026-12-02, sixth version): engine 0-2
    +4.427 us, interval +2.635 to +6.220 us. Engine 1-2 +6.369 us, +3.036 to +9.702 us. Both engines +5.398 us,
    +3.527 to +7.269 us (the stored verdict file v1-G-8pairs)."""
    pairs = [(9201 + 2 * i, 9202 + 2 * i) for i in range(4)] + [(9217 + 2 * i, 9218 + 2 * i) for i in range(4)]
    print("check on stored runs: the 8 pairs of build E, cell G, read %s" % os.popen("date -u +%FT%TZ").read().strip())
    for engine in ("0-2", "1-2", None):
        compare("stored comparison of build E, 512 against 2304", "G", pairs, engine, rule=True)
    print("interval factors: " + ", ".join("%d pairs %.4f" % (n, factor(n)) for n in (4, 8, 12, 16)))
    print("exact factors without the rounding of pilot-compare.py: " + ", ".join(
        "%d pairs %.4f" % (n, t_quantile(0.9875, n - 1) / math.sqrt(n)) for n in (4, 8)))


def pairs_of(base, sets):
    return [(base + 2 * k - 1, base + 2 * k) for s in sets for k in range(4 * s - 3, 4 * s + 1)]


def references(sets):
    """Reference runs per set, cell and nightly file, with the span and the noise flag of rule 4."""
    out, noisy = {}, set()
    print("reference runs (nightly files x and y at their default setting): layer time of the run in us")
    for s in sets:
        for cell, base in (("G", 41900), ("H", 42900)):
            for arm in ("x", "y"):
                vals = []
                for r in (1, 2, 3):
                    try:
                        vals.append(JW.totals(L2, cell, arm, base + 10 * s + r, "sw")[PILOT])
                    except SystemExit:
                        vals.append(None)
                got = [v for v in vals if v is not None]
                span = max(got) - min(got) if len(got) == 3 else None
                flag = span is not None and span > T
                if flag or span is None:
                    noisy.add(s)
                out["%d %s %s" % (s, cell, arm)] = {"layer_us": vals, "span_us": span, "noisy": flag}
                print("    set %d cell %s file %s: %s   span %s%s" % (
                    s, cell, arm, "  ".join("%.2f" % v if v is not None else "missing" for v in vals),
                    "%.2f us" % span if span is not None else "- (not 3 complete runs)", "   NOISY (above T)" if flag else ""))
    return out, sorted(noisy)


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    if "--check-stored" in argv:
        check_stored()
        return
    sets = [int(x) for x in opt("--sets", "1 2 3 4").split()]
    print("test 1 of the plan PR5666-intel-amd-difference.md: build E, both arrays at 512 (side A) against 2304 (side B)")
    print("read %s from the sets %s" % (os.popen("date -u +%FT%TZ").read().strip(), " ".join(map(str, sets))))
    print()
    refs, noisy = references(sets)
    print()
    c_pairs, o_pairs = pairs_of(41000, sets), pairs_of(42000, sets)
    final = len(sets) == 4 and not noisy
    if final:
        print("RULE: 4 sets, 16 pairs for each part, no noisy set. The two verdicts below are the verdicts of test 1.")
    else:
        print("INTERIM: the rule needs 16 complete pairs from 4 sets that are not noisy (sets read: %d, noisy or incomplete "
              "sets: %s). The verdict words below decide nothing." % (len(sets), " ".join(map(str, noisy)) or "none"))
    print()
    out = {"sets": sets, "noisy_sets": noisy, "final": final, "T_us": T, "references": refs}
    out["control"] = compare("PART C, the control: engine 0-2 with two engines", "G", c_pairs, "0-2", rule=True)
    print()
    out["one_engine"] = compare("PART O: engine 0-2 alone", "H", o_pairs, "0-2", rule=True)
    print()
    c, o = out["control"], out["one_engine"]
    if final:
        if c["verdict"] != "differs, side A is slower":
            res = "the control does not reproduce the loss: test 1 decides nothing about the engine count"
        else:
            res = {"differs, side A is slower": "outcome (a): a loss above the limit does not need the second engine",
                   "same": "outcome (b): a loss above the limit needs the second engine",
                   "differs, side A is faster": "outcome (c): a reversal, the offset 512 is the faster one with one engine",
                   "open": "outcome (d): whether the loss needs the second engine stays undecided"}[o["verdict"]]
        out["result"] = res
        print("RESULT OF TEST 1: %s" % res)
        print()
    print("Exploring read-outs of the same runs. They decide nothing.")
    print()
    dd = [x - y for x, y in zip(c["d"], o["d"])]
    r = interval(dd)
    out["loss_c_minus_o"] = dict(r, d=dd)
    print("loss of part C minus loss of part O on engine 0-2, pair by pair: %s" % " ".join("%+.2f" % x for x in dd))
    print("    mean %+.3f us, sd %.3f us, interval %+.3f to %+.3f us (factor %.4f)" % (r["mean"], r["sd"], r["lo"], r["hi"], r["factor"]))
    print()
    out["control_both_engines"] = compare("part C over both engines (the usual layer time)", "G", c_pairs, None, rule=True)
    print()
    out["control_engine_1_2"] = compare("part C, engine 1-2 alone", "G", c_pairs, "1-2", rule=True)
    print()
    out["join_wait_c"] = compare("join wait per job, part C, engine 0-2", "G", c_pairs, "0-2", key=JOIN, unit="ticks")
    print()
    out["join_wait_o"] = compare("join wait per job, part O, engine 0-2", "H", o_pairs, "0-2", key=JOIN, unit="ticks")
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
