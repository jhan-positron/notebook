#!/usr/bin/env python3
"""intel-amd-followup-20261203: read-out of the queue "aq4" on delphi-3b35 (Intel CPU): the repeat of part G with 4 users.

Words: tron = the inference program under test. AMX = an instruction set of the Intel CPU. Test build YB = probe
build Y plus one offset switch for each of the five work arrays of the AMX code. Offset = the start address of an
array modulo 4,096 bytes. Setting N = test build YB with the arrays T, S, P and O at the places of the nightly build y
(score array S at 512). Setting N2 = setting N with the three stack arrays T, S and O moved by 1,792 bytes (score
array at 2,304). Cell T = Muse Glimmer 30B on one engine with 4 users. Layer time = the mean time of one
software-attention layer in us (microseconds), from tron's own timers. Decode rate = generated tokens per second per
user as the load client reports it. sd = standard deviation.

Rule (intel-queue.md, section "Repeat of part G with 4 users (queue aq4)", fixed before the first run):
  pair     two neighbouring runs of one round: one of setting N and one of setting N2, cell T, AMX on.
  value    N - N2 in percent of N2, 12 new pairs. Interval: mean plus and minus f times the sd of the 12 pair
           differences, f = t(0.9875, 11) / sqrt(12) = 0.7486.
  words    layer time: "same" (whole interval inside +-1.17 %), "differs" (whole interval outside), "open" (every
           other case). Decode rate: the same with +-0.85 %.
  source   the words come from the 12 new pairs alone. The 6 pairs of the queue aq2 keep their words.
  noisy    the three reference runs of the queue aq4 span more than 1.17 % of their mean layer time: no valid word.
  void     a run whose reported array addresses do not match its switches, or whose environment or sha256 is not the
           planned one. A void run makes the comparison invalid. A word needs every run of the comparison.
Read-outs without a rule: the 6 pairs of the queue aq2 and the 12 new pairs together, and the single runs of a side.

The script uses the functions of aq-readout.py for one run, the checks of a run, the reference runs and the pairs.
It changes nothing there.

Usage: aq-g2.py [--l2 DIR] [--json FILE]     the read-out of the queue aq4
       aq-g2.py [--l2 DIR] --old             desk check of this script: it reads the 6 pairs of the queue aq2 only.
                                             The values must equal part G, cell T, of aq-readout.py.
"""
import datetime
import importlib.util
import json
import os
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


AQ = module("aq_readout", os.path.join(HERE, "aq-readout.py"))
G2 = json.loads(subprocess.run([sys.executable, "-B", os.path.join(HERE, "make-g2-spec.py"), "json"],
                               capture_output=True, text=True, check=True).stdout)
CELL = G2["cell"]
assert G2["placement_n"] == AQ.PLAN["placement_n"] and G2["placement_n2"] == AQ.PLAN["placement_n2"] and G2["arm"] == AQ.ARM
OLD = {"pass": AQ.PLAN["pass_n"][CELL], "rounds": AQ.PLAN["rounds_d"], "refs": AQ.PLAN["refs_c"], "queue": "aq2"}


def read(l2, plan, title):
    """The reference runs and the pairs of one queue: (reference runs, comparison)."""
    refs = AQ.references(l2, plan["refs"], plan["queue"])
    c = AQ.pairs(l2, title, CELL, plan["pass"]["N"], plan["pass"]["N2"], "N", "N2", G2["placement_n"], G2["placement_n2"],
                 plan["rounds"], refs=refs, queue=plan["queue"])
    return refs, c


def side(vals):
    """Mean, sd and span of the single runs of one side. sd and span in percent of the mean."""
    m = statistics.fmean(vals)
    return {"n": len(vals), "mean": m, "min": min(vals), "max": max(vals),
            "sd_percent": 100.0 * statistics.stdev(vals) / m if len(vals) > 1 else None, "span_percent": 100.0 * (max(vals) - min(vals)) / m}


def sides(c, key, unit, fmt):
    """The single runs of both sides of one comparison, for one quantity."""
    q = c.get(key) or {}
    out = {}
    for name, k in (("N", "first"), ("N2", "second")):
        if q.get(k):
            s = out[name] = side(q[k])
            print(("      %-2s  %d runs: mean " + fmt + " %s, lowest " + fmt + ", highest " + fmt + ", sd %s %% of the mean, span %.3f %% of the mean") % (
                name, s["n"], s["mean"], unit, s["min"], s["max"], "no value" if s["sd_percent"] is None else "%.3f" % s["sd_percent"], s["span_percent"]))
    return out


def main():
    args = sys.argv[1:]
    l2 = AQ.L2
    if "--l2" in args:
        i = args.index("--l2")
        l2 = args[i + 1]
        del args[i:i + 2]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if "--old" in args:
        print("desk check of aq-g2.py: the 6 pairs of the queue aq2 (part G, cell T), read with the code of the repeat. Read %s, run folder %s" % (now, l2))
        read(l2, OLD, "cell %s (users: %d): N - N2 in percent of N2" % (CELL, AQ.USERS[CELL]))
        return
    jpath = args[args.index("--json") + 1] if "--json" in args else None
    out = {"read": now, "l2": l2, "plan": G2, "old_plan": OLD}
    print("queue %s on delphi-3b35 (Intel CPU): the repeat of part G with %d users, test build YB with AMX on. Read %s, run folder %s" % (
        G2["queue"], AQ.USERS[CELL], now, l2))
    print("setting N:  %s" % " ".join("%s=%d" % (a, G2["placement_n"][a]) for a in AQ.ARRAYS))
    print("setting N2: %s" % " ".join("%s=%d" % (a, G2["placement_n2"][a]) for a in AQ.ARRAYS))
    try:
        refs, c = read(l2, G2, "the repeat, cell %s (users: %d): N - N2 in percent of N2, %d new pairs" % (CELL, AQ.USERS[CELL], G2["rounds"]))
        out["references"], out["part_g2"] = refs, c
        names = AQ.listed_runs(l2, G2["queue"])
        late = [r for r in names if r not in AQ.RUNS]
        out["runs_listed"] = {"listed": len(names), "complete": len(names) - len(late), "not_complete": late}
        out["complete"] = bool(names) and not late
        print("The queue %s: %d of %d runs of its run list are complete%s" % (G2["queue"], len(names) - len(late), len(names), "" if not late else (
            ". NOT COMPLETE: %s%s" % (" ".join(late[:6]), "" if len(late) <= 6 else " and %d more" % (len(late) - 6)))))
        print()
        print("read-outs without a rule")
        print("    single runs of the repeat, layer time:")
        out["sides"] = {"layer": sides(c, "layer", "us", "%.2f")}
        print("    single runs of the repeat, decode rate:")
        out["sides"]["rate"] = sides(c, "rate", "tokens/s", "%.3f")
        print()
        print("the 6 pairs of the queue aq2 (part G, cell %s), read again with the same code" % CELL)
        refs_old, c_old = read(l2, OLD, "cell %s (users: %d): N - N2 in percent of N2" % (CELL, AQ.USERS[CELL]))
        out["references_old"], out["old"] = refs_old, c_old
        print("    single runs of the queue aq2, layer time:")
        out["sides_old"] = {"layer": sides(c_old, "layer", "us", "%.2f")}
        out["all"] = {}
        if c.get("complete") and c_old.get("complete") and not c.get("void") and not c_old.get("void"):
            print()
            print("all %d pairs together (no rule, no word: the repeat was decided after the 6 pairs were read)" % (c["rounds"] + c_old["rounds"]))
            for key, name in (("layer", "layer time"), ("rate", "decode rate"), ("kernel", "kernel time for each key token")):
                d = c_old[key]["d"] + c[key]["d"]
                r = out["all"][key] = dict(AQ.FQ.interval(d), d=d)
                print("    %s: mean %+.3f %%, sd %.3f %%, interval %+.3f to %+.3f %% (factor %.4f, %d pairs)" % (
                    name, r["mean"], r["sd"], r["lo"], r["hi"], r["factor"], r["n"]))
        print()
        print("SUMMARY of the queue %s:" % G2["queue"])
        if refs["void"]:
            print("  NO VALID WORD: void reference run %s." % " ".join(refs["void"]))
        elif not refs["complete"]:
            print("  NO WORD yet: the reference runs of the queue %s are not complete (%d of %d)." % (
                G2["queue"], sum(1 for v in refs["layer_us"] if v is not None), len(refs["layer_us"])))
        elif refs["noisy"]:
            print("  NO VALID WORD: the queue %s is noisy by the rule of its reference runs (span %.2f %%, limit %.2f %%)." % (
                G2["queue"], refs["span_percent"], AQ.T_LAYER))
        else:
            print("  The reference runs of the queue %s are complete and not noisy (span %.2f %%, limit %.2f %%)." % (G2["queue"], refs["span_percent"], AQ.T_LAYER))
        AQ.summary_line("repeat of part G, cell %s, the nightly layout with the score array at %d - the same with the score array at %d, %d new pairs" % (
            CELL, G2["placement_n"]["S"], G2["placement_n2"]["S"], G2["rounds"]), c)
        AQ.summary_line("part G of the queue aq2, cell %s, %d pairs, read again" % (CELL, OLD["rounds"]), c_old)
    finally:
        out["runs"] = AQ.RUNS
        if sys.exc_info()[0] is not None:
            out["read_error"] = repr(sys.exc_info()[1])
        if jpath:
            json.dump(out, open(jpath, "w"), indent=1, default=str)
            print("stored: %s" % jpath)


if __name__ == "__main__":
    main()
