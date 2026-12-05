#!/usr/bin/env python3
"""Every stored run that has stack pointer samples (the hook PERFSP of l2-run.sh): which memory mapping holds the
stack pointer of each sample of a worker thread, and what page size the kernel reports for that mapping.
A stack pointer sample of a worker thread points into the stack of that thread, whatever function runs. So these
samples identify the worker stacks directly. Read only. Usage: stack_pages_samples.py <logs folder>"""
import bisect, collections, glob, gzip, os, re, sys

logs = sys.argv[1]
files = sorted(glob.glob(os.path.join(logs, "*.sp.gz")))
runs = collections.Counter()
arms = collections.Counter()
kinds = collections.Counter()
sizes = collections.Counter()
thp = collections.Counter()
total = workers = 0
no_maps = 0
line_re = re.compile(r"^\s*(\S+)\s+(\d+)\s.*SP:0x([0-9a-f]+)")
for f in files:
    base = f[:-len(".sp.gz")]
    if not (os.path.exists(base + ".maps") and os.path.exists(base + ".numa_maps")):
        no_maps += 1
        continue
    maps = []
    for line in open(base + ".maps", errors="replace"):
        p = line.split()
        a, b = (int(x, 16) for x in p[0].split("-"))
        maps.append((a, b, p[1], p[5] if len(p) > 5 else ""))
    maps.sort()
    starts = [m[0] for m in maps]
    numa = {}
    for line in open(base + ".numa_maps", errors="replace"):
        p = line.split()
        k = re.search(r"kernelpagesize_kB=(\d+)", line)
        try:
            numa[int(p[0], 16)] = k.group(1) if k else "no page size printed"
        except (ValueError, IndexError):
            pass
    sm = {}
    if os.path.exists(base + ".smaps"):
        for line in open(base + ".smaps", errors="replace"):
            m = re.match(r"([0-9a-f]+)-[0-9a-f]+ .*anon_huge_kB=(\d+)", line)
            if m:
                sm[int(m.group(1), 16)] = int(m.group(2))
    run = os.path.basename(base).rsplit(".", 1)[0]
    n_here = 0
    with gzip.open(f, "rt", errors="replace") as fh:
        for line in fh:
            m = line_re.match(line)
            if not m:
                continue
            total += 1
            if not m.group(1).endswith("worker"):
                continue
            workers += 1
            n_here += 1
            sp = int(m.group(3), 16)
            i = bisect.bisect_right(starts, sp) - 1
            if i < 0 or not (maps[i][0] <= sp < maps[i][1]):
                kinds[("no mapping", "", "")] += 1
                continue
            a, b, perms, name = maps[i]
            kinds[(numa.get(a, "not in numa_maps"), perms, name or "(no file)")] += 1
            sizes[(b - a) // 1024] += 1
            if a in sm:
                thp[sm[a]] += 1
    if n_here:
        runs[run] += n_here
        parts = run.split("__")
        arms[parts[0] + "/" + parts[1]] += 1
print("folder %s" % logs)
print("sample files: %d (%d without a mapping list); runs with samples of worker threads: %d" % (len(files), no_maps, len(runs)))
print("cell/arm of these runs (sample files per cell/arm): %s" % ", ".join("%s %d" % kv for kv in sorted(arms.items())))
print("samples: %d, of worker threads: %d" % (total, workers))
for (kp, perms, name), c in kinds.most_common():
    print("   %8d samples of worker threads: mapping %s %s, kernel page size kB: %s" % (c, perms, name, kp))
print("size of the mappings in kB (size: samples): %s" % dict(sizes.most_common(6)))
print("samples in a mapping that the smaps extract lists (1 MB or more in memory), by its transparent huge page kB: %s" % dict(thp))
