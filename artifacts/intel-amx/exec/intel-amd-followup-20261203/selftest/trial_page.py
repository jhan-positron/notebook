#!/usr/bin/env python3
"""TEST ONLY: a trial page of the report from a synthetic read-out (random values, not results).
Usage: CASES=<scratch folder of cases.sh> trial_page.py MODE OUTDIR      (MODE: a mode of make_fake.py)
Writes OUTDIR/aq-readout.json, OUTDIR/readout.txt, OUTDIR/report-inputs.json (a stand-in registry with absolute
paths) and OUTDIR/page.html. No file of the results folder is touched."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
X = os.path.dirname(HERE)
RES = os.path.join(os.path.dirname(X), "results", os.path.basename(X))
mode, out = sys.argv[1], os.path.abspath(sys.argv[2])
os.makedirs(out, exist_ok=True)
r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "make_fake.py"), out, mode], stdout=open(out + "/readout.txt", "w"),
                   stderr=open(out + "/readout.err", "w"))
print("synthetic read-out: exit %d, %d bytes of error text" % (r.returncode, os.path.getsize(out + "/readout.err")))
reg = json.load(open(os.path.join(RES, "report-inputs.json")))
for e in reg["readouts"].values():
    for key in ("file", "glob"):
        if key in e and not os.path.isabs(e[key]) and not e[key].startswith("~"):
            e[key] = os.path.normpath(os.path.join(RES, e[key]))
for k, f in (("aq", "aq-readout.json"), ("aq2_spec", "queue-extra-aq2.spec"), ("aq2p_spec", "queue-extra-aq2p.spec"), ("aq3_spec", "queue-extra-aq3.spec")):
    if k in reg["readouts"]:
        reg["readouts"][k]["file"] = os.path.join(out, f)
json.dump(reg, open(out + "/report-inputs.json", "w"), indent=1)
r = subprocess.run([sys.executable, "-B", os.path.join(X, "report", "gen_report.py"), out + "/page.html"],
                   env=dict(os.environ, REPORT_INPUTS=out + "/report-inputs.json"), capture_output=True, text=True)
open(out + "/gen.txt", "w").write(r.stdout + "\n--- stderr ---\n" + r.stderr)
print("page: exit %d. Last lines of the generator:" % r.returncode)
print("\n".join((r.stdout + r.stderr).strip().split("\n")[-8:]))
