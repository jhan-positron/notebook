#!/usr/bin/env python3
"""amd-regress-20261127: CPU cycles and instructions of the profiled threads of an engine, per function.

Words: tron = the inference program under test. rinzler = its production server. Sample = perf (the Linux
profiler) stops a thread after a number of CPU cycles (or of instructions) and notes the address of the instruction
that runs. CPI = cycles per instruction. Cache line = 64 bytes of code.

Input: the sample list that l2-run.sh writes with PERF (<run>.<engine>.perf.ips.gz), the executable that ran, and
an executable WITH function names of the same commit (our own build). For our own build the two are the same file.
For a nightly file, which has no names, every sampled cache line of code is searched by its bytes in our own build
(as symbolize-by-bytes.py does), and takes the name of the function found there. Code that exists several times in
our build (one copy per model shape) takes the name of its first copy. Code that is not found is listed as
"not found in our build".

Output: per function the share of the cycles, the share of the instructions and the CPI; in the JSON file also the
absolute sums, so two runs can be compared function by function (perf-compare.py).

Usage: perf-funcs.py --binary FILE --names OWN_FILE --ips FILE.perf.ips.gz [--json FILE] [--top N] [--cache FILE]
       [--threads REGEX]   (only the samples of threads whose name matches, e.g. "^rinzler$" for the thread of the
                            forward pass, "TX-|RX-" for the driver threads, "worker$" for the pool workers)
  --cache: a JSON file that keeps the name of every cache line of a nightly file, for the next profile of it.
"""
import bisect
import collections
import gzip
import importlib.util
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("symb", os.path.join(HERE, "symbolize-by-bytes.py"))
symb = importlib.util.module_from_spec(spec)
sys.modules["symb"] = symb
_argv = sys.argv
sys.argv = ["symb"]
spec.loader.exec_module(symb)     # defines text_section, symbols, lookup, find (its main() runs only as a script)
sys.argv = _argv

LINE = re.compile(r"^\s*(?:(?P<comm>.+?)\s+(?P<tid>\d+)\s+(?:\[(?P<cpu>\d+)\]\s+)?)??(?P<period>\d+)\s+(?P<event>\S+?):\s+(?P<ip>[0-9a-f]+)\s+\((?P<dso>.*?)(?:\+0x(?P<off>[0-9a-f]+))?\)\s*$")


def load_segments(path):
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


def shorten(name):
    """A readable short form of a C++ function name: template arguments are cut."""
    name = re.sub(r"\(anonymous namespace\)::", "", name)
    out, depth = [], 0
    for ch in name:
        if ch == "<":
            depth += 1
            if depth == 1:
                out.append("<>")
        elif ch == ">":
            depth -= 1
        elif depth == 0:
            out.append(ch)
    s = "".join(out)
    s = re.sub(r"\(.*\)( const)?$", "()", s)
    return s[-110:]


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    binary, names, ips = opt("--binary"), opt("--names"), opt("--ips")
    top = int(opt("--top", "30"))
    threads = re.compile(opt("--threads")) if opt("--threads") else None   # only samples of threads whose name matches
    segs = load_segments(binary)
    base = os.path.basename(binary)

    def vaddr(off):
        for p_offset, p_vaddr, p_filesz in segs:
            if p_offset <= off < p_offset + p_filesz:
                return off - p_offset + p_vaddr
        return None

    lines = collections.defaultdict(collections.Counter)   # cache line of the executable -> event -> periods
    other = collections.defaultdict(collections.Counter)   # other file -> event -> periods
    tot = collections.Counter()
    with gzip.open(ips, "rt", errors="replace") as fh:
        for line in fh:
            m = LINE.match(line)
            if not m:
                continue
            if threads and not (m.group("comm") and threads.search(m.group("comm"))):
                continue
            ev = m.group("event").split(":")[0]
            period = int(m.group("period"))
            tot[ev] += period
            dso = os.path.basename(m.group("dso"))
            if dso != base or m.group("off") is None:
                other["[" + dso + "]"][ev] += period
                continue
            va = vaddr(int(m.group("off"), 16))
            if va is None:
                other["[" + dso + "]"][ev] += period
                continue
            lines[va & ~63][ev] += period
    syms = symb.symbols(names)
    starts = [s[0] for s in syms]
    same = os.path.realpath(binary) == os.path.realpath(names)
    if not same:
        nb, nt = symb.text_section(binary)
        ob, ot = symb.text_section(names)
    funcs = collections.defaultdict(collections.Counter)
    where = {}
    # The names of the cache lines of a nightly file are kept in a file next to the results, so that the byte
    # search runs once per line and not once per profile.
    cache_file = opt("--cache")
    cache = {}
    if cache_file and os.path.exists(cache_file):
        try:
            cache = json.load(open(cache_file))
        except ValueError:
            cache = {}
    new_names = 0
    for la, v in lines.items():
        if same:
            s = symb.lookup(syms, starts, la + 32) or symb.lookup(syms, starts, la) or symb.lookup(syms, starts, la + 63)
            name = shorten(s[2]) if s else "no symbol"
        elif str(la) in cache:
            name = cache[str(la)]
        else:
            hit = None
            for delta in (32, 16, 48, 0, 63):
                got = symb.find(nb, nt, ob, ot, la + delta)
                if isinstance(got, int):
                    hit = got
                    break
                if got and hit is None:
                    hit = got[0]
            s = symb.lookup(syms, starts, hit) if hit is not None else None
            name = shorten(s[2]) if s else "not found in our build"
            cache[str(la)] = name
            new_names += 1
        for ev, p in v.items():
            funcs[name][ev] += p
        if name not in where or v.get("cycles", 0) > where[name][1]:
            where[name] = (la, v.get("cycles", 0))
    for k, v in other.items():
        for ev, p in v.items():
            funcs[k][ev] += p
    if cache_file and new_names:
        merged = {}
        if os.path.exists(cache_file):      # another profile of the same file may have written meanwhile
            try:
                merged = json.load(open(cache_file))
            except ValueError:
                merged = {}
        merged.update(cache)
        tmp = "%s.%d.tmp" % (cache_file, os.getpid())
        json.dump(merged, open(tmp, "w"))
        os.replace(tmp, cache_file)
    cyc, ins = tot.get("cycles", 0), tot.get("instructions", 0)
    out = {"binary": binary, "ips": ips, "cycles": cyc, "instructions": ins,
           "functions": {k: {"cycles": v.get("cycles", 0), "instructions": v.get("instructions", 0),
                             "hottest_line": where.get(k, (0, 0))[0]} for k, v in funcs.items()}}
    print("== %s" % ips)
    print("   cycles %.4e, instructions %.4e, CPI %.3f; cache lines of code with samples: %d" % (cyc, ins, cyc / ins if ins else float("nan"), len(lines)))
    for name, v in sorted(funcs.items(), key=lambda kv: -kv[1].get("cycles", 0))[:top]:
        c, i = v.get("cycles", 0), v.get("instructions", 0)
        print("   %5.2f %% cycles  %5.2f %% instr  CPI %7.3f  0x%-9x %s" % (
            100.0 * c / cyc, 100.0 * i / ins if ins else 0, c / i if i else float("nan"), where.get(name, (0, 0))[0], name))
    js = opt("--json")
    if js:
        json.dump(out, open(js, "w"), indent=1)


if __name__ == "__main__":
    main()
