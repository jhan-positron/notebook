#!/bin/bash
# perf-chain-a07-1.sh - counters on kvhello on andoria-07: level 1 at 4 offsets, then level 2 at 3 offsets.
# Level 1: 512 = slow, 2304 = near the median, 2816 = fast (does not move with the K rows), 3904 = fast (moves with them).
# Level 2: 512 and 3776 = slow, 2304 = fast.
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
export BIN=$L/kvhello OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/perf
export CPUS=96-143 T=48 MEM=file:/dev/hugepages/jhan-kvhello REPS=1000
TAG=c1 LEVEL=1 OFFS="512 2304 2816 3904" bash $L/perf-kv.sh
TAG=c1 LEVEL=2 OFFS="512 2304 3776" bash $L/perf-kv.sh
echo "chain end $(date -u +%FT%TZ)" > $OUT/perf-chain-1.done
