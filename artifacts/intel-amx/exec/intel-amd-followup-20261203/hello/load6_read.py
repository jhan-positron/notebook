#!/usr/bin/env python3
"""load6_read.py FILE [--json OUT]: table of a run file of the lab copy kvmini4.load6 (and kvmini4.load5 steps).

kvmini4.load6 can set the place of qsrc (the heap source of the 16 query rows, 4 KiB, copied into Q in the prepare
step of every visit) inside its 4 KiB page (KV_QSRC), and prints one "A" line per lab thread with its addresses.

Table 1, one row per step ("== label"):
  lab      number of lab threads
  str      number of stream threads and their mode
  qsrc     KV_QSRC of the step: the place of qsrc inside its page for every lab thread; "malloc" = where malloc
           puts it (then the lowest and highest place of the lab threads follow); "-" = a step of kvmini4.load5
  W        the two offsets of W of the pair
  v1088    lab visit in ns with W at 1,088 (mean of the lab threads)
  vother   lab visit in ns with W at the other offset of the pair
  d ns     visit with W at the first offset minus the visit with W at the second, in ns (mean of the lab threads)
  pair     the same in % of the second, with the standard error over the 30 rounds
  thr ns   lowest and highest difference of a single lab thread, in ns
  M1       v1088 divided by the visit of the first step without stream threads with the same number of lab threads
  rate     mean rate of a stream thread in GB/s (1e9 bytes handled per second)
  M2       rate divided by the rate of the step with ONE stream thread in the same mode
  row1088  row loop time in ns with W at 1,088
  rank     only for qsrc = malloc: rank correlation (Spearman) over the lab threads between the place of qsrc
           and the difference in ns
Table 2: the steps with a set place of qsrc, W 2,560 against 1,088, no prefetch request, sorted by the place.
"""
import json
import re
import sys


def parse(path):
    steps, cur = [], None
    for line in open(path, errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("== "):
            cur = {"label": line[3:], "thr": [], "addr": [], "problem": False}
            steps.append(cur)
            continue
        if cur is None:
            continue
        m = re.match(r"kvmini4: (\d+) threads, (.*?), S and Q at offset (\d+), prefetch request (\d+) rows", line)
        if m:
            cur["lab"] = int(m.group(1)); cur["pages"] = m.group(2); cur["prefetch"] = int(m.group(4))
        m = re.match(r"W at offset\s+(\d+) \((slow|fast)\?\)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", line)
        if m:
            k = "s" if m.group(2) == "slow" else "f"
            cur[k + "_off"] = int(m.group(1)); cur[k + "_row"] = float(m.group(3))
            cur[k + "_soft"] = float(m.group(4)); cur[k + "_visit"] = float(m.group(5))
        m = re.match(r"difference of the visit time: ([-+\d.]+) ns = ([-+\d.]+) % \(standard error ([\d.]+) %", line)
        if m:
            cur["d_ns"] = float(m.group(1)); cur["d_pct"] = float(m.group(2)); cur["se"] = float(m.group(3))
        m = re.match(r"stream threads: (\d+) \(48 MiB each, (?:mode (\w+)|read again and again)\)", line)
        if m:
            cur["str"] = int(m.group(1)); cur["mode"] = m.group(2) or "read"
        m = re.match(r"stream rate over ([\d.]+) s: mean ([\d.]+) GB/s per thread \(lowest ([\d.]+), highest ([\d.]+)\), "
                     r"total ([\d.]+) GB/s handled, (.*)$", line)
        if m:
            cur["rate_s"] = float(m.group(1)); cur["rate"] = float(m.group(2)); cur["rate_lo"] = float(m.group(3))
            cur["rate_hi"] = float(m.group(4)); cur["total"] = float(m.group(5))
        m = re.match(r"T\s+(\d+) cpu\s+(\d+) slice\s+\d+ :\s+([\d.]+)\s+([\d.]+) :\s+([\d.]+)\s+([\d.]+) :\s+([-+\d.]+) ns\s+([-+\d.]+) %", line)
        if m:
            cur["thr"].append({"cpu": int(m.group(2)), "s_row": float(m.group(3)), "s_soft": float(m.group(4)),
                               "f_row": float(m.group(5)), "f_soft": float(m.group(6)), "d_ns": float(m.group(7)),
                               "d_pct": float(m.group(8))})
        m = re.match(r"addresses per thread \(KV_QSRC (-?\d+)\)", line)
        if m:
            cur["qsrc"] = int(m.group(1))
        m = re.match(r"A\s+(\d+) cpu\s+(\d+) : qsrc (0x[0-9a-f]+) in page\s+(\d+) : res (0x[0-9a-f]+) rec (0x[0-9a-f]+) "
                     r"kv (0x[0-9a-f]+) pool (0x[0-9a-f]+) : stack (0x[0-9a-f]+) in page\s+(\d+)", line)
        if m:
            cur["addr"].append({"cpu": int(m.group(2)), "qsrc": m.group(3), "qsrc_in_page": int(m.group(4)),
                                "res": m.group(5), "rec": m.group(6), "kv": m.group(7), "pool": m.group(8),
                                "stack": m.group(9), "stack_in_page": int(m.group(10)),
                                "pool_in_page": int(m.group(8), 16) & 4095})
        if line.startswith("PROBLEM") or "no 1 GiB pages" in line:
            cur["problem"] = True
    return steps


def ranks(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2.0 + 1
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = ranks(x), ranks(y)
    n = len(x)
    mx, my = sum(rx) / n, sum(ry) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx = sum((a - mx) ** 2 for a in rx); syy = sum((b - my) ** 2 for b in ry)
    return sxy / (sxx * syy) ** 0.5 if sxx > 0 and syy > 0 else None


def main():
    path = sys.argv[1]
    steps = parse(path)
    ref, solo = {}, {}
    for s in steps:
        if "f_visit" not in s:
            continue
        if s.get("str", 0) == 0 and s["lab"] not in ref and s["s_off"] != s["f_off"]:
            ref[s["lab"]] = s["f_visit"]
        if s.get("str", 0) == 1 and "rate" in s and s["mode"] not in solo:
            solo[s["mode"]] = s["rate"]
    print("file %s: %d steps; reference visit without stream threads (ns) by lab thread count: %s; rate of one stream "
          "thread alone (GB/s) by mode: %s" % (path, len(steps), ref, solo))
    print("%-74s %3s %-9s %-14s %-9s %8s %8s %8s %-15s %-17s %5s %5s %5s %8s %6s" % (
        "step", "lab", "str", "qsrc", "W", "v1088", "vother", "d ns", "pair % (se)", "thr ns lo..hi", "M1", "rate", "M2",
        "row1088", "rank"))
    for s in steps:
        if "f_visit" not in s:
            print("%-74s  no result%s" % (s["label"][:74], " PROBLEM" if s["problem"] else ""))
            continue
        first1088 = s["s_off"] == 1088 and s["f_off"] != 1088
        s["visit_1088"] = s["s_visit"] if first1088 else s["f_visit"]
        s["visit_other"] = s["f_visit"] if first1088 else s["s_visit"]
        s["row_1088"] = s["s_row"] if first1088 else s["f_row"]
        s["row_other"] = s["f_row"] if first1088 else s["s_row"]
        s["M1"] = s["visit_1088"] / ref[s["lab"]] if s["lab"] in ref else None
        s["M2"] = s["rate"] / solo[s["mode"]] if "rate" in s and s.get("mode") in solo else None
        q = s.get("qsrc")
        if q is None:
            qs = "-"
        elif q < 0:
            places = [a["qsrc_in_page"] for a in s["addr"]]
            qs = "malloc %d..%d" % (min(places), max(places)) if places else "malloc"
        else:
            qs = str(q)
        s["rank"] = None
        if q is not None and q < 0 and len(s["addr"]) == len(s["thr"]) and len(s["thr"]) > 2:
            byc = {a["cpu"]: a["qsrc_in_page"] for a in s["addr"]}
            s["rank"] = spearman([byc[t["cpu"]] for t in s["thr"]], [t["d_ns"] for t in s["thr"]])
        thr = "%+.0f..%+.0f" % (min(t["d_ns"] for t in s["thr"]), max(t["d_ns"] for t in s["thr"])) if s["thr"] else "-"
        print("%-74s %3d %-9s %-14s %-9s %8.1f %8.1f %+8.1f %-15s %-17s %5s %5s %5s %8.1f %6s%s" % (
            s["label"][:74], s["lab"], "%d %s" % (s.get("str", 0), s.get("mode", "") if s.get("str", 0) else ""), qs,
            "%d/%d" % (s["s_off"], s["f_off"]), s["visit_1088"], s["visit_other"], s["d_ns"],
            "%+.2f (%.2f)" % (s["d_pct"], s["se"]), thr, "%.2f" % s["M1"] if s["M1"] else "-",
            "%.2f" % s["rate"] if "rate" in s else "-", "%.2f" % s["M2"] if s["M2"] else "-", s["row_1088"],
            "%+.2f" % s["rank"] if s["rank"] is not None else "-", " PROBLEM" if s["problem"] else ""))
    scan = [s for s in steps if "f_visit" in s and s.get("qsrc", -1) >= 0 and s["s_off"] == 2560 and s["f_off"] == 1088
            and s.get("prefetch", 0) == 0 and s.get("str", 0) > 1]
    if scan:
        print("\nTable 2: place of qsrc set, W 2,560 against 1,088, no prefetch request, under a load (sorted by place and mode)")
        print("%-6s %-7s %9s %9s %9s %-15s %-17s %9s %9s  %s" % ("qsrc", "mode", "v1088", "v2560", "d ns", "pair % (se)",
              "thr ns lo..hi", "row1088", "row2560", "step"))
        for s in sorted(scan, key=lambda s: (s["mode"], s["qsrc"])):
            thr = "%+.0f..%+.0f" % (min(t["d_ns"] for t in s["thr"]), max(t["d_ns"] for t in s["thr"]))
            print("%-6d %-7s %9.1f %9.1f %+9.1f %-15s %-17s %9.1f %9.1f  %s" % (
                s["qsrc"], s["mode"], s["visit_1088"], s["visit_other"], s["d_ns"], "%+.2f (%.2f)" % (s["d_pct"], s["se"]),
                thr, s["row_1088"], s["row_other"], s["label"][:60]))
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        json.dump({"file": path, "reference_visit_ns": ref, "solo_rate_gbs": solo, "steps": steps}, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
