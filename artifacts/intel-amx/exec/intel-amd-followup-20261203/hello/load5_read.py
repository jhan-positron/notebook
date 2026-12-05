#!/usr/bin/env python3
"""load3_read.py FILE [--json OUT]: table of a run file of the lab copy kvmini4.load3 (and kvmini4.load2 steps).

One row per step ("== label"). Columns:
  lab      number of lab threads
  str      number of stream threads and their mode (read, fill, nt, copy)
  W        the two offsets of W of the pair
  visit    lab visit in ns with W at the second offset of the pair (the "fast" side)
  pair     visit with W at the first offset minus the visit with W at the second, in % (standard error in %)
  thr      lowest and highest pair value of a single lab thread, in %
  M1       visit, divided by the visit of the step WITHOUT stream threads that has the same number of lab threads
           (the first such step of the file)
  rate     mean rate of a stream thread in GB/s (1e9 bytes handled per second), lowest and highest thread
  M2       rate, divided by the rate of the step with ONE stream thread in the same mode
  path     total rate times the line transfers per handled line (read 1, fill 2, nt 1, copy 3): GB/s on the
           memory path if no line stays in a cache (an upper mark, not a measurement of the memory path)

load5_read.py differs from load3_read.py in three points (2026-12-04):
  - the stream rate line of kvmini4.load5 may say "line transfers per handled line not known in this mode"
  - M1 uses the side of the step that has W at 1,088 (load3_read.py always took the second side, which is wrong
    for a swapped pair: there the second side has W at 2,560)
  - the table prints the row loop time of both sides
"""
import json
import re
import sys


def parse(path):
    steps, cur = [], None
    for line in open(path, errors="replace"):
        line = line.rstrip("\n")
        if line.startswith("== "):
            cur = {"label": line[3:], "thr": [], "problem": False}
            steps.append(cur)
            continue
        if cur is None:
            continue
        m = re.match(r"kvmini4: (\d+) threads, (.*?), S and Q", line)
        if m:
            cur["lab"] = int(m.group(1)); cur["pages"] = m.group(2)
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
            x = re.match(r"(\d) line transfers per handled line, so ([\d.]+) GB/s", m.group(6))
            if x:
                cur["xfer"] = int(x.group(1)); cur["path"] = float(x.group(2))
        m = re.match(r"T\s+(\d+) cpu\s+(\d+) slice\s+\d+ :\s+([\d.]+)\s+([\d.]+) :\s+([\d.]+)\s+([\d.]+) :\s+([-+\d.]+) ns\s+([-+\d.]+) %", line)
        if m:
            cur["thr"].append((int(m.group(2)), float(m.group(8))))
        if line.startswith("PROBLEM") or "no 1 GiB pages" in line:
            cur["problem"] = True
    return steps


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
    print("%-78s %3s %-9s %-9s %9s %-16s %-17s %5s %-18s %5s %7s %9s %9s" % (
        "step", "lab", "str", "W", "visit ns", "pair % (se)", "thr % lo..hi", "M1", "rate GB/s lo..hi", "M2", "path",
        "row 1st", "row 2nd"))
    for s in steps:
        if "f_visit" not in s:
            print("%-78s  no result%s" % (s["label"][:78], " PROBLEM" if s["problem"] else ""))
            continue
        s["visit_1088"] = s["s_visit"] if s["s_off"] == 1088 and s["f_off"] != 1088 else s["f_visit"]
        s["M1"] = s["visit_1088"] / ref[s["lab"]] if s["lab"] in ref else None
        s["M2"] = s["rate"] / solo[s["mode"]] if "rate" in s and s.get("mode") in solo else None
        thr = "%+.2f..%+.2f" % (min(v for _, v in s["thr"]), max(v for _, v in s["thr"])) if s["thr"] else "-"
        rate = "%.2f %.2f..%.2f" % (s["rate"], s["rate_lo"], s["rate_hi"]) if "rate" in s else "-"
        print("%-78s %3d %-9s %-9s %9.1f %-16s %-17s %5s %-18s %5s %7s %9.1f %9.1f%s" % (
            s["label"][:78], s["lab"], "%d %s" % (s.get("str", 0), s.get("mode", "") if s.get("str", 0) else ""),
            "%d/%d" % (s["s_off"], s["f_off"]), s["visit_1088"], "%+.2f (%.2f)" % (s["d_pct"], s["se"]), thr,
            "%.2f" % s["M1"] if s["M1"] else "-", rate, "%.2f" % s["M2"] if s["M2"] else "-",
            "%.0f" % s["path"] if "path" in s else "-", s["s_row"], s["f_row"], " PROBLEM" if s["problem"] else ""))
    if "--json" in sys.argv:
        out = sys.argv[sys.argv.index("--json") + 1]
        json.dump({"file": path, "reference_visit_ns": ref, "solo_rate_gbs": solo, "steps": steps}, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
