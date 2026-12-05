#!/bin/bash
# kvmini4-a07-7.sh - lab threads with a memory read load on other cores, andoria-07 (started through
# start-a07-script.sh). run6 showed: 12 lab threads in one CPU half show no offset effect alone, 24 or more busy
# threads on the socket show it. Here the other busy threads are the memory read test membw (48 MiB of ordinary
# memory per thread, read in a loop). Question: does load on the memory system of the socket switch the effect on?
# Each step: membw starts in the background for 6 s on its CPU list; 1.5 s later kvmini4.pt runs the default pair
# (W at 64 against 1,088) on the lab CPUs; the step ends when membw has ended.
# Words: half A = CPUs 96-143, half B = CPUs 144-191 of socket 1. Stream threads = the threads of membw.
# 22 steps, est. 2.5 minutes. Pages of 1 GiB in use at one time: at most 3.
# The script does not run when a kvhello, kvmini, membw or perf process of ours runs, or when its output exists.
set -u
SRC=$HOME/workspace/intel-AMX/exec/intel-amd-followup-20261203/hello
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
NAME=${KVMINI_NAME:-kvmini4-run7}
MEMBW=/var/tmp/jhan/amd-regress-20261127/membw
A2=98-99,106-107,114-115,122-123,130-131,138-139
B2=146-147,154-155,162-163,170-171,178-179,186-187
A4=98-101,106-109,114-117,122-125,130-133,138-141
B4=146-149,154-157,162-165,170-173,178-181,186-189
AX=100-103,108-111,116-119,124-127,132-135,140-143   # 4 other cores of every cache group of half A
BX=148-151,156-159,164-167,172-175,180-183,188-191   # the same for half B
GB=/sys/kernel/mm/hugepages/hugepages-1048576kB

busy=$(pgrep -u "$(id -un)" -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|perf|membw')
if [ "$busy" -ne 0 ] || [ -e "$OUT/$NAME.txt" ]; then
  [ -e "$OUT/$NAME.txt" ] && have="exists already" || have="not present"
  echo "$(date -u +%FT%TZ) $NAME not run: $busy kvhello, kvmini, membw or perf processes of ours; output file $NAME.txt $have" |
    tee "$OUT/$NAME.not-run"
  exit 3
fi
cp "$SRC/kvmini4.pt" "$L/kvmini4.pt"

step() { # step <label> <stream CPU list or -> <lab arguments...>
  local label=$1 load=$2; shift 2
  echo "== $label"
  if [ "$load" != "-" ]; then
    "$MEMBW" 6 48 "$load" > "$L/$NAME.membw.tmp" 2>&1 &
    local mp=$!
    sleep 1.5
  fi
  "$L/kvmini4.pt" "$@" || echo "PROBLEM: exit $?"
  if [ "$load" != "-" ]; then
    kill -0 "$mp" 2>/dev/null || echo "PROBLEM: the stream load ended before the lab run"
    wait "$mp"
    echo "stream load on $load: $(tail -1 "$L/$NAME.membw.tmp")"
    awk '$1=="cpu"{s+=$5;n++} END{if(n) printf "stream load per thread %.2f GB/s, %d threads\n", s/n, n}' "$L/$NAME.membw.tmp"
  fi
}
{
  echo "start $(date -u +%FT%TZ) host $(hostname)"
  echo "binary kvmini4.pt $(sha256sum "$L/kvmini4.pt" | cut -c1-16), membw $(sha256sum "$MEMBW" | cut -c1-16)"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "pages of 1 GiB: $(cat $GB/nr_hugepages) in all, $(cat $GB/free_hugepages) free; node 0 free $(cat /sys/devices/system/node/node0/hugepages/hugepages-1048576kB/free_hugepages), node 1 free $(cat /sys/devices/system/node/node1/hugepages/hugepages-1048576kB/free_hugepages)"
  echo "frequency driver: $(cat /sys/devices/system/cpu/cpu98/cpufreq/scaling_driver 2>/dev/null), governor $(cat /sys/devices/system/cpu/cpu98/cpufreq/scaling_governor 2>/dev/null)"
  step "reference: usual list, 24 lab threads, no stream load" - $A2,$B2
  step "half A 12 lab threads, no stream load" - $A2
  step "half A 12 lab threads, 12 stream threads in half B" $B2 $A2
  step "half A 12 lab threads, 24 stream threads in half B" $B4 $A2
  step "half A 12 lab threads, 48 stream threads in half B" 144-191 $A2
  step "half B 12 lab threads, no stream load" - $B2
  step "half B 12 lab threads, 12 stream threads in half A" $A2 $B2
  step "half B 12 lab threads, 24 stream threads in half A" $A4 $B2
  step "half B 12 lab threads, 48 stream threads in half A" 96-143 $B2
  step "1 lab thread CPU 98, 48 stream threads in half B" 144-191 98
  step "1 lab thread CPU 146, 48 stream threads in half A" 96-143 146
  step "2 lab threads CPUs 98-99, 48 stream threads in half B" 144-191 98-99
  step "2 lab threads CPUs 146-147, 48 stream threads in half A" 96-143 146-147
  step "half A 12 lab threads, 24 stream threads on other cores of half A" $AX $A2
  step "half B 12 lab threads, 24 stream threads on other cores of half B" $BX $B2
  step "control: half A 12 lab threads, 48 stream threads on socket 0" 0-47 $A2
  step "control: half B 12 lab threads, 48 stream threads on socket 0" 0-47 $B2
  step "control: W 1088 against 1088, half B 12 lab threads, 48 stream threads in half A" 96-143 $B2 1088 1088
  step "control: W 1088 against 1088, half A 12 lab threads, 48 stream threads in half B" 144-191 $A2 1088 1088
  step "half A 12 lab threads, 48 stream threads in half B, repeat" 144-191 $A2
  step "half B 12 lab threads, 48 stream threads in half A, repeat" 96-143 $B2
  step "reference: usual list, 24 lab threads, no stream load, at the end" - $A2,$B2
  echo "== frequency look (not a timing run): kernel frequency value of the lab CPUs while the usual list runs"
  "$L/kvmini4.pt" $A2,$B2 > "$L/$NAME.freq.tmp" 2>&1 &
  fp=$!
  sleep 0.9
  for c in 98 99 106 107 114 115 122 123 130 131 138 139 146 147 154 155 162 163 170 171 178 179 186 187; do
    echo "freq cpu $c $(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_cur_freq 2>/dev/null)"
  done
  wait "$fp"
  grep '^difference' "$L/$NAME.freq.tmp"
  echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
  echo "end $(date -u +%FT%TZ)"
} > "$OUT/$NAME.txt" 2>&1
rm -f "$L/$NAME.membw.tmp" "$L/$NAME.freq.tmp"
echo "end $(date -u +%FT%TZ); steps $(grep -c '^== ' "$OUT/$NAME.txt") of 23; with a problem: $(grep -c '^PROBLEM' "$OUT/$NAME.txt"); without 1 GiB pages: $(grep -c 'no 1 GiB pages' "$OUT/$NAME.txt")" | tee "$OUT/$NAME.done"
