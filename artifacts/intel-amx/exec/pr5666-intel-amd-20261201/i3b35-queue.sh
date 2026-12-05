#!/usr/bin/env bash
# pr5666-intel-amd-20261201: one queue of runtron runs on the Intel test machine delphi-3b35, from a spec file.
# It runs ON delphi-3b35, detached, on OUR half only (FPGA cards of SYSTEM_CONFIG="--instance 1,2", CPUs 96 to 143
# and 223 to 230). Words: tron = the inference program under test. runtron = its command-line tool.
# Spec file: one run per line, fields separated by "|":
#     run name | build tag | users | generated tokens | environment of the run | wrap program (may be empty)
# Lines that start with "#" and empty lines are skipped. The model is Muse Glimmer 30B on 4 cards, prompt 1024.
# Every run goes through i3b35-one.sh: load snapshot first, refusal when our cards are open or our CPUs are busy.
# A refused run waits 120 s and tries again (15 times). A failed run is repeated once. The queue stops before the
# next run when the file <results>/STOP exists.
# Outputs in exec/results/pr5666-intel-amd-20261201/delphi-3b35/: rt/<run>.log, load/<run>.txt, rt-results.txt,
#   queue-<name>.log, a copy of the spec queue-<name>.spec, and the marker queue-<name>.done ("ok" or the count of
#   failed runs).
# Usage: (setsid nohup bash <local copy>/i3b35-queue.sh <spec file> <queue name> >/dev/null 2>&1 </dev/null &)
set -u
HERE=$(dirname "$(readlink -f "$0")")
SPEC=${1:?usage: i3b35-queue.sh <spec file> <queue name>}
Q=${2:?usage: i3b35-queue.sh <spec file> <queue name>}
MODEL=ingested-meta-models--Muse-Glimmer-30B-tp4
RES=/home/jhan/workspace/intel-AMX/exec/results/pr5666-intel-amd-20261201/delphi-3b35
mkdir -p "$RES" || exit 1
exec >>"$RES/queue-$Q.log" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only (here: $(hostname))"; exit 1; }
[ -r "$SPEC" ] || { echo "spec file $SPEC is missing"; exit 1; }
exec {CHAIN_LOCK_FD}>/var/tmp/jhan/pr5666-intel-amd-20261201.chain.lock
flock -n "$CHAIN_LOCK_FD" || { echo "$(ts) another queue of this work holds the lock; this copy exits"; exit 1; }
MARKER=$RES/queue-$Q.done
rm -f "$MARKER"
cp "$SPEC" "$RES/queue-$Q.spec"
echo "=== queue $Q started $(ts) pid $$ spec $SPEC sha256 $(sha256sum "$SPEC" | cut -c1-16) scripts $HERE ==="
one_run() { # $1 run name, $2 build tag, $3 users, $4 generated tokens, $5 environment, $6 wrap
  local try rc
  for try in $(seq 1 15); do
    ( exec {CHAIN_LOCK_FD}>&-; exec env "RUN=$1" "TAG=$2" "MODEL=$MODEL" "USERS=$3" "LEN=$4" "ARMENV=$5" "WRAP=$6" bash "$HERE/i3b35-one.sh" ) 2>&1 | tail -8
    rc=${PIPESTATUS[0]}
    [ "$rc" -ne 3 ] && return "$rc"
    echo "$(ts) run $1 refused (try $try); waiting 120 s"; sleep 120
  done
  return 3
}
fails=0; n=0
while IFS='|' read -r run tag users len armenv wrap <&3; do
  case "$run" in ''|'#'*) continue ;; esac
  if [ -e "$RES/STOP" ]; then echo "$(ts) the file $RES/STOP exists: the queue stops before run $run"; fails=$((fails + 1)); break; fi
  n=$((n + 1))
  for attempt in 1 2; do
    echo "$(ts) start $run (attempt $attempt): tag=$tag users=$users len=$len env=[$armenv] wrap=[$wrap]"
    one_run "$run" "$tag" "$users" "$len" "$armenv" "$wrap" </dev/null
    rc=$?
    echo "$(ts) end $run rc=$rc"
    [ $rc -eq 0 ] && break
  done
  [ $rc -eq 0 ] || fails=$((fails + 1))
  sleep 5
done 3<"$SPEC"
if [ $fails -eq 0 ]; then echo ok >"$MARKER"; else echo "failed runs: $fails" >"$MARKER"; fi
echo "=== queue $Q finished $(ts): $n runs, $(cat "$MARKER") ==="
