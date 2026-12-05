#!/usr/bin/env bash
# amd-mech-20261130, copy for andoria-b1a3 (made 2026-12-01 from exec/amd-fix-20261128/queue-pairs.sh): pilot
# comparisons by rule 2 of section 4.4 of muse-glimmer/status/fix-amd-regression.md. Step 5 of
# muse-glimmer/status/PR5666-root-cause.md uses it, and the first run window uses it to repeat fact 1 of that plan.
# Words: tron = the inference program under test. Arm = one rinzler file under test (rinzler = the production
# server of tron). Pilot run = a run with tron's own attention timers (TRON_ATTN_STATS=1), 1 round; it gives the
# time of one software-attention layer and is not counted as a rate. Pilot comparison = side A against side B by
# that time, with 4 fresh pairs of pilot runs (and once 4 more when it is open). Reference run = a pilot run of
# nightly file x or y at its default setting.
# Nightly engines, lease, stop time, stop flag, watchdog: see guard-b1a3.sh and watchdog-b1a3.sh.
# The spec file (argument 3) has one comparison per line:
#   <first pass>|<arm of side A>|<environment of side A>|<arm of side B>|<environment of side B>|<label>
# Pair i (0 to 3) of a comparison has the runs <cell>__<arm A>__p<first pass + 2i> and
# <cell>__<arm B>__p<first pass + 2i + 1>. Side A runs first in the pairs 0 and 2, side B in the pairs 1 and 3.
# The queue goes pair by pair through all comparisons, so a slow drift of the machine reaches every comparison
# in the same way. Reference runs of x and y (passes of argument 4, three numbers): before pair 0, after pair 1,
# and after pair 3. pilot-compare.py reads the pairs.
# Changes against the fix work (machine rules of andoria-b1a3): the same as in queue-extra.sh of this folder.
#   GUARD_STOP_EPOCH=<epoch> setsid nohup bash <local copy>/queue-pairs.sh <local copy> <cell> <spec file> "<3 reference passes>" <name> >/dev/null 2>&1 </dev/null &
set -u
S=${1:?the local copy of the script folder}; CELL=${2:?cell}; SPEC=${3:?spec file}; REFS=${4:?three reference passes}; NAME=${5:?name of the queue}
. "$S/settings-$(hostname).sh"
GUARD_NAME=amd-mech-20261130
R=/home/jhan/workspace/intel-AMX/exec/results/$GUARD_NAME/$HOST
L=$BINROOT/$GUARD_NAME
mkdir -p "$R" "$L"
export GUARD_STOP_EPOCH=${GUARD_STOP_EPOCH:-} GUARD_FLAG=$L/stop.flag
. "$S/guard-b1a3.sh"
ts() { date -u +%FT%TZ; }
end() { echo "$1" >"$R/queue-$NAME.done"; echo "queue-pairs $NAME: $1 ($(ts))" >>"$R/queue-pairs.log"; rm -f "$L/queue.pid"; exit "${2:-0}"; }
[ -r "$SPEC" ] || end "no spec file $SPEC" 1
SPECTEXT=$(grep -v '^#' "$SPEC" | grep .)
# The queue must lead a session of its own (setsid). The watchdog ends the queue through its process group, and the
# sweep finds every process that the queue started by the session.
[ "$(ps -o sid= -p $$ | tr -d ' ')" = "$$" ] || end "refused: start the queue with setsid" 2
exec {QUEUE_FD}>"$BINROOT/queue.lock"
# A queue that waits for the lock gives up at the stop time.
until flock -w 30 "$QUEUE_FD"; do
  why=$(guard_stop_time_valid) || end "refused while waiting for the queue lock: $why" 6
done
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do guard_sleep 5 || end "refused: a chain of ours still runs at the stop time" 6; done
# A stop flag of an earlier queue is removed. Then the rules are asked afresh, before anything starts.
rm -f "$GUARD_FLAG"
why=$(guard_run_allowed 0) || end "refused: $why" 6
echo $$ >"$L/queue.pid"
echo "$$ $(date +%s) $NAME" >"$L/queue.sid"   # session id and start time of the newest queue, for sweep-b1a3.sh
( exec {QUEUE_FD}>&-; setsid taskset -c "$L2_CLIENT_CPUS" bash "$S/watchdog-b1a3.sh" "$S" $$ "$NAME" </dev/null >/dev/null 2>&1 & )
{ echo "### /dev/hugepages before the queue $NAME, $(ts)"; ls -l --time-style=long-iso /dev/hugepages; grep -E 'HugePages_(Total|Free)' /proc/meminfo; } >"$R/hugepages-$NAME-before.txt" 2>&1
export SETTINGS=$S/settings-$HOST.sh
TAG=pairs-$NAME
{ echo "queue-pairs $NAME cell $CELL started $(ts) pid $$ stop time $(date -u -d "@$GUARD_STOP_EPOCH" +%FT%TZ) reference passes [$REFS]"; echo "$SPECTEXT"; } >>"$R/queue-pairs.log"
cp "$SPEC" "$R/queue-pairs-$NAME.spec" 2>/dev/null
ARMS_ALL=$(awk -F'|' '{print $2; print $4}' <<<"$SPECTEXT" | sort -u | tr '\n' ' ')
( exec {QUEUE_FD}>&-; ARMS="x y $ARMS_ALL" bash "$S/l2-prepare-arms.sh" ) >>"$R/queue-pairs.log" 2>&1 || end "prepare failed" 1
# One chain. When a rule of the machine stopped it, the queue ends at once.
chain() {  # chain <pass> <arms> <more environment of the engines>
  [ -e "$GUARD_FLAG" ] && end "stopped before the end of the list: $(head -c 300 "$GUARD_FLAG")" 6
  ( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1 $3" CELLS=$CELL ARMS="$2" ROUNDS=1 PASSES="$1" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" ) </dev/null
  case $(head -c 8 "$R/chain-$TAG.done" 2>/dev/null) in stopped*) end "stopped before the end of the list: $(head -c 300 "$R/chain-$TAG.done")" 6 ;; esac
}
ref() { chain "$1" "x y" ""; }
one() { chain "$1" "$2" "$3"; }   # one <pass> <arm> <environment>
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
end "done" 0
