#!/bin/bash
# kvmini-a07-2.sh - second set of kvmini runs on andoria-07 (started through start-a07-script.sh).
# 1. kvmini (the clean program, final binary): default pair 3 runs, then 32 offsets of W, each against W at 1,600.
# 2. Lab builds of kvmini_var.c, default pair, 2 runs each:
#    v0 no change (must repeat kvmini); x1 read every line of W after the softmax step, rising; x3 the same, falling;
#    x2 flush every line of W after the softmax step; x4 read every line of S after it; x5 read 512 lines of a
#    private buffer in a mixed order after it (replaces the content of the first-level cache); v0 again.
# 3. kvmini.wrev (query row o writes row 15 - o of W): default pair 2 runs, then the 32 offsets.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini-run4}
BINS="kvmini kvmini.v0 kvmini.wrev kvmini.x1 kvmini.x2 kvmini.x3 kvmini.x4 kvmini.x5"
for b in $BINS; do cp "$SRC/$b" "$L/$b"; done
C24=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  for b in $BINS; do echo "binary $b $(sha256sum "$L/$b" | cut -c1-16)"; done
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  for i in 1 2 3; do echo "== kvmini run $i: default pair, 24 threads"; "$L/kvmini" $C24; done
  for w in $(seq 0 128 3968); do echo "== kvmini scan: W at $w against 1600"; "$L/kvmini" $C24 $w 1600 | tail -3; done
  for b in kvmini.v0 kvmini.x1 kvmini.x3 kvmini.x2 kvmini.x4 kvmini.x5 kvmini.v0; do
    for i in 1 2; do echo "== $b run $i: default pair, 24 threads"; "$L/$b" $C24 | tail -3; done
  done
  for i in 1 2; do echo "== kvmini.wrev run $i: default pair, 24 threads"; "$L/kvmini.wrev" $C24 | tail -3; done
  for w in $(seq 0 128 3968); do echo "== kvmini.wrev scan: W at $w against 1600"; "$L/kvmini.wrev" $C24 $w 1600 | tail -3; done
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ)" > "$OUT/$NAME.done"
