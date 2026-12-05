#!/bin/bash
# kvmini4-a07-10.sh - run10 on andoria-07: the single program with a CLEAN FRAME (kvmini4.load2 = kvmini4.load with
# the record of every thread on two cache lines of its own; the compiled batch function is equal, 570 instructions).
# Why: a reviewer of the code found that the 72-byte thread records of kvmini4 and its lab copies share cache lines,
# so the store of one thread's block position hits a line that the next thread reads in every visit. This cannot
# depend on the place of W, but the program to show must be free of it. The run repeats the main steps of run9 and
# of run6 with both frames in one block.
# 14 runs, est. 1 minute. Pages of 1 GiB: at most 3 (anonymous).
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run10}
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB
lab() { # lab <first cache group> <number of groups> <first CPU of group 0>: 2 lab CPUs per group
  local out="" g b
  for g in $(seq "$1" $(( $1 + $2 - 1 ))); do b=$(( $3 + 8 * g )); out="$out${out:+,}$(( b + 2 ))-$(( b + 3 ))"; done
  echo "$out"
}
str() { # str <first cache group> <number of groups> <first CPU of group 0>: 4 stream CPUs per group
  local out="" g b
  for g in $(seq "$1" $(( $1 + $2 - 1 ))); do b=$(( $3 + 8 * g )); out="$out${out:+,}$(( b + 4 ))-$(( b + 7 ))"; done
  echo "$out"
}

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini, membw or perf processes of ours; output file $NAME.txt $have" |
    tee "$OUT/$NAME.not-run"
  exit 3
fi
cp "$SRC/kvmini4.load" "$L/kvmini4.load"
cp "$SRC/kvmini4.load2" "$L/kvmini4.load2"
U24=98-99,106-107,114-115,122-123,130-131,138-139,146-147,154-155,162-163,170-171,178-179,186-187

full() { # full <label> <program> <arguments>: one run, all output lines
  echo "== $1"; local p=$2; shift 2
  "$L/$p" "$@" || echo "PROBLEM: exit $?"
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binaries kvmini4.load $(sha256sum "$L/kvmini4.load" | cut -c1-16) kvmini4.load2 $(sha256sum "$L/kvmini4.load2" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  full "first frame, half A, 6 groups: 12 lab threads, 24 stream threads" kvmini4.load "$(lab 0 6 96)" "$(str 0 6 96)"
  full "clean frame, half A, 6 groups: 12 lab threads, 24 stream threads" kvmini4.load2 "$(lab 0 6 96)" "$(str 0 6 96)"
  full "clean frame, half A, 6 groups: control W 1088 against 1088" kvmini4.load2 "$(lab 0 6 96)" "$(str 0 6 96)" 1088 1088
  full "clean frame, half A, 6 groups: 12 lab threads, no stream threads" kvmini4.load2 "$(lab 0 6 96)" -
  full "clean frame, half A, 6 groups: prefetch request 8 rows ahead" kvmini4.load2 "$(lab 0 6 96)" "$(str 0 6 96)" 64 1088 8
  full "clean frame, half B, 6 groups: 12 lab threads, 24 stream threads" kvmini4.load2 "$(lab 6 6 96)" "$(str 6 6 96)"
  full "clean frame, half A, 5 groups: 10 lab threads, 20 stream threads" kvmini4.load2 "$(lab 0 5 96)" "$(str 0 5 96)"
  full "clean frame, half A, 4 groups: 8 lab threads, 16 stream threads" kvmini4.load2 "$(lab 0 4 96)" "$(str 0 4 96)"
  full "clean frame, usual list of 24 lab threads, no stream threads" kvmini4.load2 "$U24" -
  full "first frame, usual list of 24 lab threads, no stream threads" kvmini4.load "$U24" -
  full "clean frame, usual list of 24 lab threads, control W 1088 against 1088" kvmini4.load2 "$U24" - 1088 1088
  full "clean frame, usual list of 24 lab threads, no stream threads, repeat" kvmini4.load2 "$U24" -
  full "clean frame, half A, 6 groups: 12 lab threads, 24 stream threads, repeat" kvmini4.load2 "$(lab 0 6 96)" "$(str 0 6 96)"
  full "first frame, half A, 6 groups: 12 lab threads, 24 stream threads, repeat" kvmini4.load "$(lab 0 6 96)" "$(str 0 6 96)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 14; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
