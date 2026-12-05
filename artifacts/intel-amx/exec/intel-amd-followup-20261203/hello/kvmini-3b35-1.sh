#!/bin/bash
# kvmini-3b35-1.sh - the short program kvmini on delphi-3b35 (Intel Xeon 6962P), on our CPUs 96 to 143.
# Run it only when no queue of ours runs there. It writes one text file to the results folder.
# The Intel socket has one third-level cache for all cores, so the thread sets are the first 12, 24, 36 and 48
# of our CPUs.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
NAME=${KVMINI_NAME:-kvmini-run1}
mkdir -p "$L" "$OUT"
cp "$SRC/kvmini" "$L/kvmini"
{
  echo "start $(date -u +%FT%TZ) host $(hostname) binary $(sha256sum "$L/kvmini" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  grep -E 'HugePages_(Total|Free)' /proc/meminfo | tr '\n' ' '; echo
  for i in 1 2 3; do echo "== run $i: default (W at 3,008 against 1,600), 24 threads on CPUs 96-119"; "$L/kvmini" 96-119; done
  echo "== control: W at 1,600 on both sides, 24 threads"; "$L/kvmini" 96-119 1600 1600
  echo "== prefetch request 8 rows ahead, 24 threads"; "$L/kvmini" 96-119 3008 1600 8
  echo "== 1 thread"; "$L/kvmini" 96
  echo "== 12 threads on CPUs 96-107"; "$L/kvmini" 96-107
  echo "== 36 threads on CPUs 96-131"; "$L/kvmini" 96-131
  for i in 1 2; do echo "== 48 threads on CPUs 96-143, run $i"; "$L/kvmini" 96-143; done
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ)" > "$OUT/$NAME.done"
