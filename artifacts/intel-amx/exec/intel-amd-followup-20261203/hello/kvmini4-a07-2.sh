#!/bin/bash
# kvmini4-a07-2.sh - rate test with the lab copy kvmini4.rate on andoria-07 (started through start-a07-script.sh).
# Question: the Intel CPU needs about twice the time per visit for this program. Does the offset effect of the
# AMD CPU stay when the AMD CPU reads the K rows at a lower rate? The lab copy adds busy work in registers after
# every K row (argument 5, iterations per row; no memory access).
# 1. kvmini4 (unchanged), default pair (W at 64 against 1,088), 24 threads: reference of the day
# 2. kvmini4.rate, default pair, 24 threads (2 per third-level cache group), delay 0 8 16 32 64 128 256, then
#    the same list backwards (14 runs). Delay 0 is the control: it must repeat the result of kvmini4.
# 3. kvmini4.rate, default pair, 48 threads as 4 per cache group, delay 0 64 128 256
# 4. kvmini4 (unchanged), default pair, 24 threads again
# 20 runs, est. 1 minute. Pages of 1 GiB in use at one time: 3 (24 threads) and 6 (48 threads).
# The script does not run when a kvhello, kvmini or perf process of ours runs, or when its output file exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run2}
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
cp "$SRC/kvmini4" "$L/kvmini4"
cp "$SRC/kvmini4.rate" "$L/kvmini4.rate"

full() { # full <label> <program> <arguments>: one run, all output lines
  echo "== $1"; shift
  "$@" || echo "PROBLEM: exit $?"
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binary kvmini4 $(sha256sum "$L/kvmini4" | cut -c1-16), kvmini4.rate $(sha256sum "$L/kvmini4.rate" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free"
  full "kvmini4 reference at the start: default pair, 24 threads" "$L/kvmini4" $C24
  for d in 0 8 16 32 64 128 256 256 128 64 32 16 8 0; do
    full "rate 24 threads, delay $d" "$L/kvmini4.rate" $C24 64 1088 0 $d
  done
  for d in 0 64 128 256; do
    full "rate 48 threads (4 per cache group), delay $d" "$L/kvmini4.rate" $C48 64 1088 0 $d
  done
  full "kvmini4 reference at the end: default pair, 24 threads" "$L/kvmini4" $C24
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 20; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
