#!/usr/bin/env python3
"""amd-regress-20261127: where do the worker threads of an engine spend their CPU cycles, by code address?

Words: tron = the inference program under test. rinzler = its production server. Engine = one rinzler process.
Sample = perf (the Linux profiler) stops a thread after a number of CPU cycles (or of instructions) and notes the
address of the instruction that runs. Period = the number of cycles (or instructions) that one sample stands for.
Cache line = 64 bytes of memory, the unit in which the CPU reads code and data. CPI = cycles per instruction.

Input: the sample list that l2-run.sh writes with PERF (<run>.<engine>.perf.ips.gz: event, period, address, file
and offset in the file), and the executable file. The nightly package ships the executable without function
names, so the script works with addresses. A function can be named on the command line by its address and size
(find-function.py finds the attention function of our builds inside a packaged file).

Output: the sums per file, and for the executable the hottest cache lines of code. For every function given with
--func: its share of the cycles, its CPI, and the cycles and instructions per offset inside the function (in the
JSON file), so that the same function can be compared at two positions in two files.

Usage: perf-lines.py --binary FILE --ips FILE.perf.ips.gz [--func NAME:ADDRESS_HEX:SIZE_HEX]... [--top N] [--json FILE]
"""
import collections
import gzip
import json
import re
import struct
import sys

# One sample of "perf script -F event,period,ip,dso,dsoff": period, event name, address, (file+offset in the file).
LINE = re.compile(r"^\s*(?:(?P<comm>.+?)\s+(?P<tid>\d+)\s+(?:\[(?P<cpu>\d+)\]\s+)?)??(?P<period>\d+)\s+(?P<event>\S+?):\s+(?P<ip>[0-9a-f]+)\s+\((?P<dso>.*?)(?:\+0x(?P<off>[0-9a-f]+))?\)\s*$")


def load_segments(path):
    """PT_LOAD segments of an ELF64 file: (file offset, virtual address, size in the file)."""
    with open(path, "rb") as f:
        head = f.read(64)
        phoff, = struct.unpack_from("<Q", head, 0x20)
        phentsize, phnum = struct.unpack_from("<HH", head, 0x36)
        f.seek(phoff)
        table = f.read(phentsize * phnum)
    segs = []
    for k in range(phnum):
        p_type, _flags, p_offset, p_vaddr, _paddr, p_filesz = struct.unpack_from("<IIQQQQ", table, k * phentsize)
        if p_type == 1:
            segs.append((p_offset, p_vaddr, p_filesz))
    return segs


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    binary, ips = opt("--binary"), opt("--ips")
    top = int(opt("--top", "25"))
    threads = re.compile(opt("--threads")) if opt("--threads") else None   # only samples of threads whose name matches
    funcs = []
    for i, a in enumerate(argv):
        if a == "--func":
            name, addr, size = argv[i + 1].rsplit(":", 2)
            funcs.append((name, int(addr, 16), int(size, 16)))
    segs = load_segments(binary)
    base = binary.rsplit("/", 1)[-1]

    def vaddr(off):
        for p_offset, p_vaddr, p_filesz in segs:
            if p_offset <= off < p_offset + p_filesz:
                return off - p_offset + p_vaddr
        return None

    tot = collections.Counter()                      # event -> sum of periods
    per_dso = collections.defaultdict(collections.Counter)
    lines = collections.defaultdict(collections.Counter)    # cache line address -> event -> periods
    in_func = {f[0]: collections.Counter() for f in funcs}
    rel = {f[0]: collections.defaultdict(collections.Counter) for f in funcs}  # offset in the function -> event -> periods
    nsamples = collections.Counter()
    unparsed = 0
    with gzip.open(ips, "rt", errors="replace") as fh:
        for line in fh:
            m = LINE.match(line)
            if not m:
                unparsed += bool(line.strip())
                continue
            if threads and not (m.group("comm") and threads.search(m.group("comm"))):
                continue
            ev = m.group("event").split(":")[0]
            period = int(m.group("period"))
            dso = m.group("dso").rsplit("/", 1)[-1]
            tot[ev] += period
            nsamples[ev] += 1
            per_dso[dso][ev] += period
            if dso != base or m.group("off") is None:
                continue
            va = vaddr(int(m.group("off"), 16))
            if va is None:
                continue
            lines[va & ~63][ev] += period
            for name, start, size in funcs:
                if start <= va < start + size:
                    in_func[name][ev] += period
                    rel[name][va - start][ev] += period
    cyc, ins = tot.get("cycles", 0), tot.get("instructions", 0)
    out = {"binary": binary, "ips": ips, "samples": dict(nsamples), "unparsed_lines": unparsed, "cycles": cyc, "instructions": ins,
           "dso": {d: dict(v) for d, v in per_dso.items()}, "functions": {}, "top_lines": []}
    print("== %s" % ips)
    print("   samples: %s; lines not parsed: %d; cycles %.3e, instructions %.3e, CPI %.3f" % (
        dict(nsamples), unparsed, cyc, ins, cyc / ins if ins else float("nan")))
    for d, v in sorted(per_dso.items(), key=lambda kv: -kv[1].get("cycles", 0))[:6]:
        print("   file %-28s %5.1f %% of the cycles, %5.1f %% of the instructions" % (
            d[:28], 100.0 * v.get("cycles", 0) / cyc if cyc else 0, 100.0 * v.get("instructions", 0) / ins if ins else 0))
    for name, start, size in funcs:
        c, i = in_func[name].get("cycles", 0), in_func[name].get("instructions", 0)
        out["functions"][name] = {"start": start, "size": size, "start_mod_64": start % 64, "cycles": c, "instructions": i,
                                  "rel": {str(k): dict(v) for k, v in sorted(rel[name].items())}}
        print("   function %s at 0x%x (modulo 64 = %d), %d bytes: %.1f %% of the cycles, %.1f %% of the instructions, CPI %.3f" % (
            name, start, start % 64, size, 100.0 * c / cyc if cyc else 0, 100.0 * i / ins if ins else 0, c / i if i else float("nan")))
    print("   hottest cache lines of code in %s (address of the line, share of the cycles, CPI, function):" % base)
    for la, v in sorted(lines.items(), key=lambda kv: -kv[1].get("cycles", 0))[:top]:
        fn = next((n for n, s, z in funcs if s - 63 <= la < s + z), "")
        c, i = v.get("cycles", 0), v.get("instructions", 0)
        out["top_lines"].append({"line": la, "cycles": c, "instructions": i, "function": fn})
        print("     0x%x  %5.2f %%  CPI %6.3f  %s" % (la, 100.0 * c / cyc if cyc else 0, c / i if i else float("nan"), fn))
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
