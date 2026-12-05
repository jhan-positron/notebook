#!/bin/bash
# kvmini4-3b35-3.sh - matched-rate test on delphi-3b35 (Intel Xeon 6962P): the Intel form of kvmini4-a07-3.sh.
# Lab copies kvmini4.h16, kvmini4.h8, kvmini4.h4, kvmini4.h2, kvmini4.h1 (kvmini4_heads.c built with -DNHEADS=16,
# 8, 4, 2, 1: the number of query rows). h2 and h1 had no validity run on the AMD CPU when this script was written.
# Purpose: the Intel CPU needs about twice the time per visit of the AMD CPU (EPYC 9654). With fewer query rows the
# row loop reads the K rows at a higher rate. This run looks for the offset effect of the AMD CPU (W at 64 against
# 1,088) while the Intel CPU reads the K rows at the rate of the AMD CPU.
# 0. placement check, not a measure: one run of h16 with 24 threads, and the free 1 GiB pages per memory node
#    while it runs (our CPUs 96-143 are on memory node 1)
# 1. default pair (W at 64 against 1,088), 24 threads on the CPUs 96-119: h16, h8, h4, two times each
# 2. short scan for h8 and h4, 24 threads: W at 0 128 256 512 640 768 1600 2304 2560 2688 3200 3968, each
#    against 1,088
# 3. default pair, 48 threads on the CPUs 96-143: h16, h8, h4
# 4. h2 and h1: default pair, 24 threads two times each, then 48 threads once each
# 39 runs and the placement check, est. 1.5 minutes. Pages of 1 GiB in use at one time: 3 (24 threads) and 6
# (48 threads). They are anonymous (MAP_HUGETLB), so no file stays in /dev/hugepages.
# The Intel socket has one third-level cache for all its cores, so the thread sets are the first 24 and all 48 of
# our CPUs (as in kvmini-3b35-1.sh and list-3b35-h3.txt).
# Start it through icap/h3b35.sh m4 (guards: end marker of the queue, no process of ours). That start pins this
# script to our side CPUs 72-74 with taskset: the main thread of kvmini4 waits in a spin loop. The worker threads
# pin themselves to the CPUs of the list.
# The script does not run when a kvhello, kvmini or perf process of ours runs, or when its output file exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
NAME=${KVMINI_NAME:-kvmini4-run3}
C24=96-119
C48=96-143
NODES=/sys/devices/system/node
WANT="16:d497c9f2df5d438f 8:0a77f07844972990 4:128df7b2031fc822 2:c79f211a6de37ef4 1:09e8923033660d04"
mkdir -p "$L" "$OUT"

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini or perf processes of ours; output file $NAME.txt $have" |
    tee "$OUT/$NAME.not-run"
  exit 3
fi
for w in $WANT; do
  n=${w%%:*}
  cp "$SRC/kvmini4.h$n" "$L/kvmini4.h$n" && chmod +x "$L/kvmini4.h$n"
  got=$(sha256sum "$L/kvmini4.h$n" | cut -c1-16)
  if [ "$got" != "${w#*:}" ]; then
    echo "$(date -u +%FT%TZ) $NAME not run: kvmini4.h$n has sha256 $got, expected ${w#*:}" | tee "$OUT/$NAME.not-run"
    exit 3
  fi
done
free_gb() { for d in "$NODES"/node[0-9]*; do echo -n "${d##*/} $(cat "$d/hugepages/hugepages-1048576kB/free_hugepages") "; done; }

full() { # full <label> <program> <arguments>: one run, all output lines
  echo "== $1"; shift
  "$@" || echo "PROBLEM: exit $?"
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname), this script on the CPUs $(taskset -cp $$ | sed 's/.*: //')"
  echo "binaries $(for w in $WANT; do n=${w%%:*}; echo -n "kvmini4.h$n $(sha256sum "$L/kvmini4.h$n" | cut -c1-16) "; done)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "placement check (not a measure): h16, 24 threads"
  "$L/kvmini4.h16" $C24 > "$L/$NAME.placement.txt" 2>&1 &
  pc=$!
  sleep 0.6
  echo "  free pages of 1 GiB per memory node while it runs: $(free_gb)"
  wait $pc
  echo "  exit $?, $(head -1 "$L/$NAME.placement.txt" | cut -c1-60)"
  echo "  free pages of 1 GiB per memory node after it: $(free_gb)"
  for rep in 1 2; do
    for n in 16 8 4; do full "h$n default pair, 24 threads, run $rep" "$L/kvmini4.h$n" $C24; done
  done
  for n in 8 4; do
    for w in 0 128 256 512 640 768 1600 2304 2560 2688 3200 3968; do
      full "h$n scan: W at $w against 1088, 24 threads" "$L/kvmini4.h$n" $C24 $w 1088
    done
  done
  for n in 16 8 4; do full "h$n default pair, 48 threads" "$L/kvmini4.h$n" $C48; done
  for rep in 1 2; do
    for n in 2 1; do full "h$n default pair, 24 threads, run $rep" "$L/kvmini4.h$n" $C24; done
  done
  for n in 2 1; do full "h$n default pair, 48 threads" "$L/kvmini4.h$n" $C48; done
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 39; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
