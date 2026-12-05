#!/usr/bin/env bash
# kprefetch-pr-20261204: a copy of exec/pr5022-bisect-20261202/build-swdev.sh (made 2026-12-04) for the builds of the
# K-row prefetch fix. The recipe is unchanged. Changed: the work trees lie under
# ~/workspace/ai-runs/kprefetch-pr-20261204-build, the result is staged under
# ~/workspace/ai-runs/kprefetch-pr-20261204-stage/unpacked, and the record goes to
# exec/results/kprefetch-pr-20261204/build. The text of the earlier work follows.
# pr5022-bisect-20261202: a copy of exec/amd-mech-20261130/build-swdev.sh (made 2026-12-02) for the builds of the
# block search of tron PR 5022. The recipe is unchanged. Changed: the work trees lie under
# ~/workspace/ai-runs/pr5022-bisect-20261202-build, the result is staged under
# ~/workspace/ai-runs/pr5022-bisect-20261202-stage/unpacked, and the record goes to
# exec/results/pr5022-bisect-20261202/build. Two inputs are new. PATCHES = patch files that the build applies to
# the tree of REF (no commit is made; the build stops when the tree is not exactly REF plus these patches, and the
# record keeps the difference as build-<TAG>.diff). TREE = the name of the work tree (default TAG), so that a
# second build can reuse the compiled objects of a tree. The text of the earlier work follows.
# amd-mech-20261130: a copy of exec/amd-fix-20261128/build-swdev.sh (made 2026-12-01) for the probe builds of the
# root-cause work. The recipe is unchanged. Changed: the work trees lie under
# ~/workspace/ai-runs/amd-mech-20261130-build, and the record goes to exec/results/amd-mech-20261130/build. The
# tools, the seed trace and the compiler cache of the fix work are reused, and the result is staged in the same
# folder as the other arms, so the run scripts find it. The text of the fix work follows.
# amd-fix-20261128: build runtron and rinzler of one tron commit on the build machine sw-dev-01, with the recipe of
# the earlier builds X, A, B, Y (exec/amd-regress-20261127/build-inner-3b35.sh), and stage the result in the layout
# of an unpacked nightly package.
# It runs INSIDE the container claude-dev on sw-dev-01 (host name claude-sw-dev-01, Ubuntu 22.04), after
# swdev-setup.sh installed the tool chain there:
#   ssh jhan@sw-dev-01 'podman exec -d claude-dev env TAG=m REF=d78690dbf6 bash <this file>'
# Words: tron = the inference program under test. runtron = its command-line tool. rinzler = its production server.
# Commit y = d78690dbf6, the commit of the slow nightly of Nov 26. It is also the tip of tron main on 2026-11-28.
# Build M = the base build of the plan (the commit of main on which the PR is based). Build E = the experimental
# build. Build F = the fixed build. Seed trace = the stored torch export of Muse Glimmer, which the ingest step
# turns into C++ (without it the build would run the export again).
# Recipe: compiler clang-19 (19.1.7 of apt.llvm.org), linker lld-19, C++ library of GCC 12, preset native,
# TRON_AMX_DISPATCH=ON, registry with two models (Muse Glimmer 30B and llama-3.1-8b), no FPGA card, no huge page.
# Differences from the builds on delphi-3b35: the tree lies in the shared folder (the local disk of sw-dev-01 has
# 33 GB free for all its users, and one tree takes 13 GB), the build uses at most JOBS CPUs at low priority (the
# account has 8 CPUs on sw-dev-01), and no CPU list is set.
# Inputs (environment): TAG (one lower-case letter: the name of the build), REF (commit or branch of
#   ~/workspace/tron), JOBS (default 8), TARGETS (default "runtron rinzler"), CLEAN_TREE (default 1: the build
#   stops when the tree differs from REF).
# Outputs: the tree ~/workspace/ai-runs/amd-fix-20261128-build/swd-<TAG>, the staged files under
#   ~/workspace/ai-runs/amd-fix-20261128-stage/unpacked/swdbuild.<TAG>-<commit8>/opt/positron/, and the record
#   exec/results/amd-fix-20261128/build/build-<TAG>.txt with the log build-<TAG>.log and the marker build-<TAG>.done.
# Never edit this file while a copy of it runs (bash reads a script from the shared folder step by step).
set -u
TAG=${TAG:?TAG=<one letter> is required}; REF=${REF:?REF=<commit or branch> is required}
JOBS=${JOBS:-8}; TARGETS=${TARGETS:-'runtron rinzler'}; PATCHES=${PATCHES:-}; TREE=${TREE:-$TAG}
EXEC=/home/jhan/workspace/intel-AMX/exec
RES=$EXEC/results/kprefetch-pr-20261204/build
# FIXBUILD holds the tools, the seed trace and the compiler cache of the fix work. BUILD holds the trees of this work.
FIXBUILD=/home/jhan/workspace/ai-runs/amd-fix-20261128-build
BUILD=/home/jhan/workspace/ai-runs/kprefetch-pr-20261204-build
STAGE=/home/jhan/workspace/ai-runs/kprefetch-pr-20261204-stage/unpacked
LOG=$RES/build-$TAG.log
NLOG=$RES/build-$TAG-ninja.log
REPO=/home/jhan/workspace/tron
WT=$BUILD/swd-$TREE
REG=$EXEC/pr5022-amxoff-ab-20261126/models.amxoff.yaml
TRACE=ingested-meta-models-Muse-Glimmer-30B
TRACE_SRC=$FIXBUILD/seed-traces/b47f/$TRACE
UV_DIR=$FIXBUILD/tools/uv-0.9.5
CONF="--preset native -DBUILD_INGEST_MODELS=ON -DTRON_AMX_DISPATCH=ON -DDEV_MODEL_CONFIG=$WT/models.amxoff.yaml"
mkdir -p "$RES" "$BUILD" || exit 1
exec >>"$LOG" 2>&1
ts() { date -u +%FT%TZ; }
PIN="nice -n10"
mark() { echo "$1" >"$RES/build-$TAG.done"; echo "=== build $TAG finished $(ts): $1 ==="; }
fail() { mark "failed: $*"; exit 1; }
[ "$(hostname)" = claude-sw-dev-01 ] || { echo "this script runs inside the container claude-dev on sw-dev-01 (here: $(hostname))"; exit 1; }
exec {BUILD_LOCK_FD}>"/tmp/kprefetch-pr-20261204.build-$TREE.lock"
flock -n "$BUILD_LOCK_FD" || { echo "$(ts) another build runs in tree $TREE; this copy exits"; exit 1; }
rm -f "$RES/build-$TAG.done"
SHA=$(git -C "$REPO" rev-parse "$REF^{commit}" 2>/dev/null) || fail "$REF is not visible in $REPO"
echo "=== build $TAG started $(ts) pid $$ on $(hostname) ref=$REF sha=$SHA tree=$TREE patches=[$PATCHES] conf=[$CONF] targets=[$TARGETS] jobs=$JOBS ==="
echo "uptime: $(uptime)"
[ -x "$UV_DIR/uv" ] || fail "no uv in $UV_DIR"
[ -e "$TRACE_SRC/torch-export.stamp" ] || fail "no seed trace in $TRACE_SRC"
if [ ! -e "$WT/.git" ]; then
  git -C "$REPO" worktree add --detach "$WT" "$SHA" || fail "git worktree add $WT failed"
  echo "$(ts) worktree $WT added at $SHA"
fi
[ "$(git -C "$WT" rev-parse HEAD 2>/dev/null)" = "$SHA" ] || fail "$WT is not at $SHA (it is at $(git -C "$WT" rev-parse --short HEAD 2>/dev/null))"
cp "$REG" "$WT/models.amxoff.yaml" || fail "copy of $REG failed"
if [ ! -d "$WT/ingest/traces/$TRACE" ]; then
  mkdir -p "$WT/ingest/traces" && cp -r "$TRACE_SRC" "$WT/ingest/traces/" || fail "cp -r $TRACE_SRC failed"
  echo "$(ts) trace copied from $TRACE_SRC"
fi
[ -e "$WT/ingest/traces/$TRACE/torch-export.stamp" ] || fail "no Glimmer trace stamp under $WT/ingest/traces/$TRACE"
cd "$WT" || fail "cd $WT"
# Bring the tree to REF plus the patches. A patch that the tree holds already is left as it is.
for p in $PATCHES; do
  [ -r "$p" ] || fail "no patch file $p"
  if git apply --reverse --check "$p" 2>/dev/null; then echo "$(ts) patch $(basename "$p"): the tree holds it already"
  else git apply "$p" || fail "patch $p does not apply"; echo "$(ts) patch $(basename "$p") applied"; fi
done
# The tree must be exactly REF plus the patches. The expected difference comes from a scratch index.
want=$(export GIT_INDEX_FILE="/tmp/kprefetch-pr-20261204.index-$TAG.$$"; git read-tree "$SHA" || exit 1
       for p in $PATCHES; do git apply --cached "$p" || exit 1; done
       git diff-index -p --cached "$SHA"; rc=$?; rm -f "$GIT_INDEX_FILE"; exit $rc) || fail "the expected difference could not be computed"
git diff "$SHA" -- . >"$RES/build-$TAG.diff"
[ "$want" = "$(cat "$RES/build-$TAG.diff")" ] || { diff <(echo "$want") "$RES/build-$TAG.diff" | head -20; fail "tree $TREE is not $SHA plus the patches [$PATCHES]"; }
n_diff=$(grep -c -E '^[+-][^+-]' "$RES/build-$TAG.diff")
echo "$(ts) source changes against $SHA: $n_diff changed lines, sha256 of the difference $(sha256sum <"$RES/build-$TAG.diff" | cut -c1-16)"
t0=$(date +%s)
export PATH=$UV_DIR:$HOME/.ghcup/bin:$PATH
export CCACHE_DIR=$FIXBUILD/ccache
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
record() {
  echo "tag $TAG worktree $WT on $(hostname)"
  echo "patches on the tip: [$(for p in $PATCHES; do printf '%s ' "$(basename "$p")"; done)] difference kept as build-$TAG.diff, sha256 $(sha256sum <"$RES/build-$TAG.diff" | cut -c1-16)"
  echo "tip $(git rev-parse HEAD) ($(git log -1 --format='%ci %s' | cut -c1-120)); changed source lines: $n_diff"
  echo "configure: cmake $CONF -DCMAKE_C_COMPILER=clang-19 -DCMAKE_CXX_COMPILER=clang++-19 -DCMAKE_CXX_COMPILER_LAUNCHER=ccache"
  echo "cache: $(grep -E '^(CMAKE_BUILD_TYPE|TRON_AMX_DISPATCH|BUILD_INGEST_MODELS|DEV_MODEL_CONFIG|CMAKE_CXX_COMPILER|CMAKE_LINKER|CMAKE_AR):' gen/CMakeCache.txt | tr '\n' ' ')"
  echo "compiler: $(clang++-19 --version | head -1)"
  echo "C++ library: $(clang++-19 -v -x c++ -E /dev/null 2>&1 | grep 'Selected GCC installation')"
  echo "targets: $TARGETS; built $(ts) in $(( $(date +%s) - t0 )) s with -j$JOBS"
  for tg in $TARGETS; do sha256sum "gen/$tg"; done
  echo "ninja steps: $(grep -c -E '^\[[0-9]+/[0-9]+\]' "$NLOG" || true)"
}
if [ -x gen/rinzler ]; then
  n_glm=$(grep -a -o 'ingested-meta-models--Muse-Glimmer-30B' gen/rinzler | wc -l)
  n_l8b=$(grep -a -o 'llama-3\.1-8b-instruct-good' gen/rinzler | wc -l)
  ver=swdbuild.$TAG-$(git rev-parse --short=8 HEAD); dst=$STAGE/$ver/opt/positron
  mkdir -p "$dst/bin" "$dst/lib" "$dst/config" || fail "mkdir $dst"
  cp gen/rinzler gen/src/libversion.so "$dst/bin/" && cp gen/libfuse3_external-prefix/src/libfuse3_external-build/lib/libfuse3.so.3.17.4 "$dst/lib/" \
    && cp config/resource-map.yaml "$dst/config/" || fail "staging to $dst"
  { record
    echo "staged as $ver"
    ( cd "$dst" && sha256sum bin/rinzler bin/libversion.so lib/libfuse3.so.3.17.4 config/resource-map.yaml )
    echo "size of rinzler: $(stat -c %s "$dst/bin/rinzler") bytes; TLS segment: $(readelf -lW "$dst/bin/rinzler" 2>/dev/null | awk '$1=="TLS"{print "file size " $5 ", memory size " $6 ", alignment " $NF}')"
    echo "checks: Glimmer slug literals in rinzler = $n_glm (need > 0); llama slug literals = $n_l8b (need > 0)"
  } >"$RES/build-$TAG.txt"
  cat "$RES/build-$TAG.txt"
  [ "${n_glm:-0}" -gt 0 ] || fail "the Glimmer model slug is missing from gen/rinzler"
  [ "${n_l8b:-0}" -gt 0 ] || fail "the llama model slug is missing from gen/rinzler"
else
  record >"$RES/build-$TAG.txt"; cat "$RES/build-$TAG.txt"
fi
mark ok
