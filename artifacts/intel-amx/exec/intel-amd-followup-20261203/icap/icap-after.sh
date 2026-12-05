#!/usr/bin/env bash
# icap-after.sh - the state of delphi-3b35 after the chains of the Intel capture (record ../intel-capture.md,
# section 14.5). It runs ON delphi-3b35:  ssh delphi-3b35 'bash <local copy>/icap-after.sh'
# It takes the place of icap-cleanup.sh for the capture of 2026-12-04: the huge page files of the engines
# (/dev/hugepages/slice-4-of-8 to slice-7-of-8) STAY, because the next queue of the main session uses them.
# It removes only files /dev/hugepages/jhan-kvhello* of our account (kvhello removes its file itself, so none
# should be left), and only when no process of ours runs and no process that we can read has the file mapped.
# It never touches the files of other accounts, and it changes no kernel setting.
# Words: engine = one process of rinzler, the production server of tron (the inference program under test).
# kvhello, kvmini4 = the small test programs of ../hello. Huge page file = a file in /dev/hugepages that holds
# memory pages of 1 GiB.
set -u
D=/var/tmp/jhan/intel-amd-followup-20261203
date -u +"%FT%TZ on $(hostname)"
q=$(ps -u jhan -o args= | grep -c "[q]ueue-extra.sh\|[i]cap-seq.sh\|[c]hain-3b35-cap\|[k]vmini4-3b35\|[l]2-chain.sh\|[l]2-run.sh"); e=$(ps -u jhan -o args= | grep -c "[b]in/rinzler")
k=$(pgrep -u jhan -x -c 'kvhello(\..*)?|kvmini4?(\..*)?|membw(\..*)?|spsample'); p=$(pgrep -u jhan -x -c perf); m=$(grep -c "/var/tmp/jhan/.*fuse" /proc/mounts)
echo "queue or chain processes of ours: $q, engine processes of ours: $e, kvhello or kvmini: $k, perf: $p, statistics mounts of ours: $m"
if [ "$q" != 0 ] || [ "$e" != 0 ] || [ "$k" != 0 ] || [ "$p" != 0 ] || [ "$m" != 0 ]; then
  echo "NO REMOVAL: a process or a mount of ours is left"
else
  for f in /dev/hugepages/jhan-kvhello*; do
    [ -e "$f" ] || continue
    owner=$(stat -c %U "$f")
    if [ "$owner" != jhan ]; then echo "left alone: $f belongs to $owner"; continue; fi
    if grep -qs -F "$f" /proc/[0-9]*/maps 2>/dev/null; then echo "left alone: $f is mapped by a process that we can read"; continue; fi
    rm -f "$f" && echo "removed the huge page file $f (ours, not mapped)"
  done
fi
echo "=== all processes of the account jhan now"
ps -u jhan -o pid=,etime=,psr=,args= | cut -c1-160
echo "=== huge page files now"
stat -c '%n %s %U %G %a %y' /dev/hugepages/* 2>/dev/null
grep -H . /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages
echo "=== huge page files before the first run of the capture (tron-cap/hugepages-before.txt)"
cat /home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/tron-cap/hugepages-before.txt 2>/dev/null
echo "=== capture files of perf left on the local disk"
ls -la "$D"/tron-cap/*.data "$D"/hello-cap-tmp/*.data "$D"/hello/cap3/tmp/*.data 2>/dev/null || echo "none"
echo "=== local folders"
ls -la "$D" | tail -n +2 | cut -c1-120
ls -d /var/tmp/jhan/l2-arm-* 2>/dev/null | tr '\n' ' '; echo
df -h /var/tmp | tail -1
echo "=== kernel settings that this work read (it changed none)"
echo "kernel.perf_event_paranoid = $(cat /proc/sys/kernel/perf_event_paranoid)"
echo "kernel.perf_event_max_sample_rate = $(cat /proc/sys/kernel/perf_event_max_sample_rate) (the kernel lowers this value by itself when samples take too long; compare with the preflight)"
echo "load average $(cut -d' ' -f1-3 /proc/loadavg)"
