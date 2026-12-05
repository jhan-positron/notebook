#!/bin/bash
# kvmini4-a07-9.sh - the single program kvmini4.load (lab threads and stream threads in one program) on
# andoria-07, and how many busy cache groups the large form of the effect needs (started through
# start-a07-script.sh).
# usage of the program: kvmini4.load LAB-CPU-LIST STREAM-CPU-LIST [SLOW-W [FAST-W [PREFETCH-ROWS]]]
# Words: cache group = the 8 cores that share one third-level cache (CPUs 96-103, 104-111, ...). Half A = CPUs
# 96-143, half B = CPUs 144-191 of socket 1. In every loaded step a cache group holds 2 lab threads (its CPUs 2
# and 3) and 4 stream threads (its CPUs 4 to 7).
# 19 runs, est. 1.5 minutes. Pages of 1 GiB in use at one time: at most 3.
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run9}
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

full() { # full <label> <arguments of kvmini4.load>: one run, all output lines
  echo "== $1"; shift
  "$L/kvmini4.load" "$@" || echo "PROBLEM: exit $?"
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binary kvmini4.load $(sha256sum "$L/kvmini4.load" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  full "half A, 6 groups: 12 lab threads, no stream threads" "$(lab 0 6 96)" -
  full "half A, 6 groups: 12 lab threads, 24 stream threads" "$(lab 0 6 96)" "$(str 0 6 96)"
  full "half A, 6 groups: control W 1088 against 1088" "$(lab 0 6 96)" "$(str 0 6 96)" 1088 1088
  full "half A, 6 groups: prefetch request 8 rows ahead" "$(lab 0 6 96)" "$(str 0 6 96)" 64 1088 8
  full "half A, 1 group: 2 lab threads, 4 stream threads" "$(lab 0 1 96)" "$(str 0 1 96)"
  full "half A, 2 groups: 4 lab threads, 8 stream threads" "$(lab 0 2 96)" "$(str 0 2 96)"
  full "half A, 3 groups: 6 lab threads, 12 stream threads" "$(lab 0 3 96)" "$(str 0 3 96)"
  full "half A, 4 groups: 8 lab threads, 16 stream threads" "$(lab 0 4 96)" "$(str 0 4 96)"
  full "half A, 5 groups: 10 lab threads, 20 stream threads" "$(lab 0 5 96)" "$(str 0 5 96)"
  full "half B, 6 groups: 12 lab threads, 24 stream threads" "$(lab 6 6 96)" "$(str 6 6 96)"
  full "half B, 3 groups: 6 lab threads, 12 stream threads" "$(lab 6 3 96)" "$(str 6 3 96)"
  full "3 groups of half A and 3 of half B: 12 lab threads, 24 stream threads" "$(lab 3 6 96)" "$(str 3 6 96)"
  full "all 12 groups of socket 1: 24 lab threads, 48 stream threads" "$(lab 0 12 96)" "$(str 0 12 96)"
  full "3 groups of half A with lab and stream threads, stream threads alone in the other 3" "$(lab 0 3 96)" "$(str 0 6 96)"
  full "socket 0, first 6 groups: 12 lab threads, 24 stream threads" "$(lab 0 6 0)" "$(str 0 6 0)"
  full "socket 0, last 6 groups: 12 lab threads, 24 stream threads" "$(lab 6 6 0)" "$(str 6 6 0)"
  full "half A, 6 groups: W 2560 against 1088 (second peak)" "$(lab 0 6 96)" "$(str 0 6 96)" 2560 1088
  full "half A, 6 groups: W 1600 against 1088 (a fast place)" "$(lab 0 6 96)" "$(str 0 6 96)" 1600 1088
  full "half A, 6 groups: 12 lab threads, 24 stream threads, repeat" "$(lab 0 6 96)" "$(str 0 6 96)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 19; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
