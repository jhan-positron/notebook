#!/usr/bin/env python3
"""Update pair (v_star written, O read) for every v_star offset that is a multiple of 64 bytes.
For each offset: the model count of the pair VS>O (window 56) per scan placement, and the least squares slope of
the kernel time on that count, in ticks per event per page visit, with 2 standard errors.
Read only. Usage: vsshift_bound.py ALIAS_MODEL_PY READOUT_JSON"""
import json, sys, math, statistics, time
src = open(sys.argv[1]).read()
assert src.count('"VS": 0,') == 1
ns = {}
exec(compile(src.replace('"VS": 0,', '"VS": VS0,').replace('if __name__ == "__main__":', 'if False:'), "alias_model_vsshift", "exec"), ns)
d = json.load(open(sys.argv[2]))
pl = d["plan"]["placements"]
cells = {c: {int(k): v for k, v in d["part_b"][c]["measures"]["kernel"]["d"].items()} for c in ("T", "X")}
need = sorted(set(cells["T"]) | set(cells["X"]))
t0 = time.time()
cnt = {}
for vs in range(0, 4096, 64):
    ns["VS0"] = vs
    for i in need:
        cnt[(vs, i)] = ns["table"](pl[i], (56,))[56].get("VS>O", 0)
print("model runs: %d in %.0f s" % (len(cnt), time.time() - t0))
dep = sum(cnt[(vs, i)] == cnt[(0, j)] for vs in range(0, 4096, 64) for i in need for j in need if (pl[i]["O"] - vs) % 4096 == pl[j]["O"] % 4096)
tot = sum(1 for vs in range(0, 4096, 64) for i in need for j in need if (pl[i]["O"] - vs) % 4096 == pl[j]["O"] % 4096)
print("check: the count depends on (O - v_star) modulo 4096 alone in %d of %d comparable cases" % (dep, tot))
allc = sorted({v for v in cnt.values()})
print("counts over all offsets and placements: %d to %d" % (allc[0], allc[-1]))
for cell in ("T", "X"):
    dd = cells[cell]; visit = 64 * d["part_b"][cell]["measures"]["kernel"]["base_mean"]
    rows = []
    for vs in range(0, 4096, 64):
        xs = [cnt[(vs, i)] for i in dd]; ys = [dd[i] for i in dd]
        n = len(xs); mx, my = statistics.fmean(xs), statistics.fmean(ys)
        sxx = sum((x - mx) ** 2 for x in xs)
        if sxx == 0: continue
        sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        b = sxy / sxx; res = [y - my - b * (x - mx) for x, y in zip(xs, ys)]
        se = math.sqrt(sum(r * r for r in res) / (n - 2) / sxx)
        rows.append((vs, b / 100 * visit, 2 * se / 100 * visit, min(xs), max(xs)))
    r0 = [r for r in rows if r[0] == 0][0]
    print("cell %s, n %d: v_star at 0: slope %+.3f ticks per event (2 se %.3f), count range %d to %d" % (cell, len(dd), r0[1], r0[2], r0[3], r0[4]))
    hi = max(rows, key=lambda r: r[1] + r[2]); lo = min(rows, key=lambda r: r[1] - r[2])
    print("   over the %d offsets: largest upper end %+.3f ticks per event (offset %d, slope %+.3f, 2 se %.3f, count range %d to %d); smallest lower end %+.3f (offset %d, slope %+.3f, 2 se %.3f)" % (
        len(rows), hi[1] + hi[2], hi[0], hi[1], hi[2], hi[3], hi[4], lo[1] - lo[2], lo[0], lo[1], lo[2]))
    big = [r for r in rows if abs(r[1]) > r[2]]
    print("   offsets whose slope is larger than its 2 se: %d of %d: %s" % (len(big), len(rows), " ".join("%d:%+.2f" % (r[0], r[1]) for r in big)))
    print("   at the largest upper end, the full count range of that offset gives %+.3f %% of the kernel time" % ((hi[1] + hi[2]) * (hi[4] - hi[3]) / visit * 100))
