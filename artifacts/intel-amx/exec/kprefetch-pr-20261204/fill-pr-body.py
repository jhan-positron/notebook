#!/usr/bin/env python3
"""kprefetch-pr-20261204: fill the open marks of the PR description.

pr-body.template.md holds marks of the form <<NAME>>. This script replaces every mark by the text below and writes
pr-body.md. The numbers of comparison 4 of cell L (llama-3.1-8b, fix build against base build at the fast place)
come from the read-out file (readout.py --json). Every other text is written by hand in FILL.
The script fails when a mark has no text, when a text is not used, or when a mark is left in the output.

Usage: fill-pr-body.py <readout.json> [--identity-done FILE] [--intel-fresh FILE]
  --identity-done FILE   text of the section Token identity (the run is done). Without it the section says "pending".
  --intel-fresh FILE     paragraph, table and first bullet on the runs on the Intel host (written by intel-texts.py
                         only when every case is "no loss"). With it the Short version names the Intel host.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def comparison(r, cell, measure, no):
    for g in r["groups"]:
        if g["cell"] == cell and g["measure"] == measure:
            return [c for c in g["comparisons"] if c["no"] == no][0]
    raise SystemExit("no group %s %s" % (cell, measure))


def kind_mean(r, cell, measure, kind):
    for g in r["groups"]:
        if g["cell"] == cell and g["measure"] == measure:
            return g["kinds"][kind]["mean"]
    raise SystemExit("no group %s %s" % (cell, measure))


def main():
    a = sys.argv[1:]
    r = json.load(open(a[0]))
    ident = open(a[a.index("--identity-done") + 1]).read().strip() if "--identity-done" in a else None
    intel = open(a[a.index("--intel-fresh") + 1]).read().strip() if "--intel-fresh" in a else None
    load = open(os.path.join(HERE, "loadmax.txt")).read().strip()

    c4 = comparison(r, "L", "pilot", 4)
    base_fast = kind_mean(r, "L", "pilot", "b@fast")
    pct = 100.0 * c4["mean"] / base_fast
    verdict = {"same": "same", "open": "open"}.get(c4["plain"], "differs")
    holds_zero = c4["lo"] <= 0.0 <= c4["hi"]
    passes = "" if c4["pairs"] == 4 else ", %d block passes" % c4["pairs"]
    zero = "contains zero" if holds_zero else "does not contain zero"
    if verdict == "differs":
        why = "The whole interval lies above the limit."
    elif verdict == "open":
        why = "The interval contains the limit, and it %s." % zero
    else:
        why = "The interval lies inside the limit, and it %s." % zero

    F = {}
    if intel:
        # intel-texts.py writes its text only when every case of the Intel host is "no loss".
        F["SHORT-LLAMA"] = ("For llama-3.1-8b it lowers the layer time by 3.3 %% at the slowest byte of the test and raises it by "
                            "%.1f %% at a fast byte, and on an Intel host (Intel Xeon 6962P) neither model loses decode rate." % pct)
    else:
        F["SHORT-LLAMA"] = ("For llama-3.1-8b it lowers the layer time by 3.3 %% at the slowest byte of the test, and at a fast byte "
                            "it raises the layer time by %.1f %%." % pct)
    F["L4-CLAIM"] = "%.2f us per layer (%.1f %%)" % (c4["mean"], pct)
    F["L4-ROW"] = "%+.2f us (%+.2f to %+.2f)%s | %s" % (c4["mean"], c4["lo"], c4["hi"], passes, verdict)
    F["L4-SAYS"] = "At the fast place the fix build is %.2f us per layer slower (comparison 4). %s" % (c4["mean"], why)
    F["L4-OPEN"] = ("Reviewers decide whether the request stays in the kernels of both models, or only in the kernel of Muse "
                    "Glimmer 30B [Verification, table of llama-3.1-8b]. The second form has no build and no test.")
    F["VFORM-OPEN"] = ("Exploring runs without a rule do not distinguish the "
                       "distances 4, 8 and 16 rows. A form that also requests the V data of the page leaves +0.13 us of the place "
                       "cost per layer, against +1.55 us for this PR. It was the best of four forms, so these runs likely show it "
                       "too fast. Reviewers decide whether it goes into this PR after a test by the rule, or into a later PR.")
    F["LOADMAX"] = load
    if ident:
        F["TOKEN-IDENTITY"] = ident
        F["IDENTITY-POINTER"] = "the token-identity runs, the unit tests and the instruction listing [Verification]."
        F["IDENTITY-OPEN"] = ""
    else:
        F["TOKEN-IDENTITY"] = ("No token-identity run exists for this change. The performance runs record no generated tokens. The pairs "
                               "that must be identical: the fix build against the base build, and each build against its own "
                               "repeat (one user, temperature 0, both models, AMX on and `TRON_AMX_DISABLE=1`).")
        F["IDENTITY-POINTER"] = "the unit tests and the instruction listing [Verification]. The token-identity run is an open item [Open items]."
        F["IDENTITY-OPEN"] = "- Token identity [Verification].\n"
    F["INTEL-FRESH"] = (intel + "\n") if intel else ""

    t = open(os.path.join(HERE, "pr-body.template.md")).read()
    marks = set(re.findall(r"<<([A-Z0-9-]+)>>", t))
    missing, unused = marks - set(F), set(F) - marks
    if missing or unused:
        raise SystemExit("marks without text: %s; texts without mark: %s" % (sorted(missing), sorted(unused)))
    for k, v in F.items():
        t = t.replace("<<%s>>" % k, v)
    t = re.sub(r"\n{3,}", "\n\n", t)
    if "<<" in t:
        raise SystemExit("a mark is left in the output")
    open(os.path.join(HERE, "pr-body.md"), "w").write(t)
    print("wrote pr-body.md; comparison 4 of cell L: %+.3f us (%+.3f to %+.3f), %d pairs, %s, %.2f %% of %.3f us"
          % (c4["mean"], c4["lo"], c4["hi"], c4["pairs"], verdict, pct, base_fast))


if __name__ == "__main__":
    main()
