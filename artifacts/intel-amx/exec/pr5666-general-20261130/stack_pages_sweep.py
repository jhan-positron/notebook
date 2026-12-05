#!/usr/bin/env python3
"""In every stored engine record of a results folder, the thread stack mappings
(anonymous rw-p mappings of 8,192 kB, the default stack size of a thread) and the page size that the kernel reports
for them (numa_maps). Also: whether any of them is in the smaps extract (it lists mappings with 1 MB or more resident,
with the transparent huge page amount). Read only. Usage: stack_pages_sweep.py <logs folder>"""
import collections, glob, os, re, sys

logs = sys.argv[1]
files = sorted(glob.glob(os.path.join(logs, "*.maps")))
runs = set()
arms = collections.Counter()
ksz = collections.Counter()
n_stack = 0
in_smaps = 0
thp_kb = 0
no_numa = 0
for f in files:
    base = f[:-len(".maps")]
    if not os.path.exists(base + ".numa_maps"):
        no_numa += 1
        continue
    name = os.path.basename(base)
    run = name.rsplit(".", 1)[0]
    runs.add(run)
    parts = run.split("__")
    if len(parts) >= 2:
        arms[parts[0] + "/" + parts[1]] += 1
    numa = {}
    for line in open(base + ".numa_maps", errors="replace"):
        p = line.split()
        k = re.search(r"kernelpagesize_kB=(\d+)", line)
        try:
            numa[int(p[0], 16)] = k.group(1) if k else "none"
        except (ValueError, IndexError):
            pass
    sm = {}
    if os.path.exists(base + ".smaps"):
        for line in open(base + ".smaps", errors="replace"):
            m = re.match(r"([0-9a-f]+)-[0-9a-f]+ .*anon_huge_kB=(\d+)", line)
            if m:
                sm[int(m.group(1), 16)] = int(m.group(2))
    for line in open(f, errors="replace"):
        p = line.split()
        if len(p) != 5 or p[1] != "rw-p":
            continue
        a, b = (int(x, 16) for x in p[0].split("-"))
        if b - a != 8192 * 1024:
            continue
        n_stack += 1
        ksz[numa.get(a, "not in numa_maps")] += 1
        if a in sm:
            in_smaps += 1
            thp_kb += sm[a]
print("folder %s" % logs)
print("engine records with maps and numa_maps: %d (of %d maps files; %d without numa_maps), runs: %d" % (len(files) - no_numa, len(files), no_numa, len(runs)))
print("cell/arm with the most engine records: %s" % ", ".join("%s %d" % kv for kv in arms.most_common(14)))
print("anonymous rw-p mappings of 8,192 kB: %d" % n_stack)
print("kernel page size of these mappings (kB: count): %s" % dict(ksz))
print("of these, listed in the smaps extract (1 MB or more resident): %d, with %d kB of transparent huge pages in total" % (in_smaps, thp_kb))
