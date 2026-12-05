#!/usr/bin/env python3
"""kprefetch-pr-20261204: read-out of the exploring runs (other forms of the prefetch request). No verdict.

Words: see make-explore.py and readout.py. Exploring: the runs describe, they decide nothing. A result here is a
reason for a test with a rule, not a finding.

For every queue of specs/explore.json the script prints the layer time of every kind per block pass, and for every
exploring kind the difference against the points of reference of the same block pass:
  against the fix build at the slow place     (does this form remove more or less than the fix build?)
  against the base build at the fast place    (what is left of the loss of the slow place?)
  against the base build at the slow place    (what does this form remove?)
The interval is mean +- t x sd over the block passes (t for 97.5 % on one side: 4.30 for 3 passes, 3.18 for 4,
2.36 for 8). It is printed to show the spread. It is no verdict.

Usage: explore-readout.py [--json FILE] [queue ...]
"""
import importlib.util
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SPECS = os.environ.get("KP_SPECS_DIR", os.path.join(HERE, "specs"))
T975 = {2: 12.71, 3: 4.30, 4: 3.18, 5: 2.78, 6: 2.57, 7: 2.45, 8: 2.36}
spec = importlib.util.spec_from_file_location("readout", os.path.join(HERE, "readout.py"))
ro = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ro)


def main():
    argv = sys.argv[1:]
    js = argv[argv.index("--json") + 1] if "--json" in argv else None
    queues = [a for i, a in enumerate(argv) if a != "--json" and (i == 0 or argv[i - 1] != "--json")]
    explore = json.load(open(os.path.join(SPECS, "explore.json")))
    plan = json.load(open(os.path.join(SPECS, "plan.json")))
    scan = ro.scan_module()
    result = {"queues": []}
    for q in queues or sorted(explore["queues"]):
        info = explore["queues"][q]
        runs = [r for r in explore["runs"] if r["queue"] == q] + [r for r in plan["runs"] if r["queue"] == q and r["kind"] != "ref"]
        rows = [ro.read_run(scan, ro.L2, r, None) for r in runs]
        table = {(r["kind"], r["block_pass"]): r["layer_us"] for r in rows if r["ok"]}
        tps = {(r["kind"], r["block_pass"]): r["tps"] for r in rows if r["ok"]}
        passes = info["block_passes"]
        kinds = sorted({r["kind"] for r in runs})
        words = {"%s@slow" % t: w for t, w in info["variants"].items()}
        out = {"queue": q, "cell": info["cell"], "kinds": {}, "differences": []}
        print("\n=== queue %s, cell %s: exploring read-out, layer time in us (%d of %d runs complete) ===" % (
            q, info["cell"], sum(r["ok"] for r in rows), len(rows)))
        for r in rows:
            if not r["ok"] and r["why"] != "no marker .ok":
                print("  not counted: %s (%s)" % (r["run"], r["why"]))
        print("  %-8s %s   mean      decode rate TPS (1 round)   form" % ("kind", " ".join("%9s" % ("pass %d" % p) for p in passes)))
        for k in kinds:
            vals = [table[(k, p)] for p in passes if (k, p) in table]
            t = [tps[(k, p)] for p in passes if (k, p) in tps]
            out["kinds"][k] = {"values": vals, "passes": [p for p in passes if (k, p) in table], "mean": statistics.fmean(vals) if vals else None,
                               "tps_mean": statistics.fmean(t) if t else None, "words": words.get(k, "")}
            print("  %-8s %s   %s   %s   %s" % (k, " ".join("%9.3f" % table[(k, p)] if (k, p) in table else "%9s" % "-" for p in passes),
                                             "%7.3f" % statistics.fmean(vals) if vals else "      -",
                                             "%7.3f" % statistics.fmean(t) if t else "      -", words.get(k, "")))
        for k in kinds:
            if k not in words:
                continue
            for ref_kind, question in (("f@slow", "against the fix build at the slow place"),
                                       ("b@fast", "against the base build at the fast place (what is left)"),
                                       ("b@slow", "against the base build at the slow place (what it removes)")):
                ps = [p for p in passes if (k, p) in table and (ref_kind, p) in table]
                if len(ps) < 2:
                    continue
                d = [table[(k, p)] - table[(ref_kind, p)] for p in ps]
                mean, sd = statistics.fmean(d), statistics.stdev(d)
                half = T975[len(d)] * sd
                out["differences"].append({"kind": k, "words": words[k], "against": ref_kind, "passes": ps, "differences": d,
                                           "mean": mean, "sd": sd, "lo": mean - half, "hi": mean + half})
                print("  %s (%s) %s: %s us; mean %+.3f us, sd %.3f, %d pairs, spread %+.2f to %+.2f us" % (
                    k, words[k], question, " ".join("%+.3f" % x for x in d), mean, sd, len(d), mean - half, mean + half))
        # The fix build and the base build at the slow place against the same points, from the same block passes.
        for kind, kwords in (("f@slow", "fix build: 8 rows ahead"), ("b@slow", "base build: no request")):
            for ref_kind, question in (("b@fast", "against the base build at the fast place (what is left)"),
                                       ("b@slow", "against the base build at the slow place (what it removes)")):
                ps = [p for p in passes if (kind, p) in table and (ref_kind, p) in table]
                if kind == ref_kind or len(ps) < 2:
                    continue
                d = [table[(kind, p)] - table[(ref_kind, p)] for p in ps]
                mean, sd = statistics.fmean(d), statistics.stdev(d)
                half = T975[len(d)] * sd
                out["differences"].append({"kind": kind, "words": kwords, "against": ref_kind, "passes": ps,
                                           "differences": d, "mean": mean, "sd": sd, "lo": mean - half, "hi": mean + half})
                print("  %s (%s) %s: %s us; mean %+.3f us, sd %.3f, %d pairs, spread %+.2f to %+.2f us" % (
                    kind, kwords, question, " ".join("%+.3f" % x for x in d), mean, sd, len(d), mean - half, mean + half))
        result["queues"].append(out)
    if js:
        json.dump(result, open(js, "w"), indent=1)
        print("\nwrote " + js)


if __name__ == "__main__":
    main()
