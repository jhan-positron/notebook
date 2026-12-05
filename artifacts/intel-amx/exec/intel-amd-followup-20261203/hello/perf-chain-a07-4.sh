#!/bin/bash
# perf-chain-a07-4.sh - counters of every hardware prefetcher class on kvhello (andoria-07), slow against fast.
# The same setting as counter chain 2 (level 3, far walk, exp results in W, 24 threads, S and Q at 2,304,
# W at 3,008 = slow and at 1,600 = fast). Chain 2 counted 4 of the 8 prefetcher classes. This chain counts all 8.
set -u
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
export BIN=$L/kvhello OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/perf
export CPUS=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
export T=24 MEM=file:/dev/hugepages/jhan-kvhello SETFMT="2304:2304:%s" EXTRA="-d 211 -x" LEVEL=3
TAG=c4 OFFS="3008 1600" REPS=800 bash $L/perf-kv-pf.sh
rm -f /dev/hugepages/jhan-kvhello
echo "chain end $(date -u +%FT%TZ)" > $OUT/perf-chain-4.done
