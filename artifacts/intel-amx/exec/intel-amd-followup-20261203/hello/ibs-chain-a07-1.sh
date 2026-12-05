#!/bin/bash
# ibs-chain-a07-1.sh - IBS samples of kvhello on andoria-07: level 1 at 4 offsets, level 2 at 3 offsets, and
# level 3 with the far walk at 2 offsets (the level nearest to tron, which shows no slow setting).
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
export BIN=$L/kvhello OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/perf
export CPUS=96-143 T=48 MEM=file:/dev/hugepages/jhan-kvhello REPS=1500
TAG=i1 LEVEL=1 OFFS="512 2304 2816 3904" bash $L/ibs-kv.sh
TAG=i1 LEVEL=2 OFFS="512 2304 3776" bash $L/ibs-kv.sh
TAG=i1 LEVEL=3 OFFS="512 2304" EXTRA="-d 211" REPS=800 bash $L/ibs-kv.sh
echo "chain end $(date -u +%FT%TZ)" > $OUT/ibs-chain-1.done
