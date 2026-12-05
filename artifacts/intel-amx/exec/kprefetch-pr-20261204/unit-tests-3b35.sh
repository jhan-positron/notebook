#!/usr/bin/env bash
# kprefetch-pr-20261204: run the unit tests of the head text of the PR on the Intel machine delphi-3b35.
# Why: the build machine (container on sw-dev-01, AMD CPU) has no AMX, so 2 of the 5 test cases of t_amx_numerics
# skip there, and t_llama_unit never takes the AMX code there. This script runs the same test programs, byte for
# byte, on a CPU with AMX. It builds nothing and it changes no file of the build tree.
# Words: tron = the inference program under test. Head text = tron main cef015a563 plus k-row-prefetch-final.patch
# (the code of draft PR 5741). AMX = the matrix instruction set of the Intel CPU. TRON_AMX_DISABLE=1 = tron's
# switch that turns the AMX code off, so that every key token takes the dot-product loop with the prefetch request.
# t_llama_unit = a unit test that drives the attention kernel on a model state and compares the result with a
# reference. t_amx_numerics, t_amx_dispatch_dtype = unit tests of the AMX code path.
# The test programs were built by unit-tests-tag.sh with TAG=n (record results/.../build/n-unit-test.txt). Their
# sha256 values are checked here against that record before any run.
# One test case of t_llama_unit is left out, as on the build machine: "attn-stats FUSE leaves ..." (needs a FUSE mount).
# CPUs: the tests are pinned to 8 CPUs of our half of the machine (96-103), at nice 10. No FPGA card and no huge
# page is used. Run it only when no queue of ours runs (the slot file says who holds the machine).
# Usage on delphi-3b35: bash unit-tests-3b35.sh
# Output: exec/results/kprefetch-pr-20261204/delphi-3b35/n-unit-test-intel.txt. Last line: "UNIT-TEST-INTEL: ok" or
# "UNIT-TEST-INTEL: FAILED <n>".
set -u
WT=/home/jhan/workspace/ai-runs/kprefetch-pr-20261204-build/swd-pr
RES=/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/delphi-3b35
REC=/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/build/n-unit-test.txt
OUT=$RES/n-unit-test-intel.txt
CPUS=96-103
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only (here: $(hostname))"; exit 1; }
exec >"$OUT" 2>&1
echo "=== unit tests of the head text on the Intel machine, $(date -u +%FT%TZ), host $(hostname)"
echo "CPU: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2-); AMX flag: $(grep -m1 -c amx_tile /proc/cpuinfo); pinned to CPUs $CPUS"
echo "processes named runtron or rinzler of the account jhan before the tests: $(pgrep -u jhan -x 'runtron|rinzler' | wc -l)"
bad=0
want() {  # want <test>: the sha256 (16 characters) that the build record names for this test program
  grep -m1 -E "^OK +$1 " "$REC" | sed -E 's/.*sha256 of the binary ([0-9a-f]{16}).*/\1/'
}
one() {  # one <test> <environment> <filter or empty>
  local t=$1 envx=$2 filter=$3 bin log t1 rc have
  bin=$WT/gen/$t
  [ -x "$bin" ] || { echo "BAD  $t: no test program"; bad=$((bad + 1)); return; }
  have=$(sha256sum "$bin" | cut -c1-16)
  [ "$have" = "$(want "$t")" ] || { echo "BAD  $t: sha256 $have is not the one of the build record ($(want "$t"))"; bad=$((bad + 1)); return; }
  log=$RES/n-unit-test-intel-$t$( [ -n "$envx" ] && echo "-amxoff" ).log
  t1=$(date +%s)
  # shellcheck disable=SC2086
  ( cd "$WT/gen" && env $envx taskset -c $CPUS nice -n10 timeout 900 "$bin" ${filter:+"$filter"} ) >"$log" 2>&1; rc=$?
  echo "$( [ $rc -eq 0 ] && echo "OK  " || echo "BAD ") $t ${envx:-(default environment)}: exit code $rc in $(( $(date +%s) - t1 )) s, sha256 of the test program $have: $(grep -E 'test cases|All tests passed|No test cases' "$log" | tail -1 | cut -c1-160)"
  [ $rc -eq 0 ] || { bad=$((bad + 1)); grep -m5 -E 'FAILED|SIGABRT|SIGSEGV|SIGILL|fatal error|REQUIRE|error while loading' "$log" | cut -c1-200 | sed 's/^/        /'; }
}
one t_llama_unit "" '~"attn-stats FUSE leaves*"'
one t_llama_unit "TRON_AMX_DISABLE=1" '~"attn-stats FUSE leaves*"'
one t_amx_numerics "" ""
one t_amx_dispatch_dtype "" ""
echo "skipped test cases of t_amx_numerics: $(grep -c -i 'skipped' "$RES/n-unit-test-intel-t_amx_numerics.log" 2>/dev/null) lines with the word skipped"
if [ $bad -eq 0 ]; then echo "UNIT-TEST-INTEL: ok ($(date -u +%FT%TZ))"; else echo "UNIT-TEST-INTEL: FAILED $bad ($(date -u +%FT%TZ))"; fi
