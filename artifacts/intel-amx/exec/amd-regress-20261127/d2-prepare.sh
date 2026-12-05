#!/usr/bin/env bash
# amd-regress-20261127, page-cache test: make more copies of the tree of build x on the local disk of the test
# machine. Each copy is one arm of the test and has its own file, so the state of one arm does not change another.
# Words: runtron = the command-line tool of tron (the inference program under test). Page cache = the kernel's
# memory copy of file content. Arm = one copy of the same build with one page-cache state (see chain.sh, ARMDEFS).
# The copy is written by a process on CPU 0 (NUMA node 0) and checked against the sha256 list of build x.
# Usage: SETTINGS=<settings file> ARMS="w v u" bash d2-prepare.sh
set -u
. "${SETTINGS:?SETTINGS=<settings file> is required}"
ARMS=${ARMS:?ARMS=<list of new arms> is required}
[ "$(hostname)" = "$HOST" ] || { echo "this settings file is for $HOST (here: $(hostname))"; exit 1; }
rc=0
for arm in $ARMS; do
  case $arm in x|a|b|y|z) echo "arm $arm is a build of the main test; not touched"; rc=1; continue ;; esac
  dst=$BINROOT/b35-amxoff-$arm
  mkdir -p "$dst" && taskset -c 0 cp -a "$STAGE/x/." "$dst/" || { echo "copy of arm $arm failed"; rc=1; continue; }
  if ( cd "$dst" >/dev/null 2>&1 && sha256sum --quiet -c SHA256SUMS ); then
    got=$(sha256sum "$dst/gen/runtron" | cut -c1-64)
    [ "$got" = "$SHA_x" ] && echo "arm $arm: a copy of build x, runtron sha256 $got" || { echo "arm $arm: runtron sha256 $got differs from build x"; rc=1; }
  else echo "arm $arm: a file differs from its sha256 list"; rc=1; fi
done
exit $rc
