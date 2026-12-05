#!/usr/bin/env python3
"""ip_where.py - name the instructions at which the tool spsample found the threads of a program.

usage: ip_where.py SAMPLES.tsv MAPS BINARY LIBC [--json OUT]
  SAMPLES.tsv  table of spsample (one line per thread and sample; column rip = instruction pointer)
  MAPS         the copy of /proc/<pid>/maps that spsample wrote (option -m)
  BINARY       the program file, LIBC the C library file of the machine where the samples were taken

For every thread it prints how many samples lie in which function, and the instructions that hold the samples.
An address is turned into an address of the file with the program headers of the file (segment offset and
segment address), so the result does not depend on where the loader put the file.
"""
import collections, json, re, struct, subprocess, sys


def segments(path):
    """LOAD segments of an ELF64 file: (file offset, virtual address, file size, flags)."""
    with open(path, "rb") as f:
        d = f.read(64)
        assert d[:4] == b"\x7fELF" and d[4] == 2, path
        phoff, = struct.unpack_from("<Q", d, 32)
        phentsize, phnum = struct.unpack_from("<HH", d, 54)
        f.seek(phoff)
        ph = f.read(phentsize * phnum)
    out = []
    for i in range(phnum):
        p_type, p_flags, p_offset, p_vaddr, _, p_filesz, _, _ = struct.unpack_from("<IIQQQQQQ", ph, i * phentsize)
        if p_type == 1:
            out.append((p_offset, p_vaddr, p_filesz, p_flags))
    return out


def disasm(path):
    """address -> (function, instruction text), from objdump."""
    txt = subprocess.run(["objdump", "-d", "--no-show-raw-insn", path], capture_output=True, text=True).stdout
    ins, fn = {}, None
    for line in txt.splitlines():
        m = re.match(r"^[0-9a-f]+ <(.+)>:$", line)
        if m:
            fn = m.group(1); continue
        m = re.match(r"^\s*([0-9a-f]+):\t(.*)$", line)
        if m and fn:
            ins[int(m.group(1), 16)] = (fn, re.sub(r"\s+", " ", m.group(2).strip()))
    return ins


def main():
    tsv, maps, binary, libc = sys.argv[1:5]
    files = {"binary": binary, "libc": libc}
    segs = {k: segments(v) for k, v in files.items()}
    dis = {k: disasm(v) for k, v in files.items()}
    areas = []  # (start, end, file offset, kind)
    for line in open(maps):
        if line.startswith("#"):
            continue
        t = line.split()
        if len(t) < 6:
            continue
        a, b = (int(x, 16) for x in t[0].split("-"))
        name = t[5].rsplit("/", 1)[-1]
        kind = "libc" if name.startswith("libc.so") or name.startswith("libc-") else (
            "binary" if name == binary.rsplit("/", 1)[-1] else name)
        areas.append((a, b, int(t[2], 16), kind))
    rows = [l.rstrip("\n").split("\t") for l in open(tsv)]
    head = rows[0]; rows = rows[1:]
    c_tid, c_rip = head.index("tid"), head.index("rip")
    per = collections.defaultdict(list)
    for r in rows:
        rip = int(r[c_rip], 16)
        where = ("other", None, "outside the program and the C library")
        for a, b, off, kind in areas:
            if a <= rip < b:
                if kind in files:
                    fo = rip - a + off
                    va = next((fo - so + sv for so, sv, sz, _ in segs[kind] if so <= fo < so + sz), None)
                    fn, text = dis[kind].get(va, ("?", "?"))
                    where = (kind, fn, "%x: %s" % (va, text))
                else:
                    where = (kind, None, "in %s" % kind)
                break
        per[r[c_tid]].append(where)
    out = {}
    print("samples: %s (%d readings, %d threads)" % (tsv.rsplit("/", 1)[-1], len(rows), len(per)))
    for tid in sorted(per, key=int):
        w = per[tid]
        byfn = collections.Counter((k, fn) for k, fn, _ in w)
        byins = collections.Counter((k, fn, t) for k, fn, t in w)
        print("thread %s: %d readings; by function: %s" % (
            tid, len(w), ", ".join("%s:%s %d" % (k, fn, n) for (k, fn), n in byfn.most_common())))
        for (k, fn, t), n in byins.most_common(6):
            print("    %2d  %s %s  %s" % (n, k, fn, t))
        out[tid] = {"readings": len(w), "by_function": {"%s:%s" % k: n for k, n in byfn.items()},
                    "by_instruction": [[n, k, fn, t] for (k, fn, t), n in byins.most_common()]}
    # The code around the samples that lie in the C library: every instruction from 0x40 below the lowest sampled
    # address to 0x60 above the highest one, with the number of samples at it. It shows the kind of the stores.
    hits = collections.Counter(int(t.split(":")[0], 16) for w in per.values() for k, fn, t in w if k == "libc" and fn != "?")
    if hits:
        lo, hi = min(hits) - 0x40, max(hits) + 0x60
        print("C library code around the samples (%d samples at %d addresses); samples, address, instruction:" % (
            sum(hits.values()), len(hits)))
        listing = []
        for a in sorted(x for x in dis["libc"] if lo <= x <= hi):
            listing.append([hits.get(a, 0), "%x" % a, dis["libc"][a][1]])
            print("    %3s  %x: %s" % (hits.get(a, 0) or "", a, dis["libc"][a][1]))
        out["libc_listing"] = listing
    if "--json" in sys.argv:
        json.dump(out, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)


if __name__ == "__main__":
    main()
