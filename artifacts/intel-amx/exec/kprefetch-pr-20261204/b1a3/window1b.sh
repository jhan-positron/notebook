#!/usr/bin/env bash
# amd-mech-20261130: second driver of run window 1 on andoria-b1a3. It continues after window1.sh ended with the
# V1 verdict "open". Written 2026-12-01 12:30 UTC, after the first 4 pairs of V1 gave +5.80 us with the interval
# +2.56 to +9.05 us (the lower end lies 0.04 us below the limit T = 2.6 us).
# Words: queue = one detached script of ours that runs tests one after the other (queue-pairs.sh, queue-extra.sh).
# Pilot comparison = side A against side B by the time of one attention layer (pilot-compare.py). Its rule, fixed in
# the fix work (section 4.4 of muse-glimmer/status/fix-amd-regression.md): 4 fresh pairs of runs give "differs",
# "same" or "open". An open comparison gets 4 more pairs once, and the verdict of the 8 pairs is final. Gate = a
# result that must hold before the next queue starts. T = the limit of the cell (2.6 us in cell G).
# This script starts no test itself. It starts the queues, waits for each one, and reads the verdicts. Order:
#   V1b  4 more pairs of V1 (specs/v1b-G.spec), then the verdict of all 8 pairs
#   C1   the counter runs of step 2 (specs/c1-b1a3.spec). Gate: V1 with 8 pairs says "differs, side A is slower",
#        and the reference runs of both V1 queues are not noisy.
#   P1   the probe build with and without the prefetch request (specs/p1-G.spec). The same gate.
#   P1b  4 more pairs for every comparison of P1 that is open (one queue, spec written by this script).
# The script ends at once when a queue was stopped or refused by a rule of the machine, when the cleanup after a
# queue is not clean, or when the stop time is reached. Start it by hand:
#   GUARD_STOP_EPOCH=<epoch> setsid nohup bash <local copy>/window1b.sh <local copy> >/dev/null 2>&1 </dev/null &
# Outputs in exec/results/amd-mech-20261130/andoria-b1a3/: window1b.log, window1b.done, v1-G-8pairs.txt,
# p1-G-<first pass>.txt (4 pairs), p1-G-<first pass>-8pairs.txt, and the json files in l2/logs/.
# Hooks of the dry tests only: WINDOW_QUEUE_DIR (stand-in queue scripts), WINDOW_VERDICTS (made-up verdicts, one
# word per comparison in the order V1 with 8 pairs, 9301, 9401, 9501: d = differs and A slower, s = same, o = open).
set -u
S=${1:?the local copy of the script folder}
. "$S/settings-$(hostname).sh"
GUARD_NAME=amd-mech-20261130
R=/home/jhan/workspace/intel-AMX/exec/results/$GUARD_NAME/$HOST
L=$BINROOT/$GUARD_NAME
export GUARD_STOP_EPOCH=${GUARD_STOP_EPOCH:-} GUARD_FLAG=$L/stop.flag
. "$S/guard-b1a3.sh"
Q=${WINDOW_QUEUE_DIR:-$S}
mkdir -p "$R/l2/logs" "$L"
log() { echo "$(guard_ts) $*" >>"$R/window1b.log"; }
finish() { log "window1b ends: $1"; echo "$1" >"$R/window1b.done"; exit "${2:-0}"; }
rm -f "$R/window1b.done"
why=$(guard_stop_time_valid) || finish "refused: $why" 6
log "window1b starts, pid $$, stop time $(date -u -d "@$GUARD_STOP_EPOCH" +%FT%TZ), scripts $S"

# run_queue <name> <queue script> <arguments after the script folder ...>: start one queue in a session of its own,
# wait for its marker and for the end of its watchdog. Return 0 only when the queue ended with "done" and the
# cleanup is clean. (The same function as in window1.sh.)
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
  case $mark in refused*|"no spec"*) return 1 ;; esac
  local i
  for i in $(seq 1 18); do grep -q "watchdog ends" "$R/watchdog-$name.log" 2>/dev/null && break; sleep 5; done
  if ! grep -q "SWEEP-CLEAN" "$R/watchdog-$name.log" 2>/dev/null; then
    log "the cleanup after queue $name is not clean: $(tail -2 "$R/watchdog-$name.log" 2>&1 | tr '\n' ' ' | cut -c1-300)"
    return 2
  fi
  [ "$mark" = done ]
}

# compare <arm> <first pass> <pairs: 4 or 8> <reference passes> <output name> <label>: one pilot comparison of cell
# G. The pairs are <first pass + 2i> against <first pass + 2i + 1>. It sets VERDICT and NOISY. VSLOT counts the
# comparisons: it is the place of the made-up verdict in WINDOW_VERDICTS (dry tests).
VSLOT=0
compare() {
  local arm=$1 first=$2 pairs=$3 refs=$4 out=$5 label=$6 a="" b="" i
  VSLOT=$((VSLOT + 1))
  if [ -n "${WINDOW_VERDICTS:-}" ]; then
    case $(cut -d' ' -f"$VSLOT" <<<"$WINDOW_VERDICTS") in
      d) VERDICT="differs, side A is slower" ;; s) VERDICT="same" ;; *) VERDICT="open" ;;
    esac
    NOISY=False
  else
    for i in $(seq 0 $((pairs - 1))); do a="$a $arm:$((first + 2 * i))"; b="$b $arm:$((first + 2 * i + 1))"; done
    python3 -B "$S/pilot-compare.py" --l2 "$R/l2" --cell G --T 2.6 --name "$label" --a "$a" --b "$b" --refs "$refs" \
      --json "$R/l2/logs/$out.json" >"$R/$out.txt" 2>&1
    VERDICT=$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["verdict"])' "$R/l2/logs/$out.json" 2>/dev/null || echo "no verdict")
    NOISY=$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["noisy"])' "$R/l2/logs/$out.json" 2>/dev/null || echo "unknown")
  fi
  log "$label ($pairs pairs): $VERDICT (noisy queue: $NOISY)"
}

# ---- V1b: 4 more pairs of V1, and the verdict of the 8 pairs ----
run_queue v1b queue-pairs.sh G "$S/specs/v1b-G.spec" "9234 9235 9236" || finish "stopped after V1b: the queue did not end with done ($(head -c 200 "$R/queue-v1b.done" 2>/dev/null))" 1
compare E 9201 8 "9234 9235 9236" v1-G-8pairs "V1: both arrays at 512 against both at 2304"
if [ "$VERDICT" != "differs, side A is slower" ] || [ "$NOISY" != False ]; then
  finish "V1 gate not passed with 8 pairs (verdict: $VERDICT, noisy: $NOISY): C1 and P1 do not run" 3
fi

# ---- C1 and P1 ----
run_queue c1 queue-extra.sh "$S/specs/c1-b1a3.spec" || finish "stopped after C1: the queue did not end with done ($(head -c 200 "$R/queue-c1.done" 2>/dev/null))" 1
run_queue p1 queue-pairs.sh G "$S/specs/p1-G.spec" "9331 9332 9333" || finish "stopped after P1: the queue did not end with done ($(head -c 200 "$R/queue-p1.done" 2>/dev/null))" 1

# ---- P1b: 4 more pairs for the open comparisons of P1 ----
SPEC1B=$R/queue-p1b-made.spec
: >"$SPEC1B"
open_list=""
while IFS='|' read -r first arma enva armb envb label; do
  compare "$arma" "$first" 4 "9331 9332 9333" "p1-G-$first" "P1 $first: $label"
  if [ "$VERDICT" = open ]; then
    echo "$((first + 8))|$arma|$enva|$armb|$envb|$label (pairs 5 to 8)" >>"$SPEC1B"
    open_list="$open_list $first"
  fi
done < <(grep -v '^#' "$S/specs/p1-G.spec" | grep .)
if [ -z "$open_list" ]; then
  finish "all queues done: V1b, C1, P1. No comparison of P1 is open" 0
fi
log "open comparisons of P1:$open_list. 4 more pairs each"
run_queue p1b queue-pairs.sh G "$SPEC1B" "9334 9335 9336" || finish "stopped after P1b: the queue did not end with done ($(head -c 200 "$R/queue-p1b.done" 2>/dev/null))" 1
while IFS='|' read -r first arma enva armb envb label; do
  case " $open_list " in *" $first "*) ;; *) continue ;; esac
  compare "$arma" "$first" 8 "9334 9335 9336" "p1-G-$first-8pairs" "P1 $first: $label"
done < <(grep -v '^#' "$S/specs/p1-G.spec" | grep .)
finish "all queues done: V1b, C1, P1, P1b (4 more pairs for:$open_list)" 0
