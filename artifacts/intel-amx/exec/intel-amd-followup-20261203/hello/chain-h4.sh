#!/bin/bash
# chain-h4.sh [chain name] [machine] - kvhello chain 4: the levels 4 to 6 of kvhello.c (binary kvhello.h4).
# Design and rule: ../README.md, section "Chain 4". machine = a07 (default), 3b35 or test (see h4_tools.py).
# It runs detached from a local copy on the test machine (start-a07-h4.sh makes the copy and starts it). Steps:
#   1. Gap probe: job mode (level 6) on the main thread set at the idle gaps 0, 20, 50, 100 and 200 us, 2 settings,
#      10 repetitions, a few seconds per gap (limit 60 s). When a probe run fails with the wait of tron for this CPU
#      (MWAITX on the AMD CPU), the probe stops and runs again with PAUSE as the wait, and the job mode scans then
#      carry -W pause. When a run fails again, the job mode scans are left out.
#   2. Pick of the gap by the rule of h4_tools.py (later visit of a job inside tron's band, then the first visit
#      nearest to tron's).
#   3. List of scans for that gap (h4_tools.py list), then one run-ladder.sh per list line.
# Settings from the environment:
#   OUT         results folder (must exist)
#   BIN         the binary, default <folder of this script>/kvhello
#   BUDGET      seconds after the chain start in which a scan may still start, default 600 (10 minutes)
#   SCAN_LIMIT  seconds for one scan before the chain ends it, default 120. With both defaults the chain ends
#               within about 12 minutes, also when its last scan hangs (600 s + 120 s + 5 s).
#   FORCE_GAP   take this gap (0, 20us, 50us, 100us, 200us); the probe then runs for this gap alone
#   LISTFILE    run this list as it is (format of chain-list.sh); no probe, no pick
# Files in OUT:
#   chain-<name>.log               what the chain did, with times; the probe read-out and the picked gap
#   gapprobe-<name>-g<gap>.txt     output of the probe runs
#   list-<name>-used.txt           the list that ran
#   ladder-<TAG>-L<level>.txt, facts-<TAG>.txt   one pair per scan (written by run-ladder.sh)
# End marker: OUT/chain-<name>.done
set -u
L=$(dirname "$(readlink -f "$0")")
NAME=${1:-h4}; MACHINE=${2:-a07}
: "${OUT:?}"
BIN=${BIN:-$L/kvhello}
BUDGET=${BUDGET:-600}
SCAN_LIMIT=${SCAN_LIMIT:-120}
T0=$(date +%s)
export BIN OUT STOP_EPOCH=$((T0 + BUDGET))
LOG=$OUT/chain-$NAME.log
log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }

log "chain $NAME start on $(hostname), machine set $MACHINE, binary sha256 $(sha256sum "$BIN" | cut -c1-16), no scan starts after $(date -u -d "@$STOP_EPOCH" +%TZ)"

WAITOPT=""   # empty = the wait of tron for this CPU; "pause" after a failed probe
JOBS=1
GAP=${FORCE_GAP:-}
if [ -n "${LISTFILE:-}" ]; then
  LIST=$LISTFILE
  log "list given: $LIST (no probe, no pick)"
else
  PARGS=$(python3 "$L/h4_tools.py" probe-args --machine "$MACHINE")
  if [ -z "$PARGS" ]; then
    log "STOP: h4_tools.py gave no probe options (no python3 here, or the machine name $MACHINE is not known)"
    echo "chain end $(date -u +%FT%TZ): STOPPED before the probe, no scan ran, see $LOG" > "$OUT/chain-$NAME.done"
    exit 4
  fi
  PGAPS=${FORCE_GAP:-"0 20us 50us 100us 200us"}
  probe_all() {  # $1 = more kvhello options. Result: 1 when a run failed. The first failed run ends the probe.
    local g f rc bad=0
    PFILES=""
    for g in $PGAPS; do
      f=$OUT/gapprobe-$NAME-g$g.txt
      # shellcheck disable=SC2086
      timeout -k 5 60 "$BIN" $PARGS -g "$g" $1 > "$f" 2> "$f.err" < /dev/null
      rc=$?
      log "gap probe $g $1: exit $rc, J lines $(grep -c '^J ' "$f")"
      PFILES="$PFILES $f"
      if [ "$rc" -ne 0 ]; then bad=1; break; fi
    done
    return "$bad"
  }
  if ! probe_all ""; then
    log "a probe run failed with the wait of tron for this CPU: the probe runs again with -W pause"
    WAITOPT=pause
    if ! probe_all "-W pause"; then
      log "a probe run failed with -W pause as well: the job mode scans are left out"
      JOBS=0
    fi
  fi
  # shellcheck disable=SC2086
  python3 "$L/h4_tools.py" pick $PFILES >> "$LOG" 2>&1
  [ -z "$GAP" ] && GAP=$(awk '$1 == "PICK" {g = $2} END {print g}' "$LOG")
  GAP=${GAP:-50us}
  LIST=$OUT/list-$NAME-used.txt
  # shellcheck disable=SC2046
  python3 "$L/h4_tools.py" list --machine "$MACHINE" --gap "$GAP" \
    $([ -n "$WAITOPT" ] && echo "--wait $WAITOPT") $([ "$JOBS" -eq 0 ] && echo "--no-jobs") > "$LIST" 2>> "$LOG"
  log "gap $GAP${FORCE_GAP:+ (given by FORCE_GAP)}, wait option '${WAITOPT:-as tron}', job mode scans $JOBS: list $LIST with $(grep -c '^h4-' "$LIST") scans, probe took $(( $(date +%s) - T0 )) s"
fi

if [ "$(grep -c '^h4-' "$LIST" 2>/dev/null)" = 0 ] || [ ! -s "$LIST" ]; then
  log "STOP: the list $LIST holds no scan"
  echo "chain end $(date -u +%FT%TZ): STOPPED, the list holds no scan, see $LOG" > "$OUT/chain-$NAME.done"
  exit 4
fi
n=0; skipped=0; failed=0
while IFS='|' read -r TAG CPUS T MEM LEVELS EXTRA VARS; do
  case "$TAG" in ''|'#'*) continue;; esac
  t1=$(date +%s)
  if [ "$t1" -ge "$STOP_EPOCH" ]; then
    log "scan $TAG skipped: the stop time has passed"
    skipped=$((skipped + 1))
    continue
  fi
  # shellcheck disable=SC2086
  timeout -k 5 "$SCAN_LIMIT" env TAG="$TAG" CPUS="$CPUS" T="$T" MEM="$MEM" LEVELS="$LEVELS" EXTRA="$EXTRA" $VARS \
    bash "$L/run-ladder.sh" < /dev/null
  rc=$?
  lines=$(grep -c '^R ' "$OUT/ladder-$TAG-L$LEVELS.txt" 2>/dev/null)
  log "scan $TAG level $LEVELS: exit $rc, $(( $(date +%s) - t1 )) s, R lines ${lines:-0}, $(grep -m1 ' exit ' "$OUT/facts-$TAG.txt" 2>/dev/null | sed 's/.*\(exit [0-9]*\).*/program \1/')"
  [ "$rc" -ne 0 ] || [ "${lines:-0}" -eq 0 ] && failed=$((failed + 1))
  n=$((n + 1))
done < "$LIST"
left=$(find /dev/hugepages -maxdepth 1 -name 'jhan-kvhello*' 2>/dev/null | wc -l)
end="chain end $(date -u +%FT%TZ): $(( $(date +%s) - T0 )) s, gap ${GAP:-from the list}, scans run $n (with a problem: $failed), skipped at the stop time $skipped, kvhello huge page files left $left"
echo "$end" >> "$LOG"
echo "$end" > "$OUT/chain-$NAME.done"
