#!/usr/bin/env python3
"""m5_table.py - step table of the matched-load test on delphi-3b35 (run file of hello/kvmini4-3b35-5.sh).

usage: m5_table.py RUN-FILE [--json OUT]

Words: lab thread = a thread of the lab program kvmini4 (it imitates the attention kernel of tron, the inference
program under test). Visit = the work of one lab thread on one block of 64 K rows. W = the 4,096-byte array that the
softmax step writes; "W at 1,088" = the array starts 1,088 bytes after a 4,096-byte boundary. Stream thread = a
thread of the program membw that reads a 48 MiB buffer in a loop (a memory read load). Load factor = lab visit time
with W at 1,088 under the stream load, divided by the same time without load (same build, same lab CPUs).

Rules of the test (fixed in README.md, row of 2026-12-04 03:13 UTC, before the run):
  matched load     = load factor of 1.5 or more
  effect on Intel  = a pair difference of +3 % or more with a standard error below a third of it
  no effect        = the pair difference is inside +-1 %
  between          = no verdict
  if no step reaches the load factor 1.5, the test did not reach the matched load and says nothing new.
The reference of a loaded step is the mean of all steps without load that have the same number of query rows and
the same number of lab threads.
"""
import json
import re
import statistics as st
import sys

FAST_CPUS = (108, 109, 126, 127)  # these four worker CPUs run at about 4.0 GHz when all 48 are busy (the others: 2.7)


def parse(path):
    steps, cur, head = [], None, []
    for line in open(path):
        line = line.rstrip("\n")
        if line.startswith("== "):
            cur = {"label": line[3:], "T": [], "problem": [], "w": {}, "gib": None}
            steps.append(cur)
            continue
        if cur is None:
            head.append(line)
            continue
        m = re.match(r"kvmini4: (?:\d+ query rows, )?(\d+) threads, (.*?), S and Q at offset (\d+), prefetch request (\d+) rows ahead, check sum (\S+)", line)
        if m:
            cur["threads"], cur["gib"], cur["check_sum"] = int(m.group(1)), m.group(2) == "1 GiB pages", m.group(5)
            cur["pages"] = m.group(2)
            continue
        m = re.match(r"W at offset\s+(\d+) \((slow|fast)\?\)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", line)
        if m:
            cur["w"][m.group(2)] = {"offset": int(m.group(1)), "row": float(m.group(3)), "soft": float(m.group(4)), "visit": float(m.group(5))}
            continue
        m = re.match(r"difference of the visit time: ([+-][\d.]+) ns = ([+-][\d.]+) % \(standard error ([\d.]+) %, (\d+) rounds\)", line)
        if m:
            cur["diff_ns"], cur["diff_pct"], cur["se_pct"], cur["rounds"] = float(m.group(1)), float(m.group(2)), float(m.group(3)), int(m.group(4))
            continue
        m = re.match(r"T\s+(\d+) cpu\s+(\d+) slice\s+(\d+) :\s+([\d.]+)\s+([\d.]+) :\s+([\d.]+)\s+([\d.]+) :\s+([+-][\d.]+) ns\s+([+-][\d.]+) %", line)
        if m:
            g = [float(x) for x in m.groups()]
            cur["T"].append({"cpu": int(g[1]), "row_slow": g[3], "soft_slow": g[4], "row_fast": g[5], "soft_fast": g[6], "d_ns": g[7], "d_pct": g[8]})
            continue
        m = re.match(r"stream load on (\S+): total ([\d.]+) GB/s for (\d+) threads", line)
        if m:
            cur["stream_cpus"], cur["stream_total"], cur["stream_n"] = m.group(1), float(m.group(2)), int(m.group(3))
            continue
        m = re.match(r"stream load per thread ([\d.]+) GB/s, (\d+) threads, buffers on node(.*)", line)
        if m:
            cur["stream_per_thread"], cur["stream_nodes"] = float(m.group(1)), m.group(3).strip()
            continue
        m = re.match(r"step times \(UTC, s\): stream start (\S+), lab start (\S+), lab end (\S+), stream end (\S+)", line)
        if m:
            cur["times"] = [None if x.rstrip(",") == "-" else float(x.rstrip(",")) for x in m.groups()]
            continue
        m = re.match(r"total ([\d.]+) GB/s for (\d+) threads, ([\d.]+) GB/s per thread", line)
        if m:
            cur["alone_total"], cur["alone_n"], cur["alone_per_thread"] = float(m.group(1)), int(m.group(2)), float(m.group(3))
            continue
        if line.startswith("PROBLEM") or "no 1 GiB pages" in line:
            cur["problem"].append(line)
            continue
        if line.startswith(("free pages", "load average", "end ")):
            head.append(line)
    for s in steps:
        lab = re.search(r"(\d+) lab threads", s["label"])
        rows = re.search(r"(\d+) query rows", s["label"])
        stream = re.search(r"(\d+) stream threads", s["label"])
        s["lab_n"] = int(lab.group(1)) if lab else None
        s["rows"] = int(rows.group(1)) if rows else 16
        s["stream_label_n"] = int(stream.group(1)) if stream else 0
        s["kind"] = "membw alone" if s["label"].startswith("membw") else ("no load" if "no stream load" in s["label"] else "load")
    return head, steps


def verdict(d, se):
    if d >= 3.0 and se < d / 3.0:
        return "effect"
    if -1.0 <= d <= 1.0:
        return "no effect"
    return "no verdict"


def main():
    path = sys.argv[1]
    out_json = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    head, steps = parse(path)
    for h in head:
        if h.strip():
            print("# " + h[:250])
    ref, ref_part = {}, {}
    for s in steps:
        if s["kind"] == "no load" and "fast" in s["w"]:
            ref.setdefault((s["rows"], s["lab_n"]), []).append(s["w"]["fast"]["visit"])
            ref_part.setdefault((s["rows"], s["lab_n"]), []).append((s["w"]["fast"]["row"], s["w"]["fast"]["soft"]))
    print()
    print("Step table. Times in ns per visit, W at the second (reference) offset of the pair. rows = query rows of the build.")
    print("factor = visit under the stream load / visit without load. f.row and f.soft = the same for the two parts of the visit.")
    print("%2s %4s %3s %6s %-13s %9s %9s %9s %6s %5s %6s %-17s %-10s %7s %-6s %s" % (
        "no", "rows", "lab", "stream", "W pair", "row loop", "softmax+V", "visit", "factor", "f.row", "f.soft", "difference % (se)", "verdict", "GB/s/th", "pages", "label"))
    reached, verdicts = [], []
    for i, s in enumerate(steps, 1):
        if s["kind"] == "membw alone":
            print("%2d %4s %3s %6s %-13s %9s %9s %9s %6s %5s %6s %-17s %-10s %7s %-6s %s" % (
                i, "-", "-", s.get("alone_n", "?"), "-", "-", "-", "-", "-", "-", "-", "-", "-",
                "%.2f" % s["alone_per_thread"] if "alone_per_thread" in s else "?", "-",
                s["label"] + (": total %.1f GB/s" % s["alone_total"] if "alone_total" in s else "")))
            continue
        if "fast" not in s["w"] or "diff_pct" not in s:
            print("%2d  NO RESULT LINES: %s %s" % (i, s["label"], "; ".join(s["problem"])))
            continue
        f, sl = s["w"]["fast"], s["w"]["slow"]
        r = ref.get((s["rows"], s["lab_n"]))
        if s["kind"] == "load":
            s["factor"] = f["visit"] / st.mean(r) if r else None
            s["matched"] = s["factor"] is not None and s["factor"] >= 1.5
            control = sl["offset"] == f["offset"]
            s["verdict"] = "control" if control else verdict(s["diff_pct"], s["se_pct"])
            if s["matched"]:
                reached.append(i)
                if not control:
                    verdicts.append((i, s["verdict"]))
        else:
            s["factor"], s["matched"], s["verdict"] = None, None, "reference"
        fac = "%.2f" % s["factor"] if s["factor"] else ("no ref" if s["kind"] == "load" else "-")
        rp = ref_part.get((s["rows"], s["lab_n"]))
        if s["kind"] == "load" and rp:
            s["factor_row"], s["factor_soft"] = f["row"] / st.mean(x[0] for x in rp), f["soft"] / st.mean(x[1] for x in rp)
        print("%2d %4d %3s %6s %-13s %9.1f %9.1f %9.1f %6s %5s %6s %-17s %-10s %7s %-6s %s" % (
            i, s["rows"], s["lab_n"], s.get("stream_n", 0), "%d vs %d" % (sl["offset"], f["offset"]), f["row"], f["soft"], f["visit"], fac,
            "%.2f" % s["factor_row"] if "factor_row" in s else "-", "%.2f" % s["factor_soft"] if "factor_soft" in s else "-",
            "%+.2f (%.2f)" % (s["diff_pct"], s["se_pct"]), s["verdict"],
            "%.2f" % s["stream_per_thread"] if "stream_per_thread" in s else "-",
            "1 GiB" if s["gib"] else "NOT 1G", s["label"] + ("   PROBLEM: " + "; ".join(s["problem"]) if s["problem"] else "")))
    print()
    print("References (visit without load, ns):")
    for (rows, lab), v in sorted(ref.items(), key=lambda x: (-x[0][0], -(x[0][1] or 0))):
        print("  %2d query rows, %2s lab threads: %s%s" % (rows, lab, ", ".join("%.1f" % x for x in v), " (mean %.1f)" % st.mean(v) if len(v) > 1 else ""))
    print()
    print("Stream load and step times (lead = the read phase of the stream threads began at least this long before the lab")
    print("run began: lab start - (stream end - 8 s). tail = the stream process ended this long after the lab run ended):")
    for i, s in enumerate(steps, 1):
        if s["kind"] != "load":
            continue
        t = s.get("times")
        tm = "no step times"
        if t and None not in t:
            tm = "lab run %.2f s, lead %+.2f s, tail %.2f s, stream process %.2f s in all" % (t[2] - t[1], t[1] - (t[3] - 8.0), t[3] - t[2], t[3] - t[0])
        print("  %2d: %s threads on %s, total %s GB/s, %s GB/s per thread, buffers on node %s; %s" % (
            i, s.get("stream_n", "?"), s.get("stream_cpus", "?"), s.get("stream_total", "?"), s.get("stream_per_thread", "?"), s.get("stream_nodes", "?"), tm))
    print()
    print("Per-thread read-out of the steps with T lines (visit with W at the reference offset, and the pair difference):")
    for i, s in enumerate(steps, 1):
        if not s["T"]:
            continue
        groups = {"CPUs %s" % ",".join(str(c) for c in FAST_CPUS if any(t["cpu"] == c for t in s["T"])): [t for t in s["T"] if t["cpu"] in FAST_CPUS],
                  "the other CPUs": [t for t in s["T"] if t["cpu"] not in FAST_CPUS]}
        parts = []
        for name, v in groups.items():
            if not v:
                continue
            vis = [t["row_fast"] + t["soft_fast"] for t in v]
            parts.append("%s (%d threads): visit %.0f ns (%.0f to %.0f), difference %+.2f %% (%+.2f to %+.2f)" % (
                name, len(v), st.mean(vis), min(vis), max(vis), 100 * st.mean(t["d_ns"] for t in v) / st.mean(vis),
                min(t["d_pct"] for t in v), max(t["d_pct"] for t in v)))
        print("  %2d: %s" % (i, "; ".join(parts)))
    print()
    loaded = [(i, s) for i, s in enumerate(steps, 1) if s["kind"] == "load" and s.get("factor")]
    if loaded:
        big = max(loaded, key=lambda x: x[1]["factor"])
        print("Largest load factor: %.2f (step %d). Steps that reached the matched load (factor 1.5 or more): %s" % (
            big[1]["factor"], big[0], ", ".join(str(i) for i in reached) or "none"))
    if not reached:
        print("VERDICT by the rules: the test did not reach the matched load. It says nothing new.")
    else:
        kinds = sorted(set(v for _, v in verdicts))
        print("VERDICT by the rules, steps at the matched load: " + "; ".join("step %d: %s" % x for x in verdicts) +
              (". All: %s." % kinds[0] if len(kinds) == 1 else ". Mixed."))
    below = [(i, s["verdict"], s["diff_pct"]) for i, s in loaded if not s["matched"] and s["verdict"] != "control"]
    if below:
        print("Steps below the matched load (they carry no verdict by the rules; the pair difference is listed for the record): " +
              "; ".join("step %d %+.2f %%" % (i, d) for i, _, d in below))
    nopages = [i for i, s in enumerate(steps, 1) if s["gib"] is False]
    probs = [i for i, s in enumerate(steps, 1) if s["problem"]]
    print("Steps without 1 GiB pages: %s. Steps with a PROBLEM line: %s." % (", ".join(map(str, nopages)) or "none", ", ".join(map(str, probs)) or "none"))
    sums = sorted(set((s["rows"], s["lab_n"], s.get("check_sum")) for s in steps if s.get("check_sum")))
    print("Check sums (query rows, lab threads, value): " + "; ".join("%d, %s, %s" % x for x in sums))
    if out_json:
        with open(out_json, "w") as fh:
            json.dump({"file": path, "steps": steps, "references": {"%d rows, %s lab threads" % k: v for k, v in ref.items()}}, fh, indent=1)


main()
