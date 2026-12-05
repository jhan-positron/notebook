#!/usr/bin/env python3
"""Turn the raw sample dump of an AMD IBS capture into one line per sample.

Input (stdin): the text of `perf script -D -i FILE`, where FILE was recorded with `perf record -e ibs_op// -R -d`.
IBS (instruction-based sampling) tags one micro-operation per period and stores registers that describe it.
Output (stdout), tab separated, one line per sample:
  tid cpu ip comp tag ld st l1tlb l2tlb dcmiss l2miss nomab open lat tlblat width d2 d3 addr
  comp, tag  CompToRetCtr and TagToRetCtr: cycles from the end of execution / from the tag to the retirement
  ld, st     the operation is a load / a store
  l1tlb, l2tlb  the data address missed the first-level / the second-level data TLB
  dcmiss, l2miss  the access missed the first-level data cache / the second-level cache
  nomab      DcMissNoMabAlloc: the miss found a fill of the same line in work already
  open       OpDcMissOpenMemReqs: fills in work at the time of this miss
  lat        DcMissLat: cycles from the miss to the arrival of the data
  tlblat     TlbRefillLat: cycles of the TLB refill
  width      bytes of the access
  d2, d3     raw registers IbsOpData2 and IbsOpData3 (hex), for fields that perf does not print
  addr       linear data address (hex), 0 when not valid
"""
import re
import sys

F3 = ("LdOp", "StOp", "DcL1TlbMiss", "DcL2TlbMiss", "DcMiss", "L2Miss", "DcMissNoMabAlloc", "OpDcMissOpenMemReqs",
      "DcMissLat", "TlbRefillLat", "OpMemWidth", "DcLinAddrValid")
RX3 = {k: re.compile(r"\b%s\s+(\d+)" % k) for k in F3}
RXD = re.compile(r"CompToRetCtr\s+(\d+)\s+TagToRetCtr\s+(\d+)")
RXS = re.compile(r"^(\d+) \d+ 0x[0-9a-f]+ \[0x[0-9a-f]+\]: PERF_RECORD_SAMPLE\(IP, 0x[0-9a-f]+\): (\d+)/(\d+): ")


def main():
    cur = None
    out = sys.stdout
    out.write("tid\tcpu\tip\tcomp\ttag\tld\tst\tl1tlb\tl2tlb\tdcmiss\tl2miss\tnomab\topen\tlat\ttlblat\twidth\td2\td3\taddr\n")
    for line in sys.stdin:
        c = line[:3]
        if c == "ibs":
            if line.startswith("ibs_op_ctl:"):
                cur = {"ip": "0", "comp": "0", "tag": "0", "d2": "0", "d3": "0", "addr": "0"}
            elif cur is None:
                continue
            elif line.startswith("ibs_op_data:"):
                m = RXD.search(line)
                if m:
                    cur["comp"], cur["tag"] = m.group(1), m.group(2)
            elif line.startswith("ibs_op_data2:"):
                cur["d2"] = line.split()[1]
            elif line.startswith("ibs_op_data3:"):
                cur["d3"] = line.split()[1]
                for k, rx in RX3.items():
                    m = rx.search(line)
                    cur[k] = m.group(1) if m else "0"
        elif c == "Ibs" and cur is not None:
            if line.startswith("IbsOpRip:"):
                cur["ip"] = line.split()[1]
            elif line.startswith("IbsDCLinAd:"):
                cur["addr"] = line.split()[1]
        elif cur is not None and "PERF_RECORD_SAMPLE" in line:
            m = RXS.match(line)
            if m and "d3" in cur and "LdOp" in cur:
                addr = cur["addr"] if cur.get("DcLinAddrValid") == "1" else "0"
                out.write("\t".join((m.group(3), m.group(1), cur["ip"], cur["comp"], cur["tag"], cur["LdOp"], cur["StOp"],
                                     cur["DcL1TlbMiss"], cur["DcL2TlbMiss"], cur["DcMiss"], cur["L2Miss"],
                                     cur["DcMissNoMabAlloc"], cur["OpDcMissOpenMemReqs"], cur["DcMissLat"],
                                     cur["TlbRefillLat"], cur["OpMemWidth"], cur["d2"], cur["d3"], addr)) + "\n")
            cur = None


if __name__ == "__main__":
    main()
