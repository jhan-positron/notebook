#!/usr/bin/env python3
"""amd-regress-20261127: sample the frequency of every CPU while an engine serves a load.

Words: CPU = one hardware thread. The kernel reports for every CPU the mean frequency of its last tick period (file
scaling_cur_freq, from the APERF and MPERF counters). A core that waits in an idle state reports a low value.

Usage: freq-sample.py DELAY_SECONDS SECONDS INTERVAL_SECONDS OUT_JSON
After DELAY the script reads all CPUs every INTERVAL for SECONDS and writes, per CPU, the list of readings in MHz.
It reads small files only and changes nothing.
"""
import glob
import json
import re
import sys
import time

delay, seconds, interval, out = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
files = sorted(glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq"), key=lambda f: int(re.search(r"cpu(\d+)/", f).group(1)))
cpus = [int(re.search(r"cpu(\d+)/", f).group(1)) for f in files]
time.sleep(delay)
t_end = time.time() + seconds
samples, times = {c: [] for c in cpus}, []
while time.time() < t_end:
    t0 = time.time()
    times.append(round(t0, 3))
    for c, f in zip(cpus, files):
        try:
            with open(f) as fh:
                samples[c].append(round(int(fh.read()) / 1000.0, 1))
        except (OSError, ValueError):
            samples[c].append(None)
    time.sleep(max(0.0, interval - (time.time() - t0)))
json.dump({"times": times, "mhz": samples}, open(out, "w"))
print("frequency samples: %d rounds over %d CPUs" % (len(times), len(cpus)))
