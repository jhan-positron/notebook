#!/usr/bin/env python3
"""TEST ONLY: a trial page with a synthetic read-out of the Intel capture (icap_fake.py) on top of a trial folder
of trial_page.py. Usage: trial_page_icap.py TRIAL_DIR ICAP_JSON OUTDIR
TRIAL_DIR holds report-inputs.json of trial_page.py (its stand-in registry). Nothing in the results folder is touched."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
X = os.path.dirname(HERE)
trial, icap, out = (os.path.abspath(a) for a in sys.argv[1:4])
os.makedirs(out, exist_ok=True)
reg = json.load(open(os.path.join(trial, "report-inputs.json")))
reg["readouts"]["icap_tron"]["file"] = icap
json.dump(reg, open(out + "/report-inputs.json", "w"), indent=1)
r = subprocess.run([sys.executable, "-B", os.path.join(X, "report", "gen_report.py"), out + "/page.html"],
                   env=dict(os.environ, REPORT_INPUTS=out + "/report-inputs.json"), capture_output=True, text=True)
open(out + "/gen.txt", "w").write(r.stdout + "\n--- stderr ---\n" + r.stderr)
print("page: exit %d" % r.returncode)
print("\n".join((r.stdout + r.stderr).strip().split("\n")[-6:]))
