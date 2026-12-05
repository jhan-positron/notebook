#!/bin/bash
# perf-chain-a07-5.sh - counters and IBS load samples on kvhello LEVEL 4 (binary kvhello.h4) on andoria-07.
# Level 4 follows tron's own offset curve (chain 4). Setting: far walk, exp results in W, 24 threads (2 per
# third-level cache group), S and Q at 2,304, W at 64 (slow, +6.1 % in chain 4) and at 1,088 (fast, -0.9 %).
#   c5   the 9 counter groups of perf-kv.sh       c5p  every hardware prefetcher class (perf-kv-pf.sh)
#   i5a, i5b  IBS samples in the order slow, fast, fast, slow
set -u
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
export BIN=$L/h4/kvhello OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/perf
export CPUS=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
export T=24 MEM=file:/dev/hugepages/jhan-kvhello SETFMT="2304:2304:%s" EXTRA="-d 211 -x" LEVEL=4
echo "binary $(sha256sum "$BIN" | cut -c1-16) start $(date -u +%FT%TZ)" > $OUT/perf-chain-5.start
TAG=i5a OFFS="64 1088" REPS=3000 PERIOD=2000000 bash $L/ibs-kv.sh
TAG=i5b OFFS="1088 64" REPS=3000 PERIOD=2000000 bash $L/ibs-kv.sh
TAG=c5 OFFS="64 1088" REPS=800 bash $L/perf-kv.sh
TAG=c5p OFFS="64 1088" REPS=800 bash $L/perf-kv-pf.sh
rm -f /dev/hugepages/jhan-kvhello
echo "chain end $(date -u +%FT%TZ)" > $OUT/perf-chain-5.done
