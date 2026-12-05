#!/usr/bin/env python3
"""kprefetch-pr-20261204: read-out of the check of one exploring build at both places (queues kq4 and kq5).

Words: see make-explore.py and readout.py. Exploring build s = the fix build plus a second prefetch request per key
token, for the V data of the page ("8 rows ahead plus the V rows"). It is no part of the PR. Slow place and fast
place = the two places of the score array s_pages that the test uses for Muse Glimmer 30B (byte 512 and byte 2,304
of its memory page). Block pass = every kind of run once, in random order. A difference pairs two runs of the same
block pass.

The queue kq4 (block passes 5 to 8) ran the exploring build at the slow place, with the fix build and the base
build at both places. The queue kq5 (block passes 9 to 12) runs the exploring build at both places, the fix build
at the slow place and the base build at the fast place. This script prints the layer time of every kind per block
pass, and these differences:
  E1  exploring build against fix build, both at the slow place         (is this form faster where the loss is?)
  E2  exploring build against base build, both at the fast place        (does this form cost time at the fast place?)
  E3  exploring build, slow place against fast place                    (what stays between the two places?)
  E4  exploring build at the slow place against base build at the fast place   (what is left of the place loss?)
  E5  fix build at the slow place against base build at the fast place  (the same for the form of the PR)
For every difference: mean, sd, number of pairs, and the 97.5 % interval of the mean (mean +- t x sd / sqrt(n),
t for 97.5 % on both sides). With 4 and with 8 pairs this is the interval of the rule (2.09 x sd and 1.00 x sd).
The verdict word of the rule (limit 2.6 us) is printed for information. These runs are exploring: the design was
written after the first look at the exploring build, so the result is a reason for a test with a rule, not a
finding by the rule.

Selection: the exploring build of kq5 was chosen because it had the lowest layer time of four exploring builds in
kq4. So its values of kq4 are likely too good (the best of four draws). The block passes of kq5 were planned after
that choice. The script prints every difference for the block passes of kq5 alone first ("new block passes"): that
set is free of the selection. The line "all block passes" joins kq4 and kq5, and it is printed for information.

Usage: vform-readout.py [--json FILE] [--tag s]
"""
import importlib.util
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SPECS = os.environ.get("KP_SPECS_DIR", os.path.join(HERE, "specs"))
# t value for a 97.5 % interval on both sides (quantile 0.9875), by degrees of freedom.
T9875 = {1: 25.452, 2: 6.205, 3: 4.177, 4: 3.495, 5: 3.163, 6: 2.969, 7: 2.841, 8: 2.752, 9: 2.685, 10: 2.634, 11: 2.593}
LIMIT = 2.6
spec = importlib.util.spec_from_file_location("readout", os.path.join(HERE, "readout.py"))
ro = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ro)


def verdict(lo, hi):
    if lo > LIMIT or hi < -LIMIT:
        return "differs"
    if -LIMIT < lo and hi < LIMIT:
        return "same"
    return "open"


def main():
    argv = sys.argv[1:]
    js = argv[argv.index("--json") + 1] if "--json" in argv else None
    tag = argv[argv.index("--tag") + 1] if "--tag" in argv else "s"
    explore = json.load(open(os.path.join(SPECS, "explore.json")))
    plan = json.load(open(os.path.join(SPECS, "plan.json")))
    queues = [q for q in ("kq4", "kq5") if q in explore["queues"]]
    runs = [r for r in explore["runs"] if r["queue"] in queues] + [r for r in plan["runs"] if r["queue"] in queues and r["kind"] != "ref"]
    scan = ro.scan_module()
    rows = [ro.read_run(scan, ro.L2, r, None) for r in runs]
    table = {(r["kind"], r["block_pass"]): r["layer_us"] for r in rows if r["ok"]}
    tps = {(r["kind"], r["block_pass"]): r["tps"] for r in rows if r["ok"]}
    passes = sorted({r["block_pass"] for r in runs})
    new_passes = set(explore["queues"]["kq5"]["block_passes"]) if "kq5" in explore["queues"] else set()
    x_slow, x_fast = "%s@slow" % tag, "%s@fast" % tag
    kinds = ["b@fast", "b@slow", "f@fast", "f@slow", x_fast, x_slow]
    words = explore["queues"][queues[0]]["variants"].get(tag, "")
    print("=== exploring build %s (%s) at both places, cell G, layer time in us; queues %s; %d of %d runs complete ===" % (
        tag, words, " and ".join(queues), sum(r["ok"] for r in rows), len(rows)))
    for r in rows:
        if not r["ok"]:
            print("  not counted: %s (%s)" % (r["run"], r["why"]))
    print("  %-8s %s   mean     decode rate of the pilot runs (tokens/s per user)" % ("kind", " ".join("%8s" % ("pass %d" % p) for p in passes)))
    out = {"tag": tag, "words": words, "queues": queues, "passes": passes, "kinds": {}, "differences": []}
    for k in kinds:
        vals = [table[(k, p)] for p in passes if (k, p) in table]
        t = [tps[(k, p)] for p in passes if (k, p) in tps]
        if not vals:
            continue
        out["kinds"][k] = {"values": vals, "passes": [p for p in passes if (k, p) in table], "mean": statistics.fmean(vals), "tps_mean": statistics.fmean(t)}
        print("  %-8s %s   %7.3f  %7.3f" % (k, " ".join("%8.3f" % table[(k, p)] if (k, p) in table else "%8s" % "-" for p in passes),
                                           statistics.fmean(vals), statistics.fmean(t)))
    for name, a, b, question in (("E1", x_slow, "f@slow", "exploring build against fix build, slow place"),
                                 ("E2", x_fast, "b@fast", "exploring build against base build, fast place"),
                                 ("E3", x_slow, x_fast, "exploring build, slow place against fast place"),
                                 ("E4", x_slow, "b@fast", "exploring build at the slow place against base build at the fast place"),
                                 ("E5", "f@slow", "b@fast", "fix build at the slow place against base build at the fast place")):
        print("  %s %s (%s - %s)" % (name, question, a, b))
        every = [p for p in passes if (a, p) in table and (b, p) in table]
        new = [p for p in every if p in new_passes]
        for scope, ps in (("new block passes", new), ("all block passes", every)):
            if scope == "all block passes" and ps == new:
                continue
            if len(ps) < 2:
                print("     %s: fewer than 2 pairs" % scope)
                continue
            d = [table[(a, p)] - table[(b, p)] for p in ps]
            mean, sd, n = statistics.fmean(d), statistics.stdev(d), len(d)
            half = T9875[n - 1] * sd / math.sqrt(n)
            lo, hi = mean - half, mean + half
            dt = [100.0 * (tps[(a, p)] / tps[(b, p)] - 1.0) for p in ps]
            out["differences"].append({"name": name, "scope": scope, "a": a, "b": b, "question": question, "passes": ps, "differences": d, "mean": mean,
                                       "sd": sd, "pairs": n, "lo": lo, "hi": hi, "holds_zero": lo <= 0.0 <= hi, "rule_word": verdict(lo, hi),
                                       "tps_percent": dt, "tps_percent_mean": statistics.fmean(dt)})
            print("     %s %s: %s us" % (scope, ps, " ".join("%+.3f" % v for v in d)))
            print("       mean %+.3f us, sd %.3f, %d pairs, 97.5 %% interval %+.3f to %+.3f us (%s zero); word of the rule at the limit %.1f us: %s" % (
                mean, sd, n, lo, hi, "holds" if lo <= 0.0 <= hi else "does not hold", LIMIT, verdict(lo, hi)))
            print("       decode rate of the same pilot runs, A against B: mean %+.3f %% (%s)" % (statistics.fmean(dt), " ".join("%+.2f" % v for v in dt)))
    if js:
        json.dump(out, open(js, "w"), indent=1)
        print("\nwrote " + js)


if __name__ == "__main__":
    main()
