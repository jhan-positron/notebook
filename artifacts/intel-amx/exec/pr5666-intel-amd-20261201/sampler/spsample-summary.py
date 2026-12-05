#!/usr/bin/env python3
"""spsample-summary: where the stack pointer lies inside a function, read from the samples of spsample.

Words: spsample = the tool of this folder. It reads the registers rip (address of the current instruction), rsp
(the stack pointer: the address of the current stack frame) and fs_base (the thread pointer: the address of the
per-thread data block) of every thread of a program at chosen times. Reading = the registers of one thread at one
sample. File address = the address of a function as nm and objdump print it for the program file. Load base = the
difference between the address in the running process and the file address. A memory page has 4,096 bytes.

The script
  1. finds the load base of the program in every process of the maps file (written by spsample -m),
  2. keeps the readings whose rip lies inside a given function (--func LABEL=START:END, file addresses in hex,
     END is the first address after the function: START + size),
  3. prints for every label: the number of readings, samples and threads inside, the values of rsp modulo 4096
     with their counts, and for every array (--array NAME=BYTES, the frame byte at which the array starts: its
     address minus rsp) the values of (rsp + BYTES) modulo 4096,
  4. counts the readings that lie outside every given range (code of the C library, of the vdso, of another
     function of the program), and says in which mapped file they lie. Such readings are normal and are no error,
  5. prints the values of fs_base modulo 4096 over all threads, and two times per reading: "wait" = from the stop
     request until the tool saw the stop, and "held" = from then until the thread ran again. A thread stood still
     for at least the held time and for at most wait + held.
The table also holds the general registers of every reading (rax to r15). This script does not use them.

It fails (exit code 2) when the program file is not in the maps file, and (exit code 1) when a label has no
reading. The JSON file is written in both cases with "ok": false, so an old file is never left as the result.

Usage: spsample-summary.py --tsv OUT.tsv --maps OUT.maps.0 [MORE ...] --program PATH_AS_IN_THE_MAPS_FILE
           --func LABEL=START:END [--func ...] [--array NAME=BYTES ...] [--elf LOCAL_COPY] [--json FILE]
       --elf: a readable copy of the program file, when the path of the maps file does not exist on this machine.
              Without a readable file the script assumes a position-independent program and says so.
"""
import argparse
import bisect
import collections
import json
import os
import struct
import sys

PAGE = 4096
PT_LOAD, PF_X, ET_EXEC = 1, 1, 2


def fail(code, text, result=None, json_path=None):
    print("spsample-summary: FAILED: " + text, file=sys.stderr)
    if result is not None:
        result["ok"] = False
        result.setdefault("errors", []).append(text)
        if json_path:
            write_json(json_path, result)
    sys.exit(code)


def write_json(path, result):
    with open(path, "w") as f:
        json.dump(result, f, indent=1)
        f.write("\n")


def elf_segments(path):
    """(is the file position-independent, list of (file offset, file address, bytes in the file, flags))."""
    with open(path, "rb") as f:
        head = f.read(64)
        if len(head) < 64 or head[:4] != b"\x7fELF" or head[4] != 2 or head[5] != 1:
            raise ValueError("not a 64-bit little-endian ELF file")
        e_type, = struct.unpack_from("<H", head, 16)
        e_phoff, = struct.unpack_from("<Q", head, 32)
        e_phentsize, e_phnum = struct.unpack_from("<HH", head, 54)
        f.seek(e_phoff)
        table = f.read(e_phentsize * e_phnum)
    segs = []
    for i in range(e_phnum):
        p_type, p_flags, p_offset, p_vaddr, _, p_filesz = struct.unpack_from("<IIQQQQ", table, i * e_phentsize)
        if p_type == PT_LOAD:
            segs.append((p_offset, p_vaddr, p_filesz, p_flags))
    return e_type != ET_EXEC, segs


def read_maps(paths):
    """{pid or None: [(start, end, permissions, file offset, path)]}. spsample writes "# pid N" before each copy."""
    maps = collections.defaultdict(list)
    for path in paths:
        pid = None
        with open(path, errors="replace") as f:
            for line in f:
                if line.startswith("# pid "):
                    pid = int(line.split()[2])
                    continue
                p = line.rstrip("\n").split(None, 5)
                if len(p) < 5 or "-" not in p[0]:
                    continue
                start, end = (int(v, 16) for v in p[0].split("-"))
                entry = (start, end, p[1], int(p[2], 16), p[5] if len(p) > 5 else "")
                if entry not in maps[pid]:
                    maps[pid].append(entry)
    return maps


def load_base(entries, program, elf):
    """Load base of the program in one process, or None when the process does not map the file.

    The executable mapping gives the base when the ELF file can be read: the code segment of the file says which
    file address lies at the file offset of the mapping. Otherwise the mapping of file offset 0 gives it.
    """
    mine = [e for e in entries if e[4] == program]
    if not mine:
        return None, None
    if elf is None:
        zero = [e[0] for e in mine if e[3] == 0]
        if not zero:
            raise ValueError("no mapping of file offset 0")
        return min(zero), "the lowest mapping of file offset 0 (the ELF file was not read)"
    pie, segs = elf
    if not pie:
        return 0, "the file is not position-independent: run-time addresses are file addresses"
    bases = set()
    for start, _, perms, offset, _ in mine:
        if "x" not in perms:
            continue
        for p_offset, p_vaddr, p_filesz, p_flags in segs:
            if p_flags & PF_X and p_offset // PAGE * PAGE <= offset < p_offset + p_filesz:
                bases.add(start - (offset - p_offset // PAGE * PAGE) - p_vaddr // PAGE * PAGE)
    if len(bases) == 1:
        return bases.pop(), "the executable mapping and the code segment of the ELF file"
    if len(bases) > 1:
        raise ValueError("the executable mappings give %d different load bases" % len(bases))
    zero = [e[0] for e in mine if e[3] == 0]
    first = min(v for _, v, _, _ in segs) // PAGE * PAGE
    if not zero:
        raise ValueError("no executable mapping and no mapping of file offset 0")
    return min(zero) - first, "the lowest mapping of file offset 0 (no executable mapping names the file)"


def mapping_names(rows_outside, maps):
    """How many of the given readings lie in which mapped file, by the maps copy of their process."""
    index = {}
    for pid, entries in maps.items():
        ordered = sorted(entries)
        index[pid] = ([e[0] for e in ordered], ordered)
    names = collections.Counter()
    for row in rows_outside:
        starts, ordered = index.get(row[1]) or index.get(None) or ([], [])
        i = bisect.bisect_right(starts, row[3]) - 1
        if i >= 0 and row[3] < ordered[i][1]:
            names[os.path.basename(ordered[i][4]) or "(memory without a file)"] += 1
        else:
            names["(no mapping in the maps file)"] += 1
    return names


def counts(counter):
    return [{"value": v, "readings": n} for v, n in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))]


def plural(n, word):
    return "%d %s" % (n, word if n == 1 else word + "s")


def text_counts(rows, unit="reading"):
    return ", ".join("%d (%s)" % (r["value"], plural(r[unit + "s"], unit)) for r in rows) or "-"


def quantile(sorted_values, q):
    return sorted_values[min(len(sorted_values) - 1, int(q * len(sorted_values)))]


def times(rows):
    """Median, 95th percentile and maximum of the wait time and of the held time, in ns."""
    out = {}
    for key, col in (("wait_ns", 6), ("held_ns", 7)):
        v = sorted(r[col] for r in rows)
        out[key] = {"median": quantile(v, 0.5), "p95": quantile(v, 0.95), "max": v[-1]}
    return out


def text_times(t):
    return "wait for the stop: median %.1f us, 95th percentile %.1f us, max %.1f us; held: median %.1f us, 95th percentile %.1f us, max %.1f us" % (
        t["wait_ns"]["median"] / 1e3, t["wait_ns"]["p95"] / 1e3, t["wait_ns"]["max"] / 1e3,
        t["held_ns"]["median"] / 1e3, t["held_ns"]["p95"] / 1e3, t["held_ns"]["max"] / 1e3)


def main():
    ap = argparse.ArgumentParser(description="Stack pointer positions inside a function, from spsample output.")
    ap.add_argument("--tsv", required=True)
    ap.add_argument("--maps", required=True, nargs="+")
    ap.add_argument("--program", required=True, help="path of the program file as the maps file shows it")
    ap.add_argument("--func", required=True, action="append", metavar="LABEL=START:END")
    ap.add_argument("--array", action="append", default=[], metavar="NAME=BYTES")
    ap.add_argument("--elf", help="readable copy of the program file")
    ap.add_argument("--json")
    a = ap.parse_args()

    funcs = []
    for spec in a.func:
        try:
            label, rng = spec.split("=", 1)
            start, end = (int(v, 16) for v in rng.split(":"))
        except ValueError:
            ap.error("--func needs LABEL=START:END with hex addresses, got %r" % spec)
        if end <= start:
            ap.error("--func %s: END must be above START (END = START + size of the function, not the size)" % spec)
        funcs.append((label, start, end))
    arrays = []
    for spec in a.array:
        try:
            name, value = spec.split("=", 1)
            arrays.append((name, int(value, 0)))
        except ValueError:
            ap.error("--array needs NAME=BYTES, got %r" % spec)

    result = {"ok": True, "tsv": a.tsv, "maps": a.maps, "program": a.program, "errors": [], "labels": {}}
    elf, elf_path = None, a.elf or a.program
    try:
        elf = elf_segments(elf_path)
    except (OSError, ValueError) as e:
        if a.elf:
            fail(2, "cannot read the ELF file %s: %s" % (a.elf, e), result, a.json)
        print("note: %s is not readable here (%s). The script assumes a position-independent program whose first "
              "segment has the file address 0. Give --elf to check this." % (elf_path, e))
    result["elf_read"] = elf is not None

    maps = read_maps(a.maps)
    bases, how = {}, {}
    for pid, entries in maps.items():
        try:
            base, rule = load_base(entries, a.program, elf)
        except ValueError as e:
            fail(2, "process %s: %s" % (pid, e), result, a.json)
        if base is not None:
            bases[pid], how[pid] = base, rule
    if not bases:
        seen = sorted({e[4] for entries in maps.values() for e in entries if e[4].startswith("/")})
        same_name = [p for p in seen if os.path.basename(p) == os.path.basename(a.program)]
        fail(2, "the program file %s is not in the maps file %s. %s" % (
            a.program, " ".join(a.maps),
            ("A file of the same name is there: " + ", ".join(same_name)) if same_name else
            ("Files in the maps file: " + ", ".join(seen[:8]))), result, a.json)
    result["load_base"] = {str(pid): "0x%x" % b for pid, b in bases.items()}

    rows, skipped = [], collections.Counter()
    with open(a.tsv) as f:
        header = f.readline().rstrip("\n").split("\t")
        want = ["sample", "t_ns", "pid", "tid", "comm", "rip", "rsp", "fs_base", "wait_ns", "held_ns"]
        if header[:len(want)] != want:
            fail(2, "%s: the first line does not start with the columns of spsample (%s)" % (a.tsv, " ".join(want)), result, a.json)
        for n, line in enumerate(f, 2):
            p = line.rstrip("\n").split("\t")
            if len(p) != len(header):
                fail(2, "%s line %d: %d fields, the header has %d (a cut line?)" % (a.tsv, n, len(p), len(header)), result, a.json)
            rows.append((int(p[0]), int(p[2]), int(p[3]), int(p[5], 16), int(p[6], 16), int(p[7], 16), int(p[8]), int(p[9])))
    if not rows:
        fail(1, "%s has no reading" % a.tsv, result, a.json)

    threads = {(r[1], r[2]) for r in rows}
    result.update(readings=len(rows), samples=len({r[0] for r in rows}), threads=len(threads),
                  processes=len({r[1] for r in rows}), times=times(rows))
    print("program %s" % a.program)
    for pid in sorted(bases, key=str):
        print("   process %s: load base 0x%x, from %s" % (pid if pid is not None else "(no pid line)", bases[pid], how[pid]))
    print("readings %d (one thread at one sample), samples %d, threads %d, processes %d" % (
        len(rows), result["samples"], len(threads), result["processes"]))
    print("all readings: %s" % text_times(result["times"]))

    inside = {label: [] for label, _, _ in funcs}
    outside = []
    for row in rows:
        pid = row[1]
        base = bases.get(pid, bases.get(None))
        if base is None:
            skipped[pid] += 1
            continue
        addr = row[3] - base
        hit = False
        for label, start, end in funcs:
            if start <= addr < end:
                inside[label].append(row)
                hit = True
        if not hit:
            outside.append(row)
    if skipped:
        text = ", ".join("%d (%d readings)" % kv for kv in sorted(skipped.items()))
        result["processes_without_the_program"] = {str(k): v for k, v in skipped.items()}
        print("note: these processes do not map the program file, or have no copy in the maps file: %s" % text)

    for label, start, end in funcs:
        got = inside[label]
        lab = {"start": "0x%x" % start, "end": "0x%x" % end, "readings": len(got), "samples": len({r[0] for r in got}),
               "threads": len({(r[1], r[2]) for r in got}), "rsp_mod_4096": counts(collections.Counter(r[4] % PAGE for r in got)),
               "arrays": {}, "fs_base_mod_4096": []}
        by_thread = collections.defaultdict(set)
        for r in got:
            by_thread[r[4] % PAGE].add((r[1], r[2]))
        for c in lab["rsp_mod_4096"]:
            c["threads"] = len(by_thread[c["value"]])
        for name, nbytes in arrays:
            lab["arrays"][name] = {"frame_byte": nbytes, "offset_mod_4096": counts(collections.Counter((r[4] + nbytes) % PAGE for r in got))}
        fs = collections.Counter(fs_base % PAGE for _, _, fs_base in {(r[1], r[2], r[5]) for r in got})
        lab["fs_base_mod_4096"] = [{"value": v, "threads": n} for v, n in sorted(fs.items(), key=lambda kv: (-kv[1], kv[0]))]
        result["labels"][label] = lab
        print()
        print("%s (file addresses 0x%x to 0x%x): %d readings inside, in %d samples, from %d threads" % (
            label, start, end, lab["readings"], lab["samples"], lab["threads"]))
        if not got:
            continue
        lab["times"] = times(got)
        print("   %s" % text_times(lab["times"]))
        print("   rsp modulo 4096: %s" % ", ".join("%d (%s, %s)" % (c["value"], plural(c["readings"], "reading"),
                                                                  plural(c["threads"], "thread"))
                                                   for c in lab["rsp_mod_4096"]))
        for name, nbytes in arrays:
            print("   %s = rsp + %d, modulo 4096: %s" % (name, nbytes, text_counts(lab["arrays"][name]["offset_mod_4096"])))
        print("   fs_base modulo 4096 of these threads: %s" % text_counts(lab["fs_base_mod_4096"], "thread"))

    where = mapping_names(outside, maps)
    result["outside_every_range"] = {"readings": len(outside), "by_mapped_file": dict(where.most_common())}
    print()
    print("outside every range: %d of %d readings (code of a library, of the vdso, or other code of the program)" % (
        len(outside), len(rows)))
    if outside:
        print("   by mapped file: %s" % ", ".join("%s %d" % kv for kv in where.most_common(8)))

    fs_all = collections.Counter(fs_base % PAGE for _, _, fs_base in {(r[1], r[2], r[5]) for r in rows})
    result["fs_base_mod_4096_all_threads"] = [{"value": v, "threads": n} for v, n in sorted(fs_all.items(), key=lambda kv: (-kv[1], kv[0]))]
    print()
    print("fs_base modulo 4096 over all %d threads: %s" % (len(threads), text_counts(result["fs_base_mod_4096_all_threads"], "thread")))

    empty = [label for label, _, _ in funcs if not inside[label]]
    if empty:
        fail(1, "no reading lies inside: %s. Check the address range, the program path and the load base." % ", ".join(empty),
             result, a.json)
    if a.json:
        write_json(a.json, result)


if __name__ == "__main__":
    main()
