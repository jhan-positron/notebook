#!/usr/bin/env python3
"""pr5022-amxoff-ab-20261126: collect the results of the A/B test into summary.json and print a text table.

Words: tron = the inference program; runtron = its command-line tool; AMX = Intel tile-matrix instructions.
Arm a = tron main without PR 5022 (commit 1a7e0b637e), AMX disabled by TRON_AMX_DISABLE=1.
Arm b = tron main with PR 5022 (commit 67a380d9c0), AMX disabled the same way.
Arm c = the build of arm b with AMX on (control, Muse Glimmer only).
Arm x = commit 73ab189135 (nightly build of 2026-11-25), arm y = commit d78690dbf6 (nightly builds of 2026-11-26
and 2026-11-27), both with AMX disabled. They run in the cells whose name ends with "-rng" (chain-range.sh).
A cell is one model with one setting.

Per throughput run (file rt/<cell>-<users>u-p<prompt>__<arm>__rep<n>.log) it reads:
  - decode speed: the mean over the users of runtron's "average tok/s" lines (tokens per second per user),
  - prefill time: the slowest user's "Parsing the prompt took" value in seconds.
Per identity run (file rt/id-<cell>__<a1|a2|b1>.log, TRON_ATTN_STATS=1) it reads the attention counters:
K tokens scored by AMX and by AVX, and the amx_available flag.
The load line of each run comes from rt-results.txt (written by run-one.sh before the run starts).

Decision rule (the rule of exec/glimext-20261018/gen_report.py): the difference is the mean of the paired
differences per repetition. The band is twice the larger standard deviation of the two arms.
"within the band" means |difference| <= band.

Usage: python3 collect.py [results folder]
"""
import json
import re
import statistics
import sys
from pathlib import Path

RES = Path(sys.argv[1] if len(sys.argv) > 1 else "/home/jhan/workspace/intel-AMX/exec/results/pr5022-amxoff-ab-20261126")
RUN_RE = re.compile(r"^(?P<cell>.+)-(?P<users>\d+)u-p(?P<prompt>\d+)__(?P<arm>[abcxy])__rep(?P<rep>\d+)$")
ID_RE = re.compile(r"^id-(?P<cell>.+)__(?P<run>[ab]\d)$")
PAIRS = (("a", "b", "b - a: effect of PR 5022 with AMX disabled"),
         ("b", "c", "c - b: effect of AMX in the build with the PR"),
         ("x", "y", "y - x: effect of all 6 commits of the nightly build of 2026-11-26, AMX disabled"),
         ("x", "a", "a - x: effect of PR 4466, PR 5174 and PR 5405, AMX disabled"),
         ("b", "y", "y - b: effect of PR 5430 and PR 5651, AMX disabled"))


def parse_run(path):
    tps, prefill, amx, avx = [], [], {}, {}
    version, available = None, None
    for line in path.read_text(errors="replace").splitlines():
        m = re.search(r"Generating (\d+) response tokens with (\d+) context took ([\d.]+) s at ([\d.]+) average tok/s", line)
        if m:
            tps.append(float(m.group(4)))
            continue
        m = re.search(r"Parsing the prompt took ([\d.eE+-]+) s at", line)
        if m:
            prefill.append(float(m.group(1)))
            continue
        m = re.search(r"Version: (\S+) hash: (\S+)", line)
        if m and version is None:
            version = m.group(1)
            continue
        m = re.search(r'"amx_available":(true|false)', line)
        if m and available is None:
            available = m.group(1) == "true"
        m = re.match(r"\[attn-stats\] (\S+)/\S+ totals: (\{.*\})", line)
        if m:
            try:
                d = json.loads(m.group(2))
            except json.JSONDecodeError:
                continue
            amx[m.group(1)] = d.get("ready_amx_k_tokens", 0) + d.get("pending_amx_k_tokens", 0)
            avx[m.group(1)] = d.get("ready_avx_k_tokens", 0) + d.get("pending_avx_k_tokens", 0)
    if not tps:
        return None
    return {
        "users": len(tps),
        "tps_user": statistics.fmean(tps),
        "prefill_s": max(prefill) if prefill else None,
        "amx_k_tokens": sum(amx.values()) if amx else None,
        "avx_k_tokens": sum(avx.values()) if avx else None,
        "amx_available": available,
        "version": version,
    }


def load_lines():
    out, run = {}, None
    f = RES / "rt-results.txt"
    if not f.exists():
        return out
    for line in f.read_text(errors="replace").splitlines():
        m = re.match(r"### run=(\S+) .* (\d{4}-\d\d-\d\dT[\d:]+Z)$", line)
        if m:
            run = m.group(1)
            out[run] = {"start": m.group(2)}
            continue
        if run and line.startswith("load: "):
            for k, v in re.findall(r"(\w+)=(\[[^\]]*\]|[\d. %]+?)(?= \w+=|$)", line[6:]):
                out[run][k] = v.strip()
    return out


def sd(xs):
    return statistics.stdev(xs) if len(xs) > 1 else 0.0


def main():
    loads = load_lines()
    runs, ids, settings = {}, {}, {}
    for p in sorted((RES / "rt").glob("*.log")):
        r = parse_run(p)
        if r is None:
            continue
        r.update(loads.get(p.stem, {}))
        m = RUN_RE.match(p.stem)
        if m:
            # A run counts only when every user finished. A run with failed requests has another load per user.
            r["complete"] = r["users"] == int(m.group("users"))
            runs.setdefault(m.group("cell"), {}).setdefault(m.group("arm"), {})[int(m.group("rep"))] = r
            settings[m.group("cell")] = {"users": int(m.group("users")), "prompt": int(m.group("prompt"))}
            continue
        m = ID_RE.match(p.stem)
        if m:
            ids.setdefault(m.group("cell"), {})[m.group("run")] = r
    cells = {}
    for cell, arms in runs.items():
        c = {"runs": arms, "settings": settings[cell], "identity_runs": ids.get(cell, {}), "compare": {}}
        for x, y, label in PAIRS:
            if x not in arms or y not in arms:
                continue
            for metric in ("tps_user", "prefill_s"):
                xs = {rep: r[metric] for rep, r in arms[x].items() if r[metric] is not None and r["complete"]}
                ys = {rep: r[metric] for rep, r in arms[y].items() if r[metric] is not None and r["complete"]}
                reps = sorted(set(xs) & set(ys))
                if not reps:
                    continue
                xv, yv = [xs[r] for r in reps], [ys[r] for r in reps]
                deltas = [ys[r] - xs[r] for r in reps]
                band = 2 * max(sd(xv), sd(yv))
                mx, my, d = statistics.fmean(xv), statistics.fmean(yv), statistics.fmean(deltas)
                c["compare"]["%s_%s_%s" % (y, x, metric)] = {
                    "label": label, "metric": metric, "reps": reps, x: xv, y: yv, "mean_" + x: mx, "mean_" + y: my,
                    "sd_" + x: sd(xv), "sd_" + y: sd(yv), "deltas": deltas, "delta": d, "delta_pct": 100.0 * d / mx,
                    "band": band, "band_pct": 100.0 * band / mx,
                    "verdict": "within the band" if abs(d) <= band else "outside the band",
                }
        cells[cell] = c
    out = {"cells": cells, "identity_only": {k: v for k, v in ids.items() if k not in cells}}
    for name in ("identity.txt", "build-a.txt", "build-b.txt", "build-x.txt", "build-y.txt", "chain.done", "range.done"):
        f = RES / name
        out[name] = f.read_text(errors="replace") if f.exists() else None
    (RES / "summary.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    for cell in sorted(set(cells) | set(ids)):
        print(f"== {cell} {settings.get(cell, '')}")
        for run, r in sorted(ids.get(cell, {}).items()):
            print(f"  identity run {run}: amx_available {r['amx_available']}, K tokens by AMX {r['amx_k_tokens']}, by AVX {r['avx_k_tokens']}")
        c = cells.get(cell)
        if not c:
            continue
        for arm in ("x", "a", "b", "c", "y"):
            for rep, r in sorted(c["runs"].get(arm, {}).items()):
                pf = "n/a" if r["prefill_s"] is None else f"{r['prefill_s']:.3f}"
                print(f"  arm {arm} rep {rep}{'' if r['complete'] else ' NOT COMPLETE, not compared'}: {r['tps_user']:.3f} tok/s per user, prefill {pf} s, users {r['users']}, "
                      f"start {r.get('start')}, socket0 {r.get('socket0_busy')}, socket1 {r.get('socket1_busy')}, "
                      f"our cores {r.get('our_app_cores_busy')}")
        for key, m in c["compare"].items():
            print(f"  {m['label']}, {m['metric']}: {m['delta']:+.3f} ({m['delta_pct']:+.2f}%), band {m['band']:.3f} "
                  f"({m['band_pct']:.2f}%): {m['verdict']}; values {key}: "
                  + ", ".join(f"{k}={['%.3f' % v for v in m[k]]}" for k in key.split('_')[:2][::-1]))


main()
