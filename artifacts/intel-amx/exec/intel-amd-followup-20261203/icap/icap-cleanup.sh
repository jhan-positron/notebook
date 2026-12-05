#!/usr/bin/env bash
# icap-cleanup.sh - the cleanup on delphi-3b35 after the chains of this work, and the state after it.
# It runs ON delphi-3b35:  ssh delphi-3b35 'bash <local copy>/icap-cleanup.sh'
# It removes only huge page files of our account, and only when no process of ours runs (queue, sequencer, engine,
# kvhello, perf) and no statistics mount of an engine of ours is left. A file is removed only when no process of
# ours has it mapped. Files: /dev/hugepages/slice-4-of-8 to slice-7-of-8 (the engines of "--instance 1,2" make
# them) and /dev/hugepages/jhan-kvhello* (kvhello removes its file itself, so none should be left).
# It never touches the files of other accounts, and it changes no kernel setting.
# Words: engine = one process of rinzler, the production server of tron (the inference program under test).
# Huge page file = a file in /dev/hugepages that holds memory pages of 1 GiB.
set -u
date -u +"%FT%TZ on $(hostname)"
q=$(ps -u jhan -o args= | grep -c "[q]ueue-extra.sh\|[i]cap-seq.sh\|[c]hain-3b35-cap.sh"); e=$(ps -u jhan -o args= | grep -c "[b]in/rinzler")
k=$(pgrep -u jhan -x -c kvhello); p=$(pgrep -u jhan -x -c perf); m=$(grep -c "/var/tmp/jhan/.*fuse" /proc/mounts)
echo "queue or chain processes of ours: $q, engine processes of ours: $e, kvhello: $k, perf: $p, statistics mounts of ours: $m"
if [ "$q" != 0 ] || [ "$e" != 0 ] || [ "$k" != 0 ] || [ "$p" != 0 ] || [ "$m" != 0 ]; then
  echo "NO CLEANUP: a process or a mount of ours is left"
else
  for f in /dev/hugepages/slice-4-of-8 /dev/hugepages/slice-5-of-8 /dev/hugepages/slice-6-of-8 /dev/hugepages/slice-7-of-8 /dev/hugepages/jhan-kvhello*; do
    [ -e "$f" ] || continue
    owner=$(stat -c %U "$f")
    if [ "$owner" != jhan ]; then echo "left alone: $f belongs to $owner"; continue; fi
    if grep -qs -F "$f" /proc/[0-9]*/maps 2>/dev/null; then echo "left alone: $f is mapped by a process that we can read"; continue; fi
    rm -f "$f" && echo "removed the huge page file $f (ours, not mapped)"
  done
fi
echo "=== huge page files now"
stat -c '%n %s %U %G %a %y' /dev/hugepages/* 2>/dev/null
grep -H . /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages
echo "=== huge page files before the first run of this work (hugepages-before.txt)"
cat /home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hugepages-before.txt 2>/dev/null
echo "=== capture files of perf left on the local disk"
ls -la /var/tmp/jhan/intel-amd-followup-20261203/tron-cap/*.data /var/tmp/jhan/intel-amd-followup-20261203/hello-cap-tmp/*.data 2>/dev/null || echo "none"
echo "=== kernel settings that this work read (it changed none)"
echo "kernel.perf_event_paranoid = $(cat /proc/sys/kernel/perf_event_paranoid) (jhan set it for the capture; jhan sets it back with: sudo sysctl -w kernel.perf_event_paranoid=4)"
echo "kernel.perf_event_max_sample_rate = $(cat /proc/sys/kernel/perf_event_max_sample_rate) (the kernel lowers this value by itself when samples take too long; compare with the preflight)"
