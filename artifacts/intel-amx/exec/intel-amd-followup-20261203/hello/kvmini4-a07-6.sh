#!/bin/bash
# kvmini4-a07-6.sh - which threads carry the offset effect on andoria-07 (started through start-a07-script.sh).
# A reviewer found that with 24 threads the effect of the lab program sits on the threads on CPUs 146-187 alone.
# Three things are mixed in the usual CPU list: the CPU half, the thread number and the memory slice of a thread.
# This block separates them with the lab copy kvmini4.pt (kvmini4 plus one output line per thread: T lines;
# argument 5 = 1 gives thread i the memory slice n-1-i). Default pair: W at 64 against 1,088.
# Words: half A = CPUs 96-143, half B = CPUs 144-191 of socket 1 (6 third-level cache groups of 8 cores each).
#  1. kvmini4 (unchanged), 24 threads: reference of the day
#  2. kvmini4.pt, usual list of 24 CPUs (threads 0-11 in half A, 12-23 in half B)
#  3. kvmini4.pt, the same CPUs with the halves swapped in the list
#  4. kvmini4.pt, usual list, memory slices in reverse order
#  5. each half alone, 2 threads per cache group (12 threads)
#  6. 1 thread, 2 threads, 8 threads in one cache group of each half
#  7. each half alone, 4 and 8 threads per cache group (24 and 48 threads)
#  8. 48 threads as 4 per group in both halves; 12 threads as 1 per group in both halves
#  9. usual list with the prefetch request 8 rows ahead
# 10. socket 0 (memory node 0): 2 and 4 threads per cache group
# 11. repeats of 3, 5, 2 and the reference
# 12. memory read test membw (3 s per step, 48 MiB of ordinary memory per thread) on the same CPU lists
# 30 program runs and 11 membw steps, est. 90 s. Pages of 1 GiB in use at one time: at most 6.
# The script does not run when a kvhello, kvmini or perf process of ours runs, or when its output file exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run6}
MEMBW=/var/tmp/jhan/amd-regress-20261127/membw
A2=98-99,106-107,114-115,122-123,130-131,138-139
B2=146-147,154-155,162-163,170-171,178-179,186-187
A4=98-101,106-109,114-117,122-125,130-133,138-141
B4=146-149,154-157,162-165,170-173,178-181,186-189
C48=98-101,106-109,114-117,122-125,130-133,138-141,146-149,154-157,162-165,170-173,178-181,186-189
C12=98,106,114,122,130,138,146,154,162,170,178,186
Z2=2-3,10-11,18-19,26-27,34-35,42-43,50-51,58-59,66-67,74-75,82-83,90-91
Z4=2-5,10-13,18-21,26-29,34-37,42-45,50-53,58-61,66-69,74-77,82-85,90-93
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini, membw or perf processes of ours; output file $NAME.txt $have" |
    tee "$OUT/$NAME.not-run"
  exit 3
fi
cp "$SRC/kvmini4" "$L/kvmini4"
cp "$SRC/kvmini4.pt" "$L/kvmini4.pt"

full() { # full <label> <program> <arguments>: one run, all output lines
  echo "== $1"; shift
  "$@" || echo "PROBLEM: exit $?"
}
mem() { # mem <label> <CPU list>: one step of the memory read test, one line per CPU
  echo "== membw $1"
  if [ -x "$MEMBW" ]; then "$MEMBW" 3 48 "$2" || echo "PROBLEM: exit $?"; else echo "PROBLEM: no membw binary"; fi
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binary kvmini4 $(sha256sum "$L/kvmini4" | cut -c1-16), kvmini4.pt $(sha256sum "$L/kvmini4.pt" | cut -c1-16), membw $(sha256sum "$MEMBW" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  full "kvmini4 reference at the start: 24 threads" "$L/kvmini4" $A2,$B2
  full "pt usual list (half A first), 24 threads" "$L/kvmini4.pt" $A2,$B2
  full "pt halves swapped in the list (half B first), 24 threads" "$L/kvmini4.pt" $B2,$A2
  full "pt usual list, memory slices in reverse order, 24 threads" "$L/kvmini4.pt" $A2,$B2 64 1088 0 1
  full "pt half A alone, 2 per group, 12 threads" "$L/kvmini4.pt" $A2
  full "pt half B alone, 2 per group, 12 threads" "$L/kvmini4.pt" $B2
  full "pt half B, 1 thread, CPU 146" "$L/kvmini4.pt" 146
  full "pt half B, 2 threads in one group, CPUs 146-147" "$L/kvmini4.pt" 146-147
  full "pt half B, 8 threads in one group, CPUs 144-151" "$L/kvmini4.pt" 144-151
  full "pt half A, 1 thread, CPU 98" "$L/kvmini4.pt" 98
  full "pt half A, 2 threads in one group, CPUs 98-99" "$L/kvmini4.pt" 98-99
  full "pt half A, 8 threads in one group, CPUs 96-103" "$L/kvmini4.pt" 96-103
  full "pt half A alone, 4 per group, 24 threads" "$L/kvmini4.pt" $A4
  full "pt half B alone, 4 per group, 24 threads" "$L/kvmini4.pt" $B4
  full "pt half A alone, 8 per group, 48 threads" "$L/kvmini4.pt" 96-143
  full "pt half B alone, 8 per group, 48 threads" "$L/kvmini4.pt" 144-191
  full "pt both halves, 4 per group, 48 threads" "$L/kvmini4.pt" $C48
  full "pt both halves, 1 per group, 12 threads" "$L/kvmini4.pt" $C12
  full "pt usual list, prefetch request 8 rows ahead, 24 threads" "$L/kvmini4.pt" $A2,$B2 64 1088 8
  full "pt socket 0, 2 per group, 24 threads" "$L/kvmini4.pt" $Z2
  full "pt socket 0, 4 per group, 48 threads" "$L/kvmini4.pt" $Z4
  full "pt halves swapped in the list (half B first), 24 threads, repeat" "$L/kvmini4.pt" $B2,$A2
  full "pt half A alone, 2 per group, 12 threads, repeat" "$L/kvmini4.pt" $A2
  full "pt half B alone, 2 per group, 12 threads, repeat" "$L/kvmini4.pt" $B2
  full "pt usual list (half A first), 24 threads, repeat" "$L/kvmini4.pt" $A2,$B2
  full "pt control: W at 1088 against 1088, usual list, 24 threads" "$L/kvmini4.pt" $A2,$B2 1088 1088
  full "pt W at 2560 against 1088 (second peak), usual list, 24 threads" "$L/kvmini4.pt" $A2,$B2 2560 1088
  full "pt W at 2560 against 1088 (second peak), halves swapped, 24 threads" "$L/kvmini4.pt" $B2,$A2 2560 1088
  full "pt usual list (half A first), 24 threads, second repeat" "$L/kvmini4.pt" $A2,$B2
  full "kvmini4 reference at the end: 24 threads" "$L/kvmini4" $A2,$B2
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "kvmini part end $(date -u +%FT%TZ)"
  mem "usual list, 24 threads" $A2,$B2
  mem "half A alone, 2 per group, 12 threads" $A2
  mem "half B alone, 2 per group, 12 threads" $B2
  mem "half A alone, 4 per group, 24 threads" $A4
  mem "half B alone, 4 per group, 24 threads" $B4
  mem "both halves, 4 per group, 48 threads" $C48
  mem "half A alone, 8 per group, 48 threads" 96-143
  mem "half B alone, 8 per group, 48 threads" 144-191
  mem "socket 1, all 96 cores" 96-191
  mem "socket 0, 2 per group, 24 threads" $Z2
  mem "halves swapped in the list, 24 threads" $B2,$A2
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
echo "end $(date -u +%FT%TZ); runs $(grep -c '^== ' "$OUT/$NAME.txt") of 41; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
