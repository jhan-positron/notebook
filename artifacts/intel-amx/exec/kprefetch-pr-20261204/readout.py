#!/usr/bin/env python3
"""kprefetch-pr-20261204: the read-out of the run window of 2026-12-04 on andoria-b1a3.

Words: tron = the inference program under test. Base build, fix build, arms, cells, kinds of run, slow and fast
place, pilot run, counted run, block pass: see make-specs.py and README.md of this folder. Layer time = the mean
time of one software-attention layer in microseconds (us), from tron's attention timers. Decode rate = tokens per
second per user (TPS) in the capture interval of the nightly test (generated tokens 896 to 1024), mean over the
requests of the run. sd = standard deviation of the paired differences (n - 1).

For every queue of specs/plan.json the script reads the runs and applies the rule of README.md:
  difference  side A minus side B inside one block pass (layer time in us, decode rate in percent of side B)
  interval    mean +- 2.09 x sd for 4 block passes, mean +- 1.00 x sd for 8 (97.5 % per look)
  verdict     "differs" when the whole interval is outside the limit, "same" when it is inside, "open" otherwise
  limits      layer time 2.6 us (cell G) and 5.3 us (cell L); decode rate 0.85 % (cell G) and 0.55 % (cell L)
A run counts only when it is complete (marker .ok; for a pilot run also the timers of every engine).
First look: the block passes 1 to 4. A comparison that the first look leaves open is read again with the block
passes 1 to 8 (second look). A comparison that the first look decides keeps its verdict.

Usage: readout.py [--json FILE] [--l2 DIR] [--fake SEED]
       --fake SEED replaces every measured value by a made-up one (a test of this script, never a result).
"""
import importlib.util
import json
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
L2 = "/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/andoria-b1a3/l2"
FACTOR = {4: 2.09, 8: 1.00}
LIMIT = {("G", "pilot"): 2.6, ("L", "pilot"): 5.3, ("G", "counted"): 0.85, ("L", "counted"): 0.55}
UNIT = {"pilot": "us", "counted": "%"}
# (number, name, kinds of side A, kinds of side B). A side with two kinds is the mean of both runs of the block pass.
COMPARISONS = [
    (1, "base build: slow place against fast place", ["b@slow"], ["b@fast"]),
    (2, "fix build: slow place against fast place", ["f@slow"], ["f@fast"]),
    (3, "slow place: fix build against base build", ["f@slow", "g@slow"], ["b@slow", "c@slow"]),
    (4, "fast place: fix build against base build", ["f@fast"], ["b@fast"]),
    (5, "two copies of the base build at the slow place (copy 2 against copy 1)", ["c@slow"], ["b@slow"]),
    (6, "two copies of the fix build at the slow place (copy 2 against copy 1)", ["g@slow"], ["f@slow"]),
    # Cell L only: the place that s_pages has in the nightly package (kinds b@night and f@night).
    (7, "place of the nightly package: fix build against base build", ["f@night"], ["b@night"]),
    (8, "base build: place of the nightly package against fast place", ["b@night"], ["b@fast"]),
    (9, "fix build: place of the nightly package against fast place", ["f@night"], ["f@fast"]),
]


def scan_module():
    spec = importlib.util.spec_from_file_location("scan_summary", os.path.join(HERE, "b1a3", "scan-summary.py"))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, ["scan_summary"]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def read_run(scan, l2, r, fake):
    """One run of the plan with its values, or the reason why it does not count."""
    out = dict(r, ok=False, why="", layer_us=None, tps=None, tps_all=None, glibc=None)
    if fake is not None:
        place_cost = {"base": 5.0, "fix": 1.8}.get(r.get("build"), 0.0) if r.get("place") == "slow" else 0.0
        out.update(ok=True, glibc=r["setting"], layer_us=(221.0 if r["cell"] == "G" else 945.0) + place_cost + fake.gauss(0, 0.4),
                   tps=(78.0 if r["cell"] == "G" else 29.5) * (1 - 0.0034 * place_cost) * (1 + fake.gauss(0, 0.002)))
        out["tps_all"] = out["tps"] * 1.012
        if r["kind"] == "ref":
            out["layer_us"] = (221.0 if r["arm"] == "x" else 225.5) + fake.gauss(0, 0.3)
        return out
    name = r["run"]
    if not os.path.exists(os.path.join(l2, name + ".ok")):
        out["why"] = "no marker .ok"; return out
    try:
        s = json.load(open(os.path.join(l2, name + ".json")))["summary"]
    except (OSError, ValueError, KeyError) as e:
        out["why"] = "no load summary (%s)" % type(e).__name__; return out
    if not s.get("complete") or s.get("errors"):
        out["why"] = "the load is not complete"; return out
    if s.get("rounds") != r["rounds"]:
        out["why"] = "rounds %s, planned %d" % (s.get("rounds"), r["rounds"]); return out
    out["tps"], out["tps_all"] = s["tps"], s["tps_all_tokens"]
    rec = scan.run_record(l2, r["cell"], r["arm"], r["pass"])
    out["glibc"] = rec["glibc"] if rec else None
    if out["glibc"] != r["setting"]:
        out["why"] = "the run record shows the setting %s, planned %d" % (out["glibc"], r["setting"]); return out
    if r["measure"] == "pilot":
        if not rec or not rec["ok"] or rec["layer_us"] is None:
            out["why"] = "the timers of an engine are missing"; return out
        out["layer_us"] = rec["layer_us"]
    out["ok"] = True
    return out


def verdict(d, limit):
    n = len(d)
    mean, sd = statistics.fmean(d), statistics.stdev(d)
    lo, hi = mean - FACTOR[n] * sd, mean + FACTOR[n] * sd
    if lo > limit:
        v = "differs, side A is higher"
    elif hi < -limit:
        v = "differs, side A is lower"
    elif -limit < lo and hi < limit:
        v = "same"
    else:
        v = "open"
    return mean, sd, lo, hi, v


def plain(v, measure):
    """The verdict in words of the measure: a higher layer time is slower, a higher decode rate is faster."""
    if not v.startswith("differs"):
        return v
    higher = v.endswith("higher")
    if measure == "pilot":
        return "differs, side A is slower" if higher else "differs, side A is faster"
    return "differs, side A is faster" if higher else "differs, side A is slower"


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    l2 = opt("--l2", L2)
    fake = random.Random(opt("--fake")) if "--fake" in argv else None
    # KP_SPECS_DIR: another folder with a plan.json, for a test of this script.
    plan = json.load(open(os.path.join(os.environ.get("KP_SPECS_DIR", os.path.join(HERE, "specs")), "plan.json")))
    scan = scan_module() if fake is None else None
    runs = [read_run(scan, l2, r, fake) for r in plan["runs"]]
    result = {"fake": fake is not None, "groups": []}
    if fake is not None:
        print("*** MADE-UP VALUES (--fake): a test of the script, not a result ***")
    groups = sorted({(r["cell"], r["measure"]) for r in runs})
    for cell, measure in groups:
        mine = [r for r in runs if (r["cell"], r["measure"]) == (cell, measure)]
        key = "layer_us" if measure == "pilot" else "tps"
        limit, unit = LIMIT[(cell, measure)], UNIT[measure]
        kinds = sorted({r["kind"] for r in mine if r["kind"] != "ref"})
        passes = sorted({r["block_pass"] for r in mine if r["kind"] != "ref"})
        g = {"cell": cell, "measure": measure, "limit": limit, "unit": unit, "kinds": {}, "comparisons": [], "refs": {}, "not_counted": []}
        print("\n=== cell %s, %s runs: %s, limit %.2f %s ===" % (
            cell, measure, "layer time in us" if measure == "pilot" else "decode rate in TPS per user", limit, unit))
        table = {}
        for r in mine:
            if r["kind"] == "ref":
                continue
            if r["ok"]:
                table[(r["kind"], r["block_pass"])] = r
            else:
                g["not_counted"].append({"run": r["run"], "why": r["why"]})
        # A kind can be planned in a part of the block passes only (the second look of cell G runs four of the six
        # kinds). So every kind keeps its own list of complete block passes, and every comparison uses the block
        # passes in which each of its kinds has a complete run.
        planned = {k: sorted({r["block_pass"] for r in mine if r["kind"] == k}) for k in kinds}
        print("block passes planned: %s" % passes)
        for nc in g["not_counted"]:
            print("  not counted: %s (%s)" % (nc["run"], nc["why"]))
        print("  %-8s %s   mean" % ("kind", " ".join("%9s" % ("pass %d" % p) for p in passes)))
        for k in kinds:
            have = [p for p in planned[k] if (k, p) in table]
            vals = [table[(k, p)][key] for p in have]
            setting = next((r["setting"] for r in mine if r["kind"] == k), None)
            g["kinds"][k] = {"setting": setting, "values": vals, "passes": have, "mean": statistics.fmean(vals) if vals else None,
                             "tps_all": [table[(k, p)]["tps_all"] for p in have], "tps": [table[(k, p)]["tps"] for p in have],
                             "runs": [table[(k, p)]["run"] for p in have]}
            cells = " ".join("%9.3f" % table[(k, p)][key] if (k, p) in table else "%9s" % ("-" if p in planned[k] else "") for p in passes)
            print("  %-8s %s   %s" % (k, cells, "%9.3f" % statistics.fmean(vals) if vals else "-"))
        for no, name, ka, kb in COMPARISONS:
            # A cell with one copy per build (cell L) has no kinds c@slow and g@slow: a side keeps the kinds that the
            # cell has, and a comparison with an empty side (5 and 6) is left out.
            ka, kb = [k for k in ka if k in kinds], [k for k in kb if k in kinds]
            if not ka or not kb:
                continue
            both = ka + kb

            def differences(ps):
                d = []
                for p in ps:
                    a = statistics.fmean(table[(k, p)][key] for k in ka)
                    b = statistics.fmean(table[(k, p)][key] for k in kb)
                    d.append(a - b if measure == "pilot" else 100.0 * (a - b) / b)
                return d

            def side_mean(ks, ps):
                return statistics.fmean(statistics.fmean(table[(k, p)][key] for k in ks) for p in ps)

            # First look: the block passes 1 to 4. Second look: the block passes 5 to 8. The rule: a comparison that
            # the first look decides keeps that verdict. Only an open comparison is read again with all 8 block passes.
            look1 = [p for p in (1, 2, 3, 4) if all((k, p) in table for k in both)]
            look2 = [p for p in (5, 6, 7, 8) if all((k, p) in table for k in both)]
            c = {"no": no, "name": name, "a": ka, "b": kb, "passes": [], "verdict": "runs not complete", "plain": "runs not complete"}
            if len(look1) == 4:
                use, d = look1, differences(look1)
                mean, sd, lo, hi, v = verdict(d, limit)
                note = " (4 more block passes run once)" if v == "open" else ""
                if v == "open" and len(look2) == 4:
                    c["first_look"] = {"differences": d, "mean": mean, "sd": sd, "lo": lo, "hi": hi, "verdict": v, "pairs": 4}
                    print("  %d. %s\n     first look, A - B per block pass: %s %s\n     first look: mean %+.3f %s, sd %.3f, 4 pairs, interval %+.3f to %+.3f %s -> OPEN" % (
                        no, name, " ".join("%+.3f" % x for x in d), unit, mean, unit, sd, lo, hi, unit))
                    use = look1 + look2
                    d = differences(use)
                    mean, sd, lo, hi, v = verdict(d, limit)
                    note = " (second look, final%s)" % (": it stays open" if v == "open" else "")
                c.update(passes=use, differences=d, mean=mean, sd=sd, lo=lo, hi=hi, verdict=v, plain=plain(v, measure), pairs=len(d),
                         contains_zero=lo <= 0 <= hi, mean_a=side_mean(ka, use), mean_b=side_mean(kb, use))
                print("  %d. %s\n     A - B per block pass: %s %s\n     mean %+.3f %s, sd %.3f, %d pairs, interval %+.3f to %+.3f %s -> %s%s" % (
                    no, name, " ".join("%+.3f" % x for x in d), unit, mean, unit, sd, len(d), lo, hi, unit, c["plain"].upper(), note))
                if len(use) == 4 and look2:
                    # Decided by the first look. Later block passes of its kinds are shown for information. They change no verdict.
                    extra = differences(look2)
                    every = d + extra
                    c["extra"] = {"passes": look2, "differences": extra, "mean_all": statistics.fmean(every),
                                  "sd_all": statistics.stdev(every), "pairs_all": len(every)}
                    print("     for information, block passes %s: %s %s; all %d pairs: mean %+.3f %s, sd %.3f (the verdict of the first look stays)" % (
                        look2, " ".join("%+.3f" % x for x in extra), unit, len(every), c["extra"]["mean_all"], unit, c["extra"]["sd_all"]))
            else:
                print("  %d. %s: runs not complete (%d complete block passes of the first look, 4 needed)" % (no, name, len(look1)))
            g["comparisons"].append(c)
        # The noise rule is a rule per queue: the reference runs of one nightly package inside one queue span at most
        # the limit. Otherwise the pilot verdicts that use block passes of that queue are not used.
        for arm in sorted({r["arm"] for r in mine if r["kind"] == "ref"}):
            rr = [r for r in mine if r["kind"] == "ref" and r["arm"] == arm]
            vals = [r["layer_us"] for r in rr if r["ok"]]
            by_queue = {}
            for q in sorted({r["queue"] for r in rr}):
                qv = [r["layer_us"] for r in rr if r["ok"] and r["queue"] == q]
                span = max(qv) - min(qv) if len(qv) > 1 else None
                by_queue[q] = {"values": qv, "planned": sum(r["queue"] == q for r in rr), "span": span,
                               "noisy": span is not None and span > limit}
                print("  reference runs of nightly package %s in queue %s: %s us (%d of %d complete), span %s%s" % (
                    arm, q, ", ".join("%.2f" % v for v in qv), len(qv), by_queue[q]["planned"], "%.2f us" % span if span is not None else "-",
                    "  NOISY: above the limit, the pilot verdicts of this queue are not used" if by_queue[q]["noisy"] else ""))
            spans = [v["span"] for v in by_queue.values() if v["span"] is not None]
            g["refs"][arm] = {"values": vals, "planned": len(rr), "span": max(spans) if spans else None,
                              "noisy": any(v["noisy"] for v in by_queue.values()), "tps": [r["tps"] for r in rr if r["ok"]],
                              "by_queue": by_queue}
        result["groups"].append(g)
    js = opt("--json")
    if js:
        json.dump(result, open(js, "w"), indent=1)
        print("\nwrote " + js)


if __name__ == "__main__":
    main()
