#!/usr/bin/env bash
# amd-mech-20261130: functional test of the two switches of probe build C, on the build machine.
# Words: tron = the inference program under test. Build C = the probe build in which the attention kernel can read
# cache lines directly before the array that the softmax step writes (TRON_PROBE_E_PREFIX) and directly after it
# (TRON_PROBE_E_OVERRUN). Both switches need TRON_PROBE_EXP_SEPARATE=1 (the softmax step writes e_pages, an array of
# its own, placed by TRON_PROBE_E_OFFSET). t_llama_unit = a unit test of tron that drives the attention kernel and
# compares its result with a reference.
# Expected: every run with a valid setting passes, because the reads change no result. The value 65 is outside the
# range, and a switch without TRON_PROBE_EXP_SEPARATE=1 has no array to read around: the program must refuse both
# at start.
# It runs INSIDE the container claude-dev on sw-dev-01: ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file>'
# Output: exec/results/amd-mech-20261130/build/c-switch-test.txt. Last line: "C-SWITCH-TEST: ok" or "... FAILED <n>".
set -u
WT=/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-c
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build
OUT=$RES/c-switch-test.txt
WORK=$RES/c-switch-test.logs
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
BIN=$WT/gen/t_llama_unit
[ -x "$BIN" ] || { echo "no test binary $BIN"; exit 1; }
mkdir -p "$WORK"
exec >"$OUT" 2>&1
echo "=== switch test of build C, $(date -u +%FT%TZ), tree at $(git -C "$WT" rev-parse --short=10 HEAD), sha256 of the test binary $(sha256sum "$BIN" | cut -c1-16)"
bad=0
one() {  # one <exp separate> <e offset> <prefix lines> <overrun lines> <s offset> <expected: pass or refuse>
  local sep=$1 eoff=$2 pre=$3 over=$4 off=$5 want=$6 log=$WORK/sep$1-e$2-pre$3-over$4-s$5.log rc got t0
  t0=$(date +%s)
  ( cd "$WT/gen" && env TRON_PROBE_EXP_SEPARATE=$sep TRON_PROBE_E_OFFSET=$eoff TRON_PROBE_E_PREFIX=$pre TRON_PROBE_E_OVERRUN=$over TRON_PROBE_S_OFFSET=$off TRON_PROBE_W_IS_S=1 TRON_PROBE_W_LAYOUT=rows TRON_PROBE_W_OFFSET=1280 nice -n10 timeout 900 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then got=pass; elif grep -q "must be a number from 0 to 64\|needs TRON_PROBE_EXP_SEPARATE=1" "$log"; then got=refuse; else got=fail; fi
  local line="softmax array of its own $sep at $eoff, $pre lines before, $over lines after, s_pages at $off: exit code $rc in $(( $(date +%s) - t0 )) s, $(grep -E 'test cases|All tests passed' "$log" | tail -1 | cut -c1-90), switch lines: $(grep -m1 'TRON_PROBE_E_PREFIX' "$log" | cut -c13-70); $(grep -m1 'TRON_PROBE_E_OVERRUN' "$log" | cut -c13-70)"
  if [ "$got" = "$want" ]; then echo "OK   (expected $want) $line"; else echo "BAD  (expected $want, got $got) $line"; bad=$((bad + 1)); fi
}
one 1 512 0 16 2304 pass
one 1 2304 0 36 2304 pass
one 1 1280 12 0 2304 pass
one 1 4032 64 64 512 pass
one 1 0 64 64 0 pass
one 1 1280 0 0 2304 pass
one 0 2048 4 0 512 refuse
one 1 1280 0 65 2304 refuse
if [ $bad -eq 0 ]; then echo "C-SWITCH-TEST: ok"; else echo "C-SWITCH-TEST: FAILED $bad"; fi
