#!/usr/bin/env python3
"""Read-out of kvhello offset scans by the rule of the record (README.md, fixed 2026-12-03 22:50 UTC).

Rule: per output file, take the visit time of every setting (ns per visit, all threads together), per
repetition. The reference is the median setting (the setting whose mean visit time is the median of all
settings). A setting is SLOW when its paired difference against the median setting has its whole 97.5 %
interval above +1.0 % of the median visit time. FAST is the mirror case (whole interval below -1.0 %).

The paired difference is split into its three parts, each in percent of the visit time of the median setting:
  pre   the prepare part of a visit (fill of S with -inf, build of Q)
  k     the row loop (the dot products against the K rows)
  smv   the softmax step and the V sums
so pre + k + smv = tot.

Files of the job mode (kvhello -L 6 or -J 1) hold two more line types: J (one per thread and batch) and Y (one per
batch). For such a file the script applies the same rule to three more times, each against its own median setting:
  layer   time of one job, from its start to the moment when all threads have joined (thread 0 measures it)
  first   time of the first visit of a job (all threads together)
  later   time of the later visits of a job (all threads together)
It also prints the means that tell how close the run is to tron: ticks of a first and of a later visit, visits per
job, and per job and thread the wait for the job, the busy time and the wait in the join.

usage: kvhello_scan.py FILE... [--limit PCT] [--table] [--json OUT] [--by s|q|w] [--ref FILE]
  --by names the array whose offset the lists of slow and fast settings show (default s).
  --ref names an earlier scan. For every file the script then prints the correlation (Pearson) of its differences
  (visit time, in percent, one per setting) with those of the earlier scan, matched by the offset that --by names.
  --curve names a text table of another program: one line per offset, fields split by "|" or by spaces, the offset
  first. The script prints the correlation of the differences of every file with the last field of the table (or
  with field N, counted from 0, for --curve FILE:N), once for the visit time and once for its row loop part.
  Example: the scan of tron over the offset of the softmax array, results/amd-mech-20261130/andoria-b1a3/
  es-G-scan.txt (last field: ticks of the row loop per visit).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kvhello_report import mean_ci, read  # noqa: E402


def scan(path, limit_pct, by=0):
    hz, head, rows, offs = read(path)
    ns = 1e9 / hz
    sets = sorted(offs)
    reps = sorted(r for r in rows if all(s in rows[r] for s in sets))
    part = {s: {"pre": [], "k": [], "smv": [], "tot": [], "slow15": []} for s in sets}
    for r in reps:
        for s in sets:
            visits, pre, k, smv, wall, nblk, s15, s20 = rows[r][s][:8]
            part[s]["pre"].append(pre * ns / visits)
            part[s]["k"].append(k * ns / visits)
            part[s]["smv"].append(smv * ns / visits)
            part[s]["tot"].append((pre + k + smv) * ns / visits)
            part[s]["slow15"].append(100.0 * s15 / nblk)
    mean_tot = {s: sum(part[s]["tot"]) / len(reps) for s in sets}
    order = sorted(sets, key=lambda s: mean_tot[s])
    ref = order[(len(order) - 1) // 2]
    base = mean_tot[ref]
    out = []
    for s in sets:
        e = {"set": s, "s": offs[s][0], "q": offs[s][1], "w": offs[s][2], "tot_ns": mean_tot[s],
             "slow15_pct": sum(part[s]["slow15"]) / len(reps)}
        for name in ("pre", "k", "smv", "tot"):
            d = [a - b for a, b in zip(part[s][name], part[ref][name])]
            m, _sd, ci = mean_ci(d)
            e[name + "_pct"] = 100.0 * m / base
            e[name + "_ci_pct"] = 100.0 * ci / base
        e["slow"] = (e["tot_pct"] - e["tot_ci_pct"]) > limit_pct
        e["fast"] = (e["tot_pct"] + e["tot_ci_pct"]) < -limit_pct
        out.append(e)
    conf = next((h for h in head if "level=" in h or "L=" in h), head[0] if head else "")
    return {"file": path, "config": conf, "reps": len(reps), "settings": len(sets), "ref_set": ref,
            "ref_s": offs[ref][0], "ref_tot_ns": base, "limit_pct": limit_pct,
            "min_pct": min(e["tot_pct"] for e in out), "max_pct": max(e["tot_pct"] for e in out),
            "mean_ci_pct": sum(e["tot_ci_pct"] for e in out) / len(out),
            "slow": [(e["s"], e["q"], e["w"])[by] for e in out if e["slow"]],
            "fast": [(e["s"], e["q"], e["w"])[by] for e in out if e["fast"]], "by": "sqw"[by],
            "rows": out}


def corr_with(r, ref, by):
    """Pearson correlation of the differences of two scans, matched by the offset of the scanned array."""
    key = "sqw"[by]
    a = {e[key]: e["tot_pct"] for e in r["rows"]}
    b = {e[key]: e["tot_pct"] for e in ref["rows"]}
    ks = sorted(set(a) & set(b))
    if len(ks) < 3 or len(a) != len(r["rows"]) or len(b) != len(ref["rows"]):
        return None, len(ks)   # too few common offsets, or the scanned array is not the one that --by names
    return pearson([a[k] for k in ks], [b[k] for k in ks]), len(ks)


def pearson(xa, xb):
    n = len(xa)
    if n < 3:
        return None
    ma, mb = sum(xa) / n, sum(xb) / n
    va, vb = sum((x - ma) ** 2 for x in xa), sum((x - mb) ** 2 for x in xb)
    if va == 0 or vb == 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(xa, xb)) / (va * vb) ** 0.5


def read_curve(spec):
    """A table 'offset | value | value ...' or 'offset value ...'. Returns {offset: value of the chosen field}."""
    path, col = spec, -1
    if ":" in spec and spec.rsplit(":", 1)[1].lstrip("-").isdigit():
        path, col = spec.rsplit(":", 1)[0], int(spec.rsplit(":", 1)[1])
    out = {}
    for line in open(path):
        f = [x.strip() for x in (line.split("|") if "|" in line else line.split())]
        try:
            out[int(f[0])] = float(f[col].split()[0])
        except (ValueError, IndexError):
            continue
    return path, out


def corr_curve(r, curve, by):
    """Correlation of the differences of a scan (visit time, row loop part) with a curve of another program."""
    key = "sqw"[by]
    if len({e[key] for e in r["rows"]}) != len(r["rows"]):
        return None, None, 0
    ks = sorted(k for k in (e[key] for e in r["rows"]) if k in curve)
    rows = {e[key]: e for e in r["rows"]}
    ref = [curve[k] for k in ks]
    return (pearson([rows[k]["tot_pct"] for k in ks], ref), pearson([rows[k]["k_pct"] for k in ks], ref), len(ks))


def rule(vals, sets, limit_pct):
    """The rule of the record for one time. vals[set] = one value per repetition (the same repetitions for all)."""
    n = len(vals[sets[0]])
    mean = {s: sum(vals[s]) / n for s in sets}
    order = sorted(sets, key=lambda s: mean[s])
    ref = order[(len(order) - 1) // 2]
    base = mean[ref]
    rows = {}
    for s in sets:
        m, _sd, ci = mean_ci([a - b for a, b in zip(vals[s], vals[ref])])
        pct, cip = 100.0 * m / base, 100.0 * ci / base
        rows[s] = {"mean": mean[s], "pct": pct, "ci_pct": cip, "slow": pct - cip > limit_pct,
                   "fast": pct + cip < -limit_pct}
    return {"ref_set": ref, "ref": base, "min_pct": min(r["pct"] for r in rows.values()),
            "max_pct": max(r["pct"] for r in rows.values()),
            "mean_ci_pct": sum(r["ci_pct"] for r in rows.values()) / len(rows), "rows": rows}


def scan_jobs(path, limit_pct, by=0):
    """Job mode: the rule for the layer time and for the first and later visits. None for a file with no J lines."""
    hz = None
    jsum, ysum, offs = {}, {}, {}
    for line in open(path):
        if line.startswith("# tsc_hz="):
            hz = float(line.split("tsc_hz=")[1].split()[0])
        elif line.startswith("J "):
            f = line.split()
            key = (int(f[1]), int(f[2]))
            offs[key[1]] = (int(f[3]), int(f[4]), int(f[5]))
            v = [int(x) for x in f[8:]]
            acc = jsum.setdefault(key, [0] * len(v))
            for i, x in enumerate(v):
                acc[i] += x
        elif line.startswith("Y "):
            f = line.split()
            ysum[(int(f[1]), int(f[2]))] = [int(x) for x in f[6:]]
    if not jsum or not hz:
        return None
    ns = 1e9 / hz
    sets = sorted(offs)
    reps = sorted({r for r, _s in jsum})
    reps = [r for r in reps if all((r, s) in jsum and (r, s) in ysum for s in sets)]
    # J: jobs n_first first n_later later wait busy join fold ...; Y: jobs layer layer_max sections cycle
    times = {
        "layer": {s: [ysum[(r, s)][1] * ns / ysum[(r, s)][0] for r in reps] for s in sets},
        "first": {s: [jsum[(r, s)][2] * ns / jsum[(r, s)][1] for r in reps] for s in sets},
    }
    if all(jsum[(r, s)][3] for r in reps for s in sets):
        times["later"] = {s: [jsum[(r, s)][4] * ns / jsum[(r, s)][3] for r in reps] for s in sets}
    out = {"reps": len(reps), "settings": len(sets), "metrics": {}}
    for name, vals in times.items():
        res = rule(vals, sets, limit_pct)
        res["slow"] = [offs[s][by] for s in sets if res["rows"][s]["slow"]]
        res["fast"] = [offs[s][by] for s in sets if res["rows"][s]["fast"]]
        res["rows"] = [dict(res["rows"][s], set=s, s=offs[s][0], q=offs[s][1], w=offs[s][2]) for s in sets]
        out["metrics"][name] = res
    tot = [sum(jsum[k][i] for k in jsum) for i in range(9)]
    ytot = [sum(ysum[k][i] for k in ysum) for i in range(5)]
    out["means"] = {"first_ticks": tot[2] / tot[1], "later_ticks": tot[4] / tot[3] if tot[3] else float("nan"),
                    "visits_per_job": (tot[1] + tot[3]) / tot[0], "wait_ticks": tot[5] / tot[0],
                    "busy_ticks": tot[6] / tot[0], "join_ticks": tot[7] / tot[0], "fold_ticks": tot[8] / tot[0],
                    "layer_ticks": ytot[1] / ytot[0], "cycle_ticks": ytot[4] / ytot[0], "ns_per_tick": ns}
    return out


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    limit = float(args[args.index("--limit") + 1]) if "--limit" in args else 1.0
    out_json = args[args.index("--json") + 1] if "--json" in args else None
    table = "--table" in args
    by = "sqw".index(args[args.index("--by") + 1]) if "--by" in args else 0
    ref_path = args[args.index("--ref") + 1] if "--ref" in args else None
    curve_path, curve = read_curve(args[args.index("--curve") + 1]) if "--curve" in args else (None, None)
    skip = set()
    for flag in ("--limit", "--json", "--by", "--ref", "--curve"):
        if flag in args:
            skip.add(args.index(flag))
            skip.add(args.index(flag) + 1)
    files = [a for i, a in enumerate(args) if i not in skip and a != "--table"]
    results = []
    ref = scan(ref_path, limit, by) if ref_path else None
    print("%-34s %4s %4s %10s %8s %8s %7s  %s" % ("file", "reps", "sets", "median ns", "min %", "max %",
                                                 "±ci %", "slow settings (offset of the scanned array)"))
    for f in files:
        r = scan(f, limit, by)
        results.append(r)
        slow = ",".join(str(x) for x in r["slow"]) or "none"
        fast = (" | fast: " + ",".join(str(x) for x in r["fast"])) if r["fast"] else ""
        print("%-34s %4d %4d %10.1f %+8.2f %+8.2f %7.2f  %s%s" % (
            os.path.basename(f)[:34], r["reps"], r["settings"], r["ref_tot_ns"], r["min_pct"], r["max_pct"],
            r["mean_ci_pct"], slow, fast))
        if ref:
            c, n = corr_with(r, ref, by)
            r["ref"] = {"file": ref_path, "corr": c, "offsets": n}
            print("  correlation with %s: %s over %d offsets of %s" % (
                os.path.basename(ref_path), "%.3f" % c if c is not None else "not defined", n, "SQW"[by]))
        if curve:
            ct, ck, n = corr_curve(r, curve, by)
            r["curve"] = {"file": curve_path, "corr_visit": ct, "corr_row_loop": ck, "offsets": n}
            print("  correlation with %s: visit time %s, row loop part %s, over %d offsets of %s" % (
                os.path.basename(curve_path), "%.3f" % ct if ct is not None else "not defined",
                "%.3f" % ck if ck is not None else "not defined", n, "SQW"[by]))
        jobs = scan_jobs(f, limit, by)
        if jobs:
            r["jobs"] = jobs
            for name, m in jobs["metrics"].items():
                slow = ",".join(str(x) for x in m["slow"]) or "none"
                fast = (" | fast: " + ",".join(str(x) for x in m["fast"])) if m["fast"] else ""
                print("%-34s %4d %4d %10.1f %+8.2f %+8.2f %7.2f  %s%s" % (
                    "  job mode: " + name + " time", jobs["reps"], jobs["settings"], m["ref"], m["min_pct"],
                    m["max_pct"], m["mean_ci_pct"], slow, fast))
            a = jobs["means"]
            print("  job mode means: first visit %.0f ticks, later visit %.0f ticks, %.2f visits per job; per job and "
                  "thread: wait %.0f, busy %.0f, join %.0f ticks; layer %.0f ticks, job period %.0f ticks "
                  "(1 tick = %.4f ns)" % (a["first_ticks"], a["later_ticks"], a["visits_per_job"], a["wait_ticks"],
                                          a["busy_ticks"], a["join_ticks"], a["layer_ticks"], a["cycle_ticks"],
                                          a["ns_per_tick"]))
        if table:
            print("    %5s %5s %5s | %9s | %16s | %7s %7s %7s | %6s" % (
                "S", "Q", "W", "visit ns", "tot % ± ci", "pre %", "k %", "smv %", "slow15"))
            for e in r["rows"]:
                flag = " SLOW" if e["slow"] else (" FAST" if e["fast"] else "")
                print("    %5d %5d %5d | %9.1f | %+7.2f ± %5.2f | %+7.2f %+7.2f %+7.2f | %6.2f%s" % (
                    e["s"], e["q"], e["w"], e["tot_ns"], e["tot_pct"], e["tot_ci_pct"], e["pre_pct"],
                    e["k_pct"], e["smv_pct"], e["slow15_pct"], flag))
            if jobs:
                names = list(jobs["metrics"])
                print("    %5s %5s %5s | %s" % ("S", "Q", "W", " | ".join("%-22s" % (n + " % ± ci") for n in names)))
                for i, e in enumerate(jobs["metrics"][names[0]]["rows"]):
                    cells = []
                    for n in names:
                        x = jobs["metrics"][n]["rows"][i]
                        cells.append("%+7.2f ± %5.2f %-6s" % (x["pct"], x["ci_pct"],
                                                              "SLOW" if x["slow"] else "FAST" if x["fast"] else ""))
                    print("    %5d %5d %5d | %s" % (e["s"], e["q"], e["w"], " | ".join(cells)))
    if out_json:
        json.dump(results, open(out_json, "w"), indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
