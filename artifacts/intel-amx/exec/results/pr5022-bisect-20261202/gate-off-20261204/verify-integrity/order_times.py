#!/usr/bin/env python3
"""Integrity check of the gate-off runs: completeness, order, times, position against decode perf.

Reads only: l2-chain.log, the run records (through runs.json of parse_runs.py), file change times.
Pair = change of decode perf from the first arm to the second arm in percent of the first arm, one value per pass.
Interval = 97.5 % confidence interval of the mean (Student's t, 4.1765 for 4 values), as in analyze.py.
"""
import datetime
import json
import math
import os
import re
import statistics
from collections import defaultdict
from pathlib import Path

RES = Path("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07")
V = Path(__file__).parent
runs = json.loads((V / "runs.json").read_text())
UTC = datetime.timezone.utc
ARMS = "CDgopl"
T4 = 4.1765


def ts(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=UTC)


lines = (RES / "l2-chain.log").read_text(errors="replace").splitlines()
ev = []          # (time, kind, run, extra)
order = {}
chains = []
for i, line in enumerate(lines):
    m = re.match(r"=== .* L2 chain (\S+) started (\S+)Z on (\S+) pid (\d+) PASSES=\[([^\]]*)\] CELLS=\[([^\]]*)\] ARMS=\[([^\]]*)\] ROUNDS=(\d+) SEED=(\d+)", line)
    if m and m.group(2).startswith("2026-12-04"):
        chains.append({"name": m.group(1), "start": m.group(2), "pid": m.group(4), "passes": m.group(5), "arms": m.group(7), "rounds": m.group(8), "seed": m.group(9), "line": i + 1})
    m = re.match(r"=== L2 chain (\S+) finished (\S+)Z: (.*) ===", line)
    if m and m.group(2).startswith("2026-12-04"):
        chains[-1]["end"], chains[-1]["result"] = m.group(2), m.group(3)
    m = re.match(r"(2026-12-04T\S+)Z pass (\d+) cell G arm order: (.*)$", line)
    if m:
        order[int(m.group(2))] = m.group(3).split()
    m = re.match(r"(2026-12-04T\S+)Z start (G__([a-zA-Z])__p(\d+)) \(attempt (\d+)\)", line)
    if m:
        ev.append((ts(m.group(1)), "start", m.group(2), int(m.group(5))))
    m = re.match(r"(2026-12-04T\S+)Z end (G__([a-zA-Z])__p(\d+)) rc=(\S+)", line)
    if m:
        ev.append((ts(m.group(1)), "end", m.group(2), m.group(5)))

print("1. chains of 2026-12-04 in l2-chain.log")
for c in chains:
    print("  line %d: %s pid %s passes [%s] arms [%s] rounds %s seed %s: %sZ to %sZ, %s" % (
        c["line"], c["name"], c["pid"], c["passes"], c["arms"], c["rounds"], c["seed"], c["start"], c.get("end"), c.get("result")))
other_day = [l for l in lines if "2026-12-04" in l and not re.search(r"2026-12-04T(16|17):", l)]
print("  lines of 2026-12-04 outside 16:00 to 17:59 UTC: %d" % len(other_day))

print("\n2. runs: start, end, duration, attempts, return code; gap to the next start")
win = {}
attempts = defaultdict(list)
for t, kind, run, x in ev:
    if kind == "start":
        attempts[run].append(x)
        win[run] = [t, None, None]
    else:
        win[run][1], win[run][2] = t, x
seq = sorted(win.items(), key=lambda x: x[1][0])
prev_end = None
gaps = []
overlap = 0
for run, (a, b, rc) in seq:
    r = runs[run]
    gap = (a - prev_end).total_seconds() if prev_end else None
    if gap is not None:
        gaps.append((gap, run))
        if gap < 0:
            overlap += 1
    ok_m = datetime.datetime.fromtimestamp(os.stat(RES / "l2" / (run + ".ok")).st_mtime, UTC)
    js_m = datetime.datetime.fromtimestamp(os.stat(RES / "l2" / (run + ".json")).st_mtime, UTC)
    print("  %-12s start %s end %s  %3d s  attempts %s rc=%s  gap before %s s  header %s  json file %s  .ok file %s  load wall %s s" % (
        run, a.strftime("%T"), b.strftime("%T"), (b - a).total_seconds(), attempts[run], rc,
        "%.0f" % gap if gap is not None else "-", r["header_time"][11:19], js_m.strftime("%T"), ok_m.strftime("%T"), r["load_wall"]))
    win[run].append(js_m)
    prev_end = b
print("  runs with a start and an end: %d; runs with more than one attempt: %d; return codes: %s" % (
    len(seq), sum(1 for v in attempts.values() if len(v) > 1), sorted(set(v[2] for v in win.values()))))
print("  overlaps (a start before the end of the run before): %d" % overlap)
print("  gaps between an end and the next start: min %.0f s, max %.0f s (before %s); sum %.0f s" % (
    min(g for g, _ in gaps), max(g for g, _ in gaps), max(gaps)[1], sum(g for g, _ in gaps)))
durs = [(v[1] - v[0]).total_seconds() for k, v in win.items() if runs[k]["pass"] < 9000]
print("  duration of the 24 counted runs: min %.0f s, max %.0f s" % (min(durs), max(durs)))
first = min(v[0] for k, v in win.items() if runs[k]["pass"] < 9000)
last = max(v[1] for k, v in win.items() if runs[k]["pass"] < 9000)
print("  counted runs: first start %s, last end %s; time inside a run window %.0f s of %.0f s (%.1f %%)" % (
    first.strftime("%T"), last.strftime("%T"), sum(durs), (last - first).total_seconds(), 100 * sum(durs) / (last - first).total_seconds()))
print("  time from a run start (chain log) to the header line of the run record: %s s" % sorted(set(
    int((ts(runs[k]["header_time"][:19]) - v[0]).total_seconds()) for k, v in win.items())))

print("\n3. completeness: one run per arm and pass")
for p in (601, 602, 603, 604):
    have = sorted(r["arm"] for r in runs.values() if r["pass"] == p)
    print("  pass %d: arms with a run record %s; order in the chain log: %s" % (p, "".join(have), " ".join(order[p])))
extra = sorted(f.name for f in (RES / "l2").glob("G__*__p6*") if not re.match(r"G__[CDgopl]__p60[1-4]\.(txt|json|ok)$", f.name))
print("  other files named G__*__p6* in l2: %s" % (extra or "none"))
fails = sorted(f.name for f in (RES / "l2").iterdir() if re.search(r"p(60\d|960\d)", f.name) and not f.name.endswith((".txt", ".json", ".ok")))
print("  files of these passes with another ending (failed attempts would leave one): %s" % (fails or "none"))

print("\n4. position inside the pass")
pos = {}
for p in (601, 602, 603, 604):
    for i, a in enumerate(order[p]):
        pos[(a, p)] = i + 1
print("  arm: position in pass 601 602 603 604, mean")
for a in ARMS:
    ps = [pos[(a, p)] for p in (601, 602, 603, 604)]
    print("   %s: %s  mean %.2f  first %d times, last %d times" % (a, ps, statistics.fmean(ps), ps.count(1), ps.count(6)))
tps = {(r["arm"], r["pass"]): r["tps"] for r in runs.values() if r["pass"] < 9000}
mean = {a: statistics.fmean(tps[(a, p)] for p in (601, 602, 603, 604)) for a in ARMS}
print("  arm means (tokens per second): " + "  ".join("%s %.3f" % (a, mean[a]) for a in ARMS))
dev = [(pos[k], 100 * (tps[k] / mean[k[0]] - 1), k) for k in tps]


def pearson(x, y):
    mx, my = statistics.fmean(x), statistics.fmean(y)
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return sxy / math.sqrt(sxx * syy), sxy / sxx


x, y = [d[0] for d in dev], [d[1] for d in dev]
r, slope = pearson(x, y)
print("  deviation of a run from the mean of its arm (percent) against the position 1 to 6: r = %+.3f, slope %+.4f %% per position (24 runs)" % (r, slope))
for q in range(1, 7):
    ds = [(d[1], d[2]) for d in dev if d[0] == q]
    print("   position %d: mean deviation %+.3f %%  (%s)" % (q, statistics.fmean(v for v, _ in ds), "  ".join("%s p%d %+.2f" % (k[0], k[1], v) for v, k in ds)))
x2 = [d for d in dev if d[2] != ("g", 601)]
r2, s2 = pearson([d[0] for d in x2], [d[1] for d in x2])
mg = statistics.fmean(tps[("g", p)] for p in (602, 603, 604))
x3 = [(d[0], 100 * (tps[d[2]] / (mg if d[2][0] == "g" else mean[d[2][0]]) - 1)) for d in x2]
r3, s3 = pearson([d[0] for d in x3], [d[1] for d in x3])
print("  the same without the run G__g__p601 (arm g mean from 3 runs): r = %+.3f, slope %+.4f %% per position (23 runs)" % (r3, s3))
# time order in the queue
seqno = {run: i + 1 for i, (run, _) in enumerate(s for s in seq if runs[s[0]]["pass"] < 9000)}
xs = [seqno["G__%s__p%d" % k] for k in tps]
ys = [100 * (tps[k] / mean[k[0]] - 1) for k in tps]
r4, s4 = pearson(xs, ys)
print("  deviation against the number of the run in the queue (1 to 24): r = %+.3f, slope %+.4f %% per run" % (r4, s4))
print("  first run of each pass against the rest: mean deviation %+.3f %% (4 runs) against %+.3f %% (20 runs)" % (
    statistics.fmean(d[1] for d in dev if d[0] == 1), statistics.fmean(d[1] for d in dev if d[0] != 1)))
print("  mean deviation per pass (all 6 arms): " + "  ".join("%d %+.3f %%" % (p, statistics.fmean(100 * (tps[(a, p)] / mean[a] - 1) for a in ARMS)) for p in (601, 602, 603, 604)))


def pair(a, b, passes=(601, 602, 603, 604), sub=None):
    d = []
    for p in passes:
        va = (sub or {}).get((a, p), tps[(a, p)])
        vb = (sub or {}).get((b, p), tps[(b, p)])
        d.append(100 * (vb / va - 1))
    m = statistics.fmean(d)
    if len(d) < 2:
        return m, None, None, d
    t = {4: 4.1765, 3: 6.2053}[len(d)]
    h = t * statistics.stdev(d) / math.sqrt(len(d))
    return m, m - h, m + h, d


print("\n5. pairs computed again from the run records (field summary.tps)")
PAIRS = "C:D C:g C:o C:p C:l g:o g:p o:p o:l p:l D:g D:o D:p D:l".split()
for pq in PAIRS:
    a, b = pq.split(":")
    m, lo, hi, d = pair(a, b)
    print("   %s to %s: mean %+.2f %%, interval %+.2f to %+.2f, per pass %s" % (a, b, m, lo, hi, "  ".join("%+.2f" % v for v in d)))

print("\n6. what the low run G__g__p601 does to the pairs with arm g")
for pq in ("C:g", "g:o", "g:p", "D:g"):
    a, b = pq.split(":")
    m, lo, hi, d = pair(a, b)
    m3, lo3, hi3, d3 = pair(a, b, passes=(602, 603, 604))
    print("   %s to %s: 4 passes %+.2f %% (%+.2f to %+.2f); passes 602 to 604 only %+.2f %% (3 values, t 6.2053: %+.2f to %+.2f)" % (a, b, m, lo, hi, m3, lo3, hi3))
print("   G__g__p601 %.3f against the mean of the other three runs of arm g %.3f: %+.2f %%" % (tps[("g", 601)], mg, 100 * (tps[("g", 601)] / mg - 1)))

print("\n7. position difference inside each pair (position of the second arm minus position of the first arm)")
for pq in PAIRS:
    a, b = pq.split(":")
    dd = [pos[(b, p)] - pos[(a, p)] for p in (601, 602, 603, 604)]
    print("   %s to %s: %s  mean %+.2f; with the slope of point 4 (%+.4f %% per position) the pair moves by %+.3f points" % (
        a, b, dd, statistics.fmean(dd), slope, slope * statistics.fmean(dd)))
(V / "windows.json").write_text(json.dumps({k: [v[0].isoformat(), v[1].isoformat(), v[2]] for k, v in win.items()}, indent=1))
