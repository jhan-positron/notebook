#!/usr/bin/env bash
# intel-amd-diff-20261202: smoke checks for the 14 runs of specs/pre-test1b.spec on andoria-b1a3. The run list holds
# runs of four kinds, and each kind has its own expected values, so smoke-check-spec.sh runs once per kind.
# It reads only stored files of the shared results folder.
# Words: arm B = build E with 55 workers. Cell I = cell H with 16 huge pages. Arm Y2, arm Y = probe builds with
# block timers. Layout = the name of the huge page layout in the run script.
# Usage: smoke-check-pre1b.sh      Last line: PRE1B-SMOKE: all kinds passed, or PRE1B-SMOKE: <n> kinds failed.
set -u
HERE=$(dirname "$(readlink -f "$0")")
SPEC=$HERE/specs/pre-test1b.spec
TMP=$(mktemp -d)
bad=0
kind() {  # kind <title> <pattern of cell|arm in the run list> <options of smoke-check.py>
  local title=$1 pat=$2; shift 2
  grep -E "^[0-9]+\|$pat\|" "$SPEC" >"$TMP/part.spec"
  echo "##### $title: $(wc -l <"$TMP/part.spec") runs"
  bash "$HERE/smoke-check-spec.sh" "$TMP/part.spec" "$@" | tee "$TMP/out.txt" | grep -E "^===|FAIL|SMOKE-CHECK|worker CPUs|tick rate"
  grep -q "SMOKE-CHECK-SPEC: all" "$TMP/out.txt" || bad=$((bad + 1))
}
kind "arm B in cell H (55 workers, 44 huge pages)" "H\|B" --engines "0,2" --users 4 --hugepages 44 --workers 55 --sha fbd8a277d9bb7059 --layout TP4A
kind "arm B in cell I (55 workers, 16 huge pages)" "I\|B" --engines "0,2" --users 4 --hugepages 16 --workers 55 --sha fbd8a277d9bb7059 --layout TP4A16
kind "build Y2 in cell H (smoke and calibration runs of test 7)" "H\|Y2" --engines "0,2" --users 4 --hugepages 44 --workers 70 --sha e1f1d51e6634157d --layout TP4A --probe
kind "build Y in cell H (smoke run of the AMD side of test 2)" "H\|Y" --engines "0,2" --users 4 --hugepages 44 --workers 70 --sha a0b197549f9e764e --layout TP4A --probe
# Arm B: the changed resource map drops 15 CPUs of engine 0,2 (record, section "Test 1b"). None of them may carry a worker.
for run in H__B__p43991 I__B__p44991; do
  f=$HERE/../results/amd-mech-20261130/andoria-b1a3/l2/logs/$run.0-2.threads
  hit=$(awk '$2 ~ /-worker$/ { sub("allowed=", "", $4); print $4 }' "$f" 2>/dev/null | grep -cxE "4|8|9|10|12|13|14|48|52|56|57|58|60|61|62")
  n=$(awk '$2 ~ /-worker$/' "$f" 2>/dev/null | wc -l)
  if [ "$n" -eq 55 ] && [ "$hit" -eq 0 ]; then echo "PASS $run: 55 workers, none on a dropped CPU"; else echo "FAIL $run: $n workers, $hit on a dropped CPU"; bad=$((bad + 1)); fi
done
rm -rf "$TMP"
if [ "$bad" -eq 0 ]; then echo "PRE1B-SMOKE: all kinds passed"; else echo "PRE1B-SMOKE: $bad kinds failed"; fi
