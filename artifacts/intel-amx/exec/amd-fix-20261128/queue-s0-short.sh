#!/usr/bin/env bash
# amd-fix-20261128, step S0 item 6 of muse-glimmer/status/fix-amd-regression.md, the part on machine T: a short run
# of a build from sw-dev-01 on the AMD test machine. It shows that the binary starts there and serves both models.
# Words: tron = the inference program under test. Arm = one rinzler file under test (rinzler = the production
# server of tron). Arm M = the base build of this work. Cell G = Muse Glimmer, 2 engines, 8 users. Cell L =
# llama-3.1-8b, 4 engines, 32 users. Pilot run = a run with tron's own attention timers (TRON_ATTN_STATS=1), 1 round.
# What runs: pass 610, the arms of argument 2 (default "M"), cells G and L, one pilot run each.
# The queue runs detached on the test machine, from a local copy of this folder (argument 1). It waits for the
# queues of step S1 and takes the queue lock.
# Usage: (setsid nohup bash <local copy>/queue-s0-short.sh <local copy> "M" >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; ARMS=${2:-M}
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
( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1" CELLS="G L" ARMS="$ARMS" ROUNDS=1 PASSES="610" TAG=s0short REFUSE_TRIES=120 bash "$S/l2-chain.sh" )
cat "$R/chain-s0short.done" >"$R/queue-s0-short.done" 2>/dev/null || echo "no chain marker" >"$R/queue-s0-short.done"
rm -f "$L/queue.pid"
