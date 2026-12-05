#!/usr/bin/env bash
# pr5022-amxoff-ab-20261126 chain. Runs ON delphi-3b35, detached, on OUR half only (CPUs 96-143, FPGA cards 90/93/b9/bc).
#
# Question: does tron PR 5022 slow the attention code that runs when the AMX kernels are NOT used?
# Why: in the nightly tests of 2026-11-26 and 2026-11-27 the AMD machine andoria-b1a3 (no AMX) was 1.6 % to 1.8 %
# slower on Muse Glimmer and 1.0 % to 1.2 % slower on llama-3.1-8b at 32 users. Both nights used the first tron build
# with PR 5022. We cannot test on that machine. TRON_AMX_DISABLE=1 makes tron's CPU check return false on an Intel
# CPU, so the binary takes the same branch as on the AMD machine.
# Words: tron = the inference program; runtron = its command-line tool; AMX = Intel tile-matrix instructions;
# kv_mul = query heads per KV head (16 for Muse Glimmer, 4 for llama-3.1-8b); tp4 = one engine on four FPGA cards.
#
# Builds: a = commit 1a7e0b637e (parent of the merge commit, without the PR), b = commit 67a380d9c0 (the merge commit).
# Arms:   a = build a with TRON_AMX_DISABLE=1
#         b = build b with TRON_AMX_DISABLE=1          (a against b answers the question)
#         c = build b with AMX on, Muse Glimmer only   (control: the test must show the gain that the nightly
#                                                       shows on the Intel machine, about +7 %)
# Steps (STEPS, default "B I P"):
#   B  build both trees in parallel (build-3b35.sh).
#   I  identity and path check: per cell, 1 user, temperature 0, --pay-for-determinism, seed 1, 256 generated
#      tokens, TRON_ATTN_STATS=1. Runs a1, a2 (the same binary twice) and b1, all with TRON_AMX_DISABLE=1.
#      The attention counters must show no K token scored by AMX.
#   P  throughput with the settings of the nightly test, REPS repetitions per arm. The arm order rotates per
#      repetition, so a slow drift of the machine does not favour one arm. No TRON_ATTN_STATS here.
# Cells (key|model|environment of every arm|users|prompt length|generated tokens|extra runtron arguments):
#   glm-tp4      Muse Glimmer 30B: 39 sliding-window layers on the CPU. Nightly settings: 8 users, prompt 1024, 1536
#                generated tokens.
#   l8b-tp4-cpu  llama-3.1-8b-instruct-good with USE_HW_ATTN=0 (all attention on the CPU). Nightly settings of the
#                flagged series: 32 users, prompt 4096, 1536 generated tokens. The nightly uses the tp2 executor.
#                NOT VALID: with runtron's default of 16 huge pages, 20 to 24 of the 32 requests failed
#                ("heap_v2: out of memory", "failed (capacity/OOM)"). Its runs of 2026-11-27 06:07 to 06:31 UTC
#                stay in the results folder and are not compared.
#   l8b-tp4-cpu-hp64  the same cell with --nr_hugepages 64 (64 GiB of host memory), so that all 32 requests fit.
# Every run goes through run-one.sh: load snapshot first, refusal when our cards are open or our CPUs are busy.
# A cell with 2 failed runs in a row is dropped, and the other cell goes on.
# Outputs: exec/results/pr5022-amxoff-ab-20261126/{build-*.txt,identity.txt,tokens/,rt-results.txt,rt/,load/},
#          log exec/logs/pr5022-amxoff-ab-20261126-chain.log, marker exec/results/pr5022-amxoff-ab-20261126/chain.done.
# Never edit this file while a copy of it runs (NFS: bash reads the script incrementally).
set -u
EXEC=/home/jhan/workspace/intel-AMX/exec
NAME=pr5022-amxoff-ab-20261126
C=$EXEC/$NAME
RES=$EXEC/results/$NAME
LOG=$EXEC/logs/$NAME-chain.log
MARKER=$RES/chain.done
STEPS=${STEPS:-"B I P"}
REPS=${REPS:-4}
OFF="TRON_AMX_DISABLE=1"
CELLS_ALL=$'glm-tp4|ingested-meta-models--Muse-Glimmer-30B-tp4||8|1024|1536|
l8b-tp4-cpu|llama-3.1-8b-instruct-good-tp4|USE_HW_ATTN=0|32|4096|1536|
l8b-tp4-cpu-hp64|llama-3.1-8b-instruct-good-tp4|USE_HW_ATTN=0|32|4096|1536|--nr_hugepages 64'
CELLS=${CELLS:-"glm-tp4 l8b-tp4-cpu"}
mkdir -p "$RES/tokens" "$EXEC/logs"
exec >>"$LOG" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only"; exit 1; }
exec {CHAIN_LOCK_FD}>"/var/tmp/jhan/$NAME.chain.lock"
flock -n "$CHAIN_LOCK_FD" || { echo "$(ts) another chain.sh holds the lock; this copy exits"; exit 1; }
rm -f "$MARKER"
finish() { echo "$1" >"$MARKER"; echo "=== chain finished $(ts): $1 ==="; exit "${2:-0}"; }
cell_field() { local line; line=$(grep -m1 "^$1|" <<<"$CELLS_ALL") || return 1; cut -d'|' -f"$2" <<<"$line"; }
has_step() { case " $STEPS " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }
echo "=== $NAME chain started $(ts) pid $$ STEPS=[$STEPS] CELLS=[$CELLS] REPS=$REPS ==="
# One run through run-one.sh. A refused run (exit code 3: our half is not free) is tried again after 2 minutes.
one_run() { # $1 run name, $2 build tag, $3 model, $4 users, $5 prompt, $6 generated tokens, $7 environment, $8 extra runtron arguments
  local try rc
  for try in 1 2 3 4 5 6; do
    ( exec {CHAIN_LOCK_FD}>&-; RUN=$1 TAG=$2 MODEL=$3 USERS=$4 PROMPT=$5 LEN=$6 ARMENV="$7" EXTRA="$8" NAME=$NAME bash "$C/run-one.sh" ) 2>&1 | tail -14
    rc=${PIPESTATUS[0]}
    [ "$rc" -ne 3 ] && return "$rc"
    echo "$(ts) run $1 refused (try $try); waiting 120 s"; sleep 120
  done
  return 3
}

if has_step B; then
  echo "$(ts) step B: builds a and b in parallel"
  ( exec {CHAIN_LOCK_FD}>&-; TAG=a bash "$C/build-3b35.sh" ) &
  pa=$!
  ( exec {CHAIN_LOCK_FD}>&-; TAG=b bash "$C/build-3b35.sh" ) &
  pb=$!
  wait $pa; wait $pb
  for tag in a b; do
    [ "$(cat "$RES/build-$tag.done" 2>/dev/null)" = ok ] || finish "failed in step B: build $tag: $(cat "$RES/build-$tag.done" 2>/dev/null)" 1
  done
  echo "$(ts) step B done"
fi

DROPPED=""
if has_step I; then
  echo "$(ts) step I: identity and path check"
  : >"$RES/identity.txt"
  for key in $CELLS; do
    model=$(cell_field "$key" 2); cellenv=$(cell_field "$key" 3); prompt=$(cell_field "$key" 5); extra=$(cell_field "$key" 7)
    ok=1
    for r in a1 a2 b1; do
      run=id-${key}__$r
      tok=$RES/tokens/$run.tokens
      one_run "$run" "${r%[0-9]}" "$model" 1 "$prompt" 256 "TRON_ATTN_STATS=1 $OFF $cellenv" "--temperature 0 --pay-for-determinism -s 1 --output-token-file $tok $extra"
      rc=$?
      echo "$(ts) end $run rc=$rc"
      if [ $rc -ne 0 ] || [ ! -s "$tok" ]; then ok=0; break; fi
      sleep 5
    done
    if [ $ok -eq 0 ]; then
      echo "cell $key model $model: an identity run failed; the cell is dropped" | tee -a "$RES/identity.txt"
      DROPPED="$DROPPED $key"
      continue
    fi
    ha1=$(sha256sum "$RES/tokens/id-${key}__a1.tokens" | cut -d' ' -f1)
    ha2=$(sha256sum "$RES/tokens/id-${key}__a2.tokens" | cut -d' ' -f1)
    hb1=$(sha256sum "$RES/tokens/id-${key}__b1.tokens" | cut -d' ' -f1)
    {
      echo "cell $key model $model prompt $prompt"
      echo "  a1 $ha1 ($(wc -w <"$RES/tokens/id-${key}__a1.tokens") words)"
      echo "  a2 $ha2"
      echo "  b1 $hb1"
      echo "  a1 vs a2 (same binary twice): $([ "$ha1" = "$ha2" ] && echo identical || echo DIFFERENT)"
      echo "  a1 vs b1 (without vs with the PR, AMX disabled): $([ "$ha1" = "$hb1" ] && echo identical || echo DIFFERENT)"
    } | tee -a "$RES/identity.txt"
  done
  echo "$(ts) step I done; dropped cells: [${DROPPED# }]"
fi

if has_step P; then
  echo "$(ts) step P: throughput runs, REPS=$REPS"
  pfail=0
  declare -A consec
  for rep in $(seq 1 "$REPS"); do
    for key in $CELLS; do
      case " $DROPPED " in *" $key "*) continue ;; esac
      model=$(cell_field "$key" 2); cellenv=$(cell_field "$key" 3)
      users=$(cell_field "$key" 4); prompt=$(cell_field "$key" 5); len=$(cell_field "$key" 6); extra=$(cell_field "$key" 7)
      if [ "$key" = glm-tp4 ]; then
        case $((rep % 3)) in 1) arms="a b c" ;; 2) arms="b c a" ;; 0) arms="c a b" ;; esac
      else
        arms="a b"; [ $((rep % 2)) -eq 0 ] && arms="b a"
      fi
      for arm in $arms; do
        case $arm in a) tag=a; armenv="$OFF $cellenv" ;; b) tag=b; armenv="$OFF $cellenv" ;; c) tag=b; armenv="$cellenv" ;; esac
        run=${key}-${users}u-p${prompt}__${arm}__rep${rep}
        echo "$(ts) start $run"
        one_run "$run" "$tag" "$model" "$users" "$prompt" "$len" "$armenv" "$extra"
        rc=$?
        echo "$(ts) end $run rc=$rc"
        if [ $rc -eq 0 ]; then consec[$key]=0; else pfail=$((pfail + 1)); consec[$key]=$(( ${consec[$key]:-0} + 1 )); fi
        if [ "${consec[$key]:-0}" -ge 2 ]; then echo "$(ts) cell $key dropped after 2 failed runs in a row (last: $run)"; DROPPED="$DROPPED $key"; break; fi
        sleep 5
      done
    done
  done
  echo "$(ts) step P done; failed runs: $pfail; dropped cells: [${DROPPED# }]"
  [ -z "${DROPPED# }" ] && [ $pfail -eq 0 ] || finish "step P ended with $pfail failed runs; dropped cells: [${DROPPED# }]" 1
fi
finish ok 0
