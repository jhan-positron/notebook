#!/usr/bin/env python3
"""intel-amd-followup-20261203: read-out of the queue "fq" on delphi-3b35 (design and rules: intel-queue.md).

Words: tron = the inference program under test. Build = a compiled tron program. Arm F = the fix build (tron main
da12ea94c2 plus the prefetch request for the K rows). Arm B = the base build (tron main da12ea94c2). Arm Y = probe
build Y. AMX = an instruction set of the Intel CPU. AMX off = TRON_AMX_DISABLE=1. Cell T = Muse Glimmer 30B on one
engine with 4 users, cell X = the same with 16 users, cell H = the reference cell. Layer time = the mean time of one
software-attention layer in us (microseconds), from tron's own timers. Decode rate = generated tokens per second
per user as the load client reports it (summary.tps of the request file: the mean over the generated tokens 896 to
1,024). AMX share = the share of the key tokens of the CPU that the AMX code worked on. Block = 16 key tokens in a
row inside the dot-product loop, timed in ticks of the CPU clock by build Y. Slow block = a block at or above 1.5
times the upper edge of the middle class of the block times of setting B0 of the cell (the rule of the earlier
test 2). Settings of part 2: A0, B0 = the array that the softmax step writes at offset 512 and at offset 2,304.
A8, B8 = the same with TRON_PROBE_K_PREFETCH=8.
Interval = mean plus and minus f times the sd of the pair differences, the 97.5 % interval of the mean (f = 1.0045
for 8 pairs, 1.2914 for 6; the factor function of exec/intel-amd-diff-20261202/test1-readout.py).

Rules (fixed in intel-queue.md before the first run):
  part 1  difference of a pair = fix minus base in percent of the base run.
          layer time:  "no loss of the yardstick size" (upper end below +1.17 %), "loss" (whole interval above
                       +1.17 %), "open" (every other case).
          decode rate: "no loss of the yardstick size" (lower end above -0.85 %), "loss" (whole interval below
                       -0.85 %), "open" (every other case).
  part 2  differences A0 - B0, A8 - A0, B8 - B0 in percent of the second term. Layer time: "same" (whole interval
          inside +-1.17 %), "differs" (whole interval outside), "open". Decode rate: the same with +-0.85 %.
          The block timers are an exploring read-out without a limit.
  noisy   the three reference runs span more than 1.17 % of their mean layer time. Then no verdict is valid.
A verdict is printed only when every pair of the comparison is complete. Before that the script prints the pairs
that are complete, marked INTERIM.

Usage: fq-readout.py [--l2 DIR] [--json FILE]       the whole read-out
       fq-readout.py --runs RUN [RUN ...]           one line per named run (for the smoke runs)
"""
import datetime
import importlib.util
import json
import math
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "intel-amd-diff-20261202")
L2 = os.path.normpath(os.path.join(HERE, "..", "results", "intel-amd-followup-20261203", "delphi-3b35", "l2"))
T_LAYER, T_RATE = 1.17, 0.85
PAIRS, ROUNDS = 8, 6
PASS1 = {("T", "on"): 81000, ("T", "off"): 82000, ("X", "on"): 83000, ("X", "off"): 84000}
PASS2 = {"T": {"A0": 85000, "B0": 86000, "A8": 87000, "B8": 88000},
         "X": {"A0": 91000, "B0": 92000, "A8": 93000, "B8": 94000}}
REFS = [80901, 80902, 80903]
USERS = {"T": 4, "X": 16}


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


T2 = module("test2_readout", os.path.join(OLD, "test2-readout.py"))
K10 = module("k10_readout", os.path.join(OLD, "k10-readout.py"))


def one(l2, cell, arm, p):
    """Every quantity of one complete run, or None when the run is missing or not complete."""
    run = "%s__%s__p%d" % (cell, arm, p)
    if run + ".ok" not in LISTING.setdefault(l2, set(os.listdir(l2))):
        return None
    try:
        x = T2.one_run(l2, cell, arm, p)
    except SystemExit:
        return None
    try:
        s = json.load(open(os.path.join(l2, run + ".json"))).get("summary", {})
    except (OSError, ValueError):
        s = {}
    x["tps"], x["tps_all"], x["ttft"] = s.get("tps"), s.get("tps_all_tokens"), s.get("ttft")
    text = open(os.path.join(l2, run + ".txt"), errors="replace").read()
    m = re.search(r"engine \S+ extra environment: (.*)", text)
    x["env"] = m.group(1).strip() if m else ""
    x["amx_off"] = "TRON_AMX_DISABLE=1" in x["env"].split()
    m = re.search(r"binary: sha256 (\w+) \(expected (\w+)\)", text)
    x["sha"] = m.group(1) if m else None
    x["k_prefetch_rows"] = K10.log_rows(l2, run)
    return x


LISTING = {}


def interval(d):
    """The 97.5 % interval of the mean of d: mean +- f x sd with f = t(0.9875, n - 1) / sqrt(n). For 8 pairs f is
    1.0045 (the earlier tools round it to 1.00; the rule of this queue names 1.0045)."""
    n = len(d)
    m, sd = statistics.fmean(d), statistics.stdev(d)
    f = round(T2.T1.t_quantile(0.9875, n - 1) / math.sqrt(n), 4)
    return {"n": n, "mean": m, "sd": sd, "factor": f, "lo": m - f * sd, "hi": m + f * sd,
            "excludes_zero": m - f * sd > 0 or m + f * sd < 0}


def loss_word(r, limit, higher_is_worse):
    """Part 1. higher_is_worse: layer time (True) or decode rate (False)."""
    lo, hi = (r["lo"], r["hi"]) if higher_is_worse else (-r["hi"], -r["lo"])
    if hi < limit:
        return "no loss of the yardstick size"
    if lo > limit:
        return "loss"
    return "open"


def same_word(r, limit):
    if -limit < r["lo"] and r["hi"] < limit:
        return "same"
    if r["lo"] > limit or r["hi"] < -limit:
        return "differs"
    return "open"


def show(title, first, second, name_first, name_second, unit, fmt, percent=True, diff_unit=None):
    """Prints one quantity of a comparison and returns its interval (of the differences in percent of the second
    term when percent is set, else of the plain differences)."""
    d = [100.0 * (a - b) / b for a, b in zip(first, second)] if percent else [a - b for a, b in zip(first, second)]
    print("    %s" % title)
    print("      %-6s %s" % (name_first, " ".join(fmt % v for v in first)))
    print("      %-6s %s" % (name_second, " ".join(fmt % v for v in second)))
    print("      %s - %s: %s   (%s)" % (name_first, name_second, " ".join("%+.3f" % v for v in d),
                                         "percent of %s" % name_second if percent else (diff_unit or unit)))
    if len(d) < 2:
        print("      one pair only: no interval")
        return {"n": len(d), "d": d, "first": first, "second": second}
    r = interval(d)
    r.update(d=d, first=first, second=second, mean_first=statistics.fmean(first), mean_second=statistics.fmean(second))
    print("      mean of %s %s %s, of %s %s %s. Difference: mean %+.3f, sd %.3f, interval %+.3f to %+.3f %s (factor %.4f, %d pairs). %s" % (
        name_first, fmt % r["mean_first"], unit, name_second, fmt % r["mean_second"], unit, r["mean"], r["sd"], r["lo"], r["hi"],
        "%" if percent else (diff_unit or unit), r["factor"], r["n"],
        "The interval excludes 0" if r["excludes_zero"] else "The interval includes 0"))
    return r


def references(l2):
    vals = []
    for p in REFS:
        x = one(l2, "H", "y", p)
        vals.append(x)
    got = [x for x in vals if x]
    print("reference runs: nightly build y in cell H at its default setting (AMX on), passes %s" % " ".join(map(str, REFS)))
    print("  layer time, us:        %s" % "  ".join("%.2f" % x["layer_us"] if x else "missing" for x in vals))
    print("  decode rate, tokens/s: %s" % "  ".join("%.3f" % x["tps"] if x and x["tps"] else "missing" for x in vals))
    print("  AMX share, percent:    %s" % "  ".join("%.2f" % x["amx_share"] if x else "missing" for x in vals))
    out = {"layer_us": [x["layer_us"] if x else None for x in vals], "tps": [x["tps"] if x else None for x in vals],
           "amx_share": [x["amx_share"] if x else None for x in vals], "complete": len(got) == len(vals)}
    if len(got) > 1:
        lt = [x["layer_us"] for x in got]
        out["span_percent"] = 100.0 * (max(lt) - min(lt)) / statistics.fmean(lt)
        out["noisy"] = out["span_percent"] > T_LAYER
        print("  span of the layer time: %.2f %% of the mean over %d of %d runs%s" % (
            out["span_percent"], len(got), len(vals), "   NOISY (above %.2f %%)" % T_LAYER if out["noisy"] else ""))
    else:
        out["span_percent"], out["noisy"] = None, None
        print("  span: not yet (fewer than 2 reference runs are complete)")
    return out


def loads_line(runs):
    loads = [x["load"] for x in runs if x.get("load")]
    if loads:
        print("    CPU use sampled before each run: " + ", ".join(
            "%s %.2f to %.2f %%" % (k, min(v[k] for v in loads), max(v[k] for v in loads)) for k in sorted(loads[0])))


def part1(l2):
    out = {}
    print("PART 1: fix build (arm F) against base build (arm B)")
    for (cell, mode), base in sorted(PASS1.items(), key=lambda kv: (kv[0][0], kv[0][1] != "on")):
        F, B = [], []
        for k in range(1, PAIRS + 1):
            f, b = one(l2, cell, "F", base + k), one(l2, cell, "B", base + k)
            if f and b:
                F.append(f)
                B.append(b)
        key = "%s_%s" % (cell, mode)
        done = len(F) == PAIRS
        print("  cell %s (users: %d), AMX %s: %d of %d pairs complete%s" % (cell, USERS[cell], mode, len(F), PAIRS, "" if done else "   INTERIM"))
        if not F:
            out[key] = {"pairs": 0}
            continue
        bad = [x["run"] for x in F + B if x["amx_off"] != (mode == "off")]
        wrong_sha = [x["run"] for x in F if x["sha"] != "9491789a023603a1"] + [x["run"] for x in B if x["sha"] != "28488d229c210fda"]
        print("    environment and sha256 of every run as planned: %s" % ("yes" if not bad and not wrong_sha else "NO: " + " ".join(bad + wrong_sha)))
        print("    AMX share: fix %.2f to %.2f %%, base %.2f to %.2f %%" % (
            min(x["amx_share"] for x in F), max(x["amx_share"] for x in F), min(x["amx_share"] for x in B), max(x["amx_share"] for x in B)))
        loads_line(F + B)
        c = {"pairs": len(F), "complete": done, "runs_fix": [x["run"] for x in F], "runs_base": [x["run"] for x in B],
             "amx_share_fix": statistics.fmean(x["amx_share"] for x in F), "amx_share_base": statistics.fmean(x["amx_share"] for x in B),
             "checks_ok": not bad and not wrong_sha}
        c["layer"] = show("layer time, us", [x["layer_us"] for x in F], [x["layer_us"] for x in B], "fix", "base", "us", "%.2f")
        c["rate"] = show("decode rate, tokens per second per user", [x["tps"] for x in F], [x["tps"] for x in B], "fix", "base", "tokens/s", "%.3f")
        c["join"] = show("join wait per job, ticks (exploring)", [x["join"] for x in F], [x["join"] for x in B], "fix", "base", "ticks", "%.0f")
        c["own"] = show("own time of the workers per key token of the CPU, ticks (exploring)", [x["own"] for x in F], [x["own"] for x in B],
                        "fix", "base", "ticks", "%.2f")
        if len(F) > 1:
            c["layer"]["word"] = loss_word(c["layer"], T_LAYER, True)
            c["rate"]["word"] = loss_word(c["rate"], T_RATE, False)
            print("    %s layer time: %s (limit +%.2f %%). Decode rate: %s (limit -%.2f %%)" % (
                "VERDICT" if done else "INTERIM WORDS (not a verdict)", c["layer"]["word"], T_LAYER, c["rate"]["word"], T_RATE))
        out[key] = c
    return out


def part2(l2):
    out = {}
    print("PART 2: probe build Y with AMX on, settings A0 B0 A8 B8")
    for cell in ("T", "X"):
        rounds = []
        for k in range(1, ROUNDS + 1):
            r = {s: one(l2, cell, "Y", PASS2[cell][s] + k) for s in ("A0", "B0", "A8", "B8")}
            if all(r.values()):
                rounds.append(r)
        done = len(rounds) == ROUNDS
        print("  cell %s (users: %d): %d of %d rounds complete%s" % (cell, USERS[cell], len(rounds), ROUNDS, "" if done else "   INTERIM"))
        c = {"rounds": len(rounds), "complete": done, "contrasts": {}, "settings": {}}
        out[cell] = c
        if not rounds:
            continue
        runs = {s: [r[s] for r in rounds] for s in ("A0", "B0", "A8", "B8")}
        allruns = [x for xs in runs.values() for x in xs]
        bad = [x["run"] for x in allruns if x["amx_off"] or x["sha"] != "a0b197549f9e764e"]
        for s, xs in runs.items():
            want = 8 if s.endswith("8") else 0
            bad += [x["run"] for x in xs if not x["k_prefetch_rows"] or any(v != want for v in x["k_prefetch_rows"])]
            off = "TRON_PROBE_S_OFFSET=%d" % (512 if s.startswith("A") else 2304)
            bad += [x["run"] for x in xs if off not in x["env"].split()]
        c["checks_ok"] = not bad
        print("    environment, sha256 and the engine log line of the request of every run as planned: %s" % ("yes" if not bad else "NO: " + " ".join(sorted(set(bad)))))
        print("    AMX share: %.2f to %.2f %% of a run" % (min(x["amx_share"] for x in allruns), max(x["amx_share"] for x in allruns)))
        loads_line(allruns)
        hz = statistics.fmean(x["hz"] for x in allruns)
        have_blocks = all("hist" in x for x in allruns)
        if have_blocks:
            hist = [sum(x["hist"][i] for x in runs["B0"]) for i in range(32)]
            mc = T2.BT.median_class(hist)
            lc = min((3 * (mc + 1) + 1) // 2, 31)
            c["limit_ticks"] = lc * T2.CLASS
            share = lambda x: 100.0 * sum(x["hist"][lc:]) / max(sum(x["hist"]), 1)
            print("    tick rate %.4f GHz. Middle class of the block times of setting B0: %d to %d ticks. Slow block: %d ticks or more" % (
                hz / 1e9, mc * T2.CLASS, (mc + 1) * T2.CLASS - 1, lc * T2.CLASS))
        print("    setting  runs  layer time, us  decode rate  AMX share, %%%s" % ("  blocks per run  mean block, ticks  slow blocks, %" if have_blocks else ""))
        for s in ("A0", "B0", "A8", "B8"):
            xs = runs[s]
            v = {"layer_us": statistics.fmean(x["layer_us"] for x in xs), "tps": statistics.fmean(x["tps"] for x in xs),
                 "amx_share": statistics.fmean(x["amx_share"] for x in xs), "runs": [x["run"] for x in xs]}
            line = "    %-7s %5d %15.2f %12.3f %13.2f" % (s, len(xs), v["layer_us"], v["tps"], v["amx_share"])
            if have_blocks:
                v.update(blocks=statistics.fmean(x["blocks"] for x in xs), block=statistics.fmean(x["block"] for x in xs),
                         slow=statistics.fmean(share(x) for x in xs))
                line += " %15.0f %18.1f %15.2f" % (v["blocks"], v["block"], v["slow"])
            c["settings"][s] = v
            print(line)
        for name, first, second in (("A0 - B0, the offset without the request", "A0", "B0"),
                                    ("A8 - A0, the request at offset 512", "A8", "A0"),
                                    ("B8 - B0, the request at offset 2,304", "B8", "B0")):
            print("    contrast %s" % name)
            k = {"layer": show("layer time, us", [x["layer_us"] for x in runs[first]], [x["layer_us"] for x in runs[second]], first, second, "us", "%.2f"),
                 "rate": show("decode rate, tokens per second per user", [x["tps"] for x in runs[first]], [x["tps"] for x in runs[second]],
                              first, second, "tokens/s", "%.3f")}
            if have_blocks:
                k["block"] = show("mean block of the dot-product loop, ticks (exploring)", [x["block"] for x in runs[first]],
                                  [x["block"] for x in runs[second]], first, second, "ticks", "%.1f")
                k["slow"] = show("share of slow blocks, percent of the blocks (exploring, difference in points)", [share(x) for x in runs[first]],
                                 [share(x) for x in runs[second]], first, second, "%", "%.2f", percent=False, diff_unit="points")
            if len(rounds) > 1:
                k["layer"]["word"] = same_word(k["layer"], T_LAYER)
                k["rate"]["word"] = same_word(k["rate"], T_RATE)
                print("      %s layer time: %s (limit +-%.2f %%). Decode rate: %s (limit +-%.2f %%)" % (
                    "VERDICT" if done else "INTERIM WORDS (not a verdict)", k["layer"]["word"], T_LAYER, k["rate"]["word"], T_RATE))
            c["contrasts"]["%s-%s" % (first, second)] = k
    return out


def main():
    args = sys.argv[1:]
    l2 = L2
    if "--l2" in args:
        i = args.index("--l2")
        l2 = args[i + 1]
        del args[i:i + 2]
    if "--runs" in args:
        print("%-16s %-17s %9s %9s %9s %8s %9s %10s  %s" % ("run", "sha256", "layer us", "tokens/s", "AMX %", "blocks", "block", "K prefetch", "environment (TRON_AMX_DISABLE and the offset)"))
        for run in args[args.index("--runs") + 1:]:
            cell, arm, p = re.match(r"(\w+?)__(\w+?)__p(\d+)$", run).groups()
            x = one(l2, cell, arm, int(p))
            if not x:
                print("%-16s missing or not complete" % run)
                continue
            env = " ".join(e for e in x["env"].split() if e.startswith(("TRON_AMX", "TRON_PROBE_S_OFFSET", "TRON_PROBE_K_PREFETCH"))) or "(none of them)"
            print("%-16s %-17s %9.2f %9.3f %9.2f %8s %9s %10s  %s" % (run, x["sha"], x["layer_us"], x["tps"] or 0.0, x["amx_share"],
                  x.get("blocks", "-"), "%.1f" % x["block"] if "block" in x else "-", x["k_prefetch_rows"], env))
        return
    jpath = args[args.index("--json") + 1] if "--json" in args else None
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("queue fq on delphi-3b35 (Intel CPU). Read %s, run folder %s" % (now, l2))
    out = {"read": now, "l2": l2}
    out["references"] = references(l2)
    print()
    out["part1"] = part1(l2)
    print()
    out["part2"] = part2(l2)
    print()
    complete = out["references"]["complete"] and all(c.get("complete") for c in out["part1"].values()) and all(c.get("complete") for c in out["part2"].values())
    out["complete"] = complete
    if not complete:
        print("THE QUEUE IS NOT COMPLETE in this read-out: every word above is interim.")
    elif out["references"]["noisy"]:
        print("NO VALID VERDICT: the queue is noisy by the rule of the reference runs.")
    else:
        print("The queue is complete and not noisy by the reference runs. SUMMARY:")
        for key, c in out["part1"].items():
            cell, mode = key.split("_")
            print("  part 1, cell %s, AMX %-3s: layer time %+.3f %% (%+.3f to %+.3f): %s. Decode rate %+.3f %% (%+.3f to %+.3f): %s" % (
                cell, mode, c["layer"]["mean"], c["layer"]["lo"], c["layer"]["hi"], c["layer"]["word"],
                c["rate"]["mean"], c["rate"]["lo"], c["rate"]["hi"], c["rate"]["word"]))
        for cell, c in out["part2"].items():
            for name, k in c["contrasts"].items():
                print("  part 2, cell %s, %s: layer time %+.3f %% (%+.3f to %+.3f): %s. Decode rate %+.3f %% (%+.3f to %+.3f): %s" % (
                    cell, name, k["layer"]["mean"], k["layer"]["lo"], k["layer"]["hi"], k["layer"]["word"],
                    k["rate"]["mean"], k["rate"]["lo"], k["rate"]["hi"], k["rate"]["word"]))
    if jpath:
        json.dump(out, open(jpath, "w"), indent=1, default=str)
        print("stored: %s" % jpath)


if __name__ == "__main__":
    main()
