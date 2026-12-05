#!/usr/bin/env bash
# amd-mech-20261130: runs of the stand-alone test program attn-kloop on andoria-b1a3, one after the other, under the
# rules of the machine. Steps 3 and 4 of muse-glimmer/status/PR5666-root-cause.md use it.
# Words: attn-kloop = the stand-alone copy of the dot-product loop of tron's attention kernel
# (exec/amd-mech-20261130/kloop/attn-kloop.cpp). It needs no FPGA card and no tron program. It can take 1 GiB huge
# pages as anonymous memory (option --k-page 1g): they belong to the process and return to the machine when it ends.
# It never touches a file in /dev/hugepages. perf stat = the Linux tool that counts CPU events of a process.
# Nightly engines, lease, stop time, stop flag, watchdog: see guard-b1a3.sh and watchdog-b1a3.sh.
# The spec file (argument 2) has one run per line:
#   <run name>|<time limit in seconds>|<events for perf stat, or ->|<options of attn-kloop>
# A run with events is one process under "perf stat -x," (user mode). Its counts go to <run name>.perfstat.
# The queue copies the binary to the local disk first and checks its sha256 (file kloop.sha256 of this folder).
# So the program file of every run lies under $BINROOT, where the cleanup finds it.
# The rules are those of queue-extra.sh of this folder: GUARD_STOP_EPOCH must be set, the lock is
# $BINROOT/queue.lock, a watchdog ends the queue at the stop time or when the lease turns busy or a nightly engine
# comes up, and every run starts only when its time limit plus the margin ends before the stop time.
# Output: exec/results/amd-mech-20261130/andoria-b1a3/kloop/<run name>.txt, and queue-<name>.done.
#   GUARD_STOP_EPOCH=<epoch> setsid nohup bash <local copy>/queue-kloop.sh <local copy> <spec file> <name> >/dev/null 2>&1 </dev/null &
set -u
S=${1:?the local copy of the script folder}; SPEC=${2:?spec file}; NAME=${3:?name of the queue}
. "$S/settings-$(hostname).sh"
GUARD_NAME=amd-mech-20261130
R=/home/jhan/workspace/intel-AMX/exec/results/$GUARD_NAME/$HOST
L=$BINROOT/$GUARD_NAME
# KLOOP_SRC_BIN is a hook of the dry tests only: a stand-in for the binary.
SRC_BIN=${KLOOP_SRC_BIN:-/home/jhan/workspace/ai-runs/amd-mech-20261130-build/kloop/attn-kloop}
mkdir -p "$R/kloop" "$L/kloop"
export GUARD_STOP_EPOCH=${GUARD_STOP_EPOCH:-} GUARD_FLAG=$L/stop.flag
. "$S/guard-b1a3.sh"
ts() { date -u +%FT%TZ; }
end() { echo "$1" >"$R/queue-$NAME.done"; echo "queue-kloop $NAME: $1 ($(ts))" >>"$R/queue-kloop.log"; rm -f "$L/queue.pid"; exit "${2:-0}"; }
[ -r "$SPEC" ] || end "no spec file $SPEC" 1
SPECTEXT=$(grep -v '^#' "$SPEC" | grep .)
[ "$(ps -o sid= -p $$ | tr -d ' ')" = "$$" ] || end "refused: start the queue with setsid" 2
exec {QUEUE_FD}>"$BINROOT/queue.lock"
until flock -w 30 "$QUEUE_FD"; do
  why=$(guard_stop_time_valid) || end "refused while waiting for the queue lock: $why" 6
done
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do guard_sleep 5 || end "refused: a chain of ours still runs at the stop time" 6; done
rm -f "$GUARD_FLAG"
why=$(guard_run_allowed 0) || end "refused: $why" 6
echo $$ >"$L/queue.pid"
echo "$$ $(date +%s) $NAME" >"$L/queue.sid"
( exec {QUEUE_FD}>&-; setsid taskset -c "$L2_CLIENT_CPUS" bash "$S/watchdog-b1a3.sh" "$S" $$ "$NAME" </dev/null >/dev/null 2>&1 & )
BIN=$L/kloop/attn-kloop
want=$(cut -c1-64 "$S/kloop.sha256" 2>/dev/null)
cmp -s "$SRC_BIN" "$BIN" || cp "$SRC_BIN" "$BIN" || end "the copy of $SRC_BIN failed" 1
chmod +x "$BIN"
got=$(sha256sum "$BIN" | cut -c1-64)
[ -n "$want" ] && [ "$got" = "$want" ] || end "the binary has sha256 $got, expected $want" 1
{ echo "queue-kloop $NAME started $(ts) pid $$ stop time $(date -u -d "@$GUARD_STOP_EPOCH" +%FT%TZ) binary sha256 ${got:0:16}"; echo "$SPECTEXT"; } >>"$R/queue-kloop.log"
cp "$SPEC" "$R/queue-kloop-$NAME.spec" 2>/dev/null
fails=0; stopped=""
while IFS='|' read -r run limit events options; do
  out=$R/kloop/$run.txt
  [ -e "$R/kloop/$run.ok" ] && { echo "$(ts) $run is already done" >>"$R/queue-kloop.log"; continue; }
  if ! why=$(guard_run_allowed "$limit"); then stopped=$why; break; fi
  # One line of the machine state before the run: load, free huge pages, logged-in accounts.
  { echo "# run $run on $HOST, $(ts), binary sha256 ${got:0:16}, time limit $limit s"
    echo "# options: $options"
    echo "# before: load average $(cut -d' ' -f1-3 /proc/loadavg), free 1 GiB huge pages $(awk '/HugePages_Free/{print $2}' /proc/meminfo), logged in [$(who | awk '{print $1}' | sort -u | tr '\n' ' ')], nightly engines $(systemctl is-active rinzler@0 rinzler@1 2>/dev/null | tr '\n' ' ')"
  } >"$out"
  # shellcheck disable=SC2086
  if [ "$events" = "-" ]; then
    ( exec {QUEUE_FD}>&-; exec timeout "$limit" "$BIN" $options ) >>"$out" 2>&1 </dev/null; rc=$?
  else
    ( exec {QUEUE_FD}>&-; exec timeout "$limit" perf stat -x, -e "$events" -o "$R/kloop/$run.perfstat" -- "$BIN" $options ) >>"$out" 2>&1 </dev/null; rc=$?
  fi
  echo "# exit code $rc at $(ts), load average $(cut -d' ' -f1-3 /proc/loadavg)" >>"$out"
  echo "$(ts) $run rc=$rc points=$(grep -c '^P ' "$out")" >>"$R/queue-kloop.log"
  if [ $rc -eq 0 ]; then : >"$R/kloop/$run.ok"; else fails=$((fails + 1)); fi
  [ -e "$GUARD_FLAG" ] && { stopped=$(head -c 300 "$GUARD_FLAG"); break; }
done <<<"$SPECTEXT"
if [ -n "$stopped" ]; then end "stopped before the end of the list: $stopped (runs that failed before: $fails)" 6; fi
if [ $fails -eq 0 ]; then end "done" 0; else end "failed runs: $fails" 1; fi
