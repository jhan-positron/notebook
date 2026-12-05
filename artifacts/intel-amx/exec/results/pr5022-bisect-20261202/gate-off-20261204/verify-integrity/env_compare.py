#!/usr/bin/env python3
"""Integrity check of the gate-off runs: does anything but the build differ between the arms?

Reads only. Compares, over the 24 counted runs and the 2 sampler runs:
 - the run record lines with the numbers masked (the template of the record)
 - the header fields, the load tool arguments
 - the engine log lines with time stamp, thread id, CPU and arm folder masked
"""
import json
import re
from collections import defaultdict
from pathlib import Path

RES = Path("/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/andoria-07")
runs = json.loads((Path(__file__).parent / "runs.json").read_text())

print("1. header fields and load tool arguments")
keys = defaultdict(set)
for k, r in runs.items():
    grp = "sampler" if r["pass"] > 9000 else "counted"
    keys[(grp, "model/layout/instances/users/rounds/prompt/len/hp")].add(
        (r["model"], r["layout"], r["instances"], r["users"], r["rounds"], r["prompt"], r["len"], r["hp"]))
    keys[(grp, "args")].add(json.dumps(r["args"], sort_keys=True))
    keys[(grp, "prompt_line")].add(r["prompt_line"])
    keys[(grp, "prompt_tokens/cached")].add((r["prompt_tokens"], r["cached"]))
    keys[(grp, "completion_tokens")].add(tuple(r["completion_tokens"]))
    keys[(grp, "hw_attn")].add(tuple(r["hw_attn"]))
    keys[(grp, "bitfile")].add(tuple(map(tuple, r["bitfile"])))
    keys[(grp, "mem_policy")].add(tuple(map(tuple, r["mem_policy"])))
    keys[(grp, "cpus_allowed")].add(tuple((e[0], e[3]) for e in r["exe"]))
    keys[(grp, "env")].add(tuple(e[1] for e in r["env"]))
for k in sorted(keys):
    print("  %s %s: %d distinct value(s)" % (k[0], k[1], len(keys[k])))
    for v in keys[k]:
        print("      %s" % (str(v)[:400]))

print("\n2. engine version line per arm (line 'Version:' of the engine log)")
per = defaultdict(set)
for k, r in runs.items():
    for v in r["version_lines"]:
        per[r["arm"]].add(tuple(v))
for a in "CDgopl":
    print("  arm %s: %s" % (a, sorted(per[a])))

print("\n3. exe path per arm")
per = defaultdict(set)
for k, r in runs.items():
    for e in r["exe"]:
        per[r["arm"]].add(e[2])
for a in "CDgopl":
    print("  arm %s: %s" % (a, sorted(per[a])))

print("\n4. template of the run record (digits masked, arm folder masked)")
tmpl = defaultdict(list)
for k, r in runs.items():
    t = (RES / "l2" / r["file"]).read_text(errors="replace")
    t = re.sub(r"l2-arm-[a-zA-Z]/tron-\S+?/", "ARMDIR/", t)
    t = re.sub(r"(swdbuild|b35build)\.[a-z]-[0-9a-f]+", "PKG", t)
    t = re.sub(r"[0-9a-f]{16,}", "HEX", t)
    t = re.sub(r"\(tailscaled/root\)|\([a-zA-Z0-9_./:-]+/[a-z0-9_-]+\)", "(PROC)", t)
    t = re.sub(r"Version: \S+ hash", "Version: V hash", t)
    t = re.sub(r"\d+(\.\d+)?", "N", t)
    t = re.sub(r"arm=\S+", "arm=A", t)
    t = re.sub(r"G__[a-zA-Z]__pN", "RUN", t)
    t = re.sub(r"(node\d*N?=N \(N %\) ?)+", "NODES", t)
    tmpl[t].append(k)
print("  distinct templates: %d" % len(tmpl))
base = max(tmpl, key=lambda x: len(tmpl[x]))
for t, ks in sorted(tmpl.items(), key=lambda x: -len(x[1])):
    print("  template with %d runs: %s" % (len(ks), " ".join(sorted(ks))))
    if t != base:
        a, b = base.splitlines(), t.splitlines()
        sa, sb = set(a), set(b)
        for x in b:
            if x not in sa:
                print("      + " + x[:300])
        for x in a:
            if x not in sb:
                print("      - " + x[:300])

print("\n5. engine log lines (masked) that are not in every counted run")
count = defaultdict(set)
nlog = 0
for k, r in runs.items():
    if r["pass"] > 9000:
        continue
    for eng in ("0-2", "1-2"):
        f = RES / "l2" / "logs" / ("%s.%s.log" % (k, eng))
        nlog += 1
        seen = set()
        for line in f.read_text(errors="replace").splitlines():
            m = re.match(r"\[[\d:.]+\|rz(\d)/\d\|thread \d+\|cpu \d+\] (.*)$", line)
            body = m.group(2) if m else line
            body = re.sub(r"l2-arm-[a-zA-Z]/tron-\S+?/", "ARMDIR/", body)
            body = re.sub(r"0x[0-9a-fA-F]+", "0xH", body)
            body = re.sub(r"Version: \S+ hash: \w+", "Version: V hash: H", body)
            body = re.sub(r"\d+", "N", body)
            seen.add(eng + " | " + body)
        for s in seen:
            count[s].add(k)
print("  engine logs read: %d, distinct masked lines: %d" % (nlog, len(count)))
n_all = len([k for k, r in runs.items() if r["pass"] < 9000])
part = {s: ks for s, ks in count.items() if len(ks) != n_all}
print("  masked lines that are not in all %d counted runs: %d" % (n_all, len(part)))
for s, ks in sorted(part.items(), key=lambda x: (len(x[1]), x[0])):
    arms = defaultdict(int)
    for k in ks:
        arms[runs[k]["arm"]] += 1
    print("   %2d runs %s : %s" % (len(ks), dict(sorted(arms.items())), s[:260]))
