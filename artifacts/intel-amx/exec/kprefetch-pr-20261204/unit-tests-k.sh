#!/usr/bin/env bash
# kprefetch-pr-20261204: unit tests of the fix build on the build machine.
# Words: tron = the inference program under test. Fix build = tron main cef015a563 plus k-row-prefetch.patch (the
# work tree swd-pr holds it after build k). t_llama_unit = a unit test of tron that drives the attention kernel
# (apply_page_range, apply_page_tok) on a model state and compares the result with a reference. t_amx_numerics and
# t_amx_dispatch_dtype = unit tests of the AMX code path (AMX = a matrix instruction set of newer Intel CPUs).
# TRON_AMX_DISABLE=1 = tron's switch that turns the AMX code off, so that every key token takes the dot-product
# loop, as on an AMD CPU. The prefetch request is in that loop.
# One test case of t_llama_unit is left out: "attn-stats FUSE leaves ...". It needs a FUSE mount, which the
# container does not have (record: exec/amd-mech-20261130/q-unit-test.sh).
# It runs INSIDE the container claude-dev on sw-dev-01:
#   ssh jhan@sw-dev-01 'podman exec -d claude-dev bash <this file>'
# Output: exec/results/kprefetch-pr-20261204/build/k-unit-test.txt. Last line: "K-UNIT-TEST: ok" or "K-UNIT-TEST: FAILED <n>".
set -u
WT=/home/jhan/workspace/ai-runs/kprefetch-pr-20261204-build/swd-pr
RES=/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/build
OUT=$RES/k-unit-test.txt
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01"; exit 1; }
exec >"$OUT" 2>&1
echo "=== unit tests of the fix build, $(date -u +%FT%TZ), tree $WT at $(git -C "$WT" rev-parse --short=10 HEAD)"
echo "changed files of the tree: $(git -C "$WT" status --porcelain | tr '\n' ' ')"
echo "difference of the tree against its commit: sha256 $(git -C "$WT" diff | sha256sum | cut -c1-16) (build-k.diff: $(sha256sum "$RES/build-k.diff" | cut -c1-16))"
echo "CPU: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2-); AMX flag: $(grep -m1 -c amx_tile /proc/cpuinfo)"
t0=$(date +%s)
( cd "$WT" && nice -n10 cmake --build gen --target t_llama_unit t_amx_numerics t_amx_dispatch_dtype -j8 ) >"$RES/k-unit-test-build.log" 2>&1
rc=$?
echo "build of the three test targets: exit code $rc in $(( $(date +%s) - t0 )) s, ninja steps $(grep -c -E '^\[[0-9]+/[0-9]+\]' "$RES/k-unit-test-build.log")"
[ $rc -eq 0 ] || { grep -E "error|FAILED" "$RES/k-unit-test-build.log" | head -20 | cut -c1-300; echo "K-UNIT-TEST: FAILED build"; exit 1; }
bad=0
one() {  # one <test> <environment> <filter or empty>
  local t=$1 envx=$2 filter=$3 bin log t1 rc
  bin=$WT/gen/$t; [ -x "$bin" ] || bin=$WT/gen/t/$t
  [ -x "$bin" ] || { echo "BAD  $t: no test binary"; bad=$((bad + 1)); return; }
  log=$RES/k-unit-test-$t$( [ -n "$envx" ] && echo "-amxoff" ).log
  t1=$(date +%s)
  # shellcheck disable=SC2086
  ( cd "$WT/gen" && env $envx nice -n10 timeout 1500 "$bin" ${filter:+"$filter"} ) >"$log" 2>&1; rc=$?
  echo "$( [ $rc -eq 0 ] && echo "OK  " || echo "BAD ") $t ${envx:-(default environment)}: exit code $rc in $(( $(date +%s) - t1 )) s, sha256 of the binary $(sha256sum "$bin" | cut -c1-16): $(grep -E 'test cases|All tests passed|No test cases matched' "$log" | tail -1 | cut -c1-140)"
  [ $rc -eq 0 ] || { bad=$((bad + 1)); grep -m5 -E 'FAILED|SIGABRT|SIGSEGV|fatal error|REQUIRE' "$log" | cut -c1-200 | sed 's/^/        /'; }
}
one t_llama_unit "" '~"attn-stats FUSE leaves*"'
one t_llama_unit "TRON_AMX_DISABLE=1" '~"attn-stats FUSE leaves*"'
one t_amx_numerics "" ""
one t_amx_dispatch_dtype "" ""
if [ $bad -eq 0 ]; then echo "K-UNIT-TEST: ok ($(date -u +%FT%TZ))"; else echo "K-UNIT-TEST: FAILED $bad ($(date -u +%FT%TZ))"; fi
