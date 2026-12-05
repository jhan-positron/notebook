#!/usr/bin/env python3
"""intel-amd-followup-20261203: the count of slow starts in the queues "aq5" and "aq7" on delphi-3b35 (Intel CPU).

Words: tron = the inference program under test. AMX = an instruction set of the Intel CPU. Test build YB = probe
build Y plus one offset switch for each of the five work arrays of the AMX code (Q, T, S, P, O). Offset = the start
address of an array modulo 4,096 bytes. Placement = one set of five offsets. Placement 0 = the base placement of the
scan. Placement 14 = the placement of the scan with the highest mean difference over the two passes with 4 users.
Setting N = test build YB at the places that the nightly build y has. Setting N2 = setting N with the three stack
arrays T, S and O moved by 1,792 bytes. Cell T = Muse Glimmer 30B on one engine with 4 users. A start = one start of
the engine with one run of the load. Layer time = the mean period from the attention job of one layer to the job of
the next layer on worker 0, in us (microseconds), from tron's own timers. Decode rate = generated tokens per second
per user as the load client reports it.

Rule (intel-queue.md, section "Count of slow starts (queues aq5 and aq7)", fixed before the first run of the queue
aq7 and before a run of the queue aq5 was read):
  sides    base side: placement 0 in the queue aq5, setting N in the queue aq7.
           test side: placement 14 in the queue aq5, setting N2 in the queue aq7.
  limit    the median layer time of the runs of the base side of the queue, times 1.006.
  slow     a run of either side whose layer time lies above the limit.
  value    the count of slow starts of each side.
  test     Fisher's exact test with one side (more slow starts at the test side) on the two counts.
  words    "more slow starts at the test side" when p is at or below 0.05. "not shown" in every other case.
  valid    a word needs a complete queue without a void run that is not noisy by its reference runs.
  source   the new runs alone. The words of the means stay. The pairs of the queue aq7 get no word for their mean.
Read-outs without a rule: the mean of the pair differences in the queue aq7, the two groups of each side (layer
time, decode rate, kernel time), the rounds of the slow starts, the CPU of the engine thread work_queue.

The script uses the functions of aq-readout.py for one run, the checks of a run, the reference runs and the pairs.
It changes nothing there.

Usage: aq-slow.py aq5|aq7 [--l2 DIR] [--json FILE]     the count of one queue
       aq-slow.py --desk                               desk check of the count rule and of the test on fixed lists
"""
import contextlib
import datetime
import importlib.util
import io
import json
import os
import statistics
import subprocess
import sys
from math import comb

HERE = os.path.dirname(os.path.abspath(__file__))
FACTOR = 1.006
P_LIMIT = 0.05
MORE = "more slow starts at the test side"
NOT_SHOWN = "not shown"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def fisher_one_sided(a, n1, b, n2):
    """Fisher's exact test with one side: the chance of a or more slow starts among the n1 runs of the test side, when
    a + b slow starts fall by chance on the n1 + n2 runs of both sides."""
    tot = a + b
    return sum(comb(n1, k) * comb(n2, tot - k) for k in range(a, min(n1, tot) + 1) if tot - k <= n2) / comb(n1 + n2, tot)


def p_text(p):
    """The p value as text. A value below 0.0001 is not printed as 0.0000."""
    return ("p = %.4f" % p) if p >= 0.0001 else "p below 0.0001"


def count_rule(test, base):
    """The rule of the count on the layer times of the two sides."""
    med = statistics.median(base)
    lim = med * FACTOR
    a = [i + 1 for i, v in enumerate(test) if v > lim]
    b = [i + 1 for i, v in enumerate(base) if v > lim]
    p = fisher_one_sided(len(a), len(test), len(b), len(base))
    return {"median_base": med, "limit": lim, "factor": FACTOR, "test": {"n": len(test), "slow": len(a), "slow_rounds": a},
            "base": {"n": len(base), "slow": len(b), "slow_rounds": b}, "p": p, "p_limit": P_LIMIT, "word": MORE if p <= P_LIMIT else NOT_SHOWN}


def desk():
    """Desk check: the rule on the runs of the queues aq4 and aq2 (seen before the rule), and on made lists."""
    n_aq4 = [226.37, 227.20, 225.95, 225.34, 226.31, 227.09, 227.00, 227.41, 227.74, 226.47, 227.68, 226.94]
    n2_aq4 = [225.64, 225.55, 225.75, 225.92, 228.74, 226.04, 228.89, 226.37, 228.45, 228.77, 226.85, 226.54]
    n_aq2 = [226.93, 226.73, 226.63, 226.87, 226.21, 226.35]
    n2_aq2 = [228.28, 228.77, 225.79, 229.36, 226.23, 227.70]
    flat = [226.0 + 0.05 * i for i in range(20)]
    five = [229.0] * 5 + [226.2] * 15
    six = [229.0] * 6 + [226.2] * 14
    one = [229.0] + [226.0 + 0.05 * i for i in range(19)]
    cases = (("queue aq4, N2 against N", n2_aq4, n_aq4, 4, 0, 0.0466, MORE), ("queue aq2, N2 against N", n2_aq2, n_aq2, 3, 0, 0.0909, NOT_SHOWN),
             ("equal sides", flat, flat, 0, 0, 1.0, NOT_SHOWN), ("5 slow against 0 of 20", five, flat, 5, 0, 0.0236, MORE),
             ("5 slow against 1 of 20", five, one, 5, 1, 0.0909, NOT_SHOWN), ("6 slow against 1 of 20", six, one, 6, 1, 0.0457, MORE),
             ("the base side has the slow starts", flat, five, 0, 5, 1.0, NOT_SHOWN))
    bad = 0
    for name, test, base, wa, wb, wp, ww in cases:
        r = count_rule(test, base)
        ok = r["test"]["slow"] == wa and r["base"]["slow"] == wb and abs(r["p"] - wp) < 0.00051 and r["word"] == ww
        bad += not ok
        print("%-4s %-34s limit %.2f us, slow %d of %d against %d of %d, p = %.4f: %s" % (
            "ok" if ok else "FAIL", name, r["limit"], r["test"]["slow"], r["test"]["n"], r["base"]["slow"], r["base"]["n"], r["p"], r["word"]))
    for (a, n1, b, n2), want in (((4, 12, 0, 12), 495 / 10626), ((7, 18, 0, 18), 31824 / 8347680), ((0, 20, 0, 20), 1.0), ((20, 20, 0, 20), 1 / comb(40, 20))):
        ok = abs(fisher_one_sided(a, n1, b, n2) - want) < 1e-12
        bad += not ok
        print("%-4s Fisher's test %d of %d against %d of %d: p = %.6g" % ("ok" if ok else "FAIL", a, n1, b, n2, fisher_one_sided(a, n1, b, n2)))
    print("desk check of the count rule: %d of %d cases as expected" % (len(cases) + 4 - bad, len(cases) + 4))
    return 1 if bad else 0


def group(xs, name):
    """Mean layer time, decode rate and kernel time of a group of runs (a read-out without a rule)."""
    if not xs:
        print("      %-26s no run" % name)
        return None
    g = {"n": len(xs), "layer_us": statistics.fmean(x["layer_us"] for x in xs), "tps": statistics.fmean(x["tps"] for x in xs),
         "kernel": statistics.fmean(x["kernel"] for x in xs), "layer_min": min(x["layer_us"] for x in xs), "layer_max": max(x["layer_us"] for x in xs),
         "wq_cpu": [x["wq_cpu"] for x in xs]}
    print("      %-26s %2d runs: layer time %.2f us (%.2f to %.2f), decode rate %.3f tokens/s, kernel time %.2f ticks for each key token, CPU of work_queue %s" % (
        name, g["n"], g["layer_us"], g["layer_min"], g["layer_max"], g["tps"], g["kernel"], " ".join(str(c) for c in g["wq_cpu"])))
    return g


def main():
    args = sys.argv[1:]
    if "--desk" in args:
        raise SystemExit(desk())
    if not args or args[0] not in ("aq5", "aq7"):
        raise SystemExit(__doc__)
    queue = args[0]
    AQ = module("aq_readout", os.path.join(HERE, "aq-readout.py"))
    if queue == "aq5":
        P = json.loads(subprocess.run([sys.executable, "-B", os.path.join(HERE, "make-p14-spec.py"), "json", queue], capture_output=True, text=True, check=True).stdout)
        names = ("placement %d" % P["placement"], "placement 0")
        short = ("P14", "P0")
        passes = (P["pass"]["P14"], P["pass"]["P0"])
        places = (P["placement_14"], P["placement_0"])
        assert places[0] == AQ.PL[P["placement"]] and places[1] == AQ.PL[0]
    else:
        P = json.loads(subprocess.run([sys.executable, "-B", os.path.join(HERE, "make-slow-spec.py"), "json"], capture_output=True, text=True, check=True).stdout)
        names = ("setting N2", "setting N")
        short = ("N2", "N")
        passes = (P["pass"]["N2"], P["pass"]["N"])
        places = (P["placement_n2"], P["placement_n"])
    cell = P["cell"]
    assert P["queue"] == queue and P["arm"] == AQ.ARM and P["users"] == AQ.USERS[cell]
    l2 = AQ.L2
    if "--l2" in args:
        i = args.index("--l2")
        l2 = args[i + 1]
        del args[i:i + 2]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    jpath = args[args.index("--json") + 1] if "--json" in args else None
    out = {"read": now, "l2": l2, "queue": queue, "plan": P, "sides": {"test": names[0], "base": names[1]}, "mean_has_rule": queue == "aq5"}
    print("queue %s on delphi-3b35 (Intel CPU): count of slow starts with %d users, test build YB with AMX on. Read %s, run folder %s" % (queue, P["users"], now, l2))
    print("test side, %s: %s" % (names[0], " ".join("%s=%d" % (a, places[0][a]) for a in AQ.ARRAYS)))
    print("base side, %s: %s" % (names[1], " ".join("%s=%d" % (a, places[1][a]) for a in AQ.ARRAYS)))
    try:
        refs = AQ.references(l2, P["refs"], queue)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            c = AQ.pairs(l2, "cell %s (users: %d): %s - %s in percent of %s, %d rounds" % (cell, P["users"], names[0], names[1], names[1], P["rounds"]),
                         cell, passes[0], passes[1], short[0], short[1], places[0], places[1], P["rounds"], refs=refs, queue=queue)
        for line in buf.getvalue().splitlines():
            if "VERDICT" in line:
                # the word of the mean: the queue aq5 has it from aq-p14.py. The queue aq7 has no rule for the mean.
                print("      (the word of the mean is not part of this read-out%s)" % ("" if queue == "aq5" else ": the queue aq7 has no rule for the mean"))
            else:
                print(line)
        if queue != "aq5":
            for key in ("layer", "rate", "kernel"):
                (c.get(key) or {}).pop("word", None)
        out["references"], out["part"] = refs, c
        listed = AQ.listed_runs(l2, queue)
        late = [r for r in listed if r not in AQ.RUNS]
        out["runs_listed"] = {"listed": len(listed), "complete": len(listed) - len(late), "not_complete": late}
        out["complete"] = bool(listed) and not late
        print("The queue %s: %d of %d runs of its run list are complete%s" % (queue, len(listed) - len(late), len(listed), "" if not late else (
            ". NOT COMPLETE: %s%s" % (" ".join(late[:6]), "" if len(late) <= 6 else " and %d more" % (len(late) - 6)))))
        valid = bool(out["complete"] and c.get("complete") and not c.get("no_verdict"))
        out["valid"] = valid
        L = c.get("layer") or {}
        test, base = L.get("first") or [], L.get("second") or []
        print()
        if len(test) == P["rounds"] and len(base) == P["rounds"]:
            r = out["count"] = count_rule(test, base)
            print("count of slow starts (rule)")
            print("    median layer time of the base side (%s): %.2f us. Limit (median times %.3f): %.2f us" % (names[1], r["median_base"], FACTOR, r["limit"]))
            for side, vals, key in ((names[0], test, "test"), (names[1], base, "base")):
                print("    %-13s %s" % (side, " ".join(("%.2f*" if v > r["limit"] else "%.2f ") % v for v in vals)))
                print("    %-13s slow starts: %d of %d%s" % ("", r[key]["slow"], r[key]["n"], (" (rounds %s)" % " ".join(map(str, r[key]["slow_rounds"]))) if r[key]["slow"] else ""))
            print("    Fisher's exact test with one side: %s (limit %.2f)" % (p_text(r["p"]), P_LIMIT))
            print()
            print("read-outs without a rule")
            runs = {}
            for s, p0, place in ((short[0], passes[0], places[0]), (short[1], passes[1], places[1])):
                runs[s] = [AQ.RUNS.get("%s__%s__p%d" % (cell, AQ.ARM, p0 + k)) for k in range(1, P["rounds"] + 1)]
            G = out["groups"] = {}
            for s, name in zip(short, names):
                xs = [x for x in runs[s] if x]
                G[s] = {"slow": group([x for x in xs if x["layer_us"] > r["limit"]], "%s, slow starts" % name),
                        "other": group([x for x in xs if x["layer_us"] <= r["limit"]], "%s, other starts" % name)}
            if L.get("mean") is not None:
                print("    mean of the pair differences of the layer time (%s - %s): %+.3f %% (interval %+.3f to %+.3f %%, factor %.4f, %d pairs)%s" % (
                    names[0], names[1], L["mean"], L["lo"], L["hi"], L["factor"], L["n"], "" if queue == "aq5" else ". No rule and no word"))
        else:
            print("count of slow starts: no value yet (%d of %d runs of the test side, %d of %d of the base side)" % (len(test), P["rounds"], len(base), P["rounds"]))
        print()
        print("SUMMARY of the count, queue %s:" % queue)
        if refs["void"]:
            print("  NO VALID WORD: void reference run %s." % " ".join(refs["void"]))
        elif not refs["complete"]:
            print("  NO WORD yet: the reference runs of the queue %s are not complete (%d of %d)." % (queue, sum(1 for v in refs["layer_us"] if v is not None), len(refs["layer_us"])))
        elif refs["noisy"]:
            print("  NO VALID WORD: the queue %s is noisy by the rule of its reference runs (span %.2f %%, limit %.2f %%)." % (queue, refs["span_percent"], AQ.T_LAYER))
        else:
            print("  The reference runs of the queue %s are complete and not noisy (span %.2f %%, limit %.2f %%)." % (queue, refs["span_percent"], AQ.T_LAYER))
        if valid and out.get("count"):
            r = out["count"]
            out["word"] = r["word"]
            print("  COUNT: %s %d of %d slow starts, %s %d of %d, %s. WORD: %s" % (names[0], r["test"]["slow"], r["test"]["n"], names[1], r["base"]["slow"], r["base"]["n"], p_text(r["p"]), r["word"]))
        else:
            out["word"] = None
            print("  NO WORD of the count: %s." % (c.get("no_verdict") or "the queue is not complete"))
    finally:
        out["runs"] = AQ.RUNS if "AQ" in dir() else {}
        if sys.exc_info()[0] is not None:
            out["read_error"] = repr(sys.exc_info()[1])
        if jpath:
            json.dump(out, open(jpath, "w"), indent=1, default=str)
            print("stored: %s" % jpath)


if __name__ == "__main__":
    main()
