#!/usr/bin/env bash
# amd-mech-20261130: the queues of run window 1 on andoria-b1a3, one after the other, with their gates. Design:
# README.md of exec/amd-mech-20261130, sections "Run window 1" and "Run window 1, additions".
# Words: queue = one detached script of ours that runs tests one after the other (queue-pairs.sh, queue-kloop.sh,
# queue-extra.sh). Each queue is a session of its own with its own watchdog, and it asks the rules of the machine
# before every run (lease, nightly engines, stop time: guard-b1a3.sh). Pilot comparison = side A against side B by
# the time of one attention layer, 4 fresh pairs of runs (pilot-compare.py). Gate = a result that must hold before
# the next queue starts.
# This script starts no test itself. It starts the queues, waits for each one, and reads the gates. It needs no
# login between the queues, so no login of ours disturbs a measurement. Start it by hand after the smoke runs (V0)
# have passed:
#   GUARD_STOP_EPOCH=<epoch> setsid nohup bash <local copy>/window1.sh <local copy> >/dev/null 2>&1 </dev/null &
# Order:
#   V1  pilot comparison of the probe build, both arrays at offset 512 against 2304 (specs/v1-G.spec)
#   K1  the stand-alone test program with the nightly engines down (specs/k1.spec). It has no gate.
#   C1  the counter runs of step 2 (specs/c1-b1a3.spec). Gate: V1 says "differs, side A is slower", not noisy.
#   P1  the probe build with and without the prefetch request (specs/p1-G.spec). The same gate.
# The script ends at once when a queue was stopped or refused by a rule of the machine, when the cleanup after a
# queue is not clean, or when the stop time is reached.
# Outputs in exec/results/amd-mech-20261130/andoria-b1a3/: window1.log, window1.done, v1-G.txt and l2/logs/v1-G.json.
# Hooks of the dry tests only: WINDOW_QUEUE_DIR (stand-in queue scripts), WINDOW_VERDICT (a made-up verdict of V1).
set -u
S=${1:?the local copy of the script folder}
. "$S/settings-$(hostname).sh"
GUARD_NAME=amd-mech-20261130
R=/home/jhan/workspace/intel-AMX/exec/results/$GUARD_NAME/$HOST
L=$BINROOT/$GUARD_NAME
export GUARD_STOP_EPOCH=${GUARD_STOP_EPOCH:-} GUARD_FLAG=$L/stop.flag
. "$S/guard-b1a3.sh"
Q=${WINDOW_QUEUE_DIR:-$S}
mkdir -p "$R" "$L"
log() { echo "$(guard_ts) $*" >>"$R/window1.log"; }
finish() { log "window1 ends: $1"; echo "$1" >"$R/window1.done"; exit "${2:-0}"; }
rm -f "$R/window1.done"
why=$(guard_stop_time_valid) || finish "refused: $why" 6
log "window1 starts, pid $$, stop time $(date -u -d "@$GUARD_STOP_EPOCH" +%FT%TZ), scripts $S"

# run_queue <name> <queue script> <arguments after the script folder ...>: start one queue in a session of its own,
# wait for its marker and for the end of its watchdog. Return 0 only when the queue ended with "done" and the
# cleanup is clean.
run_queue() {
  local name=$1 script=$2; shift 2
  rm -f "$R/queue-$name.done" "$R/watchdog-$name.log"
  log "queue $name starts"
  ( setsid nohup bash "$Q/$script" "$S" "$@" "$name" >/dev/null 2>&1 </dev/null & )
  while [ ! -e "$R/queue-$name.done" ]; do
    [ "$(guard_now)" -ge "$GUARD_STOP_EPOCH" ] && finish "the stop time is reached while queue $name runs" 6
    sleep 10
  done
  local mark; mark=$(head -c 300 "$R/queue-$name.done")
  log "queue $name ended: $mark"
  # The watchdog cleans up after the queue. A queue that was refused before its start has no watchdog.
  case $mark in refused*|"no spec"*) return 1 ;; esac
  local i
  for i in $(seq 1 18); do grep -q "watchdog ends" "$R/watchdog-$name.log" 2>/dev/null && break; sleep 5; done
  if ! grep -q "SWEEP-CLEAN" "$R/watchdog-$name.log" 2>/dev/null; then
    log "the cleanup after queue $name is not clean: $(tail -2 "$R/watchdog-$name.log" 2>&1 | tr '\n' ' ' | cut -c1-300)"
    return 2
  fi
  [ "$mark" = done ]
}

run_queue v1 queue-pairs.sh G "$S/specs/v1-G.spec" "9231 9232 9233" || finish "stopped after V1: the queue did not end with done" 1
if [ -n "${WINDOW_VERDICT:-}" ]; then
  verdict=$WINDOW_VERDICT; noisy=False
else
  python3 -B "$S/pilot-compare.py" --l2 "$R/l2" --cell G --T 2.6 --name "V1: both arrays at 512 against both at 2304" \
    --a "E:9201 E:9203 E:9205 E:9207" --b "E:9202 E:9204 E:9206 E:9208" --refs "9231 9232 9233" --json "$R/l2/logs/v1-G.json" >"$R/v1-G.txt" 2>&1
  verdict=$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["verdict"])' "$R/l2/logs/v1-G.json" 2>/dev/null || echo "no verdict")
  noisy=$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["noisy"])' "$R/l2/logs/v1-G.json" 2>/dev/null || echo "unknown")
fi
log "V1 verdict: $verdict (noisy queue: $noisy)"

run_queue k1 queue-kloop.sh "$S/specs/k1.spec"; krc=$?
[ $krc -eq 2 ] && finish "stopped after K1: the cleanup is not clean" 1
case $(head -c 8 "$R/queue-k1.done" 2>/dev/null) in stopped*|refused*) finish "stopped after K1: $(head -c 200 "$R/queue-k1.done")" 6 ;; esac

if [ "$verdict" != "differs, side A is slower" ] || [ "$noisy" != False ]; then
  finish "V1 gate not passed (verdict: $verdict, noisy: $noisy): C1 and P1 do not run" 3
fi
run_queue c1 queue-extra.sh "$S/specs/c1-b1a3.spec" || finish "stopped after C1: the queue did not end with done ($(head -c 200 "$R/queue-c1.done" 2>/dev/null))" 1
run_queue p1 queue-pairs.sh G "$S/specs/p1-G.spec" "9331 9332 9333" || finish "stopped after P1: the queue did not end with done ($(head -c 200 "$R/queue-p1.done" 2>/dev/null))" 1
finish "all queues done: V1, K1, C1, P1" 0
