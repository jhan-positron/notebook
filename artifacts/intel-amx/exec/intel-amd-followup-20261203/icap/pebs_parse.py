#!/usr/bin/env python3
"""pebs_parse.py - read the text that "perf script" prints for load samples of an Intel CPU.

Words used here
  PEBS      precise event-based sampling of Intel CPUs: the CPU stores, for the sampled load, the address of the
            instruction, the address of the data, where the data came from, and latencies in clock cycles.
  data_src  the field of a sample that says where the data came from. perf prints it as a hex number and as text:
            |OP LOAD|LVL L1 hit|SNP None|TLB L1 or L2 hit|LCK No|BLK  N/A
            LVL = cache level (L1, LFB = fill buffer, L2, L3, RAM), TLB = result of the address translation
            ("L1 or L2 hit" = the second-level TLB was not missed, "L2 miss" = it was missed),
            BLK = the load was blocked by an earlier store (Data = the data could not be forwarded,
            Addr = a possible address conflict).
  weight    for the event mem-loads on this CPU: the cache latency of the load in clock cycles.
  ins_lat   the instruction latency in clock cycles: from the dispatch of the load to its completion.

The line that perf script prints with the field list
  -F comm,tid,cpu,period,event,ip,dso,dsoff,addr,weight,ins_lat,data_src
has this order (perf 6.8, function process_event of builtin-script.c):
  <comm> <tid> [<cpu>] <period> <event>: <data address> <data_src hex> |OP ..|LVL ..|SNP ..|TLB ..|LCK ..|BLK .. <weight> <ins_lat> <ip> (<file>+0x<offset>)
The parser also accepts a line without period, without event or without ins_lat.

As a module: samples(lines) yields one dict per sample line. bad lines are counted in the dict "stats".
As a program: pebs_parse.py --check FILE [--min N]   prints a summary and the first lines; FILE may be .gz or "-".
  Exit code 0 when at least N samples (default 1000) were read and less than 1 % of the lines were not understood.
"""
import gzip
import re
import sys

HEAD = re.compile(r"^(.*?)\s+(\d+)\s+\[(\d+)\]\s+(.*)$")
BLK_WORDS = ("N/A", "Data", "Addr")


def parse_line(line):
    """One line of perf script. Returns a dict, or None when the line is not a sample line of the known form."""
    m = HEAD.match(line)
    if not m or "|OP " not in m.group(4):
        return None
    rest = m.group(4)
    cut = rest.index("|OP ")
    pre = rest[:cut].split()
    parts = rest[cut + 1:].split("|")
    if len(parts) > 6 or not pre:
        return None
    s = {"comm": m.group(1).strip(), "tid": int(m.group(2)), "cpu": int(m.group(3)), "period": None, "event": None}
    # in front of the text of data_src: [period] [event:] [data address] <data_src hex>
    for i, tok in enumerate(pre):
        if tok.endswith(":"):
            s["event"] = tok[:-1]
            if i > 0 and pre[i - 1].isdigit():
                s["period"] = int(pre[i - 1])
            pre = pre[i + 1:]
            break
    else:
        if len(pre) == 3 and pre[0].isdigit():
            s["period"] = int(pre[0])
            pre = pre[1:]
    try:
        if len(pre) == 2:
            s["addr"], s["dsrc"] = int(pre[0], 16), int(pre[1], 16)
        elif len(pre) == 1:
            s["addr"], s["dsrc"] = 0, int(pre[0], 16)
        else:
            return None
    except ValueError:
        return None
    # perf cuts a long text of data_src (seen at 83 characters), so the last part can end early. The fields after
    # the text are read from the right end: (<file>+0x<offset>), the instruction address, then up to 3 numbers.
    tail = parts[-1].split()
    if len(tail) < 2 or not tail[-1].startswith("("):
        return None
    where = tail[-1]
    nums = []
    j = len(tail) - 3
    while j >= 0 and tail[j].isdigit() and len(nums) < 3:
        nums.insert(0, tail[j])
        j -= 1
    try:
        s["ip"] = int(tail[-2], 16)
    except ValueError:
        return None
    s["weight"] = int(nums[0]) if len(nums) > 0 else None
    s["ins_lat"] = int(nums[1]) if len(nums) > 1 else None
    s["retire_lat"] = int(nums[2]) if len(nums) > 2 else None
    parts[-1] = " ".join(tail[:j + 1])
    for name, text in zip(("OP", "LVL", "SNP", "TLB", "LCK"), parts[:5] + ["", "", "", "", ""]):
        s[name.lower()] = text[len(name) + 1:].strip() if text.startswith(name + " ") else "cut"
    if s["op"] == "cut":
        return None
    blk = "cut"
    if len(parts) == 6 and parts[5].startswith("BLK"):
        words = parts[5][3:].split()
        if all(w in BLK_WORDS for w in words):
            blk = " ".join(words) if words else "N/A"
    s["blk"] = blk
    w = where.strip("()")
    if "+0x" in w:
        dso, off = w.rsplit("+0x", 1)
        s["dso"], s["off"] = dso, off.lower()
    else:
        s["dso"], s["off"] = w, None
    return s


def samples(lines, stats=None):
    """Yield one dict per sample line. stats (a dict) gets the counts "lines", "samples", "bad" and up to 5 bad lines."""
    if stats is None:
        stats = {}
    stats.setdefault("lines", 0)
    stats.setdefault("samples", 0)
    stats.setdefault("bad", 0)
    stats.setdefault("bad_examples", [])
    for line in lines:
        if not line.strip():
            continue
        stats["lines"] += 1
        s = parse_line(line.rstrip("\n"))
        if s is None:
            stats["bad"] += 1
            if len(stats["bad_examples"]) < 5:
                stats["bad_examples"].append(line.rstrip("\n")[:300])
            continue
        stats["samples"] += 1
        yield s


def open_text(path):
    if path == "-":
        return sys.stdin
    if path.endswith(".gz"):
        return gzip.open(path, "rt", errors="replace")
    return open(path, errors="replace")


def main():
    argv = sys.argv[1:]
    if "--check" not in argv:
        print(__doc__)
        return 2
    path = argv[argv.index("--check") + 1]
    need = int(argv[argv.index("--min") + 1]) if "--min" in argv else 1000
    stats = {}
    events, ops, lvls, tlbs, blks, dsos = {}, {}, {}, {}, {}, {}
    with_addr = with_weight = with_inslat = with_period = 0
    first = []
    fh = open_text(path)
    for s in samples(fh, stats):
        if len(first) < 3:
            first.append(s)
        events[s["event"]] = events.get(s["event"], 0) + 1
        ops[s["op"]] = ops.get(s["op"], 0) + 1
        lvls[s["lvl"]] = lvls.get(s["lvl"], 0) + 1
        tlbs[s["tlb"]] = tlbs.get(s["tlb"], 0) + 1
        blks[s["blk"]] = blks.get(s["blk"], 0) + 1
        d = s["dso"].rsplit("/", 1)[-1]
        dsos[d] = dsos.get(d, 0) + 1
        with_addr += s["addr"] != 0
        with_weight += bool(s["weight"])
        with_inslat += bool(s["ins_lat"])
        with_period += s["period"] is not None

    def top(d, n=6):
        return ", ".join("%s=%d" % (k, v) for k, v in sorted(d.items(), key=lambda kv: -kv[1])[:n])
    print("samples %d of %d lines; lines not understood %d" % (stats["samples"], stats["lines"], stats["bad"]))
    print("events: %s" % top(events))
    print("with a data address %d, with a weight above 0 %d, with ins_lat above 0 %d, with a period %d" % (
        with_addr, with_weight, with_inslat, with_period))
    print("OP: %s" % top(ops))
    print("LVL: %s" % top(lvls, 8))
    print("TLB: %s" % top(tlbs))
    print("BLK: %s" % top(blks))
    print("files: %s" % top(dsos))
    for s in first:
        print("example: %s" % {k: (hex(v) if k in ("addr", "ip", "dsrc") and isinstance(v, int) else v) for k, v in s.items()})
    for b in stats["bad_examples"]:
        print("not understood: %s" % b)
    ok = stats["samples"] >= need and stats["bad"] * 100 < max(1, stats["lines"])
    print("PARSE-OK" if ok else "PARSE-FAILED (need %d samples and less than 1 %% lines not understood)" % need)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
