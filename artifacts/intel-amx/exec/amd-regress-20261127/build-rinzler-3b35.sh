#!/usr/bin/env bash
# amd-regress-20261127: build rinzler (the production server of tron, the inference program under test) in the four
# existing build trees of delphi-3b35, and stage each result in the layout of an unpacked nightly package.
# Why: level L2 of the plan runs the rinzler file of a nightly package. With a rinzler of our own builds of the same
# commits in the same passes, a loss can be assigned to the source change or to the nightly files (section 5.4,
# step 1 of status/debug-amd-regression.md).
# The trees /var/tmp/jhan/b35-amxoff-{x,a,b,y} were made by exec/pr5022-amxoff-ab-20261126/build-3b35.sh (compiler
# clang-19, preset native, registry with two models). This script does not configure again. It builds one more
# target with the same build files, on our CPUs (96-143) at low priority, without a card and without huge pages.
# Staged layout: ~/workspace/ai-runs/amd-regress-20261127-debs/unpacked/b35build.<tag>-<commit8>/opt/positron/
#   bin/rinzler, bin/libversion.so, lib/libfuse3.so.3.17.4, config/resource-map.yaml
# The version name has the length of a nightly version (19 characters), so all tree paths of a test stay equally long.
# Usage (on delphi-3b35): TAGS="x a b y" JOBS=22 bash build-rinzler-3b35.sh
# Log and marker: exec/results/amd-regress-20261127/build-rinzler/build.log, build-<tag>.txt, build.done
set -u
TAGS=${TAGS:-"x a b y"}; JOBS=${JOBS:-22}
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-regress-20261127/build-rinzler
STAGE=/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked
OUR_CPUS=96-143
mkdir -p "$RES" || exit 1
exec >>"$RES/build.log" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only (here: $(hostname))"; exit 1; }
exec {LOCK_FD}>/var/tmp/jhan/amd-regress-20261127.build-rinzler.lock
flock -n "$LOCK_FD" || { echo "$(ts) another copy runs; this copy exits"; exit 1; }
rm -f "$RES/build.done"
echo "=== build of rinzler started $(ts) pid $$ tags=[$TAGS] jobs=$JOBS cpus=$OUR_CPUS; uptime: $(uptime) ==="
export PATH=/tools/uv/0.9.5:$HOME/.ghcup/bin:$PATH
one() { # $1 tag
  local t=$1 wt=/var/tmp/jhan/b35-amxoff-$1 t0 rc sha8 ver dst before after
  cd "$wt" || { echo "FAILED $t: no tree $wt"; return 1; }
  sha8=$(git rev-parse --short=8 HEAD); ver=b35build.$t-$sha8; dst=$STAGE/$ver/opt/positron
  [ "$(git status --porcelain --untracked-files=no | grep -v models.amxoff.yaml | wc -l)" -eq 0 ] || { echo "FAILED $t: the tree has source changes"; return 1; }
  before=$(sha256sum gen/runtron | cut -c1-64); t0=$(date +%s)
  nice -n10 taskset -c "$OUR_CPUS" cmake --build gen --target rinzler -j"$JOBS" >"$RES/ninja-$t.log" 2>&1; rc=$?
  after=$(sha256sum gen/runtron | cut -c1-64)
  echo "$(ts) tag $t: build rc=$rc wall=$(( $(date +%s) - t0 )) s; runtron before $before after $after"
  [ $rc -eq 0 ] && [ -x gen/rinzler ] || { grep -E "error|FAILED|ninja: build stopped" "$RES/ninja-$t.log" | head -20 | cut -c1-300; echo "FAILED $t"; return 1; }
  mkdir -p "$dst/bin" "$dst/lib" "$dst/config" || return 1
  cp gen/rinzler gen/src/libversion.so "$dst/bin/" && cp gen/libfuse3_external-prefix/src/libfuse3_external-build/lib/libfuse3.so.3.17.4 "$dst/lib/" \
    && cp config/resource-map.yaml "$dst/config/" || { echo "FAILED $t: staging"; return 1; }
  {
    echo "tag $t tree $wt commit $(git rev-parse HEAD) staged as $ver"
    echo "cache: $(grep -E '^(CMAKE_BUILD_TYPE|TRON_AMX_DISPATCH|BUILD_INGEST_MODELS|DEV_MODEL_CONFIG|CMAKE_CXX_COMPILER):' gen/CMakeCache.txt | tr '\n' ' ')"
    echo "ninja steps: $(grep -c -E '^\[[0-9]+/[0-9]+\]' "$RES/ninja-$t.log")"
    echo "runtron unchanged by this build: $([ "$before" = "$after" ] && echo yes || echo NO)"
    ( cd "$dst" && sha256sum bin/rinzler bin/libversion.so lib/libfuse3.so.3.17.4 config/resource-map.yaml )
    echo "size of rinzler: $(stat -c %s "$dst/bin/rinzler") bytes"
  } >"$RES/build-$t.txt"
  cat "$RES/build-$t.txt"
}
# two trees at a time, as in the earlier builds
set -- $TAGS; fails=0
while [ $# -gt 0 ]; do
  one "$1" & p1=$!; p2=""
  if [ $# -gt 1 ]; then one "$2" & p2=$!; fi
  wait "$p1" || fails=$((fails + 1)); [ -n "$p2" ] && { wait "$p2" || fails=$((fails + 1)); }
  shift; [ $# -gt 0 ] && shift
done
if [ $fails -eq 0 ]; then echo ok >"$RES/build.done"; else echo "failed: $fails tags" >"$RES/build.done"; fi
echo "=== build of rinzler finished $(ts): $(cat "$RES/build.done") ==="
