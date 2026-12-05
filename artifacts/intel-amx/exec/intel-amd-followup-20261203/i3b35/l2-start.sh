#!/usr/bin/env bash
# pr5666-intel-amd-20261201: copy of exec/amd-fix-20261128/l2-start.sh of 2026-12-01. Change: the optional wrap
# program WRAP in front of rinzler (see below).
# amd-fix-20261128 (copied from exec/amd-regress-20261127 on 2026-11-28; additions: a second folder for the
# builds of this work, and every "<3 letters>build." version counts as a build of our own).
# Level L2 of status/debug-amd-regression.md: start the rinzler executable of a
# nightly tron package by hand, as a user, outside the platform service.
# Words: tron = the inference program under test. rinzler = its production server. Engine = one rinzler process with
# its own FPGA cards. Package = the nightly package file (tron_<version>_amd64.deb), unpacked without install.
# "--instance k,n" = the k-th of n equal parts of the machine.
# The script copies the files that the server needs to the local disk, starts one engine with a fixed, minimal
# environment and waits until its HTTP port answers. The port listens on 127.0.0.1 only.
# Inputs (environment): VERSION (package version, e.g. 2026.11.26-d78690db), MODEL (model slug with tp2 or tp4),
#   INSTANCE (k,n), PORT, HP (huge pages of 1 GB for the engine), AFFINITY (optional CPU list for the threads that
#   tron does not pin itself; the service of the platform runs the server under taskset in the same way),
#   EXTRA (optional: more rinzler arguments), ENVX (optional: more environment, e.g. TRON_AMX_DISABLE=1).
# Output: the engine keeps running. Its log is $ROOT/tron-$VERSION/log/<instance>.log, its pid in <instance>.pid.
# Stop it with l2-stop.sh.
set -u
VERSION=${VERSION:?}
if [ "${PREPARE_ONLY:-0}" = 1 ]; then MODEL=-; INSTANCE=0,0; PORT=0; HP=0; fi   # PREPARE_ONLY=1 copies the files and ends
MODEL=${MODEL:?}; INSTANCE=${INSTANCE:?}; PORT=${PORT:?}; HP=${HP:?}
AFFINITY=${AFFINITY:-}; EXTRA=${EXTRA:-}; ENVX=${ENVX:-}
# pr5666-intel-amd-20261201: WRAP is an optional program with its arguments that starts rinzler as its child (the
# stack pointer sampler spsample). The pid file then holds the pid of rinzler, so that l2-run.sh and l2-stop.sh
# work as before. The wrap program ends when rinzler ends.
WRAP=${WRAP:-}
SRC=/home/jhan/workspace/ai-runs/amd-regress-20261127-debs/unpacked/$VERSION/opt/positron
# The builds of this work (the build machine check and the builds E, M, F) are staged in a folder of their own.
ALT=/home/jhan/workspace/ai-runs/amd-fix-20261128-stage/unpacked/$VERSION/opt/positron
[ -x "$ALT/bin/rinzler" ] && SRC=$ALT
ROOT=${ROOT:-/var/tmp/jhan/l2}
W=$ROOT/tron-$VERSION
tag=${INSTANCE/,/-}
[ -x "$SRC/bin/rinzler" ] || { echo "$SRC/bin/rinzler is missing"; exit 1; }
mkdir -p "$W/bin" "$W/config" "$W/log" "$W/fuse-$tag" || exit 1
for f in rinzler libversion.so; do cmp -s "$SRC/bin/$f" "$W/bin/$f" || cp "$SRC/bin/$f" "$W/bin/$f" || exit 1; done
cmp -s "$SRC/lib/libfuse3.so.3.17.4" "$W/bin/libfuse3.so.4" || cp "$SRC/lib/libfuse3.so.3.17.4" "$W/bin/libfuse3.so.4" || exit 1
cmp -s "$SRC/config/resource-map.yaml" "$W/config/resource-map.yaml" || cp "$SRC/config/resource-map.yaml" "$W/config/" || exit 1
case $VERSION in ???build.*)
  # A rinzler of our own build searches its two libraries at the places of the build tree (its RUNPATH is
  # $ORIGIN/src and $ORIGIN/libfuse3_external-prefix/src/libfuse3_external-build/lib). Links lead to the files above.
  mkdir -p "$W/bin/src" "$W/bin/libfuse3_external-prefix/src/libfuse3_external-build/lib" || exit 1
  ln -sfn ../libversion.so "$W/bin/src/libversion.so" || exit 1
  ln -sfn ../../../../libfuse3.so.4 "$W/bin/libfuse3_external-prefix/src/libfuse3_external-build/lib/libfuse3.so.4" || exit 1 ;;
esac
[ "${PREPARE_ONLY:-0}" = 1 ] && { echo "files of $VERSION are in $W"; exit 0; }
echo "rinzler sha256 $(sha256sum "$W/bin/rinzler" | cut -c1-64) version $VERSION"
if ss -ltn 2>/dev/null | grep -q ":$PORT "; then echo "port $PORT is in use"; exit 1; fi
pre=""; [ -n "$AFFINITY" ] && pre="taskset -c $AFFINITY"
( cd "$W" || exit 97
  exec env -i HOME="$HOME" USER="$(id -un)" PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin $ENVX \
    $pre $WRAP "$W/bin/rinzler" -m "$MODEL" --instance "$INSTANCE" --port "$PORT" --host 127.0.0.1 --nr_hugepages "$HP" \
    --resource-map "$W/config/resource-map.yaml" --fuse-mount "$W/fuse-$tag" -o $EXTRA ) >"$W/log/$tag.log" 2>&1 </dev/null &
pid=$!
echo "$pid" >"$W/log/$tag.pid"
for i in $(seq 1 180); do
  if ! kill -0 "$pid" 2>/dev/null; then echo "the server ended during the start; last lines:"; tail -15 "$W/log/$tag.log" | cut -c1-250; exit 1; fi
  if curl -s -m 2 "http://127.0.0.1:$PORT/v1/models" >/dev/null 2>&1; then
    if [ -n "$WRAP" ]; then
      rp=$(pgrep -P "$pid" -x rinzler | head -1)
      [ -n "$rp" ] || { echo "the wrap program (pid $pid) has no child named rinzler"; kill -TERM "$pid" 2>/dev/null; exit 1; }
      echo "wrap program pid $pid, rinzler pid $rp"; pid=$rp; echo "$pid" >"$W/log/$tag.pid"
    fi
    echo "port $PORT answers after $((i * 2)) s (pid $pid)"; exit 0
  fi
  sleep 2
done
echo "port $PORT did not answer in 360 s; last lines:"; tail -15 "$W/log/$tag.log" | cut -c1-250
if [ -n "$WRAP" ]; then
  # The pid file still holds the wrap program, and l2-stop.sh stops a program named rinzler only. So the wrap program
  # is stopped here. It passes SIGTERM on to rinzler and ends with it. SIGKILL to the sampler ends rinzler too.
  kill -TERM "$pid" 2>/dev/null; for i in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
  kill -0 "$pid" 2>/dev/null && { echo "the wrap program (pid $pid) did not end after SIGTERM in 30 s; sending SIGKILL"; kill -KILL "$pid"; sleep 1; }
fi
exit 1
