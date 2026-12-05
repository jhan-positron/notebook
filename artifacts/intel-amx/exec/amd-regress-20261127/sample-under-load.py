#!/usr/bin/env python3
"""amd-regress-20261127: one sample of the engines of a running cell, for the machine profile (section 4.3 of
status/debug-amd-regression.md): the real core frequencies under load, the memory of each engine per NUMA node,
and its CPU use. It only reads /proc and /sys.

Words: engine = one runtron process with its own FPGA cards (runtron = the command-line tool of tron, the inference
program under test). NUMA node = the CPU cores and the memory of one CPU socket. Huge page = a memory page of 1 GB.
Prefill = the processing of the prompt, before the first generated token. Decode = the generation after it.

The script waits until every engine log shows the end of the prefill of all its users. Then it waits WAIT seconds
and samples once. The sample disturbs the engines a little (it reads the memory map of each engine), so a run with
a sample is a pilot run and is not counted.

Usage: python3 -B sample-under-load.py OUTPUT USERS WAIT <engine log> [<engine log> ...]
"""
import os
import re
import statistics
import subprocess
import sys
import time

OUT, USERS, WAIT, LOGS = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4:]
HZ = os.sysconf("SC_CLK_TCK")


def prefill_done(path):
    try:
        with open(path, errors="replace") as f:
            return f.read().count("Parsing the prompt took") >= USERS
    except OSError:
        return False


def cpulist(text):
    cpus = []
    for part in text.strip().split(","):
        if part:
            a, _, b = part.partition("-")
            cpus.extend(range(int(a), int(b or a) + 1))
    return cpus


def mhz():
    out, cpu = {}, None
    with open("/proc/cpuinfo") as f:
        for line in f:
            if line.startswith("processor"):
                cpu = int(line.split(":")[1])
            elif line.startswith("cpu MHz"):
                out[cpu] = float(line.split(":")[1])
    return out


THREADS = {}  # thread id -> (name, CPU that it ran on last)


def thread_ticks(pid):
    out = {}
    for t in os.listdir("/proc/%d/task" % pid):
        try:
            with open("/proc/%d/task/%s/stat" % (pid, t)) as f:
                s = f.read()
            rest = s[s.rindex(")") + 2:].split()
            out[int(t)] = int(rest[11]) + int(rest[12])
            THREADS[int(t)] = (s[s.index("(") + 1:s.rindex(")")], int(rest[36]))
        except (OSError, ValueError):
            continue
    return out


def numa_maps(pid):
    huge, small = {}, {}
    with open("/proc/%d/numa_maps" % pid) as f:
        for line in f:
            target = huge if " huge " in line or "kernelpagesize_kB=1048576" in line else small
            for node, n in re.findall(r"\bN(\d+)=(\d+)", line):
                target[int(node)] = target.get(int(node), 0) + int(n)
    return huge, {k: v * 4096 / 2 ** 30 for k, v in small.items()}


deadline = time.time() + 1200
while time.time() < deadline and not all(prefill_done(p) for p in LOGS):
    time.sleep(0.5)
ready = all(prefill_done(p) for p in LOGS)
time.sleep(WAIT)
pids = [int(p) for p in subprocess.run(["pgrep", "-u", str(os.getuid()), "-f", "/gen/runtron stream-generate-text"],
                                       capture_output=True, text=True).stdout.split()]
pids = [p for p in pids if os.path.basename(os.readlink("/proc/%d/exe" % p)) == "runtron"]
t0 = {p: thread_ticks(p) for p in pids}
time.sleep(2.0)
t1 = {p: thread_ticks(p) for p in pids}
freq = mhz()
lines = ["sample at %s, %.0f s after the prefill of all users ended (%s); %d engine processes" % (
    time.strftime("%FT%TZ", time.gmtime()), WAIT, "seen in every log" if ready else "NOT seen in every log", len(pids))]
allf = sorted(freq.values())
lines.append("core frequency, all %d CPUs: min %.0f MHz, median %.0f MHz, max %.0f MHz" % (
    len(allf), allf[0], statistics.median(allf), allf[-1]))
for p in pids:
    try:
        with open("/proc/%d/environ" % p, "rb") as f:
            env = dict(x.split("=", 1) for x in f.read().decode(errors="replace").split("\0") if "=" in x)
        with open("/proc/%d/status" % p) as f:
            status = f.read()
        allowed = cpulist(re.search(r"Cpus_allowed_list:\s*(\S+)", status).group(1))
        busy = {t: 100.0 * (t1[p][t] - t0[p].get(t, t1[p][t])) / HZ / 2.0 for t in t1[p]}
        hot = [b for b in busy.values() if b > 50.0]
        huge, small = numa_maps(p)
        f = sorted(freq[c] for c in allowed)
        lines.append("engine %s pid %d: %d threads, %d threads above 50 %% of one CPU, CPU use %.0f %% of one CPU in total" % (
            env.get("SYSTEM_CONFIG", "?"), p, len(t1[p]), len(hot), sum(busy.values())))
        lines.append("  core frequency of its %d allowed CPUs: min %.0f MHz, median %.0f MHz, max %.0f MHz" % (
            len(f), f[0], statistics.median(f), f[-1]))
        lines.append("  huge pages of 1 GB per NUMA node: %s; other memory per NUMA node: %s" % (
            " ".join("node%d=%d" % kv for kv in sorted(huge.items())) or "none",
            " ".join("node%d=%.1f GiB" % kv for kv in sorted(small.items())) or "none"))
    except (OSError, AttributeError) as err:
        lines.append("engine pid %d: not readable (%s)" % (p, err))
# Where the busy threads of all engines run: one line per CPU with a thread above 20 % of one CPU. A physical core
# has two CPU numbers (SMT). The line marks a CPU whose partner CPU of the same core is busy too, and a CPU with
# more than one busy thread.
sib = {}
for c in freq:
    try:
        with open("/sys/devices/system/cpu/cpu%d/topology/thread_siblings_list" % c) as f:
            sib[c] = [x for x in cpulist(f.read()) if x != c]
    except OSError:
        sib[c] = []
on_cpu = {}
for p in pids:
    with open("/proc/%d/environ" % p, "rb") as f:
        inst = dict(x.split("=", 1) for x in f.read().decode(errors="replace").split("\0") if "=" in x).get("SYSTEM_CONFIG", "?")
    for t in t1[p]:
        b = 100.0 * (t1[p][t] - t0[p].get(t, t1[p][t])) / HZ / 2.0
        if b > 20.0 and t in THREADS:
            on_cpu.setdefault(THREADS[t][1], []).append((inst.replace("--instance ", ""), THREADS[t][0], b))
lines.append("busy threads (above 20 %% of one CPU) by CPU: %d CPUs" % len(on_cpu))
shared = [c for c in on_cpu if len(on_cpu[c]) > 1]
both = [c for c in on_cpu if any(x in on_cpu for x in sib.get(c, []))]
lines.append("CPUs with more than one busy thread: %s" % (sorted(shared) or "none"))
lines.append("CPUs whose partner CPU of the same core is busy too: %s" % (sorted(both) or "none"))
# Per engine and kind of thread (the thread name without its CPU prefix): the count of busy threads, their mean
# use, and the frequency of the CPUs that they run on.
kinds = {}
for c in on_cpu:
    for inst, name, b in on_cpu[c]:
        kind = re.sub(r"^\s*\d+/[0-9a-f?]+-", "", name)
        kind = re.sub(r"-[0-9a-f]{2}$", "", kind)
        kinds.setdefault((inst, kind), []).append((c, b))
for (inst, kind), v in sorted(kinds.items()):
    f = sorted(freq[c] for c, _ in v)
    lines.append("  engine %s, threads of kind %-10s: %3d busy, mean use %3.0f %%, frequency of their CPUs min %.0f MHz, "
                 "median %.0f MHz, max %.0f MHz" % (inst, kind, len(v), statistics.fmean(b for _, b in v), f[0],
                                                    statistics.median(f), f[-1]))
for c in sorted(shared):
    lines.append("  CPU %d (partner %s): %s" % (c, sib.get(c), "; ".join("engine %s %s %.0f %%" % x for x in on_cpu[c])))
with open(OUT, "w") as f:
    f.write("\n".join(lines) + "\n")
