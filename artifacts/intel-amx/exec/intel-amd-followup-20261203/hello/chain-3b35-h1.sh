#!/bin/bash
# chain-3b35-h1.sh - first kvhello chain on delphi-3b35 (our CPUs 96-143, memory node 1).
# Four ladders, one after the other: 16 threads with 1 GiB pages, 48 threads with 1 GiB pages,
# 16 threads with 4 KiB pages, 16 threads with transparent 2 MiB pages.
set -u
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/delphi-3b35/hello
export BIN=$L/kvhello OUT
run() { TAG=$1 CPUS=$2 T=$3 MEM=$4 bash $L/run-ladder.sh; }
run t16-1g  96-111 16 file:/dev/hugepages/jhan-kvhello
run t48-1g  96-143 48 file:/dev/hugepages/jhan-kvhello
run t16-4k  96-111 16 4k
run t16-thp 96-111 16 thp
echo "chain end $(date -u +%FT%TZ)" > $OUT/chain-h1.done
