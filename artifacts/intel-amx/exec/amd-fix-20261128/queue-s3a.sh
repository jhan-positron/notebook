#!/usr/bin/env bash
# amd-fix-20261128, step S3a of muse-glimmer/status/fix-amd-regression.md: the exploring scans of build E.
# Build E places each of the two work arrays of the attention kernel at an offset that is read at start
# (TRON_PROBE_S_OFFSET for s_pages, TRON_PROBE_Q_OFFSET for dot_q; bytes after a memory page boundary). The glibc
# setting stays at its default in every run, so only the named array moves.
# Words: tron = the inference program under test. Arm E = the rinzler file of build E. Nightly file x, y = the
# rinzler file of the nightly package of Nov 25 and of Nov 26. Cell G = Muse Glimmer, 2 engines, 8 users. Cell L =
# llama-3.1-8b, 4 engines, 32 users. Pilot run = a run with tron's own attention timers (TRON_ATTN_STATS=1),
# 1 round; it gives the time of one software-attention layer and is not counted as a rate. Reference run = a pilot
# run of nightly file x or y at its default setting. Memory sampler = the profiler perf with AMD IBS (hook
# PERFMEM of l2-run.sh); it records data addresses.
# What runs (pass numbers in brackets):
#   cell G  both arrays at the same offset: 0 to 3840 in steps of 256, and 128, 384, 640    [1000 + offset / 64]
#           s_pages alone, dot_q at 2048: 0, 128, 256, 384, 512, 640, 768, 2048             [1100 + offset / 64]
#           dot_q alone, s_pages at 2048: the same 8 offsets                                [1200 + offset / 64]
#   cell L  s_pages: 0 to 3968 in steps of 128 (dot_q is a plain local in this kernel)       [1000 + offset / 64]
#   both    reference runs of x and y at the start, in the middle and at the end            [901, 902, 903]
#           one extra run with the memory sampler, 2 rounds, s_pages at 704 and dot_q at 3136 [990]
# The scan points come in a random order (fixed seed). A scan decides nothing (rule 3 of section 4.4 of the plan).
# The queue runs detached on the test machine, from a local copy of this folder (argument 1).
# Usage: (setsid nohup bash <local copy>/queue-s3a.sh <local copy> G >/dev/null 2>&1 </dev/null &)
set -u
S=${1:?the local copy of the script folder}; CELL=${2:?G or L}
. "$S/settings-$(hostname).sh"
R=/home/jhan/workspace/intel-AMX/exec/results/amd-fix-20261128/$HOST
L=$BINROOT/amd-fix-20261128
mkdir -p "$R" "$L"
# Queues of this folder run one after the other: each takes the queue lock. The two queues of step S1 are older
# than the lock, so the script waits for them by name. Bracket in the pattern: pgrep must not match itself.
while pgrep -u "$(id -u)" -f "[q]ueue-s1[ab].sh" >/dev/null; do sleep 5; done
exec {QUEUE_FD}>"$L/queue.lock"
flock "$QUEUE_FD"
while pgrep -u "$(id -u)" -f "[l]2-chain.sh|[l]2-run.sh" >/dev/null; do sleep 5; done
echo $$ >"$L/queue.pid"
export SETTINGS=$S/settings-$HOST.sh
TAG=s3a$CELL
echo "queue-s3a cell $CELL started $(date -u +%FT%TZ) pid $$" >>"$R/queue-s3a.log"
# The files of the arms are copied to the local disk here, before the first run. A copy during a run of another
# queue would disturb that run.
( exec {QUEUE_FD}>&-; ARMS="x y E" bash "$S/l2-prepare-arms.sh" ) >>"$R/queue-s3a.log" 2>&1 || { echo "prepare failed" >"$R/queue-s3a-$CELL.done"; exit 1; }
# The chains must not inherit the queue lock: an engine that outlives its chain would keep it.
ref() { ( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1" CELLS=$CELL ARMS="x y" ROUNDS=1 PASSES="$1" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" ); }
one() {  # one <pass> <offset of s_pages> <offset of dot_q>
  ( exec {QUEUE_FD}>&-; ENVX="TRON_ATTN_STATS=1 TRON_PROBE_S_OFFSET=$2 TRON_PROBE_Q_OFFSET=$3" CELLS=$CELL ARMS="E" ROUNDS=1 PASSES="$1" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" )
}
POINTS=$(python3 - "$CELL" <<'EOF'
import random, sys
cell = sys.argv[1]
if cell == "G":
    both = list(range(0, 4096, 256)) + [128, 384, 640]
    alone = [0, 128, 256, 384, 512, 640, 768, 2048]
    pts = [(1000 + o // 64, o, o) for o in both] + [(1100 + o // 64, o, 2048) for o in alone] + [(1200 + o // 64, 2048, o) for o in alone]
else:
    pts = [(1000 + o // 64, o, 2048) for o in range(0, 4096, 128)]
random.Random("s3a-" + cell).shuffle(pts)
print("\n".join("%d %d %d" % p for p in pts))
EOF
)
n=$(wc -l <<<"$POINTS"); half=$((n / 2)); i=0
ref 901
while read -r pass s q; do
  [ "$i" -eq "$half" ] && ref 902 </dev/null
  one "$pass" "$s" "$q" </dev/null
  i=$((i + 1))
done <<<"$POINTS"
ref 903
MEM=29:8; [ "$CELL" = L ] && MEM=40:8
( exec {QUEUE_FD}>&-; ENVX="TRON_PROBE_S_OFFSET=704 TRON_PROBE_Q_OFFSET=3136" CELLS=$CELL ARMS="E" ROUNDS=2 PERFMEM=$MEM PASSES="990" TAG=$TAG REFUSE_TRIES=120 bash "$S/l2-chain.sh" )
echo "queue-s3a cell $CELL ended $(date -u +%FT%TZ)" >>"$R/queue-s3a.log"
echo done >"$R/queue-s3a-$CELL.done"
rm -f "$L/queue.pid"
