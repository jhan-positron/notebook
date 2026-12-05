#!/usr/bin/env python3
"""kprefetch-pr-20261204: choose the last queue of the run window from the first look of comparison 4 of cell L.

Words: see make-specs.py and readout.py. Comparison 4 of cell L = fix build against base build at the fast place,
layer time of llama-3.1-8b with 32 users. First look = the block passes 1 to 4 (queue kp3). The rule gives an open
comparison 4 more block passes. The run list kq5 is the only run list that a waiting wrapper on andoria-b1a3 still
starts (behind kp3). It was written for the check of the exploring build with the V data (make-explore.py g-vform).

The decision rule (README, row of 2026-12-05 00:59 UTC):
  first look of comparison 4 of cell L is open  ->  the run list kq5 becomes the second look of that comparison
                                                    (make-specs.py l-second), and the check of the V data form does
                                                    not run in this window
  first look decides it (same or differs)       ->  nothing changes, the run list kq5 of the V data form runs

The script reads the runs (readout.py), prints the first look, and applies the rule. With --dry it prints the choice
and writes nothing. KP_SPECS_DIR: another folder with plan.json, explore.json and kq5.spec, for a test.

Usage: last-queue-choice.py [--dry] [--force-open]      (--force-open: treat the first look as open, for a test)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SPECS = os.environ.get("KP_SPECS_DIR", os.path.join(HERE, "specs"))
KEEP = "/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/andoria-b1a3"


def main():
    dry, force = "--dry" in sys.argv, "--force-open" in sys.argv
    tmp = tempfile.NamedTemporaryFile(suffix=".json", delete=False).name
    subprocess.run([sys.executable, "-B", os.path.join(HERE, "readout.py"), "--json", tmp], check=True, stdout=subprocess.DEVNULL)
    r = json.load(open(tmp))
    os.unlink(tmp)
    c = None
    for g in r["groups"]:
        if g["cell"] == "L" and g["measure"] == "pilot":
            c = [x for x in g["comparisons"] if x["no"] == 4][0]
    if not c or c.get("pairs") != 4:
        print("first look of comparison 4 of cell L: not complete (%s pairs)" % (c.get("pairs") if c else "no"))
        if not force:
            return 3
        c = {"verdict": "not complete"}
    else:
        print("first look of comparison 4 of cell L (fix build - base build, fast place): %s us" % " ".join("%+.3f" % d for d in c["differences"]))
        print("mean %+.3f us, sd %.3f, interval %+.3f to %+.3f us, limit 5.3 us -> %s" % (c["mean"], c["sd"], c["lo"], c["hi"], c["verdict"]))
    if c["verdict"] != "open" and not force:
        print("CHOICE: the first look decides the comparison. The run list kq5 of the V data form runs as planned.")
        return 0
    print("CHOICE: open%s. The run list kq5 becomes the second look of comparison 4 of cell L." % (" (forced for a test)" if force and c["verdict"] != "open" else ""))
    if dry:
        print("(--dry: nothing written)")
        return 0
    plan = json.load(open(os.path.join(SPECS, "plan.json")))
    if "kq5" in plan["queues"]:
        print("the plan holds kq5 already: nothing written")
        return 0
    # Keep the run list of the V data form as a record, outside the folder that the wrappers read.
    if SPECS == os.path.join(HERE, "specs"):
        shutil.copyfile(os.path.join(SPECS, "kq5.spec"), os.path.join(KEEP, "kq5-vform-not-run.spec"))
    # The exploring plan must not expect the runs of the V data check any more.
    ep = os.path.join(SPECS, "explore.json")
    e = json.load(open(ep))
    e["queues"].pop("kq5", None)
    e["runs"] = [x for x in e["runs"] if x["queue"] != "kq5"]
    json.dump(e, open(ep + ".tmp", "w"), indent=1)
    os.rename(ep + ".tmp", ep)
    first = plan["queues"]["kp3"]["settings"]
    cmd = [sys.executable, "-B", os.path.join(HERE, "make-specs.py"), "l-second", "kq5", "b@fast,f@fast", str(first["slow"]), str(first["fast"]), str(first["night"])]
    subprocess.run(cmd, check=True)
    print("explore.json: the queue kq5 of the V data form is taken out. The run list kq5.spec is replaced.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
