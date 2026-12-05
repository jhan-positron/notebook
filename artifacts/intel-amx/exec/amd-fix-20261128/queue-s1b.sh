#!/usr/bin/env bash
# amd-fix-20261128, step S1b of muse-glimmer/status/fix-amd-regression.md: the exploring scan of cell L.
# Nightly files x and y run at all 64 positions of the worker stack frames (steps of 64 bytes), once each.
# Words: tron = the inference program under test. rinzler = its production server. Nightly file x, y = the rinzler
# file of the nightly package of Nov 25 (normal rates) and of Nov 26 (low rates). Cell L = llama-3.1-8b on 2 cards,
# 4 engines, 32 users in total, prompt 4096. Position = the stack pointer inside the attention kernel (the compiled
# function that computes attention on the CPU), modulo 4096. glibc setting = the environment variable
# GLIBC_TUNABLES=glibc.rtld.optional_static_tls=<bytes> (512 by default): more bytes move the stack frames of all
# threads down by the difference. Pilot run = a run with tron's own attention timers (TRON_ATTN_STATS=1), 1 round.
# It gives the time of one software-attention layer and is not counted as a rate. Reference run = a pilot run of a
# file at its default setting.
# The setting of a position: 512 + (default position of the file - position) modulo 4096. The default positions
# are the sampled values of step S1a (arguments 2 and 3).
# Order (rule 3 and rule 4 of section 4.4 of the plan):
#   pass 601: reference runs of x and y            passes 700 + position / 64: the scan, the first 32 runs per file
#   pass 602: reference runs of x and y            the scan, the other 32 runs per file
#   pass 603: reference runs of x and y
# The positions of each file come in a random order (fixed seeds). The two files alternate, and the file that goes
# first alternates from pair to pair. A scan decides nothing: it selects a setting for the counted test of S1c.
# A run that was refused or void for 4 hours stays missing. The summary script lists the missing runs.
# The queue runs detached on the test machine, from a local copy of this folder (argument 1).
# Usage: (setsid nohup bash <local copy>/queue-s1b.sh <local copy> <position of x> <position of y> >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; PX=${2:?sampled default position of file x}; PY=${3:?sampled default position of file y}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/$HOST
L=$BINROOT/amd-fix-20261128
mkdir -p "$R" "$L"
# Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh|[q]ueue-s1a.sh" >/dev/null; do sleep 5; done
echo $$ >"$L/queue.pid"
export SETTINGS=$S/settings-$HOST.sh
T="GLIBC_TUNABLES=glibc.rtld.optional_static_tls"
echo "queue-s1b started $(date -u +%FT%TZ) pid $$ default positions: x $PX, y $PY" >>"$R/queue-s1b.log"
ref() { ENVX="TRON_ATTN_STATS=1" CELLS=L ARMS="x y" ROUNDS=1 PASSES="$1" TAG=s1b REFUSE_TRIES=120 bash "$S/l2-chain.sh"; }
one() {  # one <arm> <position>
  local def=$PX; [ "$1" = y ] && def=$PY
  local spare=$(( 512 + (def - $2 + 4096) % 4096 ))
  ENVX="TRON_ATTN_STATS=1 $T=$spare" CELLS=L ARMS="$1" ROUNDS=1 PASSES="$((700 + $2 / 64))" TAG=s1b REFUSE_TRIES=120 bash "$S/l2-chain.sh"
}
order() { python3 -c "import random,sys; a=[64*k for k in range(64)]; random.Random(sys.argv[1]).shuffle(a); print(' '.join(map(str,a)))" "$1"; }
read -r -a OX <<<"$(order s1b-x)"
read -r -a OY <<<"$(order s1b-y)"
ref 601
for i in $(seq 0 63); do
  [ "$i" -eq 32 ] && ref 602
  if [ $((i % 2)) -eq 0 ]; then one x "${OX[$i]}"; one y "${OY[$i]}"; else one y "${OY[$i]}"; one x "${OX[$i]}"; fi
done
ref 603
echo "queue-s1b ended $(date -u +%FT%TZ)" >>"$R/queue-s1b.log"
echo done >"$R/queue-s1b.done"
rm -f "$L/queue.pid"
