#!/usr/bin/env python3
"""intel-amd-diff-20261202: read-out of test 1b of the plan muse-glimmer/status/PR5666-intel-amd-difference.md.

Words: tron = the inference program under test. Engine = one server process of tron with its 4 FPGA cards. Worker =
a CPU thread of an engine that computes attention. Huge page = a memory page of 1 GiB. Cell H = Muse Glimmer 30B,
the first engine alone, 4 users, 44 huge pages. Cell I = cell H with 16 huge pages. Arm E = the probe build with
array offsets that can be set, 70 workers. Arm B = the same program file with a resource map of 56 CPUs (55
workers). Side A = both work arrays at offset 512. Side B = both at 2304. Layer time = the time of one
software-attention layer in microseconds (us), from tron's own timers. T = the limit, 2.6 us.

The rule of test 1b (fixed in the record exec/intel-amd-diff-20261202/README.md before the runs):
  quantity   the layer time of the one engine of the run (0-2)
  part O     the control: cell H, arm E, runs H__E__p<45000 + 2k - 1> (side A) and p<45000 + 2k> (side B) for pair k
  part W     55 workers: cell H, arm B, runs H__B__p<43000 + 2k - 1> and p<43000 + 2k>
  part I     55 workers and 16 huge pages: cell I, arm B, runs I__B__p<44000 + 2k - 1> and p<44000 + 2k>
  sets       set s holds the pairs 4s - 3 to 4s. Its reference runs are the passes 45900 + 10s + r of the arms x and
             y in cell H, for r = 1, 2, 3.
  interval, verdict, one read, noisy set: as in test 1 (test1-readout.py, which this script imports)
The lines in percent of side B, with the limit 1.17 % of the Intel comparison, are an exploring read-out.

Second read-out of part I (added at the fix of the design, 2026-12-02 21:12 UTC, before any run of test 1b): the
words "a loss shows" are given when the whole interval of part I lies above zero. It uses the interval of the verdict.

Usage: test1b-readout.py [--sets "1 2 3 4"] [--parts OWI] [--json FILE]
       test1b-readout.py --stage2 [--sets "1 2 3 4 5 6 7 8"] [--json FILE]
  --parts I   the first queue of test 1b holds part I alone. Then the verdict of part I is the result, and a control
              is needed only when that verdict is not "differs, side A is slower" (the record gives the reason).
  --stage2    the second read of part I, from 32 pairs in 8 sets (stage 2 of the design). Every interval of this
              read uses the factor 0.4688: the 0.99375 quantile of Student's t with 31 degrees of freedom over the
              square root of 32. Two reads each get half of the error rate of one read in this way.
       test1b-readout.py --explore --parts WP --sets "5 6" [--json FILE]
  --explore   the follow-up of test 1b (added 2026-12-02 after its first queue): which of the two items changes the
              size of the loss. Part P = cell I, arm E (70 workers, 16 huge pages), runs I__E__p<48000 + 2k - 1>
              and p<48000 + 2k>. Every value of this read is exploring, and its verdict words decide nothing. The
              read also prints the two corners that earlier queues of the same day measured: the one-engine part of
              test 1 (70 workers, 44 huge pages, sets 1 3 4 5) and part I of test 1b (55 workers, 16 huge pages).
"""
import importlib.util
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("test1_readout", os.path.join(HERE, "test1-readout.py"))
T1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T1)
PARTS = (("control", "PART O, the control: 70 workers, 44 huge pages", "H", "E", 45000),
         ("workers_55", "PART W: 55 workers, 44 huge pages", "H", "B", 43000),
         ("intel_setup", "PART I: 55 workers, 16 huge pages (the set-up of the Intel runs)", "I", "B", 44000),
         ("hugepages_16", "PART P: 70 workers, 16 huge pages", "I", "E", 48000))
T_PERCENT = 1.17


def references(sets):
    out, noisy = {}, set()
    print("reference runs (nightly files x and y at their default setting, cell H): layer time of the run in us")
    for s in sets:
        for arm in ("x", "y"):
            vals = []
            for r in (1, 2, 3):
                try:
                    vals.append(T1.JW.totals(T1.L2, "H", arm, 45900 + 10 * s + r, "sw")[T1.PILOT])
                except SystemExit:
                    vals.append(None)
            got = [v for v in vals if v is not None]
            span = max(got) - min(got) if len(got) == 3 else None
            flag = span is not None and span > T1.T
            if flag or span is None:
                noisy.add(s)
            out["%d H %s" % (s, arm)] = {"layer_us": vals, "span_us": span, "noisy": flag}
            print("    set %d file %s: %s   span %s%s" % (
                s, arm, "  ".join("%.2f" % v if v is not None else "missing" for v in vals),
                "%.2f us" % span if span is not None else "- (not 3 complete runs)", "   NOISY (above T)" if flag else ""))
    return out, sorted(noisy)


def percent_line(r):
    d = [100.0 * (a - b) / b for a, b in zip(r["a"], r["b"])]
    i = T1.interval(d)
    lo, hi = i["lo"], i["hi"]
    word = ("differs, side A is slower" if lo > T_PERCENT else "differs, side A is faster" if hi < -T_PERCENT
            else "same" if -T_PERCENT < lo and hi < T_PERCENT else "open")
    print("    exploring, in percent of side B: mean %+.2f %%, interval %+.2f to %+.2f %%, against 1.17 %%: %s" % (i["mean"], lo, hi, word))
    return {"mean": i["mean"], "lo": lo, "hi": hi, "word": word}


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    stage2, explore = "--stage2" in argv, "--explore" in argv
    sets = [int(x) for x in opt("--sets", "1 2 3 4 5 6 7 8" if stage2 else "1 2 3 4").split()]
    need = 8 if stage2 else 4
    if stage2:
        T1.factor = lambda n: round(T1.t_quantile(0.99375, n - 1) / math.sqrt(n), 4)
        assert T1.factor(32) == 0.4688, "the factor of stage 2 is %.4f, and the design says 0.4688" % T1.factor(32)
    print("test 1b of the plan PR5666-intel-amd-difference.md: build E, both arrays at 512 (side A) against 2304 (side B), one engine")
    print("read %s from the sets %s" % (os.popen("date -u +%FT%TZ").read().strip(), " ".join(map(str, sets))))
    print()
    refs, noisy = references(sets)
    print()
    final = len(sets) == need and not noisy and not explore
    letters = "I" if stage2 else opt("--parts", "OWI")
    parts = [x for x in PARTS if x[1][5] in letters]
    if explore:
        print("EXPLORING BLOCK, the follow-up of test 1b: %d sets, %d pairs for each part (parts read: %s), noisy or incomplete sets: %s. "
              "Every value below is exploring. The verdict words decide nothing." % (
                  len(sets), 4 * len(sets), " ".join(letters), " ".join(map(str, noisy)) or "none"))
    elif final and stage2:
        print("RULE, STAGE 2: the second read of part I, from 8 sets and 32 pairs, no noisy set. Every interval uses the "
              "factor 0.4688 (the 0.99375 quantile of Student's t with 31 degrees of freedom over the square root of 32).")
    elif final:
        print("RULE: 4 sets, 16 pairs for each part, no noisy set. The verdicts below are the verdicts of test 1b (parts read: %s)." % " ".join(letters))
    else:
        print("INTERIM: the rule needs %d complete pairs from %d sets that are not noisy (sets read: %d, noisy or incomplete "
              "sets: %s). The verdict words below decide nothing." % (4 * need, need, len(sets), " ".join(map(str, noisy)) or "none"))
    print()
    out = {"sets": sets, "noisy_sets": noisy, "final": final, "T_us": T1.T, "references": refs, "parts": letters, "stage2": stage2,
           "explore": explore}
    for key, title, cell, arm, base in parts:
        out[key] = T1.compare(title, cell, T1.pairs_of(base, sets), "0-2", rule=True, arm=arm)
        if key == "intel_setup":
            shows = out[key]["lo"] > 0
            out[key]["loss_shows"] = shows
            print("    SECOND READ-OUT (does a loss show at all?): %s" % (
                "a loss shows. The whole interval lies above zero" if shows
                else "no loss shows by this read-out. The interval reaches zero or lies below it"))
        out[key]["percent"] = percent_line(out[key])
        print()
    c = out.get("control")
    names = [(key, name) for key, name in (("workers_55", "55 workers"), ("intel_setup", "55 workers and 16 huge pages")) if key in out]
    if final:
        if c is None:
            v, shows = out["intel_setup"]["verdict"], out["intel_setup"]["loss_shows"]
            res = "55 workers and 16 huge pages%s: %s" % (", second read from 32 pairs" if stage2 else "", v)
            res += ". Second read-out: %s" % ("a loss shows" if shows else "no loss shows")
            if stage2 or v == "differs, side A is slower":
                pass
            elif v == "open" and shows:
                res += " (only the size against the limit is undecided: the queue with three parts does not run, and stage 2 may add 16 pairs)"
            else:
                res += " (no control in this queue: the queue with the parts O, W and I decides)"
        elif c["verdict"] != "differs, side A is slower":
            res = "the control does not reproduce the loss: test 1b decides nothing"
        else:
            res = "; ".join("%s: %s" % (name, out[key]["verdict"]) for key, name in names)
        out["result"] = res
        print("RESULT OF TEST 1b: %s" % res)
        print()
    if explore:
        # The two corners that earlier queues measured, read with the same functions.
        print("The corners of earlier queues of the same day (16 pairs each):")
        out["corner_70_44"] = T1.compare("test 1, one engine: 70 workers, 44 huge pages", "H", T1.pairs_of(42000, [1, 3, 4, 5]), "0-2", arm="E")
        out["corner_55_16"] = T1.compare("test 1b, part I: 55 workers, 16 huge pages", "I", T1.pairs_of(44000, [1, 2, 3, 4]), "0-2", arm="B")
        print()
        cell = lambda r: "%+.2f us (%+.2f to %+.2f), side B %.2f us, %d pairs" % (r["mean"], r["lo"], r["hi"], r["mean_b"], r["n"])
        print("loss (side A minus side B) by workers and huge pages:")
        print("    70 workers, 44 huge pages: %s" % cell(out["corner_70_44"]))
        if "hugepages_16" in out:
            print("    70 workers, 16 huge pages: %s" % cell(out["hugepages_16"]))
        if "workers_55" in out:
            print("    55 workers, 44 huge pages: %s" % cell(out["workers_55"]))
        print("    55 workers, 16 huge pages: %s" % cell(out["corner_55_16"]))
        print()
    print("Exploring read-outs of the same runs. They decide nothing.")
    for key, name in ([(k, n) for k, n in (("workers_55", "part W"), ("intel_setup", "part I")) if k in out] if c else []):
        dd = [x - y for x, y in zip(c["d"], out[key]["d"])]
        r = T1.interval(dd)
        out["loss_control_minus_" + key] = dict(r, d=dd)
        print("loss of the control minus loss of %s, pair by pair: %s" % (name, " ".join("%+.2f" % x for x in dd)))
        print("    mean %+.3f us, sd %.3f us, interval %+.3f to %+.3f us (factor %.4f)" % (r["mean"], r["sd"], r["lo"], r["hi"], r["factor"]))
    print()
    for key, title, cell, arm, base in parts:
        out["join_wait_" + key] = T1.compare("join wait per job, " + title, cell, T1.pairs_of(base, sets), "0-2", key=T1.JOIN, unit="ticks", arm=arm)
        print()
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
