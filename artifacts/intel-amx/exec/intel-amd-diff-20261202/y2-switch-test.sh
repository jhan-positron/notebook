#!/usr/bin/env bash
# intel-amd-diff-20261202: functional test of the new switches of probe build Y2, on the build machine.
# Words: tron = the inference program under test. Build Y2 = probe build Y plus three switches of the attention
# kernel: TRON_PROBE_TOKEN_WAIT (a wait in ticks of the CPU clock at every key token of the dot-product loop),
# TRON_PROBE_VISIT_WAIT (the same total wait once per page visit) and TRON_PROBE_X_LINES with TRON_PROBE_X_PAGES
# (extra cache line reads at every key token). t_llama_unit = a unit test of tron that drives the attention kernel
# and compares its result with a reference. Base A = the kernel as it is, with the score array at offset 512.
# Base U = the softmax step writes an array of its own at offset 512.
# Expected: every run with valid values passes, because a wait and a read change no result. A value outside the
# range is refused at start. Part 2 shows that the waits run: the unit test takes longer with a wait of 100000
# ticks, and the wait per key token and the wait per visit add about the same time.
# It runs INSIDE the container claude-dev on sw-dev-01:
#   ssh jhan@sw-dev-01 'podman exec claude-dev bash <this file>'
# Output: exec/results/amd-mech-20261130/build/y2-switch-test.txt (beside the build record of build Y2).
# Last line: "Y2-SWITCH-TEST: ok" or "Y2-SWITCH-TEST: FAILED <n>".
set -u
WT=/home/jhan/workspace/ai-runs/amd-mech-20261130-build/swd-y2
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-mech-20261130/build
OUT=$RES/y2-switch-test.txt
WORK=$RES/y2-switch-test.logs
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
BIN=$WT/gen/t_llama_unit
[ -x "$BIN" ] || BIN=$WT/gen/t/t_llama_unit
[ -x "$BIN" ] || { echo "no test binary t_llama_unit under $WT/gen"; exit 1; }
mkdir -p "$WORK"
exec >"$OUT" 2>&1
echo "=== switch test of build Y2, $(date -u +%FT%TZ), tree at $(git -C "$WT" rev-parse --short=10 HEAD), sha256 of the test binary $(sha256sum "$BIN" | cut -c1-16)"
COMMON="TRON_PROBE_W_IS_S=1 TRON_PROBE_W_OFFSET=1280 TRON_PROBE_Q_OFFSET=2304 TRON_PROBE_W_LAYOUT=rows"
BASE_A="$COMMON TRON_PROBE_EXP_SEPARATE=0 TRON_PROBE_S_OFFSET=512"
BASE_U="$COMMON TRON_PROBE_EXP_SEPARATE=1 TRON_PROBE_S_OFFSET=2304 TRON_PROBE_E_OFFSET=512"
bad=0
MS=0
run() {  # run <log> <environment>: runs the unit test, sets rc and MS (wall time in ms)
  local log=$1 env_text=$2 t0
  t0=$(date +%s%N)
  # shellcheck disable=SC2086
  ( cd "$WT/gen" && env $env_text nice -n10 timeout 900 "$BIN" '~"attn-stats FUSE leaves*"' ) >"$log" 2>&1; rc=$?
  MS=$(( ($(date +%s%N) - t0) / 1000000 ))
}
one() {  # one <name> <base: A or U> "<new switches>" <expected: pass or refuse> [<text of the refusal>]
  local name=$1 base=$2 extra=$3 want=$4 text=${5:-} log=$WORK/$1.log got env_text
  if [ "$base" = A ]; then env_text="$BASE_A $extra"; else env_text="$BASE_U $extra"; fi
  run "$log" "$env_text"
  if [ $rc -eq 0 ]; then got=pass; elif [ -n "$text" ] && grep -q -- "$text" "$log"; then got=refuse; else got=fail; fi
  local line="base $base, [$extra]: exit code $rc in $MS ms, $(grep -E 'test cases|All tests passed' "$log" | tail -1 | cut -c1-80)"
  if [ "$got" = refuse ]; then line="$line refusal: $(grep -m1 -- "$text" "$log" | cut -c1-110)"; fi
  if [ "$got" = "$want" ]; then echo "OK   (expected $want) $line"; else echo "BAD  (expected $want, got $got) $line"; bad=$((bad + 1)); fi
}
echo "--- part 1: valid values pass, other values are refused"
one none-A A "" pass
one none-U U "" pass
one token-wait-60-A A "TRON_PROBE_TOKEN_WAIT=60" pass
one token-wait-60-U U "TRON_PROBE_TOKEN_WAIT=60" pass
one visit-wait-60-A A "TRON_PROBE_VISIT_WAIT=60" pass
one both-waits-U U "TRON_PROBE_TOKEN_WAIT=200 TRON_PROBE_VISIT_WAIT=200" pass
one x4-pages4-A A "TRON_PROBE_X_LINES=4" pass
one x4-pages1-A A "TRON_PROBE_X_LINES=4 TRON_PROBE_X_PAGES=1" pass
one x4-pages4-U U "TRON_PROBE_X_LINES=4 TRON_PROBE_X_PAGES=4" pass
one x8-pages2-wait-U U "TRON_PROBE_X_LINES=8 TRON_PROBE_X_PAGES=2 TRON_PROBE_TOKEN_WAIT=30" pass
one x1-pages1-A A "TRON_PROBE_X_LINES=1 TRON_PROBE_X_PAGES=1" pass
one x3-refused A "TRON_PROBE_X_LINES=3" refuse "must be 0, 1, 2, 4 or 8"
one x9-refused A "TRON_PROBE_X_LINES=9" refuse "must be a number from 0 to 8"
one pages3-refused A "TRON_PROBE_X_LINES=4 TRON_PROBE_X_PAGES=3" refuse "must be 1, 2 or 4"
one pages0-refused A "TRON_PROBE_X_PAGES=0" refuse "must be 1, 2 or 4"
one wait-range-refused A "TRON_PROBE_TOKEN_WAIT=100001" refuse "must be a number from 0 to 100000"
one visit-range-refused A "TRON_PROBE_VISIT_WAIT=abc" refuse "must be a number from 0 to 100000"
echo "probe lines of the new switches in the run x8-pages2-wait-U:"
grep -h -E '^attn_probe: (wait|extra reads|area of the extra reads)' "$WORK/x8-pages2-wait-U.log" | sort | uniq -c | cut -c1-140
echo "--- part 2: the waits run (3 runs per setting, wall time of the whole unit test in ms)"
times() {  # times <name> "<new switches>": prints the 3 wall times, sets LOW and HIGH
  local name=$1 extra=$2 k list=""
  LOW=999999999; HIGH=0
  for k in 1 2 3; do
    run "$WORK/timing-$name-$k.log" "$BASE_A $extra"
    [ $rc -eq 0 ] || { echo "BAD  timing run $name $k: exit code $rc"; bad=$((bad + 1)); }
    list="$list $MS"; [ "$MS" -lt "$LOW" ] && LOW=$MS; [ "$MS" -gt "$HIGH" ] && HIGH=$MS
  done
  echo "timing $name [$extra]:$list ms"
}
times none ""; none_low=$LOW; none_high=$HIGH
times token-wait "TRON_PROBE_TOKEN_WAIT=100000"; token_low=$LOW; token_high=$HIGH
times visit-wait "TRON_PROBE_VISIT_WAIT=100000"; visit_low=$LOW; visit_high=$HIGH
add_token=$((token_low - none_low)); add_visit=$((visit_low - none_low))
echo "added time (lowest of 3 minus lowest of 3): wait per key token $add_token ms, wait per visit $add_visit ms"
if [ "$token_low" -gt "$none_high" ]; then echo "OK   every run with the wait per key token is longer than every run without a wait"; else echo "BAD  the wait per key token does not lengthen the unit test"; bad=$((bad + 1)); fi
if [ "$visit_low" -gt "$none_high" ]; then echo "OK   every run with the wait per visit is longer than every run without a wait"; else echo "BAD  the wait per visit does not lengthen the unit test"; bad=$((bad + 1)); fi
# The two waits must add about the same time: the control waits the same total time. Allowed difference: 10 % of
# the larger one plus 50 ms.
big=$add_token; [ "$add_visit" -gt "$big" ] && big=$add_visit
diff=$((add_token - add_visit)); [ "$diff" -lt 0 ] && diff=$((-diff))
if [ "$diff" -le $((big / 10 + 50)) ]; then echo "OK   the two waits add about the same time (difference $diff ms)"; else echo "BAD  the two waits add different times (difference $diff ms)"; bad=$((bad + 1)); fi
if [ $bad -eq 0 ]; then echo "Y2-SWITCH-TEST: ok"; else echo "Y2-SWITCH-TEST: FAILED $bad"; fi
