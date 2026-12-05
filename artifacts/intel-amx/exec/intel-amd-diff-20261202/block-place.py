#!/usr/bin/env python3
"""intel-amd-diff-20261202: the block times of probe build Y by the place of the block inside its page visit
(exploring read-out of stored runs, it decides nothing).

Words: tron = the inference program under test. Build Y = the newest probe build of tron with block timers. Page
visit = one call of the attention kernel for one KV page (64 key tokens). Block = 16 key tokens in a row inside the
dot-product loop of a visit, so a visit has 4 blocks (place 0 to 3). One block reads one memory page (4,096 bytes)
of K rows. Tick = one count of the CPU clock. Slow block = a block at or above the limit that test2-readout.py uses
for the same runs. Side A = the slow array offset (512), side B = the fast offset.

Usage: block-place.py <amd|intel> <cell> <base pass> <pairs> <limit class> [label]
  runs: <cell>__Y__p<base + 2k - 1> (side A) and p<base + 2k> (side B), k = 1 .. pairs
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("test2_readout", os.path.join(HERE, "test2-readout.py"))
T2 = importlib.util.module_from_spec(spec)
argv, sys.argv = sys.argv, ["test2-readout.py"]
spec.loader.exec_module(T2)
sys.argv = argv


def per_place(l2, cell, passes):
    cyc, cnt, hist = [0] * 4, [0] * 4, [[0] * 32 for _ in range(4)]
    for p in passes:
        d = T2.BT.read(l2, "%s__Y__p%d" % (cell, p), "decode_like", "_probe5")
        for b in range(4):
            cyc[b] += d["blk_cycles"][b]
            cnt[b] += d["blk_count"][b]
            for i in range(32):
                hist[b][i] += d["blk_hist_%d" % b][i]
    return cyc, cnt, hist


def main():
    if len(sys.argv) < 6:
        raise SystemExit(__doc__)
    machine, cell, base, n, lim = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    l2 = (os.path.join(T2.RES, "amd-mech-20261130", "andoria-b1a3", "l2") if machine == "amd"
          else os.path.join(T2.RES, "intel-amd-diff-20261202", "delphi-3b35", "l2"))
    A = per_place(l2, cell, [base + 2 * k - 1 for k in range(1, n + 1)])
    B = per_place(l2, cell, [base + 2 * k for k in range(1, n + 1)])
    print("%s CPU, cell %s, passes %d to %d%s: block times by the place of the block in its page visit (exploring)" % (
        machine, cell, base + 1, base + 2 * n, ", " + sys.argv[6] if len(sys.argv) > 6 else ""))
    print("  slow block: %d ticks or more" % (lim * T2.CLASS))
    print("  place    blocks of side A   mean A, ticks   mean B, ticks   A - B, ticks   A - B, %   slow A, %   slow B, %   A - B, points")
    for b in range(4):
        ma, mb = A[0][b] / A[1][b], B[0][b] / B[1][b]
        sa, sb = 100.0 * sum(A[2][b][lim:]) / sum(A[2][b]), 100.0 * sum(B[2][b][lim:]) / sum(B[2][b])
        print("  %5d  %18d  %14.1f  %14.1f  %+13.1f  %+9.2f  %10.2f  %10.2f  %+14.2f" % (b, A[1][b], ma, mb, ma - mb, 100.0 * (ma - mb) / mb, sa, sb, sa - sb))
    ta, tb = sum(A[0]) / sum(A[1]), sum(B[0]) / sum(B[1])
    print("  all    %18d  %14.1f  %14.1f  %+13.1f  %+9.2f" % (sum(A[1]), ta, tb, ta - tb, 100.0 * (ta - tb) / tb))


if __name__ == "__main__":
    main()
