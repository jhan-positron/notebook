#!/usr/bin/env bash
# amd-mech-20261130: functional test of the two switches of probe build D, on the build machine.
# Words: tron = the inference program under test. Build D = the probe build in which the softmax step of the
# attention kernel can write an array of its own (TRON_PROBE_EXP_SEPARATE, placed by TRON_PROBE_E_OFFSET) and in
# which a fence can stand at every key token of the dot-product loop (TRON_PROBE_TOKEN_FENCE: 1 mfence, 2 lfence).
# t_llama_unit = a unit test of tron that drives the attention kernel and compares its result with a reference.
# Expected: every run with a valid setting passes, because neither switch changes a result. The value 3 for
# TRON_PROBE_TOKEN_FENCE is outside the range, and the program must refuse it at start.
# It runs INSIDE the container claude-dev on sw-dev-01: ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file>'
# Output: exec/results/amd-mech-20261130/build/d-switch-test.txt. Last line: "D-SWITCH-TEST: ok" or "... FAILED <n>".
set -u
WT=/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-d
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build
OUT=$RES/d-switch-test.txt
WORK=$RES/d-switch-test.logs
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
BIN=$WT/gen/t_llama_unit
[ -x "$BIN" ] || { echo "no test binary $BIN"; exit 1; }
mkdir -p "$WORK"
exec >"$OUT" 2>&1
echo "=== switch test of build D, $(date -u +%FT%TZ), tree at $(git -C "$WT" rev-parse --short=10 HEAD), sha256 of the test binary $(sha256sum "$BIN" | cut -c1-16)"
bad=0
one() {  # one <exp separate> <e offset> <token fence> <s offset> <w_is_s 0 or 1> <expected: pass or refuse>
  local sep=$1 eoff=$2 fence=$3 off=$4 one_array=$5 want=$6 log=$WORK/sep$1-e$2-fence$3-s$4-one$5.log rc got t0
  t0=$(date +%s)
  ( cd "$WT/gen" && env TRON_PROBE_EXP_SEPARATE=$sep TRON_PROBE_E_OFFSET=$eoff TRON_PROBE_TOKEN_FENCE=$fence TRON_PROBE_S_OFFSET=$off TRON_PROBE_W_IS_S=$one_array TRON_PROBE_W_LAYOUT=rows TRON_PROBE_W_OFFSET=1280 nice -n10 timeout 900 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then got=pass; elif grep -q "TRON_PROBE_TOKEN_FENCE=.* must be a number from 0 to 2" "$log"; then got=refuse; else got=fail; fi
  local line="softmax array of its own $sep at $eoff, token fence $fence, s_pages at $off, one array $one_array: exit code $rc in $(( $(date +%s) - t0 )) s, $(grep -E 'test cases|All tests passed' "$log" | tail -1 | cut -c1-90), switch lines: $(grep -m1 'softmax step writes' "$log" | cut -c13-70); $(grep -m1 'fence at every key token' "$log" | cut -c13-50)"
  if [ "$got" = "$want" ]; then echo "OK   (expected $want) $line"; else echo "BAD  (expected $want, got $got) $line"; bad=$((bad + 1)); fi
}
one 1 1280 0 512 1 pass
one 1 1280 0 2304 0 pass
one 1 512 0 512 1 pass
one 1 4032 0 0 1 pass
one 0 2048 1 512 1 pass
one 0 2048 2 2304 0 pass
one 1 0 1 4032 1 pass
one 0 2048 3 512 1 refuse
if [ $bad -eq 0 ]; then echo "D-SWITCH-TEST: ok"; else echo "D-SWITCH-TEST: FAILED $bad"; fi
