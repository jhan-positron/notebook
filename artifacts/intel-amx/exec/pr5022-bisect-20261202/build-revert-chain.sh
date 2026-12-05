#!/usr/bin/env bash
# pr5022-bisect-20261202: build several revert builds of tron PR 5022 one after another in ONE work tree.
# It runs INSIDE the container claude-dev on the build machine sw-dev-01, like build-swdev.sh, which it calls:
#   ssh jhan@sw-dev-01 'podman exec -d claude-dev bash <this file> <tree> "<tag>|<patch names>" ...'
# Words: tron = the inference program under test. PR 5022 = the merge commit 67a380d9c0. A revert build = our build
# (2 models) of the PR commit with one code change of the PR taken out by a patch of patches/revert-*.patch
# (written by revert-patches.py).
# Each argument after the tree is "<tag>|<patch file names, separated by blanks>". Before each build the product
# files of the tree go back to the PR commit, so a build holds only its own patches. A second build in a tree
# compiles only the files that its patches change.
# Never edit this file while a copy of it runs (bash reads a script from the shared folder step by step).
set -u
R=/home/jhan/workspace/intel-AMX/exec/pr5022-bisect-20261202
RES=/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/build
BUILD=/home/jhan/workspace/ai-runs/pr5022-bisect-20261202-build
REF=67a380d9c042ddd9fe200a3e8f88fe9308726546
TREE=${1:?tree name}; shift
LOG=$RES/chain-$TREE.log
mkdir -p "$RES" || exit 1
exec >>"$LOG" 2>&1
ts() { date -u +%FT%TZ; }
echo "=== chain in tree $TREE started $(ts) pid $$ on $(hostname): $* ==="
for spec in "$@"; do
  tag=${spec%%|*}; names=${spec#*|}
  if [ -e "$BUILD/swd-$TREE/.git" ]; then
    git -C "$BUILD/swd-$TREE" checkout -- h src || { echo "$(ts) $tag: the tree could not be reset"; exit 1; }
  fi
  patches=""; for n in $names; do patches="$patches $R/patches/$n"; done
  echo "$(ts) $tag: build starts with the patches [$names]"
  env TAG="$tag" REF="$REF" TREE="$TREE" JOBS=4 PATCHES="$patches" bash "$R/build-swdev.sh"
  echo "$(ts) $tag: build-swdev.sh ended with status $? ($(cat "$RES/build-$tag.done" 2>/dev/null))"
done
echo "=== chain in tree $TREE finished $(ts) ==="
