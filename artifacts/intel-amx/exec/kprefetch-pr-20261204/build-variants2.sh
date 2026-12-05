#!/usr/bin/env bash
# kprefetch-pr-20261204: build the two variants of the fix with another prefetch distance for the llama-3.1-8b
# kernel (kv_mul 4): tag m = 16 K rows ahead, tag w = 32 K rows ahead. The Muse Glimmer kernel (kv_mul 16) keeps 8.
# It runs on the agent machine, one build after the other in the tree swd-pr on the build machine sw-dev-01, and
# leaves the tree at the base state. Exploring builds: they are no part of the PR.
set -u
E=/home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204
B=/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/build
WT=/home/jhan/workspace/ai-runs/kprefetch-pr-20261204-build/swd-pr
NEW=/home/jhan/workspace/ai-runs/kprefetch-pr-20261204-stage/unpacked
OLD=/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked
for pair in ${PAIRS:-m:llama16 w:llama32}; do
  tag=${pair%%:*}; n=${pair##*:}; patch=$E/k-row-prefetch-$n.patch
  [ -z "$(git -C "$WT" status --short | grep -v 'models.amxoff.yaml')" ] || { echo "tree is not at the base state before build $tag"; exit 1; }
  date -u +"%FT%TZ start of build $tag (variant $n)"
  ssh -o BatchMode=yes -o ConnectTimeout=15 jhan@sw-dev-01 "podman exec -d claude-dev env TAG=$tag REF=cef015a563 TREE=pr PATCHES=$patch bash $E/build-swdev.sh" >/dev/null 2>&1 || { echo "ssh start of build $tag failed"; exit 1; }
  for i in $(seq 1 120); do ls "$B" | grep -q "^build-$tag.done$" && break; sleep 15; done
  ls "$B" >/dev/null; echo "build $tag: $(cat "$B/build-$tag.done" 2>/dev/null)"
  [ "$(cat "$B/build-$tag.done" 2>/dev/null)" = ok ] || { echo "build $tag did not end with ok"; git -C "$WT" apply --reverse "$patch" 2>/dev/null; exit 1; }
  grep -E "gen/rinzler|staged as|built " "$B/build-$tag.txt" | cut -c1-120
  cp -r "$NEW/swdbuild.$tag-cef015a5" "$OLD/" && echo "copied to the stage folder of the run scripts: $(sha256sum "$OLD/swdbuild.$tag-cef015a5/opt/positron/bin/rinzler" | cut -c1-16)"
  git -C "$WT" apply --reverse "$patch" || { echo "the patch of build $tag could not be taken out"; exit 1; }
done
date -u +"%FT%TZ both variant builds done; tree: [$(git -C "$WT" status --short | tr '\n' ' ')]"
