#!/usr/bin/env python3
"""intel-amd-followup-20261203: read-out of the queues "aq5" and "aq6" on delphi-3b35 (Intel CPU): the confirmation
runs of placement 14 of the scan.

Words: tron = the inference program under test. AMX = an instruction set of the Intel CPU. Test build YB = probe
build Y plus one offset switch for each of the five work arrays of the AMX code (Q, T, S, P, O). Offset = the start
address of an array modulo 4,096 bytes. Placement = one set of five offsets. Placement 0 = the base placement of the
scan. Placement 14 = the placement of the scan with the highest mean difference over the two passes with 4 users.
Cell T = Muse Glimmer 30B on one engine with 4 users. Cell X = the same with 16 users. Layer time = the mean time of
one software-attention layer in us (microseconds), from tron's own timers. Decode rate = generated tokens per second
per user as the load client reports it. sd = standard deviation.

Rule (intel-queue.md, section "Confirmation runs of placement 14 (queues aq5 and aq6)", fixed before the first run):
  pair     two neighbouring runs of one round: one at placement 14 and one at placement 0, test build YB, AMX on.
  value    placement 14 - placement 0 in percent of placement 0, 12 new pairs. Interval: mean plus and minus f times
           the sd of the 12 pair differences, f = t(0.9875, 11) / sqrt(12) = 0.7486.
  words    layer time: "same" (whole interval inside +-1.17 %), "differs" (whole interval outside), "open" (every
           other case). Decode rate: the same with +-0.85 %.
  second   for the layer time alone: "a small difference is confirmed" when the first word is "same" or "open" and
           the whole interval lies above 0. "not confirmed" when the interval holds 0 or lies below 0. No second
           word with the first word "differs".
  source   the words come from the 12 new pairs alone. The word of the two passes of the scan stays.
  noisy    the three reference runs of the queue span more than 1.17 % of their mean layer time: no valid word.
  void     a run whose reported array addresses do not match its switches, or whose environment or sha256 is not the
           planned one. A void run makes the comparison invalid. A word needs every run of the comparison.
  stage 2  the queue aq6 (cell X, 16 users) runs when stage 1 (queue aq5, cell T) gives "differs" or "a small
           difference is confirmed". It does not run in every other case, a queue without a valid word included.
Read-outs without a rule: the single runs of a side, the kernel time, the CPU of the engine thread work_queue.

The script uses the functions of aq-readout.py for one run, the checks of a run, the reference runs and the pairs.
It changes nothing there.

Usage: aq-p14.py aq5 [--l2 DIR] [--json FILE]     the read-out of one stage (aq5 or aq6)
       aq-p14.py --words                          desk check of the two words on fixed intervals
"""
import datetime
import importlib.util
import json
import os
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIRMED = "a small difference is confirmed"
NOT_CONFIRMED = "not confirmed"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


def second_word(word, lo, hi):
    """The second word of the rule for the layer time. None with the first word "differs"."""
    if word.startswith("differs"):
        return None
    return CONFIRMED if lo > 0 else NOT_CONFIRMED


def stage2_runs(valid, word, second):
    """Whether the rule asks for stage 2: only with a valid word of stage 1 that is "differs" or the confirmed second word."""
    return bool(valid) and (word.startswith("differs") or second == CONFIRMED)


def side(vals):
    """Mean, sd and span of the single runs of one side. sd and span in percent of the mean."""
    m = statistics.fmean(vals)
    return {"n": len(vals), "mean": m, "min": min(vals), "max": max(vals),
            "sd_percent": 100.0 * statistics.stdev(vals) / m if len(vals) > 1 else None, "span_percent": 100.0 * (max(vals) - min(vals)) / m}


def sides(c, key, unit, fmt):
    """The single runs of both sides of the comparison, for one quantity."""
    q = c.get(key) or {}
    out = {}
    for name, k in (("P14", "first"), ("P0", "second")):
        if q.get(k):
            s = out[name] = side(q[k])
            print(("      %-3s %d runs: mean " + fmt + " %s, lowest " + fmt + ", highest " + fmt + ", sd %s %% of the mean, span %.3f %% of the mean") % (
                name, s["n"], s["mean"], unit, s["min"], s["max"], "no value" if s["sd_percent"] is None else "%.3f" % s["sd_percent"], s["span_percent"]))
    return out


def words_check():
    """Desk check of the two words and of the stage 2 decision on fixed intervals. Exit code 1 when a case fails."""
    cases = (("same", 0.30, 0.90, CONFIRMED, True), ("same", -0.20, 0.40, NOT_CONFIRMED, False), ("same", 0.0, 0.50, NOT_CONFIRMED, False),
             ("same", -0.90, -0.10, NOT_CONFIRMED, False), ("open", 0.50, 1.30, CONFIRMED, True), ("open", -0.10, 1.30, NOT_CONFIRMED, False),
             ("differs", 1.20, 1.90, None, True), ("differs, first higher", 1.20, 1.90, None, True))
    bad = 0
    for word, lo, hi, want2, want_stage in cases:
        got2 = second_word(word, lo, hi)
        got_stage = stage2_runs(True, word, got2)
        ok = got2 == want2 and got_stage == want_stage and not stage2_runs(False, word, got2)
        bad += not ok
        print("%-4s first word %-22s interval %+.2f to %+.2f: second word %s, stage 2 %s" % (
            "ok" if ok else "FAIL", word, lo, hi, got2, "runs" if got_stage else "does not run"))
    print("desk check of the words: %d of %d cases as expected" % (len(cases) - bad, len(cases)))
    return 1 if bad else 0


def main():
    args = sys.argv[1:]
    if "--words" in args:
        raise SystemExit(words_check())
    if not args or args[0] not in ("aq5", "aq6"):
        raise SystemExit(__doc__)
    queue = args[0]
    AQ = module("aq_readout", os.path.join(HERE, "aq-readout.py"))
    P = json.loads(subprocess.run([sys.executable, "-B", os.path.join(HERE, "make-p14-spec.py"), "json", queue],
                                  capture_output=True, text=True, check=True).stdout)
    cell = P["cell"]
    assert P["arm"] == AQ.ARM and P["placement_14"] == AQ.PL[P["placement"]] and P["placement_0"] == AQ.PL[0] and P["users"] == AQ.USERS[cell]
    l2 = AQ.L2
    if "--l2" in args:
        i = args.index("--l2")
        l2 = args[i + 1]
        del args[i:i + 2]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    jpath = args[args.index("--json") + 1] if "--json" in args else None
    out = {"read": now, "l2": l2, "plan": P}
    print("queue %s on delphi-3b35 (Intel CPU): confirmation runs of placement %d of the scan with %d users, test build YB with AMX on. Read %s, run folder %s" % (
        queue, P["placement"], P["users"], now, l2))
    print("placement %d: %s" % (P["placement"], " ".join("%s=%d" % (a, P["placement_14"][a]) for a in AQ.ARRAYS)))
    print("placement 0:  %s" % " ".join("%s=%d" % (a, P["placement_0"][a]) for a in AQ.ARRAYS))
    try:
        refs = AQ.references(l2, P["refs"], queue)
        c = AQ.pairs(l2, "cell %s (users: %d): placement %d - placement 0 in percent of placement 0, %d new pairs" % (cell, P["users"], P["placement"], P["rounds"]),
                     cell, P["pass"]["P14"], P["pass"]["P0"], "P14", "P0", P["placement_14"], P["placement_0"], P["rounds"], refs=refs, queue=queue)
        out["references"], out["part"] = refs, c
        names = AQ.listed_runs(l2, queue)
        late = [r for r in names if r not in AQ.RUNS]
        out["runs_listed"] = {"listed": len(names), "complete": len(names) - len(late), "not_complete": late}
        out["complete"] = bool(names) and not late
        print("The queue %s: %d of %d runs of its run list are complete%s" % (queue, len(names) - len(late), len(names), "" if not late else (
            ". NOT COMPLETE: %s%s" % (" ".join(late[:6]), "" if len(late) <= 6 else " and %d more" % (len(late) - 6)))))
        valid = out["complete"] and c.get("complete") and not c.get("no_verdict")
        out["valid"] = bool(valid)
        L = c.get("layer") or {}
        second = second_word(L["word"], L["lo"], L["hi"]) if valid else None
        out["second_word"] = second
        out["stage2_runs"] = stage2_runs(valid, L.get("word") or "", second) if queue == "aq5" else None
        print()
        print("read-outs without a rule")
        print("    single runs, layer time:")
        out["sides"] = {"layer": sides(c, "layer", "us", "%.2f")}
        print("    single runs, decode rate:")
        out["sides"]["rate"] = sides(c, "rate", "tokens/s", "%.3f")
        print()
        print("SUMMARY of the queue %s:" % queue)
        if refs["void"]:
            print("  NO VALID WORD: void reference run %s." % " ".join(refs["void"]))
        elif not refs["complete"]:
            print("  NO WORD yet: the reference runs of the queue %s are not complete (%d of %d)." % (
                queue, sum(1 for v in refs["layer_us"] if v is not None), len(refs["layer_us"])))
        elif refs["noisy"]:
            print("  NO VALID WORD: the queue %s is noisy by the rule of its reference runs (span %.2f %%, limit %.2f %%)." % (queue, refs["span_percent"], AQ.T_LAYER))
        else:
            print("  The reference runs of the queue %s are complete and not noisy (span %.2f %%, limit %.2f %%)." % (queue, refs["span_percent"], AQ.T_LAYER))
        AQ.summary_line("confirmation of placement %d, cell %s, placement %d - placement 0, %d new pairs" % (P["placement"], cell, P["placement"], P["rounds"]), c)
        if valid:
            print("  SECOND WORD of the layer time: %s" % (second or "none (the first word is differs)"))
            if queue == "aq5":
                print("  STAGE 2 (queue aq6, 16 users): the rule says that it %s." % ("RUNS" if out["stage2_runs"] else "does NOT run"))
        else:
            print("  NO SECOND WORD: %s. %s" % (c.get("no_verdict") or "the queue is not complete", "Stage 2 does NOT run by the rule." if queue == "aq5" and out["complete"] else ""))
    finally:
        out["runs"] = AQ.RUNS if "AQ" in dir() else {}
        if sys.exc_info()[0] is not None:
            out["read_error"] = repr(sys.exc_info()[1])
        if jpath:
            json.dump(out, open(jpath, "w"), indent=1, default=str)
            print("stored: %s" % jpath)


if __name__ == "__main__":
    main()
