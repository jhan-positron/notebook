#!/usr/bin/env bash
# amd-regress-20261127: the passes of test E1 (and E2) of status/debug-amd-regression.md at level L3, on the AMD
# test machine of the settings file. It runs detached, from a local copy of this folder.
# Words: tron = the inference program under test. runtron = its command-line tool. Arm = one build under test.
# Cell = one model with one load setting. Pass = every cell runs once on every arm. Engine = one runtron process
# with its own FPGA cards (FPGA = the accelerator card). tp4, tp2 = a model on 4 or 2 cards.
#
# Arms: x (73ab189135, last nightly build with normal rates), a (1a7e0b637e, the commit before tron PR 5022),
#       b (67a380d9c0, the merge of PR 5022), y (d78690dbf6, first nightly build with low rates),
#       z (a second copy of the file of build x: the same-build control).
# Cells (key|model|layout|users per engine|prompt length|generated tokens|more runtron arguments):
#   G    Muse Glimmer, 2 engines of 4 cards, 4 users each            (affected in the nightly: 8 users, prompt 1024)
#   L    llama-3.1-8b, 4 engines of 2 cards, 8 users each            (affected in the nightly: 32 users, prompt 4096)
#   L2   llama-3.1-8b, 2 engines of 2 cards (one per CPU socket), 8 users each, prompt 4096. Added on 2026-11-28:
#        two engines of cell L share the memory of one socket, and on andoria-07 that memory is the limit.
#   C    llama-3.1-8b, 4 engines of 2 cards, 2 users each            (control: 8 users, prompt 1024)
#   G8   Muse Glimmer, 1 engine of 4 cards, 8 users                  (setting of the Intel test of 2026-11-27)
#   L32  llama-3.1-8b, 1 engine of 4 cards, 32 users, prompt 4096    (setting of the Intel test)
# Order: inside a pass the cells run in the order of CELLS. For every cell of every pass the order of the arms is
# drawn at random (python random.Random with the seed "<SEED>-<pass>-<cell>"), and the log records it.
# Every run goes through run-cell.sh: load snapshot, proof of the binary, fresh engines, completeness check.
#   - A refused run (load, or another user is logged in) waits 120 s and tries again, at most 15 times.
#   - A failed run is repeated once. A cell with two failed runs in a row is dropped.
#   - PILOT=1: one pass with arm x only, with one sample of the engines under load. It is not counted (pass 0).
# Inputs (environment): SETTINGS, PASSES (default "1 2 3 4"), CELLS (default "G L L2 C G8 L32"), ARMS (default
#   "x a b y z"), SEED (default 5022), PILOT (default 0), TAG (name of the marker, default "block1"),
#   ARMDEFS (optional, for the page-cache test: entries "<arm>=<tree>:<pre>", e.g. "f=x:full e=z:evict". Such an arm
#   runs the build tree <tree> with the file state <pre> of run-cell.sh. An arm without an entry runs its own tree.)
# Outputs in exec/results/amd-regress-20261127/<host>/: chain.log, chain-<TAG>.done ("ok" or the reason).
# Never edit the running copy of this folder. Edit the original and copy it again for the next start.
set -u
HERE=$(dirname "$(readlink -f "$0")")
. "${SETTINGS:?SETTINGS=<settings file> is required}"
NAME=amd-regress-20261127
RES=/home/jhan/workspace/intel-AMX/exec/results/$NAME/$HOST
LOCAL=$BINROOT/$NAME
PASSES=${PASSES:-"1 2 3 4"}
CELLS=${CELLS:-"G L L2 C G8 L32"}
ARMS=${ARMS:-"x a b y z"}
SEED=${SEED:-5022}
PILOT=${PILOT:-0}
TAG=${TAG:-block1}
ARMDEFS=${ARMDEFS:-}
CELLS_ALL=$'G|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4|4|1024|1536|
L|llama-3.1-8b-instruct-good-tp2|TP2|8|4096|1536|
L2|llama-3.1-8b-instruct-good-tp2|TP2S|8|4096|1536|
C|llama-3.1-8b-instruct-good-tp2|TP2|2|1024|1536|
G8|ingested-meta-models--Muse-Glimmer-30B-tp4|ONE|8|1024|1536|
L32|llama-3.1-8b-instruct-good-tp4|ONE|32|4096|1536|--kv-cache-gb 28'
mkdir -p "$RES" "$LOCAL"
exec >>"$RES/chain.log" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = "$HOST" ] || { echo "the settings file is for $HOST"; exit 1; }
exec {CHAIN_FD}>"$LOCAL/chain.lock"
flock -n "$CHAIN_FD" || { echo "$(ts) another chain holds $LOCAL/chain.lock; this copy exits"; exit 1; }
MARKER=$RES/chain-$TAG.done
rm -f "$MARKER"
finish() { echo "$1" >"$MARKER"; echo "=== chain $TAG finished $(ts): $1 ==="; exit "${2:-0}"; }
field() { local line; line=$(grep -m1 "^$1|" <<<"$CELLS_ALL") || return 1; cut -d'|' -f"$2" <<<"$line"; }
echo "=== $NAME chain $TAG started $(ts) on $HOST pid $$ PASSES=[$PASSES] CELLS=[$CELLS] ARMS=[$ARMS] ARMDEFS=[$ARMDEFS] SEED=$SEED PILOT=$PILOT scripts=$HERE ==="

one_run() { # $1 run name, $2 arm, $3 cell key
  local model layout users prompt len extra inst hp try rc def tree="" pre=""
  for def in $ARMDEFS; do [ "${def%%=*}" = "$2" ] && { tree=${def#*=}; pre=${tree#*:}; tree=${tree%%:*}; }; done
  model=$(field "$3" 2); layout=$(field "$3" 3); users=$(field "$3" 4); prompt=$(field "$3" 5); len=$(field "$3" 6); extra=$(field "$3" 7)
  case $layout in
    TP4) inst=$INST_TP4; hp=$((4 * HP_PER_SLICE)) ;;
    TP2) inst=$INST_TP2; hp=$((2 * HP_PER_SLICE)) ;;
    TP2S) inst=$INST_TP2_SPLIT; hp=$((2 * HP_PER_SLICE)) ;;
    ONE) inst=$INST_ONE_TP4; hp=$((4 * HP_PER_SLICE)) ;;
    *) echo "unknown layout $layout"; return 1 ;;
  esac
  for try in $(seq 1 15); do
    ( exec {CHAIN_FD}>&-; RUN=$1 ARM=$2 TREE=${tree:-$2} PRE=$pre MODEL=$model INSTANCES=$inst USERS=$users PROMPT=$prompt LEN=$len HP=$hp EXTRA=$extra SAMPLE=$PILOT NAME=$NAME bash "$HERE/run-cell.sh" ) 2>&1 | tail -6
    rc=${PIPESTATUS[0]}
    [ "$rc" -ne 3 ] && return "$rc"
    echo "$(ts) run $1 refused (try $try); waiting 120 s"; sleep 120
  done
  return 3
}

DROPPED=""; nfail=0
declare -A consec
for pass in $PASSES; do
  for key in $CELLS; do
    case " $DROPPED " in *" $key "*) continue ;; esac
    if [ "$PILOT" = 1 ]; then order=x; else
      order=$(python3 -c "import random,sys; a=sys.argv[2].split(); random.Random(sys.argv[1]).shuffle(a); print(' '.join(a))" "$SEED-$pass-$key" "$ARMS")
    fi
    echo "$(ts) pass $pass cell $key arm order: $order"
    for arm in $order; do
      run=${key}__${arm}__p${pass}
      for attempt in 1 2; do
        echo "$(ts) start $run (attempt $attempt)"
        one_run "$run" "$arm" "$key"; rc=$?
        echo "$(ts) end $run rc=$rc"
        [ $rc -eq 0 ] && break
        [ $rc -eq 4 ] && finish "stopped: the binary of arm $arm does not have its sha256" 1
        [ $rc -eq 3 ] && finish "stopped: run $run was refused 15 times (see load/$run.txt)" 1
        nfail=$((nfail + 1))
      done
      if [ $rc -eq 0 ]; then consec[$key]=0; else consec[$key]=$(( ${consec[$key]:-0} + 1 )); fi
      if [ "${consec[$key]:-0}" -ge 1 ] && [ $rc -ne 0 ]; then echo "$(ts) cell $key dropped: run $run failed twice"; DROPPED="$DROPPED $key"; break; fi
      sleep 3
    done
  done
  echo "$(ts) pass $pass done"
done
[ -z "${DROPPED# }" ] && finish "ok (failed attempts that were repeated: $nfail)" 0
finish "ended with dropped cells: [${DROPPED# }] (failed attempts: $nfail)" 1
