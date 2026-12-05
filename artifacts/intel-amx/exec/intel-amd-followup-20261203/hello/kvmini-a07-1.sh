#!/bin/bash
# kvmini-a07-1.sh - first runs of the short program kvmini on andoria-07 (started through start-a07-script.sh).
# Three runs of the default (W at 3,008 against 1,600, 24 threads as 2 per third-level cache group), a control with
# equal offsets, the prefetch request, and other thread counts.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini-run1}
cp "$SRC/kvmini" "$L/kvmini"
C24=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
C12=98,106,114,122,130,138,146,154,162,170,178,186
{
  echo "start $(date -u +%FT%TZ) host $(hostname) binary $(sha256sum "$L/kvmini" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  for i in 1 2 3; do echo "== run $i: default, 24 threads"; "$L/kvmini" $C24; done
  echo "== control: W at 1,600 on both sides, 24 threads"; "$L/kvmini" $C24 1600 1600
  echo "== prefetch request 8 rows ahead, 24 threads"; "$L/kvmini" $C24 3008 1600 8
  echo "== 1 thread"; "$L/kvmini" 98
  echo "== 12 threads (1 per group)"; "$L/kvmini" $C12
  echo "== 48 threads on 48 neighbour CPUs"; "$L/kvmini" 96-143
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ)" > "$OUT/$NAME.done"
