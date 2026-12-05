#!/usr/bin/env python3
"""amd-mech-20261130: event counts of the worker threads in several settings, as one table (counter runs C2).

Words: tron = the inference program under test. PMC event = an event that a performance counter of the CPU counts.
Work counter = the event fp_ret_sse_avx_ops.bfloat_mac_flops (bf16 multiply-add operations); only the dot products of
the attention kernel execute such operations. Rate of an event = its count divided by the work counter of the same
engine and run, times one million. Setting = one letter of the run list (the label of a line has the form
"<block> <group> <setting> r<repeat>: <text>").

Input: the run list (spec file of queue-extra.sh) and per run the files logs/<run>.<engine>.perfstat that the hook
PERFSTAT wrote. Output: per event one row with the rates of every setting (one value per engine). A run is left out,
and named, when its marker is missing, when an engine has no count file, or when an event was not counted for the
whole window. The script decides nothing about a cause.

Usage: counter-table.py --l2 DIR --spec FILE [--json FILE]
"""
import collections
import glob
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    argv = sys.argv[1:]

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    spec = importlib.util.spec_from_file_location("counter_summary", os.path.join(HERE, "counter-summary.py"))
    cs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cs)
    l2 = opt("--l2")
    rates = collections.defaultdict(lambda: collections.defaultdict(list))    # event -> setting -> rates
    work = collections.defaultdict(list)
    group_of, texts, left_out, settings = {}, {}, [], []
    for line in open(opt("--spec")):
        if line.startswith("#") or not line.strip():
            continue
        p, cell, arm, rounds, env, hooks, label = line.rstrip("\n").split("|")
        m = re.match(r"\S+ (g\d+) (\S+) r(\d+): (.*)", label)
        run, group, setting = "%s__%s__p%s" % (cell, arm, p), m.group(1), m.group(2)
        texts[setting] = m.group(4).split(";")[-1].strip()
        if setting not in settings:
            settings.append(setting)
        files = sorted(glob.glob(os.path.join(l2, "logs", run + ".*.perfstat")))
        if not os.path.exists(os.path.join(l2, run + ".ok")) or not files:
            left_out.append("%s (%s %s): no complete run" % (run, group, setting))
            continue
        for f in files:
            c = cs.read_counts(f)
            if isinstance(c, str) or not c.get(cs.WORK):
                left_out.append("%s (%s %s): %s" % (run, group, setting, c if isinstance(c, str) else "no work counter"))
                continue
            work[setting].append(c[cs.WORK])
            for ev, n in c.items():
                if ev != cs.WORK:
                    rates[ev][setting].append(cs.PER_MILLION * n / c[cs.WORK])
                    group_of[ev] = group
    print("settings: " + "; ".join("%s = %s" % (s, texts[s]) for s in settings))
    print("work counter per engine and window, mean: " + ", ".join("%s %.4g" % (s, sum(work[s]) / len(work[s])) for s in settings if work[s]))
    print("events per million bf16 multiply-add operations, one value per engine")
    print("%-52s %-4s" % ("event", "grp") + "".join("%20s" % s for s in settings))
    for ev in sorted(rates, key=lambda e: (group_of[e], e)):
        print("%-52s %-4s" % (ev, group_of[ev]) + "".join("%20s" % " ".join("%.4g" % v for v in rates[ev][s]) for s in settings))
    for t in left_out:
        print("left out: " + t)
    js = opt("--json")
    if js:
        json.dump({"settings": texts, "rates": {ev: dict(v) for ev, v in rates.items()}, "groups": group_of, "left_out": left_out}, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
