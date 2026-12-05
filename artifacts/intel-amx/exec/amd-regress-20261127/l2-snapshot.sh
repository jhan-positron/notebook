#!/usr/bin/env bash
# amd-regress-20261127: one read-only snapshot of the rinzler engines of this account while they serve a load.
# Words: rinzler = the production server of tron (the inference program under test). Engine = one rinzler process.
# NUMA node = the memory of one CPU socket. numa_maps = the kernel's list of the memory areas of a process with
# the pages per NUMA node.
# Per engine: the command line, the memory areas above 64 MiB with their pages per NUMA node, the totals per node
# for huge pages and for normal pages, and the threads grouped by name with the CPUs that they ran on last.
# The script reads files under /proc of our own processes. It changes nothing.
# Usage: bash l2-snapshot.sh   (prints to standard output)
set -u
echo "### l2-snapshot on $(hostname) $(date -u +%FT%TZ)"
for pid in $(pgrep -u "$(id -u)" -f '[b]in/rinzler -m'); do
  echo "== engine pid $pid: $(tr '\0' ' ' </proc/$pid/cmdline | cut -c1-260)"
  echo "   exe: $(readlink /proc/$pid/exe); allowed CPUs of the main thread: $(awk '/Cpus_allowed_list/{print $2}' /proc/$pid/status); memory policy lines: $(grep -c . /proc/$pid/numa_maps)"
  awk '
    { n0 = 0; n1 = 0; kb = 4
      for (i = 2; i <= NF; i++) { if ($i ~ /^N0=/) n0 = substr($i, 4) + 0; if ($i ~ /^N1=/) n1 = substr($i, 4) + 0; if ($i ~ /^kernelpagesize_kB=/) kb = substr($i, 19) + 0 }
      mib0 = n0 * kb / 1024; mib1 = n1 * kb / 1024
      if (kb > 4) { h0 += mib0; h1 += mib1 } else { s0 += mib0; s1 += mib1 }
      if (mib0 + mib1 >= 64) { name = "anon"; for (i = 2; i <= NF; i++) if ($i ~ /^file=/) name = substr($i, 6); if ($0 ~ / heap/) name = "heap"; if ($0 ~ / stack/) name = "stack"
        printf "   area %s policy=%s pagesize=%d kB node0=%.0f MiB node1=%.0f MiB %s\n", $1, $2, kb, mib0, mib1, name } }
    END { printf "   total in huge pages: node0=%.0f MiB node1=%.0f MiB; total in normal pages: node0=%.0f MiB node1=%.0f MiB\n", h0, h1, s0, s1 }' /proc/$pid/numa_maps
  for t in /proc/$pid/task/*; do
    echo "$(cat "$t/comm" 2>/dev/null | sed -E 's/[0-9]+/N/g') cpu=$(awk '{print $(NF-13)}' "$t/stat" 2>/dev/null)"
  done | awk '{ n[$1]++; c[$1] = c[$1] " " substr($2, 5) } END { for (k in n) printf "   threads %-22s x%-3d last CPUs:%s\n", k, n[k], c[k] }' | sort | cut -c1-330
done
