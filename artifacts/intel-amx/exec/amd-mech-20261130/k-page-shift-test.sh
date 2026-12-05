#!/usr/bin/env bash
# amd-mech-20261130: functional test of the switch TRON_PROBE_S_PAGE of probe build K, on the build machine.
# Words: tron = the inference program under test. Build K = the probe build that can move the score array s_pages of
# the attention kernel by whole memory pages inside a larger buffer. t_llama_unit = a unit test of tron that drives
# the attention kernel and compares its result with a reference.
# The test binary runs with three page shifts, each with one array and with two arrays. Expected: every run passes.
# A page shift of 32 is outside the range, and the program must refuse it at start.
# It runs INSIDE the container claude-dev on sw-dev-01: ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file>'
# Output: exec/results/amd-mech-20261130/build/k-page-shift-test.txt. Last line: "K-PAGE-SHIFT-TEST: ok" or "... FAILED <n>".
set -u
WT=/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-k
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build
OUT=$RES/k-page-shift-test.txt
WORK=$RES/k-page-shift-test.logs
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
BIN=$WT/gen/t_llama_unit
[ -x "$BIN" ] || { echo "no test binary $BIN"; exit 1; }
mkdir -p "$WORK"
exec >"$OUT" 2>&1
echo "=== page shift test of build K, $(date -u +%FT%TZ), tree at $(git -C "$WT" rev-parse --short=10 HEAD), sha256 of the test binary $(sha256sum "$BIN" | cut -c1-16)"
bad=0
one() {  # one <page shift> <s offset> <w_is_s 0 or 1> <expected: pass or refuse>
  local shift=$1 off=$2 one_array=$3 want=$4 log=$WORK/shift$1-s$2-one$3.log rc got t0
  t0=$(date +%s)
  ( cd "$WT/gen" && env TRON_PROBE_S_PAGE=$shift TRON_PROBE_S_OFFSET=$off TRON_PROBE_W_IS_S=$one_array TRON_PROBE_W_LAYOUT=rows TRON_PROBE_W_OFFSET=1280 nice -n10 timeout 900 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then got=pass; elif grep -q "TRON_PROBE_S_PAGE=.* must be a number from 0 to 31" "$log"; then got=refuse; else got=fail; fi
  local line="page shift $shift, s_pages at $off, one array $one_array: exit code $rc in $(( $(date +%s) - t0 )) s, $(grep -E 'test cases|All tests passed' "$log" | tail -1 | cut -c1-90), shift line: $(grep -m1 'shifted by' "$log" | cut -c1-60)"
  if [ "$got" = "$want" ]; then echo "OK   (expected $want) $line"; else echo "BAD  (expected $want, got $got) $line"; bad=$((bad + 1)); fi
}
one 31 512 1 pass
one 31 512 0 pass
one 16 2304 1 pass
one 16 4032 0 pass
one 1 4032 1 pass
one 1 0 0 pass
one 32 512 1 refuse
if [ $bad -eq 0 ]; then echo "K-PAGE-SHIFT-TEST: ok"; else echo "K-PAGE-SHIFT-TEST: FAILED $bad"; fi
