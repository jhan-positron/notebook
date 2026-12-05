#!/usr/bin/env bash
# amd-fix-20261128: an exploring scan of one arm over 16 glibc settings (rule 3 of section 4.4 of
# muse-glimmer/status/fix-amd-regression.md), used by step S3c (build E at its chosen offsets) and by step S5
# item 1 (build M).
# Words: tron = the inference program under test. Arm = one rinzler file under test (rinzler = the production
# server of tron). glibc setting = GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default): more
# bytes move the stack frames of all threads of the engine down by the difference. Pilot run = a run with tron's
# own attention timers (TRON_ATTN_STATS=1), 1 round; it gives the time of one software-attention layer and is not
# counted as a rate. Reference run = a pilot run of nightly file x or y at its default setting.
# What runs: the arm of argument 3 with the environment of argument 4 at the settings 512 + k x 256 bytes, k = 0
# to 15, one pilot run each, in a random order (fixed seed). Pass number = first pass (argument 5) + k. Reference
# runs of x and y (passes of argument 6, three numbers) at the start, in the middle and at the end.
# A scan decides nothing. scan-summary.py --key glibc reads it.
# The queue runs detached on the test machine, from a local copy of this folder (argument 1), and takes the
# queue lock.
# Usage: (setsid nohup bash <local copy>/queue-glibc-scan.sh <local copy> <cell> <arm> "<environment>" <first pass> "<3 reference passes>" <name> >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; CELL=${2:?cell}; ARM=${3:?arm}; BASEENV=${4-}; FIRST=${5:?first pass}; REFS=${6:?three reference passes}; NAME=${7:?name of the queue}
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
TAG=gscan-$NAME
T="GLIBC_TUNABLES=glibc.rtld.optional_static_tls"
echo "queue-glibc-scan $NAME cell $CELL arm $ARM env [$BASEENV] first pass $FIRST started $(date -u +%FT%TZ) pid $$" >>"$R/queue-glibc-scan.log"
( exec {QUEUE_FD}>&-; ARMS="x y $ARM" bash "$S/l2-prepare-arms.sh" ) >>"$R/queue-glibc-scan.log" 2>&1 || { echo "prepare failed" >"$R/queue-$NAME.done"; exit 1; }
ref() { ( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1" CELLS=$CELL ARMS="x y" ROUNDS=1 PASSES="$1" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" ) </dev/null; }
one() {  # one <k>
  ( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1 $T=$((512 + $1 * 256)) $BASEENV" CELLS=$CELL ARMS="$ARM" ROUNDS=1 PASSES="$((FIRST + $1))" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" ) </dev/null
}
set -- $REFS
ref "$1"
n=0
for k in $(python3 -c "import random,sys; a=list(range(16)); random.Random(sys.argv[1]).shuffle(a); print(' '.join(map(str,a)))" "gscan-$NAME"); do
  [ "$n" -eq 8 ] && ref "$2"
  one "$k"
  n=$((n + 1))
done
ref "$3"
echo "queue-glibc-scan $NAME ended $(date -u +%FT%TZ)" >>"$R/queue-glibc-scan.log"
echo done >"$R/queue-$NAME.done"
rm -f "$L/queue.pid"
