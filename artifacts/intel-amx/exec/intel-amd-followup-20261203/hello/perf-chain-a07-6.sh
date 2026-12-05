#!/bin/bash
# perf-chain-a07-6.sh - IBS load samples of kvhello LEVEL 4 (binary kvhello.h4) on andoria-07 in the LARGE form of
# the effect: 12 lab threads in half A (CPUs 96-143, 2 per third-level cache group) with 24 threads of the memory
# read test membw on 4 other cores of each of these cache groups. In kvmini4 (the short form of level 4) this
# layout gives W at 64 against 1,088 = +145 to +150 % of the visit (run8), control -0.44 %.
# Setting: far walk, exp results in W, S and Q at 2,304, W at 64 (slow) and at 1,088 (fast).
#   i6a, i6b  IBS samples in the order slow, fast, fast, slow, with the stream load
#   i6n       the same two settings without the stream load (12 lab threads alone: no effect in run6)
# est. 2 minutes. Pages of 1 GiB: 2 (a file in /dev/hugepages, removed at the end).
set -u
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
export BIN=$L/h4/kvhello OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/perf
export CPUS=98-99,106-107,114-115,122-123,130-131,138-139
export T=12 MEM=file:/dev/hugepages/jhan-kvhello SETFMT="2304:2304:%s" EXTRA="-d 211 -x" LEVEL=4
export MEMBW=/var/tmp/jhan/amd-regress-20261127/membw
AX=100-103,108-111,116-119,124-127,132-135,140-143
echo "binary $(sha256sum "$BIN" | cut -c1-16) membw $(sha256sum "$MEMBW" | cut -c1-16) start $(date -u +%FT%TZ) load $(cut -d' ' -f1-3 /proc/loadavg)" > $OUT/perf-chain-6.start
STREAM=$AX TAG=i6a OFFS="64 1088" REPS=300 PERIOD=250000 bash $L/ibs-kv-load.sh
STREAM=$AX TAG=i6b OFFS="1088 64" REPS=300 PERIOD=250000 bash $L/ibs-kv-load.sh
STREAM= TAG=i6n OFFS="64 1088" REPS=300 PERIOD=250000 bash $L/ibs-kv-load.sh
rm -f /dev/hugepages/jhan-kvhello
echo "chain end $(date -u +%FT%TZ) load $(cut -d' ' -f1-3 /proc/loadavg)" > $OUT/perf-chain-6.done
