#!/usr/bin/env python3
"""pr5666-intel-amd-20261201: read the runtron runs of the Intel test machine and apply the rule of the pairs.

Words: tron = the inference program under test. runtron = its command-line tool. Run log = the full output of one
runtron run (rt/<run>.log). With TRON_ATTN_STATS=1 runtron prints tron's attention timers at its end, in ticks of
the CPU time stamp counter (the line of the model gives the tick rate tsc_hz):
  T1  wall time of one decode step (a forward pass in which every user gets one token): forwards.wall_cycles
  T2  busy time of the attention jobs, summed over the workers: totals.busy_cycles
  T3  wall time of the attention jobs as worker 0 sees them: totals.wall_cycles_w0
  T4  layer period on worker 0 (from the start of the attention job of one layer to the start of the next one):
      totals.period_cycles_w0 / totals.period_count_w0
  T5  time the workers wait in the join, inside T2: totals.join_wait_cycles
Layer time here = T4 of the decode steps in microseconds (us), the mean over all layer periods of the run. The
AMD records use the mean over the software-attention layers only, read from the statistics files of rinzler (the
production server). runtron prints no value per layer, so the two means are not the same quantity. Only
differences inside one machine are read.

Rule of a comparison (fixed before the runs, the form of pilot-compare.py of the fix work, in percent):
  d_i       = (layer time of side A - layer time of side B) / layer time of side B x 100, for pair i
  interval  = the 97.5 % interval of the paired differences: mean +- 2.09 x sd for 4 pairs, mean +- 1.00 x sd for
              8 pairs (sd = the standard deviation of the differences, with n - 1)
  verdict   "differs" the whole interval is outside +-T, "same" the whole interval is inside +-T, "open" else
  T         given in percent with --T (1.17 = the limit 2.6 us of cell G over the layer time 221.92 us of the fast
            side of gate V1 on the AMD machine andoria-b1a3)
A run counts only when it is complete: every user has its rate line, the 7 timer lines exist, and the offsets that
the build printed at start equal the offsets in the run name's spec line.

Usage: i3b35-readout.py pairs --rt DIR --block A1-off-u4 --passes "1 2 3 4" --T 1.17 [--json FILE]
       i3b35-readout.py scan  --rt DIR --block S1-off-u4 [--json FILE]
       i3b35-readout.py run   --rt DIR --run NAME
"""
import json
import os
import re
import statistics
import sys

FACTOR = {4: 2.09, 8: 1.00}
RATE = re.compile(r"\[Request (\d+)\] Generating (\d+) response tokens with (\d+) context took ([0-9.]+) s at ([0-9.]+) average tok/s")
TTFT = re.compile(r"\[Request (\d+)\] Request with (\d+) tokens in and (\d+) out .* saw ([0-9.]+) s TTFT and ([0-9.]+) s TTLT")
PROBE = re.compile(r"attn_probe: s_pages offset (\d+), dot_q offset (\d+)")
SPEC_PROBE = re.compile(r"TRON_PROBE_S_OFFSET=(\d+) TRON_PROBE_Q_OFFSET=(\d+)")


def run_record(rt, run):
    """All read-outs of one run, or a record with ok False and the reason."""
    path = os.path.join(rt, run + ".log")
    rec = {"run": run, "ok": False, "why": ""}
    if not os.path.exists(path):
        rec["why"] = "no log file"
        return rec
    rates, ttfts, probe, stats, model = {}, {}, None, {}, None
    for line in open(path, errors="replace"):
        m = RATE.search(line)
        if m:
            rates[int(m.group(1))] = float(m.group(5))
            continue
        m = TTFT.search(line)
        if m:
            ttfts[int(m.group(1))] = float(m.group(4))
            continue
        m = PROBE.search(line)
        if m:
            probe = (int(m.group(1)), int(m.group(2)))
            continue
        if line.startswith("[attn-stats] "):
            head, _, rest = line[len("[attn-stats] "):].partition(": ")
            if head.startswith("model "):
                model = json.loads(rest)
            elif head.endswith(" totals") or head.endswith(" forwards"):
                cls = head.split("/")[0]
                stats.setdefault(cls, {})[head.rsplit(" ", 1)[1]] = json.loads(rest)
    rec.update(users=len(rates), probe=probe)
    if not rates:
        rec["why"] = "no rate line"
        return rec
    if model is None or "decode_like" not in stats or "totals" not in stats["decode_like"] or "forwards" not in stats["decode_like"]:
        rec.update(tps=statistics.fmean(rates.values()), why="no attention timers")
        return rec
    hz = float(model["tsc_hz"])
    tot, fw = stats["decode_like"]["totals"], stats["decode_like"]["forwards"]
    us = lambda ticks: ticks / hz * 1e6
    avx = tot["ready_avx_k_tokens"] + tot["pending_avx_k_tokens"]
    amx = tot["ready_amx_k_tokens"] + tot["pending_amx_k_tokens"]
    rec.update(
        ok=True,
        tps=statistics.fmean(rates.values()),
        tps_min=min(rates.values()), tps_max=max(rates.values()),
        ttft=statistics.fmean(ttfts.values()) if ttfts else None,
        layer_us=us(tot["period_cycles_w0"] / tot["period_count_w0"]),
        periods=tot["period_count_w0"],
        step_us=us(fw["wall_cycles"] / fw["forwards"]),
        forwards=fw["forwards"],
        t3_us=us(tot["wall_cycles_w0"] / tot["period_count_w0"]),
        busy_minus_join_us=us((tot["busy_cycles"] - tot["join_wait_cycles"]) / tot["period_count_w0"]),
        join_us=us(tot["join_wait_cycles"] / tot["period_count_w0"]),
        k_tokens_dotter=avx, k_tokens_amx=amx, k_tokens_fpga=tot["fpga_k_tokens"],
        dotter_share=avx / (avx + amx) if avx + amx else None,
        n_workers=model["n_workers"], active_workers=model["active_workers"],
        amx_compiled=model["amx_compiled"], amx_available=model["amx_available"], tsc_hz=hz,
    )
    return rec


def spec_offsets(rt, run):
    """The offsets that the spec line of the run asked for, from the stored queue specs beside rt/."""
    base = os.path.dirname(os.path.abspath(rt))
    for name in sorted(os.listdir(base)):
        if name.startswith("queue-") and name.endswith(".spec"):
            for line in open(os.path.join(base, name)):
                f = line.rstrip("\n").split("|")
                if f[0] == run:
                    m = SPEC_PROBE.search(f[4])
                    return (int(m.group(1)), int(m.group(2))) if m else None
    return "no spec line"


def checked(rt, run, users=None):
    r = run_record(rt, run)
    want = spec_offsets(rt, run)
    if r["ok"] and want == "no spec line":
        r.update(ok=False, why="no spec line for this run")
    elif r["ok"] and want is not None and r["probe"] != want:
        r.update(ok=False, why="offsets %s differ from the spec %s" % (r["probe"], want))
    return r


def opt(argv, name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def show_run(r):
    if not r["ok"]:
        return "%-28s NOT COMPLETE: %s" % (r["run"], r["why"])
    return ("%-28s offsets %-11s layer %8.3f us  step %9.1f us  rate %7.3f tok/s (min %7.3f max %7.3f)  TTFT %6.3f s  "
            "join %6.2f us  own work %7.2f us  dotter share %5.1f %%  workers %d/%d  users %d" % (
                r["run"], r["probe"], r["layer_us"], r["step_us"], r["tps"], r["tps_min"], r["tps_max"], r["ttft"] or 0,
                r["join_us"], r["busy_minus_join_us"], 100 * (r["dotter_share"] or 0), r["active_workers"],
                r["n_workers"], r["users"]))


def interval(d):
    n = len(d)
    mean, sd = statistics.fmean(d), statistics.stdev(d)
    return mean, sd, mean - FACTOR[n] * sd, mean + FACTOR[n] * sd


def cmd_pairs(argv):
    rt, block, T = opt(argv, "--rt"), opt(argv, "--block"), float(opt(argv, "--T"))
    passes = [int(p) for p in opt(argv, "--passes").split()]
    if len(passes) not in FACTOR:
        raise SystemExit("a comparison has 4 or 8 pairs (got %d)" % len(passes))
    A = [checked(rt, "%s__p%d__a" % (block, p)) for p in passes]
    B = [checked(rt, "%s__p%d__b" % (block, p)) for p in passes]
    bad = [r for r in A + B if not r["ok"]]
    for r in A + B:
        print(show_run(r))
    if bad:
        raise SystemExit("comparison %s is not complete: %d runs do not count" % (block, len(bad)))
    out = {"block": block, "passes": passes, "T_percent": T, "runs_a": A, "runs_b": B, "metrics": {}}
    print("\ncomparison %s, side A (run ..__a) against side B (run ..__b), %d pairs" % (block, len(passes)))
    for key, label, unit in (("layer_us", "layer time", "us"), ("tps", "decode rate", "tok/s"), ("step_us", "decode step", "us"),
                             ("ttft", "TTFT", "s"), ("join_us", "join wait per period", "us"),
                             ("busy_minus_join_us", "own work per period", "us")):
        d = [100.0 * (a[key] - b[key]) / b[key] for a, b in zip(A, B)]
        mean, sd, lo, hi = interval(d)
        ma, mb = statistics.fmean(a[key] for a in A), statistics.fmean(b[key] for b in B)
        line = "  %-22s A %10.3f %-5s B %10.3f %-5s  A - B %+7.3f %%  (97.5 %% interval %+7.3f %% to %+7.3f %%, sd %.3f)  pairs: %s" % (
            label, ma, unit, mb, unit, mean, lo, hi, sd, " ".join("%+.3f" % x for x in d))
        m = {"mean_a": ma, "mean_b": mb, "unit": unit, "diff_percent": d, "mean_percent": mean, "sd": sd, "lo": lo, "hi": hi}
        if key == "layer_us":
            if lo > T or hi < -T:
                verdict = "differs, side A is %s" % ("slower" if lo > T else "faster")
            elif -T < lo and hi < T:
                verdict = "same"
            else:
                verdict = "open"
            m["verdict"] = verdict
            out["verdict"] = verdict
            line += "\n  VERDICT by the layer time with T = %.2f %%: %s" % (T, verdict)
        out["metrics"][key] = m
        print(line)
    if opt(argv, "--json"):
        json.dump(out, open(opt(argv, "--json"), "w"), indent=1)


def cmd_scan(argv):
    rt, block = opt(argv, "--rt"), opt(argv, "--block")
    runs = sorted(f[:-4] for f in os.listdir(rt) if f.startswith(block + "__") and f.endswith(".log"))
    recs = [checked(rt, r) for r in runs]
    for r in recs:
        print(show_run(r))
    good = [r for r in recs if r["ok"]]
    refs = [r for r in good if "__ref" in r["run"]]
    pts = sorted((r for r in good if "__ref" not in r["run"]), key=lambda r: r["probe"][0])
    out = {"block": block, "points": pts, "refs": refs}
    if pts:
        for key, label in (("layer_us", "layer time, us"), ("tps", "decode rate, tok/s")):
            vals = [r[key] for r in pts]
            mean = statistics.fmean(vals)
            lo_r, hi_r = min(pts, key=lambda r: r[key]), max(pts, key=lambda r: r[key])
            print("\nscan %s, %s over %d offsets of s_pages: mean %.3f, lowest %.3f at %d, highest %.3f at %d, span %.2f %% of the mean" % (
                block, label, len(pts), mean, lo_r[key], lo_r["probe"][0], hi_r[key], hi_r["probe"][0], 100 * (max(vals) - min(vals)) / mean))
            out[key] = {"mean": mean, "min": min(vals), "max": max(vals), "span_percent": 100 * (max(vals) - min(vals)) / mean,
                        "min_at": lo_r["probe"][0], "max_at": hi_r["probe"][0]}
            if refs:
                rv = [r[key] for r in refs]
                print("  the %d reference runs (s_pages at %d): %s, span %.2f %% of their mean" % (
                    len(rv), refs[0]["probe"][0], " ".join("%.3f" % v for v in rv), 100 * (max(rv) - min(rv)) / statistics.fmean(rv)))
                out[key]["refs"] = rv
                out[key]["ref_span_percent"] = 100 * (max(rv) - min(rv)) / statistics.fmean(rv)
            slow = [r[key] for r in pts if r["probe"][0] <= 640]
            fast = [r[key] for r in pts if r["probe"][0] >= 768]
            if slow and fast:
                d = 100 * (statistics.fmean(slow) - statistics.fmean(fast)) / statistics.fmean(fast)
                print("  offsets 0 to 640 (slow on the AMD CPU, %d runs) against 768 to 3,840 (%d runs): %+.2f %%" % (len(slow), len(fast), d))
                out[key]["amd_slow_range_against_rest_percent"] = d
    bad = [r for r in recs if not r["ok"]]
    if bad:
        print("\n%d runs do not count" % len(bad))
    if opt(argv, "--json"):
        json.dump(out, open(opt(argv, "--json"), "w"), indent=1)


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] not in ("pairs", "scan", "run"):
        raise SystemExit(__doc__)
    if argv[0] == "pairs":
        cmd_pairs(argv)
    elif argv[0] == "scan":
        cmd_scan(argv)
    else:
        print(show_run(checked(opt(argv, "--rt"), opt(argv, "--run"))))


main()
