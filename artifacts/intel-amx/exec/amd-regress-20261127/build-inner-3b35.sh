#!/usr/bin/env bash
# amd-regress-20261127: build runtron and rinzler of an INNER commit of the range between the two nightly builds, on
# delphi-3b35, with the recipe of the four existing builds (exec/pr5022-amxoff-ab-20261126/build-3b35.sh), and stage
# the rinzler file in the layout of an unpacked nightly package.
# Words: tron = the inference program under test; runtron = its command-line tool; rinzler = its production server.
# Main went: x (73ab189135), p = PR 4466, q = PR 5174, a = PR 5405, b = PR 5022, r = PR 5430, y = PR 5651.
#   TAG=p  1c70aca3af  x plus PR 4466 (host-memory admission in rinzler)
#   TAG=q  96894754b3  p plus PR 5174 (ingestion)
#   TAG=r  bda9fb8ada  b plus PR 5430 (activation state, pass planning)
# Why: step 2 of section 5.4 of status/debug-amd-regression.md turns a range of commits into one commit by a test of
# the inner commits.
# Recipe: compiler clang-19, preset native, TRON_AMX_DISPATCH=ON, registry with two models (Muse Glimmer 30B and
# llama-3.1-8b), our CPUs only (96-143, low priority), local disk, no FPGA card, no huge page.
# Usage (on delphi-3b35): TAG=p|q|r bash build-inner-3b35.sh   [JOBS=22]
# Log and record: exec/results/amd-regress-20261127/build-inner/build-<tag>.log, build-<tag>.txt, build-<tag>.done
# Never edit this file while a copy of it runs (NFS: bash reads the script incrementally).
set -u
TAG=${TAG:?TAG=p|q|r is required}
case $TAG in
  p) SHA=1c70aca3af ;;
  q) SHA=96894754b3 ;;
  r) SHA=bda9fb8ada ;;
  *) echo "TAG must be p, q or r"; exit 1 ;;
esac
EXEC=/home/jhan/workspace/intel-AMX/exec
RES=$EXEC/results/amd-regress-20261127/build-inner
STAGE=/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked
LOG=$RES/build-$TAG.log
NLOG=$RES/build-$TAG-ninja.log
REPO=/home/jhan/workspace/tron
WT=/var/tmp/jhan/b35-amxoff-$TAG
REG=$EXEC/pr5022-amxoff-ab-20261126/models.amxoff.yaml
TRACE=ingested-meta-models-Muse-Glimmer-30B
TRACE_SRC=/var/tmp/jhan/seed-traces/b47f/$TRACE
OUR_CPUS=96-143
JOBS=${JOBS:-22}
CONF="--preset native -DBUILD_INGEST_MODELS=ON -DTRON_AMX_DISPATCH=ON -DDEV_MODEL_CONFIG=$WT/models.amxoff.yaml"
TARGETS='runtron rinzler'
mkdir -p "$RES" /var/tmp/jhan || exit 1
exec >>"$LOG" 2>&1
ts() { date -u +%FT%TZ; }
PIN="nice -n10 taskset -c $OUR_CPUS"
mark() { echo "$1" >"$RES/build-$TAG.done"; echo "=== build $TAG finished $(ts): $1 ==="; }
fail() { mark "failed: $*"; exit 1; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only (here: $(hostname))"; exit 1; }
exec {BUILD_LOCK_FD}>"/var/tmp/jhan/amd-regress-20261127.build-$TAG.lock"
flock -n "$BUILD_LOCK_FD" || { echo "$(ts) another build of $TAG runs; this copy exits"; exit 1; }
rm -f "$RES/build-$TAG.done"
SHA=$(git -C "$REPO" rev-parse "$SHA^{commit}" 2>/dev/null) || fail "the commit of tag $TAG is not visible in $REPO"
echo "=== build $TAG started $(ts) pid $$ on $(hostname) sha=$SHA conf=[$CONF] targets=[$TARGETS] jobs=$JOBS cpus=$OUR_CPUS ==="
echo "uptime: $(uptime)"
if [ ! -e "$WT/.git" ]; then
  git -C "$REPO" worktree add --detach "$WT" "$SHA" || fail "git worktree add $WT failed"
  echo "$(ts) worktree $WT added at $SHA"
fi
[ "$(git -C "$WT" rev-parse HEAD 2>/dev/null)" = "$SHA" ] || fail "$WT is not at $SHA"
cp "$REG" "$WT/models.amxoff.yaml" || fail "copy of $REG failed"
if [ ! -d "$WT/ingest/traces/$TRACE" ]; then
  mkdir -p "$WT/ingest/traces" && cp -r "$TRACE_SRC" "$WT/ingest/traces/" || fail "cp -r $TRACE_SRC failed"
  echo "$(ts) trace copied from $TRACE_SRC"
fi
[ -e "$WT/ingest/traces/$TRACE/torch-export.stamp" ] || fail "no Glimmer trace stamp under $WT/ingest/traces/$TRACE"
cd "$WT" || fail "cd $WT"
n_diff=$(git diff -- . ':(exclude)models.amxoff.yaml' | grep -c -E '^[+-][^+-]')
echo "$(ts) source changes against $SHA: $n_diff changed lines"
[ "$n_diff" -eq 0 ] || fail "tree $TAG has source changes"
t0=$(date +%s)
export PATH=/tools/uv/0.9.5:$HOME/.ghcup/bin:$PATH
$PIN bash -c '
  set -o pipefail
  make TOKENIZER_PYTHON_VERSION=3.12.7 ingest-deps 2>&1 | tail -4 || exit 2
  [ -x ingest/export/.venv/bin/python3 ] || { echo "ingest/export/.venv missing after make ingest-deps"; exit 2; }
  make TOKENIZER_PYTHON_VERSION=3.12.7 gen/tokenize_py 2>&1 | tail -2 || exit 2
  [ -x gen/tokenize_py ] || { echo "gen/tokenize_py missing"; exit 2; }
  cmake '"$CONF"' -DCMAKE_C_COMPILER=clang-19 -DCMAKE_CXX_COMPILER=clang++-19 -DCMAKE_CXX_COMPILER_LAUNCHER=ccache 2>&1 | tail -6 || exit 2
  echo "configure ok $(date -u +%T): $(grep -E "^(CMAKE_BUILD_TYPE|TRON_AMX_DISPATCH|BUILD_INGEST_MODELS|DEV_MODEL_CONFIG|CMAKE_CXX_COMPILER):" gen/CMakeCache.txt | tr "\n" " ")"
  cmake --build gen --target '"$TARGETS"' -j'"$JOBS"' >"'"$NLOG"'" 2>&1'
rc=$?
echo "$(ts) build rc=$rc wall=$(( $(date +%s) - t0 ))s"
[ $rc -eq 2 ] && fail "configure or dependency step failed"
if [ $rc -ne 0 ]; then grep -E "error|Error|FAILED|ninja: build stopped|Traceback|Exception" "$NLOG" | sed -n 1,40p | cut -c1-400; fail "build failed rc=$rc"; fi
for tg in $TARGETS; do [ -x "gen/$tg" ] || fail "gen/$tg missing after the build"; done
n_glm=$($PIN grep -a -o 'ingested-meta-models--Muse-Glimmer-30B' gen/rinzler | wc -l)
n_l8b=$($PIN grep -a -o 'llama-3\.1-8b-instruct-good' gen/rinzler | wc -l)
ver=b35build.$TAG-$(git rev-parse --short=8 HEAD); dst=$STAGE/$ver/opt/positron
mkdir -p "$dst/bin" "$dst/lib" "$dst/config" || fail "mkdir $dst"
cp gen/rinzler gen/src/libversion.so "$dst/bin/" && cp gen/libfuse3_external-prefix/src/libfuse3_external-build/lib/libfuse3.so.3.17.4 "$dst/lib/" \
  && cp config/resource-map.yaml "$dst/config/" || fail "staging to $dst"
{
  echo "tag $TAG worktree $WT on $(hostname) staged as $ver"
  echo "tip $(git rev-parse HEAD) ($(git log -1 --format='%ci %s' | cut -c1-120)); changed source lines: $n_diff"
  echo "configure: cmake $CONF -DCMAKE_C_COMPILER=clang-19 -DCMAKE_CXX_COMPILER=clang++-19 -DCMAKE_CXX_COMPILER_LAUNCHER=ccache"
  echo "cache: $(grep -E '^(CMAKE_BUILD_TYPE|TRON_AMX_DISPATCH|BUILD_INGEST_MODELS|DEV_MODEL_CONFIG|CMAKE_CXX_COMPILER):' gen/CMakeCache.txt | tr '\n' ' ')"
  echo "compiler: $(clang++-19 --version | head -1)"
  echo "targets: $TARGETS; built $(ts) in $(( $(date +%s) - t0 )) s on cpus $OUR_CPUS with -j$JOBS"
  sha256sum gen/runtron
  ( cd "$dst" && sha256sum bin/rinzler bin/libversion.so lib/libfuse3.so.3.17.4 config/resource-map.yaml )
  echo "size of rinzler: $(stat -c %s "$dst/bin/rinzler") bytes"
  echo "ninja steps: $(grep -c -E '^\[[0-9]+/[0-9]+\]' "$NLOG" || true)"
  echo "checks: Glimmer slug literals in rinzler = $n_glm (need > 0); llama slug literals = $n_l8b (need > 0)"
} >"$RES/build-$TAG.txt"
cat "$RES/build-$TAG.txt"
[ "${n_glm:-0}" -gt 0 ] || fail "the Glimmer model slug is missing from gen/rinzler"
[ "${n_l8b:-0}" -gt 0 ] || fail "the llama model slug is missing from gen/rinzler"
mark ok
