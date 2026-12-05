#!/usr/bin/env bash
# kprefetch-pr-20261204: after the last queue, remove the huge page files of our account that no process maps.
# It runs ON delphi-3b35. It removes nothing else: the staged builds and the script copy stay on the local disk.
# It stops when a queue, an engine or a runtron of our account still runs.
# Words: runtron = the command-line tool of tron (the inference program under test). A run of runtron leaves its
# huge page files /dev/hugepages/slice-<n>-of-8 behind. rt-one.sh removes them before the next run with the same
# test as here (owned by us, mapped by no process), so only the files of the last run are left.
set -u
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only (here: $(hostname))"; exit 1; }
echo "$(ts) on $(hostname): cleanup after the last queue"
n=$(ps -u "$(id -u)" -o args= | grep -c -E "[q]ueue-extra.sh|[l]2-chain.sh|[b]in/rinzler|[g]en/runtron|[q]ueue-3b35-s7.sh")
[ "$n" -eq 0 ] || { echo "a queue, an engine or a runtron of our account still runs ($n): nothing removed"; exit 1; }
free() { cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages | tr '\n' ' '; }
echo "free huge pages of 1 GiB per NUMA node before: $(free)"
for f in /dev/hugepages/slice-*-of-8; do
  [ -e "$f" ] && [ -O "$f" ] && ! fuser -s "$f" 2>/dev/null && rm -f "$f" && echo "$(ts) removed huge page file $f (unmapped, ours)"
done
echo "free huge pages of 1 GiB per NUMA node after: $(free)"
ls -la /dev/hugepages/ | tail -n +2 | cut -c1-120
