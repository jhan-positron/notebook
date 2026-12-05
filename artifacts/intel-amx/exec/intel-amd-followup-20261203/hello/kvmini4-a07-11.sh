#!/bin/bash
# kvmini4-a07-11.sh - run11 on andoria-07: the lab copy kvmini4.load3 (kvmini4.load2 plus a choice of what the
# stream threads do, and a print of the rate per stream thread).
# Why: (1) the next Intel test uses kvmini4.load3 with write streams, so the program must first show the known
# AMD result in its read mode. (2) It gives two numbers of the AMD state that shows the delay, measured by the
# program itself: the lab visit against the visit without load, and the rate of a stream thread against the rate
# of one stream thread alone. The Intel test compares its states with these two numbers. (3) It asks whether other
# kinds of memory traffic (ordinary stores, non-temporal stores, copies) give the delay, and with fewer loaded
# cache groups.
# Layout as run10: half A of socket 1 (CPUs 96-143), per third-level cache group 2 lab CPUs and 4 stream CPUs.
# 23 runs, est. 1.5 minutes. Pages of 1 GiB: at most 2 (anonymous).
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run11}
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB
WANT="kvmini4.load2:6ee0c2ba6d2e4f64 kvmini4.load3:aae441b431669c25"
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
  echo "binaries kvmini4.load2 $(sha256sum "$L/kvmini4.load2" | cut -c1-16) kvmini4.load3 $(sha256sum "$L/kvmini4.load3" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  A6=$(lab 0 6 96); S6=$(str 0 6 96)
  full "load3 read, 6 groups: 12 lab threads, 24 stream threads" read kvmini4.load3 "$A6" "$S6"
  full "load2 (reference program), 6 groups: 12 lab threads, 24 stream threads" read kvmini4.load2 "$A6" "$S6"
  full "load3 read, 6 groups: control W 1088 against 1088" read kvmini4.load3 "$A6" "$S6" 1088 1088
  full "load3, 6 groups: 12 lab threads, no stream threads" read kvmini4.load3 "$A6" -
  for m in read fill nt copy; do
    full "load3 $m, 12 lab threads, ONE stream thread on CPU 100 (rate of a stream thread alone)" $m kvmini4.load3 "$A6" 100
  done
  for m in fill nt copy; do
    full "load3 $m, 6 groups: 12 lab threads, 24 stream threads" $m kvmini4.load3 "$A6" "$S6"
  done
  for m in read fill nt copy; do
    full "load3 $m, 5 groups: 10 lab threads, 20 stream threads" $m kvmini4.load3 "$(lab 0 5 96)" "$(str 0 5 96)"
  done
  for m in read fill nt copy; do
    full "load3 $m, 4 groups: 8 lab threads, 16 stream threads" $m kvmini4.load3 "$(lab 0 4 96)" "$(str 0 4 96)"
  done
  for m in fill copy; do
    full "load3 $m, 3 groups: 6 lab threads, 12 stream threads" $m kvmini4.load3 "$(lab 0 3 96)" "$(str 0 3 96)"
  done
  full "load3, 4 groups: 8 lab threads, no stream threads" read kvmini4.load3 "$(lab 0 4 96)" -
  full "load3 read, 6 groups: 12 lab threads, 24 stream threads, repeat" read kvmini4.load3 "$A6" "$S6"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 23; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
