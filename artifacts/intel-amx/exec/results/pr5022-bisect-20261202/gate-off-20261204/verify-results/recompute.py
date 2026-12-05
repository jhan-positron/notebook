#!/usr/bin/env python3
"""Second, independent computation of the counted passes 601 to 604 of the gate-off test (tron PR 5022, AMD test
machine andoria-07). Written 2026-12-04 by the verifier agent. It does not import analyze.py and it does not read
analysis-gateoff.json (compare.py beside this file does that comparison afterwards).

Words: arm = one build under test (C = commit before the PR, D = the PR, g = the PR without the gate line,
o = the PR with `return false` in shape_ok, p = a second copy of build o, l (lower-case L) = build o without the
three explicit instantiations for 16 heads). Pass = every arm runs once. Run = one arm in one pass. Round = one
repeat of the request set inside a run (4 rounds, 8 requests each). Engine = one rinzler process with 4 FPGA cards.
Decode perf = tokens per second of one request in the capture interval (generated tokens 896 to 1024).

What is read: for every run the record l2/G__<arm>__p<pass>.json, field requests[] (per request: tps, round, engine,
user) and, as a cross-check only, summary.tps, summary.per_round, summary.per_engine, summary.complete,
summary.errors. From l2/G__<arm>__p<pass>.txt: the head line (time stamp, package), the sha256 lines, the load
lines and the page cache line. A run counts only when the marker file G__<arm>__p<pass>.ok exists.

Formulas (own):
  rate of a run       = arithmetic mean of the 32 request values requests[].tps
  rate of a round     = arithmetic mean of the 8 request values of that round
  rate of an engine   = arithmetic mean of the 16 request values of that engine
  difference of a pass (pair X to Y) = 100 * (rate of Y / rate of X - 1), in percent of arm X
  mean                = sum(d) / n
  sd                  = sqrt(sum((d - mean)^2) / (n - 1))      (sample standard deviation)
  interval            = mean -/+ t * sd / sqrt(n), t = two-sided 97.5 % point of Student's t with n-1 degrees of
                        freedom (4.1765 for 4 values, 2.8412 for 8 values, 6.2053 for 3 values). The t value is
                        computed here by the finite series of Abramowitz and Stegun 26.7.3 / 26.7.4 and bisection.

Usage: python3 -I recompute.py            (writes recompute.json and recompute.txt beside this file)
"""
import json
import math
import re
import sys
from pathlib import Path

L2 = Path("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07/l2")
OUT = Path(__file__).resolve().parent
ARMS = ["C", "D", "g", "o", "p", "l"]
PASSES = [601, 602, 603, 604]
PAIRS = ["C:D", "C:g", "C:o", "C:p", "C:l", "g:o", "g:p", "o:p", "D:g", "D:o", "D:p", "D:l", "o:l", "p:l"]
BOTH_DIRECTIONS = {"C:o", "C:p", "C:l", "g:o", "g:p", "o:p"}
SENS_PAIRS = ["C:o", "C:p", "C:l", "C:g", "C:D"]
LIMIT = 0.85            # percent: half of the nightly loss of 1.7 %
ROUND_FAR = 1.0         # percent: a round further than this from the median of its run is named
ENGINES = ["127.0.0.1:13000", "127.0.0.1:13001"]


# ---------------------------------------------------------------- statistics, own formulas
def mean(v):
    v = list(v)
    return math.fsum(v) / len(v)


def sample_sd(v):
    v = list(v)
    m = mean(v)
    return math.sqrt(math.fsum((x - m) ** 2 for x in v) / (len(v) - 1))


def median(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def t_two_sided_prob(t, df):
    """P(|T| < t) for Student's t with df degrees of freedom (Abramowitz and Stegun 26.7.3 and 26.7.4)."""
    th = math.atan(t / math.sqrt(df))
    s, c = math.sin(th), math.cos(th)
    if df % 2:                                   # odd
        if df == 1:
            return 2 * th / math.pi
        term, total = 1.0, 1.0
        for k in range(3, df - 1, 2):            # factors (k-1)/k * cos^2 for k = 3, 5, ..., df-2
            term *= (k - 1) / k * c * c
            total += term
        return 2 / math.pi * (th + s * c * total)
    term, total = 1.0, 1.0                       # even
    for k in range(2, df - 1, 2):                # factors (k-1)/k * cos^2 for k = 2, 4, ..., df-2
        term *= (k - 1) / k * c * c
        total += term
    return s * total


def t_value(n, level=0.975):
    lo, hi = 0.0, 1000.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_two_sided_prob(mid, n - 1) < level:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def pair_stats(x, y):
    """x, y: dict pass -> rate. Returns the paired differences in percent of x and the 97.5 % interval."""
    ps = sorted(set(x) & set(y))
    d = [100.0 * (y[p] / x[p] - 1.0) for p in ps]
    n = len(d)
    m, sd = mean(d), sample_sd(d)
    t = t_value(n)
    half = t * sd / math.sqrt(n)
    return {"passes": ps, "per_pass": d, "n": n, "mean": m, "sd": sd, "t": t, "low": m - half, "high": m + half,
            "mean_x": mean(x[p] for p in ps), "mean_y": mean(y[p] for p in ps)}


def verdict(pair, r):
    lo, hi = r["low"], r["high"]
    if pair in BOTH_DIRECTIONS:
        if lo > -LIMIT and hi < LIMIT:
            return "stable"
        if hi < -LIMIT:
            return "loss"
        if lo > LIMIT:
            return "gain"
        return "open"
    if hi < -LIMIT:
        return "loss"
    if lo > -LIMIT:
        return "no loss of the nightly size"
    return "open"


def against_zero(r):
    if r["high"] < 0:
        return "shows a loss"
    if r["low"] > 0:
        return "shows a gain"
    return "contains 0"


# ---------------------------------------------------------------- read the records
def read_run(arm, p):
    name = "G__%s__p%d" % (arm, p)
    problems = []
    if not (L2 / (name + ".ok")).exists():
        problems.append("no marker file .ok")
    doc = json.loads((L2 / (name + ".json")).read_text())
    S, R, A = doc["summary"], doc["requests"], doc["args"]
    if not S.get("complete"):
        problems.append("summary.complete is not true")
    if S.get("errors"):
        problems.append("summary.errors holds %d entries" % len(S["errors"]))
    if len(R) != 32:
        problems.append("%d requests, expected 32" % len(R))
    if (A["users"], A["rounds"], A["prompt_length"], A["generate_length"], A["start_capture"], A["end_capture"]) != (8, 4, 1024, 1536, 896, 1024):
        problems.append("args differ: %r" % (A,))
    if S["engines"].split(",") != ENGINES:
        problems.append("engines differ: %r" % S["engines"])
    if any(r["completion_tokens"] != 1536 or r["prompt_tokens"] != 1024 for r in R):
        problems.append("a request has another token count")
    vals = [r["tps"] for r in R]
    rounds = []
    for k in range(4):
        v = [r["tps"] for r in R if r["round"] == k]
        if len(v) != 8:
            problems.append("round %d has %d requests" % (k, len(v)))
        rounds.append(mean(v))
    engines = {}
    engine_rounds = {}
    for e in ENGINES:
        v = [r["tps"] for r in R if r["engine"] == e]
        if len(v) != 16:
            problems.append("engine %s has %d requests" % (e, len(v)))
        engines[e] = mean(v)
        engine_rounds[e] = [mean(r["tps"] for r in R if r["engine"] == e and r["round"] == k) for k in range(4)]
    run = {"name": name, "arm": arm, "pass": p, "tps": mean(vals), "rounds": rounds, "engines": engines,
           "engine_rounds": engine_rounds, "req_min": min(vals), "req_max": max(vals),
           "ttft": mean(r["ttft"] for r in R), "tps_all_tokens": mean(r["tps_all_tokens"] for r in R)}
    # cross-check of my values against the summary block of the record
    chk = [abs(run["tps"] - S["tps"])] + [abs(a - b) for a, b in zip(rounds, S["per_round"])] \
        + [abs(engines[e] - S["per_engine"][e]) for e in ENGINES]
    run["max_abs_diff_to_summary"] = max(chk)
    if max(chk) > 1e-9:
        problems.append("my means differ from the summary block by up to %.3g tokens per second" % max(chk))
    # the text file beside the record
    txt = (L2 / (name + ".txt")).read_text()
    head = txt.splitlines()[0]
    m = re.search(r"arm=(\S+) package=(\S+) .* (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)$", head)
    run["head_arm"], run["package"], run["start_utc"] = (m.group(1), m.group(2), m.group(3)) if m else (None, None, None)
    if run["head_arm"] != arm:
        problems.append("head line names arm %r" % run["head_arm"])
    m = re.search(r"^binary: sha256 (\w+) \(expected (\w+)\), (\d) of (\d) engine processes run it", txt, re.M)
    run["sha16"], run["sha16_expected"], run["engines_on_build"] = (m.group(1), m.group(2), m.group(3) + " of " + m.group(4)) if m else (None, None, None)
    if not m or m.group(1) != m.group(2) or m.group(3) != m.group(4):
        problems.append("the build check line is missing or does not match")
    run["glibc_setting"] = sorted(set(re.findall(r"extra environment: (.*?)\s*$", txt, re.M)))
    m = re.search(r"^load: busy_all=([\d.]+)% busy_node0=([\d.]+)% busy_node1=([\d.]+)% foreign_max=([\d.]+)%\((.*?)\).*loadavg=([\d.]+)", txt, re.M)
    run["load_before"] = {"busy_all_percent": float(m.group(1)), "busy_node0_percent": float(m.group(2)),
                          "busy_node1_percent": float(m.group(3)), "foreign_max_percent": float(m.group(4)),
                          "foreign_max_program": m.group(5), "loadavg": float(m.group(6))} if m else None
    m = re.search(r"^load after the run: busy_all=([\d.]+)% .* foreign_max=([\d.]+)%\((.*?)\).*loadavg=([\d.]+)", txt, re.M)
    run["load_after"] = {"busy_all_percent": float(m.group(1)), "foreign_max_percent": float(m.group(2)),
                         "foreign_max_program": m.group(3), "loadavg": float(m.group(4))} if m else None
    # the page cache line names only the memory nodes that hold pages of the build: a node that is not named holds 0
    m = re.search(r"^page cache before the start: .*: (\d+) pages of 4 KiB:(.*)$", txt, re.M)
    if m:
        shares = dict((k, float(v)) for k, v in re.findall(r"(node\d)=\d+ \(([\d.]+) %\)", m.group(2)))
        run["program_pages_node0_percent"], run["program_pages_node1_percent"] = shares.get("node0", 0.0), shares.get("node1", 0.0)
    else:
        problems.append("no page cache line in the text file")
        run["program_pages_node0_percent"], run["program_pages_node1_percent"] = float("nan"), float("nan")
    m = re.search(r"^load wall (\d+) s", txt, re.M)
    run["load_wall_s"] = int(m.group(1)) if m else None
    run["run_ok_line"] = bool(re.search(r"^RUN-OK " + re.escape(name) + r"$", txt, re.M))
    if not run["run_ok_line"]:
        problems.append("no RUN-OK line in the text file")
    run["problems"] = problems
    return run


def main():
    runs = {a: {p: read_run(a, p) for p in PASSES} for a in ARMS}
    out = {"written_by": "recompute.py (verifier, own formulas; analyze.py not imported, analysis-gateoff.json not read)",
           "records_folder": str(L2), "arms": ARMS, "passes": PASSES, "limit_percent": LIMIT,
           "t_values": {str(n): t_value(n) for n in (3, 4, 8)}, "runs": runs}
    lines = []
    w = lines.append
    w("Second computation of the passes 601 to 604 (recompute.py). Rates in tokens per second, differences in percent of the first arm.")
    w("t values (two-sided 97.5 %%): 3 values %.4f, 4 values %.4f, 8 values %.4f" % (t_value(3), t_value(4), t_value(8)))
    assert abs(t_value(4) - 4.1765) < 5e-5 and abs(t_value(8) - 2.8412) < 5e-5, "t value differs from the task text"

    bad = [(r["name"], r["problems"]) for a in ARMS for r in runs[a].values() if r["problems"]]
    out["runs_with_problems"] = bad
    w("")
    w("Runs read: %d. Runs with a problem: %d %s" % (sum(len(v) for v in runs.values()), len(bad), bad if bad else ""))
    w("Largest difference between my means and the summary block of a record: %.3g tokens per second"
      % max(r["max_abs_diff_to_summary"] for a in ARMS for r in runs[a].values()))

    # ---- 1. rates
    w("")
    w("1. Rate of every run (mean of 32 requests)")
    w("arm   " + "  ".join("p%d    " % p for p in PASSES) + "  mean")
    rate = {a: {p: runs[a][p]["tps"] for p in PASSES} for a in ARMS}
    out["rates"] = {a: dict({str(p): rate[a][p] for p in PASSES}, mean=mean(rate[a].values())) for a in ARMS}
    for a in ARMS:
        w("%-4s  " % a + "  ".join("%8.3f" % rate[a][p] for p in PASSES) + "  %8.3f" % mean(rate[a].values()))

    # ---- order of the runs in time
    order = sorted((r["start_utc"], r["name"]) for a in ARMS for r in runs[a].values())
    out["order"] = order
    w("")
    w("Order of the runs by the time stamp of the head line (UTC):")
    for p in PASSES:
        w("  pass %d: " % p + "  ".join("%s %s" % (n.split("__")[1], t[11:19]) for t, n in order if n.endswith("p%d" % p)))

    # ---- 2. pairs
    def table(title, key, src, pairs):
        w("")
        w(title)
        w("pair   per pass (601 602 603 604)              mean      sd    low     high   verdict / against 0")
        res = {}
        for pr in pairs:
            x, y = pr.split(":")
            r = pair_stats(src[x], src[y])
            r["verdict"], r["against_zero"] = verdict(pr, r), against_zero(r)
            res[pr] = r
            w("%-5s  %s   %+7.3f  %6.3f  %+7.3f %+7.3f   %s / %s" % (
                pr.replace(":", ">"), " ".join("%+7.3f" % d for d in r["per_pass"]).ljust(34), r["mean"], r["sd"], r["low"],
                r["high"], r["verdict"], r["against_zero"]))
        out[key] = res
        return res

    main_pairs = table("2. The 14 pairs, rate of a run = mean of all 32 requests (limit 0.85 %, 97.5 % interval, 4 passes)",
                       "pairs", rate, PAIRS)

    # ---- 4. rounds
    w("")
    w("4. Round values of every run (mean of the 8 requests of the round), and the distance of every round from the median of its run")
    w("run            round1   round2   round3   round4    median   largest distance from the median")
    far = []
    spread = []
    for a in ARMS:
        for p in PASSES:
            r = runs[a][p]
            med = median(r["rounds"])
            dev = [100.0 * (v / med - 1.0) for v in r["rounds"]]
            worst = max(dev, key=abs)
            r["rounds_median"], r["rounds_dev_percent"] = med, dev
            spread.append((abs(worst), r["name"], worst))
            mark = ""
            if abs(worst) > ROUND_FAR:
                far.append({"run": r["name"], "rounds": r["rounds"], "median": med, "dev_percent": dev})
                mark = "  <-- more than 1 %"
            w("%-12s  %s  %8.3f   %+6.3f %% (round %d)%s" % (r["name"], " ".join("%8.3f" % v for v in r["rounds"]), med, worst,
                                                              dev.index(worst) + 1, mark))
    out["runs_with_a_far_round"] = far
    spread.sort(reverse=True)
    out["largest_round_distances"] = [{"run": n, "percent": d} for _, n, d in spread[:6]]
    w("Runs with a round more than 1 %% from the median of its rounds: %d" % len(far))
    w("The 6 largest distances: " + ", ".join("%s %+.3f %%" % (n, d) for _, n, d in spread[:6]))

    # first round against the later rounds, per arm
    w("")
    w("First round against the mean of the rounds 2 to 4, per arm (mean over the 4 runs, percent):")
    fr = {}
    for a in ARMS:
        v = [100.0 * (runs[a][p]["rounds"][0] / mean(runs[a][p]["rounds"][1:]) - 1.0) for p in PASSES]
        fr[a] = v
        w("  %s: %s   mean %+.3f" % (a, " ".join("%+.3f" % x for x in v), mean(v)))
    out["first_round_against_later_percent"] = fr

    med_rate = {a: {p: median(runs[a][p]["rounds"]) for p in PASSES} for a in ARMS}
    late_rate = {a: {p: mean(runs[a][p]["rounds"][1:]) for p in PASSES} for a in ARMS}
    s_med = table("4 (i). Sensitivity: rate of a run = median of its 4 round values", "pairs_median_of_rounds", med_rate, PAIRS)
    s_late = table("4 (ii). Sensitivity: rate of a run = mean of the rounds 2 to 4 (first round left out)", "pairs_without_first_round", late_rate, PAIRS)
    changed = []
    for key, res in (("median of rounds", s_med), ("without first round", s_late)):
        for pr in PAIRS:
            if res[pr]["verdict"] != main_pairs[pr]["verdict"] or res[pr]["against_zero"] != main_pairs[pr]["against_zero"]:
                changed.append({"variant": key, "pair": pr, "main": [main_pairs[pr]["verdict"], main_pairs[pr]["against_zero"]],
                                "variant_result": [res[pr]["verdict"], res[pr]["against_zero"]]})
    out["sensitivity_changes_all_14_pairs"] = changed
    w("")
    w("Verdict or against-0 changes in the two variants (all 14 pairs): %d" % len(changed))
    for c in changed:
        w("  %s, %s: %s -> %s" % (c["variant"], c["pair"], c["main"], c["variant_result"]))
    w("Of these, in the five pairs C>o, C>p, C>l, C>g, C>D: %d" % sum(1 for c in changed if c["pair"] in SENS_PAIRS))

    # ---- arm g: run of pass 601 against the other three runs of arm g
    w("")
    w("Arm g, run by run (rate, 4 rounds):")
    for p in PASSES:
        w("  %s  %8.3f   %s" % (runs["g"][p]["name"], rate["g"][p], " ".join("%8.3f" % v for v in runs["g"][p]["rounds"])))
    others = [v for p in PASSES[1:] for v in runs["g"][p]["rounds"]]
    g601 = runs["g"][601]["rounds"]
    out["g_p601"] = {"rounds": g601, "max_round": max(g601), "min_round_of_other_g_runs": min(others),
                     "all_rounds_below_every_round_of_the_others": max(g601) < min(others),
                     "rate": rate["g"][601], "rates_of_other_g_runs": [rate["g"][p] for p in PASSES[1:]]}
    w("  highest round of G__g__p601: %.3f. Lowest round of the other three runs of arm g: %.3f. All 4 rounds lower: %s"
      % (max(g601), min(others), max(g601) < min(others)))
    w("  pass 601 against the mean of the passes 602 to 604, per arm (percent):")
    p601 = {}
    for a in ARMS:
        p601[a] = 100.0 * (rate[a][601] / mean(rate[a][p] for p in PASSES[1:]) - 1.0)
        w("    %s: %+.3f" % (a, p601[a]))
    out["pass601_against_later_passes_percent"] = p601
    no601 = {a: {p: rate[a][p] for p in PASSES[1:]} for a in ARMS}
    table("4 (iii). Sensitivity: pass 601 left out for every arm (3 passes, t = %.4f)" % t_value(3), "pairs_without_pass_601", no601, PAIRS)

    # ---- 5. per engine
    eng_out = {}
    for e in ENGINES:
        er = {a: {p: runs[a][p]["engines"][e] for p in PASSES} for a in ARMS}
        w("")
        w("5. Engine %s: rate of every run (mean of the 16 requests of the engine)" % e)
        for a in ARMS:
            w("%-4s  " % a + "  ".join("%8.3f" % er[a][p] for p in PASSES) + "  %8.3f" % mean(er[a].values()))
        eng_out[e] = {"rates": {a: dict({str(p): er[a][p] for p in PASSES}, mean=mean(er[a].values())) for a in ARMS}}
        eng_out[e]["pairs"] = table("5. Engine %s: the 14 pairs" % e, "_tmp", er, PAIRS)
    out.pop("_tmp")
    out["per_engine"] = eng_out
    w("")
    w("Engine 13001 against engine 13000 inside a run, per arm (mean over the 4 runs, percent):")
    gap = {}
    for a in ARMS:
        v = [100.0 * (runs[a][p]["engines"][ENGINES[1]] / runs[a][p]["engines"][ENGINES[0]] - 1.0) for p in PASSES]
        gap[a] = v
        w("  %s: %s   mean %+.3f" % (a, " ".join("%+.3f" % x for x in v), mean(v)))
    out["engine_13001_against_13000_percent"] = gap

    # ---- conditions of the runs (from the text files)
    w("")
    w("Conditions from the text files of the runs")
    w("run            start UTC  package                build sha256 (16)   glibc setting      busy_all before  loadavg before  program pages node0/node1 %")
    for t, n in order:
        a, p = n.split("__")[1], int(n.split("__")[2][1:])      # "G__p__p601" -> arm "p", pass 601
        r = runs[a][p]
        w("%-12s  %s   %-21s  %s    %-17s  %5.2f %%          %7.2f        %5.1f / %5.1f" % (
            n, t[11:19], r["package"], r["sha16"], ",".join(x.replace("GLIBC_TUNABLES=glibc.rtld.optional_static_tls=", "tls=") for x in r["glibc_setting"]),
            r["load_before"]["busy_all_percent"], r["load_before"]["loadavg"], r["program_pages_node0_percent"], r["program_pages_node1_percent"]))
    lb = [r["load_before"]["busy_all_percent"] for a in ARMS for r in runs[a].values()]
    fm = [(r["load_before"]["foreign_max_percent"], r["load_before"]["foreign_max_program"], r["name"]) for a in ARMS for r in runs[a].values()]
    out["load_before_busy_all_percent_min_max"] = [min(lb), max(lb)]
    out["load_before_foreign_max"] = max(fm)
    w("busy_all before a run: %.2f %% to %.2f %%. Largest foreign process before a run: %.1f %% (%s, %s)" % (min(lb), max(lb), *max(fm)))
    sh = {a: sorted(set(runs[a][p]["sha16"] for p in PASSES)) for a in ARMS}
    out["sha16_per_arm"] = sh
    w("build sha256 (first 16 digits) per arm: %s" % sh)

    (OUT / "recompute.json").write_text(json.dumps(out, indent=1))
    (OUT / "recompute.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
