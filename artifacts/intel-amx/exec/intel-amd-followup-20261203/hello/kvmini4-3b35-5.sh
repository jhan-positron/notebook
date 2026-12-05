#!/bin/bash
# kvmini4-3b35-5.sh - matched-load test on delphi-3b35 (Intel Xeon 6962P): lab threads with a memory read load
# on other cores of the same third-level cache. The Intel form of part 2 of kvmini4-a07-8.sh.
# Why: on the AMD machine andoria-07 the offset effect of the lab program depends on the load. 12 lab threads
# with stream threads in their cache groups show W at 64 against 1,088 = +110 % (12 stream threads, lab visit 1.5
# times the visit without load) and +145 to +150 % (24 stream threads, lab visit 2.2 times); the control W at
# 1,088 against 1,088 is -0.44 %. The earlier Intel runs had no such load: the Intel visit time did not rise from
# 12 to 48 threads. This run puts the Intel lab threads under a memory read load and looks for the effect again.
# Lab program: kvmini4.pt (kvmini4 with one output line per thread, 16 query rows), kvmini4.h8 and kvmini4.h4
# (8 and 4 query rows; means only). Stream threads: membw.v3 (membw.c of exec/amd-regress-20261127, built with
# -march=x86-64-v3): 48 MiB of ordinary memory per thread, read in a loop for 8 s per step.
# The Intel socket has ONE third-level cache for all its cores, so every stream thread on our CPUs shares the
# cache with the lab threads. Lab CPUs: 96-119 (24 threads) or 96-107 (12 threads). Stream CPUs: the rest of
# 96-143, and in the heavy steps also the second hardware threads of these stream cores (read from sysfs).
# No CPU outside our 48 cores 96-143 and their second hardware threads is used.
# 19 steps, est. 2.5 minutes. Pages of 1 GiB in use at one time: at most 3 (anonymous, no file stays).
# Two changes of the worker session of delphi-3b35 (2026-12-04, before the run):
# - every step writes one line "step times" (clock of date -u: start of the stream program, start and end of the
#   lab run, end of the stream program). The stream threads read for 8 s, so "stream end minus 8 s" is the latest
#   time at which their read phase began. The line shows that the read phase covered the whole lab run.
# - two steps at the end: 8 and 4 query rows with 12 lab threads and no stream load. They are the reference
#   (visit without load) of the two loaded steps with 8 and 4 query rows and 12 lab threads.
# Start it through the wrapper of icap/ (pins this script to our side CPUs; the threads pin themselves).
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
NAME=${KVMINI_NAME:-kvmini4-run5}
NODES=/sys/devices/system/node
WANT="kvmini4.pt:30bd5930cd6fe585 kvmini4.h8:0a77f07844972990 kvmini4.h4:128df7b2031fc822 membw.v3:1a76019e9f7a26c7"
mkdir -p "$L" "$OUT"

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw(\..*)?')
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
sib() { # sib <first> <last>: the second hardware threads of the cores first..last, as a comma list
  local out="" c s
  for c in $(seq "$1" "$2"); do
    s=$(tr ',-' '  ' < /sys/devices/system/cpu/cpu$c/topology/thread_siblings_list | awk -v c="$c" '{for(i=1;i<=NF;i++) if($i!=c) print $i}')
    out="$out${out:+,}$s"
  done
  echo "$out"
}
S24=120-143;            S48=$S24,$(sib 120 143)
S36=108-143;            S72=$S36,$(sib 108 143)
free_gb() { for d in "$NODES"/node[0-9]*; do echo -n "${d##*/} $(cat "$d/hugepages/hugepages-1048576kB/free_hugepages") "; done; }

step() { # step <label> <stream CPU list or -> <program> <lab arguments...>
  local label=$1 load=$2 prog=$3; shift 3
  local t0=- t1 t2 t3=-
  echo "== $label"
  if [ "$load" != "-" ]; then
    t0=$(date -u +%s.%N)
    "$L/membw.v3" 8 48 "$load" > "$L/$NAME.membw.tmp" 2>&1 &
    local mp=$!
    sleep 1.5
  fi
  t1=$(date -u +%s.%N)
  "$L/$prog" "$@" || echo "PROBLEM: exit $?"
  t2=$(date -u +%s.%N)
  if [ "$load" != "-" ]; then
    kill -0 "$mp" 2>/dev/null || echo "PROBLEM: the stream load ended before the lab run"
    wait "$mp"
    t3=$(date -u +%s.%N)
    echo "stream load on $load: $(tail -1 "$L/$NAME.membw.tmp")"
    awk '$1=="cpu"{s+=$5;n++;nd[$4]++} END{if(n){printf "stream load per thread %.2f GB/s, %d threads, buffers on node", s/n, n; for(k in nd) printf " %s (%d)", k, nd[k]; print ""}}' "$L/$NAME.membw.tmp"
  fi
  echo "step times (UTC, s): stream start $t0, lab start $t1, lab end $t2, stream end $t3"
}
mem() { # mem <label> <CPU list>: the memory read test alone, 3 s
  echo "== membw $1"
  "$L/membw.v3" 3 48 "$2" | awk '$1=="cpu"{s+=$5;n++} END{printf "total %.1f GB/s for %d threads, %.2f GB/s per thread\n", s, n, s/n}'
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname), this script on the CPUs $(taskset -cp $$ | sed 's/.*: //')"
  echo "binaries $(for w in $WANT; do f=${w%%:*}; echo -n "$f $(sha256sum "$L/$f" | cut -c1-16) "; done)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "stream CPU lists: S24=$S24 S48=$S48 S36=$S36 S72=$S72"
  step "24 lab threads, no stream load" - kvmini4.pt 96-119
  step "24 lab threads, 24 stream threads" $S24 kvmini4.pt 96-119
  step "24 lab threads, 48 stream threads (both hardware threads of 24 cores)" $S48 kvmini4.pt 96-119
  step "12 lab threads, no stream load" - kvmini4.pt 96-107
  step "12 lab threads, 36 stream threads" $S36 kvmini4.pt 96-107
  step "12 lab threads, 72 stream threads (both hardware threads of 36 cores)" $S72 kvmini4.pt 96-107
  step "control W 1088 against 1088: 12 lab threads, 72 stream threads" $S72 kvmini4.pt 96-107 1088 1088
  step "W 2560 against 1088 (second peak): 12 lab threads, 72 stream threads" $S72 kvmini4.pt 96-107 2560 1088
  step "W 0 against 1088: 12 lab threads, 72 stream threads" $S72 kvmini4.pt 96-107 0 1088
  step "8 query rows: 24 lab threads, no stream load" - kvmini4.h8 96-119
  step "8 query rows: 24 lab threads, 48 stream threads" $S48 kvmini4.h8 96-119
  step "8 query rows: 12 lab threads, 72 stream threads" $S72 kvmini4.h8 96-107
  step "4 query rows: 12 lab threads, 72 stream threads" $S72 kvmini4.h4 96-107
  step "12 lab threads, 72 stream threads, repeat" $S72 kvmini4.pt 96-107
  step "24 lab threads, no stream load, at the end" - kvmini4.pt 96-119
  step "8 query rows: 12 lab threads, no stream load (reference, added by the worker session)" - kvmini4.h8 96-107
  step "4 query rows: 12 lab threads, no stream load (reference, added by the worker session)" - kvmini4.h4 96-107
  mem "alone, 24 threads on 120-143" $S24
  mem "alone, 48 threads on 96-143" 96-143
  echo "free pages of 1 GiB per memory node: $(free_gb)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
rm -f "$L/$NAME.membw.tmp"
echo "end $(date -u +%FT%TZ); steps $(grep -c '^== ' "$OUT/$NAME.txt") of 19; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
