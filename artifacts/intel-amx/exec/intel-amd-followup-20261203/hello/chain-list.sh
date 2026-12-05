#!/bin/bash
# chain-list.sh <list file> <chain name> - run kvhello ladders from a list, one after the other.
# It runs from a local copy on the test machine. OUT (the results folder) comes from the environment.
# A list line: TAG|CPUS|THREADS|MEM|LEVELS|EXTRA|VARS
#   EXTRA = more kvhello options. VARS = more settings of run-ladder.sh, e.g. "BLOCKS=16 REPS=30".
#   Lines that start with # and empty lines are skipped.
set -u
L=$(dirname "$(readlink -f "$0")")
LIST=${1:?list file}; NAME=${2:?chain name}
: "${OUT:?}"
export BIN=$L/kvhello OUT
while IFS='|' read -r TAG CPUS T MEM LEVELS EXTRA VARS; do
  case "$TAG" in ''|'#'*) continue;; esac
  # shellcheck disable=SC2086
  env TAG="$TAG" CPUS="$CPUS" T="$T" MEM="$MEM" LEVELS="$LEVELS" EXTRA="$EXTRA" $VARS bash "$L/run-ladder.sh"
done < "$LIST"
echo "chain end $(date -u +%FT%TZ)" > "$OUT/chain-$NAME.done"
