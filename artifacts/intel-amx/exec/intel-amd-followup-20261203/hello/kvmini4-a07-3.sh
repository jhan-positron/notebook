#!/bin/bash
# kvmini4-a07-3.sh - fewer query rows: lab copies kvmini4.h16, kvmini4.h8, kvmini4.h4 (kvmini4_heads.c built with
# -DNHEADS=16, 8, 4) on andoria-07 (started through start-a07-script.sh).
# Purpose: with fewer query rows the row loop reads the K rows at a higher rate. The Intel CPU needs about twice
# the time per visit, so the Intel CPU with 8 query rows reads the K rows at about the rate of the AMD CPU with 16.
# This script checks on the AMD CPU that the offset effect is still there with 8 and 4 query rows. If it is not,
# these builds cannot test the Intel CPU.
# 1. default pair (W at 64 against 1,088), 24 threads (2 per third-level cache group): h16, h8, h4, two times
# 2. short scan for h8 and h4: W at 0 128 256 512 640 768 1600 2304 2560 2688 3200 3968, each against 1,088
# 3. default pair, 48 threads as 4 per cache group: h16, h8, h4
# 33 runs, est. 1 minute. Pages of 1 GiB in use at one time: 3 (24 threads) and 6 (48 threads).
# The script does not run when a kvhello, kvmini or perf process of ours runs, or when its output file exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run3}
C24=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187
C48=98-101,106-109,114-117,122-125,130-133,138-141,146-149,154-157,162-165,170-173,178-181,186-189
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini or perf processes of ours; output file $NAME.txt $have" |
    tee "$OUT/$NAME.not-run"
  exit 3
fi
for n in 16 8 4; do cp "$SRC/kvmini4.h$n" "$L/kvmini4.h$n"; done

full() { # full <label> <program> <arguments>: one run, all output lines
  echo "== $1"; shift
  "$@" || echo "PROBLEM: exit $?"
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binaries $(for n in 16 8 4; do echo -n "kvmini4.h$n $(sha256sum "$L/kvmini4.h$n" | cut -c1-16) "; done)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free"
  for rep in 1 2; do
    for n in 16 8 4; do full "h$n default pair, 24 threads, run $rep" "$L/kvmini4.h$n" $C24; done
  done
  for n in 8 4; do
    for w in 0 128 256 512 640 768 1600 2304 2560 2688 3200 3968; do
      full "h$n scan: W at $w against 1088, 24 threads" "$L/kvmini4.h$n" $C24 $w 1088
    done
  done
  for n in 16 8 4; do full "h$n default pair, 48 threads (4 per cache group)" "$L/kvmini4.h$n" $C48; done
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 33; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
