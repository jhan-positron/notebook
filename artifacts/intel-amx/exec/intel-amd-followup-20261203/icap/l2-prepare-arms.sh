#!/usr/bin/env bash
# intel-amd-followup-20261203: copy of exec/intel-amd-diff-20261202/i3b35/l2-prepare-arms.sh of 2026-12-03 for the follow-up tests
# (items 1 and 3 of exec/intel-amd-followup-20261203/intel-queue.md). Change: the results folder and the local folder
# carry the name of this work. The text of the earlier copy follows.
# intel-amd-diff-20261202: copy of exec/pr5666-intel-amd-20261201/l2/l2-prepare-arms.sh of 2026-12-02 for test 2 of the plan
# muse-glimmer/status/PR5666-intel-amd-difference.md. Change: the results folder and the local folder carry the name
# of this work. The text of the earlier copy follows.
# pr5666-intel-amd-20261201: copy of exec/amd-fix-20261128/l2-prepare-arms.sh of 2026-12-01. Changes: the results folder and the local
# folder carry the name of this work.
# amd-fix-20261128 (copied from exec/amd-regress-20261127 on 2026-11-28, unchanged apart from the results folder):
# copy the files of every arm of a level L2 test to the local disk BEFORE the passes, all in
# the same way, and record where the kernel keeps them in memory.
# Why: the kernel keeps file content in memory (the page cache), on the memory of one CPU socket (NUMA node) or the
# other. The first look at level L3 found two copies of one file in different states and with different rates. So
# this script gives every arm the same state: each file is written once by a process on one CPU of NUMA node 0
# (new page-cache pages come from the node of the CPU that writes them), and then read once in full.
# Words: arm = one rinzler file under test (rinzler = the production server of tron). x, y, z, u, v are nightly
# packages, X, A, B, Y our own builds (see the settings file).
# Inputs (environment): SETTINGS, ARMS (e.g. "x y z X A B Y"), CPU (default 0; a CPU of NUMA node 0).
# Output: exec/results/amd-fix-20261128/<host>/filepages-l2-<UTC time>.txt
set -u
HERE=$(dirname "$(readlink -f "$0")")
. "${SETTINGS:?SETTINGS=<settings file> is required}"
ARMS=${ARMS:?}; CPU=${CPU:-0}
RES=/home/jhan/workspace/intel-AMX/exec/results/intel-amd-followup-20261203/$HOST
[ "$(hostname)" = "$HOST" ] || { echo "the settings file is for $HOST"; exit 1; }
out=$RES/filepages-l2-$(date -u +%Y%m%dT%H%MZ).txt
files=""
(
  echo "### l2-prepare-arms.sh on $HOST $(date -u +%FT%TZ) arms=[$ARMS] writer CPU $CPU (NUMA node $(cat /sys/devices/system/cpu/cpu$CPU/topology/physical_package_id))"
  for arm in $ARMS; do
    ver=$(eval echo "\$L2_VER_$arm"); want=$(eval echo "\$L2_SHA_$arm")
    [ -n "$ver" ] || { echo "arm $arm: no version in the settings file"; exit 1; }
    ROOT=$BINROOT/l2-arm-$arm VERSION=$ver PREPARE_ONLY=1 taskset -c "$CPU" bash "$HERE/l2-start.sh" || { echo "arm $arm: the copy failed"; exit 1; }
    f=$BINROOT/l2-arm-$arm/tron-$ver/bin/rinzler
    taskset -c "$CPU" cat "$f" "$(dirname "$f")/libversion.so" "$(dirname "$f")/libfuse3.so.4" >/dev/null
    sha=$(sha256sum "$f" | cut -c1-16)
    echo "arm $arm: $f sha256 $sha (expected $want) $([ "$sha" = "$want" ] && echo ok || echo MISMATCH)"
    [ "$sha" = "$want" ] || exit 1
    files="$files $f"
  done
  taskset -c "$CPU" python3 -B "$HERE/filepages.py" --sections $files
) >"$out" 2>&1
rc=$?
cut -c1-220 "$out"
exit $rc
