#!/usr/bin/env bash
# amd-mech-20261130: functional test of the two switches of probe build N, on the build machine.
# Words: tron = the inference program under test. Build N = the probe build with a prefetch request for the score
# lines of the attention kernel (TRON_PROBE_S_PREFETCH) and a fill of the score rows from the last query head down
# (TRON_PROBE_FILL_DOWN). t_llama_unit = a unit test of tron that drives the attention kernel and compares its
# result with a reference.
# Expected: every run with a valid setting passes, because neither switch changes a result. The value 16 for
# TRON_PROBE_S_PREFETCH is outside the range, and the program must refuse it at start.
# It runs INSIDE the container claude-dev on sw-dev-01: ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file>'
# Output: exec/results/amd-mech-20261130/build/n-switch-test.txt. Last line: "N-SWITCH-TEST: ok" or "... FAILED <n>".
set -u
WT=/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-n
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build
OUT=$RES/n-switch-test.txt
WORK=$RES/n-switch-test.logs
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
BIN=$WT/gen/t_llama_unit
[ -x "$BIN" ] || { echo "no test binary $BIN"; exit 1; }
mkdir -p "$WORK"
exec >"$OUT" 2>&1
echo "=== switch test of build N, $(date -u +%FT%TZ), tree at $(git -C "$WT" rev-parse --short=10 HEAD), sha256 of the test binary $(sha256sum "$BIN" | cut -c1-16)"
bad=0
one() {  # one <s prefetch> <fill down> <s offset> <w_is_s 0 or 1> <expected: pass or refuse>
  local pf=$1 down=$2 off=$3 one_array=$4 want=$5 log=$WORK/pf$1-down$2-s$3-one$4.log rc got t0
  t0=$(date +%s)
  ( cd "$WT/gen" && env TRON_PROBE_S_PREFETCH=$pf TRON_PROBE_FILL_DOWN=$down TRON_PROBE_S_OFFSET=$off TRON_PROBE_W_IS_S=$one_array TRON_PROBE_W_LAYOUT=rows TRON_PROBE_W_OFFSET=1280 nice -n10 timeout 900 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$log" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then got=pass; elif grep -q "TRON_PROBE_S_PREFETCH=.* must be a number from 0 to 15" "$log"; then got=refuse; else got=fail; fi
  local line="score line prefetch $pf, fill down $down, s_pages at $off, one array $one_array: exit code $rc in $(( $(date +%s) - t0 )) s, $(grep -E 'test cases|All tests passed' "$log" | tail -1 | cut -c1-90), switch lines: $(grep -m1 'score line prefetch' "$log" | cut -c13-60); $(grep -m1 'fill of the score rows' "$log" | cut -c13-75)"
  if [ "$got" = "$want" ]; then echo "OK   (expected $want) $line"; else echo "BAD  (expected $want, got $got) $line"; bad=$((bad + 1)); fi
}
one 4 0 512 1 pass
one 4 0 2304 0 pass
one 15 0 4032 1 pass
one 1 0 0 1 pass
one 0 1 512 1 pass
one 0 1 2304 0 pass
one 8 1 4032 1 pass
one 16 0 512 1 refuse
if [ $bad -eq 0 ]; then echo "N-SWITCH-TEST: ok"; else echo "N-SWITCH-TEST: FAILED $bad"; fi
