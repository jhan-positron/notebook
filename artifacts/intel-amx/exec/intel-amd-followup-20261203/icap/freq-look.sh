#!/bin/bash
# freq-look.sh - frequency look on delphi-3b35 (the Intel test machine). NOT a timed run: its times are not a result.
# It starts kvhello (the small test program that imitates the attention kernel of tron) at level 4 with 48 threads
# on our CPUs 96-143 as a load, and reads the frequency of each of these CPUs three times from sysfs
# (cpufreq/scaling_cur_freq, in kHz, read only). Start it through icap/h3b35.sh r5, which pins this script to our
# side CPUs 72-74 (the worker threads pin themselves; the main thread of kvhello sleeps while it waits).
# Why: the CPUs 108, 109, 126 and 127 run a visit in about 0.73 times the time of the other worker CPUs.
set -u
L=/var/tmp/jhan/intel-amd-followup-20261203/hello/h4
echo "start $(date -u +%FT%TZ) host $(hostname), this script on the CPUs $(taskset -cp $$ | sed 's/.*: //')"
echo "load: kvhello -L 4 -t 48 -c 96-143, one setting (S and Q at 2,304, W at 1,088), 1,200 repetitions"
"$L/kvhello" -L 4 -t 48 -c 96-143 -m file:/dev/hugepages/jhan-kvhello -b 4096 -n 1024 -r 1200 -x -d 211 \
  -s 2304:2304:1088 > "$L/freq-load.txt" 2> "$L/freq-load.err" &
pid=$!
for i in 1 2 3; do
  sleep 4
  echo "sample $i $(date -u +%FT%TZ) load process alive: $(kill -0 $pid 2>/dev/null && echo yes || echo no)"
  for c in $(seq 96 143); do echo -n "$c:$(cat /sys/devices/system/cpu/cpu$c/cpufreq/scaling_cur_freq) "; done; echo
done
wait $pid
echo "load exit $?, R lines $(grep -c '^R ' "$L/freq-load.txt"), $(grep -m1 'KernelPageSize' "$L/freq-load.txt")"
echo "end $(date -u +%FT%TZ)"
