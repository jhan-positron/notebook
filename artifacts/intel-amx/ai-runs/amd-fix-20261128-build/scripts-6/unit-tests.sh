#!/usr/bin/env bash
# amd-fix-20261128: the unit tests of tron for the builds of this work (S2 check 2 and S4 check 2 of
# muse-glimmer/status/fix-amd-regression.md, check A12).
# Words: tron = the inference program under test. AMX = the tile-matrix instructions of the Intel CPU. Build tree =
# ~/workspace/ai-runs/amd-fix-20261128-build/swd-<tag>, made by build-swdev.sh. The three test programs are the
# ones of the earlier work on the attention kernel: t_amx_numerics, t_amx_dispatch_dtype and t_llama_unit. They
# link a fake device, so no FPGA card is opened.
# The script has two modes, chosen by the machine that it runs on:
#   in the container claude-dev on sw-dev-01 (the build machine): it builds the test programs in each tree with the
#     build files of that tree (at most JOBS CPUs, low priority) and runs each one once. The AMD CPU of sw-dev-01
#     has no AMX, so the AMX test cases skip there or test the fallback.
#   on delphi-3b35 (the Intel test machine): it runs each test program from the build tree in the shared folder,
#     once with AMX on and once with TRON_AMX_DISABLE=1, on our CPUs only (96 to 143, low priority).
# Inputs (environment): TAGS (default "m e"), JOBS (default 8).
# Output: exec/results/amd-fix-20261128/build/tests-<host>-<tags>.txt, with a last line "TESTS-OK" or
#   "TESTS-FAILED <n>". The file exists only when the script has ended.
# Usage: ssh jhan@sw-dev-01 'podman exec -d claude-dev env TAGS="m e" bash <copy>/unit-tests.sh'
#        ssh delphi-3b35 '(setsid nohup env TAGS="m e" bash <copy>/unit-tests.sh >/dev/null 2>&1 </dev/null &)'
set -u
TAGS=${TAGS:-"m e"}; JOBS=${JOBS:-8}
TESTS='t_amx_numerics t_amx_dispatch_dtype t_llama_unit'
BUILD=/home/jhan/workspace/ai-runs/amd-fix-20261128-build
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/build
HOST=$(hostname)
OUT=$RES/tests-$HOST-${TAGS// /-}.txt
mkdir -p "$RES" || exit 1
rm -f "$OUT"
exec >"$OUT.part" 2>&1
ts() { date -u +%FT%TZ; }
echo "=== unit tests started $(ts) on $HOST, trees [$TAGS] ==="
fails=0
summary() { grep -E 'All tests passed|test cases:|assertions:|No tests ran' | tr '\n' ' ' | cut -c1-300; }
case $HOST in
  claude-sw-dev-01)
    export PATH=$BUILD/tools/uv-0.9.5:$HOME/.ghcup/bin:$PATH
    export CCACHE_DIR=$BUILD/ccache
    for tag in $TAGS; do
      cd "$BUILD/swd-$tag" || { echo "no tree for $tag"; fails=$((fails + 1)); continue; }
      t0=$(date +%s)
      # shellcheck disable=SC2086
      nice -n10 cmake --build gen --target $TESTS -j"$JOBS" >"$RES/tests-$tag-ninja.log" 2>&1; rc=$?
      echo "tree $tag ($(git rev-parse --short=10 HEAD)): build of the test programs rc=$rc in $(( $(date +%s) - t0 )) s, compiler warnings: $(grep -c 'warning:' "$RES/tests-$tag-ninja.log")"
      [ $rc -eq 0 ] || { grep -E "error|FAILED" "$RES/tests-$tag-ninja.log" | head -10 | cut -c1-300; fails=$((fails + 1)); continue; }
      for t in $TESTS; do
        # The environment of the container sets SYSTEM_CONFIG. A test program stops at start with it here, because
        # no server type of the resource map matches this CPU.
        # The container has no /dev/fuse. A test case of t_llama_unit that mounts a FUSE folder aborts the whole
        # program there (seen in the base build too). The filter leaves out the 3 test cases whose names begin
        # with "attn-stats FUSE leaves". They run on delphi-3b35.
        skip=""; [ "$t" = t_llama_unit ] && skip='~attn-stats FUSE leaves*'
        out=$(env -u SYSTEM_CONFIG nice -n10 "gen/$t" ${skip:+"$skip"} 2>&1); rc=$?
        echo "tree $tag $t sha256 $(sha256sum "gen/$t" | cut -c1-16) exit code $rc${skip:+ (without the 3 test cases \"attn-stats FUSE leaves ...\")}: $(summary <<<"$out")"
        [ $rc -eq 0 ] || { tail -15 <<<"$out" | cut -c1-300; fails=$((fails + 1)); }
      done
    done ;;
  delphi-3b35)
    for tag in $TAGS; do
      cd "$BUILD/swd-$tag" || { echo "no tree for $tag"; fails=$((fails + 1)); continue; }
      for t in $TESTS; do
        [ -x "gen/$t" ] || { echo "tree $tag: gen/$t is missing (build it on sw-dev-01 first)"; fails=$((fails + 1)); continue; }
        for amx in on off; do
          off=""; [ $amx = off ] && off="TRON_AMX_DISABLE=1"
          # shellcheck disable=SC2086
          out=$(env SYSTEM_CONFIG="--instance 1,2" $off nice -n10 taskset -c 96-143 "gen/$t" 2>&1); rc=$?
          echo "tree $tag $t sha256 $(sha256sum "gen/$t" | cut -c1-16) AMX $amx exit code $rc: $(summary <<<"$out")"
          [ $rc -eq 0 ] || { tail -15 <<<"$out" | cut -c1-300; fails=$((fails + 1)); }
        done
      done
    done ;;
  *) echo "this script runs in the container on sw-dev-01 or on delphi-3b35 (here: $HOST)"; fails=1 ;;
esac
if [ $fails -eq 0 ]; then echo "TESTS-OK $(ts)"; else echo "TESTS-FAILED $fails $(ts)"; fi
mv "$OUT.part" "$OUT"
