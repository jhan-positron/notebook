#!/usr/bin/env bash
# amd-mech-20261130, copy for andoria-b1a3 (made 2026-12-01 from exec/amd-fix-20261128/queue-extra.sh): runs from a
# run list, one after the other, each with fresh engines. Step 2 of muse-glimmer/status/PR5666-root-cause.md uses it
# for the counter runs (hook PERFSTAT), and the smoke runs of a run window use it too.
# Words: tron = the inference program under test. Arm = one rinzler file under test with its environment (rinzler =
# the production server of tron). Cell = one model with one load (G, L, C). Hook = an environment variable of
# l2-run.sh that starts a measurement tool during the load, for example PERFSTAT=<start>:<seconds> (event counts).
# Nightly engines, lease, stop time, stop flag, watchdog: see guard-b1a3.sh and watchdog-b1a3.sh.
# The spec file (argument 2) has one run per line:
#   <pass>|<cell>|<arm>|<rounds>|<environment of the engines>|<hooks>|<label>
# Changes against the fix work (machine rules of andoria-b1a3):
#   - GUARD_STOP_EPOCH must be set (the stop time, seconds since 1970). The queue refuses to start without a valid one.
#   - One lock for every queue of ours on the machine: $BINROOT/queue.lock.
#   - The queue starts a watchdog in a session of its own. It ends the queue at the stop time, when the lease turns
#     busy, or when a nightly engine comes up. It sweeps the machine when the queue has ended.
#   - Before every run l2-run.sh asks the rules (lease, nightly engines, stop time). A stopped run ends the queue.
#   - No huge page file is put back. The list of /dev/hugepages is recorded before the first run and after the last.
# The queue runs detached on the machine, from a local copy of this folder (argument 1). Start it with setsid, so
# that it leads a process group of its own:
#   GUARD_STOP_EPOCH=<epoch> setsid nohup bash <local copy>/queue-extra.sh <local copy> <spec file> <name> [<arms file>] >/dev/null 2>&1 </dev/null &
set -u
S=${1:?the local copy of the script folder}; SPEC=${2:?spec file}; NAME=${3:?name of the queue}; ARMSFILE=${4:-}
. "$S/settings-$(hostname).sh"
GUARD_NAME=amd-mech-20261130
R=/home/jhan/workspace/intel-AMX/exec/results/$GUARD_NAME/$HOST
L=$BINROOT/$GUARD_NAME
mkdir -p "$R" "$L"
export GUARD_STOP_EPOCH=${GUARD_STOP_EPOCH:-} GUARD_FLAG=$L/stop.flag
. "$S/guard-b1a3.sh"
ts() { date -u +%FT%TZ; }
end() { echo "$1" >"$R/queue-$NAME.done"; echo "queue-extra $NAME: $1 ($(ts))" >>"$R/queue-extra.log"; rm -f "$L/queue.pid"; exit "${2:-0}"; }
[ -r "$SPEC" ] || end "no spec file $SPEC" 1
[ -z "$ARMSFILE" ] || [ -r "$ARMSFILE" ] || end "no arms file $ARMSFILE" 1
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
if [ -n "$ARMSFILE" ]; then
  # Every variable of the arms file goes to the environment of the chains and of their runs.
  set -a
  # shellcheck disable=SC1090
  . "$ARMSFILE"
  set +a
  cp "$ARMSFILE" "$R/queue-$NAME.arms" 2>/dev/null
fi
TAG=extra-$NAME
{ echo "queue-extra $NAME started $(ts) pid $$ stop time $(date -u -d "@$GUARD_STOP_EPOCH" +%FT%TZ) arms file [$ARMSFILE]"; echo "$SPECTEXT"; } >>"$R/queue-extra.log"
cp "$SPEC" "$R/queue-extra-$NAME.spec" 2>/dev/null
ARMS_ALL=$(awk -F'|' '{print $3}' <<<"$SPECTEXT" | sort -u | tr '\n' ' ')
( exec {QUEUE_FD}>&-; ARMS="$ARMS_ALL" bash "$S/l2-prepare-arms.sh" ) >>"$R/queue-extra.log" 2>&1 || end "prepare failed" 1
fails=0; stopped=""
while IFS='|' read -r pass cell arm rounds envx hooks label; do
  [ -e "$GUARD_FLAG" ] && { stopped=$(head -c 300 "$GUARD_FLAG"); break; }
  # shellcheck disable=SC2086
  ( exec {QUEUE_FD}>&-; exec env $hooks ENVX="$envx" CELLS="$cell" ARMS="$arm" ROUNDS="$rounds" PASSES="$pass" TAG="$TAG" REFUSE_TRIES=120 bash "$S/l2-chain.sh" ) </dev/null
  case $(head -c 8 "$R/chain-$TAG.done" 2>/dev/null) in
    ok*) ;;
    stopped*) stopped=$(head -c 300 "$R/chain-$TAG.done"); break ;;
    *) fails=$((fails + 1)) ;;
  esac
done <<<"$SPECTEXT"
if [ -n "$stopped" ]; then end "stopped before the end of the list: $stopped (chains that failed before: $fails)" 6; fi
if [ $fails -eq 0 ]; then end "done" 0; else end "failed chains: $fails" 1; fi
