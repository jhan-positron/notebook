#!/bin/bash
# kvmini4-a07-12.sh - run12 on andoria-07: scans of the offset of W in two loaded states of the lab copy
# kvmini4.load3, as the AMD side of the scan that the Intel test kvmini4-3b35-7.sh makes under a copy load.
#   state R: read streams, 6 loaded cache groups (12 lab and 24 stream threads): the state of the headline result
#   state C: copy streams, 4 loaded cache groups (8 lab and 16 stream threads): +102 % in run11; its lab visit
#            is 1.45 times the visit without load, close to the Intel copy state (1.60 times)
# Each scan: W at 34 offsets (0, 64, 128 to 3,968 in steps of 128, 4,032) against 1,088, plus a control.
# 76 runs, est. 6 minutes. Pages of 1 GiB: at most 2 (anonymous).
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run12}
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB
WANT="kvmini4.load3:aae441b431669c25"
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
for w in $WANT; do
  f=${w%%:*}
  cp "$SRC/$f" "$L/$f" && chmod +x "$L/$f"
  got=$(sha256sum "$L/$f" | cut -c1-16)
  if [ "$got" != "${w#*:}" ]; then
    echo "$(date -u +%FT%TZ) $NAME not run: $f has sha256 $got, expected ${w#*:}" | tee "$OUT/$NAME.not-run"
    exit 3
  fi
done

full() { # full <label> <stream mode> <program> <arguments>: one run, all output lines
  echo "== $1"; local m=$2 p=$3; shift 3
  KV_STREAM=$m "$L/$p" "$@" || echo "PROBLEM: exit $?"
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binary kvmini4.load3 $(sha256sum "$L/kvmini4.load3" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  A6=$(lab 0 6 96); S6=$(str 0 6 96); A4=$(lab 0 4 96); S4=$(str 0 4 96)
  full "R: 12 lab threads, no stream threads" read kvmini4.load3 "$A6" -
  full "C: 8 lab threads, no stream threads" read kvmini4.load3 "$A4" -
  full "R: ONE stream thread on CPU 100, mode read" read kvmini4.load3 "$A6" 100
  full "C: ONE stream thread on CPU 100, mode copy" copy kvmini4.load3 "$A4" 100
  full "R: read 6 groups, control W 1088 against 1088" read kvmini4.load3 "$A6" "$S6" 1088 1088
  for o in 0 64 $(seq 128 128 3968) 4032; do
    full "R: scan read 6 groups, W $o against 1088" read kvmini4.load3 "$A6" "$S6" $o 1088
  done
  full "C: copy 4 groups, control W 1088 against 1088" copy kvmini4.load3 "$A4" "$S4" 1088 1088
  for o in 0 64 $(seq 128 128 3968) 4032; do
    full "C: scan copy 4 groups, W $o against 1088" copy kvmini4.load3 "$A4" "$S4" $o 1088
  done
  full "R: read 6 groups, W 64 against 1088, at the end" read kvmini4.load3 "$A6" "$S6"
  full "C: copy 4 groups, W 64 against 1088, at the end" copy kvmini4.load3 "$A4" "$S4"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 76; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
