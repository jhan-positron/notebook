#!/usr/bin/env bash
# amd-mech-20261130, copy for andoria-b1a3 (made 2026-12-01 from exec/amd-fix-20261128/l2-chain.sh). Changes, each
# marked "b1a3" below: the name of the work in the paths, an estimated run length per cell for the stop time, and
# the end of the chain when a rule of the machine stops a run (exit code 6 of l2-run.sh; the chain then ends with
# the marker "stopped: ..." and exit code 6). A wait between two tries ends at once when the stop flag appears.
# The text of the fix work follows.
# amd-fix-20261128 (copied from exec/amd-regress-20261127 on 2026-11-28; additions: REFUSE_TRIES, and a void run
# is run again like a refused one).
# Passes at level L2 (the rinzler executables of the nightly packages, started by hand).
# It runs detached, from a local copy of this folder, and takes the same lock as chain.sh: one chain per machine.
# Words: arm = one nightly package (x, y, z, u, v: see the settings file). Cell = one model with one load setting.
# Pass = every cell runs once on every arm. Round = all users send one request at the same time.
# Cells (key|model|layout|users in total|prompt length|generated tokens), the three series of the nightly test:
#   G  Muse Glimmer, 2 engines of 4 cards, 8 users       L  llama-3.1-8b, 4 engines of 2 cards, 32 users, prompt 4096
#   C  llama-3.1-8b, 4 engines of 2 cards, 8 users (control)
# The order of the arms is drawn at random for every cell of every pass (seed "<SEED>-L2-<pass>-<cell>").
# A refused run waits 120 s and tries again (REFUSE_TRIES times, default 15). A void run (exit code 5 of l2-run.sh:
# a foreign load at its end) is treated in the same way. A failed run is repeated once. Two failures drop the cell.
# Inputs (environment): SETTINGS, PASSES (default "1 2 3 4"), CELLS (default "G L C"), ARMS (default "x y z"),
#   ROUNDS (default 4; the nightly has 10), SEED (default 5022), TAG (default l2block1), and optionally
#   ARMS_<cell key> (the arms of one cell, when they differ from ARMS).
# Outputs in exec/results/amd-fix-20261128/<host>/: l2-chain.log, chain-<TAG>.done, and the folder l2/.
set -u
HERE=$(dirname "$(readlink -f "$0")")
. "${SETTINGS:?SETTINGS=<settings file> is required}"
NAME=amd-mech-20261130   # b1a3
RES=/home/jhan/workspace/intel-AMX/exec/results/$NAME/$HOST
LOCAL=$BINROOT/$NAME
GUARD_NAME=$NAME; GUARD_FLAG=${GUARD_FLAG:-$LOCAL/stop.flag}   # b1a3
. "$HERE/guard-b1a3.sh"
export GUARD_FLAG
PASSES=${PASSES:-"1 2 3 4"}; CELLS=${CELLS:-"G L C"}; ARMS=${ARMS:-"x y z"}; ROUNDS=${ROUNDS:-4}; SEED=${SEED:-5022}; TAG=${TAG:-l2block1}
REFUSE_TRIES=${REFUSE_TRIES:-15}
# Added 2026-12-02: cell H = Muse Glimmer, 1 engine of 4 cards (the first engine of cell G alone, layout TP4A of
# l2-run.sh), 4 users. It is the cell of the Intel runs of exec/pr5666-intel-amd-20261201.
# Cell I = cell H with 16 huge pages for the engine (layout TP4A16), for test 1b of the same plan.
# Added 2026-12-02 23:02 UTC: cells S, T and U = cell H with another context length. Each generates 1024 tokens.
# Cell S: prompt 1024 (the context grows from 1024 to 2048 tokens). Cell T: prompt 2048 (from 2048 to 3072 tokens).
# Cell U: prompt 3072 (from 3072 to 4096 tokens). Changed 23:19 UTC from 512 to 1024 generated tokens: the load tool
# measures the decode rate between the generated tokens 896 and 1024, and it ends with an error without them.
# Cell Q (added 23:24 UTC): prompt 512 (from 512 to 1536 tokens).
# They are the cells of the context test (test 8) of exec/intel-amd-diff-20261202.
# Cells N, D, K and X (added 23:38 UTC): cell T with 1, 2, 8 and 16 users in place of 4. They are the cells of the
# user-count test of the same folder (the rows that one group of cores reads grow with the count of users).
CELLS_ALL=$'G|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4|8|1024|1536
H|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A|4|1024|1536
I|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A16|4|1024|1536
Q|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A|4|512|1024
S|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A|4|1024|1024
T|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A|4|2048|1024
U|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A|4|3072|1024
N|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A|1|2048|1024
D|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A|2|2048|1024
K|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A|8|2048|1024
X|ingested-meta-models--Muse-Glimmer-30B-tp4|TP4A|16|2048|1024
L|llama-3.1-8b-instruct-good-tp2|TP2|32|4096|1536
C|llama-3.1-8b-instruct-good-tp2|TP2|8|1024|1536'
mkdir -p "$RES" "$LOCAL"
exec >>"$RES/l2-chain.log" 2>&1
ts() { date -u +%FT%TZ; }
[ "$(hostname)" = "$HOST" ] || { echo "the settings file is for $HOST"; exit 1; }
exec {CHAIN_FD}>"$LOCAL/chain.lock"
flock -n "$CHAIN_FD" || { echo "$(ts) another chain holds $LOCAL/chain.lock; this copy exits"; exit 1; }
MARKER=$RES/chain-$TAG.done
rm -f "$MARKER"
finish() { echo "$1" >"$MARKER"; echo "=== L2 chain $TAG finished $(ts): $1 ==="; exit "${2:-0}"; }
field() { local line; line=$(grep -m1 "^$1|" <<<"$CELLS_ALL") || return 1; cut -d'|' -f"$2" <<<"$line"; }
echo "=== $NAME L2 chain $TAG started $(ts) on $HOST pid $$ PASSES=[$PASSES] CELLS=[$CELLS] ARMS=[$ARMS] ROUNDS=$ROUNDS SEED=$SEED ==="
one_run() { # $1 run name, $2 arm, $3 cell key
  local try rc est
  # b1a3: est. length of one run for the stop time. Measured on andoria-11: about 61 s for a pilot run of cell G
  # (1 round), about 106 s with 3 rounds, about 100 s for a pilot run of cell L. The values here are larger.
  case $3 in G|H|I|Q|S|T|U|N|D) est=$((90 + 30 * ROUNDS)) ;; *) est=$((120 + 60 * ROUNDS)) ;; esac
  for try in $(seq 1 "$REFUSE_TRIES"); do
    ( exec {CHAIN_FD}>&-; EST_RUN_S=$est RUN=$1 ARM=$2 MODEL=$(field "$3" 2) LAYOUT=$(field "$3" 3) USERS=$(field "$3" 4) ROUNDS=$ROUNDS PROMPT=$(field "$3" 5) LEN=$(field "$3" 6) bash "$HERE/l2-run.sh" ) 2>&1 | tail -4
    rc=${PIPESTATUS[0]}
    [ "$rc" -ne 3 ] && [ "$rc" -ne 5 ] && return "$rc"
    if [ "$rc" -eq 5 ]; then echo "$(ts) run $1 void: foreign load at its end (try $try); waiting 120 s"
    else echo "$(ts) run $1 refused (try $try); waiting 120 s"; fi
    guard_sleep 120 || return 6   # b1a3
  done
  return 3
}
DROPPED=""; nfail=0
for pass in $PASSES; do
  for key in $CELLS; do
    case " $DROPPED " in *" $key "*) continue ;; esac
    # Added 2026-11-29: a cell can have its own list of arms (ARMS_<cell key>, for example ARMS_G). Without it the
    # cell runs the arms of ARMS.
    arms=$(eval echo "\${ARMS_$key:-\$ARMS}")
    order=$(python3 -c "import random,sys; a=sys.argv[2].split(); random.Random(sys.argv[1]).shuffle(a); print(' '.join(a))" "$SEED-L2-$pass-$key" "$arms")
    echo "$(ts) pass $pass cell $key arm order: $order"
    for arm in $order; do
      run=${key}__${arm}__p${pass}
      for attempt in 1 2; do
        echo "$(ts) start $run (attempt $attempt)"
        one_run "$run" "$arm" "$key"; rc=$?
        echo "$(ts) end $run rc=$rc"
        [ $rc -eq 0 ] && break
        # b1a3: a rule of the machine stopped the run (lease, nightly engine, stop time). The chain ends here.
        [ $rc -eq 6 ] && finish "stopped: $(head -c 300 "$GUARD_FLAG" 2>/dev/null || echo "a rule of the machine")" 6
        [ $rc -eq 3 ] && finish "stopped: run $run was refused or void $REFUSE_TRIES times" 1
        nfail=$((nfail + 1))
      done
      if [ $rc -ne 0 ]; then echo "$(ts) cell $key dropped: run $run failed twice"; DROPPED="$DROPPED $key"; break; fi
      sleep 3
    done
  done
  echo "$(ts) pass $pass done"
done
[ -z "${DROPPED# }" ] && finish "ok (failed attempts that were repeated: $nfail)" 0
finish "ended with dropped cells: [${DROPPED# }] (failed attempts: $nfail)" 1
