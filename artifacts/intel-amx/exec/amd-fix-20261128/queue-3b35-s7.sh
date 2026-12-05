#!/usr/bin/env bash
# amd-fix-20261128, step S7 of muse-glimmer/status/fix-amd-regression.md, second part: the counted passes on the
# Intel test machine (check A11: the Intel CPU keeps its speed with the change).
# It runs ON delphi-3b35, detached, on OUR half only (FPGA cards of SYSTEM_CONFIG="--instance 1,2", CPUs 96 to 143).
# Words: tron = the inference program under test. runtron = its command-line tool. AMX = the tile-matrix
# instructions of the Intel CPU. Build m = the base build of this work, build f = the fixed build, both staged by
# stage-runtron.sh. Pass = every cell runs once on every build.
# What runs (level L3, the two settings of the Intel test of 2026-11-27):
#   glm   Muse Glimmer 30B on 4 cards, 8 users, prompt 1024, 1536 generated tokens
#   l8b   llama-3.1-8b on 4 cards with CPU attention (USE_HW_ATTN=0), 32 users, prompt 4096, 1536 generated
#         tokens, 64 huge pages
# For every pass and cell the order of the builds is drawn at random (python random.Random with the seed
# "s7-<pass>-<cell>-<AMX>"), and the log records it. No attention timers and no sampler: the read-out is runtron's
# decode rate. AMX=on is the counted comparison of check A11. AMX=off (TRON_AMX_DISABLE=1) is the second pair,
# which the plan records.
# Every run goes through rt-one.sh: load snapshot first, refusal when our cards are open or our CPUs are busy. A
# refused run waits 120 s and tries again (15 times). A failed run is repeated once.
# rt-pairs.py reads the passes.
# Inputs (environment): BUILDS (default "m f"), AMX (on or off, default on), PASSES (default "1 2 3 4"),
#   CELLS (default "glm l8b"), EXTRAENV (optional: more environment for every run, for example the offsets of the
#   experimental build e, which the other builds do not read), ENV_<build tag> (optional: more environment for the
#   runs of one build tag, for example ENV_h=TRON_PROBE_AO_OFFSET=2496).
# Outputs in exec/results/amd-fix-20261128/delphi-3b35/: rt/s7-<cell>__<build>__amx<mode>__p<pass>.log, load/,
#   rt-results.txt, the log s7.log and the marker s7-amx<mode>-p<first pass>.done ("ok" or the failed runs).
# Usage: (setsid nohup env AMX=on PASSES="1 2 3 4" bash <local copy>/queue-3b35-s7.sh >/dev/null 2>&1 </dev/null &)
set -u
HERE=$(dirname "$(readlink -f "$0")")
BUILDS=${BUILDS:-"m f"}; AMX=${AMX:-on}; PASSES=${PASSES:-"1 2 3 4"}; CELLS=${CELLS:-"glm l8b"}; EXTRAENV=${EXTRAENV:-}
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/delphi-3b35
mkdir -p "$RES" || exit 1
exec >>"$RES/s7.log" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only (here: $(hostname))"; exit 1; }
exec {CHAIN_LOCK_FD}>/var/tmp/jhan/amd-fix-20261128.chain.lock
flock -n "$CHAIN_LOCK_FD" || { echo "$(ts) another chain of this work holds the lock; this copy exits"; exit 1; }
FIRST=$(tr ' ' '\n' <<<"$PASSES" | head -1)
MARKER=$RES/s7-amx$AMX-p$FIRST.done
rm -f "$MARKER"
CELLS_ALL=$'glm|ingested-meta-models--Muse-Glimmer-30B-tp4||8|1024|1536|
l8b|llama-3.1-8b-instruct-good-tp4|USE_HW_ATTN=0|32|4096|1536|--nr_hugepages 64'
OFF=""; [ "$AMX" = off ] && OFF="TRON_AMX_DISABLE=1"
echo "=== S7 passes started $(ts) pid $$ BUILDS=[$BUILDS] AMX=$AMX PASSES=[$PASSES] CELLS=[$CELLS] EXTRAENV=[$EXTRAENV] ==="
one_run() { # $1 run name, $2 build, $3 model, $4 users, $5 prompt, $6 generated tokens, $7 environment, $8 extra runtron arguments
  local try rc
  for try in $(seq 1 15); do
    ( exec {CHAIN_LOCK_FD}>&-; exec env "RUN=$1" "TAG=$2" "MODEL=$3" "USERS=$4" "PROMPT=$5" "LEN=$6" "ARMENV=$7" "EXTRA=$8" bash "$HERE/rt-one.sh" ) 2>&1 | tail -6
    rc=${PIPESTATUS[0]}
    [ "$rc" -ne 3 ] && return "$rc"
    echo "$(ts) run $1 refused (try $try); waiting 120 s"; sleep 120
  done
  return 3
}
fails=0
for pass in $PASSES; do
  for key in $CELLS; do
    line=$(grep -m1 "^$key|" <<<"$CELLS_ALL") || { echo "unknown cell $key"; fails=$((fails + 1)); continue; }
    IFS='|' read -r _ model cellenv users prompt len extra <<<"$line"
    order=$(python3 -c "import random,sys; a=sys.argv[2].split(); random.Random(sys.argv[1]).shuffle(a); print(' '.join(a))" "s7-$pass-$key-$AMX" "$BUILDS")
    echo "$(ts) pass $pass cell $key AMX $AMX build order: $order"
    for b in $order; do
      run=s7-${key}__${b}__amx${AMX}__p${pass}
      for attempt in 1 2; do
        echo "$(ts) start $run (attempt $attempt)"
        one_run "$run" "$b" "$model" "$users" "$prompt" "$len" "$OFF $cellenv $EXTRAENV $(eval echo "\${ENV_$b:-}")" "$extra" </dev/null
        rc=$?
        echo "$(ts) end $run rc=$rc"
        [ $rc -eq 0 ] && break
      done
      [ $rc -eq 0 ] || fails=$((fails + 1))
      sleep 5
    done
  done
  echo "$(ts) pass $pass done"
done
if [ $fails -eq 0 ]; then echo ok >"$MARKER"; else echo "failed runs: $fails" >"$MARKER"; fi
echo "=== S7 passes finished $(ts): $(cat "$MARKER") ==="
