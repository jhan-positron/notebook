#!/usr/bin/env python3
"""Turn the raw sample dump of an AMD IBS capture into one line per sample (second version, 2026-12-03).

Words: IBS = instruction-based sampling of AMD CPUs. The CPU picks one operation and reports registers about it.
TLB = the table of the CPU that translates addresses. MAB = miss address buffer (a fill of a cache line in work).

This is a copy of exec/intel-amd-followup-20261203/hello/ibs_parse.py (tested on andoria-07 with perf 6.8.12) with
these additions:
  - the file offset of the instruction inside the rinzler program. It comes from the text mapping of the process
    (--map: the "r-xp" line of /proc/<pid>/maps for the rinzler file). When the dump also holds the normal output
    line of perf script with "(<file>+0x<offset>)", the script compares the two offsets and counts the differences.
  - more fields: page size bits of the TLB hit, software prefetch bit, data source, physical address.
  - the fields come from the bits of the raw register values. For the first CHECK samples the script also reads the
    numbers that perf prints, and counts the differences. This tests the bit layout on real data.
  - the header line of a sample may carry the CPU and the time, only one of the two, or none.
  - a summary on stderr. Its first line is "samples <N>".

Input (stdin): the text of `perf script -D [-F comm,tid,cpu,ip,dso,dsoff,addr] -i FILE`, where FILE was recorded
with `perf record -e ibs_op/cnt_ctl=<0|1>/ -c <count> -R -d -T --sample-cpu`.

Output (stdout), tab separated, one line per sample:
  tid     thread id
  cpu     CPU of the sample (- when the dump does not give it)
  ip      address of the instruction (IbsOpRip; 0 when the CPU marked it invalid)
  off     file offset of the instruction inside the program of --map, hexadecimal (- for any other code)
  comp    CompToRetCtr: cycles from the completion of the operation to its retirement
  tag     TagToRetCtr: cycles from the tagging of the operation to its retirement
  ld st   1 for a load, 1 for a store
  l1tlb   1 = the access missed the first-level data TLB        l2tlb  1 = it also missed the second-level TLB
  h2m h1g     the first-level TLB entry was for a 2 MiB page / for a 1 GiB page
  l2h2m l2h1g the second-level TLB entry was for a 2 MiB page / for a 1 GiB page
  dcmiss  1 = the access missed the first-level data cache      l2miss 1 = it also missed the second-level cache
  nomab   1 = the miss found a fill of the same line in work (no new MAB entry)
  swpf    1 = the operation is a software prefetch
  open    fills in work at the time of the miss (OpDcMissOpenMemReqs)
  lat     DcMissLat: cycles from the miss to the arrival of the data (loads only)
  tlblat  TlbRefillLat: cycles of the refill of the first-level TLB
  width   bytes of the access
  dsrc    DataSrc of IbsOpData2 (valid for a load that missed the second-level cache): 1 = cache of the same core
          complex, 2 = cache of another core complex on the same NUMA node, 3 = memory, 5 = cache on the other NUMA
          node, 7 = input-output memory
  rmt     RmtNode of IbsOpData2: 1 = the data came from the other NUMA node
  d2 d3   raw values of IbsOpData2 and IbsOpData3
  addr    data address (0 when not valid)                       phys   physical data address (0 when not valid)

usage: perf script -D ... | ibs_parse2.py [--map FILE] [--check N] >list.tsv 2>summary.txt
"""
import re
import sys

CHECK_DEFAULT = 20000
WIDTH_BYTES = (0, 1, 2, 4, 8, 16, 32, 64)

# name printed by perf -> (column, shift, mask) inside IbsOpData3
D3 = (("LdOp", "ld", 0, 1), ("StOp", "st", 1, 1), ("DcL1TlbMiss", "l1tlb", 2, 1), ("DcL2TlbMiss", "l2tlb", 3, 1),
      ("DcL1TlbHit2M", "h2m", 4, 1), ("DcL1TlbHit1G", "h1g", 5, 1), ("DcL2TlbHit2M", "l2h2m", 6, 1),
      ("DcMiss", "dcmiss", 7, 1), ("DcMissNoMabAlloc", "nomab", 16, 1), ("DcLinAddrValid", "linvalid", 17, 1),
      ("DcPhyAddrValid", "phyvalid", 18, 1), ("DcL2TlbHit1G", "l2h1g", 19, 1), ("L2Miss", "l2miss", 20, 1),
      ("SwPf", "swpf", 21, 1), ("OpMemWidth", "width", 22, 0xf), ("OpDcMissOpenMemReqs", "open", 26, 0x3f),
      ("DcMissLat", "lat", 32, 0xffff), ("TlbRefillLat", "tlblat", 48, 0xffff))
RX3 = {name: re.compile(r"\b%s\s+(\d+)" % name) for name, _, _, _ in D3}
RXD = re.compile(r"CompToRetCtr\s+(\d+)\s+TagToRetCtr\s+(\d+)")
# "<cpu> <time> 0x<offset> [0x<size>]: PERF_RECORD_SAMPLE(IP, 0x<misc>): <pid>/<tid>: ..."; cpu and time are optional
RXS = re.compile(r"^(?:(\d+) )?(?:(\d+) )?0x[0-9a-f]+ \[0x[0-9a-f]+\]: PERF_RECORD_SAMPLE\(IP, 0x[0-9a-f]+\): (\d+)/(\d+): ")
RXN = re.compile(r"\(([^()\s]+)\+0x([0-9a-f]+)\)")
RXL = re.compile(r"\blost (\d+)")
COLS = ("tid", "cpu", "ip", "off", "comp", "tag", "ld", "st", "l1tlb", "l2tlb", "h2m", "h1g", "l2h2m", "l2h1g", "dcmiss",
        "l2miss", "nomab", "swpf", "open", "lat", "tlblat", "width", "dsrc", "rmt", "d2", "d3", "addr", "phys")


def read_map(path):
    """The text mappings of the program: list of (start, end, file offset of start, file name)."""
    out = []
    if not path:
        return out
    try:
        for line in open(path):
            f = line.split()
            if len(f) >= 6 and "x" in f[1]:
                lo, hi = (int(x, 16) for x in f[0].split("-"))
                out.append((lo, hi, int(f[2], 16), f[5].rsplit("/", 1)[-1]))
    except OSError:
        pass
    return out


def main():
    argv = sys.argv[1:]
    maps = read_map(argv[argv.index("--map") + 1] if "--map" in argv else None)
    check = int(argv[argv.index("--check") + 1]) if "--check" in argv else CHECK_DEFAULT
    out = sys.stdout
    out.write("\t".join(COLS) + "\n")
    n = n_rinzler = n_kernel = n_other = n_noip = lost = lost_n = 0
    bad = {}           # field -> differences between the bits and the printed number
    unprinted = {}     # field -> samples where perf printed no such number
    checked = 0
    off_same = off_diff = 0
    tmin = tmax = None
    cur = None         # registers of the sample that is being read
    pend = None        # finished sample that waits for the normal output line: [fields, offset, file name]

    def flush():
        nonlocal pend
        if pend is not None:
            out.write("\t".join(pend[0]) + "\n")
            pend = None

    for line in sys.stdin:
        c = line[:1]
        if c == ".":                       # hexadecimal dump of the event
            continue
        if c == "i":
            if line.startswith("ibs_op_ctl:"):
                flush()
                cur = {"ip": "0", "d1": 0, "d2": 0, "d3": 0, "addr": "0", "phys": "0", "t1": "", "t3": ""}
            elif cur is None:
                continue
            elif line.startswith("ibs_op_data:"):
                cur["d1"] = int(line.split()[1], 16)
                cur["t1"] = line
            elif line.startswith("ibs_op_data2:"):
                cur["d2"] = int(line.split()[1], 16)
            elif line.startswith("ibs_op_data3:"):
                cur["d3"] = int(line.split()[1], 16)
                cur["t3"] = line
            continue
        if c == "I":
            if cur is not None:
                if line.startswith("IbsOpRip:"):
                    cur["ip"] = line.split()[1]
                elif line.startswith("IbsDCLinAd:"):
                    cur["addr"] = line.split()[1]
                elif line.startswith("IbsDCPhysAd:"):
                    cur["phys"] = line.split()[1]
            continue
        if cur is not None and "PERF_RECORD_SAMPLE" in line:
            m = RXS.match(line)
            if m:
                a, b = m.group(1), m.group(2)
                if a is not None and b is not None:
                    cpu, t = a, int(b)
                elif a is not None:        # one number: a CPU number is small, a time is large
                    cpu, t = (a, None) if int(a) < 100000 else ("-", int(a))
                else:
                    cpu, t = "-", None
                if t is not None:
                    tmin = t if tmin is None or t < tmin else tmin
                    tmax = t if tmax is None or t > tmax else tmax
                d1, d2, d3 = cur["d1"], cur["d2"], cur["d3"]
                v = {col: (d3 >> sh) & mask for _, col, sh, mask in D3}
                v["width"] = WIDTH_BYTES[v["width"]] if v["width"] < len(WIDTH_BYTES) else -v["width"]
                comp, tag = d1 & 0xffff, (d1 >> 16) & 0xffff
                if checked < check:
                    checked += 1
                    mm = RXD.search(cur["t1"])
                    if mm:
                        if int(mm.group(1)) != comp:
                            bad["CompToRetCtr"] = bad.get("CompToRetCtr", 0) + 1
                        if int(mm.group(2)) != tag:
                            bad["TagToRetCtr"] = bad.get("TagToRetCtr", 0) + 1
                    else:
                        unprinted["CompToRetCtr"] = unprinted.get("CompToRetCtr", 0) + 1
                    for name, col, _, _ in D3:
                        mm = RX3[name].search(cur["t3"])
                        if not mm:
                            unprinted[name] = unprinted.get(name, 0) + 1
                        elif int(mm.group(1)) != v[col]:
                            bad[name] = bad.get(name, 0) + 1
                ip = cur["ip"]
                ipn = int(ip, 16)
                off = "-"
                oname = None
                if ipn == 0:
                    n_noip += 1
                elif ipn >> 47:
                    n_kernel += 1
                else:
                    for lo, hi, pgoff, name in maps:
                        if lo <= ipn < hi:
                            off = "%x" % (ipn - lo + pgoff)
                            oname = name
                            break
                    if off == "-":
                        n_other += 1
                    else:
                        n_rinzler += 1
                dsrc = (((d2 >> 6) & 3) << 3) | (d2 & 7)
                fields = (m.group(4), cpu, ip, off, str(comp), str(tag), str(v["ld"]), str(v["st"]), str(v["l1tlb"]),
                          str(v["l2tlb"]), str(v["h2m"]), str(v["h1g"]), str(v["l2h2m"]), str(v["l2h1g"]), str(v["dcmiss"]),
                          str(v["l2miss"]), str(v["nomab"]), str(v["swpf"]), str(v["open"]), str(v["lat"]),
                          str(v["tlblat"]), str(v["width"]), str(dsrc), str((d2 >> 4) & 1), "%x" % d2, "%x" % d3,
                          cur["addr"] if v["linvalid"] else "0", cur["phys"] if v["phyvalid"] else "0")
                n += 1
                pend = [fields, off, oname]
            cur = None
            continue
        if "PERF_RECORD_LOST" in line:
            lost += 1
            mm = RXL.search(line)
            if mm:
                lost_n += int(mm.group(1))
            continue
        if pend is not None:
            # The normal output line of perf script follows the lines " . data_src:", " ... thread:" and " ...... dso:".
            if c == " " and line.lstrip().startswith("."):
                continue
            if not line.strip():
                continue
            if pend[1] != "-":
                mm = RXN.search(line)
                if mm and mm.group(1).rsplit("/", 1)[-1] == pend[2]:
                    if mm.group(2) == pend[1]:
                        off_same += 1
                    else:
                        off_diff += 1
            flush()
    flush()
    err = sys.stderr
    err.write("samples %d\n" % n)
    err.write("code: program of --map %d, kernel %d, other user code %d, no valid address %d\n" % (n_rinzler, n_kernel, n_other, n_noip))
    err.write("lost-record lines %d, lost samples by these lines %d\n" % (lost, lost_n))
    if tmin is not None:
        err.write("sample times %d to %d ns (%.3f s)\n" % (tmin, tmax, (tmax - tmin) / 1e9))
    else:
        err.write("sample times: not in the dump\n")
    err.write("layout check on %d samples: differences %s, not printed %s\n" % (
        checked, dict(sorted(bad.items())) or "none", dict(sorted(unprinted.items())) or "none"))
    err.write("file offset from the mapping against the output line of perf script: equal %d, different %d\n" % (off_same, off_diff))
    return 0


if __name__ == "__main__":
    sys.exit(main())
