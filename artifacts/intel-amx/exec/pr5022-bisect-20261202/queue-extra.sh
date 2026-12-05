#!/usr/bin/env bash
# pr5022-bisect-20261202: copied from exec/amd-fix-20261128 on 2026-12-02 for the block search of tron PR 5022.
# Changed: the results folder is exec/results/pr5022-bisect-20261202, the local folder on the test machine is
# /var/tmp/jhan/pr5022-bisect-20261202. The text of the fix work follows; "amd-fix-20261128" in it names the source.
# amd-fix-20261128: extra runs with a measurement tool (a sampler or a profile), used by step S4 check 5 and by
# step S5 item 4 of muse-glimmer/status/fix-amd-regression.md. An extra run is never part of a counted pass or of a
# pilot comparison, because a measurement tool adds time.
# Words: tron = the inference program under test. Arm = one rinzler file under test with its environment (rinzler =
# the production server of tron). Cell = one model with one load (G, L, C). Hook = an environment variable of
# l2-run.sh that starts a measurement tool during the load: PERFSP=<start>:<seconds> (stack pointer sampler),
# PERFMEM=<start>:<seconds> (memory sampler), PERF=<start>:<seconds> (profile of executed instructions).
# The spec file (argument 2) has one run per line:
#   <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
# The runs go one after the other, in the order of the file. Every run is a chain of its own with fresh engines.
# An optional arms file (argument 4) is a bash file that defines more arms: L2_VER_<arm>, L2_SHA_<arm>,
# L2_ENV_<arm> or L2_ENV_<arm>_<cell>. It is copied to the results folder.
# The queue runs detached on the test machine, from a local copy of this folder (argument 1), and takes the queue
# lock.
# Usage: (setsid nohup bash <local copy>/queue-extra.sh <local copy> <spec file> <name> [<arms file>] >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; SPEC=${2:?spec file}; NAME=${3:?name of the queue}; ARMSFILE=${4:-}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/pr5022-bisect-20261202/$HOST
L=$BINROOT/pr5022-bisect-20261202
mkdir -p "$R" "$L"
[ -r "$SPEC" ] || { echo "no spec file $SPEC" >"$R/queue-$NAME.done"; exit 1; }
[ -z "$ARMSFILE" ] || [ -r "$ARMSFILE" ] || { echo "no arms file $ARMSFILE" >"$R/queue-$NAME.done"; exit 1; }
SPECTEXT=$(grep -v '^#' "$SPEC" | grep .)
exec {QUEUE_FD}>"$L/queue.lock"
flock "$QUEUE_FD"
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do sleep 5; done
echo $$ >"$L/queue.pid"
export SETTINGS=$S/settings-$HOST.sh
if [ -n "$ARMSFILE" ]; then
  # Every variable of the arms file goes to the environment of the chains and of their runs.
  set -a
  # shellcheck disable=SC1090
  . "$ARMSFILE"
  set +a
  cp "$ARMSFILE" "$R/queue-$NAME.arms" 2>/dev/null
fi
TAG=extra-$NAME
{ echo "queue-extra $NAME started $(date -u +%FT%TZ) pid $$ arms file [$ARMSFILE]"; echo "$SPECTEXT"; } >>"$R/queue-extra.log"
cp "$SPEC" "$R/queue-extra-$NAME.spec" 2>/dev/null
ARMS_ALL=$(awk -F'|' '{print $3}' <<<"$SPECTEXT" | sort -u | tr '\n' ' ')
( exec {QUEUE_FD}>&-; ARMS="$ARMS_ALL" bash "$S/l2-prepare-arms.sh" ) >>"$R/queue-extra.log" 2>&1 || { echo "prepare failed" >"$R/queue-$NAME.done"; rm -f "$L/queue.pid"; exit 1; }
fails=0
while IFS='|' read -r pass cell arm rounds envx hooks label; do
  # shellcheck disable=SC2086
  ( exec {QUEUE_FD}>&-; exec env $hooks ENVX="$envx" CELLS="$cell" ARMS="$arm" ROUNDS="$rounds" PASSES="$pass" TAG="$TAG" REFUSE_TRIES=120 bash "$S/l2-chain.sh" ) </dev/null
  grep -q '^ok' "$R/chain-$TAG.done" 2>/dev/null || fails=$((fails + 1))
done <<<"$SPECTEXT"
echo "queue-extra $NAME ended $(date -u +%FT%TZ), chains that did not end with ok: $fails" >>"$R/queue-extra.log"
if [ $fails -eq 0 ]; then echo done >"$R/queue-$NAME.done"; else echo "failed chains: $fails" >"$R/queue-$NAME.done"; fi
rm -f "$L/queue.pid"
