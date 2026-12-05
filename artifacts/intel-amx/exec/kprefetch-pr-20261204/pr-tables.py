#!/usr/bin/env python3
"""kprefetch-pr-20261204: print the result tables of the PR description as markdown, from the stored read-outs.

Words: see readout.py. The tables hold no value that is typed by hand: every number comes from the JSON files that
readout.py and explore-readout.py wrote.

Usage: pr-tables.py <readout.json> [<explore-readout.json>]
       pr-tables.py --compact <readout.json> [<explore-readout.json> [<vform-readout.json>]]
       --compact prints the short tables of the PR description: one table per model with both measures side by
       side, the mean values per kind of run, the reference runs, and the exploring forms.
"""
import json
import sys

CELL = {"G": "Muse Glimmer 30B, 8 users, prompt 1024", "L": "llama-3.1-8b, 32 users, prompt 4096"}
MEASURE = {"pilot": ("layer time", "us", 2), "counted": ("decode rate", "tokens/s per user", 3)}
NAME = {1: "Base build: slow place against fast place", 2: "Fix build: slow place against fast place",
        3: "Slow place: fix build against base build", 4: "Fast place: fix build against base build",
        5: "Two copies of the base build, slow place", 6: "Two copies of the fix build, slow place",
        7: "Place of the nightly package: fix build against base build",
        8: "Base build: place of the nightly package against fast place",
        9: "Fix build: place of the nightly package against fast place"}
FORM = {"q@slow": "K row 4 rows ahead", "f@slow": "K row 8 rows ahead (this PR)", "t@slow": "K row 16 rows ahead",
        "p@slow": "8 rows ahead, and rows 1 to 7 at the start of a page visit", "s@slow": "8 rows ahead, and the V data of the page",
        "b@slow": "No request (base build)"}


def verdict_words(c, measure):
    v = c["plain"]
    if v.startswith("differs"):
        return "differs: A is " + v.split(" is ")[1]
    return v


def group(r, cell, measure):
    for g in r["groups"]:
        if g["cell"] == cell and g["measure"] == measure:
            return g
    return None


def cell_text(c, unit):
    """'+1.35 us (+0.79 to +1.91), 8 block passes' and the verdict word of one comparison."""
    if not c or not c.get("pairs"):
        return "not measured", "-"
    t = "%+.2f %s (%+.2f to %+.2f)" % (c["mean"], unit, c["lo"], c["hi"])
    if c["pairs"] != 4:
        t += ", %d block passes" % c["pairs"]
    return t, c["plain"].split(",")[0]


def compact(argv):
    r = json.load(open(argv[0]))
    for cell in ("G", "L"):
        gp, gc = group(r, cell, "pilot"), group(r, cell, "counted")
        both = bool(gc and any(c.get("pairs") for c in gc["comparisons"]))
        if not gp or not any(c.get("pairs") for c in gp["comparisons"]):
            print("\n%s: runs not complete\n" % CELL[cell])
            continue
        print("\n%s\n" % CELL[cell])
        if both:
            print("| No. | Comparison (A against B) | Layer time, A - B (97.5 % interval) | Verdict | Decode rate, A - B (97.5 % interval) | Verdict |")
            print("|---|---|---|---|---|---|")
        else:
            print("| No. | Comparison (A against B) | Layer time, A - B (97.5 % interval) | Verdict |")
            print("|---|---|---|---|")
        for c in gp["comparisons"]:
            a, av = cell_text(c, "us")
            if both:
                cc = [x for x in gc["comparisons"] if x["no"] == c["no"]]
                b, bv = cell_text(cc[0] if cc else None, "%")
                print("| %d | %s | %s | %s | %s | %s |" % (c["no"], NAME[c["no"]], a, av, b, bv))
            else:
                print("| %d | %s | %s | %s |" % (c["no"], NAME[c["no"]], a, av))
        print("\nMean values per kind of run (%s):\n" % ("layer time in us, decode rate in tokens/s per user" if both else "layer time in us"))
        for k in sorted(gp["kinds"]):
            v = gp["kinds"][k]
            if not v.get("values"):
                continue
            t = "- %s (setting %s): layer time %.2f us over %d block passes" % (k, v["setting"], v["mean"], len(v["values"]))
            if both and gc["kinds"].get(k, {}).get("values"):
                t += ", decode rate %.3f over %d block passes" % (gc["kinds"][k]["mean"], len(gc["kinds"][k]["values"]))
            print(t)
        for arm, ref in sorted(gp["refs"].items()):
            vals = ref.get("values") or []
            if vals:
                print("\nReference runs of nightly package %s: %d runs, mean %.2f us, %.2f to %.2f us." % (
                    arm, len(vals), sum(vals) / len(vals), min(vals), max(vals)))
    if len(argv) > 1:
        x = json.load(open(argv[1]))
        for q in x["queues"]:
            left = {d["kind"]: d for d in q["differences"] if d["against"] == "b@fast"}
            print("\nExploring, %s, layer time at the slow place, %d block passes\n" % (CELL[q["cell"]], len(q["kinds"]["b@slow"]["values"])))
            print("| Form of the request | Layer time (us) | Left of the place cost (us) |")
            print("|---|---|---|")
            for k in ("b@slow", "q@slow", "f@slow", "t@slow", "p@slow", "s@slow"):
                if k in left:
                    print("| %s | %.2f | %+.2f |" % (FORM[k], q["kinds"][k]["mean"], left[k]["mean"]))
    if len(argv) > 2:
        v = json.load(open(argv[2]))
        print("\nExploring build with the V data at both places (%s), layer time\n" % v["words"])
        print("| Difference (A against B) | Block passes | A - B (97.5 % interval) |")
        print("|---|---|---|")
        for d in v["differences"]:
            print("| %s, %s | %d | %+.2f us (%+.2f to %+.2f) |" % (d["question"], d["scope"], d["pairs"], d["mean"], d["lo"], d["hi"]))


def main():
    if sys.argv[1] == "--compact":
        return compact(sys.argv[2:])
    r = json.load(open(sys.argv[1]))
    for g in r["groups"]:
        what, unit, digits = MEASURE[g["measure"]]
        du = "us" if g["measure"] == "pilot" else "%"
        print("\n%s, %s (limit %s %s)\n" % (CELL[g["cell"]], what, g["limit"], du))
        print("| No. | Comparison (A against B) | Block passes | A | B | A - B | 97.5 % interval | Verdict |")
        print("|---|---|---|---|---|---|---|---|")
        for c in g["comparisons"]:
            if not c.get("pairs"):
                print("| %d | %s | - | - | - | - | - | runs not complete |" % (c["no"], NAME[c["no"]]))
                continue
            f = "%." + str(digits) + "f"
            print("| %d | %s | %d | %s | %s | %+.2f %s | %+.2f to %+.2f %s | %s |" % (
                c["no"], NAME[c["no"]], c["pairs"], f % c["mean_a"], f % c["mean_b"], c["mean"], du, c["lo"], c["hi"], du, verdict_words(c, g["measure"])))
            if c.get("first_look"):
                fl = c["first_look"]
                print("|   | first look of comparison %d (4 block passes) | 4 |  |  | %+.2f %s | %+.2f to %+.2f %s | open |" % (
                    c["no"], fl["mean"], du, fl["lo"], fl["hi"], du))
            if c.get("extra"):
                ex = c["extra"]
                print("|   | for information: comparison %d with all %d block passes |  |  |  | %+.2f %s (sd %.2f) |  | the verdict of the first look stays |" % (
                    c["no"], ex["pairs_all"], ex["mean_all"], du, ex["sd_all"]))
        for arm, ref in sorted(g["refs"].items()):
            for q, rq in sorted(ref.get("by_queue", {}).items()):
                if rq["values"]:
                    print("\nReference runs of nightly package %s in queue %s: %s us, span %.2f us%s." % (
                        arm, q, ", ".join("%.2f" % v for v in rq["values"]), rq["span"] or 0.0, " (NOISY)" if rq["noisy"] else ""))
        for nc in g["not_counted"]:
            print("\nNot counted: %s (%s)" % (nc["run"], nc["why"]))
    if len(sys.argv) > 2:
        x = json.load(open(sys.argv[2]))
        for q in x["queues"]:
            left = {d["kind"]: d for d in q["differences"] if d["against"] == "b@fast"}
            vsfix = {d["kind"]: d for d in q["differences"] if d["against"] == "f@slow"}
            print("\nExploring, %s, layer time at the slow place (queue %s)\n" % (CELL[q["cell"]], q["queue"]))
            print("| Form of the request | Layer time (us) | Block passes | Left of the place loss (us) | Spread | Against the form of this PR (us) | Spread |")
            print("|---|---|---|---|---|---|---|")
            for k in ("b@slow", "q@slow", "f@slow", "t@slow", "p@slow", "s@slow"):
                if k not in left:
                    continue
                d, v = left[k], vsfix.get(k)
                print("| %s | %.2f | %d | %+.2f | %+.2f to %+.2f | %s | %s |" % (
                    FORM[k], q["kinds"][k]["mean"], len(d["differences"]), d["mean"], d["lo"], d["hi"],
                    ("%+.2f" % v["mean"]) if v else "-", ("%+.2f to %+.2f" % (v["lo"], v["hi"])) if v else "-"))


if __name__ == "__main__":
    main()
