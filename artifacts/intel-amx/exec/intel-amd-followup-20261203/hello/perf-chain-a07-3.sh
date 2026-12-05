#!/bin/bash
# perf-chain-a07-3.sh - positive control for the TLB read-out of the IBS samples (started through start-a07-script.sh).
# The same kvhello setting as sample chain 2 (level 3, far walk, exp results in W, 24 threads, S and Q at 2,304,
# W at 3,008), but with the K and V rows on 4 KiB pages. With 4 KiB pages every new K page needs a new page
# translation, so the samples of the K-row loads must show TLB misses. If they show none, the TLB columns of the
# read-out are wrong.
set -u
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
export BIN=$L/kvhello OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/perf
export CPUS=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
export T=24 MEM=4k SETFMT="2304:2304:%s" EXTRA="-d 211 -x" LEVEL=3
TAG=i3k OFFS="3008" REPS=3000 PERIOD=2000000 bash $L/ibs-kv.sh
echo "chain end $(date -u +%FT%TZ)" > $OUT/perf-chain-3.done
