#!/bin/bash
# kvmini4-a07-13.sh - run13 on andoria-07: the AMD side of the control run kvmini4-3b35-8.sh, lab copy
# kvmini4.load3 in the copy state of run12 (copy streams, 4 loaded cache groups: 8 lab and 16 stream threads).
#   1  W 2,560 against 1,088 and the pair swapped (W 1,088 against 2,560)
#   2  the prefetch request 8 rows ahead (argument PREFETCH-ROWS = 8) at W 2,560, 0 and 64, with its control
#   3  the same pairs without stream threads
# 15 runs, est. 1 minute. Pages of 1 GiB: at most 2 (anonymous).
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run13}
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
  A4=$(lab 0 4 96); S4=$(str 0 4 96)
  full "C: 8 lab threads, no stream threads" read kvmini4.load3 "$A4" -
  full "C: no stream threads, W 2560 against 1088" read kvmini4.load3 "$A4" - 2560 1088
  full "C: no stream threads, W 2560 against 1088, prefetch request 8 rows ahead" read kvmini4.load3 "$A4" - 2560 1088 8
  full "C: ONE stream thread on CPU 100, mode copy" copy kvmini4.load3 "$A4" 100
  full "C: copy 4 groups, W 2560 against 1088" copy kvmini4.load3 "$A4" "$S4" 2560 1088
  full "C: copy 4 groups, pair swapped, W 1088 against 2560" copy kvmini4.load3 "$A4" "$S4" 1088 2560
  full "C: copy 4 groups, control W 1088 against 1088" copy kvmini4.load3 "$A4" "$S4" 1088 1088
  full "C: copy 4 groups, control W 1088 against 1088, prefetch request 8 rows ahead" copy kvmini4.load3 "$A4" "$S4" 1088 1088 8
  full "C: copy 4 groups, W 2560 against 1088, prefetch request 8 rows ahead" copy kvmini4.load3 "$A4" "$S4" 2560 1088 8
  full "C: copy 4 groups, W 0 against 1088, prefetch request 8 rows ahead" copy kvmini4.load3 "$A4" "$S4" 0 1088 8
  full "C: copy 4 groups, W 64 against 1088, prefetch request 8 rows ahead" copy kvmini4.load3 "$A4" "$S4" 64 1088 8
  full "C: copy 4 groups, W 2560 against 1088, repeat" copy kvmini4.load3 "$A4" "$S4" 2560 1088
  full "C: copy 4 groups, W 2560 against 1088, prefetch request 8 rows ahead, repeat" copy kvmini4.load3 "$A4" "$S4" 2560 1088 8
  full "C: copy 4 groups, W 64 against 1088" copy kvmini4.load3 "$A4" "$S4"
  full "C: 8 lab threads, no stream threads, at the end" read kvmini4.load3 "$A4" -
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 15; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
