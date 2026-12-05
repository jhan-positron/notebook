#!/usr/bin/env bash
# pr5666-intel-amd-20261201: copy of exec/amd-fix-20261128/queue-pairs.sh of 2026-12-01. Changes: the results folder and the local
# folder carry the name of this work.
# amd-fix-20261128: pilot comparisons (rule 2 of section 4.4 of muse-glimmer/status/fix-amd-regression.md), used
# by the steps S3b, S3c and S4. One queue holds all comparisons of one cell, with the reference runs of rule 4.
# Words: tron = the inference program under test. Arm = one rinzler file under test (rinzler = the production
# server of tron). Pilot run = a run with tron's own attention timers (TRON_ATTN_STATS=1), 1 round; it gives the
# time of one software-attention layer and is not counted as a rate. Pilot comparison = side A against side B by
# that time, with 4 fresh pairs of pilot runs (and once 4 more when it is open). Reference run = a pilot run of
# nightly file x or y at its default setting.
# The spec file (argument 3) has one comparison per line:
#   <first pass>|<arm of side A>|<environment of side A>|<arm of side B>|<environment of side B>|<label>
# Pair i (0 to 3) of a comparison has the runs <cell>__<arm A>__p<first pass + 2i> and
# <cell>__<arm B>__p<first pass + 2i + 1>. Side A runs first in the pairs 0 and 2, side B in the pairs 1 and 3.
# The queue goes pair by pair through all comparisons, so a slow drift of the machine reaches every comparison
# in the same way. Reference runs of x and y (passes of argument 4, three numbers): before pair 0, after pair 1,
# and after pair 3.
# pilot-compare.py reads the pairs. A second block of a comparison is a new spec line with a first pass that is
# 8 higher.
# The queue runs detached on the test machine, from a local copy of this folder (argument 1), and takes the
# queue lock.
# Usage: (setsid nohup bash <local copy>/queue-pairs.sh <local copy> <cell> <spec file> "<3 reference passes>" <name> >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; CELL=${2:?cell}; SPEC=${3:?spec file}; REFS=${4:?three reference passes}; NAME=${5:?name of the queue}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/$HOST
L=$BINROOT/pr5666-intel-amd-20261201
mkdir -p "$R" "$L"
[ -r "$SPEC" ] || { echo "no spec file $SPEC" >"$R/queue-$NAME.done"; exit 1; }
SPECTEXT=$(grep -v '^#' "$SPEC" | grep .)
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[q]ueue-s1[ab].sh" >/dev/null; do sleep 5; done
exec {QUEUE_FD}>"$L/queue.lock"
flock "$QUEUE_FD"
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do sleep 5; done
echo $$ >"$L/queue.pid"
export SETTINGS=$S/settings-$HOST.sh
TAG=pairs-$NAME
{ echo "queue-pairs $NAME cell $CELL started $(date -u +%FT%TZ) pid $$ reference passes [$REFS]"; echo "$SPECTEXT"; } >>"$R/queue-pairs.log"
cp "$SPEC" "$R/queue-pairs-$NAME.spec" 2>/dev/null
ARMS_ALL=$(awk -F'|' '{print $2; print $4}' <<<"$SPECTEXT" | sort -u | tr '\n' ' ')
( exec {QUEUE_FD}>&-; ARMS="x y $ARMS_ALL" bash "$S/l2-prepare-arms.sh" ) >>"$R/queue-pairs.log" 2>&1 || { echo "prepare failed" >"$R/queue-$NAME.done"; exit 1; }
ref() { ( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1" CELLS=$CELL ARMS="x y" ROUNDS=1 PASSES="$1" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" ) </dev/null; }
one() {  # one <pass> <arm> <environment>
  ( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1 $3" CELLS=$CELL ARMS="$2" ROUNDS=1 PASSES="$1" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" ) </dev/null
}
set -- $REFS
ref "$1"
for i in 0 1 2 3; do
  while IFS='|' read -r first arma enva armb envb label; do
    pa=$((first + 2 * i)); pb=$((first + 2 * i + 1))
    if [ $((i % 2)) -eq 0 ]; then one "$pa" "$arma" "$enva"; one "$pb" "$armb" "$envb"; else one "$pb" "$armb" "$envb"; one "$pa" "$arma" "$enva"; fi
  done <<<"$SPECTEXT"
  [ "$i" -eq 1 ] && ref "$2"
done
ref "$3"
echo "queue-pairs $NAME ended $(date -u +%FT%TZ)" >>"$R/queue-pairs.log"
echo done >"$R/queue-$NAME.done"
rm -f "$L/queue.pid"
