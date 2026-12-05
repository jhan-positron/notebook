#!/usr/bin/env bash
# amd-fix-20261128: copy the runtron files of one build from the build tree in the shared folder to the local disk
# of a test machine, at the relative paths that runtron expects.
# Words: tron = the inference program under test. runtron = its command-line tool. Build tree = the folder
# ~/workspace/ai-runs/amd-fix-20261128-build/swd-<tag> that build-swdev.sh made on the build machine sw-dev-01.
# A runtron build needs four files: gen/runtron, gen/src/libversion.so, the FUSE library under
# gen/libfuse3_external-prefix/, and config/resource-map.yaml.
# The local tree is /var/tmp/jhan/swd-amxfix-<tag>. Its path has the length of the trees of the earlier builds
# (/var/tmp/jhan/b35-amxoff-<tag>), so the start conditions of the process stay equal.
# It runs ON the test machine (delphi-3b35 or an AMD test machine). It starts nothing.
# Usage: bash stage-runtron.sh <tag> [<tag> ...]
# Output: the tree, with a file BUILD-INFO (commit, build record, sha256 of the files).
set -u
BUILD=/home/jhan/workspace/ai-runs/amd-fix-20261128-build
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/build
for tag in "$@"; do
  src=$BUILD/swd-$tag; dst=/var/tmp/jhan/swd-amxfix-$tag
  [ -x "$src/gen/runtron" ] || { echo "$src/gen/runtron is missing"; exit 1; }
  lib=gen/libfuse3_external-prefix/src/libfuse3_external-build/lib
  mkdir -p "$dst/gen/src" "$dst/$lib" "$dst/config" || exit 1
  cp "$src/gen/runtron" "$dst/gen/runtron" && cp "$src/gen/src/libversion.so" "$dst/gen/src/" \
    && cp "$src/$lib/libfuse3.so.3.17.4" "$dst/$lib/" && ln -sfn libfuse3.so.3.17.4 "$dst/$lib/libfuse3.so.4" \
    && cp "$src/config/resource-map.yaml" "$dst/config/" || { echo "copy of build $tag failed"; exit 1; }
  { echo "build $tag, commit $(git -C "$src" rev-parse --short=10 HEAD) ($(git -C "$src" log -1 --format=%s | cut -c1-80))"
    echo "staged on $(hostname) $(date -u +%FT%TZ) from $src"
    ( cd "$dst" && sha256sum gen/runtron gen/src/libversion.so "$lib/libfuse3.so.3.17.4" config/resource-map.yaml )
  } >"$dst/BUILD-INFO"
  want=$(awk '$2=="gen/runtron"{print $1}' "$RES/build-$tag.txt" 2>/dev/null)
  got=$(sha256sum "$dst/gen/runtron" | cut -d' ' -f1)
  echo "build $tag staged in $dst: runtron sha256 ${got:0:16} $([ "$got" = "$want" ] && echo "(equals the build record)" || echo "(DIFFERS from the build record ${want:0:16})")"
  [ "$got" = "$want" ] || exit 1
done
