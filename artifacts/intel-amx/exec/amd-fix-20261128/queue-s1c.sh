#!/usr/bin/env bash
# amd-fix-20261128, step S1c of muse-glimmer/status/fix-amd-regression.md: the counted test of hypothesis H1
# ("nightly file y has a position at which it is as fast as nightly file x").
# Words: tron = the inference program under test. rinzler = its production server. Nightly file x, y = the rinzler
# file of the nightly package of Nov 25 (normal rates) and of Nov 26 (low rates). Arm = one file under test with
# its environment. Cell L = llama-3.1-8b on 2 cards, 4 engines, 32 users in total, prompt 4096. Pass = the cell
# runs once on every arm. glibc setting = GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default).
# Arms: x (file x), y (file y), t (the moved file y: file y with the glibc setting of argument 2, which puts its
# worker stack frames at the position that rule 5 selected from the scan of step S1b).
# What runs: counted passes in cell L, 4 rounds per run, a random arm order per pass, fresh engines for every run,
# no measurement tool. Argument 3 gives the passes: "1401 1402 1403 1404" for the first block (the default), and
# "1405 1406 1407 1408" for the second block when a needed result is open after the first look.
# Position check (step S0 item 8 of the plan): when argument 4 gives the selected position, the queue first runs
# arm t once with the stack pointer sampler (pass 1400, 2 rounds, an extra run that is no part of a counted pass).
# The check passes when, in each of the 4 engines, the most frequent stack pointer modulo 4096 inside the attention
# kernel equals argument 4 and holds at least 90 % of the samples (position-gate.py). If it fails, no counted pass
# runs.
# Read-out (analyze.py --level L2 --pairs x:y,y:t,x:t): H1 is confirmed when x to y has "loss", y to t has its
# whole interval above 0, and x to t has "no loss of the nightly size".
# The queue runs detached on the test machine, from a local copy of this folder (argument 1), and takes the queue
# lock.
# Usage: (setsid nohup bash <local copy>/queue-s1c.sh <local copy> <glibc setting> ["<passes>" [<position>]] >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; SPARE=${2:?glibc setting of the moved file y}; PASSES=${3:-"1401 1402 1403 1404"}
POS=${4:-}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/$HOST
L=$BINROOT/amd-fix-20261128
mkdir -p "$R" "$L"
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[q]ueue-s1[ab].sh" >/dev/null; do sleep 5; done
exec {QUEUE_FD}>"$L/queue.lock"
flock "$QUEUE_FD"
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do sleep 5; done
echo $$ >"$L/queue.pid"
export SETTINGS=$S/settings-$HOST.sh
export L2_VER_t=$L2_VER_y L2_SHA_t=$L2_SHA_y L2_ENV_t="GLIBC_TUNABLES=glibc.rtld.optional_static_tls=$SPARE"
TAG=s1c-$(tr ' ' '\n' <<<"$PASSES" | head -1)
echo "queue-s1c started $(date -u +%FT%TZ) pid $$ glibc setting of arm t: $SPARE, passes [$PASSES]" >>"$R/queue-s1c.log"
( exec {QUEUE_FD}>&-; ARMS="x y t" bash "$S/l2-prepare-arms.sh" ) >>"$R/queue-s1c.log" 2>&1 || { echo "prepare failed" >"$R/queue-$TAG.done"; exit 1; }
if [ -n "$POS" ]; then
  ( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1" CELLS=L ARMS="t" ROUNDS=2 PERFSP=40:4 PASSES="1400" TAG=s1c-pos REFUSE_TRIES=120 bash "$S/l2-chain.sh" )
  python3 -B "$S/tls-test-summary.py" --l2 "$R/l2" --passes 1400 --cell L --alias "t=y" --json "$R/l2/logs/s1c-position.json" >>"$R/queue-s1c.log" 2>&1
  verdict=$(python3 -B "$S/position-gate.py" "$R/l2/logs/s1c-position.json" t "$POS" 4)
  echo "position check of arm t: expected position $POS, verdict: $verdict" >>"$R/queue-s1c.log"
  [ "$verdict" = pass ] || { echo "position check failed: $verdict" >"$R/queue-$TAG.done"; rm -f "$L/queue.pid"; exit 1; }
fi
( exec {QUEUE_FD}>&-; ROUNDS=4 CELLS=L ARMS="x y t" PASSES="$PASSES" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" )
echo "queue-s1c ended $(date -u +%FT%TZ): $(cat "$R/chain-$TAG.done" 2>/dev/null)" >>"$R/queue-s1c.log"
cat "$R/chain-$TAG.done" >"$R/queue-$TAG.done" 2>/dev/null || echo "no chain marker" >"$R/queue-$TAG.done"
rm -f "$L/queue.pid"
