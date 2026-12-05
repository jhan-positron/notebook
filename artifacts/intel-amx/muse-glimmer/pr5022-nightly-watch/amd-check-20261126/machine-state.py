#!/usr/bin/env python3
"""Machine state of a CI machine per nightly session, read from the Talos log service (read-only).

Talos (the nightly test service) keeps the log of each session. During the long-run test (several models under
load for hours) the test writes one monitor message per sample: CPU frequency, CPU power, CPU temperature,
inlet temperature, fan speed, used memory. This script takes the median of each value per night, so that a
lasting change of the machine between two nights shows up.
Limit: the log service returns the last 1000 entries of a session. They cover the long-run test, not the
performance benchmark that the nightly watch reads.

Usage: python3 machine-state.py <machine> <cache folder> [first date YYYY-MM-DD] [last date]
Writes machine-state-<machine>.json next to this file and prints one row per night.
"""
import json
import re
import statistics
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
NIGHTS = HERE.parent / "data" / "nights.json"
TALOS_API = "http://talos:5000"
FIELDS = (("cpu_mhz", r"CPU Frequency: ([\d., MHz]+)"), ("cpu_w", r"CPU Power: ([\d., W]+)"),
          ("cpu_c", r"CPU Temps: ([\d., °C]+)"), ("inlet_c", r"Inlet Temp: ([\d.]+)"),
          ("system_c", r"System Temp: ([\d.]+)"), ("fan_rpm", r"Fan Speed: ([\d.]+)"),
          ("system_w", r"System Power: ([\d.]+)"), ("used_gib", r"Used Memory: ([\d.]+)"))
MODEL_RE = re.compile(r"Model: (\S+)\n(?:.*\n)*?\s+Per-user token generation: ([\d.]+) tok/s")


def nums(text):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]


def main():
    machine, cache = sys.argv[1], Path(sys.argv[2])
    first = sys.argv[3] if len(sys.argv) > 3 else "0000"
    last = sys.argv[4] if len(sys.argv) > 4 else "9999"
    cache.mkdir(parents=True, exist_ok=True)
    nights = [n for n in json.loads(NIGHTS.read_text()).values() if n.get("dut") == machine]
    rows = []
    for n in sorted(nights, key=lambda n: n["started"]):
        date = time.strftime("%Y-%m-%d", time.gmtime(n["started"]))
        if not first <= date <= last:
            continue
        f = cache / ("%s-%s.json" % (machine, n["uuid"]))
        # A log saved while the night ran lacks the long-run samples: read it again once the night has ended.
        if not f.exists() or n.get("running") or f.stat().st_mtime < (n.get("ended") or 0):
            try:
                with urllib.request.urlopen("%s/sessions/%s/logs" % (TALOS_API, n["uuid"]), timeout=180) as r:
                    f.write_bytes(r.read())
            except Exception as e:
                print(date, n["uuid"], "log not read:", e)
                continue
        msgs = [str(e["_source"].get("msg")) for e in json.loads(f.read_text(errors="replace")).get("entries", [])
                if "CPU Frequency" in str(e["_source"].get("msg"))]
        row = {"night": date, "uuid": n["uuid"], "tron": n.get("tron_version"), "samples": len(msgs),
               "running": bool(n.get("running"))}
        for key, pat in FIELDS:
            vals = [nums(m.group(1)) for m in (re.search(pat, s) for s in msgs) if m]
            width = max((len(v) for v in vals), default=0)
            row[key] = [round(statistics.median(v[i] for v in vals if len(v) > i), 2) for i in range(width)]
            if key == "cpu_mhz":
                flat = [x for v in vals for x in v]
                row["cpu_mhz_min_max"] = [min(flat), max(flat)] if flat else []
        # The last monitor message of the night holds the long-run average of each model.
        if msgs:
            newest = max((e["_source"] for e in json.loads(f.read_text(errors="replace"))["entries"]
                          if "CPU Frequency" in str(e["_source"].get("msg"))), key=lambda s: s["entry_idx"])
            row["duration"] = (re.search(r"Duration: ([\d:]+)", newest["msg"]) or [None, None])[1]
            row["longrun_tps_user"] = {m: float(v) for m, v in MODEL_RE.findall(newest["msg"])}
        rows.append(row)
    (HERE / ("machine-state-%s.json" % machine)).write_text(json.dumps(rows, indent=1))
    print("night      tron                  samples duration  CPU MHz (median; min-max)   CPU W          CPU C        inlet C fan RPM  used GiB  long-run TPS per user: Glimmer, llama-3.1-8b")
    for r in rows:
        lr = r.get("longrun_tps_user", {})
        print("%s %-22s %6d %-9s %-27s %-14s %-12s %-7s %-8s %-9s %s, %s" % (
            r["night"], r["tron"], r["samples"], r.get("duration"),
            "%s; %s" % (r["cpu_mhz"], r.get("cpu_mhz_min_max")), r["cpu_w"], r["cpu_c"],
            r["inlet_c"], r["fan_rpm"], r["used_gib"],
            lr.get("ingested-meta-models--Muse-Glimmer-30B-tp4"), lr.get("llama-3.1-8b-instruct-good-tp4")))


main()
