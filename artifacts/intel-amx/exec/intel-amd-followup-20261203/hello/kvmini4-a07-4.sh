#!/bin/bash
# kvmini4-a07-4.sh - the builds with 2 and 1 query rows (kvmini4.h2, kvmini4.h1, built by the worker intel-queue from
# kvmini4_heads.c with -DNHEADS=2 and 1) on andoria-07, as kvmini4-a07-3.sh did for 16, 8 and 4 query rows.
# 1. default pair (W at 64 against 1,088), 24 threads (2 per third-level cache group): h2, h1, two times
# 2. four offsets for h2 and h1: W at 0 512 768 2560, each against 1,088
# 3. default pair, 48 threads as 4 per cache group: h2, h1
# 14 runs, est. half a minute.
# The script does not run when a kvhello, kvmini or perf process of ours runs, or when its output file exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run4}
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
for n in 2 1; do cp "$SRC/kvmini4.h$n" "$L/kvmini4.h$n"; done

full() { # full <label> <program> <arguments>: one run, all output lines
  echo "== $1"; shift
  "$@" || echo "PROBLEM: exit $?"
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binaries $(for n in 2 1; do echo -n "kvmini4.h$n $(sha256sum "$L/kvmini4.h$n" | cut -c1-16) "; done)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free"
  for rep in 1 2; do
    for n in 2 1; do full "h$n default pair, 24 threads, run $rep" "$L/kvmini4.h$n" $C24; done
  done
  for n in 2 1; do
    for w in 0 512 768 2560; do
      full "h$n scan: W at $w against 1088, 24 threads" "$L/kvmini4.h$n" $C24 $w 1088
    done
  done
  for n in 2 1; do full "h$n default pair, 48 threads (4 per cache group)" "$L/kvmini4.h$n" $C48; done
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 14; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
