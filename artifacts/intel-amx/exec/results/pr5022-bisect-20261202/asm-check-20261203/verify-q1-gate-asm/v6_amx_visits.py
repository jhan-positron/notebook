#!/usr/bin/env python3
"""Verifier, extra: the AMX visit counters of the stored attention statistics of runs on the AMD machines.
A file <cell>__<arm>__p<pass>.<engine>.attnstats holds JSON leaves per layer with ready_amx_visits,
pending_amx_visits, ready_avx_visits, pending_avx_visits. Sum per folder, machine and arm.
Usage: v6_amx_visits.py <dir> [<dir> ...]"""
import collections, glob, json, os, re, sys
tot = collections.defaultdict(lambda: collections.Counter())
for root in sys.argv[1:]:
    for f in glob.glob(root + "/**/*.attnstats", recursive=True):
        m = re.match(r"(\w+?)__(\w+?)__p(\d+)\.", os.path.basename(f))
        machine = [p for p in f.split("/") if p.startswith(("andoria", "delphi"))]
        key = (root.split("/")[-1], machine[0] if machine else "?", m.group(1) if m else "?", m.group(2) if m else "?")
        c = tot[key]
        c["files"] += 1
        for line in open(f, errors="replace"):
            if line.startswith("{"):
                try:
                    j = json.loads(line)
                except ValueError:
                    c["bad lines"] += 1
                    continue
                for k in ("ready_amx_visits", "pending_amx_visits"):
                    c["amx visits"] += j.get(k, 0)
                for k in ("ready_avx_visits", "pending_avx_visits"):
                    c["avx visits"] += j.get(k, 0)
                ps = j.get("token_jobs_by_path_set")
                if ps:
                    c["token jobs with amx in the path set"] += sum(v for k, v in ps.items() if "amx" in k)
                    c["token jobs"] += sum(ps.values())
print("| folder | machine | cell | arm | files | AMX visits | AVX visits | token jobs with AMX | token jobs |")
print("|---|---|---|---|---|---|---|---|---|")
for key in sorted(tot):
    c = tot[key]
    print("| %s | %s | %s | %s | %d | %d | %d | %d | %d |" % (key + (c["files"], c["amx visits"], c["avx visits"], c["token jobs with amx in the path set"], c["token jobs"])))
