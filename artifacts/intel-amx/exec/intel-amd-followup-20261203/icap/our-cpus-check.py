#!/usr/bin/env python3
"""our-cpus-check.py - read-only look on delphi-3b35 (the Intel test machine) before a block that uses our 48
cores 96-143 with both hardware threads (the matched-load test hello/kvmini4-3b35-5.sh).

It runs ON delphi-3b35:  taskset -c 72-74 python3 -B <this file> [SAMPLE-SECONDS]
It reads /proc and /sys only. It prints:
  1. the second hardware thread of every core 96-143, with its socket and its memory node
  2. how busy each of these 96 CPUs was over the sample (default 5 s), from /proc/stat
  3. the threads that used CPU time during the sample on one of these CPUs, by account (kernel threads apart)
  4. for every process of another account that used 0.1 CPU or more in the sample: on which CPUs its busy
     threads ran, which CPUs its heavy threads may use, and how many of its threads may use one of our CPUs
     (with their names, the CPUs they ran last on, and their CPU time in the sample and since their start)
  5. free memory and free 1 GiB pages of our memory node, kernel.perf_event_paranoid
  6. one verdict line: START OK, or DO NOT START with the reason
Rule of the verdict (the reading of the worker of the rule "do not start if anything of another account runs on
these CPUs"): DO NOT START when a second hardware thread is not on socket 1, when a CPU of the set was more than
2 % busy, when threads of other accounts (kernel threads not counted) used more than 0.05 CPU on the set, when
a heavy thread of another account may use a CPU of the set, or when our memory node has less than 8 GiB free.
Words: account = a Linux user. Busy thread = a thread that used at least 1 clock tick in the sample. Heavy
thread = a thread that used 0.1 CPU or more in the sample.
"""
import os
import pwd
import sys
import time

SAMPLE = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
CORES = list(range(96, 144))  # replaced below by the variable OUR_CORES when it is set (desk test of this script)
HZ = os.sysconf("SC_CLK_TCK")
ME = pwd.getpwuid(os.getuid()).pw_name


def rd(path):
    with open(path) as f:
        return f.read()


def cpulist(text):
    out = set()
    for part in text.strip().split(","):
        if not part:
            continue
        a, _, b = part.partition("-")
        out.update(range(int(a), int(b or a) + 1))
    return out


def ranges(cpus):
    cpus = sorted(cpus)
    out, i = [], 0
    while i < len(cpus):
        j = i
        while j + 1 < len(cpus) and cpus[j + 1] == cpus[j] + 1:
            j += 1
        out.append(str(cpus[i]) if i == j else "%d-%d" % (cpus[i], cpus[j]))
        i = j + 1
    return ",".join(out) or "none"


def cpu_times():
    out = {}
    for line in rd("/proc/stat").splitlines():
        f = line.split()
        if f[0].startswith("cpu") and f[0][3:].isdigit():
            v = [int(x) for x in f[1:9]]
            out[int(f[0][3:])] = (sum(v), v[3] + v[4])  # total, idle + iowait
    return out


def threads():
    out = {}
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            uid = os.stat("/proc/" + pid).st_uid
            for tid in os.listdir("/proc/%s/task" % pid):
                s = rd("/proc/%s/task/%s/stat" % (pid, tid))
                comm = s[s.index("(") + 1:s.rindex(")")]
                f = s[s.rindex(")") + 2:].split()
                # f[0] state, f[6] flags, f[11] utime, f[12] stime, f[36] processor
                out[(int(pid), int(tid))] = (uid, comm, int(f[11]) + int(f[12]), int(f[36]), int(f[6]) & 0x00200000)
        except (OSError, ValueError, IndexError):
            continue
    return out


def user(uid):
    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)


def allowed(pid, tid):
    try:
        for line in rd("/proc/%d/task/%d/status" % (pid, tid)).splitlines():
            if line.startswith("Cpus_allowed_list:"):
                return cpulist(line.split(":")[1])
    except OSError:
        pass
    return None


if os.environ.get("OUR_CORES"):
    CORES = sorted(cpulist(os.environ["OUR_CORES"]))
print("our-cpus-check on %s at %s, sample %.0f s, this process on the CPUs %s" % (
    os.uname().nodename, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), SAMPLE, ranges(os.sched_getaffinity(0))))
reasons = []

# 1. second hardware threads
sib, bad = {}, []
for c in CORES:
    others = cpulist(rd("/sys/devices/system/cpu/cpu%d/topology/thread_siblings_list" % c)) - {c}
    s = sorted(others)[0] if len(others) == 1 else None
    sib[c] = s
    if s is None:
        bad.append("core %d has the sibling list %s" % (c, sorted(others)))
        continue
    pk = int(rd("/sys/devices/system/cpu/cpu%d/topology/physical_package_id" % s))
    pk0 = int(rd("/sys/devices/system/cpu/cpu%d/topology/physical_package_id" % c))
    node = [d[4:] for d in os.listdir("/sys/devices/system/cpu/cpu%d" % s) if d.startswith("node") and d[4:].isdigit()]
    if pk != 1 or pk0 != 1 or node != ["1"]:
        bad.append("CPU %d (sibling of %d): socket %d, memory node %s" % (s, c, pk, node))
SET = set(CORES) | {s for s in sib.values() if s is not None}
print("1. second hardware threads of the cores " + ranges(CORES) + ": %s; rule 'core + 144': %s; all on socket 1 and memory node 1: %s" % (
    ranges(s for s in sib.values() if s is not None),
    "yes" if all(sib[c] == c + 144 for c in CORES) else "no", "yes" if not bad else "NO"))
for b in bad:
    print("   " + b)
if bad:
    reasons.append("a second hardware thread is not on socket 1")

# 2. and 3. sample
c0, t0 = cpu_times(), threads()
time.sleep(SAMPLE)
c1, t1 = cpu_times(), threads()
busy = {}
for c in SET:
    dt, di = c1[c][0] - c0[c][0], c1[c][1] - c0[c][1]
    busy[c] = 100.0 * (dt - di) / dt if dt else 0.0
hot = sorted(c for c in SET if busy[c] > 2.0)
print("2. busy share of the %d CPUs of the set (%s): mean %.2f %%, largest %.2f %% (CPU %d); CPUs above 2 %%: %s" % (
    len(SET), ranges(SET), sum(busy.values()) / len(busy), max(busy.values()), max(busy, key=busy.get),
    " ".join("%d:%.1f%%" % (c, busy[c]) for c in hot) or "none"))
if hot:
    reasons.append("%d CPUs of the set were more than 2 %% busy" % len(hot))

on_set = {}   # (account, kind) -> [ticks, {comm: ticks}]
per_proc = {}  # pid -> [uid, comm of the main thread, ticks, busy tids]
for key, (uid, comm, ticks, cpu, kth) in t1.items():
    d = ticks - t0.get(key, (0, "", ticks, 0, 0))[2]
    if d <= 0:
        continue
    p = per_proc.setdefault(key[0], [uid, t1.get((key[0], key[0]), (0, comm))[1], 0, []])
    p[2] += d
    p[3].append((key[1], cpu, d))
    if cpu in SET:
        g = on_set.setdefault((user(uid), "kernel thread" if kth else "program"), [0, {}])
        g[0] += d
        g[1][comm] = g[1].get(comm, 0) + d
print("3. threads that used CPU time in the sample and ran last on a CPU of the set, in CPUs (1.00 = one CPU fully busy):")
other_cpu = 0.0
for (acc, kind), (ticks, comms) in sorted(on_set.items(), key=lambda x: -x[1][0]):
    top = sorted(comms.items(), key=lambda x: -x[1])[:6]
    print("   %-10s %-13s %.3f CPUs: %s" % (acc, kind, ticks / HZ / SAMPLE, ", ".join("%s %.3f" % (c, v / HZ / SAMPLE) for c, v in top)))
    if acc != ME and kind == "program":
        other_cpu += ticks / HZ / SAMPLE
if not on_set:
    print("   none")
print("   programs of other accounts on the set: %.3f CPUs in all" % other_cpu)
if other_cpu > 0.05:
    reasons.append("programs of other accounts used %.3f CPUs on the set" % other_cpu)

# 4. busy processes of other accounts
print("4. processes of other accounts that used 0.1 CPU or more in the sample:")
found = False
for pid, (uid, comm, ticks, tids) in sorted(per_proc.items(), key=lambda x: -x[1][2]):
    acc = user(uid)
    if acc == ME or ticks / HZ / SAMPLE < 0.1 or t1.get((pid, pid), (0, "", 0, 0, 0))[4]:
        continue  # our own processes, small users of CPU time, kernel threads
    found = True
    ran = {cpu for _, cpu, _ in tids}
    heavy = [(tid, cpu, d) for tid, cpu, d in tids if d / HZ / SAMPLE >= 0.1]
    may_heavy = set()
    for tid, _, _ in heavy:
        a = allowed(pid, tid)
        if a:
            may_heavy |= a
    used = {tid: d for tid, _, d in tids}
    n_all = n_set = 0
    set_ticks = 0
    lists, names, last, life = {}, {}, set(), 0
    try:
        for tid in os.listdir("/proc/%d/task" % pid):
            a = allowed(pid, int(tid))
            if a is None:
                continue
            n_all += 1
            if a & SET:
                n_set += 1
                set_ticks += used.get(int(tid), 0)
                lists[ranges(a)] = lists.get(ranges(a), 0) + 1
                info = t1.get((pid, int(tid)))
                if info:
                    names[info[1]] = names.get(info[1], 0) + 1
                    last.add(info[3])
                    life += info[2]
    except OSError:
        pass
    print("   %s pid %d %s: %.2f CPUs, %d busy threads, they ran last on %s; %d heavy threads, they may use %s (on our set: %s)" % (
        acc, pid, comm, ticks / HZ / SAMPLE, len(tids), ranges(ran), len(heavy), ranges(may_heavy), ranges(may_heavy & SET)))
    print("      all %d threads: %d may use a CPU of our set (CPU time of these in the sample: %.3f CPUs)%s" % (
        n_all, n_set, set_ticks / HZ / SAMPLE,
        "".join("; %d with the list %s" % (v, k) for k, v in sorted(lists.items(), key=lambda x: -x[1])[:4])))
    if n_set:
        try:  # age of the process: field 22 of its stat file is the start time in clock ticks since the boot
            s = rd("/proc/%d/stat" % pid)
            age = float(rd("/proc/uptime").split()[0]) - int(s[s.rindex(")") + 2:].split()[19]) / HZ
        except (OSError, ValueError, IndexError):
            age = 0.0
        print("      these %d threads: names %s; they ran last on the CPUs %s (on our set: %s); CPU time since their start: %.1f s in all%s" % (
            n_set, ", ".join("%s (%d)" % (k, v) for k, v in sorted(names.items(), key=lambda x: -x[1])[:8]),
            ranges(last), ranges(last & SET), life / HZ,
            "; the process is %.1f h old, so that is %.5f CPUs as a mean" % (age / 3600, life / HZ / age) if age > 0 else ""))
    if may_heavy & SET:
        reasons.append("heavy threads of %s pid %d may use %s" % (acc, pid, ranges(may_heavy & SET)))
if not found:
    print("   none")

# 5. memory and settings
def rd_or(path, default="not readable"):
    try:
        return rd(path).strip()
    except OSError:
        return default


NODE = sorted(d[4:] for d in os.listdir("/sys/devices/system/cpu/cpu%d" % CORES[0]) if d.startswith("node") and d[4:].isdigit())[0]
mem = {}
for line in rd("/sys/devices/system/node/node%s/meminfo" % NODE).splitlines():
    f = line.split()
    mem[f[2].rstrip(":")] = int(f[3])
pages = " ".join("node %s %s," % (d[4:], rd_or("/sys/devices/system/node/%s/hugepages/hugepages-1048576kB/free_hugepages" % d))
                 for d in sorted(os.listdir("/sys/devices/system/node")) if d.startswith("node") and d[4:].isdigit()).rstrip(",")
print("5. memory node %s (the node of CPU %d): MemTotal %.1f GiB, MemFree %.1f GiB, FilePages %.1f GiB; free 1 GiB pages: %s; "
      "kernel.perf_event_paranoid = %s; transparent huge pages: %s; load average %s" % (
          NODE, CORES[0], mem["MemTotal"] / 2**20, mem["MemFree"] / 2**20, mem.get("FilePages", 0) / 2**20, pages,
          rd_or("/proc/sys/kernel/perf_event_paranoid"), rd_or("/sys/kernel/mm/transparent_hugepage/enabled"),
          " ".join(rd("/proc/loadavg").split()[:3])))
if mem["MemFree"] / 2**20 < 8:
    reasons.append("memory node %s has less than 8 GiB free" % NODE)
print("6. verdict: " + ("START OK" if not reasons else "DO NOT START: " + "; ".join(reasons)))
