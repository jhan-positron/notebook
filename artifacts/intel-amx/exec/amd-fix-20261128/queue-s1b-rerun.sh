#!/usr/bin/env bash
# amd-fix-20261128, step S1b of muse-glimmer/status/fix-amd-regression.md: single scan points once more.
# Why: on 2026-11-28 at 19:34:39 UTC a file of this work (155 MB) was copied to the local disk of andoria-11 while
# the scan run L__x__p729 was in its decode phase. That run is left out of the scan, and its point runs again here.
# Words: nightly file x, y = the rinzler file of the nightly package of Nov 25 and of Nov 26 (rinzler = the
# production server of tron, the inference program under test). Position = the stack pointer inside the attention
# kernel, modulo 4096. Pilot run = a run with tron's own attention timers (TRON_ATTN_STATS=1), 1 round.
# What runs: for every element <arm>:<position> of argument 4 one pilot run in cell L at that position, with the
# glibc setting 512 + (default position of the file - position) modulo 4096. Pass number = 1900 + position / 64.
# The queue runs detached on the test machine, from a local copy of this folder (argument 1). It waits for the
# queues of step S1 and takes the queue lock.
# Usage: (setsid nohup bash <local copy>/queue-s1b-rerun.sh <local copy> <position of x> <position of y> "x:1856" >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; PX=${2:?}; PY=${3:?}; POINTS=${4:?"<arm>:<position> ..."}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/$HOST
L=$BINROOT/amd-fix-20261128
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[q]ueue-s1[ab].sh" >/dev/null; do sleep 5; done
exec {QUEUE_FD}>"$L/queue.lock"
flock "$QUEUE_FD"
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do sleep 5; done
echo $$ >"$L/queue.pid"
export SETTINGS=$S/settings-$HOST.sh
T="GLIBC_TUNABLES=glibc.rtld.optional_static_tls"
for el in $POINTS; do
  arm=${el%%:*}; pos=${el##*:}
  def=$PX; [ "$arm" = y ] && def=$PY
  spare=$(( 512 + (def - pos + 4096) % 4096 ))
  ( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1 $T=$spare" CELLS=L ARMS="$arm" ROUNDS=1 PASSES="$((1900 + pos / 64))" TAG=s1brerun REFUSE_TRIES=120 bash "$S/l2-chain.sh" )
done
echo done >"$R/queue-s1b-rerun.done"
rm -f "$L/queue.pid"
