#!/usr/bin/env bash
# pr5022-amxoff-ab-20261126, second chain. Runs ON delphi-3b35, detached, on OUR half only (CPUs 96-143, FPGA cards
# 90/93/b9/bc).
#
# Question: does ANY of the 6 commits between the nightly build of 2026-11-25 and the nightly build of 2026-11-26
# slow the decode when the AMX kernels are not used? chain.sh answered it for PR 5022 alone (builds a and b).
# Main went: x (73ab189135, nightly build of 2026-11-25), PR 4466, PR 5174, a (1a7e0b637e, PR 5405),
# b (67a380d9c0, PR 5022), PR 5430, y (d78690dbf6, PR 5651, nightly builds of 2026-11-26 and 2026-11-27).
# PR 4466 and PR 5430 change the scheduler and the memory accounting, which every model uses.
# Words: tron = the inference program; runtron = its command-line tool; AMX = Intel tile-matrix instructions.
# Every arm runs with TRON_AMX_DISABLE=1 (tron's CPU check returns false, as on the AMD machine andoria-b1a3).
#
# Steps (STEPS, default "B P"):
#   B  build the trees x and y in parallel (build-3b35.sh). The trees a and b exist from chain.sh.
#   P  throughput with the settings of the nightly test, REPS repetitions per arm, arm order rotating.
# Cells (key|model|environment of every arm|users|prompt length|generated tokens|extra runtron arguments|arms):
#   glm-tp4-rng           Muse Glimmer 30B, 8 users, prompt 1024, 1536 generated tokens. Arms x, a, b, y.
#   l8b-tp4-cpu-hp64-rng  llama-3.1-8b-instruct-good, USE_HW_ATTN=0, 32 users, prompt 4096, 1536 generated tokens,
#                         64 huge pages. Arms x and y (one run takes 3.5 minutes).
# Every run goes through run-one.sh: load snapshot first, refusal when our cards are open or our CPUs are busy.
# A cell with 2 failed runs in a row is dropped, and the other cell goes on.
# Outputs: exec/results/pr5022-amxoff-ab-20261126/{build-x.txt,build-y.txt,rt-results.txt,rt/,load/},
#          log exec/logs/pr5022-amxoff-ab-20261126-range.log, marker exec/results/pr5022-amxoff-ab-20261126/range.done.
# Never edit this file, run-one.sh or build-3b35.sh while a copy of this file runs (NFS: bash reads a script
# incrementally).
set -u
EXEC=/home/jhan/workspace/intel-AMX/exec
NAME=pr5022-amxoff-ab-20261126
C=$EXEC/$NAME
RES=$EXEC/results/$NAME
LOG=$EXEC/logs/$NAME-range.log
MARKER=$RES/range.done
STEPS=${STEPS:-"B P"}
REPS=${REPS:-4}
OFF="TRON_AMX_DISABLE=1"
CELLS_ALL=$'glm-tp4-rng|ingested-meta-models--Muse-Glimmer-30B-tp4||8|1024|1536||x a b y
l8b-tp4-cpu-hp64-rng|llama-3.1-8b-instruct-good-tp4|USE_HW_ATTN=0|32|4096|1536|--nr_hugepages 64|x y'
CELLS=${CELLS:-"glm-tp4-rng l8b-tp4-cpu-hp64-rng"}
mkdir -p "$RES" "$EXEC/logs"
exec >>"$LOG" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = delphi-3b35 ] || { echo "this script runs on delphi-3b35 only"; exit 1; }
# The lock of chain.sh: the two chains never run at the same time.
exec {CHAIN_LOCK_FD}>"/var/tmp/jhan/$NAME.chain.lock"
flock -n "$CHAIN_LOCK_FD" || { echo "$(ts) another chain holds the lock; this copy exits"; exit 1; }
rm -f "$MARKER"
finish() { echo "$1" >"$MARKER"; echo "=== range chain finished $(ts): $1 ==="; exit "${2:-0}"; }
cell_field() { local line; line=$(grep -m1 "^$1|" <<<"$CELLS_ALL") || return 1; cut -d'|' -f"$2" <<<"$line"; }
has_step() { case " $STEPS " in *" $1 "*) return 0 ;; *) return 1 ;; esac; }
echo "=== $NAME range chain started $(ts) pid $$ STEPS=[$STEPS] CELLS=[$CELLS] REPS=$REPS ==="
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
# Arm order of repetition $1 for the arm list $2. Four arms follow a Latin square: in 4 repetitions each arm runs
# once in each place. Other lists are rotated by one place per repetition.
arm_order() {
  local -a a=($2); local n=${#a[@]} r=$(( ($1 - 1) % ${#a[@]} )) idx="" i out=""
  case $n in
    4) case $r in 0) idx="0 1 2 3" ;; 1) idx="1 3 0 2" ;; 2) idx="2 0 3 1" ;; 3) idx="3 2 1 0" ;; esac ;;
    *) for ((i = 0; i < n; i++)); do idx="$idx $(( (i + r) % n ))"; done ;;
  esac
  for i in $idx; do out="$out ${a[$i]}"; done
  echo $out
}

if has_step B; then
  echo "$(ts) step B: builds x and y in parallel"
  ( exec {CHAIN_LOCK_FD}>&-; TAG=x bash "$C/build-3b35.sh" ) &
  px=$!
  ( exec {CHAIN_LOCK_FD}>&-; TAG=y bash "$C/build-3b35.sh" ) &
  py=$!
  wait $px; wait $py
  for tag in x y; do
    [ "$(cat "$RES/build-$tag.done" 2>/dev/null)" = ok ] || finish "failed in step B: build $tag: $(cat "$RES/build-$tag.done" 2>/dev/null)" 1
  done
  echo "$(ts) step B done"
fi
for tag in x a b y; do [ -x "/var/tmp/jhan/b35-amxoff-$tag/gen/runtron" ] || finish "runtron of build $tag is missing" 1; done

DROPPED=""
if has_step P; then
  echo "$(ts) step P: throughput runs, REPS=$REPS"
  pfail=0
  declare -A consec
  for rep in $(seq 1 "$REPS"); do
    for key in $CELLS; do
      case " $DROPPED " in *" $key "*) continue ;; esac
      model=$(cell_field "$key" 2); cellenv=$(cell_field "$key" 3)
      users=$(cell_field "$key" 4); prompt=$(cell_field "$key" 5); len=$(cell_field "$key" 6); extra=$(cell_field "$key" 7)
      arms=$(arm_order "$rep" "$(cell_field "$key" 8)")
      echo "$(ts) rep $rep cell $key arm order: $arms"
      for arm in $arms; do
        run=${key}-${users}u-p${prompt}__${arm}__rep${rep}
        echo "$(ts) start $run"
        one_run "$run" "$arm" "$model" "$users" "$prompt" "$len" "$OFF $cellenv" "$extra"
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
