#!/usr/bin/env bash
# kprefetch-pr-20261204: stage the two runtron builds and a local copy of this script folder on delphi-3b35, and
# print the state of the machine. It runs ON delphi-3b35 and starts no run:
#   ssh delphi-3b35 'bash <shared folder>/i3b35rt/stage-rt.sh rt-01 ["u k s"]'
# Second argument: the build tags to stage (default "u k"). Build s = build k plus one more prefetch request per
# key token, for the V data of the page (exploring build, k-row-prefetch-kv64.patch, no part of the PR).
# Words: tron = the inference program under test. runtron = its command-line tool. Build u = tron main cef015a563.
# Build k = the same commit plus the prefetch request for the K rows. Keep folder = the copies of the four files that
# a runtron build needs, made on the build machine (gen/runtron, gen/src/libversion.so, the FUSE library,
# config/resource-map.yaml). The local trees are /var/tmp/jhan/swd-kprfix-u and -k: both paths have the same length.
set -u
COPY=${1:?name of the local script copy, for example rt-01}
TAGS=${2:-"u k"}
KEEP=/home/jhan/workspace/ai-runs/kprefetch-pr-20261204-stage/runtron
I=/home/jhan/workspace/intel-AMX/exec/kprefetch-pr-20261204/i3b35rt
L=/var/tmp/jhan/kprefetch-pr-20261204
lib=gen/libfuse3_external-prefix/src/libfuse3_external-build/lib
date -u +"%FT%TZ on $(hostname): stage the runtron builds [$TAGS] and the script copy $COPY"
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only"; exit 1; }
n=$(ps -u "$(id -u)" -o args= | grep -c -E "[q]ueue-extra.sh|[l]2-chain.sh|[b]in/rinzler|[g]en/runtron|[q]ueue-3b35-s7.sh")
echo "processes of a queue, an engine or a runtron of our account: $n"
[ "$n" = 0 ] || { echo "NOT STAGED: the machine is in use by our account"; exit 9; }
for tag in $TAGS; do
  src=$KEEP/$tag; dst=/var/tmp/jhan/swd-kprfix-$tag
  [ -x "$src/gen/runtron" ] || { echo "$src/gen/runtron is missing"; exit 1; }
  want=$(cat "$src/SHA256-runtron" 2>/dev/null)
  mkdir -p "$dst/gen/src" "$dst/$lib" "$dst/config" || exit 1
  cp "$src/gen/runtron" "$dst/gen/runtron" && cp "$src/gen/src/libversion.so" "$dst/gen/src/" \
    && cp "$src/$lib/libfuse3.so.3.17.4" "$dst/$lib/" && ln -sfn libfuse3.so.3.17.4 "$dst/$lib/libfuse3.so.4" \
    && cp "$src/config/resource-map.yaml" "$dst/config/" || { echo "copy of build $tag failed"; exit 1; }
  got=$(sha256sum "$dst/gen/runtron" | cut -d' ' -f1)
  { echo "build $tag of kprefetch-pr-20261204, tron main cef015a563$([ "$tag" = k ] && echo " plus k-row-prefetch.patch")$([ "$tag" = s ] && echo " plus k-row-prefetch-kv64.patch (exploring)")"
    echo "staged on $(hostname) $(date -u +%FT%TZ) from $src"
    sha256sum "$dst/gen/runtron" "$dst/gen/src/libversion.so" "$dst/$lib/libfuse3.so.3.17.4" "$dst/config/resource-map.yaml"
  } >"$dst/BUILD-INFO"
  echo "build $tag staged in $dst: runtron sha256 ${got:0:16} $([ "$got" = "$want" ] && echo "(equals the build record)" || echo "(DIFFERS from the build record ${want:0:16})")"
  [ "$got" = "$want" ] || exit 1
done
[ -e "$L/$COPY" ] && { echo "$COPY exists already"; exit 9; }
mkdir -p "$L" && cp -r "$I" "$L/$COPY" && diff -rq "$I" "$L/$COPY" && echo "COPY-IDENTICAL to the shared folder"
bad=0; for f in "$L/$COPY"/*.sh; do bash -n "$f" || bad=1; done; echo "syntax errors: $bad"
echo "--- free huge pages of 1 GiB per NUMA node:"; cat /sys/devices/system/node/node*/hugepages/hugepages-1048576kB/free_hugepages | tr '\n' ' '; echo
ls -la /dev/hugepages/ | tail -n +2 | cut -c1-120
echo "--- free space of the local disk:"; df -h /var/tmp | tail -1
echo "--- accounts logged in:"; who | awk '{print $1}' | sort | uniq -c | tr '\n' ';'; echo
uptime | sed 's/.*load average/load average/'
