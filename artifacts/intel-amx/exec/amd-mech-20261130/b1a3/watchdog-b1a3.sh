#!/usr/bin/env bash
# amd-mech-20261130: the watchdog of one queue on andoria-b1a3. It makes sure that nothing of ours runs past the stop
# time, and that the machine is clean when the queue has ended.
# Words: queue = one detached script of ours that runs tests one after the other (queue-extra.sh, queue-pairs.sh,
# queue-smoke.sh). Stop time = GUARD_STOP_EPOCH, 02:10 UTC of the run window. Lease = the file that the nightly
# test writes while it holds the machine. Sweep = guard_sweep of guard-b1a3.sh: it ends every process of ours,
# releases the statistics mounts and checks that no huge page file is held.
# The queue starts this script in a session of its own (setsid), so a signal to the queue does not reach it.
# It looks every 10 s:
#   - the queue has ended: sweep, record, exit;
#   - the stop time is reached, the lease is busy, or a nightly engine is up: write the stop flag, end the process
#     group of the queue (SIGTERM, after 40 s SIGKILL), sweep, record, exit.
# So this process ends at the stop time at the latest, plus the time of the sweep (under 90 s).
# Usage: setsid bash watchdog-b1a3.sh <script folder> <pid of the queue> <name of the queue>   (GUARD_STOP_EPOCH set)
set -u
S=${1:?script folder}; QPID=${2:?pid of the queue}; QNAME=${3:?name of the queue}
. "$S/settings-$(hostname).sh"
GUARD_NAME=amd-mech-20261130
R=/home/jhan/workspace/intel-AMX/exec/results/$GUARD_NAME/$HOST
L=$BINROOT/$GUARD_NAME
GUARD_FLAG=${GUARD_FLAG:-$L/stop.flag}
. "$S/guard-b1a3.sh"
mkdir -p "$R" "$L"
log=$R/watchdog-$QNAME.log
# The queue is started with setsid, so its pid is the id of its session and of its process group. The sweep ends
# every process of that session that started after this moment minus 60 s.
SINCE=$(( $(date +%s) - 60 )); QSID=""
[ "$(ps -o sid= -p "$QPID" 2>/dev/null | tr -d ' ')" = "$QPID" ] && QSID=$QPID
echo "$(guard_ts) watchdog pid $$ for queue $QNAME (pid $QPID): stop time $(date -u -d "@${GUARD_STOP_EPOCH:-0}" +%FT%TZ)" >>"$log"
guard_stop_time_valid >>"$log" 2>&1 || { echo "$(guard_ts) the stop time is not valid: the queue is ended now" >>"$log"; GUARD_STOP_EPOCH=0; }
why=""
while kill -0 "$QPID" 2>/dev/null; do
  if [ "$(guard_now)" -ge "$GUARD_STOP_EPOCH" ]; then why="the stop time is reached"
  elif guard_lease_busy; then why="the lease is busy: the nightly test holds the machine"
  elif guard_nightly_engines_active; then why="a nightly engine is up"
  fi
  [ -n "$why" ] && break
  sleep 10
done
if [ -n "$why" ]; then
  echo "$(guard_ts) $why: the queue $QNAME is ended" >>"$log"
  echo "$(guard_ts) watchdog: $why" >"$GUARD_FLAG"
  # The queue was started with setsid, so its pid is the id of its process group.
  if [ "$(ps -o pgid= -p "$QPID" 2>/dev/null | tr -d ' ')" = "$QPID" ]; then
    kill -TERM -- "-$QPID" 2>/dev/null
    for i in $(seq 1 40); do kill -0 -- "-$QPID" 2>/dev/null || break; sleep 1; done
    kill -KILL -- "-$QPID" 2>/dev/null
  else
    echo "$(guard_ts) the queue is not the leader of a process group: the sweep ends its processes one by one" >>"$log"
    kill -TERM "$QPID" 2>/dev/null
  fi
  echo "stopped: $why" >"$R/queue-$QNAME.done"
else
  echo "$(guard_ts) the queue $QNAME has ended by itself" >>"$log"
fi
guard_sweep "$log" "$QSID" "$SINCE"
{ echo "### /dev/hugepages after the queue $QNAME, $(guard_ts)"; ls -l --time-style=long-iso /dev/hugepages; grep -E 'HugePages_(Total|Free)' /proc/meminfo; } >"$R/hugepages-$QNAME-after.txt" 2>&1
rm -f "$L/watchdog-$QNAME.pid"
echo "$(guard_ts) watchdog ends" >>"$log"
