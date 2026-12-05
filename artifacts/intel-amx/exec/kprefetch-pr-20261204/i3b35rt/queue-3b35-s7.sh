#!/usr/bin/env bash
# kprefetch-pr-20261204: copy of exec/amd-fix-20261128/queue-3b35-s7.sh of 2026-12-04 for the Intel check of the
# K-row prefetch fix: build k (tron main cef015a563 plus the prefetch request for the K rows) against build u (the
# same commit without it). Changes: the default builds are "u k", the results go to
# exec/results/kprefetch-pr-20261204/delphi-3b35, the chain lock carries the name of this work, and the queue does
# not start while a queue or an engine of another session of our account runs. The text of the earlier copy follows.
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
#   IDENTITY (0, 1 or only; default 0): token identity runs before the passes, or without passes.
# Usage: (setsid nohup env AMX=on PASSES="1 2 3 4" bash <local copy>/queue-3b35-s7.sh >/dev/null 2>&1 </dev/null &)
set -u
HERE=$(dirname "$(readlink -f "$0")")
BUILDS=${BUILDS:-"u k"}; AMX=${AMX:-on}; PASSES=${PASSES:-"1 2 3 4"}; CELLS=${CELLS:-"glm l8b"}; EXTRAENV=${EXTRAENV:-}
RES=/home/jhan/workspace/intel-AMX/exec/results/kprefetch-pr-20261204/delphi-3b35
mkdir -p "$RES" || exit 1
exec >>"$RES/s7.log" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only (here: $(hostname))"; exit 1; }
exec {CHAIN_LOCK_FD}>/var/tmp/jhan/kprefetch-pr-20261204.chain.lock
flock -n "$CHAIN_LOCK_FD" || { echo "$(ts) another chain of this work holds the lock; this copy exits"; exit 1; }
# The half of the machine is shared with other sessions of our account. Their queues run rinzler through
# queue-extra.sh and l2-chain.sh. Bracket in the pattern: the process search must not match itself.
other=$(ps -u "$(id -u)" -o args= | grep -c -E "[q]ueue-extra.sh|[l]2-chain.sh|[b]in/rinzler|[g]en/runtron")
if [ "$other" != 0 ]; then echo "$(ts) NOT STARTED: $other process(es) of a queue, an engine or a runtron of our account run"; echo "not started: other processes of our account" >"$RES/s7-not-started.txt"; exit 9; fi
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
# Token identity (IDENTITY=1: before the passes; IDENTITY=only: without passes). One user, temperature 0,
# --pay-for-determinism, seed 1, prompt 1024, 256 generated tokens, as in exec/pr5022-optb-20261124/chain.sh.
# The first build runs twice: a repeat of one build must give the same tokens. Every other build runs once and is
# compared with the first run of the first build. Output: identity-amx<mode>.txt and tokens/.
IDENTITY=${IDENTITY:-0}
if [ "$IDENTITY" != 0 ]; then
  mkdir -p "$RES/tokens"; idf=$RES/identity-amx$AMX.txt; : >"$idf"
  first=${BUILDS%% *}
  for key in $CELLS; do
    line=$(grep -m1 "^$key|" <<<"$CELLS_ALL") || { echo "unknown cell $key"; fails=$((fails + 1)); continue; }
    IFS='|' read -r _ model cellenv users prompt len extra <<<"$line"
    others=$(for b in $BUILDS; do [ "$b" = "$first" ] || printf '%s1 ' "$b"; done)
    for r in ${first}1 ${first}2 $others; do
      run=id-${key}__${r}__amx${AMX}; tok=$RES/tokens/$run.tokens
      echo "$(ts) start $run"
      one_run "$run" "${r%[0-9]}" "$model" 1 1024 256 "$OFF $cellenv $EXTRAENV" "$extra --temperature 0 --pay-for-determinism -s 1 --output-token-file $tok" </dev/null
      rc=$?
      echo "$(ts) end $run rc=$rc"
      [ $rc -eq 0 ] || fails=$((fails + 1))
      sleep 5
    done
    python3 - "$RES/tokens" "$key" "$AMX" "$first" $others >>"$idf" <<'EOF'
import os, sys
folder, key, amx, first = sys.argv[1:5]
def tokens(r):
    p = os.path.join(folder, "id-%s__%s__amx%s.tokens" % (key, r, amx))
    return open(p).read().split() if os.path.exists(p) else None
def compare(name, a, b):
    if a is None or b is None:
        print("cell %s AMX %s: %s: NO RESULT (a token file is missing)" % (key, amx, name)); return
    if a == b:
        print("cell %s AMX %s: %s: identical, %d of %d tokens" % (key, amx, name, len(a), len(a))); return
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    print("cell %s AMX %s: %s: DIFFERENT, first difference at generated token %d (%d and %d tokens)" % (key, amx, name, n + 1, len(a), len(b)))
base = tokens(first + "1")
compare("repeat of build %s (must be identical)" % first, base, tokens(first + "2"))
for r in sys.argv[5:]:
    compare("build %s against build %s" % (r[:-1], first), tokens(r), base)
EOF
  done
  echo "$(ts) identity runs done:"; cat "$idf"
fi
[ "$IDENTITY" = only ] && PASSES=""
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
