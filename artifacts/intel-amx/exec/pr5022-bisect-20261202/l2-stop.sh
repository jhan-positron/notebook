#!/usr/bin/env bash
# pr5022-bisect-20261202: copied from exec/amd-fix-20261128 on 2026-12-02 for the block search of tron PR 5022.
# Changed: the results folder is exec/results/pr5022-bisect-20261202, the local folder on the test machine is
# /var/tmp/jhan/pr5022-bisect-20261202. The text of the fix work follows; "amd-fix-20261128" in it names the source.
# amd-regress-20261127: stop the rinzler engines that l2-start.sh started for one package version, and clean up:
# the statistics mounts (FUSE) are released. The huge page files are left to restore-hugepages.sh, or removed here
# when RMHP=1 (only files of this account that no process has mapped).
# Inputs (environment): VERSION (package version), RMHP (default 0).
set -u
VERSION=${VERSION:?}; ROOT=${ROOT:-/var/tmp/jhan/l2}; W=$ROOT/tron-$VERSION
for p in "$W"/log/*.pid; do
  [ -e "$p" ] || continue
  pid=$(cat "$p")
  if kill -0 "$pid" 2>/dev/null && [ "$(basename "$(readlink /proc/$pid/exe 2>/dev/null)")" = rinzler ]; then
    kill -TERM "$pid"; for i in $(seq 1 30); do kill -0 "$pid" 2>/dev/null || break; sleep 1; done
    kill -0 "$pid" 2>/dev/null && { echo "pid $pid did not end after SIGTERM in 30 s; sending SIGKILL"; kill -KILL "$pid"; sleep 1; }
    echo "stopped the engine of $(basename "$p" .pid) (pid $pid)"
  fi
  rm -f "$p"
done
for m in "$W"/fuse-*; do [ -d "$m" ] && mountpoint -q "$m" && { fusermount3 -u "$m" 2>/dev/null; echo "released the statistics mount $m"; }; done
if [ "${RMHP:-0}" = 1 ]; then
  for f in /dev/hugepages/slice-*-of-8; do [ -e "$f" ] && [ -O "$f" ] && ! fuser -s "$f" 2>/dev/null && rm -f "$f" && echo "removed the huge page file $f (ours, not mapped)"; done
fi
exit 0
