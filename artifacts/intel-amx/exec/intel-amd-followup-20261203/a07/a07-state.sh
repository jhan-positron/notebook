#!/usr/bin/env bash
# intel-amd-followup-20261203/a07: read-only state of the test machine, before and after the K-row capture
# (record: exec/intel-amd-followup-20261203/amd-capture.md). It starts no engine, uses no huge page and runs no perf.
# Words: tron = the inference program under test. rinzler = its production server. runtron = its command-line tool.
# Engine = one rinzler or runtron process with its own FPGA cards. Huge page = a memory page of 1 GiB.
# kvhello = the small test program of the main session of this work (exec/intel-amd-followup-20261203/hello).
# What it prints:
#   1. a load sample of 5 s (load-snapshot.py): busy share of all CPUs and of each NUMA node (the CPUs and the memory
#      of one CPU socket), every process above 1 % of one CPU with its account, the open FPGA cards, the logged-in
#      accounts, and the line LOAD-OK or LOAD-REFUSED <reason>. The same script decides before every run.
#   2. engines of any account, searched by command line (tron renames its main thread),
#   3. our own queues, chains, runs and measurement tools,
#   4. the huge page files with size and owner, and the free huge pages per NUMA node,
#   5. the local folders of this work and the free space of the local disk,
#   6. the two kernel settings that perf depends on.
# Usage: bash a07-state.sh        (SETTINGS=<settings file> replaces settings-<host name>.sh of this folder)
set -u
HERE=$(dirname "$(readlink -f "$0")")
# shellcheck disable=SC1090
. "${SETTINGS:-$HERE/settings-$(hostname).sh}" || exit 1
echo "### a07-state on $(hostname) at $(date -u +%FT%TZ)"
echo "--- 1. load sample of 5 s (limits of a run: process of another account $FOREIGN_PROC_LIMIT % of one CPU, all CPUs $BUSY_LIMIT %)"
# shellcheck disable=SC2086
python3 -B "$HERE/load-snapshot.py" 5 "$FOREIGN_PROC_LIMIT" "$BUSY_LIMIT" $CARDS 2>&1
echo "load average (1, 5, 15 minutes; running/all tasks): $(cut -d' ' -f1-4 /proc/loadavg)"
echo "--- 2. engines of any account (command lines with rinzler or runtron)"
# Brackets in the patterns: grep must not match its own command line.
ps -eo user:14,pid,etimes,args --no-headers | grep -E '[b]in/rinzler|[g]en/runtron|[r]untron stream' | cut -c1-220
echo "--- 3. our own queues, chains, runs and measurement tools"
ps -u "$(id -u)" -o pid,etimes,args --no-headers | grep -E '[q]ueue-|[l]2-chain|[l]2-run|[p]erf (record|stat|script)|[k]vhello|[i]bs_parse|[i]bs-kv' | cut -c1-200
echo "--- 4. huge page files (name, bytes, owner, group, mode, time of the last change)"
stat -c '%n %s %U %G %a %y' /dev/hugepages/* 2>/dev/null
for n in /sys/devices/system/node/node[0-9]*; do
  echo "$(basename "$n"): $(cat "$n/hugepages/hugepages-1048576kB/free_hugepages" 2>/dev/null) of $(cat "$n/hugepages/hugepages-1048576kB/nr_hugepages" 2>/dev/null) huge pages of 1 GiB are free"
done
echo "--- 5. local folders"
ls -la "$BINROOT/intel-amd-followup-20261203/" 2>/dev/null
ls -la "$BINROOT/intel-amd-followup-20261203/tron-cap/" 2>/dev/null
ls -d "$BINROOT"/l2-arm-E/* 2>/dev/null
df -h "$BINROOT" 2>/dev/null | tail -1
echo "--- 6. kernel settings for perf: nmi_watchdog $(cat /proc/sys/kernel/nmi_watchdog 2>/dev/null), perf_event_paranoid $(cat /proc/sys/kernel/perf_event_paranoid 2>/dev/null), perf_event_mlock_kb $(cat /proc/sys/kernel/perf_event_mlock_kb 2>/dev/null), kernel $(uname -r)"
echo "### end of a07-state $(date -u +%FT%TZ)"
