#!/bin/bash
# kvmini4-a07-8.sh - whose array place slows a thread, and controls for a stream load in the same cache group
# (andoria-07, started through start-a07-script.sh). Lab copy kvmini4.pt2: argument 6 = moving group (0 all
# threads, 1 the threads on CPUs below the split, 2 the threads at or above it), 7 = split CPU, 8 = the W offset of
# the threads that do not move. In a T line of a thread that does not move, both columns hold W at the fixed
# offset: its difference shows what the offset of the OTHER threads does to it.
# Words: half A = CPUs 96-143, half B = CPUs 144-191 of socket 1. Stream threads = the threads of the memory read
# test membw (48 MiB of ordinary memory per thread, read in a loop, 6 s per step).
# Part 1: 13 runs without a stream load. Part 2: 12 steps with a stream load in the cache groups of the lab threads.
# est. 2 minutes. Pages of 1 GiB in use at one time: at most 6.
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run8}
MEMBW=/var/tmp/jhan/amd-regress-20261127/membw
A2=98-99,106-107,114-115,122-123,130-131,138-139
B2=146-147,154-155,162-163,170-171,178-179,186-187
B4=146-149,154-157,162-165,170-173,178-181,186-189
C48=98-101,106-109,114-117,122-125,130-133,138-141,146-149,154-157,162-165,170-173,178-181,186-189
AX=100-103,108-111,116-119,124-127,132-135,140-143   # 4 other cores of every cache group of half A
AX2=100-101,108-109,116-117,124-125,132-133,140-141  # 2 other cores of every cache group of half A
AX1=100,108,116,124,132,140                           # 1 other core of every cache group of half A
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini, membw or perf processes of ours; output file $NAME.txt $have" |
    tee "$OUT/$NAME.not-run"
  exit 3
fi
cp "$SRC/kvmini4.pt2" "$L/kvmini4.pt2"

step() { # step <label> <stream CPU list or -> <lab arguments...>
  local label=$1 load=$2; shift 2
  echo "== $label"
  if [ "$load" != "-" ]; then
    "$MEMBW" 6 48 "$load" > "$L/$NAME.membw.tmp" 2>&1 &
    local mp=$!
    sleep 1.5
  fi
  "$L/kvmini4.pt2" "$@" || echo "PROBLEM: exit $?"
  if [ "$load" != "-" ]; then
    kill -0 "$mp" 2>/dev/null || echo "PROBLEM: the stream load ended before the lab run"
    wait "$mp"
    echo "stream load on $load: $(tail -1 "$L/$NAME.membw.tmp")"
    awk '$1=="cpu"{s+=$5;n++} END{if(n) printf "stream load per thread %.2f GB/s, %d threads\n", s/n, n}' "$L/$NAME.membw.tmp"
  fi
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binary kvmini4.pt2 $(sha256sum "$L/kvmini4.pt2" | cut -c1-16), membw $(sha256sum "$MEMBW" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  echo "# part 1: who moves W (24 lab threads, usual list; W at 64 against 1,088)"
  step "p1 all threads move" - $A2,$B2 64 1088 0 0 0
  step "p1 only half B moves, half A keeps 1088" - $A2,$B2 64 1088 0 0 2 144 1088
  step "p1 only half A moves, half B keeps 1088" - $A2,$B2 64 1088 0 0 1 144 1088
  step "p1 only half B moves, half A keeps 64" - $A2,$B2 64 1088 0 0 2 144 64
  step "p1 only half A moves, half B keeps 64" - $A2,$B2 64 1088 0 0 1 144 64
  step "p1 only half B moves, half A keeps 1088, repeat" - $A2,$B2 64 1088 0 0 2 144 1088
  step "p1 only half A moves, half B keeps 1088, repeat" - $A2,$B2 64 1088 0 0 1 144 1088
  step "p1 all threads move, repeat" - $A2,$B2 64 1088 0 0 0
  step "p1 48 threads: all move" - $C48 64 1088 0 0 0
  step "p1 48 threads: only half B moves, half A keeps 1088" - $C48 64 1088 0 0 2 144 1088
  step "p1 48 threads: only half A moves, half B keeps 1088" - $C48 64 1088 0 0 1 144 1088
  step "p1 half B alone, 24 threads: only CPUs below 168 move, the others keep 1088" - $B4 64 1088 0 0 1 168 1088
  step "p1 half B alone, 24 threads: only CPUs from 168 move, the others keep 1088" - $B4 64 1088 0 0 2 168 1088
  echo "# part 2: stream load in the cache groups of the lab threads (12 lab threads in half A unless said)"
  step "p2 W 64 against 1088, 24 stream threads (4 per cache group)" $AX $A2 64 1088
  step "p2 control W 1088 against 1088, 24 stream threads" $AX $A2 1088 1088
  step "p2 W 1600 against 1088 (a fast place), 24 stream threads" $AX $A2 1600 1088
  step "p2 W 2560 against 1088 (second peak), 24 stream threads" $AX $A2 2560 1088
  step "p2 W 64 against 1088, prefetch request 8 rows ahead, 24 stream threads" $AX $A2 64 1088 8
  step "p2 W 64 against 1088, 12 stream threads (2 per cache group)" $AX2 $A2 64 1088
  step "p2 W 64 against 1088, 6 stream threads (1 per cache group)" $AX1 $A2 64 1088
  step "p2 1 lab thread CPU 98, 7 stream threads on the other cores of its cache group" 96-97,99-103 98 64 1088
  step "p2 control: 1 lab thread CPU 98, 7 stream threads, W 1088 against 1088" 96-97,99-103 98 1088 1088
  step "p2 2 lab threads CPUs 98-99, 4 stream threads CPUs 100-103" 100-103 98-99 64 1088
  step "p2 1 lab thread CPU 98, 1 stream thread CPU 99" 99 98 64 1088
  step "p2 W 64 against 1088, 24 stream threads, repeat" $AX $A2 64 1088
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
rm -f "$L/$NAME.membw.tmp"
echo "end $(date -u +%FT%TZ); steps $(grep -c '^== ' "$OUT/$NAME.txt") of 25; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
