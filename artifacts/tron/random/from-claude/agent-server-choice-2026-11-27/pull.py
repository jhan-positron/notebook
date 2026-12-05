#!/usr/bin/env python3
"""Pull last week's dev-host metrics from the lab Prometheus, one query at a time."""
import json, sys, time, urllib.parse, urllib.request, datetime, os
P = "http://lab-dash.porgy-gecko.ts.net:9090"
OUT = sys.argv[1]
SEL = 'job="lsf_nodes",instance=~"(agentsrv|alpha|sw-dev-01|dev-.*)[.]positron[.]internal:9100"'
PST = datetime.timezone(datetime.timedelta(hours=-8))
START = int(datetime.datetime(2026, 11, 16, 0, 0, tzinfo=PST).timestamp())
END = int(datetime.datetime(2026, 11, 21, 0, 0, tzinfo=PST).timestamp())
STEP = 900  # 15 min -> 480 points per series

def get(path, **params):
    url = f"{P}{path}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=60) as r:
        d = json.load(r)
    if d.get("status") != "success":
        raise SystemExit(f"query failed: {params} -> {d}")
    return d["data"]["result"]

RANGE = {
    "busy_cores": f"rate(host_cpu_seconds_total{{{SEL}}}[15m])",
    "host_cpus": f"host_cpus{{{SEL}}}",
    "load1_avg": f"avg_over_time(node_load1{{{SEL}}}[15m])",
    "load1_max": f"max_over_time(node_load1{{{SEL}}}[15m])",
    "mem_avail_min": f"min_over_time(node_memory_MemAvailable_bytes{{{SEL}}}[15m])",
    "swap_free": f"node_memory_SwapFree_bytes{{{SEL}}}",
    "psi_cpu": f"rate(node_pressure_cpu_waiting_seconds_total{{{SEL}}}[15m])",
    "psi_io": f"rate(node_pressure_io_waiting_seconds_total{{{SEL}}}[15m])",
    "psi_mem": f"rate(node_pressure_memory_waiting_seconds_total{{{SEL}}}[15m])",
    "active_users": f"count by (instance) (rate(user_slice_cpu_seconds_total{{{SEL}}}[15m]) > 0.05)",
    "top_user_cores": f"max by (instance) (rate(user_slice_cpu_seconds_total{{{SEL}}}[15m]))",
    "users_at_cap": f"count by (instance) (rate(user_slice_cpu_seconds_total{{{SEL}}}[15m]) > 7.2)",
    "devpool_users": 'devpool_users{job="devpool"}',
    # CPU use of each dev VM as the Proxmox hypervisor reports it (covers the whole week)
    "pve_busy_vcpus": '(avg_over_time(pve_cpu_usage_ratio{job="cluster-general-vms"}[15m]) * pve_cpu_usage_limit{job="cluster-general-vms"})'
                      ' * on(id) group_left(name) pve_guest_info{job="cluster-general-vms",name=~"agentsrv|alpha|dev-.*"}',
}
INSTANT_AT_END = {
    "user_cpu_hours_5d": f"sum by (instance,user) (increase(user_slice_cpu_seconds_total{{{SEL}}}[5d])) / 3600",
    "user_mem_max_5d": f"max by (instance,user) (max_over_time(user_slice_memory_bytes{{{SEL}}}[5d]))",
    "reboots_30d": f"changes(node_boot_time_seconds{{{SEL}}}[30d])",
}
meta = {"start": START, "end": END, "step": STEP, "queries": {**RANGE, **INSTANT_AT_END}}
for name, q in RANGE.items():
    res = get("/api/v1/query_range", query=q, start=START, end=END, step=STEP)
    json.dump(res, open(os.path.join(OUT, name + ".json"), "w"))
    print(f"{name}: {len(res)} series, {sum(len(r['values']) for r in res)} points")
    time.sleep(1)
for name, q in INSTANT_AT_END.items():
    res = get("/api/v1/query", query=q, time=END)
    json.dump(res, open(os.path.join(OUT, name + ".json"), "w"))
    print(f"{name}: {len(res)} series")
    time.sleep(1)
# jhan's own CPU use, 5-min rate, from the first sample of the per-user metric (Thu 11-19 11:00 PST)
T0 = int(datetime.datetime(2026, 11, 19, 11, 0, tzinfo=PST).timestamp())
res = get("/api/v1/query_range", start=T0, end=END, step=300,
          query=f'rate(user_slice_cpu_seconds_total{{{SEL},user="jhan"}}[5m])')
json.dump(res, open(os.path.join(OUT, "jhan_cores_5m.json"), "w"))
json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
