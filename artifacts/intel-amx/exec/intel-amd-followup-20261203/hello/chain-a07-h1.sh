#!/bin/bash
# chain-a07-h1.sh - first kvhello ladder on the AMD machine andoria-07 (socket 1, the socket with the full memory).
# It runs from a local copy on the machine. Results go to the shared results folder.
L=/var/tmp/jhan/intel-amd-followup-20261203/hello
OUT=$HOME/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/andoria-07/hello
export BIN=$L/kvhello OUT
run() { TAG=$1 CPUS=$2 T=$3 MEM=$4 bash $L/run-ladder.sh; }
run t16-1g  96-111 16 file:/dev/hugepages/jhan-kvhello
run t48-1g  96-143 48 file:/dev/hugepages/jhan-kvhello
run t72-1g  96-167 72 file:/dev/hugepages/jhan-kvhello
run t16-4k  96-111 16 4k
run t16-thp 96-111 16 thp
echo "chain end $(date -u +%FT%TZ)" > $OUT/chain-h1.done
