#!/usr/bin/env bash
# amd-regress-20261127: summarize all trace captures of one host and one cell per arm (trace-summary.py), then
# compare the arms span by span (trace-compare.py). Runs ON delphi-3b35 (it has the pinned trace processor), on
# our CPUs only, at low priority. It reads the trace files from the shared results folder and writes next to them.
# Words: arm = one rinzler file under test; trace capture = tron's own recording of its application events.
# Usage: HOST=andoria-07 CELL=G ARMS="x y X Y" PAIRS="x:y X:Y y:Y x:X" bash trace-all.sh
set -u
HOST=${HOST:?}; CELL=${CELL:-G}; ARMS=${ARMS:-"x y X Y"}; PAIRS=${PAIRS:-"x:y X:Y y:Y x:X"}
S=$(dirname "$(readlink -f "$0")")
R=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/$HOST/l2/traces
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only"; exit 1; }
pids=""
for arm in $ARMS; do
  files=$(ls "$R"/${CELL}__${arm}__p*.trace.gz 2>/dev/null)
  [ -n "$files" ] || { echo "no traces for arm $arm"; continue; }
  nice -n 10 taskset -c 96-143 python3 -B "$S/trace-summary.py" $files --json "$R/summary-$CELL-$arm.json" --top 12 >"$R/summary-$CELL-$arm.txt" 2>&1 &
  pids="$pids $!"
done
for p in $pids; do wait "$p"; done
for arm in $ARMS; do grep -E "^==|capture window" "$R/summary-$CELL-$arm.txt" 2>/dev/null | cut -c1-200; done
for pair in $PAIRS; do
  a=${pair%%:*}; b=${pair##*:}
  [ -e "$R/summary-$CELL-$a.json" ] && [ -e "$R/summary-$CELL-$b.json" ] || continue
  echo; echo "##### arm A = $a, arm B = $b (cell $CELL, host $HOST)"
  python3 -B "$S/trace-compare.py" --a "$R/summary-$CELL-$a.json" --b "$R/summary-$CELL-$b.json" --top 28 --json "$R/compare-$CELL-$a-$b.json" | tee "$R/compare-$CELL-$a-$b.txt"
done
