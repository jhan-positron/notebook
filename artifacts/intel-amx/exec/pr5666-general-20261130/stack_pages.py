#!/usr/bin/env python3
"""Which memory mapping holds the stack pointer samples that lie inside the attention
kernel, and what page size the kernel reports for that mapping. Read only. Run: stack_pages.py <run> <cell> <binary>"""
import bisect, collections, glob, gzip, importlib.util, os, re, sys

FIX = "/home/jhan/workspace/intel-AMX/exec/amd-fix-20261128"
L2 = "/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/andoria-11/l2"
run, cell, binary = sys.argv[1], sys.argv[2], sys.argv[3]


def module(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(FIX, file))
    m = importlib.util.module_from_spec(spec)
    argv, sys.argv = sys.argv, [name]
    spec.loader.exec_module(m)
    sys.argv = argv
    return m


start, size, _ = module("kernel_pair", "kernel-pair.py").kernel_symbol(binary, cell)
segs = module("perf_funcs", "perf-funcs.py").load_segments(binary)


def vaddr(off):
    for p_offset, p_vaddr, p_filesz in segs:
        if p_offset <= off < p_offset + p_filesz:
            return off - p_offset + p_vaddr
    return None


tot_in = 0
for f in sorted(glob.glob(os.path.join(L2, "logs", run + ".*.sp.gz"))):
    eng = os.path.basename(f).split(".")[-3]
    base = f[:-len(".sp.gz")]
    maps = []  # (start, end, perms, name)
    for line in open(base + ".maps"):
        p = line.split()
        a, b = (int(x, 16) for x in p[0].split("-"))
        maps.append((a, b, p[1], p[5] if len(p) > 5 else ""))
    maps.sort()
    starts = [m[0] for m in maps]
    numa = {}
    for line in open(base + ".numa_maps"):
        p = line.split()
        k = re.search(r"kernelpagesize_kB=(\d+)", line)
        numa[int(p[0], 16)] = (k.group(1) if k else "?", " ".join(x for x in p[1:] if x.startswith(("anon=", "huge", "file=", "stack", "heap")))[:80])
    smaps = {}
    for line in open(base + ".smaps"):
        p = line.split()
        a = int(p[0].split("-")[0], 16)
        smaps[a] = re.search(r"anon_huge_kB=(\d+)", line).group(1)
    kinds = collections.Counter()
    sizes = collections.Counter()
    n_in = total = 0
    with gzip.open(f, "rt", errors="replace") as fh:
        for line in fh:
            m = re.search(r"SP:0x([0-9a-f]+)", line)
            if not m:
                continue
            total += 1
            d = re.search(r"rinzler\+0x([0-9a-f]+)\)", line)
            if not d:
                continue
            va = vaddr(int(d.group(1), 16))
            if va is None or not (start <= va < start + size):
                continue
            n_in += 1
            sp = int(m.group(1), 16)
            i = bisect.bisect_right(starts, sp) - 1
            if i < 0 or not (maps[i][0] <= sp < maps[i][1]):
                kinds[("no mapping", "", "", "")] += 1
                continue
            a, b, perms, name = maps[i]
            kp, extra = numa.get(a, ("not in numa_maps", ""))
            sizes[(b - a) // 1024] += 1
            kinds[(kp, perms, name or "(anonymous)", smaps.get(a, "not listed (rss below 1 MB)"))] += 1
    tot_in += n_in
    print("engine %s: %d samples, %d inside the kernel (0x%x, %d bytes)" % (eng, total, n_in, start, size))
    for (kp, perms, name, ah), c in kinds.most_common():
        print("   %6d samples: mapping %s %s, kernelpagesize_kB=%s, AnonHugePages kB: %s" % (c, perms, name, kp, ah))
    print("   size of these mappings in kB (size: samples): %s" % dict(sizes.most_common(5)))
print("total inside the kernel: %d" % tot_in)
