#!/usr/bin/env bash
# amd-mech-20261130: functional test of the switch of probe build O, on the build machine.
# Words: tron = the inference program under test. Build O = the probe build in which the softmax step of the
# attention kernel can write the rows of the query heads from k on to a second array (TRON_PROBE_E_SPLIT=k, the
# second array e2_pages is placed by TRON_PROBE_E2_OFFSET). The switch needs TRON_PROBE_EXP_SEPARATE=1 (the softmax
# step writes e_pages, an array of its own, placed by TRON_PROBE_E_OFFSET). t_llama_unit = a unit test of tron that
# drives the attention kernel and compares its result with a reference.
# Expected: every run with a valid setting passes, because the place of a row changes no result. A wrong choice of
# the row in one of the two arrays would change the result, and the test would fail. The value 17 is outside the
# range, and the switch without TRON_PROBE_EXP_SEPARATE=1 has no array to split: the program must refuse both.
# It runs INSIDE the container claude-dev on sw-dev-01: ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file>'
# Output: exec/results/amd-mech-20261130/build/o-switch-test.txt. Last line: "O-SWITCH-TEST: ok" or "... FAILED <n>".
set -u
WT=/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-o
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build
OUT=$RES/o-switch-test.txt
WORK=$RES/o-switch-test.logs
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
BIN=$WT/gen/t_llama_unit
[ -x "$BIN" ] || { echo "no test binary $BIN"; exit 1; }
mkdir -p "$WORK"
exec >"$OUT" 2>&1
echo "=== switch test of build O, $(date -u +%FT%TZ), tree at $(git -C "$WT" rev-parse --short=10 HEAD), sha256 of the test binary $(sha256sum "$BIN" | cut -c1-16)"
bad=0
one() {  # one <exp separate> <split> <e offset> <e2 offset> <s offset> <expected: pass or refuse>
  local sep=$1 split=$2 eoff=$3 e2off=$4 off=$5 want=$6 log=$WORK/sep$1-split$2-e$3-e2$4-s$5.log rc got t0
  t0=$(date +%s)
  ( cd "$WT/gen" && env TRON_PROBE_EXP_SEPARATE=$sep TRON_PROBE_E_SPLIT=$split TRON_PROBE_E_OFFSET=$eoff TRON_PROBE_E2_OFFSET=$e2off TRON_PROBE_S_OFFSET=$off TRON_PROBE_W_IS_S=1 TRON_PROBE_W_LAYOUT=rows TRON_PROBE_W_OFFSET=1280 nice -n10 timeout 900 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then got=pass; elif grep -q "must be a number from 0 to 16\|needs TRON_PROBE_EXP_SEPARATE=1" "$log"; then got=refuse; else got=fail; fi
  local line="softmax array of its own $sep, rows from $split on in the second array, e_pages at $eoff, e2_pages at $e2off, s_pages at $off: exit code $rc in $(( $(date +%s) - t0 )) s, $(grep -E 'test cases|All tests passed' "$log" | tail -1 | cut -c1-90), switch lines: $(grep -m1 'softmax rows from' "$log" | cut -c13-80); $(grep -m1 'e2_pages offset' "$log" | cut -c13-50)"
  if [ "$got" = "$want" ]; then echo "OK   (expected $want) $line"; else echo "BAD  (expected $want, got $got) $line"; bad=$((bad + 1)); fi
}
one 1 8 512 1280 2304 pass
one 1 8 1280 512 2304 pass
one 1 1 0 4032 2304 pass
one 1 15 4032 0 512 pass
one 1 16 1280 512 2304 pass
one 1 2 1280 1280 2304 pass
one 1 0 1280 2048 2304 pass
one 0 8 2048 2048 512 refuse
one 1 17 1280 2048 2304 refuse
if [ $bad -eq 0 ]; then echo "O-SWITCH-TEST: ok"; else echo "O-SWITCH-TEST: FAILED $bad"; fi
