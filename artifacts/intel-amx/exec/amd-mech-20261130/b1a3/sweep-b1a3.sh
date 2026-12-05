#!/usr/bin/env bash
# amd-mech-20261130: end everything of ours on andoria-b1a3 by hand, and check that the machine is clean.
# Words: sweep = guard_sweep of guard-b1a3.sh. It ends the engines of ours (processes whose program file lies under
# $BINROOT) and every process of the session of the newest queue (scripts, load client, perf), releases the
# statistics mounts, removes the pid files that engines of ours wrote, and checks that this account holds no huge
# page file. A script of ours that runs outside a queue is not found: the list "all processes of this account" of
# the mode check shows it.
# The watchdog of a queue runs the same sweep by itself. This script is for a stop by hand and for the last check
# of a run window. It writes the stop flag first, so that no queue starts a new run.
# It touches no process of another account, no nightly engine, no huge page file and no setting.
# Usage on the machine: bash sweep-b1a3.sh [check]     ("check" only lists what is left and ends nothing)
# Last line: SWEEP-CLEAN or SWEEP-NOT-CLEAN (exit code 0 or 1).
set -u
HERE=$(dirname "$(readlink -f "$0")")
. "$HERE/settings-$(hostname).sh"
GUARD_NAME=amd-mech-20261130
R=/home/jhan/workspace/intel-AMX/exec/results/$GUARD_NAME/$HOST
L=$BINROOT/$GUARD_NAME
GUARD_FLAG=$L/stop.flag
. "$HERE/guard-b1a3.sh"
mkdir -p "$R" "$L"
if [ "${1:-}" = check ]; then
  echo "$(guard_ts) check only on $HOST"
  sid=""; since=0; [ -r "$L/queue.sid" ] && read -r sid since _ <"$L/queue.sid"
  echo "processes of ours:"; { guard_our_processes; [ -n "$sid" ] && guard_session_processes "$sid" "$((since - 60))"; } | sort -u -k1,1n | sed 's/^/   /'
  echo "processes of this account that hold a huge page file:"; guard_hugepage_holders | sed 's/^/   /'
  echo "mounts under $BINROOT: $(grep -c " $BINROOT/" /proc/mounts)"
  echo "pid files of ours in /var/log/positron: $(for f in /var/log/positron/rinzler-*.run; do [ -e "$f" ] && [ -O "$f" ] && printf '%s ' "$f"; done)"
  echo "all processes of this account:"; ps -u "$(id -u)" -o pid=,etime=,args= | cut -c1-150 | sed 's/^/   /'
  if [ -z "$(guard_our_processes)" ] && { [ -z "$sid" ] || [ -z "$(guard_session_processes "$sid" "$((since - 60))")" ]; } && [ -z "$(guard_hugepage_holders)" ] && [ "$(grep -c " $BINROOT/" /proc/mounts)" -eq 0 ]; then echo "$(guard_ts) SWEEP-CLEAN (check only)"; exit 0; fi
  echo "$(guard_ts) SWEEP-NOT-CLEAN (check only)"; exit 1
fi
echo "$(guard_ts) sweep by hand" >"$GUARD_FLAG"
log=$R/sweep-by-hand.log
# The session of the newest queue (written by the queue at its start): "<session id> <epoch of the start> <name>".
sid=""; since=0; [ -r "$L/queue.sid" ] && read -r sid since _ <"$L/queue.sid"
guard_sweep "$log" "$sid" "$((since - 60))"; rc=$?
tail -12 "$log"
exit $rc
