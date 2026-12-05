#!/usr/bin/env bash
# amd-mech-20261130: functional test of the switch of probe build Y, on the build machine.
# Words: tron = the inference program under test. Build Y = the probe build in which the attention kernel can ask
# for every cache line of the arrays that the softmax step writes, with a prefetch request before the softmax step
# (TRON_PROBE_E_TOUCH=1). The switch needs TRON_PROBE_EXP_SEPARATE=1. t_llama_unit = a unit test of tron that drives
# the attention kernel and compares its result with a reference.
# Expected: every run with a valid setting passes, because a prefetch request changes no result. The switch without
# TRON_PROBE_EXP_SEPARATE=1 must be refused at start.
# It runs INSIDE the container claude-dev on sw-dev-01: ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file>'
# Output: exec/results/amd-mech-20261130/build/y-switch-test.txt. Last line: "Y-SWITCH-TEST: ok" or "... FAILED <n>".
set -u
WT=/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-y
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build
OUT=$RES/y-switch-test.txt
WORK=$RES/y-switch-test.logs
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
BIN=$WT/gen/t_llama_unit
[ -x "$BIN" ] || { echo "no test binary $BIN"; exit 1; }
mkdir -p "$WORK"
exec >"$OUT" 2>&1
echo "=== switch test of build Y, $(date -u +%FT%TZ), tree at $(git -C "$WT" rev-parse --short=10 HEAD), sha256 of the test binary $(sha256sum "$BIN" | cut -c1-16)"
bad=0
one() {  # one <exp separate> <touch> <e offset> <split> <expected: pass or refuse>
  local sep=$1 touch=$2 eoff=$3 split=$4 want=$5 log=$WORK/sep$1-touch$2-e$3-split$4.log rc got t0
  t0=$(date +%s)
  ( cd "$WT/gen" && env TRON_PROBE_EXP_SEPARATE=$sep TRON_PROBE_E_TOUCH=$touch TRON_PROBE_E_OFFSET=$eoff TRON_PROBE_E_SPLIT=$split TRON_PROBE_E2_OFFSET=512 TRON_PROBE_S_OFFSET=2304 TRON_PROBE_W_IS_S=1 TRON_PROBE_W_LAYOUT=rows TRON_PROBE_W_OFFSET=1280 nice -n10 timeout 900 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then got=pass; elif grep -q "TRON_PROBE_E_TOUCH needs TRON_PROBE_EXP_SEPARATE=1" "$log"; then got=refuse; else got=fail; fi
  local line="softmax array of its own $sep, prefetch request $touch, e_pages at $eoff, rows from $split on in the second array: exit code $rc in $(( $(date +%s) - t0 )) s, $(grep -E 'test cases|All tests passed' "$log" | tail -1 | cut -c1-90), switch line: $(grep -m1 'prefetch of the softmax arrays\|E_TOUCH needs' "$log" | cut -c13-100)"
  if [ "$got" = "$want" ]; then echo "OK   (expected $want) $line"; else echo "BAD  (expected $want, got $got) $line"; bad=$((bad + 1)); fi
}
one 1 1 512 0 pass
one 1 1 1280 8 pass
one 1 1 4032 1 pass
one 1 0 512 0 pass
one 0 1 2048 0 refuse
if [ $bad -eq 0 ]; then echo "Y-SWITCH-TEST: ok"; else echo "Y-SWITCH-TEST: FAILED $bad"; fi
