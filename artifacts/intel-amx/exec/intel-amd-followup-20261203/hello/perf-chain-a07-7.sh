#!/bin/bash
# perf-chain-a07-7.sh - CPU counters of kvhello LEVEL 4 (binary kvhello.h4) on andoria-07 in the LARGE form of the
# effect, and in the same layout without the stream load. Layout as perf-chain-a07-6.sh: 12 lab threads in half A
# (CPUs 96-143, 2 per third-level cache group); the stream load is the memory read test membw on 4 other cores of
# each of these cache groups (24 threads, a separate process, so the counters count the lab program only).
# Setting: far walk, exp results in W, S and Q at 2,304, W at 64 (slow) and at 1,088 (fast).
#   c7a  the 9 counter groups of perf-kv.sh with the stream load (cycles, fills by source, TLB, stalls)
#   p7a  the 8 counter groups of perf-kv-pf.sh with the stream load (prefetch requests by prefetcher class)
#   c7n, p7n  the same without the stream load (12 lab threads alone: no time effect in run6)
# Each group runs at both offsets in two passes (slow, fast, then fast, slow). 100 batches per run.
# est. 8 minutes. Pages of 1 GiB: 2 (a file in /dev/hugepages, removed at the end).
set -u
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
export BIN=$L/h4/kvhello OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/perf
export CPUS=98-99,106-107,114-115,122-123,130-131,138-139
export T=12 MEM=file:/dev/hugepages/jhan-kvhello SETFMT="2304:2304:%s" EXTRA="-d 211 -x" LEVEL=4 REPS=100
MEMBW=/var/tmp/jhan/amd-regress-20261127/membw
AX=100-103,108-111,116-119,124-127,132-135,140-143
echo "binary $(sha256sum "$BIN" | cut -c1-16) membw $(sha256sum "$MEMBW" | cut -c1-16) start $(date -u +%FT%TZ) load $(cut -d' ' -f1-3 /proc/loadavg)" > $OUT/perf-chain-7.start
"$MEMBW" 900 48 "$AX" > /dev/null 2>&1 &
mp=$!
sleep 1.5
TAG=c7a OFFS="64 1088" bash $L/perf-kv.sh
TAG=p7a OFFS="64 1088" bash $L/perf-kv-pf.sh
if kill -0 "$mp" 2>/dev/null; then echo "stream load alive at the end of the loaded part $(date -u +%FT%TZ)" >> $OUT/perf-chain-7.start
else echo "PROBLEM: the stream load ended before the end of the loaded part $(date -u +%FT%TZ)" >> $OUT/perf-chain-7.start; fi
kill "$mp" 2>/dev/null; wait "$mp" 2>/dev/null
sleep 2
TAG=c7n OFFS="64 1088" bash $L/perf-kv.sh
TAG=p7n OFFS="64 1088" bash $L/perf-kv-pf.sh
rm -f /dev/hugepages/jhan-kvhello
echo "chain end $(date -u +%FT%TZ) load $(cut -d' ' -f1-3 /proc/loadavg)" > $OUT/perf-chain-7.done
