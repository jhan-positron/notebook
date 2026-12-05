#!/usr/bin/env bash
# amd-regress-20261127, step 1d: copy the four runtron builds from the shared folder to the local disk of the test
# machine and check every file against its sha256 list. runtron = the command-line tool of tron (the inference
# program under test). Arm z is a second copy of build x: the same-build control of the plan.
# Each tree gets the path that it has on the build machine: $BINROOT/b35-amxoff-<arm>.
# Usage: SETTINGS=<settings file> bash fetch-binaries.sh
set -u
. "${SETTINGS:?SETTINGS=<settings file> is required}"
[ "$(hostname)" = "$HOST" ] || { echo "this settings file is for $HOST (here: $(hostname))"; exit 1; }
rc=0
for arm in x a b y z; do
  src=$arm; [ $arm = z ] && src=x
  dst=$BINROOT/b35-amxoff-$arm
  mkdir -p "$dst" && cp -a "$STAGE/$src/." "$dst/" || { echo "copy of arm $arm failed"; rc=1; continue; }
  if ( cd "$dst" >/dev/null 2>&1 && sha256sum --quiet -c SHA256SUMS ); then
    got=$(sha256sum "$dst/gen/runtron" | cut -c1-64); want=$(eval echo \$SHA_$arm)
    [ "$got" = "$want" ] && echo "arm $arm: files match their list, runtron sha256 $got (commit $(cut -c1-10 "$dst/COMMIT"))" || { echo "arm $arm: runtron sha256 $got differs from the settings file ($want)"; rc=1; }
  else echo "arm $arm: a file differs from its sha256 list"; rc=1; fi
done
exit $rc
