#!/bin/bash
# kvmini4-a07-14.sh - run14 on andoria-07: the AMD side of the test of the cache-ways hypothesis, lab copy
# kvmini4.load4 (KV_EXTRA=n keeps n extra 4 KiB arrays in the first-level data cache of every lab thread) in the
# copy state of run12 (copy streams, 4 loaded cache groups: 8 lab and 16 stream threads).
#   A1  validity: kvmini4.load3 and kvmini4.load4 with 0 extra arrays must give the same pair value
#   A2  1, 2 and 4 extra arrays: control, W 2,560 and W 64 against 1,088 (the AMD core has 8 ways; an extra array
#       takes one more way of every set)
#   A3  scan with 2 extra arrays: W at 34 offsets against 1,088
#   A4  the same pairs without stream threads; 0 extra arrays at the end
# 58 runs, est. 2 minutes. Pages of 1 GiB: at most 2 (anonymous).
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run14}
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB
WANT="kvmini4.load3:aae441b431669c25 kvmini4.load4:03c640e7a63e5fcd"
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

full() { # full <label> <extra arrays> <stream mode> <program> <arguments>: one run, all output lines
  echo "== $1"; local e=$2 m=$3 p=$4; shift 4
  KV_EXTRA=$e KV_STREAM=$m "$L/$p" "$@" || echo "PROBLEM: exit $?"
}
P3=kvmini4.load3; P4=kvmini4.load4
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binaries: kvmini4.load3 $(sha256sum "$L/kvmini4.load3" | cut -c1-16), kvmini4.load4 $(sha256sum "$L/kvmini4.load4" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  A4=$(lab 0 4 96); S4=$(str 0 4 96)
  echo "#### part A1: validity"
  full "A: load3, 8 lab threads, no stream threads" 0 read $P3 "$A4" -
  full "A: load4 extra 0, ONE stream thread on CPU 100, mode copy" 0 copy $P4 "$A4" 100
  full "A: load3, copy 4 groups, W 2560 against 1088" 0 copy $P3 "$A4" "$S4" 2560 1088
  full "A: load4 extra 0, copy 4 groups, W 2560 against 1088" 0 copy $P4 "$A4" "$S4" 2560 1088
  full "A: load4 extra 0, copy 4 groups, control W 1088 against 1088" 0 copy $P4 "$A4" "$S4" 1088 1088
  full "A: load4 extra 0, copy 4 groups, W 64 against 1088" 0 copy $P4 "$A4" "$S4" 64 1088
  echo "#### part A2: extra arrays under the copy load"
  for e in 1 2 4; do
    full "A: load4 extra $e, copy 4 groups, control W 1088 against 1088" $e copy $P4 "$A4" "$S4" 1088 1088
    full "A: load4 extra $e, copy 4 groups, W 2560 against 1088" $e copy $P4 "$A4" "$S4" 2560 1088
    full "A: load4 extra $e, copy 4 groups, W 64 against 1088" $e copy $P4 "$A4" "$S4" 64 1088
  done
  echo "#### part A3: scan with 2 extra arrays under the copy load"
  for o in 0 64 $(seq 128 128 3968) 4032; do
    full "A: scan load4 extra 2, copy 4 groups, W $o against 1088" 2 copy $P4 "$A4" "$S4" $o 1088
  done
  echo "#### part A4"
  full "A: load4 extra 0, no stream threads, W 2560 against 1088" 0 read $P4 "$A4" - 2560 1088
  full "A: load4 extra 2, no stream threads, control W 1088 against 1088" 2 read $P4 "$A4" - 1088 1088
  full "A: load4 extra 2, no stream threads, W 2560 against 1088" 2 read $P4 "$A4" - 2560 1088
  full "A: load4 extra 2, no stream threads, W 64 against 1088" 2 read $P4 "$A4" - 64 1088
  full "A: load4 extra 4, no stream threads, W 2560 against 1088" 4 read $P4 "$A4" - 2560 1088
  full "A: load4 extra 2, copy 4 groups, W 2560 against 1088, prefetch request 8 rows ahead" 2 copy $P4 "$A4" "$S4" 2560 1088 8
  full "A: load4 extra 2, copy 4 groups, control W 1088 against 1088, prefetch request 8 rows ahead" 2 copy $P4 "$A4" "$S4" 1088 1088 8
  full "A: load4 extra 0, copy 4 groups, W 2560 against 1088, at the end" 0 copy $P4 "$A4" "$S4" 2560 1088
  full "A: load3, 8 lab threads, no stream threads, at the end" 0 read $P3 "$A4" -
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 58; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
