#!/usr/bin/env python3
"""kprefetch-pr-20261204: a look at the finished runs of the plan, one line per run (exploring, no verdict).
Usage: peek.py [queue ...]   Words: see readout.py."""
import importlib.util, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("readout", os.path.join(HERE, "readout.py"))
ro = importlib.util.module_from_spec(spec); spec.loader.exec_module(ro)
plan = json.load(open(os.path.join(HERE, "specs", "plan.json")))
scan = ro.scan_module()
queues = sys.argv[1:] or sorted(plan["queues"])
for q in queues:
    rows = [ro.read_run(scan, ro.L2, r, None) for r in plan["runs"] if r["queue"] == q]
    done = [r for r in rows if r["ok"]]
    print("queue %s: %d of %d runs complete" % (q, len(done), len(rows)))
    by = {}
    for r in rows:
        if r["ok"]:
            by.setdefault(r["kind"] if r["kind"] != "ref" else "ref " + r["arm"], []).append(r)
        elif os.path.exists(os.path.join(ro.L2, r["run"] + ".txt")) and r["why"] != "no marker .ok":
            print("   not counted: %s (%s)" % (r["run"], r["why"]))
    for k in sorted(by):
        if by[k][0]["measure"] == "pilot":
            print("   %-8s layer time us: %s" % (k, " ".join("%7.2f" % r["layer_us"] for r in by[k])))
        print("   %-8s decode rate TPS: %s" % (k, " ".join("%7.3f" % r["tps"] for r in by[k])))
