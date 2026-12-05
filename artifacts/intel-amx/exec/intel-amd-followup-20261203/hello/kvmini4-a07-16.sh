#!/bin/bash
# kvmini4-a07-16.sh - run16 on andoria-07: the AMD side of kvmini4-3b35-11.sh, the place of the query row source
# (qsrc), lab copy kvmini4.load6.
# Why: on the Intel machine the size of the place effect of W seems to follow the place of qsrc inside its 4 KiB
# page (qsrc = 4 KiB on the heap with the source of the 16 query rows, copied into Q in the prepare step of every
# visit). kvmini4.load6 prints the addresses of each lab thread (lines "A") and can put qsrc of every lab thread at
# one place (KV_QSRC). Question here: does the delay on the AMD CPU depend on the place of qsrc?
# State: the copy state of run12 to run15 (4 loaded cache groups, 8 lab and 16 stream threads). Stream mode cpnt
# (load 64 bytes, non-temporal store of 64 bytes) for the scan, because every lab thread shows the delay under
# it. Stream mode cploop (ordinary stores) at three places.
# 40 runs, est. 2 minutes. Pages of 1 GiB: at most 2 (anonymous).
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run16}
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB
WANT="kvmini4.load5:a327b78a702ded61 kvmini4.load6:65c1085115e2c52b"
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

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw|spsample')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini, membw, spsample or perf processes of ours; output file $NAME.txt $have" |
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

full() { # full <label> <KV_QSRC or -1> <stream mode> <program> <arguments>: one run, all output lines
  echo "== $1"; local q=$2 m=$3 p=$4; shift 4
  KV_QSRC=$q KV_EXTRA=0 KV_STREAM=$m "$L/$p" "$@" || echo "PROBLEM: exit $?"
}
P5=kvmini4.load5; P6=kvmini4.load6
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binaries: kvmini4.load5 $(sha256sum "$L/kvmini4.load5" | cut -c1-16), kvmini4.load6 $(sha256sum "$L/kvmini4.load6" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  A4=$(lab 0 4 96); S4=$(str 0 4 96)
  echo "CPU lists: lab $A4, stream $S4"
  echo "#### part Q: the place of qsrc"
  full "Q: 8 lab threads, no stream threads" -1 read $P6 "$A4" -
  full "Q: ONE stream thread on CPU 100, mode cpnt" -1 cpnt $P6 "$A4" 100
  full "Q: ONE stream thread on CPU 100, mode cploop" -1 cploop $P6 "$A4" 100
  full "Q: load5 cpnt 4 groups, W 2560 against 1088" -1 cpnt $P5 "$A4" "$S4" 2560 1088
  full "Q: cpnt 4 groups, qsrc where malloc puts it, W 2560 against 1088" -1 cpnt $P6 "$A4" "$S4" 2560 1088
  for q in 1088 3072 64 2304 576 4032 1600 0 2560 832 3584 320 2048 1344 2816; do
    full "Q: cpnt 4 groups, qsrc at $q, W 2560 against 1088" $q cpnt $P6 "$A4" "$S4" 2560 1088
  done
  for q in 64 1088 2560; do
    full "Q: cpnt 4 groups, qsrc at $q, control W 1088 against 1088" $q cpnt $P6 "$A4" "$S4" 1088 1088
  done
  for q in 64 1088 2560; do
    full "Q: no stream threads, qsrc at $q, W 2560 against 1088" $q read $P6 "$A4" - 2560 1088
  done
  for q in 64 1088; do
    full "Q: cpnt 4 groups, qsrc at $q, W 2560 against 1088, prefetch request 8 rows ahead" $q cpnt $P6 "$A4" "$S4" 2560 1088 8
  done
  for q in 64 1088 2560; do
    full "Q: cploop 4 groups, qsrc at $q, W 2560 against 1088" $q cploop $P6 "$A4" "$S4" 2560 1088
  done
  full "Q: cploop 4 groups, qsrc where malloc puts it, W 2560 against 1088" -1 cploop $P6 "$A4" "$S4" 2560 1088
  for q in 64 1088; do
    full "Q: cpnt 4 groups, qsrc at $q, pair swapped, W 1088 against 2560" $q cpnt $P6 "$A4" "$S4" 1088 2560
  done
  for q in 64 1088 2560; do
    full "Q: cpnt 4 groups, qsrc at $q, W 2560 against 1088, repeat" $q cpnt $P6 "$A4" "$S4" 2560 1088
  done
  full "Q: cpnt 4 groups, qsrc where malloc puts it, W 2560 against 1088, repeat" -1 cpnt $P6 "$A4" "$S4" 2560 1088
  full "Q: load5 cpnt 4 groups, W 2560 against 1088, repeat" -1 cpnt $P5 "$A4" "$S4" 2560 1088
  full "Q: 8 lab threads, no stream threads, at the end" -1 read $P6 "$A4" -
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== Q' "$OUT/$NAME.txt") of 40; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
