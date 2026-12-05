#!/bin/bash
# kvmini-a07-3.sh - decoy test of kvmini on andoria-07 (started through start-a07-script.sh).
# Lab builds of kvmini_dec.c: the softmax step is its own function (smx). A decoy pass runs the same function a
# second time in every visit, on the same S, scratch row and V rows, but writes its exp results into a decoy array W2.
#   f0 no decoy pass (must repeat the effect of kvmini, else the test says nothing)
#   aF decoy pass AFTER the real softmax step, W2 at 1,600 (fast place);  aS the same with W2 at 3,008 (slow place)
#   bF decoy pass BEFORE the real softmax step, W2 at 1,600;              bS the same with W2 at 3,008
# Every run compares the real W at 3,008 against 1,600 (default pair). 24 threads (2 per third-level cache group),
# then 36 threads (3 per group), because the decoy pass makes a visit about 45 % longer.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini-run5}
BINS="kvmini.f0 kvmini.aF kvmini.aS kvmini.bF kvmini.bS"
for b in $BINS; do cp "$SRC/$b" "$L/$b"; done
C24=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
C36=98-100,106-108,114-116,122-124,130-132,138-140,146-148,154-156,162-164,170-172,178-180,186-188
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  for b in $BINS; do echo "binary $b $(sha256sum "$L/$b" | cut -c1-16)"; done
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  for i in 1 2 3; do
    for b in kvmini.f0 kvmini.aF kvmini.aS kvmini.bF kvmini.bS; do
      echo "== $b run $i: default pair, 24 threads"; "$L/$b" $C24 | tail -3
    done
  done
  for i in 1 2; do
    for b in kvmini.f0 kvmini.aF kvmini.aS kvmini.bF kvmini.bS; do
      echo "== $b run $i: default pair, 36 threads"; "$L/$b" $C36 | tail -3
    done
  done
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ)" > "$OUT/$NAME.done"
