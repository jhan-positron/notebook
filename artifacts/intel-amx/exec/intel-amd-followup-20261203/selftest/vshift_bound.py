#!/usr/bin/env python3
"""Second kernel pair (O written, V plane read) for every V plane offset that the 64-byte alignment allows.
1. The model count of the pair for the 41 placements, with the V plane at v = 0, 64, ..., 448 (modulo 512) and at
   two offsets that are not a multiple of 512 above them (2048 + v), from the reviewer's model (source read, the
   fixed V base replaced; nothing is written to the reviewer's folder).
2. For each v: least squares slope of the kernel time of the scan placements on that count, in ticks per event
   per page visit, with 2 standard errors.
Read only. Usage: vshift_bound.py ALIAS_MODEL_PY READOUT_JSON"""
import json, sys, math, statistics
src = open(sys.argv[1]).read()
assert src.count('"V": 0,') == 1
ns = {}
exec(compile(src.replace('"V": 0,', '"V": V0,').replace('if __name__ == "__main__":', 'if False:'), "alias_model_vshift", "exec"), ns)
d = json.load(open(sys.argv[2]))
pl = d["plan"]["placements"]
def count_ov(p, v, window=56):
    ns["V0"] = v
    return ns["table"](p, (window,))[window].get("O>V", 0)
named = {"N": d["plan"]["placement_n"], "N2": d["plan"]["placement_n2"], "E0": pl[0], "DB": d["plan"]["placement_d"]}
print("1. model count of the pair O>V (window 56) by V plane offset")
for v in list(range(0, 512, 64)) + [2048, 2048 + 192]:
    cnt = [count_ov(p, v) for p in pl]
    tri = {0: 0, 64: 32, 128: 64, 192: 96, 256: 128, 320: 96, 384: 64, 448: 32}
    same = sum(c == tri[(p["O"] - v) % 512] for c, p in zip(cnt, pl))
    print("   V %4d: counts of the 41 placements %s; equal to the triangle of (O - V) mod 512 in %d of 41; N %d, N2 %d, N - N2 %+d, E0 %d, DB %d" % (
        v, sorted(set(cnt)), same, count_ov(named["N"], v), count_ov(named["N2"], v), count_ov(named["N"], v) - count_ov(named["N2"], v), count_ov(named["E0"], v), count_ov(named["DB"], v)))
print("2. kernel time of the scan placements against that count, per V plane offset (modulo 512)")
for cell in ("T", "X"):
    m = d["part_b"][cell]["measures"]["kernel"]
    dd = {int(k): v for k, v in m["d"].items()}          # percent from the mean of placement 0
    visit = 64 * m["base_mean"]
    worst = None
    for v in range(0, 512, 64):
        xs = [count_ov(pl[i], v) for i in dd]; ys = [dd[i] for i in dd]
        n = len(xs); mx, my = statistics.fmean(xs), statistics.fmean(ys)
        sxx = sum((x - mx) ** 2 for x in xs); sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
        b = sxy / sxx; res = [y - my - b * (x - mx) for x, y in zip(xs, ys)]
        se = math.sqrt(sum(r * r for r in res) / (n - 2) / sxx)
        bt, set_ = b / 100 * visit, se / 100 * visit
        print("   cell %s, V %3d: n %d, slope %+.3f ticks per event (2 se %.3f), so from %+.3f to %+.3f; over 128 events: %+.3f %% of the kernel time (from %+.3f to %+.3f %%)" % (
            cell, v, n, bt, 2 * set_, bt - 2 * set_, bt + 2 * set_, b * 128, (b - 2 * se) * 128, (b + 2 * se) * 128))
        hi = bt + 2 * set_
        if worst is None or hi > worst[0]: worst = (hi, v, (b + 2 * se) * 128)
    print("   cell %s: largest upper end over the 8 offsets: %+.3f ticks per event (V %d), %+.3f %% of the kernel time for 128 events. 5 cycles per event would give %.2f %% for 128 events (one tick taken as one cycle)." % (
        cell, worst[0], worst[1], worst[2], 640 / visit * 100))
