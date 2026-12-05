#!/usr/bin/env bash
# amd-fix-20261128: the "same tokens" check on the Intel test machine delphi-3b35 (S0 item 6, S2 check 3 and
# check A10 of muse-glimmer/status/fix-amd-regression.md). It runs ON delphi-3b35, detached, on OUR half only
# (FPGA cards of SYSTEM_CONFIG="--instance 1,2", CPUs 96 to 143).
# Words: tron = the inference program under test. runtron = its command-line tool. AMX = the tile-matrix
# instructions of the Intel CPU. AMX off = the run sets TRON_AMX_DISABLE=1, and tron then takes the path that the
# AMD CPU takes. Build Y = our earlier build of commit d78690dbf6 (tree /var/tmp/jhan/b35-amxoff-y). Builds m, e,
# f = the builds of this work from sw-dev-01, staged by stage-runtron.sh.
# What runs: for every cell, every AMX mode and every build of BUILDS one runtron run with 1 user, temperature 0,
# --pay-for-determinism, seed 1 and 256 generated tokens. The generated tokens go to a file.
# Cells (the two settings of the Intel test of 2026-11-27):
#   glm   Muse Glimmer 30B on 4 cards, prompt 1024
#   l8b   llama-3.1-8b on 4 cards with CPU attention (USE_HW_ATTN=0), prompt 4096, 64 huge pages
# Then the script writes identity.txt: per cell and AMX mode the sha256 of the token file of every build that has
# one (also builds of earlier calls), and whether all are identical.
# Every run goes through rt-one.sh: load snapshot first, refusal when our cards are open or our CPUs are busy. A
# refused run waits 120 s and tries again (15 times).
# Inputs (environment): BUILDS, e.g. "y m" (default "m"). Build y is read from its old tree.
# Outputs in exec/results/amd-fix-20261128/delphi-3b35/: tokens/, identity.txt, rt/, load/, rt-results.txt, the log
#   identity.log and the marker identity-<builds>.done.
# Usage: (setsid nohup env BUILDS="y m" bash <local copy>/queue-3b35-identity.sh >/dev/null 2>&1 </dev/null &)
set -u
HERE=$(dirname "$(readlink -f "$0")")
BUILDS=${BUILDS:-m}
RES=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/delphi-3b35
mkdir -p "$RES/tokens" || exit 1
exec >>"$RES/identity.log" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only (here: $(hostname))"; exit 1; }
exec {CHAIN_LOCK_FD}>/var/tmp/jhan/amd-fix-20261128.chain.lock
flock -n "$CHAIN_LOCK_FD" || { echo "$(ts) another chain of this work holds the lock; this copy exits"; exit 1; }
MARKER=$RES/identity-${BUILDS// /-}.done
rm -f "$MARKER"
CELLS_ALL=$'glm|ingested-meta-models--Muse-Glimmer-30B-tp4||1024|
l8b|llama-3.1-8b-instruct-good-tp4|USE_HW_ATTN=0|4096|--nr_hugepages 64'
echo "=== identity queue started $(ts) pid $$ BUILDS=[$BUILDS] ==="
one_run() { # $1 run name, $2 build tag, $3 model, $4 prompt, $5 environment, $6 extra runtron arguments
  local try rc wt=""
  [ "$2" = y ] && wt=/var/tmp/jhan/b35-amxoff-y
  for try in $(seq 1 15); do
    ( exec {CHAIN_LOCK_FD}>&-; exec env "RUN=$1" "TAG=$2" ${wt:+"WT=$wt"} "MODEL=$3" USERS=1 "PROMPT=$4" LEN=256 "ARMENV=$5" "EXTRA=$6" bash "$HERE/rt-one.sh" ) 2>&1 | tail -8
    rc=${PIPESTATUS[0]}
    [ "$rc" -ne 3 ] && return "$rc"
    echo "$(ts) run $1 refused (try $try); waiting 120 s"; sleep 120
  done
  return 3
}
fails=0
while IFS='|' read -r key model cellenv prompt extra; do
  for amx in on off; do
    off=""; [ $amx = off ] && off="TRON_AMX_DISABLE=1"
    for b in $BUILDS; do
      run=id-${key}__${b}__amx${amx}
      tok=$RES/tokens/$run.tokens
      echo "$(ts) start $run"
      one_run "$run" "$b" "$model" "$prompt" "TRON_ATTN_STATS=1 $off $cellenv" "--temperature 0 --pay-for-determinism -s 1 --output-token-file $tok $extra" </dev/null
      rc=$?
      echo "$(ts) end $run rc=$rc"
      if [ $rc -ne 0 ] || [ ! -s "$tok" ]; then fails=$((fails + 1)); fi
      sleep 5
    done
  done
done <<<"$CELLS_ALL"
{
  echo "### same-tokens check on delphi-3b35, written $(ts)"
  while IFS='|' read -r key model cellenv prompt extra; do
    for amx in on off; do
      echo "cell $key ($model, prompt $prompt), AMX $amx:"
      first=""; same=yes; n=0
      for f in "$RES"/tokens/id-${key}__*__amx${amx}.tokens; do
        [ -s "$f" ] || continue
        h=$(sha256sum "$f" | cut -d' ' -f1); b=${f##*/id-${key}__}; b=${b%%__*}
        echo "  build $b: $h ($(wc -w <"$f") tokens)"
        [ -z "$first" ] && first=$h; [ "$h" = "$first" ] || same=no; n=$((n + 1))
      done
      echo "  $n builds: $([ $same = yes ] && echo "all identical" || echo DIFFERENT)"
    done
  done <<<"$CELLS_ALL"
} >"$RES/identity.txt"
cat "$RES/identity.txt"
if [ $fails -eq 0 ]; then echo ok >"$MARKER"; else echo "failed runs: $fails" >"$MARKER"; fi
echo "=== identity queue finished $(ts): $(cat "$MARKER") ==="
