#!/bin/bash
# perf-chain-a07-2.sh - counters and IBS samples on kvhello at the 24-thread lead of chain 3d (andoria-07).
# Level 3, far walk, exp results in their own array W. S and Q stay at 2,304. W at 3,008 (slow) and at 1,600 (fast).
# 24 threads: 2 in each third-level cache group of socket 1.
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
export BIN=$L/kvhello OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/perf
export CPUS=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
export T=24 MEM=file:/dev/hugepages/jhan-kvhello SETFMT="2304:2304:%s" EXTRA="-d 211 -x" LEVEL=3
TAG=c2 OFFS="3008 1600" REPS=800 bash $L/perf-kv.sh
# samples in the order slow, fast, fast, slow
TAG=i2a OFFS="3008 1600" REPS=3000 PERIOD=2000000 bash $L/ibs-kv.sh
TAG=i2b OFFS="1600 3008" REPS=3000 PERIOD=2000000 bash $L/ibs-kv.sh
echo "chain end $(date -u +%FT%TZ)" > $OUT/perf-chain-2.done
