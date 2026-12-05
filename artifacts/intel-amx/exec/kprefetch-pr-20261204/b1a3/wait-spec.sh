#!/usr/bin/env bash
# kprefetch-pr-20261204: start a queue of queue-extra.sh as soon as its run list exists and the queue before it has
# ended with its sweep.
# Why the run list: while a measured run is active, no command of ours is sent to the machine (a login can land on
# a CPU of an engine). So the later queues of a run window are started early, and each one waits here for its run
# list. The run list is written from the agent machine to the shared folder when the earlier results are read.
# Why the second wait: the watchdog of an ended queue sweeps the machine up to 10 s after the end, and its sweep
# ends every engine of ours (guard_sweep finds them by the program file). A queue that takes the lock at once would
# have its first engines ended by that sweep. So this script starts the queue only when no queue of ours and no
# watchdog of ours is left. Release one run list at a time, and the next one only after the queue before it started.
# The wait asks for a listing of the folder every 20 s: a test for one file name can report "missing" for minutes
# on this network file system, and a listing shows a new file at once.
# The wait ends without a start at the stop time (GUARD_STOP_EPOCH, seconds since 1970), or when the file
# <run list>.skip exists.
# Usage (with setsid, so that the queue leads a session of its own, as queue-extra.sh demands):
#   GUARD_STOP_EPOCH=<epoch> setsid nohup bash <local copy>/wait-spec.sh <local copy> <run list> <name> >/dev/null 2>&1 </dev/null &
set -u
S=${1:?the local copy of the script folder}; SPEC=${2:?run list (spec file)}; NAME=${3:?name of the queue}
. "$S/settings-$(hostname).sh"
dir=$(dirname "$SPEC"); base=$(basename "$SPEC")
while :; do
  [ "$(date +%s)" -lt "${GUARD_STOP_EPOCH:?}" ] || exit 6
  list=$(ls "$dir" 2>/dev/null)
  grep -qx "$base.skip" <<<"$list" && exit 0
  grep -qx "$base" <<<"$list" && break
  sleep 20
done
# The search runs on the CPUs of the load client, where no engine thread runs. Brackets: pgrep must not match itself.
while taskset -c "$L2_CLIENT_CPUS" pgrep -u "$(id -u)" -f "[w]atchdog-b1a3.sh|[q]ueue-extra.sh|[q]ueue-pairs.sh" >/dev/null; do
  [ "$(date +%s)" -lt "$GUARD_STOP_EPOCH" ] || exit 6
  sleep 10
done
exec bash "$S/queue-extra.sh" "$S" "$SPEC" "$NAME"
