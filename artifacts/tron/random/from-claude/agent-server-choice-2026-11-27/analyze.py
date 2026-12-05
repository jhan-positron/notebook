#!/usr/bin/env python3
"""Work-hours statistics for the eight dev hosts, week of 2026-11-16 (Mon-Fri)."""
import json, sys, os, datetime, statistics as st, csv
S = sys.argv[1]
PST = datetime.timezone(datetime.timedelta(hours=-8)); UTC = datetime.timezone.utc
HOSTS = ["agentsrv", "alpha", "sw-dev-01", "dev-ceres", "dev-eros", "dev-medina", "dev-pallas", "dev-tycho"]
VCPUS = {h: 32 for h in HOSTS}; VCPUS["sw-dev-01"] = 16
CAP = 8  # per-user CPU cap on every host

def work(t):  # Mon-Fri 09:00-18:00 PST; t = END of a 15-min window
    d = datetime.datetime.fromtimestamp(t - 1, PST)
    return d.weekday() < 5 and 9 <= d.hour < 18

def load(name, key="instance"):
    out = {}
    for r in json.load(open(os.path.join(S, "prom", name + ".json"))):
        h = r["metric"].get(key, r["metric"].get("name", "?")).split(".")[0]
        out[h] = [(int(t), float(v)) for t, v in r["values"]]
    return out

def pct(v, p):
    v = sorted(v); k = (len(v) - 1) * p / 100; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)

pve = load("pve_busy_vcpus", key="name")
direct = load("busy_cores")
load1 = load("load1_avg"); load1max = load("load1_max")
psi = load("psi_cpu"); psi_io = load("psi_io"); psi_mem = load("psi_mem")
mem = load("mem_avail_min"); swap = load("swap_free")
users = load("active_users"); top = load("top_user_cores")

# sw-dev-01 busy cores from sar (10-min samples; busy = 100 - idle - iowait)
sar = []
for line in open(os.path.join(S, "sar", "sw-dev-01-sar19-all.txt")):
    p = line.split(); hh, mm, ss = map(int, p[0].split(":"))
    t = int(datetime.datetime(2026, 11, 19, hh, mm, ss, tzinfo=UTC).timestamp())
    sar.append((t, 16 * (100 - float(p[-1]) - float(p[5])) / 100))
for row in csv.reader(open(os.path.join(S, "sar", "sw-dev-01-cpu.csv")), delimiter=";"):
    if row[0].startswith("#"): continue
    t = int(datetime.datetime.strptime(row[2], "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=UTC).timestamp())
    sar.append((t, 16 * (100 - float(row[9]) - float(row[7])) / 100))
sar.sort()
END = json.load(open(os.path.join(S, "prom", "meta.json")))["end"]
sar = [(t, v) for t, v in sar if t <= END]

# cross-check: sar vs Prometheus host_cpu_seconds_total on sw-dev-01, and pve vs direct on the others
def mean_w(series, lo, hi): 
    v = [x for t, x in series if lo < t <= hi]; return (sum(v) / len(v), len(v)) if v else (float("nan"), 0)
lo = direct["sw-dev-01"][0][0]; hi = END
print("cross-check, same window Thu 11-19 11:00 -> Sat 11-21 00:00 PST (all hours), mean busy vCPUs")
print(f"  sw-dev-01: sar {mean_w(sar, lo, hi)[0]:.2f}  vs  host_cpu_seconds_total {mean_w(direct['sw-dev-01'], lo, hi)[0]:.2f}")
for h in ["agentsrv", "alpha", "dev-ceres", "dev-pallas"]:
    print(f"  {h}: hypervisor {mean_w(pve[h], lo, hi)[0]:.2f}  vs  host_cpu_seconds_total {mean_w(direct[h], lo, hi)[0]:.2f}")

rows = []
for h in HOSTS:
    cpu = pve.get(h) if h != "sw-dev-01" else sar
    src = "hypervisor (Mon-Fri)" if h != "sw-dev-01" else "sar (Wed 16:00-Fri)"
    w = [v for t, v in cpu if work(t)]
    n = VCPUS[h]
    r = dict(host=h, vcpus=n, cpu_src=src, cpu_n=len(w),
             busy_mean=st.mean(w), busy_p95=pct(w, 95), busy_max=max(w),
             idle_mean=n - st.mean(w), idle_min=n - max(w),
             cap_free_share=sum(1 for v in w if n - v >= CAP) / len(w))
    l = [v for t, v in load1[h] if work(t)]; lm = [v for t, v in load1max[h] if work(t)]
    r.update(load_mean=st.mean(l), load_p95=pct(l, 95), load_max=max(lm), load_n=len(l),
             load_over_vcpus_share=sum(1 for v in l if v > n) / len(l))
    p = [v for t, v in psi[h] if work(t)]
    r.update(psi_mean=100 * st.mean(p), psi_p95=100 * pct(p, 95), psi_max=100 * max(p), psi_n=len(p))
    pi = [v for t, v in psi_io[h] if work(t)]; pm = [v for t, v in psi_mem[h] if work(t)]
    r.update(psi_io_mean=100 * st.mean(pi), psi_io_max=100 * max(pi), psi_mem_max=100 * max(pm))
    m = [v / 2**30 for t, v in mem[h] if work(t)]
    r.update(mem_avail_min=min(m), mem_avail_mean=st.mean(m))
    s = [v / 2**30 for t, v in swap[h] if work(t)]
    r.update(swap_free_min=min(s))
    u = [v for t, v in users.get(h, []) if work(t)]
    nwin = len([1 for t, v in direct[h] if work(t)])
    r.update(users_mean=(sum(u) / nwin) if nwin else float("nan"), users_max=max(u) if u else 0, users_n=nwin)
    tu = [v for t, v in top.get(h, []) if work(t)]
    r.update(top_user_max=max(tu) if tu else 0)
    rows.append(r)

json.dump(rows, open(os.path.join(S, "summary.json"), "w"), indent=1)
print("\nwork hours = Mon-Fri 09:00-18:00 PST, 15-min windows")
print(f"{'host':11s} {'vCPU':>4s} | {'busy mean':>9s} {'p95':>6s} {'max':>6s} {'idle min':>8s} {'>=8 idle':>8s} {'n':>4s} | {'load mean':>9s} {'p95':>6s} {'max':>6s} {'>vCPU':>6s} | {'cpuPSI% mean':>12s} {'p95':>6s} {'max':>6s} | {'ioPSI mean':>10s} {'max':>6s} {'memPSI max':>10s} | {'memAvail min':>12s} {'swapFree min':>12s} | {'users mean':>10s} {'max':>4s} {'top user':>8s}")
for r in rows:
    print(f"{r['host']:11s} {r['vcpus']:4d} | {r['busy_mean']:9.2f} {r['busy_p95']:6.2f} {r['busy_max']:6.2f} {r['idle_min']:8.2f} {100*r['cap_free_share']:7.1f}% {r['cpu_n']:4d} | {r['load_mean']:9.2f} {r['load_p95']:6.2f} {r['load_max']:6.1f} {100*r['load_over_vcpus_share']:5.1f}% | {r['psi_mean']:12.2f} {r['psi_p95']:6.2f} {r['psi_max']:6.1f} | {r['psi_io_mean']:10.2f} {r['psi_io_max']:6.1f} {r['psi_mem_max']:10.2f} | {r['mem_avail_min']:12.1f} {r['swap_free_min']:12.1f} | {r['users_mean']:10.1f} {r['users_max']:4.0f} {r['top_user_max']:8.2f}")
