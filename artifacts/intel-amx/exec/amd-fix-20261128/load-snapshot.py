#!/usr/bin/env python3
"""amd-regress-20261127: load of the test machine before one run (requirement 6 and rule 6 of the plan
status/debug-amd-regression.md). It only reads /proc and /sys.

It samples the machine for SECONDS seconds and prints:
  - the busy share of all CPUs and of each NUMA node (the CPU cores and memory of one CPU socket), in percent,
  - every process that used more than 1 % of one CPU in the sample, with its user,
  - the FPGA cards that are open (a card is open when a process uses it), the free huge pages of 1 GB per NUMA node,
    the logged-in users and the load average.
The last line is "LOAD-OK" or "LOAD-REFUSED <reason>". A run is refused when
  - a card of the list is open, or
  - another account is logged in (the machine is used only while nobody else uses it; the variable
    LOAD_ALLOW_USERS=1 switches this rule off for a machine that is shared by agreement), or
  - a process of another account used more than FOREIGN percent of one CPU, or
  - all CPUs together were more than BUSY percent busy.

Usage: python3 -B load-snapshot.py SECONDS FOREIGN BUSY <PCI address of a card> [...]
"""
import os
import pwd
import subprocess
import sys
import time

SECONDS, FOREIGN, BUSY = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
CARDS = sys.argv[4:]
HZ = os.sysconf("SC_CLK_TCK")


def cpu_times():
    out = {}
    with open("/proc/stat") as f:
        for line in f:
            if line.startswith("cpu") and line[3].isdigit():
                p = line.split()
                v = [int(x) for x in p[1:9]]
                out[int(p[0][3:])] = (sum(v), v[3] + v[4])  # total, idle + iowait
    return out


def proc_times():
    out = {}
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        try:
            with open("/proc/%s/stat" % d) as f:
                s = f.read()
            rest = s[s.rindex(")") + 2:].split()
            out[int(d)] = (int(rest[11]) + int(rest[12]), s[s.index("(") + 1:s.rindex(")")], os.stat("/proc/%s" % d).st_uid)
        except (OSError, ValueError):
            continue
    return out


def cpulist(text):
    cpus = []
    for part in text.strip().split(","):
        a, _, b = part.partition("-")
        cpus.extend(range(int(a), int(b or a) + 1))
    return cpus


def user(uid):
    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)


c0, p0, t0 = cpu_times(), proc_times(), time.time()
time.sleep(SECONDS)
c1, p1, dt = cpu_times(), proc_times(), time.time() - t0


def busy(cpus):
    tot = sum(c1[c][0] - c0[c][0] for c in cpus)
    idle = sum(c1[c][1] - c0[c][1] for c in cpus)
    return 100.0 * (tot - idle) / tot if tot else 0.0


nodes = {}
for n in sorted(os.listdir("/sys/devices/system/node")):
    if n.startswith("node") and n[4:].isdigit():
        with open("/sys/devices/system/node/%s/cpulist" % n) as f:
            nodes[n] = cpulist(f.read())
me = os.getuid()
procs = []
for pid, (ticks, name, uid) in p1.items():
    if pid in p0 and pid != os.getpid():
        pct = 100.0 * (ticks - p0[pid][0]) / HZ / dt
        if pct > 1.0:
            procs.append((pct, name, user(uid), pid, uid))
procs.sort(reverse=True)
opened = []
for c in CARDS:
    try:
        with open("/sys/bus/pci/devices/%s/enable" % c) as f:
            if f.read().strip() != "0":
                opened.append(c)
    except OSError:
        opened.append(c + "(unreadable)")
free = []
for n in nodes:
    with open("/sys/devices/system/node/%s/hugepages/hugepages-1048576kB/free_hugepages" % n) as f:
        free.append("%s=%s" % (n, f.read().strip()))
who = sorted(set(subprocess.run(["who"], capture_output=True, text=True).stdout.split("\n")))
users = sorted(set(w.split()[0] for w in who if w.strip()))
others = [u for u in users if u != user(me)]
mem = []
for n in nodes:
    with open("/sys/devices/system/node/%s/meminfo" % n) as f:
        kb = {x.split()[2].rstrip(":"): int(x.split()[3]) for x in f if len(x.split()) >= 4}
    mem.append("%s:free=%.1fGiB,files=%.1fGiB" % (n, kb["MemFree"] / 2 ** 20, kb["FilePages"] / 2 ** 20))
all_busy = busy(list(c1))
foreign = [p for p in procs if p[4] != me]
top_foreign = foreign[0] if foreign else None
print("load: busy_all=%.2f%% %s foreign_max=%s cards_open=[%s] hugepages_free=[%s] memory=[%s] users=[%s] loadavg=%s sample=%.1fs" % (
    all_busy, " ".join("busy_%s=%.2f%%" % (n, busy(c)) for n, c in nodes.items()),
    "%.1f%%(%s/%s)" % top_foreign[:3] if top_foreign else "0.0%", " ".join(opened), " ".join(free), " ".join(mem),
    " ".join(users), open("/proc/loadavg").read().split()[0], dt))
for pct, name, usr, pid, _ in procs[:15]:
    print("  process above 1 %%: %5.1f %% %s (user %s, pid %d)" % (pct, name, usr, pid))
why = []
if opened:
    why.append("cards open: " + " ".join(opened))
if others and os.environ.get("LOAD_ALLOW_USERS") != "1":
    why.append("another account is logged in: " + " ".join(others))
if top_foreign and top_foreign[0] > FOREIGN:
    why.append("process %s of user %s uses %.1f %% of one CPU (limit %.0f %%)" % (top_foreign[1], top_foreign[2], top_foreign[0], FOREIGN))
if all_busy > BUSY:
    why.append("all CPUs are %.2f %% busy (limit %.2f %%)" % (all_busy, BUSY))
print("LOAD-REFUSED " + "; ".join(why) if why else "LOAD-OK")
sys.exit(3 if why else 0)
